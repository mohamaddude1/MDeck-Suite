"""Phase 12 FIX2 regressions (re-audit D R1-R8 + FLM01 map).

PC/mock only, nothing to a car.  FLM01 channel map car-proven
on the maintainer's F90 2026-12-14 (map tier only, not whole app).
"""
import sys
import unittest
from pathlib import Path

FW = Path(__file__).resolve().parents[1]
ROOT = FW.parent
sys.path.insert(0, str(FW))
from mdeck import collector, f90logic, scan, sim, workers as w, writeops  # noqa: E402
from mdeck.f90logic import StrobeGate, VehicleGate  # noqa: E402

NOW = 1000.0
GATE = VehicleGate(t=NOW, park=True, speed_kmh=0, ignition_on=True,
                   engine_on=False)
REC = bytes([14, 12, 0x07, 0xEA, 0, 0, 0, 0, 0, 1]
            + list(b"BMW\x00\x00\x00\x00") + [1, 1]
            + [1, 1, 0, 0, 0, 0, 0, 0])


def gate_at(t):
    return VehicleGate(t=t, park=True, speed_kmh=0,
                       ignition_on=True, engine_on=False)


def running_strobe():
    s = StrobeGate()
    assert s.start(GATE, NOW, confirm="strobe:start")[0]
    for ecu in (f90logic.BDC, f90logic.FLM_LEFT, f90logic.FLM_RIGHT):
        assert s.open_session(ecu, GATE, NOW)[0]
    return s


class TestR1History64(unittest.TestCase):
    def test_64_plus_one_refused_at_begin_no_crash(self):
        full = REC * 64
        self.assertEqual(len(w.history_split(full)), 64)
        h = w.HistoryChange()
        st, state, acts = h.begin_write(
            full, b"", REC, "copy-64", 1, 0, 0, "history:write")
        self.assertEqual(st, w.INVALID)
        self.assertEqual(acts, [])
        self.assertFalse(h.unresolved)      # not wedged
        # Still usable afterwards.
        self.assertEqual(h.begin_write(
            b"", b"", REC, "copy-1", 1, 0, 0, "history:write")[0],
            w.OK)

    def test_restore_merge_over_64_refused(self):
        # Copy has 64, current has a non-mine extra the copy lacks.
        extra = bytes([15]) + REC[1:]
        h = w.HistoryChange()
        st, _, acts = h.begin_restore(
            extra, b"", REC * 64, "copy-r", 1, 0, 0,
            "history:restore")
        self.assertEqual(st, w.INVALID)
        self.assertEqual(acts, [])

    def test_rewrite_steps_total(self):
        h = w.HistoryChange()
        self.assertIsNone(h._rewrite_steps(REC * 65, b""))
        self.assertIsNone(h._rewrite_steps(b"\x01\x02", b""))

    def test_erase_skip_claim_refused(self):
        new = bytes([15]) + REC[1:]
        h = w.HistoryChange()
        h.begin_write(REC, b"", new, "c", 1, 0, 0, "history:write")
        h.evidence_copy(REC)
        h.evidence_marker({"copy": "c", "expect": new + REC,
                           "add": new})
        h.evidence_lease(True, True)
        # Caller claims file already empty, no reply: not a skip.
        st, _, _ = h.step_reply(None, b"", current_before=b"")
        self.assertNotEqual(h.outcome, "ok")   # erase not skipped
        self.assertTrue(h._restoring)          # failure -> restore


class TestR6HistoryValidator(unittest.TestCase):
    def test_year_9999_and_empty_dealer_new_vs_existing(self):
        y9999 = REC[:2] + bytes([0x27, 0x0F]) + REC[4:]
        self.assertTrue(w.history_record_valid(y9999))
        self.assertFalse(w.history_record_valid(y9999,
                                                new_entry=True))
        empty = REC[:10] + b"\x00" * 7 + REC[17:]
        self.assertTrue(w.history_record_valid(empty))
        self.assertFalse(w.history_record_valid(empty,
                                                new_entry=True))
        spaces = REC[:10] + b"   \x00\x00\x00\x00" + REC[17:]
        self.assertFalse(w.history_record_valid(spaces,
                                                new_entry=True))


def bm3_evidence(profile, rom_row="S63TU2", marker=None,
                 readbacks=None):
    if marker is None:
        marker = bytearray(255)
        marker[:4] = b"BM3_"; marker[68:72] = b"~|~_"
        marker[72:84] = b"#S63TU2ABCDE"
    if readbacks is None:
        readbacks = {ecu: {"request":
                           b"\x23\x14\x00\x00\x00\x01\x01",
                           "reply": b"\x63\x00"}
                     for ecu in (0x12, 0x13)}
    return {"profile_digest": writeops.TuneSlot.profile_digest(
                profile),
            "captured": {
                "ecu": 0x12,
                "marker_request": b"\x23\x14\x80\x7f\xfe\x50\xff",
                "marker_reply": b"\x63" + bytes(marker),
                "rom_row": rom_row,
                "current_readbacks": readbacks}}


class TestR2Tune(unittest.TestCase):
    PROFILE = {1: {0x12: b"a", 0x13: b"a"},
               2: {0x12: b"b", 0x13: b"b"},
               3: {0x12: b"c", 0x13: b"c"}}

    def _sendable(self, vendor, ev, slot=2, current=1):
        ts = writeops.TuneSlot()
        ts.identify(vendor, self.PROFILE, current, evidence=ev)
        ok, _, acts = ts.set_slot(slot, GATE, NOW,
                                  confirm=f"tune:{slot}")
        return ts, ok, acts

    def test_flat_fabricated_evidence_not_sendable(self):
        ev = {"profile_digest": writeops.TuneSlot.profile_digest(
                  self.PROFILE),
              "marker": "BM3_whatever", "rom_row": "S63TU2",
              "current_readbacks": {0x12: 1, 0x13: 1}}
        ts, ok, acts = self._sendable("bm3", ev)
        self.assertFalse(ts.evidence_ok)
        self.assertFalse(any(a.sendable for a in acts))

    def test_bool_readbacks_and_bad_rom_rows(self):
        for rb in ({0x12: True, 0x13: True}, {0x12: 1, 0x13: 1}):
            ts, _, acts = self._sendable(
                "bm3", bm3_evidence(self.PROFILE, readbacks=rb))
            self.assertFalse(ts.twin_proven, rb)  # bool proves nil
            self.assertFalse(any(a.sendable for a in acts))
        for row in ("X", "rowA,rowB", "S63TU2ABCDE", "s63tu2"):
            ts, _, _ = self._sendable(
                "bm3", bm3_evidence(self.PROFILE, rom_row=row))
            self.assertFalse(ts.evidence_ok, row)
        zeros = bytearray(255); zeros[:4] = b"BM3_"
        ts, _, _ = self._sendable(
            "bm3", bm3_evidence(self.PROFILE, marker=zeros))
        self.assertFalse(ts.evidence_ok)

    def test_valid_captured_bm3_sendable(self):
        ts, ok, acts = self._sendable(
            "bm3", bm3_evidence(self.PROFILE))
        self.assertTrue(ts.evidence_ok)
        self.assertTrue(ok and all(a.sendable for a in acts))

    def test_mgflasher_echo_bound(self):
        def ev(echo_val, gen=1, echo_addr=None, map_addr=None,
               slot=1):
            echo_addr = echo_addr or (b"\x51\x80\xf5\xd4" if gen == 1
                                      else b"\x60\x10\x7f\x14")
            map_addr = map_addr or (b"\x51\x80\xf6\x06" if gen == 1
                                    else b"\x60\x10\x7f\x32")
            enc = (lambda v: v.to_bytes(2, "big" if gen == 1
                                        else "little"))
            gen_profile = f"MGF73 GEN{gen}\n".encode()
            return {"profile_digest":
                    writeops.TuneSlot.profile_digest(self.PROFILE),
                    "captured": {
                        "ecu": 0x12,
                        "generation_profile": gen_profile,
                        "echo_request": b"\x23\x14" + echo_addr
                        + b"\x02",
                        "echo_reply": b"\x63" + enc(echo_val),
                        "current_readbacks": {
                            ecu: {"request": b"\x23\x14" + map_addr
                                  + b"\x02",
                                  "reply": b"\x63" + enc(slot)}
                            for ecu in (0x12, 0x13)}}}
        ts, ok, acts = self._sendable("mgflasher", ev(0x6945))
        self.assertTrue(ts.evidence_ok)
        self.assertTrue(all(a.sendable for a in acts))
        for bad in (ev(0x9696), ev(0x6969), ev(0x1234),
                    ev(0x6945, echo_addr=b"\x51\x80\xf6\x06"),
                    ev(0x6945, gen=2,
                       echo_addr=b"\x51\x80\xf5\xd4")):
            ts, _, acts = self._sendable("mgflasher", bad)
            self.assertFalse(ts.evidence_ok)
            self.assertFalse(any(a.sendable for a in acts))

    def test_slot_bounds_and_stale_previous(self):
        for vendor, bad in (("bm3", -1), ("bm3", 999),
                            ("mgflasher", -1), ("mgflasher", 999),
                            ("mhd", 999)):
            ts = writeops.TuneSlot()
            self.assertFalse(
                ts.identify(vendor, self.PROFILE, bad)[0],
                (vendor, bad))
        ts = writeops.TuneSlot()
        ts.identify("bm3", self.PROFILE, 1,
                    evidence=bm3_evidence(self.PROFILE))
        ts.set_slot(2, GATE, NOW, confirm="tune:2")
        ts.write_reply(0x12, b"\x6e\xf0\x01")
        ts.write_reply(0x13, b"\x6e\xf0\x01")
        ts.readback({0x12: 2, 0x13: 2})
        self.assertEqual(ts._previous, 1)
        # Re-identify clears stale previous.
        ts.identify("bm3", self.PROFILE, 2,
                    evidence=bm3_evidence(
                        self.PROFILE,
                        readbacks={ecu: {
                            "request": b"\x23\x14\x00\x00\x00\x01\x01",
                            "reply": b"\x63\x01"}
                            for ecu in (0x12, 0x13)}))
        self.assertIsNone(ts._previous)
        ok, why, acts = ts.restore_previous(
            GATE, NOW, confirm="tune:1")
        self.assertEqual(acts, [])       # nothing stale to restore
        self.assertIn("nothing to restore", why)


class _Transport:
    def __init__(self):
        self.sent = []

    def exchange(self, ecu, payload):
        self.sent.append((ecu, bytes(payload)))
        return b"\x62\x00"


class TestR3RunnerCollector(unittest.TestCase):
    def test_canonical_action_runs_and_conditional_refused(self):
        t = _Transport()
        act = w.Action(0x40, b"\x22\xf1\x87")
        self.assertEqual(act.payload, act.data)
        replies, hb, err = writeops.run_sequence(
            t, [act], [], lease_held=True, foreground=True,
            gate_check=lambda: True)
        self.assertEqual(t.sent, [(0x40, b"\x22\xf1\x87")])
        self.assertIsNone(err)
        cond = w.Action(0x13, b"\x2f\x60\xfd\x00",
                        condition="flap-primary-answered")
        t2 = _Transport()
        replies, hb, err = writeops.run_sequence(
            t2, [cond], [], lease_held=True, foreground=True,
            gate_check=lambda: True)
        self.assertEqual(t2.sent, [])
        self.assertIn("conditional", err)

    def test_raising_and_truthy_gate(self):
        hb = [w.Action(0x40, b"\x10\x01", handback=True)]
        for gate in (lambda: (_ for _ in ()).throw(RuntimeError()),
                     lambda: 1, lambda: "yes"):
            t = _Transport()
            replies, hbr, err = writeops.run_sequence(
                t, [w.Action(0x40, b"\x22\x00")], hb,
                lease_held=True, foreground=True, gate_check=gate)
            self.assertNotIn((0x40, b"\x22\x00"), t.sent)
            self.assertIn((0x40, b"\x10\x01"), t.sent)  # hand-back
            self.assertIsNotNone(err)

    def test_collector_no_gate_no_actuation_handback_runs(self):
        ecus = sim.f90_fixture()
        t = sim.SimTransport(ecus)
        c = collector.SharedCollector(t)
        act = writeops.Action("x", 0x40, b"\x22\xf1\x87")
        hb = writeops.Action("hb", 0x40, b"\x10\x01", handback=True)
        replies, hbr, err = c.run_write([act], [hb])  # no gate_check
        self.assertIn("gate_check", err)
        self.assertEqual(replies, [None])
        self.assertEqual(len(hbr), 1)
        # Raising gate: structured, hand-back still runs.
        def boom():
            raise RuntimeError("witness died")
        replies, hbr, err = c.run_write([act], [hb],
                                        gate_check=boom)
        self.assertIsNotNone(err)
        self.assertEqual(len(hbr), 1)

    def test_handback_during_nbt_aad_contention_decided(self):
        ecus = sim.f90_fixture()
        c = collector.SharedCollector(
            sim.SimTransport(ecus), nbt_aad_active=lambda: True)
        act = writeops.Action("x", 0x40, b"\x22\xf1\x87")
        hb = writeops.Action("hb", 0x40, b"\x10\x01", handback=True)
        replies, hbr, err = c.run_write(
            [act], [hb], gate_check=lambda: True)
        self.assertIn("NBT-AAD", err)       # contention named
        self.assertEqual(replies, [None])   # no actuation
        self.assertEqual(len(hbr), 1)       # hand-back still runs


class TestR4R7R8Lows(unittest.TestCase):
    def test_launch_domain(self):
        # INT64_MAX rolling sample / overspeed: event 0, no crash.
        for args in ((2 ** 63 - 1, 0), (0, 10 ** 9), (0, -10 ** 9),
                     (10 ** 12 + 1, 0), (-1, 0)):
            launch = w.Launch()
            self.assertEqual(launch.update(*args), 0, args)
            self.assertEqual(launch.state, 0)   # untouched

    def test_cbs_bare_confirm_f150_trailing_owner_family(self):
        seq = w.CbsSequence()
        st, _, _ = seq.begin(0x01, 1, 0, 0, 1)
        self.assertEqual(st, w.CONFIRM)
        st, _, _ = seq.begin(0x01, 1, 0, 0, True)
        self.assertEqual(st, w.CONFIRM)
        self.assertIsNone(w.cbs_family_from_f150(
            0x60, bytes.fromhex("62f1500f2270") + b"\x00"))
        # Cluster state without owner F150 mints nothing.
        entry = bytes([0x01, 0, 50, 0x10, 3, 40] + [0] * 6)
        reply = b"\x62\x10\x01" + entry
        self.assertIsNone(writeops.cbs_state_from_reply(
            0x01, 0x60, bytes.fromhex("62f1500f2270"), reply, NOW))
        owner = w.cbs_owner(0x01)
        owner_f150 = bytes.fromhex("62f1500f2422")
        state = writeops.cbs_state_from_reply(
            0x01, 0x60, bytes.fromhex("62f1500f2270"), reply, NOW,
            owner_f150_reply=owner_f150)
        self.assertIsNotNone(state)
        self.assertEqual(state["owner"], owner)

    def test_release_condition_source_bound(self):
        act = w.Action(0x13, b"\x2f\x60\xfd\x00",
                       condition="flap-primary-answered")
        self.assertFalse(w.release_condition(
            act, "flap-primary-answered"))
        self.assertFalse(w.release_condition(act, {
            "condition": "flap-primary-answered"}))
        self.assertTrue(w.release_condition(act, {
            "condition": "flap-primary-answered",
            "source": 0x12, "proof": b"\x6f\x60\xfd"}))

    def test_strobe_caps_and_named_confirm(self):
        s = StrobeGate()
        self.assertFalse(s.start(GATE, NOW, confirm=True)[0])
        self.assertTrue(s.start(GATE, NOW,
                                confirm="strobe:start")[0])
        for ecu in (f90logic.BDC,):
            s.open_session(ecu, GATE, NOW)
        self.assertFalse(s.timed_function(0x05, 65535, GATE, NOW)[0])
        self.assertTrue(s.timed_function(0x05, 12000, GATE, NOW)[0])
        with self.assertRaises(ValueError):
            w.strobe_timed_action(0x05, 65535)
        self.assertEqual(w.strobe_timed_action(0x05, 12000).data[-2:],
                         (12000).to_bytes(2, "big"))

    def test_launch_arm_and_ack_truthiness(self):
        with self.assertRaises(ValueError):
            writeops.LaunchArm({})
        la = writeops.LaunchArm()
        la.arm(GATE, NOW, confirm="launch:arm", speed_kmh=0)
        self.assertFalse(la.ack(1))
        self.assertFalse(la.ack("yes"))
        self.assertTrue(la.unresolved)
        self.assertTrue(la.ack(True))
        at = writeops.AccentTools()
        at.apply_accent("blue", True, GATE, NOW, confirm="accent:blue")
        self.assertIsNone(at.ack(1))
        self.assertTrue(at.unresolved)
        self.assertEqual(at.ack(True), "blue")

    def test_scan_duplicate_dtc_differing_status(self):
        ecus = sim.f90_fixture()
        ecus[0x40].dtcs = [("804415", 0x2F), ("804415", 0x2F)]
        r = scan.ScanEngine(sim.SimTransport(ecus)).scan(
            mode="single", address=0x40).results[0]
        # Exact duplicates refuse too (Phase 17 D17-07 alignment
        # with parse_dtc_reply); differing status below as well.
        self.assertEqual(r.status, "refused")
        self.assertEqual(r.dtcs, [])
        ecus = sim.f90_fixture()
        ecus[0x40].dtcs = [("804415", 0x2F), ("804415", 0x28)]
        r = scan.ScanEngine(sim.SimTransport(ecus)).scan(
            mode="single", address=0x40).results[0]
        self.assertEqual(r.status, "refused")
        self.assertEqual(r.dtcs, [])
        self.assertIn("duplicate", r.detail)


class TestFlapLows(unittest.TestCase):
    def test_int_reply_releases_no_second_bank(self):
        f = writeops.ExhaustFlap()
        ok, _, acts = f.set_mode("open", GATE, NOW,
                                 confirm="flap:open")
        self.assertTrue(ok)
        ok, why, acts2 = f.probe_reply(0, GATE, NOW)  # int, not bytes
        self.assertFalse(ok)
        self.assertFalse(any(a.ecu == 0x13 and not a.handback
                             for a in acts2))

    def test_handback_second_bank_failure_retained(self):
        f = writeops.ExhaustFlap()
        acts = f.handback(NOW, "test", always=True)
        self.assertEqual(acts[0].ecu, 0x12)
        ident = acts[0].payload[1:3]
        # Drive every identifier: primary positive, second bank
        # no-answer each time; chain end must retain [0x13].
        for _ in range(6):
            ident = acts[0].payload[1:3]
            ok, _, acts = f.handback_reply(
                0x12, b"\x6f" + ident + b"\x00")
            self.assertTrue(ok)
            self.assertEqual(acts[0].ecu, 0x13)
            ok, why, acts = f.handback_reply(0x13, None)
            if not acts:
                break
        self.assertFalse(ok)
        self.assertEqual(f.pending_handback, [0x13])


class TestFlmMapPacing(unittest.TestCase):
    def test_map_exact_and_symmetric(self):
        self.assertEqual(w.FLM01_CHANNELS, {
            "drl": (1, 10), "low": (2, 3, 9), "high": (5, 7),
            "cornering": (6,), "side_marker": (4,),
            "none": (8, 11, 12)})
        for ecu in (0x43, 0x44):
            a = w.flm_element_action(ecu, "drl", 100)
            self.assertEqual(a.data[5::2], bytes(
                [100, 0, 0, 0, 0, 0, 0, 0, 0, 100, 0, 0]))
        for el in ("low", "indicator", "none"):
            with self.assertRaises(ValueError):
                w.flm_element_action(0x43, el, 100)
        for ch in (2, 3, 9, 8, 11, 12):
            with self.assertRaises(ValueError):
                w.flm_channel_action(0x43, ch, 100)

    def test_element_compose_and_front_indicator_mirror_only(self):
        s = running_strobe()
        ok, _, acts = s.flm_element("left", "drl", 100, GATE, NOW)
        self.assertTrue(ok)
        ok, _, acts = s.flm_element("left", "high", 100,
                                    gate_at(NOW + 0.3), NOW + 0.3)
        self.assertTrue(ok)
        # Composed: DRL CH1+10 and high CH5+7 together.
        self.assertEqual(acts[0].payload[5::2], bytes(
            [100, 0, 0, 0, 100, 0, 100, 0, 0, 100, 0, 0]))
        ok, why, acts = s.flm_element("left", "indicator", 100,
                                      gate_at(NOW + 0.6), NOW + 0.6)
        self.assertFalse(ok)
        self.assertIn("no front-indicator channel", why)
        ok, _, acts = s.front_indicator("left", True,
                                        gate_at(NOW + 0.6), NOW + 0.6)
        self.assertTrue(ok)
        self.assertEqual([a.ecu for a in acts], [0x40])  # mirror only

    def test_pacing_debounce_cooldown_handback_exempt(self):
        s = running_strobe()
        ok, _, acts = s.flm_element("left", "drl", 100, GATE, NOW)
        self.assertTrue(ok and len(acts) == 1)
        # Identical frame fast: coalesced, not re-sent.
        ok, why, acts = s.flm_element("left", "drl", 100,
                                      gate_at(NOW + 0.05), NOW + 0.05)
        self.assertTrue(ok)
        self.assertEqual(acts, [])
        self.assertIn("debounced", why)
        # Different frame fast: paced refusal, nothing sent.
        ok, why, acts = s.flm_element("left", "high", 100,
                                      gate_at(NOW + 0.1), NOW + 0.1)
        self.assertFalse(ok)
        self.assertIn("pacing", why)
        self.assertEqual(acts, [])
        # Other side unaffected.
        ok, _, acts = s.flm_element("right", "high", 100,
                                    gate_at(NOW + 0.1), NOW + 0.1)
        self.assertTrue(ok)
        # After interval: allowed.
        ok, _, acts = s.flm_element("left", "high", 100,
                                    gate_at(NOW + 0.3), NOW + 0.3)
        self.assertTrue(ok)
        # Timeout: stop hand-back + cooldown; hand-back exempt.
        ok, why, acts = s.flm_timeout("left", NOW + 0.4)
        self.assertFalse(ok)
        self.assertEqual(acts[0].payload, b"\x31\x02\x30\x00")
        self.assertTrue(acts[0].handback)
        ok, why, acts = s.flm_element("left", "drl", 100,
                                      gate_at(NOW + 0.8), NOW + 0.8)
        self.assertFalse(ok)
        self.assertIn("pacing", why)
        ok, _, acts = s.flm_whole_side("left", 0,
                                       gate_at(NOW + 0.8), NOW + 0.8)
        self.assertTrue(ok)            # stop never paced/gated
        ok, _, acts = s.flm_element("left", "drl", 100,
                                    gate_at(NOW + 1.5), NOW + 1.5)
        self.assertTrue(ok)            # cooldown over
        # Positive reply resets backoff.
        self.assertTrue(s.flm_reply_result(0x43, True, NOW + 1.6)[0])
        self.assertEqual(s._flm_pacer.timeouts(0x43), 0)

    def test_pacer_canonical(self):
        p = w.FlmPacer()
        self.assertEqual(p.check(0x43, 0), (True, 0))
        p.record(0x43, 0)
        self.assertEqual(p.check(0x43, 100), (False, 150))
        self.assertEqual(p.check(0x43, 100, handback=True), (True, 0))
        act, until = p.timeout(0x43, 300)
        self.assertEqual(until, 1300)
        self.assertTrue(act.handback)
        self.assertEqual(p.check(0x43, 1300), (True, 0))


class TestR5Prose(unittest.TestCase):
    def test_overstated_phrases_absent(self):
        files = ["docs/qnx-host-options.md", "framework/QNX-PORT.md",
                 "docs/phase9-native-workers.md",
                 "docs/s63-did-capture.md",
                 "framework/native/include/mdeck_workers.h",
                 "framework/mdeck/native_readiness.py"]
        banned = ["turnkey from there", "is turnkey",
                   "Everything except the QNX compile",
                  "Full write-capable logic",
                  "ready to consume answers without redesign"]
        for rel in files:
            text = (ROOT / rel).read_text()
            for phrase in banned:
                self.assertNotIn(phrase, text, f"{rel}: {phrase}")
        # Honest tier present where readiness is claimed.
        self.assertIn("0/15", (ROOT / "docs/qnx-host-options.md")
                      .read_text())


if __name__ == "__main__":
    unittest.main()
