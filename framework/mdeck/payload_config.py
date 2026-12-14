"""Phase 10 (Team 1 improvement): how far twin-bank presentation and
the F90 36-ECU registry get into the installable payload through
config/resource routes only -- no QNX compile, no binary patch.

PC-only logic. Nothing here connects to a car, stages a bundle, or
edits installer code; the coordinator integrates the proven config
files (units.prefs seed, optional TuningOwlFS extra) into the bundle.

Evidence base (read as text; upstream binaries never executed here):
- OwlDrive health_units.h: 76 candidate addresses (HU_ADDR), first 12
  primary; health_data.c health_units_load/units_learn/
  health_scan_struct: units.prefs beside the app, format
  "U3 <count> <one char per candidate>" ('1' fitted, '0' not fitted,
  '?' unknown, 'm' silent once); present==0 is never asked, a fitted
  unit that goes silent stays fitted and shows no-answer.
  libHealthOwlFS.cpp: health_dtc_dir(kRoot) in onInit, units reload
  in startScan/joinScan; constructor loads before onInit (default
  HealthOwl path), so pre-first-scan tiles use stale present[].
- OwlDrive tuning_data.c: DME2 0x13 knock slots 5-8 read only on the
  knock page / speed mode 0, only when hsfz_dme_cylinders()==8
  (hsfz_core.c family table incl. S63 index); misfire counters are
  all read from 0x12; every gauge DID is 0x12-only. UNPROVEN on car.
- CalgonDD collector.c: exhaust flap already twin-DME (0x13 gets the
  same command after 0x12 answers); boost collector is 0x12-only;
  boost_signals.def STFT/LTFT B1/B2 are OBD values from 0x12.
- CalgonDD mstrobe_worker.c/mstrobe.cpp: MSTROBE_GATES is a
  compile-time macro (default 0); no config file, env var or argv
  flag enables the Park/speed gate in the shipped build. The only
  files read are MStrobe-badge (letters) and MStrobe-buttons
  (pattern ids); DescFile text is presentation only.
"""
import re

from . import registry
from .f90logic import DME_LEFT, DME_RIGHT

# OwlDrive HU_ADDR candidate order (health_units.h, v2.34 pin).
# Order is load-bearing: units.prefs chars index into this list.
OWL_CANDIDATES = (
    0x12, 0x18, 0x29, 0x40, 0x01, 0x30, 0x19, 0x60,
    0x10, 0x5E, 0x07, 0x13, 0x43, 0x44, 0x0D, 0x78,
    0x6D, 0x63, 0x67, 0x61, 0x56, 0x76, 0x22, 0x06,
    0x2C, 0x6E, 0x69, 0x6A, 0x7B, 0x5D, 0x21, 0x08,
    0x23, 0x2B, 0x39, 0x4F, 0x65, 0x1B, 0x2E, 0x14,
    0x3A, 0x37, 0x71, 0x57, 0x4B, 0x26, 0x68, 0x20,
    0x28, 0x2A, 0x25, 0x04, 0x02, 0x54, 0x55, 0x0B,
    0x0F, 0x5F, 0x3F, 0x2D, 0x53, 0x59, 0x5A, 0x5B,
    0x17, 0x1A, 0x1C, 0x1E, 0x05, 0x3C, 0x3D, 0x11,
    0x1D, 0x32, 0x45, 0x49,
)
OWL_PRIMARY_N = 12
assert len(OWL_CANDIDATES) == 76 and len(set(OWL_CANDIDATES)) == 76
# Every F90 registry ECU is an OwlDrive candidate (checked Phase 10):
# that is what makes an exact-36 config seed possible at all.
assert {e.address for e in registry.ECUS} <= set(OWL_CANDIDATES)


# ----------------------------------------------------------------------
# 1. HealthOwlFS units.prefs: F90-exact 36-ECU scan by config seed
# ----------------------------------------------------------------------

def units_prefs_seed(mode="exact"):
    """units.prefs file content for HealthOwlFS/ on the maintainer's F90.

    exact:     '1' for the 36 registry ECUs, '0' for the other 40
               candidates. Full scan asks exactly the 36; primary
               asks the 11 of the upstream primary-12 that this car
               has (0x07 SME excluded, 0x13 DME-left included).
               This is a fitted-list assertion from the car-proven
               registry (ProTool/MCoding 36/36), NOT learned-skip:
               a seeded '1' that goes silent stays fitted and shows
               no-answer; a seeded '0' is never asked, so deleting
               units.prefs is the documented re-discovery path.
    discovery: '1' for the 36, '?' elsewhere. First full scan asks
               all 76 candidates and upstream learning then marks
               silent non-registry units 'm', then '0' after a
               second qualifying scan. Slower, self-correcting if
               the registry is ever wrong about a fitted unit.
    """
    reg = {e.address for e in registry.ECUS}
    if mode == "exact":
        chars = "".join("1" if a in reg else "0"
                        for a in OWL_CANDIDATES)
    elif mode == "discovery":
        chars = "".join("1" if a in reg else "?"
                        for a in OWL_CANDIDATES)
    else:
        raise ValueError(f"unknown seed mode {mode!r}")
    return f"U3 {len(OWL_CANDIDATES)} {chars}\n"


def parse_units_prefs(text):
    """Mirror upstream health_units_load() acceptance exactly.

    Returns list of 76 present values (1 fitted / 0 not fitted /
    -1 unknown) plus miss flags, or None when upstream would ignore
    the file (bad header / count mismatch = start over, all unknown).
    Chars other than '1'/'0' load as unknown; 'm' also sets miss.
    """
    if not isinstance(text, str):
        return None
    buf = text[:16 + len(OWL_CANDIDATES) - 1]
    if len(buf) < 6 or not buf.startswith("U3 "):
        return None
    at, cnt = 3, 0
    while at < len(buf) and buf[at].isdigit():
        cnt = cnt * 10 + int(buf[at])
        at += 1
    if cnt != len(OWL_CANDIDATES) or at >= len(buf) or buf[at] != " ":
        return None
    at += 1
    present, miss = [], []
    for e in range(len(OWL_CANDIDATES)):
        ch = buf[at + e] if at + e < len(buf) else ""
        present.append(1 if ch == "1" else 0 if ch == "0" else -1)
        miss.append(ch == "m")
    return present, miss


def healthowl_asked(present, full=True):
    """Addresses health_scan_struct would ask, in candidate order."""
    n = len(OWL_CANDIDATES) if full else OWL_PRIMARY_N
    return [OWL_CANDIDATES[i] for i in range(n) if present[i] != 0]


def healthowl_learn(present, miss, answered):
    """Mirror upstream units_learn(). answered: addr -> True/False
    for asked units (absent = not asked). Returns (present, miss,
    changed). A fitted unit never un-fits on silence; an unknown
    unit needs two silent scans each with >=5 answers elsewhere
    before it is marked not-fitted."""
    present, miss = list(present), list(miss)
    yes = sum(1 for v in answered.values() if v)
    changed = False
    for i, addr in enumerate(OWL_CANDIDATES):
        if addr not in answered:
            continue
        if answered[addr] and present[i] != 1:
            present[i], miss[i], changed = 1, False, True
        elif not answered[addr] and present[i] == -1 and yes >= 5:
            if miss[i]:
                present[i] = 0
            else:
                miss[i] = True
            changed = True
    return present, miss, changed


def healthowl_tiles(present, counts=None):
    """Tile addresses libHealthOwlFS render() would show.

    counts: addr -> count code (-3 not fitted, -2 not asked,
    -1 silent/refused, >=0 fault count); default is the pre-scan
    state startScan/constructor installs. Cap 42 tiles upstream.
    NOTE the constructor loads units.prefs from the default
    HealthOwl path before onInit points at HealthOwlFS, so the
    pre-first-scan tile set on the car is the stale-present set
    (primary 12), not this function's seeded set, until startScan
    or joinScan reloads. The scan itself always reloads first.
    """
    if counts is None:
        counts = {a: (-3 if present[i] == 0 else -2)
                  for i, a in enumerate(OWL_CANDIDATES)}
    tiles = []
    for i, addr in enumerate(OWL_CANDIDATES):
        c = counts.get(addr, -2)
        if c == -3:
            continue
        if c == -2 and i >= OWL_PRIMARY_N and present[i] != 1:
            continue
        tiles.append(addr)
        if len(tiles) >= 42:
            break
    return tiles


# ----------------------------------------------------------------------
# 2. Twin-bank presentation: what config-route payloads may claim
# ----------------------------------------------------------------------

# channel -> (addresses actually read, source app, caveat)
CHANNEL_SOURCES = {
    "boost": ((DME_RIGHT,), "MBoost collector / TuningOwlFS",
              "0x13 boost never read by any shipped payload"),
    "knock": ((DME_RIGHT, DME_LEFT), "TuningOwlFS knock page",
              "bank-2 slots 5-8 from 0x13 DID 4000, knock page or "
              "speed mode 0 only, V8 family-detect gated, "
              "UNPROVEN on a car (upstream comment)"),
    "misfire": ((DME_RIGHT,), "TuningOwlFS",
                "all 8 counters read from 0x12; cyl 5-8 values on a "
                "twin-DME car are not bank-2 data"),
    "fuel-trim": ((DME_RIGHT,), "MBoost STFT/LTFT B1/B2 (OBD)",
                  "bank 1/2 trims reported by 0x12 over OBD; not a "
                  "0x13 read, scaling unproven on S63"),
    "exhaust-flap": ((DME_RIGHT, DME_LEFT), "CalgonDD collector",
                     "same command to 0x13 after 0x12 answers; "
                     "result reported is 0x12's"),
    "exhaust-flap-owl": ((DME_RIGHT,), "ExhaustOwl extra 118",
                         "single-DME; prefer CalgonDD flap path"),
    "fault-scan": ((DME_RIGHT, DME_LEFT), "HealthOwlFS + seed",
                   "both DMEs in the exact-36 asked set"),
}


def claim_level(channel):
    """'twin' only when both DMEs are actually read for that
    channel; 'single' when only 0x12 is; never upgrade a label."""
    if channel not in CHANNEL_SOURCES:
        raise ValueError(f"unknown channel {channel!r}")
    addrs = CHANNEL_SOURCES[channel][0]
    if set(addrs) == {DME_RIGHT, DME_LEFT}:
        return "twin"
    return "single"


def bank_presentation(reading):
    """Honest two-bank display lines from a BalanceReading.

    Unknown stays '--' per bank; a single fresh bank is shown as
    that bank only, never as headline/whole-engine. This is the
    label discipline any config-route screen (DescFile text,
    menu title) must follow for single-DME payloads too.
    """
    def fmt(v):
        return "--" if v is None else f"{v:.1f}"
    lines = [
        f"Bank right 0x12: {fmt(reading.gauge_right_kpa)} kPa",
        f"Bank left  0x13: {fmt(reading.gauge_left_kpa)} kPa",
    ]
    if reading.headline_kpa is None:
        lines.append("Headline: -- (both banks required)")
    else:
        lines.append(
            f"Headline (lower bank): {reading.headline_kpa:.1f} kPa")
    if reading.delta_abs_kpa is not None:
        lines.append(f"Delta: {reading.delta_abs_kpa:.1f} kPa"
                     + (f" ({reading.delta_pct:.1f}%)"
                        if reading.delta_pct is not None else ""))
    lines.append(f"Status: {reading.status}")
    return lines


def single_bank_label(app, channel="boost"):
    """Menu/DescFile label that does not overclaim a single-DME app."""
    if claim_level(channel) == "twin":
        return f"{app} (both banks)"
    return f"{app} (bank right 0x12 only)"


# ----------------------------------------------------------------------
# 3. MStrobe gate options in the shipped (gates-OFF) build
# ----------------------------------------------------------------------

STROBE_GATE_ROUTES = (
    {"route": "config file / env / argv in shipped build",
     "verdict": "none exists",
     "evidence": "MSTROBE_GATES compile-time macro, default 0 "
                 "(mstrobe_worker.c:83-84, mstrobe.cpp:24-25, "
                 "build.sh:99); worker reads only MStrobe-badge, "
                 "plugin reads MStrobe-buttons; argv --track only "
                 "skips a gate that is compiled out; Track OPTION "
                 "handler compiled out (mstrobe.cpp:725)"},
    {"route": "DescFile / menu text warning",
     "verdict": "presentation only, do it",
     "evidence": "menu text/weight is config (installable-routes "
                 "route 4); label 265 'Strobe (parked only)' and "
                 "keep the in-app 'No Park or speed check' status "
                 "truthful; warns, does not gate"},
    {"route": "wrapper script replacing mstrobe-qnx",
     "verdict": "unproven, not recommended this phase",
     "evidence": "plugin execs the worker path with --host/pattern "
                 "argv and reads result bytes on a pipe; STOP kills "
                 "the child. A shell wrapper would need HU /bin/sh, "
                 "exec-format, pipe and kill/hand-back semantics "
                 "all verified parked; SaveDiag ships a .sh worker "
                 "upstream so shell exists in principle, but a "
                 "wrapper that delays/fails hand-back is worse "
                 "than no gate. Needs its own parked proof."},
    {"route": "binary patch of shipped worker/plugin",
     "verdict": "rejected",
     "evidence": "gate call sites are constant-folded out "
                 "(MSTROBE_GATES && !track); no dormant branch to "
                 "flip is proven, and patching would break hash "
                 "provenance/licence-notice integrity of the "
                 "carved MIT payload"},
    {"route": "SDP rebuild with MSTROBE_GATES=1",
     "verdict": "the real fix",
     "evidence": "upstream-supported flag (build.sh env); also "
                 "restores Track OPTION; DA2E Park encoding still "
                 "needs the maintainer's car capture before trusting it"},
    {"route": "parked discipline + label (status quo)",
     "verdict": "ship this until SDP",
     "evidence": "full write capability stands per the maintainer direction; "
                 "INSTALL.md + menu label state gates OFF plainly"},
)


def strobe_gate_routes():
    return [dict(r) for r in STROBE_GATE_ROUTES]


# ----------------------------------------------------------------------
# 4. HealthOwlFS load-risk reduction (first-open sequence support)
# ----------------------------------------------------------------------

def healthowl_load_sequence():
    """Ordered parked first-open steps that minimise blast radius.

    Basis: HealthOwlFS is early-beta on W20204I (built against
    Y21432J/T21424I framework pair; symbol-subset evidence only,
    docs/installable-routes.md route 1). fsrender additionally
    needs libscreen.so.1 from the HU system. The plugin
    constructor/onInit do no diagnostic I/O (gateway file read and
    scan start only on button press), BUT onInit calls
    hsfz_bridge_prewarm(): 12 s after iDrive start it looks for a
    diagbridge binary in ANY plugin folder (bridge_locate scans
    Plugins/*) and spawns the first one found -- the bundle
    excludes diagbridge, so a foreign/pre-existing OwlDrive
    diagbridge on the HU would be adopted and would open the MOST
    tunnel next to NBT-AAD. No config disables this
    (hsfz_bridge_cfg is never called by shipped apps). Inventory
    must check for foreign diagbridge before first start.
    """
    return [
        "verify HU framework hashes match the W20204I/V20153I pair "
        "before staging (installer gate, INSTALL.md)",
        "inventory Plugins/* for any foreign diagbridge binary: "
        "HealthOwlFS prewarm will spawn the first one it finds "
        "(MOST tunnel, NBT-AAD contention); none may exist, or "
        "the maintainer accepts the cable-free route explicitly",
        "stage 264 HealthOwlFS alone first (not the full 260-270 "
        "set); keep backup/rollback rehearsed and foreign "
        "NBT-AAD folder untouched",
        "first open with gateway unreachable: menu entry, page "
        "render and fsrender surface must appear with no scan "
        "started; a load failure here is framework/ABI, not diag",
        "confirm screen.txt 1440 540 took effect (full-screen "
        "grid geometry) before any scan",
        "primary scan next (exact seed: 11 units asked, incl. "
        "both DMEs, excl. 0x07 SME): proves HSFZ + lease + "
        "units.prefs seed in one short run",
        "full scan last (exact seed: exactly the 36 registry "
        "ECUs asked, 36 tiles after joinScan reload); compare "
        "answered set against registry, silence = no-answer, "
        "never absent",
        "only then stage the remaining default set; if 264 fails "
        "to load, rollback 264 alone and the rest of the bundle "
        "is unaffected (CalgonDD/iDriveDeck pair is the maintainer's exact "
        "framework pair)",
    ]


# ----------------------------------------------------------------------
# 5. Phase 11: exact-36 presentation routes within config (limits)
# ----------------------------------------------------------------------

# OwlDrive HU_SHORT/HU_LONG for the 36 registry addresses, in
# candidate order (health_units.h, MIT). These compiled-in names are
# what the shipped tiles/detail panel will actually show; no config
# file renames a tile. Note the honest mismatches vs the registry:
# 0x13 is "DME 2"/"ENGINE 2" (not left), 0x5D is "FRONT CAMERA",
# 0x08 is "LCW" although the registry unit is radar rear right.
OWL_TILE_NAMES = {
    0x12: ('DME', 'ENGINE'), 0x18: ('EGS', 'TRANSMISSION'),
    0x29: ('DSC', 'STABILITY CONTROL'), 0x40: ('BDC', 'BODY'),
    0x01: ('ACSM', 'AIRBAG'), 0x30: ('EPS', 'STEERING'),
    0x19: ('LMV', 'TRANSFER CASE'),
    0x60: ('KOMBI', 'INSTRUMENT CLUSTER'), 0x10: ('ZGW', 'GATEWAY'),
    0x5E: ('GWS', 'GEAR SELECTOR'), 0x13: ('DME 2', 'ENGINE 2'),
    0x43: ('FLM L', 'HEADLIGHT LEFT'),
    0x44: ('FLM R', 'HEADLIGHT RIGHT'), 0x0D: ('HKFM', 'TAILGATE'),
    0x78: ('IHKA', 'CLIMATE'), 0x6D: ('SEAT D', 'SEAT DRIVER'),
    0x63: ('HU', 'HEAD UNIT'), 0x67: ('ZBE', 'IDRIVE CONTROLLER'),
    0x61: ('ATM', 'TELEMATICS (ATM)'), 0x56: ('FZD', 'ROOF PANEL'),
    0x76: ('VDP', 'VERTICAL DYNAMICS'),
    0x22: ('SAS', 'DRIVER ASSISTANCE'), 0x06: ('ICAM', 'CAMERA'),
    0x2C: ('PDC', 'PARKING SENSORS (USS / PMA)'),
    0x6E: ('SEAT P', 'SEAT PASSENGER'),
    0x5D: ('KAFAS', 'FRONT CAMERA'), 0x21: ('RADAR', 'FRONT RADAR'),
    0x08: ('LCW', 'LANE CHANGE WARNING'), 0x37: ('AMP', 'AMPLIFIER'),
    0x20: ('SRR FR', 'RADAR FRONT RIGHT'),
    0x28: ('SRR FL', 'RADAR FRONT LEFT'),
    0x2A: ('SRR RL', 'RADAR REAR LEFT'),
    0x0F: ('GSD', 'DIFFERENTIAL LOCK'),
    0x3F: ('ASD', 'ACTIVE SOUND'),
    0x53: ('SPN FL', 'SEAT PNEUMATICS FRONT LEFT'),
    0x59: ('SPN FR', 'SEAT PNEUMATICS FRONT RIGHT'),
}
assert set(OWL_TILE_NAMES) == {e.address for e in registry.ECUS}


def exact36_presentation():
    """What the seeded HealthOwlFS presentation will show, tile by
    tile, and the bounded config routes around it. Presentation
    facts (libHealthOwlFS.cpp render/startScan, health_data.c):
    tiles in candidate order, cap 42 (36 fits), detail shows at
    most HS_CODES=16 codes per ECU four at a time, description
    text only from optional dtc_<AA>.txt (user's own ISTA export,
    never bundled), VIN/readiness on the info page with no config
    switch to hide it. Primary scan asks 11, not MDeck quick-17."""
    present, _miss = parse_units_prefs(units_prefs_seed("exact"))
    tiles = healthowl_tiles(present)
    primary = healthowl_asked(present, full=False)
    quick = [e.address for e in registry.ECUS if e.primary]
    return {
        "tiles": [{"address": a, "short": OWL_TILE_NAMES[a][0],
                   "long": OWL_TILE_NAMES[a][1],
                   "registry_name": registry.BY_ADDR[a].name,
                   "sgdb": registry.BY_ADDR[a].sgdb}
                  for a in tiles],
        "tile_count": len(tiles), "tile_cap": 42,
        "primary_asked": primary,
        "quick17_not_in_primary": [a for a in quick
                                   if a not in primary],
        "primary_not_in_quick17": [a for a in primary
                                   if a not in quick],
        "codes_shown_per_ecu_cap": 16,
        "config_routes": [
            "units.prefs exact seed (asked set + post-scan tiles)",
            "dtc_<AA>.txt fault descriptions from the user's own "
            "ISTA export only (validate_dtc_text; no BMW texts "
            "bundled, none shipped)",
            "screen.txt 1440 540 geometry, gateway-ip.txt host",
            "DescFile menu label/weight (installer config)",
        ],
        "not_config": [
            "tile names/order (HU_SHORT/HU_LONG compiled in; "
            "0x13 shows DME 2, 0x08 shows LCW)",
            "primary set/order (HU_PRIMARY_N=12 compiled in)",
            "group/single/faulty-only selective modes, registry "
            "names/SGBD labels, scan-age UI (SDP build)",
            "VIN/readiness info page (no hide switch)",
            "pre-first-scan tiles: constructor loads units.prefs "
            "from the default HealthOwl path before onInit, so "
            "first-open tiles are the stale primary-12 set until "
            "startScan/joinScan reloads the seeded file",
        ],
    }


def validate_dtc_text(text):
    """Validate one dtc_<AA>.txt body against upstream
    health_dtc_text() parsing (health_data.c): lines
    "CCCCCC<TAB>text", sorted ascending by code (lookup stops at
    the first greater code, so an unsorted file silently hides
    entries), fgets line cap 200 bytes, description stored in a
    112-byte buffer (HS_TLEN) and rendered in 48-char fields.
    Returns (ok, problems). Content provenance is the caller's:
    this checks shape only, never that a text is correct, and no
    description file ships in the bundle."""
    problems = []
    if not isinstance(text, str):
        return False, ["dtc text is not a string"]
    prev = -1
    for n, line in enumerate(text.splitlines(), 1):
        if len(line.encode("utf-8", "replace")) > 198:
            problems.append(f"line {n}: >198 bytes, upstream fgets "
                            "splits it and the tail parses as a "
                            "bogus entry")
        if len(line) < 8 or line[6] != "\t":
            problems.append(f"line {n}: not CCCCCC<TAB>text")
            continue
        try:
            code = int(line[:6], 16)
        except ValueError:
            problems.append(f"line {n}: code is not 6 hex digits")
            continue
        if code <= prev:
            problems.append(f"line {n}: codes not strictly "
                            "ascending (lookup breaks early; "
                            "later entries unreachable)")
        prev = code
        desc = line[7:]
        if not desc.strip():
            problems.append(f"line {n}: empty description")
        if len(desc.encode("utf-8", "replace")) > 111:
            problems.append(f"line {n}: description >111 bytes, "
                            "truncated by HS_TLEN buffer")
        if "\t" in desc:
            problems.append(f"line {n}: tab inside description")
    return not problems, problems


def build_dtc_text(mapping):
    """Sorted dtc_<AA>.txt body from a user-supplied {code: text}
    mapping (their own ISTA export). Raises on anything
    validate_dtc_text would reject; ships no texts of its own."""
    lines = []
    for code in sorted(mapping):
        if type(code) is not int or not 0 <= code <= 0xFFFFFF:
            raise ValueError(f"DTC code {code!r} is not 24-bit")
        lines.append(f"{code:06X}\t{mapping[code]}")
    text = "\n".join(lines) + ("\n" if lines else "")
    ok, problems = validate_dtc_text(text)
    if not ok:
        raise ValueError("; ".join(problems))
    return text


# ----------------------------------------------------------------------
# 6. Phase 11: twin-bank bounded routes (what config can/cannot do)
# ----------------------------------------------------------------------

def twin_bank_routes():
    """Bounded twin-bank presentation routes in the shipped
    payload, per channel. No config file in any of the three
    suites selects a DME address (prefs cover units/rows/speed/
    colours/gateway/screen), so every route below is either an
    upstream behaviour that already reads 0x13 or a label that
    stops a single-bank screen overclaiming."""
    return [
        {"channel": ch, "claim": claim_level(ch),
         "addresses": list(src[0]), "source": src[1],
         "caveat": src[2],
         "label": single_bank_label("Gauges", ch)
         if ch == "boost" else None}
        for ch, src in CHANNEL_SOURCES.items()
    ] + [
        {"channel": "bank-balance-headline", "claim": "none",
         "addresses": [], "source": "host f90logic only",
         "caveat": "no shipped payload reads 0x13 boost; "
                   "headline/delta/alert need the SDP build",
         "label": None},
        {"channel": "cbs-oil", "claim": "single",
         "addresses": [DME_RIGHT], "source": "MService CBS",
         "caveat": "0x13 CBS mirroring is a capture question "
                   "(mdeck.capture twin probe); reset routes "
                   "to 0x12 only until proven otherwise",
         "label": None},
        {"channel": "da2e-selector-witness", "claim": "probe",
         "addresses": [DME_RIGHT, DME_LEFT],
         "source": "capture plan (mdeck.capture)",
         "caveat": "5542 gate witness is 0x12; 0x13 is a "
                   "sidedness probe, never copied across",
         "label": None},
    ]


# ----------------------------------------------------------------------
# 7. Phase 11: MStrobe shipped-OFF gate alternatives, proven limits
# ----------------------------------------------------------------------

def strobe_gate_limits():
    """Why each non-SDP alternative cannot gate the shipped
    MStrobe, stated as testable limits (extends
    strobe_gate_routes with the failure mode of each route)."""
    return [
        {"route": "menu label 'Strobe (parked only)'",
         "can_block_actuation": False,
         "limit": "DescFile text is presentation; the plugin "
                  "handlers and worker spawn are unchanged, a "
                  "tap still actuates at any speed"},
        {"route": "MStrobe-buttons / MStrobe-badge files",
         "can_block_actuation": False,
         "limit": "pattern ids and badge letters only; no "
                  "gate key is parsed (mstrobe.cpp/worker)"},
        {"route": "argv --track / environment",
         "can_block_actuation": False,
         "limit": "--track only skips a gate that is compiled "
                  "out; no env var is read for gating"},
        {"route": "wrapper script as mstrobe-qnx",
         "can_block_actuation": "unproven",
         "limit": "must preserve exec argv, result-pipe "
                  "protocol and STOP kill/hand-back exactly on "
                  "unverified HU shell semantics; a wrapper "
                  "that delays hand-back is worse than no gate; "
                  "needs its own parked proof before shipping"},
        {"route": "binary patch",
         "can_block_actuation": False,
         "limit": "gate call sites constant-folded out "
                  "(MSTROBE_GATES && !track); no dormant branch "
                  "proven; breaks carved-payload provenance"},
        {"route": "SDP rebuild MSTROBE_GATES=1 + DA2E capture",
         "can_block_actuation": True,
         "limit": "the real fix; Park witness still needs "
                  "the maintainer's car capture (mdeck.capture) before "
                  "the compiled gate can be trusted"},
    ]


# ----------------------------------------------------------------------
# 8. Phase 11: HealthOwlFS load-risk reduction, logic side
# ----------------------------------------------------------------------

def gateway_ip_verdict(text):
    """Mirror OwlDrive gw_resolve(): a valid IPv4 dotted-quad in
    gateway-ip.txt pins the gateway; anything else (missing,
    'auto', garbage) means HSFZ auto-discovery + fallback.
    Returns (mode, host) -- garbage silently becoming discovery
    is exactly the load-risk this surfaces before staging."""
    if not isinstance(text, str):
        return "auto", "auto"
    # Upstream reads %15s: the token is truncated at 15 chars
    # before inet_pton (gw_resolve.h).
    tok = text.split()[0][:15] if text.split() else ""
    parts = tok.split(".")
    if len(parts) == 4 and all(p.isdigit() and len(p) <= 3
                               and int(p) <= 255 for p in parts):
        return "pinned", tok
    return "auto", "auto"


def screen_txt_verdict(text):
    """Mirror OwlDrive fs_session.h exactly: panel defaults to
    1440x540; screen.txt only overrides when fscanf("%d %d")
    reads exactly 1280 480 or 1920 720.  Missing/unreadable/
    garbage/other content therefore leaves THIS car's 1440x540
    (upstream-safe, not a finding); a present 1280x480/1920x720
    override is the real geometry finding.  Extra tokens after
    the pair are ignored upstream and here.
    Returns (effective_is_1440x540, detail)."""
    if not isinstance(text, str):
        return True, ("screen.txt missing/unreadable: upstream "
                      "defaults to 1440x540 (this car)")
    m = re.match(r"\s*([+-]?\d+)\s+([+-]?\d+)", text)
    if m and (int(m.group(1)), int(m.group(2))) in ((1280, 480),
                                                    (1920, 720)):
        return False, (f"screen.txt override {m.group(1)} "
                       f"{m.group(2)} != 1440 540 panel")
    return True, "effective 1440x540 (W20204I panel)"


def healthowl_risk_register():
    """Structured load-risk register for the staged first-open
    (companion to healthowl_load_sequence). Each risk names the
    logic-side mitigation available without a QNX compile and
    what remains car-proof only."""
    return [
        {"risk": "foreign diagbridge adoption by prewarm "
                 "(12 s after iDrive start, scans Plugins/*, "
                 "spawns first diagbridge, MOST tunnel)",
         "mitigation": "inventory check before first start; "
                       "bundle ships no diagbridge; no config "
                       "disables prewarm (hsfz_bridge_cfg never "
                       "called by shipped apps)",
         "residual": "car inventory evidence"},
        {"risk": "framework pair mismatch (built Y21432J/"
                 "T21424I, car W20204I/V20153I, early-beta)",
         "mitigation": "installer framework-hash gate; stage "
                       "264 alone; first open gateway-unreachable "
                       "separates load failure from diag failure",
         "residual": "first-open load proof on W20204I"},
        {"risk": "gateway auto-discovery surprises "
                 "(gateway-ip.txt garbage/missing -> auto)",
         "mitigation": "gateway_ip_verdict() pre-stage check; "
                       "pin or explicitly accept auto",
         "residual": "discovery behaviour on this HU"},
        {"risk": "screen geometry wrong (screen.txt override)",
         "mitigation": "screen_txt_verdict() pre-stage check: "
                       "missing/garbage defaults to 1440x540 "
                       "upstream; only 1280x480/1920x720 "
                       "overrides are findings",
         "residual": "render/touch proof parked"},
        {"risk": "stale pre-first-scan tiles (constructor "
                 "loads default HealthOwl units.prefs)",
         "mitigation": "documented expectation: primary-12 "
                       "tiles until startScan/joinScan reload; "
                       "judge exact-36 only after a scan",
         "residual": "first-scan tile evidence"},
        {"risk": "VIN/readiness shown on info page, no hide "
                 "switch; scan reads OBD VIN (mode 09 02)",
         "mitigation": "none in config; the maintainer awareness + no "
                       "screenshots of info page leave the car "
                       "unscrubbed",
         "residual": "SDP build if hiding is required"},
        {"risk": "seeded '0' unit actually fitted is never "
                 "asked (exact seed assertion)",
         "mitigation": "documented delete-units.prefs "
                       "re-discovery; discovery seed alternative "
                       "simulated in tests",
         "residual": "registry truth on the day"},
    ]
