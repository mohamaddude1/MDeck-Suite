# Phase 19 INTEGRATION — 9.3.16-rc1, FINAL 9.3.17-rc1 (2026-12-14, PC only)

> FINAL section at the end of this file governs current
> truth (9.3.17-rc1); the 9.3.16-rc1 record below is
> superseded history.

Coordinator integration of Phase 19 teams 1 (improvement,
`docs/phase19-team1-improvement.md`), 2 (UI unit truth,
`docs/phase19-team2-ui.md`) and 3 (native/signing,
`docs/phase19-team3-native-signing.md`), audits A-D
(`docs/phase19-audit-*.md`) and fixes 1 (installer/export,
`docs/phase19-fix1.md`), 2 (UI, `docs/phase19-fix2-ui.md`)
and 3 (logic/signing/native, `docs/phase19-fix3.md`), plus
independent reaudit probes below. Canonical before
integration: 9.3.15-rc1 (1174 tests). Canonical after:
**9.3.16-rc1** (never reuse 9.3.15). Nothing on the car,
nothing pushed, no authors contacted, no purchases, no real
signing key. `framework/installer-exe/` untouched (separate
scope; current exe truth from disk below). NBT-AAD is
foreign via NBTApps, detection-only. Hero artwork is
personal-use/design-only and out of bundles and export.

## Canonical bundles (exact)

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| `framework/installable-routes/dist/mdeck-suite-9.3.16-rc1-slim.zip` (conditional default 260–270, not clean) | 8,912,504 B | 120 | `a56887deeb56514f1d4043731324b1f7b21a1edc1b5d2891bc1f9c27a3c7914d` |
| `framework/installable-routes/dist/mdeck-suite-9.3.16-rc1.zip` (full, personal-only, do not redistribute) | 18,688,407 B | 215 | `e482d9fcace38805fc6c8b04ed19043b85282906614f74d6bb94b04d9e4cef11` |

Builder `verify` problems `[]` for both. Rebuild
byte-identical across `PYTHONHASHSEED` (slim seed 999 /
full seed 42, `cmp` clean vs dist). All 33/33
`dist/*.zip.sha256` sidecars `sha256sum -c` OK. Bundles
UNSIGNED; authenticity is the out-of-band sha256 only.
Embedded `installer.py` identical in slim/full/on disk
(284,784 B, sha256
`d1a38cc77f1edfb054efb1bdfc4dbbd499cc7880aa7ec77eade4e4e5eb853a1b`).
No hero/PNGWing/lineart/NbtAad/NBTApps/diagbridge entry
names in either bundle (census).

Default installed set: 11 apps 260–270, 106 files,
66,951,365 B (67.0 MB rounded; slim 8.9 MB, full 18.7 MB
rounded, unchanged).

Census unchanged from Phase 18 (118 slim / 213 full listed
files): slim carved 26 (25 ELF + MStrobe pack, 6/26
entries carved), 4 iDriveDeck packages-inference
lib/worker files, trademark names/art, connector
allocation unowned — slim remains **conditional, not
clean** at its proven floor. Full remains
**personal-only** (MCodes private DTC titles, tune
private-build, AirPlay GPL source mismatch).

## Installer-exe truth (separate scope, untouched)

Current exe on disk:
`framework/installer-exe/MDeck-Installer-9.3.15-rc1.exe`
(= `mdeck-installer.exe`, `SHA256SUMS.txt` agrees),
15,991,296 B, sha256
`789e4a6756e29a58863a135e181571b50d9e87f546e1fd916c2bdc733caecd5d`,
UNSIGNED. It embeds the superseded 9.3.15-rc1 slim bundle
byte-identically (verified by containment; the 9.3.16 slim
is not in it), so it needs a rebuild against 9.3.16-rc1 in
the exe scope. RB17-01 notice substance is fixed in this
exe (audit B); remaining exe blockers restated per RB19-02:
superseded embed + A18A-01/02/03 mediums + RB19-03 (no
MDeck MIT text on the exe's own Licences surface). Do not
hand the exe to anyone until that scope closes them.
Nothing under `framework/installer-exe/` was modified here.

## Signing container mirror (A19A-02, closed at integration)

Fix1 left the signing-tool mirror of the outer-container
checks to integration. It was missing and is now closed in
`framework/signing/mdeck_sign.py`: `_check_local_headers`
compares local version-needed and DOS time/date against
central (installer parity), `bundle_identity` bounds
central version ≤20 and stored/deflate for every bundle,
and a real mdeck-suite bundle is pinned to the shipped
census exactly (extract=create=20, deflate, 1980-01-01),
so a consistent local+central retime or version-45
container refuses to sign/verify. Regression test added
(`test_phase19_signing.py`, signing suite 52 -> 53); one
real-named synthetic fixture moved to the shipped census.
Ceremony dry-run D01–D13 pass against the 9.3.16 pins
(report phase 19); pin/revocation slots empty, UNSIGNED.

## Independent reaudit probes (integration)

Probed directly, not via the teams' tests:

- A19A-01: `<connector><b>266</b></connector>`,
  `<pluginAppConnector>266</pluginAppConnector>`,
  `<connector-id>266</connector-id>` and
  `data-connector-id="266"` all claim 266 beside
  `<id>136</id>`; shipped shape
  `<pluginAppConnector><type>Etch</type><id>264</id>…`
  claims exactly `{264}`.
- A19A-02/03: canonical verify `[]` both variants;
  signing identity reads canonical 9.3.16 slim; outer-zip
  and nested-pack mutations are covered by Fix1 + the new
  signing-mirror test above.
- Version chain in sync: `build_bundle.VERSION =
  9.3.16-rc1`, `installer.MIN_BUNDLE_VERSION =
  (9, 3, 16, 1)`, signing `MIN_SIGNABLE_VERSION =
  (9, 3, 16, 1)`; ceremony pins repinned to canonical
  size/hash/entries; newer-bundle test moved to 9.3.17.
- Exe containment re-measured (above); exe untouched.

Screens eyeballed full-size after relabel:
14-installer-inventory (Bundle 9.3.16-rc1, slim 8.9 MB
120 / full 18.7 MB 215, SSH precondition intact),
21-onboard-welcome (bundle 9.3.16-rc1 subtitle, Tap?
footer, hero LCI + likeness-unverified footer). Relabel
census: 27 PNGs changed (13/14–20/21/25 base + gallery
sheet + installer/onboarding states/day + day sheet), 39
byte-identical; before copies `design/rounds/p19int-before/`.
Hero remains 2021 LCI lineart, not pre-LCI, likeness
UNVERIFIED, personal-use, out of bundles/export (Phase 19
addendum in `design/HERO-LICENCE.md`). Touch beyond proven
key row 49/92 UNVERIFIED.

## Version chain

- Bundle 9.3.15-rc1 -> **9.3.16-rc1** (Fix1 changed
  installer bytes; never reuse 9.3.15).
- Team 1/Fix3 changed writeops logic, so the host RC
  bumps: **19.0.0-rc1, 37,065 B, sha256
  `084d6e242737cc605bf22b1c4e3d7129526f489aa7b3a577a4dbe733a9dfe094`,
  chain_root
  `ddef8ef14b6e5f3cdbd57268e6b947eab733a34903d57f20068cb98aa7b80bb8`,
  65 entries, UNSIGNED** (feature-manifest phase 19;
  18.0.0-rc1 never reused; test pins repinned).

## Team/audit/fix work integrated

- Team 1: gate witnesses fail-closed (exact `(True, str)`
  only opens), malformed action containers cannot strand
  hand-backs, forged `sendable` wire shape re-validated,
  collector/lease/scan witnesses type-strict, lease socket
  state cannot wedge.
- Team 2: unit truth — every temperature °C, every bank
  delta psi, including unknown states; checker
  `unit_truth_issues`.
- Team 3: PIC libgcc linked + `__aeabi_*` gated
  (OwlDrive basis, gating MDeck-added), `qcc -V`
  licence-retry probe only (compile/link never retried),
  CMake runtime-soname links + QNX env defaults at
  Makefile parity, signing counter-claim validation +
  exclusive claim lock; gate needles Makefile 28 /
  CMake 23.
- Audit A (Info ×3) / Fix1: A19A-01 holder/inventory
  residual forms, A19A-02 outer-zip version/mtime parity,
  A19A-03 installer-load nested-pack + folder-notice
  parity (shared checker); RB19-01 export prepare
  fail-closed + Phase 19 audit denylist.
- Audit B: RB19-02 stale canonical doc surfaces restated
  at this integration (installable-routes README
  phase/test-count labels, `design/NOTICES.md` Phase 19
  verified, exe blockers restated as superseded embed +
  A18A-01/02/03 + RB19-03); RB19-04 export re-prepared
  below. Slim floor / full personal-only unchanged
  (High ×2 redistribution-only, Medium slim floor, gated).
- Audit C / Fix2: C19-01 living-doc hero provenance /
  geometry / defaults corrected + checker-guarded,
  C19-02 likeness unverified in-frame on 21/25, C19-03
  Tap? qualification, C19-04 stale comments.
- Audit D / Fix3: D19-01 strobe step caps/backwards
  clock, D19-02 pin `frozenset` shadowing, D19-03
  BaseException hand-back, D19-04 FLM unhashable,
  D19-05 twin debounce replay (Python + C), D19-06 C
  balance config, D19-07 C counter overflow, D19-08
  grouped helpers + release-condition binding, D19-09
  textual audit `#if 0`, D19-11 STOP tracking + signing
  write race. D19-10 (abandon exit) deliberately not
  taken — recoverability design call for the maintainer.

## Synthetic rehearsal and superseded handling

Synthetic Plugins tree with foreign `NbtAad` (136) and
`NBTApps` (137), each with manifest, nested binary,
symlink, FIFO and hardlink, plus old marked MTools
(claiming 266):

- Dry-run slim: 11 apps, TOTAL 66,951,365 B, KEEP
  NBTApps/NbtAad, REPLACE MTools; output in
  `framework/installable-routes/dist/dry-run-diff.txt`.
- Install verified true, signed false, replaced MTools.
- User file added inside MTools, rollback: file
  quarantined to
  `backup/mdeck-rollback-quarantine/MTools/user-added.txt`,
  old marked MTools restored, added apps removed.
- Foreign `NbtAad`/`NBTApps` trees byte-identical
  before/after install+rollback, including symlink
  target, FIFO, hardlink inode/content and modes.
- Superseded matrix (every dist bundle, own correct
  sha256, current installer): install-load OK exactly
  canonical 9.3.16 slim+full (2), refuse 31;
  rollback-load (`allow_superseded=True`) OK 32
  (9.3.0–9.3.16 slim+full), refuse only format-1
  9.2.1-rc1. `dist/SUPERSEDED.txt` updated (33 bundles).

## Verification (exact counts)

- `framework/ci.sh`: **1020 tests, exit 0, CI OK**;
  invariants OK; native logic vectors 2,843 total /
  2,666 unique; workers 1,411 total / 1,052 unique;
  gcc/ASan+UBSan OK; `writeops.simulate_all()` 50
  checks OK. (945 + 23 Team 1 + 21 Team 3 + 31 Fix3.)
- Bundle/installer suite: **236/236 OK**
  (16+19+20+9+19+16+13+10+15+10+9+8+15+9+8+8+4+7+9+5+7;
  229 + 7 Fix1). Combined ci + bundle = **1256**.
- Signing suite: **53/53 OK** (52 + 1 A19A-02 mirror).
- Porter suite: **10/10 OK**.
- UI checker: **ALL CHECKS PASS** (HU touch 18/18,
  installer 7/7, dims 26/26, contrast 36/36, focus
  25/25, state focus 99/99 +6 redirect +20 N/A = 125,
  hero band PASS, day contrast 36/36, state dims 38/38,
  terminology/gallery PASS, hit-slop 18/18, parity
  18/18, grid PASS, focus-pixel 50/50,
  primary-fill/rail 76/76, bundle-rail 11/11,
  font-floor PASS, self-test PASS).

Integration drift fixes: stale-bundle verify assertions
reverted to `[]` (canonical rebuilt); version/hash/size
pins moved 9.3.15 -> 9.3.16 across tests/design/docs
(historical phase/audit records left as history, hero
addenda historical-marked, design phase-history clauses
checker-exempt); newer-bundle test moved to 9.3.17;
manifest phase pins 18 -> 19; ci.sh RC pin 19.0.0-rc1;
exe-truth test updated to the 9.3.15 exe / superseded
truth; ceremony pins + report phase repinned; synthetic
fixtures in `test_phase10_framework` /
`test_qa_phase9_installable` gained folder notices
(A19A-03) and the selection-scoped count moved 5 -> 6;
writeops bundle prose repinned.

## Percentages (unchanged, not raised)

- Installable candidate **11/11** default connectors
  260–270 in slim+full; full adds 271/272×3/274/105/
  112/118; **273 Updates absent 0/1**.
- Car-proven renumbered set **0/11 (0%)**.
- MDeck-native QNX payload **0/15 (0%)**.
- Overall judgement **60–70%** to car-proven v1,
  unchanged. Phase 19 closed the audit residuals but
  added no car proof and no native payload; cap remains
  no car proof, HealthOwlFS W20204I load unproven,
  SDP/native 0/15 UNVERIFIED, 273/twin-bank/MStrobe
  gates compiled-in missing, the maintainer decisions outstanding.

## Public export

Re-prepared locally via
`~/workspace/mdeck-github-export/prepare.py` and
full-tree audited; **not pushed** (push is the maintainer-gated).
Phase 19 audit docs are export-excluded as a class
(`docs/phase19-audit-*.md` in `EXCLUDED_DOCS`, RB19-01
fail-closed audit); team/fix/integration docs are
included per the established pattern. 329 files total
incl. EXPORT.md, 5,269,478 bytes excl. EXPORT.md (limits
2000 files / 16 MiB); audit hits exactly the labelled
false positives (sanitized fake VIN, QNX symbol
email-shaped string, hero-artwork prose mentions, MIT
copyright name in LICENSE/prepare.py), phone/Drive/
home-path/private-key/hero-source-URL scans clean.
Canonical pins in EXPORT.md read
9.3.16 slim 8,912,504 `a56887de…914d` / full 18,688,407
`e482d9fc…ef11`. No PNGs/binaries/zips, no hero artwork
files (text references only), no
`framework/installer-exe/` code (research doc only).

## Residuals and the maintainer decisions

- Installer-exe scope: rebuild against 9.3.16-rc1,
  A18A-01/02/03 + RB19-03 gated there; embedded bundle
  superseded 9.3.15; do not hand the exe to anyone until
  fixed there. RB17-01 notice substance fixed in the
  current exe.
- Signing ceremony go / counter allocation C02 / seed
  storage C03; counter-state anti-downgrade opt-in until
  key exists; installer-side counter lock still bundle
  scope; journal checksum is integrity, not
  authentication.
- D19-10 abandon exit (verify-only xDrive / second-bank
  flap): not taken, the maintainer design call; DSC_G11 `0F2100`
  status-only.
- Parked install session, slim first, staged
  HealthOwlFS.
- Tune vendor; AirPlay GPL in/out; extras/launcher set;
  RoadJet menu name; hero likeness and hero in
  full/personal bundle (not added); MDeck-original
  MStrobe button/hint art; release signing key; QNX SDP
  route; public export push.
- Slim conditional residuals: 25 carved ELF, MStrobe
  pack 6 carved entries + trademark art, 4 iDriveDeck
  packages-inference files, RoadJet menu text,
  folder/lib/worker names, upstream screen-pack/image
  art, `BMW Orange`, connector allocation 260–270
  unowned, 273 absent. Full-bundle blockers unchanged;
  personal-only as a whole.
- HealthOwlFS/ExhaustOwl W20204I load unproven;
  MStrobe gates OFF upstream; DA2E/speed/ignition
  witnesses, flap variant, DSC_G11 write (status-only
  until car evidence + the maintainer-approved first-write gate),
  CBS/tune twin mirroring await car evidence.
- Native: licensed SDP 6.5 + real pair + PIC libgcc on
  a porter host + RHMI C++ plugin/SDK/DescFiles + worker
  mains + HSFZ/lease + parked-car proof; stub success
  compile unexercised with real qcc/pair.

---

# Phase 19 FINAL INTEGRATION — 9.3.17-rc1 (2026-12-14, PC only)

Final coordinator integration after the independent
re-audits (`docs/phase19-reaudit-AB.md`,
`docs/phase19-reaudit-CD.md`) and the Fix2-cycle
(`docs/phase19-fix2-cycle.md`, R19AB-01..04 +
RCD19-01..05, all host-fixable Low/Info). Everything
above this section is the Phase 19 integration record
for the now-superseded 9.3.16-rc1; this section governs
current truth. Canonical before FINAL: 9.3.16-rc1
(1256 tests, stale by exactly the bundled-installer
verify item after Fix2-cycle changed installer bytes).
Canonical after: **9.3.17-rc1** (never reuse 9.3.16).
Nothing on the car, nothing pushed, no authors
contacted, no purchases, no real signing key.
`framework/installer-exe/` untouched (separate scope;
exe truth below). NBT-AAD is foreign via NBTApps,
detection-only. Hero artwork is personal-use/
design-only and out of bundles and export.

## Canonical bundles (exact, FINAL)

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| `framework/installable-routes/dist/mdeck-suite-9.3.17-rc1-slim.zip` (conditional default 260–270, not clean) | 8,913,996 B | 120 | `c5b2379d396fee8300916d3af0a130e4a3fcfafca96212a5a2d3d0ce5f1803bb` |
| `framework/installable-routes/dist/mdeck-suite-9.3.17-rc1.zip` (full, personal-only, do not redistribute) | 18,689,911 B | 215 | `51050b3099ed6e7da99ac83263758a25886d7285594ccd568b7dfb803ee9225e` |

Builder `verify` problems `[]` for both. Rebuild
byte-identical across `PYTHONHASHSEED` (slim seed 999 /
full seed 42, `cmp` clean vs dist). All 35/35
`dist/*.zip.sha256` sidecars `sha256sum -c` OK. Bundles
UNSIGNED; authenticity is the out-of-band sha256 only.
Embedded `installer.py` identical in slim/full/on disk
(289,486 B, sha256
`366c2f122d78919abcfb662ecb3b657c5481bb4443ce11b90b0fe57b056842a5`).
No hero/PNGWing/lineart/NbtAad/NBTApps/diagbridge entry
names in either bundle (census).

Default installed set unchanged: 11 apps 260–270, 106
files, 66,951,365 B (67.0 MB rounded; slim 8.9 MB, full
18.7 MB rounded, unchanged).

Census unchanged from Phase 19 integration (118 slim /
213 full listed files): slim carved 26 (25 ELF +
MStrobe pack, 6/26 entries carved), 4 iDriveDeck
packages-inference lib/worker files, trademark
names/art, connector allocation unowned — slim remains
**conditional, not clean** at its proven floor. Full
remains **personal-only** (MCodes private DTC titles,
tune private-build, AirPlay GPL source mismatch).

## Installer-exe truth (separate scope, untouched, FINAL)

Current exe on disk, unchanged at FINAL integration:
`framework/installer-exe/MDeck-Installer-9.3.15-rc1.exe`
(= `mdeck-installer.exe`, `SHA256SUMS.txt` agrees),
15,991,296 B, sha256
`789e4a6756e29a58863a135e181571b50d9e87f546e1fd916c2bdc733caecd5d`,
UNSIGNED. It embeds the superseded 9.3.15-rc1 slim
bundle byte-identically (the 9.3.17 slim is not in it),
so it needs a rebuild against 9.3.17-rc1 in the exe
scope. RB17-01 notice substance is fixed in this exe;
remaining exe blockers: superseded embed +
A18A-01/02/03 mediums + RB19-03 (no MDeck MIT text on
the exe's own Licences surface). Do not hand the exe to
anyone until that scope closes them. Nothing under
`framework/installer-exe/` was modified here.

## Version chain (FINAL)

- Bundle 9.3.16-rc1 -> **9.3.17-rc1** (Fix2-cycle
  R19AB-02/03 changed installer bytes; never reuse
  9.3.16). Version chain in sync:
  `build_bundle.VERSION = 9.3.17-rc1`,
  `installer.MIN_BUNDLE_VERSION = (9, 3, 17, 1)`,
  signing `MIN_SIGNABLE_VERSION = (9, 3, 17, 1)`;
  ceremony pins repinned to canonical
  size/hash/entries; newer-bundle test moved to 9.3.18.
- Fix2-cycle RCD19-04/05 changed host logic semantics
  (`workers.release_condition`, `StrobeGate` clock
  domain), so the host RC patch-bumps: **19.0.1-rc1,
  37,070 B, sha256
  `d587154d5c85d74ae2ade0b46fd316c46d816a1676a64a2ec7dc6426c885b741`,
  chain_root
  `7e43dbd27437dfa1fa0f4a0b711b0919f9799ffaed28b859c6a90f895383645c`,
  65 entries, UNSIGNED** (manifest phase stays 19;
  19.0.0-rc1 never reused; test pins repinned).
- Ceremony dry-run D01–D13 pass against the 9.3.17
  pins (report phase 19); pin/revocation slots empty,
  UNSIGNED.

## Fix2-cycle work integrated (FINAL)

- R19AB-01: export prepare excludes
  `docs/phase19-reaudit-*.md` as a class (pattern, not
  only the two named files); team/fix/integration docs
  remain included per pattern.
- R19AB-02: holder scan also claims inner-tag plus
  whitespace-split element text, `data_connector_id=`,
  generic `id=` and unclosed holder elements; shipped
  shape still claims exactly its connector.
- R19AB-03: nested packs refuse `CLOCK$`; per-folder
  notice check requires the invariant notice lines,
  shared installer-load/builder-verify helper, so a
  minimal/gutted notice refuses both alike.
- R19AB-04: stale superseding-list/comment labels
  fixed (list now starts 9.3.16-rc1).
- RCD19-01: legacy Phase-1 HTML/render.py labelled
  historical, render.py guard-retired, checker-scanned.
- RCD19-02: tap? qualification in screen specs,
  binding contracts, DESIGN living top and gallery
  prose; checker scans all of it.
- RCD19-03: checker unit-truth normalises
  escape/entity degree/delta forms and declared
  oil/Delta variants.
- RCD19-04: `release_condition` forged flap-handback
  steps (5000-digit, non-ASCII digits, non-string)
  release nothing instead of crashing.
- RCD19-05: `StrobeGate` one clock domain
  (0..1e12 s) at start/step/tick; absurd clocks refuse
  or hand back.

Screens relabelled 9.3.17-rc1 and re-rendered (13/14–20/
21/25 base + gallery sheet + installer/onboarding
states/day + day sheet): relabel census 27 PNGs
changed, 39 byte-identical; before copies
`design/rounds/p19final-before/`. Eyeballed full-size:
14-installer-inventory (Bundle 9.3.17-rc1, slim 8.9 MB
120 / full 18.7 MB 215, SSH precondition intact),
21-onboard-welcome (bundle 9.3.17-rc1 subtitle, Tap?
footer, hero LCI + likeness-unverified footer). Hero
remains 2021 LCI lineart, not pre-LCI, likeness
UNVERIFIED, personal-use, out of bundles/export
(Phase 19 FINAL addendum in `design/HERO-LICENCE.md`).
Touch beyond proven key row 49/92 UNVERIFIED.

Integration drift fixes: stale-bundle verify
assertions reverted to `[]` (canonical rebuilt);
version/hash/size/count pins moved 9.3.16 -> 9.3.17,
19.0.0 -> 19.0.1 and 1020/236/1256 -> 1030/243/1273
across tests/design/docs (historical phase/audit/
re-audit records left as history, hero/design
phase-history clauses historical-marked and
checker-exempt); split-hash ceremony/test pins
repinned whole; tuple pins (9, 3, 17, 1).

## Synthetic rehearsal and superseded handling (FINAL)

Synthetic Plugins tree with foreign `NbtAad` (136) and
`NBTApps` (137), each with manifest, nested binary,
symlink, FIFO and hardlink, plus old marked MTools
(claiming 266):

- Dry-run slim: 11 apps, TOTAL 66,951,365 B, KEEP
  NBTApps/NbtAad, REPLACE MTools; output in
  `framework/installable-routes/dist/dry-run-diff.txt`.
- Install verified true, signed false, replaced MTools.
- User file added inside MTools, rollback: file
  quarantined to
  `backup/mdeck-rollback-quarantine/MTools/user-added.txt`,
  old marked MTools restored, added apps removed.
- Foreign `NbtAad`/`NBTApps` trees byte-identical
  before/after install+rollback, including symlink
  target, FIFO, hardlink inode/content and modes.
- Superseded matrix (every dist bundle, own correct
  sha256, current installer): install-load OK exactly
  canonical 9.3.17 slim+full (2), refuse 33;
  rollback-load (`allow_superseded=True`) OK 34
  (9.3.0–9.3.17 slim+full), refuse only format-1
  9.2.1-rc1. `dist/SUPERSEDED.txt` updated (35 bundles).

## Verification (exact counts, FINAL)

- `framework/ci.sh`: **1030 tests, exit 0, CI OK**;
  invariants OK (writeops-19.0.1-rc1-273-absent-50);
  native logic vectors 2,843 total / 2,666 unique;
  workers 1,411 total / 1,052 unique; gcc/ASan+UBSan
  OK; `writeops.simulate_all()` 50 checks OK.
  (1020 + 10 Fix2-cycle logic/checker.)
- Bundle/installer suite: **243/243 OK**
  (16+19+20+9+19+16+13+10+15+10+9+8+15+9+8+8+4+7+9+5+7+7;
  236 + 7 Fix2-cycle). Combined ci + bundle = **1273**.
- Signing suite: **53/53 OK**. Ceremony D01–D13 pass.
- Porter suite: **10/10 OK**.
- UI checker: **ALL CHECKS PASS** (HU touch 18/18,
  installer 7/7, dims 26/26, contrast 36/36, focus
  25/25, state focus 99/99 +6 redirect +20 N/A = 125,
  hero band PASS, day contrast 36/36, state dims 38/38,
  terminology/gallery PASS, hit-slop 18/18, parity
  18/18, grid PASS, focus-pixel 50/50,
  primary-fill/rail 76/76, bundle-rail 11/11,
  font-floor PASS, self-test PASS).

## Percentages (unchanged, not raised, FINAL)

- Installable candidate **11/11** default connectors
  260–270 in slim+full; full adds 271/272×3/274/105/
  112/118; **273 Updates absent 0/1**.
- Car-proven renumbered set **0/11 (0%)**.
- MDeck-native QNX payload **0/15 (0%)**.
- Overall judgement **60–70%** to car-proven v1,
  unchanged. Phase 19 FINAL closed the re-audit
  residuals but added no car proof and no native
  payload; cap remains no car proof, HealthOwlFS
  W20204I load unproven, SDP/native 0/15 UNVERIFIED,
  273/twin-bank/MStrobe gates compiled-in missing, the maintainer
  decisions outstanding.

## Public export (FINAL)

Re-prepared locally via
`~/workspace/mdeck-github-export/prepare.py` and
full-tree audited; **not pushed** (push is the maintainer-gated).
Phase 19 audit and re-audit docs are export-excluded as
classes (`docs/phase19-audit-*.md` named,
`docs/phase19-reaudit-*.md` pattern, R19AB-01);
team/fix/integration docs are included per the
established pattern. 331 files total
incl. EXPORT.md, 5,330,893 bytes excl. EXPORT.md (limits
2000 files / 16 MiB); audit hits exactly the labelled
false positives (sanitized fake VIN, QNX symbol
email-shaped string, hero-artwork prose mentions, MIT
copyright name in LICENSE/prepare.py), phone/Drive/
home-path/private-key/hero-source-URL scans clean.
Canonical pins in
EXPORT.md read 9.3.17 slim 8,913,996 `c5b2379d…03bb` /
full 18,689,911 `51050b30…25e`. No PNGs/binaries/zips,
no hero artwork files (text references only), no
`framework/installer-exe/` code (research doc only).

## Residuals and the maintainer decisions (FINAL, unchanged in kind)

- Installer-exe scope: rebuild against 9.3.17-rc1,
  A18A-01/02/03 + RB19-03 gated there; embedded bundle
  superseded 9.3.15; do not hand the exe to anyone
  until fixed there. RB17-01 notice substance fixed in
  the current exe.
- Signing ceremony go / counter allocation C02 / seed
  storage C03; counter-state anti-downgrade opt-in
  until key exists; installer-side counter lock still
  bundle scope; journal checksum is integrity, not
  authentication.
- D19-10 abandon exit (verify-only xDrive / second-bank
  flap): not taken, the maintainer design call; DSC_G11 `0F2100`
  status-only.
- Parked install session, slim first, staged
  HealthOwlFS.
- Tune vendor; AirPlay GPL in/out; extras/launcher
  set; RoadJet menu name; hero likeness and hero in
  full/personal bundle (not added); MDeck-original
  MStrobe button/hint art; release signing key; QNX
  SDP route; public export push.
- Slim conditional residuals: 25 carved ELF, MStrobe
  pack 6 carved entries + trademark art, 4 iDriveDeck
  packages-inference files, RoadJet menu text,
  folder/lib/worker names, upstream screen-pack/image
  art, `BMW Orange`, connector allocation 260–270
  unowned, 273 absent. Full-bundle blockers unchanged;
  personal-only as a whole.
- HealthOwlFS/ExhaustOwl W20204I load unproven;
  MStrobe gates OFF upstream; DA2E/speed/ignition
  witnesses, flap variant, DSC_G11 write (status-only
  until car evidence + the maintainer-approved first-write gate),
  CBS/tune twin mirroring await car evidence.
- Native: licensed SDP 6.5 + real pair + PIC libgcc
  on a porter host + RHMI C++ plugin/SDK/DescFiles +
  worker mains + HSFZ/lease + parked-car proof; stub
  success compile unexercised with real qcc/pair.
