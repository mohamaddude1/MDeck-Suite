"""Phase 11 Team 1: DA2E/CBS capture readiness, exact-36
presentation routes, twin-bank bounds, MStrobe gate limits,
HealthOwlFS load-risk logic, writeops CBS refusal routing.

PC only: synthetic fixtures from upstream candidate shapes, no car
values, nothing sent anywhere."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mdeck import capture, payload_config as pc, rehearsal, workers as w  # noqa: E402
from mdeck import writeops  # noqa: E402
from mdeck.f90logic import VehicleGate  # noqa: E402


class TestDa2eCapture(unittest.TestCase):
    def test_plan_is_read_only_and_twin_probed(self):
        plan = capture.da2e_capture_plan()
        self.assertEqual([(p["ecu"], p["request"]) for p in plan],
                         [(0x12, "010D"), (0x18, "22DA2E"),
                          (0x12, "225542"), (0x13, "225542")])

    def test_upstream_shapes_calibrate(self):
        for shape in ("calgon", "owl-dev", "owl-running"):
            v = capture.validate_da2e_capture(
                capture.synthetic_da2e_capture(shape))
            self.assertEqual(v["label"], "COMPLETE-SYNTHETIC", shape)
            self.assertTrue(v["synthetic"])
            self.assertFalse(v["evidence"])
            self.assertEqual(v["counts"]["states_calibrated"], 2)

    def test_ambiguous_and_empty_trap_never_calibrate(self):
        for shape in ("ambiguous", "empty-trap"):
            v = capture.validate_da2e_capture(
                capture.synthetic_da2e_capture(shape))
            self.assertEqual(v["label"], "PARTIAL-SYNTHETIC", shape)
            self.assertEqual(v["calibrations"],
                             {"running": None, "off": None})

    def test_state_dependent_park_fails_closed_when_state_unknown(self):
        v = capture.validate_da2e_capture(
            capture.synthetic_da2e_capture("owl-running"))
        cal = v["calibrations"]
        self.assertEqual(capture.da2e_park_calibrated(
            cal, "running", 0, 1, 4), 1)
        self.assertEqual(capture.da2e_park_calibrated(
            cal, "off", 0, 1, 4), 0)
        # Engine witness unproven: unknown state must not guess.
        self.assertEqual(capture.da2e_park_calibrated(
            cal, None, 0, 1, 4), -1)
        self.assertEqual(capture.da2e_park_calibrated(
            cal, "bogus", 0, 6, 4), -1)

    def test_identical_calibration_decodes_state_unknown(self):
        v = capture.validate_da2e_capture(
            capture.synthetic_da2e_capture("calgon"))
        self.assertEqual(capture.da2e_park_calibrated(
            v["calibrations"], None, 0, 6, -1), 1)
        self.assertEqual(capture.da2e_park_calibrated(
            v["calibrations"], None, 0, 0, 4), 0)

    def test_missing_cell_and_refusal_are_partial_not_invalid(self):
        doc = capture.synthetic_da2e_capture("calgon")
        del doc["cells"]["off:N"]
        doc["cells"]["running:P"]["da2e_reply"] = "7F2231"
        v = capture.validate_da2e_capture(doc)
        self.assertEqual(v["label"], "PARTIAL-SYNTHETIC")
        self.assertTrue(any("off:N" in r for r in v["partial_reasons"]))

    def test_moving_speed_witness_invalidates_sheet(self):
        doc = capture.synthetic_da2e_capture("calgon")
        doc["cells"]["running:P"]["speed_reply"] = "410D05"
        v = capture.validate_da2e_capture(doc)
        self.assertEqual(v["label"], "INVALID-SYNTHETIC")

    def test_bank_selector_mismatch_is_finding_not_average(self):
        doc = capture.synthetic_da2e_capture("owl-dev")
        doc["cells"]["running:P"]["selector_0x13"] = "62554202"
        v = capture.validate_da2e_capture(doc)
        self.assertEqual(v["label"], "COMPLETE-SYNTHETIC")
        self.assertTrue(any("differs by bank" in s
                            for s in v["warnings"]))

    def test_adversarial_shapes_do_not_crash(self):
        for doc in (None, [], {}, {"cells": []},
                    {"format": "mdeck-da2e-capture", "version": True,
                     "synthetic": 1, "cells": {"x": 1}},
                    {"format": "mdeck-da2e-capture", "version": 1,
                     "synthetic": True,
                     "cells": {"running:P": {"da2e_reply": "ZZ"}}}):
            v = capture.validate_da2e_capture(doc)
            self.assertIn(v["label"], ("INVALID", "PARTIAL",
                                       "INVALID-SYNTHETIC",
                                       "PARTIAL-SYNTHETIC"))

    def test_rehearsal_sheet_park_collision_is_partial(self):
        doc = copy.deepcopy(rehearsal.synthetic_capture())
        verdict = rehearsal.validate_capture(doc)
        self.assertEqual(verdict.label, "COMPLETE-SYNTHETIC")
        self.assertFalse(verdict.evidence)
        for e in doc["da2e"]:
            if e["position"] == "N":
                e["raw_hex"] = doc["da2e"][0]["raw_hex"]
        self.assertEqual(rehearsal.validate_capture(doc).label,
                         "PARTIAL-SYNTHETIC")


class TestCbsCapture(unittest.TestCase):
    def test_plan_read_only_cluster_engine_dsc_twin(self):
        plan = capture.cbs_capture_plan()
        self.assertEqual([(p["ecu"], p["request"]) for p in plan],
                         [(0x60, "22F150"), (0x60, "221001"),
                          (0x12, "22F150"), (0x12, "221001"),
                          (0x29, "22F150"), (0x29, "221001"),
                          (0x13, "22F150"), (0x13, "221001")])
        self.assertNotIn("221002", [p["request"] for p in plan])

    def test_synthetic_complete_and_offerable(self):
        v = capture.validate_cbs_capture(
            capture.synthetic_cbs_capture("absent"))
        # Twin probe not attempted: capture itself is partial.
        self.assertEqual(v["label"], "PARTIAL-SYNTHETIC")
        self.assertEqual(v["twin_verdict"], "not-probed")
        self.assertEqual(v["offerable_items"], [0x01, 0x02, 0x03, 0x11])
        self.assertEqual(v["cluster_version"], 6)

    def test_twin_outcomes_reported_never_assumed(self):
        for twin, verdict in (
                ("mirrored",
                 "oil-item-identical-on-0x13-in-this-capture"),
                ("different",
                 "oil-item-differs-on-0x13-in-this-capture")):
            v = capture.validate_cbs_capture(
                capture.synthetic_cbs_capture(twin))
            self.assertEqual(v["label"], "COMPLETE-SYNTHETIC", twin)
            self.assertEqual(v["twin_verdict"], verdict)
            # Reset routing is unchanged whatever the probe saw.
            self.assertEqual(w.cbs_owner(0x01), 0x12)

    def test_unknown_family_is_read_only_partial(self):
        doc = capture.synthetic_cbs_capture("mirrored")
        doc["modules"]["0x60"]["f150_reply"] = "62F1500F9999"
        v = capture.validate_cbs_capture(doc)
        self.assertEqual(v["label"], "PARTIAL-SYNTHETIC")
        self.assertEqual(v["cluster_version"], 0)

    def test_claimed_version_cannot_override_f150(self):
        doc = capture.synthetic_cbs_capture("mirrored")
        doc["modules"]["0x60"]["claimed_version"] = 5
        v = capture.validate_cbs_capture(doc)
        self.assertEqual(v["label"], "INVALID-SYNTHETIC")

    def test_wrong_family_for_module_is_error(self):
        doc = capture.synthetic_cbs_capture("mirrored")
        # DSC_G11 index in the cluster slot.
        doc["modules"]["0x60"]["f150_reply"] = "62F1500F2100"
        self.assertEqual(capture.validate_cbs_capture(doc)["label"],
                         "INVALID-SYNTHETIC")

    def test_ragged_tail_and_duplicate_items_flagged(self):
        items, problems = capture.parse_cbs_list_reply(
            b"\x62\x10\x01" + bytes(12) + b"\x01\x02")
        self.assertTrue(any("ragged" in p for p in problems))
        dup = b"\x62\x10\x01" + bytes([1]) + bytes(11) \
            + bytes([1]) + bytes(11)
        _items, problems = capture.parse_cbs_list_reply(dup)
        self.assertTrue(any("duplicate" in p for p in problems))

    def test_adversarial_shapes_do_not_crash(self):
        for doc in (None, {}, {"modules": []},
                    {"format": "mdeck-cbs-capture", "version": 1,
                     "synthetic": True,
                     "modules": {"0x60": {"f150_reply": 5},
                                 "0x99": {}}}):
            v = capture.validate_cbs_capture(doc)
            self.assertIn(v["label"], ("INVALID", "PARTIAL",
                                       "INVALID-SYNTHETIC",
                                       "PARTIAL-SYNTHETIC"))


class TestCbsRefusalRouting(unittest.TestCase):
    """Phase 11 fix: 22 10 02 at cluster 0x60, CBS 6 only."""

    def test_refusal_routes_to_cluster_not_owner(self):
        for item in w.CBS_OFFERED:
            st, acts = w.cbs_refusal_plan(item, 6)
            self.assertEqual(st, w.OK)
            self.assertEqual([(a.ecu, a.data) for a in acts],
                             [(0x60, b"\x22\x10\x02")])

    def test_refusal_without_cluster_cbs6_offers_nothing(self):
        for ver in (None, 0, 5, True, "6"):
            st, acts = w.cbs_refusal_plan(0x01, ver)
            self.assertEqual(acts, [], ver)
            self.assertNotEqual(st, w.OK)

    def test_writeops_refusal_needs_cluster_version(self):
        gate = VehicleGate(t=1000.0, park=True, speed_kmh=0)
        before = writeops.cbs_bound_state(0x01, 0x12, 6, 0x50, 3,
                                          300, 1000.0)
        sr = writeops.ServiceReset()
        self.assertTrue(sr.request(0x01, 6, before, gate, 1000.0,
                                   confirm_item=0x01)[0])
        self.assertEqual(sr.refusal_read_action(), [])
        sr2 = writeops.ServiceReset()
        self.assertTrue(sr2.request(0x01, 6, before, gate, 1000.0,
                                    confirm_item=0x01,
                                    cluster_version=6)[0])
        acts = sr2.refusal_read_action()
        self.assertEqual([(a.ecu, a.payload) for a in acts],
                         [(0x60, b"\x22\x10\x02")])


class TestPresentationRoutes(unittest.TestCase):
    def test_exact36_tiles_and_primary_gap(self):
        p = pc.exact36_presentation()
        self.assertEqual(p["tile_count"], 36)
        self.assertEqual(len(p["primary_asked"]), 11)
        self.assertEqual(len(p["quick17_not_in_primary"]), 7)
        self.assertEqual(p["primary_not_in_quick17"], [0x5E])
        names = {t["address"]: t for t in p["tiles"]}
        self.assertEqual(names[0x13]["short"], "DME 2")
        self.assertEqual(names[0x5D]["long"], "FRONT CAMERA")
        self.assertEqual(names[0x08]["short"], "LCW")
        self.assertIn("VIN", " ".join(p["not_config"]))

    def test_dtc_text_validator_and_builder(self):
        text = pc.build_dtc_text({0x123456: "user text",
                                  0x000001: "first"})
        self.assertTrue(text.startswith("000001\tfirst"))
        self.assertEqual(pc.validate_dtc_text(text), (True, []))
        bad = "123456\tb\n000001\ta\n"      # unsorted: unreachable
        ok, problems = pc.validate_dtc_text(bad)
        self.assertFalse(ok)
        self.assertTrue(any("ascending" in s for s in problems))
        with self.assertRaises(ValueError):
            pc.build_dtc_text({0x1000000: "too wide"})
        with self.assertRaises(ValueError):
            pc.build_dtc_text({1: "x" * 200})

    def test_twin_bank_routes_bounded(self):
        routes = {r["channel"]: r for r in pc.twin_bank_routes()}
        self.assertEqual(routes["boost"]["claim"], "single")
        self.assertEqual(routes["knock"]["claim"], "twin")
        self.assertEqual(routes["bank-balance-headline"]["claim"],
                         "none")
        self.assertEqual(routes["cbs-oil"]["addresses"], [0x12])

    def test_strobe_limits_only_sdp_can_block(self):
        limits = pc.strobe_gate_limits()
        blocking = [r for r in limits
                    if r["can_block_actuation"] is True]
        self.assertEqual(len(blocking), 1)
        self.assertIn("SDP", blocking[0]["route"])
        self.assertTrue(any(r["can_block_actuation"] == "unproven"
                            for r in limits))


class TestHealthLoadRiskLogic(unittest.TestCase):
    def test_gateway_ip_verdict_mirrors_upstream(self):
        self.assertEqual(pc.gateway_ip_verdict("169.254.21.3\n"),
                         ("pinned", "169.254.21.3"))
        for text in ("auto", "garbage", "", None, "999.1.1.1",
                     "1.2.3"):
            self.assertEqual(pc.gateway_ip_verdict(text)[0], "auto",
                             text)

    def test_screen_txt_verdict(self):
        self.assertTrue(pc.screen_txt_verdict("1440 540\n")[0])
        self.assertFalse(pc.screen_txt_verdict("1280 480")[0])
        self.assertFalse(pc.screen_txt_verdict("1920 720")[0])
        # Upstream defaults to 1440x540: missing/garbage is safe
        # for this panel, only the two overrides are findings.
        self.assertTrue(pc.screen_txt_verdict(None)[0])
        self.assertTrue(pc.screen_txt_verdict("garbage")[0])
        self.assertTrue(pc.screen_txt_verdict("999 999")[0])

    def test_risk_register_covers_prewarm_and_vin(self):
        risks = " ".join(r["risk"] for r in pc.healthowl_risk_register())
        self.assertIn("diagbridge", risks)
        self.assertIn("VIN", risks)
        self.assertIn("stale", risks)

    def test_capture_readiness_summary(self):
        r = capture.capture_readiness()
        self.assertEqual(r["da2e_cells_want"], 8)
        self.assertEqual(len(r["cbs_plan"]), 8)


if __name__ == "__main__":
    unittest.main()
