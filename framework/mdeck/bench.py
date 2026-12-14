"""Phase 5 bench: mock-gateway scenario library, executable with no car.

Each scenario drives the existing host logic (sim.SimTransport +
scan.ScanEngine + f90logic.ScanPlan/BankBalanceMonitor + guardrails)
through one named car pattern and returns a BenchResult with the
expected outcome baked in as checks, so docs/bench-scenarios.md tables
and tests/test_phase5_bench.py assert the same numbers. Deterministic:
fixed seeds, in-process transport, no sockets, no clock reads (all
times are scenario constants), no VIN, no BMW data -- DTCs are the two
already recorded for this car (BDC 804415, HU B7F8E5, both st2F after
the Dec 13 ISTA clear) plus clearly synthetic patterns.

Patterns are models, not car facts: e.g. faulting-hu-canbox encodes
the *symptom shape* (nav/service missing in the HU, some ECUs not
answering from the HU view) so the PASS-SCAN verdict logic can be
rehearsed; which ECUs are silent there is a bench choice, labelled
synthetic, and the parked session (docs/parked-session.md) is what
replaces it with evidence.

Cross-build basis (pinned clones): OwlDrive's mock-gateway harness
(tests/mock/test_healthdeck_gateway.py, adopted by sim.py) is the
pattern; CalgonDD/iDriveDeck have host tests for workers/pages but no
whole-gateway scenario library, and neither models twin-DME balance,
gateway-busy refusal, NBT-AAD coexistence or voltage abort -- those
scenarios exist because MDeck added that logic (f90logic/guardrails).
Read-only throughout: every wire request in every scenario must pass
scan.check_read_only, and 0x50 (wrong KAFAS) is never asked.
"""
import random
from dataclasses import dataclass, field

from . import f90logic, guardrails, registry, scan, sim

GATE_TARGETS = (0x10, 0x60, 0x40, 0x12, 0x13)  # f90-profile s6.2 order
HU_SELF = 0x63

def evaluate_pass_scan(report):
    """PASS-SCAN verdict for ONE probe run (f90-profile s6.3): every
    gate target answered 19 02 positively (ok or faults; a refusal or
    silence fails), HU self control answered. Three runs must all pass
    -- see evaluate_pass_scan_3. PASS-CLUSTER is separate and is never
    inferred here."""
    # QA p5: a partial report, or duplicate addresses (dict last-wins
    # hid a no-answer behind a later ok), can never pass. This is the
    # gate-answer sub-check only: ident consistency, external-baseline
    # DTC match, lease/gateway-error evidence (f90-profile s6.3) are
    # session evidence this function does not see and must not imply.
    if getattr(report, "partial", False):
        return False, list(GATE_TARGETS + (HU_SELF,))
    # Phase 6: a malformed report object (None, unhashable address,
    # missing results) is a FAIL verdict, not a crash -- PASS-SCAN
    # is a gate, gates fail closed.
    try:
        results = list(report.results)
        addrs = [r.address for r in results]
        if any(isinstance(a, bool) or not isinstance(a, int)
               for a in addrs):
            return False, list(GATE_TARGETS + (HU_SELF,))
    except (AttributeError, TypeError):
        return False, list(GATE_TARGETS + (HU_SELF,))
    if len(addrs) != len(set(addrs)):
        return False, sorted({a for a in addrs if addrs.count(a) > 1})
    by_addr = {r.address: r.status for r in results}
    missing = [a for a in GATE_TARGETS + (HU_SELF,)
               if by_addr.get(a) not in ("ok", "faults")]
    return (not missing, missing)

def evaluate_pass_scan_3(reports):
    """3/3 runs (as-is, after HU reboot, after sleep/wake). Fewer than
    3 runs can never pass; DTC sets must match across runs per ECU."""
    if not isinstance(reports, (list, tuple)) or len(reports) != 3:
        return False, "PASS-SCAN needs exactly 3 runs"
    if len({id(r) for r in reports}) != 3:
        return False, "PASS-SCAN needs 3 independent runs, not one report x3"
    for i, rep in enumerate(reports):
        ok, missing = evaluate_pass_scan(rep)
        if not ok:
            return False, (f"run {i + 1} fails: gate targets not "
                           f"answering {[hex(a) for a in missing]}")
    dtc_sets = [{r.address: tuple(sorted(r.dtcs)) for r in rep.results}
                for rep in reports]
    if not (dtc_sets[0] == dtc_sets[1] == dtc_sets[2]):
        return False, "DTC sets differ across runs (intermittent = FAIL)"
    return True, "PASS-SCAN 3/3 (PASS-CLUSTER still separate)"

@dataclass
class BenchResult:
    name: str
    seed: int
    counts: dict                 # status -> n, over the headline scan
    checks: list = field(default_factory=list)  # (label, passed, detail)
    render: str = ""
    wire_log: list = field(default_factory=list)  # (ecu, uds) headline scan

    @property
    def ok(self):
        return bool(self.checks) and all(p for _, p, _ in self.checks)

    def check(self, label, passed, detail=""):
        self.checks.append((label, bool(passed), detail))
        return passed

def _healthy_ecus():
    ecus = {e.address: sim.SimEcu() for e in registry.ECUS}
    ecus[0x12].ident = {0xF197: b"DME8FF_R"}
    ecus[0x13].ident = {0xF197: b"DME8FF_L"}
    return ecus

def _run_scan(ecus, mode="full", ident=False, **kw):
    transport = sim.SimTransport(ecus)
    report = scan.ScanEngine(transport, ident=ident).scan(mode=mode, **kw)
    return transport, report

def _counts(report):
    return {s: len(report.by_status(s))
            for s in ("ok", "faults", "no-answer", "refused")}

def _common_checks(res, transport):
    res.check("read-only wire log",
              all(_is_read_only(uds) for _, uds in transport.log),
              f"{len(transport.log)} requests, all allowlisted")
    res.check("wrong KAFAS 0x50 never asked",
              all(ecu != 0x50 for ecu, _ in transport.log))

def _is_read_only(uds):
    try:
        scan.check_read_only(uds)
        return True
    except scan.ReadOnlyViolation:
        return False

# ----------------------------------------------------------------------
# Scenarios. Each returns a BenchResult; expected counts are asserted
# in the checks and mirrored in docs/bench-scenarios.md.
# ----------------------------------------------------------------------

def _healthy(seed):
    transport, report = _run_scan(_healthy_ecus(), ident=True)
    res = BenchResult("healthy-f90", seed, _counts(report),
                      render=report.render(), wire_log=transport.log)
    res.check("36/36 ok", res.counts == {"ok": 36, "faults": 0,
                                         "no-answer": 0, "refused": 0},
              str(res.counts))
    ok, missing = evaluate_pass_scan(report)
    res.check("PASS-SCAN single run passes", ok, f"missing={missing}")
    reps = [report] + [_run_scan(_healthy_ecus(), ident=True)[1]
                       for _ in range(2)]
    ok3, why = evaluate_pass_scan_3(reps)
    res.check("PASS-SCAN 3/3 independent runs pass", ok3, why)
    ident = {r.address: r.ident.get("F197") for r in report.results}
    res.check("twin DME ident distinct and sided",
              ident[0x12] != ident[0x13]
              and ident[0x12] == b"DME8FF_R".hex()
              and ident[0x13] == b"DME8FF_L".hex())
    _common_checks(res, transport)
    return res

def _recorded(seed):
    """Anchor: sim.f90_fixture, the recorded Dec-13 pattern."""
    transport, report = _run_scan(sim.f90_fixture())
    res = BenchResult("recorded-pattern", seed, _counts(report),
                      render=report.render(), wire_log=transport.log)
    res.check("31 ok / 2 faults / 2 no-answer / 1 refused",
              res.counts == {"ok": 31, "faults": 2,
                             "no-answer": 2, "refused": 1}, str(res.counts))
    faults = {r.address: r.dtcs for r in report.by_status("faults")}
    res.check("recorded faults BDC 804415 + HU B7F8E5 st2F",
              faults == {0x40: [("804415", 0x2F)],
                         0x63: [("B7F8E5", 0x2F)]}, str(faults))
    res.check("KAFAS 0x5D answers after 0x78 pending",
              {r.address: r.status for r in report.results}[0x5D] == "ok")
    _common_checks(res, transport)
    return res

def _faulting_hu(seed):
    """Synthetic HU-view pattern: nav/service missing shape. HU fault,
    BDC fault, KOMBI/ATM/iDrive-controller silent from the HU view;
    the other 31 answer. Bench choice of silent set, not a car claim."""
    ecus = _healthy_ecus()
    ecus[0x63].dtcs = [("B7F8E5", 0x2F)]
    ecus[0x40].dtcs = [("804415", 0x2F)]
    for addr in (0x60, 0x61, 0x67):
        ecus[addr].silent = True
    transport, report = _run_scan(ecus)
    res = BenchResult("faulting-hu-canbox", seed, _counts(report),
                      render=report.render(), wire_log=transport.log)
    res.check("31 ok / 2 faults / 3 no-answer / 0 refused",
              res.counts == {"ok": 31, "faults": 2,
                             "no-answer": 3, "refused": 0}, str(res.counts))
    ok, missing = evaluate_pass_scan(report)
    res.check("PASS-SCAN fails (KOMBI silent)", not ok and missing == [0x60],
              f"missing={[hex(a) for a in missing]}")
    reps = [report] + [_run_scan(ecus)[1] for _ in range(2)]
    ok3, why = evaluate_pass_scan_3(reps)
    res.check("PASS-SCAN 3/3 fails, install stays off the car", not ok3, why)
    res.check("HU self 0x63 answers (collector path alive)",
              {r.address: r.status for r in report.results}[0x63] == "faults")
    _common_checks(res, transport)
    return res

def _silent_kafas(seed):
    ecus = _healthy_ecus()
    ecus[0x5D].silent = True
    transport, report = _run_scan(ecus)
    res = BenchResult("silent-kafas", seed, _counts(report),
                      render=report.render(), wire_log=transport.log)
    res.check("35 ok / 1 no-answer (KAFAS 0x5D)",
              res.counts == {"ok": 35, "faults": 0,
                             "no-answer": 1, "refused": 0}, str(res.counts))
    # No learned-skip: a second scan asks KAFAS again, and the
    # faulty-only re-scan set is exactly {KAFAS}.
    transport2, report2 = _run_scan(ecus)
    res.check("second scan asks KAFAS again (no learned-skip)",
              any(ecu == 0x5D for ecu, _ in transport2.log)
              and _counts(report2) == res.counts)
    faulty = registry.select("faulty", previous=report.results)
    res.check("faulty-only re-scan = [0x5D] only",
              [e.address for e in faulty] == [0x5D])
    ok, _ = evaluate_pass_scan(report)
    res.check("PASS-SCAN still passes (KAFAS is not a gate target)", ok)
    _common_checks(res, transport)
    return res

def _twin_dme_imbalance(seed):
    rng = random.Random(seed)
    transport, report = _run_scan(_healthy_ecus())
    res = BenchResult("twin-dme-imbalance", seed, _counts(report),
                      render=report.render(), wire_log=transport.log)
    res.check("scan healthy both banks", res.counts["ok"] == 36)
    # Seeded synthetic samples: right bank stronger by ~30 kPa.
    # Scalings UNVERIFIED (4205 corroborated only); this rehearses the
    # balance logic, not a car measurement.
    monitor = f90logic.BankBalanceMonitor()   # alert disabled default
    reading = None
    for i in range(3):
        jitter = rng.uniform(-1.0, 1.0)
        right = f90logic.BankSample(0x12, t=float(i),
                                    boost_abs_kpa=230.0 + jitter,
                                    ambient_kpa=100.0, coolant_c=90.0)
        left = f90logic.BankSample(0x13, t=float(i),
                                   boost_abs_kpa=200.0 + jitter,
                                   ambient_kpa=100.0, coolant_c=90.0)
        reading = monitor.evaluate(right, left, now=float(i))
    res.check("headline = lower bank, never averaged",
              reading.headline_kpa == reading.gauge_left_kpa
              and reading.weaker_bank == 0x13, reading.detail)
    res.check("delta ~30 kPa shown, alert disabled by default",
              abs(reading.delta_abs_kpa - 30.0) < 0.01
              and reading.status == "alert-disabled", reading.status)
    # Enabled-config rehearsal (placeholder thresholds, labelled):
    # warning only after debounce, clears only under hysteresis.
    cfg = f90logic.BalanceConfig(alert_enabled=True)
    mon2 = f90logic.BankBalanceMonitor(cfg)
    statuses = []
    for i in range(3):
        r = f90logic.BankSample(0x12, t=float(i), boost_abs_kpa=230.0,
                                ambient_kpa=100.0, coolant_c=90.0)
        l = f90logic.BankSample(0x13, t=float(i), boost_abs_kpa=200.0,
                                ambient_kpa=100.0, coolant_c=90.0)
        statuses.append(mon2.evaluate(r, l, now=float(i)).status)
    res.check("enabled placeholder config warns after debounce",
              statuses == ["ok", "ok", "warning"], str(statuses))
    stale = mon2.evaluate(
        f90logic.BankSample(0x12, t=10.0, boost_abs_kpa=230.0,
                            ambient_kpa=100.0, coolant_c=90.0),
        f90logic.BankSample(0x13, t=0.0, boost_abs_kpa=200.0,
                            ambient_kpa=100.0, coolant_c=90.0), now=10.0)
    res.check("one bank stale = unknown, no single-bank fallback",
              stale.status == "unknown" and stale.headline_kpa is None)
    _common_checks(res, transport)
    return res

def _gateway_busy(seed):
    plan = f90logic.ScanPlan("full")
    started, why = plan.start(lease_available=False)
    res = BenchResult("gateway-busy", seed,
                      {"ok": 0, "faults": 0, "no-answer": 0, "refused": 0})
    res.check("busy lease refuses, zero ECUs asked, no queue",
              not started and plan.state == "refused"
              and plan.progress == (0, 36) and "busy" in why, why)
    res.check("refused plan does not auto-resume",
              plan.resume()[0] is False)
    # Lease frees: a NEW plan runs the quick scan cleanly.
    transport, report = _run_scan(_healthy_ecus(), mode="quick")
    res.counts = _counts(report)
    res.render, res.wire_log = report.render(), transport.log
    res.check("new plan after busy: quick-17 all ok",
              res.counts == {"ok": 17, "faults": 0,
                             "no-answer": 0, "refused": 0}, str(res.counts))
    _common_checks(res, transport)
    return res

def _nbt_aad_active(seed):
    # One v1 coexistence rule (Phase 13 D-L1): NBT-AAD active =
    # diagnostics busy, no contention (collector + ScanPlan
    # agree).  Once inactive, a NEW plan scans over HSFZ.
    plan = f90logic.ScanPlan("full")
    started, why = plan.start(lease_available=True, transport="HSFZ",
                              nbt_aad_active=True)
    most = f90logic.ScanPlan("full")
    most_started, most_why = most.start(lease_available=True,
                                        transport="MOST",
                                        nbt_aad_active=True)
    idle = f90logic.ScanPlan("full")
    idle_started, idle_why = idle.start(lease_available=True,
                                        transport="HSFZ",
                                        nbt_aad_active=False)
    transport, report = _run_scan(_healthy_ecus())
    res = BenchResult("nbt-aad-active", seed, _counts(report),
                      render=report.render(), wire_log=transport.log)
    res.check("HSFZ scan refused busy with NBT-AAD active "
              "(no contention)",
              not started and "busy" in why
              and "detection-only" in why, why)
    res.check("MOST diagnostics refused (NBT-AAD untouched)",
              not most_started and "MOST" in most_why, most_why)
    res.check("new HSFZ plan runs once NBT-AAD inactive",
              idle_started, idle_why)
    res.check("full scan still 36 ok over HSFZ", res.counts["ok"] == 36)
    res.check("no cluster/HUD sender in wire log (read-only only)",
              all(_is_read_only(uds) for _, uds in transport.log))
    _common_checks(res, transport)
    return res

def _voltage_sag(seed):
    """Guarded scan: voltage healthy for the first 10 ECUs, then sags
    below the (UNVERIFIED) abort threshold. Remaining ECUs are never
    asked; the report is partial and labelled so."""
    ecus = _healthy_ecus()
    transport = sim.SimTransport(ecus)
    engine = scan.ScanEngine(transport)
    guard = guardrails.VoltageGuard()
    asked = {"n": 0}
    def volts_now():
        return 13.2 if asked["n"] < 10 else 11.9   # synthetic sag
    results, partial, abort_why = [], False, ""
    for ecu in registry.ECUS:
        ok, why = guard.check(volts_now(), sample_t=0.0, now=0.0)
        if not ok:
            partial, abort_why = True, why
            break
        results.append(engine.scan_one(ecu))
        asked["n"] += 1
    report = scan.ScanReport(results, partial=partial, mode="full")
    res = BenchResult("voltage-sag", seed, _counts(report),
                      render=report.render(), wire_log=transport.log)
    res.check("10 ECUs scanned, then abort, 26 never asked",
              len(results) == 10 and partial, abort_why)
    res.check("partial labelled partial, never complete",
              report.partial and "PARTIAL" in report.render())
    ok, why = guard.check(12.5, sample_t=0.0, now=0.0)
    res.check("12.5 V does not resume (hysteresis)", not ok, why)
    ok, why = guard.check(12.8, sample_t=0.0, now=0.0)
    res.check("recovery past resume allows a NEW scan only", ok, why)
    _common_checks(res, transport)
    return res

SCENARIOS = {
    "healthy-f90": (20261213, _healthy),
    "recorded-pattern": (20261213, _recorded),
    "faulting-hu-canbox": (20261213, _faulting_hu),
    "silent-kafas": (20261213, _silent_kafas),
    "twin-dme-imbalance": (20261213, _twin_dme_imbalance),
    "gateway-busy": (20261213, _gateway_busy),
    "nbt-aad-active": (20261213, _nbt_aad_active),
    "voltage-sag": (20261213, _voltage_sag),
}

def run_scenario(name):
    if name not in SCENARIOS:
        raise ValueError(f"unknown bench scenario {name!r}; "
                         f"known: {sorted(SCENARIOS)}")
    seed, fn = SCENARIOS[name]
    return fn(seed)

def run_all():
    return [run_scenario(name) for name in SCENARIOS]
