# MDeck Phase 15 — RE-AUDIT C: UI / touch (independent)

Date: 2026-12-14. PC only, read-only except this report. No car
contact, no push, no authors contacted, `framework/installer-exe/`
not read/touched. Canonical design relabelled **9.3.12-rc1**.
Tiers unchanged, nothing raised: car-proven **0/11**,
MDeck-native QNX **0/15**, overall **60-70%**.

Viewed full-size by this auditor (8 renders):
`14-installer-inventory`, `16-installer-backup`,
`states/14-installer-nocar`, `states/14-installer-inventory-day`,
`states/16-installer-backup-day`, `states/11-strobe-day`,
`states/21-onboard-welcome-day`, `states/25-onboard-done-day`.
Inventory counted directly: 25 base screens, 38 state renders
(25 day + 13 non-day).

## Checker re-run (exact, this auditor, x3)

`PYTHONDONTWRITEBYTECODE=1 python3 design/src/check_ui.py`
run 3 times: exit 0 each, outputs byte-identical
(42,001 B, sha256
`12616563683dd88922eccde149c8a5e930da75ffc0efc146dafe31f916dad572`):

> RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims
> 26/26, contrast 36/36, focus 25/25, state focus 99/99 (+6
> redirect, 20 N/A = 125), hero band PASS, day contrast 36/36,
> state dims 38/38, terminology/gallery PASS, hit-slop 18/18,
> parity 18/18, grid PASS, focus-pixel 50/50, primary-fill/rail
> 76/76, bundle-rail 11/11, font-floor PASS, self-test PASS)

Claimed ALL PASS x3 confirmed. Touch residuals unchanged and
honestly labelled in checker output: 49/92 HU targets outside
proven key row x316..1124, touch beyond it UNVERIFIED, 03 grid
96x76/10px floor, day switch trigger TBD, contrast is
palette-pair arithmetic not legibility/glare proof.

## C15-01 — SSH precondition: CLOSED

Canonical line, identical on all 5 renders viewed, warn colour,
fits every box with margin, no clipping/overlap:

> SSH must already be unlocked by your tooling — MDeck does
> not open SSH; no Enavevo route. Stop if not.

- 14 (+day): footer box middle line (`render6.py:164`, SB(16)).
- 16 (+day): `Before you start` first bullet (`render6.py:241`,
  SB(16)); other three bullets follow, no collision.
- nocar: own warn box under never-guess text
  (`render7.py:446`, SB(16)) — refusal now names the
  precondition, not only cable/IP troubleshooting.
- Day 14/16 inherit by construction (`render_day.py:178,180`
  re-run `render6.inst_inventory/inst_backup`); declared day
  words appended only for those two (`layout.py:394-395`).

Guard verified independently (in-memory mutation probes, not
just the built-in self-test): `ssh_unlock_issues()` clean on
real sources; missing declared flagged separately for each of
14, 16, nocar, 14-day, 16-day (5/5); source x2 flagged;
source-only (declared stripped) flagged for all 5; each of the
10 `SSH_BANNED` phrases flagged in source (10/10, incl.
`mdeck opens ssh`, `enavevo unlock`, `via enavevo`,
`bavarian`). Exact source census over the checker's 13-file
`_src_text` set: `SSH_LINE` x3 total — `render6.py` x2 +
`render7.py` x1, 0 in the other 11 files (layout/gen paraphrases
do not inflate the count). Also pinned in `REQUIRED_INSTALLER`
(14/16), `REQUIRED_STATE_WORDS` (nocar/14-day/16-day) and
`REQUIRED_SOURCE` (verified present). Decision-font: SB(16)/
SB(15) clean, SB(14)/SB(13) flagged (but see RC15-01).

## C15-02 — Bavarian drift: CLOSED

`Bavarian` count = 0 in all 13 checker source files and in
declared words; 16 declared words no longer claim it and the
render does not draw it. Remaining occurrences in design are
only the checker ban/self-test (`check_ui.py:368,379,1153,
2002,2006`) and phase15-ui.md's fix note. Probes: re-adding
`Bavarian client` to 16 declared words flagged; adding
`Bavarian` to source text flagged. (Historical mentions in
older docs/ are outside the declared/source guard scope and
make no on-screen claim.)

## C15-03 — hero day coverage: CLOSED

`HERO_LCI_STATES` now 5: `01-launcher-day`, `11-strobe-ready`,
`11-strobe-day`, `21-onboard-welcome-day`,
`25-onboard-done-day`. Declared words for all 5 carry
`2021 LCI lineart` + `pre-LCI`; stripping each in turn flagged
5/5 (both phrases). Renders viewed: 11-day caption
`2021 LCI lineart · your car is pre-LCI · likeness unverified`
(+ front/rear rail `2021 LCI art`); 21-day subtitle
`art: 2021 LCI lineart` + footer `2021 LCI lineart · your car
pre-LCI`; 25-day same pair. Declared matches drawn (21/25
honestly carry no likeness word, as drawn). Hero truth holds:
2021 LCI lineart, the maintainer's car pre-LCI, likeness unverified,
personal-use only; `HERO-LICENCE.md:100-112` Phase 15 addendum
anchors on 9.3.12-rc1, art out of slim/full/public export.
No screen calls the art the maintainer's exact/pre-LCI car.

## Bundle rail exact sizes/version: HOLDS

Checker runtime truth (read from dist manifests by
`bundle_truth.py`, not hard-coded): **9.3.12-rc1, slim
8,873,902 B (8.9 MB) / 120 entries, full 18,649,825 B
(18.6 MB) / 215 entries**, default 66.9 MB / 106 files —
matches integration canonical exactly. Rail source single
point (`render6.py:105-107` i_shell): `Bundle 9.3.12-rc1 /
slim 8.9 MB · 120 entries / full 18.6 MB · 215 entries`
(rounded MB on rail by design; exact bytes in GALLERY.md:8
and SCREEN-SPECS). Bundle-rail pixel check 11/11 (7 base +
nocar/error/firstopen/foreign). Day installer rails are not
in that pixel set; this auditor crop-hashed the bundle block
(x70..320, y545..675) on all 7 day installer renders: 6/7
identical, 18-day differs only in the top 6px (step-box edge)
with bundle glyphs identical below — day rail 7/7 correct,
consistent with 14/16-day viewed full-size. No stale 9.3.11
in current design sources/docs (only phase14-ui/phase15-ui
historical notes).

## Status-only / truth labels: HOLDS

All 5 installer renders viewed carry rail head
`STEPS · DISPLAY ONLY` and `Rows + steps: status only — not
clickable · only the buttons below act (CLI/manual)`; single
i_shell source (`render6.py:75,114`) covers 7 base + 11 state
renders by construction, declared on 7/7 installer + 11/11
installer states (counted). `Installer plan · concept wizard`,
NBT-AAD foreign/detection-only on rail, buttons name
CLI/manual equivalents, 16 Start locked with
`locked · manual SSH, no start button`, nocar `Checked only —
nothing changed`. Nothing claims a GUI/USB installer, verified
backup, or car proof. HU day renders viewed keep
`DISPLAY ONLY / not tappable` rails + footer legend, 11 gates
OFF truth (`Shipped 265 gates OFF`, `OFF — no interlock`).

## Residuals (new, Info only — no current render wrong)

### RC15-01 (Info) — decision-font regex is SB-only

`decision_font_issues()` SSH pattern matches only
`SB(13|14)`. Probes: line at SB(14)/SB(13) flagged, but at
`B(14)`/`XB(14)`/`MO(14)` neither decision-font nor the 14px
floor flags it, so a font-helper swap could drop the line
below the 15px decision floor silently. SB(12) escapes the
decision pattern but is caught by `font_floor_issues`. Current
line is SB(16) x3, so nothing drawn is wrong; the phase15-ui
claim "flags the line below 15px" is overbroad for helper
variants. Fix: widen pattern to `(?:XB|B|SB|MD|MO)\(1[0-4]\)`.

### RC15-02 (Info) — guard counts are not location-pinned

SSH source leg is a concatenated count >=3, not per-file/
per-screen: deleting the nocar copy and duplicating the line
anywhere else in the 13 source files (even a comment) still
passes, with declared words intact. Likewise hero day leg is
declared-words only: a future day-render change dropping the
caption while declared words remain would pass (source leg
counts generic caption helpers >=8, not day-specific). Current
renders/source locations verified correct above; this is
hardening, e.g. count per render6/render7 separately and/or
pin hero day via render_day inheritance. Same class C15-02
warned about, one level down.

### RC15-03 (Info) — 16-day day-tag behind Back focus ring

Viewed: `Day concept · switch trigger TBD · example values`
on 16-day is partly obscured by the focused Back button's
outer ring (leftmost focused button; 14-day tag is clear).
Pre-existing, already noted in phase15-ui.md, unchanged by
Phase 15; text still mostly legible and it is a concept tag,
not decision copy.

## Verdict

C15-01, C15-02, C15-03 all **closed** and independently
verified at 9.3.12-rc1; bundle rail exact
8,873,902/120 + 18,649,825/215, status-only and hero LCI
truth hold. Counts remaining: **High 0, Medium 0, Low 0,
Info 3** (RC15-01..03, all host-fixable checker/polish
hardening, none blocking, no render currently wrong).
Car-proven 0/11, native 0/15, overall 60-70%, unchanged.
Nothing installed, pushed, rebuilt or contacted by this
reaudit; installer-exe untouched.
