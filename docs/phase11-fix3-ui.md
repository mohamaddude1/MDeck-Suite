# MDeck Suite Phase 11 FIX — Team 3 (UI/docs truth)

PC only. Scope held: `design/` + UI docs (`docs/user-guide.md`
bundle relabel + this report). No framework/logic edits, nothing
installed, no push. Before copies: `design/rounds/p11fix-before/`
(25 screens + hero + gallery + 38 states + docs + src).

Inputs: `docs/phase11-audit-C-ui.md` (C11-01..12) +
`docs/phase11-team2-ui.md` (day 25/25, states 38, CLI-choice label,
checker depth; C11-01/02/03 left as design decisions — taken here).

## Checker (exact, final run)

`cd design && python3 src/check_ui.py` → exit 0:

> RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims
> 26/26, contrast 36/36, focus 25/25, state focus 99/99 (+6
> redirect, 20 N/A = 125), hero band PASS, day contrast 36/36,
> state dims 38/38, terminology/gallery PASS, grid PASS,
> focus-pixel 50/50, font-floor PASS, self-test PASS)

Bundle truth line (derived from dist at runtime):
`9.3.3-rc1 family 9.3.x, slim 8.9 MB, full 18.7 MB, default
67.0 MB (106 files, slim 120 / full 215 entries), personal-only
[105, 271, 272], gateway-auto ['ExhaustOwl', 'HealthOwlFS'], seed
shipped True, strobe 'Strobe (parked only)' gates OFF True`.

Bundle moved twice mid-round (9.3.2-rc1 → 9.3.3-rc1, slim entries
128 → 120, then same-version slim/full rebuilds changing exact
bytes/hashes). Each time the checker failed on drift as designed;
screens/gallery/layout entry counts and the guide's exact
version/filenames/byte counts/sha256 were re-derived from the
dist manifests + `.zip.sha256` sidecars at runtime (not guessed)
until ALL PASS. If dist bumps again after this report, expect the
checker to fail until the same relabel is repeated — that is the
guard working, not a regression.

## Findings fixed

- **C11-01 (installer choices) — fixed, explicit CLI-choice
  design.** No fake checkboxes anywhere (checker now fails if
  `[ ]` is drawn in render sources). 15 retitled "Review plan —
  choices are CLI flags"; optional section is six separate risk
  rows: 271 AirPlay personal-only GPL opt-in; 272 Tune pick
  exactly 1 vendor, personal-only write; 274 M Apps INSTEAD of
  260-263/265 never both; 105 Engine codes personal-only fault
  clear; 112 xDrive write separate opt-in; 118 exhaust write
  separate opt-in (105/112/118 no longer one grouped tick).
  14 slim/full row labelled "CLI choice: slim or full — pick the
  zip in the CLI". 15 default focus is now Print plan, not Make
  backup, so the flow no longer proceeds past the decision.
  Operable in-wizard selection targets were *not* built: the
  shipped installer is the CLI, so operable mock checkboxes would
  be the lie; the design now says so on the screen.
- **C11-02 (dangerous defaults) — fixed.** 16 base state is
  pre-verification: default Back, Start SSH copy visible-disabled
  "locked until backup verified" (enables only in the
  backup-verified state, still never default), rows amber
  Not done / Not yet / Rollback path **Not ready** (no Ready
  before verified), subtitle "Example plan — no backup verified
  yet", example train chip amber. 10 default focus is the
  selected 0-100 km/h mode chip (focus order chips → Arm → Reset
  → Back); Arm labelled "primary · parked only", unfocused.
  23 default Later; Run first scan is primary fill, unfocused;
  title "First scan (example)?", gateway "not checked yet",
  amber dots. `layout.NEVER_DEFAULT` now also bars Arm timer /
  Run first scan / Start install / Make backup as default in any
  base or variant cell (checker-enforced).
- **C11-03 (focus/primary/selected) — fixed.** One language,
  stated on 05/10/24 and in SCREEN-SPECS global rules + gallery:
  **blue outer ring = focus** (solid ring on every focused
  button/target, installer + onboarding + HU), **blue fill =
  primary** (no ring when unfocused), **white inner outline
  (dark in day) + SELECTED tag = selected**. 24: M Dark carries
  white inner outline + tag (selected) inside the blue focus
  ring; Use accent is blue-fill primary, unfocused; subtitle,
  GALLERY, SCREEN-SPECS and checker all agree default = M Dark.
  10 mode chip and 05 swatch use the same selected treatment.
  17-error: Close focused (blue ring), Restore backup promoted
  to primary fill, Try again demoted to plain button
  "only after restore" — retry no longer outranks restore.
  Focus-pixel checker still proves exactly the declared default
  renders focused, night + day (50/50).
- **C11-04 (stale prose) — fixed.** DESIGN.md, SCREEN-SPECS.md
  (regenerated from layout, generator de-staled), BINDING-
  CONTRACTS.md and GALLERY.md corrected in place: 271
  personal-only GPL opt-in (not notice-only/separate-excluded),
  273 absent, 274 M Apps optional alternative, HealthOwlFS is
  the 264 default app (only NBT-AAD/foreign untouched), 270
  RoadJet, 14 example-train/not-checked (not "Found your car …
  5 clashes"), old exact bundle numbers replaced by
  runtime-derived wording, focus orders/defaults match pixels
  (10 chip, 15 Print plan, 16 Back + locked Start, 23 Later,
  24 M Dark), AirPlay contract field has no `ready` state.
  Checker doc guard now scans the **whole** DESIGN/SCREEN-SPECS/
  BINDING/GALLERY files (not just the last phase section) against
  an expanded stale-term list, so old-section prose cannot
  silently re-stale. Each doc gained a Phase 11 FIX note.
- **C11-05 (status-row mimicry / Ready pills) — fixed.** 05
  AirPlay/Android Auto rows are now inset flat strips with an
  amber spine, no card, no chevron, larger (14px) STATUS ONLY —
  NOT TAPPABLE sublabel; they no longer share tappable-row
  geometry. Generic Ready claims removed: 12 header "Example
  state", 25 "Guide done (example)" / status "Guide concept",
  16 "Not ready", 23 title no longer "Ready to scan?". AirPlay
  remains status-only, Full only, never Ready, never a target.
- **C11-06 (mock labelling) — fixed where headline-sized.**
  01: every tile + rail value labelled example, header "Native
  concept · example", "2 min ago" → "example" (night + day).
  04: header/rail "Mock values · example" (no Live pill).
  14/15/16/17/18/19 + first-open/foreign states: amber
  `NBTevo_W20204I (example)` chip, unverified rows amber,
  18 "Example: copy verified — not car-proven". 21 "Concept
  guide (example): 11 apps, 260–270", amber dots. 10 header
  example. 13 footer Press = explains (not check).
- **C11-07 (day footers) — fixed.** Day tag is now "Day concept
  · switch trigger TBD" everywhere (render_day, hand-built
  01/02, layout declared words, checker required phrase — the
  previously missing render-source phrase now exists drawn).
  Day footers append to, never replace, night truth footers
  (01 native-concept/not-shipped-menus, 02 shipped-260-right-
  bank-only both present in day renders, screenshot-verified).
  Day selected outline is dark and legends say inner outline,
  not white, where palette-swapped (24 subtitle repainted).
- **C11-09 (small text at decision points) — improved.**
  15 optional/risk rows 15px with per-row risk column, table
  respaced so nothing clips the card border (previous bottom
  line was clipped); 05 status sublabels 13 → 14px; installer
  rail bundle/entry text 14 → 15px. Font floor ≥13px remains
  checker-enforced. HU footers/rails remain 13-14px by design.
- **C11-11 (nits) — mostly fixed.** 15 "sizes rounded" kept;
  10 speed bar no longer truncated behind Back; 13 Press
  explains; menu naming (Settings/Live Data/Home native-concept
  faces vs connector menu text) stated in gallery/specs.
  22 Back bottom-edge artefact and 03 cell-name reconciliation
  remain (below).
- **C11-12 (gallery) — improved.** Bundle wall-of-text broken
  into bullets incl. focus language + CLI-choice rule; rows for
  10/15/16/23/24/25 carry correct defaults; sheet header states
  mocks only + hero unverified; GALLERY.md states the contact
  sheet proves layout/colour only, open installer screens
  full-size to read text. Sheet dims unchanged (3800x2430,
  checker-enforced), so installer body text at contact scale
  remains unreadable by construction.

## Screenshot review

Every changed screen viewed full-size: night 01, 04, 05, 10, 12,
13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25; states
14-nocar, 17-error, 18-firstopen, 20-foreign, 23-scan-busy;
day 01, 02, 10, 15, 24 full-size + gallery and day contact
sheets (remaining day renders are palette swaps of reviewed
night geometry/text/focus, identical by construction).
Defects found in review and fixed at source, then re-rendered
and re-viewed: 15 optional rows cramped/clipped at card border
(respaced, footer line inside card); 15-day day-tag overlapping
the footer line; 10/05 day legends saying "white outline" in
day palette; 01-day hand-built tiles/rail still carrying
unlabelled live-looking values; 25 green example dots → amber.

## Remaining / not claimed

- C11-08 ergonomics largely remain by design: 03 grid 36 cells
  96x76 (Rescan default first, dial reach up to 36 detents),
  02/08 centre-card-only target with gauge cards looking
  tappable, 06 cells display-only, 05 focus zig-zag, display-
  only rails at both edges, 01 tiles not mapping 1:1 to the
  11-app set (Settings/Live Data are native-concept faces, now
  labelled example; Shift/Warm-up/Sport/RoadJet/Tools-as-menu
  still absent from the launcher concept). No geometry change
  was made; these need a layout decision, not a truth relabel.
- C11-09 remainder: HU footer/rail/grid sublabel text and
  disabled-state legibility in glare remain unproven (no car,
  no arm's-length/sunlight check); day palette is the only
  glare proxy and its switch trigger is still TBD.
- C11-10 hero: unchanged stylized illustration. Honest label
  everywhere ("YOUR CAR · ILLUSTRATION / likeness unverified",
  gallery header, guide): long rear overhang/short front deck,
  tiny kidney ovals, hexagonal headlights, two exhaust tips,
  oversized thin-spoke wheels, weak Hofmeister kink/M gill.
  It reads as a dark F90-ish sedan profile, **not the maintainer's exact
  pre-LCI car**. the maintainer judges; do not present it as his car.
- 22 Back button bottom edge shows a panel-line artefact;
  24-day SELECTED/M DARK pills show a small repaint seam from
  the day label fix. Cosmetic, noted, not hidden.
- Native screens, guide, twin-bank gauges, gated Strobe and
  day mode remain concept until an SDP/native build; touch
  beyond the key row, swipe and renderer fidelity UNVERIFIED;
  0/11 car-proven. Installer screens remain a concept wizard;
  shipped install is installer.py CLI + manual SSH.
