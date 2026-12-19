"""Phase 20 FIX1 signing mirror (audit A A20A-04):
real-bundle outer mode pinned to the shipped census
0100644 in bundle_identity (installer parity), envelope/
pin format type-strict int.  Throwaway seed only; no real
key, canonical 9.3.17-rc1 bundles UNSIGNED, ceremony and
counter allocation still the maintainer's decision.  No dist rebuild:
mutated copies live in scratch with their own sha256.
"""
import hashlib
import json
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "installable-routes"))
import mdeck_sign as sign  # noqa: E402
from test_phase10_fix import make_bundle  # noqa: E402

DIST_SLIM = (HERE.parent / "installable-routes" / "dist"
             / "mdeck-suite-9.3.17-rc1-slim.zip")
SEED = bytes([7]) * 32
PUB = sign.public_key(SEED)


def mutate_central_mode(data, entry, mode):
    blob = bytearray(data)
    eocd = len(blob) - 22
    cd = struct.unpack("<I", blob[eocd + 16:eocd + 20])[0]
    while blob[cd:cd + 4] == b"PK\x01\x02":
        nlen, elen, clen = struct.unpack(
            "<HHH", blob[cd + 28:cd + 34])
        name = bytes(blob[cd + 46:cd + 46 + nlen]).decode()
        if name == entry:
            struct.pack_into("<I", blob, cd + 38, mode << 16)
            return bytes(blob)
        cd += 46 + nlen + elen + clen
    raise AssertionError("entry not found: " + entry)


class Phase20Fix1Signing(unittest.TestCase):
    # A20A-04 (1) mirror: executable INSTALL.md refuses
    # bundle_identity / make_signature / check_signature;
    # canonical identity is exact; synthetic keeps bound.
    def test_census_mode_mirror(self):
        bundle, bsha, _msha = sign.bundle_identity(DIST_SLIM)
        self.assertEqual(bundle, "mdeck-suite-9.3.17-rc1-slim")
        self.assertEqual(
            bsha, hashlib.sha256(
                DIST_SLIM.read_bytes()).hexdigest())
        sig = sign.make_signature(SEED, DIST_SLIM, 1)
        ok, _reason = sign.check_signature(
            sig, DIST_SLIM, expected_pub=PUB)
        self.assertTrue(ok)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for mode in (0o100755, 0o100600):
                out = root / DIST_SLIM.name
                out.write_bytes(mutate_central_mode(
                    DIST_SLIM.read_bytes(), "INSTALL.md",
                    mode))
                with self.assertRaises(
                        ValueError, msg=oct(mode)) as cm:
                    sign.bundle_identity(out)
                self.assertIn("mode 0100644",
                              str(cm.exception))
                with self.assertRaises(
                        ValueError, msg=oct(mode)):
                    sign.make_signature(SEED, out, 1)
                ok, reason = sign.check_signature(
                    sig, out, expected_pub=PUB)
                self.assertFalse(ok, oct(mode))
                self.assertIn("0100644", reason)
            # Synthetic rehearsal bundle, executable entry:
            # bounded-mode rule, identity + signing work.
            synth = make_bundle(root / "s.zip")
            with zipfile.ZipFile(synth) as z:
                entries = {n: z.read(n)
                           for n in z.namelist()}
            out = root / "synth755.zip"
            with zipfile.ZipFile(out, "w",
                                 zipfile.ZIP_DEFLATED) as z:
                for name in sorted(entries):
                    info = zipfile.ZipInfo(
                        name, date_time=(1980, 1, 1, 0, 0, 0))
                    info.create_system = 3
                    info.external_attr = (
                        0o100755 if name == "installer.py"
                        else 0o100644) << 16
                    info.compress_type = zipfile.ZIP_DEFLATED
                    z.writestr(info, entries[name])
            self.assertEqual(
                sign.bundle_identity(out)[0], "synthetic-fix")
            self.assertEqual(
                sign.make_signature(SEED, out, 1)["format"], 1)

    # A20A-04 (3): format true/1.0 refuses sign-side too
    # (already type-strict; pinned here for parity with
    # the installer fix).
    def test_format_true_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            zip_path = make_bundle(Path(td) / "b.zip")
            sig = sign.make_signature(SEED, zip_path, 1)
            for fmt in (1, True, 1.0, "1"):
                ok, _reason = sign.check_signature(
                    dict(sig, format=fmt), zip_path,
                    expected_pub=PUB)
                self.assertEqual(
                    ok, type(fmt) is int, repr(fmt))
            pin = sign.pin_dict(PUB)
            for fmt in (1, True, 1.0):
                text = json.dumps(dict(pin, format=fmt))
                if type(fmt) is int:
                    self.assertEqual(sign._read_pub(text), PUB)
                else:
                    with self.assertRaises(
                            ValueError, msg=repr(fmt)):
                        sign._read_pub(text)

    # A20A-04 (2): nested CONIN$/CONOUT$ refusal reaches
    # the signing path through validate_real_bundle's
    # shared installer checker (no second checker here).
    def test_nested_conin_via_validate(self):
        sys.path.insert(
            0, str(HERE.parent / "installable-routes"))
        import installer
        self.assertTrue(
            installer._nested_name_unsafe("CONIN$"))
        self.assertTrue(
            installer._nested_name_unsafe("dir/conout$.txt"))
        self.assertFalse(
            installer._nested_name_unsafe("COM10"))


if __name__ == "__main__":
    unittest.main()
