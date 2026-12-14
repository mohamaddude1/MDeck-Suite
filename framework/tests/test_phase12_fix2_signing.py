"""Phase 12 FIX2 signing regression tests (R-A1/R-A2/R-A8):
per-key counter-state claimed before envelope, crafted
real-named non-bundle signing refusal, FIFO-safe reads.
Fixed test seed only; bundles stay UNSIGNED."""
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
    "mdeck_sign_fix2", FW / "signing" / "mdeck_sign.py")
sign_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sign_mod)
TEST_SEED = bytes(range(32))  # test vector only, NOT a key
SEED_B = bytes(range(32, 64))
SLIM = ROUTES / "dist" / "mdeck-suite-9.3.10-rc1-slim.zip"
FULL = ROUTES / "dist" / "mdeck-suite-9.3.10-rc1.zip"


def make_zip(path, bundle="synthetic-sign"):
    manifest = {"bundle": bundle, "format": 2}
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("bundle-manifest.json", json.dumps(manifest))
        z.writestr("installer.py", b"# synthetic\n")
    return path


def crafted_real(path):
    """R-A2 probe: real name, two-field manifest, traversal +
    symlink + FIFO entries."""
    manifest = {"bundle": "mdeck-suite-9.3.10-rc1-slim",
                "format": 2}
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("bundle-manifest.json", json.dumps(manifest))
        z.writestr("../evil", b"x")
        for name, mode in (("link", 0o120644),
                           ("fifo", 0o010644)):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = mode << 16
            z.writestr(info, b"target")
    return path


class Fix2SigningTest(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name)
        self.zip = make_zip(self.root / "b.zip")
        self.key = self.root / "rehearsal.key"
        self.key.write_text(TEST_SEED.hex() + "\n")
        self.key.chmod(0o600)
        self.key_b = self.root / "rehearsal-b.key"
        self.key_b.write_text(SEED_B.hex() + "\n")
        self.key_b.chmod(0o600)

    def tearDown(self):
        self.td.cleanup()

    def sign(self, bundle, counter, out, key=None, state=None):
        argv = ["sign", "--key", str(key or self.key),
                "--bundle", str(bundle),
                "--release-counter", str(counter),
                "--out", str(out)]
        if state:
            argv += ["--counter-state", str(state)]
        return sign_mod.main(argv)

    # R-A2: crafted real-named non-bundle refuses everywhere
    def test_crafted_real_bundle_refused(self):
        evil = crafted_real(
            self.root / "mdeck-suite-9.3.10-rc1-slim.zip")
        with self.assertRaises(ValueError):
            sign_mod.bundle_identity(evil)
        with self.assertRaises(ValueError):
            sign_mod.make_signature(TEST_SEED, evil, 1)
        state = self.root / "counter.json"
        out = self.root / "evil.sig.json"
        self.assertEqual(
            self.sign(evil, 1, out, state=state), 2)
        self.assertFalse(out.exists())
        self.assertFalse(state.exists())
        # Traversal/symlink/FIFO entries refuse even synthetic
        for name, mode in (("../evil", 0o100644),
                           ("link", 0o120644),
                           ("fifo", 0o010644),
                           ("dir/", 0o040755)):
            path = self.root / ("x-%s.zip" % mode)
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("bundle-manifest.json", json.dumps(
                    {"bundle": "synthetic-sign", "format": 2}))
                info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = mode << 16
                z.writestr(info, b"x")
            with self.assertRaises(ValueError, msg=name):
                sign_mod.bundle_identity(path)
        # Real shipped bundles still sign + verify.
        out = self.root / "slim.sig.json"
        self.assertEqual(self.sign(SLIM, 1, out, state=state), 0)
        pub = sign_mod.public_key(TEST_SEED)
        self.assertEqual(sign_mod.main(
            ["verify", "--bundle", str(SLIM),
             "--signature", str(out),
             "--pubkey", pub.hex()]), 0)

    # R-A1: claim-before-envelope + per-key memory
    def test_counter_claim_ordering_and_per_key(self):
        state = self.root / "counter.json"
        # Pre-seeded state temp: no envelope, counter reusable
        # only after the stale temp is dealt with -- and the
        # failed attempt must not have signed anything.
        Path(str(state) + ".tmp").write_text("stale")
        victim = self.root / "victim"
        victim.write_text("VICTIM")
        out = self.root / "a.sig.json"
        self.assertEqual(self.sign(self.zip, 7, out,
                                   state=state), 2)
        self.assertFalse(out.exists())
        self.assertFalse(state.exists())
        Path(str(state) + ".tmp").unlink()
        # Claim succeeds, then envelope write is forced to
        # fail by pre-seeding the envelope temp AFTER the
        # pre-check would... pre-check catches it first, so
        # counter is not burned needlessly:
        os.symlink(victim, str(out) + ".tmp")
        self.assertEqual(self.sign(self.zip, 7, out,
                                   state=state), 2)
        self.assertEqual(victim.read_text(), "VICTIM")
        self.assertFalse(state.exists())
        Path(str(out) + ".tmp").unlink()
        self.assertEqual(self.sign(self.zip, 7, out,
                                   state=state), 0)
        # Same counter on a DIFFERENT bundle now refuses
        # (the R-A1 reuse-after-failure hole).
        other = make_zip(self.root / "other.zip")
        self.assertEqual(self.sign(
            other, 7, self.root / "b.sig.json", state=state), 2)
        # Rotated key gets its own entry; old key memory kept.
        self.assertEqual(self.sign(
            self.zip, 1, self.root / "c.sig.json",
            key=self.key_b, state=state), 0)
        recorded = sign_mod.read_counter_state(state)
        self.assertEqual(len(recorded["keys"]), 2)
        self.assertEqual(
            recorded["highest_release_counter"], 7)
        self.assertEqual(self.sign(
            self.zip, 7, self.root / "d.sig.json",
            state=state), 2)
        self.assertEqual(self.sign(
            self.zip, 8, self.root / "e.sig.json",
            state=state), 0)

    # R-A8: FIFO seed/pubkey refuse, never block
    def test_fifo_reads_refuse(self):
        fifo = self.root / "fifo"
        os.mkfifo(fifo)
        with self.assertRaises(ValueError):
            sign_mod._read_seed(fifo)
        with self.assertRaises(ValueError):
            sign_mod._read_pub(str(fifo))
        with self.assertRaises(ValueError):
            sign_mod.read_counter_state(fifo)
        with self.assertRaises(ValueError):
            sign_mod.bundle_identity(fifo)


if __name__ == "__main__":
    unittest.main()
