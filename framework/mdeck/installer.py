"""MDeck merged-installer skeleton: inventory-first, dry-run by default.

Proven mechanisms adopted (phase-1 docs + upstream changelogs/commits):
- Plugin = folder under Plugins/<Name>/ with XML manifest carrying a numeric
  Etch connector ID (both suites; audit.md s3).
- Connector refusal, not deletion: a selected app whose connector is held by
  a differently-named plugin aborts the install naming the holder
  (CalgonDD checkConnectors / iDriveDeck install.go; both shipped exes carry
  "connector %s is already used by %s" -- audit.md s9). Foreign folders are
  otherwise left untouched. MDeck keeps this and adds renumbering so the
  five known 243-248 collisions never reach refusal.
- Install lock + timestamped backup on the car + rollback (both suites;
  CalgonDD commit 56a647f "release the install lock before best-effort
  steps", d42c09e "fix stuck install lock"; iDriveDeck v0.7.18 "backs up
  and replaces previously installed managed menus", v0.7.19 "recovers from
  empty managed plugin folders").
- Firmware gate by exact train -> framework pair: W20204I reuses the
  V20153I pair in both installers (iDriveDeck changelog v0.7.5-rc1 "adds
  W20204I"; v0.7.6 "qualifies firmware variants by two matching framework
  hashes"). Unknown train = refuse, fail-closed. No --allow-other-framework
  escape hatch (OwlDrive has one for its Y21432J/T21424I pair; MDeck's F90
  profile deliberately does not).
- Ask-the-user credential model (CalgonDD), never a shipped default
  password (iDriveDeck/OwlDrive embed one -- not adopted). This skeleton
  has no car connection at all.
"""
import hashlib
import json
import os
import re
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

# --- Final connector allocation (fresh block 260+, merge-plan.md sInstaller
# --- point 1). No merged app reuses a legacy ID, so old and merged sets can
# --- be told apart and rolled back independently. 230 (NBT Tools) avoided.
@dataclass(frozen=True)
class MergedApp:
    # applicationWeight: iDrive lists HIGHER weight first (CalgonDD
    # tools/set_list_order.py, verified QA 3B). Weight therefore runs
    # DESCENDING with connector (260->273 ... 273->260) so menu order
    # follows allocation order; weight=connector would invert it.
    # Upstream XML weights audited QA 3B: CalgonDD 211-237, iDriveDeck
    # 206-252, OwlDrive 197-216 -- 260-273 ties with none of them.
    # Foreign resident weights still need the read-only car audit.
    name: str
    connector: int
    supersedes: tuple          # legacy folder names this app retires
    optional: bool = False
    note: str = ""
    @property
    def weight(self):
        return 533 - self.connector  # 260->273 (top) .. 273->260

APPS = (
    MergedApp("MDeckGauges",   260, ("BoostDeck", "MBoost", "ID6FullBoostDeck")),
    MergedApp("MDeckShift",    261, ("ShiftDeck", "MShift", "ID6FullShiftDeck")),
    MergedApp("MDeckWarmup",   262, ("WarmDeck", "MTemps", "ID6FullWarmDeck")),
    MergedApp("MDeckLaunch",   263, ("MLaunch", "LaunchDeck", "ID6FullLaunchDeck")),
    MergedApp("MDeckCodes",    264, ("MCodes", "EngineCodes", "ID6FullEngineCodes"),
              note="36-ECU full scan home (Health Owl design, F90 registry)"),
    MergedApp("MDeckStrobe",   265, ("MStrobe", "BEAMer", "ID6FullBEAMer"),
              note="243 collision resolved: MStrobe 243->265, DeckAppearance dropped"),
    MergedApp("MDeckTools",    266, ("MTools", "DeckAppearance", "ID6FullDeckAppearance"),
              note="247+248 resolved: MTools 247->266 sole accent owner"),
    MergedApp("MDeckService",  267, ("MService",), note="CBS reset write built+mock-tested (phase 9)"),
    MergedApp("MDeckSaveDiag", 268, ("SaveDiag",),
              note="246 resolved: SaveDiag 246->268"),
    MergedApp("MDeckSport",    269, ("SportDeck", "ID6FullSportDeck"),
              note="244 resolved: SportDeck 244->269; MHybrid profile-dropped"),
    MergedApp("MDeckRoadJet",  270, ("RoadJet", "ID6FullRoadJet"), optional=True),
    MergedApp("MDeckAirplay",  271, ("Airplay",), optional=True,
              note="248 resolved: Airplay 248->271; GPL-3 receiver separate program"),
    # Allocation reconciled QA 3B to docs/v1-manifest.md s2 (Team 1):
    # 272 Tune / 273 Updates / 274 phase-2 launcher. Team 3 had 272/273
    # swapped with no stated justification; manifest+backlog+QA docs all
    # reference 272 as the tune slot. See QA-framework.md.
    MergedApp("MDeckTune",     272, ("MHDLive", "MhdMaps", "ID6FullMhdMaps",
                                     "BM3", "Bootmod3Suite", "ID6FullBootmod3Suite",
                                     "MGFlasher", "MgFlasher", "ID6FullMgFlasher"),
              optional=True,
              note="tune slot staged; one vendor profile identified at first run (phase 9)"),
    MergedApp("MDeckUpdates",  273, ("ID6LibraryLab",), optional=True,
              note="ABSENT in canonical bundles (273 reserved, "
                   "unsigned, anti-downgrade unwired; Phase 12)"),
)
BY_NAME = {a.name: a for a in APPS}
# Reserved, not an app in v1 (manifest s2): phase-2 single-launcher shell.
RESERVED_CONNECTORS = {274: "phase-2 single-launcher shell (MApps model)"}
DEFAULT_SELECTION = tuple(a.name for a in APPS
                          if not a.optional or a.name == "MDeckRoadJet")

# The five shipped-manifest collisions this allocation resolves.
COLLISIONS = (
    (243, "MStrobe", "DeckAppearance", "MDeckStrobe=265; DeckAppearance dropped (MTools sole accent owner)"),
    (244, "MHybrid", "SportDeck", "MDeckSport=269; MHybrid dropped for F90 (not a PHEV)"),
    (246, "SaveDiag", "ID6FullSportDeck", "MDeckSaveDiag=268; fullscreen SportDeck superseded by MDeckSport"),
    (247, "MTools", "ID6FullDPFDeck", "MDeckTools=266; DPFDeck dropped for F90 (petrol)"),
    (248, "Airplay", "ID6FullDeckAppearance", "MDeckAirplay=271; fullscreen Appearance dropped"),
)

LEGACY_CALGONDD = {"MBoost","MHDLive","MShift","MTemps","MLaunch","MStrobe",
                   "MHybrid","SaveDiag","MTools","Airplay","MApps","MService",
                   "BM3","MGFlasher","MCodes"}
LEGACY_IDECK = {"BoostDeck","EngineCodes","MhdMaps","ShiftDeck","Bootmod3Suite",
                "XDriveControl","WarmDeck","MgFlasher","HybridDeck","LaunchDeck",
                "DPFDeck","BEAMer","RoadJet","DeckAppearance","SportDeck",
                "WiredCarPlay","ID6LibraryLab"} | {
                "ID6Full"+n for n in ("BoostDeck","ShiftDeck","MhdMaps","EngineCodes",
                "RoadJet","BEAMer","LaunchDeck","WarmDeck","Bootmod3Suite",
                "MgFlasher","XDriveControl","HybridDeck","SportDeck","DPFDeck",
                "DeckAppearance")}
# Profile-excluded legacy: left in place with a warning, never silently
# retired (merge-plan: retire only what the merged set supersedes).
PROFILE_EXCLUDED = {"MHybrid","HybridDeck","ID6FullHybridDeck","DPFDeck",
                    "ID6FullDPFDeck","XDriveControl","ID6FullXDriveControl",
                    "WiredCarPlay"}
FOREIGN_HINTS = ("nbt-aad", "nbtapps", "nbt-tools", "nbttools", "androidauto",
                 "android-auto", "owldrive", "healthowl", "tuningowl",
                 "sportowl", "trackowl", "engineowl", "xdriveowl",
                 "launchowl", "exhaustowl")

ACCEPTED_TRAINS = {  # train -> framework pair label (hashes live in the
    "NBTevo_W20204I": "V20153I pair (app 085b7f2a..c67, core 56705e56..cb2)",
    "NBTevo_V20153I": "V20153I pair (app 085b7f2a..c67, core 56705e56..cb2)",
}

class Refusal(Exception):
    """Install refused before any change (upstream refusal semantics)."""

def _short_repr(v):
    if isinstance(v, int) and not isinstance(v, bool) and abs(v) >= 10**6:
        return "<huge int>"
    r = repr(v)
    return r if len(r) <= 80 else r[:77] + "..."

def _path(value, label="path"):
    """Path() that refuses cleanly: Path(123)/Path(None) raised raw
    TypeError out of installer entry points (phase 6), escaping the
    CLI/installer-core Refusal handling as a traceback."""
    if isinstance(value, (str, os.PathLike)):
        return Path(value)
    raise Refusal(f"{label} {_short_repr(value)} is not a path")

# Phase 6 input caps: a manifest/inventory is kilobytes. Reading an
# unbounded file (or a FIFO, which blocks forever) into memory is a
# hang/OOM, not an inventory.
MAX_MANIFEST_BYTES = 1024 * 1024
MAX_INVENTORY_BYTES = 16 * 1024 * 1024
MAX_STAGING_MANIFEST_BYTES = 16 * 1024 * 1024
MAX_PAYLOAD_FILE_BYTES = 64 * 1024 * 1024
MAX_PAYLOAD_TOTAL_BYTES = 256 * 1024 * 1024

def _read_regular_text(path, cap, label):
    """Read a regular file with a size cap; FIFO/device/socket and
    oversize refuse instead of blocking or allocating unbounded."""
    path = _path(path, label)
    try:
        st = path.stat()
    except OSError as e:
        raise Refusal(f"{label} {path}: unreadable ({e})")
    import stat as _stat
    if not _stat.S_ISREG(st.st_mode):
        raise Refusal(f"{label} {path}: not a regular file; refusing")
    if st.st_size > cap:
        raise Refusal(f"{label} {path}: {st.st_size}B over the "
                      f"{cap}B cap; refusing")
    try:
        with open(path, "rb") as f:
            data = f.read(cap + 1)
    except OSError as e:
        raise Refusal(f"{label} {path}: unreadable ({e})")
    if len(data) > cap:
        raise Refusal(f"{label} {path}: grew past the {cap}B cap")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as e:
        raise Refusal(f"{label} {path}: not UTF-8 ({e})")

@dataclass
class Plugin:
    folder: str
    name: str
    connector: int | None
    kind: str  # mdeck | legacy-calgondd | legacy-idrivedeck | foreign
    weight: int | None = None  # applicationWeight if inventory recorded it

def classify(folder, name):
    # Folder is the on-car identity. A manifest name that disagrees with
    # its folder is corrupt or spoofed: never retire/keep it as legacy or
    # MDeck (QA 3B: folder "Evil" + name "MTools" was retired). Upstream
    # manifests all have name == folder stem (86/86 checked).
    if folder != name:
        return "foreign"
    if name in BY_NAME:
        return "mdeck"
    if name in LEGACY_CALGONDD:
        return "legacy-calgondd"
    if name in LEGACY_IDECK:
        return "legacy-idrivedeck"
    return "foreign"  # NBT-AAD/NBTApps/OwlDrive/unknown: never touched

def parse_manifest(text, folder):
    if not isinstance(text, str):
        raise Refusal(f"manifest in {folder}: not text")
    if len(text) > MAX_MANIFEST_BYTES:
        raise Refusal(f"manifest in {folder}: {len(text)} chars over "
                      f"the {MAX_MANIFEST_BYTES} cap; refusing")
    if "<!DOCTYPE" in text:
        # Internal entities expand in ElementTree; a manifest needs no
        # DTD. Refuse rather than classify on expanded text (QA 3B).
        raise Refusal(f"manifest in {folder}: DOCTYPE refused")
    try:
        root = ET.fromstring(text)
    except (ET.ParseError, ValueError, RecursionError) as e:
        # ParseError is a SyntaxError, not ValueError: it previously
        # escaped the CLI's refusal handling as a traceback (QA p3).
        # Cycle-3 fuzz: every parser failure is a clean Refusal.
        raise Refusal(f"manifest in {folder}: malformed XML ({e})")
    # QA phase 4: a namespaced manifest (<plugin xmlns=...>) parsed
    # with name=folder, connector=None -- a foreign squatter on 260
    # was invisible to the connector refusal and the plan proceeded
    # into the collision. Upstream manifests are unnamespaced with
    # root <plugin> and exactly one <name> (86/86); anything else is
    # ambiguous, refuse rather than classify on a partial parse.
    if root.tag != "plugin" or any(
            isinstance(el.tag, str) and el.tag.startswith("{")
            for el in root.iter()):
        raise Refusal(f"manifest in {folder}: namespaced or non-plugin "
                      "root refused (connector could hide unseen)")
    names = root.findall("name")
    if len(names) != 1 or not (names[0].text or "").strip():
        raise Refusal(f"manifest in {folder}: {len(names)} name "
                      "elements, refusing ambiguous/nameless manifest")
    if len(root.findall(".//pluginAppConnector")) > 1:
        raise Refusal(f"manifest in {folder}: multiple "
                      "pluginAppConnector elements, refusing")
    name = names[0].text.strip()
    ids = root.findall(".//pluginAppConnector/id")
    if len(ids) > 1:
        # A second connector could squat a needed ID unseen (QA 3B).
        raise Refusal(f"manifest in {folder}: {len(ids)} connector ids, "
                      "refusing ambiguous manifest")
    cid = ids[0].text if ids else None
    if cid is not None and cid.strip() and not all(
            c in "0123456789" for c in cid.strip()):  # ASCII only:
        # str.isdigit() accepts e.g. superscript two, int() then crashes
        # "+260"/"abc" must not silently become connector=None: the HMI
        # may parse it differently than we do. Fail closed, named.
        raise Refusal(f"manifest in {folder}: non-numeric connector "
                      f"{cid.strip()!r}, refusing")
    connector = None
    if cid and cid.strip():
        # Cycle-3 fuzz: int() on a >4300-digit connector raised a raw
        # ValueError (int-max-str-digits). Normalise leading zeros and
        # range-check by length before converting, never crash.
        digits = cid.strip().lstrip("0") or "0"
        if len(digits) > 5:
            raise Refusal(f"manifest in {folder}: connector "
                          f"{cid.strip()[:20]}... out of range, refusing")
        connector = int(digits)
    if connector is not None and not 0 <= connector <= 65535:
        raise Refusal(f"manifest in {folder}: connector {connector} "
                      "out of range, refusing")
    return Plugin(folder, name, connector, classify(folder, name))

def inventory_from_dir(plugins_dir):
    """Parse Plugins/*/*.manifest (the on-car layout, recorded as fixture)."""
    plugins_dir = _path(plugins_dir, "plugins dir")
    if plugins_dir.is_symlink() or not plugins_dir.is_dir():
        # Clean refusal, not FileNotFoundError (cycle-3 fuzz); upstream
        # installers likewise test ! -L on Plugins/.
        raise Refusal(f"plugins dir {plugins_dir} missing or symlink; "
                      "refusing inventory")
    out = []
    try:
        folders = sorted(plugins_dir.iterdir())
    except OSError as e:
        raise Refusal(f"plugins dir {plugins_dir} unreadable ({e})")
    if len(folders) > 10000:
        raise Refusal(f"plugins dir {plugins_dir}: {len(folders)} "
                      "entries over the 10000 cap; refusing")
    for folder in folders:
        if folder.is_symlink():
            # Never follow a symlinked plugin folder (upstream installers
            # test ! -L on Plugins/); untouchable foreign entry.
            out.append(Plugin(folder.name, folder.name, None, "foreign"))
            continue
        if not folder.is_dir():
            continue
        mans = sorted(folder.glob("*.manifest"))
        if not mans:  # folder with no manifest: foreign, untouchable
            out.append(Plugin(folder.name, folder.name, None, "foreign"))
        for m in mans:
            if m.is_symlink():
                # Never follow a symlinked manifest out of Plugins/
                # (folder symlinks were already refused; QA phase 3).
                out.append(Plugin(folder.name, folder.name, None,
                                  "foreign"))
                continue
            # Phase 6: a FIFO manifest blocked read_text() forever;
            # a huge manifest allocated unbounded. Regular file +
            # cap, or the folder is foreign/untouchable.
            if not m.is_file():
                out.append(Plugin(folder.name, folder.name, None,
                                  "foreign"))
                continue
            text = _read_regular_text(m, MAX_MANIFEST_BYTES,
                                      "manifest")
            out.append(parse_manifest(text, folder.name))
    return out

def inventory_from_json(path):
    """Strict validation (QA 3B): corrupt inventory must refuse, never
    degrade to a false "clean car". A string connector "260" previously
    bypassed the foreign-squatter refusal (str != int)."""
    text = _read_regular_text(path, MAX_INVENTORY_BYTES, "inventory")
    try:
        data = json.loads(text)
    except (ValueError, RecursionError) as e:
        # RecursionError: deeply nested JSON (cycle-3 fuzz) must refuse
        # cleanly, never crash or degrade to a false "clean car".
        raise Refusal(f"inventory {path}: unreadable/corrupt JSON ({e})")
    if not isinstance(data, dict) or not isinstance(data.get("plugins"), list):
        raise Refusal(f"inventory {path}: expected {{'plugins': [...]}}")
    if len(data["plugins"]) > 10000:
        raise Refusal(f"inventory {path}: {len(data['plugins'])} "
                      "entries over the 10000 cap")
    out, seen = [], set()
    for i, p in enumerate(data["plugins"]):
        if not isinstance(p, dict):
            raise Refusal(f"inventory entry {i}: not an object")
        folder, name = p.get("folder"), p.get("name")
        if not (isinstance(folder, str) and folder.strip()
                and isinstance(name, str) and name.strip()):
            raise Refusal(f"inventory entry {i}: folder/name must be "
                          "non-empty strings")
        if folder in seen:
            raise Refusal(f"inventory: duplicate folder {folder!r}")
        seen.add(folder)
        connector, weight = p.get("connector"), p.get("weight")
        for label, v in (("connector", connector), ("weight", weight)):
            if v is not None and (isinstance(v, bool)
                                  or not isinstance(v, int)
                                  or not 0 <= v <= 65535):
                raise Refusal(f"inventory {folder}: {label} {v!r} is not "
                              "an integer in 0..65535")
        out.append(Plugin(folder, name, connector,
                          classify(folder, name), weight))
    return out

def _validate_inventory(inventory):
    """Normalise + validate any inventory, however constructed: kind is
    recomputed from folder/name (a caller-supplied kind is not trusted),
    duplicate folders and non-integer connectors refuse."""
    if inventory is None or isinstance(inventory, (str, bytes, dict)):
        raise Refusal(f"inventory {inventory!r} is not a plugin list")
    out, seen = [], set()
    for p in inventory:
        if not isinstance(p, Plugin):
            raise Refusal(f"inventory entry {p!r} is not a Plugin")
        if not (isinstance(p.folder, str) and p.folder.strip()
                and isinstance(p.name, str) and p.name.strip()) \
                or len(p.folder) > 255 or len(p.name) > 255 \
                or any(ord(c) < 0x20 or ord(c) == 0x7F
                       for c in p.folder + p.name):
            # Control chars (NUL/newline) in a folder/name later
            # inject into materialised manifests / logs (phase 6).
            raise Refusal(f"inventory entry {_short_repr(p)}: "
                          "bad folder/name")
        if p.folder in seen:
            raise Refusal(f"inventory: duplicate folder {p.folder!r}")
        seen.add(p.folder)
        for label, v in (("connector", p.connector),
                         ("weight", getattr(p, "weight", None))):
            if v is not None and (isinstance(v, bool)
                                  or not isinstance(v, int)
                                  or not 0 <= v <= 65535):
                raise Refusal(f"inventory {p.folder}: {label} {v!r} is "
                              "not an integer in 0..65535")
        out.append(Plugin(p.folder, p.name, p.connector,
                          classify(p.folder, p.name),
                          getattr(p, "weight", None)))
    return out

@dataclass
class Plan:
    train: str
    add: list = field(default_factory=list)        # (app, connector)
    retire: list = field(default_factory=list)     # Plugin -> backup
    keep: list = field(default_factory=list)       # already-installed MDeck
    not_touch: list = field(default_factory=list)  # foreign + excluded legacy
    warnings: list = field(default_factory=list)
    backup_dir: str = ""
    rollback: list = field(default_factory=list)

    def render(self):
        lines = [f"MDeck dry-run plan  train={self.train}  "
                 f"framework={ACCEPTED_TRAINS[self.train]}",
                 "WILL ADD:"]
        lines += [f"  + {n} connector {c}" for n, c in self.add] or ["  (none)"]
        lines.append("WILL RETIRE (moved to backup, not deleted):")
        lines += [f"  - {p.folder} ({p.name}, connector {p.connector}, {p.kind})"
                  for p in self.retire] or ["  (none)"]
        lines.append("ALREADY INSTALLED (keep):")
        lines += [f"  = {p.folder} connector {p.connector}" for p in self.keep] or ["  (none)"]
        lines.append("WILL NOT TOUCH:")
        lines += [f"  . {p.folder} ({p.name}, connector {p.connector}, {p.kind})"
                  for p in self.not_touch] or ["  (none)"]
        lines.append(f"BACKUP: {self.backup_dir} (outside Plugins/, timestamped)")
        lines.append("ROLLBACK:")
        lines += [f"  {i}. {s}" for i, s in enumerate(self.rollback, 1)]
        lines += [f"WARNING: {w}" for w in self.warnings]
        return "\n".join(lines)

def build_plan(inventory, train, selection=DEFAULT_SELECTION,
               resolution="1440x540", tune_vendor_confirmed=False,
               timestamp="TIMESTAMP", touch_coded=None):
    if not isinstance(train, str) or train not in ACCEPTED_TRAINS:
        raise Refusal(f"firmware train {train!r} not in F90 profile "
                      f"(accepted: {sorted(ACCEPTED_TRAINS)}); refusing, "
                      "fail-closed, no allow-other-framework override")
    if not isinstance(timestamp, str) \
            or not re.fullmatch(r"[A-Za-z0-9_.-]+", timestamp) \
            or ".." in timestamp:
        raise Refusal(f"bad backup timestamp {timestamp!r}")
    inventory = _validate_inventory(inventory)
    # Phase 6: materialise ONCE (a generator was consumed by the
    # isinstance scan, then tuple() saw it empty and refused a valid
    # selection); sets/dicts refuse (nondeterministic plan order).
    if isinstance(selection, (str, bytes, dict, set, frozenset)) \
            or selection is None:
        raise Refusal(f"selection {_short_repr(selection)} must be a "
                      "list/tuple of app names")
    try:
        selection = tuple(selection)
    except TypeError:
        raise Refusal(f"selection {_short_repr(selection)} must be a "
                      "list/tuple of app names")
    if not all(isinstance(x, str) for x in selection):
        raise Refusal(f"selection {_short_repr(selection)} must be a "
                      "list/tuple of app names")
    if not selection:
        raise Refusal("empty selection refused (upstream empty=all is "
                      "not adopted; name the apps explicitly)")
    if len(set(selection)) != len(selection):
        raise Refusal(f"duplicate app(s) in selection: {list(selection)}")
    unknown = [s for s in selection if s not in BY_NAME]
    if unknown:
        raise Refusal(f"unknown app(s) in selection: {unknown}")
    if "MDeckTune" in selection and tune_vendor_confirmed is not True:  # QA p5c2: "no" is truthy
        raise Refusal("MDeckTune selected but tune vendor unconfirmed; "
                      "exactly one tune app, only after identification")
    plan = Plan(train=train)
    # Touch coding detection adopted from both installers (display.go
    # touchCoding regex on "#Coded is: ...,touch_screen"): they report it
    # and warn tap behaviour in gauge menus needs a parked check.
    if touch_coded is True:
        plan.warnings.append("touch_screen coded: tap behaviour in "
                             "full-screen menus needs a parked check "
                             "(both upstream installers warn identically)")
    elif touch_coded is False:
        plan.warnings.append("touch coding unknown/absent: controller "
                             "navigation assumed; touch keys may not respond")
    if resolution != "1440x540":
        plan.warnings.append(f"panel {resolution} != F90 profile 1440x540; "
                             "layout selection must be re-verified")
    # NBT-AAD detection: coexistence rules, never a toggle.
    for p in inventory:
        if any(h in p.folder.lower() or h in p.name.lower() for h in FOREIGN_HINTS):
            if "aad" in p.folder.lower() or "android" in p.folder.lower():
                plan.warnings.append(
                    f"NBT-AAD detected ({p.folder}): HSFZ-only diagnostics, "
                    "MOST fallback disabled, no second Android Auto path, "
                    "no HUD/cluster senders, folder untouched")
    selected = [BY_NAME[s] for s in selection]
    superseded = {name for a in selected for name in a.supersedes}
    # Connector refusal first, before any planned change (upstream
    # order): ANY holder of a needed connector aborts, named, unless it
    # is the exact selected app already installed (keep) or a legacy
    # folder this plan retires to backup first (iDriveDeck "replaced"
    # exemption). QA 3B: previously only foreign holders refused, so a
    # legacy/misplaced-MDeck holder at 260/261 planned a collision.
    needed = {a.connector: a.name for a in selected}
    for p in inventory:
        if p.connector in needed:
            exact = (p.folder == p.name == needed[p.connector])
            retiring = (p.folder == p.name and p.name in superseded
                        and p.kind.startswith("legacy"))
            if not exact and not retiring:
                raise Refusal(
                    f"connector {p.connector} is already used by "
                    f"{p.folder} ({p.kind}); refusing, holders are never "
                    "moved or renumbered to make room")
        if p.connector in RESERVED_CONNECTORS and p.kind == "foreign":
            plan.warnings.append(
                f"{p.folder} holds connector {p.connector}, reserved "
                f"for {RESERVED_CONNECTORS[p.connector]}; v1 unaffected, "
                "phase 2 would refuse")
        # Weight tie = undefined menu order vs that entry (upstream
        # test_upstream_ports rule). Warning, not refusal: ordering only.
        if p.weight is not None and p.folder == p.name \
                and p.name not in superseded \
                and p.weight in {a.weight for a in selected} \
                and p.name not in selection:
            plan.warnings.append(
                f"{p.folder} applicationWeight {p.weight} ties a "
                "selected MDeck app; menu order vs it is undefined")
    for app in selected:
        existing = [p for p in inventory if p.name == app.name]
        if existing and existing[0].connector == app.connector:
            plan.keep.append(existing[0])
        elif any(p.folder == app.name for p in existing):
            # Phase 6: the app folder exists with a wrong/missing
            # connector. Planning add + not-touch for the same
            # folder is incoherent (publish then refuses the
            # destination); refuse here, named, before any change.
            raise Refusal(
                f"{app.name} folder already exists with connector "
                f"{[p.connector for p in existing if p.folder == app.name][0]}"
                f" != allocation "
                f"{app.connector}; refusing (manual inspection, "
                "never overwritten)")
        else:
            plan.add.append((app.name, app.connector))
    for p in inventory:
        if p.kind == "foreign":
            plan.not_touch.append(p)          # NEVER-TOUCH-FOREIGN rule
        elif p.kind == "mdeck":
            if p not in plan.keep:
                plan.not_touch.append(p)      # unselected MDeck app: keep
        elif p.name in superseded:
            plan.retire.append(p)
        else:
            plan.not_touch.append(p)
            if p.name in PROFILE_EXCLUDED:
                plan.warnings.append(
                    f"{p.folder} is profile-excluded on F90 but left in "
                    "place (not superseded by selection); remove manually "
                    "only as a separate, backed-up step")
    # Hard invariant, enforced in code not convention:
    assert all(p.kind != "foreign" for p in plan.retire), "foreign retire!"
    assert all(BY_NAME[n].connector >= 260 for n, _ in plan.add)
    plan.backup_dir = f"MDeck-Backup-{timestamp}"
    plan.rollback = [
        "acquire install lock (refuse if held; clear only manually)",
        f"move retired folders to {plan.backup_dir}/ (outside Plugins/)",
        "stage new MDeck folders outside Plugins/, verify manifest "
        "name+connector readback and file hashes",
        "publish staged folders into Plugins/ in one move; print backup path",
        "ROLLBACK: remove published MDeck folders, move every folder from "
        f"{plan.backup_dir}/ back to Plugins/ under its original name, "
        "restart iDrive parked, verify menus + NBT-AAD untouched",
    ]
    return plan

def _component(name, label):
    if not isinstance(name, str) or not name or name in (".", "..") \
            or "/" in name or "\\" in name or "\x00" in name:
        raise Refusal(f"{label} {name!r} is not a single path component")
    return name

def _check_local(plugins_dir, backup_root):
    for label, d in (("plugins", plugins_dir), ("backup", backup_root)):
        resolved = str(_path(d, label).resolve())
        # Phase 5: exact "/var" itself slipped past the "/var/" prefix.
        if resolved == "/var" or resolved.startswith(
                ("/var/", "/opt/hmi/", "/fs/sda0/")) or resolved in (
                "/opt/hmi", "/fs/sda0"):  # QA p5: HU /fs/sda0 tree
            raise Refusal(f"refusing head-unit {label} path {d}; local "
                          "fixture rehearsal only")

def _validate_plan(plan):
    """Phase 6: publish/apply/rollback must not trust a plan object.
    A crafted Plan(retire=[Plugin("NBT-AAD", ..., kind="legacy-...")])
    previously MOVED the foreign NBT-AAD folder into backup, then
    wrote a journal its own validator refused -- foreign folder
    stranded, rollback impossible. A real plan only ever adds
    allocation apps at their connectors and retires legacy folders
    superseded by the added/kept apps. Anything else refuses
    before a byte moves (same rule the journal validator enforces,
    now enforced before the journal is written)."""
    if not isinstance(getattr(plan, "train", None), str) \
            or plan.train not in ACCEPTED_TRAINS:
        raise Refusal("plan train not in F90 profile; refusing")
    _component(getattr(plan, "backup_dir", None), "backup dir")
    if not re.fullmatch(r"MDeck-Backup-[A-Za-z0-9_.-]+",
                        plan.backup_dir) or ".." in plan.backup_dir:
        raise Refusal(f"plan backup_dir {plan.backup_dir!r} is not "
                      "an MDeck backup name; refusing")
    add = getattr(plan, "add", None)
    if not isinstance(add, (list, tuple)):
        raise Refusal("plan.add is not a list; refusing")
    seen = set()
    for entry in add:
        if not isinstance(entry, (tuple, list)) or len(entry) != 2:
            raise Refusal(f"plan add entry {_short_repr(entry)} malformed")
        name, connector = entry
        app = BY_NAME.get(name) if isinstance(name, str) else None
        if app is None or connector != app.connector:
            raise Refusal(f"plan add {name!r}/{connector!r} not in "
                          "allocation; refusing")
        if name in seen:
            raise Refusal(f"plan adds {name} twice; refusing")
        seen.add(name)
    keep_names = set()
    for p in getattr(plan, "keep", []) or []:
        if isinstance(getattr(p, "name", None), str) \
                and p.name in BY_NAME and p.folder == p.name:
            keep_names.add(p.name)
    superseded = {n for name in seen | keep_names
                  for n in BY_NAME[name].supersedes}
    retire = getattr(plan, "retire", None)
    if not isinstance(retire, (list, tuple)):
        raise Refusal("plan.retire is not a list; refusing")
    seen_retire = set()
    for p in retire:
        if not isinstance(p, Plugin) or p.folder != p.name \
                or p.name not in superseded \
                or not str(p.kind).startswith("legacy"):
            raise Refusal(
                f"plan retire entry {_short_repr(p)} is not a legacy "
                "folder superseded by this plan; foreign folders "
                "are never moved (refusing before any change)")
        if p.folder in seen_retire:
            raise Refusal(f"plan retires {p.folder} twice; refusing")
        seen_retire.add(p.folder)
    return plan

def apply_plan_local(plan, plugins_dir, backup_root):
    """Rehearse the transaction on a LOCAL fixture tree only.

    Refuses anything that looks like a head-unit path. Preflight before
    touching anything (QA 3B): retire sources must exist as real folders,
    add destinations and backup destinations must not already exist --
    previously apply wrote into a pre-existing folder and rollback then
    deleted every file in it."""
    _validate_plan(plan)
    plugins_dir = _path(plugins_dir, "plugins dir")
    backup_root = _path(backup_root, "backup root")
    _check_local(plugins_dir, backup_root)
    _refuse_symlink_roots(plugins_dir, backup_root)
    backup = backup_root / plan.backup_dir
    for p in plan.retire:
        _component(p.folder, "retire folder")
        src = plugins_dir / p.folder
        if src.is_symlink() or not src.is_dir():
            raise Refusal(f"retire source {src} missing or symlink; "
                          "refusing before any change")
        if (backup / p.folder).exists():
            raise Refusal(f"backup destination {backup / p.folder} "
                          "already exists; refusing")
    for name, connector in plan.add:
        _component(name, "app name")
        if (plugins_dir / name).exists() or (plugins_dir / name).is_symlink():
            raise Refusal(f"destination {plugins_dir / name} already "
                          "exists; refusing to write into it")
    if len({n for n, _ in plan.add}) != len(plan.add) \
            or len({p.folder for p in plan.retire}) != len(plan.retire):
        raise Refusal("plan has duplicate add/retire entries; refusing")
    if not plugins_dir.is_dir():
        raise Refusal(f"plugins dir {plugins_dir} missing; refusing")
    backup.mkdir(parents=True, exist_ok=True)
    for p in plan.retire:
        (plugins_dir / p.folder).rename(backup / p.folder)
    for name, connector in plan.add:
        d = plugins_dir / name
        d.mkdir()
        (d / f"{name}.manifest").write_text(
            _apply_manifest_text(name, connector))
    return backup

def _apply_manifest_text(name, connector):
    return (f'<?xml version="1.0" encoding="utf-8"?>\n<plugin>\n'
            f"  <name>{name}</name><type>App</type>"
            f"<file>{{pluginDir}}/{name}</file>\n  <config>\n"
            f"    <autoStart>yes</autoStart>\n    <dependencies>"
            f"<pluginAppConnector><type>Etch</type><id>{connector}</id>"
            f"<asyncCallbacks>yes</asyncCallbacks></pluginAppConnector>"
            f"</dependencies>\n  </config>\n</plugin>\n")

def rollback_local(plan, plugins_dir, backup_root):
    """Undo apply_plan_local. Removes ONLY the manifest apply created
    (and the folder if then empty); unknown files are never deleted."""
    _validate_plan(plan)
    plugins_dir = _path(plugins_dir, "plugins dir")
    backup_root = _path(backup_root, "backup root")
    _check_local(plugins_dir, backup_root)
    _refuse_symlink_roots(plugins_dir, backup_root)
    backup = backup_root / plan.backup_dir
    for name, connector in plan.add:
        _component(name, "app name")
        d = plugins_dir / name
        if d.is_symlink():
            continue  # QA p4: never delete through a symlinked folder
        manifest = d / f"{name}.manifest"
        # Only the exact manifest apply_plan_local created may be
        # removed. A standalone rollback previously deleted a
        # pre-existing manifest it never wrote (QA phase 3).
        if manifest.is_file() and not manifest.is_symlink():
            try:
                if manifest.read_text() == _apply_manifest_text(
                        name, connector):
                    manifest.unlink()
            except (OSError, UnicodeDecodeError):
                pass
        try:
            d.rmdir()  # only succeeds if empty: foreign files survive
        except OSError:
            pass
    for p in plan.retire:
        _component(p.folder, "retire folder")
        src, dst = backup / p.folder, plugins_dir / p.folder
        if src.is_symlink() or dst.is_symlink():
            continue  # never move a symlink into Plugins/ (QA p4)
        if src.exists() and not dst.exists():
            src.rename(dst)

# --- Phase 3: manifest-driven staging tree, hash verification, and a
# --- journalled publish/rollback rehearsal on a SYNTHETIC filesystem.
# Upstream mechanism adopted (UPSTREAM-EVIDENCE.md): inventory ->
# connector check -> lock -> backup -> stage outside Plugins/ -> verify
# -> publish (CalgonDD install.go checkConnectors + lock fixes d42c09e /
# 56a647f; iDriveDeck v0.7.18 backup/replace, v0.7.19 empty-folder
# recovery). New here: sha256 staging manifest, tamper detection, and a
# crash journal so a mid-publish crash recovers deterministically.
# Still no car connection: head-unit paths are refused, --apply refused.

class SimulatedCrash(Exception):
    """Rehearsal-only crash injection point (publish crash_after=...)."""

def manifest_xml(app):
    """Canonical plugin manifest for an allocation entry (name==folder,
    one Etch connector, DescFile parameter -- upstream layout)."""
    return ('<?xml version="1.0" encoding="utf-8"?>\n<plugin>\n'
            f"  <name>{app.name}</name><type>App</type>"
            f"<file>{{pluginDir}}/{app.name}</file>\n  <config>\n"
            "    <autoStart>yes</autoStart>\n    <dependencies>"
            f"<pluginAppConnector><type>Etch</type><id>{app.connector}</id>"
            "<asyncCallbacks>yes</asyncCallbacks></pluginAppConnector>"
            "</dependencies>\n    <parameters>\n"
            f"      <DescFile>{{pluginDir}}/{app.name}.xml</DescFile>\n"
            "    </parameters>\n  </config>\n</plugin>\n")

def desc_xml(app):
    """DescFile carrying applicationWeight (descending with connector:
    higher lists first, QA 3B). Exact QNX DescFile schema is a remainder
    item; weight + connector are the contract this host model pins."""
    return ('<?xml version="1.0" encoding="utf-8"?>\n<DescFile>\n'
            f"  <name>{app.name}</name>\n"
            f"  <connector>{app.connector}</connector>\n"
            f"  <applicationWeight>{app.weight}</applicationWeight>\n"
            "</DescFile>\n")

def _sha256(data):
    return hashlib.sha256(data).hexdigest()

def snapshot_tree(root, names=None):
    """{relpath: sha256} for every file under root (or named subdirs).
    Foreign-preservation proof = snapshot before == snapshot after."""
    root = _path(root, "snapshot root")
    out = {}
    if root.is_symlink():
        # QA p5: with names, bases under a symlinked root hashed the
        # outside tree. Record the link, never follow it.
        return {"<root>": "symlink:" + os.readlink(root)}
    # Phase 5: names came from inventory folders; "../outside" hashed
    # files outside root. Named bases are single components, and a
    # symlinked named base is recorded, never followed.
    if names:
        for n in names:
            _component(n, "snapshot name")
    bases = [root / n for n in names] if names else [root]
    for base in bases:
        if base.is_symlink():
            # rglob follows a symlinked base (phase 5): record the
            # link itself, never hash the tree it points at.
            key = str(base.relative_to(root)) if names else "<root>"
            out[key] = "symlink:" + os.readlink(base)
            continue
        if not base.exists():
            out[f"{base.name}/<absent>"] = None
            continue
        for f in sorted(base.rglob("*")):
            if f.is_symlink():
                out[str(f.relative_to(root))] = "symlink:" + os.readlink(f)
            elif f.is_file():
                # Stream: hashing must not allocate the whole file
                # (a multi-GB foreign binary is exactly what the
                # byte-identical proof may meet).
                h = hashlib.sha256()
                with open(f, "rb") as fh:
                    for chunk in iter(lambda: fh.read(1024 * 1024), b""):
                        h.update(chunk)
                out[str(f.relative_to(root))] = h.hexdigest()
    return out

STAGING_MANIFEST = "staging-manifest.json"

def build_staging_tree(plan, staging_root, payloads=None, payload_meta=None):
    """Generate staging/<App>/ dirs + manifests from the plan's renumbered
    allocation, plus staging-manifest.json with a sha256 per file.
    payloads: optional {app_name: {relpath: bytes}} real payload files;
    default is a labelled synthetic placeholder (no QNX binary exists).
    payload_meta (phase 4, mdeck.payload): per-app licence policy,
    embedded in the manifest and re-validated by verify_staging_tree.

    QA phase 4: EVERYTHING (plan shape/train, payload structure,
    paths, file/dir conflicts, payload policy) is validated before
    the staging root is created or a byte is written -- previously a
    bad payload for the second app left a partial staging tree that
    then blocked every retry as "not empty", and malformed plans
    crashed with KeyError/FileExistsError/AttributeError instead of
    Refusal. Backslash/colon payload paths are refused: "..\\evil"
    is one harmless component on Linux but a traversal on the
    Windows installer side."""
    staging_root = _path(staging_root, "staging root")
    _check_local(staging_root, staging_root)
    if not isinstance(getattr(plan, "train", None), str) \
            or plan.train not in ACCEPTED_TRAINS:
        raise Refusal(f"staging train {getattr(plan, 'train', None)!r} "
                      "not in F90 profile; refusing")
    add = getattr(plan, "add", None)
    if not isinstance(add, (list, tuple)) or not add:
        raise Refusal("staging plan adds nothing; refusing empty staging")
    seen = set()
    for entry in add:
        if not isinstance(entry, (tuple, list)) or len(entry) != 2:
            raise Refusal(f"staging plan entry {entry!r} malformed")
        name, connector = entry
        app = BY_NAME.get(name) if isinstance(name, str) else None
        if app is None or connector != app.connector:
            raise Refusal(f"staging plan app {name!r}/{connector!r} "
                          "not in allocation; refusing")
        if name in seen:
            raise Refusal(f"staging plan duplicate app {name}")
        seen.add(name)
    if payloads is not None and not isinstance(payloads, dict):
        raise Refusal("payloads must be {app: {relpath: bytes}}")
    if payloads:
        unknown = set(payloads) - seen
        if unknown:
            raise Refusal(f"payloads for apps not being staged: "
                          f"{sorted(map(repr, unknown))} (refusing to "
                          "drop them silently)")
    # Build every app's file table in memory first (validation only).
    tables = {}
    for name, connector in add:
        app = BY_NAME[name]
        files = {f"{name}.manifest": manifest_xml(app).encode(),
                 f"{name}.xml": desc_xml(app).encode()}
        extra = (payloads or {}).get(name)
        if extra:
            if not isinstance(extra, dict):
                raise Refusal(f"payloads[{name}] is not a "
                              "{relpath: bytes} dict")
            for rel, data in extra.items():
                if not isinstance(rel, str) or not rel \
                        or "\\" in rel or ":" in rel or "\x00" in rel:
                    raise Refusal(f"payload path {rel!r} refused "
                                  "(backslash/colon/NUL/empty)")
                parts = Path(rel).parts
                if Path(rel).is_absolute() or not parts \
                        or any(part in (".", "..") for part in parts) \
                        or "/".join(parts) != rel:
                    raise Refusal(f"payload path {rel!r} escapes or is "
                                  "not normalised (./, //, trailing /)")
                if rel in files:
                    raise Refusal(f"payload {name}/{rel} would overwrite "
                                  "the generated manifest/DescFile")
                if not isinstance(data, (bytes, bytearray)):
                    raise Refusal(f"payload {name}/{rel} is not bytes")
                if len(data) > MAX_PAYLOAD_FILE_BYTES:
                    raise Refusal(f"payload {name}/{rel} "
                                  f"{len(data)}B over the "
                                  f"{MAX_PAYLOAD_FILE_BYTES}B cap")
                files[rel] = bytes(data)
        elif name == "MDeckAirplay":
            # QA phase 4: the generic placeholder gave the GPL
            # connector a payload.txt, contradicting notice-only.
            from . import payload as _payload
            files.update(_payload.payload_files(app))
        else:
            files["payload.txt"] = (
                f"SYNTHETIC placeholder payload for {name} "
                f"(connector {connector}); real QNX worker is a "
                "remainder item, never staged from this skeleton.\n"
            ).encode()
        if name == "MDeckAirplay":
            allowed = {"MDeckAirplay.manifest", "MDeckAirplay.xml",
                       "NOTICE-GPL.txt"}
            if set(files) - allowed:
                raise Refusal(
                    "MDeckAirplay is notice-only (GPL receiver "
                    f"excluded); refusing staged files "
                    f"{sorted(set(files) - allowed)}")
        if sum(len(d) for d in files.values()) \
                > MAX_PAYLOAD_TOTAL_BYTES:
            raise Refusal(f"payload for {name} over the "
                          f"{MAX_PAYLOAD_TOTAL_BYTES}B total cap")
        lowered = [r.lower() for r in files]
        if len(set(lowered)) != len(lowered):
            raise Refusal(f"payload paths for {name} collide "
                          "case-insensitively; refusing")
        rels = sorted(files)
        for i, a in enumerate(rels):
            for b in rels[i + 1:]:
                if b.startswith(a + "/"):
                    raise Refusal(f"payload {name}/{a} is both a file "
                                  f"and a directory of {name}/{b}")
        tables[name] = files
    apps_meta = [{"name": n, "connector": c, "weight": BY_NAME[n].weight}
                 for n, c in add]
    if payload_meta is not None:
        from . import payload as _payload
        problems = _payload.validate_payload_meta(payload_meta, apps_meta)
        if problems:
            raise Refusal("payload policy refused before staging: "
                          + "; ".join(problems))
    if staging_root.is_symlink():
        raise Refusal("staging root is a symlink; refusing")
    if staging_root.exists() and not staging_root.is_dir():
        raise Refusal(f"staging root {staging_root} is not a directory")
    if staging_root.exists() and any(staging_root.iterdir()):
        raise Refusal(f"staging root {staging_root} not empty; refusing "
                      "to stage over unknown content")
    staging_root.mkdir(parents=True, exist_ok=True)
    entries = {}
    for name, connector in add:
        d = staging_root / name
        d.mkdir()
        for rel, data in sorted(tables[name].items()):
            f = d / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(data)
            entries[f"{name}/{rel}"] = {"sha256": _sha256(data),
                                        "size": len(data)}
    manifest = {"format": 1, "train": plan.train,
                "apps": apps_meta,
                "files": entries}
    if payload_meta is not None:
        manifest["payload_policy"] = payload_meta
    (staging_root / STAGING_MANIFEST).write_text(
        json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    return manifest

def verify_staging_tree(staging_root):
    """Return list of problems ([] = intact). Catches byte tampering,
    missing/extra files, and -- even if hashes were recomputed by an
    attacker -- manifest connector/weight drift from the allocation.
    QA phase 3: structural tampering is also caught (format/train
    drift, pruned file entries hiding a deleted app folder, size
    lies, DescFile connector drift, non-dict manifest shapes that
    previously crashed or passed)."""
    if not isinstance(staging_root, (str, os.PathLike)):
        return [f"staging root {_short_repr(staging_root)} is not a path"]
    staging_root = Path(staging_root)
    # Phase 5: a symlinked staging root verified [] standalone
    # (publish refused it, verify alone lied). Refuse here too.
    if staging_root.is_symlink() or not staging_root.is_dir():
        return [f"staging root {staging_root} missing or symlink"]
    mf = staging_root / STAGING_MANIFEST
    if not mf.is_file() or mf.is_symlink():
        return [f"{STAGING_MANIFEST} missing"]
    try:
        manifest = json.loads(_read_regular_text(
            mf, MAX_STAGING_MANIFEST_BYTES, STAGING_MANIFEST))
    except Refusal as e:
        return [str(e)]
    except (ValueError, RecursionError) as e:
        return [f"{STAGING_MANIFEST} corrupt: {e}"]
    if not isinstance(manifest, dict) \
            or not isinstance(manifest.get("files"), dict) \
            or not isinstance(manifest.get("apps"), list):
        return [f"{STAGING_MANIFEST} corrupt: expected object with "
                "files{} and apps[]"]
    entries, apps = manifest["files"], manifest["apps"]
    problems = []
    if not apps:
        # QA phase 4: {"apps": [], "files": {}} verified [] and the
        # CLI printed "staging OK" for an empty tree.
        problems.append("staging manifest lists no apps (empty staging "
                        "is not OK)")
    if type(manifest.get("format")) is not int \
            or manifest.get("format") != 1:
        # True == 1 previously verified as format 1 (phase 6).
        problems.append(f"staging format {manifest.get('format')!r} != 1")
    if set(manifest) - {"format", "train", "apps", "files",
                        "payload_policy"}:
        problems.append("staging manifest unknown keys "
                        f"{sorted(set(manifest) - {'format', 'train', 'apps', 'files', 'payload_policy'})} "
                        "(smuggled fields are tamper)")
    if not isinstance(manifest.get("train"), str) \
            or manifest.get("train") not in ACCEPTED_TRAINS:
        # isinstance first: an unhashable train (list/dict, cycle-3
        # fuzz) crashed the dict lookup with TypeError.
        problems.append(f"staging train {manifest.get('train')!r} not "
                        "in F90 profile (accepted: "
                        f"{sorted(ACCEPTED_TRAINS)})")
    try:
        actual = snapshot_tree(staging_root)
    except OSError as e:
        return problems + [f"staging tree unreadable: {e}"]
    actual.pop(STAGING_MANIFEST, None)
    for rel, meta in sorted(entries.items()):
        if not isinstance(meta, dict) \
                or set(meta) != {"sha256", "size"} \
                or not isinstance(meta.get("sha256"), str) \
                or isinstance(meta.get("size"), bool) \
                or not isinstance(meta.get("size"), int) \
                or meta.get("size", -1) < 0:
            problems.append(f"staging entry {rel} malformed")
            continue
        if rel not in actual:
            problems.append(f"missing staged file {rel}")
        elif actual[rel] != meta["sha256"]:
            problems.append(f"hash mismatch (tampered?) {rel}")
        else:
            try:
                size = (staging_root / rel).stat().st_size
            except OSError:
                size = None  # deleted between snapshot and stat (race)
            if size != meta["size"]:
                problems.append(f"size mismatch (tampered?) {rel}")
    for rel in sorted(set(actual) - set(entries)):
        problems.append(f"extra unstaged file {rel}")
    # Phase 5: snapshot hashes files only, so an extra empty directory
    # (squatter folder) verified clean. Directories are part of the
    # staged shape: exactly the app folders + payload parents.
    want_dirs = set()
    for rel in entries:
        parts = rel.split("/")[:-1]
        for i in range(1, len(parts) + 1):
            want_dirs.add("/".join(parts[:i]))
    try:
        got_dirs = {str(d.relative_to(staging_root))
                    for d in staging_root.rglob("*")
                    if d.is_dir() and not d.is_symlink()}
    except OSError as e:
        got_dirs = set()
        problems.append(f"staging tree unreadable: {e}")
    for rel in sorted(got_dirs - want_dirs):
        problems.append(f"extra unstaged directory {rel}")
    for rel in sorted(want_dirs - got_dirs):
        problems.append(f"missing staged directory {rel}")
    seen_conn, seen_names = set(), set()
    for a in apps:
        if not isinstance(a, dict) \
                or set(a) != {"name", "connector", "weight"}:
            problems.append(f"staged app entry {_short_repr(a)} malformed")
            continue
        # isinstance first: unhashable name crashed BY_NAME.get (fuzz).
        app = BY_NAME.get(a.get("name")) \
            if isinstance(a.get("name"), str) else None
        if app is None:
            problems.append(f"unknown staged app {a.get('name')!r}")
            continue
        if app.name in seen_names:
            problems.append(f"duplicate staged app {app.name}")
        seen_names.add(app.name)
        if a.get("connector") != app.connector or a.get("weight") != app.weight:
            problems.append(f"{app.name}: staging manifest connector/weight "
                            f"{a.get('connector')}/{a.get('weight')} != "
                            f"allocation {app.connector}/{app.weight}")
        if app.connector in seen_conn:
            problems.append(f"duplicate staged connector {app.connector}")
        seen_conn.add(app.connector)
        # The app folder + its manifest/DescFile entries must exist in
        # the file table AND on disk: pruning entries must not hide a
        # deleted folder (QA phase 3).
        for rel in (f"{app.name}/{app.name}.manifest",
                    f"{app.name}/{app.name}.xml"):
            if rel not in entries:
                problems.append(f"{app.name}: {rel} not in staging "
                                "file table")
            if not (staging_root / rel).is_file():
                problems.append(f"{app.name}: staged file {rel} missing "
                                "on disk")
        man = staging_root / app.name / f"{app.name}.manifest"
        if man.is_file() and not man.is_symlink():
            try:
                p = parse_manifest(man.read_text(), app.name)
                if p.name != app.name or p.connector != app.connector:
                    problems.append(
                        f"{app.name}: manifest readback name/connector "
                        f"{p.name}/{p.connector} != {app.name}/{app.connector}")
            except Exception as e:  # Refusal or XML error: both tamper
                problems.append(f"{app.name}: manifest unreadable: {e}")
        desc = staging_root / app.name / f"{app.name}.xml"
        if desc.is_file() and not desc.is_symlink():
            # QA phase 4: substring checks were smuggleable --
            # <applicationWeight>999</...> plus the wanted string in
            # an XML comment verified clean after rehashing. Parse
            # the DescFile and compare element text exactly.
            try:
                droot = ET.fromstring(desc.read_text())
            except Exception as e:
                problems.append(f"{app.name}: DescFile unreadable: {e}")
                continue
            want = {"name": app.name,
                    "connector": str(app.connector),
                    "applicationWeight": str(app.weight)}
            if droot.tag != "DescFile":
                problems.append(f"{app.name}: DescFile root "
                                f"{droot.tag!r} != DescFile")
            for tag, value in want.items():
                els = droot.findall(tag)
                if len(els) != 1 or (els[0].text or "").strip() != value:
                    problems.append(
                        f"{app.name}: DescFile {tag} "
                        f"{[e.text for e in els]!r} != {value!r} "
                        "(drift/tamper)")
    for rel in sorted(entries):
        owner = rel.split("/", 1)[0] if "/" in rel else ""
        if owner not in seen_names:
            problems.append(f"staged file {rel} belongs to no listed app")
    # Notice-only AirPlay, UNCONDITIONALLY (QA phase 4: deleting
    # payload_policy from the manifest previously disabled this
    # check, so a rehashed GPL payload.txt verified clean).
    for a in apps:
        if isinstance(a, dict) and a.get("name") == "MDeckAirplay":
            for rel in sorted(set(entries) | set(actual)):
                if rel.startswith("MDeckAirplay/") and rel not in (
                        "MDeckAirplay/MDeckAirplay.manifest",
                        "MDeckAirplay/MDeckAirplay.xml",
                        "MDeckAirplay/NOTICE-GPL.txt"):
                    problems.append(
                        f"MDeckAirplay: staged file {rel} violates "
                        "notice-only GPL policy (no GPL payload staged)")
    if "payload_policy" in manifest:
        # Phase 4: licence policy is part of the verified contract.
        # The manifest is not self-hashed, so policy is re-derived
        # from the allocation and compared, like connector readback.
        from . import payload as _payload
        problems += _payload.validate_payload_meta(
            manifest["payload_policy"], apps)
        # Placeholder policy means EXACT canonical payload files:
        # a rehashed forged NOTICE/descriptor must not verify.
        for a in apps:
            # Phase 7 fuzz: a.get("name") == [] is unhashable and
            # crashed `not in BY_NAME` with TypeError instead of a
            # problems list. isinstance first, like the apps loop.
            if not isinstance(a, dict) \
                    or not isinstance(a.get("name"), str) \
                    or a.get("name") not in BY_NAME:
                continue
            app = BY_NAME[a["name"]]
            canon = _payload.payload_files(app)
            want_rels = {f"{app.name}/{app.name}.manifest",
                         f"{app.name}/{app.name}.xml"} | {
                             f"{app.name}/{r}" for r in canon}
            got_rels = {r for r in entries
                        if r.startswith(app.name + "/")}
            if got_rels != want_rels:
                problems.append(
                    f"{app.name}: staged files {sorted(got_rels)} != "
                    f"payload policy files {sorted(want_rels)}")
            for rel, data in canon.items():
                full = f"{app.name}/{rel}"
                if actual.get(full) != _sha256(data):
                    problems.append(
                        f"{app.name}: {rel} is not the canonical "
                        "placeholder/notice content (tamper?)")
    return problems

# Journalled publish rehearsal. Journal + lock live in backup_root;
# every move is a same-filesystem rename (checked), journal rewritten
# atomically after each move, so crash_after=k leaves a recoverable state.
JOURNAL_NAME = ".mdeck-transaction.json"
LOCK_NAME = ".mdeck-install.lock"

def _journal_path(backup_root):
    return Path(backup_root) / JOURNAL_NAME

def _write_journal(backup_root, journal):
    # QA p5c2: unlinking a pre-existing .tmp deleted whatever file
    # happened to sit there. Unique O_EXCL temp (never follows a
    # planted symlink/hardlink, never deletes a foreign file).
    fd, tmp_name = tempfile.mkstemp(
        dir=str(backup_root), prefix=JOURNAL_NAME + ".",
        suffix=".tmp")
    tmp = Path(tmp_name)
    try:
        # Cycle 2 fix: os.write may write partially (bundle builder
        # already looped); a truncated journal would strand recovery.
        view = memoryview((json.dumps(journal, indent=1,
                                       sort_keys=True)
                           + "\n").encode())
        while view:
            view = view[os.write(fd, view):]
        os.fsync(fd)  # journal must survive the crash it describes
    except BaseException:
        os.close(fd)
        tmp.unlink(missing_ok=True)
        raise
    os.close(fd)
    os.replace(tmp, _journal_path(backup_root))  # atomic on same fs

def _read_journal(backup_root):
    p = _journal_path(backup_root)
    if p.is_symlink():
        raise Refusal("transaction journal is a symlink; manual "
                      "inspection required, nothing moved")
    if not p.exists():
        return None
    if not p.is_file():
        # FIFO/device journal: planted, never a real journal;
        # previously read as "no journal" and recovery proceeded.
        raise Refusal("transaction journal is not a regular file; "
                      "manual inspection required, nothing moved")
    try:
        def _no_dup_keys(pairs):
            obj = {}
            for k, v in pairs:
                if k in obj:
                    raise ValueError(f"duplicate journal key {k!r}")
                obj[k] = v
            return obj
        journal = json.loads(_read_regular_text(
            p, MAX_STAGING_MANIFEST_BYTES, "transaction journal"),
            object_pairs_hook=_no_dup_keys)
    except Refusal:
        raise
    except (ValueError, RecursionError) as e:
        raise Refusal(f"transaction journal corrupt ({e}); manual "
                      "inspection required, nothing moved")
    # A tampered/corrupt journal must never steer recovery outside
    # backup_root or name foreign folders: backup_dir was previously
    # joined unchecked, so "../outside" moved a foreign folder into
    # Plugins/ during "recovery" (QA phase 3).
    # Cycle 2: exact shape. Missing keys defaulted to [] and extra
    # keys were ignored, so a truncated/planted journal could report
    # "recovered" having undone nothing. A real journal always has
    # exactly these six keys (publish_staging_local).
    if not isinstance(journal, dict) \
            or set(journal) != {"phase", "backup_dir", "retire",
                                "add", "retired_done",
                                "published_done"} \
            or journal.get("phase") not in ("publishing", "published"):
        raise Refusal("transaction journal corrupt (shape/phase); "
                      "manual inspection required, nothing moved")
    _component(journal.get("backup_dir"), "journal backup dir")
    if not re.fullmatch(r"MDeck-Backup-[A-Za-z0-9_.-]+",
                        journal["backup_dir"]) \
            or ".." in journal["backup_dir"]:
        raise Refusal("transaction journal corrupt (backup_dir not a "
                      "MDeck backup name); nothing moved")
    for key in ("retire", "add", "retired_done", "published_done"):
        names = journal.get(key, [])
        if not isinstance(names, list):
            raise Refusal(f"transaction journal corrupt ({key} not a "
                          "list); nothing moved")
        for n in names:
            _component(n, f"journal {key} entry")
        if len(set(names)) != len(names):
            raise Refusal(f"transaction journal corrupt (duplicate "
                          f"{key} entries); nothing moved")
    # QA phase 4: component-shape checks alone let a crafted journal
    # name ANY folder -- published_done=["NBT-AAD"] made recovery
    # move the foreign NBT-AAD folder into staging, retired_done
    # likewise into Plugins/. A real journal only ever names MDeck
    # adds and legacy folders the allocation supersedes, and the
    # *_done lists are subsets of them. Anything else is tamper.
    superseded = {n for a in APPS for n in a.supersedes}
    if not set(journal.get("add", [])) <= set(BY_NAME) \
            or not set(journal.get("retire", [])) <= superseded \
            or not set(journal.get("published_done", [])) \
                <= set(journal.get("add", [])) \
            or not set(journal.get("retired_done", [])) \
                <= set(journal.get("retire", [])) \
            or set(journal.get("add", [])) & set(journal.get("retire", [])):
        raise Refusal("transaction journal corrupt (names outside "
                      "MDeck adds / superseded legacy, or *_done not "
                      "a subset); nothing moved, foreign folders are "
                      "never journal entries")
    return journal

def _acquire_lock(backup_root):
    lock = _path(backup_root, "backup root") / LOCK_NAME
    if not lock.parent.is_dir():
        raise Refusal(f"backup root {lock.parent} missing; refusing")
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise Refusal("install lock held (or stale after a crash): "
                      "run recover_transaction / clear manually only "
                      "(upstream d42c09e stuck-lock lesson)")
    except OSError as e:
        raise Refusal(f"install lock {lock} cannot be taken ({e}); "
                      "refusing")
    os.write(fd, b"mdeck synthetic rehearsal\n"); os.close(fd)
    return lock

def _publish_state(plan, staging_root, plugins_dir, backup_root):
    """Snapshot of everything publish depends on, for TOCTOU comparison:
    staging hashes (verify + full tree snapshot), the whole Plugins/
    tree (inventory folders + every file hash, foreign included), the
    backup destination tree, and journal presence. The lock file is
    deliberately excluded: acquiring it is the one expected change
    between the preflight and post-lock snapshots."""
    backup = backup_root / plan.backup_dir
    return {
        "staging_problems": verify_staging_tree(staging_root),
        "staging": snapshot_tree(staging_root),
        "plugins": snapshot_tree(plugins_dir),
        "plugins_entries": sorted(
            (e.name, e.is_symlink(), e.is_dir())
            for e in plugins_dir.iterdir()) if plugins_dir.is_dir() else None,
        "backup": snapshot_tree(backup),
        "journal": _read_journal(backup_root) is not None,
    }

def _publish_preflight(plan, staging_root, plugins_dir, backup_root):
    """All publish preconditions, checked identically before the lock
    and again after it (cycle 3 TOCTOU fix). Returns the state snapshot
    the post-lock check must reproduce exactly."""
    problems = verify_staging_tree(staging_root)
    if problems:
        raise Refusal("staging verification failed, nothing published: "
                      + "; ".join(problems))
    for label, d in (("staging", staging_root), ("plugins", plugins_dir),
                     ("backup", backup_root)):
        if d.is_symlink() or not d.is_dir():
            raise Refusal(f"{label} dir {d} missing or symlink; refusing")
    # Rename atomicity requires one filesystem (upstream stage/publish
    # is same-volume on the HU; refuse a cross-device rehearsal).
    try:
        devs = {d.resolve().stat().st_dev
                for d in (staging_root, plugins_dir, backup_root)}
    except OSError as e:
        raise Refusal(f"cannot stat staging/Plugins/backup ({e}); refusing")
    if len(devs) != 1:
        raise Refusal("staging/Plugins/backup on different filesystems; "
                      "rename publish would not be atomic, refusing")
    backup = backup_root / plan.backup_dir
    for p in plan.retire:
        assert p.kind != "foreign", "foreign retire!"
        _component(p.folder, "retire folder")
        src = plugins_dir / p.folder
        if src.is_symlink() or not src.is_dir():
            raise Refusal(f"retire source {src} missing/symlink; refusing")
        if (backup / p.folder).exists() or (backup / p.folder).is_symlink():
            raise Refusal(f"backup destination {backup / p.folder} exists")
    for name, _ in plan.add:
        _component(name, "app name")
        if (plugins_dir / name).exists() or (plugins_dir / name).is_symlink():
            raise Refusal(f"destination {plugins_dir / name} already exists")
        if not (staging_root / name).is_dir() \
                or (staging_root / name).is_symlink():
            raise Refusal(f"staged folder {staging_root / name} missing")
    if _read_journal(backup_root) is not None:
        raise Refusal("existing transaction journal: recover or roll "
                      "back that transaction first")
    return _publish_state(plan, staging_root, plugins_dir, backup_root)

def publish_staging_local(plan, staging_root, plugins_dir, backup_root,
                          crash_after=None):
    """Publish a verified staging tree into a SYNTHETIC Plugins/ tree:
    preflight -> lock -> RE-VERIFY -> retire legacy to backup -> rename
    staged folders in -> journal phase=published. crash_after=k raises
    SimulatedCrash after k folder moves (rehearsal only).

    Cycle 3 TOCTOU fix: previously verification/preflight ran before
    the lock and the moves trusted it, so a mutation between preflight
    and lock (tampered staged payload, squatter folder, swapped retire
    contents, planted journal/backup destination) was published or
    retired unchecked. Now the full state -- staging hashes, Plugins/
    inventory tree, backup destination, journal absence -- is
    snapshotted at preflight and re-verified byte-for-byte after the
    lock is acquired; any change releases the lock and refuses before
    any move or journal write. Residual race, stated plainly: the lock
    is cooperative (upstream model), so an actor ignoring it could
    still mutate during the moves themselves; re-verification narrows
    the window from preflight->publish to the move sequence only."""
    _validate_plan(plan)
    staging_root = _path(staging_root, "staging root")
    plugins_dir = _path(plugins_dir, "plugins dir")
    backup_root = _path(backup_root, "backup root")
    _check_local(plugins_dir, backup_root)
    _check_local(staging_root, staging_root)
    before = _publish_preflight(plan, staging_root, plugins_dir, backup_root)
    lock = _acquire_lock(backup_root)
    try:
        after = _publish_preflight(plan, staging_root, plugins_dir,
                                   backup_root)
    except BaseException:
        lock.unlink(missing_ok=True)  # refused before any move/journal
        raise
    if after != before:
        lock.unlink(missing_ok=True)
        changed = sorted(k for k in before if before[k] != after[k])
        raise Refusal("state changed between preflight and install lock "
                      f"({', '.join(changed)}); refusing, nothing moved, "
                      "re-run from a fresh inventory")
    backup = backup_root / plan.backup_dir
    journal = {"phase": "publishing", "backup_dir": plan.backup_dir,
               "retire": [p.folder for p in plan.retire],
               "add": [n for n, _ in plan.add],
               "retired_done": [], "published_done": []}
    moves = [0]
    def moved():
        moves[0] += 1
        _write_journal(backup_root, journal)
        if crash_after is not None and moves[0] >= crash_after:
            raise SimulatedCrash(f"simulated crash after {moves[0]} moves")
    try:
        backup.mkdir(parents=True, exist_ok=True)
        _write_journal(backup_root, journal)
        if crash_after == 0:
            raise SimulatedCrash("simulated crash before any move")
        for p in plan.retire:
            (plugins_dir / p.folder).rename(backup / p.folder)
            journal["retired_done"].append(p.folder); moved()
        for name, _ in plan.add:
            (staging_root / name).rename(plugins_dir / name)
            journal["published_done"].append(name); moved()
        journal["phase"] = "published"
        _write_journal(backup_root, journal)
    except SimulatedCrash:
        raise  # lock + journal deliberately left for recover_transaction
    except BaseException:
        # Unexpected failure mid-publish: leave journal+lock for recovery
        # rather than guessing; caller runs recover_transaction.
        raise
    lock.unlink(missing_ok=True)
    return backup

def _undo_transaction(journal, staging_root, plugins_dir, backup_root):
    """Move published adds back to staging, retired folders back to
    Plugins/. Idempotent: already-undone steps are skipped. Foreign
    folders are never named in a journal, so never moved."""
    backup = _path(backup_root, "backup root") / journal["backup_dir"]
    if backup.is_symlink():
        # QA p5c2: roots were symlink-checked, the backup subdir was
        # not -- a symlinked MDeck-Backup-X moved an outside folder
        # into Plugins/ during recovery.
        return [f"{journal['backup_dir']}: backup dir is a symlink"]
    blocked = []
    for name in reversed(journal.get("published_done", [])):
        _component(name, "app name")
        src = _path(plugins_dir, "plugins dir") / name
        dst = _path(staging_root, "staging root") / name
        if src.is_symlink() or dst.is_symlink():
            blocked.append(f"{name}: symlink in the way")
        elif src.exists() and not dst.exists():
            _path(staging_root, "staging root").mkdir(
                parents=True, exist_ok=True)
            src.rename(dst)
        elif src.exists() and dst.exists():
            blocked.append(f"{name}: both Plugins/ and staging copies "
                           "exist")
        elif not src.exists() and not dst.exists():
            # QA p5c2: both copies missing reported "recovered"
            # with the folder simply gone (false success/data loss).
            blocked.append(f"{name}: neither Plugins/ nor staging "
                           "copy exists (folder lost?)")
    for folder in reversed(journal.get("retired_done", [])):
        _component(folder, "retire folder")
        src = backup / folder
        dst = _path(plugins_dir, "plugins dir") / folder
        if src.is_symlink() or dst.is_symlink():
            blocked.append(f"{folder}: symlink in the way")
        elif src.exists() and not dst.exists():
            src.rename(dst)
        elif src.exists() and dst.exists():
            blocked.append(f"{folder}: both backup and Plugins/ "
                           "copies exist")
        elif not src.exists() and not dst.exists():
            blocked.append(f"{folder}: neither backup nor Plugins/ "
                           "copy exists (folder lost?)")
    return blocked

def _refuse_symlink_roots(*roots):
    # QA p5: publish preflight refused symlinked roots, recover/
    # rollback did not -- a crafted journal + symlinked Plugins/
    # root moved folders outside the intended tree.
    for d in roots:
        if _path(d, "root").is_symlink():
            raise Refusal(f"root {d} is a symlink; refusing to move "
                          "folders through it")

def recover_transaction(staging_root, plugins_dir, backup_root):
    """Crash recovery: undo a partial publish to the exact pre-state.
    Returns 'recovered' or 'nothing-to-recover' (idempotent). A fully
    published transaction is NOT undone here -- that is rollback."""
    _check_local(plugins_dir, backup_root)
    _check_local(staging_root, staging_root)  # QA p4: was unchecked
    _refuse_symlink_roots(staging_root, plugins_dir, backup_root)
    journal = _read_journal(backup_root)
    if journal is None:
        # Phase 6: previously this deleted the install lock. With
        # no journal, a present lock is either a publish in its
        # lock->journal window or a stale crash lock; deleting it
        # under a live publish breaks mutual exclusion. Leave it
        # and say so (manual clear, upstream d42c09e lesson).
        if (_path(backup_root, "backup root") / LOCK_NAME).exists():
            return "lock-held-no-journal"
        return "nothing-to-recover"
    if journal.get("phase") == "published":
        return "published-rollback-required"
    blocked = _undo_transaction(journal, staging_root, plugins_dir,
                                backup_root)
    if blocked:
        # Never report "recovered" (or drop the journal) when the
        # pre-state was not restored (QA phase 3).
        raise Refusal("recovery blocked, journal kept for manual "
                      "inspection: " + "; ".join(blocked))
    _journal_path(backup_root).unlink(missing_ok=True)
    (_path(backup_root, "backup root") / LOCK_NAME).unlink(
        missing_ok=True)
    return "recovered"

def rollback_published(staging_root, plugins_dir, backup_root):
    """Roll back a completed publish: adds return to staging (hashes
    re-verifiable there), retired legacy returns to Plugins/."""
    _check_local(plugins_dir, backup_root)
    _check_local(staging_root, staging_root)  # QA p4: was unchecked
    _refuse_symlink_roots(staging_root, plugins_dir, backup_root)
    journal = _read_journal(backup_root)
    if journal is None:
        return "nothing-to-rollback"
    if journal.get("phase") != "published":
        return recover_transaction(staging_root, plugins_dir, backup_root)
    lock = _acquire_lock(backup_root)
    try:
        blocked = _undo_transaction(journal, staging_root, plugins_dir,
                                    backup_root)
    finally:
        lock.unlink(missing_ok=True)
    if blocked:
        raise Refusal("rollback blocked, journal kept for manual "
                      "inspection: " + "; ".join(blocked))
    _journal_path(backup_root).unlink(missing_ok=True)
    return "rolled-back"
