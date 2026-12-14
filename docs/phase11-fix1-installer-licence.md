# MDeck Phase 11 FIX Team 1 — installer/security + licence-manifest

2026-12-14, PC only. Nothing on the car, nothing pushed, no
authors contacted, no design PNGs and no F90 logic edited.
Inputs: `docs/phase11-audit-A-installer.md` (baseline 9.3.1),
`docs/phase11-audit-B-licence.md` (baseline 9.3.1),
`docs/phase11-team3-framework.md` (9.3.2). Team 3 had already
fixed, and this team verified in code: non-canonical XML holder
forms (entity/CDATA/namespace/uppercase/bare id), car +
framework-pair pinning, journal schema/checksum, scan/tree
bounds, deterministic modes, Ed25519 verify. The gaps below
were still open in 9.3.2 and are fixed here.

## Artifacts (version bumped: bundle bytes changed)

9.3.2-rc1 -> **9.3.3-rc1** (never reuse; installer
`MIN_BUNDLE_VERSION` and builder `VERSION` kept in sync,
builder verify checks it).

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| `framework/installable-routes/dist/mdeck-suite-9.3.3-rc1-slim.zip` (conditional default 260-270, not clean) | 8,907,389 B | 120 | `c48cc32e063f691724f767aa200c7aad8b9488d23f171e5d95c56215b3848e4e` |
| `framework/installable-routes/dist/mdeck-suite-9.3.3-rc1.zip` (full, personal-only as a whole) | 18,718,613 B | 215 | `aa5e7c58a87679bbae0634defba12c3860a9c6ba203bace879c8a4d5390055c7` |

Delta vs 9.3.2-rc1: slim + -79 B net (8,907,468 -> 8,907,389;
120 vs 128 entries after surplus trim, offset by installer/
notice growth), full +11,405 B (18,707,208 -> 18,718,613;
215 entries unchanged). Default set 11 apps, 66,996,712 B
installed, connectors 260-270, exact-36 `units.prefs` seed in
both. Candidate 11/11, car-proven **0/11**, MDeck-native QNX
**0/15** — unchanged, no percentage claim made here.

Evidence run by this team, exact:

- Builder `verify` **0 problems both** bundles (verify now also
  checks licence truth, slim surplus, INSTALL variant truth,
  version-floor sync; it uses the installer's streaming-capped
  loader and stops on a superseded/stale bundle instead of
  uncapped reads).
- Sidecars `sha256sum -c` OK both (inside `dist/`).
- Rebuild byte-identical both: rebuilt to scratch with
  `PYTHONHASHSEED=42` (slim) / `999` (full), `cmp` clean
  against dist.
- Bundle/installer suite **99/99 OK**
  (`test_bundle` + `test_phase10_fix` + `test_phase10_fix2` +
  `test_phase10_fix2_licence` + `test_phase11_framework` +
  **new `test_phase11_fix1` 19 tests**; baseline claimed 80).
- Framework `ci.sh`: **667 tests, 1 failure** at runtime —
  `test_census_and_walkthrough_recount` (design walkthrough
  rows 106 vs focus entries 107). Design files were being
  edited by a parallel team during this run; no design file
  was touched here, so this is design/integration-owned, not
  waived. The 3 ci errors initially caused by FIX1 invariants
  (journal manifest hash, row weight pin, verify `source`
  KeyError) were fixed in fixtures/verify and re-run targeted
  22/22 OK before the full ci re-run above.
- Synthetic-HU rehearsal, real slim bundle, pinned hash:
  foreign `NbtAad` (136) + previous marked `MBoost` seeded.
  Dry-run rc 0 (REPLACE MBoost, KEEP NbtAad, 11 apps,
  66,996,712 B, UNSIGNED header). Install rc 0: 11 folders,
  journal `verified: true, signed: false`, replaced MBoost
  backed up. Added `MBoost/user-notes.txt`, rollback dry-run
  listed it under `would_quarantine`, rollback rc 0 restored
  old MBoost byte-identical, quarantined the user file to
  `backup/mdeck-rollback-quarantine/MBoost/user-notes.txt`
  (reported in result JSON), removed the other 10, NbtAad
  byte-identical, journal invalidated to
  `mdeck-install-journal.done.json`.

## Auditor A fixes

- **A-H1 streaming capped decompression.** Every zip read in
  the installer (manifest, manifest sidecar, payload
  manifests/DescFiles/gateway, payload) goes through
  `_read_zip_entry`: stream-decompress requesting at most
  cap+1-total bytes, which also bounds zipfile's internal
  `decompress(max_length)` and compressed read; declared
  header sizes are a pre-filter only, never the memory bound.
  Payload cap is the manifest-declared size exactly; manifest
  2 MiB, payload manifest 256 KiB, DescFile 1 MiB, gateway
  64 B. Header-lie entries trip CRC at the declared size
  inside the capped request and refuse with a CRC/size
  message (probed: patched local+central `file_size`).
  bz2/lzma entries refuse outright (zipfile decompresses
  those without a max-length bound; only stored/deflate
  ship). Sidecar/`--sha256-file`/`--pubkey` file/signature/
  journal reads are capped actual reads too (4 KiB / 64 KiB /
  2 MiB). Residual: zipfile's 4 KiB minimum read buffer, so
  the bound is cap + ~4 KiB, stated in code.
- **A-H2 rollback preserve.** Rollback classifies every added
  folder before deleting anything. Only top-level regular
  files whose size+sha256 exactly match the installed payload
  (gateway stamp accounted) are deleted. User-added files,
  modified payload, symlinks, nested trees, whole non-folder
  targets are moved to
  `backup/mdeck-rollback-quarantine/<Folder>/...` and reported
  (`would_quarantine` dry-run, `rollback_quarantine` result);
  quarantine destination collision refuses before deletion;
  special files rename-only or refuse cross-filesystem.
  Manual INSTALL/user-guide rollback wording changed the same
  way (preserve first, never blindly delete folders).
- **A-M1 foreign manifest forms.** Team 3 entity/CDATA/
  namespace/uppercase handling verified; added real decoding:
  UTF-8/BOM, UTF-16/32 BOM, BOM-less UTF-16 (null pattern),
  XML encoding declaration. Undecodable manifest and
  `pluginAppConnector` with no parseable id are fail-closed
  problems. Diagbridge inventory now `lexists` + case-variant.
- **A-M2 superseded refusal/retirement.** Real
  `mdeck-suite-*` names are version-pinned: below 9.3.3-rc1
  refuses install/dry-run (rollback of an existing install
  with its own superseded bundle still allowed for recovery,
  journal identity still exact). `-slim` suffix must match
  variant; full must carry all groups; real-name `custom`
  refuses. `dist/SUPERSEDED.txt` marks 9.2.1/9.3.0/9.3.1/
  9.3.2 slim+full evidence-only with sizes/hashes; sidecars
  retained for verifiability, explicitly not out-of-band.
  Old zips were not moved/deleted (evidence paths in docs).
- **A-M3 journal tmp/.done.** `_write_journal` refuses a
  pre-existing `.tmp` (file or symlink) and a journal symlink;
  temp created `O_EXCL|O_NOFOLLOW` 0600. Install preflight
  refuses a stale/pre-seeded journal temp before writing.
  Rollback claims the first free `.done` name
  (`.done.json`, `.done.1.json`, ...) by hard-link, never
  overwriting a previous record; result reports
  `journal_done`. Journal `manifest_sha256` is now required
  exact (was nullable).
- **A-M4 identity pinning.** On top of Team 3 car/framework:
  row `bytes` must equal the sum of listed file sizes exactly
  (negative/lying bytes refuse; `app_bytes` always derived);
  `weight` pinned by connector formula; `autostart` must be
  `yes` in row and payload manifest; `gateway_mode` pinned by
  folder; payload `gateway-ip.txt` must be exactly `auto\n`
  in the bundle (foreign gateway IP refuses); DescFile menu
  text and weight must match the row (lying diff refuses);
  redistribution pinned per folder; Airplay row/file licence
  must name GPL, non-Airplay rows must not claim GPL.
- **A-M5 user guide.** `docs/user-guide.md` rewritten to
  bundle truth: sidecar beside the zip is **not** out-of-band,
  dry-run/rehearse/rollback commands carry
  `--backup/--gateway/--expected-sha256` exactly as the
  installer requires, rollback quarantine, licence paragraph
  per-file truth. A test pins the flags/phrasing.
- Cheap lows also done: placement check before Plugins scan,
  capped sidecar reads, journal manifest-hash required,
  builder verify is capped/stops on foreign bundles and is
  labelled not-a-trust-gate. Not done (stated): library-API
  unauthenticated defaults (CLI already requires external
  auth; flipping defaults would break synthetic/rehearsal
  callers and needs an integration decision), `_tree_hashes`
  FIFO/empty-dir/permission blindness (move-based backup
  preserves; hash verify is content+symlink only), fsync of
  every installed file dir beyond current per-file publish,
  HU mount-spelling guardrail limits. These remain as in
  audit A L2/L4/L7, unchanged in risk.

## Auditor B fixes (mediums)

- **B11-3 GPL receiver mislabel.** Per-file attribution for
  `airplay-receiver-qnx` is now GPL-3.0 (separate program,
  source unproven, personal-only); Airplay app row and folder
  notice header read mixed MIT shell + GPL-3.0 receiver.
  Installer refuses an MIT-only receiver/row label; builder
  verify asserts GPL in file, row and folder header. Barlow
  OFL is attributed only to `fsrender`/HealthOwlFS row, not
  every HealthOwlFS file or ExhaustOwl.
- **B11-5 notice provenance/art.** Folder notices are
  folder-exact: CalgonDD carved payload does not claim the
  clone commit (exe sha asserted, clone files pinned
  separately); iDriveDeck package payload states repo pin is
  not a build proof and licence scope is inferred; OwlDrive
  exactness stated. Preview/header replacement is claimed
  only where it actually happened in that folder, with the
  exact entries. Withdrawn everywhere (NOTICE, INSTALL,
  folder notices, user guide, README, payload-map banner):
  any "no BMW M stripes / text-only preview" claim. Replaced
  previews and `mtools-picture.png` carry three slanted blue
  parallelograms — disclosed as a recoloured
  M-stripe-derived, trademark-conditional motif. The motif
  itself remains (design-owned; no PNG edited here).
  `installer.py` and `INSTALL.md` now carry an MIT-MDeck
  licence header; picture licence is in manifest/INSTALL.
- **B11-6 attribution/modified/surplus.** Modified semantics
  are now consistent and documented: generated or
  content-differing = `True`/config-edit string, byte-identical
  upstream copy = `False` (installer.py, picture, NOTICE,
  MIT-MDeck, SOURCE-NOTE fixed). Modified ALL_Images notes say
  "based on carved... shipped zip rewritten", never "carved
  verbatim". MTools manifest attribution includes the
  `ImageDBFile` insertion. Licence files carry
  machine-readable per-file licences (no "as named in file").
  Slim surplus removed: `BM3-MGFlasher-NOTICE.txt`,
  `MIT-idrive7-apps.txt`, `licenses/xdrive/` (6 files) no
  longer ship in slim (128 -> 120 entries); verify asserts
  absence in slim and presence in full. Retained in slim,
  explicitly labelled: Required Notice (nanaisu) for NBT-AAD
  coexistence although no PolyForm software ships, and
  clone-exact `accent-apps.map` (note now states it lists
  hashes for apps not in every variant).
- **B11-7 docs contradictions.** `docs/payload-map.md` Phase 11
  banner supersedes its licence exclusions/bundle pin;
  `README.md` canonical block, source pins (exe asserted not
  proven; packages shipped conditionally, not "don't
  redistribute" beside shipping them), BMW-data sentence
  (MCodes DTC titles full-only, `SGBD` string in full xdrive
  header, the maintainer Ali copyright), historical Phase 10 section
  labelled superseded; `docs/user-guide.md` as A-M5;
  in-bundle `INSTALL.md` is variant-exact (slim references no
  271/272/274/105/112/118, no `licenses-airplay/`, no
  ExhaustOwl/tune/MCodes/AirPlay steps) and its
  config-edits-only/MIT/no-stripes claims are corrected.
  `framework/installable-routes/README.md` and dist references
  in bundle/framework tests moved to 9.3.3-rc1.
  Not in this team's scope, still stale for integration:
  `docs/delivery-summary.md`, `docs/installable-routes.md`
  body, `CHANGELOG.md`, roadmap/qa-triple-check and design
  bundle-truth screens (9.3.x generic by design).

## Remaining, with reasons

- B11-1 MCodes DTC titles / tune private-build binaries and
  B11-2 AirPlay corresponding-source mismatch: unchanged,
  correctly personal-only/gated/absent-from-slim. No notice
  cures them; cure is upstream public/matching source, SDP
  rebuild, or dropping the apps. the maintainer decisions.
- B11-4 packages inference + carved private-build provenance
  + trademark names/artwork/motif: slim remains conditional,
  not clean. Cure is upstream grant/rebuild/art removal.
- Bundles UNSIGNED; authenticity is the out-of-band sha256
  until the maintainer creates/pins a release key. Anti-downgrade
  signature counter refusal still unwired (Team 3 residual).
- Car proof unchanged: candidate 11/11, car-proven 0/11,
  QNX-native 0/15. Parked session is the maintainer-gated.
- ci.sh design census failure above; integration/design to
  recount walkthrough vs focus after their edits land.
- Integration docs listed under B11-7 still need their
  9.3.3 pass; exact hashes/sizes/counts are in this report.
