"""Phase 16 Team 3: native/UI build gates.

R-M1 CMake mirror of Makefile M6, R-L1 bounded qcc 4.4.2
token (porter + Makefile + CMake), R-L3 textual-audit
string/trailing-comment stripping + M6/CMake gate needles.
Fake qcc probes only: no SDP, no pair, no build is claimed;
the stub success path stays unexercised without the real
pinned pair (its sha256 cannot be fabricated), native 0/15.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

FW = Path(__file__).resolve().parents[1]
NATIVE = FW / "native"
sys.path.insert(0, str(FW))
sys.path.insert(0, str(FW / "release"))
from mdeck import native_readiness as nr  # noqa: E402
from release_core import porter_readiness as pr  # noqa: E402

BANNER = "QNX STUB link-shape only"
PAYLOAD_REFUSAL = "REFUSED: no real QNX payload build exists yet"


def _fake_qcc(root, version_line, exit_code=0):
    bindir = root / "bin"
    bindir.mkdir(exist_ok=True)
    qcc = bindir / "qcc"
    qcc.write_text("#!/bin/sh\necho %r\nexit %d\n"
                   % (version_line, exit_code))
    qcc.chmod(0o755)
    return bindir


def _dummy_pair(root):
    fw = root / "frameworks"
    fw.mkdir(exist_ok=True)
    (fw / "libAppFramework.A.so").write_bytes(b"dummy app")
    (fw / "libCoreFramework.A.so").write_bytes(b"dummy core")
    return fw


def _env(bindir=None):
    env = dict(os.environ)
    if bindir is not None:
        env["PATH"] = str(bindir) + os.pathsep + env["PATH"]
    return env


class TestBoundedQccToken(unittest.TestCase):
    def test_porter_token_variants(self):
        for out in ("14.4.20", "4.4.20", "14.4.2", "4.4.2.1",
                    "1.4.4.2", "8.0.0 evaluation"):
            self.assertFalse(pr._qcc_reports_442(out), out)
        for out in ("gcc_ntoarmv7le 4.4.2",
                    "4.4.2,gcc_ntoarmv7le", "(4.4.2)"):
            self.assertTrue(pr._qcc_reports_442(out), out)


@unittest.skipUnless(shutil.which("make"), "make absent")
class TestMakefileQnxCheckFakeQcc(unittest.TestCase):
    def _qnx_check(self, version_line, exit_code=0, pair=True):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bindir = _fake_qcc(root, version_line, exit_code)
            fw = _dummy_pair(root) if pair else root / "absent"
            r = subprocess.run(
                ["make", "--no-print-directory", "-C", str(NATIVE),
                 "qnx-check",
                 "NBTEVO_FRAMEWORKS_DIR=%s" % fw],
                capture_output=True, text=True, env=_env(bindir))
            return r.returncode, " ".join((r.stdout + r.stderr).split())

    def test_lookalike_versions_refuse_at_version_gate(self):
        for v in ("qcc 14.4.20", "qcc 4.4.20", "qcc 4.4.2.1",
                  "qcc 8.0.0 evaluation"):
            rc, out = self._qnx_check(v)
            self.assertNotEqual(rc, 0, v)
            self.assertIn("does not report 4.4.2", out, v)
            self.assertNotIn("pinned W20204I pair", out, v)

    def test_exact_version_refuses_at_pair_hash(self):
        for v in ("gcc_ntoarmv7le 4.4.2",
                  "qcc 4.4.2,gcc_ntoarmv7le"):
            rc, out = self._qnx_check(v)
            self.assertNotEqual(rc, 0, v)
            self.assertIn("pinned W20204I pair", out, v)

    def test_unlicensed_and_missing_pair_refuse(self):
        rc, out = self._qnx_check("qcc 4.4.2", exit_code=3)
        self.assertNotEqual(rc, 0)
        self.assertIn("unlicensed", out)
        rc, out = self._qnx_check("qcc 4.4.2", pair=False)
        self.assertNotEqual(rc, 0)
        self.assertIn("missing private framework", out)


@unittest.skipUnless(shutil.which("cmake"), "cmake absent")
class TestCMakeMirrorFakeQcc(unittest.TestCase):
    def _configure(self, root, version_line, options,
                   pair=True, exit_code=0, bindir=True):
        env = _env(_fake_qcc(root, version_line, exit_code)
                   if bindir else None)
        if not bindir:
            # No qcc anywhere: strip PATH to system dirs, which
            # carry cmake's own tools but no qcc on this box;
            # skip the assertion if a real qcc lives there.
            if shutil.which("qcc", path="/usr/bin:/bin"):
                self.skipTest("real qcc in /usr/bin:/bin")
            env["PATH"] = "/usr/bin:/bin"
        fw = _dummy_pair(root) if pair else root / "absent"
        build = root / "build"
        r = subprocess.run(
            ["cmake", "-S", str(NATIVE), "-B", str(build)]
            + options
            + ["-DNBTEVO_FRAMEWORKS_DIR=%s" % fw],
            capture_output=True, text=True, env=env)
        produced = list(build.rglob("libMDeckCodes.so")) \
            if build.exists() else []
        return (r.returncode,
                " ".join((r.stdout + r.stderr).split()), produced)

    def test_qnx_wrong_toolchain_refuses_no_stub_produced(self):
        # The R-M1 probe: fake qcc + dummy pair used to
        # configure+build the stub with zero warnings.
        for v in ("qcc 8.0.0 evaluation", "qcc 14.4.20",
                  "qcc 4.4.20", "qcc 4.4.2.1"):
            with tempfile.TemporaryDirectory() as td:
                rc, out, produced = self._configure(
                    Path(td), v, ["-DMDECK_QNX=ON"])
            self.assertNotEqual(rc, 0, v)
            self.assertIn("does not report 4.4.2", out, v)
            self.assertEqual(produced, [], v)

    def test_qnx_exact_version_dummy_pair_refuses_hash(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out, produced = self._configure(
                Path(td), "gcc_ntoarmv7le 4.4.2",
                ["-DMDECK_QNX=ON"])
        self.assertNotEqual(rc, 0)
        self.assertIn("pinned W20204I pair", out)
        self.assertEqual(produced, [])

    def test_stub_banner_then_gates_refuse(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out, produced = self._configure(
                Path(td), "qcc 14.4.20", ["-DMDECK_QNX_STUB=ON"])
        self.assertNotEqual(rc, 0)
        self.assertIn(BANNER, out)
        self.assertIn("NOT a payload", out)
        self.assertIn("does not report 4.4.2", out)
        self.assertEqual(produced, [])
        with tempfile.TemporaryDirectory() as td:
            rc, out, produced = self._configure(
                Path(td), "qcc 4.4.2,gcc_ntoarmv7le",
                ["-DMDECK_QNX_STUB=ON"])
        self.assertNotEqual(rc, 0)
        self.assertIn(BANNER, out)
        self.assertIn("pinned W20204I pair", out)
        self.assertEqual(produced, [])

    def test_no_qcc_unlicensed_missing_pair_refuse(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out, _ = self._configure(
                Path(td), "", ["-DMDECK_QNX=ON"], bindir=False)
        self.assertNotEqual(rc, 0)
        self.assertIn("REFUSED: qcc not found", out)
        with tempfile.TemporaryDirectory() as td:
            rc, out, _ = self._configure(
                Path(td), "qcc 4.4.2", ["-DMDECK_QNX_STUB=ON"],
                exit_code=3)
        self.assertNotEqual(rc, 0)
        self.assertIn("unlicensed", out)
        with tempfile.TemporaryDirectory() as td:
            rc, out, _ = self._configure(
                Path(td), "qcc 4.4.2", ["-DMDECK_QNX_STUB=ON"],
                pair=False)
        self.assertNotEqual(rc, 0)
        self.assertIn("missing private framework", out)

    def test_refusal_and_banner_text_parity_with_makefile(self):
        cmake = (NATIVE / "CMakeLists.txt").read_text()
        make = (NATIVE / "Makefile").read_text()
        for text in (PAYLOAD_REFUSAL, BANNER,
                     "do not stage or install",
                     "MDeck-native QNX remains 0/15",
                     "does not report 4.4.2",
                     "pinned W20204I pair"):
            self.assertIn(text, cmake, text)
            self.assertIn(text, make, text)
        # MDECK_QNX is the refusing payload mode; the stub is a
        # separate, explicitly named option.
        self.assertIn("option(MDECK_QNX_STUB", cmake)
        self.assertIn("if(MDECK_QNX)", cmake)


@unittest.skipUnless(shutil.which("cmake") and shutil.which("cc")
                     and shutil.which("nm"),
                     "cmake/cc/nm absent")
class TestNmGateScript(unittest.TestCase):
    def _gate(self, root, source):
        src = root / "probe.c"
        src.write_text(source)
        so = root / "libMDeckCodes.so"
        r = subprocess.run(
            ["cc", "-shared", "-fPIC", "-fvisibility=hidden",
             "-Wl,--exclude-libs,ALL",
             "-Wl,-soname,libMDeckCodes.so",
             "-o", str(so), str(src)],
            capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = subprocess.run(
            ["cmake", "-DNM=%s" % shutil.which("nm"),
             "-DSO=%s" % so, "-P",
             str(NATIVE / "cmake" / "nm_gate.cmake")],
            capture_output=True, text=True)
        return r.returncode, " ".join((r.stdout + r.stderr).split())

    def test_sole_export_passes_extra_export_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._gate(
                Path(td),
                "__attribute__((visibility(\"default\"))) "
                "void *pluginAppInfo(void) { return 0; }\n")
        self.assertEqual(rc, 0, out)
        self.assertIn("nm gate OK", out)
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._gate(
                Path(td),
                "__attribute__((visibility(\"default\"))) "
                "void *pluginAppInfo(void) { return 0; }\n"
                "__attribute__((visibility(\"default\"))) "
                "int mw_extra(void) { return 1; }\n")
        self.assertNotEqual(rc, 0)
        self.assertIn("want exactly", out)


class TestNativeAuditTextualGates(unittest.TestCase):
    def test_string_literal_declares_nothing(self):
        self.assertEqual(
            nr._declared('"mw_fake(int);" int mw_real(int);'),
            {"mw_real"})
        self.assertEqual(
            nr._harness_used('"mw_fake(1);" mw_real(1);'),
            {"mw_real"})
        self.assertEqual(
            nr._defined('"int mw_fake(int) { return 0; }"\n'
                        "int mw_real(int) { return 1; }\n"),
            {"mw_real"})
        # Harness kinds legitimately live in strcmp strings.
        self.assertEqual(
            nr._harness_kinds('strcmp(kind, "scan_plan")'),
            {"scan_plan"})

    def test_trailing_comment_is_not_a_gate(self):
        stripped = nr._strip_hash_comments(
            "FOO=bar # -V4.4.2,gcc_ntoarmv7le\n"
            "# full-line -V4.4.2,gcc_ntoarmv7le\n"
            'echo "kept # inside quotes" # dropped\n')
        self.assertNotIn("-V4.4.2", stripped)
        self.assertIn("kept # inside quotes", stripped)
        self.assertNotIn("dropped", stripped)

    def test_m6_and_cmake_gate_needles_all_present(self):
        audit = nr.audit_native()
        self.assertEqual(len(audit["makefile_gates"]), 28)  # +2 P17, +4 P19
        self.assertEqual(len(audit["cmake_gates"]), 23)  # +4 P17, +1 P18, +5 P19
        for gates in (audit["makefile_gates"],
                      audit["cmake_gates"]):
            self.assertTrue(
                all(g["present"] for g in gates),
                [g for g in gates if not g["present"]])
        self.assertEqual(audit["checklist_counts"],
                         {"pass": 4, "gap": 0, "blocked": 5})
        self.assertIn("string literals", audit["audit_method"])


if __name__ == "__main__":
    unittest.main()
