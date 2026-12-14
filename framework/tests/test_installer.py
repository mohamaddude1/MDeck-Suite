import json, shutil, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from mdeck import installer
from mdeck.installer import Refusal, Plugin, build_plan

FIX = Path(__file__).parent.parent / "fixtures"
def inv(name): return installer.inventory_from_json(FIX / f"{name}.json")

class Allocation(unittest.TestCase):
    def test_unique_fresh_block(self):
        cs = [a.connector for a in installer.APPS]
        self.assertEqual(len(cs), len(set(cs)))
        self.assertTrue(all(260 <= c <= 273 for c in cs))
        self.assertNotIn(230, cs)  # NBT Tools territory
    def test_five_collisions_resolved(self):
        self.assertEqual([c[0] for c in installer.COLLISIONS],
                         [243, 244, 246, 247, 248])
        by = installer.BY_NAME
        self.assertEqual(by["MDeckStrobe"].connector, 265)   # ex MStrobe 243
        self.assertEqual(by["MDeckSport"].connector, 269)    # ex SportDeck 244
        self.assertEqual(by["MDeckSaveDiag"].connector, 268) # ex SaveDiag 246
        self.assertEqual(by["MDeckTools"].connector, 266)    # ex MTools 247
        self.assertEqual(by["MDeckAirplay"].connector, 271)  # ex Airplay 248
        # dropped clash partners are not in the merged set at all
        names = " ".join(by)
        for dropped in ("MHybrid", "DPF", "Appearance"):
            self.assertNotIn(dropped, names)
    def test_weights_clear_of_upstream(self):
        ws = [a.weight for a in installer.APPS]
        self.assertEqual(len(ws), len(set(ws)))
        self.assertTrue(all(w > 252 for w in ws))  # above fullscreen range
    def test_no_legacy_id_reused(self):
        legacy = {100,102,104,105,115,120,217,218,224,225,226,227,228,229,
                  231,232,233,234,235,236,237,238,239,240,241,242,243,244,
                  245,246,247,248,249,250,251,252}
        self.assertFalse(legacy & {a.connector for a in installer.APPS})

class Inventories(unittest.TestCase):
    def test_clean_car(self):
        p = build_plan(inv("clean-car"), "NBTevo_W20204I")
        self.assertEqual(len(p.add), len(installer.DEFAULT_SELECTION))
        self.assertEqual(p.retire, [])
        self.assertEqual([x.folder for x in p.not_touch], ["NBT-AAD"])
        self.assertTrue(any("NBT-AAD detected" in w for w in p.warnings))
    def test_calgondd_only_moe_like(self):
        p = build_plan(inv("calgondd-only"), "NBTevo_W20204I",
                       installer.DEFAULT_SELECTION + ("MDeckAirplay",))
        retired = {x.folder for x in p.retire}
        self.assertTrue({"MTools","MStrobe","SaveDiag","Airplay","MCodes",
                         "MBoost","MShift","MTemps","MLaunch","MService"} <= retired)
        self.assertIn("NBT-AAD", [x.folder for x in p.not_touch])
        self.assertTrue(all(x.kind != "foreign" for x in p.retire))
    def test_idrivedeck_only(self):
        p = build_plan(inv("idrivedeck-only"), "NBTevo_W20204I")
        retired = {x.folder for x in p.retire}
        self.assertTrue({"BoostDeck","SportDeck","DeckAppearance",
                         "ID6FullSportDeck"} <= retired)
        # QA 3B allocation: Updates=273 reserved, not default selection,
        # so ID6LibraryLab is left in place until Updates is selected.
        self.assertIn("ID6LibraryLab", [x.folder for x in p.not_touch])
        # profile-excluded left in place with warning, not retired
        self.assertIn("ID6FullDPFDeck", [x.folder for x in p.not_touch])
        self.assertIn("WiredCarPlay", [x.folder for x in p.not_touch])
        self.assertTrue(any("profile-excluded" in w for w in p.warnings))
    def test_both_with_all_collisions_incl_247_present(self):
        inventory = inv("both-collisions")
        holders247 = [x.folder for x in inventory if x.connector == 247]
        self.assertEqual(sorted(holders247), ["ID6FullDPFDeck", "MTools"])
        p = build_plan(inventory, "NBTevo_W20204I",
                       installer.DEFAULT_SELECTION + ("MDeckAirplay",))
        # renumbering means no refusal despite duplicate legacy connectors
        self.assertTrue(all(c >= 260 for _, c in p.add))
        self.assertTrue(all(x.kind != "foreign" for x in p.retire))
        self.assertIn("NBTApps", [x.folder for x in p.not_touch])
    def test_foreign_squatting_new_connector_refused_named(self):
        with self.assertRaises(Refusal) as cm:
            build_plan(inv("foreign-present"), "NBTevo_W20204I")
        self.assertIn("connector 261 is already used by SomeUnknownPlugin",
                      str(cm.exception))
    def test_owl_present_untouched(self):
        p = build_plan(inv("owl-present"), "NBTevo_W20204I")
        self.assertIn("HealthOwlFS", [x.folder for x in p.not_touch])
    def test_manifest_dir_parsing(self):
        inventory = installer.inventory_from_dir(FIX / "manifests")
        by = {x.folder: x for x in inventory}
        self.assertEqual(by["MTools"].connector, 247)
        self.assertEqual(by["MTools"].kind, "legacy-calgondd")
        self.assertEqual(by["NBT-AAD"].kind, "foreign")   # no manifest
        self.assertEqual(by["UnknownPlugin"].kind, "foreign")
        p = build_plan(inventory, "NBTevo_W20204I")
        self.assertIn("UnknownPlugin", [x.folder for x in p.not_touch])

class Gates(unittest.TestCase):
    def test_w20204_and_v20153_accepted(self):
        for train in ("NBTevo_W20204I", "NBTevo_V20153I"):
            build_plan(inv("clean-car"), train)
    def test_wrong_firmware_refused(self):
        for train in ("NBTevo_Y21432J", "NBTevo_T21424I", "NBTevo_X00000I", ""):
            with self.assertRaises(Refusal):
                build_plan(inv("clean-car"), train)
    def test_tune_gated(self):
        with self.assertRaises(Refusal):
            build_plan(inv("clean-car"), "NBTevo_W20204I",
                       installer.DEFAULT_SELECTION + ("MDeckTune",))
        build_plan(inv("clean-car"), "NBTevo_W20204I",
                   installer.DEFAULT_SELECTION + ("MDeckTune",),
                   tune_vendor_confirmed=True)
    def test_unknown_selection_refused(self):
        with self.assertRaises(Refusal):
            build_plan(inv("clean-car"), "NBTevo_W20204I", ("MDeckNope",))
    def test_resolution_warning(self):
        p = build_plan(inv("clean-car"), "NBTevo_W20204I", resolution="1280x480")
        self.assertTrue(any("1440x540" in w for w in p.warnings))
    def test_touch_coding_warnings(self):
        p = build_plan(inv("clean-car"), "NBTevo_W20204I", touch_coded=True)
        self.assertTrue(any("parked check" in w for w in p.warnings))
        p = build_plan(inv("clean-car"), "NBTevo_W20204I", touch_coded=False)
        self.assertTrue(any("controller" in w for w in p.warnings))
    def test_idempotent_replan(self):
        inventory = [Plugin(a.name, a.name, a.connector, "mdeck")
                     for a in installer.APPS if a.name in installer.DEFAULT_SELECTION]
        inventory.append(Plugin("NBT-AAD", "NBT-AAD", None, "foreign"))
        p = build_plan(inventory, "NBTevo_W20204I")
        self.assertEqual(p.add, [])
        self.assertEqual(len(p.keep), len(installer.DEFAULT_SELECTION))

class Transaction(unittest.TestCase):
    def _tree(self, tmp, names):
        plugins = Path(tmp) / "Plugins"; plugins.mkdir()
        for n in names:
            d = plugins / n; d.mkdir(); (d / "keep.txt").write_text(n)
        return plugins
    def test_apply_then_rollback_restores_exactly(self):
        with tempfile.TemporaryDirectory() as tmp:
            names = ["MTools","MStrobe","MCodes","NBT-AAD","UnknownPlugin"]
            plugins = self._tree(tmp, names)
            inventory = [Plugin("MTools","MTools",247,"legacy-calgondd"),
                         Plugin("MStrobe","MStrobe",243,"legacy-calgondd"),
                         Plugin("MCodes","MCodes",105,"legacy-calgondd"),
                         Plugin("NBT-AAD","NBT-AAD",None,"foreign"),
                         Plugin("UnknownPlugin","UnknownPlugin",299,"foreign")]
            plan = build_plan(inventory, "NBTevo_W20204I", timestamp="TEST1")
            backup = installer.apply_plan_local(plan, plugins, Path(tmp))
            self.assertTrue((backup / "MTools" / "keep.txt").exists())
            self.assertTrue((plugins / "MDeckTools" / "MDeckTools.manifest").exists())
            self.assertIn("<id>266</id>",
                          (plugins/"MDeckTools"/"MDeckTools.manifest").read_text())
            # foreign untouched throughout
            self.assertEqual((plugins/"NBT-AAD"/"keep.txt").read_text(), "NBT-AAD")
            installer.rollback_local(plan, plugins, Path(tmp))
            self.assertEqual(sorted(d.name for d in plugins.iterdir()), sorted(names))
            for n in names:
                self.assertEqual((plugins/n/"keep.txt").read_text(), n)
    def test_apply_refuses_head_unit_path(self):
        plan = build_plan(inv("clean-car"), "NBTevo_W20204I")
        with self.assertRaises(Refusal):
            installer.apply_plan_local(plan, "/var/opt/hmi/data/ID5/Plugins", "/tmp")

if __name__ == "__main__":
    unittest.main()
