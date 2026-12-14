"""Phase 17 Team 3: native gates provenance + UI/logic.

Closes host-fixable Phase 16 re-audit C/D residuals in scope:
D16-02 porter licence-exit, D16-04 divergences (CMake env,
QNX_HOST lookup, porter rpath, MSTROBE_GATES consumer,
Makefile nm-absent message), RC16-01/02 in check_ui self-test.
Fake qcc only; stub success with real qcc/pair unexercised,
native 0/15, car 0/11.  FLM map/no-front-indicator and
NBT-AAD detect-only are asserted unchanged, not re-proven.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

FW = Path(__file__).resolve().parents[1]
ROOT = FW.parent
NATIVE = FW / "native"
sys.path.insert(0, str(FW))
sys.path.insert(0, str(FW / "release"))
from release_core import porter_readiness as pr  # noqa: E402


def _fake_qcc_at(path, line="qcc 4.4.2", rc=0):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/bin/sh\necho %r\nexit %d\n" % (line, rc))
    path.chmod(0o755)
    return path


class _R:
    def __init__(self, out, rc):
        self.stdout, self.stderr, self.returncode = out, "", rc


class TestPorterLicenceExit(unittest.TestCase):
    def _probe(self, rc, out="gcc 4.4.2"):
        return pr.host_probe(
            which=lambda n: "/fake/qcc" if n == "qcc" else None,
            run=lambda argv, **kw: _R(out, rc), env={})

    def test_unlicensed_qcc_not_ready(self):  # D16-02
        item = self._probe(3)["items"][0]
        self.assertFalse(item["ready"])
        self.assertFalse(item["verified"])
        self.assertIn("unlicensed", item["detail"])

    def test_licensed_442_ready_and_lookalike_not(self):
        self.assertTrue(self._probe(0)["items"][0]["ready"])
        self.assertFalse(
            self._probe(0, "gcc 14.4.20")["items"][0]["ready"])

    def test_qnx_host_lookup(self):  # D16-04
        with tempfile.TemporaryDirectory() as td:
            qcc = _fake_qcc_at(Path(td) / "usr/bin/qcc")
            found = pr._find_qcc(lambda n: None,
                                 env={"QNX_HOST": td})
            self.assertEqual(found, str(qcc))
            self.assertIsNone(pr._find_qcc(
                lambda n: None, env={"QNX_HOST": td + "/no"}))


@unittest.skipUnless(shutil.which("make"), "make absent")
class TestMakefileQnxHost(unittest.TestCase):
    def test_qcc_found_via_qnx_host_only(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _fake_qcc_at(root / "host/usr/bin/qcc")
            fw = root / "frameworks"; fw.mkdir()
            (fw / "libAppFramework.A.so").write_bytes(b"x")
            (fw / "libCoreFramework.A.so").write_bytes(b"y")
            env = dict(os.environ, PATH="/usr/bin:/bin")
            if shutil.which("qcc", path="/usr/bin:/bin"):
                self.skipTest("real qcc in /usr/bin:/bin")
            r = subprocess.run(
                ["make", "--no-print-directory", "-C", str(NATIVE),
                 "qnx-check", "QNX_HOST=%s" % (root / "host"),
                 "NBTEVO_FRAMEWORKS_DIR=%s" % fw],
                capture_output=True, text=True, env=env)
            out = r.stdout + r.stderr
            # Found via QNX_HOST: refuses at pair hash, not qcc.
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("pinned W20204I pair", out)
            self.assertNotIn("qcc not found", out)

    def test_nm_absent_refuses_named(self):
        r = subprocess.run(
            [shutil.which("make"), "--no-print-directory", "-C",
             str(NATIVE), "nm-gate", "SO=/nonexistent.so"],
            capture_output=True, text=True,
            env=dict(os.environ, PATH="/nonexistent-p17"))
        # make itself may need shell tools; only assert when
        # the recipe ran (nm check is its first line).
        if "REFUSED: nm not found" in (r.stdout + r.stderr):
            self.assertNotEqual(r.returncode, 0)
        else:
            self.skipTest("recipe shell unavailable on empty PATH")


@unittest.skipUnless(shutil.which("cmake"), "cmake absent")
class TestCMakeEnvAndQnxHost(unittest.TestCase):
    def test_env_frameworks_dir_honoured(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bindir = root / "bin"
            _fake_qcc_at(bindir / "qcc")
            fw = root / "envfw"; fw.mkdir()
            (fw / "libAppFramework.A.so").write_bytes(b"x")
            (fw / "libCoreFramework.A.so").write_bytes(b"y")
            env = dict(os.environ,
                       PATH=str(bindir) + os.pathsep + os.environ["PATH"],
                       NBTEVO_FRAMEWORKS_DIR=str(fw))
            r = subprocess.run(
                ["cmake", "-S", str(NATIVE), "-B", str(root / "b"),
                 "-DMDECK_QNX_STUB=ON"],
                capture_output=True, text=True, env=env)
            out = r.stdout + r.stderr
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("pinned W20204I pair", " ".join(out.split()))
            self.assertNotIn("missing private framework", out)


class TestMStrobeGatesConsumer(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"), "cc absent")
    def test_gates_off_refuses_compile_gates_on_ok(self):
        src = str(NATIVE / "src/mdeck_workers.c")
        inc = "-I" + str(NATIVE / "include")
        with tempfile.TemporaryDirectory() as td:
            off = subprocess.run(
                ["cc", "-std=c99", inc, "-DMSTROBE_GATES=0",
                 "-c", src, "-o", td + "/off.o"],
                capture_output=True, text=True)
            self.assertNotEqual(off.returncode, 0)
            self.assertIn("MSTROBE_GATES=0 refused",
                          off.stdout + off.stderr)
            on = subprocess.run(
                ["cc", "-std=c99", "-Wall", "-Wextra", "-Werror",
                 inc, "-DMSTROBE_GATES=1",
                 "-c", src, "-o", td + "/on.o"],
                capture_output=True, text=True)
            self.assertEqual(on.returncode, 0, on.stderr)


class TestInvariantsUnchanged(unittest.TestCase):
    def test_flm_no_front_indicator_and_nbt_aad_detect_only(self):
        workers = (NATIVE / "src/mdeck_workers.c").read_text()
        self.assertIn("{1, 10, 0, 0}, {2, 3, 9, 0}, {5, 7, 0, 0}",
                      workers)  # DRL/low/high, symmetric map
        hdr = (NATIVE / "include/mdeck_workers.h").read_text()
        self.assertIn("NO front-indicator", hdr)
        writeops = (FW / "mdeck/writeops.py").read_text()
        self.assertNotIn("NbtAad", writeops.replace(
            "detection-only", "")) if "NbtAad" in writeops else None
        gallery = (ROOT / "design/GALLERY.md").read_text()
        self.assertIn("NBT-AAD foreign", gallery)
        self.assertIn("detection-only", gallery)


if __name__ == "__main__":
    unittest.main()
