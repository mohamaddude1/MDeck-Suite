"""Phase 5 guardrails: the four Phase-4 user-guide behaviours that were
design-only (docs/qa-triple-check.md Phase 4: voltage abort, VIN masking,
accent auto-revert, SaveDiag cap had no framework code). Host logic only:
decides, never sends, never touches the car. A future QNX worker acts on
these decisions after re-checking the same gates on the car.

Upstream evidence (pinned clones, read 2026-12-13):
- Voltage: BDC 0x40 DID DA D6, u16/10 V, 8-17 V sanity gate, is the one
  PROVEN-F90 read in this set (MLights car-tested; docs/f90-profile.md
  s3.2, docs/s63-did-capture.md s2). No upstream suite aborts a scan on
  voltage: CalgonDD only displays OBD 01 42 voltage (collector.c:612,
  gauge_core.c:100), iDriveDeck/OwlDrive have no voltage gate. The abort
  *threshold* is therefore MDeck design, UNVERIFIED: docs/f90-profile.md
  s6.1 expects >=12.4 V engine-off on battery support and says do not
  proceed on a sagging battery; docs/QA-improvement.md s3 explicitly
  left the numeric cutoff unnamed. Defaults below are placeholders in
  the BalanceConfig sense -- configurable, labelled, the maintainer-approved
  numbers replace them before any car use.
- VIN masking: OwlDrive Health Owl prints the full VIN unmasked
  (src/health_data.c:143-151, mode 09 02) -- rejected by the manifest
  (docs/v1-manifest.md s5.3). OwlDrive's own diagbridge never logs the
  VIN (src/diagbridge.c:274-276); MDeck follows that half. The scan
  allowlist already makes F190 unsendable (scan.py); masking here is
  for any VIN that arrives by another path (ident page, snapshot,
  imported file) before it reaches a screen, log or bundle.
- Accent revert: exact port of CalgonDD's probation guard
  (source/native/mtools/src/picture_guard.h, used by accent_tool.c:7-9:
  --started counts starts, --healthy after 60 s, automatic restore
  after 3 starts in a row that never ran a minute; 3 healthy starts end
  probation; corrupt probation file counts as fresh probation).
  iDriveDeck DeckAppearance has no equivalent guard (dropped second
  accent owner); OwlDrive has no accent writer. Factory backup first,
  probation written before the first system file (accent_tool.c:23-27).
- SaveDiag cap: upstream CalgonDD snapshot script, NOT the 15 MB in
  docs/v1-manifest.md / docs/payload-map.md / the Phase-4 user guide.
  source/native/plugin/savediag-snapshot.sh:13-14 CAP_KB=3072 (3 MiB),
  FLOOR_KB=102400 (100 MiB free required), :82 keeps 1 KB for closing
  notes, rotation keeps at most 5 snapshots (oldest deleted first).
  docs/QA-improvement.md flagged "cap value not re-derived"; Phase 5
  re-derived it from source and implements the upstream numbers.
  Raising the cap is a one-constant change if the maintainer wants 15 MB, but it
  would no longer be the proven upstream behaviour.
"""
import math
import re
from dataclasses import dataclass

def _finite(x):
    # Phase 6: math.isfinite(10**400) raises OverflowError (int->float
    # conversion), so a huge int crashed every guard instead of being
    # judged implausible/stale. Ints are finite by construction; the
    # range checks downstream reject absurd magnitudes.
    if isinstance(x, bool):
        return False
    if isinstance(x, int):
        return True
    return isinstance(x, float) and math.isfinite(x)

# ----------------------------------------------------------------------
# 1. Voltage abort (BDC DA D6)
# ----------------------------------------------------------------------

VOLTAGE_SANITY_MIN_V = 8.0    # f90-profile s3.2 range gate for DA D6
VOLTAGE_SANITY_MAX_V = 17.0

def decode_dad6(raw):
    """BDC 22 DA D6 reply payload (after 62 DA D6) -> volts, or None.
    u16 big-endian / 10, sanity-gated 8-17 V. Anything else is unknown,
    never a guessed voltage."""
    if not isinstance(raw, (bytes, bytearray)) or len(raw) != 2:
        return None
    volts = ((raw[0] << 8) | raw[1]) / 10.0
    if not VOLTAGE_SANITY_MIN_V <= volts <= VOLTAGE_SANITY_MAX_V:
        return None
    return volts

@dataclass(frozen=True)
class VoltageConfig:
    # UNVERIFIED placeholders (see header): 12.4 V is the profile s6.1
    # engine-off expectation on battery support, not a proven abort
    # point. Resume needs hysteresis so a borderline battery cannot
    # flap a scan start/stop.
    abort_below_v: float = 12.4
    resume_at_or_above_v: float = 12.7
    max_sample_age_s: float = 10.0

    def __post_init__(self):
        if not all(_finite(v) for v in (self.abort_below_v,
                                        self.resume_at_or_above_v,
                                        self.max_sample_age_s)):
            raise ValueError("voltage config values must be finite")
        if not (VOLTAGE_SANITY_MIN_V <= self.abort_below_v
                < self.resume_at_or_above_v <= VOLTAGE_SANITY_MAX_V):
            raise ValueError("need sanity_min <= abort < resume <= sanity_max")
        if self.max_sample_age_s <= 0:
            raise ValueError("max_sample_age_s must be positive")

class VoltageGuard:
    """Stateful scan power gate. Unknown/stale/implausible voltage is
    an abort, not a pass (fail closed, same rule as VehicleGate).
    Once aborted for sag, stays aborted until voltage recovers to the
    resume threshold -- a scan never auto-resumes mid-run; the caller
    starts a new scan explicitly (partial stays labelled partial)."""

    def __init__(self, config=None):
        self.cfg = config or VoltageConfig()
        self.aborted = False
        self.abort_reason = ""

    def check(self, volts, sample_t, now):
        """(ok, reason). Call before a scan and between ECUs."""
        try:
            age = now - sample_t if _finite(sample_t) \
                and _finite(now) else None
        except OverflowError:
            age = None  # float - huge int (phase 6)
        if age is None or not 0 <= age <= self.cfg.max_sample_age_s:
            return self._abort("voltage sample missing/stale: abort, "
                               "partial results stay partial")
        if not _finite(volts) \
                or not VOLTAGE_SANITY_MIN_V <= volts <= VOLTAGE_SANITY_MAX_V:
            shown = volts if isinstance(volts, float) or volts is None \
                or (isinstance(volts, int) and abs(volts) < 10**6) \
                else type(volts).__name__
            return self._abort(f"voltage {shown!r} implausible/unknown "
                               f"(DA D6 sanity 8-17 V): abort")
        if self.aborted:
            if volts >= self.cfg.resume_at_or_above_v:
                self.aborted, self.abort_reason = False, ""
                return True, (f"voltage recovered to {volts:.1f} V "
                              f"(>= resume {self.cfg.resume_at_or_above_v} V); "
                              "a new scan may start, the aborted one "
                              "does not auto-resume")
            return False, (f"still aborted: {volts:.1f} V below resume "
                           f"{self.cfg.resume_at_or_above_v} V "
                           f"({self.abort_reason})")
        if volts < self.cfg.abort_below_v:
            return self._abort(
                f"voltage sag {volts:.1f} V < abort "
                f"{self.cfg.abort_below_v} V (threshold UNVERIFIED, "
                "charger/battery support required)")
        return True, f"voltage {volts:.1f} V ok"

    def _abort(self, reason):
        self.aborted, self.abort_reason = True, reason
        return False, reason

# ----------------------------------------------------------------------
# 2. VIN masking
# ----------------------------------------------------------------------

_VIN_RE = re.compile(r"(?<![A-Za-z0-9])[A-HJ-NPR-Z0-9]{17}(?![A-Za-z0-9])",
                     re.IGNORECASE)  # VIN alphabet: no I/O/Q; QA p5:
# case-insensitive + underscore is a boundary (vin_<VIN>_end leaked)

def mask_vin(vin):
    """17-char VIN -> WMI + 11 masked + last 3, e.g. 'WBS***********123'
    shape only (never a real VIN in code/tests/docs). Anything that is
    not a well-formed VIN is fully masked: a malformed identifier is
    still an identifier."""
    if isinstance(vin, (bytes, bytearray)):
        try:
            vin = bytes(vin).decode("ascii")
        except UnicodeDecodeError:
            return "*" * 17
    if not isinstance(vin, str):
        return "*" * 17
    v = vin.strip().upper()
    if len(v) != 17 or not _VIN_RE.fullmatch(v):
        return "*" * 17
    return v[:3] + "*" * 11 + v[-3:]

def scrub_vins(text):
    """Mask every VIN-shaped token in free text (logs, snapshots,
    reports) before it is shown or shared. Returns (scrubbed, count)."""
    if not isinstance(text, str):
        raise ValueError("scrub_vins needs str text")
    count = 0
    def repl(m):
        nonlocal count
        count += 1
        return mask_vin(m.group(0))
    return _VIN_RE.sub(repl, text), count

def vin_matches_local(candidate, expected):
    """Local match only (f90-profile s6/G7): bool out, VIN never
    returned, logged or stored by this function."""
    if not isinstance(candidate, str) or not isinstance(expected, str):
        return False
    c, e = candidate.strip().upper(), expected.strip().upper()
    return len(c) == 17 and len(e) == 17 and c == e

# ----------------------------------------------------------------------
# 3. Accent probation / auto-revert (CalgonDD picture_guard port)
# ----------------------------------------------------------------------

GUARD_FAILED_STARTS = 3     # picture_guard.h:16
GUARD_HEALTHY_STARTS = 3
GUARD_HEALTHY_MS = 60000

class AccentRevertGuard:
    """Probation state machine for an accent (or picture) change.

    apply() refuses unless the factory backup is verified first and
    arms probation before any file is written (accent_tool.c order).
    Each iDrive start: on_start() -- True means the last 3 starts all
    stopped within a minute, restore factory now. A start that runs
    >=60 s: on_healthy() -- after 3, probation ends. Manual restore
    also ends probation. Limit inherited from upstream: this only
    works if iDrive gets as far as loading MTools at each start."""

    def __init__(self, pending=0, healthy=0, armed=False):
        for v in (pending, healthy):
            if isinstance(v, bool) or not isinstance(v, int) \
                    or not 0 <= v <= 1000:
                raise ValueError("bad guard count "
                                 f"{v if isinstance(v, int) and abs(v) < 10**6 else type(v).__name__!r}")
        self.pending, self.healthy, self.armed = pending, healthy, bool(armed)

    def apply(self, factory_backup_verified):
        if factory_backup_verified is not True:
            return False, ("refused: factory accent backup not verified; "
                           "nothing written (accent_tool.c saves factory "
                           "files first)")
        self.pending, self.healthy, self.armed = 0, 0, True
        return True, ("probation armed before first write; auto-restore "
                      "after 3 starts that never run 60 s")

    def on_start(self):
        """True = restore factory now (upstream guard_on_start)."""
        if not self.armed:
            return False
        if self.pending >= GUARD_FAILED_STARTS:
            return True
        self.pending += 1
        return False

    def on_healthy(self, ran_ms):
        """True = probation complete, change has proven itself."""
        if not self.armed:
            return False
        if not _finite(ran_ms) or ran_ms < GUARD_HEALTHY_MS:
            return False   # a short start is not a healthy start
        self.pending = 0
        self.healthy += 1
        if self.healthy >= GUARD_HEALTHY_STARTS:
            self.armed = False
            return True
        return False

    def restore(self):
        """Manual or automatic factory restore ends probation."""
        self.pending, self.healthy, self.armed = 0, 0, False
        return "factory accent restored; probation ended"

    def serialize(self):
        return f"pending={self.pending} healthy={self.healthy}\n" \
            if self.armed else ""

    @classmethod
    def parse(cls, text):
        """Upstream guard_read: a probation file that cannot be read
        back counts as a fresh probation (armed, counts zero), never
        as 'no probation'. Absent file (None/'') = not armed."""
        if text is None or text == "":
            return cls()
        # QA p5: mirror upstream fscanf("pending=%d healthy=%d"):
        # leading whitespace, sign, any whitespace (incl. none)
        # between fields and trailing junk all parse upstream; the
        # strict fullmatch lost pending=3 (delaying auto-restore)
        # and int() crashed on >4300-digit counts.
        # Phase 6: ASCII-only classes to match the C port exactly
        # (\d/\s also matched Unicode digits/space in Python only, so
        # pending=<Arabic-Indic 3> parsed here but was fresh
        # probation in C -- a parity divergence).
        m = re.match(r"[ \t\n\v\f\r]*pending=([+-]?[0-9]+)"
                     r"[ \t\n\v\f\r]*healthy=([+-]?[0-9]+)",
                     text) if isinstance(text, str) else None
        if not m:
            return cls(armed=True)
        vals = []
        for raw in m.groups():
            digits = raw.lstrip("+-").lstrip("0") or "0"
            if len(digits) > 4:
                return cls(armed=True)
            # Phase 6: int(raw) on 5000 leading zeros + "3" raised
            # ValueError (int-max-str-digits) even though the value
            # is 3; convert the normalised digits, keep the sign.
            vals.append(-int(digits) if raw.startswith("-")
                        else int(digits))
        pending, healthy = vals
        if not (0 <= pending <= 1000 and 0 <= healthy <= 1000):
            return cls(armed=True)
        return cls(pending, healthy, armed=True)

# ----------------------------------------------------------------------
# 4. SaveDiag size cap / free-space floor / rotation (upstream numbers)
# ----------------------------------------------------------------------

SAVEDIAG_CAP_BYTES = 3072 * 1024        # savediag-snapshot.sh:13 CAP_KB
SAVEDIAG_FLOOR_FREE_BYTES = 102400 * 1024  # :14 FLOOR_KB (100 MiB)
SAVEDIAG_CLOSING_RESERVE_BYTES = 1024   # :82, 1 KB for closing notes
SAVEDIAG_MAX_SNAPSHOTS = 5              # rotation: delete oldest while >4

@dataclass
class SaveDiagPlan:
    ok: bool
    reason: str
    delete_oldest: int = 0        # snapshots to rotate out before saving
    section_budget_bytes: int = 0 # bytes sections may use (cap - reserve)
    stopped_full: bool = False    # sections hit the cap (upstream "F")

def plan_savediag(free_bytes, existing_snapshot_count, section_sizes=()):
    """Decide a snapshot save with the upstream numbers. One
    deliberate difference (QA p5): upstream truncates a section at
    the cap (dd count=left KB); this plan omits a section that would
    cross the budget whole -- conservative, never over cap.
    refuse on low/unknown free space before writing anything, rotate
    oldest snapshots so at most 5 exist including the new one, and
    stop adding sections at the 3 MiB cap (1 KB closing reserve).
    section_sizes are the sizes sections *would* write, in order."""
    if isinstance(existing_snapshot_count, bool) \
            or not isinstance(existing_snapshot_count, int) \
            or existing_snapshot_count < 0 \
            or existing_snapshot_count > 64:
        # >64 is not a plausible snapshot count (rotation keeps 5);
        # refusing beats planning mass deletion on a corrupt count.
        raise ValueError("existing_snapshot_count must be an int "
                         "0..64 (sanity bound)")
    try:
        # Phase 6: bounded materialisation -- an endless/huge
        # generator of section sizes must not allocate without limit
        # (a snapshot has a handful of sections; 100k is generous).
        sizes = []
        for s in section_sizes:
            sizes.append(s)
            if len(sizes) > 100000:
                raise ValueError("too many section sizes (>100000)")
    except TypeError:
        raise ValueError("section sizes must be an iterable of ints")
    if any(isinstance(s, bool) or not isinstance(s, int) or s < 0
           for s in sizes):
        raise ValueError("section sizes must be ints >= 0")
    if not _finite(free_bytes) or free_bytes < SAVEDIAG_FLOOR_FREE_BYTES:
        return SaveDiagPlan(False, (
            "refused: free space unknown or below the 100 MiB floor "
            "(upstream FLOOR_KB=102400); nothing written"))
    delete = max(0, existing_snapshot_count - (SAVEDIAG_MAX_SNAPSHOTS - 1))
    budget = SAVEDIAG_CAP_BYTES - SAVEDIAG_CLOSING_RESERVE_BYTES
    used, stopped = 0, False
    for s in sizes:
        if s > budget - used:
            stopped = True   # upstream stops the section, marks full
            break
        used += s
    return SaveDiagPlan(True, (
        f"save allowed: cap {SAVEDIAG_CAP_BYTES} B (3 MiB upstream, "
        f"not 15 MB), sections use {used} B of {budget} B budget"
        + ("; stopped full at cap" if stopped else "")),
        delete_oldest=delete, section_budget_bytes=budget,
        stopped_full=stopped)
