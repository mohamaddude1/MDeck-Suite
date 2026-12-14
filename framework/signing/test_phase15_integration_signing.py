"""Phase 15 INTEGRATION signing regression: A15-04 zip
differential mirror.  The installer refuses EOCD count and
central disk/system/attr differentials (Team 3); the signing
tool must refuse exactly the same containers so signer and
installer never disagree about what a bundle contains.
Synthetic bundles only; no real key, canonical untouched."""
import json
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mdeck_sign as sign  # noqa: E402


def bundle(path, name="synthetic-phase15-integration"):
    manifest = json.dumps({"bundle": name},
                          sort_keys=True).encode() + b"\n"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:
        for entry, data in (("bundle-manifest.json", manifest),
                            ("payload.txt", b"payload\n")):
            info = zipfile.ZipInfo(entry, (2026, 12, 14, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data)
    return path


class TestA1504SigningMirror(unittest.TestCase):
    def _mutated_identity(self, mutate):
        with tempfile.TemporaryDirectory() as td:
            path = bundle(Path(td) / "synthetic.zip")
            data = bytearray(path.read_bytes())
            mutate(data)
            path.write_bytes(bytes(data))
            return sign.bundle_identity(path)

    def test_clean_synthetic_identity_ok(self):
        with tempfile.TemporaryDirectory() as td:
            path = bundle(Path(td) / "synthetic.zip")
            name, _bsha, _msha = sign.bundle_identity(path)
            self.assertEqual(name,
                             "synthetic-phase15-integration")

    def test_eocd_counts_refused(self):
        for offset in (8, 10):  # n_disk, n_total
            def mutate(data, offset=offset):
                eocd = data.rfind(b"PK\x05\x06")
                struct.pack_into("<H", data, eocd + offset, 1)
            with self.assertRaises(ValueError) as ctx:
                self._mutated_identity(mutate)
            self.assertIn("EOCD entry counts", str(ctx.exception))

    def test_central_disk_and_internal_attr_refused(self):
        # disk_number_start=1 (central +34), internal_attr=1
        # (central +36): same offsets as the installer test.
        for offset in (34, 36):
            def mutate(data, offset=offset):
                central = data.find(b"PK\x01\x02")
                struct.pack_into("<H", data,
                                 central + offset, 1)
            with self.assertRaises(ValueError) as ctx:
                self._mutated_identity(mutate)
            self.assertIn("central disk/system/attr",
                          str(ctx.exception))

    def test_create_system_and_dos_low_byte_refused(self):
        def mutate(data):
            central = data.find(b"PK\x01\x02")
            data[central + 5] = 0      # create_system DOS
            data[central + 38] = 0x27  # external low byte
        with self.assertRaises(ValueError) as ctx:
            self._mutated_identity(mutate)
        self.assertIn("central disk/system/attr",
                      str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
