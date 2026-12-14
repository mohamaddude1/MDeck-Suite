"""Phase 5 security review: adversarial tests + regression tests for
bugs found in this pass (each marked PHASE5-FIX). Bigger fuzz seeds
than phase 4; deterministic; clean refusal/status only, no crashes,
no writes outside the synthetic tree, foreign byte-identical."""
import json
import os
import random
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mdeck import installer as I, lease, payload, scan  # noqa: E402
from mdeck.installer import Refusal  # noqa: E402


def staged(root, selection=("MDeckCodes", "MDeckAirplay")):
    plan = I.build_plan([], "NBTevo_W20204I", selection)
    payloads, meta = payload.stage_payloads(plan)
    I.build_staging_tree(plan, root, payloads=payloads, payload_meta=meta)
    return plan


class Phase5FixRegressions(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name)

    def tearDown(self):
        self.td.cleanup()

    def test_verify_symlinked_staging_root_refused(self):
        # PHASE5-FIX: verify alone returned [] through a symlink.
        staged(self.root / "real")
        os.symlink(self.root / "real", self.root / "link")
        self.assertEqual(I.verify_staging_tree(self.root / "real"), [])
        self.assertTrue(I.verify_staging_tree(self.root / "link"))

    def test_verify_extra_empty_directories(self):
        # PHASE5-FIX: extra empty dirs verified clean (files-only hash).
        staged(self.root / "s")
        (self.root / "s" / "Squatter").mkdir()
        self.assertTrue(any("extra unstaged directory" in p
                            for p in I.verify_staging_tree(self.root / "s")))
        (self.root / "s" / "Squatter").rmdir()
        (self.root / "s" / "MDeckCodes" / "empty").mkdir()
        self.assertTrue(I.verify_staging_tree(self.root / "s"))

    def test_snapshot_names_cannot_traverse_or_follow_symlink(self):
        # PHASE5-FIX: snapshot_tree(root, ["../outside"]) hashed outside.
        (self.root / "tree").mkdir()
        (self.root / "outside").mkdir()
        (self.root / "outside" / "secret").write_text("x")
        for bad in ("../outside", "/etc", "a/b", "..", "", "a\\b"):
            with self.assertRaises(Refusal, msg=bad):
                I.snapshot_tree(self.root / "tree", [bad])
        os.symlink(self.root / "outside", self.root / "tree" / "link")
        snap = I.snapshot_tree(self.root / "tree", ["link"])
        self.assertTrue(snap["link"].startswith("symlink:"))
        self.assertFalse(any("secret" in k for k in snap))
        snap = I.snapshot_tree(self.root / "tree")
        self.assertFalse(any("secret" in k for k in snap))

    def test_check_local_exact_var_refused(self):
        # PHASE5-FIX: "/var" slipped past the "/var/" prefix check.
        for path in ("/var", "/var/opt/hmi", "/opt/hmi", "/opt/hmi/x"):
            with self.assertRaises(Refusal, msg=path):
                I._check_local(path, self.root)

    def test_journal_tmp_hardlink_not_written_through(self):
        # PHASE5-FIX: journal tmp write truncated a planted hardlink.
        backup = self.root / "backup"
        backup.mkdir()
        victim = self.root / "victim.txt"
        victim.write_text("ORIGINAL")
        os.link(victim, backup / (I.JOURNAL_NAME + ".tmp"))
        I._write_journal(backup, {"phase": "publishing"})
        self.assertEqual(victim.read_text(), "ORIGINAL")
        self.assertEqual(I._read_journal(backup) if False else
                         json.loads((backup / I.JOURNAL_NAME)
                                    .read_text())["phase"], "publishing")
        # Planted symlink tmp likewise. (QA p5c2: unique temp name,
        # so the planted .tmp is left untouched, not unlinked.)
        (backup / (I.JOURNAL_NAME + ".tmp")).unlink()
        os.symlink(victim, backup / (I.JOURNAL_NAME + ".tmp"))
        I._write_journal(backup, {"phase": "published"})
        self.assertEqual(victim.read_text(), "ORIGINAL")

    def test_lease_broken_clock_never_holds(self):
        # PHASE5-FIX: NaN clock -> until=NaN -> heartbeat never yielded.
        port = 44931
        holder = lease.GatewayLease(port=port, clock=lambda: float("nan"))
        with self.assertRaises(ValueError):
            holder.acquire()
        self.assertFalse(holder.held)
        times = iter([1000.0, float("nan")])
        holder = lease.GatewayLease(port=port, clock=lambda: next(times),
                                    inbox="not-a-list")
        self.assertTrue(holder.acquire())
        try:
            self.assertTrue(holder.heartbeat())  # step aside, no crash
        finally:
            holder.release()


class AdversarialStagingJournal(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name)
        self.plugins = self.root / "Plugins"
        self.plugins.mkdir()
        self.backup = self.root / "backup"
        self.backup.mkdir()
        for name, conn in (("MTools", 247), ("NBT-AAD", 230)):
            d = self.plugins / name
            d.mkdir()
            (d / f"{name}.manifest").write_text(
                f"<plugin><name>{name}</name><config><dependencies>"
                f"<pluginAppConnector><id>{conn}</id>"
                "</pluginAppConnector></dependencies></config></plugin>")
            (d / "data.bin").write_bytes(name.encode() * 10)
        self.foreign = I.snapshot_tree(self.plugins, ["NBT-AAD"])

    def tearDown(self):
        self.td.cleanup()

    def _plan(self):
        inv = I.inventory_from_dir(self.plugins)
        return I.build_plan(inv, "NBTevo_W20204I",
                            ("MDeckTools", "MDeckCodes"))

    def test_crafted_journals_never_move_foreign(self):
        staging = self.root / "staging"
        staging.mkdir()
        base = {"phase": "publishing",
                "backup_dir": "MDeck-Backup-X", "retire": ["MTools"],
                "add": ["MDeckTools"], "retired_done": [],
                "published_done": []}
        mutations = [
            {"published_done": ["NBT-AAD"]},
            {"retired_done": ["NBT-AAD"], "retire": ["NBT-AAD"]},
            {"backup_dir": "../outside"},
            {"backup_dir": "MDeck-Backup-../x"},
            {"add": ["MDeckTools", "MDeckTools"]},
            {"retire": ["MTools"], "add": ["MTools"]},
            {"phase": "done"},
            {"retired_done": ["MTools", "MTools"]},
            {"add": [123]}, {"retire": "MTools"},
            {"backup_dir": None}, {"published_done": ["MDeckCodes"]},
        ]
        for mut in mutations:
            journal = dict(base, **mut)
            (self.backup / I.JOURNAL_NAME).write_text(json.dumps(journal))
            with self.assertRaises(Refusal, msg=str(mut)):
                I.recover_transaction(staging, self.plugins, self.backup)
            self.assertEqual(I.snapshot_tree(self.plugins, ["NBT-AAD"]),
                             self.foreign)
            self.assertTrue((self.plugins / "MTools").is_dir())

    def test_symlink_swaps_at_publish_refused(self):
        plan = self._plan()
        staging = self.root / "staging"
        payloads, meta = payload.stage_payloads(plan)
        I.build_staging_tree(plan, staging, payloads=payloads,
                             payload_meta=meta)
        # Replace a staged app folder with a symlink to foreign.
        import shutil
        shutil.rmtree(staging / "MDeckCodes")
        os.symlink(self.plugins / "NBT-AAD", staging / "MDeckCodes")
        with self.assertRaises(Refusal):
            I.publish_staging_local(plan, staging, self.plugins,
                                    self.backup)
        self.assertEqual(I.snapshot_tree(self.plugins, ["NBT-AAD"]),
                         self.foreign)
        self.assertTrue((self.plugins / "MTools").is_dir())

    def test_lock_symlink_and_stale_lock_refused(self):
        plan = self._plan()
        staging = self.root / "staging"
        payloads, meta = payload.stage_payloads(plan)
        I.build_staging_tree(plan, staging, payloads=payloads,
                             payload_meta=meta)
        os.symlink(self.root / "nowhere", self.backup / I.LOCK_NAME)
        with self.assertRaises(Refusal):
            I.publish_staging_local(plan, staging, self.plugins,
                                    self.backup)
        self.assertTrue((self.plugins / "MTools").is_dir())

    def test_payload_path_traversal_batch(self):
        plan = I.build_plan([], "NBTevo_W20204I", ("MDeckCodes",))
        bad_paths = ["../evil", "a/../../evil", "/abs", "a//b", "./a",
                     "a/", "a\\b", "C:evil", "a\x00b", "", ".", "..",
                     "MDeckCodes.manifest", "MDeckCodes.xml",
                     "sub/../../evil"]
        for i, rel in enumerate(bad_paths):
            with self.assertRaises(Refusal, msg=rel):
                I.build_staging_tree(
                    plan, self.root / f"s{i}",
                    payloads={"MDeckCodes": {rel: b"x"}})
            self.assertFalse((self.root / "evil").exists())


class FuzzBiggerSeeds(unittest.TestCase):
    def test_allowlist_fuzz_20000(self):
        rng = random.Random(20261215)
        allowed = {bytes.fromhex(h) for h in
                   ("3e00", "19020c", "1902ff", "1902af", "22f187",
                    "22f18c", "22f101", "22f197")}
        passed = 0
        for _ in range(20000):
            n = rng.randrange(0, 8)
            data = bytes(rng.randrange(256) for _ in range(n))
            try:
                scan.check_read_only(data)
                passed += 1
                self.assertIn(data, allowed)
            except scan.ReadOnlyViolation:
                self.assertNotIn(data, allowed)
        for data in allowed:
            scan.check_read_only(data)

    def test_hsfz_parser_fuzz_5000_streams(self):
        rng = random.Random(20261216)

        class FakeSock:
            def __init__(self, data):
                self.data, self.sent = data, []
            def settimeout(self, _):
                pass
            def recv(self, n):
                chunk, self.data = self.data[:n], self.data[n:]
                return chunk
            def sendall(self, data):
                self.sent.append(data)
            def close(self):
                pass

        outcomes = {"reply": 0, "timeout": 0}
        for trial in range(5000):
            frames = b""
            for _ in range(rng.randrange(0, 6)):
                length = rng.choice([0, 1, 2, 3, 5, 20, 4096, 4097,
                                     rng.randrange(0, 64)])
                ctrl = rng.choice([0, 1, 2, 0x12, 0x13, 0xFFFF])
                body = bytes(rng.randrange(256)
                             for _ in range(min(length, 64)))
                if rng.random() < 0.3 and len(body) >= 2:
                    body = bytes([0x12, 0xF4]) + body[2:]
                frames += struct.pack(">IH", length, ctrl) + body
                if length > len(body):
                    frames += b"\x00" * (length - len(body)) \
                        if length <= 4096 else b""
            t = scan.HsfzTransport("127.0.0.1", 6801)
            t.sock = FakeSock(frames)
            try:
                reply = t.exchange(0x12, b"\x19\x02\x0c", 0.5)
                self.assertIsInstance(reply, bytes)
                outcomes["reply"] += 1
            except scan.TransportTimeout:
                outcomes["timeout"] += 1
            # Whatever happened, only the read-only request (+ alive
            # acks) was ever sent; never a write service.
            for sent in t.sock.sent:
                body = sent[6:]
                if sent[4:6] == b"\x00\x01":
                    self.assertEqual(body, bytes([0xF4, 0x12, 0x19, 0x02,
                                                  0x0C]))
        self.assertGreater(outcomes["reply"], 0)
        self.assertGreater(outcomes["timeout"], 0)

    def test_manifest_and_journal_mutation_fuzz(self):
        rng = random.Random(20261217)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            staged(root / "s")
            manifest = json.loads(
                (root / "s" / I.STAGING_MANIFEST).read_text())
            for trial in range(1500):
                mutated = json.loads(json.dumps(manifest))
                key = rng.choice(list(mutated) + ["evil"])
                mutated[key] = rng.choice(
                    [None, 0, "x", [], {}, [1], {"a": 1}, True, -1,
                     10 ** 20, "MDeckAirplay"])
                (root / "s" / I.STAGING_MANIFEST).write_text(
                    json.dumps(mutated))
                problems = I.verify_staging_tree(root / "s")
                self.assertIsInstance(problems, list)
                self.assertTrue(all(isinstance(p, str) for p in problems))
            # Journal mutations: Refusal or a shape-valid journal only.
            backup = root / "backup"
            backup.mkdir()
            base = {"phase": "publishing", "backup_dir": "MDeck-Backup-X",
                    "retire": ["MTools"], "add": ["MDeckTools"],
                    "retired_done": [], "published_done": []}
            for trial in range(1500):
                mutated = json.loads(json.dumps(base))
                key = rng.choice(list(mutated) + ["evil"])
                mutated[key] = rng.choice(
                    [None, 0, "x", [], {}, ["NBT-AAD"], ["../x"], [None],
                     True, "published", ["MDeckTools"]])
                (backup / I.JOURNAL_NAME).write_text(json.dumps(mutated))
                try:
                    journal = I._read_journal(backup)
                    self.assertIn(journal["phase"],
                                  ("publishing", "published"))
                    self.assertNotIn("NBT-AAD",
                                     journal.get("published_done", []))
                except Refusal:
                    pass

    def test_inventory_manifest_fuzz(self):
        rng = random.Random(20261218)
        fragments = ["<plugin>", "</plugin>", "<name>X</name>",
                     "<name>MTools</name>", "<id>260</id>", "<id>abc</id>",
                     "<!DOCTYPE x>", "&#x41;", "<pluginAppConnector>",
                     "</pluginAppConnector>", "\x00", "9" * 5000,
                     "<name>../../evil</name>", "<x xmlns='urn:y'>"]
        for _ in range(2000):
            text = "".join(rng.choice(fragments)
                           for _ in range(rng.randrange(1, 8)))
            try:
                plugin = I.parse_manifest(text, "Folder")
                self.assertIn(plugin.kind, ("mdeck", "legacy-calgondd",
                                            "legacy-idrivedeck",
                                            "foreign"))
                if plugin.folder != plugin.name:
                    self.assertEqual(plugin.kind, "foreign")
            except Refusal:
                pass


if __name__ == "__main__":
    unittest.main()
