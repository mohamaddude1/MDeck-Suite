# MDeck Suite Phase 12 — Re-auditor B: licence / payload

2026-12-14, PC only. Nothing installed on the car, nothing pushed,
no authors contacted, no fixes made; this file is the only write.
Inputs: `docs/phase12-audit-b-licence.md` (B12-1..7, on 9.3.3-rc1),
`docs/phase12-fix1-framework.md`, `design/HERO-LICENCE.md`,
`docs/phase12-integration.md`. Canonical bundles re-measured
independently; installer probes ran against the bundled
`installer.py` logic (`_check_bundle` / `selected_apps`, crafted
manifests in memory, chain repaired where stated).

## Verdict

- **B12-4/5/6/7: fixed as claimed** in 9.3.7-rc1, with one
  residual Low under B12-4 (below).
- **B12-1/2/3: not closed, correctly labelled and gated.** Full
  remains personal-only as a whole, do not redistribute; slim
  remains conditional, never clean. No notice in the bundles
  claims otherwise.
- **PNGWing hero artwork: absent from slim, absent from full,
  absent from the current public export snapshot** (byte-identity
  and name checks, incl. nested zips). Builder hash-pin guard
  verified in source.
- Counts remaining: **Critical 0 · High 2 (B12-1, B12-2,
  redistribution-only, gated) · Medium 1 (B12-3, slim
  conditional) · Low 1** (B12-4 residual: upstream
  path/commit/modified/note and cal-vs-cal-carved not pinned).

## Census — canonical 9.3.7-rc1 (recomputed)

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| slim, conditional default 260-270, not clean: `framework/installable-routes/dist/mdeck-suite-9.3.7-rc1-slim.zip` | 8,924,853 B | 120 | `1982d33de1abd5797f0dd191f3e2c5e01c80389f0613f780f619edd9c673f13c` |
| full, personal-only as a whole: `framework/installable-routes/dist/mdeck-suite-9.3.7-rc1.zip` | 18,737,065 B | 215 | `d342735c163daedd54b28c3927b6db50e912ec1e89d0898eaabe118453267078` |

Both match `phase12-integration.md` and `dist/SUPERSEDED.txt`
exactly; sidecars match. Manifest-listed files 118 slim / 213
full, 0 unlisted, 0 listed-but-absent, every listed sha256+size
recomputed OK. Manifest sha256 slim
`bb633d66c3c67ee0c9863d91449609dd8d5e5cc432a3962d1c72d4d8a6bd79a8`,
full `4e359b5e8a6a2a19083aaf4f98c60fe6cf0ef8d9fcca9ec93ac62d17f1d5e54a`
(both equal their in-zip `bundle-manifest.sha256`); chain hash
recomputed OK both (slim `979d9590…7910`, full `6d96ebe9…abe7`).
Embedded `installer.py` byte-identical to on-disk (161,610 B,
sha256 `cdd7fb9641c244acd1eb4385b700d984324d74e94a3309d2e002b4b962fba842`,
`MIN_BUNDLE_VERSION` 9.3.7-rc1 — no live-tree drift this time).
Nested zips 18/1,100 entries slim, 33/1,329 full. Apps: slim
exactly 260-270; full adds 271 Airplay, 272 MHDLive/BM3/MGFlasher,
274 MApps, 105 MCodes, 112 XDriveControl, 118 ExhaustOwl.
Personal-only listed files: 0 slim, 56 full (Airplay 9 + tune 30
+ MCodes 10 + `licenses-airplay/` 7). Attribution completeness:
every listed file in both bundles carries non-empty
source/licence/redistribution/upstream_path/modified and an
`upstream_commit` key (null 62 slim / 111 full, where no commit
is honestly claimable). Sources slim: cal 34, cal-carved 33,
mdeck-generated 29, upstream licence/notice 7, owl 5,
idd:sportdeck.zip 5, idd:road-jet.zip 5. Full: cal 62,
cal-carved 60, mdeck-generated 45, upstream licence/notice 15,
idd:xdrive.zip 11, owl 10, idd packages 5+5. Slim ships no
`licenses-airplay/`, no `licenses/xdrive/`, no BM3-MGFlasher or
idrive7 licence (9 `licenses/` files; full 24 licence files
incl. `licenses-airplay/` 7 + `licenses/xdrive/` 6).

## B12-4 — label pinning: FIXED (one Low residual)

Chain-repaired crafted-manifest probes against bundled
`_check_bundle`, both bundles, baseline accepted and every
B12-4 attack now refused: strip all attribution; relabel every
file GPL-3.0 / PolyForm / MIT; flip every file redistribution;
bundle redistribution relabelled `clean redistributable`;
provenance erased to `{}`; provenance sportdeck/road-jet hash
swap; `missing: []`; app source cal→owl; app licence stripped;
app redistribution flipped. Per-file source/licence are pinned
exactly (`expected_file_attribution`), per-row licence/source/
redistribution exactly (`expected_row_licence`), slim
redistribution string and `missing` list exactly, provenance
exactly. `test_phase12_fix1` re-run: **13/13 OK** (incl.
`test_crafted_relabel_refused`, `test_shipped_labels_and_provenance`).

Residual Low: `upstream_path`, `upstream_commit`, `modified`
and `note` are required-present but not value-pinned, and
`cal`/`cal-carved` are interchangeable for CalgonDD folders
(allowed-source set). Chain-repaired probes fabricating one
file's upstream path/commit/modified, relabelling every note
`clean redistributable`, and swapping cal↔cal-carved (slim)
were **accepted** (full refused only via the receiver's exact
`cal-carved` pin). A destructive run still needs the external
sha256, so this does not weaken the shipped bundles; it means
the installer is not a complete provenance oracle for a
chain-repaired foreign bundle. Fix next bump if wanted: pin
upstream fields per file, or at least cal vs cal-carved.

## B12-5 — over/under-attribution: FIXED

Verified in the shipped 9.3.7 manifests: Airplay shell files
(manifest/XML/images/texts/pak/`libAirplay.so`) are MIT-only per
file, only `airplay-receiver-qnx` is GPL-3.0 (mixed label stays
on the app row/folder notice); CalgonDD label (68 slim / 122
full files) and idrive7 labels name JackieZ123430 (Chinese
translation); Owl binaries/fsrender name the ID6 Apps adapted
code, plain Owl files do not, fsrender alone adds Barlow
OFL-1.1; ExhaustOwl notice states Barlow does not apply there
(no fsrender ships); tune notices state the bootmod3/MG Flasher
notice scope (MHDLive: does not cover MHD) and map its named
licence files to `licenses/MIT-iDriveDeck.txt` /
`licenses/MIT-idrive7-apps.txt` (also in full NOTICE);
`licenses/xdrive/*` (6 files) source is `idd:xdrive.zip`, not
generic notice; bundle-governs notes present on 118/118 slim
files ("bundle conditional/not-clean … bundle-level
redistribution field governs") and 24/24 full licence files
("per-file redistribution describes this file; the bundle as a
whole is personal-only").

## B12-6 — notice wording: FIXED

Folder notices: 11 slim / 19 full `MDECK-NOTICE.txt`, all with
full licence texts (`Permission is hereby granted` present in
every one; JackieZ in every CalgonDD/idrive7 folder notice).
Replaced 55998 headers are nowhere called text-only as a claim:
every `text-only` occurrence in bundle text is the negated
"not text-only; wordmark + small blue slash/bar, no BMW M
mark/vendor logo" (NOTICE, folder notices, manifest notes);
builder `verify()` refuses the positive claim. NOTICE "Other
MDeck changes are exactly:" now lists replaced art, MTools
ImageDBFile insertion, exact-36 seeds, MStrobe-badge, gateway
placeholders (non-Owl), mtools-picture, and the generated
folder notices/NOTICE/MIT-MDeck/INSTALL/installer. Folder-notice
generated-files lists are folder-exact (HealthOwlFS:
notice+screen.txt+units.prefs seed, gateway upstream;
ExhaustOwl: notice only; MStrobe adds MStrobe-badge; RoadJet/
XDriveControl/MApps claim no replaced art). Separability stated
in full NOTICE and folder notices: Airplay folder alone is not
a redistributable unit (source/LGPL/OpenSSL/llhttp/playfair
stay PC-side in `licenses-airplay/`), XDriveControl folder
alone lacks `licenses/xdrive/` source/README, mtools-picture
carries no embedded licence header (attribution in manifest +
INSTALL). Slim NOTICE/INSTALL label conditional/not-clean,
packages inference, carved provenance and trademark motif;
full NOTICE labels PERSONAL-ONLY AS A WHOLE. No PNGWing/hero
mention in either bundle's NOTICE/INSTALL.

## B12-7 — provenance hash swap / drift: FIXED

Package hashes recomputed from `repos/iDriveDeck/packages/`:
sportdeck.zip `3d8bff4ffd68ed9ad4903ab58714824b712103a2a5016b0a8a4e14cce0ddbdb7`,
road-jet.zip `8b4cd7910141c09f465a52ea6381b422a5944cf16afdde54e95e842be611d703`,
xdrive.zip `66f9cf6fc551d096064bca7fae706f6138c728ab8202c9630d40e7386ebe6015`.
Installer `EXPECTED_PROVENANCE`, both shipped manifests and the
actual package files all agree (no swap); a chain-repaired
crafted swap refuses in both bundles. Bundled installer ==
on-disk installer (above), so the Phase 12 audit-time drift is
gone; 9.3.7 is the exact-version allowlist.

## B12-1/2/3 — gated and labelled, NOT closed

- **B12-1 (High, redistribution):** slim contains zero `DME: `
  in any entry incl. nested, and no MCodes/tune/AirPlay folders.
  Full: `optional-extras/MCodes/libMCodes.so` carries 3,078
  `DME: ` (plus 2 in `tune-options/MHDLive/libMHDLive.so`);
  MCodes + tune rows/files are personal-only, full bundle field
  is `personal-only`, NOTICE/folder notices say do not
  redistribute. Selection probes on full: default = exactly
  260-270; `--extras`, `--tune BM3`, `--airplay` each refuse
  without `--allow-personal-only`. Cure unchanged: public-source
  rebuild or drop the apps. the maintainer/upstream gated.
- **B12-2 (High, redistribution):** receiver labelled GPL-3.0
  per file/row/folder; `licenses-airplay/SOURCE-NOTE.txt`
  discloses the mismatch exactly (shipped receiver
  `6c5ed64abea6…d118` vs source README claim `d1f00b6aba9e…`,
  OpenSSL 1.1.1w + libplist 2.8.1 source absent, statically
  linked, personal-only, excluded from slim). GPL/LGPL/OpenSSL/
  llhttp/playfair texts ship in `licenses-airplay/`. Cure
  unchanged: matching source incl. libplist/OpenSSL, rebuild,
  or drop 271. the maintainer/upstream gated.
- **B12-3 (Medium, slim conditional):** slim redistribution
  field, NOTICE, INSTALL, manifest notes and folder notices all
  label the three residuals — iDriveDeck packages licence-scope
  inference (SportDeck/RoadJet, "inference, not an express
  grant", image packs not exe-verbatim), carved private-build
  provenance (33 slim files, clone commit not claimed, unknown
  deltas cannot be ruled out), trademark names/art/three-
  parallelogram motif/M5 Competition picture. Slim is never
  called clean. Cure unchanged: upstream grant, source/SDP
  rebuild, art/name removal or explicit risk acceptance.

## PNGWing hero artwork — absent slim / full / public export

Source PNGs on disk match `HERO-LICENCE.md` hashes exactly
(side `8d7bee87…`, top `5f59392d…`, front `de33731a…`, rear
`ae0665e6…`); derived set is 6 files in `design/hero-art/`
(4 lineart + `mtools-picture-hero.png` `e7d41d18…` +
`MStrobe-59000-hero.png` `85ca065f…`). Checks, both bundles:
no entry (incl. nested-zip entries) named hero/PNGWing; no
entry byte-identical to any of the 10 hero-src/hero-art files;
shipped `extras-usb/mtools-picture.png` in both is the original
programmatic art (42,098 B, sha256
`9bd86eb156366bca80ddd8be2272e1366d674888bc874a5d5020ad1a704f5208`,
== `design/payload-resources/mtools-picture.png`); nested
MStrobe 59000 preview is the original preview
(`8c625833…`, == payload-resources preview), not the hero
variant. Builder guard verified in source:
`build_bundle.py` hash-pin-refuses any mtools-picture that is
not the pinned original, with the PNGWing rationale in the
comment; `payload_resources.py` regenerates original art only.
Root + design `.gitignore` cover `hero-src/`/`hero-art/` (file
contents verified; the tree is not a git repo, so ignore
behaviour itself was not exercised). `design/NOTICES.md` and
`HERO-LICENCE.md` state reference-only/personal, exclusion from
export + slim, full/personal inclusion still the maintainer's pending
call — and it was **not** added to full.

Public export (`~/workspace/mdeck-github-export/repo`, 229
files): 0 PNGs, no hero-src/hero-art paths, no file
byte-identical to any hero file, no PNGWing/hero-src/hero-art
text references, derivative renders (01/11/21/25, hero-car,
gallery sheet) absent. `prepare.py` is text-extension-only, so
PNGs (source, derived, renders) are structurally excluded on
re-export; note its `EXCLUDED_DIRS` does not name the hero
dirs and its canonical-bundle pins still say 9.3.3-rc1 — a
re-export would newly include the safe text files
(`HERO-LICENCE.md`, `NOTICES.md`, `src/hero_art.py` URLs/hashes)
and needs the usual re-audit + pin refresh before any push.
Nothing was pushed by this re-audit.

## Bottom line

Phase 12 licence/payload fixes hold on the canonical 9.3.7-rc1
bundles. Remaining exposure is exactly the labelled, gated
set: full personal-only (B12-1/2), slim conditional (B12-3),
one Low installer-pinning residual (B12-4), hero artwork
reference-only and absent from every distributable surface
checked. Bundles UNSIGNED; authenticity is the out-of-band
sha256. Car proof unchanged and out of scope: candidate 11/11,
car-proven 0/11, MDeck-native QNX 0/15.
