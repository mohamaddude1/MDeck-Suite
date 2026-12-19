# Phase 17 INTEGRATION — 9.3.14-rc1 (2026-12-14, PC only)

Coordinator integration of Phase 17 teams 1 (framework/
installer, `docs/phase17-team1-framework.md`), 2 (licence/
packs, `docs/phase17-team2-licence.md`) and 3 (native/UI,
`docs/phase17-team3-native.md`), audits A–D
(`docs/phase17-audit-*.md`) and fixes 1 (framework,
`docs/phase17-fix1-framework.md`), 2 (licence/docs/export,
`docs/phase17-fix2-licence.md`) and 3 (logic/UI,
`docs/phase17-fix3-logic.md`). Canonical before
integration: 9.3.13-rc1 (1074 tests). Canonical after:
**9.3.14-rc1** (never reuse 9.3.13). Nothing on the car,
nothing pushed, no authors contacted, no purchases, no
real signing key. `framework/installer-exe/` untouched
(separate scope; its embedded 9.3.13 slim bundle is now
superseded and RB17-01 exe licence handoff is open there
— do not hand the exe to anyone). NBT-AAD is foreign via
NBTApps, detection-only. Hero artwork is personal-use/
design-only and out of bundles and export.

## Canonical bundles (exact)

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| `framework/installable-routes/dist/mdeck-suite-9.3.14-rc1-slim.zip` (conditional default 260–270, not clean) | 8,904,002 B | 120 | `5d165d0998ee9b49aa5dae23fa05d6e7eb4d35f607eafb37dbae07c69a9c50e0` |
| `framework/installable-routes/dist/mdeck-suite-9.3.14-rc1.zip` (full, personal-only, do not redistribute) | 18,679,909 B | 215 | `e2e4127c2dea28b2692a636ed4cf8c5f5c05190f1b0c29debf08d1073f66ed06` |

Builder `verify` problems `[]` for both. Rebuild
byte-identical across `PYTHONHASHSEED` (slim seed 999 /
full seed 42, `cmp` clean vs dist). All 29/29
`dist/*.zip.sha256` sidecars `sha256sum -c` OK. Bundles
UNSIGNED; authenticity is the out-of-band sha256 only.
Embedded `installer.py` identical in slim/full/on disk
(254,154 B, sha256
`df059326ca2e1fefc7ec22a6b195f50a7e602ccbc015766eb7410c30f5a3b23b`).
No hero/PNGWing/lineart/NbtAad/NBTApps entry names in
either bundle (checker + census).

Default installed set: 11 apps 260–270, 106 files,
66,951,365 B (67.0 MB rounded; per-app rounded MB
unchanged; full rounds to 18.7 MB, slim stays 8.9 MB).

Census unchanged from Phase 16 (manifest
`source_counts`, notes missing 0):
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
names/art (MStrobe M5 Competition picture/badge; MShift
55950 owner M-logo preview and SaveDiag 55998 upstream
header are now removed), connector allocation unowned.
Full remains **personal-only** (MCodes private DTC
titles, tune private-build, AirPlay GPL source mismatch).

## Visual QA — generated packs and screens

Contact sheet (superseded 9.3.13 shipped entry vs Phase
17 asset) reviewed visually at integration, on top of
Team 2's shipped-pack measurements:

| Pack | Entries | Result |
|---|---:|---|
| MShift | 191 | entry set/dims identical, exactly one entry differs (55950, 549×484): owner M logo gone, MDeck motif-free text art (rule/MDECK/SHIFT/connector 261) legible, no clipping; pack 955,226 → 937,840 B |
| SaveDiag | 3 | entry set/dims identical, exactly one entry differs (55998, 1280×480): MDeck text header "Save diagnostics" legible, no clipping; pack 37,890 → 49,271 B; SaveDiag now ships no generated glyph entry |

Decision: **flip ON**. Census unchanged; trademark/font
residuals narrowed. RB16-01 exact wording ships:
"MService/MTools/SaveDiag ship no affected glyph entry
(no glyph entry survives the 55998/59000 replacements);
MStrobe: no glyph entry in the regenerated portion
survives replacement, its 6 shipped glyph entries are
the carved verbatim ones" (builder verify asserts it and
refuses the compressed Phase 16 wording).

Screens eyeballed full-size before and after relabel:
14-installer-inventory, 16-installer-backup-day (day tag
clear of card/focus ring, SSH line intact, chmod line
now includes `*.so`), 21-onboard-welcome. Relabelled to
9.3.14-rc1 / slim 8.9 MB 120 / full 18.7 MB 215 /
default 67.0 MB and re-rendered (rails 13–20, onboarding
21/25, installer states + day, gallery, screen specs);
before copies in `design/rounds/p17int-before/`.
SSH-already-unlocked precondition retained. Hero remains
2021 LCI lineart, not pre-LCI, likeness UNVERIFIED,
personal-use, out of bundles/export (Phase 17 addendum
in `design/HERO-LICENCE.md`; historical addenda carry
RC16-01 historical-line markers). Touch beyond proven
key row 49/92 UNVERIFIED.

## Version chain and marker drop

- `build_bundle.VERSION = 9.3.14-rc1`,
  `PHASE17_DEFAULT = True`; build/verify force Phase 17;
  `--phase17-licence` kept as no-op flag semantics like
  prior phases.
- Manifest no longer emits `phase17_licence`; installer
  removed it from `MANIFEST_KEYS` and `chain_hash`, so a
  crafted marker (any value, chain recomputed) refuses
  as an unknown key (updated licence test). Only Phase
  17 pins accept for the current bundle; superseded
  rollback rows stay label-exempt.
- `installer.MIN_BUNDLE_VERSION = (9, 3, 14, 1)`;
  signing `MIN_SIGNABLE_VERSION = (9, 3, 14, 1)`;
  ceremony pins updated to canonical 9.3.14
  size/hash/entries.
- Fix3 changed writeops logic, so the host RC bumps:
  **17.0.0-rc1, 37,036 B, sha256
  `b16075a0ea928553332e164e25046a467e343d306eafff01a16a362f5cd55cf4`,
  chain_root
  `14f494e21fd63eed3539e2a9d2fdfc8b45a40c5ec3dbff7c47636717a5a00077`,
  65 entries, UNSIGNED** (feature-manifest phase 17;
  15.0.0-rc1 never reused, 16 skipped — no Phase 16
  writeops change; test pins repinned).

## Team/audit/fix work integrated

- Team 1: RA16A-01 pin-slot called-body/dynamic/mutable
  rebind forms refused in every scope (dynamic
  primitives, exact immutable slot literals; static-
  parser residual disclosed); RA16A-02 nested-zip
  local-header field audit; RA16A-03 count already exact.
- Team 2: MShift 55950 + SaveDiag 55998 MDeck art
  (input-pinned, not redrawn), RB16-01 scoped wording,
  generator/pin-note prose refreshed, input pins
  174 → 177.
- Team 3: gate provenance re-verified (MDeck-added
  safety gates remain ours, not upstream: bounded-token
  `qcc -V` parse, build-time pair sha256, stub/refusal
  modes; stub is a C function symbol, not the upstream
  C++ `PluginAppInfo` ABI); porter licence-exit,
  `QNX_HOST` lookup, CMake env/rpath, `MSTROBE_GATES=0`
  compile refusal, nm-absent named refusal, audit
  needles 24 Makefile + 17 CMake. Stub success compile
  remains unexercised without licensed qcc + real pair.
- Fix1 (audit A): A17A-01 free-space preflight counts
  cross-device replaced-tree/quarantine/restore copies +
  journal estimate; A17A-02 manual SSH process (exec
  bits incl. `*.so`, actual-Plugins inventory, host-key
  verification, stage/rename-publish, sync, reference
  hashes; empty Plugins dir warns); A17A-03/04/05
  holder whitespace/attribute forms, Windows folder
  collisions, honest HASHES/NEXT labels, write-failure
  refusal shape.
- Fix2 (audit B): RB17-02 exe-truth docs (now updated
  again at integration: embedded 9.3.13 superseded),
  RB17-03 hero wording, RB17-04 export exclusions,
  RB16-01 verified prepared → closed here. RB17-01 exe
  notice surface + Go licence text remains open in the
  exe scope (handoff in `docs/phase17-fix2-licence.md`).
- Fix3 (audits D/C): D17-01 leased selective scan (all
  modes under foreground + 42861 lease + NBT-AAD-busy
  discipline, plan bound to report); D17-02 xDrive DSC
  identity gate (F150 `0F1860/0F2510/0F2850` write,
  DSC_G11 `0F2100` status-only, no bypass flag, restore
  semantics narrowed and labelled, simulate 48 → 49);
  D17-03..07 lows (CBS already-100, strobe pacing,
  duplicate-DTC refusal, twin-equal parity, vector
  counts logic 2,843/2,666 + workers 1,385/1,048).

## Synthetic rehearsal and superseded handling

Synthetic Plugins tree with foreign `NbtAad` (136) and
`NBTApps` (137), each with manifest, nested binary,
symlink, FIFO and hardlink, plus old marked MTools
(claiming 266):

- Dry-run slim rc 0, 11 apps, TOTAL 66,951,365 B, KEEP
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
- Superseded 9.3.13 slim and full install loads refuse
  (exact-version allowlist, installable exactly
  9.3.14-rc1); rollback-load (`allow_superseded=True`)
  OK for 9.3.13 slim/full, 9.3.12 slim and 9.3.0 slim;
  rollback range 9.3.0–9.3.13 with 9.2.1 format-1
  exception. `dist/SUPERSEDED.txt` updated (29 bundles).

## Verification (exact counts)

- `framework/ci.sh`: **904 tests, exit 0, CI OK**;
  invariants OK; native logic vectors 2,843 total /
  2,666 unique; workers 1,385 total / 1,048 unique;
  gcc/ASan+UBSan OK; `writeops.simulate_all()` 49
  checks OK. (878 + 8 Team 3 + 18 Fix3.)
- Bundle/installer suite: **224/224 OK**
  (16+19+20+9+19+16+13+10+15+10+9+8+15+9+8+8+4+7+9;
  196 + 7 Team 1 + 9 licence + 8 Fix1 + 4 Fix2).
  Combined ci + bundle = **1128**.
- Signing suite: **45/45 OK** (40 + 4 Team 1 + 1 Fix1).
- Porter suite: **10/10 OK**.
- UI checker: **ALL CHECKS PASS** (bundle-rail 11/11,
  primary-fill-rail 76/76, hit-slop 18/18, state focus
  99/99 +6 redirect +20 N/A = 125, dims/contrast/focus/
  hero/terminology/gallery/self-test incl. RC16 cases).

Integration drift fixes: 14 stale-bundle verify
assertions reverted to `[]`; version pins moved
9.3.13 -> 9.3.14 across tests/design/docs (historical
phase/audit records left as history, hero addenda
RC16-01-marked); newer-bundle test moved to 9.3.15;
marker-tamper test now asserts any marker refuses;
phase16 licence notice phrases moved to RB16-01
wording; ci.sh simulate/RC pins 49/17.0.0-rc1;
vector-count test 2,843; ceremony string syntax error
caught by the signing suite and fixed; screen 16 chmod
line includes `*.so`; generator docstrings + input pins
refreshed to integrated truth (pins stay 177).

## Percentages (unchanged, not raised)

- Installable candidate **11/11** default connectors
  260–270 in slim+full; full adds 271/272×3/274/105/
  112/118; **273 Updates absent 0/1**.
- Car-proven renumbered set **0/11 (0%)**.
- MDeck-native QNX payload **0/15 (0%)**.
- Overall judgement **60–70%** to car-proven v1,
  unchanged. Phase 17 closed the Phase 16 re-audit
  residuals, removed two trademark/font residuals and
  hardened installer/logic/native gates; cap remains no
  car proof, HealthOwlFS W20204I load unproven,
  SDP/native 0/15 UNVERIFIED, 273/twin-bank/MStrobe
  gates compiled-in missing, the maintainer decisions outstanding.

## Public export

Re-prepared locally via
`~/workspace/mdeck-github-export/prepare.py` and
full-tree audited; **not pushed** (push is the maintainer-gated).
Exclusions re-checked for Phase 17 (RB17-04):
`docs/phase17-team2-licence.md`, Phase 17 audits A/B/C/D
and `docs/phase17-fix2-licence.md` are in
`EXCLUDED_DOCS`; Team 1/3, Fix1/Fix3 and this
integration doc are included per the established
pattern. 307 files total incl. EXPORT.md,
4,838,351 bytes excl. EXPORT.md (limits 2000 files /
16 MiB). Canonical pins in EXPORT.md read 9.3.14 slim
8,904,002 `5d165d09…0e0` / full 18,679,909
`e2e4127c…d06`. No PNGs/binaries/zips, no hero artwork
files (text references only), no
`framework/installer-exe/` code (research doc only),
phone/Drive/home-path/private-key scans clean, VIN-like
hits only sanitized fake `WBS00000000000000`, email hit
only `getpeername@libsocket.so.2` false positive,
maintainer name only intentional MIT lines.

## Residuals and the maintainer decisions

- RB17-01 installer-exe conditional/not-clean notice
  surface + Go-dependency licence text: open, separate
  exe scope; embedded bundle now superseded 9.3.13;
  exe distribution intent is the maintainer's decision. Do not
  hand the exe to anyone until fixed there.
- Signing ceremony go / counter allocation A13-A2/C02 /
  seed storage; counter-state anti-downgrade opt-in
  until key exists; journal checksum is integrity, not
  authentication.
- Parked install session, slim first, staged
  HealthOwlFS.
- Tune vendor; AirPlay GPL in/out; extras/launcher set;
  RoadJet menu name; hero likeness and hero in
  full/personal bundle (not added); release signing
  key; QNX SDP route; public export push.
- Slim conditional residuals: 25 carved ELF, MStrobe
  pack 6 carved entries + M5 Competition picture/lamp
  layers + badge trademark art, 4 iDriveDeck
  packages-inference files, RoadJet menu text,
  folder/lib/worker names, upstream screen-pack/image
  art, `BMW Orange`, connector allocation 260–270
  unowned, 273 absent. Full-bundle blockers B14-1/B14-2
  unchanged; personal-only as a whole.
- HealthOwlFS/ExhaustOwl W20204I load unproven;
  MStrobe gates OFF upstream; DA2E/speed/ignition
  witnesses, flap variant, DSC_G11 write (status-only
  until car evidence + the maintainer-approved first-write gate),
  CBS/tune twin mirroring await car evidence.
- Native: licensed SDP 6.5 + real pair + RHMI C++
  plugin/SDK/DescFiles + worker mains + HSFZ/lease +
  parked-car proof; stub success compile unexercised;
  PIC libgcc/`__aeabi` not gated; licence-flake retry
  not mirrored; CMake runtime-soname symlink and QNX
  env defaults not mirrored (divergences labelled in
  the Team 3 gate table, none presented as upstream).

## Addendum — Phase 17 re-audit fix (2026-12-14, PC only)

Re-audits C+D (`docs/phase17-reaudit-CD.md`: Medium 1, Low 2,
Info 1) and A+B (`docs/phase17-reaudit-AB.md`: Low 1 new,
RB17-01 exe Medium open separate scope) fixed in
`docs/phase17-reaudit-fix.md`: RD17-01 xDrive verify-pending
restore bypass closed in canonical workers + writeops
adapter + C mirror (write-sent tracked separately;
status-only DSC_G11/unknown/no identity never emits
2E DBE1), RD17-02 historical Phase 14/15/16 notes restored
+ checker exemption clause-scoped, RD17-03 scan plan state
on refusal/bad kwarg, RD17-04 decision-font guard AST
forms, RA17AB-01 Phase 17 re-audit docs export-excluded.
Shipped bundle bytes unchanged -- canonical 9.3.14-rc1
slim/full hashes above re-verified, no rebuild/relabel.
Host RC bumped 17.0.0-rc1 -> **17.0.1-rc1** (37,080 B,
sha256 `8a4850ece42e4a81bdef77610d0faf7588f88fcd8a15d80368c449a2283aa5ac`,
chain_root `e47551116bcac86976f8a75f5719768de2f25656a0665fa5da60b3ff3e9dd339`,
65 entries, UNSIGNED) because RD17-01 changed manifest
bytes; neither version reused. Counts: ci.sh **913** +
bundle **224/224** = **1137**; signing **45/45**; porter
**10/10**; UI checker **ALL CHECKS PASS**; simulate **50**
checks; workers vectors **1,411/1,052**. Percentages
unchanged: candidate 11/11, car-proven 0/11, native 0/15,
overall 60-70%. Export re-prepared + audited, not pushed.
`framework/installer-exe/` untouched; RB17-01 remains open
there. Nothing on car/pushed/authors.
