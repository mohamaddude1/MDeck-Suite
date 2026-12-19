"""Phase 20 Fix3 regressions: audit-D D20-01/02 Medium +
D20-03..07 Low (host-fixable).

PC only, no car, no real signing key (throwaway seeds in
temp dirs), canonical 9.3.17-rc1 bundles UNSIGNED and
untouched, car-proven 0/11, MDeck-native QNX 0/15.
Error-formatting BaseException hand-back, reply-step gate
re-checks at the adapters, lease mutex leak, strobe
duplicate awaiting, forged C/Python pacer+launch state,
release_condition action binding, signing directory fsync
+ orphan-seed recovery.
"""
import contextlib
import io
import os
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]
                       / "signing"))

from mdeck import f90logic as F, workers as W  # noqa: E402
from mdeck import writeops  # noqa: E402
from mdeck.collector import SharedCollector  # noqa: E402
from mdeck.f90logic import Action, StrobeGate, VehicleGate  # noqa: E402
from mdeck.lease import GatewayLease  # noqa: E402
import mdeck_sign as sign  # noqa: E402

NOW = 1000.0


def gate(t=NOW):
    return VehicleGate(t=t, park=True, speed_kmh=0,
                       ignition_on=True, engine_on=False)


def moving(t=NOW):
    return VehicleGate(t=t, park=False, speed_kmh=50,
                       ignition_on=True, engine_on=True)


def hb(ecu=0x40):
    return Action("hb", ecu, b"\x10\x01", handback=True)


class EvilKind:
    handback = True
    sendable = True
    ecu = 0x40
    payload = b"\x10\x01"

    @property
    def kind(self):
        raise KeyboardInterrupt


class EvilStr(Exception):
    def __str__(self):
        raise KeyboardInterrupt


class FlakyTransport:
    """First send raises, the rest succeed; records sends."""

    def __init__(self, exc=None):
        self.sent = []
        self.exc = exc or RuntimeError("boom")

    def exchange(self, ecu, payload):
        self.sent.append((ecu, payload))
        if len(self.sent) == 1:
            raise self.exc
        return b"\x50\x01"


class FormattingHandback(unittest.TestCase):
    """D20-01: formatting a failure must not strand hand-backs."""

    def test_evil_kind_separate_handbacks_both_sent(self):
        t = FlakyTransport()
        with self.assertRaises(KeyboardInterrupt):
            writeops.run_sequence(t, [], [EvilKind(), hb(0x43)])
        # Both hand-backs attempted; the formatting interrupt
        # re-raises only after the hand-back set.
        self.assertEqual(len(t.sent), 2)

    def test_evil_str_separate_handbacks_both_sent(self):
        t = FlakyTransport(EvilStr())
        _r, _hb, err = writeops.run_sequence(
            t, [], [hb(0x40), hb(0x43)])
        self.assertEqual(len(t.sent), 2)
        self.assertIn("EvilStr", err)

    def test_evil_kind_in_list_handbacks_both_sent(self):
        t = FlakyTransport()
        with self.assertRaises(KeyboardInterrupt):
            writeops.run_sequence(t, [EvilKind(), hb(0x43)])
        self.assertEqual(len(t.sent), 2)

    def test_collector_evil_kind_handbacks_both_sent(self):
        t = FlakyTransport()

        class Lease:
            held = False

            def acquire(self):
                return True

            def heartbeat(self):
                return False

            def release(self):
                pass

        collector = SharedCollector(t, lease=Lease())
        with self.assertRaises(KeyboardInterrupt):
            collector.run_write([], [EvilKind(), hb(0x43)],
                                gate_check=lambda: True)
        self.assertEqual(len(t.sent), 2)

    def test_gate_witness_evil_repr_refuses_structured(self):
        class EvilRepr:
            def __repr__(self):
                raise KeyboardInterrupt

        class G:
            def parked_speed0(self, now, max_age):
                return (1, EvilRepr())

        ok, why = F.gate_witness(G(), NOW, 2.0)
        self.assertFalse(ok)
        self.assertIn("malformed verdict", why)

    def test_formatting_helpers_baseexception_proof(self):
        self.assertIn("EvilStr", F.safe_exc_text(EvilStr()))

        class EvilRepr:
            def __repr__(self):
                raise KeyboardInterrupt

        self.assertIn("repr raised", F._short_repr(EvilRepr()))


def flap_open_pending():
    f = writeops.ExhaustFlap(variant=1)
    ok, _, acts = f.set_mode("open", gate(), NOW,
                             confirm="flap:open")
    assert ok and [a.ecu for a in acts] == [0x12]
    return f


class ReplyStepGates(unittest.TestCase):
    """D20-02: reply-driven write steps re-check the witness."""

    def test_flap_probe_reply_moving_hands_back_no_second(self):
        f = flap_open_pending()
        ok, why, acts = f.probe_reply(b"\x6f\x60\xfd",
                                      moving(), NOW)
        self.assertFalse(ok)
        self.assertIn("gate lost", why)
        self.assertTrue(acts and all(a.handback for a in acts))
        self.assertNotIn(0x13, [a.ecu for a in acts
                                if not a.handback])
        self.assertEqual(f.mode, "auto")

    def test_flap_probe_reply_parked_still_releases(self):
        f = flap_open_pending()
        ok, _, acts = f.probe_reply(b"\x6f\x60\xfd", gate(), NOW)
        self.assertTrue(ok)
        self.assertEqual([a.ecu for a in acts], [0x13])

    def test_flap_ack_moving_does_not_confirm(self):
        f = flap_open_pending()
        ok, _, _ = f.probe_reply(b"\x6f\x60\xfd", gate(), NOW)
        self.assertTrue(ok)
        ok, why, acts = f.ack_reply(0x13, b"\x6f\x60\xfd",
                                    moving(), NOW)
        self.assertFalse(ok)
        self.assertIn("not confirmed", why)
        self.assertTrue(acts and all(a.handback for a in acts))
        self.assertEqual(f.mode, "auto")
        self.assertEqual(f.variant, 1)   # evidence retained

    def _tune(self):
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
        ok, _ = ts.identify("bm3", profile, 1, evidence=evidence)
        assert ok and ts.evidence_ok and ts.twin_proven
        return ts

    def test_tune_second_bank_moving_withheld(self):
        ts = self._tune()
        ok, _, acts = ts.set_slot(2, gate(), NOW, confirm="tune:2")
        self.assertTrue(ok)
        ok, why, acts = ts.write_reply(
            0x12, b"\x6e\xf0\x01", gate=moving(), now=NOW)
        self.assertFalse(ok)
        self.assertIn("gate lost", why)
        self.assertEqual(acts, [])
        self.assertTrue(ts.unresolved)

    def test_tune_second_bank_parked_releases(self):
        ts = self._tune()
        ts.set_slot(2, gate(), NOW, confirm="tune:2")
        ok, _, acts = ts.write_reply(
            0x12, b"\x6e\xf0\x01", gate=gate(), now=NOW)
        self.assertTrue(ok)
        self.assertEqual([a.ecu for a in acts], [0x13])

    def _xdrive_rwd_pending(self):
        xd = writeops.XDrive()
        assert xd.capability(b"\x62\xdb\xe1\x01") == 1
        xd.identity_from_f150(bytes.fromhex("62f1500f2850"))
        ok, _, _ = xd.set_mode(0, gate(), NOW, confirm="xdrive:0")
        assert ok
        return xd

    def test_xdrive_rwd_retry_moving_withheld_then_parked(self):
        xd = self._xdrive_rwd_pending()
        status, retry = xd.write_reply(
            b"\x7f\x2e\x21", 0, gate=moving(), now=NOW)
        self.assertFalse(retry)
        self.assertIn("gate lost", status)
        self.assertEqual(xd.pending_actions, [])
        # Tries not spent: re-feeding parked emits the retry.
        status, retry = xd.write_reply(
            b"\x7f\x2e\x21", 0, gate=gate(), now=NOW)
        self.assertEqual((status, retry), ("busy", True))
        self.assertEqual(xd.pending_actions[0].payload,
                         b"\x2e\xdb\xe1\x00")

    def test_xdrive_awd_retry_is_handback_ungated(self):
        xd = self._xdrive_rwd_pending()
        xd.write_reply(b"\x6e\xdb\xe1", 0, gate=gate(), now=NOW)
        assert xd.readback(b"\x62\xdb\xe1\x00", 0)[0]
        acts = xd.restore(NOW)
        self.assertTrue(acts and acts[0].handback)
        status, retry = xd.write_reply(
            b"\x7f\x2e\x21", 1, gate=moving(), now=NOW)
        self.assertEqual((status, retry), ("busy", True))
        self.assertTrue(xd.pending_actions[0].handback)

    def _clear_sent(self):
        cf = writeops.fault_clear_flow()
        cf.record_snapshot_reply(
            0x12, bytes.fromhex("59020c1381042f"), NOW)
        assert cf.request_clear(0x12, gate(), NOW)[0]
        ok, act = cf.confirm(0x12, ["138104"], gate(), NOW)
        assert ok and act.payload == b"\x14\xff\xff\xff"
        return cf

    def test_clear_write_step_moving_withheld_not_consumed(self):
        cf = self._clear_sent()
        # Positive erase would emit info erase (write step).
        ok, why = cf.clear_reply(0x12, b"\x54", NOW,
                                 gate=moving())
        self.assertFalse(ok)
        self.assertIn("not consumed", why)
        self.assertEqual(cf.pending_actions, [])
        # Re-feed parked: info erase emitted.
        ok, _ = cf.clear_reply(0x12, b"\x54", NOW, gate=gate())
        self.assertTrue(ok)
        self.assertEqual([a.payload for a in cf.pending_actions],
                         [b"\x31\x01\x0f\x06"])

    def test_clear_handback_transition_ungated(self):
        cf = self._clear_sent()
        # No-answer -> re-read hand-back class, proceeds moving.
        ok, why = cf.clear_reply(0x12, None, NOW, gate=moving())
        self.assertTrue(ok)
        self.assertIn("ambiguous", why)

    def test_cbs_reading_reply_moving_not_consumed(self):
        sr = writeops.ServiceReset()
        ok, _, acts = sr.begin(0x01, gate(), NOW, confirm_item=0x01)
        self.assertTrue(ok)
        reply = bytes.fromhex("62f1500f2270")
        ok, why, acts2 = sr.reply(acts[0].ecu, reply, NOW,
                                  gate=moving())
        self.assertFalse(ok)
        self.assertIn("not consumed", why)
        self.assertEqual(acts2, [])
        ok, _, _ = sr.reply(acts[0].ecu, reply, NOW, gate=gate())
        self.assertTrue(ok)


class LeaseMutex(unittest.TestCase):
    """D20-03: BaseException clock must not leak the mutex."""

    def free_port(self):
        sk = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sk.bind(("127.0.0.1", 0))
        port = sk.getsockname()[1]
        sk.close()
        return port

    def test_keyboardinterrupt_clock_releases_socket(self):
        port = self.free_port()

        def bad_clock():
            raise KeyboardInterrupt

        lease = GatewayLease(port=port, clock=bad_clock)
        with self.assertRaises(KeyboardInterrupt):
            lease.acquire()
        self.assertFalse(lease.held)
        # Mutex is actually free: a fresh lease acquires.
        lease2 = GatewayLease(port=port)
        self.assertTrue(lease2.acquire())
        lease2.release()
        self.assertFalse(lease2.held)

    def test_release_close_baseexception_swallowed(self):
        lease = GatewayLease(port=self.free_port())

        class EvilSock:
            def fileno(self):
                return 3

            def close(self):
                raise KeyboardInterrupt

        lease.sock = EvilSock()
        lease.release()          # must not raise
        self.assertIsNone(lease.sock)
        self.assertIsInstance(lease.last_error,
                              KeyboardInterrupt)


class StrobeDuplicate(unittest.TestCase):
    """D20-04: duplicate awaiting must not block clean stop."""

    def test_audit_sequence_acks_to_clean_stop(self):
        s = StrobeGate()
        assert s.start(gate(), NOW, confirm="strobe:start")[0]
        assert s.open_session(F.BDC, gate(), NOW)[0]
        assert s.hold_output(0x10, 100, gate(), NOW)[0]
        s.stop(NOW)
        s.handback_result(0x10, False, NOW)     # pending
        ok, _, _ = s.hold_output(0x10, 0, gate(), NOW)
        self.assertTrue(ok)                     # manual OFF
        s.retry_handback(NOW)
        self.assertEqual(s.awaiting_handback.count(0x10), 1)
        # Ack every emitted set once -> clean stop reachable.
        for fn in list(s.awaiting_timed):
            s.timed_end_result(fn, True, NOW)
        for out in list(s.awaiting_handback):
            s.handback_result(out, True, NOW)
        for ecu in list(s.awaiting_flm):
            s.flm_stop_result(ecu, True, NOW)
        for ecu in list(s.awaiting_session):
            s.session_default_result(ecu, True, NOW)
        self.assertEqual(s.state, "stopped")
        self.assertTrue(s.zero_held)

    def test_forged_duplicate_awaiting_cleared_by_ack(self):
        s = StrobeGate()
        s.state = "handing-back"
        s.awaiting_handback = [0x10, 0x10]
        s.pending_handback = [0x10]
        s.handback_result(0x10, True, NOW)
        self.assertEqual(s.awaiting_handback, [])
        self.assertEqual(s.pending_handback, [])
        self.assertEqual(s.state, "stopped")


class ForgedStatePython(unittest.TestCase):
    """D20-05 Python half (C parity below)."""

    def test_pacer_forged_timeout_and_cooldown(self):
        p = W.FlmPacer()
        p._timeouts[0x43] = -5
        p.cooldown_ms = -(2 ** 63)
        act, until = p.timeout(0x43, 1000)
        self.assertIsNotNone(act)
        self.assertEqual(until, 2000)
        self.assertEqual(p.timeouts(0x43), 1)
        self.assertEqual(p.cooldown_ms, 1000)

    def test_pacer_forged_min_toggle_wait_nonzero(self):
        p = W.FlmPacer()
        p.min_toggle_ms = 2 ** 63 - 1
        p._last[0x43] = 1000
        self.assertEqual(p.check(0x43, 1100), (False, 150))
        self.assertEqual(p.min_toggle_ms, 250)

    def test_launch_forged_start_aborts(self):
        t = W.Launch(mode=2)
        t.state = 2
        t.start_ms = -(2 ** 63)
        self.assertEqual(t.update(1000, 50000), 4)
        self.assertEqual(t.state, 4)

    def test_launch_forged_peak_aborts(self):
        t = W.Launch(mode=2)
        t.state = 2
        t.start_ms = 0
        t.peak_kph = -(2 ** 63)
        self.assertEqual(t.update(1000, 50000), 4)
        self.assertEqual(t.state, 4)


C_PROBE = r"""
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include "mdeck_workers.h"
int main(void) {
    mw_flm_pacer p; mdeck_plan plan; int64_t wait = -1;
    int64_t until; int allowed, ev;
    mw_flm_pacer_init(&p, 250, 1000);
    p.timeouts[0] = -5; p.cooldown_ms = INT64_MIN;
    until = mw_flm_pace_timeout(&p, 0x43, 1000, &plan);
    printf("pace_timeout until=%lld timeouts=%d cooldown=%lld\n",
           (long long)until, p.timeouts[0],
           (long long)p.cooldown_ms);
    mw_flm_pacer_init(&p, 250, 1000);
    p.min_toggle_ms = INT64_MAX; p.last_ms[0] = 1000;
    allowed = mw_flm_pace_check(&p, 0x43, 1100, 0, &wait);
    printf("pace_check allowed=%d wait=%lld min=%lld\n",
           allowed, (long long)wait,
           (long long)p.min_toggle_ms);
    { mw_launch t; mw_launch_init(&t, 2);
      t.state = 2; t.start_ms = INT64_MIN;
      ev = mw_launch_update(&t, 1000, 50000);
      printf("launch_start ev=%d state=%d\n", ev, t.state); }
    { mw_launch t; mw_launch_init(&t, 2);
      t.state = 2; t.start_ms = 0; t.peak_kph = INT64_MIN;
      ev = mw_launch_update(&t, 1000, 50000);
      printf("launch_peak ev=%d state=%d\n", ev, t.state); }
    { mw_launch t; mw_launch_init(&t, 2);
      t.state = 1; t.last_ms = 0; t.last_kph = INT64_MIN;
      ev = mw_launch_update(&t, 1000, 50000);
      printf("launch_prev ev=%d state=%d\n", ev, t.state); }
    return 0;
}
"""


class ForgedStateC(unittest.TestCase):
    """D20-05 C half under ASan/UBSan, exact Python parity."""

    def test_forged_pacer_launch_no_ub(self):
        framework = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "probe.c"
            src.write_text(C_PROBE)
            exe = Path(d) / "probe"
            cc = os.environ.get("CC", "cc")
            build = subprocess.run(
                [cc, "-std=c99", "-Wall", "-Wextra", "-Werror",
                 "-I", str(framework / "native" / "include"),
                 "-fsanitize=address,undefined",
                 "-fno-sanitize-recover=all", str(src),
                 str(framework / "native" / "src"
                     / "mdeck_logic.c"),
                 str(framework / "native" / "src"
                     / "mdeck_workers.c"),
                 "-lm", "-o", str(exe)],
                capture_output=True, text=True, timeout=120)
            self.assertEqual(build.returncode, 0, build.stderr)
            run = subprocess.run([str(exe)], capture_output=True,
                                 text=True, timeout=60)
            self.assertEqual(run.returncode, 0, run.stderr)
            # Same numbers as the Python forged-state tests.
            self.assertIn("pace_timeout until=2000 timeouts=1 "
                          "cooldown=1000", run.stdout)
            self.assertIn("pace_check allowed=0 wait=150 min=250",
                          run.stdout)
            self.assertIn("launch_start ev=4 state=4", run.stdout)
            self.assertIn("launch_peak ev=4 state=4", run.stdout)
            self.assertIn("launch_prev ev=0 state=1", run.stdout)


class ReleaseConditionBinding(unittest.TestCase):
    """D20-06: the action shape is bound per condition."""

    def release(self, act, source, proof):
        return W.release_condition(act, {
            "condition": act.condition, "source": source,
            "proof": proof})

    def test_forged_flap_handback_action_refused(self):
        act = W.Action(0x13, b"\x2e\xff\xff\x01", handback=False,
                       condition="flap-handback-step-1")
        self.assertIsNone(self.release(act, 0x12,
                                       b"\x6f\x60\xfd"))
        # Right payload, missing handback flag: still refused.
        act = W.Action(0x13, b"\x2f\x60\xfd\x00", handback=False,
                       condition="flap-handback-step-1")
        self.assertIsNone(self.release(act, 0x12,
                                       b"\x6f\x60\xfd"))
        # Unknown identifier in proof echo: refused.
        act = W.Action(0x13, b"\x2f\x60\xfd\x00", handback=True,
                       condition="flap-handback-step-1")
        self.assertIsNone(self.release(act, 0x12,
                                       b"\x6f\xff\xff"))

    def test_canonical_flap_handback_releases(self):
        _st, acts = W.flap_actions(0, 0, 1, 0, 0, 0, 1)
        cond = [a for a in acts if a.condition]
        self.assertTrue(cond)
        for a in cond:
            self.assertIsNotNone(
                self.release(a, 0x12, b"\x6f\x60\xfd"), a)

    def test_forged_tune_action_and_proof_refused(self):
        act = W.Action(0x40, b"\x2e\xff\xff\x01",
                       condition="tune-write-acked")
        self.assertIsNone(self.release(act, 0x12, b"\xff"))
        _st, acts = W.tune_plan(2, 2, 1, 2, 0, 1, 0, 0, 1)
        cond = [a for a in acts if a.condition][0]
        self.assertIsNone(self.release(cond, 0x12, b"\xff"))
        self.assertIsNotNone(
            self.release(cond, 0x12, b"\x6e\xf0\x01"))

    def test_forged_accent_action_refused_canonical_ok(self):
        act = W.Action(0x40, b"\x2e\xff\xff\x01",
                       condition="accent-file-acked")
        self.assertIsNone(self.release(act, "accent-file", b"ok"))
        _st, acts = W.accent_plan(0, 1, 1, 1, 0, 0, 1)
        cond = [a for a in acts if a.condition][0]
        self.assertIsNotNone(
            self.release(cond, "accent-file", b"ok"))

    def test_forged_flap_primary_shape_refused(self):
        act = W.Action(0x13, b"\x2f\xff\xff\x00",
                       condition="flap-primary-answered")
        self.assertIsNone(self.release(act, 0x12,
                                       b"\x6f\xff\xff"))


class SigningDurability(unittest.TestCase):
    """D20-07: directory fsync + orphan-seed recovery."""

    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name)

    def tearDown(self):
        self.td.cleanup()

    def test_counter_state_fsyncs_directory(self):
        pub = sign.public_key(bytes(range(32)))
        with mock.patch.object(sign, "_fsync_dir") as spy:
            sign.write_counter_state(
                self.root / "counter.json", pub, 1, "synthetic")
        spy.assert_called_once()

    def test_write_new_json_fsyncs_directory(self):
        with mock.patch.object(sign, "_fsync_dir") as spy:
            sign._write_new_json(self.root / "pin.json",
                                 {"a": 1}, "pin file")
        spy.assert_called_once()

    def test_fsync_dir_real(self):
        sign._fsync_dir(self.root / "anything.json")

    def test_keygen_bad_pin_dir_orphans_no_seed(self):
        seed = self.root / "seed.hex"
        pin = self.root / "no-such-dir" / "pin.json"
        with contextlib.redirect_stderr(io.StringIO()):
            rc = sign.main(["keygen", "--out", str(seed),
                            "--pin-out", str(pin)])
        self.assertEqual(rc, 2)
        self.assertFalse(seed.exists())

    def test_keygen_pin_out_same_as_seed_refused(self):
        seed = self.root / "seed.hex"
        with contextlib.redirect_stderr(io.StringIO()):
            rc = sign.main(["keygen", "--out", str(seed),
                            "--pin-out", str(seed)])
        self.assertEqual(rc, 2)
        self.assertFalse(seed.exists())

    def test_pin_from_seed_recovers(self):
        seed = self.root / "seed.hex"
        pin = self.root / "pin.json"
        with contextlib.redirect_stdout(io.StringIO()):
            rc = sign.main(["keygen", "--out", str(seed)])
        self.assertEqual(rc, 0)
        self.assertTrue(seed.exists())
        # Seed->pin derivation (the D20-07 recovery path).
        with contextlib.redirect_stdout(io.StringIO()):
            rc = sign.main(["pin", "--key", str(seed),
                            "--out", str(pin)])
        self.assertEqual(rc, 0)
        pub = sign._read_pub(str(pin))
        seed_bytes = bytes.fromhex(seed.read_text().strip())
        self.assertEqual(pub, sign.public_key(seed_bytes))

    def test_pin_needs_exactly_one_source(self):
        with contextlib.redirect_stderr(io.StringIO()):
            rc = sign.main(["pin", "--out",
                            str(self.root / "p.json")])
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
