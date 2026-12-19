# MDeck Suite Phase 13 — Team 2 UI (touch-zone mitigation, perf, hero)

PC only. Scope held: `design/` only. Nothing on the car, no push,
no framework/installer-exe/bundle edits (bundles were only read by
the checker, as before). Phase 13 note historical: canonical bundles then unchanged **9.3.14-rc1**, relabelled since
slim 8,904,002 B (120 entries), full 18,679,909 B (215 entries),
default 260-270 = 67.0 MB / 106 files. Before copies:
`rounds/p13-before/`. Car-proven 0/11, MDeck-native QNX 0/15 —
unchanged; nothing here raises either count.

## The problem, stated exactly

Touchscreen + iDrive controller are both first-class in the design,
but touch geometry is **UNVERIFIED** on NBTevo_W20204I. The design zone x180..1140 is inferred (frame occlusion x<180, dead emulator
taps >~x1140); the proven key row x316..1124 only is one fixed
36px invisible-button row (OwlDrive v2.23). **49/92** HU targets
extend outside that row, and target height >=76px vs the proven
36px row is likewise unproven. Phase 13 does not claim otherwise.
It mitigates in four ways: bigger visible targets where the layout
allows, invisible hit slop everywhere else, a checker-enforced
controller fallback with exact element parity, and a capture
protocol for first install that turns the unknown into data.

## 1. Larger visible targets where possible

Floor-size (76px tall) HU targets: **45 -> 36**. The 36 remaining
are the 03 fault-code grid cells (96x76, 9x4, 10px gaps): widening
needs gap <10 or x beyond the design zone, taller needs the Rescan
row or header space, so the grid is provably at its limit and is
covered by hit slop instead (effective 106x86, the full pitch).

| Screen | Was | Now | How |
|---|---|---|---|
| 05 Tools rows (Accent/Cluster/Diagnostics) | 496x76 | 496x84 | status strips 76 -> 64 tall (they are not targets), swatches/Apply moved up; spatial focus order unchanged |
| 09 Diagnostics busy (Back/Retry later) | 240x76 | 264x88 | card had the room; Back stays default focus |
| 12 Service rows (x4, + 12-busy state) | 912x76 | 912x84 | pitch 92 -> 94, gap stays 10 |

Primaries stay >=88 tall (12 exactly 88); no target shrank, no
focus order/default/disabled set changed, status-only rows stayed
status-only. Affected renders: 05/09/12 night + day, 12-busy,
gallery + day contact sheets — all screenshot-reviewed full-size
(simple modern look kept; day 05 swatch labels follow the new
geometry via `render_day.py`).

## 2. Hit slop (invisible, checker-enforced)

`layout.hit_targets()`: a native renderer must accept a tap up to
**5px outside the visible rect** on every side — half the 10px
minimum gap, so neighbouring hit rects at most touch, never
overlap — clamped to x180..1140 and the content band y48..494
(header/footer never stolen). Effective floor: **0 HU hit rects
<=76px tall**; the 03 grid cells become 106x86 effective, 05/12
rows 506x94 / 922x94, 09 buttons 274x98 (clamped where an edge
already sits on the zone boundary).

Honesty limits: hit slop is a design requirement for the future
native renderer. It is not a claim that shipped upstream menus do
this, and it is not touch proof — if touch beyond the key row is
dead on W20204I, slop changes nothing and the controller path
below is the product. Installer screens (desktop mouse) get no
slop model.

## 3. Fallback focus / controller parity

The controller is the fallback, and parity is now a checker rule,
not prose (`parity_issues()` + `hit_issues()` in `check_ui.py`,
negative self-tests for each):

- One element set per HU screen: touch targets == focusable +
  disabled-with-reason == hit rects. No touch-only element, no
  controller-only element, on all 18 HU screens (92 targets).
- Default focus is reachable by tap and by rotate+Press; BACK is
  declared on every screen (no controller trap); disabled elements
  explain on tap and are skipped by rotate, never silent.
- State variants keep the same contract (99 focus / 6 redirect /
  20 N/A cells, unchanged): a state that disables an action
  disables it for both inputs, with the reason shown.
- Screen 22 already teaches this on the glass: "Touch UNVERIFIED
  on W20204I / Controller — proven path / Proven key row
  x316..1124 only", default focus Next, tap demo disabled with a
  controller reason in its error variant.

If first-install capture shows touch is dead or partial, the
fallback is already designed: every action, including BACK out of
every screen, works by rotate/Press/BACK alone, and consequential
actions (Arm, Start, Clear, writes) are never default focus for
either input.

## 4. Capture protocol for first install

Run parked, charger on, one app at a time, read-only screens
first. Never use Arm/Start/Clear/write rows to test touch.
Record for every probe: firmware (expect NBTevo_W20204I),
connector/app, screen, element, intended centre (x,y), observed
ring move / activation / nothing, latency feel, and repeat each
probe 3 times. Video the screen + hand; note timestamps. The
table below is the minimum dataset that decides the design.

1. **Controller baseline first.** On each opened app: rotate
   through every element (clamped ends), Press the default, BACK
   out. This proves the fallback before touch is judged and gives
   the ring positions touch must match.
2. **Proven key row.** Tap the fixed key-row slots (x316..1124,
   y494..530) on a menu page. Expect: works. If this fails, stop
   — the input route itself is different from upstream evidence.
3. **Design-zone edges.** Tap left-column targets (x196 edge:
   12 Service rows, 05 Accent), right-edge targets (x1140 edge:
   01 right tiles, 03 Rescan), top row (y56-64) and bottom row
   (y440-488). These are the 49/92 outside the key row; record
   which edges live and which are dead.
4. **Grid corners + centre.** On 03: tap ECU1 (top-left), ECU9
   (top-right), ECU28 (bottom-left), ECU36 (bottom-right) and a
   centre cell. Corner misses with centre hits = zone smaller
   than designed; systematic offset = calibration delta to record
   in px, not a redesign yet.
5. **Hit-slop probes.** Tap 3-5px outside a visible edge (in the
   gap, nearer the intended row) on 12 and 05. Activation =
   renderer honours slop; nothing = visible-rect-only taps, keep
   slop as a native-renderer requirement, do not shrink targets.
6. **Focus sync.** Tap a non-default element: ring must move to
   it and activate once (tap = focus + activate). Then rotate
   once: focus must move from the tapped element, not jump back.
   Tap a value card (02/04): focus only, no surprise action.
7. **Disabled + status-only.** Tap 11 Start (gate blocked) and
   13 Check now: reason shown, nothing starts/installs. Tap 05
   AirPlay / NBT-AAD foreign status strips: ring must not move,
   nothing activates. NBT-AAD foreign via NBTApps stays
   detection-only, never installed/updated/removed/renumbered by
   MDeck, no second AA path, no HUD/cluster sender.
8. **Swipe / long-press.** Swipe on 02/04 (page/graph) and
   long-press where designed: record whether either exists at
   all. Both are unverified and neither is the only path; a dead
   swipe is a finding, not a blocker.
9. **Decision rules.** All probes pass -> touch design stands,
   UNVERIFIED label can be retired per element. Edges dead,
   centre live -> shrink the design zone to the proven sub-rect,
   re-layout, re-check (checker zone constants are the one place
   to change). Only key row live -> controller-first product:
   keep parity layout, remap primary actions into key-row slots
   where a native renderer allows, touch stays a bonus. Any
   activation of a disabled/status element, or ring desync, is a
   stop-and-fix defect regardless of zone results.

## 5. Performance (design rendering + checker)

Checker was the slow loop: baseline first run 22.06s wall /
3.45s user; profiled cumulative 30.6s with `ring_counts` 18.3s
(~500k `getpixel` + `sum(abs())` calls) and 102 PNG opens/converts
for 50 files (focus-pixel and primary-fill decoded every screen
twice). Fixes, same sampled points and thresholds:

- `ring_counts` / `fill_fraction`: pixel-access object + inline
  channel diff, no per-point list/genexpr.
- One decoded-image cache shared by hero-band, focus-pixel and
  primary-fill sections; no redundant RGB convert.
- `bundle_truth`: one zip open per variant (manifest + namelist +
  hero-entry census together).

After: triple-check runs 1.58s / 1.51s / 1.54s wall, ~1.38s user
each (baseline wall was a cold first run and this VM's wall clock
is noisy, so user time is the steadier signal: roughly 2.5x less
CPU). Output counts unchanged apart from the new hit-slop/parity
lines.

Rendering: fonts were re-opened from TTF on every text call and
the 3x glow canvas rebuilt+blended per screen. `render2.font()`
and `render2.canvas()` now cache (keyed by pixel size and
(W,H,S,BG), so HU/installer cannot cross-contaminate); re-rendered
05/09/12 are pixel-identical to the pre-cache renders (sha256
verified). Median of 3 runs rendering 05+09+12: 3.30s before ->
2.51s after (~24%). `render_day.py --only 05,09,12` re-renders
just the affected day screens instead of all 23 + contact sheet
(full run still regenerates the sheet).

## 6. Hero LCI lineart: design-only, mechanically

The sourced set depicts a **2021 LCI** car; the maintainer's is a 2019
**pre-LCI** — likeness UNVERIFIED, the maintainer judges, captions on every
screen that draws it (01/11/21/25, hero-car, day/ready variants).
Licence position unchanged (`HERO-LICENCE.md`): PNGWing grants no
redistribution licence, so the artwork is reference-only/personal
use, **never in bundles** and **never in the public export**.

Phase 13 adds the mechanical bundle guard that was previously
procedure-only: `bundle_truth` censuses entry names in both dist
zips and `hero_bundle_issues()` fails the checker if any entry
matches hero-src / hero-art / pngwing / lineart /
mtools-picture-hero / MStrobe-59000-hero (negative self-test
included). Phase 13 note historical: then-current 9.3.14-rc1 slim (120 entries) and full
(215 entries): zero such entries. Existing guards kept:
derivative renders gitignored (`design/.gitignore`,
checker-required patterns, no negation un-ignores), LCI captions
required in declared words + render sources, renders fall back to
the original drawn car when `hero-art/` is absent so a public
checkout still renders. No hero file was added to, or removed
from, any bundle or export in this phase; full/personal inclusion
remains the maintainer's pending decision, not taken here.

## Checker rules added (all with negative self-tests)

- `hit_issues`: hit rects == targets, contain visible rect, slop
  <=5px/side, inside design zone + content band, pairwise
  non-overlapping. Flags: overlap, outside-zone, too-wide slop,
  missing element.
- `parity_issues`: no touch-only, no controller-only, hit set ==
  touch set, default reachable both ways, BACK declared, disabled
  reasons present. Flags: touch-only, controller-only, silent
  disabled.
- `hero_bundle_issues`: hero/lineart entry in slim/full fails.
- `phase13_doc_issues`: this file must keep the capture protocol,
  fallback, hit slop, census and hero contract phrases; a missing
  file fails (main loads it as empty).
- RESULT line now reports `hit-slop 18/18, parity 18/18`.

## Screens screenshot-reviewed (full-size)

Changed night: 05-settings, 09-diagnostics-busy,
12-service-tools. Changed states: 05/09/12 day, 12-service-busy.
Contact sheets: gallery + day (regenerated, thumbs only).
Context re-checked: 22-onboard-touch (fallback wording already
correct, unchanged). All other screens byte-identical to
`rounds/p13-before/` (pixel-diff census in the phase report).
No overflow, no clipped labels, focus ring = declared default on
every changed screen (checker focus-pixel 50/50 night+day).

## Remaining UNVERIFIED / not claimed

Touch beyond the proven key row, hit-slop behaviour in a real
renderer, swipe/long-press, day switch trigger, glare/arm-length
legibility, hero likeness (2021 LCI art vs the maintainer's pre-LCI car),
native QNX payload (0/15), car proof (0/11). The capture protocol
above is how the first three get decided; until it runs, the
controller is the fallback and the design says so on screen.

## Phase 13 fix addendum (audit C, supersedes footer/Restore wording)

Phase 13 note historical: bundle truth then 9.3.14-rc1 slim 8,904,002 B (120 entries), full
18,679,909 B (215 entries), default 67.0 MB / 106 files.
Stale installer state renders re-rendered; generic superseded-
version ban + OCR-free bundle-rail pixel check added. Restore
backup never blue-filled on any screen/state; primary-fill
guard covers state renders. Footer legend is plain DISPLAY
ONLY text, de-buttoned. Capture protocol, hit slop, parity and
hero contract above unchanged: touch beyond proven key row
x316..1124 UNVERIFIED (49/92 outside it), design zone
x180..1140 inferred, controller is the fallback, first install
capture decides. Hero 2021 LCI lineart (the maintainer car pre-LCI,
likeness UNVERIFIED) never in bundles, never in the public
export. Detail: phase13-fix-ui.md.

Phase 19 FINAL INTEGRATION current bundle truth: 9.3.17-rc1 slim 8,913,996 B (120 entries), full 18,689,911 B (215 entries), slim conditional, full personal-only, UNSIGNED; detail ../docs/phase19-integration.md (FINAL section).
