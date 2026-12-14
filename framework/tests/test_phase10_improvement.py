"""Phase 10 Team 1: config/resource routes for twin-bank + 36-ECU.

PC only: simulates upstream units.prefs semantics from source text;
no upstream binary executed, nothing to the car.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mdeck import payload_config as pc  # noqa: E402
from mdeck import registry  # noqa: E402
from mdeck.f90logic import (BankBalanceMonitor, BankSample,  # noqa: E402
                            BalanceReading)

REG = [e.address for e in registry.ECUS]


class UnitsPrefsSeed(unittest.TestCase):
    def test_exact_seed_asks_exactly_36_full(self):
        present, miss = pc.parse_units_prefs(pc.units_prefs_seed())
        asked = pc.healthowl_asked(present, full=True)
        self.assertEqual(sorted(asked), sorted(REG))
        self.assertEqual(len(asked), 36)
        self.assertIn(0x5D, asked)       # KAFAS corrected address
        self.assertNotIn(0x50, asked)
        self.assertIn(0x12, asked)
        self.assertIn(0x13, asked)       # both DMEs

    def test_exact_seed_primary_asks_11(self):
        present, _ = pc.parse_units_prefs(pc.units_prefs_seed())
        asked = pc.healthowl_asked(present, full=False)
        self.assertEqual(len(asked), 11)
        self.assertNotIn(0x07, asked)    # SME: not on this F90
        self.assertIn(0x13, asked)
        # upstream primary != MDeck quick-17: 7 quick ECUs are
        # full-scan-only upstream, stated not hidden
        quick = {e.address for e in registry.ECUS if e.primary}
        self.assertEqual(len(quick), 17)
        self.assertEqual(len(quick - set(asked)), 7)

    def test_seed_format_exact(self):
        seed = pc.units_prefs_seed()
        self.assertTrue(seed.startswith("U3 76 "))
        self.assertTrue(seed.endswith("\n"))
        chars = seed[6:].strip()
        self.assertEqual(len(chars), 76)
        self.assertEqual(chars.count("1"), 36)
        self.assertEqual(chars.count("0"), 40)

    def test_discovery_seed_asks_76_then_learns(self):
        present, miss = pc.parse_units_prefs(
            pc.units_prefs_seed("discovery"))
        self.assertEqual(len(pc.healthowl_asked(present, True)), 76)
        answered = {a: a in REG for a in pc.OWL_CANDIDATES}
        present, miss, changed = pc.healthowl_learn(
            present, miss, answered)
        self.assertTrue(changed)
        # one silent scan: 'm', still asked next time
        self.assertEqual(len(pc.healthowl_asked(present, True)), 76)
        present, miss, _ = pc.healthowl_learn(present, miss, answered)
        self.assertEqual(sorted(pc.healthowl_asked(present, True)),
                         sorted(REG))

    def test_exact_seed_stable_under_learn(self):
        # all 36 answer, or some go silent: seed never changes,
        # silent fitted units stay fitted (no-answer, not absent)
        for silent in ((), (0x5D,), (0x13, 0x43, 0x44)):
            present, miss = pc.parse_units_prefs(pc.units_prefs_seed())
            answered = {a: a not in silent for a in REG}
            p2, m2, changed = pc.healthowl_learn(present, miss,
                                                 answered)
            self.assertEqual(p2, present)
            self.assertFalse(changed)

    def test_learn_needs_five_answers(self):
        present = [-1] * 76
        miss = [False] * 76
        answered = {pc.OWL_CANDIDATES[i]: i < 4 for i in range(10)}
        p2, m2, changed = pc.healthowl_learn(present, miss, answered)
        # answered units fit; silent unknowns NOT marked (dead link
        # must not empty the car)
        self.assertFalse(any(m2))
        self.assertEqual(p2[:4], [1, 1, 1, 1])

    def test_parse_rejects_wrong_header_and_count(self):
        self.assertIsNone(pc.parse_units_prefs(""))
        self.assertIsNone(pc.parse_units_prefs("U2 76 " + "1" * 76))
        self.assertIsNone(pc.parse_units_prefs("U3 39 " + "1" * 39))
        self.assertIsNone(pc.parse_units_prefs(None))
        self.assertIsNone(pc.parse_units_prefs(b"U3 76 " + b"1" * 76))

    def test_parse_m_and_unknown_chars(self):
        present, miss = pc.parse_units_prefs(
            "U3 76 " + "10m?" + "?" * 72 + "\n")
        self.assertEqual(present[:4], [1, 0, -1, -1])
        self.assertEqual(miss[:4], [False, False, True, False])

    def test_tiles_exact_seed_36_after_reload(self):
        present, _ = pc.parse_units_prefs(pc.units_prefs_seed())
        tiles = pc.healthowl_tiles(present)
        self.assertEqual(sorted(tiles), sorted(REG))

    def test_tiles_no_seed_primary_only(self):
        present = [-1] * 76
        tiles = pc.healthowl_tiles(present)
        self.assertEqual(tiles, list(pc.OWL_CANDIDATES[:12]))

    def test_bad_seed_mode(self):
        with self.assertRaises(ValueError):
            pc.units_prefs_seed("learned-skip")


class TwinBankClaims(unittest.TestCase):
    def test_claim_levels(self):
        self.assertEqual(pc.claim_level("knock"), "twin")
        self.assertEqual(pc.claim_level("exhaust-flap"), "twin")
        self.assertEqual(pc.claim_level("fault-scan"), "twin")
        self.assertEqual(pc.claim_level("boost"), "single")
        self.assertEqual(pc.claim_level("misfire"), "single")
        self.assertEqual(pc.claim_level("fuel-trim"), "single")
        self.assertEqual(pc.claim_level("exhaust-flap-owl"), "single")
        with self.assertRaises(ValueError):
            pc.claim_level("bank-balance")

    def test_single_bank_label_never_overclaims(self):
        self.assertIn("0x12 only", pc.single_bank_label("Gauges"))
        self.assertIn("both banks",
                      pc.single_bank_label("Knock", "knock"))

    def test_presentation_both_banks(self):
        mon = BankBalanceMonitor()
        r = mon.evaluate(
            BankSample(0x12, 100.0, 200.0, 100.0, 90.0),
            BankSample(0x13, 100.0, 190.0, 100.0, 90.0), 100.0)
        lines = pc.bank_presentation(r)
        self.assertTrue(any("100.0" in ln for ln in lines))
        self.assertTrue(any("90.0" in ln for ln in lines))
        self.assertTrue(any("lower bank" in ln for ln in lines))

    def test_presentation_one_bank_unknown_headline(self):
        r = BalanceReading(status="unknown", gauge_right_kpa=100.0)
        lines = pc.bank_presentation(r)
        self.assertTrue(any("0x13: --" in ln for ln in lines))
        self.assertTrue(any("Headline: --" in ln for ln in lines))
        self.assertFalse(any("lower bank" in ln for ln in lines))


class StrobeAndLoadRisk(unittest.TestCase):
    def test_gate_routes_verdicts(self):
        routes = pc.strobe_gate_routes()
        verdicts = {r["route"]: r["verdict"] for r in routes}
        self.assertEqual(
            verdicts["config file / env / argv in shipped build"],
            "none exists")
        self.assertEqual(
            verdicts["binary patch of shipped worker/plugin"],
            "rejected")
        self.assertEqual(
            verdicts["SDP rebuild with MSTROBE_GATES=1"],
            "the real fix")
        for r in routes:
            self.assertTrue(r["evidence"])

    def test_load_sequence_order_and_diagbridge(self):
        seq = pc.healthowl_load_sequence()
        text = "\n".join(seq)
        self.assertIn("diagbridge", text)
        self.assertIn("264 HealthOwlFS alone", text)
        self.assertLess(text.index("primary scan"),
                        text.index("full scan"))
        self.assertIn("11 units", text)
        self.assertIn("36 registry", text)


if __name__ == "__main__":
    unittest.main()
