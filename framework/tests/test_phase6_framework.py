"""Phase 6 framework: simulated-ECU fault paths, lease races,
guardrail refusals, rehearsal abort paths, parser fuzz.

Every test here pins a gap found by reading the phase-5 code (the
bug is named in the test), not duplicate coverage of earlier phases.
Host/sim only: no car, no network beyond loopback mock gateway.
"""
import math
import random
import socket
import struct
import sys
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mdeck import (bench, collector, f90logic, guardrails, input as inp,
                   lease, registry, rehearsal, scan, sim, soak)

HUGE = 10 ** 400
HUGE_STR = 10 ** 5000  # repr() of this raises ValueError


def free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class WaitReplyMalformed(unittest.TestCase):
    """Bug: wait_reply returns were not normalised -- None/str/int
    crashed scan_one instead of a malformed refusal."""

    def _engine(self, wait_ret):
        class T:
            def exchange(self, ecu, uds, timeout_s):
                return bytes([0x7F, uds[0], 0x78])
            def wait_reply(self, ecu, uds, timeout_s):
                return wait_ret
        return scan.ScanEngine(T())

    def test_wait_reply_non_bytes_refused_not_crash(self):
        for ret in (None, "junk", 123, ["x"], {"a": 1}):
            r = self._engine(ret).scan_one(registry.BY_ADDR[0x40])
            self.assertEqual(r.status, "refused", repr(ret))

    def test_wait_reply_bytearray_accepted(self):
        class T:
            def exchange(self, ecu, uds, timeout_s):
                return bytes([0x7F, uds[0], 0x78])
            def wait_reply(self, ecu, uds, timeout_s):
                return bytearray(b"\x7e\x00") if uds[0] == 0x3E \
                    else bytearray(b"\x59\x02\x0c")
        r = scan.ScanEngine(T()).scan_one(registry.BY_ADDR[0x40])
        self.assertEqual(r.status, "ok")

    def test_pending_then_stale_then_final(self):
        """Bug: stale duplicate as the post-0x78 'final' reply was
        reported malformed instead of dropped + wait continued."""
        t = sim.FaultTransport(faults={
            (0x40, 0x19): [("raw", bytes([0x7F, 0x19, 0x78]))],
            (0x40, 0x78): [("stale", b"\x7e\x00")]})
        r = scan.ScanEngine(t).scan_one(registry.BY_ADDR[0x40])
        self.assertEqual(r.status, "faults")
        self.assertEqual(r.dtcs, [("804415", 0x2F)])

    def test_pending_then_stale_forever_bounded(self):
        t = sim.FaultTransport(faults={
            (0x40, 0x19): [("raw", bytes([0x7F, 0x19, 0x78]))],
            (0x40, 0x78): [("stale", b"\x7e\x00")] * 10})
        r = scan.ScanEngine(t).scan_one(registry.BY_ADDR[0x40])
        self.assertEqual(r.status, "refused")  # bounded, no hang

    def test_nrc_matrix(self):
        # Phase 12 L1: 3E presence proven, then 19 NRC 0x25/0x78
        # exhaustion is unresolved (never no-answer).
        for nrc, want in ((0x25, "unresolved"), (0x31, "refused"),
                          (0x22, "refused"), (0x33, "refused"),
                          (0x78, "unresolved")):
            ecus = sim.f90_fixture()
            ecus[0x40] = sim.SimEcu(refuse_nrc=nrc) \
                if nrc != 0x78 else sim.SimEcu(pending=99)
            r = scan.ScanEngine(sim.SimTransport(ecus),
                                max_pending=2).scan_one(
                                    registry.BY_ADDR[0x40])
            self.assertEqual(r.status, want, hex(nrc))

    def test_huge_reply_detail_truncated(self):
        big = b"\x59\x02\x0c" + b"\x00" * 100000
        class T(sim.SimTransport):
            def exchange(self, ecu, uds, timeout_s):
                return big if uds[0] == 0x19 else b"\x7e\x00"
        r = scan.ScanEngine(T()).scan_one(registry.BY_ADDR[0x40])
        self.assertEqual(r.status, "refused")
        self.assertLess(len(r.detail), 200)

    def test_timeout_and_pending_caps(self):
        for kw in ({"timeout_s": HUGE}, {"timeout_s": 601},
                   {"timeout_s": float("inf")},
                   {"retry_timeout_s": -1}, {"max_pending": 101},
                   {"max_pending": HUGE}):
            with self.assertRaises(ValueError, msg=str(kw)):
                scan.ScanEngine(sim.SimTransport(), **kw)

    def test_check_read_only_huge_request_refusal_bounded(self):
        with self.assertRaises(scan.ReadOnlyViolation) as cm:
            scan.check_read_only(b"\x14" + b"\xff" * 100000)
        self.assertLess(len(str(cm.exception)), 300)
        with self.assertRaises(scan.ReadOnlyViolation):
            scan.check_read_only(HUGE_STR)


class SimValidation(unittest.TestCase):
    def test_simecu_bad_fixture_fails_at_construction(self):
        for kw in ({"refuse_nrc": 256}, {"refuse_nrc": -1},
                   {"pending": -1}, {"flaky_timeouts": HUGE},
                   {"dtcs": [("ZZZZZZ", 0x2F)]},
                   {"dtcs": [("804415", 256)]},
                   {"ident": {0xF197: "not-bytes"}},
                   {"ident": {0x10000: b"x"}}):
            with self.assertRaises(ValueError, msg=str(kw)):
                sim.SimEcu(**kw)

    def test_faulttransport_script_validated_up_front(self):
        # ("raw", int) previously zero-fill allocated at exchange.
        for faults in ({(0x40, 0x19): [("raw", 10 ** 9)]},
                       {(0x40, 0x19): [("nrc", 256)]},
                       {(0x40, 0x19): [("huge-dtc", 10 ** 9)]},
                       {(0x40, 0x19): [("bogus", 1)]},
                       {(0x100, 0x19): ["timeout"]},
                       {(0x40, 0x19): ["explode"]}):
            with self.assertRaises(ValueError, msg=str(faults)):
                sim.FaultTransport(faults=faults)

    def test_gateway_oversize_frame_header_dropped(self):
        # Raw client declares a 1 GB frame: gateway must not park.
        with sim.SimGatewayServer() as srv:
            c = socket.create_connection(("127.0.0.1", srv.port),
                                         timeout=5)
            c.sendall(struct.pack(">IH", 10 ** 9, 1) + b"\xf4\x40")
            c.settimeout(2)
            try:
                data = c.recv(64)
            except socket.timeout:
                data = b"timeout"
            except ConnectionResetError:
                data = b""  # dropped/reset: not parked
            c.close()
            self.assertNotEqual(data, b"timeout")


class LeaseRaces(unittest.TestCase):
    def test_dead_socket_reacquire(self):
        """Bug: acquire() claimed a lease whose socket was closed
        under it while another holder could bind the port."""
        port = free_port()
        a = lease.GatewayLease(port=port)
        self.assertTrue(a.acquire())
        a.sock.close()  # closed under us, object still claims held
        other = lease.GatewayLease(port=port)
        self.assertTrue(other.acquire())  # mutex really was free
        other.release()
        self.assertTrue(a.acquire())      # now re-acquires for real
        self.assertTrue(a.held)
        a.release()

    def test_huge_clock_refuses_without_leaking_socket(self):
        port = free_port()
        bad = lease.GatewayLease(port=port, clock=lambda: HUGE)
        with self.assertRaises(ValueError):
            bad.acquire()
        probe = lease.GatewayLease(port=port)
        self.assertTrue(probe.acquire())  # nothing leaked/held
        probe.release()

    def test_heartbeat_yield_boundaries(self):
        now = [1000.0]
        g = lease.GatewayLease(port=free_port(),
                               clock=lambda: now[0], inbox=[1])
        self.assertTrue(g.acquire())
        # Waiter seen immediately, but minimum lease (140 ms) not met.
        self.assertFalse(g.heartbeat())
        now[0] += 0.139
        self.assertFalse(g.heartbeat())
        now[0] += 0.002  # past 140 ms: yield
        self.assertTrue(g.heartbeat())
        self.assertAlmostEqual(g.retry_at, now[0] + 0.165, places=6)
        g.release()
        self.assertTrue(g.heartbeat())  # not held = step aside

    def test_uncontended_renewal_and_expiry(self):
        now = [0.0]
        g = lease.GatewayLease(port=free_port(), clock=lambda: now[0])
        self.assertTrue(g.acquire())
        now[0] = 0.6  # past 500 ms window, no waiter: renew
        self.assertTrue(g.expired())
        self.assertFalse(g.heartbeat())
        self.assertFalse(g.expired())
        now[0] = -100.0  # backwards clock: never yields to nobody
        self.assertFalse(g.heartbeat())
        g.release()
        self.assertFalse(g.expired())

    def test_collector_shared_lease_object_is_busy(self):
        """Bug: a second collector sharing the lease object scanned
        and released the first holder's lease on exit."""
        shared = lease.GatewayLease(port=free_port())
        self.assertTrue(shared.acquire())
        c = collector.SharedCollector(sim.SimTransport(), lease=shared)
        with self.assertRaises(collector.DiagnosticsBusy):
            c.full_scan()
        self.assertTrue(shared.held)  # not released under holder
        shared.release()
        rep = c.full_scan()
        self.assertEqual(len(rep.results), 36)

    def test_fair_queue_caps_and_expiry_race(self):
        now = [0.0]
        q = lease.FairLeaseQueue(clock=lambda: now[0],
                                 ticket_ttl_s=5.0)
        with self.assertRaises(ValueError):
            q.enqueue("x" * 129)
        q.enqueue("a")
        q.enqueue("b")
        now[0] = 6.0  # both stale
        q.enqueue("b")  # b refreshes, a expires out of the head
        self.assertTrue(q.try_grant("b"))
        self.assertFalse(q.try_grant("a"))
        q.release("b")
        with self.assertRaises(ValueError):
            lease.FairLeaseQueue(clock=lambda: HUGE).enqueue("a")


class GuardrailRefusals(unittest.TestCase):
    def test_voltage_huge_and_nonfinite_fail_closed(self):
        g = guardrails.VoltageGuard()
        for volts in (HUGE, HUGE_STR, float("nan"), float("inf"),
                      -13.0, "13.2", None, True):
            ok, _ = g.check(volts, 0.0, 0.0)
            self.assertFalse(ok, type(volts).__name__)
        ok, _ = g.check(13.0, HUGE, 0.0)   # stale/future sample
        self.assertFalse(ok)
        with self.assertRaises(ValueError):
            guardrails.VoltageConfig(abort_below_v=HUGE)

    def test_accent_parse_huge_zeros_and_unicode(self):
        g = guardrails.AccentRevertGuard.parse(
            "pending=" + "0" * 5000 + "3 healthy=0")
        self.assertEqual((g.pending, g.armed), (3, True))
        self.assertTrue(g.on_start())  # restore due, not delayed
        # Unicode digit: C port is ASCII; Python must agree.
        g2 = guardrails.AccentRevertGuard.parse(
            "pending=\u0663 healthy=0")
        self.assertEqual((g2.pending, g2.healthy, g2.armed),
                         (0, 0, True))

    def test_savediag_caps_and_huge_free(self):
        plan = guardrails.plan_savediag(HUGE, 0, [100])
        self.assertTrue(plan.ok)
        with self.assertRaises(ValueError):
            guardrails.plan_savediag(10 ** 9, 0,
                                     iter([1] * 100001))
        with self.assertRaises(ValueError):
            guardrails.plan_savediag(10 ** 9, 0, "not-sizes")

    def test_vin_scrub_boundaries(self):
        vin = "WBS00000000000000"
        text, n = guardrails.scrub_vins(f"a_{vin}_b {vin}X X{vin}")
        self.assertEqual(n, 1)  # only underscore-boundary token
        self.assertNotIn(vin, text.split()[0])


class RehearsalAbort(unittest.TestCase):
    def test_voltage_sag_edges(self):
        for sag_after, asked, passes in ((0, 0, False), (3, 3, False),
                                         (6, 6, True)):
            out = rehearsal.voltage_sag_mid_probe(sag_after=sag_after)
            self.assertEqual(len(out["asked"]), asked)
            self.assertEqual(out["pass_scan"], passes)
            self.assertTrue(out["wire_read_only"])
        for bad in (-1, 7, "3", True, HUGE):
            with self.assertRaises(ValueError):
                rehearsal.voltage_sag_mid_probe(sag_after=bad)

    def test_tabletop_missing_evidence_takes_deviation(self):
        rows = rehearsal.run_tabletop(evidence={})
        manual = [r for r in rows if r.scenario == "manual-evidence"]
        self.assertTrue(all(not r.ok for r in manual))
        self.assertTrue(all(r.decision in rehearsal.DECISIONS
                            for r in rows))
        with self.assertRaises(ValueError):
            rehearsal.run_tabletop(evidence=[])

    def test_deviation_cases_all_ok(self):
        cases = rehearsal.run_deviation_cases()
        self.assertTrue(all(c.ok for c in cases),
                        [(c.name, c.decision) for c in cases])

    def test_capture_validator_hardening(self):
        doc = rehearsal.synthetic_capture()
        self.assertEqual(rehearsal.validate_capture(doc).label,
                         "COMPLETE-SYNTHETIC")
        bad = rehearsal.synthetic_capture()
        bad["version"] = True
        self.assertEqual(rehearsal.validate_capture(bad).label,
                         "INVALID-SYNTHETIC")
        bad = rehearsal.synthetic_capture()
        bad["smuggled"] = {"scaling": "VERIFIED"}
        self.assertEqual(rehearsal.validate_capture(bad).label,
                         "INVALID-SYNTHETIC")
        bad = rehearsal.synthetic_capture()
        bad["records"][0]["extra"] = 1
        self.assertEqual(rehearsal.validate_capture(bad).label,
                         "INVALID-SYNTHETIC")
        bad = rehearsal.synthetic_capture()
        bad["records"][0]["t_s"] = HUGE
        self.assertEqual(rehearsal.validate_capture(bad).label,
                         "INVALID-SYNTHETIC")
        circular = {"format": "x"}
        circular["self"] = circular
        self.assertEqual(
            rehearsal.validate_capture(circular).label, "INVALID")

    def test_load_capture_duplicate_and_nan_refused(self):
        with self.assertRaises(ValueError):
            rehearsal.load_capture('{"a": 1, "a": 2}')
        with self.assertRaises(ValueError):
            rehearsal.load_capture('{"a": NaN}')
        with self.assertRaises(ValueError):
            rehearsal.load_capture("[" * 20000 + "]" * 20000)
        doc, verdict = rehearsal.load_capture(
            rehearsal.dump_capture(rehearsal.synthetic_capture()))
        self.assertEqual(verdict.label, "COMPLETE-SYNTHETIC")

    def test_parse_did_reply_exact_ints(self):
        reply = b"\x62\x42\x05\x00\x01"
        for bank, did in ((18.0, 0x4205), (0x12, float(0x4205)),
                          (True, 0x4205), (0x12, True)):
            with self.assertRaises(ValueError):
                rehearsal.parse_did_reply(bank, did, reply)
        with self.assertRaises(ValueError):
            rehearsal.parse_did_reply(0x12, 0x4205,
                                      b"\x62\x42\x05" + b"\x00" * 5000)

    def test_fuzz_cases_cap(self):
        with self.assertRaises(ValueError):
            rehearsal.fuzz_scenarios(cases=5001)
        summary = rehearsal.fuzz_scenarios(cases=5)
        self.assertTrue(summary.ok, summary.violations)


class ParserFuzz(unittest.TestCase):
    """Seeded fuzz-ish inputs: no crash/hang/unbounded allocation.
    Clean ValueError/Refusal/refusal-verdicts are fine."""

    def test_numeric_entry_points(self):
        vals = [HUGE, HUGE_STR, -HUGE, float("nan"), float("inf"),
                -float("inf"), -1, 0, "x", None, True, [], {}]
        for v in vals:
            guardrails.VoltageGuard().check(v, 0.0, 0.0)
            guardrails.plan_savediag(v, 0, [1]) \
                if not isinstance(v, (list, dict)) else None
            f90logic.VehicleGate(t=0, park=True,
                                 speed_kmh=v).parked_speed0(0, 10)
            inp.KeyRow(1, [inp.Key("a", 1)]).tap(v, 500)
            inp.classify_swipe(v, 0, 100, 0)
            bench.evaluate_pass_scan(v)

    def test_random_bytes_parsers(self):
        rng = random.Random(20261214)
        for _ in range(2000):
            data = bytes(rng.randrange(256)
                         for _ in range(rng.randrange(0, 64)))
            try:
                scan.check_read_only(data)
            except scan.ReadOnlyViolation:
                pass
            guardrails.mask_vin(data)
            guardrails.decode_dad6(data)
            rehearsal.validate_capture(
                {"records": [{"raw_hex": data.hex()}]})
        for _ in range(500):
            text = "".join(rng.choice("pending=healthy0123456789 \t")
                           for _ in range(rng.randrange(0, 80)))
            g = guardrails.AccentRevertGuard.parse(text)
            self.assertTrue(0 <= g.pending <= 1000)

    def test_registry_faulty_unhashable(self):
        class R:
            status = "faults"
            address = []
        with self.assertRaises(ValueError):
            registry.select("faulty", previous=[R()])

    def test_soak_tcp_actually_connects_and_caps(self):
        r = soak.tcp_scan_soak(scans=1)
        self.assertEqual(r["status_counts"], {"ok": 36})
        for fn in (lambda: soak.tcp_scan_soak(1001),
                   lambda: soak.scan_soak(10001),
                   lambda: soak.lease_contention_soak(threads=257),
                   lambda: soak.fair_queue_soak(collectors=1025)):
            with self.assertRaises(ValueError):
                fn()




class ClearFlowUnresolved(unittest.TestCase):
    def test_ambiguous_clear_never_rearmed_by_snapshot(self):
        gate = f90logic.VehicleGate(t=0, park=True, speed_kmh=0,
                                    ignition_on=True, engine_on=False)
        c = f90logic.ClearFlow()
        # Phase 12 M5: only reply-parsed snapshots arm a clear.
        c.record_snapshot_reply(
            0x12, bytes.fromhex("59020c8044152f"), 0)
        self.assertTrue(c.request_clear(0x12, gate, 0)[0])
        ok, action = c.confirm(0x12, ["804415"], gate, 0)
        self.assertTrue(ok)
        c.clear_reply(0x12, None, 0)          # ambiguous delivery
        c.record_reread(0x12, None, 0)        # re-read failed
        # Phase 13 D-M3: snapshot while reread-unknown refuses
        # outright (never abandons/re-arms the sequence).
        with self.assertRaises(ValueError):
            c.record_snapshot_reply(
                0x12, bytes.fromhex("59020c8044152f"), 0)
        self.assertEqual(c.state, "reread-unknown")
        # Explicit resolve with a fresh reply-parsed read is
        # the only recovery; then a new clear may be requested.
        ok, _ = c.resolve_unresolved_reply(
            0x12, bytes.fromhex("59020c8044152f"), 0)
        self.assertTrue(ok)


if __name__ == "__main__":
    unittest.main()
