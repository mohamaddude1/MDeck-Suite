# MDeck Phase 14 — Team 1 improvement (F90 logic/writeops)

2026-12-14, PC only. Nothing on the car, nothing pushed, no
authors contacted. `framework/installer-exe/` untouched; no bundle
rebuild, no version bump (coordinator integration). Canonical
**9.3.10-rc1 slim (conditional 260-270) + full (personal-only)**
hashes re-verified unchanged after this team's work (slim
`f00c1730...a1`, full `72e8b1f2...2b`). Candidate 11/11,
car-proven 0/11, MDeck-native QNX 0/15, overall 60-70% —
unchanged; nothing here raises a tier. NBT-AAD detect-only,
untouched. PNGWing art untouched, out of every bundle/export.
FLM01 map unchanged (car-proven, symmetric 0x43/0x44: DRL CH1+10,
low CH2+3+9, high CH5+7, cornering CH6, side marker CH4, none
CH8/11/12, no front-indicator channel).

Scope was host-fixable residuals in native workers / writeops /
scan / strobe pacing / fault-clear / twin-bank bounds / DA2E+CBS
capture readiness. Every canonical change is mirrored Python+C
with parity vectors.

## 1. Fault-clear: abandon + session restore on emit

- **Session restore gap (real):** `extended` was set only on a
  positive 10 03 reply. A no-answer/malformed session reply may
  still have been carried out, yet finish emitted no 10 01
  restore. Now `extended` is set when 10 03 is *emitted*
  (`workers.ClearFlow`, C mirror); `session_ok` remains the
  verified-tier proof flag.
- **`ClearFlow.abandon()` / `mw_clear_abandon()`** (new canonical
  API, workers declared/exercised 58 -> 59): bounded exit from
  any in-flight state (1-6, 8). State 8 (reread-unresolved)
  previously wedged the flow — `start` refused, only
  `retry_reread` available, extended session potentially
  stranded. Abandon lands terminal not-verified (9), never a
  second erase, emits restore hand-back iff 10 03 was emitted;
  idle/terminal is INVALID with no actions. Outcome stays
  unresolved for the caller (never retransmit).
- Adapter `f90logic.ClearFlow.abandon(t)`: supersedes any
  pending canonical step (nothing actuating emits after
  abandon), pending becomes restore-only, state not-verified,
  ECU stays in `_clear_unresolved` until a fresh reply-parsed
  read resolves it.

## 2. Twin-bank bounded

`twin_boost` / `mw_twin_boost`: gauge boost outside
-100000..450000 mkPa (host bound derived from the 4205 absolute
decode range 20..450 kPa + positive ambient; not a car fact) is
now that bank unknown/silent — status 1 naming the implausible
bank, no headline, no delta, no alert. Previously -5000 mkPa
headlined and 10^18 mkPa produced a delta/alert. Stale window
bounded to <= 60000 ms (config beyond that is status 2).

## 3. DA2E calibration: unknown selector is -1, never fabricated

`da2e_calibration` / `mw_da2e_calibration` accept selector -1
(witness not captured). Distinct Park bytes calibrate without
relying on unknown selectors; the 00 00 witness route refuses
when a colliding position's selector is unknown (it could be
0x04). Capture validator now records a missing 5542 witness as
-1 instead of fabricating selector 0, which could previously
let a colliding-00 00 sheet calibrate.

## 4. FLM pacing bounds (map unchanged)

`FlmPacer`: config bounded 0..60000 ms (Python raises; C init
clamps out-of-domain to the 250/1000 defaults instead of an
unbounded wait). Consecutive-timeout counter saturates at 1000
in Python and C (backoff already capped x4; C int could
otherwise overflow). Adapter identical-frame semantics pinned by
test: coalesced inside 250 ms, re-sent after the interval
(renew), different frame inside interval/cooldown refused with
wait. Hand-back remains ungated/unpaced.

## 5. Scan isolation

`ScanEngine.scan`: an unexpected transport exception on one ECU
is that ECU `unresolved` (detail names the error, not
absent/dead) and the other 35 results survive — previously one
`ValueError` killed the whole 36-ECU scan. A raising cancel
check fails closed (partial stop); a raising progress callback
cannot destroy scan evidence. Ident-read failures of any kind
leave ident absent and keep the fault result.

## 6. Runner flag strictness

`writeops.run_sequence`: only `handback is True` bypasses the
lease/foreground/gate binding and only `sendable is True` is
sent. A forged/foreign action with `handback=1` previously sent
ungated; `sendable="yes"` previously sent bound. Error paths no
longer assume `.kind` exists.

## 7. DA2E/CBS capture readiness

- Lowercase/mixed hex accepted (capture tools emit both cases;
  whitespace/0x prefixes still refused).
- **CBS twin probe refused/silent completes the capture**, as
  the validator docstring always claimed but the code never
  allowed: `0x13` entry with `attempted: true` and null or
  settled-NRC (7F 22 xx, xx != 0x78) replies, or settled NRCs
  alone, yields verdict
  `refused-or-silent-on-0x13-in-this-capture`. Present-but-
  unparseable replies are garbage, never excused as silence
  (caught by this team's own test); required modules get no
  attempted excuse; pending 0x78 is not settled. Synthetic
  fixtures `refused`/`silent` added; `absent` remains
  not-probed/PARTIAL.
- **Evidence-gated outputs:** `evidence_calibrations` (DA2E) and
  `evidence_offerable_items` (CBS) are populated only for a
  non-synthetic COMPLETE sheet. The existing
  `calibrations`/`offerable_items` remain the labelled dry-run
  derivation (synthetic/partial/invalid included) — a UI/gate
  must consume the evidence fields. `capture_readiness` unlock
  text updated to match.

## Tests (exact)

- New `framework/tests/test_phase14_improvement.py`: **26 tests
  OK** (twin bounds, DA2E -1, clear abandon canonical+adapter,
  pacer bounds/saturation/adapter pacing, scan isolation,
  runner strictness, capture hex/twin/evidence).
- Parity vectors `vectors_workers.txt`: 1,274/980 ->
  **1,313 total / 996 unique / 58 kinds** (+39: twin bounds x6,
  da2ecal -1 x5, clear_abandon sequences x28). Logic vectors
  unchanged 2,839/2,663. gcc == clang == Python, gcc ASan/UBSan
  clean (`test_phase9_workers`, `make -C framework/native test`
  + `test-asan` exit 0). C edge probe extended (abandon NULLs,
  pacer clamp/saturation, twin bounds) and passes plain +
  ASan/UBSan (`detect_leaks=0`; LeakSanitizer cannot run under
  this box's ptrace, same limit as before).
- `framework/ci.sh`: **exit 0, 817 tests OK** (Phase 13: 791;
  +26 new). Host-RC pin did not break (writeops manifest bytes
  unchanged).
- `writeops.simulate_all()`: ok, 48 checks.
  `flm01_verify.verify_flm01()`: ok, F01-F07 pass.
- Bundle/installer suite not re-run (no bundle/installer files
  touched; both canonical hashes re-verified identical).
  Expected integration recount if that suite is unchanged:
  817 + 147 = **964** (Phase 13 total 938). Coordinator recounts.

## Files

Edited (allowed scope only): `framework/mdeck/workers.py`,
`framework/mdeck/f90logic.py`, `framework/mdeck/writeops.py`,
`framework/mdeck/scan.py`, `framework/mdeck/capture.py`,
`framework/native/src/mdeck_workers.c`,
`framework/native/include/mdeck_workers.h`,
`framework/native/tests/test_workers.c`,
`framework/native/tests/test_edge_probe.c`,
`framework/native/tests/vectors_workers.txt`,
`framework/native/README.md` (vector count),
`framework/tests/test_phase9_workers.py` (clear_abandon harness
+ counts), `framework/tests/test_phase12_improvement.py` and
`framework/tests/test_phase13_flm01_native.py` (count pins
59/59, 1313/996). New:
`framework/tests/test_phase14_improvement.py`, this file.
Integration note: `mdeck/*.py` bytes changed — if a host RC /
bundle including them is rebuilt, version must bump, never
reuse 9.3.10-rc1 / 13.0.0-rc1 for new bytes.

## Residuals (unchanged, not host-fixable here)

Car-proven 0/11, native QNX 0/15, overall 60-70%. DA2E Park
encoding, CBS twin mirroring/version, DSC_G11 DBE1, flap
variant, tune vendor/twin-send, MStrobe gates compiled in,
HealthOwlFS W20204I load, 273 Updates + signing counter
allocation (the maintainer decision) all still need car/SDP/the maintainer evidence.
Capture sheets are ready to receive that evidence; no value in
this round is a car value.
