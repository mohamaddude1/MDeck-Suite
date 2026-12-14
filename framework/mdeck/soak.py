"""Performance/soak harness (phase 4): repeated 36-ECU scans, gateway
lease contention, fair-queue starvation audit. Host/simulation only --
the scan soak runs against sim.SimTransport (in-process) and, on
request, the real-TCP SimGatewayServer; the lease soak uses the real
UDP bind mutex on a caller-chosen localhost port (never 42861 unless
explicitly asked, so a soak cannot fight a real holder by accident).
Timing numbers are this-box measurements, not car predictions: on the
car each ECU exchange is bounded by scan timeouts (0.7 s + 2.0 s retry),
so a full scan with silent ECUs is timeout-dominated by design.
"""
import socket
import statistics
import threading
import time

from . import lease as lease_mod, registry, scan, sim

def _short_repr(v):
    """repr() that cannot crash/blow up on a huge int/str (phase 6:
    repr(10**5000) raises ValueError, int-max-str-digits)."""
    if isinstance(v, int) and not isinstance(v, bool) and abs(v) >= 10**6:
        return "<huge int>"
    r = repr(v)
    return r if len(r) <= 80 else r[:77] + "..."

def _stats(samples_s):
    ms = [s * 1000 for s in samples_s]
    return {"n": len(ms), "total_s": round(sum(samples_s), 4),
            "mean_ms": round(statistics.mean(ms), 3),
            "median_ms": round(statistics.median(ms), 3),
            "min_ms": round(min(ms), 3), "max_ms": round(max(ms), 3),
            "stdev_ms": round(statistics.pstdev(ms), 3) if len(ms) > 1
            else 0.0}

def scan_soak(scans=50, transport_factory=None):
    """N full 36-ECU scans; every scan must return the identical
    status pattern (deterministic fixture), timing stats recorded."""
    if isinstance(scans, bool) or not isinstance(scans, int) \
            or not 1 <= scans <= 10000:
        raise ValueError("scans must be an int in 1..10000")
    factory = transport_factory or (lambda: sim.SimTransport())
    samples, pattern = [], None
    for _ in range(scans):
        t0 = time.perf_counter()
        report = scan.ScanEngine(factory()).scan()
        samples.append(time.perf_counter() - t0)
        got = tuple((r.address, r.status, tuple(r.dtcs))
                    for r in report.results)
        if pattern is None:
            pattern = got
            assert len(report.results) == 36
        elif got != pattern:
            raise AssertionError("scan soak: status pattern drifted "
                                 "between repeated full scans")
    counts = {}
    for _, status, _ in pattern:
        counts[status] = counts.get(status, 0) + 1
    return {"scans": scans, "ecus_per_scan": 36,
            "status_counts": counts, "timing": _stats(samples)}

def tcp_scan_soak(scans=5):
    """Full scans over the real-TCP HSFZ mock gateway (framing path).

    Phase 6 BUG FIX: the transport was never connect()ed, so every
    exchange raised "not connected", all 36 ECUs reported no-answer
    in ~0.6 ms, and the soak "proved" a TCP framing path it never
    touched. Now it connects, uses a healthy 36-ECU fixture (the
    recorded fixture's silent ECUs would make each scan
    timeout-dominated, ~5 s, which is scan-timeout evidence, not
    framing evidence), and asserts the 36-ok pattern every scan."""
    if isinstance(scans, bool) or not isinstance(scans, int) \
            or not 1 <= scans <= 1000:
        raise ValueError("scans must be an int in 1..1000")
    def factory():
        healthy = {e.address: sim.SimEcu() for e in registry.ECUS}
        server = sim.SimGatewayServer(healthy)
        server.__enter__()
        transport = scan.HsfzTransport("127.0.0.1", server.port)
        transport._soak_server = server  # closed by caller below
        transport.connect()
        return transport
    samples = []
    for _ in range(scans):
        transport = factory()
        try:
            t0 = time.perf_counter()
            report = scan.ScanEngine(transport).scan()
            samples.append(time.perf_counter() - t0)
            assert len(report.results) == 36
            counts = {}
            for r in report.results:
                counts[r.status] = counts.get(r.status, 0) + 1
            assert counts == {"ok": 36}, \
                f"TCP soak pattern drifted: {counts} (framing path?)"
        finally:
            transport.close()
            transport._soak_server.__exit__(None, None, None)
    return {"scans": scans, "ecus_per_scan": 36,
            "status_counts": {"ok": 36},
            "timing": _stats(samples)}

def _free_udp_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port

def lease_contention_soak(threads=8, attempts=100, port=None):
    """Real bind-mutex contention: T threads hammer acquire/release.
    Invariant: never more than one holder at a time (checked with an
    atomic in-holder counter); busy verdicts must actually occur.
    UDP nudge delivery may be EPERM in sandboxes -- busy verdict and
    mutex are what is soaked, stated plainly."""
    if isinstance(threads, bool) or not isinstance(threads, int) \
            or isinstance(attempts, bool) \
            or not isinstance(attempts, int) \
            or not 2 <= threads <= 256 \
            or not 1 <= attempts <= 100000:
        raise ValueError("need int threads in 2..256, "
                         "attempts in 1..100000")
    if port is not None and (isinstance(port, bool)
                             or not isinstance(port, int)
                             or not 1 <= port <= 65535):
        raise ValueError(f"bad lease soak port {_short_repr(port)}")
    port = port or _free_udp_port()
    lock = threading.Lock()
    state = {"holders": 0, "max_holders": 0, "grants": 0, "busy": 0}
    barrier = threading.Barrier(threads)
    def worker():
        lease = lease_mod.GatewayLease(port=port)
        barrier.wait(timeout=10)
        for _ in range(attempts):
            if lease.acquire():
                with lock:
                    state["holders"] += 1
                    state["grants"] += 1
                    state["max_holders"] = max(state["max_holders"],
                                               state["holders"])
                # Hold briefly so contention is real, then release.
                time.sleep(0.0002)
                with lock:
                    state["holders"] -= 1
                lease.release()
            else:
                with lock:
                    state["busy"] += 1
    t0 = time.perf_counter()
    pool = [threading.Thread(target=worker) for _ in range(threads)]
    for t in pool:
        t.start()
    for t in pool:
        t.join(timeout=30)
    elapsed = time.perf_counter() - t0
    assert all(not t.is_alive() for t in pool), "lease soak thread hung"
    assert state["max_holders"] == 1, state
    assert state["grants"] + state["busy"] == threads * attempts, state
    return {"threads": threads, "attempts_each": attempts, "port": port,
            "grants": state["grants"], "busy": state["busy"],
            "max_holders": state["max_holders"],
            "elapsed_s": round(elapsed, 4)}

def fair_queue_soak(collectors=16, rounds=25):
    """Deterministic FIFO soak with a fake clock: every collector
    enqueues each round, grants must rotate in exact FIFO order with
    equal grant counts (no starvation among MDeck's own collectors;
    the wire protocol itself has no fairness -- lease.py docstring)."""
    if isinstance(collectors, bool) or not isinstance(collectors, int) \
            or isinstance(rounds, bool) or not isinstance(rounds, int) \
            or not 1 <= collectors <= 1024 \
            or not 1 <= rounds <= 10000:
        raise ValueError("need int collectors in 1..1024, "
                         "rounds in 1..10000")
    now = [1000.0]
    queue = lease_mod.FairLeaseQueue(clock=lambda: now[0],
                                     ticket_ttl_s=60.0)
    names = [f"collector-{i:02d}" for i in range(collectors)]
    order = []
    for _ in range(rounds):
        for name in names:
            queue.enqueue(name)
            now[0] += 0.001
        for name in names:
            assert queue.try_grant(name), f"FIFO grant refused {name}"
            order.append(name)
            queue.release(name)
            now[0] += 0.001
    assert order == names * rounds
    assert set(queue.grants.values()) == {rounds}, queue.grants
    return {"collectors": collectors, "rounds": rounds,
            "grants_each": rounds, "fifo_exact": True}

def run_soak(scans=50, tcp_scans=5, threads=8, attempts=100, log=print):
    report = {"scan": scan_soak(scans),
              "tcp_scan": tcp_scan_soak(tcp_scans),
              "lease": lease_contention_soak(threads, attempts),
              "fair_queue": fair_queue_soak()}
    s = report["scan"]["timing"]
    log(f"scan soak: {scans} full 36-ECU scans, statuses "
        f"{report['scan']['status_counts']}, mean {s['mean_ms']} ms "
        f"median {s['median_ms']} min {s['min_ms']} max {s['max_ms']} "
        f"stdev {s['stdev_ms']} (in-process sim, this box)")
    t = report["tcp_scan"]["timing"]
    log(f"tcp scan soak: {tcp_scans} full scans via HSFZ mock gateway, "
        f"mean {t['mean_ms']} ms max {t['max_ms']}")
    l = report["lease"]
    log(f"lease soak: {l['threads']} threads x {l['attempts_each']} "
        f"attempts on 127.0.0.1:{l['port']}: {l['grants']} grants, "
        f"{l['busy']} busy, max concurrent holders {l['max_holders']}, "
        f"{l['elapsed_s']} s")
    log(f"fair-queue soak: {report['fair_queue']['collectors']} "
        f"collectors x {report['fair_queue']['rounds']} rounds, exact "
        "FIFO, equal grants")
    return report
