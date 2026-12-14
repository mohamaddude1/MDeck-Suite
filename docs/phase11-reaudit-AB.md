# MDeck Phase 11 RE-AUDIT A+B — installer/security + licence (independent)

2026-12-14, PC only. Nothing on the car, nothing pushed, no
authors contacted, no Windows/QNX executable executed (static
zip inspection only). Baseline: `docs/phase11-fix1-installer-licence.md`
+ `docs/phase11-integration.md`, canonical **9.3.3-rc1**.
All tamper probes ran on copies/synthetic bundles in `/tmp`
(test/rebuild/rehearsal scratch used `/dev/shm` after the
shared 512 MiB `/tmp` tmpfs hit ENOSPC from parallel teams —
first combined suite run errored 3× on `insufficient free
space`/`No space left`, rerun clean below). This doc is the
only workspace write; source/bundles/design untouched.

## Verdict

FIX1's A/B fixes **hold in the shipped 9.3.3-rc1 zips** under
independent re-probing (~130 probes). No new Critical/High/
Medium defect in the shipped bundles. Remaining items are
the correctly-labelled redistribution blockers (B11-1/B11-2
High, B11-4 Medium-conditional), plus Low residuals listed
below — two of them new observations about crafted-bundle
handling in the installer (attribution omission, synthetic
relabel), neither affecting the shipped bundles, which I
verified carry complete/correct attribution.

Counts remaining: **Critical 0 · High 2 (redistribution-only,
gated) · Medium 1 (slim conditional) · Low 6.**

## Canonical truth re-measured

| Bundle | Size | Entries | sha256 | Sidecar | verify |
|---|---:|---:|---|---|---|
| slim (conditional 260-270, not clean) | 8,907,389 B | 120 | `c48cc32e…8e4e` | `sha256sum -c` OK | `[]` |
| full (personal-only as a whole) | 18,718,613 B | 215 | `aa5e7c58…55c7` | `sha256sum -c` OK | `[]` |

- Embedded `installer.py` in both zips byte-identical to
  on-disk (104,915 B) — the audited code is the shipped code.
- `load_bundle` pinned: slim 118 listed files/11 apps, full
  213/19; default selection connectors 260-270,
  66,996,712 B derived.
- Rebuild byte-identical both (slim `--groups apps`
  PYTHONHASHSEED=42, full =999, `cmp` clean, verify `[]`).
- Counts execution-verified: bundle/installer suite
  **99/99 OK** (16+19+20+9+16+19), framework tests
  **667 OK** (`unittest discover`; `ci.sh` itself not re-run
  to honour read-only — its compileall/native-make stages
  write into the tree, so invariants/native vectors are
  integration-asserted, not re-verified here). Total **766**
  as claimed.

## Fixed — verified by my own probes

### Auditor A

- **A-H1 streaming cap.** 50 MB-of-zeros entry with local+
  central headers patched to declare 1,000 B, cap 1,000:
  refused CRC/size, peak RSS flat. Same for manifest
  header-lie on a real slim copy (66,345 B declared 1,000)
  and payload lie (manifest meta+headers 1,000, stream
  5 MB): `load_manifest` passes headers, `load_bundle`
  refuses capped. bz2/lzma entries refuse outright.
  5,000 B sidecar refused over 4 KiB cap.
- **A-H2 rollback preserve.** Synthetic install, then
  user file + modified payload + nested `logs/` + symlink
  in an added folder: dry-run `would_quarantine` lists all
  four, rollback quarantines all byte-identical (symlink
  preserved as symlink), payload-matching files deleted,
  foreign `NbtAad` untouched. Added folder replaced by a
  regular file: preserved via quarantine. FIFO in added
  folder: quarantined. Quarantine-destination collision
  refuses before any deletion, prior preserved file intact.
  Real slim CLI rehearsal (foreign `NbtAad` + marked old
  `MBoost`): dry-run rc 0 REPLACE/KEEP/TOTAL 11/
  66,996,712 B/UNSIGNED; install rc 0, 11 folders + foreign,
  journal `verified:true, signed:false`; added
  `user-notes.txt` → rollback dry-run `would_quarantine`,
  rollback restored old `MBoost` byte-identical, quarantined
  the user file, removed other 10, foreign intact.
- **A-M1 foreign manifest forms.** Connector-260 conflict
  correctly raised for entity `&#50;60`, CDATA, namespaced,
  uppercase, bare `<id>`, UTF-16 BOM, BOM-less UTF-16 LE/BE,
  UTF-32 BOM, UTF-8 BOM, `encoding="iso-8859-1"` declaration,
  `+260`, `0260`. Undecodable encoding and id-less
  `pluginAppConnector` are fail-closed problems/conflicts.
  Diagbridge broken-symlink and `DiagBridge` case variant
  both inventoried. (One residual form: Low L1 below.)
- **A-M2 superseded refusal.** All seven real superseded
  zips in `dist/` (9.3.2/9.3.1/9.3.0 slim+full, 9.2.1)
  refuse `load_manifest` (version floor / format-1);
  `allow_superseded` load works for rollback recovery.
  Slim-suffix↔variant mismatch both ways, real-name
  `custom`, and full-with-missing-groups all refuse.
  `dist/SUPERSEDED.txt` sizes/hashes match the files.
- **A-M3 journal.** Pre-seeded `.tmp` symlink to a victim
  file: install refuses, victim untouched, nothing
  installed. Two install/rollback cycles: `.done.json`
  then `.done.1.json`, first record byte-identical.
  Journal `manifest_sha256` null/missing and unknown
  journal keys refuse (checksum recomputed, so the schema
  check itself fired).
- **A-M4 identity pinning.** Chain-repaired lies each
  refused: wrong car, zeroed framework_pair, `bytes`
  negative and +1, weight, row autostart `no`,
  gateway_mode flip, row-only menu lie, redistribution
  flip, non-Airplay GPL claim, slim-with-extra-groups;
  payload lies refused: foreign `gateway-ip.txt`
  (`203.0.113.9`), payload autoStart `no`, DescFile-only
  menu lie. Coordinated row+DescFile menu change is
  accepted — correctly, since the reviewed diff then
  truthfully shows the new menu text.
- **A-M5 user guide.** Sidecar-not-out-of-band stated;
  dry-run command carries `--backup/--gateway/
  --expected-sha256/--dry-run`, rollback command carries
  `--backup/--expected-sha256/--rollback` (gateway not
  required for rollback — verified in CLI code);
  quarantine and per-file licence (GPL-3/Barlow) wording
  present, no "payloads are MIT".
- **Cheap lows.** `--plugins /` refused at placement check;
  capped sidecar reads (above); builder `verify` stops on
  superseded/foreign bundles via the capped loader and is
  labelled not-a-trust-gate in its docstring.

### Auditor B

- **B11-3 GPL label.** Shipped full manifest:
  `airplay-receiver-qnx` licence is GPL-3.0 (separate
  program, source UNPROVEN, personal-only), no MIT;
  Airplay row is mixed MIT shell + GPL-3.0 receiver;
  folder-notice header line carries GPL-3.0. Installer
  `_check_bundle` refuses MIT-only receiver and MIT-only
  Airplay row (chain-repaired tamper copies); builder
  `verify` catches the receiver flip in a rewritten full
  copy. Barlow OFL attributed only to
  `apps/HealthOwlFS/fsrender` (+ its licence file), not
  other HealthOwlFS files, not ExhaustOwl.
- **B11-5 provenance/art.** All 11 slim / 19 full folder
  notices: CalgonDD folders state clone commit NOT claimed
  for carved payload; preview/header replacement claimed
  folder-exactly (RoadJet/HealthOwlFS: "No menu preview…
  was replaced"; SportDeck: exactly `59000.png`; MBoost:
  both entries named with hashes). No "no BMW M stripes" /
  "carry no BMW M" / "text-only preview" claim in any
  bundle text file; three-slanted-blue-parallelogram motif
  disclosed as recoloured M-stripe-derived in NOTICE,
  INSTALL and folder notices. `installer.py` and
  `INSTALL.md` carry MIT-MDeck headers;
  `extras-usb/mtools-picture.png` licence MIT (MDeck),
  `modified=True`, mentioned in INSTALL.
- **B11-6 attribution/surplus.** Both bundles: no
  mdeck-generated file with `modified=False`, no modified
  ALL_Images zip claiming "carved verbatim", no
  "as named in file"/empty licences; MTools manifest
  attribution names the `ImageDBFile` insertion. Slim
  surplus gone (`BM3-MGFlasher-NOTICE.txt`,
  `MIT-idrive7-apps.txt`, `licenses/xdrive/` ×6 absent;
  all 8 present in full); builder `verify` catches a
  re-added slim surplus file in a tamper copy. Retained
  slim items labelled: NOTICE states the Required Notice
  is retained only for coexistence (no PolyForm software
  ships); `accent-apps.map` manifest note states it lists
  hashes for apps not in every variant.
- **B11-7 docs.** Slim `INSTALL.md` references none of
  271/272/274/105/112/118, `licenses-airplay/`, ExhaustOwl,
  MCodes; says UNSIGNED explicitly. `payload-map.md`
  Phase 11 banner supersedes its old exclusions/pin and
  carries current 9.3.3 hashes. README, delivery-summary,
  installable-routes, CHANGELOG, roadmap, qa-triple-check,
  user-guide all carry 9.3.3-rc1 current truth; remaining
  9.3.0/9.3.1 mentions are in explicitly historical/
  superseded contexts (grep-checked).
- **Gating/labelling.** Slim has no personal-only rows;
  `--extras`/`--airplay`/`--tune BM3` on full each refuse
  without `--allow-personal-only`; slim NOTICE
  conditional-not-clean, full personal-only.

## Findings remaining, by severity

### High (redistribution only; correctly gated — unchanged)

- **B11-1** Full ships MCodes carved binary with 3,078
  `DME: ` BMW DTC-title strings (re-counted; slim has
  none in any file) and tune private-build binaries/vendor
  names. Personal-only/gated/absent-from-slim is correct;
  no notice cures it. Cure: public rebuild or drop.
- **B11-2** AirPlay receiver sha256 `6c5ed64a…` (2,254,177 B)
  vs shipped source zip `e530ef79…` whose README claims
  receiver `d1f00b6a…` — mismatch re-measured,
  `SOURCE-NOTE.txt` discloses it; libplist/OpenSSL source
  still absent. Cure: matching upstream source, rebuild,
  or drop 271.

### Medium (conditional — unchanged)

- **B11-4** Slim redistribution rests on iDriveDeck
  packages MIT-scope inference, carved private-build
  provenance (unknown deltas), and trademark names/art/
  recoloured parallelogram motif. Correctly labelled
  conditional, not clean, everywhere checked. Cure:
  upstream grant / source rebuild / art removal. the maintainer call.

### Low

- **L1 (new, A-M1 residual)** Foreign manifest declaring
  `encoding="utf-16"` over plain ASCII bytes decodes to
  CJK garbage, yields no id and no problem — silently
  skipped, not fail-closed. (`encoding="utf-32"` over
  ASCII does refuse as undecodable.) The file is malformed
  XML, so an HU parser honouring the declaration would
  also garble it; the differential only bites if the HU
  ignores the declaration and reads ASCII. Cheap fix:
  treat a utf-16/32 declaration whose decoded text has no
  `<` as undecodable/problem.
- **L2 (new, A-M4/B11-3 residual)** Installer attribution
  pinning is label-if-present: a chain-repaired crafted
  bundle with `licence`/`source`/`redistribution` omitted
  from every app row and file entry loads cleanly
  (receiver GPL and personal-only folder gating still
  enforced by folder name; builder `verify` catches the
  omission for builder output). FIX1's "redistribution
  pinned per folder" overstates this case. Shipped
  bundles verified complete, so impact is crafted-bundle
  accident protection only (hash must still be pinned).
  Cheap fix: require the fields in `_check_bundle`.
- **L3 (A-M2 residual, by design)** Version pinning keys
  on the manifest bundle name: a superseded payload
  repacked under a synthetic name, or a future
  `mdeck-suite-9.9.9-rc1-slim`, loads. Both require
  repacking + pinning/confirming the new hash, so the
  original wrong-file accident is fixed; noted so the
  floor is not read as an exact-version allowlist.
- **L4 (stated not done, confirmed)** Library API defaults
  `require_external=False` for `install`/`rollback` (CLI
  requires external auth); `_tree_hashes` blind to
  FIFO/empty-dir/permissions (probed: tree with file+FIFO+
  empty dir hashes as just the file — move-based backup
  and rollback quarantine preserve them in practice).
- **L5** Bundles UNSIGNED; authenticity is the out-of-band
  sha256, honestly labelled in bundle/guide/NOTICE.
  Anti-downgrade signature counter still unwired (Team 3
  residual). Cure: the maintainer creates/pins a release key.
- **L6** Car proof unchanged: candidate 11/11, car-proven
  **0/11**, MDeck-native QNX **0/15**. Nothing in this
  re-audit touches the car; parked session remains
  the maintainer-gated. Overall band not re-judged here (A+B scope).

## Bottom line

9.3.3-rc1 slim/full are exactly the bytes FIX1/integration
claim, sidecars and `verify` clean, rebuild identical,
766 tests execution-verified, and every A High/Medium and
B GPL-label/attribution/slim-surplus/docs fix re-probed
present in the shipped zips. No re-release blocker from
A/B; L1/L2 are cheap installer hardening for the next
version bump, not reasons to respin 9.3.3-rc1. Slim stays
conditional, full stays personal-only, both UNSIGNED,
car-proven 0/11.
