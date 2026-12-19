# Phase 18 INTEGRATION — 9.3.15-rc1 (2026-12-14, PC only)

Coordinator integration of Phase 18 teams 1 (improvement,
`docs/phase18-team1-improvement.md`), 2 (UI,
`docs/phase18-team2-ui.md`) and 3 (framework/native,
`docs/phase18-team3-framework.md`), audit D
(`docs/phase18-audit-D-logic.md`; audits A/B/C reports were
not in the tree — Fix1/Fix2 took their findings from the
coordinator handoff labels and re-probed them) and fixes 1
(installer/framework, `docs/phase18-fix1.md`) and 2 (UI,
`docs/phase18-fix2-ui.md`), plus independent reaudit probes
below. Canonical before integration: 9.3.14-rc1 (1137
tests). Canonical after: **9.3.15-rc1** (never reuse
9.3.14). Nothing on the car, nothing pushed, no authors
contacted, no purchases, no real signing key.
`framework/installer-exe/` untouched (separate scope; its
embedded 9.3.14 slim bundle is now superseded, rebuild
against 9.3.15-rc1 needed there, A18A-01/02/03 exe mediums
+ RB17-01 gated there — do not hand the exe to anyone).
NBT-AAD is foreign via NBTApps, detection-only. Hero
artwork is personal-use/design-only and out of bundles and
export.

## Canonical bundles (exact)

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| `framework/installable-routes/dist/mdeck-suite-9.3.15-rc1-slim.zip` (conditional default 260–270, not clean) | 8,905,600 B | 120 | `c9140efb63ac1706d7db6930b0815c040c271b155df390ac0ea3ab619d90b71d` |
| `framework/installable-routes/dist/mdeck-suite-9.3.15-rc1.zip` (full, personal-only, do not redistribute) | 18,681,506 B | 215 | `329a87c89d4e1da151a90c6577b2c42f6c938a4ffb55116eb2f020cb16bb15e4` |

Builder `verify` problems `[]` for both. Rebuild
byte-identical across `PYTHONHASHSEED` (slim seed 999 /
full seed 42, `cmp` clean vs dist). All 31/31
`dist/*.zip.sha256` sidecars `sha256sum -c` OK. Bundles
UNSIGNED; authenticity is the out-of-band sha256 only.
Embedded `installer.py` identical in slim/full/on disk
(258,952 B, sha256
`81eca5ab812c17e360dcfdca19547dbb22e786d4271dea0a99e8375786a02ce4`).
No hero/PNGWing/lineart/NbtAad/NBTApps entry names in
either bundle (checker + census).

Default installed set: 11 apps 260–270, 106 files,
66,951,365 B (67.0 MB rounded; slim 8.9 MB, full 18.7 MB
rounded, unchanged).

Census unchanged from Phase 17 (118 slim / 213 full listed
files): slim cal 34, cal-carved 26, cal-source-generated
7, idd-source 4, idd-source-generated 2, idd:road-jet.zip
2, idd:sportdeck.zip 2, mdeck-generated 29, owl 5,
upstream licence/notice 7; full cal 62, cal-carved 53,
cal-source-generated 7, idd-source 6,
idd-source-generated 2, idd:road-jet.zip 2,
idd:sportdeck.zip 2, idd:xdrive.zip 9, mdeck-generated
45, owl 10, upstream licence/notice 15.

Slim remains **conditional, not clean**: 25 carved ELF +
MStrobe pack (6/26 entries carved) (= carved 26), 4
iDriveDeck packages-inference lib/worker files, trademark
names/art, connector allocation unowned; Team 3 proved
this floor exact (no further host-side narrowing without a
gated cure). Full remains **personal-only** (MCodes
private DTC titles, tune private-build, AirPlay GPL
source mismatch).

## Independent reaudit probes (integration)

Probed directly, not via the teams' tests:

- A18A-05: `<connectorId>266</connectorId>`, `connectorID`,
  namespaced, hex `0x10A`, inner-tag, whitespace-split
  `2 66`, `connectorId="266"` attribute and
  `<connectorId value="266"/>` all claim 266 beside
  `<id>260</id>`; negative/non-numeric claim nothing.
- A18A-06: `_tree_bytes` on 100 one-byte files =
  413,696 B (allocation-aware, not 100 B logical).
- A18A-07: journal estimate grows ASCII (8,656) < é-named
  (9,156) < emoji-named (9,756) for the same shape —
  JSON-escaped peak, not `len(rel)`.
- Playfair licence field `GPL-3.0 (playfair LICENSE.md
  text)` in builder + installer pins; canonical verify
  `[]` both variants.
- D18-01: `run_sequence([None, handback])` returns
  structured unsendable refusal, hand-back sent
  `[(0x43, 3101)]`, replies index-aligned.
- D18-02: `ExhaustFlap(variant=True)` refused `ValueError`.
- D18-03: `flm_element_action(0x43, ["drl"], 100)` refused
  `ValueError`, not `TypeError`.
- D18-06: canonical xDrive other-NRC reply emits
  `22 DBE1` read-back, state 3, 250 ms, pending retained.
- D18-04/05: CMake nm-absent `REFUSED: nm not found`
  needle present, gate counts Makefile 24 + CMake 18.
- C18: checker Swipe/Press-explains guards and
  bundle_truth sidecar verification present and green in
  the UI checker run below.
- Exe: `MDeck-Installer-9.3.14-rc1.exe` (15,853,056 B,
  sha256
  `2e6f869d93d5d5302bbfd3c9e20f808332c27b0c5c7ce0dcd73cd3b0dbc12691`)
  embeds the superseded 9.3.14-rc1 slim byte-identically,
  not 9.3.15; untouched here.

Screens eyeballed full-size after relabel:
14-installer-inventory (Bundle 9.3.15-rc1, slim 8.9 MB
120 / full 18.7 MB 215, SSH precondition intact),
21-onboard-welcome (bundle 9.3.15-rc1 subtitle, Tap?
footer demoted, hero LCI caption). Relabel census: 27
PNGs changed (13/14–20/21/25 base + gallery sheet +
installer/onboarding states/day + day sheet), 39
byte-identical; before copies `design/rounds/p18int-before/`.
Hero remains 2021 LCI lineart, not pre-LCI, likeness
UNVERIFIED, personal-use, out of bundles/export (Phase 18
addendum in `design/HERO-LICENCE.md`). Touch beyond proven
key row 49/92 UNVERIFIED.

## Version chain

- `build_bundle.VERSION = 9.3.15-rc1`;
  `installer.MIN_BUNDLE_VERSION = (9, 3, 15, 1)`;
  signing `MIN_SIGNABLE_VERSION = (9, 3, 15, 1)`;
  ceremony pins updated to canonical 9.3.15
  size/hash/entries; newer-bundle test moved to 9.3.16.
- Fix1 changed installer/licence bytes, so 9.3.14-rc1 is
  never reused; the 9.3.14-era playfair label stays
  accepted on rollback load/verify only.
- Team 1 changed writeops logic, so the host RC bumps:
  **18.0.0-rc1, 37,072 B, sha256
  `e574034e2a63f15fa1bc585bc94f0de282edbebe64cac2d695ad122688ce69bf`,
  chain_root
  `901137185c7467d5c50211a584b1d2ff47ea7ff26435f3ba6b8e74fe4a3e4343`,
  65 entries, UNSIGNED** (feature-manifest phase 18;
  17.0.1-rc1 never reused; test pins repinned).

## Team/audit/fix work integrated

- Team 1: NBT-AAD mid-scan cancel (raising probe = busy),
  raising lease held/acquire/release fail-closed structured
  with hand-backs sent, D18-01 malformed-action runner,
  CBS/history `abandon()` exits, D18-02 flap variant
  type-strict, D18-03 FLM element type, D18-06 xDrive
  other-NRC read-back (canonical + C), launch-arm aliasing
  + re-arm refusal; slim narrowing opportunities measured,
  none applied (duplicate-store, MStrobe art, trademark
  residuals all gated/the maintainer).
- Team 2: controller-first footer, touch demoted last as
  warn `Tap?`, screen 22 defines it, body copy qualified,
  checker guards both footer implementations.
- Team 3: native gate provenance re-verified vs pinned
  clones and test-pinned (MDeck-added safeties stay ours:
  bounded-token `qcc -V` parse, build-time pair sha256,
  stub/refusal modes, sole-export, `MSTROBE_GATES=0`
  refusal); slim source-generated floor proven exact
  (25 carved ELF + MStrobe 6 entries + 4 inference ELF);
  signing D01–D13, suite 45/45, still UNSIGNED. Stub
  success compile remains unexercised without licensed
  qcc + real pair.
- Fix1 (audits A/D/B): A18A-05 connectorId holder forms,
  A18A-06 allocation-aware free-space, A18A-07 journal
  escaped-peak, D18-04 CMake nm refusal parity, D18-05
  verified, playfair GPL-3.0 licence field.
  A18A-01/02/03 exe mediums gated, not fixed here.
- Fix2 (audit C): C18-01 Press-explains claim dropped,
  C18-02 Swipe claim dropped (no Prev/Next tap targets),
  C18-04 bundle_truth verifies sidecars/entry sets/
  per-file hashes, C18-05 single-focus footers + focus
  prose corrected.

## Synthetic rehearsal and superseded handling

Synthetic Plugins tree with foreign `NbtAad` (136) and
`NBTApps` (137), each with manifest, nested binary,
symlink, FIFO and hardlink, plus old marked MTools
(claiming 266):

- Dry-run slim rc 0, 11 apps, TOTAL 66,951,365 B, KEEP
  NBTApps/NbtAad, REPLACE MTools; output in
  `framework/installable-routes/dist/dry-run-diff.txt`.
- Install rc 0, verified true, signed false, replaced
  MTools.
- User file added inside MTools, rollback rc 0: file
  quarantined to
  `backup/mdeck-rollback-quarantine/MTools/user-added.txt`,
  old marked MTools restored, added apps removed.
- Foreign `NbtAad`/`NBTApps` trees byte-identical
  before/after dry-run+install+rollback, including
  symlink target, FIFO and hardlink inode/content.
- Superseded 9.3.14 slim and full install loads refuse
  (exact-version allowlist, installable exactly
  9.3.15-rc1); rollback-load (`allow_superseded=True`)
  OK for 9.3.14 slim/full, 9.3.13 slim and 9.3.0 slim;
  rollback range 9.3.0–9.3.14 with 9.2.1 format-1
  exception. `dist/SUPERSEDED.txt` updated (31 bundles).

## Verification (exact counts)

- `framework/ci.sh`: **945 tests, exit 0, CI OK**;
  invariants OK; native logic vectors 2,843 total /
  2,666 unique; workers 1,411 total / 1,052 unique;
  gcc/ASan+UBSan OK; `writeops.simulate_all()` 50
  checks OK. (913 + 22 Team 1 + 8 Team 3 + 2 Fix1.)
- Bundle/installer suite: **229/229 OK**
  (16+19+20+9+19+16+13+10+15+10+9+8+15+9+8+8+4+7+9+5;
  224 + 5 Fix1). Combined ci + bundle = **1174**.
- Signing suite: **45/45 OK**.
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
pins moved 9.3.14 -> 9.3.15 across tests/design/docs
(historical phase/audit records left as history, hero
addenda historical-marked, design phase-history clauses
checker-exempt); newer-bundle test moved to 9.3.16;
manifest phase pins 17 -> 18; ci.sh RC pin 18.0.0-rc1;
exe-truth test updated to the 9.3.14 exe / superseded
truth; ceremony pins repinned.

## Percentages (unchanged, not raised)

- Installable candidate **11/11** default connectors
  260–270 in slim+full; full adds 271/272×3/274/105/
  112/118; **273 Updates absent 0/1**.
- Car-proven renumbered set **0/11 (0%)**.
- MDeck-native QNX payload **0/15 (0%)**.
- Overall judgement **60–70%** to car-proven v1,
  unchanged. Phase 18 closed the audit residuals and
  proved the slim floor, but added no car proof and no
  native payload; cap remains no car proof, HealthOwlFS
  W20204I load unproven, SDP/native 0/15 UNVERIFIED,
  273/twin-bank/MStrobe gates compiled-in missing, the maintainer
  decisions outstanding.

## Public export

Re-prepared locally via
`~/workspace/mdeck-github-export/prepare.py` and
full-tree audited; **not pushed** (push is the maintainer-gated).
Phase 18 audit docs are export-excluded as a class
(`docs/phase18-audit-*.md` in `EXCLUDED_DOCS`, same
pattern as Phase 16/17); team/fix/integration docs are
included per the established pattern. 318 files total
incl. EXPORT.md, 5,016,269 bytes excl. EXPORT.md (limits
2000 files / 16 MiB). Canonical pins in EXPORT.md read
9.3.15 slim 8,905,600 `c9140efb…b71d` / full 18,681,506
`329a87c8…15e4`. No PNGs/binaries/zips, no hero artwork
files (text references only), no
`framework/installer-exe/` code (research doc only),
phone/Drive/home-path/private-key scans clean, VIN-like
hits only sanitized fake `WBS00000000000000`, email hit
only `getpeername@libsocket.so.2` false positive,
maintainer name only intentional MIT lines.

## Residuals and the maintainer decisions

- A18A-01/02/03 + RB17-01 installer-exe scope: open,
  separate exe scope; embedded bundle now superseded
  9.3.14; rebuild against 9.3.15-rc1 needed there and
  re-audit before any distribution decision. Do not hand
  the exe to anyone until fixed there.
- Signing ceremony go / counter allocation C02 / seed
  storage C03; counter-state anti-downgrade opt-in until
  key exists; journal checksum is integrity, not
  authentication.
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
- Native: licensed SDP 6.5 + real pair + RHMI C++
  plugin/SDK/DescFiles + worker mains + HSFZ/lease +
  parked-car proof; stub success compile unexercised;
  PIC libgcc/`__aeabi` not gated; licence-flake retry
  not mirrored; CMake runtime-soname symlink and QNX
  env defaults not mirrored (divergences labelled, none
  presented as upstream).
