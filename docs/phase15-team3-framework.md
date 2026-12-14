# Phase 15 Team 3 — framework / installer / licence / export

Date: 2026-12-14. PC only. Scope: `framework/installable-routes`,
`~/workspace/mdeck-github-export/prepare.py`, this doc.
Not touched/read: `framework/installer-exe`, `design/`,
`framework/mdeck/native/signing/release` (Team 1). No car work,
no push, no contacting authors, no purchases. No canonical dist
rebuild and no version bump: coordinator integration bumps if
bytes change (they do — see below).

## Canonical state (unchanged)

- 9.3.11-rc1 slim conditional (connectors 260–270, not clean),
  8,871,416 B, 120 entries, sha256
  `039d6d42552b1643d4ec1c0a8dd9f88c8407e5e89dacef22710e953b8a072891`.
- 9.3.11-rc1 full personal-only (do not redistribute),
  18,646,956 B, 215 entries, sha256
  `0a9b1e3ea08d67a8a0f91daeab687085295d3e121efe66360a896541d53d9a9b`.
- Bundles UNSIGNED. Car-proven 0/11, MDeck-native QNX 0/15.
- Dist files untouched (hashes re-verified after all work).
  Builder `verify()` on canonical dist now reports exactly the
  PHASE15-PREPARED stale list: bundled installer stale + the
  three CD14-01 INSTALL phrase problems. That is expected until
  coordinator bump/rebuild; tests assert that exact list.

## Prepared-state design

Security fixes (A15-01..06) and CD14-01 INSTALL wording are
unconditional in source. B15-01 image packs and B15-03
attribution changes are prepared behind a flag/marker, following
the Phase 13/14 pattern, because unconditional attribution-pin
changes would make the new installer refuse canonical
9.3.11-rc1 before the coordinator bump:

- Builder `PHASE15_DEFAULT = False`, CLI `--phase15-cal-images`.
- Manifest marker `phase15_cal_images: true`; absent = canonical
  pins unchanged; present but not exactly `True` refuses.
- Marker is chain-hash-covered only when present/True, so the
  canonical chain hash is unchanged.
- Coordinator integration flips the default (or drops
  flag/marker), bumps the version, rebuilds/repins. Candidate
  builds below reuse the 9.3.11-rc1 filename in `/tmp` only;
  they are not canonical and must never be installed as such.

## CD14-01 — SSH explicitness (constraints.md)

Generated `INSTALL.md` step 1 now states the
SSH-already-unlocked assumption explicitly: MDeck does not open
SSH, there is no Enavevo exploit for opening SSH without the L4
key (Sq00ky issue #86), enable temporary SSH only via existing
legitimate unlock tooling, and if SSH cannot already be enabled
that way, STOP — no workaround. Builder `verify()` phrase-gates
`SSH-already-unlocked`, `does not open SSH`, `no Enavevo`
unconditionally, so it cannot regress silently. NBTApps/NBT-AAD
remains detection-only, never touched.

## Audit A fixes

- **A15-01 (Medium):** foreign-manifest connector-id scan no
  longer skips huge leading-zero ids. Leading zeros/`+` are
  normalised, significant digits capped, huge numeric claims
  record a sentinel instead of vanishing (same for hex). A
  5000-zero `266` beside a parseable id now claims/conflicts.
- **A15-02 (Low):** traceback classes closed — huge decimal/hex
  XML entities, huge gateway octets (including journal gateway),
  non-UTF8 symlink targets in replaced trees
  (`os.fsencode(os.readlink(...))`), huge bundle-version
  components, huge `applicationWeight`. All refuse cleanly.
- **A15-03 (Low):** dry-run validates exactly what install
  validates: `--plugins`/`--backup` nearest-existing-ancestor
  must be a writable directory, and replaced trees are hashed in
  preflight (size/entry caps enforced there); `install()` reuses
  `p["replaced_hashes"]` instead of hashing after claiming a
  counter.
- **A15-04 (Low):** zip differentials refused — EOCD
  `n_disk == n_total == len(infos)`, per-entry `volume == 0`,
  `create_system == 3`, `internal_attr == 0`, external-attr low
  byte 0. Canonical bundles already satisfy all of these.
  **Signing mirror not done:** the mirror file is outside
  `installable-routes` (Team 1 scope); Team 1 must apply the
  same strictness to the signing verifier. AB14-01 sign-tool
  labelling also untouched (out of this task's scope).
- **A15-05 (Low):** builder validates variant/groups in
  `build()` before reading inputs or writing (slim iff groups
  `("apps",)`, full iff all groups, custom refused for the real
  bundle name). `main()` builds to a temp directory, verifies,
  and publishes zip+sidecar only on a clean verify; a failed
  verify deletes the temp build and leaves any existing
  canonical bundle byte-identical — never a failed-verify zip
  under the canonical name.
- **A15-06 / A14-A7 (Info):** `_history_counters` refuses past
  100 `.done` journals instead of silently truncating;
  rollback accepting newer/synthetic-named bundles is documented
  as intentional recovery behaviour (journal identity/allowlists
  still bind deletion). Nested `*.xml` DescFiles at any depth are
  holder-scanned fail-closed, and builder `verify()` audits
  nested zips (traversal/absolute/backslash/duplicate/
  comment/extra/flags, world-writable/setuid modes), with one
  disclosed exemption: the personal-only AirPlay source archive's
  30 known `0666` entries, never extracted by the installer.

## B15-01 — source-generated CalgonDD image packs (subset)

Implemented for the defensible subset only: **MService,
SaveDiag, MTemps, MLaunch, MTools**. Deferred: MBoost (needs
entry-set pruning), MShift (missing owner preview + font path),
MStrobe (generator crash, ungenerated base entries). All 25
carved ELF remain carved. Slim carved census 33 → 28 prepared;
full 60 → 55. Slim stays conditional, not clean (carved ELF,
4 iDriveDeck packages-inference files, trademark residuals).

- Generator: `framework/installable-routes/assets/generate_phase15_cal_images.py`
  — sets `ID6_PUBLIC=1` before upstream imports, refuses if
  `source/native/private/` exists at all (private-first-input
  refusal), refuses without Liberation Sans (no silent fallback),
  imports pinned-clone tools (`e1c34a20`) without writing into
  the clone, deterministic zip output (two runs byte-identical).
- Font disclosure: Liberation Sans (OFL-1.1) substituted for
  unshipped Arial/Arial Black; glyph pixels differ; packs are
  never byte-identical to carved. Disclosed in folder notices,
  NOTICE.txt, INSTALL.md and per-file manifest notes.
- Assets (`assets/phase15/`, all input-pinned; pins 142 → 166):
  - `MLaunch_ALL_Images.zip` 774,069 B, 130 entries,
    `80a6318d4aa662b40724800e9deb298a36889957a327f6a2ddbb016897ce9a97`
  - `MService_ALL_Images.zip` 132,024 B, 3 entries,
    `dc189104750cfec7c5cb4c8d2a3593d99decfdd7688d39e3e752e1c2d0116c87`
  - `MTemps_ALL_Images.zip` 918,468 B, 94 entries,
    `0f08c4ef61bf077a2b0a200304b7449bf4087feb0343531f17444be73966c1e9`
  - `MTools_ALL_Images.zip` 129,977 B, 3 entries,
    `d04c7c30a81caa964c0a5d7b3ceab6d4d643e4d30ac9948051805c6779d36f1a`
  - `SaveDiag_ALL_Images.zip` 132,837 B, 3 entries,
    `4ffc0f3f93e91767e49f518284b70458258340f28c9b18b56ac6bff2f7fc3f30`
- Census vs canonical shipped packs: entry sets and PNG dims
  identical for all five. Byte/pixel identity: MService 1/3,
  SaveDiag 1/3, MTemps 4/94 byte (23/94 pixel), MLaunch 6/130,
  MTools 0/3 byte (1/3 pixel) — consistent with Audit B.
  55998/59000 differences are largely builder-replaced
  header/preview art in the shipped bundle.
- Visual QA: contact sheet of generated vs shipped samples
  (MTemps, MLaunch, SaveDiag, MService headers) reviewed;
  layout/labels/glyphs match, Liberation substitution subtle.
  Coordinator should still eyeball the phase15 packs at
  integration.
- Relabelled `cal-source-generated` in manifest attribution
  (builder + installer pins mirrored), folder notices and
  NOTICE updated on the phase15 path only.

## B15-03 — attribution (phase15-gated, bump-safe)

- App rows gain exact `source_counts` census (installer derives
  and compares; refused without the marker).
- Full manifest: every file carries the personal-only bundle
  note (was licences only, 125/213 rows note-less; phase15 full
  is 213/213).
- `mdeck-generated` upstream_path names the generating function
  per row (e.g. `build_bundle.py app_notice()`).
- No redistribution label changes.

## B15-02 — export prepare.py

- `EXCLUDED_DOCS` now names `docs/phase15-audit-B-licence.md`
  (plus B-only re-audit names) — a naive reprepare would
  previously have published the gated B audit. A/C/D audits and
  AB re-audits remain included per the established pattern
  (Phase 11/12 AB re-audits are in the export); any future
  Phase 15 B/AB re-audit naming should be re-checked before
  reprepare.
- EXPORT.md audit hit counts are labelled "(excl. EXPORT.md
  itself)".
- THIRD-PARTY CalgonDD pin wording softened: clone commit
  `e1c34a20`; exe v1.8.9 asserted, carved files not claimed
  built from that commit.
- Prepare logic tested in a `/tmp` copy with `OUT` redirected:
  288 files, B audit excluded, A/C/D + constraints present,
  user-guide SSH paragraph present, canonical pins still
  9.3.11-rc1. **Final export not reprepared and not pushed** —
  coordinator does that after integration, the maintainer-gated.

## Candidate builds (/tmp only, verify clean)

- Default slim: 8,875,159 B, 120 entries,
  `f7c152471bba6e1028d47cc45f9a7f3e6993a3d9351d0d6d0c1040c7f785da80`
- Default full: 18,650,696 B, 215 entries,
  `8077c8e4a1dd61f1326579c4f910215ad06228c1fc6beaa11246623c11ff3997`
- Phase15 slim: 8,874,232 B, 120 entries,
  `7b9f3f3fb5b20bdc0c95375c3beaa7d197c55ed7b3ca4787450b97ae510bc654`
  (carved 28, cal-source-generated 5, inference 4, conditional)
- Phase15 full: 18,650,149 B, 215 entries,
  `7cf010a38b1a4168e523cb9c6ea72f8c0c22b964723037edb8b908283508d24a`
  (carved 55, cal-source-generated 5, notes 213/213,
  personal-only)
- All four `verify_problems: []`. Phase15 slim rebuild under a
  different `PYTHONHASHSEED` byte-identical. Synthetic
  install/rollback rehearsal with foreign `NbtAad`/`NBTApps`
  folders: foreign trees untouched, replaced marked folder with
  non-UTF8 symlink target restored byte-identically.

## Tests

Bundle/installer suite: **178 tests OK** (164 baseline + 14 new
`test_phase15_framework.py`), run with `TMPDIR` on disk
(`/tmp` tmpfs is 512M and fills during the suite — first run
failed 4 tests with ENOSPC, unrelated to code). Existing
dist-verify assertions updated to the exact PHASE15-PREPARED
stale list; input-pin count 142 → 166. Signing/porter/framework
CI counts are coordinator/other-team scope (canonical claim
1011 + 14 new here).

## Coordinator integration checklist

1. Visual-QA the five phase15 packs (contact sheet method in
   Audit B) before flipping.
2. Bump builder `VERSION` + installer `MIN_BUNDLE_VERSION`
   together; never reuse 9.3.11-rc1. Signing
   `MIN_SIGNABLE_VERSION`/ceremony/design pins are other teams.
3. Flip `PHASE15_DEFAULT=True` or drop flag/marker so only
   phase15 pins accept.
4. Rebuild slim/full dist + sidecars, verify 0 problems,
   byte-identical rebuild, synthetic install/rollback with
   foreign NBT-AAD/NBTApps preservation.
5. Revert PHASE15-PREPARED dist-verify assertions to `[]`;
   update SUPERSEDED/README/CHANGELOG/user-guide/design
   bundle-truth pins.
6. Signing mirror: A15-04 zip strictness (+ AB14-01) — Team 1.
7. Export reprepare + full-tree re-audit after bump; push
   the maintainer-gated. Installer-exe rebuild is separate scope.

## Residuals

UNSIGNED (signing key/counter are the maintainer decisions); slim
conditional (25 carved ELF, MBoost/MShift/MStrobe carved packs,
4 inference files, trademark residuals); full personal-only
(MCodes/tune/AirPlay GPL mismatch); connector allocation,
HealthOwlFS on W20204I, 273 Updates design-only, MStrobe gates,
hero/AirPlay/tune/extras/launcher/RoadJet decisions unchanged.
Car-proven 0/11, native QNX 0/15.
