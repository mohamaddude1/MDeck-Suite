"""Phase 20 Team 3: porter evidence case-evasion, Go
bounded token, weak-undefined nm gates.

Host-only: no SDP, no real pair, no QNX compile claimed;
canonical 9.3.17-rc1 UNSIGNED, car 0/11, native QNX 0/15.
Weak-undefined gating is MDeck-added safety (OwlDrive
tools/build.sh:91 prints the aeabi count only).
"""
import copy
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


def _evidence(**over):
    ev = {k: copy.deepcopy(v) for k, v in pr.TEMPLATE.items()
          if not k.startswith("_")}
    ev.update(python_version="3.12.4", pillow_version="10.2.0",
              porter="porter", date="2026-12-14")
    ev.update(over)
    return ev


class TestPorterPhase20(unittest.TestCase):
    def test_capitalised_forbidden_source_refuses(self):
        for over in (
                {"pair_source": "Downloaded copy from the maintainer's HU"},
                {"pair_source": "SHARED copy from the maintainer's HU"},
                {"pair_source": "Public copy from the maintainer's HU"},
                {"pair_source": "Forum copy from the maintainer's HU"},
                {"pic_libgcc": "Bundled $QNX_HOST/"
                 + pr.PIC_LIBGCC_SUFFIX},
                {"pic_libgcc": "DOWNLOADED /x/"
                 + pr.PIC_LIBGCC_SUFFIX},
                {"libscreen": "absent; Bundled copy"},
                {"libscreen": "absent; Downloaded copy"},
                {"libscreen": "HU-dump link input, Shared"}):
            ok, problems = pr.validate_evidence(_evidence(**over))
            self.assertFalse(ok, over)
            self.assertTrue(problems, over)

    def test_never_bundled_exemption_still_case_insensitive(self):
        for over in (
                {"pair_source":
                 "porter copy from the maintainer's HU, never Bundled"},
                {"pair_source":
                 "porter copy from the maintainer's HU, NOT REDISTRIBUTED"},
                {}):
            ok, problems = pr.validate_evidence(_evidence(**over))
            self.assertTrue(ok, (over, problems))

    def test_go_version_bounded_token(self):
        def probe(go_out):
            def run(argv, capture_output, text, timeout):
                class R:
                    stdout = go_out
                    stderr = ""
                    returncode = 0
                return R()
            report = pr.host_probe(
                which=lambda name: "/fake/" + name
                if name == "go" else None,
                run=run, env={})
            return {i["id"]: i for i in report["items"]}["go"]

        self.assertTrue(
            probe("go version go1.27.3 linux/amd64")["ready"])
        for out in ("go version go1.27.3.1 linux/amd64",
                    "go version go1.27.30 linux/amd64",
                    "go version go11.27.3 linux/amd64"):
            self.assertFalse(probe(out)["ready"], out)


class TestNmWeakUndefined(unittest.TestCase):
    def _build(self, root, body):
        src = root / "probe.c"
        src.write_text(body)
        so = root / "libMDeckCodes.so"
        r = subprocess.run(
            ["cc", "-shared", "-fPIC", "-fvisibility=hidden",
             "-Wl,--allow-shlib-undefined",
             "-o", str(so), str(src)],
            capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return so

    @unittest.skipUnless(shutil.which("cc") and shutil.which("nm")
                         and shutil.which("make"),
                         "cc/nm/make absent")
    def test_weak_undefined_refuses_make_and_cmake_gates(self):
        with tempfile.TemporaryDirectory() as td:
            so = self._build(Path(td), (
                "extern int mdeck_missing(void) "
                "__attribute__((weak));\n"
                "extern int __aeabi_idiv(int, int) "
                "__attribute__((weak));\n"
                "__attribute__((visibility(\"default\"))) "
                "void *pluginAppInfo(void) {\n"
                "  if (mdeck_missing) "
                "return (void *)mdeck_missing;\n"
                "  if (__aeabi_idiv) "
                "return (void *)__aeabi_idiv;\n"
                "  return 0; }\n"))
            undef = subprocess.run(
                ["nm", "-D", "-u", str(so)],
                capture_output=True, text=True).stdout
            # The probe really is weak-undefined (type w), the
            # shape that passed every gate pre-Phase-20.
            self.assertIn(" w mdeck_missing", undef)
            self.assertIn(" w __aeabi_idiv", undef)
            r = subprocess.run(
                ["make", "-C", str(NATIVE), "nm-gate",
                 "SO=%s" % so],
                capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("unlinked mdeck_", r.stdout + r.stderr)
            if shutil.which("cmake"):
                r = subprocess.run(
                    ["cmake", "-DNM=%s" % shutil.which("nm"),
                     "-DSO=%s" % so, "-P",
                     str(NATIVE / "cmake/nm_gate.cmake")],
                    capture_output=True, text=True)
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("unlinked mdeck_",
                              r.stdout + r.stderr)

    @unittest.skipUnless(shutil.which("cc") and shutil.which("nm")
                         and shutil.which("make"),
                         "cc/nm/make absent")
    def test_clean_stub_still_passes_make_gate(self):
        with tempfile.TemporaryDirectory() as td:
            so = self._build(Path(td), (
                "__attribute__((visibility(\"default\"))) "
                "void *pluginAppInfo(void) { return 0; }\n"))
            r = subprocess.run(
                ["make", "-C", str(NATIVE), "nm-gate",
                 "SO=%s" % so],
                capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("nm gate OK", r.stdout)

    def test_gate_needles_pin_weak_shape_counts_unchanged(self):
        audit = nr.audit_native()
        self.assertEqual(len(audit["makefile_gates"]), 28)
        self.assertEqual(len(audit["cmake_gates"]), 23)
        needles = [n for _label, n in nr.MAKEFILE_GATES]
        self.assertIn("[Uw][[:space:]]+__aeabi_", needles)
        makefile = (NATIVE / "Makefile").read_text()
        # nm-gate x2 + qnx-stub x2, all weak-aware.
        self.assertEqual(
            makefile.count("[[:space:]][Uw][[:space:]]+"), 4)
        cmake_gate = (NATIVE / "cmake/nm_gate.cmake").read_text()
        self.assertEqual(cmake_gate.count("[ \\t][Uw][ \\t]+"), 2)


if __name__ == "__main__":
    unittest.main()
