# MDeck Phase 14 — Auditor C: UI / touch (independent)

Date: 2026-12-14. PC only, read-only except this report. No fixes, no
rebuild, no push, `framework/installer-exe/` untouched (not read).
Canonical bundles audited: **9.3.10-rc1** slim + full.
Viewed myself: night contact sheet (25), day contact sheet (25),
all 13 non-day state renders (montage), full-size 01 night+day,
03, 05 night+day, 11, 14, 15, 19, 22, hero-car, shipped
`extras-usb/mtools-picture.png` extracted from the slim zip vs the
design-folder copy.

## Checker re-run (by this auditor, exact)

`PYTHONDONTWRITEBYTECODE=1 python3 design/src/check_ui.py` → exit 0:

> RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims
> 26/26, contrast 36/36, focus 25/25, state focus 99/99 (+6
> redirect, 20 N/A = 125), hero band PASS, day contrast 36/36,
> state dims 38/38, terminology/gallery PASS, hit-slop 18/18,
> parity 18/18, grid PASS, focus-pixel 50/50, primary-fill/rail
> 76/76, bundle-rail 11/11, font-floor PASS, self-test PASS)

Supporting lines: 36 HU targets exactly 76px tall, 12 primaries
exactly 88px, 03 grid 96x76/10px gaps is the thinnest; proven key
row x316..1124, **49/92 HU targets extend outside it** (design zone
x180..1140 inferred, touch beyond key row UNVERIFIED); night
contrast worst 5.79:1 (dim on panel-focus), day worst 5.10:1 (day
primary sub on accent). Phase 13 C13-01/02/03 are genuinely closed
at 9.3.10: 14-nocar and 17-error now rail "Bundle 9.3.10-rc1 /
slim 8.9 MB · 120 entries / full 18.6 MB · 215 entries" (viewed),
Restore backup is dark/unfilled on 17-error and 19 (Close / Keep
MDeck hold focus), footer legend is plain "DISPLAY ONLY Tap open ·
Rotate choose · Press open · Back return" text, no chips.

## Bundle truth 9.3.10-rc1 (re-measured, not taken from screens)

- Slim `mdeck-suite-9.3.10-rc1-slim.zip`: 8,862,743 B, 120 entries,
  sha256 `f00c1730000d13ebe9f2429a77e9f69408167f372cee9481e8a3f17ab0c9f6a1`.
- Full `mdeck-suite-9.3.10-rc1.zip`: 18,638,237 B, 215 entries,
  sha256 `72e8b1f2e6d7af7b7bebf6e3596a848b21220f0df6b8cbddb3ff5ed0e3f0092b`.
- Manifests read directly: default 260-270 both variants (Gauges
  9.3, Shift 5.3, Warm-up 8.7, Launch 12.7, Fault codes 1.9
  exact-36 seed, Strobe (parked only) 3.1 gates OFF, Tools 10.9,
  Service 12.8, Save diagnostics 1.6, Sport 0.3, RoadJet 0.4 MB;
  **66.9 MB / 106 files**); full adds 271 AirPlay 2.5, 272 tune
  3.0/4.3/7.6, 274 M Apps 34.7, extras 105 6.9 / 112 0.1 / 118 0.1;
  273 in `missing[]` (plus twin-bank 260 and registry presentation
  264, both honestly missing). Screen 15's table matches row for
  row, incl. "right bank 0x12 only", "274 INSTEAD of 260-263/265",
  "273 absent", personal-only 271/272/105. Screens 13/14/16-20,
  14-nocar, 17-error, 18-firstopen, 20-foreign all state 9.3.10-rc1
  with correct sizes/entries (viewed; no stale rail found this
  round). Every installer screen is headed "Installer plan · concept
  wizard", states shipped install is installer.py CLI + manual SSH,
  and each drawn button names its CLI/manual equivalent (15 Print
  plan default-focused while Make backup is filled; 19 Restore
  "manual SSH · no confirm screen"). No screen claims a GUI/USB
  installer ships.
- Neither zip contains a hero/pngwing/lineart/nbt-aad/nbtapps entry,
  and no zip entry is byte-identical to any file in
  `design/hero-src/` or `design/hero-art/` (re-hashed by this
  auditor). Shipped `extras-usb/mtools-picture.png` is the motif-free
  picture, 41,026 B, sha256 `f12c3ff2…5530`, both bundles.

## Findings

### C14-01 (Medium, host-fixable) — design/payload-resources still presents the superseded motif art as the shipped picture/previews; checker does not cover it

`design/payload-resources/README.md:4-6` says "`mtools-picture.png`
**is** in 9.3.9-rc1 slim/full as `extras-usb/mtools-picture.png`
(original programmatic art, sha256 `9bd86eb1…5208`, hash-pinned in
the builder)". None of that is current truth: canonical is
9.3.10-rc1, and the shipped picture is `f12c3ff2…5530` (41,026 B),
not the design-folder copy `9bd86eb1…5208` (42,098 B). Viewed side
by side, the only visual difference is exactly the Phase 13
motif removal: the design copy still carries the three blue
parallelograms under the car; the shipped picture does not. The
same staleness runs through the whole folder: `manifest.json` and
the generator `design/src/payload_resources.py:134` declare
`bundle_target: 9.3.9-rc1…`, the generator still draws the `TRI`
parallelogram mark into the picture and all 11 previews
(`payload_resources.py:31-32,111` even call it "monochrome-blue …
no M stripes" while drawing the three-bar mark), and none of the
11 design previews hash-matches the `59000.png` actually shipped
inside the bundles' `*_ALL_Images.zip` files (shipped previews are
the motif-free text-only set; e.g. MBoost shipped 23,017 B
`67d3e9401bf6` vs design 32,964 B `e28a5120aab1`).

Risk is concrete, not cosmetic: the README gives a live route
("USB root → Tools (266) Car picture > Install from USB"), so
following it with the design-folder file installs the motif version
Phase 13 removed, and re-running the documented generator
regenerates motif art + a 9.3.9 manifest. `check_ui.py` has no
payload-resources coverage (no reference to the folder), so ALL
CHECKS PASS coexists with it — same blind-spot class as C13-01,
one folder over. Fix direction (not done): regenerate/replace the
folder from the shipped motif-free art or mark it superseded with
the shipped hashes, update README/manifest/generator to 9.3.10
runtime truth, and add a checker guard hashing
`payload-resources/mtools-picture.png` + previews against the dist
zips (or banning the folder from claiming bundle membership).

### C14-02 (Low, host-fixable) — HERO-LICENCE.md still anchors on superseded 9.3.9-rc1; stale-version guard does not reach it

`design/HERO-LICENCE.md:82`: "this team did not put the artwork into
any bundle (bundle rebuild/version is the integration team's, and
the dist seen during this work was 9.3.9-rc1 slim/full)". The
parenthetical is historical, but it sits in the current licence
record a reader uses to decide hero inclusion, and nothing in the
file states the current 9.3.10-rc1 exclusion that this auditor
re-verified by hash. The checker's generic superseded-version ban
evidently does not scan this file (a current-design grep for
`9.3.x-rc1` ≠ 9.3.10 returns only this line, the payload-resources
items in C14-01, the historical `phase13-fix-ui.md`, and checker
self-tests). One-line update + extend the doc list.

### C14-03 (Low, design) — installer status rows and step rail look clickable, with no on-screen not-clickable label

On 14/15/16/18/19/20 and the installer states, the content rows are
full-width rounded cards with a status dot and right-aligned label,
and the left rail lists steps 1-5 with the current step highlighted
— the standard affordance of a clickable wizard. None of them are
targets (checker installer targets are only the 2-3 bottom buttons;
SCREEN-SPECS says rows are display only for 15), and unlike the HU
screens, which label rails/footers "DISPLAY ONLY / not tappable",
no installer screen says the rows/steps are not clickable. The
"concept wizard" heading and per-button CLI sublabels mitigate, and
this is a desktop mock, not the car — hence Low. Either de-card the
rows or add one "rows are status only" line to the shell; the HU
side already solved this class (C13-03), the installer side has not.

### C14-04 (Low, design/car decision) — concept screens still carry the M-motif the shipped art removed; Cluster map is a live-looking control over an unknown source

Two residual fake/motif items, both honestly labelled but undecided:

- Every screen header draws the blue/dark/red `///` mark, the
  focused tile/row spine repeats the three colours (01 Gauges, 05
  Accent, 11 Back, viewed full-size), and the 05/24 "M Dark" swatch
  is a blue/red split. Shipped bundle art is motif-free (C14-01
  evidence), so the screens are now the only place the motif lives.
  They are labelled native concept/not shipped, which caps this at
  Low, but a native UI built from these screens as-drawn would
  reintroduce exactly what Phase 13 stripped from the payload.
  Decide: motif is concept-only (say so in DESIGN/GALLERY and guard
  it) or redraw the mark/spine/swatch motif-free.
- 05 Cluster map is a real target with a chevron ("Unknown · not AA
  sender >") whose binding is "open cluster-map setting" with value
  unknown until its source is proven (BINDING-CONTRACTS). The screen
  does not overclaim — Unknown and not-an-AA-sender are on the row —
  but it is a control that opens a setting MDeck cannot yet source
  or write truthfully. Keep it status-only like the AirPlay/NBT-AAD
  rows until the source exists, or label the destination a concept.

## Touch / focus / contrast / day-night — holds, residuals unchanged

- Touch: geometry passes as declared (HU min 96x76 on 03, installer
  min 224x80, hit-slop +5px/side clamped, touch/controller parity
  18/18), and the UNVERIFIED story is stated on the screens
  themselves: 22 says "demo only · design zone x180..1140, touch
  UNVERIFIED on W20204I" and "Controller — proven path / Proven key
  row x316..1124 only"; GALLERY/checker carry the 49/92 census.
  No screen claims full-screen touch works. Residuals are car-tier,
  not host-fixable: touch beyond the key row, 36px-vs-76px height,
  03's 37 targets at the floor with Rescan up to 36 detents from
  the ECU1 default, 05's spatial jump Accent → swatches → Cluster/
  Diagnostics → Apply.
- Focus: defaults viewed match the checker (01 Gauges, 03 ECU1 with
  Rescan spined last, 05 Accent with SELECTED-vs-focus language
  distinct, 11 Back with Start disabled+"park to enable", 14 Review
  changes, 15 Print plan, 19 Keep MDeck, 22 Next, 17-error Close,
  20-foreign Close). Destructive Restore is never filled or
  default. State focus 99/99+6+20 is a declared-spec census; only
  13 non-day states are rendered and GALLERY says so.
- Contrast/day-night: 36/36 night (worst 5.79:1) and 36/36 day
  (worst 5.10:1) are palette-pair arithmetic, labelled as such;
  glare/arm-length legibility UNVERIFIED. All 25 day renders exist
  with identical geometry/focus (viewed sheets + 01/05-day
  full-size; hero plate stays dark navy by design), headers/footers
  say "Day concept · switch trigger TBD", 05 says "Day switch TBD"
  on screen. No screen claims an automatic switch exists. Dense 15
  table remains the thinnest legibility case; nothing claims it
  proven-readable in-car.

## Hero LCI truth / NBT-AAD / terminology — holds

- Hero: 01 night+day eyebrow "ILLUSTRATION · 2021 LCI LINEART" +
  "2021 LCI lineart · your car is pre-LCI · likeness unverified";
  11 caption under the top-view plate (front/rear rail views share
  it); 25 subtitle + footer; hero-car caption adds "PNGWing
  reference-only (HERO-LICENCE.md)"; gallery header repeats it.
  The art is visibly an LCI F90 (joined kidneys/slim lamps front,
  LCI tails rear, multi-spoke wheels that are neither the maintainer's S101SC
  nor stock); nothing calls it his exact/pre-LCI car. Likeness
  UNVERIFIED pending the maintainer; exclusion from both 9.3.10 zips
  re-verified by hash (above); full/personal inclusion not added.
- NBT-AAD: foreign/detection-only wording on every screen/state
  where it appears (01/05/09/12/13/14/15/18/19/21-23 + states,
  viewed), never a target (05 row is amber-spine status-only,
  "NOT TAPPABLE"), never installed/updated/removed/renumbered/
  managed, no second AA path, no HUD/cluster sender (05 Cluster map
  row says "not AA sender"). A grep of layout words/GALLERY/
  SCREEN-SPECS for NBT-AAD/Android Auto returns no affirmative
  manage/install/update claim. Diagnostics-busy (09) and
  onboard-scan-busy correctly say detection-only, no queue, retry
  when free.
- Terminology/fake controls: example/mock/concept labelling is
  consistent (values marked example, 13 Updates "None in v1 /
  Check now explains, installs nothing" with Check now disabled,
  02/08 twin-bank labelled native concept with shipped 260
  right-bank-only stated, Live Data "no connector", Strobe gates
  OFF/no interlock on 11 and 15). No checkbox, toggle, or
  one-click/automatic claim found on current screens. Exceptions
  are C14-03 (installer row affordance) and C14-04 (motif,
  Cluster map) only.

## Verdict

Counts: **High 0, Medium 1, Low 3**. Host-fixable: C14-01, C14-02.
Design/car-tier: C14-03, C14-04, plus the standing residuals
(touch beyond x316..1124 UNVERIFIED with 49/92 targets outside it,
03 grid at the floor, contrast = palette arithmetic not legibility,
day switch trigger TBD, hero likeness UNVERIFIED pending the maintainer,
car-proven 0/11, MDeck-native QNX 0/15). The screens themselves are
truthful at 9.3.10-rc1 — installer table matches the re-measured
manifests row for row, hero LCI labelling and NBT-AAD
detection-only wording hold everywhere viewed, and Phase 13's
C13-01/02/03 fixes are real on the renders. The one Medium is again
a checker blind spot rather than a screen regression:
`design/payload-resources/` still ships the superseded motif
picture/previews under a 9.3.9 "is in the bundle" claim, with a
live USB-install route and a generator that would recreate them,
while the checker reports ALL CHECKS PASS because it never looks
at that folder. Nothing fixed, rebuilt, pushed, or installed;
installer-exe untouched.
