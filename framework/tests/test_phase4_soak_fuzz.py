import json, random, struct, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from mdeck import cli, installer as I, payload, registry, scan as S, sim, soak

# Phase-4 fuzz seeds: deliberately different from cycle-3 (20261213..19)
# so new cases are explored; every run is seeded/deterministic.
SEEDS = (20261214, 42, 7)

class Soak(unittest.TestCase):
    def test_scan_soak_50_full_scans_identical_pattern(self):
        r = soak.scan_soak(50)
        self.assertEqual(r["ecus_per_scan"], 36)
        self.assertEqual(r["status_counts"],
                         {"ok": 31, "faults": 2, "refused": 1,
                          "no-answer": 2})
        t = r["timing"]
        self.assertEqual(t["n"], 50)
        self.assertLessEqual(t["min_ms"], t["median_ms"])
        self.assertLessEqual(t["median_ms"], t["max_ms"])
        # In-process sim sanity bound (not a car prediction): a full
        # scan is sub-100ms here; car scans are timeout-dominated.
        self.assertLess(t["max_ms"], 100.0)

    def test_tcp_scan_soak_and_cli_soak(self):
        r = soak.tcp_scan_soak(3)
        self.assertEqual(r["timing"]["n"], 3)
        self.assertEqual(cli.main(["soak", "--scans", "5",
                                   "--tcp-scans", "1", "--threads", "4",
                                   "--attempts", "20"]), 0)
        self.assertEqual(cli.main(["soak", "--scans", "0"]), 1)

    def test_lease_contention_soak_single_holder(self):
        r = soak.lease_contention_soak(threads=8, attempts=100)
        self.assertEqual(r["max_holders"], 1)
        self.assertEqual(r["grants"] + r["busy"], 800)
        self.assertGreater(r["busy"], 0)     # contention really happened
        self.assertGreater(r["grants"], 0)
        self.assertNotEqual(r["port"], 42861)  # never fights a real holder

    def test_fair_queue_soak_and_invalid_args(self):
        r = soak.fair_queue_soak(collectors=16, rounds=25)
        self.assertTrue(r["fifo_exact"])
        self.assertEqual(r["grants_each"], 25)
        for fn in (lambda: soak.scan_soak(0),
                   lambda: soak.scan_soak(True),
                   lambda: soak.lease_contention_soak(threads=1)):
            with self.assertRaises(ValueError):
                fn()

VALID_MANIFEST = (
    '<?xml version="1.0" encoding="utf-8"?>\n<plugin>\n'
    "  <name>MTools</name><type>App</type>\n  <config>\n"
    "    <dependencies><pluginAppConnector><type>Etch</type>"
    "<id>247</id></pluginAppConnector></dependencies>\n"
    "  </config>\n</plugin>\n")

class FuzzMoreSeeds(unittest.TestCase):
    """Case counts (recorded in TEST-RESULTS phase 4): manifests
    3 seeds x 600 = 1800; inventory JSON 3 x 200 = 600; staging +
    payload-policy manifests 3 x 250 = 750; journal 300; HSFZ frame
    streams 3 x 400 = 1200; random scan replies 3 x 400 = 1200;
    read-only allowlist 3 x 1000 + structured = 3014."""

    def test_manifest_fuzz_three_new_seeds(self):
        kinds = {"mdeck", "legacy-calgondd", "legacy-idrivedeck", "foreign"}
        total = {"plugin": 0, "refusal": 0}
        for seed in SEEDS:
            rng = random.Random(seed)
            alphabet = "<>/=\"'!?- abcXYZ0123456789\x00é²&;#\t"
            for _ in range(600):
                text = VALID_MANIFEST
                for _ in range(rng.randint(1, 5)):
                    op, pos = rng.randrange(5), rng.randrange(len(text) + 1)
                    if op == 0 and text:
                        text = text[:rng.randrange(len(text) + 1)]
                    elif op == 1:
                        junk = "".join(rng.choice(alphabet) for _ in
                                       range(rng.randint(1, 14)))
                        text = text[:pos] + junk + text[pos:]
                    elif op == 2 and text:
                        text = text[:pos] + text[pos + rng.randint(1, 24):]
                    elif op == 3 and text:
                        pos = min(pos, len(text) - 1)
                        text = text[:pos] + rng.choice(alphabet) + text[pos+1:]
                    elif text:
                        text = text[:pos] + text[pos:pos+40] + text[pos:]
                folder = rng.choice(("MTools", "Evil", "MDeckTools",
                                     "NBT-AAD", "MDeckAirplay"))
                try:
                    p = I.parse_manifest(text, folder)
                except I.Refusal:
                    total["refusal"] += 1
                    continue
                total["plugin"] += 1
                self.assertIn(p.kind, kinds)
                self.assertTrue(p.connector is None
                                or 0 <= p.connector <= 65535)
                if folder != p.name:
                    self.assertEqual(p.kind, "foreign")
        self.assertGreater(total["plugin"], 0)
        self.assertGreater(total["refusal"], 0)

    def test_inventory_and_journal_fuzz(self):
        atoms = [None, True, 0, 260, -1, 65536, "MTools", "260", "",
                 1.5, [], {}, ["x"], {"folder": "MTools"}]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inv, backup = root / "inv.json", root / "backup"
            backup.mkdir()
            for seed in SEEDS:
                rng = random.Random(seed + 100)
                for _ in range(200):
                    entry = {k: rng.choice(atoms) for k in
                             ("folder", "name", "connector", "weight")
                             if rng.random() < 0.85}
                    data = ({"plugins": [entry] * rng.randint(0, 3)}
                            if rng.random() < 0.7 else rng.choice(atoms))
                    inv.write_text(json.dumps(data))
                    try:
                        out = I.inventory_from_json(inv)
                    except I.Refusal:
                        continue
                    self.assertTrue(all(
                        p.connector is None or 0 <= p.connector <= 65535
                        for p in out))
            rng = random.Random(SEEDS[0] + 200)
            for _ in range(300):
                journal = {k: rng.choice(atoms + [["MTools"], ["../x"],
                                                  ["a/b"], [None], [1]])
                           for k in ("phase", "backup_dir", "retire",
                                     "add", "retired_done",
                                     "published_done")}
                if rng.random() < 0.3:
                    journal["phase"] = rng.choice(
                        ("publishing", "published"))
                (backup / I.JOURNAL_NAME).write_text(json.dumps(journal))
                try:
                    got = I._read_journal(backup)
                except I.Refusal:
                    continue
                # Anything accepted must be safe to act on: single
                # components only, known phase.
                self.assertIn(got["phase"], ("publishing", "published"))
                for key in ("retire", "add", "retired_done",
                            "published_done"):
                    for n in got.get(key, []):
                        self.assertNotIn("/", n)
                        self.assertNotIn("..", n)

    def test_staging_payload_policy_fuzz_never_raises(self):
        atoms = [None, True, 0, 1, 260, 271, -1, "MDeckAirplay",
                 "NBT-AAD", "placeholder-mit", "notice-only-gpl",
                 "gpl-staged", [], {}, 1.5]
        with tempfile.TemporaryDirectory() as tmp:
            staging = Path(tmp) / "staging"; staging.mkdir()
            mf = staging / I.STAGING_MANIFEST
            for seed in SEEDS:
                rng = random.Random(seed + 300)
                for _ in range(250):
                    policy = [{k: rng.choice(atoms) for k in
                               ("name", "connector", "weight", "kind",
                                "licence", "staged")}
                              for _ in range(rng.randint(0, 3))]
                    if rng.random() < 0.2:
                        policy = rng.choice(atoms)
                    manifest = {
                        "format": 1, "train": "NBTevo_W20204I",
                        "files": {}, "apps": [
                            {"name": "MDeckAirplay", "connector": 271,
                             "weight": 262}],
                        "payload_policy": policy}
                    mf.write_text(json.dumps(manifest))
                    problems = I.verify_staging_tree(staging)
                    self.assertIsInstance(problems, list)
                    self.assertTrue(all(isinstance(s, str)
                                        for s in problems))
                    # A forged policy can never make this verify clean:
                    # files table is empty, so problems must exist.
                    self.assertTrue(problems)
        # Direct validator fuzz: malformed shapes -> problems, no raise.
        rng = random.Random(SEEDS[1])
        for _ in range(200):
            meta = [{k: rng.choice(atoms) for k in
                     ("name", "connector", "kind")} for _ in
                    range(rng.randint(0, 2))]
            problems = payload.validate_payload_meta(
                meta, [{"name": "MDeckTools"}])
            self.assertIsInstance(problems, list)

    def test_hsfz_and_scan_reply_fuzz_three_seeds(self):
        class FakeSock:
            def __init__(self, stream):
                self.stream = bytearray(stream)
            def settimeout(self, t): pass
            def recv(self, n):
                chunk = bytes(self.stream[:n]); del self.stream[:n]
                return chunk
            def sendall(self, data): pass
            def close(self): pass
        def frame(body, ctrl=1):
            return struct.pack(">IH", len(body), ctrl) + body
        outcomes = {"bytes": 0, "timeout": 0}
        for seed in SEEDS:
            rng = random.Random(seed + 400)
            for _ in range(400):
                stream = b""
                for _ in range(rng.randint(0, 6)):
                    ctrl = rng.choice((1, 1, 2, 0x12, 0x77, 0))
                    body = bytes(rng.randrange(256) for _ in
                                 range(rng.randint(0, 14)))
                    if rng.random() < 0.3:
                        body = bytes([0x40, 0xF4]) + body[:6]; ctrl = 1
                    stream += frame(body, ctrl)
                if stream and rng.random() < 0.3:
                    stream = stream[:rng.randrange(len(stream) + 1)]
                t = S.HsfzTransport("127.0.0.1", 6801)
                t.sock = FakeSock(stream)
                try:
                    reply = t.exchange(0x40, b"\x3e\x00", 0.5)
                except S.TransportTimeout:
                    outcomes["timeout"] += 1
                    continue
                outcomes["bytes"] += 1
                self.assertLessEqual(len(reply), S.HsfzTransport.MAX_FRAME)
            # Random scan replies: valid status only, never a crash.
            class RandomTransport:
                def _reply(self, uds):
                    if uds == b"\x3e\x00" and rng.random() < 0.7:
                        return b"\x7e\x00"
                    if rng.random() < 0.25:
                        return bytes([0x59, 0x02, 0x0C]) + bytes(
                            rng.randrange(256)
                            for _ in range(4 * rng.randint(0, 6)))
                    return bytes(rng.randrange(256)
                                 for _ in range(rng.randint(0, 48)))
                def exchange(self, ecu, uds, timeout_s):
                    S.check_read_only(uds)
                    return self._reply(uds)
                def wait_reply(self, ecu, uds, timeout_s):
                    return self._reply(uds)
            ecu = registry.BY_ADDR[0x40]
            for _ in range(400):
                r = S.ScanEngine(RandomTransport(), ident=True).scan_one(ecu)
                self.assertIn(r.status, ("ok", "faults", "no-answer",
                                         "refused"))
        self.assertGreater(outcomes["bytes"], 0)
        self.assertGreater(outcomes["timeout"], 0)

    def test_read_only_allowlist_fuzz_three_seeds(self):
        allowed = {b"\x3e\x00"} \
            | {bytes([0x19, 0x02, m]) for m in S.ALLOWED_MASKS} \
            | {bytes([0x22, d >> 8, d & 0xFF]) for d in S.ALLOWED_DIDS}
        cases = []
        for seed in SEEDS:
            rng = random.Random(seed + 500)
            cases += [bytes(rng.randrange(256)
                            for _ in range(rng.randint(0, 6)))
                      for _ in range(1000)]
        cases += list(allowed) + [None, "3e00", 0x3E00, [0x3E, 0x00],
                                  bytearray(b"\x3e\x00"),
                                  bytes([0x14, 0xFF, 0xFF, 0xFF]),
                                  bytes([0x2E, 0xF1, 0x90]),
                                  bytes([0x31, 0x01, 0xFF, 0x00])]
        for uds in cases:
            try:
                S.check_read_only(uds); passed = True
            except S.ReadOnlyViolation:
                passed = False
            expected = isinstance(uds, (bytes, bytearray)) \
                and bytes(uds) in allowed
            self.assertEqual(passed, expected, repr(uds))

if __name__ == "__main__":
    unittest.main()
