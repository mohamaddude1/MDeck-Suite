"""Phase 12 Team 1: native readiness audit, SDP route evidence,
twin-bank/36 gap matrix, host perf/startup measurement, and the
parity-gap closure vectors (6 previously unexercised mw_* functions).

PC only: no car, no bundle rebuild, no author contact, no purchase.
SDP evidence is checked against the clones in repos/ only; when the
clones are absent that test skips instead of passing silently.
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mdeck import native_readiness as nr  # noqa: E402
from mdeck import payload_config as pc  # noqa: E402
from mdeck import registry, workers as w  # noqa: E402

FW = Path(__file__).resolve().parents[1]
PROJECT = FW.parent

# The six functions Phase 12 found declared+defined in C with no
# harness kind and no shared vector (the parity gap).
CLOSED_GAP = ("mw_witness_read_plan", "mw_da2e_calibration",
              "mw_clear_retry_reread", "mw_flap_probe_actions",
              "mw_lamp_allowed", "mw_cbs_owner")


class TestNativeAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = nr.audit_native()

    def test_workers_every_declared_defined_and_exercised(self):
        u = self.audit["workers"]
        self.assertEqual(u["declared_count"], 62)  # +mw_xdrive_identity P17 fix3
        self.assertEqual(u["defined_count"], 62)
        self.assertEqual(u["declared_not_defined"], [])
        self.assertEqual(u["harness_exercised_count"], 62)
        self.assertEqual(u["declared_not_exercised"], [])
        for fn in CLOSED_GAP:
            self.assertIn(fn, u["harness_exercised"])

    def test_workers_vector_kinds_bidirectional(self):
        u = self.audit["workers"]
        self.assertEqual(u["kinds_without_vectors"], [])
        self.assertEqual(u["vector_kinds_without_harness"], [])
        # 1111 + 78 fix3 + 72 fix2 vectors; unique asserted (R8).
        self.assertEqual(u["vector_total"], 1417)  # +27 P17 fix3 +26 RD17-01
        self.assertEqual(u["vector_unique"], 1058)
        self.assertEqual(len(u["vector_kinds"]), 62)
        for kind, n in (("witness", 1), ("da2ecal", 17),
                        ("clear_retry", 8), ("flapprobe", 26),
                        ("lamp", 26), ("cbs_owner", 13)):  # lamp +6 P20
            self.assertEqual(u["vector_kinds"][kind], n, kind)

    def test_logic_parity_and_edge_only_classification(self):
        u = self.audit["logic"]
        self.assertEqual(u["declared_count"], 25)
        self.assertEqual(u["defined_count"], 25)
        self.assertEqual(u["harness_exercised_count"], 24)
        self.assertEqual(u["declared_not_exercised"],
                         list(nr.LOGIC_EDGE_ONLY))
        self.assertEqual(u["vector_total"], 2843)
        self.assertEqual(u["vector_unique"], 2666)
        self.assertEqual(u["kinds_without_vectors"], [])
        self.assertEqual(u["vector_kinds_without_harness"], [])

    def test_makefile_gates_all_present(self):
        # 15 flag/refusal/nm + 7 Phase 15 M6 needles (R-L3).
        gates = self.audit["makefile_gates"]
        self.assertEqual(len(gates), 28)  # +2 P17, +4 P19
        self.assertTrue(all(g["present"] for g in gates),
                        [g for g in gates if not g["present"]])
        cmake_gates = self.audit["cmake_gates"]
        self.assertEqual(len(cmake_gates), 23)  # +4 P17, +1 P18, +5 P19
        self.assertTrue(all(g["present"] for g in cmake_gates),
                        [g for g in cmake_gates
                         if not g["present"]])

    def test_checklist_pass_gap_blocked_honest(self):
        counts = self.audit["checklist_counts"]
        self.assertEqual(counts["pass"], 4)
        self.assertEqual(counts["gap"], 0)
        self.assertEqual(counts["blocked"], 5)
        # Blocked items are exactly the ones effort here cannot
        # close: SDP, framework pair, Go, RHMI plugin, parked car.
        blocked = [c["item"] for c in self.audit["checklist"]
                   if c["status"] == "blocked"]
        self.assertEqual(len(blocked), 5)
        joined = " ".join(blocked)
        for word in ("SDP", "framework pair", "Go", "RHMI",
                     "parked-car"):
            self.assertIn(word, joined)

    def test_audit_partial_tree_reports_gaps_not_crash(self):
        with tempfile.TemporaryDirectory() as td:
            audit = nr.audit_native(td)
        self.assertEqual(audit["workers"]["declared_count"], 0)
        self.assertEqual(audit["workers"]["vector_total"], 0)
        self.assertGreater(audit["checklist_counts"]["gap"], 0)
        self.assertFalse(audit["framework_pair_present"])


class TestGapClosureSemantics(unittest.TestCase):
    """Python-side meaning of the new vectors (C parity itself is
    test_phase9_workers.TestParity over the same vector file)."""

    def test_witness_plan_is_read_only_pair(self):
        st, acts = w.witness_read_plan()
        self.assertEqual(st, w.OK)
        self.assertEqual([(a.ecu, a.data.hex()) for a in acts],
                         [(0x18, "22da2e"), (0x12, "225542")])

    def test_da2e_calibration_shapes(self):
        cal = lambda p, r, n, d: w.da2e_calibration(  # noqa: E731
            {"P": p, "R": r, "N": n, "D": d})
        self.assertEqual(cal((0, 6, 4), (0, 7, 2), (0, 8, 3),
                             (0, 5, 1)), (1, 0, 6, 0))
        # 00 00 Park needs the selector witness.
        self.assertEqual(cal((0, 0, 4), (0, 7, 2), (0, 8, 3),
                             (0, 5, 1)), (1, 0, 0, 1))
        # P/N byte collision can never calibrate.
        self.assertIsNone(cal((0, 6, 4), (0, 7, 2), (0, 6, 3),
                              (0, 5, 1)))
        # 00 00 + selector 4 in another position: ambiguous.
        self.assertIsNone(cal((0, 0, 4), (0, 0, 4), (0, 8, 3),
                              (0, 5, 1)))
        self.assertIsNone(cal((256, 6, 4), (0, 7, 2), (0, 8, 3),
                              (0, 5, 1)))

    def test_clear_retry_only_from_unresolved(self):
        flow = w.ClearFlow()
        self.assertEqual(flow.retry_reread()[0], w.INVALID)
        flow.start(0x12, 1, 1, 0, 0, 1, snapshot_count=1,
                   confirm_named_count=1, ignition_on=1, engine_on=0)
        flow.reply(0)   # erase ok -> info
        flow.reply(0)   # info ok -> re-read
        self.assertEqual(flow.retry_reread()[0], w.INVALID)
        for _ in range(5):
            flow.reply(3)   # failed re-reads -> unresolved (8)
        self.assertEqual(flow.state, 8)
        st, state, acts, delay = flow.retry_reread()
        self.assertEqual((st, state, delay), (w.OK, 6, 500))
        self.assertEqual([(a.ecu, a.data.hex()) for a in acts],
                         [(0x12, "19020c")])  # re-read only, no erase
        flow.reply(0)
        self.assertTrue(flow.verified)
        self.assertEqual(flow.retry_reread()[0], w.INVALID)

    def test_flap_probe_steps_both_banks_and_gates(self):
        for step, stage in ((-1, 1), (-5, 5), (-2, 2), (-3, 3),
                            (-4, 4), (-6, 6)):
            st, sent, acts = w.flap_probe_actions(step, 1, 0, 1, 0,
                                                  0, 1)
            self.assertEqual((st, sent), (w.OK, stage), step)
            self.assertEqual([a.ecu for a in acts], [0x12, 0x13])
        self.assertEqual(w.flap_probe_actions(0, 1, 0, 1, 0, 0, 1)[0],
                         w.INVALID)
        self.assertEqual(w.flap_probe_actions(-2, 1, 2, 1, 0, 0, 1)[0],
                         w.OWNER)
        self.assertEqual(w.flap_probe_actions(-2, 1, 0, 0, 0, 0, 1)[0],
                         w.GATE)
        self.assertEqual(w.flap_probe_actions(-2, 1, 0, 1, 0, 0, 0)[0],
                         w.CONFIRM)

    def test_lamp_allowed_dipped_never_on(self):
        self.assertFalse(w.lamp_allowed(1, 0x03, 1))
        self.assertTrue(w.lamp_allowed(1, 0x03, 0))
        for code in (0x01, 0x02, 0xFE):
            self.assertFalse(w.lamp_allowed(0, code, 1))
            self.assertTrue(w.lamp_allowed(0, code, 0))
        self.assertTrue(w.lamp_allowed(0, 0x05, 1))

    def test_cbs_owner_routing(self):
        self.assertEqual(w.cbs_owner(0x01), 0x12)
        self.assertEqual(w.cbs_owner(0x0D), 0x12)
        self.assertEqual(w.cbs_owner(0x02), 0x29)
        self.assertEqual(w.cbs_owner(0x06), 0x29)
        for item in (0x03, 0x07, 0x0A, 0x11, 0x64, 0x23, 0, -1):
            self.assertEqual(w.cbs_owner(item), 0x60, item)


class TestSdpEvidence(unittest.TestCase):
    def test_routes_shape_and_no_invented_cost(self):
        routes = nr.sdp_routes()
        self.assertEqual(len(routes), 6)
        for r in routes:
            self.assertTrue(r["citations"], r["route"])
            self.assertTrue(r["forbidden"], r["route"])
            # No dollar figure anywhere except the $0 routes.
            self.assertNotRegex(r["cost"], r"\$[1-9]")
        joined = " ".join(r["cost"] for r in routes)
        self.assertIn("UNVERIFIED", joined)
        # Route E (shim approximation) stays consciously closed.
        self.assertIn("closed", routes[4]["status"])

    def test_citations_found_in_clones(self):
        if not (PROJECT / "repos").is_dir():
            self.skipTest("repos/ clones absent in this tree")
        ev = nr.verify_sdp_evidence()
        self.assertEqual(ev["total"], 15)
        self.assertEqual(ev["missing"], [])
        self.assertEqual(ev["found"], 15)
        for row in ev["citations"]:
            self.assertGreaterEqual(row["line"], 1, row["id"])
        # Every route citation id resolves to a verified citation.
        known = {r["id"] for r in ev["citations"]}
        for route in ev["routes"]:
            self.assertLessEqual(set(route["citations"]), known)

    def test_missing_tree_reports_all_missing(self):
        with tempfile.TemporaryDirectory() as td:
            ev = nr.verify_sdp_evidence(td)
        self.assertEqual(ev["found"], 0)
        self.assertEqual(len(ev["missing"]), ev["total"])


class TestGapMatrix(unittest.TestCase):
    def test_counts_and_classes(self):
        g = nr.payload_gap_matrix()
        self.assertEqual(g["total"], 16)
        self.assertEqual(g["counts"], {
            "closed-by-config": 1, "bounded-in-payload": 4,
            "sdp-only": 6, "label-only": 1, "car-capture": 3,
            "moe-decision": 1})
        # The one closed-by-config gap is the exact-36 asked set.
        closed = [r for r in g["rows"]
                  if r["route_class"] == "closed-by-config"]
        self.assertIn("36-ECU", closed[0]["gap"])
        self.assertIn("KAFAS 0x5D", closed[0]["evidence"])

    def test_matrix_agrees_with_payload_config(self):
        pres = pc.exact36_presentation()
        self.assertEqual(pres["tile_count"], 36)
        self.assertEqual(len(pres["primary_asked"]), 11)
        self.assertEqual(len(registry.ECUS), 36)
        self.assertIn(0x5D, registry.BY_ADDR)
        self.assertNotIn(0x50, registry.BY_ADDR)
        twin = {r["channel"]: r for r in pc.twin_bank_routes()}
        self.assertEqual(twin["boost"]["claim"], "single")
        self.assertEqual(twin["bank-balance-headline"]["claim"],
                         "none")
        blockers = [r for r in pc.strobe_gate_limits()
                    if r["can_block_actuation"] is True]
        self.assertEqual(len(blockers), 1)
        self.assertIn("SDP rebuild", blockers[0]["route"])


class TestPerfMeasurement(unittest.TestCase):
    def test_measure_logic_checksums_exact(self):
        m = nr.measure_logic()
        rows = {r["name"]: r for r in m["rows"]}
        self.assertEqual(len(rows), 9)
        # checksum = per-op value x ops x 7 batches, exact.
        expect = {
            "workers.scan_plan full-36": 2073 * 2000 * 7,
            "workers.scan_plan quick-17": 841 * 2000 * 7,
            "registry.select full-36": 2073 * 2000 * 7,
            "payload_config exact36_presentation": 36 * 200 * 7,
            "units.prefs seed parse": 36 * 2000 * 7,
            "workers.twin_boost": 5000 * 5000 * 7,
            "workers gate+da2e fail-closed": 10 * 5000 * 7,
            "workers ClearFlow verified cycle": 122 * 1000 * 7,
            "workers strobe_stop_all hand-back": 23 * 2000 * 7,
        }
        for name, checksum in expect.items():
            self.assertEqual(rows[name]["checksum"], checksum, name)
            self.assertGreater(rows[name]["median_us_per_op"], 0)
            self.assertLessEqual(rows[name]["min_us_per_op"],
                                 rows[name]["median_us_per_op"])
            # Generous ceiling: catches pathological regressions,
            # never flakes on a loaded box (observed max ~47 us).
            self.assertLess(rows[name]["median_us_per_op"], 5000,
                            name)

    def test_measure_logic_scale_and_validation(self):
        m = nr.measure_logic(scale=2)
        row = m["rows"][0]
        self.assertEqual(row["ops_per_batch"], 4000)
        self.assertEqual(row["checksum"], 2073 * 4000 * 7)
        for bad in (0, -1, 1.5, True, "2"):
            with self.assertRaises(ValueError):
                nr.measure_logic(scale=bad)

    def test_measure_startup(self):
        s = nr.measure_startup(repeats=3)
        self.assertEqual(s["outputs"], ["36", "36", "36"])
        self.assertGreater(s["median_ms"], 0)
        self.assertLessEqual(s["min_ms"], s["median_ms"])
        self.assertLessEqual(s["median_ms"], s["max_ms"])
        self.assertLess(s["median_ms"], 5000)  # generous ceiling
        for bad in (0, 26, 1.5, True):
            with self.assertRaises(ValueError):
                nr.measure_startup(repeats=bad)


if __name__ == "__main__":
    unittest.main()
