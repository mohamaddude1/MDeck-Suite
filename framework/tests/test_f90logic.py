"""Phase 3 Team 1: f90logic simulated tests (host only, no car).

Adversarial intent: every gate must fail closed, banks must never
merge/swap/average, late replies must never be attributed, clear must
never be claimed without re-read, STOP must always hand back.
"""
import math
import unittest

from mdeck import registry
from mdeck.f90logic import (BalanceConfig, BankBalanceMonitor, BankSample,
                            ClearFlow, ScanPlan, StrobeGate, VehicleGate,
                            channel_imbalance, decode_status, fault_details)
from mdeck.scan import ScanEngine
from mdeck.sim import SimTransport

R, L = 0x12, 0x13


def sample(addr, t, boost=200.0, amb=100.0, coolant=90.0, channels=()):
    return BankSample(addr, t, boost, amb, coolant, channels)


def alerting():
    return BankBalanceMonitor(BalanceConfig(alert_enabled=True))


def feed(m, t, boost_r, boost_l, coolant=90.0):
    return m.evaluate(sample(R, t, boost_r, coolant=coolant),
                      sample(L, t, boost_l, coolant=coolant), t)


class BankBalance(unittest.TestCase):
    def test_headline_is_lower_bank_never_average(self):
        r = feed(BankBalanceMonitor(), 0, 220, 200)
        self.assertEqual(r.headline_kpa, 100.0)      # left gauge
        self.assertEqual(r.weaker_bank, L)
        self.assertEqual(r.delta_abs_kpa, 20.0)
        self.assertAlmostEqual(r.delta_pct, 100 * 20 / 110)

    def test_alert_disabled_by_default(self):
        r = feed(BankBalanceMonitor(), 0, 300, 150)
        self.assertEqual(r.status, "alert-disabled")
        self.assertIn("UNVERIFIED", r.detail)

    def test_missing_bank_unknown_no_fallback(self):
        m = alerting()
        r = m.evaluate(sample(R, 0), None, 0)
        self.assertEqual(r.status, "unknown")
        self.assertIsNone(r.headline_kpa)
        r = m.evaluate(None, sample(L, 0), 0)
        self.assertEqual(r.status, "unknown")
        self.assertIsNone(r.headline_kpa)

    def test_stale_bank_unknown_fresh_bank_not_shown_as_engine(self):
        m = alerting()
        r = m.evaluate(sample(R, 0), sample(L, 10), 10)
        self.assertEqual(r.status, "unknown")
        self.assertIsNone(r.headline_kpa)

    def test_future_sample_unknown(self):
        r = feed(alerting(), 0, 200, 200)
        r = alerting().evaluate(sample(R, 100), sample(L, 100), 0)
        self.assertEqual(r.status, "unknown")

    def test_swapped_banks_rejected(self):
        with self.assertRaises(ValueError):
            alerting().evaluate(sample(L, 0), sample(R, 0), 0)

    def test_nan_and_inf_unknown(self):
        for bad in (math.nan, math.inf, None, "200", True):
            r = alerting().evaluate(sample(R, 0, boost=bad),
                                    sample(L, 0), 0)
            self.assertEqual(r.status, "unknown", bad)
            self.assertIsNone(r.headline_kpa)

    def test_ambient_shared_labelled_with_source(self):
        r = BankBalanceMonitor().evaluate(
            sample(R, 0, 220, amb=100), sample(L, 0, 200, amb=None), 0)
        self.assertEqual(r.ambient_source, R)
        self.assertEqual(r.headline_kpa, 100.0)

    def test_ambient_missing_both_gauge_unknown_delta_kept(self):
        r = BankBalanceMonitor().evaluate(
            sample(R, 0, 220, amb=None), sample(L, 0, 200, amb=None), 0)
        self.assertEqual(r.status, "unknown")
        self.assertIsNone(r.headline_kpa)
        self.assertIsNone(r.delta_abs_kpa)  # gauge delta unknown

    def test_pct_none_near_zero_boost_no_inf(self):
        r = feed(alerting(), 0, 105, 100)   # gauges 5 / 0
        self.assertIsNone(r.delta_pct)
        self.assertEqual(r.status, "ok")

    def test_warmup_gating_suppresses_warning(self):
        m = alerting()
        for t in range(5):
            r = feed(m, t, 300, 150, coolant=40)
            self.assertEqual(r.status, "suppressed-warmup")
        self.assertFalse(m.warning)

    def test_warmup_unknown_coolant_suppresses(self):
        m = alerting()
        r = m.evaluate(sample(R, 0, 300, coolant=None),
                       sample(L, 0, 150), 0)
        self.assertEqual(r.status, "suppressed-warmup")

    def test_debounce_needs_consecutive_qualifying(self):
        m = alerting()   # on: >=10% and >=20 kPa, 3 consecutive
        self.assertEqual(feed(m, 0, 240, 200).status, "ok")
        self.assertEqual(feed(m, 1, 240, 200).status, "ok")
        self.assertEqual(feed(m, 2, 205, 200).status, "ok")  # reset
        self.assertEqual(feed(m, 3, 240, 200).status, "ok")
        self.assertEqual(feed(m, 4, 240, 200).status, "ok")
        self.assertEqual(feed(m, 5, 240, 200).status, "warning")

    def test_repaint_same_samples_does_not_debounce(self):
        m = alerting()
        for _ in range(10):
            r = feed(m, 0, 240, 200)
        self.assertEqual(r.status, "ok")
        self.assertFalse(m.warning)

    def test_hysteresis_band_holds_no_flicker(self):
        m = alerting()
        for t in range(3):
            feed(m, t, 240, 200)
        self.assertTrue(m.warning)
        # delta 16 kPa / ~14.5%: between off-abs 14 and on-abs 20,
        # pct above off 7 -> hold, however long it sits there.
        for t in range(3, 12):
            r = feed(m, t, 216, 200)
            self.assertEqual(r.status, "warning", t)
        # Sustained under-threshold clears after debounce_off.
        for t in range(12, 14):
            self.assertEqual(feed(m, t, 205, 200).status, "warning")
        self.assertEqual(feed(m, 14, 205, 200).status, "ok")

    def test_data_loss_does_not_silently_clear_warning(self):
        m = alerting()
        for t in range(3):
            feed(m, t, 240, 200)
        r = m.evaluate(sample(R, 10), None, 10)
        self.assertEqual(r.status, "unknown")   # outranks warning
        self.assertTrue(m.warning)              # not silently cleared

    def test_config_hysteresis_enforced(self):
        with self.assertRaises(ValueError):
            BalanceConfig(warn_on_pct=7, warn_off_pct=7)
        with self.assertRaises(ValueError):
            BalanceConfig(warn_on_abs_kpa=10, warn_off_abs_kpa=20)

    def test_channel_imbalance(self):
        r = sample(R, 0, channels=(("oil_c", 100.0),))
        l = sample(L, 0, channels=(("oil_c", 92.0),))
        self.assertEqual(channel_imbalance(r, l, "oil_c", 0), (8.0, L))
        self.assertEqual(channel_imbalance(r, None, "oil_c", 0),
                         (None, None))
        self.assertEqual(channel_imbalance(l, r, "oil_c", 0),
                         (None, None))          # swapped = unknown
        self.assertEqual(channel_imbalance(r, l, "oil_c", 99),
                         (None, None))          # stale


class ScanLogic(unittest.TestCase):
    def test_subsets(self):
        self.assertEqual(len(ScanPlan("full").addresses), 36)
        self.assertEqual(len(ScanPlan("quick").addresses), 17)
        self.assertIn(0x5D, ScanPlan("quick").addresses)
        self.assertNotIn(0x50, ScanPlan("full").addresses)
        self.assertEqual(ScanPlan("single", address=L).addresses, [L])
        self.assertEqual(len(ScanPlan("group", group="powertrain")
                             .addresses), 6)
        with self.assertRaises(ValueError):
            ScanPlan("single", address=0x50)    # wrong KAFAS refused

    def test_gateway_busy_refused_nothing_asked_no_queue(self):
        p = ScanPlan("full")
        ok, why = p.start(lease_available=False)
        self.assertFalse(ok)
        self.assertIn("busy", why)
        self.assertEqual(p.summary()["asked"], 0)
        self.assertFalse(p.lease_held)

    def test_most_refused_even_without_aad_and_with_aad(self):
        for aad in (False, True):
            p = ScanPlan("quick")
            ok, why = p.start(True, transport="MOST",
                              nbt_aad_active=aad)
            self.assertFalse(ok)
            self.assertIn("HSFZ-only", why)

    def test_nbt_aad_active_hsfz_refused_busy(self):
        # Phase 13 D-L1: one coexistence rule, collector and
        # ScanPlan agree -- active = busy, no contention.
        p = ScanPlan("quick")
        ok, why = p.start(True, transport="HSFZ", nbt_aad_active=True)
        self.assertFalse(ok)
        self.assertIn("busy", why)
        self.assertIn("detection-only", why)
        ok, _ = ScanPlan("quick").start(True, transport="HSFZ",
                                        nbt_aad_active=False)
        self.assertTrue(ok)

    def test_background_refused(self):
        ok, _ = ScanPlan("quick").start(True, foreground=False)
        self.assertFalse(ok)

    def test_no_learned_skip_silent_history_changes_nothing(self):
        hist = {0x53: 9, 0x59: 9, 0x5D: 5}
        for _ in range(3):
            p = ScanPlan("full", silent_history=hist)
            self.assertEqual(len(p.addresses), 36)
            self.assertIn(0x53, p.addresses)

    def test_silent_ecu_no_answer_separate_incomplete(self):
        p = ScanPlan("single", address=0x5D)
        p.start(True)
        self.assertTrue(p.record(0x5D, "no-answer"))
        s = p.summary()
        self.assertEqual(s["counts"]["no-answer"], 1)
        self.assertEqual(s["counts"]["ok"], 0)
        self.assertTrue(s["incomplete"])
        self.assertEqual(s["state"], "complete")

    def test_one_dme_silent_flagged_banks_separate(self):
        p = ScanPlan("group", group="powertrain")
        p.start(True)
        p.record(R, "faults")
        p.record(L, "no-answer")
        s = p.summary()
        self.assertEqual(s["dme_no_answer"], [L])
        self.assertEqual(s["counts"]["faults"], 1)

    def test_late_reply_dropped_never_attributed(self):
        p = ScanPlan("quick")
        p.start(True)
        gen = p.generation
        self.assertTrue(p.accept_reply(R, R, gen))
        self.assertFalse(p.accept_reply(L, R, gen))   # late for R
        self.assertFalse(p.accept_reply(L, L, gen - 1))
        self.assertEqual(p.dropped_late, 2)
        p.cancel()
        self.assertFalse(p.accept_reply(L, L, p.generation))

    def test_duplicate_and_unknown_results_dropped(self):
        p = ScanPlan("single", address=R)
        p.start(True)
        self.assertTrue(p.record(R, "ok"))
        self.assertFalse(p.record(R, "faults"))       # duplicate
        p2 = ScanPlan("quick")
        p2.start(True)
        self.assertFalse(p2.record(0x50, "ok"))       # unknown source
        self.assertEqual(p2.dropped_unknown, 1)

    def test_cancel_partial_kept_labelled(self):
        p = ScanPlan("full")
        p.start(True)
        p.record(R, "ok")
        s = p.cancel()
        self.assertTrue(s["partial"])
        self.assertEqual(s["asked"], 1)
        self.assertEqual(len(s["not_asked"]), 35)
        self.assertFalse(s["lease_held"])

    def test_step_aside_no_auto_resume(self):
        p = ScanPlan("full")
        p.start(True)
        s = p.step_aside()
        self.assertTrue(s["partial"])
        ok, why = p.resume()
        self.assertFalse(ok)
        self.assertIn("no auto-resume", why)

    def test_faulty_rescan_subset(self):
        prev = [type("X", (), {"address": a, "status": s})()
                for a, s in ((R, "faults"), (L, "ok"),
                             (0x5D, "no-answer"), (0x40, "refused"))]
        p = ScanPlan("faulty", previous=prev)
        self.assertEqual(p.addresses, [R, 0x5D, 0x40])

    def test_integration_with_sim_engine_full_scan(self):
        """Logic plan + real ScanEngine + SimTransport (F90 fixture:
        BDC/HU faults, KAFAS 0x78-then-ok at 0x5D, silent seats)."""
        plan = ScanPlan("full")
        ok, _ = plan.start(lease_available=True, nbt_aad_active=False)
        self.assertTrue(ok)
        report = ScanEngine(SimTransport()).scan(mode="full")
        for r in report.results:
            self.assertTrue(plan.record(r.address, r.status), r)
        s = plan.summary()
        self.assertEqual(s["state"], "complete")
        self.assertEqual(s["counts"]["faults"], 2)     # 0x40, 0x63
        self.assertEqual(plan.results[0x5D], "ok")     # KAFAS at 0x5D
        self.assertEqual(plan.results[R], "ok")
        self.assertEqual(plan.results[L], "ok")        # flaky retry
        self.assertTrue(s["incomplete"])               # silent seats


def gate(t=0, park=True, speed=0, ign=True, engine=False):
    return VehicleGate(t, park, speed, ign, engine)


class FaultClear(unittest.TestCase):
    def setUp(self):
        self.f = ClearFlow()
        self.f.record_snapshot_reply(R, bytes.fromhex("59020c1381042f"), t=0)

    def test_status_decode_and_detail_render(self):
        self.assertEqual(decode_status(0x2F),
                         ("present", "failed-this-cycle", "pending",
                          "confirmed", "failed-since-clear"))
        d = fault_details(L, [("138a04", 0x2F)])[0]
        self.assertIn("0x13 DME8FF_L 138A04", d.render())
        self.assertIn("no description", d.render())
        with self.assertRaises(ValueError):
            fault_details(0x50, [])
        with self.assertRaises(ValueError):
            fault_details(R, [("XYZ", 0)])

    def test_clear_all_refused(self):
        for target in (None, [R, L], (R,), {R}):
            ok, why = self.f.request_clear(target, gate(), 1)
            self.assertFalse(ok)
            self.assertIn("clear-all refused", why)

    def test_non_dme_refused_v1_read_only(self):
        self.f.record_snapshot_reply(0x40, bytes.fromhex("59020c8044152f"), t=0)
        ok, why = self.f.request_clear(0x40, gate(), 1)
        self.assertFalse(ok)
        self.assertIn("DME-only", why)

    def test_each_bank_separately_snapshot_required(self):
        ok, why = self.f.request_clear(L, gate(), 1)   # snapshot was R
        self.assertFalse(ok)
        self.assertIn("snapshot", why)

    def test_moving_or_unknown_gate_refused(self):
        for g in (gate(speed=5), gate(park=False), gate(park=None),
                  gate(speed=None), gate(engine=True),
                  gate(engine=None), gate(ign=False), gate(t=-100)):
            ok, _ = self.f.request_clear(R, g, 1)
            self.assertFalse(ok, g)

    def test_stale_snapshot_refused(self):
        ok, why = self.f.request_clear(R, gate(t=1000), 1000)
        self.assertFalse(ok)
        self.assertIn("stale", why)

    def test_no_faults_nothing_to_clear(self):
        self.f.record_snapshot_reply(R, b"\x59\x02\x0c", t=0)
        ok, _ = self.f.request_clear(R, gate(), 1)
        self.assertFalse(ok)

    def test_happy_path_mandatory_reread_verified(self):
        ok, _ = self.f.request_clear(R, gate(), 1)
        self.assertTrue(ok)
        ok, action = self.f.confirm(R, ["138104"], gate(t=2), 2)
        self.assertTrue(ok)
        self.assertEqual(action.payload, b"\x14\xff\xff\xff")
        self.assertEqual(action.ecu, R)
        self.assertEqual(self.f.state, "awaiting-reread")
        ok, _ = self.f.clear_reply(R, b"\x54", 3)
        self.assertTrue(ok)
        self.assertNotEqual(self.f.state, "verified")  # not yet!
        ok, _ = self.f.clear_reply(R, b"\x71\x01\x0f\x06", 3)
        self.assertTrue(ok)
        ok, msg = self.f.record_reread_reply(R, b"\x59\x02\x0c", 4)
        self.assertTrue(ok)
        self.assertEqual(self.f.state, "verified")
        events = [e.event for e in self.f.audit]
        self.assertEqual(events, ["snapshot", "clear-requested",
                                  "clear-sent", "clear-accepted",
                                  "clear-accepted", "reread"])

    def test_confirm_codes_must_match_snapshot(self):
        self.f.request_clear(R, gate(), 1)
        ok, why = self.f.confirm(R, ["000000"], gate(t=2), 2)
        self.assertFalse(ok)
        self.assertIn("do not match", why)

    def test_gate_lost_between_request_and_confirm_aborts(self):
        self.f.request_clear(R, gate(), 1)
        ok, why = self.f.confirm(R, ["138104"], gate(t=2, speed=3), 2)
        self.assertFalse(ok)
        self.assertIn("gate lost", why)

    def test_possibly_delivered_clear_never_retransmitted(self):
        self.f.request_clear(R, gate(), 1)
        self.f.confirm(R, ["138104"], gate(t=2), 2)
        ok, msg = self.f.clear_reply(R, None, 3)       # timeout
        self.assertIn("do not resend", msg)
        ok, _ = self.f.confirm(R, ["138104"], gate(t=4), 4)
        self.assertFalse(ok)                           # no second send

    def test_reread_still_present_and_reread_failed_unknown(self):
        self.f.request_clear(R, gate(), 1)
        self.f.confirm(R, ["138104"], gate(t=2), 2)
        self.f.clear_reply(R, b"\x54", 3)
        self.f.clear_reply(R, b"\x71\x01\x0f\x06", 3)
        self.f.record_reread_reply(R, bytes.fromhex("59020c1381042f"), 4)
        self.assertEqual(self.f.state, "still-present")
        f2 = ClearFlow()
        f2.record_snapshot_reply(L, bytes.fromhex("59020c138a042f"), 0)
        f2.request_clear(L, gate(), 1)
        f2.confirm(L, ["138A04"], gate(t=2), 2)
        f2.record_reread(L, None, 3)
        self.assertEqual(f2.state, "reread-unknown")

    def test_refusals_audited_no_vin(self):
        self.f.request_clear(None, gate(), 1)
        self.assertEqual(self.f.audit[-1].event, "clear-refused")
        blob = repr(self.f.audit)
        self.assertNotIn("WBS", blob)


class Strobe(unittest.TestCase):
    def setUp(self):
        self.s = StrobeGate()
        ok, _ = self.s.start(gate(), 0, confirm="strobe:start")
        self.assertTrue(ok)
        for ecu in (0x40, 0x43, 0x44):
            ok, _, acts = self.s.open_session(ecu, gate(), 0)
            self.assertTrue(ok)
            self.assertEqual(acts[0].payload, b"\x10\x03")

    def test_start_refused_moving_unknown_stale(self):
        for g, now in ((gate(speed=1), 0), (gate(park=None), 0),
                       (gate(speed=None), 0), (gate(park=False), 0),
                       (gate(t=0), 100), (gate(speed=-1), 0),
                       (gate(speed=math.nan), 0)):
            s = StrobeGate()
            ok, why = s.start(g, now, confirm="strobe:start")
            self.assertFalse(ok, (g, now))
            self.assertEqual(s.state, "idle")

    def test_step_gate_loss_hands_back_immediately(self):
        ok, _, _ = self.s.rear_indicator("left", True, gate(), 0)
        self.assertTrue(ok)
        ok, why, actions = self.s.rear_indicator(
            "right", True, gate(t=1, speed=2), 1)
        self.assertFalse(ok)
        self.assertIn("handed back", why)
        payloads = [a.payload for a in actions]
        self.assertIn(bytes([0x2F, 0x45, 0x01, 0x00, 0x20, 0x00]),
                      payloads)
        self.assertEqual(self.s.held, [])

    def test_front_indicator_never_virtual_bdc(self):
        ok, _, actions = self.s.front_indicator("left", True, gate(), 0)
        self.assertTrue(ok)
        for a in actions:
            self.assertNotIn(a.payload,
                             (bytes([0x2F, 0x45, 0x01, 0x03, 0x0D, 100]),
                              bytes([0x2F, 0x45, 0x01, 0x03, 0x0E, 100])))
        ecus = [a.ecu for a in actions]
        # Car-proven 2026-12-14: NO FLM01 indicator channel;
        # mirror repeater only, no FLM frame.
        self.assertNotIn(0x43, ecus)
        self.assertEqual(ecus, [0x40])
        mirror = [a for a in actions if a.ecu == 0x40][0]
        self.assertEqual(mirror.payload[4], 0x10)      # mirror L works
        ok, why, _ = self.s.hold_output(0x0D, 100, gate(), 0)
        self.assertFalse(ok)
        self.assertIn("virtual", why)

    def test_flm_frame_shape_and_no_d6dc(self):
        ok, _, actions = self.s.flm_whole_side("right", 80, gate(), 0)
        frame = actions[0].payload
        self.assertEqual(len(frame), 28)
        self.assertEqual(frame[:4], bytes([0x31, 0x01, 0x30, 0x00]))
        # Whole-side = ON elements only (car-proven map):
        # CH1,4,5,6,7,10 at 80; low CH2/3/9, none CH8/11/12 = 0.
        self.assertEqual(frame[5::2], bytes(
            [80, 0, 0, 80, 80, 80, 80, 0, 0, 80, 0, 0]))
        self.assertNotIn(b"\xd6\xdc", frame)
        ok, why, _ = self.s.flm_channel("right", 3, 80, gate(), 0)
        self.assertFalse(ok)          # CH3 low beam: refused on
        self.assertIn("low", why)
        for bad in (-1, 101, 50.5, math.nan):
            ok, _, _ = self.s.flm_whole_side("right", bad, gate(), 0)
            self.assertFalse(ok, bad)

    def test_per_side_beam_flm_only_both_low_refused(self):
        # D-H5 lamp_allowed: timed dipped fn 0x03 never switched on;
        # both-sides timed is high beam only, low OFF (ticks=1) ok.
        ok, why, actions = self.s.beam("left", "low", True, gate(), 0)
        self.assertFalse(ok)   # dipped never on, map notwithstanding
        self.assertEqual(actions, [])
        ok, _, actions = self.s.beam("left", "high", True, gate(), 0)
        self.assertEqual([a.ecu for a in actions], [0x43])
        # High = CH5+CH7 only (car-proven map).
        self.assertEqual(actions[0].payload[5::2], bytes(
            [0, 0, 0, 0, 100, 0, 100, 0, 0, 0, 0, 0]))
        ok, why, actions = self.s.beam("both", "low", True, gate(), 0)
        self.assertFalse(ok)
        self.assertIn("lamp_allowed", why)
        self.assertEqual(actions, [])
        ok, _, actions = self.s.beam("both", "high", True, gate(), 0)
        self.assertEqual(actions[0].payload[:5],
                         bytes([0x2E, 0xD5, 0x42, 0x00, 0x05]))

    def test_forbidden_timed_functions(self):
        for fn in (0x06, 0x07, 0x08, 0x1D, 0x1E):
            ok, _, actions = self.s.timed_function(fn, 100, gate(), 0)
            self.assertFalse(ok, fn)
            self.assertEqual(actions, [])
        ok, why, _ = self.s.timed_function(0x03, 0, gate(), 0)
        self.assertFalse(ok)                           # ticks=0 trap
        self.assertIn("use 1", why)

    def test_stop_order_and_zero_held_after_confirm(self):
        self.s.timed_function(0x12, 160, gate(), 0)    # hazards
        self.s.rear_indicator("left", True, gate(), 0)
        self.s.flm_whole_side("left", 100, gate(), 0)
        actions = self.s.stop(1)
        kinds = [a.kind for a in actions]
        self.assertEqual(kinds[0], "bdc-timed-end")
        self.assertLess(kinds.index("bdc-handback"),
                        kinds.index("flm01-stop"))
        self.assertEqual(kinds[-3:], ["session-default"] * 3)
        for a in actions:
            self.assertNotEqual(a.payload,
                                bytes([0x2F, 0x45, 0x01, 0x00, 0xFE]))
        self.assertFalse(self.s.zero_held)             # unconfirmed
        for out in list(self.s.awaiting_handback):
            self.s.handback_result(out, True, 2)
        for fn in list(self.s.awaiting_timed):
            self.s.timed_end_result(fn, True, 2)
        for ecu in list(self.s.awaiting_flm):
            self.s.flm_stop_result(ecu, True, 2)
        # Phase 19 D19-11: session defaults are tracked too;
        # not clean until they are confirmed.
        self.assertFalse(self.s.zero_held)
        for ecu in list(self.s.awaiting_session):
            self.s.session_default_result(ecu, True, 2)
        self.assertTrue(self.s.zero_held)
        self.assertEqual(self.s.state, "stopped")
        # Repeated STOP re-emits the full stop-all hand-back
        # (idempotent in effect, safe after tracking loss).
        self.assertEqual(len(self.s.stop(3)), len(actions))

    def test_stop_always_allowed_even_moving_or_idle(self):
        s = StrobeGate()
        # Fresh/restart STOP still emits the full stop-all set.
        self.assertEqual(len(s.stop(0)), 23)
        self.s.rear_indicator("left", True, gate(), 0)
        actions = self.s.stop(1)                       # no gate arg
        self.assertTrue(actions)

    def test_handback_failure_pending_retry_bounded(self):
        self.s.rear_indicator("left", True, gate(), 0)
        self.s.stop(1)
        self.s.handback_result(0x20, False, 2)
        self.assertEqual(self.s.state, "handing-back")
        ok, _ = self.s.start(gate(t=3), 3, confirm="strobe:start")
        self.assertFalse(ok)                           # still owned
        for i in range(3):
            acts = self.s.retry_handback(4 + i)
            self.assertEqual(acts[0].kind, "bdc-handback")
            self.s.handback_result(0x20, False, 4 + i)
        acts = self.s.retry_handback(9)
        self.assertEqual(acts[0].kind, "bdc-held-off")  # fallback
        self.assertFalse(self.s.zero_held)              # not claimed

    def test_timeout_auto_handback(self):
        self.s.rear_indicator("left", True, gate(), 0)
        self.assertEqual(self.s.tick(1), [])
        actions = self.s.tick(100)
        self.assertTrue(actions)
        self.assertEqual(self.s.held, [])

    def test_step_aside_stops_no_auto_resume(self):
        self.s.rear_indicator("left", True, gate(), 0)
        actions = self.s.step_aside(1)
        self.assertTrue(actions)
        ok, why = self.s.resume(gate(t=2), 2)
        self.assertFalse(ok)
        self.assertIn("no auto-resume", why)

    def test_refusal_not_shown_on(self):
        self.s.flm_whole_side("left", 100, gate(), 0)
        self.assertIn(0x43, self.s.flm_active)
        self.s.record_refusal(0x43, 0x22, 1)
        self.assertNotIn(0x43, self.s.flm_active)

    def test_session_required_and_bulk_refused(self):
        s = StrobeGate()
        s.start(gate(), 0, confirm="strobe:start")
        ok, why, _ = s.flm_whole_side("left", 100, gate(), 0)
        self.assertFalse(ok)
        self.assertIn("session", why)
        ok, why, _ = self.s.hold_output(0xFE, 100, gate(), 0)
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()


class AdversarialPhase3(unittest.TestCase):
    def test_scan_plan_cannot_restart_after_partial(self):
        p = ScanPlan("full")
        p.start(True)
        p.record(R, "ok")
        p.cancel()
        ok, why = p.start(True)
        self.assertFalse(ok)
        self.assertIn("no auto-resume", why)

    def test_clear_confirm_expires(self):
        f = ClearFlow(confirm_max_age_s=10)
        f.record_snapshot_reply(R, bytes.fromhex("59020c1381042f"), 0)
        f.request_clear(R, gate(), 1)
        ok, why = f.confirm(R, ["138104"], gate(t=50), 50)
        self.assertFalse(ok)
        self.assertIn("expired", why)

    def test_snapshot_cannot_erase_awaiting_reread(self):
        f = ClearFlow()
        f.record_snapshot_reply(R, bytes.fromhex("59020c1381042f"), 0)
        f.request_clear(R, gate(), 1)
        f.confirm(R, ["138104"], gate(t=2), 2)
        with self.assertRaises(ValueError):
            f.record_snapshot_reply(R, b"\x59\x02\x0c", 3)
        self.assertEqual(f.state, "awaiting-reread")
