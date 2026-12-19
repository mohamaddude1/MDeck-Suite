# MDeck Phase 19 Fix2 — UI docs/truth (audit C C19-01..04)

2026-12-14, PC only, scope `design/` + this doc. Canonical
**9.3.15-rc1 unchanged** — no bundle bump/rebuild/relabel, no
framework/exe touched, no push, no car. Slim 8,905,600 B / 120
entries sha256
`c9140efb63ac1706d7db6930b0815c040c271b155df390ac0ea3ab619d90b71d`,
full 18,681,506 B / 215 entries sha256
`329a87c89d4e1da151a90c6577b2c42f6c938a4ffb55116eb2f020cb16bb15e4`
(re-measured after the work, exact). Car-proven **0/11**,
MDeck-native QNX **0/15**, overall **60–70%** — nothing raised.
Slim conditional/not clean, full personal-only, both UNSIGNED;
273 Updates absent/reserved; NBT-AAD foreign via NBTApps,
detection-only; hero 2021 LCI lineart, the maintainer's car pre-LCI,
likeness UNVERIFIED, personal-use/design-only, out of
bundles/export; touch beyond proven key row x316..1124
UNVERIFIED. Inputs: `docs/phase19-audit-C-ui.md` (C19-01..04),
`docs/phase19-team2-ui.md` (unit truth, untouched). Before
copies: `design/rounds/p19fix2-before/`.

## C19-01 (Medium) — living docs corrected at source + guarded

- Hero provenance: `SCREEN-SPECS.md` (via
  `src/gen_screen_specs.py`, so regeneration cannot re-emit the
  stale claim) and `BINDING-CONTRACTS.md` now state the hero car
  is sourced PNGWing 2021 LCI lineart, reference/personal-use
  only, out of bundles/export (`HERO-LICENCE.md`), the maintainer's car
  pre-LCI, likeness unverified in-frame; the programmatic drawn
  car is fallback only. The "original stylized drawing" claim is
  gone from both.
- `DESIGN.md` top table/design system/touch corrected to
  `src/layout.py` truth and labelled current, with dated phase
  sections below marked historical where they differ: 01 default
  **Gauges** (was Boost), 03 default **ECU1 (Rescan last)**;
  touch actuals launcher 232×132, live-data 306×204, settings
  rows 496×84, full-scan cells 96×76, Rescan 300×88, swatches
  124×84, Apply 392×88; fault `#FF7887` (255,120,135); minimum
  text **14px** floor, decision points ≥15px; re-render route is
  render3–7 + `render_day.py --only` + generators (render2 final
  main is a historical-geometry SystemExit guard, no longer
  documented as the route); 22 tap demo **unfocused**, first in
  order, Next default. Phase 6 "current checker" line relabelled
  historical (day contrast 36/36 now, not 32/32).
- `BINDING-CONTRACTS.md` touch step: base Tap demo is focusable,
  first in order (ring-follows-finger is the lesson), default
  Next; only the error variant disables it ("touch demo
  unresponsive; use controller") — matching layout
  STATE_FOCUS/EMULATOR-WALKTHROUGH, which were already correct.
- Checker: stale phrases added to `FORBIDDEN_DOC_TERMS`
  (original-stylized hero, old fault hex, 12px minimum,
  render2-final route, focused/disabled tap-demo claims,
  unqualified screen-22 tap phrases) and new `doc_truth_issues`
  requires the current DESIGN defaults/geometry/palette/font/
  tap-demo strings and SCREEN-SPECS/BINDING hero-provenance
  strings in the living docs. Self-tests: stale flagged, clean
  passes.

## C19-02 (Low) — likeness unverified in-frame on 21/25

`hero_art.footer_caption()` now carries the likeness clause
("2021 LCI lineart · your car pre-LCI · likeness unverified";
drawn-fallback wording likewise), so onboarding bookends 21/25
show it in-frame night+day like 01/11, and the declared words /
gallery rows claiming it are now true. Measured before drawing:
adding the clause to the old footer prefix would have overlapped
the left input legend on day renders (day appends the
switch-trigger tag; right string would start x≈574 vs legend
ending x≈625), so the 21/25 footer prefix shortened to
"Not in bundle · …" (guide-concept status remains in header/
subtitle/rail): day right string starts x≈684, clear gap.
Declared day words for 21/25 now include likeness unverified.
Checker `hero_lci_issues` requires "likeness unverified" in
declared words for every hero screen and state (01/11/21/25 +
day/ready variants), with self-tests for 21 and 25-day.

## C19-03 (Low) — Tap qualification in gallery + screen 22

- `GALLERY.md` (via `src/gen_gallery.py`) Input column rows
  1/4/6/9/10/12/24 now read Tap?/tap?; row 22 title "tap? or
  turn the dial". Checker `tap_qualification_issues` parses the
  gallery table cells and flags any tap claim without the `?`
  (the Tap demo element name is exempt), plus the unqualified
  screen-22 phrases in render sources/declared words, with
  self-tests.
- Screen 22 render: headline "Tap? or turn the dial", demo tile
  "Tap? me", body heading "Touch — UNVERIFIED", body "Tap? an
  entry to open it (if touch works)." Declared words updated to
  match. Demo-box/footer UNVERIFIED definitions unchanged;
  focus order/default (Tap demo, Back, Next; Next default)
  unchanged.

## C19-04 (Info) — stale layout comments

`src/layout.py`: onboarding-default comment now states the
default-last exception list (21 Start, 22 Next, 25 Open Gauges +
installer Tab-wrap); day-palette comment corrected to 36/36.

## Re-render + screenshot review

Re-rendered 21/22/25 base, 21/22/25 day (`render_day.py --only
21,22,25`), both contact sheets; regenerated `GALLERY.md` and
`SCREEN-SPECS.md` via their generators; Phase 19 Fix2 notes
appended to DESIGN/BINDING and both generators. Census vs before
hashes (96 PNGs at design top level + states): **8 changed**
(21/22/25 night+day + 2 contact sheets), **88 byte-identical** —
installer and all other screens untouched. Pixel diffs confined
to the footer line on 21/25 (y504–525) and headline/demo/body
text on 22 (x289–995, y95–243).

Screenshot-reviewed full-size: 21, 22, 25 night and day. Footer
likeness clause legible with clear gap from the left legend
night and day (no overlap/clipping), hero art/captions otherwise
unchanged, focus rings/defaults unchanged (Start/Next/Open
Gauges), screen 22 Tap? headline/demo/body fit with clearance,
DISPLAY ONLY rails and controller-first footers unchanged.

## Checker (exact)

`PYTHONDONTWRITEBYTECODE=1 python3 design/src/check_ui.py`
→ exit 0:

> RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7,
> dims 26/26, contrast 36/36, focus 25/25, state focus
> 99/99 (+6 redirect, 20 N/A = 125), hero band PASS, day
> contrast 36/36, state dims 38/38, terminology/gallery
> PASS, hit-slop 18/18, parity 18/18, grid PASS,
> focus-pixel 50/50, primary-fill/rail 76/76, bundle-rail
> 11/11, font-floor PASS, self-test PASS)

Honest residuals unchanged: touch beyond x316..1124 UNVERIFIED
(49/92 targets outside the proven row), explain-only actions not
controller-reachable (reason on button), 02/08 paging
Rotate-only, day switch trigger TBD, contrast is palette-pair
arithmetic not glare/arm-length proof, hero likeness pending
the maintainer, DID scalings/example values unverified (units explicit
since Team 2 Phase 19). Nothing installed, pushed, rebuilt or
contacted; `framework/` and the installer exe untouched.
