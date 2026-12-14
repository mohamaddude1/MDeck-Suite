# MDeck Suite Phase 12 — Team 2 (Simple Modern UI / touch)

PC only. Scope held: `design/` only + this file. Nothing on car, no
push, no authors contacted, licences preserved, no framework/bundle/
README/CHANGELOG edits. Before-round copies: `design/rounds/p12-before/`
(25 screens + hero + gallery + states + docs + src). Canonical bundle
at start and finish: 9.3.3-rc1, checker ALL PASS before and after.

## Residual closed: HU primary-button blue-fill truth (R-CD-1)

### Evidence — what actually renders on the HU

Audited every upstream DescFile in the tree (43 files:
`repos/Custom-ID6-Apps/source/native/plugin/*.xml`,
`repos/iDriveDeck/source/fullscreen/native/generated/*.xml`,
`repos/iDriveDeck/source/entrynav/plugin/*.xml`): 1,034 `<button>`
elements whose only attributes are `id`, `action`, `text`,
`selectAction`, `imageModel`, `model`; button properties are geometry
(20/21/9/10 = x/y/w/h) plus flags 2/3. There is **no fill, colour,
style or primary attribute anywhere in the menu config** — "primary"
is not a DescFile concept, so no config value can make RHMI render a
blue-filled primary.

The two render routes confirm dark tiles:

- Full-screen (CalgonDD): buttons are blank image **58261**
  (`MLaunch.xml`: `imageIdModel 17 -> 58261`, four mode tiles over the
  plain picture; `stage_payload.py`: "the buttons' blank 58261";
  `dash_screen.c` draws everything). The visible tile is pak art —
  dark panel, outline — not a filled button.
- Accent (MTools): `make_accent_maps.py` / `accent_tool.c` recolour
  only the **knob ring** (blue 96,170,236) and **Active/On frame +
  badge** outlines ("just buttons / or even just the outline of
  buttons"; gauges/art excluded). Accent on the HU is an outline
  language, never a fill.
- Text buttons (menu pages) are rendered by the BMW theme; the config
  offers no variant to promote one.

So the stated language "blue fill = primary" held only where the
mocks invented it (onboarding 21-25, installer 14-20) and was false
on HU app screens (10 Arm, 11 Start, 13 Check now declared primary,
rendered dark) — exactly the reaudit-CD R-CD-1 finding. Filling the
HU primaries blue would have made the mocks self-consistent but
claimed a render the shipped route does not produce, and would
visually promote Arm/Start/Run.

### Fix — one truthful language per surface

- **HU (01-13, 21-25): primary = dark tile + blue left spine** (dim
  spine when disabled), blue ring = focus, white/dark inner outline +
  tag = selected. Onboarding primaries (Start/Next/Run first scan/Use
  accent/Open Gauges) lost the blue fill; HU app primaries gained the
  spine (03 Rescan, 05 Apply, 06 Cancel, 07 Save snapshot, 10 Arm,
  11 Start, 13 Check now, states 11-strobe-ready Start,
  13-updates-explains Check, 23-onboard-scan-busy Run). Legends on
  10/24 updated ("spine = primary", "no HU fill"), night + day.
- **Installer PC wizard (14-20): blue fill = primary retained** — a
  desktop concept surface with no DescFile constraint — with the
  existing dark safety exceptions now named as such: 16 Start locked
  until backup verified, 17 Stop-between-folders escape, 19 Restore
  backup destructive (never promoted; Keep MDeck default focus).
- Specs/gallery/design docs corrected in place + Phase 12 notes
  (`SCREEN-SPECS.md` regenerated from `gen_screen_specs.py`,
  `GALLERY.md` from `gen_gallery.py`, `DESIGN.md`,
  `BINDING-CONTRACTS.md`): every "blue fill = primary" claim now
  carries the installer qualifier on the same line.

## Installer ergonomics vs actual bundle (R-CD-2 + truth re-check)

- **Step rail no longer shows green "done" steps** against example
  state (15 showed step 1 green while 14 says nothing checked; 16
  steps 1-2 green while no backup verified). Previous steps are now
  panel2 circles + outline, active blue, upcoming track; green is
  reserved for in-content verified rows. 18 Verify is now the active
  step (was all-green with no active step); step pitch 84 -> 80 so
  the active Verify box clears the bundle text (screenshot-caught
  overlap, fixed at source).
- Bundle truth re-verified at runtime, unchanged: 9.3.3-rc1,
  slim 8.9 MB / 120 entries, full 18.7 MB / 215 entries, default
  67.0 MB / 106 files, personal-only [105, 271, 272], gateway-auto
  HealthOwlFS/ExhaustOwl, exact-36 seed shipped, Strobe (parked
  only) gates OFF. Installer screens needed no relabel.

## Checker guards added (`design/src/check_ui.py`)

- **Primary-fill pixel guard** (night + day): samples each declared
  primary's top interior strip; HU primaries must not be
  accent-filled, installer primaries must be, except the named
  safety exceptions (16/17/19) and gauge centre cards (02/08).
- **Step-rail green guard**: installer rail circles sampled night +
  day, never green.
- **Unqualified-phrase guard**: any "blue fill = primary" line in
  words/gallery/specs/design docs/render sources without the
  installer qualifier fails.
- Negative self-tests for all three (11 new cases: HU/onboarding
  blue fill flagged, installer unfilled flagged, destructive Restore
  filled flagged, green rail flagged, unqualified phrase flagged,
  plus clean counterparts). Focus-pixel logic updated: only installer
  primaries are filled (white-outline focus); HU primaries focus with
  the blue ring like every other HU target.

## Checker result (exact)

`python3 design/src/check_ui.py` exit 0:

```
RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims 26/26,
contrast 36/36, focus 25/25, state focus 99/99 (+6 redirect, 20 N/A
= 125), hero band PASS, day contrast 36/36, state dims 38/38,
terminology/gallery PASS, grid PASS, focus-pixel 50/50,
primary-fill/rail 56/56, font-floor PASS, self-test PASS)
```

Bundle truth line: `9.3.3-rc1 family 9.3.x, slim 8.9 MB, full
18.7 MB, default 67.0 MB (106 files, slim 120 / full 215 entries),
personal-only [105, 271, 272], gateway-auto ['ExhaustOwl',
'HealthOwlFS'], seed shipped True, strobe 'Strobe (parked only)'
gates OFF True`.

## Screens changed (pixel-diff vs rounds/p12-before)

Night finals (19): 03, 05, 06, 07, 10, 11, 13 (primary spine;
10 also legend), 14, 15, 16, 17, 18, 19, 20 (step rail/pitch;
18 also active Verify), 21, 22, 23, 24, 25 (dark primary + spine;
24 also legend). Unchanged: 01, 02, 04, 08, 09, 12, hero.
States: day renders of all changed screens (03/05/06/07/10/11/13/
14-25) + day contact sheet; 11-strobe-ready, 13-updates-explains,
23-onboard-scan-busy (spine), 14-installer-nocar, 17-installer-error,
18-installer-firstopen, 20-installer-foreign (rail). Gallery contact
sheet + GALLERY.md regenerated.

Screenshot review: every changed night screen viewed full-size
(03/05/06/07/10/11/13/14/15/16/17/18/19/20/21/22/23/24/25), changed
states full-size, day 10/15/18/24 full-size, both contact sheets.
Defects found and fixed: 18 active-step box overlapping bundle text
(pitch 80 + bundle block shift); disabled Run on 23-busy missing the
dim spine. Focused HU primary (21 Start) reads clearly as
ring + spine with no fill; Arm/Run/Use accent are no longer
colour-promoted over their safe defaults.

## Remaining / not claimed

- Native screens/onboarding/installer wizard remain concept; shipped
  install is installer.py CLI + manual SSH; car-proven 0/11,
  MDeck-native QNX 0/15. The spine is a native-renderer design
  target: a future pak/renderer must draw it (geometry aligned with
  DescFile buttons, per payload-resources hard limits) — it is not
  claimed to exist in shipped upstream art.
- Hero still stylized illustration, likeness UNVERIFIED, the maintainer judges.
- Day switch trigger TBD; touch beyond key row UNVERIFIED on
  W20204I; 03 grid 96x76 / floor-size targets unchanged (C-17).
