# Changelog

## 2026-12-19 — native apps status
- Gauges 0.8.14 / Shift 0.3.9 / Engine Codes 0.6.4 merged and
  released as NBTFoundry catalogue beta builds (PR #24).
- Current source: Gauges 0.8.16, Shift 0.3.12, Engine Codes 0.6.5,
  MStrobe 0.4.7 (personal, not catalogue); car tests pending for
  the newer builds, catalogue pins update after car test.
- Manager diag-tunnel PR #11 approved, car log pending test kit;
  connection-mode PR #16 open.
- Added docs/native-apps.md. Sanitized export re-audited
  (no VIN/logo/catalogue/private libs/keys).

## 2026-12-14 — Phase-UI MBoost/MShift redesign: bundle 9.3.31-rc1, exe 9.3.36-rc1

MBoost gauge + MShift dial redesigns integrated from
`framework/installable-routes/assets/phase-ui/` (zips+paks,
input-pinned with both generators; clone MBoost/MShift pak
pins removed). 55998/59000/55950 builder overlays preserved.
Provenance: paks no longer clone-sourced, zips no longer
Phase 16; census cal-source-generated 7 -> 9 (7 zips + 2
paks), carved unchanged 26 slim / 53 full; header 55997
upstream art retained (existing trademark residual).
MApps (274) paks untouched, old art, disclosed in full.
Slim 9,322,463 B/120 sha256
`30e6aa8607db0a389a948b208b1a0b477b67439791aee0ff91b4d5018c10daaa`;
full 19,125,076 B/215 sha256
`895e1d898da67064d047f173d0439af384adb98a9d0af7eda2798eaf9d8fabb6`;
builder verify [] both. Exe `MDeck-Installer-9.3.36-rc1.exe`
16,602,112 B sha256
`9bd0f032c9603dba2e8d0b7de73cabe35ed55aae7fde759e6b354585987c93ae`
embeds the 9.3.31 slim; superseded 9.3.35 exe removed.
Art not car-proven until the maintainer tests gauges/dials on the F90.

## 2026-12-14 — Phase 19 FINAL INTEGRATION: 9.3.17-rc1 (PC only)

Re-audits AB/CD + Fix2-cycle (`docs/phase19-fix2-cycle.md`)
integrated; final section in `docs/phase19-integration.md`.
Canonical slim 8,913,996 B/120 sha256 `c5b2379d396fee8300916d3af0a130e4a3fcfafca96212a5a2d3d0ce5f1803bb`
(conditional default 260-270, not clean; census unchanged
slim carved 26, inference 4) + full 18,689,911 B/215
sha256 `51050b3099ed6e7da99ac83263758a25886d7285594ccd568b7dfb803ee9225e` (personal-only, do
not redistribute), both UNSIGNED; supersedes 9.3.16-rc1 and
older (evidence only, rollback with own bundle
9.3.0-9.3.16; never reuse 9.3.16). Fix2-cycle
bundle-affecting: R19AB-02 holder forms (inner-tag+space,
data_connector_id, generic id=, unclosed holders),
R19AB-03 CLOCK$ nested-pack + invariant folder-notice
parity; R19AB-01 export re-audit pattern exclusion,
R19AB-04 stale labels. Logic: RCD19-04 release_condition
forged-step crash, RCD19-05 StrobeGate clock domain.
Design: RCD19-01 legacy render/HTML retired+guarded,
RCD19-02 tap? qualification, RCD19-03 checker
escape/entity unit forms. Host RC 19.0.1-rc1 (37,070 B,
sha256 `d587154d5c85d74ae2ade0b46fd316c46d816a1676a64a2ec7dc6426c885b741`,
UNSIGNED; manifest phase 19, patch bump for RCD19-04/05,
19.0.0-rc1 never reused). Tests ci.sh 1030 +
bundle/installer 243 = 1273; signing 53/53; porter 10/10;
UI checker ALL CHECKS PASS; sidecars 35/35; rebuild
byte-identical across PYTHONHASHSEED; synthetic
install/rollback foreign NbtAad/NBTApps byte-identical;
superseded matrix install-load OK exactly 9.3.17 slim+full,
rollback-load OK 34, 9.2.1 format-1 refuses. Candidate
11/11, car-proven 0/11, MDeck-native QNX 0/15, overall
60-70% unchanged. Export re-prepared + audited locally,
NOT pushed. `framework/installer-exe/` untouched (separate
scope): `MDeck-Installer-9.3.15-rc1.exe` (15,991,296 B,
sha256 `789e4a6756e29a58863a135e181571b50d9e87f546e1fd916c2bdc733caecd5d`)
embeds the superseded 9.3.15-rc1 slim; rebuild against
9.3.17-rc1 needed there, A18A-01/02/03 + RB19-03 gated
(RB17-01 notice substance fixed in that exe), do not hand
exe to anyone. Nothing on car/pushed/authors; NBT-AAD
foreign detection-only; hero personal-use out of
bundles/export.

## 2026-12-14 — Phase 19 INTEGRATION: 9.3.16-rc1 (PC only)

Teams 1/2/3 + audits A-D + fixes 1/2/3 integrated + independent
reaudit probes (`docs/phase19-integration.md`). Canonical slim
8,912,504 B/120 sha256 `a56887deeb56514f1d4043731324b1f7b21a1edc1b5d2891bc1f9c27a3c7914d`
(conditional default 260-270, not clean; census unchanged slim
carved 26, inference 4) + full 18,688,407 B/215 sha256
`e482d9fcace38805fc6c8b04ed19043b85282906614f74d6bb94b04d9e4cef11` (personal-only, do not
redistribute), both UNSIGNED; supersedes 9.3.15-rc1 and older
(evidence only, rollback with own bundle 9.3.0-9.3.15; never
reuse 9.3.15). Fix1 bundle-affecting: A19A-01 holder/inventory
forms, A19A-02 outer-zip version/mtime parity (signing-tool
container mirror closed at integration), A19A-03 nested-pack +
folder-notice load parity; RB19-01 export prepare fail-closed,
RB19-02 stale labels restated. Team 1/Fix3 logic: gate-witness,
action-container, sendable wire-shape, collector/lease/scan
type-strictness, D19-01..09/11 (strobe caps, frozenset pin
shadow, BaseException hand-back, twin debounce replay, C
balance/overflow, release binding, #if 0 audit, STOP tracking,
signing write race); D19-10 abandon exit not taken (the maintainer design
call). Team 2/Fix2 UI: degC/psi unit truth, living-doc
provenance/geometry truth, likeness-unverified in-frame 21/25,
Tap? qualification. Team 3: PIC libgcc/__aeabi gate,
licence-retry probe, CMake soname/env parity, signing
counter-claim validation/lock. Host RC 19.0.0-rc1
(37,065 B, UNSIGNED; manifest phase 19, 18.0.0-rc1 never
reused). Tests ci.sh 1020 + bundle/installer 236 = 1256;
signing 53/53; porter 10/10; UI checker ALL CHECKS PASS;
sidecars 33/33; rebuild byte-identical; synthetic
install/rollback foreign NbtAad/NBTApps byte-identical.
Candidate 11/11, car-proven 0/11, MDeck-native QNX 0/15,
overall 60-70% unchanged. Export re-prepared + audited
locally, NOT pushed. `framework/installer-exe/` untouched
(separate scope): `MDeck-Installer-9.3.15-rc1.exe`
(15,991,296 B, sha256 `789e4a6756e29a58863a135e181571b50d9e87f546e1fd916c2bdc733caecd5d`)
embeds the superseded 9.3.15-rc1 slim; rebuild against
9.3.16-rc1 needed there, A18A-01/02/03 + RB19-03 gated
(RB17-01 notice substance fixed in that exe), do
not hand exe to anyone. Nothing on car/pushed/authors;
NBT-AAD foreign detection-only; hero personal-use out of
bundles/export.

## 2026-12-14 — Phase 18 INTEGRATION: 9.3.15-rc1 (PC only)

Teams 1/2/3 + audits A-D + fixes 1/2 integrated + independent
reaudit probes (`docs/phase18-integration.md`). Canonical slim
8,905,600 B/120 sha256 `c9140efb63ac1706d7db6930b0815c040c271b155df390ac0ea3ab619d90b71d`
(conditional default 260-270, not clean; census unchanged slim
carved 26, inference 4) + full 18,681,506 B/215 sha256
`329a87c89d4e1da151a90c6577b2c42f6c938a4ffb55116eb2f020cb16bb15e4` (personal-only, do not
redistribute), both UNSIGNED; supersedes 9.3.14-rc1 and older
(evidence only, rollback with own bundle 9.3.0-9.3.14; never
reuse 9.3.14). Fix1 bundle-affecting: A18A-05 connectorId
holder forms, A18A-06 allocation-aware free-space estimates,
A18A-07 journal JSON-escaped peak, playfair licence field
GPL-3.0 (era label rollback-accepted). Team 1 logic: NBT-AAD
mid-scan cancel, raising lease checks structured, D18-01
malformed-action hand-back, CBS/history abandon, D18-02/03/06.
D18-04 CMake nm refusal parity, D18-05 provenance header.
Team 2/Fix2 UI: controller-first Tap? footer, no Swipe /
Press-explains claims, bundle_truth sidecar/entry/hash
verification. Team 3: native gate provenance pinned, slim
floor proven exact, signing D01-D13. Host RC 18.0.0-rc1
(37,072 B, UNSIGNED; manifest phase 18, 17.0.1-rc1 never
reused). Tests ci.sh 945 + bundle/installer 229 = 1174;
signing 45/45; porter 10/10; UI checker ALL CHECKS PASS;
sidecars 31/31; rebuild byte-identical; synthetic
install/rollback foreign NbtAad/NBTApps byte-identical.
Candidate 11/11, car-proven 0/11, MDeck-native QNX 0/15,
overall 60-70% unchanged. Export re-prepared + audited
locally, NOT pushed. `framework/installer-exe/` untouched
(separate scope): `MDeck-Installer-9.3.14-rc1.exe`
(15,853,056 B, sha256 `2e6f869d93d5d5302bbfd3c9e20f808332c27b0c5c7ce0dcd73cd3b0dbc12691`)
embeds the superseded 9.3.14-rc1 slim; rebuild against
9.3.15-rc1 needed there, A18A-01/02/03 + RB17-01 gated, do
not hand exe to anyone. Nothing on car/pushed/authors;
NBT-AAD foreign detection-only; hero personal-use out of
bundles/export.

## 2026-12-14 — Phase 17 re-audit fix (PC only, no bundle rebuild)

RD17-01..04 + RA17AB-01 fixed (`docs/phase17-reaudit-fix.md`;
re-audits `docs/phase17-reaudit-CD.md` / `-AB.md`): xDrive
verify-only pending state no longer turns restore into an
ungated hand-back write -- write-sent tracked separately in
canonical workers, writeops adapter and C mirror, status-only
DSC_G11/unknown/no identity never emits 2E DBE1 (simulate
50 checks); historical Phase 14/15/16 gallery/screen-spec/
design notes restored to shipped 9.3.11/9.3.12/9.3.13-rc1
with checker exemption clause-scoped; selective-scan plan
state honest on refusal/bad engine kwarg (engine validated
before lease, last_scan_plan assigned only under lease,
cancelled on exception); decision-font guard AST-hardened
(parenthesised/keyword/concatenated/variable/split-string
forms); Phase 17 re-audit docs export-excluded. Shipped
bundle bytes unchanged: canonical slim 8,904,002 B/120
sha256 `5d165d0998ee9b49aa5dae23fa05d6e7eb4d35f607eafb37dbae07c69a9c50e0`
(conditional, not clean) + full 18,679,909 B/215 sha256
`e2e4127c2dea28b2692a636ed4cf8c5f5c05190f1b0c29debf08d1073f66ed06`
(personal-only), both UNSIGNED, hashes re-verified, no
rebuild/relabel. Host RC 17.0.1-rc1 (37,080 B, UNSIGNED;
RD17-01 manifest text changed, 17.0.0-rc1 never reused).
Tests ci.sh 913 + bundle/installer 224 = 1137; signing 45/45;
porter 10/10; UI checker ALL CHECKS PASS; workers vectors
1,411/1,052. Candidate 11/11, car-proven 0/11, MDeck-native
QNX 0/15, overall 60-70% unchanged. Export re-prepared +
audited locally, NOT pushed. `framework/installer-exe/`
untouched; RB17-01 still open there, do not hand exe to
anyone. Nothing on car/pushed/authors; NBT-AAD foreign
detection-only; hero personal-use out of bundles/export.

## 2026-12-14 — Phase 17 INTEGRATION: 9.3.14-rc1 (PC only)

Teams 1/2/3 + audits A-D + fixes 1/2/3 integrated
(`docs/phase17-integration.md`). Canonical slim 8,904,002 B/120
sha256 `5d165d0998ee9b49aa5dae23fa05d6e7eb4d35f607eafb37dbae07c69a9c50e0` (conditional default
260-270, not clean; MShift 55950 + SaveDiag 55998 MDeck art,
RB16-01 scoped font wording, census unchanged slim carved 26)
+ full 18,679,909 B/215 sha256 `e2e4127c2dea28b2692a636ed4cf8c5f5c05190f1b0c29debf08d1073f66ed06`
(personal-only, do not redistribute); supersedes 9.3.13-rc1 and
older (evidence only, rollback with own bundle 9.3.0-9.3.13).
PHASE17_DEFAULT=True, `phase17_licence` marker dropped,
installer/signing minimums 9.3.14, ceremony pins repinned,
pin-slot called-body refusals, nested-zip local-field audit,
installer free-space preflight + manual-SSH process + holder/
folder-collision forms, native gate provenance, leased
selective scan, DSC_G11 status-only identity gate (simulate
49 checks). Host RC 17.0.0-rc1 (37,036 B, UNSIGNED; 16 skipped).
Tests ci.sh 904 + bundle/installer 224 = 1128; signing 45/45;
porter 10/10; UI checker ALL CHECKS PASS. Candidate 11/11,
car-proven 0/11, MDeck-native QNX 0/15, overall 60-70% unchanged.
Bundles UNSIGNED; hero personal-use out of bundles/export;
NBT-AAD foreign detection-only. Nothing on car/pushed/authors;
installer-exe untouched in Phase 17 integration (separate
scope). Windows installer-exe `framework/installer-exe/MDeck-Installer-9.3.13-rc1.exe` (15,839,744 B, sha256 `04c6c925167f74d806481eb9f60b1471e5f8f8714db59546ee6da05972ad3f4f`, UNSIGNED) exists as a separate scope and embeds the superseded 9.3.13-rc1 slim bundle byte-identically; RB17-01 (its conditional/not-clean notice surface + Go-dependency licence text) is still open in that exe scope -- do not hand the exe to anyone until it is fixed there (`docs/phase17-fix2-licence.md`).

## 2026-12-14 — Phase 17 Fix2 licence/docs/export (PC only, no bump)

RB17-02/03/04 fixed, RB16-01 verified prepared
(`docs/phase17-fix2-licence.md`); canonical bundles unchanged
9.3.13-rc1 slim conditional / full personal-only, UNSIGNED, no
dist rebuild, `framework/installer-exe/` not touched here.
Windows installer-exe `framework/installer-exe/MDeck-Installer-9.3.13-rc1.exe` (15,839,744 B, sha256 `04c6c925167f74d806481eb9f60b1471e5f8f8714db59546ee6da05972ad3f4f`, UNSIGNED) now exists as a separate scope and embeds the then-canonical 9.3.13-rc1 slim bundle byte-identically (superseded at Phase 17 integration); RB17-01 (its conditional/not-clean notice surface + Go-dependency licence text) is still open in that exe scope -- do not hand the exe to anyone until it is fixed there (`docs/phase17-fix2-licence.md`).
Hero-doc "shareable" wording corrected to conditional/not clean;
export `EXCLUDED_DOCS` now excludes the Phase 17 team2/audit
A/B/C/D docs. Candidate 11/11, car-proven 0/11, MDeck-native
QNX 0/15, overall 60-70% unchanged. Nothing on car/pushed/
authors; NBT-AAD foreign detection-only.

## 2026-12-14 — Phase 16 INTEGRATION: 9.3.13-rc1 (PC only)

Teams 1/2/3 integrated (`docs/phase16-integration.md`).
Canonical slim 8,904,574 B/120 sha256 `5e35578615e37dabe51dd8e1376c2a6d5fb491d271e6cb7b2c72fbe766ad5a48` (conditional default
260-270, not clean; MBoost/MShift image packs source-generated,
MStrobe partial 20/26 with 6 carved entries verbatim, per-pack
exact font disclosure, slim carved 28 -> 26) + full
18,680,503 B/215 sha256 `2fd7935d8101461b06527a43113bdaef9b858823314450f7a3e8d34eaae71df8`
(personal-only, do not redistribute); supersedes 9.3.12-rc1 and
older (evidence only, rollback with own bundle 9.3.0-9.3.12).
PHASE16_DEFAULT=True, `phase16_cal_images` marker dropped,
installer/signing minimums 9.3.13, nested-tag connector-id
holder scan, pin-slot rebind refusals, nested-zip container
audit, provenance exe-inventory + shipped-census renames,
app-row `primary_source`, CMake QNX gates mirroring Makefile
(bounded 4.4.2 token, 30-row upstream gate provenance table),
UI location pins + installer day tag y660. Host RC unchanged
15.0.0-rc1 (36,930 B, UNSIGNED).
Tests ci.sh 878 + bundle/installer 196 = 1074; signing 40/40;
porter 10/10; UI checker ALL CHECKS PASS. Candidate 11/11,
car-proven 0/11, MDeck-native QNX 0/15, overall 60-70% unchanged.
Bundles UNSIGNED; hero personal-use out of bundles/export;
NBT-AAD foreign detection-only. Nothing on car/pushed/authors;
installer-exe untouched in Phase 16 itself (separate scope;
since rebuilt to 9.3.13-rc1 embedding canonical slim -- see
Phase 17 Fix2 entry above; RB17-01 notice surface still open).

## 2026-12-14 — Phase 15 INTEGRATION: 9.3.12-rc1 (PC only)

Audits A-D + teams 1/2/3 integrated (`docs/phase15-integration.md`).
Canonical slim 8,873,902 B/120 sha256 `b333ef91b92ca8affecb2341237c14f0e8e1d6a5ca00fb9012e38ccc764f28a0` (conditional default
260-270, not clean; five Cal image packs source-generated with
Liberation Sans substitution disclosed after visual QA, slim
carved 33 -> 28) + full 18,649,825 B/215 sha256 `56a2f1e47c3ef1c81e283b97030c7004b7ed4846ed9201984f6a6d516d6e511e`
(personal-only, do not redistribute); supersedes 9.3.11-rc1 and
older (evidence only, rollback with own bundle 9.3.0-9.3.11).
PHASE15_DEFAULT=True, `phase15_cal_images` marker dropped,
installer/signing minimums 9.3.12, A15-04 signing zip-differential
mirror fixed with tests, host RC 15.0.0-rc1 (36,930 B, UNSIGNED).
Tests ci.sh 865 + bundle/installer 179 = 1044; signing 37/37;
porter 9/9; UI checker ALL CHECKS PASS. Candidate 11/11,
car-proven 0/11, MDeck-native QNX 0/15, overall 60-70% unchanged.
Bundles UNSIGNED; hero personal-use out of bundles/export;
NBT-AAD foreign detection-only. Nothing on car/pushed/authors.
## 2026-12-14 — Phase 14 INTEGRATION: 9.3.11-rc1 (PC only)
- Canonical bundles **9.3.11-rc1 slim** (conditional default
  260-270, not 'clean'; motif-free MDeck art + iDriveDeck
  source-sourced SportDeck/RoadJet manifest/DescFile/images,
  4 packages-inference files remain) 8,871,416 B, 120 entries,
  sha256 `039d6d42552b1643d4ec1c0a8dd9f88c8407e5e89dacef22710e953b8a072891`;
  **full** (personal-only as a whole) 18,646,956 B, 215 entries,
  sha256 `0a9b1e3ea08d67a8a0f91daeab687085295d3e121efe66360a896541d53d9a9b`.
  Supersede 9.3.10/9.3.9/9.3.7/9.3.6/9.3.5/9.3.4/9.3.3/9.3.2/9.3.1/9.3.0/
  9.2.1-rc1 (evidence only, installer refuses superseded installs,
  rollback with own bundle allowed 9.3.0-9.3.10; 9.3.8 failed-verify,
  never reused). PHASE14 slim is canonical (`PHASE14_DEFAULT=True`,
  phase14_slim marker dropped). Visual QA: generated SportDeck/
  RoadJet packs vs canonical — RoadJet max composite delta 13/255
  fringe, SportDeck 4 corner pixels/strip, shipped 59000 identical;
  flip accepted with evidence in `docs/phase14-integration.md`.
  Sidecars `sha256sum -c` OK (all 23 in dist/), builder `verify`
  0 problems both, rebuild byte-identical both across
  PYTHONHASHSEED (slim 42, full 999, cmp clean vs dist).
  Synthetic dry-run/install/rollback: foreign NbtAad/NBTApps
  (nested binary, symlink, FIFO, hardlink) byte-identical,
  user file quarantined, old marked folder restored,
  journal `.done.json`; superseded 9.3.10 slim+full refuse install
  (exit 2). `dist/SUPERSEDED.txt` + `dist/dry-run-diff.txt`
  regenerated (default 66,931,427 B = 66.9 MB, 106 files).
- Host RC **14.0.0-rc1** (bumped: Fix1 writeops-manifest phase 14
  changed bytes; unbumped 13.0.0-rc1 hash `cd4c02ba…200f`
  reproduced, never reused) 36,936 B,
  sha256 `e338542d4aaaf05f5f2b2f9ce862c04b0bae6e972c16160b3d2c21ad26f5aa8e`,
  chain_root `f82cb8b4be79b703d45fb0b1239b85de56177ef672ca2861fc2c96d7479623e2`,
  65 entries, UNSIGNED.
- Audit A-D fixes integrated: D fault-clear re-entrancy/abandon,
  collector hand-back partition, flap NRC chain/phase, strobe
  gate-before-session; A linear comment strip, zip anchoring,
  counter-state/quarantine/tree-hash hardening, sign-verify pin
  consistency; C payload motif route removed, installer
  status-only labels, Cluster/motif concept-only, design
  relabelled 9.3.11-rc1 (rounded sizes unchanged) and
  re-rendered; B export wording + phase14 licence audit excluded
  (export re-prepared + audited locally, NOT pushed). Signing
  counter allocation remains the maintainer's decision; no key ceremony.
- Tests: ci.sh **847 tests exit 0** (logic **2,839/2,663** +
  workers **1,358/1,026** parity vectors gcc/ASan+UBSan) +
  bundle/installer **164/164** = **1011**; signing **26/26**;
  porter **6/6**; UI checker **ALL CHECKS PASS** x3 byte-identical
  (primary-fill-rail 76/76, bundle-rail 11/11, hit-slop 18/18).
  Candidate **11/11**, car-proven **0/11**, MDeck-native QNX
  **0/15**, overall **60-70%** unchanged. NBT-AAD foreign via
  NBTApps, detection-only. Nothing on car, nothing pushed.
  Record: `docs/phase14-integration.md`.


## 2026-12-14 — Phase 13 INTEGRATION: 9.3.10-rc1 (PC only)
- Canonical bundles **9.3.10-rc1 slim** (conditional default
  260-270, not 'clean'; motif-free MDeck art + iDriveDeck
  source-sourced SportDeck/RoadJet manifest/DescFile, 6
  packages-inference files remain) 8,862,743 B, 120 entries,
  sha256 `f00c1730000d13ebe9f2429a77e9f69408167f372cee9481e8a3f17ab0c9f6a1`;
  **full** (personal-only as a whole) 18,638,237 B, 215 entries,
  sha256 `72e8b1f2e6d7af7b7bebf6e3596a848b21220f0df6b8cbddb3ff5ed0e3f0092b`.
  Supersede 9.3.9/9.3.7/9.3.6/9.3.5/9.3.4/9.3.3/9.3.2/9.3.1/9.3.0/
  9.2.1-rc1 (evidence only, installer refuses superseded installs,
  rollback with own bundle allowed 9.3.0-9.3.9; 9.3.8 failed-verify,
  never reused). PHASE13 slim is canonical (`PHASE13_DEFAULT=True`).
  Sidecars `sha256sum -c` OK (all 21 in dist/), builder `verify`
  0 problems both, rebuild byte-identical both across
  PYTHONHASHSEED (slim 999, full 42, cmp clean vs dist).
  Synthetic dry-run/install/rollback: foreign NbtAad/NBTApps
  (nested binary, symlink, FIFO, hardlink) byte-identical,
  user file quarantined, old marked folder restored,
  journal `.done.json`; superseded 9.3.9 slim+full refuse install
  (exit 2). `dist/SUPERSEDED.txt` + `dist/dry-run-diff.txt`
  regenerated (default 66,928,017 B = 66.9 MB, 106 files).
- Host RC **13.0.0-rc1** (bumped: audit-D tier wording changed
  writeops-manifest bytes; 12.0.1-rc1 never reused) 36,937 B,
  sha256 `6e4d873bb16ec9c28e63353507cda0629482e8a0e30d92dd13c6e3f9bccdc0b7`,
  chain_root `1d97d9c067aedbef36ad81f363f3a925ef6bc300703aa301b29d1c349c627ff4`,
  65 entries, UNSIGNED.
- Audit A-D fixes integrated: D hand-back flags (STOP 23/23
  ungated), flap/tune/CBS/xDrive/clear/strobe_step contracts;
  A FIFO cross-filesystem move refusal + signing sidecar wording;
  C stale state renders + Restore fill + footer legend, design
  relabelled 9.3.10-rc1 / full 18.6 MB / default 66.9 MB /
  AirPlay 2.5 MB and re-rendered; B export prepare.py self-audit
  + `framework/installer-exe/` exclusion (export re-prepared +
  audited locally, NOT pushed). A13-A2 counter allocation remains
  the maintainer's decision; no key ceremony.
- Tests: ci.sh **791 tests exit 0** (logic **2,839/2,663** +
  workers **1,274/980** parity vectors gcc/ASan+UBSan) +
  bundle/installer **147/147** = **938**; signing **9/9**; UI
  checker **ALL CHECKS PASS** (primary-fill-rail 76/76,
  bundle-rail 11/11, hit-slop 18/18). Candidate **11/11**,
  car-proven **0/11**, MDeck-native QNX **0/15**, overall
  **60-70%** unchanged. NBT-AAD foreign via NBTApps,
  detection-only. Nothing on car, nothing pushed.
  Record: `docs/phase13-integration.md`.

## 2026-12-14 — Phase 12 FINAL INTEGRATION2: 9.3.9-rc1 (PC only)
- Canonical bundles **9.3.9-rc1 slim** (conditional default
  260-270, not 'clean') 8,931,691 B, 120 entries, sha256 `fe0b71a6bf40ac5d7588238cb98a2a695117d31dce90cbc22622b9901c291ea1`; **full** (personal-only as a
  whole) 18,743,910 B, 215 entries, sha256 `bdcf3e7884690deed1b4731b806b81c821eca9061e4edc7830e208bd653f090b`. Supersede 9.3.7/9.3.6/9.3.5/9.3.4/9.3.3/9.3.2/9.3.1/
  9.3.0/9.2.1-rc1 (evidence only in dist/, `dist/SUPERSEDED.txt`,
  installer refuses superseded installs — dry-run refusal probes
  on 9.3.7 slim+full/9.3.6 slim exit 2; rollback with own bundle
  allowed 9.3.0-9.3.7). 9.3.8-rc1 was a failed-verify
  integration build, never canonical, deleted, never reused.
  Sidecars OK, builder verify 0 both, rebuild byte-identical
  both (hashseeds swapped), synthetic install/rollback rehearsal
  with foreign NbtAad/NBTApps byte-identical, dry-run diff
  regenerated. Host RC bundle **12.0.1-rc1** (bumped: Fix2
  writeops-manifest bytes changed, 12.0.0-rc1 never reused;
  36,657 B, sha256 `7f36d671bee9037a476c67676f92db27cf5dd3336bd2c1c773ad338e1e132ff0`,
  chain_root `e4cd2c17bc859868c603fff99fdd226c98c6c1d9aa8f4aa794538cf149f558d2`,
  65 entries, UNSIGNED, test pin repinned).
- Phase 12 re-audit + Fix2: 4 re-auditors (installer, licence,
  UI, F90 logic on 9.3.7-rc1), Fix2 framework (exact attribution
  pinning incl. cal/cal-carved, per-key counter state + claim
  ordering, crafted-bundle signing refusal, local-header
  differentials, foreign-scan/alias/FIFO hardening, export
  prepare derived pins + hero exclusion), Fix2 F90 (History
  64-entry, source-bound tune evidence, runner gate binding,
  native NULL/overflow, readiness prose, R6-R8 lows), Fix2 UI
  (LCI hero labelling on screens, derivative-render gitignore,
  stale DESIGN rows). NBT-AAD/Android Auto remains **foreign via NBTApps, detection-only**: never installed/updated/removed/renumbered/managed, no second AA path, no HUD/cluster sender, HSFZ-only.
- FLM01 channel map car-proven 2026-12-14 (the maintainer, parked,
  symmetric 0x43/0x44): DRL CH1+CH10, low CH2+CH3+CH9, high
  CH5+CH7, cornering CH6, side marker CH4, CH8/CH11/CH12
  nothing, NO front-indicator FLM channel (mirror repeaters
  only). Baked into workers/native/adapter/profile, pinned
  MStrobe bundle note, dry-run warning and INSTALL.md, with
  pacing/timeout hand-back. Map tier only: upstream MStrobe
  execution and the renumbered set remain car-proven 0/11,
  native QNX 0/15.
- Hero artwork remains design-only reference/personal (2021
  LCI, not the maintainer's pre-LCI, likeness UNVERIFIED, no
  redistribution licence), out of slim/full/public export;
  full-bundle inclusion NOT added. Public export prepare.py
  re-run locally (246 files, exact size in EXPORT.md,
  derived 9.3.9 pins,
  hero files/PNGs/URLs absent, audit clean bar prose mentions
  + known false positives; hero-artwork doc excluded, MIT
  LICENSE now generated by prepare) — nothing pushed.
- Tests: ci.sh **750 tests exit 0** (invariants + native logic **2,839 total / 2,663 unique** + workers **1,261 total / 971 unique** parity vectors gcc/ASan+UBSan) + bundle/installer **137/137** (16+19+20+9+19+16+15+13+10) = **887**; UI checker **ALL CHECKS PASS** (HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36 night + 36/36 day, focus 25/25, state focus 99/99 +6 redirect +20 N/A = 125, state dims 38/38, hero band, grid/focus-pixel 50/50/primary-fill 56/56/font-floor/terminology/gallery/self-test).
- Percentages: candidate **11/11**, car-proven **0/11**, MDeck-native QNX **0/15**, overall judgement **60-70%** to car-proven v1 — unchanged band, not raised (cap: 0/11 car proof, HealthOwlFS load unproven, SDP/native 0/15, 273/twin-bank/gated-Strobe missing, the maintainer decisions).
- Docs reconciled README/CHANGELOG/delivery-summary/roadmap/
  qa-triple-check (FINAL INTEGRATION2 section)/user-guide/
  installable-routes/signed-updates/framework+design docs;
  record `docs/phase12-integration.md`. Nothing on car/pushed/
  authors; NBT-AAD untouched.

## 2026-12-14 — Phase 12 integration: 9.3.7-rc1 (PC only)
- Canonical bundles **9.3.7-rc1 slim** (conditional default
  260-270, not 'clean') 8,924,853 B, 120 entries, sha256 `1982d33de1abd5797f0dd191f3e2c5e01c80389f0613f780f619edd9c673f13c`; **full** (personal-only as a
  whole) 18,737,065 B, 215 entries, sha256 `d342735c163daedd54b28c3927b6db50e912ec1e89d0898eaabe118453267078`. Supersede 9.3.6/9.3.5/9.3.4/9.3.3/9.3.2/9.3.1/
  9.3.0/9.2.1-rc1 (evidence only in dist/, `dist/SUPERSEDED.txt`,
  installer refuses superseded installs; rollback with own bundle
  allowed 9.3.0-9.3.6). Sidecars OK, builder verify 0 both,
  rebuild byte-identical both at integration (PYTHONHASHSEED
  42 slim / 999 full). Version chain this phase, never reused:
  9.3.3 -> 9.3.4 -> 9.3.5 (Team 3) -> 9.3.6 (Fix1) -> 9.3.7
  (Fix3 logic/native inputs). Host RC bundle **12.0.0-rc1**
  (36,635 B, sha256 `f2984bd9891bd6d42e3302321280398d85248bd9145a2b52020b10f28d3a0306`,
  chain_root `fc1494b5b4529a6ad522fe378bcfa88b718ed3f97ab47d99bbd02498a9af47b3`,
  65 entries, UNSIGNED).
- Phase 12: 3 improvement teams (native parity blind spots, UI
  native-renderer spine, framework installer/signing), 4
  independent auditors on 9.3.3-rc1 (installer, licence, UI,
  F90 logic), 3 fix teams (signing/zip/journal/label strictness;
  UI truth/foreign labelling; F90 history/CBS/tune/flap/xDrive/
  clear/strobe/launch/interlock Highs+Mediums, parity exact
  counts), hero-artwork team, integration. NBT-AAD/Android Auto is **foreign via NBTApps, detection-only**: MDeck never installs/updates/removes/renumbers/manages it, ships no second Android Auto path and no HUD/cluster sender, diagnostics HSFZ-only.
- Hero artwork: the maintainer-supplied PNGWing F90 lineart implemented design-only (screens 01/11/21/25, hero-car, states/gallery) as reference/personal art — **no redistribution licence**, depicts 2021 **LCI not pre-LCI**, likeness **UNVERIFIED**; source/derived art gitignored (`design/hero-src/`, `design/hero-art/`), **out of slim and full bundles and the public export**, builder hash-pins the original programmatic car picture so hero art cannot enter a bundle silently; full/personal inclusion **not added**, the maintainer decision pending (`design/HERO-LICENCE.md`). Integration caught and fixed a rebuild hazard: the
  hero variant had overwritten the bundle-ingested car picture;
  payload-resources restored to original art (byte-identical to
  the shipped picture), hero variants moved to gitignored
  `design/hero-art/`, builder now hash-pin-refuses any other
  picture. No bundle bytes changed, no version bump needed.
- Tests: ci.sh **720 tests exit 0** (invariants + native logic **2,839 total / 2,663 unique** + workers **1,189 total / 905 unique** parity vectors gcc/ASan+UBSan) + bundle/installer **127/127** (16+19+20+9+19+16+15+13) = **847**; UI checker **ALL CHECKS PASS** (HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36 night + 36/36 day, focus 25/25, state focus 99/99 +6 redirect +20 N/A = 125, state dims 38/38, hero band, grid/focus-pixel 50/50/primary-fill 56/56/font-floor/terminology/gallery/self-test).
- Percentages: candidate **11/11**, car-proven **0/11**, MDeck-native QNX **0/15**, overall judgement **60-70%** to car-proven v1 — unchanged band, not raised: Phase 12 closed host-side installer/licence/UI/F90-logic audit findings and parity blind spots, which reduces parked-session failure modes, but added no car proof and no native payload; cap remains 0/11, HealthOwlFS W20204I load unproven, SDP/native 0/15 UNVERIFIED, 273/twin-bank/MStrobe-gates-compiled-in missing, the maintainer decisions (parked session, extras/launcher, tune vendor, AirPlay, hero).
- Docs reconciled README/CHANGELOG/delivery-summary/roadmap/
  qa-triple-check (Phase 12 section)/user-guide/
  installable-routes/signed-updates/framework release docs;
  record `docs/phase12-integration.md`. Nothing on car/pushed/
  authors; NBT-AAD untouched.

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
