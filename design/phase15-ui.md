# MDeck Phase 15 — Team 2 UI (SSH precondition, drift pin, hero day)

PC only, `design/` only. Canonical **9.3.11-rc1** unchanged
(slim 8,871,416 B / 120 entries, full 18,646,956 B / 215
entries); no dist/version bump — bundle rail stays 9.3.11-rc1
until coordinator integration relabels. Car-proven 0/11,
MDeck-native QNX 0/15, overall 60-70% — nothing raised.
Before copies: `rounds/p15-before/`.

## C15-01 / CD14-01 (design half) — SSH precondition on screen

Canonical line, SB(16) warn (>=15px decision point), identical
on all three screens and inherited by 14/16 day palette swaps:

> SSH must already be unlocked by your tooling — MDeck does
> not open SSH; no Enavevo route. Stop if not.

- **14-installer-inventory** (+day): footer box middle line
  (sidecar first / precondition / dry-run), box unchanged.
- **16-installer-backup** (+day): `Before you start` first
  bullet (warn dot + warn text); existing three bullets follow
  at 32px pitch, SB(16), same box 480..656.
- **states/14-installer-nocar**: new warn box under the
  never-guess text, so the refusal names the precondition
  instead of only cable/IP troubleshooting.

Declared words carry the punctuation-free phrase on 14, 16,
nocar, 14-day, 16-day (`layout.py`). Checker guard
`ssh_unlock_issues()` is four-legged: (1) declared 14/16,
(2) declared nocar + 14/16 day, (3) source literal >=3 copies
(render6 x2 + render7 x1, one per drawn screen — deleting any
one, or faking it declared-only, flags), (4) banned
implication (`mdeck opens ssh`, `enavevo unlock`, `via
enavevo`, …) in declared words + sources. Also pinned in
`REQUIRED_INSTALLER` / `REQUIRED_STATE_WORDS` /
`REQUIRED_SOURCE`, and `decision_font_issues()` flags the line
below 15px. Negative self-tests: missing declared on each of
14/16/nocar/14-day/16-day, declared-only (source x2),
source-only, banned implication, font 14 flagged / 16 clean.

## C15-02 — declared/source drift pinned

`Bavarian client` deleted from 16 declared words (was never
drawn; not drawn now either — the SSH line is the fix, not a
tooling claim). `bavarian` is in the checker banned list for
declared words + render sources, with a negative self-test,
so decision-point copy cannot drift either way silently.
Remaining occurrences are only the checker ban/self-test.

## C15-03 — hero day checker coverage

`HERO_LCI_STATES` now includes `states/11-strobe-day`,
`states/21-onboard-welcome-day`, `states/25-onboard-done-day`;
declared day words carry what is drawn (11: full caption incl.
likeness unverified; 21/25: subtitle art_short + footer
caption, 2021 LCI lineart / your car pre-LCI). State caption
check requires both `2021 LCI lineart` and `pre-LCI`.
Negative self-test per day state. Renders unchanged (captions
were already drawn by palette-swap construction; verified
full-size). Hero truth unchanged: 2021 LCI lineart, the maintainer's car
pre-LCI, likeness unverified, personal-use only.

## Re-render + review

Re-rendered: 14, 16, nocar (+17-error by same function,
unchanged copy), 14-day, 16-day, gallery + day contact
sheets; `GALLERY.md` / `SCREEN-SPECS.md` regenerated with the
precondition named (paraphrase in generators, so the source
literal count stays exactly the three drawn copies).
Screenshot-reviewed full-size: 14, 16, nocar, 14-day, 16-day,
11-day, 21-day, 25-day, both contact sheets. Line fits every
box with margin (782px at SB16; tightest is the 16 bullet,
x416..1198 inside the 1232 box). Pixel diffs vs
`rounds/p15-before/` confined to the changed bands:
14/day (386,581)-(1172,652), 16/day (385,500)-(1200,652),
nocar (354,582)-(1235,659). Status-only labels, focus,
buttons and bundle rail untouched. Known pre-existing nit,
unchanged: 16-day day-tag text is partly behind the Back
focus ring (same geometry before this phase).

## Checker (exact)

`PYTHONDONTWRITEBYTECODE=1 python3 design/src/check_ui.py`
→ exit 0:

> RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims
> 26/26, contrast 36/36, focus 25/25, state focus 99/99 (+6
> redirect, 20 N/A = 125), hero band PASS, day contrast 36/36,
> state dims 38/38, terminology/gallery PASS, hit-slop 18/18,
> parity 18/18, grid PASS, focus-pixel 50/50, primary-fill/rail
> 76/76, bundle-rail 11/11, font-floor PASS, self-test PASS)

INSTALL.md half of CD14-01 is outside design scope (bundle
bytes; coordinator/integration owns it). Nothing installed,
pushed, or contacted; framework/installer-exe and
installable-routes untouched.
