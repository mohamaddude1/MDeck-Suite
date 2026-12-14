import socket, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from mdeck import registry, scan, sim
from mdeck.collector import SharedCollector, DiagnosticsBusy
from mdeck.lease import GatewayLease, FairLeaseQueue, LEASE_MS, MIN_LEASE_MS, YIELD_MS
from mdeck.scan import ScanEngine, HsfzTransport

def free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

class FakeClock:
    def __init__(self): self.t = 1000.0
    def __call__(self): return self.t
    def advance_ms(self, ms): self.t += ms / 1000

class LeaseContention(unittest.TestCase):
    def test_multiple_collectors_one_holder_others_busy_no_poll(self):
        port = free_port()
        holder = SharedCollector(sim.SimTransport(), lease=GatewayLease(port=port))
        self.assertTrue(holder.lease.acquire())
        for _ in range(3):
            c = SharedCollector(sim.SimTransport(), lease=GatewayLease(port=port))
            with self.assertRaises(DiagnosticsBusy):
                c.full_scan()
            self.assertEqual(c.transport.log, [])  # never polled gateway
        holder.lease.release()
        c = SharedCollector(sim.SimTransport(), lease=GatewayLease(port=port))
        self.assertEqual(len(c.full_scan().results), 36)

    def test_stale_expiry_hung_holder_blocks_until_yield(self):
        # Wire truth: expiry is local; bind mutex frees only on release/
        # process death. A hung holder blocks -- stated, tested.
        port, clock = free_port(), FakeClock()
        inbox = []
        holder = GatewayLease(port=port, clock=clock, inbox=inbox)
        waiter = GatewayLease(port=port, clock=clock)
        self.assertTrue(holder.acquire())
        clock.advance_ms(LEASE_MS + 5000)      # long past expiry
        self.assertTrue(holder.expired())
        self.assertFalse(waiter.acquire())     # still bound: busy
        inbox.append(b"\x01")                  # nudge delivered (injected:
        self.assertTrue(holder.heartbeat())    # sandbox UDP sendto EPERM)
        self.assertAlmostEqual(holder.retry_at, clock.t + YIELD_MS/1000)
        holder.release()
        self.assertTrue(waiter.acquire()); waiter.release()

    def test_waiter_remembered_before_min_lease(self):
        port, clock = free_port(), FakeClock()
        inbox = [b"\x01", b"\x01"]
        h = GatewayLease(port=port, clock=clock, inbox=inbox)
        self.assertTrue(h.acquire())
        self.assertFalse(h.heartbeat())        # inside 140 ms minimum
        clock.advance_ms(MIN_LEASE_MS + 1)
        self.assertTrue(h.heartbeat())         # remembered waiter yields
        h.release(); h.release()               # double release safe
        self.assertFalse(h.held)

    def test_rapid_acquire_release_no_leak(self):
        port = free_port()
        a, b = GatewayLease(port=port), GatewayLease(port=port)
        for i in range(200):
            first, second = (a, b) if i % 2 == 0 else (b, a)
            self.assertTrue(first.acquire())
            self.assertFalse(second.acquire())
            first.release()
            self.assertTrue(second.acquire())
            second.release()
        self.assertTrue(a.acquire()); a.release()

    def test_nbt_aad_active_never_contends(self):
        port = free_port()
        state = {"active": True}
        c = SharedCollector(sim.SimTransport(), lease=GatewayLease(port=port),
                            nbt_aad_present=True,
                            nbt_aad_active=lambda: state["active"])
        with self.assertRaises(DiagnosticsBusy) as cm:
            c.full_scan()
        self.assertIn("NBT-AAD active", str(cm.exception))
        self.assertFalse(c.lease.held)         # never even acquired
        self.assertEqual(c.transport.log, [])
        # port was free the whole time: we chose not to contend
        probe = GatewayLease(port=port); self.assertTrue(probe.acquire())
        probe.release()
        state["active"] = False
        self.assertEqual(len(c.full_scan().results), 36)

class FairQueue(unittest.TestCase):
    def test_fifo_no_starvation_rapid_cycles(self):
        clock = FakeClock(); q = FairLeaseQueue(clock=clock)
        names = ["gauges", "codes", "warmup", "tools"]
        for _ in range(25):
            for n in names: q.enqueue(n)
            for n in names:
                self.assertTrue(q.try_grant(n), n)
                q.release(n)
        self.assertEqual(q.grants, {n: 25 for n in names})  # bounded wait
    def test_out_of_turn_refused_stale_ticket_expires(self):
        clock = FakeClock(); q = FairLeaseQueue(clock=clock, ticket_ttl_s=5)
        q.enqueue("first"); q.enqueue("second")
        self.assertFalse(q.try_grant("second"))     # FIFO head only
        clock.advance_ms(6000)                       # first goes stale
        q.enqueue("second")                          # waiter heartbeat refresh
        self.assertTrue(q.try_grant("second"))
    def test_holder_crash_and_nbt_aad_pause(self):
        q = FairLeaseQueue(clock=FakeClock())
        q.enqueue("a"); self.assertTrue(q.try_grant("a"))
        q.enqueue("b"); self.assertFalse(q.try_grant("b"))
        q.holder_crashed()
        q.set_nbt_aad_active(True)
        self.assertFalse(q.try_grant("b"))           # paused, not queued-fought
        q.set_nbt_aad_active(False)
        self.assertTrue(q.try_grant("b"))

def one(faults, addr=0x40, **kw):
    t = sim.FaultTransport(faults=faults)
    return ScanEngine(t, **kw).scan(mode="single", address=addr).results[0], t

class ScanFaultInjection(unittest.TestCase):
    def test_nrc_22_and_31_on_fault_read_and_tester_present(self):
        for nrc in (0x22, 0x31):
            r, _ = one({(0x40, 0x19): [("nrc", nrc)]})
            self.assertEqual(r.status, "refused"); self.assertIn(f"19 02 NRC {nrc:02X}", r.detail)
            r, _ = one({(0x40, 0x3E): [("nrc", nrc)]})
            self.assertEqual(r.status, "refused"); self.assertIn(f"{nrc:02X}", r.detail)
    def test_pending_then_final_and_pending_then_nrc(self):
        pend = ("raw", bytes([0x7F, 0x19, 0x78]))
        t = sim.FaultTransport(faults={(0x40, 0x19): [pend],
                                       (0x40, 0x78): [pend, pend]})
        r = ScanEngine(t).scan(mode="single", address=0x40).results[0]
        self.assertEqual(r.status, "faults")         # 0x78 x3 then answer
        # wire proof: 19 02 sent once, never resent during pending
        self.assertEqual([u for _, u in t.log].count(bytes([0x19, 0x02, 0x0C])), 1)
        t = sim.FaultTransport(faults={(0x40, 0x19): [pend],
                                       (0x40, 0x78): [("nrc", 0x22)]})
        r = ScanEngine(t).scan(mode="single", address=0x40).results[0]
        self.assertEqual(r.status, "refused"); self.assertIn("19 02 NRC 22", r.detail)
    def test_pending_then_silence_no_answer(self):
        pend = ("raw", bytes([0x7F, 0x19, 0x78]))
        t = sim.FaultTransport(faults={(0x40, 0x19): [pend],
                                       (0x40, 0x78): ["timeout"]})
        r = ScanEngine(t).scan(mode="single", address=0x40).results[0]
        # Presence proven by 3E: pending exhaustion is unresolved.
        self.assertEqual(r.status, "unresolved")
    def test_timeouts_retry_once_then_no_answer(self):
        r, t = one({(0x40, 0x3E): ["timeout", "timeout", "timeout"]})
        self.assertEqual(r.status, "no-answer"); self.assertEqual(r.attempts, 2)
        r, _ = one({(0x40, 0x3E): ["timeout"]})      # retry answers
        self.assertEqual(r.status, "faults")
    def test_truncated_and_corrupt_replies_refused_not_crash(self):
        for raw in (b"\x59\x02\x0c\x80\x44",        # truncated record
                    b"\x59\x02\xff\x80\x44\x15\x2f",# wrong mask echo
                    b"", b"\x99\x99", b"\x7f\x19",  # empty/garbage/short 7F
                    b"\x59\x02\x0c\x80\x44\x15"):   # missing status byte
            r, _ = one({(0x40, 0x19): [("raw", raw)]})
            self.assertEqual(r.status, "refused", raw.hex())
    def test_stale_duplicate_reply_dropped_bounded(self):
        r, _ = one({(0x40, 0x19): [("stale", b"\x7e\x00")]})
        self.assertEqual(r.status, "faults")         # duplicate 3E dropped
        self.assertEqual(r.dtcs, [("804415", 0x2F)])
        r, _ = one({(0x40, 0x19): [("stale", b"\x7e\x00")] * 5})
        self.assertEqual(r.status, "refused")        # bounded, no loop
    def test_gateway_reset_retry_and_full_scan_survives(self):
        r, _ = one({(0x40, 0x3E): ["reset"]})
        self.assertEqual(r.status, "faults")         # retry after reset
        t = sim.FaultTransport(faults={(0x40, 0x3E): ["reset", "reset"]})
        rep = ScanEngine(t).scan()                   # BDC down, rest scanned
        self.assertEqual(len(rep.results), 36)
        bdc = [x for x in rep.results if x.address == 0x40][0]
        self.assertEqual(bdc.status, "no-answer")
        self.assertTrue(any(x.status == "faults" for x in rep.results))
    def test_huge_and_duplicate_dtc_lists(self):
        r, _ = one({(0x40, 0x19): [("huge-dtc", 300)]})
        self.assertEqual(len(r.dtcs), 300)
        rep = scan.ScanReport([r])
        self.assertIn("+280 more", rep.render())     # render capped
        r, _ = one({(0x40, 0x19): [("huge-dtc", 2000)]})  # >4096B frame
        self.assertEqual(r.status, "refused"); self.assertIn("oversize", r.detail)
        ecus = sim.f90_fixture()
        ecus[0x40].dtcs = [("804415", 0x2F)] * 3
        r = ScanEngine(sim.SimTransport(ecus)).scan(
            mode="single", address=0x40).results[0]
        # Duplicate DTC records refuse (D17-07, same as snapshot
        # parser); never silently deduped.
        self.assertEqual(r.status, "refused")
        self.assertEqual(r.dtcs, [])
        self.assertIn("duplicate DTC", r.detail)
    def test_ident_faults_never_fail_scan(self):
        for fault in ([("nrc", 0x31)], ["timeout", "timeout"],
                      [("raw", b"\x62\xf1\x87" + b"X" * 5000)]):
            t = sim.FaultTransport(faults={(0x12, 0x22): fault * 4})
            r = ScanEngine(t, ident=True).scan(
                mode="single", address=0x12).results[0]
            self.assertEqual(r.status, "ok")
            self.assertTrue(all(len(v) <= 512 for v in r.ident.values()))

class TcpGatewayFaults(unittest.TestCase):
    def run_gateway(self, **kw):
        with sim.SimGatewayServer(**kw) as srv:
            t = HsfzTransport("127.0.0.1", srv.port).connect()
            try:
                rep = ScanEngine(t, timeout_s=0.5, retry_timeout_s=0.5).scan(
                    mode="single", address=0x40)
            finally:
                t.close()
        return rep.results[0], t
    def test_wrong_target_late_corrupt_garbage_frames_dropped(self):
        for kw in ({"inject_wrong_target": True}, {"inject_late": True},
                   {"inject_corrupt_ctrl": True},
                   {"inject_garbage_frame": True}):
            r, t = self.run_gateway(**kw)
            self.assertEqual(r.status, "faults", kw)
            self.assertEqual(r.dtcs, [("804415", 0x2F)])
    def test_duplicate_frame_does_not_poison_next_request(self):
        r, t = self.run_gateway(inject_duplicate=True)
        self.assertEqual(r.status, "faults")
        self.assertGreaterEqual(t.dropped_late, 1)
    def test_truncated_header_then_close_is_no_answer_not_hang(self):
        r, _ = self.run_gateway(truncate_then_close=True)
        self.assertEqual(r.status, "no-answer")

if __name__ == "__main__":
    unittest.main()
