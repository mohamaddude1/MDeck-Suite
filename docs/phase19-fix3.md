# MDeck Phase 19 Fix3 — logic/signing/native (audit D)

2026-12-14, PC only. Canonical unchanged **9.3.15-rc1** slim
(conditional/not clean, sha256
`c9140efb63ac1706d7db6930b0815c040c271b155df390ac0ea3ab619d90b71d`)
+ full (personal-only, do not redistribute, sha256
`329a87c89d4e1da151a90c6577b2c42f6c938a4ffb55116eb2f020cb16bb15e4`),
both UNSIGNED, no `.sig.json` in dist (hashes re-verified this
run). No bundle/version/README/design/installer/exe change, no
push, no car, no real signing key. Candidate 11/11, car-proven
**0/11**, MDeck-native QNX **0/15**, overall 60–70% — unchanged.
NBT-AAD foreign via NBTApps, detection-only.

Inputs: `docs/phase19-audit-D-logic.md` (D19-01/02 Medium,
D19-03..08 Low, D19-09..11 Info) + team1/team3 reports.
Every finding was re-probed on the current tree first (team1/
team3 concurrent fixes already in tree); all reproduced as
audited. Host-fixable items fixed below; D19-10 (abandon exit)
deliberately not taken — see Residuals.

## Fixes

- **D19-01 strobe step caps/backwards clock.**
  `StrobeGate._step_gate` now enforces finite/monotonic `now`,
  step-timeout and max-run before consulting the gate witness;
  any violation hands back via `stop()`. Previously caps lived
  only in `tick()`, so stepping without ticking held outputs
  indefinitely and a backwards `now` rewrote `_last_step`.
  `start()` also refuses a non-finite clock. One existing
  parity test stepped backwards in time and was updated to a
  monotonic clock (`test_phase10_fix2_logic`).
- **D19-02 signing pin `frozenset` shadowing.**
  `_installer_pin_slots` protects the name `frozenset` like a
  slot: any module-level binding (def/class/import/from-import/
  assign/aug/ann/delete/walrus/for/with/except/match/type-alias,
  `global` declaration, attribute/subscript store, setattr/
  getattr constant) refuses. Class-body attributes and function
  parameters named `frozenset` are not module shadows and stay
  allowed; the real installer still parses.
- **D19-03 BaseException hand-back.** `run_sequence`: a
  BaseException from transport, `gate_check`, a forged action
  property or a container generator attempts every remaining
  in-list true hand-back and every separate hand-back (a
  BaseException from one hand-back strands none of the rest),
  then re-raises the first. `materialize_actions` keeps its
  2-tuple contract and re-raises; the internal form returns
  the interrupt so runner/collector can hand back first.
  Collector: container/partition/precheck (foreground/NBT/
  lease) interrupts run hand-backs before re-raising; lease
  release cannot mask a propagating interrupt. StrobeGate: a
  witness BaseException transitions to handing-back (set in
  `last_stop_actions`) then re-raises — outputs are never
  stranded in `running`, interrupt semantics preserved.
- **D19-04 FLM unhashable element.** Adapter element-off path
  type-checks `element` before the channel-map lookup and
  refuses structured (safe repr) instead of `TypeError`.
- **D19-05 twin debounce replay.** Python and C mirror: a
  sample pair going backwards in either bank, or a backwards
  evaluation clock, restarts the consecutive debounce count.
  Alternating A/B/A/B can never accumulate a warning/clear;
  three distinct forward pairs still warn. C monitor struct
  gains `has_last_now`/`last_now` (host mirror only).
- **D19-06 C balance config.** `mdeck_balance_monitor_init`
  no longer copies an invalid config (defaults, alert
  disabled); `mdeck_balance_evaluate` fails closed (unknown,
  counters reset) on a config forged/mutated after init;
  `alert_enabled` must be 0/1 in `mdeck_balance_config_valid`.
  `debounce_on=0` no longer warns on a healthy pair.
- **D19-07 C counter overflow UB.** `mw_clear` reread_fails
  and `mw_xdrive` polls saturate below `INT_MAX`; forged
  `INT_MAX` state under ASan/UBSan no longer aborts.
- **D19-08 grouped helpers + release_condition.**
  `flap_reply_class`/`flap_reply_nrc` malformed identifier →
  no-answer/None; `history_mine_flags`/`fnv1a` malformed →
  None; `cbs_owner(True)` → cluster default (no item-1 alias);
  `flap_handback_sequence` invalid variant explicitly gets
  the unknown hand-back chain (fail-safe: never an empty
  chain stranding the flap; bool/float no longer alias a
  known variant); `ExhaustFlap.ack("x")` and
  `TuneSlot.write_reply([0x12], ...)` refuse structured.
  `release_condition` binds source+proof per condition:
  flap-primary (source 0x12, proof a final flap reply echoing
  the action identifier), flap-handback-step-N (source 0x12,
  final flap reply), accent-file-acked (source
  `accent-file`), tune-write-acked (source a DME, UDS
  positive/final-negative proof); unknown conditions release
  nothing. Source 999 / proof `b"x"` no longer releases 0x13.
- **D19-09 textual audit `#if 0`.** `native_readiness` strips
  preprocessor-disabled blocks (in-file object-like macros
  tracked, include guards work, `#elif`/`#else` chains,
  unevaluable = disabled) and literal `if (0)`/`while (0)`
  dead branches before counting declared/defined/harness-used/
  harness-kinds. Still labelled textual, not compiler proof;
  compiler-predefined names read as undefined (no mw_/mdeck_
  declarations live in those blocks in this tree). Real-tree
  audit counts unchanged (workers 62/62, logic 25/25).
- **D19-11 STOP tracking + signing write race.** Session
  defaults (10 01 ×3) are tracked in `awaiting_session` with
  `session_default_result()`; `stopped`/`zero_held`/restart
  all wait for them. `_write_new_json` publishes via hard
  link instead of `os.replace`: a destination created between
  check and publish refuses instead of being silently
  overwritten, contents appear atomically, no replace
  fallback. Malformed `--fingerprint` now names the caller
  input instead of "malformed signature envelope".

## Tests (exact, this run)

- New `framework/tests/test_phase19_fix3.py`: **31/31 OK**
  (strobe caps/backwards/non-finite, STOP session tracking,
  FLM unhashable, twin replay Python+C, grouped helpers,
  release binding, BaseException runner/collector/strobe,
  frozenset shadowing forms, write race, fingerprint,
  `#if 0` audit, C balance/overflow under ASan/UBSan).
- Scoped logic/signing/native suite (phase19 fix3+team1+team3,
  phase18 team1/fix1, phase17 fix3/reaudit, phase15 team1,
  phase14 fix1, phase13 FLM, phase12 fix2/fix3 f90, phase11/
  12 signing, phase5/6 native, phase9 workers, f90logic,
  qa phase3/5): **401 ran, OK**.
- Signing suite (`framework/signing/test_*.py`): **52 ran, OK**.
- Native `make test`: vectors **2,843** + workers **1,411**
  lines, nm gate OK; `make test-asan`: OK.
- Full `framework/ci.sh`: **1,020 tests, 2 failures + 9
  errors** at run time. One failure was this fix's strobe
  monotonicity vs `test_phase10_fix2_logic` (test stepped
  backwards; fixed and re-run green, 11/11). The remaining
  1 failure + 9 errors are installer-scope
  (`test_phase10_framework`, `test_qa_phase9_installable`:
  "payload lacks MDECK-NOTICE.txt") from concurrent Phase 19
  Fix1 installer work in flight during the run
  (`installer.py`/`build_bundle.py` changed under the run);
  installer is outside Fix3 scope and was not touched.
  Integration should re-run ci once Fix1 lands.

## Files changed

- `framework/mdeck/f90logic.py` (balance replay, strobe caps/
  clock, FLM element, session tracking, gate interrupt),
  `framework/mdeck/workers.py` (helpers, release binding),
  `framework/mdeck/writeops.py` (runner BaseException,
  ack/write_reply guards), `framework/mdeck/collector.py`
  (interrupt hand-back, precheck extraction),
  `framework/mdeck/native_readiness.py` (`#if 0`/dead-branch
  stripping).
- `framework/signing/mdeck_sign.py` (frozenset protection,
  hard-link publish, fingerprint caller-input).
- `framework/native/src/mdeck_logic.c`,
  `framework/native/include/mdeck_logic.h` (balance config/
  replay), `framework/native/src/mdeck_workers.c`
  (saturating counters).
- Tests: `framework/tests/test_phase19_fix3.py` (new),
  `test_f90logic.py` (session-default confirm),
  `test_phase10_fix2_logic.py` (monotonic step clock).
- This doc. No bundle, version, README, design, installer
  or exe change.

## Residuals

- D19-10 not taken: verify-only xDrive and second-bank flap
  failure still have no `abandon()` exit. Both are fail-closed
  with hand-back available; adding abandon is a recoverability
  design call for integration/the maintainer, not a safety fix. DSC_G11
  `0F2100` stays status-only (verified-write indices only
  `0F1860`/`0F2510`/`0F2850`).
- Host logic/native/signing bytes changed, so at integration
  the host RC manifest moves and **18.0.0-rc1 must not be
  reused**; shipped 9.3.15 bundle bytes unchanged (host logic
  is not staged as MDeck native code). Native/signing README
  refresh remains integration-owned (team3 note).
- Unchanged gated: signing ceremony/counter allocation/seed
  storage (the maintainer), installer-side counter lock (bundle scope),
  parked install session, tune vendor (272), AirPlay GPL
  (271), extras/launcher, hero likeness, QNX SDP route,
  export push, slim conditionality. Car-proven 0/11,
  native 0/15, 60–70%.
