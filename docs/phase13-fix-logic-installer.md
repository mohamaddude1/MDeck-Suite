# MDeck Phase 13 fix — logic + installer (audits D + A)

2026-12-14, PC only. No car contact, no NBT-AAD contact, no
bundle rebuild, no version bump. `framework/installer-exe/`,
`design/`, and `framework/installable-routes/dist/` untouched.
Tiers unchanged: candidate 11/11, car-proven 0/11, MDeck-native
QNX 0/15, overall 60–70%. Nothing here raises a tier.

## Audit D — fixed

- **H1 hand-back flags.** Adapter `StrobeGate.stop()` (all 23),
  `_handback_one` (front/rear indicator off, hold 0),
  `retry_handback` off-fallback, clear-flow pending actions
  (session restore + re-read-again, canonical flags preserved),
  and canonical `workers.ClearFlow` re-read/session-restore now
  carry `handback=True` at construction (C mirror too).
  Regression: adapter STOP through `run_sequence(actions)`
  ungated sends 23/23.
- **M1 flap hand-back accumulation.** Per-bank, per-identifier
  outcomes accumulate across the whole chain
  (`ExhaustFlap._hb_outcomes`/`_handback_pending`). Unknown
  variant no-answer chain retains `[0x12, 0x13]` pending
  (force blocked, hand-back retry available); an asymmetric
  failure (60FD positive on 0x12, NRC on 0x13, then 611E
  positive both) retains 0x13; regulated NRC31 fallthrough to
  a positive identifier still confirms both banks.
- **M2 strobe_step pwm + confirm contract.** `pwm` drives held
  outputs and FLM frames: `pwm=0` is a dark step (held
  per-output hand-back, FLM routine stop, timed ticks=1 end —
  all `handback=True`), intermediates carry the unverified
  linearity label. Canonical bare `confirm=1` is now stated
  plainly in `workers.py` header/`confirm_ok` and the native
  header as caller-named-target-free: adapters/UI must name
  the target (`confirm_named`) before requesting a canonical
  plan; never expose bare canonical confirm to a UI.
- **M3 clear snapshot guard.** `record_snapshot[_reply]`
  refuse in `awaiting-reread`, `sequence-incomplete`, and
  `reread-unknown` for any ECU (incl. the other bank);
  recovery is step replies / `resolve_unresolved_reply`.
- **M4 xDrive write phase.** `write_reply` is valid once per
  write attempt (`_phase` write/readback); a duplicated/late
  reply in read-back phase emits no write — only
  `readback()`/`restore()` proceed. NRC21 busy retry re-arms
  the write phase; restore supersedes as before.
- **M5 tune conditional twin + per-bank read-back.**
  `set_slot` emits 0x12 only; `write_reply(0x12, reply)`
  releases 0x13 only on a positive primary answer (refusal/
  no-answer sends nothing to 0x13). `readback({0x12: slot,
  0x13: slot})` is the only confirmation shape — a bare int
  confirms neither bank. Split banks are represented
  (`bank_current`, `current=None`, unresolved, restore
  offered, conditional restore send). Twin-send validity
  remains labelled UNVERIFIED (car-gated).
- **M6 CBS all-module evidence + relist recovery.**
  `_reads_complete` requires all three modules (cluster
  0x60, DME 0x12, DSC 0x29) listed with F90 CBS-6 F150
  families and raw list evidence; a non-owner DSC NRC now
  refuses instead of reaching await-save, so "all-module
  reads saved" is literally true. Malformed cluster relist
  recovers via bounded `retry_relist()` (×5) or
  `finish_unresolved()` terminal-with-outcome
  (`relist_failed=True`); `begin()` no longer wedges.
  Adapter `ServiceReset` exposes both.
- **M7 tier wording.** "Full write-capable" qualified in
  `workers.py`, `writeops.py`, `framework/native/README.md`.
  `FEATURES`: 263 launch, 266 accent, 270 RoadJet are
  `placeholder plan only`; 272 tune is placeholder-only until
  captured vendor+twin evidence (MHD never sendable); 270
  and 274 now have entries (274 ABSENT/reserved); 273 ABSENT
  unchanged. Manifest is now 17 entries, connectors
  260–270+272+273+274 (ci.sh, release pipeline check, and
  manifest tests updated to match).
- **L1 one NBT-AAD-active rule.** Collector busy/no-contention
  rule wins everywhere: `ScanPlan.start(nbt_aad_active=True)`
  refuses busy, bench `nbt-aad-active` scenario and rehearsal
  step 3.2 relabelled (refused while active, new plan runs
  once inactive), `docs/bench-scenarios.md` +
  `docs/parked-session.md` updated. Raising detection probe
  in `SharedCollector.full_scan` fails closed as
  `DiagnosticsBusy` (same helper as `run_write`).
- **L2 FLM clock domain.** Adapter `_now_ms` bounds monotonic
  seconds (0..1e12); huge/broken clock hands back via routine
  stop instead of `OverflowError`, timeout cooldown reported
  unknown. `FlmPacer.record`/`timeout` enforce monotonicity
  (`max(last, now)`, cooldown never moves backwards) in
  Python and C (C saturates int64).
- **L3 all-zero FLM frame invalid.** `flm_composed_action`,
  `flm_element_action`, `flm_channel_action`,
  `flm_frame_action` refuse all-zero/pwm=0; routine stop is
  the only off. Adapter element/channel-off still composes
  with the side's other levels (incl. low/none off) or stops.
  Native element/channel plans mirror (pwm=0 → INVALID).
- **L4 delivery summary.** Original body labelled HISTORICAL;
  FLM01 bullet corrected to car-proven 2026-12-14 map tier
  (no front-indicator channel, mirror route).

## Audit A — fixed / documented

- **A13-A1 FIFO cross-filesystem move.** `_move` refuses
  before anything moves when the tree contains special files
  (FIFO/device/socket, nested included, bounded scan) and the
  destination is another filesystem; copy failures
  (`shutil.Error`/`OSError`) remove the partial destination
  (source intact) and refuse cleanly with journal state named
  via context — no uncaught traceback. Preflight refuses
  replaced folders with cross-device specials (dry-run
  predicts install); rollback restore and quarantine
  (nested specials at plan time) get the same check before
  any deletion/dry-run return. Same-filesystem FIFO moves
  still preserve via rename.
- **A13-A3 ceremony/sidecar wording + signing path.**
  `docs/phase13-signing-ceremony.md` and
  `ceremony_dryrun.py` C01 corrected: authenticity is the
  sha256 verified out-of-band; the sidecar beside the zip is
  not out-of-band. `mdeck_sign.validate_real_bundle` now
  passes the signer's own computed hash as `expected_sha256`
  to `load_bundle`, so the sibling sidecar is never
  auto-discovered on sign/verify — a zeroed sidecar beside a
  copy of the canonical slim bundle neither warns nor blocks
  (regression-tested).
- **A13-A2 counter allocation: NOT decided.** Documented in
  the ceremony doc as the maintainer's decision with three options
  (distinct counters + floor rule; envelope semantics change
  + re-audit; sign one bundle form per release). C02 stays
  blocking; no key ceremony until the maintainer picks.

## Parity vectors

`vectors_workers.txt`: 1,261 → **1,274 total / 980 unique**
(13 Phase 13 regression vectors: strobe_step pwm=0 dark +
pwm=50 intermediate, FLM channel/element pwm=0 invalid ×3,
FLM pacer backwards record/timeout sequence ×8). Existing
clear/FLM vectors now also pin the H1/L3 flag changes.
gcc == clang == Python, gcc ASan/UBSan clean
(`tests/test_phase9_workers.py`, `make -C native test`,
`make -C native test-asan`).

## Test evidence (exact counts)

- New regressions `tests/test_phase13_fix_logic_installer.py`:
  **29 tests OK** (H1/M1–M7/L1–L4/A1/A3).
- Audit-D baseline set (phase12 fix2+fix3, f90logic,
  phase9 workers, invariants): 129 before, still green inside
  the full run below.
- Framework `unittest discover -s tests`: **791 tests,
  3 failures** — all three are the host-RC sha256 pin
  (`test_phase7_rc` ×3): M7 tier wording changes
  `writeops-manifest.txt` bytes inside the 12.0.1-rc1 host
  RC, new reproducible hash
  `7a5fc7949f84cdde0873f0a3f7160fccba2ae2e089abaac0df725408e8310b91`
  (same across hashseeds). Version bump + repin is
  integration work; this team did not reuse 12.0.1-rc1 for
  new bytes. `ci.sh` invariants + native + ASan stages pass;
  test stage fails only on those 3 pins.
- Installer bundle suite (`installable-routes`):
  **147 tests OK**.
- Signing suite (`framework/signing`): **9 tests OK**.
- `writeops.simulate_all()`: ok, 48 checks (unchanged count).

## Remaining (integration / the maintainer / car)

- Integration: version bump (never reuse 9.3.9-rc1 /
  12.0.1-rc1 for new bytes), rebuild slim+full + host RC,
  repin hashes, recount suites/count claims in
  README/CHANGELOG/roadmap/delivery-summary (750/887 and
  1,261/971 figures are now historical).
- the maintainer: A13-A2 counter allocation + ceremony go; parked
  session; tune vendor; hero likeness (unchanged).
- Car/SDP (unchanged): car-proven 0/11, native QNX 0/15,
  HealthOwlFS W20204I, MStrobe gates compiled in, flap
  variant, DSC_G11 DBE1, CBS twin mirroring, tune twin-send
  validity, 273 Updates + signing key.
