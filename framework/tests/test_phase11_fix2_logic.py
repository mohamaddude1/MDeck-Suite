"""Phase 11 FIX Team 2: audit-D logic/writeops Highs + Mediums.

PC/mock only.  Car-proven remains 0/11; nothing here touches a car.
"""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mdeck import capture, f90logic, payload_config as pc, rehearsal  # noqa: E402
from mdeck import workers as w, writeops  # noqa: E402
from mdeck.f90logic import ClearFlow, StrobeGate, VehicleGate  # noqa: E402

NOW = 1000.0
GATE = VehicleGate(t=NOW, park=True, speed_kmh=0, ignition_on=True,
                   engine_on=False)
MOVING = VehicleGate(t=NOW, park=False, speed_kmh=30,
                     ignition_on=True, engine_on=True)


def record(items):
    codes = [1, 4, 11, 16] + list(range(20, 20 + items))
    body = b"".join(bytes([codes[i], 1, 0, 0, 0, 0, 0, 0])
                    for i in range(items))
    return bytes([1, 1, 0x07, 0xE8, 0, 0, 0, 0, 0, 1] + list(b"BMW\x00\x00\x00\x00")
                 + [1, items]) + body


def clear_flow():
    f = ClearFlow()
    f.record_snapshot_reply(0x12, bytes.fromhex("59020c1381042f"), NOW)
    assert f.request_clear(0x12, GATE, NOW)[0]
    assert f.confirm(0x12, ["138104"], GATE, NOW)[0]
    return f


def running_strobe():
    s = StrobeGate()
    assert s.start(GATE, NOW, confirm="strobe:start")[0]
    for ecu in (f90logic.BDC, f90logic.FLM_LEFT, f90logic.FLM_RIGHT):
        assert s.open_session(ecu, GATE, NOW)[0]
    return s


class TestH1History(unittest.TestCase):
    def test_ecu_and_bounds(self):
        for items, ln in ((1, 27), (4, 51), (13, 123)):
            rec = record(items)
            self.assertEqual(len(rec), ln)
            # Standalone add/erase refused; sequence required.
            st, acts = w.history_plan(0, rec, 1, 0, 0, 1,
                                      backup_saved=1, preview=rec)
            # 13 items cannot be a new entry (4 known codes).
            self.assertEqual((st, acts),
                             (w.UNRESOLVED if items <= 4
                              else w.INVALID, []))
        st, acts = w.history_plan(1, b"", 1, 0, 0, 1, backup_saved=1)
        self.assertEqual((st, acts), (w.UNRESOLVED, []))

    def test_invalid_shapes_refused(self):
        for bad in (b"", b"\xaa", b"\xaa" * 26, b"\xaa" * 28,
                    b"\xaa" * 53, b"\xaa" * 124):
            self.assertEqual(
                w.history_plan(0, bad, 1, 0, 0, 1, backup_saved=1,
                               preview=bad)[0], w.INVALID, len(bad))
        # Count byte disagrees with length.
        rec = bytearray(record(1)); rec[18] = 2
        self.assertFalse(w.history_record_valid(bytes(rec)))
        # Erase carries no record.
        self.assertEqual(
            w.history_plan(1, record(1), 1, 0, 0, 1,
                           backup_saved=1)[0], w.INVALID)


class TestH2XDriveBound(unittest.TestCase):
    def test_native_mirror_contract_python_side(self):
        xd = w.XDrive()
        xd.start(0, 1, 1, 0, 0, 1, dsc_index=0x0F2850)
        xd.reply(0, -1)
        for i in range(7):
            st, state, acts, delay = xd.reply(-1, -1)
            self.assertEqual((st, state, delay), (w.OK, 3, 250), i)
            self.assertEqual(len(acts), 1)
        st, state, acts, _ = xd.reply(-1, -1)   # 8th unknown
        self.assertEqual((st, state, acts), (w.UNRESOLVED, 4, []))
        st, state, acts, _ = xd.reply(-1, -1)   # never a 9th poll
        self.assertEqual(st, w.INVALID)

    def test_pending_start_not_overwritten(self):
        xd = w.XDrive()
        xd.start(0, 1, 1, 0, 0, 1, dsc_index=0x0F2850)
        st, state, acts, _ = xd.start(1, 0, 1, 0, 0, 1)
        self.assertEqual((st, state, acts), (w.UNRESOLVED, 2, []))
        self.assertEqual(xd.target, 0)


class TestH3ClearCompletion(unittest.TestCase):
    def _canonical(self, codes):
        f = w.ClearFlow()
        f.start(0x12, 1, 1, 0, 0, 1, snapshot_count=1,
                confirm_named_count=1, ignition_on=1, engine_on=0)
        out = None
        for c in codes:
            out = f.reply(c)
        return f, out

    def test_completion_requires_full_sequence(self):
        # Erase refused, then zero DTCs: not verified.
        f, out = self._canonical([3, 0])
        self.assertEqual((out[0], f.state), (w.UNRESOLVED, 9))
        # Session failed, then zero: not verified.
        f, out = self._canonical([2, 4, 0])
        self.assertEqual(f.state, 9)
        # Info erase failed, then zero: not verified.
        f, out = self._canonical([0, 3, 0])
        self.assertEqual(f.state, 9)
        # Faults remain: not verified.
        f, out = self._canonical([0, 0, 5])
        self.assertEqual(f.state, 9)
        # Full sequence + zero: verified, restore when extended.
        f, out = self._canonical([2, 0, 0, 0, 0])
        self.assertEqual((out[0], f.state), (w.OK, 7))
        self.assertEqual([a.data for a in out[2]], [b"\x10\x01"])

    def test_strict_reply_parsing(self):
        for bad in (b"", b"\x59\x02\x0c", b"\x7f", b"\x00",
                    b"\x54\x00", b"\x7f\x10\x22", b"garbage"):
            f = clear_flow()
            ok, msg = f.clear_reply(0x12, bad, NOW)
            self.assertTrue(ok, bad)
            self.assertIn("malformed", msg, bad)
            # Advanced to re-read only; never to info erase.
            self.assertEqual([a.payload for a in f.pending_actions],
                             [b"\x19\x02\x0c"], bad)
            f.record_reread_reply(0x12, b"\x59\x02\x0c", NOW)
            self.assertEqual(f.state, "not-verified", bad)

    def test_pending_nrc_advances_nothing(self):
        f = clear_flow()
        ok, msg = f.clear_reply(0x12, b"\x7f\x14\x78", NOW)
        self.assertTrue(ok)
        self.assertIn("pending", msg)
        self.assertEqual(f._seq.state, 1)
        self.assertTrue(f.clear_reply(0x12, b"\x54", NOW)[0])
        self.assertEqual([a.payload for a in f.pending_actions],
                         [b"\x31\x01\x0f\x06"])

    def test_no_fabricated_step_replies(self):
        f = clear_flow()
        ok, msg = f.record_reread_reply(0x12, b"\x59\x02\x0c", NOW)
        self.assertFalse(ok)
        self.assertEqual(f.state, "sequence-incomplete")
        self.assertEqual(f._seq.state, 1)   # nothing fabricated
        self.assertIn(0x12, f._clear_unresolved)
        # Feeding the real replies recovers to verified.
        f.clear_reply(0x12, b"\x54", NOW)
        f.clear_reply(0x12, b"\x71\x01\x0f\x06", NOW)
        ok, _ = f.record_reread_reply(0x12, b"\x59\x02\x0c", NOW)
        self.assertTrue(ok)
        self.assertEqual(f.state, "verified")


class TestH4TimedAllowlist(unittest.TestCase):
    def test_allowlist_only(self):
        s = running_strobe()
        for fn in sorted(w.TIMED_ALLOWLIST):
            if fn in (0x03, 0x0C, 0x0D):
                continue    # dipped end-only; brake pair-only
            ok, why, acts = s.timed_function(fn, 50, GATE, NOW)
            self.assertTrue(ok, (hex(fn), why))
        self.assertFalse(s.timed_function(0x0C, 50, GATE, NOW)[0])
        self.assertTrue(s.brake(50, GATE, NOW)[0])
        self.assertFalse(s.timed_function(0x12, 161, GATE, NOW)[0])
        for fn in (0x00, 0x02, 0x06, 0x07, 0x08, 0x10, 0x11,
                   0x15, 0x1D, 0x1E, 0xFF):
            ok, _, acts = s.timed_function(fn, 50, GATE, NOW)
            self.assertFalse(ok, hex(fn))
            self.assertEqual(acts, [])
            # Non-allowlist ends are refused too.
            self.assertFalse(s.timed_function(fn, 1, GATE, NOW)[0],
                             hex(fn))
        # Dipped end + allowlist ends work ungated after restart.
        fresh = StrobeGate()
        for fn in sorted(w.TIMED_ALLOWLIST):
            self.assertTrue(
                fresh.timed_function(fn, 1, MOVING, NOW)[0], hex(fn))


class TestMediums(unittest.TestCase):
    def test_m1_weaker_is_silent_bank(self):
        self.assertEqual(w.twin_boost(100000, 100000, 0, 9999)[3],
                         0x13)
        self.assertEqual(w.twin_boost(100000, 100000, 9999, 0)[3],
                         0x12)

    def test_m3_pending_overwrite_refused(self):
        flap = writeops.ExhaustFlap(variant=2)
        self.assertTrue(flap.set_mode("open", GATE, NOW,
                                      confirm="flap:open")[0])
        self.assertFalse(flap.set_mode("closed", GATE, NOW,
                                       confirm="flap:closed")[0])
        self.assertEqual(flap.pending_mode, "open")

        xd = writeops.XDrive()
        xd.capability(b"\x62\xdb\xe1\x01")
        xd.identity_from_f150(bytes.fromhex("62f1500f2850"))  # verified-write DSC (D17-02)
        self.assertTrue(xd.set_mode(0, GATE, NOW, confirm="xdrive:0")[0])
        self.assertFalse(xd.set_mode(1, GATE, NOW, confirm="xdrive:1")[0])
        # Caller-supplied target cannot override stored target.
        ok, msg = xd.readback(b"\x62\xdb\xe1\x00", 1)
        self.assertFalse(ok)
        self.assertTrue(xd.unresolved)
        # Phase 14 D-L1: read-back in write phase is dropped;
        # write reply first, then read-back confirms.
        self.assertFalse(xd.readback(b"\x62\xdb\xe1\x00", 0)[0])
        xd.write_reply(b"\x6e\xdb\xe1", 0)
        self.assertTrue(xd.readback(b"\x62\xdb\xe1\x00", 0)[0])

    def test_m3_unknown_outcome_retained(self):
        ts = writeops.TuneSlot()
        twin = {1: {0x12: b"\x2e\x01", 0x13: b"\x2e\x01"},
                2: {0x12: b"\x2e\x02", 0x13: b"\x2e\x02"}}
        ts.identify("mhd", twin, 1)
        ts.set_slot(2, GATE, NOW, confirm="tune:2")
        self.assertFalse(ts.readback(None)[0])
        self.assertTrue(ts.unresolved)
        self.assertFalse(ts.set_slot(1, GATE, NOW, confirm="tune:1")[0])
        # Phase 15 D-M3: placeholder pending (nothing sent)
        # read-back records bank state at most, never confirms.
        self.assertFalse(ts.readback({0x12: 2, 0x13: 2})[0])
        self.assertNotEqual(ts.current, 2)
        self.assertEqual(ts.bank_current, {0x12: 2, 0x13: 2})

        at = writeops.AccentTools()
        at.apply_accent("copper", True, GATE, NOW, confirm="accent:copper")
        at.ack(False)
        self.assertTrue(at.unresolved)
        self.assertFalse(at.apply_accent("blue", True, GATE, NOW,
                                         confirm="accent:blue")[0])

        la = writeops.LaunchArm()
        la.arm(GATE, NOW, confirm="launch:arm", speed_kmh=0)
        la.ack(False)
        self.assertTrue(la.unresolved)
        self.assertFalse(la.arm(GATE, NOW, confirm="launch:arm",
                                speed_kmh=0)[0])
        self.assertTrue(la.disarm())
        self.assertFalse(la.unresolved)

    def test_m4_stop_all_and_direct_off_tracking(self):
        s = StrobeGate()
        acts = s.stop(NOW)
        self.assertEqual(len(acts), 23)
        pairs = {(a.ecu, a.payload) for a in acts}
        for a in w.strobe_stop_all()[1]:
            self.assertIn((a.ecu, a.data), pairs)
        self.assertFalse(s.zero_held)
        fresh = StrobeGate()
        ok, _, _ = fresh.hold_output(0x10, 0, MOVING, NOW)
        self.assertTrue(ok)
        self.assertIn(0x10, fresh.awaiting_handback)
        self.assertFalse(fresh.zero_held)

    def test_m4_keepalive_session_loss_retry_once(self):
        s = running_strobe()
        self.assertEqual([a.payload for a in s.keepalive_plan()],
                         [b"\x3e\x80"] * 3)
        ok, _, acts = s.session_loss(0x43, 0x7E, GATE, NOW)
        self.assertTrue(ok)
        self.assertEqual(acts[0].payload, b"\x10\x03")
        ok, _, acts = s.session_loss(0x43, 0x7F, GATE, NOW)
        self.assertFalse(ok)          # second loss: stop-all
        self.assertEqual(len(acts), 23)

    def test_m5_cbs_binding(self):
        sr = writeops.ServiceReset()
        bad = {"avail": -999, "count": -5, "value": -1}
        self.assertFalse(sr.request(0x01, 6, bad, GATE, NOW,
                                    confirm_item=0x01)[0])
        before = writeops.cbs_bound_state(0x01, 0x12, 6, 80, 3, 300,
                                          NOW)
        self.assertFalse(sr.request(0x01, 6, before, GATE, NOW,
                                    confirm_item=0x01)[0])
        # Unbound/plausible-looking after-state cannot confirm.
        self.assertFalse(sr.verify({"avail": 999, "count": 0,
                                    "value": 0})[0])
        self.assertFalse(sr.unresolved)
        after = writeops.cbs_bound_state(0x01, 0x12, 6, 100, 4,
                                         1500, NOW)
        self.assertFalse(sr.verify(after, NOW)[0])
        # Actual-reply parser binds the item from the list.
        item = bytes([0x01, 0x05, 0xDC, 0x01, 3, 0x50, 0xFF, 6, 27,
                      0xFF, 0, 0])
        st = writeops.cbs_state_from_reply(
            0x01, 0x12, bytes.fromhex("62f1500f2422"),
            b"\x62\x10\x01" + item, NOW)
        self.assertEqual((st["avail"], st["count"], st["value"]),
                         (0x50, 3, 1500))
        self.assertIsNone(writeops.cbs_state_from_reply(
            0x02, 0x29, bytes.fromhex("62f1500f2100"),
            b"\x62\x10\x01" + item, NOW))
        # Cluster reply labelled as DME proves nothing.
        self.assertIsNone(writeops.cbs_state_from_reply(
            0x01, 0x12, bytes.fromhex("62f1500f2270"),
            b"\x62\x10\x01" + item, NOW))

    def test_m6_type_domain(self):
        self.assertFalse(w.gate_ok(True, False, False))
        self.assertFalse(w.gate_ok(1.0, 0.0, 0.0))
        self.assertTrue(w.gate_ok(1, 0, 0))
        self.assertEqual(w.scan_plan(True)[0], w.INVALID)
        self.assertEqual(w.scan_plan(3, address=True)[0], w.INVALID)
        self.assertEqual(w.strobe_sessions(True, 1, 0, 0, 1)[0],
                         w.INVALID)
        self.assertEqual(w.da2e_park(0, 6, "yes", 0, 6, 4, 0), -1)
        self.assertEqual(w.da2e_park(256, 6, 1, 0, 6, 4, 0), -1)
        xd = w.XDrive()
        self.assertEqual(xd.start(True, 1, 1, 0, 0, 1)[0], w.INVALID)
        self.assertEqual(w.XDrive().start(0, True, 1, 0, 0, 1)[0],
                         w.INVALID)
        with self.assertRaises(ValueError):
            w.Launch(mode=99)
        self.assertEqual(w.Warmup(need=0).update(0, 0), (0, 0, 3))
        f = w.ClearFlow()
        self.assertEqual(
            f.start(0x12, True, 1, 0, 0, 1, snapshot_count=True,
                    confirm_named_count=True, ignition_on=1,
                    engine_on=0)[0], w.INVALID)

    def test_m7_flap_twin_completion(self):
        flap = writeops.ExhaustFlap()
        flap.set_mode("open", GATE, NOW, confirm="flap:open")
        flap.probe_reply(b"\x6f\x60\xfd", GATE, NOW)
        flap.ack_reply(0x13, b"\x6f\x60\xfd", GATE, NOW)
        flap.probe_reply(b"\x7f\x2f\x13", GATE, NOW)
        flap.ack_reply(0x13, b"\x7f\x2f\x13", GATE, NOW)
        flap.probe_reply(b"\x6f\x60\xfd", GATE, NOW)
        self.assertEqual(flap.mode, "auto")   # twin reply outstanding
        flap.ack_reply(0x13, b"\x6f\x60\xfd", GATE, NOW)
        self.assertEqual(flap.mode, "open")
        # Boolean ack refused (NRC class lost).
        self.assertFalse(flap.ack(0x13, True))
        flap2 = writeops.ExhaustFlap()
        flap2.handback(NOW, "exit", always=True)
        self.assertEqual(flap2.pending_handback, [0x12, 0x13])
        flap2.handback_reply(0x12, b"\x6f\x60\xfd")
        ok, _, acts = flap2.handback_reply(0x13, b"\x6f\x60\xfd")
        # Unknown variant: 611E also released after positive 60FD.
        self.assertTrue(acts)
        flap2.handback_reply(0x12, b"\x6f\x61\x1e")
        ok, _, _ = flap2.handback_reply(0x13, b"\x6f\x61\x1e")
        self.assertTrue(ok)

    def test_m8_widening_refused_at_construction(self):
        with self.assertRaises(ValueError):
            ClearFlow(allowed_ecus=(0x01,))
        with self.assertRaises(ValueError):
            ClearFlow(allowed_ecus=(0x12, 0x40))
        f = ClearFlow(allowed_ecus=(0x12,))
        self.assertEqual(f.allowed, (0x12,))

    def test_m9_synthetic_never_evidence(self):
        v = capture.validate_da2e_capture(
            capture.synthetic_da2e_capture("calgon"))
        self.assertEqual(v["label"], "COMPLETE-SYNTHETIC")
        self.assertTrue(v["synthetic"])
        self.assertFalse(v["evidence"])
        doc = capture.synthetic_da2e_capture("calgon")
        doc["synthetic"] = False
        v = capture.validate_da2e_capture(doc)
        self.assertEqual(v["label"], "COMPLETE")
        self.assertTrue(v["evidence"])
        v = capture.validate_cbs_capture(
            capture.synthetic_cbs_capture("mirrored"))
        self.assertEqual(v["label"], "COMPLETE-SYNTHETIC")
        self.assertFalse(v["evidence"])
        rv = rehearsal.validate_capture(rehearsal.synthetic_capture())
        self.assertEqual(rv.label, "COMPLETE-SYNTHETIC")
        self.assertFalse(rv.evidence)

    def test_m9_screen_verdict_mirror(self):
        self.assertTrue(pc.screen_txt_verdict(None)[0])
        self.assertTrue(pc.screen_txt_verdict("garbage")[0])
        self.assertTrue(pc.screen_txt_verdict("1440 540 extra")[0])
        self.assertFalse(pc.screen_txt_verdict("1280 480")[0])
        self.assertFalse(pc.screen_txt_verdict("1920 720")[0])


if __name__ == "__main__":
    unittest.main()
