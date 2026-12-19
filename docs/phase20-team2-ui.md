# MDeck Phase 20 — Team 2 UI (hero-variant labelling, contrast/touch pins)

2026-12-14, PC only, scope `design/` + this doc. Canonical
**9.3.17-rc1 unchanged** — no bundle bump/rebuild/relabel, no
exe/dist/README/CHANGELOG touched, no push, no car. Slim
8,913,996 B / 120 entries sha256
`c5b2379d396fee8300916d3af0a130e4a3fcfafca96212a5a2d3d0ce5f1803bb`,
full 18,689,911 B / 215 entries sha256
`51050b3099ed6e7da99ac83263758a25886d7285594ccd568b7dfb803ee9225e`
(re-measured after the work, exact). Car-proven **0/11**,
MDeck-native QNX **0/15**, overall **60–70%** — nothing
raised. Slim conditional/not clean, full personal-only, both
UNSIGNED; 273 Updates absent/reserved; NBT-AAD foreign via
NBTApps, detection-only; hero 2021 LCI lineart, the maintainer's car
pre-LCI, likeness UNVERIFIED, personal-use/design-only, out
of bundles/export.

## Gap found

Screens 01/11/21/25, their day/ready states and hero-car all
caption the hero art in-frame, but the two personal-use hero
variants — `design/hero-art/mtools-picture-hero.png`
(378x243) and `design/hero-art/MStrobe-59000-hero.png`
(549x484), the exact files that would show on the car if the maintainer
ever takes the personal-inclusion route — carried **no
in-image LCI label at all**, drew a three-bar mark (shipped
art is motif-free single-bar), and had **no generator
in-tree**, so nothing reproduced or guarded them. Related:
`design/.gitignore` derivative patterns covered screen names
under `rounds/**/` but not the hero-variant names, so a
before-copy of either variant there would have leaked a
derivative render into a commit/export (caught by doing it,
then removed).

## Change

- `design/src/hero_art.py`: new `variants()` generator
  (`python3 src/hero_art.py variants`) regenerates both
  variants with the caption burned in — "2021 LCI lineart ·
  your car pre-LCI · likeness unverified", muted
  (167,180,198) on bg (7,10,15) = **9.43:1**, the existing
  `muted on bg` checker pair (no new palette pair, contrast
  stays 36/36 + 36/36). Caption 14px on the 378-wide picture
  (349px measured, centred, clear margins), 15px on the
  549-wide preview (374px). Single accent bar replaces the
  three-bar mark. Plate shrinks to leave the caption strip;
  dims/modes unchanged (378x243 RGBA, 549x484 RGB). Refuses
  when the lineart is absent — a drawn-fallback car under an
  LCI caption would be a false label.
- `design/.gitignore` + checker `DERIVATIVE_GITIGNORE`:
  `rounds/**/mtools-picture-hero.png` and
  `rounds/**/MStrobe-59000-hero.png` added; negation stems
  extended (`picture-hero`, `59000-hero`).
- Checker guards (`design/src/check_ui.py`, wired into
  terminology/contrast/touch sections):
  - `hero_variant_issues()` pins generator + both filenames +
    caption literal + caption drawn twice + absent-lineart
    refusal in `hero_art.py`.
  - `contrast_margin_issues()`: every body pair night+day
    must clear **5.5:1**, not just WCAG 4.5 — shipped minima
    are 5.79:1 night (dim on panel-focus) and 5.60:1 day
    (fault on panel-focus), 33 body pairs per palette, so
    palette drift eating the margin fails here first.
    Large-text pairs exempt (3:1 class unchanged).
  - `touch_exposure_issues()`: pins exactly **49/92** HU
    targets outside the proven key row x316..1124, so
    geometry drift worsening unverified-touch exposure
    fails loudly instead of passing the design-zone check.
  - 9 new self-tests (variant caption clean/missing/
    generator-missing, gitignore pattern missing, contrast
    margin clean/drift/large-exempt, touch exposure
    clean/drift), all PASS.
- Docs: Phase 20 notes appended to `design/DESIGN.md` and
  `design/HERO-LICENCE.md`; `design/NOTICES.md` variant line
  updated. No screen geometry, palette, focus, declared
  words or bundle-rail change.

## Re-render + screenshot review

Regenerated only the 2 hero variants. Census vs before
hashes (72 PNGs: hero-art 6 + design top level + states):
**2 changed** (the variants), **70 byte-identical** — all 25
screens, states, day renders and contact sheets untouched,
so no gallery regeneration. Screenshot-reviewed both
variants full-size before and after: before = unlabelled
LCI car + three-bar mark; after = caption legible with clear
margins on both, car unclipped on its plate (side view on
the picture, top view + taillight glow on the preview),
single accent bar, STROBE/connector 265 text unchanged in
role. No before-copies kept under `rounds/` (that was the
leak above; hashes are the census record).

## Checker (exact)

`PYTHONDONTWRITEBYTECODE=1 python3 design/src/check_ui.py`
→ exit 0 (run twice, before and after the doc notes):

> RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7,
> dims 26/26, contrast 36/36, focus 25/25, state focus
> 99/99 (+6 redirect, 20 N/A = 125), hero band PASS, day
> contrast 36/36, state dims 38/38, terminology/gallery
> PASS, hit-slop 18/18, parity 18/18, grid PASS,
> focus-pixel 50/50, primary-fill/rail 76/76, bundle-rail
> 11/11, font-floor PASS, self-test PASS)

Honest residuals unchanged: touch beyond x316..1124
UNVERIFIED (49/92, now pinned), explain-only actions not
controller-reachable (reason on button), 02/08 paging
Rotate-only, day switch trigger TBD, contrast is
palette-pair arithmetic not glare/arm-length proof (margin
now pinned at 5.5), hero likeness pending the maintainer and
full/personal hero inclusion still his pending decision —
the variants are labelled and guarded, still not in any
bundle. Nothing installed, pushed, rebuilt or contacted;
`framework/installer-exe/` and `dist/` untouched.
Coordinator owns any version bump.
