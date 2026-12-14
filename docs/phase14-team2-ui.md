# MDeck Phase 14 — Team 2 UI (build)

Date: 2026-12-14. PC only. Scope held: `design/` plus this
report only. No bundle rebuild (coordinator does), nothing on
the car, nothing pushed, `framework/installer-exe/` untouched.
Canonical bundles unchanged: **9.3.10-rc1** slim 8,862,743 B
(120 entries), full 18,638,237 B (215 entries), default
260-270 = 66.9 MB / 106 files; 938 tests (791 + 147) at
Phase 13 integration. Car-proven 0/11, MDeck-native QNX 0/15.
Before copies: `design/rounds/p14-before/`. Detail:
`design/phase14-ui.md`.

Phase 13 audit C (C13-01/02/03) was closed by the Phase 13 fix
team; this phase took its host-fixable residuals/nits plus
day/night, hero integration truth, installer/onboarding
bundle truth and terminology. Touchscreen + controller both
first-class; touch beyond proven key row x316..1124
UNVERIFIED (49/92 outside it, design zone x180..1140
inferred), controller is the fallback, Phase 13 capture
protocol decides on first install.

## Changes

1. **Day/night:** day accent `#005EB8` -> `#0054A8` in every
   day render path (layout `D_ACC`, `render_day`, `render7`
   hand-built 01/02, checker focus-pixel day accent, specs).
   Day contrast 36/36, worst pair 5.10:1 -> 5.60:1 (fault on
   panel-focus); primary sub on accent 5.92:1, white on
   accent 7.41:1. Palette arithmetic only; switch trigger
   TBD, glare/arm-length UNVERIFIED. Night unchanged.
   All 25 day renders + day contact sheet re-rendered.
2. **Hero rail caption (audit C nit):** screen 11 front/rear
   rail art now carries its own `2021 LCI art` caption under
   REAR (night/day/ready), declared in words. PNGWing F90
   lineart is 2021 LCI, the maintainer's car pre-LCI, likeness
   UNVERIFIED; personal-use only, never in slim/full, never
   in public export (PNGs stay out; derivative renders
   gitignored, fallback drawn car). Pixel diff vs before
   confined to the caption band (bbox x67..153, y431..447).
3. **Onboarding bundle truth:** 21/25 subtitles (night + day)
   now state `bundle 9.3.10-rc1`; guide remains concept, not
   in bundle. Declared/day words carry it; `bundle_issues()`
   requires it on both bookends + day variants. Installer
   screens already stated exact bundle truth and are
   unchanged at night. Pixel diffs confined to subtitle
   bands (21: x226..765 y152..176; 25: x227..749 y153..178).
   Terminology unchanged, checker-enforced (Strobe (parked
   only), Fault codes 264 = HealthOwlFS, Engine codes 105
   personal-only, RoadJet, NBT-AAD foreign via NBTApps
   detection-only, never installed/updated/removed/
   renumbered, no second AA path, no HUD/cluster sender).
4. **Payload/hero integration truth:** payload-resources
   README/manifest/generator, HERO-LICENCE (Phase 14
   addendum), NOTICES and `hero_art.py` docstring stated a
   superseded bundle and/or claimed the design original
   picture is shipped. Re-measured read-only against both
   9.3.10-rc1 zips: shipped `extras-usb/mtools-picture.png`
   is the motif-free derivative (41,026 B, sha256
   `f12c3ff2…5530`, builder hash-pinned); design original
   (42,098 B, `9bd86eb1…5208`) is its input, not the shipped
   file; shipped previews are motif-free text art, design
   previews are inputs; neither zip contains a
   hero/PNGWing/lineart or NBT-AAD/NBTApps entry. All five
   files corrected and now checker-scanned by
   `phase14_issues()` (generic superseded-version ban +
   required current phrases, negative self-tests).

Docs regenerated/updated: `design/GALLERY.md` +
`gallery-contact-sheet.png` (gen_gallery), `design/SCREEN-SPECS.md`
(gen_screen_specs, Phase 14 note + day palette), Phase 14
notes appended to `design/DESIGN.md` / `design/BINDING-CONTRACTS.md`,
new `design/phase14-ui.md`. Changed sources: `src/layout.py`,
`src/render3.py`, `src/render6.py`, `src/render7.py`,
`src/render_day.py`, `src/check_ui.py`, `src/gen_gallery.py`,
`src/gen_screen_specs.py`, `src/payload_resources.py`,
`src/hero_art.py`.

## Screenshot review (every changed screen)

Full-size: `design/11-strobe.png`,
`design/21-onboard-welcome.png`, `design/25-onboard-done.png`,
`design/states/11-strobe-ready.png`,
`design/states/01-launcher-day.png`,
`design/states/05-settings-day.png`,
`design/states/11-strobe-day.png`,
`design/states/15-installer-dryrun-day.png`,
`design/states/21-onboard-welcome-day.png`,
`design/states/25-onboard-done-day.png`.
Contact sheets (all 25 each): `design/gallery-contact-sheet.png`,
`design/states/day-contact-sheet.png` — every changed day
screen reviewed there, representatives full-size above.
Result: rail caption plain and clear of the plates night +
day; onboarding subtitles fit with clear space before the
right column, no clipping/overlap night + day; deeper day
accent reads as the same simple modern design, focus rings
and installer primaries clear, hero plate stays dark navy;
no geometry, focus order/default, or target changed.

## Checker (exact)

`PYTHONDONTWRITEBYTECODE=1 python3 design/src/check_ui.py`
x3, exit 0 each, byte-identical output:

> RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7,
> dims 26/26, contrast 36/36, focus 25/25, state focus 99/99
> (+6 redirect, 20 N/A = 125), hero band PASS, day contrast
> 36/36, state dims 38/38, terminology/gallery PASS, hit-slop
> 18/18, parity 18/18, grid PASS, focus-pixel 50/50,
> primary-fill/rail 76/76, bundle-rail 11/11, font-floor
> PASS, self-test PASS)

First run failed terminology/gallery only (HERO-LICENCE
addendum not yet appended); fixed and re-ran x3 PASS above.
Bundle-truth line in the same run: 9.3.10-rc1, slim
8,862,743 B (8.9 MB, 120 entries), full 18,638,237 B
(18.6 MB, 215 entries), default 66.9 MB / 106 files,
personal-only [105, 271, 272].

## Remaining

- the maintainer decisions unchanged: hero likeness + full/personal
  hero inclusion (not added), parked install session, tune
  vendor, AirPlay GPL, extras/launcher, signing key/counter,
  QNX SDP route, RoadJet name, public export push.
- UNVERIFIED unchanged: touch beyond proven key row,
  hit-slop in a real renderer, swipe/long-press, day switch
  trigger, glare/arm-length legibility (incl. dense screen
  15), hero likeness, native QNX 0/15, car proof 0/11.
- PNG text beyond the installer bundle rail remains
  declared-words/source checked, not OCR-checked.
- Coordinator: no bundle rebuild needed for these design
  changes (no shipped file changed); if bundles are rebuilt
  for other teams, design truth above is for 9.3.10-rc1 and
  the checker will fail on a version bump until relabelled.
