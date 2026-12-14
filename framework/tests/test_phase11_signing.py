"""Phase 11 Team 3: Ed25519 signing host tool (framework/signing).

RFC 8032 vector, sign/verify round-trip, tamper/transplant/
small-order refusal, keygen guards, honest UNSIGNED labelling.
Fixed test seed only -- no real key is created in the repo.
"""
import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

FW = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "mdeck_sign_p11", FW / "signing" / "mdeck_sign.py")
sign_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sign_mod)
TEST_SEED = bytes(range(32))


def make_zip(path):
    manifest = {"bundle": "synthetic-sign", "format": 2}
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("bundle-manifest.json", json.dumps(manifest))
        z.writestr("installer.py", b"# synthetic\n")
    return path


class SigningTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name)
        self.zip = make_zip(self.root / "b.zip")

    def tearDown(self):
        self.td.cleanup()

    def test_rfc8032_vector(self):
        pub = bytes.fromhex(
            "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af0"
            "21a68f707511a")
        sig = bytes.fromhex(
            "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d87"
            "3e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5"
            "f0595bbe24655141438e7a100b")
        self.assertTrue(sign_mod.verify(pub, b"", sig))
        self.assertFalse(sign_mod.verify(pub, b"x", sig))

    def test_sign_verify_roundtrip_deterministic(self):
        pub = sign_mod.public_key(TEST_SEED)
        sig1 = sign_mod.sign(TEST_SEED, b"bundle-bytes")
        sig2 = sign_mod.sign(TEST_SEED, b"bundle-bytes")
        self.assertEqual(sig1, sig2)  # Ed25519 is deterministic
        self.assertTrue(sign_mod.verify(pub, b"bundle-bytes", sig1))
        bad = bytearray(sig1)
        bad[40] ^= 1
        self.assertFalse(sign_mod.verify(pub, b"bundle-bytes",
                                         bytes(bad)))

    def test_small_order_and_s_overflow_refused(self):
        identity = b"\x01" + b"\x00" * 31
        sig = sign_mod.sign(TEST_SEED, b"m")
        self.assertFalse(sign_mod.verify(identity, b"m", sig))
        overflow = sig[:32] + (sign_mod._L).to_bytes(32, "little")
        self.assertFalse(sign_mod.verify(
            sign_mod.public_key(TEST_SEED), b"m", overflow))

    def test_envelope_pinned_unpinned_transplant(self):
        sig = sign_mod.make_signature(TEST_SEED, self.zip, 3)
        pub = sign_mod.public_key(TEST_SEED)
        ok, reason = sign_mod.check_signature(sig, self.zip, pub)
        self.assertTrue(ok, reason)
        self.assertIn("release_counter 3", reason)
        ok, reason = sign_mod.check_signature(sig, self.zip)
        self.assertTrue(ok)
        self.assertIn("not authenticity", reason)
        wrong = sign_mod.public_key(bytes([9]) * 32)
        ok, _ = sign_mod.check_signature(sig, self.zip, wrong)
        self.assertFalse(ok)
        other = make_zip(self.root / "other.zip")
        with zipfile.ZipFile(other, "a") as z:
            z.writestr("extra.txt", b"x")
        ok, reason = sign_mod.check_signature(sig, other, pub)
        self.assertFalse(ok)
        self.assertIn("mismatch", reason)

    def test_keygen_guards_and_cli_unsigned(self):
        inside = FW / "signing" / "should-not-exist.key"
        self.assertEqual(
            sign_mod.main(["keygen", "--out", str(inside)]), 2)
        self.assertFalse(inside.exists())
        key = self.root / "rehearsal.key"
        self.assertEqual(
            sign_mod.main(["keygen", "--out", str(key)]), 0)
        self.assertEqual(oct(key.stat().st_mode)[-3:], "600")
        self.assertEqual(
            sign_mod.main(["keygen", "--out", str(key)]), 2)
        # verify with no signature file: UNSIGNED, exit 3
        self.assertEqual(
            sign_mod.main(["verify", "--bundle", str(self.zip)]), 3)
        # sign + verify via CLI with pinned pubkey from key file
        seed = sign_mod._read_seed(key)
        pub_hex = sign_mod.public_key(seed).hex()
        sig_path = self.root / "b.sig.json"
        self.assertEqual(sign_mod.main(
            ["sign", "--key", str(key), "--bundle", str(self.zip),
             "--release-counter", "1", "--out", str(sig_path)]), 0)
        self.assertEqual(sign_mod.main(
            ["verify", "--bundle", str(self.zip),
             "--signature", str(sig_path),
             "--pubkey", pub_hex]), 0)
        # signing again over the same envelope refuses
        self.assertEqual(sign_mod.main(
            ["sign", "--key", str(key), "--bundle", str(self.zip),
             "--release-counter", "2", "--out", str(sig_path)]), 2)


if __name__ == "__main__":
    unittest.main()
