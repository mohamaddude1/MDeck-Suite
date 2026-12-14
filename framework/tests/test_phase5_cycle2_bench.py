"""Phase 5 cycle 2 Team 1: tabletop rehearsal of the parked session,
S63 DID-capture dry-run validator, seeded scenario fuzz.
Host only, deterministic, synthetic data only. Exact counts here are
mirrored in docs/bench-scenarios.md (cycle-2 appendix) and the
rehearsal matrix in docs/parked-session.md; drift fails a test."""
import copy, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from mdeck import bench, rehearsal as r, scan

class TabletopMatrix(unittest.TestCase):
    EXPECTED_DECISIONS = [
        "CONTINUE", "CONTINUE", "CONTINUE", "CONTINUE",      # Block 0
        "CONTINUE", "CONTINUE",                              # Block 1
        "CONTINUE", "ABORT_SESSION",                         # Block 2
        "CONTINUE", "CONTINUE", "CONTINUE", "FAIL_VERDICT_STOP",  # Block 3
        "CONTINUE", "CONTINUE",                              # Block 4
        "CONTINUE", "CONTINUE", "CONTINUE", "CONTINUE", "CONTINUE",  # 5
        "CONTINUE",                                          # Block 6
        "CONTINUE", "CONTINUE",                              # Block 7
    ]

    def test_all_22_steps_execute_with_expected_decisions(self):
        rows = r.run_tabletop()
        self.assertEqual(len(rows), 22)
        self.assertEqual([row.decision for row in rows],
                         self.EXPECTED_DECISIONS)
        self.assertTrue(all(row.ok for row in rows),
                        [(row.step_id, row.observed) for row in rows
                         if not row.ok])
        self.assertEqual({row.step_id.split(".")[0] for row in rows},
                         {str(n) for n in range(8)})  # Blocks 0-7

    def test_automated_rows_name_real_bench_scenarios(self):
        for step in r.STEPS:
            self.assertIn(step.scenario,
                          set(bench.SCENARIOS) | {"manual-evidence"},
                          step.step_id)
            self.assertIn(step.decision, r.DECISIONS, step.step_id)
            self.assertIn(step.deviation_decision, r.DECISIONS, step.step_id)
            self.assertTrue(step.expected_evidence, step.step_id)

    def test_missing_evidence_holds_instead_of_continuing(self):
        rows = {row.step_id: row for row in r.run_tabletop(evidence={})}
        self.assertEqual(rows["0.2"].decision, r.HOLD)
        self.assertEqual(rows["7.2"].decision, r.HOLD)
        self.assertEqual(rows["1.2"].decision, r.NO_GO_INSTALL)
        self.assertEqual(rows["4.1"].decision, r.CONTINUE_WITH_FINDING)
        # Automated rows are unaffected by the evidence bundle.
        self.assertEqual(rows["3.3"].decision, r.CONTINUE)

    def test_mileages_cannot_show_note_is_valid_evidence(self):
        ok, missing = r.validate_evidence(
            "mileages", {"tool_cannot_show": True})
        self.assertTrue(ok, missing)
        ok, missing = r.validate_evidence("mileages", {})
        self.assertFalse(ok)
        self.assertEqual(missing, ["mileages_photographed"])

class DeviationCases(unittest.TestCase):
    EXPECTED = {
        "voltage-sag-mid-probe": "ABORT_SESSION",
        "pass-scan-fail": "FAIL_VERDICT_STOP",
        "gateway-busy": "FAIL_VERDICT_STOP",
        "silent-kafas-not-abort": "CONTINUE_WITH_FINDING",
        "external-baseline-missing-ecus": "ABORT_SESSION",
        "one-dme-silent-did-capture": "STOP_BLOCK",
        "connector-block-clash": "NO_GO_INSTALL_PLANNING",
        "touch-ignored-surface": "CONTINUE_WITH_FINDING",
    }

    def test_all_eight_deviation_paths_trigger_exactly(self):
        cases = r.run_deviation_cases()
        self.assertEqual({c.name: c.decision for c in cases}, self.EXPECTED)
        self.assertTrue(all(c.ok for c in cases))

    def test_voltage_sag_mid_probe_never_asks_remaining_gates(self):
        sag = r.voltage_sag_mid_probe(sag_after=3)
        self.assertEqual(sag["asked"], [0x10, 0x60, 0x40])
        self.assertEqual(sag["never_asked"], [0x12, 0x13, 0x63])
        self.assertTrue(sag["partial"] and sag["partial_labelled"])
        self.assertFalse(sag["pass_scan"])     # partial can never pass
        self.assertTrue(sag["wire_read_only"])
        self.assertIn("UNVERIFIED", sag["abort_why"])
        # Sag before the first ECU: nothing asked at all.
        sag0 = r.voltage_sag_mid_probe(sag_after=0)
        self.assertEqual(sag0["asked"], [])
        self.assertEqual(len(sag0["never_asked"]), 6)
        # No sag: full probe, not partial, PASS-SCAN passes.
        full = r.voltage_sag_mid_probe(sag_after=6)
        self.assertFalse(full["partial"])
        self.assertTrue(full["pass_scan"])

    def test_silent_kafas_is_finding_not_abort(self):
        case = {c.name: c for c in r.run_deviation_cases()}[
            "silent-kafas-not-abort"]
        self.assertEqual(case.decision, r.CONTINUE_WITH_FINDING)
        self.assertEqual(case.detail["counts"],
                         {"ok": 35, "faults": 0, "no-answer": 1,
                          "refused": 0})

class DidCaptureDryRun(unittest.TestCase):
    def test_synthetic_sheet_complete_both_banks_both_states(self):
        doc = r.synthetic_capture()
        verdict = r.validate_capture(doc)
        self.assertTrue(verdict.ok, verdict.errors)
        self.assertEqual(verdict.label, "COMPLETE-SYNTHETIC")
        self.assertEqual(verdict.counts,
                         {"records": 84, "coverage_cells": 84,
                          "coverage_want": 84, "da2e_positions": 4,
                          "states": 2})
        self.assertEqual(verdict.warnings, [])
        self.assertTrue(doc["synthetic"])
        self.assertEqual(doc["vin_masked"], "XXX***********000")
        # Sided throughout, scalings never verified by a dry-run.
        for rec in doc["records"]:
            self.assertEqual(rec["side"],
                             {"0x12": "right", "0x13": "left"}[rec["bank"]])
            self.assertEqual(rec["scaling_status"], "UNVERIFIED")
            self.assertEqual(rec["reply_len"],
                             3 + len(rec["raw_hex"]) // 2)
        # Banks are separate captures, not copies of each other.
        pairs = {}
        for rec in doc["records"]:
            pairs.setdefault((rec["state"], rec["did"]), {})[
                rec["bank"]] = rec["raw_hex"]
        self.assertEqual(len(pairs), 42)       # 2 states x 21 DIDs
        self.assertTrue(any(v["0x12"] != v["0x13"]
                            for v in pairs.values()))

    def test_dump_load_roundtrip_and_determinism(self):
        doc = r.synthetic_capture()
        self.assertEqual(doc, r.synthetic_capture())   # seeded
        loaded, verdict = r.load_capture(r.dump_capture(doc))
        self.assertEqual(loaded, doc)
        self.assertEqual(verdict.label, "COMPLETE-SYNTHETIC")

    def test_candidate_decodes_labelled_unverified(self):
        doc = r.synthetic_capture()
        boost = [rec for rec in doc["records"] if rec["did"] == "4205"]
        self.assertEqual(len(boost), 4)        # 2 banks x 2 states
        for rec in boost:
            value = rec["candidate_decodes"]["boost_abs_kpa_raw_div_128"]
            self.assertTrue(90.0 < value < 110.0, rec)  # synthetic idle
            self.assertEqual(rec["scaling_status"], "UNVERIFIED")

    def _mutated(self, fn):
        doc = copy.deepcopy(r.synthetic_capture())
        fn(doc)
        return r.validate_capture(doc)

    def test_unmasked_vin_anywhere_is_invalid(self):
        fake = "WBS" + "0" * 14                # VIN-shaped, not a real VIN
        verdict = self._mutated(lambda d: d.update(vin_masked=fake))
        self.assertEqual(verdict.label, "INVALID-SYNTHETIC")
        verdict = self._mutated(
            lambda d: d["records"][0].update(
                protool={"channel": fake, "value": 1.0}))
        self.assertEqual(verdict.label, "INVALID-SYNTHETIC")
        self.assertTrue(any("unmasked VIN" in e for e in verdict.errors))

    def test_merged_or_missided_bank_is_invalid(self):
        verdict = self._mutated(
            lambda d: d["records"][0].update(bank="0x12/0x13"))
        self.assertEqual(verdict.label, "INVALID-SYNTHETIC")
        verdict = self._mutated(
            lambda d: d["records"][0].update(side="left"))  # 0x12=right
        self.assertEqual(verdict.label, "INVALID-SYNTHETIC")
        self.assertTrue(any("sidedness" in e for e in verdict.errors))

    def test_verified_scaling_claim_is_invalid(self):
        verdict = self._mutated(
            lambda d: d["records"][0].update(scaling_status="VERIFIED"))
        self.assertEqual(verdict.label, "INVALID-SYNTHETIC")

    def test_reply_len_and_raw_mismatch_is_invalid(self):
        verdict = self._mutated(
            lambda d: d["records"][0].update(reply_len=99))
        self.assertEqual(verdict.label, "INVALID-SYNTHETIC")
        verdict = self._mutated(
            lambda d: d["records"][0].update(raw_hex="zz"))
        self.assertEqual(verdict.label, "INVALID-SYNTHETIC")
        verdict = self._mutated(
            lambda d: d["records"][0].update(did="FFFF"))
        self.assertEqual(verdict.label, "INVALID-SYNTHETIC")

    def test_duplicate_record_is_invalid(self):
        verdict = self._mutated(
            lambda d: d["records"].append(dict(d["records"][0])))
        self.assertEqual(verdict.label, "INVALID-SYNTHETIC")
        self.assertTrue(any("duplicate" in e for e in verdict.errors))

    def test_missing_bank_or_da2e_labels_partial_not_invalid(self):
        verdict = self._mutated(lambda d: d.update(records=[
            rec for rec in d["records"] if rec["bank"] == "0x12"]))
        self.assertTrue(verdict.ok, verdict.errors)
        self.assertEqual(verdict.label, "PARTIAL-SYNTHETIC")
        self.assertEqual(verdict.counts["coverage_cells"], 42)
        verdict = self._mutated(lambda d: d.update(da2e=d["da2e"][:2]))
        self.assertEqual(verdict.label, "PARTIAL-SYNTHETIC")
        self.assertTrue(any("DA2E" in w for w in verdict.warnings))

    def test_refused_one_bank_recorded_never_copied(self):
        rounds = [{"state": "A-idle", "voltage_v": 13.2, "records": [
            {"t_s": 0.0, "bank": 0x12, "did": 0x4205,
             "reply": b"\x62\x42\x05\x32\x00"},
            {"t_s": 0.5, "bank": 0x13, "did": 0x4205,
             "reply": b"\x7f\x22\x31"},
        ]}]
        doc = r.build_capture(rounds, vin_masked=None)
        verdict = r.validate_capture(doc)
        self.assertTrue(verdict.ok, verdict.errors)
        self.assertEqual(verdict.label, "PARTIAL-SYNTHETIC")
        refused = [rec for rec in doc["records"]
                   if rec["status"] == "refused"]
        self.assertEqual(len(refused), 1)
        self.assertEqual((refused[0]["bank"], refused[0]["nrc"],
                          refused[0]["raw_hex"]), ("0x13", "31", ""))
        self.assertTrue(any("never copied" in w
                            for w in verdict.warnings))

    def test_parse_did_reply_rejects_wrong_echo_and_merged_bank(self):
        with self.assertRaises(ValueError):
            r.parse_did_reply(0x12, 0x4205, b"\x62\x42\x01\x00\x00")
        with self.assertRaises(ValueError):
            r.parse_did_reply(0x12, 0x4205, b"\x62\x42")
        with self.assertRaises(ValueError):
            r.parse_did_reply("both", 0x4205, b"\x62\x42\x05\x00\x00")
        with self.assertRaises(ValueError):
            r.parse_did_reply(0x40, 0x4205, b"\x62\x42\x05\x00\x00")
        parsed = r.parse_did_reply(0x13, 0x586F, b"\x62\x58\x6f\x09\xc4")
        self.assertEqual(parsed["candidate_decodes"]
                         ["oil_pressure_bar_s16_x_0.001"], 2.5)

    def test_4300_one_byte_reply_warns_length_trap(self):
        rounds = [{"state": "A-idle", "voltage_v": 13.2, "records": [
            {"t_s": 0.0, "bank": 0x12, "did": 0x4300,
             "reply": b"\x62\x43\x00\x64"},
        ]}]
        verdict = r.validate_capture(r.build_capture(rounds))
        self.assertTrue(verdict.ok, verdict.errors)
        self.assertTrue(any("length trap" in w for w in verdict.warnings))

    def test_invalid_sheet_refuses_dump(self):
        doc = r.synthetic_capture()
        doc["records"][0]["scaling_status"] = "VERIFIED"
        with self.assertRaises(ValueError):
            r.dump_capture(doc)

class ScenarioFuzz(unittest.TestCase):
    # Exact seeded totals (seed 20261213, 250 cases x 2 full scans
    # + 1 cancelled partial). Mirrored in docs/bench-scenarios.md.
    EXPECTED = {"wire_requests": 45996,
                "status_totals": {"ok": 4879, "faults": 2276,
                                  "no-answer": 1093, "refused": 752},
                "pass_scan_pass": 59, "pass_scan_fail": 191,
                "partial_cases": 250}

    def test_fuzz_exact_counts_and_no_violations(self):
        summary = r.fuzz_scenarios()
        self.assertTrue(summary.ok, summary.violations[:5])
        self.assertEqual(summary.cases, 250)
        for key, want in self.EXPECTED.items():
            self.assertEqual(getattr(summary, key), want, key)
        self.assertEqual(sum(summary.status_totals.values()), 250 * 36)

    def test_fuzz_deterministic_and_seed_sensitive(self):
        self.assertEqual(r.fuzz_scenarios(cases=25),
                         r.fuzz_scenarios(cases=25))
        other = r.fuzz_scenarios(seed=7, cases=25)
        self.assertTrue(other.ok, other.violations[:5])
        self.assertNotEqual(other.status_totals,
                            r.fuzz_scenarios(cases=25).status_totals)

    def test_fuzz_rejects_bad_case_count(self):
        for bad in (0, -1, True, "250"):
            with self.assertRaises(ValueError):
                r.fuzz_scenarios(cases=bad)

    def test_capture_dids_are_not_sendable_by_scan_allowlist(self):
        # The dry-run parses replies; it must never become a sender.
        # Every capture DID is outside scan's ident-only 22 allowlist.
        for did in r.CAPTURE_DIDS + (0xDA2E, 0xDAD6):
            with self.assertRaises(scan.ReadOnlyViolation):
                scan.check_read_only(bytes([0x22, did >> 8, did & 0xFF]))

if __name__ == "__main__":
    unittest.main()
