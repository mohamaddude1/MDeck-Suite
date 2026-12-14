"""Phase 5 cycle 2 (Team 1): tabletop rehearsal of the parked session,
S63 DID-capture dry-run, and seeded scenario fuzz. Host only: no car,
no sockets, no clock reads, no VIN, no BMW data, nothing written
anywhere. Every wire request this module causes goes through the
existing read-only allowlist (scan.check_read_only: 3E 00 /
19 02 {0C,FF,AF} / 22 {F187,F18C,F101,F197}); the DID-capture code
parses and validates *synthetic* replies, it never sends a DID read
(the scan allowlist deliberately cannot send capture DIDs -- on the
car that read is the external ENET tool's, parked-session Block 5).

Three parts, all deterministic:

1. Tabletop rehearsal. Each step of docs/parked-session.md Blocks 0-7
   is a row: step -> bench scenario (bench.py, cycle 1) or manual
   evidence checklist -> expected evidence -> decision. run_tabletop()
   executes the automated rows against the real bench scenarios and
   validates the manual rows against a synthetic complete evidence
   bundle. run_deviation_cases() executes the abort/deviation paths
   the script names (voltage sag mid-probe, PASS-SCAN fail, gateway
   busy, external baseline missing ECUs, one DME silent at DID
   capture) plus the non-aborts that must not stop the session
   (silent KAFAS, touch-ignored surface, connector-block clash stops
   install planning only). Decisions are the script's own words
   compressed: CONTINUE / CONTINUE_WITH_FINDING /
   HOLD_INCOMPLETE_EVIDENCE / STOP_BLOCK / FAIL_VERDICT_STOP /
   ABORT_SESSION / NO_GO_INSTALL_PLANNING.

2. DID capture dry-run. The capture-sheet format of
   docs/s63-did-capture.md s4 (timestamp, bank, DID, raw hex, reply
   length, candidate decodes, ProTool channel+value as seen, engine
   state, voltage; no VIN) as a JSON-able dict, a builder that parses
   synthetic 62-replies from both banks, and a validator: masked-VIN
   shape only (guardrails.mask_vin shape, any unmasked VIN-shaped
   token anywhere is an error), records sided (0x12=right, 0x13=left,
   never merged, never copied across banks), every scaling flagged
   UNVERIFIED (a dry-run verifies nothing; s63 s5 needs both states,
   both banks and a ProTool reference before any scaling is proven).
   Completeness (both banks x both states x the 21-DID set, DA2E in
   P/R/N/D) labels the sheet COMPLETE or PARTIAL; partial is valid
   and stays labelled partial, mirroring the scan rule.

3. Scenario fuzz. Seeded random silence/refusal/fault/pending/flaky
   patterns over all 36 ECUs, two full scans plus a cancelled partial
   per case, asserting the invariants the whole suite rests on:
   0x50 never asked, twin DME never merged (separate results whose
   statuses track ground truth independently), read-only allowlist
   on every wire request, no learned-skip (second scan asks all 36
   again), partial labelled partial and never PASS-SCAN.

Citations are to the parked script / bench doc / s63 doc sections and
to the cycle-1 code this drives; nothing here is a car fact. Voltage
thresholds remain the UNVERIFIED guardrails placeholders.
"""
import json
import math
import random
import re
from dataclasses import dataclass, field

from . import bench, guardrails, registry, scan, sim

def _short_repr(v):
    if isinstance(v, int) and not isinstance(v, bool) and abs(v) >= 10**6:
        return "<huge int>"
    r = repr(v)
    return r if len(r) <= 80 else r[:77] + "..."

# ----------------------------------------------------------------------
# Decisions (parked-session.md abort criteria + per-block verdicts)
# ----------------------------------------------------------------------

CONTINUE = "CONTINUE"
CONTINUE_WITH_FINDING = "CONTINUE_WITH_FINDING"   # record it, keep going
HOLD = "HOLD_INCOMPLETE_EVIDENCE"                 # do not proceed yet
STOP_BLOCK = "STOP_BLOCK"                         # this block ends, session may close out
FAIL_VERDICT_STOP = "FAIL_VERDICT_STOP"           # verdict recorded, stop probing
ABORT_SESSION = "ABORT_SESSION"                   # abort criteria: session ends
NO_GO_INSTALL = "NO_GO_INSTALL_PLANNING"          # session continues, install planning dead

DECISIONS = (CONTINUE, CONTINUE_WITH_FINDING, HOLD, STOP_BLOCK,
             FAIL_VERDICT_STOP, ABORT_SESSION, NO_GO_INSTALL)

# ----------------------------------------------------------------------
# 1. Tabletop rehearsal matrix
# ----------------------------------------------------------------------

@dataclass(frozen=True)
class Step:
    step_id: str          # parked-session block.step, e.g. "3.2"
    parked_ref: str       # T+ budget in the script
    action: str
    scenario: str         # bench scenario name, or "manual-evidence"
    expected_evidence: tuple
    decision: str         # decision when the expected evidence appears
    deviation_decision: str  # decision when it does not / abort path
    check_key: str        # predicate key in _STEP_CHECKS / evidence key

# Blocks 0-7 of docs/parked-session.md, one row per scripted action.
# Automated rows name the cycle-1 bench scenario that rehearses the
# verdict shape; manual rows (photos, touch, inventory review) are
# rehearsed as evidence checklists -- the tabletop proves the team
# knows what evidence each step must produce and what stops the day,
# it does not fake the car producing it.
STEPS = (
    Step("0.1", "T+0", "Charger on, ignition fully on, voltage recorded",
         "manual-evidence",
         ("voltage_v recorded at block boundary", "charger on"),
         CONTINUE, ABORT_SESSION, "setup"),
    Step("0.2", "T+2", "Symptom baseline + odometer/tamper-dot photos",
         "manual-evidence",
         ("symptom sheet complete", "odometer photo", "tamper dot yes/no",
          "NBT-AAD state recorded"),
         CONTINUE, HOLD, "baseline"),
    Step("0.3", "T+8", "Module mileages read + photographed (or explicit cannot-show)",
         "manual-evidence",
         ("mileages photographed OR explicit tool-cannot-show note",),
         CONTINUE, HOLD, "mileages"),
    Step("0.4", "T+12", "Baseline diagnostics snapshot saved untouched",
         "recorded-pattern",
         ("31 ok / 2 faults / 2 no-answer / 1 refused anchor shape",
          "BDC 804415 + HU B7F8E5 st2F"),
         CONTINUE, HOLD, "snapshot"),
    Step("1.1", "T+15", "Foreign plugin inventory, dry-run only (--apply refused)",
         "manual-evidence",
         ("folders/connectors/weights listed", "foreign plugins named"),
         CONTINUE, HOLD, "inventory"),
    Step("1.2", "T+22", "Connector block 260-274 free on this car",
         "manual-evidence",
         ("260-274 free, or clash recorded as finding",),
         CONTINUE, NO_GO_INSTALL, "connector-block"),
    Step("2.1", "T+30", "External baseline scan 36 ECUs + gate ident",
         "healthy-f90",
         ("36/36 ok shape", "DME ident distinct and sided"),
         CONTINUE, ABORT_SESSION, "external-baseline"),
    Step("2.2", "T+40", "External scan missing ECUs = car-side fault, stop",
         "faulting-hu-canbox",
         ("missing gate target named (0x60 in rehearsal)",),
         ABORT_SESSION, CONTINUE, "external-missing"),
    Step("3.1", "T+45", "PASS-SCAN run A as-is (external tool disconnected)",
         "healthy-f90",
         ("gate five + HU self answer positively",),
         CONTINUE, FAIL_VERDICT_STOP, "pass-scan-single"),
    Step("3.2", "T+55", "PASS-SCAN run B after HU reboot, NBT-AAD unchanged",
         "nbt-aad-active",
         ("HSFZ refused busy while NBT-AAD active, runs once inactive", "MOST refused, NBT-AAD untouched"),
         CONTINUE, FAIL_VERDICT_STOP, "nbt-aad"),
    Step("3.3", "T+65", "PASS-SCAN run C after sleep/wake (never faked, 2 runs cannot pass)",
         "healthy-f90",
         ("3/3 independent runs pass", "DTC sets identical across runs"),
         CONTINUE, FAIL_VERDICT_STOP, "pass-scan-3"),
    Step("3.4", "T+80", "Verdict vs f90-profile s6.3; PASS-CLUSTER recorded separately",
         "faulting-hu-canbox",
         ("FAIL shape: PASS-SCAN fails naming 0x60, HU self answers",
          "no install on this verdict"),
         FAIL_VERDICT_STOP, CONTINUE, "pass-scan-fail"),
    Step("4.1", "T+90", "Touch proof: native RHMI surfaces (tap/swipe/BACK, video)",
         "manual-evidence",
         ("per-surface tap/swipe result", "video saved"),
         CONTINUE, CONTINUE_WITH_FINDING, "touch-native"),
    Step("4.2", "T+97", "Touch proof: full-screen app incl. bottom key-row zone",
         "manual-evidence",
         ("tap targets incl. x316..1124 and outside it recorded",
          "focus-ring behaviour recorded"),
         CONTINUE, CONTINUE_WITH_FINDING, "touch-fullscreen"),
    Step("5.1", "T+105", "DID capture: 0x12 and 0x13 answer ident separately",
         "healthy-f90",
         ("twin DME ident distinct and sided",),
         CONTINUE, STOP_BLOCK, "dme-ident"),
    Step("5.2", "T+108", "ProTool channel list screenshotted, names as seen",
         "manual-evidence",
         ("channel-list screenshot", "names recorded as seen"),
         CONTINUE, HOLD, "protool-channels"),
    Step("5.3", "T+112", "State A idle: full DID set both banks same round + ProTool",
         "manual-evidence",
         ("capture sheet validates COMPLETE for state A",
          "scaling flags UNVERIFIED"),
         CONTINUE, STOP_BLOCK, "did-state-a"),
    Step("5.4", "T+122", "State B ~2500 rpm parked: repeat; load stays UNVERIFIED",
         "twin-dme-imbalance",
         ("headline = lower bank, never averaged",
          "alert disabled by default"),
         CONTINUE, STOP_BLOCK, "did-state-b"),
    Step("5.5", "T+130", "DA2E Park check: raw bytes in P/R/N/D",
         "manual-evidence",
         ("DA2E bytes for all four positions",),
         CONTINUE, CONTINUE_WITH_FINDING, "da2e"),
    Step("6.1", "T+135", "Rollback rehearsal on PC vs Block 1 inventory (nothing published)",
         "manual-evidence",
         ("dry-run diff reviewed with the maintainer",
          "synthetic publish/rollback outcome",
          "foreign byte-identical"),
         CONTINUE, NO_GO_INSTALL, "rollback"),
    Step("7.1", "T+150", "Post-session re-read: no new comm DTCs, voltage, charger off last",
         "recorded-pattern",
         ("same 31/2/2/1 shape as baseline anchor",),
         CONTINUE, CONTINUE_WITH_FINDING, "closeout-reread"),
    Step("7.2", "T+155", "Data bundle assembled, VIN scrubbed from every text file",
         "manual-evidence",
         ("bundle checklist complete", "VIN masked shape only"),
         CONTINUE, HOLD, "bundle"),
)

# Synthetic complete evidence for the manual rows: the tabletop bundle
# a finished session would bring back (parked-session "Exact data to
# bring back" 1-8). Values are placeholders, labelled synthetic.
SYNTHETIC_EVIDENCE = {
    "setup": {"voltage_v": 13.2, "charger_on": True},
    "baseline": {"symptom_sheet": True, "odometer_photo": True,
                 "tamper_dot": "no", "nbt_aad_state": "running"},
    "mileages": {"mileages_photographed": True},
    "inventory": {"folders_listed": True, "foreign_named": ["NBT-AAD"]},
    "connector-block": {"block_260_274_free": True},
    "touch-native": {"per_surface": {"menu": "tap ok"}, "video": True},
    "touch-fullscreen": {"key_row_zone": "recorded", "focus_ring": "recorded"},
    "protool-channels": {"screenshot": True, "names_as_seen": ["synthetic"]},
    "did-state-a": {"capture_validates": True},
    "da2e": {"positions": ["P", "R", "N", "D"]},
    "rollback": {"diff_reviewed": True, "synthetic_outcome": "ok",
                 "foreign_byte_identical": True},
    "bundle": {"checklist_complete": True, "vin_masked_only": True},
}

def _check_label(result, label):
    return any(lab == label and passed for lab, passed, _ in result.checks)

# check_key -> predicate over the bench BenchResult for that row.
_STEP_CHECKS = {
    "snapshot": lambda r: r.counts == {"ok": 31, "faults": 2,
                                       "no-answer": 2, "refused": 1}
        and _check_label(r, "recorded faults BDC 804415 + HU B7F8E5 st2F"),
    "external-baseline": lambda r: r.counts["ok"] == 36
        and _check_label(r, "twin DME ident distinct and sided"),
    "external-missing": lambda r: _check_label(
        r, "PASS-SCAN fails (KOMBI silent)"),
    "pass-scan-single": lambda r: _check_label(
        r, "PASS-SCAN single run passes"),
    "nbt-aad": lambda r: _check_label(r, "HSFZ scan refused busy with NBT-AAD active (no contention)")
        and _check_label(r, "new HSFZ plan runs once NBT-AAD inactive")
        and _check_label(r, "MOST diagnostics refused (NBT-AAD untouched)"),
    "pass-scan-3": lambda r: _check_label(
        r, "PASS-SCAN 3/3 independent runs pass"),
    "pass-scan-fail": lambda r: _check_label(
        r, "PASS-SCAN 3/3 fails, install stays off the car")
        and _check_label(r, "HU self 0x63 answers (collector path alive)"),
    "dme-ident": lambda r: _check_label(
        r, "twin DME ident distinct and sided"),
    "did-state-b": lambda r: _check_label(
        r, "headline = lower bank, never averaged")
        and _check_label(r, "delta ~30 kPa shown, alert disabled by default"),
    "closeout-reread": lambda r: r.counts == {"ok": 31, "faults": 2,
                                              "no-answer": 2, "refused": 1},
}

@dataclass
class RehearsalRow:
    step_id: str
    parked_ref: str
    action: str
    scenario: str
    expected_evidence: tuple
    observed: str
    decision: str
    ok: bool

def _evidence_field_ok(key, value):
    """Strict per-field evidence check (QA phase-5 cycle 2): the old
    truthiness test passed charger_on="no", voltage_v="banana"/NaN,
    block_260_274_free="false" and foreign_byte_identical="no" --
    every manual abort gate was bypassable with a truthy string.
    Booleans must be exactly True, voltage a finite DA-D6-sane
    number, lists/dicts/strings the shape the bundle declares."""
    if key == "voltage_v":
        return (isinstance(value, (int, float))
                and not isinstance(value, bool)
                and (isinstance(value, int) or math.isfinite(value))
                and guardrails.VOLTAGE_SANITY_MIN_V <= value
                <= guardrails.VOLTAGE_SANITY_MAX_V)
    if key == "tamper_dot":
        return value in ("yes", "no")
    if key == "positions":
        return value == ["P", "R", "N", "D"]
    if key == "synthetic_outcome":
        return value == "ok"
    if key in ("foreign_named", "names_as_seen"):
        return (isinstance(value, list) and bool(value)
                and all(isinstance(v, str) and v.strip() for v in value))
    if key == "per_surface":
        return (isinstance(value, dict) and bool(value)
                and all(isinstance(k, str) and k.strip()
                        and isinstance(v, str) and v.strip()
                        for k, v in value.items()))
    if isinstance(SYNTHETIC_EVIDENCE_FIELD_TYPES.get(key), bool):
        return value is True
    return isinstance(value, str) and bool(value.strip())

SYNTHETIC_EVIDENCE_FIELD_TYPES = {
    k: v for spec in SYNTHETIC_EVIDENCE.values() for k, v in spec.items()}

def validate_evidence(check_key, evidence):
    """Manual-row gate: every field of the synthetic-complete bundle
    for this step must be present and strictly valid (mileages may
    instead be the explicit cannot-show note, parked Block 0 T+8).
    Unknown fields are rejected (a typo'd field is missing evidence,
    not extra credit). Returns (ok, missing_or_invalid_fields)."""
    want = SYNTHETIC_EVIDENCE.get(check_key)
    if want is None:
        return False, [f"no evidence spec for {check_key!r}"]
    if not isinstance(evidence, dict):
        return False, sorted(want)
    allowed = set(want) | ({"tool_cannot_show"}
                           if check_key == "mileages" else set())
    bad = [f"unknown:{k}" for k in sorted(set(evidence) - allowed)]
    if check_key == "mileages" and evidence.get("tool_cannot_show") is True:
        return (not bad, bad)
    bad += [k for k in want
            if k not in evidence
            or not _evidence_field_ok(k, evidence[k])]
    return (not bad, bad)

def run_tabletop(evidence=None):
    """Execute every matrix row. Automated rows run their bench
    scenario (cached per scenario) and apply the row predicate;
    manual rows validate the evidence bundle (default: the synthetic
    complete bundle). A row whose predicate fails takes its
    deviation_decision -- that is the rehearsal working, not an
    error -- and ok=False marks the mismatch for the caller."""
    if evidence is not None and not isinstance(evidence, dict):
        raise ValueError("evidence bundle must be a dict "
                         "{check_key: {...}} or None (synthetic)")
    evidence = SYNTHETIC_EVIDENCE if evidence is None else evidence
    cache, rows = {}, []
    for step in STEPS:
        if step.scenario == "manual-evidence":
            ok, missing = validate_evidence(step.check_key,
                                            evidence.get(step.check_key))
            observed = ("evidence complete (synthetic bundle)" if ok
                        else f"missing evidence: {missing}")
        else:
            if step.scenario not in cache:
                cache[step.scenario] = bench.run_scenario(step.scenario)
            result = cache[step.scenario]
            ok = bool(result.ok and _STEP_CHECKS[step.check_key](result))
            observed = (f"{step.scenario} counts={result.counts} "
                        f"bench_ok={result.ok}")
        rows.append(RehearsalRow(
            step.step_id, step.parked_ref, step.action, step.scenario,
            step.expected_evidence, observed,
            step.decision if ok else step.deviation_decision, ok))
    return rows

# ----------------------------------------------------------------------
# Deviation / abort-path cases (executed, not just tabulated)
# ----------------------------------------------------------------------

@dataclass
class DeviationCase:
    name: str
    parked_ref: str
    observed: str
    decision: str
    expected_decision: str
    detail: dict = field(default_factory=dict)

    @property
    def ok(self):
        return self.decision == self.expected_decision

def _healthy_ecus():
    ecus = {e.address: sim.SimEcu() for e in registry.ECUS}
    ecus[0x12].ident = {0xF197: b"DME8FF_R"}
    ecus[0x13].ident = {0xF197: b"DME8FF_L"}
    return ecus

def voltage_sag_mid_probe(sag_after=3):
    """PASS-SCAN probe order (gate five + HU self, bench.GATE_TARGETS)
    with voltage healthy for `sag_after` ECUs then sagging below the
    UNVERIFIED abort threshold. The guard is checked before each ECU,
    exactly as parked-session hard rules require voltage at every
    block boundary and the bench voltage-sag scenario checks between
    ECUs. Remaining gate targets are never asked; the partial probe
    can never PASS-SCAN (bench.evaluate_pass_scan refuses partial)."""
    if isinstance(sag_after, bool) or not isinstance(sag_after, int) \
            or not 0 <= sag_after <= 6:
        raise ValueError("sag_after must be an int in 0..6 "
                         "(gate five + HU self)")
    transport = sim.SimTransport(_healthy_ecus())
    engine = scan.ScanEngine(transport)
    guard = guardrails.VoltageGuard()
    order = bench.GATE_TARGETS + (bench.HU_SELF,)
    results, abort_why = [], ""
    for i, addr in enumerate(order):
        volts = 13.2 if i < sag_after else 11.9   # synthetic sag
        ok, why = guard.check(volts, sample_t=0.0, now=0.0)
        if not ok:
            abort_why = why
            break
        results.append(engine.scan_one(registry.BY_ADDR[addr]))
    partial = len(results) < len(order)
    report = scan.ScanReport(results, partial=partial, mode="probe")
    pass_ok, _ = bench.evaluate_pass_scan(report)
    return {
        "asked": [r.address for r in results],
        "never_asked": [a for a in order if a not in
                        {r.address for r in results}],
        "partial": partial,
        "partial_labelled": "PARTIAL" in report.render(),
        "pass_scan": pass_ok,
        "abort_why": abort_why,
        "wire_read_only": all(_is_read_only(u) for _, u in transport.log),
    }

def _is_read_only(uds):
    try:
        scan.check_read_only(uds)
        return True
    except scan.ReadOnlyViolation:
        return False

def run_deviation_cases():
    """The abort paths must trigger, and the non-aborts must not.
    Each case executes real bench/scan/guardrail code."""
    cases = []

    sag = voltage_sag_mid_probe(sag_after=3)
    cases.append(DeviationCase(
        "voltage-sag-mid-probe", "Hard rules + Abort criteria",
        f"asked={[hex(a) for a in sag['asked']]} "
        f"never_asked={[hex(a) for a in sag['never_asked']]} "
        f"partial_labelled={sag['partial_labelled']} "
        f"pass_scan={sag['pass_scan']}",
        ABORT_SESSION if (sag["partial"] and sag["partial_labelled"]
                          and not sag["pass_scan"]) else CONTINUE,
        ABORT_SESSION, sag))

    hu = bench.run_scenario("faulting-hu-canbox")
    cases.append(DeviationCase(
        "pass-scan-fail", "Block 3 T+80",
        f"counts={hu.counts} (KOMBI 0x60 silent from HU view, "
        f"HU self answers)",
        FAIL_VERDICT_STOP if _STEP_CHECKS["pass-scan-fail"](hu)
        else CONTINUE,
        FAIL_VERDICT_STOP, {"counts": hu.counts}))

    busy = bench.run_scenario("gateway-busy")
    refused_first = _check_label(
        busy, "busy lease refuses, zero ECUs asked, no queue")
    cases.append(DeviationCase(
        "gateway-busy", "Block 3 verdict (lease failure = FAIL)",
        f"refused with 0 asked, no queue, no auto-resume; "
        f"quick-17 after lease frees counts={busy.counts}",
        FAIL_VERDICT_STOP if refused_first else CONTINUE,
        FAIL_VERDICT_STOP, {"counts": busy.counts}))

    kafas = bench.run_scenario("silent-kafas")
    kafas_ok = (_check_label(kafas, "PASS-SCAN still passes "
                                    "(KAFAS is not a gate target)")
                and _check_label(kafas, "second scan asks KAFAS again "
                                        "(no learned-skip)"))
    cases.append(DeviationCase(
        "silent-kafas-not-abort", "Block 2/3 (KAFAS is not a gate target)",
        f"counts={kafas.counts}; PASS-SCAN passes, KAFAS re-asked "
        f"every scan, silence recorded as finding, never 'not fitted'",
        CONTINUE_WITH_FINDING if kafas_ok else ABORT_SESSION,
        CONTINUE_WITH_FINDING, {"counts": kafas.counts}))

    # External baseline missing a gate ECU: car-side fault beyond the
    # HU, PASS-SCAN cannot be judged (Block 2 T+40). Synthetic: KOMBI
    # silent externally, everything else healthy.
    ecus = _healthy_ecus(); ecus[0x60].silent = True
    transport = sim.SimTransport(ecus)
    report = scan.ScanEngine(transport).scan()
    missing = [r.address for r in report.by_status("no-answer")]
    cases.append(DeviationCase(
        "external-baseline-missing-ecus", "Block 2 T+40",
        f"external no-answer={[hex(a) for a in missing]}",
        ABORT_SESSION if missing == [0x60] else CONTINUE,
        ABORT_SESSION, {"missing": missing}))

    # One DME silent at DID capture: stop the block, no single-bank
    # profile (Block 5 T+105; s63-did-capture s4 step 1).
    ecus = _healthy_ecus(); ecus[0x13].silent = True
    transport = sim.SimTransport(ecus)
    engine = scan.ScanEngine(transport, ident=True)
    right = engine.scan_one(registry.BY_ADDR[0x12])
    left = engine.scan_one(registry.BY_ADDR[0x13])
    cases.append(DeviationCase(
        "one-dme-silent-did-capture", "Block 5 T+105",
        f"DME R 0x12={right.status} DME L 0x13={left.status}; "
        f"no single-bank profile, banks never merged",
        STOP_BLOCK if (right.status == "ok"
                       and left.status == "no-answer") else CONTINUE,
        STOP_BLOCK, {"right": right.status, "left": left.status}))

    # Connector clash: aborts future install planning, not the
    # read-only session (Block 1 T+22).
    ok, _ = validate_evidence("connector-block",
                              {"block_260_274_free": False})
    cases.append(DeviationCase(
        "connector-block-clash", "Block 1 T+22",
        "260-274 not free: finding recorded, foreign folders untouched",
        CONTINUE if ok else NO_GO_INSTALL, NO_GO_INSTALL, {}))

    # Touch-ignored surface: design input, not a fault, not an abort
    # (Block 4 T+103).
    ok, _ = validate_evidence(
        "touch-native", {"per_surface": {"menu": "tap ignored"},
                         "video": True})
    cases.append(DeviationCase(
        "touch-ignored-surface", "Block 4 T+103",
        "tap ignored recorded per surface with video; "
        "invisible-button overlay is the design input",
        CONTINUE_WITH_FINDING if ok else HOLD,
        CONTINUE_WITH_FINDING, {}))
    return cases

# ----------------------------------------------------------------------
# 2. DID capture dry-run: format, builder, validator
# ----------------------------------------------------------------------

CAPTURE_FORMAT = "mdeck-did-capture"
CAPTURE_VERSION = 1
BANKS = {0x12: "right", 0x13: "left"}   # s63: 0x12 right / 0x13 left
STATES = ("A-idle", "B-raised-rpm")
# s63-did-capture s4 step 3 full raw set, both banks, same round.
CAPTURE_DIDS = (0x4201, 0x4205, 0x4300, 0x4310, 0x4402, 0x4436, 0x4704,
                0x4A49, 0x4AB0, 0x554A, 0x56C1, 0x56D7, 0x5640, 0x5658,
                0x5717, 0x580F, 0x5822, 0x586F, 0x5889, 0x59FD, 0x4000)
DA2E_POSITIONS = ("P", "R", "N", "D")    # s63 s4 step 5, EGS 22 DA2E
_MASKED_VIN_RE = re.compile(r"^[A-Z0-9]{3}\*{11}[A-Z0-9]{3}$|^\*{17}$")

# Candidate decodes are the s63 s2 candidates, computed so the sheet
# shape can be rehearsed. They are labelled UNVERIFIED in every
# record; computing a candidate is not evidence it is right.
def _candidate_decodes(did, raw):
    if len(raw) < 2:
        return {}
    u16 = (raw[0] << 8) | raw[1]
    if did == 0x4205:   # corroborated candidate: raw/128 kPa
        return {"boost_abs_kpa_raw_div_128": round(u16 / 128.0, 3)}
    if did == 0x4201:   # unproven candidate: raw/256 kPa
        return {"ambient_kpa_raw_div_256": round(u16 / 256.0, 3)}
    if did == 0x586F:   # corroborated: signed s16 hPa (D-L1);
        # unsigned decode inverts below-zero/low pressure readings
        s16 = u16 - 0x10000 if u16 >= 0x8000 else u16
        return {"oil_pressure_bar_s16_x_0.001": round(s16 * 0.001, 3)}
    return {}

def parse_did_reply(bank, did, reply):
    """One synthetic UDS reply -> capture record fields. Accepts a
    positive 62 <DID> <payload> or a negative 7F 22 <NRC>; anything
    else (wrong DID echo, truncated, merged-bank label) raises.
    reply_len is the total UDS reply length; raw_hex is the payload
    after 62+DID (empty for a refusal)."""
    # Phase 6: 18.0 == 0x12 and float DID passed the membership
    # tests, then crashed build_capture's :02X formatting (or worse,
    # sided a record by float equality). Exact ints only.
    if isinstance(bank, bool) or not isinstance(bank, int) \
            or bank not in BANKS:
        raise ValueError(f"bank {_short_repr(bank)} is not a DME bank "
                         f"(0x12 right / 0x13 left, never merged)")
    if isinstance(did, bool) or not isinstance(did, int) \
            or did not in CAPTURE_DIDS:
        raise ValueError(f"DID {_short_repr(did)} not in the s63 capture set")
    if not isinstance(reply, (bytes, bytearray)):
        raise ValueError("reply must be bytes")
    reply = bytes(reply)
    if len(reply) > 4096:
        raise ValueError(f"DID reply {len(reply)}B exceeds the HSFZ "
                         "frame cap; refusing to record it")
    if len(reply) == 3 and reply[:2] == b"\x7f\x22":
        return {"status": "refused", "raw_hex": "", "reply_len": 3,
                "nrc": f"{reply[2]:02X}", "candidate_decodes": {}}
    if len(reply) < 4 or reply[0] != 0x62 \
            or ((reply[1] << 8) | reply[2]) != did:
        raise ValueError(f"malformed DID reply {reply.hex()} for "
                         f"DID {did:04X} (want 62 {did:04X} <payload> "
                         f"or 7F 22 <NRC>)")
    raw = reply[3:]
    return {"status": "ok", "raw_hex": raw.hex().upper(),
            "reply_len": len(reply), "nrc": None,
            "candidate_decodes": _candidate_decodes(did, raw)}

def build_capture(rounds, vin_masked=None, synthetic=True, da2e=()):
    """rounds: [{state, voltage_v, records: [{t_s, bank, did, reply,
    protool}]}]. Returns the capture dict (validate before trusting).
    A bank that does not answer is represented by the caller omitting
    it or by a refused reply -- never by copying the other bank."""
    records = []
    for rnd in rounds:
        for rec in rnd["records"]:
            parsed = parse_did_reply(rec["bank"], rec["did"], rec["reply"])
            records.append({
                "state": rnd["state"], "t_s": rec["t_s"],
                "bank": f"0x{rec['bank']:02X}", "side": BANKS[rec["bank"]],
                "did": f"{rec['did']:04X}",
                "scaling_status": "UNVERIFIED",
                "protool": rec.get("protool"),
                **parsed,
            })
    return {
        "format": CAPTURE_FORMAT, "version": CAPTURE_VERSION,
        "synthetic": bool(synthetic),
        "vin_masked": vin_masked,
        "rounds": [{"state": r["state"], "voltage_v": r["voltage_v"]}
                   for r in rounds],
        "records": records,
        "da2e": [{"position": p, "raw_hex": raw.hex().upper()
                  if isinstance(raw, (bytes, bytearray)) else raw}
                 for p, raw in da2e],
    }

# Synthetic payload lengths/centres for the dry-run generator. Lengths
# are a bench choice (the car decides real reply lengths; 4300's
# length is itself part of the verdict, s63 s5), centres only make
# candidate decodes land in sane ranges so the sheet reads plausibly.
_SYNTHETIC_RAW = {  # did: (payload_len, centre_u16_or_byte)
    0x4201: (2, 25600),   # ~100 kPa ambient candidate
    0x4205: (2, 12800),   # ~100 kPa boost abs at idle candidate
    0x4300: (2, 36315),   # 2-byte candidate shape; length trap noted
    0x4310: (2, 900), 0x4402: (2, 0x2A00), 0x4436: (2, 1263),
    0x4704: (2, 4096), 0x4A49: (2, 100), 0x4AB0: (2, 2560),
    0x554A: (2, 0), 0x56C1: (2, 2500), 0x56D7: (2, 2500),
    0x5640: (2, 4096), 0x5658: (2, 2500), 0x5717: (2, 1000),
    0x580F: (2, 96), 0x5822: (1, 150), 0x586F: (2, 2500),
    0x5889: (2, 4096), 0x59FD: (1, 20), 0x4000: (40, 0),
}

def synthetic_capture(seed=20261213):
    """Full dry-run sheet: both banks x both states x 21 DIDs, DA2E
    in P/R/N/D, seeded jitter, banks deliberately not identical.
    Synthetic throughout; scaling flags UNVERIFIED; VIN masked shape
    with a non-real WMI placeholder."""
    rng = random.Random(seed)
    rounds = []
    for state, voltage in (("A-idle", 13.2), ("B-raised-rpm", 13.8)):
        records, t = [], 0.0
        for did in CAPTURE_DIDS:
            length, centre = _SYNTHETIC_RAW[did]
            for bank in (0x12, 0x13):
                jitter = rng.randint(-8, 8) + (3 if bank == 0x12 else -3)
                if length == 1:
                    raw = bytes([max(0, min(255, centre + jitter))])
                elif length == 2:
                    value = max(0, min(0xFFFF, centre + jitter))
                    raw = value.to_bytes(2, "big")
                else:  # 4000 omnibus block: seeded filler, layout unproven
                    raw = bytes(rng.randrange(256) for _ in range(length))
                records.append({
                    "t_s": t, "bank": bank, "did": did,
                    "reply": b"\x62" + did.to_bytes(2, "big") + raw,
                    "protool": None,
                })
                t += 0.5
        rounds.append({"state": state, "voltage_v": voltage,
                       "records": records})
    # 2-byte DA2E payloads (reply[3]/reply[4] shape), P distinct:
    # a 1-byte fixture cannot contain the Park bytes it rehearses.
    da2e = [(pos, bytes([i, 0x10 + i]))
            for i, pos in enumerate(DA2E_POSITIONS)]
    return build_capture(rounds, vin_masked="XXX***********000",
                         synthetic=True, da2e=da2e)

@dataclass
class CaptureVerdict:
    ok: bool
    label: str               # COMPLETE|PARTIAL|INVALID (+-SYNTHETIC)
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    counts: dict = field(default_factory=dict)
    synthetic: bool = None   # carried through, never dropped (M9)
    evidence: bool = False   # synthetic is never evidence

def validate_capture(doc):
    """Format validator. Errors = the sheet cannot be trusted as
    labelled (unmasked VIN, merged/mis-sided bank, scaling claimed
    verified, reply_len/raw mismatch, duplicates, unknown DID/state).
    Missing bank/state/DA2E coverage is not an error: it labels the
    sheet PARTIAL, with warnings naming exactly what is missing."""
    errors, warnings = [], []
    if not isinstance(doc, dict):
        return CaptureVerdict(False, "INVALID", ["capture is not an object"])
    # Phase 6: unknown keys anywhere are errors -- a sheet labelled
    # COMPLETE must not smuggle unvalidated fields (extra claims,
    # a second scaling verdict) past the validator. Exact types:
    # version True == 1 previously passed.
    if set(doc) - {"format", "version", "synthetic", "vin_masked",
                   "rounds", "records", "da2e"}:
        errors.append(f"unknown top-level keys "
                      f"{sorted(set(doc) - {'format', 'version', 'synthetic', 'vin_masked', 'rounds', 'records', 'da2e'})}")
    if doc.get("format") != CAPTURE_FORMAT:
        errors.append(f"format {doc.get('format')!r} != {CAPTURE_FORMAT!r}")
    if type(doc.get("version")) is not int \
            or doc.get("version") != CAPTURE_VERSION:
        errors.append(f"version {doc.get('version')!r} != {CAPTURE_VERSION}")
    if not isinstance(doc.get("synthetic"), bool):
        errors.append("synthetic flag must be a bool (dry-run sheets "
                      "must say so)")
    vin = doc.get("vin_masked")
    if vin is not None and not (isinstance(vin, str)
                                and _MASKED_VIN_RE.match(vin)):
        errors.append("vin_masked is not the masked shape "
                      "(WMI + 11 masked + last 3); unmasked VIN refused")
    # No unmasked VIN-shaped token anywhere in the sheet (s63: no VIN
    # in the sheet; guardrails.scrub_vins is the detector).
    try:
        dumped = json.dumps(doc, default=str)
    except (ValueError, RecursionError):
        return CaptureVerdict(False, "INVALID",
                              errors + ["capture is circular / "
                                        "unserialisable"])
    if len(dumped) > 16 * 1024 * 1024:
        return CaptureVerdict(False, "INVALID",
                              errors + ["capture sheet >16 MiB; "
                                        "refusing to validate"])
    _, vin_hits = guardrails.scrub_vins(dumped)
    if vin_hits:
        errors.append(f"{vin_hits} unmasked VIN-shaped token(s) in sheet")

    rounds = doc.get("rounds")
    states_seen = set()
    if not isinstance(rounds, list) or not rounds:
        errors.append("rounds must be a non-empty list")
        rounds = []
    if len(rounds) > 16:
        errors.append(f"{len(rounds)} rounds; a capture sheet has "
                      "at most the two states (cap 16)")
    for rnd in rounds:
        if isinstance(rnd, dict) and set(rnd) - {"state", "voltage_v"}:
            errors.append(f"round unknown keys "
                          f"{sorted(set(rnd) - {'state', 'voltage_v'})}")
        if not isinstance(rnd, dict) or rnd.get("state") not in STATES:
            errors.append(f"round state {_short_repr(rnd)} not in {STATES}")
            continue
        states_seen.add(rnd["state"])
        v = rnd.get("voltage_v")
        if not (isinstance(v, (int, float)) and not isinstance(v, bool)
                and (isinstance(v, int) or math.isfinite(v))
                and guardrails.VOLTAGE_SANITY_MIN_V <= v
                <= guardrails.VOLTAGE_SANITY_MAX_V):
            errors.append(f"round {rnd['state']} voltage {_short_repr(v)} missing/"
                          f"implausible (DA D6 sanity 8-17 V)")

    records = doc.get("records")
    if not isinstance(records, list) or not records:
        errors.append("records must be a non-empty list")
        records = []
    if len(records) > 10000:
        errors.append(f"{len(records)} records; capture sheet cap "
                      "is 10000 (2 states x 2 banks x 21 DIDs = 84 "
                      "complete)")
        records = records[:10000]
    seen, coverage = set(), set()
    record_states, raw_by_key, partial_reasons = set(), {}, []
    for i, rec in enumerate(records):
        where = f"record {i}"
        if not isinstance(rec, dict):
            errors.append(f"{where}: not an object"); continue
        _rec_keys = {"state", "t_s", "bank", "side", "did",
                     "scaling_status", "protool", "status", "raw_hex",
                     "reply_len", "nrc", "candidate_decodes"}
        if set(rec) - _rec_keys:
            errors.append(f"{where}: unknown keys "
                          f"{sorted(set(rec) - _rec_keys)}")
        bank_s, side, did_s = rec.get("bank"), rec.get("side"), rec.get("did")
        bank = {"0x12": 0x12, "0x13": 0x13}.get(bank_s)
        if bank is None:
            errors.append(f"{where}: bank {_short_repr(bank_s)} not 0x12/0x13 "
                          f"(merged or unknown bank refused)")
            continue
        if side != BANKS[bank]:
            errors.append(f"{where}: side {_short_repr(side)} does not match bank "
                          f"{bank_s} ({BANKS[bank]}); sidedness is data")
        try:
            # Length first: int(<100k hex digits>, 16) is exempt
            # from the int-max-str-digits guard (power-of-2 base)
            # and builds a huge int for a 4-hex field.
            did = int(did_s, 16) if isinstance(did_s, str) \
                and len(did_s) <= 8 else None
        except (TypeError, ValueError):
            did = None
        if did not in CAPTURE_DIDS or did_s != f"{did:04X}":
            errors.append(f"{where}: DID {_short_repr(did_s)} not in the s63 "
                          f"capture set (uppercase 4-hex)")
            continue
        if rec.get("state") not in STATES:
            errors.append(f"{where}: state {_short_repr(rec.get('state'))} unknown")
            continue
        if rec.get("scaling_status") != "UNVERIFIED":
            errors.append(f"{where}: scaling_status "
                          f"{_short_repr(rec.get('scaling_status'))} -- a capture "
                          f"sheet never verifies a scaling (s63 s5)")
        t = rec.get("t_s")
        if not (isinstance(t, (int, float)) and not isinstance(t, bool)
                and (isinstance(t, int) or math.isfinite(t))
                and 0 <= t <= 86400):
            errors.append(f"{where}: t_s {_short_repr(t)} not a finite >=0 number")
        key = (rec["state"], bank, did)
        record_states.add(rec["state"])
        if rec.get("status") == "ok" \
                and isinstance(rec.get("raw_hex"), str):
            raw_by_key[key] = rec["raw_hex"]
        if key in seen:
            errors.append(f"{where}: duplicate {key} (same state/bank/DID)")
        seen.add(key)
        status = rec.get("status")
        raw_hex, reply_len = rec.get("raw_hex"), rec.get("reply_len")
        if status == "ok":
            if not (isinstance(raw_hex, str) and raw_hex
                    and len(raw_hex) <= 8186
                    and len(raw_hex) % 2 == 0
                    and re.fullmatch(r"[0-9A-F]+", raw_hex)):
                errors.append(f"{where}: raw_hex not uppercase "
                              f"even-length hex <=8186 chars "
                              f"(HSFZ frame cap)")
            elif type(reply_len) is not int \
                    or reply_len != 3 + len(raw_hex) // 2:
                errors.append(f"{where}: reply_len {_short_repr(reply_len)} != "
                              f"3 + payload {len(raw_hex) // 2}")
            if rec.get("nrc") is not None:
                errors.append(f"{where}: ok record carries nrc "
                              f"{_short_repr(rec.get('nrc'))}")
            if did == 0x4300 and isinstance(raw_hex, str):
                if len(raw_hex) == 2:
                    warnings.append(f"{where}: 4300 1-byte reply -- "
                                    f"length trap (s63 s2/s5), verdict "
                                    f"needs the validated length")
                    partial_reasons.append("4300 length trap")
                elif len(raw_hex) != 4:
                    errors.append(f"{where}: 4300 payload "
                                  f"{len(raw_hex) // 2}B, want 1 or 2")
            coverage.add(key)
        elif status == "refused":
            if raw_hex != "" or reply_len != 3 \
                    or not (isinstance(rec.get("nrc"), str)
                            and re.fullmatch(r"[0-9A-F]{2}", rec["nrc"])):
                errors.append(f"{where}: refused record must carry "
                              f"raw_hex='' reply_len=3 nrc=<2-hex>")
            warnings.append(f"{where}: {bank_s} DID {did_s} refused "
                            f"NRC {rec.get('nrc')} in {rec['state']} -- "
                            f"recorded as such, never copied across banks")
        else:
            errors.append(f"{where}: status {_short_repr(status)} not ok/refused")
        protool = rec.get("protool")
        if protool is not None:
            if not (isinstance(protool, dict)
                    and isinstance(protool.get("channel"), str)
                    and protool["channel"].strip()
                    and isinstance(protool.get("value"), (int, float))
                    and not isinstance(protool.get("value"), bool)
                    and (isinstance(protool["value"], int)
                         or math.isfinite(protool["value"]))):
                errors.append(f"{where}: protool must be null or "
                              f"{{channel: name-as-seen, value: finite}}")
        decodes = rec.get("candidate_decodes")
        if not isinstance(decodes, dict) or len(decodes) > 16 or any(
                not (isinstance(v, (int, float))
                     and not isinstance(v, bool)
                     and (isinstance(v, int) or math.isfinite(v)))
                for v in decodes.values()):
            errors.append(f"{where}: candidate_decodes must map names "
                          f"to finite numbers")
        elif status == "ok" and isinstance(raw_hex, str) \
                and re.fullmatch(r"([0-9A-F]{2})+", raw_hex or ""):
            # QA p5c2: decodes were free-form -- a forged
            # {"verified_boost_kpa": 99999} validated COMPLETE.
            # Candidate decodes are a pure function of raw bytes;
            # recompute and require exact equality.
            if decodes != _candidate_decodes(
                    did, bytes.fromhex(raw_hex)):
                errors.append(f"{where}: candidate_decodes do not "
                              f"match the recomputed candidates for "
                              f"the raw bytes (forged decode?)")
        elif status == "refused" and decodes:
            errors.append(f"{where}: refused record carries "
                          f"candidate_decodes")

    da2e = doc.get("da2e") or []
    da2e_seen = set()
    if not isinstance(da2e, list):
        errors.append("da2e must be a list"); da2e = []
    if len(da2e) > 16:
        errors.append(f"{len(da2e)} da2e entries; cap 16")
    for entry in da2e:
        if isinstance(entry, dict) \
                and set(entry) - {"position", "raw_hex"}:
            errors.append(f"da2e unknown keys "
                          f"{sorted(set(entry) - {'position', 'raw_hex'})}")
        if not (isinstance(entry, dict)
                and entry.get("position") in DA2E_POSITIONS
                and isinstance(entry.get("raw_hex"), str)
                and entry["raw_hex"]
                and re.fullmatch(r"([0-9A-F]{2})+", entry["raw_hex"])):
            errors.append(f"da2e entry {_short_repr(entry)} malformed")
            continue
        if entry["position"] in da2e_seen:
            errors.append(f"da2e position {entry['position']} duplicated")
        da2e_seen.add(entry["position"])

    # QA p5c2 cross-checks the per-record loop cannot see:
    # (a) rounds must declare exactly the states the records use,
    #     once each -- rounds=[A] with A+B records (or A twice)
    #     previously validated COMPLETE with no B voltage evidence.
    round_states = [r["state"] for r in rounds
                    if isinstance(r, dict) and r.get("state") in STATES]
    if len(round_states) != len(set(round_states)) \
            or set(round_states) != record_states:
        errors.append(f"rounds {sorted(round_states)} do not match "
                      f"record states {sorted(record_states)} "
                      f"(each state once, voltage evidence per state)")
    # (b) a whole state byte-identical across banks is a copied
    #     bank, not two DMEs (live boost/oil/rpm values do not
    #     coincide on all 21 DIDs); individual coincidences are fine.
    for state in STATES:
        pairs = [(raw_by_key.get((state, 0x12, d)),
                  raw_by_key.get((state, 0x13, d)))
                 for d in CAPTURE_DIDS]
        if all(a is not None and a == b for a, b in pairs):
            errors.append(f"{state}: all 21 DIDs byte-identical "
                          f"across banks -- copied bank, never "
                          f"merged/copied (s63 s4)")
    # (c) DA2E identical in P/R/N/D distinguishes nothing: the Park
    #     encoding verdict is not complete, however many positions.
    # Phase 11: the same holds when P collides with ANY one other
    # position (P == N previously validated COMPLETE although no
    # calibration can distinguish Park), and a payload shorter
    # than the 2 Park bytes (reply[3]/reply[4]) calibrates
    # nothing. Full per-engine-state calibration lives in
    # mdeck.capture.validate_da2e_capture.
    da2e_by_pos = {e["position"]: e["raw_hex"] for e in da2e
                   if isinstance(e, dict)
                   and e.get("position") in DA2E_POSITIONS
                   and isinstance(e.get("raw_hex"), str)}
    da2e_raw = set(da2e_by_pos.values())
    if da2e_seen == set(DA2E_POSITIONS) and len(da2e_raw) == 1:
        warnings.append("DA2E raw identical in P/R/N/D; Park "
                        "encoding not distinguished, sheet PARTIAL")
        partial_reasons.append("DA2E identical")
    elif da2e_seen == set(DA2E_POSITIONS):
        clash = [p for p in ("R", "N", "D")
                 if da2e_by_pos.get(p) == da2e_by_pos.get("P")]
        if clash:
            warnings.append(f"DA2E Park bytes identical to "
                            f"{'/'.join(clash)}; Park not "
                            f"distinguishable, sheet PARTIAL")
            partial_reasons.append("DA2E Park collision")
        if any(len(v) < 4 for v in da2e_by_pos.values()):
            warnings.append("DA2E payload shorter than the 2 Park "
                            "bytes; sheet PARTIAL")
            partial_reasons.append("DA2E payload short")

    want = {(state, bank, did) for state in STATES
            for bank in BANKS for did in CAPTURE_DIDS}
    missing = want - coverage
    if missing:
        by_state = {s: sum(1 for m in missing if m[0] == s) for s in STATES}
        warnings.append(f"coverage incomplete: {len(missing)}/"
                        f"{len(want)} state/bank/DID cells missing "
                        f"({by_state}); sheet is PARTIAL")
    if da2e_seen != set(DA2E_POSITIONS):
        warnings.append(f"DA2E positions {sorted(da2e_seen)} != "
                        f"P/R/N/D; Park encoding stays UNVERIFIED")
    counts = {"records": len(records), "coverage_cells": len(coverage),
              "coverage_want": len(want), "da2e_positions": len(da2e_seen),
              "states": len(states_seen)}
    synthetic = doc.get("synthetic") \
        if isinstance(doc.get("synthetic"), bool) else None
    suffix = "-SYNTHETIC" if synthetic is True else ""
    if errors:
        return CaptureVerdict(False, "INVALID" + suffix, errors,
                              warnings, counts, synthetic, False)
    label = "COMPLETE" if not missing and not partial_reasons \
        and da2e_seen == set(DA2E_POSITIONS) else "PARTIAL"
    return CaptureVerdict(True, label + suffix, errors, warnings,
                          counts, synthetic,
                          synthetic is False and label == "COMPLETE")

def dump_capture(doc):
    """Canonical JSON text for the sheet (sorted keys, trailing
    newline). Validates first: an INVALID sheet is never written as
    if it were evidence."""
    verdict = validate_capture(doc)
    if not verdict.ok:
        raise ValueError(f"refusing to dump INVALID capture: "
                         f"{verdict.errors}")
    return json.dumps(doc, indent=2, sort_keys=True) + "\n"

def load_capture(text):
    """Parse + validate. Returns (doc, verdict). Phase 6: size cap,
    duplicate-key and NaN/Infinity-constant refusal, clean
    ValueError on deep nesting instead of RecursionError."""
    if isinstance(text, (bytes, bytearray)):
        text = bytes(text).decode("utf-8")
    if not isinstance(text, str) or len(text) > 16 * 1024 * 1024:
        raise ValueError("capture text must be str <=16 MiB")
    def no_dupes(pairs):
        obj = {}
        for k, v in pairs:
            if k in obj:
                raise ValueError(f"duplicate key {k!r} in capture JSON")
            obj[k] = v
        return obj
    def no_const(name):
        raise ValueError(f"non-JSON constant {name} in capture")
    try:
        doc = json.loads(text, object_pairs_hook=no_dupes,
                         parse_constant=no_const)
    except RecursionError:
        raise ValueError("capture JSON nested too deeply")
    return doc, validate_capture(doc)

# ----------------------------------------------------------------------
# 3. Seeded scenario fuzz
# ----------------------------------------------------------------------

@dataclass
class FuzzSummary:
    seed: int
    cases: int
    wire_requests: int
    status_totals: dict
    pass_scan_pass: int
    pass_scan_fail: int
    partial_cases: int
    violations: list = field(default_factory=list)

    @property
    def ok(self):
        return not self.violations

def fuzz_scenarios(seed=20261213, cases=250):
    """Random silence/refusal/fault/pending/flaky patterns, two full
    scans + one cancelled partial per case. Invariants checked per
    case (violations collected, never raised, so one bad case cannot
    hide the rest): 0x50 never asked; every wire request read-only;
    36 unique results with DME 0x12/0x13 separate and tracking ground
    truth independently; second scan asks all 36 again (no
    learned-skip); counts sum to 36; PASS-SCAN verdict matches an
    independent recomputation; cancelled scan is partial, labelled
    PARTIAL, and never PASS-SCAN."""
    if isinstance(cases, bool) or not isinstance(cases, int) \
            or not 1 <= cases <= 5000:
        raise ValueError("cases must be an int in 1..5000 "
                         "(each case is 3 full scans; unbounded "
                         "cases park the caller)")
    rng = random.Random(seed)
    summary = FuzzSummary(seed, cases, 0,
                          {"ok": 0, "faults": 0, "no-answer": 0,
                           "refused": 0}, 0, 0, 0)
    all_addrs = {e.address for e in registry.ECUS}
    for case in range(cases):
        ecus, truth = {}, {}
        for ecu in registry.ECUS:
            roll = rng.random()
            sim_ecu = sim.SimEcu()
            if roll < 0.12:
                sim_ecu.silent = True; truth[ecu.address] = "no-answer"
            elif roll < 0.20:
                sim_ecu.refuse_nrc = rng.choice((0x31, 0x22, 0x33))
                truth[ecu.address] = "refused"
            elif roll < 0.45:
                n = rng.randint(1, 3)
                sim_ecu.dtcs = [(f"{rng.randrange(0x1000000):06X}",
                                 rng.choice((0x2F, 0xAF, 0x08)))
                                for _ in range(n)]
                # Duplicate DTC records refuse the ECU (D17-07);
                # keep truth honest by deduping the pattern.
                sim_ecu.dtcs = list(dict.fromkeys(sim_ecu.dtcs))
                truth[ecu.address] = "faults"
            else:
                truth[ecu.address] = "ok"
            if truth[ecu.address] in ("ok", "faults"):
                if rng.random() < 0.15:
                    sim_ecu.pending = 1      # 0x78 then answer
                elif rng.random() < 0.15:
                    sim_ecu.flaky_timeouts = 1  # retry answers
            ecus[ecu.address] = sim_ecu

        reports, logs = [], []
        for _ in range(2):
            # Fresh SimEcu state per scan (pending/flaky are consumed)
            # but the same pattern: rebuild from truth + pattern.
            fresh = {}
            for addr, s in ecus.items():
                clone = sim.SimEcu(dtcs=list(s.dtcs), silent=s.silent,
                                   refuse_nrc=s.refuse_nrc,
                                   pending=s.pending,
                                   flaky_timeouts=s.flaky_timeouts)
                fresh[addr] = clone
            transport = sim.SimTransport(fresh)
            reports.append(scan.ScanEngine(transport).scan())
            logs.append(transport.log)
        summary.wire_requests += sum(len(log) for log in logs)

        def violate(msg):
            summary.violations.append(f"case {case}: {msg}")

        for log in logs:
            if any(addr == 0x50 for addr, _ in log):
                violate("wrong KAFAS 0x50 asked")
            if not all(_is_read_only(uds) for _, uds in log):
                violate("non-read-only wire request")
            if {addr for addr, _ in log} != all_addrs:
                violate("scan did not ask all 36 ECUs "
                        "(learned-skip or dropped ECU)")
        for report in reports:
            addrs = [r.address for r in report.results]
            if len(addrs) != 36 or len(set(addrs)) != 36:
                violate(f"results {len(addrs)} unique "
                        f"{len(set(addrs))}, want 36/36")
            got = {r.address: r.status for r in report.results}
            if got != truth:
                bad = {a: (truth[a], got.get(a)) for a in truth
                       if truth[a] != got.get(a)}
                violate(f"statuses diverge from ground truth {bad}")
            if 0x12 not in got or 0x13 not in got:
                violate("twin DME merged or missing")
            if sum(1 for _ in report.results) != sum(
                    len(report.by_status(s)) for s in summary.status_totals):
                violate("status counts do not sum to 36")
        for status in summary.status_totals:
            summary.status_totals[status] += len(
                reports[0].by_status(status))

        gate_ok = all(truth[a] in ("ok", "faults")
                      for a in bench.GATE_TARGETS + (bench.HU_SELF,))
        verdict_ok, _ = bench.evaluate_pass_scan(reports[0])
        if verdict_ok != gate_ok:
            violate(f"PASS-SCAN {verdict_ok} != independent {gate_ok}")
        if verdict_ok:
            summary.pass_scan_pass += 1
        else:
            summary.pass_scan_fail += 1

        # Cancelled partial: cancel before ECU k (seeded), must stay
        # labelled partial and can never PASS-SCAN.
        k = rng.randrange(36)
        calls = {"n": 0}
        def cancel(k=k, calls=calls):
            calls["n"] += 1
            return calls["n"] > k
        fresh = {addr: sim.SimEcu(dtcs=list(s.dtcs), silent=s.silent,
                                  refuse_nrc=s.refuse_nrc)
                 for addr, s in ecus.items()}
        transport = sim.SimTransport(fresh)
        partial_report = scan.ScanEngine(transport).scan(cancel=cancel)
        summary.wire_requests += len(transport.log)
        summary.partial_cases += 1
        if not partial_report.partial \
                or "PARTIAL" not in partial_report.render() \
                or len(partial_report.results) != k:
            violate(f"cancel at {k}: partial={partial_report.partial} "
                    f"results={len(partial_report.results)}")
        if bench.evaluate_pass_scan(partial_report)[0]:
            violate("partial report passed PASS-SCAN")
        if any(addr == 0x50 for addr, _ in transport.log):
            violate("wrong KAFAS 0x50 asked in partial scan")
    return summary
