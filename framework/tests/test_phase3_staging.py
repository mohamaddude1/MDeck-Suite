import hashlib, json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from mdeck import cli, installer
from mdeck.installer import Refusal, SimulatedCrash

FIX = Path(__file__).parent.parent / "fixtures"

def make_hu(tmp):
    """Synthetic HU: Plugins/ from both-collisions inventory + foreign
    folders with nested binary content (NBT-AAD must stay byte-identical)."""
    root = Path(tmp)
    plugins, staging, backup = root/"Plugins", root/"staging", root/"backup"
    plugins.mkdir(); backup.mkdir()
    inventory = installer.inventory_from_json(FIX/"both-collisions.json")
    for p in inventory:
        d = plugins/p.folder; d.mkdir()
        cid = p.connector if p.connector is not None else 0
        (d/f"{p.folder}.manifest").write_text(
            f"<plugin><name>{p.name}</name><config><dependencies>"
            f"<pluginAppConnector><type>Etch</type><id>{cid}</id>"
            f"</pluginAppConnector></dependencies></config></plugin>")
        (d/"data.bin").write_bytes(bytes(range(256)) + p.folder.encode())
    aad = plugins/"NBT-AAD"
    (aad/"sub").mkdir(); (aad/"sub"/"aad.bin").write_bytes(b"\x00\xff"*500)
    plan = installer.build_plan(
        inventory, "NBTevo_W20204I",
        installer.DEFAULT_SELECTION + ("MDeckAirplay",), timestamp="P3")
    return plugins, staging, backup, plan

class StagingTree(unittest.TestCase):
    def test_staging_from_allocation_hashes_and_manifests(self):
        with tempfile.TemporaryDirectory() as tmp:
            plugins, staging, backup, plan = make_hu(tmp)
            m = installer.build_staging_tree(plan, staging)
            self.assertEqual(installer.verify_staging_tree(staging), [])
            self.assertEqual(len(m["apps"]), 12)
            self.assertEqual(len(m["files"]), 36)  # manifest+DescFile+payload
            for a in m["apps"]:
                app = installer.BY_NAME[a["name"]]
                self.assertEqual((a["connector"], a["weight"]),
                                 (app.connector, app.weight))
                p = installer.parse_manifest(
                    (staging/a["name"]/f"{a['name']}.manifest").read_text(),
                    a["name"])
                self.assertEqual(p.connector, app.connector)
            # sha256 manifest actually matches bytes on disk
            for rel, meta in m["files"].items():
                data = (staging/rel).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), meta["sha256"])
                self.assertEqual(len(data), meta["size"])

    def test_collision_renumbering_end_to_end_247_twice(self):
        with tempfile.TemporaryDirectory() as tmp:
            plugins, staging, backup, plan = make_hu(tmp)
            m = installer.build_staging_tree(plan, staging)
            staged = {a["name"]: a["connector"] for a in m["apps"]}
            # every 243-248 collision partner renumbered or dropped
            self.assertEqual(staged["MDeckStrobe"], 265)   # ex 243
            self.assertEqual(staged["MDeckSport"], 269)    # ex 244
            self.assertEqual(staged["MDeckSaveDiag"], 268) # ex 246
            self.assertEqual(staged["MDeckTools"], 266)    # ex 247
            self.assertEqual(staged["MDeckAirplay"], 271)  # ex 248
            self.assertTrue(all(260 <= c <= 274 for c in staged.values()))
            self.assertEqual(len(set(staged.values())), len(staged))
            retired = {p.folder for p in plan.retire}
            for both in ("MTools", "ID6FullDPFDeck",      # 247 twice
                         "MStrobe", "DeckAppearance",      # 243 twice
                         "SportDeck", "ID6FullSportDeck",  # 244/246
                         "SaveDiag", "Airplay",
                         "ID6FullDeckAppearance"):
                # DPFDeck is profile-excluded: left in place, not retired
                if both == "ID6FullDPFDeck":
                    self.assertIn(both, {p.folder for p in plan.not_touch})
                else:
                    self.assertIn(both, retired)
            installer.publish_staging_local(plan, staging, plugins, backup)
            live = installer.inventory_from_dir(plugins)
            conns = [p.connector for p in live if p.connector]
            # no live duplicate among MDeck + retired collision ids gone
            mdeck = [p.connector for p in live if p.kind == "mdeck"]
            self.assertEqual(len(mdeck), len(set(mdeck)))
            self.assertFalse({243, 246, 248} & set(mdeck))

    def test_tamper_detection_all_forms(self):
        for mode in ("flip", "delete", "extra", "rehashed-connector",
                     "corrupt-manifest", "weight"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                plugins, staging, backup, plan = make_hu(tmp)
                installer.build_staging_tree(plan, staging)
                target = staging/"MDeckTools"/"payload.txt"
                if mode == "flip":
                    b = bytearray(target.read_bytes()); b[0] ^= 1
                    target.write_bytes(bytes(b))
                elif mode == "delete":
                    target.unlink()
                elif mode == "extra":
                    (staging/"MDeckTools"/"evil.bin").write_bytes(b"x")
                elif mode == "corrupt-manifest":
                    (staging/"staging-manifest.json").write_text("{nope")
                elif mode == "weight":
                    d = staging/"MDeckTools"/"MDeckTools.xml"
                    d.write_text(d.read_text().replace(">267<", ">999<"))
                elif mode == "rehashed-connector":
                    # attacker edits connector AND recomputes hashes:
                    # allocation readback must still catch it
                    man = staging/"MDeckTools"/"MDeckTools.manifest"
                    man.write_text(man.read_text().replace("<id>266</id>",
                                                           "<id>247</id>"))
                    mf = staging/"staging-manifest.json"
                    m = json.loads(mf.read_text())
                    rel = "MDeckTools/MDeckTools.manifest"
                    data = man.read_bytes()
                    m["files"][rel] = {"sha256": hashlib.sha256(data).hexdigest(),
                                       "size": len(data)}
                    mf.write_text(json.dumps(m))
                problems = installer.verify_staging_tree(staging)
                self.assertTrue(problems, mode)
                before = installer.snapshot_tree(plugins)
                with self.assertRaises(Refusal):
                    installer.publish_staging_local(plan, staging, plugins, backup)
                self.assertEqual(installer.snapshot_tree(plugins), before)

    def test_custom_payload_and_path_escape_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            plugins, staging, backup, plan = make_hu(tmp)
            m = installer.build_staging_tree(
                plan, staging,
                payloads={"MDeckGauges": {"worker.bin": b"\x7fELF-fake",
                                          "res/a.txt": b"hi"}})
            self.assertEqual(installer.verify_staging_tree(staging), [])
            self.assertIn("MDeckGauges/worker.bin", m["files"])
        with tempfile.TemporaryDirectory() as tmp:
            plugins, staging, backup, plan = make_hu(tmp)
            with self.assertRaises(Refusal):
                installer.build_staging_tree(
                    plan, staging,
                    payloads={"MDeckGauges": {"../escape": b"x"}})
        with tempfile.TemporaryDirectory() as tmp:
            plugins, staging, backup, plan = make_hu(tmp)
            staging.mkdir(); (staging/"junk").write_text("x")
            with self.assertRaises(Refusal):  # non-empty staging root
                installer.build_staging_tree(plan, staging)
        with self.assertRaises(Refusal):      # head-unit path refused
            installer.build_staging_tree(plan, "/var/opt/hmi/data/staging")

class PublishRollbackCrash(unittest.TestCase):
    def test_publish_foreign_byte_identical_then_rollback_exact(self):
        with tempfile.TemporaryDirectory() as tmp:
            plugins, staging, backup, plan = make_hu(tmp)
            foreign = [p.folder for p in plan.not_touch]
            self.assertIn("NBT-AAD", foreign)
            before_all = installer.snapshot_tree(plugins)
            before_foreign = installer.snapshot_tree(plugins, foreign)
            installer.build_staging_tree(plan, staging)
            installer.publish_staging_local(plan, staging, plugins, backup)
            self.assertEqual(installer.snapshot_tree(plugins, foreign),
                             before_foreign)  # byte-identical proof
            for name, _ in plan.add:
                self.assertTrue((plugins/name/f"{name}.manifest").is_file())
            for p in plan.retire:
                self.assertFalse((plugins/p.folder).exists())
                self.assertTrue((backup/plan.backup_dir/p.folder).is_dir())
            self.assertEqual(installer.rollback_published(
                staging, plugins, backup), "rolled-back")
            self.assertEqual(installer.snapshot_tree(plugins), before_all)
            self.assertEqual(installer.verify_staging_tree(staging), [])
            self.assertEqual(installer.rollback_published(
                staging, plugins, backup), "nothing-to-rollback")

    def test_crash_mid_publish_recovery_every_point(self):
        # probe move count first
        with tempfile.TemporaryDirectory() as tmp:
            _, _, _, plan = make_hu(tmp)
            total = len(plan.retire) + len(plan.add)
        for k in (0, 1, 3, len(plan.retire), len(plan.retire) + 1, total - 1):
            with self.subTest(crash_after=k), \
                    tempfile.TemporaryDirectory() as tmp:
                plugins, staging, backup, plan = make_hu(tmp)
                before = installer.snapshot_tree(plugins)
                installer.build_staging_tree(plan, staging)
                with self.assertRaises(SimulatedCrash):
                    installer.publish_staging_local(
                        plan, staging, plugins, backup, crash_after=k)
                # lock+journal left behind; a fresh publish must refuse
                with self.assertRaises(Refusal):
                    installer.publish_staging_local(plan, staging, plugins, backup)
                self.assertEqual(installer.recover_transaction(
                    staging, plugins, backup), "recovered")
                self.assertEqual(installer.snapshot_tree(plugins), before)
                self.assertEqual(installer.verify_staging_tree(staging), [])
                self.assertEqual(installer.recover_transaction(
                    staging, plugins, backup), "nothing-to-recover")
                # and publish works cleanly after recovery
                installer.publish_staging_local(plan, staging, plugins, backup)

    def test_stale_lock_refused_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            plugins, staging, backup, plan = make_hu(tmp)
            installer.build_staging_tree(plan, staging)
            (backup/installer.LOCK_NAME).write_text("stale")
            with self.assertRaises(Refusal) as cm:
                installer.publish_staging_local(plan, staging, plugins, backup)
            self.assertIn("install lock", str(cm.exception))

class CliStage(unittest.TestCase):
    def test_stage_verify_tamper_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            staging = str(Path(tmp)/"staging")
            self.assertEqual(cli.main(
                ["stage", "--inventory", str(FIX/"both-collisions.json"),
                 "--staging", staging, "--with-airplay"]), 0)
            self.assertEqual(cli.main(
                ["verify-staging", "--staging", staging]), 0)
            p = Path(staging)/"MDeckCodes"/"payload.txt"
            p.write_bytes(p.read_bytes() + b"tamper")
            self.assertEqual(cli.main(
                ["verify-staging", "--staging", staging]), 1)
            self.assertEqual(cli.main(
                ["stage", "--inventory", str(FIX/"clean-car.json"),
                 "--staging", str(Path(tmp)/"s2"), "--apply"]), 2)
            self.assertEqual(cli.main(
                ["plan", "--inventory", str(FIX/"clean-car.json"),
                 "--apply"]), 2)  # real-HU apply still refused

class AdversarialJournal(unittest.TestCase):
    def test_recover_published_requires_rollback_not_undo(self):
        with tempfile.TemporaryDirectory() as tmp:
            plugins, staging, backup, plan = make_hu(tmp)
            installer.build_staging_tree(plan, staging)
            installer.publish_staging_local(plan, staging, plugins, backup)
            self.assertEqual(installer.recover_transaction(
                staging, plugins, backup), "published-rollback-required")
            self.assertTrue((plugins/"MDeckTools").is_dir())  # not undone
    def test_corrupt_journal_refuses_moves_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            plugins, staging, backup, plan = make_hu(tmp)
            before = installer.snapshot_tree(plugins)
            (backup/installer.JOURNAL_NAME).write_text("{corrupt")
            with self.assertRaises(Refusal):
                installer.recover_transaction(staging, plugins, backup)
            self.assertEqual(installer.snapshot_tree(plugins), before)
    def test_verify_missing_and_duplicate_connector_in_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(installer.verify_staging_tree(Path(tmp)/"nope"))
            plugins, staging, backup, plan = make_hu(tmp)
            installer.build_staging_tree(plan, staging)
            mf = staging/"staging-manifest.json"
            m = json.loads(mf.read_text())
            m["apps"].append(dict(m["apps"][0]))     # duplicate connector
            m["apps"].append({"name": "EvilApp", "connector": 999, "weight": 1})
            mf.write_text(json.dumps(m))
            problems = installer.verify_staging_tree(staging)
            self.assertTrue(any("duplicate" in p for p in problems))
            self.assertTrue(any("unknown staged app" in p for p in problems))

if __name__ == "__main__":
    unittest.main()
