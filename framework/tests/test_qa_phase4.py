"""Independent QA phase 4 adversarial regressions.

Baseline (pre-phase-4): 251 tests OK, ci.sh exit 0, UI checker
13/13 touch + 30/30 contrast. Every test here failed against the
code as found (probe evidence in docs/qa-triple-check.md phase 4):
crafted-journal foreign moves, empty-staging OK, DescFile comment
smuggling, namespaced-manifest squatter invisibility, rollback
symlink deletion, partial staging trees, AirPlay notice-only holes
(policy deletion / default placeholder), demo traversal/keep-apps,
soak/payload/f90logic/scan type holes.
"""
import copy, hashlib, json, os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from mdeck import cli, demo, f90logic as F, installer as I, payload
from mdeck import registry, scan, soak
from mdeck.installer import Plan, Refusal

GATE = F.VehicleGate(t=100, park=True, speed_kmh=0,
                     ignition_on=True, engine_on=False)
FIX = Path(__file__).parent.parent / "fixtures"
QUIET = lambda *a: None


class JournalTrust(unittest.TestCase):
    def _tree(self, td):
        td = Path(td)
        plug, stage, back = td / "Plugins", td / "staging", td / "backup"
        for d in (plug, stage, back):
            d.mkdir()
        (plug / "NBT-AAD").mkdir()
        (plug / "NBT-AAD" / "keep.txt").write_text("x")
        return plug, stage, back

    def test_crafted_journal_cannot_move_foreign(self):
        with tempfile.TemporaryDirectory() as td:
            plug, stage, back = self._tree(td)
            (back / I.JOURNAL_NAME).write_text(json.dumps({
                "phase": "publishing", "backup_dir": "MDeck-Backup-T",
                "retire": [], "add": [], "retired_done": [],
                "published_done": ["NBT-AAD"]}))
            with self.assertRaises(Refusal):
                I.recover_transaction(stage, plug, back)
            self.assertTrue((plug / "NBT-AAD" / "keep.txt").exists())
            self.assertFalse((stage / "NBT-AAD").exists())

    def test_crafted_journal_retired_done_foreign_and_bad_backup(self):
        with tempfile.TemporaryDirectory() as td:
            plug, stage, back = self._tree(td)
            (back / "MDeck-Backup-T").mkdir()
            (back / "MDeck-Backup-T" / "ForeignThing").mkdir()
            for journal in (
                    {"phase": "published", "backup_dir": "MDeck-Backup-T",
                     "retire": [], "add": [],
                     "retired_done": ["ForeignThing"],
                     "published_done": []},
                    {"phase": "published", "backup_dir": "Plugins",
                     "retire": ["MTools"], "add": [],
                     "retired_done": ["MTools"], "published_done": []},
                    {"phase": "publishing", "backup_dir": "MDeck-Backup-T",
                     "retire": ["MTools", "MTools"], "add": [],
                     "retired_done": [], "published_done": []}):
                (back / I.JOURNAL_NAME).write_text(json.dumps(journal))
                with self.assertRaises(Refusal):
                    I.rollback_published(stage, plug, back)
            self.assertFalse((plug / "ForeignThing").exists())

    def test_recover_rollback_refuse_head_unit_staging(self):
        with tempfile.TemporaryDirectory() as td:
            plug, stage, back = self._tree(td)
            for fn in (I.recover_transaction, I.rollback_published):
                with self.assertRaises(Refusal):
                    fn("/var/evil-staging", plug, back)


class ManifestAmbiguity(unittest.TestCase):
    def test_namespaced_squatter_not_invisible(self):
        ns = ('<plugin xmlns="urn:x"><name>Foreign</name><config>'
              '<dependencies><pluginAppConnector><id>260</id>'
              '</pluginAppConnector></dependencies></config></plugin>')
        with self.assertRaises(Refusal):
            I.parse_manifest(ns, "Foreign")

    def test_multi_name_nameless_multi_connector_refused(self):
        for xml in (
                '<plugin><name>Foreign</name><name>MDeckGauges</name>'
                '</plugin>',
                '<plugin><config><dependencies><pluginAppConnector>'
                '<id>247</id></pluginAppConnector></dependencies>'
                '</config></plugin>',
                '<plugin><name>X</name><pluginAppConnector><id>1</id>'
                '</pluginAppConnector><pluginAppConnector/></plugin>',
                '<notplugin><name>X</name></notplugin>'):
            with self.assertRaises(Refusal, msg=xml):
                I.parse_manifest(xml, "X")


class StagingHardening(unittest.TestCase):
    def plan(self, sel=("MDeckGauges",)):
        return I.build_plan([], "NBTevo_W20204I", selection=sel)

    def test_empty_staging_not_ok(self):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / I.STAGING_MANIFEST).write_text(json.dumps(
                {"format": 1, "train": "NBTevo_W20204I",
                 "apps": [], "files": {}}))
            self.assertTrue(I.verify_staging_tree(td))
            self.assertEqual(cli.main(
                ["verify-staging", "--staging", td]), 1)

    def test_descfile_comment_smuggle_caught_after_rehash(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "st"
            I.build_staging_tree(self.plan(), root)
            desc = root / "MDeckGauges" / "MDeckGauges.xml"
            tampered = desc.read_text().replace(
                "<applicationWeight>273</applicationWeight>",
                "<applicationWeight>999</applicationWeight>"
                "<!-- <applicationWeight>273</applicationWeight> -->")
            desc.write_text(tampered)
            mf = json.loads((root / I.STAGING_MANIFEST).read_text())
            data = tampered.encode()
            mf["files"]["MDeckGauges/MDeckGauges.xml"] = {
                "sha256": hashlib.sha256(data).hexdigest(),
                "size": len(data)}
            (root / I.STAGING_MANIFEST).write_text(json.dumps(mf))
            self.assertTrue(any("DescFile" in p for p in
                                I.verify_staging_tree(root)))

    def test_bad_payload_leaves_no_partial_staging(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "st"
            plan = self.plan(("MDeckGauges", "MDeckCodes"))
            with self.assertRaises(Refusal):
                I.build_staging_tree(
                    plan, root,
                    payloads={"MDeckCodes": {"../evil": b"x"}})
            self.assertFalse(root.exists())  # retry not blocked

    def test_payload_path_and_plan_shape_refusals(self):
        cases = [
            (self.plan(), {"MDeckGauges": {r"..\..\evil.txt": b"x"}}),
            (self.plan(), {"MDeckGauges": {"a": b"x", "a/b": b"y"}}),
            (self.plan(), {"MDeckGauges": ["x"]}),
            (Plan(train="BOGUS", add=[("MDeckGauges", 260)]), None),
            (Plan(train="NBTevo_W20204I",
                  add=[("MDeckGauges", 260), ("MDeckGauges", 260)]), None),
            (Plan(train="NBTevo_W20204I", add=[]), None),
            (Plan(train="NBTevo_W20204I", add=[("EvilApp", 999)]), None),
        ]
        for plan, payloads in cases:
            with tempfile.TemporaryDirectory() as td:
                with self.assertRaises(Refusal):
                    I.build_staging_tree(plan, Path(td) / "st",
                                         payloads=payloads)
                self.assertFalse((Path(td) / "st").exists())

    def test_airplay_notice_only_unconditional(self):
        plan = self.plan(("MDeckGauges", "MDeckAirplay"))
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "st"
            payloads, meta = payload.stage_payloads(plan)
            I.build_staging_tree(plan, root, payloads=payloads,
                                 payload_meta=meta)
            # Delete the policy AND add a rehashed GPL payload.
            mf = json.loads((root / I.STAGING_MANIFEST).read_text())
            del mf["payload_policy"]
            (root / "MDeckAirplay" / "payload.txt").write_text("GPL?")
            mf["files"]["MDeckAirplay/payload.txt"] = {
                "sha256": hashlib.sha256(b"GPL?").hexdigest(), "size": 4}
            (root / I.STAGING_MANIFEST).write_text(json.dumps(mf))
            self.assertTrue(any("notice-only" in p for p in
                                I.verify_staging_tree(root)))
        with tempfile.TemporaryDirectory() as td:
            # Default staging (no payloads) must not give AirPlay a
            # payload.txt either.
            root = Path(td) / "st"
            I.build_staging_tree(plan, root)
            names = sorted(p.name for p in (root / "MDeckAirplay")
                           .iterdir())
            self.assertEqual(names, ["MDeckAirplay.manifest",
                                     "MDeckAirplay.xml",
                                     "NOTICE-GPL.txt"])
            self.assertEqual(I.verify_staging_tree(root), [])
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(Refusal):
                I.build_staging_tree(
                    plan, Path(td) / "st",
                    payloads={"MDeckAirplay": {"payload.txt": b"gpl"}})

    def test_rehashed_forged_notice_caught_with_policy(self):
        plan = self.plan()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "st"
            payloads, meta = payload.stage_payloads(plan)
            I.build_staging_tree(plan, root, payloads=payloads,
                                 payload_meta=meta)
            notice = root / "MDeckGauges" / "NOTICE.txt"
            notice.write_text("forged licence\n")
            mf = json.loads((root / I.STAGING_MANIFEST).read_text())
            data = notice.read_bytes()
            mf["files"]["MDeckGauges/NOTICE.txt"] = {
                "sha256": hashlib.sha256(data).hexdigest(),
                "size": len(data)}
            (root / I.STAGING_MANIFEST).write_text(json.dumps(mf))
            self.assertTrue(I.verify_staging_tree(root))

    def test_rollback_local_never_deletes_through_symlink(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            plug, back, victim = td / "Plugins", td / "backup", td / "v"
            for d in (plug, back, victim):
                d.mkdir()
            (victim / "MDeckGauges.manifest").write_text(
                I._apply_manifest_text("MDeckGauges", 260))
            os.symlink(victim, plug / "MDeckGauges")
            plan = Plan(train="NBTevo_W20204I",
                        add=[("MDeckGauges", 260)],
                        backup_dir="MDeck-Backup-T")
            I.rollback_local(plan, plug, back)
            self.assertTrue((victim / "MDeckGauges.manifest").exists())

    def test_build_plan_type_refusals(self):
        for kwargs in (dict(train=["NBTevo_W20204I"]),
                       dict(train="NBTevo_W20204I", timestamp=123),
                       dict(train="NBTevo_W20204I", selection=None),
                       dict(train="NBTevo_W20204I",
                            selection="MDeckGauges")):
            train = kwargs.pop("train")
            with self.assertRaises(Refusal):
                I.build_plan([], train, **kwargs)
        with self.assertRaises(Refusal):
            I.build_plan(None, "NBTevo_W20204I")


class PayloadDemoSoak(unittest.TestCase):
    def test_payload_meta_supersedes_and_keys_checked(self):
        plan = I.build_plan([], "NBTevo_W20204I",
                            selection=("MDeckGauges",))
        _, meta = payload.stage_payloads(plan)
        apps = [{"name": "MDeckGauges", "connector": 260, "weight": 273}]
        for mutate in (lambda m: m[0].update(supersedes=["NBT-AAD"]),
                       lambda m: m[0].update(extra="x")):
            m = copy.deepcopy(meta)
            mutate(m)
            self.assertTrue(payload.validate_payload_meta(m, apps))
        with self.assertRaises(Refusal):
            payload.stage_payloads(Plan(
                train="NBTevo_W20204I",
                add=[("MDeckGauges", 260), ("MDeckGauges", 260)]))

    def test_demo_traversal_workdir_file_keep_apps(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            inv = td / "inv.json"
            inv.write_text(json.dumps({"plugins": [
                {"folder": "../../evil", "name": "../../evil",
                 "connector": None}]}))
            with self.assertRaises(Refusal):
                demo.run_demo(inv, td / "work", log=QUIET)
            self.assertFalse((td.parent / "evil").exists())
            (td / "afile").write_text("x")
            with self.assertRaises(Refusal):
                demo.run_demo(FIX / "clean-car.json", td / "afile",
                              log=QUIET)
            inv.write_text(json.dumps({"plugins": [
                {"folder": "MDeckGauges", "name": "MDeckGauges",
                 "connector": 260},
                {"folder": "NBT-AAD", "name": "NBT-AAD",
                 "connector": None}]}))
            report = demo.run_demo(inv, td / "work2", log=QUIET)
            self.assertTrue(report["ok"])  # keep-apps car (was false-fail)

    def test_soak_argument_validation(self):
        for fn in (lambda: soak.tcp_scan_soak(0),
                   lambda: soak.tcp_scan_soak(-1),
                   lambda: soak.lease_contention_soak(threads=2.5,
                                                       attempts=2),
                   lambda: soak.lease_contention_soak(threads=2,
                                                       attempts=2,
                                                       port=99999),
                   lambda: soak.fair_queue_soak(collectors=0, rounds=2),
                   lambda: soak.fair_queue_soak(collectors=2, rounds=0)):
            with self.assertRaises(ValueError):
                fn()


class F90ScanRegistry(unittest.TestCase):
    def test_fault_status_validated(self):
        for dtcs in ([("804415", 999)], [("804415", "x")], "804415",
                     [("804415",)], [None]):
            with self.assertRaises(ValueError, msg=repr(dtcs)):
                F.fault_details(0x12, dtcs)

    def test_strobe_unhashable_and_bdc_session(self):
        s = F.StrobeGate()
        self.assertTrue(s.start(GATE, 100, confirm="strobe:start")[0])
        # No sessions open: BDC held outputs refused, nothing emitted.
        self.assertFalse(s.rear_indicator("left", True, GATE, 100)[0])
        s.open_session(F.FLM_LEFT, GATE, 100)
        ok, why, actions = s.front_indicator("left", True, GATE, 100)
        self.assertFalse(ok)          # mirror needs BDC session
        self.assertEqual(actions, [])  # no partial FLM action
        for fn in (lambda: s.front_indicator(["left"], True, GATE, 100),
                   lambda: s.rear_indicator(["left"], True, GATE, 100),
                   lambda: s.hold_output([1], 100, GATE, 100),
                   lambda: s.beam("left", ["low"], True, GATE, 100),
                   lambda: s.flm_whole_side(["left"], 50, GATE, 100)):
            ok, _, actions = fn()  # refusal, not TypeError crash
            self.assertFalse(ok)
            self.assertEqual(actions, [])
        self.assertFalse(s.open_session("x", GATE, 100)[0])

    def test_scanplan_float_address_not_accepted(self):
        p = F.ScanPlan(mode="single", address=0x12)
        p.start(True)
        self.assertFalse(p.accept_reply(0x12, 18.0))
        self.assertFalse(p.record(18.0, "ok"))
        self.assertTrue(p.record(0x12, "ok"))

    def test_pending_with_trailing_junk_is_malformed(self):
        class T:
            def __init__(self, replies):
                self.replies = list(replies)
            def exchange(self, ecu, uds, timeout_s):
                return self.replies.pop(0)
            def wait_reply(self, ecu, uds, timeout_s):
                return self.replies.pop(0)
        ecu = registry.BY_ADDR[0x12]
        r = scan.ScanEngine(T([b"\x7e\x00", b"\x7f\x19\x78\xff",
                               b"\x59\x02\x0c"])).scan_one(ecu)
        self.assertEqual(r.status, "refused")  # was ok via wait_reply

    def test_registry_faulty_malformed_previous(self):
        with self.assertRaises(ValueError):
            registry.select("faulty", previous="abc")
        with self.assertRaises(ValueError):
            registry.select("faulty", previous=[object()])


if __name__ == "__main__":
    unittest.main()
