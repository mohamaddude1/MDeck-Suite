"""Shared collector: the one gateway client every MDeck app goes through.

Rules (merge-plan + f90-profile, all upstream-proven):
- Foreground app only polls; background residents (accent/effects) never
  touch ECUs. WarmDeck's read-only-while-open discipline generalised.
- Every diagnostic session runs under the shared 42861 lease. Busy means
  report "diagnostics busy" and stop -- never queue, never fight another
  collector (incl. NBT-AAD diagnostics / legacy suite workers).
- Step aside instantly on losing foreground (reverse/PDC/call/other
  screen): release the lease, keep partial results labelled partial.
- HSFZ-only when NBT-AAD present (and in v1: always). No MOST tunnel.
- NBT-AAD via NBTApps is foreign, detection-only: MDeck never
  installs/updates/removes/renumbers it; no second Android Auto
  path, no HUD/cluster sender conflict.  Detection only changes
  MDeck diagnostics to HSFZ-only / busy, never NBT-AAD itself.
"""
from .lease import GatewayLease
from .scan import ScanEngine

class DiagnosticsBusy(Exception):
    pass

class SharedCollector:
    def __init__(self, transport, lease=None, nbt_aad_present=False,
                 nbt_aad_active=None):
        self.transport = transport
        self.lease = lease if lease is not None else GatewayLease()
        self._scanning = False
        self.nbt_aad_present = nbt_aad_present
        # nbt_aad_active: bool or callable (detection only).  When
        # foreign NBT-AAD is actively using the gateway, MDeck does
        # not contend: no acquire, no nudge, busy report.
        self.nbt_aad_active = nbt_aad_active
        self.foreground = True
        self.last_scan_plan = None
        self.transport_kind = "HSFZ-only"  # MOST disabled unconditionally v1

    def step_aside(self):
        """Reverse/PDC/call/other screen/NBT-AAD needs the gateway."""
        self.foreground = False
        self.lease.release()

    def resume(self):
        self.foreground = True

    def scan(self, mode="full", group=None, address=None,
             previous=None, progress=None, **scan_kw):
        """Leased selective scan (Phase 17 D17-01): full / quick
        (17 primary) / group / single / faulty re-scan, all
        under the same foreground + 42861 lease + NBT-AAD-busy
        discipline as full_scan -- selective modes no longer
        bypass the collector.  ``previous`` may be a ScanReport
        or its results list (faulty mode).  The f90logic
        ScanPlan for this exact run is bound to the report
        (report.plan, collector.last_scan_plan): started only
        after the lease is held, recorded per ECU, cancelled
        (partial) on step-aside/cancel, never auto-resumed.
        Mode/group/address/previous validation happens BEFORE
        any lease acquire, so a bad selection takes no lease.
        scan_kw goes to ScanEngine (mask/timeouts/ident);
        passing mode/group/address/previous there is refused
        explicitly instead of a ScanEngine TypeError."""
        from .f90logic import ScanPlan
        bad = [k for k in ("mode", "group", "address", "previous",
                           "cancel", "progress") if k in scan_kw]
        if bad:
            raise TypeError(
                f"scan() got {bad} in engine kwargs; pass "
                "mode/group/address/previous/progress to "
                "collector.scan(...) directly (leased path)")
        if previous is not None and hasattr(previous, "results"):
            previous = previous.results
        plan = ScanPlan(mode, group, address, previous)
        self.last_scan_plan = plan
        if self._scanning:
            # A nested scan would acquire idempotently, then RELEASE
            # the outer scan's lease on exit, leaving it unleased
            # mid-scan (QA phase 3). Refuse, never queue.
            raise DiagnosticsBusy(
                "scan already running on this collector; nested scan "
                "refused (lease would be released under the outer scan)")
        if not self.foreground:
            raise DiagnosticsBusy("app not in foreground; not polling")
        # Fail closed on a raising detection probe (Phase 13
        # D-L1), same helper run_write uses: unknown foreign
        # activity = busy, never an escaping exception.
        if self._nbt_aad_active():
            raise DiagnosticsBusy(
                "NBT-AAD active: diagnostics busy, not contending "
                "(no lease acquire, no nudge; NBT-AAD untouched)")
        if getattr(self.lease, "held", False):
            # Phase 6: acquire() is idempotent for the holder, so a
            # lease object shared with (or pre-acquired by) another
            # collector looked like success here and this scan then
            # RELEASED the other holder's lease on exit. A lease
            # already held on entry is busy, whoever holds it.
            raise DiagnosticsBusy(
                "diagnostics busy: gateway lease already held "
                "(shared/pre-acquired lease object); not contending, "
                "not releasing another holder's lease")
        if not self.lease.acquire():
            raise DiagnosticsBusy(
                "diagnostics busy: gateway lease 127.0.0.1:42861 held by "
                "another app; try again (no queueing, upstream semantics)")
        self._scanning = True
        try:
            ok, why = plan.start(True, foreground=True,
                                 transport="HSFZ",
                                 nbt_aad_active=False)
            if not ok:   # unreachable given checks above; fail closed
                raise DiagnosticsBusy(why)
            engine = ScanEngine(self.transport, **scan_kw)
            # Cancel between ECUs if we lose foreground or a waiter has
            # been pending past the minimum lease.
            report = engine.scan(
                mode, group, address, previous,
                cancel=lambda: not self.foreground
                or self.lease.heartbeat(),
                progress=progress)
            for r in report.results:
                plan.record(r.address, r.status)
            if report.partial:
                plan.cancel("stepped aside / cancelled mid-scan; "
                            "partial results labelled partial")
            report.plan = plan
            return report
        finally:
            self._scanning = False
            self.lease.release()

    def full_scan(self, **scan_kw):
        """Full 36-ECU scan; selective modes go through scan()
        (same lease).  mode/group/address/previous here are
        refused explicitly, never silently full-scanned."""
        bad = [k for k in ("mode", "group", "address", "previous")
               if k in scan_kw]
        if bad:
            raise TypeError(
                f"full_scan() got {bad}: use collector.scan("
                "mode=..., group=..., address=..., "
                "previous=...) for the leased selective path")
        return self.scan("full", **scan_kw)

    def _nbt_aad_active(self):
        if not callable(self.nbt_aad_active):
            return self.nbt_aad_active
        try:
            return self.nbt_aad_active()
        except Exception:
            return True   # unknown foreign activity: busy (R3)

    def run_write(self, actions, handback_actions=(), gate_check=None):
        """Bound write-sequence runner (Phase 12 D-M8, re-audit R3).

        Foreground + lease + per-actuation gate re-check for
        non-handback actions.  gate_check is REQUIRED for
        actuation: without a callable Park/speed-0 witness
        nothing actuates (the vehicle gate is never defaulted
        True).  Hand-back always runs (step-aside, gate loss,
        exception, NBT-AAD active, lease held elsewhere) and is
        never gated -- decided explicitly (fix2): returning
        held outputs to auto outweighs contention, hand-back
        actions are idempotent releases, and the error string
        names the contention so it is never silent.  That
        includes handback=True actions inside ``actions``
        itself (Phase 14 D-H2): on early-refusal paths they are
        partitioned out and run, replies index-aligned with the
        original list, exactly like the separate
        handback_actions= argument -- an adapter STOP list
        passed as ``actions`` therefore still sends 23/23 under
        contention.  On the bound path the list runs in the
        caller's original order (Phase 15 D-M1: mixed lists are
        never resequenced; run_sequence gates per actuation,
        never gates hand-backs, and extracts remaining
        hand-backs after a failure).  Only handback is True
        partitions (a forged handback=1 opens nothing), in
        handback_actions= too (D-M2).
        NBT-AAD active = busy for actuation, no queueing, NBT-AAD
        itself untouched (detection-only).  A raising
        gate/active/lease check fails closed structured, never
        escapes.  Returns (replies, handback_replies, error)
        index-aligned.  Transport may be exchange(ecu, payload)
        (sim) or exchange(ecu, payload, timeout_s) (HSFZ-shaped)."""
        from .writeops import run_sequence
        actions = list(actions)
        handback_actions = list(handback_actions)
        # Partition (D-H2): hand-back-flagged actions always run;
        # the rest are bound actuation.  Relative order within
        # each class is preserved.
        hb_idx = [i for i, a in enumerate(actions)
                  if getattr(a, "handback", False) is True]
        act_idx = [i for i in range(len(actions))
                   if i not in set(hb_idx)]
        hb_in_actions = [actions[i] for i in hb_idx]
        actuation = [actions[i] for i in act_idx]

        class _T:
            def __init__(self, inner):
                self.inner = inner

            def exchange(self, ecu, payload):
                import inspect
                try:
                    n = len(inspect.signature(
                        self.inner.exchange).parameters)
                except (TypeError, ValueError):
                    n = 2
                if n >= 3:
                    return self.inner.exchange(ecu, payload, 2.0)
                return self.inner.exchange(ecu, payload)

        transport = _T(self.transport)

        def merge(act_replies, all_hb_replies, err):
            replies = [None] * len(actions)
            for i, r in zip(act_idx, act_replies):
                replies[i] = r
            for i, r in zip(hb_idx,
                            all_hb_replies[:len(hb_in_actions)]):
                replies[i] = r
            return (replies,
                    all_hb_replies[len(hb_in_actions):], err)

        def refused(why):
            # Early refusal: no actuation, every hand-back runs.
            _r, hb, err = run_sequence(
                transport, [], hb_in_actions + handback_actions)
            return merge([None] * len(actuation), hb,
                         why + (f"; {err}" if err else ""))

        if not self.foreground or self._nbt_aad_active():
            return refused(
                "app not in foreground" if not self.foreground
                else "NBT-AAD active (foreign, detection-only): "
                     "diagnostics busy, not contending")
        if getattr(self.lease, "held", False):
            return refused("diagnostics busy: lease already "
                           "held; not contending")
        if actuation and not callable(gate_check):
            # A pure hand-back list needs no gate witness (D-H2).
            return refused(
                "refused: gate_check witness required for "
                "actuation (Park/speed-0 never defaulted)")
        if not self.lease.acquire():
            return refused("diagnostics busy: gateway lease "
                           "held by another app; try again "
                           "(no queueing)")
        try:
            def bound_gate():
                if not self.foreground or self._nbt_aad_active():
                    return False
                if self.lease.heartbeat():
                    return False   # waiter/step-aside: hand back
                return gate_check() is True
            # Bound path: original order, no partition reorder.
            return run_sequence(
                transport, actions, handback_actions,
                lease_held=True, foreground=True,
                gate_check=bound_gate)
        finally:
            self.lease.release()
