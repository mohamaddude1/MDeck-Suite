# MDeck Phase 14 FIX3 — UI (audit C14-01/03/04)

Date: 2026-12-14. PC only. Scope held: `design/` plus this
report only. No bundle rebuild, nothing on the car, nothing
pushed, `framework/installer-exe/` untouched (not read).
Canonical bundles unchanged: **9.3.10-rc1** slim 8,862,743 B
(120 entries), full 18,638,237 B (215 entries), default
260-270 = 66.9 MB / 106 files. Team 2's day-accent, hero rail
caption and payload/hero text-truth fixes were already in and
were not redone. Before copies: `design/rounds/p14fix3-before/`
(26 files).

## C14-01 — payload-resources motif route: FIXED

Team 2 had corrected the words, but the generator still drew
the three-bar mark (monochrome blues) into the picture + all 11
previews, and README/manifest still offered the live route
(USB-root install / zip swap) for the design files. Now:

- `design/src/payload_resources.py`: three-bar drawing removed;
  picture + previews carry a single accent bar (motif-free).
  Docstring + manifest routes state design-input-only / do not
  install directly; shipped motif-free picture/previews come
  from the bundle builder + hash pin, never this folder.
- Regenerated `design/payload-resources/`: picture 41,409 B
  sha256 `d0582971…cbe2` (was 42,098 B `9bd86eb1…5208` with the
  mark), 11 previews regenerated motif-free (e.g. MBoost
  30,029 B `ec4622e0…`), contact sheet regenerated,
  `manifest.json` hashes/bytes/routes aligned to the files.
  Shipped bundle picture truth unchanged in README/manifest:
  motif-free derivative 41,026 B `f12c3ff2…5530`, builder
  hash-pinned, not the design file.
- README: live route removed everywhere (intro, file bullets,
  hard-limits tail); explicit do-not-install / do-not-copy-to-USB
  / do-not-swap-into-zips, builder route only.
- Checker (`check_ui.py`): payload README/manifest/generator
  now ban the mark-drawing code and live-route phrases
  (`Install from USB`, `USB root`, `replace 59000.png`,
  `TRI =`, `for c in TRI`, `parallelogram`), require
  `do not install`, and hash-check manifest vs the actual
  picture/preview files (bytes + sha256 + route truth).
  Negative self-tests: live route flagged, motif generator
  flagged, stale manifest hash flagged, aligned manifest clean.

## C14-03 — installer rows/rail not-clickable: FIXED

`i_shell` (single shell for 14-20, installer states 14-nocar/
17-error/18-firstopen/20-foreign, and day palette-swap renders)
now draws `STEPS · DISPLAY ONLY` on the rail head and, under
every subtitle, `Rows + steps: status only — not clickable ·
only the buttons below act (CLI/manual)`. No geometry, target,
focus order/default or button changed; rows were not de-carded
(design the maintainer loves kept, label added). Declared words carry
`status only not clickable` on every installer screen/state/day
render; checker `fix3_issues` enforces source phrases +
declared words, with negative self-test.

## C14-04 — concept motif / Cluster chevron truth: FIXED (labelling)

Design itself unchanged (no redraw of the `///` header, spine
or M Dark split):

- 05 Cluster map: chevron removed. Row now reads `Cluster map /
  Concept only · source unproven · not AA sender` with value
  `Unknown`; binding (SCREEN-SPECS + BINDING-CONTRACTS) is
  concept-explanation only, writes nothing, until a source is
  proven. Target/focus order unchanged.
- Motif labelled concept-only on screen where the split is
  chosen: 05 `Motif: concept only · shipped art motif-free`,
  24 `Motif split: concept only · shipped art motif-free`.
  DESIGN.md, BINDING-CONTRACTS.md, GALLERY.md (via gen_gallery)
  and SCREEN-SPECS.md (via gen_screen_specs) state the `///`
  header/spine + M Dark split are concept motif only, shipped
  art is motif-free, and a native build must not carry the
  motif into shipped payload art without a the maintainer decision.
  Checker enforces the phrases (source, declared 05 words,
  gallery, DESIGN, BINDING-CONTRACTS).

Docs regenerated: `design/GALLERY.md` +
`gallery-contact-sheet.png`, `design/SCREEN-SPECS.md`;
FIX3 notes appended to `design/DESIGN.md` /
`design/BINDING-CONTRACTS.md`. Changed sources:
`src/payload_resources.py`, `src/render4.py`, `src/render6.py`,
`src/layout.py`, `src/check_ui.py`, `src/gen_gallery.py`,
`src/gen_screen_specs.py`. Re-rendered: 05, 14-20, 24 (night),
05/14-20/24 day + day contact sheet, installer states
14-nocar/17-error/18-firstopen/20-foreign, payload picture/
previews/contact sheet, gallery contact sheet.

## Screenshot review (changed screens, full-size)

`design/05-settings.png`, `design/14-installer-inventory.png`,
`design/15-installer-dryrun.png`, `design/24-onboard-accent.png`,
`design/payload-resources/contact-sheet.png`,
`design/states/05-settings-day.png`,
`design/states/14-installer-inventory-day.png`,
`design/states/18-installer-firstopen.png`. Result: installer
label plain amber under subtitle, clear of rows night + day,
rail head fits; Cluster row sublabel + Unknown clear, no
chevron, Diagnostics chevron unchanged; motif lines clear of
swatches/Apply night + day; payload previews/picture show the
single accent bar only, no three-bar mark anywhere. Pixel diffs
vs before confined to the label bands (05: x226..1023
y311..365; 14: x87..933 y135..211; 24: x227..563 y162..182).
One render slip caught in review: first base-screen render
landed in `states/` (render_states11 import retargets OUT);
stray files removed, base screens re-rendered correctly and
re-reviewed — final `states/` holds only the 39 state files.

## Checker (exact)

`PYTHONDONTWRITEBYTECODE=1 python3 design/src/check_ui.py`
x3, exit 0 each, byte-identical output (sha256 prefix
`1e5f87eba5a6a85f`):

> RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7,
> dims 26/26, contrast 36/36, focus 25/25, state focus 99/99
> (+6 redirect, 20 N/A = 125), hero band PASS, day contrast
> 36/36, state dims 38/38, terminology/gallery PASS, hit-slop
> 18/18, parity 18/18, grid PASS, focus-pixel 50/50,
> primary-fill/rail 76/76, bundle-rail 11/11, font-floor
> PASS, self-test PASS)

## Remaining

- the maintainer decisions unchanged: hero likeness + full/personal hero
  inclusion (not added), motif in a future native build (now
  explicitly concept-only until he decides), Cluster map source
  (unproven; row stays concept-only), parked install, tune
  vendor, AirPlay GPL, extras/launcher, signing key, QNX SDP.
- UNVERIFIED unchanged: touch beyond proven key row x316..1124
  (49/92 outside it), day switch trigger, glare/arm-length
  legibility, hero likeness, native QNX 0/15, car proof 0/11.
- Coordinator: no bundle rebuild needed (no shipped file
  changed; design payload files are inputs only and now say so).
