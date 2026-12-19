# MDeck Phase 18 — Team 2 UI (touch-truth footer)

2026-12-14, PC only, `design/` + this doc. Canonical
**9.3.14-rc1 unchanged** — no bundle bump/rebuild/relabel,
no exe, no push, no car. Slim 8,904,002 B / 120 entries
sha256 `5d165d0998ee9b49aa5dae23fa05d6e7eb4d35f607eafb37dbae07c69a9c50e0`,
full 18,679,909 B / 215 entries sha256
`e2e4127c2dea28b2692a636ed4cf8c5f5c05190f1b0c29debf08d1073f66ed06`
(re-measured after the work, exact). Car-proven **0/11**,
MDeck-native QNX **0/15**, overall **60–70%** — nothing
raised. Slim conditional/not clean, full personal-only,
both UNSIGNED; 273 Updates absent/reserved; NBT-AAD
foreign via NBTApps, detection-only; hero 2021 LCI
lineart, the maintainer's car pre-LCI, likeness UNVERIFIED,
personal-use, out of bundles/export. Before copies:
`design/rounds/p18-before/`.

## Gap found

Touch beyond the proven key row x316..1124 is UNVERIFIED
(49/92 HU targets extend outside it; design zone
x180..1140 inferred), and screen 22 said so — but every
other HU/onboarding footer presented `Tap` first, in the
same white bold as proven `Rotate`/`Press`, e.g.
`DISPLAY ONLY  Tap open · Rotate choose · Press open ·
Back return`. A reader landing on any screen but 22 saw
tap as an equal, proven input. Body copy had the same
drift in four places (04 rail `tap = graph`, 06 Cancel
sub `tap / press`, onboarding rail `tap or rotate`,
23-busy `tap Later`).

## Change

- Both footer implementations (`render2.footer` night/
  day-swap, `render7.footer` states/day) now reorder
  hints controller-first and demote touch last, drawn
  warn-coloured **`Tap?` / `Swipe?`**:
  `DISPLAY ONLY  Rotate choose · Press open · Back return
  · Tap? open`; boost reads `Rotate page · Back home ·
  Tap? hold peak · Swipe? page`. Central transform, so
  every call site (base, onboarding, states, day) inherits
  it; geometry/targets/focus untouched, +~7px footer width
  (explicit `Tap (unverified)` was measured and rejected:
  it would collide with the day footer's right-hand tag
  on the longest screens).
- Screen 22 defines the mark on screen, SB(15) warn under
  the proven-path block: `Footer Tap? / Swipe? = touch
  UNVERIFIED.` (clear of the Next focus ring, night+day).
- Body copy qualified: 04 rail `tap? = graph`, 06 Cancel
  sub `press ›` only, onboarding left rail
  `rotate · tap?`, 23-busy `choose Later`.
- Declared words (`layout.py`) carry `touch unverified
  Tap? Swipe? controller first` on every HU/onboarding/
  state/day screen; installer screens excluded (desktop,
  no HU legend).
- Checker: `footer_legend_issues` now also requires the
  qualifier in declared words and the qualify+demote
  transform in **both** footer bodies; 3 new self-tests
  (one-sided qualifier flagged, undeclared flagged,
  declared clean). `GALLERY.md` / `SCREEN-SPECS.md`
  regenerated via their generators with a Phase 18 note;
  historical phase clauses left as history.

## Re-render + screenshot review

Re-rendered base HU/onboarding (render3/4/5, render2
02/08/09 functions, render6 onboarding), states
(render7, render_states11), all day renders
(render_day) and both contact sheets. Census vs before
hashes: **47 PNGs changed** (18 base HU/onboarding +
gallery sheet + 27 state/day + day sheet), **19
byte-identical** (all 7 installer base, hero-car, all 11
installer state/day) — installer truth untouched. Pixel
diffs confined to the footer band (e.g. 01
(158,504)-(567,525)) plus the named body-copy spots
(04 rail, 06 Cancel sub, 22 definition line, onboarding
rail, 23-busy line).

Screenshot-reviewed full-size: 01, 02, 04, 06, 22,
23-busy, 22-day, gallery contact sheet. Footer reads
controller-first everywhere viewed, `Tap?`/`Swipe?` warn
and legible at 15px, no overlap with right-hand truth
text night or day (day tag included), focus rings and
safe defaults unchanged (22/23-busy Next/Later), hero
LCI captions and DISPLAY ONLY rails unchanged.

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

Honest residuals unchanged: touch beyond x316..1124
UNVERIFIED (this phase labels it on every screen, it does
not prove it), 49/92 targets outside the proven row, day
switch trigger TBD, contrast is palette-pair arithmetic
not glare/arm-length proof, hero likeness pending the maintainer.
Nothing installed, pushed, rebuilt or contacted;
`framework/installer-exe/` untouched.
