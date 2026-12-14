# MDeck Suite Phase 9 — native workers (Team 1 improvement)

> **Historical (Phase 9 snapshot, relabelled Phase 12 fix2 R5).**
> Counts/claims below are as of Phase 9: worker parity is now
> 1,222 total / 932 unique vectors (54 kinds), logic 2,839 /
> 2,663, the Python/C mirrors agree on sampled vectors (not an
> "exact mirror" of every sequence -- history/CBS sequences are
> Python-canonical, not in C), and 586F uses the upstream
> unsigned form with sentinel/range rejection (the s16-hPa form
> is not identical at sentinel/high raw; low-pressure
> signedness UNVERIFIED).  Current truth: `docs/phase12-fix2-f90.md`,
> `framework/native/README.md`.  Native QNX payload 0/15.

2026-12-14, PC only. Nothing installed on the car, nothing pushed
publicly, no authors contacted. Direction (the maintainer): build the full
write-capable feature set on PC from the workable upstream code — do not
limit to read-only. Confirm prompts + Park/speed-0 witnesses stay as the
designed interlocks; hand-back/restore is always available and ungated;
no removed restrictions re-added.

## What was built

Portable C99 workers/logic for every core entry 260–269 plus the 272
tune slot, sharing one action-plan model, with a Python mirror
(sampled-vector parity; see historical note above):

- `framework/native/include/mdeck_workers.h`,
  `framework/native/src/mdeck_workers.c` — C99, no QNX/BMW headers, no
  I/O, integer milli-units only (exact parity). Functions return action
  plans (ecu + UDS bytes + kind) for the QNX worker to send under the
  42861 diagnostic lease; state machines consume reply codes.
- `framework/mdeck/workers.py` — Python mirror + `SimECU` simulated-ECU
  executor for mock tests.
- `framework/native/tests/vectors_workers.txt` — 862 shared vectors
  at Phase 9 (1,222 total / 932 unique now);
  `framework/native/tests/test_workers.c` canonical harness;
  `framework/tests/test_phase9_workers.py` — 17 tests: gcc parity,
  clang parity, gcc ASan+UBSan parity, registry cross-check,
  simulated-ECU sequences (clear, strobe hand-back, xDrive, flap,
  service), interlock invariants.
- Build: `make -C framework/native test` (2,839 logic vectors +
  worker vectors, 862 at Phase 9 / 1,222 now), `make -C framework/native test-asan`, CMake
  `test_workers` + ctest, `framework/ci.sh` native stage. QNX mode
  compiles `mdeck_workers.c` too and still refuses cleanly without
  licensed SDP 6.5 + porter framework libs. MDeck-native QNX
  payload remains 0%; the installable candidate is the separate
  renumbered-upstream bundle 9.2.1-rc1 (docs/installable-routes.md).

## Honest tiers

- **Built + mock-tested** (this phase): every sequence below, against
  simulated ECUs and parity vectors (862 at Phase 9), gcc + clang.
  clang sanitizer runtimes are absent on this box
  (`libclang_rt.asan/ubsan` missing, verified) — clang parity is
  unsanitized, gcc carries ASan+UBSan.
- **Car-proven**: only what was already proven upstream / on the maintainer's car
  (noted per app). Nothing in this phase ran on the car.
- **UNVERIFIED placeholders**: bank-delta alert threshold (alert ships
  OFF), DA2E Park encoding (uncalibrated decode fails closed),
  FLM01 channel map (whole-side only), S63 flap variant (resolved by
  probe reply, never assumed), DSC_G11 xDrive mechanism, CBS version
  on this car, all DID scalings except the upstream unsigned
  4205/586F forms (586F signedness UNVERIFIED).

## Per-app spec vs upstream

### 260 Gauges — twin-bank
Decode 4205 boost abs `raw/128 kPa` (CalgonDD
`repos/Custom-ID6-Apps/source/native/src/gauge_core.c:28`, iDriveDeck
`repos/iDriveDeck/source/entrynav/src/gauge_core.c:26`, OwlDrive
`repos/dds-owldrive-mg1/src/tuning_data.c:62` raw×20/256 hPa —
identical) and 586F oil pressure (OwlDrive s16 hPa
`tuning_data.c:175,182`; iDriveDeck raw×0.001 bar unsigned).
**Not identical**: the forms differ at sentinel/high raw
(0xFFFF/0x8000); current code uses the upstream unsigned form
0–20000 with sentinel rejection, signedness at low pressure
UNVERIFIED. Both still F90-unproven. Twin-bank: headline = lower bank,
never averaged/merged; one bank silent/stale = fault state, no
headline; delta shown, alert OFF by default with UNVERIFIED threshold.

### 261 Shift
Target 6,000–8,000 rpm (ShiftDeck range fits S63; bar full 8,000
iDriveDeck `shift_deck.cpp:18`), hysteresis latch (CalgonDD
`mshift.cpp:530`), 2,000 rpm approach bar 0–12 + SHIFT 13
(iDriveDeck `shift_deck.cpp:90-91` shape). Invalid target refused.

### 262 Warm-up
Coolant + oil targets (configurable, milli-°C), ready only after 3
consecutive samples both at target; unknown never counts as warm
(MTemps warm-up concept, CalgonDD `mtemps.cpp:1-3`; WarmDeck
read-while-open discipline is the collector's, unchanged).

### 263 Launch
All 8 MLaunch modes (CalgonDD `launch_timer.h:25`: 0-60, 60-130,
0-100, 100-200 mph set + km/h set), split speeds 30 mph / 50 km/h
(`launch_timer.h:19-20`), linear crossing interpolation, 4 km/h lift
abort, 60 s timeout (`launch_timer.h:15-16`), best-record keeping.
Read-only timing; no actuation.

### 264 Fault codes — scan, clear, exhaust flap
Scan plans over the corrected 36-ECU registry (KAFAS 0x5D, twin DME
0x12/0x13 separate): full-36 / quick-17 / group / single. Health Owl
scan design adopted (OwlDrive `health_data.c:1-2`); MDeck asks the 36,
not OwlDrive's 76; no learned-skip.
Clear: DME-only by default (0x12/0x13 separately; non-DME refused),
snapshot + confirm naming codes + ignition-on + engine-off, full
sequence from CalgonDD `clear_dme`
(`collector.c:558-622`): `14 FF FF FF`; NRC 0x21 retry once after
350 ms; NRC 22/31/7E/7F → extended session `10 03`, erase once,
re-read in session, restore `10 01`; no-answer NEVER retransmitted
(may have been carried out) → re-read only; DME info-memory
`31 01 0F 06` after positive erase on DMEs only; mandatory re-read
`19 02 0C` before anything is called cleared. iDriveDeck clear shape
`collector.c:285`. Clear-all does not exist. Confirm + Park/speed-0.
Exhaust flap: CalgonDD variants (`collector.c:628-660,665-742`):
1 = `2F 60FD 03` duty×100, 2 = S63TU-family duty×655.36 + hold `FF`
(`03 1999 FF` open / `03 E666 FF` closed), 3 = `2F 611E 03` regulated.
Unknown variant → upstream force/NRC resolution: release 60FD only
separates electric from regulated/vacuum, then force v1, NRC 13 →
force v2, NRC 22/31 → force v3 611E, vacuum 60C1 last. A release
reply never labels a variant. Both DMEs always
addressed. Tune-app ownership blocks force; hand-back to auto
(`2F <id> 00` both DMEs) always available ungated. S63 flap command
itself: built+mock-tested, not car-proven.

### 265 MStrobe — actuation
Pattern-step mask: mirror L/R held `2F 45 01 03 10/11 64`, rear
indicators `20/21`, FLM01 whole-side routine `31 01 30 00` + 12×
(`32 <PWM>`) per side (0x43/0x44), timed high beam
`2E D5 42 00 05 <ticks BE>`; timed dipped fn 03 is refused when
switching on (lamp_allowed), ticks=1 ends it. Gate (fresh Park + speed 0) checked
before every step, compiled in — upstream ships `MSTROBE_GATES 0`
(CalgonDD `mstrobe_worker.c:84`, gate at `:206,245,1295`); no track
bypass in the F90 profile. Virtual BDC outputs 0x0D/0x0E and timed
fn 0x06/0x07/0x08 are unrepresentable in the mask. STOP always
available ungated, order: end timed (ticks=1, never 0) → per-output
hand-back `2F 45 01 00 <out> 00` (bulk `FE` refused on BDC_G11, never
emitted) → FLM stop `31 02 30 00` → default sessions `10 01`.
FLM01 channel map UNVERIFIED: whole-side labelled as such.

### 266 MTools — accent owner, effects, restart
Sole accent owner: apply requires factory backup verified + probation
armed before any system file write (CalgonDD `accent_tool.c:4-5,23-27`
order; probation/auto-revert in existing guardrails port). Factory
restore file-op always available. Effects snow/rain/meteor/off
(`mtools/src/snow.c:8`). Restart iDrive: confirm + Park/speed-0,
gated inside accent_plan for apply AND factory restore (no ungated
restart path).
File-op/restart/effect actions are abstract plans for the QNX file
worker; recolour maths stays in upstream `accent_core.h` at port time.

### 267 MService — CBS + history writes
CBS item parse (12-byte layout, CalgonDD `cbs.h:6-15`), owner routing
(`cbs.h:146`), offered items (`cbs.h:151`), default reset
`2E 10 01 01 <id> 64 1F 80 00 0F FF <m> <y> FF 00` version 5/6
(`cbs.h:161-173`), before-state saved first, confirm + stopped,
re-read judged by `cbs_reset_took` (`cbs.h:175-178`); refusal reason
`22 10 02` at the worker layer. History add `31 01 A0 81 + record`,
erase `31 01 A0 80` (CalgonDD `mservice_worker.c:12-13`), confirm +
stopped, exact-bytes record. CBS reset is built (not excluded);
car CBS version UNVERIFIED until read.

### 268 Save Diagnostics
Planner with upstream caps: 3 MiB snapshot, 100 MiB free floor,
≤5 kept, 1 KiB closing reserve (`savediag-snapshot.sh:13-14` via
`guardrails.py:300-303`), FNV-1a manifest checksum.

### 269 Sport / xDrive
Sport channels: only 4205/586F decode; every other DID passes raw
flagged unverified — no invented scalings.
xDrive switch: DSC 0x29 `22 DBE1` capability read first, confirm +
Park/speed-0, `2E DBE1 00` RWD / `01` AWD, NRC 0x21 busy retry
bounded 6, read-back confirmation, restore-AWD plan always available
(OwlDrive `xdrive_g30.c:4-9,32` + write/retry/read-back sequence;
iDriveDeck `ports/xdrive_control.h:174` same `2E DBE1` write).
Auto-restores AWD next ignition (upstream). Status plan reads
`22 DBE1` + `22 A155` split. F90 DSC_G11 mechanism built+mock-tested,
not car-proven (dev cars were G30 non-M / F-series).

### 272 Tune slot
Exactly one vendor (MHD/BM3/MGFlasher) enforced; status/read-back
always; map/flap change = confirm + parked, send once, read back;
flap refused while 264 owns it. Vendor command bytes are never
invented: tune_plan actions are kind PLACEHOLDER, ecu 0, unsendable;
the identified twin-DME vendor profile supplies real bytes at port
time — this layer is interlock/ownership only.

### Shared interlocks
`mw_gate_ok`: fresh (≤2 s) positive Park + speed exactly 0, else
closed. `mw_da2e_park`: DA2E encoding unresolved on this F90
(upstream reports conflict: OwlDrive `xdrive_g30.c` stationary_parked
vs iDriveDeck `xdrive_control.h:89-115` DA27 workaround) —
uncalibrated decode returns unknown for every input; only an explicit
on-car calibration (exact bytes + optional DME selector witness 0x04)
can produce Park. AirPlay GPL receiver separate, not in this code;
NBT-AAD untouched; no BMW proprietary data; licences/attribution
preserved in file headers.

## Triple-check (3 upstreams)
1. Self vs pinned source: every byte sequence above traced to the
   cited file:line in `repos/` clones; registry order cross-checked
   against `framework/mdeck/registry.py` by test.
2. Cross-upstream: 4205 scaling identical in all three; clear bytes
   identical CalgonDD/iDriveDeck; xDrive `2E DBE1` identical
   OwlDrive/iDriveDeck; DA2E conflict named, not papered over;
   MStrobe gates OFF upstream → compiled IN here per manifest.
3. Independent mechanical: parity vectors (862 at Phase 9)
   byte-identical C (gcc) ==
   C (clang) == Python; gcc ASan+UBSan clean; simulated-ECU tests
   assert exact sent-byte sequences incl. hand-back completeness and
   no-retransmit rules; `make native test/test-asan`, CMake ctest
   2/2, QNX refusal intact.

## Blockers / next gates
- QNX payload: licensed SDP 6.5 + HU framework libs absent (porter
  inputs, never bundled) — MDeck-native payload still 0% (candidate
  9.2.1-rc1 is upstream payloads, not this code compiled).
- clang sanitizer runtimes absent on this box.
- Car facts still needed before any install: PASS-SCAN gateway gate,
  DA2E calibration capture, FLM01 channel mapping, S63 flap variant
  probe, DSC_G11 DBE1 capability, CBS version, DID scaling capture
  vs ProTool. All are parked-session items; the host logic can
  consume their answers, but the missing native pieces (HSFZ/
  lease, RHMI plugin, DescFiles, worker mains, witness
  acquisition, history/CBS C ports, accent file worker,
  UI/launcher, signing/update, staging) still have to be built.
