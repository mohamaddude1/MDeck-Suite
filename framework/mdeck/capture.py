"""Phase 11 (Team 1 improvement): parked-car capture readiness for
the two witness sets that still block write trust on the maintainer's F90 --
DA2E Park encoding and CBS service state/version/twin mirroring.

PC-only validators, read plans and synthetic fixtures. Nothing here
connects to a car, sends a request, or invents a car value: every
fixture is labelled synthetic and built from an *upstream candidate
shape* (quoted below), never presented as the maintainer's car. A capture sheet
only becomes evidence when the parked session fills it; these
validators decide, mechanically, whether what came back can
calibrate a gate (DA2E) or offer a reset (CBS), and label everything
else PARTIAL/INVALID with the missing cell named.

Evidence base (read as text; upstream binaries never executed):
- CalgonDD mstrobe_worker.c parking_status(): DA2E reply must be
  exactly 5 bytes, reply[3]=0, reply[4]=6, then OBD speed 01 0D = 0.
- OwlDrive xdrive_g30.c stationary_parked(): speed 01 0D = 0 first,
  DA2E reply[3]=0 and reply[4] in {6 engine-off, 1 running}, or
  reply[4]=0 only with DME 22 5542 = 0x04 (its dev car measured
  P=00 00 R=01 01 N=02 02 D=03 03; 5542 P=04 R=02 N=01 D=05).
  The two rules conflict on reply[4]=1/0, so neither is adopted:
  capture P/R/N/D x engine running/off and calibrate per state
  (workers.da2e_calibration), exactly as docs/parked-session-pack.md
  Block 5 prescribes. 5542 is captured from BOTH DMEs (0x12 gate
  witness, 0x13 sidedness probe) and speed alongside every cell.
- CalgonDD cbs.h / mservice_worker.c: CBS list read 22 10 01 at
  cluster 0x60, engine 0x12, DSC 0x29 -> 62 10 01 + 12-byte items,
  no count byte; module family/version from 22 F150 index table
  (KOMB_G11 = CBS 6, DME8FF_R = CBS 6, DSC_G11 = CBS 6; unknown
  index = version 0 = read-only, reset never offered); items are
  displayed from the cluster list, reset poll reads owner-or-cluster;
  refusal reason 22 10 02 is read at the CLUSTER 0x60 and only when
  the cluster is CBS 6 (mservice_worker.c do_cbs_reset), never at
  the item owner. DME8FF_L (0x13) has no entry in the upstream
  family table, so twin-DME CBS mirroring is a capture question:
  the plan probes 0x13 read-only and the validator reports what was
  seen, it never assumes a mirror.
"""
import re

from . import workers

POSITIONS = ("P", "R", "N", "D")
ENGINE_STATES = ("running", "off")
ECU_EGS = 0x18
ECU_DME_R, ECU_DME_L = 0x12, 0x13
ECU_KOMBI, ECU_DSC = 0x60, 0x29
CBS_MODULES = (ECU_KOMBI, ECU_DME_R, ECU_DSC)   # upstream read set
CBS_TWIN_PROBE = ECU_DME_L                      # MDeck addition, read-only

# Capture tools emit lowercase as often as uppercase (Phase
# 14): case is not evidence, accept both.  Whitespace/0x
# prefixes stay refused -- ambiguous transcription.
_HEX = re.compile(r"([0-9A-Fa-f]{2})+\Z")


def _hex_bytes(text):
    if not isinstance(text, str) or not text or not _HEX.match(text) \
            or len(text) > 8192:
        return None
    return bytes.fromhex(text)


def _verdict(errors, partial_reasons, warnings, counts, extra=None,
             synthetic=None):
    """Synthetic sheets are labelled as such and are NEVER
    evidence (Phase 11 M9): label carries -SYNTHETIC, evidence
    is False, and calibrations/offerable items are dry-run only.
    Evidence requires a non-synthetic COMPLETE sheet."""
    base = "INVALID" if errors else \
        "PARTIAL" if partial_reasons else "COMPLETE"
    label = base + "-SYNTHETIC" if synthetic is True else base
    out = {"ok": not errors, "label": label, "errors": errors,
           "partial_reasons": partial_reasons, "warnings": warnings,
           "counts": counts, "synthetic": synthetic,
           "evidence": synthetic is False and base == "COMPLETE"
           and not errors}
    if extra:
        out.update(extra)
    return out


# ----------------------------------------------------------------------
# 1. DA2E Park capture: P/R/N/D x engine running/off
# ----------------------------------------------------------------------

def da2e_capture_plan():
    """Read-only request list for one capture cell (position x engine
    state), in send order. Speed first (both upstreams gate on it),
    then DA2E, then the 5542 selector witness on both banks.
    Collector-path reads only; the scan allowlist stays ident-only."""
    return [
        {"ecu": ECU_DME_R, "request": "010D",
         "why": "OBD speed witness, must read 0 parked"},
        {"ecu": ECU_EGS, "request": "22DA2E",
         "why": "selector/Park bytes reply[3]/reply[4] + length"},
        {"ecu": ECU_DME_R, "request": "225542",
         "why": "selector witness (gate bank 0x12)"},
        {"ecu": ECU_DME_L, "request": "225542",
         "why": "selector witness sidedness probe (0x13, "
                "record answered/refused/silent, never copy 0x12)"},
    ]


def parse_da2e_reply(reply):
    """Full UDS reply bytes -> (b3, b4, reply_len) or None.
    Positive 62 DA 2E + >=2 payload bytes only; a refusal/short/
    wrong-echo reply calibrates nothing."""
    if not isinstance(reply, (bytes, bytearray)):
        return None
    reply = bytes(reply)
    if len(reply) < 5 or reply[:3] != b"\x62\xda\x2e":
        return None
    return reply[3], reply[4], len(reply)


def parse_selector_reply(reply):
    """22 5542 reply -> selector byte or None (62 55 42 + >=1)."""
    if not isinstance(reply, (bytes, bytearray)):
        return None
    reply = bytes(reply)
    if len(reply) < 4 or reply[:3] != b"\x62\x55\x42":
        return None
    return reply[3]


def parse_speed_reply(reply):
    """01 0D reply -> km/h or None (41 0D + 1 byte)."""
    if not isinstance(reply, (bytes, bytearray)):
        return None
    reply = bytes(reply)
    if len(reply) < 3 or reply[:2] != b"\x41\x0d":
        return None
    return reply[2]


def synthetic_da2e_capture(shape="owl-dev"):
    """Dry-run fixture from an upstream candidate shape. SYNTHETIC:
    these are the shapes the two upstreams describe, not the maintainer's car.
    shape: calgon (00 06 both states), owl-dev (00 00 + witness),
    owl-running (00 01 running / 00 06 off), ambiguous (P == N),
    empty-trap (00 00 everywhere, witness never 04 in P)."""
    cells = {}
    for state in ENGINE_STATES:
        for pos in POSITIONS:
            if shape == "calgon":
                b3b4 = {"P": (0, 6), "R": (1, 1), "N": (2, 2),
                        "D": (3, 3)}[pos]
                sel = {"P": 4, "R": 2, "N": 1, "D": 5}[pos]
            elif shape == "owl-dev":
                b3b4 = {"P": (0, 0), "R": (1, 1), "N": (2, 2),
                        "D": (3, 3)}[pos]
                sel = {"P": 4, "R": 2, "N": 1, "D": 5}[pos]
            elif shape == "owl-running":
                b3b4 = {"P": (0, 1 if state == "running" else 6),
                        "R": (1, 1), "N": (2, 2), "D": (3, 3)}[pos]
                sel = {"P": 4, "R": 2, "N": 1, "D": 5}[pos]
            elif shape == "ambiguous":
                b3b4 = {"P": (0, 6), "R": (1, 1), "N": (0, 6),
                        "D": (3, 3)}[pos]
                sel = {"P": 4, "R": 2, "N": 1, "D": 5}[pos]
            elif shape == "empty-trap":
                b3b4 = (0, 0)
                sel = 0
            else:
                raise ValueError(f"unknown fixture shape {shape!r}")
            cells[f"{state}:{pos}"] = {
                "da2e_reply": (b"\x62\xda\x2e" + bytes(b3b4)).hex().upper(),
                "selector_0x12": (b"\x62\x55\x42" + bytes([sel])
                                  ).hex().upper(),
                "selector_0x13": None,
                "speed_reply": "410D00",
            }
    return {"format": "mdeck-da2e-capture", "version": 1,
            "synthetic": True, "shape": shape, "cells": cells}


def validate_da2e_capture(doc):
    """Validate a DA2E capture sheet and derive per-engine-state
    calibrations. COMPLETE only when BOTH engine states calibrate
    (Park distinguishable from R/N/D in each, 00 00 only with the
    5542 witness) and every cell carries a speed-0 witness.
    A single calibrating state is PARTIAL, never rounded up: the
    gate would have to know the engine state to use it, and the
    engine witness itself is still caller-asserted (no cited DID).
    Returns calibrations keyed by engine state for
    workers.da2e_park(); a state that does not calibrate maps to
    None and its gate stays fail-closed."""
    errors, partial, warnings = [], [], []
    if not isinstance(doc, dict):
        return _verdict(["capture is not an object"], [], [], {},
                        synthetic=None)
    if set(doc) - {"format", "version", "synthetic", "shape", "cells"}:
        errors.append("unknown top-level keys "
                      f"{sorted(set(doc) - {'format', 'version', 'synthetic', 'shape', 'cells'})}")
    if doc.get("format") != "mdeck-da2e-capture" \
            or type(doc.get("version")) is not int \
            or doc.get("version") != 1:
        errors.append("format/version is not mdeck-da2e-capture v1")
    if not isinstance(doc.get("synthetic"), bool):
        errors.append("synthetic flag must be a bool")
    cells = doc.get("cells")
    if not isinstance(cells, dict):
        errors.append("cells must be an object keyed 'state:position'")
        cells = {}
    want = {f"{s}:{p}" for s in ENGINE_STATES for p in POSITIONS}
    for key in sorted(set(cells) - want):
        errors.append(f"unknown cell {key!r}")
    calibrations, reply_lens = {}, set()
    for state in ENGINE_STATES:
        samples = {}
        for pos in POSITIONS:
            key = f"{state}:{pos}"
            cell = cells.get(key)
            if cell is None:
                partial.append(f"missing cell {key}")
                continue
            if not isinstance(cell, dict) or set(cell) - {
                    "da2e_reply", "selector_0x12", "selector_0x13",
                    "speed_reply"}:
                errors.append(f"{key}: malformed cell")
                continue
            da2e = parse_da2e_reply(_hex_bytes(cell.get("da2e_reply"))
                                    or b"")
            if da2e is None:
                partial.append(f"{key}: DA2E reply missing/refused/"
                               "short -- calibrates nothing")
                continue
            reply_lens.add(da2e[2])
            sel_r = parse_selector_reply(
                _hex_bytes(cell.get("selector_0x12")) or b"")
            if sel_r is None:
                partial.append(f"{key}: 5542 witness on 0x12 "
                               "missing/refused")
                sel_r = -1
            sel_l_raw = cell.get("selector_0x13")
            if sel_l_raw is not None:
                sel_l = parse_selector_reply(_hex_bytes(sel_l_raw) or b"")
                if sel_l is None:
                    warnings.append(f"{key}: 5542 on 0x13 recorded "
                                    "but unparseable/refused")
                elif sel_r >= 0 and sel_l != sel_r:
                    warnings.append(
                        f"{key}: 5542 differs by bank "
                        f"(0x12={sel_r:#04x} 0x13={sel_l:#04x}); "
                        "gate witness stays 0x12, sidedness is a "
                        "finding, never averaged")
            speed = parse_speed_reply(
                _hex_bytes(cell.get("speed_reply")) or b"")
            if speed is None:
                partial.append(f"{key}: speed witness missing/refused")
            elif speed != 0:
                errors.append(f"{key}: speed witness {speed} km/h "
                              "in a parked capture -- sheet cannot "
                              "be trusted as parked evidence")
            # Missing witness stays -1 unknown (Phase 14), never
            # fabricated as selector 0 for calibration.
            samples[pos] = (da2e[0], da2e[1], sel_r)
        cal = workers.da2e_calibration(samples) \
            if len(samples) == len(POSITIONS) else None
        calibrations[state] = cal
        if cal is None and len(samples) == len(POSITIONS):
            partial.append(
                f"{state}: Park not distinguishable from R/N/D "
                "(or 00 00 without witness) -- gate stays "
                "fail-closed in this engine state")
    if len(reply_lens) > 1:
        warnings.append(f"DA2E reply length varies {sorted(reply_lens)}; "
                        "length is part of the encoding evidence "
                        "(CalgonDD accepts exactly 5)")
    park = {s: (c[1], c[2]) for s, c in calibrations.items() if c}
    if len(park) == 2 and park["running"] != park["off"]:
        warnings.append(
            f"Park bytes differ by engine state {park}; the gate "
            "needs a proven engine-state witness before either "
            "calibration may be used, or must accept only the "
            "intersection (fail closed when state unknown)")
    counts = {"cells": len([k for k in cells if k in want]),
              "cells_want": len(want),
              "states_calibrated": len(park)}
    # Evidence-gated output (Phase 14): calibrations above are
    # the dry-run derivation (synthetic/partial included, labelled
    # as such); only evidence_calibrations may drive a gate, and
    # it is empty unless this sheet is non-synthetic COMPLETE.
    evidence = doc.get("synthetic") is False and not errors \
        and not partial
    return _verdict(errors, partial, warnings, counts,
                    {"calibrations": calibrations,
                     "evidence_calibrations":
                         calibrations if evidence else
                         {state: None for state in ENGINE_STATES}},
                    synthetic=doc.get("synthetic")
                    if isinstance(doc.get("synthetic"), bool) else None)


def da2e_park_calibrated(calibrations, engine_state, b3, b4, witness):
    """Gate decode from a validated capture. Unknown engine state
    with state-dependent Park bytes fails closed (-1) unless both
    states calibrated to identical bytes+witness rule."""
    if engine_state in ENGINE_STATES:
        cal = (calibrations or {}).get(engine_state)
        if not cal:
            return -1
        return workers.da2e_park(b3, b4, cal[0], cal[1], cal[2],
                                 witness, cal[3])
    cals = [(calibrations or {}).get(s) for s in ENGINE_STATES]
    if not all(cals) or cals[0] != cals[1]:
        return -1
    cal = cals[0]
    return workers.da2e_park(b3, b4, cal[0], cal[1], cal[2],
                             witness, cal[3])


# ----------------------------------------------------------------------
# 2. CBS capture: F150 family/version + 22 10 01 lists + twin probe
# ----------------------------------------------------------------------

# F90-relevant slice of CalgonDD cbs.h cbs_families[] (MIT, pinned
# e1c34a20): index -> (family, CBS version). Only the families this
# car's registry can produce; any other index is version-unknown
# here exactly as upstream (read-only, reset never offered).
CBS_FAMILIES_F90 = {
    0x0F2270: ("KOMB_G11", 6), 0x0F2280: ("KOMB_G11", 6),
    0x0F2360: ("KOMB_G11", 6), 0x0F24C0: ("KOMB_G11", 6),
    0x0F2540: ("KOMB_G11", 6),
    0x0F2422: ("DME8FF_R", 6), 0x0F2424: ("DME8FF_R", 6),
    0x0F2426: ("DME8FF_R", 6), 0x0F2429: ("DME8FF_R", 6),
    0x0F26B4: ("DME8FF_R", 6), 0x0F2428: ("DME8FF_R", 6),
    0x0F242A: ("DME8FF_R", 6), 0x0F242C: ("DME8FF_R", 6),
    0x0F242E: ("DME8FF_R", 6), 0x0F25A0: ("DME8FF_R", 6),
    0x0F25A2: ("DME8FF_R", 6), 0x0F26E0: ("DME8FF_R", 6),
    0x0F2100: ("DSC_G11", 6),
}
# Which family each captured module must resolve to on this car;
# 0x13 has no upstream family entry at all (DME8FF_L absent).
CBS_EXPECTED_FAMILY = {ECU_KOMBI: "KOMB_G11", ECU_DME_R: "DME8FF_R",
                       ECU_DSC: "DSC_G11", ECU_DME_L: None}


def cbs_capture_plan():
    """Read-only CBS capture requests, in order. F150 first (family/
    version gate), then the item list, per module; the 0x13 twin
    probe last. 22 10 02 is NOT in the capture plan: it is a
    post-refusal read at the cluster, CBS 6 only."""
    plan = []
    for ecu in CBS_MODULES + (CBS_TWIN_PROBE,):
        plan.append({"ecu": ecu, "request": "22F150",
                     "why": "family index -> CBS version "
                            "(unknown = read-only)"})
        plan.append({"ecu": ecu, "request": "221001",
                     "why": "CBS item list (12-byte items)"})
    return plan


def parse_f150_reply(reply):
    """62 F1 50 + 3 index bytes -> index int or None."""
    if not isinstance(reply, (bytes, bytearray)):
        return None
    reply = bytes(reply)
    if len(reply) < 6 or reply[:3] != b"\x62\xf1\x50":
        return None
    return (reply[3] << 16) | (reply[4] << 8) | reply[5]


def cbs_family_version(index):
    """(family, version) or (None, 0) when the index is not in the
    F90 slice -- version 0 means read-only, never guess 5/6."""
    return CBS_FAMILIES_F90.get(index, (None, 0))


def parse_cbs_list_reply(reply):
    """62 10 01 + 12-byte items -> (items, problems). Stricter than
    upstream cbs_parse (which silently ignores a ragged tail): a
    ragged tail or duplicate item id is capture-evidence damage and
    is reported, because a reset decision may rest on this list.
    items: {id: workers.cbs_parse_item tuple}."""
    if not isinstance(reply, (bytes, bytearray)):
        return {}, ["reply is not bytes"]
    reply = bytes(reply)
    if len(reply) < 3 or reply[:3] != b"\x62\x10\x01":
        return {}, ["not a positive 62 10 01 reply"]
    body = reply[3:]
    problems = []
    if len(body) % 12:
        problems.append(f"ragged tail: {len(body) % 12} byte(s) after "
                        f"{len(body) // 12} whole item(s) "
                        "(upstream ignores it; capture must not)")
    items = {}
    for off in range(0, len(body) - 11, 12):
        item = workers.cbs_parse_item(body[off:off + 12])
        if item[0] in items:
            problems.append(f"duplicate CBS item {item[0]:02X}")
        items[item[0]] = item
    if not items:
        problems.append("empty CBS item list")
    return items, problems


def _cbs_item_bytes(item_id, value=1000, unit=1, status=0, count=3,
                    avail=0x50, month=6, year=27):
    """Synthetic 12-byte CBS item (fixture construction only)."""
    return bytes([item_id, value >> 8, value & 0xFF,
                  (status << 4) | unit, count, avail, 0xFF,
                  month, year, 0xFF, 0, 0])


def synthetic_cbs_capture(twin="absent"):
    """Dry-run fixture. SYNTHETIC values, upstream shapes only.
    twin: absent (probe not attempted), refused (attempted, both
    reads NRC), silent (attempted, no reply recorded), mirrored
    (0x13 lists the same oil item), different (other values)."""
    def module(index, items):
        body = b"".join(items)
        return {"f150_reply": (b"\x62\xf1\x50"
                               + index.to_bytes(3, "big")).hex().upper(),
                "list_reply": (b"\x62\x10\x01" + body).hex().upper()}
    oil = _cbs_item_bytes(0x01, value=1500, unit=1)
    modules = {
        "0x60": module(0x0F2270, [oil, _cbs_item_bytes(0x02),
                                  _cbs_item_bytes(0x03, unit=2),
                                  _cbs_item_bytes(0x11, unit=2)]),
        "0x12": module(0x0F2422, [oil]),
        "0x29": module(0x0F2100, [_cbs_item_bytes(0x02),
                                  _cbs_item_bytes(0x06)]),
    }
    if twin == "mirrored":
        # 0x13 index deliberately outside the family table:
        # DME8FF_L has no upstream entry, version stays unknown.
        modules["0x13"] = module(0x0F2430, [oil])
    elif twin == "different":
        modules["0x13"] = module(0x0F2430,
                                 [_cbs_item_bytes(0x01, value=900)])
    elif twin == "refused":
        modules["0x13"] = {"attempted": True,
                           "f150_reply": "7F2231",
                           "list_reply": "7F2231"}
    elif twin == "silent":
        modules["0x13"] = {"attempted": True,
                           "f150_reply": None, "list_reply": None}
    elif twin != "absent":
        raise ValueError(f"unknown twin fixture {twin!r}")
    return {"format": "mdeck-cbs-capture", "version": 1,
            "synthetic": True, "modules": modules}


def _settled_nrc(reply):
    """True for a final 7F 22 xx refusal (xx != 0x78 pending):
    proof a read was attempted and refused (Phase 14)."""
    return isinstance(reply, (bytes, bytearray)) \
        and len(reply) == 3 and reply[0] == 0x7F \
        and reply[1] == 0x22 and reply[2] != 0x78


def validate_cbs_capture(doc):
    """Validate a CBS capture sheet. COMPLETE = cluster/engine/DSC
    F150 families resolve to the expected F90 families with a known
    CBS version, item lists parse clean, and the 0x13 twin probe
    was attempted (its outcome is reported, any outcome completes
    the *capture*; mirroring itself is never claimed from one read
    beyond 'seen in this capture'). offerable_items is the
    UI-offerable set (upstream cbs_print_items offers from the
    cluster list): offered set AND owner version 5/6 AND item
    present in the cluster list. An owner-listed item absent from
    the cluster list (e.g. rear pads in some captures) is not
    UI-offerable here even though the worker could be asked
    directly -- the capture reports it, the UI does not offer it. A claimed version in the sheet that disagrees with
    the F150 derivation is an error, not an override."""
    errors, partial, warnings = [], [], []
    if not isinstance(doc, dict):
        return _verdict(["capture is not an object"], [], [], {},
                        synthetic=None)
    if set(doc) - {"format", "version", "synthetic", "modules"}:
        errors.append("unknown top-level keys "
                      f"{sorted(set(doc) - {'format', 'version', 'synthetic', 'modules'})}")
    if doc.get("format") != "mdeck-cbs-capture" \
            or type(doc.get("version")) is not int \
            or doc.get("version") != 1:
        errors.append("format/version is not mdeck-cbs-capture v1")
    if not isinstance(doc.get("synthetic"), bool):
        errors.append("synthetic flag must be a bool")
    modules = doc.get("modules")
    if not isinstance(modules, dict):
        errors.append("modules must be an object keyed '0x60' etc.")
        modules = {}
    parsed = {}
    for ecu in CBS_MODULES + (CBS_TWIN_PROBE,):
        key = f"0x{ecu:02X}"
        entry = modules.get(key)
        if entry is None:
            partial.append(f"missing module {key} "
                           + ("(twin probe not attempted; mirroring "
                              "stays unverified)" if ecu == CBS_TWIN_PROBE
                              else "(required CBS module)"))
            continue
        if not isinstance(entry, dict) or set(entry) - {
                "f150_reply", "list_reply", "claimed_version",
                "attempted"}:
            errors.append(f"{key}: malformed module entry")
            continue
        if "attempted" in entry \
                and not isinstance(entry["attempted"], bool):
            errors.append(f"{key}: attempted must be a bool")
            continue
        # Twin probe attempted-but-refused/silent (Phase 14):
        # the capture question is answered ("0x13 does not serve
        # CBS reads in this capture"), so it completes the capture
        # exactly as the docstring always claimed.  Excuses only
        # null / settled-NRC replies; garbage stays damage, a
        # positive reply takes the normal parse path, and
        # required modules get no such excuse.
        if ecu == CBS_TWIN_PROBE:
            # Present-but-unparseable is garbage (b"!"), never
            # silence: only an explicit null is no-reply.
            raw = [None if entry.get(k) is None
                   else _hex_bytes(entry.get(k)) or b"!"
                   for k in ("f150_reply", "list_reply")]
            excused = all(r is None or _settled_nrc(r) for r in raw)
            attempted = entry.get("attempted") is True or \
                all(_settled_nrc(r) for r in raw)
            if attempted and excused:
                claimed = entry.get("claimed_version")
                if claimed not in (None, 0):
                    errors.append(
                        f"{key}: claimed_version {claimed!r} with "
                        "no F150 reply; claim refused")
                warnings.append(
                    f"{key}: twin probe attempted, refused/silent "
                    "in this capture -- mirroring not seen, reset "
                    "routes to 0x12 only")
                parsed[ecu] = {"index": None, "family": None,
                               "version": 0, "items": {},
                               "attempted": True}
                continue
        index = parse_f150_reply(_hex_bytes(entry.get("f150_reply"))
                                 or b"")
        family, version = (None, 0) if index is None \
            else cbs_family_version(index)
        if index is None:
            partial.append(f"{key}: F150 reply missing/refused -- "
                           "version unknown, read-only")
        elif family is None and ecu == CBS_TWIN_PROBE:
            # Expected: DME8FF_L has no upstream family entry.
            # The probe still answers the mirroring question;
            # version-unknown on 0x13 is a finding, not a gap.
            warnings.append(f"{key}: F150 index {index:06X} not "
                            "in the family table (DME8FF_L "
                            "absent upstream) -- 0x13 version "
                            "unknown, read-only")
        elif family is None:
            partial.append(f"{key}: F150 index {index:06X} not in "
                           "the F90 family table -- version "
                           "unknown, read-only (upstream rule)")
        elif CBS_EXPECTED_FAMILY[ecu] is not None \
                and family != CBS_EXPECTED_FAMILY[ecu]:
            errors.append(f"{key}: family {family} != expected "
                          f"{CBS_EXPECTED_FAMILY[ecu]} on this car")
        claimed = entry.get("claimed_version")
        if claimed is not None and claimed != version:
            errors.append(f"{key}: claimed_version {claimed!r} != "
                          f"F150-derived {version}; claim refused")
        items, problems = parse_cbs_list_reply(
            _hex_bytes(entry.get("list_reply")) or b"")
        for p in problems:
            (partial if ecu == CBS_TWIN_PROBE else errors).append(
                f"{key}: {p}")
        parsed[ecu] = {"index": index, "family": family,
                       "version": version, "items": items}
    for key in sorted(set(modules)
                      - {f"0x{e:02X}" for e in CBS_MODULES
                         + (CBS_TWIN_PROBE,)}):
        errors.append(f"unknown module {key!r}")

    offerable = []
    cluster = parsed.get(ECU_KOMBI, {})
    for item in workers.CBS_OFFERED:
        owner = workers.cbs_owner(item)
        owner_mod = parsed.get(owner, {})
        if owner_mod.get("version") in (5, 6) \
                and item in cluster.get("items", {}) \
                and (item in owner_mod.get("items", {})
                     or item in cluster.get("items", {})):
            offerable.append(item)
    twin = parsed.get(CBS_TWIN_PROBE)
    if twin is None:
        twin_verdict = "not-probed"
    elif twin.get("attempted") and not twin["items"]:
        twin_verdict = "refused-or-silent-on-0x13-in-this-capture"
    elif 0x01 not in twin["items"]:
        twin_verdict = "no-oil-item-on-0x13-in-this-capture"
    elif twin["items"][0x01] == parsed.get(ECU_DME_R, {}) \
            .get("items", {}).get(0x01):
        twin_verdict = "oil-item-identical-on-0x13-in-this-capture"
        warnings.append("0x13 oil item identical in this capture; "
                        "one read does not prove mirroring -- "
                        "reset still routes to 0x12 only")
    else:
        twin_verdict = "oil-item-differs-on-0x13-in-this-capture"
        warnings.append("0x13 lists a different oil item; twin CBS "
                        "is NOT a mirror -- reset routes to 0x12 "
                        "only and 0x13 state is its own finding")
    counts = {"modules": len(parsed),
              "modules_want": len(CBS_MODULES) + 1,
              "offerable_items": len(offerable)}
    # Evidence-gated output (Phase 14): offerable_items is the
    # dry-run derivation; only evidence_offerable_items may be
    # offered by a UI, empty unless non-synthetic COMPLETE.
    evidence = doc.get("synthetic") is False and not errors \
        and not partial
    return _verdict(errors, partial, warnings, counts,
                    {"modules_parsed": {
                        f"0x{e:02X}": {"family": m["family"],
                                       "version": m["version"],
                                       "items": sorted(m["items"])}
                        for e, m in parsed.items()},
                     "offerable_items": offerable,
                     "evidence_offerable_items":
                         offerable if evidence else [],
                     "twin_verdict": twin_verdict,
                     "cluster_version": cluster.get("version", 0)},
                    synthetic=doc.get("synthetic")
                    if isinstance(doc.get("synthetic"), bool) else None)


def capture_readiness():
    """One-screen summary of what the parked session must bring
    back for DA2E + CBS, and what each outcome unlocks. No values."""
    return {
        "da2e_cells_want": len(ENGINE_STATES) * len(POSITIONS),
        "da2e_plan_per_cell": da2e_capture_plan(),
        "cbs_plan": cbs_capture_plan(),
        "unlocks": {
            "da2e_both_states_calibrate":
                "Park gate may use per-state calibration once an "
                "engine-state witness is proven; until then only "
                "identical-bytes calibrations decode state-unknown",
            "cbs_complete":
                "reset offered per evidence_offerable_items with "
                "F150-derived version; refusal reason readable at cluster if "
                "CBS 6; twin verdict recorded, reset stays 0x12",
            "partial":
                "gates stay fail-closed / resets stay unoffered for "
                "the named missing cells; partial is valid evidence",
        },
    }
