"""Phase 15 Team 1 regressions: Auditor D H1-H2, M1-M3, M6
labels, L2-L4, L6 native-audit shape
(docs/phase15-audit-D-logic.md).  PC/mock only, nothing to a
car; car-proven 0/11, MDeck-native QNX 0/15 unchanged."""
import math
import sys
import unittest
from pathlib import Path

FW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FW))
from mdeck import (collector, f90logic, native_readiness,  # noqa: E402
                   workers as w, writeops)
from mdeck.f90logic import ClearFlow, StrobeGate, VehicleGate  # noqa: E402

NOW = 1000.0
GATE = VehicleGate(t=NOW, park=True, speed_kmh=0,
                   ignition_on=True, engine_on=False)
DTC = bytes.fromhex("59020c1381042f")
REC = bytes([14, 12, 0x07, 0xEA, 0, 0, 0, 0, 0, 1]
            + list(b"BMW\x00\x00\x00\x00") + [1, 1]
            + [1, 1, 0, 0, 0, 0, 0, 0])


def clear_sent(addr=0x12):
    c = ClearFlow()
    c.record_snapshot_reply(addr, DTC, NOW)
    assert c.request_clear(addr, GATE, NOW)[0]
    assert c.confirm(addr, ["138104"], GATE, NOW)[0]
    return c


def clear_at_reread():
    c = clear_sent()
    c.clear_reply(0x12, b"\x54", NOW)
    c.clear_reply(0x12, b"\x71\x01\x0f\x06", NOW)
    assert c._seq.state == 6
    return c


class TestH1ResolveOtherBank(unittest.TestCase):
    def test_resolve_other_bank_cannot_strand_sequence(self):
        # Audit probe: 0x12 unresolved after abandon, then a
        # 0x13 sequence in flight; resolving 0x12 must refuse
        # and leave the 0x13 sequence feedable.
        c = clear_sent(0x12)
        ok, _ = c.abandon(NOW)
        self.assertTrue(ok)
        self.assertEqual(c._clear_unresolved, {0x12})
        c.record_snapshot_reply(0x13, DTC, NOW)
        self.assertTrue(c.request_clear(0x13, GATE, NOW)[0])
        self.assertTrue(
            c.confirm(0x13, ["138104"], GATE, NOW)[0])
        self.assertEqual(c.state, "awaiting-reread")
        ok, why = c.resolve_unresolved_reply(
            0x12, b"\x59\x02\x0c", NOW)
        self.assertFalse(ok)
        self.assertIn("outstanding", why)
        self.assertEqual((c.state, c._addr),
                         ("awaiting-reread", 0x13))
        self.assertEqual(c._clear_unresolved, {0x12, 0x13})
        # Caller-asserted twin refuses the same way.
        ok, why = c.resolve_unresolved(0x12, [], NOW)
        self.assertFalse(ok)
        self.assertIn("outstanding", why)
        # Outstanding step reply still feeds.
        ok, _ = c.clear_reply(0x13, b"\x54", NOW)
        self.assertTrue(ok)


class TestH2SnapshotConsumed(unittest.TestCase):
    def test_verified_then_reconfirm_refuses(self):
        c = clear_at_reread()
        ok, _ = c.record_reread_reply(0x12, b"\x59\x02\x0c", NOW)
        self.assertTrue(ok)
        self.assertEqual(c.state, "verified")
        ok, why = c.request_clear(0x12, GATE, NOW)
        self.assertFalse(ok)
        self.assertIn("consumed", why)
        # Fresh snapshot with faults re-arms.
        c.record_snapshot_reply(0x12, DTC, NOW)
        self.assertTrue(c.request_clear(0x12, GATE, NOW)[0])
        self.assertTrue(
            c.confirm(0x12, ["138104"], GATE, NOW)[0])

    def test_still_present_then_reconfirm_refuses(self):
        c = clear_at_reread()
        ok, _ = c.record_reread_reply(0x12, DTC, NOW)
        self.assertTrue(ok)
        self.assertEqual(c.state, "still-present")
        ok, why = c.request_clear(0x12, GATE, NOW)
        self.assertFalse(ok)
        self.assertIn("consumed", why)
        c.record_snapshot_reply(0x12, DTC, NOW)
        self.assertTrue(c.request_clear(0x12, GATE, NOW)[0])


class TestM1M2Runner(unittest.TestCase):
    def test_collector_mixed_order_preserved(self):
        t = writeops.SimWriteTransport()
        c = collector.SharedCollector(t)
        hb = f90logic.Action("hb", 0x40, b"\x10\x01",
                             handback=True)
        act = f90logic.Action("act", 0x40, b"\x2e\x01")
        replies, hb_r, err = c.run_write(
            [hb, act], gate_check=lambda: True)
        self.assertIsNone(err)
        self.assertEqual([p for _e, p in t.sent],
                         [b"\x10\x01", b"\x2e\x01"])
        self.assertTrue(all(r is not None for r in replies))
        self.assertEqual(hb_r, [])

    def test_collector_handback_after_actuation_failure(self):
        t = writeops.SimWriteTransport()
        c = collector.SharedCollector(t)
        act = f90logic.Action("act", 0x40, b"\x2e\x01")
        hb = f90logic.Action("hb", 0x40, b"\x10\x01",
                             handback=True)
        replies, _hb_r, err = c.run_write(
            [act, hb], gate_check=lambda: False)
        self.assertEqual([p for _e, p in t.sent], [b"\x10\x01"])
        self.assertIsNone(replies[0])
        self.assertIsNotNone(replies[1])
        self.assertIsNotNone(err)

    def test_handback_actions_unflagged_never_sends(self):
        t = writeops.SimWriteTransport()
        act = f90logic.Action("act", 0x40, b"\x2e\x01")
        hb = f90logic.Action("hb", 0x40, b"\x10\x01",
                             handback=True)
        replies, hb_r, err = writeops.run_sequence(
            t, [], handback_actions=[act, hb])
        self.assertEqual([p for _e, p in t.sent], [b"\x10\x01"])
        self.assertIsNone(hb_r[0])
        self.assertIsNotNone(hb_r[1])
        self.assertIn("handback is not True", err)
        self.assertEqual(replies, [])
        # Collector inherits the refusal on the bound path.
        t2 = writeops.SimWriteTransport()
        c = collector.SharedCollector(t2)
        _r, hb_r2, err2 = c.run_write(
            [], handback_actions=[act],
            gate_check=lambda: True)
        self.assertEqual(t2.sent, [])
        self.assertEqual(hb_r2, [None])
        self.assertIn("handback is not True", err2)


def bm3_tune():
    # Placeholder tier: identified, no captured evidence.
    ts = writeops.TuneSlot()
    profile = {1: {0x12: b"\x2e\xf0\x01\x01",
                   0x13: b"\x2e\xf0\x01\x01"},
               2: {0x12: b"\x2e\xf0\x01\x02",
                   0x13: b"\x2e\xf0\x01\x02"}}
    assert ts.identify("bm3", profile, 1)[0]
    return ts


class TestM3TuneReadbackPhase(unittest.TestCase):
    def test_placeholder_readback_never_confirms(self):
        ts = bm3_tune()
        ok, _why, acts = ts.set_slot(2, GATE, NOW,
                                     confirm="tune:2")
        self.assertTrue(ok)
        self.assertFalse(acts[0].sendable)
        ok, why = ts.readback({0x12: 2, 0x13: 2})
        self.assertFalse(ok)
        self.assertIn("never sent", why)
        self.assertNotEqual(ts.current, 2)
        self.assertEqual(ts.bank_current, {0x12: 2, 0x13: 2})
        self.assertFalse(ts.unresolved)

    def test_sendable_readback_before_replies_dropped(self):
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
                "marker_request":
                    b"\x23\x14\x80\x7f\xfe\x50\xff",
                "marker_reply": b"\x63" + bytes(marker),
                "rom_row": "S63TU2",
                "current_readbacks": {
                    ecu: {"request":
                          b"\x23\x14\x00\x00\x00\x01\x01",
                          "reply": b"\x63\x00"}
                    for ecu in (0x12, 0x13)}}}
        ts = writeops.TuneSlot()
        ok, _ = ts.identify("bm3", profile, 1,
                            evidence=evidence)
        self.assertTrue(ok and ts.evidence_ok
                        and ts.twin_proven)
        ts.set_slot(2, GATE, NOW, confirm="tune:2")
        # Before any write reply: dropped, pending retained.
        ok, why = ts.readback({0x12: 2, 0x13: 2})
        self.assertFalse(ok)
        self.assertIn("primary", why)
        self.assertTrue(ts.unresolved)
        self.assertEqual(ts.current, 1)
        # After primary positive, before second reply: dropped.
        ok, _why, acts = ts.write_reply(0x12, b"\x6e\xf0\x01")
        self.assertTrue(ok)
        self.assertEqual([a.ecu for a in acts], [0x13])
        ok, why = ts.readback({0x12: 2, 0x13: 2})
        self.assertFalse(ok)
        self.assertIn("second-bank", why)
        self.assertTrue(ts.unresolved)
        # After second reply: judged and confirmed.
        ts.write_reply(0x13, b"\x6e\xf0\x01")
        self.assertTrue(ts.readback({0x12: 2, 0x13: 2})[0])
        self.assertEqual(ts.current, 2)


class TestL2AccentFactory(unittest.TestCase):
    def test_factory_name_reserved_probation_kept(self):
        at = writeops.AccentTools()
        ok, why, acts = at.apply_accent(
            "factory", True, GATE, NOW, confirm="accent:factory")
        self.assertFalse(ok)
        self.assertIn("reserved", why)
        self.assertEqual(acts, [])
        ok, _why, _acts = at.apply_accent(
            "copper", True, GATE, NOW, confirm="accent:copper")
        self.assertTrue(ok)
        self.assertTrue(at.guard.armed)
        at.ack(True)
        self.assertEqual(at.applied, "copper")
        self.assertTrue(at.guard.armed)


class TestL3TypeShape(unittest.TestCase):
    def test_da2e_case_normalised(self):
        for src in ("da2e", "Da2E", " DA2E "):
            gate = VehicleGate(t=NOW, park=True, speed_kmh=0,
                               park_source=src,
                               da2e_calibrated=False)
            ok, why = gate.parked_speed0(NOW, 2.0)
            self.assertFalse(ok, src)
            self.assertIn("DA2E", why)
        gate = VehicleGate(t=NOW, park=True, speed_kmh=0,
                           park_source="da2e",
                           da2e_calibrated=True)
        self.assertTrue(gate.parked_speed0(NOW, 2.0)[0])

    def test_scan_accept_reply_wrong_kafas(self):
        plan = f90logic.ScanPlan()
        self.assertTrue(plan.start(True)[0])
        self.assertFalse(plan.accept_reply(0x50, 0x50))
        self.assertTrue(plan.accept_reply(0x5D, 0x5D))

    def test_strobe_on_and_ok_type_strict(self):
        sg = StrobeGate()
        for call in (
                lambda: sg.front_indicator("left", "false",
                                           GATE, NOW),
                lambda: sg.rear_indicator("left", "false",
                                          GATE, NOW),
                lambda: sg.beam("left", "high", "false",
                                GATE, NOW),
                lambda: sg.beam("both", "high", 1, GATE, NOW)):
            ok, _why, acts = call()
            self.assertFalse(ok)
            self.assertEqual(acts, [])
        sg.stop(NOW)
        awaiting = list(sg.awaiting_handback)
        self.assertTrue(awaiting)
        sg.handback_result(awaiting[0], "false", NOW)
        self.assertIn(awaiting[0], sg.pending_handback)
        timed = list(sg.awaiting_timed)
        sg.timed_end_result(timed[0], "false", NOW)
        self.assertIn(timed[0], sg.awaiting_timed)
        flm = list(sg.awaiting_flm)
        sg.flm_stop_result(flm[0], "false", NOW)
        self.assertIn(flm[0], sg.awaiting_flm)

    def test_flap_tick_broken_clock_hands_back(self):
        flap = writeops.ExhaustFlap(variant=1)
        ok, _why, _acts = flap.set_mode(
            "open", GATE, NOW, confirm="flap:open")
        self.assertTrue(ok)
        flap.probe_reply(b"\x6f\x60\xfd", GATE, NOW)
        flap.ack_reply(0x13, b"\x6f\x60\xfd", GATE, NOW)
        # Confirmed/held or pending: a NaN stamp must never
        # re-send; it hands back or reports no re-send.
        ok, why, acts = flap.tick(GATE, NOW, math.nan)
        self.assertFalse(ok)
        self.assertIn("clock", why)
        self.assertTrue(all(a.handback for a in acts))


class TestL4Shape(unittest.TestCase):
    def test_history_copy_name_traversal_refused(self):
        for name in ("..", ".", "a\\..\\b", "a\x01b", "a\x7fb"):
            h = w.HistoryChange()
            st, _state, acts = h.begin_write(
                b"", b"", REC, name, 1, 0, 0, "history:write")
            self.assertEqual(st, w.INVALID, name)
            self.assertEqual(acts, [], name)

    def test_xdrive_capability_exact_length(self):
        xd = writeops.XDrive()
        self.assertIsNone(
            xd.capability(b"\x62\xdb\xe1\x01\xff\xff"))
        self.assertEqual(xd.capability(b"\x62\xdb\xe1\x01"), 1)

    def test_cbs_empty_relist_unresolved(self):
        # Drive a sequence to cluster-relist via the phase-13
        # reply shapes is long; the relist branch is unit-
        # exercised by forcing the state the sequence itself
        # sets, with outcome already known.
        seq = w.CbsSequence()
        seq.state = "cluster-relist"
        seq.outcome = "took"
        seq._expected = (0x60, b"\x22\x10\x01")
        st, state, acts = seq.reply(0x60, b"\x62\x10\x01")
        self.assertEqual((st, state), (w.UNRESOLVED,
                                       "unresolved"))
        self.assertEqual(acts, [])
        # Bounded retry recovery still available.
        st, state, acts = seq.retry_relist()
        self.assertEqual((st, state), (w.OK, "cluster-relist"))


class TestM6L6NativeLabels(unittest.TestCase):
    def test_makefile_qnx_refuses_stub_labelled(self):
        make = (FW / "native" / "Makefile").read_text()
        self.assertIn("qnx-stub:", make)
        self.assertIn("REFUSED: no real QNX payload build",
                      make)
        self.assertIn("QNX STUB link-shape only", make)
        self.assertNotIn("QNX build OK", make)
        self.assertIn("does not report 4.4.2", make)
        self.assertIn("pinned W20204I pair", make)
        self.assertIn("(mdeck_|mw_)", make)
        self.assertIn("want exactly [pluginAppInfo]", make)

    def test_native_audit_comment_stripped_and_labelled(self):
        self.assertEqual(
            native_readiness._declared(
                "// mw_fake(int);\n/* mdeck_fake(int); */\n"
                "int mw_real(int);\n"),
            {"mw_real"})
        audit = native_readiness.audit_native()
        self.assertIn("textual", audit["audit_method"])
        self.assertEqual(audit["checklist_counts"],
                         {"pass": 4, "gap": 0, "blocked": 5})
        gates = {g["gate"]: g["present"]
                 for g in audit["makefile_gates"]}
        self.assertTrue(all(gates.values()))
        self.assertTrue(any("nm-absent refusal" in g
                            for g in gates))
        routes = native_readiness.sdp_routes()
        route_e = [r for r in routes
                   if r["route"].startswith("E.")][0]
        self.assertIn("not worth it", route_e["cost"])


if __name__ == "__main__":
    unittest.main()
