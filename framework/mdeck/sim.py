"""Simulated gateway/ECUs, adopting OwlDrive's mock-gateway harness pattern
(tests/mock/test_healthdeck_gateway.py: scripted per-ECU UDS replies over
real HSFZ framing, assertions on the formatted report) with F90 fixtures.

Default fixture = the maintainer's car pattern as recorded phase 1 / Dec 13:
BDC 0x40 fault 804415 st2F, HU 0x63 fault B7F8E5 st2F (the two remaining
after ISTA clear), KAFAS answering at 0x5D (and silent at wrong 0x50),
twin DME separate, a few silent comfort ECUs, one refusing, one slow
(0x78 pending then answer), one flaky (timeout then retry answers).
No VIN, no BMW data: codes are the two already recorded in memory/docs.
"""
import socket
import struct
import threading

from . import registry
from .scan import TransportTimeout, check_read_only

def _check_dtcs(dtcs):
    # Phase 6: a bad fixture (non-hex code, status 256) crashed the
    # gateway thread mid-scan with ValueError instead of failing at
    # construction where the fixture author can see it.
    out = []
    for entry in dtcs:
        if not isinstance(entry, (tuple, list)) or len(entry) != 2:
            raise ValueError(f"bad sim DTC entry {entry!r}")
        code, status = entry
        if not isinstance(code, str) or len(code) != 6 or any(
                c not in "0123456789ABCDEFabcdef" for c in code):
            raise ValueError(f"bad sim DTC code {code!r} (want 6 hex)")
        if isinstance(status, bool) or not isinstance(status, int) \
                or not 0 <= status <= 0xFF:
            raise ValueError(f"bad sim DTC status {status!r}")
        out.append((code.upper(), status))
    return out

def dtc_reply(mask, dtcs):
    out = bytes([0x59, 0x02, mask])
    for code, status in _check_dtcs(dtcs):
        out += bytes.fromhex(code) + bytes([status])
    return out

class SimEcu:
    def __init__(self, dtcs=(), silent=False, refuse_nrc=None, pending=0,
                 flaky_timeouts=0, ident=None):
        if refuse_nrc is not None and (isinstance(refuse_nrc, bool)
                or not isinstance(refuse_nrc, int)
                or not 0 <= refuse_nrc <= 0xFF):
            raise ValueError(f"refuse_nrc {refuse_nrc!r} is not a byte")
        for label, v in (("pending", pending),
                         ("flaky_timeouts", flaky_timeouts)):
            if isinstance(v, bool) or not isinstance(v, int) \
                    or not 0 <= v <= 10000:
                raise ValueError(f"{label} {v!r} must be int 0..10000")
        self.dtcs = _check_dtcs(dtcs)
        self.silent, self.refuse_nrc = bool(silent), refuse_nrc
        self.pending, self.flaky_timeouts = pending, flaky_timeouts
        self.ident = {}
        for did, value in (ident or {}).items():
            if isinstance(did, bool) or not isinstance(did, int) \
                    or not 0 <= did <= 0xFFFF \
                    or not isinstance(value, (bytes, bytearray)) \
                    or len(value) > 1024:
                raise ValueError(f"bad sim ident {did!r}: {value!r}")
            self.ident[did] = bytes(value)
        self.asked = []          # every UDS request, for assertions

    def handle(self, uds):
        self.asked.append(uds)
        # Short/empty UDS from a raw HSFZ client must NRC, not crash
        # the gateway thread with IndexError (cycle-3 fuzz).
        if not uds:
            return bytes([0x7F, 0x00, 0x11])
        if uds[0] in (0x19, 0x22) and len(uds) < 3:
            return bytes([0x7F, uds[0], 0x13])  # incorrect length
        if self.silent:
            raise TransportTimeout("silent ECU")
        if self.flaky_timeouts:
            self.flaky_timeouts -= 1
            raise TransportTimeout("flaky: first attempt lost")
        if self.pending:
            self.pending -= 1
            return bytes([0x7F, uds[0], 0x78])
        if uds == b"\x3e\x00":
            return b"\x7e\x00"
        if uds[:2] == b"\x19\x02":
            if self.refuse_nrc is not None:
                return bytes([0x7F, 0x19, self.refuse_nrc])
            return dtc_reply(uds[2], self.dtcs)
        if uds[0] == 0x22:
            did = (uds[1] << 8) | uds[2]
            if did in self.ident:
                return b"\x62" + uds[1:] + self.ident[did]
            return bytes([0x7F, 0x22, 0x31])
        return bytes([0x7F, uds[0], 0x11])

def f90_fixture():
    """addr -> SimEcu for all 36 registry ECUs (fresh objects per call)."""
    ecus = {e.address: SimEcu() for e in registry.ECUS}
    ecus[0x40].dtcs = [("804415", 0x2F)]        # BDC, recorded pattern
    ecus[0x63].dtcs = [("B7F8E5", 0x2F)]        # HU, recorded pattern
    ecus[0x53].silent = True                    # seat pneumatic L: silent
    ecus[0x59].silent = True                    # seat pneumatic R: silent
    ecus[0x37].refuse_nrc = 0x31                # amplifier refuses 19 02
    ecus[0x5D].pending = 1                      # KAFAS slow: 0x78 then ok
    ecus[0x13].flaky_timeouts = 1               # DME left: retry succeeds
    ecus[0x12].ident = {0xF187: b"SIMDME-R", 0xF197: b"DME8FF_R"}
    ecus[0x13].ident = {0xF187: b"SIMDME-L", 0xF197: b"DME8FF_L"}
    return ecus

class SimTransport:
    """In-process transport with the same contract as HsfzTransport."""
    def __init__(self, ecus=None):
        self.ecus = ecus if ecus is not None else f90_fixture()
        self.log = []            # (ecu, uds) in order: sequential proof
    def exchange(self, ecu, uds, timeout_s):
        check_read_only(uds)
        self.log.append((ecu, bytes(uds)))  # wire requests only
        return self._deliver(ecu, uds)
    def wait_reply(self, ecu, uds, timeout_s):
        """Final reply after 0x78: no new wire request is logged."""
        check_read_only(uds)
        return self._deliver(ecu, uds)
    def _deliver(self, ecu, uds):
        if ecu not in self.ecus:
            # Gateway behaviour for an address the car does not have:
            # NRC 0x25 (this is what asking KAFAS at wrong 0x50 yields).
            if uds == b"\x3e\x00":
                raise TransportTimeout("no unit at address")
            return bytes([0x7F, uds[0], 0x25])
        return self.ecus[ecu].handle(bytes(uds))

class SimGatewayServer:
    """Real TCP HSFZ gateway on localhost, OwlDrive mock style, so the
    HsfzTransport framing/late-reply/alive-check code runs for real.
    inject_late: send a stray reply for another ECU before the real one."""
    def __init__(self, ecus=None, inject_late=False, send_alive=False,
                 inject_duplicate=False, inject_wrong_target=False,
                 inject_corrupt_ctrl=False, truncate_then_close=False,
                 inject_garbage_frame=False):
        self.ecus = ecus if ecus is not None else f90_fixture()
        self.inject_late, self.send_alive = inject_late, send_alive
        # phase-3 fault injection, each fires once on first request
        self.inject_duplicate = inject_duplicate
        self.inject_wrong_target = inject_wrong_target
        self.inject_corrupt_ctrl = inject_corrupt_ctrl
        self.truncate_then_close = truncate_then_close
        self.inject_garbage_frame = inject_garbage_frame
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(1)
        self.port = self.sock.getsockname()[1]
        self.thread = threading.Thread(target=self._serve, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self
    def __exit__(self, *exc):
        self.sock.close()

    @staticmethod
    def _exact(conn, n):
        out = b""
        while len(out) < n:
            chunk = conn.recv(n - len(out))
            if not chunk:
                raise EOFError
            out += chunk
        return out

    def _send(self, conn, ecu, uds, ctrl=1):
        body = bytes([ecu, 0xF4]) + uds
        conn.sendall(struct.pack(">IH", len(body), ctrl) + body)

    def _serve(self):
        try:
            conn, _ = self.sock.accept()
        except OSError:
            return
        with conn:
            conn.settimeout(10)
            try:
                conn.setsockopt(socket.IPPROTO_TCP,
                                socket.TCP_NODELAY, 1)
            except OSError:
                pass
            while True:
                try:
                    header = self._exact(conn, 6)
                except (EOFError, OSError):
                    return
                length, ctrl = struct.unpack(">IH", header)
                if length > 4096:
                    return  # HSFZ frame cap, same as client (cycle 3):
                    # a huge declared length must not park the thread
                try:
                    body = self._exact(conn, length)
                except (EOFError, OSError):
                    return
                if ctrl == 0x13:
                    continue            # alive-check acknowledgement
                if len(body) < 3 or body[0] != 0xF4:
                    continue  # request body is [0xF4 tester, ecu, UDS]
                ecu, uds = body[1], body[2:]
                # Gateway echo frame (ctrl 2), as OwlDrive's mock sends.
                conn.sendall(struct.pack(">IH", len(body), 2) + body)
                if self.send_alive:
                    conn.sendall(struct.pack(">IH", 2, 0x12) + b"\x00\xf4")
                    self.send_alive = False
                if self.inject_late:
                    self._send(conn, 0x12, b"\x59\x02\x0c\xde\xad\xbe\xef")
                    self.inject_late = False
                if self.inject_wrong_target:
                    self._send(conn, ecu ^ 0xFF, b"\x59\x02\x0c\xaa\xbb\xcc\x2f")
                    self.inject_wrong_target = False
                if self.inject_corrupt_ctrl:
                    self._send(conn, ecu, b"\x59\x02\x0c", ctrl=0x77)
                    self.inject_corrupt_ctrl = False
                if self.inject_garbage_frame:
                    body = bytes([ecu, 0x00]) + b"\x99\x99"  # not [ecu,F4]
                    conn.sendall(struct.pack(">IH", len(body), 1) + body)
                    self.inject_garbage_frame = False
                if self.truncate_then_close:
                    conn.sendall(b"\x00\x00\x00")  # partial header, then close
                    return
                try:
                    if ecu not in self.ecus:
                        reply = bytes([0x7F, uds[0], 0x25])
                    else:
                        reply = self.ecus[ecu].handle(uds)
                        # 0x78 pending: send it, then the final reply on
                        # the same request -- client must not resend.
                        for _ in range(20):
                            if reply[:3] != bytes([0x7F, uds[0], 0x78]):
                                break
                            self._send(conn, ecu, reply)
                            reply = self.ecus[ecu].handle(uds)
                except TransportTimeout:
                    continue            # silent: send nothing at all
                self._send(conn, ecu, reply)
                if self.inject_duplicate:
                    self._send(conn, ecu, reply)  # exact duplicate frame
                    self.inject_duplicate = False

class FaultTransport(SimTransport):
    """Scripted fault injection over SimTransport (phase 3). faults:
    {(ecu, service_byte): [action, ...]} consumed one per exchange.
    Actions: 'timeout', ('nrc', code), ('pending', n) handled by SimEcu,
    ('raw', bytes) truncated/corrupt reply, ('stale', bytes) duplicate of
    an earlier reply, ('reset',) ConnectionResetError, ('huge-dtc', n).
    wait_reply faults keyed (ecu, 0x78)."""
    def __init__(self, ecus=None, faults=None):
        super().__init__(ecus)
        # Phase 6: validate the script up front. Previously
        # ("raw", 10**9) allocated a 1 GB bytes at exchange time
        # (bytes(int) zero-fill), ("nrc", 256) crashed mid-scan, and
        # ("huge-dtc", 10**9) built an unbounded reply.
        self.faults = {}
        for key, actions in (faults or {}).items():
            if not isinstance(key, tuple) or len(key) != 2 or any(
                    isinstance(x, bool) or not isinstance(x, int)
                    or not 0 <= x <= 0xFF for x in key):
                raise ValueError(f"bad fault key {key!r} "
                                 "(want (ecu_byte, service_byte))")
            checked = []
            for action in actions:
                if action in ("timeout", "reset"):
                    checked.append(action)
                    continue
                if not isinstance(action, tuple) or len(action) != 2:
                    raise ValueError(f"unknown fault action {action!r}")
                kind, arg = action
                if kind == "nrc":
                    if isinstance(arg, bool) or not isinstance(arg, int) \
                            or not 0 <= arg <= 0xFF:
                        raise ValueError(f"fault nrc {arg!r} not a byte")
                elif kind in ("raw", "stale"):
                    if not isinstance(arg, (bytes, bytearray)) \
                            or len(arg) > 65536:
                        raise ValueError(
                            f"fault {kind} payload must be bytes "
                            "<=65536 (an int would zero-fill allocate)")
                    arg = bytes(arg)
                elif kind == "huge-dtc":
                    if isinstance(arg, bool) or not isinstance(arg, int) \
                            or not 0 <= arg <= 100000:
                        raise ValueError(f"huge-dtc count {arg!r} "
                                         "must be int 0..100000")
                else:
                    raise ValueError(f"unknown fault action {action!r}")
                checked.append((kind, arg))
            self.faults[key] = checked
    def _fault(self, ecu, key):
        q = self.faults.get((ecu, key))
        if not q:
            return None
        action = q.pop(0)
        if action == "timeout":
            raise TransportTimeout("injected timeout")
        if action == "reset":
            raise ConnectionResetError("injected gateway reset")
        kind, arg = action
        if kind == "nrc":
            return bytes([0x7F, key if key != 0x78 else 0x19, arg])
        if kind in ("raw", "stale"):
            return bytes(arg)
        if kind == "huge-dtc":
            return dtc_reply(0x0C, [(f"{i:06X}", 0x2F) for i in range(arg)])
        raise ValueError(f"unknown fault action {action!r}")
    def exchange(self, ecu, uds, timeout_s):
        check_read_only(uds)
        self.log.append((ecu, bytes(uds)))
        r = self._fault(ecu, uds[0])
        return r if r is not None else self._deliver(ecu, uds)
    def wait_reply(self, ecu, uds, timeout_s):
        check_read_only(uds)
        r = self._fault(ecu, 0x78)
        return r if r is not None else self._deliver(ecu, uds)
