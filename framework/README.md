# MDeck Suite — framework (Team 3)

Host-side framework skeleton for the maintainer's merged NBT EVO iDrive 6 suite
(2019 F90 pre-LCI, `NBTevo_W20204I`, 1440×540, twin DME, 36 ECUs,
NBT-AAD v1.9.131 coexistence). **Nothing here connects to a car.**
Dry-run only; `--apply` is refused in code.

## Language/toolchain choice
This box has **no Go at all** (`go: command not found`; upstream
installers need Go 1.27.3 per both `go.mod`s), Python 3.12.3, Node
24.22.1, gcc 13.3. Chosen: **Python 3 stdlib only** — zero dependencies,
runs anywhere, and the logic (inventory/plan/lease/scan/input) ports
mechanically to Go (installer) and C (QNX workers) later. No pip, no
network, no Windows exe execution (static inspection only, phase 1).

## Build / run / test
```sh
cd ~/workspace/id6-f90-suite/framework
python3 -m compileall -q mdeck tests          # "build" = byte-compile check
python3 -m unittest discover -s tests -v      # see TEST-RESULTS.md
./ci.sh                                       # compileall+invariants+tests
./run_tests.sh                                # same, one command
python3 -m mdeck.cli allocation
python3 -m mdeck.cli plan --inventory fixtures/both-collisions.json --with-airplay
python3 -m mdeck.cli plan --inventory fixtures/manifests --json
python3 -m mdeck.cli scan-sim                 # 36-ECU scan vs simulated gateway
python3 -m mdeck.cli scan-sim --mode single --address 0x5D --ident
python3 -m mdeck.cli stage --inventory fixtures/both-collisions.json \
    --staging /tmp/mdeck-staging --with-airplay   # local synthetic only
python3 -m mdeck.cli verify-staging --staging /tmp/mdeck-staging
python3 -m mdeck.cli demo --workdir /tmp/mdeck-demo   # guided E2E, synthetic HU
python3 -m mdeck.cli payload-policy               # licence policy 260-273
python3 -m mdeck.cli soak                         # 50 scans + lease contention
```

## Layout
- `mdeck/installer.py` — inventory-first planner: manifest/JSON parsing,
  classification (mdeck/legacy/foreign), connector renumbering 260–273,
  dry-run diff, backup/rollback plan, local-fixture transaction rehearsal,
  W20204I/V20153I profile gate, NBT-AAD + touch-coding warnings,
  never-touch-foreign enforced by assertion + refusal semantics.
- `mdeck/lease.py` — 127.0.0.1:42861 gateway lease (adopted wire protocol).
- `mdeck/collector.py` — shared collector: foreground-only, busy-report,
  step-aside, HSFZ-only.
- `mdeck/scan.py` — HSFZ transport + sequential scan engine, exact
  read-only allowlist (`3E 00`, `19 02 {0C,FF,AF}`,
  `22 {F187,F18C,F101,F197}`), retry-once, `0x78` waits (no resend).
- `mdeck/registry.py` — 36-ECU F90 registry, KAFAS corrected to 0x5D.
- `mdeck/sim.py` — simulated ECUs + real-TCP HSFZ mock gateway
  (OwlDrive harness pattern, F90 fixtures incl. BDC `804415`/HU `B7F8E5`).
- `mdeck/input.py` — touch + controller co-equal key-row model
  (+ phase-3 swipe classification thresholds/dead zones).
- Phase 3 staging (in `installer.py`): manifest-driven staging tree
  builder, sha256 staging manifest + tamper detection, journalled
  publish/rollback/crash-recovery rehearsal on a synthetic filesystem,
  foreign byte-identical proof (`snapshot_tree`). `ci.sh`, `COVERAGE.md`.
- `mdeck/demo.py` — guided E2E installer rehearsal on a synthetic HU.
- `mdeck/payload.py` — per-connector payload licence policy (phase 4).
- `mdeck/soak.py` — scan/lease/fair-queue soak harness (sim only).
- `fixtures/` — six synthetic head-unit inventories + manifest-dir fixture.
- `UPSTREAM-EVIDENCE.md`, `COLLECTOR-DESIGN.md`, `TEST-RESULTS.md`,
  `QNX-PORT.md` (phase-4 turnkey port package).

## Final connector allocation (resolves all five collisions)
Fresh block, no legacy ID reused, 230 (NBT Tools) avoided:
260 Gauges · 261 Shift · 262 Warmup · 263 Launch · 264 Codes (36-ECU
scan) · 265 Strobe (ex 243) · 266 Tools (ex 247, sole accent owner) ·
267 Service · 268 SaveDiag (ex 246) · 269 Sport (ex 244) · 270 RoadJet ·
271 Airplay (ex 248, GPL separate) · 272 Tune (conditional, gated) ·
273 Updates (reserved, signed design only, not default) · 274 reserved
phase-2 launcher. Reconciled QA 3B to docs/v1-manifest.md §2 (Team 3
had 272/273 swapped). Menu weights descend 273→260 with connector
(iDrive lists higher weight first), so menu order = allocation order.
Dropped clash partners: DeckAppearance/ID6FullDeckAppearance,
MHybrid, ID6FullSportDeck, ID6FullDPFDeck. Full supersedes table:
`python3 -m mdeck.cli allocation`.

## Triple-check: behaviour comparison
| Behaviour | CalgonDD v1.8.9 | iDriveDeck v0.7.20 | OwlDrive v2.34 | MDeck |
|---|---|---|---|---|
| Connector clash | refuse, named (`install.go:1313`, coexist_test) | refuse, named (`install.go:395`) | n/a (own folders) | renumber 260+ so known clashes never refuse; any non-retired holder on 260–273 refuses named (QA 3B) |
| Other suite's apps | left alone | retires own managed only | removes archived iDriveDeck unless `--keep-archived` | legacy superseded → backup; foreign/Owl/NBT-AAD never touched |
| Firmware gate | profiles json, W20204I→V20153I pair | hash-pair qualify, W20204I rc1 | Y21432J/T21424I, `--allow-other-framework` beta | W20204I/V20153I only, fail-closed, no override |
| Gateway lease | 42861, 500/140, yield 350 | 42861, 500/140, yield 165 | 42861, 500/140, yield 165, busy-report | adopted, yield 165, busy-report, nudge remembered |
| Diagnostics transport | HSFZ + MOST fallback | HSFZ + MOST fallback | MOST tunnel-first 42880/81 | HSFZ-only (NBT-AAD rule), no tunnel |
| Fault scan | DME-only MCodes, `19 02 0C` | DME-only EngineCodes | 12/76 candidates, `19 02 AF`, learned-skip | 36-ECU registry, `0C` headline/`FF` detail, no learned-skip, selective modes |
| Touch | coding detected, parked-check warning; RHMI models | same detection/warning | v2.23 invisible buttons under drawn keys | both: detection warning + OwlDrive slot geometry + focus sync; swipe new |
| Credentials | asks user | embedded default (not adopted) | embedded default (not adopted) | ask-user model; skeleton has no connection |
| Backup/rollback | lock + backup, lock fixes `d42c09e/56a647f` | backup/replace, empty-folder recovery v0.7.19 | backup before change v2.10 | lock→backup→stage→verify→publish, rollback rehearsed on fixtures |
| Action-ID collision | generator+test refuse (`fda27ae`) | — | v2.32 dead buttons lesson | KeyRow refuses duplicates at construction |

Self-check vs phase-1 docs: dedupe set, fresh-block renumbering,
inventory-first, foreign-untouchable, HSFZ-only with NBT-AAD, no HUD
senders, tune/Hybrid/DPF/xDrive exclusions, KAFAS 0x5D, no learned-skip,
`19 02 0C` headline — all implemented or explicitly gated. Independent
QA: tests are seeded/deterministic, fixtures in-tree, `TEST-RESULTS.md`
records every run including failures.

## Phase 3 — payload-staging hardening (host only, still no car)
- **Staging**: `build_staging_tree(plan, dir)` generates per-app dirs +
  manifest XML + DescFile (weight descending 273→260) from the 260–274
  allocation and a `staging-manifest.json` sha256 per file.
  `verify_staging_tree` catches byte flips, missing/extra files, weight
  drift, and connector edits even with recomputed hashes (allocation
  readback). Custom payloads accepted as bytes; path escape refused;
  non-empty staging root and head-unit paths refused.
- **Publish rehearsal**: `publish_staging_local` = preflight (verify
  hashes + inventory snapshot) → install lock (O_EXCL, upstream
  d42c09e/56a647f lesson) → re-verify byte-identical state (cycle-3
  TOCTOU fix) → retire legacy to backup →
  same-filesystem rename publish, journal rewritten atomically after
  every move. `crash_after=k` rehearses a crash at any move;
  `recover_transaction` restores the exact pre-state (idempotent),
  `rollback_published` undoes a completed publish. Foreign folders
  (NBT-AAD incl. nested binaries) proven byte-identical by sha256
  snapshot before/after publish, rollback and crash recovery.
  Collision renumbering verified end-to-end: 243/244/246/247/248 holders
  (247 twice: MTools + ID6FullDPFDeck) → staged 265/269/268/266/271,
  DPFDeck profile-excluded and left in place.
- **Lease contention**: multiple collectors (one holder, rest busy, zero
  gateway polls), stale-expiry truth (expiry is local; a hung holder
  blocks the bind mutex until release/process death — tested, stated),
  waiter remembered inside the 140 ms minimum, rapid acquire/release
  ×200, holder crash, NBT-AAD-active mode (collector does not even
  acquire/nudge). `FairLeaseQueue` FIFO-orders MDeck's own in-process
  collectors (stale-ticket expiry, heartbeat refresh, crash pass-on,
  NBT-AAD pause, starvation audit) — honestly scoped: the upstream wire
  protocol has **no** fairness and foreign apps cannot be queued.
  Sandbox UDP `sendto` is EPERM (TEST-RESULTS cycle 1): nudge delivery
  is injected-inbox simulated; bind mutex/contention are real.
- **HSFZ fault injection** (`sim.FaultTransport` + gateway options):
  timeouts/retry, NRC 0x22/0x31, 0x78 pending→final/NRC/silence (wire
  proof: request sent once), truncated/corrupt/empty replies, stale
  duplicate replies dropped bounded (transport SID check + engine
  defence), wrong-target/late/corrupt-ctrl/garbage TCP frames, gateway
  reset mid-scan, truncated-header-then-close, huge DTC lists (300
  reported, render capped; >4096 B frame refused), duplicate DTC
  records deduped, ident faults never fail a scan.
- **Touch**: tap focus-sync then controller continuation, slot geometry
  x316..1124/y494..530 for 1–5 slots, gap/frame/beyond-reach dead
  zones, boundary taps, swipe thresholds (80 px, 2:1 axis ratio,
  diagonal/dead-zone-start rejected), duplicate action IDs refused.
- **CI/coverage**: `./ci.sh` (compileall + invariants + full tests,
  exit codes), `COVERAGE.md` (stdlib `trace --count --missing`).

## Phase 4 — E2E demo, payload policy, soak/fuzz, QNX port package
- **Guided E2E** (`mdeck/demo.py`, `cli demo|e2e --workdir DIR`):
  inventory → plan → dry-run diff → stage → verify → publish
  (synthetic FS) → verify → rollback → exact pre-state → crash
  rehearsal (`crash_after=k`, journal recovery) → republish → final
  rollback; 13 checks, foreign (NBT-AAD/NBTApps, nested binaries)
  byte-identical throughout. Fresh/empty workdir only, HU paths and
  `--apply` refused (exit 2).
- **Payload policy** (`mdeck/payload.py`, `cli payload-policy`):
  connectors 260–270/272/273 stage MIT-derived placeholders
  (`payload.txt` descriptor + MIT `NOTICE.txt`; no upstream binary,
  no iDriveDeck `packages/*.zip`); **271 AirPlay is notice-only**
  (`NOTICE-GPL.txt`, no payload — GPL-3 receiver excluded, separate
  program with source or dropped); **NBT-AAD PolyForm excluded**,
  never staged/touched; Tune vendor payload and unsigned Updates
  payload likewise never staged. Policy is embedded in
  `staging-manifest.json` and re-derived/verified by
  `verify_staging_tree` (policy flips, forged NBT-AAD entry, rehashed
  AirPlay payload all caught). CLI `stage` stages policy payloads.
- **Soak** (`mdeck/soak.py`, `cli soak`): 50 full 36-ECU scans,
  identical status pattern (31 ok/2 faults/1 refused/2 no-answer),
  mean 0.338 ms on this box (in-process sim; car scans are
  timeout-dominated); 5 TCP HSFZ-mock scans; lease contention
  8 threads×100 real bind-mutex attempts, max 1 concurrent holder;
  fair-queue 16×25 exact FIFO. Lease soak never uses port 42861.
- **Fuzz**: new seeds 20261214/42/7 — 1,800 manifests, 600 inventory
  JSONs, 750 staging/policy manifests, 300 journals, 1,200 HSFZ
  streams, 1,200 scan replies, 3,014 allowlist cases; clean
  refusal/status/problems only. Independent QA phase-4 (21 tests,
  parallel) found+fixed crafted-journal foreign moves, empty-staging
  OK, DescFile comment smuggling, namespaced squatter invisibility,
  AirPlay notice-only holes, demo traversal, type holes.
- **QNX port**: `QNX-PORT.md` — exact file list, flags cited
  file:line from upstream build scripts, framework-lib requirements,
  ordered turnkey checklist, unverified list. Nothing QNX-compiled.
- **Counts (at Phase 4 close, historical — superseded)**: **293
  tests OK** (251 + 21 phase-4 + 21 QA phase-4), `./ci.sh` exit 0,
  coverage **95.6%** (2933/3069, was 94.4%). Current counts are in
  the Phase 8 section below (478 tests).

## QNX remainder (precise, mechanical)
Needs a licensed QNX SDP 6.5 host + HU framework libraries (never
bundled/redistributed) or upstream release binaries:
1. Compile plugin C++ (RHMI models, manifest XML with connectors
   260–273 + 274 reserved, applicationWeight descending 273→260 in the
   plugin XML DescFile -- higher weight lists first, clear of upstream
   weights 197–252; foreign resident weights still need car audit) and
   QNX workers per app. Action IDs: per-app blocks 10000+connector*100.
2. Port `lease.py`/`scan.py` logic to C workers (constants/framing
   wire-verified QA 3B: request [0xF4,ecu,UDS], reply [ecu,0xF4,UDS],
   0x78 = wait never resend); gateway discovery (`gateway-ip.txt` /
   DIAGADR10) on-car; HU→ZGW reachability gate (phase-5 probe) first.
3. Full-screen renderer + invisible-button XML generated from
   `input.py` slot geometry; parked tap verification (touch coding).
4. Installer transport (SSH, ask-user password, staging/publish shell
   transaction) — planner output is the contract; Go port if desired
   once Go 1.27.3 is available.
5. Payloads: AirPlay GPL receiver as separate program with source, or
   dropped; PolyForm NBT-AAD notices retained; no BMW data/texts.
6. Staging→car transport of the phase-3 tree: SSH upload of staging/
   + staging-manifest.json, on-car sha256 verify (busybox sha256sum
   availability UNVERIFIED), journal/lock files at the same paths the
   host rehearsal uses, same-filesystem rename publish under
   /var/opt/hmi/data/ID5/, iDrive restart + menu/NBT-AAD verification.
   Host rehearsal proves logic only; on-car paths/permissions/restart
   behaviour are unproven until the parked gate.
7. DescFile exact schema: host model pins name/connector/weight only;
   real DescFile fields must come from upstream XML at QNX build time.
8. Lease fairness on-car: none exists on the wire (bind mutex); the
   FIFO queue is in-process only. QNX workers must keep busy-report
   semantics vs foreign holders, incl. NBT-AAD.
9. Swipe thresholds (80 px / 2:1) are host-model choices with no
   upstream precedent; parked-car touch verification may retune them.
Blockers stated honestly: no SDP/framework libs here, no Go, sandbox
blocks UDP `sendto` (lease nudge untestable end-to-end here; bind mutex
and yield logic tested), on-car anything requires the maintainer + parked gate.

## Cross-team notes
- UI/design: mocks are controller-first; framework input model makes
  touch co-equal (tap = focus+activate, highlight syncs). Footer hints
  should add Tap where touch is coded; key rows must stay inside
  x316..1124 at y494..530 (36 px, upstream-proven) or taps will not
  reach invisible buttons. Mocks' ≥76 px targets differ on purpose
  (cycle-3 decision, `mdeck/input.py`): ≥76 px visual padding is fine,
  the tappable drawn key stays 36 px until a ≥76 px invisible button
  is proven to receive taps.
- Improvement team: scan/collector contracts are `mdeck/scan.py` +
  `mdeck/collector.py`; twin-DME results are separate by address;
  MStrobe gates/FLM01 behaviour belong in the worker, not the planner.

## Phase 7 — RC rehearsal (7.0.0-rc1)
- **Bundle**: `release/` builds 7.0.0-rc1 (default version;
  `-rc1` = no QNX payload, UNSIGNED hash-chain, not a final
  release) with complete licence bundle (`licenses/`: MIT x3 full
  texts, Barlow OFL 1.1, GPL-AirPlay/PolyForm-NBT-AAD excluded
  notices), hash manifest + chain, reproducible byte-identical
  across processes/`PYTHONHASHSEED`. Exact hashes/sizes, fuzz,
  perf and coverage: `RELEASE-RC.md`.
- **Install from bundle**: `release_core.rc_rehearsal` stages by
  extracting the verified zip (never regenerating payloads from
  source), then publish/rollback/crash-recovery/republish on a
  synthetic HU, foreign NBT-AAD/NBTApps byte-identical throughout;
  CLI `rehearse` in `release/`. Refusals: tampered bundle, wrong
  train, foreign squatter, non-empty/HU workdir, `--apply` exit 2.
- **Fuzz**: seeds 20261215 + 20261221, 352,000 ad-hoc cases total
  (176,000 per seed: allowlist 60k, HSFZ 12k, manifest 6k, scan
  replies 6k, staging/journal 6k, bundle mutations 3k, inventory
  3k, lease-queue 60k, numeric 20k) + 85,150 in-suite cases
  (seeds 20261216-20). Bugs found+fixed: staging verify
  unhashable-name crash, bundle verify zip-version crash,
  local/central/EOCD/deflate-padding tamper verifying clean,
  builder deflate level silently 6 not 9.
- **QNX**: `QNX-PORT.md` s6 final turnkey checklist (exact licensed
  inputs, build commands, mechanical vs judgement, classes A-E).
  Still blocked on SDP/framework libs/Go + parked-car evidence;
  nothing QNX-compiled, nothing on the car.

## Phase 8 — final hardening (complete)
- **Counts (current)**: **478 tests**, `./ci.sh` exit 0, coverage
  mdeck **94.64%** (4485/4739), grand **94.20%** (6040/6412) —
  identical to Phase 7, re-measured Phase 8. 0 bugs, 0 code
  changes in Phase 8.
- **Fuzz**: new seeds 20270111 + 20270112 = 352,000 cases +
  extra-surface probe seed 20270113 = 33,000 cases, 0 bugs.
- **Bundle**: rebuild exact 7.0.0-rc1, 33,447 B, sha256
  `f56f150a...885a53`, 64 entries, UNSIGNED; tamper 4/4 refused.
- **Parity/licences**: native parity 2,839 vectors gcc==clang
  re-verified; licence bundle audit PASS. Record:
  `QA-PHASE8-FRAMEWORK.md`.

## Phase 9 — write-capable payload, installer shell, pipeline (Team 3)
the maintainer direction Dec 14: "Build dont go read only for now / You have
workable fittings / Githubs". PC only, nothing sent to the car,
`--apply` to a real HU still refused exit 2; synthetic-HU
apply/rollback full.
- **Write sequences** (`mdeck/writeops.py`): fault clear (per-ECU
  full 36 registry, snapshot+confirm+re-read, clear-all refused),
  twin-DME exhaust flap `2F 60 FD` + auto hand-back, xDrive
  `2E DBE1` capability/confirm/read-back/AWD restore, CBS service
  reset (cbs.h bytes, reset-took re-read), MStrobe gate/STOP,
  accent sole-owner + probation/auto-revert + parked restart,
  launch arm/disarm, tune slot (one vendor profile, confirm ->
  send once -> read-back -> restore previous), signed-update
  staging refusal semantics. Confirm/Park/speed interlocks are
  designed features; hand-back/restore always (incl. exception).
  `simulate_all()` = 30 checks. Tier per feature:
  **built+mock-tested, car_proven=False** (MLights core fittings
  car-proven Dec 13 noted, not transferred). Percentages: host
  write logic 100% of listed features built+mock-tested; QNX
  payload 0%; installable 0%; car-proven MDeck code 0%.
- **Installer shell** (`installer-app/`): drives installer-core
  screens 14-20 end-to-end on synthetic HU (all 260-273 live, then
  rollback exact pre-state, wrong-train gate 20), renders 7 HTML
  pages + PNG contact sheet proof. No decision logic in shell.
- **Pipeline** (`release/release_core/pipeline.py`, CLI
  `pipeline`): source->bundle->verify->stage all 14->synthetic
  apply->write simulation->rollback, reproducible, tamper refused,
  licence bundle + canonical `writeops-manifest.txt` in-bundle.
  Bundle **9.0.0-rc1** (never reuse 7.0.0-rc1; Phase 8 hardening
  had no bundle, Phase 9 changes payload content), 35,732 B,
  sha256 `46b4a482...bd0a`, chain_root `10e71088...2037`, 65
  entries, UNSIGNED. Staging classes A=0 B=13 C=1 D=0 E=1 (273
  Updates E->B; only 274 reserved). AirPlay 271 GPL notice-only
  separate; NBT-AAD untouched/never staged.
- **Docs**: `docs/qnx-host-options.md` (upstream-clones-only QNX
  routes/costs/risks, UNVERIFIED marked, no prices invented),
  `docs/signed-updates.md` (threat model, Ed25519 design, key
  handling, installer verification order, rollback).
- **Counts**: 532 tests at Phase 9 Team 3 close (499 at phase
  start + 16 phase-9 framework + 17 concurrent phase-9 workers),
  `./ci.sh` exit 0.

## Phase 10 — Team 3 installer/bundle refinement
Record: `PHASE10-FRAMEWORK.md`. Slim `--groups apps` bundle
9,407,285 B (-51.6% vs full 19.4 MB); installer staged rollout
`--only/--exclude`, journal-first crash rollback,
selection-scoped hash loading (dry-run 1.11s->0.53s),
verify-after-install; `installable-routes/elf_audit.py` load-risk
gate in builder verify (HealthOwlFS zero novel framework
symbols; all manifests autoStart=yes, restart is load proof).
Dist then untouched pending coordinator bump; FIX2 final
integration shipped **9.3.1-rc1 slim/full** (slim 8,900,824 B/128
sha256 80bd11f3..., conditional; full 18,700,554 B/215 sha256
043564ef... personal-only, sidecars + verify 0 + rebuild
byte-identical both) and host RC **10.0.0-rc1** (35,759 B,
unchanged by FIX2). Tests: ci.sh 613 exit 0 + bundle/installer
64 (test_bundle 16 + test_phase10_fix 19 + test_phase10_fix2 20
+ test_phase10_fix2_licence 9) = 677 total; UI checker ALL PASS.
Candidate 11/11, car-proven 0/11, MDeck-native QNX 0/15.

## Phase 11 Team 3 (framework/installer/signing)

Canonical installable bundles bumped to **9.3.2-rc1** slim
8,907,468 B/128 sha256 `2aa99ebb...bfb4f` (conditional) + full
18,707,208 B/215 sha256 `d5400520...72fe` (personal-only),
UNSIGNED; sidecars OK, builder verify 0, rebuild
byte-identical both. Ed25519 signing implemented host-side
(`signing/mdeck_sign.py`, installer `--signature`/`--pubkey`;
no real key, unpinned signature is not authenticity),
non-canonical XML holder scan, strict journal schema +
integrity checksum, pinned car/framework/metadata schema,
bounded scan/tree walks, atomic writes + deterministic modes,
103 build-input pins, builder overwrite guard. Tests at run
time: ci.sh 647 OK exit 0 (incl. test_phase11_signing 5) +
bundle/installer 80/80 (incl. test_phase11_framework 16).
Car-proven 0/11, MDeck-native QNX 0/15. Full record:
`docs/phase11-team3-framework.md`.

## Phase 12 Team 3 (framework/installer/signing)

Canonical installable bundles bumped to **9.3.5-rc1** slim
8,917,300 B/120 sha256 `8947ad52...810a` (conditional default
260-270, not clean) + full 18,728,569 B/215 sha256
`764bd883...bb08` (personal-only), UNSIGNED (pin slot empty,
no release key); sidecars OK, builder verify 0 both, rebuild
byte-identical both. 9.3.4-rc1 was built and superseded in
the same phase (installer changed after its build; version
never reused). Foreign-manifest encoding mismatches fail
closed (declared-codec garble, BOM-less UTF-32, no-markup),
licence/source/redistribution attribution is required and
pinned (not label-if-present), provenance pinned exactly,
signing pinning ready for the maintainer (fingerprint/pin-file/embedded
slot/revocation/anti-downgrade counter state; ceremony in
`signing/README.md`), installer ergonomics (friendly errors,
help examples, timing, diff redistribution label) and
measured startup/payload trims. Tests at run time: bundle/
installer 114/114 (incl. test_phase12_framework 15), ci.sh
exit 0 (691 tests incl. parallel teams' additions and
test_phase12_signing 4; native vectors 2,839, workers 1,111
lines at that run). Car-proven 0/11, MDeck-native QNX 0/15.
Full record: `docs/phase12-team3-framework.md`.

## Phase 12 FIX1 (framework/installer/licence)

Canonical bundles bumped to **9.3.6-rc1** slim 8,924,856 B/120
sha256 `e337ab8d...96e3` (conditional default 260-270, not
clean) + full 18,737,063 B/215 sha256 `9bd192aa...8b12`
(personal-only), UNSIGNED. Auditor A/B host-fixable items:
signing-tool temp-symlink/key-perm/capped-read hardening,
superseded slim+full rollback recovery (label-era exemption),
zip polyglot/mode refusal, exact-version allowlist + filename
pinning, journal schema strictness, commented/root manifest
and nested diagbridge scan, backup chmod/bind-alias, safe
library `require_external=True` defaults, exact per-file/row
licence-label pinning (Airplay shell MIT-only, JackieZ123430,
Owl ID6-adapted code), notice wording/separability, and
provenance package-hash swap guard. Android Auto / NBT-AAD
(installed via NBTApps) is foreign, detection-only, preserved
byte-identical; no second AA path or HUD/cluster sender,
HSFZ-only diagnostics. B12-1/2/3 substance remains
the maintainer/upstream-gated (full personal-only, slim conditional).
Full record: `docs/phase12-fix1-framework.md`.

## Phase 12 FINAL INTEGRATION2 (9.3.9-rc1)

Canonical installable bundles **9.3.9-rc1 slim** (8,931,691 B, 120 entries, sha256 `fe0b71a6bf40ac5d7588238cb98a2a695117d31dce90cbc22622b9901c291ea1`,
conditional default 260-270, not clean) + **full** (18,743,910 B, 215 entries, sha256 `bdcf3e7884690deed1b4731b806b81c821eca9061e4edc7830e208bd653f090b`,
personal-only); supersede 9.3.7 and older (evidence only; 9.3.8 failed-verify,
never canonical, never reused).
Sidecars OK, builder verify 0, rebuild byte-identical both at
FINAL INTEGRATION2. Host RC **12.0.1-rc1** (36,657 B, UNSIGNED).
Tests ci.sh **750 tests exit 0** (invariants + native logic **2,839 total / 2,663 unique** + workers **1,261 total / 971 unique** parity vectors gcc/ASan+UBSan) + bundle/installer **137/137** (16+19+20+9+19+16+15+13+10) = **887**; UI checker **ALL CHECKS PASS** (HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36 night + 36/36 day, focus 25/25, state focus 99/99 +6 redirect +20 N/A = 125, state dims 38/38, hero band, grid/focus-pixel 50/50/primary-fill 56/56/font-floor/terminology/gallery/self-test). Percentages: candidate **11/11**, car-proven **0/11**, MDeck-native QNX **0/15**, overall judgement **60-70%** to car-proven v1 — unchanged band, not raised: Phase 12 closed host-side installer/licence/UI/F90-logic audit findings and parity blind spots, which reduces parked-session failure modes, but added no car proof and no native payload; cap remains 0/11, HealthOwlFS W20204I load unproven, SDP/native 0/15 UNVERIFIED, 273/twin-bank/MStrobe-gates-compiled-in missing, the maintainer decisions (parked session, extras/launcher, tune vendor, AirPlay, hero). Hero artwork: the maintainer-supplied PNGWing F90 lineart implemented design-only (screens 01/11/21/25, hero-car, states/gallery) as reference/personal art — **no redistribution licence**, depicts 2021 **LCI not pre-LCI**, likeness **UNVERIFIED**; source/derived art gitignored (`design/hero-src/`, `design/hero-art/`), **out of slim and full bundles and the public export**, builder hash-pins the original programmatic car picture so hero art cannot enter a bundle silently; full/personal inclusion **not added**, the maintainer decision pending (`design/HERO-LICENCE.md`) — integration
restored the bundle-ingested car picture to original art and
added a builder hash-pin guard; no bundle bytes changed.
NBT-AAD/Android Auto is **foreign via NBTApps, detection-only**: MDeck never installs/updates/removes/renumbers/manages it, ships no second Android Auto path and no HUD/cluster sender, diagnostics HSFZ-only. Record: `docs/phase12-integration.md`.

## Phase 13 INTEGRATION (9.3.10-rc1)

Canonical **9.3.10-rc1 slim** (8,862,743 B, 120 entries, sha256
`f00c1730000d13ebe9f2429a77e9f69408167f372cee9481e8a3f17ab0c9f6a1`,
conditional, motif-free + source-sourced manifest/DescFile) +
**full** (18,638,237 B, 215 entries, sha256
`72e8b1f2e6d7af7b7bebf6e3596a848b21220f0df6b8cbddb3ff5ed0e3f0092b`,
personal-only). Host RC **13.0.0-rc1** (36,937 B, UNSIGNED).
Tests ci.sh **791 exit 0** (logic 2,839/2,663, workers 1,274/980)
+ bundle **147/147** = **938**; signing **9/9**; UI checker
**ALL CHECKS PASS**. Candidate **11/11**, car-proven **0/11**,
native QNX **0/15**, overall **60-70%** unchanged.
Record: `docs/phase13-integration.md`.

## Phase 14 INTEGRATION (9.3.11-rc1)

Canonical **9.3.11-rc1 slim** (8,871,416 B, 120 entries, sha256
`039d6d42552b1643d4ec1c0a8dd9f88c8407e5e89dacef22710e953b8a072891`,
conditional, source-generated SportDeck/RoadJet images,
inference 4) + **full** (18,646,956 B, 215 entries, sha256
`0a9b1e3ea08d67a8a0f91daeab687085295d3e121efe66360a896541d53d9a9b`,
personal-only). Host RC **14.0.0-rc1** (36,936 B, UNSIGNED).
Tests ci.sh **847 exit 0** (logic 2,839/2,663, workers 1,358/1,026)
+ bundle **164/164** = **1011**; signing **26/26**; porter **6/6**;
UI checker **ALL CHECKS PASS** x3. Candidate **11/11**, car-proven **0/11**,
native QNX **0/15**, overall **60-70%** unchanged.
Record: `docs/phase14-integration.md`.

## Phase 15 INTEGRATION (9.3.12-rc1)

Canonical **9.3.12-rc1 slim** (8,873,902 B, 120 entries, sha256
`b333ef91b92ca8affecb2341237c14f0e8e1d6a5ca00fb9012e38ccc764f28a0`,
conditional, five Cal packs source-generated, carved 28,
inference 4) + **full** (18,649,825 B, 215 entries, sha256
`56a2f1e47c3ef1c81e283b97030c7004b7ed4846ed9201984f6a6d516d6e511e`,
personal-only). Host RC **15.0.0-rc1** (36,930 B, UNSIGNED).
Tests ci.sh **865 exit 0** (logic 2,839/2,663, workers 1,358/1,026)
+ bundle **179/179** = **1044**; signing **37/37**; porter **9/9**;
UI checker **ALL CHECKS PASS**. Candidate **11/11**, car-proven **0/11**,
native QNX **0/15**, overall **60-70%** unchanged.
Record: `docs/phase15-integration.md`.


## Phase 16 INTEGRATION (9.3.13-rc1)

Canonical **9.3.13-rc1 slim** (8,904,574 B, 120 entries, sha256
`5e35578615e37dabe51dd8e1376c2a6d5fb491d271e6cb7b2c72fbe766ad5a48`,
conditional, MBoost/MShift packs source-generated, MStrobe
partial 20/26, carved 26, inference 4) + **full**
(18,680,503 B, 215 entries, sha256
`2fd7935d8101461b06527a43113bdaef9b858823314450f7a3e8d34eaae71df8`,
personal-only), UNSIGNED, superseding 9.3.12 (rollback-load
9.3.0-9.3.12). Tests ci.sh **878 exit 0** (logic 2,839/2,663,
workers 1,358/1,026) + bundle **196/196** = **1074**; signing
**40/40**; porter **10/10**; UI checker ALL CHECKS PASS.
Candidate 11/11, car-proven 0/11, native QNX 0/15, overall
60-70% unchanged. Record `docs/phase16-integration.md`.

## Phase 17 INTEGRATION (9.3.14-rc1)

Canonical **9.3.14-rc1 slim** (8,904,002 B, 120 entries, sha256
`5d165d0998ee9b49aa5dae23fa05d6e7eb4d35f607eafb37dbae07c69a9c50e0`,
conditional, MShift 55950 + SaveDiag 55998 MDeck art, RB16-01
scoped font wording, carved 26 unchanged, inference 4) + **full**
(18,679,909 B, 215 entries, sha256
`e2e4127c2dea28b2692a636ed4cf8c5f5c05190f1b0c29debf08d1073f66ed06`,
personal-only), UNSIGNED, superseding 9.3.13 (rollback-load
9.3.0-9.3.13). Host RC **17.0.1-rc1** (37,080 B, UNSIGNED; re-audit RD17-01).
Tests ci.sh **913 exit 0** (logic 2,843/2,666,
workers 1,411/1,052) + bundle **224/224** = **1137**; signing
**45/45**; porter **10/10**; UI checker ALL CHECKS PASS.
Candidate 11/11, car-proven 0/11, native QNX 0/15, overall
60-70% unchanged. Record `docs/phase17-integration.md`.

## Phase 18 INTEGRATION (9.3.15-rc1)

Canonical **9.3.15-rc1 slim** (8,905,600 B, 120 entries, sha256
`c9140efb63ac1706d7db6930b0815c040c271b155df390ac0ea3ab619d90b71d`,
conditional, not clean) + full (18,681,506 B, 215 entries,
sha256 `329a87c89d4e1da151a90c6577b2c42f6c938a4ffb55116eb2f020cb16bb15e4`,
personal-only); supersedes 9.3.14 and older (rollback
9.3.0-9.3.14). Host RC **18.0.0-rc1** (37,072 B, UNSIGNED;
manifest phase 18). Tests ci.sh **945 exit 0** (logic
2,843/2,666, workers 1,411/1,052) + bundle **229/229** =
**1174**; signing **45/45**; porter **10/10**; UI checker
**ALL CHECKS PASS**. Candidate 11/11, car-proven 0/11,
native 0/15, overall 60-70% unchanged. Installer-exe
separate/untouched, embeds superseded 9.3.14 slim, rebuild
needed, A18A-01/02/03 gated. Record
`../docs/phase18-integration.md`.

## Phase 19 INTEGRATION (9.3.16-rc1)

Canonical **9.3.16-rc1 slim** (8,912,504 B, 120 entries, sha256
`a56887deeb56514f1d4043731324b1f7b21a1edc1b5d2891bc1f9c27a3c7914d`,
conditional, not clean) + full (18,688,407 B, 215 entries,
sha256 `e482d9fcace38805fc6c8b04ed19043b85282906614f74d6bb94b04d9e4cef11`,
personal-only); supersedes 9.3.15 and older (rollback
9.3.0-9.3.15). Host RC **19.0.0-rc1** (37,065 B, UNSIGNED;
manifest phase 19). Tests ci.sh **1020 exit 0** (logic
2,843/2,666, workers 1,411/1,052) + bundle **236/236** =
**1256**; signing **53/53**; porter **10/10**; UI checker
**ALL CHECKS PASS**. Candidate 11/11, car-proven 0/11,
native 0/15, overall 60-70% unchanged. Installer-exe
separate/untouched, embeds the superseded 9.3.15-rc1 slim,
rebuild needed, A18A-01/02/03 + RB19-03 gated. Record
`../docs/phase19-integration.md`.

## Phase 19 FINAL INTEGRATION (9.3.17-rc1)

Canonical **9.3.17-rc1 slim** (8,913,996 B, 120 entries,
sha256 `c5b2379d396fee8300916d3af0a130e4a3fcfafca96212a5a2d3d0ce5f1803bb`,
conditional, not clean) + full (18,689,911 B, 215 entries,
sha256 `51050b3099ed6e7da99ac83263758a25886d7285594ccd568b7dfb803ee9225e`,
personal-only); supersedes 9.3.16 and older (rollback
9.3.0-9.3.16). Host RC **19.0.1-rc1** (37,070 B, UNSIGNED;
manifest phase 19, patch bump RCD19-04/05, 19.0.0-rc1
never reused). Tests ci.sh **1030 exit 0** (logic
2,843/2,666, workers 1,411/1,052) + bundle **243/243** =
**1273**; signing **53/53**; porter **10/10**; UI checker
**ALL CHECKS PASS**. Candidate 11/11, car-proven 0/11,
native 0/15, overall 60-70% unchanged. Installer-exe
separate/untouched, embeds the superseded 9.3.15-rc1 slim,
rebuild against 9.3.17 needed, A18A-01/02/03 + RB19-03
gated. Record `../docs/phase19-integration.md` (FINAL).
