# MDeck Suite Phase 13 — Auditor C: UI / touch (independent)

Date: 2026-12-14. PC only, read-only except this report. No rebuild,
no push, `framework/installer-exe/` untouched. Audited state: design
25 screens + 38 state renders (25 day + 13 state) + hero-car +
contact sheets, against canonical bundles **9.3.9-rc1** slim/full.
Prior record read: `phase12-reaudit-c.md`, `phase12-fix2-ui.md`
(incl. R-C12-1/2/3 fix section), `design/HERO-LICENCE.md`,
GALLERY/DESIGN/SCREEN-SPECS current notes.

Viewed myself: both contact sheets (night 25, day 25) and full-size
01, 02, 03, 05, 11, 14, 15, 19, 22, 25, hero-car, states
01-day, 11-ready, 14-nocar, 17-error, 18-firstopen, 20-foreign.

## Checker re-run (by this auditor, exact)

Checker inspected first: read-only (opens files/PNGs, no writes);
run with `PYTHONDONTWRITEBYTECODE=1 python3 design/src/check_ui.py`
-> exit 0:

> RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims 26/26,
> contrast 36/36, focus 25/25, state focus 99/99 (+6 redirect, 20 N/A
> = 125), hero band PASS, day contrast 36/36, state dims 38/38,
> terminology/gallery PASS, grid PASS, focus-pixel 50/50,
> primary-fill/rail 56/56, font-floor PASS, self-test PASS)

Supporting lines in the same run: proven key row x316..1124,
49/92 HU targets outside it; 45 HU targets exactly 76px, 12
primaries exactly 88px, 03 grid 96x76/10px gaps; night contrast
worst 5.79:1 (dim on panel-focus), day worst 5.10:1 (day primary
sub on accent); font floor >=14px, decision points >=15px;
bundle-truth line reads 9.3.9-rc1 from the dist manifest at runtime.
**But see C13-01: this PASS coexists with two current state renders
still stating the superseded 9.3.7-rc1.** The checker validates
declared words/layout/palette and sampled pixels (focus ring,
primary fill, rail, hero band); it does not OCR PNG text, and its
stale-version lists do not include 9.3.7.

## Bundle truth 9.3.9-rc1 (re-measured, not taken from screens)

- Slim `mdeck-suite-9.3.9-rc1-slim.zip`: 8,931,691 B, 120 entries,
  sha256 `fe0b71a6bf40ac5d7588238cb98a2a695117d31dce90cbc22622b9901c291ea1`.
- Full `mdeck-suite-9.3.9-rc1.zip`: 18,743,910 B, 215 entries,
  sha256 `bdcf3e7884690deed1b4731b806b81c821eca9061e4edc7830e208bd653f090b`.
- Manifests read directly: default 260-270 in both (Gauges 9.3,
  Shift 5.3, Warm-up 8.7, Launch 12.7, Fault codes/HealthOwlFS 1.9
  exact-36 seed, Strobe (parked only) 3.1 gates OFF, Tools 10.9,
  Service 12.8, Save diagnostics 1.6, Sport 0.3, RoadJet 0.4 MB;
  67.0 MB / 106 files); full adds 271 AirPlay 2.4, 272 tune
  3.0/4.3/7.6, 274 M Apps 34.7, extras 105 6.9 / 112 0.1 / 118 0.1;
  personal-only exactly [105, 271, 272]; 273 in `missing[]`.
  Screen 15's table matches this row for row, including
  "right bank 0x12 only", "274 INSTEAD of 260-263/265",
  "273 absent". Screens 13/14/16/17/18/19/20, 18-firstopen,
  20-foreign, GALLERY.md, SCREEN-SPECS/BINDING fix2 notes and
  user-guide all state 9.3.9-rc1 with correct sizes/entries.
- Neither zip contains a hero/pngwing/nbt-aad/nbtapps entry, and no
  zip entry is byte-identical to any file in `design/hero-src/` or
  `design/hero-art/` (re-hashed by this auditor). Shipped
  `extras-usb/mtools-picture.png` is the original programmatic art
  (42,098 B, sha256 `9bd86eb1...f5208`) in both bundles.

## Findings

### C13-01 (Medium) — two current installer state renders still state superseded 9.3.7-rc1; checker cannot see it

`design/states/14-installer-nocar.png` and
`design/states/17-installer-error.png` both render
"Bundle 9.3.7-rc1 / slim 8.9 MB · 120 entries / full 18.7 MB ·
215 entries" in the step rail (viewed full-size). 9.3.7-rc1 is
superseded and the installer refuses to install it; every other
current installer screen/state states 9.3.9-rc1. The renders date
from the 9.3.7 era (13:10) while the 9.3.9 screens are 13:51;
the shared shell source (`render6.py:105`) already says 9.3.9-rc1,
so these PNGs were simply not re-rendered in the relabel, and
nothing caught it:

- `layout.py` STATE_WORDS for both states omit the bundle line, so
  the declared-words check has nothing to compare.
- `check_ui.py` stale lists ban 9.2.1/9.3.3/9.3.5/9.3.6 but not
  9.3.4/9.3.7 (or a future 9.3.8/9.3.9), in words, docs and render
  sources alike.
- No OCR/pixel-text check exists, so PNG-only text drift is
  invisible by construction.

This directly contradicts the current claim in SCREEN-SPECS fix2
note / GALLERY.md that the checker "fails on a bump until
relabelled wherever design states it". Sizes/entries happen to be
unchanged at rounded precision and both screens are labelled
concept/example, which caps this at Medium, but a superseded
bundle version on a current screen is exactly the truth class
Phase 12 fix2 was meant to close. Fix direction (not done here):
re-render both states from current source; add the bundle line to
their STATE_WORDS; derive the stale list from "any 9.3.x-rcN that
is not the runtime truth" instead of a hand list; add a negative
self-test with 9.3.7.

### C13-02 (Low) — destructive Restore is blue-filled on 17-error, dark on 19; primary-fill guard does not cover state renders

19-rollback draws Restore backup dark/de-emphasised with Keep
MDeck default-focused (the named safety exception). The
17-installer-error state draws Restore backup as the blue-filled
primary (Close holds focus, Try again demoted dark). Focus safety
is fine in both, and "restore is the recommended next step after a
failed verify" is a defensible reading, but the fill language now
says opposite things about the same destructive action on two
screens, and the checker's primary-fill 56/56 + "destructive
Restore unfilled" self-test only sample the 25 base screens, so
the state render is outside the guard either way. Decide one
rule (restore never filled, or filled-when-recommended-but-never-
default) and extend the guard to state renders.

### C13-03 (Low) — footer input chips are button-styled dead taps outside the design zone

Every HU/onboarding screen draws Tap/Rotate/Press/Back chips
(~26px tall, starting x38, `render2.py:52` / `render7.py:51`) in
the same filled-outline style as real controls. They are legends,
not targets: not in TARGETS, below the 76px floor, partly left of
the design zone x180, and unlike the status rails they carry no
DISPLAY ONLY / not-tappable label. On a touch-first reading the
Back chip in particular invites a tap that does nothing — the
same dead-tap class C12-08 flagged for rails, mitigated there by
labelling and not mitigated here. Residual ergonomics, not a
truth defect; the footer does correctly name the physical inputs.

## Touch zones: UNVERIFIED mitigation truth — holds, with the C13-03 nit

The mitigation story is stated honestly everywhere it matters and
I found no overclaim in current screens/docs:

- 22-onboard-touch itself says "demo only · design zone x180..1140,
  touch UNVERIFIED on W20204I" and "Controller — proven path /
  Proven key row x316..1124 only". GALLERY header, SCREEN-SPECS
  input model, DESIGN/BINDING fix2 notes and checker output all
  carry design-zone-inferred / proven-key-row-only / 49/92 census /
  36px-vs->=76px height conflict. "Proven x180" survives only in
  historical QA-PHASE7/8/9-UI.md and QA-UI.md cycle records, not in
  current docs or screens.
- Evidence chain for the key row is cited, not asserted:
  v1-manifest §1 (OwlDrive v2.23 car-tested key row, fixed slots
  x316..1124, emulator taps >~x1140 dead). That proves one 36px
  row on OwlDrive's full-screen pages; the docs correctly do not
  transfer it to MDeck's distributed >=76px targets.
- Mitigations are real as design, unproven as car behaviour, and
  labelled so: controller rotate/press/BACK with spatial order and
  safe defaults (checker-enforced, see below), tap-direct primaries
  (03 Rescan), DISPLAY ONLY rails, status-only rows barred from
  targets (05 AirPlay/NBT-AAD), swipe always with a tap equivalent
  and swipe itself labelled unverified (SCREEN-SPECS), long-press
  never the only path. Native screens remain concepts; car-proven
  0/11, MDeck-native QNX 0/15, stated on screens and in docs.
- Geometry residuals unchanged and honestly labelled: 03 packs 37
  targets at the floor (96x76, 10px gaps), Rescan is up to 36
  detents from the ECU1 default under the clamped model, 05 rotate
  jumps Accent -> swatches (right panel) -> Cluster/Diagnostics
  (left) -> Apply, 01's six tiles do not map 1:1 to the 11-app set
  (Live Data/Home no connector, labelled).

## Focus / contrast / day-night — verified as far as host checks reach

- Focus: defaults and spatial order as drawn match the checker on
  every screen viewed (01 Gauges, 03 ECU1 with Rescan last and
  spined, 05 Accent, 11 Back with Start disabled+reason, 14 Review
  changes, 15 Print plan default while Make backup is the filled
  primary — primary != default where the consequential action sits,
  19 Keep MDeck, 22 Next with Back/demo reachable in reverse,
  25 Open Gauges). Focus ring sampled in pixels night+day 50/50;
  selected-vs-focus language on 05 (inner outline + SELECTED tag vs
  blue ring) renders as documented. State focus 99/99 + 6 redirect
  + 20 N/A is a declared-spec census, not 99 rendered frames —
  only 13 non-day states are rendered — and GALLERY states the
  render count correctly (38), so this is a scope note, not a
  finding.
- Contrast: 36/36 night (worst 5.79:1) and 36/36 day (worst
  5.10:1) are palette-pair arithmetic; GALLERY/DESIGN/checker all
  say so and call glare/arm-length legibility UNVERIFIED. Font
  floor 14px / decision >=15px enforced with negative tests.
  Disabled labels muted with amber reason sublabels (11 Start
  "park to enable", 13 Check now, 16 Start) render legibly at
  full size. Dense 15 table is the thinnest legibility case and
  no doc claims it proven-readable in-car.
- Day/night: all 25 day renders exist, same geometry/focus, day
  contact sheet header states "switch trigger TBD"; screens carry
  "Day concept · switch trigger TBD" (01-day footer) and 05 states
  "Day switch TBD" on screen. Hero plate stays dark navy in day
  by design (opaque-paint regression check passes; caption sits
  below the plate on 11-day). Installer day variants are palette
  swaps of a concept wizard, labelled day concept; no screen
  claims an automatic switch exists.

## Installer screens vs 9.3.9 bundle truth — exact except C13-01

14-20 + 18-firstopen + 20-foreign match the re-measured manifest
(see above): version, slim/full sizes and entries, default
260-270 = 67.0 MB/106 files, per-app rows, personal-only
271/272/105, 274 instead-of, 273 absent, exact-36 seed, Strobe
(parked only) gates OFF, gateway-auto exceptions, sidecar-first
and dry-run sequence. Concept truth holds: every screen is headed
"Installer plan · concept wizard", states shipped install is
installer.py CLI + manual SSH, and every drawn button names its
CLI/manual equivalent in its sublabel (14 Check again/Review
changes, 15 Print plan/Make backup, 16 Change folder/Start locked,
17 Stop between folders, 18/18-firstopen Restore/Copy summary,
19 Restore "manual SSH · no confirm screen", 20/20-foreign Copy
details). Step rails never show green done steps; example state
is amber/"(ex.)" throughout; NBT-AAD is foreign/detection-only on
every installer screen and state viewed, never a target or sender.
The two exceptions are C13-01 (stale 9.3.7 rail on 14-nocar /
17-error) and C13-02 (Restore fill on 17-error). No screen claims
a Windows/USB/GUI installer ships; user-guide says the same.

## Hero likeness / LCI labelling — R-C12-1/2/3 genuinely closed

- On-screen labelling (R-C12-1) verified on the renders, not the
  fix report: 01 night+day eyebrow "ILLUSTRATION · 2021 LCI
  LINEART" + caption "2021 LCI lineart · your car is pre-LCI ·
  likeness unverified"; 11/11-ready caption under the top-view
  plate (front/rear rail views share the caption; no separate
  caption adjacent to the small rail art — acceptable, same set,
  noted as a nit only); 25 subtitle "M5 F90 pre-LCI · twin DME ·
  art: 2021 LCI lineart" + footer; hero-car caption adds
  "PNGWing reference-only (HERO-LICENCE.md)"; gallery sheet header
  repeats LCI-vs-pre-LCI + likeness UNVERIFIED. Checker
  hero_lci_issues() + negative test pass.
- Likeness itself: side art is a true F90 sedan silhouette
  (proportions, Hofmeister kink, side gill); front view is
  unambiguously LCI (joined kidneys, slim lamps), rear shows LCI
  tails/quad tips; wheels are multi-spoke, not the maintainer's S101SC or
  stock; colour/stance/badges are not his car; roundels erased
  except wheel-centre marks visible at hero size. Likeness
  remains UNVERIFIED pending the maintainer, stated on screen and in docs;
  nothing calls it his exact/pre-LCI car.
- Licence/exclusion (R-C12-2): HERO-LICENCE.md records no licence
  grant, user-shared images, downloader bears responsibility,
  reference-only/personal, out of slim/full/public export,
  full/personal inclusion not added, the maintainer decision pending.
  Exclusion re-verified by hash against both 9.3.9 zips (above).
  `design/.gitignore` covers hero-src/, hero-art/ and the
  derivative renders (01/11/21/25, hero-car, day/state variants,
  contact sheets, rounds/emulator/hero-judgement copy patterns),
  checker-guarded with negation rejection. Root `.gitignore`
  still covers only hero-src/ + hero-art/ (design/.gitignore
  applies from any root; mirroring at root remains an integration
  nicety). Gitignore does not untrack already-tracked files and
  the public export must still exclude/re-render derivatives —
  stated plainly in the docs; fallback drawn car exists.
- R-C12-3: DESIGN.md 19 row and SCREEN-SPECS now say manual SSH /
  no confirm screen; fallback hero rows say grand-tourer/intended
  cue; checker bans the stale phrases in current docs. DESIGN.md
  remains append-only with superseding notes (older checker counts
  e.g. day contrast 32/32 are in dated phase sections, latest
  fix2 note is current) — readable, not a finding.

## Verdict

Counts: **High 0, Medium 1, Low 2**, plus unchanged-by-design
residuals. The one Medium is new since the Phase 12 re-audit and
is a checker blind spot, not a design regression: two current
installer state renders (14-nocar, 17-error) still state the
superseded 9.3.7-rc1 while the checker reports ALL CHECKS PASS,
because stale-version lists omit 9.3.7, state words omit the
bundle line, and PNG text is never read. Everything else audited
holds at 9.3.9-rc1: installer screens match the re-measured
manifests row for row, touch UNVERIFIED mitigation wording is
honest on screen and in docs (49/92 outside the proven key row,
controller path labelled, swipe unverified with tap equivalents),
focus/contrast/day-night claims match what host checks can prove
and say so, and hero LCI labelling + licence exclusion are
verified on the renders and in the zips. Car-proven remains
0/11, MDeck-native QNX 0/15, hero likeness UNVERIFIED pending the maintainer.
Nothing rebuilt, pushed, or installed; installer-exe untouched.
