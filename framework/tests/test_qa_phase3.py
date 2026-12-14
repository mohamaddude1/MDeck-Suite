"""Independent QA Phase 3 (retry): adversarial regression tests.

Every test here was a live probe first. Bugs found by this pass and
fixed in mdeck/*.py are marked REGRESSION; the rest independently
re-verify team claims (f90logic gates, staging tamper/foreign/crash,
lease/NBT-AAD, HSFZ corrupt/late/duplicate, touch dead zones,
connector allocation, licences, --apply refused). Host only:
synthetic FS, simulated ECUs, localhost TCP. No car, no exe.
"""
import json
import math
import shutil
import socket
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from mdeck import cli, f90logic as F, input as inp, installer as I
from mdeck import lease as L, registry as R, scan as S, sim
from mdeck.collector import DiagnosticsBusy, SharedCollector

ROOT = Path(__file__).resolve().parents[2]  # id6-f90-suite/


def gate(t=0, park=True, speed=0, ign=True, eng=False):
    return F.VehicleGate(t=t, park=park, speed_kmh=speed,
                         ignition_on=ign, engine_on=eng)


def free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class F90GateAdversarial(unittest.TestCase):
    def test_nan_inf_max_age_never_fresh(self):  # REGRESSION fail-open
        g = gate(t=0)
        for bad in (math.nan, math.inf, -1, "2", True):
            ok, _ = g.parked_speed0(9999, bad)
            self.assertFalse(ok, bad)
        with self.assertRaises(ValueError):
            F.StrobeGate(gate_max_age_s=math.nan)
        with self.assertRaises(ValueError):
            F.ClearFlow(gate_max_age_s=math.inf)
        with self.assertRaises(ValueError):
            F.BalanceConfig(stale_s=math.inf)

    def test_moving_or_unknown_strobe_refused_and_step_hands_back(self):
        for g in (gate(speed=5), gate(park=None), gate(speed=None),
                  gate(park=1), gate(speed=False)):
            s = F.StrobeGate()
            self.assertFalse(s.start(g, 0, confirm="strobe:start")[0], g)
        s = F.StrobeGate()
        s.start(gate(), 0, confirm="strobe:start")
        s.open_session(F.BDC, gate(), 0)
        s.rear_indicator("left", True, gate(), 0)
        ok, why, actions = s.rear_indicator(
            "right", True, gate(t=1, speed=3), 1)  # moving mid-show
        self.assertFalse(ok)
        self.assertTrue(any(a.kind == "bdc-handback" for a in actions))
        self.assertEqual(s.held, [])

    def test_stale_witness_step_refused(self):
        s = F.StrobeGate()
        s.start(gate(t=0), 0, confirm="strobe:start")
        s.open_session(F.BDC, gate(t=0), 0)
        ok, _, _ = s.hold_output(0x10, 100, gate(t=0), 100)  # stale
        self.assertFalse(ok)
        self.assertEqual(s.held, [])

    def test_bad_output_and_fn_bytes_refused_not_crash(self):  # REGRESSION
        s = F.StrobeGate()
        s.start(gate(), 0, confirm="strobe:start")
        s.open_session(F.BDC, gate(), 0)
        for bad in (256, -1, 3.0, "16", True, None):
            self.assertFalse(s.hold_output(bad, 100, gate(), 0)[0], bad)
            self.assertFalse(s.timed_function(bad, 10, gate(), 0)[0], bad)
        self.assertFalse(s.hold_output(0x10, 50.5, gate(), 0)[0])

    def test_manual_off_handback_tracked_until_confirmed(self):  # REGRESSION
        s = F.StrobeGate()
        s.start(gate(), 0, confirm="strobe:start")
        for ecu in (F.BDC, F.FLM_LEFT):
            s.open_session(ecu, gate(), 0)
        s.rear_indicator("left", True, gate(), 0)
        s.rear_indicator("left", False, gate(), 0)
        self.assertIn(0x20, s.awaiting_handback)
        self.assertFalse(s.zero_held)
        s.handback_result(0x20, True, 1)
        self.assertNotIn(0x20, s.awaiting_handback)

    def test_handback_budget_resets_per_hold_and_off_once(self):  # REGRESSION
        s = F.StrobeGate(handback_retries=1)
        s.start(gate(), 0, confirm="strobe:start")
        s.open_session(F.BDC, gate(), 0)
        s.hold_output(0x10, 100, gate(), 0)
        s.stop(0)
        s.handback_result(0x10, False, 0)
        self.assertEqual(s.retry_handback(0)[0].kind, "bdc-handback")
        s.handback_result(0x10, False, 0)
        self.assertEqual(s.retry_handback(0)[0].kind, "bdc-held-off")
        self.assertEqual(s.retry_handback(0), [])  # off sent once only
        s.handback_result(0x10, True, 0)           # worker confirms
        s.start(gate(t=1), 1, confirm="strobe:start")
        s.open_session(F.BDC, gate(t=1), 1)
        s.hold_output(0x10, 100, gate(t=1), 1)     # fresh budget
        s.stop(1)
        s.handback_result(0x10, False, 1)
        self.assertEqual(s.retry_handback(1)[0].kind, "bdc-handback")

    def test_tick_bad_clock_hands_back(self):  # REGRESSION
        s = F.StrobeGate()
        s.start(gate(t=10), 10, confirm="strobe:start")
        s.open_session(F.BDC, gate(t=10), 10)
        s.hold_output(0x10, 100, gate(t=10), 10)
        self.assertTrue(s.tick(math.nan))
        self.assertEqual(s.held, [])


class BankAndScanLogic(unittest.TestCase):
    def sample(self, addr, t, boost, amb=100.0, cool=90.0):
        return F.BankSample(addr, t, boost_abs_kpa=boost,
                            ambient_kpa=amb, coolant_c=cool)

    def test_banks_never_merged_headline_is_lower(self):
        m = F.BankBalanceMonitor()
        r = m.evaluate(self.sample(0x12, 0, 280), self.sample(0x13, 0, 300), 0)
        self.assertEqual(r.headline_kpa, 180)      # lower bank, not mean
        self.assertEqual(r.weaker_bank, 0x12)
        with self.assertRaises(ValueError):        # swapped slots
            m.evaluate(self.sample(0x13, 0, 280), self.sample(0x12, 0, 300), 0)
        with self.assertRaises(ValueError):        # float address
            m.evaluate(self.sample(18.0, 0, 280), self.sample(0x13, 0, 300), 0)

    def test_stale_bank_unknown_no_fallback(self):
        m = F.BankBalanceMonitor()
        r = m.evaluate(self.sample(0x12, 0, 280), self.sample(0x13, 0, 300), 100)
        self.assertEqual(r.status, "unknown")
        self.assertIsNone(r.headline_kpa)

    def test_learned_skip_ignored_and_most_refused(self):
        p = F.ScanPlan("full", silent_history={0x53: 99, 0x59: 99})
        self.assertEqual(len(p.addresses), 36)     # silent still asked
        self.assertIn(0x5D, p.addresses)
        self.assertNotIn(0x50, p.addresses)
        ok, why = F.ScanPlan("full").start(True, transport="MOST",
                                           nbt_aad_active=True)
        self.assertFalse(ok)
        self.assertIn("HSFZ-only", why)
        # truthy strings are not a lease / not foreground
        self.assertFalse(F.ScanPlan("full").start("false")[0])
        self.assertFalse(F.ScanPlan("full").start(True, foreground="yes")[0])

    def test_late_duplicate_unknown_replies_dropped(self):
        p = F.ScanPlan("full")
        p.start(True)
        self.assertTrue(p.record(0x12, "ok"))
        self.assertFalse(p.record(0x12, "faults"))   # duplicate
        self.assertFalse(p.record(0x50, "ok"))       # wrong KAFAS addr
        self.assertFalse(p.accept_reply(0x13, 0x12))  # late for prev ECU
        self.assertEqual(p.results, {0x12: "ok"})


class ClearFlowAdversarial(unittest.TestCase):
    def flow(self):
        c = F.ClearFlow()
        c.record_snapshot_reply(0x12, bytes.fromhex("59020c1381042f"), 0)
        c.request_clear(0x12, gate(), 0)
        return c

    def test_clear_never_retransmitted(self):
        c = self.flow()
        ok, action = c.confirm(0x12, ["138104"], gate(), 1)
        self.assertTrue(ok)
        self.assertEqual(action.payload, b"\x14\xff\xff\xff")
        c.clear_reply(0x12, None, 2)               # ambiguous delivery
        ok, _ = c.confirm(0x12, ["138104"], gate(t=3), 3)
        self.assertFalse(ok)                       # no resend, ever
        ok, _ = c.record_reread_reply(0x12, bytes.fromhex("59020c1381042f"), 4)
        self.assertEqual(c.state, "still-present")  # not claimed cleared

    def test_clear_all_and_moving_refused(self):
        c = F.ClearFlow()
        c.record_snapshot_reply(0x12, bytes.fromhex("59020c1381042f"), 0)
        self.assertFalse(c.request_clear(None, gate(), 0)[0])
        self.assertFalse(c.request_clear([0x12, 0x13], gate(), 0)[0])
        self.assertFalse(c.request_clear(0x40, gate(), 0)[0])  # BDC v1
        self.assertFalse(c.request_clear(18.0, gate(), 0)[0])  # REGRESSION
        self.assertFalse(c.request_clear(0x12, gate(speed=2), 0)[0])
        self.assertFalse(c.request_clear(0x12, gate(eng=True), 0)[0])

    def test_bad_confirm_codes_and_reply_refused_not_crash(self):  # REGRESSION
        for bad in (None, [123], "138104", 138104):
            self.assertFalse(self.flow().confirm(0x12, bad, gate(), 1)[0], bad)
        c = self.flow()
        c.confirm(0x12, ["138104"], gate(), 1)
        ok, why = c.clear_reply(0x12, "garbage", 2)
        self.assertTrue(ok)
        self.assertIn("re-read", why)


class StagingTamperForeignCrash(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.root = Path(self.td.name)
        self.plugins = self.root / "Plugins"
        self.backup = self.root / "backup"
        self.staging = self.root / "staging"
        for d in (self.plugins, self.backup):
            d.mkdir()
        # Foreign resident that must survive everything byte-identical.
        aad = self.plugins / "NBT-AAD"
        aad.mkdir()
        (aad / "aad.bin").write_bytes(b"\x00foreign\xff")
        self.foreign_before = I.snapshot_tree(self.plugins, ["NBT-AAD"])
        self.plan = I.build_plan(
            [I.Plugin("NBT-AAD", "NBT-AAD", None, "foreign"),
             I.Plugin("MTools", "MTools", 247, "legacy-calgondd")],
            "NBTevo_W20204I", selection=("MDeckTools",))
        (self.plugins / "MTools").mkdir()
        (self.plugins / "MTools" / "MTools.manifest").write_text("legacy")

    def stage(self):
        I.build_staging_tree(self.plan, self.staging)
        self.assertEqual(I.verify_staging_tree(self.staging), [])

    def manifest(self):
        mf = self.staging / I.STAGING_MANIFEST
        return mf, json.loads(mf.read_text())

    def test_structural_tamper_caught(self):  # REGRESSION x5
        variants = []
        def prune(st):
            shutil.rmtree(st / "MDeckTools")
            mf, m = self.manifest(); m["files"] = {}
            mf.write_text(json.dumps(m))
        def train(st):
            mf, m = self.manifest()
            m["train"] = "NBTevo_Y21432J"; m["format"] = 99
            mf.write_text(json.dumps(m))
        def size(st):
            mf, m = self.manifest()
            for v in m["files"].values():
                v["size"] = 999999
            mf.write_text(json.dumps(m))
        def apps_empty(st):
            mf, m = self.manifest(); m["apps"] = []
            mf.write_text(json.dumps(m))
        def desc_connector(st):
            p = st / "MDeckTools" / "MDeckTools.xml"
            t = p.read_text().replace("<connector>266</connector>",
                                      "<connector>247</connector>")
            p.write_text(t)  # attacker rehashes
            mf, m = self.manifest()
            m["files"]["MDeckTools/MDeckTools.xml"] = {
                "sha256": I._sha256(t.encode()), "size": len(t.encode())}
            mf.write_text(json.dumps(m))
        def bad_shape(st):
            (st / I.STAGING_MANIFEST).write_text(
                json.dumps({"files": [], "apps": []}))
        for fn in (prune, train, size, apps_empty, desc_connector,
                   bad_shape):
            shutil.rmtree(self.staging, ignore_errors=True)
            self.stage()
            fn(self.staging)
            self.assertTrue(I.verify_staging_tree(self.staging),
                            fn.__name__)

    def test_payload_cannot_overwrite_manifest_or_escape(self):  # REGRESSION
        for payloads in (
                {"MDeckTools": {"MDeckTools.manifest": b"evil"}},
                {"MDeckTools": {"./x.txt": b"x"}},
                {"MDeckTools": {"../x.txt": b"x"}},
                {"Nope": {"x.txt": b"x"}}):
            with self.assertRaises(I.Refusal, msg=str(payloads)):
                I.build_staging_tree(self.plan, self.staging,
                                     payloads=payloads)
            shutil.rmtree(self.staging, ignore_errors=True)

    def test_publish_crash_recover_foreign_intact(self):
        self.stage()
        with self.assertRaises(I.SimulatedCrash):
            I.publish_staging_local(self.plan, self.staging, self.plugins,
                                    self.backup, crash_after=1)
        self.assertEqual(I.recover_transaction(
            self.staging, self.plugins, self.backup), "recovered")
        self.assertTrue((self.plugins / "MTools").is_dir())
        self.assertFalse((self.plugins / "MDeckTools").exists())
        self.assertEqual(I.snapshot_tree(self.plugins, ["NBT-AAD"]),
                         self.foreign_before)
        self.assertEqual(I.verify_staging_tree(self.staging), [])

    def test_journal_traversal_and_shape_refused(self):  # REGRESSION
        outside = self.root / "outside"
        (outside / "NBT-AAD").mkdir(parents=True)
        (outside / "NBT-AAD" / "keep.txt").write_text("foreign")
        (self.backup / I.JOURNAL_NAME).write_text(json.dumps({
            "phase": "publishing", "backup_dir": "../outside",
            "retire": ["NBT-AAD"], "add": [],
            "retired_done": ["NBT-AAD"], "published_done": []}))
        with self.assertRaises(I.Refusal):
            I.recover_transaction(self.staging, self.plugins, self.backup)
        self.assertTrue((outside / "NBT-AAD").is_dir())  # never moved
        (self.backup / I.JOURNAL_NAME).write_text("[]")
        with self.assertRaises(I.Refusal):
            I.recover_transaction(self.staging, self.plugins, self.backup)

    def test_recover_blocked_never_false_success(self):  # REGRESSION
        (self.plugins / "MDeckTools").mkdir()
        (self.plugins / "MDeckTools" / "foreign.txt").write_text("x")
        self.staging.mkdir()
        (self.staging / "MDeckTools").mkdir()
        (self.backup / I.JOURNAL_NAME).write_text(json.dumps({
            "phase": "publishing", "backup_dir": "MDeck-Backup-T",
            "retire": [], "add": ["MDeckTools"], "retired_done": [],
            "published_done": ["MDeckTools"]}))
        with self.assertRaises(I.Refusal):
            I.recover_transaction(self.staging, self.plugins, self.backup)
        self.assertTrue((self.backup / I.JOURNAL_NAME).exists())  # kept
        self.assertTrue(
            (self.plugins / "MDeckTools" / "foreign.txt").exists())

    def test_rollback_local_never_deletes_foreign_manifest(self):  # REGRESSION
        d = self.plugins / "MDeckTools"
        d.mkdir()
        (d / "MDeckTools.manifest").write_text("pre-existing, not ours")
        I.rollback_local(self.plan, self.plugins, self.backup)
        self.assertTrue((d / "MDeckTools.manifest").exists())

    def test_malformed_manifest_is_refusal_not_traceback(self):  # REGRESSION
        d = self.root / "Broken"
        d.mkdir()
        (d / "Broken.manifest").write_text("<plugin><name>Broken")
        with self.assertRaises(I.Refusal):
            I.inventory_from_dir(self.root)
        with self.assertRaises(I.Refusal):  # unicode digit connector
            I.parse_manifest(
                "<plugin><name>X</name><pluginAppConnector>"
                "<id>\u00b2</id></pluginAppConnector></plugin>", "X")

    def test_manifest_symlink_not_followed(self):  # REGRESSION
        secret = self.root / "secret.manifest"
        secret.write_text("<plugin><name>MTools</name>"
                          "<pluginAppConnector><id>247</id>"
                          "</pluginAppConnector></plugin>")
        link = self.plugins / "MTools" / "MTools.manifest"
        link.unlink()
        link.symlink_to(secret)
        inv = I.inventory_from_dir(self.plugins)
        mtools = [p for p in inv if p.folder == "MTools"]
        self.assertTrue(mtools)
        self.assertTrue(all(p.kind == "foreign" for p in mtools))


class LeaseAndCollector(unittest.TestCase):
    def test_port_zero_is_not_a_mutex(self):  # REGRESSION
        with self.assertRaises(ValueError):
            L.GatewayLease(port=0).acquire()
        with self.assertRaises(ValueError):
            L.GatewayLease(port=70000).acquire()

    def test_fair_queue_none_never_granted(self):  # REGRESSION
        q = L.FairLeaseQueue(clock=lambda: 0)
        for bad in (None, "", 42):
            with self.assertRaises(ValueError):
                q.try_grant(bad)
            with self.assertRaises(ValueError):
                q.enqueue(bad)
        with self.assertRaises(ValueError):
            L.FairLeaseQueue(ticket_ttl_s=math.nan)
        q.enqueue("a"); q.enqueue("b")
        self.assertFalse(q.try_grant("b"))       # FIFO head only
        q.set_nbt_aad_active(True)
        self.assertFalse(q.try_grant("a"))       # NBT-AAD never fought
        q.set_nbt_aad_active(False)
        self.assertTrue(q.try_grant("a"))

    def test_nested_scan_refused_lease_kept(self):  # REGRESSION
        class FakeLease:
            def __init__(self):
                self.held = False
                self.releases = 0
            def acquire(self):
                self.held = True
                return True
            def heartbeat(self):
                return False
            def release(self):
                self.held = False
                self.releases += 1
        fl = FakeLease()
        c = SharedCollector(sim.SimTransport(), lease=fl)
        outer = c.transport

        class Nesting(sim.SimTransport):
            def exchange(self, ecu, uds, t):
                if ecu == 0x12 and uds == b"\x3e\x00" \
                        and not getattr(self, "done", False):
                    self.done = True
                    with self.assertRaises(DiagnosticsBusy):
                        c.full_scan()
                    self.held_during = fl.held
                return super().exchange(ecu, uds, t)
        # unittest assertRaises inside transport needs a TestCase ref
        Nesting.assertRaises = self.assertRaises
        c.transport = Nesting()
        rep = c.full_scan()
        self.assertEqual(len(rep.results), 36)
        self.assertTrue(c.transport.held_during)  # lease never dropped
        self.assertEqual(fl.releases, 1)          # released once, at end

    def test_nbt_aad_active_never_contends(self):
        port = free_port()
        c = SharedCollector(sim.SimTransport(),
                            lease=L.GatewayLease(port=port),
                            nbt_aad_present=True,
                            nbt_aad_active=lambda: True)
        with self.assertRaises(DiagnosticsBusy):
            c.full_scan()
        self.assertEqual(c.transport.log, [])     # nothing asked
        probe = L.GatewayLease(port=port)         # lease never taken
        self.assertTrue(probe.acquire())
        probe.release()


class HsfzFaults(unittest.TestCase):
    def test_duplicate_negative_reply_dropped(self):  # REGRESSION
        t = sim.FaultTransport(faults={
            (0x40, 0x19): [("stale", bytes([0x7F, 0x3E, 0x31]))]})
        r = S.ScanEngine(t).scan(mode="single", address=0x40).results[0]
        self.assertEqual(r.status, "faults")      # real reply reached
        self.assertEqual(r.dtcs, [("804415", 0x2F)])

    def test_duplicate_ident_did_dropped(self):  # REGRESSION
        t = sim.FaultTransport(faults={
            (0x12, 0x22): [("stale", b"\x62\xf1\x97STALE")]})
        r = S.ScanEngine(t, ident=True).scan(
            mode="single", address=0x12).results[0]
        self.assertEqual(r.ident.get("F187"),
                         b"SIMDME-R".hex())

    def test_corrupt_and_garbage_replies_refused(self):
        for raw in (b"", b"\x99\x99", b"\x59\x02", b"\x7f\x19",
                    b"\x59\x02\x0c\x01\x02"):
            t = sim.FaultTransport(faults={(0x40, 0x19): [("raw", raw)]})
            r = S.ScanEngine(t).scan(
                mode="single", address=0x40).results[0]
            self.assertEqual(r.status, "refused", raw.hex())

    def test_bad_engine_config_refused_before_send(self):  # REGRESSION
        for kw in ({"mask": 12.0}, {"mask": True},
                   {"timeout_s": math.nan}, {"timeout_s": -1},
                   {"retry_timeout_s": math.inf},
                   {"max_pending": -1}, {"max_pending": 1.5}):
            with self.assertRaises(ValueError, msg=str(kw)):
                S.ScanEngine(sim.SimTransport(), **kw)
        with self.assertRaises(ValueError):
            S.HsfzTransport("127.0.0.1", port=0)
        with self.assertRaises(ValueError):
            S.HsfzTransport(12345)

    def test_tcp_late_and_duplicate_frames_dropped(self):
        with sim.SimGatewayServer(inject_late=True,
                                  inject_duplicate=True) as srv:
            t = S.HsfzTransport("127.0.0.1", srv.port).connect()
            try:
                r = S.ScanEngine(t).scan(
                    mode="single", address=0x40).results[0]
            finally:
                t.close()
        self.assertEqual(r.dtcs, [("804415", 0x2F)])  # not DEADBEEF
        self.assertGreaterEqual(t.dropped_late, 1)

    def test_read_only_allowlist_exact(self):
        for bad in (b"\x14\xff\xff\xff", b"\x10\x03", b"\x27\x01",
                    b"\x2e\xd5\x42", b"\x31\x01\x30\x00",
                    b"\x22\xf1\x90", b"\x19\x02\x00", b"\x3e\x80"):
            with self.assertRaises(S.ReadOnlyViolation, msg=bad.hex()):
                S.check_read_only(bad)


class TouchDeadZones(unittest.TestCase):
    def row(self, n=5, slots=5):
        base = list(inp.action_block(264))
        return inp.KeyRow(slots, [inp.Key(f"K{i}", base[i])
                                  for i in range(n)])

    def test_dead_zones_never_activate(self):
        r = self.row()
        for x, y in ((100, 500), (179, 500), (315, 500), (1124, 500),
                     (1141, 500), (700, 493), (700, 530), (700, 100),
                     (math.nan, 500), (True, 500)):
            self.assertIsNone(r.tap(x, y), (x, y))
        self.assertEqual(r.focus, 0)              # focus unmoved

    def test_single_key_centred(self):  # REGRESSION (was 6px right)
        x, y, w, h = self.row(1, 1).slot_rect(0)
        self.assertEqual(x + w // 2, inp.PANEL_W // 2)

    def test_key_row_height_is_upstream_geometry_flagged(self):
        # 36px tall = OwlDrive drawn/invisible-button row, NOT the
        # >=76px design-mock rule. Pinned so the discrepancy stays
        # explicit (framework/QA-framework.md), never silently claimed.
        for slots in range(1, 6):
            self.assertEqual(self.row(slots, slots).slot_rect(0)[3], 36)


class AllocationLicenceCli(unittest.TestCase):
    def test_connector_allocation_exact(self):
        conns = [a.connector for a in I.APPS]
        self.assertEqual(conns, list(range(260, 274)))
        self.assertEqual(set(I.RESERVED_CONNECTORS), {274})
        self.assertFalse({230, 243, 244, 246, 247, 248} & set(conns))
        weights = [a.weight for a in I.APPS]
        self.assertEqual(weights, sorted(weights, reverse=True))
        blocks = [set(inp.action_block(c)) for c in range(260, 275)]
        for i, a in enumerate(blocks):
            for b in blocks[i + 1:]:
                self.assertFalse(a & b)

    def test_registry_36_kafas_twin_dme(self):
        addrs = [e.address for e in R.ECUS]
        self.assertEqual(len(addrs), 36)
        self.assertEqual(len(set(addrs)), 36)
        self.assertIn(0x5D, addrs)
        self.assertNotIn(0x50, addrs)
        self.assertEqual(R.BY_ADDR[0x12].sgdb, "DME8FF_R")
        self.assertEqual(R.BY_ADDR[0x13].sgdb, "DME8FF_L")
        with self.assertRaises(ValueError):  # REGRESSION float address
            R.select("single", address=93.0)

    def test_licences_as_claimed(self):
        def head(p):
            return (ROOT / p).read_text(errors="replace")[:200]
        self.assertIn("MIT License", head("repos/Custom-ID6-Apps/LICENSE"))
        self.assertIn("MIT License",
                      head("repos/dds-owldrive-mg1/LICENSE"))
        self.assertIn("MIT License",
                      head("repos/iDriveDeck/source/LICENSE"))
        self.assertFalse((ROOT / "repos/iDriveDeck/LICENSE").exists())
        self.assertTrue((ROOT / "repos/Custom-ID6-Apps/source/"
                         "third-party/AirPlay-receiver-UxPlay-GPL-3.0-"
                         "LICENSE").exists())
        self.assertTrue((ROOT / "repos/Custom-ID6-Apps/source/"
                         "third-party/NBT-AAD-PolyForm-Noncommercial-"
                         "1.0.0-LICENSE.md").exists())

    def test_apply_refused_everywhere(self):
        inv = str(ROOT / "framework/fixtures/clean-car.json")
        self.assertEqual(cli.main(
            ["plan", "--inventory", inv, "--apply"]), 2)
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(cli.main(
                ["stage", "--inventory", inv, "--staging",
                 str(Path(td) / "s"), "--apply"]), 2)
            self.assertFalse((Path(td) / "s").exists())  # nothing staged

    def test_empty_select_refused_not_default(self):  # REGRESSION
        inv = str(ROOT / "framework/fixtures/clean-car.json")
        self.assertEqual(cli.main(
            ["plan", "--inventory", inv, "--select", ""]), 1)
        self.assertEqual(cli.main(
            ["plan", "--inventory", inv, "--select",
             "MDeckGauges, MDeckCodes"]), 0)


if __name__ == "__main__":
    unittest.main()
