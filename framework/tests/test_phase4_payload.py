import hashlib, json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from mdeck import cli, installer, payload
from mdeck.installer import Refusal

FIX = Path(__file__).parent.parent / "fixtures"

def staged(tmp, selection=None, **plan_kw):
    inventory = installer.inventory_from_json(FIX / "both-collisions.json")
    plan = installer.build_plan(
        inventory, "NBTevo_W20204I",
        selection or installer.DEFAULT_SELECTION + ("MDeckAirplay",),
        timestamp="P4", **plan_kw)
    payloads, meta = payload.stage_payloads(plan)
    root = Path(tmp) / "staging"
    manifest = installer.build_staging_tree(
        plan, root, payloads=payloads, payload_meta=meta)
    return plan, root, manifest

class PayloadPolicy(unittest.TestCase):
    def test_policy_covers_260_to_273_plus_excluded(self):
        policy = payload.payload_policy()
        staged_entries = [e for e in policy if e["staged"]]
        self.assertEqual([e["connector"] for e in staged_entries],
                         list(range(260, 274)))
        self.assertEqual(len({e["name"] for e in staged_entries}), 14)
        by_name = {e["name"]: e for e in policy}
        self.assertEqual(by_name["MDeckAirplay"]["kind"], "notice-only-gpl")
        self.assertEqual(by_name["NBT-AAD"]["kind"], "excluded-polyform")
        self.assertFalse(by_name["NBT-AAD"]["staged"])
        for e in staged_entries:
            if e["name"] != "MDeckAirplay":
                self.assertEqual(e["kind"], "placeholder-mit", e)
        self.assertEqual(cli.main(["payload-policy"]), 0)

    def test_staged_files_per_connector_no_binaries_no_zips(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan, root, manifest = staged(tmp)
            self.assertEqual(installer.verify_staging_tree(root), [])
            for name, connector in plan.add:
                folder = root / name
                names = sorted(p.name for p in folder.iterdir())
                if name == "MDeckAirplay":
                    self.assertEqual(names, ["MDeckAirplay.manifest",
                                             "MDeckAirplay.xml",
                                             "NOTICE-GPL.txt"])
                    self.assertIn("NO PAYLOAD STAGED",
                                  (folder / "NOTICE-GPL.txt").read_text())
                else:
                    self.assertEqual(names, [f"{name}.manifest",
                                             f"{name}.xml", "NOTICE.txt",
                                             "payload.txt"])
                    self.assertIn("MIT", (folder / "NOTICE.txt").read_text())
                    self.assertIn(f"connector {connector}",
                                  (folder / "payload.txt").read_text())
            for rel in manifest["files"]:
                self.assertFalse(rel.endswith((".zip", ".so", ".exe")),
                                 rel)
            self.assertEqual(
                [e["name"] for e in manifest["payload_policy"]],
                [n for n, _ in plan.add])

    def test_tune_and_updates_placeholder_only_when_selected(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan, root, manifest = staged(
                tmp, selection=("MDeckTune", "MDeckUpdates"),
                tune_vendor_confirmed=True)
            self.assertEqual(installer.verify_staging_tree(root), [])
            # Phase 9: tune slot staged write-capable, vendor
            # profile identified first, tier honest.
            self.assertIn("exactly one vendor profile",
                          (root / "MDeckTune" / "payload.txt").read_text())
            self.assertIn("signed-update",
                          (root / "MDeckUpdates" / "payload.txt").read_text())
            with self.assertRaises(Refusal):  # plan not in allocation
                bad = installer.Plan(train="NBTevo_W20204I",
                                     add=[("EvilApp", 999)])
                payload.stage_payloads(bad)

    def test_tamper_detection_payload_and_policy(self):
        def rehash(root, rel):
            mf = root / installer.STAGING_MANIFEST
            m = json.loads(mf.read_text())
            data = (root / rel).read_bytes()
            m["files"][rel] = {"sha256": hashlib.sha256(data).hexdigest(),
                               "size": len(data)}
            mf.write_text(json.dumps(m))
        cases = ("flip-payload", "flip-notice", "airplay-extra",
                 "airplay-rehashed-payload", "policy-flip-airplay",
                 "policy-add-nbt-aad", "policy-drop-entry",
                 "policy-connector-drift", "policy-malformed")
        for mode in cases:
            with self.subTest(mode=mode), \
                    tempfile.TemporaryDirectory() as tmp:
                plan, root, manifest = staged(tmp)
                mf = root / installer.STAGING_MANIFEST
                if mode == "flip-payload":
                    p = root / "MDeckCodes" / "payload.txt"
                    p.write_bytes(p.read_bytes() + b"x")
                elif mode == "flip-notice":
                    p = root / "MDeckTools" / "NOTICE.txt"
                    p.write_bytes(b"forged notice\n")
                elif mode == "airplay-extra":
                    (root / "MDeckAirplay" / "receiver.bin").write_bytes(b"x")
                elif mode == "airplay-rehashed-payload":
                    # Attacker stages a GPL payload AND fixes hashes +
                    # file table: notice-only rule must still catch it.
                    (root / "MDeckAirplay" / "payload.txt").write_bytes(b"gpl")
                    rehash(root, "MDeckAirplay/payload.txt")
                else:
                    m = json.loads(mf.read_text())
                    if mode == "policy-flip-airplay":
                        for e in m["payload_policy"]:
                            if e["name"] == "MDeckAirplay":
                                e["kind"] = "placeholder-mit"
                    elif mode == "policy-add-nbt-aad":
                        m["payload_policy"].append(
                            {"name": "NBT-AAD", "connector": None,
                             "kind": "placeholder-mit", "licence": "MIT",
                             "staged": True, "weight": 0})
                    elif mode == "policy-drop-entry":
                        m["payload_policy"] = m["payload_policy"][1:]
                    elif mode == "policy-connector-drift":
                        m["payload_policy"][0]["connector"] = 247
                    elif mode == "policy-malformed":
                        m["payload_policy"] = {"not": "a list"}
                    mf.write_text(json.dumps(m))
                problems = installer.verify_staging_tree(root)
                self.assertTrue(problems, mode)
                if mode.startswith(("policy", "airplay-rehashed")):
                    self.assertTrue(
                        any("policy" in p or "notice-only" in p
                            for p in problems), (mode, problems))

    def test_cli_stage_now_stages_payload_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = str(Path(tmp) / "staging")
            self.assertEqual(cli.main(
                ["stage", "--inventory", str(FIX / "both-collisions.json"),
                 "--staging", root, "--with-airplay"]), 0)
            self.assertEqual(cli.main(["verify-staging",
                                       "--staging", root]), 0)
            m = json.loads((Path(root) / "staging-manifest.json")
                           .read_text())
            self.assertIn("payload_policy", m)
            self.assertFalse((Path(root) / "MDeckAirplay"
                              / "payload.txt").exists())

if __name__ == "__main__":
    unittest.main()
