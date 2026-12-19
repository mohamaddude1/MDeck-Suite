"""Phase 19 signing counter-state claim hardening +
A19A-02 outer-container mirror (integration).

Throwaway seed only; no real key, canonical bundles UNSIGNED,
C02 allocation still the maintainer's decision (nothing decided here).
write_counter_state must refuse bad library inputs before
disk, never write a state its own reader refuses, cap the
serialised state, and serialise concurrent claims.
"""
import json
import sys
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import counter_plan as cp  # noqa: E402
import mdeck_sign as sign  # noqa: E402

SEED = bytes(range(32))
PUB = sign.public_key(SEED)


def synthetic_bundle(path):
    manifest = json.dumps(
        {"bundle": "synthetic-phase19-signing"},
        sort_keys=True).encode() + b"\n"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:
        for name, data in (("bundle-manifest.json", manifest),
                           ("payload.txt", b"payload\n")):
            info = zipfile.ZipInfo(name, (2026, 12, 14, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            z.writestr(info, data)
    return path


class Phase19CounterClaim(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name)
        self.state = self.root / "counter.json"

    def tearDown(self):
        self.td.cleanup()

    def _leftovers(self):
        return sorted(p.name for p in self.root.iterdir())

    def test_invalid_claims_refuse_before_disk(self):
        bad = [
            (PUB, "5", "synthetic"), (PUB, True, "synthetic"),
            (PUB, -1, "synthetic"),
            (PUB, sign.MAX_RELEASE_COUNTER + 1, "synthetic"),
            (PUB, 5.0, "synthetic"), (PUB, None, "synthetic"),
            (PUB, 5, ""), (PUB, 5, None), (PUB, 5, 123),
            (PUB, 5, "x" * 257),
            (b"short", 5, "synthetic"), (b"", 5, "synthetic"),
            (None, 5, "synthetic"),
            ("ab" * 32, 5, "synthetic"),
        ]
        for pub, counter, bundle in bad:
            with self.assertRaises(ValueError,
                                   msg=(pub, counter, bundle)):
                sign.write_counter_state(
                    self.state, pub, counter, bundle)
            self.assertEqual(self._leftovers(), [],
                             (pub, counter, bundle))

    def test_invalid_claim_leaves_existing_state_unchanged(self):
        sign.write_counter_state(self.state, PUB, 2, "synthetic")
        before = self.state.read_bytes()
        with self.assertRaises(ValueError):
            sign.write_counter_state(self.state, PUB, "3",
                                     "synthetic")
        self.assertEqual(self.state.read_bytes(), before)
        self.assertEqual(self._leftovers(), ["counter.json"])

    def test_valid_claim_bounds_and_lock_released(self):
        # Format bound is 0..MAX (signed-updates design);
        # counter_plan start >= 1 is the separate C02 rule.
        state = sign.write_counter_state(
            self.state, PUB, 0, "synthetic")
        self.assertEqual(
            state["keys"][sign.key_id(PUB)]
            ["highest_release_counter"], 0)
        self.assertEqual(self._leftovers(), ["counter.json"])
        self.assertEqual(
            sign.read_counter_state(self.state)
            ["highest_release_counter"], 0)
        plan = {k: v for k, v in cp.TEMPLATE.items()
                if not k.startswith("_")}
        plan.update(date="2026-12-14", start_counter=0,
                    floor_counter=0)
        self.assertFalse(cp.validate_plan(plan)[0])
        sign.write_counter_state(
            self.state, PUB, sign.MAX_RELEASE_COUNTER,
            "synthetic")
        self.assertEqual(self._leftovers(), ["counter.json"])
        with self.assertRaises(ValueError):
            sign.write_counter_state(
                self.state, PUB, sign.MAX_RELEASE_COUNTER,
                "synthetic")  # reuse of the max refuses

    def test_stale_lock_refuses_state_unchanged(self):
        sign.write_counter_state(self.state, PUB, 2, "synthetic")
        before = self.state.read_bytes()
        lock = self.root / "counter.json.lock"
        lock.write_text("stale\n")
        with self.assertRaises(ValueError) as ctx:
            sign.write_counter_state(self.state, PUB, 3,
                                     "synthetic")
        self.assertIn("lock", str(ctx.exception))
        self.assertEqual(self.state.read_bytes(), before)
        self.assertTrue(lock.exists())  # never silently broken

    def test_concurrent_same_counter_exactly_one_claims(self):
        barrier = threading.Barrier(2)
        results = []

        def claim():
            barrier.wait(timeout=10)
            try:
                sign.write_counter_state(
                    self.state, PUB, 7, "synthetic")
                results.append("ok")
            except ValueError:
                results.append("refused")

        threads = [threading.Thread(target=claim)
                   for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=30)
        self.assertEqual(sorted(results), ["ok", "refused"])
        self.assertEqual(
            sign.read_counter_state(self.state)
            ["highest_release_counter"], 7)
        self.assertEqual(self._leftovers(), ["counter.json"])

    def test_oversized_serialised_state_refuses(self):
        # Existing entries may carry long bundle labels (the
        # reader only requires non-empty); adding one more
        # must not write a state over the read cap.
        keys = {"%016x" % i: {
                    "highest_release_counter": 1,
                    "bundle": "b" * 1010}  # existing 16383 B, +1 key exceeds cap
                for i in range(15)}
        self.state.write_text(json.dumps(
            {"format": 2, "kind": "mdeck-counter-state",
             "keys": keys}, indent=1, sort_keys=True) + "\n")
        self.assertLessEqual(
            len(self.state.read_bytes()),
            sign.MAX_COUNTER_STATE_BYTES)
        before = self.state.read_bytes()
        with self.assertRaises(ValueError) as ctx:
            sign.write_counter_state(self.state, PUB, 1,
                                     "synthetic")
        self.assertIn("read cap", str(ctx.exception))
        self.assertEqual(self.state.read_bytes(), before)
        self.assertEqual(self._leftovers(), ["counter.json"])

    def test_cli_sign_reuse_refuses_no_envelope(self):
        bundle = synthetic_bundle(self.root / "b.zip")
        key = self.root / "throwaway.key"
        key.write_text(SEED.hex() + "\n")
        key.chmod(0o600)
        out1, out2 = self.root / "1.sig.json", \
            self.root / "2.sig.json"
        rc = sign.main(["sign", "--key", str(key),
                        "--bundle", str(bundle),
                        "--release-counter", "5",
                        "--counter-state", str(self.state),
                        "--out", str(out1)])
        self.assertEqual(rc, 0)
        self.assertTrue(out1.exists())
        rc = sign.main(["sign", "--key", str(key),
                        "--bundle", str(bundle),
                        "--release-counter", "5",
                        "--counter-state", str(self.state),
                        "--out", str(out2)])
        self.assertEqual(rc, 2)
        self.assertFalse(out2.exists())
        self.assertNotIn("counter.json.lock", self._leftovers())
        self.assertNotIn("counter.json.tmp", self._leftovers())


    def test_a19a02_outer_container_mirror(self):
        # Local version/time differential refuses (synthetic).
        base = synthetic_bundle(self.root / "b.zip").read_bytes()
        sign.bundle_identity(self.root / "b.zip")
        for off, val in ((4, 45), (10, 0x1234)):
            mut = bytearray(base)
            mut[off:off + 2] = val.to_bytes(2, "little")
            path = self.root / ("mut%d.zip" % off)
            path.write_bytes(bytes(mut))
            with self.assertRaises(ValueError):
                sign.bundle_identity(path)
        # Real mdeck-suite name: exact shipped census pinned.
        def real_bundle(path, date=(1980, 1, 1, 0, 0, 0),
                        method=zipfile.ZIP_DEFLATED):
            manifest = json.dumps(
                {"bundle": "mdeck-suite-9.3.17-rc1-slim"},
                sort_keys=True).encode() + b"\n"
            with zipfile.ZipFile(path, "w", method) as z:
                for name, data in (
                        ("bundle-manifest.json", manifest),
                        ("payload.txt", b"payload\n")):
                    info = zipfile.ZipInfo(name, date)
                    info.external_attr = 0o100644 << 16
                    info.compress_type = method
                    z.writestr(info, data)
            return path
        sign.bundle_identity(real_bundle(self.root / "r.zip"))
        with self.assertRaises(ValueError):  # retimed census
            sign.bundle_identity(real_bundle(
                self.root / "r2.zip", date=(2026, 12, 14, 0, 0, 0)))
        with self.assertRaises(ValueError):  # stored, not deflate
            sign.bundle_identity(real_bundle(
                self.root / "r3.zip", method=zipfile.ZIP_STORED))
        # Consistent local+central version 45 refuses.
        raw = bytearray((self.root / "r.zip").read_bytes())
        raw[4:6] = (45).to_bytes(2, "little")
        cd = raw.index(b"PK\x01\x02")
        raw[cd + 6:cd + 8] = (45).to_bytes(2, "little")
        path = self.root / "r4.zip"
        path.write_bytes(bytes(raw))
        with self.assertRaises(ValueError):
            sign.bundle_identity(path)


if __name__ == "__main__":
    unittest.main()
