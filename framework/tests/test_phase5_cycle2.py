"""Phase 5 cycle 2 (Team 3 framework): installer-core mock contract,
release hash-chain tamper matrix, bigger HSFZ/lease/journal fuzz, and
regressions for bugs found this cycle. Deterministic, host only."""
import hashlib
import json
import os
import random
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

FW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FW))
sys.path.insert(0, str(FW / "installer-core"))
sys.path.insert(0, str(FW / "release"))

from installer_core import (SCREEN_CONTRACTS, SCREEN_GAPS, InstallerCore,  # noqa: E402
                            screen_state)
from release_core import build_bundle, chain_root_for, verify_bundle  # noqa: E402
from release_core import bundle as bundle_mod  # noqa: E402
from mdeck import demo, installer, lease, scan  # noqa: E402
from mdeck.installer import Refusal  # noqa: E402

# Mock elements transcribed from design render6/render7 + layout.py
# INSTALLER_TARGETS/FOCUS (phase 4). If a mock element is added there,
# it must be added here AND bound in SCREEN_CONTRACTS.
EXPECTED_BUTTONS = {
    "14-installer-inventory": (["Close", "Check again",
                                "Review changes"], "review-changes",
                               "close"),
    "14-installer-nocar": (["Close", "Save report", "Check again"],
                           "check-again", "close"),
    "15-installer-dryrun": (["Back", "Save plan", "Make backup"],
                            "make-backup", "14-installer-inventory"),
    "16-installer-backup": (["Back", "Change USB", "Start install"],
                            "start-install", "15-installer-dryrun"),
    # QA p5c2: cancel-safely is disabled (gap); effective default
    # focus is None, never a dead element.
    "17-installer-progress": (["Back locked", "Cancel safely"],
                              None, None),
    "17-installer-error": (["Close", "Restore backup", "Try again"],
                           "close", "close"),
    "18-installer-verify": (["Restore backup", "Save report", "Done"],
                           "done", "done"),
    "19-installer-rollback": (["Keep MDeck", "Restore backup"],
                              "keep-mdeck", "keep-mdeck"),
    "20-installer-gate": (["Save report", "Close"], "close", "close"),
}
EXPECTED_ROWS = {
    "14-installer-inventory": ["head-unit", "existing-legacy-apps",
                               "android-auto", "other-plugins",
                               "next-dry-run"],
    "14-installer-nocar": ["head-unit", "what-to-check",
                           "your-current-apps", "never-guesses-note"],
    "15-installer-dryrun": ["app-table", "not-in-default",
                            "reserved-not-installed"],
    "16-installer-backup": ["current-apps-settings", "backup-location",
                            "rollback", "before-you-start"],
    "17-installer-progress": ["progress-summary",
                              "step-backup-verified",
                              "step-legacy-copied", "step-writing",
                              "step-checking", "step-first-start"],
    "17-installer-error": ["backup", "mdeck-apps",
                           "android-auto-other-plugins", "retry-note"],
    "18-installer-verify": ["mdeck-apps", "android-auto",
                            "other-plugins", "backup-rollback",
                            "in-the-car"],
    "19-installer-rollback": ["apps-go-back", "settings-go-back",
                              "android-auto-other-plugins",
                              "one-more-check"],
    "20-installer-gate": ["found-train", "this-build-needs",
                          "why-stopped", "what-to-do-next",
                          "current-apps-still-work"],
}
SHELL = ["brand", "installer-label", "chip", "step-rail",
         "android-auto-rail", "footer-note", "title", "subtitle"]


class InstallerContractTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name)
        self.core = InstallerCore()

    def tearDown(self):
        self.td.cleanup()

    def assert_screen(self, result, screen):
        st = screen_state(result)
        self.assertEqual(st["screen"], screen)
        json.dumps(st)  # GUI-bindable pure data
        labels, default, back = EXPECTED_BUTTONS[screen]
        self.assertEqual([b["label"] for b in st["buttons"]], labels)
        self.assertEqual(st["default_focus"], default)
        self.assertEqual([b["id"] for b in st["buttons"]
                          if b["default_focus"]],
                         [default] if default else [])
        self.assertEqual(st["back_target"], back)
        self.assertEqual([r["id"] for r in st["rows"]],
                         EXPECTED_ROWS[screen])
        self.assertEqual(st["elements"],
                         SHELL + EXPECTED_ROWS[screen]
                         + [b["id"] for b in st["buttons"]])
        self.assertEqual([r["label"] for r in st["step_rail"]],
                         ["Check car", "Review changes", "Backup",
                          "Install", "Verify"])
        self.assertEqual(st["android_auto_rail"]["state"], "Untouched")
        for gap in st["gaps"]:
            self.assertIn(gap["element"], st["elements"])
        return st

    def test_contract_table_covers_every_mock_element(self):
        self.assertEqual(set(SCREEN_CONTRACTS), set(EXPECTED_BUTTONS))
        self.assertEqual(set(SCREEN_GAPS), set(EXPECTED_BUTTONS))
        for screen, contract in SCREEN_CONTRACTS.items():
            self.assertEqual(contract["row_ids"], EXPECTED_ROWS[screen])
            self.assertEqual(contract["elements"],
                             SHELL + contract["row_ids"]
                             + [b["id"] for b in contract["buttons"]])

    def test_full_session_every_screen_bound(self):
        inv = installer.inventory_from_json(
            FW / "fixtures" / "both-collisions.json")
        plugins = self.root / "Plugins"
        demo.materialise_hu(inv, plugins)
        r = self.core.load_inventory(
            FW / "fixtures" / "both-collisions.json",
            train="NBTevo_W20204I")
        st = self.assert_screen(r, "14-installer-inventory")
        self.assertEqual(st["chip"]["label"], "NBTevo_W20204I")
        self.assertIsNone(r.data["android_auto"]["version"])
        self.assertTrue(r.data["collisions_present"])
        self.assertTrue(r.data["nothing_changed"])

        r = self.core.make_plan()
        st = self.assert_screen(r, "15-installer-dryrun")
        table = r.data["table"]
        self.assertEqual([t["connector"] for t in table],
                         list(range(260, 274)))
        self.assertEqual([t["display_name"] for t in table[:3]],
                         ["Gauges", "Shift", "Warm-up"])
        statuses = {t["connector"]: t["status"] for t in table}
        self.assertEqual(statuses[271], "optional-not-selected")
        self.assertEqual(statuses[272], "conditional")
        self.assertEqual(statuses[273], "optional-not-selected")  # Phase 9
        self.assertEqual(r.data["reserved"][-1]["connector"], 274)
        self.assertTrue(r.data["dry_run"])

        r = self.core.backup_preview()
        st = self.assert_screen(r, "16-installer-backup")
        self.assertIsNone(r.data["total_bytes"])  # never invented
        self.assertFalse(r.data["backup_verified"])
        buttons = {b["id"]: b for b in st["buttons"]}
        self.assertFalse(buttons["change-usb"]["enabled"])  # gap
        self.assertIn("change-usb",
                      [g["element"] for g in st["gaps"]])
        r = self.core.backup_preview(plugins)
        self.assertGreater(r.data["total_bytes"], 0)

        staging = self.root / "staging"
        r = self.core.stage(staging)
        st = self.assert_screen(r, "17-installer-progress")
        self.assertTrue(st["progress"]["percent_derived"])
        self.assertFalse({b["id"]: b for b in st["buttons"]}
                         ["cancel-safely"]["enabled"])  # gap, not fake

        r = self.core.verify()
        st = self.assert_screen(r, "18-installer-verify")
        self.assertFalse(r.data["per_app_answer_checked"])  # gap
        self.assertEqual(r.data["app_count"], 11)

        backup = self.root / "backup"
        backup.mkdir()
        r = self.core.publish_local(staging, plugins, backup)
        self.assertTrue(r.ok, r.summary)
        self.assert_screen(r, "17-installer-progress")

        r = self.core.rollback_preview()
        st = self.assert_screen(r, "19-installer-rollback")
        self.assertTrue(r.data["confirm_required"])
        self.assertTrue(r.data["nothing_changed"])
        self.assertEqual(st["default_focus"], "keep-mdeck")

        r = self.core.rollback()
        st = self.assert_screen(r, "19-installer-rollback")
        self.assertEqual(st["variant"], "done")
        self.assertFalse({b["id"]: b for b in st["buttons"]}
                         ["restore-backup"]["enabled"])

    def test_nocar_error_and_gate_screens(self):
        r = InstallerCore().load_inventory(self.root / "nope.json")
        st = self.assert_screen(r, "14-installer-nocar")
        self.assertFalse(r.ok)
        self.assertEqual(st["chip"]["label"], "No head unit")

        # Unknown train at inventory routes to gate, fail-closed.
        r = InstallerCore().load_inventory(
            FW / "fixtures" / "clean-car.json",
            train="NBTevo_X00000X")
        st = self.assert_screen(r, "20-installer-gate")
        self.assertFalse(r.ok)
        self.assertEqual(r.data["found_train"], "NBTevo_X00000X")
        self.assertEqual(r.data["needs"], "W20204I / V20153I")
        self.assertTrue(r.data["nothing_changed"])

        # No train supplied: chip/row say unknown, never mock train.
        r = InstallerCore().load_inventory(
            FW / "fixtures" / "clean-car.json")
        st = self.assert_screen(r, "14-installer-inventory")
        self.assertEqual(st["chip"]["label"], "train not read")
        self.assertEqual(st["rows"][0]["state"], "Unknown")

        # Verify failure binds to the 17 error layout.
        core = InstallerCore()
        core.load_inventory(FW / "fixtures" / "clean-car.json")
        core.make_plan()
        staging = self.root / "staging"
        self.assertTrue(core.stage(staging).ok)
        victim = staging / "MDeckCodes" / "payload.txt"
        victim.write_bytes(b"tampered")
        r = core.verify()
        self.assertFalse(r.ok)
        st = self.assert_screen(r, "17-installer-error")
        self.assertEqual(st["default_focus"], "close")

        # Apply refusal still binds to gate, apply never enabled.
        r = core.apply_to_car()
        self.assertEqual(r.code, "apply-refused")
        self.assert_screen(r, "20-installer-gate")

    def test_save_plan_and_report_implemented(self):
        self.core.load_inventory(FW / "fixtures" / "clean-car.json")
        plan = self.core.make_plan()
        out = self.root / "plan.txt"
        r = self.core.save_plan(out)
        self.assertTrue(r.ok, r.summary)
        self.assertIn("MDeckGauges", out.read_text())
        report = self.root / "report.json"
        r = self.core.save_report(plan, report)
        self.assertTrue(r.ok, r.summary)
        self.assertEqual(json.loads(report.read_text())["step"], "plan")
        link = self.root / "link.txt"
        os.symlink(out, link)
        self.assertFalse(self.core.save_plan(link).ok)
        self.assertFalse(self.core.save_report(plan, "/var/evil").ok)


def _rewrite_zip(path, files, order=None):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name in (order or sorted(files)):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            # Phase 7: canonical bundle encoding is deflate level 9;
            # a mutated bundle must use it too, or verify refuses on
            # encoding before the mutation under test is reached.
            z.writestr(info, files[name], compresslevel=9)
    return path


class ReleaseChainTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = Path(self.td.name)
        built = build_bundle("1.0.0", self.root / "a.zip",
                             extra_files={"docs/notes.txt": b"hi\n"})
        self.built = built
        with zipfile.ZipFile(built["path"]) as z:
            self.files = {n: z.read(n) for n in z.namelist()}
        self.manifest = json.loads(self.files["bundle-manifest.json"])

    def tearDown(self):
        self.td.cleanup()

    def _verify_mutated(self, files, order=None):
        out = _rewrite_zip(self.root / "mut.zip", files, order)
        return verify_bundle(out)

    def _with_manifest(self, mutate):
        files = dict(self.files)
        manifest = json.loads(json.dumps(self.manifest))
        mutate(manifest, files)
        files["bundle-manifest.json"] = (
            json.dumps(manifest, indent=1, sort_keys=True)
            + "\n").encode()
        return files

    def test_chain_shape_unsigned_and_reproducible(self):
        m = self.manifest
        self.assertEqual(m["format"], 2)
        self.assertIs(m["signed"], False)
        self.assertIsNone(m["signature"])
        self.assertEqual(m["chain_root"], self.built["chain_root"])
        seed, links, root = chain_root_for("1.0.0", m["files"])
        self.assertEqual((m["chain_seed"], m["chain_root"]),
                         (seed, root))
        self.assertTrue(all(m["files"][n]["chain"] == links[n]
                            for n in links))
        again = build_bundle("1.0.0", self.root / "b.zip",
                             extra_files={"docs/notes.txt": b"hi\n"})
        self.assertEqual(again["sha256"], self.built["sha256"])
        self.assertEqual(again["chain_root"], self.built["chain_root"])
        self.assertIn(b"UNSIGNED", self.files["NOTICE.txt"])
        self.assertIn(b"UNSIGNED", self.files["README-RELEASE.txt"])

    def test_every_file_mutation_refused(self):
        # Every entry (all file classes: NOTICE, README, manifests,
        # descriptors, placeholder payloads, per-app NOTICE, AirPlay
        # GPL notice, Tune/Updates placeholders, extra doc, and the
        # bundle manifest itself) flipped one byte -> refused.
        classes = set()
        for name in sorted(self.files):
            files = dict(self.files)
            data = bytearray(files[name])
            data[len(data) // 2] ^= 0x01
            files[name] = bytes(data)
            problems = self._verify_mutated(files)
            self.assertTrue(problems, f"{name} mutation verified!")
            classes.add(name.split("/")[-1].split(".")[-1])
        self.assertEqual(len(self.files), 66)  # +writeops manifest, phase 9

    def test_manifest_field_mutations_refused(self):
        mutations = [
            lambda m, f: m.update(version="9.9.9"),
            lambda m, f: m.update(format=1),
            lambda m, f: m.update(signed=True),
            lambda m, f: m.update(signature="forged"),
            lambda m, f: m.update(chain_root="0" * 64),
            lambda m, f: m.update(chain_seed="0" * 64),
            lambda m, f: m.update(chain_algorithm="md5"),
            lambda m, f: m.update(extra_key=1),
            lambda m, f: m.pop("pins"),
            lambda m, f: m["pins"].update(
                {"CalgonDD/Custom-ID6-Apps": "v0.0.0"}),
            lambda m, f: m["staging_classes"].update(A=1),
            lambda m, f: m["files"]["NOTICE.txt"].update(
                sha256="0" * 64),
            lambda m, f: m["files"]["NOTICE.txt"].update(size=1),
            lambda m, f: m["files"]["NOTICE.txt"].update(connector=260),
            lambda m, f: m["files"]["NOTICE.txt"].update(
                staging_class="B"),
            lambda m, f: m["files"]["NOTICE.txt"].update(
                chain="0" * 64),
            lambda m, f: m["files"]["NOTICE.txt"].update(extra=1),
            lambda m, f: m["files"]["NOTICE.txt"].pop("chain"),
            lambda m, f: m["files"].pop("docs/notes.txt"),
        ]
        for i, mutate in enumerate(mutations):
            problems = self._verify_mutated(self._with_manifest(mutate))
            self.assertTrue(problems, f"mutation {i} verified!")
        # Non-canonical manifest JSON (same data, other spacing).
        files = dict(self.files)
        files["bundle-manifest.json"] = json.dumps(
            self.manifest).encode()
        self.assertTrue(self._verify_mutated(files))
        # Deleted / added / reordered entries.
        files = dict(self.files)
        del files["docs/notes.txt"]
        self.assertTrue(self._verify_mutated(files))
        files = dict(self.files)
        files["docs/extra.txt"] = b"extra\n"
        self.assertTrue(self._verify_mutated(files))
        order = sorted(self.files, reverse=True)
        self.assertTrue(self._verify_mutated(self.files, order))

    def test_rehash_without_rechain_refused(self):
        def mutate(m, f):
            f["docs/notes.txt"] = b"forged notes\n"
            entry = m["files"]["docs/notes.txt"]
            entry["sha256"] = hashlib.sha256(
                f["docs/notes.txt"]).hexdigest()
            entry["size"] = len(f["docs/notes.txt"])
            # chain link + root deliberately left stale
        problems = self._verify_mutated(self._with_manifest(mutate))
        self.assertTrue(any("chain" in p for p in problems), problems)

    def test_rechained_canonical_file_still_refused(self):
        def mutate(m, f):
            name = "MDeckCodes/payload.txt"
            f[name] = b"forged payload\n"
            entry = m["files"][name]
            entry["sha256"] = hashlib.sha256(f[name]).hexdigest()
            entry["size"] = len(f[name])
            _, links, root = chain_root_for(m["version"], m["files"])
            for n, link in links.items():
                m["files"][n]["chain"] = link
            m["chain_root"] = root
        problems = self._verify_mutated(self._with_manifest(mutate))
        self.assertTrue(any("canonical" in p for p in problems),
                        problems)

    def test_fully_rechained_extra_doc_is_unsigned_limit(self):
        # Honest limit: unsigned chain = internal consistency only.
        # A rebuilt extra doc with a recomputed chain verifies, and
        # the bundle still states signed=False; authenticity needs
        # an out-of-band sha256. No key is invented to hide this.
        def mutate(m, f):
            f["docs/notes.txt"] = b"rebuilt notes\n"
            entry = m["files"]["docs/notes.txt"]
            entry["sha256"] = hashlib.sha256(
                f["docs/notes.txt"]).hexdigest()
            entry["size"] = len(f["docs/notes.txt"])
            _, links, root = chain_root_for(m["version"], m["files"])
            for n, link in links.items():
                m["files"][n]["chain"] = link
            m["chain_root"] = root
        files = self._with_manifest(mutate)
        self.assertEqual(self._verify_mutated(files), [])
        manifest = json.loads(files["bundle-manifest.json"])
        self.assertIs(manifest["signed"], False)
        self.assertNotEqual(
            hashlib.sha256((self.root / "mut.zip").read_bytes())
            .hexdigest(), self.built["sha256"])


class FakeSock:
    def __init__(self, data, chunk=None):
        self.data, self.sent, self.chunk = data, [], chunk

    def settimeout(self, _):
        pass

    def recv(self, n):
        if self.chunk:
            n = min(n, self.chunk)
        out, self.data = self.data[:n], self.data[n:]
        return out

    def sendall(self, data):
        self.sent.append(data)

    def close(self):
        pass


def _frame(ctrl, body):
    return struct.pack(">IH", len(body), ctrl) + body


class BiggerFuzzTests(unittest.TestCase):
    def test_hsfz_20_seeds_30000_streams(self):
        # Cycle 1: 5,000 streams. Cycle 2: 20 seeds x 1,500, junk
        # frames guaranteed non-accepting (wrong ctrl/target/source/
        # stale SID) + alive + optional valid reply, chunked recv.
        replies = timeouts = acks = 0
        for seed in range(20270101, 20270121):
            rng = random.Random(seed)
            for _ in range(1500):
                ecu = rng.choice([0x12, 0x13, 0x40, 0x60])
                frames = b""
                want_acks = 0
                for _ in range(rng.randrange(0, 7)):
                    kind = rng.randrange(6)
                    if kind == 0:      # alive check
                        frames += _frame(0x12, b"\x00\xf4")
                        want_acks += 1
                    elif kind == 1:    # wrong control
                        frames += _frame(rng.choice([0, 2, 0x13, 99]),
                                         bytes([ecu, 0xF4, 0x59, 0x02]))
                    elif kind == 2:    # not for tester
                        frames += _frame(1, bytes(
                            [ecu, rng.choice([0, 0xF3, 0xF5]), 0x59]))
                    elif kind == 3:    # late other ECU
                        other = (ecu + rng.randrange(1, 200)) % 256
                        frames += _frame(1, bytes([other, 0xF4, 0x59,
                                                   0x02, 0x0C]))
                    elif kind == 4:    # stale negative
                        frames += _frame(1, bytes(
                            [ecu, 0xF4, 0x7F,
                             rng.choice([0x3E, 0x22, 0x14]), 0x31]))
                    else:              # stale positive
                        frames += _frame(1, bytes(
                            [ecu, 0xF4,
                             rng.choice([0x7E, 0x62]), 0x00]))
                valid = rng.random() < 0.5
                if valid:
                    frames += _frame(1, bytes([ecu, 0xF4, 0x59, 0x02,
                                               0x0C, 0xAA]))
                t = scan.HsfzTransport("127.0.0.1", 6801)
                t.sock = FakeSock(frames,
                                  chunk=rng.choice([None, 1, 3, 7]))
                try:
                    reply = t.exchange(ecu, b"\x19\x02\x0c", 0.5)
                    self.assertTrue(valid, "junk accepted as reply")
                    self.assertEqual(reply, b"\x59\x02\x0c\xaa")
                    replies += 1
                except scan.TransportTimeout:
                    self.assertFalse(valid, "valid reply dropped")
                    timeouts += 1
                sent = t.sock.sent
                self.assertEqual(sent[0][6:],
                                 bytes([0xF4, ecu, 0x19, 0x02, 0x0C]))
                for extra in sent[1:]:
                    self.assertEqual(extra[4:6], b"\x00\x13")
                    self.assertEqual(extra[6:], b"\x00\xf4")
                    acks += 1
                if valid:
                    self.assertEqual(len(sent) - 1, want_acks)
        self.assertGreater(replies, 10000)
        self.assertGreater(timeouts, 10000)
        self.assertGreater(acks, 1000)

    def test_lease_queue_model_fuzz_30000_ops(self):
        rng = random.Random(20270201)
        now = [1000.0]
        q = lease.FairLeaseQueue(clock=lambda: now[0], ticket_ttl_s=5.0)
        names = [f"app{i}" for i in range(6)]
        for _ in range(30000):
            now[0] += rng.choice([0, 0.1, 0.3, 1.0, 6.0])
            name = rng.choice(names)
            op = rng.randrange(6)
            if op == 0:
                pos = q.enqueue(name)
                self.assertTrue(pos == -1 or 0 <= pos < len(q.queue))
            elif op == 1:
                was_holder = q.holder
                was_queued = [n for n, _ in q.queue]
                granted = q.try_grant(name)
                if granted and was_holder != name:
                    # Head may have expired inside try_grant, so the
                    # invariant is: was queued, nobody ahead of it
                    # was still fresh (checked via holder result).
                    self.assertIsNone(was_holder)
                    self.assertFalse(q.nbt_aad_active)
                    self.assertIn(name, was_queued)
                    self.assertEqual(q.holder, name)
            elif op == 2:
                q.release(name)
            elif op == 3:
                q.holder_crashed()
                self.assertIsNone(q.holder)
            elif op == 4:
                q.set_nbt_aad_active(rng.random() < 0.3)
            else:
                q.enqueue(name)
                q.try_grant(name)
            queued = [n for n, _ in q.queue]
            self.assertEqual(len(queued), len(set(queued)))
            if q.holder is not None:
                self.assertNotIn(q.holder, queued)
        self.assertGreater(sum(q.grants.values()), 100)

    def test_lease_heartbeat_decision_fuzz_30000(self):
        rng = random.Random(20270202)
        yields = holds = 0
        for _ in range(30000):
            now = rng.choice([0.0, 100.0, 1000.0])
            remaining = rng.choice([-1.0, 0.0, 0.1, 0.359, 0.36,
                                    0.361, 0.5, 2.0])
            waiter = rng.random() < 0.5
            holder = lease.GatewayLease(
                port=44999, clock=lambda n=now: n,
                inbox=[1] if waiter else [])
            holder.sock = FakeSock(b"")
            holder.sock.fileno = lambda: 3
            holder.until = now + remaining
            holder.waiter_seen = rng.random() < 0.3
            seen = waiter or holder.waiter_seen
            step_aside = holder.heartbeat()
            expect = seen and (now >= holder.until or
                               holder.until - now <= (
                                   lease.LEASE_MS
                                   - lease.MIN_LEASE_MS) / 1000)
            self.assertEqual(step_aside, expect)
            if step_aside:
                yields += 1
                self.assertAlmostEqual(holder.retry_at,
                                       now + lease.YIELD_MS / 1000)
            else:
                holds += 1
                if not seen and remaining <= 0:
                    self.assertAlmostEqual(
                        holder.until, now + lease.LEASE_MS / 1000)
            holder.sock = None
        self.assertGreater(yields, 1000)
        self.assertGreater(holds, 1000)

    def test_journal_mutation_fuzz_12000(self):
        rng = random.Random(20270301)
        base = {"phase": "publishing", "backup_dir": "MDeck-Backup-X",
                "retire": ["MTools"], "add": ["MDeckTools"],
                "retired_done": [], "published_done": []}
        atoms = [None, 0, 1, True, "x", "", [], {}, ["NBT-AAD"],
                 ["../x"], ["MTools"], ["MDeckTools"], [None], [1],
                 "published", "publishing", "MDeck-Backup-Y",
                 ["MTools", "MTools"], 10 ** 20]
        accepted = refused = 0
        with tempfile.TemporaryDirectory() as td:
            backup = Path(td)
            for _ in range(12000):
                mutated = json.loads(json.dumps(base))
                for _ in range(rng.randrange(1, 4)):
                    key = rng.choice(list(base) + ["evil"])
                    if rng.random() < 0.15 and key in mutated:
                        del mutated[key]
                    else:
                        mutated[key] = rng.choice(atoms)
                (backup / installer.JOURNAL_NAME).write_text(
                    json.dumps(mutated))
                try:
                    journal = installer._read_journal(backup)
                except Refusal:
                    refused += 1
                    continue
                accepted += 1
                self.assertEqual(set(journal), set(base))
                self.assertIn(journal["phase"],
                              ("publishing", "published"))
                self.assertTrue(set(journal["add"])
                                <= set(installer.BY_NAME))
                superseded = {n for a in installer.APPS
                              for n in a.supersedes}
                self.assertTrue(set(journal["retire"]) <= superseded)
                self.assertTrue(set(journal["published_done"])
                                <= set(journal["add"]))
                self.assertTrue(set(journal["retired_done"])
                                <= set(journal["retire"]))
                self.assertFalse(set(journal["add"])
                                 & set(journal["retire"]))
        self.assertGreater(refused, 10000)
        self.assertGreater(accepted, 0)

    def test_crafted_journal_recover_fuzz_foreign_untouched(self):
        rng = random.Random(20270302)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            plugins, staging, backup = (root / "Plugins",
                                        root / "staging",
                                        root / "backup")
            for d in (plugins, staging, backup):
                d.mkdir()
            foreign = plugins / "NBT-AAD"
            foreign.mkdir()
            (foreign / "keep.txt").write_text("foreign")
            before = installer.snapshot_tree(plugins, ["NBT-AAD"])
            names = ["NBT-AAD", "MTools", "MDeckTools", "../x",
                     "OwlDrive", "MDeckCodes", "SaveDiag"]
            for _ in range(300):
                journal = {
                    "phase": rng.choice(["publishing", "published"]),
                    "backup_dir": rng.choice(
                        ["MDeck-Backup-X", "../outside", "Plugins"]),
                    "retire": rng.sample(names, rng.randrange(0, 3)),
                    "add": rng.sample(names, rng.randrange(0, 3)),
                    "retired_done": rng.sample(names,
                                               rng.randrange(0, 3)),
                    "published_done": rng.sample(names,
                                                 rng.randrange(0, 3))}
                (backup / installer.JOURNAL_NAME).write_text(
                    json.dumps(journal))
                try:
                    installer.recover_transaction(staging, plugins,
                                                  backup)
                except Refusal:
                    pass
                self.assertEqual(
                    installer.snapshot_tree(plugins, ["NBT-AAD"]),
                    before)
                self.assertTrue((foreign / "keep.txt").is_file())


class Cycle2RegressionTests(unittest.TestCase):
    def test_fair_lease_broken_clock_refuses(self):
        # Was: enqueue ok, try_grant silently emptied queue (starve).
        for clock in (lambda: float("nan"), lambda: float("inf"),
                      lambda: "now", lambda: True):
            q = lease.FairLeaseQueue(clock=clock)
            with self.assertRaises(ValueError):
                q.enqueue("a")
            with self.assertRaises(ValueError):
                q.try_grant("a")

    def test_journal_exact_shape_and_partial_write(self):
        with tempfile.TemporaryDirectory() as td:
            backup = Path(td)
            base = {"phase": "publishing",
                    "backup_dir": "MDeck-Backup-X", "retire": [],
                    "add": [], "retired_done": [],
                    "published_done": []}
            for mutated in ({k: v for k, v in base.items()
                             if k != "add"},
                            dict(base, evil=1)):
                (backup / installer.JOURNAL_NAME).write_text(
                    json.dumps(mutated))
                with self.assertRaises(Refusal):
                    installer._read_journal(backup)
            # Partial os.write (3 bytes/call) must still write whole.
            real_write = os.write
            with mock.patch.object(
                    installer.os, "write",
                    lambda fd, data: real_write(fd, data[:3])):
                installer._write_journal(backup, base)
            self.assertEqual(installer._read_journal(backup), base)


if __name__ == "__main__":
    unittest.main()
