"""Phase 20 Team 1: exact-identity confirms/witnesses, lamp
domain parity, gate clock domain.  PC only, no car."""
import math
import unittest

from mdeck import f90logic as F
from mdeck import workers as K
from mdeck import writeops as W

NOW = 1000.0


class Gate:
    ignition_on = True
    engine_on = False

    def parked_speed0(self, now, max_age):
        return True, "parked"


class Evil:
    """Foreign object whose __eq__ claims every identity."""

    def __eq__(self, other):
        return True

    def __hash__(self):
        return 1


class EvilStr(str):
    def __eq__(self, other):
        return True

    __hash__ = str.__hash__

    def strip(self, *a):
        return "X"

    def upper(self):
        return "ABC123"

    def lower(self):
        return "x"


class TestExactConfirm(unittest.TestCase):
    def test_confirm_named_exact_str_only(self):
        self.assertTrue(K.confirm_named("flap:open", "flap:open"))
        self.assertFalse(K.confirm_named(Evil(), "flap:open"))
        self.assertFalse(K.confirm_named(EvilStr("no"), "flap:open"))
        self.assertFalse(K.confirm_named("flap:open", EvilStr("x")))

    def test_adapter_confirms_reject_evil(self):
        for bad in (Evil(), EvilStr("no")):
            ok, _, acts = W.ExhaustFlap().set_mode(
                "open", Gate(), NOW, confirm=bad)
            self.assertFalse(ok)
            self.assertEqual(acts, [])
            ok, _, acts = W.LaunchArm().arm(
                Gate(), NOW, confirm=bad, speed_kmh=0)
            self.assertFalse(ok)
            self.assertEqual(acts, [])
            ok, _, acts = W.AccentTools().apply_accent(
                "orange", True, Gate(), NOW, confirm=bad)
            self.assertFalse(ok)
            self.assertEqual(acts, [])
            ok, _ = F.StrobeGate().start(Gate(), NOW, confirm=bad)
            self.assertFalse(ok)
            ok, _, acts = W.AccentTools().restart_idrive(
                Gate(), NOW, confirm=bad)
            self.assertFalse(ok)
            self.assertEqual(acts, [])

    def test_restore_restart_append_rejects_evil_confirm(self):
        a = W.AccentTools()
        a.apply_accent("orange", True, Gate(), NOW,
                       confirm="accent:orange")
        a.ack(True)
        acts = a.restore_factory(Gate(), NOW, confirm=Evil())
        self.assertEqual([x.kind for x in acts], ["accent-restore"])

    def test_real_confirms_still_work(self):
        ok, _, acts = W.ExhaustFlap().set_mode(
            "open", Gate(), NOW, confirm="flap:open")
        self.assertTrue(ok)
        self.assertTrue(acts)
        ok, _ = F.StrobeGate().start(Gate(), NOW,
                                     confirm="strobe:start")
        self.assertTrue(ok)


class TestExactIdentity(unittest.TestCase):
    def test_flap_owner_mode_other_owner(self):
        with self.assertRaises(ValueError):
            W.ExhaustFlap(owner=Evil())
        ok, _, acts = W.ExhaustFlap().set_mode(
            Evil(), Gate(), NOW, confirm="flap:open")
        self.assertFalse(ok)
        self.assertEqual(acts, [])
        # One-owner interlock: evil other_owner claimed to be
        # the holder and bypassed it.
        ok, why, acts = W.ExhaustFlap().set_mode(
            "open", Gate(), NOW, confirm="flap:open",
            other_owner=Evil())
        self.assertFalse(ok)
        self.assertIn("held by", why)
        self.assertEqual(acts, [])
        ok, _, _ = W.ExhaustFlap().set_mode(
            "open", Gate(), NOW, confirm="flap:open",
            other_owner="codes")
        self.assertTrue(ok)

    def test_xdrive_target_exact_int(self):
        for bad in (Evil(), True, 0.0, "0"):
            ok, _, acts = W.XDrive().set_mode(
                bad, Gate(), NOW, confirm="xdrive:0")
            self.assertFalse(ok)
            self.assertEqual(acts, [])

    def test_tune_vendor_evil_refuses_structured(self):
        # Previously KeyError at SLOT_BOUNDS[vendor].
        ok, _ = W.TuneSlot().identify(
            Evil(), {1: {0x12: b"x", 0x13: b"y"}}, 1)
        self.assertFalse(ok)
        ok, _ = W.TuneSlot().identify(
            EvilStr("bm3"), {1: {0x12: b"x", 0x13: b"y"}}, 1)
        self.assertFalse(ok)

    def test_accent_name_exact_str(self):
        # EvilStr("factory").lower() hid the reserved name.
        ok, _, acts = W.AccentTools().apply_accent(
            EvilStr("factory"), True, Gate(), NOW,
            confirm="accent:factory")
        self.assertFalse(ok)
        self.assertEqual(acts, [])

    def test_scan_transport_nbt_status_generation(self):
        ok, _ = F.ScanPlan().start(True, True, Evil(), False)
        self.assertFalse(ok)
        for bad in (0, [], None, "false", Evil()):
            ok, why = F.ScanPlan().start(True, True, "HSFZ", bad)
            self.assertFalse(ok, bad)
            self.assertIn("NBT-AAD", why)
        ok, _ = F.ScanPlan().start(True, True, "HSFZ", False)
        self.assertTrue(ok)
        plan = F.ScanPlan()
        plan.start(True)
        self.assertFalse(plan.accept_reply(0x12, 0x12,
                                           generation=Evil()))
        self.assertTrue(plan.accept_reply(0x12, 0x12, generation=1))
        with self.assertRaises(ValueError):
            plan.record(0x12, Evil())
        self.assertEqual(plan.results, {})

    def test_da2e_provenance_cannot_be_hidden(self):
        for src in (EvilStr("DA2E"), "DA2E-x", "DA2E\x00",
                    "da2e (egs)"):
            g = F.VehicleGate(t=NOW, park=True, speed_kmh=0,
                              park_source=src,
                              da2e_calibrated=False)
            ok, _ = g.parked_speed0(NOW, 2.0)
            self.assertFalse(ok, src)
        g = F.VehicleGate(t=NOW, park=True, speed_kmh=0,
                          park_source="DA2E", da2e_calibrated=True)
        self.assertTrue(g.parked_speed0(NOW, 2.0)[0])

    def test_clear_codes_and_fault_code_exact_str(self):
        # EvilStr.upper() forged the snapshot code match.
        with self.assertRaises(ValueError):
            F.fault_details(0x12, [(EvilStr("123456"), 0x0C)])
        self.assertIsNone(F.parse_dtc_reply(
            0x12, b"\x59\x02\x0c\x12\x34\x56\x0c", mask=True))
        flow = F.ClearFlow()
        flow.record_snapshot_reply(
            0x12, b"\x59\x02\x0c\x12\x34\x56\x0c", NOW)
        ok, _ = flow.request_clear(0x12, Gate(), NOW)
        self.assertTrue(ok)
        ok, _ = flow.confirm(0x12, [EvilStr("xxxxxx")], Gate(), NOW)
        self.assertFalse(ok)
        self.assertEqual(flow.state, "awaiting-confirm")


class TestLampDomain(unittest.TestCase):
    def test_malformed_refuses_on_exact_off_allowed(self):
        for args in (("x", 0x01, 1), (2, 0x01, 1), (-1, 0x01, 1),
                     (0, 256, 1), (0, True, 1), (0, 0x05, "yes"),
                     (0, 0x05, 2), (0, 0x05, -1)):
            self.assertFalse(K.lamp_allowed(*args), args)
            self.assertFalse(F.lamp_allowed(*args), args)
        for args in ((2, 0x01, 0), (0, 256, False), ("x", 3, 0)):
            self.assertTrue(K.lamp_allowed(*args), args)

    def test_valid_table_unchanged(self):
        self.assertFalse(K.lamp_allowed(True, 0x03, 1))
        self.assertTrue(K.lamp_allowed(True, 0x03, 0))
        self.assertTrue(K.lamp_allowed(1, 0x05, 1))
        for code in (0x01, 0x02, 0xFE):
            self.assertFalse(K.lamp_allowed(False, code, 1))
            self.assertTrue(K.lamp_allowed(0, code, 0))


class TestGateClockDomain(unittest.TestCase):
    def test_bad_now_refuses_before_witness(self):
        for bad in (math.nan, math.inf, -1, "1000", None,
                    10**30, True):
            ok, why = F.gate_witness(Gate(), bad, 2.0)
            self.assertFalse(ok, bad)
            self.assertIn("clock", why)
            ok, _, acts = W.ExhaustFlap().set_mode(
                "open", Gate(), bad, confirm="flap:open")
            self.assertFalse(ok, bad)
            self.assertEqual(acts, [])

    def test_huge_max_age_refuses(self):
        for bad in (math.nan, math.inf, -1, 61, 10**9, "2"):
            ok, _ = F.gate_witness(Gate(), NOW, bad)
            self.assertFalse(ok, bad)
        self.assertTrue(F.gate_witness(Gate(), NOW, 2.0)[0])
        self.assertTrue(F.gate_witness(Gate(), NOW, 60)[0])

    def test_adapters_not_wedged_by_bad_clock(self):
        flap = W.ExhaustFlap()
        ok, _, _ = flap.set_mode("open", Gate(), math.nan,
                                 confirm="flap:open")
        self.assertFalse(ok)
        ok, _, acts = flap.set_mode("open", Gate(), NOW,
                                    confirm="flap:open")
        self.assertTrue(ok)
        self.assertTrue(acts)


if __name__ == "__main__":
    unittest.main()
