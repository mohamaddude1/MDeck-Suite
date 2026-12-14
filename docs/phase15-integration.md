# Phase 15 INTEGRATION — 9.3.12-rc1 (2026-12-14, PC only)

Coordinator integration of Phase 15 audits A–D and team reports
1 (improvement), 2 (UI), 3 (framework). Canonical before
integration: 9.3.11-rc1. Canonical after: **9.3.12-rc1** (never
reuse 9.3.11). Nothing on the car, nothing pushed, no authors
contacted, no purchases, no real signing key.
`framework/installer-exe/` untouched and not read. NBT-AAD is
foreign via NBTApps, detection-only. Hero artwork is
personal-use/design-only and out of bundles and export.

## Canonical bundles (exact)

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| `framework/installable-routes/dist/mdeck-suite-9.3.12-rc1-slim.zip` (conditional default 260–270, not clean) | 8,873,902 B | 120 | `b333ef91b92ca8affecb2341237c14f0e8e1d6a5ca00fb9012e38ccc764f28a0` |
| `framework/installable-routes/dist/mdeck-suite-9.3.12-rc1.zip` (full, personal-only, do not redistribute) | 18,649,825 B | 215 | `56a2f1e47c3ef1c81e283b97030c7004b7ed4846ed9201984f6a6d516d6e511e` |

Builder `verify` problems `[]` for both. Rebuild byte-identical
across `PYTHONHASHSEED` (dist slim seed 999 / full seed 42;
opposite-seed rebuilds `cmp` clean). All 25/25 `dist/*.zip.sha256`
sidecars `sha256sum -c` OK. Bundles UNSIGNED; authenticity is the
out-of-band sha256 only. Embedded `installer.py` identical in
slim/full/on disk (220,603 B, sha256
`b20c7afcc00b02dd5d2e19f653b572210ddc229cf8e360f8b1422242deac3fdf`).
No hero/PNGWing/lineart/NbtAad/NBTApps entry names in either bundle.

Default installed set: 11 apps 260–270, 106 files,
66,930,941 B (66.9 MB rounded; per-app rounded MB unchanged).

Census (manifest `source_counts`, notes missing 0):
- Slim, 118 listed files: cal 34, cal-carved 28,
  cal-source-generated 5, idd-source 4, idd-source-generated 2,
  idd:road-jet.zip 2, idd:sportdeck.zip 2, mdeck-generated 29,
  owl 5, upstream licence/notice 7.
- Full, 213 listed files: cal 62, cal-carved 55,
  cal-source-generated 5, idd-source 6, idd-source-generated 2,
  idd:road-jet.zip 2, idd:sportdeck.zip 2, idd:xdrive.zip 9,
  mdeck-generated 45, owl 10, upstream licence/notice 15.

Slim remains **conditional, not clean**: 25 carved ELF +
MBoost/MShift/MStrobe carved packs (= carved 28), 4 iDriveDeck
packages-inference lib/worker files, trademark names/art,
connector allocation unowned. Full remains **personal-only**
(MCodes private DTC titles, tune private-build, AirPlay GPL
source mismatch).

## Visual QA — five Cal image packs, flip all five

Compared generated packs vs shipped 9.3.11 slim packs, raw and
shipped-equivalent (with builder 55998 header / 59000 preview
replacements), entry order/set, PNG dimensions, pixel/fringe
deltas, contact sheets and zooms reviewed visually.

| Pack | Entries | Shipped-equivalent result |
|---|---:|---|
| MService | 3 | byte/pixel identical 3/3, visible diff 0 |
| MTools | 3 | pixel identical 3/3, byte 2/3 (1×1 blank encoding), visible diff 0 |
| SaveDiag | 3 | byte/pixel 2/3; only 55998 header differs, 1,815 visible px, same text/layout, Liberation Sans glyph substitution |
| MTemps | 94 | byte 6/94, pixel 25/94; visible diff mostly alpha 254→255/fringe and glyph deltas; labels/digits/layout unchanged |
| MLaunch | 130 | byte/pixel 8/130; text/digit tile glyph/fringe deltas only; layout/labels unchanged |

Entry order/set and PNG dimensions identical for all five.
Decision: **flip ON all five** — defensible because layout and
labels are unchanged and deltas are the disclosed Liberation
Sans substitution for unshipped Arial plus fringe/alpha; never
claimed byte-identical. No pack excluded. Slim carved 33→28,
full carved 60→55. Deferred packs MBoost/MShift/MStrobe and all
25 carved ELF remain carved.

## Version chain and marker drop

- `build_bundle.VERSION = 9.3.12-rc1`, `PHASE15_DEFAULT = True`;
  build/verify force Phase 15; `--phase15-cal-images` kept as
  no-op flag semantics like prior phases.
- Manifest no longer emits `phase15_cal_images`; installer
  removed it from `MANIFEST_KEYS` and `chain_hash`, so a crafted
  marker refuses as an unknown key (new bundle test).
  `source_counts` attribution census (B15-03) is required.
- `installer.MIN_BUNDLE_VERSION = (9, 3, 12, 1)`;
  signing `MIN_SIGNABLE_VERSION = (9, 3, 12, 1)`; ceremony pins
  updated to canonical 9.3.12 size/hash/entries.
- Writeops logic changed in Phase 15, so feature manifest phase
  14→15 and host RC bumped (never reuse): **15.0.0-rc1,
  36,930 B, sha256
  `035f9a702671bafc1e2710173eb83c21d398561e67ff178c3cf21e242aea4f6a`,
  chain_root
  `7dc9da59f3cf0c24a221fd275c1d5ce8711d989f5a861c469e546437cc646e25`,
  65 entries, UNSIGNED**, verify `[]`. Unbumped 14.0.0-rc1-name
  measurement: 36,936 B, sha256 `04f37f3b…ea59`; pipeline now
  refuses 14.0.0-rc1 reuse.

## A15-04 signing zip-differential mirror

Implemented in `framework/signing/mdeck_sign.py` with 4 new
synthetic tests (`test_phase15_integration_signing.py`, no real
key): EOCD `n_disk == n_total == entry_count`, central-directory
offset must not move under local-header parsing, and per-entry
`volume`/`create_system`/`internal_attr`/external-attr low byte
must match installer parity.

## Synthetic rehearsal and superseded handling

Disk scratch used (`TMPDIR` on disk; `/tmp` tmpfs was 97% full).
Synthetic Plugins tree with foreign `NbtAad` (136) and
`NBTApps` (137), each with manifest, nested binary, symlink,
FIFO and hardlink, plus old marked MTools:

- Dry-run slim rc 0, 11 apps, TOTAL 66,930,941 B, KEEP
  NBTApps/NbtAad, REPLACE MTools; output in
  `framework/installable-routes/dist/dry-run-diff.txt`.
- Install rc 0, added 11, replaced MTools, verified true,
  signed false.
- User file added inside MTools, rollback rc 0: file quarantined
  to `backup/mdeck-rollback-quarantine/MTools/user-added.txt`,
  journal invalidated, old marked MTools restored, added apps
  removed.
- Foreign `NbtAad`/`NBTApps` trees byte-identical before/after
  dry-run+install+rollback, including symlink target, FIFO and
  hardlink inode/content.
- Superseded 9.3.11 slim and full install dry-runs exit 2 with
  superseded refusal naming installable exactly 9.3.12-rc1.
  Rollback-load (`allow_superseded=True`) OK for 9.3.11 slim,
  9.3.11 full and 9.3.0 slim; rollback range 9.3.0–9.3.11 with
  9.2.1 format-1 exception. `dist/SUPERSEDED.txt` updated.

## Design

Relabelled to 9.3.12 exact sizes and re-rendered installer/
onboarding/state/day screens, gallery and screen specs; pixel
diffs vs before copies confined to version-label glyphs.
Screenshot-reviewed 14-installer-inventory and 21-onboard-welcome
full-size. SSH-already-unlocked precondition retained (CD14-01).
Hero remains 2021 LCI lineart, not pre-LCI, likeness UNVERIFIED,
personal-use, out of bundles/export. Touch beyond proven key
row 49/92 UNVERIFIED.

## Verification (exact counts)

- `framework/ci.sh`: **865 tests, exit 0, CI OK**; invariants OK;
  native logic vectors 2,839 total / 2,663 unique; workers
  1,358 total / 1,026 unique; gcc/ASan+UBSan OK;
  `writeops.simulate_all()` 48 checks OK.
- Bundle/installer suite: **179/179 OK** (16+19+20+9+19+16+13+10
  +15+10+9+8+15). Combined ci + bundle = **1044**.
- Signing suite: **37/37 OK** (33 + 4 new A15-04 tests).
- Porter suite: **9/9 OK**.
- UI checker: **ALL CHECKS PASS** x3 byte-identical (bundle-rail 11/11,
  primary-fill-rail 76/76, hit-slop 18/18, state focus
  99/99 +6 redirect +20 N/A = 125, dims/contrast/focus/hero/
  terminology/gallery/self-test).

Integration drift fixes: stale PHASE15-PREPARED verify lists
reverted to `[]`; bundle fixture computes exact `source_counts`
per app row; ceremony string syntax error caught by signing
suite and fixed; user-guide superseding-list typo corrected;
stale test assertions verified `[]` where canonical.

## Percentages (unchanged, not raised)

- Installable candidate **11/11** default connectors 260–270 in
  slim+full; full adds 271/272×3/274/105/112/118;
  **273 Updates absent 0/1**.
- Car-proven renumbered set **0/11 (0%)**.
- MDeck-native QNX payload **0/15 (0%)**.
- Overall judgement **60–70%** to car-proven v1, unchanged.
  Phase 15 closed A–D host findings, SSH explicitness, signing
  zip mirror, slim carved 33→28 and attribution completeness;
  cap remains no car proof, HealthOwlFS W20204I load unproven,
  SDP/native 0/15 UNVERIFIED, 273/twin-bank/MStrobe gates
  compiled-in missing, the maintainer decisions outstanding.

## Public export

Re-prepared locally via `~/workspace/mdeck-github-export/prepare.py`
and full-tree audited; **not pushed** (push is the maintainer-gated).
291 files total incl. EXPORT.md, 4,541,332 bytes excl. EXPORT.md
(limits 2000 files / 16 MiB). Canonical pins in EXPORT.md read
9.3.12 slim 8,873,902 `b333ef91…a0` / full 18,649,825
`56a2f1e4…1e`. No PNGs/binaries/zips, no hero artwork files
(text references only), no `framework/installer-exe/` code
(research doc only), Phase 15 audit B licence doc excluded,
phone/Drive/home-path/private-key/token scans clean, VIN-like
hits only sanitized fake `WBS00000000000000`, email hit only
`getpeername@libsocket.so.2` false positive, maintainer name
only intentional MIT lines.

## Residuals and the maintainer decisions

- Signing ceremony go / counter allocation A13-A2/C02 / seed
  storage; counter-state anti-downgrade opt-in until key exists;
  journal checksum is integrity, not authentication.
- Parked install session, slim first, staged HealthOwlFS.
- Tune vendor; AirPlay GPL in/out; extras/launcher set; RoadJet
  menu name; hero likeness and hero in full/personal bundle
  (not added); release signing key; QNX SDP route; public
  export push; installer-exe rebuild for 9.3.12 (separate scope,
  untouched here).
- HealthOwlFS/ExhaustOwl W20204I load unproven; MStrobe gates
  OFF upstream; DA2E/speed/ignition witnesses, flap variant,
  DSC_G11, CBS/tune twin mirroring await car evidence.
- Makefile `qnx-stub` compile unexercised (no qcc); refusal
  verified by Team 1.
