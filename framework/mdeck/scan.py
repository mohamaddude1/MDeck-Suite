"""HSFZ-only diagnostic transport interface + sequential scan engine.

Adopted from OwlDrive Health Owl design (v2.20 primary/full scan; v2.28
late-answer hardening: "the link now drops such late answers, and
fault-memory reads wait longer for a unit before moving on") rebuilt to
the F90 profile (docs/f90-profile.md s4, owldrive-addendum.md s3):
- 36-ECU registry, KAFAS 0x5D, twin DME 0x12/0x13 always separate.
- NO learned "not fitted" suppression (OwlDrive units.prefs rejected:
  two bad scans on this car could hide real ECUs). Every selected ECU is
  asked every scan; silence = "no answer", never absent/dead.
- Read-only allowlist enforced in code, exact bytes only (QA 3B
  tightened): 3E 00; 19 02 with mask in {0C, FF, AF}; 22 with DID in
  {F187, F18C, F101, F197} (the ident set the engine reads; F190 VIN
  is NOT sendable). Clear (14), session (10), security (27), write
  (2E/2F), routine (31) can never be sent.
- Timeout + retry-once with longer budget; NRC 0x78 means WAIT for the
  final reply, never resend the request (QA 3B fix: resending 19 02
  after responsePending is wrong UDS; upstream hsfz_exchange loops on
  0x78 inside one exchange). Late/mismatched replies dropped by the
  transport, never handed to the next ECU.
- HSFZ direct (gateway TCP 6801) only. No MOST tunnel (OwlDrive
  diagbridge 42880/42881 rejected: collides Airplay/MTemps ports and
  NBT-AAD via NBTApps is foreign/detection-only: MDeck never
  installs/updates/removes/renumbers it, no second Android Auto
  path, no HUD/cluster sender. Whole scan under the 42861 lease; busy = report,
  never queue or fight.
"""
import math
import socket
import struct
import time
from dataclasses import dataclass, field

from . import registry

def _short_repr(v):
    """repr() that cannot crash/blow up on a huge int/str (phase 6:
    repr(10**5000) raises ValueError, int-max-str-digits)."""
    if isinstance(v, int) and not isinstance(v, bool) and abs(v) >= 10**6:
        return "<huge int>"
    if isinstance(v, (str, bytes, bytearray)) and len(v) > 80:
        v = v[:77]
    try:
        r = repr(v)
    except Exception:
        # Phase 19: a forged object whose __repr__ raises must not
        # crash the refusal path that is trying to name it.
        return f"<{type(v).__name__} repr raised>"
    return r if len(r) <= 80 else r[:77] + "..."

def _hex_short(data):
    return data[:32].hex() + ("..." if len(data) > 32 else "")

READ_ONLY = ("read-only allowlist: 3E 00 / 19 02 {0C,FF,AF} / "
             "22 {F187,F18C,F101,F197} only")
ALLOWED_MASKS = (0x0C, 0xFF, 0xAF)
ALLOWED_DIDS = (0xF187, 0xF18C, 0xF101, 0xF197)

class TransportTimeout(Exception):
    pass

class ReadOnlyViolation(Exception):
    pass

def check_read_only(uds):
    if not isinstance(uds, (bytes, bytearray)):
        raise ReadOnlyViolation(
            f"refusing non-bytes request {_short_repr(uds)}")
    uds = bytes(uds)
    if uds == b"\x3e\x00":
        return
    if len(uds) == 3 and uds[:2] == b"\x19\x02" and uds[2] in ALLOWED_MASKS:
        return
    if len(uds) == 3 and uds[0] == 0x22 \
            and ((uds[1] << 8) | uds[2]) in ALLOWED_DIDS:
        return
    shown = uds[:16].hex() + ("..." if len(uds) > 16 else "")
    raise ReadOnlyViolation(f"refusing to send {shown} "
                            f"({len(uds)}B): {READ_ONLY}")

class HsfzTransport:
    """Direct HSFZ framing, wire-verified against all three upstreams
    (QA 3B): request body = [0xF4 tester, ecu, UDS...], reply body =
    [ecu, 0xF4, UDS...]; header = uint32 length + uint16 control;
    control 1 = diagnostic, 2 = gateway echo (ignored), 0x12 alive
    check -> reply 0x13 [00 F4]. Team 3 sent [ecu, 0xF4] and its sim
    mirrored the reversal, so host tests passed on a frame a real
    gateway would route to 0xF4. Host must be explicit: gateway
    discovery is a QNX-side remainder, never guessed here."""
    MAX_FRAME = 4096  # upstream body[4096] cap (hsfz_core.c)
    MAX_FRAMES = 1000  # junk/alive/echo flood cap per exchange (cycle 3):
    # deadline alone lets a flooding gateway burn CPU / alive-acks for
    # the whole timeout budget; legit exchanges see a handful of frames.

    def __init__(self, host, port=6801):
        if isinstance(port, bool) or not isinstance(port, int) \
                or not 1 <= port <= 65535:
            raise ValueError(f"bad HSFZ port {_short_repr(port)}")
        if not isinstance(host, str) or not host.strip():
            raise ValueError("explicit gateway host required (no discovery "
                             "in host skeleton, no car connection by default)")
        self.host, self.port, self.sock = host, port, None
        self.dropped_late = 0
        self.last_close_error = None

    def connect(self):
        # Phase 19: reconnecting leaked the previous socket
        # (still open to the gateway) under the new one.
        self.close()
        self.sock = socket.create_connection((self.host, self.port), timeout=5)
        # Phase 6: HSFZ is small request/reply frames; Nagle +
        # delayed ACK added ~80 ms per ECU on loopback (2.9 s for a
        # healthy 36-ECU scan that should take milliseconds).
        try:
            self.sock.setsockopt(socket.IPPROTO_TCP,
                                 socket.TCP_NODELAY, 1)
        except OSError:
            pass
        return self

    def close(self):
        # Phase 19: state clears even if close() raises, and
        # close is a safety exit -- recorded, never raised
        # (it previously left sock set and every retry raised).
        sock, self.sock = self.sock, None
        if sock is not None:
            try:
                sock.close()
            except Exception as e:
                self.last_close_error = e

    def _exact(self, n, deadline):
        out = b""
        while len(out) < n:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TransportTimeout("gateway reply deadline exceeded")
            try:
                self.sock.settimeout(remaining)
                chunk = self.sock.recv(n - len(out))
            except Exception as e:
                # Phase 19: a broken socket object raising
                # non-OSError is the same clean transport
                # failure as a reset, not an escaping crash.
                # Timeout, reset, broken pipe: one clean transport
                # failure type for callers (cycle-3 fuzz found raw
                # ConnectionResetError escaping exchange()).
                raise TransportTimeout(f"gateway reply failed ({e})")
            if not chunk:
                raise TransportTimeout("gateway closed connection")
            out += chunk
        return out

    def _read_reply(self, ecu, deadline, expect_sid=None):
        """Read frames until this ECU's diagnostic reply. Overall
        deadline (not per-recv): a gateway streaming junk/alive frames
        cannot hold the exchange open forever (QA 3B); MAX_FRAMES caps
        the flood even inside the deadline (cycle 3)."""
        for _ in range(self.MAX_FRAMES):
            header = self._exact(6, deadline)
            length, ctrl = struct.unpack(">IH", header)
            if length > self.MAX_FRAME:
                raise TransportTimeout(
                    f"oversize HSFZ frame length {length} refused")
            payload = self._exact(length, deadline)
            if ctrl == 0x12:  # alive check: answer and keep waiting
                alive = bytes([0x00, 0xF4])
                self._send(struct.pack(">IH", len(alive), 0x13) + alive)
                continue
            if ctrl != 1 or len(payload) < 2 or payload[1] != 0xF4:
                continue
            if payload[0] != ecu:
                self.dropped_late += 1   # late answer for a previous ECU
                continue                 # never hand it to this request
            uds = payload[2:]
            if expect_sid is not None and uds[:1] == b"\x7f" \
                    and len(uds) >= 2 and uds[1] != expect_sid:
                # Duplicate/late NEGATIVE reply to an earlier service
                # (e.g. 7F 3E arriving during 19 02): drop like a stale
                # positive, never poison this request (QA phase 3).
                self.dropped_late += 1
                continue
            if expect_sid is not None and uds[:1] in (b"\x7e", b"\x59", b"\x62") \
                    and uds[:1] != bytes([expect_sid + 0x40]):
                # Duplicate/late reply to an EARLIER request to this same
                # ECU (e.g. second 7E 00 arriving during 19 02): drop it,
                # never poison the current request (phase 3).
                self.dropped_late += 1
                continue
            return uds
        raise TransportTimeout(
            f"gateway sent {self.MAX_FRAMES} frames with no reply for "
            f"0x{ecu:02X}; refusing junk/alive flood")

    def _send(self, data):
        try:
            self.sock.sendall(data)
        except Exception as e:
            raise TransportTimeout(
                f"gateway send failed ({type(e).__name__})")

    @staticmethod
    def _check_ecu(ecu):
        if isinstance(ecu, bool) or not isinstance(ecu, int) \
                or not 0 <= ecu <= 0xFF:
            raise ValueError(f"bad ECU address {_short_repr(ecu)}")

    @staticmethod
    def _check_timeout(timeout_s):
        # Phase 6: math.isfinite(10**400) OverflowError; an unbounded
        # timeout also parks an exchange (and the lease) for hours.
        # 600 s is far beyond any HSFZ reply budget in the design.
        if isinstance(timeout_s, bool) \
                or not isinstance(timeout_s, (int, float)) \
                or (isinstance(timeout_s, float)
                    and not math.isfinite(timeout_s)) \
                or not 0 < timeout_s <= 600:
            raise ValueError(f"bad timeout {_short_repr(timeout_s)}: must be "
                             "finite, positive, <=600s (checked BEFORE send)")

    def exchange(self, ecu, uds, timeout_s):
        check_read_only(uds)
        self._check_timeout(timeout_s)
        self._check_ecu(ecu)
        if self.sock is None:
            raise TransportTimeout("transport not connected")
        body = bytes([0xF4, ecu]) + bytes(uds)  # [tester, dest, UDS]
        self._send(struct.pack(">IH", len(body), 1) + body)
        return self._read_reply(ecu, time.monotonic() + timeout_s, uds[0])

    def wait_reply(self, ecu, uds, timeout_s):
        """After NRC 0x78: read the final reply WITHOUT resending."""
        check_read_only(uds)
        self._check_timeout(timeout_s)
        self._check_ecu(ecu)
        if self.sock is None:
            raise TransportTimeout("transport not connected")
        return self._read_reply(ecu, time.monotonic() + timeout_s, uds[0])

@dataclass
class EcuResult:
    address: int
    name: str
    sgdb: str
    status: str            # ok|faults|no-answer|refused|unresolved
    dtcs: list = field(default_factory=list)   # [(code_hex, status_byte)]
    ident: dict = field(default_factory=dict)
    detail: str = ""
    attempts: int = 0

@dataclass
class ScanReport:
    results: list
    partial: bool = False
    mode: str = "full"
    plan: object = None   # f90logic.ScanPlan bound to this run
    # (collector path, Phase 17 D17-01); None for direct engine use
    def by_status(self, status):
        return [r for r in self.results if r.status == status]
    def render(self):
        lines = [f"scan mode={self.mode} ecus={len(self.results)}"
                 + (" PARTIAL (cancelled)" if self.partial else "")]
        for r in sorted(self.results,
                        key=lambda r: (r.status != "faults", r.address)):
            shown = r.dtcs[:20]
            dtc = " ".join(f"{c} st{s:02X}" for c, s in shown)
            if len(r.dtcs) > len(shown):
                dtc += f" +{len(r.dtcs) - len(shown)} more"
            lines.append(f"  0x{r.address:02X} {r.sgdb:10s} {r.status:10s} {dtc} {r.detail}".rstrip())
        return "\n".join(lines)

class ScanEngine:
    def __init__(self, transport, mask=0x0C, timeout_s=0.7, retry_timeout_s=2.0,
                 max_pending=5, ident=False):
        if isinstance(mask, bool) or not isinstance(mask, int) \
                or mask not in ALLOWED_MASKS:
            raise ValueError("mask must be 0x0C (headline), 0xFF (detail) or 0xAF")
        for v in (timeout_s, retry_timeout_s):
            HsfzTransport._check_timeout(v)
        if isinstance(max_pending, bool) \
                or not isinstance(max_pending, int) \
                or not 0 <= max_pending <= 100:
            raise ValueError("max_pending must be an int in 0..100 "
                             "(a gateway answering 0x78 forever must "
                             "not park the scan)")
        self.t, self.mask = transport, mask
        self.timeout_s, self.retry_timeout_s = timeout_s, retry_timeout_s
        self.max_pending, self.ident = max_pending, ident

    @staticmethod
    def _is_stale(reply, uds):
        return ((reply[:1] in (b"\x7e", b"\x59", b"\x62")
                 and reply[:1] != bytes([uds[0] + 0x40]))
                or (reply[:1] == b"\x7f" and len(reply) >= 2
                    and reply[1] != uds[0])
                or (uds[0] == 0x22 and reply[:1] == b"\x62"
                    and reply[1:3] != uds[1:3]))

    def _ask(self, ecu, uds):
        """One request: retry-once on timeout, 0x78 extends. Returns
        (reply_bytes, attempts) or raises TransportTimeout."""
        check_read_only(uds)
        attempts = 0
        for budget in (self.timeout_s, self.retry_timeout_s):
            attempts += 1
            try:
                reply = self.t.exchange(ecu, uds, budget)
            except (TransportTimeout, OSError):
                continue  # gateway reset/closed = no-answer, never crash
            if isinstance(reply, bytearray):
                reply = bytes(reply)
            if not isinstance(reply, bytes):
                return b"", attempts  # malformed, scan_one refuses it
            stale = 0
            while stale < 2 and self._is_stale(reply, uds):
                # Stale/duplicate reply to an earlier service (transport
                # should have dropped it; defence in depth, bounded).
                stale += 1
                attempts += 1
                try:
                    reply = self.t.exchange(ecu, uds, budget)
                except (TransportTimeout, OSError):
                    reply = None
                    break
                if isinstance(reply, bytearray):
                    reply = bytes(reply)
                if not isinstance(reply, bytes):
                    return b"", attempts
            if reply is None:
                continue
            pending = 0
            stale_waits = 0
            while True:
                is_pending = reply == bytes([0x7F, uds[0], 0x78])
                # Exact 3-byte pending only: 7F .. 78 + trailing junk
                # is malformed, not responsePending (QA phase 4).
                # Phase 6: a stale reply arriving as the "final"
                # answer after 0x78 (duplicate 7E during 19 02) is
                # dropped and the wait continues, bounded -- the
                # transport should drop it, defence in depth here
                # previously reported it as a malformed refusal.
                if is_pending and pending < self.max_pending:
                    pending += 1  # WAIT, never resend (QA 3B)
                elif not is_pending and pending > 0 \
                        and stale_waits < 2 \
                        and self._is_stale(reply, uds):
                    stale_waits += 1
                else:
                    break
                wait = getattr(self.t, "wait_reply", None)
                if wait is None:
                    break  # transport cannot wait: report as-is
                try:
                    reply = wait(ecu, uds, self.retry_timeout_s)
                except (TransportTimeout, OSError):
                    e = TransportTimeout(f"0x{ecu:02X} pending then silent")
                    e.attempts = attempts
                    raise e
                # Phase 6: wait_reply returns were not normalised --
                # None/str/int crashed scan_one with TypeError/
                # AttributeError instead of a malformed refusal.
                if isinstance(reply, bytearray):
                    reply = bytes(reply)
                if not isinstance(reply, bytes):
                    return b"", attempts
            return reply, attempts
        e = TransportTimeout(f"0x{ecu:02X} silent after retry")
        e.attempts = attempts
        raise e

    def scan_one(self, ecu):
        r = EcuResult(ecu.address, ecu.name, ecu.sgdb, "no-answer")
        presence_proven = False
        try:
            reply, n = self._ask(ecu.address, b"\x3e\x00")
            r.attempts += n
            if reply != b"\x7e\x00":
                # Garbage/empty presence reply is not presence (QA 3B).
                if len(reply) == 3 and reply[:2] == b"\x7f\x3e":
                    nrc = reply[2]
                    # Consistent NRC labels (Phase 12 D-L1): 0x25
                    # gateway-not-responding = no-answer, 0x78
                    # pending-exhaustion = unresolved, else refused.
                    r.status = ("no-answer" if nrc == 0x25 else
                                "unresolved" if nrc == 0x78 else
                                "refused")
                    r.detail = f"3E NRC {nrc:02X}"
                else:
                    r.status = "refused"
                    r.detail = f"malformed 3E reply {_hex_short(reply)}"
                return r
            presence_proven = True   # positive 3E: unit is there
            reply, n = self._ask(ecu.address, bytes([0x19, 0x02, self.mask]))
            r.attempts += n
        except TransportTimeout as e:
            r.attempts += getattr(e, "attempts", 0)
            if presence_proven:
                # Never plain no-answer for a presence-proven ECU.
                r.status = "unresolved"
                r.detail = ("presence proven (3E positive); fault "
                            "read timed out (not absent/dead)")
            else:
                r.detail = "did not answer this scan (not absent/dead)"
            return r
        except Exception as e:
            # Phase 19: scan() already isolated a non-timeout
            # transport error per ECU, but direct scan_one()
            # callers got the raw exception and lost the result
            # shape.  Same verdict here: unresolved, presence
            # distinction kept, never absent/dead.
            r.status = "unresolved"
            r.detail = (f"transport error {type(e).__name__} "
                        "(not absent/dead)"
                        + ("; presence proven (3E positive)"
                           if presence_proven else ""))
            return r
        if reply[:1] == b"\x7f":
            if len(reply) != 3 or reply[1] != 0x19:
                r.status = "refused"
                r.detail = f"malformed 7F reply {_hex_short(reply)}"
                return r
            nrc = reply[2]
            # 0x25 = gateway says unit not responding; 0x78 =
            # pending exhausted.  Presence was proven by 3E, so
            # neither is plain no-answer/refused (D-L1).
            r.status = "unresolved" if nrc in (0x25, 0x78) else "refused"
            r.detail = (f"19 02 NRC {nrc:02X} (presence proven "
                        "by 3E positive)")
            return r
        if len(reply) < 3 or reply[:2] != b"\x59\x02" \
                or reply[2] != self.mask or (len(reply) - 3) % 4:
            # Mask echo must match the request (QA 3B).
            r.status, r.detail = "refused", f"malformed 59 reply {_hex_short(reply)}"
            return r
        if len(reply) > HsfzTransport.MAX_FRAME:
            r.status = "refused"
            r.detail = f"oversize 59 reply {len(reply)}B refused (frame cap)"
            return r
        seen = {}
        for i in range(3, len(reply), 4):
            rec = (reply[i:i+3].hex().upper(), reply[i+3])
            if rec[0] in seen:
                # Duplicate code, exact or differing status
                # (Phase 17 D17-07): malformed reply, refused --
                # same rule as f90logic.parse_dtc_reply /
                # fault_details, so a reply cannot scan as
                # "faults" yet refuse as a clear snapshot.
                # One code, one record; evidence is never
                # silently deduped.  No upstream duplicate rule
                # exists in the clones; fail-closed is MDeck's.
                r.dtcs = []
                r.status = "refused"
                r.detail = (f"malformed 59 reply: duplicate DTC "
                            f"code {rec[0]}"
                            + (" with differing status"
                               if seen[rec[0]] != rec[1] else ""))
                return r
            seen[rec[0]] = rec[1]; r.dtcs.append(rec)
        r.status = "faults" if r.dtcs else "ok"
        if self.ident:
            for did in ALLOWED_DIDS:
                try:
                    rep, _ = self._ask(ecu.address, bytes([0x22, did >> 8, did & 0xFF]))
                    if rep[:3] == bytes([0x62, did >> 8, did & 0xFF]) \
                            and len(rep) <= 259:  # ident values are short;
                        r.ident[f"{did:04X}"] = rep[3:].hex()  # huge = corrupt
                except Exception:
                    # Ident is optional evidence: any transport
                    # failure here (Phase 14) leaves ident absent,
                    # never destroys the fault result above.
                    pass
        return r

    def scan(self, mode="full", group=None, address=None, previous=None,
             cancel=None, progress=None):
        ecus = registry.select(mode, group, address, previous)
        results, partial = [], False
        for i, ecu in enumerate(ecus):
            if cancel is not None:
                try:
                    cancelled = cancel()
                except Exception:
                    # A broken cancel check fails closed (Phase
                    # 14): stop partial rather than scan on blind.
                    cancelled = True
                if cancelled:
                    partial = True
                    break
            try:
                results.append(self.scan_one(ecu))
            except Exception as e:
                # Per-ECU isolation (Phase 14): an unexpected
                # transport error on one ECU is that ECU
                # unresolved, never the loss of the other 35
                # results.  Sequential, one at a time, as before.
                results.append(EcuResult(
                    ecu.address, ecu.name, ecu.sgdb, "unresolved",
                    detail=(f"transport error "
                            f"{type(e).__name__} "
                            "(not absent/dead)")))
            if progress:
                try:
                    progress(i + 1, len(ecus))
                except Exception:
                    # Presentation callback: its failure must not
                    # destroy scan evidence (Phase 14).
                    pass
        return ScanReport(results, partial=partial, mode=mode)
