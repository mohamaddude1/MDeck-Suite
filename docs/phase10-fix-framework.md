# MDeck Phase 10 fix — framework/installer/licence

2026-12-14, PC only. No car, no push, no authors contacted.
Supersedes 9.3.0-rc1/9.2.1-rc1 for install purposes (kept in dist as evidence).

## Artifacts

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| `framework/installable-routes/dist/mdeck-suite-9.3.1-rc1.zip` (full, **personal-only as a whole**) | 18,700,554 B | 215 | `043564efc2808f83a80ea995f8ade7f19295c161a75bceea6ceb4887844187cd` |
| `framework/installable-routes/dist/mdeck-suite-9.3.1-rc1-slim.zip` (slim default 260-270, conditional -- 'clean' overstated per B re-audit) | 8,900,824 B | 128 | `80bd11f3eb0af99b10e6b569856a16f11caca1f0ea1b2c7bbb19b2ec6fbef198` |

Both have `.zip.sha256` sidecars, builder `verify` 0 problems,
rebuild byte-identical for BOTH variants (same toolchain,
different PYTHONHASHSEED). Verify the hash out-of-band **before**
extracting/running `installer.py` from the zip; destructive
install/rollback refuse sidecar auto-trust without
`--expected-sha256` or `--confirm-sidecar-sha256`.

## FIX2 (Auditor A re-audit residuals)

- **C1**: format-1 downgrade refused (format 2 + chain +
  manifest-hash required); sidecar auto-trust warns loudly and
  only authorises dry-run -- destructive runs need pinned
  `--expected-sha256`/`--sha256-file` or explicit
  `--confirm-sidecar-sha256`.
- **C2/H1 pre-car minimums**: journal `bundle` AND
  `bundle_sha256` must match the opened bundle exactly (no
  `None`); a replaced folder whose backup is missing is never
  deleted -- provably-unchanged original (journal hashes) is
  preserved, anything else refuses before any deletion.
- **H2**: unscannable foreign manifests (oversized >256 KB,
  deeper than scan depth 6, symlinked/non-regular, unreadable)
  are conflicts, never skipped; `<id type=...>` form and deep
  manifests are found; unmarked/wrong-connector folder squatting
  a selected name conflicts (`--allow-replace-unmarked` to
  replace, still backed up); case-colliding names conflict;
  payload manifest connector must equal the app row in the
  installer.
- **H4**: dry-run runs the identical preflight as install
  (required `--backup`/`--gateway`, HU paths, backup collisions/
  journal, free space, payload hashes); conflicts exit 1, other
  install refusals exit 2.
- **H5**: gateway allowlist is RFC1918 + link-local only;
  documentation/benchmarking/CGNAT and subnet network/broadcast
  (last octet 0/255, 169.254.0/24, 169.254.255/24) refuse.
- **H6**: size caps and declared-size equality use actual zip
  `file_size` (checked before decompression); tree hashing is
  streaming and bounded; foreign scan is bounded.
- **M1**: exact per-app filename allowlist + exact non-app
  entry allowlist (evil.sh/libEvil.so/diagbridg/top-level
  evil-qnx refuse even if declared+hashed). Unknown
  manifest/app-row keys refuse.
- Tests: `test_bundle.py` + `test_phase10_fix.py` +
  `test_phase10_fix2.py` 55/55 OK; real slim dry-run/install/
  rollback-dry-run/rollback on synthetic Plugins with foreign
  NbtAad byte-identical. Remaining (acknowledged): no signing
  key (authenticity = out-of-band hash), mounted-HU/TOCTOU
  path-spelling limits, metadata preservation, L2 exec-bit
  policy, M2 unpinned upstream inputs.

## Auditor A

- **C1 fixed**: CLI requires external sha256 (sidecar /
  `--sha256-file` / `--expected-sha256`); format-2 manifest has
  `bundle-manifest.sha256` covering manifest bytes plus
  `chain_sha256` covering apps/files/identity metadata.
  Rehashed/metadata tamper refuses against the external hash.
  Residual: authenticity is only as good as the out-of-band hash;
  no signing key exists yet (signed-updates design remains future).
- **C2 fixed**: rollback opens/verifies the bundle, journal
  folders must be in that bundle, bundle name+sha must match,
  all validation (missing/corrupt backup, types, hashes) happens
  before any deletion, journal invalidated to `.done`,
  `--rollback --dry-run` only prints the plan.
- **C3 fixed**: folder/group/connector allowlist, duplicate
  folders refuse, payload presence + declared-files == actual
  payload + manifest/gateway required, nested payload refuse.
- **H1 fixed** (Team 3 journal-first retained + fsync, backup
  collision for any selected folder, free-space check, replaced
  tree hashes recorded/verified, backup chmod 700).
- **H2 fixed**: all connector ids per manifest, case-insensitive
  extension, one subfolder level, size cap, symlink manifests not
  followed, duplicate holders both named (Team 3), connector
  allowlist range.
- **H3 mostly fixed**: HU check on plugins **and** backup with
  path-boundary prefixes (+`/fs/sda1`), root refusal, samefile
  check, symlink plugins/backup/selected/journal/backup-folder
  refusal, rollback unlinks symlinks only. Residual: bind-mount/
  mounted-HU detection is still path-based (no device check);
  TOCTOU race remains in principle.
- **H4 fixed**: rollback dry-run, dry-run validates gateway/
  backup/journal, diff lists files per app, menu text control
  chars refuse and output is sanitised.
- **H5 fixed**: gateway must be private/link-local IPv4
  (loopback/broadcast/public/reserved/0.x refuse), normalised;
  Owl `auto` exception documented consistently.
- **H6 fixed**: entry/per-entry/total/manifest caps, compression
  ratio cap, duplicate JSON keys refuse, malformed inputs refuse
  cleanly (no tracebacks from CLI).
- M1/M2/M3/M6 also addressed: forbidden payload + non-regular
  zip entries refuse in installer; builder verify runs installer
  checks; atomic output + input-overwrite guard + sidecar;
  schema validation both directions. M4/M5 residuals: metadata
  (modes/xattrs) not byte-preserved, case-insensitive FS folder
  squatting only partly mitigated.

## Auditor B

- **B-1 mitigated, not eliminated**: MGFlasher/MHDLive/BM3
  private-logo `55998.png` replaced with MDeck text-only headers;
  `59000.png` previews replaced with Team 2 MDeck art where
  verified. MCodes `libMCodes.so` private BMW DTC titles have no
  public binary alternative, so MCodes (and tune/AirPlay) are
  **personal-only**: excluded from slim, labelled in manifest/
  NOTICE/per-folder notice, installer requires
  `--allow-personal-only`. Full bundle must not be redistributed.
- **B-2 mitigated, not cured**: AirPlay dropped from canonical
  slim/default; in full it is personal-only with
  `licenses-airplay/SOURCE-NOTE.txt` disclosing receiver/source
  hash mismatch and missing OpenSSL/libplist source, plus
  playfair licence. Corresponding source remains unproven —
  do not redistribute the receiver.
- **B-3 disclosed**: iDriveDeck packages scope inference stated
  in NOTICE/manifest; idrive7-apps MIT + XDrive licence/source
  snippets now ship. Public release still needs upstream grant
  or rebuild-from-source.
- **B-4/B-5 fixed**: BM3-MGFlasher notice, idrive7-apps MIT,
  NBT-AAD Required Notice, MDeck MIT, playfair; per-file
  source/licence/redistribution attribution in manifest;
  per-folder `MDECK-NOTICE.txt` installs with each app so an
  installed subset carries attribution.

## Team 1 / Team 2 integration

- HealthOwlFS `units.prefs` exact-36 seed ships (delete to
  re-discover); 264 note/MISSING updated to asked-set-exact vs
  presentation-SDP. MStrobe menu is `Strobe (parked only)`.
  Foreign `diagbridge` inventory: installer conflict when an Owl
  app is selected, warning otherwise; INSTALL.md inventory step.
- Team 2 previews replace `59000.png` for the 11 verified apps
  (hash-pinned vs design manifest, dims checked); MTools
  `ImageDBFile` config line added (car-unverified);
  `extras-usb/mtools-picture.png` ships for USB install.

## Tests

- `framework/installable-routes/test_bundle.py` +
  `test_phase10_fix.py`: 35/35 OK (19 new regression tests).
- `framework/tests/test_phase10_framework.py` +
  `test_qa_phase9_installable.py` + `test_phase10_improvement.py`:
  39/39 OK after rollback-signature updates.
- Builder verify 0 problems for full and slim; sidecars verify;
  full rebuild byte-identical.
- Full `framework/ci.sh`: 572 tests, 3 failures + 1 error in
  phase7-RC hash pin / phase9 candidate installer areas being
  edited in parallel during this run (not installable-routes);
  all suites above pass.

Car-proven remains 0/11 as a set; parked staged restart is proof.

## Final integration addendum (2026-12-14)
Final counts supersede the interim test notes above:
ci.sh **613 OK exit 0** + bundle/installer **64/64**
(test_bundle 16 + test_phase10_fix 19 + test_phase10_fix2 20
+ test_phase10_fix2_licence 9) = **677 total**; UI checker
ALL CHECKS PASS (default 67.0 MB). Bundles re-verified at
final integration: sidecars OK, verify 0 problems both,
rebuild byte-identical both (different PYTHONHASHSEED);
host RC 10.0.0-rc1 unchanged (35,759 B). Candidate 11/11,
car-proven 0/11, MDeck-native QNX 0/15, overall 60-70%.
