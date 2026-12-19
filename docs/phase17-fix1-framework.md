# MDeck Phase 17 FIX1 — framework/installer

2026-12-14, PC only. Canonical stays **9.3.13-rc1**
(slim 8,904,574 B `5e355786…a48`, full 18,680,503 B
`2fd7935d…df8`, re-measured after this fix; dist not
rebuilt, no version bump — coordinator integration bumps
and rebuilds, never reusing 9.3.13-rc1 for changed
installer/INSTALL bytes). Prepared Phase 17 licence
installer changes were already in the tree and are
preserved (`phase17_licence` marker/pins,
`PHASE17_DEFAULT=False`). `framework/installer-exe/`,
`design/` and native UI/logic untouched. Car-proven
**0/11**, MDeck-native QNX **0/15**, overall **60–70%**,
connector 273 absent — unchanged. Bundles remain
UNSIGNED; authenticity is the out-of-band sha256 only.
NBT-AAD/NBTApps remain foreign, detection-only: never
installed, updated, removed, renumbered or managed;
foreign trees stay byte-identical through install and
rollback (re-proven in the new tests). Scope: audit A
host-fixable A17A-01/02 (Low) + A17A-03/04/05 (Info) +
RA16 residuals where feasible without a design change
(`docs/phase17-audit-A-installer.md`,
`docs/phase17-team1-framework.md`).

## A17A-01 (Low) — free-space preflight — FIXED, bundle-affecting

`framework/installable-routes/installer.py`:
`_tree_bytes` (bounded lstat walk, logical regular-file
sizes, symlinks never followed, hardlinks count per link,
sparse counts logical size), `_cross_device_bytes`
(only devices-differ moves copy; same-device renames need
no copy space; unknown device counts as cross),
`_journal_estimate_bytes`, `_require_free_space`
(refusal names need/free/detail, nothing written).

- Install preflight (dry-run == install): Plugins needs
  payload + 1 MiB margin; backup needs payload (a later
  rollback quarantine of modified payload is
  payload-sized) + cross-device replaced-tree copy +
  journal estimate + margin. The audit repro shape
  (30 MB replaced tree, free = payload + margin + 1)
  now refuses in preflight instead of failing mid-move
  after the journal. Same-device replaced renames are
  not counted. Plan exposes `replaced_bytes`,
  `replaced_cross_device_bytes`,
  `journal_estimate_bytes`, `free_space_need`.
- Rollback (dry-run == real, before anything is
  deleted/quarantined): backup needs cross-device
  quarantine copy + margin; Plugins needs cross-device
  replaced-restore copy + margin. Dry-run result reports
  `quarantine_cross_device_bytes`,
  `restore_cross_device_bytes`, `free_space_need`.
- Residual, stated: estimates are logical sizes, not
  filesystem block allocation/compression; the 1 MiB
  margin + journal estimate cover metadata, and the
  failure direction remains safe (journal kept, partial
  destination removed, rollback/retry) if a filesystem
  fills anyway.

## A17A-02 (Low) — manual SSH install process — FIXED, bundle-affecting

`build_bundle.install_md` (all variants) +
`docs/user-guide.md` mirror; builder `verify()` phrase
gate on the Phase 17 candidate (`phase17_licence`
marker) so canonical 9.3.13 verify stays exactly the
stale-installer list until integration rebuilds, and a
rebuilt candidate cannot silently regress the wording
(old empty-dir/exec-list phrases also refuse there).

- Exec bits: step 5/6 and rollback now
  `*-qnx/fsrender/*.sh/*.so` (chmod 755 programs and
  `.so`, 644 data, 755 folders), matching the PC
  installer; the old list omitting `*.so` is gone.
- Inventory: dry-run must use a copy of the **actual**
  car `Plugins/`; an empty dir is a first-ever synthetic
  rehearsal only, labelled as such, clears nothing, and
  the installer now warns an empty Plugins dir saw no
  foreign inventory (NBT-AAD/NBTApps included). Car
  inventory differing from the dry-run copy = stop and
  re-run; unknown folder/connector = stop; foreign
  folders never deleted, NBT-AAD detection-only.
- Staging: copy into a staging folder outside
  `Plugins/` on the same filesystem
  (`/var/opt/hmi/data/ID5/mdeck-staging/<Folder>/`),
  verify hashes/modes, `sync`, rename-publish each
  folder into `Plugins/`, `sync` again; never copy
  directly into live `Plugins/` (interrupted copy leaves
  partial staging, never a partial autoStart folder).
  Stated honestly: rename publish is per folder, not
  atomic for the set; restart only after all renamed +
  read back. One operator, no concurrent SSH copy, no
  restart mid-copy (manual lock discipline; no HU lock
  mechanism is claimed).
- Host key: verify SSH host-key fingerprint against a
  previously recorded trusted parked-session fingerprint
  before typing; changed/unexpected = STOP, never accept
  blindly. No fingerprint is in the bundle (car-
  specific); first-use recording is stated as not
  authenticity proof.
- Backup: record a sha256 reference list of originals
  **before** copying (the reference hash set, kept with
  the backup), verify backup copies against it; rollback
  restore verifies against the same list, via staging +
  rename, exec bits, `sync`.
- SSH-already-unlocked / does-not-open-SSH / no-Enavevo
  wording unchanged and still phrase-gated.

## A17A-03 (Info) — connector forms; folder collisions — FIXED, bundle-affecting

- `connector_ids` also claims whitespace-split id digits
  (`<id>2 66</id>`, `<id>26\n6</id>`, tab, `+2 66` →
  266 beside the leading token), attribute forms
  (`<pluginAppConnector id="266">`, `<connector
  id="266"/>`, unquoted too) and connector elements
  (`<connector>266</connector>`, namespaced, whitespace-
  split). Scoped to connector-bearing tags; plain/
  negative/no-number forms unchanged (no new false
  claims on shipped manifests — bundle suite load
  checks prove payload ids still exactly match rows).
- Folder collision check (`_folder_collision_key`):
  case variants plus trailing dot/space (`MTools `,
  `MTools.`) and fullwidth (`ＭTools`) now conflict with
  a selected folder — Windows-transit collisions,
  fail-closed, resolved by manual inventory. Distinct
  on Linux/QNX, stated in the conflict text.

## A17A-04 (Info) — authenticity labels — FIXED, bundle-affecting

- `load_manifest` records `_sha256_source`
  (`expected`/`file`/`sidecar`/None) via
  `_verify_external_sha_source` (public
  `verify_external_sha` unchanged).
- Dry-run HASHES line labels the source exactly
  (`--expected-sha256, out-of-band` / `--sha256-file` /
  `sibling .zip.sha256 sidecar, auto-trusted, NOT
  out-of-band`); the old blanket `(external)` is gone.
  NEXT on sidecar auto-trust (without
  `--confirm-sidecar-sha256`) says the same command
  destructively would REFUSE and names the fix, instead
  of implying it would rehearse.
- Builder `verify()` docstring now states it self-hashes
  the given bundle: `[]` proves structure/labels only,
  never payload identity; pair with the out-of-band
  sha256. (No behaviour change; the mutant-bundle
  refusal under the canonical pinned hash was already
  correct.)

## A17A-05 (Info) — install write-failure shape — FIXED, bundle-affecting

`install()` wraps `_install()`: an `OSError` mid-install
(injected `os.replace`, disk full, permission) refuses
as `REFUSED: install write failed (…); install journal
(verified:false) kept in backup … for rollback; Plugins
may hold a partial selected folder (completed files
only, atomic per file)` — verified state read back from
the journal on disk — instead of a raw traceback. Before
any journal exists it says so and that no replaced
folder has moved. Rollback after the injected failure
succeeds and foreign NBT-AAD stays byte-identical
(tested).

## RA16 residuals

- RA16A-01 (Info, pin-slot parser): Team 1 already
  fixed the audited called-body/dynamic/mutable forms;
  the one disclosed residual was computed-name getattr
  aliasing (`getattr(m, 'set' + 'attr')` in a called
  body). Closed here without a design change: the real
  installer no longer contains `getattr` at all
  (`_optional_os_flags` explicit `os.O_NONBLOCK`/
  `O_NOFOLLOW` access), so `mdeck_sign.py` now refuses
  `getattr`/`attrgetter` names, `operator` imports and
  `__getattribute__`/`attrgetter` attributes in **every**
  scope. Real installer still parses `((), frozenset())`.
  Remaining static-parser limit, stated in the docstring:
  `__class__` chains (the installer legitimately uses
  `exc.__class__.__name__`); full closure still needs
  subprocess-import slot reading or beside-tool vs
  bundle-embedded hash comparison — a signing-tool design
  change for the coordinator/the maintainer, not done here.
  Defence-in-depth only; install fails closed either way.
  One Team 1 allow-form changed: function-body
  `getattr(os, flag)` now refuses (test updated, marked).
- RA16A-02 (Info, nested-zip local headers/version
  crash): already fixed by Team 1 (local-header tiling,
  entry-data CRC/size, file-type census, unreadable
  archives report not raise); re-verified present via
  the bundle suite (`test_phase17_framework.py`).
- RA16A-03: closed before Team 1; count exact below.

## Tests (exact)

New regression tests (9):

- `framework/installable-routes/test_phase17_fix1.py` —
  **8 tests**: A17A-01 cross-device replaced counts
  (audit repro shape refuses, nothing written), same-
  device rename not counted (exact need passes),
  rollback quarantine + restore copies funded/unfunded
  + real rollback preserving NBT-AAD/quarantine/restore;
  A17A-03 connector forms + folder collisions + empty-
  Plugins warning; A17A-04 HASHES/NEXT source labels
  (sidecar vs expected, CLI); A17A-05 injected
  `os.replace` failure shape + journal state + rollback;
  A17A-02 INSTALL wording slim/full × phase17 on/off +
  canonical verify exactly stale + version pins.
- `test_phase12_framework.py` — 1 expectation updated
  (A17A-03: `<connector>260</connector>` is now a holder
  claim, not a "no parseable id" problem; count unchanged).
- `framework/signing/test_phase17_signing.py` — **+1
  test** (computed-getattr/attrgetter/`__getattribute__`
  forms refuse; 1 allow-form updated to refuse, above).

Suites run on the final tree:

- Bundle/installer (`framework/installable-routes/`,
  discover): **224 ran, OK** (212 at Team 1 doc
  time + 8 FIX1 + 4 concurrent Phase 17 FIX2 licence
  tests present in the tree at run time).
- Signing (`framework/signing/`, discover): **45 ran,
  OK** (44 + 1 FIX1).
- `framework/ci.sh` untouched paths (mdeck/tests/native;
  this fix is installer/builder/signing/docs only) — not
  re-run; coordinator integration owns the combined
  count (ci 878 at Phase 17 audit).
- `py_compile` clean on touched Python files.
- Canonical dist re-measured unchanged (hashes above);
  builder `verify()` on both canonical bundles is
  exactly `['bundled installer.py != current
  installer.py (stale bundle)']` — expected until
  integration bumps + rebuilds.

## For coordinator integration

1. Bump version (never reuse 9.3.13-rc1), flip
   `PHASE17_DEFAULT` per the licence integration, rebuild
   slim+full, revert stale-verify assertions to `[]`
   (the A17A-02 INSTALL phrase gate then applies to the
   rebuilt candidate), update README/CHANGELOG counts
   (bundle 224, signing 45).
2. Installer-exe scope is separate and untouched here;
   it embeds the canonical slim bundle and needs its own
   rebuild/notice fix there (RB17-01).
3. Gated residuals unchanged: A13-A2 signing counter
   allocation/ceremony/seed storage (the maintainer decision),
   parked install session (slim first, actual-Plugins
   dry-run + staging procedure above), hero
   likeness/inclusion, tune vendor, AirPlay GPL in/out,
   extras/launcher set, RoadJet name, public export
   push. Car-proven 0/11, native QNX 0/15, overall
   60–70% — not raised. Slim stays conditional, not
   clean; full personal-only; both UNSIGNED.
