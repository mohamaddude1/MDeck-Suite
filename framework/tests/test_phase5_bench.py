"""Phase 5 Team 1: bench scenario library + guardrails (voltage abort,
VIN masking, accent revert, SaveDiag cap). Host only, no car, no
sockets: bench scenarios are deterministic and seeded, guardrails are
pure logic. QA hooks: every scenario's expected table lives in
docs/bench-scenarios.md and is asserted here by counts + check labels,
so a doc/code drift fails a test."""
import math, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from mdeck import bench, guardrails as g, scan

class BenchScenarios(unittest.TestCase):
    EXPECTED = {  # docs/bench-scenarios.md tables, exact
        "healthy-f90":        {"ok": 36, "faults": 0, "no-answer": 0, "refused": 0},
        "recorded-pattern":   {"ok": 31, "faults": 2, "no-answer": 2, "refused": 1},
        "faulting-hu-canbox": {"ok": 31, "faults": 2, "no-answer": 3, "refused": 0},
        "silent-kafas":       {"ok": 35, "faults": 0, "no-answer": 1, "refused": 0},
        "twin-dme-imbalance": {"ok": 36, "faults": 0, "no-answer": 0, "refused": 0},
        "gateway-busy":       {"ok": 17, "faults": 0, "no-answer": 0, "refused": 0},
        "nbt-aad-active":     {"ok": 36, "faults": 0, "no-answer": 0, "refused": 0},
        "voltage-sag":        {"ok": 10, "faults": 0, "no-answer": 0, "refused": 0},
    }

    def test_all_scenarios_pass_with_expected_counts(self):
        results = bench.run_all()
        self.assertEqual([r.name for r in results], list(self.EXPECTED))
        for r in results:
            with self.subTest(scenario=r.name):
                self.assertEqual(r.counts, self.EXPECTED[r.name])
                self.assertTrue(r.ok, [c for c in r.checks if not c[1]])

    def test_deterministic_same_seed_same_result(self):
        for name in bench.SCENARIOS:
            a, b = bench.run_scenario(name), bench.run_scenario(name)
            self.assertEqual((a.counts, a.render, a.wire_log),
                             (b.counts, b.render, b.wire_log), name)

    def test_every_wire_request_read_only_and_no_wrong_kafas(self):
        for r in bench.run_all():
            for ecu, uds in r.wire_log:
                scan.check_read_only(uds)  # raises on any write byte
                self.assertNotEqual(ecu, 0x50, r.name)

    def test_unknown_scenario_refused(self):
        with self.assertRaises(ValueError):
            bench.run_scenario("healthy-ish")

    def test_pass_scan_needs_three_runs_and_stable_dtcs(self):
        healthy = bench.run_scenario("healthy-f90")
        self.assertTrue(healthy.ok)
        from mdeck import sim
        _, rep = bench._run_scan(bench._healthy_ecus())
        self.assertFalse(bench.evaluate_pass_scan_3([rep, rep])[0])
        ecus = bench._healthy_ecus(); ecus[0x40].dtcs = [("804415", 0x2F)]
        _, rep_fault = bench._run_scan(ecus)
        _, rep3 = bench._run_scan(bench._healthy_ecus())
        ok, why = bench.evaluate_pass_scan_3([rep, rep_fault, rep3])
        self.assertFalse(ok)          # intermittent DTC set = FAIL
        self.assertIn("differ", why)
        # A gate target refusing (not just silent) also fails.
        ecus = bench._healthy_ecus(); ecus[0x12].refuse_nrc = 0x31
        _, rep_ref = bench._run_scan(ecus)
        ok, missing = bench.evaluate_pass_scan(rep_ref)
        self.assertFalse(ok); self.assertEqual(missing, [0x12])

class VoltageGuardrail(unittest.TestCase):
    def test_decode_dad6_proven_scaling_and_sanity(self):
        self.assertEqual(g.decode_dad6(bytes([0x00, 132])), 13.2)
        self.assertIsNone(g.decode_dad6(bytes([0x00, 70])))    # 7.0 V
        self.assertIsNone(g.decode_dad6(bytes([0x00, 180])))   # 18.0 V
        self.assertIsNone(g.decode_dad6(b"\x84"))
        self.assertIsNone(g.decode_dad6("13.2"))
        self.assertIsNone(g.decode_dad6(None))

    def test_unknown_stale_nan_all_abort_fail_closed(self):
        for volts, t, now in [(None, 0, 0), (math.nan, 0, 0),
                              (math.inf, 0, 0), (13.2, 0, 999),
                              (13.2, 5, 0), (True, 0, 0), (7.5, 0, 0)]:
            guard = g.VoltageGuard()
            ok, _ = guard.check(volts, t, now)
            self.assertFalse(ok, (volts, t, now))
            self.assertTrue(guard.aborted)

    def test_sag_abort_hysteresis_no_auto_resume(self):
        guard = g.VoltageGuard()
        self.assertTrue(guard.check(13.2, 0, 0)[0])
        self.assertFalse(guard.check(12.39, 0, 0)[0])
        self.assertFalse(guard.check(12.4, 0, 0)[0])   # in hysteresis band
        self.assertFalse(guard.check(12.69, 0, 0)[0])
        ok, why = guard.check(12.7, 0, 0)
        self.assertTrue(ok); self.assertIn("new scan", why)

    def test_config_validation(self):
        with self.assertRaises(ValueError):
            g.VoltageConfig(abort_below_v=12.7, resume_at_or_above_v=12.4)
        with self.assertRaises(ValueError):
            g.VoltageConfig(abort_below_v=math.nan)
        with self.assertRaises(ValueError):
            g.VoltageConfig(max_sample_age_s=0)

class VinMasking(unittest.TestCase):
    FAKE = "WBS" + "1" * 11 + "123"   # synthetic shape, not a real VIN

    def test_mask_shape(self):
        self.assertEqual(g.mask_vin(self.FAKE), "WBS***********123")
        self.assertEqual(g.mask_vin(self.FAKE.lower()), "WBS***********123")
        self.assertEqual(g.mask_vin(self.FAKE.encode()), "WBS***********123")

    def test_malformed_fully_masked(self):
        for bad in ["short", "", None, 12345, "WBS" + "I" * 14,
                    b"\xff" * 17, self.FAKE + "X"]:
            self.assertEqual(g.mask_vin(bad), "*" * 17, bad)

    def test_scrub_free_text(self):
        text = f"ident vin={self.FAKE} other {self.FAKE} end"
        scrubbed, n = g.scrub_vins(text)
        self.assertEqual(n, 2)
        self.assertNotIn(self.FAKE, scrubbed)
        self.assertIn("WBS***********123", scrubbed)
        self.assertEqual(g.scrub_vins("no vin here"), ("no vin here", 0))
        with self.assertRaises(ValueError):
            g.scrub_vins(None)

    def test_local_match_bool_only(self):
        self.assertTrue(g.vin_matches_local(self.FAKE, self.FAKE.lower()))
        self.assertFalse(g.vin_matches_local(self.FAKE, "WBS" + "2" * 14))
        self.assertFalse(g.vin_matches_local(None, self.FAKE))

class AccentRevert(unittest.TestCase):
    def test_apply_refused_without_factory_backup(self):
        guard = g.AccentRevertGuard()
        ok, why = guard.apply(factory_backup_verified=False)
        self.assertFalse(ok); self.assertFalse(guard.armed)
        self.assertIn("backup", why)
        self.assertTrue(guard.apply(factory_backup_verified=True)[0])
        self.assertTrue(guard.armed)

    def test_three_failed_starts_restore_on_next(self):
        guard = g.AccentRevertGuard()
        guard.apply(True)
        # Upstream semantics: starts 1-3 counted, 4th start restores
        # (pending>=3 checked before increment, picture_guard.h).
        self.assertEqual([guard.on_start() for _ in range(4)],
                         [False, False, False, True])

    def test_three_healthy_starts_end_probation(self):
        guard = g.AccentRevertGuard()
        guard.apply(True)
        for _ in range(3):
            self.assertFalse(guard.on_start())
            done = guard.on_healthy(60000)
        self.assertTrue(done); self.assertFalse(guard.armed)
        self.assertFalse(guard.on_start())  # no probation, no restore

    def test_short_start_is_not_healthy_and_resets_pending(self):
        guard = g.AccentRevertGuard()
        guard.apply(True)
        guard.on_start(); guard.on_start()
        self.assertFalse(guard.on_healthy(59999))
        self.assertEqual(guard.pending, 2)
        guard.on_healthy(60000)
        self.assertEqual((guard.pending, guard.healthy), (0, 1))

    def test_manual_restore_ends_probation(self):
        guard = g.AccentRevertGuard()
        guard.apply(True); guard.on_start()
        guard.restore()
        self.assertFalse(guard.armed)
        self.assertEqual(guard.serialize(), "")

    def test_parse_corrupt_counts_as_fresh_probation(self):
        self.assertFalse(g.AccentRevertGuard.parse(None).armed)
        self.assertFalse(g.AccentRevertGuard.parse("").armed)
        corrupt = g.AccentRevertGuard.parse("garbage")
        self.assertTrue(corrupt.armed)
        self.assertEqual((corrupt.pending, corrupt.healthy), (0, 0))
        self.assertTrue(g.AccentRevertGuard.parse(
            "pending=9999 healthy=0\n").armed)
        good = g.AccentRevertGuard.parse("pending=2 healthy=1\n")
        self.assertEqual((good.pending, good.healthy, good.armed),
                         (2, 1, True))
        guard = g.AccentRevertGuard(); guard.apply(True); guard.on_start()
        self.assertEqual(g.AccentRevertGuard.parse(guard.serialize()).pending, 1)

class SaveDiagCap(unittest.TestCase):
    def test_upstream_numbers_not_15mb(self):
        self.assertEqual(g.SAVEDIAG_CAP_BYTES, 3072 * 1024)
        self.assertEqual(g.SAVEDIAG_FLOOR_FREE_BYTES, 102400 * 1024)
        self.assertEqual(g.SAVEDIAG_MAX_SNAPSHOTS, 5)

    def test_low_or_unknown_free_space_refused(self):
        for free in [0, g.SAVEDIAG_FLOOR_FREE_BYTES - 1, None, math.nan]:
            plan = g.plan_savediag(free, 0, [100])
            self.assertFalse(plan.ok, free)
            self.assertEqual(plan.delete_oldest, 0)

    def test_rotation_keeps_at_most_five(self):
        free = g.SAVEDIAG_FLOOR_FREE_BYTES
        self.assertEqual(g.plan_savediag(free, 0).delete_oldest, 0)
        self.assertEqual(g.plan_savediag(free, 4).delete_oldest, 0)
        self.assertEqual(g.plan_savediag(free, 5).delete_oldest, 1)
        self.assertEqual(g.plan_savediag(free, 9).delete_oldest, 5)

    def test_cap_stops_sections_with_closing_reserve(self):
        free = g.SAVEDIAG_FLOOR_FREE_BYTES
        budget = g.SAVEDIAG_CAP_BYTES - g.SAVEDIAG_CLOSING_RESERVE_BYTES
        plan = g.plan_savediag(free, 0, [budget])
        self.assertTrue(plan.ok); self.assertFalse(plan.stopped_full)
        plan = g.plan_savediag(free, 0, [budget, 1])
        self.assertTrue(plan.stopped_full)
        self.assertEqual(plan.section_budget_bytes, budget)

    def test_bad_inputs_raise(self):
        with self.assertRaises(ValueError):
            g.plan_savediag(g.SAVEDIAG_FLOOR_FREE_BYTES, -1)
        with self.assertRaises(ValueError):
            g.plan_savediag(g.SAVEDIAG_FLOOR_FREE_BYTES, 0, [-5])

if __name__ == "__main__":
    unittest.main()
