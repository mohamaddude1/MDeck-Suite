"""Phase 14 porter readiness gate tests. Evidence only:
no SDP, no pair, no build is claimed or attempted."""
import copy
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from release_core import porter_readiness as pr  # noqa: E402


def good_evidence(**over):
    ev = {k: copy.deepcopy(v)
          for k, v in pr.TEMPLATE.items()
          if not k.startswith("_")}
    ev.update(python_version="3.12.4", pillow_version="10.2.0",
              porter="porter", date="2026-12-14")
    ev.update(over)
    return ev


class TestPorterEvidence(unittest.TestCase):
    def test_good_evidence_ok(self):
        ok, problems = pr.validate_evidence(good_evidence())
        self.assertTrue(ok, problems)

    def test_wrong_pair_hash_refuses(self):
        pair = dict(pr.EXPECTED_PAIR)
        pair["libAppFramework.A.so"] = "0" * 64
        ok, problems = pr.validate_evidence(
            good_evidence(framework_pair_sha256=pair))
        self.assertFalse(ok)
        self.assertTrue(any("pair" in p for p in problems))

    def test_bundled_pair_refuses(self):
        ok, problems = pr.validate_evidence(good_evidence(
            pair_bundled_or_redistributed=True))
        self.assertFalse(ok)
        self.assertTrue(any("never be bundled" in p
                            for p in problems))

    def test_sdp8_and_wrong_go_refuse(self):
        self.assertFalse(pr.validate_evidence(
            good_evidence(sdp_version="8.0"))[0])
        self.assertFalse(pr.validate_evidence(
            good_evidence(go_version="1.22"))[0])
        self.assertFalse(pr.validate_evidence(
            good_evidence(qcc_targets=["gcc_ntoarmv7le"]))[0])

    def test_template_placeholders_refuse(self):
        ev = {k: v for k, v in pr.TEMPLATE.items()
              if not k.startswith("_")}
        self.assertFalse(pr.validate_evidence(ev)[0])

    def test_evidence_shape_strict_phase15(self):
        # D-M5 probes: libscreen, pair source, version shapes,
        # real date, type-strict version.
        ev = good_evidence()
        del ev["libscreen"]
        self.assertFalse(pr.validate_evidence(ev)[0])
        for over in (
                {"libscreen": "bundled and redistributed"},
                {"pair_source": "downloaded from a forum"},
                {"python_version": "banana"},
                {"pillow_version": "banana"},
                {"date": "2026-99-99"},
                {"version": True}):
            ok, problems = pr.validate_evidence(
                good_evidence(**over))
            self.assertFalse(ok, over)
            self.assertTrue(problems, over)
        ok, problems = pr.validate_evidence(good_evidence(
            libscreen="HU dump link input only, never bundled"))
        self.assertTrue(ok, problems)

    def test_read_evidence_duplicate_symlink_oversize(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            dup = root / "dup.json"
            dup.write_text('{"kind":"x","kind":"y"}')
            with self.assertRaises(ValueError):
                pr.read_evidence(dup)
            good = root / "good.json"
            good.write_text("{}")
            link = root / "link.json"
            link.symlink_to(good)
            with self.assertRaises(ValueError):
                pr.read_evidence(link)
            big = root / "big.json"
            big.write_bytes(b" " * (pr.MAX_EVIDENCE_BYTES + 1))
            with self.assertRaises(ValueError):
                pr.read_evidence(big)

    def test_host_probe_presence_is_not_ready(self):
        import tempfile
        from pathlib import Path

        class R:
            def __init__(self, out):
                self.stdout, self.stderr, self.returncode = out, "", 0  # P17 D16-02

        def fake_run(argv, **_kw):
            if argv[0].endswith("qcc"):
                return R("qcc version 8.0.0")
            return R("go version go1.22.0 linux/amd64")

        with tempfile.TemporaryDirectory() as td:
            pair_dir = Path(td)
            for name in pr.EXPECTED_PAIR:
                (pair_dir / name).write_bytes(b"wrong pair")
            report = pr.host_probe(
                frameworks_dir=pair_dir,
                which=lambda name: "/fake/" + name,
                run=fake_run)
            self.assertFalse(report["ready"])
            by_id = {i["id"]: i for i in report["items"]}
            for item in ("sdp-qcc", "framework-pair", "go"):
                self.assertFalse(by_id[item]["ready"], item)
                self.assertIn("unverified",
                              by_id[item]["detail"], item)

        def good_run(argv, **_kw):
            if argv[0].endswith("qcc"):
                return R("gcc_ntoarmv7le 4.4.2")
            return R("go version go1.27.3 linux/amd64")

        with tempfile.TemporaryDirectory() as td:
            pair_dir = Path(td)
            # Hash-correct pair cannot be fabricated without
            # the real bytes; absent pair stays not ready even
            # with correct qcc/go versions.
            report = pr.host_probe(
                frameworks_dir=pair_dir,
                which=lambda name: "/fake/" + name,
                run=good_run)
            by_id = {i["id"]: i for i in report["items"]}
            self.assertTrue(by_id["sdp-qcc"]["ready"])
            self.assertTrue(by_id["go"]["ready"])
            self.assertFalse(by_id["framework-pair"]["ready"])
            self.assertFalse(report["ready"])

    def test_qcc_version_bounded_token_phase16(self):
        # R-L1: substring lookalikes are not 4.4.2.
        for out in ("qcc 14.4.20", "qcc 4.4.20", "qcc 14.4.2",
                    "qcc 4.4.2.1", "qcc 1.4.4.2",
                    "qcc 8.0.0 evaluation", ""):
            self.assertFalse(pr._qcc_reports_442(out), out)
        for out in ("gcc_ntoarmv7le 4.4.2",
                    "qcc 4.4.2,gcc_ntoarmv7le",
                    "qcc (4.4.2)", "version 4.4.2."):
            self.assertTrue(pr._qcc_reports_442(out), out)

        class R:
            def __init__(self, out):
                self.stdout, self.stderr, self.returncode = out, "", 0  # P17 D16-02

        import tempfile
        for version, ready in (("14.4.20", False),
                               ("4.4.20", False),
                               ("4.4.2", True)):
            def fake_run(argv, _v=version, **_kw):
                if argv[0].endswith("qcc"):
                    return R("qcc " + _v)
                return R("go version go1.27.3 linux/amd64")
            with tempfile.TemporaryDirectory() as td:
                report = pr.host_probe(
                    frameworks_dir=td,
                    which=lambda name: "/fake/" + name,
                    run=fake_run)
            by_id = {i["id"]: i for i in report["items"]}
            self.assertEqual(by_id["sdp-qcc"]["ready"], ready,
                             version)
            self.assertEqual(by_id["sdp-qcc"]["verified"], ready,
                             version)

    def test_host_probe_shape_and_honest_tier(self):
        report = pr.host_probe()
        self.assertEqual(
            [i["id"] for i in report["items"]],
            ["sdp-qcc", "framework-pair", "pic-libgcc",
             "go", "pillow"])  # Phase 19 pic-libgcc item
        self.assertIn("0/15", report["tier"])
        # This box has no qcc/pair/go: NOT READY is correct.
        # (If a future porter box has them, ready flips and
        # this assertion must be revisited deliberately.)
        self.assertFalse(report["ready"])


if __name__ == "__main__":
    unittest.main()
