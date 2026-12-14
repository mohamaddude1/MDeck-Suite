import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from mdeck import cli, demo, installer
from mdeck.installer import Refusal

FIX = Path(__file__).parent.parent / "fixtures"
QUIET = lambda *a: None

class DemoEndToEnd(unittest.TestCase):
    def test_full_guided_sequence_both_collisions(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "demo"
            report = demo.run_demo(FIX / "both-collisions.json", work,
                                   log=QUIET)
            self.assertTrue(report["ok"])
            steps = [s["step"] for s in report["steps"]]
            self.assertEqual(steps, [
                "inventory", "plan", "dry-run", "stage+verify",
                "publish+verify", "rollback", "rollback-verify",
                "crash", "recover", "recover-verify",
                "republish+verify", "final-rollback", "final-verify"])
            self.assertEqual(report["foreign"], ["NBT-AAD", "NBTApps"])
            self.assertEqual(dict(report["plan"]["add"])["MDeckTools"], 266)
            self.assertEqual(dict(report["plan"]["add"])["MDeckAirplay"], 271)
            # Final state = exact pre-state: legacy back, no MDeck live,
            # staging intact and verifiable, no journal/lock left.
            live = installer.inventory_from_dir(work / "Plugins")
            self.assertFalse([p for p in live if p.kind == "mdeck"])
            self.assertEqual(installer.verify_staging_tree(work / "staging"),
                             [])
            self.assertFalse((work / "backup" / installer.JOURNAL_NAME)
                             .exists())
            self.assertFalse((work / "backup" / installer.LOCK_NAME).exists())

    def test_demo_each_fixture_and_crash_points(self):
        for fixture in ("clean-car.json", "calgondd-only.json",
                        "idrivedeck-only.json", "owl-present.json"):
            with self.subTest(fixture=fixture), \
                    tempfile.TemporaryDirectory() as tmp:
                report = demo.run_demo(FIX / fixture, Path(tmp) / "d",
                                       log=QUIET)
                self.assertTrue(report["ok"], fixture)
        for k in (0, 1, 21, 32):  # retire=21,total=33 for both-collisions
            with self.subTest(crash_after=k), \
                    tempfile.TemporaryDirectory() as tmp:
                report = demo.run_demo(FIX / "both-collisions.json",
                                       Path(tmp) / "d", crash_after=k,
                                       log=QUIET)
                self.assertTrue(report["ok"])
                self.assertEqual(report["crash_after"], k)

    def test_demo_no_airplay_and_manifest_dir_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = demo.run_demo(FIX / "both-collisions.json",
                                   Path(tmp) / "d", with_airplay=False,
                                   log=QUIET)
            self.assertNotIn("MDeckAirplay", dict(report["plan"]["add"]))
            self.assertEqual(len(report["plan"]["add"]), 11)

    def test_demo_refusals_leave_no_publish(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Foreign squatter on a needed connector: plan refuses named,
            # synthetic HU materialised but nothing staged/published.
            with self.assertRaises(Refusal):
                demo.run_demo(FIX / "foreign-present.json", root / "f",
                              log=QUIET)
            self.assertFalse((root / "f" / "staging").exists())
            live = installer.inventory_from_dir(root / "f" / "Plugins")
            self.assertFalse([p for p in live if p.kind == "mdeck"])
            # Non-empty workdir, missing inventory, bad crash point,
            # wrong train, head-unit path: all clean refusals.
            (root / "busy").mkdir(); (root / "busy" / "x").write_text("x")
            for kwargs in (
                    dict(inventory_path=FIX / "clean-car.json",
                         workdir=root / "busy"),
                    dict(inventory_path=root / "nope.json",
                         workdir=root / "a"),
                    dict(inventory_path=FIX / "clean-car.json",
                         workdir=root / "b", crash_after=999),
                    dict(inventory_path=FIX / "clean-car.json",
                         workdir=root / "c", crash_after=-1),
                    dict(inventory_path=FIX / "clean-car.json",
                         workdir=root / "e", train="NBTevo_Y21432J"),
                    dict(inventory_path=FIX / "clean-car.json",
                         workdir="/var/opt/hmi/data/ID5/demo")):
                with self.assertRaises(Refusal, msg=str(kwargs)):
                    demo.run_demo(log=QUIET, **kwargs)

    def test_cli_demo_e2e_alias_apply_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = str(Path(tmp) / "demo")
            self.assertEqual(cli.main(
                ["demo", "--inventory", str(FIX / "both-collisions.json"),
                 "--workdir", work]), 0)
            # Second run into the same (now non-empty) workdir refuses.
            self.assertEqual(cli.main(
                ["e2e", "--inventory", str(FIX / "both-collisions.json"),
                 "--workdir", work]), 1)
            self.assertEqual(cli.main(
                ["demo", "--workdir", str(Path(tmp) / "x"),
                 "--apply"]), 2)
            self.assertEqual(cli.main(
                ["demo", "--inventory", str(FIX / "foreign-present.json"),
                 "--workdir", str(Path(tmp) / "y")]), 1)

class CliErrorPaths(unittest.TestCase):
    """Real CLI branches previously uncovered (coverage push, phase 4)."""
    def test_plan_stage_missing_inventory_and_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = str(Path(tmp) / "nope.json")
            self.assertEqual(cli.main(["plan", "--inventory", missing]), 2)
            self.assertEqual(cli.main(
                ["stage", "--inventory", missing,
                 "--staging", str(Path(tmp) / "s")]), 2)
            self.assertEqual(cli.main(
                ["plan", "--inventory", str(FIX / "clean-car.json"),
                 "--json"]), 0)
            self.assertEqual(cli.main(
                ["plan", "--inventory", str(FIX / "clean-car.json"),
                 "--select", "MDeckCodes,MDeckTools",
                 "--with-airplay"]), 0)
            self.assertEqual(cli.main(
                ["verify-staging", "--staging", str(Path(tmp) / "no")]), 1)
            self.assertEqual(cli.main(
                ["scan-sim", "--mode", "single", "--address", "0x5D",
                 "--ident"]), 0)
            self.assertEqual(cli.main(
                ["scan-sim", "--mode", "group", "--group", "bogus"]), 2)

    def test_demo_symlink_workdir_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "target"; target.mkdir()
            link = Path(tmp) / "link"; link.symlink_to(target)
            with self.assertRaises(Refusal):
                demo.run_demo(FIX / "clean-car.json", link, log=QUIET)
            self.assertEqual(list(target.iterdir()), [])

if __name__ == "__main__":
    unittest.main()
