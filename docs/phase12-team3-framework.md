# MDeck Suite Phase 12 Team 3 — framework / installer / signing

2026-12-14, PC only. Nothing on the car, nothing pushed, no
authors contacted, licences preserved, NBT-AAD untouched,
AirPlay GPL separate/personal-only in full only, full
write-capable set unchanged. Scope was disjoint: `framework/`
code+tests+docs and this doc. No `design/`, no top-level
README/CHANGELOG edits (integration owns those).

## Artifacts (version bumped twice, never reused)

Installer code ships inside the bundle, so hardening changed
bytes: **9.3.3-rc1 -> 9.3.4-rc1 -> 9.3.5-rc1**. 9.3.4 was
built to dist, then the installer changed again (truncated-
markup decoding), so 9.3.4 was superseded rather than reused
with different bytes; it remains in dist as evidence only.

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| `framework/installable-routes/dist/mdeck-suite-9.3.5-rc1-slim.zip` (conditional default 260-270, not clean) | 8,917,300 B | 120 | `8947ad52b3a7d5d82f535faabbc3ca7b1d2a43372a1609f0a537ef539a5d810a` |
| `framework/installable-routes/dist/mdeck-suite-9.3.5-rc1.zip` (full, personal-only as a whole) | 18,728,569 B | 215 | `764bd8834d26d034309b5679b262f8ea626c1479ad43e5ef594c3116c634bb08` |

Delta vs 9.3.3-rc1: +9,911 B slim / +9,956 B full (installer
growth 104,915 -> 139,000 B raw, provenance row notes,
INSTALL signing text). Sidecars `sha256sum -c` OK both (run
inside `dist/`), builder `verify()` = `[]` both, rebuild
byte-identical both (slim `--groups apps` PYTHONHASHSEED=42,
full PYTHONHASHSEED=999, `cmp` clean against dist).
Embedded `installer.py` byte-identical to on-disk both.
Default connectors 260-270 both, exact-36 `units.prefs` seed
retained. `dist/SUPERSEDED.txt` updated (9.3.4/9.3.3/...).
Candidate 11/11, car-proven **0/11**, MDeck-native QNX
**0/15** — unchanged; no percentage claim here.

## Foreign-manifest encoding robustness (re-audit L1 closed)

Baseline probes confirmed the residual class was wider than
L1: `encoding="utf-16le"`/`"cp037"` over plain ASCII garbled
to text with no `<` and silently skipped; BOM-less UTF-32
decoded with NULs and was invisible; a no-markup/empty
`.manifest` silently skipped; a missing bundle tracebacked.

`_decode_manifest_bytes` now fails closed on mismatch:

- Decoded text must contain XML markup (`<` and `>`) and no
  NULs, whatever the BOM/declaration says. Declared-codec
  garble, truncated markup, empty and garbage manifests are
  scan problems / payload refusals, never silent skips.
- BOM-less UTF-32 LE/BE detected by 4-lane null pattern
  before UTF-16; BOM-less UTF-16, UTF-8/16/32 BOMs retained.
- Encoding declaration search is case-insensitive;
  non-text transforms (`base64`, `rot13`, `zip`, ...) refuse.
- Correctly encoded forms still decode and claim: UTF-32
  BOM/BOM-less, UTF-16, UTF-8 BOM, EBCDIC cp037 (declaration
  itself EBCDIC), iso-8859-1 with uppercase `ENCODING=`,
  utf-7. All pinned by regression tests.
- Holder claims widened fail-closed: `<id>260abc</id>`,
  `<id>260.0</id>`, `<id>0x104</id>` claim 260; a
  connector/id claim with no parseable number is a problem.
  A manifest with no connector claim at all still relies on
  the manual Plugins inventory (stated residual).

## Licence label-if-present closed (re-audit L2)

Attribution is now required and pinned in installer
`_check_bundle`, not label-if-present:

- Every file entry: non-empty `source`/`licence`/
  `redistribution`, no placeholder licence (`as named in
  file`, `unknown`, `see file...`), redistribution value in
  {personal-only, notice-preserved} and exactly the value
  pinned for its folder (`licenses-airplay/` and personal-
  only folders personal-only, everything else
  notice-preserved).
- Every app row: `source`/`licence`/`redistribution`/`note`
  required; redistribution exactly pinned; source category
  pinned per folder (cal/owl/idd:); iDriveDeck rows must
  disclose the packages scope inference; HealthOwlFS must
  name Barlow, ExhaustOwl must not; Airplay GPL required
  unconditionally, GPL banned on every other row.
- Top-level redistribution pinned by variant: slim must
  start `conditional` and say `not clean`, full must be
  exactly `personal-only`. A crafted bundle cannot relabel
  itself clean. Real-bundle provenance pinned exactly
  (`EXPECTED_PROVENANCE`: upstream commits, CalgonDD exe
  sha256 + carved counts, iDriveDeck package hashes).
- Builder: a licence file with no explicit label now stops
  the build (placeholder fallback removed); `verify()` also
  checks row completeness, provenance labels, folder-notice
  trademark disclosure, slim NOTICE/INSTALL conditional +
  UNSIGNED labelling, full personal-only + UNSIGNED.
- Synthetic fixtures in three test files were reconciled to
  carry the required attribution (no test weakened).

## Slim conditional provenance/trademark: labelled further

Host-fixable reduction is limited (folder/lib/worker names
and upstream art are baked into payloads; renaming would
break the candidate set), so labelling was tightened where
a reviewer actually looks:

- Every app row note now ends with a per-source
  `provenance: ...` residual label (carved private-build
  unknown deltas / iDriveDeck packages inference / OwlDrive
  byte-exact-except-seeds; trademark names/art disclosed),
  in both the manifest and INSTALL.md app list. No empty
  notes ship.
- Installer dry-run diff prints a `Redistribution:` line
  (slim conditional/not-clean, full personal-only) under the
  UNSIGNED/SIGNED header.
- Slim NOTICE/INSTALL say `not clean` literally (was
  `not 'clean'`), builder verify requires the conditional /
  not-clean / trademark / packages / private-build-provenance
  phrases in slim NOTICE.
- Remaining B11-4 substance unchanged and still the maintainer/upstream
  gated: iDriveDeck packages MIT-scope inference, carved
  private-build unknown deltas, trademark names/art and the
  recoloured parallelogram motif. Slim stays conditional,
  not clean; full stays personal-only (B11-1/B11-2 unchanged).

## Signing key pinning: design ready for the maintainer, still UNSIGNED

No real key was created; rehearsals used a throwaway key
outside the repo (deleted after) and a fixed test seed.
Bundles remain **UNSIGNED**, honestly labelled on every run.

- Installer pin slot: `PINNED_PUBKEYS_HEX = ()` and
  `REVOKED_KEY_IDS = frozenset()` with ceremony comments.
  While empty, authenticity needs an explicit pin; once the maintainer
  fills it (version bump), destructive runs refuse unsigned
  bundles and signatures from any other key, and revoked
  key_ids refuse even valid signatures. Logic is implemented
  and tested via monkeypatched pins.
- Pin forms: `--pubkey` accepts 64-hex (spaces fine),
  base64, a file, or a pin JSON (`mdeck-pubkey-pin` v1,
  public data, consistency-checked, symlink/oversized
  refuse). `--pinned-fingerprint` accepts the grouped
  sha256(public key) the maintainer publishes — equivalent to pinning
  the key, since the envelope key must hash to it.
- Anti-downgrade wired (was journal-record only):
  `--counter-state <file>` (`mdeck-counter-state` v1, shared
  signer/installer format, atomic replace, malformed state
  refuses rather than resetting) records the highest signed
  counter installed; a lower counter or an unsigned/unpinned
  install after a signed one refuses in preflight (dry-run
  predicts install) unless `--allow-downgrade` is explicit.
  Backup `.done` journal history is checked the same way.
  `--min-release-counter N` pins a floor. Rollback is exempt
  (recovery). Sign-side `--counter-state` refuses counter
  reuse/decrease for the same key. A different key is
  rotation: allowed, state re-anchored, fingerprint
  publication is the trust decision (stated).
- `mdeck_sign.py`: `keygen --pin-out`, new `pin` subcommand,
  `verify --fingerprint`, strict envelope key set/lengths
  (aligned with installer), capped/duplicate-checked manifest
  read in `bundle_identity`, capped seed/pubkey reads.
- Ceremony for the maintainer written in `framework/signing/README.md`:
  offline generation, sealed backup, fingerprint publication,
  pin embedding via version bump, counter discipline,
  rotation/revocation and its honest limit.
- Rehearsal on the real slim bundle: keygen outside repo ->
  pin file -> sign counter 1 with counter-state -> tool
  verify pinned OK -> installer signed dry-run SIGNED header
  via `--pinned-fingerprint` -> key deleted.

## Installer ergonomics

- Missing/typo'd bundle, missing `--backup`/`--gateway`,
  and selection flags on `--rollback` are clean `ERROR:`
  exit-2 messages before any confirmation prompt; no
  tracebacks (OSError caught in `main`).
- `--help` has worked examples (dry-run/install/rollback/
  signed), exit codes and UNSIGNED state; confirm prompt
  shows bundle/plugins/backup; `--timing` prints elapsed.
- Grouped copy-paste hashes accepted for
  `--expected-sha256` and `--pubkey`; `--only`/`--exclude`
  dedupe; install/rollback JSON is indented/sorted.
- Dry-run diff: redistribution line, MiB total, NEXT step
  line; missing Plugins/backup dirs warn (typo'd path no
  longer looks like a clean first install).

## Performance / startup (measured, same host)

Baseline (9.3.3) -> Phase 12, medians; parallel teams were
running, so treat as indicative, not lab numbers. The
load_bundle comparison was interleaved old/new same-session.

| Measurement | Before | After |
|---|---:|---:|
| `installer.py --help` wall | 0.263 s | 0.101 s |
| `import installer` wall | 0.110 s | 0.056 s |
| slim dry-run wall | 0.474 s | 0.430 s |
| `load_bundle` slim selected (interleaved) | 0.265-0.277 s | 0.249-0.251 s |
| `load_manifest` slim | 0.017 s | 0.017 s |

Changes: `argparse`/`ipaddress`/`shutil` out of the import
path (argparse in `main`, manual strict gateway parse with
the same refusals, lazy `shutil`, `os.statvfs` free space);
hash-while-reading in `load_bundle` (no second sha256 pass
over ~67 MB) with 1 MiB capped requests; entity decoding
skipped for plain manifests; per-app file grouping/bytes in
one pass. Payload decompress+hash still dominates dry-run;
Ed25519 verify ~7 ms pure Python, unchanged.

## Tests (exact, at run time)

- Bundle/installer suite: **114/114 OK**
  (test_bundle 16 + test_phase10_fix 19 + test_phase10_fix2
  20 + test_phase10_fix2_licence 9 + test_phase11_framework
  16 + test_phase11_fix1 19 + **test_phase12_framework 15
  new**).
- `framework/ci.sh`: **exit 0, 691 tests OK**, invariants OK,
  native vectors 2,839 + workers 1,111 lines (gcc +
  ASan/UBSan) at that run. The 691 includes parallel teams'
  Phase 12 additions present in the tree
  (`test_phase12_improvement.py`, native worker growth) plus
  **test_phase12_signing 4 new**; integration should recount
  at merge. New Team 3 tests: 19.
- Builder verify 0 problems both bundles; sidecars OK;
  rebuild byte-identical both; synthetic-HU rehearsal on the
  real slim bundle (foreign NbtAad + marked old MBoost):
  dry-run rc 0, install rc 0, rollback dry-run + rollback
  rc 0, old MBoost restored, NbtAad byte-identical.

## Residuals remaining (stated, not hidden)

- Bundles UNSIGNED until the maintainer's key ceremony; authenticity is
  the out-of-band sha256 (sidecar beside the zip is not
  out-of-band). Pin/counter machinery is ready and tested,
  but an unpinned signature is still not authenticity.
- B11-1/B11-2 (full personal-only) and B11-4 (slim
  conditional) substance unchanged: no notice cures them;
  cures are upstream grant/source rebuild/art removal or
  dropping payload — the maintainer calls.
- Re-audit L3/L4 unchanged by design: version floor is not
  an exact-version allowlist for repacked/synthetic names;
  library API `require_external=False` defaults remain (CLI
  requires external auth); `_tree_hashes` blind to
  FIFO/empty-dir/permissions (move/quarantine preserve them).
- A foreign manifest with no connector claim at all remains
  invisible to the scan in principle; manual Plugins
  inventory before first install is still required.
- Journal checksum is integrity, not authentication (backup
  dir trusted); counter-state/history likewise live in
  trusted local files — deleting them resets anti-downgrade
  memory, which is why malformed state refuses but absent
  state is a fresh start by design.
- Car proof unchanged: candidate 11/11, car-proven 0/11,
  MDeck-native QNX 0/15. Nothing here touches the car.

## Integration notes

Canonical bundles are now **9.3.5-rc1** slim/full above.
Docs that pin 9.3.3 sizes/hashes (top-level README,
CHANGELOG, delivery-summary, roadmap, qa-triple-check,
user-guide, installable-routes doc, signed-updates status,
UI bundle-truth checker/screens) need the integration pass
to move to 9.3.5-rc1 / 8,917,300 B / 18,728,569 B and the
hashes above; test counts move to bundle 114 + ci recount.
Host RC bundle unchanged by this team. Nothing installed on
the car, nothing pushed, no authors contacted.
