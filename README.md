# MDeck Suite

> **2026-12-19 update:** native NBTFoundry SDK apps are now the
> active line — Gauges/Shift/Engine Codes are catalogue beta
> releases, MStrobe/MRadar stay personal. See
> `docs/native-apps.md` for current versions and status. The
> Phase 19 suite material below is the historical design/framework
> record.

Phase 19 FINAL INTEGRATION PC build, 2026-12-14 (teams 1/2/3 + audits A-D + fixes 1/2/3 +
integration/re-audits + Fix2-cycle R19AB/RCD19 residuals; `docs/phase19-integration.md`; Phase 18 record
`docs/phase18-integration.md` historical) (named by the maintainer; deep build cycles).
**Canonical installable bundles 9.3.17-rc1 slim (conditional default
260-270, not 'clean' -- census unchanged: slim carved
26 (25 ELF + MStrobe pack, 6/26 entries carved), 4
packages-inference files + trademark residuals remain, 8,913,996 B,
120 entries, sha256 `c5b2379d396fee8300916d3af0a130e4a3fcfafca96212a5a2d3d0ce5f1803bb`) + full (personal-only, do not redistribute, 18,689,911 B, 215 entries, sha256 `51050b3099ed6e7da99ac83263758a25886d7285594ccd568b7dfb803ee9225e`)** exist, superseding
9.3.16/9.3.15/9.3.14/9.3.13/9.3.12/9.3.11/9.3.10/9.3.9/9.3.7/9.3.6/9.3.5/9.3.4/9.3.3/9.3.2/9.3.1/9.3.0/9.2.1-rc1 (evidence only
in dist/, installer refuses to install them, rollback with own
bundle allowed for 9.3.0-9.3.16; `dist/SUPERSEDED.txt`); candidate **11/11**, car-proven **0/11**, MDeck-native QNX **0/15**, overall judgement **60-70%** to car-proven v1 — unchanged band, not raised: Phase 19 closed the audit residuals (A19A-01/02/03 installer holder/outer-zip/nested-parity + signing container mirror, RB19-01 export fail-closed, RB19-02 stale labels, C19-01..04 UI living-doc/unit/likeness truth, D19-01..09/11 logic/native/signing, Team 1 gate-witness/container/sendable hardening, Team 3 PIC libgcc/__aeabi + licence-retry + CMake soname/env + counter-claim hardening; Fix2-cycle closed R19AB-01..04 export-pattern/holder/CLOCK$/notice-parity/stale-label and RCD19-01..05 legacy-render/tap-qualification/checker-escape/release-condition/strobe-clock residuals) but added no car proof and no native payload; cap remains 0/11, HealthOwlFS W20204I load unproven, SDP/native 0/15 UNVERIFIED, 273/twin-bank/MStrobe-gates-compiled-in missing, the maintainer decisions (parked session, extras/launcher, tune vendor, AirPlay, hero, signing counter allocation, export push, installer-exe rebuild/distribution intent).
Tests ci.sh **1030 tests exit 0** (invariants + native logic **2,843 total / 2,666 unique** + workers **1,411 total / 1,052 unique** parity vectors gcc/ASan+UBSan) + bundle/installer **243/243** (16+19+20+9+19+16+13+10+15+10+9+8+15+9+8+8+4+7+9+5+7+7) = **1273**; signing suite **53/53**; porter readiness **10/10**; UI checker **ALL CHECKS PASS** (HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36 night + 36/36 day, focus 25/25, state focus 99/99 +6 redirect +20 N/A = 125, state dims 38/38, hero band, hit-slop 18/18, parity 18/18, grid/focus-pixel 50/50/primary-fill-rail 76/76/bundle-rail 11/11/font-floor/terminology/gallery/self-test). Sidecars `sha256sum -c` OK all (35/35 in dist/), builder
`verify` [] both, rebuild byte-identical both
(slim PYTHONHASHSEED=999, full PYTHONHASHSEED=42, cmp clean vs dist at Phase 19 FINAL integration). Host RC **19.0.1-rc1** (37,070 B, sha256 `d587154d5c85d74ae2ade0b46fd316c46d816a1676a64a2ec7dc6426c885b741`, 65 entries, UNSIGNED; manifest phase 19, patch bump for RCD19-04/05 logic fixes, 19.0.0-rc1/18.0.0-rc1 never reused).
Hero artwork: the maintainer-supplied PNGWing F90 lineart implemented design-only (screens 01/11/21/25, hero-car, states/gallery) as reference/personal art — **no redistribution licence**, depicts 2021 **LCI not pre-LCI**, likeness **UNVERIFIED**; source/derived art gitignored (`design/hero-src/`, `design/hero-art/`), **out of slim and full bundles and the public export**, builder hash-pins the motif-free car picture (`f12c3ff2…5530`) so hero art cannot enter a bundle silently; full/personal inclusion **not added**, the maintainer decision pending (`design/HERO-LICENCE.md`). NBT-AAD/Android Auto is **foreign via NBTApps, detection-only**: MDeck never installs/updates/removes/renumbers/manages it, ships no second Android Auto path and no HUD/cluster sender, diagnostics HSFZ-only. FLM01 channel map is car-proven 2026-12-14 at map tier only
(DRL CH1+CH10, low CH2+CH3+CH9, high CH5+CH7, cornering CH6,
side marker CH4, CH8/CH11/CH12 nothing, NO front-indicator FLM
channel -- mirror repeaters only), baked into host/native logic
with pacing; upstream MStrobe execution and the renumbered set
remain car-proven 0/11. Windows installer-exe `framework/installer-exe/MDeck-Installer-9.3.15-rc1.exe` (15,991,296 B, sha256 `789e4a6756e29a58863a135e181571b50d9e87f546e1fd916c2bdc733caecd5d`, UNSIGNED) is a separate scope, untouched at Phase 19 FINAL integration, and embeds the superseded 9.3.15-rc1 slim bundle byte-identically; it needs a rebuild against 9.3.17-rc1 in the exe scope, and A18A-01/02/03 exe mediums + RB19-03 (no MDeck MIT text on the exe surface) remain gated there (RB17-01 notice substance is fixed in that exe) -- do not hand the exe to anyone until that scope closes them. Local only: nothing installed on the car, nothing
pushed publicly, no authors contacted. Start here:
`docs/phase19-integration.md`, `docs/installable-routes.md`,
`docs/user-guide.md`.

One nicer, deduped iDrive 6 app suite for one exact car — 2019 BMW M5 F90
pre-LCI, G30/S15A, HU_NBT2, NBTevo_W20204I, 1440×540, twin-DME S63
(0x12/0x13), 36 ECUs — merging the best of three open-source suites and
coexisting with Sq00ky NBT-AAD Android Auto v1.9.131 (foreign via
NBTApps, detection-only, untouched).

## Verdict

**Merge is feasible as a code merge** (all three cores MIT), delivered v1 as
a **co-install bundle behind one installer + one design system** with a
deduped app set, manifest exact 10 core (260–269) + 2 optional
(270 Road Jet, 271 AirPlay) + 1 conditional (272 Tune) + 2 reserved
(273 Updates, 274 v2 launcher) = 15 connectors 260–274, default
install set 11 (260–270; vs ~25 whole-suite). Single-launcher shell is
v2 on the same workers, after v1 is car-proven. Phase 9 correction:
the canonical candidate DOES co-install one OwlDrive app
(HealthOwlFS at 264, early-beta on W20204I, load unproven) because
connector renumbering is manifest config, not binary; Phase 10
ships the exact-36 `units.prefs` seed so HealthOwlFS asks exactly
the 36 registry ECUs (presentation still upstream; MDeck registry
UI needs an SDP build). MStrobe ships gates OFF, labelled
`Strobe (parked only)`.

## Sources (pinned)

| Source | Pin | Licence |
|---|---|---|
| CalgonDD/Custom-ID6-Apps | clone `e1c34a20…` = tag v1.8.9; carved payload from private-build exe asserted v1.8.9 (exe == clone-HEAD build NOT proven) | MIT core; seven image packs source-generated Phase 15/16 (+ Phase 17 MShift/SaveDiag art entries) (Liberation Sans disclosed per pack), MStrobe pack partial-carved (6/26 entries) + all ELF still carved; AirPlay receiver GPL-3.0 (separate program, personal-only, source mismatch) |
| inotbarnacle/iDriveDeck | `9c947a55…` (docs say v0.7.20; not the tag) | MIT in `source/`; no root LICENSE. Slim/full ship SportDeck/RoadJet manifest/DescFile/images from `source/` (+XDrive manifest/DescFile in full); lib/worker (and XDrive images in full) from `packages/*.zip` under a labelled licence-scope inference (4 slim files) — conditional, not cleared for public redistribution; ask upstream or rebuild from source |
| mygse/dds-owldrive-mg1 | `13c2ecd0…` = v2.34, 2026-12-13 | MIT (DDS Performance) + inotbarnacle attribution, Barlow OFL |
| NBT-AAD / CarPlayDeck parts | — | PolyForm Noncommercial: personal use only, keep Required Notice, never commercialise |

All upstream copyright/licence notices must be preserved in any build.
No PSdZData/CAFD, BMW framework/QNX libraries or VIN ship.
Exceptions, labelled: full (personal-only) MCodes embeds private
BMW DTC titles; full xdrive licence source header contains the
string `SGBD` (slim no longer ships xdrive material); notices
name the maintainer Ali as MDeck copyright holder. Trademark names/artwork
remain conditional (see Licences in `docs/user-guide.md`).

## Docs

- `docs/audit.md` — clones, architecture, installer binaries (static only),
  connector collisions 243–248, build blockers
- `docs/merge-plan.md` — dedupe table, bundle-vs-launcher, installer design,
  NBT-AAD coexistence, safety gates
- `docs/owldrive-addendum.md` — OwlDrive as third input, revised dedupe/roadmap
- `docs/f90-profile.md` — W20204I/1440×540, twin-DME, 36-ECU scan spec,
  FLM01/BDC lighting, gateway-reachability gate (must pass pre-install)
- `docs/delivery-summary.md` — Phase 8 delivery summary for the maintainer:
  what works host-proven, what is not done, honest percentages,
  decisions needed, Session 1 plan, verification appendix
- `docs/roadmap.md` — phases with gates (Build Phases 1–8, Car A–B)
- `docs/v1-manifest.md` — final keep/drop/merge, connector block 260–274, touch flags
- `docs/f90-ecu-registry.json` — corrected 36-ECU registry (KAFAS 0x5D)
- `docs/improvement-backlog.md`, `docs/QA-improvement.md`
- `docs/qa-triple-check.md` — claim → CalgonDD → iDriveDeck → OwlDrive → MDeck, 3 checks each
- `docs/parked-session-pack.md` — Session 1 read-only parked-car checklist (484 lines: preconditions, minute plan, abort criteria, evidence bundle, 36-ECU appendix); `docs/phase7-improvement.md` — gap disposition G1–G15/A1–A12/backlog 32, DA2E conflict finding
- `design/` — 25 screens: 13 HU + 7 Windows installer (1280×800) + 5 HU first-run (1440×540); checker HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36 night + 36/36 day, focus 25/25, state focus 99/99, state dims 38/38, day renders 25/25, SCREEN-SPECS.md + BINDING-CONTRACTS.md + EMULATOR-WALKTHROUGH.md + Phase 12 PNGWing lineart hero (design-only reference/personal, LCI not pre-LCI, likeness UNVERIFIED, no redistribution licence, out of bundles/public export, design/HERO-LICENCE.md + HERO-JUDGEMENT.md) + delivery gallery `design/gallery-contact-sheet.png` (3800×2430, all 25) + `design/GALLERY.md` + DESIGN.md + QA-UI.md; earlier sets in `design/phase1/`, `design/phase2/`
- `docs/s63-did-capture.md`, `docs/flm01-test-protocol.md` — car-test protocols (no invented values)
- `docs/payload-map.md` — every connector 260–274 mapped (Phase 4 classes A=0 B=12 C=1 D=0 E=2 superseded by Phase 9 addendum in that file), 255/255 cited paths mechanically verified
- `docs/installable-routes.md` — canonical bundles evidence (Phase 19 banner in that file governs; current 9.3.17-rc1); `docs/installable-candidate.md` — superseded 9.1.1-rc1; `docs/phase9-native-workers.md` — write workers; `docs/phase10-fix-framework.md` / `docs/phase10-logic-fix.md` / `docs/phase10-ui-fix.md` — Phase 10 audit fixes; `design/QA-PHASE9-UI.md` — emulator write flows
- `docs/user-guide.md` — install/first-run/scan/boost/strobe/rollback/FAQ draft, gates marked
- `framework/` — installer planner + staging/publish/rollback, gateway lease, HSFZ scan engine, F90 logic (bank-balance/scan/clear/strobe gates), simulated ECUs, 1030 host tests (`./ci.sh` exit 0; coverage last measured at 478 tests: mdeck 94.64%, grand 94.20% — stale denominator, not re-measured Phase 13), writeops + native workers (1,411 total / 1,052 unique parity vectors; logic 2,843 / 2,666), E2E installer demo, payload policy, soak/fuzz, host RC bundle 19.0.1-rc1 (`framework/RELEASE-RC.md`), canonical installable bundles 9.3.17-rc1 slim/full (`framework/installable-routes/dist/`, bundle/installer tests in that dir), `framework/QNX-PORT.md`

## Status / blockers (Phase 12 complete, PC only; Phase 11/10 sections below are historical — Phase 11 record `docs/phase11-integration.md`, superseded bundles 9.3.3-rc1 and older must not be installed)

## Phase 10 final truth (2026-12-14, HISTORICAL -- superseded by 9.3.10-rc1 above; do not install the bundles named in this section)

**Canonical installable bundles (Phase 10):**
- Slim (conditional default 260-270, no MCodes/tune/AirPlay/GPL; not 'clean', see docs/phase10-fix2-logic-licence.md):
  `framework/installable-routes/dist/mdeck-suite-9.3.1-rc1-slim.zip`
  — 8,900,824 B, 128 entries, sha256 `80bd11f3eb0af99b10e6b569856a16f11caca1f0ea1b2c7bbb19b2ec6fbef198`.
- Full (adds 271 AirPlay, 272 tune x3, 274 launcher, extras
  105/112/118; **personal-only as a whole, do not redistribute**):
  `framework/installable-routes/dist/mdeck-suite-9.3.1-rc1.zip`
  — 18,700,554 B, 215 entries, sha256 `043564efc2808f83a80ea995f8ade7f19295c161a75bceea6ceb4887844187cd`.
Both: `.zip.sha256` sidecars verify (`sha256sum -c` OK), builder
`verify` 0 problems, rebuild byte-identical (full and slim,
re-checked at Phase 10 FIX2 final integration, different
PYTHONHASHSEED). They supersede 9.3.0-rc1/9.2.1-rc1
(kept in dist as evidence; do not install them) — Auditor A
installer trust holes and Auditor B licence findings fixed,
including FIX2 re-audit residuals (format-1 downgrade refused,
sidecar auto-trust dry-run only, journal bundle+sha exact,
per-folder full licence texts, per-file upstream attribution,
M-stripe preview/header art replaced, slim conditional not clean;
adapter parity, re-read NRC unresolved, strobe confirm/session,
stop-all, ungated OFF hand-backs; UI relabelled 9.3.x/67.0 MB
with runtime bundle-truth checker)
(external sha256 required by CLI + format-2 manifest hash chain,
rollback validated-before-delete against the opened bundle,
allowlisted app rows, gateway/HU/symlink/resource caps;
personal-only gating for MCodes/tune/AirPlay, AirPlay source
mismatch disclosed, per-folder `MDECK-NOTICE.txt`). HealthOwlFS
now ships the exact-36 `units.prefs` seed in both bundles
(36 ones/40 zeros over the 76 candidates; asked set = the 36-ECU
registry incl. KAFAS 0x5D and both DMEs; delete the file to
re-discover; presentation stays upstream). MStrobe menu reads
`Strobe (parked only)`, gates still OFF upstream. Host RC bundle
is **10.0.0-rc1** (35,759 B, sha256 `b88e2da5581fc210dda077ee04c1951ddf4dc2804da3e05d1b8e95fae69770f1`,
chain_root `cfd6a1511b876c7c0d0fcc77facf70d816d3b7da28c3a9466eca988647ac9f32`, 65 files, UNSIGNED):
Phase 10 audit-D logic fixes changed the writeops manifest, so
the version bumped — 9.0.0-rc1 is never reused for new content.

Percentages, with denominators (do not blur these):
- Installable candidate exists: **11/11 default connectors
  260-270** present as renumbered upstream payloads in both
  bundles, plus in full only: optional 271 AirPlay (GPL,
  personal-only, source mismatch disclosed), 272 tune options
  3/3 (pick exactly one, personal-only), optional 274 M Apps
  launcher, extras 105 (personal-only)/112/118. **273 Updates
  absent (0/1).**
- Car-proven as this renumbered set on the maintainer's F90: **0/11 (0%)**.
  Upstream pre-renumber reports do not transfer to this set.
- MDeck-native QNX payload: **0/15 connectors (0%)** — no MDeck
  .so/worker compiled; host logic only.
- Write logic built+mock-tested (host): canonical workers+native
  (935 shared parity vectors), writeops `simulate_all` 41 checks,
  audit-D gates/hand-backs fixed (flap probe, DME-only fault
  clear, accent/strobe gating, hand-back always, state only on
  ack/read-back). In the shipped payload the write capability is
  still upstream's (MStrobe gates OFF, MService CBS, MCodes clear
  extra, xDrive extra DSC_G11 unverified, ExhaustOwl 0x12 only,
  tune apps, MTools accent).
- Overall to a car-proven v1 co-install: judgement **60-70%**
  (was 55-65% at Phase 9). Basis for the move: the PC-side risks
  that could have sunk the parked session are materially reduced
  — installer trust/rollback, licence gating with a conditional slim
  bundle, exact-36 scan seed in-payload, canonical gated write
  logic, UI/docs truth-checked (checker ALL PASS). Basis for the
  cap: nothing has touched the car (0/11), HealthOwlFS load on
  W20204I is still unproven, MDeck-native QNX is 0/15 (SDP route
  UNVERIFIED), 273/twin-bank/MStrobe-gates-compiled-in are still
  missing, and the maintainer decisions remain. Tests: **ci.sh 613 +
  bundle/installer 64 = 677** (bundle: test_bundle 16 +
  test_phase10_fix 19 + test_phase10_fix2 20 +
  test_phase10_fix2_licence 9), exit 0; UI checker ALL PASS.

Missing, precisely: 273 Updates (SDP build + signing ceremony;
bundles UNSIGNED, authenticity = out-of-band sidecar hash only);
twin-DME bank-balance in payload (upstream single-DME ships);
MDeck 36-ECU registry presentation/selective modes in payload
(asked set is exact-36, tiles/names are upstream's); MDeck
UI/launcher shell in payload (upstream menus ship; 274 is
CalgonDD's; design screens 01-25 are concept, labelled 9.3.x
slim/full generically — exact bundle truth was 9.3.1-rc1 then, 9.3.17-rc1 now per this
file and the user guide, runtime-cross-checked by the UI checker); MStrobe Park/speed gates compiled in (shipped gates OFF —
parked discipline is the maintainer's until SDP rebuild); HealthOwlFS/
ExhaustOwl load proof on W20204I (staged restart is the proof);
cable-free scan (diagbridge excluded, ENET/gateway-awake needed,
foreign diagbridge refused); DA2E/speed/ignition/engine witness
capture; tune vendor identification; AirPlay in/out (source
unproven, personal-only); QNX SDP 6.5 route (cost/entitlement
UNVERIFIED). Next the maintainer decisions: approve parked install session
(slim default set first, staged without then with HealthOwlFS),
extras/launcher set, tune vendor, AirPlay in/out, hero likeness + whether hero art enters a full/personal bundle (not added; no redistribution licence).

### Historical Phase 9 status

Phase 9 delivered the first canonical installable candidate
9.2.1-rc1 (19,428,697 B, 181 entries, sha256 `19f3ed31...70a63`),
write-capable host workers/writeops, emulator write flows and
independent-QA installer hardening; tests ci.sh 541 + bundle 11 =
552, overall judgement then 55-65%. Phase 10 audits (installer,
licence, UI, logic) found real defects in that candidate; it is
superseded by 9.3.1-rc1 above (via 9.3.0-rc1) and must not be installed. Full
Phase 9 record: `docs/qa-triple-check.md` Phase 9, CHANGELOG.

### Historical Phase 8 status

- **Phase 8 (complete):** delivery summary
  (`docs/delivery-summary.md`) triple-checked line by line by
  independent QA against README/CHANGELOG/roadmap/manifest/payload
  map/parked pack/RELEASE-RC plus mechanical re-measure (478 tests
  re-run, checker ALL PASS, RC bundle rebuilt byte-identical,
  registry/gallery/hero re-measured); allocation/roadmap/hero-round
  wording drift fixed. Team 2 visual QA (`design/QA-PHASE8-UI.md`):
  37 images viewed individually (25 screens + 10 states + hero +
  gallery), 2 terminology defects fixed at source (05 Settings
  AirPlay `Runs alongside` -> `Receiver separate · status only`;
  12 Service breadcrumb/rail `Tools` -> `Service`), checker
  hardened with negative self-test, checker ALL PASS (exact line
  in QA doc), hero v3 kept byte-identical md5 `d18b1203...`
  (likeness UNVERIFIED), gallery regenerated 3800x2430, all other
  renders byte-identical. Team 3 framework hardening
  (`framework/QA-PHASE8-FRAMEWORK.md`): 0 bugs, 0 code changes,
  tests unchanged at 478; new-seed fuzz 20270111+20270112 =
  352,000 cases + extra-surface probe 20270113 = 33,000, 0 bugs;
  bundle rebuild exact 7.0.0-rc1 33,447 B sha256
  `f56f150a...885a53`, 64 entries, UNSIGNED, tamper 4/4 refused;
  coverage identical mdeck 94.64% / grand 94.20%; native parity
  2,839 vectors gcc==clang; licence audit PASS. Build Phases 8/8
  PC cycles complete; installable today still 0%, overall
  45-55% judgement unchanged (basis in delivery summary). See
  `docs/qa-triple-check.md` Phase 8. Nothing on the car.
- **Phase 7 final:** parked-session pack + gap disposition
  (G1–G15, A1–A12, backlog 32; DA2E Park-encoding conflict found, neither
  upstream rule adopted); 12 UI inconsistencies fixed, checker ALL PASS
  incl. terminology/gallery guards, gallery contact sheet + index, hero
  v3 adopted (likeness UNVERIFIED); 478 tests, ci.sh exit 0, coverage
  mdeck 94.64% / grand 94.20% at 478, bundle **7.0.0-rc1** 33,447 B
  sha256 `f56f150a…` reproducible (UNSIGNED), RC install/rollback
  rehearsal from the packaged bundle, fuzz 352,000 ad-hoc + 85,150
  in-suite, native parity 2,839 vectors gcc==clang. Independent QA
  re-ran ci.sh/checker/bundle/parity and fixed stale-version/terminology
  drift (docs/qa-triple-check.md Phase 7). Still nothing on the car:
  PASS-SCAN parked session, QNX SDP host and the maintainer decisions (tune
  vendor, AirPlay GPL, RoadJet, hero) remain the blockers below.
- Three teams (improvement / simple modern UI / framework) + independent
  QA team per area; every claim triple-checked (self, cross-build,
  independent QA) — see `docs/qa-triple-check.md`. QA found and fixed
  real defects: HSFZ frame byte order, inverted menu weights, installer
  trust holes, false touch/contrast claims in mocks.
- Framework host code runs here (Python 3 stdlib + portable C99 host
  parity; no Go/QNX on this box): historically 462 tests green at
  Phase 6 close (superseded by 478 above), ci.sh exit 0 personally
  re-run by coordinator + independent QA; the old coverage figure
  from that era is superseded by the 478-test measurement above. Phase 5: 8 bench scenarios,
  parked-session script, 4 guardrails implemented (SaveDiag upstream
  3 MiB/100 MiB/≤5, correcting earlier 15 MB), emulator screen specs
  + focus checker 25/25 + 10 state screens + day palette, QNX build
  scaffolding with 2,839 C/Python parity vectors (gcc+clang),
  Phase 6: upstream archaeology (docs/phase6-improvement-audit.md),
  parked-session readiness gaps G1-G15, 17 UI inconsistencies fixed
  (checker contrast 36/36), framework adversarial hardening
  (false-evidence soak, foreign-retire refusal, clear re-arm,
  hang/crash caps), historical Phase 6 bundle 6.0.0 reproducible
  (UNSIGNED, internal consistency only; superseded by 7.0.0-rc1
  above), independent QA PASS
  after walkthrough-header fix (docs/qa-phase6-independent.md).
  installer-core, reproducible release rehearsal. QA fixed 9 more
  bug classes. See docs/bench-scenarios.md, docs/parked-session.md,
  design/SCREEN-SPECS.md, framework/PHASE5-FRAMEWORK.md. E2E demo:
  inventory→plan→dry-run→stage→verify→publish→rollback→crash-recovery
  on synthetic HU, foreign byte-identical. Payload policy: MIT
  placeholders 260–270/272/273, AirPlay 271 notice-only (GPL excluded),
  NBT-AAD excluded. Soak: 50×36-ECU scans identical pattern; lease
  contention max 1 holder. `--apply` refused; no car connection.
- Independent QA found+fixed 10 bug classes Phase 3 (fail-open gate
  clock, journal path escape moving foreign folders, nested-scan lease
  release, staging structural tamper, HSFZ duplicate poisoning, etc.);
  cycle 3 fixed staging TOCTOU + 8 fuzz-found crashes. Key-row height
  stays upstream-proven 36px; >=76px mock targets are visual padding
  until parked tap proof exists.
- QNX payload still cannot build here: no licensed SDP 6.5, no BMW
  framework libs (proprietary, absent by design). Remainder list in
  `framework/README.md`; code structured so that step is mechanical.
- Installer zips in `inputs/` static-inspected, never executed.
  CalgonDD sha256 `a307e182…`; iDriveDeck `6b19b0af…` verified against
  the maintainer's Drive copy (arm64 entry corrupt upstream, x64 fine).
- Car gates before any install: gateway PASS-SCAN probe
  (HU→ZGW 0x10→KOMBI 0x60/BDC 0x40/DMEs 0x12+0x13), read-only foreign
  plugin inventory, baseline diagnostics pull, module mileages recorded
  before unplugging anything (tamper dot). PASS-CLUSTER separate.
- Hero car: Phase 12 design screens use the maintainer-supplied PNGWing F90
  lineart (2021 LCI, not his 2019 pre-LCI; likeness UNVERIFIED,
  the maintainer judges) as reference/personal art only — no redistribution
  licence, gitignored source/derived art, out of slim/full bundles
  and public export, full inclusion not added pending the maintainer's call.
  The programmatic v3 car (Phase 7) remains the bundle/public
  fallback and the shipped car picture.
