# MDeck Phase 14 AUDIT A — installer/security (independent)

2026-12-14, PC only, read-only except this doc. No code fixed,
no bundle rebuilt, `framework/installer-exe/` untouched (not
read, listed or copied), nothing on the car, nothing pushed,
no authors contacted. Scope: canonical **9.3.10-rc1**
bundle/installer — zip traversal/bombs, journal/rollback
quarantine, foreign/NBT-AAD preservation, pinned hash,
superseded refusal, gateway IP, backup placement, signing
refusal semantics, count/hash claims. All probes synthetic in
`/tmp` (mutated bundle copies with their own correct external
sha256, synthetic Plugins/backup, throwaway signing seed
deleted after).

**Tree-moved caveat (material):** at audit start on-disk
`installer.py` was byte-identical to the bundle-embedded one
(194,124 B, sha256 `325cc603…e60ac`). Mid-audit another
Phase 14 team edited on-disk `installer.py`/`build_bundle.py`
(phase14-slim prepared pins; installer now 196,371 B,
`d9ec318f…d2b`). The dist bundles did not change (hashes
below, start = end). The embedded-vs-on-disk diff is
licence-pin only (no security function changed), and every
finding below was re-confirmed against the **canonical
embedded 9.3.10-rc1 installer** extracted to `/tmp`. Builder
`verify()` now correctly reports both 9.3.10 bundles as
`stale bundle` vs the new on-disk installer. Integration must
version-bump (never reuse 9.3.10-rc1 for new bytes) and
rebuild before any on-disk Phase 14 change ships.

## Verdict

Canonical 9.3.10-rc1 slim/full are byte-exactly as claimed,
the external-sha256 + hash-chain model is sound and honestly
labelled UNSIGNED, superseded refusal is exact, gateway and
backup-placement validation are strict, and NBT-AAD/NBTApps
survive install + rollback byte-identical as foreign
detection-only folders. No Critical/High. One new **Medium**
(quadratic comment-strip regex: a crafted foreign/payload
manifest hangs the installer for minutes), five new **Low**,
one Info, plus the carried A13-A2 slim/full counter-allocation
decision still blocking any signing ceremony.

**Counts: Critical 0 · High 0 · Medium 1 · Low 5 · Info 1**
(A14-A1..A7) + carried residuals (A13-A2 counter allocation;
journal checksum = integrity, not authentication; counter
memory opt-in while no key exists).

## Canonical truth re-measured

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| slim (conditional 260-270, not clean) | 8,862,743 B | 120 | `f00c1730000d13ebe9f2429a77e9f69408167f372cee9481e8a3f17ab0c9f6a1` |
| full (personal-only) | 18,638,237 B | 215 | `72e8b1f2e6d7af7b7bebf6e3596a848b21220f0df6b8cbddb3ff5ed0e3f0092b` |

- All 21 `dist/*.zip.sha256` sidecars `sha256sum -c` OK.
  Every entry regular-file `0o100644`, deflate, create_system
  3, no comment/extra/flag bits, no duplicates, no case
  collisions, no `nbt-aad`/`nbtapps`/`diagbridge`/hero/PNGWing
  entry names. Embedded `installer.py` identical in slim and
  full (194,124 B, `325cc603…e60ac`).
- Manifests: slim 118 listed files / 67,193,856 B / 11 apps,
  connectors exactly 260–270; full 213 files / 127,038,153 B /
  19 apps (260–272, 274, extras 105/112/118; **273 absent**).
  Slim redistribution label is the exact conditional/not-clean
  text; full is exactly `personal-only`.
- Nested zips: slim 18 (1,100 entries), full 33 (1,329); no
  absolute/`..`/backslash paths inside any canonical nested
  zip (but see A14-A7: the installer never checks this).
- Builder `verify()` was 0 problems at Phase 13 integration;
  now it flags the stale-installer mismatch (tree moved,
  above), which is correct behaviour. Rebuild byte-identity
  was **not** re-verified this audit (read-only task); it
  stands on the Phase 13 integration record.

## Counts — independently re-run

Suites were run in a `/tmp` copy of `framework/` (excluding
`installer-exe/`, with `dist/`, `design/`, `docs/`, `repos/`,
`inputs/` symlinked read-only), so the workspace tree was not
written:

- `framework/ci.sh` **exit 0, 791 tests OK** (invariants +
  native logic vectors 2,839 + workers 1,274, ASan/UBSan OK).
  First copy run failed 3 tests purely from missing
  `repos/`/`inputs/` siblings in the copy; with them
  symlinked, full ci.sh is green.
- Bundle/installer suite **147 ran, OK** (16+19+20+9+19+16+
  13+10+15+10 per file, counted and run). One test
  (`test_export_prepare_pins_and_hero`) skipped in the copy
  because the export tree is not in the copy; in-tree it runs.
  So 146 pass + 1 environment skip here, 147/147 in-tree
  stands on the Phase 13 record plus this re-run.
- Signing suite **9/9 OK**.
- **791 + 147 = 938** arithmetic and denominators verified.
  Candidate **11/11**, car-proven **0/11**, MDeck-native QNX
  **0/15**, overall **60–70%** — consistent with the
  artefacts; nothing here raises the band.

## Pinned hash / superseded — verified

- Wrong `--expected-sha256` refuses; grouped (spaced) hash
  accepted; renamed bundle file refuses (filename pinning);
  destructive install on sidecar auto-trust alone refuses and
  writes nothing (no Plugins dir created).
- Full superseded matrix, every `dist/` bundle with its own
  correct sha: 9.3.10-rc1 slim+full install-load OK;
  **9.3.0–9.3.7 and 9.3.9 slim+full (18 bundles) refuse
  install** with the exact-version message and load under
  `allow_superseded` for rollback recovery; 9.2.1-rc1
  (format-1) refuses both, matching `SUPERSEDED.txt`.

## Zip traversal / bombs — verified, one Low

Mutations of slim, each with its own correct external sha256:
extra entries `../evil`, `/abs/evil`, `apps/../../evil`,
backslash, `apps//evil`, `./evil`, `C:/evil`, `CON`,
`apps/NbtAad/evil.so`, `diagbridge`; symlink/FIFO/setuid/
world-writable/mode-0 entries (unlisted and, separately,
listed-name mode mutations: symlink/FIFO refuse as
non-regular, setuid refuses on mode; a listed 0755 data file
is accepted — harmless, install modes are installer-chosen);
directory entry; duplicate; case collision; zip comment;
prepended junk; appended junk. **All refused.** Chain-repaired
3 MiB-of-zeros listed file refuses on compression ratio;
600 MiB declared size refuses on metadata cap; stream read
cap refuses a 100 kB entry read at a 1,000-byte cap (declared
sizes not trusted). Caps: 1,000 entries, 64 MiB/entry,
512 MiB total, ratio 200 over 1 MiB.

- **A14-A2 Low — zip gap / fake-first-header polyglot loads
  (host-fixable).** `_check_local_headers` never requires the
  first central-directory entry to start at offset 0, nor the
  last entry's data to end where the central directory begins
  (its docstring claims both). Probed on the embedded
  installer: (1) 256 hidden bytes inserted between the last
  entry and the CD (EOCD CD-offset adjusted) load fine;
  (2) a complete fake local header (`evil.sh`, stored) placed
  before the real entries with all CD offsets shifted loads
  fine — a streaming extractor would extract `evil.sh` first,
  this installer never sees it. The external sha256 covers
  exact bytes, so exploitation needs the crafted bundle's hash
  pinned/confirmed and then a *different* extractor used —
  exactly the differential the container checks exist to
  prevent. Fix: require `ordered[0].header_offset == 0` and
  last `data_end == cd_offset`.

## Gateway / backup placement — verified

- Gateway matrix: `169.254.199.1`, `10.0.0.1`, `172.16–31.x`,
  `192.168.x` accepted and stamped into pinned folders
  (HealthOwlFS/ExhaustOwl keep `auto`); public, loopback,
  CGNAT, documentation, `169.254.0/255.x`, last-octet 0/255,
  leading zeros, hex, whitespace/newline, non-ASCII digits,
  short/long forms all refuse. Journal gateway must be the
  canonical string (int/public refuse).
- Backup placement: backup inside Plugins, Plugins inside
  backup, same dir, filesystem root, nonexistent nested
  backup, and backup reached through a symlink into Plugins
  all refuse before any scan/write; separate dirs pass. HU
  prefixes (`/var/opt/hmi`, `/opt/hmi`, `/fs/sda0`, `/net/hu`)
  refuse; lookalike `/var/opt/hmi2` is allowed (correct).
  Created backup is mode 0700.

## Foreign / NBT-AAD preservation — verified, one Medium

Synthetic rehearsal, real slim bundle, pinned sha, default
11-app install: `NbtAad` (136) + `NBTApps` (137) each with
nested binary, symlink, FIFO and hardlink, plus a marked old
`MTools` (with empty dir + FIFO). **Both foreign trees
byte-identical (content, symlink target, FIFO, hardlink
inode, modes) after install and after rollback**; old
`MTools` restored identical including FIFO/empty dir
(same-filesystem rename). Neither bundle contains an
NBT-AAD/NBTApps/diagbridge entry; wording is detection-only.
Fail-closed conflicts verified: foreign holder of 266
(manifest, top-level DescFile `.xml`, entity-encoded id,
root manifest), DTD-entity manifest, foreign `diagbridge`
with an Owl app selected, unmarked squatter, case-colliding
`mtools`, symlinked selected folder — all refuse pre-write.

- **A14-A1 Medium — quadratic comment-strip regex hangs the
  installer (host-fixable).** `connector_ids()` and
  `_scan_manifest_file()` strip XML comments with
  `re.sub(r"<!--.*?-->", …)`. Unclosed comments are
  quadratic: measured on the embedded installer, 8 kB of
  `<!--` repeats = 0.1 s, 20 kB = 0.7 s, 40 kB = 2.9 s,
  80 kB = 11.1 s, 240 kB (within the 256 KiB foreign-manifest
  cap) > 10 s timeout, extrapolating to ~2 minutes — and the
  scan path runs the regex twice per manifest, per foreign
  folder, before any conflict is reported. A crafted
  Plugins copy (or payload manifest in a crafted bundle)
  makes dry-run/install effectively hang; no integrity
  impact and Ctrl-C works, hence Medium not High. Closed
  comments and entity floods are linear (20 k = 0.0–0.06 s).
  Fix: linear comment strip (find `<!--`, find next `-->`,
  repeat; unclosed tail = problem or truncate), once, shared.
- **A14-A7 Info — nested holder/payload opacity.** A foreign
  folder whose *nested* DescFile (`sub/F.xml`) claims 266 is
  invisible to the scan (only top-level `*.xml` and
  manifest-like names at any depth are scanned), and a
  chain-repaired bundle whose nested `_ALL_Images.zip`
  contains `../../evil` + `/abs` entries loads fine (nested
  zips are hash-pinned opaque files, never extracted by the
  installer). Canonical nested zips are clean (above) and
  the HU loader presumably reads top-level DescFiles only,
  so this is defence-in-depth, not a demonstrated clash.
  Consider scanning nested `*.xml` fail-closed like
  manifest-like names, and a builder-side nested-zip path
  audit so a builder bug cannot ship traversal payloads the
  installer would wave through.

## Journal / rollback quarantine — verified, two Low

- User file added to `MTools`, payload file modified in
  `MShift`, nested `logs/` in `MBoost`, symlink planted in
  `MTemps`: rollback dry-run quarantines exactly those four
  and writes nothing; real rollback quarantines them under
  `backup/mdeck-rollback-quarantine/`, deletes only
  payload-matching files, restores old `MTools`
  byte-for-byte, invalidates journal to `.done.json`, second
  rollback refuses. Pre-seeded quarantine destination refuses
  before deletion with the pre-existing file intact.
  Cross-filesystem (Plugins `/tmp`, backup `/dev/shm`):
  replaced folder containing a FIFO refuses in preflight
  (nothing moved); quarantine of a user FIFO refuses in
  rollback dry-run. A13-A1 is fixed.
- Journal tamper (checksum recomputed): added `NbtAad`,
  added traversal, zeroed `bundle_sha256`, unknown key,
  unsigned `release_counter`, public/int gateway, dropped
  `replaced_hashes`, string `verified`, empty/duplicate
  `added`, removed checksum — **all refuse, nothing deleted**.
  Fabricated `signed:true` + key_id + counter is accepted —
  the stated trusted-backup residual (checksum is integrity,
  not authentication).
- **A14-A4 Low — quarantine symlink parent: dry-run accepts,
  real rollback refuses (host-fixable).** With
  `backup/mdeck-rollback-quarantine/MTools` pre-seeded as a
  symlink to `/tmp`, rollback *dry-run* reports
  `would_quarantine: [MTools/user.txt]` (plan checks the
  quarantine root and destination existence, not the
  per-folder parent), while the real rollback refuses
  ("destination appeared", journal kept, user file still in
  Plugins, nothing written through the symlink). Fail-closed
  and no data loss, but dry-run no longer predicts rollback
  exactly, which is a stated design invariant. Fix: in
  `_rollback_folder_plan.quarantine()`, refuse if any
  destination ancestor under the backup is a symlink.
- **A14-A5 Low — `_tree_hashes` is blind to FIFO/empty-dir/
  mode (host-fixable).** It records only regular files and
  symlink targets. Probed: deleting a FIFO and an empty dir
  and chmod-ing 0755→0644 in a replaced tree leaves the hash
  map identical. So backup/restore hash verification cannot
  detect loss of special files, empty dirs or exec bits in a
  replaced folder (same-filesystem move preserves them, and
  cross-device specials refuse, so impact is silent
  non-detection if the backup is altered/damaged, not normal
  operation). Fix: record dir/special/mode entries in the
  tree map (journal schema already allows arbitrary rel
  keys; digest format needs a `dir:`/`fifo:`/`mode:` form).

## Signing refusal semantics — verified, one Low + carried

Throwaway-key rehearsal in `/tmp` (seed deleted after),
canonical slim/full copies: sign slim at counter 1 OK **with
a zeroed sidecar beside it** (A13-A3 fixed — sidecar neither
warns nor blocks); sign full at the same counter refuses
(counter-state reuse); sign full at counter 2 OK; signing
superseded 9.3.9 refuses; signing a real bundle without
`--counter-state` refuses; verify with no pin reports
self-consistency only (exit 0, wording explicit); pinned
fingerprint OK; wrong fingerprint refuses (exit 2); missing
envelope reports UNSIGNED (exit 3). Installer side: unpinned
signature refuses destructive runs, dry-run records
`signed:false`; pinned fingerprint records `signed:true`;
`--pubkey` without `--signature` refuses. Dormant paths
(monkeypatched pin slot, embedded installer): unsigned
destructive refuses, signed-without-CLI-pin verifies against
embedded pin, revoked key_id refuses a valid signature.
Counter policy: unsigned-after-signed and lower-counter
refuse, `--allow-downgrade` warns and allows,
`--min-release-counter` refuses unsigned.
`PINNED_PUBKEYS_HEX`/`REVOKED_KEY_IDS` are empty; bundles are
UNSIGNED and say so on every run.

- **A13-A2 carried, still blocking ceremony:** one key + one
  counter-state cannot sign slim and full at the same counter
  (reproduced), and distinct counters make the lower-counter
  sibling a downgrade to an installer that recorded the
  higher (reproduced in counter policy). Decide allocation
  before any real key exists. the maintainer decision, host-side.
- **A14-A3 Low — `--counter-state` placement is unvalidated
  (host-fixable).** Unlike backup/Plugins/journal paths, the
  counter-state path gets no placement check. Probed on a
  signed install: pointing it at a *new* file inside
  `Plugins/NbtAad/` creates state inside the foreign folder
  (foreign preservation breach by operator path; an existing
  non-state file there refuses as malformed, so no overwrite
  of foreign content); pointing it at
  `backup/mdeck-install-journal.json` claims the counter,
  then the journal write silently overwrites the counter
  state — anti-downgrade memory destroyed with no warning,
  defeating the claim-before-install design. Fix: refuse
  counter-state inside Plugins or backup (resolved-path
  check like `_check_dirs`) and on HU prefixes.
- **A14-A6 Low — `mdeck_sign.py verify` ignores revocation/
  embedded pin (host-fixable, dormant).** With the key
  monkeypatched into the installer's `REVOKED_KEY_IDS`, the
  installer refuses the envelope while
  `mdeck_sign.py verify --fingerprint …` still prints
  `OK: bundle authenticated`. The sign tool has no revoked/
  pinned concept, so at a ceremony its verify step can bless
  a key the installer would refuse. Fix: teach the sign tool
  the installer's pin/revoked slots (import or parse), or
  label its verify output "pin-consistency only; installer
  pin/revocation not checked".

## Host-fixable vs car/SDP

- Host-fixable now: A14-A1 (linear comment strip), A14-A2
  (first/last local-header anchoring), A14-A3 (counter-state
  placement), A14-A4 (quarantine ancestor symlink check),
  A14-A5 (tree-hash completeness), A14-A6 (sign-tool
  revocation), A14-A7 (nested scan/builder audit, optional),
  plus integration version-bump/rebuild/re-count for the
  Phase 14 on-disk changes.
- the maintainer decision: A13-A2 counter allocation + ceremony go,
  seed storage/backup, parked install session.
- Car/SDP-gated (unchanged): car-proven 0/11, HealthOwlFS
  W20204I load, native QNX 0/15, connector 273 signed
  Updates, MStrobe gates compiled in.

## Bottom line

9.3.10-rc1 slim/full are byte-exact, honestly UNSIGNED,
exact-version gated, traversal/journal/foreign hardened, and
preserve NBT-AAD/NBTApps byte-identical detection-only;
938-test claim independently reproduced (791 ci exit 0 +
147 bundle + 9 signing). No Critical/High and no blocker for
the canonical bundles as they stand. Fix A14-A1 (Medium DoS)
and the five Low host-side, decide A13-A2 before any key
ceremony, and treat the mid-audit on-disk Phase 14
installer/builder changes as unshipped until a version bump
+ rebuild + quiescent re-count.
