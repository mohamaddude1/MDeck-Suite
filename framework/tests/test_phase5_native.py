"""Phase 5 native: shared-vector C/Python parity + build scaffolding.

Compiles the portable C99 logic with the host compiler actually on
this box (gcc/clang; skipped only if neither exists) and diffs its
canonical output against the Python originals over every vector.
QNX compilation remains impossible here and is asserted as a clean
refusal, never claimed."""
import math
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mdeck import f90logic, guardrails, input as inp, installer, scan  # noqa: E402

FW = Path(__file__).resolve().parents[1]
NATIVE = FW / "native"
STATUS = {"ok": 0, "warning": 1, "unknown": 2, "suppressed-warmup": 3,
          "alert-disabled": 4}
GATE_REASON = {"parked, speed 0": 0, "gate clock invalid": 1,
               "Park not confirmed": 3, "speed unknown": 4}


def _f(x):
    return float(x)


def _opt(v):
    return "-" if v is None else f"{v:.3f}"


def python_canonical():
    lines = []
    mon = f90logic.BankBalanceMonitor()
    vguard = guardrails.VoltageGuard()
    aguard = guardrails.AccentRevertGuard()
    for raw in (NATIVE / "tests" / "vectors.txt").read_text().splitlines():
        if not raw or raw.startswith("#"):
            continue
        p = raw.split()
        kind = p[0]
        if kind == "allow":
            data = b"" if p[1] == "-" else bytes.fromhex(p[1])
            try:
                scan.check_read_only(data)
                ok = 1
            except scan.ReadOnlyViolation:
                ok = 0
            lines.append(f"allow {p[1]} {ok}")
        elif kind == "gate":
            gate = f90logic.VehicleGate(
                t=_f(p[1]), park={-1: None, 0: False, 1: True}.get(
                    int(p[2]), int(p[2])),  # other ints: not Park
                speed_kmh=_f(p[3]))
            ok, reason = gate.parked_speed0(_f(p[4]), _f(p[5]))
            if reason.startswith("gate witnesses stale"):
                code = 2
            elif reason.startswith("speed ") and "not zero" in reason:
                code = 5
            else:
                code = GATE_REASON[reason]
            lines.append(f"gate {1 if ok else 0} {code}")
        elif kind == "bal_reset":
            cfg = f90logic.BalanceConfig(alert_enabled=bool(int(p[1])))
            mon = f90logic.BankBalanceMonitor(cfg)
            lines.append(f"bal_reset {p[1]}")
        elif kind == "bal":
            now = _f(p[1])
            def sample(present, addr, t, boost, amb, cool):
                if not int(present):
                    return None
                return f90logic.BankSample(
                    address=int(addr), t=_f(t), boost_abs_kpa=_f(boost),
                    ambient_kpa=_f(amb), coolant_c=_f(cool))
            right = sample(p[2], p[3], p[4], p[5], p[6], p[7])
            left = sample(p[8], p[9], p[10], p[11], p[12], p[13])
            # C present=0 ignores address; Python None does the same.
            # Present with wrong address: Python raises, C status 5.
            try:
                r = mon.evaluate(right, left, now)
            except ValueError:
                lines.append("bal 5 - - - - - - -")
                continue
            weaker = "-" if r.weaker_bank is None else f"{r.weaker_bank:02x}"
            amb = "-" if r.ambient_source is None \
                else f"{r.ambient_source:02x}"
            lines.append(
                f"bal {STATUS[r.status]} {_opt(r.headline_kpa)} "
                f"{_opt(r.gauge_right_kpa)} {_opt(r.gauge_left_kpa)} "
                f"{_opt(r.delta_abs_kpa)} {_opt(r.delta_pct)} "
                f"{weaker} {amb}")
        elif kind == "alloc":
            conn, slot = int(p[1]), int(p[2])
            weight = 533 - conn if 260 <= conn <= 274 else -1
            try:
                action = list(inp.action_block(conn))[slot] \
                    if 0 <= slot <= 99 else -1
            except ValueError:
                action = -1
            lines.append(f"alloc {weight} {action}")
        elif kind == "reply":
            ecu, sid = int(p[1], 16), int(p[2], 16)
            payload = b"" if p[3] == "-" else bytes.fromhex(p[3])
            # Mirror scan.HsfzTransport._read_reply drop rules.
            # Out-of-byte ecu/sid (C API hardening, QA p5): never
            # accept -- Python scan only ever sends byte SIDs.
            if ecu > 0xFF or sid > 0xFF:
                cls = 2
            elif len(payload) < 2 or payload[1] != 0xF4:
                cls = 1
            elif payload[0] != ecu:
                cls = 2
            else:
                uds = payload[2:]
                if uds[:1] == b"\x7f" and len(uds) >= 2 and uds[1] != sid:
                    cls = 3
                elif uds[:1] in (b"\x7e", b"\x59", b"\x62") \
                        and uds[:1] != bytes([sid + 0x40]):
                    cls = 4
                else:
                    cls = 0
            lines.append(f"reply {cls}")
        elif kind == "config":
            vals = [_f(x) for x in p[1:8]]
            try:
                f90logic.BalanceConfig(
                    stale_s=vals[0], warm_coolant_c=vals[1],
                    warn_on_pct=vals[2], warn_off_pct=vals[3],
                    warn_on_abs_kpa=vals[4], warn_off_abs_kpa=vals[5],
                    min_mean_kpa=vals[6], debounce_on=int(p[8]),
                    debounce_off=int(p[9]))
                ok = 1
            except ValueError:
                ok = 0
            lines.append(f"config {ok}")
        elif kind == "dad6":
            data = b"" if p[1] == "-" else bytes.fromhex(p[1])
            v = guardrails.decode_dad6(data)
            lines.append("dad6 0 -" if v is None else f"dad6 1 {v:.1f}")
        elif kind in ("volt_cfg", "volt_reset"):
            try:
                cfg = guardrails.VoltageConfig(_f(p[1]), _f(p[2]),
                                               _f(p[3]))
                ok = 1
            except ValueError:
                cfg, ok = None, 0
            if kind == "volt_cfg":
                lines.append(f"volt_cfg {ok}")
            else:
                # Vectors only reset with valid configs.
                assert ok, raw
                vguard = guardrails.VoltageGuard(cfg)
                lines.append(f"volt_reset {1 if vguard.aborted else 0}")
        elif kind == "volt":
            ok, reason = vguard.check(_f(p[1]), _f(p[2]), _f(p[3]))
            # Order matters: still-aborted embeds the prior reason,
            # which may itself say "implausible".
            if reason.startswith("voltage sample"):
                code = 1
            elif reason.startswith("still aborted"):
                code = 4
            elif reason.startswith("voltage recovered"):
                code = 5
            elif "sag" in reason:
                code = 3
            elif "implausible" in reason:
                code = 2
            else:
                code = 0
            lines.append(f"volt {1 if ok else 0} {code} "
                         f"{1 if vguard.aborted else 0}")
        elif kind == "vinmask":
            data = b"" if p[1] == "-" else bytes.fromhex(p[1])
            masked = guardrails.mask_vin(data)
            valid = 1 if masked != "*" * 17 else 0
            lines.append(f"vinmask {valid} {masked}")
        elif kind == "vinscrub":
            text = (b"" if p[1] == "-" else
                    bytes.fromhex(p[1])).decode("ascii")
            scrubbed, count = guardrails.scrub_vins(text)
            hexout = scrubbed.encode().hex() or "-"
            lines.append(f"vinscrub {count} {hexout}")
        elif kind == "vinmatch":
            a = (b"" if p[1] == "-" else
                 bytes.fromhex(p[1])).decode("ascii")
            b = (b"" if p[2] == "-" else
                 bytes.fromhex(p[2])).decode("ascii")
            lines.append("vinmatch "
                         f"{1 if guardrails.vin_matches_local(a, b) else 0}")
        elif kind == "savediag":
            sizes = [] if p[3] == "-" else [int(x) for x in
                                            p[3].split(",")]
            try:
                plan = guardrails.plan_savediag(_f(p[1]), int(p[2]),
                                                sizes)
            except ValueError:
                lines.append("savediag -1 0 0 0 0")
                continue
            if not plan.ok:
                lines.append("savediag 0 0 0 0 0")
            else:
                used = 0
                for size in sizes:
                    if used + size > plan.section_budget_bytes:
                        break
                    used += size
                lines.append(
                    f"savediag 1 {plan.delete_oldest} "
                    f"{plan.section_budget_bytes} "
                    f"{1 if plan.stopped_full else 0} {used}")
        elif kind.startswith("accent"):
            def state():
                return (f"{aguard.pending} {aguard.healthy} "
                        f"{1 if aguard.armed else 0}")
            if kind == "accent_reset":
                try:
                    aguard = guardrails.AccentRevertGuard(
                        int(p[1]), int(p[2]), bool(int(p[3])))
                    rc = 1
                except ValueError:
                    aguard = guardrails.AccentRevertGuard()
                    rc = 0
                lines.append(f"accent_reset {rc} {state()}")
            elif kind == "accent_apply":
                # C verified is an int; Python gate is `is True`, so
                # only exactly 1 maps to True (2/-1/0 refuse in both).
                ok, _ = aguard.apply(True if p[1] == "1" else int(p[1]))
                lines.append(f"accent_apply {1 if ok else 0} {state()}")
            elif kind == "accent_start":
                lines.append(f"accent_start "
                             f"{1 if aguard.on_start() else 0} {state()}")
            elif kind == "accent_healthy":
                lines.append(f"accent_healthy "
                             f"{1 if aguard.on_healthy(_f(p[1])) else 0} "
                             f"{state()}")
            elif kind == "accent_restore":
                aguard.restore()
                lines.append(f"accent_restore 1 {state()}")
            elif kind == "accent_serialize":
                text = aguard.serialize()
                lines.append(f"accent_serialize {len(text)} "
                             f"{text.encode().hex() or '-'} {state()}")
            elif kind == "accent_parse":
                # utf-8: phase-6 vector carries a non-ASCII digit;
                # C sees its UTF-8 bytes, Python the character --
                # both must land on fresh probation.
                text = "" if p[1] == "-" else bytes.fromhex(
                    p[1]).decode("utf-8")
                aguard = guardrails.AccentRevertGuard.parse(text)
                lines.append(f"accent_parse 1 {state()}")
            else:  # pragma: no cover
                raise AssertionError(kind)
        else:  # pragma: no cover
            raise AssertionError(kind)
    return lines


class NativeParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cc = shutil.which("gcc") or shutil.which("cc") \
            or shutil.which("clang")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.exe = Path(cls.tmp.name) / "test_native"
        if cls.cc:
            r = subprocess.run(
                [cls.cc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-O2",
                 f"-I{NATIVE / 'include'}",
                 str(NATIVE / "tests" / "test_native.c"),
                 str(NATIVE / "src" / "mdeck_logic.c"),
                 "-o", str(cls.exe), "-lm"],
                capture_output=True, text=True)
            assert r.returncode == 0, r.stderr

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_shared_vectors_exact_parity(self):
        if not self.cc:
            self.skipTest("no C compiler on this box")
        r = subprocess.run([str(self.exe),
                            str(NATIVE / "tests" / "vectors.txt")],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        c_lines = r.stdout.splitlines()
        py_lines = python_canonical()
        self.assertEqual(len(c_lines), len(py_lines))
        self.assertGreaterEqual(len(c_lines), 1500)
        for i, (c, py) in enumerate(zip(c_lines, py_lines)):
            self.assertEqual(c, py, f"vector line {i}: C={c} Py={py}")
        counts = {}
        for line in c_lines:
            counts[line.split()[0]] = counts.get(line.split()[0], 0) + 1
        self.assertEqual(counts["allow"],
                         256 + 512 + len(range(0, 65536, 257)) + 15)
        self.assertEqual(counts["bal"], 242)  # +3 P17 fix3 implausible
        # Cycle 2 guardrails vectors, exact per-kind counts.
        self.assertEqual(
            {k: counts[k] for k in (
                "dad6", "volt_cfg", "volt_reset", "volt", "vinmask",
                "vinscrub", "vinmatch", "savediag", "accent_reset",
                "accent_apply", "accent_start", "accent_healthy",
                "accent_restore", "accent_serialize", "accent_parse")},
            {"dad6": 310, "volt_cfg": 99, "volt_reset": 6, "volt": 166,
             "vinmask": 283, "vinscrub": 99, "vinmatch": 29,
             "savediag": 106, "accent_reset": 16, "accent_apply": 6,
             "accent_start": 48, "accent_healthy": 11,
             "accent_restore": 1, "accent_serialize": 53,
             "accent_parse": 31})
        self.assertEqual(len(c_lines), 1552 + 1232 + 55 + 4)  # +P17 fix3

    def test_clang_also_compiles_if_present(self):
        clang = shutil.which("clang")
        if not clang:
            self.skipTest("no clang")
        exe = Path(self.tmp.name) / "test_native_clang"
        r = subprocess.run(
            [clang, "-std=c99", "-Wall", "-Wextra", "-Werror", "-O2",
             f"-I{NATIVE / 'include'}",
             str(NATIVE / "tests" / "test_native.c"),
             str(NATIVE / "src" / "mdeck_logic.c"), "-o", str(exe), "-lm"],
            capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = subprocess.run([str(exe), str(NATIVE / "tests" /
                                            "vectors.txt")],
                             capture_output=True, text=True)
        self.assertEqual(out.stdout.splitlines(), python_canonical())

    def test_plugin_stub_visibility_soname_nm_gate(self):
        if not self.cc or not shutil.which("nm"):
            self.skipTest("no compiler/nm")
        so = Path(self.tmp.name) / "libMDeckCodes.so"
        r = subprocess.run(
            [self.cc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-O2",
             "-fPIC", "-fvisibility=hidden", f"-I{NATIVE / 'include'}",
             "-shared", "-Wl,--exclude-libs,ALL",
             "-Wl,-soname,libMDeckCodes.so",
             str(NATIVE / "src" / "plugin_stub.c"),
             str(NATIVE / "src" / "mdeck_logic.c"),
             "-o", str(so), "-lm"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        defined = subprocess.run(["nm", "-D", "--defined-only", str(so)],
                                 capture_output=True, text=True).stdout
        exports = sorted(l.split()[-1] for l in defined.splitlines() if l)
        self.assertEqual(exports, ["pluginAppInfo"])
        undef = subprocess.run(["nm", "-D", "-u", str(so)],
                               capture_output=True, text=True).stdout
        self.assertNotIn(" mdeck_", undef)
        if shutil.which("readelf"):
            dyn = subprocess.run(["readelf", "-d", str(so)],
                                 capture_output=True, text=True).stdout
            self.assertIn("Library soname: [libMDeckCodes.so]", dyn)

    def test_makefile_host_and_qnx_refusal(self):
        if not shutil.which("make") or not self.cc:
            self.skipTest("no make/compiler")
        with tempfile.TemporaryDirectory() as td:
            work = Path(td) / "native"
            shutil.copytree(NATIVE, work,
                            ignore=shutil.ignore_patterns("out-host",
                                                          "out-qnx"))
            r = subprocess.run(["make", "-C", str(work), "test"],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("nm gate OK", r.stdout)
            self.assertIn("host-stub build OK", r.stdout)
            if not shutil.which("qcc"):
                r = subprocess.run(["make", "-C", str(work), "qnx"],
                                   capture_output=True, text=True)
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("REFUSED: qcc not found", r.stderr)
                self.assertFalse((work / "out-qnx").exists())

    def test_cmake_host_build_if_present(self):
        if not shutil.which("cmake") or not self.cc:
            self.skipTest("no cmake/compiler")
        with tempfile.TemporaryDirectory() as td:
            build = Path(td) / "build"
            r = subprocess.run(["cmake", "-S", str(NATIVE), "-B", str(build)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            r = subprocess.run(["cmake", "--build", str(build)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            r = subprocess.run(["ctest", "--test-dir", str(build)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_flags_mirror_upstream_and_no_proprietary_headers(self):
        make = (NATIVE / "Makefile").read_text()
        cmake = (NATIVE / "CMakeLists.txt").read_text()
        for token in ("4.4.2,gcc_ntoarmv7le", "gcc_ntoarmv7le_gpp",
                      "-mno-unaligned-access", "-fvisibility=hidden",
                      "-fvisibility-inlines-hidden", "--exclude-libs,ALL",
                      "--allow-shlib-undefined", "-soname,libMDeck",
                      "MSTROBE_GATES", "libAppFramework.A.so",
                      "libCoreFramework.A.so", "-fno-exceptions",
                      "gnu++98", "-D_QNX_SOURCE"):
            self.assertIn(token, make, token)
        for token in ("MDECK_QNX", "-mno-unaligned-access",
                      "--exclude-libs,ALL", "soname,libMDeckCodes.so"):
            self.assertIn(token, cmake, token)
        for src in list((NATIVE / "src").glob("*")) + \
                list((NATIVE / "include").glob("*")):
            # Phase 16 integration: ban proprietary headers
            # in code, not in comments -- plugin_stub.c's
            # ABI-honesty comment names the upstream header
            # it deliberately does not include.
            text = re.sub(r"/\*.*?\*/", "", src.read_text(),
                          flags=re.S)
            text = re.sub(r"//[^\n]*", "", text)
            for bad in ("#include <sys/neutrino", "bmw_list.h",
                        "AppFramework", "screen/screen.h"):
                self.assertNotIn(bad, text, f"{src} {bad}")
        # Allocation facts the C table must not drift from.
        self.assertEqual([a.connector for a in installer.APPS],
                         list(range(260, 274)))
        self.assertTrue(math.isfinite(1.0))


if __name__ == "__main__":
    unittest.main()
