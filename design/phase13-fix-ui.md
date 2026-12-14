# MDeck Suite Phase 13 — Fix Team UI (audit C: C13-01/02/03)

Date: 2026-12-14. PC only, scope `design/` only. No bundles rebuilt,
no `framework/installer-exe/` touched, nothing pushed, nothing on
the car. Canonical bundles unchanged: **9.3.9-rc1** slim
8,931,691 B (120 entries), full 18,743,910 B (215 entries),
default 260-270 = 67.0 MB / 106 files (read at runtime by the
checker only). Before copies: `rounds/p13fix-before/`.
Car-proven 0/11, MDeck-native QNX 0/15, touch beyond proven key
row x316..1124 UNVERIFIED, hero likeness UNVERIFIED — unchanged.

## C13-01 (Medium) — stale 9.3.7 state renders: FIXED

- Re-rendered `states/14-installer-nocar.png` and
  `states/17-installer-error.png` from current source; both now
  state Bundle 9.3.9-rc1 / slim 8.9 MB · 120 entries / full
  18.7 MB · 215 entries in the step rail (viewed full-size).
  Pixel diff vs before: 14-nocar is the version glyph only
  (173 px, bbox x161..174 y555..571); 17-error is version glyph
  + Restore de-fill (C13-02).
- Declared words: bundle rail line added to STATE_WORDS for all
  installer state renders (14-nocar, 17-error, 18-firstopen,
  20-foreign) and installer day renders; checker requires
  version + slim/full sizes + entry counts there. Missing
  declared words for 02-boost-loading/stale and
  04-livedata-stale also added (38/38 state renders declared).
- Generic guard, no hand list: `superseded_version_issues()`
  bans any bundle-shaped version token (`x.y.z-rcN` or `9.y.z`)
  in declared words (base/installer/state), GALLERY.md, current
  design docs (DESIGN/SCREEN-SPECS/BINDING/GALLERY/phase13-ui)
  and render/gen/layout sources that is not the exact runtime
  truth from the dist manifests. The old hand lists
  (9.2.1/9.3.3/9.3.5/9.3.6) were removed. A future bump fails
  until relabelled everywhere design states it.
  `docs/user-guide.md` is excluded from the token ban: it
  legitimately lists superseded versions as refused/superseded
  (outside design scope; its current-version requirements are
  still checked).
- OCR-free PNG guard: `bundle_rail_issues()` re-renders the
  installer bundle rail from the runtime truth with the exact
  font/size/position `render6.i_shell` uses and pixel-compares
  the rail crop on all 11 night installer renders (14-20 base +
  14-nocar/17-error/18-firstopen/20-foreign states). Measured:
  current render = 0 differing px, stale 9.3.7 glyph = 73 px
  (diff>60); threshold 10 px. Verified pre-fix: the guard
  flagged exactly the two stale PNGs; post-fix 11/11 PASS.
  This closes the root cause (source relabelled, PNG not
  re-rendered) for the bundle rail without OCR.
- Collateral truth fix forced by the generic ban: SCREEN-SPECS
  and BINDING-CONTRACTS claimed "current bundle 7.0.0-rc1";
  corrected to 9.3.9-rc1 in `gen_screen_specs.py` + BINDING,
  SCREEN-SPECS regenerated (diff is that line + fix note).
- Negative self-tests: superseded 9.3.7-rc1 flagged, plain
  9.3.4 flagged, future 9.4.0-rc1 flagged, current clean,
  bundle-rail current clean, bundle-rail stale 9.3.7 flagged.

Remaining limit, stated plainly: PNG text other than the bundle
rail is still not OCR-checked; declared words + source checks
cover it, and all screens/states/day renders were re-rendered
in this fix. Historical Phase 10 probe scripts
(`src/pak_probe.py`, `src/payload_resources.py`) still name the
then-current bundle in comments/paths; they are not current
render/gen sources and are outside the scanned set.

## C13-02 (Low) — Restore fill rule + state guard: FIXED

One rule, everywhere: **destructive Restore backup is never
blue-filled and never default focus** (19-rollback, 18-verify,
18-firstopen already dark; 17-error now dark too). Close keeps
focus on 17-error, Try again stays demoted ("only after
restore"); the subtitle/rows still name restore as the next
step, without promoting the destructive action by fill.

- `render7.installer_states`: Restore drawn normal/dark.
- Guard extended to state renders: `layout.STATE_FILL_TARGETS`
  (20 samples: HU state primaries 02-loading/stale centre,
  03-partial Rescan, 10-gate Arm, 11-ready Start, 12-busy row,
  13-explains Check now, 23-busy Later/Run; installer state
  buttons 14-nocar, 17-error, 18-firstopen, 20-foreign) sampled
  in `check_ui.py` main. Primary-fill/rail 56/56 -> **76/76**.
- `expected_fill()`: any "Restore backup" is `none` on any
  screen/state. Source guard `restore_fill_source_issues()`
  bans drawing Restore as `kind='primary'` in render sources.
- Negative self-tests: state Restore unfilled clean / filled
  flagged, state installer primary filled clean / unfilled
  flagged, Restore-primary source flagged / dark clean.

## C13-03 (Low) — footer legend DISPLAY ONLY / de-buttoned: FIXED

- `render2.footer()` and `render7.footer()`: filled/outline
  chips removed. Legend is now plain text:
  `DISPLAY ONLY` (amber XB15) + bold key / muted value pairs,
  dot-separated (Tap open · Rotate choose · Press open ·
  Back return). No fill, no outline, nothing target-shaped;
  legend still names the physical inputs and is in no TARGETS
  list. Day variants inherit it (render_day palette swap +
  render7 day palette); amber-on-light day label reviewed.
- Declared words: every HU/onboarding screen and HU state
  render declares "Display only footer legend not tappable"
  (rail screens draw DISPLAY ONLY twice: rail + legend).
- Guard: `footer_legend_issues()` requires the declaration and
  parses both footer definitions in the render sources —
  DISPLAY ONLY present, no `rr(`/PANEL2 chip styling.
  Negative self-tests: plain clean, chip flagged, label
  missing flagged, undeclared flagged.
- Re-rendered: all 18 HU/onboarding base screens, all HU state
  renders, all 25 day renders + day contact sheet, gallery
  contact sheet. Pixel-diff census vs before: HU/day/state
  diffs confined to the footer band (y496..526, x36..619, no
  overlap with right-hand truth line incl. tightest day cases
  21/23/25); installer base/day, 18-firstopen, 20-foreign and
  hero-car byte-identical.

## Screenshot review (full-size)

01-launcher, 05-settings, 22-onboard-touch, 19-rollback,
states/14-installer-nocar, states/17-installer-error,
states/01-launcher-day, states/23-onboard-scan-day, plus both
contact sheets (gallery night 25, day 25). Footer legend plain
and readable night+day, no clipping/overlap; 17-error Restore
dark with Close focused, matching 19; both stale states now
read 9.3.9-rc1. Simple modern look kept; no geometry, focus
order/default, or target changed.

## Checker

`PYTHONDONTWRITEBYTECODE=1 python3 src/check_ui.py` x3, exit 0
each, identical RESULT:

> RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7,
> dims 26/26, contrast 36/36, focus 25/25, state focus 99/99
> (+6 redirect, 20 N/A = 125), hero band PASS, day contrast
> 36/36, state dims 38/38, terminology/gallery PASS, hit-slop
> 18/18, parity 18/18, grid PASS, focus-pixel 50/50,
> primary-fill/rail 76/76, bundle-rail 11/11, font-floor PASS,
> self-test PASS)

Docs updated: GALLERY.md + SCREEN-SPECS.md regenerated from
their generators; fix notes appended to DESIGN.md,
BINDING-CONTRACTS.md, phase13-ui.md. Changed sources:
`src/layout.py`, `src/check_ui.py`, `src/render2.py`,
`src/render7.py`, `src/gen_gallery.py`,
`src/gen_screen_specs.py`.

## Remaining

- C13-01/02/03: nothing remaining in design scope.
- Unchanged UNVERIFIED: touch beyond proven key row, hit-slop
  behaviour, swipe/long-press, day switch trigger,
  glare/arm-length legibility, hero likeness (2021 LCI art vs
  pre-LCI car), native QNX 0/15, car proof 0/11. Capture
  protocol in phase13-ui.md decides touch on first install.
- PNG text beyond the bundle rail remains declared-words/source
  checked, not OCR-checked (see C13-01 limit above).
