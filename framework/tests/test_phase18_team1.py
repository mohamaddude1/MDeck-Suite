"""Phase 18 Team 1 improvement regressions (PC only).

Collector NBT-AAD mid-scan contention + raising lease checks
(hand-back always), CBS/history abandon exits, launch-arm
settings aliasing / re-arm claim, flap variant type strictness.
Canonical bundle untouched; car-proven 0/11, native 0/15.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mdeck import workers, writeops
from mdeck.collector import DiagnosticsBusy, SharedCollector
from mdeck.f90logic import Action, VehicleGate

NOW = 1000.0
GATE = VehicleGate(t=NOW, park=True, speed_kmh=0,
                   ignition_on=True, engine_on=False)


class FakeLease:
    def __init__(self, acquire_raises=False, held_raises=False,
                 release_raises=False):
        self.held = False
        self.acquire_raises = acquire_raises
        self.held_raises = held_raises
        self.release_raises = release_raises

    @property
    def _held(self):
        return self.__dict__["held"]

    def acquire(self):
        if self.acquire_raises:
            raise ValueError("lease clock broken")
        self.held = True
        return True

    def release(self):
        if self.release_raises:
            raise OSError("socket close failed")
        self.held = False

    def heartbeat(self):
        return False


class HeldRaisesLease(FakeLease):
    @property
    def held(self):
        raise RuntimeError("held check broken")

    @held.setter
    def held(self, value):
        self.__dict__["held"] = value


class ScanTransport:
    def __init__(self, activate_after=None):
        self.calls = []
        self.active = False
        self.activate_after = activate_after

    def exchange(self, ecu, uds, timeout_s=None):
        self.calls.append((ecu, uds.hex()))
        if self.activate_after is not None \
                and len(self.calls) >= self.activate_after:
            self.active = True
        return b"\x7e\x00" if uds == b"\x3e\x00" \
            else b"\x59\x02\x0c"


class WriteTransport:
    def __init__(self):
        self.sent = []

    def exchange(self, ecu, payload):
        self.sent.append((ecu, payload.hex()))
        return b"\x6e"


def collector(transport, lease=None, nbt=None):
    c = SharedCollector(transport, nbt_aad_active=nbt)
    c.lease = lease if lease is not None else FakeLease()
    return c


class CollectorPhase18(unittest.TestCase):
    def test_nbt_aad_activating_mid_scan_cancels_partial(self):
        t = ScanTransport(activate_after=2)
        c = collector(t, nbt=lambda: t.active)
        report = c.scan("quick")
        # First ECU completed, then NBT-AAD active: no further
        # polling contention, partial labelled, lease released.
        self.assertEqual(len(report.results), 1)
        self.assertTrue(report.partial)
        self.assertEqual(report.plan.state, "partial")
        self.assertFalse(c.lease.held)
        self.assertEqual(len(t.calls), 2)

    def test_raising_nbt_probe_mid_scan_cancels(self):
        t = ScanTransport()
        probes = {"n": 0}

        def probe():
            probes["n"] += 1
            if probes["n"] > 2:
                raise RuntimeError("detection probe died")
            return False

        c = collector(t, nbt=probe)
        report = c.scan("quick")
        self.assertTrue(report.partial)
        self.assertLess(len(report.results), 17)

    def test_scan_lease_acquire_raises_is_busy_nothing_sent(self):
        t = ScanTransport()
        c = collector(t, lease=FakeLease(acquire_raises=True))
        with self.assertRaises(DiagnosticsBusy) as cm:
            c.scan("single", address=0x43)
        self.assertIn("acquire raised", str(cm.exception))
        self.assertEqual(t.calls, [])
        self.assertIsNone(c.last_scan_plan)

    def test_scan_lease_held_raises_is_busy(self):
        t = ScanTransport()
        c = collector(t, lease=HeldRaisesLease())
        with self.assertRaises(DiagnosticsBusy) as cm:
            c.scan("single", address=0x43)
        self.assertIn("lease check raised", str(cm.exception))
        self.assertEqual(t.calls, [])

    def test_scan_release_raises_labels_partial_keeps_evidence(self):
        t = ScanTransport()
        c = collector(t, lease=FakeLease(release_raises=True))
        report = c.scan("single", address=0x43)
        self.assertEqual(len(report.results), 1)
        self.assertTrue(report.partial)
        self.assertIn("lease release raised", report.plan.refusal)

    def test_run_write_lease_acquire_raises_handbacks_run(self):
        t = WriteTransport()
        c = collector(t, lease=FakeLease(acquire_raises=True))
        act = Action("go", 0x43, b"\x2f\x01")
        hb_in = Action("stop-in", 0x43, b"\x31\x01", handback=True)
        hb = Action("stop", 0x44, b"\x31\x02", handback=True)
        replies, hb_replies, err = c.run_write(
            [act, hb_in], [hb], gate_check=lambda: True)
        self.assertEqual(replies, [None, b"\x6e"])
        self.assertEqual(hb_replies, [b"\x6e"])
        self.assertIn("acquire raised", err)
        self.assertEqual([p for _, p in t.sent], ["3101", "3102"])

    def test_run_write_lease_held_raises_handbacks_run(self):
        t = WriteTransport()
        c = collector(t, lease=HeldRaisesLease())
        hb = Action("stop", 0x43, b"\x31\x01", handback=True)
        replies, hb_replies, err = c.run_write(
            [Action("go", 0x43, b"\x2f\x01")], [hb],
            gate_check=lambda: True)
        self.assertEqual(replies, [None])
        self.assertEqual(hb_replies, [b"\x6e"])
        self.assertIn("lease check raised", err)

    def test_run_write_release_raises_appends_error(self):
        t = WriteTransport()
        c = collector(t, lease=FakeLease(release_raises=True))
        act = Action("go", 0x43, b"\x2f\x01")
        hb = Action("stop", 0x43, b"\x31\x01", handback=True)
        replies, hb_replies, err = c.run_write(
            [act], [hb], gate_check=lambda: True)
        self.assertEqual(replies, [b"\x6e"])
        self.assertEqual(hb_replies, [b"\x6e"])
        self.assertIn("lease release raised", err)
        self.assertIn("lease state unknown", err)


CBS_ITEM = bytes([1, 0, 50, 0x10, 3, 40, 0, 0, 0, 0, 0, 0])
CBS_REPLIES = {
    (0x60, "22f150"): bytes.fromhex("62f1500f2270"),
    (0x60, "221001"): b"\x62\x10\x01" + CBS_ITEM,
    (0x12, "22f150"): bytes.fromhex("62f1500f2422"),
    (0x12, "221001"): b"\x62\x10\x01",
    (0x29, "22f150"): bytes.fromhex("62f1500f2100"),
    (0x29, "221001"): b"\x62\x10\x01",
}


def cbs_to_await_save():
    sr = writeops.ServiceReset()
    ok, _, acts = sr.begin(0x01, GATE, NOW, confirm_item=0x01)
    assert ok
    for _ in range(6):
        a = acts[0]
        ok, _, acts = sr.reply(
            a.ecu, CBS_REPLIES[(a.ecu, a.payload.hex())], NOW)
    assert ok and sr.seq.state == "await-save"
    return sr


class CbsAbandonPhase18(unittest.TestCase):
    def test_abandon_reading_refuses_clean_and_unwedges(self):
        seq = workers.CbsSequence()
        self.assertEqual(seq.abandon()[0], workers.INVALID)
        seq.begin(1, 1, 0, 0, "cbs-reset:01")
        st, state, acts = seq.abandon()
        self.assertEqual((state, acts), ("refused", []))
        self.assertEqual(seq.outcome, "refused")
        self.assertIn("before reset", seq.refusal_reason)
        st, state, acts = seq.begin(1, 1, 0, 0, "cbs-reset:01")
        self.assertEqual((st, state), (workers.OK, "reading"))
        self.assertEqual(len(acts), 1)

    def test_abandon_await_save_no_reset_sent(self):
        sr = cbs_to_await_save()
        ok, why, acts = sr.abandon()
        self.assertTrue(ok)
        self.assertEqual(acts, [])
        self.assertEqual(sr.seq.state, "refused")
        self.assertFalse(sr.unresolved)
        ok, _, _ = sr.begin(0x01, GATE, NOW, confirm_item=0x01)
        self.assertTrue(ok)

    def test_abandon_after_reset_unresolved_terminal_no_resend(self):
        sr = cbs_to_await_save()
        ok, _, acts = sr.evidence_saved(sr.save_blob, GATE, NOW)
        self.assertTrue(ok and sr.seq.state == "reset-sent")
        ok, why, acts = sr.abandon()
        self.assertTrue(ok)
        self.assertEqual(acts, [])
        self.assertEqual(sr.seq.state, "done")
        self.assertEqual(sr.outcome, "unresolved")
        self.assertTrue(sr.seq.relist_failed)
        self.assertFalse(sr.unresolved)
        # Recovery is a fresh evidence sequence, never a resend.
        ok, _, _ = sr.begin(0x01, GATE, NOW, confirm_item=0x01)
        self.assertTrue(ok)

    def test_abandon_cluster_relist_retains_known_outcome(self):
        sr = cbs_to_await_save()
        sr.evidence_saved(sr.save_blob, GATE, NOW)
        sr.reply(0x12, b"\x6e\x10\x01", NOW)
        after = bytes([1, 0, 50, 0x10, 4, 100, 0, 0, 0, 0, 0, 0])
        sr.reply(0x60, b"\x62\x10\x01" + after, NOW)
        self.assertEqual(sr.seq.state, "cluster-relist")
        self.assertEqual(sr.outcome, "took")
        ok, _, acts = sr.abandon()
        self.assertTrue(ok)
        self.assertEqual(sr.outcome, "took")
        self.assertTrue(sr.seq.relist_failed)
        self.assertEqual(sr.seq.state, "done")


HIST_REC = bytes([14, 12, 0x07, 0xEA, 0, 0, 0, 0, 0, 1]
                 + list(b"BMW\x00\x00\x00\x00") + [1, 1]
                 + [1, 1, 0, 0, 0, 0, 0, 0])


def history_to(state):
    h = workers.HistoryChange()
    st, _, _ = h.begin_write(b"", b"", HIST_REC, "copy-p18",
                             1, 0, 0, "history:write")
    assert st == workers.OK
    if state == "await-copy":
        return h
    h.evidence_copy(b"")
    if state == "await-marker":
        return h
    h.evidence_marker({"copy": "copy-p18", "expect": HIST_REC,
                       "add": HIST_REC})
    if state == "await-lease":
        return h
    h.evidence_lease(True, True)
    assert h.state == "rewriting"
    return h


class HistoryAbandonPhase18(unittest.TestCase):
    def test_abandon_pre_write_states_unwedge(self):
        self.assertEqual(workers.HistoryChange().abandon()[0],
                         workers.INVALID)
        for state, marker_remove in (("await-copy", False),
                                     ("await-marker", True),
                                     ("await-lease", True)):
            h = history_to(state)
            st, done, acts = h.abandon()
            self.assertEqual(done, "done", state)
            self.assertEqual(h.outcome, "unchanged", state)
            self.assertEqual(
                [a.data for a in acts],
                [b"history-marker-remove"] if marker_remove else [],
                state)
            if acts:
                self.assertTrue(acts[0].handback)
            st, _, _ = h.begin_write(b"", b"", HIST_REC, "copy-p18",
                                     1, 0, 0, "history:write")
            self.assertEqual(st, workers.OK, state)

    def test_abandon_rewriting_unknown_file_needs_restore(self):
        h = history_to("rewriting")
        st, done, acts = h.abandon()
        self.assertEqual((done, acts), ("done", []))
        self.assertEqual(h.outcome, "needs-restore")
        self.assertEqual(h.copy_name, "copy-p18")

    def test_abandon_rewriting_file_still_old_unchanged(self):
        h = history_to("rewriting")
        st, done, acts = h.abandon(file_blob=b"")
        self.assertEqual(h.outcome, "unchanged")
        self.assertEqual([a.data for a in acts],
                         [b"history-marker-remove"])


class LaunchFlapPhase18(unittest.TestCase):
    def test_launch_settings_list_not_aliased(self):
        settings = {"target_kmh": [60]}
        la = writeops.LaunchArm(settings)
        settings["target_kmh"].append(999)
        self.assertEqual(la.settings, {"target_kmh": [60]})
        ok, _, acts = la.arm(GATE, NOW, confirm="launch:arm",
                             speed_kmh=0)
        self.assertTrue(ok)
        self.assertIn(b"[60]", acts[0].payload)
        self.assertNotIn(b"999", acts[0].payload)

    def test_launch_rearm_while_armed_refused(self):
        la = writeops.LaunchArm()
        la.arm(GATE, NOW, confirm="launch:arm", speed_kmh=0)
        self.assertTrue(la.ack(True))
        ok, why, acts = la.arm(GATE, NOW, confirm="launch:arm",
                               speed_kmh=0)
        self.assertFalse(ok)
        self.assertIn("already armed", why)
        self.assertEqual(acts, [])
        self.assertTrue(la.armed)
        self.assertFalse(la.unresolved)
        la.disarm()
        ok, _, _ = la.arm(GATE, NOW, confirm="launch:arm",
                          speed_kmh=0)
        self.assertTrue(ok)

    def test_flap_variant_type_strict(self):
        for bad in (True, 1.0, "2"):
            with self.assertRaises(ValueError):
                writeops.ExhaustFlap(variant=bad)
            with self.assertRaises(ValueError):
                writeops.ExhaustFlap.from_state(
                    {"owner": "codes", "variant": bad,
                     "pending": False})
        self.assertEqual(writeops.ExhaustFlap(variant=2).variant, 2)
        self.assertIsNone(writeops.ExhaustFlap().variant)


class AuditD18Phase18(unittest.TestCase):
    def test_d18_01_malformed_action_handback_still_runs(self):
        t = WriteTransport()
        hb = Action("stop", 0x43, b"\x31\x01", handback=True)
        replies, hb_replies, err = writeops.run_sequence(
            t, [None, hb], lease_held=True, foreground=True,
            gate_ok=True)
        self.assertEqual(replies, [None, b"\x6e"])
        self.assertEqual(hb_replies, [])
        self.assertIn("unsendable", err)
        self.assertEqual(t.sent, [(0x43, "3101")])
        # Through the collector partition too.
        t2 = WriteTransport()
        c = collector(t2)
        replies, hb_replies, err = c.run_write(
            [None, hb], gate_check=lambda: True)
        self.assertEqual(replies, [None, b"\x6e"])
        self.assertIn("unsendable", err)
        self.assertEqual(t2.sent, [(0x43, "3101")])
        # Forged object with raising properties, in both lists.
        class Forged:
            @property
            def handback(self):
                raise RuntimeError("boom")

            @property
            def kind(self):
                raise RuntimeError("boom")

        t3 = WriteTransport()
        replies, hb_replies, err = writeops.run_sequence(
            t3, [Forged(), hb], [Forged(), hb],
            lease_held=True, foreground=True, gate_ok=True)
        self.assertEqual(replies, [None, b"\x6e"])
        self.assertEqual(hb_replies, [None, b"\x6e"])
        self.assertIn("unsendable", err)

    def test_d18_02_flap_canonical_refusal_no_wedge(self):
        flap = writeops.ExhaustFlap(variant=2)
        flap.variant = True   # forged post-construction state
        ok, why, acts = flap.set_mode(
            "open", GATE, NOW, confirm="flap:open")
        self.assertFalse(ok)
        self.assertEqual(acts, [])
        self.assertIsNone(flap.pending_mode)
        self.assertFalse(flap.unresolved)

    def test_d18_03_flm_unhashable_element_refuses(self):
        for bad in (["drl"], {"drl": 1}, None, 7):
            with self.assertRaises(ValueError):
                workers.flm_element_action(0x43, bad, 100)

    def test_d18_06_xdrive_other_nrc_reads_back(self):
        xd = workers.XDrive()
        st, state, acts, _ = xd.start(
            0, 1, 1, 0, 0, 1, dsc_index=0x0F2850)
        self.assertEqual((st, state), (workers.OK, 2))
        st, state, acts, delay = xd.reply(2)
        self.assertEqual((st, state, delay), (workers.OK, 3, 250))
        self.assertEqual([a.data for a in acts], [b"\x22\xdb\xe1"])
        # Pending retained until read-back judges the refusal.
        st, state, acts, _ = xd.reply(0, readback=1)
        self.assertEqual(state, 4)
        self.assertEqual(st, workers.UNRESOLVED)


if __name__ == "__main__":
    unittest.main()
