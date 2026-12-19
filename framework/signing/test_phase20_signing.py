"""Phase 20 Team 3 signing: counter-state read type
strictness (int key_id) and signer/installer claim parity
on one shared state file (same lock, same format).

Throwaway seed only; no real key, canonical 9.3.17-rc1
bundles UNSIGNED, C02 allocation still the maintainer's decision.
Installer source hardening is bundle-affecting; coordinator
integration rebuilds/bumps before it ships in a bundle.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "installable-routes"))
import installer  # noqa: E402
import mdeck_sign as sign  # noqa: E402

SEED = bytes(range(32))
PUB = sign.public_key(SEED)
KEY_ID = sign.key_id(PUB)


class Phase20CounterParity(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name)
        self.state = self.root / "counter.json"

    def tearDown(self):
        self.td.cleanup()

    def test_int_key_id_v1_refuses_both_readers(self):
        self.state.write_text(json.dumps({
            "format": 1, "kind": "mdeck-counter-state",
            "signing_key_id": 1234567890123456,
            "highest_release_counter": 5, "bundle": "b"}))
        with self.assertRaises(ValueError):
            sign.read_counter_state(self.state)
        with self.assertRaises(SystemExit):
            installer.read_counter_state(self.state)

    def test_signer_then_installer_claim_same_file(self):
        sign.write_counter_state(self.state, PUB, 5, "slim")
        # Installer advances the same key; signer memory and
        # installer memory are one file, one format.
        self.assertTrue(installer.write_counter_state(
            self.state,
            {"signed": True, "signing_key_id": KEY_ID,
             "release_counter": 6}, "full"))
        for reader in (sign.read_counter_state,
                       installer.read_counter_state):
            keys = reader(self.state)["keys"]
            self.assertEqual(
                keys[KEY_ID]["highest_release_counter"], 6)
        # Signer now refuses reuse of the installer-claimed
        # counter, exactly as its own claim would.
        with self.assertRaises(ValueError):
            sign.write_counter_state(self.state, PUB, 6, "slim")
        self.assertEqual(sorted(p.name for p in
                                self.root.iterdir()),
                         ["counter.json"])

    def test_shared_lock_file_blocks_both_sides(self):
        lock = self.root / "counter.json.lock"
        lock.write_text("held\n")
        with self.assertRaises(ValueError):
            sign.write_counter_state(self.state, PUB, 5, "slim")
        with self.assertRaises(SystemExit):
            installer.write_counter_state(
                self.state,
                {"signed": True, "signing_key_id": KEY_ID,
                 "release_counter": 5}, "slim")
        self.assertEqual(lock.read_text(), "held\n")
        self.assertFalse(self.state.exists())


if __name__ == "__main__":
    unittest.main()
