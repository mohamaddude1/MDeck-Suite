"""Phase 15 Team 1 signing regressions: D-M4 counter-plan,
D-L1/AB14-01 standalone labelling + keygen + pin parser,
D-L5 format/caller-input, D-L6 ceremony scan.  Throwaway
seed only; no real key, canonical bundles untouched."""
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ceremony_dryrun as cd  # noqa: E402
import counter_plan as cp  # noqa: E402
import mdeck_sign as sign  # noqa: E402

SEED = bytes(range(32))


def bundle(path, name="synthetic-phase15"):
    manifest = json.dumps({"bundle": name},
                          sort_keys=True).encode() + b"\n"
    # Phase 19 A19A-02 mirror: a real mdeck-suite name must
    # carry the shipped census (deflate, 1980-01-01).
    real = name.startswith("mdeck-suite-")
    method = zipfile.ZIP_DEFLATED if real else zipfile.ZIP_STORED
    date = (1980, 1, 1, 0, 0, 0) if real else (2026, 12, 14, 0, 0, 0)
    with zipfile.ZipFile(path, "w", method) as z:
        for entry, data in (("bundle-manifest.json", manifest),
                            ("payload.txt", b"payload\n")):
            info = zipfile.ZipInfo(entry, date)
            info.external_attr = 0o100644 << 16
            info.compress_type = method
            z.writestr(info, data)
    return path


def good_plan(**over):
    plan = {k: v for k, v in cp.TEMPLATE.items()
            if not k.startswith("_")}
    plan["date"] = "2026-12-14"
    plan.update(over)
    return plan


class TestM4CounterPlan(unittest.TestCase):
    def test_bound_pinned_to_signer(self):
        self.assertEqual(cp.MAX_COUNTER,
                         sign.MAX_RELEASE_COUNTER)
        self.assertFalse(cp.validate_plan(good_plan(
            start_counter=1500000000, floor_counter=1))[0])
        self.assertFalse(cp.validate_plan(good_plan(
            start_counter=cp.MAX_COUNTER,
            floor_counter=1))[0])  # start+1 over bound
        ok, problems, alloc = cp.validate_plan(good_plan(
            start_counter=cp.MAX_COUNTER - 1,
            floor_counter=cp.MAX_COUNTER - 1))
        self.assertTrue(ok, problems)
        self.assertEqual(max(alloc.values()), cp.MAX_COUNTER)
        self.assertFalse(cp.validate_plan(good_plan(
            floor_counter=cp.MAX_COUNTER + 1))[0])

    def test_version_and_date_strict(self):
        self.assertFalse(cp.validate_plan(
            good_plan(version=True))[0])
        self.assertFalse(cp.validate_plan(
            good_plan(date="2026-99-99"))[0])
        self.assertFalse(cp.validate_plan(
            good_plan(date="2026-02-31"))[0])

    def test_read_plan_duplicate_symlink_oversize(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            dup = root / "dup.json"
            dup.write_text(
                '{"kind":"mdeck-counter-plan","version":1,'
                '"option":"distinct-counters",'
                '"start_counter":1,"order":["slim","full"],'
                '"sibling_rule":"floor","floor_counter":1,'
                '"decided_by":"Mallory","decided_by":"the maintainer",'
                '"date":"2026-12-14"}')
            with self.assertRaises(ValueError):
                cp.read_plan(dup)
            self.assertEqual(cp.main(["--check", str(dup)]), 2)
            good = root / "good.json"
            good.write_text(json.dumps(good_plan()))
            link = root / "link.json"
            link.symlink_to(good)
            with self.assertRaises(ValueError):
                cp.read_plan(link)
            big = root / "big.json"
            big.write_bytes(b" " * (cp.MAX_PLAN_BYTES + 1))
            with self.assertRaises(ValueError):
                cp.read_plan(big)
            self.assertEqual(cp.main(["--check", str(good)]), 0)


class TestL1L5SignTool(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name)
        self.zip = bundle(self.root / "b.zip")
        self.sig = sign.make_signature(SEED, self.zip, 1)
        self.pub = sign.public_key(SEED)

    def tearDown(self):
        self.td.cleanup()

    def test_format_bool_and_caller_inputs_named(self):
        bad = dict(self.sig, format=True)
        ok, reason = sign.check_signature(bad, self.zip)
        self.assertFalse(ok)
        self.assertIn("malformed signature envelope", reason)
        ok, reason = sign.check_signature(
            self.sig, self.zip, expected_fingerprint=123)
        self.assertFalse(ok)
        self.assertIn("expected_fingerprint caller input",
                      reason)
        ok, reason = sign.check_signature(
            self.sig, self.zip, expected_pub="x")
        self.assertFalse(ok)
        self.assertIn("expected_pub caller input", reason)

    def test_pin_parser_strict_forms(self):
        fake = self.root / "installer.py"
        spaced = " ".join(
            self.pub.hex()[i:i + 4]
            for i in range(0, 64, 4))
        fake.write_text(
            "PINNED_PUBKEYS_HEX = (%r,)\n"
            "REVOKED_KEY_IDS = frozenset()\n" % spaced)
        self.assertEqual(sign._installer_pin_slots(fake),
                         ((self.pub.hex(),), frozenset()))
        for src in (
                "PINNED_PUBKEYS_HEX = ()\n"
                "PINNED_PUBKEYS_HEX += (%r,)\n"
                "REVOKED_KEY_IDS = frozenset()\n"
                % self.pub.hex(),
                "PINNED_PUBKEYS_HEX: tuple = ()\n"
                "REVOKED_KEY_IDS = frozenset()\n",
                "PINNED_PUBKEYS_HEX = ()\n"
                "if True:\n"
                "    PINNED_PUBKEYS_HEX = (%r,)\n"
                "REVOKED_KEY_IDS = frozenset()\n"
                % self.pub.hex(),
                "PINNED_PUBKEYS_HEX = ()\n"
                "try:\n"
                "    REVOKED_KEY_IDS = frozenset()\n"
                "except Exception:\n"
                "    REVOKED_KEY_IDS = frozenset()\n",
                "PINNED_PUBKEYS_HEX = ()\n"
                "PINNED_PUBKEYS_HEX = (%r,)\n"
                "REVOKED_KEY_IDS = frozenset()\n"
                % self.pub.hex()):
            fake.write_text(src)
            with self.assertRaises(ValueError, msg=src):
                sign._installer_pin_slots(fake)

    def test_standalone_copy_verify_and_keygen_labels(self):
        # Real-named synthetic bundle + envelope crafted with
        # the in-tree library (make_signature would validate
        # the real name; the envelope bytes are what a
        # ceremony verify would read).
        real = bundle(
            self.root / "mdeck-suite-9.3.17-rc1-slim.zip",
            name="mdeck-suite-9.3.17-rc1-slim")
        name, bsha, msha = sign.bundle_identity(real)
        payload = sign.signed_payload(name, bsha, msha, 1)
        envelope = {
            "format": 1, "alg": "ed25519",
            "key_id": sign.key_id(self.pub),
            "public_key_b64":
                base64.b64encode(self.pub).decode(),
            "bundle": name, "bundle_sha256": bsha,
            "manifest_sha256": msha, "release_counter": 1,
            "signature_b64": base64.b64encode(
                sign.sign(SEED, payload)).decode()}
        sig_path = Path(str(real) + ".sig.json")
        sig_path.write_text(json.dumps(envelope))
        alone = self.root / "alone"
        alone.mkdir()
        tool = alone / "mdeck_sign.py"
        shutil.copyfile(HERE / "mdeck_sign.py", tool)
        r = subprocess.run(
            [sys.executable, str(tool), "verify",
             "--bundle", str(real),
             "--signature", str(sig_path),
             "--fingerprint", sign.fingerprint(self.pub)],
            capture_output=True, text=True)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("installer.py not found",
                      r.stdout + r.stderr)
        self.assertIn("NOT checked", r.stdout + r.stderr)
        self.assertNotIn("malformed signature envelope",
                         r.stdout + r.stderr)
        # Standalone keygen: accurate refusal, nothing created.
        out = alone / "seed.key"
        r = subprocess.run(
            [sys.executable, str(tool), "keygen",
             "--out", str(out)],
            capture_output=True, text=True)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("project tree unknown", r.stderr)
        self.assertFalse(os.path.lexists(out))
        # Synthetic bundle standalone still verifies with the
        # NOT-checked pin-consistency label.
        syn_sig = self.root / "b.zip.sig.json"
        syn_sig.write_text(json.dumps(self.sig))
        r = subprocess.run(
            [sys.executable, str(tool), "verify",
             "--bundle", str(self.zip),
             "--signature", str(syn_sig),
             "--fingerprint", sign.fingerprint(self.pub)],
            capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("NOT checked", r.stdout)


class TestL6CeremonyScan(unittest.TestCase):
    def test_stray_names_and_broken_symlink(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for name in ("seed.txt", "rehearsal", "x.seed",
                         "rehearsal2", "my-pin.json"):
                (root / name).write_text("x")
            (root / "broken.sig.json").symlink_to(
                root / "absent")
            (root / "notes.txt").write_text("x")
            stray = cd._stray_material(root, root)
            self.assertEqual(
                sorted(stray),
                ["broken.sig.json", "my-pin.json",
                 "rehearsal", "rehearsal2", "seed.txt",
                 "x.seed"])
            bundle_path = root / "b.zip"
            bundle_path.write_bytes(b"x")
            self.assertFalse(cd._signature_beside(bundle_path))
            Path(str(bundle_path) + ".sig.json").symlink_to(
                root / "absent")
            self.assertTrue(cd._signature_beside(bundle_path))


if __name__ == "__main__":
    unittest.main()
