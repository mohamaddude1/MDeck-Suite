"""QA 3B adversarial tests: every test here failed (or exposed a wrong
claim) against the Team 3 code before the fix noted in QA-framework.md.
Independent eyes, failure injection, no car, no network beyond localhost.
"""
import json, socket, struct, subprocess, sys, tempfile, threading, time
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from mdeck import cli, installer, registry, scan, sim
from mdeck.input import KeyRow, Key, action_block
from mdeck.installer import Plugin, build_plan, Refusal
from mdeck.lease import GatewayLease, YIELD_MS
from mdeck.scan import ScanEngine, check_read_only, ReadOnlyViolation

TRAIN = "NBTevo_W20204I"

def free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

class AllocationReconciled(unittest.TestCase):
    def test_team1_allocation(self):
        by = installer.BY_NAME
        self.assertEqual(by["MDeckTune"].connector, 272)
        self.assertEqual(by["MDeckUpdates"].connector, 273)
        self.assertEqual(installer.RESERVED_CONNECTORS,
                         {274: "phase-2 single-launcher shell (MApps model)"})
        self.assertNotIn("MDeckUpdates", installer.DEFAULT_SELECTION)
        self.assertNotIn("MDeckTune", installer.DEFAULT_SELECTION)
        self.assertNotIn("MDeckAirplay", installer.DEFAULT_SELECTION)
    def test_weight_descending_higher_first(self):
        # iDrive lists higher applicationWeight first: Gauges top.
        ws = [a.weight for a in installer.APPS]
        self.assertEqual(ws, sorted(ws, reverse=True))
        self.assertEqual(installer.BY_NAME["MDeckGauges"].weight, 273)
        self.assertEqual(installer.BY_NAME["MDeckUpdates"].weight, 260)
        self.assertTrue(all(w > 252 for w in ws))
    def test_reserved_274_foreign_holder_warns_not_refuses(self):
        p = build_plan([Plugin("Future", "Future", 274, "foreign")],
                       TRAIN, ("MDeckGauges",))
        self.assertTrue(any("274" in w and "reserved" in w
                            for w in p.warnings))
    def test_weight_tie_warns(self):
        p = build_plan([Plugin("Foreign", "Foreign", 299, "foreign",
                               weight=273)], TRAIN, ("MDeckGauges",))
        self.assertTrue(any("applicationWeight 273 ties" in w
                            for w in p.warnings))

class InstallerAdversarial(unittest.TestCase):
    def test_duplicate_and_empty_selection_refused(self):
        with self.assertRaises(Refusal):
            build_plan([], TRAIN, ("MDeckGauges", "MDeckGauges"))
        with self.assertRaises(Refusal):
            build_plan([], TRAIN, ())
    def test_legacy_squatter_on_needed_connector_refused(self):
        # MTools at 260, only Gauges selected: MTools is not retired,
        # so adding Gauges at 260 would collide on the car.
        with self.assertRaises(Refusal) as cm:
            build_plan([Plugin("MTools", "MTools", 260, "legacy-calgondd")],
                       TRAIN, ("MDeckGauges",))
        self.assertIn("connector 260 is already used by MTools",
                      str(cm.exception))
    def test_legacy_holder_retired_by_selection_frees_connector(self):
        # Same holder, but Tools selected: MTools retires to backup
        # first (iDriveDeck "replaced" exemption), plan proceeds.
        p = build_plan([Plugin("MTools", "MTools", 266, "legacy-calgondd")],
                       TRAIN, ("MDeckTools",))
        self.assertEqual([x.folder for x in p.retire], ["MTools"])
        self.assertEqual(p.add, [("MDeckTools", 266)])
    def test_misplaced_mdeck_holder_refused(self):
        with self.assertRaises(Refusal):
            build_plan([Plugin("MDeckGauges", "MDeckGauges", 261, "mdeck")],
                       TRAIN, ("MDeckGauges", "MDeckShift"))
    def test_name_folder_mismatch_is_foreign_never_retired(self):
        p = build_plan([Plugin("Evil", "MTools", 247, "legacy-calgondd")],
                       TRAIN, ("MDeckTools",))
        self.assertEqual(p.retire, [])
        self.assertIn("Evil", [x.folder for x in p.not_touch])
        # Not trusted as installed Gauges: it is a foreign holder of
        # 260, so the plan refuses outright, named.
        with self.assertRaises(Refusal):
            build_plan([Plugin("Evil", "MDeckGauges", 260, "mdeck")],
                       TRAIN, ("MDeckGauges",))
    def test_spoofed_kind_recomputed(self):
        # Caller claims MTools is foreign; folder identity wins and it
        # retires. Caller claims Evil is legacy; it does not.
        p = build_plan([Plugin("MTools", "MTools", 247, "foreign")],
                       TRAIN, ("MDeckTools",))
        self.assertEqual([x.folder for x in p.retire], ["MTools"])
    def test_duplicate_foreign_folders_refused(self):
        with self.assertRaises(Refusal):
            build_plan([Plugin("X", "X", 299, "foreign"),
                        Plugin("X", "X", 298, "foreign")],
                       TRAIN, ("MDeckGauges",))
    def test_string_connector_cannot_bypass_squatter_refusal(self):
        with self.assertRaises(Refusal):
            build_plan([Plugin("X", "X", "260", "foreign")],
                       TRAIN, ("MDeckGauges",))
        with self.assertRaises(Refusal):
            build_plan([Plugin("X", "X", True, "foreign")],
                       TRAIN, ("MDeckGauges",))
    def test_corrupt_json_inventories_refuse(self):
        cases = ["{", "{}", '{"plugins":{}}',
                 '{"plugins":[{"folder":"X"}]}',
                 '{"plugins":[{"folder":"X","name":"X","connector":"260"}]}',
                 '{"plugins":[{"folder":"X","name":"X","connector":true}]}',
                 '{"plugins":[{"folder":"X","name":"X","connector":299},'
                 '{"folder":"X","name":"Y","connector":298}]}']
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "i.json"
            for content in cases:
                f.write_text(content)
                with self.assertRaises(Refusal, msg=content):
                    installer.inventory_from_json(f)
    def test_manifest_attacks_refuse(self):
        base = ("<plugin><name>X</name><config><dependencies>{}"
                "</dependencies></config></plugin>")
        conn = ("<pluginAppConnector><id>{}</id></pluginAppConnector>")
        for xml in (base.format(conn.format("abc")),
                    base.format(conn.format("+260")),
                    base.format(conn.format("299") + conn.format("260")),
                    "<?xml version='1.0'?><!DOCTYPE p "
                    "[<!ENTITY x 'MTools'>]><plugin><name>&x;</name>"
                    "</plugin>"):
            with self.assertRaises(Refusal, msg=xml):
                installer.parse_manifest(xml, "X")
    def test_bad_timestamp_refused(self):
        with self.assertRaises(Refusal):
            build_plan([], TRAIN, ("MDeckGauges",), timestamp="../evil")
    def test_apply_refuses_preexisting_destination_and_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            plugins = Path(tmp) / "Plugins"; plugins.mkdir()
            (plugins / "MDeckTools").mkdir()
            (plugins / "MDeckTools" / "precious.txt").write_text("keep")
            plan = build_plan([], TRAIN, ("MDeckTools",), timestamp="QA1")
            with self.assertRaises(Refusal):
                installer.apply_plan_local(plan, plugins, Path(tmp))
            # rollback must not delete foreign files in that folder
            installer.rollback_local(plan, plugins, Path(tmp))
            self.assertEqual(
                (plugins / "MDeckTools" / "precious.txt").read_text(),
                "keep")
            plan2 = build_plan(
                [Plugin("../evil", "../evil", 247, "foreign")],
                TRAIN, ("MDeckTools",), timestamp="QA2")
            plan2.retire = [Plugin("../evil", "../evil", 247, "legacy-x")]
            with self.assertRaises(Refusal):
                installer.apply_plan_local(plan2, plugins, Path(tmp))
    def test_apply_preflight_missing_retire_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            plugins = Path(tmp) / "Plugins"; plugins.mkdir()
            plan = build_plan(
                [Plugin("MTools", "MTools", 247, "legacy-calgondd")],
                TRAIN, ("MDeckTools",), timestamp="QA3")
            with self.assertRaises(Refusal):
                installer.apply_plan_local(plan, plugins, Path(tmp))
            self.assertEqual(list(plugins.iterdir()), [])  # untouched

class ReadOnlyAllowlist(unittest.TestCase):
    def test_exact_bytes_only(self):
        for ok in (b"\x3e\x00", b"\x19\x02\x0c", b"\x19\x02\xff",
                   b"\x19\x02\xaf", b"\x22\xf1\x87", b"\x22\xf1\x01"):
            check_read_only(ok)
        for bad in (b"\x3e\x80", b"\x19\x02\x42", b"\x22\xf1\x90",  # VIN
                    b"\x22\xf1\x50", b"\x22\x40\x00", b"\x14\xff\xff\xff",
                    "3e00", None, 123, b"", b"\x19\x02\x0c\x00"):
            with self.assertRaises(ReadOnlyViolation, msg=repr(bad)):
                check_read_only(bad)

class ScanReplyValidation(unittest.TestCase):
    class T:
        def __init__(self, replies): self.replies = list(replies)
        def exchange(self, ecu, uds, t): return self.replies.pop(0)
    def one(self, replies):
        return ScanEngine(self.T(replies)).scan(
            mode="single", address=0x12).results[0]
    def test_garbage_presence_reply_refused(self):
        r = self.one([b"\x99\x99"])
        self.assertEqual(r.status, "refused")
        self.assertIn("malformed 3E", r.detail)
        r = self.one([b""])
        self.assertEqual(r.status, "refused")
    def test_mask_echo_mismatch_refused(self):
        r = self.one([b"\x7e\x00", b"\x59\x02\xff"])
        self.assertEqual(r.status, "refused")
    def test_short_negative_reply_refused(self):
        r = self.one([b"\x7e\x00", b"\x7f"])
        self.assertEqual(r.status, "refused")
        self.assertIn("malformed 7F", r.detail)
    def test_pending_waits_never_resends(self):
        ecus = sim.f90_fixture(); ecus[0x5D].pending = 2
        t = sim.SimTransport(ecus)
        rep = ScanEngine(t).scan(mode="single", address=0x5D)
        self.assertEqual(rep.results[0].status, "ok")
        wire = [uds for ecu, uds in t.log if ecu == 0x5D]
        self.assertEqual(wire, [b"\x3e\x00", b"\x19\x02\x0c"])  # sent once
    def test_pending_then_silence_is_no_answer(self):
        class TP:
            def exchange(self, ecu, uds, t):
                return bytes([0x7F, uds[0], 0x78])
            def wait_reply(self, ecu, uds, t):
                raise scan.TransportTimeout("gone")
        rep = ScanEngine(TP()).scan(mode="single", address=0x12)
        self.assertEqual(rep.results[0].status, "no-answer")
    def test_faulty_rescan_dedupes_and_validates(self):
        full = ScanEngine(sim.SimTransport()).scan()
        dup = full.results + full.results[:3]
        ecus = registry.select("faulty", previous=dup)
        self.assertEqual(len(ecus), len({e.address for e in ecus}))
        class R: address, status = 0x50, "faults"
        with self.assertRaises(ValueError):
            registry.select("faulty", previous=[R()])

class HsfzWireAdversarial(unittest.TestCase):
    def serve_once(self, payloads, read_request=True):
        srv = socket.socket(); srv.bind(("127.0.0.1", 0)); srv.listen(1)
        port = srv.getsockname()[1]; got = []
        def run():
            conn, _ = srv.accept()
            if read_request:
                got.append(conn.recv(4096))
            for p in payloads:
                conn.sendall(p)
            time.sleep(1.2); conn.close(); srv.close()
        threading.Thread(target=run, daemon=True).start()
        return port, got
    def test_request_body_is_tester_then_ecu(self):
        # Upstream wire order [0xF4, ecu, UDS]; reply [ecu, 0xF4, UDS].
        reply = struct.pack(">IH", 4, 1) + bytes([0x12, 0xF4, 0x7E, 0x00])
        port, got = self.serve_once([reply])
        t = scan.HsfzTransport("127.0.0.1", port).connect()
        self.assertEqual(t.exchange(0x12, b"\x3e\x00", 1.0), b"\x7e\x00")
        t.close(); time.sleep(0.05)
        self.assertEqual(got[0][6:], bytes([0xF4, 0x12, 0x3E, 0x00]))
    def test_partial_and_oversize_frames_time_out_cleanly(self):
        for payload in (b"\x00\x00",  # partial header then stall
                        struct.pack(">IH", 0xFFFFFFFF, 1),  # huge length
                        struct.pack(">IH", 100, 1) + b"\x12\xf4"):  # stall
            port, _ = self.serve_once([payload])
            t = scan.HsfzTransport("127.0.0.1", port).connect()
            with self.assertRaises(scan.TransportTimeout):
                t.exchange(0x12, b"\x3e\x00", 0.3)
            t.close()
    def test_junk_stream_cannot_extend_deadline(self):
        junk = struct.pack(">IH", 2, 2) + b"\x00\xf4"  # echo frames
        port, _ = self.serve_once([junk] * 50)
        t = scan.HsfzTransport("127.0.0.1", port).connect()
        start = time.monotonic()
        with self.assertRaises(scan.TransportTimeout):
            t.exchange(0x12, b"\x3e\x00", 0.4)
        self.assertLess(time.monotonic() - start, 1.0)
        t.close()
    def test_tcp_pending_final_without_resend(self):
        with sim.SimGatewayServer() as srv:  # KAFAS pending=1 in fixture
            t = scan.HsfzTransport("127.0.0.1", srv.port).connect()
            rep = ScanEngine(t, timeout_s=1.0,
                             retry_timeout_s=1.0).scan(
                                 mode="single", address=0x5D)
            t.close()
        self.assertEqual(rep.results[0].status, "ok")

class LeaseAdversarial(unittest.TestCase):
    def test_double_acquire_idempotent_no_self_nudge(self):
        a = GatewayLease(port=free_port(), inbox=[])
        self.assertTrue(a.acquire())
        self.assertTrue(a.acquire())
        self.assertFalse(a.heartbeat())
        a.release(); a.release()  # idempotent
    def test_stale_waiter_not_carried_across_holds(self):
        port = free_port()
        a = GatewayLease(port=port, inbox=[1])
        self.assertTrue(a.acquire())
        a.heartbeat()  # consumes waiter inside minimum lease
        a.release()
        self.assertTrue(a.acquire())  # fresh hold, inbox empty
        time.sleep(0.42)
        self.assertFalse(a.heartbeat())  # renews, does not yield stale
        a.release()
    def test_yield_sets_retry_backoff(self):
        a = GatewayLease(port=free_port(), inbox=[1])
        self.assertTrue(a.acquire())
        a.heartbeat(); time.sleep(0.42)
        before = time.monotonic()
        self.assertTrue(a.heartbeat())
        self.assertGreaterEqual(a.retry_at, before + YIELD_MS / 1000 - 0.05)
        a.release()
    def test_holder_death_releases_lease(self):
        port = free_port()
        code = ("import socket,time,sys;"
                "s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);"
                f"s.bind(('127.0.0.1',{port}));print('held',flush=True);"
                "time.sleep(30)")
        proc = subprocess.Popen([sys.executable, "-c", code],
                                stdout=subprocess.PIPE, text=True)
        try:
            self.assertEqual(proc.stdout.readline().strip(), "held")
            self.assertFalse(GatewayLease(port=port).acquire())
        finally:
            proc.kill(); proc.wait()
        self.assertTrue(GatewayLease(port=port).acquire())

class InputAdversarial(unittest.TestCase):
    def test_empty_row_swipe_press_safe(self):
        r = KeyRow(3, [])
        r.swipe("right"); r.swipe("left")
        self.assertIsNone(r.press())
        self.assertEqual(r.focus, -1)
    def test_type_guards(self):
        r = KeyRow(2, [Key("A", 1), Key("B", 2)])
        with self.assertRaises(ValueError):
            r.rotate(0.5)
        self.assertEqual(r.focus, 0)
        self.assertIsNone(r.tap(float("nan"), 510))
        with self.assertRaises(ValueError):
            KeyRow(True, [Key("A", 1)])
        with self.assertRaises(ValueError):
            r.swipe("diagonal")
        with self.assertRaises(ValueError):
            action_block(275)
        self.assertEqual(list(action_block(274))[:1], [37400])

class CliAdversarial(unittest.TestCase):
    def test_clean_errors_no_traceback(self):
        self.assertEqual(cli.main(["plan", "--inventory",
                                   "/nonexistent/x.json"]), 2)
        self.assertEqual(cli.main(["scan-sim", "--mode", "group"]), 2)
        self.assertEqual(cli.main(["scan-sim", "--mode", "single"]), 2)
        self.assertEqual(cli.main(["scan-sim", "--mask", "0x42"]), 2)
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "bad.json"; f.write_text("{")
            self.assertEqual(cli.main(["plan", "--inventory", str(f)]), 1)

if __name__ == "__main__":
    unittest.main()
