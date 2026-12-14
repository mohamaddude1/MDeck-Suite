# MDeck Phase 12 AUDIT A — installer/security (independent)

2026-12-14, PC only. Nothing on the car, nothing pushed, no
authors contacted, no QNX/Windows executable executed. I wrote
none of this code and fixed none of it; findings are for the
build teams, re-audit later.

**Baseline frozen to the shipped artefacts**, because the tree
moved under me mid-audit: Phase 12 fix teams were editing
`framework/installable-routes/installer.py` live (104,915 B /
`MIN_BUNDLE_VERSION (9,3,3,1)` at audit start → 138,981 B /
`(9,3,4,1)` by 12:39 UTC, attribution-required checks landing).
All probes below ran against the canonical **9.3.3-rc1**
bundles and the installer **embedded in them** (extracted to
scratch, sha256
`520942a8b87efe155684e250ab525594c99cfc8ab1860bebadaa23f04d972731`,
104,915 B, byte-identical in slim and full, and identical to
on-disk at audit start). Findings may already be fixed in the
unreleased tree; that is exactly what the re-audit must check.
Scratch was `/tmp` only; this doc is the only workspace write.
(A first probe run in `/dev/shm` was lost to a runtime restart
before producing output; everything reported here was re-run.)

## Verdict

No Critical or High defect in the shipped 9.3.3-rc1 bundles or
their embedded installer. Bundle integrity, traversal/symlink
refusal, journal/rollback preservation, foreign-plugin
preservation, gateway pinning and superseded-install refusal
all held under my own probes (~120 probes + real-bundle
rehearsal). One Medium in the host signing tool (not in the
bundles), and a tail of Lows, several of them residuals already
known from Phase 11 (L1/L2/L3/L5) that I re-confirmed and
extended.

**Counts: Critical 0 · High 0 · Medium 1 · Low 11**
(plus the correctly-labelled UNSIGNED / car-proven 0/11 state).

## Canonical truth re-measured

| Bundle | Size | Entries | sha256 | Sidecar |
|---|---:|---:|---|---|
| slim | 8,907,389 B | 120 | `c48cc32e…8e4e` | `sha256sum -c` OK |
| full | 18,718,613 B | 215 | `aa5e7c58…55c7` | `sha256sum -c` OK |

- `load_bundle` (frozen embedded installer, **all** entries,
  hash+size): slim 118 files / 67,170,136 B / 11 apps OK;
  full 213 files / 127,046,609 B / 19 apps OK.
- Zip structure both: all entries regular-file type
  (`0o100000`), mode `0o644`, deflate, no comment, no extra
  fields, no flag bits, create_system 3. Embedded
  `installer.py` identical in both.
- Nested zips: slim 18, full 33 (`*_ALL_Images/Texts.zip`,
  AirPlay source). Every nested entry inspected: no absolute,
  `..`, or backslash paths; no duplicates; no case collisions;
  no symlink/special types (regular or type-0 only). The
  installer never extracts nested zips, and nothing in them
  would traverse if the HU did.
- Real slim rehearsal (foreign `NbtAad` + marked old `MBoost`,
  pinned `--expected-sha256`): preflight 11 apps /
  66,996,712 B / 0 conflicts / `not_touch=[NbtAad]`; install
  `verified:true, signed:false`, gateway stamped
  `169.254.199.1` in pinned folders, HealthOwlFS keeps `auto`;
  user file added → rollback dry-run quarantines it, rollback
  restores old `MBoost` byte-identical, foreign intact,
  journal → `.done.json`.
- Tests: bundle/installer suite **99 tests** (16+19+20+9+16+19
  by loader count) ran exit 0 before the tree moved. Framework
  `unittest discover` could **not** be cleanly re-verified:
  run 1 = 667 tests, 2 errors; run 2 = 687 tests, 1 failure +
  9 errors, all in installer tests failing on the live edits
  (`MIN_BUNDLE_VERSION (9,3,4,1) != builder VERSION 9.3.3-rc1`,
  new attribution-required refusals against old synthetic
  fixtures). So the claimed **766** is consistent with the
  frozen baseline (99 verified here; 667 was the count at
  freeze) but I do not claim a clean 766 re-run — the tree
  changed during measurement. Re-audit must re-count on a
  quiescent tree.

## Verified holding (my probes, not docs)

- **Traversal / entry types.** Listed `../evil`, `/tmp/evil`,
  backslash paths, extra `evil-qnx`, app `evil.sh`, nested app
  paths, foreign-folder row (`NbtAad`), connector change:
  all refuse. Zip entries typed symlink/FIFO/dir/chardev,
  duplicate entries, case-colliding entries: all refuse.
  Payload byte-flip refuses on hash; chain-repaired flip is
  caught by the pinned external sha256 (and only by it —
  correctly documented).
- **Journal/rollback.** Foreign folder with FIFO + symlink +
  hardlinked payload copy untouched through install/rollback;
  user-added file quarantined, replaced original restored,
  hardlink target content intact after payload unlink.
  Journal naming a foreign folder refuses; stale-checksum edit
  refuses; added-subset journal rolls back only what it names.
  Simulated crash after restore but before journal-`.done`:
  retry dry-run correctly excludes the restored folder
  (preserve logic) and retry completes without quarantining
  the original. Simulated restore-move failure: journal kept,
  retry completes, original restored.
- **Foreign scan.** Canonical, DTD-entity (with wrapper),
  attribute-id, PI-inside-id, nested-span forms all fail
  closed as "pluginAppConnector with no parseable id";
  fullwidth digits decode to holder 260; deep (>6) manifest
  is a problem, not a skip; UTF-16/32 **with BOM** decode to
  holder 260. Diagbridge file/dir/case-variant/broken-symlink
  all inventoried.
- **Gateway.** RFC1918 + link-local accepted; public,
  documentation (192.0.2), benchmarking (198.18), CGNAT,
  loopback, network/broadcast last-octet, 169.254.0/255,
  leading-zero, whitespace/newline/NUL injection, `/32`
  suffix, hex, IPv6-mapped: all refuse.
- **Superseded.** All 7 superseded dist zips refuse install
  load (9.3.2/9.3.1/9.3.0 slim+full by version floor, 9.2.1
  by format-1). Synthetic 9.3.2/9.3.3-rc0 refuse; suffix↔
  variant mismatch refuses. `SUPERSEDED.txt` sizes/hashes
  match the files (spot-verified via sidecars above).
- **Signing (installer side).** Pinned-key signature verifies;
  unpinned signature refuses destructive runs; extra-key and
  duplicate-key envelopes refuse; pubkey symlink (to anything)
  refuses; transplant/counter-type checks present.

## Findings by severity

### Medium

- **A12-M1 Signing tool follows a pre-seeded `.tmp` symlink.**
  `framework/signing/mdeck_sign.py` `sign` writes
  `out.name + ".tmp"` via `write_text` with no `O_EXCL`/
  `O_NOFOLLOW` and no existence check on the temp (only on
  `out`). Probe: pre-planted `out.sig.json.tmp -> victim`,
  sign rc 0, **victim file overwritten** with the signature
  JSON. This is the exact bug class FIX1 closed in the
  installer's journal temp; the signing tool (which runs next
  to the private key, in a directory an attacker would love
  to pre-seed) missed it. Also in the same tool: private-key
  file permissions are not checked (a 0644 seed is accepted
  silently), `_read_seed`/`_read_pub`/verify-envelope reads
  are unbounded and follow symlinks. Fix: `O_EXCL|O_NOFOLLOW`
  temp like `_write_journal`, refuse group/world-readable key
  files, cap reads.

### Low

- **A12-L1 Foreign-manifest silent skips remain (Phase 11 L1,
  extended).** BOM-less UTF-32 LE **and** BE manifests
  claiming 260 scan as `{}` holders, **no problem** — silently
  skipped, not fail-closed. `encoding='utf-16'` declared over
  plain ASCII is parity-dependent: odd total length refuses
  as undecodable, **even length decodes to CJK garbage and is
  silently skipped** (pads 1/3/5/7 of my probe). A bare
  DTD-entity `<id>&c;</id>` with no `pluginAppConnector`
  wrapper is likewise invisible (with wrapper it fails
  closed). Impact requires the HU parser to read one of these
  forms as connector 260 while the installer does not —
  unproven on the HU, hence Low — but the scan's stated
  contract is fail-closed, and these break it. Cheap fix:
  decoded text with no `<`, or a UTF-32 null-pattern, is a
  problem; treat any `<!ENTITY` in a manifest as a problem.
- **A12-L2 Superseded *full* rollback is stranded via the
  current installer.** `allow_superseded=True` load of
  9.3.0/9.3.1/9.3.2 **full** still refuses — the
  airplay-receiver GPL-label check fires before/independent
  of the version floor — and 9.2.1 refuses as format-1 even
  for rollback. Slim superseded bundles load for rollback
  fine. `dist/SUPERSEDED.txt` says "rollback of an existing
  install with its own bundle remains possible"; for full
  that is only true via the installer embedded in the
  superseded bundle itself (running code from the bundle you
  are trying to remove) or manual folder restore. Nobody has
  installed these on the car, so Low; fix by exempting the
  licence-label checks under `allow_superseded`, or correct
  the doc.
- **A12-L3 Anti-downgrade counter is decorative (Phase 11 L5,
  re-confirmed).** A valid pinned signature with
  `release_counter` 0 verifies after one with counter 5;
  nothing compares against journal/previous counter.
  `mdeck_sign.py` will sign a superseded bundle, reuse or
  decrease the counter, and sign any zip whose manifest
  parses (`bundle_identity` does an unbounded `z.read` of the
  manifest, duplicate entries last-wins, no installer
  checks). `check_signature` in the signing tool is laxer
  than the installer: extra envelope keys and duplicate JSON
  keys verify there, refuse in the installer. Bundles remain
  UNSIGNED and honestly labelled; this is rehearsal-grade
  only until a key ceremony wires the counter.
- **A12-L4 Journal schema optionality + uncaught TypeError.**
  A journal with `gateway` as an **int** (2851997697 =
  169.254.199.1) passes `_check_gateway` (IPv4Address accepts
  ints) then crashes rollback planning with an uncaught
  `TypeError` (CLI catches only `SystemExit` → traceback).
  Nothing is deleted, so Low. Also accepted, by design or
  not: journal with `journal_sha256` removed entirely,
  `verified:false`, `signed:true` with a fabricated
  `signing_key_id`, `release_counter: 10**30`, missing
  `gateway` (stamped gateway file then quarantines instead
  of deleting — safe direction). The backup dir is documented
  as trusted and the checksum as non-authentication; the
  int-gateway crash is the only outright bug here. Fix:
  require `gateway` be `str` in `_journal`.
- **A12-L5 Zip container laxity.** Prepended junk, appended
  junk, and zip comment are accepted (polyglot surface for
  other extractors; external sha256 still covers the exact
  bytes). Entries with mode 0 and entries with **setuid**
  mode (`0o104755`) are accepted — the installer ignores zip
  modes and writes its own 0644/0755, so install is safe,
  but a user manually unzipping a crafted bundle would get
  a setuid `.so`. The shipped bundles are clean (all 0644);
  refusing non-0644/0755 modes and leading/trailing junk is
  cheap hardening for a bundle whose whole point is pinned
  bytes.
- **A12-L6 Identity pinning still label-if-present in more
  fields (Phase 11 L2, extended).** Chain-repaired crafted
  bundles load cleanly with: all `licence`/`source`/
  `redistribution` omitted (L2, re-confirmed), **and** with
  `provenance` replaced by `{"origin":"official BMW"}`,
  top-level `redistribution:"public-domain"`, and
  `missing:[]` (273 silently un-missing). Car, framework
  pair, variant/groups, bytes/weight/autostart/gateway/menu
  are pinned; provenance/redistribution/missing are not.
  Shipped bundles verified truthful; crafted-bundle accident
  protection only, hash must still be pinned. (The live tree
  was already adding attribution-required checks during this
  audit — re-audit should confirm provenance/missing too.)
- **A12-L7 Version pinning is a floor, not an allowlist
  (Phase 11 L3, re-confirmed).** `mdeck-suite-9.3.4-rc0-slim`
  and leading-zero `mdeck-suite-09.03.03-rc01-slim` load;
  the zip **filename** is never checked against the manifest
  bundle name. All require repacking + pinning a new hash,
  so the wrong-file accident stays fixed; noted so nobody
  reads the floor as exact-version pinning.
- **A12-L8 Foreign-scan false positive + blind spots.**
  A fully commented-out manifest
  (`<!-- <pluginAppConnector><id>260</id>… -->`) is a
  fail-closed problem (comment stripped for id search, raw
  text searched for the wrapper) — safe direction, but a
  user with a commented-out foreign app gets a confusing
  refusal. Conversely: a manifest at Plugins **root** (not
  in a folder) and a folder with only a `.xml` DescFile are
  not scanned at all, and a **nested** `sub/diagbridge` is
  not inventoried (only immediate children). All three match
  the assumed HU layout; none is proven against the HU.
- **A12-L9 Backup placement side effects.** Placement checks
  held (root, nested either way, parent-symlink into
  Plugins, symlink final component, backup=Plugins parent
  all refuse). But install `chmod`s a **pre-existing** backup
  directory to 0700 without saying so — pointing `--backup`
  at an existing shared folder silently tightens its
  permissions. Bind-mount aliasing (backup inside Plugins
  via a bind mount at a non-nested path) is not detected;
  `samefile` only catches exact equality. Low, PC-phase.
- **A12-L10 Library defaults (Phase 11 L4, unchanged).**
  `install`/`rollback` default `require_external=False`;
  the CLI requires external auth. Anyone importing the
  embedded installer as a library gets the unsafe default.
- **A12-L11 UNSIGNED / car proof unchanged.** No release
  key, authenticity = out-of-band sha256 (honestly labelled
  everywhere I checked), candidate 11/11, car-proven
  **0/11**, MDeck-native QNX **0/15**. Nothing here touches
  the car; parked session remains the maintainer-gated.

## Bottom line

9.3.3-rc1 slim/full are byte-exactly what integration claims,
and the embedded installer withstands traversal, symlink/
hardlink, journal-tamper, foreign-preservation, gateway and
superseded probes with no Critical/High. Fix A12-M1 (signing
temp symlink) before any real key ceremony; A12-L1/L2/L4 are
cheap fail-closed/recovery fixes for the next version bump —
several were already landing in the live tree while I
audited, so the re-audit's first job is confirming them on a
quiescent tree with a clean test count. No re-release blocker
for 9.3.3-rc1 from Auditor A; slim stays conditional, full
stays personal-only, both UNSIGNED, car-proven 0/11.
