# MDeck Suite UI — independent QA (Team 2B)

Method: viewed all 9 final (r6) PNGs + 4 phase1 PNGs at full size, hero car
also cropped/zoomed; recomputed sizes/contrast from source values; measured
touch targets from `src/render2.py` geometry; cross-checked ECU labels/order
against `docs/f90-ecu-registry.json`. Then 3 improvement rounds (r7, r8, r9
in `rounds/`), each re-rendered and viewed; final PNGs in `design/` are
byte-identical to r9 (md5-checked), all 1440×540.

## Director critique (r6, before fixes)

Simple/modern/glanceable: yes — this is the strongest part. One accent, huge
numbers, low word count, consistent header/footer. Boost and Live Data read
in under a second; Full Scan answers "how is the car" with no scroll.
Weaknesses were not layout, they were honesty of three claims: focus, touch,
contrast — plus the hero car.

**Hero car (r6): still generic.** Fastback-leaning glass, roof too low
(268/1000 of length vs F90 ~297), wheels too small (r63 vs ~r70 for a 20"
tyre), wheelbase 58% vs F90 60%, drooping pointed nose, headlight a white
blob, gill/mirror effectively invisible, tri-stripe skirt gimmick, orphan
"Pre-LCI" floating mid-panel, stat pills that look tappable but aren't.
Phase-1 car was worse (slab, tiny wheels), so r6 was progress, not arrival.

## Claim-by-claim

| # | Claim | Verdict | Evidence / fix |
|---|---|---|---|
| 1 | 9 screens exactly 1440×540 | PASS | Pillow `Image.size` all 9 + phase1 + rounds |
| 2 | Branding "MDeck Suite" everywhere | PASS | Header on all 9; phase1 "F90 SUITE" correctly superseded |
| 3 | No BMW logos/photos | PASS | No roundel, no "BMW" text in source; model names only (M5 F90, G30) |
| 4 | Twin DME L 0x13 / R 0x12 | PASS | Boost + warning screens, matches registry |
| 5 | All-36 ECU labels = registry, KAFAS 0x5D | PASS* | 36 labels, same order as registry (DME R 0x12 … HKFM 0x0D, KAFAS 19th = 0x5D, SRR×4, SPNM×2, PDC 0x2C). *Addresses not printed on grid, so 0x5D is verified in source/order, not visible on screen |
| 6 | Faults BDC 804415 / HU B7F8E5 | PASS | Consistent 01/03/06/07 |
| 7 | Scan progress 23/36, faults in place | PASS | 23 done incl. 2 faults, 24th (SRR FL) "asking…", rest waiting |
| 8 | Boost Δ math | PASS | 18.4−18.1=0.3 matched; 19.8−16.2=3.6, right low |
| 9 | AirPlay/AA status-only, no toggles | FIXED | No toggles (pass), but rows looked identical to tappable rows. r7: un-carded dark rows + "Runs alongside · status only" |
| 10 | Touch min 76×76 | FIXED | Was false as drawn: Rescan/Cancel 272×58, settings rows 842×74, Apply 436×56, Save report 546×64 ("expanded hit area" is invisible = not a target). r7: all ≥76 tall (Rescan/Cancel 272×76, rows 842×76 pitch 84, Apply 436×76, Save 546×76). Already ok: tiles 236×202, live 440×202, cells 140×76, swatches 136×84, Wait/Back 240×76, fault rows 740×96 |
| 11 | Contrast ≥5.8:1 | FIXED | Recomputed: text 16.7, muted 8.6, dim 6.4, accent 7.0, ok 9.9, warn 10.0 — but fault was 5.75 on panel / 5.30 on fault fill, swatch labels 2.49 (M Dark) / 3.26 (Copper). r7: fault lightened (255,84,104)→(255,120,135) = 7.09 panel / 6.54 fault fill; swatch labels on dark pills. Min now ≈5.8 (dim on panel-focus) |
| 12 | Exactly one visible focus ring | FIXED | Was false: 02 had none, 08's amber ring read as focus, 03/06/07 red fault rings + blue asking ring competed with the real focus. r7: focus ring on centre card 02+08; fault/asking = left state bar + tinted fill, no ring. Now one blue ring per screen, all 9 |
| 13 | Hero = pre-LCI F90, almost-exact standard | IMPROVED, still FAIL vs almost-exact | r7 redraw to F90 proportions (wheelbase 60%, tyre r70, roof ~30% of length, 3-box deck, thick C-pillar + Hofmeister hook, gill spear, mirror, twin-corona wedge, kidney recess, quad exhaust, skirt stripe removed); r8 taller roof/lighter body/bigger details; r9 steeper C-pillar/shorter rear glass, smoked headlight, slimmer gill. Now reads clearly as an F90-profile sedan illustration. It is NOT photo-exact and won't be from Pillow polygons — if the maintainer wants almost-exact, next step is a licensed 3D render or his own side photo treated as artwork, not more polygon rounds |
| 14 | Simple / glanceable in car | PASS | Word count low, one stat per tile, 84px boost numbers, no dials to parse |
| 15 | phase1 preserved, rounds traceable | PASS | phase1/ untouched; r1–r6 intact, r7–r9 added; final = r9 byte-identical |
| 16 | Footer names both inputs every screen | PASS* | Tap+Rotate+Press/Back throughout. *Minor: 03 footer has no Back hint, 07 no Press hint — inconsistency left, not worth a re-render alone |
| 17 | Semantic colour (red=fault only) | FAIL (minor, remaining) | Tri-stripe spine/header and the big red third of the M Dark swatch use red decoratively. Defensible as signature, but DESIGN.md's "nothing else is red" overclaims |
| 18 | Live Data bars meaningful | FAIL (minor, remaining) | Bars have no scale/min/max; fraction basis undocumented. Numbers carry it; bars are decoration until scaled |
| 19 | DESIGN.md matches screens | FIXED | Top table listed only 5 screens, touch/contrast/car notes stale. QA section appended (below in DESIGN.md) superseding those numbers |

**Counts: 11 PASS (incl. 2 with notes), 5 FIXED, 1 IMPROVED-but-FAIL
(hero), 2 minor FAIL remaining.**

## Phase 1 vs Phase 2 verdict

Phase 2 is a genuine simplification, not a reskin: launcher descriptions
deleted, boost clutter (target/IAT) cut, full scan from 5-visible-plus-scroll
to all 36, settings toggles removed, touch promoted from "optional" to
first-class in footers. Phase 1's only wins: fault list showed addresses +
plain names (0x40 BDC Body domain controller) which the grid dropped, and
its settings sublabels explained more. r7's status sublabel recovers part of
that. Keep phase 2 direction.

## Rounds r7–r9 (this QA)

- **r7:** car redrawn to F90 proportions; focus-ring system fixed (02/08
  gain ring, fault/asking de-ringed to state bars); all touch targets ≥76;
  fault colour + swatch labels contrast-fixed; status rows de-affordanced;
  launcher pills → plain stats, "Pre-LCI · twin DME" subtitle.
- **r8:** taller/more upright greenhouse, lighter body, larger mirror/gill/
  headlight/kidney, darker wheels/thicker spokes, exhaust tucked in.
- **r9:** steeper C-pillar + shorter rear glass (kills fastback read),
  straight-edged glass reflection, smoked headlight, kidney recess not
  sticks, slimmer gill. Final = r9.

## Remaining unverified

- On-car: touch accuracy/focus sync, full-screen renderer fidelity, font
  substitution (Noto stand-in), panel brightness/glare, gauge update rate.
- Hero likeness is the maintainer's call against his car; almost-exact needs a
  different asset route (see #13).
- Live values, scan timing (~20 s), fault codes are mock/known-remaining.
- Footer Back/Press hints (#16), semantic-red exception (#17), bar scales
  (#18) — documented, deliberately not churned.
- Nothing installed or pushed; licence-clear original drawing only.

## Phase 3 QA (Team 2) — mechanical checks

Triple-check: (1) self — all 13 PNGs viewed, exactly 1440x540 (Pillow
Image.size), hero viewed at full + launcher size each of 4 rounds;
(2) cross-check vs docs/v1-manifest.md s1 touch rules — proven zone
x180..1140 adopted, Phase-2 violations flagged below, swipe treated as
unverified with tap equivalents, parked-only writes; (3) adversarial —
checker below hunts undersize targets, tight gaps, out-of-zone targets,
low contrast, word count. Phase-2 backup in phase2/ (md5-verified copy
before overwrite). Re-run: python3 src/check_ui.py (exit 0 = Phase-3 pass;
Phase-2 items FLAG, not hidden).

Verdicts: hero IMPROVED to stylized-but-unmistakable (still not
photo-exact); Phase-3 touch/contrast PASS mechanically; Phase-2 screens
03/05/06/07 + old launcher tiles CAR-VERIFY for touch zone and 76px
primaries (rule now >=88) — re-grid or car-verify before shipping those
pages as touch pages. Footer/semantic-red/bar-scale minors from Phase 2
unchanged. Nothing on car, no push.

### Checker output (verbatim)

```
[Independent QA phase 3: this block was empty in the cycle-1
delivery (unclosed fence). It is superseded by the UI cycle 2
checker output below, which independent QA re-ran and verified
byte-identical to `python3 src/check_ui.py` stdout, exit 0.
Cycle-1 state for the record: 03/05/06/07 + phase-2 launcher
FLAGged CAR-VERIFY; cycle 2 re-gridded 03/05/06/07 to PASS.
Remaining FLAG: 04-livedata outer cards (x38..478, x950..1390)
and the historical phase-2 launcher entry, superseded by
01-launcher (phase3) PASS. Current screens: 12/13 touch PASS,
04 CAR-VERIFY; contrast 30/30 PASS, min 5.79:1.]
```

## UI cycle 2 QA (Team 2) — hero p3r5-p3r7 + re-grid 03/05/06/07

Method: hero viewed full + launcher size (584px car) each round p3r5,
p3r6, p3r7 (critiques in DESIGN.md); re-gridded 03/05/06/07 + launcher +
hero-car viewed full size; all 14 PNGs verified 1440x540 (Pillow
Image.size); checker re-run, exit 0. Phase-2 originals untouched in
phase2/. Re-render: python3 src/render4.py.

Verdicts: hero IMPROVED (long hood 306, deck 205, roof y34 flat, glass
~88 tall, dominant shoulder; still stylized, not photo-exact — the maintainer
judges); 03/05/06/07 touch-zone CAR-VERIFY RESOLVED mechanically (all
targets x180..1140, >=76, primaries >=88, gaps >=10, contrast PASS).
Remaining flags, not hidden: 04 Live Data outer cards + historical
Phase-2 launcher checker entry. Footer Back (03) / Press (07) minors
fixed in re-grid. Nothing on car, no push.

### Checker output, UI cycle 2 (verbatim)

```
## Touch targets
- 01-launcher (phase2): 6 targets, min 236x202 | undersize: none | tight gaps: none | outside proven x180..1140: ['Full Scan x912..1148', 'Live Data x1162..1398', 'Tools x912..1148', 'Settings x1162..1398']  <-- CAR-VERIFY | FLAG (phase2)
- 02-boost: 1 targets, min 260x422 | undersize: none | tight gaps: none | outside proven x180..1140: none | PASS
- 03-fullscan (phase3): 37 targets, min 96x76 | undersize: none | tight gaps: none | outside proven x180..1140: none | PASS
- 04-livedata: 6 targets, min 440x202 | undersize: none | tight gaps: none | outside proven x180..1140: ['Oil x38..478', 'Boost x950..1390', 'Oil pressure x38..478', 'Gearbox x950..1390']  <-- CAR-VERIFY | FLAG (phase2)
- 05-settings (phase3): 7 targets, min 124x76 | undersize: none | tight gaps: none | outside proven x180..1140: none | PASS
- 06-scan-progress (phase3): 1 targets, min 300x88 | undersize: none | tight gaps: none | outside proven x180..1140: none | PASS
- 07-fault-detail (phase3): 4 targets, min 388x88 | undersize: none | tight gaps: none | outside proven x180..1140: none | PASS
- 08-boost-warning: 1 targets, min 260x422 | undersize: none | tight gaps: none | outside proven x180..1140: none | PASS
- 09-diagnostics-busy: 2 targets, min 240x76 | undersize: none | tight gaps: none | outside proven x180..1140: none | PASS
- 01-launcher (phase3): 6 targets, min 232x132 | undersize: none | tight gaps: none | outside proven x180..1140: none | PASS
- 10-launch: 4 targets, min 152x88 | undersize: none | tight gaps: none | outside proven x180..1140: none | PASS
- 11-strobe: 2 targets, min 152x88 | undersize: none | tight gaps: none | outside proven x180..1140: none | PASS
- 12-service: 4 targets, min 912x76 | undersize: none | tight gaps: none | outside proven x180..1140: none | PASS
- 13-updates: 2 targets, min 152x88 | undersize: none | tight gaps: none | outside proven x180..1140: none | PASS

## Contrast (WCAG, body >=4.5:1, large >=3:1)
- dim on panel-focus: 5.79:1 (need 4.5) PASS
- dim on panel: 6.35:1 (need 4.5) PASS
- dim on panel (footer right): 6.35:1 (need 4.5) PASS
- accent on panel-focus: 6.41:1 (need 4.5) PASS
- fault on panel-focus: 6.47:1 (need 4.5) PASS
- fault on fault-fill: 6.54:1 (need 4.5) PASS
- dim on bg: 7.01:1 (need 4.5) PASS
- accent headline on panel: 7.02:1 (need 3.0) PASS
- accent on panel: 7.02:1 (need 4.5) PASS
- fault headline on panel: 7.09:1 (need 3.0) PASS
- fault on panel: 7.09:1 (need 4.5) PASS
- accent on bg: 7.75:1 (need 4.5) PASS
- muted on panel-focus: 7.80:1 (need 4.5) PASS
- fault on bg: 7.82:1 (need 4.5) PASS
- muted on panel: 8.55:1 (need 4.5) PASS
- warn headline on warn-fill: 8.75:1 (need 3.0) PASS
- warn on warn-fill: 8.75:1 (need 4.5) PASS
- ok on panel-focus: 9.01:1 (need 4.5) PASS
- warn on panel-focus: 9.09:1 (need 4.5) PASS
- muted on bg: 9.43:1 (need 4.5) PASS
- ok on panel: 9.88:1 (need 4.5) PASS
- warn on panel: 9.97:1 (need 4.5) PASS
- ok on bg: 10.90:1 (need 4.5) PASS
- warn on bg: 10.99:1 (need 4.5) PASS
- text on warn-fill: 14.68:1 (need 4.5) PASS
- text on panel-focus: 15.26:1 (need 4.5) PASS
- text on fault-fill: 15.42:1 (need 4.5) PASS
- text on panel: 16.73:1 (need 4.5) PASS
- text on swatch-pill: 18.00:1 (need 4.5) PASS
- text on bg: 18.45:1 (need 4.5) PASS

## Word counts (phase-3 screens, adversarial: fewer words)
- 01-launcher (phase3): 55 words
- 10-launch: 31 words
- 11-strobe: 27 words
- 12-service: 26 words
- 03-fullscan (phase3): 29 words
- 05-settings (phase3): 37 words
- 06-scan-progress (phase3): 24 words
- 07-fault-detail (phase3): 31 words
- 13-updates: 29 words

RESULT: ALL PHASE-3 CHECKS PASS
```

## UI cycle 3 QA (Team 2) — 04 re-grid + checker overlap fix

Method: 04 re-rendered (`python3 src/render5.py`, 04 only) and viewed
full size; all 14 PNGs verified 1440x540 (Pillow Image.size); hero
p3r7 untouched (md5 hero-car 46b3ca843106e13c0b4c473dbd173232,
01-launcher 9c274863328bd65ab1f24dbd1be49abd, unchanged from cycle 2);
old 04 byte-identical in phase2/. Checker strengthened and re-run,
exit 0; negative self-test included in the run and standalone
(`--self-test`, exit 0). Mutation proof on a throwaway copy (04 column
pitch 319->200, cards overlap): `Oil/Coolant overlap 106x204` (+3 more),
`RESULT: FAIL ['04-livedata'] (touch 12/13, contrast 30/30, self-test
PASS)`, exit 1 — the old gap logic passed exactly this geometry.

Verdicts: 04 CAR-VERIFY RESOLVED mechanically — 6 cards 306x204 at
x196..1140, gaps 13/14px, no overlaps, one focus ring (Oil), bars now
scaled 0-based with full-scale labels (QA minor #18 retired). Touch
13/13 PASS, contrast 30/30 PASS (min 5.79:1), self-test PASS. Checker
no longer carries FLAG/car-verify entries: layout.py checks current
screens 01-13 only and every violation is a hard FAIL. Remaining
unverified: on-car touch/swipe/renderer/glare, hero likeness (the maintainer),
semantic-red exception (#17). Nothing on car, no push.

### Checker output, UI cycle 3 (verbatim)

```
## Touch targets
- 01-launcher: 6 targets, min 232x132 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 02-boost: 1 targets, min 260x422 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 03-fullscan: 37 targets, min 96x76 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 04-livedata: 6 targets, min 306x204 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 05-settings: 7 targets, min 124x76 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 06-scan-progress: 1 targets, min 300x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 07-fault-detail: 4 targets, min 388x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 08-boost-warning: 1 targets, min 260x422 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 09-diagnostics-busy: 2 targets, min 240x76 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 10-launch: 4 targets, min 152x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 11-strobe: 2 targets, min 152x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 12-service: 4 targets, min 912x76 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 13-updates: 2 targets, min 152x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS

## Contrast (WCAG, body >=4.5:1, large >=3:1)
- dim on panel-focus: 5.79:1 (need 4.5) PASS
- dim on panel: 6.35:1 (need 4.5) PASS
- dim on panel (footer right): 6.35:1 (need 4.5) PASS
- accent on panel-focus: 6.41:1 (need 4.5) PASS
- fault on panel-focus: 6.47:1 (need 4.5) PASS
- fault on fault-fill: 6.54:1 (need 4.5) PASS
- dim on bg: 7.01:1 (need 4.5) PASS
- accent headline on panel: 7.02:1 (need 3.0) PASS
- accent on panel: 7.02:1 (need 4.5) PASS
- fault headline on panel: 7.09:1 (need 3.0) PASS
- fault on panel: 7.09:1 (need 4.5) PASS
- accent on bg: 7.75:1 (need 4.5) PASS
- muted on panel-focus: 7.80:1 (need 4.5) PASS
- fault on bg: 7.82:1 (need 4.5) PASS
- muted on panel: 8.55:1 (need 4.5) PASS
- warn headline on warn-fill: 8.75:1 (need 3.0) PASS
- warn on warn-fill: 8.75:1 (need 4.5) PASS
- ok on panel-focus: 9.01:1 (need 4.5) PASS
- warn on panel-focus: 9.09:1 (need 4.5) PASS
- muted on bg: 9.43:1 (need 4.5) PASS
- ok on panel: 9.88:1 (need 4.5) PASS
- warn on panel: 9.97:1 (need 4.5) PASS
- ok on bg: 10.90:1 (need 4.5) PASS
- warn on bg: 10.99:1 (need 4.5) PASS
- text on warn-fill: 14.68:1 (need 4.5) PASS
- text on panel-focus: 15.26:1 (need 4.5) PASS
- text on fault-fill: 15.42:1 (need 4.5) PASS
- text on panel: 16.73:1 (need 4.5) PASS
- text on swatch-pill: 18.00:1 (need 4.5) PASS
- text on bg: 18.45:1 (need 4.5) PASS

## Word counts (all 13 screens, adversarial: fewer words)
- 01-launcher: 55 words
- 02-boost: 38 words
- 03-fullscan: 29 words
- 04-livedata: 43 words
- 05-settings: 37 words
- 06-scan-progress: 24 words
- 07-fault-detail: 31 words
- 08-boost-warning: 42 words
- 09-diagnostics-busy: 36 words
- 10-launch: 31 words
- 11-strobe: 27 words
- 12-service: 26 words
- 13-updates: 29 words

## Self-test (negative: bad geometry must be flagged)
- overlapping pair flagged: A/B overlap 102x204 | PASS
- contained target flagged: A/B overlap 100x100 | PASS
- wide stacked rows, 5px gap flagged: A/B gap 5 | PASS
- touching edges flagged as gap 0: A/B gap 0 | PASS
- 13px gap clean: no issues | PASS

RESULT: ALL CHECKS PASS (touch 13/13, contrast 30/30, self-test PASS)
```

## Phase 4 QA (Team 2) — installer + onboarding + hero v2

Method: p4r1/p4r2/p4r3 rendered and viewed as contact sheets (both
sets, every round) plus full-size gate/dry-run/accent/backup finals;
hero v1 vs v2 compared at launcher size + full size
(`rounds/p4-hero/`); checker extended (installer targets, exact PNG
dimensions, new contrast pairs, word counts) and re-run, exit 0.
Final = p4r3 byte-identical (cmp-checked). p3r7 hero/launcher
preserved in `rounds/p4-hero/`.

Verdicts: installer 7 screens PASS mechanically (min target 224x80,
primary 380x80, gaps >=10, inside margin; gate fail-closed with
next steps; rollback confirm-first, Keep MDeck focused); onboarding
5 screens PASS (min 224x88, all x180..1140, one ring, tap+rotary
named); hero v2 KEPT (marginally calmer nose, no regression; still
stylized, not photo-exact). Mock caveats: dry-run app->connector
names + 84 MB backup size illustrative, gate version placeholder.
Unverified: Windows build, on-car onboarding, hero likeness (the maintainer).
Nothing on car, no push.

### Checker output, Phase 4 (verbatim)

```
## Touch targets
- 01-launcher: 6 targets, min 232x132 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 02-boost: 1 targets, min 260x422 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 03-fullscan: 37 targets, min 96x76 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 04-livedata: 6 targets, min 306x204 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 05-settings: 7 targets, min 124x76 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 06-scan-progress: 1 targets, min 300x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 07-fault-detail: 4 targets, min 388x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 08-boost-warning: 1 targets, min 260x422 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 09-diagnostics-busy: 2 targets, min 240x76 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 10-launch: 4 targets, min 152x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 11-strobe: 2 targets, min 152x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 12-service: 4 targets, min 912x76 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 13-updates: 2 targets, min 152x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 21-onboard-welcome: 2 targets, min 224x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 22-onboard-touch: 3 targets, min 224x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 23-onboard-scan: 2 targets, min 224x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 24-onboard-accent: 5 targets, min 224x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 25-onboard-done: 2 targets, min 224x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS

## Installer click/touch targets (1280x800, >=64, primary >=72, gaps >=10, inside 32px window margin)
- 14-installer-inventory: 3 targets, min 224x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS
- 15-installer-dryrun: 3 targets, min 224x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS
- 16-installer-backup: 3 targets, min 224x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS
- 17-installer-progress: 1 targets, min 380x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS
- 18-installer-verify: 3 targets, min 224x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS
- 19-installer-rollback: 2 targets, min 240x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS
- 20-installer-gate: 2 targets, min 224x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS

## Dimensions (final PNGs in design/, exact pixels)
- 01-launcher.png: (1440, 540) want (1440, 540) | PASS
- 02-boost.png: (1440, 540) want (1440, 540) | PASS
- 03-fullscan.png: (1440, 540) want (1440, 540) | PASS
- 04-livedata.png: (1440, 540) want (1440, 540) | PASS
- 05-settings.png: (1440, 540) want (1440, 540) | PASS
- 06-scan-progress.png: (1440, 540) want (1440, 540) | PASS
- 07-fault-detail.png: (1440, 540) want (1440, 540) | PASS
- 08-boost-warning.png: (1440, 540) want (1440, 540) | PASS
- 09-diagnostics-busy.png: (1440, 540) want (1440, 540) | PASS
- 10-launch.png: (1440, 540) want (1440, 540) | PASS
- 11-strobe.png: (1440, 540) want (1440, 540) | PASS
- 12-service-tools.png: (1440, 540) want (1440, 540) | PASS
- 13-updates.png: (1440, 540) want (1440, 540) | PASS
- 14-installer-inventory.png: (1280, 800) want (1280, 800) | PASS
- 15-installer-dryrun.png: (1280, 800) want (1280, 800) | PASS
- 16-installer-backup.png: (1280, 800) want (1280, 800) | PASS
- 17-installer-progress.png: (1280, 800) want (1280, 800) | PASS
- 18-installer-verify.png: (1280, 800) want (1280, 800) | PASS
- 19-installer-rollback.png: (1280, 800) want (1280, 800) | PASS
- 20-installer-gate.png: (1280, 800) want (1280, 800) | PASS
- 21-onboard-welcome.png: (1440, 540) want (1440, 540) | PASS
- 22-onboard-touch.png: (1440, 540) want (1440, 540) | PASS
- 23-onboard-scan.png: (1440, 540) want (1440, 540) | PASS
- 24-onboard-accent.png: (1440, 540) want (1440, 540) | PASS
- 25-onboard-done.png: (1440, 540) want (1440, 540) | PASS
- hero-car.png: (1440, 540) want (1440, 540) | PASS

## Contrast (WCAG, body >=4.5:1, large >=3:1)
- dim on panel-focus: 5.79:1 (need 4.5) PASS
- primary sub on accent: 5.84:1 (need 4.5) PASS
- dim on panel: 6.35:1 (need 4.5) PASS
- dim on panel (footer right): 6.35:1 (need 4.5) PASS
- accent on panel-focus: 6.41:1 (need 4.5) PASS
- fault on panel-focus: 6.47:1 (need 4.5) PASS
- fault on fault-fill: 6.54:1 (need 4.5) PASS
- dim on bg: 7.01:1 (need 4.5) PASS
- accent headline on panel: 7.02:1 (need 3.0) PASS
- accent on panel: 7.02:1 (need 4.5) PASS
- fault headline on panel: 7.09:1 (need 3.0) PASS
- fault on panel: 7.09:1 (need 4.5) PASS
- accent on bg: 7.75:1 (need 4.5) PASS
- primary label (bg) on accent: 7.75:1 (need 4.5) PASS
- muted on panel-focus: 7.80:1 (need 4.5) PASS
- fault on bg: 7.82:1 (need 4.5) PASS
- muted on panel: 8.55:1 (need 4.5) PASS
- warn headline on warn-fill: 8.75:1 (need 3.0) PASS
- warn on warn-fill: 8.75:1 (need 4.5) PASS
- ok on panel-focus: 9.01:1 (need 4.5) PASS
- warn on panel-focus: 9.09:1 (need 4.5) PASS
- muted on bg: 9.43:1 (need 4.5) PASS
- ok on panel: 9.88:1 (need 4.5) PASS
- warn on panel: 9.97:1 (need 4.5) PASS
- ok on bg: 10.90:1 (need 4.5) PASS
- warn on bg: 10.99:1 (need 4.5) PASS
- text on warn-fill: 14.68:1 (need 4.5) PASS
- text on panel-focus: 15.26:1 (need 4.5) PASS
- text on fault-fill: 15.42:1 (need 4.5) PASS
- text on panel: 16.73:1 (need 4.5) PASS
- text on swatch-pill: 18.00:1 (need 4.5) PASS
- text on bg: 18.45:1 (need 4.5) PASS

## Word counts (HU 18 + installer 7 screens, adversarial: fewer words)
- 01-launcher: 55 words
- 02-boost: 38 words
- 03-fullscan: 29 words
- 04-livedata: 43 words
- 05-settings: 37 words
- 06-scan-progress: 24 words
- 07-fault-detail: 31 words
- 08-boost-warning: 42 words
- 09-diagnostics-busy: 36 words
- 10-launch: 31 words
- 11-strobe: 27 words
- 12-service: 26 words
- 13-updates: 29 words
- 21-onboard-welcome: 45 words
- 22-onboard-touch: 50 words
- 23-onboard-scan: 58 words
- 24-onboard-accent: 34 words
- 25-onboard-done: 43 words
- 14-installer-inventory: 47 words
- 15-installer-dryrun: 43 words
- 16-installer-backup: 52 words
- 17-installer-progress: 49 words
- 18-installer-verify: 46 words
- 19-installer-rollback: 55 words
- 20-installer-gate: 74 words

## Self-test (negative: bad geometry must be flagged)
- overlapping pair flagged: A/B overlap 102x204 | PASS
- contained target flagged: A/B overlap 100x100 | PASS
- wide stacked rows, 5px gap flagged: A/B gap 5 | PASS
- touching edges flagged as gap 0: A/B gap 0 | PASS
- 13px gap clean: no issues | PASS

RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims 26/26, contrast 32/32, self-test PASS)
```


## Phase 4 fix QA (p4fix) — mock data vs framework allocation

Independent QA verdict addressed: mechanical PASS, mock data FAIL
(dry-run renumber table wrong vs `framework/mdeck/installer.py` APPS +
`docs/v1-manifest.md` §2; Health/Sport Owl shown retiring though
OwlDrive is foreign/untouched; "260–274" included reserved 273/274).
This section supersedes the Phase 4 mock-caveat lines above.

Method: every installer (14–20) and onboarding (21–25) string audited
against the allocation — default set 11 apps, connectors 260–270
(260 Gauges, 261 Shift, 262 Warm-up, 263 Launch, 264 Fault codes,
265 MStrobe, 266 MTools, 267 MService, 268 Save diagnostics, 269 Sport,
270 RoadJet); 271 AirPlay optional, 272 Tune conditional, 273 Updates +
274 launcher reserved, not installed; clashes 243
MStrobe/DeckAppearance, 244 MHybrid/SportDeck, 246
SaveDiag/ID6FullSportDeck, 247 MTools/ID6FullDPFDeck, 248
Airplay/ID6FullDeckAppearance; OwlDrive/NBT-AAD/foreign untouched,
never retiring. Re-rendered `rounds/p4fix/` (12 PNGs + contact sheets,
viewed; 15 full-size, no clipping), final byte-identical (cmp 12/12).

Verdict: PASS. 15 table now lists the exact 11-app default set with
main-legacy/clash per row plus 271/272/273/274 status lines; 14 clash
list is 243·244·246·247·248; 16 has no invented backup size ("size
measured on copy") and no 243–248 backup claim; 17/18/19 say "11 apps ·
260–270"; 18/25 open Gauges (260), not a launcher; 20 gate accepts
W20204I / V20153I with the found string labelled "(EXAMPLE)";
onboarding no longer implies a launcher home, an Updates app, or a
20-second scan. Remaining example state (inventory contents, 62%
progress, gate found string) is labelled or generic on screen.
Geometry unchanged; checker ALL PASS, exit 0. Nothing on car, no push,
no logos.

### Checker output, Phase 4 fix (verbatim)

```
## Touch targets
- 01-launcher: 6 targets, min 232x132 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 02-boost: 1 targets, min 260x422 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 03-fullscan: 37 targets, min 96x76 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 04-livedata: 6 targets, min 306x204 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 05-settings: 7 targets, min 124x76 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 06-scan-progress: 1 targets, min 300x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 07-fault-detail: 4 targets, min 388x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 08-boost-warning: 1 targets, min 260x422 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 09-diagnostics-busy: 2 targets, min 240x76 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 10-launch: 4 targets, min 152x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 11-strobe: 2 targets, min 152x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 12-service: 4 targets, min 912x76 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 13-updates: 2 targets, min 152x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 21-onboard-welcome: 2 targets, min 224x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 22-onboard-touch: 3 targets, min 224x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 23-onboard-scan: 2 targets, min 224x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 24-onboard-accent: 5 targets, min 224x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 25-onboard-done: 2 targets, min 224x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS

## Installer click/touch targets (1280x800, >=64, primary >=72, gaps >=10, inside 32px window margin)
- 14-installer-inventory: 3 targets, min 224x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS
- 15-installer-dryrun: 3 targets, min 224x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS
- 16-installer-backup: 3 targets, min 224x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS
- 17-installer-progress: 1 targets, min 380x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS
- 18-installer-verify: 3 targets, min 224x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS
- 19-installer-rollback: 2 targets, min 240x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS
- 20-installer-gate: 2 targets, min 224x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS

## Dimensions (final PNGs in design/, exact pixels)
- 01-launcher.png: (1440, 540) want (1440, 540) | PASS
- 02-boost.png: (1440, 540) want (1440, 540) | PASS
- 03-fullscan.png: (1440, 540) want (1440, 540) | PASS
- 04-livedata.png: (1440, 540) want (1440, 540) | PASS
- 05-settings.png: (1440, 540) want (1440, 540) | PASS
- 06-scan-progress.png: (1440, 540) want (1440, 540) | PASS
- 07-fault-detail.png: (1440, 540) want (1440, 540) | PASS
- 08-boost-warning.png: (1440, 540) want (1440, 540) | PASS
- 09-diagnostics-busy.png: (1440, 540) want (1440, 540) | PASS
- 10-launch.png: (1440, 540) want (1440, 540) | PASS
- 11-strobe.png: (1440, 540) want (1440, 540) | PASS
- 12-service-tools.png: (1440, 540) want (1440, 540) | PASS
- 13-updates.png: (1440, 540) want (1440, 540) | PASS
- 14-installer-inventory.png: (1280, 800) want (1280, 800) | PASS
- 15-installer-dryrun.png: (1280, 800) want (1280, 800) | PASS
- 16-installer-backup.png: (1280, 800) want (1280, 800) | PASS
- 17-installer-progress.png: (1280, 800) want (1280, 800) | PASS
- 18-installer-verify.png: (1280, 800) want (1280, 800) | PASS
- 19-installer-rollback.png: (1280, 800) want (1280, 800) | PASS
- 20-installer-gate.png: (1280, 800) want (1280, 800) | PASS
- 21-onboard-welcome.png: (1440, 540) want (1440, 540) | PASS
- 22-onboard-touch.png: (1440, 540) want (1440, 540) | PASS
- 23-onboard-scan.png: (1440, 540) want (1440, 540) | PASS
- 24-onboard-accent.png: (1440, 540) want (1440, 540) | PASS
- 25-onboard-done.png: (1440, 540) want (1440, 540) | PASS
- hero-car.png: (1440, 540) want (1440, 540) | PASS

## Contrast (WCAG, body >=4.5:1, large >=3:1)
- dim on panel-focus: 5.79:1 (need 4.5) PASS
- primary sub on accent: 5.84:1 (need 4.5) PASS
- dim on panel: 6.35:1 (need 4.5) PASS
- dim on panel (footer right): 6.35:1 (need 4.5) PASS
- accent on panel-focus: 6.41:1 (need 4.5) PASS
- fault on panel-focus: 6.47:1 (need 4.5) PASS
- fault on fault-fill: 6.54:1 (need 4.5) PASS
- dim on bg: 7.01:1 (need 4.5) PASS
- accent headline on panel: 7.02:1 (need 3.0) PASS
- accent on panel: 7.02:1 (need 4.5) PASS
- fault headline on panel: 7.09:1 (need 3.0) PASS
- fault on panel: 7.09:1 (need 4.5) PASS
- accent on bg: 7.75:1 (need 4.5) PASS
- primary label (bg) on accent: 7.75:1 (need 4.5) PASS
- muted on panel-focus: 7.80:1 (need 4.5) PASS
- fault on bg: 7.82:1 (need 4.5) PASS
- muted on panel: 8.55:1 (need 4.5) PASS
- warn headline on warn-fill: 8.75:1 (need 3.0) PASS
- warn on warn-fill: 8.75:1 (need 4.5) PASS
- ok on panel-focus: 9.01:1 (need 4.5) PASS
- warn on panel-focus: 9.09:1 (need 4.5) PASS
- muted on bg: 9.43:1 (need 4.5) PASS
- ok on panel: 9.88:1 (need 4.5) PASS
- warn on panel: 9.97:1 (need 4.5) PASS
- ok on bg: 10.90:1 (need 4.5) PASS
- warn on bg: 10.99:1 (need 4.5) PASS
- text on warn-fill: 14.68:1 (need 4.5) PASS
- text on panel-focus: 15.26:1 (need 4.5) PASS
- text on fault-fill: 15.42:1 (need 4.5) PASS
- text on panel: 16.73:1 (need 4.5) PASS
- text on swatch-pill: 18.00:1 (need 4.5) PASS
- text on bg: 18.45:1 (need 4.5) PASS

## Word counts (HU 18 + installer 7 screens, adversarial: fewer words)
- 01-launcher: 55 words
- 02-boost: 38 words
- 03-fullscan: 29 words
- 04-livedata: 43 words
- 05-settings: 37 words
- 06-scan-progress: 24 words
- 07-fault-detail: 31 words
- 08-boost-warning: 42 words
- 09-diagnostics-busy: 36 words
- 10-launch: 31 words
- 11-strobe: 27 words
- 12-service: 26 words
- 13-updates: 29 words
- 21-onboard-welcome: 47 words
- 22-onboard-touch: 50 words
- 23-onboard-scan: 56 words
- 24-onboard-accent: 35 words
- 25-onboard-done: 48 words
- 14-installer-inventory: 66 words
- 15-installer-dryrun: 102 words
- 16-installer-backup: 74 words
- 17-installer-progress: 66 words
- 18-installer-verify: 60 words
- 19-installer-rollback: 75 words
- 20-installer-gate: 85 words

## Self-test (negative: bad geometry must be flagged)
- overlapping pair flagged: A/B overlap 102x204 | PASS
- contained target flagged: A/B overlap 100x100 | PASS
- wide stacked rows, 5px gap flagged: A/B gap 5 | PASS
- touching edges flagged as gap 0: A/B gap 0 | PASS
- 13px gap clean: no issues | PASS

RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims 26/26, contrast 32/32, self-test PASS)
```

## Phase 5 QA (Team 2) — emulator specs, focus, day palette, states, hero pack

Method: read DESIGN/QA/layout/checker/manifest + framework
f90logic/scan/input (bindings verified by grep: every class/field named
in SCREEN-SPECS.md exists in framework/mdeck/*.py; GAPs named where no
logic exists). Checker extended (focus completeness/no-traps/touch
parity, day contrast, state dims, focus negative self-tests) and re-run
exit 0. State renders viewed as contact sheets + full-size day launcher
and partial-scan crop; fixes: day tile icons redrawn in day ink (night
white details vanish on light), installer-error rail footer corrected
from "do not turn off" to stopped-safely. Hero contact sheets viewed.

Verdicts: focus 25/25 PASS mechanically (incl. declared exceptions 11
Start-disabled, 17 Back-locked/Cancel-escape; status-only AirPlay/
Android Auto mechanically barred from targets/focus); day contrast
32/32 PASS (min 4.70:1 ok on panel-focus) alongside night 32/32 (min
5.79:1); state dims 10/10 exact; 25x5 state matrix complete with N/A
only where reasoned; hero pack honest (stylized, not photo-exact).
Unverified: emulator/car touch + key height, swipe, renderer, glare,
day/night switch signal, DID scalings, alert threshold, hero likeness
(the maintainer). Nothing on car, no push, no logos/photos/data.

### Checker output, Phase 5 (verbatim)

```
## Touch targets
- 01-launcher: 6 targets, min 232x132 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 02-boost: 1 targets, min 260x422 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 03-fullscan: 37 targets, min 96x76 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 04-livedata: 6 targets, min 306x204 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 05-settings: 7 targets, min 124x76 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 06-scan-progress: 1 targets, min 300x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 07-fault-detail: 4 targets, min 388x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 08-boost-warning: 1 targets, min 260x422 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 09-diagnostics-busy: 2 targets, min 240x76 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 10-launch: 4 targets, min 152x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 11-strobe: 2 targets, min 152x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 12-service: 4 targets, min 912x76 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 13-updates: 2 targets, min 152x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 21-onboard-welcome: 2 targets, min 224x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 22-onboard-touch: 3 targets, min 224x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 23-onboard-scan: 2 targets, min 224x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 24-onboard-accent: 5 targets, min 224x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS
- 25-onboard-done: 2 targets, min 224x88 | undersize: none | overlaps: none | tight gaps: none | outside proven x180..1140: none | PASS

## Installer click/touch targets (1280x800, >=64, primary >=72, gaps >=10, inside 32px window margin)
- 14-installer-inventory: 3 targets, min 224x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS
- 15-installer-dryrun: 3 targets, min 224x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS
- 16-installer-backup: 3 targets, min 224x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS
- 17-installer-progress: 1 targets, min 380x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS
- 18-installer-verify: 3 targets, min 224x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS
- 19-installer-rollback: 2 targets, min 240x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS
- 20-installer-gate: 2 targets, min 224x80 | undersize: none | overlaps: none | tight gaps: none | outside margin: none | PASS

## Dimensions (final PNGs in design/, exact pixels)
- 01-launcher.png: (1440, 540) want (1440, 540) | PASS
- 02-boost.png: (1440, 540) want (1440, 540) | PASS
- 03-fullscan.png: (1440, 540) want (1440, 540) | PASS
- 04-livedata.png: (1440, 540) want (1440, 540) | PASS
- 05-settings.png: (1440, 540) want (1440, 540) | PASS
- 06-scan-progress.png: (1440, 540) want (1440, 540) | PASS
- 07-fault-detail.png: (1440, 540) want (1440, 540) | PASS
- 08-boost-warning.png: (1440, 540) want (1440, 540) | PASS
- 09-diagnostics-busy.png: (1440, 540) want (1440, 540) | PASS
- 10-launch.png: (1440, 540) want (1440, 540) | PASS
- 11-strobe.png: (1440, 540) want (1440, 540) | PASS
- 12-service-tools.png: (1440, 540) want (1440, 540) | PASS
- 13-updates.png: (1440, 540) want (1440, 540) | PASS
- 14-installer-inventory.png: (1280, 800) want (1280, 800) | PASS
- 15-installer-dryrun.png: (1280, 800) want (1280, 800) | PASS
- 16-installer-backup.png: (1280, 800) want (1280, 800) | PASS
- 17-installer-progress.png: (1280, 800) want (1280, 800) | PASS
- 18-installer-verify.png: (1280, 800) want (1280, 800) | PASS
- 19-installer-rollback.png: (1280, 800) want (1280, 800) | PASS
- 20-installer-gate.png: (1280, 800) want (1280, 800) | PASS
- 21-onboard-welcome.png: (1440, 540) want (1440, 540) | PASS
- 22-onboard-touch.png: (1440, 540) want (1440, 540) | PASS
- 23-onboard-scan.png: (1440, 540) want (1440, 540) | PASS
- 24-onboard-accent.png: (1440, 540) want (1440, 540) | PASS
- 25-onboard-done.png: (1440, 540) want (1440, 540) | PASS
- hero-car.png: (1440, 540) want (1440, 540) | PASS

## Contrast (WCAG, body >=4.5:1, large >=3:1)
- dim on panel-focus: 5.79:1 (need 4.5) PASS
- primary sub on accent: 5.84:1 (need 4.5) PASS
- dim on panel: 6.35:1 (need 4.5) PASS
- dim on panel (footer right): 6.35:1 (need 4.5) PASS
- accent on panel-focus: 6.41:1 (need 4.5) PASS
- fault on panel-focus: 6.47:1 (need 4.5) PASS
- fault on fault-fill: 6.54:1 (need 4.5) PASS
- dim on bg: 7.01:1 (need 4.5) PASS
- accent headline on panel: 7.02:1 (need 3.0) PASS
- accent on panel: 7.02:1 (need 4.5) PASS
- fault headline on panel: 7.09:1 (need 3.0) PASS
- fault on panel: 7.09:1 (need 4.5) PASS
- accent on bg: 7.75:1 (need 4.5) PASS
- primary label (bg) on accent: 7.75:1 (need 4.5) PASS
- muted on panel-focus: 7.80:1 (need 4.5) PASS
- fault on bg: 7.82:1 (need 4.5) PASS
- muted on panel: 8.55:1 (need 4.5) PASS
- warn headline on warn-fill: 8.75:1 (need 3.0) PASS
- warn on warn-fill: 8.75:1 (need 4.5) PASS
- ok on panel-focus: 9.01:1 (need 4.5) PASS
- warn on panel-focus: 9.09:1 (need 4.5) PASS
- muted on bg: 9.43:1 (need 4.5) PASS
- ok on panel: 9.88:1 (need 4.5) PASS
- warn on panel: 9.97:1 (need 4.5) PASS
- ok on bg: 10.90:1 (need 4.5) PASS
- warn on bg: 10.99:1 (need 4.5) PASS
- text on warn-fill: 14.68:1 (need 4.5) PASS
- text on panel-focus: 15.26:1 (need 4.5) PASS
- text on fault-fill: 15.42:1 (need 4.5) PASS
- text on panel: 16.73:1 (need 4.5) PASS
- text on swatch-pill: 18.00:1 (need 4.5) PASS
- text on bg: 18.45:1 (need 4.5) PASS

## Focus order (completeness, no traps, touch parity)
- 01-launcher: 6 focusable, default 'Boost', disabled none, BACK -> BMW home (exit MDeck) | PASS
- 02-boost: 1 focusable, default 'centre card', disabled none, BACK -> 01-launcher | PASS
- 03-fullscan: 37 focusable, default 'Rescan', disabled none, BACK -> 01-launcher | PASS
- 04-livedata: 6 focusable, default 'Oil', disabled none, BACK -> 01-launcher | PASS
- 05-settings: 7 focusable, default 'Accent', disabled none, BACK -> 01-launcher | PASS
- 06-scan-progress: 1 focusable, default 'Cancel', disabled none, BACK -> 03-fullscan (stop scan, partial labelled) | PASS
- 07-fault-detail: 4 focusable, default 'Save report', disabled none, BACK -> 03-fullscan | PASS
- 08-boost-warning: 1 focusable, default 'centre card', disabled none, BACK -> 01-launcher | PASS
- 09-diagnostics-busy: 2 focusable, default 'Wait', disabled none, BACK -> 01-launcher | PASS
- 10-launch: 4 focusable, default 'Arm timer', disabled none, BACK -> 01-launcher | PASS
- 11-strobe: 1 focusable, default 'Back', disabled ['Start (disabled)'], BACK -> 01-launcher | PASS
- 12-service: 4 focusable, default 'Save diagnostics', disabled none, BACK -> 01-launcher | PASS
- 13-updates: 2 focusable, default 'Check now', disabled none, BACK -> 01-launcher | PASS
- 14-installer-inventory: 3 focusable, default 'Review changes', disabled none, BACK -> Close installer | PASS
- 15-installer-dryrun: 3 focusable, default 'Make backup', disabled none, BACK -> 14-installer-inventory | PASS
- 16-installer-backup: 3 focusable, default 'Start install', disabled none, BACK -> 15-installer-dryrun | PASS
- 17-installer-progress: 1 focusable, default 'Cancel safely', disabled none, BACK -> none while writing: Cancel safely only | PASS
- 18-installer-verify: 3 focusable, default 'Done', disabled none, BACK -> Done (close installer) | PASS
- 19-installer-rollback: 2 focusable, default 'Keep MDeck', disabled none, BACK -> Keep MDeck (close, no restore) | PASS
- 20-installer-gate: 2 focusable, default 'Close', disabled none, BACK -> Close installer | PASS
- 21-onboard-welcome: 2 focusable, default 'Start', disabled none, BACK -> Gauges (260), guide skipped | PASS
- 22-onboard-touch: 3 focusable, default 'Tap demo', disabled none, BACK -> 21-onboard-welcome | PASS
- 23-onboard-scan: 2 focusable, default 'Run first scan', disabled none, BACK -> 22-onboard-touch | PASS
- 24-onboard-accent: 5 focusable, default 'Use M Dark', disabled none, BACK -> 23-onboard-scan | PASS
- 25-onboard-done: 2 focusable, default 'Open Gauges', disabled none, BACK -> 24-onboard-accent | PASS

## Contrast, day palette (WCAG, body >=4.5:1, large >=3:1)
- day ok on panel-focus: 4.70:1 (need 4.5) PASS
- day ok on bg: 5.01:1 (need 4.5) PASS
- day primary sub on accent: 5.10:1 (need 4.5) PASS
- day accent on panel-focus: 5.13:1 (need 4.5) PASS
- day accent on bg: 5.47:1 (need 4.5) PASS
- day fault on panel-focus: 5.60:1 (need 4.5) PASS
- day fault on fault-fill: 5.77:1 (need 4.5) PASS
- day ok on panel: 5.85:1 (need 4.5) PASS
- day fault on bg: 5.97:1 (need 4.5) PASS
- day dim on panel-focus: 6.03:1 (need 4.5) PASS
- day warn on panel-focus: 6.10:1 (need 4.5) PASS
- day accent headline on panel: 6.38:1 (need 3.0) PASS
- day accent on panel: 6.38:1 (need 4.5) PASS
- day primary label (white) on accent: 6.38:1 (need 4.5) PASS
- day dim on bg: 6.43:1 (need 4.5) PASS
- day warn on bg: 6.50:1 (need 4.5) PASS
- day warn headline on warn-fill: 6.71:1 (need 3.0) PASS
- day warn on warn-fill: 6.71:1 (need 4.5) PASS
- day fault headline on panel: 6.96:1 (need 3.0) PASS
- day fault on panel: 6.96:1 (need 4.5) PASS
- day dim on panel: 7.50:1 (need 4.5) PASS
- day dim on panel (footer right): 7.50:1 (need 4.5) PASS
- day warn on panel: 7.58:1 (need 4.5) PASS
- day muted on panel-focus: 7.99:1 (need 4.5) PASS
- day muted on bg: 8.52:1 (need 4.5) PASS
- day muted on panel: 9.93:1 (need 4.5) PASS
- day text on panel-focus: 14.59:1 (need 4.5) PASS
- day text on fault-fill: 15.05:1 (need 4.5) PASS
- day text on bg: 15.55:1 (need 4.5) PASS
- day text on warn-fill: 16.05:1 (need 4.5) PASS
- day text on panel: 18.14:1 (need 4.5) PASS
- day text on swatch-pill: 18.14:1 (need 4.5) PASS

## Dimensions (Phase 5 state renders in design/states/)
- states/02-boost-loading.png: (1440, 540) want (1440, 540) | PASS
- states/02-boost-stale.png: (1440, 540) want (1440, 540) | PASS
- states/04-livedata-stale.png: (1440, 540) want (1440, 540) | PASS
- states/03-fullscan-partial.png: (1440, 540) want (1440, 540) | PASS
- states/10-launch-gate-moving.png: (1440, 540) want (1440, 540) | PASS
- states/12-service-busy.png: (1440, 540) want (1440, 540) | PASS
- states/01-launcher-day.png: (1440, 540) want (1440, 540) | PASS
- states/02-boost-day.png: (1440, 540) want (1440, 540) | PASS
- states/14-installer-nocar.png: (1280, 800) want (1280, 800) | PASS
- states/17-installer-error.png: (1280, 800) want (1280, 800) | PASS

## Word counts (HU 18 + installer 7 screens, adversarial: fewer words)
- 01-launcher: 55 words
- 02-boost: 38 words
- 03-fullscan: 29 words
- 04-livedata: 43 words
- 05-settings: 37 words
- 06-scan-progress: 24 words
- 07-fault-detail: 31 words
- 08-boost-warning: 42 words
- 09-diagnostics-busy: 36 words
- 10-launch: 31 words
- 11-strobe: 27 words
- 12-service: 26 words
- 13-updates: 29 words
- 21-onboard-welcome: 47 words
- 22-onboard-touch: 50 words
- 23-onboard-scan: 56 words
- 24-onboard-accent: 35 words
- 25-onboard-done: 48 words
- 14-installer-inventory: 66 words
- 15-installer-dryrun: 102 words
- 16-installer-backup: 74 words
- 17-installer-progress: 66 words
- 18-installer-verify: 60 words
- 19-installer-rollback: 75 words
- 20-installer-gate: 85 words

## Self-test (negative: bad geometry must be flagged)
- focus complete order clean: no issues | PASS
- focus missing element flagged: focus+disabled != targets (missing ['B'], extra []) | PASS
- focus duplicate flagged: duplicate in focus order | PASS
- focus default not focusable flagged: default 'B' not focusable | PASS
- focus trap (no BACK) flagged: no BACK destination (trap) | PASS
- focus disabled without reason flagged: disabled 'B' has no reason | PASS
- status-only target flagged: status-only row 'AirPlay' is a target/focusable; status-only row 'AirPlay' is a target/focusable | PASS
- overlapping pair flagged: A/B overlap 102x204 | PASS
- contained target flagged: A/B overlap 100x100 | PASS
- wide stacked rows, 5px gap flagged: A/B gap 5 | PASS
- touching edges flagged as gap 0: A/B gap 0 | PASS
- 13px gap clean: no issues | PASS

RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims 26/26, contrast 32/32, focus 25/25, day contrast 32/32, state dims 10/10, self-test PASS)
```

## Phase 6 note
Superseded counts above (32/32, Use M Dark) are historical. Current: contrast 36/36, Use accent, checker ALL PASS. See QA-PHASE6-UI.md.
