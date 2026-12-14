"""Shared diagnostic-gateway lease, wire-compatible with all three upstreams.

Proven mechanism (adopted, not reinvented): a loopback UDP bind on
127.0.0.1:42861 IS the mutex. A waiter that finds it held sends a 1-byte
"waiting" datagram; the holder yields once its minimum lease has elapsed.
Constants identical in CalgonDD diagnostic_lease.h, iDriveDeck
diagnostic_lease.h and OwlDrive gw_lease.h: lease 500 ms, minimum 140 ms,
retry 300 ms; yield delay 350 ms (CalgonDD) vs 165 ms (iDriveDeck/OwlDrive)
-- MDeck uses 165 ms (majority + OwlDrive scan behaviour). CalgonDD's
test_upstream_ports.py deliberately keeps 42861 shared "so their gateway
turns are ordered across both". One-shot diagnostics (full scan) reserve
the same lease for the whole scan and report busy instead of queueing
(OwlDrive gw_reserve: "Diagnostics busy. Try again").

There is no wire heartbeat upstream: "heartbeat" here is the local
should_yield() poll a holder runs between request groups, which also
renews its local lease window. Step-aside = release immediately when the
app loses foreground (reverse/PDC/call/other screen).
"""
import math
import socket
import time

def _short_repr(v):
    """repr() that cannot crash/blow up on a huge int/str (phase 6:
    repr(10**5000) raises ValueError, int-max-str-digits)."""
    if isinstance(v, int) and not isinstance(v, bool) and abs(v) >= 10**6:
        return "<huge int>"
    r = repr(v)
    return r if len(r) <= 80 else r[:77] + "..."

LEASE_HOST, LEASE_PORT = "127.0.0.1", 42861
LEASE_MS, MIN_LEASE_MS, YIELD_MS, RETRY_MS = 500, 140, 165, 300

def _clock_ok(now):
    """A usable monotonic reading: finite and float-convertible.
    Phase 6: math.isfinite(10**400) raised OverflowError AFTER the
    socket was bound, leaking the held mutex with until=None; a
    huge-int clock is a broken clock, never a hold."""
    if isinstance(now, bool) or not isinstance(now, (int, float)):
        return False
    try:
        return math.isfinite(float(now)) and abs(now) <= 10**15
    except OverflowError:
        return False

class GatewayLease:
    def __init__(self, port=LEASE_PORT, clock=time.monotonic, inbox=None):
        # inbox: optional list simulating delivered nudges for host tests
        # in sandboxes where UDP sendto is EPERM (verified on this box);
        # on the car the datagram arrives on the bound socket itself.
        self.port, self.clock, self.inbox = port, clock, inbox
        self.sock = None
        self.acquired_at = None
        self.until = None
        self.waiter_seen = False  # nudge consumed early must not be lost
        self.retry_at = None      # yield backoff: now+YIELD_MS (upstream
                                  # retry_at=now+DIAGNOSTIC_YIELD_MS)
        self.last_error = None

    def acquire(self):
        """True if acquired; False if busy (holder nudged with 1 byte).
        Re-acquiring a lease this object already holds is idempotent
        (QA 3B: it previously nudged itself and reported busy)."""
        if self.sock is not None:
            if self.sock.fileno() != -1:
                return True
            # Phase 6: socket closed under us (heartbeat noticed,
            # acquire did not): claiming the lease while another
            # holder can bind breaks the mutex. Drop and re-acquire.
            self.sock = None
            self.until = None
            self.waiter_seen = False
        if isinstance(self.port, bool) or not isinstance(self.port, int) \
                or not 1 <= self.port <= 65535:
            # port 0 binds an ephemeral socket per object: two holders
            # would both "acquire" and the mutex would not exist.
            raise ValueError(f"bad lease port {_short_repr(self.port)}")
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setblocking(False)
        try:
            s.bind((LEASE_HOST, self.port))
        except OSError as e:
            self.last_error = e
            try:
                s.bind((LEASE_HOST, 0))  # ephemeral source for the nudge
                s.sendto(b"\x01", (LEASE_HOST, self.port))  # waiting nudge
            except OSError:
                pass  # nudge is best-effort; busy verdict stands either way
            finally:
                s.close()
            return False
        self.sock = s
        self.waiter_seen = False  # no stale waiter from a previous hold
        self.retry_at = None
        try:
            self.acquired_at = self.clock()
        except Exception:
            # QA p5: a raising clock left the socket bound/held with
            # until=None and heartbeat crashed. Broken clock = no hold.
            s.close(); self.sock = None
            raise ValueError("lease clock raised; refusing to hold")
        if not _clock_ok(self.acquired_at):
            # Phase 5: a NaN clock made until=NaN and heartbeat never
            # yielded. A broken clock must not hold the mutex.
            s.close()
            self.sock = None
            raise ValueError("lease clock returned a non-finite time")
        self.until = self.acquired_at + LEASE_MS / 1000
        return True

    def heartbeat(self):
        """Poll for a waiter; True means step aside now.

        Mirrors upstream gateway_should_yield: yield only once the minimum
        lease has let the holder finish a short group, i.e. when the
        remaining window is <= LEASE_MS-MIN_LEASE_MS (or expired) AND a
        waiting datagram arrived. Uncontended holders renew the window."""
        if self.sock is None:
            return True
        try:
            now = self.clock()
        except Exception:
            return True  # broken clock: step aside (QA p5)
        if not _clock_ok(now) or self.until is None \
                or not _clock_ok(self.until):
            return True  # broken clock: step aside, never hold (phase 5)
        if self.sock.fileno() == -1:  # closed under us: lease is gone
            self.sock = None
            return True
        waiting = bool(isinstance(self.inbox, list) and self.inbox
                       and self.inbox.pop(0))
        try:
            waiting = waiting or len(self.sock.recv(1)) > 0
        except OSError:
            # BlockingIOError (no waiter) and ConnectionResetError
            # (ICMP unreachable on some stacks) both mean: no nudge
            # read this poll; never crash the holder (QA phase 3).
            pass
        self.waiter_seen = self.waiter_seen or waiting
        if self.waiter_seen and (now >= self.until or
                        self.until - now <= (LEASE_MS - MIN_LEASE_MS) / 1000):
            self.retry_at = now + YIELD_MS / 1000
            return True
        if not self.waiter_seen and now >= self.until:
            self.until = now + LEASE_MS / 1000  # renew uncontended lease
        return False

    def release(self):
        if self.sock is not None:
            self.sock.close()
            self.sock = None
        self.waiter_seen = False
        self.until = None
        self.acquired_at = None
        self.retry_at = None

    __enter__ = lambda self: self if self.acquire() else (_ for _ in ()).throw(
        RuntimeError("diagnostics busy: gateway lease held by another app"))
    def __exit__(self, *exc):
        self.release()

    # Phase 3 introspection (host model; no wire change).
    @property
    def held(self):
        return self.sock is not None
    def expired(self):
        """Local lease window elapsed. NOTE: expiry alone does not free
        the wire mutex -- only release()/holder-process death (socket
        close) does. A hung holder blocks waiters indefinitely upstream;
        that is stated, not papered over."""
        if self.sock is None or self.until is None:
            return False
        try:
            now = self.clock()
        except Exception:
            return True  # broken clock: treat as expired (QA p5)
        return not _clock_ok(now) or now >= self.until

class FairLeaseQueue:
    """FIFO fairness model for MDeck collectors IN ONE PROCESS sharing a
    gateway turn. Honest scope: the upstream wire protocol (UDP bind
    mutex + 1-byte nudge, 300 ms retry) has NO fairness -- first binder
    wins, a foreign app cannot be queued. This queue only orders our
    own collectors before they contend for the wire lease, bounding
    starvation among them; it must never be described as wire fairness.
    Stale tickets expire; a crashed holder's turn passes to the head;
    NBT-AAD-active pauses granting (NBT-AAD is never queued behind us
    and never nudged-fought)."""
    def __init__(self, clock=time.monotonic, ticket_ttl_s=5.0):
        if not _clock_ok(ticket_ttl_s) or ticket_ttl_s <= 0:
            raise ValueError("ticket_ttl_s must be finite and positive")
        self.clock, self.ticket_ttl_s = clock, ticket_ttl_s
        self.queue = []          # [(name, enqueued_at)] FIFO
        self.holder = None
        self.nbt_aad_active = False
        self.grants = {}         # name -> grant count (starvation audit)

    def _now(self):
        # Cycle 2 fix: a NaN clock made every ticket look stale, so
        # enqueue succeeded then try_grant silently emptied the queue
        # and starved forever. Broken clock = refuse, like
        # GatewayLease; never grant on an untrusted time.
        try:
            now = self.clock()
        except Exception as e:
            raise ValueError("lease queue clock raised; refusing") from e
        if not _clock_ok(now):
            raise ValueError("lease queue clock returned a "
                             "non-finite time; refusing")
        return now

    def _expire_stale(self):
        now = self._now()
        self.queue = [(n, t) for n, t in self.queue
                      if now - t <= self.ticket_ttl_s or n == self.holder]

    # Phase 6 resource caps: in-process model, but an unbounded
    # queue/grants dict is still unbounded allocation for a caller
    # feeding it generated names. Real collectors are a handful.
    MAX_QUEUE = 1024
    MAX_NAMES = 4096

    @staticmethod
    def _check_name(name):
        if not isinstance(name, str) or not name.strip() \
                or len(name) > 128:
            raise ValueError("queue name must be a non-empty string "
                             "<=128 chars (None previously granted "
                             "itself)")

    def enqueue(self, name):
        self._check_name(name)
        self._expire_stale()
        # Re-enqueue = waiter heartbeat (upstream 300 ms retry): refresh
        # the ticket timestamp, keep FIFO position.
        self.queue = [(n, self._now() if n == name else t)
                      for n, t in self.queue]
        if name != self.holder and name not in [n for n, _ in self.queue]:
            if len(self.queue) >= self.MAX_QUEUE:
                raise ValueError("lease queue full "
                                 f"({self.MAX_QUEUE} tickets); refusing")
            if name not in self.grants \
                    and len(self.grants) >= self.MAX_NAMES:
                raise ValueError("lease queue name table full; refusing")
            self.queue.append((name, self._now()))
        return [n for n, _ in self.queue].index(name) \
            if name in [n for n, _ in self.queue] else -1

    def try_grant(self, name):
        """Grant only to the FIFO head, only when free and NBT-AAD idle."""
        self._check_name(name)
        self._expire_stale()
        if self.holder == name:
            return True
        if self.holder is not None or self.nbt_aad_active:
            return False
        if not self.queue or self.queue[0][0] != name:
            return False
        self.queue.pop(0)
        self.holder = name
        self.grants[name] = self.grants.get(name, 0) + 1
        return True

    def release(self, name):
        self._check_name(name)
        if self.holder == name:
            self.holder = None

    def holder_crashed(self):
        """Holder process died: wire socket closes, turn passes on."""
        self.holder = None

    def set_nbt_aad_active(self, active):
        self.nbt_aad_active = bool(active)
