"""Phase 7 RC rehearsal: versioned bundle + licence bundle complete,
install/rollback FROM the packaged bundle, refusal cases, bug
regressions from the phase-7 fuzz sweep (seed 20261215, 176,000
cases ad hoc; a scaled subset with seed 20261216 is pinned here so
CI stays fast -- counts in RELEASE-RC.md), native parity count.

Local/synthetic only: nothing on a car, no public push, --apply
refused, bundle UNSIGNED (hash-chain only, no authenticity claim).
"""
import copy
import hashlib
import io
import json
import os
import random
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

FW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FW))
sys.path.insert(0, str(FW / "release"))
from mdeck import installer, payload, scan, lease, registry  # noqa: E402
from mdeck import input as inp, f90logic, guardrails  # noqa: E402
from mdeck.installer import Refusal  # noqa: E402
from release_core import bundle  # noqa: E402
from release_core.rc_rehearsal import (run_rc_rehearsal,  # noqa: E402
                                       stage_from_bundle)
from release_core.cli import main as release_cli  # noqa: E402

TRAIN = "NBTevo_W20204I"
# RC pin: if the canonical bundle changes, RELEASE-RC.md must be
# regenerated in the same change (this test is the tripwire).
RC_SHA256 = "035f9a702671bafc1e2710173eb83c21d398561e67ff178c3cf21e242aea4f6a"  # Phase 15 INTEGRATION 15.0.0-rc1 (Team1 unbumped hash 04f37f3b... under 15.0.0-rc1 name)
RC_SIZE = 36930
RC_CHAIN_ROOT = "7dc9da59f3cf0c24a221fd275c1d5ce8711d989f5a861c469e546437cc646e25"
RC_FILES = 65  # + writeops-manifest.txt (Phase 9)


def build_rc(td):
    out = Path(td) / "mdeck-15.0.0-rc1.zip"
    return out, bundle.build_bundle(bundle.RC_VERSION, out)


class RcBundle(unittest.TestCase):
    def test_rc_version_and_pin(self):
        self.assertEqual(bundle.RC_VERSION, "15.0.0-rc1")
        with tempfile.TemporaryDirectory() as td:
            out, r = build_rc(td)
            self.assertEqual(r["sha256"], RC_SHA256)
            self.assertEqual(r["size"], RC_SIZE)
            self.assertEqual(r["chain_root"], RC_CHAIN_ROOT)
            self.assertEqual(len(r["files"]), RC_FILES)
            self.assertFalse(r["signed"])
            self.assertIsNone(r["signature"])
            self.assertEqual(bundle.verify_bundle(out), [])
            with zipfile.ZipFile(out) as z:
                manifest = json.loads(z.read("bundle-manifest.json"))
            self.assertEqual(manifest["version"], "15.0.0-rc1")
            self.assertEqual(manifest["staging_classes"],
                             {"A": 0, "B": 12, "C": 1, "D": 0, "E": 2})
            self.assertFalse(manifest["signed"])

    def test_reproducible_across_processes_hashseeds(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            hashes = []
            for seed in ("1", "42"):
                out = td / f"rc-{seed}.zip"
                env = dict(os.environ, PYTHONHASHSEED=seed)
                r = subprocess.run(
                    [sys.executable, "-m", "release_core.cli", "build",
                     "--out", str(out)],
                    cwd=FW / "release", env=env,
                    capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                hashes.append(hashlib.sha256(
                    out.read_bytes()).hexdigest())
            _, local = build_rc(td)
            self.assertEqual(hashes, [RC_SHA256, RC_SHA256])
            self.assertEqual(local["sha256"], RC_SHA256)

    def test_licence_bundle_complete(self):
        with tempfile.TemporaryDirectory() as td:
            out, _ = build_rc(td)
            with zipfile.ZipFile(out) as z:
                names = z.namelist()
                texts = {n: z.read(n).decode() for n in names
                         if n.startswith("licenses/")}
                notice = z.read("NOTICE.txt").decode()
            self.assertEqual(sorted(texts), sorted(bundle.LICENCE_FILES))
            self.assertIn("Copyright (c) 2026 CalgonDD",
                          texts["licenses/MIT-CalgonDD.txt"])
            self.assertIn("cauliflowermossgrape",
                          texts["licenses/MIT-CalgonDD.txt"])
            self.assertIn("Copyright (c) 2026 ID6 Apps contributors",
                          texts["licenses/MIT-iDriveDeck.txt"])
            self.assertIn("Copyright (c) 2026 DDS Performance",
                          texts["licenses/MIT-OwlDrive.txt"])
            for name in ("MIT-CalgonDD", "MIT-iDriveDeck",
                         "MIT-OwlDrive"):
                self.assertIn("Permission is hereby granted",
                              texts[f"licenses/{name}.txt"])
            self.assertIn("Copyright 2017 The Barlow Project Authors",
                          texts["licenses/OFL-Barlow.txt"])
            self.assertIn("SIL OPEN FONT LICENSE Version 1.1",
                          texts["licenses/OFL-Barlow.txt"])
            self.assertIn("EXCLUDED",
                          texts["licenses/NOTICE-GPL-AirPlay-excluded.txt"])
            self.assertIn("GPL-3.0",
                          texts["licenses/NOTICE-GPL-AirPlay-excluded.txt"])
            poly = texts["licenses/NOTICE-PolyForm-excluded.txt"]
            self.assertIn("Required Notice: Copyright (c) 2026 nanaisu",
                          poly)
            self.assertIn("PolyForm Noncommercial", poly)
            # No font, binary, GPL receiver or NBT-AAD payload ships.
            self.assertFalse([n for n in names if n.lower().endswith(
                (".ttf", ".otf", ".so", ".exe", ".dll", "-qnx"))])
            self.assertFalse([n for n in names
                              if "airplay-receiver" in n.lower()
                              or "nbt-aad" in n.lower()])
            self.assertIn("UNSIGNED", notice)
            self.assertIn("licenses/OFL-Barlow.txt", notice)

    def test_forged_licence_refused(self):
        with self.assertRaises(Refusal):
            bundle.bundle_files(bundle.RC_VERSION,
                                {"licenses/MIT-Evil.txt": b"MIT-ish"})
        with self.assertRaises(Refusal):
            bundle.bundle_files(bundle.RC_VERSION,
                                {"LICENSES/OFL-Barlow.txt": b"forged"})
        with tempfile.TemporaryDirectory() as td:
            out, _ = build_rc(td)
            with zipfile.ZipFile(out) as z:
                cont = {n: z.read(n) for n in z.namelist()}
            cont["licenses/MIT-CalgonDD.txt"] = b"MIT License\n\n(evil)\n"
            forged = Path(td) / "forged.zip"
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                for name in sorted(cont):
                    info = zipfile.ZipInfo(
                        name, date_time=(1980, 1, 1, 0, 0, 0))
                    info.create_system = 3
                    info.external_attr = 0o100644 << 16
                    info.compress_type = zipfile.ZIP_DEFLATED
                    z.writestr(info, cont[name], compresslevel=9)
            forged.write_bytes(buf.getvalue())
            self.assertTrue(bundle.verify_bundle(forged))


class RcRehearsal(unittest.TestCase):
    def test_install_rollback_from_bundle_both_collisions(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            out, _ = build_rc(td)
            report = run_rc_rehearsal(
                out, FW / "fixtures/both-collisions.json",
                td / "work", log=lambda *a: None)
            self.assertTrue(report["ok"])
            self.assertEqual(report["bundle_version"], "15.0.0-rc1")
            self.assertEqual(report["bundle_sha256"], RC_SHA256)
            self.assertFalse(report["signed"])
            self.assertEqual(report["plan"]["foreign"],
                             ["NBT-AAD", "NBTApps"])
            self.assertEqual(len(report["plan"]["add"]), 12)
            self.assertEqual(len(report["steps"]), 12)
            # Foreign folders still on the synthetic HU, MDeck gone
            # after final rollback.
            plugins = td / "work" / "Plugins"
            self.assertTrue((plugins / "NBT-AAD" / "sub"
                             / "foreign.bin").is_file())
            self.assertFalse((plugins / "MDeckGauges").exists())
            self.assertTrue((plugins / "MTools").is_dir())

    def test_crash_points_and_clean_car(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            out, _ = build_rc(td)
            for i, k in enumerate((0, 21, 32)):
                report = run_rc_rehearsal(
                    out, FW / "fixtures/both-collisions.json",
                    td / f"work{i}", crash_after=k,
                    log=lambda *a: None)
                self.assertTrue(report["ok"], k)
            report = run_rc_rehearsal(
                out, FW / "fixtures/clean-car.json", td / "clean",
                crash_after=0, log=lambda *a: None)
            self.assertTrue(report["ok"])

    def test_refusal_cases(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            out, _ = build_rc(td)
            # Tampered bundle: one flipped byte anywhere refuses.
            data = bytearray(out.read_bytes())
            data[100] ^= 0xFF
            bad = td / "bad.zip"
            bad.write_bytes(bytes(data))
            with self.assertRaises(Refusal):
                run_rc_rehearsal(bad,
                                 FW / "fixtures/both-collisions.json",
                                 td / "w1", log=lambda *a: None)
            self.assertFalse((td / "w1").exists())
            # Wrong train refuses at plan time.
            with self.assertRaises(Refusal):
                run_rc_rehearsal(out, FW / "fixtures/clean-car.json",
                                 td / "w2", train="NBTevo_Y21432J",
                                 log=lambda *a: None)
            # Foreign squatter on a new connector refuses named.
            with self.assertRaises(Refusal):
                run_rc_rehearsal(out,
                                 FW / "fixtures/foreign-present.json",
                                 td / "w3", log=lambda *a: None)
            # Non-empty workdir and head-unit path refuse.
            (td / "w4").mkdir()
            (td / "w4" / "junk").write_text("x")
            with self.assertRaises(Refusal):
                run_rc_rehearsal(out, FW / "fixtures/clean-car.json",
                                 td / "w4", log=lambda *a: None)
            with self.assertRaises(Refusal):
                run_rc_rehearsal(out, FW / "fixtures/clean-car.json",
                                 "/var/opt/hmi/data/ID5/rc",
                                 log=lambda *a: None)
            # Missing bundle / inventory refuse, no traceback.
            with self.assertRaises(Refusal):
                run_rc_rehearsal(td / "nope.zip",
                                 FW / "fixtures/clean-car.json",
                                 td / "w5", log=lambda *a: None)
            with self.assertRaises(Refusal):
                run_rc_rehearsal(out, td / "nope.json", td / "w6",
                                 log=lambda *a: None)
            # Crafted plan app outside allocation refuses staging.
            class FakePlan:
                train = TRAIN
                add = [("NBT-AAD", 999)]
            with self.assertRaises(Refusal):
                stage_from_bundle(out, td / "staging", FakePlan())
            # CLI: --apply refused exit 2 on every subcommand.
            for argv in (["build", "--out", str(td / "x.zip"),
                          "--apply"],
                         ["verify", "--bundle", str(out), "--apply"],
                         ["rehearse", "--bundle", str(out),
                          "--inventory",
                          str(FW / "fixtures/clean-car.json"),
                          "--workdir", str(td / "w7"), "--apply"]):
                self.assertEqual(release_cli(argv), 2, argv)

    def test_staged_bytes_come_from_bundle_not_source(self):
        # Mutating the source payload generator must not change what
        # stage_from_bundle extracts: bytes are the bundle's.
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            out, _ = build_rc(td)
            inv = installer.inventory_from_json(
                FW / "fixtures/both-collisions.json")
            plan = installer.build_plan(
                inv, TRAIN,
                installer.DEFAULT_SELECTION + ("MDeckAirplay",),
                timestamp="RC")
            staged = stage_from_bundle(out, td / "staging", plan)
            self.assertEqual(staged["staged_files"], 47)
            with zipfile.ZipFile(out) as z:
                for name in staged["staged_apps"]:
                    for arc in z.namelist():
                        if arc.startswith(name + "/"):
                            self.assertEqual(
                                (td / "staging" / arc).read_bytes(),
                                z.read(arc), arc)
            self.assertEqual(
                installer.verify_staging_tree(td / "staging"), [])


class Phase7Regressions(unittest.TestCase):
    def test_staging_verify_unhashable_app_name(self):
        # Phase-7 fuzz: apps[0].name=[] crashed verify with
        # TypeError (unhashable) instead of a problems list.
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            inv = installer.inventory_from_json(
                FW / "fixtures/both-collisions.json")
            plan = installer.build_plan(
                inv, TRAIN,
                installer.DEFAULT_SELECTION + ("MDeckAirplay",),
                timestamp="RC")
            payloads, meta = payload.stage_payloads(plan)
            staging = td / "staging"
            installer.build_staging_tree(
                plan, staging, payloads=payloads, payload_meta=meta)
            mf = staging / "staging-manifest.json"
            doc = json.loads(mf.read_text())
            doc["apps"][0]["name"] = []
            mf.write_text(json.dumps(doc))
            problems = installer.verify_staging_tree(staging)
            self.assertTrue(any("unknown staged app" in p
                                for p in problems))

    def test_bundle_verify_zip_version_and_header_flips(self):
        # Phase-7 fuzz: mutated central version raised
        # NotImplementedError out of verify; local-header, central
        # disk-field, EOCD-count and deflate-padding flips verified
        # clean. All must now be problems, never exceptions/clean.
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            out, _ = build_rc(td)
            orig = out.read_bytes()
            with zipfile.ZipFile(out) as z:
                first = z.infolist()[0]
                start_dir = z.start_dir
            spots = {
                "local version": 4,
                "local flags": 6,
                "deflate padding (last comp byte)":
                    first.header_offset + 30
                    + len(first.filename.encode())
                    + first.compress_size - 1,
                "central version-needed high byte": start_dir + 7,
                "central disk field": start_dir + 34,
                "central external low byte": start_dir + 38,
                "eocd entry count": len(orig) - 22 + 8,
                "eocd disk": len(orig) - 22 + 4,
            }
            for label, i in spots.items():
                data = bytearray(orig)
                data[i] ^= 0xFF
                bad = td / "bad.zip"
                bad.write_bytes(bytes(data))
                self.assertTrue(bundle.verify_bundle(bad), label)
            # Trailing junk / comment refuse too.
            bad = td / "bad.zip"
            bad.write_bytes(orig + b"junk")
            self.assertTrue(bundle.verify_bundle(bad))

    def test_native_vector_count_2843(self):
        lines = [l for l in (FW / "native/tests/vectors.txt")
                 .read_text().splitlines()
                 if l and not l.startswith("#")]
        self.assertEqual(len(lines), 2843)


class Phase7FuzzSubset(unittest.TestCase):
    """Seed 20261216. Scaled subset of the 176k-case seed-20261215
    sweep (RELEASE-RC.md); every count here exceeds the phase-6
    in-suite fuzz for its category."""

    def test_allowlist_30000(self):
        rng = random.Random(20261216)
        allowed = {bytes([0x3E, 0x00])} | {
            bytes([0x19, 0x02, m]) for m in (0x0C, 0xFF, 0xAF)} | {
            bytes([0x22]) + d for d in
            (b"\xf1\x87", b"\xf1\x8c", b"\xf1\x01", b"\xf1\x97")}
        for i in range(30000):
            if i % 3 == 0:
                data = bytearray(rng.choice(sorted(allowed)))
                for _ in range(rng.randrange(3)):
                    data[rng.randrange(len(data))] = rng.randrange(256)
                data = bytes(data) + bytes(
                    rng.randrange(256) for _ in range(rng.randrange(3)))
            else:
                data = bytes(rng.randrange(256)
                             for _ in range(rng.randrange(0, 8)))
            try:
                scan.check_read_only(data)
                self.assertIn(data, allowed)
            except scan.ReadOnlyViolation:
                self.assertNotIn(data, allowed)

    def test_manifest_inventory_4500(self):
        rng = random.Random(20261217)
        tmpl = ("<plugin><name>{}</name><config><dependencies>"
                "<pluginAppConnector><type>Etch</type><id>{}</id>"
                "</pluginAppConnector></dependencies></config>"
                "</plugin>")
        names = ["MBoost", "NBT-AAD", "Evil", "", "MDeckGauges",
                 "a/b", "..", "MTools"]
        conns = ["260", "243", "0", "-1", "999999999999999999999",
                 "0x10", " 260 ", "260.0", "", "+260", "0260",
                 "9" * 5000]
        for i in range(3000):
            t = tmpl.format(rng.choice(names), rng.choice(conns))
            if i % 4 == 0:
                t = list(t)
                for _ in range(rng.randrange(1, 6)):
                    t[rng.randrange(len(t))] = rng.choice("<>/=\"'ab 09")
                t = "".join(t)
            try:
                installer.parse_manifest(t, "X")
            except Refusal:
                pass
        base = json.loads(
            (FW / "fixtures/both-collisions.json").read_text())
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "inv.json"
            for i in range(1500):
                doc = copy.deepcopy(base)
                plugs = doc["plugins"]
                for _ in range(rng.randrange(1, 4)):
                    act = rng.randrange(5)
                    if act == 0:
                        rng.choice(plugs)["connector"] = rng.choice(
                            [None, "260", 260.0, True, -1, 10 ** 30,
                             [], {}])
                    elif act == 1:
                        rng.choice(plugs)["folder"] = rng.choice(
                            ["../evil", "", None, 123, "NBT-AAD",
                             "a/b"])
                    elif act == 2:
                        plugs.append(copy.deepcopy(rng.choice(plugs)))
                    elif act == 3 and plugs:
                        plugs.pop(rng.randrange(len(plugs)))
                    else:
                        rng.choice(plugs)["name"] = rng.choice(
                            [None, 123, "", "MDeckGauges", "Evil"])
                p.write_text(json.dumps(doc))
                try:
                    installer.inventory_from_json(p)
                except Refusal:
                    pass

    def test_hsfz_and_scan_replies_9000(self):
        rng = random.Random(20261218)

        class FakeSock:
            def __init__(self, data):
                self.data, self.sent = data, []

            def sendall(self, b):
                self.sent.append(bytes(b))

            def recv(self, k):
                out, self.data = self.data[:k], self.data[k:]
                return out

            def settimeout(self, t):
                pass

            def close(self):
                pass

        for i in range(6000):
            if i % 2 == 0:
                body = bytes(rng.randrange(256)
                             for _ in range(rng.randrange(0, 40)))
                data = (len(body).to_bytes(4, "big") + b"\x00\x01"
                        + body) * rng.randrange(1, 4)
            else:
                data = bytes(rng.randrange(256)
                             for _ in range(rng.randrange(0, 80)))
            t = scan.HsfzTransport("127.0.0.1", 1)
            t.sock = FakeSock(data)
            try:
                t.exchange(0x12, bytes([0x3E, 0x00]), 0.05)
            except scan.TransportTimeout:
                pass

        class ReplyTransport:
            def __init__(self, replies):
                self.replies = list(replies)

            def exchange(self, ecu, uds, budget=None):
                scan.check_read_only(uds)
                if self.replies:
                    r = self.replies.pop(0)
                    if r is None:
                        raise scan.TransportTimeout("x")
                    return r
                raise scan.TransportTimeout("x")

        ecus = [e for e in registry.ECUS
                if e.address in (0x12, 0x13, 0x5D, 0x40)]
        for i in range(3000):
            replies = []
            for _ in range(rng.randrange(0, 6)):
                kind = rng.randrange(5)
                if kind == 0:
                    replies.append(None)
                elif kind == 1:
                    replies.append(bytes(
                        [0x7F, rng.randrange(256),
                         rng.choice([0x78, 0x22, 0x31, 0x10])]))
                elif kind == 2:
                    replies.append(bytes(
                        rng.randrange(256)
                        for _ in range(rng.randrange(0, 30))))
                elif kind == 3:
                    replies.append(b"\x59\x02\x0c" + bytes(
                        rng.randrange(256)
                        for _ in range(rng.randrange(0, 60))))
                else:
                    replies.append(b"\x7e\x00")
            eng = scan.ScanEngine(ReplyTransport(replies),
                                  timeout_s=0.01, retry_timeout_s=0.01)
            r = eng.scan_one(rng.choice(ecus))
            self.assertIsInstance(r.status, str)

    def test_bundle_staging_journal_mutations_1650(self):
        rng = random.Random(20261219)
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            out, _ = build_rc(td)
            orig = out.read_bytes()
            bad = td / "bad.zip"
            for i in range(250):
                data = bytearray(orig)
                for _ in range(rng.randrange(1, 8)):
                    j = rng.randrange(len(data))
                    data[j] ^= rng.randrange(1, 256)
                bad.write_bytes(bytes(data))
                self.assertTrue(bundle.verify_bundle(bad))
            inv = installer.inventory_from_json(
                FW / "fixtures/both-collisions.json")
            plan = installer.build_plan(
                inv, TRAIN,
                installer.DEFAULT_SELECTION + ("MDeckAirplay",),
                timestamp="RC")
            payloads, meta = payload.stage_payloads(plan)
            staging = td / "staging"
            installer.build_staging_tree(
                plan, staging, payloads=payloads, payload_meta=meta)
            mf = staging / "staging-manifest.json"
            orig_mf = mf.read_text()
            for i in range(400):
                m = json.loads(orig_mf)
                for _ in range(rng.randrange(1, 4)):
                    act = rng.randrange(6)
                    if act == 0:
                        m[rng.choice(list(m))] = rng.choice(
                            [None, True, 999, "x", [], {}])
                    elif act == 1 and isinstance(m.get("apps"), list) \
                            and m["apps"]:
                        rng.choice(m["apps"])[
                            rng.choice(["name", "connector",
                                        "weight"])] = rng.choice(
                            [None, "MDeckAirplay", 271, 999, True,
                             []])
                    elif act == 2 and isinstance(m.get("files"), dict) \
                            and m["files"]:
                        k = rng.choice(list(m["files"]))
                        m["files"][k] = rng.choice(
                            [None, {"sha256": "0" * 64, "size": 1},
                             {"sha256": 1, "size": "x"}, {}])
                    elif act == 3 and isinstance(
                            m.get("payload_policy"), list) \
                            and m["payload_policy"]:
                        rng.choice(m["payload_policy"])["kind"] = \
                            rng.choice(["placeholder-mit",
                                        "notice-only-gpl", "evil",
                                        None, []])
                    elif act == 4:
                        m["extra"] = rng.randrange(100)
                    elif isinstance(m.get("files"), dict) \
                            and m["files"]:
                        del m["files"][rng.choice(list(m["files"]))]
                mf.write_text(json.dumps(m))
                self.assertIsInstance(
                    installer.verify_staging_tree(staging), list)
            mf.write_text(orig_mf)
            plugins = td / "Plugins"
            plugins.mkdir()
            backup = td / "backup"
            backup.mkdir()
            for i in range(1000):
                journal = {
                    "phase": rng.choice(
                        ["publishing", "published", "x", None, 123]),
                    "backup_dir": rng.choice(
                        ["MDeck-Backup-RC", "../evil", "", None, 123,
                         "a/b"]),
                    "retire": rng.choice(
                        [[], ["MTools"], ["NBT-AAD"], ["../evil"],
                         [123], None, "MTools"]),
                    "add": rng.choice(
                        [[], ["MDeckGauges"], ["NBT-AAD"], ["Evil"],
                         [None]]),
                    "retired_done": rng.choice(
                        [[], ["MTools"], ["NBT-AAD"]]),
                    "published_done": rng.choice(
                        [[], ["MDeckGauges"], ["NBT-AAD"]])}
                (backup / installer.JOURNAL_NAME).write_text(
                    json.dumps(journal))
                try:
                    installer.recover_transaction(staging, plugins,
                                                  backup)
                except Refusal:
                    pass
                for f in (backup / installer.JOURNAL_NAME,
                          backup / installer.LOCK_NAME):
                    f.unlink(missing_ok=True)

    def test_lease_queue_and_numeric_40000(self):
        rng = random.Random(20261220)
        clock = [0.0]
        q = lease.FairLeaseQueue(clock=lambda: clock[0])
        for i in range(30000):
            clock[0] = i * 0.001
            name = f"c{rng.randrange(20)}"
            act = rng.randrange(4)
            try:
                if act in (0, 2):
                    q.enqueue(name)
                elif act == 1:
                    q.release(name)
                else:
                    q.try_grant(name)
            except ValueError:
                pass
            self.assertTrue(q.holder is None
                            or isinstance(q.holder, str))
        vals = [0, 1, -1, 0.0, -0.0, float("nan"), float("inf"),
                -float("inf"), 1e308, -1e308, 1e-308, 10 ** 30,
                -(10 ** 30), True, False, None, "x", "12.4", [], {}]
        for i in range(10000):
            v, w = rng.choice(vals), rng.choice(vals)
            try:
                if not isinstance(v, (list, dict)):
                    guardrails.VoltageGuard().check(v, w, w)
                inp.classify_swipe(v, w, 100, 0)
                f90logic.VehicleGate(
                    t=0, park=True, speed_kmh=v).parked_speed0(w, 10)
            except (ValueError, Refusal, TypeError):
                pass


if __name__ == "__main__":
    unittest.main()
