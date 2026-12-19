# MDeck Phase 20 Fix3 — logic/native/signing (audit D)

2026-12-14, PC only. Canonical unchanged **9.3.17-rc1** slim
(conditional default connectors 260–270, not clean, sha256
`c5b2379d396fee8300916d3af0a130e4a3fcfafca96212a5a2d3d0ce5f1803bb`)
+ full (personal-only, do not redistribute, sha256
`51050b3099ed6e7da99ac83263758a25886d7285594ccd568b7dfb803ee9225e`),
both UNSIGNED, no `.sig.json` in dist (hashes re-verified this
run). No bundle/version/README/design/installer/exe change, no
push, no car, no real signing key. Installable candidate 11/11,
car-proven **0/11**, MDeck-native QNX **0/15**, overall 60–70%
to car-proven v1 — unchanged. NBT-AAD foreign via NBTApps,
detection-only.

Input: `docs/phase20-audit-D-logic.md` (D20-01/02 Medium,
D20-03..07 Low, D20-08..10 Info). Every finding was re-probed
on the current tree first; all reproduced as audited.

## Fixes

- **D20-01 error formatting strands hand-backs.**
  `f90logic._short_repr`/`safe_exc_text` (and the lease copy)
  are `BaseException`-proof: a `__repr__`/`__str__` raising
  `KeyboardInterrupt` while naming a failure no longer escapes
  the refusal path (`gate_witness` on verdict `(1, EvilRepr)`
  now refuses structured). `run_sequence` additionally guards
  hand-back error formatting itself (`_hb_error`): a formatting
  `BaseException` (e.g. a hand-back `kind` property raising
  `KeyboardInterrupt`) is recorded and re-raised only after
  every remaining in-list and separate hand-back has been
  attempted — the adapter STOP shape now sends 2/2, then
  propagates the interrupt. Same through
  `SharedCollector.run_write`.
- **D20-02 reply-driven write steps ungated at the adapter.**
  - `ExhaustFlap.probe_reply` now consults its (mandatory)
    gate before releasing the 0x13 second-bank force; gate
    loss hands back, 0x13 not sent. `ack_reply` with a supplied
    bad witness hands back instead of confirming the held mode
    (variant evidence retained).
  - `TuneSlot.write_reply(ecu, reply, gate, now)`: supplied
    witness re-checked before the 0x13 map write; gate loss
    emits nothing, change unresolved. Restore second bank is
    hand-back, ungated. Tune stays placeholder/vendor-gated.
  - `XDrive.write_reply(reply, target, gate, now)`: an RWD
    NRC-0x21 retry (plain actuation) is withheld on gate loss
    with tries unspent and phase retained (re-feed parked, or
    restore AWD); AWD retry is hand-back and read-back is
    read-only, both ungated. Identity gate unchanged
    (DSC_G11 status-only).
  - `ClearFlow.clear_reply(address, reply, t, gate, now)`:
    write-emitting transitions (erase retry, extended session,
    session erase, info erase) re-check the full clear witness;
    on gate loss the reply is not consumed and no write is
    emitted. Re-read/session-restore hand-back transitions
    proceed ungated.
  - `ServiceReset.reply(ecu, reply, now, gate)`: supplied
    witness gates driving the pre-reset read sequence (reply
    not consumed on gate loss); the reset write itself stays
    gated at `evidence_saved`, post-reset outcome reads proceed
    ungated so the outcome is never stranded unknown.
  - Contract stated in the writeops module header and each
    docstring: where an adapter call carries no witness,
    gating is runner-owned and its output must go through
    `run_sequence`/`SharedCollector` with a per-step
    `gate_check`, never straight to a transport; a future
    native worker must supply the witness at the adapter or
    keep the runner gate. `simulate_all` now passes witnesses
    on every reply step.
- **D20-03 lease mutex leak.** `GatewayLease.acquire` catches
  `BaseException` from the post-bind clock read, drops/closes
  the socket, then re-raises (ordinary errors still refuse
  structured as `ValueError`); `held` is False and a fresh
  acquire succeeds. `release()` close and `_sock_live`
  `fileno()` are likewise `BaseException`-proof (state cleared
  first, failure recorded in `last_error`). Wire protocol
  unchanged.
- **D20-04 strobe duplicate awaiting.** `retry_handback` has
  the membership check every other tracking path uses;
  re-emitting a hand-back (manual OFF / STOP via
  `_handback_one(track=True)`) supersedes the failed-pending
  entry; `handback_result` clears every awaiting/pending entry
  for the output on ack or failure. The audited sequence now
  reaches `stopped`/`zero_held` by acking each emitted set
  once.
- **D20-05 forged C state UB (pacer/launch), Python parity.**
  C `flm_pacer_sanitize` + Python `FlmPacer._sanitize`: config
  mutated after init outside 0..60000 falls back to defaults
  (250/1000), timeout counts clamp 0..1000 — forged
  `timeouts=-5, cooldown_ms=INT64_MIN` now yields
  until=2000/timeouts=1/cooldown=1000 in both mirrors, and
  forged `min_toggle_ms=INT64_MAX` refuses with wait=150 (not
  the busy-loop wait=0). Python cooldown saturates at int64
  max like C. Launch: state-domain validation in both mirrors
  (`launch_state_forged` / `Launch._state_forged` + crossing
  input guard) — forged `start_ms`/`peak_kph=INT64_MIN` in a
  running state aborts (ev=4, state=4), forged prev-kph is
  ignored; no signed-overflow UB under ASan/UBSan.
- **D20-06 `release_condition` binds the action.** Per
  condition, mirroring the canonical plans: flap-handback-step
  requires DIAG `handback=True`, DME ecu, data exactly
  `2F <known flap id> 00`, and a positive proof echo naming a
  known flap identifier (it answers the previous chain step,
  so it is not compared to this action's identifier);
  flap-primary requires DIAG 0x13 `2F <known id> <00|03...>`;
  accent-file-acked requires the canonical RESTART plan
  (ecu 0, data `03`); tune-write-acked requires the canonical
  PLACEHOLDER read-back plan (ecu 0, data `0000`,
  `handback=False`) and a UDS positive 0x40..0x7E or final
  negative proof (proof `0xFF` refused). Forged
  `2E FFFF` actions under any condition release nothing;
  canonical flap/accent/tune conditional actions still
  release. One Phase 19 test shape updated to the canonical
  `handback=True` hand-back-step form.
- **D20-07 signing durability + orphan seed.**
  `_fsync_dir` fsyncs the parent directory after the
  counter-state `os.replace` (still under the claim lock,
  before the envelope), after `_write_new_json` hard-link +
  temp unlink (envelope/pin), and after the keygen seed write.
  `keygen --pin-out` validates the pin destination before
  writing the seed (exists, same path as seed, stale temp,
  parent not a writable directory all refuse with no seed
  created); a race failure after the pre-check prints the
  exact recovery command. New seed→pin path:
  `pin --key <seed> --out <pin>` derives the pin from an
  existing seed (exactly one of `--pubkey`/`--key`).
  Ceremony/counter allocation remain the maintainer-gated; no key exists.

## Tests (exact, this run)

- New `framework/tests/test_phase20_fix3.py`: **37/37 OK**
  (formatting hand-back runner/collector/witness, flap/tune/
  xDrive/clear/CBS reply gates, lease mutex, strobe duplicate,
  forged pacer/launch Python + C under ASan/UBSan with exact
  parity numbers, release-condition binding, signing fsync/
  orphan-seed recovery).
- Scoped logic/native suite (phase20 fix3+team1+team3, phase19
  team1/team3/fix2cycle, phase18 fix1/team1/team3, phase17
  fix3/reaudit/team3, phase15 team1, phase14 fix1, phase13
  FLM, phase12 fix2/fix3 f90, phase5/6 native, phase9 workers,
  f90logic, qa phase3/5): **432 ran, OK**.
- Phase19-fix3-inclusive run (fix3+team1+team3+fix2cycle,
  phase20 fix3/team1/team3, f90logic): **205 ran, 1 error** —
  `test_unshadowed_slots_still_parse`: the concurrent Phase 20
  Fix1 installer work in flight during the run added
  `getattr(...)` calls to `installer.py`, which the signing
  pin-slot parser refuses by design. Installer is outside
  Fix3 scope and was not touched; integration should re-run
  once Fix1 lands.
- Signing suite (`framework/signing/test_*.py` discover):
  **56 ran, 4 failures + 3 errors**, all the same concurrent
  installer `getattr` pin-slot refusal (3 pin-parser errors;
  4 ceremony-dryrun failures via checks D02/D07/D13).
  Keygen/pin/counter checks pass. Not a Fix3 regression;
  re-run at integration after Fix1.
- Native `make test`: vectors **2,843** + workers **1,417**
  lines, nm gate OK; `make test-asan`: OK.
- `writeops.simulate_all()`: **50 checks, ok**.

## Files changed

- `framework/mdeck/writeops.py` (flap/tune/xDrive/CBS reply
  gates, hand-back formatting guard, contract header,
  simulate_all witnesses), `framework/mdeck/f90logic.py`
  (formatting helpers, clear-reply gate, strobe duplicate),
  `framework/mdeck/workers.py` (release-condition binding,
  pacer/launch forged-state parity),
  `framework/mdeck/lease.py` (mutex leak, release/fileno).
- `framework/native/src/mdeck_workers.c` (pacer sanitize,
  launch forged-state guard). No header/API change.
- `framework/signing/mdeck_sign.py` (directory fsync, keygen
  pin pre-check, `pin --key` recovery).
- Tests: `framework/tests/test_phase20_fix3.py` (new),
  `test_phase19_fix2cycle.py` (canonical handback shape).
- This doc. No bundle, version, README, design, installer
  or exe change.

## Residuals

- D20-08/09/10 Info not taken, by design: verify-only xDrive /
  second-bank flap `abandon()` remains a recoverability design
  call for the maintainer (both fail closed with hand-back; DSC_G11
  `0F2100` status-only); pin-parser/textual-audit residuals are
  documented limits, no new desync demonstrated;
  placeholder hand-backs (launch disarm / accent restore) still
  refuse structured in the diagnostic runner — the HU-local
  worker that consumes placeholder plans must own that
  guarantee at port time.
- Absent-witness adapter calls remain runner-gated by contract
  (D20-02 documentation half); wiring any adapter straight to a
  transport without the runner gate or a supplied witness
  would reopen the hole and must not happen at native port.
- Installer-side counter-state write durability is bundle
  scope (Fix1/integration), not touched here; the signer-side
  claim/envelope ordering is now directory-fsync durable.
- Host logic/native/signing bytes changed, so at integration
  the host RC manifest moves and the previous host RC must not
  be reused; shipped 9.3.17-rc1 bundle bytes unchanged (host
  logic is not staged as MDeck native code).
- Unchanged gated: signing ceremony/counter allocation/seed
  storage (the maintainer), parked install session, tune vendor (272),
  AirPlay GPL in/out (271), extras/launcher, hero likeness,
  QNX SDP route, export push, slim conditionality.
  Car-proven 0/11, native 0/15, 60–70%.
