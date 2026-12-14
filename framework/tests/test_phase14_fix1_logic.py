"""Phase 14 FIX1 regressions: Auditor D logic findings H1-H2,
M1-M6, L1-L5 (docs/phase14-audit-D-logic.md).  PC/mock only,
nothing to a car.  Canonical changes are parity-vectored in
native/tests/vectors_workers.txt (1358 total / 1026 unique /
60 kinds; flapnrc + flapnext new)."""
import sys
import unittest
from pathlib import Path

FW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FW))
from mdeck import collector, f90logic, workers as w, writeops  # noqa: E402
from mdeck.f90logic import ClearFlow, StrobeGate, VehicleGate  # noqa: E402

NOW = 1000.0
GATE = VehicleGate(t=NOW, park=True, speed_kmh=0, ignition_on=True,
                   engine_on=False)
MOVING = VehicleGate(t=NOW, park=False, speed_kmh=30,
                     ignition_on=True, engine_on=True)
DTC = bytes.fromhex("59020c1381042f")
REC = bytes([14, 12, 0x07, 0xEA, 0, 0, 0, 0, 0, 1]
            + list(b"BMW\x00\x00\x00\x00") + [1, 1]
            + [1, 1, 0, 0, 0, 0, 0, 0])


def clear_sent():
    c = ClearFlow()
    c.record_snapshot_reply(0x12, DTC, NOW)
    assert c.request_clear(0x12, GATE, NOW)[0]
    assert c.confirm(0x12, ["138104"], GATE, NOW)[0]
    return c


def clear_at_reread(session=False):
    c = clear_sent()
    if session:
        c.clear_reply(0x12, b"\x7f\x14\x22", NOW)   # -> 10 03
        c.clear_reply(0x12, b"\x50\x03", NOW)       # -> erase
    c.clear_reply(0x12, b"\x54", NOW)               # -> info erase
    c.clear_reply(0x12, b"\x71\x01\x0f\x06", NOW)   # -> re-read
    assert c._seq.state == 6
    return c


class TestH1ClearReentrancy(unittest.TestCase):
    def test_request_clear_mid_sequence_refused(self):
        c = clear_sent()
        ok, why = c.request_clear(0x12, GATE, NOW)
        self.assertFalse(ok)
        self.assertIn("outstanding", why)
        self.assertEqual(c.state, "awaiting-reread")
        # Other-bank snapshot still cannot abandon it either.
        with self.assertRaises(ValueError):
            c.record_snapshot_reply(0x13, DTC, NOW)
        # The outstanding step reply is still feedable.
        ok, _ = c.clear_reply(0x12, b"\x54", NOW)
        self.assertTrue(ok)
        self.assertEqual([a.payload for a in c.pending_actions],
                         [b"\x31\x01\x0f\x06"])

    def test_failed_reread_before_step_reply_recovers(self):
        for bad in (None, b"\x59\x02\x0c\x13"):   # none / malformed
            c = clear_sent()
            c.record_reread_reply(0x12, bad, NOW)
            self.assertEqual(c.state, "reread-unknown")
            ok, _ = c.clear_reply(0x12, b"\x54", NOW)
            self.assertTrue(ok, bad)
            self.assertEqual(c.state, "awaiting-reread")
            self.assertEqual([a.payload for a in c.pending_actions],
                             [b"\x31\x01\x0f\x06"])

    def test_caller_reread_labels_only_then_verifies(self):
        c = clear_at_reread()
        ok, _ = c.record_reread(0x12, [], NOW)
        self.assertTrue(ok)
        self.assertEqual(c.state, "not-verified")
        self.assertEqual(c._seq.state, 6)   # not advanced terminal
        self.assertIn(0x12, c._clear_unresolved)
        with self.assertRaises(ValueError):
            c.record_snapshot_reply(0x13, DTC, NOW)
        self.assertFalse(c.request_clear(0x12, GATE, NOW)[0])
        ok, _ = c.record_reread_reply(0x12, b"\x59\x02\x0c", NOW)
        self.assertTrue(ok)
        self.assertEqual(c.state, "verified")
        self.assertNotIn(0x12, c._clear_unresolved)

    def test_abandon_from_caller_label_restores_session(self):
        c = clear_at_reread(session=True)
        c.record_reread(0x12, [], NOW)
        self.assertEqual(c.state, "not-verified")
        ok, _ = c.abandon(NOW)
        self.assertTrue(ok)
        self.assertEqual([(a.payload, a.handback)
                          for a in c.pending_actions],
                         [(b"\x10\x01", True)])
        self.assertIn(0x12, c._clear_unresolved)

    def test_resolve_unresolved_reply_can_still_verify(self):
        c = clear_at_reread()
        c.record_reread(0x12, [], NOW)
        ok, _ = c.resolve_unresolved_reply(0x12, b"\x59\x02\x0c", NOW)
        self.assertTrue(ok)
        self.assertEqual(c.state, "verified")


class TestH2CollectorHandbackInActions(unittest.TestCase):
    def _stop(self):
        return StrobeGate().stop(NOW)

    def test_stop_as_actions_nbt_aad(self):
        t = writeops.SimWriteTransport()
        c = collector.SharedCollector(t, nbt_aad_active=True)
        replies, hb, err = c.run_write(self._stop(),
                                       gate_check=lambda: True)
        self.assertEqual(len(t.sent), 23)
        self.assertTrue(all(r is not None for r in replies))
        self.assertEqual(hb, [])
        self.assertIn("NBT-AAD", err)

    def test_stop_as_actions_no_gate_check(self):
        t = writeops.SimWriteTransport()
        c = collector.SharedCollector(t)
        replies, _hb, err = c.run_write(self._stop())
        self.assertEqual(len(t.sent), 23)
        self.assertTrue(all(r is not None for r in replies))
        self.assertIsNone(err)   # pure hand-back needs no witness

    def test_stop_as_actions_lease_held_and_background(self):
        class Held:
            held = True

            def acquire(self):
                return False

            def release(self):
                pass

            def heartbeat(self):
                return False
        for make in (lambda c: None, lambda c: c.step_aside()):
            t = writeops.SimWriteTransport()
            c = collector.SharedCollector(t, lease=Held())
            make(c)
            replies, _hb, err = c.run_write(
                self._stop(), gate_check=lambda: True)
            self.assertEqual(len(t.sent), 23)
            self.assertTrue(all(r is not None for r in replies))
            self.assertIsNotNone(err)

    def test_mixed_list_gate_loss_handback_still_runs(self):
        t = writeops.SimWriteTransport()
        c = collector.SharedCollector(t)
        act = f90logic.Action("x", 0x40, b"\x22\xf1\x87")
        hb = f90logic.Action("hb", 0x40, b"\x10\x01", handback=True)
        replies, _hbr, err = c.run_write(
            [act, hb], gate_check=lambda: False)
        self.assertEqual(replies[0], None)
        self.assertIsNotNone(replies[1])
        self.assertEqual(t.sent, [(0x40, b"\x10\x01")])
        self.assertIsNotNone(err)

    def test_forged_handback_flag_not_partitioned(self):
        t = writeops.SimWriteTransport()
        c = collector.SharedCollector(t, nbt_aad_active=True)
        forged = f90logic.Action("x", 0x40, b"\x10\x01")
        object.__setattr__(forged, "handback", 1)
        replies, _hb, _err = c.run_write([forged],
                                         gate_check=lambda: True)
        self.assertEqual(t.sent, [])
        self.assertEqual(replies, [None])


class TestM1M2FlapChain(unittest.TestCase):
    def test_canonical_next_table(self):
        nxt = w.flap_handback_next
        self.assertEqual(nxt(3, 0, 2, nrc=0x31), 1)
        self.assertEqual(nxt(3, 0, 2, nrc=0x22), -1)
        self.assertEqual(nxt(3, 0, 3, nrc=0x22), -1)
        self.assertEqual(nxt(3, 0, 4), -1)
        self.assertEqual(nxt(3, 0, 2), -1)      # NRC unthreaded
        self.assertEqual(nxt(3, 1, 0, prev_reply_class=2), 2)
        self.assertEqual(nxt(0, 1, 3, nrc=0x22,
                             prev_reply_class=0), -1)
        self.assertEqual(nxt(0, 1, 3, nrc=0x22,
                             prev_reply_class=4), 2)
        self.assertEqual(nxt(0, 1, 3), -1)      # no prev context
        self.assertEqual(w.flap_reply_nrc(b"\x7f\x2f\x31",
                                          (0x61, 0x1E)), 0x31)
        self.assertIsNone(w.flap_reply_nrc(b"\x7f\x2f\x78",
                                           (0x61, 0x1E)))
        self.assertIsNone(w.flap_reply_nrc(b"\x6f\x61\x1e",
                                           (0x61, 0x1E)))

    def test_regulated_non31_terminal(self):
        flap = writeops.ExhaustFlap(variant=3)
        acts = flap.handback(NOW, "exit", always=True)
        self.assertEqual([a.payload for a in acts],
                         [b"\x2f\x61\x1e\x00"])
        flap.handback_reply(0x12, b"\x7f\x2f\x22")
        ok, _why, acts = flap.handback_reply(0x13, b"\x7f\x2f\x22")
        self.assertFalse(ok)
        self.assertEqual(acts, [])              # no 60FD/60C1 sent
        self.assertEqual(flap.pending_handback, [0x12, 0x13])

    def test_regulated_31_chain_releases_611e_again(self):
        flap = writeops.ExhaustFlap(variant=3)
        flap.handback(NOW, "exit", always=True)
        seen = []
        for ecu, reply in ((0x12, b"\x7f\x2f\x31"),
                           (0x13, b"\x7f\x2f\x31"),
                           (0x12, b"\x6f\x60\xfd"),
                           (0x13, b"\x6f\x60\xfd"),
                           (0x12, b"\x6f\x61\x1e")):
            _ok, _why, acts = flap.handback_reply(ecu, reply)
            seen += [(a.ecu, a.payload) for a in acts]
        self.assertEqual(seen, [(0x13, b"\x2f\x61\x1e\x00"),
                                (0x12, b"\x2f\x60\xfd\x00"),
                                (0x13, b"\x2f\x60\xfd\x00"),
                                (0x12, b"\x2f\x61\x1e\x00"),
                                (0x13, b"\x2f\x61\x1e\x00")])
        ok, _why, acts = flap.handback_reply(0x13, b"\x6f\x61\x1e")
        self.assertTrue(ok)
        self.assertEqual(flap.pending_handback, [])

    def test_unknown_positive_60fd_611e_terminal(self):
        flap = writeops.ExhaustFlap()
        flap.handback(NOW, "exit", always=True)
        flap.handback_reply(0x12, b"\x6f\x60\xfd")
        _ok, _w, acts = flap.handback_reply(0x13, b"\x6f\x60\xfd")
        self.assertEqual([a.payload for a in acts],
                         [b"\x2f\x61\x1e\x00"])
        flap.handback_reply(0x12, b"\x7f\x2f\x22")
        _ok, _w, acts = flap.handback_reply(0x13, b"\x7f\x2f\x22")
        self.assertEqual(acts, [])              # no vacuum 60C1

    def test_unknown_double_failure_vacuum_unverified(self):
        flap = writeops.ExhaustFlap()
        flap.handback(NOW, "exit", always=True)
        flap.handback_reply(0x12, b"\x7f\x2f\x22")
        flap.handback_reply(0x13, b"\x7f\x2f\x22")
        flap.handback_reply(0x12, b"\x7f\x2f\x22")
        _ok, _w, acts = flap.handback_reply(0x13, b"\x7f\x2f\x22")
        self.assertEqual([(a.ecu, a.payload, a.unverified)
                          for a in acts],
                         [(0x12, b"\x2f\x60\xc1\x00", True)])
        _ok, _w, acts = flap.handback_reply(0x12, b"\x6f\x60\xc1")
        self.assertEqual([(a.ecu, a.unverified) for a in acts],
                         [(0x13, True)])

    def test_phase_flag_drops_out_of_phase_and_duplicate(self):
        flap = writeops.ExhaustFlap()
        flap.handback(NOW, "exit", always=True)
        ok, why, acts = flap.handback_reply(0x13, b"\x6f\x60\xfd")
        self.assertFalse(ok)
        self.assertEqual(acts, [])
        self.assertEqual(flap._hb_outcomes[0x13], {})
        self.assertEqual(flap.pending_handback, [0x12, 0x13])
        _ok, _w, acts = flap.handback_reply(0x12, b"\x6f\x60\xfd")
        self.assertEqual([a.ecu for a in acts], [0x13])
        ok, _w, acts = flap.handback_reply(0x12, b"\x6f\x60\xfd")
        self.assertFalse(ok)                    # duplicate dropped
        self.assertEqual(acts, [])              # no 0x13 re-emit
        _ok, _w, acts = flap.handback_reply(0x13, b"\x6f\x60\xfd")
        self.assertEqual([a.payload for a in acts],
                         [b"\x2f\x61\x1e\x00"])

    def test_60c1_labelled_everywhere_canonical(self):
        for variant in (0, 3, 4):
            _st, acts = w.flap_actions(0, variant, 0, 1, 0, 0, 0)
            for a in acts:
                self.assertEqual(a.unverified,
                                 a.data[1:3] == b"\x60\xc1",
                                 (variant, a.data.hex()))
        _st, _stage, acts = w.flap_probe_actions(
            w.FLAP_NEXT_RELEASE_60C1, 1, 0, 1, 0, 0, 1)
        self.assertTrue(all(a.unverified for a in acts))


class TestM3HistoryUnknownFile(unittest.TestCase):
    def _drive(self, old, new):
        h = w.HistoryChange()
        h.begin_write(old, b"", new, "copy-x", 1, 0, 0,
                      "history:write")
        h.evidence_copy(old)
        h.evidence_marker({"copy": "copy-x", "expect": new + old,
                           "add": new})
        h.evidence_lease(True, True)
        return h

    def test_unknown_file_needs_restore_no_rewrite(self):
        h = self._drive(REC, bytes([15]) + REC[1:])
        st, _state, acts = h.step_reply(None, None)
        self.assertEqual(st, w.UNRESOLVED)
        self.assertEqual((h.state, h.outcome),
                         ("done", "needs-restore"))
        self.assertEqual(acts, [])              # no blind re-add
        self.assertEqual(h.copy_name, "copy-x")  # copy named
        self.assertIsNotNone(h._marker)          # marker retained

    def test_unknown_file_empty_old_no_crash(self):
        h = self._drive(b"", REC)
        st, _state, acts = h.step_reply(None, None)
        self.assertEqual((st, h.outcome), (w.UNRESOLVED,
                                           "needs-restore"))
        self.assertEqual(acts, [])
        h = self._drive(REC, bytes([15]) + REC[1:])
        st, _state, _acts = h.step_reply(None, "not-bytes")
        self.assertEqual(h.outcome, "needs-restore")


class TestM4StrobeGateBeforeSession(unittest.TestCase):
    def _running_flm_on(self):
        sg = StrobeGate()
        assert sg.start(GATE, NOW, confirm="strobe:start")[0]
        sg.open_session(f90logic.FLM_LEFT, GATE, NOW)
        ok, _w, _a = sg.flm_element("left", "high", 100, GATE, NOW)
        assert ok and sg.flm_active
        return sg   # BDC session never opened

    def test_gate_loss_hands_back_every_entry(self):
        calls = [
            lambda sg: sg.brake(100, MOVING, NOW),
            lambda sg: sg.timed_function(0x05, 100, MOVING, NOW),
            lambda sg: sg.hold_output(0x10, 100, MOVING, NOW),
            lambda sg: sg.flm_whole_side("right", 100, MOVING, NOW),
        ]
        for call in calls:
            sg = self._running_flm_on()
            ok, why, acts = call(sg)
            self.assertFalse(ok)
            self.assertEqual(len(acts), 23, why)
            self.assertTrue(all(a.handback for a in acts))
            self.assertEqual(sg.state, "handing-back")
            self.assertEqual(sg.flm_active, set())


class TestM5AccentProbation(unittest.TestCase):
    def test_disarm_only_on_acked_restore(self):
        at = writeops.AccentTools()
        at.apply_accent("copper", True, GATE, NOW,
                        confirm="accent:copper")
        at.ack(True)
        self.assertTrue(at.guard.armed)
        acts = at.restore_factory()
        self.assertTrue(at.guard.armed)         # not at emit
        self.assertNotIn("probation ended", acts[0].note)
        at.ack(False)
        self.assertTrue(at.guard.armed)         # auto-revert kept
        self.assertEqual(at.applied, "copper")
        at.ack(True)
        self.assertFalse(at.guard.armed)
        self.assertIsNone(at.applied)


class TestM6ClearExhaustionRestore(unittest.TestCase):
    def test_canonical_exhaustion_emits_restore(self):
        cf = w.ClearFlow()
        cf.start(0x12, 1, 1, 0, 0, 1, snapshot_count=1,
                 confirm_named_count=1, ignition_on=1, engine_on=0)
        for code in (2, 0, 0, 0):
            cf.reply(code)
        for _ in range(4):
            st, state, acts, _d = cf.reply(4)
            self.assertEqual([a.data for a in acts],
                             [b"\x19\x02\x0c"])
        st, state, acts, _d = cf.reply(4)
        self.assertEqual((st, state), (w.UNRESOLVED, 8))
        self.assertEqual([(a.data, a.handback) for a in acts],
                         [(b"\x10\x01", True)])
        self.assertEqual(cf.extended, 0)
        # Abandon/retry emit no duplicate restore.
        _st, _s, acts, _d = cf.abandon()
        self.assertEqual(acts, [])

    def test_adapter_pending_carries_restore_then_verifies(self):
        c = clear_at_reread(session=True)
        for _ in range(5):
            c.record_reread(0x12, None, NOW)
        self.assertEqual(c._seq.state, 8)
        self.assertEqual([(a.payload, a.handback)
                          for a in c.pending_actions],
                         [(b"\x10\x01", True)])
        ok, _ = c.record_reread_reply(0x12, b"\x59\x02\x0c", NOW)
        self.assertTrue(ok)
        self.assertEqual(c.state, "verified")
        self.assertEqual(c.pending_actions, [])  # no duplicate


class TestL1PhaseGuards(unittest.TestCase):
    def test_tune_second_reply_only_after_release(self):
        ts = writeops.TuneSlot()
        twin = {1: {0x12: b"\x2e\x01", 0x13: b"\x2e\x01"},
                2: {0x12: b"\x2e\x02", 0x13: b"\x2e\x02"}}
        ts.identify("mhd", twin, 1)
        ts.set_slot(2, GATE, NOW, confirm="tune:2")  # placeholder
        ok, _w, _a = ts.write_reply(0x13, b"\x6e\x02")
        self.assertFalse(ok)
        self.assertEqual(ts._bank_write, {})

    def test_tune_sendable_second_release_once(self):
        profile = {1: {0x12: b"\x2e\xf0\x01\x01",
                       0x13: b"\x2e\xf0\x01\x01"},
                   2: {0x12: b"\x2e\xf0\x01\x02",
                       0x13: b"\x2e\xf0\x01\x02"}}
        marker = bytearray(255)
        marker[:4] = b"BM3_"
        marker[68:72] = b"~|~_"
        marker[72:84] = b"#S63TU2ABCDE"
        evidence = {
            "profile_digest":
                writeops.TuneSlot.profile_digest(profile),
            "captured": {
                "ecu": 0x12,
                "marker_request": b"\x23\x14\x80\x7f\xfe\x50\xff",
                "marker_reply": b"\x63" + bytes(marker),
                "rom_row": "S63TU2",
                "current_readbacks": {
                    ecu: {"request":
                          b"\x23\x14\x00\x00\x00\x01\x01",
                          "reply": b"\x63\x00"}
                    for ecu in (0x12, 0x13)}}}
        ts = writeops.TuneSlot()
        assert ts.identify("bm3", profile, 1,
                           evidence=evidence)[0]
        ts.set_slot(2, GATE, NOW, confirm="tune:2")
        self.assertFalse(ts.write_reply(0x13, b"\x6e\xf0")[0])
        self.assertEqual(ts._bank_write, {})
        ok, _w, acts = ts.write_reply(0x12, b"\x6e\xf0")
        self.assertTrue(ok)
        self.assertEqual([a.ecu for a in acts], [0x13])
        self.assertTrue(ts.write_reply(0x13, b"\x6e\xf0")[0])
        self.assertEqual(ts._bank_write[0x13], "positive")
        self.assertFalse(ts.write_reply(0x13, b"\x7f\x2e\x22")[0])
        self.assertEqual(ts._bank_write[0x13], "positive")

    def test_xdrive_readback_write_phase_dropped(self):
        xd = writeops.XDrive()
        xd.capability(b"\x62\xdb\xe1\x01")
        xd.identity_from_f150(bytes.fromhex("62f1500f2850"))  # verified-write DSC (D17-02)
        xd.set_mode(0, GATE, NOW, confirm="xdrive:0")
        ok, why = xd.readback(b"\x62\xdb\xe1\x00")
        self.assertFalse(ok)
        self.assertIn("write reply awaiting", why)
        self.assertTrue(xd.unresolved)
        xd.write_reply(b"\x6e\xdb\xe1")
        self.assertTrue(xd.readback(b"\x62\xdb\xe1\x00")[0])


class TestL2L3L4L5(unittest.TestCase):
    def test_service_evidence_saved_before_begin(self):
        sr = writeops.ServiceReset()
        ok, why, acts = sr.evidence_saved(b"x", GATE, NOW)
        self.assertFalse(ok)
        self.assertEqual(acts, [])
        self.assertIn("begin", why)

    def test_strobe_virtual_bulk_handback_no_crash(self):
        sg = StrobeGate()
        for out in (0xFE, 0x0D, 0x0E):
            sg.handback_result(out, False, NOW)
            self.assertNotIn(out, sg.pending_handback)
        self.assertEqual(sg.retry_handback(NOW), [])
        sg.pending_handback.append(0xFE)   # forged pending
        self.assertEqual(sg.retry_handback(NOW), [])
        self.assertEqual(sg.pending_handback, [])

    def test_strobe_step_pwm0_timed_dark(self):
        st, acts = w.strobe_step(0x80, 0, 100, 1, 0, 0, confirm=1,
                                 session_mask=0x80)
        self.assertEqual(st, w.OK)
        self.assertEqual([(a.data.hex(), a.handback) for a in acts],
                         [("2ed54200050001", True)])
        st, acts = w.strobe_step(0xBF, 0, 50, 1, 0, 0, confirm=1,
                                 session_mask=0xBF)
        self.assertTrue(all(a.handback for a in acts))

    def test_manifest_phase_and_bundle_prose_current(self):
        m = writeops.feature_manifest()
        self.assertEqual(m["phase"], 15)  # Phase 15 integration
        src = (FW / "mdeck" / "writeops.py").read_text()
        self.assertIn("9.3.13-rc1", src)  # Phase 15 integration
        self.assertNotIn("9.3.9-rc1", src)


if __name__ == "__main__":
    unittest.main()
