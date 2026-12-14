# MDeck Suite Phase 11 — Team 2 (Simple Modern UI / touch)

PC only. Scope held: `design/` only + this file. Nothing on car, no
push, no authors contacted, licences preserved, no BMW logos/photos.
Before-round copies: `design/rounds/p11-before/` (25 screens + hero +
gallery + 10 states + docs + src).

## What changed

### Day renders: 2/25 -> 25/25 (C-12a, C11-07)
- New `design/src/render_day.py`: re-runs the exact night screen
  functions for 03-25 with the day palette swapped into every render
  module, so geometry/text/focus are identical by construction.
  Clock 10:43, footer/tag "Day concept · switch TBD" appended to (not
  replacing) the night truth footer. Hardcoded night fills are
  substituted at draw time (rr/line wrappers) so text anti-aliasing
  blends with day fills — first pass post-remapped and produced dark
  halos on fault/disabled text; screenshot review caught it, fixed at
  source, re-rendered and re-viewed. Swatch pills repainted with white
  labels; 24 day subtitle corrected to "Dark outline = selected".
- 01/02 hand-built day renders kept; their footers now carry the truth
  caveats they previously dropped (01 native concept/not shipped
  menus, 02 shipped 260 right bank 0x12 only).
- `states/day-contact-sheet.png` (3800x2430) + 23 new
  `states/*-day.png`. Day contrast parity: 4 pairs added
  (disabled/warn surfaces), day 36/36 like night (worst 5.10:1).

### State coverage: 10 -> 38 state renders
New `design/src/render_states11.py` (all screenshot-reviewed full-size):
- `11-strobe-ready` — parked concept gate passed, Start enabled,
  Back still default (start/write never default), gates-OFF banner kept.
- `13-updates-explains` — Check now explains only, installs nothing.
- `18-installer-firstopen` — per-app 260-270 first-open checklist,
  264 HealthOwlFS flagged unproven, 265 gates OFF (C-13 gap).
- `20-installer-foreign` — foreign connector/diagbridge refusal,
  do-not-delete, personal-only flag refusal (C-13 gap).
- `23-onboard-scan-busy` — Run disabled with reason, Later default.

### Installer truth vs slim/full bundle (sizes/counts/defaults)
Verified against dist manifests at runtime (bundle was 9.3.1-rc1 at
start; a parallel team bumped dist to 9.3.2-rc1 mid-round — rounded
sizes/counts/defaults are unchanged, screens remain true):
- Rail on all installer screens now: "128 / 215 entries"
  (slim/full zip entry counts, derived from the zips by
  `bundle_truth.py`, checker fails on drift).
- 15 subtitle: default 67.0 MB "(106 files, sizes rounded)"
  (C11-11 rounding nit); per-app sizes/menu/personal-only/gateway-auto
  already runtime-checked and unchanged.
- 15 optional lines: drawn `[ ]` checkboxes removed, now labelled
  "CLI choice:" — selection is CLI flags, not operable checkboxes
  (C11-01 partial; real selection targets remain a design decision).
- Dry-run table/optional text 14 -> 15px (detail column widened
  720 -> 700); grid fault codes + swatch labels 12 -> 13px.

### Mechanical checks extended (`check_ui.py`)
- Grid completeness: 36 ECU labels unique (DME R/L, BDC, HU, KAFAS),
  36 cells exact 9x4 geometry 96x76 pitch 106x86, registry
  `docs/f90-ecu-registry.json` 36 unique addresses incl 0x12/0x13/0x5D.
- Focus-ring sampled pixels, night + day: exactly the declared
  default is rendered focused on every screen (50/50). Selected
  swatch outline and unfocused filled primary correctly do not count;
  17 Cancel safely is the declared unfilled-primary exception.
- Font floor >=13px across render sources (negative self-test).
- Bundle entry/file counts cross-checked (screens + gallery);
  day declared-words completeness for all 25 day renders.
- Touch floor-margin report: 45 HU targets exactly 76px tall,
  12 primaries exactly 88px (03 grid thinnest, C-17 unchanged).
- Negative self-tests added for grid/registry/focus-pixel/font/counts.
- SCREEN-SPECS generator de-staled (element names now asserted equal
  to layout focus+disabled; Print plan/Copy summary/Copy details/
  Save snapshot/Retry later/Gauges/Fault codes, AirPlay personal-only,
  274 optional alternative, 24 default M Dark) and specs regenerated
  with phase notes preserved (C11-03/C11-04 specs portion).
  Gallery 24 row default-focus corrected; gallery regenerated.

## Checker result (exact)
`python3 design/src/check_ui.py` exit 1, sole cause outside this
team's scope: dist bumped to 9.3.2-rc1 mid-round and
`docs/user-guide.md` (not design/) still carries 9.3.1-rc1 exact
version/filenames/byte counts. All design-side counts pass:

```
HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36,
focus 25/25, state focus 99/99 (+6 redirect, 20 N/A = 125),
hero band PASS, day contrast 36/36, state dims 38/38,
grid PASS, focus-pixel 50/50, font-floor PASS
terminology/gallery FAIL + self-test FAIL only on
docs/user-guide.md vs 9.3.2-rc1 (integration relabel needed)
```

Against 9.3.1-rc1 (start of round) the same checker was ALL PASS
except the then-missing day/state coverage this round added.

## Screenshot review
Viewed: gallery + day contact sheets; full-size 03/05/14/15 night,
03/11/15/24 day, 01/02 day footers, all 5 new states. Defects found
and fixed at source: day text halos (draw-time fill substitution),
24 day "white outline" subtitle, swatch pill label contrast/width,
installer day step-circle numbers, 01/02 day footer truth drop,
15 checkbox implication. Changed night screens are only
03/05/06 (13px text) and 14-20 (rail counts; 15 also table/counts) —
pixel-diff vs p11-before confirms no other night screen changed.

## Remaining / not claimed
- C11-01 full fix (operable optional selection targets/focus order)
  and C11-02 consequential defaults (16 Start / 10 Arm / 23 Run):
  design decisions for the maintainer/director, not changed unilaterally;
  screens now at least label selection as CLI choice.
- C11-03 focus language (filled primary vs focused) unchanged;
  checker now proves the rendered ring matches the declared default.
- C-12/C-17 margins: day coverage closed, table/grid text raised;
  15px footer/rail text, 96x76 grid cells and floor-size targets
  remain by design; glare/arm's-length unproven (no car).
- Day switch trigger TBD; native screens/guide/twin-bank/gated
  Strobe remain concept until SDP build; touch beyond key row,
  swipe, renderer fidelity UNVERIFIED; 0/11 car-proven.
- Hero: unchanged stylized illustration, likeness UNVERIFIED —
  reads as a dark F90-ish sedan profile, not the maintainer's exact car
  (wheels oversized, kidney/headlight detail generic). the maintainer judges;
  labelled illustration/likeness-unverified wherever it appears.
- Integration: relabel `docs/user-guide.md` to 9.3.2-rc1 exact
  version/filenames/bytes to return checker to ALL PASS.
