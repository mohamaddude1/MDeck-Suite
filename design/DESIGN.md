# MDeck Suite — simple modern UI (Phase 2, Team 2)

> Living doc, phase history below: the top table, design system
> and touch sections are corrected to current `src/layout.py`
> truth (Phase 19 Fix2, audit C C19-01); dated phase sections
> further down are historical where they differ, and the latest
> phase note at the end plus `layout.py`/`check_ui.py` win.

Mock screens for the maintainer's pre-LCI F90 M5, iDrive 6, **1440 × 540**, **iDrive
controller proven; touch designed-for but UNVERIFIED** beyond the
proven key row x316..1124 (Tap? in footers/gallery/screen 22). Dark M theme, one accent, tri-stripe
signature only, no BMW logos/photos. Hero car was originally a
programmatic drawing (`src/render2.py`, Pillow, 3× supersampled);
current hero is sourced 2021 LCI lineart, reference-only, labelled
on screen vs the maintainer's pre-LCI car (Phase 12 note at end, HERO-LICENCE.md).
Phase-1 mocks kept in `phase1/`; iteration renders in `rounds/r1|r2|r3/`.

| File | Screen | Focused default (tap? = touch UNVERIFIED) |
|---|---|---|
| `01-launcher.png` | Hero car + 6 big tiles (icon, name, one stat) | Gauges |
| `02-boost.png` | Twin-bank boost L 0x13 / R 0x12 + Δ centre | centre card (tap?/Press = hold peak) |
| `03-fullscan.png` | All 36 ECUs on one screen, faults red | ECU1 (Rescan last) |
| `04-livedata.png` | 6 values, big number + bar | Oil |
| `05-settings.png` | Accent/tools; AirPlay + NBT-AAD foreign status-only | Accent |

Re-render current finals with the render3–render7 modules (base
screens), `src/render_day.py --only <nn>` for day variants,
`src/gen_gallery.py` / `src/gen_screen_specs.py` /
`src/gen_walkthrough.py` for the generated docs/sheets, then
`python3 src/check_ui.py`. `src/render2.py` is a library +
historical rounds only: its final-round main raises SystemExit
(Phase-2 geometry guard, rounds `r1|r2|r3` preserved).
`src/mdeck.html` + `src/mdeck.css` and the `src/0*.html`
Phase-1 mocks are historical Phase-1 only (RCD19-01):
stale tile set/defaults, not a layout/palette mirror and
not current truth; `src/render.py` is likewise retired
behind a SystemExit guard. Pillow (render3-7 + layout.py)
is authoritative. Checker `legacy_mirror_issues` scans
the HTML + render.py for bare units / unqualified Tap
and pins the historical labels + guard.

## Design system

- **Palette:** bg `#070A0F`, panel `#111721`, panel-focus `#17202D`,
  line `#263242`, text `#F4F7FB`, muted `#A7B4C6`, **accent `#3FA9F5` (only
  interactive colour)**, ok `#35D99A`, fault `#FF7887`. Tri-stripe
  (`#51A7D5/#2456C8/#E22739`) is signature only: header mark, focus spine,
  car skirt, selected swatch. Semantic colour rule (OwlDrive v2.34 lesson:
  colours that carry meaning are withdrawn from decoration): green = clear/
  connected, red = fault, blue = accent/focus. Nothing else is red/green.
- **Type:** Noto Sans Display stand-in. Gauge value 84 XB, hero 54, headline
  44, tile title 29, row title 24, body/stat 15–18, eyebrow 14–15 spaced caps.
  Minimum on-screen text 14 (eyebrow/sublabels only, checker font
  floor); decision points and anything read moving ≥15.
  Captions shortened to fit (iDriveDeck v0.7.5-rc8 lesson).
- **Spacing:** 38px side margins, 12–16px gutters, 20px card radius,
  header 52px, footer key row fixed position/width on every screen
  (OwlDrive v2.23: keys keep place/width across pages).
- **Focus (controller):** exactly one focused element, visible in a still:
  3px accent ring + halo + lighter fill + tri-stripe spine. Rotate = reading
  order; Press = tap? equivalent (touch UNVERIFIED); Back = one level; Option = save report.
  Destructive/clear actions are never the default; scan is read-only.

## Touch (the maintainer, 21:02 — first-class, not optional)

- **Minimum touch target: 76 × 76 px** (≈13.5 mm at this panel's ~140 px/in),
  **primary actions ≥ 88 px tall**, gaps ≥ 10 px. Actuals (layout.py):
  launcher tiles 232×132, live-data cards 306×204, settings action
  rows 496×84, full-scan cells 96×76, Rescan 300×88, swatches
  124×84, Apply 392×88. Non-interactive
  status rows (AirPlay, foreign NBT-AAD) are **not** toggles and not tappable.
- Every action reachable by controller (proven) and by tap? if
  touch works; no hover-only flow. Tap? moves the same visible
  focus ring the controller uses (focus sync:
  tap? = focus + activate for tiles/rows if touch works; tap? on a value
  card focuses it, second tap? / Press opens graph). Swipe is not advertised
  (Phase 18 Fix2 C18-02): Boost paging has no Prev/Next tap
  targets, so Rotate pages and Press acts on the centre card;
  the 36-cell grid needs no scrolling.
- Footer on every screen names both inputs controller-first:
  `Rotate/Press/Back … · Tap? …` (Tap? = touch UNVERIFIED).

## Hero car (3 rounds, `rounds/`) — historical fallback drawing

Superseded as the hero by the Phase 12 sourced lineart (note at
end); this section describes only the programmatic fallback drawn
when that artwork is absent, and its likeness was later judged a
stylized grand-tourer profile, not the maintainer's exact pre-LCI F90
(HERO-JUDGEMENT.md). Original side profile, F90 proportions:
wheelbase ≈61% of length, long hood, cabin set back, short deck +
lip, Hofmeister kink (thick C-pillar), kidney sliver at nose,
swept headlight (intended pre-LCI cue, twin corona hint), M gill ahead
of front arch, character + haunch creases, quad exhaust hint, double-5-spoke
wheels with brake disc/caliper.
- **r1:** slab sides, low/long glass, small wheels, boost address hidden
  behind arc, 70px scan cells, square swatches, controller-only footer.
- **r2:** raised roof, shorter glass, bigger wheels, haunch creases, touch
  footers, 76px cells, rounded swatches, address clear of arc.
- **r3 (final):** shoulder volume band, darker glass, visible gill/mirror,
  swept headlight, taller kidney, lower door crease, taller chips/Apply.
Honest limit: it reads as a correct-proportion F90-profile sport sedan, not
a photo-exact render; the maintainer to judge against his car.

## Per-screen rationale / Phase 1 → Phase 2 simplification

- **Launcher:** tile descriptions deleted (2 lines → 0); icon+name+one stat.
  Word count roughly halved; tiles taller. "2 faults" chip replaces
  NBT-AAD foreign detection chip (status lives in Tools 266 face).
- **Boost:** target/IAT/gear clutter cut; two 84px numbers + Δ. Imbalance
  still visible as asymmetric arcs.
- **Full Scan:** Phase-1 scrolling list (31 hidden) → all 36 ECUs visible
  (Health Owl grid pattern), faults first-class red with codes
  (BDC `804415`, HU `B7F8E5`, known remaining faults). No scroll to answer
  "how is the car?"; fault detail via the 34-others row (no swipe claim, C18-02).
- **Live Data (new):** 6 values only vs MBoost's 9 gauges/31 signals and
  BoostDeck's 9 dials; bar + number (Sport Owl bar pattern), no dial needles
  to parse at a glance.
- **Tools (266) face:** AirPlay/NBT-AAD toggles removed → status-only rows
  (they run alongside, untouched); accent panel cut to 3 short lines;
  MTools named sole accent owner (merge-plan decision).

## Upstream cross-check (changelogs + screenshots read)

- **CalgonDD MLaunch/MBoost** (`docs/screenshots/mlaunch.jpg`,
  `mapps-mboost.jpg`; no CHANGELOG in repo — redesign guides instead):
  kept huge single number + bottom key row; simplified 9-tile grid and
  left app strip away. Freeze rule adopted: only a timer tick writes to
  screen, few writes/tick, never from button/page events
  (`source/docs/MBOOST_REDESIGN_GUIDE.md`).
- **iDriveDeck BoostDeck** (`images/boostdeck-circular-gauges.png`,
  CHANGELOG v0.7.6 larger circular gauges, v0.7.5-rc8 caption shortening,
  v0.7.18 five panel sizes 800×480–1920×720, v0.7.20 appearance palettes):
  kept circular gauge + saved units idea; dropped 9-dial density and its
  separate appearance system (MTools owns accent). Layout must stage per
  panel size; these mocks are the 1440×540 stage only.
- **OwlDrive Sport/Health** (`docs/img/sport.png`, `health.png`, CHANGELOG):
  kept all-units grid + fault detail (Health), value bars with peak marks
  (Sport, v2.18 dim peaks when not live), touch key row fixed place/width
  (v2.23), semantic colour withdrawal (v2.34), full-screen size from
  installer not assumed (v2.16), foreground-only reading (v2.17), keep last
  values on link loss instead of blanking (v2.30), one boost definition
  everywhere (v2.31). Not adopted: MOST/diagbridge transport (NBT-AAD
  coexistence rule), tape gauges (v2.34, unproven on real HU), yellow theme.

## HMI implementation notes (from Phase-1 audit docs)

- Two render routes exist upstream: RHMI menu pages (DescFile XML
  components/models, `updateModel`, action IDs) and full-screen QNX Screen
  renderer over iDrive. These mocks assume full-screen; menu-page fallback
  would lose the hero car/gauge arcs (image models only).
- Plugin = C++98, no exceptions; worker separate process; handlers change
  state only, 100 ms tick writes ≤3–4 model changes (freeze mitigation).
- Unique connector ID per plugin; accent via MTools only; foreground-only
  polling; gateway lease held during full scan (label it in UI when live).
- No QNX build possible on this box (no licensed SDP/framework libs) —
  mocks are design targets, not proof of renderability. Touch events in
  full-screen key row x316..1124 is proven by OwlDrive v2.23 on G30;
  design zone x180..1140 and menu-page touch on W20204I are unverified.

## Triple-check record

1. **Self-check:** all 5 final PNGs + phase1 + rounds verified exactly
   1440×540 (Pillow `Image.size`); every PNG viewed each round (r1/r2/r3 +
   final launcher/live re-viewed); one focus ring per screen; focus order
   = reading order; touch targets ≥76px as listed; no toggles on status
   rows; branding "MDeck Suite" throughout design/.
2. **Upstream cross-check:** above, with changelog/screenshot citations.
3. **Independent QA:** pending (later team) — screens, rounds, source and
   this rationale left traceable for it.

Unverified: on-car touch/focus sync, full-screen renderer fidelity, exact
36-ECU name list (mock labels; registry to confirm, KAFAS 0x5D), live data
values (mock), hero-car likeness to the maintainer's judgement.

## Extra states (r4/r5) + audits

- `06-scan-progress.png` — live grid fills in, faults appear in place
  (BDC/HU), current unit "asking…", Cancel focused, footer states gateway
  held / other apps paused (lease honesty). Faults listed while scan runs
  (OwlDrive v2.29).
- `07-fault-detail.png` — BDC detail, present-now, read-only, Save report
  focused; module list rows 96px (34-others row opens full list). Clearing never here.
- `08-boost-warning.png` — Δ3.6 amber centre ("Imbalanced / Right bank
  low"), asymmetric arcs; amber reserved for caution, red stays fault-only.
- `09-diagnostics-busy.png` — gateway/NBT-AAD busy: plain words, Wait/Back
  240×76, no queue-jumping (OwlDrive lease: busy ⇒ try again, no queue).
- **Contrast audit (WCAG ratio on panel):** text 16.7, muted 8.6, dim 6.4,
  accent 7.0, ok 9.9, fault 5.8, warn 10.0 — all ≥4.5 for text.
- **Touch audit:** smallest interactive target = full-scan cell 140×76;
  settings pitch 86; swatch 136×84; dialog buttons 240×76; tiles ≥236×202.
  Status rows non-interactive. Focus order per screen = reading order,
  documented in table above; tap syncs focus ring.
- Rounds: r1–r3 core screens, r4 extra states (fault cells corrected to
  BDC/HU, status dots semantic), r5 car chrome/skirt/spokes + final set.
  All 9 final PNGs viewed; sizes verified 1440×540.
- **r6:** ECU labels replaced with Team-1 registry short names
  (`docs/f90-ecu-registry.json`, 36 ECUs, KAFAS 0x5D, SRR×4, SPNM×2, PDC
  0x2C) — mock-label caveat retired for names; values still mock.

## Independent QA (Team 2B, r7–r9) — supersedes numbers above where they differ

Full record: `QA-UI.md` (claim table: 11 pass, 5 fixed, hero improved-but-
not-almost-exact, 2 minor fails remaining). All 9 final PNGs = r9,
1440×540, viewed; phase1 untouched.

- **r7:** hero car redrawn to F90 proportions (wheelbase 60%, tyre r70,
  roof ~30% of length, 3-box deck, thick C-pillar/Hofmeister hook, gill,
  mirror, twin-corona wedge, kidney recess, quad exhaust; tri-stripe skirt
  removed; stat pills → plain text). Focus fixed: 02/08 gain the one blue
  ring, fault/asking cells de-ringed to left state bars (03/06/07).
  Touch made honestly ≥76 as drawn: Rescan/Cancel 272×76, settings rows
  842×76, Apply 436×76, Save report 546×76 (were 58/74/56/64 with
  "expanded hit area" claims). Contrast fixed: fault (255,120,135) =
  7.09:1 panel / 6.54:1 fault fill (was 5.75/5.30); swatch labels on dark
  pills (were 2.49/3.26). Status rows un-carded + "Detection/status only ·
  status only".
- **r8:** taller greenhouse, lighter body, bigger mirror/gill/headlight,
  darker wheels. **r9:** steeper C-pillar/shorter rear glass, smoked
  headlight, kidney recess. Car now reads F90-profile sedan; still a
  stylized illustration, not photo-exact — almost-exact needs licensed
  3D/photo artwork, the maintainer to judge.
- Remaining known minors: 03 footer lacks Back hint, 07 lacks Press;
  red in tri-stripe/M Dark swatch is decorative (semantic rule exception);
  Live Data bars unscaled. Unverified: on-car touch/renderer/font/glare.

## Phase 3 (Team 2) — hero car, touch spec, screens 10–13

Phase-2 set backed up untouched in `phase2/` before any overwrite.
Re-render: `python3 src/render3.py` (launcher + 10–13; 02–09 unchanged
from Phase 2). Checks: `python3 src/check_ui.py` (geometry in
`src/layout.py`, the single source the checker reads).

### Hero car — 4 director rounds (`src/hero.py`, `rounds/p3r1..p3r4/`)

New technique, not more polygons: bezier-sampled outline (no Catmull
overshoot), gradient paint + sheen bands clipped to a body mask with arch
cutouts, gradient glass, 4× supersample inside the car layer. Proportions
from F90 dims: wheelbase 60.1% of length, height 29.7%, front overhang
17%, rear 23%, 20″ tyre Ø 14.3%. Original drawing; no logos/photos/traced
assets. Standalone: `hero-car.png`.

- **p3r1:** proportions right, but domed roof/curved windshield, fastback
  rear glass with invisible C-pillar, droopy pointy nose, cartoon-eye
  headlights, Rolls-like single kidney, floating mirror tag, slab
  taillight, neon outline, spokes merged.
- **p3r2:** flatter roof, straighter A-pillar, higher blunt nose, bigger
  smoked headlight, shorter kidney, slimmer taillight, bigger exhaust.
  Critique: C-pillar still blended into glass (fastback read), mirror
  still a tag, wheel pairs merged into 5 spokes, black lower band stark.
- **p3r3:** chrome-outlined rear window + painted C-pillar, rounded M
  mirror on a door stalk, spoke pairs separated (±11°), softer lower
  shade, trunk shut line. Critique: glass/paint values too close, kidney
  still Rolls-like, DRLs read as eyes, flat doors, boxy intake.
- **p3r4 (final):** darker glass vs paint-value C-pillar (Hofmeister hook
  now reads), foreshortened **twin kidney with double slats per side**,
  thinner hexagonal DRL signature + eyebrow, door sculpting band, shaped
  front intake with fin/splitter, M side gill, quad exhaust pair, double-
  5-spoke wheels with drilled disc + blue caliper. Verified at launcher
  size (`rounds/p3r4/hero-launcher-size.png`): kidney/DRL/gill/kink/
  exhaust all survive at 584px wide.
- Honest limit (corrected Phase 12, R-C12-3): stylized grand-tourer
  profile, not the maintainer's exact pre-LCI F90 and not photo-exact;
  likeness UNVERIFIED, the maintainer judges against his car. This drawing is
  now only the fallback when the sourced lineart is absent.

### Touch-zone rule (manifest §1 cross-check) — layout changed because of it

Proven: OwlDrive invisible-button key row x316..1124; BMW frame occludes
x<180; emulator taps >~x1140 dead. **Rule adopted: every interactive
target fully inside x180..1140, ≥76×76, primary ≥88 tall, gaps ≥10.**
Left rail (x38..182) and right rail (x1154..1402) are visual/status only,
labelled "Display only", no button affordance. Phase-3 launcher therefore
re-gridded: hero panel left (non-interactive), 6 tiles 232×132 in
x662..1140, status rail right. Phase-2 screens that violate the zone are
**flagged car-verify, not silently kept** (checker output in QA-UI.md):
worst are Phase-2 launcher Live Data/Tools tiles (fully >x1162),
full-scan outer columns + Rescan, settings swatches/Apply, scan Cancel.
Wide rows/cards partially outside (settings rows, fault rows) have centre
+ majority inside = lower risk. Remediation if car-verify fails: re-grid
03/05/06/07 into x180..1140 like the Phase-3 screens (full-scan would go
8 cols × 5 rows or paged Prev/Next keys); do not ship controller-only.

### Touch interaction spec (every screen)

Shared rules: **tap? = focus + activate if touch works** (touch
UNVERIFIED beyond proven key row x316..1124; same visible ring the
controller uses; rotate then moves from the tap?-selected item — one
shared focus, never two). **Long-press is never the only path** to
anything; where offered (hold peak on Boost) tap?/Press does the same. **Swipe is not
advertised** (C18-02): no Prev/Next tap targets exist on the
paging screens, so no footer/body copy claims it; Rotate pages
02/08 and Press acts on the centre card.
**BACK** always one level / cancels; never destructive, never exits to a
dead end; on launcher BACK returns to BMW home. **Driving vs parked:**
gauges/scan/live are read-only while moving (tap? = page/hold only, no
write, no arm); Launch arm, Strobe start, service reset, clear faults,
update check/install are parked-only — while moving those buttons render
disabled with the reason ("park to enable"), not hidden. Destructive/
clear is never default focus and never one tap?.

| Screen | Tap? | Paging | Long-press | Focus default | BACK |
|---|---|---|---|---|---|
| 01 Launcher | tile opens | — | none | Gauges | BMW home |
| 02 Boost | centre = hold peak | Rotate pages (no Prev/Next tap targets, no swipe claim) | hold peak (= tap?/Press) | centre card | home |
| 03 Full Scan | ECU cell opens detail; Rescan | — (36 cells visible) | none | ECU1 (Rescan last) | home |
| 04 Live Data | card = graph | — | none | Oil | home |
| 05 Tools | row/swatch/Apply | — | none | Accent (Apply primary, not default) | home |
| 06 Scan progress | Cancel | — | none | Cancel (only focusable) | stop scan |
| 07 Fault detail | module row; Save snapshot | 34 others row opens full list | none | BDC | scan |
| 08 Boost warning | centre = log event | Rotate pages (no Prev/Next tap targets, no swipe claim) | log (= tap?/Press) | centre card | home |
| 09 Diagnostics busy | Back / Retry later | — | none | Back | home |
| 10 Launch | mode chip; Arm (parked); Reset | — | none | selected mode chip (never Arm) | home |
| 11 Strobe | Start explain-only until parked; Back | — | none | Back (gate blocked) | home |
| 12 Service | row opens | — | none | Save diagnostics | home |
| 13 Updates | Check now explain-only; Back | — | none | Back (Check now never default) | home |

### New screens 10–13 (same system, targets in design zone x180..1140)

- `10-launch.png` — parked setup: 0–60/¼-mile chips 256×88, Arm 360×88
  primary, Best + live speed visual. Arm disabled while moving (spec).
- `11-strobe.png` — gate state shown blocked: Gear D ✗ / Speed ✓ /
  Lights ✓, Start disabled "park to enable", focus on Back, pattern
  preview visual-only, hand-back automatic. No start while moving.
- `12-service-tools.png` — Save diagnostics / Pull logs / Service reset /
  Clear faults rows 912×76; clear/reset labelled confirmed steps, never
  default focus.
- `13-updates.png` — MDeck + Android Auto (foreign, detection/status only)
  versions, Check now parked-only, rollback kept, nothing installs
  while driving.

### Accessibility (mechanical, `src/check_ui.py`)

Contrast computed for all 30 text/background pairings in use: **all pass**
body ≥4.5:1 and large ≥3:1; worst is dim-on-panel-focus 5.79:1, accent
6.41:1, fault 6.47–7.09:1, text 15.26–18.45:1. No palette change needed.
Touch: all Phase-3 targets ≥76×76 (min 152×88), primaries ≥88, gaps ≥10,
all inside x180..1140. Word counts: launcher 55, launch 31, strobe 27,
service 26, updates 29. Full checker output in QA-UI.md.

Unverified: on-car touch in x180..1140 beyond the OwlDrive key row
(in-page targets still need car/emulator proof), swipe, renderer, glare,
hero likeness (the maintainer). Nothing installed on car, no push.

## UI cycle 2 (Team 2) — hero p3r5–p3r7 + re-grid 03/05/06/07

Director review of p3r4: kidney/DRL/gill/quad exhaust read, but roof too
domed/tall, glasshouse too upright, rear deck too long/high, generic luxury
sedan at launcher size. Re-render: `python3 src/render4.py` (hero +
launcher + 03/05/06/07; other screens unchanged). Originals remain in
`phase2/`. Each round viewed full (1440×540) + launcher size (car 584px
wide, `rounds/p3rN/hero-launcher-size.png`).

### Hero rounds

Proportions moved, not just details: cabin back, roof down, glass shrunk,
so dash-to-axle/hood carries the F90 read. Final (local 1000×300): hood
cowl x676→nose x982 = 306 (was 277), decklid tail→C base x235 = 205 (was
232) and lower, roof y≈34 flat x385–542 (was y24 domed), glass base
x300–656 height ≈88 (was 366×~104), belt/shoulder y≈146 with one dominant
crease taillight→handles→headlight tip (highlight + groove), A-pillar
rake faster (top x542, base x656), headlight long swept wedge rear tip
x796 over the arch, front intake wide trapezoid + diagonal fin + splitter.

- **p3r5:** direction right, overshot — C-pillar became a fastback sail,
  roof chopped with sharp corners, nose/headlight squished, shoulder a
  ruler line, black door slab.
- **p3r6:** balanced back (roof up slightly, softer corners, longer rear
  glass, taller headlight, softer shoulder, lighter paint). Critique:
  C-pillar still a light flat sail, door slab remained, mirror an oval.
- **p3r7 (final, `hero-car.png` + launcher):** C-pillar thinner and
  paint-value dark with outer-edge highlight, side glass extended rearward
  (Hofmeister hook retained), door slab replaced by sculpt creases,
  angular M mirror, intake grid slat removed. At launcher size kidney,
  hex DRL, gill, kink, shoulder, quad exhaust all survive; silhouette is
  long-hood / short-deck / low-flat-roof, no longer domed-upright.
- Honest limit unchanged in kind: stylized illustration, not photo-exact;
  almost-exact still needs licensed 3D/photo artwork. the maintainer judges.

### Re-grid into design zone x180..1140 (was CAR-VERIFY)

All targets now fully inside x180..1140, ≥76×76, primaries ≥88, gaps ≥10;
left/right rails display-only, labelled. Design system unchanged (palette,
type, focus ring, footer). Checker keys renamed `(phase3)` so zone/size
failures are hard FAILs, not flags.

- **03 Full Scan:** all 36 ECUs kept on one screen — 9×4 cells 96×76 at
  x196..1140 (narrower cells, same height), summary panel + Rescan
  300×88 bottom bar, counts in left rail. Footer gains Back hint.
- **06 Scan progress:** same grid; Cancel 300×88 bottom bar (sole target
  while scanning, per spec); progress/gateway in rails + summary.
- **05 Tools:** rows 496×76 x196..692 (status rows still non-tappable,
  un-carded), accent panel x706..1140, swatches 124×84, Apply 392×88.
- **07 Fault detail:** detail card x196..640, Save report 388×88, module
  rows 478×96 x662..1140, right status rail. Footer gains Press hint.
- Still flagged (out of this cycle's scope, not hidden): 04 Live Data
  outer cards and the historical Phase-2 launcher entry in the checker.
  02/08/09 already passed. Next re-grid candidate is 04.

Checker (`python3 src/check_ui.py`, exit 0): 03 PASS (37 targets, min
96×76), 05 PASS (7, min 124×76), 06 PASS (300×88), 07 PASS (4, min
388×88), launcher/10–13 PASS, contrast all 30 pairings PASS (worst
dim-on-panel-focus 5.79:1). Full output in QA-UI.md. All 14 PNGs
1440×540, viewed. Unverified: on-car touch beyond OwlDrive key row,
swipe, renderer, glare, hero likeness (the maintainer). Nothing on car, no push.

## UI cycle 3 (Team 2) — re-grid 04 Live Data + checker overlap fix

QA verdict addressed: 12/13 touch PASS, 04-livedata FLAG (outer cards
x38..478 / x950..1390, outside design zone x180..1140). Hero kept at p3r7,
untouched (`hero-car.png` md5 `46b3ca843106e13c0b4c473dbd173232`,
launcher `9c274863328bd65ab1f24dbd1be49abd`, both unchanged this cycle).
Re-render: `python3 src/render5.py` (04 only). Old 04 preserved
byte-identical in `phase2/04-livedata.png`.

- **04 re-gridded:** 6 cards 306×204, 3 cols × 2 rows at x196..1140
  (x = 196/515/834, 13px column gaps; y = 64/282, 14px row gap), all
  ≥76×76, focus default Oil (one ring). Left rail (Warm / oil temp /
  6 values) and right status rail (Oil, Boost, Mode read-only) are
  display-only, labelled, no button affordance — same pattern as
  03/05/06/07. Values unchanged (Oil 104, Coolant 96, Boost 18.4,
  Oil pressure 4.2, Intake air 31, Gearbox 88). Footer now
  Tap graph · Rotate value · Press graph · Back home.
- **Bars scaled** (retires QA minor #18): each bar is 0-based with the
  full-scale labelled under it (Oil/Coolant/Gearbox 150 °C, Boost
  30 psi, Oil pressure 8 bar, Intake air 80 °C); fill = value/full-scale.
- **Checker strengthened** (`src/check_ui.py`): old gap logic required
  `gx>=0 or gy>=0` and `gx,gy > -76`, so pairs overlapping in both axes
  — and wide stacked rows with a <10px vertical gap — were silently
  skipped. `pair_issues()` now tests positive-area overlap first
  (containment included; touching edges = gap 0), then tight gaps for
  every non-overlapping pair. Negative self-test built in (also
  `python3 src/check_ui.py --self-test`): overlapping pair, contained
  target, wide rows 5px apart, and touching edges must all be flagged,
  13px gap must be clean; self-test failure fails the run. Mutation
  proof (throwaway copy, 04 column pitch 319→200): checker reports
  `Oil/Coolant overlap 106x204` etc., `RESULT: FAIL ['04-livedata']`,
  exit 1.
- **Checker scope cleaned:** `layout.py` TARGETS now holds current
  screens 01–13 only, in order (historical phase-2 launcher entry
  retired; preserved in `phase2/` and the cycle-2 QA output). No
  FLAG/car-verify status remains — any undersize, overlap, tight gap,
  or out-of-zone target on any of the 13 screens is a hard FAIL.
  Word counts now cover all 13 screens (04: 43 words).
- **Result:** `python3 src/check_ui.py` exit 0 — touch 13/13 PASS
  (04 min 306×204, overlaps none, gaps none, outside zone none),
  contrast 30/30 PASS (min 5.79:1 dim on panel-focus), self-test PASS.
  Verbatim output in QA-UI.md. All 14 PNGs 1440×540; 04 viewed full
  size (one focus ring, scaled bars, rails display-only).
- Unverified (unchanged): on-car touch beyond the OwlDrive key row,
  swipe, renderer, glare, hero likeness (the maintainer). Nothing on car, no push.

## Phase 4 (Team 2) — Windows installer UX + HU first-run + hero polish

Re-render: `python3 src/render6.py final` (rounds `p4r1|p4r2|p4r3`,
fix round `p4fix`; final byte-identical to p4fix, superseding p4r3).
Checks: `python3 src/check_ui.py`.
Nothing on car, no push, no logos/photos; hero still original drawing.

### Installer mocks 14–20 (1280×800 desktop, same design system)

Left step rail (Check car → Review changes → Backup → Install → Verify,
display only) + fixed footer buttons: Back 240×80, secondary 224×80,
primary 380×80 filled accent with dark label (7.75:1; white on accent
would fail, so it is never used). Few words, plain language, one
primary per screen, destructive never default-focused.

| File | Screen | Primary / focus |
|---|---|---|
| `14-installer-inventory.png` | Check the car first (example train, nothing checked yet): hashes/inventory gates, CLI slim/full choice, NBT-AAD foreign + foreign untouched | Review changes |
| `15-installer-dryrun.png` | Review plan — choices are CLI flags: default 11 apps 260–270 table, each optional/extra its own risk row (271/272/105 personal-only, 274 alternative, 112/118 writes), 273 absent, NBT-AAD untouched | Print plan (default) |
| `16-installer-backup.png` | Backup first (example, not verified yet): rollback Not ready, Start locked until backup verified | Back (default) |
| `17-installer-progress.png` | 62% (example state), 11 apps 260–270, step list, Back locked while writing | Cancel safely |
| `18-installer-verify.png` | Example copy verified, not car-proven, 11 apps 260–270, NBT-AAD foreign/foreign untouched, backup kept | Done |
| `19-installer-rollback.png` | Put it back? 11 apps (260–270) out, replaced folders back via manual SSH, no confirm screen, NBT-AAD foreign untouched | Keep MDeck (focused) |
| `20-installer-gate.png` | Fail-closed: found NBTevo_X00000X (example) vs needs W20204I / V20153I, nothing changed, 3 next steps, don't rename files to force it | Close |

Mock data (Phase 4 fix round, `rounds/p4fix/`): allocation now matches
framework `installer.APPS` + `docs/v1-manifest.md` §2 exactly — default
set 11 apps on 260–270 (260 Gauges, 261 Shift, 262 Warm-up, 263 Launch,
264 Fault codes, 265 MStrobe, 266 MTools, 267 MService, 268 Save
diagnostics, 269 Sport, 270 RoadJet); 271 AirPlay personal-only (GPL, explicit opt-in, full only), 272 Tune
personal-only pick exactly 1 of 3, 273 Updates absent, 274 M Apps optional alternative (never with 260-263/265).
All five legacy clashes are named with both parties (243
MStrobe/DeckAppearance, 244 MHybrid/SportDeck, 246
SaveDiag/ID6FullSportDeck, 247 MTools/ID6FullDPFDeck, 248
Airplay/ID6FullDeckAppearance). NBT-AAD/foreign are untouched
on every screen, never retiring; OwlDrive HealthOwlFS is the 264 default app. Remaining illustrative state, labelled
or generic on screen: inventory contents, 62% progress, gate found
string `NBTevo_X00000X` ("FOUND (EXAMPLE)"); backup size is no longer
invented ("size measured on copy").

### HU first-run onboarding 21–25 (1440×540)

Every target inside design zone x180..1140 (proven key row x316..1124 only), ≥76×76, primary 360×88, gaps
≥10, one focus ring, footer names Tap?/Rotate/Press/Back on every
screen, rails display-only. Progress dots + step rail (n/5).

- `21-onboard-welcome.png` — hero car, 11 apps in My Vehicle 260–270
  (concept guide; 274 is the M Apps alternative, never with 260-263/265), 36 ECUs, Android
  Auto untouched, Skip guide / Start (focused).
- `22-onboard-touch.png` — tap demo tile 444×180, unfocused
  (first in focus order; Next is the default focus), touch +
  controller both explained ("ring follows your finger", Press = tap?).
- `23-onboard-scan.png` — first scan (example), gateway not checked yet,
  read-only, known faults may show; Later (default focus) / Run first scan
  (primary, unfocused, parked; no scan-duration claim).
- `24-onboard-accent.png` — swatches 296×144, MTools (266) sole owner named,
  white inner outline + tag = selected, blue outer ring = focus (M Dark default),
  blue spine = primary, no HU fill; Back / Use accent (primary, not default).
- `25-onboard-done.png` — guide done (example), Gauges first (260),
  rollback kept (no Updates app; 273 absent), Accent again /
  Open Gauges (focused).

### Iterations (director review, contact sheets in each round)

- **p4r1:** both sets rendered + viewed. Critique: ✓ glyph is tofu in
  Noto Sans Display (boxed), dry-run "now" numbers fault-red (semantic
  rule: clash = caution, not fault), repeated "renumbered" word, gate
  screen empty bottom + no reassurance, rail footer wrong on
  progress/verify/rollback, accent focus spine striped the swatch,
  scan screen sparse.
- **p4r2:** tofu removed (words carry state), amber now-numbers, rail
  footer per state + "NBT-AAD foreign / Detection only" in rail, gate
  reassurance card, Back-locked label, ring-only swatch. Critique:
  step circles showed "Passed" text (sed over-reach), scan note
  clipped under Later button, swatch preview inset read as hamburger.
- **p4r3 = final:** step numbers restored, scan note moved clear,
  preview inset removed. Final screens viewed full-size (gate, dry-run,
  accent) + contact sheets both sets.

### Hero car polish (variant 2, `rounds/p4-hero/`)

One more round only where genuinely improvable: shorter/calmer kidney
outline + dimmer slats, DRL hexagons thinner/dimmer with centre pupils
removed (less cartoon-eye), thinner eyebrow, mirror stalk widened to
meet the door. Compared side-by-side at launcher size (584px) and full
1440×540 vs p3r7: v2 is marginally calmer at the nose and no worse
anywhere, so v2 is now the default in `src/hero.py`
(`render_car(..., variant=2)`; `variant=1` = p3r7, preserved in
`rounds/p4-hero/hero-car-p3r7.png` + `01-launcher-p3r7.png`).
`hero-car.png` md5 `2f0ce0cd24f37d2782a64a63883f0332`,
`01-launcher.png` md5 `bf2524c811d66bebdeeb18d17440ef4e` (re-rendered
with v2; tiles/geometry unchanged). Honest limit unchanged: stylized
illustration, not photo-exact; the maintainer judges against his car.

### Mechanical checks extended

`src/layout.py` + `src/check_ui.py` now also check: onboarding targets
(design zone x180..1140; proven key row x316..1124), installer targets (≥64, primary ≥72, gaps ≥10, 32px
window margin), exact PNG dimensions for all 26 final files (01–25 +
hero-car, parsed from PNG headers), 2 new contrast pairs (primary
label/sub on accent), word counts for all 25 screens. Result:
**HU touch 18/18, installer 7/7, dims 26/26, contrast 32/32
(min 5.79:1), self-test PASS, exit 0.** Verbatim output in QA-UI.md.

Unverified: installer is a mock (no Windows build; inventory contents,
62% progress and gate found-string are example state, labelled/generic
on screen), on-car onboarding touch/renderer, hero likeness (the maintainer).
Nothing on car, no push.

### Phase 4 fix round (p4fix) — mock data vs allocation

Independent QA: mechanical PASS, mock data FAIL. Fixed in
`src/render6.py` + `src/layout.py` word strings, re-rendered
`rounds/p4fix/` (12 PNGs + 2 contact sheets, viewed; dry-run also
full-size, no clipping) and final (byte-identical to p4fix, cmp-checked
12/12). Changes: 14 clash list corrected to 243·244·246·247·248 (was
"243–248 in use") + OwlDrive named foreign; 15 table rebuilt (was
MLaunch 243→260 … Health/Sport Owl retiring) to the 11-app 260–270
default set with replaces/clash per row and 271/272/273/274 status
lines; 16 invented "84 MB" and "connectors 243–248" removed; 17/18/19
"260–274" → "11 apps · 260–270" (273 absent; 274 optional alternative);
18 "open MDeck" → "open Gauges (260)"; 20 gate needs W20204I / V20153I
(both accepted trains, was W20204I-only) with found string labelled
example; onboarding 21 "one home" → "11 apps in My Vehicle, 260–270",
22 tile → entry, 23 "about 20 seconds" removed, 24 MTools (266),
25 Updates/Open MDeck → rollback kept/Open Gauges. Checker re-run:
**ALL CHECKS PASS** (HU touch 18/18, installer 7/7, dims 26/26,
contrast 32/32, self-test PASS, exit 0); verbatim output in QA-UI.md
Phase 4 fix. Geometry/targets unchanged, so touch/contrast results are
unchanged; word counts rose on installer screens (dry-run now carries
the full allocation table).

## Phase 5 (Team 2) — emulator-ready specs, motion, day/night, focus, hero pack

New: `SCREEN-SPECS.md` (generated by `src/gen_screen_specs.py` from
`layout.FOCUS`, so spec and checker cannot drift), `states/` (10 state
renders, `src/render7.py`), `hero-judgement/` (contact sheets + README).
Nothing on car, no push, no logos/photos; AirPlay/NBT-AAD status-only.

- **Screen specs:** all 25 screens with data bindings to exact framework
  names (`f90logic.BankBalanceMonitor/BalanceReading/ScanPlan/ClearFlow/
  StrobeGate/VehicleGate`, `scan.ScanEngine/ScanReport`,
  `collector.SharedCollector/DiagnosticsBusy`, `lease.GatewayLease`,
  `input.KeyRow/classify_swipe`, `installer.build_plan/Plan/Refusal`,
  `registry.ECUS/select`), element tap=Press actions, refresh/tick rules,
  and a 25x5 loading/stale/error/busy/gate-blocked matrix (N/A only with
  reason). Framework GAPs named, not invented: launcher status feed,
  boost centre channels, settings rows, LaunchTimer, update logic,
  onboarding state.
- **Freeze/tick:** 100 ms tick, budget 3 writes/tick whole app, handlers
  set flags only, cache unchanged, round-robin, settle 1500 ms, quiet
  400 ms, stale -> `--` (boost 3 s, strobe witness 2 s, clear snapshot
  120 s/confirm 60 s/gate 5 s). Citations in SCREEN-SPECS.md.
- **Motion:** instant page swap after settle, one-write focus moves, no
  fade/slide/spinner/full-screen flash; reduced-motion = same design
  minus any decorative transition, identical outcomes, fewer writes.
- **Night/day:** night palette unchanged (contrast 32/32, min 5.79:1),
  follows iDrive brightness, no own override. Day glare palette added
  (light bg/panel, darker semantic colours, white-on-accent primary
  day-only), contrast re-checked mechanically **day 32/32, min 4.70:1**;
  renders `states/01-launcher-day.png`, `states/02-boost-day.png`.
  Day/night switch signal on W20204I unverified -> night always until
  proven or manual Tools choice; MTools still sole accent owner.
- **Focus maps:** `layout.FOCUS` per screen (rotate order clamped, no
  wrap; default; declared disabled with reason; BACK destination).
  Checker validates completeness/no-traps/touch parity + status-only
  rows never targets, with negative self-tests: **focus 25/25 PASS**.
  Exceptions declared: 11 Start disabled (focus Back), 17 Back locked
  (Cancel safely sole escape); state variants moving the default
  (10 moving -> Reset, 23 busy -> Later) spec'd for emulator re-check.
- **State renders (10, viewed, iterated):** boost loading/stale/day,
  livedata stale, fullscan partial (no-answer amber, not-asked dim,
  partial labelled), launch gate-moving (Arm disabled, focus Reset),
  service busy (progress, rows inert, BACK waits), launcher day
  (icons redrawn in day ink — night white details vanish on light),
  installer no-car + install-error (Close focused, backup kept, rail
  footer corrected). All exact dims checked.
- **Hero judgement pack:** `hero-judgement/contact-rounds.png`
  (p3r1/p3r4/p3r5/p3r6/p3r7-v1/v2) + `contact-launcher-size.png`
  (v1/v2/day in situ) + README with honest likeness notes and the maintainer's
  options (accept stylized / licensed 3D / own photo) incl. licence
  implications. Still stylized, **not photo-exact**; recommendation
  ship v2, own-photo route if he wants his exact car.
- **Checker:** HU touch 18/18, installer 7/7, dims 26/26, night
  contrast 32/32, focus 25/25, day contrast 32/32, state dims 10/10,
  self-test PASS, exit 0. Verbatim output in QA-UI.md Phase 5.
- Unverified: on-car/emulator touch + key height, swipe, renderer,
  glare, day/night signal, DID scalings, alert threshold, hero likeness
  (the maintainer). Triple-check vs CalgonDD guides / iDriveDeck + OwlDrive
  changelogs in SCREEN-SPECS.md.

## Phase 6 note (2026-12-13/14)
Checker then: contrast 36/36 night, 32/32 day, focus 25/25, state focus 99/99 (historical; day contrast is 36/36 now). Earlier 32/32 lines above are historical. See QA-PHASE6-UI.md, HERO-JUDGEMENT.md (likeness UNVERIFIED).

## Phase 7 note (final polish)
Delivery gallery: `gallery-contact-sheet.png` + `GALLERY.md`
(`src/gen_gallery.py`). Terminology aligned to user-guide/manifest:
Launch modes 0-100 / 100-200 km/h (not 0-60 mph), 270 RoadJet,
271 AirPlay personal-only (GPL, explicit opt-in, never Ready),
272 Tune personal-only pick 1 of 3, 273 absent (no invented
1.0/Stable/last-check; version from bundle), 274 M Apps alternative; launcher
tile Service (not Tools), 11 MStrobe. Hero v3 (door ratio, thicker
C-pillar, shorter headlight, smaller kidney) — stylized, likeness
UNVERIFIED, the maintainer judges (HERO-JUDGEMENT.md). Checker now also guards
terminology/allocation + gallery: **ALL CHECKS PASS (HU touch
18/18, installer 7/7, dims 26/26, contrast 36/36 night, focus
25/25, state focus 99/99, hero band PASS, day contrast 32/32,
state dims 10/10, terminology/gallery PASS, self-test PASS)**.
Full before/after log: QA-PHASE7-UI.md. Earlier phase lines above
are historical where they differ.

## Phase 9 note (executable emulator + write flows)

the maintainer direction: build, don't go read-only. `src/emulator_phase9.py`
tap-throughs 25 screens + 10 states and 19 write-flow frames
(`emulator-phase9/write-flows/w01-w19`: fault clear, MStrobe
ready/running/STOP, exhaust flap, xDrive, service reset, accent/tools
writes, launch arm/result, tune 272 identify/confirm/write) against
mock ECUs with confirm prompts + Park/speed witness; first-run
rehearsal 13 frames, mock total 295 s. Mock-tested, not car-proven.
AirPlay GPL-separate status-only, NBT-AAD untouched. Detail:
`QA-PHASE9-UI.md`.

## Phase 10 note (bundle-truth UI + payload resources)

Supersedes allocation wording in earlier phase sections above where
they differ. Bundle truth at the time (superseded; exact version now derived from dist at runtime): default 11 apps 260-270 with
menu text Gauges/Shift/Warm-up/Launch/Fault codes/Strobe/Tools/
Service/Save diagnostics/Sport/RoadJet; 264 Fault codes is
HealthOwlFS (OwlDrive, gateway/ENET needed, no cable-free scan);
271 AirPlay optional (GPL receiver + source in bundle); 272 Tune
pick 1 of 3; 273 Updates absent; 274 M Apps optional alternative
(never with 260-263/265); extras 105/112/118. Installer screens
14-19 and onboarding 21/23/24/25 + Tools 05 re-rendered to that
truth (screenshot-reviewed; before-copies in rounds/p10-before/).
The real installer is installer.py CLI (hash verify, dry-run,
synthetic install/rollback, --apply refused; car copy is the
the maintainer-gated SSH step in INSTALL.md) - screens 14-20 are its UX mock,
not a Windows/USB installer. HU screens 01-13 remain the native
MDeck design target (twin-bank, 36-ECU), not shipped upstream menus.
Payload resources ready for the builder in payload-resources/
(mtools-picture.png 378x243, menu previews 59000, accent
prescription, DescFile/pak audits) - NOT in the bundle yet;
integrating changes hashes. Detail: docs/phase10-ui.md.

## Phase 10 fix round (audit C UI/docs)

All 25 screens + 10 states re-rendered and screenshot-reviewed
(before-copies rounds/p10fix-before/). Installer 14-20 + refusal
states then stated the then-current bundle (superseded; sizes now runtime-derived),
per-app/group sizes, free-space check, installer.py CLI dry-run +
manual SSH copy (ENET, temporary SSH, gateway-ip.txt, chmod 755,
sha256 read-back, volume-knob restart), optional selection
(271 GPL explicit opt-in, 272 pick exactly 1, 274 instead of
260-263/265, extras 105/112/118 writes), refusal reasons (train,
framework hash, foreign clash, diagbridge) and not-car-proven
verify. Onboarding/HU then stated the exact-36 seed as future
(superseded: seed shipped, units.prefs), 260 single-bank limit, 265 gates OFF, guide/native
concept labels, example values, hero illustration caption,
status-only not-tappable rails/rows, day concept at 10:43 with
switch trigger TBD. Focus defaults are never the clamped end on HU
screens (checker-enforced); 13/09/10-gate default Back.
Checker guards extended (required/forbidden words, state words,
render-source phrases, focus-hostile). User guide rewritten to
bundle truth. Remaining: native screens/day palette/guide are
concept until SDP build; hero likeness the maintainer's call; touch
UNVERIFIED; HealthOwlFS first-open and 0/11 car proof pending.

## Phase 10 FIX2 (re-audit C: 9.3.x slim/full relabel)

Supersedes bundle-truth wording in earlier Phase 10 sections above.
Screens/checker/gallery/guide now carry 9.3.x slim/full truth:
slim 8.9 MB default-only, full 18.7 MB with personal-only optionals,
default 11 apps 260-270 = 67.0 MB; exact-36 seed shipped
(units.prefs in HealthOwlFS 264, registry presentation still native
concept); 265 menu text Strobe (parked only), gates OFF;
271/272/105 personal-only (full only, --allow-personal-only, none in
slim); verify .zip.sha256 sidecar before extracting/running;
gateway-ip.txt stamped except HealthOwlFS/ExhaustOwl keep auto
(gateway auto-discovery). Screens show version generically (9.3.x);
check_ui.py reads bundle-manifest.json from the dist slim/full zips
at runtime (design/src/bundle_truth.py) and fails on family/size/
menu/personal-only/gateway-auto/seed drift instead of hard-coding.
Detail: docs/phase10-ui-fix2.md.

## Phase 11 note (day completeness, state coverage, checker depth)

Supersedes day/state coverage wording in earlier sections. Day palette
is now shown for all 25 screens (`states/*-day.png`, contact sheet
`states/day-contact-sheet.png`): 01/02 hand-built, 03-25 palette-swap
renders (`src/render_day.py`) re-running the night screen functions
with day colours, so geometry/text/focus are identical by construction;
clock 10:43, footer/tag "Day concept · switch trigger TBD" (trigger
still undecided). State renders 10 -> 38 (25 day + 13 state); new
states (`src/render_states11.py`): 11-strobe-ready (Start enabled,
Back default), 13-updates-explains, 18-installer-firstopen (per-app
260-270 checklist, 264 unproven), 20-installer-foreign (foreign
connector/diagbridge refusal, do not delete), 23-onboard-scan-busy
(Run disabled, Later default). Installer rail now carries slim/full
entry counts (120 / 215 entries) and 15 subtitle default file count
(106 files), cross-checked against the dist zips at runtime; dry-run
table text raised 14 -> 15px, grid fault codes and swatch labels
12 -> 13px (font floor 13px, checker-enforced). Checker extended:
grid completeness vs registry (36 labels/cells/addresses incl
0x12/0x13/0x5D), focus-ring sampled pixels night+day (exactly the
declared default rendered focused, 50/50), day contrast parity
36/36, bundle entry/file counts, day declared-words completeness,
touch floor-margin report (45 targets exactly 76px tall, 12 primaries
exactly 88px; 03 grid remains thinnest by design, C-17). Before
copies in `rounds/p11-before/`. Hero unchanged: stylized illustration,
likeness UNVERIFIED, the maintainer judges. Detail: docs/phase11-team2-ui.md.

## Phase 11 FIX note (UI/docs truth, audit C)

Supersedes earlier allocation/default wording wherever it differs;
stale prose above was also corrected in place so an implementer
reading any section gets current truth. Bundle truth is derived
from the dist slim/full zips at runtime by `check_ui.py` (family,
rounded sizes, entry/file counts, menu text, personal-only set,
gateway-auto exceptions, seed, gates); screens show the family
generically and the user guide carries the exact
version/filenames/byte counts, so a bundle bump fails the checker
until relabelled. Current truth: slim default-only, full with
personal-only optionals; default 260-270; 264 HealthOwlFS exact-36
seed shipped; 265 Strobe (parked only) gates OFF; 271/272/105
personal-only; 273 absent; 274 M Apps alternative never with
260-263/265; 112/118 separate write opt-ins. Installer selection
is explicitly CLI flags: screen 15 draws no tick boxes, each
optional/extra is its own risk row, default focus Print plan.
Safe defaults: 10 selected mode chip, 16 Back with Start locked
until backup verified (no Ready before verified), 23 Later.
Focus language: blue outer ring = focus, installer blue fill =
primary (PC wizard only; HU primary dark + blue spine, no fill),
white/dark inner outline + tag = selected (24 default M Dark,
Use accent primary but not default). Status-only AirPlay/foreign NBT-AAD rows are inset amber-spine strips, never tappable/focusable,
never Ready. Mock/example labelling is headline-level where
values are examples; day footers keep the night truth footer plus
"Day concept · switch trigger TBD". Hero remains a stylized
illustration, likeness UNVERIFIED, the maintainer judges.
Detail: docs/phase11-fix3-ui.md. Before copies:
rounds/p11fix-before/.

## Phase 12 note (Team 2 UI: HU primary-fill truth + installer rail)

Supersedes earlier focus-language wording. Upstream DescFile evidence
(43 files, 1,034 buttons: id/action/text/selectAction/imageModel/model
only, no fill/colour/primary attribute; blank image 58261 over dark
pak tiles; MTools accent recolours knob-ring/Active-frame outlines
only) means an HU primary renders dark, not blue-filled (R-CD-1).
HU primary is now dark tile + blue left spine on every HU screen
(03/05/06/07/10/11/13/21-25, dim spine when disabled); installer
installer blue fill = primary is PC-wizard-only (14-20, dark safety
exceptions 16/17/19). Installer step rail previous steps are panel2,
never green-done on example screens (R-CD-2); 18 Verify is active.
Checker: primary-fill pixel guard + rail-green guard + unqualified
blue-fill phrase guard, all with negative self-tests. Detail:
docs/phase12-team2-ui.md. Before copies: rounds/p12-before/.

## Phase 12 fix2 note (audit C C12-02..06 + lows + NBT-AAD foreign)

Supersedes earlier wording wherever it differs. Bundle truth
9.3.17-rc1: slim 8,913,996 B (120 entries), full 18,689,911 B
(215 entries), default 67.0 MB / 106 files; installer rails + 13
carry the exact version, gallery/current docs exact bytes,
checker fails on a bump until relabelled.
Design zone x180..1140 is inferred, NOT proven touch; proven key
row x316..1124 only, 49/92 HU targets extend outside it, touch
beyond it UNVERIFIED (C12-02). Focus order is spatial reading
order everywhere (03 ECU1 default/grid then Rescan; 05 Accent,
swatches, Cluster, Diagnostics, Apply; 07 BDC default; 21/22/25
primary-right default-last exception; installer Tab wraps)
(C12-03). Mock green no longer asserts live state at headline/
rail/button level; amber/example instead, green only inside
headline-labelled example results (C12-04). Font floor 14px,
decision points >=15px, disabled muted + amber reason; contrast
36/36 is palette arithmetic, not legibility proof, glare/
arm-length UNVERIFIED (C12-05). Installer concept buttons name
the CLI/manual equivalent (Print plan = CLI prints diff, no
printer; Change folder/Start/Stop/Copy/Restore manual, no GUI,
no backup-check state machine in CLI) (C12-06).
Terminology: 05 Tools (266) native Settings face; Live Data/Home
no connector; 12 Service, file 12-service-tools.png; KOMBI=
cluster, HU=head unit, AMP=amplifier; RoadJet one word; 06
KAFAS no-answer matches 03-partial; clocks labelled ex.
NBT-AAD foreign: Android Auto via NBTApps, detection-only/
status-only, never installed/updated/removed/renumbered by
MDeck, no second AA path, no HUD/cluster sender. Checker guards
all of the above with negative self-tests.
Detail: docs/phase12-fix2-ui.md. Before copies:
rounds/p12fix2-before/.

## Phase 12 note (hero artwork: sourced F90 lineart)

Supersedes hero-car wording above where it differs. the maintainer supplied a
PNGWing F90 M5 black/white lineart set (side/top/front/rear) with
full creative latitude. Licence: PNGWing grants no redistribution
licence (user-submitted, downloader bears responsibility) -- artwork
is reference-only/personal use, excluded from the public GitHub
export and the slim bundle; full record + bundle decision in
HERO-LICENCE.md, detail docs/phase12-hero-artwork.md. Source PNGs
are palette images with baked-in checkerboard, roundel header and
"2021 BMW F90 M5 COMPETITION" banner; extraction (src/hero_art.py,
fetch = download + sha256 verify + extract) crops the car only,
erases on-car roundels, maps darkness to alpha, recolours ink light
steel + accent glass on a dark blueprint plate (same plate day and
night, checker day-hero band still PASS). Screens: side = 01
launcher night+day, 21/25 onboarding (+day), hero-car; top (light-
zone glows) + front/rear (display-only rail) = 11 strobe (+ready,
+day). Geometry/targets/focus unchanged. Payload resources:
hero variants live in gitignored hero-art/ (mtools-picture-hero.png
side + MStrobe-59000-hero.png top); payload-resources/ carries
original programmatic art only, builder hash-pinned, so hero art
is out of 9.3.17-rc1 slim/full and the public export; full/personal
inclusion not added, the maintainer decision pending (Phase 12 integration).
Without the fetched artwork every render falls back to the original
programmatic car (src/hero.py), so a public checkout still renders.
The set depicts a 2021 LCI car; the maintainer's is a 2019 pre-LCI -- stylized
likeness, UNVERIFIED, the maintainer judges. Before copies:
rounds/p12hero-before/.

## Phase 12 fix2 re-audit note (R-C12-1/2/3)

Supersedes earlier hero/installer wording wherever it differs;
stale rows were also corrected in place above. R-C12-1: screens
drawing the sourced art now label it on screen, adjacent to the
art -- 01 (night+day) eyebrow "ILLUSTRATION · 2021 LCI LINEART"
+ caption "2021 LCI lineart · your car is pre-LCI · likeness
unverified", 11 caption under the top-view plate (front/rear/top
set), 21/25 subtitle + footer, hero-car caption. Caption helpers
in src/hero_art.py switch to drawn-F90 wording when the lineart
is absent, so fallback renders stay truthful. Checker guard
hero_lci_issues() + negative self-test. R-C12-2: derivative
renders embedding the reference-only lineart (01/11/21/25,
hero-car, gallery/day contact sheets, day/state variants, plus
rounds/emulator/hero-judgement copy patterns) are gitignored in
design/.gitignore; checker derivative_issues() requires every
pattern and rejects negation un-ignores, with negative
self-tests. Public export must still exclude or re-render them
(fallback car); gitignore does not untrack already-tracked
files. R-C12-3: 19 table row now manual SSH / no confirm screen;
fallback-drawing hero rows corrected to grand-tourer / intended
cue; same stale confirm-first wording fixed in SCREEN-SPECS.md.
Detail: docs/phase12-fix2-ui.md (re-audit section).

## Phase 13 note (touch-zone mitigation, perf, hero guard)

Supersedes geometry wording wherever it differs. Bundle truth
9.3.17-rc1: slim 8,913,996 B (120 entries), full 18,689,911 B
(215 entries), default 67.0 MB / 106 files. Touch beyond the
proven key row x316..1124 stays UNVERIFIED (49/92 HU targets
extend outside it; design zone x180..1140 inferred). Mitigation:
floor-size targets 45 -> 36 (05 rows and 12 rows 76 -> 84 tall,
09 buttons 240x76 -> 264x88; remaining 36 are the 03 grid cells
at their geometric limit), invisible hit slop +5px/side clamped
to the design zone/content band (effective floor 0 hit rects
<=76px tall), checker-enforced touch/controller parity on all
18 HU screens (no touch-only, no controller-only, BACK declared,
disabled reasons), and a first-install capture protocol with
decision rules. The controller is the fallback until capture
proves touch per element. Checker/render performance: pixel-
access sampling, one decoded-image cache, one zip open per
bundle variant, font/canvas caches, render_day --only; renders
pixel-identical where geometry did not change. Hero 2021 LCI
lineart (the maintainer's car pre-LCI, likeness UNVERIFIED) is design-only:
checker now fails if any hero/lineart entry name appears in the
slim/full bundles, on top of the derivative-gitignore and caption
guards; never in bundles, never in the public export. Detail:
phase13-ui.md. Before copies: rounds/p13-before/.

## Phase 13 fix note (audit C)

Bundle truth 9.3.17-rc1: slim 8,913,996 B (120 entries), full
18,689,911 B (215 entries). Installer state renders re-rendered
from current source; superseded bundle versions are now banned
generically against runtime truth in declared words, current
docs and render/gen sources, and installer bundle rails are
pixel-checked against a truth reference (OCR-free). Restore
backup is never blue-filled on any screen/state (state renders
now inside the primary-fill guard). Footer input hints are a
plain DISPLAY ONLY legend, not button-styled chips. Touch
beyond proven key row x316..1124 UNVERIFIED (49/92 outside it),
controller fallback, capture protocol in phase13-ui.md. Hero
2021 LCI lineart (pre-LCI car, likeness UNVERIFIED) design-only,
never in bundles, never in the public export. Detail:
phase13-fix-ui.md. Before copies: rounds/p13fix-before/.

## Phase 14 note (day accent, rail caption, onboarding/payload truth)

Bundle truth 9.3.17-rc1: slim 8,913,996 B (120 entries), full
18,689,911 B (215 entries), default 67.0 MB / 106 files. Day
accent deepened to #0054A8 (day contrast 36/36, min 5.60:1;
switch trigger TBD, glare UNVERIFIED). Screen 11 front/rear
rail art carries its own "2021 LCI art" caption. Onboarding
21/25 state bundle 9.3.17-rc1 (guide concept, not in bundle).
Payload/hero docs are checker-scanned: shipped picture/previews
are motif-free derivatives, design originals are inputs not the
shipped files; PNGWing 2021 LCI lineart (pre-LCI car, likeness
UNVERIFIED) personal-use only, never in bundles, never in the
public export. Touch beyond proven key row x316..1124
UNVERIFIED (49/92 outside it), controller fallback, capture
protocol in phase13-ui.md. NBT-AAD foreign via NBTApps,
detection-only, never installed/updated/removed/renumbered by
MDeck, no second AA path, no HUD/cluster sender. Detail:
phase14-ui.md. Before copies: rounds/p14-before/.

## Phase 14 FIX3 note (audit C14-01/03/04)

Bundle truth 9.3.17-rc1 unchanged (slim 8,913,996 B, full
18,689,911 B); no bundle rebuild. Payload-resources design
files are motif-free inputs only: do not install them directly,
no live USB/zip-swap route, generator draws a single accent bar
(three-bar mark removed, checker-banned); shipped picture/
previews are motif-free via the bundle builder + hash pin.
Installer rows + step rail are status only, not clickable,
labelled on every installer screen/state/day render; only the
bottom buttons act and they name CLI/manual equivalents.
Cluster map (05) is concept only, source unproven, Unknown, no
chevron, not an AA sender; it opens the concept explanation and
writes nothing until a source is proven. The /// header/spine
and M Dark split are concept motif only, shipped art is
motif-free: a native build must not carry the motif into
shipped payload art without a the maintainer decision; the concept design
itself is unchanged. Touch beyond proven key row x316..1124
UNVERIFIED (49/92 outside it), controller is the fallback.
NBT-AAD foreign via NBTApps, detection-only, never
installed/updated/removed/renumbered by MDeck, no second AA
path, no HUD/cluster sender. Detail: ../docs/phase14-fix3-ui.md.
Before copies: rounds/p14fix3-before/.

## Phase 14 INTEGRATION note (historical, shipped 9.3.11-rc1; relabelled since)

Phase 14 INTEGRATION historical bundle truth: shipped 9.3.11-rc1, relabelled since to current truth (Phase 19 FINAL note): slim 8,871,416 B (120 entries), full
18,646,956 B (215 entries), default 66,931,427 B = 66.9 MB / 106 files. Rounded sizes unchanged
from the previous bundle; only the version label moved (installer
rails 14-20, 13, onboarding 21/25, installer states + day
variants re-rendered; gallery/specs regenerated; checker
runtime truth derives from the dist zips). SportDeck/RoadJet
image packs are now source-generated in the bundle (slim
inference 4 lib/worker files, still conditional not clean;
full personal-only). Hero/payload truth unchanged: PNGWing
2021 LCI lineart personal-use only, never in bundles/export;
shipped picture/previews motif-free. Touch beyond proven
key row x316..1124 UNVERIFIED, controller fallback. NBT-AAD
foreign via NBTApps, detection-only. Detail:
../docs/phase14-integration.md. Before copies:
rounds/p14int-before/.

## Phase 15 note (audit C15-01/02/03, CD14-01 design half)

Bundle truth unchanged at the time (then-current slim/full,
Phase 14 INTEGRATION historical note below); no bundle
rebuild, rail stayed then-current until coordinator
integration relabelled. Installer screens 14, 16 and
states/14-installer-nocar (+ 14/16 day) now state the
SSH-already-unlocked precondition on screen at SB(16) warn:
SSH must already be unlocked by your tooling, MDeck does not
open SSH, no Enavevo route, stop if not (docs/constraints.md).
Checker guard is four-legged (declared, day declared, source
literal x3, banned implication) with negative self-tests;
declared/source drift of the C15-02 kind is banned. Hero LCI
checker coverage now includes day variants 11/21/25 (2021 LCI
lineart, your car pre-LCI; likeness unverified where drawn).
Status-only labels unchanged; car-proven 0/11, native 0/15.
Detail: phase15-ui.md. Before copies: rounds/p15-before/.

## Phase 15 INTEGRATION note (historical, shipped 9.3.12-rc1; relabelled since)

Phase 15 INTEGRATION historical bundle truth: shipped 9.3.12-rc1, relabelled since to current truth (Phase 19 FINAL note): slim 8,873,902 B (120 entries), full
18,649,825 B (215 entries), default 66.9 MB / 106 files (66,930,941 B). Version/size label only (rails 13-20, onboarding 21/25, installer
states + day re-rendered; SSH-already-unlocked precondition
from Team 2 retained on 14/16/nocar). Five CalgonDD image
packs source-generated in bundle (slim carved 33 -> 28);
slim conditional, not clean; full personal-only; UNSIGNED.
Hero PNGWing 2021 LCI lineart (your car pre-LCI, likeness
unverified) personal-use only, out of bundles/export;
shipped art motif-free. Touch beyond proven key row
x316..1124 UNVERIFIED. NBT-AAD foreign via NBTApps,
detection-only, never installed/updated/removed/renumbered
by MDeck. Detail: ../docs/phase15-integration.md. Before
copies: rounds/p15int-before/.

## Phase 16 INTEGRATION note (historical, shipped 9.3.13-rc1; relabelled since)

Phase 16 INTEGRATION historical bundle truth: shipped 9.3.13-rc1, relabelled since to current truth (Phase 19 FINAL note): slim 8,904,574 B (120 entries), full
18,680,503 B (215 entries), default 67.0 MB / 106 files (66,957,065 B). Rails 13-20, onboarding
21/25, installer states + day relabelled and re-rendered;
SSH-already-unlocked precondition retained on 14/16/nocar;
installer day tag y660 (RC15-03). MBoost/MShift image packs
source-generated, MStrobe partial (20/26 entries regenerated,
6 carved verbatim, pack stays cal-carved); slim carved
28 -> 26, conditional, not clean; full personal-only;
UNSIGNED. Hero PNGWing 2021 LCI lineart (your car pre-LCI,
likeness unverified) personal-use only, out of bundles/
export; shipped art motif-free. Touch beyond proven key row
x316..1124 UNVERIFIED. NBT-AAD foreign via NBTApps,
detection-only, never installed/updated/removed/renumbered
by MDeck. Detail: ../docs/phase16-integration.md. Before
copies: rounds/p16int-before/.

## Phase 17 INTEGRATION note (historical, shipped 9.3.14-rc1; relabelled since)

Phase 17 INTEGRATION historical bundle truth: shipped 9.3.14-rc1, relabelled since to current truth (Phase 19 FINAL note): slim 8,904,002 B (8.9 MB, 120
entries), full 18,679,909 B (18.7 MB, 215 entries), default
67.0 MB / 106 files (66,951,365 B). Rails 13-20, onboarding
21/25, installer states + day relabelled and re-rendered;
SSH-already-unlocked precondition retained on 14/16/nocar;
screen 16 chmod line now includes *.so (A17A-02). MShift
55950 + SaveDiag 55998 MDeck art in bundle (owner M-logo /
upstream header removed); slim carved 26, conditional, not
clean; full personal-only; UNSIGNED. Hero PNGWing 2021 LCI
lineart (your car pre-LCI, likeness unverified)
personal-use only, out of bundles/export; shipped art
motif-free. Touch beyond proven key row x316..1124
UNVERIFIED. NBT-AAD foreign via NBTApps, detection-only,
never installed/updated/removed/renumbered by MDeck.
Detail: ../docs/phase17-integration.md. Before copies:
rounds/p17int-before/.

## Phase 18 Fix2 UI note (C18-01/02/04/05, no bundle bump)

Phase 18 fix historical: canonical then 9.3.14-rc1 unchanged. Press-explains claim dropped
(explain-only actions not focusable, reason on button);
Swipe claim dropped (no Prev/Next tap targets on 02/08,
Rotate pages, Press acts on centre card); single-focus
footers name only real inputs; touch table above corrected
to layout focus defaults; bundle_truth verifies sidecars,
entry sets and per-file hashes (C18-04). Detail:
../docs/phase18-fix2-ui.md. Before copies:
rounds/p18fix2-before/.

## Phase 18 INTEGRATION note (historical, shipped 9.3.15-rc1; relabelled since)

Phase 18 INTEGRATION historical bundle truth: shipped 9.3.15-rc1, relabelled since to current truth (Phase 19 FINAL note): slim 8,905,600 B (8.9 MB, 120
entries), full 18,681,506 B (18.7 MB, 215 entries), default
67.0 MB / 106 files (66,951,365 B). Rails 13-20, onboarding
21/25, installer states + day relabelled and re-rendered;
SSH-already-unlocked precondition retained. Slim carved 26,
conditional, not clean; full personal-only; UNSIGNED. Hero
PNGWing 2021 LCI lineart (your car pre-LCI, likeness
unverified) personal-use only, out of bundles/export;
shipped art motif-free. Touch beyond proven key row
x316..1124 UNVERIFIED. NBT-AAD foreign via NBTApps,
detection-only, never installed/updated/removed/renumbered
by MDeck. Detail: ../docs/phase18-integration.md. Before
copies: rounds/p18int-before/.

## Phase 19 Team 2 UI note (unit truth, no bundle bump)

Phase 19 note historical: canonical then 9.3.15-rc1 unchanged, no rebuild/relabel. Every
temperature now reads °C and the bank delta reads psi —
rails, 02/08 centre card and unknown (`--`) states included;
no bare degree sign anywhere in the current renders.
Checker `unit_truth_issues` guards render sources + declared
words with self-tests. Geometry, targets, focus defaults,
contrast and bundle rails unchanged. Touch beyond proven
key row x316..1124 UNVERIFIED. Hero 2021 LCI lineart (your
car pre-LCI, likeness unverified) personal-use/design-only,
out of bundles/export. NBT-AAD foreign via NBTApps,
detection-only. Detail: ../docs/phase19-team2-ui.md.
Before copies: rounds/p19-before/.

## Phase 19 Fix2 UI note (audit C C19-01..04, no bundle bump)

Phase 19 fix historical: canonical then 9.3.15-rc1 unchanged, no rebuild/relabel. Top table,
design system and touch sections above corrected to layout
truth: 01 default Gauges, 03 default ECU1 (Rescan last),
current target geometry, fault `#FF7887`, 14px font floor
(decision points ≥15), current re-render route (render3–7 +
generators; render2 historical guard), 22 tap demo unfocused
with Next default. Hero provenance in SCREEN-SPECS/BINDING
corrected: sourced PNGWing 2021 LCI lineart, personal-use/
design-only, out of bundles/export, drawn car fallback only.
Onboarding bookends 21/25 carry likeness unverified in-frame
(footer, night+day). Gallery Input column and screen 22
headline/body qualify tap as Tap?; touch beyond proven key
row x316..1124 UNVERIFIED, controller proven. Checker guards:
forbidden stale doc terms, doc-truth required strings,
gallery tap qualification, hero likeness in declared words,
with self-tests. NBT-AAD foreign via NBTApps, detection-only.
Detail: ../docs/phase19-fix2-ui.md. Before copies:
rounds/p19fix2-before/.

## Phase 19 INTEGRATION note (historical, shipped 9.3.16-rc1; relabelled since)

Phase 19 INTEGRATION historical bundle truth: shipped 9.3.16-rc1, relabelled since to current truth (Phase 19 FINAL note): slim 8,912,504 B (8.9 MB, 120
entries), full 18,688,407 B (18.7 MB, 215 entries), default
67.0 MB / 106 files (66,951,365 B). Installer rails 13-20,
onboarding 21/25, installer states + day relabelled and
re-rendered; unit truth (degC/psi) and likeness-unverified
footer retained. Slim carved 26, conditional, not clean;
full personal-only; UNSIGNED. Hero PNGWing 2021 LCI
personal-use only, out of bundles/export. Touch beyond
proven key row x316..1124 UNVERIFIED. NBT-AAD foreign via
NBTApps, detection-only. Detail:
../docs/phase19-integration.md. Before copies:
rounds/p19int-before/.

## Phase 19 FINAL INTEGRATION note (9.3.17-rc1 relabel)

Bundle truth 9.3.17-rc1: slim 8,913,996 B (8.9 MB, 120
entries), full 18,689,911 B (18.7 MB, 215 entries), default
67.0 MB / 106 files (66,951,365 B). Installer rails 13-20,
onboarding 21/25, installer states + day relabelled and
re-rendered; unit truth (degC/psi), tap? qualification and
likeness-unverified footer retained. Slim carved 26,
conditional, not clean; full personal-only; UNSIGNED.
Hero PNGWing 2021 LCI personal-use only, out of
bundles/export. Touch beyond proven key row x316..1124
UNVERIFIED. NBT-AAD foreign via NBTApps, detection-only.
Detail: ../docs/phase19-integration.md (FINAL section).
Before copies: rounds/p19final-before/.

## Phase 20 note (Team 2 UI, bundle 9.3.17-rc1 unchanged)

Personal hero variants captioned in-image: the MTools picture
and MStrobe preview hero variants (hero-art/, personal-use
only, out of bundles/export) were the only hero derivatives
with no LCI label and no in-tree generator; src/hero_art.py
variants() now regenerates both with the caption burned in
(2021 LCI lineart, your car pre-LCI, likeness unverified;
muted on bg, 9.43:1, existing checker pair) and a single
accent bar (motif-free, matching shipped art), refusing when
the lineart is absent. Checker pins: hero variant caption/
generator, rounds/**/ hero-variant gitignore patterns (a
before-copy there previously leaked a derivative), contrast
margin body >=5.5:1 night+day (shipped minima 5.79 night /
5.60 day; WCAG floor stays 4.5), touch exposure exactly
49/92 HU targets outside proven key row x316..1124 (touch
beyond it UNVERIFIED; drift must be re-argued). No screen
geometry, palette, focus or bundle-rail change; bundle
9.3.17-rc1 unchanged, no rebuild/relabel (coordinator owns
any bump). Detail: ../docs/phase20-team2-ui.md.

## Phase 20 Fix2 note (audit C C20-01..04, bundle 9.3.17-rc1 unchanged)

C20-01: screen 22 body now draws "Press = tap?." (night + day
re-rendered, contact sheets regenerated); touch interaction
spec + onboarding section qualified throughout (tap? = focus +
activate if touch works, tap?/Press, never one tap?.); checker
bans unqualified tap equivalence in both directions in render
sources, declared words, SCREEN-SPECS, BINDING-CONTRACTS and
DESIGN living sections (top/touch spec/onboarding; dated
history excluded). C20-02: hero-variant caption pin is now an
AST check of the VARIANT_CAPTION assignment value + draw sites
(a comment mention no longer satisfies it). C20-03:
hero_art.variants() requires both side+top lineart up front
(_all_art) before writing either variant. C20-04: unused
PROVEN alias deleted from layout.py, STATE_NEVER_DEFAULT
de-duplicated, touch-exposure pin comment aligned to its
exact-pin behaviour (improvement also fails, re-argue).
11 new self-tests. No geometry/palette/focus/bundle-rail
change; touch beyond proven key row x316..1124 UNVERIFIED;
hero 2021 LCI lineart, likeness unverified, personal-use.
Detail: ../docs/phase20-fix2-ui.md.
