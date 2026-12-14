# MDeck Phase 14 FIX1 — Auditor D logic findings

2026-12-14, PC only. Fixes H1-H2, M1-M6, L1-L5 from
`docs/phase14-audit-D-logic.md` on top of Team 1 Phase 14
(ci 817). No car contact, no NBT-AAD contact (detect-only,
unchanged), no bundle rebuild, no push,
`framework/installer-exe/` untouched. Canonical bundles remain
**9.3.10-rc1** slim/full and host RC 13.0.0-rc1 as shipped;
nothing here raises a tier: candidate 11/11, car-proven
renumbered set **0/11**, MDeck-native QNX **0/15**, overall
60-70%. FLM01 map unchanged. Integration must bump versions
for the new `mdeck/*.py` + writeops-manifest bytes (never
reuse 9.3.10-rc1 / 13.0.0-rc1); see Test evidence.

## H1. Fault-clear re-entrancy (`f90logic.ClearFlow`)

- One `_sequence_outstanding()` predicate (adapter awaiting
  states **or** canonical state 1-6/8, including under a
  caller-asserted label) now guards `request_clear` (any ECU,
  refused with the outstanding ECU/state named), both snapshot
  entry points, and `abandon()`. Re-requesting mid-sequence can
  no longer drop the step reply or unblock an other-bank
  snapshot abandoning the sequence/restore.
- `clear_reply` is accepted in `reread-unknown` while canonical
  steps 1-5 are outstanding: a failed/malformed re-read recorded
  before the step reply no longer strands that evidence.
- Caller-asserted `record_reread` is label-only
  (not-verified/still-present): it never advances the canonical
  sequence to terminal, never resolves `_clear_unresolved`, and
  never drops the pending restore. A later reply-parsed re-read
  (directly or via `resolve_unresolved_reply`) can still reach
  `verified`.

## H2. Collector hand-back-flagged actions (`collector.run_write`)

`actions` is partitioned by `handback is True` (forged
`handback=1` opens nothing). The hand-back subset runs on every
early-refusal path (not-foreground, NBT-AAD active, lease held,
lease acquire failure, missing `gate_check`) and after any
actuation failure in the bound path, merged back index-aligned
with the original list, ahead of the separate
`handback_actions=` replies. Adapter STOP passed as `actions`
sends 23/23 in all of those cases; a pure hand-back list needs
no gate witness. Actuation remains lease/foreground/gate bound
and never queued under contention.

## M1/M2. Flap hand-back chain (canonical + adapter + C)

- New canonical `workers.flap_reply_nrc()` /
  `mw_flap_reply_nrc()` threads the parsed NRC byte (class 2
  conflates 22/31); `flap_handback_next(variant, index, class,
  nrc=, prev_reply_class=)` / `mw_flap_handback_next()`:
  regulated 611E falls through to 60FD **only on NRC 0x31**
  (other NRC / no-answer / unthreaded NRC is terminal), then
  611E is released again whatever the 60FD result, vacuum only
  after a failed second 611E. Unknown variant: positive 60FD
  -> 611E is terminal whatever its result; vacuum 60C1 only on
  double failure (60FD failed, then 611E failed), and never
  reached without previous-class context.
- Adapter `ExhaustFlap.handback_reply` tracks per-identifier
  reply phase (primary awaiting -> second awaiting -> advance,
  with explicit chain index + previous primary class):
  out-of-phase 0x13 replies and duplicated 0x12 replies are
  dropped and record nothing. Phase 13 per-bank pending
  accumulation is unchanged on top.
- Every vacuum 60C1 action is `unverified=True` regardless of
  variant: canonical `flap_actions` mode 0, probe
  `FLAP_NEXT_RELEASE_60C1`, adapter primary and second bank,
  and both C mirrors.

## M3. Service-history unknown current file (`workers.HistoryChange`)

Non-bytes/unknown `file_blob` on failure is `needs-restore`
(copy named by `copy_name`, marker retained, no actions),
never a restore rewrite built on a guessed-empty current
(no duplicate re-add without erase). `_rewrite_steps` refuses
unknown current and `_finish` no longer crashes on
`bytes(None)` (empty-old-history probe included).

## M4. Strobe gate before session (`f90logic.StrobeGate`)

`_step_gate` runs before the session check in `timed_function`,
`brake`, `hold_output` and `_flm_emit` (matching front/rear
indicator order): gate loss hands back the full 23-action STOP
immediately whatever session happens to be open, instead of a
plain session refusal leaving FLM on until the step timeout.

## M5. Accent probation (`writeops.AccentTools`)

`restore_factory` no longer disarms probation at emit time and
its note no longer claims probation ended. Probation ends in
`ack(True)` for the factory pending state; `ack(False)` leaves
the unproven accent applied under the 3-failed-boots
auto-revert.

## M6. Clear re-read exhaustion session restore (canonical + C)

Canonical `workers.ClearFlow.reply` state 6: the 5th failed
re-read lands in state 8 **with** the hand-back `10 01` session
restore when 10 03 was emitted (`extended` cleared, so
finish/abandon emit no duplicate; `retry_reread` recovery runs
in default session). Adapter `pending_actions` carries it
labelled `clear-session-restore`. C mirror identical.

## L1-L5

- **L1** Tune: 0x13 write reply accepted only after the primary
  positive released the 0x13 send, and only once (placeholder
  pending / early / duplicate replies record nothing).
  xDrive: `readback()` during the write phase is dropped with
  pending retained; write-reply accounting comes first.
- **L2** `ServiceReset.evidence_saved` before `begin` is a
  structured refusal, not a `TypeError` on `item=None`.
- **L3** Strobe `handback_result` refuses virtual 0x0D/0x0E and
  bulk 0xFE (nothing recorded pending); `retry_handback`
  skip-and-logs a forged pending virtual/bulk output instead of
  crashing the STOP path.
- **L4** `strobe_step(pwm=0)` is a dark step for timed bits too:
  ticks forced to 1 (end, handback) in Python and C.
- **L5** writeops prose names canonical 9.3.10-rc1 bundles;
  `feature_manifest()` phase 12 -> **14** (the fix round that
  last changed writeops logic; it was stale through the Phase
  13 canonical bundle). Manifest bytes therefore change:
  integration bumps + repins, see below.

## Tests (exact)

- New `framework/tests/test_phase14_fix1_logic.py`: **30 tests
  OK**, at least one regression per finding H1-H2/M1-M6/L1-L5
  (audit probes included: request-mid-sequence, failed re-read
  before step reply, caller-label then verify, STOP-as-actions
  23/23 under NBT-AAD/lease/background/no-gate, regulated
  non-31 terminal, unknown positive-60FD terminal, flap phase
  drops, history unknown-file both probes, gate-before-session
  all four entries, accent ack order, exhaustion restore,
  tune/xDrive phase, L2-L5).
- Parity vectors `vectors_workers.txt`: 1,313/996/58 kinds ->
  **1,358 total / 1,026 unique / 60 kinds** (+45: flapnrc x5,
  flapnext x20, flap/flapprobe 60C1 labelling, strobe dark
  timed x2, clear exhaustion sequence). Workers declared/
  defined/harness-exercised 59 -> **61**
  (`mw_flap_reply_nrc`, `mw_flap_handback_next` new).
  gcc == clang == Python via `test_phase9_workers`;
  `make -C framework/native test` + `test-asan` exit 0
  (workers 1358 lines, ASan/UBSan clean).
- Existing tests updated where they encoded the audited
  behaviour: Phase 13 regulated fall-through (611E released
  again), Phase 10 clear exhaustion (M6 restore, no duplicate),
  Phase 11 xDrive early read-back (L1), manifest phase pin,
  vector/declared count pins.
- `writeops.simulate_all()`: ok, 48 checks.
- `framework/ci.sh`: invariants + native + ASan stages pass;
  test stage **847 tests, 3 failures** — all three are the
  host-RC sha256 pin (`test_phase7_rc` x3): the L5 manifest
  phase change alters `writeops-manifest.txt` bytes inside the
  13.0.0-rc1 host RC, new reproducible hash (identical across
  hashseeds)
  `cd4c02ba0e4b011d81d348d9397c586c4aa5b3a0d3c0e2b99e7c040b153d200f`.
  Same precedent as Phase 13 FIX: version bump + repin is
  integration work; this team did not reuse 13.0.0-rc1 (or
  9.3.10-rc1) for new bytes and did not rebuild any bundle.
  Expected after integration bump/repin: 847 tests OK
  (817 Team 1 + 30 new).

## Files

Edited (allowed scope only): `framework/mdeck/collector.py`,
`framework/mdeck/f90logic.py`, `framework/mdeck/workers.py`,
`framework/mdeck/writeops.py`,
`framework/native/src/mdeck_workers.c`,
`framework/native/include/mdeck_workers.h`,
`framework/native/tests/test_workers.c`,
`framework/native/tests/vectors_workers.txt`,
`framework/native/README.md` (vector count),
`framework/tests/test_phase9_workers.py` (flapnrc/flapnext
harness + counts), `test_phase10_fix2_logic.py`,
`test_phase11_fix2_logic.py`, `test_phase12_fix3_f90.py`,
`test_phase12_improvement.py`,
`test_phase13_fix_logic_installer.py`,
`test_phase13_flm01_native.py` (behaviour/count pins above).
New: `framework/tests/test_phase14_fix1_logic.py`, this file.
(`docs/phase14-fix3-ui.md` appearing in the same window is a
parallel team's file, not this team's.)

## Residuals (unchanged, not host-fixable here)

Car-proven 0/11, native QNX 0/15, overall 60-70%. Flap S63
variant validity, DSC_G11 DBE1, CBS twin mirroring, DID
scaling, tune vendor/twin-send, accent/launch file workers,
273 + signing, SDP route all still need car/SDP/the maintainer evidence.
Integration: version bump (never reuse 9.3.10-rc1/13.0.0-rc1),
rebuild + repin hashes, recount.
