"""Write-capable payload sequences (Phase 9, the maintainer direction 2026-12-14).

"Build, don't go read-only for now. You have workable fittings /
GitHubs."  This module builds the write sequences for the merged
suite -- fault clear, MStrobe, exhaust flap, xDrive, accent/tools,
service (CBS) reset, launch arm, tune-slot map switch -- as gated
state machines emitting Action intents, exercised end-to-end against
a simulated write transport.  Nothing here connects to a car; the
read-only scan path (scan.py) still cannot send any of these bytes.
MDeck-native code here is host logic only: not staged, not
car-proven.  The canonical upstream-payload bundles (9.3.9-rc1
slim/full, unsigned) are a separate installable-candidate tier;
nothing in this module transfers car proof to them or vice versa.

Tiers, stated per feature in FEATURES and never blurred:
  built+mock-tested  sequence built from upstream evidence, simulated
                     tests pass on this PC.  NOT car-proven.
  placeholder plan   HU-local/vendor plan only, sendable=False, no
  only               file/diagnostic worker exists (263 launch,
                     266 accent, 270 RoadJet; 272 tune until
                     captured vendor+twin evidence).  Mock-tested
                     interlocks do not make these actuate.
  ABSENT/reserved    273 Updates absent, 274 launcher reserved:
                     no feature built.
  car-proven         only where the maintainer's own car already proved the
                     fitting (MLights core BDC/FLM01, Dec 13) -- the
                     MDeck packaging of it is still mock-tested only.
No feature in this module is claimed car-proven as MDeck code.

Interlocks are designed features, not exclusions: explicit confirm
naming the target, fresh Park + speed-0 witness (VehicleGate) before
every write step, speed cutoffs where the feature is driving-adjacent,
single-owner rules (one flap owner, one accent owner, one tune
vendor), read-back after every persistent change, and hand-back /
restore ALWAYS: on stop, step-aside, gate loss, timeout, NRC, or
exception in the runner.  A possibly-delivered write is never
retransmitted blindly (fault clear, CBS, tune map); idempotent
hand-backs (flap auto, AWD restore, strobe per-output) are retried
bounded and reported honestly if unconfirmed.

Upstream evidence (repos/ clones, MIT cores; bytes cited, code not
copied):
- Exhaust flap: CalgonDD collector.c flap() variant table +
  force/NRC probe resolution (release 60FD electric-vs-regulated,
  force v1, NRC 0x13 -> v2 S63TU duty x655.36+hold, NRC 22/31 ->
  v3 611E, vacuum 60C1 last).  The OwlDrive/BM3 03 14 FE bytes are
  NOT used on this S63 car (audit D-H2).  Canonical bytes/probe in
  workers.py; this module is the adapter (D-H1).  BOTH DMEs
  always, confirm+park, re-send 1 s while page open, hand-back
  always (auto never blocked by owner/gate).
- xDrive 2E DBE1: OwlDrive src/xdrive_g30.c (DSC 0x29, capability
  read 22 DBE1, Park+stationary two-witness, NRC 0x21 retry x6,
  read-back poll, auto-restore AWD next ignition).  F90 DSC_G11
  mechanism UNVERIFIED (dev car G30 non-M) -- sequence built,
  capability read gates it, tier mock-tested only.
- CBS reset: CalgonDD native/src/cbs.h:146-178 (owners, offered set,
  15-byte 2E 10 01 reset, no-change month/year, reset-took rule).
- Fault clear: DME-only default (0x12/0x13 separately, upstream
  owner choice), snapshot + confirm naming codes + Park/speed0 +
  ignition-on + engine-off, full canonical sequence in
  workers.ClearFlow (NRC21 retry-once, session escalation, info
  erase, session restore, mandatory re-read).  Non-DME clear is
  refused; clear-all refused by construction.
- MStrobe: f90logic.StrobeGate (Park+speed-0 per step, per-output
  hand-back, STOP always).  MLights core car-proven Dec 13 on the maintainer's
  F90; MDeck gate packaging mock-tested.
- Accent: guardrails.AccentRevertGuard (factory backup first,
  probation before first write, 3-failed-boots auto-restore).
- Tune slot: CalgonDD BM3/MGFlasher/MHDLive patterns (tune question
  before any send, exactly one vendor, confirm -> send once ->
  read-back, flap ownership interlock).  Vendor wire bytes are
  profile data supplied at identification; the sequence refuses to
  invent them (no trial sends to see what sticks).
- Launch: MLaunch/LaunchDeck timer; arm is a settings/state write,
  parked confirm to arm, no tap-arm while moving, disarm hand-back.
Licence exclusions unchanged: AirPlay GPL receiver separate /
notice-only (271).  NBT-AAD via NBTApps is foreign, detection-
only: MDeck never installs/updates/removes/renumbers it, HSFZ-
only diagnostics when detected, no second Android Auto path,
no HUD/cluster sender conflict.
"""
import hashlib
import json

from . import f90logic, guardrails, registry, workers
from .f90logic import Action, ClearFlow, StrobeGate, VehicleGate

DME_RIGHT, DME_LEFT, DSC, KOMBI = 0x12, 0x13, 0x29, 0x60
GATE_MAX_AGE_S = 2.0

# connector -> write features.  Tiers are per-feature honest
# (Phase 13 D-M7): placeholder-only and ABSENT/reserved entries
# say so; car_proven is False for MDeck code throughout
# (MLights fittings car-proven Dec 13 are noted, not transferred).
FEATURES = (
    {"connector": 260, "app": "MDeckGauges", "feature": "twin-bank-gauges",
     "tier": "built+mock-tested (4205/586F upstream ranges; "
             "586F signedness UNVERIFIED on this F90)",
     "car_proven": False,
     "interlocks": ["twin banks separate, gauge delta",
                    "sentinel/range rejection"],
     "handback": "read-only"},
    {"connector": 261, "app": "MDeckShift", "feature": "shift-lamp",
     "tier": "built+mock-tested", "car_proven": False,
     "interlocks": ["read-only"], "handback": "read-only"},
    {"connector": 262, "app": "MDeckWarmup", "feature": "warm-up",
     "tier": "built+mock-tested", "car_proven": False,
     "interlocks": ["read-only while open"], "handback": "read-only"},
    {"connector": 263, "app": "MDeckLaunch", "feature": "launch-arm",
     "tier": "placeholder plan only (mock-tested interlocks; "
             "HU-local settings plan, sendable=False, no file "
             "worker)", "car_proven": False,
     "interlocks": ["parked confirm to arm", "no arm while moving",
                    "disarm hand-back on step-aside"],
     "handback": "disarm + restore previous launch settings"},
    {"connector": 264, "app": "MDeckCodes", "feature": "fault-clear",
     "tier": "built+mock-tested", "car_proven": False,
     "interlocks": ["DME-only 0x12/0x13 separately, clear-all refused",
                    "fresh snapshot", "confirm naming ECU + codes",
                    "park+speed0+ignition on+engine off",
                    "single-send, never retransmit"],
     "handback": "mandatory re-read; outcome labelled, never assumed"},
    {"connector": 264, "app": "MDeckCodes", "feature": "exhaust-flap",
     "tier": "built+mock-tested", "car_proven": False,
     "interlocks": ["confirm + park + speed 0", "both DMEs 0x12/0x13",
                    "one flap owner (Codes xor Tune)",
                    "re-send 1 s while page open only"],
     "handback": "release correct identifier (unknown: 60FD+611E+60C1) "
                 "to both DMEs on exit/step-aside/gate loss, "
                 "always available, unconfirmed reported"},
    {"connector": 265, "app": "MDeckStrobe", "feature": "mstrobe",
     "tier": "built+mock-tested (MLights core fittings car-proven "
             "2026-12-13 and FLM01 channel map car-proven "
             "2026-12-14 -- map tier only; MDeck packaging/app "
             "not car-proven)",
     "car_proven": False,
     "interlocks": ["park+speed0 fresh before start and every step",
                    "STOP always allowed", "no auto-resume"],
     "handback": "per-output hand-back, timed end, FLM stop, "
                 "session default; bulk FE never sent"},
    {"connector": 266, "app": "MDeckTools", "feature": "accent-tools",
     "tier": "placeholder plan only (mock-tested interlocks; "
             "HU-local file plan, sendable=False, no file "
             "worker)", "car_proven": False,
     "interlocks": ["sole accent owner", "factory backup verified "
                    "before first write", "probation armed first",
                    "restart iDrive parked + confirm only"],
     "handback": "factory accent restore manual + 3-failed-boots "
                 "auto-revert"},
    {"connector": 267, "app": "MDeckService", "feature": "cbs-reset",
     "tier": "built+mock-tested", "car_proven": False,
     "interlocks": ["one item at a time", "offered set only",
                    "F150 family/version evidence, F90 CBS 6 pinned",
                    "all-module reads (cluster+DME+DSC listed/F90) "
                    "+ poll-module fallback",
                    "confirm naming item", "park+speed0",
                    "reset to BMW default only, no date built"],
     "handback": "re-read reset-took check; unchanged reported, "
                 "never retransmitted blindly"},
    {"connector": 267, "app": "MDeckService",
     "feature": "service-history",
     "tier": "built+mock-tested (copy/marker/lease/rewrite "
             "sequence; no standalone erase/add)",
     "car_proven": False,
     "interlocks": ["exact copy + marker + lease evidence",
                    "file verified after every step",
                    "delete mine-only", "confirm naming operation"],
     "handback": "restore old history on failure; "
                 "needs-restore <copy> if restore fails"},
    {"connector": 268, "app": "MDeckSaveDiag",
     "feature": "save-diagnostics",
     "tier": "built+mock-tested (3 MiB cap, 100 MiB floor, "
             "keep 5, sanity-bound count)",
     "car_proven": False,
     "interlocks": ["snapshot caps"], "handback": "read-only snapshot"},
    {"connector": 269, "app": "MDeckSport", "feature": "sport-gauges",
     "tier": "built+mock-tested (A155 split scaling UNVERIFIED)",
     "car_proven": False,
     "interlocks": ["unverified scalings labelled"],
     "handback": "read-only"},
    {"connector": 269, "app": "MDeckSport", "feature": "xdrive",
     "tier": "built+mock-tested (DSC_G11 F90 mechanism unverified)",
     "car_proven": False,
     "interlocks": ["capability read 22 DBE1 first",
                    "confirm + park + speed 0 two-witness",
                    "NRC 0x21 bounded retry", "read-back poll"],
     "handback": "2E DBE1 01 AWD restore on demand; car auto-"
                 "restores AWD next ignition cycle"},
    {"connector": 270, "app": "MDeckRoadJet", "feature": "roadjet",
     "tier": "placeholder plan only (mock-tested allocation; "
             "no sendable write sequence in writeops)",
     "car_proven": False,
     "interlocks": ["no write sequence built"],
     "handback": "n/a (no write sequence)"},
    {"connector": 272, "app": "MDeckTune", "feature": "tune-slot",
     "tier": "placeholder plan only until captured vendor + "
             "twin evidence (mock-tested; MHD never sendable, "
             "BM3/MGF twin send UNVERIFIED; no trial sends)",
     "car_proven": False,
     "interlocks": ["tune question before any send",
                    "exactly one vendor profile",
                    "confirm -> send once -> read-back",
                    "parked for map changes",
                    "flap ownership xor Codes"],
     "handback": "restore previous map slot on demand/failure; "
                 "mismatch reported unconfirmed"},
    {"connector": 273, "app": "MDeckUpdates",
     "feature": "signed-update-stage",
     "tier": "ABSENT: connector 273 not in bundles, bundles "
             "unsigned, anti-downgrade unwired (design only: "
             "docs/signed-updates.md)",
     "car_proven": False,
     "interlocks": ["signature verify before staging",
                    "parked + confirm to install",
                    "previous bundle kept"],
     "handback": "rollback to previous bundle, journal recovery"},
    {"connector": 274, "app": "MDeckLauncher",
     "feature": "launcher-shell",
     "tier": "ABSENT/reserved: phase-2 single-launcher shell, "
             "no feature built",
     "car_proven": False,
     "interlocks": ["reserved connector, nothing staged by "
                    "writeops"],
     "handback": "n/a (reserved)"},
)


def feature_manifest():
    """JSON-serialisable write-feature manifest for bundle staging."""
    return {"format": 2, "phase": 12,
            "policy": "write-capable host logic built + mock-tested "
                      "where a sendable sequence exists; "
                      "placeholder-only/absent tiers stated per "
                      "feature; "
                      "car-proven only where stated; MDeck-native "
                      "QNX payload 0/15, renumbered set car-proven "
                      "0/11; 273 absent, bundles unsigned",
            "features": [dict(f, interlocks=list(f["interlocks"]))
                         for f in FEATURES],
            "excluded": [
                {"connector": 271, "app": "MDeckAirplay",
                 "reason": "GPL-3 receiver separate program, "
                           "notice-only in bundle"},
                {"connector": None, "app": "NBT-AAD",
                 "reason": "foreign via NBTApps, detection-only; "
                           "MDeck never installs/updates/removes/"
                           "renumbers it; HSFZ-only diagnostics, "
                           "no second Android Auto path, no "
                           "HUD/cluster sender"}]}


def feature_manifest_text():
    return (json.dumps(feature_manifest(), indent=1, sort_keys=True)
            + "\n")


def _gate_ok(gate, now):
    if gate is None or not hasattr(gate, "parked_speed0"):
        return False, "vehicle gate witness missing; fail closed"
    return gate.parked_speed0(now, GATE_MAX_AGE_S)


class SimWriteTransport:
    """Simulated ECU side for write sequences.  Scripted replies per
    (ecu, request-prefix); default positive ack = request SID + 0x40
    with DID echo.  Records every send for assertions.  This is the
    mock the sequences are proven against -- not a car."""

    def __init__(self, script=None):
        # script: {(ecu, bytes_prefix): [reply|None|('nrc', code), ...]}
        self.script = {k: list(v) for k, v in (script or {}).items()}
        self.sent = []          # [(ecu, bytes)] in order
        self.state = {}         # (ecu, did) -> bytes, for read-back

    def exchange(self, ecu, payload):
        payload = bytes(payload)
        self.sent.append((ecu, payload))
        for (e, prefix), replies in self.script.items():
            if e == ecu and payload.startswith(prefix) and replies:
                r = replies.pop(0)
                if r is None:
                    return None              # timeout / ambiguous
                if isinstance(r, tuple) and r and r[0] == "nrc":
                    return bytes([0x7F, payload[0], r[1]])
                return bytes(r)
        if payload[:1] == b"\x22" and len(payload) >= 3:
            did = (payload[1] << 8) | payload[2]
            if (ecu, did) in self.state:
                return b"\x62" + payload[1:3] + self.state[(ecu, did)]
            return bytes([0x7F, 0x22, 0x31])
        if payload[:1] == b"\x2e" and len(payload) >= 3:
            did = (payload[1] << 8) | payload[2]
            self.state[(ecu, did)] = payload[3:]
            return b"\x6e" + payload[1:3]
        if payload[:1] == b"\x2f" and len(payload) >= 3:
            return b"\x6f" + payload[1:3]
        if payload[:1] == b"\x14":
            return b"\x54"
        if payload[:1] in (b"\x10", b"\x31", b"\x3e"):
            return bytes([payload[0] + 0x40]) + payload[1:2]
        return bytes([0x7F, payload[0], 0x11])


def _is_nrc(reply, sid=None):
    return (isinstance(reply, (bytes, bytearray)) and len(reply) >= 3
            and reply[0] == 0x7F and (sid is None or reply[1] == sid))


class ExhaustFlap:
    """Twin-DME exhaust flap (264) adapter over canonical workers.

    Upstream order (collector.c flap_send): 0x12 first; 0x13 is
    sent only after 0x12 answers positive or with a final NRC --
    never after no-answer/pending/malformed.  Variant/result is
    judged on 0x12; twin confirmation additionally requires the
    0x13 outcome.  Replies are parsed bytes (per-bank NRC class),
    not caller booleans.  Hand-back is a reply-conditional
    identifier chain, always available, never gated.  Vacuum
    "variant 4" is an MDeck label for upstream's separate vacuum
    path, UNVERIFIED on S63."""

    RESEND_S = 1.0
    _MODE_NUM = {"open": 1, "closed": 2}
    _FORCE_STAGE = {1: workers.FLAP_STAGE_FORCE_V1,
                    2: workers.FLAP_STAGE_FORCE_V2,
                    3: workers.FLAP_STAGE_FORCE_V3,
                    4: workers.FLAP_STAGE_FORCE_V4}

    def __init__(self, owner="codes", variant=None):
        if owner not in ("codes", "tune"):
            raise ValueError("flap owner must be codes or tune")
        if variant is not None and variant not in (1, 2, 3, 4):
            raise ValueError("flap variant must be 1-4 or None (probe)")
        self.owner = owner
        self.variant = variant
        self._confirmed_mode = "auto"
        self.pending_mode = None
        self._stage = None
        self._conditional_second = None   # workers.Action for 0x13
        self._primary_payload = None
        self._await_second = False
        self._primary_class = None
        self._bank_results = {}           # ecu -> reply class
        self._handback_queue = []         # [(identifier, ecu, payload)]
        self._handback_primary_class = None
        self.pending_handback = []
        # Phase 13 D-M1: per-bank, per-identifier hand-back
        # outcomes accumulated across the WHOLE chain.
        self._hb_outcomes = {DME_RIGHT: {}, DME_LEFT: {}}
        self.log = []

    @property
    def mode(self):
        return self._confirmed_mode

    @property
    def held(self):
        return self._confirmed_mode != "auto" \
            or self.pending_mode is not None

    @property
    def unresolved(self):
        return self.pending_mode is not None \
            or bool(self.pending_handback)

    def _wrap(self, a, kind="exhaust-flap", note=""):
        return Action(kind, a.ecu, a.data, note,
                      handback=a.handback, unverified=a.unverified,
                      confirm_target=a.confirm_target)

    def _emit_primary(self, acts, kind="exhaust-flap", note=""):
        """Canonical pair -> emit 0x12 only, hold 0x13 conditional."""
        primary = acts[0]
        self._conditional_second = acts[1] if len(acts) > 1 else None
        self._primary_payload = primary.data
        self._await_second = False
        self._primary_class = None
        return [self._wrap(primary, kind, note)]

    def set_mode(self, mode, gate, now, confirm=False, other_owner=None):
        if mode not in ("auto", "open", "closed"):
            return False, f"bad flap mode {mode!r}", []
        if mode == "auto":
            return True, "flap auto hand-back (reply-conditional)", \
                self.handback(now, "set auto", always=True)
        if self.pending_mode is not None or self._stage is not None \
                or self.pending_handback:
            return False, ("previous flap write/hand-back still "
                           "unacknowledged; never overwrite a "
                           "pending write"), []
        if other_owner and other_owner != self.owner:
            return False, (f"flap held by {other_owner}; set it to "
                           "auto there first (one flap owner)"), []
        if confirm != f"flap:{mode}":
            return False, (f"confirm must name the actuation: "
                           f"confirm='flap:{mode}'"), []
        ok, why = _gate_ok(gate, now)
        if not ok:
            return False, f"refused: {why}", []
        st, acts = workers.flap_actions(
            self._MODE_NUM[mode], self.variant or 0, 1, 1, 0, 0, 1)
        self.pending_mode = mode
        self._bank_results = {}
        if st == workers.PROBE:
            self._stage = workers.FLAP_STAGE_RELEASE_60FD
            self.log.append(f"{now}: flap probe release 60FD ({mode})")
            return True, ("flap variant probe: release 60FD to 0x12 "
                          "first; 0x13 only after 0x12 answers"), \
                self._emit_primary(acts, note="probe release 0x12")
        self._stage = self._FORCE_STAGE[self.variant]
        self.log.append(f"{now}: flap {mode} pending ({self.owner})")
        return True, f"flap {mode} to 0x12 first, pending twin", \
            self._emit_primary(acts, note=f"flap {mode} via {self.owner}")

    @staticmethod
    def _identifier(payload):
        return (payload[1], payload[2]) \
            if payload and len(payload) >= 3 else (0, 0)

    def probe_reply(self, reply, gate, now):
        """Feed the 0x12 reply bytes (None = no-answer).  Returns
        the conditional 0x13 action when upstream would send it,
        else advances/aborts.  Reply bytes only (R7): an int
        class code is caller-asserted and fails closed as
        no-answer, releasing no second bank."""
        if self._stage is None or self.pending_mode is None \
                or self._await_second:
            return False, "no flap primary reply awaiting", []
        cls = workers.flap_reply_class(
            reply, self._identifier(self._primary_payload))
        self._bank_results[DME_RIGHT] = cls
        self._primary_class = cls
        if cls == 4:
            # No-answer/pending/malformed: 0x13 is NEVER sent.
            self.pending_mode = None
            self._stage = None
            self._conditional_second = None
            return False, ("flap primary no-answer/pending/malformed; "
                           "0x13 not sent, handing back"), \
                self.handback(now, "primary no-answer", always=True)
        second = workers.flap_second_bank(
            self._conditional_second, reply,
            self._identifier(self._primary_payload))
        self._conditional_second = None
        self._await_second = True
        return True, ("flap primary answered; sending 0x13 "
                      "(variant judged on 0x12)"), \
            [self._wrap(second, note="second bank after 0x12 answer")]

    def ack_reply(self, ecu, reply, gate=None, now=None):
        """Feed the 0x13 reply bytes; only then advance the probe
        or confirm the mode.  Per-bank NRC class is recorded."""
        if ecu != DME_LEFT or not self._await_second:
            return False, "no second-bank reply awaiting", []
        cls = workers.flap_reply_class(
            reply, self._identifier(self._primary_payload))
        self._bank_results[DME_LEFT] = cls
        self._await_second = False
        # Variant/result judged on 0x12 class (upstream).
        code = {0: 0, 1: 1, 2: 2}.get(self._primary_class, 3)
        result = workers.flap_variant(self._stage, code)
        if result > 0:
            self.variant = result
            self._stage = None
            if cls == 0:
                self._confirmed_mode = self.pending_mode
                self.pending_mode = None
                return True, (f"flap variant {result}, "
                              f"{self._confirmed_mode} confirmed "
                              "both DMEs"), []
            return False, (f"flap variant {result} on 0x12; 0x13 "
                           f"reply class {cls}: twin unconfirmed, "
                           "hand-back remains"), []
        if result == 0:
            self.pending_mode = None
            self._stage = None
            return False, ("flap probe unresolved; handing back, "
                           "variant not assumed"), \
                self.handback(now, "probe unresolved", always=True)
        ok, why = _gate_ok(gate, now)
        if not ok:
            self.pending_mode = None
            self._stage = None
            return False, f"gate lost during probe ({why}); handing back", \
                self.handback(now, "gate loss in probe", always=True)
        st, stage, acts = workers.flap_probe_actions(
            result, self._MODE_NUM[self.pending_mode], 1, 1, 0, 0, 1)
        if st != workers.OK:
            self.pending_mode = None
            self._stage = None
            return False, "probe step refused; handing back", \
                self.handback(now, "probe step refused", always=True)
        self._stage = stage
        return True, "flap probe next step to 0x12 first", \
            self._emit_primary(acts, note="upstream probe step 0x12")

    def ack(self, ecu, ok=True):
        """Legacy boolean ack: refused.  A boolean loses the
        per-bank NRC class; use ack_reply(ecu, reply_bytes)."""
        self.log.append(f"boolean ack for 0x{ecu:02X} refused: "
                        "reply bytes required")
        return False

    def state_dict(self):
        return {"owner": self.owner, "variant": self.variant,
                "pending": self.pending_mode is not None
                or bool(self.pending_handback)}

    @classmethod
    def from_state(cls, state):
        if not isinstance(state, dict) or state.get("pending"):
            raise ValueError("flap state with a pending write "
                             "cannot be restored; hand back first")
        return cls(owner=state.get("owner", "codes"),
                   variant=state.get("variant"))

    def tick(self, gate, now, last_sent):
        if not self.held:
            return True, "auto, nothing held", []
        ok, why = _gate_ok(gate, now)
        if not ok:
            return False, f"gate lost ({why}); handing back", \
                self.handback(now, "gate loss", always=True)
        if self.pending_mode is not None or self.variant is None:
            return True, "held pending reply/probe; no blind re-send", []
        if last_sent is not None and now - last_sent < self.RESEND_S:
            return True, "held, re-send not due", []
        st, acts = workers.flap_actions(
            self._MODE_NUM[self._confirmed_mode], self.variant,
            1, 1, 0, 0, 1)
        self.pending_mode = self._confirmed_mode
        self._stage = self._FORCE_STAGE[self.variant]
        return True, "re-send held flap to 0x12 first", \
            self._emit_primary(acts, "exhaust-flap-resend")

    def handback(self, now, reason="exit", always=False):
        """Always available, never gated.  Reply-conditional
        identifier chain: first identifier to 0x12 now; 0x13 and
        later identifiers only as replies drive the chain
        (handback_reply).  Unknown variant does not blast every
        identifier to both DMEs."""
        if not always and not self.held and not self.pending_handback:
            self._confirmed_mode = "auto"
            return []
        self._confirmed_mode = "auto"
        self.pending_mode = None
        self._stage = None
        self._conditional_second = None
        self._await_second = False
        seq = workers.flap_handback_sequence(self.variant or 0)
        self._handback_queue = list(seq)
        self.pending_handback = [DME_RIGHT, DME_LEFT]
        self._hb_outcomes = {DME_RIGHT: {}, DME_LEFT: {}}
        self.log.append(f"{now}: flap hand-back ({reason})")
        return self._next_handback_primary(reason)

    def _next_handback_primary(self, reason=""):
        hi, lo = self._handback_queue[0]
        payload = bytes([0x2F, hi, lo, 0x00])
        self._primary_payload = payload
        return [Action("exhaust-flap-auto", DME_RIGHT, payload,
                       f"hand-back identifier {hi:02X}{lo:02X} to 0x12 "
                       f"first ({reason})",
                       handback=True,
                       unverified=(self.variant == 4),
                       confirm_target="flap:auto")]

    def _handback_pending(self):
        """Banks still unconfirmed after the chain (Phase 13
        D-M1).  A bank is confirmed only if some identifier
        positively released on it AND no identifier that
        positively released on the other bank failed (NRC or
        no-answer) or was never attempted on this bank -- a
        later identifier's success never overwrites an earlier
        per-bank failure of a proven-relevant identifier, and
        chain exhaustion with no positive retains the bank.
        Hand-back retry stays available; force stays blocked
        while pending is non-empty."""
        pending = []
        for ecu, other in ((DME_RIGHT, DME_LEFT),
                           (DME_LEFT, DME_RIGHT)):
            outs = self._hb_outcomes.get(ecu, {})
            theirs = self._hb_outcomes.get(other, {})
            confirmed = any(c == 0 for c in outs.values()) \
                and not any(theirs.get(ident) == 0 and cls != 0
                            for ident, cls in outs.items()) \
                and not any(cls == 0 and ident not in outs
                            for ident, cls in theirs.items())
            if not confirmed:
                pending.append(ecu)
        return pending

    def handback_reply(self, ecu, reply):
        """Drive the hand-back chain with reply bytes.  Primary
        answer releases 0x13 for the same identifier; the chain
        advances/ends on the primary class (upstream), while
        confirmation accumulates per bank across every
        identifier (Phase 13 D-M1)."""
        if not self._handback_queue:
            return False, "no hand-back chain active", []
        ident = self._handback_queue[0]
        if ecu == DME_RIGHT:
            cls = workers.flap_reply_class(reply, ident)
            self._bank_results[DME_RIGHT] = cls
            self._hb_outcomes[DME_RIGHT][ident] = cls
            self._handback_primary_class = cls
            if cls == 4:
                # No primary answer: 0x13 not sent for this
                # identifier; move to next identifier primary.
                self._handback_queue.pop(0)
                if self._handback_queue:
                    return True, "hand-back next identifier 0x12", \
                        self._next_handback_primary("chain")
                self.pending_handback = self._handback_pending()
                return False, ("hand-back unconfirmed (primary "
                               "no-answer); unconfirmed bank(s) "
                               f"retained pending "
                               f"{self.pending_handback}, reported, "
                               "not claimed"), []
            payload = bytes([0x2F, ident[0], ident[1], 0x00])
            return True, "hand-back identifier to 0x13", [
                Action("exhaust-flap-auto", DME_LEFT, payload,
                       "hand-back second bank after 0x12 answer",
                       handback=True, confirm_target="flap:auto")]
        if ecu == DME_LEFT:
            cls = workers.flap_reply_class(reply, ident)
            self._bank_results[DME_LEFT] = cls
            self._hb_outcomes[DME_LEFT][ident] = cls
            idx = len(workers.flap_handback_sequence(
                self.variant or 0)) - len(self._handback_queue)
            nxt = workers.flap_handback_next(
                self.variant or 0, idx,
                self._handback_primary_class)
            self._handback_queue.pop(0)
            if nxt is not None and nxt >= 0 and self._handback_queue:
                return True, "hand-back next identifier 0x12", \
                    self._next_handback_primary("chain")
            self.pending_handback = self._handback_pending()
            ok = not self.pending_handback
            return ok, ("hand-back confirmed both DMEs" if ok else
                        "hand-back chain done, unconfirmed bank "
                        f"retained pending {self.pending_handback}"), []
        return False, "bad hand-back ECU", []

    def handback_result(self, ecu, ok):
        """Legacy boolean: cannot drive the chain (reply bytes
        required); retained only to report pending state."""
        return not self.pending_handback


class XDrive:
    """xDrive AWD/RWD switch (269) adapter over canonical
    workers.XDrive bytes (OwlDrive G30 pattern).  Mode is claimed
    only on capability/read-back, never on write intent (D-M5);
    NRC 0x21 retry is bounded here, read-back polls bounded;
    restore always sends + read-back, cached mode never suppresses
    hand-back (D-M4)."""

    ECU = DSC
    # Canonical bytes from workers (D-H1 FIX2): no local byte table.
    READ = workers.xdrive_read_action().data
    WRITE = {t: workers.xdrive_write_action(t).data for t in (0, 1)}
    BUSY_RETRIES = 6
    MAX_POLLS = 8

    def __init__(self):
        self.mode = None        # 1 AWD / 0 RWD / None unknown
        self._tries = 0
        self._polls = 0
        self._target = None
        self._pending = False   # write/read-back unresolved
        self._phase = None      # None | "write" | "readback"
        self.pending_actions = []
        self.log = []

    @property
    def unresolved(self):
        return self._pending

    @staticmethod
    def _parse_capability(reply):
        if not isinstance(reply, (bytes, bytearray)) \
                or _is_nrc(reply, 0x22) \
                or len(reply) < 4 or reply[:3] != b"\x62\xdb\xe1" \
                or reply[3] not in (0, 1):
            return None
        return reply[3]

    def capability(self, reply):
        """22 DBE1 reply -> mode, or None = absent/refused/garbage.
        Only exact 0/1 is a mode.  While a write is pending this
        does not overwrite state -- readback() judges it."""
        mode = self._parse_capability(reply)
        if not self._pending:
            self.mode = mode
        return mode

    def set_mode(self, target, gate, now, confirm=False):
        if target not in (0, 1) or isinstance(target, bool):
            return False, f"bad xDrive target {target!r}", []
        if self._pending:
            return False, ("previous xDrive write unresolved; "
                           "read back or restore AWD, never "
                           "overwrite a pending write"), []
        if self.mode is None:
            return False, ("capability unknown: read 22 DBE1 first; "
                           "no DBE1, no write"), []
        if confirm != f"xdrive:{target}":
            return False, (f"confirm must name the actuation: "
                           f"confirm='xdrive:{target}'"), []
        ok, why = _gate_ok(gate, now)
        if not ok:
            return False, f"refused: {why}", []
        self._target, self._tries, self._polls = target, 1, 0
        self._pending = True
        self._phase = "readback" if self.mode == target else "write"
        if self.mode == target:
            return True, "cached mode is target; verifying by read-back", [
                Action("xdrive-readback", self.ECU, self.READ,
                       "stale cache never claimed as proof")]
        return True, "xDrive write pending read-back", [
            Action("xdrive-write", self.ECU, self.WRITE[target],
                   "RWD until next ignition; DSC_G11 mechanism "
                   "UNVERIFIED" if target == 0 else "AWD restore",
                   unverified=True,
                   confirm_target=f"xdrive:{target}")]

    def write_reply(self, reply, target=None):
        """(status, retry?) -- NRC 0x21 busy is the only retry,
        bounded at BUSY_RETRIES sends total.  The stored target
        is authoritative; a caller-supplied target that disagrees
        is refused and pending state is retained."""
        if not self._pending:
            return "no xDrive write pending", False
        if self._phase != "write":
            # Phase 13 D-M4: write_reply is valid once per write
            # attempt.  A duplicated/late reply in read-back
            # phase must never re-send a possibly-delivered
            # write; only readback()/restore() proceed.
            return ("no xDrive write reply awaiting "
                    f"(phase {self._phase}); read back or "
                    "restore, never blind resend"), False
        if target is not None and target != self._target:
            return ("target mismatch: stored target is "
                    f"{self._target}; state retained"), False
        if _is_nrc(reply, 0x2E) and reply[2] == 0x21 \
                and self._tries < self.BUSY_RETRIES:
            self._tries += 1
            self.pending_actions = [Action(
                "xdrive-write", self.ECU, self.WRITE[self._target],
                "NRC21 busy retry (bounded)", unverified=True,
                handback=(self._target == 1),
                confirm_target=f"xdrive:{self._target}")]
            return "busy", True
        # Every other outcome: read-back next, never blind resend.
        self._phase = "readback"
        self.pending_actions = [Action(
            "xdrive-readback", self.ECU, self.READ,
            "confirm xDrive mode by read-back",
            handback=(self._target == 1))]
        if _is_nrc(reply, 0x2E):
            if reply[2] == 0x21:
                return "busy retries exhausted; read back", False
            return f"refused NRC {reply[2]:02X}; read back", False
        if reply is None:
            return "ambiguous; read back, do not resend", False
        if isinstance(reply, (bytes, bytearray)) \
                and reply[:3] == b"\x6e\xdb\xe1":
            return "accepted; read-back required", False
        return "malformed reply; read back", False

    def readback(self, reply, target=None):
        """Bounded polls against the STORED target.  Unknown
        read-back retains pending/unresolved state (a possibly-
        delivered write is never cleared for a blind resend);
        a definite different mode is a known outcome and clears
        pending with the actual mode recorded."""
        if not self._pending:
            mode = self.capability(reply)
            return False, ("no xDrive write pending; capability "
                           f"{mode} recorded")
        if target is not None and target != self._target:
            return False, ("target mismatch: stored target is "
                           f"{self._target}; read-back not judged, "
                           "state retained")
        mode = self._parse_capability(reply)
        if mode is None:
            self._polls += 1
            if self._polls >= self.MAX_POLLS:
                return False, ("read-back unknown after bounded "
                               "polls; unconfirmed and unresolved, "
                               "restore AWD or read back again")
            return False, "read-back unknown; re-poll bounded"
        self._polls = 0
        self.mode = mode
        self._pending = False
        self._phase = None
        if mode == self._target:
            return True, ("confirmed AWD" if mode == 1 else
                          "confirmed RWD until next ignition cycle")
        return False, (f"read back {'AWD' if mode == 1 else 'RWD'} "
                       f"!= target {self._target}; unconfirmed")

    def restore(self, now):
        """Hand-back: AWD restore write, always sent, never gated,
        never suppressed by cached mode.  Supersedes any pending
        write (target=1); read-back is emitted by write_reply()
        into pending_actions, judged against AWD (D-M4)."""
        self._target = 1
        self._pending = True
        self._phase = "write"
        self._tries, self._polls = 1, 0
        self.pending_actions = []
        return [Action("xdrive-restore", self.ECU, self.WRITE[1],
                       "hand-back AWD", handback=True,
                       unverified=True, confirm_target="xdrive:1")]


# CBS (CalgonDD cbs.h + mservice_worker.c sequence): evidence-bound
# workers.CbsSequence is canonical; this adapter wraps it.
CBS_OFFERED = workers.CBS_OFFERED


def cbs_owner(item):
    return workers.cbs_owner(item)


def cbs_reset_request(item, version):
    """Standalone reset bytes are no longer offered: version +
    before-state must come from the F150/all-module sequence
    (Phase 12 D-H3).  Always None; use ServiceReset.begin()."""
    return None


def cbs_bound_state(item, owner, version, avail, count, value, t,
                    poll_ecu=None, f150_index=None):
    """Bound state dict; only cbs_state_from_reply() mints one
    with provenance.  Hand-built dicts are not accepted by
    ServiceReset (sequence-only)."""
    return {"item": item, "owner": owner, "version": version,
            "avail": avail, "count": count, "value": value, "t": t,
            "poll_ecu": poll_ecu, "f150_index": f150_index}


def cbs_state_from_reply(item, source_ecu, f150_reply, reply, t,
                         owner_f150_reply=None):
    """Bound state from actual replies: source ECU must be the
    owner or cluster poll fallback, version derived from that
    module's F150 family (F90 families are CBS 6), item parsed
    from the 22 10 01 reply (ragged tail ignored upstream).
    A cluster reply labelled as the DME proves nothing, and a
    cluster-sourced state additionally requires the OWNER's
    F150 reply proving its F90 CBS-6 family (R6) -- the cluster
    alone mints nothing."""
    if not isinstance(item, int) or isinstance(item, bool) \
            or item not in CBS_OFFERED:
        return None
    owner = cbs_owner(item)
    if type(source_ecu) is not int or source_ecu not in (owner, KOMBI):
        return None
    fam = workers.cbs_family_from_f150(source_ecu, f150_reply)
    if fam is None or not fam["f90"] or fam["version"] != 6:
        return None
    if source_ecu != owner:
        owner_fam = workers.cbs_family_from_f150(
            owner, owner_f150_reply)
        if owner_fam is None or not owner_fam["f90"] \
                or owner_fam["version"] != 6:
            return None
    items = workers.cbs_parse_list(reply)
    if not items or item not in items:
        return None
    parsed = items[item]
    return cbs_bound_state(item, owner, 6, parsed[5], parsed[4],
                           parsed[1], t, poll_ecu=source_ecu,
                           f150_index=fam["index"])


class ServiceReset:
    """CBS reset (267) over workers.CbsSequence: F150 + list reads
    for cluster/engine/DSC (all three listed/F90 required,
    Phase 13 D-M6), poll module (owner else cluster), all
    replies saved, confirm naming the item, reset once, bounded
    poll, cluster re-list with bounded retry_relist() /
    finish_unresolved() recovery.  Legacy caller-asserted
    request()/verify() refuse."""

    def __init__(self):
        self.seq = workers.CbsSequence()
        self.log = []

    @property
    def unresolved(self):
        return self.seq.unresolved or self.seq.state == "await-save" \
            or self.seq.state == "reading"

    @property
    def outcome(self):
        return self.seq.outcome

    def _wrap(self, acts):
        return [Action("cbs-sequence", a.ecu, a.data,
                       "CBS evidence sequence",
                       placeholder=(a.kind != workers.DIAG),
                       handback=a.handback, unverified=a.unverified,
                       confirm_target=a.confirm_target)
                for a in acts]

    def begin(self, item, gate, now, confirm_item=None):
        if type(confirm_item) is not int or confirm_item != item:
            return False, "confirm must name the exact item", []
        ok, why = _gate_ok(gate, now)
        if not ok:
            return False, f"refused: {why}", []
        st, state, acts = self.seq.begin(
            item, 1, 0, 0, f"cbs-reset:{item:02x}"
            if isinstance(item, int) and not isinstance(item, bool)
            else "")
        return st == workers.OK, f"CBS sequence {state}", self._wrap(acts)

    def reply(self, ecu, reply, now=None):
        st, state, acts = self.seq.reply(ecu, reply)
        return st == workers.OK, f"CBS sequence {state} " \
            f"outcome={self.seq.outcome}", self._wrap(acts)

    def evidence_saved(self, saved_blob, gate, now):
        ok, why = _gate_ok(gate, now)
        if not ok:
            return False, f"refused: {why}", []
        st, state, acts = self.seq.evidence_saved(
            saved_blob, 1, 0, 0, f"cbs-reset:{self.seq.item:02x}")
        return st == workers.OK, f"CBS sequence {state}", self._wrap(acts)

    @property
    def save_blob(self):
        return self.seq._save_blob

    def retry_relist(self):
        """Bounded cluster-relist retry after a malformed relist
        (outcome already known; Phase 13 D-M6)."""
        st, state, acts = self.seq.retry_relist()
        return st == workers.OK, f"CBS sequence {state} " \
            f"outcome={self.seq.outcome}", self._wrap(acts)

    def finish_unresolved(self):
        """Terminal-with-outcome when relist evidence cannot be
        obtained; labelled relist_failed, begin() unwedged."""
        st, state, acts = self.seq.finish_unresolved()
        return st == workers.OK, f"CBS sequence {state} " \
            f"outcome={self.seq.outcome} " \
            f"relist_failed={self.seq.relist_failed}", \
            self._wrap(acts)

    def request(self, item, version, before, gate, now,
                confirm_item=None, cluster_version=None):
        return False, ("caller-asserted CBS version/before-state "
                       "refused; use begin()/reply()/evidence_saved() "
                       "evidence sequence"), []

    def verify(self, after, now=None):
        return False, ("caller-asserted re-read refused; feed "
                       "poll replies via reply()"), []

    def refusal_read_action(self):
        """Emitted by the sequence itself on NRC (cluster CBS6
        22 10 02); no standalone refusal read."""
        return []


class TuneSlot:
    """Tune slot (272): exactly one vendor, source-bound evidence.

    Arbitrary twin bytes labelled mhd|bm3|mgflasher are NOT an
    identified profile (Phase 12 D-H2), and flat shape-only
    evidence is no longer enough either (re-audit R2): sendable
    actions require a *captured* evidence envelope whose replies
    are parsed and bound here, as the CBS/history sequences bind
    theirs:

      evidence = {"profile_digest": <sha256 of exact profile>,
                  "captured": {"ecu": 0x12, ...replies below...,
                               "current_readbacks":
                                   {0x12: {"request": b, "reply": b},
                                    0x13: {"request": b, "reply": b}}}}

    - BM3 (upstream bm3_proto/bm3_worker, text-read): marker
      request is a plain read 23 14 <one of the four marker
      addresses> FF (reply 63 + 255 marker bytes) or the F301
      form 22 F3 01 (reply 62 F3 01 + 255); the ROM row is
      *derived from the marker layout* (binary ~|~ #tag, S58
      hash layout, or older text #ROM whole word) and the
      supplied rom_row must match that derivation exactly --
      "X", "rowA,rowB" and BM3_-plus-zeros identify nothing.
      Map read-back reply is 63 <slot-1>, slot 1..4.
    - MGFlasher (mgf_proto/mgf_worker): generation profile file
      exact "MGF73 GEN1/2\n" selects the active-DID echo
      address (GEN1 5180F5D4 / GEN2 60107F14); echo request
      23 14 <addr> 02 and the decoded echo (GEN1 big-endian,
      GEN2 little-endian) must equal the map DID 0x6945 --
      any other echo, incl. 0x9696/0x6969, is not evidence.
      Map read-back is the generation map address, reply
      63 + 2-byte endian slot, slot 0..4.
    - MHD identification evidence is absent: UNVERIFIED, never
      sendable.  Slot ids are bounded per vendor (bm3 1..4,
      mgflasher 0..4, mhd 0..255 host bound); -1/999 refuse.
    - Twin-bank evidence: current-slot read-back *replies* from
      BOTH 0x12 and 0x13, same request, parsed here (bool/int
      read-back values prove nothing).  Upstream addresses a
      single DME 0x12; the 0x13 read-back/send remains an
      UNVERIFIED F90 twin assumption, labelled as such.
    A trusted runner fabricating captured replies can still lie
    -- no host API can see the wire -- but accidental/shape-only
    evidence (the re-audit probe) now fails closed, and the
    runner contract is captured replies, not asserted values.
    Restore/re-identify: definite mismatch read-back becomes
    current, re-identify while pending refused, and re-identify
    clears any stale previous slot from the old profile (R2).
    Twin send is conditional (Phase 13 D-M5, flap pattern):
    set_slot emits 0x12 only; write_reply(0x12, reply) releases
    the 0x13 send only on a positive primary answer -- primary
    refusal/no-answer sends nothing to 0x13.  Confirmation is
    per-bank: readback({0x12: slot, 0x13: slot}) with both banks
    reported; a single reported slot confirms nothing.  Split
    banks are represented (bank_current, current=None),
    unresolved, restore offered, never claimed as current."""

    VENDORS = ("mhd", "bm3", "mgflasher")
    SLOT_BOUNDS = {"bm3": (1, 4), "mgflasher": (0, 4),
                   "mhd": (0, 255)}
    BM3_MARKER_ADDRS = tuple(bytes.fromhex(h) for h in
                             ("807ffe50", "0977fe4c",
                              "801ffdac", "8005fe1e"))
    MGF_ECHO_ADDR = {0: bytes.fromhex("5180f5d4"),
                     1: bytes.fromhex("60107f14")}
    MGF_MAP_ADDR = {0: bytes.fromhex("5180f606"),
                    1: bytes.fromhex("60107f32")}
    MGF_MAP_DID = 0x6945

    def __init__(self):
        self.vendor = None
        self.profile = None
        self.current = None
        self.bank_current = {DME_RIGHT: None, DME_LEFT: None}
        self._previous = None
        self._pending = None    # (slot, previous_or_None, restore)
        self._await_second = False
        self._second_payload = None
        self._bank_write = {}   # ecu -> positive|refused|unknown
        self._split = None      # {ecu: slot} when banks differ
        self.evidence_ok = False
        self.twin_proven = False
        self.evidence_note = "no vendor evidence"

    @staticmethod
    def _twin_spec(spec):
        if isinstance(spec, dict):
            items = list(spec.items())
        elif isinstance(spec, (list, tuple)):
            items = []
            for entry in spec:
                if not (isinstance(entry, (tuple, list))
                        and len(entry) == 2):
                    return None
                items.append((entry[0], entry[1]))
        else:
            return None
        out = {}
        for ecu, payload in items:
            if type(ecu) is not int or ecu not in (DME_RIGHT, DME_LEFT) \
                    or not isinstance(payload, (bytes, bytearray)) \
                    or not payload or ecu in out:
                return None
            out[ecu] = bytes(payload)
        return out if set(out) == {DME_RIGHT, DME_LEFT} else None

    @staticmethod
    def profile_digest(profile):
        canon = {str(slot): {f"{ecu:02X}": payload.hex()
                             for ecu, payload in sorted(spec.items())}
                 for slot, spec in sorted(profile.items(),
                                          key=lambda kv: str(kv[0]))}
        return hashlib.sha256(json.dumps(
            canon, sort_keys=True).encode()).hexdigest()

    @staticmethod
    def _bm3_rom_tag(marker):
        """Marker -> (tag, layout) or None, upstream layouts."""
        m = bytes(marker)
        if len(m) != 255:
            return None
        # Binary: [#DST]BM3_ <64|80> ~|~_#tag..._#ROMTAG\0
        base = 4 if m[:4] == b"#DST" else 0
        if m[base:base + 4] == b"BM3_":
            for block in (64, 80):
                i = base + 4 + block
                if m[i:i + 4] != b"~|~_":
                    continue
                i += 3
                tag = None
                ok = True
                while True:
                    while i < 255 and m[i:i + 1] == b"_":
                        i += 1
                    if i >= 255 or m[i:i + 1] != b"#":
                        ok = False
                        break
                    start = i + 1
                    i = start
                    while i < 255 and 0x20 <= m[i] < 0x7F \
                            and m[i:i + 1] not in (b"_", b"#"):
                        i += 1
                    if i >= 255 or i == start:
                        ok = False
                        break
                    tag = m[start:i]
                    if m[i] == 0:
                        break
                    if m[i:i + 1] != b"_":
                        ok = False
                        break
                if ok and tag and all(
                        65 <= c <= 90 or 48 <= c <= 57 for c in tag):
                    return tag.decode(), "binary"
        # S58 hash layout: BM3_, only # at 101, ROM9+build5+_...
        if m[:4] == b"BM3_" and m[101:102] == b"#" \
                and m.count(b"#") == 1:
            nul = m.find(b"\x00", 102)
            if nul >= 117 and m[116:117] == b"_" and all(
                    65 <= c <= 90 or 48 <= c <= 57 or c == 0x5F
                    for c in m[102:nul]) and b"_" not in m[102:116]:
                return m[102:116].decode(), "hash"
        # Older text layout: BM3_R somewhere + exactly one #ROM
        # whole word in the whole marker.
        if b"BM3_R" in m:
            words = []
            i = 0
            while i < 255:
                if m[i:i + 1] == b"#":
                    j = i + 1
                    while j < 255 and (65 <= m[j] <= 90
                                       or 48 <= m[j] <= 57):
                        j += 1
                    if j > i + 1:
                        words.append(m[i + 1:j].decode())
                    i = j
                else:
                    i += 1
            if len(set(words)) == 1:
                return words[0], "text"
        return None

    def _twin_readbacks(self, vendor, gen, captured, current_slot):
        """Parse both banks' read-back replies; True only if both
        parse to current_slot under the same request."""
        rb = captured.get("current_readbacks")
        if not isinstance(rb, dict) or set(rb) != {DME_RIGHT,
                                                   DME_LEFT} \
                or any(type(k) is not int for k in rb):
            return False
        requests = []
        for ecu in (DME_RIGHT, DME_LEFT):
            entry = rb[ecu]
            if not isinstance(entry, dict):
                return False
            req, reply = entry.get("request"), entry.get("reply")
            if not isinstance(req, (bytes, bytearray)) \
                    or not isinstance(reply, (bytes, bytearray)):
                return False
            req, reply = bytes(req), bytes(reply)
            requests.append(req)
            if vendor == "bm3":
                if len(req) != 7 or req[:2] != b"\x23\x14" \
                        or req[6] != 1 or len(reply) != 2 \
                        or reply[0] != 0x63 \
                        or reply[1] + 1 != current_slot:
                    return False
            elif vendor == "mgflasher":
                if req != b"\x23\x14" + self.MGF_MAP_ADDR[gen] \
                        + b"\x02" or len(reply) != 3 \
                        or reply[0] != 0x63:
                    return False
                raw = ((reply[1] << 8) | reply[2]) if gen == 0 \
                    else ((reply[2] << 8) | reply[1])
                if raw != current_slot:
                    return False
            else:
                return False
        return requests[0] == requests[1]

    def _check_evidence(self, vendor, norm, current_slot, evidence):
        """Returns (evidence_ok, twin_proven, note)."""
        if not isinstance(evidence, dict):
            return False, False, "no vendor evidence supplied"
        if evidence.get("profile_digest") != self.profile_digest(norm):
            return False, False, "profile digest does not bind bytes"
        captured = evidence.get("captured")
        if not isinstance(captured, dict) \
                or type(captured.get("ecu")) is not int \
                or captured["ecu"] != DME_RIGHT:
            return False, False, ("evidence-shaped only: captured "
                                  "source-bound replies from DME "
                                  "0x12 required (R2)")
        if vendor == "mhd":
            return False, False, ("MHD identification evidence "
                                  "absent: UNVERIFIED")
        if vendor == "bm3":
            req = captured.get("marker_request")
            reply = captured.get("marker_reply")
            rom = captured.get("rom_row")
            if not isinstance(req, (bytes, bytearray)) \
                    or not isinstance(reply, (bytes, bytearray)):
                return False, False, "BM3 captured marker missing"
            req, reply = bytes(req), bytes(reply)
            marker = None
            if req in {b"\x23\x14" + a + b"\xff"
                       for a in self.BM3_MARKER_ADDRS} \
                    and len(reply) == 256 and reply[0] == 0x63:
                marker = reply[1:]
            elif req == b"\x22\xf3\x01" and len(reply) == 258 \
                    and reply[:3] == b"\x62\xf3\x01":
                marker = reply[3:]
            if marker is None:
                return False, False, ("BM3 marker request/reply "
                                      "not source-bound")
            derived = self._bm3_rom_tag(marker)
            if derived is None or not isinstance(rom, str) \
                    or not 4 <= len(rom) <= 16 \
                    or not all(c.isupper() or c.isdigit()
                               for c in rom):
                return False, False, ("BM3 ROM row not derived "
                                      "from marker (exactly one "
                                      "required)")
            tag, layout = derived
            bound = (layout == "binary"
                     and len(tag) == len(rom) + 5
                     and tag.startswith(rom)) \
                or (layout == "hash" and rom == tag[:9]) \
                or (layout == "text" and rom == tag)
            if not bound:
                return False, False, ("BM3 rom_row does not match "
                                      "marker-derived ROM tag")
            twin = self._twin_readbacks(vendor, None, captured,
                                        current_slot)
            return True, twin, f"BM3 captured marker ROM {rom}"
        if vendor == "mgflasher":
            prof = captured.get("generation_profile")
            gen = {b"MGF73 GEN1\n": 0,
                   b"MGF73 GEN2\n": 1}.get(
                       bytes(prof) if isinstance(
                           prof, (bytes, bytearray)) else None)
            if gen is None:
                return False, False, ("MGFlasher generation "
                                      "profile invalid")
            req = captured.get("echo_request")
            reply = captured.get("echo_reply")
            if not isinstance(req, (bytes, bytearray)) \
                    or not isinstance(reply, (bytes, bytearray)) \
                    or bytes(req) != b"\x23\x14" \
                    + self.MGF_ECHO_ADDR[gen] + b"\x02" \
                    or len(reply) != 3 or reply[0] != 0x63:
                return False, False, ("MGFlasher echo not bound "
                                      "to generation address")
            echo = ((reply[1] << 8) | reply[2]) if gen == 0 \
                else ((reply[2] << 8) | reply[1])
            if echo != self.MGF_MAP_DID:
                return False, False, (
                    f"MGFlasher echo {echo:#06x} != map DID "
                    f"{self.MGF_MAP_DID:#06x} (rejected/"
                    "unbound echo is not evidence)")
            twin = self._twin_readbacks(vendor, gen, captured,
                                        current_slot)
            return True, twin, ("MGFlasher captured generation "
                                "+ map-DID echo evidence")
        return False, False, "unknown vendor"

    def identify(self, vendor, profile, current_slot, evidence=None):
        if self._pending is not None or self._split is not None:
            return False, ("re-identify refused while a map change "
                           "is pending/unresolved")
        if vendor not in self.VENDORS:
            return False, (f"vendor {vendor!r} not identified; tune "
                           "question first, no trial sends")
        if self.vendor is not None and vendor != self.vendor:
            return False, (f"exactly one tune vendor: {self.vendor} "
                           f"already identified, refusing {vendor}")
        if not isinstance(profile, dict) or not profile:
            return False, "vendor profile (wire bytes) required"
        lo, hi = self.SLOT_BOUNDS[vendor]
        norm = {}
        for slot, spec in profile.items():
            if slot == "read":
                continue
            if type(slot) is not int or not lo <= slot <= hi:
                return False, (f"profile slot {slot!r} outside "
                               f"{vendor} slot bounds {lo}..{hi}")
            twin = self._twin_spec(spec)
            if twin is None:
                return False, (f"profile slot {slot!r} must address "
                               "both DMEs 0x12+0x13; single-bank "
                               "profile refused")
            norm[slot] = twin
        if type(current_slot) is not int \
                or not lo <= current_slot <= hi \
                or current_slot not in norm:
            return False, "current slot not in profile/bounds"
        ok, twin, note = self._check_evidence(
            vendor, norm, current_slot, evidence)
        self.vendor, self.profile = vendor, norm
        self.current = current_slot
        self.bank_current = {DME_RIGHT: current_slot,
                             DME_LEFT: current_slot}
        self._split = None
        self._await_second = False
        self._bank_write = {}
        self._previous = None   # R2: no stale previous across
                                # re-identify / new profile
        self.evidence_ok, self.twin_proven = ok, twin
        self.evidence_note = note
        sendable = ok and twin
        return True, (f"tune vendor {vendor} slot {current_slot}: "
                      f"{note}; twin evidence "
                      f"{'proven' if twin else 'absent'}; actions "
                      f"{'sendable' if sendable else 'placeholder UNVERIFIED'}")

    def set_slot(self, slot, gate, now, confirm=False, _restore=False):
        if self.vendor is None:
            return False, "no tune vendor identified; nothing sent", []
        if type(slot) is not int or slot not in self.profile:
            return False, f"slot {slot!r} not in {self.vendor} " \
                          "profile; refusing to invent bytes", []
        if confirm != f"tune:{slot}":
            return False, (f"confirm must name the actuation: "
                           f"confirm='tune:{slot}'"), []
        ok, why = _gate_ok(gate, now)
        if not ok:
            return False, f"refused: {why} (parked for map changes)", []
        if self._pending is not None:
            return False, "previous map change unresolved; read back", []
        # From a split state current is None; the restore
        # target (_previous) is the meaningful previous slot.
        self._pending = (slot, self._previous
                         if self._split is not None
                         else self.current, _restore)
        self._bank_write = {}
        if not (self.evidence_ok and self.twin_proven):
            self._await_second = False
            return True, (f"map slot {slot} placeholder: "
                          f"{self.evidence_note}; twin-bank send "
                          "UNVERIFIED, no trial send"), [
                Action("tune-map", 0, bytes([slot & 0xFF]),
                       "placeholder unsendable until vendor + "
                       "twin evidence", placeholder=True,
                       unverified=True, handback=_restore,
                       confirm_target=f"tune:{slot}")]
        # Conditional twin send (Phase 13 D-M5): 0x12 now, 0x13
        # only via write_reply on a positive primary answer.
        self._await_second = True
        self._second_payload = self.profile[slot][DME_LEFT]
        return True, (f"map slot {slot} to 0x12 first; 0x13 "
                      "only after 0x12 answers positive "
                      "(twin send UNVERIFIED)"), [
            Action("tune-map", DME_RIGHT,
                   self.profile[slot][DME_RIGHT],
                   f"{self.vendor} slot {slot} primary; "
                   "read-back mandatory (per bank)",
                   unverified=True, handback=_restore,
                   confirm_target=f"tune:{slot}")]

    def write_reply(self, ecu, reply):
        """Feed a bank's write reply.  0x12 positive releases
        the conditional 0x13 send; refusal/no-answer/malformed
        releases nothing (split-brain avoidance) and the change
        stays unresolved pending per-bank read-back.  0x13's
        reply is recorded; confirmation is readback() only."""
        if self._pending is None:
            return False, "no map change pending", []
        slot, _prev, was_restore = self._pending
        payload = self.profile[slot].get(ecu) \
            if isinstance(self.profile, dict) else None
        if payload is None:
            return False, f"bad tune write ECU {ecu!r}", []
        if _is_nrc(reply, payload[0]) and reply[2] != 0x78:
            cls = "refused"
        elif isinstance(reply, (bytes, bytearray)) and reply \
                and reply[0] == (payload[0] + 0x40) & 0xFF:
            cls = "positive"
        else:
            cls = "unknown"   # no-answer/pending/malformed
        if ecu == DME_RIGHT:
            if not self._await_second:
                return False, ("no primary tune write reply "
                               "awaiting; never blind resend"), []
            self._await_second = False
            self._bank_write[DME_RIGHT] = cls
            if cls != "positive":
                return False, (f"0x12 write {cls}; 0x13 not "
                               "sent, map change unresolved, "
                               "per-bank read-back required"), []
            return True, "0x12 accepted; sending 0x13", [
                Action("tune-map", DME_LEFT, self._second_payload,
                       f"{self.vendor} slot {slot} second bank "
                       "after 0x12 positive; read-back "
                       "mandatory (per bank)",
                       unverified=True, handback=was_restore,
                       confirm_target=f"tune:{slot}")]
        self._bank_write[DME_LEFT] = cls
        return cls == "positive", \
            f"0x13 write {cls}; per-bank read-back required", []

    @property
    def unresolved(self):
        return self._pending is not None or self._split is not None

    def readback(self, reported):
        """Per-bank read-back confirmation (Phase 13 D-M5):
        reported must be {0x12: slot, 0x13: slot} (None per
        bank = unknown).  A bare int confirms nothing.  Both
        banks at the wanted slot confirms current; both at
        another slot makes that current with restore offered;
        split banks = unresolved + restore offered, current
        claimed for neither."""
        if self._pending is None:
            return False, "no map change pending"
        want, prev, was_restore = self._pending
        if not isinstance(reported, dict) \
                or set(reported) != {DME_RIGHT, DME_LEFT} \
                or any(type(k) is not int for k in reported):
            return False, ("per-bank read-back required "
                           "({0x12: slot, 0x13: slot}); a single "
                           "reported slot confirms neither bank, "
                           "map change unresolved, do not resend")
        slots = {}
        for ecu in (DME_RIGHT, DME_LEFT):
            v = reported[ecu]
            if v is not None and (type(v) is not int
                                  or v not in self.profile):
                return False, ("read-back unknown; map change "
                               "unresolved, do not resend")
            slots[ecu] = v
        if any(v is None for v in slots.values()):
            for ecu, v in slots.items():
                if v is not None:
                    self.bank_current[ecu] = v
            self.current = None
            return False, ("read-back incomplete (a bank "
                           "unknown); map change unresolved, "
                           "do not resend")
        self._pending = None
        self._await_second = False
        self.bank_current = dict(slots)
        if slots[DME_RIGHT] != slots[DME_LEFT]:
            self._split = dict(slots)
            self.current = None
            self._previous = prev
            return False, (f"split banks 0x12={slots[DME_RIGHT]} "
                           f"0x13={slots[DME_LEFT]} != slot "
                           f"{want}; unresolved, current claimed "
                           f"for neither, restore to {prev} "
                           "offered")
        self._split = None
        reported_slot = slots[DME_RIGHT]
        self.current = reported_slot
        if reported_slot == want:
            self._previous = None if was_restore else prev
            if self._previous == self.current:
                self._previous = None
            return True, f"slot {want} confirmed by per-bank read-back"
        self._previous = prev if prev != reported_slot else None
        return False, (f"read-back {reported_slot} != slot {want}; "
                       f"current is {reported_slot}, restore to "
                       f"{self._previous} offered")

    def restore_previous(self, gate, now, confirm=False):
        if self._pending is not None:
            return False, "map change pending; read back first", []
        if self._previous is None \
                or (self._split is None
                    and self._previous == self.current):
            return True, "nothing to restore", []
        return self.set_slot(self._previous, gate, now,
                             confirm=confirm, _restore=True)

class LaunchArm:
    """Launch arm/disarm (263): parked confirm to arm.  Settings
    persistence is HU-local, type-separated placeholder (ecu 0,
    sendable False) -- never diagnostic bytes to 0x63 (D-H4).
    Armed is claimed only on ack()."""

    def __init__(self, settings=None):
        settings = {"target_kmh": [60, 100]} if settings is None \
            else settings
        if not isinstance(settings, dict) or not settings \
                or set(settings) - {"target_kmh", "mode"}:
            # {} arms nothing (R8): at least one setting required.
            raise ValueError("launch settings schema: "
                             "{target_kmh:[...]} or {mode:0..7}")
        if "target_kmh" in settings:
            v = settings["target_kmh"]
            if not isinstance(v, (list, tuple)) or not v \
                    or any(type(x) is not int
                           or x not in (60, 100, 160, 200)
                           for x in v) \
                    or len(set(v)) != len(v):
                raise ValueError("target_kmh must be unique ints "
                                 "from 60/100/160/200")
        if "mode" in settings and (type(settings["mode"]) is not int
                                   or not 0 <= settings["mode"] <= 7):
            raise ValueError("launch mode must be int 0..7")
        self.settings = dict(settings)
        self.armed = False
        self._pending_arm = False
        self._saved = None

    @property
    def unresolved(self):
        return self._pending_arm

    def arm(self, gate, now, confirm=False, speed_kmh=None):
        if self._pending_arm:
            return False, ("previous launch arm unresolved; ack "
                           "or disarm first"), []
        if confirm != "launch:arm":
            return False, ("confirm must name the actuation: "
                           "confirm='launch:arm'"), []
        if isinstance(speed_kmh, bool) \
                or not isinstance(speed_kmh, (int, float)) \
                or speed_kmh != 0:
            return False, "no arm while moving/unknown speed", []
        ok, why = _gate_ok(gate, now)
        if not ok:
            return False, f"refused: {why}", []
        self._saved = dict(self.settings)
        self._pending_arm = True
        return True, "launch arm pending ack (parked setup)", [
            Action("launch-settings-persist", 0,
                   json.dumps(self.settings, sort_keys=True).encode(),
                   "HU-local settings plan, placeholder unsendable",
                   placeholder=True)]

    def ack(self, ok=True):
        """ack(False)/unknown retains pending: the settings write
        may have been delivered (Phase 11 M3).  Disarm is the
        hand-back that supersedes it.  Only ok is True claims
        armed (R8); truthy 1/"yes" retain pending."""
        if ok is True and self._pending_arm:
            self.armed = True
            self._pending_arm = False
        return self.armed

    def disarm(self, reason="step-aside"):
        was = self.armed or self._pending_arm
        self.armed = self._pending_arm = False
        if self._saved is not None:
            self.settings, self._saved = self._saved, None
        return [Action("launch-disarm", 0, b"disarm",
                       f"hand-back: {reason}; HU-local placeholder",
                       placeholder=True, handback=True)] if was else []


class AccentTools:
    """Accent/tools (266): sole owner, factory backup + probation
    before first write, restore always (guardrails port).  Accent
    payloads are HU-local file plans, type-separated placeholder
    (ecu 0, sendable False), never invented diagnostic bytes to
    0x63 (D-H4).  Applied is claimed only on ack(); iDrive restart
    is gated confirm+parked for apply and restore alike."""

    def __init__(self):
        self.guard = guardrails.AccentRevertGuard()
        self.applied = None
        self._pending = None    # name or "factory"

    @property
    def unresolved(self):
        return self._pending is not None

    def apply_accent(self, name, factory_backup_verified, gate, now,
                     confirm=False):
        if self._pending is not None:
            return False, ("previous accent write unresolved; ack "
                           "or restore factory first"), []
        if not isinstance(name, str) or not name \
                or len(name) > 32 or not all(
                    c.isalnum() or c in "-_" for c in name):
            return False, f"bad accent name {name!r}", []
        if confirm != f"accent:{name}":
            return False, (f"confirm must name the actuation: "
                           f"confirm='accent:{name}'"), []
        ok, why = _gate_ok(gate, now)
        if not ok:
            return False, f"refused: {why}", []
        ok, why = self.guard.apply(factory_backup_verified)
        if not ok:
            return False, why, []
        self._pending = name
        return True, f"accent {name} pending ack under probation", [
            Action("accent-write", 0, f"accent={name}".encode(),
                   "HU-local file plan, placeholder unsendable; "
                   "probation armed before first write",
                   placeholder=True)]

    def ack(self, ok=True):
        """ack(False)/unknown retains pending: the file write may
        have been delivered (Phase 11 M3).  Factory restore is
        the hand-back that supersedes it.  Only ok is True
        claims applied (R8)."""
        if ok is True and self._pending is not None:
            self.applied = None if self._pending == "factory" \
                else self._pending
            self._pending = None
        return self.applied

    def restore_factory(self, gate=None, now=None, confirm=False):
        """Hand-back always: factory restore plan emitted ungated;
        restart appended only with named confirm + parked gate,
        conditional on the file ack.  With nothing applied and
        nothing pending this is a no-op: it must not create a
        pending factory state that blocks apply (D-L2)."""
        if self.applied is None and self._pending is None:
            return []
        self._pending = "factory"
        acts = [Action("accent-restore", 0, b"accent=factory",
                       self.guard.restore() + "; HU-local placeholder",
                       placeholder=True, handback=True,
                       confirm_target="accent:factory")]
        if confirm == "accent:factory" and gate is not None \
                and now is not None and _gate_ok(gate, now)[0]:
            acts.append(Action("idrive-restart", 0, b"restart",
                               "parked + named confirm; conditional "
                               "on accent file ack; placeholder",
                               placeholder=True, handback=True,
                               condition="accent-file-acked",
                               confirm_target="accent:factory"))
        return acts

    def restart_idrive(self, gate, now, confirm=False):
        if confirm != "accent:restart":
            return False, ("confirm must name the actuation: "
                           "confirm='accent:restart'"), []
        ok, why = _gate_ok(gate, now)
        if not ok:
            return False, f"refused: {why} (parked only)", []
        return True, "restart iDrive", [
            Action("idrive-restart", 0, b"restart",
                   "parked + confirm; HU-local placeholder",
                   placeholder=True)]


def fault_clear_flow():
    """DME-only default (D-H3): 0x12/0x13 separately, snapshot +
    confirm naming codes + witnesses, canonical workers sequence.
    Non-DME ECUs are read-only here; widening needs a deliberate
    per-class decision, not a registry-wide default."""
    return ClearFlow()


def run_sequence(transport, actions, handback_actions=(),
                 lease_held=False, foreground=False, gate_ok=False,
                 gate_check=None):
    """Send actions through a (simulated) transport, bound to
    lease + foreground + gate evidence (Phase 12 D-M8).

    Non-handback sendable actions require lease_held, foreground
    and gate (gate_ok or gate_check() re-checked before each
    actuation, exactly True -- truthy values do not open the
    gate); without that binding nothing actuates.  Canonical
    workers.Action and adapter f90logic.Action share the
    ecu/payload/sendable/handback contract and both run here
    (R3); conditional canonical steps (flap 0x13, later
    hand-back identifiers) are refused structured, never sent
    blind.  A raising gate_check is a structured refusal, not
    an exception escaping the runner (R3).  Hand-back actions
    ALWAYS run -- on success, refusal, NRC, timeout, gate loss,
    or exception -- and are never gated: returning outputs to
    auto outweighs contention, decided explicitly in fix2.
    Conditional / placeholder actions are refused, never sent.

    Returns (replies, handback_replies, error): replies are
    index-aligned with actions (None where not sent/failed), so
    the caller can tell exactly which step failed; hand-back
    errors are appended, never masking the primary error."""
    actions = list(actions)
    handback_actions = list(handback_actions)
    replies = [None] * len(actions)
    hb_replies = [None] * len(handback_actions)
    errors = []
    try:
        for i, a in enumerate(actions):
            is_hb = bool(getattr(a, "handback", False))
            if not is_hb:
                bound = lease_held is True and foreground is True
                if callable(gate_check):
                    try:
                        gate = gate_check() is True
                    except Exception as e:
                        errors.append(
                            f"step {i} ({a.kind}) refused: "
                            f"gate_check raised "
                            f"{type(e).__name__}: {e}")
                        break
                else:
                    gate = gate_ok is True
                if not bound or not gate:
                    errors.append(
                        f"step {i} ({a.kind}) refused: lease/"
                        "foreground/gate binding missing "
                        f"(lease={lease_held!r} "
                        f"foreground={foreground!r} gate={gate!r})")
                    break
            if not getattr(a, "sendable", False):
                errors.append(
                    f"step {i} ({a.kind}) refusing unsendable "
                    f"placeholder/conditional action ecu={a.ecu}")
                break
            try:
                replies[i] = transport.exchange(a.ecu, a.payload)
            except Exception as e:
                errors.append(f"step {i} ({a.kind}) "
                              f"{type(e).__name__}: {e}")
                break
    finally:
        for i, a in enumerate(handback_actions):
            try:
                if not getattr(a, "sendable", False):
                    raise ValueError(
                        f"refusing unsendable placeholder hand-back "
                        f"{a.kind!r}")
                hb_replies[i] = transport.exchange(a.ecu, a.payload)
            except Exception as e:
                errors.append(f"hand-back step {i} ({a.kind}) "
                              f"{type(e).__name__}: {e}")
    return replies, hb_replies, "; ".join(errors) or None


def simulate_all(now=1000.0):
    """Full write-payload simulation against SimWriteTransport.
    Mock proof behind built+mock-tested; not a car."""
    gate = VehicleGate(t=now, park=True, speed_kmh=0,
                       ignition_on=True, engine_on=False)
    moving = VehicleGate(t=now, park=False, speed_kmh=30,
                         ignition_on=True, engine_on=True)
    checks = []

    def check(name, cond):
        checks.append({"check": name, "ok": bool(cond)})
        assert cond, name

    def run(acts, hb=()):
        return run_sequence(t, acts, hb, lease_held=True,
                            foreground=True, gate_ok=True)

    t = SimWriteTransport()
    # Fault clear: reply-parsed snapshot/reread only.
    cf = fault_clear_flow()
    cf.record_snapshot_reply(0x40, bytes.fromhex("59020c8044152f"), now)
    check("clear-all refused", not cf.request_clear(None, gate, now)[0])
    check("clear non-DME refused (DME-only default)",
          not cf.request_clear(0x40, gate, now)[0])
    cf.record_snapshot_reply(0x12, bytes.fromhex("59020c1381042f"), now)
    check("clear request DME", cf.request_clear(0x12, gate, now)[0])
    ok, act = cf.confirm(0x12, ["138104"], gate, now)
    check("clear confirm emits 14 FF FF FF to 0x12",
          ok and act.payload == b"\x14\xff\xff\xff" and act.ecu == 0x12)
    r, _, err = run([act])
    cf.clear_reply(0x12, b"\x54", now)
    info = cf.pending_actions
    r2, _, err2 = run(info)
    cf.clear_reply(0x12, b"\x71\x01\x0f\x06", now)
    check("clear info erase + reply-parsed reread verified",
          err is None and err2 is None and r == [b"\x54"]
          and [a.payload for a in info] == [b"\x31\x01\x0f\x06"]
          and cf.record_reread_reply(0x12, b"\x59\x02\x0c", now)[0]
          and cf.state == "verified")
    # Exhaust flap: primary first, second only after primary answer.
    flap = ExhaustFlap()
    check("flap moving refused",
          not flap.set_mode("open", moving, now,
                            confirm="flap:open")[0])
    ok, _, acts = flap.set_mode("open", gate, now, confirm="flap:open")
    check("flap probe release 0x12 only, mode unclaimed",
          ok and [a.ecu for a in acts] == [0x12]
          and flap.mode == "auto" and flap.pending_mode == "open")
    run(acts)
    ok, _, acts = flap.probe_reply(b"\x6f\x60\xfd", gate, now)
    check("flap second bank after primary positive",
          ok and [a.ecu for a in acts] == [0x13])
    run(acts)
    ok, _, acts = flap.ack_reply(0x13, b"\x6f\x60\xfd", gate, now)
    check("flap force v1 probe step 0x12",
          ok and acts[0].payload == b"\x2f\x60\xfd\x03\x03\xe8")
    run(acts)
    ok, _, acts = flap.probe_reply(b"\x7f\x2f\x13", gate, now)
    run(acts)
    ok, _, acts = flap.ack_reply(0x13, b"\x7f\x2f\x13", gate, now)
    check("flap force v2 S63TU after NRC13",
          ok and acts[0].payload == b"\x2f\x60\xfd\x03\x19\x99\xff")
    run(acts)
    ok, _, acts = flap.probe_reply(b"\x6f\x60\xfd", gate, now)
    run(acts)
    ok, _, _ = flap.ack_reply(0x13, b"\x6f\x60\xfd", gate, now)
    check("flap variant 2 confirmed open after twin replies",
          ok and flap.variant == 2 and flap.mode == "open"
          and flap.held)
    hb = flap.handback(now, "exit")
    run(hb)
    ok, _, hb2 = flap.handback_reply(0x12, b"\x6f\x60\xfd")
    run(hb2)
    ok2, _, _ = flap.handback_reply(0x13, b"\x6f\x60\xfd")
    check("flap auto hand-back chain both DMEs",
          ok and ok2 and hb[0].payload == b"\x2f\x60\xfd\x00"
          and hb2[0].ecu == 0x13 and not flap.held)
    # xDrive: capability, named confirm, busy retry, restore.
    xd = XDrive()
    check("xdrive no-capability refused",
          not xd.set_mode(0, gate, now, confirm="xdrive:0")[0])
    check("xdrive capability AWD",
          xd.capability(b"\x62\xdb\xe1\x01") == 1)
    ok, _, acts = xd.set_mode(0, gate, now, confirm="xdrive:0")
    check("xdrive RWD write bytes, mode unclaimed pre-readback",
          ok and acts[0].payload == b"\x2e\xdb\xe1\x00"
          and xd.mode == 1)
    check("xdrive NRC21 retry only",
          xd.write_reply(b"\x7f\x2e\x21", 0) == ("busy", True)
          and xd.pending_actions[0].payload == b"\x2e\xdb\xe1\x00")
    xd.write_reply(b"\x6e\xdb\xe1", 0)
    run(xd.pending_actions)
    check("xdrive read-back RWD",
          xd.readback(b"\x62\xdb\xe1\x00", 0)[0])
    restore = xd.restore(now)
    run(restore)
    xd.write_reply(b"\x6e\xdb\xe1", 1)
    run(xd.pending_actions)
    check("xdrive AWD restore write then read-back",
          t.sent[-2:] == [(DSC, b"\x2e\xdb\xe1\x01"),
                          (DSC, b"\x22\xdb\xe1")])
    # CBS evidence sequence: F150/list all modules, poll fallback.
    sr = ServiceReset()
    check("cbs legacy caller-asserted refused",
          not sr.request(0x01, 6, {"avail": 0x50}, gate, now,
                         confirm_item=0x01)[0])
    ok, _, acts = sr.begin(0x01, gate, now, confirm_item=0x01)
    item = bytes([1, 0, 50, 0x10, 3, 40, 0, 0, 0, 0, 0, 0])
    replies = {(0x60, "22f150"): bytes.fromhex("62f1500f2270"),
               (0x60, "221001"): b"\x62\x10\x01" + item,
               (0x12, "22f150"): bytes.fromhex("62f1500f2422"),
               (0x12, "221001"): b"\x62\x10\x01",
               (0x29, "22f150"): bytes.fromhex("62f1500f2100"),
               (0x29, "221001"): b"\x62\x10\x01"}
    for _ in range(6):
        a = acts[0]
        ok, _, acts = sr.reply(a.ecu, replies[(a.ecu,
                                               a.payload.hex())], now)
    check("cbs all-module reads + save evidence step",
          ok and sr.seq.poll_ecu == 0x60 and acts[0].placeholder)
    ok, _, acts = sr.evidence_saved(sr.save_blob, gate, now)
    check("cbs reset bytes exact to owner 0x12",
          ok and acts[0].payload ==
          b"\x2e\x10\x01\x01\x01\x64\x1f\x80\x00\x0f\xff\x0f\x3f"
          b"\xff\x00" and acts[0].ecu == 0x12 and acts[0].unverified)
    run(acts)
    ok, _, acts = sr.reply(0x12, b"\x6e\x10\x01", now)
    after = bytes([1, 0, 50, 0x10, 4, 100, 0, 0, 0, 0, 0, 0])
    ok, _, acts = sr.reply(0x60, b"\x62\x10\x01" + after, now)
    ok, _, acts = sr.reply(0x60, b"\x62\x10\x01" + after, now)
    check("cbs poll + cluster relist took",
          ok and sr.outcome == "took")
    # Service history sequence: copy/marker/lease/rewrite/file verify.
    rec = bytes([14, 12, 0x07, 0xEA, 0, 0, 0, 0, 0, 1]
                + list(b"BMW\x00\x00\x00\x00") + [1, 1]
                + [1, 1, 0, 0, 0, 0, 0, 0])
    hist = workers.HistoryChange()
    st, _, _ = hist.begin_write(b"", b"", rec, "copy-sim",
                                1, 0, 0, "history:write")
    hist.evidence_copy(b"")
    hist.evidence_marker({"copy": "copy-sim", "expect": rec,
                          "add": rec})
    st, _, acts = hist.evidence_lease(True, True)
    check("history rewrite add step to HU 0x63",
          st == workers.OK and acts[0].ecu == 0x63
          and acts[0].data == b"\x31\x01\xa0\x81" + rec)
    st, _, _ = hist.step_reply(b"\x71\x01\xa0\x81\x00", rec)
    check("history sequence ok, no standalone erase",
          st == workers.OK and hist.outcome == "ok"
          and workers.history_plan(1, b"", 1, 0, 0, 1,
                                   backup_saved=1)[0]
          == workers.UNRESOLVED)
    # MStrobe.
    sg = StrobeGate()
    check("strobe no-confirm refused", not sg.start(gate, now)[0])
    check("strobe moving refused",
          not sg.start(moving, now, confirm="strobe:start")[0])
    check("strobe start parked",
          sg.start(gate, now, confirm="strobe:start")[0])
    sg.open_session(f90logic.BDC, gate, now)
    check("strobe dipped held refused",
          not sg.hold_output(0x01, 100, gate, now)[0])
    ok, _, acts = sg.hold_output(0x10, 100, gate, now)
    stop_acts = sg.stop(now)
    check("strobe hold + STOP hand-back 23",
          ok and len(stop_acts) == 23
          and any(a.kind == "bdc-handback" for a in stop_acts))
    # Accent/tools.
    at = AccentTools()
    check("accent restore no-op when nothing applied",
          at.restore_factory() == [])
    check("accent no-backup refused",
          not at.apply_accent("copper", False, gate, now,
                              confirm="accent:copper")[0])
    ok, _, acts = at.apply_accent("copper", True, gate, now,
                                  confirm="accent:copper")
    check("accent placeholder unsendable, unclaimed pre-ack",
          ok and acts and not acts[0].sendable and at.applied is None)
    at.ack(True)
    check("accent applied after ack", at.applied == "copper")
    check("accent factory restore always, restart gated",
          len(at.restore_factory()) == 1
          and len(at.restore_factory(gate, now,
                                     confirm="accent:factory")) == 2)
    check("restart moving refused",
          not at.restart_idrive(moving, now,
                                confirm="accent:restart")[0])
    # Launch.
    la = LaunchArm()
    check("launch arm moving/bool-speed refused",
          not la.arm(moving, now, confirm="launch:arm",
                     speed_kmh=30)[0]
          and not la.arm(gate, now, confirm="launch:arm",
                         speed_kmh=False)[0])
    ok, _, acts = la.arm(gate, now, confirm="launch:arm", speed_kmh=0)
    check("launch arm placeholder, unclaimed pre-ack",
          ok and not acts[0].sendable and not la.armed)
    la.ack(True)
    check("launch armed after ack + disarm hand-back",
          la.armed and bool(la.disarm()) and not la.armed)
    # Tune slot: evidence-bound; arbitrary bytes placeholder.
    ts = TuneSlot()
    check("tune unidentified refused",
          not ts.set_slot(2, gate, now, confirm="tune:2")[0])
    check("tune single-bank profile refused",
          not ts.identify("mhd", {1: {0x12: b"\x2e\x01"}}, 1)[0])
    profile = {1: {0x12: b"\x2e\xf0\x01\x01",
                   0x13: b"\x2e\xf0\x01\x01"},
               2: {0x12: b"\x2e\xf0\x01\x02",
                   0x13: b"\x2e\xf0\x01\x02"}}
    check("tune identify without evidence placeholder-only",
          ts.identify("mhd", profile, 1)[0] and not ts.evidence_ok)
    ok, _, acts = ts.set_slot(2, gate, now, confirm="tune:2")
    check("tune arbitrary bytes never sendable",
          ok and acts and not acts[0].sendable and acts[0].unverified)
    check("tune re-identify while pending refused",
          not ts.identify("mhd", profile, 1)[0])
    check("tune mismatch read-back becomes current",
          not ts.readback({0x12: 1, 0x13: 1})[0] and ts.current == 1)
    # Synthetic captured envelope (mock only, R2): binary-layout
    # marker deriving ROM S63TU2, source-bound request/replies.
    _marker = bytearray(255)
    _marker[:4] = b"BM3_"
    _marker[68:72] = b"~|~_"
    _marker[72:84] = b"#S63TU2ABCDE"
    evidence = {
        "profile_digest": TuneSlot.profile_digest(profile),
        "captured": {
            "ecu": 0x12,
            "marker_request": b"\x23\x14\x80\x7f\xfe\x50\xff",
            "marker_reply": b"\x63" + bytes(_marker),
            "rom_row": "S63TU2",
            "current_readbacks": {
                ecu: {"request": b"\x23\x14\x00\x00\x00\x01\x01",
                      "reply": b"\x63\x00"}
                for ecu in (0x12, 0x13)}}}
    ts2 = TuneSlot()
    check("tune BM3 captured evidence + twin proven sendable",
          ts2.identify("bm3", profile, 1, evidence=evidence)[0]
          and ts2.evidence_ok and ts2.twin_proven)
    ok, _, acts = ts2.set_slot(2, gate, now, confirm="tune:2")
    run(acts)
    ok2, _, acts2 = ts2.write_reply(0x12, b"\x6e\xf0\x01")
    run(acts2)
    check("tune slot conditional twin send + per-bank read-back",
          ok and ok2 and [a.ecu for a in acts] == [0x12]
          and [a.ecu for a in acts2] == [0x13]
          and ts2.readback({0x12: 2, 0x13: 2})[0]
          and ts2.current == 2)
    check("tune restore needs named confirm, target retained",
          not ts2.restore_previous(gate, now)[0])
    ok, _, acts = ts2.restore_previous(gate, now, confirm="tune:1")
    check("tune restore previous slot conditional twin",
          ok and [a.ecu for a in acts] == [0x12]
          and acts[0].payload == b"\x2e\xf0\x01\x01"
          and acts[0].handback)
    return {"ok": all(c["ok"] for c in checks), "checks": checks,
            "sent": [(f"0x{e:02X}", p.hex()) for e, p in t.sent],
            "tier": "built+mock-tested, not car-proven"}
