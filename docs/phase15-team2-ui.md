# MDeck Phase 15 — Team 2 UI (build)

Date: 2026-12-14. PC only. Scope held: `design/` plus this
report only. `framework/installer-exe/` and
`framework/installable-routes` not read/touched; no
dist/version bump (coordinator integration relabels if the
bundle bumps); no car, no push, no authors contacted.
Canonical **9.3.11-rc1** (slim 8,871,416 B / 120 entries,
full 18,646,956 B / 215 entries); bundle rail stays 9.3.11
on every screen. Car-proven **0/11**, MDeck-native QNX
**0/15**, overall 60-70% — unchanged. Inputs:
`docs/constraints.md`, `docs/phase15-audit-C-ui.md`.
Before copies: `design/rounds/p15-before/`.
Detail: `design/phase15-ui.md`.

## Fixes

1. **C15-01 / CD14-01 (design half).** Canonical line at
   SB(16) warn (>=15px decision point) on 14 (footer box
   middle line), 16 (`Before you start` first bullet, other
   bullets 32px pitch in the same box), states/14-nocar (new
   warn box under never-guess), inherited by 14-day/16-day:
   "SSH must already be unlocked by your tooling — MDeck does
   not open SSH; no Enavevo route. Stop if not."
   Checker `ssh_unlock_issues()` four legs: declared 14/16;
   declared nocar + 14/16 day; source literal >=3 copies
   (render6 x2 + render7 x1 — declared-only or one deleted
   screen flags); banned implication (MDeck opens/unlocks
   SSH, Enavevo unlock/exploit/via/shortcut) in declared +
   sources. Also in REQUIRED_INSTALLER / REQUIRED_STATE_WORDS
   / REQUIRED_SOURCE; decision-font guard flags the line
   <15px. Negative self-tests: missing declared each of
   14/16/nocar/14-day/16-day, declared-only, source-only,
   banned implication, font 14/16.
2. **C15-02.** `Bavarian client` removed from 16 declared
   words (never drawn, still not drawn); `bavarian` banned in
   declared words + render sources with negative self-test,
   pinning source+declared both ways. Only checker ban/test
   mentions remain.
3. **C15-03.** Hero LCI checker coverage extended to day
   states 11/21/25 (`HERO_LCI_STATES` + declared words as
   drawn + `pre-LCI` required + negative self-test each).
   Renders unchanged; captions verified full-size. Hero
   truth held: 2021 LCI lineart, your car pre-LCI, likeness
   unverified, personal-use only.

Status-only labels, focus order, buttons, touch geometry and
bundle rail untouched. Re-rendered 14/16/nocar, 14-day,
16-day, gallery + day contact sheets; GALLERY.md /
SCREEN-SPECS.md regenerated (generators paraphrase the
precondition so the source-literal count stays exactly the
three drawn copies); DESIGN.md / BINDING-CONTRACTS.md Phase
15 notes appended. Pixel diffs vs before confined to changed
bands (14/day y581-652, 16/day y500-652, nocar y582-659).
Screenshot-reviewed full-size: 14, 16, nocar, 14-day,
16-day, 11-day, 21-day, 25-day, both contact sheets — line
readable and inside every box in night and day (782px at
SB16; tightest 16 bullet ends x1198, box to 1232).
Pre-existing nit left as-is: 16-day day-tag partly behind
Back focus ring (unchanged geometry).

Changed: `design/src/render6.py`, `render7.py`, `layout.py`,
`check_ui.py`, `gen_gallery.py`, `gen_screen_specs.py`;
PNGs 14/16/nocar/14-day/16-day + both contact sheets;
`design/GALLERY.md`, `SCREEN-SPECS.md`, `DESIGN.md`,
`BINDING-CONTRACTS.md`, new `design/phase15-ui.md`,
`design/rounds/p15-before/`.

## Checker (exact)

`PYTHONDONTWRITEBYTECODE=1 python3 design/src/check_ui.py`
→ exit 0:

> RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims
> 26/26, contrast 36/36, focus 25/25, state focus 99/99 (+6
> redirect, 20 N/A = 125), hero band PASS, day contrast 36/36,
> state dims 38/38, terminology/gallery PASS, hit-slop 18/18,
> parity 18/18, grid PASS, focus-pixel 50/50, primary-fill/rail
> 76/76, bundle-rail 11/11, font-floor PASS, self-test PASS)

Open, outside this scope: INSTALL.md half of CD14-01 (alters
bundle bytes — integration owns the bump/repin; never a
silent 9.3.11-rc1 rebuild).
