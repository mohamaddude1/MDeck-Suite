# Phase 12 fix2 UI — audit C C12-02..06 + lows + NBT-AAD foreign

Scope held: `design/` only + this file. PC only, nothing installed
on the car. Before copies: `design/rounds/p12fix2-before/`.
C12-01 (blue-fill spine) was already fixed by Team 2 and is not
regressed: HU/onboarding primary = dark tile + blue left spine,
installer PC wizard blue fill = primary except dark safety
exceptions 16/17/19, step rail never green.

Bundle truth: the task named 9.3.5-rc1 (slim 8,917,300 B/120,
full 18,728,569 B/215); design was relabelled to that, then the
dist bundle moved mid-task to **9.3.6-rc1** and design was
relabelled again to current truth wherever it states it:
slim **8,924,856 B (8.9 MB, 120 entries)**, full **18,737,063 B
(18.7 MB, 215 entries)**, default 260-270 = 67.0 MB / 106 files.
Installer rails + 13 carry the exact version; gallery and current
design docs carry exact version + byte counts; checker reads the
dist manifest at runtime and fails on any bump until relabelled.

## C12-02 proven-zone wording/targets honesty

- "Proven x180..1140" retired everywhere current. **Design zone
  x180..1140 is inferred, not proven touch. Proven key row
  x316..1124 only** (one fixed invisible-button row, 36 px tall);
  **49/92 HU targets extend outside it**; touch beyond the key
  row and taller targets remain UNVERIFIED on W20204I.
- 22-onboard-touch now says so on screen ("design zone x180..1140,
  touch UNVERIFIED on W20204I" / "Proven key row x316..1124
  only"); layout constants split DESIGN_X0/X1 vs KEYROW_X0/X1;
  gallery/specs/walkthrough/DESIGN/BINDING carry the census.
- Checker prints the key-row census and bans proven-zone wording
  in current words/docs/render sources, with negative self-tests.

## C12-03 focus spatial order

- Target lists and focus order are now **spatial reading order**
  (row bands by y-overlap, then x) on all 25 screens and all 99
  state variants; checker enforces it and flags unjustified
  default-last under the clamped HU model.
- Defaults moved: 03 ECU1 (grid row-wise, Rescan last, still
  primary-spined and tap-direct), 05 Accent then swatches,
  Cluster map, Diagnostics, Apply; 07 BDC (Save snapshot last);
  21 Skip guide -> Start, 22 Tap demo -> Back -> Next, 25 Accent
  again -> Open Gauges, 17 Back (locked) -> Cancel safely.
- Named default-last exceptions only: primary-right dialogs
  21/22/25 (reverse detent reaches the secondary) and installer
  desktop 14/18/20 (+16 error) where Tab wraps.
- Walkthrough regenerated from the same data (106 taps, spatial).

## C12-04 mock labelling

- Green no longer asserts live state at headline/rail/button
  level; amber/example or muted/blue property colour instead.
  Green remains only for clear/matched semantics inside
  headline-labelled example results.
- Fixed: 04-stale rail "Live" -> Mock; 05 Android Auto green
  Connected/header dot removed; 03/06/12/03-partial Gateway
  example amber, Scan Read-only blue; 23-busy header/Fault codes
  amber; 15/18-firstopen connector numbers muted; 17 done rows
  "done (example)"; 18 Matched/Kept "(ex.)"; 20 green assertion
  replaced with muted refusal wording; 10 rail/Last example;
  11/13 gate/rollback example. Checker bans the old mock-green
  pairings in render sources, negative self-test included.

## C12-05 legibility / font floors

- Global font floor 13 px -> **14 px**; **decision points
  >= 15 px** (footers/truth lines, DISPLAY ONLY rails,
  status-only lines, button sublabels, scan cell sublabels,
  installer optional/risk + bundle rail, header status/clock,
  swatch/SELECTED labels). Disabled labels muted (not dim),
  disabled reason sublabels amber.
- Docs/gallery/specs state plainly: contrast 36/36 is
  palette-pair arithmetic, **not legibility proof**; glare and
  arm-length legibility UNVERIFIED; day switch trigger TBD.
- Checker: font-floor + decision-font guards, negative tests
  (13 px flagged, decision 14 px flagged).

## C12-06 installer concept buttons

Every concept button now names its CLI/manual equivalent in the
sublabel: 15 Print plan "CLI prints diff · no printer", Make
backup "manual SSH copy out"; 16 Change folder "PC folder you
pick manually", Start SSH copy "locked · manual SSH, no start
button" and subtitle states the CLI has no backup check / no
backup-verified state machine; 17 Stop between folders "manual
SSH: stop copy yourself"; 18/18-firstopen Restore "manual SSH
restore", Copy summary "no GUI · note hashes yourself"; 19
Restore "manual SSH · no confirm screen"; 20/20-foreign/
14-nocar Copy details "no GUI · note it yourself"; 14 Check
again "manual SSH inventory", Review changes "CLI --dry-run
next". Checker requires the equivalent next to each drawn
concept button, negative self-test included. Shipped install
remains installer.py CLI + manual SSH; the wizard is a concept.

## NBT-AAD / Android Auto (the maintainer clarification)

Android Auto / NBT-AAD is installed via **NBTApps**; MDeck does
not touch it. Everywhere current it is shown **foreign,
detection-only / status-only, never installed/updated/removed/
renumbered by MDeck, no second AA path, no HUD/cluster sender**
(05 Cluster map: "Unknown · not AA sender"). Screens 01/05/09/
13, installer 14/15/18/19 + states, onboarding rails, gallery,
specs, DESIGN, BINDING all carry it. Checker guard bans
AA-managed implications ("Android Auto Connected", "Runs
alongside", "verify Android Auto", install/update/remove/
renumber Android Auto, AA sender) and requires the foreign
phrases in gallery/design/specs/binding; negative self-tests.

## Lows

- C12-07 hero: HERO-JUDGEMENT silhouette wording corrected
  against the render (grand-tourer profile, not an F90 sedan);
  shipped `extras-usb/mtools-picture.png` and MStrobe upstream
  picture stated as neither hero nor the maintainer's car. Likeness
  UNVERIFIED, the maintainer judges.
- C12-08 touch residuals: unchanged by design, now honestly
  labelled (see C12-02); not host-fixable beyond wording.
- C12-09 terminology: 05 is **Tools (266)**, native Settings
  face (01 tile, header, day); Live Data/Home **no connector**
  labelled; 12 screen "Service", file `12-service-tools.png`
  alias stated; 03 KOMBI = cluster, HU = head unit, AMP =
  amplifier on screen; RoadJet one word; 12-busy
  "Save diagnostics (268)"; 07 "Snapshot age (example): 2 min".
- C12-10 mock drift: 06 KAFAS now "no ans." matching 03-partial
  at the same 23/36 (20 clear, 2 faults, 1 no answer); clocks
  labelled `20:43 ex.` / `10:43 ex.`; 10 Last/rail example.
- C12-11 gallery: header rewritten (exact bundle, design
  zone/key-row census, spatial focus, concept equivalents, AA
  foreign, legibility honesty, contact sheet proves layout/
  colour only).

## Screenshot review

65 PNGs changed vs before copies (25 night screens, gallery
contact sheet, 25 day renders, 13 state renders, day contact
sheet). **Every changed screen was viewed full-size.** Defects
found and fixed, then re-viewed: 05 AA row name/value overlap;
03 ECU1 focus spine over cell text (ring only now); 15 optional
header striking the 270 row and row separators striking text;
10-gate subtitle clipped by chips; 13-explains stale generic
version; day 05 SELECTED pill text invisible; day installer
primary sublabels dark-on-blue (14/15) and day note overlapping
buttons.

## Checker result (exact)

`python3 design/src/check_ui.py` exit 1, sole failure outside
assigned scope (`docs/user-guide.md` still states an older
bundle; design scope is clean):

```
RESULT: FAIL ['terminology/gallery', 'self-test'] (HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36, focus 25/25, state focus 99/99 (+6 redirect, 20 N/A = 125), hero band PASS, day contrast 36/36, state dims 38/38, terminology/gallery FAIL, grid PASS, focus-pixel 50/50, primary-fill/rail 56/56, font-floor PASS, self-test FAIL)
```

The terminology/gallery and self-test failures are the same
single cause: bundle-truth guard requires `docs/user-guide.md`
to carry 9.3.6-rc1, `mdeck-suite-9.3.6-rc1-slim.zip`,
`mdeck-suite-9.3.6-rc1.zip`, `8,924,856`, `18,737,063`. That
file is outside this task's scope and was not edited; whoever
owns the guide relabel clears both failures. All design-scope
checks pass, including the new guards (spatial focus,
proven-wording, AA foreign, mock-green, concept-button
equivalents, decision fonts, exact bundle) and their negative
self-tests.

## Not claimed

Native HU/onboarding/installer wizard remain concepts; shipped
install is installer.py CLI + manual SSH. Car-proven 0/11 as a
set, MDeck-native QNX payload 0/15. Touch beyond the proven
key row UNVERIFIED (49/92 targets outside it). Hero likeness
UNVERIFIED pending the maintainer; shipped pictures are neither hero nor
his exact pre-LCI F90. Day switch trigger TBD; glare/arm-length
legibility UNVERIFIED. NBT-AAD foreign via NBTApps,
detection-only, never managed by MDeck.

## Re-audit C fix (R-C12-1/2/3, 2026-12-14)

Scope held: `design/` only + this file. PC only, nothing
installed. Before copies kept in `/tmp/p12fix2r-before/` (not in
`design/rounds/`, to avoid creating more derivative renders).

### R-C12-1 (Medium) LCI mismatch labelled on the screens

The sourced set depicts a 2021 LCI car; the maintainer's car is a 2019
pre-LCI. That is now stated on every screen drawing the art,
adjacent to it, not only in docs:

- 01 night+day: eyebrow "ILLUSTRATION · 2021 LCI LINEART",
  caption "2021 LCI lineart · your car is pre-LCI · likeness
  unverified" (was "YOUR CAR · ILLUSTRATION" / "Your car pre-LCI
  · lineart illustration").
- 11 night+day+ready: same caption under the top-view plate
  (front/rear/top set; plate shortened to y324 so the caption
  clears the dark plate in the day palette).
- 21 night+day: subtitle "… · art: 2021 LCI lineart" + footer
  "2021 LCI lineart · your car pre-LCI".
- 25 night+day: subtitle "M5 F90 pre-LCI · twin DME · art: 2021
  LCI lineart" + same footer.
- hero-car: "2021 LCI F90 lineart · your car is pre-LCI ·
  likeness unverified · PNGWing reference-only (HERO-LICENCE.md)".
- Gallery contact-sheet subtitle + GALLERY.md rows/header say
  the same. Caption helpers in `design/src/hero_art.py`
  (`eyebrow/caption/art_short/footer_caption`) switch to
  drawn-F90 wording when the lineart is absent, so fallback
  renders (public checkout) stay truthful; verified by
  simulating an absent `hero-art/`.
- Checker: `hero_lci_issues()` requires the caption in declared
  WORDS for 01/11/21/25 + 01-day/11-ready, bans the old
  your-car wording in words/state words/render sources, and
  requires the caption helpers in sources; negative self-test.

### R-C12-2 (Low) derivative renders gitignored + checker guard

`design/.gitignore` now covers, beyond `hero-src/` + `hero-art/`:
`/01-launcher.png`, `/11-strobe.png`, `/21-onboard-welcome.png`,
`/25-onboard-done.png`, `/hero-car.png`,
`/gallery-contact-sheet.png`, the five day/state variants
(`states/01-launcher-day`, `11-strobe-day`, `11-strobe-ready`,
`21-onboard-welcome-day`, `25-onboard-done-day`),
`/states/day-contact-sheet.png`, plus future copy patterns
`rounds/**/…`, `emulator-phase9/**/…` (incl. first-run aliases)
and `hero-judgement/contact-*.png`. Patterns verified with
`git check-ignore` in a scratch repo (derivatives ignored,
02-boost not). Checker `derivative_issues()` requires every
pattern in `design/.gitignore` and rejects `!` negations that
un-ignore a derivative; negative self-tests for missing pattern
and negation. Limits, stated plainly: gitignore does not
untrack already-tracked files, and the public export must still
exclude or re-render these screens with the fallback car.
Root `.gitignore` was outside this task's scope and was not
edited; `design/.gitignore` applies from any repo root, but
integration may mirror the patterns at root for visibility.

### R-C12-3 (Low) stale DESIGN rows cleaned in place

- Installer table 19: "confirm-first" -> "replaced folders back
  via manual SSH, no confirm screen" (Keep MDeck focused).
- Hero rows: intro + Phase 2/3 hero sections now label the
  programmatic drawing as the historical fallback, headlight as
  an intended pre-LCI cue, and the honest limit as stylized
  grand-tourer profile, not the maintainer's exact pre-LCI F90.
- Same stale confirm-first wording fixed in `SCREEN-SPECS.md`
  + `src/gen_screen_specs.py` (18 gate, 19 refresh/gate).
  Remaining "confirm-first" in design docs is legitimate
  (12 Service writes, reset_best).
- Checker `FORBIDDEN_DOC_TERMS` now bans the stale phrases in
  DESIGN/SCREEN-SPECS/BINDING/GALLERY so they cannot return.
- Phase 12 fix2 re-audit note appended to DESIGN.md.

### Screenshot review + checker (exact)

12 PNGs changed vs before copies (01/11/21/25/hero-car, gallery
contact sheet, 01/11/21/25 day, 11-ready, day contact sheet).
Every changed screen viewed full-size. One defect found and
fixed, then re-viewed: 11-day caption straddled the dark plate
edge (glyph tops invisible); top plate shortened, caption now
fully below it in night/day/ready. No other overlap/clipping;
21/25 subtitles and footers fit, 01 caption fits the hero panel.

`python3 design/src/check_ui.py` exit 0:

```
RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36, focus 25/25, state focus 99/99 (+6 redirect, 20 N/A = 125), hero band PASS, day contrast 36/36, state dims 38/38, terminology/gallery PASS, grid PASS, focus-pixel 50/50, primary-fill/rail 56/56, font-floor PASS, self-test PASS)
```

New self-test lines pass: hero LCI caption clean/missing
flagged, derivative gitignore clean/missing/negation flagged.
This supersedes the checker result quoted earlier in this file
(bundle has since moved to 9.3.7-rc1 and the guide relabel
landed). Not claimed: hero likeness still UNVERIFIED pending
the maintainer (art is LCI, his car pre-LCI); artwork reference-only, out
of slim/full/public export, derivative renders gitignored;
car-proven 0/11, MDeck-native QNX 0/15.
