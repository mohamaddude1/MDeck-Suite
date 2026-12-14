# Changelog

## 2026-12-14 — Phase 11 integration: 9.3.3-rc1 (PC only)
- Canonical bundles **9.3.3-rc1 slim** (conditional default
  260-270, not 'clean') 8,907,389 B, 120 entries, sha256 `c48cc32e063f691724f767aa200c7aad8b9488d23f171e5d95c56215b3848e4e`; **full** (personal-only as a
  whole) 18,718,613 B, 215 entries, sha256 `aa5e7c58a87679bbae0634defba12c3860a9c6ba203bace879c8a4d5390055c7`. Supersede 9.3.2/9.3.1/9.3.0/9.2.1-rc1
  (evidence only in dist/, `dist/SUPERSEDED.txt`, installer
  refuses superseded installs; rollback with own bundle still
  allowed). Sidecars OK, builder verify 0 both, rebuild
  byte-identical both at integration.
- Phase 11: 3 improvement teams (logic capture/DA2E, UI day
  25/25 + states 38, framework signing Ed25519 verify-only /
  journal+XML hardening, bundles still UNSIGNED), 4 independent
  auditors (installer 0C/2H, licence, UI, logic 4H/9M), 3 fix
  teams (streaming-capped decompression, rollback quarantine
  preserve, identity/version pinning, GPL receiver + folder-exact
  attribution, slim surplus trim 128->120 entries; service-history
  ECU 0x63 + record bounds, bounded xDrive polls, fault-clear
  verified-only completion, allowlisted timed functions,
  parity 946->**1,016 vectors**; installer CLI-choice screens,
  dangerous defaults removed, mock/example labelling).
  Integration fixed design census at source (focus 106, not
  107; walkthrough regenerated).
- Tests: ci.sh **667 tests exit 0** (invariants + native 2,839 + workers **1,016 parity vectors** gcc/ASan+UBSan) + bundle/installer **99/99** (16+19+20+9+16+19) = **766**; UI checker **ALL CHECKS PASS** (HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36 night + 36/36 day, focus 25/25, state focus 99/99 +6 redirect +20 N/A = 125, state dims 38/38, grid/focus-pixel 50/50/font-floor/terminology/gallery/self-test).
- Percentages: candidate **11/11**, car-proven **0/11**, MDeck-native QNX **0/15**, overall judgement **60-70%** to car-proven v1 — unchanged band, not raised: Phase 11 removed PC-side audit blockers (installer streaming caps/rollback-preserve/identity pinning, licence attribution/slim surplus, logic Highs, UI truth) which reduces parked-session failure modes, but added no car proof and no native payload; cap remains 0/11, HealthOwlFS W20204I load unproven, SDP/native 0/15 UNVERIFIED, 273/twin-bank/MStrobe-gates-compiled-in missing, the maintainer decisions (parked session, extras/launcher, tune vendor, AirPlay, hero).
- Docs reconciled README/CHANGELOG/delivery-summary/roadmap/
  qa-triple-check (Phase 11 section)/user-guide/
  installable-routes; record `docs/phase11-integration.md`.
  Nothing on car/pushed/authors; NBT-AAD untouched.

## 2026-12-14 — Phase 10 FIX2 final integration: 9.3.1-rc1 (PC only)
- Canonical bundles bumped 9.3.0-rc1 -> **9.3.1-rc1** (version
  bumps with bytes; 9.3.0-rc1/9.2.1-rc1 kept in dist as evidence,
  do not install): slim conditional default 260-270 (not 'clean')
  8,900,824 B/128 entries sha256
  80bd11f3eb0af99b10e6b569856a16f11caca1f0ea1b2c7bbb19b2ec6fbef198;
  full personal-only as a whole 18,700,554 B/215 entries sha256
  043564efc2808f83a80ea995f8ade7f19295c161a75bceea6ceb4887844187cd.
  Sidecars `sha256sum -c` OK both, builder `verify` 0 problems
  both, rebuild byte-identical both (different PYTHONHASHSEED).
- FIX2 re-audit residuals integrated: installer format-1
  downgrade refused, sidecar auto-trust dry-run only (destructive
  needs pinned/confirmed hash), journal bundle+sha exact,
  validated-before-delete rollback, allowlists/caps; licence
  per-folder full texts, per-file upstream attribution,
  M-stripe preview/header art replaced, slim conditional;
  logic adapter parity vs canonical workers/native, re-read NRC
  unresolved, strobe confirm/session, stop-all, ungated OFF
  hand-backs (935 parity vectors, simulate_all 41 checks);
  UI relabelled 9.3.x slim/full, default 67.0 MB, runtime
  bundle-truth checker (screens 14/15/17 + gallery regenerated,
  screenshot-reviewed).
- Host RC unchanged **10.0.0-rc1** (35,759 B, sha256
  b88e2da5...70f1, chain_root cfd6a151...9f32, 65 files,
  UNSIGNED; rebuild re-verified at final integration).
- Tests: **ci.sh 613 exit 0 + bundle/installer 64 = 677**
  (test_bundle 16 + test_phase10_fix 19 + test_phase10_fix2 20 +
  test_phase10_fix2_licence 9); format-1 synthetic fixtures
  reconciled honestly (no test removed/weakened); UI checker
  **ALL CHECKS PASS**. Percentages: candidate **11/11**,
  car-proven **0/11**, MDeck-native QNX **0/15**, overall
  judgement **60-70%** (basis README/delivery-summary Phase 10
  truth: PC installer/licence/logic/scan/UI risks reduced;
  capped by 0/11 car proof, HealthOwlFS load unproven, SDP/
  native 0/15, 273/twin-bank/gated-Strobe missing, the maintainer
  decisions). Docs reconciled README/CHANGELOG/delivery-summary/
  roadmap/qa-triple-check/user-guide/installable-routes.
  Nothing on car/pushed/authors; NBT-AAD untouched.

## 2026-12-14 — Phase 10 integration final: ci green, docs reconciled (PC only)
- Integration of the three Phase 10 fix teams (framework/installer/
  licence, logic, UI/docs) + improvement teams. Canonical bundles
  9.3.0-rc1 slim 8,878,403 B/128 sha256 cbc796fb...9eda (clean
  default) + full 18,653,669 B/215 sha256 ec5a01d7...45d3
  (personal-only); sidecars verify, builder verify 0 problems,
  rebuild byte-identical both; exact-36 `units.prefs` seed present
  in both (asked set = 36-ECU registry). Supersedes 9.2.1-rc1.
- Host RC bundle bumped 9.0.0-rc1 -> **10.0.0-rc1** (35,759 B,
  sha256 b88e2da5...70f1, chain_root cfd6a151...9f32, 65 files,
  UNSIGNED): audit-D writeops-manifest change altered bundle bytes,
  version bumps with content, superseded versions refused by the
  pipeline. RC hash pin updated in tests/RELEASE-RC.
- Installer test/API mismatch fixed properly: phase-9 candidate
  test now loads `installable/installer.py` by path under a unique
  name (routes `build_bundle` pollutes top-level `installer`, whose
  install() requires gateway) — no API weakened, no test removed.
- Tests: **ci.sh 602 exit 0 + bundle/installer 35 = 637**; UI
  checker ALL PASS. Percentages: candidate 11/11, car-proven 0/11,
  MDeck-native QNX 0/15, overall judgement **60-70%** (was 55-65%;
  basis in README/delivery-summary Phase 10 truth).
- Docs reconciled: README, CHANGELOG, delivery-summary, roadmap,
  qa-triple-check Phase 10 section, user-guide rewritten to
  9.3.0-rc1 slim/full truth. Nothing on car/pushed/authors.

## 2026-12-14 — Phase 10 fix: 9.3.0-rc1 full (personal-only) + slim
- New bundles supersede 9.2.1-rc1: full 18,653,669 B/215 entries
  sha256 ec5a01d7...45d3 (personal-only as a whole), slim default
  8,878,403 B/128 entries sha256 cbc796fb...eda (clean, no
  MCodes/tune/AirPlay/GPL). Sidecars, verify 0, rebuild identical.
- Auditor A C1-C3/H1-H6 fixed: external sha256 required by CLI +
  manifest hash chain, rollback allowlisted against opened bundle
  + validated-before-delete + journal invalidation, app-row
  allowlist/payload presence, gateway/HU/symlink/resource caps.
- Auditor B: tune logos replaced text-only, MCodes/tune/AirPlay
  personal-only gated, AirPlay source mismatch disclosed, notices
  complete + per-folder MDECK-NOTICE + per-file attribution.
- Team1 units.prefs exact-36 + Strobe (parked only) + diagbridge
  inventory; Team2 previews + MTools ImageDBFile + USB picture.
- Tests: bundle+fix 35/35, phase10/qa9/improvement 39/39.
  Record docs/phase10-fix-framework.md. PC only, car 0/11 proven.

## 2026-12-14 — Phase 10 Team 3 framework: installer/bundle refinement (PC only)
- Dist bundle NOT replaced (9.2.1-rc1 19,428,697 B sha256
  19f3ed31...70a63 re-verified unchanged); coordinator integrates
  next version bump. Full candidate to /tmp 19,432,376 B verify
  clean; slim `--groups apps` bundle 9,407,285 B/104 entries
  (-51.6%; optional groups 10.0 MB compressed).
- Installer: staged rollout --only/--exclude (all 19 manifests
  autoStart=yes: load proof is iDrive restart, not first open),
  journal-first crash rollback + journal removal/backup reuse,
  selection-scoped hash loading (dry-run 1.11s->0.53s),
  verify-after-install, sorted diff with bytes/gateway/warnings,
  loopback/broadcast gateway + duplicate-holder + backup-collision
  refusals.
- HealthOwlFS load-risk: new elf_audit.py gate in builder verify();
  libHealthOwlFS.so 107 undef, zero novel framework symbols vs
  W20204I-proven payload (chmod + getpeername@libsocket.so.2 only;
  fsrender novel = libscreen + system). Load still unproven/
  early-beta; staged restart is proof. INSTALL.md accuracy fixes
  (connector ranges, Owl gateway "auto", autoStart staging, chmod).
- Tests: +14 framework/tests/test_phase10_framework.py, bundle
  11->14; ci.sh exit 0 (572 discover at run time incl. parallel
  teams), bundle 14/14. Record framework/PHASE10-FRAMEWORK.md.
  Nothing on car/pushed; QNX native order precise in
  docs/qnx-host-options.md (SDP still blocker, cost UNVERIFIED).

## 2026-12-14 — Phase 9 final: canonical installable 9.2.1-rc1 + independent QA (PC only)
- Canonical candidate `framework/installable-routes/dist/
  mdeck-suite-9.2.1-rc1.zip` 19,428,697 B, 181 entries, sha256
  19f3ed31...70a63, rebuild byte-identical. Default 260-270
  (CalgonDD carved payload + HealthOwlFS 264 + SportDeck/RoadJet),
  optional 271 AirPlay GPL+source, 272 tune x3, 274 MApps, extras
  105/112/118. Supersedes 9.2.0-rc1 and 9.1.x candidate (9.1.1-rc1
  builder only); never reuse superseded versions.
- Independent QA bugs found+fixed in BOTH installers (+8 regression
  tests): unlisted zip entries installed despite hash manifest,
  ../ escape, journal-traversal rollback arbitrary delete, 9.1
  missing foreign-connector refusal, 9.2 gateway 999.999.999.999
  accepted, backup-inside-Plugins allowed. Re-probe: all refuse;
  clean synthetic install/rollback byte-identical, foreign NBT-AAD
  byte-identical, tamper refused, --apply exit 2 everywhere.
- Emulator: 25+10 tap-through, 19 write frames, 11 writes,
  7 refusals, checker ALL PASS; write-flow contact sheet viewed.
- Fuzz new seeds 20261214-16: 90,000 worker cases, 0 gate
  violations (clear 3-send path is designed NRC21->session);
  writeops gate matrix 315, 0 bad.
- Tests ci.sh 541 + bundle 11 = 552 exit 0. Car-proven 0%,
  MDeck-native QNX 0%, candidate 11/11 default connectors.
  Missing: 273, twin-bank/36-registry/MDeck-UI in payload,
  MStrobe gates compiled in, HealthOwl load proof, tune vendor,
  AirPlay decision, SDP route. Nothing on car/pushed/authors.

## 2026-12-14 — Phase 9 Team 1: native write-capable workers (PC only)
- C99 workers for 260-269 + 272 (`framework/native/src/mdeck_workers.c`)
  + Python mirror (`framework/mdeck/workers.py`): twin-bank gauges,
  shift, warm-up, launch, 36-ECU scan plans, per-ECU fault clear,
  exhaust flap, MStrobe actuation + hand-back, accent/effects/restart,
  CBS reset + service history, SaveDiag, Sport/xDrive, tune interlocks.
- 862 parity vectors byte-identical gcc == clang == Python; gcc
  ASan+UBSan clean (clang sanitizer runtimes absent on box);
  +17 tests (`test_phase9_workers.py`), simulated-ECU sequences.
  Spec/citations/tiers: `docs/phase9-native-workers.md`.
  Built+mock-tested; installable still 0% (no QNX payload).

## 2026-12-13/14 — Build Phase 8 final: delivery summary + visual QA + hardening + independent QA (complete)
- Team 1: docs/delivery-summary.md — delivery summary for the maintainer
  (what works host-proven, what is NOT done, honest percentages
  with denominators, 7 decisions, Session 1 read-only plan,
  PASS-SCAN vs PASS-CLUSTER gates, gallery pointers, verification
  appendix). Phase 7 numbers unchanged (478 tests, RC 7.0.0-rc1
  33,447 B sha256 f56f150a... UNSIGNED, 25+10 screens).
- Independent QA (did not author Phase 8): triple-checked every
  delivery-summary claim against source docs + mechanical
  re-measure (ci.sh 478 OK exit 0, checker ALL PASS 259 lines,
  bundle rebuilt 33,447 B / f56f150a... / 64 entries verify OK,
  registry 36/17 KAFAS 0x5D, gallery 3800x2430, hero 1440x540
  md5 d18b1203...). Fixed drift: README verdict allocation
  (was sums-to-13 shorthand; now 10 core + 2 optional + 1
  conditional + 2 reserved = 15, default 11), roadmap Phase 4
  D=0 explicit, hero-round counting spelled out, delivery
  percentages denominator updated to Build Phases 1-8 (no
  installable-100% claim). docs/qa-triple-check.md Phase 8.
- Team 2 visual QA (design/QA-PHASE8-UI.md): 37 images viewed
  individually (25 screens + 10 states + hero + gallery); 2
  terminology defects fixed at source — 05 Settings AirPlay
  'Runs alongside' -> 'Receiver separate · status only', 12
  Service breadcrumb/rail 'Tools' -> 'Service'; checker hardened
  with negative self-test, checker ALL PASS (exact RESULT line in
  QA doc); hero v3 kept byte-identical md5 d18b1203... (likeness
  UNVERIFIED); gallery regenerated 3800x2430; all other renders
  byte-identical.
- Team 3 framework hardening (framework/QA-PHASE8-FRAMEWORK.md):
  0 bugs, 0 code changes, tests unchanged at 478; new-seed fuzz
  20270111+20270112 = 352,000 cases + extra-surface probe
  20270113 = 33,000, 0 bugs; bundle rebuild exact 7.0.0-rc1
  33,447 B sha256 f56f150a...885a53, 64 entries, UNSIGNED,
  tamper 4/4 refused; coverage identical mdeck 94.64% / grand
  94.20%; native parity 2,839 vectors gcc==clang; licence audit
  PASS. Stale-number defects it flagged (framework/README.md
  unlabelled Phase 4 counts + Phase 7 fuzz line, registry-JSON
  0x50 ambiguity in docs/f90-profile.md + docs/owldrive-addendum.md)
  fixed in this fold-in.
- Final fold-in QA: Build Phases 8/8 PC cycles complete;
  installable today still exact 0%, overall 45-55% judgement
  unchanged (basis: host/design half done, car/QNX half remains —
  Phase 8 added QA evidence, no car/QNX progress). Checker
  re-run ALL PASS; delivery-summary numbers (478, bundle hash,
  25+10 screens) re-confirmed.
- Nothing installed on car, nothing pushed, no authors contacted.
  Blockers/decisions unchanged: PASS-SCAN parked session, QNX SDP
  host, tune vendor, AirPlay GPL, RoadJet, hero likeness.

## 2026-12-13/14 — Build Phase 7 final: parked pack, UI polish, RC rehearsal
- Improvement: docs/parked-session-pack.md (484 lines, Session 1
  read-only: preconditions, minute plan, abort criteria, evidence
  bundle, 36-ECU appendix), docs/phase7-improvement.md gap
  disposition G1-G15/A1-A12/backlog 32 (none silent), DA2E
  Park-encoding conflict finding (CalgonDD vs OwlDrive rules differ;
  neither adopted, capture first), amendments to s63/flm01/
  parked-session/user-guide/backlog.
- UI: 12 inconsistencies fixed (km/h launch modes, no invented
  Updates version/channel/check, AirPlay notice-only never Ready,
  Road Jet entry name, Service tile, MStrobe title), checker ALL
  PASS incl. new terminology/gallery guards, delivery gallery
  design/gallery-contact-sheet.png (3800x2430) + GALLERY.md, hero
  v3 adopted (likeness UNVERIFIED, the maintainer judges).
- Framework: 478 tests (462 + 16), ci.sh exit 0, coverage at 478
  tests mdeck 94.64% / grand 94.20%, bundle 7.0.0-rc1 33,447 B
  sha256 f56f150a... reproducible (UNSIGNED), RC install/rollback/
  crash-recovery rehearsal from the packaged bundle, fuzz 352,000
  ad-hoc + 85,150 in-suite, 4 bug classes fixed, native parity
  2,839 vectors gcc==clang, QNX-PORT final blocker list.
- Independent QA: re-ran ci.sh (478 OK), checker (ALL PASS),
  bundle build-twice + tamper probes, native parity gcc/clang;
  fixed stale pre-RC version example in screen specs/contracts,
  DESIGN.md AirPlay wording, entry-count and parked-pack count
  wording; added checker doc-terminology guard. Verdict PASS
  (docs/qa-triple-check.md Phase 7). Roadmap phases renamed
  build vs car to end the numbering clash.
- Nothing installed on car, nothing pushed, no authors contacted.
  Blockers/decisions unchanged: PASS-SCAN parked session, QNX SDP
  host, tune vendor, AirPlay GPL, RoadJet, hero likeness.

## 2026-12-13/14 — Phase 6: continuation (babysit-spawned after stall)
- Improvement: deeper upstream archaeology with commit-hash evidence
  (BM3 NRC 0x72 move-on, low-speed gating regression, grouped-read
  refusal fallback, link-test wording, etc.), Phase 5 cycle-2 claim
  reconciliation, parked-session readiness gaps G1-G15 + ordered
  read-only-first checklist. docs/phase6-*.md.
- UI: 25-screen spec/binding/render audit, 17 inconsistencies fixed
  (scan-age on fault counts, unverified oil-ready removed, Use
  accent, Back locked declared disabled, render2 overwrite guard),
  checker hardened, night contrast 36/36, hero judgement pack
  (likeness UNVERIFIED pending the maintainer). design/QA-PHASE6-UI.md.
- Framework: +57 tests (462 total, ci.sh exit 0), simulated-ECU/
  installer/release adversarial hardening, native parity 2,839
  vectors gcc==clang==Python, ASan/UBSan clean, bundle 6.0.0
  byte-identical across processes (UNSIGNED). framework/QA-PHASE6-FRAMEWORK.md.
- Independent QA: re-ran ci.sh/discover/checker (462 OK, ALL PASS),
  verified bundle hash + audit headlines; 1 walkthrough-header
  defect found and fixed by coordinator. docs/qa-phase6-independent.md.
- Nothing installed on car, nothing pushed, no authors contacted.

## 2026-12-13 — Phase 5: bench/emulator readiness + build realism
- Team 1: 8 deterministic bench scenarios (healthy, recorded-pattern,
  faulting HU/CAN-box, silent KAFAS, twin-DME imbalance, gateway busy,
  NBT-AAD active, voltage sag) + PASS-SCAN verdict logic, parked-car
  minute-by-minute read-only session script with abort criteria, and
  all 4 Phase-4 guardrails implemented (voltage abort fail-closed,
  VIN masking/scrub, accent picture_guard revert, SaveDiag upstream
  3 MiB/100 MiB/1 KB/≤5 — correcting earlier 15 MB in 3 docs).
- Team 2: emulator-ready SCREEN-SPECS (25 screens, bindings, 5-state
  matrix, motion + night/day specs), focus maps mechanically checked
  25/25, 10 state screens rendered, hero-car judgement pack (v2
  stylized, not photo-exact; the maintainer judges). Checker ALL PASS.
- Team 3: QNX Makefile/CMake scaffolding mirroring upstream flags,
  portable C99 logic 1,552 vectors exact C/Python parity gcc+clang,
  installer-core (GUI-ready, --apply refused), reproducible release
  bundle (build-twice byte-identical, NOTICE from payload policy,
  GPL/PolyForm excluded), security pass 6 bug classes fixed.
- Independent QA: 17 adversarial tests, 9 bug classes found+fixed
  (VIN scrub leak, PASS-SCAN false pass, lease clock, release forgery,
  symlink roots, C truncation alias...). Final 364 tests, ci.sh exit 0.
- Nothing installed on car, nothing pushed, no authors contacted.

## 2026-12-13 — Phase 4: payload map, installer UX, E2E framework
- Team 1: docs/payload-map.md (15/15 connectors 260–274, staging
  A=0 B=12 C=1 AirPlay GPL-separate D=0 E=2, 255/255 cited paths
  mechanically verified, installer payloads static-cross-checked) +
  docs/user-guide.md draft with gates/unverified marked.
- Team 2: 7 Windows installer mocks 1280×800 (inventory, dry-run
  renumber, backup, progress, verify, rollback, W20204I gate refusal)
  + 5 HU first-run screens 1440×540, 3 render rounds, hero v2 kept.
  Checker: HU touch 18/18, installer 7/7, dims 26/26, contrast 32/32.
  QA flagged installer mock data vs allocation; fix round redraws
  from framework allocation (OwlDrive/NBT-AAD untouched, 274 reserved).
- Team 3: E2E installer demo CLI, payload staging policy (AirPlay
  notice-only, NBT-AAD excluded, policy tamper-evident), soak
  (50×36-ECU scans, lease contention), fuzz new seeds (~9k cases),
  framework/QNX-PORT.md turnkey port package. 293 tests, 95.6%.
- Independent QA: 21 adversarial tests, 9 bug classes found+fixed
  (crafted-journal foreign move, empty staging OK, DescFile comment
  smuggling, namespaced squatter, rollback symlink, AirPlay holes...).
- Nothing installed on car, nothing pushed, no authors contacted.

## 2026-12-13 — Phase 3: deep build cycles (3-hour direction)
- Team 1 improvement: framework/mdeck/f90logic.py — twin-DME bank
  balance (never merged, hysteresis/debounce, alert off by default),
  scan state machine (KAFAS 0x5D, gateway-busy, NBT-AAD HSFZ-only, no
  learned-skip), fault clear flow (per-ECU, single-send, mandatory
  re-read), MStrobe gate state machine (Park/speed-0 fail-closed,
  FLM01, per-output hand-back). 61 tests. S63 DID capture + FLM01
  channel-map protocols written, no invented values.
- Team 2 UI: hero car 7 rounds, 13 screens 1440x540, touch spec per
  screen, mechanical checker (targets in proven x180..1140, >=76px,
  overlap/gap detection with negative self-test) 13/13 PASS, contrast
  30/30 PASS. New launch/strobe/service/updates screens; 03/04/05/06/07
  re-gridded into touch zone.
- Team 3 framework: staging tree + hash verify, publish/journal/crash
  recovery/rollback on synthetic HU, foreign byte-identical proof,
  lease contention + FairLeaseQueue, HSFZ fault injection, touch model,
  ci.sh + COVERAGE.md. 41 tests.
- Independent QA: 40 adversarial tests, 10 bug classes found+fixed
  (fail-open gate clock, journal ../ escape, nested lease release,
  staging tamper, duplicate-reply poisoning...). Cycle 3: staging
  TOCTOU fixed, seeded fuzz (6k+ cases) 8 crashes fixed, key-row 36px
  decision pinned. Final: 251 tests OK, ci.sh exit 0, 94.4% coverage.
- Nothing installed on car, nothing pushed, no authors contacted.

## 2026-12-13 — Phase 2: MDeck Suite
- the maintainer named it **MDeck Suite**; three teams (improvement / simple modern
  UI / framework), touchscreen first-class, changelog/code archaeology
  first (reuse upstream, new code only for F90 gaps), triple-check rule:
  self-check, cross-build compare, independent QA.
- Improvement: v1 manifest 10 core entries, connector block 260–274
  (272 Tune conditional, 273 Updates reserved, 274 phase-2 launcher),
  corrected 36-ECU registry, touch audit (only OwlDrive FS touch proven
  upstream), S63 DID verification plan, ranked backlog.
- UI: 9 screens 1440×540 touch+controller, 9 render rounds, phase 1
  preserved; QA fixed focus-ring, touch-target and contrast claims.
- Framework: Python installer planner + lease + HSFZ scan engine +
  simulated ECUs; 94 host tests green; QA fixed HSFZ byte order, menu
  weight direction, installer trust/rollback holes, lease/input guards.
- Allocation reconciled to one table across manifest/code/fixtures/tests.
- Nothing installed on car, nothing pushed, no authors contacted.

## 2026-12-13 — Phase 1
- Commissioned by the maintainer: upgrade CalgonDD, nicer UI, merge iDriveDeck,
  tailor to his F90. OwlDrive added same evening as third input.
- Cloned + pinned CalgonDD v1.8.9 (`e1c34a20`), iDriveDeck (`9c947a55`),
  OwlDrive v2.34 (`13c2ecd0`). Licences audited: MIT cores, GPL-3 AirPlay
  isolated, PolyForm Noncommercial NBT-AAD/CarPlayDeck parts flagged.
- Merge design: v1 co-install bundle, one installer/design system,
  deduped app set; single launcher phase 2. Connector collisions
  243–248 binary-verified; installers refuse, never delete foreign apps.
- F90 profile spec incl. 36-ECU read-only full scan (KAFAS 0x5D
  correction), twin-DME rules, gateway gate.
- UI: 4 mock screens at 1440×540, iterated, director-reviewed.
- Installer zips static-inspected (not executed); iDriveDeck hash
  mismatch + corrupt arm64 entry flagged.
- Nothing installed on car, nothing pushed.
