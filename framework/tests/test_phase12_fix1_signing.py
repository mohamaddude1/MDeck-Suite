"""Phase 12 FIX1 signing regression tests (A12-M1/L3):
.tmp symlink never followed, seed perms/symlink/caps,
duplicate JSON keys, counter bounds, superseded-bundle and
counter-state signing discipline.  Fixed test seed only."""
import importlib.util
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

FW = Path(__file__).resolve().parent.parent
ROUTES = FW / "installable-routes"
_spec = importlib.util.spec_from_file_location(
    "mdeck_sign_fix1", FW / "signing" / "mdeck_sign.py")
sign_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sign_mod)
_spec2 = importlib.util.spec_from_file_location(
    "installer_fix1", ROUTES / "installer.py")
installer = importlib.util.module_from_spec(_spec2)
_spec2.loader.exec_module(installer)
TEST_SEED = bytes(range(32))  # test vector only, NOT a key
SLIM = ROUTES / "dist" / "mdeck-suite-9.3.10-rc1-slim.zip"
OLD_SLIM = ROUTES / "dist" / "mdeck-suite-9.3.5-rc1-slim.zip"


def make_zip(path, bundle="synthetic-sign"):
    manifest = {"bundle": bundle, "format": 2}
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("bundle-manifest.json", json.dumps(manifest))
        z.writestr("installer.py", b"# synthetic\n")
    return path


class Fix1SigningTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name)
        self.zip = make_zip(self.root / "b.zip")
        self.key = self.root / "rehearsal.key"
        self.key.write_text(TEST_SEED.hex() + "\n")
        self.key.chmod(0o600)

    def tearDown(self):
        self.td.cleanup()

    def test_constants_in_sync_with_installer(self):
        self.assertEqual(sign_mod.MIN_SIGNABLE_VERSION,
                         installer.MIN_BUNDLE_VERSION)
        self.assertEqual(sign_mod.MAX_RELEASE_COUNTER,
                         installer.MAX_RELEASE_COUNTER)

    def test_tmp_symlink_never_followed(self):
        victim = self.root / "victim"
        victim.write_text("VICTIM")
        out = self.root / "x.sig.json"
        os.symlink(victim, str(out) + ".tmp")
        self.assertEqual(sign_mod.main(
            ["sign", "--key", str(self.key),
             "--bundle", str(self.zip),
             "--release-counter", "1", "--out", str(out)]), 2)
        self.assertEqual(victim.read_text(), "VICTIM")
        self.assertFalse(out.exists())

    def test_seed_perms_symlink_oversized_refused(self):
        loose = self.root / "loose.key"
        loose.write_text(TEST_SEED.hex() + "\n")
        loose.chmod(0o644)
        with self.assertRaises(ValueError):
            sign_mod._read_seed(loose)
        link = self.root / "link.key"
        os.symlink(self.key, link)
        with self.assertRaises(ValueError):
            sign_mod._read_seed(link)
        big = self.root / "big.key"
        big.write_bytes(b"a" * 5000)
        big.chmod(0o600)
        with self.assertRaises(ValueError):
            sign_mod._read_seed(big)
        self.assertEqual(sign_mod._read_seed(self.key), TEST_SEED)

    def test_duplicate_json_keys_refused(self):
        sig = sign_mod.make_signature(TEST_SEED, self.zip, 1)
        raw = json.dumps(sig).replace(
            '"format": 1', '"format": 1, "format": 1', 1)
        sig_path = self.root / "dup.sig.json"
        sig_path.write_text(raw)
        self.assertEqual(sign_mod.main(
            ["verify", "--bundle", str(self.zip),
             "--signature", str(sig_path)]), 2)
        # Duplicate keys in pin and counter-state too.
        pin = json.dumps(sign_mod.pin_dict(
            sign_mod.public_key(TEST_SEED))).replace(
                '"format": 1', '"format": 1, "format": 1', 1)
        with self.assertRaises(ValueError):
            sign_mod._read_pub(pin)
        state = self.root / "state.json"
        state.write_text('{"format": 1, "format": 1}')
        with self.assertRaises(ValueError):
            sign_mod.read_counter_state(state)
        # Envelope symlink refused.
        good = self.root / "good.sig.json"
        good.write_text(json.dumps(sig))
        link = self.root / "link.sig.json"
        os.symlink(good, link)
        self.assertEqual(sign_mod.main(
            ["verify", "--bundle", str(self.zip),
             "--signature", str(link)]), 2)

    def test_counter_bounds(self):
        with self.assertRaises(ValueError):
            sign_mod.make_signature(TEST_SEED, self.zip, 10 ** 30)
        sig = sign_mod.make_signature(TEST_SEED, self.zip, 1)
        sig["release_counter"] = 10 ** 30
        ok, _ = sign_mod.check_signature(sig, self.zip)
        self.assertFalse(ok)
        out = self.root / "huge.sig.json"
        self.assertEqual(sign_mod.main(
            ["sign", "--key", str(self.key),
             "--bundle", str(self.zip),
             "--release-counter", str(10 ** 30),
             "--out", str(out)]), 2)

    def test_real_bundle_signing_discipline(self):
        state = self.root / "counter.json"
        out = self.root / "old.sig.json"
        # Superseded real bundle refuses even with state.
        self.assertEqual(sign_mod.main(
            ["sign", "--key", str(self.key),
             "--bundle", str(OLD_SLIM),
             "--release-counter", "1", "--out", str(out),
             "--counter-state", str(state)]), 2)
        self.assertFalse(out.exists())
        # Current real bundle requires counter-state.
        out = self.root / "cur.sig.json"
        self.assertEqual(sign_mod.main(
            ["sign", "--key", str(self.key),
             "--bundle", str(SLIM),
             "--release-counter", "1", "--out", str(out)]), 2)
        self.assertEqual(sign_mod.main(
            ["sign", "--key", str(self.key),
             "--bundle", str(SLIM),
             "--release-counter", "1", "--out", str(out),
             "--counter-state", str(state)]), 0)
        pub = sign_mod.public_key(TEST_SEED)
        self.assertEqual(sign_mod.main(
            ["verify", "--bundle", str(SLIM),
             "--signature", str(out),
             "--pubkey", pub.hex()]), 0)
        # Renamed real bundle refuses.
        renamed = self.root / "renamed.zip"
        renamed.write_bytes(SLIM.read_bytes())
        self.assertEqual(sign_mod.main(
            ["sign", "--key", str(self.key),
             "--bundle", str(renamed),
             "--release-counter", "2",
             "--out", str(self.root / "r.sig.json"),
             "--counter-state", str(state)]), 2)

    def test_bundle_identity_polyglot_refused(self):
        data = self.zip.read_bytes()
        for name, blob in (("prepend", b"JUNK" + data),
                           ("append", data + b"JUNK")):
            path = self.root / (name + ".zip")
            path.write_bytes(blob)
            with self.assertRaises(ValueError, msg=name):
                sign_mod.bundle_identity(path)


if __name__ == "__main__":
    unittest.main()
