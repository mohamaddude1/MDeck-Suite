"""Phase 6 installer dry-runs + release bundle adversarial.

End-to-end in temp dirs: publish/rollback/crash-recover byte
identity, crafted-plan foreign-folder protection, symlink/FIFO
refusals, bundle reproducibility hashes, tamper/corruption
rejection, traversal/symlink/oversized adversarial cases.
Local files only; nothing installs anywhere near a car.
"""
import hashlib
import io
import json
import os
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

FW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FW))
sys.path.insert(0, str(FW / "installer-core"))
sys.path.insert(0, str(FW / "release"))
from mdeck import installer, payload  # noqa: E402
from mdeck.installer import Plugin, Refusal  # noqa: E402
from installer_core.core import InstallerCore, Result, screen_state  # noqa: E402
from release_core import bundle  # noqa: E402

TRAIN = "NBTevo_W20204I"


def make_tree(td):
    """Plugins/ with legacy MTools + foreign NBT-AAD, staging, backup."""
    plugins, staging, backup = td / "Plugins", td / "staging", td / "backup"
    for d in (plugins, staging, backup):
        d.mkdir()
    (plugins / "MTools").mkdir()
    (plugins / "MTools" / "MTools.manifest").write_text(
        "<plugin><name>MTools</name><config><dependencies>"
        "<pluginAppConnector><type>Etch</type><id>247</id>"
        "</pluginAppConnector></dependencies></config></plugin>")
    (plugins / "MTools" / "data.bin").write_bytes(b"legacy" * 100)
    (plugins / "NBT-AAD").mkdir()
    (plugins / "NBT-AAD" / "keep.bin").write_bytes(b"\x00\xff" * 500)
    inv = installer.inventory_from_dir(plugins)
    plan = installer.build_plan(inv, TRAIN, selection=["MDeckTools"],
                                timestamp="P6")
    payloads, meta = payload.stage_payloads(plan)
    installer.build_staging_tree(plan, staging, payloads=payloads,
                                 payload_meta=meta)
    return plugins, staging, backup, plan


class InstallerDryRun(unittest.TestCase):
    def test_publish_rollback_byte_identical_foreign(self):
        with tempfile.TemporaryDirectory() as td:
            plugins, staging, backup, plan = make_tree(Path(td))
            pre = installer.snapshot_tree(plugins)
            foreign_pre = installer.snapshot_tree(plugins, ["NBT-AAD"])
            installer.publish_staging_local(plan, staging, plugins,
                                            backup)
            self.assertTrue((plugins / "MDeckTools").is_dir())
            self.assertFalse((plugins / "MTools").exists())
            self.assertEqual(
                installer.snapshot_tree(plugins, ["NBT-AAD"]),
                foreign_pre)
            self.assertEqual(
                installer.rollback_published(staging, plugins, backup),
                "rolled-back")
            self.assertEqual(installer.snapshot_tree(plugins), pre)
            self.assertEqual(installer.verify_staging_tree(staging),
                             [])
            # Second rollback: nothing to do, foreign still intact.
            self.assertEqual(
                installer.rollback_published(staging, plugins, backup),
                "nothing-to-rollback")
            self.assertEqual(installer.snapshot_tree(plugins), pre)

    def test_crash_recover_every_move_count(self):
        for k in range(0, 2):  # retire 1 + add 1 = 2 moves
            with tempfile.TemporaryDirectory() as td:
                plugins, staging, backup, plan = make_tree(Path(td))
                pre = installer.snapshot_tree(plugins)
                with self.assertRaises(installer.SimulatedCrash):
                    installer.publish_staging_local(
                        plan, staging, plugins, backup, crash_after=k)
                self.assertEqual(
                    installer.recover_transaction(staging, plugins,
                                                  backup),
                    "recovered")
                self.assertEqual(installer.snapshot_tree(plugins),
                                 pre)
                self.assertEqual(
                    installer.verify_staging_tree(staging), [])

    def test_crafted_plan_cannot_move_foreign(self):
        """Bug: crafted Plan retire=[NBT-AAD as 'legacy'] moved the
        foreign folder to backup and stranded it (journal then
        failed its own validator)."""
        with tempfile.TemporaryDirectory() as td:
            plugins, staging, backup, plan = make_tree(Path(td))
            pre = installer.snapshot_tree(plugins)
            plan.retire = [Plugin("NBT-AAD", "NBT-AAD", None,
                                  "legacy-calgondd")]
            with self.assertRaises(Refusal):
                installer.publish_staging_local(plan, staging,
                                                plugins, backup)
            with self.assertRaises(Refusal):
                installer.apply_plan_local(plan, plugins, backup)
            self.assertEqual(installer.snapshot_tree(plugins), pre)

    def test_symlink_roots_refused_apply_and_publish(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            plugins, staging, backup, plan = make_tree(td)
            link = td / "link-plugins"
            link.symlink_to(plugins)
            with self.assertRaises(Refusal):
                installer.apply_plan_local(plan, link, backup)
            with self.assertRaises(Refusal):
                installer.publish_staging_local(plan, staging, link,
                                                backup)
            self.assertTrue((plugins / "MTools").is_dir())

    def test_fifo_manifest_and_inventory_do_not_hang(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            plugins = td / "Plugins"
            (plugins / "Evil").mkdir(parents=True)
            os.mkfifo(plugins / "Evil" / "Evil.manifest")
            inv = installer.inventory_from_dir(plugins)
            self.assertEqual(inv[0].kind, "foreign")
            fifo = td / "inv.json"
            os.mkfifo(fifo)
            with self.assertRaises(Refusal):
                installer.inventory_from_json(fifo)

    def test_oversized_manifest_refused(self):
        with tempfile.TemporaryDirectory() as td:
            plugins = Path(td) / "Plugins"
            (plugins / "Big").mkdir(parents=True)
            (plugins / "Big" / "Big.manifest").write_text(
                "<plugin><name>Big</name><!--" + "x" * (2 * 1024 * 1024)
                + "--></plugin>")
            with self.assertRaises(Refusal):
                installer.inventory_from_dir(plugins)

    def test_selection_generator_and_set(self):
        plan = installer.build_plan(
            [], TRAIN, selection=(x for x in ["MDeckGauges"]))
        self.assertEqual(plan.add, [("MDeckGauges", 260)])
        with self.assertRaises(Refusal):
            installer.build_plan([], TRAIN,
                                 selection={"MDeckGauges"})
        with self.assertRaises(Refusal):
            installer.build_plan([], TRAIN, selection=123)

    def test_existing_app_wrong_connector_refused_at_plan(self):
        inv = [Plugin("MDeckGauges", "MDeckGauges", 999, "mdeck")]
        with self.assertRaises(Refusal):
            installer.build_plan(inv, TRAIN,
                                 selection=["MDeckGauges"])
        inv = [Plugin("MDeckGauges", "MDeckGauges", None, "mdeck")]
        with self.assertRaises(Refusal):
            installer.build_plan(inv, TRAIN,
                                 selection=["MDeckGauges"])

    def test_staging_manifest_strict_shape(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            plan = installer.build_plan([], TRAIN,
                                        selection=["MDeckGauges"])
            installer.build_staging_tree(plan, td / "st")
            mf = td / "st" / installer.STAGING_MANIFEST
            good = json.loads(mf.read_text())
            for mutate in (
                    lambda m: m.update(format=True),
                    lambda m: m.update(smuggled=1),
                    lambda m: m["apps"][0].update(extra=1),
                    lambda m: list(m["files"].values())[0].update(x=1)):
                m = json.loads(json.dumps(good))
                mutate(m)
                mf.write_text(json.dumps(m))
                self.assertTrue(
                    installer.verify_staging_tree(td / "st"),
                    "mutated staging manifest verified clean")
            mf.write_text(json.dumps(good))
            self.assertEqual(installer.verify_staging_tree(td / "st"),
                             [])

    def test_recover_lock_without_journal_left_alone(self):
        """Bug: recover deleted a live publish's lock in the
        lock->journal window."""
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            for d in ("s", "p", "b"):
                (td / d).mkdir()
            lock = td / "b" / installer.LOCK_NAME
            lock.write_text("held")
            self.assertEqual(
                installer.recover_transaction(td / "s", td / "p",
                                              td / "b"),
                "lock-held-no-journal")
            self.assertTrue(lock.exists())

    def test_path_type_refusals_not_tracebacks(self):
        for fn in (lambda: installer.inventory_from_dir(123),
                   lambda: installer.snapshot_tree(None),
                   lambda: installer.recover_transaction(1, 2, 3)):
            with self.assertRaises(Refusal):
                fn()
        self.assertTrue(installer.verify_staging_tree(123))


class InstallerCorePhase6(unittest.TestCase):
    def test_structured_refusals_for_bad_types(self):
        core = InstallerCore()
        self.assertFalse(core.load_inventory(123).ok)
        self.assertFalse(core.load_inventory(
            str(FW / "fixtures/clean-car.json"), train=["x"]).ok)
        core.load_inventory(str(FW / "fixtures/clean-car.json"))
        self.assertFalse(core.make_plan(selection=123).ok)
        self.assertFalse(core.make_plan(selection={"MDeckGauges"}).ok)
        self.assertFalse(core.gate(selection=123).ok
                         and core.gate(train=["x"]).ok)
        self.assertFalse(core.save_report("nope", "/tmp/x").ok)

    def test_screen_state_unknown_step(self):
        state = screen_state(Result("bogus-step", True))
        self.assertIsNone(state["screen"])

    def test_save_through_symlinked_parent_refused(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            real = td / "real"
            real.mkdir()
            link = td / "link"
            link.symlink_to(real)
            core = InstallerCore()
            core.load_inventory(str(FW / "fixtures/clean-car.json"))
            core.make_plan()
            r = core.save_plan(link / "plan.txt")
            self.assertFalse(r.ok)
            self.assertFalse((real / "plan.txt").exists())

    def test_fresh_inventory_clears_stale_rollback_paths(self):
        with tempfile.TemporaryDirectory() as td:
            plugins, staging, backup, plan = make_tree(Path(td))
            core = InstallerCore()
            core.load_inventory(str(FW / "fixtures/clean-car.json"))
            core.paths = {"staging": str(staging),
                          "plugins": str(plugins),
                          "backup": str(backup)}
            core.load_inventory(str(FW / "fixtures/clean-car.json"))
            self.assertEqual(core.paths, {})
            self.assertFalse(core.rollback().ok)


class BundlePhase6(unittest.TestCase):
    def test_reproducible_twice_byte_identical(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            a = bundle.build_bundle("6.0.0", td / "a.zip")
            b = bundle.build_bundle("6.0.0", td / "sub" / "b.zip")
            self.assertEqual(a["sha256"], b["sha256"])
            self.assertEqual(a["chain_root"], b["chain_root"])
            self.assertEqual((td / "a.zip").read_bytes(),
                             (td / "sub" / "b.zip").read_bytes())
            self.assertEqual(bundle.verify_bundle(td / "a.zip"), [])
            print(f"bundle sha256={a['sha256']} "
                  f"chain_root={a['chain_root']} size={a['size']}")

    def test_corrupt_deflate_and_method_are_problems_not_crash(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            bundle.build_bundle("6.0.0", td / "b.zip")
            data = bytearray((td / "b.zip").read_bytes())
            nlen, elen = struct.unpack_from("<HH", data, 26)
            off = 30 + nlen + elen
            for i in range(off, off + 8):
                data[i] ^= 0xFF
            (td / "corrupt.zip").write_bytes(bytes(data))
            self.assertTrue(bundle.verify_bundle(td / "corrupt.zip"))
            data2 = bytearray((td / "b.zip").read_bytes())
            struct.pack_into("<H", data2, 8, 99)  # AES method
            ci = data2.find(b"PK\x01\x02")
            struct.pack_into("<H", data2, ci + 10, 99)
            (td / "m99.zip").write_bytes(bytes(data2))
            self.assertTrue(bundle.verify_bundle(td / "m99.zip"))

    def test_tamper_matrix(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            bundle.build_bundle("6.0.0", td / "b.zip")
            raw = (td / "b.zip").read_bytes()
            for i in (0, len(raw) // 2, len(raw) - 10):
                mutated = bytearray(raw)
                mutated[i] ^= 0x01
                (td / "t.zip").write_bytes(bytes(mutated))
                self.assertTrue(bundle.verify_bundle(td / "t.zip"),
                                f"flip at {i} verified clean")

    def test_extra_files_adversarial(self):
        cases = [
            {"notice.txt": b"x"},               # case-reserved
            {"mdeckgauges/evil.txt": b"x"},     # case app folder
            {"Docs/a.txt": b"x", "docs/a.txt": b"y"},
            {"big.txt": b"x" * (65 * 1024 * 1024)},  # oversized
            {"x.txt": b"junkPK\x03\x04rest"},   # junk-prefixed zip
            {"x.txt": b"\xef\xbb\xbf#!/bin/sh\n"},  # BOM shebang
            {"x.txt": b"  \n#!/bin/sh\n"},      # ws shebang
            {"../evil.txt": b"x"},
            {"a/../../evil.txt": b"x"},
            {"a\\evil.txt": b"x"},
            {"/abs.txt": b"x"},
        ]
        for extra in cases:
            with self.assertRaises(Refusal, msg=str(list(extra))):
                bundle.bundle_files("6.0.0", extra)
        with self.assertRaises(Refusal):
            bundle.bundle_files("6.0.0", [("a.txt", b"x")])

    def test_build_output_path_adversarial(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            with self.assertRaises(Refusal):
                bundle.build_bundle("6.0.0", td)          # directory
            f = td / "f"
            f.write_text("x")
            with self.assertRaises(Refusal):
                bundle.build_bundle("6.0.0", f / "b.zip")  # parent file
            link = td / "linkdir"
            link.symlink_to(td)
            with self.assertRaises(Refusal):
                bundle.build_bundle("6.0.0", link / "b.zip")
            self.assertEqual(
                [p.name for p in td.iterdir() if p.name.endswith(".tmp")],
                [])

    def test_verify_directory_and_case_entries(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            bundle.build_bundle("6.0.0", td / "b.zip")
            with zipfile.ZipFile(td / "b.zip") as z:
                items = {n: z.read(n) for n in z.namelist()}
            items["Docs/"] = b""
            items["notice.txt"] = b"collision"
            out = td / "crafted.zip"
            with zipfile.ZipFile(out, "w") as z:
                for name in sorted(items):
                    info = zipfile.ZipInfo(
                        name, date_time=(1980, 1, 1, 0, 0, 0))
                    info.create_system = 3
                    info.external_attr = 0o100644 << 16
                    info.compress_type = zipfile.ZIP_DEFLATED
                    z.writestr(info, items[name])
            problems = bundle.verify_bundle(out)
            self.assertTrue(any("directory" in p for p in problems),
                            problems)
            self.assertTrue(any("case-insensitively" in p
                                for p in problems), problems)

    def test_total_cap_whitebox(self):
        old = bundle._MAX_TOTAL_BYTES
        bundle._MAX_TOTAL_BYTES = 1024
        try:
            with self.assertRaises(Refusal):
                bundle.bundle_files("6.0.0", {"a.txt": b"x" * 2048})
        finally:
            bundle._MAX_TOTAL_BYTES = old


if __name__ == "__main__":
    unittest.main()
