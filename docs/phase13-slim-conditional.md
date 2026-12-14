# MDeck Phase 13 Team 3 — slim-conditional substance reduction (PREPARED)

> **Phase 14 addendum (2026-12-14):** the prepared Phase 13
> reductions integrated as canonical 9.3.10-rc1. Phase 14
> prepares the next narrowing (SportDeck/RoadJet image
> packs regenerated from source/, inference 6 -> 4)
> behind `--phase14-slim`. Record:
> `docs/phase14-team3-framework.md`. Figures below are the
> Phase 13 prepared-state record (9.3.9-rc1 era).

2026-12-14, PC only. Nothing on the car, nothing pushed, no
authors contacted, `framework/installer-exe/` untouched,
NBT-AAD foreign via NBTApps, detection-only, untouched.

**Canonical bundles are unchanged 9.3.9-rc1** slim conditional
(8,931,691 B, 120 entries, sha256 `fe0b71a6…ea1`) + full
personal-only (18,743,910 B, 215 entries, sha256
`bdcf3e78…090b`); candidate 11/11, car-proven **0/11**,
MDeck-native QNX **0/15**, overall 60-70% unchanged. The
reductions below change bundle bytes, so per instructions
they are **prepared behind a flag, not rebuilt/bumped**:
`build_bundle.PHASE13_DEFAULT = False`, CLI `--phase13-slim`,
manifest marker `phase13_slim: true`. Coordinator integration
checklist at the end. Slim stays **conditional, not clean**
on both paths; full stays personal-only.

## What was host-fixable, and what changed (prepared path)

### 1. Motif removed from MDeck's own art (trademark)

Canonical slim/full replaced previews + USB car picture carry
three slanted blue parallelograms (recoloured M-stripe-derived
motif) and replaced headers carry a single blue slash/bar.
That art is MDeck-generated, so it was host-fixable without
upstream/SDP:

- `framework/installable-routes/assets/generate_phase13_art.py`
  generates motif-free text art (plain dark ground, horizontal
  rule, `MDECK` + app title + connector; no slanted bars):
  11 previews (549×484, SportDeck 1260×461 RGBA), 12 headers
  (1280×480, modes matched incl. MShift RGBA), and
  `assets/phase13/mtools-picture.png` (design car picture with
  the bottom-left motif painted out in the background colour;
  hash-pinned `f12c3ff2…5530`, hero-art guard unchanged).
- Tune headers/previews are generic `Tune`/`TUNE` (no vendor
  name/logo); the Airplay header is now also replaced
  (upstream carried `BMW iDrive` text; prepared header reads
  `AirPlay` + `Waiting for your phone -- Control Centre >
  Screen Mirroring`). SaveDiag's upstream header was already
  text-only and is left alone.
- Builder (`apply_preview_resources(..., phase13=True)`),
  folder notices, `licenses/NOTICE.txt` and `INSTALL.md`
  wording switch to motif-free claims; builder `verify()`
  refuses a Phase 13 bundle whose NOTICE/INSTALL still claims
  the parallelogram motif/blue slash, and pins the picture
  hash. Installer attribution pins are equally exact on both
  paths (`EXPECTED_IMAGES_MODIFIED_PHASE13`).
- Remaining trademark substance is upstream and unchanged:
  app/folder/menu names (paths baked into binaries),
  MStrobe M5 Competition picture pack + `MStrobe-badge`
  content `M5` (functional Morse badge for the car model;
  changing it is a the maintainer behaviour call, not done), upstream
  screen-pack/image art beyond replaced preview/header
  (1,004 nested PNGs + `.pak` art in slim), SaveDiag binary
  vendor strings. No stripe-free/clean claim is made for the
  bundle as a whole.

### 2. iDriveDeck manifest/DescFile from source/ (provenance)

Canonical slim ships SportDeck+RoadJet (10 files) from
`packages/*.zip` under the MIT-scope inference (B11-4/B12-3).
Measured this phase: the package DescFile is exactly the
`source/native/manifests/` DescFile plus a generic preview
injection (entryButton `previewModel`, three model lines,
accent-bar image per hmiState, preview hmiState).
`build_bundle._idd_preview_inject()` reproduces it
**byte-exact for SportDeck, RoadJet and XDriveControl**
(test-pinned; drift refuses the build), and manifests are
byte-exact for RoadJet/XDriveControl (after the same
ImageDBFile insertion MTools already gets) and
formatting-only different for SportDeck.

Prepared path therefore sources manifest+DescFile from
`source/` (MIT `source/LICENSE` plainly covers `source/`):

- Slim packages-inference files: **10 → 6** (lib/worker/
  `_ALL_Images.zip` per app remain package payload; image
  packs still do not occur verbatim in the public installer
  exe). Full additionally: XDriveControl manifest/DescFile
  source-sourced (its 6 `licenses/xdrive/` files remain
  package-sourced).
- Per-file attribution: manifest/XML `source: idd-source`,
  licence `MIT (iDriveDeck source/)`, upstream path
  `repos/iDriveDeck/source/native/manifests/…`, commit
  pinned; lib/worker/images keep the inference label.
  App-row licence/provenance note, folder notices and NOTICE
  say exactly which files remain inferred. Installer pins
  mirror this exactly (`phase13` variants of
  `expected_row_licence` / `expected_file_attribution_full` /
  `expected_app_note`); a crafted `phase13_slim: false`
  manifest refuses even with a repaired chain hash.
- Cure for the remaining 6 slim files is still upstream
  grant or source/SDP rebuild. Not cured, narrowed.

### 3. Considered and not done (with reasons)

- **Carved CalgonDD provenance (33 slim files):** no
  host-fixable reduction found. Clone has no `ALL_Images.zip`
  packs (generated upstream) and zero carved image entries
  are clone-identical (measured by hash census); lib/worker
  binaries need an SDP rebuild or upstream confirmation.
  Unknown-delta disclosure stands.
- **Required Notice (nanaisu) in slim:** retained. No
  PolyForm software ships, but the notice is the coexistence
  attribution for the foreign NBT-AAD detection strings;
  dropping it saves no conditionality and risks the
  opposite audit finding.
- **Menu name `RoadJet` (270):** renaming the menu label is
  config-only, but it is a the maintainer UX/branding call and the
  folder/binary names would remain; listed for the maintainer, not
  silently changed.
- **Connector allocation 260-270 unowned:** functional risk,
  installer refusal mitigates; unchanged.

## Prepared-build evidence (tmp only, never dist/)

Built with `--phase13-slim` to `/tmp` (same 9.3.9-rc1
filename, **not** a release; hashes will change at bump):

- Slim: 8,861,865 B, 120 entries, builder `verify` **0
  problems**; census `idd-source 4, idd:sportdeck.zip 3,
  idd:road-jet.zip 3, cal-carved 33` (canonical: 0/5/5/33).
  Changed entries vs canonical slim: 26 (9 images zips,
  11 folder notices, SportDeck manifest, INSTALL, NOTICE,
  picture, installer, manifest+sidecar). RoadJet manifest/
  XML byte-identical to canonical.
- Full: 18,637,363 B, 215 entries, `verify` **0 problems**;
  census `idd-source 6`, XDrive package files 11 → 9.
- Default path (flag off) rebuild differs from canonical
  slim in exactly `installer.py` + `bundle-manifest.json` +
  `.sha256` (the prepared installer pins); every payload,
  notice, INSTALL and licence entry is byte-identical.
  Consequently `verify(dist/…9.3.9…)` now reports exactly
  `bundled installer.py != current installer.py (stale
  bundle)` for both bundles — the prepared-state marker,
  asserted in the four dist-verify tests
  (`PHASE13-PREPARED` comments) and
  `test_phase13_framework`.
- Installer rehearsal on the prepared slim bundle (synthetic
  Plugins with foreign `NbtAad/`+`NBTApps/`): dry-run rc 0,
  11 ADD rows, conditional redistribution line; foreign
  folders untouched (full install/rollback rehearsal is the
  existing suite's synthetic coverage + coordinator's at
  bump).
- New tests: `test_phase13_framework.py` **10/10** (default
  off/version, dist stale-only, DescFile byte-exact, art
  dims/modes/pins, labels, notice/INSTALL wording, prepared
  build census, no-motif/no-NBT-AAD, flag-flip refusal).
  Input pins: 103 → **133** (24 phase13 assets + 6 iDriveDeck
  source manifest/XML; `verify_input_pins` clean).

## User-guide / install accuracy vs 9.3.9 (bundle unchanged)

`docs/user-guide.md` checked line-by-line against both zips,
their manifests and the embedded `INSTALL.md`/installer
`--help`: sizes/hashes/entries, per-app MB table (67.0 MB /
106 files default; optionals 2.4 / 3.0-7.6 / 34.7 / 7.1 MB),
connectors/menu text, exact-36 seed, gateway modes,
quarantine rollback and NBT-AAD wording all verified.
Fixed: optional selection now names the real installer flags
(`--airplay/--tune/--extras/--launcher`, nothing optional by
default; was "choosing which folders to copy"), car-copy
chmod now includes `.so` files, dry-run required-flags
wording (rollback needs no gateway), 274 clarified as
upstream M Apps not an MDeck shell, FLM01 map tier added to
Known limits. No bundle-truth numbers changed.

## GitHub export refresh (prepared, NOT pushed)

`~/workspace/mdeck-github-export/prepare.py` re-run + audited:
**255 files, 3,934,275 B excl. EXPORT.md** (limits 2000 /
16 MiB), canonical pins derived from the tree still read
9.3.9-rc1 slim/full exactly (sidecars must match or export
refuses). Public-safe: text-only, no PNGs/binaries/payloads,
no hero files or PNGWing URLs (prose mentions only), no real
VIN/phone/email/Drive/home-path/private-key hits (fake
`WBS00000000000000`, QNX `getpeername@libsocket.so.2` and
prepare.py's own audit-pattern strings are the documented
false positives), MIT `LICENSE` generated by prepare.py,
maintainer-name hit is the MIT copyright line only.
Phase 13 audit B export findings fixed in prepare.py:
B13-4 self-audit now includes prepare.py (sanitize tokens
split-concatenated so the copied script does not leak the
handle/employer/home path) and B13-5
`framework/installer-exe/` is excluded from the export until
deliberately included; `docs/phase13-audit-B-licence.md`
excluded like its Phase 11/12 counterparts. Nothing pushed;
re-audit before any push, and re-run prepare after the
coordinator bump so pins move.

## Coordinator integration checklist (bump required)

1. Bump `build_bundle.VERSION` + `installer.MIN_BUNDLE_VERSION`
   together (never reuse 9.3.9-rc1); set
   `PHASE13_DEFAULT = True` (or drop the flag) and remove the
   legacy installer pin set + `phase13_slim` marker handling
   so only the Phase 13 pins accept.
2. Rebuild slim (`--groups apps`) + full to dist, sidecars,
   `verify` 0 problems both, rebuild byte-identical across
   PYTHONHASHSEEDs, synthetic install/rollback rehearsal
   with foreign NBTApps/NbtAad.
3. Revert the four `PHASE13-PREPARED` dist-verify assertions
   to `[]`; update `dist/SUPERSEDED.txt` + dry-run diff.
4. Repin sizes/hashes/counts in README, CHANGELOG,
   user-guide, installable-routes doc, design bundle-truth
   checker/screens; slim wording moves from motif disclosure
   to motif-free + narrowed packages inference (still
   conditional, not clean; full still personal-only).
5. Re-run GitHub export prepare + audit after the bump
   (canonical pins derive from the tree; see export notes).

Residuals unchanged: UNSIGNED bundles, HealthOwlFS W20204I
load unproven, MStrobe gates OFF, native QNX 0/15, SDP route
UNVERIFIED, the maintainer decisions (parked session, extras/launcher,
tune vendor, AirPlay, hero, signing key, RoadJet menu name).
