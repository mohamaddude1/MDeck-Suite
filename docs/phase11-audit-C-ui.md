# MDeck Suite Phase 11 — Auditor C: UI / touch (independent, read-only)

Date: 2026-12-14. PC only; nothing installed, no design/source edited.
Scope viewed individually: all 25 screens in `design/` (13 HU
1440x540, installer 14-20 at 1280x800, onboarding 21-25), all 10
renders in `design/states/`, `design/hero-car.png`, and
`design/gallery-contact-sheet.png` (3800x2430) + `design/GALLERY.md`.
Bundle truth cross-checked directly against the zips/manifests in
`framework/installable-routes/dist/`, not taken from the screens.

## Checker re-run (by this auditor)

`cd design && python3 src/check_ui.py` -> exit 0, 266 lines:

> RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims 26/26,
> contrast 36/36, focus 25/25, state focus 99/99 (+6 redirect, 20 N/A =
> 125), hero band PASS, day contrast 32/32, state dims 10/10,
> terminology/gallery PASS, self-test PASS)

Exact details worth keeping: HU min targets 96x76 (03, 37 targets)
to 912x76 (12); installer min 224x80 (17/19: 240x80); night contrast
36 pairs, worst 5.79:1 (dim on panel-focus, need 4.5); day contrast
32 pairs, worst 5.10:1 (day primary sub on accent, need 4.5);
bundle-truth line: `9.3.1-rc1 family 9.3.x, slim 8.9 MB, full
18.7 MB, default 67.0 MB (106 files), personal-only [105, 271, 272],
gateway-auto ['ExhaustOwl', 'HealthOwlFS'], seed shipped True,
strobe 'Strobe (parked only)' gates OFF True`. That PASS is real but
narrow: it validates declared rects/strings/palette pairs, not
whether drawn controls are selectable, whether focus *looks* focused,
or whether the prose docs agree with the pixels. Most findings below
are invisible to it.

## Bundle truth: verified correct on the screens

Independently from the 9.3.1-rc1 manifests: slim 8,900,824 B/128
entries, full 18,700,554 B/215 entries; default 260-270 uncompressed
66,992,251 B = 67.0 MB; 260 Gauges/MBoost right bank 0x12 only;
264 Fault codes/HealthOwlFS exact-36 `units.prefs` seed, gateway
auto; 265 menu `Strobe (parked only)`, gates OFF; 271 AirPlay
2.44 MB personal-only GPL opt-in (full only); 272 tune pick exactly
1 of 3 (3.03/4.33/7.62 MB, personal-only); 105 Engine codes 6.88 MB
personal-only; 112/118 writes ~0.1 MB ea; 273 absent; 274 M Apps
34.74 MB alternative, never with 260-263/265. Screens 14/15/16/17
and GALLERY.md state all of this correctly (8.9/18.7/67.0 MB,
`--allow-personal-only (271/272/105)`, slim = default only,
sidecar-first, gateway-auto exceptions HealthOwlFS/ExhaustOwl,
chmod 755, manual SSH, concept wizard / CLI shipped). Phase 10's
high-severity UI lies are fixed on the pixels. What remains is
below.

## High

### C11-01 — Installer "choose" screens have no selectable choices
15 is titled `Review + choose (plan)` and draws `[ ]` checkboxes for
271 / 272 / 274 / extras, but its only targets/focusables are Back /
Print plan / Make backup (checker: 3 targets, min 224x80). The
checkboxes, the slim-vs-full choice on 14, and the tune-vendor pick
inside 272 are drawn, not operable, and default focus is already
`Make backup` — the flow proceeds past the decision it exists to
make. Worse, extras are one grouped checkbox
(`105 personal-only 6.9 · 112/118 writes 0.1 ea`): three items with
different risk/licence classes (personal-only fault-clear vs
xDrive/exhaust writes) presented as a single tick. As a concept
mock this must either gain real selection targets/focus order or
stop drawing checkboxes and say selection happens in the CLI flags.

### C11-02 — Dangerous defaults: 16 Start, 10 Arm, 23 Run scan
16's default focus is `Start install` / `Start SSH copy — only after
verified backup`, with green dots and `Rollback path: Ready` already
shown before any backup is verified on screen; one Press on arrival
starts the copy the screen says must wait. Same pattern, lesser:
10 default focus `Arm timer` (parked-only, but arming is the
consequential action and mode chips sit unfocused above it) and 23
default `Run first scan` rather than `Later` (the state variants
correctly default to Later when busy/gated, which makes the base
default look deliberate). Contrast the good defaults: 11/13 Back,
19 Keep MDeck, 20 Close, 17 Stop between folders, 12 Save
diagnostics. Fix direction: 16 default Back/Change folder until
backup-verified state, 10 default mode chip, 23 default Later.

### C11-03 — Focus indication conflates primary, selected and focused
Installer primaries are blue-filled with a white outline (14 Review
changes, 15 Make backup, 16 Start SSH copy, 18 Done, 20 Close,
states/14 Check again), so "primary" and "focused" are the same
visual; moving focus to Back/Close has no distinct language in the
mocks. The one screen that separates them proves the confusion:
states/17-installer-error shows Close with the blue focus ring while
`Try again` keeps the blue primary fill — two elements both look
active, and Try again (retry after a failed verify, before restore)
is visually promoted over Restore backup. On 24, text says white
outline = selected, blue ring = focus, but M Dark carries both plus
a SELECTED tag and `Use accent` is blue-filled like a focused
primary; GALLERY.md and SCREEN-SPECS.md say default focus is
`Use accent`, the checker and the drawn ring say `M Dark`. A user
rotating the dial cannot predict where the ring is from the docs.

## Medium

### C11-04 — Prose docs still contradict the (now correct) screens
DESIGN.md:437-450,615-616, SCREEN-SPECS.md:162,296,515,529 and
BINDING-CONTRACTS.md:16-31 still say 271 AirPlay notice-only /
receiver separate-excluded, 273/274 reserved not installed,
OwlDrive untouched, 270 `Road Jet`, 14 `Found your car … 5 clashes`;
all three files' Phase 10 notes still cite bundle 9.2.1-rc1 /
19.4 MB / default 67.5 MB (SCREEN-SPECS.md:815,838 etc.) under a
"supersedes earlier wording" banner. SCREEN-SPECS focus orders are
also stale vs pixels/checker: 03 Rescan last yet default, 10 order
omits Back, 15 `Save plan` (screen: Print plan), 16 `Change USB`
(screen: Change folder), 24 default Use accent (see C11-03). The
checker terminology guard passes because it matches exact phrases,
not these variants. Anyone implementing from the specs rebuilds
Phase 9 truth.

### C11-05 — AirPlay/Android Auto: status-only held, with two soft spots
Held: 05 AirPlay `271 personal-only GPL if opted in · STATUS ONLY —
NOT TAPPABLE`, `Full only` amber, never Ready, no toggle; Android
Auto `Connected / Runs alongside · STATUS ONLY — NOT TAPPABLE`;
neither is a target or focusable (checker self-test guards this);
13 Android Auto 1.9.131 runs-alongside status row; installer rails
`Android Auto Untouched`. Soft spots: (a) on 05 the two status rows
share the left column's row geometry with the genuinely tappable
Cluster map / Diagnostics rows, separated only by small amber text —
in a moving car they read as menu entries; (b) generic green `Ready`
pills on 12 and 25 and `Rollback path: Ready` on 16 sit one screen
away from the AirPlay context and dilute the never-Ready rule the
checker only enforces as the exact phrase `AirPlay Ready`.

### C11-06 — Mock/example labelling is uneven; live-looking states
Good: 02/08 `Native concept · example` + shipped-single-bank footer,
03/06/07 example codes, 04 `mock values · scalings unverified`,
11 gates-OFF banner, 13 future/reserved, 17 `62% example`,
20 `FOUND (EXAMPLE)`, onboarding `Concept only` rails. Uneven:
01 tiles label Gauges/Fault codes `example` but Live Data
`Oil 104°`, Launch, Service, Settings carry no example mark, and
the status rail shows `Oil 104° / 2 present / Android Auto
Connected` as if live; 04's pill says `Live`; 14/16 green dots +
`NBTevo_W20204I` pill read as checks already passed in a concept
wizard; 21 `11 apps in My Vehicle` and 25 `You're set / Ready`
present the guide as shipped despite the small footer. The
disclaimers exist but are footer-sized while the claims are
headline-sized.

### C11-07 — Day palette: only 01/02, and it drops truth footers
Day renders exist only for launcher and gauges; no day fault,
warning, installer or onboarding screen, and 05 admits
`Day/night switch: concept, trigger not decided` with no switch row
— honest, but day is a palette sample, not a mode. Worse, the day
footers replace the night truth footers: states/01 day drops
`Native concept · not shipped menus`, states/02 day drops
`shipped 260 = right bank 0x12 only`, both replaced by
`Day palette concept · switch TBD · example values`. The twin-bank
day gauge is exactly where the single-bank caveat matters most.

### C11-08 — Touch/focus ergonomics the checker cannot see
All HU targets >=76px inside x180..1140 and installer >=224x80
pass, but: 03 packs 37 targets (36 ECU cells at 96x76) with Rescan
default-focused bottom-right while rotate order runs ECU1..36 then
Rescan — first rotate jumps across the screen, and reaching a
faulted cell by dial is up to 36 detents; 02/08 only the centre card
is a target while the two large gauge cards look tappable, and
swipe-to-page is undiscoverable; 06 ECU cells look tappable but
only Cancel is; 05 focus order Accent -> swatches (right panel) ->
Apply -> Cluster map/Diagnostics (back to left column) zig-zags;
display-only rails occupy both screen edges on most HU screens,
inviting taps that do nothing (mitigated only by `DISPLAY ONLY /
not tappable` microtext). 01's six tiles also omit Shift/Warm-up/
Sport/RoadJet/Tools-as-menu from the 11-app set, and `Settings`/
`Live Data` tiles name screens with no connector — the launcher
concept does not map 1:1 to what installs.

### C11-09 — Small text and density at the exact decision points
Contrast pairs pass (night worst 5.79:1, day worst 5.10:1), but the
checker measures palette pairs, not rendered size: 15's 11-row
table plus two optional lines is the densest screen in the set and
carries the personal-only/never-both/absent rules in the smallest
type; HU footers, `DISPLAY ONLY` rail text, 03/06 `clear/waiting`
cell sublabels and 05's amber status-only lines are all small at
1440x540 in a car. Disabled states (11 Start, 13 Check now,
10-gate chips) rely on grey + amber sublabel — legible in the PNG,
unproven in glare. No screen was checked at arm's length / sunlight;
day coverage (C11-07) is the only glare proxy and it is partial.

## Low

### C11-10 — Hero likeness: honestly labelled, still not an F90
Labelling is honest everywhere it appears: 01 `YOUR CAR ·
ILLUSTRATION / Pre-LCI · twin DME · likeness unverified`, 21/25
footer `illustration, likeness unverified`, gallery header `drawn
stylized profile, likeness UNVERIFIED pending the maintainer`. The drawing
itself (hero-car.png, reused 01/21/25, day variant states/01):
very long rear overhang and short front deck read more grand-tourer
than F90 sedan, kidney grilles are tiny vertical ovals at the nose
tip, headlights are hexagonal outlines on top of the fender,
only two exhaust tips show, wheels are oversized with thin spokes,
Hofmeister kink and M gill are barely present. Fine as a labelled
placeholder; do not let `YOUR CAR` + `M5 F90` headline outrun the
unverified sublabel in any delivery text. the maintainer judges.

### C11-11 — Numeric/terminology nits
15's per-app sizes sum to 66.9 MB as displayed vs the 67.0 MB
headline (rounding; manifest total 66,992,251 B) — add `sizes
rounded` or adjust one row. Menu text is correct on 15
(Gauges/Shift/Warm-up/Launch/Fault codes/Strobe (parked only)/
Tools/Service/Save diagnostics/Sport/RoadJet) but HU screens use
Settings (05, tile on 01), Live Data (04) and Home (01) with no
connector mapping stated on screen. 10's speed bar is visually
truncated behind the Back button. 22's Back button bottom edge is
clipped by the panel. 03 cell names (KOMBI, HU, AMP) vs registry
names are not reconciled on screen. 13 `Check now` is drawn
disabled-grey yet footer says `Press check`.

### C11-12 — Gallery contact sheet
Complete and correctly labelled (25 screens, concept/example/
gates-OFF/reserved called out per tile, hero unverified in header),
but at contact-sheet scale installer body text is unreadable, so it
proves layout/colour only; GALLERY.md's 24 row repeats the wrong
default focus (C11-03) and its bundle paragraph, while accurate,
is a wall of text no reader will verify against 15.

## Verdict

Screens vs 9.3.1-rc1 slim/full truth: PASS on sizes, defaults
260-270, optional/conditional/reserved/personal-only, AirPlay and
Android Auto status-only (never toggle, never Ready), Strobe
gates-OFF, exact-36 seed, concept-vs-shipped installer. Remaining
risk is interaction honesty, not bundle facts: unselectable
choices (C11-01), consequential defaults (C11-02), focus language
(C11-03), and stale prose specs (C11-04) are the four to fix before
this design is handed to an implementer or shown as "the installer".
Counts: High 3, Medium 6, Low 3. Checker: ALL CHECKS PASS with the
exact counts quoted above.
