"""Phase 9 native workers: C/Python parity (gcc+clang, ASan/UBSan),
simulated-ECU write sequences, interlock/hand-back invariants.

PC only: simulated ECUs, no sockets, nothing to the car."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mdeck import workers as w  # noqa: E402
from mdeck import registry  # noqa: E402

FW = Path(__file__).resolve().parents[1]
NATIVE = FW / "native"


def plan_line(op, status, actions):
    return " ".join([op, str(status), str(len(actions))]
                    + [a.canon() for a in actions])


def python_canonical():
    lines = []
    warm = w.Warmup()
    launch = w.Launch()
    clear = w.ClearFlow()
    xd = w.XDrive()
    pacer = w.FlmPacer()
    step_pacer = w.FlmPacer()
    for raw in (NATIVE / "tests" / "vectors_workers.txt") \
            .read_text().splitlines():
        if not raw or raw.startswith("#"):
            continue
        p = raw.split()
        k, v = p[0], [int(x) if x.lstrip("-").isdigit() else x
                      for x in p[1:]]
        if k == "gate":
            lines.append(f"gate {1 if w.gate_ok(v[0], v[1], v[2]) else 0}")
        elif k == "da2e":
            lines.append(f"da2e {w.da2e_park(*v)}")
        elif k == "witness":  # Phase 12 parity-gap closure
            st, acts = w.witness_read_plan()
            lines.append(plan_line("witness", st, acts))
        elif k == "da2ecal":  # Phase 12: P,R,N,D (b3,b4,selector)
            samples = {pos: tuple(v[i * 3:i * 3 + 3])
                       for i, pos in enumerate("PRND")}
            cal = w.da2e_calibration(samples)
            lines.append("da2ecal " + (" ".join(map(str, (1,) + cal))
                                       if cal else "0 0 0 0 0"))
        elif k == "d4205":
            lines.append(f"d4205 {w.decode_4205_milli_kpa(v[0])}")
        elif k == "d586f":
            lines.append(f"d586f {w.decode_586f_milli_bar(v[0])}")
        elif k == "twin":
            r = w.twin_boost(v[0], v[1], v[2], v[3], v[4], v[5])
            lines.append("twin " + " ".join(map(str, r)))
        elif k == "shift":
            lines.append("shift %d %d" % w.shift_lamp(*v))
        elif k == "warm_reset":
            warm = w.Warmup(v[0], v[1], v[2])
            lines.append(f"warm_reset {v[0]} {v[1]} {v[2]}")
        elif k == "warm":
            lines.append("warm %d %d %d" % warm.update(*v))
        elif k == "launch_reset":
            launch = w.Launch()
            lines.append(f"launch_reset {launch.set_mode(v[0])}")
        elif k == "launch":
            ev = launch.update(v[0], v[1])
            lines.append(f"launch {ev} {launch.state} {launch.split_ms} "
                         f"{launch.result_ms} {launch.best_ms}")
        elif k == "scan":
            st, addrs = w.scan_plan(v[0], v[1], v[2])
            lines.append(" ".join([f"scan {st} {len(addrs)}"]
                                  + [f"{a:02x}" for a in addrs]))
        elif k == "clear_reset":
            clear = w.ClearFlow()
            lines.append("clear_reset 0")
        elif k == "clear_start":
            st, state, acts, delay = clear.start(
                *v[:6], snapshot_count=v[6], confirm_named_count=v[7],
                ignition_on=v[8], engine_on=v[9])
            lines.append(plan_line(f"clear_start {state} {delay}",
                                   st, acts))
        elif k == "clear_reply":
            st, state, acts, delay = clear.reply(v[0])
            lines.append(plan_line(f"clear_reply {state} {delay}",
                                   st, acts))
        elif k == "clear_retry":  # Phase 12 parity-gap closure
            st, state, acts, delay = clear.retry_reread()
            lines.append(plan_line(f"clear_retry {state} {delay}",
                                   st, acts))
        elif k == "clear_abandon":  # Phase 14
            st, state, acts, delay = clear.abandon()
            lines.append(plan_line(f"clear_abandon {state} {delay}",
                                   st, acts))
        elif k == "flap":
            st, acts = w.flap_actions(*v)
            lines.append(plan_line("flap", st, acts))
        elif k == "flapvar":
            lines.append(f"flapvar {w.flap_variant(*v)}")
        elif k == "flapprobe":  # Phase 12 parity-gap closure
            st, stage, acts = w.flap_probe_actions(*v)
            lines.append(plan_line(f"flapprobe {stage}", st, acts))
        elif k == "lamp":  # Phase 12 parity-gap closure
            lines.append(f"lamp {1 if w.lamp_allowed(*v) else 0}")
        elif k == "strobe_pace_reset":
            step_pacer = w.FlmPacer()
            lines.append("strobe_pace_reset 0")
        elif k == "strobe_step":
            st, acts = w.strobe_step(*v, pacer=step_pacer)
            lines.append(plan_line("strobe_step", st, acts))
        elif k == "strobe_stop":
            st, acts = w.strobe_stop(v[0])
            lines.append(plan_line("strobe_stop", st, acts))
        elif k == "strobe_stopall":
            st, acts = w.strobe_stop_all()
            lines.append(plan_line("strobe_stopall", st, acts))
        elif k == "strobe_sess":
            st, acts = w.strobe_sessions(*v)
            lines.append(plan_line("strobe_sess", st, acts))
        elif k == "accent":
            st, acts = w.accent_plan(*v)
            lines.append(plan_line("accent", st, acts))
        elif k == "effect":
            st, acts = w.effect_plan(v[0])
            lines.append(plan_line("effect", st, acts))
        elif k == "restart":
            st, acts = w.restart_plan(*v)
            lines.append(plan_line("restart", st, acts))
        elif k == "cbs_owner":  # Phase 12 parity-gap closure
            lines.append(f"cbs_owner {w.cbs_owner(v[0]):02x}")
        elif k == "cbs_reset":
            st, acts = w.cbs_reset_plan(*v)
            lines.append(plan_line("cbs_reset", st, acts))
        elif k == "cbs_item":
            item = w.cbs_parse_item(bytes.fromhex(p[1]))
            lines.append("cbs_item 1 " + " ".join(map(str, item))
                         if item else "cbs_item 0")
        elif k == "cbs_took":
            a = w.cbs_parse_item(bytes.fromhex(p[1]))
            b = w.cbs_parse_item(bytes.fromhex(p[2]))
            lines.append(f"cbs_took {w.cbs_reset_took(a, b)}")
        elif k == "cbs_refusal":
            st, acts = w.cbs_refusal_plan(v[0], v[1])
            lines.append(plan_line("cbs_refusal", st, acts))
        elif k == "cbs_before":
            st, acts = w.cbs_before_plan(v[0])
            lines.append(plan_line("cbs_before", st, acts))
        elif k == "history":
            rec = b"" if p[2] == "-" else bytes.fromhex(p[2])
            prev = b"" if p[8] == "-" else bytes.fromhex(p[8])
            st, acts = w.history_plan(v[0], rec, v[2], v[3], v[4], v[5],
                                      backup_saved=v[6], preview=prev)
            lines.append(plan_line("history", st, acts))
        elif k == "savediag":
            sizes = [] if p[3] == "-" else [int(x) for x in p[3].split(",")]
            r = w.savediag_plan(v[0], v[1], sizes)
            lines.append("savediag " + " ".join(map(str, r)))
        elif k == "fnv":
            data = b"" if p[1] == "-" else bytes.fromhex(p[1])
            lines.append(f"fnv {w.fnv1a(data)}")
        elif k == "sport":
            lines.append("sport %d %d" % w.sport_channel(*v))
        elif k == "xd_reset":
            xd = w.XDrive()
            lines.append("xd_reset 0")
        elif k == "xd_start":
            st, state, acts, delay = xd.start(*v)
            lines.append(plan_line(f"xd_start {state} {delay}", st, acts))
        elif k == "xd_reply":
            st, state, acts, delay = xd.reply(v[0], v[1])
            lines.append(plan_line(f"xd_reply {state} {delay}", st, acts))
        elif k == "xd_identity":
            reply = bytes.fromhex(p[2]) if p[2] != "-" else b""
            ident = w.xdrive_identity_from_f150(v[0], reply)
            if ident is None:
                lines.append("xd_identity -1 000000")
            else:
                lines.append(f"xd_identity "
                             f"{1 if ident['verified_write'] else 0} "
                             f"{ident['index']:06x}")
        elif k == "xd_status":
            st, acts = xd.status_plan()
            lines.append(plan_line("xd_status", st, acts))
        elif k == "xd_restore":
            st, acts = xd.restore_plan()
            lines.append(plan_line("xd_restore", st, acts))
        elif k == "gate_max":
            lines.append(f"gate_max {1 if w.gate_ok(*v) else 0}")
        elif k == "launch_mode":
            lines.append(f"launch_mode {launch.set_mode(v[0])} "
                         f"{launch.state}")
        elif k == "flapclass":
            reply = None if p[1] == "-" else bytes.fromhex(p[1])
            lines.append(f"flapclass {w.flap_reply_class(reply, (v[1], v[2]))}")
        elif k == "flapnrc":  # Phase 14 fix1 D-M1
            reply = None if p[1] == "-" else bytes.fromhex(p[1])
            nrc = w.flap_reply_nrc(reply, (v[1], v[2]))
            lines.append(f"flapnrc {-1 if nrc is None else nrc}")
        elif k == "flapnext":  # Phase 14 fix1 D-M1
            lines.append("flapnext %d" % w.flap_handback_next(
                v[0], v[1], v[2],
                nrc=None if v[3] < 0 else v[3],
                prev_reply_class=None if v[4] < 0 else v[4]))
        elif k == "strobe_timed":
            try:
                lines.append(plan_line("strobe_timed", w.OK,
                                       [w.strobe_timed_action(*v)]))
            except ValueError:
                lines.append(plan_line("strobe_timed", w.INVALID, []))
        elif k == "strobe_brake":
            try:
                lines.append(plan_line("strobe_brake", w.OK,
                                       w.strobe_brake_actions(v[0])))
            except ValueError:
                lines.append(plan_line("strobe_brake", w.INVALID, []))
        elif k == "strobe_held":
            try:
                lines.append(plan_line("strobe_held", w.OK,
                                       [w.strobe_held_action(*v)]))
            except ValueError:
                lines.append(plan_line("strobe_held", w.INVALID, []))
        elif k == "cbs_family":
            reply = b"" if p[2] == "-" else bytes.fromhex(p[2])
            fam = w.cbs_family_from_f150(v[0], reply)
            # Native F90-family function: version 6 + index only
            # for this car's families, else -1/0.
            if fam and fam["f90"]:
                lines.append(f"cbs_family 6 {fam['index']:06x}")
            else:
                lines.append("cbs_family -1 000000")
        elif k == "history_valid":
            rec = b"" if p[1] == "-" else bytes.fromhex(p[1])
            lines.append("history_valid "
                         f"{1 if w.history_record_valid(rec, new_entry=bool(v[1])) else 0}")
        elif k == "twin_stale":  # Phase 12 fix2 R8
            r = w.twin_boost(v[0], v[1], v[2], v[3], v[4], v[5],
                             stale_ms=v[6])
            lines.append("twin_stale " + " ".join(map(str, r)))
        elif k == "cbs_took_raw":  # Phase 12 fix2 R4
            lines.append(f"cbs_took_raw "
                         f"{w.cbs_reset_took(tuple(v[:8]), tuple(v[8:]))}")
        elif k == "flm_element":
            try:
                lines.append(plan_line(
                    "flm_element", w.OK,
                    [w.flm_element_action(v[0], {c: n for n, c in
                     w.FLM01_ELEMENT_CODES.items()}[v[1]], v[2])]))
            except (ValueError, KeyError):
                lines.append(plan_line("flm_element", w.INVALID, []))
        elif k == "flm_channel":
            try:
                lines.append(plan_line(
                    "flm_channel", w.OK,
                    [w.flm_channel_action(*v)]))
            except ValueError:
                lines.append(plan_line("flm_channel", w.INVALID, []))
        elif k == "flm_pace":
            op, ecu, now_ms, arg = v
            allowed, wait = 0, 0
            if op == 0:
                pacer = w.FlmPacer()
                allowed = 1
            elif op == 1:
                allowed, wait = pacer.check(ecu, now_ms,
                                            handback=bool(arg))
                allowed = 1 if allowed else 0
            elif op == 2:
                pacer.record(ecu, now_ms)
                allowed = 1
            elif op == 3:
                act, until = pacer.timeout(ecu, now_ms)
                allowed = 1 if act is not None else 0
                wait = until if act is not None else -1
            elif op == 4:
                pacer.success(ecu)
                allowed = 1
            lines.append(
                f"flm_pace {allowed} {wait} "
                f"{pacer.timeouts(ecu) if ecu in (0x43, 0x44) else -1} "
                f"{pacer._cooldown_until.get(ecu, -1)}")
        elif k == "tune":
            st, acts = w.tune_plan(*v)
            lines.append(plan_line("tune", st, acts))
        else:
            raise AssertionError(k)
    return lines


def build_and_run(cc, extra):
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td) / "test_workers"
        cmd = [cc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-O1",
               "-I", str(NATIVE / "include")] + extra + [
               str(NATIVE / "src" / "mdeck_workers.c"),
               str(NATIVE / "tests" / "test_workers.c"),
               "-o", str(exe)]
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        out = subprocess.run(
            [str(exe), str(NATIVE / "tests" / "vectors_workers.txt")],
            check=True, capture_output=True, text=True)
        return out.stdout.splitlines()


class TestParity(unittest.TestCase):
    def test_vector_count(self):
        lines = [l for l in (NATIVE / "tests"
                             / "vectors_workers.txt")
                 .read_text().splitlines()
                 if l and not l.startswith("#")]
        # Exact total AND unique (R8): duplicates are inherited,
        # unique is the honest coverage figure.
        self.assertEqual(len(lines), 1417)  # +27 P17 fix3 +26 RD17-01
        self.assertEqual(len(set(lines)), 1058)
        self.assertEqual(len({l.split()[0] for l in lines}), 62)  # +xd_identity/strobe_pace_reset P17 fix3

    def test_gcc_parity(self):
        if not shutil.which("gcc"):
            self.skipTest("no gcc")
        self.assertEqual(build_and_run("gcc", []), python_canonical())

    def test_clang_parity(self):
        if not shutil.which("clang"):
            self.skipTest("no clang")
        self.assertEqual(build_and_run("clang", []), python_canonical())

    def test_asan_ubsan_gcc(self):
        # clang 23.1.8 on this box has no sanitizer runtimes
        # (libclang_rt.asan/ubsan missing, verified phase 9); clang
        # parity above is unsanitized, gcc carries ASan+UBSan.
        if not shutil.which("gcc"):
            self.skipTest("no gcc")
        lines = build_and_run("gcc", ["-fsanitize=address,undefined",
                                      "-fno-sanitize-recover=all"])
        self.assertEqual(lines, python_canonical())


class TestRegistry(unittest.TestCase):
    def test_registry_matches_python_registry(self):
        self.assertEqual([a for a, _, _ in w.REGISTRY],
                         [e.address for e in registry.ECUS])
        self.assertEqual(sum(q for _, q, _ in w.REGISTRY), 17)
        self.assertIn(0x5D, [a for a, _, _ in w.REGISTRY])
        self.assertNotIn(0x50, [a for a, _, _ in w.REGISTRY])

    def test_twin_dme_never_merged(self):
        st, acts = w.flap_actions(1, 2, 0, 1, 0, 0, 1)
        self.assertEqual([a.ecu for a in acts], [0x12, 0x13])
        st, addrs = w.scan_plan(0)
        self.assertEqual(addrs[:2], [0x12, 0x13])
        self.assertEqual(len(addrs), 36)


class TestSimulatedECU(unittest.TestCase):
    def test_clear_full_sequence_dme(self):
        sim = w.SimECU()
        flow = w.ClearFlow()
        st, _, acts, _ = flow.start(0x12, 3, 1, 0, 0, 1, snapshot_count=3,
                                    confirm_named_count=3, ignition_on=1,
                                    engine_on=0)
        self.assertEqual(st, w.OK)
        for code in (0, 0, 0):
            sim.run_plan(acts)
            st, _, acts, _ = flow.reply(code)
        self.assertEqual([h for _, h in sim.sent],
                         ["14ffffff", "31010f06", "19020c"])

    def test_clear_no_answer_never_retransmitted(self):
        flow = w.ClearFlow()
        flow.start(0x12, 1, 1, 0, 0, 1, snapshot_count=1,
                   confirm_named_count=1, ignition_on=1, engine_on=0)
        st, _, acts, _ = flow.reply(4)      # no answer
        self.assertEqual([a.data.hex() for a in acts], ["19020c"])

    def test_clear_session_fallback_restores(self):
        sim = w.SimECU()
        flow = w.ClearFlow()
        _, _, acts, _ = flow.start(0x13, 2, 1, 0, 0, 1, snapshot_count=2,
                                   confirm_named_count=2, ignition_on=1,
                                   engine_on=0)
        for code in (2, 0, 0, 0, 0):
            sim.run_plan(acts)
            _, _, acts, _ = flow.reply(code)
        sim.run_plan(acts)
        self.assertEqual([h for _, h in sim.sent],
                         ["14ffffff", "1003", "14ffffff", "31010f06",
                          "19020c", "1001"])

    def test_strobe_step_then_stop_handback_complete(self):
        sim = w.SimECU()
        st, acts = w.strobe_step(0xBF, 100, 50, 1, 0, 0, confirm=1, session_mask=0xBF, now_ms=0, pacer=w.FlmPacer())  # no dipped bit; paced FLM (D17-06)
        self.assertEqual(st, w.OK)
        sim.run_plan(acts)
        st, stop = w.strobe_stop(0xFF)
        sim.run_plan(stop)
        sent = [h for _, h in sim.sent]
        self.assertNotIn("2f450100fe00", sent)          # bulk FE never
        self.assertFalse(any(h.startswith("2f4501030d") or
                             h.startswith("2f4501030e") for h in sent))
        for out in ("10", "11", "20", "21"):
            self.assertIn(f"2f450100{out}00", sent)
        self.assertEqual(sent.count("31023000"), 2)
        self.assertEqual(sent[-3:], ["1001"] * 3)

    def test_strobe_gate_loss_emits_nothing_stop_still_works(self):
        st, acts = w.strobe_step(0xBF, 100, 50, -1, 0, 0, confirm=1, session_mask=0xBF)
        self.assertEqual((st, acts), (w.GATE, []))
        st, acts = w.strobe_stop(0xFF)
        self.assertEqual(st, w.OK)
        self.assertTrue(acts)

    def test_xdrive_busy_retry_then_readback(self):
        sim = w.SimECU()
        xd = w.XDrive()
        _, _, acts, _ = xd.start(0, 1, 1, 0, 0, 1, dsc_index=0x0F2850)
        for code, rb in [(1, -1), (1, -1), (0, -1), (-1, 0)]:
            sim.run_plan(acts)
            st, state, acts, _ = xd.reply(code, rb)
        self.assertEqual(state, 4)
        self.assertEqual([h for _, h in sim.sent],
                         ["2edbe100"] * 3 + ["22dbe1"])
        st, acts = xd.restore_plan()       # hand-back always available
        self.assertEqual([a.data.hex() for a in acts], ["2edbe101"])
        _, _, acts, _ = xd.reply(0, -1)    # reply -> read-back
        self.assertEqual([a.data.hex() for a in acts], ["22dbe1"])

    def test_flap_probe_resolves_s63_variant(self):
        # Upstream sequence: release 60FD positive only says
        # electric -> force v1 -> NRC13 -> force v2 (S63TU).
        st, acts = w.flap_actions(1, 0, 0, 1, 0, 0, 1)
        self.assertEqual(st, w.PROBE)
        self.assertEqual([a.data.hex() for a in acts],
                         ["2f60fd00"] * 2)
        nxt = w.flap_variant(w.FLAP_STAGE_RELEASE_60FD, 0)
        self.assertEqual(nxt, w.FLAP_NEXT_FORCE_V1)   # not variant 1
        st, stage, acts = w.flap_probe_actions(nxt, 1, 0, 1, 0, 0, 1)
        self.assertEqual([a.data.hex() for a in acts],
                         ["2f60fd0303e8"] * 2)
        nxt = w.flap_variant(stage, 1)                # NRC13
        self.assertEqual(nxt, w.FLAP_NEXT_FORCE_V2)
        st, stage, acts = w.flap_probe_actions(nxt, 1, 0, 1, 0, 0, 1)
        self.assertEqual([a.data.hex() for a in acts],
                         ["2f60fd031999ff"] * 2)
        self.assertEqual(w.flap_variant(stage, 0), 2)
        st, acts = w.flap_actions(0, 2, 2, -1, 9999, 9999, 0)
        self.assertEqual(st, w.OK)                  # hand-back ungated

    def test_service_reset_and_history(self):
        # Standalone plans refused; sequences required (fix3).
        st, acts = w.cbs_reset_plan(0x01, 6, 1, 0, 0, 1, 1)
        self.assertEqual((st, acts), (w.UNRESOLVED, []))
        rec = bytes([1, 1, 0x07, 0xE8, 0, 0, 0, 0, 0, 1]
                    + list(b"BMW\x00\x00\x00\x00") + [1, 1] + [1, 1, 0, 0, 0, 0, 0, 0])
        st, acts = w.history_plan(0, rec, 1, 0, 0, 1,
                                  backup_saved=1, preview=rec)
        self.assertEqual((st, acts), (w.UNRESOLVED, []))

    def test_da2e_uncalibrated_fails_closed(self):
        for b3 in range(4):
            for b4 in range(8):
                self.assertEqual(w.da2e_park(b3, b4, 0, 0, 0, 4, 0), -1)

    def test_alert_off_by_default(self):
        r = w.twin_boost(200000, 100000, 0, 0)
        self.assertEqual(r[4], 0)
        self.assertEqual(r[1], 100000)      # headline = lower bank

    def test_no_invented_scalings(self):
        self.assertEqual(w.sport_channel(0x5717, 5000), (0, 5000))
        self.assertEqual(w.sport_channel(0x4205, 12800), (1, 100000))


if __name__ == "__main__":
    unittest.main()
