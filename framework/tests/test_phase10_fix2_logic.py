"""Phase 10 FIX2 logic residuals (re-audit D partials).

Canonical bytes in workers.py + native; adapters delegate.
Covers: strobe/xDrive/clear adapter parity, workers re-read NRC
never completes, strobe_step confirm+session, strobe_stop mask
ignored, direct OFF paths ungated.  PC/mock only."""
import sys
import unittest
from pathlib import Path

FW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FW))
from mdeck import f90logic, workers as w, writeops  # noqa: E402
from mdeck.f90logic import StrobeGate, VehicleGate  # noqa: E402

NOW = 1000.0
GATE = VehicleGate(t=NOW, park=True, speed_kmh=0, ignition_on=True,
                   engine_on=False)
MOVING = VehicleGate(t=NOW, park=False, speed_kmh=30,
                     ignition_on=True, engine_on=True)


def pairs(acts):
    return [(a.ecu, a.payload) for a in acts]


def wpairs(acts):
    return [(a.ecu, a.data) for a in acts]


def running_strobe():
    s = StrobeGate()
    assert s.start(GATE, NOW, confirm="strobe:start")[0]
    for ecu in (f90logic.BDC, f90logic.FLM_LEFT, f90logic.FLM_RIGHT):
        assert s.open_session(ecu, GATE, NOW)[0]
    return s


class TestAdapterParity(unittest.TestCase):
    """D-H1 residual: strobe + xDrive-write + clear-adapter bytes."""

    def test_strobe_frames_parity(self):
        s = running_strobe()
        # held mirror/rear == workers held frames in a step
        st, step = w.strobe_step(0x0F, 100, 50, 1, 0, 0,
                                 confirm=1, session_mask=0x0F)
        self.assertEqual(st, w.OK)
        got = []
        for out in (0x10, 0x11, 0x20, 0x21):
            ok, _, acts = s.hold_output(out, 100, GATE, NOW)
            self.assertTrue(ok)
            got += pairs(acts)
        self.assertEqual(got, wpairs(step))
        # FLM whole-side == workers FLM frame (both sides, pwm
        # range).  Toggles paced 250 ms/side (2026-12-14), so
        # advance the clock with a fresh gate each toggle.
        t = NOW
        for side, bit in (("left", 4), ("right", 5)):
            for pwm in (1, 50, 100):
                t += 0.3
                gate = VehicleGate(t=t, park=True, speed_kmh=0,
                                   ignition_on=True,
                                   engine_on=False)
                ok, _, acts = s.flm_whole_side(side, pwm, gate, t)
                self.assertTrue(ok)
                st, step = w.strobe_step(1 << bit, pwm, 50, 1, 0, 0,
                                         confirm=1,
                                         session_mask=1 << bit,
                                         now_ms=int(t * 1000),
                                         pacer=w.FlmPacer())
                self.assertEqual(pairs(acts), wpairs(step))
        # timed high == workers timed frame; end ticks=1 too.
        # Phase 19 D19-01: the step clock is monotonic -- use
        # the advanced t, not NOW (backwards hands back).
        gate = VehicleGate(t=t, park=True, speed_kmh=0,
                           ignition_on=True, engine_on=False)
        ok, _, acts = s.timed_function(0x05, 50, gate, t)
        st, step = w.strobe_step(0x80, 100, 50, 1, 0, 0,
                                 confirm=1, session_mask=0x80)
        self.assertEqual(pairs(acts), wpairs(step))
        ok, _, acts = s.timed_function(0x05, 1, gate, t)
        self.assertEqual(pairs(acts),
                         wpairs([w.strobe_timed_action(0x05, 1)]))
        # sessions == workers sessions for the full mask
        s2 = StrobeGate()
        s2.start(GATE, NOW, confirm="strobe:start")
        got = []
        for ecu in (f90logic.BDC, f90logic.FLM_LEFT,
                    f90logic.FLM_RIGHT):
            got += pairs(s2.open_session(ecu, GATE, NOW)[2])
        st, sess = w.strobe_sessions(0xFF & ~0x40, 1, 0, 0, 1)
        self.assertEqual(got, wpairs(sess))
        # STOP hand-back set == workers stop-all set (order differs:
        # adapter is write-order/tracked, workers mask order)
        s3 = running_strobe()
        s3.hold_output(0x10, 100, GATE, NOW)
        s3.hold_output(0x21, 100, GATE, NOW)
        s3.flm_whole_side("left", 100, GATE, NOW)
        s3.timed_function(0x05, 50, GATE, NOW)
        stop = pairs(s3.stop(NOW))
        st, wall = w.strobe_stop_all()
        # Adapter STOP is a superset: every canonical hand-back
        # plus ends for the full timed allowlist.
        for item in wpairs(wall):
            self.assertIn(item, stop)
        # every workers hand-back frame is adapter-emittable OFF
        for out in (0x10, 0x11, 0x20, 0x21):
            ok, _, acts = StrobeGate().hold_output(out, 0, MOVING, NOW)
            self.assertTrue(ok)
            self.assertEqual(pairs(acts),
                             wpairs([w.strobe_handback_action(out)]))

    def test_xdrive_bytes_parity(self):
        xd = writeops.XDrive()
        self.assertEqual(xd.READ, w.xdrive_read_action().data)
        for target in (0, 1):
            self.assertEqual(xd.WRITE[target],
                             w.xdrive_write_action(target).data)
        # write path: adapter set_mode == workers start write
        xd.capability(b"\x62\xdb\xe1\x01")
        xd.identity_from_f150(bytes.fromhex("62f1500f2850"))  # verified-write DSC (D17-02)
        ok, _, acts = xd.set_mode(0, GATE, NOW, confirm="xdrive:0")
        self.assertTrue(ok)
        st, _, wacts, _ = w.XDrive().start(0, 1, 1, 0, 0, 1,
                                           dsc_index=0x0F2850)
        self.assertEqual(pairs(acts), wpairs(wacts))
        # cached-target verify + restore == workers read/restore
        xd2 = writeops.XDrive()
        xd2.capability(b"\x62\xdb\xe1\x00")
        ok, _, acts = xd2.set_mode(0, GATE, NOW, confirm="xdrive:0")
        self.assertEqual(pairs(acts),
                         wpairs([w.xdrive_read_action()]))
        # Pending restore supersedes (adapter); canonical
        # restore with bound verified identity matches bytes.
        wxd = w.XDrive()
        wxd.start(0, 1, 1, 0, 0, 1, dsc_index=0x0F2850)
        self.assertEqual(pairs(xd.restore(NOW)),
                         wpairs(wxd.restore_plan()[1]))

    def test_clear_adapter_bytes_parity(self):
        # f90 adapter drives workers.ClearFlow; every emitted byte
        # must equal the canonical sequence for the same replies.
        flow = f90logic.ClearFlow()
        flow.record_snapshot_reply(0x12, bytes.fromhex("59020c1381042f"), NOW)
        self.assertTrue(flow.request_clear(0x12, GATE, NOW)[0])
        ok, act = flow.confirm(0x12, ["138104"], GATE, NOW)
        self.assertTrue(ok)
        seq = w.ClearFlow()
        st, _, acts, _ = seq.start(0x12, 1, 1, 0, 0, 1,
                                   snapshot_count=1,
                                   confirm_named_count=1,
                                   ignition_on=1, engine_on=0)
        self.assertEqual((act.ecu, act.payload), wpairs(acts)[0])
        # NRC21 retry, then positive, info erase, re-read: adapter
        # pending_actions == canonical acts at each step
        for reply in (b"\x7f\x14\x21", b"\x54\xff\xff\xff",
                      b"\x71\x01\x0f\x06"):
            code = flow._reply_code(reply)
            st, _, acts, _ = seq.reply(code)
            self.assertTrue(flow.clear_reply(0x12, reply, NOW)[0])
            self.assertEqual(pairs(flow.pending_actions), wpairs(acts))


class TestClearRereadNrc(unittest.TestCase):
    """D-H3 residual: re-read NRC codes are unresolved, not done."""

    def _to_reread(self, extended=False):
        f = w.ClearFlow()
        f.start(0x12, 1, 1, 0, 0, 1, snapshot_count=1,
                confirm_named_count=1, ignition_on=1, engine_on=0)
        if extended:
            for code in (2, 0, 0, 0):   # session path to re-read
                f.reply(code)
        else:
            for code in (0, 0):
                f.reply(code)
        assert f.state == 6, f.state
        return f

    def test_nrc_codes_never_complete(self):
        for code in (1, 2, 3, 4, 9, -1):
            f = self._to_reread()
            st, state, acts, _ = f.reply(code)
            self.assertNotEqual(state, 7, code)      # never done
            self.assertEqual(state, 6, code)         # re-read again
            self.assertEqual([a.data.hex() for a in acts],
                             ["19020c"], code)
            st, state, acts, _ = f.reply(0)          # positive ends
            self.assertEqual((st, state), (w.OK, 7), code)

    def test_bounded_then_unresolved_and_recovery(self):
        f = self._to_reread(extended=True)
        for _ in range(4):
            st, state, _, _ = f.reply(1)             # NRC21 class
            self.assertEqual(state, 6)
        st, state, acts, _ = f.reply(2)              # 5th failure
        self.assertEqual((st, state), (w.UNRESOLVED, 8))
        # Phase 14 D-M6: exhaustion emits the 10 01 hand-back
        # restore (extended session never stranded); recovery
        # re-read runs in default session, no duplicate restore.
        self.assertEqual([(a.data.hex(), a.handback) for a in acts],
                         [("1001", True)])
        st, state, acts, _ = f.retry_reread()
        self.assertEqual([a.data.hex() for a in acts], ["19020c"])
        st, state, acts, _ = f.reply(0)
        self.assertEqual(state, 7)
        self.assertEqual(acts, [])


class TestStrobeStepConfirmSession(unittest.TestCase):
    """D-M2 residual: step requires confirm + prior sessions."""

    def test_confirm_required(self):
        for confirm in (None, 0, 2, "yes", 1.0):
            st, acts = w.strobe_step(0x0F, 100, 50, 1, 0, 0,
                                     confirm=confirm,
                                     session_mask=0x0F)
            self.assertEqual((st, acts), (w.CONFIRM, []), confirm)
        # fail-closed defaults: no confirm/session args at all
        self.assertEqual(w.strobe_step(0x0F, 100, 50, 1, 0, 0)[0],
                         w.CONFIRM)

    def test_session_coverage_required(self):
        for sess in (0, 0x07, 0xF0):
            st, acts = w.strobe_step(0x0F, 100, 50, 1, 0, 0,
                                     confirm=1, session_mask=sess)
            self.assertEqual((st, acts), (w.GATE, []), hex(sess))
        # sessions opened for a superset cover a subset step
        st, sess_acts = w.strobe_sessions(0xBF, 1, 0, 0, 1)
        self.assertEqual(st, w.OK)
        st, acts = w.strobe_step(0x03, 100, 50, 1, 0, 0,
                                 confirm=1, session_mask=0xBF)
        self.assertEqual(st, w.OK)
        self.assertEqual(len(acts), 2)
        # empty step needs confirm but no session
        st, acts = w.strobe_step(0, 100, 50, 1, 0, 0, confirm=1)
        self.assertEqual((st, acts), (w.OK, []))


class TestStrobeStopMaskIgnored(unittest.TestCase):
    """D-M4 residual: incomplete mask cannot strand outputs."""

    def test_any_mask_is_stop_all(self):
        want = wpairs(w.strobe_stop_all()[1])
        for mask in (0, 1, 0x0F, 0x40, 0xFF, 0x100, -1):
            st, acts = w.strobe_stop(mask)
            self.assertEqual(st, w.OK, mask)
            self.assertEqual(wpairs(acts), want, mask)
        for out in ("10", "11", "20", "21"):
            self.assertIn((0x40, bytes.fromhex(f"2f450100{out}00")),
                          want)
        self.assertIn((0x40, bytes.fromhex("2ed54200030001")), want)


class TestOffPathsUngated(unittest.TestCase):
    """D-M4 residual: direct OFF calls, never started, moving gate,
    no session -- all emit hand-back; ON paths stay gated."""

    def test_beam_off_direct(self):
        s = StrobeGate()
        for side in ("left", "right"):
            for kind in ("low", "high"):
                ok, _, acts = s.beam(side, kind, False, MOVING, NOW)
                self.assertTrue(ok, (side, kind))
                # Routine stop, not whole-side PWM 0 (D-M6).
                self.assertEqual(acts[0].payload,
                                 w.flm_stop_action(acts[0].ecu).data)
        for kind, fn in (("low", 0x03), ("high", 0x05)):
            ok, _, acts = s.beam("both", kind, False, MOVING, NOW)
            self.assertTrue(ok, kind)
            self.assertEqual(pairs(acts), wpairs(
                [w.strobe_timed_action(fn, 1)]))
        self.assertFalse(s.flm_active)
        self.assertFalse(s.timed)

    def test_timed_end_and_flm_zero_direct(self):
        s = StrobeGate()
        ok, _, acts = s.timed_function(0x05, 1, MOVING, NOW)
        self.assertTrue(ok)
        ok, _, acts = s.timed_function(0x03, 1, None, NOW)
        self.assertTrue(ok)                  # dipped end allowed
        ok, _, acts = s.flm_whole_side("left", 0, MOVING, NOW)
        self.assertTrue(ok)
        self.assertEqual(acts[0].ecu, f90logic.FLM_LEFT)
        # ON directions still refuse ungated/session-less
        self.assertFalse(s.timed_function(0x05, 50, MOVING, NOW)[0])
        self.assertFalse(s.flm_whole_side("left", 100, MOVING, NOW)[0])
        self.assertFalse(s.beam("both", "high", True, MOVING, NOW)[0])
        self.assertFalse(s.beam("left", "low", True, MOVING, NOW)[0])

    def test_hold_output_zero_direct(self):
        s = StrobeGate()
        for out in (0x10, 0x01, 0x02, 0x30):  # mapped/dipped/unmapped
            ok, _, acts = s.hold_output(out, 0, MOVING, NOW)
            self.assertTrue(ok, hex(out))
            self.assertEqual(pairs(acts), wpairs(
                [w.strobe_handback_action(out)]))
            self.assertNotIn(out, s.held)     # never tracked held
        # virtual/bulk refused even OFF (never emitted)
        for out in (0x0D, 0x0E, 0xFE):
            self.assertFalse(s.hold_output(out, 0, MOVING, NOW)[0])
        # held then direct OFF while moving: released + tracked
        s2 = running_strobe()
        s2.hold_output(0x10, 100, GATE, NOW)
        ok, _, acts = s2.hold_output(0x10, 0, MOVING, NOW)
        self.assertTrue(ok)
        self.assertNotIn(0x10, s2.held)
        self.assertIn(0x10, s2.awaiting_handback)


if __name__ == "__main__":
    unittest.main()
