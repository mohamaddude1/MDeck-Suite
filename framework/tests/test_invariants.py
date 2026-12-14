"""Seeded invariant sweeps: many synthetic inventories / sim cars."""
import random, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from mdeck import installer, registry, sim
from mdeck.installer import Plugin, build_plan, Refusal
from mdeck.scan import ScanEngine

class InventoryInvariants(unittest.TestCase):
    def test_random_inventories(self):
        rng = random.Random(20261213)
        legacy = sorted(installer.LEGACY_CALGONDD | installer.LEGACY_IDECK)
        for trial in range(300):
            inventory = []
            for name in rng.sample(legacy, rng.randint(0, 12)):
                inventory.append(Plugin(name, name, rng.choice(
                    [100,105,217,224,243,244,246,247,248,250]),
                    installer.classify(name, name)))
            for i in range(rng.randint(0, 4)):
                inventory.append(Plugin(f"Foreign{i}", f"Foreign{i}",
                                        rng.choice([None, 230, 299, 310]),
                                        "foreign"))
            selection = tuple(rng.sample(
                [a.name for a in installer.APPS if a.name != "MDeckTune"],
                rng.randint(1, 8)))
            plan = build_plan(inventory, "NBTevo_W20204I", selection)
            # invariants, every trial:
            self.assertTrue(all(p.kind != "foreign" for p in plan.retire))
            foreign = {p.folder for p in inventory if p.kind == "foreign"}
            self.assertTrue(foreign <= {p.folder for p in plan.not_touch})
            connectors = [c for _, c in plan.add]
            self.assertEqual(len(connectors), len(set(connectors)))
            self.assertTrue(all(260 <= c <= 273 for c in connectors))
            retired = {p.folder for p in plan.retire}
            self.assertFalse(retired & foreign)

class SimCarInvariants(unittest.TestCase):
    def test_random_cars(self):
        rng = random.Random(42)
        for trial in range(60):
            ecus = {}
            for e in registry.ECUS:
                kind = rng.choice(["ok", "ok", "faults", "silent", "refuse"])
                ecus[e.address] = sim.SimEcu(
                    dtcs=[("ABC123", 0x2F)] if kind == "faults" else [],
                    silent=kind == "silent",
                    refuse_nrc=0x31 if kind == "refuse" else None)
            rep = ScanEngine(sim.SimTransport(ecus)).scan()
            self.assertEqual(len(rep.results), 36)
            for r in rep.results:
                self.assertIn(r.status, ("ok", "faults", "no-answer", "refused"))
                if r.status == "faults":
                    self.assertTrue(r.dtcs)

if __name__ == "__main__":
    unittest.main()
