"""Phase 13 Team 1: FLM01 car-proven map verification +
native blocked-items evidence. PC/mock only, nothing to a car.
Map tier only: DRL CH1+10, low CH2+3+9, high CH5+7, cornering
CH6, side CH4, none CH8/11/12, NO front-indicator channel,
symmetric FLM01_L 0x43 / FLM01_R 0x44."""
import sys
import unittest
from pathlib import Path

FW = Path(__file__).resolve().parents[1]
ROOT = FW.parent
sys.path.insert(0, str(FW))
from mdeck import flm01_verify, f90logic, native_readiness, workers as w  # noqa: E402
from mdeck.f90logic import StrobeGate, VehicleGate  # noqa: E402

NOW = 2000.0


def gate_at(t):
    return VehicleGate(t=t, park=True, speed_kmh=0,
                       ignition_on=True, engine_on=False)


def running():
    s = StrobeGate()
    assert s.start(gate_at(NOW), NOW, confirm="strobe:start")[0]
    for ecu in (f90logic.BDC, f90logic.FLM_LEFT,
                f90logic.FLM_RIGHT):
        assert s.open_session(ecu, gate_at(NOW), NOW)[0]
    return s


class TestFlm01Verify(unittest.TestCase):
    def test_verify_all_pass(self):
        report = flm01_verify.verify_flm01()
        self.assertTrue(report["ok"], report["checks"])
        self.assertEqual([c["id"] for c in report["checks"]],
                         [f"F{n:02d}" for n in range(1, 8)])
        self.assertEqual(report["map"], {
            "drl": [1, 10], "low": [2, 3, 9], "high": [5, 7],
            "cornering": [6], "side_marker": [4],
            "none": [8, 11, 12]})
        self.assertEqual(report["ecus"], ["0x43", "0x44"])

    def test_missing_native_tree_fails_not_passes(self):
        report = flm01_verify.verify_flm01(
            framework_root=ROOT / "no-such-tree")
        self.assertFalse(report["ok"])
        f05 = [c for c in report["checks"] if c["id"] == "F05"][0]
        self.assertEqual(f05["status"], "FAIL")

    def test_native_table_parse(self):
        text = (FW / "native/src/mdeck_workers.c").read_text()
        table = flm01_verify.parse_native_table(text)
        self.assertEqual(table["indicator"], ())
        self.assertEqual(table["drl"], (1, 10))
        self.assertEqual(table["low"], (2, 3, 9))
        self.assertIsNone(flm01_verify.parse_native_table(""))

    def test_every_element_symmetric_in_strobe_gate(self):
        # Each ON element on each side emits the identical
        # frame bytes to that side's ECU only.
        for side, ecu in (("left", 0x43), ("right", 0x44)):
            for element in ("drl", "high", "cornering",
                            "side_marker"):
                s = running()
                ok, why, acts = s.flm_element(
                    side, element, 100, gate_at(NOW), NOW)
                self.assertTrue(ok, (side, element, why))
                self.assertEqual(len(acts), 1)
                self.assertEqual(acts[0].ecu, ecu)
                self.assertEqual(
                    acts[0].payload,
                    w.flm_element_action(ecu, element, 100).data)

    def test_indicator_low_none_refused_both_sides(self):
        for side in ("left", "right"):
            for element in ("indicator", "low", "none"):
                s = running()
                ok, why, acts = s.flm_element(
                    side, element, 100, gate_at(NOW), NOW)
                self.assertFalse(ok, (side, element))
                self.assertEqual(acts, [])
            for ch in (2, 3, 9, 8, 11, 12):
                s = running()
                ok, why, acts = s.flm_channel(
                    side, ch, 100, gate_at(NOW), NOW)
                self.assertFalse(ok, (side, ch))
                self.assertEqual(acts, [])

    def test_front_indicator_mirror_only_both_sides(self):
        for side, mirror in (("left", 0x10), ("right", 0x11)):
            s = running()
            ok, why, acts = s.front_indicator(
                side, True, gate_at(NOW), NOW)
            self.assertTrue(ok, why)
            self.assertEqual([a.ecu for a in acts], [0x40])
            # Mirror held output, never virtual 0x0D/0x0E and
            # never an FLM frame.
            self.assertEqual(acts[0].payload[4], mirror)
            self.assertNotIn(acts[0].payload[4], (0x0D, 0x0E))
            ok, why, acts = s.front_indicator(
                side, False, gate_at(NOW), NOW)
            self.assertTrue(ok, why)  # hand-back ungated

    def test_beam_high_flm_low_refused_both_sides(self):
        for side, ecu in (("left", 0x43), ("right", 0x44)):
            s = running()
            ok, why, acts = s.beam(side, "high", True,
                                   gate_at(NOW), NOW)
            self.assertTrue(ok, why)
            self.assertEqual(acts[0].ecu, ecu)
            self.assertEqual(list(acts[0].payload[5::2]),
                             [0, 0, 0, 0, 100, 0, 100,
                              0, 0, 0, 0, 0])
            s = running()
            ok, why, acts = s.beam(side, "low", True,
                                   gate_at(NOW), NOW)
            self.assertFalse(ok)
            self.assertEqual(acts, [])

    def test_bool_and_bad_pwm_refused(self):
        for bad in (True, -1, 101, 1.5, "100"):
            with self.assertRaises(ValueError):
                w.flm_element_action(0x43, "drl", bad)
            with self.assertRaises(ValueError):
                w.flm_channel_action(0x44, 1, bad)


class TestNativeBlockers(unittest.TestCase):
    def test_blocker_citations_all_found(self):
        ev = native_readiness.verify_blocker_evidence()
        self.assertEqual(ev["found"], ev["total"])
        self.assertEqual(ev["total"], 22)
        self.assertEqual(ev["missing"], [])
        for row in ev["citations"]:
            self.assertIsInstance(row["line"], int, row)

    def test_blocked_items_shape(self):
        ev = native_readiness.verify_blocker_evidence()
        self.assertEqual(ev["blocked_total"], 16)
        self.assertEqual(ev["blocked_counts"], {
            "sdp": 1, "framework-pair": 3, "toolchain": 2,
            "build-work": 5, "car-capture": 3,
            "moe-decision": 2})
        for item in ev["blocked_items"]:
            self.assertTrue(item["item"] and item["unblocks"])

    def test_missing_repos_reports_missing(self):
        ev = native_readiness.verify_blocker_evidence(
            project_root=ROOT / "no-such-tree")
        self.assertEqual(ev["found"], 0)
        self.assertEqual(len(ev["missing"]), 22)

    def test_audit_still_4_pass_0_gap_5_blocked(self):
        audit = native_readiness.audit_native()
        self.assertEqual(audit["checklist_counts"],
                         {"pass": 4, "gap": 0, "blocked": 5})
        # Phase 12/13 parity denominators, unblurred.
        self.assertEqual(audit["workers"]["vector_total"], 1417)  # P17 fix3 + RD17-01
        self.assertEqual(audit["workers"]["vector_unique"], 1058)
        self.assertEqual(audit["logic"]["vector_total"], 2843)
        self.assertEqual(audit["logic"]["vector_unique"], 2666)


if __name__ == "__main__":
    unittest.main()
