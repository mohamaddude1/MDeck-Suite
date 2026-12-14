import socket, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from mdeck import installer, registry, scan, sim
from mdeck.collector import SharedCollector, DiagnosticsBusy
from mdeck.installer import Plugin, build_plan, Refusal
from mdeck.lease import GatewayLease
from mdeck.scan import ScanEngine

def free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

class CollectorBusyStepAside(unittest.TestCase):
    def test_gateway_busy_scan_refused_not_queued(self):
        port = free_port()
        other = GatewayLease(port=port)          # legacy/NBT-AAD diagnostics
        self.assertTrue(other.acquire())
        c = SharedCollector(sim.SimTransport(), lease=GatewayLease(port=port),
                            nbt_aad_present=True)
        with self.assertRaises(DiagnosticsBusy):
            c.full_scan()
        other.release()
        rep = c.full_scan()                       # free now: scan proceeds
        self.assertEqual(len(rep.results), 36)
        self.assertEqual(c.transport_kind, "HSFZ-only")
    def test_step_aside_mid_scan_partial(self):
        c = SharedCollector(sim.SimTransport(), lease=GatewayLease(port=free_port()))
        orig = c.transport.exchange
        calls = [0]
        def counting(ecu, uds, t):
            calls[0] += 1
            if calls[0] == 6:
                c.step_aside()                    # reverse/PDC appears
            return orig(ecu, uds, t)
        c.transport.exchange = counting
        rep = c.full_scan()
        self.assertTrue(rep.partial)
        self.assertLess(len(rep.results), 36)
    def test_background_never_polls(self):
        c = SharedCollector(sim.SimTransport(), lease=GatewayLease(port=free_port()))
        c.step_aside()
        with self.assertRaises(DiagnosticsBusy):
            c.full_scan()
        self.assertEqual(c.transport.log, [])

class ScanEdgeCases(unittest.TestCase):
    def test_all_silent_gateway_down(self):
        ecus = {e.address: sim.SimEcu(silent=True) for e in registry.ECUS}
        rep = ScanEngine(sim.SimTransport(ecus)).scan()
        self.assertEqual(len(rep.by_status("no-answer")), 36)
    def test_pending_exhaustion_is_refusal_not_hang(self):
        # Phase 12 L1: presence/pending exhaustion is unresolved,
        # never no-answer/refused-as-absent; bounded, no hang.
        ecus = sim.f90_fixture(); ecus[0x40].pending = 99
        rep = ScanEngine(sim.SimTransport(ecus), max_pending=3).scan(
            mode="single", address=0x40)
        self.assertEqual(rep.results[0].status, "unresolved")
    def test_malformed_reply(self):
        class Bad(sim.SimTransport):
            def exchange(self, ecu, uds, t):
                if uds[:2] == b"\x19\x02":
                    return b"\x59\x02\x0c\x01\x02"   # truncated record
                return super().exchange(ecu, uds, t)
        rep = ScanEngine(Bad()).scan(mode="single", address=0x12)
        self.assertEqual(rep.results[0].status, "refused")
        self.assertIn("malformed", rep.results[0].detail)
    def test_many_dtcs_one_ecu(self):
        ecus = sim.f90_fixture()
        ecus[0x29].dtcs = [(f"{i:06X}", 0x2F) for i in range(20)]
        rep = ScanEngine(sim.SimTransport(ecus)).scan(mode="single", address=0x29)
        self.assertEqual(len(rep.results[0].dtcs), 20)  # no 8/16 cap (Owl cap rejected)

class InstallerEdgeCases(unittest.TestCase):
    def test_malformed_manifest_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "Broken"; d.mkdir()
            (d / "Broken.manifest").write_text("<plugin><name>Broken")
            with self.assertRaises(Exception):
                installer.inventory_from_dir(tmp)
    def test_empty_inventory(self):
        p = build_plan([], "NBTevo_W20204I")
        self.assertEqual(p.retire, []); self.assertTrue(p.add)
    def test_foreign_at_every_new_connector(self):
        for app in installer.APPS:
            inventory = [Plugin("Squatter", "Squatter", app.connector, "foreign")]
            with self.assertRaises(Refusal):
                build_plan(inventory, "NBTevo_W20204I", (app.name,),
                           tune_vendor_confirmed=True)
    def test_rollback_after_partial_apply_failure(self):
        # Failure injection: backup root is a file, apply must fail before
        # touching Plugins/ (backup dir creation is step 1).
        with tempfile.TemporaryDirectory() as tmp:
            plugins = Path(tmp) / "Plugins"; plugins.mkdir()
            (plugins / "MTools").mkdir()
            blocker = Path(tmp) / "blocker"; blocker.write_text("x")
            plan = build_plan([Plugin("MTools", "MTools", 247, "legacy-calgondd")],
                              "NBTevo_W20204I", timestamp="FAIL1")
            with self.assertRaises(OSError):
                installer.apply_plan_local(plan, plugins, blocker)
            self.assertTrue((plugins / "MTools").exists())  # untouched

if __name__ == "__main__":
    unittest.main()
