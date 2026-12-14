"""Phase 17 Fix3 logic: D17-01..07 host-fixable audit items.

PC only, simulated transports, no car.  Each test is the audit
probe (or its negation) from docs/phase17-audit-D-logic.md.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mdeck import f90logic, registry, scan, sim, workers as w, writeops  # noqa: E402
from mdeck.collector import DiagnosticsBusy, SharedCollector  # noqa: E402
from mdeck.f90logic import (BankBalanceMonitor, BankSample,  # noqa: E402
                            StrobeGate, VehicleGate)
from mdeck.lease import GatewayLease  # noqa: E402

NOW = 1000.0
GATE = VehicleGate(t=NOW, park=True, speed_kmh=0,
                   ignition_on=True, engine_on=False)
DSC_G11 = bytes.fromhex("62f1500f2100")
DSC_G30N = bytes.fromhex("62f1500f2850")


def collector(**kw):
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return SharedCollector(sim.SimTransport(),
                           lease=GatewayLease(port=port), **kw)


class D1701SelectiveScan(unittest.TestCase):
    def test_quick_group_single_leased_with_plan_bound(self):
        c = collector()
        rep = c.scan(mode="quick")
        self.assertEqual(len(rep.results), 17)
        self.assertIn(0x5D, [r.address for r in rep.results])
        self.assertIs(rep.plan, c.last_scan_plan)
        self.assertEqual(rep.plan.state, "complete")
        self.assertEqual(rep.plan.summary()["asked"], 17)
        self.assertFalse(c.lease.held)
        rep = c.scan(mode="group", group="chassis")
        self.assertEqual([r.address for r in rep.results],
                         [0x29, 0x30, 0x76])
        rep = c.scan(mode="single", address=0x5D)
        self.assertEqual([r.address for r in rep.results], [0x5D])
        self.assertEqual(rep.mode, "single")

    def test_faulty_rescan_from_report(self):
        c = collector()
        full = c.full_scan()
        self.assertEqual(len(full.results), 36)
        # Force a faulty previous set via report results.
        for r in full.results:
            r.status = "ok"
        full.results[0].status = "faults"      # 0x12
        full.results[1].status = "no-answer"   # 0x13
        rep = c.scan(mode="faulty", previous=full)
        self.assertEqual([r.address for r in rep.results],
                         [0x12, 0x13])
        rep = c.scan(mode="faulty", previous=full.results)
        self.assertEqual(len(rep.results), 2)

    def test_selective_refusals_same_discipline(self):
        c = collector()
        c.foreground = False
        with self.assertRaises(DiagnosticsBusy):
            c.scan(mode="quick")
        self.assertEqual(c.transport.log, [])
        c2 = collector(nbt_aad_active=True)
        with self.assertRaises(DiagnosticsBusy):
            c2.scan(mode="single", address=0x12)
        self.assertEqual(c2.transport.log, [])
        c3 = collector()
        self.assertTrue(c3.lease.acquire())
        with self.assertRaises(DiagnosticsBusy):
            c3.scan(mode="quick")
        self.assertTrue(c3.lease.held)   # other's lease untouched
        c3.lease.release()

    def test_bad_selection_takes_no_lease_and_explicit_refusal(self):
        c = collector()
        with self.assertRaises(ValueError):
            c.scan(mode="single", address=0x50)   # wrong KAFAS
        self.assertFalse(c.lease.held)
        self.assertEqual(c.transport.log, [])
        with self.assertRaises(TypeError):
            c.full_scan(mode="quick")
        with self.assertRaises(TypeError):
            c.scan(mode="quick", cancel=lambda: False)
        with self.assertRaises(ValueError):
            c.scan(mode="faulty", previous=[])

    def test_step_aside_mid_selective_scan_partial_plan(self):
        c = collector()
        orig = c.transport.exchange
        seen = []

        def exchange(ecu, uds, timeout_s):
            seen.append(ecu)
            if len(seen) >= 4:
                c.step_aside()
            return orig(ecu, uds, timeout_s)
        c.transport.exchange = exchange
        rep = c.scan(mode="quick")
        self.assertTrue(rep.partial)
        self.assertLess(len(rep.results), 17)
        self.assertEqual(rep.plan.state, "partial")
        self.assertTrue(rep.plan.summary()["partial"])
        self.assertFalse(c.lease.held)


class D1702XDriveIdentity(unittest.TestCase):
    def test_dsc_g11_status_only_write_refused(self):
        xd = writeops.XDrive()
        ident = xd.identity_from_f150(DSC_G11)
        self.assertEqual(ident["sgbd"], "DSC_G11")
        self.assertFalse(ident["verified_write"])
        self.assertEqual(xd.capability(b"\x62\xdb\xe1\x01"), 1)
        ok, why, acts = xd.set_mode(0, GATE, NOW, confirm="xdrive:0")
        self.assertFalse(ok)
        self.assertEqual(acts, [])
        self.assertIn("status-only", why)
        self.assertIn("0F2100", why)
        self.assertEqual(xd.restore(NOW), [])   # nothing pending
        # Status verify (mode == target) is a read: allowed.
        ok, _, acts = xd.set_mode(1, GATE, NOW, confirm="xdrive:1")
        self.assertTrue(ok)
        self.assertEqual(acts[0].payload, b"\x22\xdb\xe1")

    def test_no_identity_and_unknown_and_wrong_ecu_refused(self):
        for reply, ecu in ((None, 0x29),
                           (bytes.fromhex("62f1500f9999"), 0x29),
                           (DSC_G30N, 0x60),
                           (b"\x62\xf1\x50\x0f\x28", 0x29),
                           (b"\x7f\x22\x31", 0x29)):
            xd = writeops.XDrive()
            if reply is not None:
                xd.identity_from_f150(reply, ecu=ecu)
            xd.capability(b"\x62\xdb\xe1\x01")
            ok, why, acts = xd.set_mode(0, GATE, NOW,
                                        confirm="xdrive:0")
            self.assertFalse(ok, (reply, ecu))
            self.assertEqual(acts, [])

    def test_verified_identity_opens_write_and_restore(self):
        for idx in (0x0F1860, 0x0F2510, 0x0F2850):
            xd = writeops.XDrive()
            xd.identity_from_f150(
                b"\x62\xf1\x50" + idx.to_bytes(3, "big"))
            self.assertTrue(xd.write_allowed)
            xd.capability(b"\x62\xdb\xe1\x01")
            ok, _, acts = xd.set_mode(0, GATE, NOW,
                                      confirm="xdrive:0")
            self.assertTrue(ok, hex(idx))
            self.assertEqual(acts[0].payload, b"\x2e\xdb\xe1\x00")
            # Pending restore supersedes always.
            self.assertEqual(xd.restore(NOW)[0].payload,
                             b"\x2e\xdb\xe1\x01")

    def test_canonical_workers_gate(self):
        xd = w.XDrive()
        st, state, acts, _ = xd.start(0, 1, 1, 0, 0, 1,
                                      dsc_index=0x0F2100)
        self.assertEqual((st, state, acts), (w.GATE, 0, []))
        st, state, acts, _ = xd.start(0, 1, 1, 0, 0, 1)
        self.assertEqual(st, w.GATE)
        self.assertEqual(xd.restore_plan(), (w.GATE, []))
        st, state, acts, _ = xd.start(1, 1, 1, 0, 0, 1,
                                      dsc_index=0x0F2100)
        self.assertEqual(st, w.OK)        # verify read, status-only
        self.assertEqual(acts[0].data, b"\x22\xdb\xe1")
        # Status plan: identity first.
        st, acts = w.XDrive().status_plan()
        self.assertEqual([a.data for a in acts],
                         [b"\x22\xf1\x50", b"\x22\xdb\xe1",
                          b"\x22\xa1\x55"])


class D1703CbsTook(unittest.TestCase):
    def took(self, before, after):
        return w.cbs_reset_took(before, after)

    def test_already_100_is_not_took(self):
        item = (1, 1000, 0, 0, 3, 100, 0, 0)
        self.assertEqual(self.took(item, item), 0)
        self.assertEqual(self.took(
            (1, 1000, 0, 0, 31, 100, 0, 0),
            (1, 1000, 0, 0, 0, 100, 0, 0)), 0)   # count wrap
        self.assertEqual(self.took(
            (1, 1000, 0, 0, 3, 99, 0, 0),
            (1, 1000, 0, 0, 3, 100, 0, 0)), 1)   # avail rises
        self.assertEqual(self.took(
            (1, 1000, 0, 0, 3, 100, 0, 0),
            (1, 1000, 0, 0, 4, 100, 0, 0)), 1)   # count rises
        self.assertEqual(self.took(
            (1, 1000, 0, 0, 3, 100, 0, 0),
            (1, 2000, 0, 0, 3, 100, 0, 0)), 1)   # value rises


class D1704StrobeRefusal(unittest.TestCase):
    def strobe(self):
        s = StrobeGate()
        gate = VehicleGate(t=0, park=True, speed_kmh=0)
        self.assertTrue(s.start(gate, 0, confirm="strobe:start")[0])
        self.assertTrue(s.open_session(0x43, gate, 0)[0])
        return s, gate

    def test_refusal_clears_levels_next_compose_clean(self):
        s, gate = self.strobe()
        ok, _, acts = s.flm_element("left", "drl", 100, gate, 0)
        self.assertTrue(ok)
        s.record_refusal(0x43, 0x22, 1)
        self.assertNotIn(0x43, s.flm_active)
        gate2 = VehicleGate(t=1, park=True, speed_kmh=0)
        ok, _, acts = s.flm_element("left", "high", 100, gate2, 1)
        self.assertTrue(ok)
        frame = acts[0].payload
        levels = list(frame[5::2])
        self.assertEqual(levels[0], 0)     # DRL CH1 not re-emitted
        self.assertEqual(levels[9], 0)     # DRL CH10
        self.assertEqual(levels[4], 100)   # high CH5
        self.assertEqual(levels[6], 100)   # high CH7


class D1705Twin(unittest.TestCase):
    def test_implausible_gauge_unknown(self):
        m = BankBalanceMonitor()
        r = m.evaluate(
            BankSample(0x12, 0, -1000.0, 10000.0, 90.0),
            BankSample(0x13, 0, 200.0, 90.0, 90.0), 0)
        self.assertEqual(r.status, "unknown")
        self.assertIsNone(r.headline_kpa)
        self.assertIsNone(r.gauge_right_kpa)
        self.assertIsNone(r.delta_abs_kpa)
        self.assertIsNone(r.weaker_bank)
        self.assertIn("implausible", r.detail)

    def test_equal_banks_no_weaker(self):
        self.assertEqual(w.twin_boost(100000, 100000, 0, 0),
                         (0, 100000, 0, -1, 0))
        # Silent bank still named (status 1).
        self.assertEqual(w.twin_boost(100000, 100000, 0, 9999)[3],
                         0x13)
        m = BankBalanceMonitor()
        r = m.evaluate(BankSample(0x12, 0, 200.0, 90.0, 90.0),
                       BankSample(0x13, 0, 200.0, 90.0, 90.0), 0)
        self.assertIsNone(r.weaker_bank)
        self.assertEqual(r.delta_abs_kpa, 0.0)


class D1706CanonicalPacing(unittest.TestCase):
    def test_flm_step_requires_pacer_and_paces(self):
        args = (0x10, 100, 50, 1, 0, 0)
        kw = dict(confirm=1, session_mask=0x10)
        self.assertEqual(w.strobe_step(*args, **kw)[0], w.GATE)
        self.assertEqual(w.strobe_step(*args, now_ms=0,
                                       pacer=object(), **kw)[0],
                         w.GATE)
        pacer = w.FlmPacer()
        self.assertEqual(w.strobe_step(*args, now_ms=-1,
                                       pacer=pacer, **kw)[0],
                         w.INVALID)
        st, acts = w.strobe_step(*args, now_ms=1000, pacer=pacer,
                                 **kw)
        self.assertEqual(st, w.OK)
        self.assertEqual(len(acts), 1)
        # Immediate second toggle: paced, whole step refused.
        st, acts = w.strobe_step(0x30, 100, 50, 1, 0, 0,
                                 confirm=1, session_mask=0x30,
                                 now_ms=1100, pacer=pacer)
        self.assertEqual((st, acts), (w.GATE, []))
        st, _ = w.strobe_step(*args, now_ms=1250, pacer=pacer,
                              **kw)
        self.assertEqual(st, w.OK)
        # Dark step hand-back never paced, no pacer needed.
        st, acts = w.strobe_step(0x30, 0, 50, 1, 0, 0, confirm=1,
                                 session_mask=0x30)
        self.assertEqual(st, w.OK)
        self.assertTrue(all(a.handback for a in acts))
        # Non-FLM step needs no pacer.
        st, _ = w.strobe_step(0x0F, 100, 50, 1, 0, 0, confirm=1,
                              session_mask=0x0F)
        self.assertEqual(st, w.OK)


class D1707Lows(unittest.TestCase):
    def test_partial_off_not_running_hands_back_stop(self):
        s = StrobeGate()
        s._flm_levels[0x43][0] = 100    # DRL tracked, show idle
        s._flm_levels[0x43][4] = 100    # high tracked
        gate = VehicleGate(t=0, park=True, speed_kmh=0)
        ok, why, acts = s.flm_element("left", "drl", 0, gate, 0)
        self.assertTrue(ok)
        self.assertEqual(len(acts), 1)
        self.assertEqual(acts[0].payload, b"\x31\x02\x30\x00")
        self.assertTrue(acts[0].handback)
        self.assertIn("hand-back", why)

    def test_partial_off_running_paced_still_refuses(self):
        s = StrobeGate()
        gate = VehicleGate(t=0, park=True, speed_kmh=0)
        s.start(gate, 0, confirm="strobe:start")
        s.open_session(0x43, gate, 0)
        self.assertTrue(s.flm_element("left", "drl", 100, gate, 0)[0])
        self.assertTrue(s.flm_element(
            "left", "high", 100,
            VehicleGate(t=1, park=True, speed_kmh=0), 1)[0])
        # Immediate partial OFF inside pacing window: refusal
        # with wait, remaining levels not re-emitted ungated.
        ok, why, acts = s.flm_element(
            "left", "drl", 0,
            VehicleGate(t=1.1, park=True, speed_kmh=0), 1.1)
        self.assertFalse(ok)
        self.assertEqual(acts, [])
        self.assertIn("pacing", why)

    def test_duplicate_dtc_scan_and_snapshot_agree(self):
        ecus = sim.f90_fixture()
        ecus[0x40].dtcs = [("804415", 0x2F), ("804415", 0x2F)]
        r = scan.ScanEngine(sim.SimTransport(ecus)).scan(
            mode="single", address=0x40).results[0]
        self.assertEqual(r.status, "refused")
        self.assertIsNone(f90logic.parse_dtc_reply(
            0x40, bytes.fromhex("59020c8044152f8044152f")))
        self.assertEqual(f90logic.parse_dtc_reply(
            0x40, bytes.fromhex("59020c8044152f")),
            [("804415", 0x2F)])

    def test_registry_kafas_comment_current(self):
        text = Path(registry.__file__).read_text()
        self.assertNotIn("registry JSON says 0x50", text)
        self.assertEqual(registry.BY_ADDR[0x5D].sgdb, "KAFASG11")


if __name__ == "__main__":
    unittest.main()
