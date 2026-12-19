# MDeck Phase 20 Fix2 — UI (audit C C20-01..04)

2026-12-14, PC only, scope `design/` + this doc. Canonical
**9.3.17-rc1 unchanged** — no dist/README/exe touched, no
bundle bump/rebuild/relabel, no push, no car. Findings fixed
**4/4** (Low 2, Info 2; High 0, Medium 0). Car-proven **0/11**,
MDeck-native QNX **0/15**, overall **60–70%** — nothing raised.
Slim conditional/not clean, full personal-only, both UNSIGNED;
273 Updates absent/reserved; NBT-AAD foreign via NBTApps,
detection-only; hero 2021 LCI lineart, the maintainer's car pre-LCI,
likeness UNVERIFIED, personal-use/design-only, out of
bundles/export; touch beyond proven key row x316..1124
UNVERIFIED (49/92 targets).

## Fixes

- **C20-01 (Low) reversed tap equivalence.** Screen 22 body
  now draws "Rotate ring. Press = tap?. Back = step."
  (`design/src/render6.py`), declared-words mirror in
  `design/src/layout.py` ("Press equals tap?"), emulator
  focus-model docstring qualified. `design/DESIGN.md` touch
  interaction spec + onboarding section qualified throughout:
  tap? = focus + activate if touch works, tap?/Press,
  tap? = page/hold, never one tap?., table long-press cells
  (= tap?/Press), footer Tap?/Rotate/Press/Back, onboarding
  Press = tap?. Checker `tap_qualification_issues` now bans
  unqualified equivalence in **both** directions
  (`Press\s*=\s*tap(?![?\w])`, `Press equals tap`, tap = Press,
  tap = focus, tap/Press, (tap =, never one tap, tap
  equivalent) in render sources + declared words, and the
  doc pattern set in SCREEN-SPECS.md, BINDING-CONTRACTS.md and
  DESIGN **living sections** (top/design-system/touch, touch
  interaction spec, HU onboarding — `_design_living_text`;
  dated phase history excluded, e.g. the Phase 5 `tap=Press`
  mention stays historical). Audit probes re-run: source,
  spec and gallery reversed forms all flagged; qualified
  Press = tap? clean.
- **C20-02 (Low) hero-variant caption pin.** `hero_variant_issues`
  is now an AST check: the `VARIANT_CAPTION` assignment value
  (literal concatenation constant-folded) must equal the full
  caption exactly, and real draw sites (Name loads) must be
  >= 2. The explanatory comment containing the full caption
  no longer satisfies it — audit probe re-run with the value
  gutted to `'M5 F90'` (comment intact) now flags. Caption
  comment ratio corrected ~9.5 → 9.43:1.
- **C20-03 (Info) variants() half-regeneration.**
  `hero_art.variants()` gates on `_all_art(('side', 'top'))`
  up front, before writing either file, and the refusal names
  the missing view(s). Probe with top view absent: exits
  naming `top`, nothing written. Checker pins the
  `_all_art(('side', 'top'))` gate.
- **C20-04 (Info) naming/comment hygiene.** Unused
  `PROVEN_X0, PROVEN_X1` alias (bound to the inferred design
  zone) deleted from `layout.py` — no importer. `STATE_NEVER_DEFAULT`
  de-duplicated (Start install / Make backup / Arm timer
  already in `NEVER_DEFAULT`, comment corrected; state adds
  only Apply / Use M Dark / Start (disabled)). Touch-exposure
  pin comment aligned: exact pin, improvement also fails and
  must be re-argued.

## Counts

- Self-tests: **+11** (8 tap-equivalence: source flagged/clean,
  declared words, spec, DESIGN living top / touch-spec /
  onboarding flagged, DESIGN historical clean; 3 hero: gutted
  caption, one draw, any-art gate). Checker PASS lines
  **486 → 497**.
- PNG census (design top level + states + hero-art = 72):
  **4 changed** — `22-onboard-touch.png`,
  `states/22-onboard-touch-day.png`, `gallery-contact-sheet.png`,
  `states/day-contact-sheet.png` — **68 byte-identical**.
  No other screen/state/hero render moved.
- Files changed: `design/src/render6.py`, `design/src/layout.py`,
  `design/src/emulator_phase9.py`, `design/src/hero_art.py`,
  `design/src/check_ui.py`, `design/DESIGN.md`, the 4 PNGs
  above, this doc. No geometry, palette, focus, target or
  bundle-rail change.

## Screenshot review

Viewed full-size: 22 night + 22 day — "Press = tap?." legible,
unclipped, no overlap; Touch — UNVERIFIED / proven key row
x316..1124 / footer Tap? framing intact, Next focus ring
unchanged. Both contact sheets viewed: 22 cell updated in
each, no other cell visibly changed, no clipping.

## Checker (exact)

`PYTHONDONTWRITEBYTECODE=1 python3 design/src/check_ui.py`
→ exit 0, 497 PASS lines:

> RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7,
> dims 26/26, contrast 36/36, focus 25/25, state focus
> 99/99 (+6 redirect, 20 N/A = 125), hero band PASS, day
> contrast 36/36, state dims 38/38, terminology/gallery
> PASS, hit-slop 18/18, parity 18/18, grid PASS,
> focus-pixel 50/50, primary-fill/rail 76/76, bundle-rail
> 11/11, font-floor PASS, self-test PASS)

Honest residuals unchanged: touch beyond x316..1124
UNVERIFIED, explain-only actions not controller-reachable,
02/08 paging Rotate-only, day switch trigger TBD, contrast
is palette arithmetic, hero likeness/inclusion pending the maintainer.
Nothing installed, pushed, rebuilt or contacted.
