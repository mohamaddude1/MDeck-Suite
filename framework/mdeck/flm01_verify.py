"""Phase 13: mechanical verification of the car-proven FLM01 map.

PC/mock only; sends nothing, touches no car. The map was proven
on the maintainer's F90 parked 2026-12-14 (map tier only -- not the whole
MStrobe app, not on-HU execution), symmetric on FLM01_L 0x43 /
FLM01_R 0x44:

    DRL/ring CH1+CH10, low CH2+CH3+CH9, high CH5+CH7,
    cornering CH6, side marker CH4, CH8/CH11/CH12 nothing,
    NO front-indicator channel (mirror-repeater/BDC route).

This module re-derives that claim from every layer that encodes
it, so a future edit to any one layer fails loudly instead of
drifting: workers.FLM01_CHANNELS + element/channel/composed/
whole-side frames on both ECUs, the native C FLM_EL_CH table
(parsed from framework/native/src/mdeck_workers.c), the native
header comment, and f90logic's mirror/virtual/timed routing
(front indicator = mirror held 0x10/0x11 only; BDC held
0x0D/0x0E virtual, timed 0x06/0x07 forbidden, never emitted).
Low beam is mapped but never switched on by MStrobe
(lamp_allowed, dipped rule): low/none channels are forced 0 in
every composed frame and refused on individually.

Upstream cross-check for pacing: CalgonDD MSTROBE_PATTERNS.md
says steps much shorter than about 250 ms are untested because
each lamp is addressed in turn -- the same order as the host
250 ms/side pacing bound (a host bound, not a car fact; the maintainer
saw occasional FLM timeouts toggling fast, 2026-12-14).
"""
import re
from pathlib import Path

from . import f90logic, workers

FRAMEWORK_ROOT = Path(__file__).resolve().parents[1]

# The car-proven map, stated once here as the expectation every
# other layer is checked against (CHn = nth (32 <pwm>) pair).
EXPECTED_CHANNELS = {
    "drl": (1, 10),
    "low": (2, 3, 9),
    "high": (5, 7),
    "cornering": (6,),
    "side_marker": (4,),
    "none": (8, 11, 12),
}
EXPECTED_ON_ELEMENTS = ("drl", "high", "cornering", "side_marker")
ECUS = (workers.ECU_FLM_L, workers.ECU_FLM_R)  # 0x43, 0x44
FRAME_HEAD = bytes([0x31, 0x01, 0x30, 0x00])


def _levels(frame_data):
    """12 PWM levels out of a 28-byte routine frame, or None."""
    if len(frame_data) != 28 or frame_data[:4] != FRAME_HEAD:
        return None
    if frame_data[4::2] != b"\x32" * 12:
        return None
    return list(frame_data[5::2])


def _expected_levels(element, pwm):
    levels = [0] * 12
    for ch in EXPECTED_CHANNELS[element]:
        levels[ch - 1] = pwm
    return levels


def parse_native_table(c_text):
    """FLM_EL_CH[7][4] from mdeck_workers.c -> {element: tuple}
    in FLM01_ELEMENT_CODES order, indicator row included."""
    m = re.search(r"FLM_EL_CH\[7\]\[4\]\s*=\s*\{(.*?)\};",
                  c_text, re.S)
    if not m:
        return None
    rows = re.findall(r"\{([0-9,\s]+)\}", m.group(1))
    if len(rows) != 7:
        return None
    by_code = {code: name for name, code in
               workers.FLM01_ELEMENT_CODES.items()}
    table = {}
    for code, row in enumerate(rows):
        chans = tuple(int(x) for x in row.split(",")
                      if x.strip() and int(x) != 0)
        table[by_code[code]] = chans
    return table


def verify_flm01(framework_root=None):
    """Returns {ok, checks:[{id,status,detail}], map, ecus}.
    Every check is computed from the live code, never re-typed
    results; a missing native tree reports FAIL, not a pass."""
    root = Path(framework_root) if framework_root \
        else FRAMEWORK_ROOT
    checks = []

    def check(cid, ok, detail):
        checks.append({"id": cid,
                       "status": "pass" if ok else "FAIL",
                       "detail": detail})
        return ok

    # F01: canonical Python map is exactly the car-proven map,
    # a partition of CH1..CH12, with no indicator entry.
    flat = [ch for chs in workers.FLM01_CHANNELS.values()
            for ch in chs]
    check("F01", workers.FLM01_CHANNELS == EXPECTED_CHANNELS
          and sorted(flat) == list(range(1, 13))
          and "indicator" not in workers.FLM01_CHANNELS
          and workers.FLM01_ON_ELEMENTS == EXPECTED_ON_ELEMENTS,
          f"workers.FLM01_CHANNELS={workers.FLM01_CHANNELS} "
          f"partition CH1..12, no indicator channel, "
          f"ON={workers.FLM01_ON_ELEMENTS}")

    # F02: element frames, both ECUs byte-identical (symmetry),
    # exact levels per element; low/none/indicator refused on.
    ok, detail = True, []
    for element in EXPECTED_ON_ELEMENTS:
        frames = []
        for ecu in ECUS:
            act = workers.flm_element_action(ecu, element, 100)
            frames.append(act.data)
            if act.ecu != ecu or _levels(act.data) != \
                    _expected_levels(element, 100):
                ok = False
                detail.append(f"{element}@0x{ecu:02X} levels "
                              f"{_levels(act.data)}")
        if frames[0] != frames[1]:
            ok = False
            detail.append(f"{element} L/R frames differ")
    for element in ("low", "none", "indicator"):
        for ecu in ECUS:
            try:
                workers.flm_element_action(ecu, element, 100)
                ok = False
                detail.append(f"{element}@0x{ecu:02X} not refused")
            except ValueError:
                pass
    check("F02", ok, "element frames exact + symmetric "
          "0x43/0x44; low/none/indicator refused on"
          + ("" if ok else f"; {detail}"))

    # F03: every single channel, both ECUs: ON channels light
    # exactly themselves; low CH2/3/9 and none CH8/11/12 refuse.
    ok, detail = True, []
    on_channels = {ch for el in EXPECTED_ON_ELEMENTS
                   for ch in EXPECTED_CHANNELS[el]}
    for ch in range(1, 13):
        for ecu in ECUS:
            if ch in on_channels:
                act = workers.flm_channel_action(ecu, ch, 77)
                want = [0] * 12
                want[ch - 1] = 77
                if _levels(act.data) != want:
                    ok = False
                    detail.append(f"CH{ch}@0x{ecu:02X}")
            else:
                try:
                    workers.flm_channel_action(ecu, ch, 77)
                    ok = False
                    detail.append(f"CH{ch}@0x{ecu:02X} not refused")
                except ValueError:
                    pass
    check("F03", ok, f"channel frames exact both sides; ON "
          f"channels {sorted(on_channels)}, refused-on "
          f"{sorted(set(range(1, 13)) - on_channels)} "
          f"(low 2/3/9 + none 8/11/12)"
          + ("" if ok else f"; {detail}"))

    # F04: composed + whole-side frames force low/none to 0
    # whatever the caller stored; whole-side = ON elements only.
    levels = [100] * 12
    composed = [workers.flm_composed_action(ecu, levels)
                for ecu in ECUS]
    want = [0 if ch in EXPECTED_CHANNELS["low"]
            + EXPECTED_CHANNELS["none"] else 100
            for ch in range(1, 13)]
    whole = [workers.flm_frame_action(ecu, 100) for ecu in ECUS]
    check("F04", all(_levels(a.data) == want for a in composed)
          and all(_levels(a.data) == want for a in whole)
          and composed[0].data == composed[1].data
          and whole[0].data == whole[1].data,
          f"composed/whole-side levels {want} (low/none "
          f"forced 0), symmetric")

    # F05: native C table + header comment agree with the map,
    # indicator row empty in C too.
    c_text = ""
    h_text = ""
    try:
        c_text = (root / "native/src/mdeck_workers.c").read_text(
            errors="replace")
        h_text = (root / "native/include/mdeck_workers.h") \
            .read_text(errors="replace")
    except OSError:
        pass
    table = parse_native_table(c_text)
    want_table = dict(EXPECTED_CHANNELS, indicator=())
    header_ok = all(s in h_text for s in (
        "DRL/ring CH1+10", "low CH2+3+9", "high CH5+7",
        "cornering CH6", "side marker CH4", "nothing CH8+11+12",
        "NO front-indicator"))
    check("F05", table == want_table and header_ok,
          f"native FLM_EL_CH={table} indicator row empty; "
          f"header map comment present={header_ok}")

    # F06: f90logic routing -- front indicator is mirror-only
    # both sides, virtual/timed traps named and never allowed.
    ok = (f90logic.MIRROR_HELD == {"left": 0x10, "right": 0x11}
          and set(f90logic.VIRTUAL_HELD) == {0x0D, 0x0E}
          and {0x06, 0x07} <= set(f90logic.TIMED_FORBIDDEN)
          and not ({0x0D, 0x0E}
                   & set(f90logic.ALLOWED_HELD_ON))
          and f90logic.FLM_LEFT == 0x43
          and f90logic.FLM_RIGHT == 0x44)
    check("F06", ok,
          f"mirror held {f90logic.MIRROR_HELD}, virtual "
          f"{sorted(f90logic.VIRTUAL_HELD)}, timed-forbidden "
          f"06/07, FLM 0x43/0x44")

    # F07: pacing bounds are the stated host bounds (250 ms
    # toggle, 1000 ms timeout cooldown), hand-back exempt --
    # exercised, not just read.
    pacer = workers.FlmPacer()
    seq = [pacer.check(0x43, 0)[0]]
    pacer.record(0x43, 0)
    seq.append(pacer.check(0x43, 100)[0])       # too fast
    seq.append(pacer.check(0x44, 100)[0])       # other side ok
    seq.append(pacer.check(0x43, 250)[0])       # interval met
    seq.append(pacer.check(0x43, 100, handback=True)[0])
    check("F07", workers.FLM_MIN_TOGGLE_MS == 250
          and workers.FLM_TIMEOUT_COOLDOWN_MS == 1000
          and seq == [True, False, True, True, True],
          f"pacing 250ms/side + 1000ms cooldown, sequence "
          f"{seq}, hand-back exempt")

    return {
        "ok": all(c["status"] == "pass" for c in checks),
        "tier": "map car-proven 2026-12-14 (symmetric "
                "0x43/0x44); upstream MStrobe + renumbered "
                "set car-proven 0/11, MDeck-native QNX 0/15",
        "map": {k: list(v) for k, v in EXPECTED_CHANNELS.items()},
        "ecus": [hex(e) for e in ECUS],
        "checks": checks,
    }
