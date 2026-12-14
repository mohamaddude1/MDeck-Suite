"""Phase 10 logic/write-ops fix regressions (audit D-H1..H5, D-M1..M7,
D-L1..L3).  Canonical source: workers.py + native mdeck_workers.c;
writeops/f90logic are adapters.  PC/mock only, nothing to a car."""
import json
import sys
import unittest
from pathlib import Path

FW = Path(__file__).resolve().parents[1]
ROOT = FW.parent
sys.path.insert(0, str(FW))
from mdeck import f90logic, registry, rehearsal, workers as w, writeops  # noqa: E402
from mdeck.f90logic import ClearFlow, StrobeGate, VehicleGate  # noqa: E402

NOW = 1000.0
GATE = VehicleGate(t=NOW, park=True, speed_kmh=0, ignition_on=True,
                   engine_on=False)
MOVING = VehicleGate(t=NOW, park=False, speed_kmh=30,
                     ignition_on=True, engine_on=True)


def clear_start(flow, ecu=0x12, n=2, **kw):
    args = dict(snapshot_count=n, confirm_named_count=n,
                ignition_on=1, engine_on=0)
    args.update(kw)
    return flow.start(ecu, n, 1, 0, 0, 1, **args)


class TestCanonicalParity(unittest.TestCase):
    """D-H1: writeops bytes == workers bytes, feature by feature."""

    def test_flap_bytes_parity_all_variants(self):
        for variant in (1, 2, 3, 4):
            for mode, num in (("open", 1), ("closed", 2)):
                flap = writeops.ExhaustFlap(variant=variant)
                ok, _, acts = flap.set_mode(mode, GATE, NOW, confirm=f"flap:{mode}")
                st, want = w.flap_actions(num, variant, 1, 1, 0, 0, 1)
                self.assertTrue(ok)
                # Adapter emits 0x12 only; 0x13 conditional in want.
                self.assertEqual([(a.ecu, a.payload) for a in acts],
                                 [(want[0].ecu, want[0].data)])
                self.assertTrue(want[1].condition)
            flap = writeops.ExhaustFlap(variant=variant)
            hb = flap.handback(NOW, always=True)
            st, want = w.flap_actions(0, variant, 2, -1, 9, 9, 0)
            self.assertEqual([(a.ecu, a.payload) for a in hb],
                             [(want[0].ecu, want[0].data)])

    def test_cbs_and_xdrive_bytes_parity(self):
        for item in w.CBS_OFFERED:
            for version in (5, 6):
                # Standalone CBS reset refused (sequence required).
                st, acts = w.cbs_reset_plan(item, version, 1, 0, 0, 1, 1)
                self.assertEqual(acts, [])
                self.assertIsNone(
                    writeops.cbs_reset_request(item, version))
        xd = writeops.XDrive()
        self.assertEqual([a.payload for a in xd.restore(NOW)],
                         [a.data for a in w.XDrive().restore_plan()[1]])

    def test_registry_three_way_parity(self):
        # D-L3: registry.py == workers.REGISTRY == docs JSON, in order
        doc = json.loads((ROOT / "docs" / "f90-ecu-registry.json")
                         .read_text())
        groups = {0: "powertrain", 1: "chassis", 2: "body",
                  3: "infotainment", 4: "driver_assist", 5: "comfort"}
        self.assertEqual([e.address for e in registry.ECUS],
                         [a for a, _, _ in w.REGISTRY])
        self.assertEqual([int(e["address"], 16) for e in doc["ecus"]],
                         [a for a, _, _ in w.REGISTRY])
        self.assertEqual([e["quick_scan"] for e in doc["ecus"]],
                         [bool(q) for _, q, _ in w.REGISTRY])
        self.assertEqual([e["group"] for e in doc["ecus"]],
                         [groups[g] for _, _, g in w.REGISTRY])
        self.assertEqual(len(w.REGISTRY), 36)


class TestFlapProbe(unittest.TestCase):
    """D-H2: upstream force/NRC resolution, never release labelling."""

    def test_release_positive_does_not_label_variant1(self):
        self.assertEqual(w.flap_variant(0, 0), w.FLAP_NEXT_FORCE_V1)
        self.assertEqual(w.flap_variant(0, 1), w.FLAP_NEXT_RELEASE_611E)

    def test_s63_path_v1_nrc13_v2(self):
        nxt = w.flap_variant(w.FLAP_STAGE_RELEASE_60FD, 0)
        st, stage, acts = w.flap_probe_actions(nxt, 1, 0, 1, 0, 0, 1)
        self.assertEqual(acts[0].data.hex(), "2f60fd0303e8")
        nxt = w.flap_variant(stage, 1)
        self.assertEqual(nxt, w.FLAP_NEXT_FORCE_V2)
        st, stage, acts = w.flap_probe_actions(nxt, 1, 0, 1, 0, 0, 1)
        self.assertEqual(acts[0].data.hex(), "2f60fd031999ff")
        self.assertEqual(w.flap_variant(stage, 0), 2)

    def test_regulated_and_vacuum_branches(self):
        self.assertEqual(w.flap_variant(1, 0), w.FLAP_NEXT_FORCE_V3)
        self.assertEqual(w.flap_variant(2, 2), w.FLAP_NEXT_FORCE_V3)
        self.assertEqual(w.flap_variant(3, 2), w.FLAP_NEXT_FORCE_V3)
        self.assertEqual(w.flap_variant(4, 0), 3)
        self.assertEqual(w.flap_variant(1, 3), w.FLAP_NEXT_RELEASE_60C1)
        self.assertEqual(w.flap_variant(5, 0), w.FLAP_NEXT_FORCE_V4)
        self.assertEqual(w.flap_variant(6, 0), 4)
        self.assertEqual(w.flap_variant(5, 3), 0)

    def test_no_bm3_bytes_anywhere(self):
        for variant in (1, 2, 3, 4):
            for num in (1, 2):
                _, acts = w.flap_actions(num, variant, 0, 1, 0, 0, 1)
                for a in acts:
                    self.assertNotIn(b"\x03\x14\xfe", a.data)

    def test_handback_auto_never_blocked_by_owner(self):
        flap = writeops.ExhaustFlap(variant=2)
        flap.set_mode("open", GATE, NOW, confirm="flap:open")
        ok, _, acts = flap.set_mode("auto", MOVING, NOW,
                                    other_owner="tune")
        self.assertTrue(ok)
        self.assertEqual([a.payload for a in acts],
                         [b"\x2f\x60\xfd\x00"])  # 0x12 first

    def test_unacked_force_handback_and_state(self):
        flap = writeops.ExhaustFlap(variant=2)
        flap.set_mode("open", GATE, NOW, confirm="flap:open")
        self.assertEqual(flap.mode, "auto")       # pre-ack (D-M5)
        self.assertTrue(flap.held)
        hb = flap.handback(NOW)                   # not a no-op (D-M4)
        self.assertEqual(len(hb), 1)  # chain head; replies drive rest
        self.assertFalse(flap.held)


class TestFaultClear(unittest.TestCase):
    """D-H3/D-M6: DME-only, full sequence, witnesses, recovery."""

    def test_non_dme_refused_workers(self):
        for ecu in (0x01, 0x29, 0x18, 0x5D, 0x40, 0x60):
            st, _, acts, _ = clear_start(w.ClearFlow(), ecu=ecu)
            self.assertEqual((st, acts), (w.INVALID, []), hex(ecu))

    def test_interlocks_workers(self):
        self.assertEqual(clear_start(w.ClearFlow(),
                                     snapshot_count=1)[0], w.INVALID)
        self.assertEqual(clear_start(w.ClearFlow(),
                                     confirm_named_count=1)[0], w.INVALID)
        self.assertEqual(clear_start(w.ClearFlow(),
                                     ignition_on=0)[0], w.GATE)
        self.assertEqual(clear_start(w.ClearFlow(),
                                     engine_on=1)[0], w.GATE)
        flow = w.ClearFlow()
        self.assertEqual(flow.start(0x12, 2, 1, 0, 0, "yes",
                                    snapshot_count=2,
                                    confirm_named_count=2,
                                    ignition_on=1, engine_on=0)[0],
                         w.CONFIRM)               # strict confirm D-L2

    def test_full_sequence_nrc21_session_info_restore(self):
        flow = w.ClearFlow()
        _, _, acts, _ = clear_start(flow)
        sent = [acts[0].data.hex()]
        for code in (1, 2, 0, 0, 0, 0):   # busy, session-class, ...
            _, _, acts, delay = flow.reply(code)
            sent += [a.data.hex() for a in acts]
        self.assertEqual(sent, ["14ffffff", "14ffffff", "1003",
                                "14ffffff", "31010f06", "19020c",
                                "1001"])
        self.assertEqual(flow.state, 7)

    def test_no_answer_never_retransmitted(self):
        flow = w.ClearFlow()
        clear_start(flow)
        _, _, acts, _ = flow.reply(4)
        self.assertEqual([a.data.hex() for a in acts], ["19020c"])

    def test_reread_unresolved_recovery_workers(self):
        flow = w.ClearFlow()
        clear_start(flow)
        flow.reply(0); flow.reply(0)          # info, then reread sent
        for _ in range(5):
            st, state, acts, _ = flow.reply(4)
        self.assertEqual((st, state), (w.UNRESOLVED, 8))
        self.assertEqual(clear_start(flow)[0], w.INVALID)  # no re-erase
        st, state, acts, _ = flow.retry_reread()
        self.assertEqual([a.data.hex() for a in acts], ["19020c"])
        st, state, acts, _ = flow.reply(0)
        self.assertEqual(state, 7)

    def test_f90_adapter_sequence_and_deadlock_recovery(self):
        c = ClearFlow()
        c.record_snapshot_reply(0x12, bytes.fromhex("59020c1381042f"), 0)
        c.request_clear(0x12, VehicleGate(0, True, 0, True, False), 0)
        ok, act = c.confirm(0x12, ["138104"],
                            VehicleGate(0, True, 0, True, False), 0)
        self.assertTrue(ok)
        c.clear_reply(0x12, None, 1)               # ambiguous
        self.assertEqual([a.payload.hex() for a in c.pending_actions],
                         ["19020c"])
        c.record_reread(0x12, None, 2)
        self.assertEqual(c.state, "reread-unknown")
        # Plain snapshot neither re-arms (phase-6) nor abandons
        # the outstanding sequence (Phase 13 D-M3): it refuses.
        with self.assertRaises(ValueError):
            c.record_snapshot_reply(
                0x12, bytes.fromhex("59020c1381042f"), 3)
        self.assertEqual(c.state, "reread-unknown")
        # ...explicit resolve with fresh read does (D-M6)
        ok, _ = c.resolve_unresolved_reply(0x12, bytes.fromhex("59020c1381042f"), 4)
        self.assertTrue(ok)
        # Phase 15 D-H2: the pre-clear snapshot is consumed;
        # re-arming needs a fresh reply-parsed snapshot.
        self.assertFalse(c.request_clear(
            0x12, VehicleGate(4, True, 0, True, False), 4)[0])
        c.record_snapshot_reply(
            0x12, bytes.fromhex("59020c1381042f"), 4)
        c.request_clear(0x12, VehicleGate(4, True, 0, True, False), 4)
        ok, act = c.confirm(0x12, ["138104"],
                            VehicleGate(4, True, 0, True, False), 4)
        self.assertTrue(ok)


class TestAccentPlaceholder(unittest.TestCase):
    """D-H4: restart gated both ways; placeholders unsendable."""

    def test_workers_accent_restart_gated(self):
        st, acts = w.accent_plan(0xFF8800, 1, 1, -1, 0, 0, 1)
        self.assertEqual((st, acts), (w.GATE, []))
        st, acts = w.accent_plan(0xFF8800, 1, 1, 1, 0, 0, 0)
        self.assertEqual((st, acts), (w.CONFIRM, []))
        st, acts = w.accent_plan(0, 0, 0, -1, 0, 0, 0)
        self.assertEqual([a.kind for a in acts], [w.FILE_OP])
        st, acts = w.accent_plan(0, 0, 0, 1, 0, 0, 1)
        self.assertEqual([a.kind for a in acts], [w.FILE_OP, w.RESTART])
        self.assertFalse(any(a.sendable for a in acts))

    def test_writeops_placeholders_never_sent(self):
        at = writeops.AccentTools()
        ok, _, acts = at.apply_accent("copper", True, GATE, NOW,
                                      confirm="accent:copper")
        self.assertTrue(ok)
        self.assertTrue(all(a.placeholder and not a.sendable
                            and a.ecu == 0 for a in acts))
        t = writeops.SimWriteTransport()
        _, _, err = writeops.run_sequence(t, acts)
        self.assertIsNotNone(err)
        self.assertEqual(t.sent, [])
        la = writeops.LaunchArm()
        ok, _, acts = la.arm(GATE, NOW, confirm="launch:arm", speed_kmh=0)
        self.assertTrue(all(not a.sendable for a in acts))

    def test_accent_state_pre_ack(self):
        at = writeops.AccentTools()
        at.apply_accent("copper", True, GATE, NOW, confirm="accent:copper")
        self.assertIsNone(at.applied)
        at.ack(True)
        self.assertEqual(at.applied, "copper")
        at.restore_factory()
        self.assertEqual(at.applied, "copper")    # until ack
        at.ack(True)
        self.assertIsNone(at.applied)


class TestStrobeLampAllowed(unittest.TestCase):
    """D-H5/D-M2/D-M4."""

    def test_lamp_allowed_table(self):
        self.assertFalse(w.lamp_allowed(True, 0x03, 1))
        self.assertTrue(w.lamp_allowed(True, 0x03, 0))
        self.assertTrue(w.lamp_allowed(True, 0x05, 1))
        for code in (0x01, 0x02, 0xFE):
            self.assertFalse(w.lamp_allowed(False, code, 1))
            self.assertTrue(w.lamp_allowed(False, code, 0))

    def test_workers_step_dipped_bit_refused_stop_ends_it(self):
        self.assertEqual(w.strobe_step(0x40, 100, 50, 1, 0, 0, confirm=1, session_mask=0x40)[0],
                         w.INVALID)
        st, acts = w.strobe_stop_all()
        self.assertIn("2ed54200030001", [a.data.hex() for a in acts])
        for out in ("10", "11", "20", "21"):
            self.assertIn(f"2f450100{out}00", [a.data.hex() for a in acts])

    def test_f90_generic_channel_closed(self):
        s = StrobeGate()
        s.start(GATE, NOW, confirm="strobe:start")
        s.open_session(f90logic.BDC, GATE, NOW)
        for bad in (0x01, 0x02, 0x12, 0x13, 0x30, 0xFE, 0x0D):
            self.assertFalse(s.hold_output(bad, 100, GATE, NOW)[0],
                             hex(bad))
        self.assertTrue(s.hold_output(0x10, 100, GATE, NOW)[0])
        self.assertFalse(s.timed_function(0x03, 6000, GATE, NOW)[0])
        self.assertTrue(s.timed_function(0x03, 1, GATE, NOW)[0])

    def test_sessions_gated_and_confirm(self):
        self.assertEqual(w.strobe_sessions(0x0F, -1, 0, 0, 1)[0], w.GATE)
        self.assertEqual(w.strobe_sessions(0x0F, 1, 0, 0, 0)[0], w.CONFIRM)
        self.assertEqual(w.strobe_sessions(0x0F, 1, 0, 0, 1)[0], w.OK)
        s = StrobeGate()
        self.assertFalse(s.start(GATE, NOW)[0])           # no confirm

    def test_indicator_off_always(self):
        s = StrobeGate()      # never started, no session, moving gate
        ok, _, acts = s.rear_indicator("left", False, MOVING, NOW)
        self.assertTrue(ok)
        self.assertEqual(acts[0].payload.hex(), "2f4501002000")
        ok, _, acts = s.front_indicator("right", False, MOVING, NOW)
        self.assertTrue(ok)
        # No FLM01 indicator channel (car-proven 2026-12-14):
        # mirror release only.
        self.assertEqual([a.ecu for a in acts], [0x40])


class TestMediums(unittest.TestCase):
    def test_da2e_0000_needs_witness_and_calibration(self):
        self.assertEqual(w.da2e_park(0, 0, 1, 0, 0, -1, 0), -1)
        self.assertEqual(w.da2e_park(0, 0, 1, 0, 0, 4, 0), 1)
        cal = w.da2e_calibration({"P": (0, 6, 4), "R": (0, 7, 2),
                                  "N": (0, 0, 3), "D": (0, 5, 1)})
        self.assertEqual(cal, (1, 0, 6, 0))
        self.assertIsNone(w.da2e_calibration(
            {"P": (0, 6, 4), "R": (0, 6, 2), "N": (0, 6, 3),
             "D": (0, 6, 1)}))                            # P/N/D same
        st, acts = w.witness_read_plan()
        self.assertEqual([(a.ecu, a.data.hex()) for a in acts],
                         [(0x18, "22da2e"), (0x12, "225542")])

    def test_cbs_verify_hole_and_confirm_bool(self):
        sr = writeops.ServiceReset()
        before = writeops.cbs_bound_state(0x01, 0x12, 6, 0x50, 3,
                                          300, NOW)
        self.assertFalse(sr.request(0x01, 6, before, GATE, NOW,
                                    confirm_item=True)[0])   # True != 1
        # Caller-asserted before-state refused (sequence required).
        self.assertFalse(sr.request(0x01, 6, before, GATE, NOW,
                                    confirm_item=0x01,
                                    cluster_version=6)[0])
        self.assertFalse(sr.verify({"avail": "x"})[0])
        self.assertFalse(sr.unresolved)
        self.assertFalse(sr.request(0x01, 6, before, GATE, NOW,
                                    confirm_item=0x01)[0])  # no resend
        self.assertEqual(sr.refusal_read_action(), [])
        self.assertFalse(sr.verify(writeops.cbs_bound_state(
            0x01, 0x12, 6, 0x64, 4, 1500, NOW), NOW)[0])

    def test_history_backup_preview(self):
        rec = bytes([1, 1, 0x07, 0xE8, 0, 0, 0, 0, 0, 1]
                    + list(b"BMW\x00\x00\x00\x00") + [1, 1] + [1, 1, 0, 0, 0, 0, 0, 0])
        self.assertEqual(len(rec), 27)
        self.assertEqual(w.history_plan(0, rec, 1, 0, 0, 1)[0],
                         w.GATE)
        self.assertEqual(w.history_plan(0, rec, 1, 0, 0, 1,
                                        backup_saved=1,
                                        preview=b"\xbb")[0], w.INVALID)
        st, acts = w.history_plan(0, rec, 1, 0, 0, 1,
                                  backup_saved=1, preview=rec)
        # Standalone add refused; HistoryChange sequence required.
        self.assertEqual((st, acts), (w.UNRESOLVED, []))

    def test_xdrive_bounded_and_restore_always(self):
        xd = w.XDrive()
        xd.start(0, 1, 1, 0, 0, 1, dsc_index=0x0F2850)
        xd.reply(0, -1)
        for _ in range(7):
            st, state, acts, _ = xd.reply(-1, -1)
            self.assertEqual(state, 3)
        st, state, acts, _ = xd.reply(-1, -1)
        self.assertEqual((st, state, acts), (w.UNRESOLVED, 4, []))
        wo = writeops.XDrive()
        wo.capability(b"\x62\xdb\xe1\x01")
        wo.identity_from_f150(bytes.fromhex("62f1500f2850"))
        self.assertEqual(len(wo.restore(NOW)), 1)  # write; reply->read
        wo.write_reply(b"\x6e\xdb\xe1", 1)
        self.assertEqual(len(wo.pending_actions), 1)
        self.assertTrue(wo.readback(b"\x62\xdb\xe1\x01", 1)[0])
        self.assertIsNone(wo.capability(b"\x62\xdb\xe1\x07"))  # garbage
        wo.capability(b"\x62\xdb\xe1\x01")
        wo.set_mode(0, GATE, NOW, confirm="xdrive:0")
        for _ in range(5):   # 6 sends total incl. first
            self.assertTrue(wo.write_reply(b"\x7f\x2e\x21", 0)[1])
        self.assertFalse(wo.write_reply(b"\x7f\x2e\x21", 0)[1])

    def test_tune_placeholder_unsendable_and_twin(self):
        st, acts = w.tune_plan(1, 1, 1, 2, 0, 1, 0, 0, 1)
        self.assertTrue(all(a.kind == w.PLACEHOLDER and a.ecu == 0
                            and not a.sendable for a in acts))
        with self.assertRaises(ValueError):
            w.SimECU().run_plan(acts)
        ts = writeops.TuneSlot()
        self.assertFalse(ts.identify("mhd", {1: (0x12, b"\x2e")}, 1)[0])
        twin = {1: {0x12: b"\x2e\x01", 0x13: b"\x2e\x01"},
                2: {0x12: b"\x2e\x02", 0x13: b"\x2e\x02"}}
        self.assertTrue(ts.identify("mhd", twin, 1)[0])
        ts.set_slot(2, GATE, NOW, confirm="tune:2")
        self.assertEqual(ts.current, 1)             # pre-ack D-M5
        ts.readback({0x12: 2, 0x13: 2})
        self.assertFalse(ts.restore_previous(MOVING, NOW,
                                             confirm="tune:1")[0])
        self.assertTrue(ts.restore_previous(GATE, NOW,
                                            confirm="tune:1")[0])

    def test_586f_signed(self):
        # Unsigned upstream form: sentinel/high raw UNKNOWN.
        self.assertEqual(w.decode_586f_milli_bar(0xFF9C), w.UNKNOWN)
        rec = rehearsal.parse_did_reply(0x12, 0x586F,
                                        b"\x62\x58\x6f\xff\x9c")
        self.assertEqual(rec["candidate_decodes"],
                         {"oil_pressure_bar_s16_x_0.001": -0.1})

    def test_strict_confirm_everywhere(self):
        self.assertEqual(w.restart_plan(1, 0, 0, "yes")[0], w.CONFIRM)
        self.assertEqual(w.flap_actions(1, 2, 0, 1, 0, 0, 2)[0],
                         w.CONFIRM)
        self.assertEqual(ClearFlow().gate_max_age_s, 2.0)


if __name__ == "__main__":
    unittest.main()
