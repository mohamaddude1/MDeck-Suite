"""Phase 9 native-worker logic, Python mirror of native/src/mdeck_workers.c.

CANONICAL write-sequence source (Phase 10, audit D-H1): this module
plus native/src/mdeck_workers.c define the byte sequences, gates and
hand-backs for every write feature.  writeops.py / f90logic.py are
adapters that add richer host interlocks (snapshot/confirm naming,
hand-back tracking) and MUST delegate byte construction here; parity
tests bind writeops <-> workers <-> native vectors.  Do not add a
second byte table elsewhere.

Write-capable logic for connectors 260-269 (+272 tune slot) where a
sendable sequence exists, built on PC against simulated ECUs.
Not every feature is full: launch-arm (263) and accent-tools (266)
emit placeholder HU-local plans only (no file worker, nothing
sendable), tune (272) is placeholder-only until captured vendor +
twin evidence exists (MHD never sendable; twin send UNVERIFIED),
and native C has no History/CBS sequence ports (standalone native
plans fail closed).  Per-feature tiers live in writeops.FEATURES;
"built+mock-tested" never means placeholder-only features can act. Nothing here opens a socket or touches
a car: functions return *action plans* (ecu, UDS bytes, kind) that a QNX
worker would send under the diagnostic lease, and state machines that
consume replies. Hand-back/restore plans are always available and never
gated. Confirm prompts + Park/speed-0 witnesses are interlocks on every
actuation, exactly as designed; no other restrictions are added.

Honest tiers: everything here is built+mock-tested at most;
placeholder-only plans are labelled as such per feature (above). Car-proven items are
only those already proven upstream/on the maintainer's car and are labelled in
docs/phase9-native-workers.md. DID scalings: 4205/586F use the upstream
unsigned forms with their sentinel/range rejection (Phase 12 D-M2);
signedness at low oil pressure remains UNVERIFIED on this F90, so raw
values outside the upstream plausible range are never labelled verified.
All other channels pass raw through flagged unverified. DA2E Park encoding
is unresolved: uncalibrated decode fails closed (unknown).

Phase 12 fix3: a plan is one *step*, not permission to blindly execute a
whole destructive sequence.  Service-history and CBS changes are driven
by the evidence-bound state machines below (copy/marker/target/file
verification for history; F150-bound version + poll-module sequence for
CBS); the old standalone history erase/add plan is refused.  Flap plans
emit the primary DME first and the second bank only through the
conditional second-bank step after the primary answers.  Hand-back
actions carry ``handback=True`` and are never gated.

Confirm contract (Phase 13 D-M2): canonical plans accept the strict
low-level ``confirm=1`` (confirm_ok) -- it does NOT name a target.
Naming the actuation ("flap:open", "tune:2", ...) is the adapter/UI
layer's job (confirm_named) and must happen before a canonical plan
is requested; a QNX worker must never expose the bare canonical
confirm directly to a UI.  Actions carry ``confirm_target`` where
the target is known so runners can check the naming happened.
"""
from dataclasses import dataclass, field

# status codes (shared with C)
OK, GATE, CONFIRM, INVALID, PROBE, OWNER, UNRESOLVED = range(7)
# action kinds.  PLACEHOLDER is type-separated from DIAG (D-H4/D-M7):
# abstract plans (tune vendor bytes, HU-local settings) that a
# transport must refuse to send, never wire bytes.
DIAG, FILE_OP, RESTART, EFFECT, PLACEHOLDER = 1, 2, 3, 4, 5
UNKNOWN = -2147483648

ECU_DME_R, ECU_DME_L, ECU_EGS, ECU_LMV, ECU_DSC = 0x12, 0x13, 0x18, 0x19, 0x29
ECU_BDC, ECU_KOMBI, ECU_FLM_L, ECU_FLM_R = 0x40, 0x60, 0x43, 0x44
ECU_HU = 0x63   # head unit: service-history SH_ECU (CalgonDD sh_request.h)

# 36-ECU registry (addr, quick, group) mirroring registry.py; KAFAS 0x5D.
# groups: 0 powertrain 1 chassis 2 body 3 infotainment 4 driver_assist 5 comfort
REGISTRY = (
    (0x12,1,0), (0x13,1,0), (0x18,1,0), (0x19,1,0), (0x0F,1,0), (0x5E,0,0),
    (0x29,1,1), (0x30,1,1), (0x76,1,1), (0x10,1,2), (0x40,1,2), (0x01,1,2),
    (0x60,1,3), (0x63,1,3), (0x61,1,3), (0x67,0,3), (0x37,0,3), (0x3F,0,3),
    (0x5D,1,4), (0x22,1,4), (0x21,1,4), (0x06,0,4), (0x20,0,4), (0x28,0,4),
    (0x08,0,4), (0x2A,0,4), (0x2C,0,4), (0x43,0,2), (0x44,0,2), (0x78,0,5),
    (0x6D,0,5), (0x6E,0,5), (0x53,0,5), (0x59,0,5), (0x56,0,5), (0x0D,0,5),
)
assert len(REGISTRY) == 36 and len({a for a, _, _ in REGISTRY}) == 36


def _tdiv(a, b):
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


@dataclass
class Action:
    ecu: int
    data: bytes
    kind: int = DIAG
    # Phase 12 D-M8: runners must be able to tell an ungated
    # hand-back from an actuation, and an UNVERIFIED step from a
    # proven one, without re-deriving it from bytes.  ``condition``
    # names the evidence that must exist before this step may be
    # sent (e.g. flap second bank after the primary answers);
    # ``confirm_target`` names what the user's confirm must name.
    handback: bool = False
    unverified: bool = False
    condition: str = ""
    confirm_target: str = ""

    @property
    def payload(self):
        """Runner alias for ``data`` (Phase 12 re-audit R3): the
        canonical action shape and the writeops/f90logic adapter
        shape are one contract -- ecu + payload + sendable +
        handback -- so run_sequence/collector accept either
        without a translator silently dropping flags."""
        return self.data

    @payload.setter
    def payload(self, value):
        self.data = value

    @property
    def sendable(self):
        """Only real DIAG actions to a real ECU may reach a transport.
        PLACEHOLDER/FILE_OP/RESTART/EFFECT are plans for other
        workers, never diagnostic wire bytes (D-H4/D-M7).  A
        conditional action is likewise unsendable until its named
        evidence exists and release_condition() clears it -- a
        runner executing a whole plan blindly therefore cannot
        force the flap second bank or a later hand-back identifier
        before the primary reply (Phase 12 D-M3)."""
        # Phase 19: ecu is one address byte, data is wire bytes
        # (ecu=-1/256 or data="3101" previously read sendable).
        return self.kind == DIAG and isinstance(self.ecu, int) \
            and not isinstance(self.ecu, bool) \
            and 1 <= self.ecu <= 0xFF \
            and isinstance(self.data, (bytes, bytearray)) \
            and bool(self.data) and not self.condition

    def canon(self):
        flags = ("h" if self.handback else "") \
            + ("u" if self.unverified else "") \
            + ("c" if self.condition else "")
        return f"{self.ecu:02x}:{self.data.hex()}:{self.kind}{flags}"


def release_condition(action, evidence):
    """Clear a conditional action only with source-bound evidence
    (Phase 12 re-audit R7): a dict naming the exact condition,
    its source (ECU int or worker name) and non-empty proof
    bytes (the parsed reply / file-ack payload).  A bare
    condition string -- which any caller can type -- releases
    nothing.

    Phase 19 D19-08: the source is bound to the expected
    ECU/worker per condition and the proof must parse as the
    evidence it claims to be.  Previously any non-empty proof
    from any source (e.g. source=999, proof=b"x") released a
    conditional 0x13 flap action.  Unknown conditions release
    nothing: there is no expected source to bind to.
    Phase 20 D20-06: the ACTION is bound too, mirroring the
    canonical plans that attach each condition -- a forged
    2E FFFF write labelled flap-handback-step-1, or an
    arbitrary ECU/payload labelled tune-write-acked released
    by proof 0xFF, previously cleared.
    - flap-primary-answered: DIAG 0x13 second bank, data
      2F <known flap identifier> <release 00 | force 03...>,
      source is the 0x12 primary, proof is a final flap reply
      (positive echo of the action identifier or final NRC).
    - flap-handback-step-N: DIAG handback=True to a DME, data
      exactly 2F <known flap identifier> 00, source is the
      0x12 primary whose reply drives the chain, proof is a
      final flap reply (a positive echo must name a known
      flap identifier -- it answers the PREVIOUS chain step,
      so it is not compared to this action's identifier).
    - accent-file-acked: the canonical RESTART plan (ecu 0,
      data 03), source is the "accent-file" worker.
    - tune-write-acked: the canonical PLACEHOLDER read-back
      plan (ecu 0, data 0000, handback False), source
      is a DME (0x12/0x13), proof is a UDS positive
      (0x40..0x7E) or final negative reply."""
    if not isinstance(action, Action) \
            or type(action.condition) is not str \
            or not action.condition \
            or type(action.ecu) is not int \
            or type(action.kind) is not int \
            or type(action.handback) is not bool \
            or type(action.unverified) is not bool \
            or type(action.confirm_target) is not str \
            or not isinstance(action.data, (bytes, bytearray)) \
            or not action.data \
            or not isinstance(evidence, dict) \
            or type(evidence.get("condition")) is not str \
            or evidence.get("condition") != action.condition \
            or not isinstance(evidence.get("proof"),
                              (bytes, bytearray)) \
            or not evidence["proof"]:
        return None
    source = evidence.get("source")
    proof = bytes(evidence["proof"])
    data = bytes(action.data)
    cond = action.condition
    flap_ids = ((0x60, 0xFD), (0x61, 0x1E), (0x60, 0xC1))
    if cond == FLAP_SECOND_CONDITION:
        if action.kind != DIAG or action.ecu != ECU_DME_L \
                or type(source) is not int \
                or source != ECU_DME_R \
                or len(data) < 4 or len(data) > 7 \
                or data[0] != 0x2F \
                or (data[1], data[2]) not in flap_ids \
                or data[3] not in (0x00, 0x03) \
                or flap_reply_class(
                    proof, (data[1], data[2])) == 4:
            return None
    elif cond.startswith("flap-handback-step-"):
        step = cond[len("flap-handback-step-"):]
        # RCD19-04: ASCII digits + length bound BEFORE
        # int().  step.isdigit() accepted superscript
        # digits int() rejects, and a 5000-digit step
        # raised int-max-str-digits ValueError instead of
        # releasing nothing like every other malformed
        # evidence shape.  Real steps are small (the
        # hand-back chain is a handful of identifiers);
        # six digits is generous headroom.
        if not step or len(step) > 6 \
                or not all("0" <= c <= "9" for c in step) \
                or int(step) < 1 \
                or action.kind != DIAG \
                or action.handback is not True \
                or action.ecu not in (ECU_DME_R, ECU_DME_L) \
                or len(data) != 4 or data[0] != 0x2F \
                or (data[1], data[2]) not in flap_ids \
                or data[3] != 0x00 \
                or type(source) is not int \
                or source != ECU_DME_R \
                or not _flap_final_reply(proof) \
                or (proof[0] == 0x6F and (len(proof) < 3
                    or (proof[1], proof[2]) not in flap_ids)):
            return None
    elif cond == "accent-file-acked":
        if source != "accent-file" or action.kind != RESTART \
                or action.ecu != 0 or data != b"\x03":
            return None
    elif cond == "tune-write-acked":
        if type(source) is not int \
                or source not in (ECU_DME_R, ECU_DME_L) \
                or action.kind != PLACEHOLDER \
                or action.ecu != 0 or data != b"\x00\x00" \
                or action.handback is not False \
                or not (0x40 <= proof[0] <= 0x7E
                        or proof[0] == 0x7F) \
                or (proof[0] == 0x7F
                    and (len(proof) != 3 or proof[1] >= 0x40
                         or proof[2] in (0x00, 0x78))):
            return None
    else:
        return None
    return Action(action.ecu, action.data, action.kind,
                  handback=action.handback,
                  unverified=action.unverified, condition="",
                  confirm_target=action.confirm_target)

def confirm_ok(confirm):
    """Strict confirm (D-L2): True or int 1 only.  Truthy strings,
    2, and other objects never confirm a write.  This is the
    canonical low-level check and it is caller-named-target-free
    (Phase 13 D-M2): adapters/UI MUST additionally require the
    confirm to *name* the target (Phase 12 D-M8, confirm_named)
    before calling a canonical plan."""
    return confirm is True or (type(confirm) is int and confirm == 1)


def confirm_named(confirm, target):
    """A confirm that names its actuation: exactly ``target`` (a
    string like "flap:open" / "xdrive:0" / "tune:2"), never a bare
    boolean.  A UI bug confirming the wrong mode/colour/slot fails
    here instead of passing every check (Phase 12 D-M8)."""
    # Phase 20: exact str only -- a str subclass overriding
    # __eq__ returned True for every target, and a foreign
    # object with __eq__==True passed adapter ``!=`` checks.
    return type(target) is str and bool(target) \
        and type(confirm) is str and confirm == target


def _flag_ok(v):
    return v is True or (type(v) is int and v == 1)


def _is_int(v):
    return type(v) is int


def gate_ok(park, speed_mkph, age_ms, max_age_ms=2000):
    """park: 1 positive Park, 0 not Park, -1 unknown. speed milli-km/h,
    -1 unknown. Fresh Park + speed 0 only; everything else fails
    closed. Type-strict (Phase 11 M6): bool/float witnesses that
    merely == 1/0 never open a gate."""
    return _is_int(park) and park == 1 and _is_int(speed_mkph) \
        and speed_mkph == 0 and _is_int(age_ms) \
        and _is_int(max_age_ms) and 0 <= age_ms <= max_age_ms


def da2e_park(b3, b4, calibrated, park_b3, park_b4, witness, need_witness):
    """DA2E Park decode. Encoding unresolved on this F90: without an
    explicit calibration captured on the car this returns -1 (unknown,
    fail closed) for every input. Calibrated: exact byte match, plus
    DME selector witness 0x04 when the calibration requires it.
    Returns 1 Park / 0 not Park / -1 unknown."""
    if not all(_is_int(v) for v in (b3, b4, calibrated, park_b3,
                                    park_b4, witness, need_witness)) \
            or calibrated not in (0, 1) or need_witness not in (0, 1) \
            or not (0 <= b3 <= 0xFF and 0 <= b4 <= 0xFF
                    and 0 <= park_b3 <= 0xFF and 0 <= park_b4 <= 0xFF) \
            or not -1 <= witness <= 0xFF:
        return -1   # malformed witness/calibration: unknown
    if not calibrated:
        return -1
    if b3 != park_b3 or b4 != park_b4:
        return 0
    # D-M1(b): a 00 00 Park calibration is the empty-answer ambiguity
    # OwlDrive warns about; it is only usable WITH the selector
    # witness, never on exact match alone.
    if (park_b3 == 0 and park_b4 == 0 or need_witness) \
            and witness != 0x04:
        return -1
    return 1


def witness_read_plan():
    """Read-only Park-witness acquisition (D-M1): EGS selector
    position 22 DA2E + DME selector witness 22 5542.  Collector-path
    reads, not the scan engine (whose allowlist stays ident-only).
    Speed/ignition/engine witnesses have no cited DID here and stay
    caller-asserted until captured on the car -- not invented."""
    return OK, [Action(ECU_EGS, b"\x22\xda\x2e"),
                Action(ECU_DME_R, b"\x22\x55\x42")]


def da2e_calibration(samples):
    """Build a DA2E calibration from captured samples
    {position: (b3, b4, selector)} for P/R/N/D on THIS car.
    Returns (calibrated, park_b3, park_b4, need_witness) or None if
    Park is not distinguishable: P must differ from every other
    position, or be 00 00 with selector 0x04 in P only (witness
    required).  Identical bytes in P/N/D (iDriveDeck variant) can
    never calibrate -- fail closed.  Selector -1 means the 5542
    witness was not captured for that cell (Phase 14): it is never
    fabricated as 0.  Distinct Park bytes calibrate without relying
    on an unknown selector; the 00 00 witness route refuses when a
    colliding position's selector is unknown (it could be 0x04)."""
    try:
        p = samples["P"]
        others = [samples[k] for k in ("R", "N", "D")]
    except (KeyError, TypeError):
        return None
    for s in [p] + others:
        if not (isinstance(s, (tuple, list)) and len(s) == 3
                and all(type(x) is int and 0 <= x <= 0xFF
                        for x in s[:2])
                and type(s[2]) is int and -1 <= s[2] <= 0xFF):
            return None
    if all((o[0], o[1]) != (p[0], p[1]) for o in others):
        return (1, p[0], p[1], 1 if (p[0], p[1]) == (0, 0) else 0)
    if (p[0], p[1]) == (0, 0) and p[2] == 0x04 \
            and all((o[0], o[1]) != (0, 0)
                    or o[2] not in (0x04, -1)
                    for o in others):
        return (1, 0, 0, 1)
    return None


# ---- 260 Gauges -------------------------------------------------------
def decode_4205_milli_kpa(raw):
    """Boost abs: raw/128 kPa -> milli-kPa (trunc), with upstream
    gauge_core.c plausibility 20..450 kPa.  Raw 0 / 0xFFFF and any
    out-of-range raw are UNKNOWN, never a verified number
    (Phase 12 D-M2)."""
    if not _is_int(raw) or not 2560 <= raw <= 57600:
        return UNKNOWN   # 20*128 .. 450*128
    return _tdiv(raw * 1000, 128)


def decode_586f_milli_bar(raw):
    """Oil pressure: upstream unsigned raw/1000 bar -> milli-bar
    equals raw, plausible 0..20 bar, 0xFFFF invalid (gauge_core.c).
    The s16-hPa form some docs called "identical" differs exactly
    at sentinel/high raw and is NOT used; low-pressure signedness
    on this F90 is still UNVERIFIED (capture vs ProTool), so
    anything above 20 bar fails closed instead of wrapping
    negative (Phase 12 D-M2)."""
    if not _is_int(raw) or not 0 <= raw <= 20000:
        return UNKNOWN
    return raw


# Host plausibility bound for gauge boost (Phase 14, not a car
# fact): 4205 absolute decodes only 20..450 kPa and ambient is
# positive, so gauge cannot exceed 450 kPa; -100 kPa is a vacuum
# floor below any ambient this car can sit in.  A bank outside the
# bound is corrupt/unknown, never a headline or a delta.
TWIN_GAUGE_MIN_MKPA = -100000
TWIN_GAUGE_MAX_MKPA = 450000
# A stale window beyond 60 s makes "fresh" meaningless for a gauge.
TWIN_STALE_MAX_MS = 60000


def twin_boost(right_mkpa, left_mkpa, right_age_ms, left_age_ms,
               alert_enabled=0, alert_delta_mkpa=0, stale_ms=3000):
    """Per-bank gauge boost (abs-ambient, milli-kPa). Headline = lower
    bank, never averaged/merged. Alert off by default; threshold is an
    UNVERIFIED placeholder until baseline logs exist.
    Returns (status, headline, delta, weaker_ecu, alert) status:
    0 both fresh, 1 one silent/stale/implausible (fault, no
    headline, weaker_ecu names that bank), 2 both bad/config bad."""
    if not all(_is_int(v) for v in (right_mkpa, left_mkpa,
                                    right_age_ms, left_age_ms,
                                    alert_enabled, alert_delta_mkpa,
                                    stale_ms)) \
            or alert_enabled not in (0, 1) \
            or not 0 <= stale_ms <= TWIN_STALE_MAX_MS \
            or alert_delta_mkpa < 0:
        return (2, UNKNOWN, UNKNOWN, -1, 0)
    rf = TWIN_GAUGE_MIN_MKPA <= right_mkpa <= TWIN_GAUGE_MAX_MKPA \
        and 0 <= right_age_ms <= stale_ms
    lf = TWIN_GAUGE_MIN_MKPA <= left_mkpa <= TWIN_GAUGE_MAX_MKPA \
        and 0 <= left_age_ms <= stale_ms
    if not rf and not lf:
        return (2, UNKNOWN, UNKNOWN, -1, 0)
    if not rf or not lf:
        # weaker_ecu names the SILENT/stale bank (Phase 11 M1):
        # right fresh + left silent -> 0x13, never the answering bank.
        return (1, UNKNOWN, UNKNOWN, ECU_DME_L if rf else ECU_DME_R, 0)
    headline = min(right_mkpa, left_mkpa)
    delta = abs(right_mkpa - left_mkpa)
    # Equal banks have no weaker bank (Phase 17 D17-05): -1, as
    # f90logic weaker_bank=None; never blame 0x12 at delta 0.
    # (Status 1 above still names the silent/stale bank.)
    weaker = -1 if delta == 0 else \
        ECU_DME_R if right_mkpa < left_mkpa else ECU_DME_L
    alert = 1 if (alert_enabled and alert_delta_mkpa > 0
                  and delta >= alert_delta_mkpa) else 0
    return (0, headline, delta, weaker, alert)


# ---- 261 Shift --------------------------------------------------------
def shift_lamp(rpm, target, prev_on):
    """ShiftDeck/MShift hysteresis. Target 6000-8000 (S63 range).
    Returns (state, lights13): state 0 off 1 approach 2 shift 3 invalid;
    lights 0..13 approach bar (2000 rpm window, upstream shape)."""
    if not _is_int(rpm) or not _is_int(target) \
            or not (prev_on is True or prev_on is False
                    or (_is_int(prev_on) and prev_on in (0, 1))) \
            or not 6000 <= target <= 8000 or rpm < -1:
        return (3, 0)
    if rpm < 0:
        return (0, 0)
    on = rpm >= target or (prev_on and rpm >= target - 150)
    if on:
        return (2, 13)
    approach = rpm - (target - 2000)
    if approach <= 0:
        return (0, 0)
    return (1, min(12, approach * 12 // 2000))


# ---- 262 Warm-up ------------------------------------------------------
@dataclass
class Warmup:
    coolant_target_mc: int = 80000    # milli-degC, configurable
    oil_target_mc: int = 80000
    need: int = 3                     # consecutive samples both at target
    count: int = 0
    ready: int = 0

    def update(self, coolant_mc, oil_mc):
        """Unknown (UNKNOWN) never counts as warm. Returns
        (ready, count, limiting) limiting 0 none 1 coolant 2 oil 3 both/unknown."""
        if not _is_int(self.need) or self.need < 1 \
                or not _is_int(self.coolant_target_mc) \
                or not _is_int(self.oil_target_mc) \
                or not _is_int(coolant_mc) or not _is_int(oil_mc):
            # need<1 (Phase 11 M6) can never be ready while cold.
            self.count, self.ready = 0, 0
            return (0, 0, 3)
        cok = coolant_mc != UNKNOWN and coolant_mc >= self.coolant_target_mc
        ook = oil_mc != UNKNOWN and oil_mc >= self.oil_target_mc
        if cok and ook:
            self.count = min(self.count + 1, self.need)
        else:
            self.count = 0
        self.ready = 1 if self.count >= self.need else 0
        limiting = 0 if (cok and ook) else (3 if not cok and not ook
                                            else 1 if not cok else 2)
        return (self.ready, self.count, limiting)


# ---- 263 Launch -------------------------------------------------------
# Upstream MLaunch (launch_timer.c/.h) exactly: split is 48,280 mkph
# (30 mph) for every mode except 0-100 km/h (50,000); rolling modes
# carry the same split value but never record it (start != 0).
# Modes 6/7 splits 30,000/100,000 were MDeck inventions (D-M7).
LAUNCH_MODES = (
    (0, 96561, 48280),        # 0-60 mph
    (96561, 209215, 48280),   # 60-130 mph (split not recorded)
    (0, 100000, 50000),       # 0-100 km/h
    (100000, 200000, 48280),  # 100-200 km/h (split not recorded)
    (0, 160934, 48280),       # 0-100 mph
    (160934, 321869, 48280),  # 100-200 mph (split not recorded)
    (0, 60000, 48280),        # 0-60 km/h, split 30 mph upstream
    (0, 200000, 48280),       # 0-200 km/h, split 30 mph upstream
)
LAUNCH_TIMEOUT_MS = 60000
LAUNCH_LIFT_KPH = 4
# Input domain (Phase 12 re-audit R4): monotonic ms and speed are
# bounded in BOTH mirrors so the crossing interpolation
# (target-lo)*(t1-t0) cannot overflow int64 in C or diverge from
# Python.  10^12 ms is ~31 years of monotonic clock; 400 km/h is
# above every mode finish.  Out-of-domain samples are ignored
# (event 0, state untouched), never wrapped.
LAUNCH_MAX_MS = 10 ** 12
LAUNCH_MAX_MKPH = 400000
LAUNCH_MIN_MKPH = -1000


@dataclass
class Launch:
    """Upstream launch_timer semantics on integer-km/h samples.

    Input is milli-km/h for API compatibility, but decisions use
    kph = mkph // 1000 exactly as upstream's OBD PID 0x0D integer
    samples: start refinement extrapolates the first two integer
    steps back to 0 bounded by the last standstill, a one-step
    start+finish aborts as not measurable, drop to 0 or a 4 km/h
    lift aborts, best is per-mode, and set_mode mid-run is ignored
    (upstream mode tiles are inert while running).  Timestamps are
    monotonic ms; the native mirror uses int64 so a long monotonic
    clock cannot wrap at 24.8 days (D-M10)."""
    mode: int = 2
    state: int = 0            # 0 idle 1 armed 2 running 3 done 4 aborted
    last_ms: int = -1
    last_mkph: int = 0
    last_kph: int = -1
    last_zero_ms: int = 0
    start_ms: int = 0
    start_refined: int = 0
    first_ms: int = 0
    first_kph: int = 0
    change_ms: int = 0
    change_kph: int = 0
    peak_mkph: int = 0
    peak_kph: int = 0
    split_ms: int = 0
    result_ms: int = 0
    best_by_mode: tuple = (0,) * len(LAUNCH_MODES)

    def __post_init__(self):
        if not _is_int(self.mode) \
                or not 0 <= self.mode < len(LAUNCH_MODES):
            raise ValueError(
                f"launch mode {self.mode!r} not in "
                f"0..{len(LAUNCH_MODES) - 1}")
        if not isinstance(self.best_by_mode, (list, tuple)) \
                or len(self.best_by_mode) != len(LAUNCH_MODES) \
                or not all(_is_int(v) and v >= 0
                           for v in self.best_by_mode):
            raise ValueError("best_by_mode must be 8 non-negative ints")
        self.best_by_mode = tuple(self.best_by_mode)

    @property
    def best_ms(self):
        """Best for the *current* mode only (upstream per-mode
        records; a 0-60 best never contaminates 0-100)."""
        return self.best_by_mode[self.mode]

    def set_mode(self, mode):
        if not _is_int(mode) or not 0 <= mode < len(LAUNCH_MODES):
            return INVALID
        if self.state == 2:
            return UNRESOLVED   # mid-run: ignored, run retained
        self.mode, self.state = mode, 0
        self.split_ms = self.result_ms = 0
        self.peak_mkph = self.peak_kph = 0
        self.start_refined = 0
        self.last_ms = -1
        self.last_kph = -1
        return OK

    def _state_forged(self):
        """D20-05: state domain, not just input domain.  A
        forged start_ms/peak_kph (INT64_MIN in C) reached
        signed-overflow UB in the running step; both mirrors
        now validate every state field update() can consume
        and abort a forged run / ignore a forged idle state."""
        ms = (self.start_ms, self.first_ms, self.change_ms,
              self.last_zero_ms, self.split_ms, self.result_ms)
        kph = (self.first_kph, self.change_kph, self.peak_kph)
        return not (
            _is_int(self.state) and 0 <= self.state <= 4
            and _is_int(self.last_ms)
            and -1 <= self.last_ms <= LAUNCH_MAX_MS
            and _is_int(self.last_mkph)
            and LAUNCH_MIN_MKPH <= self.last_mkph
            <= LAUNCH_MAX_MKPH
            and _is_int(self.last_kph)
            and -1 <= self.last_kph <= 400
            and all(_is_int(v) and 0 <= v <= LAUNCH_MAX_MS
                    for v in ms)
            and all(_is_int(v) and 0 <= v <= 400 for v in kph)
            and _is_int(self.peak_mkph)
            and 0 <= self.peak_mkph <= LAUNCH_MAX_MKPH
            and _is_int(self.start_refined)
            and self.start_refined in (0, 1)
            and isinstance(self.best_by_mode, (list, tuple))
            and len(self.best_by_mode) == len(LAUNCH_MODES)
            and all(_is_int(v) and 0 <= v <= LAUNCH_MAX_MS
                    for v in self.best_by_mode))

    @staticmethod
    def _crossing(t0, kph0, t1, kph1, target_mkph):
        """Upstream crossing(): 0 when target not crossed between
        the two integer-kph samples, else interpolated ms."""
        if not all(_is_int(v) for v in
                   (t0, kph0, t1, kph1, target_mkph)) \
                or not 0 <= t0 <= LAUNCH_MAX_MS \
                or not 0 <= t1 <= LAUNCH_MAX_MS \
                or not 0 <= kph0 <= 400 \
                or not 0 <= kph1 <= 400:
            return 0    # D20-05 forged sample: no crossing
        lo, hi = kph0 * 1000, kph1 * 1000
        if not lo < target_mkph <= hi:
            return 0
        return t0 + _tdiv((target_mkph - lo) * (t1 - t0), hi - lo)

    def _abort(self):
        self.state = 4
        self.split_ms = self.result_ms = 0
        return 4

    def _launch(self, now_ms, kph):
        self.state = 2
        self.split_ms = self.result_ms = 0
        self.start_ms = now_ms
        self.start_refined = 0
        self.first_ms = self.change_ms = now_ms
        self.first_kph = self.change_kph = self.peak_kph = kph
        self.peak_mkph = kph * 1000
        return 2

    def _refine_start(self, now_ms, kph):
        span = now_ms - self.first_ms
        back = _tdiv(self.first_kph * span, kph - self.first_kph)
        estimate = 0 if back > self.first_ms else self.first_ms - back
        if estimate < self.last_zero_ms:
            estimate = self.last_zero_ms
        self.start_ms = estimate
        self.start_refined = 1

    def _running(self, now_ms, kph):
        start, finish, split = LAUNCH_MODES[self.mode]
        if kph == 0 or now_ms - self.start_ms > LAUNCH_TIMEOUT_MS \
                or kph <= self.peak_kph - LAUNCH_LIFT_KPH:
            return self._abort()
        if kph > self.peak_kph:
            self.peak_kph = kph
            self.peak_mkph = kph * 1000
        if kph == self.change_kph:
            return 0
        if start == 0 and not self.start_refined \
                and kph > self.first_kph:
            self._refine_start(now_ms, kph)
        split_at = self._crossing(self.change_ms, self.change_kph,
                                   now_ms, kph, split)
        finish_at = self._crossing(self.change_ms, self.change_kph,
                                    now_ms, kph, finish)
        self.change_ms, self.change_kph = now_ms, kph
        if start == 0 and split_at and not self.split_ms:
            self.split_ms = split_at - self.start_ms
        if not finish_at:
            return 0
        self.result_ms = finish_at - self.start_ms
        self.state = 3
        best = list(self.best_by_mode)
        if not best[self.mode] or self.result_ms < best[self.mode]:
            best[self.mode] = self.result_ms
            self.best_by_mode = tuple(best)
        return 3

    def update(self, now_ms, mkph):
        """Returns event 0 none 1 armed 2 started 3 finished 4 aborted.
        mkph < 0 = sample unavailable (upstream kph < 0)."""
        if not _is_int(mkph) or not _is_int(now_ms) \
                or not _is_int(self.mode) \
                or not 0 <= self.mode < len(LAUNCH_MODES) \
                or not 0 <= now_ms <= LAUNCH_MAX_MS \
                or not LAUNCH_MIN_MKPH <= mkph <= LAUNCH_MAX_MKPH \
                or (_is_int(self.last_ms) and self.last_ms >= 0
                    and now_ms <= self.last_ms):
            return 0
        if self._state_forged():
            # D20-05: forged running state aborts (never a
            # result from untrusted fields); forged idle/
            # armed/done state is ignored untouched.
            return self._abort() if self.state == 2 else 0
        kph = mkph // 1000 if mkph >= 0 else -1
        prev_ms, prev_kph = self.last_ms, self.last_kph
        self.last_ms, self.last_mkph, self.last_kph = now_ms, mkph, kph
        if kph < 0:
            if self.state == 2:
                return self._abort()
            if self.state == 1:
                self.state = 0
            return 0
        if self.state == 2:
            return self._running(now_ms, kph)
        start, finish, _split = LAUNCH_MODES[self.mode]
        if (start == 0 and kph == 0) \
                or (start > 0 and kph * 1000 < start):
            if start == 0:
                self.last_zero_ms = now_ms
            if self.state == 1:
                return 0
            self.state = 1
            self.split_ms = self.result_ms = 0
            return 1
        if self.state != 1 or prev_kph < 0:
            return 0
        if start == 0:
            ev = self._launch(now_ms, kph)
            if kph * 1000 < finish:
                return ev
            return self._abort()  # one-step start+finish: unmeasurable
        start_at = self._crossing(prev_ms, prev_kph, now_ms, kph, start)
        if not start_at:
            return 0
        self._launch(now_ms, kph)
        self.start_ms = start_at
        self.change_ms, self.change_kph = prev_ms, prev_kph
        ev = self._running(now_ms, kph)
        return 2 if ev == 0 else ev


# ---- 264 Fault codes: scan plan, clear flow, exhaust flap -------------
def scan_plan(mode, group=-1, address=-1):
    """mode 0 full36 1 quick17 2 group 3 single. Returns (status, [addr]).
    Type-strict: scan_plan(True) is not quick scan, address=True is
    not an ECU (Phase 11 M6)."""
    if not _is_int(mode) or not _is_int(group) or not _is_int(address):
        return INVALID, []
    if mode == 0:
        return OK, [a for a, _, _ in REGISTRY]
    if mode == 1:
        return OK, [a for a, q, _ in REGISTRY if q]
    if mode == 2:
        out = [a for a, _, g in REGISTRY if g == group]
        return (OK, out) if out else (INVALID, [])
    if mode == 3:
        return (OK, [address]) if any(a == address for a, _, _ in REGISTRY) \
            else (INVALID, [])
    return INVALID, []


@dataclass
class ClearFlow:
    """Per-ECU fault clear, full cited sequence + F90 interlocks
    (D-H3, Phase 11 H3).  Canonical sequence (CalgonDD collector.c
    clear_dme): erase 14 FF FF FF; NRC 0x21 retry once after 350 ms;
    NRC 22/31/7E/7F -> extended session 10 03, erase once, re-read in
    session, restore 10 01; no-answer/malformed is NEVER
    retransmitted (may have been carried out) -> re-read only; DME
    info-memory erase 31 01 0F 06 after positive erase; mandatory
    re-read 19 02 0C before anything is called cleared.
    Scope: DME-only (upstream owner choice; each twin bank
    separately).  Non-DME ECUs are refused here -- widening needs a
    new deliberate API with per-class justification.
    Interlocks: fresh snapshot whose code count matches, confirm
    naming exactly those codes (count), strict confirm, fresh
    Park+speed-0, ignition on, engine off.
    Reply codes: 0 positive (in re-read state: positive re-read
    WITH ZERO DTCs), 1 nrc21, 2 nrc-session-class, 3 other-nrc,
    4 no-answer, 5 positive re-read with faults remaining,
    6 malformed/wrong-SID/truncated reply.  Completion (state 7
    verified) requires ALL of: positive erase, positive info
    erase, positive extended session when one was needed, and a
    zero-DTC re-read.  A positive re-read that lacks any of those,
    or still shows faults, ends in state 9 (not-verified) -- never
    state 7, and the session restore is still emitted.  Failed
    re-reads (1/2/3/4/6) are bounded retries, then state 8
    unresolved (explicit retry_reread() is the recovery).
    Returns (status, state, [actions], delay_ms)."""
    ecu: int = -1
    state: int = 0   # 0 idle 1 erase-sent 2 retry-sent 3 session-req
                     # 4 session-erase-sent 5 info-sent 6 reread
                     # 7 verified 8 reread-unresolved
                     # 9 not-verified (terminal, restore emitted)
    extended: int = 0
    reread_fails: int = 0
    erase_ok: int = 0
    info_ok: int = 0
    session_ok: int = 0
    session_needed: int = 0
    MAX_REREAD_FAILS = 5

    def start(self, ecu, fault_count, park, speed_mkph, age_ms, confirm,
              snapshot_count=None, confirm_named_count=None,
              ignition_on=None, engine_on=None):
        if not _is_int(ecu) or ecu not in (ECU_DME_R, ECU_DME_L):
            return INVALID, self.state, [], 0   # DME-only
        if not _is_int(fault_count) or fault_count <= 0:
            return INVALID, self.state, [], 0
        if not _is_int(snapshot_count) \
                or not _is_int(confirm_named_count) \
                or snapshot_count != fault_count \
                or confirm_named_count != fault_count:
            return INVALID, self.state, [], 0   # snapshot+confirm codes
        if not confirm_ok(confirm):
            return CONFIRM, self.state, [], 0
        if not gate_ok(park, speed_mkph, age_ms) \
                or not _flag_ok(ignition_on) \
                or not (engine_on is False
                        or (_is_int(engine_on) and engine_on == 0)):
            return GATE, self.state, [], 0
        if self.state not in (0, 7, 9):
            return INVALID, self.state, [], 0
        self.ecu, self.extended, self.state = ecu, 0, 1
        self.reread_fails = 0
        self.erase_ok = self.info_ok = 0
        self.session_ok = self.session_needed = 0
        return OK, self.state, [Action(ecu, b"\x14\xff\xff\xff")], 0

    def _reread(self):
        self.state = 6
        # Mandatory outcome re-read is hand-back class (Phase 13
        # D-H1): read-only, never gated -- gate loss must not
        # strand the clear outcome unknown.
        return OK, self.state, [Action(self.ecu, b"\x19\x02\x0c",
                                       handback=True)], 500

    def retry_reread(self):
        """Recovery from reread-unresolved: re-read only, never a
        second erase.  Explicit call re-arms the bounded failure
        count; the erase itself stays single-send."""
        if self.state != 8:
            return INVALID, self.state, [], 0
        self.reread_fails = 0
        return self._reread()

    def abandon(self):
        """Operator abandon of an in-flight clear (Phase 14): the
        bounded exit that was missing -- state 8 (reread-unresolved)
        otherwise wedged the flow (start refused, only retry_reread
        available) and an extended session could be stranded.
        Terminal not-verified (9), never a second erase, session
        restore hand-back emitted iff 10 03 was emitted.  The clear
        outcome stays UNRESOLVED for the caller (never retransmit;
        resolve by a fresh read).  Idle/terminal: INVALID, no
        actions (finish already emitted any restore)."""
        if self.state not in (1, 2, 3, 4, 5, 6, 8):
            return INVALID, self.state, [], 0
        return self._finish(verified=False)

    @property
    def verified(self):
        return self.state == 7

    def reply(self, code):
        if not _is_int(code):
            code = 6   # malformed: possibly delivered, never resend
        e = self.ecu
        if self.state in (1, 2, 4):    # erase outcome
            if code == 0:
                self.erase_ok = 1
                self.state = 5
                return OK, 5, [Action(e, b"\x31\x01\x0f\x06")], 0
            if self.state == 1 and code == 1:
                self.state = 2
                return OK, 2, [Action(e, b"\x14\xff\xff\xff")], 350
            if self.state in (1, 2) and code == 2:
                self.session_needed = 1
                # Phase 14: extended is set when 10 03 is EMITTED,
                # not only on its positive reply -- a no-answer/
                # malformed session reply may still have been
                # carried out, so finish/abandon must emit the
                # 10 01 restore.  session_ok stays the proof flag
                # for the verified tier.
                self.extended = 1
                self.state = 3
                return OK, 3, [Action(e, b"\x10\x03")], 0
            return self._reread()  # refused/no-answer/malformed
        if self.state == 3:            # extended session reply
            if code == 0:
                self.session_ok = 1
                self.extended, self.state = 1, 4
                return OK, 4, [Action(e, b"\x14\xff\xff\xff")], 0
            return self._reread()
        if self.state == 5:            # info-memory erase outcome
            if code == 0:
                self.info_ok = 1
            return self._reread()
        if self.state == 6:            # re-read outcome
            if code == 5:              # positive, faults remain
                return self._finish(verified=False)
            if code != 0:              # NRC/no-answer/malformed
                self.reread_fails += 1
                if self.reread_fails < self.MAX_REREAD_FAILS:
                    return self._reread()
                self.state = 8
                # Phase 14 D-M6: exhaustion must not strand the
                # extended session.  Emit the 10 01 hand-back
                # restore alongside state 8 (upstream restores
                # after the re-read attempt regardless); explicit
                # retry_reread() recovery then runs in default
                # session, and finish/abandon emit no duplicate
                # because extended is cleared here.
                acts = []
                if self.extended:
                    self.extended = 0
                    acts = [Action(self.ecu, b"\x10\x01",
                                   handback=True)]
                return UNRESOLVED, 8, acts, 0
            # code 0 = positive re-read with ZERO DTCs.  Verified
            # only with the full cited sequence proven.
            return self._finish(verified=bool(
                self.erase_ok and self.info_ok
                and (not self.session_needed or self.session_ok)))
        return INVALID, self.state, [], 0

    def _finish(self, verified):
        self.state = 7 if verified else 9
        acts = []
        if self.extended:
            self.extended = 0
            # Session restore is hand-back (Phase 13 D-H1): ungated.
            acts = [Action(self.ecu, b"\x10\x01", handback=True)]
        return (OK if verified else UNRESOLVED), self.state, acts, 0


# Exhaust flap variants (CalgonDD collector.c flap): 1 = 60FD duty x100
# (B58/DME8), 2 = 60FD S63TU-family duty x655.36 + hold FF, 3 = 611E
# regulated.  Code 4 here is only an MDeck label for upstream's
# separate vacuum path (60C1, variant file cleared upstream -- never
# an upstream flap_force variant); it is UNVERIFIED on this S63.
# Resolution is upstream's force/NRC
# sequence (D-H2), never release-probe labelling: release 60FD only
# separates electric from regulated/vacuum; variant 1 vs 2 is decided
# by forcing v1 and reading NRC 0x13.
FLAP_FORCE = {
    1: (0x60, 0xFD, (b"\x03\x03\xe8", b"\x03\x23\x28")),
    2: (0x60, 0xFD, (b"\x03\x19\x99\xff", b"\x03\xe6\x66\xff")),
    3: (0x61, 0x1E, (b"\x03\x03\x33", b"\x03\x1c\xcd")),
    4: (0x60, 0xC1, (b"\x03\xff\x00\xfe\xff",
                     b"\x03\xff\x01\xfe\xff")),
}
FLAP_RELEASE_ID = {1: (0x60, 0xFD), 2: (0x60, 0xFD),
                   3: (0x61, 0x1E), 4: (0x60, 0xC1)}
# probe stages (what was just sent) and next-step codes (negative)
FLAP_STAGE_RELEASE_60FD = 0
FLAP_STAGE_RELEASE_611E = 1
FLAP_STAGE_FORCE_V1 = 2
FLAP_STAGE_FORCE_V2 = 3
FLAP_STAGE_FORCE_V3 = 4
FLAP_STAGE_RELEASE_60C1 = 5
FLAP_STAGE_FORCE_V4 = 6
FLAP_NEXT_RELEASE_611E = -1
FLAP_NEXT_FORCE_V1 = -2
FLAP_NEXT_FORCE_V2 = -3
FLAP_NEXT_FORCE_V3 = -4
FLAP_NEXT_RELEASE_60C1 = -5
FLAP_NEXT_FORCE_V4 = -6


FLAP_SECOND_CONDITION = "flap-primary-answered"


def _flap_pair(data, handback=False, unverified=False,
               confirm_target=""):
    """Primary 0x12 sendable now; second bank 0x13 conditional and
    unsendable until the primary answers positive or NRC -- never
    after no-answer (upstream flap_send, collector.c:652-664).
    The variant/result is judged on 0x12 only; 0x13's own reply
    class is tracked separately by the adapter."""
    return [Action(ECU_DME_R, data, handback=handback,
                   unverified=unverified,
                   confirm_target=confirm_target),
            Action(ECU_DME_L, data, handback=handback,
                   unverified=unverified,
                   condition=FLAP_SECOND_CONDITION,
                   confirm_target=confirm_target)]


def _flap_final_reply(reply):
    """True for a final 2F flap reply shape: positive 6F + id
    echo, or final negative 7F 2F <nrc != 78>."""
    if not isinstance(reply, (bytes, bytearray)):
        return False
    reply = bytes(reply)
    return (len(reply) >= 3 and reply[0] == 0x6F) or \
        (len(reply) == 3 and reply[:2] == b"\x7f\x2f"
         and reply[2] != 0x78)


def _flap_identifier_ok(identifier):
    return isinstance(identifier, (tuple, list)) \
        and len(identifier) == 2 \
        and all(_is_int(v) and 0 <= v <= 0xFF for v in identifier)


def flap_reply_class(reply, identifier):
    """Parse an actual 2F flap reply for identifier (hi, lo).
    Returns 0 positive (6F + id echo), 1 NRC 13, 2 NRC 22/31,
    3 other NRC (the ECU answered), 4 no-answer/malformed/wrong
    echo (not an answer: second bank must not be sent).  This
    separates other-NRC from no-answer, which the old 0..3 code
    conflated (Phase 12 D-M3)."""
    if reply is None or not isinstance(reply, (bytes, bytearray)) \
            or not _flap_identifier_ok(identifier):
        # Phase 19 D19-08: identifier None/(300,0) crashed
        # (TypeError/ValueError from bytes()); a malformed
        # identifier is no-answer, never an answer.
        return 4
    reply = bytes(reply)
    hi, lo = identifier
    if len(reply) >= 3 and reply[:3] == bytes([0x6F, hi, lo]):
        return 0
    if len(reply) == 3 and reply[:2] == b"\x7f\x2f":
        if reply[2] == 0x13:
            return 1
        if reply[2] in (0x22, 0x31):
            return 2
        if reply[2] == 0x78:
            return 4   # response pending is not a final answer
        return 3
    return 4


def flap_reply_nrc(reply, identifier):
    """Parsed NRC byte of a final negative 2F reply, else None.

    Threaded into flap_handback_next (Phase 14 D-M1): reply
    class 2 conflates NRC 22/31, but the regulated hand-back
    chain falls through only on 0x31.  Positive, no-answer,
    pending (0x78), malformed and wrong-SID replies have no
    final NRC to thread.  Identifier is accepted for symmetry
    with flap_reply_class (a negative carries no identifier
    echo to bind)."""
    if reply is None or not isinstance(reply, (bytes, bytearray)) \
            or not _flap_identifier_ok(identifier):
        return None
    reply = bytes(reply)
    if len(reply) == 3 and reply[:2] == b"\x7f\x2f" \
            and reply[2] != 0x78:
        return reply[2]
    return None


def flap_second_bank(primary_action, primary_reply, identifier):
    """Release the conditional 0x13 action only on a parsed
    primary answer (positive or any final NRC).  No-answer,
    pending, malformed or wrong-echo replies release nothing."""
    if flap_reply_class(primary_reply, identifier) == 4:
        return None
    if not isinstance(primary_action, Action) \
            or primary_action.ecu != ECU_DME_L \
            or primary_action.condition != FLAP_SECOND_CONDITION:
        return None
    return release_condition(primary_action, {
        "condition": FLAP_SECOND_CONDITION,
        "source": ECU_DME_R, "proof": bytes(primary_reply)})


def flap_handback_sequence(variant):
    """Upstream reply-conditional hand-back identifier order
    (collector.c flap mode 0): known regulated starts 611E and
    falls through on NRC 31; electric/unknown start 60FD, then
    611E, then vacuum 60C1 only on failure.  Unknown also tries
    611E after a positive 60FD.  Returns the ordered identifiers;
    flap_handback_next() decides from each parsed reply whether
    the next identifier is reached at all -- later identifiers
    are never sent unconditionally."""
    # Phase 19 D19-08: bool/float/str variants must not alias a
    # known variant (True == 1).  An invalid/unknown variant
    # deliberately gets the unknown chain: this is a hand-back,
    # so the fail-safe is trying the identifiers reply-
    # conditionally, never an empty chain that strands the flap.
    if _is_int(variant) and variant == 3:
        return [(0x61, 0x1E), (0x60, 0xFD), (0x61, 0x1E), (0x60, 0xC1)]
    if _is_int(variant) and variant == 4:
        return [(0x60, 0xC1)]   # separate vacuum path, UNVERIFIED
    return [(0x60, 0xFD), (0x61, 0x1E), (0x60, 0xC1)]


def flap_handback_next(variant, index, reply_class, nrc=None,
                       prev_reply_class=None):
    """Next hand-back identifier index or -1 done, from the parsed
    reply to sequence[index] (Phase 14 D-M1, upstream collector.c
    flap mode 0).  ``nrc`` is the parsed NRC byte
    (flap_reply_nrc); ``prev_reply_class`` is the primary class
    of the previous identifier, required context for the
    unknown-variant chain.

    - Known regulated (3): 611E falls through to 60FD ONLY on
      NRC 0x31; any other NRC, no-answer, or an unthreaded NRC
      (class 2 without the byte) ends the chain as a failure.
      After the fall-through 60FD, 611E is released again
      whatever the 60FD result; a failed second 611E reaches
      vacuum 60C1.
    - Unknown (0): 60FD then 611E either way; if 60FD positively
      released, the 611E release is terminal whatever its
      result (vacuum is reached only when 60FD itself failed
      and then 611E fails).  Without prev context the 611E step
      is terminal -- vacuum is never reached on a guess.
    - Known electric (1/2) / vacuum (4): positive ends; failure
      advances the fallback chain (vacuum is the last step)."""
    seq = flap_handback_sequence(variant)
    if not _is_int(variant) or variant not in (0, 1, 2, 3, 4) \
            or not _is_int(index) or not 0 <= index < len(seq) \
            or not _is_int(reply_class) \
            or reply_class not in (0, 1, 2, 3, 4) \
            or (nrc is not None
                and (not _is_int(nrc) or not 0 <= nrc <= 0xFF)) \
            or (prev_reply_class is not None
                and (not _is_int(prev_reply_class)
                     or prev_reply_class not in (0, 1, 2, 3, 4))):
        return -1
    if index + 1 >= len(seq):
        return -1
    if variant == 3 and index == 0:
        # 611E: positive released (done) or NRC 31 fall-through.
        return 1 if reply_class != 0 and nrc == 0x31 else -1
    if variant == 3 and index == 1:
        return 2   # 60FD tried: release 611E again either way
    if variant == 0 and index == 1:
        # 611E after 60FD: vacuum only on double failure.
        if reply_class == 0 or prev_reply_class in (None, 0):
            return -1
        return 2
    if reply_class == 0:
        # Positive ends, except unknown 60FD also releases 611E.
        return 1 if variant == 0 and index == 0 else -1
    return index + 1


def flap_actions(mode, variant, owner, park, speed_mkph, age_ms, confirm):
    """mode 0 hand back to auto / 1 hold open / 2 hold closed.
    owner 0 none 1 MDeck 2 tune app.  Twin flap: the plan carries
    both DMEs, but 0x13 is conditional/unsendable until 0x12
    answers (flap_second_bank); a blind runner cannot force the
    second bank.  Hand-back (mode 0) is always available, ungated,
    whatever the owner/gate/confirm; its identifier chain is
    reply-conditional (flap_handback_sequence/next), so later
    identifiers in the plan are conditional too.  Force needs
    strict confirm + Park/speed-0 and no tune owner.  Unknown
    variant -> PROBE with the release-60FD step; the caller then
    drives flap_variant()/flap_probe_actions() through the
    upstream force/NRC sequence, judging the variant on 0x12
    only.  A release reply alone never labels a variant."""
    if not _is_int(mode) or not _is_int(variant) \
            or not _is_int(owner) \
            or mode not in (0, 1, 2) or variant not in (0, 1, 2, 3, 4) \
            or owner not in (0, 1, 2):
        return INVALID, []
    if mode == 0:
        acts = []
        for idx, (hi, lo) in enumerate(flap_handback_sequence(variant)):
            pair = _flap_pair(
                bytes([0x2F, hi, lo, 0x00]), handback=True,
                # Vacuum 60C1 is UNVERIFIED on this S63 in every
                # chain, not only variant 4 (Phase 14 D-M2).
                unverified=(hi, lo) == (0x60, 0xC1),
                confirm_target="flap:auto")
            if idx:
                # Later identifiers only on the reply chain.
                pair = [Action(a.ecu, a.data, a.kind, handback=True,
                               unverified=a.unverified,
                               condition=f"flap-handback-step-{idx}",
                               confirm_target="flap:auto")
                        for a in pair]
            acts += pair
        return OK, acts
    if owner == 2:
        return OWNER, []
    if not confirm_ok(confirm):
        return CONFIRM, []
    if not gate_ok(park, speed_mkph, age_ms):
        return GATE, []
    if variant == 0:
        return PROBE, _flap_pair(b"\x2f\x60\xfd\x00",
                                 confirm_target=f"flap:{mode}")
    hi, lo, payloads = FLAP_FORCE[variant]
    return OK, _flap_pair(bytes([0x2F, hi, lo]) + payloads[mode - 1],
                          unverified=(variant == 4),
                          confirm_target=f"flap:{mode}")


def flap_variant(stage, reply):
    """Upstream probe resolution (collector.c flap()).  stage = what
    was just sent (FLAP_STAGE_*); reply 0 positive 1 NRC13
    2 NRC22/31 3 other/no-answer.  Returns resolved variant 1-4,
    0 unknown/abort, or a negative FLAP_NEXT_* step to send next.
    Release-probe replies never resolve 1 vs 2: electric release
    positive -> force v1; v1 NRC13 -> force v2 (S63TU family);
    v1/v2 NRC22/31 -> force v3; regulated release positive ->
    force v3; both releases refused -> vacuum release 60C1."""
    if not _is_int(stage) or not _is_int(reply) \
            or reply not in (0, 1, 2, 3):
        return 0
    if stage == FLAP_STAGE_RELEASE_60FD:
        return FLAP_NEXT_FORCE_V1 if reply == 0 \
            else FLAP_NEXT_RELEASE_611E
    if stage == FLAP_STAGE_RELEASE_611E:
        return FLAP_NEXT_FORCE_V3 if reply == 0 \
            else FLAP_NEXT_RELEASE_60C1
    if stage == FLAP_STAGE_RELEASE_60C1:
        return FLAP_NEXT_FORCE_V4 if reply == 0 else 0
    if stage == FLAP_STAGE_FORCE_V1:
        if reply == 0:
            return 1
        if reply == 1:
            return FLAP_NEXT_FORCE_V2
        if reply == 2:
            return FLAP_NEXT_FORCE_V3
        return 0
    if stage == FLAP_STAGE_FORCE_V2:
        if reply == 0:
            return 2
        if reply == 2:
            return FLAP_NEXT_FORCE_V3
        return 0
    if stage == FLAP_STAGE_FORCE_V3:
        return 3 if reply == 0 else 0
    if stage == FLAP_STAGE_FORCE_V4:
        return 4 if reply == 0 else 0
    return 0


def flap_probe_actions(next_step, mode, owner, park, speed_mkph,
                       age_ms, confirm):
    """Actions for a FLAP_NEXT_* step (both DMEs).  Returns
    (status, stage_sent, actions); stage_sent feeds flap_variant()
    when the reply arrives.  Gated like a force: the probe is part
    of forcing, except releases inside it are hand-back shaped."""
    table = {
        FLAP_NEXT_RELEASE_611E: (FLAP_STAGE_RELEASE_611E,
                                 [(0x61, 0x1E, b"\x00")]),
        FLAP_NEXT_RELEASE_60C1: (FLAP_STAGE_RELEASE_60C1,
                                 [(0x60, 0xC1, b"\x00")]),
    }
    force_variant = {FLAP_NEXT_FORCE_V1: 1, FLAP_NEXT_FORCE_V2: 2,
                     FLAP_NEXT_FORCE_V3: 3, FLAP_NEXT_FORCE_V4: 4}
    stage_of = {1: FLAP_STAGE_FORCE_V1, 2: FLAP_STAGE_FORCE_V2,
                3: FLAP_STAGE_FORCE_V3, 4: FLAP_STAGE_FORCE_V4}
    if not _is_int(next_step) or not _is_int(mode) \
            or not _is_int(owner) or owner not in (0, 1, 2) \
            or mode not in (1, 2):
        return INVALID, -1, []
    if owner == 2:
        return OWNER, -1, []
    if not confirm_ok(confirm):
        return CONFIRM, -1, []
    if not gate_ok(park, speed_mkph, age_ms):
        return GATE, -1, []
    if next_step in table:
        stage, ids = table[next_step]
        acts = []
        for hi, lo, tail in ids:
            acts += _flap_pair(
                bytes([0x2F, hi, lo]) + tail,
                # Vacuum 60C1 release is UNVERIFIED (D-M2).
                unverified=(hi, lo) == (0x60, 0xC1),
                confirm_target=f"flap:{mode}")
        return OK, stage, acts
    if next_step in force_variant:
        variant = force_variant[next_step]
        st, acts = flap_actions(mode, variant, owner, park,
                                speed_mkph, age_ms, confirm)
        return st, stage_of[variant], acts
    return INVALID, -1, []


# ---- 265 MStrobe ------------------------------------------------------
# step mask bits: 0 mirror L 1 mirror R 2 rear ind L 3 rear ind R
#                 4 FLM L whole-side 5 FLM R whole-side
#                 6 timed low both 7 timed high both
HELD = {0: 0x10, 1: 0x11, 2: 0x20, 3: 0x21}
TIMED = {6: 0x03, 7: 0x05}   # 6 = dipped (never on), 7 = high beam
# BDC timed functions proven/relevant on this F90 (f90-profile
# s5.2): position, low (end only, lamp_allowed), DRL, high,
# cornering L/R, brake + extension, rear fog, reverse, hazards,
# interior, ambient, door-handle/surround (unverified here).
# Everything else -- 0x06/0x07 front indicators (not timed),
# 0x08 fogs (not fitted), 0x10/0x11 parking L/R (chime trap),
# 0x1D/0x1E BDC_G05-only, any invented byte -- is refused.
TIMED_ALLOWLIST = frozenset((0x01, 0x03, 0x04, 0x05, 0x09, 0x0A,
                             0x0C, 0x0D, 0x0E, 0x0F, 0x12, 0x13,
                             0x14, 0x19))
DIPPED_HELD = (0x01, 0x02)   # AL_L/AL_R
DIPPED_TIMED_FN = 0x03


def lamp_allowed(d542, code, on):
    """Dipped beam is never pulsed or switched on -- timed fn 0x03,
    held outputs 0x01/0x02 and bulk 0xFE are refused whenever
    switching ON, in every gate mode.  Switching OFF (hand-back
    direction) is always allowed.  Deliberate deviation from
    upstream mstrobe_worker.c:112-115, which returns code != 0x03
    regardless of ``on``: ending dipped is hand-back and must stay
    available (Phase 12 D-M6).  D-H5."""
    # Phase 20 (C parity mw_lamp_allowed): type/domain-strict.
    # A truthy non-flag d542 ("x"/2) previously selected the
    # timed branch and allowed held dipped 0x01/0x02 on; a
    # non-byte code or non-flag ``on`` is unknown direction/
    # output and refuses.  Exact off (0/False) stays always
    # allowed: ending dipped is hand-back (D-M6).
    if on is False or (type(on) is int and on == 0):
        return True
    if not (on is True or (type(on) is int and on == 1)):
        return False
    if not (d542 is True or d542 is False
            or (type(d542) is int and d542 in (0, 1))):
        return False
    if not _is_int(code) or not 0 <= code <= 0xFF:
        return False
    if d542:
        return code != DIPPED_TIMED_FN
    return code not in (0x01, 0x02, 0xFE)
FLM = {4: ECU_FLM_L, 5: ECU_FLM_R}


def _flm_frame(pwm):
    return bytes([0x31, 0x01, 0x30, 0x00]) + bytes([0x32, pwm]) * 12


# Canonical strobe frame constructors (D-H1 FIX2): f90logic.StrobeGate
# and writeops adapters MUST build strobe bytes through these, never
# from a second byte table.  Parity tests bind adapter == workers.
def strobe_held_action(output, value):
    """BDC held output 2F 45 01 03 <out> <value> (100 = full).
    Switching ON is allowlist-only (mirror/rear); value 0 is the
    off/hand-back direction for any non-virtual, non-bulk output."""
    if not _is_int(output) or not _is_int(value) \
            or not 0 <= output <= 0xFF or not 0 <= value <= 100 \
            or output in (0x0D, 0x0E, 0xFE) \
            or (value > 0 and output not in HELD.values()):
        raise ValueError(f"held output {output!r} value {value!r} "
                         "not representable on this F90")
    # Intermediate values: per-output linearity is UNVERIFIED on
    # this car (profile s5.3); label, never present as proven %.
    return Action(ECU_BDC, bytes([0x2F, 0x45, 0x01, 0x03,
                                   output, value]),
                  handback=(value == 0),
                  unverified=(0 < value < 100))


def strobe_handback_action(output):
    """Per-output hand-back 2F 45 01 00 <out> 00 (bulk FE and
    virtual 0x0D/0x0E never emitted, either direction)."""
    if not _is_int(output) or not 0 <= output <= 0xFF \
            or output in (0x0D, 0x0E, 0xFE):
        raise ValueError(f"hand-back output {output!r} refused")
    return Action(ECU_BDC, bytes([0x2F, 0x45, 0x01, 0x00,
                                   output, 0x00]), handback=True)


# Per-function tick rules with profile evidence (s5.2): hazards
# renew in ~1600 ms windows (160 ticks); brake 0x0C requires the
# 0x0D extension right after with the same ticks, so neither may
# be started alone.  No cap is invented for other functions.
TIMED_TICK_CAPS = {0x12: 160}
# Generic host bound for every other timed function (Phase 12
# re-audit R7): 12000 ticks = 120 s at 10 ms, the adapter's
# max_run_s.  This is an MDeck sanity/renew bound, NOT profile
# evidence for any function; a longer hold must be renewed
# under a fresh gate, never one 65535-tick (655 s) send.
TIMED_TICK_MAX = 12000
TIMED_UNVERIFIED = frozenset((0x19,))  # door-handle: may light nothing


def strobe_timed_action(fn, ticks):
    """BDC timed function 2E D5 42 00 <fn> <ticks BE> (1 = end).
    Allowlist only (f90-profile s5.2, Phase 11 H4); dipped 0x03
    may only be ended (ticks=1), never switched on.  Hazards are
    capped at the ~1600 ms renew window; brake/extension may only
    be ended here, started only as the strobe_brake_actions pair.
    Door-handle 0x19 is labelled UNVERIFIED at the action level."""
    if not _is_int(fn) or fn not in TIMED_ALLOWLIST \
            or not _is_int(ticks) or not 1 <= ticks <= 0xFFFF \
            or (fn == DIPPED_TIMED_FN and ticks != 1) \
            or ticks > TIMED_TICK_CAPS.get(fn, TIMED_TICK_MAX) \
            or (fn in (0x0C, 0x0D) and ticks != 1):
        raise ValueError(f"timed function {fn!r} ticks {ticks!r} "
                         "not in the F90 profile allowlist/caps")
    return Action(ECU_BDC, bytes([0x2E, 0xD5, 0x42, 0x00, fn,
                                   ticks >> 8, ticks & 0xFF]),
                  handback=(ticks == 1),
                  unverified=(fn in TIMED_UNVERIFIED and ticks != 1))


def strobe_brake_actions(ticks):
    """Brake timed pair: 0x0C immediately followed by extension
    0x0D with the same ticks (profile s5.2).  ticks=1 ends both
    (hand-back).  There is no representable brake-alone start."""
    if not _is_int(ticks) or not 1 <= ticks <= TIMED_TICK_MAX:
        raise ValueError(f"brake ticks {ticks!r} refused")
    return [Action(ECU_BDC, bytes([0x2E, 0xD5, 0x42, 0x00, fn,
                                    ticks >> 8, ticks & 0xFF]),
                   handback=(ticks == 1))
            for fn in (0x0C, 0x0D)]


# FLM01 channel map CAR-PROVEN on the maintainer's F90 (remapped parked
# 2026-12-14 07:30 CST, symmetric both sides 0x43/0x44).
# Tier: the channel map only -- not the whole MStrobe app, not
# on-HU execution.  CHn is the nth (32 <pwm>) pair in the frame.
# There is NO front-indicator channel on FLM01: front indicator
# remains the mirror-repeater/BDC held-output route.
FLM01_CHANNELS = {
    "drl": (1, 10),          # DRL / ring
    "low": (2, 3, 9),        # low beam (dipped: never on, below)
    "high": (5, 7),          # high beam
    "cornering": (6,),
    "side_marker": (4,),
    "none": (8, 11, 12),     # lights nothing on this car
}
FLM01_CHANNEL_ELEMENT = {ch: el for el, chs in
                         FLM01_CHANNELS.items() for ch in chs}
assert sorted(FLM01_CHANNEL_ELEMENT) == list(range(1, 13))
# Elements MStrobe may switch ON.  Low beam is mapped and
# car-proven as a channel, but dipped beam is never pulsed or
# switched on by MStrobe (lamp_allowed, D-H5): low channels are
# forced 0 in every frame.  "none" channels are forced 0 too.
FLM01_ON_ELEMENTS = ("drl", "high", "cornering", "side_marker")
FLM01_ELEMENT_CODES = {"drl": 0, "low": 1, "high": 2,
                       "cornering": 3, "side_marker": 4,
                       "indicator": 5, "none": 6}
# Pacing (the maintainer, 2026-12-14: occasional FLM timeout toggling
# fast).  Host bounds, not car facts: at most one FLM frame
# toggle per side per 250 ms; a timeout imposes a 1 s cooldown
# (x2/x3/x4 on consecutive timeouts) with routine-stop
# hand-back.  Hand-back/stop itself is never paced or gated.
FLM_MIN_TOGGLE_MS = 250
FLM_TIMEOUT_COOLDOWN_MS = 1000
# Host bounds (Phase 14): pacing config beyond 60 s is a caller
# bug, not a show; the consecutive-timeout counter saturates
# (backoff already caps at x4) so neither Python nor the C int
# counter can grow without bound.
FLM_PACE_MAX_MS = 60000
FLM_TIMEOUT_COUNT_MAX = 1000


def _flm_levels_frame(levels):
    """12 channel levels (CH1..CH12) -> routine frame bytes.
    Low/none channels forced 0 whatever the caller stored."""
    vals = list(levels)
    if len(vals) != 12 or any(not _is_int(v) or not 0 <= v <= 100
                              for v in vals):
        raise ValueError(f"FLM levels {levels!r} refused")
    for ch in FLM01_CHANNELS["low"] + FLM01_CHANNELS["none"]:
        vals[ch - 1] = 0
    return bytes([0x31, 0x01, 0x30, 0x00]) + b"".join(
        bytes([0x32, v]) for v in vals)


def flm_composed_action(ecu, levels):
    """Composed FLM01 frame from 12 channel levels (car-proven
    map; low/none forced 0).  An all-zero composed frame is
    INVALID (Phase 13 D-L3): it would leave the routine running
    at 0% with prior levels unrestored, and runner gate-binding
    would treat it as actuation.  Routine stop
    (flm_stop_action) is the only off/hand-back."""
    if not _is_int(ecu) or ecu not in (ECU_FLM_L, ECU_FLM_R):
        raise ValueError(f"FLM ecu {ecu!r} refused")
    frame = _flm_levels_frame(levels)
    if not any(frame[5::2]):
        raise ValueError("all-zero FLM01 composed frame refused: "
                         "routine stop is the only off "
                         "(flm_stop_action)")
    return Action(ecu, frame)


def flm_element_action(ecu, element, pwm):
    """One named element at pwm, every other channel 0.
    Refused: indicator (no FLM01 channel -- mirror route),
    none (lights nothing), low on (dipped, lamp_allowed), and
    pwm=0 for every element (all-zero frame; stop is the only
    off, Phase 13 D-L3)."""
    if not _is_int(ecu) or ecu not in (ECU_FLM_L, ECU_FLM_R) \
            or not _is_int(pwm) or not 0 <= pwm <= 100 \
            or not isinstance(element, str) \
            or element not in FLM01_ELEMENT_CODES:
        # Phase 18 D18-03: unhashable element (list/dict)
        # raised TypeError at the membership test instead of
        # refusing structured like every other bad element.
        raise ValueError(f"FLM element {element!r} pwm {pwm!r} "
                         "refused")
    if element == "indicator":
        raise ValueError("no front-indicator channel on FLM01 "
                         "(car-proven 2026-12-14); mirror-repeater"
                         "/BDC route only")
    if element == "none" and pwm:
        raise ValueError("FLM01 CH8/11/12 light nothing on this "
                         "car (car-proven map)")
    if element == "low" and pwm:
        raise ValueError("dipped/low beam never switched on by "
                         "MStrobe (lamp_allowed), map notwithstanding")
    levels = [0] * 12
    for ch in FLM01_CHANNELS.get(element, ()):
        levels[ch - 1] = pwm
    return flm_composed_action(ecu, levels)


def flm_channel_action(ecu, channel, pwm):
    """One channel (1..12) at pwm, others 0 -- mapper/test frame.
    Low/none channels refused on, pwm=0 refused (all-zero
    frame; stop is the only off); see flm_element_action."""
    if not _is_int(channel) or channel not in FLM01_CHANNEL_ELEMENT:
        raise ValueError(f"FLM channel {channel!r} refused")
    element = FLM01_CHANNEL_ELEMENT[channel]
    if pwm and element not in FLM01_ON_ELEMENTS:
        raise ValueError(f"FLM01 CH{channel} is {element}: "
                         "refused on (dipped/nothing)")
    if not _is_int(ecu) or ecu not in (ECU_FLM_L, ECU_FLM_R) \
            or not _is_int(pwm) or not 0 <= pwm <= 100:
        raise ValueError(f"FLM ecu {ecu!r} pwm {pwm!r} refused")
    levels = [0] * 12
    levels[channel - 1] = pwm
    return flm_composed_action(ecu, levels)


def flm_frame_action(ecu, pwm):
    """FLM01 whole-side frame: every ON element (DRL/high/
    cornering/side-marker, car-proven map) at pwm; low/none
    channels 0.  pwm=0 is INVALID (all-zero frame, Phase 13
    D-L3); hand-back uses flm_stop_action (routine stop)."""
    if not _is_int(ecu) or ecu not in (ECU_FLM_L, ECU_FLM_R) \
            or not _is_int(pwm) or not 0 <= pwm <= 100:
        raise ValueError(f"FLM ecu {ecu!r} pwm {pwm!r} refused")
    levels = [0] * 12
    for el in FLM01_ON_ELEMENTS:
        for ch in FLM01_CHANNELS[el]:
            levels[ch - 1] = pwm
    return flm_composed_action(ecu, levels)


class FlmPacer:
    """Per-side FLM toggle pacing/debounce + timeout cooldown.

    check() before emitting a frame toggle; record() when one
    is emitted; timeout() on a reply timeout (returns the
    routine-stop hand-back action + cooldown); success() on a
    positive reply resets consecutive-timeout backoff.
    Hand-back checks always pass.  Times are monotonic ms;
    out-of-domain/non-monotonic times fail closed (wait)."""

    def __init__(self, min_toggle_ms=FLM_MIN_TOGGLE_MS,
                 cooldown_ms=FLM_TIMEOUT_COOLDOWN_MS):
        if not _is_int(min_toggle_ms) \
                or not 0 <= min_toggle_ms <= FLM_PACE_MAX_MS \
                or not _is_int(cooldown_ms) \
                or not 0 <= cooldown_ms <= FLM_PACE_MAX_MS:
            raise ValueError(
                f"FLM pacing bounds must be int 0..{FLM_PACE_MAX_MS}")
        self.min_toggle_ms = min_toggle_ms
        self.cooldown_ms = cooldown_ms
        self._last = {ECU_FLM_L: None, ECU_FLM_R: None}
        self._cooldown_until = {ECU_FLM_L: 0, ECU_FLM_R: 0}
        self._timeouts = {ECU_FLM_L: 0, ECU_FLM_R: 0}

    @staticmethod
    def _ecu_ok(ecu):
        return _is_int(ecu) and ecu in (ECU_FLM_L, ECU_FLM_R)

    def _sanitize(self):
        """D20-05 forged-state parity with C: config mutated
        after init outside 0..FLM_PACE_MAX_MS falls back to
        the defaults (a forged min_toggle of INT64_MAX made
        C refuse with wait_ms=0, busy-looping a caller that
        retries on wait); timeout counts clamp to
        0..FLM_TIMEOUT_COUNT_MAX (a negative count made the
        C backoff multiplier negative and overflowed)."""
        if not _is_int(self.min_toggle_ms) \
                or not 0 <= self.min_toggle_ms <= FLM_PACE_MAX_MS:
            self.min_toggle_ms = FLM_MIN_TOGGLE_MS
        if not _is_int(self.cooldown_ms) \
                or not 0 <= self.cooldown_ms <= FLM_PACE_MAX_MS:
            self.cooldown_ms = FLM_TIMEOUT_COOLDOWN_MS
        for ecu in (ECU_FLM_L, ECU_FLM_R):
            t = self._timeouts.get(ecu, 0)
            self._timeouts[ecu] = t if _is_int(t) and \
                0 <= t <= FLM_TIMEOUT_COUNT_MAX else \
                min(max(t, 0), FLM_TIMEOUT_COUNT_MAX) \
                if _is_int(t) else 0
            if not _is_int(self._cooldown_until.get(ecu)):
                self._cooldown_until[ecu] = 0
            last = self._last.get(ecu)
            if last is not None and not _is_int(last):
                self._last[ecu] = None

    def check(self, ecu, now_ms, handback=False):
        """(allowed, wait_ms)."""
        if handback:
            return True, 0
        self._sanitize()
        if not self._ecu_ok(ecu) or not _is_int(now_ms) \
                or now_ms < 0:
            return False, self.min_toggle_ms
        wait = 0
        if now_ms < self._cooldown_until[ecu]:
            wait = max(wait, self._cooldown_until[ecu] - now_ms)
        last = self._last[ecu]
        if last is not None:
            if now_ms < last:
                return False, self.min_toggle_ms
            if now_ms - last < self.min_toggle_ms:
                wait = max(wait, self.min_toggle_ms
                           - (now_ms - last))
        return wait == 0, wait

    def record(self, ecu, now_ms):
        if self._ecu_ok(ecu) and _is_int(now_ms) and now_ms >= 0:
            # Monotonic enforcement (Phase 13 D-L2): a backwards
            # record must not reopen the toggle window.
            last = self._last[ecu]
            self._last[ecu] = now_ms if last is None \
                else max(last, now_ms)

    def timeout(self, ecu, now_ms):
        """Timeout recovery: stop hand-back + cooldown backoff.
        Returns (stop_action_or_None, cooldown_until_ms)."""
        self._sanitize()
        if not self._ecu_ok(ecu) or not _is_int(now_ms) \
                or now_ms < 0:
            return None, 0
        self._timeouts[ecu] = min(self._timeouts[ecu] + 1,
                                  FLM_TIMEOUT_COUNT_MAX)
        backoff = self.cooldown_ms * min(self._timeouts[ecu], 4)
        # Monotonic enforcement (Phase 13 D-L2): a timeout
        # stamped earlier than the last toggle must not move
        # the cooldown (or last-toggle) backwards.
        last = self._last[ecu]
        eff = now_ms if last is None else max(last, now_ms)
        # Saturate at int64 max like the C mirror (D20-05).
        self._cooldown_until[ecu] = max(
            self._cooldown_until[ecu],
            min(eff + backoff, 2 ** 63 - 1))
        self._last[ecu] = eff
        return flm_stop_action(ecu), self._cooldown_until[ecu]

    def success(self, ecu):
        if self._ecu_ok(ecu):
            self._timeouts[ecu] = 0

    def timeouts(self, ecu):
        return self._timeouts.get(ecu, 0)


def flm_stop_action(ecu):
    if not _is_int(ecu) or ecu not in (ECU_FLM_L, ECU_FLM_R):
        raise ValueError(f"FLM ecu {ecu!r} refused")
    return Action(ecu, b"\x31\x02\x30\x00", handback=True)


def session_action(ecu, extended):
    """10 03 extended / 10 01 default session (lighting ECUs)."""
    if not _is_int(ecu) or ecu not in (ECU_BDC, ECU_FLM_L, ECU_FLM_R) \
            or not (extended is True or extended is False
                    or (_is_int(extended) and extended in (0, 1))):
        raise ValueError(f"session ecu {ecu!r} refused")
    return Action(ecu, b"\x10\x03" if extended else b"\x10\x01",
                  handback=not extended)


def strobe_step(mask, pwm, ticks, park, speed_mkph, age_ms,
                confirm=None, session_mask=0, now_ms=None,
                pacer=None):
    """One pattern step. Strict confirm + fresh Park/speed-0 gate
    checked before EVERY step (compiled in, no track bypass), and
    the step's outputs must be covered by session_mask -- the mask
    the caller opened via strobe_sessions() first (D-M2 FIX2: a
    step can no longer run confirm-less or session-less; sequencing
    sessions -> steps is enforced by the arguments, fail-closed
    defaults). Virtual BDC outputs 0x0D/0x0E and timed fn
    0x06/0x07/0x08 are unrepresentable in the mask.
    pwm drives held outputs AND FLM frames (Phase 13 D-M2):
    pwm=0 is a dark step -- held outputs are handed back
    (per-output release, handback=True), FLM sides get routine
    stop (handback=True), never held-on at 100 or an all-zero
    FLM frame, and timed bits are forced to ticks=1 (end,
    handback=True) whatever ticks was passed (Phase 14 D-L4:
    a pattern author using pwm as the step level must not
    light the high beam on a dark step).  Intermediate held
    values carry the unverified linearity label.  With pwm>0
    timed bits follow ticks (ticks=1 ends, handback=True).
    Confirm here is the canonical bare
    confirm=1; naming the target is the adapter's job (header).
    FLM pacing is canonical (Phase 17 D17-06): an FLM bit
    (0x10/0x20) with pwm>0 requires a FlmPacer + monotonic
    now_ms; both sides are checked before anything is emitted
    (a paced side refuses the WHOLE step, no partial pattern)
    and recorded on emit.  Missing/forged pacer or bad clock
    fails closed (GATE/INVALID) -- a QNX worker driving steps
    through this plan can no longer re-create the fast-toggle
    FLM timeout by skipping the adapter.  pwm=0 FLM stop is
    hand-back: never paced, no pacer needed.  Non-FLM steps
    need no pacer.  Timeout cooldown: caller feeds reply
    timeouts to pacer.timeout() (adapter flm_timeout does)."""
    if not _is_int(mask) or not _is_int(session_mask) \
            or not _is_int(pwm) or not _is_int(ticks) \
            or mask & ~0xFF or session_mask & ~0xFF \
            or not 0 <= pwm <= 100 or not 1 <= ticks <= TIMED_TICK_MAX:
        return INVALID, []
    if mask & (1 << 6):
        return INVALID, []   # timed dipped beam: lamp_allowed refuses
    if not confirm_ok(confirm):
        return CONFIRM, []
    if mask & ~session_mask:
        return GATE, []      # no open session for these outputs
    if not gate_ok(park, speed_mkph, age_ms):
        return GATE, []
    flm_on = [FLM[bit] for bit in (4, 5)
              if mask & (1 << bit)] if pwm > 0 else []
    if flm_on:
        if not isinstance(pacer, FlmPacer):
            return GATE, []   # FLM actuation unpaced: refused
        if not _is_int(now_ms) or now_ms < 0:
            return INVALID, []
        for ecu in flm_on:
            allowed, _wait = pacer.check(ecu, now_ms)
            if not allowed:
                return GATE, []   # paced/cooldown: whole step
        for ecu in flm_on:
            pacer.record(ecu, now_ms)
    out = []
    for bit in range(8):
        if not mask & (1 << bit):
            continue
        if bit in HELD:
            out.append(strobe_handback_action(HELD[bit])
                       if pwm == 0
                       else strobe_held_action(HELD[bit], pwm))
        elif bit in FLM:
            out.append(flm_stop_action(FLM[bit]) if pwm == 0
                       else flm_frame_action(FLM[bit], pwm))
        else:
            out.append(strobe_timed_action(
                TIMED[bit], 1 if pwm == 0 else ticks))
    return OK, out


def _strobe_stop_mask(mask):
    """Mask-scoped stop (internal): timed low/high ends, held
    hand-backs, FLM stops, default sessions for the mask."""
    out = []
    for bit in (6, 7):
        if mask & (1 << bit):
            out.append(strobe_timed_action(TIMED[bit], 1))
    for bit in (3, 2, 1, 0):
        if mask & (1 << bit):
            out.append(strobe_handback_action(HELD[bit]))
    for bit in (4, 5):
        if mask & (1 << bit):
            out.append(flm_stop_action(FLM[bit]))
    sessions = []
    if mask & 0xCF:
        sessions.append(ECU_BDC)
    if mask & 0x10:
        sessions.append(ECU_FLM_L)
    if mask & 0x20:
        sessions.append(ECU_FLM_R)
    out += [session_action(e, False) for e in sessions]
    return OK, out


def strobe_stop(mask=0xFF):
    """STOP/hand-back: always available, never gated, idempotent.
    Alias of strobe_stop_all() -- the mask argument is accepted
    for call-site compatibility but IGNORED, so an incomplete/
    stale caller mask can never strand a held output or a timed
    function started through the adapter (Phase 12 D-M6)."""
    return strobe_stop_all()


def strobe_sessions(mask, park, speed_mkph, age_ms, confirm):
    """Extended-session opens for a pattern: gated exactly like a
    step (strict confirm + fresh Park/speed-0, D-M2).  There is no
    ungated session helper and no track bypass."""
    if not _is_int(mask) or mask & ~0xFF:
        return INVALID, []
    if mask & (1 << 6):
        return INVALID, []   # dipped timed bit unrepresentable on
    if not confirm_ok(confirm):
        return CONFIRM, []
    if not gate_ok(park, speed_mkph, age_ms):
        return GATE, []
    out = []
    if mask & 0xCF:
        out.append(session_action(ECU_BDC, True))
    if mask & 0x10:
        out.append(session_action(ECU_FLM_L, True))
    if mask & 0x20:
        out.append(session_action(ECU_FLM_R, True))
    return OK, out


def strobe_stop_all():
    """Canonical STOP hand-back: EVERY allowlisted timed function
    ended (ticks=1, 14 actions -- the same superset the adapter
    emits, so mixing adapter starts with canonical STOP cannot
    strand a timed function), every held output handed back,
    both FLM routines stopped, all three sessions defaulted:
    23 actions, always available, never gated.  Order: timed
    ends -> per-output hand-back (bulk FE never) -> FLM stop ->
    10 01 sessions."""
    out = [strobe_timed_action(fn, 1) for fn in sorted(TIMED_ALLOWLIST)]
    out += [strobe_handback_action(HELD[bit]) for bit in (3, 2, 1, 0)]
    out += [flm_stop_action(FLM[bit]) for bit in (4, 5)]
    out += [session_action(e, False)
            for e in (ECU_BDC, ECU_FLM_L, ECU_FLM_R)]
    return OK, out


# ---- 266 MTools (accent owner, effects, restart) ----------------------
def accent_plan(rgb, backup_verified, probation_armed,
                park, speed_mkph, age_ms, confirm):
    """Sole accent owner. Factory backup verified + probation armed
    BEFORE any system file is written (upstream order).  The iDrive
    restart is gated exactly like restart_plan -- strict confirm +
    fresh Park/speed-0 -- for BOTH apply and factory restore
    (D-H4); there is no ungated restart path.  Apply refuses whole
    if the restart gate fails (no half-applied accent).  Factory
    restore is hand-back: the file op is always emitted, the
    restart only when gated (caller restarts later via
    restart_plan).  File-op actions are abstract plans for the QNX
    file worker: kind FILE_OP, ecu 0, data = op byte + rgb; they
    are not diagnostic wire bytes (Action.sendable is False)."""
    if not _is_int(rgb):
        return INVALID, []
    gated = confirm_ok(confirm) and gate_ok(park, speed_mkph, age_ms)
    if rgb == 0:
        out = [Action(0, b"\x02\x00\x00\x00", FILE_OP,
                      handback=True, confirm_target="accent:factory")]
        if gated:
            out.append(Action(0, b"\x03", RESTART, handback=True,
                              condition="accent-file-acked",
                              confirm_target="accent:factory"))
        return OK, out
    if not 0 < rgb <= 0xFFFFFF:
        return INVALID, []
    if not _flag_ok(backup_verified) or not _flag_ok(probation_armed):
        return GATE, []
    if not confirm_ok(confirm):
        return CONFIRM, []
    if not gate_ok(park, speed_mkph, age_ms):
        return GATE, []
    return OK, [Action(0, b"\x01" + rgb.to_bytes(3, "big"), FILE_OP,
                       confirm_target=f"accent:{rgb:06x}"),
                Action(0, b"\x03", RESTART,
                       condition="accent-file-acked",
                       confirm_target=f"accent:{rgb:06x}")]


def effect_plan(effect):
    """0 off 1 snow 2 rain 3 meteor (MTools weather).  Ungated is
    upstream MTools behaviour (effects while driving); labelled
    as such, and the action is an abstract EFFECT plan, never
    diagnostic bytes.  It carries no brand/file/probation
    semantics -- accent ownership is accent_plan/AccentTools."""
    if not _is_int(effect) or effect not in (0, 1, 2, 3):
        return INVALID, []
    return OK, [Action(0, bytes([effect]), EFFECT,
                       handback=(effect == 0),
                       confirm_target=f"effect:{effect}")]


def restart_plan(park, speed_mkph, age_ms, confirm):
    if not confirm_ok(confirm):
        return CONFIRM, []
    if not gate_ok(park, speed_mkph, age_ms):
        return GATE, []
    return OK, [Action(0, b"\x03", RESTART)]


# ---- 267 MService (CBS read/reset, history) ---------------------------
CBS_OFFERED = (0x01, 0x02, 0x03, 0x06, 0x07, 0x0A, 0x0D, 0x11, 0x64, 0x23)
CBS_MODULES = (ECU_KOMBI, ECU_DME_R, ECU_DSC)  # upstream read order
# 22 F150 index -> (ecu, family, CBS version), CalgonDD cbs.h
# cbs_families (T_GRTB facts).  Version is derived from a captured
# F150 reply, never caller-asserted (Phase 12 D-H3).
CBS_FAMILIES = {
    0x0F1630: (ECU_KOMBI, 'KOMB25', 5),
    0x0F1634: (ECU_KOMBI, 'KOMB25', 5),
    0x0F1638: (ECU_KOMBI, 'KOMB25', 5),
    0x0F163C: (ECU_KOMBI, 'KOMB25', 5),
    0x0F1C30: (ECU_KOMBI, 'KOMB25', 5),
    0x0F2440: (ECU_KOMBI, 'KOMB25', 5),
    0x0F2450: (ECU_KOMBI, 'KOMB25', 5),
    0x0F1636: (ECU_KOMBI, 'KOMBRDCT', 6),
    0x0F163A: (ECU_KOMBI, 'KOMBRDCT', 6),
    0x0F1160: (ECU_KOMBI, 'KOMB01', 5),
    0x0F2070: (ECU_KOMBI, 'KOMB01', 5),
    0x0F2080: (ECU_KOMBI, 'KOMB01', 5),
    0x0F25E0: (ECU_KOMBI, 'KOMB01', 5),
    0x0F2270: (ECU_KOMBI, 'KOMB_G11', 6),
    0x0F2280: (ECU_KOMBI, 'KOMB_G11', 6),
    0x0F2360: (ECU_KOMBI, 'KOMB_G11', 6),
    0x0F24C0: (ECU_KOMBI, 'KOMB_G11', 6),
    0x0F2540: (ECU_KOMBI, 'KOMB_G11', 6),
    0x0F28A0: (ECU_KOMBI, 'KOMBSP18', 6),
    0x0F1810: (ECU_DME_R, 'MEVD1724', 5),
    0x0F1910: (ECU_DME_R, 'MEVD172Y', 0),
    0x0F13F0: (ECU_DME_R, 'MEVD172', 0),
    0x0F1EA0: (ECU_DME_R, 'S55', 5),
    0x0F1A10: (ECU_DME_R, 'S63TU_R0', 0),
    0x0F1A20: (ECU_DME_R, 'N63TU_R0', 0),
    0x0F1D20: (ECU_DME_R, 'DME_BX8', 5),
    0x0F1D22: (ECU_DME_R, 'DME_BX8', 5),
    0x0F1D26: (ECU_DME_R, 'DME_BX8', 5),
    0x0F2422: (ECU_DME_R, 'DME8FF_R', 6),
    0x0F2424: (ECU_DME_R, 'DME8FF_R', 6),
    0x0F2426: (ECU_DME_R, 'DME8FF_R', 6),
    0x0F2429: (ECU_DME_R, 'DME8FF_R', 6),
    0x0F26B4: (ECU_DME_R, 'DME8FF_R', 6),
    0x0F2428: (ECU_DME_R, 'DME8FF_R', 6),
    0x0F242A: (ECU_DME_R, 'DME8FF_R', 6),
    0x0F242C: (ECU_DME_R, 'DME8FF_R', 6),
    0x0F242E: (ECU_DME_R, 'DME8FF_R', 6),
    0x0F25A0: (ECU_DME_R, 'DME8FF_R', 6),
    0x0F25A2: (ECU_DME_R, 'DME8FF_R', 6),
    0x0F26E0: (ECU_DME_R, 'DME8FF_R', 6),
    0x0F1620: (ECU_DSC, 'DSC_25', 5),
    0x0F1860: (ECU_DSC, 'DSC_25', 5),
    0x0F1F30: (ECU_DSC, 'DSC_25', 5),
    0x0F18F0: (ECU_DSC, 'DSC_25', 5),
    0x0F1BD0: (ECU_DSC, 'DSC_10', 0),
    0x0F1970: (ECU_DSC, 'DSC_I1', 6),
    0x0F1C50: (ECU_DSC, 'DSC_I1', 6),
    0x0F2100: (ECU_DSC, 'DSC_G11', 6),
    0x0F2850: (ECU_DSC, 'DSC_G30N', 0),
}
# This F90's families (registry SGBDs): every owner is CBS 6.
# A version-5 or foreign-family reply is a profile mismatch and
# fails closed -- version-5 reset bytes are unrepresentable here.
CBS_F90_FAMILY = {ECU_KOMBI: "KOMB_G11", ECU_DME_R: "DME8FF_R",
                   ECU_DSC: "DSC_G11"}
CBS_POLL_TRIES = 10       # upstream CBS_POLL_TRIES, 1 s apart
CBS_POLL_MS = 1000


def cbs_owner(item):
    # Phase 19 D19-08: True == 1 aliased the oil item and
    # returned the DME; only a real int item names an owner,
    # everything else is the cluster default like other items.
    if not _is_int(item):
        return ECU_KOMBI
    return ECU_DME_R if item in (0x01, 0x0D) else \
        ECU_DSC if item in (0x02, 0x06) else ECU_KOMBI


def cbs_family_from_f150(ecu, reply):
    """Bind a 22 F150 reply to its source ECU and family.
    Returns dict(ecu,index,family,version,f90) or None for
    malformed/unknown/wrong-ECU replies.  A cluster-shaped reply
    labelled as the DME therefore proves nothing."""
    if not _is_int(ecu) or ecu not in CBS_MODULES \
            or not isinstance(reply, (bytes, bytearray)) \
            or len(reply) != 6 or bytes(reply[:3]) != b"\x62\xf1\x50":
        # Exact length (R6): trailing bytes are not an F150 reply.
        return None
    index = (reply[3] << 16) | (reply[4] << 8) | reply[5]
    fam = CBS_FAMILIES.get(index)
    if fam is None or fam[0] != ecu:
        return None
    return {"ecu": ecu, "index": index, "family": fam[1],
             "version": fam[2],
             "f90": CBS_F90_FAMILY.get(ecu) == fam[1]}


def cbs_parse_item(raw):
    """One 12-byte CBS item -> (id, value, unit, status, count, avail,
    month, year) or None. Layout: CalgonDD cbs.h."""
    if not isinstance(raw, (bytes, bytearray)) or len(raw) != 12:
        return None
    month, year = raw[7] & 0x0F, raw[8] & 0x3F
    return (raw[0], (raw[1] << 8) | raw[2], raw[3] & 0x0F, raw[3] >> 4,
            raw[4] & 0x1F, raw[5], month if 1 <= month <= 12 else 0,
            2000 + year if year != 0x3F else 0)


def cbs_parse_list(reply):
    """62 10 01 + whole 12-byte items -> {id: item tuple}.
    A ragged tail is ignored (upstream cbs_parse); duplicate ids
    with conflicting values fail closed (None)."""
    if not isinstance(reply, (bytes, bytearray)) \
            or len(reply) < 3 or bytes(reply[:3]) != b"\x62\x10\x01":
        return None
    out = {}
    for off in range(3, len(reply) - 11, 12):
        item = cbs_parse_item(bytes(reply[off:off + 12]))
        if item is None:
            return None
        if item[0] in out and out[item[0]] != item:
            return None
        out[item[0]] = item
    return out


def _cbs_reset_bytes(item):
    """CBS 6 default reset (only version representable on F90)."""
    return bytes([0x2E, 0x10, 0x01, 0x01, item, 0x64, 0x1F, 0x80,
                  0x00, 0x0F, 0xFF, 0x0F, 0x3F, 0xFF, 0x00])


def cbs_reset_plan(item, version, park, speed_mkph, age_ms, confirm,
                   before_saved):
    """Legacy standalone plan: REFUSED.  A caller-asserted version
    + before_saved boolean is not provenance (Phase 12 D-H3);
    use CbsSequence, which derives version from F150, reads every
    module, selects the poll module (owner else cluster), saves
    all replies, and only then emits the reset.  Validation/gate
    statuses are preserved so callers fail closed, never send."""
    if not _is_int(item) or not _is_int(version) \
            or item not in CBS_OFFERED or version != 6:
        return INVALID, []   # F90 owners are CBS 6; 5 unrepresentable
    if not confirm_ok(confirm):
        return CONFIRM, []
    if not gate_ok(park, speed_mkph, age_ms) or not _flag_ok(before_saved):
        return GATE, []
    return UNRESOLVED, []    # sequence evidence required


def cbs_reset_took(before, after):
    """before/after cbs_parse_item tuples for an OFFERED item
    (same id, plausible ranges).  Unknown items never "took"."""
    for t in (before, after):
        if not isinstance(t, (tuple, list)) or len(t) != 8 \
                or not all(_is_int(v) for v in t) \
                or t[0] not in CBS_OFFERED \
                or not 0 <= t[5] <= 100 or not 0 <= t[4] <= 31 \
                or not 0 <= t[1] <= 0xFFFF:
            return 0
    if before[0] != after[0]:
        return 0
    # Took requires a CHANGE (Phase 17 D17-03, MDeck stricter
    # than upstream CalgonDD cbs.h cbs_reset_took, whose bare
    # after.avail==0x64 claimed took when the item was already
    # at 100% before the reset): avail rises TO 100 from below,
    # or count/value increase.  Count wrap 31->0 with avail
    # already 100 and no value rise is indistinguishable from
    # no-change, so it fails closed (not took), never guessed.
    return 1 if ((after[5] == 0x64 and before[5] < 0x64)
                 or after[4] > before[4]
                 or after[1] > before[1]) else 0


def cbs_twin_unverified(item):
    """Oil/NOx items route to DME 0x12 only (upstream single-DME
    assumption); whether 0x13 mirrors CBS on twin-DME S63 is
    unverified -- callers must label it, never assume."""
    return item in (0x01, 0x0D)


def cbs_refusal_plan(item, cluster_version=None):
    """22 10 02 at the CLUSTER 0x60, CBS 6 clusters only."""
    if not _is_int(item) or item not in CBS_OFFERED:
        return INVALID, []
    if type(cluster_version) is not int or cluster_version != 6:
        return GATE, []
    return OK, [Action(ECU_KOMBI, b"\x22\x10\x02")]


def cbs_before_plan(item):
    """Read-list plan for the owner; CbsSequence reads all three
    modules and may poll the cluster fallback instead."""
    if not _is_int(item) or item not in CBS_OFFERED:
        return INVALID, []
    return OK, [Action(cbs_owner(item), b"\x22\x10\x01")]


class CbsSequence:
    """Evidence-bound CBS reset (upstream do_cbs_reset sequence).

    States: idle -> reading (F150 + 22 10 01 per module, source-
    bound) -> await-save (all replies saved, exact blob evidence)
    -> reset-sent -> polling (bounded, poll module) / refusal-read
    -> cluster-relist -> done | refused | unresolved.
    The reset is emitted only after: ALL THREE modules (cluster
    0x60, DME 0x12, DSC 0x29) listed with this F90's CBS 6 F150
    families (Phase 13 D-M6: a non-owner DSC NRC/absent reply
    refuses -- "all-module reads saved" must be literally true),
    item seen in the poll module (owner, else cluster fallback),
    before-state from that poll module, all module replies saved,
    fresh gate and a confirm naming the item.  A malformed
    cluster relist lands in unresolved with the outcome already
    known; retry_relist() (bounded) or finish_unresolved()
    (terminal-with-outcome) recovers -- begin() never wedges.  DSC version-5 22 F101 pre-read is
    unrepresentable on this F90 (DSC_G11 is CBS 6; a v5 reply
    fails closed as a profile mismatch).  A possibly-delivered
    reset is never retransmitted."""

    def __init__(self):
        self.state = "idle"
        self.item = None
        self.owner = None
        self.poll_ecu = None
        self.before = None
        self.modules = {}      # ecu -> family/list/raw evidence
        self._read_queue = []
        self._expected = None    # (ecu, request bytes)
        self._polls = 0
        self.outcome = None      # took|unchanged|refused|unresolved
        self.refusal_reason = None
        self._save_blob = None
        self._relist_retries = 0
        self.relist_failed = False

    @property
    def unresolved(self):
        return self.state in ("reset-sent", "polling",
                              "refusal-read", "cluster-relist",
                              "unresolved")

    def _emit(self, ecu, data, confirm_target=""):
        self._expected = (ecu, data)
        return Action(ecu, data, confirm_target=confirm_target)

    def begin(self, item, park, speed_mkph, age_ms, confirm):
        if self.state not in ("idle", "done", "refused"):
            return UNRESOLVED, self.state, []
        if not _is_int(item) or item not in CBS_OFFERED:
            return INVALID, self.state, []
        if not confirm_named(confirm, f"cbs-reset:{item:02x}"):
            # Named confirm only (R6): bare 1/True no longer begins
            # even the read phase.
            return CONFIRM, self.state, []
        if not gate_ok(park, speed_mkph, age_ms):
            return GATE, self.state, []
        self.__init__()
        self.item, self.owner = item, cbs_owner(item)
        self.state = "reading"
        self._read_queue = [(ecu, b"\x22\xf1\x50")
                            for ecu in CBS_MODULES]
        ecu, req = self._read_queue.pop(0)
        return OK, self.state, [self._emit(ecu, req)]

    def _next_read(self):
        if self._read_queue:
            ecu, req = self._read_queue.pop(0)
            return OK, self.state, [self._emit(ecu, req)]
        return self._reads_complete()

    def _reads_complete(self):
        owner = self.modules.get(self.owner, {})
        cluster = self.modules.get(ECU_KOMBI, {})
        # Phase 13 D-M6: every module's evidence is required,
        # owner or not -- the save blob must contain a real
        # F150 index + raw list for cluster, DME and DSC alike.
        for ecu in CBS_MODULES:
            mod = self.modules.get(ecu, {})
            fam = mod.get("family")
            if not fam or not fam["f90"] or fam["version"] != 6 \
                    or not mod.get("listed") or not mod.get("raw"):
                self.state, self.outcome = "refused", "refused"
                self.refusal_reason = (
                    f"CBS module 0x{ecu:02X} evidence absent/"
                    "non-F90/unlisted; all-module reads required, "
                    "reset refused")
                return UNRESOLVED, self.state, []
        if self.item in owner.get("items", {}):
            self.poll_ecu = self.owner
        elif self.item in cluster.get("items", {}):
            self.poll_ecu = ECU_KOMBI   # upstream cluster fallback
        else:
            self.state, self.outcome = "refused", "refused"
            return UNRESOLVED, self.state, []
        self.before = self.modules[self.poll_ecu]["items"][self.item]
        lines = []
        for ecu in CBS_MODULES:
            mod = self.modules.get(ecu, {})
            fam = mod.get("family") or {}
            raw = mod.get("raw") or b""
            lines.append(f"{ecu:02X} {fam.get('index', 0):06X} "
                         f"{raw.hex()}")
        self._save_blob = ("\n".join(lines) + "\n").encode()
        self.state = "await-save"
        self._expected = None
        return OK, self.state, [Action(
            0, b"cbs-before:" + self._save_blob, FILE_OP,
            confirm_target=f"cbs-reset:{self.item:02x}")]

    def reply(self, ecu, reply):
        """Feed the reply to the outstanding read/reset/poll step.
        Source ECU and request must match what was emitted."""
        if self._expected is None or ecu != self._expected[0]:
            return INVALID, self.state, []
        req = self._expected[1]
        self._expected = None
        if self.state == "reading":
            mod = self.modules.setdefault(ecu, {})
            if req == b"\x22\xf1\x50":
                fam = cbs_family_from_f150(ecu, reply)
                mod["family"] = fam
                mod["listed"] = False
                if fam is not None:
                    # Listed check follows F150, upstream order.
                    self._read_queue.insert(0, (ecu, b"\x22\x10\x01"))
                return self._next_read()
            items = cbs_parse_list(reply)
            mod["listed"] = items is not None
            mod["items"] = items or {}
            mod["raw"] = bytes(reply) if isinstance(
                reply, (bytes, bytearray)) else b""
            return self._next_read()
        if self.state == "reset-sent":
            if isinstance(reply, (bytes, bytearray)) \
                    and bytes(reply[:3]) == b"\x6e\x10\x01":
                return self._poll()
            if isinstance(reply, (bytes, bytearray)) \
                    and len(reply) == 3 and reply[:2] == b"\x7f\x2e" \
                    and reply[2] != 0x78:
                self.outcome = "refused"
                self.state = "refusal-read"
                return OK, self.state, [self._emit(
                    ECU_KOMBI, b"\x22\x10\x02")]
            # No-answer/malformed/pending: may have been delivered.
            self.outcome = "unresolved"
            return self._poll()
        if self.state == "polling":
            items = cbs_parse_list(reply)
            after = items.get(self.item) if items else None
            if after is not None and cbs_reset_took(self.before, after):
                self.outcome = "took"
                return self._cluster_relist()
            if self._polls < CBS_POLL_TRIES:
                return self._poll()
            if self.outcome != "unresolved":
                self.outcome = "unchanged"
            return self._cluster_relist()
        if self.state == "refusal-read":
            if isinstance(reply, (bytes, bytearray)) \
                    and len(reply) >= 4 \
                    and bytes(reply[:3]) == b"\x62\x10\x02":
                self.refusal_reason = reply[3]
            return self._cluster_relist()
        if self.state == "cluster-relist":
            items = cbs_parse_list(reply)
            if not items:
                # Phase 15 D-L4: a header-only list (62 10 01,
                # zero items) is not relist evidence; it lands
                # unresolved like a malformed relist, with the
                # bounded retry / finish_unresolved recovery.
                self.state = "unresolved"
                return UNRESOLVED, self.state, []
            if items is None:
                self.state = "unresolved"
                return UNRESOLVED, self.state, []
            self.state = "done" if self.outcome == "took" else \
                "refused" if self.outcome == "refused" else "done"
            return (OK if self.outcome == "took" else UNRESOLVED), \
                self.state, []
        return INVALID, self.state, []

    def _poll(self):
        self.state = "polling"
        self._polls += 1
        return OK, self.state, [self._emit(self.poll_ecu,
                                           b"\x22\x10\x01")]

    def _cluster_relist(self):
        self.state = "cluster-relist"
        return OK, self.state, [self._emit(ECU_KOMBI,
                                           b"\x22\x10\x01")]

    MAX_RELIST_RETRIES = 5

    def retry_relist(self):
        """Recovery from a malformed cluster relist (Phase 13
        D-M6): re-emit the cluster list read, bounded.  The
        reset outcome is already known and never changes here;
        exhausting retries ends terminal-with-outcome
        (relist_failed=True) instead of wedging begin()."""
        if self.state != "unresolved" \
                or self.outcome not in ("took", "unchanged",
                                        "refused"):
            return INVALID, self.state, []
        if self._relist_retries >= self.MAX_RELIST_RETRIES:
            return self.finish_unresolved()
        self._relist_retries += 1
        return self._cluster_relist()

    def finish_unresolved(self):
        """Terminal-with-outcome (Phase 13 D-M6): accept the
        known outcome without the cluster relist evidence,
        labelled relist_failed.  Only from unresolved with a
        known outcome; a fresh begin() is then allowed."""
        if self.state != "unresolved" \
                or self.outcome not in ("took", "unchanged",
                                        "refused"):
            return INVALID, self.state, []
        self.relist_failed = True
        self.state = "done"
        return (OK if self.outcome == "took" else UNRESOLVED), \
            self.state, []

    def evidence_saved(self, saved_blob, park, speed_mkph, age_ms,
                       confirm):
        """All-replies save evidence (exact blob read back) + fresh
        gate + confirm naming the item -> emit the reset once."""
        if self.state != "await-save":
            return INVALID, self.state, []
        if not isinstance(saved_blob, (bytes, bytearray)) \
                or bytes(saved_blob) != self._save_blob:
            return UNRESOLVED, self.state, []
        if not confirm_named(confirm, f"cbs-reset:{self.item:02x}"):
            return CONFIRM, self.state, []
        if not gate_ok(park, speed_mkph, age_ms):
            return GATE, self.state, []
        self.state = "reset-sent"
        self._polls = 0
        act = self._emit(self.owner, _cbs_reset_bytes(self.item),
                         confirm_target=f"cbs-reset:{self.item:02x}")
        act.unverified = cbs_twin_unverified(self.item)
        return OK, self.state, [act]

    def abandon(self):
        """Operator abandon (Phase 18), the bounded exit the
        sequence lacked outside the relist state: reading /
        await-save wedged begin() forever if evidence or the
        gate never arrived, and a post-reset abandon had no
        terminal shape at all (ClearFlow got abandon in
        Phase 14; CBS/history did not).

        Before the reset is emitted (reading/await-save) this
        is a clean refusal: no write was sent, outcome
        refused, begin() unwedged.  After the reset may have
        been delivered (reset-sent/polling/refusal-read/
        cluster-relist) abandon never retransmits and never
        upgrades the outcome: a known outcome
        (took/unchanged/refused) is retained terminally with
        relist_failed set (no relist evidence was obtained),
        an unknown outcome stays unresolved in a terminal
        done state so a fresh begin() -- which re-reads every
        module before any new reset -- is the recovery, never
        a blind resend of this reset.  Idle/terminal/
        unresolved (retry_relist/finish_unresolved own that
        state): INVALID, no actions."""
        if self.state in ("reading", "await-save"):
            self.state, self.outcome = "refused", "refused"
            self.refusal_reason = (
                "operator abandon before reset emitted; "
                "no CBS write sent")
            self._expected = None
            self._read_queue = []
            return UNRESOLVED, self.state, []
        if self.state in ("reset-sent", "polling",
                          "refusal-read", "cluster-relist"):
            if self.outcome not in ("took", "unchanged",
                                    "refused"):
                self.outcome = "unresolved"
            self.relist_failed = True
            self.state = "done"
            self._expected = None
            self._read_queue = []
            return UNRESOLVED, self.state, []
        return INVALID, self.state, []


# Service history (CalgonDD sh_request.h/mservice_worker.c):
# RoutineControl A081 add / A080 erase at HEAD UNIT 0x63, never
# KOMBI.  Stored record 19-byte head + 8/item, 1-13 items.
HISTORY_ECU = ECU_HU
HISTORY_HEAD_LEN = 19
HISTORY_ITEM_LEN = 8
HISTORY_MAX_ITEMS = 13
HISTORY_MIN_RECORD = HISTORY_HEAD_LEN + HISTORY_ITEM_LEN
HISTORY_MAX_RECORD = HISTORY_HEAD_LEN + HISTORY_MAX_ITEMS * HISTORY_ITEM_LEN
HISTORY_MAX_FILE = 4096       # upstream MAX_FILE
HISTORY_MAX_ENTRIES = 64      # upstream MAX_ENTRIES
# Only codes iDrive has been seen to name (sh_request.c); a new
# entry may use only these, without duplicates (sh_parse_codes).
HISTORY_KNOWN_CODES = frozenset((1, 4, 11, 16))


def _days_in_month(year, month):
    if month == 2:
        leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
        return 29 if leap else 28
    return 30 if month in (4, 6, 9, 11) else 31


def history_record_valid(record, new_entry=False):
    """Record validation.  Structural: length/count, real calendar
    date (31 Feb refused), year >= 2000 (new entry <= 2100 and
    a non-empty dealer, R6), dealer printable with
    nothing after the first NUL (sh_build_add C-string shape),
    statuses 1-3, item codes non-zero.  A NEW entry additionally
    requires known, non-duplicate item codes (sh_parse_codes);
    existing records with other codes remain readable/restorable."""
    if not isinstance(record, (bytes, bytearray)):
        return False
    record = bytes(record)
    n = len(record)
    if n < HISTORY_MIN_RECORD or n > HISTORY_MAX_RECORD \
            or (n - HISTORY_HEAD_LEN) % HISTORY_ITEM_LEN:
        return False
    count = (n - HISTORY_HEAD_LEN) // HISTORY_ITEM_LEN
    if record[18] != count:
        return False
    day, month = record[0], record[1]
    year = (record[2] << 8) | record[3]
    if not 1 <= month <= 12 or year < 2000 \
            or (new_entry and year > 2100) \
            or not 1 <= day <= _days_in_month(year, month) \
            or record[9] not in (0, 1) or record[17] not in (1, 2, 3):
        return False
    dealer = record[10:17]
    nul = dealer.find(b"\x00")
    if nul >= 0 and any(dealer[nul:]):
        return False   # bytes after NUL: not a C-string dealer
    if any(c and not 0x20 <= c <= 0x7E for c in dealer):
        return False
    if new_entry and not dealer.split(b"\x00")[0].strip():
        return False   # empty/all-NUL dealer is not a new entry (R6);
                       # existing records stay readable/restorable
    codes = []
    for i in range(count):
        item = record[HISTORY_HEAD_LEN + i * HISTORY_ITEM_LEN:
                      HISTORY_HEAD_LEN + (i + 1) * HISTORY_ITEM_LEN]
        if item[0] == 0 or item[1] not in (1, 2, 3):
            return False
        codes.append(item[0])
    if new_entry and (len(set(codes)) != len(codes)
                      or any(c not in HISTORY_KNOWN_CODES
                             for c in codes)):
        return False
    return True


def history_split(blob):
    """History blob -> [record bytes] or None if unreadable
    (upstream split: >4096, >64 entries, or a bad record)."""
    if not isinstance(blob, (bytes, bytearray)) \
            or len(blob) > HISTORY_MAX_FILE:
        return None
    blob = bytes(blob)
    out, at = [], 0
    while at < len(blob):
        if at + HISTORY_HEAD_LEN > len(blob):
            return None
        count = blob[at + 18]
        if not 1 <= count <= HISTORY_MAX_ITEMS:
            return None
        need = HISTORY_HEAD_LEN + count * HISTORY_ITEM_LEN
        rec = blob[at:at + need]
        if len(rec) != need or not history_record_valid(rec):
            return None
        out.append(rec)
        at += need
        if len(out) > HISTORY_MAX_ENTRIES:
            return None
    return out


def history_mine_flags(current, written):
    """Upstream mine_flags: entry i is MService-added if, counting
    identical entries from the top, its ordinal is below how often
    that exact record was written (written.bin)."""
    # Phase 19 D19-08: None/str containers crashed; malformed
    # input is None (no flags claim), callers pass split lists.
    if not isinstance(current, (list, tuple)) \
            or not isinstance(written, (list, tuple)) \
            or not all(isinstance(r, (bytes, bytearray))
                       for r in current) \
            or not all(isinstance(r, (bytes, bytearray))
                       for r in written):
        return None
    current = [bytes(r) for r in current]
    written = [bytes(r) for r in written]
    flags = []
    for i, rec in enumerate(current):
        before = sum(1 for r in current[:i] if r == rec)
        flags.append(before < sum(1 for r in written if r == rec))
    return flags


def history_parse_reply(reply, erase):
    """71 01 A0 80/81 status reply (sh_parse_add_reply shape).
    Returns status byte, or None for NRC/no-answer/malformed."""
    want = b"\x71\x01\xa0\x80" if erase else b"\x71\x01\xa0\x81"
    if not isinstance(reply, (bytes, bytearray)) \
            or len(reply) < 5 or bytes(reply[:4]) != want:
        return None
    return reply[4]


def history_plan(op, record, park, speed_mkph, age_ms, confirm,
                 backup_saved=False, preview=None):
    """Legacy standalone plan: REFUSED.  Upstream never sends a
    lone erase/add; HistoryChange drives copy -> marker -> lease
    -> rewrite (erase only if non-empty, re-add target) with the
    history file verified exactly after every step and restore /
    needs-restore on failure.  A backup_saved boolean and a
    preview are not that evidence (Phase 12 D-H1)."""
    record = bytes(record) if isinstance(record, (bytes, bytearray)) \
        else None
    if not _is_int(op) or op not in (0, 1) or record is None \
            or (op == 0 and not history_record_valid(record,
                                                    new_entry=True)) \
            or (op == 1 and record):
        return INVALID, []
    if not confirm_ok(confirm):
        return CONFIRM, []
    if not gate_ok(park, speed_mkph, age_ms) \
            or not _flag_ok(backup_saved):
        return GATE, []
    if op == 0 and (not isinstance(preview, (bytes, bytearray))
                    or bytes(preview) != record):
        return INVALID, []
    return UNRESOLVED, []    # HistoryChange sequence required


class HistoryChange:
    """Evidence-bound service-history change (upstream change()).

    begin_write/delete/restore validates current/written/copy
    blobs, ownership (delete: mine only) and target construction,
    then emits file-op steps: save copy (exact current blob read
    back as evidence), write job marker (copy name + expected
    target + added entry, exact evidence), take lease (token
    evidence), then rewrite one diagnostic step at a time --
    erase only if current non-empty, re-add every target entry --
    each step requiring the 71 01 A0 80/81 reply AND the history
    file becoming exactly the expected intermediate blob.  Final
    file must equal target exactly.  Failure with file changed
    rewrites the old history; failure there ends needs-restore
    naming the copy, marker retained.  There is no standalone
    erase: an empty target is reachable only via restore of an
    empty copy through this sequence."""

    def __init__(self):
        self.state = "idle"
        self.outcome = None  # ok|unchanged|restored|needs-restore
        self.copy_name = None
        self._old = self._target = self._add = None
        self._written = b""
        self._steps = []     # [(erase, record_or_None, want_blob)]
        self._step_index = 0
        self._restoring = False
        self._marker = None
        self._rewrite_current = None

    @property
    def unresolved(self):
        return self.state not in ("idle", "done")

    def _begin(self, old, target, add, written, copy_name,
               park, speed_mkph, age_ms, confirm, target_name):
        if self.state not in ("idle", "done"):
            return UNRESOLVED, self.state, []
        if not isinstance(copy_name, str) or not copy_name \
                or "/" in copy_name or len(copy_name) >= 40 \
                or copy_name in (".", "..") or "\\" in copy_name \
                or any(ord(c) < 0x20 or ord(c) == 0x7F
                       for c in copy_name):
            # Phase 15 D-L4: the future file worker inherits
            # this name; traversal/control shapes refuse here.
            return INVALID, self.state, []
        if not confirm_named(confirm, target_name):
            return CONFIRM, self.state, []
        if not gate_ok(park, speed_mkph, age_ms):
            return GATE, self.state, []
        if len(target) >= HISTORY_MAX_FILE:
            return INVALID, self.state, []
        entries = history_split(target)
        if entries is None or len(entries) > HISTORY_MAX_ENTRIES:
            # R1: a >64-entry target (write onto a full history,
            # restore merge) is refused HERE, at begin, with a
            # status -- never accepted then crashed in
            # evidence_lease/_rewrite_steps.
            return INVALID, self.state, []
        self.__init__()
        self._old, self._target, self._add = old, target, add
        self._written = written
        self.copy_name = copy_name
        self._marker = {"copy": copy_name, "expect": target,
                         "add": add or b""}
        self.state = "await-copy"
        return OK, self.state, [Action(
            0, b"history-copy:" + copy_name.encode() + b":" + old,
            FILE_OP, confirm_target=target_name)]

    def begin_write(self, current, written, new_record, copy_name,
                    park, speed_mkph, age_ms, confirm):
        cur = history_split(current)
        wr = history_split(written)
        if cur is None or wr is None or not history_record_valid(
                new_record, new_entry=True):
            return INVALID, self.state, []
        target = bytes(new_record) + bytes(current)
        return self._begin(bytes(current), target, bytes(new_record),
                           bytes(written), copy_name, park,
                           speed_mkph, age_ms, confirm,
                           "history:write")

    def begin_delete(self, current, written, index, expected,
                     copy_name, park, speed_mkph, age_ms, confirm):
        cur = history_split(current)
        wr = history_split(written)
        if cur is None or wr is None or not _is_int(index) \
                or not 0 <= index < len(cur) \
                or cur[index] != bytes(expected or b""):
            return INVALID, self.state, []
        if not history_mine_flags(cur, wr)[index]:
            return OWNER, self.state, []  # not added by MService
        target = b"".join(r for i, r in enumerate(cur) if i != index)
        return self._begin(bytes(current), target, None,
                           bytes(written), copy_name, park,
                           speed_mkph, age_ms, confirm,
                           "history:delete")

    def begin_restore(self, current, written, copy_blob, copy_name,
                      park, speed_mkph, age_ms, confirm):
        cur = history_split(current)
        wr = history_split(written)
        cp = history_split(copy_blob)
        if cur is None or wr is None or cp is None:
            return INVALID, self.state, []
        # Keep non-mine current entries the copy lacks (upstream).
        mine = history_mine_flags(cur, wr)
        used = [False] * len(cp)
        target = bytes(copy_blob)
        for i, rec in enumerate(cur):
            if mine[i]:
                continue
            found = False
            for j, crec in enumerate(cp):
                if not used[j] and crec == rec:
                    used[j] = found = True
                    break
            if not found:
                target += rec
        return self._begin(bytes(current), target, None,
                           bytes(written), copy_name, park,
                           speed_mkph, age_ms, confirm,
                           "history:restore")

    def evidence_copy(self, copy_blob):
        if self.state != "await-copy":
            return INVALID, self.state, []
        if not isinstance(copy_blob, (bytes, bytearray)) \
                or bytes(copy_blob) != self._old:
            return UNRESOLVED, self.state, []
        self.state = "await-marker"
        return OK, self.state, [Action(
            0, b"history-marker:" + self.copy_name.encode(),
            FILE_OP)]

    def evidence_marker(self, marker):
        if self.state != "await-marker":
            return INVALID, self.state, []
        if not isinstance(marker, dict) \
                or set(marker) != {"copy", "expect", "add"} \
                or not isinstance(marker.get("copy"), str) \
                or not isinstance(marker.get("expect"),
                                  (bytes, bytearray)) \
                or not isinstance(marker.get("add"),
                                  (bytes, bytearray)) \
                or marker["copy"] != self._marker["copy"] \
                or bytes(marker["expect"]) != self._marker["expect"] \
                or bytes(marker["add"]) != self._marker["add"]:
            # Exact-content evidence, type-strict (R6).  This is
            # evidence-shaped, not proof a file worker wrote it;
            # that provenance is the runner's (see fix2 doc).
            return UNRESOLVED, self.state, []
        self.state = "await-lease"
        return OK, self.state, []

    def evidence_lease(self, lease_held, foreground):
        """Lease + foreground binding before any diagnostic step;
        hand-back/restore steps below are never gated by gate
        witnesses, but the sequence itself runs under the lease."""
        if self.state != "await-lease":
            return INVALID, self.state, []
        if lease_held is not True or foreground is not True:
            self.state, self.outcome = "done", "unchanged"
            return UNRESOLVED, self.state, []
        return self._start_rewrite(self._target, restoring=False,
                                   current_blob=self._old)

    def _rewrite_steps(self, target, current_blob):
        records = history_split(target)
        if records is None or not isinstance(
                current_blob, (bytes, bytearray)):
            # Unknown current file is never treated as empty
            # (Phase 14 D-M3): caller terminates needs-restore
            # instead of re-adding records without an erase.
            return None   # total function (R1): caller terminates
        steps, want = [], b""
        # Erase only if the file is currently non-empty (upstream
        # rewrite()); an empty current goes straight to re-add.
        if current_blob:
            steps.append((True, None, b""))
        for rec in records:
            want += rec
            steps.append((False, rec, want))
        return steps

    def _start_rewrite(self, target, restoring, current_blob):
        self._restoring = restoring
        self._rewrite_current = current_blob
        self._steps = self._rewrite_steps(target, current_blob)
        if self._steps is None:
            self.state, self.outcome = "done", "needs-restore"
            return UNRESOLVED, self.state, []
        self._step_index = 0
        self.state = "rewriting"
        if not self._steps:
            return self._finish(current_blob)
        return self._emit_step()

    def _emit_step(self):
        erase, rec, _want = self._steps[self._step_index]
        data = b"\x31\x01\xa0\x80" if erase else \
            b"\x31\x01\xa0\x81" + rec
        return OK, self.state, [Action(
            HISTORY_ECU, data, handback=self._restoring,
            confirm_target="history:restore" if self._restoring
            else "history:change")]

    def step_reply(self, reply, file_blob, current_before=None):
        """One rewrite step: reply status + file exactly as
        expected.  There is no erase skip (R6): an erase step is
        emitted only when the sequence itself knows the current
        file is non-empty, so reply=None / a caller claim that
        current_before was empty can never skip it.  A supplied
        current_before must match the tracked blob exactly."""
        if self.state != "rewriting":
            return INVALID, self.state, []
        erase, _rec, want = self._steps[self._step_index]
        if current_before is not None and (
                not isinstance(current_before, (bytes, bytearray))
                or bytes(current_before) != self._rewrite_current):
            return self._fail(file_blob)
        if history_parse_reply(reply, erase) is None:
            return self._fail(file_blob)
        if not isinstance(file_blob, (bytes, bytearray)) \
                or bytes(file_blob) != want:
            return self._fail(file_blob)
        self._step_index += 1
        if self._step_index < len(self._steps):
            return self._emit_step()
        return self._finish(file_blob)

    def _finish(self, file_blob):
        target = self._old if self._restoring else self._target
        if not isinstance(file_blob, (bytes, bytearray)):
            # Unknown file state (D-M3): needs-restore, no crash.
            self.state, self.outcome = "done", "needs-restore"
            return UNRESOLVED, self.state, []
        if bytes(file_blob) != target:
            return self._fail(file_blob)
        self.state = "done"
        if self._restoring:
            self.outcome = "restored"
            return UNRESOLVED, self.state, [Action(
                0, b"history-marker-remove", FILE_OP, handback=True)]
        self.outcome = "ok"
        acts = []
        if self._add:
            acts.append(Action(0, b"history-written-append:"
                               + self._add, FILE_OP))
        acts.append(Action(0, b"history-marker-remove", FILE_OP))
        return OK, self.state, acts

    def _fail(self, file_blob):
        if not isinstance(file_blob, (bytes, bytearray)):
            # Current file unknown (could not be read back after
            # a failed step): a restore rewrite built on a
            # guessed-empty current would re-add the old records
            # on top of whatever is actually there, with no
            # erase (Phase 14 D-M3).  Needs-restore instead:
            # copy named by copy_name, marker retained (no
            # marker-remove emitted), nothing rewritten blind.
            self.state, self.outcome = "done", "needs-restore"
            return UNRESOLVED, self.state, []
        if bytes(file_blob) == self._old:
            self.state, self.outcome = "done", "unchanged"
            return UNRESOLVED, self.state, [Action(
                0, b"history-marker-remove", FILE_OP, handback=True)]
        if not self._restoring and history_split(self._old) is not None:
            return self._start_rewrite(self._old, restoring=True,
                                       current_blob=file_blob)
        self.state, self.outcome = "done", "needs-restore"
        return UNRESOLVED, self.state, []

    def abandon(self, file_blob=None):
        """Operator abandon (Phase 18), the bounded exit the
        sequence lacked: await-copy/await-marker/await-lease
        wedged every later begin_* if evidence never arrived,
        and a mid-rewrite abandon had no terminal shape.

        Before any diagnostic step (await-copy/marker/lease)
        nothing was rewritten: outcome unchanged, begin
        unwedged, and the job marker is removed as a
        hand-back file op iff it may have been written
        (await-marker/await-lease; await-copy has emitted no
        marker step yet).  Mid-rewrite, abandon is judged
        exactly like a failed step against the caller-supplied
        current file blob: file still exactly the old blob =
        unchanged + marker-remove; a known changed file on a
        forward rewrite starts the restore rewrite; unknown
        file (the default) or abandon during the restore
        itself ends needs-restore with the marker retained
        and the copy named by copy_name -- never a rewrite
        built on a guessed current file.  Idle/done:
        INVALID, no actions."""
        if self.state == "await-copy":
            self.state, self.outcome = "done", "unchanged"
            return UNRESOLVED, self.state, []
        if self.state in ("await-marker", "await-lease"):
            self.state, self.outcome = "done", "unchanged"
            return UNRESOLVED, self.state, [Action(
                0, b"history-marker-remove", FILE_OP,
                handback=True)]
        if self.state == "rewriting":
            return self._fail(file_blob)
        return INVALID, self.state, []

# ---- 268 Save Diagnostics ---------------------------------------------
def savediag_plan(free_bytes, existing, section_sizes):
    """Upstream caps: 3 MiB snapshot, 100 MiB free floor, <=5 kept.
    Returns (status, delete_oldest, budget, used, stopped_full)."""
    cap, floor = 3072 * 1024, 102400 * 1024
    if not _is_int(free_bytes) or not _is_int(existing) \
            or not isinstance(section_sizes, (list, tuple)) \
            or free_bytes < 0 or existing < 0 or existing > 64 \
            or any(not _is_int(s) or s < 0 for s in section_sizes):
        # existing > 64 is not a plausible snapshot count (rotation
        # keeps 5); refusing beats planning to delete 96 snapshots
        # on a corrupt count (Phase 12 D-L4, host sanity bound).
        return INVALID, 0, 0, 0, 0
    if free_bytes < floor:
        return GATE, 0, 0, 0, 0
    budget = cap - 1024
    used, stopped = 0, 0
    for s in section_sizes:
        if s > budget - used:   # subtraction form: no overflow
            stopped = 1
            break
        used += s
    delete = max(0, existing - 4)
    return OK, delete, budget, used, stopped


def fnv1a(data):
    # Phase 19 D19-08: str/None crashed mid-hash; malformed
    # input is None, never a hash of something else.
    if not isinstance(data, (bytes, bytearray)):
        return None
    h = 2166136261
    for b in data:
        h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    return h


# ---- 269 Sport / xDrive -----------------------------------------------
def sport_channel(did, raw):
    """Only 4205/586F decode; every other DID passes raw flagged
    unverified (no invented scalings). Returns (verified, value)."""
    if not _is_int(did) or not _is_int(raw):
        return (0, raw)
    if did == 0x4205:
        v = decode_4205_milli_kpa(raw)
        return (1, v) if v != UNKNOWN else (0, raw)
    if did == 0x586F:
        v = decode_586f_milli_bar(raw)
        return (1, v) if v != UNKNOWN else (0, raw)
    return (0, raw)


# DSC identity gate (Phase 17 D17-02).  Two upstreams disagree:
# OwlDrive xdrive_g30.c is capability-based (22 DBE1 reply
# authorises the write, G30 dev car); iDriveDeck
# dsc_control_table.h / COMPATIBILITY.md allowlists the WRITE
# to F150 indices 0F1860/0F2510/0F2850 (verified_write=1) and
# treats DSC_G11 0F2100 -- THIS F90's DSC -- as status-only
# (verified_write=0, "switching remains unavailable").
# MDeck follows the stricter upstream: a DBE1-shaped reply
# alone never authorises a write.  Write requires an F150
# identity (22 F150 from DSC 0x29) in the verified-write
# allowlist.  DSC_G11/unknown/absent identity = status-only,
# fail closed; there is NO caller bypass flag -- enabling
# DSC_G11 needs car capture evidence + a deliberate
# the maintainer-approved first-write change here, not a runtime switch.
# Table: iDriveDeck dsc_control_table.h rows verbatim
# (index -> SGBD, chassis, verified_write).
XDRIVE_DSC_TABLE = {
    0x0F1060: ("DSC_01", "F01", 0),
    0x0F1620: ("DSC_25", "F25", 0),
    0x0F1860: ("DSC_25", "F20", 1),
    0x0F18F0: ("DSC_25", "F10", 0),
    0x0F1F30: ("DSC_25", "F80", 0),
    0x0F1C50: ("DSC_I1", "F56", 0),
    0x0F1BD0: ("DSC_10", "F10", 0),
    0x0F2100: ("DSC_G11", "G11", 0),   # this F90: status-only
    0x0F2CE0: ("IB_G2X", "G26BEV", 0),
    0x0F2510: ("DSC_G20", "G20", 1),
    0x0F2850: ("DSC_G30N", "G30", 1),
}
XDRIVE_WRITE_INDICES = frozenset(
    i for i, r in XDRIVE_DSC_TABLE.items() if r[2])


def xdrive_identity_from_f150(ecu, reply):
    """Bind a 22 F150 reply to DSC 0x29 identity.  Returns
    dict(ecu,index,sgbd,chassis,known,verified_write) for a
    well-formed reply from the DSC (unknown index: known
    False, verified_write False = status-only), or None for
    malformed/wrong-ECU replies.  Exact length only."""
    if not _is_int(ecu) or ecu != ECU_DSC \
            or not isinstance(reply, (bytes, bytearray)) \
            or len(reply) != 6 or bytes(reply[:3]) != b"\x62\xf1\x50":
        return None
    index = (reply[3] << 16) | (reply[4] << 8) | reply[5]
    row = XDRIVE_DSC_TABLE.get(index)
    return {"ecu": ecu, "index": index,
            "sgbd": row[0] if row else None,
            "chassis": row[1] if row else None,
            "known": row is not None,
            "verified_write": bool(row and row[2])}


def xdrive_identity_action():
    """Canonical DSC identity read 22 F150 to 0x29 (D17-02)."""
    return Action(ECU_DSC, b"\x22\xf1\x50")


def xdrive_read_action():
    """Canonical capability/read-back 22 DBE1 to DSC 0x29 (D-H1)."""
    return Action(ECU_DSC, b"\x22\xdb\xe1")


def xdrive_write_action(target):
    """Canonical write 2E DBE1 <0 RWD|1 AWD> to DSC 0x29 (D-H1).
    Adapters (writeops.XDrive) build through this, never a local
    byte table."""
    if not _is_int(target) or target not in (0, 1):
        raise ValueError("xDrive target must be int 0/1")
    return Action(ECU_DSC, bytes([0x2E, 0xDB, 0xE1, target]),
                  unverified=True,   # DSC_G11 mechanism unproven
                  confirm_target=f"xdrive:{target}")


@dataclass
class XDrive:
    """DSC 0x29 DBE1 longitudinal-torque-distribution switch:
    F150 identity first (write allowlist only, D17-02 --
    DSC_G11 0F2100 on this F90 is status-only, write refused
    fail-closed), capability read 22 DBE1, confirm +
    Park/speed-0, write 2E DBE1 <0 RWD|1 AWD>, NRC 0x21 busy
    retry (bounded 6), read-back confirmation.  AWD restore
    hand-back always supersedes a pending WRITE (wrote=1);
    a verify-only pending state (capability == target, only
    the 22 DBE1 status read emitted, wrote=0) is NOT a write
    to hand back, so restore there -- like restore with
    nothing pending -- is itself a fresh write and needs the
    same identity evidence (RD17-01; auto-restore next
    ignition is the status-only hand-back).  Status reads
    stay available on any DSC."""
    state: int = 0    # 0 idle 1 capability 2 write-sent 3 readback 4 done
    target: int = 1
    tries: int = 0
    polls: int = 0
    dsc_index: int = None   # F150 index bound at start/identity
    wrote: int = 0    # 1 only once a 2E DBE1 write was emitted
    # (RD17-01: state 3 alone cannot distinguish write
    # read-back from verify-only status read)
    MAX_POLLS = 8     # 8 x 250 ms = 2 s read-back deadline (upstream)

    def status_plan(self):
        # Identity (22 F150) first, then capability; A155 split
        # scaling is UNVERIFIED (car-verify), labelled, never
        # decoded here.  Status-only on DSC_G11: these reads
        # are the whole feature on this F90 (D17-02).
        return OK, [xdrive_identity_action(), xdrive_read_action(),
                    Action(ECU_DSC, b"\x22\xa1\x55",
                           unverified=True)]

    def start(self, target, capability, park, speed_mkph, age_ms,
              confirm, dsc_index=None):
        """capability: current DBE1 value 0/1, -1 absent/refused.
        dsc_index: F150 index parsed from a DSC 22 F150 reply
        (xdrive_identity_from_f150; adapter binds the reply,
        canonical layer judges the index).  A write (capability
        != target) requires dsc_index in XDRIVE_WRITE_INDICES;
        DSC_G11 0F2100 / unknown / None = status-only, GATE
        refusal, no write emitted (D17-02).  Capability ==
        target is a status verify read, allowed on any DSC.
        A pending write/read-back (state 2/3) can never be
        overwritten by a second start (Phase 11 M3)."""
        if not _is_int(target) or not _is_int(capability) \
                or target not in (0, 1) or capability not in (0, 1, -1) \
                or (dsc_index is not None and not _is_int(dsc_index)):
            return INVALID, self.state, [], 0
        if self.state in (2, 3):
            return UNRESOLVED, self.state, [], 0
        if capability == -1:
            return UNRESOLVED, self.state, [], 0
        # Confirm + gate first, even when capability already
        # equals target: an ungated verify must not wedge a real
        # switch in pending read-back (Phase 12 D-M4).
        if not confirm_ok(confirm):
            return CONFIRM, self.state, [], 0
        if not gate_ok(park, speed_mkph, age_ms):
            return GATE, self.state, [], 0
        if capability == target:
            # Cached capability is not proof: verify by read-back
            # instead of claiming the mode.  Read-only, so the
            # identity gate does not block it (status-only DSC
            # still gets status); identity is bound for restore.
            self.target, self.polls, self.state = target, 0, 3
            self.wrote = 0   # verify-only: no write to hand back
            if dsc_index is not None:
                self.dsc_index = dsc_index
            return OK, 3, [xdrive_read_action()], 0
        if dsc_index not in XDRIVE_WRITE_INDICES:
            # D17-02 fail closed: DBE1 capability alone (OwlDrive
            # rule) does not authorise writing to a DSC neither
            # upstream verified -- DSC_G11 included.
            return GATE, self.state, [], 0
        self.dsc_index = dsc_index
        self.target, self.tries, self.polls, self.state = target, 1, 0, 2
        self.wrote = 1
        return OK, 2, [xdrive_write_action(target)], 0

    def reply(self, code, readback=-1):
        """code 0 positive 1 NRC21 2 other-NRC 3 no-answer.
        In readback state code ignored, readback 0/1/-1 judged;
        any other readback value is unknown and polls bounded."""
        if not _is_int(code):
            code = 3
        if not _is_int(readback) or readback not in (0, 1, -1):
            readback = -1
        if self.state == 2:
            if code == 1 and self.tries < 6:
                self.tries += 1
                return OK, 2, [xdrive_write_action(self.target)], 500
            # Phase 18 D18-06: other-NRC (code 2) also reads
            # back, aligning canonical/C with the adapter --
            # a refused write's outcome is confirmed by the
            # 22 DBE1 read-back, pending retained until then
            # (restore still supersedes), never terminal-done
            # on the refusal alone.  No write is retransmitted.
            self.state = 3     # positive/NRC/no-answer: read back
            return OK, 3, [xdrive_read_action()], 250
        if self.state == 3:
            if readback == self.target:
                self.state = 4
                return OK, 4, [], 0
            if readback == -1:
                self.polls += 1
                if self.polls >= self.MAX_POLLS:
                    self.state = 4   # bounded: unconfirmed, reported
                    return UNRESOLVED, 4, [], 0
                return OK, 3, [xdrive_read_action()], 250
            self.state = 4     # read back different: unconfirmed, report
            return UNRESOLVED, 4, [], 0
        return INVALID, self.state, [], 0

    def restore_plan(self):
        """Hand-back to AWD, stateful: supersedes a pending
        WRITE/read-back (wrote=1; target=1, write-sent) so the
        restore read-back is judged against AWD, and a later
        start is not wedged UNRESOLVED by the old target
        (Phase 12 D-M4).  That supersede is never gated.  A
        verify-only pending state (state 3, wrote=0: only the
        22 DBE1 status read was emitted) and nothing-pending
        are both a fresh 2E DBE1 write, so they need the same
        F150 write-allowlist identity bound at start
        (D17-02/RD17-01): status-only/unknown/no identity
        (DSC_G11) returns (GATE, []) and NEVER emits 2E DBE1
        -- nothing was written by MDeck, the verify state is
        retained for its read-back, and the car auto-restores
        AWD next ignition (upstream).
        Emits the write only; reply() emits the read-back."""
        if not (self.state in (2, 3) and self.wrote) \
                and self.dsc_index not in XDRIVE_WRITE_INDICES:
            return GATE, []
        self.target, self.tries, self.polls, self.state = 1, 1, 0, 2
        self.wrote = 1
        act = xdrive_write_action(1)
        act.handback = True
        act.confirm_target = "xdrive:1"
        return OK, [act]


# ---- 272 Tune slot ------------------------------------------------------
def tune_plan(vendor, installed_vendor, change, value, flap_owner,
              park, speed_mkph, age_ms, confirm):
    """Exactly one tune vendor (1 MHD 2 BM3 3 MGFlasher; 0 none).
    change 0 status/read-back 1 map 2 flap. Map/flap: strict
    confirm + parked, send once, read back. Flap refused while 264
    owns it and vice versa.  Vendor wire bytes are NOT known here
    and are never invented (D-M7): every action is kind
    PLACEHOLDER, ecu 0, Action.sendable False, and SimECU/transport
    refuses them.  The identified vendor profile (writeops
    TuneSlot, twin-DME checked) supplies real bytes at port time;
    this plan is only the interlock/ownership layer."""
    if vendor not in (0, 1, 2, 3) or installed_vendor not in (0, 1, 2, 3) \
            or change not in (0, 1, 2) or not 0 <= value <= 255 \
            or not _is_int(flap_owner) or flap_owner not in (0, 1, 2) \
            or any(not _is_int(x) for x in
                   (vendor, installed_vendor, change, value)):
        return INVALID, []
    if vendor == 0 or installed_vendor != vendor:
        return OWNER, []
    if change == 0:
        return OK, [Action(0, b"\x00\x00", PLACEHOLDER)]
    if change == 2 and flap_owner == 1:
        return OWNER, []
    if not confirm_ok(confirm):
        return CONFIRM, []
    if not gate_ok(park, speed_mkph, age_ms):
        return GATE, []
    return OK, [Action(0, bytes([change, value]), PLACEHOLDER,
                       unverified=True,
                       confirm_target=f"tune:{value}"),
                Action(0, b"\x00\x00", PLACEHOLDER,
                       unverified=True,
                       condition="tune-write-acked")]  # read-back


# ---- Simulated ECU (mock tests) ---------------------------------------
@dataclass
class SimECU:
    """Scripted replies keyed (ecu, request_hex) -> list of reply bytes
    or None (no answer). Records every request actually sent."""
    script: dict = field(default_factory=dict)
    sent: list = field(default_factory=list)

    def exchange(self, action):
        if not action.sendable:
            raise ValueError(
                f"refusing unsendable action kind={action.kind} "
                f"ecu={action.ecu}: placeholder/file/restart plans "
                "never reach a diagnostic transport")
        self.sent.append((action.ecu, action.data.hex()))
        replies = self.script.get((action.ecu, action.data.hex()))
        if replies:
            return replies.pop(0)
        # default: positive response echo SID+0x40
        return bytes([action.data[0] + 0x40]) + action.data[1:] \
            if action.data else b""

    def run_plan(self, actions):
        return [self.exchange(a) for a in actions]
