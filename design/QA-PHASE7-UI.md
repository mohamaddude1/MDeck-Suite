# QA Phase 7 — UI final polish (25 screens + 10 state renders + hero + gallery)

Scope: `design/` only. Audited all 25 final screens + 10 state renders
against DESIGN.md / SCREEN-SPECS.md / BINDING-CONTRACTS.md /
docs/user-guide.md / docs/v1-manifest.md / framework allocation
(260-274: 271 AirPlay GPL notice-only, 272 conditional, 273 reserved,
274 phase-2 launcher; OwlDrive/NBT-AAD untouched status-only).
Screenshot review: round 1 contact sheets (25 + 10 states) + hero;
round 2 changed screens at larger size (01/05/10/11/13/15, day
launcher, launch gate state, 21/25) + gallery contact sheet read
back visually. Nothing on car, nothing pushed, no logos/photos.

## Checker: baseline vs final

Command: `python3 design/src/check_ui.py`, exit 0 both times.

- Baseline: `ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims
  26/26, contrast 36/36, focus 25/25, state focus 99/99 (+6 redirect,
  20 N/A = 125), hero band PASS, day contrast 32/32, state dims
  10/10, self-test PASS)`.
- Final: same, plus new **terminology/gallery PASS** section (below).
  Exact final line:
  `RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36, focus 25/25, state focus 99/99 (+6 redirect, 20 N/A = 125), hero band PASS, day contrast 32/32, state dims 10/10, terminology/gallery PASS, self-test PASS)`
- Contrast minima unchanged: night 5.79:1 (dim on panel-focus),
  day 4.70:1 (ok on panel-focus). Day hero band after v3 regen:
  day (65,84,106) vs night (61,80,102) PASS (opaque paint).

## Consistency audit (no change needed, verified)

- Spacing grid: HU content x196..1140, rails x38..182 / x1154..1402
  display-only and labelled, header/footer fixed (footer chips
  y498..524 on every HU screen, Tap/Rotate/Press/Back named);
  installer step rail + footer buttons fixed geometry 14-20;
  onboarding progress dots + step rail n/5 on 21-25.
- Type scale: gauge 84, hero 54, headline 40-44, tile/row 24-29,
  body/stat 15-19, eyebrow/footer 13-15, minimum 12 (swatch pills /
  ECU subs only). No overflow found in either review round.
- Focus rings: exactly one visible ring per base screen, ring =
  declared default (filled primaries carry a white outline so focus
  survives on accent fill); selected swatch = white outline, focus =
  accent ring + tri-stripe spine (05/24, unchanged).
- Touch: HU targets >=76x76, primaries >=88, gaps >=10, all inside
  proven x180..1140; installer >=224x80. **36px key-row caveat:**
  upstream-proven invisible-button key row is 36px tall; mock targets
  are >=76px, so taller in-page targets still need emulator/car
  proof (documented in SCREEN-SPECS.md + GALLERY.md).
- Day/night: day renders exist for 01/02 only; day palette contrast
  32/32 mechanically, other screens extrapolate the same palette
  (UNVERIFIED glare/switch signal, unchanged).

## Inconsistencies found and fixed (12)

1. **10 Launch units** — before: `0-60 mph` / `1/4 mile` chips
   (also gate state, layout/focus, SCREEN-SPECS, BINDING-CONTRACTS
   `LaunchMode`/mph). User guide + manifest s3/263 say km/h sets.
   After: `0-100 km/h` / `100-200 km/h` everywhere; contract
   `LaunchMode=['0-100','100-200']`, `SPEED_UNIT='km/h'`, run
   start/finish rules restated in km/h.
2. **13 Updates invented version/channel/check** — before: `1.0`
   MDeck, `Channel Stable`, `Last check 2 min ago` (a check that
   cannot exist in v1). After: left rail `273 reserved`, row
   `version from bundle · no update check in v1`, `Channel None in
   v1`, `Last check never · no check in v1`. Contract: version is
   the packaging/bundle version verbatim (bundle version
   `7.0.0-rc1`, corrected by independent QA from a stale pre-RC example), channel literal `none`, `last_check_t=None`
   renders never. Installer mocks claim no version number, so no
   installer/onboarding version drift remains.
3. **05 Settings AirPlay Ready** — before: AirPlay row + status rail
   `Ready` (green), header `All ready`, implying a working receiver.
   271 is notice-only (GPL receiver separate/excluded). After:
   `Notice only` in amber, header `Accent · M Dark`; spec + contract
   state it renders Notice only, never Ready. Still status-only,
   untappable, not in focus order.
4. **15 Dry run entry name** — before: `270 RoadJet` as the MDeck
   app name. User guide/manifest entry is `Road Jet` (RoadJet is
   the legacy folder). After: app `Road Jet`, replaces column keeps
   legacy `RoadJet · optional, included`.
5. **15 Dry run 271 status** — before: `271 AirPlay (optional · 248
   clash)`, implying the receiver installs with the option. After:
   `271 AirPlay notice-only (GPL receiver separate/excluded) ·
   272 Tune (conditional)`; reserved line unchanged (273 Updates,
   274 launcher, OwlDrive/NBT-AAD untouched). Spec generator +
   render docstring aligned.
6. **Declared words stale (21)** — layout WORDS said `Back step
   back`; the render (fixed Phase 6) says `Back exits guide`.
   WORDS aligned; word-count check now guards the term (item 10).
7. **01 Launcher Tools tile** — before: tile named `Tools` (clashes
   with MTools 266, the accent owner) sharing the identical sliders
   icon with the Launch tile. After: tile `Service` (opens 12),
   Launch gets its own flag icon, night + day launcher; layout
   targets/focus, spec actions and mdeck.html mirror aligned.
8. **11 title** — before: `Strobe`. Entry name is MStrobe (265).
   After: crumb + title `MStrobe`, WORDS aligned.
9. **Hero car** — v3 adopted over v2 after side-by-side judgement
   (full + launcher size): front:rear door ratio, thicker C-pillar /
   shorter rear glass, shorter headlight wedge with smaller hex
   DRLs, smaller/dimmer kidney. See HERO-JUDGEMENT.md Phase 7.
   Still stylized, likeness UNVERIFIED, the maintainer judges.
10. **Checker blind spot** — geometry/contrast/focus passed while
    items 1-6 contradicted the guide/manifest. Added
    terminology/allocation + gallery guards to check_ui.py:
    forbidden stale terms and required allocation strings in
    declared WORDS/INSTALLER_WORDS, GALLERY.md indexes all 25
    screens + allocation terms, contact-sheet dims exact.
    Negative self-tests: stale 0-60 mph, 271 optional-notice-only
    removal, gallery missing screen, gallery wrong dims — all
    flagged; clean case passes.
11. **No delivery gallery** — added `gallery-contact-sheet.png`
    (3800x2430, all 25 labelled, aspect preserved) + `GALLERY.md`
    index (purpose/input/gate per screen), both generated by
    `src/gen_gallery.py` from one table; sheet read back visually,
    labels readable, no stretching/clipping.
12. **design-summary.txt stale** — Phase 4 header, RoadJet entry,
    271 optional, hero v2 md5. Refreshed to Phase 7 current state.

Screens regenerated (md5 vs Phase 6): 01, 05, 10, 11, 13, 15,
21 + 25 (hero only), hero-car, states/01-launcher-day,
states/10-launch-gate-moving; new gallery-contact-sheet.png.
All other finals byte-identical. SCREEN-SPECS.md and
EMULATOR-WALKTHROUGH.md regenerated from their generators
(walkthrough taps 107, variant-disabled 75, census unchanged).

## Remaining UNVERIFIED / gaps (unchanged in kind)

- Hero likeness/colour/wheels: the maintainer's judgement (HERO-JUDGEMENT.md).
- On-car/emulator: touch beyond proven zone, 36px vs >=76px key
  row, swipe, font substitution, glare, day/night switch signal;
  day renders for 01/02 only, installer night-only by design.
- Missing layouts: 11 ready/running/STOP, 10 running/result +
  reset-best confirm + sample-rate label, 04 graph detail, 12
  clear confirm flow, 05 palette row + cluster-map setting screen.
- Framework GAPs remain contracted, not implemented; DID scalings,
  oil-ready and delta-alert thresholds unverified; mock values are
  mock. Installer is a mock (inventory/62%/gate string example
  state); no Windows build, no QNX build, nothing on car/pushed.
