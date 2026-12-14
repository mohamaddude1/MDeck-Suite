# MDeck Phase 13 AUDIT A — installer/security (independent)

2026-12-14, PC only, read-only except this doc. No bundle
rebuild, `framework/installer-exe/` untouched (separate team),
nothing on the car, nothing pushed, no authors contacted.
Scope: canonical **9.3.9-rc1** bundle/installer security —
hashes, traversal, journal/rollback, foreign/NBT-AAD
preservation (detect-only), signing-readiness claims,
superseded refusal, count claims. Probes ran in `/tmp`
(synthetic Plugins copies, mutated bundle copies, throwaway
signing key deleted after).

**Tree-moved caveat (material):** at audit start on-disk
`installer.py` was byte-identical to the bundle-embedded one
(186,354 B, sha256 `d4f03f04…aaedc`). Mid-audit another
Phase 13 team changed `installer.py` (→191,119 B,
`eb9738d6…e245`) and `build_bundle.py` (106,168→120,738 B,
with a transient SyntaxError while editing). The dist
bundles did not change (hashes below, start=end). All
installer probes below are against the **canonical embedded
9.3.9-rc1 installer**; builder `verify()` now correctly
reports both 9.3.9 bundles as `stale bundle` vs the new
on-disk installer. Integration must version-bump (never
reuse 9.3.9-rc1 for new bytes) and rebuild before any of
the on-disk changes ship. Finding A13-A1 was re-checked in
the new installer source and still applies (`_move`
unchanged).

## Verdict

Canonical 9.3.9-rc1 slim/full are byte-exactly as claimed,
hash-chain + external-sha256 model is sound and honestly
labelled UNSIGNED, traversal/container/journal/foreign
defences held against every mutation I tried, superseded
install refusal is exact, and NBT-AAD/NBTApps are preserved
byte-identical as foreign detection-only folders. Signing
mechanism is rehearsal-proven including the dormant
pinned-slot/revoked paths, but **not ceremony-ready** until
the slim/full counter-allocation decision (A13-A2) is made.
No Critical/High/Medium. One new Low (cross-filesystem
move of a replaced folder containing a FIFO/special file),
plus two Low signing/wording items.

**Counts: Critical 0 · High 0 · Medium 0 · Low 3**
(A13-A1..A3) + stated residuals carried from Phase 12
(journal checksum = integrity not authentication; counter
memory opt-in while no key exists; synthetic-name label
pinning is CLI-gated accident protection).

## Canonical truth re-measured

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| slim (conditional 260-270, not clean) | 8,931,691 B | 120 | `fe0b71a6bf40ac5d7588238cb98a2a695117d31dce90cbc22622b9901c291ea1` |
| full (personal-only) | 18,743,910 B | 215 | `bdcf3e7884690deed1b4731b806b81c821eca9061e4edc7830e208bd653f090b` |

- All 19 `dist/*.zip.sha256` sidecars `sha256sum -c` OK.
  README / `dist/SUPERSEDED.txt` / bundle `INSTALL.md` /
  `docs/user-guide.md` sizes, hashes, UNSIGNED and
  sidecar-is-not-out-of-band wording all agree (one wording
  slip in a Phase 13 doc: A13-A3).
- Every entry regular-file `0o100644`, deflate,
  create_system 3, no comment/extra/flag bits, no
  duplicates, no case collisions, no unsafe paths, no
  `nbt-aad`/`nbtapps`/`diagbridge`/hero/PNGWing entry names.
  Embedded `installer.py` identical in slim, full and (at
  audit start) on disk.
- `load_bundle` (external sha pinned): slim 118 files /
  67,257,349 B / 11 apps, connectors exactly 260–270;
  full 213 files / 127,138,482 B / 19 apps (260–272, 274,
  extras 105/112/118; **273 absent**, `missing` still
  discloses 273/264-registry/260-twin-DME). Slim
  redistribution is the exact conditional/not-clean label;
  full is exactly `personal-only`.
- Nested zips: slim 18 (1,100 entries), full 33 (1,329);
  no absolute/`..`/backslash paths inside any of them.
  (Nested payload zips are opaque to the installer; they
  are hash-pinned as files, never extracted by it.)
- Builder `verify` was 0 problems at Phase 12 integration;
  I did not rebuild (task forbids it) and mid-audit builder
  edits make a fresh verify a moving target — it now
  flags the stale-installer mismatch, which is the correct
  behaviour. Rebuild byte-identity is therefore **not
  re-verified this audit**; it stands on the Phase 12
  integration record.

## Hashes / authenticity model — verified

- Wrong `--expected-sha256` refuses; renamed bundle file
  refuses (filename pinning); destructive install/rollback
  on sidecar auto-trust alone refuses, `--confirm-sidecar-
  sha256` or pinned hash required. Every CLI run prints
  UNSIGNED / out-of-band-sha256-only.
- Payload byte-flip: `load_manifest` alone still loads
  (it reads only manifest/DescFile/gateway metadata — by
  design, documented), but `load_bundle` and therefore
  preflight/install refuse on hash mismatch. Library
  callers must not treat `load_manifest` as payload
  verification; the CLI path never does.
- Chain-repaired crafted manifests (hashes + chain +
  manifest-sha recomputed) still refuse on exact
  attribution/label pinning and path safety (below), so
  the unkeyed hash chain is not the only line of defence
  for real-named bundles. It remains tamper-evidence, not
  authenticity — stated everywhere current.

## Traversal / container — verified

Mutations of slim, each with its own correct external
sha256 supplied so only internal checks could refuse:
`../evil`, `/abs/evil`, `apps/../../evil`, backslash,
`apps//evil`, `./evil`, `C:/evil`, `CON`, trailing
dot/space, `name:ads` (unlisted-entry refusal); symlink,
FIFO and setuid entries (non-regular / dangerous-mode
refusal); directory entry; duplicate entry; case-collision
entry; extra `apps/NbtAad/…` payload; prepended junk;
appended junk; zip comment; local-header name patch
(local≠central differential). **All refused.**
Chain-repaired variants listing the evil name in the
manifest: `../evil`, `/abs/evil`, backslash and
`apps/MBoost/../../evil` refuse as unsafe paths;
`C:/evil`, `CON.txt`, ADS colon, trailing dot/space and
`.mdeck-tmp-x` refuse on attribution/allowlist pinning
before any write path is reached. Install writes are
top-level filenames only (`_safe_name`, no `/`), atomic
temp+fsync+rename, deterministic modes (folders 0755,
data 0644, `.so`/`-qnx`/`fsrender` 0755 in my rehearsal).

## Superseded refusal — verified (full matrix)

Every `dist/` bundle probed: 9.3.9-rc1 slim+full install-
load OK; **9.3.0–9.3.7 slim and full (16 bundles) refuse
install** with the exact-version message and load under
`allow_superseded` for rollback recovery; 9.2.1-rc1
(format-1) refuses both, matching `SUPERSEDED.txt`'s
stated exception. CLI: superseded `--dry-run` exits 2,
current `--dry-run` exits 0, `--apply` exits 2 (the maintainer-gated).
Signing a superseded bundle also refuses (below).

## Foreign / NBT-AAD preservation — verified

Synthetic rehearsal, real slim bundle, pinned sha:
`NbtAad` (136) + `NBTApps` (137) each with nested binary,
symlink, FIFO and hardlink, plus a marked old `MBoost`.
Preflight: 11 apps, 0 conflicts, `not_touch=[NBTApps,
NbtAad]`. Install `verified:true, signed:false`, journal
added = the 11 MDeck folders only, replaced = `[MBoost]`,
gateway stamped `169.254.199.1` in pinned folders,
HealthOwlFS keeps `auto`. **Both foreign trees
byte-identical (content, symlink target, FIFO, hardlink
inode) after preflight, install and rollback.** Neither
bundle contains an NBT-AAD/NBTApps/diagbridge entry;
wording everywhere current is detection-only (never
installs/updates/removes/renumbers/manages, no second
Android Auto path, no HUD/cluster sender, HSFZ-only).
Fail-closed conflicts verified: foreign folder claiming
260 (manifest or DescFile `.xml`), foreign `diagbridge`
(incl. symlink-to-directory), unmarked squatter on a
selected name, case-colliding `mboost`, public gateway
`8.8.8.8`, HU path `/var/opt/hmi/…`, backup inside
Plugins — all refuse before any write.

## Journal / rollback — verified, one Low

- User file added to `MBoost` + symlink planted in
  `MShift` after install: rollback dry-run quarantines
  exactly those two, rollback restores old `MBoost`
  byte-for-byte, journal invalidated to `.done.json`,
  second rollback refuses (no active journal).
- Journal tamper (checksum recomputed where present):
  zeroed `bundle_sha256`, `added` naming `NbtAad`,
  `added` traversal, int gateway, unsigned journal
  carrying `release_counter`, removed checksum (current
  version), unknown key — **all refuse, foreign trees
  intact**. Deleted replaced-backup with non-original
  Plugins folder refuses rather than deleting.
  `verified:false` crash state still loads (by design).
  Fabricated `signed:true`+key_id+counter is accepted —
  the stated trusted-backup residual (checksum is
  integrity, not authentication; a journal's `signed`
  field is not proof). Unchanged from Phase 12 R-A3.

- **A13-A1 Low — cross-filesystem move of a replaced
  folder containing a FIFO/special file crashes
  uncleanly and can strand rollback (host-fixable).**
  `_move` is bare `shutil.move`. Forcing EXDEV on a
  directory containing symlinks+FIFO: symlinks are
  preserved, but the FIFO raises uncaught `shutil.Error`
  mid-copy, leaving a **partial destination** and the
  source intact. In `install()` that path is the
  replaced-folder move to backup, after the
  `verified:false` journal is written: the result is a
  traceback (not a clean refusal), a partial
  `backup/<Folder>`, and a subsequent rollback refuses
  on backup hash mismatch — manual cleanup required.
  Rollback's quarantine path already pre-checks special
  files cross-device and refuses cleanly; install's
  replaced move and rollback's restore move do not.
  Same-filesystem moves (the rehearsed case) are fine,
  and foreign folders are never moved, so impact is a
  replaced MDeck-named folder with special files plus a
  backup on another filesystem (e.g. USB). Fix direction:
  preflight-refuse special files in replaced folders
  when Plugins/backup devices differ (mirroring the
  quarantine check), and/or catch `shutil.Error` in
  `_move`, remove the partial destination, and refuse
  cleanly with the journal state named.

## Signing readiness — mechanism proven, ceremony not ready

Throwaway-key rehearsal in `/tmp` (deleted after):
keygen in-tree refuses, seed written 0600, 0644 seed
refuses to sign; sign slim at counter 1 OK; **counter
reuse for full refuses**; signing superseded 9.3.7
refuses; signing a real bundle without `--counter-state`
refuses; verify pinned (pin file and grouped fingerprint)
OK; verify with no envelope reports UNSIGNED exit 3;
installer preflight with pinned fingerprint records
`signed:true`; unpinned signature on a destructive run
refuses; wrong fingerprint refuses. Dormant paths
exercised by monkeypatching the pin slot: with
`PINNED_PUBKEYS_HEX` filled, unsigned destructive runs
refuse, unsigned dry-run still reports honestly, signed
without CLI pin verifies against the embedded pin, and a
revoked key_id refuses even a valid signature. Ed25519
verify refuses `S ≥ L`, non-canonical y and small-order
points (code-read). `PINNED_PUBKEYS_HEX` and
`REVOKED_KEY_IDS` are empty in the canonical installer;
bundles are UNSIGNED and say so. Counter policy:
unsigned after a signed counter-state refuses;
`--min-release-counter` refuses unsigned.

- **A13-A2 Low (blocking for ceremony, not for current
  bundles) — slim/full counter allocation undecided.**
  Independently reproduced: one key + one counter-state
  cannot sign slim and full at the same counter, and
  distinct counters make the lower-counter sibling a
  downgrade to an installer that recorded the higher.
  `docs/phase13-signing-ceremony.md` C02 already flags
  this as blocking; I confirm it from the installer
  side. Decide allocation (or change envelope semantics)
  **before** any real key exists. Host/the maintainer decision, no
  car/SDP dependency. Seed storage is likewise honestly
  unencrypted-by-design (0600 file; encryption is the
  storage layer) — ceremony checklist material, not a
  code defect.
- **A13-A3 Low — signing-path wording/noise.**
  (a) `docs/phase13-signing-ceremony.md` says authenticity
  is "the out-of-band `.zip.sha256` sidecar" — the sidecar
  beside the zip is explicitly **not** out-of-band
  everywhere else (INSTALL.md, user guide, SUPERSEDED.txt
  all state it correctly); fix the phrase before it is
  quoted at a ceremony. (b) `mdeck_sign.py`
  `validate_real_bundle` calls installer
  `load_bundle(require_external=False)`, which still
  auto-reads a sibling sidecar: signing/verifying prints
  the sidecar auto-trust WARNING, and a stale/wrong
  sidecar beside the bundle **blocks signing** (probed:
  zeroed sidecar → `bundle sha256 mismatch` refusal)
  even though the signer hashes the bundle itself and
  the envelope binds that hash. Fail-closed, so safe
  direction, but confusing at a ceremony; pass the
  signer's own computed hash as `expected_sha256` or
  suppress sidecar discovery on this path. Host-fixable.

`docs/signed-updates.md` remains a Phase 9 design record
(format-3 manifest, connector 273); the implemented
detached-envelope scheme is in `framework/signing/
README.md` and matches the code. 273 Updates is still
absent (0/1) and needs the SDP build — car/SDP-gated,
not a signing-code gap.

## Count claims — verified arithmetically, suites not re-run clean

- Bundle/installer suite: test-method counts per file are
  exactly the claimed breakdown 16+19+20+9+19+16+15+13+10
  = **137**. I could not get a clean 137/137 re-run this
  audit: the tree moved mid-run (builder SyntaxError,
  then installer/builder changed), so a re-run now tests
  non-canonical code. The 137/137 pass stands on the
  Phase 12 integration record against the canonical tree.
- `framework/ci.sh` **750** + 137 = **887** arithmetic is
  correct for Phase 12; framework test methods now count
  762 (Phase 13 additions, e.g. `test_phase13_flm01_
  native.py`), so 750 is already historical. Integration
  must re-run both suites on a quiescent tree and restate
  counts; do not carry 887 forward.
- Candidate **11/11** (260–270 in both bundles),
  car-proven **0/11**, MDeck-native QNX **0/15**, overall
  **60–70%** — all consistent with the artefacts; nothing
  in this audit raises the band (no car proof added).

## Host-fixable vs car/SDP

- Host-fixable now: A13-A1 (move preflight/cleanup),
  A13-A3 (wording + sidecar-on-signing-path), integration
  version-bump/rebuild/re-count after Phase 13 edits.
- the maintainer decision: A13-A2 counter allocation + ceremony go,
  seed storage/backup, parked install session.
- Car/SDP-gated (unchanged): car-proven 0/11,
  HealthOwlFS W20204I load, native QNX 0/15, connector
  273 signed Updates, MStrobe gates compiled in.

## Bottom line

9.3.9-rc1 slim/full are byte-exact, honestly UNSIGNED,
exact-version gated, traversal/journal/foreign hardened,
and preserve NBT-AAD/NBTApps byte-identical detection-
only. No Critical/High/Medium, no blocker for the
canonical bundles as they stand. Fix A13-A1/A3 host-side,
decide A13-A2 before any key ceremony, and treat the
mid-audit on-disk installer/builder changes as unshipped
until a version bump + rebuild + quiescent re-count.
