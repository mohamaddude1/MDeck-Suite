# MDeck Phase 19 Team 1 — improvement (logic/writeops/scan/gateway)

2026-12-14, PC only. Canonical unchanged **9.3.15-rc1**
(slim conditional/not clean, full personal-only, both
UNSIGNED): no bundle rebuilt, no version bump, no
README/CHANGELOG/delivery/qa/user-guide, design/, signing,
native or `framework/installer-exe/` change (integration
owns version/RC/bundle). No push, no car, no authors, no
key. Candidate 11/11, car-proven **0/11**, MDeck-native
QNX **0/15**, overall 60–70% — unchanged. NBT-AAD foreign
via NBTApps, detection-only. Slim floor proven exact in
Phase 18; no narrowing attempted here. Inputs: Phase 18
integration residuals (all remaining items are exe scope,
signing ceremony, the maintainer decisions, slim conditionality, or
car/native evidence — none host-logic), so this team
adversarially probed the logic/writeops/scan/gateway
surface for malformed-input escapes, stranded hand-backs
and fail-open witnesses. Four defect clusters found and
fixed, all host-fixable, all with regressions.

## Defects fixed

- **Gate witnesses that raise or return malformed/truthy
  verdicts escaped adapters — or opened the gate.**
  `writeops._gate_ok`, `ClearFlow._clear_gate` and
  `StrobeGate.start/_step_gate` unpacked
  `gate.parked_speed0(...)` directly: a raising witness
  propagated out of flap/accent/clear/strobe (mid-run
  strobe step escaped with outputs held, no hand-back), a
  `"yes"`/1-tuple verdict crashed the unpack, and a truthy
  `(1, "ok")` verdict OPENED flap/accent/strobe. New
  central `f90logic.gate_witness()`: only exact
  `(True, str)` opens, exact `(False, str)` refuses with
  its reason, everything else (missing/non-callable/
  raising property or method, malformed verdict) refuses
  structured fail-closed. ClearFlow ignition/engine
  attribute reads are likewise guarded. A bad witness
  mid-strobe is gate loss: `_step_gate` hands back.
  Adapters are not wedged by a bad witness — a real gate
  works immediately after.
- **Malformed action containers defeated hand-back-always.**
  `run_sequence(None, [handback])`, a non-iterable, a
  string (iterated as char actions) or a generator raising
  mid-iteration escaped `list(actions)` in both
  `run_sequence` and `collector.run_write` before any
  hand-back ran. New `writeops.materialize_actions()`:
  str/bytes/dict/non-iterable/raising/infinite (>4096)
  containers refuse structured, items yielded before the
  failure are kept so their hand-backs still run
  index-aligned, and NO actuation runs from an incomplete
  list — including when the *hand-back* container is the
  broken one, since the hand-back guarantee cannot then
  be shown. Error formatting is crash-proof on the same
  paths: huge-int kind/ecu (int-max-str-digits) and
  exceptions whose `__str__` raises previously escaped
  the runner/collector refusal (`f90logic.safe_exc_text`,
  safe `_short_repr` incl. raising `__repr__`).
- **Forged `sendable` reached the transport verbatim.**
  Both Action shapes read sendable for `ecu=-1/256/10**9`
  or `payload="3101"/123`, and the runner trusted the
  flag: a forged handback+sendable action with a string
  payload was sent as-is. `workers.Action.sendable` and
  `f90logic.Action.sendable` now require an ECU byte
  (1–0xFF) and non-empty bytes/bytearray payload, and
  `run_sequence` re-validates the wire shape independently
  of the flag on both the actuation and hand-back paths
  (remaining true hand-backs still run). No C mirror:
  `Action.sendable` has no native vector; native untouched
  per scope.
- **Collector/lease/scan witnesses were truthiness-based
  and socket state could wedge.**
  - Collector: `foreground=1/"yes"`, a foreign lease
    `acquire()` returning `"yes"/1`, an NBT-AAD probe
    returning `0/[]/"false"/None`, and a malformed
    heartbeat verdict all previously allowed polling/
    actuation. Now type-strict throughout (foreground and
    acquire exact `True`, probe exact `False` to clear,
    heartbeat exact `False` to continue), consistent with
    the existing gate/handback/sendable doctrine.
    `step_aside()` no longer raises when `lease.release()`
    raises; it records `last_step_aside_error` with lease
    state unknown stated. Detection-only either way;
    NBT-AAD untouched.
  - `GatewayLease`: a socket closed under the holder still
    read `held=True` (collector wedged busy forever), a
    raising `fileno()` escaped acquire/heartbeat, and a
    raising `close()` in `release()` left state set so
    every retry raised again. One `_sock_live()` now
    governs held/expired/acquire/heartbeat; release always
    clears state and records the close failure (a still-
    bound socket makes the next acquire bind report busy
    honestly). `FairLeaseQueue.release()` by a waiter now
    cancels its ticket (it previously blocked the FIFO
    head until TTL); `set_nbt_aad_active` clears only on
    exact `False`.
  - Scan/registry: `registry.select` validation is
    structured `ValueError` for non-iterable/raising
    `previous`, raising status/address properties, and
    huge-int mode/address (previously TypeError/
    RuntimeError/int-max-str-digits escapes, all before
    any lease). Direct `ScanEngine.scan_one()` now returns
    the same per-ECU `unresolved` verdict `scan()` already
    produced for a non-timeout transport error, presence
    distinction kept. `HsfzTransport.close()` clears state
    even if close raises, `connect()` closes the previous
    socket instead of leaking it to the gateway, and a
    broken socket object surfaces as `TransportTimeout`,
    never a raw crash.

Investigated, deliberately not changed: `FairLeaseQueue`
holder re-grant while NBT-AAD active is idempotent for the
existing holder, not new contention; duplicate xDrive
`restore()` stays an explicit hand-back supersede (Phase
18 decision); `ScanReport.render()` on hand-forged result
rows can still raise (presentation of forged evidence, no
send path); `SimECU`/`SimWriteTransport` malformed script
shapes raise raw (sim-only fixtures, nothing actuates);
`_short_repr` copies in installer/rehearsal/soak still
lack the raising-`__repr__` guard (outside this team's
logic scope — integration/other teams may mirror).

## Tests (exact, this run)

- New `framework/tests/test_phase19_team1.py`: **23/23 OK**
  (bad-gate flap/accent/clear/strobe-start refusal + no
  wedge, strobe mid-run bad-gate hand-back, malformed/
  raising-generator containers both lists + collector,
  unprintable/huge error formatting, forged sendable wire
  shapes, both Action sendable shapes, collector
  foreground/acquire/NBT-probe type strictness,
  step-aside release failure, lease closed/broken socket
  + release-close failure, fair-queue waiter cancel +
  NBT flag, registry previous validation, scan_one
  transport error, HSFZ close failure).
- Scoped logic suite (phase19 + phase18-team1 + phase17
  fix3/reaudit + phase9-workers + f90logic + scan/lease +
  phase3 lease/scan + failure-injection + phase14 +
  phase15-team1 + invariants): **250 ran, OK**.
  `writeops.simulate_all()` still 50 checks OK.
- Full `framework/ci.sh` (run twice): **989 tests ran** on
  the second run (945 canonical + 23 this team + concurrent
  teams' additions), compileall/invariants/native stages
  passed, **2 failures**, both native gate-count pins
  (`test_phase12_improvement` Makefile gates and
  `test_phase18_fix1` CMake gates 23 vs pinned 18) —
  concurrent Phase 19 native/framework work modified
  `framework/mdeck/native_readiness.py` and
  `framework/native/CMakeLists.txt` during the runs; that
  scope is not this team's to fix or pin. No other
  failures. Bundle suite not re-run (no bundle/builder/
  installer change).

Host-logic bytes changed (writeops/f90logic/workers/
collector/lease/scan/registry), so at integration the
host RC manifest moves and **18.0.0-rc1 must not be
reused**; `feature_manifest()` phase still reads 18 in
code (version bumps are integration-owned per scope).
Shipped 9.3.15-rc1 bundle bytes are unchanged because
host logic is not staged as MDeck native code.

## Files changed

- `framework/mdeck/f90logic.py` (`gate_witness`,
  `safe_exc_text`, Action wire shape, ClearFlow/StrobeGate
  gate paths, safe `_short_repr`),
  `framework/mdeck/writeops.py` (`_gate_ok` delegation,
  `materialize_actions`, runner container/wire/error
  robustness), `framework/mdeck/workers.py` (Action wire
  shape), `framework/mdeck/collector.py` (type-strict
  witnesses, malformed containers, step-aside),
  `framework/mdeck/lease.py` (socket-state, fair queue),
  `framework/mdeck/scan.py` (scan_one isolation, HSFZ
  close/connect/send), `framework/mdeck/registry.py`
  (structured select validation).
- `framework/tests/test_phase19_team1.py` (new), this doc.
- No bundle, version, design, README/CHANGELOG,
  installer-exe, signing, native or dist change.

## Residuals

- Integration: host RC bump (never reuse 18.0.0-rc1),
  manifest phase, combined test recount, and the
  concurrent native gate-count pins above.
- Unchanged Phase 18 residuals: installer-exe
  A18A-01/02/03 + RB17-01 (embedded superseded 9.3.14,
  do not hand to anyone), signing ceremony/counter,
  parked install session, tune vendor, AirPlay GPL,
  extras/launcher, hero likeness, QNX SDP route, export
  push, slim conditionality (carved/inference/trademark
  floor), HealthOwlFS W20204I load, DSC_G11 status-only,
  273 absent. Car-proven 0/11, native 0/15, 60–70%.
