"""Phase 12 Fix Team 3 regressions (audit D H1-H3, M1-M11, L1-L5).

PC/mock only, nothing to a car.  NBT-AAD via NBTApps is foreign,
detection-only: MDeck never installs/updates/removes/renumbers
it; HSFZ-only diagnostics, no second Android Auto path, no
HUD/cluster sender.
"""
import sys
import unittest
from pathlib import Path

FW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FW))
from mdeck import collector, f90logic, scan, workers as w, writeops  # noqa: E402
from mdeck.f90logic import VehicleGate  # noqa: E402

NOW = 1000.0
GATE = VehicleGate(t=NOW, park=True, speed_kmh=0, ignition_on=True,
                   engine_on=False)
REC = bytes([14, 12, 0x07, 0xEA, 0, 0, 0, 0, 0, 1]
            + list(b"BMW\x00\x00\x00\x00") + [1, 1]
            + [1, 1, 0, 0, 0, 0, 0, 0])


def cbs_drive(sr, item=0x01):
    ok, _, acts = sr.begin(item, GATE, NOW, confirm_item=item)
    assert ok
    entry = bytes([item, 0, 50, 0x10, 3, 40, 0, 0, 0, 0, 0, 0])
    replies = {(0x60, "22f150"): bytes.fromhex("62f1500f2270"),
               (0x60, "221001"): b"\x62\x10\x01" + entry,
               (0x12, "22f150"): bytes.fromhex("62f1500f2422"),
               (0x12, "221001"): b"\x62\x10\x01",
               (0x29, "22f150"): bytes.fromhex("62f1500f2100"),
               (0x29, "221001"): b"\x62\x10\x01"}
    for _ in range(6):
        a = acts[0]
        ok, _, acts = sr.reply(a.ecu, replies[(a.ecu,
                                               a.payload.hex())], NOW)
    return acts


class TestH1History(unittest.TestCase):
    def test_validator_probes(self):
        feb31 = bytes([31, 2]) + REC[2:]
        self.assertFalse(w.history_record_valid(feb31, new_entry=True))
        dealer = REC[:10] + b"A\x00B\x00\x00\x00\x00" + REC[17:]
        self.assertFalse(w.history_record_valid(dealer, new_entry=True))
        dup = REC[:18] + bytes([2]) + REC[19:] + REC[19:]
        self.assertFalse(w.history_record_valid(dup, new_entry=True))
        unknown = REC[:19] + bytes([200]) + REC[20:]
        self.assertTrue(w.history_record_valid(unknown))
        self.assertFalse(w.history_record_valid(unknown,
                                                new_entry=True))

    def test_no_standalone_erase_add(self):
        self.assertEqual(w.history_plan(1, b"", 1, 0, 0, 1,
                                        backup_saved=1)[0],
                         w.UNRESOLVED)
        self.assertEqual(w.history_plan(0, REC, 1, 0, 0, 1,
                                        backup_saved=1,
                                        preview=REC)[0], w.UNRESOLVED)

    def test_sequence_write_and_delete_ownership(self):
        h = w.HistoryChange()
        self.assertEqual(h.begin_write(b"", b"", REC, "copy-1",
                                       1, 0, 0, "history:write")[0],
                         w.OK)
        self.assertEqual(h.evidence_copy(REC)[0], w.UNRESOLVED)
        h.evidence_copy(b"")
        h.evidence_marker({"copy": "copy-1", "expect": REC,
                           "add": REC})
        st, _, acts = h.evidence_lease(True, True)
        self.assertEqual(acts[0].ecu, 0x63)
        st, _, _ = h.step_reply(b"\x71\x01\xa0\x81\x00", REC)
        self.assertEqual((st, h.outcome), (w.OK, "ok"))
        # Delete non-mine refused; mine allowed.
        h2 = w.HistoryChange()
        self.assertEqual(h2.begin_delete(REC, b"", 0, REC, "c2",
                                         1, 0, 0,
                                         "history:delete")[0], w.OWNER)
        h3 = w.HistoryChange()
        self.assertEqual(h3.begin_delete(REC, REC, 0, REC, "c3",
                                         1, 0, 0,
                                         "history:delete")[0], w.OK)

    def test_sequence_failure_restores_old(self):
        old = REC
        new = bytes([15]) + REC[1:]
        h = w.HistoryChange()
        h.begin_write(old, b"", new, "copy-2", 1, 0, 0,
                      "history:write")
        h.evidence_copy(old)
        h.evidence_marker({"copy": "copy-2", "expect": new + old,
                           "add": new})
        st, _, acts = h.evidence_lease(True, True)
        self.assertEqual(acts[0].data, b"\x31\x01\xa0\x80")  # erase
        # Erase reply ok but file wrong (still old): unchanged.
        st, _, acts = h.step_reply(b"\x71\x01\xa0\x80\x00", old)
        self.assertEqual(h.outcome, "unchanged")


class TestH2Tune(unittest.TestCase):
    PROFILE = {1: {0x12: b"a", 0x13: b"a"},
               2: {0x12: b"b", 0x13: b"b"},
               3: {0x12: b"c", 0x13: b"c"}}

    def test_arbitrary_bytes_placeholder(self):
        ts = writeops.TuneSlot()
        ts.identify("bm3", self.PROFILE, 1)
        ok, _, acts = ts.set_slot(2, GATE, NOW, confirm="tune:2")
        self.assertTrue(ok)
        self.assertFalse(acts[0].sendable)

    def test_restore_after_third_slot_and_reidentify(self):
        ts = writeops.TuneSlot()
        ts.identify("mhd", self.PROFILE, 1)
        ts.set_slot(2, GATE, NOW, confirm="tune:2")
        self.assertFalse(ts.identify("mhd", self.PROFILE, 1)[0])
        self.assertFalse(ts.readback({0x12: 3, 0x13: 3})[0])
        # Phase 15 D-M3: placeholder read-back never adopts the
        # reported slot as current; bank state is recorded and
        # the stale claim withdrawn.
        self.assertIsNone(ts.current)
        self.assertEqual(ts.bank_current, {0x12: 3, 0x13: 3})
        ok, _, _ = ts.restore_previous(GATE, NOW, confirm="tune:1")
        self.assertTrue(ok)

    def test_bm3_evidence_twin_sendable_mhd_unverified(self):
        marker = bytearray(255)
        marker[:4] = b"BM3_"; marker[68:72] = b"~|~_"
        marker[72:84] = b"#S63TU2ABCDE"
        ev = {"profile_digest": writeops.TuneSlot.profile_digest(
                  self.PROFILE),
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
        ts.identify("bm3", self.PROFILE, 1, evidence=ev)
        ok, _, acts = ts.set_slot(2, GATE, NOW, confirm="tune:2")
        self.assertTrue(all(a.sendable for a in acts))
        ts2 = writeops.TuneSlot()
        ts2.identify("mhd", self.PROFILE, 1, evidence=ev)
        self.assertFalse(ts2.evidence_ok)


class TestH3Cbs(unittest.TestCase):
    def test_version5_unrepresentable_and_legacy_refused(self):
        self.assertEqual(w.cbs_reset_plan(1, 5, 1, 0, 0, 1, 1)[0],
                         w.INVALID)
        self.assertEqual(w.cbs_reset_plan(1, 6, 1, 0, 0, 1, 1)[0],
                         w.UNRESOLVED)
        sr = writeops.ServiceReset()
        self.assertFalse(sr.request(1, 6, {}, GATE, NOW,
                                    confirm_item=1)[0])

    def test_sequence_poll_fallback_and_took(self):
        sr = writeops.ServiceReset()
        acts = cbs_drive(sr)
        self.assertEqual(sr.seq.poll_ecu, 0x60)   # cluster fallback
        ok, _, acts = sr.evidence_saved(sr.save_blob, GATE, NOW)
        self.assertTrue(ok)
        self.assertEqual(acts[0].ecu, 0x12)       # owner reset
        sr.reply(0x12, b"\x6e\x10\x01", NOW)
        after = bytes([1, 0, 50, 0x10, 4, 100, 0, 0, 0, 0, 0, 0])
        sr.reply(0x60, b"\x62\x10\x01" + after, NOW)
        ok, _, _ = sr.reply(0x60, b"\x62\x10\x01" + after, NOW)
        self.assertTrue(ok)
        self.assertEqual(sr.outcome, "took")

    def test_ragged_tail_and_unknown_took(self):
        entry = bytes([1, 0, 50, 0x10, 3, 40, 0, 0, 0, 0, 0, 0])
        items = w.cbs_parse_list(b"\x62\x10\x01" + entry + b"\x99\x99")
        self.assertIn(1, items)
        before = (0xFF, 0, 0, 0, 0, 0, 0, 0)
        after = (0xFF, 0, 0, 0, 0, 100, 0, 0)
        self.assertEqual(w.cbs_reset_took(before, after), 0)


class TestMediums(unittest.TestCase):
    def test_twin_gauge_delta(self):
        m = f90logic.BankBalanceMonitor(
            f90logic.BalanceConfig(alert_enabled=True, debounce_on=1))
        r = f90logic.BankSample(0x12, 0, 200, 100, 90)
        l = f90logic.BankSample(0x13, 0, 210, 110, 90)
        self.assertEqual(m.evaluate(r, l, 0).delta_abs_kpa, 0)
        l2 = f90logic.BankSample(0x13, 1, 200, 80, 90)
        r2 = f90logic.BankSample(0x12, 1, 200, 100, 90)
        self.assertEqual(m.evaluate(r2, l2, 1).status, "warning")

    def test_scaling_sentinels(self):
        self.assertEqual(w.decode_4205_milli_kpa(0xFFFF), w.UNKNOWN)
        self.assertEqual(w.decode_4205_milli_kpa(0), w.UNKNOWN)
        self.assertEqual(w.decode_586f_milli_bar(0xFFFF), w.UNKNOWN)
        self.assertEqual(w.decode_586f_milli_bar(0x8000), w.UNKNOWN)
        self.assertEqual(w.decode_586f_milli_bar(20001), w.UNKNOWN)

    def test_flap_second_bank_conditional(self):
        flap = writeops.ExhaustFlap(variant=2)
        ok, _, acts = flap.set_mode("open", GATE, NOW,
                                    confirm="flap:open")
        self.assertEqual([a.ecu for a in acts], [0x12])
        ok, _, acts = flap.probe_reply(None, GATE, NOW)
        self.assertFalse(ok)
        self.assertNotIn(0x13, [a.ecu for a in acts
                                if a.payload.startswith(b"\x2f\x60\xfd\x03")])

    def test_xdrive_stateful_restore_and_gated_verify(self):
        xd = w.XDrive()
        xd.start(0, 1, 1, 0, 0, 1, dsc_index=0x0F2850)
        st, acts = xd.restore_plan()
        self.assertEqual((xd.target, xd.state), (1, 2))
        self.assertEqual(len(acts), 1)
        xd2 = w.XDrive()
        self.assertEqual(xd2.start(1, 1, -1, 0, 0, 0)[0], w.CONFIRM)
        self.assertEqual(xd2.state, 0)   # not wedged

    def test_clear_reply_parsing_duplicates(self):
        self.assertIsNone(f90logic.parse_dtc_reply(
            0x12, bytes.fromhex("59020c1381042f1381042f")))
        f = f90logic.ClearFlow()
        f.record_snapshot_reply(0x12,
                                bytes.fromhex("59020c1381042f"), NOW)
        f.request_clear(0x12, GATE, NOW)
        f.confirm(0x12, ["138104"], GATE, NOW)
        f.clear_reply(0x12, b"\x54", NOW)
        f.clear_reply(0x12, b"\x71\x01\x0f\x06", NOW)
        ok, _ = f.record_reread(0x12, [], NOW)   # caller list
        self.assertEqual(f.state, "not-verified")

    def test_strobe_caps_brake_stop(self):
        with self.assertRaises(ValueError):
            w.strobe_timed_action(0x12, 161)
        with self.assertRaises(ValueError):
            w.strobe_timed_action(0x0C, 50)
        self.assertEqual([a.data[4] for a in
                          w.strobe_brake_actions(50)], [0x0C, 0x0D])
        self.assertTrue(w.strobe_timed_action(0x19, 50).unverified)
        self.assertEqual(len(w.strobe_stop_all()[1]), 23)

    def test_launch_upstream(self):
        self.assertEqual(w.LAUNCH_MODES[6][2], 48280)
        self.assertEqual(w.LAUNCH_MODES[7][2], 48280)
        t = w.Launch(mode=2)
        self.assertEqual(t.update(0, 0), 1)
        self.assertEqual(t.update(1000, 100000), 4)  # one-step abort
        t2 = w.Launch(mode=2)
        t2.update(0, 0); t2.update(1000, 10000)
        self.assertEqual(t2.set_mode(6), w.UNRESOLVED)  # mid-run

    def test_runner_binding_and_handback(self):
        t = writeops.SimWriteTransport()
        a = f90logic.Action("x", 0x12, b"\x2f\x60\xfd\x03")
        hb = f90logic.Action("hb", 0x12, b"\x2f\x60\xfd\x00",
                             handback=True)
        replies, hb_r, err = writeops.run_sequence(t, [a], [hb])
        self.assertEqual(replies, [None])
        self.assertIsNotNone(hb_r[0])   # hand-back always
        self.assertIn("step 0", err)

    def test_manifest_273_absent(self):
        m = writeops.feature_manifest()
        self.assertEqual((m["format"], m["phase"]), (2, 15))  # Phase 15 integration
        f273 = [f for f in m["features"] if f["connector"] == 273][0]
        self.assertIn("ABSENT", f273["tier"])
        self.assertEqual({f["connector"] for f in m["features"]},
                         set(range(260, 271)) | {272, 273, 274})


class TestLowsAndNbt(unittest.TestCase):
    def test_scan_labels(self):
        class T:
            def __init__(self, script):
                self.script = list(script)
            def exchange(self, ecu, uds, timeout):
                r = self.script.pop(0)
                if r is None:
                    raise scan.TransportTimeout("silent")
                return r
        from mdeck import registry
        ecu = registry.BY_ADDR[0x12]
        eng = scan.ScanEngine(T([b"\x7e\x00", None, None]))
        r = eng.scan_one(ecu)
        self.assertEqual(r.status, "unresolved")
        self.assertIn("presence proven", r.detail)
        eng = scan.ScanEngine(T([b"\x7f\x3e\x25"]))
        self.assertEqual(eng.scan_one(ecu).status, "no-answer")
        eng = scan.ScanEngine(T([b"\x7f\x3e\x78"]))
        self.assertEqual(eng.scan_one(ecu).status, "unresolved")

    def test_launch_arm_accent_savediag(self):
        la = writeops.LaunchArm()
        self.assertFalse(la.arm(GATE, NOW, confirm="launch:arm",
                                speed_kmh=False)[0])
        with self.assertRaises(ValueError):
            writeops.LaunchArm({"bogus": 1})
        at = writeops.AccentTools()
        self.assertEqual(at.restore_factory(), [])
        self.assertTrue(at.apply_accent("copper", True, GATE, NOW,
                                        confirm="accent:copper")[0])
        self.assertEqual(w.savediag_plan(200_000_000, 100, [])[0],
                         w.INVALID)

    def test_nbt_aad_detection_only(self):
        # Logic wording + collector behaviour: foreign, HSFZ-only,
        # busy when active, hand-back still runs, never managed.
        t = writeops.SimWriteTransport()
        c = collector.SharedCollector(t, nbt_aad_present=True,
                                      nbt_aad_active=True)
        a = f90logic.Action("x", 0x12, b"\x2f\x60\xfd\x03")
        hb = f90logic.Action("hb", 0x12, b"\x2f\x60\xfd\x00",
                             handback=True)
        replies, hb_r, err = c.run_write([a], [hb])
        self.assertEqual(replies, [None])
        self.assertIsNotNone(hb_r[0])
        self.assertIn("detection-only", err)
        plan = f90logic.ScanPlan("quick")
        ok, why = plan.start(True, transport="MOST",
                             nbt_aad_active=True)
        self.assertFalse(ok)
        self.assertIn("never managed", why)
        manifest = writeops.feature_manifest()
        aad = [e for e in manifest["excluded"]
               if e["app"] == "NBT-AAD"][0]
        self.assertIn("never installs/updates/removes/renumbers",
                      aad["reason"])


if __name__ == "__main__":
    unittest.main()
