"""Cycle 3: key-row height decision, staging preflight->lock TOCTOU,
seeded adversarial fuzz of the installer manifest parser and the HSFZ
frame parser. Host only: synthetic FS, fake sockets, localhost TCP.
No car, no Windows exe. All randomness seeded (20261213) so failures
reproduce exactly."""
import json
import random
import shutil
import socket
import struct
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from mdeck import input as inp
from mdeck import installer as I
from mdeck import registry, scan as S, sim
from mdeck.input import Key, KeyRow

SEED = 20261213


def row(n=5, slots=5):
    base = list(inp.action_block(264))
    return KeyRow(slots, [Key(f"K{i}", base[i]) for i in range(n)])


class KeyRowHeightDecision(unittest.TestCase):
    """36 px is upstream-proven (OwlDrive fs_screens.c drawn keys +
    invisible RHMI buttons, car-tested v2.23); the mocks' >=76 px rule
    has no evidence a 76 px invisible button receives taps. Decision:
    keep 36, mocks differ on purpose. See input.py module docstring."""

    def test_height_pinned_36_not_76_all_slots(self):
        self.assertEqual(inp.KEY_ROW_H, 36)
        self.assertLess(inp.KEY_ROW_H, 76)  # deliberate, not an oversight
        self.assertEqual((inp.KEY_ROW_Y0, inp.KEY_ROW_Y1), (494, 530))
        for slots in range(1, 6):
            r = row(slots, slots)
            self.assertTrue(r.validate())
            for i in range(slots):
                x, y, w, h = r.slot_rect(i)
                self.assertEqual((y, h), (494, 36), (slots, i))

    def test_mock_76px_band_above_row_is_dead_until_proven(self):
        # A 76 px row would span y454..530. Taps in y454..493 must stay
        # dead in the model: no upstream evidence they reach a button,
        # and pretending they do is the picture/model disagreement that
        # kills upstream buttons. First proven row pixel works.
        r = row()
        x, y, w, h = r.slot_rect(2)
        for yy in (454, 470, 493):
            self.assertIsNone(r.tap(x + w // 2, yy), yy)
        self.assertEqual(r.focus, 0)  # dead taps never move focus
        self.assertEqual(r.tap(x + w // 2, 494), r.keys[2].action_id)
        self.assertIn("36 px is the only upstream-proven", inp.__doc__)
        self.assertIn(">=76 px", inp.__doc__)


class StagingToctou(unittest.TestCase):
    """Mutation between preflight and lock must refuse after the lock,
    before any move/journal, with the lock released."""

    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        root = Path(self.td.name)
        self.plugins, self.staging, self.backup = (
            root / "Plugins", root / "staging", root / "backup")
        self.plugins.mkdir(); self.backup.mkdir()
        aad = self.plugins / "NBT-AAD"; aad.mkdir()
        (aad / "aad.bin").write_bytes(b"\x00foreign\xff")
        mtools = self.plugins / "MTools"; mtools.mkdir()
        (mtools / "MTools.manifest").write_text(
            "<plugin><name>MTools</name><config><dependencies>"
            "<pluginAppConnector><id>247</id></pluginAppConnector>"
            "</dependencies></config></plugin>")
        (mtools / "data.bin").write_bytes(b"legacy-data")
        self.plan = I.build_plan(
            [I.Plugin("NBT-AAD", "NBT-AAD", None, "foreign"),
             I.Plugin("MTools", "MTools", 247, "legacy-calgondd")],
            "NBTevo_W20204I", selection=("MDeckTools",), timestamp="C3")
        I.build_staging_tree(self.plan, self.staging)
        self.assertEqual(I.verify_staging_tree(self.staging), [])
        self.foreign_before = I.snapshot_tree(self.plugins, ["NBT-AAD"])

    def publish_with_mutation(self, mutate):
        """Run publish with `mutate` fired inside _acquire_lock, i.e.
        after preflight, before the lock is actually taken: exactly
        the TOCTOU window."""
        real = I._acquire_lock
        fired = []
        def hooked(backup_root):
            if not fired:
                fired.append(True)
                mutate()
            return real(backup_root)
        I._acquire_lock = hooked
        try:
            return I.publish_staging_local(
                self.plan, self.staging, self.plugins, self.backup)
        finally:
            I._acquire_lock = real

    def test_mutation_between_preflight_and_lock_refuses(self):
        def flip_staged():
            p = self.staging / "MDeckTools" / "payload.txt"
            b = bytearray(p.read_bytes()); b[0] ^= 1
            p.write_bytes(bytes(b))
        def extra_staged():
            (self.staging / "MDeckTools" / "evil.bin").write_bytes(b"x")
        def squatter():
            d = self.plugins / "Squatter"; d.mkdir()
            (d / "Squatter.manifest").write_text(
                "<plugin><name>Squatter</name><config><dependencies>"
                "<pluginAppConnector><id>266</id></pluginAppConnector>"
                "</dependencies></config></plugin>")
        def retire_content():
            (self.plugins / "MTools" / "data.bin").write_bytes(b"swapped")
        def retire_symlink():
            shutil.rmtree(self.plugins / "MTools")
            (self.plugins / "MTools").symlink_to(self.plugins / "NBT-AAD")
        def add_destination():
            (self.plugins / "MDeckTools").mkdir()
        def backup_destination():
            (self.backup / self.plan.backup_dir / "MTools").mkdir(
                parents=True)
        def journal_planted():
            (self.backup / I.JOURNAL_NAME).write_text(json.dumps({
                "phase": "publishing", "backup_dir": self.plan.backup_dir,
                "retire": [], "add": [], "retired_done": [],
                "published_done": []}))
        def foreign_content():
            (self.plugins / "NBT-AAD" / "aad.bin").write_bytes(b"tampered")
        mutations = (flip_staged, extra_staged, squatter, retire_content,
                     retire_symlink, add_destination, backup_destination,
                     journal_planted, foreign_content)
        for mutate in mutations:
            with self.subTest(mutation=mutate.__name__):
                self.setUp()  # fresh tree per mutation
                with self.assertRaises(I.Refusal):
                    self.publish_with_mutation(mutate)
                # Lock released, nothing published or retired by us.
                self.assertFalse(
                    (self.backup / I.LOCK_NAME).exists(), "lock leaked")
                self.assertTrue(
                    (self.staging / "MDeckTools").is_dir(),
                    "staged folder was moved despite refusal")
                if mutate is not journal_planted:
                    self.assertFalse(
                        (self.backup / I.JOURNAL_NAME).exists(),
                        "journal written despite refusal")
                if mutate is not foreign_content \
                        and mutate is not retire_symlink:
                    self.assertEqual(
                        I.snapshot_tree(self.plugins, ["NBT-AAD"]),
                        self.foreign_before)
                self.td.cleanup()

    def test_refused_then_restored_publish_succeeds(self):
        payload = self.staging / "MDeckTools" / "payload.txt"
        original = payload.read_bytes()
        def flip():
            b = bytearray(payload.read_bytes()); b[0] ^= 1
            payload.write_bytes(bytes(b))
        with self.assertRaises(I.Refusal):
            self.publish_with_mutation(flip)
        payload.write_bytes(original)  # restore: lock must be free again
        I.publish_staging_local(self.plan, self.staging, self.plugins,
                                self.backup)
        self.assertTrue((self.plugins / "MDeckTools").is_dir())
        self.assertTrue(
            (self.backup / self.plan.backup_dir / "MTools").is_dir())
        self.assertFalse((self.backup / I.LOCK_NAME).exists())
        self.assertEqual(I.snapshot_tree(self.plugins, ["NBT-AAD"]),
                         self.foreign_before)


VALID_MANIFEST = (
    '<?xml version="1.0" encoding="utf-8"?>\n<plugin>\n'
    "  <name>MTools</name><type>App</type>\n  <config>\n"
    "    <dependencies><pluginAppConnector><type>Etch</type>"
    "<id>247</id></pluginAppConnector></dependencies>\n"
    "  </config>\n</plugin>\n")


class ManifestFuzz(unittest.TestCase):
    def test_mutated_manifests_plugin_or_refusal_only(self):
        rng = random.Random(SEED)
        alphabet = "<>/=\"'!?- abcXYZ0123456789\x00é²&;#"
        kinds = {"mdeck", "legacy-calgondd", "legacy-idrivedeck", "foreign"}
        outcomes = {"plugin": 0, "refusal": 0}
        for i in range(1500):
            text = VALID_MANIFEST
            for _ in range(rng.randint(1, 4)):
                op = rng.randrange(5)
                pos = rng.randrange(len(text) + 1) if text else 0
                if op == 0 and text:      # truncate
                    text = text[:rng.randrange(len(text) + 1)]
                elif op == 1:             # insert junk
                    junk = "".join(rng.choice(alphabet)
                                   for _ in range(rng.randint(1, 12)))
                    text = text[:pos] + junk + text[pos:]
                elif op == 2 and text:    # delete slice
                    end = min(len(text), pos + rng.randint(1, 20))
                    text = text[:pos] + text[end:]
                elif op == 3 and text:    # replace char
                    pos = min(pos, len(text) - 1)
                    text = text[:pos] + rng.choice(alphabet) + text[pos + 1:]
                elif op == 4 and text:    # duplicate slice
                    end = min(len(text), pos + rng.randint(1, 40))
                    text = text[:pos] + text[pos:end] + text[pos:]
            folder = rng.choice(("MTools", "Evil", "MDeckTools", "X"))
            try:
                p = I.parse_manifest(text, folder)
            except I.Refusal:
                outcomes["refusal"] += 1
                continue
            # Any other exception type fails the test: clean refusals only.
            outcomes["plugin"] += 1
            self.assertIn(p.kind, kinds)
            self.assertTrue(p.connector is None
                            or 0 <= p.connector <= 65535, p)
            if folder != p.name:
                self.assertEqual(p.kind, "foreign", p)
        self.assertGreater(outcomes["plugin"], 0)
        self.assertGreater(outcomes["refusal"], 0)

    def test_connector_strings_structured_fuzz(self):
        rng = random.Random(SEED + 1)
        cases = ["", " ", "0", "0000260", "65535", "65536", "+260", "-1",
                 "26 0", "0x104", "²60", "٢٦٠", "9" * 5000, "0" * 5000,
                 "0" * 4999 + "260", "9" * 100, "\t247\n", "247.0"]
        cases += ["".join(rng.choice("0123456789+- abc²")
                           for _ in range(rng.randint(0, 8)))
                  for _ in range(300)]
        for cid in cases:
            xml = ("<plugin><name>X</name><config><dependencies>"
                   "<pluginAppConnector><id>" + cid +
                   "</id></pluginAppConnector></dependencies>"
                   "</config></plugin>")
            stripped = cid.strip()
            valid = bool(stripped) and all(c in "0123456789"
                                            for c in stripped)
            digits = stripped.lstrip("0") or "0" if valid else ""
            try:
                p = I.parse_manifest(xml, "X")
            except I.Refusal:
                # Refusal is correct unless a small in-range connector.
                self.assertFalse(
                    valid and len(digits) <= 5 and int(digits) <= 65535,
                    repr(cid))
                continue
            if not stripped:
                self.assertIsNone(p.connector, repr(cid))
            else:
                self.assertTrue(valid, repr(cid))
                self.assertEqual(p.connector, int(digits), repr(cid))

    def test_inventory_json_fuzz(self):
        rng = random.Random(SEED + 2)
        def rand_json(depth=0):
            choices = ["int", "str", "bool", "none", "float"]
            if depth < 3:
                choices += ["list", "dict"]
            kind = rng.choice(choices)
            if kind == "int":
                return rng.choice((0, 260, -1, 65536, 10 ** 30))
            if kind == "str":
                return rng.choice(("", "MTools", "260", "x" * 100))
            if kind == "bool":
                return rng.choice((True, False))
            if kind == "none":
                return None
            if kind == "float":
                return rng.choice((1.5, float("inf")))
            if kind == "list":
                return [rand_json(depth + 1)
                        for _ in range(rng.randint(0, 3))]
            return {rng.choice(("folder", "name", "connector", "weight",
                                "plugins", "x")): rand_json(depth + 1)
                    for _ in range(rng.randint(0, 4))}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "inv.json"
            for _ in range(400):
                # Bias half the cases toward the real shape so the
                # per-entry validation actually runs.
                if rng.random() < 0.5:
                    data = {"plugins": [rand_json() for _ in
                                        range(rng.randint(0, 3))]}
                else:
                    data = rand_json()
                path.write_text(json.dumps(data))
                try:
                    inv = I.inventory_from_json(path)
                except I.Refusal:
                    continue
                self.assertIsInstance(inv, list)
                for p in inv:
                    self.assertTrue(p.connector is None
                                    or 0 <= p.connector <= 65535)

    def test_staging_manifest_fuzz_never_raises(self):
        rng = random.Random(SEED + 3)
        atoms = [None, True, 0, 1, 260, -1, "MDeckTools", "NBTevo_W20204I",
                 [], {}, ["MDeckTools"], {"name": []}, {"name": "MDeckTools"},
                 {"name": "MDeckTools", "connector": [], "weight": {}},
                 "x" * 50, 1.5]
        with tempfile.TemporaryDirectory() as tmp:
            staging = Path(tmp) / "staging"; staging.mkdir()
            mf = staging / I.STAGING_MANIFEST
            for _ in range(400):
                manifest = {
                    "format": rng.choice(atoms),
                    "train": rng.choice(atoms),
                    "files": rng.choice(
                        [rng.choice(atoms),
                         {rng.choice(("MDeckTools/payload.txt", "../x",
                                      "a/b", "MDeckTools/MDeckTools.xml")):
                          rng.choice(atoms)
                          for _ in range(rng.randint(0, 3))}]),
                    "apps": rng.choice(
                        [rng.choice(atoms),
                         [rng.choice(atoms)
                          for _ in range(rng.randint(0, 3))]]),
                }
                mf.write_text(json.dumps(manifest))
                problems = I.verify_staging_tree(staging)  # must not raise
                self.assertIsInstance(problems, list)
                self.assertTrue(all(isinstance(s, str) for s in problems))

    def test_fuzz_regressions_specific_crashes(self):
        # Huge connector digits: raw ValueError before cycle 3.
        xml = ("<plugin><name>X</name><config><dependencies>"
               "<pluginAppConnector><id>" + "9" * 5000 +
               "</id></pluginAppConnector></dependencies></config></plugin>")
        with self.assertRaises(I.Refusal):
            I.parse_manifest(xml, "X")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Deeply nested inventory JSON: RecursionError before.
            inv = root / "inv.json"
            inv.write_text('{"plugins":' + "[" * 20000 + "]" * 20000 + "}")
            with self.assertRaises(I.Refusal):
                I.inventory_from_json(inv)
            # Unhashable staging name/train: TypeError before.
            staging = root / "staging"; staging.mkdir()
            (staging / I.STAGING_MANIFEST).write_text(json.dumps({
                "format": 1, "train": [], "files": {},
                "apps": [{"name": []}, {"name": {}}, "junk", None]}))
            self.assertTrue(I.verify_staging_tree(staging))
            # Deeply nested staging manifest / journal: no crash.
            (staging / I.STAGING_MANIFEST).write_text(
                "[" * 20000 + "]" * 20000)
            self.assertTrue(I.verify_staging_tree(staging))
            backup = root / "backup"; backup.mkdir()
            (backup / I.JOURNAL_NAME).write_text(
                "[" * 20000 + "]" * 20000)
            with self.assertRaises(I.Refusal):
                I._read_journal(backup)
            # Missing plugins dir: FileNotFoundError before.
            with self.assertRaises(I.Refusal):
                I.inventory_from_dir(root / "nope")


class FakeSock:
    def __init__(self, stream=b"", recv_err=None, send_err=None):
        self.stream = bytearray(stream)
        self.recv_err, self.send_err = recv_err, send_err
        self.sent, self.recv_calls = [], 0
    def settimeout(self, t):
        pass
    def recv(self, n):
        self.recv_calls += 1
        if self.recv_err:
            raise self.recv_err
        chunk = bytes(self.stream[:n])
        del self.stream[:n]
        return chunk  # b"" at EOF = gateway closed
    def sendall(self, data):
        if self.send_err:
            raise self.send_err
        self.sent.append(data)
    def close(self):
        pass


def frame(body, ctrl=1):
    return struct.pack(">IH", len(body), ctrl) + body


class HsfzFuzz(unittest.TestCase):
    def transport(self, sock):
        t = S.HsfzTransport("127.0.0.1", 6801)
        t.sock = sock
        return t

    def test_random_frame_streams_bytes_or_timeout_only(self):
        rng = random.Random(SEED + 4)
        outcomes = {"bytes": 0, "timeout": 0}
        for _ in range(800):
            stream = b""
            for _ in range(rng.randint(0, 6)):
                ctrl = rng.choice((1, 1, 2, 0x12, 0x13, 0x77, 0))
                body = bytes(rng.randrange(256)
                             for _ in range(rng.randint(0, 12)))
                if rng.random() < 0.25:  # plausible reply for our ECU
                    body = bytes([0x40, 0xF4]) + bytes(
                        rng.randrange(256)
                        for _ in range(rng.randint(0, 6)))
                    ctrl = 1
                if rng.random() < 0.1:   # lying declared length
                    stream += struct.pack(
                        ">IH", rng.choice((0, 3, 4096, 4097, 0xFFFFFFFF)),
                        ctrl) + body
                else:
                    stream += frame(body, ctrl)
            if stream and rng.random() < 0.3:  # truncate mid-frame
                stream = stream[:rng.randrange(len(stream) + 1)]
            t = self.transport(FakeSock(stream))
            try:
                reply = t.exchange(0x40, b"\x3e\x00", 0.5)
            except S.TransportTimeout:
                outcomes["timeout"] += 1
                continue
            outcomes["bytes"] += 1
            self.assertIsInstance(reply, bytes)
            self.assertLessEqual(len(reply), S.HsfzTransport.MAX_FRAME)
        self.assertGreater(outcomes["bytes"], 0)
        self.assertGreater(outcomes["timeout"], 0)

    def test_junk_flood_capped_not_deadline_bound(self):
        junk = frame(b"junk", ctrl=2)
        class FloodSock(FakeSock):
            def recv(self, n):
                self.recv_calls += 1
                return (junk * ((n // len(junk)) + 1))[:n]
        sock = FloodSock()
        t = self.transport(sock)
        start = time.monotonic()
        with self.assertRaises(S.TransportTimeout):
            t.exchange(0x40, b"\x3e\x00", 30.0)  # cap, not 30 s deadline
        self.assertLess(time.monotonic() - start, 5.0)
        self.assertLessEqual(sock.recv_calls,
                             2 * S.HsfzTransport.MAX_FRAMES + 2)

    def test_socket_errors_are_clean_transport_timeout(self):
        cases = (
            FakeSock(recv_err=ConnectionResetError("rst")),
            FakeSock(recv_err=TimeoutError("slow")),
            FakeSock(send_err=BrokenPipeError("pipe")),
            FakeSock(frame(b"\x00\xf4", 0x12),
                     send_err=ConnectionResetError("alive-ack rst")),
        )
        for sock in cases:
            with self.assertRaises(S.TransportTimeout):
                self.transport(sock).exchange(0x40, b"\x3e\x00", 0.5)

    def test_random_replies_scan_one_never_crashes(self):
        rng = random.Random(SEED + 5)
        class RandomTransport:
            def __init__(self):
                self.calls = 0
            def _reply(self, uds):
                self.calls += 1
                if uds == b"\x3e\x00" and rng.random() < 0.7:
                    return b"\x7e\x00"
                if rng.random() < 0.2:  # plausible 59 02 shape
                    return bytes([0x59, 0x02, 0x0C]) + bytes(
                        rng.randrange(256)
                        for _ in range(4 * rng.randint(0, 5)))
                return bytes(rng.randrange(256)
                             for _ in range(rng.randint(0, 40)))
            def exchange(self, ecu, uds, timeout_s):
                S.check_read_only(uds)
                return self._reply(uds)
            def wait_reply(self, ecu, uds, timeout_s):
                return self._reply(uds)
        ecu = registry.BY_ADDR[0x40]
        statuses = set()
        for _ in range(1000):
            engine = S.ScanEngine(RandomTransport(), ident=True)
            r = engine.scan_one(ecu)  # must not raise
            statuses.add(r.status)
            self.assertIn(r.status,
                          ("ok", "faults", "no-answer", "refused"))
            for code, status in r.dtcs:
                self.assertEqual(len(code), 6)
                int(code, 16)  # valid hex
                self.assertTrue(0 <= status <= 255)
        self.assertGreater(len(statuses), 1)

    def test_check_read_only_exact_allowlist_fuzz(self):
        rng = random.Random(SEED + 6)
        allowed = {b"\x3e\x00"} \
            | {bytes([0x19, 0x02, m]) for m in S.ALLOWED_MASKS} \
            | {bytes([0x22, d >> 8, d & 0xFF]) for d in S.ALLOWED_DIDS}
        cases = [bytes(rng.randrange(256)
                       for _ in range(rng.randint(0, 6)))
                 for _ in range(2000)]
        cases += list(allowed)
        cases += [None, "3e00", 0x3E00, [0x3E, 0x00],
                  memoryview(b"\x3e\x00"), bytearray(b"\x3e\x00")]
        for uds in cases:
            try:
                S.check_read_only(uds)
                passed = True
            except S.ReadOnlyViolation:
                passed = False
            expected = isinstance(uds, (bytes, bytearray)) \
                and bytes(uds) in allowed
            self.assertEqual(passed, expected, repr(uds))

    def test_sim_short_uds_and_gateway_oversize_frame(self):
        for uds, want in ((b"", b"\x7f\x00\x11"),
                          (b"\x22", b"\x7f\x22\x13"),
                          (b"\x22\xf1", b"\x7f\x22\x13"),
                          (b"\x19", b"\x7f\x19\x13")):
            self.assertEqual(sim.SimEcu().handle(uds), want)
        with sim.SimGatewayServer() as srv:
            with socket.create_connection(("127.0.0.1", srv.port),
                                          timeout=2) as conn:
                conn.sendall(struct.pack(">IH", 0xFFFFFFFF, 1))
                conn.settimeout(2)
                self.assertEqual(conn.recv(64), b"")  # closed, not parked


if __name__ == "__main__":
    unittest.main()
