# MDeck Suite Phase 11 — integration (PC only)

2026-12-14. Nothing installed on the car, nothing pushed, no
authors contacted, NBT-AAD untouched. Inputs read:
`phase11-team1-improvement.md`, `phase11-team2-ui.md`,
`phase11-team3-framework.md`, `phase11-audit-A-installer.md`,
`phase11-audit-B-licence.md`, `phase11-audit-C-ui.md`,
`phase11-audit-D-logic.md`, `phase11-fix1-installer-licence.md`,
`phase11-fix2-logic.md`, `phase11-fix3-ui.md` (all in `docs/`).
Bundle bytes were **not** changed by integration (no bug
required it); no version bump.

## Canonical truth (re-measured by integration)

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| slim `framework/installable-routes/dist/mdeck-suite-9.3.3-rc1-slim.zip` (conditional default 260-270, not clean) | 8,907,389 B | 120 | `c48cc32e063f691724f767aa200c7aad8b9488d23f171e5d95c56215b3848e4e` |
| full `framework/installable-routes/dist/mdeck-suite-9.3.3-rc1.zip` (personal-only as a whole) | 18,718,613 B | 215 | `aa5e7c58a87679bbae0634defba12c3860a9c6ba203bace879c8a4d5390055c7` |

- Sidecars: `sha256sum -c` OK both (run inside `dist/`).
- Builder `build_bundle.verify()` = `[]` (0 problems) both.
- Rebuild byte-identical both: slim `--groups apps`
  PYTHONHASHSEED=42, full PYTHONHASHSEED=999, rebuilt to
  `/tmp/p11-rebuild/`, `cmp` clean against dist.
- Superseded 9.3.2/9.3.1/9.3.0/9.2.1-rc1 remain evidence only;
  installer refuses superseded installs (rollback with its own
  bundle allowed), `dist/SUPERSEDED.txt` marks them.
- Bundles UNSIGNED. Ed25519 verify support exists host-side
  (Team 3); no release key was created, anti-downgrade counter
  refusal still unwired. Authenticity = out-of-band sha256;
  sidecar beside the zip is not out-of-band.

## Suites re-run by integration (exact)

- `framework/ci.sh`: first run exit 1 — 667 tests, 1 failure
  (design census, below). After fix: **exit 0, 667 tests OK**,
  invariants OK, native vectors 2,839 + workers **1,016 lines**
  (gcc + ASan/UBSan; `vectors_workers.txt` recounted 1,016
  non-comment lines).
- Bundle/installer suite: **99/99 OK**
  (`test_bundle` 16 + `test_phase10_fix` 19 +
  `test_phase10_fix2` 20 + `test_phase10_fix2_licence` 9 +
  `test_phase11_framework` 16 + `test_phase11_fix1` 19).
  Total with ci.sh: **766**.
- Design checker `design/src/check_ui.py`: exit 0,
  `RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7,
  dims 26/26, contrast 36/36, focus 25/25, state focus 99/99
  (+6 redirect, 20 N/A = 125), hero band PASS, day contrast
  36/36, state dims 38/38, terminology/gallery PASS, grid PASS,
  focus-pixel 50/50, font-floor PASS, self-test PASS)`;
  bundle-truth line 9.3.3-rc1, slim 120 / full 215 entries,
  default 67.0 MB / 106 files.

## Integration failure fixed at source: design census 106 vs 107

`test_census_and_walkthrough_recount` failed `106 != 107`:
`layout.FOCUS` orders sum to **106** after Phase 11 UI fixes
(13-updates Check now and 16-installer-backup Start install
are disabled/explains-only, not focusable), while
`EMULATOR-WALKTHROUGH.md`, its generator assert, SCREEN-SPECS
generator text and the test still pinned 107 (walkthrough rows
were also stale in names/order). Fix, no test weakened:
`design/src/gen_walkthrough.py` assert 106 + disabled list
corrected to 4 base disabled + day pass 25/25 / 36/36;
`design/src/gen_screen_specs.py` 106 taps;
`framework/tests/test_qa_phase5_cycle2.py` census 106;
walkthrough + screen-specs regenerated (106 taps, 93
variant-disabled instances). Checker ALL PASS after; ci.sh
exit 0 after.

## Screenshot review (integration, full-size)

Viewed `design/01-launcher.png`, `03-fullscan.png`,
`14-installer-inventory.png`, `15-installer-dryrun.png`:

- 01: honest headline labels (`Native concept · example`,
  `YOUR CAR · ILLUSTRATION`, `likeness unverified`, every tile
  and rail value example, display-only rail). Gauges focus ring
  clear. Residual: hero is a stylized sedan, not the maintainer's exact
  pre-LCI car; tiles (Live Data/Settings) are native-concept
  faces, not the shipped 11-app menu — labelled, the maintainer judges.
- 03: exact-36 grid (DME R/L, KAFAS present), example faults
  labelled, Rescan default ring, display-only rails, footer
  `native registry concept · nothing cleared`. Clean, readable.
- 14: concept-wizard + example-train labelling, CLI choice
  slim/full, sidecar-first, `120 / 215 entries`, Review
  changes default. No fake checked state.
- 15: `choices are CLI flags`, no checkboxes, six separate
  optional risk rows, Print plan default ring (Make backup is
  primary fill, not focused), 67.0 MB / 106 files / sizes
  rounded. Dense but readable full-size; contact-sheet scale
  remains unreadable by construction (stated in GALLERY.md).
No defects requiring re-render found at integration.

## Percentages (honest, denominators unblurred)

- Installable candidate: **11/11** default connectors 260-270
  (full adds 271/272x3/274/extras 105/112/118; 273 absent 0/1).
- Car-proven as renumbered set: **0/11**.
- MDeck-native QNX payload: **0/15**.
- Overall to car-proven v1: **60-70%, unchanged band**.
  Basis: Phase 11 removed the PC-side audit blockers that
  could sink a parked session (installer header-lie DoS,
  rollback data loss, identity/version pinning, licence
  mislabels/slim surplus, logic Highs incl. wrong-ECU history
  plan and unbounded native polls, UI dangerous defaults),
  and parity grew 935 -> 1,016 vectors with checker depth
  (day 36/36, focus-pixel, grid). Not raised because it added
  zero car proof and zero native payload: cap is still 0/11,
  HealthOwlFS load on W20204I unproven, SDP/native 0/15
  UNVERIFIED, 273/twin-bank/MStrobe-gates-compiled-in missing,
  and the maintainer decisions (parked session, extras/launcher, tune
  vendor, AirPlay, hero).

## Docs reconciled to 9.3.3 truth

`README.md` (banner, design/framework counts; Phase 10 section
labelled historical), `CHANGELOG.md` (Phase 11 entry prepended),
`docs/delivery-summary.md` (Phase 11 truth prepended, Phase 10
demoted historical), `docs/roadmap.md` (Car Phase A candidate
9.3.3-rc1, Phase 11 section appended),
`docs/qa-triple-check.md` (Phase 11 section appended),
`docs/user-guide.md` (already 9.3.3 from FIX1/FIX3; header
updated to Phase 11 + tiers), `docs/installable-routes.md`
(Phase 11 governing banner; Phase 9/10 body historical).
Stale-number grep after edits: remaining 9.3.1/613/935/677/
32/32-day mentions are inside explicitly historical
Phase 8/9/10 sections or superseded-bundle lists, not
current-truth claims. Coverage figure (94.64%/94.20% at 478
tests) is labelled stale-denominator, not re-measured.

## Remaining / the maintainer-gated

Parked install session approval (slim first, staged
HealthOwlFS); extras/launcher, tune vendor, AirPlay in/out,
hero likeness; signing key creation/pinning; slim
redistribution clearance (packages inference, carved
provenance, trademark names/motif — conditional, not clean);
full personal-only blockers (MCodes DTC titles, tune private
binaries, AirPlay source mismatch); car evidence (DA2E/speed/
ignition/engine witnesses, FLM01 map, flap variant, DSC_G11,
CBS version, HealthOwlFS load); SDP/native build (0/15).
