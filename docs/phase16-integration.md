# Phase 16 INTEGRATION — 9.3.13-rc1 (2026-12-14, PC only)

Coordinator integration of Phase 16 teams 1 (framework/
installer, `docs/phase16-team1-framework.md`), 2 (licence/
packs, `docs/phase16-team2-licence.md`) and 3 (native/UI,
`docs/phase16-team3-native.md`). Canonical before
integration: 9.3.12-rc1. Canonical after: **9.3.13-rc1**
(never reuse 9.3.12). Nothing on the car, nothing pushed,
no authors contacted, no purchases, no real signing key.
`framework/installer-exe/` untouched (separate scope; its
embedded bundle is now superseded 9.3.12, rebuild is
the maintainer-gated). NBT-AAD is foreign via NBTApps, detection-only.
Hero artwork is personal-use/design-only and out of
bundles and export.

## Canonical bundles (exact)

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| `framework/installable-routes/dist/mdeck-suite-9.3.13-rc1-slim.zip` (conditional default 260–270, not clean) | 8,904,574 B | 120 | `5e35578615e37dabe51dd8e1376c2a6d5fb491d271e6cb7b2c72fbe766ad5a48` |
| `framework/installable-routes/dist/mdeck-suite-9.3.13-rc1.zip` (full, personal-only, do not redistribute) | 18,680,503 B | 215 | `2fd7935d8101461b06527a43113bdaef9b858823314450f7a3e8d34eaae71df8` |

Builder `verify` problems `[]` for both. Rebuild
byte-identical across `PYTHONHASHSEED` (slim seed 999 /
full seed 42, `cmp` clean vs dist). All 27/27
`dist/*.zip.sha256` sidecars `sha256sum -c` OK. Bundles
UNSIGNED; authenticity is the out-of-band sha256 only.
Embedded `installer.py` identical in slim/full/on disk
(235,789 B, sha256
`21d2ae184713ded2f3904b88956a2dfdc13a1fd6a225f68c17e13726f95d261a`).
No hero/PNGWing/lineart/NbtAad/NBTApps entry names in
either bundle (checker + census).

Default installed set: 11 apps 260–270, 106 files,
66,957,065 B (67.0 MB rounded; per-app rounded MB
unchanged; full rounds to 18.7 MB, slim stays 8.9 MB).

Census (manifest `source_counts`, notes missing 0):
- Slim, 118 listed files: cal 34, cal-carved 26,
  cal-source-generated 7, idd-source 4,
  idd-source-generated 2, idd:road-jet.zip 2,
  idd:sportdeck.zip 2, mdeck-generated 29, owl 5,
  upstream licence/notice 7.
- Full, 213 listed files: cal 62, cal-carved 53,
  cal-source-generated 7, idd-source 6,
  idd-source-generated 2, idd:road-jet.zip 2,
  idd:sportdeck.zip 2, idd:xdrive.zip 9,
  mdeck-generated 45, owl 10, upstream licence/notice 15.

Slim remains **conditional, not clean**: 25 carved ELF +
MStrobe pack (6/26 entries carved) (= carved 26), 4
iDriveDeck packages-inference lib/worker files, trademark
names/art (incl. MShift 55950 owner M-logo preview,
MStrobe M5 Competition picture/badge), connector
allocation unowned. Full remains **personal-only**
(MCodes private DTC titles, tune private-build, AirPlay
GPL source mismatch).

## Visual QA — generated packs and screens

Contact sheets (generated asset vs shipped 9.3.12 pack)
for MBoost, MShift and MStrobe reviewed visually at
integration, on top of Team 2's shipped-equivalent
measurements:

| Pack | Entries | Result |
|---|---:|---|
| MBoost | 246 | entry/dims identical; unit captions (PSI/°F/L/H) legible, Liberation glyphs only; bars/arcs layout identical, fringe/quantization only; asset 55998/59000 plain vs shipped MDeck replacements, as designed |
| MShift | 191 | entry/dims identical; 55950 owner preview visually identical (pixel-identical); RPM wings/labels identical layout, glyph/fringe deltas only |
| MStrobe | 26 (20 generated + 6 carved) | car/lamp layers identical layout; brake/reverse glow layers tiny pixel deltas; 6 button/hint entries absent from the generated asset by design and merged verbatim from the carved pack — not redrawn, because a redraw copied from carved art would still derive from carved material |

Decision: **flip ON** (MBoost/MShift source-generated,
MStrobe partial). Slim carved 28 -> 26, full 55 -> 53.
Per-pack exact font disclosure (RB15-01): MService/
MTools/MStrobe ship no affected glyph entry; SaveDiag
55998 header, MTemps/MLaunch shipped text, MBoost unit
captions and MShift glyph entries differ; no generic
"never byte-identical" claim remains in NOTICE/INSTALL
(builder verify asserts its absence).

Screens eyeballed full-size before and after relabel:
14-installer-inventory, 16-installer-backup-day (day tag
y660 clear of card/focus ring, SSH line intact),
21-onboard-welcome. Relabelled to 9.3.13-rc1 / slim
8.9 MB 120 / full 18.7 MB 215 / default 67.0 MB and
re-rendered (rails 13–20, onboarding 21/25, installer
states + day, gallery, screen specs); before copies in
`design/rounds/p16int-before/`. SSH-already-unlocked
precondition retained. Hero remains 2021 LCI lineart,
not pre-LCI, likeness UNVERIFIED, personal-use, out of
bundles/export. Touch beyond proven key row 49/92
UNVERIFIED.

## Version chain and marker drop

- `build_bundle.VERSION = 9.3.13-rc1`,
  `PHASE16_DEFAULT = True`; build/verify force Phase 16;
  `--phase16-cal-images` kept as no-op flag semantics
  like prior phases.
- Manifest no longer emits `phase16_cal_images`;
  installer removed it from `MANIFEST_KEYS` and
  `chain_hash`, so a crafted marker (any value, chain
  recomputed) refuses as an unknown key (updated licence
  test). App-row label is `primary_source` only for the
  current bundle (`source` spelling refuses; superseded
  rollback rows stay label-exempt). Provenance keys are
  `calgondd_exe_elf_inventory`/`calgondd_exe_zip_inventory`
  (34/25, exe inventory, not shipped census) plus
  shipped-census fields (slim 26/25/1/7, full 53/46/7/7).
- `installer.MIN_BUNDLE_VERSION = (9, 3, 13, 1)`;
  signing `MIN_SIGNABLE_VERSION = (9, 3, 13, 1)`;
  ceremony pins updated to canonical 9.3.13
  size/hash/entries.
- No writeops logic changed in Phase 16, so the host RC
  is unchanged: **15.0.0-rc1, 36,930 B, sha256
  `035f9a702671bafc1e2710173eb83c21d398561e67ff178c3cf21e242aea4f6a`,
  65 entries, UNSIGNED** (writeops prose pin updated to
  9.3.13; feature manifest phase stays 15).

## Team work integrated

- Team 1: RA15A-01 nested-tag connector-id holder scan
  (bundle-affecting, rides this bump); RA15A-02/R-L2
  pin-slot parser refuses every module-executed rebind
  form (walrus, exec/eval/globals family, imports,
  `global`, targets, def/class/type-alias, attribute/
  subscript stores, setattr/delattr; static-parser
  residual disclosed); RA15A-03 nested-zip container
  audit (archive comment, EOCD exactness/counts/disk,
  prepended/appended junk, per-entry volume/internal/
  create_system {0,3}/DOS low byte).
- Team 2: MBoost (prune, no obsolete seed entries) and
  MShift (preview/font path) source-generated; MStrobe
  partial 20/26 with Pillow radius-clamp shim disclosed,
  6 entries carved verbatim, not redrawn; RB15-01
  per-pack exact font disclosure; RB15-02 provenance/
  `primary_source` renames. Input pins 166 -> 174.
- Team 3: R-M1 CMake QNX gates mirror the Makefile
  (`MDECK_QNX=ON` refuses, `MDECK_QNX_STUB=ON` is the
  labelled link-shape compile, nm gate); R-L1 bounded
  4.4.2 token in porter/Makefile/CMake; R-L3 textual
  audit needles (Makefile gates 15 -> 22, CMake gates
  13, comment/string stripping); RC15-01..03 UI fixes
  (decision-font patterns, SSH/hero location pins,
  installer day tag y666 -> y660). The 30-row upstream
  gate provenance table in `docs/phase16-team3-native.md`
  cites upstream file/line or labels the gate
  **MDeck-added safety** — in particular no upstream
  build script parses `qcc -V`, hashes the framework
  pair at build time, or has a stub/refusal mode; the
  stub is a C function symbol, not the upstream C++
  `PluginAppInfo` struct ABI. Stub success compile
  (Makefile and CMake) remains unexercised without
  licensed qcc + the real pinned pair.

## Synthetic rehearsal and superseded handling

Synthetic Plugins tree with foreign `NbtAad` (136) and
`NBTApps` (137), each with manifest, nested binary,
symlink, FIFO and hardlink, plus old marked MTools
(claiming 266):

- Dry-run slim rc 0, 11 apps, TOTAL 66,957,065 B, KEEP
  NBTApps/NbtAad, REPLACE MTools; output in
  `framework/installable-routes/dist/dry-run-diff.txt`.
- Install rc 0, added 10, replaced MTools, verified
  true, signed false.
- User file added inside MTools, rollback rc 0: file
  quarantined to
  `backup/mdeck-rollback-quarantine/MTools/user-added.txt`,
  old marked MTools restored, added apps removed.
- Foreign `NbtAad`/`NBTApps` trees byte-identical
  before/after dry-run+install+rollback, including
  symlink target, FIFO and hardlink inode/content.
- Superseded 9.3.12 slim and full install loads refuse
  (exact-version allowlist, installable exactly
  9.3.13-rc1); rollback-load (`allow_superseded=True`)
  OK for 9.3.12 slim/full, 9.3.11 slim and 9.3.0 slim;
  rollback range 9.3.0–9.3.12 with 9.2.1 format-1
  exception. `dist/SUPERSEDED.txt` updated.

## Verification (exact counts)

- `framework/ci.sh`: **878 tests, exit 0, CI OK**;
  invariants OK; native logic vectors 2,839 total /
  2,663 unique; workers 1,358 total / 1,026 unique;
  gcc/ASan+UBSan OK; `writeops.simulate_all()` 48
  checks OK. (865 + 13 Team 3 native/UI tests.)
- Bundle/installer suite: **196/196 OK**
  (16+19+20+9+19+16+13+10+15+10+9+8+15+9+8; 179 +
  9 Phase 16 framework + 8 Phase 16 licence). Combined
  ci + bundle = **1074**. (Fix2, RA16A-03: the
  `test_current_name_and_slim_suffix_pinning` fixture
  now sets Phase 16 `provenance` via
  `installer.expected_provenance(variant)`; test-only,
  no bundle bytes or installer change, suite re-run
  196 ran OK, so 1074 is now exact.)
- Signing suite: **40/40 OK** (37 + 3 pin-slot tests).
- Porter suite: **10/10 OK** (9 + bounded-token test).
- UI checker: **ALL CHECKS PASS** (bundle-rail 11/11,
  primary-fill-rail 76/76, hit-slop 18/18, state focus
  99/99 +6 redirect +20 N/A = 125, dims/contrast/focus/
  hero/terminology/gallery/self-test incl. RC15 cases).

Integration drift fixes: 12 stale-bundle verify
assertions reverted to `[]`; version pins moved
9.3.12 -> 9.3.13 across tests/design/docs (historical
phase/audit records left as history); synthetic
fixtures and mutation tests moved from app-row `source`
to `primary_source`; phase13/14/15 census expectations
28/5 -> 26/7; phase15 attribution cross-check now
phase16-exact (MBoost generated, MStrobe carved);
newer-bundle test moved to 9.3.14; marker-tamper test
now asserts any marker refuses; `plugin_stub.c`
proprietary-header test strips comments first (the
ABI-honesty comment names the upstream header the stub
deliberately does not include — one ci failure, fixed
in the test, comment retained).

## Percentages (unchanged, not raised)

- Installable candidate **11/11** default connectors
  260–270 in slim+full; full adds 271/272×3/274/105/
  112/118; **273 Updates absent 0/1**.
- Car-proven renumbered set **0/11 (0%)**.
- MDeck-native QNX payload **0/15 (0%)**.
- Overall judgement **60–70%** to car-proven v1,
  unchanged. Phase 16 closed the Phase 15 re-audit
  residuals, narrowed slim carved 28 -> 26 and made
  font/provenance disclosure exact; cap remains no car
  proof, HealthOwlFS W20204I load unproven, SDP/native
  0/15 UNVERIFIED, 273/twin-bank/MStrobe gates
  compiled-in missing, the maintainer decisions outstanding.

## Public export

Re-prepared locally via
`~/workspace/mdeck-github-export/prepare.py` and
full-tree audited; **not pushed** (push is the maintainer-gated).
Exclusion naming re-checked for Phase 16:
`docs/phase16-team2-licence.md` added to `EXCLUDED_DOCS`
(B-licence class, gated-contents detail, like the
Phase 15 B audit/re-audit); fix2 (RB16-02) also added
the Phase 16 re-audit docs A/B/C/D to `EXCLUDED_DOCS`
as a class and re-prepared locally; Team 1/3 docs and
this integration doc are included per the established
pattern. 299 files total incl. EXPORT.md, 4,692,083 bytes excl.
EXPORT.md (limits 2000 files / 16 MiB). Canonical pins
in EXPORT.md read 9.3.13 slim 8,904,574 `5e355786…a48` /
full 18,680,503 `2fd7935d…df8`. No PNGs/binaries/zips,
no hero artwork files (text references only), no
`framework/installer-exe/` code (research doc only),
Phase 16 Team 2 licence + re-audit A/B/C/D docs
excluded, phone/Drive/
home-path/private-key scans clean, VIN-like hits only
sanitized fake `WBS00000000000000`, email hit only
`getpeername@libsocket.so.2` false positive, maintainer
name only intentional MIT lines.

## Residuals and the maintainer decisions

- Signing ceremony go / counter allocation A13-A2/C02 /
  seed storage; counter-state anti-downgrade opt-in
  until key exists; journal checksum is integrity, not
  authentication.
- Parked install session, slim first, staged
  HealthOwlFS.
- Tune vendor; AirPlay GPL in/out; extras/launcher set;
  RoadJet menu name; hero likeness and hero in
  full/personal bundle (not added); release signing
  key; QNX SDP route; public export push;
  installer-exe rebuild for 9.3.13 (separate scope,
  untouched here; its embedded 9.3.12 bundle is
  superseded).
- Slim conditional residuals: 25 carved ELF, MStrobe
  pack 6 carved entries + M5 Competition picture/lamp
  layers + badge trademark art, MShift 55950 owner
  M-logo preview, 4 iDriveDeck packages-inference
  files, RoadJet menu text, folder/lib/worker names,
  upstream screen-pack/image art, SaveDiag 55998
  upstream header, `BMW Orange`, connector allocation
  260–270 unowned, 273 absent. Full-bundle blockers
  B14-1/B14-2 unchanged; personal-only as a whole.
- HealthOwlFS/ExhaustOwl W20204I load unproven;
  MStrobe gates OFF upstream; DA2E/speed/ignition
  witnesses, flap variant, DSC_G11, CBS/tune twin
  mirroring await car evidence.
- Native: licensed SDP 6.5 + real pair + RHMI C++
  plugin/SDK/DescFiles + worker mains + HSFZ/lease +
  parked-car proof; stub success compile unexercised;
  PIC libgcc/`__aeabi` not gated; licence-flake retry
  not mirrored; CMake runtime-soname symlink and QNX
  env defaults not mirrored (divergences labelled in
  the Team 3 gate table, none presented as upstream).

## Phase 17 Fix2 addendum (installer-exe truth)

The Phase 16 record above is unchanged: `framework/installer-exe/`
was untouched in Phase 16 and its then-embedded 9.3.12 bundle was
superseded. Since then, in a separate exe scope, Windows installer-exe `framework/installer-exe/MDeck-Installer-9.3.13-rc1.exe` (15,839,744 B, sha256 `04c6c925167f74d806481eb9f60b1471e5f8f8714db59546ee6da05972ad3f4f`, UNSIGNED) now exists as a separate scope and embeds the canonical 9.3.13-rc1 slim bundle byte-identically; RB17-01 (its conditional/not-clean notice surface + Go-dependency licence text) is still open in that exe scope -- do not hand the exe to anyone until it is fixed there (`docs/phase17-fix2-licence.md`).
Canonical bundles remain 9.3.13-rc1 slim conditional / full
personal-only; candidate 11/11, car-proven 0/11, native QNX 0/15.
