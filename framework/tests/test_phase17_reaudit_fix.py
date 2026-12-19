"""Phase 17 re-audit fix: RD17-01..04 + RA17AB-01 host items.

PC only, simulated transports, no car.  Each test is the
re-audit probe (docs/phase17-reaudit-CD.md / -AB.md) or its
negation.  RD17-02/RD17-04 checker forms live in
design/src/check_ui.py self-tests; RA17AB-01 export exclusion
is verified by the export re-prepare audit (prepare.py lives
outside this tree).
"""
import socket
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mdeck import sim, workers as w, writeops  # noqa: E402
from mdeck.collector import DiagnosticsBusy, SharedCollector  # noqa: E402
from mdeck.f90logic import VehicleGate  # noqa: E402
from mdeck.lease import GatewayLease  # noqa: E402

NOW = 1000.0
GATE = VehicleGate(t=NOW, park=True, speed_kmh=0,
                   ignition_on=True, engine_on=False)
DSC_G11 = bytes.fromhex("62f1500f2100")
DSC_UNKNOWN = bytes.fromhex("62f1500f9999")
DSC_G30N = bytes.fromhex("62f1500f2850")


def collector(**kw):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return SharedCollector(sim.SimTransport(),
                           lease=GatewayLease(port=port), **kw)


class RD1701VerifyThenRestoreAdapter(unittest.TestCase):
    def verify_pending(self, identity, mode):
        xd = writeops.XDrive()
        if identity is not None:
            xd.identity_from_f150(identity)
        xd.capability(bytes([0x62, 0xDB, 0xE1, mode]))
        ok, _, acts = xd.set_mode(mode, GATE, NOW,
                                  confirm=f"xdrive:{mode}")
        self.assertTrue(ok)
        self.assertEqual([a.payload for a in acts],
                         [b"\x22\xdb\xe1"])   # status read only
        return xd

    def test_status_only_verify_then_restore_never_writes(self):
        for identity in (DSC_G11, DSC_UNKNOWN, None):
            for mode in (0, 1):
                xd = self.verify_pending(identity, mode)
                self.assertEqual(xd.restore(NOW), [],
                                 (identity, mode))
                # Verify state retained: read-back still judged,
                # and restore after it still refuses.
                ok, _ = xd.readback(
                    bytes([0x62, 0xDB, 0xE1, mode]), mode)
                self.assertTrue(ok)
                self.assertEqual(xd.restore(NOW), [])

    def test_verified_verify_then_restore_emits(self):
        for mode in (0, 1):
            xd = self.verify_pending(DSC_G30N, mode)
            acts = xd.restore(NOW)
            self.assertEqual([a.payload for a in acts],
                             [b"\x2e\xdb\xe1\x01"])
            self.assertTrue(acts[0].handback)

    def test_pending_write_restore_still_supersedes(self):
        xd = writeops.XDrive()
        xd.identity_from_f150(DSC_G30N)
        xd.capability(b"\x62\xdb\xe1\x01")
        ok, _, acts = xd.set_mode(0, GATE, NOW, confirm="xdrive:0")
        self.assertTrue(ok)
        self.assertEqual(acts[0].payload, b"\x2e\xdb\xe1\x00")
        # Write-sent pending, then write read-back pending:
        # restore supersedes ungated in both phases.
        self.assertEqual(xd.restore(NOW)[0].payload,
                         b"\x2e\xdb\xe1\x01")
        xd.write_reply(b"\x6e\xdb\xe1", 1)
        self.assertEqual(xd.restore(NOW)[0].payload,
                         b"\x2e\xdb\xe1\x01")

    def test_identity_while_pending_returns_stored(self):
        xd = writeops.XDrive()
        xd.identity_from_f150(DSC_G30N)
        xd.capability(b"\x62\xdb\xe1\x01")
        xd.set_mode(1, GATE, NOW, confirm="xdrive:1")
        returned = xd.identity_from_f150(DSC_G11)
        self.assertEqual(returned["sgbd"], "DSC_G30N")
        self.assertEqual(xd.identity["sgbd"], "DSC_G30N")


class RD1701VerifyThenRestoreCanonical(unittest.TestCase):
    def test_status_only_verify_then_restore_gates(self):
        for idx in (0x0F2100, 0x0F9999, None):
            for mode in (0, 1):
                xd = w.XDrive()
                st, state, acts, _ = xd.start(
                    mode, mode, 1, 0, 0, 1, dsc_index=idx)
                self.assertEqual((st, state), (w.OK, 3))
                self.assertEqual(acts[0].data, b"\x22\xdb\xe1")
                self.assertEqual(xd.wrote, 0)
                self.assertEqual(xd.restore_plan(), (w.GATE, []))
                self.assertEqual(xd.state, 3)   # verify retained
                st, state, _, _ = xd.reply(0, mode)
                self.assertEqual((st, state), (w.OK, 4))
                self.assertEqual(xd.restore_plan(), (w.GATE, []))

    def test_verified_and_pending_write_restore_emit(self):
        xd = w.XDrive()
        xd.start(1, 1, 1, 0, 0, 1, dsc_index=0x0F2850)
        st, acts = xd.restore_plan()
        self.assertEqual(st, w.OK)
        self.assertEqual(acts[0].data, b"\x2e\xdb\xe1\x01")
        self.assertTrue(acts[0].handback)
        xd = w.XDrive()
        xd.start(0, 1, 1, 0, 0, 1, dsc_index=0x0F2850)
        self.assertEqual(xd.wrote, 1)
        xd.reply(0, -1)               # write read-back pending
        st, acts = xd.restore_plan()
        self.assertEqual(st, w.OK)
        self.assertEqual(acts[0].data, b"\x2e\xdb\xe1\x01")


class RD1703ScanPlanState(unittest.TestCase):
    def test_refusal_keeps_last_real_plan(self):
        c = collector()
        rep = c.scan(mode="quick")
        prev = c.last_scan_plan
        self.assertIs(rep.plan, prev)
        self.assertEqual(prev.state, "complete")
        c.foreground = False
        with self.assertRaises(DiagnosticsBusy):
            c.scan(mode="quick")
        self.assertIs(c.last_scan_plan, prev)
        c.foreground = True
        c2 = collector(nbt_aad_active=True)
        with self.assertRaises(DiagnosticsBusy):
            c2.scan(mode="quick")
        self.assertIsNone(c2.last_scan_plan)
        c3 = collector()
        self.assertTrue(c3.lease.acquire())
        with self.assertRaises(DiagnosticsBusy):
            c3.scan(mode="quick")
        self.assertIsNone(c3.last_scan_plan)
        self.assertTrue(c3.lease.held)   # other's lease untouched
        c3.lease.release()

    def test_bad_engine_kwarg_before_lease_and_plan(self):
        c = collector()
        c.scan(mode="quick")
        prev = c.last_scan_plan
        for kw in ({"mask": 0x01}, {"mask": True},
                   {"timeout_s": -1}, {"bogus": 1}):
            with self.assertRaises((ValueError, TypeError)):
                c.scan(mode="quick", **kw)
            self.assertIs(c.last_scan_plan, prev)
            self.assertEqual(prev.state, "complete")
            self.assertFalse(c.lease.held)
            self.assertFalse(c._scanning)

    def test_exception_mid_scan_cancels_plan(self):
        c = collector()

        def boom(ecu, uds, timeout_s):
            raise KeyboardInterrupt
        c.transport.exchange = boom
        with self.assertRaises(KeyboardInterrupt):
            c.scan(mode="quick")
        self.assertEqual(c.last_scan_plan.state, "partial")
        self.assertIn("KeyboardInterrupt",
                      c.last_scan_plan.refusal)
        self.assertFalse(c.lease.held)
        self.assertFalse(c._scanning)


if __name__ == "__main__":
    unittest.main()
