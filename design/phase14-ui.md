# MDeck Suite Phase 14 — Team 2 UI (day/night, hero, bundle truth)

PC only. Scope held: `design/` only plus
`docs/phase14-team2-ui.md`. Nothing on the car, no push, no
framework/installer-exe/bundle edits, no bundle rebuild
(coordinator does that). Canonical bundles unchanged:
**9.3.10-rc1** slim 8,862,743 B (120 entries), full
18,638,237 B (215 entries), default 260-270 = 66.9 MB /
106 files, 938 tests (791 + 147) at Phase 13 integration.
Before copies: `rounds/p14-before/`. Car-proven 0/11,
MDeck-native QNX 0/15 — unchanged; nothing here raises either.

Phase 13 audit C findings C13-01/02/03 were closed by the
Phase 13 fix team; Phase 14 takes the host-fixable residuals
that audit named as nits/limits, plus day/night, hero-art
integration truth, installer/onboarding bundle truth and
terminology. Touchscreen + controller remain both first-class;
touch beyond the proven key row x316..1124 is UNVERIFIED
(49/92 HU targets outside it, design zone x180..1140
inferred), the controller is the fallback, and the Phase 13
first-install capture protocol (`phase13-ui.md`) decides it.

## 1. Day palette: deeper accent, worst pair raised

Day accent `#005EB8` (0,94,184) -> `#0054A8` (0,84,168) in
every day render path (`layout.D_ACC`, `render_day.DAY` +
contact-sheet labels, `render7.DAY` hand-built 01/02) and the
checker focus-pixel day accent. Palette-pair arithmetic only
(not legibility proof; glare/arm-length UNVERIFIED, switch
trigger TBD):

- day contrast still 36/36; worst pair 5.10:1 (primary sub on
  accent) -> 5.60:1 (fault on panel-focus);
- day primary sub on accent 5.10 -> 5.92:1; white on accent
  6.38 -> 7.41:1; accent on panel-focus 5.13 -> 5.96:1.
- Night palette unchanged (worst 5.79:1 dim on panel-focus).
- Geometry, text, focus order/defaults unchanged; hero plate
  stays dark navy day and night by design.

All 25 day renders + day contact sheet re-rendered and
screenshot-reviewed (contact sheet full, plus full-size
01/05/11/15/21/25 day). Simple modern look kept; the deeper
blue reads as the same accent family, not a new colour.

## 2. Hero rail caption (audit C nit)

Screen 11's front/rear rail art previously shared only the
caption under the top-view plate. The rail now carries its
own `2021 LCI art` caption (SB15, centred under REAR, clear
of the plate) on night, day and ready-state renders, declared
in words (`Front rear rail 2021 LCI art`). The sourced set
depicts a 2021 LCI car; the maintainer's is a 2019 pre-LCI — likeness
UNVERIFIED, the maintainer judges. PNGWing grants no redistribution
licence: artwork is reference-only / personal-use only, never
in bundles, never in the public export; keep PNGs out of
public export (derivative renders gitignored, fallback drawn
car when `hero-art/` is absent). Full/personal inclusion
remains the maintainer's pending decision, not added.

## 3. Onboarding bundle truth (21/25 bookends)

Installer screens already state the exact bundle in the rail;
onboarding stated the app set but no version. Subtitles now
state it, night and day, without crowding the right column
(measured text widths, screenshot-reviewed full-size):

- 21: `Concept guide · bundle 9.3.10-rc1 · 11 apps 260–270 ·
  art: 2021 LCI lineart` (SB16);
- 25: `M5 F90 pre-LCI · twin DME · bundle 9.3.10-rc1 ·
  art: 2021 LCI lineart` (SB17).

Guide remains concept, not in bundle (footer unchanged).
Declared words + day state words carry the version, and
`bundle_issues()` now requires `bundle <runtime version>` on
21/25 and their day variants, so a future bump fails until
relabelled there too. Terminology otherwise unchanged and
checker-enforced: Strobe (parked only), Fault codes 264 =
HealthOwlFS, Engine codes 105 personal-only, RoadJet one
word, NBT-AAD foreign via NBTApps detection-only, never
installed/updated/removed/renumbered by MDeck, no second AA
path, no HUD/cluster sender.

## 4. Payload/hero integration truth (checker blind spot)

Residual of the C13-01 class, outside the Phase 13 scanned
set: `payload-resources/README.md`, `manifest.json` and
`src/payload_resources.py` still stated a superseded bundle
and claimed the design original picture **is** the shipped
file; `HERO-LICENCE.md`/`NOTICES.md` named the superseded
dist / slim-only exclusion. Re-measured against the canonical
zips (read-only): shipped `extras-usb/mtools-picture.png` in
both 9.3.10-rc1 bundles is the motif-free derivative,
41,026 B, sha256 `f12c3ff2…5530`, builder hash-pinned; the
design original (42,098 B, `9bd86eb1…5208`) is its input, not
the shipped file; shipped previews are motif-free text art,
design previews are inputs not in any bundle as-is; neither
zip contains a hero/PNGWing/lineart or NBT-AAD/NBTApps entry.

Fixed in place: payload README/manifest/generator,
HERO-LICENCE Phase 14 addendum, NOTICES, `hero_art.py`
docstring (slim/full, personal-use, 2021 LCI vs pre-LCI).
Guard: `phase14_issues()` in `check_ui.py` scans those five
files for superseded bundle-version tokens (generic, vs
runtime truth) plus required current phrases (version,
motif-free, shipped-picture hash prefix, not-the-shipped,
personal, 2021 LCI/pre-LCI, slim/full, public GitHub export),
with negative self-tests (stale version flagged, missing
motif-free truth flagged, clean passes). Regenerating
`payload_resources.py` now writes a truthful manifest; it
still does not refresh shipped bundle art.

## Checker rules added (all with negative self-tests)

- `phase14_issues`: payload/hero docs scanned (above).
- `bundle_issues`: onboarding 21/25 + day variants must state
  `bundle <runtime version>`.
- Day accent constants updated in layout/render/checker so
  focus-pixel sampling matches the renders it samples.

## Screens screenshot-reviewed

Changed night: 11-strobe, 21-onboard-welcome,
25-onboard-done. Changed states: 11-strobe-ready, all 25
`states/*-day.png`, day contact sheet. Gallery contact sheet
regenerated. Full-size review list and exact checker counts
are in `docs/phase14-team2-ui.md`.

## Remaining UNVERIFIED / not claimed

Touch beyond the proven key row, hit-slop behaviour in a real
renderer, swipe/long-press, day switch trigger, glare/
arm-length legibility, hero likeness (2021 LCI art vs the maintainer's
pre-LCI car), native QNX payload (0/15), car proof (0/11).
PNG text beyond the installer bundle rail remains
declared-words/source checked, not OCR-checked. Dense
screen-15 table remains the thinnest legibility case; no doc
claims it proven-readable in-car. 03 grid remains at its
geometric limit (36 cells 96x76, hit slop covers the pitch);
Rescan detent distance and 05 rotate path are unchanged
design, controller parity checker-enforced.

## Phase 14 INTEGRATION addendum (2026-12-14)

Canonical bundles bumped to **9.3.11-rc1** slim 8,871,416 B
(120 entries) / full 18,646,956 B (215 entries), default
66,931,427 B = 66.9 MB / 106 files; rounded sizes unchanged,
so the relabel is version-only (installer rails 14-20, 13,
onboarding 21/25, installer states and day variants
re-rendered, gallery/specs regenerated, checker runtime
truth from dist). The 9.3.10-rc1 numbers above are the
Team 2 build-time record, superseded. Before copies:
rounds/p14int-before/. Detail: ../docs/phase14-integration.md.
