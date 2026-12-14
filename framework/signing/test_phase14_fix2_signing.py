"""Phase 14 FIX2 signing tests (A14-A6 revocation/pin in
verify + A14-A2 zip anchoring).  Throwaway seed only; no real
key, canonical bundles untouched and UNSIGNED."""
import binascii
import json
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mdeck_sign as sign  # noqa: E402

SEED = bytes(range(32))


def synthetic_bundle(path):
    manifest = json.dumps(
        {"bundle": "synthetic-fix2-signing"},
        sort_keys=True).encode() + b"\n"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:
        for name, data in (("bundle-manifest.json", manifest),
                           ("payload.txt", b"payload\n")):
            info = zipfile.ZipInfo(name, (2026, 12, 14, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            z.writestr(info, data)
    return path


def _shifted_eocd(raw, cd_offset):
    orig = struct.unpack("<IHHHHIIH", raw[-22:])
    return raw[:-22] + struct.pack(
        "<IHHHHIIH", orig[0], orig[1], orig[2], orig[3],
        orig[4], orig[5], cd_offset, 0)


class Phase14Fix2Signing(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name)
        self.zip = synthetic_bundle(self.root / "b.zip")
        self.sig = sign.make_signature(SEED, self.zip, 1)
        self.pub = sign.public_key(SEED)

    def tearDown(self):
        self.td.cleanup()

    def test_verify_empty_slots_self_consistency(self):
        # Real installer slots are empty (UNSIGNED era) and are
        # now checked, not ignored.
        self.assertEqual(sign._installer_pin_slots(),
                         ((), frozenset()))
        ok, reason = sign.check_signature(self.sig, self.zip)
        self.assertTrue(ok, reason)
        self.assertIn("self-consistency only", reason)
        self.assertIn("slots empty", reason)
        ok, reason = sign.check_signature(
            self.sig, self.zip,
            expected_fingerprint=sign.fingerprint(self.pub))
        self.assertTrue(ok, reason)
        self.assertIn("authenticated by trusted key", reason)

    def test_verify_revoked_key_refuses(self):
        slots = ((), frozenset({sign.key_id(self.pub)}))
        with mock.patch.object(sign, "_installer_pin_slots",
                               return_value=slots):
            ok, reason = sign.check_signature(
                self.sig, self.zip,
                expected_fingerprint=sign.fingerprint(self.pub))
        self.assertFalse(ok)
        self.assertIn("REVOKED", reason)

    def test_verify_non_pinned_key_refuses(self):
        other = sign.public_key(bytes(range(32, 64)))
        slots = ((other.hex(),), frozenset())
        with mock.patch.object(sign, "_installer_pin_slots",
                               return_value=slots):
            ok, reason = sign.check_signature(
                self.sig, self.zip,
                expected_fingerprint=sign.fingerprint(self.pub))
        self.assertFalse(ok)
        self.assertIn("not in installer PINNED_PUBKEYS_HEX",
                      reason)

    def test_verify_embedded_pinned_key_authenticates(self):
        slots = ((self.pub.hex(),), frozenset())
        with mock.patch.object(sign, "_installer_pin_slots",
                               return_value=slots):
            ok, reason = sign.check_signature(self.sig, self.zip)
        self.assertTrue(ok, reason)
        self.assertIn("installer-embedded pinned key", reason)
        self.assertNotIn("self-consistency only", reason)

    def test_verify_no_installer_labels_pin_consistency(self):
        with mock.patch.object(sign, "_installer_pin_slots",
                               return_value=None):
            ok, reason = sign.check_signature(
                self.sig, self.zip,
                expected_fingerprint=sign.fingerprint(self.pub))
        self.assertTrue(ok, reason)
        self.assertIn("pin/revocation NOT checked", reason)
        self.assertIn("pin-consistency only", reason)

    def test_pin_slot_parser(self):
        fake = self.root / "installer.py"
        fake.write_text(
            "PINNED_PUBKEYS_HEX = (%r,)\n"
            "REVOKED_KEY_IDS = frozenset({%r})\n"
            % (self.pub.hex(), "a" * 16))
        self.assertEqual(
            sign._installer_pin_slots(fake),
            ((self.pub.hex(),), frozenset({"a" * 16})))
        fake.write_text(
            "PINNED_PUBKEYS_HEX = load_pins()\n"
            "REVOKED_KEY_IDS = frozenset()\n")
        with self.assertRaises(ValueError):
            sign._installer_pin_slots(fake)
        fake.write_text("PINNED_PUBKEYS_HEX = ('zz',)\n"
                        "REVOKED_KEY_IDS = frozenset()\n")
        with self.assertRaises(ValueError):
            sign._installer_pin_slots(fake)
        self.assertIsNone(sign._installer_pin_slots(
            self.root / "missing-installer.py"))

    def test_zip_gap_and_fake_first_refuse(self):
        raw = self.zip.read_bytes()
        _sig, _d, _cd, _n1, _n2, cd_size, cd_offset, _c = \
            struct.unpack("<IHHHHIIH", raw[-22:])
        gap = self.root / "gap.zip"
        gap.write_bytes(_shifted_eocd(
            raw[:cd_offset] + b"X" * 256 + raw[cd_offset:],
            cd_offset + 256))
        with self.assertRaises(ValueError):
            sign.bundle_identity(gap)
        name, data = b"evil.sh", b"evil\n"
        header = struct.pack(
            "<IHHHHHIIIHH", 0x04034B50, 20, 0, 0, 0, 0,
            binascii.crc32(data), len(data), len(data),
            len(name), 0) + name + data
        shift = len(header)
        cd = bytearray(raw[cd_offset:cd_offset + cd_size])
        pos = 0
        while pos < len(cd):
            nlen, elen, clen = struct.unpack_from(
                "<HHH", cd, pos + 28)
            (offset,) = struct.unpack_from("<I", cd, pos + 42)
            struct.pack_into("<I", cd, pos + 42, offset + shift)
            pos += 46 + nlen + elen + clen
        fake = self.root / "fake.zip"
        fake.write_bytes(_shifted_eocd(
            header + raw[:cd_offset] + bytes(cd) + raw[-22:],
            cd_offset + shift))
        with self.assertRaises(ValueError):
            sign.bundle_identity(fake)


if __name__ == "__main__":
    unittest.main()
