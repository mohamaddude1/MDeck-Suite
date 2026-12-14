# MDeck Suite Phase 12 — Auditor C: UI / touchscreen (independent)

Date: 2026-12-14. PC only; nothing installed, no design/source fixed
(this report is the only file written). Viewed myself, full-size:
all 25 night screens in `design/` (13 HU 1440x540, installer 14-20
1280x800, onboarding 21-25), the day contact sheet (25 day renders),
all 13 non-day state renders in `design/states/`, `hero-car.png`,
and `gallery-contact-sheet.png`. Bundle truth cross-checked directly
against the 9.3.3-rc1 zips/manifests, not taken from the screens.
Primary-fill claims additionally pixel-sampled (accent-pixel share
inside each declared primary rect).

## Checker re-run (by this auditor)

`cd design && python3 src/check_ui.py` -> exit 0:

> RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims 26/26,
> contrast 36/36, focus 25/25, state focus 99/99 (+6 redirect, 20 N/A =
> 125), hero band PASS, day contrast 36/36, state dims 38/38,
> terminology/gallery PASS, grid PASS, focus-pixel 50/50, font-floor
> PASS, self-test PASS)

Exact details: 310 PASS lines; floor margin line: 45 HU targets
exactly 76px tall, 12 primaries exactly 88px (03 grid 96x76, 10px
gaps thinnest); night contrast worst 5.79:1 (dim on panel-focus,
need 4.5), day worst 5.10:1 (day primary sub on accent); bundle-truth
line: `9.3.3-rc1 family 9.3.x, slim 8.9 MB, full 18.7 MB, default
67.0 MB (106 files, slim 120 / full 215 entries), personal-only
[105, 271, 272], gateway-auto ['ExhaustOwl', 'HealthOwlFS'], seed
shipped True, strobe 'Strobe (parked only)' gates OFF True`.
Sidecars re-verified: slim 8,907,389 B and full 18,718,613 B,
`sha256sum -c` OK both.

That PASS is real but narrow: it validates declared rects, declared
strings, palette pairs and focus-ring pixels. It does not check
primary fill (C12-01), whether targets sit in proven touch geometry
(C12-02), spatial focus order (C12-03), rendered-text contrast/size
in situ (C12-05), or mock-state semantic colour (C12-04). Every
finding below passes the checker today.

## Verified correct (no finding)

- Installer screens 14-20 vs actual 9.3.3 bundle: slim 8.9 MB/120
  entries default-only, full 18.7 MB/215, default 260-270 =
  66,996,712 B uncompressed (67.0 MB, 106 files) — recomputed from
  both manifests. Per-app sizes on 15 match manifest bytes rounded
  (260 9.3 right-bank 0x12 only, 264 HealthOwlFS 1.9 exact-36 seed
  gateway-auto, 265 Strobe (parked only) 3.1 gates OFF, 271 AirPlay
  2.4 personal-only GPL, 272 tune pick-1 3.0/4.3/7.6 personal-only,
  274 M Apps 34.7 INSTEAD of 260-263/265, 105 6.9 / 112 0.1 / 118 0.1
  separate opt-ins, 273 absent). Menu text on 15/18-firstopen matches
  manifest `menu_text` exactly. No checkboxes; choices labelled CLI
  flags; sidecar-first; concept-wizard / shipped-CLI stated on every
  installer screen.
- Safe defaults hold: 10 mode chip (not Arm), 11/13 Back with
  Start/Check-now disabled, 15 Print plan, 16 Back with Start locked
  + Not ready, 17 Stop between folders / error Close + Restore
  promoted over Try again, 19 Keep MDeck, 20 Close, 23 Later.
  `NEVER_DEFAULT` checker-enforced.
- AirPlay/Android Auto status-only: 05 inset amber-spine strips,
  STATUS ONLY — NOT TAPPABLE, Full only, never Ready, never a target
  or focusable; 13 runs-alongside status; installer/onboarding rails
  Untouched. Held in day renders too.
- Day set is now complete (25/25) and footers append the day tag to
  the night truth footer instead of replacing it (01/02 checked
  full-size on the day sheet; focus-pixel 50/50 night+day).
- Mock values are mostly consistent across screens (oil 104, boost
  18.4/18.1, 2 faults BDC 804415 / HU B7F8E5, 23/36 arithmetic
  20 clear + 2 faults + 1 no-answer + 13 not asked = 36 on partial).

## High

None. Nothing in UI scope is car-unsafe as drawn, because nothing
here ships: HU/onboarding screens are a native concept (0/15 native
QNX), the installer is a concept wizard over a CLI, and both facts
are stated on the screens. The findings below are truth/ergonomics
defects that would mislead an implementer or the maintainer, not install risks.

## Medium

### C12-01 — "Blue fill = primary" is false on HU screens and is not upstream truth (R-CD-1, still open, wider than reported)

The stated language (24 legend, SCREEN-SPECS global rules, DESIGN,
GALLERY, BINDING-CONTRACTS: "blue outer ring = focus, blue fill =
primary, white/dark inner outline + tag = selected") holds only on
onboarding + part of the installer. Pixel-sampled accent share
inside each declared `primary` rect (night):

- HU 01-13: **0/9 blue-filled** — 02/08 centre card (0.2%/0.7%
  accent pixels, panel/warn fill), 03 Rescan, 05 Apply, 06 Cancel,
  07 Save snapshot, 10 Arm timer (0.0%, sublabelled "primary ·
  parked only"), 11 Start / 13 Check now (disabled dark, correct
  for disabled but still declared primary). `render3.bigbtn` has no
  accent variant; Rescan/Cancel/Apply/Save are dark panel buttons
  whose only emphasis is the focus ring when default-focused.
- Onboarding 21-25: 5/5 blue-filled (93.8-97.4% accent).
- Installer 14-20: 4/7 blue-filled (14/15/18/20); 16 Start locked
  (correct), but 17 Cancel safely and 19 Restore backup are declared
  primary and render plain dark — 19 is the consequential action
  deliberately de-emphasised, which is good safety and bad language
  consistency at the same time. Day renders repeat the same split
  (day accent fill on onboarding/installer primaries, pale panel on
  HU Arm / 19 Restore).

Upstream evidence makes this worse, not better. The shipped 260-270
payloads are upstream menus/full-screen pak art, not these screens;
there is no blue-fill primary button anywhere in what installs.
MTools accent "recolours iDrive accent files + listed app button
outlines/rings only — gauges/art are excluded upstream"
(design/payload-resources/README.md), the MDeck hex #3FA9F5 is not
even on the Tools accent grid (closest in-UI #3399FF, exact hex via
SSH only), and the factory highlight being replaced is orange
(CalgonDD source README). So onboarding 24 teaches the maintainer a visual
language ("blue fill = primary") that he will never see in the
shipped apps, and that the HU concept screens themselves do not
follow. Fix direction (not done here): either give HU declared
primaries the accent-fill variant (and decide 17/19 explicitly), or
drop "primary" from HU declarations/labels and state the exception
in the legend; in both cases the legend must say this language is
native-concept only and shipped upstream menus do not use it. The
checker needs a primary-fill pixel check or this regresses silently
again — focus-pixel checks rings, not fill.

### C12-02 — "Proven x180..1140" overstates proven touch geometry; 49/92 HU targets sit outside the proven key row

GALLERY.md and SCREEN-SPECS.md say targets are "inside proven
x180..1140". What is actually proven upstream (v1-manifest §1,
OwlDrive v2.23 car-tested) is one fixed invisible-button key row,
x316..1124, 36px tall, identical slots on every page; x<180 is
frame-occluded and taps >~x1140 were dead in the emulator. x180..1140
is a design zone inferred from those two bounds, not proven touch.
Counted from `layout.TARGETS`: 49 of 92 HU targets extend outside
x316..1124 (all left-column rows starting x196, right-column tiles/
buttons ending x1140, 03 grid edge columns, onboarding Back/primary
buttons), and targets are distributed over the whole screen (tiles,
36-cell grid, chips, cards), not in fixed key-row slots. The 36px
vs >=76px height conflict is documented, but the x-range claim is
not: a reader of GALLERY/SCREEN-SPECS alone would believe touch at
x196 or x1140 is proven. It is not; RHMI native touch and
full-screen touch beyond the key row are both UNVERIFIED on W20204I
(v1-manifest §1). Wording must become "design zone x180..1140;
proven key row x316..1124" everywhere, including the checker
docstring, which currently conflates the two in consecutive lines.

### C12-03 — Focus order is complete but spatially hostile in places the checker cannot see

Completeness/no-trap/touch-parity all pass, defaults are safe, but
rotate order vs geometry: 03 default Rescan (bottom-right) -> ECU1
(top-left) is a full-screen jump, ECU36 is the clamped end, and
returning to Rescan is up to 36 reverse detents; 07 Save snapshot
(bottom-left) -> BDC (top-right) -> Head Unit -> 34 others;
21 Start (bottom-right, default) -> Skip guide (bottom-left);
22 Next -> Tap demo (above) -> Back; 25 Open Gauges -> Accent again
(right-to-left); 05 Accent -> Cluster map -> Diagnostics -> swatches
(top-right) -> Apply zig-zags columns, so the swatches that belong
to the Accent row are reached only after two unrelated rows.
Installer defaults 14 Review changes / 18 Done / 20 Close are last
in their order — the checker explicitly exempts installer screens
from its focus-hostile-default rule, so forward rotate/Tab from the
default is dead by construction in the mock's own clamped model.
None of this traps the user, but "rotate = reading order" (DESIGN)
is not true on 03/05/07/21/22/25 as drawn.

### C12-04 — Mock/example labelling: headline claims still outrun footers in state renders and rails

Base screens are much improved, but semantic colour still asserts
live state in places: states/04-livedata-stale left rail headline
reads "Live" (base 04 correctly says "Mock") with "mock values" in
small text under it; 05 rail "Android Auto Connected" in green with
no example label (01 correctly labels it "(example)"), header pill
"Accent · M Dark" with green dot; 03/12 rails "Gateway Free /
Read-only" green, unlabelled; states/23-onboard-scan-busy header
"Gateway busy" carries a green dot and Fault codes a green dot;
states/18-installer-firstopen step rail is all-green and connector
numbers are green while every row says "To open" and the subtitle
says not car-proven (0/11); installer step rails show green done
steps on 15/16/19 against example state (R-CD-2, unchanged);
20/states-20 "Your current apps still work exactly as before" in
green is an assertion no example screen can make. The disclaimers
exist; they are footer/subtitle-sized while the green is
headline-sized. Green should mean verified-in-this-state or be
amber/example in mocks.

### C12-05 — Contrast PASS is palette-pair arithmetic, not rendered legibility

36/36 night + 36/36 day pairs pass (worst 5.79 / 5.10), font floor
>=13px is source-checked. But the checker never measures rendered
text: 13-14px type is used pervasively at decision points (HU
footers, DISPLAY ONLY rails, 03/06 cell sublabels, 05 status-only
lines, 15's optional/risk rows and blue footer line, installer rail
bundle text), disabled labels (11 Start, 13 Check now, 10-gate
chips, 16 Start) rely on dim-on-dark plus a small amber sublabel,
and text over the hero/gradient/swatch art is outside the pair list
entirely. At 1440x540 in a car, in glare, at arm's length, none of
this is proven; the day palette is the only glare proxy and its
switch trigger is still TBD (05 says so honestly). Do not quote
"contrast 36/36" as legibility evidence.

### C12-06 — Installer concept buttons imply capabilities the shipped CLI/SSH flow does not have

Labelled concept wizard + CLI truth on every screen, which is the
right frame; inside that frame several drawn controls have no
shipped equivalent and are not individually flagged: 15 "Print plan"
(CLI prints a diff; nothing prints), 16 "Change folder" and
"Start SSH copy" (copy is manual SSH by the maintainer; no folder picker, no
start button, backup-verified state machine does not exist in the
CLI), 17 "Stop between folders" (no such control during a manual
copy), 18/14-nocar "Copy summary / Copy details" (no GUI clipboard
surface), 19 "Restore backup — asks to confirm first" (rollback is
manual SSH + PC rehearsal; the confirm does not exist on the car
path). A reader skimming buttons rather than subtitles will
over-estimate the shipped installer. Each such button needs the
same treatment 15's checkboxes got: name the CLI/manual equivalent
on the button or in its sublabel.

## Low

### C12-07 — Hero likeness: honestly labelled, drawing is not an F90, judgement pack overclaims

Labelling is honest everywhere (01 "YOUR CAR · ILLUSTRATION /
likeness unverified", 21/25 footer, gallery header, user guide).
The drawing itself, viewed full-size: very long rear overhang and
short front deck (grand-tourer proportions, not F90 sedan), cabin
set too far forward, tiny vertical kidney ovals at the nose tip,
hexagonal headlight glyphs on top of the fender, two exhaust tips,
oversized thin-spoke wheels, Hofmeister kink as a white arc inside
the glass, generic dark blue-grey colour. HERO-JUDGEMENT.md
overclaims against its own image: "Silhouette / proportions: Reads
correctly… Front overhang slightly long" is the opposite of what is
drawn (rear overhang is the long one), and "long hood, short deck"
does not describe the render. Also note what actually ships: the
bundle's `extras-usb/mtools-picture.png` and MStrobe's upstream
"M5 Competition picture" (manifest note) are the car pictures the maintainer
would see, neither is this hero and neither is his pre-LCI car.
the maintainer judges; do not present any of the three as his exact car.

### C12-08 — Touch ergonomics residuals (unchanged by design, restated for Phase 12)

03 packs 37 targets (36 cells 96x76, 10px gaps — the floor-margin
line in the checker output); 02/08 only the centre card is a target
while both large gauge cards look tappable and Swipe-page is
undiscoverable; 06 ECU cells look tappable, only Cancel is; 07
"34 others" is one target for 34 ECUs and "Swipe or Next" names a
Next that is not drawn; display-only rails occupy both edges of
most HU screens inviting dead taps (mitigated by DISPLAY ONLY
microtext); 01's six tiles omit Shift/Warm-up/Sport/RoadJet from
the 11-app set and Live Data/Settings name screens with no
connector, so the launcher concept does not map 1:1 to what
installs (labelled native concept, but the mapping gap is real).

### C12-09 — Terminology / naming drift

Menu text itself is correct and manifest-exact on 15/18. Drift is
around it: HU "Settings" (05, tile on 01) vs shipped "Tools" (266);
"Live Data" (04) and "Home" breadcrumb have no connector; file
`12-service-tools.png` vs screen/gallery name "Service"; 03 cell
names KOMBI/HU/AMP vs registry names are not reconciled on screen;
"RoadJet" (manifest/screen) vs "Road Jet" in older prose;
states/12-service-busy drops the "(268)" from Save diagnostics that
base 12 carries; 07 "Snapshot · 2 min ago" is a live-looking
timestamp in an example screen. The terminology checker matches
exact phrases, so none of these variants trip it.

### C12-10 — Mock-data drift between state renders

Small but visible: 06 shows KAFAS "clear" mid-scan while
states/03-fullscan-partial (same 23/36 moment) shows KAFAS
"no ans."; 04-stale rail "Live" vs base "Mock" (C12-04); frozen
clocks 20:43 night / 10:43 day on every screen including installer
states (example labelling covers it, but it reads as a live clock
at a glance); 10 rail Gear/Speed/Oil and "Last 3.6 s · 4 runs"
carry no per-value example label while Best does. Per-value
labelling as done on 01 is the standard; it is not uniform yet.

### C12-11 — Gallery/contact-sheet limits

Complete and correctly labelled (25 screens, concept/example/
gates-OFF/reserved per tile, hero unverified in header, day sheet
25/25). At contact scale installer body text is unreadable, so the
sheets prove layout/colour only — GALLERY.md now says so. The
gallery header repeats the "proven x180..1140" overclaim (C12-02)
and the focus-language line repeats "blue fill = primary" without
the HU exception (C12-01); both propagate to anyone who reads only
the gallery.

## Verdict

Screens vs 9.3.3-rc1 slim/full truth: PASS on sizes, entry/file
counts, defaults 260-270, optional/conditional/reserved/
personal-only, AirPlay/Android Auto status-only, Strobe gates-OFF,
exact-36 seed, concept-vs-shipped installer framing, safe defaults.
Checker: ALL CHECKS PASS with the exact counts quoted above
(HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36 night +
36/36 day, focus 25/25, state focus 99/99 +6 redirect +20 N/A = 125,
state dims 38/38, focus-pixel 50/50).

Remaining risk is interaction/visual-language honesty, not bundle
facts: the blue-fill primary language that HU screens and shipped
upstream menus do not follow (C12-01), the "proven" touch zone that
is mostly unproven geometry (C12-02), spatial focus order (C12-03),
and green live-looking mock state (C12-04) are the four to fix
before this design is handed to an implementer or shown to the maintainer as
"the touchscreen UI". Counts: High 0, Medium 6, Low 5. Car-proven
remains 0/11, native QNX 0/15, hero likeness UNVERIFIED pending the maintainer.
