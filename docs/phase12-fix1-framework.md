# MDeck Phase 12 FIX1 — framework / installer / licence

2026-12-14, PC only. Nothing on the car, nothing pushed, no
authors contacted. Scope: `framework/` + this doc. Fixes the
host-fixable remainder of Auditor A (`phase12-audit-a-installer.md`,
A12-M1 + Lows, re-verified on the 9.3.5-rc1 tree — several had
changed shape under Team 3's fixes) and Auditor B
(`phase12-audit-b-licence.md`, B12-4/5/6/7 host-fixable parts),
plus the maintainer's 06:48 CST clarification on NBT-AAD/NBTApps.
**B12-1/2/3 substance is not closed by this work** (below).

## Artifacts (version bumped, never reused)

Installer/builder/labels changed bundle bytes:
**9.3.5-rc1 -> 9.3.6-rc1**.

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| `framework/installable-routes/dist/mdeck-suite-9.3.6-rc1-slim.zip` (conditional default 260-270, not clean) | 8,924,856 B | 120 | `e337ab8da32d480d299f95ba1afe370363659ec2139a537fd681e14ed37596e3` |
| `framework/installable-routes/dist/mdeck-suite-9.3.6-rc1.zip` (full, personal-only as a whole) | 18,737,063 B | 215 | `9bd192aacfe47d821de76c755966231b322ce1882906d688bd26c7f99ea88b12` |

Sidecars `sha256sum -c` OK both (inside `dist/`), builder
`verify()` = `[]` both, rebuild byte-identical both
(PYTHONHASHSEED 42 slim / 999 full, `cmp` clean), embedded
`installer.py` byte-identical to on-disk both, default
connectors 260-270, exact-36 `units.prefs` seed retained.
`dist/SUPERSEDED.txt` rewritten (9.3.5 superseded, precise
rollback truth incl. the 9.2.1 format-1 exception);
`dist/dry-run-diff.txt` regenerated from the 9.3.6 slim
dry-run. Real-slim synthetic rehearsal (foreign `NbtAad` +
marked old `MBoost`, pinned `--expected-sha256`): dry-run,
install, rollback all rc 0, old `MBoost` restored, foreign
intact. Candidate 11/11, car-proven **0/11**, MDeck-native
QNX **0/15**, bundles **UNSIGNED** — unchanged.

## NBT-AAD / NBTApps (the maintainer clarification)

Android Auto / NBT-AAD is installed via NBTApps and is
foreign to MDeck. Confirmed and now stated in installer
docstring, bundle `INSTALL.md`, `licenses/NOTICE.txt`,
builder header and framework READMEs: the installer only
detects it (connector-holder + diagbridge inventory) for
coexistence; it never installs, updates, removes, renumbers
or manages NBT-AAD/NBTApps/Android Auto; MDeck ships no
second Android Auto path and no HUD/cluster sender;
diagnostics are HSFZ-only (no diagbridge/MOST tunnel). No
wording implying MDeck manages Android Auto remains in the
framework installer/builder/README surface. Regression test
`test_nbt_aad_nbtapps_preserved_byte_identical`: `NbtAad` +
`NBTApps` folders (nested binaries) are `not_touch` in the
plan, absent from the journal, and byte-identical (tree
hashes) through install + rollback; neither bundle contains
an `nbt-aad`/`nbtapps` entry name.

## A12-M1 — signing tool (`framework/signing/mdeck_sign.py`)

Re-verified on 9.3.5: the `.tmp` write already used
`O_EXCL` + stale-temp refusal (victim preserved in my probe),
but seed/pubkey/envelope reads followed symlinks, were
stat-then-read unbounded, and a 0644 seed was accepted.
Now: every read is capped on actual bytes, regular-file,
`O_NOFOLLOW` (`_read_capped_no_follow`); seed must not be
group/world-accessible (0644 refuses with chmod-600
guidance); all temp/output writes are `O_EXCL|O_NOFOLLOW`
with cleanup on failure (sign/pin/counter-state/keygen, and
builder zip/sidecar temps too); duplicate JSON keys refuse
in envelope, pin, counter-state and bundle manifest.

## A Lows — verified on 9.3.5, fixed

- **L2 superseded rollback stranded (worse than audited):**
  on 9.3.5, `allow_superseded` load of 9.3.0/9.3.1/9.3.2
  slim *and* full refused on Team 3's new label checks
  (redistribution wording, provenance shape, placeholder
  licences). Fix: superseded rollback loads
  (`allow_superseded`, version != current) exempt label-era
  checks only; identity, car/framework, allowlists, hashes
  and journal checks still apply. All of 9.3.0–9.3.5 slim+full
  now load for rollback and refuse install; superseded-full
  rollback dry-run regression-tested. 9.2.1 format-1 still
  refuses even rollback — stated in `SUPERSEDED.txt`
  (embedded installer / manual restore only).
- **L3 counter/envelope strictness:** counters bounded
  `[0, 999999999]` in installer envelope, journal,
  counter-state, history, `--min-release-counter`, and the
  signing tool (10^30 refuses everywhere). Signing tool:
  extra/duplicate envelope keys refuse (duplicate-key file
  previously verified rc 0); a real mdeck-suite bundle signs
  only at/above current version, under its released
  filename, with `--counter-state` required (superseded
  signing and counter reuse refuse; synthetic rehearsal
  signing is labelled). `bundle_identity` refuses polyglot
  containers, duplicate entries, dangerous entry modes and
  non-canonical bundle names. Installer envelope was already
  exact-key/duplicate-key strict; bounds added.
- **L4 journal:** int gateway already refused cleanly after
  Team 3's manual parse (no more TypeError), but schema
  optionality remained. Now core fields are required
  (`gateway` canonical string, `replaced_hashes` covering
  exactly the replaced folders, `verified` present —
  `verified:false` crash state still allowed),
  `journal_sha256` required for current-version journals
  (pre-9.3.3 superseded journals may lack it so their
  rollback is not stranded; present checksum always
  verified), signed/signing-key/counter consistency and
  bounds enforced. `_check_gateway` requires `str`, no
  whitespace trimming.
- **L5 zip container:** prepended/appended junk and zip
  comment refuse (EOCD must be exactly the last 22 bytes,
  zero comment, central directory ends at EOCD, local header
  at offset 0); entry comments/extras/flag bits refuse;
  setuid/setgid/sticky, group/world-writable and mode-0
  entry modes refuse (shipped entries are 0100644; synthetic
  0600 remains acceptable — safe for manual unzip).
- **L7 version/filename:** exact-version allowlist, not a
  floor — this installer installs exactly 9.3.6-rc1;
  superseded *and* newer refuse install (newer needs its own
  embedded installer; rollback-recovery load still allowed).
  Leading-zero / non-canonical `mdeck-suite-*` names refuse
  instead of skipping pinning as "synthetic". Zip filename
  must equal `<manifest bundle>.zip` for real bundles
  (renamed/wrong-file refuses); builder refuses to create a
  bundle under a name the installer would refuse.
- **L8 commented manifest / blind spots:** XML comments are
  stripped before both id search and the no-parseable-id
  problem check (fully commented-out manifest is inert);
  `<!ENTITY` definitions outside comments fail closed
  (L1 residual); `*.manifest` at the Plugins root is scanned
  (holder `(Plugins root)`), root `*.manifest` directories
  are problems; diagbridge inventory is recursive at any
  depth, case-insensitive, root included. Residual, stated:
  a folder with only a DescFile `.xml` is not scanned for a
  connector — all 19 shipped DescFiles carry no connector
  id, so this matches the known format; manual Plugins
  inventory remains required.
- **L9 backup chmod/alias:** `chmod 0700` only a backup dir
  the installer creates; a pre-existing group/world-accessible
  backup warns and is not silently tightened. Bind-mount
  aliasing: backup/Plugins inode identity against each
  other's descendant dirs (bounded walk) refuses.
- **L10 library defaults:** `install`/`rollback`/
  `preflight_install` now default `require_external=True`.
  `load_manifest`/`load_bundle` stay `False` (read-only),
  documented in the docstring. Existing synthetic tests pass
  `require_external=False` explicitly; real-bundle tests
  confirm the sidecar explicitly.
- L1/L6 were closed by Team 3 and re-verified via the new
  exact-label pinning below; L11 (UNSIGNED, car-proven 0/11)
  unchanged and honestly labelled.

## B12-4/5/6/7 — licence labels and notice wording

- **B12-4 label strictness:** for the current real bundle,
  per-file source/licence and per-row licence/source are
  pinned *exactly* in the installer
  (`expected_file_attribution` / `expected_row_licence`),
  upstream attribution must be complete, slim redistribution
  and the `missing` known-gaps list are exact, provenance
  exact (already). Chain-repaired relabel-everything-GPL,
  provenance hash-swap, `missing: []` and slim-relabel
  crafted bundles all refuse (regression-tested). Synthetic
  bundles keep required-field checks; superseded rollback
  loads exempt era labels (above). Builder `verify()` now
  checks the same exact labels and notice phrases, not
  presence only — still not cited as licence proof for
  foreign bundles.
- **B12-5 over/under-attribution:** Airplay shell files are
  MIT-only per file (mixed label stays on row/folder; only
  the receiver is GPL); CalgonDD and idrive7 labels name
  JackieZ123430 (Chinese translation); Owl binaries/fsrender
  name the ID6 Apps adapted code, plain Owl files do not;
  ExhaustOwl notice states Barlow does not apply there;
  tune notices state the bootmod3/MG Flasher notice scope
  (MHDLive: does not cover MHD) and map its named licence
  files to `licenses/MIT-iDriveDeck.txt` /
  `licenses/MIT-idrive7-apps.txt`; `licenses/xdrive/*`
  source is `idd:xdrive.zip`, not generic notice; per-file
  notes state bundle-level redistribution governs (slim
  conditional on every file, full personal-only on licence
  files).
- **B12-6 notice wording:** replaced 55998 headers are no
  longer called text-only anywhere in builder/bundle text
  (wordmark + small blue slash/bar, no M mark/vendor logo);
  NOTICE "Other MDeck changes are exactly" now lists
  MStrobe-badge, mtools-picture, generated NOTICE/MIT-MDeck/
  INSTALL/installer and folder notices; folder-notice
  generated-files list is folder-exact (Owl gateway upstream,
  seeds/badge/art only where shipped); separability stated
  for Airplay folder (not a redistributable unit alone),
  XDriveControl folder (xdrive source stays PC-side) and
  mtools-picture (no embedded licence header).
- **B12-7 provenance hash swap:** already correct in 9.3.5
  (sportdeck `3d8bff4f…`, road-jet `8b4cd791…`); now
  regression-pinned against the actual package files,
  installer `EXPECTED_PROVENANCE` and shipped manifest, and
  a crafted swap refuses.

## Not closed — the maintainer/upstream gated (labelled only)

- **B12-1** MCodes private DTC titles + tune private-build
  binaries in full: personal-only, gated, absent from slim.
  Cure is public-source rebuild or dropping the apps.
- **B12-2** AirPlay GPL corresponding-source mismatch +
  absent libplist/OpenSSL source: personal-only, separated,
  disclosed in SOURCE-NOTE. Cure is matching source/rebuild
  or dropping 271.
- **B12-3** Slim conditional: iDriveDeck packages licence
  inference, carved private-build provenance, trademark
  names/art/motif. Slim is never called clean.
- No release key exists; bundles UNSIGNED, pin slot empty;
  authenticity is the out-of-band sha256. Car proof
  unchanged: candidate 11/11, car-proven 0/11, MDeck-native
  QNX 0/15. Nothing touches the car.

## Tests (exact, at run time)

- Bundle/installer suite: **127/127 OK** (test_bundle 16 +
  test_phase10_fix 19 + test_phase10_fix2 20 +
  test_phase10_fix2_licence 9 + test_phase11_framework 16 +
  test_phase11_fix1 19 + test_phase12_framework 15 +
  **test_phase12_fix1 13 new**).
- Signing: `test_phase12_fix1_signing` **7 new** +
  test_phase12_signing + test_phase11_signing = **16/16 OK**;
  relevant framework subset (qa_phase9_installable +
  phase10_framework + signing x3) **38/38 OK** after fixing
  the one library-default call site my change affected.
- `framework/ci.sh` could **not** complete at run time:
  its invariants assert the writeops FEATURES connector set
  `{263,264,265,266,267,269,272,273}` while the parallel
  logic team's in-flight `mdeck/writeops.py` (edited during
  this run) now reports 260-269/272/273. Framework
  `unittest discover` at that moment: 720 tests, 24 failures
  + 3 errors, in logic/native/RC areas under parallel edit
  (one error was mine — qa_phase9 library default — fixed
  and re-verified above). Integration must recount on a
  quiescent tree; no logic/native code was touched here.

## Integration notes

Canonical bundles are now **9.3.6-rc1** slim/full above.
Docs pinning 9.3.5 sizes/hashes (top-level README, CHANGELOG,
delivery-summary, roadmap, qa-triple-check, user-guide,
installable-routes doc, signed-updates status, UI bundle-truth
checker/screens) need the integration pass to move to
9.3.6-rc1 / 8,924,856 B / 18,737,063 B and the hashes above;
test counts move to bundle 127 + ci recount. Host RC bundle
unchanged by this team. Nothing installed on the car, nothing
pushed, no authors contacted.
