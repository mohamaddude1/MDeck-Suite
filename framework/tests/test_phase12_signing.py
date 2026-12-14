"""Phase 12 Team 3: signing pin readiness (framework/signing).

Pin JSON, fingerprint pinning, sign-side counter-state,
strict envelope, keygen --pin-out.  Fixed test seed only --
no real key is created in the repo; bundles stay UNSIGNED
until the maintainer's ceremony."""
import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

FW = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "mdeck_sign_p12", FW / "signing" / "mdeck_sign.py")
sign_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sign_mod)
TEST_SEED = bytes(range(32))  # test vector only, NOT a key


def make_zip(path):
    manifest = {"bundle": "synthetic-sign", "format": 2}
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("bundle-manifest.json", json.dumps(manifest))
        z.writestr("installer.py", b"# synthetic\n")
    return path


class Phase12SigningTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name)
        self.zip = make_zip(self.root / "b.zip")

    def tearDown(self):
        self.td.cleanup()

    def test_pin_dict_and_fingerprint_verify(self):
        pub = sign_mod.public_key(TEST_SEED)
        pin = sign_mod.pin_dict(pub)
        self.assertEqual(pin["kind"], "mdeck-pubkey-pin")
        self.assertEqual(sign_mod._read_pub(
            json.dumps(pin)), pub)
        pin_path = self.root / "pin.json"
        self.assertEqual(sign_mod.main(
            ["pin", "--pubkey", pub.hex(),
             "--out", str(pin_path)]), 0)
        self.assertEqual(sign_mod._read_pub(str(pin_path)), pub)
        # Pin files are never silently replaced.
        self.assertEqual(sign_mod.main(
            ["pin", "--pubkey", pub.hex(),
             "--out", str(pin_path)]), 2)
        sig = sign_mod.make_signature(TEST_SEED, self.zip, 4)
        ok, reason = sign_mod.check_signature(
            sig, self.zip,
            expected_fingerprint=sign_mod.fingerprint(pub))
        self.assertTrue(ok, reason)
        ok, _ = sign_mod.check_signature(
            sig, self.zip, expected_fingerprint="0" * 64)
        self.assertFalse(ok)

    def test_strict_envelope(self):
        sig = sign_mod.make_signature(TEST_SEED, self.zip, 1)
        pub = sign_mod.public_key(TEST_SEED)
        extra = dict(sig, evil=True)
        ok, _ = sign_mod.check_signature(extra, self.zip, pub)
        self.assertFalse(ok)
        missing = dict(sig)
        del missing["release_counter"]
        ok, _ = sign_mod.check_signature(missing, self.zip, pub)
        self.assertFalse(ok)

    def test_sign_counter_state_refuses_reuse(self):
        key = self.root / "rehearsal.key"
        key.write_text(TEST_SEED.hex() + "\n")
        key.chmod(0o600)
        state = self.root / "counter.json"
        sig1 = self.root / "b1.sig.json"
        self.assertEqual(sign_mod.main(
            ["sign", "--key", str(key), "--bundle", str(self.zip),
             "--release-counter", "5", "--out", str(sig1),
             "--counter-state", str(state)]), 0)
        recorded = sign_mod.read_counter_state(state)
        self.assertEqual(recorded["highest_release_counter"], 5)
        for counter in ("5", "4"):
            out = self.root / ("b%s.sig.json" % counter)
            self.assertEqual(sign_mod.main(
                ["sign", "--key", str(key),
                 "--bundle", str(self.zip),
                 "--release-counter", counter,
                 "--out", str(out),
                 "--counter-state", str(state)]), 2)
            self.assertFalse(out.exists())
        self.assertEqual(sign_mod.main(
            ["sign", "--key", str(key), "--bundle", str(self.zip),
             "--release-counter", "6",
             "--out", str(self.root / "b6.sig.json"),
             "--counter-state", str(state)]), 0)

    def test_keygen_pin_out_and_verify_fingerprint_cli(self):
        key = self.root / "rehearsal.key"
        pin = self.root / "pin.json"
        self.assertEqual(sign_mod.main(
            ["keygen", "--out", str(key),
             "--pin-out", str(pin)]), 0)
        pub = sign_mod._read_pub(str(pin))
        sig_path = self.root / "b.sig.json"
        self.assertEqual(sign_mod.main(
            ["sign", "--key", str(key), "--bundle", str(self.zip),
             "--release-counter", "1",
             "--out", str(sig_path)]), 0)
        self.assertEqual(sign_mod.main(
            ["verify", "--bundle", str(self.zip),
             "--signature", str(sig_path),
             "--fingerprint", sign_mod.fingerprint(pub)]), 0)
        self.assertEqual(sign_mod.main(
            ["verify", "--bundle", str(self.zip),
             "--signature", str(sig_path),
             "--pubkey", str(pin)]), 0)
        self.assertEqual(sign_mod.main(
            ["verify", "--bundle", str(self.zip),
             "--signature", str(sig_path),
             "--fingerprint", "0" * 64]), 2)


if __name__ == "__main__":
    unittest.main()
