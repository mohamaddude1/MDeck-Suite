"""F90 host logic: twin-DME bank balance, scan / fault-clear / MStrobe
state machines. Pure logic, simulated-testable, sends nothing.

Phase 3 (Team 1 improvement). This module decides; a future QNX worker
acts. Every write-shaped output is an *intent* (Action) that a gated
worker may send only after re-checking the same gates on the car. The
read-only scan path in scan.py is untouched and still cannot send any
of these bytes.

Rules encoded (docs/f90-profile.md, docs/v1-manifest.md ss5):
- Twin DME 0x12 right / 0x13 left, never merged, never averaged,
  headline boost = lower bank; one bank missing/stale = unknown,
  never a single-DME fallback presented as whole-engine.
- Delta-alert thresholds are UNVERIFIED until baseline logs from this
  car exist (manifest s5.1): alerting ships disabled by default and
  must be explicitly enabled with the maintainer-approved numbers. The defaults
  below are test placeholders, not car facts.
- Scan: selective subsets, KAFAS 0x5D (0x50 is wrong), gateway-busy
  refusal with no queueing, HSFZ-only (MOST refused; NBT-AAD via NBTApps is foreign,
  detection-only -- MDeck never installs/updates/removes/
  renumbers it, no second Android Auto path, no HUD/cluster
  sender conflict), cancel/step-aside keep partial results labelled partial,
  no learned-skip (OwlDrive units.prefs rejected, health_data.c:20-29),
  late replies dropped, never attributed to the next ECU (OwlDrive
  v2.28 lesson).
- Fault clear: read-only default; per-ECU only (clear-all refused),
  v1 DME-only each bank separately, parked + speed-0 + ignition on +
  engine off + explicit confirm + fresh snapshot, single-send (a
  possibly-delivered clear is never retransmitted), mandatory
  re-read-after-clear before anything is called cleared, audit log.
- MStrobe: Park + speed-0 confirmed fresh before start and before
  every step, fail closed on missing/stale witnesses (upstream gate
  exists but ships compiled OFF, mstrobe_worker.c:78-84
  MSTROBE_GATES 0; MDeck compiles it in, no track bypass). Extended
  session per module, per-output hand-back (bulk FE refused on
  BDC_G11), STOP always hands back and is never gated, timeout auto
  hand-back, FLM01 routine vs BDC virtual outputs (front
  indicators are NOT BDC held 0x0D/0x0E, NOT timed fn 0x06/0x07,
  FLM02 DID D6DC never sent), refuse while moving/unknown, never
  auto-resume after step-aside.
  FLM01 channel map car-proven 2026-12-14 (map only): DRL CH1+10,
  low CH2+3+9 (never on), high CH5+7, cornering CH6, side CH4,
  nothing CH8+11+12, NO indicator channel (mirror route); FLM
  toggles paced 250 ms/side, timeout cooldown + stop hand-back.
"""
import math
from dataclasses import dataclass, field

from . import registry, workers

def _age_ok(now, t, max_age):
    if not _finite(now) or not _finite(t):
        return False
    try:
        return 0 <= now - t <= max_age
    except OverflowError:
        return False

def _short_repr(v):
    """repr() that cannot crash/blow up on a huge int/str (phase 6:
    repr(10**5000) raises ValueError, int-max-str-digits)."""
    if isinstance(v, int) and not isinstance(v, bool) and abs(v) >= 10**6:
        return "<huge int>"
    if isinstance(v, (str, bytes, bytearray)) and len(v) > 80:
        v = v[:77]
    try:
        r = repr(v)
    except BaseException:
        # Phase 19/20 D20-01: a forged object whose __repr__
        # raises (even KeyboardInterrupt) must not crash the
        # refusal path that is trying to name it -- formatting
        # a failure must never strand a later hand-back.  Only
        # the formatting interrupt is absorbed; a witness/
        # transport BaseException still propagates after the
        # hand-back set (run_sequence/collector).
        return f"<{type(v).__name__} repr raised>"
    return r if len(r) <= 80 else r[:77] + "..."

DME_RIGHT, DME_LEFT = 0x12, 0x13
BDC, FLM_LEFT, FLM_RIGHT, KAFAS = 0x40, 0x43, 0x44, 0x5D
WRONG_KAFAS = 0x50


def _finite(x):
    # Phase 6: math.isfinite(10**400) raises OverflowError; ints are
    # finite by construction, range checks reject absurd magnitudes.
    if isinstance(x, bool):
        return False
    if isinstance(x, int):
        return True
    return isinstance(x, float) and math.isfinite(x)


@dataclass(frozen=True)
class Action:
    """An intent for a gated worker. Logic emits; logic never sends.
    placeholder=True is type-separated (D-H4/D-M7): abstract HU-local
    or vendor-profile plans that a diagnostic transport must refuse,
    never wire bytes to an ECU."""
    kind: str
    ecu: int
    payload: bytes
    note: str = ""
    placeholder: bool = False
    handback: bool = False
    unverified: bool = False
    condition: str = ""
    confirm_target: str = ""

    @property
    def data(self):
        """Canonical-shape alias for payload (R3): one runner
        contract for workers.Action and this adapter Action."""
        return self.payload

    @property
    def sendable(self):
        # Phase 19: ecu is one HSFZ address byte and payload is
        # wire bytes.  ecu=-1/256/10**9 or payload="3101"/123
        # previously read sendable and reached the transport.
        return not self.placeholder and not self.condition \
            and isinstance(self.ecu, int) \
            and not isinstance(self.ecu, bool) \
            and 1 <= self.ecu <= 0xFF \
            and isinstance(self.payload, (bytes, bytearray)) \
            and bool(self.payload)


@dataclass(frozen=True)
class VehicleGate:
    """Park/speed/ignition witnesses. None = unknown = fail closed.

    park: True only on a positive Park report (EGS 22 DA2E encoding is
    UNVERIFIED on this F90 until captured, manifest s5.5 -- the worker
    must not guess it). speed_kmh: 0 only on a positive zero report.
    """
    t: float
    park: bool = None
    speed_kmh: float = None
    ignition_on: bool = None
    engine_on: bool = None
    # Witness provenance (Phase 12 D-M8): where each witness came
    # from.  DA2E Park is usable only with a bound calibration;
    # speed/ignition/engine DIDs remain UNVERIFIED until captured
    # on this car, so sources are recorded, never invented.
    park_source: str = None
    speed_source: str = None
    ignition_source: str = None
    engine_source: str = None
    da2e_calibrated: bool = None

    def parked_speed0(self, now, max_age_s):
        """(ok, reason). Fresh, positive Park AND positive zero speed."""
        if not _finite(self.t) or not _finite(now) \
                or not _finite(max_age_s) or max_age_s < 0:
            # NaN/inf max_age previously made every stale witness
            # "fresh" (age > nan is False): fail closed (QA phase 3).
            return False, "gate clock invalid"
        try:
            age = now - self.t
        except OverflowError:
            return False, "gate clock invalid"
        if age < 0 or age > max_age_s:
            # age may be a huge int: :.1f would OverflowError on it.
            shown = f"{age:.1f}" if isinstance(age, float) \
                or abs(age) < 10**15 else "huge"
            return False, f"gate witnesses stale (age {shown}s)"
        if self.park is not True:
            return False, "Park not confirmed"
        if self.park_source is not None and \
                type(self.park_source) is not str:
            # Phase 20: a str subclass overriding strip/upper
            # hid a DA2E source from the calibration check.
            return False, "Park witness provenance malformed"
        if type(self.park_source) is str and \
                "DA2E" in "".join(
                    c for c in self.park_source.upper()
                    if c.isalnum()) \
                and self.da2e_calibrated is not True:
            return False, ("Park from DA2E without bound calibration: "
                           "encoding UNVERIFIED on this F90")
        if not _finite(self.speed_kmh):
            return False, "speed unknown"
        if self.speed_kmh != 0:
            shown = self.speed_kmh if isinstance(self.speed_kmh, float) \
                or abs(self.speed_kmh) < 10**6 else "huge"
            return False, f"speed {shown} km/h, not zero"
        return True, "parked, speed 0"


def safe_exc_text(e):
    """Exception text that cannot crash the refusal naming it
    (Phase 19: an exception whose __str__ raises escaped
    run_sequence/collector and stranded the structured error;
    hand-backs in finally still ran, the verdict did not)."""
    try:
        text = str(e)
    except BaseException:
        # D20-01: __str__ raising KeyboardInterrupt escaped
        # the hand-back loop's error formatting and stranded
        # every later hand-back.
        text = "<unprintable exception>"
    if len(text) > 200:
        text = text[:197] + "..."
    return f"{type(e).__name__}: {text}"


def gate_witness(gate, now, max_age_s):
    """(ok, why) from a caller-supplied gate witness, fail closed
    (Phase 19).  VehicleGate.parked_speed0 returns (bool, str);
    a foreign/broken witness that raises (property or method),
    is not callable, or returns a malformed/truthy verdict
    ("yes", (1, "ok"), 1-tuple) previously escaped the adapter
    as an exception -- or, for truthy ok, OPENED the gate.
    Only an exact (True, str) opens; exact (False, str) refuses
    with its reason; everything else refuses as malformed."""
    # Phase 20: one clock contract at the witness boundary
    # (StrobeGate RCD19-05 domain).  A permissive/foreign
    # witness previously opened flap/tune/xdrive/launch/
    # accent/clear on now=nan/inf/"1000"/10**30, and a huge
    # max_age made any stale witness "fresh".  Host bounds:
    # 0..1e12 s clock, witness age at most 60 s (callers
    # use 2 s); outside refuses before the witness is asked.
    if not _finite(now) or not 0 <= now <= 10**12 \
            or not _finite(max_age_s) \
            or not 0 <= max_age_s <= 60:
        return False, "gate clock invalid; fail closed"
    if gate is None:
        return False, "vehicle gate witness missing; fail closed"
    try:
        check = getattr(gate, "parked_speed0", None)
    except Exception as e:
        return False, ("vehicle gate witness malformed "
                       f"({safe_exc_text(e)}); fail closed")
    if not callable(check):
        return False, "vehicle gate witness missing; fail closed"
    try:
        verdict = check(now, max_age_s)
    except Exception as e:
        return False, ("vehicle gate witness raised "
                       f"{safe_exc_text(e)}; fail closed")
    if not isinstance(verdict, tuple) or len(verdict) != 2 \
            or not isinstance(verdict[0], bool) \
            or not isinstance(verdict[1], str):
        return False, ("vehicle gate witness malformed verdict "
                       f"{_short_repr(verdict)}; fail closed")
    ok, why = verdict
    return ok, why[:200]


# ----------------------------------------------------------------------
# 1. Twin-DME bank balance
# ----------------------------------------------------------------------

@dataclass(frozen=True)
class BankSample:
    address: int                 # 0x12 or 0x13, nothing else
    t: float
    boost_abs_kpa: float = None  # DID 4205 candidate, scaling unproven
    ambient_kpa: float = None    # DID 4201 candidate, scaling unproven
    coolant_c: float = None      # warm-up witness; source unproven
    channels: tuple = ()         # ((name, value), ...) other per-bank

    def channel(self, name):
        try:
            pairs = list(self.channels)
        except TypeError:
            return None
        for pair in pairs:
            if isinstance(pair, (tuple, list)) and len(pair) == 2 \
                    and pair[0] == name:
                return pair[1]
        return None


@dataclass(frozen=True)
class BalanceConfig:
    stale_s: float = 3.0          # manifest s5.1 ">3 s class, tune"
    warm_coolant_c: float = 70.0  # placeholder; warm-up gate input
    alert_enabled: bool = False   # UNVERIFIED threshold: ship disabled
    warn_on_pct: float = 10.0     # test placeholders only, see header
    warn_off_pct: float = 7.0     # hysteresis: off < on, enforced
    warn_on_abs_kpa: float = 20.0
    warn_off_abs_kpa: float = 14.0
    min_mean_kpa: float = 20.0    # below this, % is meaningless (idle)
    debounce_on: int = 3          # consecutive qualifying evaluations
    debounce_off: int = 3

    def __post_init__(self):
        if not all(_finite(v) for v in (
                self.stale_s, self.warm_coolant_c, self.warn_on_pct,
                self.warn_off_pct, self.warn_on_abs_kpa,
                self.warn_off_abs_kpa, self.min_mean_kpa)):
            raise ValueError("balance config values must be finite")
        if not (0 <= self.warn_off_pct < self.warn_on_pct):
            raise ValueError("need 0 <= warn_off_pct < warn_on_pct")
        if not (0 <= self.warn_off_abs_kpa < self.warn_on_abs_kpa):
            raise ValueError("need 0 <= warn_off_abs < warn_on_abs")
        if self.stale_s <= 0 or not isinstance(self.debounce_on, int) \
                or isinstance(self.debounce_on, bool) \
                or not isinstance(self.debounce_off, int) \
                or isinstance(self.debounce_off, bool) \
                or self.debounce_on < 1 or self.debounce_off < 1 \
                or self.min_mean_kpa < 0:
            raise ValueError("bad balance config")


@dataclass
class BalanceReading:
    status: str        # ok|warning|unknown|suppressed-warmup|alert-disabled
    headline_kpa: float = None      # lower bank gauge, both fresh only
    gauge_right_kpa: float = None
    gauge_left_kpa: float = None
    delta_abs_kpa: float = None
    delta_pct: float = None         # None near zero mean, never inf
    weaker_bank: int = None         # 0x12/0x13 or None
    ambient_source: int = None      # DME the ambient came from
    detail: str = ""


class BankBalanceMonitor:
    """Per-bank boost balance with hysteresis + debounce, no flicker.

    Feed the newest sample per bank each evaluation. Re-evaluating the
    same pair of samples never advances the debounce counters, so a UI
    repaint cannot manufacture a warning.
    """

    def __init__(self, config=None):
        self.cfg = config or BalanceConfig()
        self.warning = False
        self._on_count = 0
        self._off_count = 0
        self._last_key = None
        self._last_now = None

    def _fresh(self, s, now):
        if s is None or not _finite(s.t) or not _finite(now):
            return False
        try:
            return 0 <= now - s.t <= self.cfg.stale_s
        except OverflowError:
            return False

    def evaluate(self, right, left, now):
        for s, want in ((right, DME_RIGHT), (left, DME_LEFT)):
            if s is not None and (isinstance(s.address, bool)
                                  or not isinstance(s.address, int)
                                  or s.address != want):
                raise ValueError(
                    f"bank sample address {s.address!r} in "
                    f"0x{want:02X} slot: banks are never swapped/merged")
        r = BalanceReading(status="unknown")
        fresh_r, fresh_l = self._fresh(right, now), self._fresh(left, now)
        if not (fresh_r and fresh_l):
            missing = [n for n, f in (("right 0x12", fresh_r),
                                      ("left 0x13", fresh_l)) if not f]
            r.detail = ("DME " + " and ".join(missing) +
                        " missing/stale: balance unknown, no single-bank "
                        "fallback")
            self._reset_counters()
            # Warning state is not silently cleared by data loss; the
            # status says unknown, which outranks warning in the UI.
            return r
        if not (_finite(right.boost_abs_kpa)
                and _finite(left.boost_abs_kpa)):
            r.detail = "boost value missing/invalid on a bank: unknown"
            self._reset_counters()
            return r
        # Ambient: per bank if it answers, else one shared, labelled
        # with its source DME (manifest s5.1). Both missing: gauge and
        # headline unknown; absolute delta still honest information.
        amb_r = right.ambient_kpa if _finite(right.ambient_kpa) else None
        amb_l = left.ambient_kpa if _finite(left.ambient_kpa) else None
        if amb_r is not None and amb_l is not None:
            r.gauge_right_kpa = right.boost_abs_kpa - amb_r
            r.gauge_left_kpa = left.boost_abs_kpa - amb_l
            r.ambient_source = None  # each bank its own
        elif amb_r is not None or amb_l is not None:
            amb = amb_r if amb_r is not None else amb_l
            r.ambient_source = DME_RIGHT if amb_r is not None else DME_LEFT
            r.gauge_right_kpa = right.boost_abs_kpa - amb
            r.gauge_left_kpa = left.boost_abs_kpa - amb
        if r.gauge_right_kpa is None:
            # Absolute delta is not shown as the balance delta:
            # without ambient it cannot judge gauge balance.
            r.detail = "ambient missing on both banks: gauge unknown"
            self._reset_counters()
            return r
        # Plausibility bound (Phase 17 D17-05), same host bound
        # as canonical workers.twin_boost (-100..450 kPa gauge):
        # a corrupt-but-finite sample (e.g. abs -1000 / ambient
        # 10000) is unknown, never a -11000 kPa headline/delta
        # or a weaker-bank claim.  Gauges are cleared too: an
        # implausible number is not shown as information.
        lo = workers.TWIN_GAUGE_MIN_MKPA / 1000.0
        hi = workers.TWIN_GAUGE_MAX_MKPA / 1000.0
        bad = [n for n, g in (("right 0x12", r.gauge_right_kpa),
                              ("left 0x13", r.gauge_left_kpa))
               if not lo <= g <= hi]
        if bad:
            r.gauge_right_kpa = r.gauge_left_kpa = None
            r.ambient_source = None
            r.detail = ("DME " + " and ".join(bad) +
                        " gauge implausible (outside -100..450 "
                        "kPa host bound): balance unknown, no "
                        "headline/delta/weaker bank")
            self._reset_counters()
            return r
        # Delta is the GAUGE difference (Phase 12 D-M1): absolute
        # difference divided by mean gauge warned on equal-gauge
        # banks with different ambients and missed unequal gauge
        # banks with equal absolute boost.
        r.delta_abs_kpa = abs(r.gauge_right_kpa - r.gauge_left_kpa)
        r.headline_kpa = min(r.gauge_right_kpa, r.gauge_left_kpa)
        if r.gauge_right_kpa != r.gauge_left_kpa:
            r.weaker_bank = DME_RIGHT if r.gauge_right_kpa < r.gauge_left_kpa \
                else DME_LEFT
        try:
            mean = (r.gauge_right_kpa + r.gauge_left_kpa) / 2.0
        except OverflowError:
            mean = float("inf")  # huge-int gauges: % stays unknown
        if mean >= self.cfg.min_mean_kpa and mean > 0:
            try:
                r.delta_pct = 100.0 * r.delta_abs_kpa / mean
            except OverflowError:
                # Huge-int inputs (outside the C double domain):
                # % is unknown, never a crash or a guessed number.
                r.delta_pct = None
        # Warm-up gating: both banks must positively report warm.
        warm = all(_finite(s.coolant_c)
                   and s.coolant_c >= self.cfg.warm_coolant_c
                   for s in (right, left))
        if not warm:
            r.status = "suppressed-warmup"
            r.detail = "not positively warm on both banks: no warning"
            self._reset_counters()
            return r
        if not self.cfg.alert_enabled:
            r.status = "alert-disabled"
            r.detail = ("delta shown as information; alert threshold "
                        "UNVERIFIED until baseline logs (manifest s5.1)")
            return r
        key = (right.t, left.t)
        if key != self._last_key:
            # Phase 19 D19-05: alternating replay of two sample
            # pairs (A/B/A) advanced the debounce three times
            # from two distinct pairs, with `now` moving
            # backwards.  A pair that goes backwards in either
            # bank, or an evaluation clock that goes backwards,
            # restarts the consecutive count from this pair --
            # replay can never accumulate a warning/clear.
            backwards = (
                (self._last_key is not None
                 and (key[0] < self._last_key[0]
                      or key[1] < self._last_key[1]))
                or (self._last_now is not None
                    and now < self._last_now))
            if backwards:
                self._on_count = self._off_count = 0
            self._last_key = key
            self._last_now = now
            self._step(r)
        r.status = "warning" if self.warning else "ok"
        delta_shown = (f"{r.delta_abs_kpa:.1f}"
                       if isinstance(r.delta_abs_kpa, float)
                       or abs(r.delta_abs_kpa) < 10**15 else "huge")
        r.detail = (f"delta {delta_shown} kPa"
                    + (f" ({r.delta_pct:.1f}%)" if r.delta_pct is not None
                       else " (% n/a near zero boost)"))
        return r

    def _step(self, r):
        cfg = self.cfg
        over = r.delta_abs_kpa >= cfg.warn_on_abs_kpa and (
            r.delta_pct is None or r.delta_pct >= cfg.warn_on_pct)
        # % unavailable (near-zero mean) cannot qualify on abs alone
        # unless abs is over: idle abs deltas stay small in practice,
        # and min_mean already suppressed the %; require pct present.
        over = over and r.delta_pct is not None
        under = r.delta_abs_kpa <= cfg.warn_off_abs_kpa or (
            r.delta_pct is not None and r.delta_pct <= cfg.warn_off_pct)
        if not self.warning:
            self._on_count = self._on_count + 1 if over else 0
            self._off_count = 0
            if self._on_count >= cfg.debounce_on:
                self.warning = True
                self._on_count = 0
        else:
            # Hysteresis band (off < delta < on): hold warning, no
            # flicker; only a sustained under-threshold run clears.
            self._off_count = self._off_count + 1 if under else 0
            self._on_count = 0
            if self._off_count >= cfg.debounce_off:
                self.warning = False
                self._off_count = 0

    def _reset_counters(self):
        self._on_count = self._off_count = 0
        self._last_key = None


def channel_imbalance(right, left, name, now, stale_s=3.0):
    """Generic per-bank channel delta (temps/trims/...). Same honesty:
    missing/stale/invalid on either bank -> (None, None), never merged.
    Returns (abs_delta, lower_bank_or_None).  "Lower" is not
    "weaker": for temps/trims the lower bank may be the healthy
    one; direction semantics belong to the channel (D-M1)."""
    if not _finite(stale_s) or stale_s < 0 or not _finite(now):
        return None, None
    vals = []
    for s, want in ((right, DME_RIGHT), (left, DME_LEFT)):
        if s is None or isinstance(s.address, bool) \
                or not isinstance(s.address, int) or s.address != want \
                or not _age_ok(now, s.t, stale_s):
            return None, None
        v = s.channel(name)
        if not _finite(v):
            return None, None
        vals.append(v)
    if vals[0] == vals[1]:
        return 0.0, None
    return abs(vals[0] - vals[1]), (DME_RIGHT if vals[0] < vals[1]
                                    else DME_LEFT)


# ----------------------------------------------------------------------
# 2. Selective / full scan state machine (logic level)
# ----------------------------------------------------------------------

class ScanPlan:
    """One scan run. States: idle -> running -> complete | partial
    (cancelled/stepped-aside) ; start may be refused (busy/MOST/
    background) with zero ECUs asked and nothing queued."""

    def __init__(self, mode="full", group=None, address=None,
                 previous=None, silent_history=None):
        # silent_history is accepted only to prove it changes nothing:
        # no learned-skip, every selected ECU asked every scan.
        self.mode = mode
        self.ecus = registry.select(mode, group, address, previous)
        self.addresses = [e.address for e in self.ecus]
        assert WRONG_KAFAS not in self.addresses
        self.state = "idle"
        self.results = {}            # addr -> status string
        self.dropped_late = 0
        self.dropped_duplicate = 0
        self.dropped_unknown = 0
        self.lease_held = False
        self.nbt_aad_active = False
        self.generation = 0
        self.refusal = ""

    def start(self, lease_available, foreground=True,
              transport="HSFZ", nbt_aad_active=False):
        if self.state == "running":
            return False, "scan already running"
        if self.state in ("partial", "complete"):
            return False, ("scan already finished/partial; no "
                           "auto-resume, start a new ScanPlan")
        if type(transport) is not str or transport != "HSFZ":
            # Phase 20: foreign __eq__==True object claimed HSFZ.
            self.state, self.refusal = "refused", (
                f"transport {transport!r} refused: HSFZ-only, MOST "
                "diagnostics disabled (NBT-AAD via NBTApps is "
                "foreign/detection-only, never managed by MDeck)")
            return False, self.refusal
        if foreground is not True:
            self.state, self.refusal = "refused", \
                "app not in foreground; not polling"
            return False, self.refusal
        if lease_available is not True:
            self.state, self.refusal = "refused", (
                "diagnostics busy: gateway lease 127.0.0.1:42861 held "
                "by another app; try again (no queueing)")
            return False, self.refusal
        if nbt_aad_active is not False:
            # Phase 20: only exact False clears (collector
            # doctrine); 0/[]/None malformed probe verdicts
            # previously started a scan over a possibly-active
            # foreign gateway user.  Detection-only either way.
            # One v1 coexistence rule (Phase 13 D-L1), same as
            # SharedCollector: NBT-AAD actively using the gateway
            # = diagnostics busy, no contention, no queueing.
            # (NBT-AAD merely present/inactive does not block;
            # detection-only either way, never managed.)
            self.state, self.refusal = "refused", (
                "diagnostics busy: NBT-AAD active (foreign, "
                "detection-only, never managed by MDeck); not "
                "contending, try again (no queueing, HSFZ-only, "
                "no second Android Auto path, no HUD/cluster "
                "sender)")
            self.nbt_aad_active = True
            return False, self.refusal
        self.state = "running"
        self.lease_held = True
        self.nbt_aad_active = False
        self.generation += 1
        return True, "running over HSFZ"

    def accept_reply(self, expected_addr, reply_addr, generation=None):
        """Late-reply guard: a reply is attributable only to the ECU
        currently being asked, in the current generation, while
        running. Anything else is dropped and counted, never handed
        to the next ECU (OwlDrive v2.28)."""
        if self.state != "running" \
                or type(reply_addr) is not int \
                or type(expected_addr) is not int \
                or reply_addr != expected_addr \
                or expected_addr not in self.addresses \
                or (generation is not None
                    and (type(generation) is not int
                         or generation != self.generation)):
            self.dropped_late += 1
            return False
        return True

    def record(self, address, status):
        if self.state != "running":
            self.dropped_late += 1
            return False
        if type(address) is not int \
                or address not in self.addresses:
            # Includes 0x50: unknown source is a finding, dropped.
            self.dropped_unknown += 1
            return False
        if address in self.results:
            self.dropped_duplicate += 1
            return False
        if type(status) is not str or status not in (
                "ok", "faults", "no-answer", "refused",
                "unresolved"):
            # Phase 20: __eq__==True status was stored and
            # counted as every status at once in summary().
            raise ValueError(f"bad ECU status {status!r}")
        self.results[address] = status
        if len(self.results) == len(self.addresses):
            self.state = "complete"
            self.lease_held = False
        return True

    def cancel(self, reason="cancelled"):
        if self.state == "running":
            self.state = "partial"
            self.refusal = reason
            self.lease_held = False
            self.generation += 1   # in-flight replies now late
        return self.summary()

    def step_aside(self):
        """Reverse/PDC/call/other screen: stop, release lease, keep
        partial results labelled partial. No auto-resume: a later
        scan is a new ScanPlan (faulty-only re-scan offered)."""
        return self.cancel("stepped aside for the car")

    def resume(self):
        return False, "no auto-resume; start a new scan explicitly"

    @property
    def progress(self):
        return len(self.results), len(self.addresses)

    def summary(self):
        counts = {s: sum(1 for v in self.results.values() if v == s)
                  for s in ("ok", "faults", "no-answer", "refused",
                            "unresolved")}
        not_asked = [a for a in self.addresses if a not in self.results]
        dme_silent = [a for a in (DME_RIGHT, DME_LEFT)
                      if self.results.get(a) == "no-answer"]
        return {
            "state": self.state, "mode": self.mode,
            "asked": len(self.results), "selected": len(self.addresses),
            "counts": counts, "not_asked": not_asked,
            "partial": self.state == "partial",
            "incomplete": bool(counts["no-answer"] or counts["refused"]
                               or counts["unresolved"] or not_asked),
            "dme_no_answer": dme_silent,   # fault state, banks separate
            "kafas_selected": KAFAS in self.addresses,
            "dropped_late": self.dropped_late,
            "dropped_duplicate": self.dropped_duplicate,
            "dropped_unknown": self.dropped_unknown,
            "lease_held": self.lease_held,
        }


# ----------------------------------------------------------------------
# 3. Fault detail + re-read-after-clear flow
# ----------------------------------------------------------------------

_STATUS_BITS = ((0x01, "present"), (0x02, "failed-this-cycle"),
                (0x04, "pending"), (0x08, "confirmed"),
                (0x10, "not-completed-since-clear"),
                (0x20, "failed-since-clear"),
                (0x40, "not-completed-this-cycle"),
                (0x80, "warning-requested"))


def decode_status(status_byte):
    if type(status_byte) is not int \
            or not 0 <= status_byte <= 0xFF:
        raise ValueError(f"bad DTC status byte {status_byte!r}")
    return tuple(name for bit, name in _STATUS_BITS if status_byte & bit)


@dataclass(frozen=True)
class FaultDetail:
    address: int
    code: str                    # raw 6-hex, e.g. "804415"
    status_byte: int
    description: str = None      # never bundled; user-import only

    @property
    def status_names(self):
        return decode_status(self.status_byte)

    def render(self):
        ecu = registry.BY_ADDR[self.address]
        desc = self.description or "no description (raw code)"
        return (f"0x{self.address:02X} {ecu.sgdb} {self.code} "
                f"st{self.status_byte:02X} "
                f"[{', '.join(self.status_names) or 'no bits'}] {desc}")


def fault_details(address, dtcs):
    """dtcs: [(code_hex, status_byte)] from one ECU's 19 02 reply.
    Twin DME stay separate: call per bank, render per bank."""
    if type(address) is not int or address not in registry.BY_ADDR:
        raise ValueError(f"address {address!r} not in F90 registry")
    if isinstance(dtcs, (str, bytes)) or dtcs is None:
        raise ValueError(f"dtcs {dtcs!r} is not a list of (code, status)")
    out = []
    seen_codes = set()
    for entry in dtcs:
        if not isinstance(entry, (tuple, list)) or len(entry) != 2:
            raise ValueError(f"bad DTC entry {entry!r}")
        code, status = entry
        decode_status(status)  # raises on non-byte status (QA phase 4)
        if not (type(code) is str and len(code) == 6
                and all(c in "0123456789ABCDEFabcdef" for c in code)):
            raise ValueError(f"bad DTC code {code!r}")
        if code.upper() in seen_codes:
            raise ValueError(f"duplicate DTC code {code!r} in one "
                             "reply/snapshot: ambiguous, refused")
        seen_codes.add(code.upper())
        out.append(FaultDetail(address, code.upper(), status))
    return out


def parse_dtc_reply(address, reply, mask=0x0C):
    """Strict 59 02 <mask> + 4-byte DTC records from one ECU.
    Returns [(code_hex, status)] or None (malformed/wrong mask/
    ragged/duplicate).  This is the only provenance a snapshot or
    re-read may claim as reply-parsed (Phase 12 D-M5)."""
    if type(address) is not int or address not in registry.BY_ADDR \
            or type(mask) is not int or mask not in (0x0C, 0xFF, 0xAF) \
            or not isinstance(reply, (bytes, bytearray)) \
            or len(reply) < 3 or bytes(reply[:2]) != b"\x59\x02" \
            or reply[2] != mask or (len(reply) - 3) % 4:
        return None
    out, seen = [], set()
    for i in range(3, len(reply), 4):
        code = bytes(reply[i:i + 3]).hex().upper()
        if code in seen:
            return None
        seen.add(code)
        out.append((code, reply[i + 3]))
    return out


@dataclass
class AuditEntry:
    seq: int
    t: float
    event: str
    address: int = None
    detail: str = ""


class ClearFlow:
    """Per-ECU clear with mandatory re-read. Default: read-only.

    v1 policy (manifest s5.4): DME-only, each bank separately
    confirmed. Widening allowed_ecus beyond the twin DMEs is
    refused at construction (Phase 11 M8): the canonical workers
    sequence is DME-only, so a widened adapter could only wedge.
    Clear-all is refused by construction: there is
    no method that authorises more than one ECU, and request_clear
    refuses address=None / a collection.
    """

    def __init__(self, allowed_ecus=(DME_RIGHT, DME_LEFT),
                 snapshot_max_age_s=120.0, confirm_max_age_s=60.0,
                 gate_max_age_s=2.0):  # unified with strobe/writeops (D-L2)
        try:
            self.allowed = tuple(allowed_ecus)
        except TypeError:
            raise ValueError("allowed_ecus must be an iterable of "
                             "F90 registry addresses")
        if any(isinstance(a, bool) or not isinstance(a, int)
               or a not in registry.BY_ADDR for a in self.allowed):
            raise ValueError("allowed_ecus must be F90 registry addresses")
        if any(a not in (DME_RIGHT, DME_LEFT) for a in self.allowed):
            raise ValueError(
                "clear widening beyond DME 0x12/0x13 is not "
                "implemented; canonical sequence is DME-only "
                "(per-class justification required first)")
        if len(set(self.allowed)) != len(self.allowed):
            raise ValueError("allowed_ecus must not repeat an ECU")
        if not all(_finite(v) and v >= 0 for v in (
                snapshot_max_age_s, confirm_max_age_s, gate_max_age_s)):
            raise ValueError("clear-flow ages must be finite and >= 0")
        self.snapshot_max_age_s = snapshot_max_age_s
        self.confirm_max_age_s = confirm_max_age_s
        self.gate_max_age_s = gate_max_age_s
        self.state = "idle"   # idle|snapshot|awaiting-confirm|
        #                       clear-sent|awaiting-reread|verified|
        #                       still-present|reread-unknown|refused
        self.audit = []
        self._addr = None
        self._snapshot = None        # (t, tuple[FaultDetail])
        self._snapshot_reply_parsed = False
        self._snapshot_consumed = False  # Phase 15 D-H2
        self._confirm = None         # (t, address, code tuple)
        self._request_t = None
        # Phase 6: per-ECU unresolved sends. A snapshot used to
        # reset a single _clear_sent flag, so ambiguous clear ->
        # failed re-read -> new snapshot re-armed a second send to
        # the same ECU, violating never-retransmit. An address
        # leaves this set only on a successful re-read.
        self._clear_unresolved = set()
        # Canonical byte sequence lives in workers.ClearFlow (D-H1);
        # this adapter adds snapshot/confirm/witness/audit interlocks
        # and drives it.  pending_actions: next canonical sends the
        # runner must perform (NRC21 retry, session, info erase,
        # session restore) -- hand-back/restore always included.
        self._seq = workers.ClearFlow()
        self.pending_actions = []

    def _log(self, t, event, address=None, detail=""):
        self.audit.append(AuditEntry(len(self.audit) + 1, t, event,
                                     address, detail))

    def _sequence_outstanding(self):
        """A canonical clear sequence is in flight (Phase 14
        D-H1): adapter awaiting states, or canonical state
        1-6/8 even under a caller-asserted re-read label
        (not-verified/still-present with the canonical sequence
        not yet advanced).  Snapshot/request must never abandon
        its pending step, evidence or session restore."""
        return self.state in ("awaiting-reread",
                              "sequence-incomplete",
                              "reread-unknown") \
            or self._seq.state in (1, 2, 3, 4, 5, 6, 8)

    def _refuse(self, t, address, reason):
        self._log(t, "clear-refused", address, reason)
        return False, reason

    def record_snapshot(self, address, dtcs, t):
        """Fresh read in this session, before any clear is discussed.
        The snapshot is the evidence record (screenshot/record first)."""
        if self._sequence_outstanding():
            # Phase 13 D-M3 + Phase 14 D-H1: a snapshot for ANY
            # ECU (incl. the other bank) must not abandon an
            # outstanding clear sequence / pending step / session
            # restore, including under a caller-asserted re-read
            # label.  Recovery is the step replies, a reply-parsed
            # re-read, abandon(), or resolve_unresolved_reply,
            # never a fresh snapshot.
            raise ValueError(
                f"clear sequence outstanding ({self.state} on "
                f"0x{self._addr:02X}); snapshot would abandon "
                "the in-flight sequence evidence/restore -- "
                "feed step replies or resolve_unresolved_reply")
        details = fault_details(address, dtcs)
        self._addr, self._snapshot = address, (t, tuple(details))
        self._snapshot_reply_parsed = False
        self._snapshot_consumed = False
        self._confirm = None
        self.state = "snapshot"
        self._log(t, "snapshot", address,
                  (" ".join(d.code for d in details) or "no faults")
                  + " (caller-asserted list; clear send requires "
                    "record_snapshot_reply)")
        return details

    def record_snapshot_reply(self, address, reply, t, mask=0x0C):
        """Snapshot from the actual 59 02 reply bytes, bound to
        this ECU and mask echo.  Only this provenance can arm a
        clear send."""
        if self._sequence_outstanding():
            # Phase 13 D-M3 + Phase 14 D-H1: a snapshot for ANY
            # ECU (incl. the other bank) must not abandon an
            # outstanding clear sequence / pending step / session
            # restore, including under a caller-asserted re-read
            # label.  Recovery is the step replies, a reply-parsed
            # re-read, abandon(), or resolve_unresolved_reply,
            # never a fresh snapshot.
            raise ValueError(
                f"clear sequence outstanding ({self.state} on "
                f"0x{self._addr:02X}); snapshot would abandon "
                "the in-flight sequence evidence/restore -- "
                "feed step replies or resolve_unresolved_reply")
        dtcs = parse_dtc_reply(address, reply, mask)
        if dtcs is None:
            raise ValueError("malformed/wrong-mask/duplicate DTC "
                             "reply: snapshot refused")
        details = fault_details(address, dtcs)
        self._addr, self._snapshot = address, (t, tuple(details))
        self._snapshot_reply_parsed = True
        self._snapshot_consumed = False
        self._confirm = None
        self.state = "snapshot"
        self._log(t, "snapshot", address,
                  (" ".join(d.code for d in details) or "no faults")
                  + " (reply-parsed 59 02)")
        return details

    def request_clear(self, address, gate, now):
        if address is None or isinstance(address, (list, tuple, set)):
            return self._refuse(now, None,
                                "clear-all refused: per-ECU only, "
                                "each bank separately")
        if type(address) is not int or address not in registry.BY_ADDR:
            return self._refuse(now, address,
                                "address not in F90 registry")
        if address not in self.allowed:
            return self._refuse(now, address,
                                "v1 clear is DME-only (0x12/0x13 "
                                "separately); read-only for this ECU")
        if self._sequence_outstanding():
            # Phase 14 D-H1: re-requesting mid-sequence moved the
            # adapter to awaiting-confirm, dropped the step reply
            # and unblocked an other-bank snapshot abandoning the
            # in-flight sequence/restore.  Refuse for ANY ECU.
            return self._refuse(
                now, address,
                f"clear sequence outstanding ({self.state} on "
                f"0x{self._addr:02X}); request refused, feed step "
                "replies / reply-parsed re-read or abandon()")
        if self._snapshot is None or self._addr != address:
            return self._refuse(now, address,
                                "no fresh snapshot for this ECU in "
                                "this session")
        if self._snapshot_consumed:
            # Phase 15 D-H2: age-fresh is not outcome-fresh.  A
            # snapshot that already armed an erase (verified,
            # still-present or not-verified) never re-arms one;
            # a legitimate second clear needs a new reply-parsed
            # snapshot showing what actually remains.
            return self._refuse(
                now, address,
                "snapshot consumed by the previous clear; "
                "record a fresh reply-parsed snapshot first")
        snap_t, details = self._snapshot
        if not _age_ok(now, snap_t, self.snapshot_max_age_s):
            return self._refuse(now, address, "snapshot stale; re-read")
        if not details:
            return self._refuse(now, address,
                                "no faults in snapshot; nothing to clear")
        ok, why = self._clear_gate(gate, now)
        if not ok:
            return self._refuse(now, address, why)
        self.state = "awaiting-confirm"
        self._request_t = now
        self._log(now, "clear-requested", address,
                  f"{len(details)} fault(s); awaiting explicit confirm")
        return True, "awaiting explicit confirm for this ECU only"

    def _clear_gate(self, gate, now):
        ok, why = gate_witness(gate, now, self.gate_max_age_s)
        if not ok:
            return False, why
        try:
            ignition_on = gate.ignition_on
            engine_on = gate.engine_on
        except Exception as e:
            return False, ("vehicle gate witness malformed "
                           f"({safe_exc_text(e)}); fail closed")
        if ignition_on is not True:
            return False, "ignition-on not confirmed"
        if engine_on is not False:
            return False, "engine-off not confirmed"
        return True, "parked, speed 0, ignition on, engine off"

    def confirm(self, address, codes, gate, now):
        """Explicit confirm naming the ECU and the exact snapshot
        codes. Returns (ok, Action|reason). Gate re-checked at send
        moment: moving since request aborts."""
        if self.state != "awaiting-confirm" \
                or type(address) is not int or address != self._addr:
            return self._refuse(now, address,
                                "no pending clear request for this ECU")
        if self._snapshot is None or self._snapshot_consumed:
            return self._refuse(
                now, address,
                "snapshot consumed by the previous clear; "
                "record a fresh reply-parsed snapshot first")
        snap_codes = tuple(d.code for d in self._snapshot[1])
        if not isinstance(codes, (list, tuple)) \
                or not all(type(c) is str for c in codes) \
                or tuple(c.upper() for c in codes) != snap_codes:
            return self._refuse(now, address,
                                "confirm codes do not match snapshot")
        if not _age_ok(now, self._snapshot[0],
                       self.snapshot_max_age_s):
            return self._refuse(now, address, "snapshot stale; re-read")
        if self._request_t is None or not _age_ok(
                now, self._request_t, self.confirm_max_age_s):
            self.state = "snapshot"
            return self._refuse(now, address,
                                "confirm expired; request again")
        ok, why = self._clear_gate(gate, now)
        if not ok:
            self.state = "snapshot"
            return self._refuse(now, address,
                                f"gate lost before send: {why}")
        if not self._snapshot_reply_parsed:
            return self._refuse(now, address,
                                "snapshot is caller-asserted; record "
                                "the 59 02 reply bytes first "
                                "(record_snapshot_reply)")
        if address in self._clear_unresolved:
            return self._refuse(now, address,
                                "clear already sent to this ECU and "
                                "its outcome is unresolved; never "
                                "retransmit, re-read instead")
        # Canonical start first, mutate adapter state only on
        # success (Phase 11 M8: no wedged half-confirmed flow).
        seq = workers.ClearFlow()
        st, _state, acts, _delay = seq.start(
            address, len(snap_codes), 1, 0, 0, 1,
            snapshot_count=len(snap_codes),
            confirm_named_count=len(snap_codes),
            ignition_on=1, engine_on=0)
        if st != workers.OK or len(acts) != 1:
            return self._refuse(now, address,
                                "canonical clear sequence refused "
                                f"start (status {st}); nothing sent")
        self._clear_unresolved.add(address)
        self._snapshot_consumed = True
        self._confirm = (now, address, snap_codes)
        self.state = "awaiting-reread"
        self._seq = seq
        self.pending_actions = []
        self._log(now, "clear-sent", address,
                  "14 FF FF FF single-send; re-read mandatory")
        a = acts[0]
        return True, Action("clear-dtc", a.ecu, a.data,
                            "per-ECU DME clear; canonical sequence "
                            "in workers.ClearFlow; re-read mandatory")

    # Expected request per canonical state: (SID, positive prefix
    # or exact positives).  Reply parsing is strict per step
    # (Phase 11 H3): empty, truncated, wrong-SID/echo replies are
    # malformed (code 6), never positive; a negative must be
    # exactly 7F <expected SID> <NRC>; NRC 0x78 (response pending)
    # is not a final reply and advances nothing.
    _STEP_REPLY = {
        1: (0x14, (b"\x54", b"\x54\xff\xff\xff")),
        2: (0x14, (b"\x54", b"\x54\xff\xff\xff")),
        4: (0x14, (b"\x54", b"\x54\xff\xff\xff")),
        3: (0x10, (b"\x50\x03",)),
        5: (0x31, (b"\x71\x01\x0f\x06",)),
    }

    def _reply_code(self, reply):
        """UDS reply -> canonical workers reply code for the step
        currently outstanding.  None = no-answer (4)."""
        if reply is None:
            return 4
        if not isinstance(reply, (bytes, bytearray)):
            return 6
        reply = bytes(reply)
        step = self._STEP_REPLY.get(self._seq.state)
        if step is None:
            return 6
        sid, positives = step
        if len(reply) == 3 and reply[0] == 0x7F and reply[1] == sid:
            if reply[2] == 0x78:
                return 7   # pending: not final, do not advance
            if reply[2] == 0x21:
                return 1
            if reply[2] in (0x22, 0x31, 0x7E, 0x7F):
                return 2
            return 3
        if self._seq.state in (1, 2, 4):
            return 0 if reply in positives else 6
        # session/info: positive SID + echo prefix, extra timing/
        # status bytes allowed after the echo.
        return 0 if any(reply.startswith(p) for p in positives) else 6

    def _clear_reply_writes(self, code):
        """True when feeding this reply would emit a non-handback
        write step (erase retry / extended session / session
        erase / info erase), mirroring workers.ClearFlow.reply.
        Re-read and session-restore transitions are hand-back
        class and never gated."""
        state = self._seq.state
        if state in (1, 2, 4) and code == 0:
            return True     # info-memory erase
        if state == 1 and code == 1:
            return True     # NRC21 erase retry
        if state in (1, 2) and code == 2:
            return True     # extended session 10 03
        return state == 3 and code == 0   # session erase

    def clear_reply(self, address, reply, t, gate=None, now=None):
        """Feed each canonical step's reply (erase, retry, session,
        info erase) with strict per-step parsing.  Next canonical
        sends land in pending_actions.  Ambiguous/no-answer/
        malformed = possibly delivered: never resend the erase,
        re-read only.  NRC 0x78 pending advances nothing.

        Phase 20 D20-02: reply-driven write steps re-check the
        fresh Park/speed-0/ignition/engine witness when one is
        supplied (gate/now); on gate loss the reply is NOT
        consumed and no write step is emitted -- re-feed it
        with a fresh witness or abandon().  Hand-back-class
        transitions (re-read, session restore) proceed ungated.
        With no witness supplied, gating is runner-owned:
        pending_actions must go through run_sequence/collector
        with a per-step gate_check, never straight to a
        transport."""
        if self.state not in ("awaiting-reread",
                              "sequence-incomplete",
                              # Phase 14 D-H1: a failed re-read
                              # recorded before the outstanding
                              # step reply must not strand it;
                              # the step reply is the missing
                              # evidence and stays feedable.
                              "reread-unknown") \
                or isinstance(address, bool) \
                or not isinstance(address, int) or address != self._addr:
            self._log(t, "clear-reply-dropped", address,
                      "no clear step awaiting a reply for this ECU")
            return False, "dropped"
        if self._seq.state not in (1, 2, 3, 4, 5):
            self._log(t, "clear-reply-dropped", address,
                      "canonical sequence is at re-read; use "
                      "record_reread with the parsed DTC list")
            return False, "dropped: record the re-read instead"
        code = self._reply_code(reply)
        if code == 7:
            self._log(t, "clear-pending", address,
                      "NRC 78 response pending; awaiting final reply")
            return True, "response pending; awaiting final reply"
        if (gate is not None or now is not None) \
                and self._clear_reply_writes(code):
            ok, why = self._clear_gate(
                gate, t if now is None else now)
            if not ok:
                self._log(t, "clear-reply-gate-lost", address,
                          f"gate lost before reply-driven write "
                          f"step ({why}); reply not consumed, "
                          "no write emitted")
                return False, (f"gate lost ({why}); reply not "
                               "consumed, no write step emitted; "
                               "re-feed with a fresh witness or "
                               "abandon()")
        st, _state, acts, delay = self._seq.reply(code)
        self.state = "awaiting-reread"
        self.pending_actions = [
            Action("clear-sequence", a.ecu, a.data,
                   f"canonical step, delay {delay} ms",
                   handback=a.handback, unverified=a.unverified,
                   confirm_target=a.confirm_target)
            for a in acts]
        if reply is None:
            self._log(t, "clear-ambiguous", address,
                      "no reply: possibly delivered, never retransmit")
            return True, "ambiguous; re-read required, do not resend"
        if code == 6:
            shown = bytes(reply).hex() \
                if isinstance(reply, (bytes, bytearray)) \
                else type(reply).__name__
            self._log(t, "clear-reply-malformed", address,
                      f"malformed/wrong-SID reply {shown}; "
                      "possibly delivered, re-read only")
            return True, ("malformed reply; re-read required, "
                          "do not resend")
        if code == 0:
            self._log(t, "clear-accepted", address,
                      "positive reply; sequence continues, "
                      "still requires re-read")
            return True, "accepted; re-read required"
        self._log(t, "clear-refused-by-ecu", address,
                  f"reply {bytes(reply).hex()}; canonical next step "
                  f"{[a.payload.hex() for a in self.pending_actions]}")
        return True, "refused by ECU; re-read required"

    def record_reread_reply(self, address, reply, t, mask=0x0C):
        """Re-read from actual 59 02 reply bytes (mask echo bound).
        reply=None = re-read failed (unknown, never retransmit)."""
        if reply is None:
            return self.record_reread(address, None, t)
        dtcs = parse_dtc_reply(address, reply, mask)
        if dtcs is None:
            self._log(t, "reread-malformed", address,
                      "malformed/wrong-mask/duplicate 59 02 reply; "
                      "outcome unknown, re-read again")
            return self.record_reread(address, None, t)
        return self._record_reread(address, dtcs, t,
                                   reply_parsed=True)

    def record_reread(self, address, dtcs, t):
        """Caller-asserted DTC list: can show still-present, but
        can never prove verified (use record_reread_reply)."""
        return self._record_reread(address, dtcs, t,
                                   reply_parsed=False)

    def _record_reread(self, address, dtcs, t, reply_parsed):
        """Mandatory re-read after clear.  Verified requires the
        full canonical sequence proven (erase + info + session
        when needed) AND zero DTCs here; zero DTCs without that
        provenance is 'not-verified', faults remaining is
        'still-present'.  Step replies are NEVER fabricated
        (Phase 11 H3): a re-read recorded while canonical steps
        are still outstanding is sequence-incomplete and the
        pending step stays pending.  dtcs=None = re-read failed:
        unresolved, bounded re-read retries, never retransmit."""
        if (self.state not in ("awaiting-reread", "reread-unknown",
                               "sequence-incomplete")
                # Phase 14 D-H1: a caller-asserted re-read only
                # labels (not-verified/still-present) without
                # advancing the canonical sequence, so a later
                # reply-parsed re-read is still accepted here
                # while canonical state is 6/8.
                and not (self.state in ("not-verified",
                                        "still-present")
                         and self._seq.state in (6, 8))) \
                or isinstance(address, bool) \
                or not isinstance(address, int) or address != self._addr:
            self._log(t, "reread-dropped", address, "unexpected re-read")
            return False, "dropped"
        if dtcs is None:
            self.state = "reread-unknown"
            if self._seq.state == 6:
                _st, _state, acts, delay = self._seq.reply(4)
                # Bounded re-read retry, or on exhaustion the
                # 10 01 session-restore hand-back (Phase 14
                # D-M6) -- either way pending_actions carries it.
                self.pending_actions = [
                    Action("clear-session-restore"
                           if a.data == b"\x10\x01"
                           else "clear-sequence", a.ecu, a.data,
                           "restore default session (hand-back); "
                           "re-read recovery in default session"
                           if a.data == b"\x10\x01" else
                           f"re-read again, delay {delay} ms",
                           handback=True)
                    for a in acts]
            self._log(t, "reread-failed", address,
                      "clear outcome unknown; do not claim cleared; "
                      "re-read again to resolve, never retransmit")
            return True, "unknown: re-read failed"
        remaining = fault_details(address, dtcs)
        if self._seq.state in (1, 2, 3, 4, 5):
            self.state = "sequence-incomplete"
            self._log(t, "reread-sequence-incomplete", address,
                      f"{len(remaining)} fault(s) on re-read but "
                      "canonical step replies outstanding; "
                      "nothing fabricated, not verified")
            return False, ("sequence incomplete: feed the "
                           "outstanding step replies, then "
                           "record the re-read; not verified")
        if not reply_parsed:
            # Label only (Phase 14 D-H1): a caller-asserted list
            # never advances the canonical sequence to terminal,
            # never resolves the unresolved set and never emits/
            # drops the session restore in pending_actions, so a
            # genuine reply-parsed re-read can still verify.
            self.state = "still-present" if remaining \
                else "not-verified"
            self._log(t, "reread-caller-asserted", address,
                      f"{len(remaining)} fault(s) caller-asserted; "
                      f"{self.state} label only, canonical "
                      "sequence not advanced, reply-parsed "
                      "re-read still required")
            return True, (f"{len(remaining)} fault(s) remain on "
                          f"0x{address:02X}; {self.state} "
                          "(caller-asserted label only; "
                          "reply-parsed re-read still required)")
        if self._seq.state == 8:
            self._seq.retry_reread()
        if self._seq.state != 6:
            self._log(t, "reread-dropped", address,
                      "canonical sequence already terminal")
            return False, "dropped"
        code = 0 if not remaining else 5
        _st, _state, acts, _d = self._seq.reply(code)
        self.pending_actions = [
            Action("clear-session-restore", a.ecu, a.data,
                   "restore default session (hand-back)",
                   handback=True)
            for a in acts]
        before = {d.code for d in self._snapshot[1]}
        after = {d.code for d in remaining}
        if reply_parsed:
            self._clear_unresolved.discard(address)
        # Caller-asserted list never verifies and never resolves
        # the unresolved-send set (Phase 12 D-M5).
        self.state = ("verified" if reply_parsed
                      and self._seq.state == 7 else
                      "still-present" if remaining else
                      "not-verified")
        self._log(t, "reread", address,
                  f"before {sorted(before)} after {sorted(after)} "
                  f"state {self.state}")
        return True, (f"{len(remaining)} fault(s) remain on "
                      f"0x{address:02X}; {self.state}")

    def _resolve_blocked(self, address):
        """Phase 15 D-H1: while a canonical sequence is in
        flight, only its own ECU in a resolvable state may be
        resolved; resolving the other bank must never overwrite
        _addr/_snapshot/state and strand the outstanding step,
        pending evidence or session restore."""
        if not self._sequence_outstanding():
            return None
        resolvable = address == self._addr and (
            self.state in ("reread-unknown", "awaiting-reread")
            or (self.state in ("not-verified", "still-present")
                and self._seq.state in (6, 8)))
        if resolvable:
            return None
        return (f"clear sequence outstanding ({self.state} on "
                f"0x{self._addr:02X}); resolve refused for "
                f"0x{address:02X} -- feed the outstanding step "
                "replies / reply-parsed re-read or abandon()")

    def resolve_unresolved(self, address, dtcs, t):
        """Explicit recovery from reread-unknown: a fresh successful
        read resolves an ambiguous clear.  A plain new snapshot
        does NOT re-arm a clear; this named step does, and only
        with read data.  Sequence-incomplete is not resolved by a
        read alone -- the outstanding step replies are the
        missing evidence."""
        if address not in self._clear_unresolved or dtcs is None:
            return False, ("nothing unresolved for this ECU, or no "
                           "fresh read supplied")
        blocked = self._resolve_blocked(address)
        if blocked:
            return False, blocked
        if self.state == "sequence-incomplete" \
                and address == self._addr:
            return False, ("sequence incomplete: feed outstanding "
                           "step replies first; a re-read alone "
                           "does not prove the sequence")
        if self.state in ("reread-unknown", "awaiting-reread") \
                and address == self._addr:
            return False, ("caller-asserted list cannot resolve an "
                           "unresolved clear; use "
                           "resolve_unresolved_reply with 59 02 bytes")
        return False, ("caller-asserted list cannot resolve an "
                       "unresolved clear; use "
                       "resolve_unresolved_reply with 59 02 bytes")

    def resolve_unresolved_reply(self, address, reply, t, mask=0x0C):
        """Resolve an ambiguous clear with a reply-parsed read."""
        dtcs = parse_dtc_reply(address, reply, mask) \
            if reply is not None else None
        if address not in self._clear_unresolved or dtcs is None:
            return False, ("nothing unresolved for this ECU, or "
                           "malformed 59 02 reply supplied")
        blocked = self._resolve_blocked(address)
        if blocked:
            self._log(t, "clear-resolve-refused", address, blocked)
            return False, blocked
        if self.state == "sequence-incomplete" \
                and address == self._addr:
            return False, ("sequence incomplete: feed outstanding "
                           "step replies first; a re-read alone "
                           "does not prove the sequence")
        if (self.state in ("reread-unknown", "awaiting-reread")
                # Phase 14 D-H1: caller-labelled but canonical
                # sequence still at re-read: this reply-parsed
                # read is the verifying re-read, not merely a
                # fresh snapshot that loses the verified outcome.
                or (self.state in ("not-verified", "still-present")
                    and self._seq.state in (6, 8))) \
                and address == self._addr:
            return self.record_reread_reply(address, reply, t, mask)
        remaining = fault_details(address, dtcs)
        self._clear_unresolved.discard(address)
        self._addr, self._snapshot = address, (t, tuple(remaining))
        self._snapshot_reply_parsed = True
        self._snapshot_consumed = False
        self.state = "snapshot"
        self._log(t, "reread-resolved", address,
                  f"{len(remaining)} fault(s) on fresh read; "
                  "unresolved clear resolved by evidence")
        return True, "resolved by fresh read; new clear needs new " \
                     "request + confirm naming codes"

    def abandon(self, t):
        """Operator abandon of an outstanding clear (Phase 14).
        Supersedes any pending canonical step (nothing actuating
        is emitted after abandon), emits only the session-restore
        hand-back if 10 03 was emitted, and lands not-verified.
        The ECU stays in _clear_unresolved: outcome unknown, never
        retransmit, resolve later by a fresh reply-parsed read
        (resolve_unresolved_reply).  No outstanding sequence:
        refused, nothing emitted."""
        if not self._sequence_outstanding():
            # Incl. caller-asserted label with canonical sequence
            # still at re-read (Phase 14 D-H1).
            return False, "no clear sequence outstanding to abandon"
        _st, _state, acts, _delay = self._seq.abandon()
        self.pending_actions = [
            Action("clear-session-restore", a.ecu, a.data,
                   "abandon: restore default session (hand-back)",
                   handback=True)
            for a in acts]
        self.state = "not-verified"
        self._log(t, "clear-abandoned", self._addr,
                  "operator abandon; outcome unresolved, never "
                  "retransmit, resolve by fresh read")
        return True, ("abandoned: not verified, outcome unresolved; "
                      "session restore in pending_actions, resolve "
                      "by fresh read, never retransmit")


# ----------------------------------------------------------------------
# 4. MStrobe gate state machine
# ----------------------------------------------------------------------

# BDC held outputs that work / are virtual on this FLM01 car
# (f90-profile s5.3). Front indicators 0x0D/0x0E are virtual: accepted,
# nothing lights. They are in VIRTUAL so no code path can emit them.
VIRTUAL_HELD = {0x0D: "front indicator L (virtual)", 
                0x0E: "front indicator R (virtual)"}
MIRROR_HELD = {"left": 0x10, "right": 0x11}     # work (profile s5.3)
REAR_INDICATOR_HELD = {"left": 0x20, "right": 0x21}
# BDC timed functions (2E D5 42 00 <fn> <ticks BE>, 10 ms ticks).
TIMED_BOTH_BEAMS = {"low": 0x03, "high": 0x05}  # both sides, explicit
# lamp_allowed (D-H5, upstream mstrobe_worker.c): dipped beam is
# never pulsed or switched on -- held 0x01/0x02, timed fn 0x03 and
# bulk 0xFE refused when switching ON; OFF/hand-back always allowed.
DIPPED_HELD = {0x01: "dipped beam L (AL_L)", 0x02: "dipped beam R (AL_R)"}
ALLOWED_HELD_ON = frozenset({0x10, 0x11, 0x20, 0x21})  # mirror+rear only


def lamp_allowed(d542, code, on):
    return workers.lamp_allowed(d542, code, on)
# Timed-function allowlist: canonical table in workers
# (f90-profile s5.2).  Denylist messages below are for the named
# traps; every other non-allowlist byte is refused too (H4).
TIMED_ALLOWLIST = workers.TIMED_ALLOWLIST
TIMED_FORBIDDEN = {0x06: "front indicator L is not a timed function",
                   0x07: "front indicator R is not a timed function",
                   0x08: "front fogs not fitted on this F90",
                   0x1D: "BDC_G05-only welcome function",
                   0x1E: "BDC_G05-only goodbye function"}


class StrobeGate:
    """Park+speed-0 gated lighting. States: idle|running|handing-back|
    stopped. STOP is always allowed and always hands back."""

    def __init__(self, gate_max_age_s=2.0, step_timeout_s=5.0,
                 max_run_s=120.0, handback_retries=3):
        if not all(_finite(v) and v > 0 for v in (
                gate_max_age_s, step_timeout_s, max_run_s)) \
                or isinstance(handback_retries, bool) \
                or not isinstance(handback_retries, int) \
                or handback_retries < 0:
            raise ValueError("strobe timeouts must be finite/positive, "
                             "handback_retries an int >= 0")
        self.gate_max_age_s = gate_max_age_s
        self.step_timeout_s = step_timeout_s
        self.max_run_s = max_run_s
        self.handback_retries = handback_retries
        self.state = "idle"
        self.sessions = set()        # ECUs in extended session 10 03
        self.held = []               # BDC held outputs, in write order
        self.timed = []              # BDC timed fns running
        self.flm_active = set()      # FLM sides with routine running
        self.pending_handback = []   # outputs whose hand-back failed
        self.awaiting_handback = []  # emitted, not yet confirmed
        self.awaiting_timed = []     # timed ends awaiting confirm
        self.awaiting_flm = []       # FLM stops awaiting confirm
        self.awaiting_session = []   # 10 01 defaults awaiting confirm
        self.last_stop_actions = []  # most recent STOP hand-back set
        self._handback_tries = {}
        self._session_retries = set()  # ECUs that used their retry
        self._off_fallback_sent = set()
        self.log = []
        self._started = None
        self._last_step = None
        # FLM01 car-proven map + pacing (2026-12-14).
        self._flm_pacer = workers.FlmPacer()
        self._flm_levels = {FLM_LEFT: [0] * 12,
                            FLM_RIGHT: [0] * 12}
        self._flm_last_frame = {FLM_LEFT: None, FLM_RIGHT: None}

    def _note(self, msg):
        self.log.append(msg)

    # -- start / step -------------------------------------------------
    def _clock_in_domain(self, now):
        """RCD19-05: one clock contract everywhere.  The
        1e12 monotonic-seconds domain bound (_CLOCK_MAX_S,
        defined with the FLM path below) used to apply
        only in _now_ms, so start(gate, 10**400) returned
        running on an absurd finite clock.  Start, step
        and tick now refuse/hand back outside
        0 <= now <= _CLOCK_MAX_S, exactly as _now_ms."""
        return _finite(now) and 0 <= now <= self._CLOCK_MAX_S

    def start(self, gate, now, confirm=False):
        if not workers.confirm_named(confirm, "strobe:start"):
            # Named confirm only (R7): legacy boolean True retired.
            return False, ("explicit confirm required to start "
                           "strobe (confirm='strobe:start')")
        if self.state == "running":
            return False, "already running"
        if self.pending_handback or self.awaiting_handback \
                or self.awaiting_timed or self.awaiting_flm \
                or self.awaiting_session:
            return False, ("previous hand-back incomplete; outputs "
                           "still owned, refusing to start")
        if not self._clock_in_domain(now):
            self._note("start refused: clock invalid")
            return False, "refused: clock invalid (fail closed)"
        ok, why = gate_witness(gate, now, self.gate_max_age_s)
        if not ok and "missing" in why:
            self._note("start refused: gate witness missing")
            return False, "refused: vehicle gate witness missing (fail closed)"
        if not ok:
            self._note(f"start refused: {why}")
            return False, f"refused: {why} (fail closed)"
        self.state = "running"
        self._session_retries = set()
        self._started = self._last_step = now
        self._note("started: Park + speed 0 confirmed fresh")
        return True, "running"

    def _step_gate(self, gate, now):
        """Before every step. Gate loss = immediate hand-back."""
        if self.state != "running":
            return False, "not running", []
        # Phase 19 D19-01: the max-run / step-timeout caps and
        # clock monotonicity live here, not only in tick(): a
        # caller that steps without ticking could hold outputs
        # indefinitely, and a backwards `now` rewrote
        # _last_step so a later tick saw no age.  Any cap or
        # clock violation hands back via stop() before the
        # gate witness is even consulted.
        try:
            step_age = now - self._last_step
            run_age = now - self._started
        except (OverflowError, TypeError):
            step_age = run_age = None
        if not self._clock_in_domain(now) \
                or step_age is None \
                or not _finite(step_age) or not _finite(run_age):
            actions = self.stop(now, reason="clock invalid")
            return False, ("refused, handed back: clock "
                           "invalid"), actions
        if step_age < 0 or run_age < 0:
            actions = self.stop(now, reason="clock backwards")
            return False, ("refused, handed back: clock "
                           "backwards"), actions
        if step_age > self.step_timeout_s:
            actions = self.stop(now, reason="step timeout")
            return False, ("refused, handed back: step "
                           "timeout"), actions
        if run_age > self.max_run_s:
            actions = self.stop(now, reason="max run")
            return False, ("refused, handed back: max run"), \
                actions
        # Phase 19: a raising/malformed witness is gate loss,
        # so it hands back exactly like a missing witness --
        # it previously escaped _step_gate with outputs held.
        # D19-03: a BaseException (KeyboardInterrupt/SystemExit)
        # from the witness also transitions to handing-back
        # first (the set is in last_stop_actions for the caller
        # that catches it), then re-raises -- interrupt
        # semantics are preserved, held outputs are not
        # stranded in `running`.
        try:
            ok, why = gate_witness(gate, now, self.gate_max_age_s)
        except BaseException:
            self.stop(now, reason="gate witness interrupted")
            raise
        if not ok and "missing" in why:
            actions = self.stop(now, reason="gate witness missing")
            return False, "refused, handed back: gate witness missing", actions
        if not ok:
            actions = self.stop(now, reason=f"gate lost: {why}")
            return False, f"refused, handed back: {why}", actions
        self._last_step = now
        return True, "ok", []

    def open_session(self, ecu, gate, now):
        """Extended session 10 03 per module, only while gated."""
        if isinstance(ecu, bool) or not isinstance(ecu, int) \
                or ecu not in (BDC, FLM_LEFT, FLM_RIGHT):
            return False, f"no lighting session for {_short_repr(ecu)}", []
        ok, why, actions = self._step_gate(gate, now)
        if not ok:
            return False, why, actions
        self.sessions.add(ecu)
        a = workers.session_action(ecu, True)
        return True, "session", [Action("session-extended", a.ecu,
                                        a.data)]

    # -- outputs --------------------------------------------------------
    # -- FLM01 (car-proven map 2026-12-14, paced) ----------------
    def _flm_ecu(self, side):
        return {"left": FLM_LEFT, "right": FLM_RIGHT}.get(side) \
            if isinstance(side, str) else None

    def _flm_stop(self, ecu, reason="hand-back"):
        self.flm_active.discard(ecu)
        self._flm_levels[ecu] = [0] * 12
        self._flm_last_frame[ecu] = None
        if ecu not in self.awaiting_flm:
            self.awaiting_flm.append(ecu)
        a = workers.flm_stop_action(ecu)
        return Action("flm01-stop", a.ecu, a.data,
                      f"{reason}: FLM01 routine stop (ungated, "
                      "never paced); prior FLM levels restoration "
                      "UNVERIFIED",
                      handback=True, unverified=True)

    # Clock domain bound (Phase 13 D-L2): monotonic seconds
    # beyond this are a broken clock, not a time.  int(now*1000)
    # on 1e308 raised OverflowError instead of handing back.
    _CLOCK_MAX_S = 1e12

    @classmethod
    def _now_ms(cls, now):
        if not _finite(now) or now < 0 or now > cls._CLOCK_MAX_S:
            return None
        return int(now * 1000)  # RCD19-05: same domain as start/step/tick

    def _flm_emit(self, ecu, levels, gate, now, what):
        """Paced/debounced composed-frame emit.  Identical frame
        inside the toggle interval coalesces (no re-send);
        a different frame inside the interval/cooldown is
        refused with the wait, levels unchanged -- caller
        retries, nothing queues blind.  Gate checked first."""
        # Gate before session (Phase 14 D-M4): gate loss hands
        # back immediately whatever session happens to be open.
        ok, why, actions = self._step_gate(gate, now)
        if not ok:
            return False, why, actions
        if ecu not in self.sessions:
            return False, "extended session not open for this FLM", []
        try:
            frame = workers.flm_composed_action(ecu, levels).data
        except ValueError as e:
            return False, str(e), []
        now_ms = self._now_ms(now)
        if now_ms is None:
            return False, ("clock out of domain; FLM handed "
                           "back (routine stop, ungated)"), \
                [self._flm_stop(ecu, reason="clock invalid")]
        if frame == self._flm_last_frame[ecu]:
            allowed, _wait = self._flm_pacer.check(ecu, now_ms)
            if not allowed:
                return True, (f"{what}: debounced/coalesced "
                              "(identical FLM frame, not re-sent)"), []
        allowed, wait = self._flm_pacer.check(ecu, now_ms)
        if not allowed:
            return False, (f"FLM pacing: wait {wait} ms before "
                           f"next toggle on 0x{ecu:02X} "
                           "(fast toggling timed out on this "
                           "car); nothing sent"), []
        self._flm_pacer.record(ecu, now_ms)
        self._flm_levels[ecu] = list(levels)
        self._flm_last_frame[ecu] = frame
        self.flm_active.add(ecu)
        return True, what, [Action(
            "flm01-routine", ecu, frame,
            "car-proven FLM01 channel map (2026-12-14); "
            "low/none channels 0; never FLM02 2E D6 DC")]

    def flm_whole_side(self, side, pwm, gate, now):
        """Whole side = every ON element at pwm (DRL/high/
        cornering/side-marker per car-proven map); low/none
        channels 0.  pwm=0 is routine-stop hand-back, ungated
        and unpaced."""
        ecu = self._flm_ecu(side)
        if ecu is None:
            return False, f"bad side {side!r}", []
        if not _finite(pwm) or not 0 <= pwm <= 100 or int(pwm) != pwm:
            return False, f"PWM {pwm!r} not an integer 0-100", []
        if int(pwm) == 0:
            return True, "hand-back: FLM01 routine stop (ungated)", \
                [self._flm_stop(ecu)]
        levels = [0] * 12
        for el in workers.FLM01_ON_ELEMENTS:
            for ch in workers.FLM01_CHANNELS[el]:
                levels[ch - 1] = int(pwm)
        return self._flm_emit(ecu, levels, gate, now,
                              "whole-side FLM01 (ON elements, "
                              "car-proven map)")

    def _flm_partial_off(self, ecu, levels, gate, now, what):
        """Partial element/channel OFF with other levels still
        on (Phase 17 D17-07).  Composing the remaining levels
        is actuation (it re-emits ON levels), so it stays
        gated/session/paced while running -- never ungated.
        But when composition is impossible because the show is
        not running or the FLM session is not open (tracking
        loss/restart shapes), OFF must not strand outputs with
        no hand-back: emit the whole-side routine-stop
        hand-back instead (more off, never more on).  Pacing
        refusal while running+session stays a refusal with
        wait: remaining levels were already on, caller retries
        or STOPs.  Gate loss already stop-alls in _flm_emit."""
        ok, why, actions = self._flm_emit(ecu, levels, gate, now,
                                          what)
        if ok or actions:
            return ok, why, actions
        if self.state != "running" or ecu not in self.sessions:
            return True, ("hand-back: FLM01 routine stop "
                          "(partial OFF cannot compose: "
                          f"{why}; whole side handed back, "
                          "ungated)"), [self._flm_stop(ecu)]
        return ok, why, actions

    def flm_element(self, side, element, pwm, gate, now):
        """Named element via car-proven map, composed with the
        side's other current levels.  Low on refused (dipped),
        indicator refused (no FLM01 channel), none refused.
        Element off with nothing else on = routine stop."""
        ecu = self._flm_ecu(side)
        if ecu is None:
            return False, f"bad side {side!r}", []
        if not _finite(pwm) or not 0 <= pwm <= 100 or int(pwm) != pwm:
            return False, f"PWM {pwm!r} not an integer 0-100", []
        if int(pwm):
            try:
                workers.flm_element_action(ecu, element, int(pwm))
            except ValueError as e:
                return False, str(e), []
        elif not isinstance(element, str) \
                or element not in workers.FLM01_CHANNELS:
            # Phase 19 D19-04: unhashable element (list/dict)
            # crashed this OFF path with TypeError; an
            # OFF/hand-back-shaped call must refuse structured
            # exactly like the PWM>0 canonical path.
            # Element-off (incl. low/none) is composed with the
            # side's other levels below or routine stop; the
            # canonical all-zero frame is invalid standalone
            # (Phase 13 D-L3).  Indicator has no FLM channel.
            return False, ("no front-indicator channel on FLM01 "
                           "(car-proven 2026-12-14); "
                           "mirror-repeater/BDC route only"
                           if element == "indicator" else
                           f"FLM element {_short_repr(element)} "
                           "refused"), []
        levels = list(self._flm_levels[ecu])
        for ch in workers.FLM01_CHANNELS.get(element, ()):
            levels[ch - 1] = int(pwm)
        if not any(levels):
            return True, "hand-back: FLM01 routine stop (ungated)", \
                [self._flm_stop(ecu)]
        what = (f"FLM01 {element} CH"
                f"{workers.FLM01_CHANNELS[element]} "
                "(car-proven map)")
        if int(pwm) == 0:
            return self._flm_partial_off(ecu, levels, gate, now,
                                         what)
        return self._flm_emit(ecu, levels, gate, now, what)

    def flm_channel(self, side, channel, pwm, gate, now):
        """Single channel via car-proven map, composed with the
        side's other levels.  CH2/3/9 low and CH8/11/12 none
        refused on."""
        ecu = self._flm_ecu(side)
        if ecu is None:
            return False, f"bad side {side!r}", []
        if not _finite(pwm) or not 0 <= pwm <= 100 or int(pwm) != pwm:
            return False, f"PWM {pwm!r} not an integer 0-100", []
        if int(pwm):
            try:
                workers.flm_channel_action(ecu, channel, int(pwm))
            except ValueError as e:
                return False, str(e), []
        elif not isinstance(channel, int) \
                or isinstance(channel, bool) \
                or channel not in workers.FLM01_CHANNEL_ELEMENT:
            return False, f"FLM channel {channel!r} refused", []
        levels = list(self._flm_levels[ecu])
        levels[channel - 1] = int(pwm)
        if not any(levels):
            return True, "hand-back: FLM01 routine stop (ungated)", \
                [self._flm_stop(ecu)]
        what = (f"FLM01 CH{channel} "
                f"({workers.FLM01_CHANNEL_ELEMENT[channel]}, "
                "car-proven map)")
        if int(pwm) == 0:
            return self._flm_partial_off(ecu, levels, gate, now,
                                         what)
        return self._flm_emit(ecu, levels, gate, now, what)

    def flm_timeout(self, side, now):
        """FLM reply timeout recovery: routine-stop hand-back
        (ungated/unpaced), levels cleared, pacing cooldown with
        backoff before the next toggle on that side.  The other
        side is unaffected.  Returns (ok, why, actions)."""
        ecu = self._flm_ecu(side) if isinstance(side, str) else \
            side if side in (FLM_LEFT, FLM_RIGHT) else None
        if ecu is None:
            return False, f"bad FLM side {side!r}", []
        now_ms = self._now_ms(now)
        if now_ms is None:
            # Broken clock: stop hand-back still emitted
            # ungated; cooldown cannot be stamped (Phase 13
            # D-L2) and is reported unknown, never guessed.
            self._note(f"FLM 0x{ecu:02X} timeout, clock out of "
                       "domain: stop hand-back, cooldown unknown")
            return False, (f"FLM 0x{ecu:02X} timeout: handed "
                           "back, clock out of domain, pacing "
                           "cooldown unknown"), \
                [self._flm_stop(ecu, reason="timeout recovery")]
        _act, until = self._flm_pacer.timeout(ecu, now_ms)
        self._note(f"FLM 0x{ecu:02X} timeout: stop hand-back, "
                   f"cooldown until {until} ms")
        return False, (f"FLM 0x{ecu:02X} timeout: handed back, "
                       f"pacing cooldown until {until} ms"), \
            [self._flm_stop(ecu, reason="timeout recovery")]

    def flm_reply_result(self, ecu, ok, now):
        """Worker FLM reply: positive resets timeout backoff;
        failure/None is timeout recovery (stop + cooldown)."""
        if ecu not in (FLM_LEFT, FLM_RIGHT):
            return False, f"bad FLM ecu {ecu!r}", []
        if ok is True:
            self._flm_pacer.success(ecu)
            return True, "FLM reply ok; timeout backoff reset", []
        return self.flm_timeout(ecu, now)

    def front_indicator(self, side, on, gate, now):
        """Front indicator = mirror-repeater held output ONLY.
        Car-proven 2026-12-14: NO front-indicator channel on
        FLM01, BDC held 0x0D/0x0E virtual, timed 0x06/0x07
        NRC -- mirror/BDC route is the route.  Steady on/off.
        OFF is hand-back, always emitted ungated."""
        if not isinstance(side, str) or side not in MIRROR_HELD:
            return False, f"bad side {side!r}", []
        if type(on) is not bool:
            return False, f"on must be bool, not {on!r}", []
        mirror = MIRROR_HELD[side]
        if not on:
            return True, "hand-back: mirror release", \
                self._handback_one(mirror, track=True)
        ok, why, actions = self._step_gate(gate, now)
        if not ok:
            return False, why, actions
        if BDC not in self.sessions:
            return False, "extended session not open for BDC", []
        return True, ("front indicator via mirror repeater only "
                      "(no FLM01 indicator channel, car-proven)"), \
            [self._hold(mirror, 100)]

    def rear_indicator(self, side, on, gate, now):
        if not isinstance(side, str) or side not in REAR_INDICATOR_HELD:
            return False, f"bad side {side!r}", []
        if type(on) is not bool:
            return False, f"on must be bool, not {on!r}", []
        out_id = REAR_INDICATOR_HELD[side]
        if not on:   # hand-back always, ungated (D-M4)
            return True, "hand-back: rear indicator release", \
                self._handback_one(out_id, track=True)
        ok, why, actions = self._step_gate(gate, now)
        if not ok:
            return False, why, actions  # gate loss hands back first
        if BDC not in self.sessions:
            return False, "extended session not open for BDC", []
        return True, "rear indicator held output", [self._hold(out_id, 100)]

    def beam(self, side, kind, on, gate, now):
        """Per-side beam via car-proven FLM01 element channels
        (high CH5+7; low CH2+3+9 mapped but never switched on
        by MStrobe, lamp_allowed).  Both-sides is the explicit
        BDC timed button (high only on).  OFF is hand-back."""
        if not isinstance(kind, str) or kind not in TIMED_BOTH_BEAMS:
            return False, f"bad beam {kind!r}", []
        if type(on) is not bool:
            return False, f"on must be bool, not {on!r}", []
        if side in ("left", "right"):
            if kind == "low" and on:
                return False, ("refused: dipped/low beam never "
                               "switched on by MStrobe "
                               "(lamp_allowed); FLM01 low "
                               "CH2+3+9 mapped, forced 0"), []
            return self.flm_element(side, kind, 100 if on else 0,
                                    gate, now)
        if side == "both":
            if kind == "low" and on:
                return False, ("refused: timed dipped beam (fn 0x03) "
                               "is never switched on (lamp_allowed)"), []
            return self.timed_function(TIMED_BOTH_BEAMS[kind],
                                       6000 if on else 1, gate, now)
        return False, f"bad side {side!r}", []

    def timed_function(self, fn, ticks, gate, now):
        if isinstance(fn, bool) or not isinstance(fn, int) \
                or not 0 <= fn <= 0xFF:
            return False, f"timed function {fn!r} not a byte", []
        if fn in TIMED_FORBIDDEN:
            return False, f"refused: {TIMED_FORBIDDEN[fn]}", []
        if fn not in TIMED_ALLOWLIST:
            return False, (f"refused: timed function 0x{fn:02X} is "
                           "not in the F90 profile s5.2 allowlist "
                           "(0x10/0x11 are parking lights that "
                           "chime, not mirror indicators)"), []
        if not isinstance(ticks, int) or isinstance(ticks, bool) \
                or not 1 <= ticks <= workers.TIMED_TICK_MAX:
            return False, (f"ticks must be 1..{workers.TIMED_TICK_MAX} "
                           "(10 ms units, 120 s host renew bound R7); "
                           "ticks=0 does not end a function, use 1"), []
        if not lamp_allowed(True, fn, ticks != 1):
            return False, ("refused: dipped beam timed fn 0x03 is "
                           "never pulsed or switched on "
                           "(lamp_allowed); ticks=1 ends it"), []
        if ticks > workers.TIMED_TICK_CAPS.get(
                fn, workers.TIMED_TICK_MAX):
            return False, (f"refused: timed function 0x{fn:02X} "
                           f"capped at {workers.TIMED_TICK_CAPS[fn]} "
                           "ticks (renew window, profile s5.2)"), []
        if fn in (0x0C, 0x0D) and ticks != 1:
            return False, ("refused: brake 0x0C + extension 0x0D "
                           "start only as the brake() pair, never "
                           "alone (profile s5.2)"), []
        if ticks == 1:
            # End/OFF direction: always emitted, never gated by
            # running state, gate witness, or session (FIX2 D-M4),
            # for every allowlisted function after a restart too.
            if fn in self.timed:
                self.timed.remove(fn)
            if fn not in self.awaiting_timed:
                self.awaiting_timed.append(fn)
            a = workers.strobe_timed_action(fn, 1)
            return True, "hand-back: timed function end (ungated)", [
                Action("bdc-timed", a.ecu, a.data,
                       "timed end ticks=1 (hand-back, ungated)",
                       handback=True)]
        # Gate before session (Phase 14 D-M4).
        ok, why, actions = self._step_gate(gate, now)
        if not ok:
            return False, why, actions
        if BDC not in self.sessions:
            return False, "extended session not open for BDC", []
        if fn not in self.timed:
            self.timed.append(fn)
        a = workers.strobe_timed_action(fn, ticks)
        note = ("UNVERIFIED on this car: door-handle/surround may "
                "light nothing (profile s5.2)"
                if a.unverified else "")
        return True, "timed function", [Action(
            "bdc-timed", a.ecu, a.data, note,
            unverified=a.unverified,
            confirm_target=f"strobe:timed-{fn:02x}")]

    def brake(self, ticks, gate, now):
        """Brake timed pair 0x0C + extension 0x0D, same ticks,
        extension immediately after (profile s5.2).  ticks=1 ends
        both (hand-back, ungated)."""
        if not isinstance(ticks, int) or isinstance(ticks, bool) \
                or not 1 <= ticks <= workers.TIMED_TICK_MAX:
            return False, (f"brake ticks must be "
                           f"1..{workers.TIMED_TICK_MAX}"), []
        if ticks == 1:
            for fn in (0x0C, 0x0D):
                if fn in self.timed:
                    self.timed.remove(fn)
                if fn not in self.awaiting_timed:
                    self.awaiting_timed.append(fn)
            return True, "hand-back: brake pair end (ungated)", [
                Action("bdc-timed", a.ecu, a.data,
                       "brake pair end (hand-back, ungated)",
                       handback=True)
                for a in workers.strobe_brake_actions(1)]
        # Gate before session (Phase 14 D-M4).
        ok, why, actions = self._step_gate(gate, now)
        if not ok:
            return False, why, actions
        if BDC not in self.sessions:
            return False, "extended session not open for BDC", []
        for fn in (0x0C, 0x0D):
            if fn not in self.timed:
                self.timed.append(fn)
        return True, "brake pair 0x0C+0x0D", [
            Action("bdc-timed", a.ecu, a.data,
                   confirm_target="strobe:brake")
            for a in workers.strobe_brake_actions(ticks)]

    def hold_output(self, output, value, gate, now):
        """Generic BDC held output 2F 45 01 03 <out> <100=full>.
        value=0 is OFF/hand-back: per-output release always emitted
        ungated (direct call included, FIX2 D-M4), including dipped/
        unmapped outputs, and never tracked as held. Virtual
        0x0D/0x0E and bulk 0xFE are refused in both directions
        (never held via this path, never emitted)."""
        if isinstance(output, bool) or not isinstance(output, int) \
                or not 0 <= output <= 0xFF:
            return False, f"held output {output!r} not a byte", []
        if output in VIRTUAL_HELD:
            return False, (f"refused: BDC held 0x{output:02X} is "
                           f"{VIRTUAL_HELD[output]} on this car; "
                           "drive FLM01 + mirror instead"), []
        if output == 0xFE:
            return False, "bulk hand-back FE refused on BDC_G11", []
        if not _finite(value) or not 0 <= value <= 100 \
                or int(value) != value:
            return False, f"value {value!r} not 0-100", []
        if int(value) == 0:
            return True, "hand-back: held output release (ungated)", \
                self._handback_one(output, track=True)
        if output in DIPPED_HELD:
            return False, (f"refused: BDC held 0x{output:02X} is "
                           f"{DIPPED_HELD[output]}; dipped beam is "
                           "never switched on (lamp_allowed)"), []
        if output not in ALLOWED_HELD_ON:
            return False, (f"refused: BDC held 0x{output:02X} is not "
                           "a mapped output on this car (mirror "
                           "0x10/0x11, rear 0x20/0x21 only; front "
                           "elements unmapped in FLM01)"), []
        # Gate before session (Phase 14 D-M4).
        ok, why, actions = self._step_gate(gate, now)
        if not ok:
            return False, why, actions
        if BDC not in self.sessions:
            return False, "extended session not open for BDC", []
        return True, "held output", [self._hold(output, int(value))]

    def _hold(self, output, value):
        if output not in self.held:
            self.held.append(output)
            # A fresh hold gets a fresh hand-back retry budget; tries
            # from an earlier show must not exhaust this one (QA p3).
            self._handback_tries.pop(output, None)
            self._off_fallback_sent.discard(output)
        a = workers.strobe_held_action(output, value)
        note = ("intermediate value: per-output linearity "
                "UNVERIFIED on this car (profile s5.3)"
                if a.unverified else "")
        return Action("bdc-held", a.ecu, a.data, note,
                      unverified=a.unverified,
                      confirm_target=f"strobe:held-{output:02x}")

    def _handback_one(self, output, track=False):
        if output in self.held:
            self.held.remove(output)
        if track and output in self.pending_handback:
            # D20-04: re-emitting the hand-back (manual OFF /
            # STOP) supersedes the failed-pending entry; the
            # output is now awaiting confirmation of THIS
            # emission, not both pending and awaiting (which
            # let retry_handback append a duplicate awaiting
            # entry and made clean stop unreachable by acking
            # what was emitted).
            self.pending_handback.remove(output)
        if track and output not in self.awaiting_handback:
            # Manual/direct off is a hand-back like STOP's:
            # unconfirmed until the worker reports it, even if
            # this adapter never tracked the output as held
            # (restart/direct OFF, Phase 11 M4).
            self.awaiting_handback.append(output)
        # Trailing-00 per-output form first (profile s5.4); bulk
        # 2F 45 01 00 FE is refused (7F 2F 13) and never emitted.
        a = workers.strobe_handback_action(output)
        return [Action("bdc-handback", a.ecu, a.data,
                       handback=True)]

    def keepalive_plan(self):
        """3E 80 per open module (profile s5.1, ~1.5 s cadence is
        the runner's clock; routine timeout itself unverified)."""
        return [Action("session-keepalive", ecu, b"\x3e\x80")
                for ecu in sorted(self.sessions)]

    def session_loss(self, ecu, nrc, gate, now):
        """Session-loss NRC 0x7E/0x7F -> re-open 10 03, retry
        ONCE per ECU per run (profile s5.1).  A second loss, a
        different NRC, or a lost gate hands back via stop()."""
        if ecu not in (BDC, FLM_LEFT, FLM_RIGHT) \
                or nrc not in (0x7E, 0x7F) \
                or ecu in self._session_retries:
            return False, "no session retry available", \
                self.stop(now, reason="session loss, no retry")
        ok, why, actions = self._step_gate(gate, now)
        if not ok:
            return False, why, actions
        self._session_retries.add(ecu)
        self.sessions.add(ecu)
        a = workers.session_action(ecu, True)
        return True, "session re-opened once", [
            Action("session-extended", a.ecu, a.data,
                   "session-loss retry once")]

    def record_refusal(self, ecu, nrc, t):
        """Routine/output refused (e.g. 7F 31 22 conditions): report
        honestly, never show ON. The side/output leaves active set.
        FLM refusal is sticky in composed state (Phase 17
        D17-04): that side's tracked levels/last-frame are
        cleared like _flm_stop, so the next compose cannot
        silently re-emit the refused element at its old level;
        re-lighting it needs an explicit new request.  STOP
        remains the superset hand-back whatever was tracked."""
        if isinstance(ecu, int) and not isinstance(ecu, bool) \
                and ecu in (FLM_LEFT, FLM_RIGHT):
            self.flm_active.discard(ecu)
            self._flm_levels[ecu] = [0] * 12
            self._flm_last_frame[ecu] = None
        self._note(f"{_short_repr(ecu)} refused NRC {_short_repr(nrc)} at {t}: "
                   "not shown as on")

    # -- stop / timeout / step-aside ------------------------------------
    def stop(self, now, reason="STOP"):
        """Always hands back EVERYTHING, never gated, regardless of
        tracked state (Phase 11 M4): after a worker restart or
        tracking loss, STOP still ends every allowlisted timed
        function (ticks=1), hands back every held output this
        design can hold, stops both FLM routines, and defaults
        all three sessions -- a superset of canonical
        workers.strobe_stop_all().  Repeated STOP re-emits the
        same hand-back (idempotent in effect).  Order (profile
        s5.4): timed ends -> per-output hand-back -> FLM stop ->
        10 01 sessions.  10 01 alone does not release outputs."""
        actions = []
        for fn in sorted(TIMED_ALLOWLIST):
            a = workers.strobe_timed_action(fn, 1)
            actions.append(Action("bdc-timed-end", a.ecu, a.data,
                                  handback=True))
            if fn not in self.awaiting_timed:
                self.awaiting_timed.append(fn)
        self.timed = []
        for output in (0x21, 0x20, 0x11, 0x10):
            actions += self._handback_one(output, track=True)
        # Any other tracked/awaiting output (direct OFF) is
        # already awaiting; its hand-back was emitted then.
        for ecu in (FLM_LEFT, FLM_RIGHT):
            a = workers.flm_stop_action(ecu)
            actions.append(Action("flm01-stop", a.ecu, a.data,
                                  handback=True, unverified=True))
            if ecu not in self.awaiting_flm:
                self.awaiting_flm.append(ecu)
        self.flm_active = set()
        self._flm_levels = {FLM_LEFT: [0] * 12, FLM_RIGHT: [0] * 12}
        self._flm_last_frame = {FLM_LEFT: None, FLM_RIGHT: None}
        for ecu in (BDC, FLM_LEFT, FLM_RIGHT):
            a = workers.session_action(ecu, False)
            actions.append(Action("session-default", a.ecu, a.data,
                                  handback=True))
            # Phase 19 D19-11: session defaults are tracked
            # like every other STOP set -- acking only the
            # timed/held/FLM sets previously reached
            # stopped/zero_held with session restore never
            # reported.  session_default_result() confirms.
            if ecu not in self.awaiting_session:
                self.awaiting_session.append(ecu)
        self.sessions = set()
        self.state = "handing-back"
        self.last_stop_actions = list(actions)
        self._note(f"{reason}: stop-all hand-back "
                   f"{len(actions)} action(s), held now {self.held}")
        return actions

    def timed_end_result(self, fn, ok, now):
        """Worker reports a timed-function end.  Failure keeps it
        awaiting (STOP re-emits); never claim clean meanwhile."""
        if isinstance(fn, int) and not isinstance(fn, bool) \
                and ok is True and fn in self.awaiting_timed:
            self.awaiting_timed.remove(fn)
        elif ok is not True:
            self._note(f"timed end 0x{fn:02X} unconfirmed; "
                       "STOP re-emits" if isinstance(fn, int)
                       else "timed end unconfirmed")
        self._maybe_stopped()
        return self.state

    def flm_stop_result(self, ecu, ok, now):
        if isinstance(ecu, int) and not isinstance(ecu, bool) \
                and ok is True and ecu in self.awaiting_flm:
            self.awaiting_flm.remove(ecu)
        elif ok is not True:
            self._note("FLM stop unconfirmed; STOP re-emits")
        self._maybe_stopped()
        return self.state

    def session_default_result(self, ecu, ok, now):
        """Worker reports a 10 01 session-default.  Failure
        keeps it awaiting (STOP re-emits); never claim clean
        meanwhile (Phase 19 D19-11)."""
        if isinstance(ecu, int) and not isinstance(ecu, bool) \
                and ok is True and ecu in self.awaiting_session:
            self.awaiting_session.remove(ecu)
        elif ok is not True:
            self._note("session default unconfirmed; "
                       "STOP re-emits")
        self._maybe_stopped()
        return self.state

    def _maybe_stopped(self):
        if not self.pending_handback and not self.awaiting_handback \
                and not self.awaiting_timed and not self.awaiting_flm \
                and not self.awaiting_session \
                and self.state == "handing-back":
            self.state = "stopped"

    def handback_result(self, output, ok, now):
        """Worker reports each hand-back. Failure keeps the output
        pending (bounded retry, then switch-off fallback + log; car
        reclaims at ~15 s IO timeout). Never claim clean while any
        output is pending."""
        if isinstance(output, bool) or not isinstance(output, int) \
                or not 0 <= output <= 0xFF \
                or output in VIRTUAL_HELD or output == 0xFE:
            # Virtual/bulk outputs are never emitted in either
            # direction (Phase 14 D-L3): a worker report naming
            # one records nothing pending, so retry_handback can
            # never crash the STOP path on it.
            self._note(f"hand-back result for bad output {output!r} "
                       "ignored")
            return self.state
        if ok is True:
            # D20-04: clear every awaiting/pending entry for
            # this output, so even a forged duplicate cannot
            # survive the ack of the emitted hand-back.
            while output in self.awaiting_handback:
                self.awaiting_handback.remove(output)
            self._handback_tries.pop(output, None)
            self._off_fallback_sent.discard(output)
            while output in self.pending_handback:
                self.pending_handback.remove(output)
        else:
            while output in self.awaiting_handback:
                self.awaiting_handback.remove(output)
            if output not in self.pending_handback:
                self.pending_handback.append(output)
            self._note(f"hand-back failed for output 0x{output:02X}; "
                       "retry bounded, then off + log")
        self._maybe_stopped()
        return self.state

    def retry_handback(self, now):
        """Bounded per-output retry. After handback_retries failures
        the fallback is switch-off + log (car reclaims at IO timeout);
        the output stays pending and start stays refused."""
        actions = []
        for output in list(self.pending_handback):
            if isinstance(output, bool) \
                    or not isinstance(output, int) \
                    or not 0 <= output <= 0xFF \
                    or output in VIRTUAL_HELD or output == 0xFE:
                # Skip-and-log (Phase 14 D-L3): a forged pending
                # virtual/bulk output must not crash STOP retry.
                self.pending_handback.remove(output)
                self._note(f"pending hand-back output {output!r} "
                           "refused (virtual/bulk never emitted); "
                           "dropped from pending")
                continue
            tries = self._handback_tries.get(output, 0) + 1
            self._handback_tries[output] = tries
            if tries <= self.handback_retries:
                self.pending_handback.remove(output)
                # D20-04: membership check like every other
                # tracking path; a duplicate awaiting entry
                # survived acking every emitted set once and
                # blocked clean stop/restart.
                if output not in self.awaiting_handback:
                    self.awaiting_handback.append(output)
                actions += self._handback_one(output)
            elif output not in self._off_fallback_sent:
                self._off_fallback_sent.add(output)
                a = workers.strobe_held_action(output, 0)
                actions.append(Action(
                    "bdc-held-off", a.ecu, a.data,
                    "hand-back exhausted: off fallback, IO timeout "
                    "reclaims; not claimed clean",
                    handback=True))
                self._note(f"output 0x{output:02X}: hand-back "
                           "exhausted, off fallback")
        return actions

    def tick(self, now):
        """Timeout auto hand-back: no step within step_timeout_s, or
        max run exceeded. Returns hand-back actions or []."""
        if self.state != "running":
            return []
        try:
            step_age = now - self._last_step
            run_age = now - self._started
        except (OverflowError, TypeError):
            return self.stop(now, "clock invalid: auto hand-back")
        if not self._clock_in_domain(now) \
                or not _finite(step_age) \
                or not _finite(run_age) or step_age < 0 \
                or run_age < 0:
            return self.stop(now, "clock invalid: auto hand-back")
        if step_age > self.step_timeout_s:
            return self.stop(now, "step timeout: auto hand-back")
        if run_age > self.max_run_s:
            return self.stop(now, "max run: auto hand-back")
        return []

    def step_aside(self, now):
        """Background/reverse/other screen = STOP. Never auto-resume."""
        return self.stop(now, "step-aside")

    def resume(self, gate, now):
        return False, "no auto-resume; explicit start with fresh gate"

    @property
    def zero_held(self):
        return not self.held and not self.pending_handback \
            and not self.awaiting_handback \
            and not self.awaiting_timed and not self.awaiting_flm \
            and not self.awaiting_session \
            and not self.flm_active and not self.timed


def channel_imbalance_detail(right, left, name, now, stale_s=3.0):
    """channel_imbalance with explicit lower/higher banks."""
    delta, lower = channel_imbalance(right, left, name, now, stale_s)
    higher = None
    if lower is not None:
        higher = DME_LEFT if lower == DME_RIGHT else DME_RIGHT
    return {"delta": delta, "lower_bank": lower,
            "higher_bank": higher, "channel": name}
