"""Phase 5: installer-core structured API + reproducible release."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

FW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FW))
sys.path.insert(0, str(FW / "installer-core"))
sys.path.insert(0, str(FW / "release"))

from installer_core import InstallerCore, SCREENS, screen_state  # noqa: E402
from installer_core import cli as core_cli  # noqa: E402
from release_core import build_bundle, verify_bundle  # noqa: E402
from release_core import cli as release_cli  # noqa: E402
from mdeck import demo, installer  # noqa: E402
from mdeck.installer import Refusal  # noqa: E402


class InstallerCoreTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name)
        self.events = []
        self.core = InstallerCore(on_event=self.events.append)

    def tearDown(self):
        self.td.cleanup()

    def _synthetic(self):
        inv = installer.inventory_from_json(
            FW / "fixtures" / "both-collisions.json")
        plugins = self.root / "Plugins"
        demo.materialise_hu(inv, plugins)
        return plugins

    def test_full_session_structured_and_screen_bound(self):
        plugins = self._synthetic()
        foreign = installer.snapshot_tree(plugins, ["NBT-AAD"]) \
            if (plugins / "NBT-AAD").exists() else None
        r = self.core.load_inventory(FW / "fixtures" /
                                     "both-collisions.json")
        self.assertTrue(r.ok, r.summary)
        self.assertEqual(screen_state(r)["screen"],
                         "14-installer-inventory")
        json.dumps(r.to_dict())  # GUI-bindable: pure data
        r = self.core.make_plan(with_airplay=True)
        self.assertTrue(r.ok, r.summary)
        self.assertEqual(r.data["counts"]["add"], 12)
        self.assertEqual(screen_state(r)["screen"], "15-installer-dryrun")
        backup = self.core.backup_preview(plugins)
        self.assertTrue(backup.ok)
        self.assertIsNotNone(backup.data["total_bytes"])
        self.assertGreater(backup.data["total_bytes"], 0)
        self.assertEqual(self.core.backup_preview().data["total_bytes"],
                         None)  # never invented without a tree
        staging = self.root / "staging"
        r = self.core.stage(staging)
        self.assertTrue(r.ok, r.summary)
        self.assertEqual(screen_state(r)["screen"],
                         "17-installer-progress")
        r = self.core.verify()
        self.assertTrue(r.ok, r.summary)
        self.assertEqual(screen_state(r)["screen"], "18-installer-verify")
        backup_root = self.root / "backup"
        backup_root.mkdir()
        r = self.core.publish_local(staging, plugins, backup_root)
        self.assertTrue(r.ok, r.summary)
        self.assertTrue((plugins / "MDeckCodes").is_dir())
        self.assertTrue((plugins / "MDeckAirplay" / "NOTICE-GPL.txt")
                        .is_file())
        self.assertFalse((plugins / "MDeckAirplay" / "payload.txt")
                         .exists())
        if foreign is not None:
            self.assertEqual(installer.snapshot_tree(plugins, ["NBT-AAD"]),
                             foreign)
        r = self.core.rollback()
        self.assertTrue(r.ok, r.summary)
        self.assertEqual(r.data["outcome"], "rolled-back")
        self.assertEqual(screen_state(r)["screen"],
                         "19-installer-rollback")
        self.assertFalse((plugins / "MDeckCodes").exists())
        self.assertTrue(self.events)

    def test_out_of_order_and_apply_refused(self):
        self.assertFalse(self.core.make_plan().ok)
        self.assertFalse(self.core.stage(self.root / "s").ok)
        r = self.core.apply_to_car()
        self.assertFalse(r.ok)
        self.assertEqual(r.code, "apply-refused")
        self.assertEqual(core_cli.main(["plan", "--inventory", "x",
                                        "--apply"]), 2)
        self.assertEqual(release_cli.main(["build", "--version", "1.0.0",
                                           "--out", "x", "--apply"]), 2)

    def test_gate_screen(self):
        r = self.core.gate()
        self.assertTrue(r.ok, r.summary)
        checks = {c["gate"]: c for c in r.data["checks"]}
        self.assertFalse(checks["apply-to-car"]["ok"])
        self.assertFalse(checks["qnx-payload"]["ok"])
        self.assertIn("A=0 B=12 C=1 E=2 (273 ABSENT)", checks["qnx-payload"]["detail"])
        self.assertFalse(self.core.gate(train="NBTevo_Y21432J").ok)
        self.assertFalse(self.core.gate(
            selection=("MDeckTune",)).ok)
        self.assertEqual(screen_state(r)["screen"], "20-installer-gate")
        self.assertEqual(set(SCREENS.values()), {
            "14-installer-inventory", "15-installer-dryrun",
            "16-installer-backup", "17-installer-progress",
            "18-installer-verify", "19-installer-rollback",
            "20-installer-gate"})

    def test_cli_json_and_refusals(self):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = core_cli.main(["plan", "--inventory",
                                str(FW / "fixtures" / "clean-car.json"),
                                "--json"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["step"], "plan")
        self.assertEqual(data["data"]["counts"]["add"], 11)
        with contextlib.redirect_stdout(io.StringIO()):
            rc = core_cli.main(["inventory", "--inventory",
                                str(self.root / "nope.json")])
        self.assertEqual(rc, 1)

    def test_cli_full_local_flow(self):
        import contextlib
        import io
        plugins = self.root / "Plugins"
        plugins.mkdir()
        backup = self.root / "backup"
        backup.mkdir()
        staging = self.root / "staging"
        inv = str(FW / "fixtures" / "clean-car.json")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(core_cli.main(["gate", "--json"]), 0)
            self.assertEqual(core_cli.main(["verify"]), 2)
            self.assertEqual(core_cli.main(["rollback"]), 2)
            self.assertEqual(core_cli.main(["plan"]), 2)
            self.assertEqual(core_cli.main(
                ["stage", "--inventory", inv]), 2)
            self.assertEqual(core_cli.main(
                ["stage", "--inventory", inv,
                 "--staging", str(staging)]), 0)
            self.assertEqual(core_cli.main(
                ["verify", "--staging", str(staging)]), 0)
            self.assertEqual(core_cli.main(
                ["publish-local", "--inventory", inv,
                 "--staging", str(self.root / "staging2")]), 2)
            # publish-local re-stages into a fresh tree, then publishes.
            self.assertEqual(core_cli.main(
                ["publish-local", "--inventory", inv,
                 "--staging", str(self.root / "staging2"),
                 "--plugins", str(plugins),
                 "--backup", str(backup)]), 0)
            self.assertTrue((plugins / "MDeckCodes").is_dir())
            self.assertEqual(core_cli.main(
                ["rollback", "--staging", str(self.root / "staging2"),
                 "--plugins", str(plugins),
                 "--backup", str(backup)]), 0)
            self.assertFalse((plugins / "MDeckCodes").exists())
            self.assertEqual(core_cli.main(
                ["recover", "--staging", str(self.root / "staging2"),
                 "--plugins", str(plugins),
                 "--backup", str(backup)]), 0)

    def test_no_gui_toolkit_dependency(self):
        src = (FW / "installer-core" / "installer_core" /
               "core.py").read_text()
        for bad in ("tkinter", "PyQt", "PySide", "wx", "gi.repository"):
            self.assertNotIn(f"import {bad}", src)


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name)

    def tearDown(self):
        self.td.cleanup()

    def test_reproducible_twice_hashes_equal(self):
        a = build_bundle("0.5.0-phase5", self.root / "a.zip")
        # Different output name/dir and mtime must not matter.
        sub = self.root / "elsewhere"
        b = build_bundle("0.5.0-phase5", sub / "b.zip")
        self.assertEqual(a["sha256"], b["sha256"])
        self.assertEqual((self.root / "a.zip").read_bytes(),
                         (sub / "b.zip").read_bytes())
        self.assertEqual(verify_bundle(self.root / "a.zip"), [])
        with zipfile.ZipFile(self.root / "a.zip") as z:
            self.assertEqual(z.namelist(), sorted(z.namelist()))
            self.assertTrue(all(i.date_time == (1980, 1, 1, 0, 0, 0)
                                for i in z.infolist()))
            manifest = json.loads(z.read("bundle-manifest.json"))
            notice = z.read("NOTICE.txt").decode()
        self.assertEqual(manifest["staging_classes"],
                         {"A": 0, "B": 12, "C": 1, "D": 0, "E": 2})
        for token in ("CalgonDD", "iDriveDeck", "OwlDrive", "GPL-3.0",
                      "PolyForm", "REBUILD FROM", "packages/*.zip",
                      "v1.8.9", "9c947a55", "v2.34"):
            self.assertIn(token, notice)
        names = a["files"]
        self.assertFalse(any(n.endswith(".so") or "-qnx" in n
                             or "nbt-aad" in n.lower() for n in names))
        self.assertIn("MDeckAirplay/NOTICE-GPL.txt", names)
        self.assertNotIn("MDeckAirplay/payload.txt", names)

    def test_extra_files_validated(self):
        ok = build_bundle("1.0.0", self.root / "ok.zip",
                          extra_files={"docs/notes.txt": b"hi\n"})
        self.assertEqual(verify_bundle(ok["path"]), [])
        for name in ("../evil.txt", "/abs.txt", "a\\b.txt", "x.so",
                     "mdeckcodes-qnx", "packages/foo.txt",
                     "NBT-AAD/payload.txt", "airplay-receiver-qnx",
                     "libAppFramework.A.so", "NOTICE.txt",
                     "bundle-manifest.json", "MDeckCodes/evil.txt"):
            with self.assertRaises(Refusal, msg=name):
                build_bundle("1.0.0", self.root / "bad.zip",
                             extra_files={name: b"x"})
        with self.assertRaises(Refusal):
            build_bundle("not-a-version", self.root / "bad.zip")
        link = self.root / "link.zip"
        os.symlink(self.root / "ok.zip", link)
        with self.assertRaises(Refusal):
            build_bundle("1.0.0", link)

    def test_verify_catches_tamper_and_forged_payload(self):
        built = build_bundle("1.0.0", self.root / "a.zip")
        with zipfile.ZipFile(built["path"]) as z:
            files = {n: z.read(n) for n in z.namelist()}

        def rewrite(name, mutate):
            data = dict(files)
            mutate(data)
            out = self.root / name
            with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
                for n in sorted(data):
                    info = zipfile.ZipInfo(n, (1980, 1, 1, 0, 0, 0))
                    info.create_system = 3
                    info.external_attr = 0o100644 << 16
                    z.writestr(info, data[n])
            return out

        tampered = rewrite("t.zip", lambda d: d.update(
            {"MDeckCodes/payload.txt": b"forged"}))
        self.assertTrue(verify_bundle(tampered))
        forged = rewrite("f.zip", lambda d: d.update(
            {"MDeckAirplay/payload.txt": b"gpl payload"}))
        problems = verify_bundle(forged)
        self.assertTrue(any("Airplay" in p or "extra file" in p
                            for p in problems), problems)
        nonotice = rewrite("n.zip", lambda d: d.update(
            {"NOTICE.txt": b"no licences here"}))
        self.assertTrue(any("NOTICE" in p
                            for p in verify_bundle(nonotice)))
        # Symlink entry.
        out = self.root / "s.zip"
        with zipfile.ZipFile(out, "w") as z:
            info = zipfile.ZipInfo("evil-link", (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o120777 << 16
            z.writestr(info, "/etc/passwd")
        self.assertTrue(any("symlink" in p for p in verify_bundle(out)))

    def test_release_cli(self):
        out = self.root / "cli.zip"
        self.assertEqual(release_cli.main(
            ["build", "--version", "2.0.0", "--out", str(out)]), 0)
        self.assertEqual(release_cli.main(
            ["verify", "--bundle", str(out)]), 0)
        self.assertEqual(release_cli.main(
            ["verify", "--bundle", str(self.root / "nope.zip")]), 1)
        # Module entry from its own directory (path bootstrap).
        r = subprocess.run(
            [sys.executable, "-m", "release_core.cli", "verify",
             "--bundle", str(out)], cwd=FW / "release",
            capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = subprocess.run(
            [sys.executable, "-m", "installer_core.cli", "gate"],
            cwd=FW / "installer-core", capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(hashlib.sha256(out.read_bytes()).hexdigest(),
                      build_bundle("2.0.0", self.root / "again.zip")
                      ["sha256"])


if __name__ == "__main__":
    unittest.main()
