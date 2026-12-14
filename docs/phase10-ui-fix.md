# MDeck Phase 10 — FIX TEAM UI/DOCS (audit C)

2026-12-14. PC only, nothing on car, no push. Framework code and
dist bundle untouched (zip sha256 unchanged
`19f3ed31…d70a63`). Team 2's fixes verified first (264
HealthOwlFS, 271/274 optional, menu text, gallery header), then
the remaining audit-C findings fixed. All 25 screens + 10 states
re-rendered and screenshot-reviewed (contact sheets + full-size
05/15/24; before-copies `design/rounds/p10fix-before/`).
`docs/user-guide.md` rewritten to bundle truth.

Checker: `python3 design/src/check_ui.py` → **ALL CHECKS PASS**
(HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36 night,
focus 25/25, state focus 99/99 +6 redirect +20 N/A =125, hero
band PASS, day contrast 32/32 — worst day pair now 5.10:1, was
4.70 — state dims 10/10, terminology/gallery PASS, self-test
PASS). Guards added: focus-hostile default-last ban (HU),
Reset/Check-now/Retry-later never-default, required/forbidden
truth words per screen + state words, render-source phrase
cross-check (declared words must exist in render2–7 sources),
gallery truth terms; negative self-tests for each new guard.

## Fixed by audit ID

- **C-01 High** Installer 14–20 + nocar/error states relabelled
  "Installer plan · concept wizard"; shipped flow stated on
  screen: `installer.py` CLI dry-run/rehearsal on PC, manual SSH
  copy (ENET, temporary SSH/Bavarian client, Plugins inventory,
  gateway-ip.txt per app, chmod 755, sha256 read-back,
  volume-knob restart). USB/one-click/Save-report claims removed
  (buttons now Print plan / Copy summary / Copy details).
- **C-02 High** Dry-run table carries per-app folder, upstream,
  size and limits (260 right-bank-only, 264 gateway/ENET, 265
  gates OFF, 267 history/CBS write, 270 ≤8 km/h). "5 clashes"
  removed; foreign clash = refuse by name. OwlDrive-untouched
  already fixed by Team 2, verified.
- **C-03 High** Optional selection shown on 15 with checkboxes:
  271 AirPlay 2.5 MB GPL explicit opt-in, 272 pick exactly 1
  vendor (3.0/4.4/7.7 MB), 274 M Apps 34.7 MB instead of
  260–263/265 never both, extras 105/112/118 with write labels.
- **C-04 High** 11 renamed Strobe (265), banner "shipped 265:
  Park/speed gates OFF — parked discipline is yours", rail
  "OFF — no interlock"; same label on 15/18/21/25 + guide.
  12 clear path relabelled extra 105; busy-state "Excluded in
  v1" contradiction fixed.
- **C-05 High** Onboarding 21–25: guide-concept/not-in-bundle on
  every screen; exact-36 seed possible next bundle (units.prefs,
  not rc1; rc1 upstream list/learned-skip), 260 single-bank,
  265 gates OFF, touch UNVERIFIED/controller proven, accent
  Tools-owned-apps only, manual SSH rollback.
- **C-06 High** HU 01–13 labelled native concept / not shipped
  menus / example values in header or footer.
- **C-07 Med** Terminology unified: Gauges, Fault codes (264),
  Strobe (265), Tools/Service with connectors, RoadJet, Save
  snapshot; checker forbids Full Scan/MStrobe-menu/Save report
  etc.
- **C-08 Med** Version + sizes everywhere installer: bundle
  9.2.1-rc1, zip 19.4 MB, default 67.5 MB, per-app/group sizes,
  free-space check on 14/15.
- **C-09 Med** Focus hostiles fixed + checker-enforced: 03
  Rescan first, 05 left-column-then-right-panel, 07 Save
  snapshot first, 22 Next default, 24 M Dark default with
  SELECTED vs focus-ring labels, 13 Back default (Check now
  explains only, disabled), 10-gate chips+Reset locked with
  Back default (Back target added), 09 Back default/no-queue,
  onboarding defaults first-in-order. State variants updated.
- **C-10 Med** Status-only rows flat/no card with amber
  "STATUS ONLY — NOT TAPPABLE"; rails "DISPLAY ONLY / not
  tappable" in amber on every HU/state screen.
- **C-11 Med** Mock/example labels on 01/02/03/06/07/08/09/10/
  12/17/18 + states; partial arithmetic fixed (20 clear +
  2 faults + 1 no answer + 13 not asked = 36).
- **C-12 Med** Day ok darkened (worst day pair 4.70→5.10:1);
  day states clock 10:43, "day palette concept, switch TBD";
  disabled reasons in amber at readable size. Remaining: day
  renders still only 01/02 (coverage gap stated on 05/gallery).
- **C-13 Med** Refusal screen 20 covers train, framework-hash
  mismatch, foreign connector, foreign diagbridge (new
  improvement finding); GPL opt-in consent on 15/05/guide;
  gateway-IP/chmod/restart on 16/17; per-app first-open proof
  on 18 (264 unproven). Undefined "send report" removed.
- **C-14 Med** 18 renamed "Copy verified — not car-proven",
  0/11 as a set; 19 manual-SSH rollback, accent manual.
- **C-15 Low** Hero captioned "ILLUSTRATION · likeness
  unverified" on 01/21/25/day. Likeness itself unchanged —
  the maintainer's judgement.
- **C-16 Low** Checker blind spots narrowed: state words,
  render-source phrase cross-check, focus-hostile and
  never-default guards, expanded required/forbidden terms.
  Still declared-geometry/words, not OCR/pixel truth.
- **C-17 Low** No target shrunk; 10 gained a Back target inside
  the proven zone. 03 grid density unchanged (native concept).
- **C-18 Low** 17 step counter fixed (Step 4 of 5), 12 rows
  re-padded, 24 selected/focus ring languages labelled.
- **C-19 Low** Day clock 10:43; day/night trigger stated TBD
  on 05 + day states + guide (no switch screen invented).

## Remaining (not fixable in UI/docs)

Native screens, first-run guide, twin-bank gauges, gated
Strobe, 273 Updates and day palette remain concept until an
SDP/QNX build; exact-36 seed and any label changes to shipped
menus need a bundle version bump by the builder (not done here,
per scope); HealthOwlFS first-open on W20204I and 0/11
car-proof await the parked session; hero likeness, tune
vendor, AirPlay opt-in, launcher/extras selection are the maintainer's
decisions (listed in the guide).
