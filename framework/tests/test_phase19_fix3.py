"""Phase 19 Fix3 regressions: audit-D D19-01..D19-09 + D19-11.

PC only. Canonical was 9.3.16-rc1 then, rebuilt as
9.3.17-rc1 at Phase 19 FINAL integration; exe untouched,
no real signing key (throwaway shapes only), car-proven 0/11,
MDeck-native QNX 0/15.  Strobe step caps/backwards clock,
signing frozenset shadowing + write race, BaseException
hand-back, FLM unhashable element, twin debounce replay,
C balance config/overflow, grouped helper crashes and
release_condition binding, textual-audit #if 0, STOP
session-default tracking.
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]
                       / "signing"))

from mdeck import f90logic as F, native_readiness, workers as W
from mdeck import writeops
from mdeck.collector import SharedCollector
from mdeck.f90logic import (Action, BankBalanceMonitor,
                            BalanceConfig, BankSample, StrobeGate,
                            VehicleGate)
import mdeck_sign as sign  # noqa: E402


def gate(t):
    return VehicleGate(t=t, park=True, speed_kmh=0,
                       ignition_on=True, engine_on=False)


def running_strobe(t=1000.0):
    s = StrobeGate()
    ok, _ = s.start(gate(t), t, confirm="strobe:start")
    assert ok
    ok, _, _ = s.open_session(F.BDC, gate(t), t)
    assert ok
    return s


class StrobeStepCaps(unittest.TestCase):
    """D19-01: caps/monotonicity in _step_gate, not only tick."""

    def test_step_beyond_max_run_hands_back_without_tick(self):
        s = running_strobe()
        # Step in small increments past max_run (120 s): the
        # step that crosses it hands back instead of holding.
        t = 1000.0
        while t < 1120.0:
            t += 4.0
            ok, _, _ = s.hold_output(0x10, 100, gate(t), t)
            self.assertTrue(ok, t)
        ok, why, actions = s.hold_output(0x10, 100,
                                         gate(1124.0), 1124.0)
        self.assertFalse(ok)
        self.assertIn("max run", why)
        self.assertTrue(any(a.kind == "bdc-handback"
                            for a in actions))
        self.assertEqual(s.state, "handing-back")
        self.assertEqual(s.held, [])

    def test_single_step_after_long_gap_hands_back(self):
        s = running_strobe()
        ok, why, actions = s.hold_output(0x10, 100,
                                         gate(2000.0), 2000.0)
        self.assertFalse(ok)
        self.assertIn("timeout", why)   # step age hits first
        self.assertTrue(actions)
        self.assertEqual(s.held, [])

    def test_backwards_clock_step_hands_back(self):
        s = running_strobe()
        ok, why, actions = s.hold_output(0x10, 100, gate(10.0),
                                         10.0)
        self.assertFalse(ok)
        self.assertIn("backwards", why)
        self.assertTrue(any(a.kind == "bdc-handback"
                            for a in actions))
        self.assertNotEqual(s.state, "running")

    def test_nonfinite_clock_step_hands_back(self):
        for bad in (float("nan"), float("inf"), "now", None):
            s = running_strobe()
            ok, why, actions = s.hold_output(0x10, 100, gate(0),
                                             bad)
            self.assertFalse(ok, bad)
            self.assertTrue(actions, bad)

    def test_start_nonfinite_clock_refused(self):
        s = StrobeGate()
        ok, _ = s.start(gate(0), float("nan"),
                        confirm="strobe:start")
        self.assertFalse(ok)
        self.assertEqual(s.state, "idle")

    def test_steps_within_caps_still_work(self):
        s = running_strobe()
        for t in (1000.0, 1004.0, 1008.0):
            ok, _, _ = s.hold_output(0x10, 100, gate(t), t)
            self.assertTrue(ok, t)
        self.assertEqual(s.tick(1009.0), [])


class StopSessionTracking(unittest.TestCase):
    """D19-11: session defaults tracked like other STOP sets."""

    def test_stopped_only_after_session_defaults_confirmed(self):
        s = running_strobe(0.0)
        s.hold_output(0x10, 100, gate(0), 0)
        actions = s.stop(1)
        self.assertEqual(len(actions), 23)
        self.assertEqual(sorted(s.awaiting_session),
                         [F.BDC, F.FLM_LEFT, F.FLM_RIGHT])
        for out in list(s.awaiting_handback):
            s.handback_result(out, True, 2)
        for fn in list(s.awaiting_timed):
            s.timed_end_result(fn, True, 2)
        for ecu in list(s.awaiting_flm):
            s.flm_stop_result(ecu, True, 2)
        self.assertEqual(s.state, "handing-back")
        self.assertFalse(s.zero_held)
        ok, _ = s.start(gate(3), 3, confirm="strobe:start")
        self.assertFalse(ok)      # session restore unconfirmed
        s.session_default_result(F.BDC, False, 3)
        self.assertIn(F.BDC, s.awaiting_session)
        for ecu in (F.BDC, F.FLM_LEFT, F.FLM_RIGHT):
            s.session_default_result(ecu, True, 4)
        self.assertEqual(s.state, "stopped")
        self.assertTrue(s.zero_held)
        ok, _ = s.start(gate(5), 5, confirm="strobe:start")
        self.assertTrue(ok)


class FlmUnhashable(unittest.TestCase):
    """D19-04."""

    def test_element_off_unhashable_refuses_structured(self):
        for bad in (["drl"], {"drl": 1}, None, 3):
            ok, why, actions = StrobeGate().flm_element(
                "left", bad, 0, gate(0), 0)
            self.assertFalse(ok, bad)
            self.assertEqual(actions, [], bad)


class TwinDebounceReplay(unittest.TestCase):
    """D19-05."""

    def feed(self, mon, t, now=None):
        r = BankSample(0x12, t, boost_abs_kpa=300,
                       ambient_kpa=100, coolant_c=90)
        l = BankSample(0x13, t, boost_abs_kpa=200,
                       ambient_kpa=100, coolant_c=90)
        return mon.evaluate(r, l, t if now is None else now)

    def test_alternating_replay_never_warns(self):
        mon = BankBalanceMonitor(
            BalanceConfig(alert_enabled=True, debounce_on=3))
        for t in (100, 101, 100, 101, 100, 101):
            reading = self.feed(mon, t)
            self.assertFalse(mon.warning, t)
            self.assertEqual(reading.status, "ok", t)

    def test_three_distinct_pairs_still_warn(self):
        mon = BankBalanceMonitor(
            BalanceConfig(alert_enabled=True, debounce_on=3))
        for t in (100, 101, 102):
            self.feed(mon, t)
        self.assertTrue(mon.warning)

    def test_backwards_now_restarts_count(self):
        mon = BankBalanceMonitor(
            BalanceConfig(alert_enabled=True, debounce_on=3,
                          stale_s=1000))
        self.feed(mon, 100, now=500)
        self.feed(mon, 101, now=501)
        self.feed(mon, 102, now=400)   # clock backwards
        self.assertFalse(mon.warning)


class GroupedHelpers(unittest.TestCase):
    """D19-08."""

    def test_flap_reply_class_malformed_identifier(self):
        for ident in (None, (300, 0), (0x60,), "ab", (True, 0),
                      [0x60, 0xFD]):
            cls = W.flap_reply_class(b"\x6f\x60\xfd", ident)
            self.assertEqual(cls, 4 if ident != [0x60, 0xFD]
                             else 0, ident)
        self.assertIsNone(W.flap_reply_nrc(b"\x7f\x2f\x13",
                                           None))
        self.assertEqual(W.flap_reply_nrc(b"\x7f\x2f\x13",
                                          (0x60, 0xFD)), 0x13)

    def test_history_and_fnv_malformed(self):
        self.assertIsNone(W.history_mine_flags(None, []))
        self.assertIsNone(W.history_mine_flags([], "x"))
        self.assertEqual(W.history_mine_flags([b"a"], [b"a"]),
                         [True])
        self.assertIsNone(W.fnv1a("abc"))
        self.assertIsNone(W.fnv1a(None))
        self.assertEqual(W.fnv1a(b""), 2166136261)

    def test_bool_aliases(self):
        self.assertEqual(W.cbs_owner(True), W.ECU_KOMBI)
        self.assertEqual(W.cbs_owner(0x01), W.ECU_DME_R)
        unknown = [(0x60, 0xFD), (0x61, 0x1E), (0x60, 0xC1)]
        self.assertEqual(W.flap_handback_sequence(True), unknown)
        self.assertEqual(W.flap_handback_sequence(3.0), unknown)
        self.assertEqual(W.flap_handback_sequence(3)[0],
                         (0x61, 0x1E))

    def test_release_condition_source_bound(self):
        act = W.Action(0x13, b"\x2f\x60\xfd\x00",
                       condition="flap-primary-answered")
        for evidence in (
                {"condition": "flap-primary-answered",
                 "source": 999, "proof": b"x"},
                {"condition": "flap-primary-answered",
                 "source": 0x12, "proof": b"x"},
                {"condition": "flap-primary-answered",
                 "source": 0x13, "proof": b"\x6f\x60\xfd"},
                {"condition": "flap-primary-answered",
                 "source": 0x12, "proof": b"\x6f\x61\x1e"},
                {"condition": "flap-primary-answered",
                 "source": 0x12, "proof": b"\x7f\x2f\x78"}):
            self.assertIsNone(W.release_condition(act, evidence),
                              evidence)
        released = W.release_condition(act, {
            "condition": "flap-primary-answered",
            "source": 0x12, "proof": b"\x6f\x60\xfd"})
        self.assertIsNotNone(released)
        self.assertTrue(released.sendable)
        # Unknown condition: no expected source, never releases.
        other = W.Action(0x13, b"\x2f\x60\xfd\x00",
                         condition="made-up")
        self.assertIsNone(W.release_condition(other, {
            "condition": "made-up", "source": 0x12,
            "proof": b"\x6f\x60\xfd"}))

    def test_ack_and_tune_write_reply_malformed_ecu(self):
        self.assertFalse(writeops.ExhaustFlap().ack("x"))
        self.assertFalse(writeops.ExhaustFlap().ack([0x12]))
        ts = writeops.TuneSlot()
        ts._pending = (1, 0, False)
        ts.profile = {1: {0x12: b"\x2e\x01", 0x13: b"\x2e\x01"}}
        ok, _why, actions = ts.write_reply([0x12], b"\x6e")
        self.assertFalse(ok)
        self.assertEqual(actions, [])


class BaseExceptionHandback(unittest.TestCase):
    """D19-03."""

    def hb(self, ecu=0x40):
        return Action("hb", ecu, b"\x10\x01", handback=True)

    def test_transport_interrupt_runs_all_handbacks(self):
        sent = []

        class T:
            def exchange(self, ecu, payload):
                sent.append((ecu, payload))
                if len(sent) == 1:
                    raise KeyboardInterrupt
                return b"\x6f"

        act = Action("go", 0x40, b"\x10\x03")
        with self.assertRaises(KeyboardInterrupt):
            writeops.run_sequence(
                T(), [act, self.hb(0x43)], [self.hb(0x44)],
                lease_held=True, foreground=True, gate_ok=True)
        self.assertEqual([ecu for ecu, _ in sent],
                         [0x40, 0x43, 0x44])

    def test_separate_handback_interrupt_strands_nothing(self):
        sent = []

        class T:
            def exchange(self, ecu, payload):
                sent.append(ecu)
                if ecu == 0x43:
                    raise KeyboardInterrupt
                return b"\x6f"

        with self.assertRaises(KeyboardInterrupt):
            writeops.run_sequence(
                T(), [], [self.hb(0x43), self.hb(0x44),
                          self.hb(0x40)])
        self.assertEqual(sent, [0x43, 0x44, 0x40])

    def test_gate_check_interrupt_runs_handbacks(self):
        sent = []

        class T:
            def exchange(self, ecu, payload):
                sent.append(ecu)
                return b"\x6f"

        def bad_gate():
            raise KeyboardInterrupt

        act = Action("go", 0x40, b"\x10\x03")
        with self.assertRaises(KeyboardInterrupt):
            writeops.run_sequence(
                T(), [act, self.hb(0x43)], [self.hb(0x44)],
                lease_held=True, foreground=True,
                gate_check=bad_gate)
        self.assertEqual(sent, [0x43, 0x44])

    def test_container_interrupt_runs_materialised_handbacks(self):
        sent = []

        class T:
            def exchange(self, ecu, payload):
                sent.append(ecu)
                return b"\x6f"

        def gen():
            yield self.hb(0x43)
            raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            writeops.run_sequence(T(), gen(), [self.hb(0x44)],
                                  lease_held=True,
                                  foreground=True, gate_ok=True)
        self.assertEqual(sent, [0x43, 0x44])

    def test_strobe_gate_witness_interrupt_hands_back(self):
        s = running_strobe(0.0)
        s.hold_output(0x10, 100, gate(0), 0)

        class BadGate:
            def parked_speed0(self, now, max_age):
                raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            s.hold_output(0x11, 100, BadGate(), 1)
        self.assertEqual(s.state, "handing-back")
        self.assertEqual(s.held, [])
        self.assertEqual(len(s.last_stop_actions), 23)

    def test_collector_interrupt_runs_handbacks(self):
        sent = []

        class T:
            def exchange(self, ecu, payload):
                sent.append(ecu)
                if ecu == 0x40:
                    raise KeyboardInterrupt
                return b"\x6f"

        class Lease:
            held = False

            def acquire(self):
                return True

            def heartbeat(self):
                return False

            def release(self):
                pass

        collector = SharedCollector(T(), lease=Lease())
        act = Action("go", 0x40, b"\x10\x03")
        with self.assertRaises(KeyboardInterrupt):
            collector.run_write(
                [act, self.hb(0x43)], [self.hb(0x44)],
                gate_check=lambda: True)
        self.assertEqual(sent, [0x40, 0x43, 0x44])


class SigningPinAndWrite(unittest.TestCase):
    """D19-02 + D19-11 signing half."""

    def pin_slots(self, source):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "installer.py"
            p.write_text(source)
            return sign._installer_pin_slots(p)

    def test_frozenset_shadowing_refused(self):
        slots = ("PINNED_PUBKEYS_HEX = ()\n"
                 "REVOKED_KEY_IDS = "
                 "frozenset((\"0123456789abcdef\",))\n")
        for shadow in (
                "def frozenset(x=()):\n    return set()\n",
                "class frozenset:\n    pass\n",
                "frozenset = set\n",
                "from builtins import frozenset\n",
                "import os as frozenset\n",
                "for frozenset in [set]:\n    pass\n",
                "(frozenset := set)\n",
                "def _f():\n    global frozenset\n"
                "    frozenset = set\n"):
            with self.assertRaises(ValueError, msg=shadow):
                self.pin_slots(shadow + slots)

    def test_unshadowed_slots_still_parse(self):
        pinned, revoked = self.pin_slots(
            "PINNED_PUBKEYS_HEX = ()\n"
            "REVOKED_KEY_IDS = "
            "frozenset((\"0123456789abcdef\",))\n")
        self.assertEqual(pinned, ())
        self.assertEqual(revoked,
                         frozenset({"0123456789abcdef"}))
        # Real installer beside the tool still parses.
        self.assertIsNotNone(sign._installer_pin_slots())

    def test_write_new_json_never_replaces_racing_destination(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / "pin.json"
            real_link = os.link

            def racing_link(src, dst):
                Path(dst).write_text("racer\n")
                return real_link(src, dst)

            with mock.patch.object(sign.os, "link",
                                   racing_link):
                with self.assertRaises(ValueError):
                    sign._write_new_json(dest, {"a": 1},
                                         "pin file")
            self.assertEqual(dest.read_text(), "racer\n")
            self.assertFalse(
                (Path(d) / "pin.json.tmp").exists())

    def test_write_new_json_normal_and_existing(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / "pin.json"
            sign._write_new_json(dest, {"a": 1}, "pin file")
            self.assertIn('"a": 1', dest.read_text())
            with self.assertRaises(ValueError):
                sign._write_new_json(dest, {"a": 2}, "pin file")
            self.assertIn('"a": 1', dest.read_text())

    def test_malformed_fingerprint_names_caller_input(self):
        ok, why = sign.check_signature(
            {}, "nope.zip", expected_fingerprint="not-hex")
        self.assertFalse(ok)
        self.assertIn("expected_fingerprint caller input", why)


class TextualAuditIf0(unittest.TestCase):
    """D19-09."""

    def test_if0_not_declared_defined_used(self):
        self.assertEqual(native_readiness._declared(
            "#if 0\nint mw_fake(int);\n#endif\n"
            "int mw_real(int);"), {"mw_real"})
        self.assertEqual(native_readiness._defined(
            "#if 0\nint mw_fake(int x) { return x; }\n#endif\n"
            "int mw_real(int x) { return x; }"), {"mw_real"})
        self.assertEqual(native_readiness._harness_used(
            "if (0) mw_fake(1); if (0) { mw_fake2(1); } "
            "else { mw_real(1); } while (0) mw_fake3(1);"),
            {"mw_real"})

    def test_include_guard_and_else_branch_count(self):
        self.assertEqual(native_readiness._declared(
            "#ifndef GUARD\n#define GUARD\nint mw_real(int);\n"
            "#endif"), {"mw_real"})
        self.assertEqual(native_readiness._declared(
            "#ifdef NOPE\nint mw_fake(int);\n#else\n"
            "int mw_real(int);\n#endif"), {"mw_real"})
        self.assertEqual(native_readiness._declared(
            "#define ON 1\n#if ON && defined(ON)\n"
            "int mw_real(int);\n#endif"), {"mw_real"})

    def test_real_tree_audit_unchanged(self):
        audit = native_readiness.audit_native()
        self.assertEqual(audit["workers"]["declared_not_defined"],
                         [])
        self.assertEqual(audit["logic"]["declared_not_defined"],
                         [])


C_PROBE = r"""
#include "mdeck_logic.h"
#include "mdeck_workers.h"
#include <stdio.h>
#include <limits.h>
#include <string.h>
int main(int argc, char **argv) {
    if (argc > 1 && !strcmp(argv[1], "bal")) {
        mdeck_balance_config c;
        mdeck_balance_config_default(&c);
        c.alert_enabled = 1; c.debounce_on = 0;
        mdeck_balance_monitor m;
        mdeck_balance_monitor_init(&m, &c);
        mdeck_bank_sample r = {1, 0x12, 100, 205, 100, 90};
        mdeck_bank_sample l = {1, 0x13, 100, 200, 100, 90};
        mdeck_balance_reading o;
        mdeck_balance_evaluate(&m, &r, &l, 100, &o);
        printf("valid=%d status=%d warning=%d\n",
               mdeck_balance_config_valid(&c), o.status,
               m.warning);
        /* forged-after-init config also fails closed */
        c.debounce_on = 3;
        mdeck_balance_monitor_init(&m, &c);
        m.cfg.debounce_on = 0;
        mdeck_balance_evaluate(&m, &r, &l, 100, &o);
        printf("forged status=%d warning=%d\n", o.status,
               m.warning);
        /* replay A/B/A never warns (debounce 3) */
        mdeck_balance_monitor_init(&m, &c);
        double ts[6] = {100, 101, 100, 101, 100, 101};
        int i;
        for (i = 0; i < 6; i++) {
            r.t = l.t = ts[i];
            r.boost_abs_kpa = 300; l.boost_abs_kpa = 200;
            mdeck_balance_evaluate(&m, &r, &l, ts[i], &o);
        }
        printf("replay warning=%d status=%d\n", m.warning,
               o.status);
    } else if (argc > 1 && !strcmp(argv[1], "clear")) {
        mw_clear c; mw_clear_init(&c);
        c.state = 6; c.reread_fails = INT_MAX;
        mdeck_plan p; int64_t d;
        printf("clear %d fails=%d\n",
               mw_clear_reply(&c, 1, &p, &d), c.reread_fails);
    } else {
        mw_xdrive x; mw_xdrive_init(&x);
        x.state = 3; x.polls = INT_MAX; x.target = 1;
        mdeck_plan p; int64_t d;
        printf("xdrive %d polls=%d\n",
               mw_xdrive_reply(&x, 0, -1, &p, &d), x.polls);
    }
    return 0;
}
"""


class NativeC(unittest.TestCase):
    """D19-05 C mirror, D19-06, D19-07 under ASan/UBSan."""

    def test_balance_and_overflow(self):
        framework = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "probe.c"
            src.write_text(C_PROBE)
            exe = Path(d) / "probe"
            cc = os.environ.get("CC", "cc")
            build = subprocess.run(
                [cc, "-std=c99", "-Wall", "-Wextra", "-Werror",
                 "-I", str(framework / "native" / "include"),
                 "-fsanitize=address,undefined",
                 "-fno-sanitize-recover=all", str(src),
                 str(framework / "native" / "src"
                     / "mdeck_logic.c"),
                 str(framework / "native" / "src"
                     / "mdeck_workers.c"),
                 "-lm", "-o", str(exe)],
                capture_output=True, text=True, timeout=120)
            self.assertEqual(build.returncode, 0, build.stderr)
            for mode, needle in (
                    ("bal", "valid=0 status=4 warning=0"),
                    ("clear", "fails=2147483647"),
                    ("x", "polls=2147483647")):
                run = subprocess.run([str(exe), mode],
                                     capture_output=True,
                                     text=True, timeout=60)
                self.assertEqual(run.returncode, 0,
                                 run.stderr)
                self.assertIn(needle, run.stdout, mode)
            bal = subprocess.run([str(exe), "bal"],
                                 capture_output=True, text=True,
                                 timeout=60)
            self.assertIn("forged status=2 warning=0", bal.stdout)
            self.assertIn("replay warning=0", bal.stdout)


if __name__ == "__main__":
    unittest.main()
