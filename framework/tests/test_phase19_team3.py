"""Phase 19 Team 3: native/signing framework robustness.

Host-fixable Phase 18 residuals only: PIC libgcc/__aeabi gate
(OwlDrive-only basis), licence-flake qcc -V retry (CalgonDD
mtools only, adapted/narrowed to the probe), CMake runtime
soname symlink + QNX env parity, porter pic_libgcc evidence.
Fake qcc / dummy pair / copied-tree stub rehearsal only: no
SDP, no real pair, no QNX compile is claimed; canonical
9.3.17-rc1 UNSIGNED, car 0/11, native QNX 0/15.
"""
import copy
import hashlib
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
from mdeck import native_readiness as nr  # noqa: E402
from release_core import porter_readiness as pr  # noqa: E402


def lines(rel):
    return (ROOT / rel).read_text(errors="replace").splitlines()


def cited(rel, lo, hi, *tokens):
    ls = lines(rel)
    assert 1 <= lo <= hi <= len(ls), (rel, lo, hi)
    text = "\n".join(ls[lo - 1:hi])
    for tok in tokens:
        assert tok in text, (rel, lo, hi, tok)
    return text


def _flaky_qcc(root, fails, version="qcc 4.4.2"):
    """Fake qcc: -V exits 3 for the first `fails` calls
    (counted in a file), then prints version, exit 0.
    fails=99 means always unlicensed."""
    bindir = root / "bin"
    bindir.mkdir(exist_ok=True)
    count = root / "qcc-count"
    qcc = bindir / "qcc"
    qcc.write_text(
        "#!/bin/sh\n"
        "n=$(cat %s 2>/dev/null || echo 0)\n"
        "n=$((n + 1)); echo $n > %s\n"
        "if [ $n -le %d ]; then echo licence-flake >&2; "
        "exit 3; fi\n"
        "echo %r\n" % (count, count, fails, version))
    qcc.chmod(0o755)
    return bindir, count


def _dummy_pair(root):
    fw = root / "frameworks"
    fw.mkdir(exist_ok=True)
    (fw / "libAppFramework.A.so").write_bytes(b"dummy app")
    (fw / "libCoreFramework.A.so").write_bytes(b"dummy core")
    return fw


def _env(bindir=None, **extra):
    env = dict(os.environ)
    if bindir is not None:
        env["PATH"] = str(bindir) + os.pathsep + env["PATH"]
    env.update(extra)
    return env


class TestProvenanceCitations(unittest.TestCase):
    OWL = "repos/dds-owldrive-mg1/tools/build.sh"
    CAL = "repos/Custom-ID6-Apps/source/native/build.sh"
    IDD = "repos/iDriveDeck/source/native/build.sh"
    MTOOLS = ("repos/Custom-ID6-Apps/source/native/mtools/"
              "build_mtools.sh")

    def test_libgcc_owl_only_and_aeabi_print_only(self):
        cited(self.OWL, 32, 33, "PIC libgcc.a", "__aeabi",
              "QNX_LIBGCC", "pic/libgcc.a")
        cited(self.OWL, 83, 85, "--exclude-libs,ALL",
              "-lm -lsocket", "$LIBGCC")
        cited(self.OWL, 90, 93, "__aeabi", "printf", "aeabi=")
        # CalgonDD/iDriveDeck main builds: no libgcc, no qccr.
        for rel in (self.CAL, self.IDD):
            text = "\n".join(lines(rel))
            self.assertNotIn("libgcc", text, rel)
            self.assertNotIn("qccr", text, rel)
            self.assertNotIn("__aeabi", text, rel)

    def test_licence_retry_mtools_only(self):
        cited(self.MTOOLS, 23, 23, "qccr()",
              "licence check sometimes fails once")
        cited(self.OWL, 132, 132, "qcc -V", "not found/licensed")

    def test_soname_and_env_upstream(self):
        for rel in (self.CAL, self.IDD):
            cited(rel, 4, 8, "QNX_HOST:-", "QNX_TARGET:-",
                  "QNX_CONFIGURATION:-", "NBTEVO_RUNTIME_DIR:-")
            cited(rel, 14, 18, "libm.so:libm.so.2",
                  "libsocket.so:libsocket.so.3",
                  "libstdc++.so:libstdc++.so.6", "ln -sf")
        cited(self.OWL, 16, 18, "QNX_HOST:-", "QNX_TARGET:-",
              "QNX_CONFIGURATION:-")


@unittest.skipUnless(shutil.which("make"), "make absent")
class TestMakefileLicenceRetry(unittest.TestCase):
    def _qnx_check(self, root, fails, version="qcc 4.4.2",
                   **env_extra):
        bindir, count = _flaky_qcc(root, fails, version)
        fw = _dummy_pair(root)
        r = subprocess.run(
            ["make", "--no-print-directory", "-C", str(NATIVE),
             "qnx-check", "NBTEVO_FRAMEWORKS_DIR=%s" % fw],
            capture_output=True, text=True,
            env=_env(bindir, **env_extra))
        n = int(count.read_text()) if count.exists() else 0
        return r.returncode, " ".join(
            (r.stdout + r.stderr).split()), n

    def test_flaky_licence_recovers_then_pair_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out, n = self._qnx_check(Path(td), fails=2)
        self.assertNotEqual(rc, 0)
        self.assertIn("pinned W20204I pair", out)
        self.assertNotIn("unlicensed", out)
        self.assertEqual(n, 3)

    def test_always_unlicensed_refuses_after_3(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out, n = self._qnx_check(Path(td), fails=99)
        self.assertNotEqual(rc, 0)
        self.assertIn("unlicensed after 3 attempts", out)
        self.assertEqual(n, 3)

    def test_wrong_version_exit0_not_retried(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out, n = self._qnx_check(
                Path(td), fails=0, version="qcc 14.4.20")
        self.assertNotEqual(rc, 0)
        self.assertIn("does not report 4.4.2", out)
        self.assertEqual(n, 1)

    def test_empty_qnx_env_means_default(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            fw = _dummy_pair(root)
            env = _env(QNX_HOST="", QNX_TARGET="",
                       QNX_CONFIGURATION="",
                       PATH="/usr/bin:/bin")
            if shutil.which("qcc", path="/usr/bin:/bin"):
                self.skipTest("real qcc in /usr/bin:/bin")
            r = subprocess.run(
                ["make", "--no-print-directory", "-C",
                 str(NATIVE), "qnx-check",
                 "NBTEVO_FRAMEWORKS_DIR=%s" % fw],
                capture_output=True, text=True, env=env)
            out = r.stdout + r.stderr
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(
            "QNX_HOST=/opt/qnx650/host/linux/x86/usr/bin", out)


@unittest.skipUnless(shutil.which("make") and shutil.which("cc")
                     and shutil.which("nm"),
                     "make/cc/nm absent")
class TestMakefileStubRehearsalFakeQcc(unittest.TestCase):
    """Copied-tree qnx-stub with fake qcc + PAIR_HASHES
    override + dummy libgcc/runtime.  Proves Makefile link
    shape/gates only -- NOT a QNX compile, NOT a payload."""

    def _tree(self, root, aeabi=False):
        tree = root / "native"
        shutil.copytree(NATIVE / "src", tree / "src")
        shutil.copytree(NATIVE / "include", tree / "include")
        shutil.copy(NATIVE / "Makefile", tree / "Makefile")
        fw = _dummy_pair(tree)
        runtime = tree / "runtime"
        runtime.mkdir()
        for name in pr.EXPECTED_SONAMES:
            (runtime / name).write_bytes(b"runtime " + name.encode())
        libgcc = root / "pic" / "libgcc.a"
        libgcc.parent.mkdir()
        libgcc.write_bytes(b"dummy pic libgcc")
        # Host .so the fake qcc "links": sole export, with or
        # without an undefined __aeabi_* reference.
        src = root / "probe.c"
        if aeabi:
            src.write_text(
                "extern int __aeabi_idiv(int, int);\n"
                "__attribute__((visibility(\"default\"))) "
                "void *pluginAppInfo(void) "
                "{ return (void *)(long)__aeabi_idiv(4, 2); }\n")
        else:
            src.write_text(
                "__attribute__((visibility(\"default\"))) "
                "void *pluginAppInfo(void) { return 0; }\n")
        fake_so = root / "fake.so"
        r = subprocess.run(
            ["cc", "-shared", "-fPIC", "-fvisibility=hidden",
             "-Wl,--exclude-libs,ALL",
             "-Wl,--allow-shlib-undefined",
             "-Wl,-soname,libMDeckCodes.so",
             "-o", str(fake_so), str(src)],
            capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        log = root / "qcc.log"
        bindir = root / "bin"
        bindir.mkdir()
        qcc = bindir / "qcc"
        qcc.write_text(
            "#!/bin/sh\n"
            "echo \"ARGS:$* ENV:$QNX_HOST|$QNX_TARGET|"
            "$QNX_CONFIGURATION\" >> %s\n"
            "if [ \"$1\" = \"-V\" ]; then echo 'qcc 4.4.2'; "
            "exit 0; fi\n"
            "out=''; shared=0; prev=''\n"
            "for a in \"$@\"; do\n"
            "  if [ \"$prev\" = \"-o\" ]; then out=$a; fi\n"
            "  if [ \"$a\" = \"-shared\" ]; then shared=1; fi\n"
            "  prev=$a\n"
            "done\n"
            "if [ $shared -eq 1 ]; then cp %s \"$out\"; "
            "else : > \"$out\"; fi\n" % (log, fake_so))
        qcc.chmod(0o755)
        hashes = " ".join(
            "%s:%s" % (name, hashlib.sha256(
                (fw / name).read_bytes()).hexdigest())
            for name in ("libAppFramework.A.so",
                         "libCoreFramework.A.so"))
        return tree, bindir, libgcc, hashes, log

    def _stub(self, tree, bindir, libgcc, hashes, **extra):
        args = ["make", "--no-print-directory", "-C", str(tree),
                "qnx-stub", "PAIR_HASHES=%s" % hashes,
                "NBTEVO_FRAMEWORKS_DIR=frameworks",
                "NBTEVO_RUNTIME_DIR=runtime",
                "QNX_LIBGCC=%s" % libgcc,
                "QNX_NM=%s" % shutil.which("nm")]
        args += ["%s=%s" % kv for kv in extra.items()]
        r = subprocess.run(args, capture_output=True, text=True,
                           env=_env(bindir))
        return r.returncode, r.stdout + r.stderr

    def test_stub_links_libgcc_sonames_absolute(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            tree, bindir, libgcc, hashes, log = self._tree(root)
            rc, out = self._stub(tree, bindir, libgcc, hashes)
            self.assertEqual(rc, 0, out)
            self.assertIn("QNX STUB link-shape only", out)
            self.assertIn("NOT a payload", out)
            for name, versioned in (
                    ("libm.so", "libm.so.2"),
                    ("libsocket.so", "libsocket.so.3"),
                    ("libstdc++.so", "libstdc++.so.6")):
                link = tree / "out-qnx" / name
                self.assertTrue(link.is_symlink(), name)
                target = os.readlink(link)
                self.assertTrue(os.path.isabs(target), target)
                self.assertTrue(link.exists(), name)
                self.assertEqual(Path(target).name, versioned)
            log_text = log.read_text()
            self.assertIn(str(libgcc), log_text)
            self.assertIn(
                "ENV:/opt/qnx650/host/linux/x86|"
                "/opt/qnx650/target/qnx6|/etc/qnx", log_text)
            # Stale link removal: runtime soname disappears.
            (tree / "runtime/libsocket.so.3").unlink()
            rc, out = self._stub(tree, bindir, libgcc, hashes)
            self.assertEqual(rc, 0, out)
            self.assertIn("runtime libsocket.so.3 absent", out)
            self.assertFalse(
                (tree / "out-qnx/libsocket.so").is_symlink())

    def test_stub_missing_libgcc_refuses_before_compile(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            tree, bindir, libgcc, hashes, log = self._tree(root)
            rc, out = self._stub(tree, bindir,
                                 root / "nope/libgcc.a", hashes)
            self.assertNotEqual(rc, 0)
            self.assertIn("REFUSED: PIC libgcc.a not found", out)
            self.assertFalse(
                (tree / "out-qnx/libMDeckCodes.so").exists())

    def test_stub_undefined_aeabi_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            tree, bindir, libgcc, hashes, log = self._tree(
                root, aeabi=True)
            rc, out = self._stub(tree, bindir, libgcc, hashes)
            self.assertNotEqual(rc, 0)
            self.assertIn("undefined __aeabi_", out)
            self.assertNotIn("QNX STUB link-shape only:", out)

    def test_stub_runtime_dir_entry_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            tree, bindir, libgcc, hashes, log = self._tree(root)
            (tree / "runtime/libm.so.2").unlink()
            (tree / "runtime/libm.so.2").mkdir()
            rc, out = self._stub(tree, bindir, libgcc, hashes)
            self.assertNotEqual(rc, 0)
            self.assertIn("present but not a", out)
            self.assertIn("regular file", out)


@unittest.skipUnless(shutil.which("cmake"), "cmake absent")
class TestCMakePhase19(unittest.TestCase):
    def _configure(self, root, fails, version="qcc 4.4.2",
                   **env_extra):
        bindir, count = _flaky_qcc(root, fails, version)
        fw = _dummy_pair(root)
        r = subprocess.run(
            ["cmake", "-S", str(NATIVE), "-B", str(root / "b"),
             "-DMDECK_QNX_STUB=ON",
             "-DNBTEVO_FRAMEWORKS_DIR=%s" % fw],
            capture_output=True, text=True,
            env=_env(bindir, **env_extra))
        n = int(count.read_text()) if count.exists() else 0
        return (r.returncode,
                " ".join((r.stdout + r.stderr).split()), n)

    def test_flaky_licence_recovers_then_pair_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out, n = self._configure(Path(td), fails=2)
        self.assertNotEqual(rc, 0)
        self.assertIn("pinned W20204I pair", out)
        self.assertEqual(n, 3)

    def test_always_unlicensed_and_wrong_version(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out, n = self._configure(Path(td), fails=99)
        self.assertNotEqual(rc, 0)
        self.assertIn("unlicensed after 3 attempts", out)
        self.assertEqual(n, 3)
        with tempfile.TemporaryDirectory() as td:
            rc, out, n = self._configure(
                Path(td), fails=0, version="qcc 14.4.20")
        self.assertNotEqual(rc, 0)
        self.assertIn("does not report 4.4.2", out)
        self.assertEqual(n, 1)

    def test_empty_qnx_env_defaults(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out, n = self._configure(
                Path(td), fails=0, QNX_HOST="", QNX_TARGET="",
                QNX_CONFIGURATION="")
        self.assertNotEqual(rc, 0)
        self.assertIn("pinned W20204I pair", out)

    def _script(self, root, body):
        script = root / "probe.cmake"
        script.write_text(
            'include("%s/cmake/runtime_links.cmake")\n%s\n'
            % (NATIVE, body))
        r = subprocess.run(["cmake", "-P", str(script)],
                           capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def test_runtime_links_module(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            rt, link_dir = root / "runtime", root / "links"
            rt.mkdir()
            for name in pr.EXPECTED_SONAMES:
                (rt / name).write_bytes(b"x")
            rc, out = self._script(
                root, 'mdeck_qnx_runtime_links("%s" "%s")'
                % (rt, link_dir))
            self.assertEqual(rc, 0, out)
            for name in ("libm.so", "libsocket.so",
                         "libstdc++.so"):
                link = link_dir / name
                self.assertTrue(link.is_symlink(), name)
                self.assertTrue(
                    os.path.isabs(os.readlink(link)), name)
                self.assertTrue(link.exists(), name)
            # Absent soname: stale link removed, NOTE printed.
            (rt / "libm.so.2").unlink()
            rc, out = self._script(
                root, 'mdeck_qnx_runtime_links("%s" "%s")'
                % (rt, link_dir))
            self.assertEqual(rc, 0, out)
            self.assertIn("libm.so.2 absent", out)
            self.assertFalse((link_dir / "libm.so").is_symlink())
            # Present-but-directory refuses.
            (rt / "libm.so.2").mkdir()
            rc, out = self._script(
                root, 'mdeck_qnx_runtime_links("%s" "%s")'
                % (rt, link_dir))
            self.assertNotEqual(rc, 0)
            self.assertIn("not a regular file",
                          " ".join(out.split()))

    @unittest.skipUnless(shutil.which("cc") and shutil.which("nm"),
                         "cc/nm absent")
    def test_nm_gate_aeabi_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "probe.c"
            src.write_text(
                "extern int __aeabi_idiv(int, int);\n"
                "__attribute__((visibility(\"default\"))) "
                "void *pluginAppInfo(void) "
                "{ return (void *)(long)__aeabi_idiv(4, 2); }\n")
            so = root / "libMDeckCodes.so"
            r = subprocess.run(
                ["cc", "-shared", "-fPIC",
                 "-fvisibility=hidden",
                 "-Wl,--allow-shlib-undefined",
                 "-o", str(so), str(src)],
                capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            r = subprocess.run(
                ["cmake", "-DNM=%s" % shutil.which("nm"),
                 "-DSO=%s" % so, "-P",
                 str(NATIVE / "cmake/nm_gate.cmake")],
                capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("undefined __aeabi_",
                          r.stdout + r.stderr)


class TestPorterPhase19(unittest.TestCase):
    def _evidence(self, **over):
        ev = {k: copy.deepcopy(v)
              for k, v in pr.TEMPLATE.items()
              if not k.startswith("_")}
        ev.update(python_version="3.12.4",
                  pillow_version="10.2.0", porter="porter",
                  date="2026-12-14")
        ev.update(over)
        return ev

    def test_pic_libgcc_evidence(self):
        self.assertTrue(
            pr.validate_evidence(self._evidence())[0])
        ev = self._evidence()
        del ev["pic_libgcc"]
        ok, problems = pr.validate_evidence(ev)
        self.assertFalse(ok)
        self.assertTrue(any("pic_libgcc" in p for p in problems))
        for bad in ("downloaded pic/libgcc.a",
                    "/opt/qnx650/pic/libgcc.a",
                    "libgcc.a", "", None, 42):
            self.assertFalse(pr.validate_evidence(
                self._evidence(pic_libgcc=bad))[0], bad)
        self.assertTrue(pr.validate_evidence(self._evidence(
            pic_libgcc="QNX_LIBGCC=/sdp/4.4.2/pic/libgcc.a"))[0])
        self.assertTrue(pr.validate_evidence(self._evidence(
            pic_libgcc="C:\\QNX650\\host\\win32\\x86\\usr\\lib\\"
                       "gcc\\arm-unknown-nto-qnx6.5.0eabi\\"
                       "4.4.2\\pic\\libgcc.a"))[0])

    def test_soname_target_duplicates_refuse(self):
        self.assertFalse(pr.validate_evidence(self._evidence(
            runtime_sonames=list(pr.EXPECTED_SONAMES)
            + ["libm.so.2"]))[0])
        self.assertFalse(pr.validate_evidence(self._evidence(
            runtime_sonames=list(pr.EXPECTED_SONAMES) + [42]))[0])
        self.assertFalse(pr.validate_evidence(self._evidence(
            qcc_targets=["gcc_ntoarmv7le",
                         "gcc_ntoarmv7le_gpp",
                         "gcc_ntoarmv7le"]))[0])

    def test_host_probe_retry_and_libgcc(self):
        class R:
            def __init__(self, out, rc):
                self.stdout, self.stderr = out, ""
                self.returncode = rc

        calls = []

        def flaky(argv, **kw):
            calls.append(argv)
            if len(calls) <= 2:
                return R("licence flake", 3)
            return R("gcc_ntoarmv7le 4.4.2", 0)

        with tempfile.TemporaryDirectory() as td:
            libgcc = Path(td) / "libgcc.a"
            libgcc.write_bytes(b"x")
            report = pr.host_probe(
                frameworks_dir=td,
                which=lambda n: "/fake/qcc" if n == "qcc"
                else None,
                run=flaky, env={"QNX_LIBGCC": str(libgcc)})
        by_id = {i["id"]: i for i in report["items"]}
        self.assertTrue(by_id["sdp-qcc"]["ready"])
        self.assertEqual(len(calls), 3)
        self.assertTrue(by_id["pic-libgcc"]["ready"])
        self.assertFalse(report["ready"])  # pair/go absent

        calls.clear()

        def wrong(argv, **kw):
            calls.append(argv)
            return R("qcc 14.4.20", 0)

        with tempfile.TemporaryDirectory() as td:
            report = pr.host_probe(
                frameworks_dir=td,
                which=lambda n: "/fake/qcc" if n == "qcc"
                else None,
                run=wrong, env={"QNX_HOST": td})
        by_id = {i["id"]: i for i in report["items"]}
        self.assertFalse(by_id["sdp-qcc"]["ready"])
        self.assertEqual(len(calls), 1)  # exit-0: no retry
        self.assertFalse(by_id["pic-libgcc"]["ready"])
        self.assertIn("pic/libgcc.a",
                      by_id["pic-libgcc"]["detail"])


class TestGateCountsAndCanonical(unittest.TestCase):
    def test_gate_counts_all_present(self):
        audit = nr.audit_native()
        self.assertEqual(len(audit["makefile_gates"]), 28)
        self.assertEqual(len(audit["cmake_gates"]), 23)
        self.assertTrue(all(
            g["present"] for g in audit["makefile_gates"]
            + audit["cmake_gates"]))
        self.assertEqual(audit["checklist_counts"],
                         {"pass": 4, "gap": 0, "blocked": 5})

    def test_canonical_bundles_unchanged_unsigned(self):
        for name, size, sha in (
                ("mdeck-suite-9.3.17-rc1-slim.zip", 8913996,
                 "c5b2379d396fee8300916d3af0a130e4"
                 "a3fcfafca96212a5a2d3d0ce5f1803bb"),
                ("mdeck-suite-9.3.17-rc1.zip", 18689911,
                 "51050b3099ed6e7da99ac83263758a25"
                 "886d7285594ccd568b7dfb803ee9225e")):
            path = FW / "installable-routes/dist" / name
            data = path.read_bytes()
            self.assertEqual(len(data), size, name)
            self.assertEqual(
                hashlib.sha256(data).hexdigest(), sha, name)
            self.assertFalse(
                Path(str(path) + ".sig.json").exists(), name)


if __name__ == "__main__":
    unittest.main()
