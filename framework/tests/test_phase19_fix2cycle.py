#!/usr/bin/env python3
"""Phase 19 Fix2-cycle regressions (re-audit RCD19-01..05
logic/checker halves).

PC only. Canonical was 9.3.16-rc1 then, rebuilt as
9.3.17-rc1 at Phase 19 FINAL integration; exe untouched,
car-proven 0/11, MDeck-native QNX 0/15.
release_condition forged-step crash, strobe absurd-clock
domain bound, checker escape/tap/legacy functions, and
the retired render.py guard (subprocess must refuse
before writing anything).
"""
import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mdeck import workers as W
from mdeck.f90logic import StrobeGate, VehicleGate

ROOT = Path(__file__).resolve().parents[2]


def gate(t):
    return VehicleGate(t=t, park=True, speed_kmh=0,
                       ignition_on=True, engine_on=False)


def load_check_ui():
    path = ROOT / "design" / "src" / "check_ui.py"
    spec = importlib.util.spec_from_file_location(
        "mdeck_check_ui_fix2cycle", path)
    mod = importlib.util.module_from_spec(spec)
    # check_ui imports layout/render helpers from its own
    # directory at module level in some paths; make that
    # importable exactly as `python3 src/check_ui.py` does.
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path.remove(str(path.parent))
    return mod


class ReleaseConditionForged(unittest.TestCase):
    """RCD19-04."""

    def release(self, cond):
        # Phase 20 D20-06: canonical hand-back-step shape
        # (handback=True) is required to release.
        act = W.Action(0x12, b"\x2f\x60\xfd\x00",
                       handback=True, condition=cond)
        return W.release_condition(act, {
            "condition": cond, "source": 0x12,
            "proof": b"\x6f\x60\xfd"})

    def test_forged_step_releases_nothing_no_crash(self):
        for cond in (
                "flap-handback-step-" + "9" * 5000,
                "flap-handback-step-²",
                "flap-handback-step-١",
                "flap-handback-step-0",
                "flap-handback-step-",
                "flap-handback-step-1234567",
                "flap-handback-step-1x"):
            self.assertIsNone(self.release(cond), cond[:40])

    def test_valid_step_still_releases(self):
        released = self.release("flap-handback-step-1")
        self.assertIsNotNone(released)
        self.assertTrue(released.sendable)

    def test_non_string_condition_releases_nothing(self):
        act = W.Action(0x12, b"\x2f\x60\xfd\x00",
                       condition=123)
        self.assertIsNone(W.release_condition(act, {
            "condition": 123, "source": 0x12,
            "proof": b"\x6f\x60\xfd"}))


class StrobeClockDomain(unittest.TestCase):
    """RCD19-05."""

    def test_huge_and_negative_start_refused(self):
        for now in (10 ** 400, 1e12 + 1, -1, float("inf")):
            s = StrobeGate()
            ok, why = s.start(gate(now), now,
                              confirm="strobe:start")
            self.assertFalse(ok, now)
            self.assertIn("clock invalid", why)
            self.assertEqual(s.state, "idle")

    def test_domain_boundary_start_allowed(self):
        s = StrobeGate()
        ok, _ = s.start(gate(1e12), 1e12,
                        confirm="strobe:start")
        self.assertTrue(ok)
        self.assertEqual(s.tick(1e12), [])
        actions = s.tick(1e12 + 1)
        self.assertTrue(actions)
        self.assertEqual(s.state, "handing-back")

    def test_huge_step_and_tick_hand_back(self):
        s = StrobeGate()
        ok, _ = s.start(gate(1000.0), 1000.0,
                        confirm="strobe:start")
        self.assertTrue(ok)
        ok, why, actions = s.hold_output(
            0x10, 100, gate(10 ** 400), 10 ** 400)
        self.assertFalse(ok)
        self.assertIn("handed back", why)
        self.assertTrue(actions)
        self.assertEqual(s.state, "handing-back")


class CheckerEscapesTapLegacy(unittest.TestCase):
    """RCD19-01/02/03 checker functions (the full checker
    run, with its self-tests, is the other half)."""

    @classmethod
    def setUpClass(cls):
        cls.cu = load_check_ui()

    def test_unit_escapes_flag_explicit_clean(self):
        cu = self.cu
        self.assertTrue(cu.unit_truth_issues(
            r"'104\u00b0 / 96\u00b0'", {}, {}))
        self.assertTrue(cu.unit_truth_issues(
            "'104&deg;'", {}, {}))
        self.assertTrue(cu.unit_truth_issues(
            r"'\u0394 0.3'", {}, {}))
        self.assertTrue(cu.unit_truth_issues(
            "", {"02-boost": "oil 104 Oil: 104 Delta 0.3"},
            {}))
        self.assertEqual(cu.unit_truth_issues(
            r"'104\u00b0C' '104&deg;C' '\u0394 -- psi'",
            {"02-boost": "oil: 104 °C Delta: -- psi"}, {}),
            [])

    def test_tap_gallery_and_docs(self):
        cu = self.cu
        self.assertTrue(cu.tap_qualification_issues(
            gallery_text="Tap tile to open"))
        self.assertEqual(cu.tap_qualification_issues(
            gallery_text="no Prev/Next tap targets; Tap? tile"),
            [])
        self.assertTrue(cu.tap_qualification_issues(
            doc_texts={"SCREEN-SPECS.md":
                       "Elements (tap = Press):"}))
        self.assertTrue(cu.tap_qualification_issues(
            doc_texts={"BINDING-CONTRACTS.md":
                       "visible-disabled (tap explains)"}))
        self.assertEqual(cu.tap_qualification_issues(
            doc_texts={
                "SCREEN-SPECS.md":
                    "Elements (tap? = Press if touch works):",
                "BINDING-CONTRACTS.md":
                    "Tap? = Press if touch works"}), [])

    def test_legacy_mirror_scan(self):
        cu = self.cu
        self.assertTrue(cu.legacy_mirror_issues(
            {"mdeck.html": "Oil 104° Tap open"}))
        self.assertEqual(cu.legacy_mirror_issues({
            "mdeck.html": "HISTORICAL Oil 104°C Tap? open",
            "render.py": "HISTORICAL historical Phase-1 "
                         "geometry, retired 104°C"}), [])
        self.assertTrue(cu.legacy_mirror_issues(
            {"render.py": "HISTORICAL 104°C"}))

    def test_render_py_guard_refuses(self):
        render = ROOT / "design" / "src" / "render.py"
        before = {p.name: p.stat().st_mtime_ns
                  for p in (ROOT / "design").glob("0*.png")}
        proc = subprocess.run(
            [sys.executable, str(render)],
            capture_output=True, text=True, timeout=30)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("historical Phase-1", proc.stderr)
        after = {p.name: p.stat().st_mtime_ns
                 for p in (ROOT / "design").glob("0*.png")}
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
