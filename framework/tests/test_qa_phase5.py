"""Independent QA Phase 5 (adversarial): regression tests for bugs
found by execution against T1 bench/guardrails, T2 specs (bindings
spot-checked in docs/qa-triple-check.md), T3 native/installer-core/
release/security. Synthetic data only; no car, no VIN, no push."""
import hashlib
import json
import os
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "release"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]
                       / "installer-core"))
from mdeck import bench, guardrails as g, installer as I, lease, scan  # noqa
from mdeck.installer import Refusal  # noqa

FAKE = "WBS" + "1" * 11 + "123"  # synthetic shape, not a real VIN


class GuardrailsQa(unittest.TestCase):
    def test_scrub_lowercase_and_underscore_vin(self):
        # QA p5: scrub was uppercase-only and \b made _ a word char,
        # so vin_<lower-vin>_end leaked unmasked into logs.
        for text in (f"vin={FAKE.lower()}", f"vin_{FAKE}_end",
                     f"vin_{FAKE.lower()}_end"):
            scrubbed, n = g.scrub_vins(text)
            self.assertEqual(n, 1, text)
            self.assertNotIn(FAKE.lower(), scrubbed.lower())

    def test_accent_parse_mirrors_upstream_fscanf(self):
        # QA p5: strict fullmatch lost pending=3 on trailing junk /
        # leading space / sign, delaying auto-restore vs picture_guard.h
        # fscanf; >4300 digits crashed int().
        for text in ("pending=3 healthy=0 extra", " pending=3 healthy=0",
                     "pending=+3 healthy=0", "pending=3healthy=0",
                     "pending=3\nhealthy=0"):
            p = g.AccentRevertGuard.parse(text)
            self.assertEqual((p.pending, p.healthy, p.armed), (3, 0, True),
                             text)
            self.assertTrue(p.on_start(), text)  # restore now
        huge = g.AccentRevertGuard.parse(
            "pending=" + "9" * 5000 + " healthy=0")
        self.assertEqual((huge.pending, huge.armed), (0, True))
        neg = g.AccentRevertGuard.parse("pending=-3 healthy=0")
        self.assertEqual((neg.pending, neg.armed), (0, True))

    def test_savediag_none_sections_clean_refusal(self):
        with self.assertRaises(ValueError):
            g.plan_savediag(g.SAVEDIAG_FLOOR_FREE_BYTES, 0, None)


class BenchPassScanQa(unittest.TestCase):
    def _rep(self, pairs, partial=False):
        return scan.ScanReport(
            [scan.EcuResult(a, "x", "x", s) for a, s in pairs],
            partial=partial)

    def _gate(self):
        return [(a, "ok") for a in (0x10, 0x60, 0x40, 0x12, 0x13, 0x63)]

    def test_partial_and_duplicate_never_pass(self):
        # QA p5: partial flag ignored; duplicate address last-wins hid
        # a no-answer behind a later ok.
        self.assertFalse(bench.evaluate_pass_scan(
            self._rep(self._gate(), partial=True))[0])
        dup = self._gate() + [(0x60, "no-answer"), (0x60, "ok")]
        self.assertFalse(bench.evaluate_pass_scan(self._rep(dup))[0])
        self.assertTrue(bench.evaluate_pass_scan(
            self._rep(self._gate()))[0])

    def test_three_runs_must_be_independent(self):
        rep = self._rep(self._gate())
        self.assertFalse(bench.evaluate_pass_scan_3([rep] * 3)[0])
        reps = [self._rep(self._gate()) for _ in range(3)]
        self.assertTrue(bench.evaluate_pass_scan_3(reps)[0])
        self.assertFalse(bench.evaluate_pass_scan_3("abc")[0])

    def test_bench_result_vacuous_not_ok(self):
        self.assertFalse(bench.BenchResult("x", 1, {}).ok)


class LeaseClockQa(unittest.TestCase):
    def test_raising_clock_never_holds_or_crashes(self):
        # QA p5: clock raising in acquire left socket bound/held,
        # until=None; heartbeat crashed instead of stepping aside.
        def boom():
            raise RuntimeError("clock boom")
        h = lease.GatewayLease(port=44941, clock=boom)
        with self.assertRaises(ValueError):
            h.acquire()
        self.assertFalse(h.held)
        times = iter([1000.0])
        h = lease.GatewayLease(
            port=44941,
            clock=lambda: next(times) if times else boom())
        # first call in acquire succeeds via iter; then swap to boom
        self.assertTrue(h.acquire())
        try:
            h.clock = boom
            self.assertTrue(h.heartbeat())   # step aside, no crash
            self.assertTrue(h.expired())
        finally:
            h.release()


class InstallerSymlinkQa(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name)

    def tearDown(self):
        self.td.cleanup()

    def test_snapshot_symlinked_root_with_names_not_followed(self):
        outside = self.root / "outside"
        (outside / "Sub").mkdir(parents=True)
        (outside / "Sub" / "secret.txt").write_text("s")
        link = self.root / "linkroot"
        os.symlink(outside, link)
        snap = I.snapshot_tree(link, ["Sub"])
        self.assertEqual(list(snap), ["<root>"])
        self.assertFalse(any("secret" in k for k in snap))

    def test_recover_rollback_symlinked_roots_refused(self):
        for name in ("staging", "plugins", "backup"):
            (self.root / name).mkdir()
        real = self.root / "real-plugins"
        real.mkdir()
        (self.root / "plugins").rmdir()
        os.symlink(real, self.root / "plugins")
        with self.assertRaises(Refusal):
            I.recover_transaction(self.root / "staging",
                                  self.root / "plugins",
                                  self.root / "backup")
        with self.assertRaises(Refusal):
            I.rollback_published(self.root / "staging",
                                 self.root / "plugins",
                                 self.root / "backup")

    def test_check_local_hu_fs_path_refused(self):
        with self.assertRaises(Refusal):
            I._check_local("/fs/sda0/opt/hmi/ID5", self.root)


class ReleaseForgeryQa(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name)
        from release_core import bundle
        self.B = bundle

    def tearDown(self):
        self.td.cleanup()

    def test_renamed_binary_extra_refused(self):
        # QA p5: ELF renamed .txt built and verified clean.
        for name, data in (("tools/helper.txt", b"\x7fELF" + b"\0" * 32),
                           ("run.txt", b"#!/bin/sh\necho hi\n"),
                           ("a.zip.txt", b"PK\x03\x04" + b"\0" * 32)):
            with self.assertRaises(Refusal, msg=name):
                self.B.build_bundle("1.0.0", self.root / "b.zip",
                                    extra_files={name: data})

    def test_forged_format_connector_exec_extra_caught(self):
        B = self.B
        B.build_bundle("1.0.0", self.root / "b.zip")
        z = zipfile.ZipFile(self.root / "b.zip")
        contents = {n: z.read(n) for n in z.namelist()}
        man = json.loads(contents[B.MANIFEST_NAME])
        man["format"] = 999
        k = sorted(man["files"])[0]
        man["files"][k]["connector"] = 999
        man["files"][k]["staging_class"] = "A"
        contents["runme.txt"] = b"#!/bin/sh\necho hi\n"
        man["files"]["runme.txt"] = {
            "sha256": hashlib.sha256(contents["runme.txt"]).hexdigest(),
            "size": len(contents["runme.txt"]), "connector": None,
            "staging_class": None}
        contents[B.MANIFEST_NAME] = (
            json.dumps(man, indent=1, sort_keys=True) + "\n").encode()
        with zipfile.ZipFile(self.root / "forged.zip", "w",
                             zipfile.ZIP_DEFLATED) as zz:
            for n in sorted(contents):
                info = zipfile.ZipInfo(n, date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = (
                    0o100755 if n == "runme.txt" else 0o100644) << 16
                zz.writestr(info, contents[n])
        problems = B.verify_bundle(self.root / "forged.zip")
        self.assertTrue(any("format" in p for p in problems), problems)
        self.assertTrue(any("connector/class" in p for p in problems),
                        problems)
        self.assertTrue(any("metadata" in p for p in problems), problems)
        self.assertTrue(any("binary" in p for p in problems), problems)

    def test_reproducible_and_clean_still_pass(self):
        a = self.B.build_bundle("2.0.0", self.root / "a.zip")
        b = self.B.build_bundle("2.0.0", self.root / "b.zip")
        self.assertEqual(a["sha256"], b["sha256"])
        self.assertEqual(self.B.verify_bundle(self.root / "a.zip"), [])


class InstallerCoreQa(unittest.TestCase):
    def test_gate_string_selection_is_one_app(self):
        # QA p5: tuple("MDeckTune") char-split -> tune gate passed.
        from installer_core.core import InstallerCore
        checks = {c["gate"]: c["ok"] for c in
                  InstallerCore().gate(selection="MDeckTune")
                  .data["checks"]}
        self.assertFalse(checks["tune-vendor"])

    def test_cli_publish_validates_before_staging(self):
        # QA p5: bad plugins path left a staged tree behind.
        from installer_core.cli import main
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            backup = root / "backup"; backup.mkdir()
            staging = root / "staging"
            rc = main(["publish-local",
                       "--inventory", str(Path(__file__).resolve()
                                          .parents[1] / "fixtures"
                                          / "clean-car.json"),
                       "--staging", str(staging),
                       "--plugins", str(root / "missing-plugins"),
                       "--backup", str(backup)])
            self.assertEqual(rc, 2)
            self.assertFalse(staging.exists())


class NativeClassifyQa(unittest.TestCase):
    def test_ecu_sid_truncation_never_accepts(self):
        # QA p5: ecu=0x112 truncated to 0x12 and ACCEPTed in C.
        cc = shutil.which("gcc") or shutil.which("cc") \
            or shutil.which("clang")
        if not cc:
            self.skipTest("no C compiler")
        fw = Path(__file__).resolve().parents[1]
        src = ('#include "mdeck_logic.h"\n#include <stdio.h>\n'
               'int main(void){unsigned char p[]={0x12,0xF4,0x59,0x02};'
               'printf("%d %d %d\\n",'
               'mdeck_classify_reply(0x112,0x19,p,4),'
               'mdeck_classify_reply(0x12,0x119,p,4),'
               'mdeck_classify_reply(0x12,0x19,p,4));return 0;}\n')
        with tempfile.TemporaryDirectory() as td:
            c = Path(td) / "probe.c"; c.write_text(src)
            exe = Path(td) / "probe"
            r = subprocess.run(
                [cc, "-std=c99", "-Wall", "-Wextra", "-Werror",
                 f"-I{fw / 'native' / 'include'}", str(c),
                 str(fw / "native" / "src" / "mdeck_logic.c"),
                 "-o", str(exe), "-lm"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            out = subprocess.run([str(exe)], capture_output=True,
                                 text=True).stdout.split()
            self.assertNotEqual(out[0], "0")   # not ACCEPT
            self.assertNotEqual(out[1], "0")
            self.assertEqual(out[2], "0")      # legit still accepts


class FuzzNewSeedsQa(unittest.TestCase):
    def test_hsfz_and_allowlist_new_seeds(self):
        # Independent seeds (not Phase 5's 20261215/16): only the
        # read-only request + alive acks may ever be sent.
        class FakeSock:
            def __init__(self, data):
                self.data, self.sent = data, []
            def settimeout(self, _):
                pass
            def recv(self, n):
                chunk, self.data = self.data[:n], self.data[n:]
                return chunk
            def sendall(self, data):
                self.sent.append(data)
            def close(self):
                pass
        outcomes = {"reply": 0, "timeout": 0}
        for seed in range(777001, 777011):
            rng = random.Random(seed)
            for _ in range(300):
                frames = b""
                for _ in range(rng.randrange(0, 8)):
                    length = rng.choice([0, 1, 2, 3, 4, 10, 4096, 4097])
                    ctrl = rng.choice([0, 1, 2, 0x12, 0x13, 0xFFFF])
                    body = bytes(rng.randrange(256)
                                 for _ in range(min(length, 32)))
                    if rng.random() < 0.4 and len(body) >= 2:
                        body = bytes([rng.choice([0x12, 0x13, 0x40]),
                                      0xF4]) + body[2:]
                    frames += struct.pack(">IH", length, ctrl) + body
                    if 32 < length <= 4096:
                        frames += b"\x00" * (length - 32)
                t = scan.HsfzTransport("127.0.0.1", 6801)
                t.sock = FakeSock(frames)
                try:
                    self.assertIsInstance(
                        t.exchange(0x12, b"\x19\x02\x0c", 0.5), bytes)
                    outcomes["reply"] += 1
                except scan.TransportTimeout:
                    outcomes["timeout"] += 1
                for sent in t.sock.sent:
                    if sent[4:6] == b"\x00\x01":
                        self.assertEqual(
                            sent[6:], bytes([0xF4, 0x12, 0x19, 0x02, 0x0C]))
                    else:
                        self.assertEqual(sent[4:6], b"\x00\x13")
        self.assertGreater(outcomes["reply"], 0)
        self.assertGreater(outcomes["timeout"], 0)
        rng = random.Random(424242)
        allowed = {bytes.fromhex(h) for h in
                   ("3e00", "19020c", "1902ff", "1902af", "22f187",
                    "22f18c", "22f101", "22f197")}
        for _ in range(10000):
            base = bytearray(rng.choice(sorted(allowed)))
            for _ in range(rng.randrange(0, 3)):
                if base and rng.random() < 0.8:
                    base[rng.randrange(len(base))] = rng.randrange(256)
                else:
                    base.append(rng.randrange(256))
            try:
                scan.check_read_only(bytes(base))
                self.assertIn(bytes(base), allowed)
            except scan.ReadOnlyViolation:
                self.assertNotIn(bytes(base), allowed)


if __name__ == "__main__":
    unittest.main()
