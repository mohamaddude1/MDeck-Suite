# MDeck Phase 12 RE-AUDIT A — installer/security

2026-12-14, PC only. Nothing on the car, nothing pushed, no
authors contacted, no QNX/Windows executable executed, no
fixes made. I re-audited the quiescent tree against
`phase12-audit-a-installer.md` (A12-M1 + L1–L11, audited on
9.3.3-rc1), `phase12-fix1-framework.md` and
`phase12-integration.md`, with my own probes (~180 cases,
scratch in `/tmp` only; this doc is the only workspace write
besides `__pycache__` churn from the CI/test runs). Bundle
and installer hashes were identical at start and end.

## Verdict

The shipped 9.3.7-rc1 bundles are byte-exactly the canonical
artefacts, the embedded installer is the on-disk installer,
and every prior Critical/High-class concern stays absent:
there were none, and none appeared. **A12-M1, L1, L2 and L10
are fixed** as claimed. L3–L9 are fixed in their audited
form, each with a narrower residual I re-probed below
(grouped, not hidden). L11 (UNSIGNED, car-proven 0/11) is
unchanged by design. No re-release blocker from Auditor A;
slim stays conditional (not clean), full stays
personal-only, both UNSIGNED.

**Counts: Critical 0 · High 0 · Medium 0 · Low 9**
(residual/new grouped Lows R-A1–R-A9 below; the original
Medium is closed).

## Canonical truth re-measured

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| slim | 8,924,853 B | 120 | `1982d33d…f13c` |
| full | 18,737,065 B | 215 | `d342735c…7078` |

- Sidecars match; all entries regular-file `0o100644`,
  deflate, create_system 3, no comment/extra/flag bits.
  Embedded `installer.py` sha256 `cdd7fb96…ba842`,
  byte-identical in slim, full and on disk.
- `load_bundle` (all entries, hash+size): slim 118 files /
  67,232,096 B / 11 apps, connectors exactly 260–270;
  full 213 files / 127,113,229 B / 19 apps (260–272, 274,
  extras 105/112/118; 273 absent). Slim redistribution is
  the exact conditional/not-clean label, full is exactly
  `personal-only`, `missing` still lists 273/264/260.
- Builder `verify()` = `[]` both; my rebuilds
  (slim `--groups apps` PYTHONHASHSEED=42, full
  PYTHONHASHSEED=999) are `cmp`-clean against `dist/`.
- Nested zips: slim 18 (1,100 entries), full 33 (1,329
  entries); no absolute/`..`/backslash paths, duplicates,
  case collisions or non-regular types.
- **Tests, clean quiescent re-run: bundle/installer suite
  127/127 OK (exit 0) and `framework/ci.sh` exit 0 with
  720 tests OK — total 847, exactly as integration
  claims.** This closes the original audit's open
  test-count caveat (the tree moved mid-audit then).

## NBT-AAD / NBTApps (foreign, detection-only) — verified

- Neither bundle contains an `nbt-aad`/`nbtapps`/
  `diagbridge` entry name, at top level or inside any
  nested zip. Installer/builder/README wording states
  detection-only (never installs/updates/removes/
  renumbers/manages, no second Android Auto path, no
  HUD/cluster sender, HSFZ-only diagnostics).
- My real-slim rehearsal (pinned `--expected-sha256`):
  foreign `NbtAad` (136) + `NBTApps` (137) with nested
  binary, symlink, FIFO and hardlink, plus a marked old
  `MBoost`. Preflight: 11 apps, 0 conflicts,
  `not_touch=[NBTApps, NbtAad]`, no diagbridge. Install
  `verified:true, signed:false`, journal added = the 11
  MDeck folders only, replaced = `[MBoost]`, gateway
  stamped `169.254.199.1` in pinned folders, HealthOwlFS
  keeps `auto`. User file added to `MBoost` → rollback
  dry-run quarantines exactly it, rollback restores old
  `MBoost` (`OLD` intact), journal → `.done.json`, and
  **both foreign trees are byte-identical afterwards**
  (content hashes, symlink target, FIFO, hardlink inode).

## Hero artwork — absent from bundles, verified

- No hero/PNGWing-named entry in slim or full, top-level
  or nested. No entry (top-level or nested) is
  byte-identical to any of the 10 files in
  `design/hero-src/` + `design/hero-art/`.
- Shipped `extras-usb/mtools-picture.png` in both bundles
  is the original programmatic art: 42,098 B, sha256
  `9bd86eb1…5208`, identical to
  `design/payload-resources/mtools-picture.png`; the
  builder hash-pin-refuses any other picture there.
  Root and `design/` `.gitignore` both cover `hero-src/`
  + `hero-art/`. Full/personal inclusion was not added.

## Prior findings, one by one

- **A12-M1 signing `.tmp` symlink — FIXED.** Pre-seeded
  `out.sig.json.tmp -> victim`: sign rc 2, victim intact,
  no envelope. Same for pin temp and counter-state temp.
  Seed 0644/0640, seed symlink, oversized seed and seed
  directory all refuse; envelope extra-key and
  duplicate-key refuse in the signing tool as in the
  installer. (Residuals: R-A1, R-A8.)
- **A12-L1 foreign-manifest silent skips — FIXED.**
  BOM-less UTF-32 LE and BE, UTF-16 LE/BE, UTF-32/16 BOM
  all decode to holder 260. `encoding="utf-16"` over
  ASCII at all 8 paddings (even and odd length), declared
  utf-16le/utf-32/cp037/base64/unknown over ASCII: all
  fail closed as problems, none silently skipped. Bare
  `<!ENTITY` (no wrapper) and wrapper form both fail
  closed; commented ENTITY is inert; ENTITY in CDATA is a
  safe-direction false positive. No-markup, empty and
  plain-text manifests are problems, not skips.
  Fullwidth digits, hex `0x104`, `+260`, `260abc`,
  entity/CDATA digits all claim 260; attribute-id and
  nested-span forms fail closed; unclosed-comment holder
  is seen; deep (>6) and symlinked-subdir manifests are
  problems.
- **A12-L2 superseded full rollback stranded — FIXED.**
  9.3.0–9.3.6 slim **and** full: install refuses,
  `allow_superseded` rollback load succeeds (14/14).
  9.2.1 format-1 refuses both, and `SUPERSEDED.txt`
  states that exception precisely (embedded installer /
  manual restore only) with correct current sizes/hashes.
- **A12-L3 anti-downgrade counter decorative — FIXED in
  audited form, residual R-A1/R-A2.** Counters bounded
  `[0, 999999999]` in envelope, journal, counter-state,
  signing tool and `--min-release-counter` (10^30 refuses
  everywhere). Signing a superseded bundle, a renamed
  current bundle, or a real bundle without
  `--counter-state` refuses. With counter-state at 5,
  counter 0 and unsigned both refuse; `--min-release-
  counter 5` refuses counter 0. Extra/duplicate envelope
  keys refuse in `check_signature`.
- **A12-L4 journal schema / int-gateway crash — FIXED in
  audited form, residual R-A3.** Int gateway, missing
  gateway, missing `journal_sha256` (current version),
  whitespace/leading-zero gateway, string `verified`,
  foreign folder, unknown key, huge counter: all clean
  refusals, no traceback. `verified:false` crash state
  still loads (by design).
- **A12-L5 zip container laxity — FIXED in audited form,
  residual R-A4.** Prepended junk, appended junk,
  appended fake-EOCD, zip comment, entry comment, entry
  extra, central flag bits, setuid/setgid/sticky,
  mode-0, mode-777, symlink/FIFO/dir entry types: all
  refuse. Mode 0600/0755 remain accepted (safe for manual
  unzip, as FIX1 states; shipped entries are all 0644).
- **A12-L6 identity pinning label-if-present — FIXED in
  audited form, residual R-A5.** Chain-repaired crafted
  slim bundles refuse with: file licence omitted, file
  source/redistribution omitted, provenance replaced by
  `{"origin":"official BMW"}`, redistribution
  `public-domain`, `missing:[]`, all files relabelled
  GPL, app-row licence relabelled, car relabelled.
- **A12-L7 version floor not allowlist — FIXED in audited
  form, residual R-A5.** Exactly 9.3.7-rc1 installs;
  9.3.8-rc1, 9.3.7-rc0 and 9.3.7-rc2 refuse install
  (rollback-recovery load allowed, by design);
  leading-zero, missing-`-rc` and `-slimx` names refuse
  even rollback load; renamed and case-changed zip
  filenames refuse.
- **A12-L8 foreign-scan false positive + blind spots —
  FIXED in audited form, residual R-A6.** Fully
  commented-out manifest is inert `({}, [])`; root
  `*.manifest` is scanned as `(Plugins root)` and a root
  `*.manifest` directory is a problem; nested/root/
  case-variant/broken-symlink/file-symlink/FIFO
  diagbridge are inventoried.
- **A12-L9 backup placement side effects — FIXED in
  audited form, residual R-A7.** Pre-existing 0755 backup
  stays 0755 (with warning, not silently tightened);
  fresh backup is created 0700. Nested either way, same
  dir, root, and symlink-parent-into-Plugins all refuse.
- **A12-L10 library defaults — FIXED.**
  `install`/`rollback`/`preflight_install` default
  `require_external=True` (default install on sidecar
  auto-trust refuses); `load_manifest` stays `False` as
  a documented read-only load, `load_bundle` passes
  through `**kw`.
- **A12-L11 UNSIGNED / car proof — REMAINING, by design
  (R-A9).** No release key, pin slot empty, authenticity
  is the out-of-band sha256, honestly labelled.
  Candidate 11/11, car-proven 0/11, MDeck-native QNX
  0/15. Gateway allowlist re-probed: RFC1918/link-local
  accepted; public, 169.254.0/255, network/broadcast,
  leading-zero, whitespace/newline, `/32`, IPv6-mapped,
  int and `None` all refuse cleanly.

## Residual / new findings (all Low)

- **R-A1 Counter-state memory is still opt-in and
  losable (L3 residual).** With no `--counter-state` and
  no backup journal history, counter 0 after counter 5 is
  accepted — the mechanism exists but nothing forces its
  use while no key exists. Writing counter-state for a
  different key silently overwrites the previous key's
  memory (both in the signing tool and the installer),
  after which the old key's counter 0 is accepted.
  Ordering: if the counter-state temp is pre-seeded, sign
  writes the envelope first, then fails on the state
  (rc 2, victim intact) — I then signed a *different*
  bundle (full after slim) reusing counter 7
  successfully, so "counter reuse must be impossible"
  does not hold across that failure. Fix direction:
  record/claim the counter before writing the envelope,
  and keep per-key state.
- **R-A2 Signing tool still signs non-bundles under a
  real name (L3 residual).** A crafted
  `mdeck-suite-9.3.7-rc1-slim.zip` containing only a
  two-field manifest plus `../evil`, a symlink entry
  (mode `0o120644`) and a FIFO entry signs rc 0 with
  counter-state; `bundle_identity` accepts symlink/FIFO/
  dir entry types (it masks type bits out of the mode
  check) and does no installer allowlist checks. The
  installer refuses to load that zip, so impact is a
  key-holder being tricked into signing bytes that can
  never install — but the tool should refuse entry types
  and non-bundle manifests before signing a real name.
- **R-A3 Journal trust residual (L4, stated).** A journal
  with fabricated `signed:true` + key_id + counter, an
  unsigned journal carrying a `release_counter`, and a
  superseded-era journal with no checksum are all
  accepted (checksum recomputed). This matches the
  documented trusted-backup model — the checksum is
  integrity, not authentication — but nobody should read
  a journal's `signed` field as proof.
- **R-A4 Local zip header differential (L5 residual).**
  Central-directory checks are strict, but local headers
  are not compared: patching the first entry's local
  filename (`INSTALL.md` → `XNSTALL.md`) or setting only
  the local UTF-8 flag still passes `load_manifest`
  (`load_bundle` refuses the name mismatch via zipfile;
  install never reads `INSTALL.md`). A streaming manual
  extractor could disagree with the installer about such
  a crafted bundle. The external sha256 still covers the
  exact bytes; shipped bundles are clean.
- **R-A5 Free-text attribution + synthetic-name bypass
  (L6/L7 residual).** Exact pinning covers source/
  licence/redistribution/provenance/missing, but
  chain-repaired real bundles still load with every
  `upstream_path` set to "official BMW AG internal",
  every `upstream_commit` zeroed, every file `note` and
  app `note` rewritten, and `modified` flipped — those
  fields are presence/format-checked only. A bundle
  renamed to a synthetic (non-`mdeck-suite`) name skips
  exact label and version pinning entirely (generic
  attribution, car, allowlist and hash checks still
  apply, and destructive runs still need the external
  sha256), so label pinning remains accident protection
  for real-named bundles, not a general truth check.
- **R-A6 Foreign-scan blind spots (L8 residual, stated
  layout assumptions).** A folder with only a DescFile
  `.xml` claiming 260 scans as `({}, [])`; so do
  `Foreign.manifest.txt`, `.manifest.bak` and bare
  `manifest` names. `foreign_diagbridges` misses a
  `diagbridge` that is a symlink to a directory (folder
  top-level and nested; root symlink is caught) — in
  practice install still refuses because the manifest
  scan reports the symlinked folder as a problem, but
  the inventory function alone is blind there.
- **R-A7 Backup alias cap (L9 residual).** Bind-mount
  detection compares root inodes against descendant-dir
  inode sets, but `_dir_inodes` silently returns a
  partial set past its 5,000-dir cap (verified: cap 5
  over 21 dirs returns 5, no problem raised), so an
  alias deeper than the cap is missed; descendant bind
  mounts inside backup/Plugins are not identity-checked
  beyond the folder-collision refusals. PC-phase, user-
  chosen paths; Low.
- **R-A8 FIFO reads block (new).** The signing tool's
  capped no-follow reader opens before it fstats, so a
  FIFO seed or `--pubkey` path blocks indefinitely
  (>3 s timeout in my probe, no writer) despite the
  regular-file claim; the installer's `_read_capped_file`
  blocks the same way (reachable via `--sha256-file`).
  Local denial-of-service only; fix is `O_NONBLOCK` +
  fstat, or stat-before-open where the path is trusted.
- **R-A9 UNSIGNED / car proof (L11, by design).** No
  release key; slim conditional, full personal-only;
  car-proven 0/11, native QNX 0/15; parked session
  remains the maintainer-gated. Nothing in this re-audit touches
  the car.

## Bottom line

9.3.7-rc1 slim/full are byte-exactly what integration
claims, rebuild byte-identical, pass 847/847 tests on a
quiescent tree, preserve NBT-AAD/NBTApps byte-identical
as foreign detection-only folders, and contain no hero
artwork. A12-M1/L1/L2/L10 are closed; L3–L9 are closed in
their audited form with the narrower Low residuals above
— R-A1 (counter-state ordering/memory) and R-A2 (signing
non-bundles) are the two to fix before any real key
ceremony, since both sit on the signing path. No
Critical/High/Medium, no re-release blocker from
Auditor A.
