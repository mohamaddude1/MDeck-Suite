"""Phase 14 Team 1 improvement regressions (PC only, no car).

Twin-bank bounds, DA2E unknown-selector calibration, fault-clear
abandon + session-restore-on-emit, FLM pacer bounds/saturation,
scan per-ECU isolation, runner flag strictness, DA2E/CBS capture
readiness (lowercase hex, twin refused/silent, evidence-gated
outputs).  Canonical changes are parity-vectored in
native/tests/vectors_workers.txt (1313 total / 996 unique).
"""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mdeck import capture, scan, workers as w, writeops  # noqa: E402
from mdeck.f90logic import ClearFlow as AdapterClear  # noqa: E402
from mdeck.f90logic import StrobeGate, VehicleGate  # noqa: E402

GATE = VehicleGate(t=100.0, park=True, speed_kmh=0,
                   ignition_on=True, engine_on=False)


def start_clear(ecu=0x12):
    cf = w.ClearFlow()
    st, _s, acts, _d = cf.start(
        ecu, 1, 1, 0, 0, 1, snapshot_count=1,
        confirm_named_count=1, ignition_on=1, engine_on=0)
    assert st == w.OK and acts[0].data == b"\x14\xff\xff\xff"
    return cf


class TestTwinBounds(unittest.TestCase):
    def test_boundaries_ok(self):
        self.assertEqual(w.twin_boost(-100000, 450000, 0, 0),
                         (0, -100000, 550000, 0x12, 0))

    def test_implausible_bank_is_named_silent(self):
        # Corrupt right bank: fault naming 0x12, no headline/delta.
        self.assertEqual(w.twin_boost(-100001, 100000, 0, 0),
                         (1, w.UNKNOWN, w.UNKNOWN, 0x12, 0))
        self.assertEqual(w.twin_boost(100000, 450001, 0, 0, 1, 5000),
                         (1, w.UNKNOWN, w.UNKNOWN, 0x13, 0))
        self.assertEqual(w.twin_boost(10 ** 18, 0, 0, 0, 1, 1)[0], 1)

    def test_both_implausible_and_stale_bound(self):
        self.assertEqual(w.twin_boost(-500000, -600000, 0, 0)[0], 2)
        self.assertEqual(
            w.twin_boost(100000, 100000, 0, 0, stale_ms=60000)[0], 0)
        self.assertEqual(
            w.twin_boost(100000, 100000, 0, 0, stale_ms=60001)[0], 2)


class TestDa2eUnknownSelector(unittest.TestCase):
    def test_distinct_bytes_calibrate_without_selector(self):
        samples = {"P": (0, 6, -1), "R": (1, 1, -1),
                   "N": (2, 2, -1), "D": (3, 3, -1)}
        self.assertEqual(w.da2e_calibration(samples), (1, 0, 6, 0))

    def test_colliding_unknown_selector_refuses(self):
        # R is 00 00 with selector unknown: it could be 0x04, so
        # the witness route must not calibrate on a fabricated 0.
        samples = {"P": (0, 0, 4), "R": (0, 0, -1),
                   "N": (2, 2, 1), "D": (3, 3, 5)}
        self.assertIsNone(w.da2e_calibration(samples))
        samples["R"] = (0, 0, 2)   # known non-Park selector
        self.assertEqual(w.da2e_calibration(samples), (1, 0, 0, 1))

    def test_capture_missing_selector_not_fabricated(self):
        doc = capture.synthetic_da2e_capture("calgon")
        # N collides with P bytes and its selector is missing.
        for state in ("running", "off"):
            doc["cells"][f"{state}:N"]["da2e_reply"] = "62DA2E0006"
            doc["cells"][f"{state}:N"]["selector_0x12"] = None
        v = capture.validate_da2e_capture(doc)
        self.assertEqual(v["calibrations"],
                         {"running": None, "off": None})
        self.assertEqual(v["evidence_calibrations"],
                         {"running": None, "off": None})


class TestClearAbandon(unittest.TestCase):
    def test_abandon_idle_and_terminal_invalid(self):
        cf = w.ClearFlow()
        self.assertEqual(cf.abandon(), (w.INVALID, 0, [], 0))
        cf = start_clear()
        st, state, acts, _d = cf.abandon()
        self.assertEqual((st, state, acts), (w.UNRESOLVED, 9, []))
        self.assertEqual(cf.abandon()[0], w.INVALID)
        # Restartable on the other bank after abandon.
        st, _s, _a, _d = cf.start(
            0x13, 1, 1, 0, 0, 1, snapshot_count=1,
            confirm_named_count=1, ignition_on=1, engine_on=0)
        self.assertEqual(st, w.OK)

    def test_abandon_after_session_emitted_restores(self):
        cf = start_clear()
        cf.reply(2)                    # 10 03 emitted, state 3
        st, state, acts, _d = cf.abandon()
        self.assertEqual((st, state), (w.UNRESOLVED, 9))
        self.assertEqual([(a.ecu, a.data, a.handback) for a in acts],
                         [(0x12, b"\x10\x01", True)])

    def test_session_no_answer_still_restores_at_finish(self):
        cf = start_clear()
        cf.reply(2)                    # session requested
        cf.reply(4)                    # no-answer: may be extended
        st, state, acts, _d = cf.reply(0)   # zero-DTC re-read
        self.assertEqual((st, state), (w.UNRESOLVED, 9))
        self.assertEqual([(a.data, a.handback) for a in acts],
                         [(b"\x10\x01", True)])

    def test_abandon_unresolved_reread_unwedges(self):
        cf = start_clear()
        cf.reply(0)
        cf.reply(0)                    # re-read state
        for _ in range(5):
            cf.reply(4)
        self.assertEqual(cf.state, 8)
        st, state, acts, _d = cf.abandon()
        self.assertEqual((st, state, acts), (w.UNRESOLVED, 9, []))
        self.assertEqual(cf.retry_reread()[0], w.INVALID)

    def test_adapter_abandon_supersedes_pending(self):
        cf = AdapterClear()
        cf.record_snapshot_reply(
            0x12, bytes.fromhex("59020c1381042f"), 100.0)
        self.assertTrue(cf.request_clear(0x12, GATE, 100.0)[0])
        ok, _act = cf.confirm(0x12, ["138104"], GATE, 100.0)
        self.assertTrue(ok)
        # Erase refused session-class: 10 03 pending.
        self.assertTrue(
            cf.clear_reply(0x12, bytes.fromhex("7f1422"), 100.0)[0])
        self.assertEqual([a.payload for a in cf.pending_actions],
                         [b"\x10\x03"])
        ok, why = cf.abandon(100.0)
        self.assertTrue(ok, why)
        self.assertEqual(cf.state, "not-verified")
        # Pending actuation superseded by restore hand-back only.
        self.assertEqual(
            [(a.payload, a.handback) for a in cf.pending_actions],
            [(b"\x10\x01", True)])
        self.assertIn(0x12, cf._clear_unresolved)
        # Resolve later by fresh reply-parsed read; never resend.
        ok, _why = cf.resolve_unresolved_reply(
            0x12, bytes.fromhex("59020c"), 101.0)
        self.assertTrue(ok)
        self.assertNotIn(0x12, cf._clear_unresolved)

    def test_adapter_abandon_nothing_outstanding(self):
        self.assertFalse(AdapterClear().abandon(0.0)[0])


class TestFlmPacerBounds(unittest.TestCase):
    def test_config_bounds(self):
        for bad in ((60001, 1000), (250, 60001), (-1, 1000),
                    (250, True), (1.5, 1000)):
            with self.assertRaises(ValueError, msg=str(bad)):
                w.FlmPacer(*bad)
        w.FlmPacer(0, 0)
        w.FlmPacer(60000, 60000)

    def test_timeout_counter_saturates(self):
        p = w.FlmPacer()
        for i in range(1005):
            p.timeout(0x43, i * 10000)
        self.assertEqual(p.timeouts(0x43), w.FLM_TIMEOUT_COUNT_MAX)
        p.success(0x43)
        self.assertEqual(p.timeouts(0x43), 0)

    def test_adapter_identical_frame_coalesce_and_renew(self):
        g = StrobeGate()
        self.assertTrue(g.start(GATE, 100.0,
                                confirm="strobe:start")[0])
        self.assertTrue(g.open_session(0x43, GATE, 100.0)[0])
        ok, _w, acts = g.flm_whole_side("left", 100, GATE, 100.0)
        self.assertTrue(ok and len(acts) == 1)
        # Inside 250 ms: identical frame coalesces, nothing sent.
        ok, why, acts = g.flm_whole_side("left", 100, GATE, 100.1)
        self.assertTrue(ok and acts == [] and "coalesced" in why)
        # After the interval an identical frame re-sends (renew);
        # a different frame inside the interval is refused paced.
        gate101 = VehicleGate(t=101.0, park=True, speed_kmh=0,
                              ignition_on=True, engine_on=False)
        ok, _w, acts = g.flm_whole_side("left", 100, gate101, 101.0)
        self.assertTrue(ok and len(acts) == 1)
        ok, why, acts = g.flm_whole_side("left", 50, gate101, 101.1)
        self.assertFalse(ok)
        self.assertIn("pacing", why)
        self.assertEqual(acts, [])


class _Boom:
    def __init__(self, boom_ecu=None):
        self.boom_ecu = boom_ecu

    def exchange(self, ecu, uds, timeout_s):
        if ecu == self.boom_ecu:
            raise ValueError("gateway exploded")
        raise scan.TransportTimeout()


class TestScanIsolation(unittest.TestCase):
    def test_one_ecu_error_keeps_other_35(self):
        report = scan.ScanEngine(_Boom(0x12)).scan(mode="full")
        self.assertEqual(len(report.results), 36)
        self.assertFalse(report.partial)
        boom = [r for r in report.results if r.address == 0x12][0]
        self.assertEqual(boom.status, "unresolved")
        self.assertIn("ValueError", boom.detail)
        self.assertEqual(
            len([r for r in report.results
                 if r.status == "no-answer"]), 35)

    def test_broken_cancel_fails_closed_partial(self):
        def cancel():
            raise RuntimeError("ui died")
        report = scan.ScanEngine(_Boom()).scan(
            mode="full", cancel=cancel)
        self.assertTrue(report.partial)
        self.assertEqual(report.results, [])

    def test_broken_progress_keeps_evidence(self):
        def progress(_i, _n):
            raise RuntimeError("ui died")
        report = scan.ScanEngine(_Boom()).scan(
            mode="single", address=0x12, progress=progress)
        self.assertEqual(len(report.results), 1)

    def test_ident_error_keeps_fault_result(self):
        class IdentBoom:
            def exchange(self, ecu, uds, timeout_s):
                if uds == b"\x3e\x00":
                    return b"\x7e\x00"
                if uds[:2] == b"\x19\x02":
                    return bytes.fromhex("59020c1381042f")
                raise ValueError("ident exploded")
        report = scan.ScanEngine(IdentBoom(), ident=True).scan(
            mode="single", address=0x12)
        r = report.results[0]
        self.assertEqual(r.status, "faults")
        self.assertEqual(r.dtcs, [("138104", 0x2F)])
        self.assertEqual(r.ident, {})


class TestRunnerFlagStrictness(unittest.TestCase):
    class _T:
        def __init__(self):
            self.sent = []

        def exchange(self, ecu, payload):
            self.sent.append((ecu, payload))
            return b"ok"

    def _forged(self, handback, sendable):
        class A:
            kind = "forged"
            ecu = 0x40
            payload = b"\x14\xff\xff\xff"
        a = A()
        a.handback, a.sendable = handback, sendable
        return a

    def test_truthy_handback_does_not_bypass_gate(self):
        t = self._T()
        _r, _h, err = writeops.run_sequence(
            t, [self._forged(1, True)])
        self.assertEqual(t.sent, [])
        self.assertIn("binding missing", err)

    def test_truthy_sendable_refused_even_bound(self):
        t = self._T()
        _r, _h, err = writeops.run_sequence(
            t, [self._forged(False, "yes")], lease_held=True,
            foreground=True, gate_ok=True)
        self.assertEqual(t.sent, [])
        self.assertIn("unsendable", err)

    def test_real_handback_still_ungated(self):
        t = self._T()
        replies, _h, err = writeops.run_sequence(
            t, [self._forged(True, True)])
        self.assertIsNone(err)
        self.assertEqual(replies, [b"ok"])


class TestCaptureReadiness(unittest.TestCase):
    def test_lowercase_hex_accepted(self):
        doc = capture.synthetic_da2e_capture("calgon")
        for cell in doc["cells"].values():
            for k, v in cell.items():
                if v:
                    cell[k] = v.lower()
        v = capture.validate_da2e_capture(doc)
        self.assertEqual(v["label"], "COMPLETE-SYNTHETIC")
        doc = capture.synthetic_cbs_capture("mirrored")
        for mod in doc["modules"].values():
            for k, val in mod.items():
                mod[k] = val.lower()
        self.assertEqual(capture.validate_cbs_capture(doc)["label"],
                         "COMPLETE-SYNTHETIC")

    def test_twin_refused_and_silent_complete_capture(self):
        for twin in ("refused", "silent"):
            v = capture.validate_cbs_capture(
                capture.synthetic_cbs_capture(twin))
            self.assertEqual(v["label"], "COMPLETE-SYNTHETIC", twin)
            self.assertEqual(
                v["twin_verdict"],
                "refused-or-silent-on-0x13-in-this-capture")
            self.assertEqual(v["evidence_offerable_items"], [])
        # NRC replies alone (no attempted flag) also prove probe.
        doc = capture.synthetic_cbs_capture("absent")
        doc["modules"]["0x13"] = {"f150_reply": "7F2231",
                                  "list_reply": "7f2231"}
        self.assertEqual(capture.validate_cbs_capture(doc)["label"],
                         "COMPLETE-SYNTHETIC")
        # Pending NRC is not a settled outcome.
        doc["modules"]["0x13"] = {"attempted": True,
                                  "f150_reply": "7F2278",
                                  "list_reply": None}
        self.assertEqual(capture.validate_cbs_capture(doc)["label"],
                         "PARTIAL-SYNTHETIC")

    def test_attempted_excuses_nothing_else(self):
        # Garbage transcription stays damage even if attempted.
        doc = capture.synthetic_cbs_capture("silent")
        doc["modules"]["0x13"]["list_reply"] = "ZZZZ"
        self.assertNotEqual(
            capture.validate_cbs_capture(doc)["label"],
            "COMPLETE-SYNTHETIC")
        # Required module gets no attempted excuse.
        doc = capture.synthetic_cbs_capture("refused")
        doc["modules"]["0x29"] = {"attempted": True,
                                  "f150_reply": None,
                                  "list_reply": None}
        # No excuse: missing required list stays an error.
        self.assertEqual(capture.validate_cbs_capture(doc)["label"],
                         "INVALID-SYNTHETIC")
        # Non-bool attempted is malformed.
        doc = capture.synthetic_cbs_capture("silent")
        doc["modules"]["0x13"]["attempted"] = "yes"
        self.assertEqual(capture.validate_cbs_capture(doc)["label"],
                         "INVALID-SYNTHETIC")

    def test_evidence_outputs_gated(self):
        # Synthetic complete: dry-run only, evidence empty.
        v = capture.validate_cbs_capture(
            capture.synthetic_cbs_capture("refused"))
        self.assertEqual(v["offerable_items"], [1, 2, 3, 0x11])
        self.assertEqual(v["evidence_offerable_items"], [])
        # Non-synthetic complete: evidence populated.
        doc = capture.synthetic_cbs_capture("refused")
        doc["synthetic"] = False
        v = capture.validate_cbs_capture(doc)
        self.assertTrue(v["evidence"])
        self.assertEqual(v["evidence_offerable_items"],
                         [1, 2, 3, 0x11])
        # Invalid sheet: offerable derivation shown, evidence empty.
        doc = copy.deepcopy(doc)
        doc["modules"]["0x60"]["claimed_version"] = 5
        v = capture.validate_cbs_capture(doc)
        self.assertEqual(v["label"], "INVALID")
        self.assertEqual(v["evidence_offerable_items"], [])
        # DA2E partial: running calibrates dry-run, evidence empty.
        doc = capture.synthetic_da2e_capture("calgon")
        doc["synthetic"] = False
        for pos in "PRND":
            del doc["cells"][f"off:{pos}"]
        v = capture.validate_da2e_capture(doc)
        self.assertEqual(v["label"], "PARTIAL")
        self.assertIsNotNone(v["calibrations"]["running"])
        self.assertEqual(v["evidence_calibrations"],
                         {"running": None, "off": None})


if __name__ == "__main__":
    unittest.main()
