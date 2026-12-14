# Phase 12 Fix Team 3 — F90 logic/writeops (2026-12-14)

PC/mock only. Nothing to the car. Full write-capable feature set
kept; hand-back/restore never gated. Where upstream evidence is
absent: fail closed or label UNVERIFIED; no invented values/bytes.

**Tiers unchanged:** installable candidate 11/11 (260–270);
car-proven as renumbered set **0/11**; MDeck-native QNX payload
**0/15**; connector 273 absent; bundles unsigned. No host fix
here adds car proof.

**NBT-AAD (the maintainer clarification 06:48 CST):** NBT-AAD via NBTApps is
foreign, detection-only. MDeck never installs/updates/removes/
renumbers it. HSFZ-only diagnostics when detected, no second
Android Auto path, no HUD/cluster sender conflict. Confirmed in
`f90logic.py`, `scan.py`, `collector.py`, `writeops.py` (manifest
exclusion), `native/include/mdeck_workers.h`, native README, and
`tests/test_phase12_fix3_f90.py::test_nbt_aad_detection_only`
(collector busy/no-contention, hand-back still runs). No wording
in scope implies MDeck manages Android Auto. Installer already
carried equivalent wording; not touched (Fix Team 1 owns it).

## Highs

- **H1 Service history:** standalone erase/add refused
  (`history_plan` → UNRESOLVED after validation/gate/preview).
  New `workers.HistoryChange` sequence: exact copy blob →
  marker `{copy,expect,add}` → lease+foreground evidence →
  erase only if current non-empty → re-add target records to HU
  0x63 one step at a time, each requiring `71 01 A0 80/81` reply
  parse **and** history file exactly the expected intermediate
  blob; delete is mine-only (`history_mine_flags`); restore
  keeps non-mine current entries missing from copy; failure
  restores old (hand-back-labelled steps) or terminal
  `needs-restore` with marker retained. Validator: real calendar
  dates (Feb 31 refused), dealer printable with nothing after
  first NUL, new-entry codes known-only {1,4,11,16} and
  non-duplicate (existing unknown codes remain
  readable/restorable). Caps: file 4096, entries 64.
- **H2 TuneSlot:** arbitrary twin bytes are placeholder-only.
  Sendable requires vendor evidence bound by profile SHA-256
  digest **plus** twin read-backs (both 0x12/0x13 = current
  slot): BM3 marker (255 B, `BM3_`/`#DSTBM3_`/`BM3_R`) + exactly
  one ROM row; MGFlasher generation profile exact
  `MGF73 GEN1/GEN2\n` + echo reply (not 0x9696/0x6969). MHD
  identification evidence absent → UNVERIFIED, never sendable.
  Upstream BM3/MGF address single DME 0x12; twin send stays
  UNVERIFIED without twin read-back proof. Restore-after-third-
  slot fixed (current 1 → set 2 → read-back 3 → restore to 1
  offered); re-identify while pending refused; named confirm
  `tune:<slot>`. Synthetic evidence in tests/simulate is mock
  only — on-car runner must supply captured marker/echo/
  read-backs.
- **H3 CBS:** caller-asserted version/before-state refused
  (`cbs_reset_request` → None; legacy `request`/`verify`
  refuse). New `workers.CbsSequence`: F150 family/version
  derived per module (cluster 0x60, engine 0x12, DSC 0x29, in
  upstream order) with source-ECU binding (cluster reply
  labelled DME proves nothing), F90 families pinned CBS6
  (KOMB_G11/DME8FF_R/DSC_G11; version 5 unrepresentable on this
  car → fail closed, so DSC-v5 `22 F101` pre-read cannot arise),
  `22 10 01` list per module, owner must list item, poll module
  = owner else cluster fallback, all modules' replies saved
  (exact save-blob evidence), named confirm `cbs-reset:<item>`,
  reset sent once to owner (oil/NOx twin mirroring UNVERIFIED),
  bounded poll (10 × 1000 ms), refusal reason `22 10 02` at
  cluster, cluster re-list before terminal state. Ragged list
  tail ignored (upstream); `cbs_reset_took` offered-items only.

## Mediums

- **M1 Twin-bank delta:** gauge difference, not absolute-boost
  difference; ambient missing both → delta unknown.
  `channel_imbalance` reports lower/higher bank, not "weaker".
- **M2 Scaling:** 4205 valid raw 2560–57600 (20–450 kPa);
  586F unsigned raw/1000 bar, valid 0–20000, 0xFFFF sentinel
  UNKNOWN; low-pressure signedness UNVERIFIED.
- **M3 Flap:** 0x13 conditional on parsed 0x12 positive/final
  NRC (`flap_reply_class`, `release_condition`); no-answer →
  no second-bank send. Reply-driven adapter
  (`probe_reply`/`ack_reply`/`handback_reply`); boolean `ack`
  refused. Hand-back identifier chains reply-conditional,
  never gated. Vacuum code 4 = MDeck label for upstream
  separate path, UNVERIFIED on S63.
- **M4 xDrive:** stateful restore supersedes pending (target
  AWD, write only, read-back on reply, judged vs AWD);
  same-target verify gated (cannot wedge); A155 split and
  DSC_G11 mechanism UNVERIFIED.
- **M5 Clear:** snapshot/re-read must be reply-parsed
  (`59 02 <mask>`, strict, duplicates refused); caller lists
  never verify or resolve unresolved.
- **M6 Strobe:** brake 0x0C+extension 0x0D pair-only; hazards
  capped 160 ticks (~1600 ms renew); door-handle 0x19
  UNVERIFIED; canonical STOP = adapter STOP = 23 actions;
  FLM OFF = routine stop (whole-side PWM 0 not routine stop,
  prior-level restore UNVERIFIED); held intermediate values
  UNVERIFIED linearity; `lamp_allowed` deviation documented.
- **M7 Launch:** upstream splits (48280; 0–100 km/h 50000;
  modes 6/7 no longer invented), integer-kph quantization,
  refine_start, one-step start+finish aborts, drop-to-zero and
  lift (peak−4) abort, per-mode bests, mid-run `set_mode`
  refused (UNRESOLVED), invalid mode refused.
- **M8 Interlocks:** named confirms (`flap:open`, `xdrive:0`,
  `tune:2`, `launch:arm`, `accent:<name>`, `cbs-reset:<item>`,
  `history:write/delete/restore`); bare boolean refused except
  strobe start (legacy True or `strobe:start`, documented).
  `run_sequence` requires lease+foreground+gate binding for
  actuation, re-checks gate per step, refuses conditional/
  placeholder, index-aligned replies, hand-back always runs
  and never masks primary error. `collector.run_write` binds
  lease/foreground/NBT-AAD-busy/gate; hand-back on busy/
  step-aside/exception. VehicleGate records witness provenance;
  DA2E Park refused unless calibrated. Speed/ignition/engine
  witness DIDs remain UNVERIFIED.
- **M9 Parity:** workers 1,111 → **1,189 total / 905 unique**,
  52 kinds; logic **2,839 total / 2,663 unique**. Exact-count
  asserts (no `>=800`). Duplicates remain (inherited); unique
  counts reported honestly.
- **M10 Native C:** fixed-width `int64_t`/`uint32_t` (no
  `long`), NULL guards, `plan_add` truncation/oversize →
  `MW_INVALID` (never silent OK), `MW_MAX_ACTIONS=32`.
  Declared/defined/harness-exercised `mw_*`: **51/51/51**.
- **M11 Manifest/readiness:** `FEATURES` 15 entries, connectors
  260–269 + 272 + 273; format 2, phase 12; 273 tier
  "ABSENT … bundles unsigned, anti-downgrade unwired". Native
  README: 1,189 vectors, missing QNX pieces listed (HSFZ
  transport/lease client, RHMI plugin, DescFiles, worker mains,
  witness acquisition, history/CBS sequence C ports, accent
  file worker, UI/launcher, signing/update, staging);
  `MSTROBE_GATES=1` macro not referenced by MDeck C source.

## Lows

- **L1 Scan labels:** presence-proven (3E positive) then
  timeout/NRC 0x25/0x78 → `unresolved`, never `no-answer`;
  3E NRC 0x25 → `no-answer`, 0x78 → `unresolved`.
- **L2 LaunchArm/Accent:** `speed_kmh=False` refused; settings
  schema validated; accent restore no-op when nothing applied;
  effect plan labelled abstract/ungated upstream behaviour.
- **L3 Runner:** structured index-aligned results (M8).
- **L4 SaveDiag:** existing > 64 refused (host sanity bound);
  subtraction-form budget check.
- **L5 Docs drift:** in-scope docs updated; out-of-scope
  integration follow-ups below.

## Native sequence gap (honest)

Python `HistoryChange`/`CbsSequence` are canonical. Native C
ports the validators/family check and fail-closes standalone
plans (UNRESOLVED, no action); the full file/marker and poll
sequences are **not** ported to C. Native QNX remains 0/15.

## Verification (exact)

- New: `tests.test_phase12_fix3_f90` — **22 tests OK**.
- Combined relevant: fix3 + phase11-fix2 + phase9-workers +
  f90logic + phase10-logic + phase10-fix2 + invariants +
  phase12-improvement — **183 tests OK**.
- Also OK: phase5-native (6), phase9-framework/qa3/qa4/
  invariants (80, 1 error below), scan-lease/phase3-lease/
  phase10+11-improvement (89).
- `writeops.simulate_all()` — ok, **48 checks**.
- `make -C framework/native test` — logic 2,839 lines, workers
  1,189 lines.
- gcc ASan/UBSan: workers (`make test-asan`) and logic clean.
- clang parity: workers + logic byte-identical to gcc output.
  Clang ASan/UBSan runtimes absent on this box (not run).
- Python↔C workers parity: 1,189 lines, 0 diffs.

**Known failure outside scope:** `test_phase9_framework.
Pipeline.test_pipeline_full` — release pipeline check
(`framework/release/`, Fix Team 1) expects every feature tier
"built+mock-tested"; honest 273 ABSENT tier breaks it.
Integration must update that check to exclude 273/absent
features. Not touched here per scope.

## Bundle coordination

Changed inputs that enter a bundle if rebuilt:
`framework/mdeck/{workers,f90logic,scan,writeops,collector,
guardrails}.py`, `framework/native/{include,src,tests,README}`,
`framework/tests/*`. **No bundle rebuilt by this team; installer/
bundle builder untouched.** Fix Team 1/integration must rebuild
and **bump version** (never reuse) before these changes ship.
`simulate_all` check count 41 → 48 affects pipeline
`write_checks` expectation (test updated; release code is
Fix Team 1's).

## Remaining UNVERIFIED / car-gated

Twin CBS oil mirroring, twin tune send, flap vacuum path,
586F signedness, A155 split, DSC_G11 xDrive mechanism, FLM
prior-level restore, held-value linearity, door-handle 0x19,
speed/ignition/engine witness DIDs, all car proof (0/11,
0/15). History lease/foreground evidence is a boolean token in
the canonical sequence; collector binds real lease/foreground
for diagnostic steps, file worker still missing.
