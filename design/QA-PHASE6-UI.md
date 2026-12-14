# QA Phase 6 — UI audit (25 screens + 10 state renders + hero)

Scope: `design/` only. Audited SCREEN-SPECS.md vs BINDING-CONTRACTS.md
vs rendered PNGs vs `src/layout.py` (labels, values, bindings, day/night
states, touch targets, overflow/contrast). Fixes made in `src/`
generators and regenerated; SCREEN-SPECS/EMULATOR-WALKTHROUGH
regenerated from their generators, never hand-edited. No car, no push,
no README/CHANGELOG/framework/docs edits.

## Checker: baseline vs final

Command: `python3 design/src/check_ui.py` (exit 0 both times).

- Baseline: `ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims
  26/26, contrast 32/32, focus 25/25, state focus 99/99 (+6 redirect,
  20 N/A = 125), hero band PASS, day contrast 32/32, state dims
  10/10, self-test PASS)`. Day band day (63,81,102) night (59,77,99).
- Final: same, except **night contrast 36/36** (4 drawn-but-unchecked
  pairings added: dim/warn on disabled-fill, muted/accent on
  warn-fill; all pass, min still 5.79:1) and 17-installer-progress
  now declares 2 targets (Back (locked) disabled). Day band day
  (63,82,104) night (59,78,100) PASS after hero regen.
- Checker hardened: target-list order must equal focus order +
  disabled on every screen (catches drawn-but-undeclared disabled
  buttons and list drift). `render2.py` main now refuses to overwrite
  finals with historical phase-2 geometry (AirPlay tile, targets
  outside proven zone) — previously that overwrite would still have
  passed the checker (declared geometry + dims only).

Checker limits (unchanged, honest): it validates declared geometry,
not pixels. It does not OCR labels, sample drawn button rects, or
verify WORDS against PNGs. Those were audited manually this phase;
drawn rects match layout.py on all 25 (spot-measured in source),
no text overflow found (longest strings measured; contact sheets
reviewed). Small text remains: footer/rail 13–15px, ECU cell subs
12–13px, swatch pills 12px at 1440x540 — legible in renders,
UNVERIFIED in car glare/font substitution.

## Inconsistencies fixed

1. **01 launcher**: fault counts had no scan age (contract 1 mandates
   age) → "2 faults · 2 min ago" hero + tile, night + day. "Oil 104°
   · ready" claimed oil-ready (threshold unverified) → "Oil 104°"
   here, 04, 10 rail, day/stale states.
2. **02/08 boost centre**: no lower-bank headline (contract 2 fixed
   layout) → "Matched · lower 18.1 psi" / "lower 16.2 psi"; 08 had
   dropped oil/coolant for "Tap to log" → same layout as 02, low line
   "104° / 96° · tap to log". Day centre fixed too.
3. **03 fullscan**: Rescan "~20 s" was an unproven duration claim →
   "read-only". Grid order verified vs framework registry (36,
   KAFAS 0x5D cell 19).
4. **04 livedata**: spec full-scales omitted gearbox → corrected in
   generator (oil/coolant/gearbox 150C, boost 30psi, oil pressure
   8bar, intake 80C); "Warm/oil ready" → "Live / mock values"
   (scalings unverified, now labelled on screen + footer).
5. **05 settings**: Cluster map asserted "G30" (contract: unknown
   until proven) → "Unknown". Selected swatch and focus both used
   accent ring → white outline = selected, accent ring+spine =
   focus (05 + 24). Palette: contract implied a Settings control;
   spec said future row — BINDING-CONTRACTS now states no row in
   current geometry, `set_palette` is future.
6. **07 fault detail**: snapshot age claimed in spec, absent in
   render → "Snapshot · 2 min ago" added; row label "34 other ECUs"
   vs element "34 others" → aligned. Spec now notes Save disabled
   when snapshot not current (already in state variants).
7. **10 launch**: "0–60" without unit (contract: label renders
   "0-60 mph") → mph on chip, rail, gate state. Only Best shown →
   "Last 3.6 s · 4 runs" added. Reset ambiguous (spec said clear
   best/session; contract: session only, best = separate confirm)
   → sub "session", spec corrected, reset-best element = GAP.
   Sample-rate-with-result still not designed (UNVERIFIED).
8. **11 strobe**: element named "Start (disabled)" → "Start"
   (disabled in rendered gate state). Entry point (265 My Vehicle
   app, not launcher tile) and missing ready/running layouts
   (Start focusable + STOP element) now stated in spec, UNVERIFIED.
9. **12 service**: spec render filename `12-service.png` did not
   exist → `12-service-tools.png` in generator. Service reset sub
   "parked, confirmed" implied live → "excluded in v1 · explains"
   (base + busy state).
10. **13 updates**: presented as live/up-to-date with no entry point
    (273 not installed) → header "Future · 273 reserved", row "no
    update check in v1", Check sub "future · parked only", last
    check now carries age ("2 min ago · today 20:41").
11. **15/16 installer**: gate text implied in-screen selection/
    confirmation controls that don't exist → spec states selection
    is pre-screen (rows not targets) and 16 confirmations are text,
    rendered state is post-backup.
12. **17 installer progress**: drawn "Back locked" button was
    undeclared → declared disabled target + focus/state variants
    (loading/busy/gate), spec element added, walkthrough variant
    count updated (75). Error layout unchanged.
13. **21 onboarding**: footer said "Back step back"; BACK actually
    exits guide → "Back exits guide".
14. **24 onboarding accent**: "Use M Dark" would apply the wrong
    accent after previewing Graphite/Copper → renamed "Use accent"
    everywhere (layout, focus, states, spec, walkthrough, bindings).
    Render ring was on the swatch while default focus is Use accent
    → ring now on Use accent, white outline = selected. Contract
    state summary omitted stale disabling Use → added.
15. **Target-list order** drifted from focus order on 03/05/07/11 →
    reordered in layout.py + checker assertion (above).
16. **src/mdeck.html mirror** still had an AirPlay tile (status-only
    violation), no Launch tile, no scan age → aligned to current
    launcher.
17. **Hero**: clearly-wrong cues fixed (round exhaust, fin position,
    rim/tyre ratio, taillight length, gill size); see
    HERO-JUDGEMENT.md. Likeness UNVERIFIED pending the maintainer.

Screens regenerated: 01–13 (all HU), 14–25 (installer + onboarding,
mostly unchanged pixels), hero-car, all 10 states. Every changed
screen screenshot-reviewed (individual reads for 01/05/10/24/hero,
contact sheets for the rest); unchanged installer/onboarding sample
re-reviewed, no regressions, no overflow, focus ring = declared
default on every base screen.

## Per-screen verdicts (triple-check: self / cross-screen / checker)

| Screen | Verdict | Notes |
|---|---|---|
| 01 launcher | PASS, fixed | Age + oil-ready; hero UNVERIFIED |
| 02 boost | PASS, fixed | Headline added; centre fields mock/unverified scalings |
| 03 fullscan | PASS, fixed | No duration claim; 37 targets, cells 96x76 = minimum |
| 04 livedata | PASS, fixed | Mock labelled; graph detail screen not designed |
| 05 settings | PASS, fixed | Cluster Unknown; palette row absent (future) |
| 06 scan-progress | PASS | Cancel only; grid matches 03 |
| 07 fault-detail | PASS, fixed | Age shown; "34 others" lumped list is a design limit |
| 08 boost-warning | PASS, fixed | Same centre layout as 02; future enabled state only |
| 09 diagnostics-busy | PASS | Wait/Back; panel wider than proven zone, buttons inside |
| 10 launch | PASS, fixed | mph, records, Reset=session; running/result screen not designed |
| 11 strobe | PASS gate state only | Ready/running/STOP layouts missing, UNVERIFIED |
| 12 service | PASS, fixed | Reset excluded-v1 labelled; clear confirm flow not rendered |
| 13 updates | PASS as future mock | No v1 entry point; check refuses until signed design |
| 14 installer-inventory | PASS | No-car state matches declared elements |
| 15 installer-dryrun | PASS | 11 apps 260–270, RoadJet optional-included matches framework default |
| 16 installer-backup | PASS | Post-backup state; confirmations are text |
| 17 installer-progress | PASS, fixed | Back (locked) declared; error primary (Try again) ≠ default focus (Close, deliberate safe default) |
| 18 installer-verify | PASS | Restore via 19 confirm |
| 19 installer-rollback | PASS | Keep MDeck default; Restore never default |
| 20 installer-gate | PASS | EXAMPLE train labelled; accepted pair W20204I/V20153I |
| 21 onboard-welcome | PASS, fixed | Footer BACK correct; identity facts install-time |
| 22 onboard-touch | PASS | Tap demo default ring; Next primary ≠ default (deliberate) |
| 23 onboard-scan | PASS | No duration claim; busy/gate disable Run, Later default |
| 24 onboard-accent | PASS, fixed | Use accent + focus ring correct |
| 25 onboard-done | PASS | Open Gauges default; no Updates promised |
| states/ (10) | PASS, fixed | Day 01/02 only; no day renders for other screens |
| hero-car | UNVERIFIED | See HERO-JUDGEMENT.md |

Cross-screen: clock 20:43, header/footer/rail system consistent;
rails display-only outside proven zone and labelled; AirPlay/Android
Auto status-only everywhere (checker + visual: no chevron/toggle);
focus defaults at list end on 03/07/24 (rotate -1 walks back, clamped
+1 stays — emulator must confirm this feels right); 05 focus order
jumps right column then back left (Accent→swatches→Apply→Cluster→
Diagnostics) — declared and checked, spatial order UNVERIFIED with
controller in hand.

## Remaining UNVERIFIED / gaps

- Hero likeness, colour, wheels: the maintainer's judgement (HERO-JUDGEMENT.md).
- On-car/emulator: touch beyond proven zone, 36px vs ≥76px key row,
  swipe, font substitution, glare, day/night switch signal (day
  renders exist for 01/02 only; installer night-only by design).
- Missing layouts: 11 ready/running/STOP, 10 running/result +
  reset-best confirm + sample-rate label, 04 graph detail, 12 clear
  confirm flow, 05 palette row + cluster-map setting screen.
- Framework GAPs remain contracted, not implemented (launcher feed,
  centre channels, settings, LaunchTimer, updates, onboarding);
  DID scalings, oil-ready threshold, delta-alert threshold, DA2E
  Park encoding unverified — mock values are mock and now labelled
  where they were previously asserted as ready/known.
- DESIGN.md / QA-UI.md still carry Phase 5 counts/labels (contrast
  32/32, Use M Dark); not edited this phase per scope — coordinator
  to refresh.
