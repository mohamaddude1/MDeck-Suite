# MDeck Suite Phase 12 — Team 1 improvement / F90 logic

2026-12-14, PC only. Nothing on the car, nothing pushed, no authors
contacted, no purchases, NBT-AAD untouched, licences preserved.
Bundles were **not** rebuilt; README/CHANGELOG/design/framework
installer code untouched (other teams). Canonical bundles remain
**9.3.3-rc1 slim (conditional, default 260-270) + full
(personal-only)**. Car: 2019 F90 pre-LCI, NBTevo_W20204I, 1440x540
touch, twin DME 0x12/0x13, 36 ECUs, KAFAS 0x5D. Scope: native
payload readiness + SDP route evidence + F90 logic residuals only.
Full write capability stands; nothing here makes anything read-only.

Inputs read: `README.md`, `docs/phase11-integration.md`,
`docs/qnx-host-options.md`, `framework/QNX-PORT.md`,
`docs/payload-map.md`, plus Phase 11 Team 1 doc and the pinned
clones (CalgonDD v1.8.9 `e1c34a20`, iDriveDeck `9c947a55`,
OwlDrive v2.34 `13c2ecd0`) as text. Upstream fittings/changelogs
first: no new wire bytes were invented this phase.

## 1. Found + closed: 6 native worker functions had no parity proof

Mechanical audit (parse header declarations vs C definitions vs
parity-harness usage vs shared vectors) found the workers header
declared **45** `mw_*` functions, all 45 defined in
`native/src/mdeck_workers.c`, but only **39/45 exercised** by the
shared-vector harness. The six with no harness kind and no vector —
so C/Python agreement was asserted, never measured:

| Function | Why it matters |
|---|---|
| `mw_witness_read_plan` | DA2E + 5542 Park-witness reads (0x18/0x12) |
| `mw_da2e_calibration` | Park calibration accept/refuse (fail-closed core) |
| `mw_clear_retry_reread` | clear-flow recovery from reread-unresolved |
| `mw_flap_probe_actions` | exhaust-flap variant probe, both banks |
| `mw_lamp_allowed` | dipped beam never switched on (MStrobe) |
| `mw_cbs_owner` | CBS item routing 0x12/0x29/0x60 (twin-oil = 0x12) |

Fix, canonical in all layers, no semantics changed:

- `framework/native/tests/test_workers.c`: 6 new harness kinds
  (`witness`, `da2ecal`, `clear_retry`, `flapprobe`, `lamp`,
  `cbs_owner`) with canonical lines matching the existing shapes
  (plan lines, state+delay for clear, stage+plan for flap probe).
- `framework/tests/test_phase9_workers.py`: Python canonical mirror
  for the same 6 kinds.
- `framework/native/tests/vectors_workers.txt`: **+95 vectors,
  1,016 -> 1,111**, 44 kinds total (was 38). New-kind counts:
  witness 1 (deterministic plan), da2ecal 12 (distinct / 00 00 +
  witness / P-N collision / selector collision / out-of-range),
  clear_retry 6 inside two stateful sequences (verified path and
  erase-unproven path; retry refused in idle/reread/verified/
  not-verified, re-read-only 19 02 0C from unresolved, never a
  second erase), flapprobe 24 (all 6 next-steps x open/closed,
  invalid step/mode, tune-owner, gate, confirm), lamp 20
  (d542 on/off/other, codes 01/02/03/05/FE/FF/00), cbs_owner 13
  (offered items + 0/-1/255 fallthrough to 0x60). Synthetic inputs
  only; no car values.
- Result: C == Python line-for-line on all 1,111 (gcc + clang +
  gcc ASan/UBSan, §6). No divergence bug was hiding in the six —
  but now that is measured, not assumed. Logic header for
  completeness: 25 declared, 25 defined, 24/25 harness-exercised,
  2,839 vectors; the one exception,
  `mdeck_voltage_config_default`, is classified edge-only in code
  (Phase 6 sanitizer snippet + internal caller; it fills float
  config defaults, so an integer canonical vector would not prove
  parity) instead of being silently uncounted.

## 2. Native workers readiness checklist, mechanically verified

New `framework/mdeck/native_readiness.py` `audit_native()` re-parses
the tree on every call (headers, sources, harnesses, vectors,
Makefile needles, qcc/Go/framework-pair presence) and returns a
checklist with status pass / gap (host-fixable) / blocked (needs
SDP, framework pair, car, or the maintainer). On this box, exact:

- **4 pass**: workers 45/45 defined; workers parity 45/45
  exercised, 1,111 vectors, 44 kinds, kinds<->vectors bidirectional
  (no harness kind without vectors, no vector kind without
  harness); logic 24/25 exercised + 1 classified edge-only, 2,839
  vectors; Makefile gates **15/15** present (qcc variant
  4.4.2,gcc_ntoarmv7le, C99, -Wall -Wextra -Werror,
  -mno-unaligned-access, visibility-hidden, --exclude-libs,ALL,
  --allow-shlib-undefined, soname, MSTROBE_GATES=1 compiled in,
  qcc/unlicensed/framework-pair refusals, nm undefined-symbol +
  sole-export gates, ASan/UBSan target).
- **0 gap**: nothing host-fixable is outstanding in the native
  tree after §1. (A partial tree reports gaps, never crashes —
  tested.)
- **5 blocked**: licensed SDP 6.5 `qcc` absent (`make -C
  framework/native qnx-check` -> `REFUSED: qcc not found`,
  make exit 2 — the correct refusal); porter-supplied HU framework
  pair absent (`native/frameworks/` does not exist, never bundled
  by design); Go absent; real RHMI C++ plugin absent (0 `.cpp` in
  `native/src/`, only `plugin_stub.c` link-shape stub); parked-car
  proof absent (0/11, 0/15).

Triple-check of the flag/refusal shape vs upstream (unchanged,
re-verified by the 15 needles): CalgonDD `native/build.sh:21-22`
strict C99/gnu++98 + framework-pair refusal; iDriveDeck adds
`-include stddef.h -mno-unaligned-access -D_QNX_SOURCE` and the
`nm -D -u` project-symbol gate; OwlDrive adds visibility-hidden,
`--exclude-libs,ALL`, PIC libgcc, `qcc -V` licence exit. MDeck
keeps the strictest union and HSFZ-only (no MOST, NBT-AAD rule).

## 3. SDP acquisition route evidence (repos only, re-verified)

`native_readiness.verify_sdp_evidence()` ties every route claim to
a repo-relative path + exact needle and re-finds it in the clones.
**15/15 citations found**, 0 missing:

| id | path | line |
|---|---|---:|
| cal-licensed-sdp | repos/Custom-ID6-Apps/source/docs/BUILD.md | 3 |
| cal-qcc-refusal | repos/Custom-ID6-Apps/source/tools/build_native.py | 20 |
| cal-licence-flake | repos/Custom-ID6-Apps/source/native/mtools/build_mtools.sh | 23 |
| cal-pair-no-redistribute | repos/Custom-ID6-Apps/source/docs/BUILD.md | 83 |
| idd-obtain | repos/iDriveDeck/source/docs/BUILD.md | 19 |
| idd-myqnx | repos/iDriveDeck/source/docs/BUILD.md | 22 |
| idd-legacy-confirm | repos/iDriveDeck/source/docs/BUILD.md | 28 |
| idd-eval-not-65 | repos/iDriveDeck/source/docs/BUILD.md | 32 |
| idd-keep-private | repos/iDriveDeck/source/docs/BUILD.md | 35 |
| idd-pair-from-hu | repos/iDriveDeck/source/docs/BUILD.md | 44 |
| idd-legitimately-licensed | repos/iDriveDeck/AgentReadMe.md | 24 |
| owl-real-qcc | repos/dds-owldrive-mg1/tools/build.sh | 2 |
| owl-no-shim | repos/dds-owldrive-mg1/tools/build.sh | 3 |
| owl-licence-exit | repos/dds-owldrive-mg1/tools/build.sh | 132 |
| owl-drvfs-trap | repos/dds-owldrive-mg1/tools/build.sh | 6 |

Routes A-F (same verdicts as `docs/qnx-host-options.md`, now
machine-checked; no route changed status in Phase 12):

- **A. Licensed SDP 6.5 via QNX/authorized source** — documented,
  unconfirmed for the maintainer. Cost **UNVERIFIED** (no price in any clone;
  none invented). Next is the maintainer's decision, then myQNX check + a
  written QNX licensing answer (supply, terms, host support,
  price) before any purchase. SDP 8.0 30-day evaluation does not
  establish SDP 6.5 entitlement/compatibility — do not buy it
  expecting this build.
- **B. Existing entitlement** — free first check (myQNX / Download
  Center legacy listing). Transfer/second-hand UNVERIFIED and
  undocumented; workplace licences stay out of the personal build.
- **C. No SDP, host-only** — active holding state, $0. Installable
  route needs no SDP; native payload stays 0/15 and is never
  claimed otherwise.
- **D. Prebuilt upstream as-is** — not an MDeck route; renaming/
  repackaging prebuilts or redistributing iDriveDeck packages /
  the framework pair is forbidden.
- **E. Cross-compile shim approximation** — closed,
  upstream-discouraged (OwlDrive: real qcc, no header shim, no
  soname stubs, no soft-FP workarounds), UNVERIFIED.
- **F. Someone else builds it** — not pursued; no contacting
  authors without the maintainer's explicit go-ahead. Cost UNVERIFIED.

A clone update that removes any needle now fails the Phase 12 test
loudly instead of leaving a stale route claim. If `repos/` is
absent (host bundle), verification reports 0/15 found — evidence
absent, never a silent pass.

## 4. Twin-bank / 36-registry payload gaps via config/resource

`native_readiness.payload_gap_matrix()` computes the matrix from
`payload_config` + `registry` (counts not re-typed): **16 gaps =
1 closed-by-config, 4 bounded-in-payload, 1 label-only, 6 SDP-only,
3 car-capture, 1 the maintainer-decision.**

- Closed by config (1): exact-36 asked set — units.prefs seed,
  36 tiles / cap 42, both DMEs, KAFAS 0x5D, 0x50 absent.
- Bounded in payload (4): primary scan asks 11 (compiled-in 12
  minus 0x07; MDeck quick-17 differs — 7 quick ECUs full-only,
  0x5E primary-not-quick); `dtc_<AA>.txt` descriptions from the maintainer's
  own ISTA export only (none shipped); knock per-bank via
  TuningOwlFS page (V8 family-gated, UNPROVEN on car); exhaust flap
  both banks via CalgonDD (result reported is 0x12's, variant by
  force/NRC probe).
- Label-only (1): misfire/fuel-trim are single-bank (0x12) data;
  labels must not overclaim.
- SDP-only (6): tile names/order + registry/SGBD labels (0x13
  shows "DME 2", 0x08 shows "LCW"); group/single/faulty selective
  modes + scan-age UI; VIN info-page hiding; twin-bank boost
  headline/delta/alert (no shipped payload reads 0x13 boost);
  MStrobe gates compiled in (the only alternative that can block
  actuation is SDP rebuild MSTROBE_GATES=1 + DA2E capture);
  273 Updates + signing ceremony (bundles UNSIGNED, 273 absent).
- Car-capture (3): CBS oil twin mirroring (reset routes 0x12 only
  until the 0x13 probe proves otherwise); DA2E Park encoding +
  engine-state witness (capture host-ready, decode fail-closed);
  HealthOwlFS load on W20204I (staged 264-alone first-open is the
  proof).
- the maintainer-decision (1): tune vendor / AirPlay in-out / extras / hero.

No config file in any of the three suites selects a DME address,
renames a tile, or enables the MStrobe gate — those residuals are
SDP/car/the maintainer, not host effort, and the matrix says so per row.

## 5. Performance / startup measurements (host only)

`measure_logic()` (7 batches, median/min us per op, exact checksums
pinned in tests so fast-but-wrong cannot pass) and
`measure_startup()` (fresh interpreter + logic imports). This box,
under concurrent Phase 12 team load, so treat as order-of-magnitude,
not gates; host timings say nothing about QNX/HU timing.

| path | ops/batch | median us/op | min us/op | checksum |
|---|---:|---:|---:|---:|
| workers.scan_plan full-36 | 2000 | 1.533 | 1.524 | 29022000 |
| workers.scan_plan quick-17 | 2000 | 1.499 | 1.480 | 11774000 |
| registry.select full-36 | 2000 | 1.732 | 1.723 | 29022000 |
| exact36_presentation | 200 | 51.086 | 47.493 | 50400 |
| units.prefs seed parse | 2000 | 29.560 | 13.410 | 504000 |
| workers.twin_boost | 5000 | 1.357 | 1.351 | 175000000 |
| gate + da2e fail-closed | 5000 | 1.308 | 1.300 | 350000 |
| ClearFlow verified cycle | 1000 | 5.454 | 4.336 | 854000 |
| strobe_stop_all hand-back | 2000 | 8.155 | 7.763 | 154000 |

Reading: scan-plan/registry/twin/gate logic is ~1.3-1.7 us/op —
negligible beside any HSFZ round trip; the heaviest host path is
exact-36 presentation construction (~51 us), still three orders
below a scan. No optimisation was warranted; none was made (a
faster wrong answer helps nobody). Startup: interpreter + import
of workers/registry/payload_config/capture/native_readiness
median 102 ms over 5 repeats early in the phase, 224 ms over 7
repeats under concurrent load (min 196, max 381) — load-dominated,
reported as a range, not a gate. HU worker startup remains a
parked-car measurement.

## 6. Tests run (exact) and bundle impact

- New `framework/tests/test_phase12_improvement.py`: **20 tests OK**
  (audit counts/checklist/partial-tree, 6 gap-closure semantics,
  SDP routes/citations/missing-tree, gap matrix counts +
  agreement with payload_config, perf checksums/scale/validation,
  startup).
- `tests.test_phase9_workers` + `test_phase12_improvement` +
  `test_phase11_improvement`: **66 tests OK** (includes gcc +
  clang + ASan/UBSan parity over all 1,111 vectors).
- `make -C framework/native test`: exit 0, `native vectors ran:
  2839 lines, workers 1111 lines`, nm gate OK.
  `make -C framework/native test-asan`: `workers ASan/UBSan OK`.
  `make -C framework/native qnx-check`: REFUSED (no qcc), as
  designed.
- Full `framework/ci.sh`: invariants OK, native 2,839 + 1,111,
  ASan OK, then discover **667 tests, FAILED (errors=2)** — both
  errors are loader failures in other teams' concurrent in-progress
  installer work (`installable-routes/installer.py` NameError:
  `ipaddress` not defined, breaking `test_phase10_framework` and
  `test_qa_phase9_installable` imports; count is depressed because
  those suites collapse to 2 loader errors). Not this team's files
  and explicitly out of scope to edit; coordinator/integration
  must re-run ci.sh once that work lands. Expected ci discover
  count after integration: 667 (Phase 11) + 20 (this team) + other
  teams' additions, exact total theirs to recount.
- Bundle impact: **none from this team** — no bundle rebuilt, no
  staged payload changed, `writeops.FEATURES` manifest unchanged.
  Two integration notes: (a) parity count in README/docs still
  says 1,016 — integration updates it to **1,111** (README is
  another team's file this phase); (b) new
  `mdeck/native_readiness.py` is host logic, but if the host RC
  bundle is rebuilt including `mdeck/*.py`, its bytes change and
  the version must bump, never reuse.

Files changed (6): `framework/native/tests/test_workers.c`,
`framework/native/tests/vectors_workers.txt`,
`framework/tests/test_phase9_workers.py` (mirror only),
`framework/mdeck/native_readiness.py` (new),
`framework/tests/test_phase12_improvement.py` (new),
`docs/phase12-team1-improvement.md` (this file).

## 7. Honest tiers (unchanged, denominators unblurred)

- Installable candidate: **11/11** default connectors 260-270
  (full adds 271/272x3/274/extras; 273 absent 0/1).
- Car-proven as renumbered set: **0/11**.
- MDeck-native QNX payload: **0/15** — parity proof got stronger
  (45/45 functions, 1,111 vectors), compiled payload still zero.
- Overall to car-proven v1: **60-70%, unchanged band**. Basis:
  Phase 12 Team 1 removed the last host-side parity blind spot and
  made readiness/SDP/gap claims machine-checked, but added zero
  car proof and zero native payload. Cap is still 0/11,
  HealthOwlFS load unproven, SDP/native 0/15 UNVERIFIED,
  273/twin-boost/MStrobe-gates-compiled-in missing, the maintainer decisions
  (parked session, SDP route A/B vs park at C, extras/launcher,
  tune vendor, AirPlay, hero) outstanding.

Remaining host-fixable (next phase, if wanted): capture-sheet
JSON dump/load with VIN scrub; CBS poll-module selection plan;
dtc-text generation from a user ISTA export shape once the maintainer
supplies one. Everything else above is SDP, car, or the maintainer.
