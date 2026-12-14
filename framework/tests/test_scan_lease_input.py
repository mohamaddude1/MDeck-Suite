import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from mdeck import registry, scan, sim
from mdeck.lease import GatewayLease, LEASE_PORT, LEASE_MS, MIN_LEASE_MS
from mdeck.input import KeyRow, Key, action_block
from mdeck.scan import ScanEngine, ReadOnlyViolation, check_read_only

def engine(**kw): return ScanEngine(sim.SimTransport(), **kw)

class Registry(unittest.TestCase):
    def test_36_kafus_5d_twin_dme(self):
        self.assertEqual(len(registry.ECUS), 36)
        self.assertEqual(registry.BY_ADDR[0x5D].sgdb, "KAFASG11")
        self.assertNotIn(0x50, registry.BY_ADDR)
        self.assertEqual(registry.BY_ADDR[0x12].sgdb, "DME8FF_R")
        self.assertEqual(registry.BY_ADDR[0x13].sgdb, "DME8FF_L")
        self.assertEqual(len(registry.select("quick")), 17)
        self.assertEqual(len(registry.select("group", group="powertrain")), 6)

class Scan(unittest.TestCase):
    def test_full_scan_f90_pattern(self):
        rep = engine().scan()
        self.assertEqual(len(rep.results), 36)
        by = {r.address: r for r in rep.results}
        self.assertEqual(by[0x40].dtcs, [("804415", 0x2F)])   # BDC pattern
        self.assertEqual(by[0x63].dtcs, [("B7F8E5", 0x2F)])   # HU pattern
        self.assertEqual(by[0x53].status, "no-answer")         # silent
        self.assertEqual(by[0x59].status, "no-answer")
        self.assertEqual(by[0x37].status, "refused")           # NRC 31
        self.assertEqual(by[0x5D].status, "ok")                # KAFAS 0x5D, 0x78 extended
        self.assertEqual(by[0x12].status, "ok")                # twin DME separate
        self.assertEqual(by[0x13].status, "ok")                # flaky: retry worked
        self.assertGreaterEqual(by[0x13].attempts, 2)
        self.assertEqual(len(rep.by_status("faults")), 2)
    def test_kafus_wrong_address_50_silent(self):
        t = sim.SimTransport()
        with self.assertRaises(scan.TransportTimeout):
            t.exchange(0x50, b"\x3e\x00", 0.1)
        self.assertEqual(t.exchange(0x50, b"\x19\x02\x0c", 0.1),
                         bytes([0x7F, 0x19, 0x25]))
    def test_no_learned_skip_second_scan_asks_silent_again(self):
        t = sim.SimTransport(); e = ScanEngine(t)
        e.scan(); first = len(t.log)
        rep2 = e.scan()
        asked2 = {ecu for ecu, _ in t.log[first:]}
        self.assertIn(0x53, asked2); self.assertIn(0x59, asked2)
        self.assertEqual(len(rep2.results), 36)
    def test_sequential_order_and_read_only_wire(self):
        t = sim.SimTransport(); ScanEngine(t).scan()
        for ecu, uds in t.log:
            check_read_only(uds)  # raises if anything else was sent
        firsts = []
        for ecu, _ in t.log:
            if ecu not in firsts: firsts.append(ecu)
        self.assertEqual(firsts, [e.address for e in registry.ECUS])
    def test_read_only_allowlist(self):
        for ok in (b"\x3e\x00", b"\x19\x02\x0c", b"\x19\x02\xff", b"\x22\xf1\x87"):
            check_read_only(ok)
        for bad in (b"\x14\xff\xff\xff", b"\x10\x03", b"\x27\x01",
                    b"\x2e\xdb\xe1\x00", b"\x2f\x60\xfd\x03", b"\x31\x01\x30\x00",
                    b"\x22\x40\x00", b"\x19\x04\x00"):
            with self.assertRaises(ReadOnlyViolation):
                check_read_only(bad)
    def test_twin_dme_imbalance_reported_separately(self):
        ecus = sim.f90_fixture()
        ecus[0x12].dtcs = [("123456", 0x2F)]; ecus[0x13].dtcs = []
        ecus[0x13].flaky_timeouts = 0
        rep = ScanEngine(sim.SimTransport(ecus)).scan(mode="group", group="powertrain")
        by = {r.address: r for r in rep.results}
        self.assertEqual(by[0x12].status, "faults")
        self.assertEqual(by[0x13].status, "ok")
        self.assertIn("DME8FF_R", rep.render()); self.assertIn("DME8FF_L", rep.render())
    def test_selective_modes(self):
        self.assertEqual(len(engine().scan(mode="quick").results), 17)
        one = engine().scan(mode="single", address=0x5D)
        self.assertEqual([r.address for r in one.results], [0x5D])
        full = engine().scan()
        faulty = engine().scan(mode="faulty", previous=full.results)
        self.assertEqual({r.address for r in faulty.results},
                         {0x40, 0x63, 0x53, 0x59, 0x37})
    def test_cancel_partial_labelled(self):
        n = [0]
        def cancel():
            n[0] += 1; return n[0] > 5
        rep = engine().scan(cancel=cancel)
        self.assertTrue(rep.partial); self.assertEqual(len(rep.results), 5)
        self.assertIn("PARTIAL", rep.render())
    def test_ident_reads(self):
        rep = engine(ident=True).scan(mode="single", address=0x12)
        self.assertEqual(rep.results[0].ident["F197"], b"DME8FF_R".hex())
    def test_mask_validation(self):
        with self.assertRaises(ValueError):
            ScanEngine(sim.SimTransport(), mask=0x42)

class HsfzWire(unittest.TestCase):
    def test_tcp_gateway_roundtrip_late_and_alive(self):
        with sim.SimGatewayServer(inject_late=True, send_alive=True) as srv:
            t = scan.HsfzTransport("127.0.0.1", srv.port).connect()
            rep = ScanEngine(t, timeout_s=1.0, retry_timeout_s=1.0).scan(
                mode="group", group="body")
            t.close()
        by = {r.address: r for r in rep.results}
        self.assertEqual(by[0x40].dtcs, [("804415", 0x2F)])
        self.assertGreaterEqual(t.dropped_late, 1)  # stray DME reply dropped
    def test_explicit_host_required(self):
        with self.assertRaises(ValueError):
            scan.HsfzTransport("")

class Lease(unittest.TestCase):
    def test_constants_wire_compatible(self):
        self.assertEqual((LEASE_PORT, LEASE_MS, MIN_LEASE_MS), (42861, 500, 140))
    def test_contention_and_step_aside(self):
        a, b = GatewayLease(port=0), GatewayLease(port=0)
        # port 0 = ephemeral per-socket; use a real shared port instead:
        import socket as s
        probe = s.socket(s.AF_INET, s.SOCK_DGRAM); probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]; probe.close()
        a, b = GatewayLease(port=port, inbox=[]), GatewayLease(port=port)
        self.assertTrue(a.acquire())
        self.assertFalse(b.acquire())          # busy: nudges holder, no queue
        a.inbox.append(1)  # delivered 1-byte nudge (sandbox blocks UDP send)
        # holder inside minimum lease does not yield instantly...
        self.assertFalse(a.heartbeat())
        # ...but after min lease with a waiter pending it steps aside.
        import time; time.sleep(0.42)
        self.assertTrue(a.heartbeat())
        a.release()                            # NBT-AAD/other app step-aside
        self.assertTrue(b.acquire())
        b.release()
    def test_busy_context_manager(self):
        import socket as s
        probe = s.socket(s.AF_INET, s.SOCK_DGRAM); probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]; probe.close()
        a = GatewayLease(port=port); self.assertTrue(a.acquire())
        with self.assertRaises(RuntimeError):
            with GatewayLease(port=port):
                pass
        a.release()

class Input(unittest.TestCase):
    def row(self):
        return KeyRow(4, [Key("SCAN", 1), Key("GROUP", 2),
                          Key("SINGLE", 3), Key("BACK", 4)])
    def test_tap_focus_sync_and_activate(self):
        r = self.row(); r.validate()
        x, y, w, h = r.slot_rect(2)
        self.assertEqual(r.tap(x + w // 2, y + h // 2), 3)
        self.assertEqual(r.focus, 2)           # highlight follows touch
        self.assertEqual(r.press(), 3)         # controller agrees
    def test_controller_rotate_clamp_press(self):
        r = self.row()
        r.rotate(10); self.assertEqual(r.focus, 3)
        r.rotate(-10); self.assertEqual(r.focus, 0)
        self.assertEqual(r.press(), 1)
    def test_dead_zones_no_action(self):
        r = self.row()
        self.assertIsNone(r.tap(50, 510))      # BMW frame side
        self.assertIsNone(r.tap(1430, 510))    # beyond tap reach
        self.assertIsNone(r.tap(720, 200))     # drawn picture, no key
        self.assertEqual(r.focus, 0)
    def test_duplicate_action_ids_refused(self):
        with self.assertRaises(ValueError):
            KeyRow(2, [Key("A", 7), Key("B", 7)])
    def test_swipe_moves_focus(self):
        r = self.row(); r.swipe("left"); self.assertEqual(r.focus, 3)
        r.swipe("right"); self.assertEqual(r.focus, 0)
    def test_action_blocks_disjoint(self):
        blocks = [set(action_block(c)) for c in range(260, 274)]
        for i, b in enumerate(blocks):
            for other in blocks[i+1:]:
                self.assertFalse(b & other)
    def test_single_key_centred_reachable(self):
        r = KeyRow(1, [Key("OK", 1)]); r.validate()
        x, y, w, h = r.slot_rect(0)
        self.assertEqual(r.tap(x + 10, y + 10), 1)

if __name__ == "__main__":
    unittest.main()
