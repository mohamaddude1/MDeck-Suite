"""Phase 19 Team 1 improvement regressions (PC only).

Adversarial malformed-input robustness in logic/writeops/scan/
gateway: gate witnesses that raise or return malformed/truthy
verdicts, action containers that defeat hand-back-always,
unprintable/huge error formatting, forged sendable wire shapes,
type-strict collector foreground/lease/NBT-AAD witnesses, and
lease/scan socket-state wedges.  Canonical bundle untouched;
car-proven 0/11, native 0/15.
"""
import socket
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mdeck import registry, scan, workers, writeops
from mdeck.collector import DiagnosticsBusy, SharedCollector
from mdeck.f90logic import Action, ClearFlow, StrobeGate, VehicleGate
from mdeck.lease import FairLeaseQueue, GatewayLease

NOW = 1000.0
GATE = VehicleGate(t=NOW, park=True, speed_kmh=0,
                   ignition_on=True, engine_on=False)


def act():
    return Action("go", 0x43, b"\x2f\x01")


def hb(ecu=0x43):
    return Action("stop", ecu, b"\x31\x01", handback=True)


class Transport:
    def __init__(self, fn=None):
        self.sent = []
        self.fn = fn

    def exchange(self, ecu, payload, *args):
        self.sent.append((ecu, payload))
        if self.fn:
            return self.fn(ecu, payload)
        return b"\x6e"


class FakeLease:
    def __init__(self, acquire_result=True, release_raises=False,
                 heartbeat_result=False):
        self.held = False
        self.acquire_result = acquire_result
        self.release_raises = release_raises
        self.heartbeat_result = heartbeat_result

    def acquire(self):
        if self.acquire_result is True:
            self.held = True
        return self.acquire_result

    def release(self):
        if self.release_raises:
            raise OSError("socket close failed")
        self.held = False

    def heartbeat(self):
        return self.heartbeat_result


def collector(transport, lease=None, nbt=None):
    c = SharedCollector(transport, nbt_aad_active=nbt)
    c.lease = lease if lease is not None else FakeLease()
    return c


class BadStr(Exception):
    def __str__(self):
        raise RuntimeError("no str")


def raising_gate():
    class G:
        ignition_on = True
        engine_on = False

        def parked_speed0(self, now, age):
            raise RuntimeError("gate died")
    return G()


def verdict_gate(verdict):
    class G:
        ignition_on = True
        engine_on = False

        def parked_speed0(self, now, age):
            return verdict
    return G()


class GateWitnessPhase19(unittest.TestCase):
    BAD = None  # built per test (fresh objects)

    def bad_gates(self):
        return [raising_gate(), verdict_gate("yes"),
                verdict_gate((1, "ok")), verdict_gate((True,)),
                verdict_gate((True, 123)), verdict_gate(None),
                verdict_gate([True, "ok"])]

    def test_flap_bad_gate_refuses_structured_not_wedged(self):
        for gate in self.bad_gates():
            flap = writeops.ExhaustFlap()
            ok, why, acts = flap.set_mode(
                "open", gate, NOW, confirm="flap:open")
            self.assertFalse(ok, why)
            self.assertEqual(acts, [])
            self.assertIn("fail closed", why)
            # Not wedged: a real gate still works afterwards.
            ok, why, acts = flap.set_mode(
                "open", GATE, NOW, confirm="flap:open")
            self.assertTrue(ok, why)
            self.assertTrue(acts)

    def test_accent_and_strobe_start_bad_gate_refuse(self):
        for gate in self.bad_gates():
            ok, why, acts = writeops.AccentTools().apply_accent(
                "red", True, gate, NOW, confirm="accent:red")
            self.assertFalse(ok, why)
            self.assertEqual(acts, [])
            strobe = StrobeGate()
            ok, why = strobe.start(gate, NOW, confirm="strobe:start")
            self.assertFalse(ok, why)
            self.assertEqual(strobe.state, "idle")

    def test_clear_bad_gate_and_raising_ignition_refuse(self):
        for gate in self.bad_gates():
            flow = ClearFlow()
            flow.record_snapshot_reply(
                0x12, bytes.fromhex("59020c1381042f"), NOW)
            ok, why = flow.request_clear(0x12, gate, NOW)
            self.assertFalse(ok, why)

        class RaisingIgnition:
            def parked_speed0(self, now, age):
                return True, "parked, speed 0"

            @property
            def ignition_on(self):
                raise RuntimeError("ignition witness died")

            engine_on = False

        flow = ClearFlow()
        flow.record_snapshot_reply(
            0x12, bytes.fromhex("59020c1381042f"), NOW)
        ok, why = flow.request_clear(0x12, RaisingIgnition(), NOW)
        self.assertFalse(ok)
        self.assertIn("fail closed", why)

    def test_strobe_step_bad_gate_hands_back(self):
        strobe = StrobeGate()
        ok, _ = strobe.start(
            VehicleGate(t=0, park=True, speed_kmh=0), 0,
            confirm="strobe:start")
        self.assertTrue(ok)
        for ecu in (0x40, 0x43, 0x44):
            ok, why, _ = strobe.open_session(
                ecu, VehicleGate(t=0, park=True, speed_kmh=0), 0)
            self.assertTrue(ok, why)
        ok, why, _ = strobe.rear_indicator(
            "left", True, VehicleGate(t=0, park=True, speed_kmh=0), 0)
        self.assertTrue(ok, why)
        self.assertTrue(strobe.held)
        # Gate witness dies mid-run: hand-back, not an escape
        # with outputs held.
        ok, why, actions = strobe.rear_indicator(
            "right", True, raising_gate(), 1)
        self.assertFalse(ok)
        self.assertTrue(actions)
        self.assertTrue(all(a.handback for a in actions))
        self.assertNotEqual(strobe.state, "running")
        self.assertEqual(strobe.held, [])


class RunnerContainerPhase19(unittest.TestCase):
    def test_malformed_actions_container_handback_runs(self):
        for bad in (None, 5, "ab", b"ab", {"a": 1}):
            t = Transport()
            replies, hb_r, err = writeops.run_sequence(
                t, bad, [hb()], lease_held=True, foreground=True,
                gate_ok=True)
            self.assertEqual(replies, [])
            self.assertEqual(hb_r, [b"\x6e"])
            self.assertIn("actions malformed", err)
            self.assertEqual(t.sent, [(0x43, b"\x31\x01")])

    def test_raising_generator_no_actuation_handbacks_run(self):
        def gen():
            yield act()
            yield hb(0x44)
            raise RuntimeError("gen died")

        t = Transport()
        replies, hb_r, err = writeops.run_sequence(
            t, gen(), [hb()], lease_held=True, foreground=True,
            gate_ok=True)
        # Actuation from the incomplete list never sent; both
        # materialised hand-backs did, replies index-aligned.
        self.assertEqual(replies, [None, b"\x6e"])
        self.assertEqual(hb_r, [b"\x6e"])
        self.assertIn("iteration raised", err)
        self.assertEqual([p for _, p in t.sent],
                         [b"\x31\x01", b"\x31\x01"])

    def test_malformed_handback_container_blocks_actuation(self):
        def gen():
            yield hb()
            raise RuntimeError("gen died")

        for bad_hb in (None, "ab", gen()):
            t = Transport()
            replies, hb_r, err = writeops.run_sequence(
                t, [act()], bad_hb, lease_held=True,
                foreground=True, gate_ok=True)
            self.assertEqual(replies, [None])
            self.assertIn("handback_actions malformed", err)
            self.assertNotIn((0x43, b"\x2f\x01"), t.sent)
        # The hand-back yielded before the failure still ran.
        self.assertEqual(hb_r, [b"\x6e"])

    def test_collector_malformed_containers_handback_runs(self):
        for actions, handbacks in ((None, [hb()]), ([act()], None),
                                   ("ab", [hb()])):
            t = Transport()
            c = collector(t)
            replies, hb_r, err = c.run_write(
                actions, handbacks, gate_check=lambda: True)
            self.assertIn("malformed", err)
            self.assertNotIn((0x43, b"\x2f\x01"), t.sent)
            if handbacks:
                self.assertEqual(hb_r, [b"\x6e"])
                self.assertIn((0x43, b"\x31\x01"), t.sent)

    def test_unprintable_and_huge_errors_structured(self):
        t = Transport(fn=lambda e, p: (_ for _ in ()).throw(BadStr()))
        replies, hb_r, err = writeops.run_sequence(
            t, [act()], [hb()], lease_held=True, foreground=True,
            gate_ok=True)
        self.assertEqual(replies, [None])
        self.assertIn("unprintable", err)

        class Forged:
            handback = False
            sendable = False
            kind = 10**5000
            ecu = 10**5000
            payload = b"\x01"

        t = Transport()
        replies, hb_r, err = writeops.run_sequence(
            t, [Forged()], [hb()], lease_held=True,
            foreground=True, gate_ok=True)
        self.assertEqual(hb_r, [b"\x6e"])
        self.assertIn("unsendable", err)

    def test_forged_sendable_wire_shape_refused(self):
        for ecu, payload in [(10**9, b"\x01"), (-1, b"\x01"),
                             (0, b"\x01"), (0x43, "3101"),
                             (0x43, 123), (0x43, None),
                             (0x43, b""), (True, b"\x01")]:
            class Forged:
                handback = True
                sendable = True
                kind = "forged"
            forged = Forged()
            forged.ecu, forged.payload = ecu, payload
            t = Transport()
            replies, hb_r, err = writeops.run_sequence(
                t, [], [forged, hb()])
            self.assertEqual(hb_r, [None, b"\x6e"], (ecu, payload))
            self.assertIn("malformed hand-back", err)
            self.assertEqual(t.sent, [(0x43, b"\x31\x01")])

    def test_action_sendable_wire_shape_both_shapes(self):
        for ecu, payload in [(10**9, b"\x01"), (-1, b"\x01"),
                             (256, b"\x01"), (0x43, "x"),
                             (0x43, 123), (0x43, b"")]:
            self.assertFalse(
                workers.Action(ecu, payload).sendable, (ecu, payload))
            self.assertFalse(
                Action("k", ecu, payload).sendable, (ecu, payload))
        self.assertTrue(workers.Action(0x43, b"\x01").sendable)
        self.assertTrue(Action("k", 0x43, b"\x01").sendable)


class CollectorWitnessPhase19(unittest.TestCase):
    def test_foreground_and_acquire_type_strict(self):
        for foreground in (1, "yes", [], 0):
            t = Transport()
            c = collector(t)
            c.foreground = foreground
            replies, hb_r, err = c.run_write(
                [act()], [hb()], gate_check=lambda: True)
            self.assertEqual(replies, [None])
            self.assertEqual(hb_r, [b"\x6e"])
            self.assertIn("foreground", err)
        for acquired in ("yes", 1, [], None):
            t = Transport()
            c = collector(t, lease=FakeLease(acquire_result=acquired))
            replies, hb_r, err = c.run_write(
                [act()], [hb()], gate_check=lambda: True)
            self.assertEqual(replies, [None], acquired)
            self.assertEqual(hb_r, [b"\x6e"])
            self.assertIn("busy", err)

    def test_nbt_probe_must_return_exact_false(self):
        for probe in (lambda: 0, lambda: [], lambda: "false",
                      lambda: None, 0, "yes"):
            t = Transport()
            c = collector(t, nbt=probe)
            replies, hb_r, err = c.run_write(
                [act()], [hb()], gate_check=lambda: True)
            self.assertEqual(replies, [None], probe)
            self.assertEqual(hb_r, [b"\x6e"])
            self.assertIn("NBT-AAD", err)
        # Exact False / no probe still clears.
        for probe in (lambda: False, False, None):
            t = Transport()
            c = collector(t, nbt=probe)
            replies, hb_r, err = c.run_write(
                [act()], [hb()], gate_check=lambda: True)
            self.assertEqual(replies, [b"\x6e"], probe)

    def test_step_aside_release_raises_recorded_not_raised(self):
        c = collector(Transport(),
                      lease=FakeLease(release_raises=True))
        c.step_aside()  # must not raise
        self.assertFalse(c.foreground)
        self.assertIn("lease state unknown",
                      c.last_step_aside_error)

    def test_scan_foreground_and_acquire_type_strict(self):
        class ScanT:
            def exchange(self, ecu, uds, timeout_s=None):
                return b"\x7e\x00" if uds == b"\x3e\x00" \
                    else b"\x59\x02\x0c"

        c = collector(ScanT())
        c.foreground = 1
        with self.assertRaises(DiagnosticsBusy):
            c.scan("single", address=0x43)
        c = collector(ScanT(),
                      lease=FakeLease(acquire_result="yes"))
        with self.assertRaises(DiagnosticsBusy):
            c.scan("single", address=0x43)


class LeaseScanPhase19(unittest.TestCase):
    def free_port(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        return port

    def test_lease_closed_socket_not_held_reacquires(self):
        lease = GatewayLease(port=self.free_port())
        self.assertTrue(lease.acquire())
        lease.sock.close()  # closed under us
        self.assertTrue(lease.expired())
        self.assertFalse(lease.held)
        self.assertTrue(lease.acquire())  # real re-acquire
        self.assertTrue(lease.held)
        lease.release()
        self.assertFalse(lease.held)

    def test_lease_release_close_raises_clears_state(self):
        lease = GatewayLease(port=self.free_port())
        self.assertTrue(lease.acquire())

        class BadSock:
            def close(self):
                raise OSError("close fail")

            def fileno(self):
                return 5

        lease.sock.close()
        lease.sock = BadSock()
        lease.release()  # must not raise, must clear
        self.assertFalse(lease.held)
        self.assertIsNone(lease.until)
        lease.release()  # retry is a no-op, not a re-raise
        self.assertIsNotNone(lease.last_error)

    def test_lease_broken_socket_heartbeat_steps_aside(self):
        lease = GatewayLease(port=self.free_port())
        self.assertTrue(lease.acquire())

        class BadSock:
            def fileno(self):
                raise RuntimeError("fileno died")

            def close(self):
                pass

        lease.sock.close()
        lease.sock = BadSock()
        self.assertTrue(lease.heartbeat())
        self.assertFalse(lease.held)
        # And acquire drops the broken socket instead of raising.
        lease.sock = BadSock()
        self.assertTrue(lease.acquire())
        lease.release()

    def test_fair_queue_waiter_release_cancels_ticket(self):
        q = FairLeaseQueue(clock=lambda: 100.0)
        q.enqueue("a")
        q.enqueue("b")
        q.enqueue("c")
        q.release("a")  # head waiter gives up
        self.assertTrue(q.try_grant("b"))
        q.release("b")
        self.assertTrue(q.try_grant("c"))

    def test_fair_queue_nbt_only_exact_false_clears(self):
        q = FairLeaseQueue(clock=lambda: 100.0)
        q.enqueue("a")
        for bad in (0, [], None, "false"):
            q.set_nbt_aad_active(bad)
            self.assertTrue(q.nbt_aad_active, bad)
            self.assertFalse(q.try_grant("a"))
        q.set_nbt_aad_active(False)
        self.assertTrue(q.try_grant("a"))

    def test_registry_previous_malformed_structured(self):
        for previous in (5, "abc", [None], [{"x": 1}]):
            with self.assertRaises(ValueError):
                registry.select("faulty", previous=previous)

        class RaisingStatus:
            @property
            def status(self):
                raise RuntimeError("x")
            address = 0x43

        with self.assertRaises(ValueError):
            registry.select("faulty", previous=[RaisingStatus()])
        with self.assertRaises(ValueError):
            registry.select(10**5000)
        with self.assertRaises(ValueError):
            registry.select("single", address=10**5000)
        # A real faulty previous still selects.
        class R:
            status = "faults"
            address = 0x43
        self.assertEqual(
            [e.address for e in
             registry.select("faulty", previous=[R()])], [0x43])

    def test_scan_one_transport_error_unresolved(self):
        class Boom:
            def exchange(self, ecu, uds, timeout):
                raise ValueError("boom")

        result = scan.ScanEngine(Boom()).scan_one(
            registry.BY_ADDR[0x43])
        self.assertEqual(result.status, "unresolved")
        self.assertIn("not absent/dead", result.detail)

        class BoomAfterPresence:
            def __init__(self):
                self.n = 0

            def exchange(self, ecu, uds, timeout):
                self.n += 1
                if self.n == 1:
                    return b"\x7e\x00"
                raise ValueError("boom")

        result = scan.ScanEngine(BoomAfterPresence()).scan_one(
            registry.BY_ADDR[0x43])
        self.assertEqual(result.status, "unresolved")
        self.assertIn("presence proven", result.detail)

    def test_hsfz_close_raises_clears_and_reconnect_closes(self):
        transport = scan.HsfzTransport("127.0.0.1")

        class BadSock:
            def close(self):
                raise OSError("close fail")

        transport.sock = BadSock()
        transport.close()  # must not raise
        self.assertIsNone(transport.sock)
        self.assertIsNotNone(transport.last_close_error)
        with self.assertRaises(scan.TransportTimeout):
            transport.exchange(0x43, b"\x3e\x00", 1)


if __name__ == "__main__":
    unittest.main()
