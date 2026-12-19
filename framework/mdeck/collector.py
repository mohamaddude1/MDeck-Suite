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


class _PrecheckPassed(Exception):
    """Internal control flow: run_write prechecks passed and
    the lease is held; the bound path proceeds."""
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
        self.last_step_aside_error = None
        self.last_scan_plan = None
        self.transport_kind = "HSFZ-only"  # MOST disabled unconditionally v1

    def step_aside(self):
        """Reverse/PDC/call/other screen/NBT-AAD needs the gateway.
        Phase 19: a raising lease.release() escaped this safety
        exit (foreground was already False, but the caller got a
        crash instead of a step-aside).  Record and return; the
        lease state is then unknown and the next acquire/held
        check says so honestly."""
        self.foreground = False
        try:
            self.lease.release()
        except Exception as e:
            from .f90logic import safe_exc_text
            self.last_step_aside_error = (
                f"lease release raised {safe_exc_text(e)}; "
                "lease state unknown")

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
        explicitly instead of a ScanEngine TypeError.
        RD17-03: engine kwargs are validated (engine built)
        before lease/plan-start, last_scan_plan is assigned
        only once the lease is held, and the plan is
        cancelled on any exception path -- a refusal or bad
        kwarg never leaves a phantom idle/running plan in
        place of the last real one."""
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
        engine = ScanEngine(self.transport, **scan_kw)
        if self._scanning:
            # A nested scan would acquire idempotently, then RELEASE
            # the outer scan's lease on exit, leaving it unleased
            # mid-scan (QA phase 3). Refuse, never queue.
            raise DiagnosticsBusy(
                "scan already running on this collector; nested scan "
                "refused (lease would be released under the outer scan)")
        if self.foreground is not True:
            # Phase 19: type-strict like every other witness;
            # foreground=1/"yes" previously polled.
            raise DiagnosticsBusy("app not in foreground; not polling")
        # Fail closed on a raising detection probe (Phase 13
        # D-L1), same helper run_write uses: unknown foreign
        # activity = busy, never an escaping exception.
        if self._nbt_aad_active():
            raise DiagnosticsBusy(
                "NBT-AAD active: diagnostics busy, not contending "
                "(no lease acquire, no nudge; NBT-AAD untouched)")
        try:
            held = getattr(self.lease, "held", False)
        except Exception as e:
            # Phase 18: a raising lease check (broken clock/port
            # in GatewayLease.acquire, foreign lease object) is
            # busy structured, never an escaping exception with
            # the plan state ambiguous.  Nothing was sent and
            # last_scan_plan still names the last real scan.
            from .f90logic import safe_exc_text
            raise DiagnosticsBusy(
                "diagnostics busy: gateway lease check raised "
                f"{safe_exc_text(e)}; not contending, "
                "nothing sent") from None
        if held:
            # Phase 6: acquire() is idempotent for the holder, so a
            # lease object shared with (or pre-acquired by) another
            # collector looked like success here and this scan then
            # RELEASED the other holder's lease on exit. A lease
            # already held on entry is busy, whoever holds it.
            raise DiagnosticsBusy(
                "diagnostics busy: gateway lease already held "
                "(shared/pre-acquired lease object); not contending, "
                "not releasing another holder's lease")
        try:
            acquired = self.lease.acquire()
        except Exception as e:
            from .f90logic import safe_exc_text
            raise DiagnosticsBusy(
                "diagnostics busy: gateway lease acquire raised "
                f"{safe_exc_text(e)}; not contending, "
                "nothing sent") from None
        if acquired is not True:
            # Phase 19: a foreign lease returning truthy
            # ("yes"/1) previously actuated/scanned unleased.
            # Only exact True is a hold (GatewayLease returns it).
            raise DiagnosticsBusy(
                "diagnostics busy: gateway lease 127.0.0.1:42861 held by "
                "another app; try again (no queueing, upstream semantics)")
        self._scanning = True
        self.last_scan_plan = plan
        report = None
        try:
            ok, why = plan.start(True, foreground=True,
                                 transport="HSFZ",
                                 nbt_aad_active=False)
            if not ok:   # unreachable given checks above; fail closed
                raise DiagnosticsBusy(why)
            # Cancel between ECUs if we lose foreground, foreign
            # NBT-AAD becomes active mid-scan (Phase 18: the
            # entry check alone contended for the rest of the
            # scan once NBT-AAD started using the gateway), or a
            # waiter has been pending past the minimum lease.
            # _nbt_aad_active fails closed on a raising probe.
            report = engine.scan(
                mode, group, address, previous,
                cancel=lambda: self.foreground is not True
                or self._nbt_aad_active()
                or self.lease.heartbeat() is not False,
                progress=progress)
            for r in report.results:
                plan.record(r.address, r.status)
            if report.partial:
                plan.cancel("stepped aside / NBT-AAD active / "
                            "cancelled mid-scan; partial results "
                            "labelled partial")
            report.plan = plan
            return report
        except BaseException as e:
            if plan.state == "running":
                from .f90logic import safe_exc_text
                plan.cancel(f"scan aborted: {safe_exc_text(e)}")
            raise
        finally:
            self._scanning = False
            try:
                self.lease.release()
            except Exception as e:
                # A release failure must not mask the scan
                # evidence or the original exception.  On the
                # success path the report is labelled partial
                # (lease state unknown, next scan may be busy);
                # on an exception path the original error wins.
                if report is not None:
                    report.partial = True
                    from .f90logic import safe_exc_text
                    plan.refusal = (
                        "lease release raised "
                        f"{safe_exc_text(e)}; results "
                        "labelled partial, lease state unknown")
                    if plan.state == "running":
                        plan.cancel(plan.refusal)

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
        # Phase 19 type-strict: static None/False = no foreign
        # activity reported, True = active, anything else is
        # unknown = busy.  A probe must return exact False to
        # clear contention; 0/[]/"false"/None from a probe is a
        # malformed witness, not an all-clear (a raising probe
        # already failed closed, R3).  Detection-only either way.
        if not callable(self.nbt_aad_active):
            return self.nbt_aad_active is not None \
                and self.nbt_aad_active is not False
        try:
            return self.nbt_aad_active() is not False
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
        from .writeops import _materialize_actions, run_sequence
        # Phase 19: malformed containers refuse structured with
        # materialised hand-backs run (see materialize_actions);
        # list() here previously stranded every hand-back.
        # D19-03: a BaseException from a container is held
        # until the materialised hand-backs have run, then
        # re-raised.
        actions, act_err, act_base = _materialize_actions(
            actions, "actions")
        handback_actions, hb_err, hb_base = _materialize_actions(
            handback_actions, "handback_actions")
        container_base = act_base if act_base is not None \
            else hb_base
        container_err = "; ".join(
            e for e in (act_err, hb_err) if e) or None
        # Partition (D-H2): hand-back-flagged actions always run;
        # the rest are bound actuation.  Relative order within
        # each class is preserved.
        partition_base = []

        def _is_handback(a):
            # Phase 18 D18-01: malformed/forged actions (None,
            # raising handback property) partition as actuation
            # and refuse structured in run_sequence; they must
            # never crash the partition and strand hand-backs.
            # D19-03: a BaseException there is recorded and
            # re-raised after the hand-backs run.
            try:
                return getattr(a, "handback", False) is True
            except BaseException as e:
                if isinstance(e, Exception):
                    return False
                partition_base.append(e)
                return False

        hb_idx = [i for i, a in enumerate(actions)
                  if _is_handback(a)]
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

        def refused_then_raise(why, base):
            # D19-03: hand-backs first, then the interrupt.
            try:
                refused(why)
            except BaseException as hb_base:
                raise base from hb_base
            raise base

        if container_base is not None or partition_base:
            refused_then_raise(
                container_err or "interrupted before actuation; "
                "hand-backs run, nothing actuated",
                container_base if container_base is not None
                else partition_base[0])
        # Precheck segment (foreground/NBT/lease/gate witness
        # presence): a BaseException from any witness/lease
        # probe here previously escaped before refused() could
        # run a single hand-back.  The bound path below is
        # outside this try: run_sequence owns its hand-back
        # phase and re-raises after attempting them.
        try:
            return self._run_write_precheck(
                container_err, actuation, gate_check, refused,
                merge)
        except _PrecheckPassed:
            pass
        except BaseException as e:
            refused_then_raise(
                "interrupted before actuation; hand-backs run, "
                "nothing actuated", e)
        result = None
        try:
            def bound_gate():
                if self.foreground is not True \
                        or self._nbt_aad_active():
                    return False
                if self.lease.heartbeat() is not False:
                    # waiter/step-aside (True) or a malformed
                    # heartbeat verdict: hand back, fail closed.
                    return False
                return gate_check() is True
            # Bound path: original order, no partition reorder.
            result = run_sequence(
                transport, actions, handback_actions,
                lease_held=True, foreground=True,
                gate_check=bound_gate)
        finally:
            try:
                self.lease.release()
            except BaseException as e:
                if not isinstance(e, Exception):
                    # D19-03: a release interrupt must not mask
                    # an interrupt already propagating (result
                    # is None); on the success path it is the
                    # only interrupt and propagates.
                    if result is not None:
                        raise
                # Never mask the replies/hand-back outcome; the
                # release failure is appended to the error so
                # lease state unknown is never silent.  (On an
                # exception path result is None and the original
                # exception wins.)
                if result is not None:
                    replies, hb_replies, err = result
                    from .f90logic import safe_exc_text
                    note = ("gateway lease release raised "
                            f"{safe_exc_text(e)}; lease "
                            "state unknown")
                    result = (replies, hb_replies,
                              f"{err}; {note}" if err else note)
        return result
    def _run_write_precheck(self, container_err, actuation,
                            gate_check, refused, merge):
        """run_write prechecks: container/foreground/NBT-AAD/
        lease/gate-witness presence, acquiring the lease on
        success.  Returns a refused() result, or raises
        _PrecheckPassed with the lease held.  Extracted so a
        BaseException from any probe is caught by run_write,
        which runs the hand-backs before re-raising (D19-03);
        ordinary raising probes refuse structured here."""
        if container_err:
            return refused(container_err)
        if self.foreground is not True or self._nbt_aad_active():
            return refused(
                "app not in foreground"
                if self.foreground is not True
                else "NBT-AAD active (foreign, detection-only): "
                     "diagnostics busy, not contending")
        try:
            held = getattr(self.lease, "held", False)
        except Exception as e:
            # Phase 18: the docstring promise above -- a raising
            # lease check fails closed structured and every
            # hand-back still runs; it previously escaped before
            # refused() could run any hand-back at all.
            from .f90logic import safe_exc_text
            return refused(
                "diagnostics busy: gateway lease check raised "
                f"{safe_exc_text(e)}; not contending")
        if held:
            return refused("diagnostics busy: lease already "
                           "held; not contending")
        if actuation and not callable(gate_check):
            # A pure hand-back list needs no gate witness (D-H2).
            return refused(
                "refused: gate_check witness required for "
                "actuation (Park/speed-0 never defaulted)")
        try:
            acquired = self.lease.acquire()
        except Exception as e:
            from .f90logic import safe_exc_text
            return refused(
                "diagnostics busy: gateway lease acquire raised "
                f"{safe_exc_text(e)}; not contending")
        if acquired is not True:
            return refused("diagnostics busy: gateway lease "
                           "held by another app; try again "
                           "(no queueing)")
        raise _PrecheckPassed()
