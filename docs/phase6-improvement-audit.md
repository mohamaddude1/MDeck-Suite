# Phase 6 — Improvement audit: archaeology + Phase 5 cycle-2 reconciliation

2026-12-13 (Phase 6, Improvement team). Local only: nothing installed on
the car, nothing pushed, no authors contacted, no message to the maintainer.
README.md / CHANGELOG.md were **not** edited here — §3 gives the
coordinator exact corrections. design/ and framework/ code were
read-only for this team.

Method note (honesty): pinned-clone history was listed once
(`git log --oneline`, all three clones: CalgonDD 51 commits, iDriveDeck
63, OwlDrive 31 — matching v1-manifest §6 shallow depths). A security
check then flagged the clone content, so **no further git commands and
no code execution inside `repos/`** were used; every archaeology claim
below was verified by plain-text reading of the pinned source/changelog
files, and "not captured" was checked by grepping `docs/`,
`framework/*.md`, `design/*.md`, README and CHANGELOG for the item's
distinctive terms. Commit hashes are the evidence anchors from that one
log listing; diffs between commits were **not** re-derived, so
per-commit file attribution beyond what the pinned tree + changelog
shows is marked as subject-line evidence.

## 1. Archaeology: features / fixes / known bugs not yet captured in docs

"Not captured" = no hit in docs/framework/design markdown for the
distinctive term, verified 2026-12-13. Items already captured (lease
42861, action-ID collisions `fda27ae`/`706e8d3`, second-DME flap
`ecce3b2`, lazy packs `6cab6bd`, install-lock `d42c09e`/`56a647f`/
`0334ce7`, OwlDrive late-reply v2.28, touch v2.23, duplicate
`## v0.7.20` changelog heading) are **not** repeated here — see
framework/UPSTREAM-EVIDENCE.md and docs/audit.md:431.

### 1.1 CalgonDD (Custom-ID6-Apps, pin e1c34a2 = v1.8.9)

| Commit | Finding (verified in pinned tree) | Why MDeck cares |
|---|---|---|
| `edbbca2` BM3 issue 41 | Marker read refused with **NRC 0x72** now moves to next address / define path instead of stopping. Verified: `source/native/src/bm3_proto.c:124-125` — `0x72` in the move-on NRC set {11,12,13,31,72,7E,7F}, comment cites FEM car refusing first plain read. No "NRC 72" anywhere in MDeck docs. | Tune slot 272: a refusal is not proof of "no tune". MDeck scan logic treats refusal as fitted (adopted), but the tune-identification decision tree (manifest §5.7) has no NRC-0x72 branch. Add: marker-read NRC 0x72 = inconclusive, try next address, never "vendor absent". |
| `d19a9eb` v1.8.5 | Screens allow **16 fonts** (was 8) so MHybrid's full screen loads (issues 13/22). Verified: `source/native/src/dash_view.h:22` `DV_MAX_FONTS = 16`, comment "MHybrid has 10 (issue 13…; was 8)"; `:94` rejects `nfonts > DV_MAX_FONTS` with -27. | Any MDeck screen-pack format inherited from dash_view must budget ≥16 fonts or Gauges/Sport pages with many text styles silently fail to load (-27). SCREEN-SPECS has no font-count budget. Add to binding contracts / QNX port checklist. |
| `0a6a80f` MTools waitpid | iDrive process can reap MTools' children: `waitpid` returns ECHILD for a **live** screen program; MTools restarted it every 5 s and hid the full-screen page (issue #4). Verified: `source/native/mtools/include/mtools_spawn.h:50-52`, `source/native/mtools/tests/test_mtools_reap.c:2-3,36` (running-but-invisible counts as running; `kill(pid,0)` liveness). | Directly relevant to MDeck worker supervision + accent/picture tools (266): never treat ECHILD as "worker died". Framework lease/collector has no child-supervision model at all — add reap rule to QNX-PORT/worker spec before porting. |
| `e9a3055` MTools car picture | Car picture looked up in **iDrive's own picture list**; M3/M4/M2/X5 M/X6 M use base model's picture, odd file names, default-picture fallback, separate message per not-found case (subject-line evidence; README car-picture section `README.md:389-428` documents the 378×243 PNG flow but not the list lookup). | Hero-car / My Vehicle picture (266 + launcher 274): on the F90 the picture identity is list-driven, not filename-driven. Parked session should record which picture entry the F90 resolves to before any picture/accent work. |
| `6681f85` + `d76d64d` MStrobe | BDC cars switch **flap and LED high beam together** (issue 20); every pattern/test now logs how it ended (played / no lamp / refused / stopped). Subject-line evidence; no "flap and LED" / end-reason log in MDeck docs. | MStrobe 265 FLM01/BDC spec (f90-profile §5) models per-output hand-back but not coupled outputs on BDC cars, and has no end-reason log requirement. FLM01 test protocol recording sheet should add end-reason per channel. |
| `fa2c063` v1.8.6 / `abcf4e7` v1.8.7 | MService **service reset** shipped upstream; MStrobe patterns page + own buttons; diesel MBoost/MTemps; AirPlay **sound delay** fix (~0.8 s behind, README:342-344). | Backlog 1.1-5 treats service-history write as future work — upstream already ships a reset; MDeck read-first stance should cite it explicitly as the thing being deferred, with its exact-bytes/restore evidence still UNVERIFIED on F90. AirPlay 271 expectations: sound can lag picture; user guide silent. |
| `b7fedb1` SaveDiag review | Snapshot limits computed **without wc/sort/df -k** (HU busybox gaps), trace sink is not a busy app, never runs at boot, nothing written next to a cut-off check. Subject-line evidence; guardrails.py adopted the numbers (3 MiB/100 MiB/1 KB/≤5) but not the tool-availability constraint. | QNX worker port: do not assume coreutils on HU. Add to QNX-PORT remainder list. |
| `880039f` v1.7.2 | MStrobe moved off **NBT Tools' connector** upstream (230 avoided in MDeck allocation comment, installer.py:36, but the upstream move itself is uncited). | Corroborates 230 avoidance; cite in manifest §2 so 230 stays reserved-by-evidence, not folklore. |

### 1.2 iDriveDeck (pin 9c947a5, post-v0.7.20 main)

| Commit | Finding (verified) | Why MDeck cares |
|---|---|---|
| `ca24fbb` 2026-11-27 | "Fix **low-speed app gating** and reported diagnostic regressions" (subject-line; CHANGELOG v0.7.20 first block: BEAMer/Road Jet 8 km/h cutoff, pause/stop if speed exceeds **or reading is lost**). Docs capture 8 km/h but not the lost-reading = stop rule as a general gate, nor that low-speed gating itself regressed once. | MStrobe/Launch/RoadJet gates: speed-unknown must fail closed exactly like speed-high. f90logic gate spec should state it; bench has no speed-lost scenario. |
| `ce31e12` v0.7.20 (CHANGELOG:3-8) | **WarmDeck counts diagnostic-reply wait against sample freshness**; BM3/exhaust worker use captured **S55 fallback requests after a matching format rejection**; MOST DSI client kept alive until stop returns (last item captured in UPSTREAM-EVIDENCE). No "format rejection" / freshness-wait in MDeck docs. | Gauges/Warmup stale logic: freshness clock starts at request, not reply — binding contracts' stale limits (e.g. boost 3.0 s) must define this or values look live longer than they are. S55 fallback is a tune/flap identification hazard: format rejection ≠ absent. |
| `6dee263` v0.7.19 (CHANGELOG:20-27) | **GS7D36SG transmission-temperature source** added to BoostDeck/WarmDeck; LaunchDeck record reads fixed after I/O errors; BoostDeck telemetry parsing fixed across **numeric locales**; installer/Trio accept explicitly-addressed on-link ENET peers at subnet edge. None captured (no GS7D36SG / on-link / subnet in docs). | Warmup 262 trans-temp on F90 (ZF 8HP) is a different gearbox — do not inherit GS7D36SG source; DID capture must include trans temp candidate. Locale parsing: installer-core JSON/number handling should be locale-proof by test. ENET edge: parked-session external-tool connection failure may be addressing, not car fault — add to abort/troubleshooting. |
| `07b9f7e` + `0bb0b0e` | Firmware profiles + **persisted gauge preferences**; LaunchDeck dedicated UDP telemetry port so its menu coexists with BoostDeck (CHANGELOG rc7). Port number not in MDeck docs. | Settings persistence (screen 05) and any telemetry broadcast need a port registry alongside lease 42861 / diagbridge 42880-81 to avoid collisions with resident apps. |
| `3968f15` split-node HU | Capture/docs support **split-node head units**; installer reads firmware from **Jacinto first** on split-node units (CHANGELOG v0.7.6). No "split-node"/"Jacinto" in MDeck docs. | F90 HU topology is assumed single-node; profile assertion (§1.2) should record how that was/will be proven, because firmware-train reading path differs. UNVERIFIED for this car. |
| `76d7ea0`/`85b168c`/`06de632` | Static framework checks + shareable **fingerprint / ABI export comparison across ten firmware builds**. audit.md mentions fingerprint once; the ten-build export-diff method is not in QNX-PORT. | QNX port gate: when SDP host exists, export-diff against W20204I/V20153I pair is the ABI proof, not just "it linked". Add to port checklist. |
| CHANGELOG rc2/rc4 (pre-pin history) | **Low-oil-pressure alert narrowed to 5–25 psi**, saved thresholds >25 load as 25; BoostDeck saved unit combos + coolant/oil-temp/low-oil alerts with soft chime; choice lists close after selection showing saved value. No low-oil in MDeck docs. | Gauges 260 alert design: clamp migrated thresholds, never honour an out-of-range saved value. S63 oil-pressure DID itself remains UNVERIFIED. |

### 1.3 OwlDrive (pin 13c2ecd = v2.34)

| Commit | Finding (verified in CHANGELOG.md of clone) | Why MDeck cares |
|---|---|---|
| `13c2ecd` v2.34 | Track Owl menu page = instrument tapes; **moving numbers use a head-unit function never used before — emulator-proven, real HU unproven**; cold/hot window colours (oil 70–125 °C, coolant 70–115, gearbox 60–110, rev red >6500); frame colour remembered, gauge choice reset. CHANGELOG:10-24. Docs mention tapes once (owldrive-addendum) but not the unproven-HU-function warning. | Do not adopt tape rendering for Gauges/Sport until parked proof; emulator pass ≠ HU pass (same lesson as ≥76 px targets). Temperature bands are MG1-car values — not S63 facts. |
| `247db98`/`05de4a2` v2.33 | Installer **cable-free link test reported failure on working cars** (tried to exec a non-executable file); fix reads link log first, temp copy second, else "not tested" — never claims link down. Random temp filename per run. CHANGELOG:26-35. No "link test"/"Permission denied" in MDeck docs. | Installer-core gate screen + parked Block 1: a failed probe must distinguish "not tested" from "car/link faulty". Directly shapes PASS-SCAN FAIL wording. |
| `187ae06` v2.30 | Live page blanked for seconds: 4 s no-success dropped a still-answering link. Fix: keep link while it answers; reconnect only on 4 s total silence or 20 s no successful read. CHANGELOG:52-58. | Collector step-aside/reconnect policy: MDeck has lease discipline but no link-retention rule. Bench has no short-silence scenario. |
| `8186260` v2.21 | **Grouped reads**: several values in one request (22 with ≤7 DIDs / 01 with ≤6 PIDs), 2–3 requests/round vs 6–9; first round and every round after a refusal use single requests. Verified: `src/hsfz_core.h:80`, `src/engine_data.c:31`, `src/sport_data.c:18,85`. No "grouped" in MDeck docs. | Gauges/live-data polling budget + DID capture: grouped 22 is how upstream gets refresh rate, but MDeck scan allowlist only allows single ident DIDs — a grouped-read policy (and refusal fallback) is a missing design decision, and grouped replies complicate per-DID length traps (4300). |
| `e5870b5` v2.19 → `f02ad24` v2.27 | Failed-twice request skipped 30 s, later blank-value retry 1.5 s (captured in UPSTREAM-EVIDENCE as collector discipline) — but the **interaction with no-learned-skip scan rule** is not written down: skip applies to live values, never to ECU presence. | State explicitly in scan spec so a future porter doesn't apply 30 s skip to fault reads (KAFAS lesson). |
| `90b6bd3` v2.18 / `078475a` | Link opened once ~12 s after iDrive start and stays open; apps attach. Probe page shows per-request time. Peak marks dimmed while value not live. No "12 seconds"/"dimmed peak" in docs. | First-run/onboarding timing (screens 21–25) and stale rendering: dim peaks with stale values, don't leave a live-looking peak. |
| v2.10–2.15 (CHANGELOG:151-158) | Gearbox temp **ignores empty answers (-40 °C)**; oil temp/pressure plain values; g-meter from engine unit not derived from road speed; FS apps open on page entry not menu preview. No "-40" in MDeck docs. | DID decode sanity: sentinel/empty replies must render `--`, never a plausible-looking -40. Add sentinel table to DID-capture validator expectations. |

## 2. Phase 5 cycle-2 code that landed (verified by reading)

Cycle 2 is real in code, mostly undocumented in top-level docs:

- **Team 1**: `framework/mdeck/rehearsal.py` (934 lines) — 22-step
  tabletop, 8 deviation cases, DID-capture dry-run validator
  (84 records = 2 banks × 2 states × 21 DIDs + DA2E P/R/N/D),
  scenario fuzz 250 cases. Documented in docs/bench-scenarios.md:120+
  and docs/parked-session.md:190+ appendix. Tests:
  `test_phase5_cycle2_bench.py` = 24.
- **Team 3**: native guardrails C port (`mdeck_logic.h:123` cycle-2
  section: dad6/volt/vin/savediag/accent) + **1,232 extra parity
  vectors** (vectors.txt:1557 header; total data lines 2,784 =
  1,552 + 1,232, per-kind counts asserted in
  `test_phase5_native.py:294-307`); installer-core
  `SCREEN_CONTRACTS`/`SCREEN_GAPS` + nocar/error screens
  (`installer_core/core.py:13,73,160`); release **hash-chain manifest
  format 2, unsigned** (`release_core/bundle.py:15-23,119,365`,
  format-1 refused); lease NaN-clock ticket fix (`lease.py:177`);
  journal exact-shape + partial-write fix (`installer.py:994,1021`).
  Tests: `test_phase5_cycle2.py` = 17.
- **Team 2**: design/BINDING-CONTRACTS.md (388 lines, 6 GAP contracts),
  design/EMULATOR-WALKTHROUGH.md (521 lines, 107 taps),
  SCREEN-SPECS.md now **809 lines** with state-focus 99/99
  (+6 redirect, 20 N/A = 125 cells; `design/src/check_ui.py:113-115`
  census, `:138` validator).

Test arithmetic: 364 (Phase 5 cycle 1 + QA) + 24 + 17 = **405**
discoverable tests. Count-only discover run this phase: 405 total,
per-file counts in docs/qa-phase6-improvement.md. Tests were **not**
executed this phase (task limit: discover count only), so "405 green"
is UNVERIFIED by this team — coordinator/QA must run ci.sh.

## 3. Claim corrections for the coordinator (exact)

Wrong / stale / unverifiable, with evidence. Historical phase entries
(Phase 3/4 numbers in CHANGELOG/roadmap) are correct as history and
should not be rewritten; only current-state claims below need fixing.

1. **README.md:61-62** "364 tests green (293 + 24 + 30 + 17)" — stale.
   Correct to 405 = 364 + 24 cycle-2 bench/rehearsal + 17 cycle-2
   framework, **after** a ci.sh run confirms green (this team counted
   only). Same fix: **CHANGELOG.md:22** "Final 364 tests" needs a
   cycle-2 entry, not an edit of the cycle-1 line; **docs/roadmap.md:52**
   "364 tests green" likewise.
2. **README.md:51** "293 host tests (`./ci.sh`, 95.6% line coverage)" —
   Phase-4 numbers presented as current framework description. Correct
   to 405 tests; coverage 96.1% was measured at 347 tests
   (framework/PHASE5-FRAMEWORK.md:75) and is **stale for 405** —
   either re-measure or label "96.1% at 347 tests (Phase 5 cycle 1)".
   Same labelling needed README.md:63.
3. **README.md:67, CHANGELOG.md:16, docs/roadmap.md:51,
   framework/PHASE5-FRAMEWORK.md:27, framework/native/README.md:19**
   "1,552 vectors" — stale since cycle 2. Correct: **2,784 vectors**
   (1,552 cycle-1 + 1,232 guardrails; kinds dad6 306 / volt 158 /
   volt_cfg 98 / volt_reset 5 / vinmask 282 / vinscrub 97 /
   vinmatch 28 / savediag 101 / accent_* 157). native/README layout
   section also omits guardrails from the C logic description.
4. **README.md:47** design line — incomplete, not wrong: add
   SCREEN-SPECS (809 lines), BINDING-CONTRACTS, EMULATOR-WALKTHROUGH
   (107 taps), state focus 99/99, 10 state renders. Checker counts
   quoted (18/18, 7/7, 26/26, 32/32) omit focus 25/25 + day 32/32 +
   state dims 10/10 + state focus 99/99.
5. **docs/qa-triple-check.md:292,357** "SCREEN-SPECS 787 lines,
   regeneration byte-identical" — superseded by cycle 2 (809 lines).
   Mark as cycle-1 QA record; cycle-2 regeneration idempotence is
   UNVERIFIED until QA re-runs the generator.
6. **design/QA-UI.md:842** final RESULT line omits state-focus —
   checker now validates 125 state cells (check_ui.py:138) but the
   verbatim QA output predates it. Design team to append cycle-2
   checker output; until then "state focus 99/99" (SCREEN-SPECS.md:7)
   rests on code reading, not a recorded checker run in QA-UI.
7. **framework/TEST-RESULTS.md** ends at Phase 4 (293 tests,
   :143-198); **framework/COVERAGE.md:1,14** is Phase 4 (95.6%);
   **framework/README.md:181-182** "293 tests OK … 95.6%" current-state
   wording. All three need Phase 5 + cycle-2 sections or explicit
   "as of Phase 4" labels. PHASE5-FRAMEWORK.md counts section (:70-78)
   likewise predates cycle 2 (347 tests, installer_core 83.5% /
   release_core 89.3% pre-final-test; QA measured 92.8%/89.3% at 347 —
   qa-triple-check Phase 5 table).
8. **framework/installer-core/README.md, framework/release/README.md**
   — no mention of SCREEN_CONTRACTS/SCREEN_GAPS/nocar/error screens
   or hash-chain format 2 / unsigned-authenticity limit. Release
   README still describes only sha256 manifest; bundle.py:119,168
   require out-of-band bundle/chain_root comparison — that limit must
   reach README/user-guide before anyone trusts a bundle.
9. **docs/bench-scenarios.md:111** "corrects the 15 MB in
   manifest/payload-map/user-guide" — those three spots already read
   3 MiB (qa-triple-check Phase 5 SaveDiag row); wording should be
   "corrected the earlier 15 MB". Remaining "15 MB" mentions are
   historical/corrective and fine.
10. **docs/parked-session.md Block 3** "Verdict against §6.3 exactly
    (bench `evaluate_pass_scan_3` is the rehearsed logic)" — overstates:
    bench.py:45-47 itself says gate-answer sub-check only; ident
    consistency, external-baseline DTC match, lease evidence are not
    in the function. QA already flagged this; parked script still
    says "exactly". Coordinator/Team 1 wording fix.
11. **README.md:15** "~11–13-entry app set (vs ~25 whole-suite)" —
    manifest §3 is exact: 10 core + 2 optional + 1 conditional = 13
    max, 273/274 reserved. "~11–13" is unverifiable as written;
    replace with manifest numbers.
12. **Unverifiable as stated** (no evidence in tree, keep labelled):
    ci.sh exit 0 at 405 tests; coverage at 405; SCREEN-SPECS/
    walkthrough regeneration idempotence at cycle-2 sizes; native
    gcc+clang parity at 2,784 vectors (test asserts it, not run this
    phase); hero likeness; every on-car claim (see §5).

## 4. Bench / parked readiness gaps (summary)

Full gap list + ordered checklist: docs/phase6-parked-readiness.md.
Headlines: no HU-side probe tool exists (Block 3 is a script, not
code); voltage guard cannot read DA D6 through the scan allowlist;
no evidence-bundle validator; PASS-SCAN comparator (ident/baseline/
lease) unimplemented; installer inventory vs real car unimplemented
(fixtures only); bench lacks speed-lost, short-silence, grouped-read
refusal, link-test-false-failure and child-reap scenarios.

## 5. UNVERIFIED (unchanged, never rounded up)

On-car everything: PASS-SCAN full §6.3, PASS-CLUSTER, touch/focus/
swipe on W20204I incl. ≥76 px vs 36 px key row and OwlDrive tape
function, lease wire behaviour (UDP nudge untestable in sandbox),
voltage thresholds 12.4/12.7 V, accent probation, SaveDiag on HU
filesystem, S63 DID scalings (4205/586F corroborated only), DA2E Park
encoding, FLM01 channel→lamp map, hero-car likeness (the maintainer judges),
QNX compile/link/ABI + DescFile schema (no licensed SDP 6.5 / BMW
framework libs), GUI itself, signed updates / tune vendor / AirPlay
GPL decisions, split-node HU topology of this car, history beyond
shallow-clone depth (51/63/31 commits).
