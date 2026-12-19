# Roadmap — MDeck Suite

Gates are hard: a phase does not start until its gate passes. Read-only by
default throughout; write features parked + speed-0 + per-output hand-back,
or excluded.

**Two numbering systems, renamed at Build Phase 7 QA to end the clash:**
*Build Phases 1–8* are the PC build cycles (8/8 done; nothing on
the car); Phases 9-19 (write-capable build, installable candidate,
audit-fix integrations, hero artwork) are also done PC-only,
below; current candidate is 9.3.17-rc1 (Phase 19 FINAL, end of file).
*Car Phases A–B* are the on-car stages that follow (formerly called
"Phase 6 parked / Phase 7 drive" in this file — same gates, new names,
history below unchanged in substance).

## Build Phase 1 — Audit + design (done 2026-12-13)
Clones pinned, licences verified, dedupe, F90 profile, UI mocks,
installer binaries static-inspected. OwlDrive folded in as third input.
Gate out: the maintainer named it MDeck Suite, approved host building; iDriveDeck
installer hash reconciled against Drive copy.

## Build Phase 2 — Manifest + UI + framework host build (done 2026-12-13, PC only)
- One design system (design/DESIGN.md) across deduped app set; AirPlay/
  NBT-AAD rows status-only, never toggles.
- BoostDeck base + twin-DME bank-balance; ShiftDeck + gear display
  (S63 rev cap); MLaunch; MCodes shell + EngineCodes descriptions +
  Health Owl scan design rebuilt to F90 spec (36 ECUs, KAFAS 0x5D,
  no learned-skip, 0x78 extends deadline, VIN masked, HSFZ-only).
- MTools sole accent owner; MStrobe gates compiled IN (Park/speed-0,
  per-step check, FLM01/BDC corrections, hand-back).
- Adopt OwlDrive simulated-ECU test harness with F90 fixtures (36 ECUs,
  twin DME, KAFAS timeout, late replies).
Done: v1 manifest + registry, 9 touch-first screens, framework host
code with 94 tests green, triple-check QA (docs/qa-triple-check.md).
Gate out: QNX build path decided (licensed SDP host vs upstream
binaries); the maintainer decisions — tune vendor, AirPlay GPL in/out, RoadJet,
hero-car artwork route. No car contact.

## Build Phase 3 — Deep build cycles (done 2026-12-13, PC only)
F90 logic (bank-balance/scan/clear/strobe gates), 13 touch screens +
hero car 7 rounds, staging/publish/crash-recovery/rollback rehearsed
on synthetic HU, lease/HSFZ fault injection, independent QA 10 bug
classes fixed, fuzz + TOCTOU cycle. 251 tests green, ci.sh exit 0,
94.4% line coverage, touch 13/13 + contrast 30/30 checker pass.
Remaining gate: dry-run against recorded car plugin inventory
(read-only pull from the maintainer's HU); QNX build path; the maintainer decisions —
tune vendor, AirPlay GPL in/out, RoadJet, hero artwork.

## Build Phase 4 — Payload map + installer UX + E2E (done 2026-12-13, PC only)
Payload map 260–274 (A=0 stageable-today, B=12 QNX-compile, C=1 AirPlay
GPL-separate, D=0 in-block (NBT-AAD outside the block), E=2 reserved), user guide draft, installer + first-run
touch mocks (checker 18/18+7/7+26/26+32/32), E2E installer demo on
synthetic HU, payload policy, soak/fuzz, QNX-PORT turnkey checklist.
293 tests green, ci.sh exit 0, 95.6% coverage, QA 9 bug classes fixed.
Gate out unchanged: QNX build host, the maintainer decisions, PASS-SCAN probe.

## Build Phase 5 — Bench / emulator readiness (done 2026-12-13, PC only)
8 bench scenarios + PASS-SCAN verdict, parked-session script, guardrails
implemented, emulator screen specs/focus/state screens, QNX scaffolding
+ portable C parity (2,839 vectors), installer-core, reproducible
release rehearsal, security fuzz. checker ALL PASS, QA 9 bug classes fixed. Real IDE-emulator/QNX
compile still needs licensed SDP host; gate to Car Phase A unchanged
(PASS-SCAN parked probe). (Test count at this phase was later
superseded; current count is in Build Phase 7 below.)

## Build Phase 6 — Archaeology + hardening (done 2026-12-13/14, PC only)
Upstream archaeology, parked-readiness gaps G1–G15, 17 UI
inconsistencies fixed, framework adversarial hardening, historical
rehearsal bundle. Independent QA PASS. No car contact.

## Build Phase 7 — Final: parked pack + UI polish + RC (done 2026-12-13/14, PC only)
Parked-session pack (Session 1 read-only checklist) + gap disposition
G1–G15/A1–A12/backlog 32 + DA2E conflict finding; 12 UI fixes, checker
ALL PASS with terminology/gallery guards, gallery + hero v3
(likeness UNVERIFIED); 478 tests, ci.sh exit 0, coverage mdeck
94.64% / grand 94.20% at 478, bundle 7.0.0-rc1 reproducible
(UNSIGNED), RC rehearsal from packaged bundle, fuzz 352k + 85,150,
native parity 2,839 gcc==clang. Independent QA PASS.
Gate out unchanged: PASS-SCAN parked session (Car Phase A), QNX SDP
host, the maintainer decisions — tune vendor, AirPlay GPL, RoadJet, hero.

## Build Phase 8 — Delivery summary + QA (done 2026-12-13/14, PC only)
Delivery summary for the maintainer (`docs/delivery-summary.md`: host-proven vs
not-done, honest percentages with denominators, decisions, Session 1
plan, verification appendix) + independent QA triple-check of every
claim (mechanical re-measure: 478 tests, checker ALL PASS, RC bundle
rebuilt byte-identical; allocation/hero-round wording drift fixed —
see `docs/qa-triple-check.md` Phase 8). Team 2 visual QA
(`design/QA-PHASE8-UI.md`): 37 images viewed (25+10+hero+gallery),
2 terminology defects fixed at source (05 AirPlay 'Receiver
separate · status only'; 12 breadcrumb/rail 'Service'), checker
hardened with negative self-test and ALL PASS, hero v3 byte-identical
md5 `d18b1203...` likeness UNVERIFIED, gallery regenerated
3800x2430, other renders byte-identical. Team 3 framework hardening
(`framework/QA-PHASE8-FRAMEWORK.md`): 0 bugs, 0 code changes, tests
unchanged 478, new-seed fuzz 352,000 (20270111/20270112) + 33,000
probe (20270113) 0 bugs, bundle rebuild exact 7.0.0-rc1 33,447 B
sha256 `f56f150a...885a53` 64 entries UNSIGNED tamper 4/4 refused,
coverage identical mdeck 94.64% / grand 94.20%, parity 2,839
gcc==clang, licence audit PASS. Build Phases 8/8 PC cycles complete;
installable today still 0%, overall 45-55% judgement unchanged.
No new car claims.
Gate out unchanged: PASS-SCAN parked session (Car Phase A), QNX SDP
host, the maintainer decisions — tune vendor, AirPlay GPL, RoadJet, hero.

## Car Phase A — Parked car test (the maintainer present, charger on; formerly roadmap "Phase 6")
Pre-gates: gateway-reachability probe PASS-SCAN (HU→ZGW→KOMBI/BDC/DMEs,
3 runs vs external baseline), baseline Pull diagnostics, module mileages
recorded, nothing unplugged. PASS-CLUSTER separate: nav/service/cluster
features stay blocked until that passes too.
Install candidate 9.3.17-rc1 slim default set only (Phase 19 FINAL; staged without then with HealthOwlFS, write apps parked discipline, MStrobe gates OFF upstream, sidecar sha256 verified first). Verify menus, exact-36 scan vs ProTool 36-ECU list,
NBT-AAD foreign via NBTApps, detection-only, untouched. Gate: rollback demonstrated before drive test.

## Car Phase B — Drive test (formerly roadmap "Phase 7")
Gauges/shift readability, gateway lease behaviour with NBT-AAD running,
step-aside for PDC/reverse. No write features in motion, ever.
Gate: the maintainer sign-off.

## Later / excluded from v1
Single-launcher shell (v2 architecture on proven workers; connector 274 reserved);
Tuning Owl after twin-DME validation (its cyl 5–8 misfire reads wrong
DME today); xDrive write (best gating seen, still excluded v1);
Exhaust flap (ungated upstream — rebuild gated or drop); HUD gauges
(unavailable with NBT-AAD); second Android Auto path (never).

## Phase 9 — Write-capable build + installable candidate (done 2026-12-14, PC only)

the maintainer direction: build, don't go read-only. Native workers 260-269+272
(862 parity vectors), framework writeops + installer GUI, emulator
25+10 tap-through with 19 write frames, host bundle 9.0.0-rc1, and
the canonical installable candidate **9.2.1-rc1** (renumbered
upstream MIT payloads; supersedes 9.2.0-rc1/9.1.x after independent
QA installer hardening). Tests ci.sh 541 + bundle 11 = 552.
Car-proven 0%, MDeck-native QNX 0%. Car Phase A is now: the maintainer approves
parked install session + candidate set + tune vendor + AirPlay,
then INSTALL.md in the bundle (framework hash check, inventory,
backup, install default 260-270, NBT-AAD check, rollback rehearsal).
Write features in payload are upstream's (MStrobe gates OFF);
MDeck gated write logic is host-built+mock-tested until SDP build.
(Superseded by Phase 12 9.3.9-rc1 below; do not install 9.2.1/9.3.0/9.3.1/9.3.2/9.3.3.)


## Phase 10 — Audit-fix integration (done 2026-12-14, PC only)

Four auditors (installer, licence, UI, logic) + fix teams +
integration + FIX2 re-audit fixes. Canonical bundles
**9.3.1-rc1 slim** (8,900,824 B, 128 entries, sha256 `80bd11f3eb0af99b10e6b569856a16f11caca1f0ea1b2c7bbb19b2ec6fbef198`,
conditional default 260-270, not 'clean') and **9.3.1-rc1 full**
(18,700,554 B, 215 entries, sha256 `043564efc2808f83a80ea995f8ade7f19295c161a75bceea6ceb4887844187cd`, personal-only as a
whole); sidecars verify, builder verify 0, rebuild byte-identical
both. Supersedes 9.3.0-rc1/9.2.1-rc1 (evidence only). Exact-36
`units.prefs` seed ships in both. Installer trust/rollback and
licence gating fixed incl. FIX2 residuals; write logic
canonicalised in workers+native (935 parity vectors,
simulate_all 41 checks); UI/docs truth-checked (9.3.x/67.0 MB
runtime bundle-truth checker), checker ALL PASS.
Host RC bumped to **10.0.0-rc1** (writeops manifest changed;
9.0.0-rc1 never reused). Tests ci.sh 613 + bundle/installer 64 =
677 exit 0. Candidate 11/11, car-proven 0/11, MDeck-native QNX
0/15, overall judgement **60-70%** to car-proven v1 (basis:
PC-side installer/licence/logic/scan risks reduced; car proof,
HealthOwl load, SDP/native, 273/twin-bank/gated-Strobe and the maintainer
decisions remain — README Phase 10 truth). Car Phase A gate
unchanged: the maintainer approves parked session + slim set + staged
HealthOwlFS restart; tune vendor/AirPlay/launcher/extras/hero
decisions still his. Nothing on car/pushed/authors.

## Phase 11 — Teams + auditors + fix integration (done 2026-12-14, PC only)

3 improvement teams, 4 independent auditors (installer/licence/
UI/logic on 9.3.1-rc1), 3 fix teams, integration. Canonical
**9.3.3-rc1 slim** (8,907,389 B, 120 entries, sha256 `c48cc32e063f691724f767aa200c7aad8b9488d23f171e5d95c56215b3848e4e`, conditional) + **full** (18,718,613 B, 215 entries, sha256 `aa5e7c58a87679bbae0634defba12c3860a9c6ba203bace879c8a4d5390055c7`,
personal-only); supersedes 9.3.2/9.3.1/9.3.0/9.2.1-rc1
(evidence only, installer refuses superseded). Signing:
Ed25519 verify-only in installer, bundles still UNSIGNED, no
key created. Logic parity **1,016 vectors**; UI day 25/25,
states 38, focus census 106. Tests ci.sh **667 tests exit 0** (invariants + native 2,839 + workers **1,016 parity vectors** gcc/ASan+UBSan) + bundle/installer **99/99** (16+19+20+9+16+19) = **766**; UI checker **ALL CHECKS PASS** (HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36 night + 36/36 day, focus 25/25, state focus 99/99 +6 redirect +20 N/A = 125, state dims 38/38, grid/focus-pixel 50/50/font-floor/terminology/gallery/self-test).
Percentages: candidate **11/11**, car-proven **0/11**, MDeck-native QNX **0/15**, overall judgement **60-70%** to car-proven v1 — unchanged band, not raised: Phase 11 removed PC-side audit blockers (installer streaming caps/rollback-preserve/identity pinning, licence attribution/slim surplus, logic Highs, UI truth) which reduces parked-session failure modes, but added no car proof and no native payload; cap remains 0/11, HealthOwlFS W20204I load unproven, SDP/native 0/15 UNVERIFIED, 273/twin-bank/MStrobe-gates-compiled-in missing, the maintainer decisions (parked session, extras/launcher, tune vendor, AirPlay, hero).
Car Phase A gate unchanged: the maintainer approves parked session + slim
set + staged HealthOwlFS; tune/AirPlay/launcher/extras/hero
decisions his. Record `docs/phase11-integration.md`.
Nothing on car/pushed/authors.

## Phase 12 — Teams + auditors + fix + hero + re-audit + Fix2 + FINAL INTEGRATION2 (done 2026-12-14, PC only)

3 improvement teams, 4 independent auditors (installer/licence/
UI/F90 logic on 9.3.3-rc1), 3 fix teams, hero-artwork team,
integration, 4 re-auditors, Fix2 framework/F90/UI (FLM01
car-proven map baked, map tier only), FINAL INTEGRATION2. Canonical **9.3.9-rc1 slim** (8,931,691 B, 120 entries, sha256 `fe0b71a6bf40ac5d7588238cb98a2a695117d31dce90cbc22622b9901c291ea1`, conditional
default 260-270, not clean) + **full** (18,743,910 B, 215 entries, sha256 `bdcf3e7884690deed1b4731b806b81c821eca9061e4edc7830e208bd653f090b`, personal-only);
supersedes 9.3.7/9.3.6/9.3.5/9.3.4/9.3.3/9.3.2/9.3.1/9.3.0/9.2.1-rc1
(evidence only, installer refuses superseded installs, rollback
with own bundle allowed 9.3.0-9.3.7). Sidecars OK, builder
verify 0, rebuild byte-identical both at integration. Host RC
**12.0.1-rc1** (36,657 B, UNSIGNED). Parity logic 2,839 total /
2,663 unique, workers 1,261 / 971. Hero artwork: the maintainer-supplied PNGWing F90 lineart implemented design-only (screens 01/11/21/25, hero-car, states/gallery) as reference/personal art — **no redistribution licence**, depicts 2021 **LCI not pre-LCI**, likeness **UNVERIFIED**; source/derived art gitignored (`design/hero-src/`, `design/hero-art/`), **out of slim and full bundles and the public export**, builder hash-pins the original programmatic car picture so hero art cannot enter a bundle silently; full/personal inclusion **not added**, the maintainer decision pending (`design/HERO-LICENCE.md`). NBT-AAD/Android Auto is **foreign via NBTApps, detection-only**: MDeck never installs/updates/removes/renumbers/manages it, ships no second Android Auto path and no HUD/cluster sender, diagnostics HSFZ-only.
Tests ci.sh **750 tests exit 0** (invariants + native logic **2,839 total / 2,663 unique** + workers **1,261 total / 971 unique** parity vectors gcc/ASan+UBSan) + bundle/installer **137/137** (16+19+20+9+19+16+15+13+10) = **887**; UI checker **ALL CHECKS PASS** (HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36 night + 36/36 day, focus 25/25, state focus 99/99 +6 redirect +20 N/A = 125, state dims 38/38, hero band, grid/focus-pixel 50/50/primary-fill 56/56/font-floor/terminology/gallery/self-test).
Percentages: candidate **11/11**, car-proven **0/11**, MDeck-native QNX **0/15**, overall judgement **60-70%** to car-proven v1 — unchanged band, not raised: Phase 12 closed host-side installer/licence/UI/F90-logic audit findings and parity blind spots, which reduces parked-session failure modes, but added no car proof and no native payload; cap remains 0/11, HealthOwlFS W20204I load unproven, SDP/native 0/15 UNVERIFIED, 273/twin-bank/MStrobe-gates-compiled-in missing, the maintainer decisions (parked session, extras/launcher, tune vendor, AirPlay, hero).
Car Phase A gate unchanged: the maintainer approves parked session + slim
set + staged HealthOwlFS; tune/AirPlay/launcher/extras/hero
(incl. full-bundle hero inclusion, not added) decisions his.
Record `docs/phase12-integration.md`.
Nothing on car/pushed/authors.

## Phase 13 — Teams + auditors A-D + fixes + slim-conditional + INTEGRATION (done 2026-12-14, PC only)

Canonical **9.3.10-rc1 slim** (8,862,743 B, 120 entries, sha256
`f00c1730000d13ebe9f2429a77e9f69408167f372cee9481e8a3f17ab0c9f6a1`,
conditional default 260-270, not clean; motif-free art +
iDriveDeck source-sourced manifest/DescFile) + **full**
(18,638,237 B, 215 entries, sha256
`72e8b1f2e6d7af7b7bebf6e3596a848b21220f0df6b8cbddb3ff5ed0e3f0092b`,
personal-only); supersedes 9.3.9 and older (evidence only,
rollback with own bundle allowed 9.3.0-9.3.9). Host RC
**13.0.0-rc1** (36,937 B, UNSIGNED). Parity logic 2,839/2,663,
workers 1,274/980. Tests ci.sh **791 exit 0** + bundle **147/147**
= **938**; signing **9/9**; UI checker **ALL CHECKS PASS**
(9.3.10/18.6 MB/66.9 MB/AirPlay 2.5 MB relabel + re-render).
Percentages: candidate **11/11**, car-proven **0/11**,
MDeck-native QNX **0/15**, overall **60-70%** unchanged.
A13-A2 signing counter allocation is the maintainer's decision (blocking
ceremony). Export re-prepared + audited locally, NOT pushed;
`framework/installer-exe/` excluded from export, untouched here.
NBT-AAD foreign via NBTApps, detection-only.
Record `docs/phase13-integration.md`. Nothing on car/pushed/authors.

## Phase 14 — Teams + auditors A-D + fixes + slim narrowing + INTEGRATION (done 2026-12-14, PC only)

Canonical **9.3.11-rc1 slim** (8,871,416 B, 120 entries, sha256
`039d6d42552b1643d4ec1c0a8dd9f88c8407e5e89dacef22710e953b8a072891`,
conditional default 260-270, not clean; SportDeck/RoadJet
manifest/DescFile/images source-sourced/generated, slim
inference 4 lib/worker files) + **full**
(18,646,956 B, 215 entries, sha256
`0a9b1e3ea08d67a8a0f91daeab687085295d3e121efe66360a896541d53d9a9b`,
personal-only); supersedes 9.3.10 and older (evidence only,
rollback with own bundle allowed 9.3.0-9.3.10). Host RC
**14.0.0-rc1** (36,936 B, UNSIGNED). Parity logic 2,839/2,663,
workers 1,358/1,026. Tests ci.sh **847 exit 0** + bundle **164/164**
= **1011**; signing **26/26**; porter **6/6**; UI checker
**ALL CHECKS PASS** x3 (9.3.11 relabel + re-render, rounded
sizes unchanged). Percentages: candidate **11/11**, car-proven **0/11**,
MDeck-native QNX **0/15**, overall **60-70%** unchanged.
Signing counter allocation is the maintainer's decision (blocking
ceremony). Export re-prepared + audited locally, NOT pushed;
`framework/installer-exe/` excluded from export, untouched here.
NBT-AAD foreign via NBTApps, detection-only.
Record `docs/phase14-integration.md`. Nothing on car/pushed/authors.

## Phase 15 — Audits A-D + teams 1/2/3 + INTEGRATION (done 2026-12-14, PC only)

Canonical **9.3.12-rc1 slim** (8,873,902 B, 120 entries, sha256
`b333ef91b92ca8affecb2341237c14f0e8e1d6a5ca00fb9012e38ccc764f28a0`,
conditional default 260-270, not clean; five Cal image packs
source-generated after visual QA, Liberation Sans disclosed,
slim carved 33 -> 28, inference 4 lib/worker files) + **full**
(18,649,825 B, 215 entries, sha256
`56a2f1e47c3ef1c81e283b97030c7004b7ed4846ed9201984f6a6d516d6e511e`,
personal-only); supersedes 9.3.11 and older (evidence only,
rollback with own bundle allowed 9.3.0-9.3.11). Host RC
**15.0.0-rc1** (36,930 B, UNSIGNED). Parity logic 2,839/2,663,
workers 1,358/1,026. Tests ci.sh **865 exit 0** + bundle **179/179**
= **1044**; signing **37/37**; porter **9/9**; UI checker
**ALL CHECKS PASS** (9.3.12 relabel + re-render, rounded
sizes unchanged). Percentages: candidate **11/11**, car-proven **0/11**,
MDeck-native QNX **0/15**, overall **60-70%** unchanged.
Signing counter allocation is the maintainer's decision (blocking
ceremony). Export re-prepared + audited locally, NOT pushed;
`framework/installer-exe/` excluded from export, untouched here.
NBT-AAD foreign via NBTApps, detection-only.
Record `docs/phase15-integration.md`. Nothing on car/pushed/authors.

## Phase 16 — Teams 1/2/3 + INTEGRATION (done 2026-12-14, PC only)

Canonical **9.3.13-rc1 slim** (8,904,574 B, 120 entries, sha256
`5e35578615e37dabe51dd8e1376c2a6d5fb491d271e6cb7b2c72fbe766ad5a48`,
conditional default 260-270, not clean; MBoost/MShift image packs
source-generated, MStrobe partial 20/26, per-pack exact font
disclosure, slim carved 28 -> 26, inference 4 lib/worker files)
+ **full** (18,680,503 B, 215 entries, sha256
`2fd7935d8101461b06527a43113bdaef9b858823314450f7a3e8d34eaae71df8`,
personal-only); supersedes 9.3.12 and older (evidence only,
rollback with own bundle allowed 9.3.0-9.3.12). Host RC
**15.0.0-rc1** (36,930 B, UNSIGNED, unchanged). Parity logic
2,839/2,663, workers 1,358/1,026. Tests ci.sh **878 exit 0** +
bundle **196/196** = **1074**; signing **40/40**; porter
**10/10**; UI checker **ALL CHECKS PASS** (9.3.13 relabel +
re-render, full 18.7 MB / default 67.0 MB rounded). Percentages:
candidate **11/11**, car-proven **0/11**, MDeck-native QNX
**0/15**, overall **60-70%** unchanged. Signing counter
allocation and export push are the maintainer's decisions, as is
installer-exe distribution intent. Export re-prepared + audited
locally, NOT pushed. Windows installer-exe `framework/installer-exe/MDeck-Installer-9.3.13-rc1.exe` (15,839,744 B, sha256 `04c6c925167f74d806481eb9f60b1471e5f8f8714db59546ee6da05972ad3f4f`, UNSIGNED) now exists as a separate scope and embeds the then-canonical 9.3.13-rc1 slim bundle byte-identically (superseded at Phase 17 integration); RB17-01 (its conditional/not-clean notice surface + Go-dependency licence text) is still open in that exe scope -- do not hand the exe to anyone until it is fixed there (`docs/phase17-fix2-licence.md`). NBT-AAD foreign via
NBTApps, detection-only. Record `docs/phase16-integration.md`.
Nothing on car/pushed/authors.

## Phase 17 — Teams 1/2/3 + audits A-D + fixes 1/2/3 + INTEGRATION (done 2026-12-14, PC only)

Canonical **9.3.14-rc1 slim** (8,904,002 B, 120 entries, sha256
`5d165d0998ee9b49aa5dae23fa05d6e7eb4d35f607eafb37dbae07c69a9c50e0`,
conditional default 260-270, not clean; MShift 55950 + SaveDiag
55998 MDeck art, RB16-01 scoped font wording, slim carved 26
unchanged, inference 4 lib/worker files)
+ **full** (18,679,909 B, 215 entries, sha256
`e2e4127c2dea28b2692a636ed4cf8c5f5c05190f1b0c29debf08d1073f66ed06`,
personal-only); supersedes 9.3.13 and older (evidence only,
rollback with own bundle allowed 9.3.0-9.3.13). Host RC
**17.0.1-rc1** (37,080 B, UNSIGNED; re-audit RD17-01 manifest
text, 17.0.0-rc1 never reused, 16 skipped).
Parity logic 2,843/2,666, workers 1,411/1,052. Tests ci.sh
**913 exit 0** + bundle **224/224** = **1137**; signing
**45/45**; porter **10/10**; UI checker **ALL CHECKS PASS**
(9.3.14 relabel + re-render, rounded sizes unchanged).
Percentages: candidate **11/11**, car-proven **0/11**,
MDeck-native QNX **0/15**, overall **60-70%** unchanged.
Signing counter allocation and export push are the maintainer's decisions,
as is installer-exe distribution intent. Export re-prepared +
audited locally, NOT pushed. Windows installer-exe `framework/installer-exe/MDeck-Installer-9.3.13-rc1.exe` (15,839,744 B, sha256 `04c6c925167f74d806481eb9f60b1471e5f8f8714db59546ee6da05972ad3f4f`, UNSIGNED) exists as a separate scope and embeds the superseded 9.3.13-rc1 slim bundle byte-identically; RB17-01 (its conditional/not-clean notice surface + Go-dependency licence text) is still open in that exe scope -- do not hand the exe to anyone until it is fixed there (`docs/phase17-fix2-licence.md`). NBT-AAD foreign via
NBTApps, detection-only. Record `docs/phase17-integration.md` + re-audit fix
`docs/phase17-reaudit-fix.md` (RD17-01..04, RA17AB-01;
shipped bundle bytes unchanged, no rebuild).
Nothing on car/pushed/authors.

## Phase 18 — Teams 1/2/3 + audits A-D + fixes 1/2 + INTEGRATION (done 2026-12-14, PC only)

Canonical **9.3.15-rc1 slim** (8,905,600 B, 120 entries, sha256
`c9140efb63ac1706d7db6930b0815c040c271b155df390ac0ea3ab619d90b71d`,
conditional default 260-270, not clean; A18A-05/06/07 installer
fixes + playfair GPL-3.0 field, slim carved 26 unchanged,
inference 4 lib/worker files)
+ **full** (18,681,506 B, 215 entries, sha256
`329a87c89d4e1da151a90c6577b2c42f6c938a4ffb55116eb2f020cb16bb15e4`,
personal-only, do not redistribute); supersedes 9.3.14 and older
(evidence only, rollback with own bundle allowed 9.3.0-9.3.14;
never reuse 9.3.14). Host RC **18.0.0-rc1** (37,072 B,
UNSIGNED; manifest phase 18, 17.0.1-rc1 never reused).
Parity logic 2,843/2,666, workers 1,411/1,052. Tests ci.sh
**945 exit 0** + bundle **229/229** = **1174**; signing
**45/45**; porter **10/10**; UI checker **ALL CHECKS PASS**
(9.3.15 relabel + re-render, rounded sizes unchanged).
Percentages: candidate **11/11**, car-proven **0/11**,
MDeck-native QNX **0/15**, overall **60-70%** unchanged.
Signing counter allocation and export push are the maintainer's decisions,
as is installer-exe rebuild/distribution intent. Export
re-prepared + audited locally, NOT pushed. Windows
installer-exe `framework/installer-exe/MDeck-Installer-9.3.14-rc1.exe` (15,853,056 B, sha256 `2e6f869d93d5d5302bbfd3c9e20f808332c27b0c5c7ce0dcd73cd3b0dbc12691`, UNSIGNED) is a separate scope, untouched here, and embeds the superseded 9.3.14-rc1 slim bundle byte-identically; rebuild against 9.3.15-rc1 needed there, A18A-01/02/03 + RB17-01 gated in that exe scope -- do not hand the exe to anyone until it is fixed there (`docs/phase18-fix1.md`). NBT-AAD foreign via
NBTApps, detection-only. Record `docs/phase18-integration.md`.
Nothing on car/pushed/authors.

## Phase 19 — Teams 1/2/3 + audits A-D + fixes 1/2/3 + INTEGRATION + re-audits + Fix2-cycle + FINAL INTEGRATION (done 2026-12-14, PC only)

Canonical **9.3.17-rc1 slim** (8,913,996 B, 120 entries, sha256
`c5b2379d396fee8300916d3af0a130e4a3fcfafca96212a5a2d3d0ce5f1803bb`,
conditional default 260-270, not clean; A19A-01/02/03 +
Fix2-cycle R19AB-02/03 installer fixes + signing container
mirror, slim carved 26 unchanged,
inference 4 lib/worker files)
+ **full** (18,689,911 B, 215 entries, sha256
`51050b3099ed6e7da99ac83263758a25886d7285594ccd568b7dfb803ee9225e`,
personal-only, do not redistribute); supersedes 9.3.16 and older
(evidence only, rollback with own bundle allowed 9.3.0-9.3.16;
never reuse 9.3.16). Host RC **19.0.1-rc1** (37,070 B,
UNSIGNED; manifest phase 19, patch bump for RCD19-04/05,
19.0.0-rc1/18.0.0-rc1 never reused).
Parity logic 2,843/2,666, workers 1,411/1,052. Tests ci.sh
**1030 exit 0** + bundle **243/243** = **1273**; signing
**53/53**; porter **10/10**; UI checker **ALL CHECKS PASS**
(9.3.17 relabel + re-render, rounded sizes unchanged;
Fix2-cycle R19AB/RCD19 residuals closed).
Percentages: candidate **11/11**, car-proven **0/11**,
MDeck-native QNX **0/15**, overall **60-70%** unchanged.
Signing counter allocation and export push are the maintainer's decisions,
as is installer-exe rebuild/distribution intent. Export
re-prepared + audited locally, NOT pushed. Windows
installer-exe `framework/installer-exe/MDeck-Installer-9.3.15-rc1.exe` (15,991,296 B, sha256 `789e4a6756e29a58863a135e181571b50d9e87f546e1fd916c2bdc733caecd5d`, UNSIGNED) is a separate scope, untouched here, and embeds the superseded 9.3.15-rc1 slim bundle byte-identically; rebuild against 9.3.17-rc1 needed there, A18A-01/02/03 + RB19-03 gated in that exe scope (RB17-01 notice substance fixed in that exe) -- do not hand the exe to anyone until it is fixed there. NBT-AAD foreign via
NBTApps, detection-only. Record `docs/phase19-integration.md`.
Nothing on car/pushed/authors.
