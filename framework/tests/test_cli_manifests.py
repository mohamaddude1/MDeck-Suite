import json, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from mdeck import cli, installer

FIX = Path(__file__).parent.parent / "fixtures"

class GeneratedManifests(unittest.TestCase):
    def test_all_apps_roundtrip(self):
        inventory = installer.inventory_from_dir(FIX / "generated")
        self.assertEqual(len(inventory), 14)
        self.assertEqual({p.connector for p in inventory},
                         set(range(260, 274)))
        self.assertTrue(all(p.kind == "mdeck" for p in inventory))
        # planning over own generated set = keep all default, add none
        plan = installer.build_plan(inventory, "NBTevo_W20204I")
        self.assertEqual(plan.add, [])
        self.assertEqual(len(plan.keep), len(installer.DEFAULT_SELECTION))

class Cli(unittest.TestCase):
    def test_allocation_and_scan_sim(self):
        self.assertEqual(cli.main(["allocation"]), 0)
        self.assertEqual(cli.main(["scan-sim", "--mode", "quick"]), 0)
        self.assertEqual(cli.main(["scan-sim", "--mode", "single",
                                   "--address", "0x5D"]), 0)
    def test_plan_refusals_exit_codes(self):
        self.assertEqual(cli.main(["plan", "--inventory",
                                   str(FIX / "clean-car.json")]), 0)
        self.assertEqual(cli.main(["plan", "--inventory",
                                   str(FIX / "clean-car.json"),
                                   "--train", "NBTevo_Y21432J"]), 1)
        self.assertEqual(cli.main(["plan", "--inventory",
                                   str(FIX / "foreign-present.json")]), 1)
        self.assertEqual(cli.main(["plan", "--inventory",
                                   str(FIX / "clean-car.json"),
                                   "--apply"]), 2)  # no car connection

if __name__ == "__main__":
    unittest.main()
