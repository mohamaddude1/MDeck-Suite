"""Phase 13 fix regressions: audit D (logic H1/M1-M7/L1-L4) and
audit A (installer A13-A1 FIFO move, A13-A3 ceremony/sidecar).
PC only, simulated transports, no car, no bundle rebuild."""
import importlib.util
import io
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mdeck import bench, collector, f90logic, workers as w, writeops  # noqa: E402
from mdeck.f90logic import ClearFlow, StrobeGate, VehicleGate  # noqa: E402

FW = Path(__file__).resolve().parents[1]
NOW = 1000.0
GATE = VehicleGate(t=NOW, park=True, speed_kmh=0,
                   ignition_on=True, engine_on=False)


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def bm3_tune():
    profile = {1: {0x12: b"\x2e\xf0\x01\x01",
                   0x13: b"\x2e\xf0\x01\x01"},
               2: {0x12: b"\x2e\xf0\x01\x02",
                   0x13: b"\x2e\xf0\x01\x02"}}
    marker = bytearray(255)
    marker[:4] = b"BM3_"
    marker[68:72] = b"~|~_"
    marker[72:84] = b"#S63TU2ABCDE"
    evidence = {
        "profile_digest": writeops.TuneSlot.profile_digest(profile),
        "captured": {
            "ecu": 0x12,
            "marker_request": b"\x23\x14\x80\x7f\xfe\x50\xff",
            "marker_reply": b"\x63" + bytes(marker),
            "rom_row": "S63TU2",
            "current_readbacks": {
                ecu: {"request": b"\x23\x14\x00\x00\x00\x01\x01",
                      "reply": b"\x63\x00"}
                for ecu in (0x12, 0x13)}}}
    ts = writeops.TuneSlot()
    ok, _ = ts.identify("bm3", profile, 1, evidence=evidence)
    assert ok and ts.evidence_ok and ts.twin_proven
    return ts


CBS_ITEM = bytes([1, 0, 50, 0x10, 3, 40, 0, 0, 0, 0, 0, 0])
CBS_REPLIES = {(0x60, "22f150"): bytes.fromhex("62f1500f2270"),
               (0x60, "221001"): b"\x62\x10\x01" + CBS_ITEM,
               (0x12, "22f150"): bytes.fromhex("62f1500f2422"),
               (0x12, "221001"): b"\x62\x10\x01",
               (0x29, "22f150"): bytes.fromhex("62f1500f2100"),
               (0x29, "221001"): b"\x62\x10\x01"}


def cbs_drive(sr, replies=None):
    replies = replies or CBS_REPLIES
    ok, _, acts = sr.begin(0x01, GATE, NOW, confirm_item=0x01)
    assert ok, acts
    for _ in range(6):
        if not acts:
            break
        a = acts[0]
        ok, _, acts = sr.reply(
            a.ecu, replies[(a.ecu, a.payload.hex())], NOW)
    return acts


class TestH1HandbackFlags(unittest.TestCase):
    def test_adapter_stop_ungated_23_sends(self):
        acts = StrobeGate().stop(NOW)
        self.assertEqual(len(acts), 23)
        self.assertTrue(all(a.handback for a in acts), acts)
        t = writeops.SimWriteTransport()
        replies, _hb, err = writeops.run_sequence(t, acts)
        self.assertIsNone(err)
        self.assertEqual(len(t.sent), 23)
        self.assertTrue(all(r is not None for r in replies))

    def test_indicator_off_and_retry_fallback_flagged(self):
        sg = StrobeGate()
        ok, _, acts = sg.front_indicator("left", False, GATE, NOW)
        self.assertTrue(ok and acts[0].handback)
        ok, _, acts = sg.rear_indicator("right", False, GATE, NOW)
        self.assertTrue(ok and acts[0].handback)
        ok, _, acts = sg.hold_output(0x10, 0, GATE, NOW)
        self.assertTrue(ok and acts[0].handback)
        sg.handback_retries = 0
        sg.pending_handback = [0x10]
        acts = sg.retry_handback(NOW)
        self.assertTrue(acts and all(a.handback for a in acts))

    def test_clear_restore_and_reread_flagged(self):
        c = ClearFlow()
        c.record_snapshot_reply(0x12, bytes.fromhex("59020c1381042f"),
                                NOW)
        c.request_clear(0x12, GATE, NOW)
        ok, _act = c.confirm(0x12, ["138104"], GATE, NOW)
        self.assertTrue(ok)
        c.clear_reply(0x12, b"\x7f\x14\x22", NOW)      # session
        c.clear_reply(0x12, b"\x50\x03", NOW)          # erase again
        c.clear_reply(0x12, b"\x54", NOW)              # info erase
        c.clear_reply(0x12, b"\x71\x01\x0f\x06", NOW)  # re-read
        self.assertEqual([a.payload for a in c.pending_actions],
                         [b"\x19\x02\x0c"])
        self.assertTrue(all(a.handback
                            for a in c.pending_actions))
        ok, _ = c.record_reread_reply(0x12, b"\x59\x02\x0c", NOW)
        self.assertTrue(ok)
        self.assertEqual(c.state, "verified")
        self.assertEqual([a.payload for a in c.pending_actions],
                         [b"\x10\x01"])
        self.assertTrue(all(a.handback
                            for a in c.pending_actions))
        # Canonical mirror carries the same flags.
        flow = w.ClearFlow()
        flow.start(0x12, 1, 1, 0, 0, 1, snapshot_count=1,
                   confirm_named_count=1, ignition_on=1, engine_on=0)
        for code in (2, 0, 0, 0):
            _st, _state, acts, _d = flow.reply(code)
        self.assertTrue(acts[0].handback)              # 19 02 0C
        _st, _state, acts, _d = flow.reply(0)
        self.assertEqual([a.data for a in acts], [b"\x10\x01"])
        self.assertTrue(acts[0].handback)


class TestM1FlapHandback(unittest.TestCase):
    def test_unknown_no_answer_chain_retains_pending(self):
        flap = writeops.ExhaustFlap()
        flap.handback(NOW, "exit", always=True)
        for _ in range(3):
            ok, _why, acts = flap.handback_reply(0x12, None)
        self.assertFalse(ok)
        self.assertEqual(flap.pending_handback, [0x12, 0x13])
        self.assertTrue(flap.unresolved)
        # Force blocked, hand-back retry available.
        self.assertFalse(flap.set_mode(
            "open", GATE, NOW, confirm="flap:open")[0])
        acts = flap.handback(NOW, "retry")
        self.assertEqual([a.ecu for a in acts], [0x12])

    def test_asymmetric_failure_not_overwritten(self):
        flap = writeops.ExhaustFlap()
        flap.handback(NOW, "exit", always=True)
        flap.handback_reply(0x12, b"\x6f\x60\xfd")
        ok, _why, acts = flap.handback_reply(0x13, b"\x7f\x2f\x31")
        self.assertTrue(acts)                          # 611E next
        flap.handback_reply(0x12, b"\x6f\x61\x1e")
        ok, _why, _acts = flap.handback_reply(0x13, b"\x6f\x61\x1e")
        self.assertFalse(ok)
        self.assertEqual(flap.pending_handback, [0x13])

    def test_regulated_fallthrough_confirms(self):
        flap = writeops.ExhaustFlap(variant=3)
        flap.handback(NOW, "exit", always=True)
        flap.handback_reply(0x12, b"\x7f\x2f\x31")      # 611E NRC31
        flap.handback_reply(0x13, b"\x7f\x2f\x31")
        flap.handback_reply(0x12, b"\x6f\x60\xfd")      # fallthrough
        _ok, _why, acts = flap.handback_reply(0x13, b"\x6f\x60\xfd")
        # Phase 14 D-M1: 611E is released again after the 60FD
        # fall-through; chain confirms only after it answers.
        self.assertEqual([a.payload for a in acts],
                         [b"\x2f\x61\x1e\x00"])
        flap.handback_reply(0x12, b"\x6f\x61\x1e")
        ok, _why, _acts = flap.handback_reply(0x13, b"\x6f\x61\x1e")
        self.assertTrue(ok)
        self.assertEqual(flap.pending_handback, [])


class TestM2StrobeStep(unittest.TestCase):
    def test_pwm0_dark_step(self):
        st, acts = w.strobe_step(0xBF, 0, 1, 1, 0, 0, confirm=1,
                                 session_mask=0xBF)
        self.assertEqual(st, w.OK)
        self.assertFalse(any(a.data[:4] == b"\x2f\x45\x01\x03"
                             for a in acts), acts)
        self.assertEqual(
            [a.data.hex() for a in acts if a.ecu == 0x40][:4],
            ["2f4501001000", "2f4501001100",
             "2f4501002000", "2f4501002100"])
        self.assertEqual(
            [a.data.hex() for a in acts if a.ecu in (0x43, 0x44)],
            ["31023000", "31023000"])
        self.assertTrue(all(a.handback for a in acts))

    def test_pwm_intermediate_held(self):
        st, acts = w.strobe_step(0x0F, 50, 10, 1, 0, 0, confirm=1,
                                 session_mask=0x0F)
        self.assertEqual(st, w.OK)
        self.assertTrue(all(a.data[5] == 50 and a.unverified
                            and not a.handback for a in acts))


class TestM3ClearSnapshotGuard(unittest.TestCase):
    def _clear_sent(self):
        c = ClearFlow()
        c.record_snapshot_reply(0x12, bytes.fromhex("59020c1381042f"),
                                NOW)
        c.request_clear(0x12, GATE, NOW)
        ok, _ = c.confirm(0x12, ["138104"], GATE, NOW)
        assert ok
        return c

    def test_snapshot_other_bank_sequence_incomplete(self):
        c = self._clear_sent()
        ok, _ = c.record_reread_reply(
            0x12, bytes.fromhex("59020c1381042f"), NOW)
        self.assertFalse(ok)
        self.assertEqual(c.state, "sequence-incomplete")
        with self.assertRaises(ValueError):
            c.record_snapshot_reply(
                0x13, bytes.fromhex("59020c1381042f"), NOW)
        self.assertEqual(c.state, "sequence-incomplete")
        self.assertEqual(c._addr, 0x12)

    def test_snapshot_reread_unknown_refused(self):
        c = self._clear_sent()
        c.clear_reply(0x12, None, NOW)
        c.record_reread(0x12, None, NOW)
        self.assertEqual(c.state, "reread-unknown")
        with self.assertRaises(ValueError):
            c.record_snapshot(0x13, [("138104", 0x2F)], NOW)
        self.assertEqual(c.state, "reread-unknown")


class TestM4XDrivePhase(unittest.TestCase):
    def test_duplicate_write_reply_never_resends(self):
        xd = writeops.XDrive()
        xd.capability(b"\x62\xdb\xe1\x01")
        xd.identity_from_f150(bytes.fromhex("62f1500f2850"))  # verified-write DSC (D17-02)
        ok, _, _acts = xd.set_mode(0, GATE, NOW, confirm="xdrive:0")
        self.assertTrue(ok)
        self.assertEqual(xd.write_reply(b"\x6e\xdb\xe1"),
                         ("accepted; read-back required", False))
        status, retry = xd.write_reply(b"\x7f\x2e\x21")
        self.assertFalse(retry)
        self.assertIn("never blind resend", status)
        self.assertEqual([a.payload for a in xd.pending_actions],
                         [b"\x22\xdb\xe1"])   # read-back, no write
        self.assertTrue(xd.readback(b"\x62\xdb\xe1\x00")[0])


class TestM5TuneConditional(unittest.TestCase):
    def test_primary_refusal_sends_no_second(self):
        ts = bm3_tune()
        ok, _, acts = ts.set_slot(2, GATE, NOW, confirm="tune:2")
        self.assertTrue(ok)
        self.assertEqual([a.ecu for a in acts], [0x12])
        ok, why, acts = ts.write_reply(0x12, b"\x7f\x2e\x31")
        self.assertFalse(ok)
        self.assertEqual(acts, [])
        self.assertTrue(ts.unresolved)
        # Bare int read-back confirms neither bank.
        self.assertFalse(ts.readback(2)[0])
        self.assertTrue(ts.unresolved)
        # Split banks: unresolved, current claimed for neither,
        # restore offered and conditional.
        ok, why = ts.readback({0x12: 1, 0x13: 2})
        self.assertFalse(ok)
        self.assertIn("split", why)
        self.assertIsNone(ts.current)
        self.assertEqual(ts.bank_current, {0x12: 1, 0x13: 2})
        self.assertTrue(ts.unresolved)
        ok, _, acts = ts.restore_previous(GATE, NOW, confirm="tune:1")
        self.assertTrue(ok)
        self.assertEqual([a.ecu for a in acts], [0x12])
        self.assertTrue(acts[0].handback)
        ok, _, acts = ts.write_reply(0x12, b"\x6e\xf0\x01")
        self.assertTrue(ok)
        self.assertEqual([a.ecu for a in acts], [0x13])
        # Phase 15 D-M3: read-back judged only after the
        # second-bank write reply too.
        self.assertFalse(ts.readback({0x12: 1, 0x13: 1})[0])
        ts.write_reply(0x13, b"\x6e\xf0\x01")
        self.assertTrue(ts.readback({0x12: 1, 0x13: 1})[0])
        self.assertEqual(ts.current, 1)
        self.assertFalse(ts.unresolved)

    def test_primary_no_answer_and_positive_flow(self):
        ts = bm3_tune()
        ts.set_slot(2, GATE, NOW, confirm="tune:2")
        ok, _why, acts = ts.write_reply(0x12, None)
        self.assertFalse(ok)
        self.assertEqual(acts, [])
        self.assertTrue(ts.readback({0x12: 1, 0x13: 1})[0]
                        is False)  # mismatch, both known
        self.assertEqual(ts.current, 1)


class TestM6Cbs(unittest.TestCase):
    def test_dsc_absent_refuses_not_await_save(self):
        replies = dict(CBS_REPLIES)
        replies[(0x29, "22f150")] = b"\x7f\x22\x31"
        sr = writeops.ServiceReset()
        cbs_drive(sr, replies)
        self.assertEqual(sr.seq.state, "refused")
        self.assertIn("0x29", sr.seq.refusal_reason)
        self.assertIsNone(sr.save_blob)

    def _to_relist(self):
        sr = writeops.ServiceReset()
        cbs_drive(sr)
        ok, _, _acts = sr.evidence_saved(sr.save_blob, GATE, NOW)
        assert ok
        sr.reply(0x12, b"\x6e\x10\x01", NOW)
        after = bytes([1, 0, 50, 0x10, 4, 100, 0, 0, 0, 0, 0, 0])
        sr.reply(0x60, b"\x62\x10\x01" + after, NOW)
        self.assertEqual(sr.seq.state, "cluster-relist")
        return sr, after

    def test_relist_retry_recovers(self):
        sr, after = self._to_relist()
        sr.reply(0x60, b"\x7f\x22\x31", NOW)
        self.assertEqual(sr.seq.state, "unresolved")
        self.assertEqual(sr.outcome, "took")
        ok, _, acts = sr.retry_relist()
        self.assertTrue(ok)
        self.assertEqual([a.payload for a in acts], [b"\x22\x10\x01"])
        ok, _, _ = sr.reply(0x60, b"\x62\x10\x01" + after, NOW)
        self.assertTrue(ok)
        self.assertEqual(sr.seq.state, "done")
        self.assertEqual(sr.outcome, "took")

    def test_finish_unresolved_unwedges_begin(self):
        sr, _after = self._to_relist()
        sr.reply(0x60, b"garbage", NOW)
        self.assertEqual(sr.seq.state, "unresolved")
        _ok, why, _acts = sr.finish_unresolved()
        self.assertIn("relist_failed=True", why)
        self.assertEqual(sr.seq.state, "done")
        self.assertEqual(sr.outcome, "took")
        ok, _, _acts = sr.begin(0x01, GATE, NOW, confirm_item=0x01)
        self.assertTrue(ok)


class TestM7Tiers(unittest.TestCase):
    def test_placeholder_and_absent_tiers(self):
        feats = {f["connector"]: f for f in writeops.FEATURES}
        for conn in (263, 266, 270):
            self.assertIn("placeholder plan only",
                          feats[conn]["tier"], conn)
        self.assertIn("placeholder plan only", feats[272]["tier"])
        self.assertTrue(feats[273]["tier"].startswith("ABSENT"))
        self.assertTrue(feats[274]["tier"].startswith("ABSENT"))
        self.assertEqual(set(feats),
                         set(range(260, 271)) | {272, 273, 274})


class TestL1NbtAadRule(unittest.TestCase):
    def test_scanplan_and_collector_agree_busy(self):
        plan = f90logic.ScanPlan("full")
        ok, why = plan.start(True, transport="HSFZ",
                             nbt_aad_active=True)
        self.assertFalse(ok)
        self.assertIn("busy", why)

    def test_raising_probe_fails_closed_full_scan(self):
        def boom():
            raise RuntimeError("probe died")
        c = collector.SharedCollector(
            writeops.SimWriteTransport(), nbt_aad_active=boom)
        with self.assertRaises(collector.DiagnosticsBusy):
            c.full_scan()

    def test_bench_scenario_labels(self):
        res = bench.run_scenario("nbt-aad-active")
        self.assertTrue(res.ok, res.checks)
        labels = [lab for lab, passed, _ in res.checks if passed]
        self.assertIn("HSFZ scan refused busy with NBT-AAD "
                      "active (no contention)", labels)


class TestL2L3Flm(unittest.TestCase):
    def test_huge_clock_hands_back_not_crashes(self):
        huge = 1e308
        gate = VehicleGate(t=huge, park=True, speed_kmh=0,
                           ignition_on=True, engine_on=False)
        sg = StrobeGate()
        # RCD19-05: the 1e12 clock-domain bound now
        # applies at start too, so an absurd finite
        # clock refuses instead of returning running
        # (previously start succeeded and only the FLM
        # _now_ms path handed back).
        ok, why = sg.start(gate, huge,
                           confirm="strobe:start")
        self.assertFalse(ok)
        self.assertIn("clock invalid", why)
        self.assertEqual(sg.state, "idle")
        # A running strobe stepping to a huge clock
        # hands back (FLM stop in the hand-back set),
        # never crashes or holds outputs.
        self.assertTrue(sg.start(GATE, NOW,
                                 confirm="strobe:start")[0])
        sg.open_session(f90logic.FLM_LEFT, GATE, NOW)
        ok, why, acts = sg.flm_element("left", "high", 100,
                                       gate, huge)
        self.assertFalse(ok)
        self.assertIn("clock", why)
        self.assertIn(b"\x31\x02\x30\x00",
                      [a.payload for a in acts])
        self.assertTrue(any(a.handback for a in acts))
        self.assertEqual(sg.state, "handing-back")
        ok, why, acts = sg.flm_timeout("left", huge)
        self.assertFalse(ok)
        self.assertEqual([a.payload for a in acts],
                         [b"\x31\x02\x30\x00"])

    def test_pacer_backwards_record_and_timeout(self):
        pacer = w.FlmPacer()
        pacer.record(0x43, 10000)
        pacer.record(0x43, 0)
        self.assertEqual(pacer.check(0x43, 250), (False, 250))
        self.assertEqual(pacer.check(0x43, 10250), (True, 0))
        _act, until = pacer.timeout(0x43, 5000)
        self.assertEqual(until, 11000)
        self.assertEqual(pacer.check(0x43, 10500), (False, 500))

    def test_all_zero_flm_invalid_stop_is_off(self):
        with self.assertRaises(ValueError):
            w.flm_composed_action(0x43, [0] * 12)
        with self.assertRaises(ValueError):
            w.flm_element_action(0x43, "drl", 0)
        with self.assertRaises(ValueError):
            w.flm_channel_action(0x43, 1, 0)
        with self.assertRaises(ValueError):
            w.flm_frame_action(0x43, 0)
        # Adapter element-off composed with other levels works;
        # last element off is routine stop.
        sg = StrobeGate()
        sg.start(GATE, NOW, confirm="strobe:start")
        sg.open_session(f90logic.FLM_LEFT, GATE, NOW)
        ok, _, _ = sg.flm_element("left", "drl", 100, GATE, NOW)
        self.assertTrue(ok)
        ok, _, _ = sg.flm_element("left", "high", 100, GATE,
                                  NOW + 1)
        self.assertTrue(ok)
        ok, _, acts = sg.flm_element("left", "high", 0, GATE,
                                     NOW + 2)
        self.assertTrue(ok)
        self.assertNotEqual(acts[0].payload, b"\x31\x02\x30\x00")
        ok, _, acts = sg.flm_element("left", "drl", 0, GATE,
                                     NOW + 3)
        self.assertTrue(ok)
        self.assertEqual(acts[0].payload, b"\x31\x02\x30\x00")
        self.assertTrue(acts[0].handback)


class TestA1InstallerMove(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inst = load_module(
            "mdeck_installer_phase13",
            FW / "installable-routes" / "installer.py")

    def test_cross_device_fifo_refuses_nothing_moved(self):
        inst = self.inst
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "MBoost"
            src.mkdir()
            (src / "file.txt").write_bytes(b"x")
            os.mkfifo(src / "pipe")
            dest = Path(td) / "backup" / "MBoost"
            dest.parent.mkdir()
            real = inst._device_of
            inst._device_of = lambda p: 1 if str(p).startswith(
                str(src)) else 2
            try:
                with self.assertRaises(SystemExit) as cm:
                    inst._move(src, dest,
                               context="journal kept")
            finally:
                inst._device_of = real
            self.assertIn("special file", str(cm.exception))
            self.assertIn("nothing moved", str(cm.exception))
            self.assertTrue((src / "pipe").exists())
            self.assertFalse(dest.exists())

    def test_copy_failure_removes_partial_dest(self):
        inst = self.inst
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "MBoost"
            src.mkdir()
            (src / "file.txt").write_bytes(b"x")
            dest = Path(td) / "backup" / "MBoost"
            dest.parent.mkdir()
            real_move = shutil.move

            def failing_move(s, d):
                Path(d).mkdir()
                (Path(d) / "partial").write_bytes(b"half")
                raise shutil.Error("simulated copy failure")

            shutil.move = failing_move
            try:
                with self.assertRaises(SystemExit) as cm:
                    inst._move(src, dest,
                               context="journal kept")
            finally:
                shutil.move = real_move
            self.assertIn("partial destination removed",
                          str(cm.exception))
            self.assertIn("journal kept", str(cm.exception))
            self.assertTrue((src / "file.txt").exists())
            self.assertFalse(dest.exists())

    def test_same_device_fifo_move_preserved(self):
        inst = self.inst
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "MBoost"
            src.mkdir()
            os.mkfifo(src / "pipe")
            dest = Path(td) / "backup" / "MBoost"
            dest.parent.mkdir()
            inst._move(src, dest)
            self.assertTrue((dest / "pipe").exists())
            self.assertFalse(src.exists())


class TestA3SigningSidecar(unittest.TestCase):
    def test_stale_sidecar_neither_warns_nor_blocks(self):
        sign = load_module("mdeck_sign_phase13",
                           FW / "signing" / "mdeck_sign.py")
        slim = (FW / "installable-routes" / "dist"
                / "mdeck-suite-9.3.17-rc1-slim.zip")
        if not slim.is_file():
            self.skipTest("canonical slim bundle absent")
        with tempfile.TemporaryDirectory() as td:
            copy = Path(td) / slim.name
            shutil.copyfile(slim, copy)
            Path(str(copy) + ".sha256").write_text(
                "0" * 64 + "  " + slim.name + "\n")
            err = io.StringIO()
            with redirect_stderr(err):
                manifest = sign.validate_real_bundle(
                    copy, "mdeck-suite-9.3.17-rc1-slim")
            self.assertEqual(manifest["bundle"],
                             "mdeck-suite-9.3.17-rc1-slim")
            self.assertNotIn("sidecar", err.getvalue())

    def test_ceremony_wording_not_out_of_band_sidecar(self):
        doc = (FW.parent / "docs"
               / "phase13-signing-ceremony.md").read_text()
        self.assertNotIn("out-of-band\n`.zip.sha256` sidecar",
                         doc)
        self.assertIn("sidecar beside the zip is not "
                      "out-of-band", " ".join(doc.split()))
        dry = (FW / "signing" / "ceremony_dryrun.py").read_text()
        self.assertNotIn("out-of-band sha256 sidecar", dry)


class TestL4DeliveryDoc(unittest.TestCase):
    def test_flm_map_current_truth(self):
        doc = (FW.parent / "docs" / "delivery-summary.md") \
            .read_text()
        self.assertNotIn("FLM01 channel→lamp map incomplete",
                         doc)
        self.assertIn("car-proven 2026-12-14", doc)


if __name__ == "__main__":
    unittest.main()
