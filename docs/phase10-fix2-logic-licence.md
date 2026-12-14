# MDeck Phase 10 FIX2 — logic + licence residuals (audits D/B re-audit)

PC/mock + builder assets only. Nothing sent to a car, **bundle NOT
rebuilt here** (installer fix team rebuilds; dist 9.3.0-rc1 is now
stale against the assets/builder below and must not be reused with
new content — version bump + new hashes on rebuild).

## D — logic residuals fixed (host-side)

Canonical bytes remain `framework/mdeck/workers.py` +
`framework/native/src/mdeck_workers.c`; adapters delegate.

- **Adapter parity (D-H1):** new canonical constructors
  `workers.strobe_held_action/strobe_handback_action/
  strobe_timed_action/flm_frame_action/flm_stop_action/
  session_action` and `xdrive_read_action/xdrive_write_action`.
  `f90logic.StrobeGate` (held/timed/FLM/session/hand-back/STOP/
  off-fallback) and `writeops.XDrive` (READ/WRITE derived from
  workers, no local byte table) build through them.
  `tests/test_phase10_fix2_logic.py` binds strobe frames
  (held/FLM both sides/timed/sessions/STOP set), xDrive
  read/write/cached-verify/restore, and the f90 clear adapter
  sequence byte-for-byte vs workers. `docs/payload-map.md`
  counts/citations refreshed by superseding note (935 vectors,
  41 simulate checks).
- **Re-read NRC unresolved (D-H3):** workers + native
  `ClearFlow.reply/mw_clear_reply` in re-read state: only code 0
  completes; NRC-class 1/2/3, no-answer 4 and any other value are
  failed re-reads (bounded retries → unresolved state 8,
  `retry_reread()` recovery, session restore only on done).
  Vectors added for both DMEs incl. extended-session path.
- **strobe_step confirm/session (D-M2):**
  `workers.strobe_step(..., confirm=None, session_mask=0)` and
  `mw_strobe_step(..., confirm, session_mask, plan)` require
  strict confirm (True/int 1) and `session_mask` covering the
  step mask (the mask opened via `strobe_sessions` first);
  fail-closed defaults. Vectors + C harness updated (8 args).
- **strobe_stop incomplete mask (D-M4):** `workers.strobe_stop`
  and `mw_strobe_stop` are aliases of stop-all; the mask argument
  is ignored, so an incomplete/stale mask cannot strand outputs.
- **OFF paths ungated direct (D-M4):** f90 `beam(...,False)`
  (per-side + both, incl. dipped end), `timed_function(fn,1)`,
  `hold_output(out,0)` (mapped/dipped/unmapped; emits per-output
  hand-back, never tracked as held) and `flm_whole_side(pwm=0)`
  emit hand-back with no running state, gate witness or session.
  Virtual 0x0D/0x0E and bulk 0xFE still refused both directions;
  every ON path stays confirm/gate/session-checked.

Remaining D (not host-fixable, unchanged): DA2E/speed/ignition/
engine witness capture on the car, CBS version/twin-DME 0x13
evidence, FLM01 channel map, S63 flap variant + DSC_G11 on-car
proof. All mock-tested only.

## B — licence residuals fixed (builder + assets)

- **Slim label conditional, not clean:** builder comments/
  docstring, generated `licenses/NOTICE.txt` + `INSTALL.md`,
  manifest `redistribution` ("conditional: notice-preserved
  (B-3 packages inference + trademark/provenance residuals
  noted; not clean)"), README/installable README/user-guide/
  delivery-summary/phase10-fix-framework labels. `verify()`
  refuses a slim NOTICE claiming clean/no-logos.
- **M-stripes replaced + residual disclosed:** menu previews
  (59000.png ×11) and `mtools-picture.png` regenerated with a
  monochrome-blue MDeck mark (no light-blue/dark-blue/red M
  parallelograms; generator `design/src/payload_resources.py`,
  design manifest hashes updated). Header 55998.png now replaced
  for every M-mark folder — MBoost, MLaunch, MService, MShift,
  MStrobe, MTemps, MTools, MCodes (new text-only assets,
  generator `assets/generate_headers.py`) plus existing tune
  BM3/MGFlasher/MHDLive; SaveDiag/Airplay headers were already
  text-only. Remaining trademark artwork (app names, MStrobe
  M5 Competition picture, upstream screen-pack/image art beyond
  replaced preview/header) is disclosed in NOTICE + every
  per-folder notice. This does not cure B-1/B-2/B-3 for
  redistribution: full stays personal-only, slim conditional.
- **Per-folder full licence text (B-5):** `MDECK-NOTICE.txt`
  now embeds the full relevant texts (CalgonDD MIT ×2 / Owl MIT
  + third-party notices + Barlow OFL for HealthOwlFS /
  iDriveDeck MIT + idrive7-apps for XDriveControl / BM3-MGFlasher
  notice for tune / GPL-3 for Airplay) plus MDeck MIT, upstream
  repo+commit, trademark and personal-only lines. `verify()`
  requires the permission text in every folder notice.
- **MIT-MDeck standard text (B-4):** full standard MIT
  (conditions + warranty/liability paragraphs) with a scope note;
  `verify()` checks the standard phrases.
- **Per-file attribution (B-4):** every manifest file entry now
  carries `source`, `licence`, `redistribution`,
  `upstream_path`, `upstream_commit`, `modified` (+`note` where
  relevant). Clone-sourced files pin upstream path + commit
  (CalgonDD `e1c34a20…`, iDriveDeck `9c947a55…`, OwlDrive
  `13c2ecd0…`, verified 2026-12-14); carved CalgonDD payloads
  pin the exe path/sha with `upstream_commit: null` (exe asserted
  v1.8.9, clone-HEAD build not claimed); generated files
  (gateway placeholder, badge, screen.txt, units.prefs,
  MDECK-NOTICE, NOTICE, INSTALL, MIT-MDeck, mtools-picture) are
  labelled `mdeck-generated`, never by app source; config-edited
  manifest/DescFile and preview/header-modified image zips are
  flagged in `modified`. Licence files carry their own upstream
  paths (incl. `packages/xdrive.zip!…` and AirPlay inputs);
  `licenses-airplay/*` redistribution is personal-only.
  Manifest provenance gains the upstream repo/version/commit map.
  `verify()` requires upstream attribution on every file.

Remaining B (not curable by notices, unchanged): B-1 private
DTC titles/tune material (full personal-only), B-2 AirPlay GPL
corresponding-source mismatch, B-3 iDriveDeck packages scope
inference (slim conditional), B-6 carved-blob filename
assignment by builder hash pins / unknown private-build deltas.

## Changed asset files — installer team: rebuild + re-verify

Bundle-content-affecting assets changed since 9.3.0-rc1
(sha256[:12] of new content):

| Asset | sha256[:12] | Effect on rebuild |
|---|---|---|
| `design/payload-resources/previews/Airplay-59000.png` | f65a4e62d3b9 | 59000.png in Airplay images zip |
| `design/payload-resources/previews/BM3-59000.png` | 3f5669ae77d4 | 59000.png in BM3 images zip |
| `design/payload-resources/previews/MBoost-59000.png` | e28a5120aab1 | 59000.png in MBoost images zip |
| `design/payload-resources/previews/MGFlasher-59000.png` | 3f5669ae77d4 | 59000.png in MGFlasher images zip |
| `design/payload-resources/previews/MLaunch-59000.png` | 77eac2198e3f | 59000.png in MLaunch images zip |
| `design/payload-resources/previews/MService-59000.png` | 3cd4471b2e6 | 59000.png in MService images zip |
| `design/payload-resources/previews/MStrobe-59000.png` | 8c625833f720 | 59000.png in MStrobe images zip |
| `design/payload-resources/previews/MTemps-59000.png` | 5805c6059ce8 | 59000.png in MTemps images zip |
| `design/payload-resources/previews/MTools-59000.png` | 9ab33b6f2f7 | 59000.png in MTools images zip |
| `design/payload-resources/previews/SaveDiag-59000.png` | 368384a67049 | 59000.png in SaveDiag images zip |
| `design/payload-resources/previews/SportDeck-59000.png` | 57ed31cb51b5 | 59000.png in SportDeck images zip |
| `design/payload-resources/mtools-picture.png` | 9bd86eb15636 | extras-usb/mtools-picture.png |
| `design/payload-resources/manifest.json` | e953e4f7915a | design hash pins (builder checks) |
| `design/payload-resources/contact-sheet.png` | 2cc12282de45 | review sheet only, not bundled |
| `framework/installable-routes/assets/MBoost-55998.png` | 893c9bb4e04d | NEW header replacement |
| `framework/installable-routes/assets/MLaunch-55998.png` | 36ead0858c26 | NEW header replacement |
| `framework/installable-routes/assets/MService-55998.png` | cfa4d36dbada | NEW header replacement |
| `framework/installable-routes/assets/MShift-55998.png` | 3b4e8d96d83d | NEW header replacement (RGBA) |
| `framework/installable-routes/assets/MStrobe-55998.png` | 6bbc80cba7bd | NEW header replacement |
| `framework/installable-routes/assets/MTemps-55998.png` | 3571d061c1cb | NEW header replacement |
| `framework/installable-routes/assets/MTools-55998.png` | fa8ddc311080 | NEW header replacement |
| `framework/installable-routes/assets/MCodes-55998.png` | 96f580469aa6 | NEW header replacement |
| `framework/installable-routes/assets/generate_headers.py` | f9e908e83bbc | header generator, not bundled |

Builder-generated bundle content also changes on rebuild (no
asset file): every `MDECK-NOTICE.txt` (full licence texts),
`licenses/MIT-MDeck.txt`, `licenses/NOTICE.txt`, `INSTALL.md`,
`bundle-manifest.json` (per-file upstream attribution +
provenance), and every `*_ALL_Images.zip` listed above.
`framework/installable-routes/build_bundle.py` is the changed
builder; `verify()` now gates notice text, MIT-MDeck standard
text, upstream attribution and slim conditional labelling —
expect the current dist zips to FAIL the new verify() until
rebuilt with a version bump.

## Tests

- New `framework/tests/test_phase10_fix2_logic.py` (11 tests) +
  updated phase9/phase10 call sites; native vectors 935 lines
  (gcc/clang/ASan parity in test_phase9_workers).
- New `framework/installable-routes/test_phase10_fix2_licence.py`
  (9 tests, builder-unit only, no bundle rebuild).
- Targeted: fix2-logic + phase10-logic + phase9-workers +
  f90logic + invariants + phase9-framework = 138 OK;
  fix2-licence + phase10-fix installer = 28 OK;
  `writeops.simulate_all()` 41 checks OK.
- Full framework suite: 613 tests, 9 errors — all in
  Phase10Installer/QA-installable synthetic bundles refused by
  the concurrent installer-team format-2 requirement
  (`unsupported bundle format 1`), none in logic/licence code
  touched here. Installer team to reconcile those fixtures.

## Final integration addendum (2026-12-14)
Bundle WAS rebuilt by the installer team as **9.3.1-rc1**:
slim 8,900,824 B/128 sha256 `80bd11f3...f198` (conditional),
full 18,700,554 B/215 sha256 `043564ef...87cd` (personal-only);
sidecars OK, verify 0, rebuild byte-identical both. The 9
format-1 fixture errors noted above are reconciled: full
ci.sh **613 OK exit 0**, bundle/installer **64/64**, total
**677**; UI checker ALL PASS. Candidate 11/11, car-proven
0/11, native 0/15, overall 60-70% (basis README). The
"bundle NOT rebuilt / dist stale" statement at the top was
true when written and is superseded by this addendum.
