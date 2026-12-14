# MDeck Phase 15 — Auditor C: UI / touch / installer copy (independent)

Date: 2026-12-14. PC only, read-only except this report. No car
contact, no push, no authors contacted, `framework/installer-exe/`
not read/touched. Canonical: **9.3.11-rc1** (per
`docs/phase14-integration.md`: slim 8,871,416 B / 120 entries,
full 18,646,956 B / 215 entries). Inputs: `docs/constraints.md`
(no-Enavevo / SSH-already-unlocked rule),
`docs/phase14-integration.md`, `docs/phase14-reaudit-CD.md`
(CD14-01), design screens/states/sources/checker.
Tiers unchanged, nothing raised: candidate 11/11, car-proven
renumbered set **0/11**, MDeck-native QNX **0/15**, overall
60-70%.

Viewed full-size by this auditor: 01-launcher, 05-settings,
11-strobe, 14-installer-inventory (night + day),
16-installer-backup, 20-installer-gate,
states/14-installer-nocar. Exact inventory counted directly:
25 base screens (01-25; HU/onboarding 1440x540, installer
14-20 1280x800), 38 state renders (25 day + 13 non-day),
installer = 7 base + 11 state files (7 day + nocar + error +
firstopen + foreign).

## Checker re-run (exact, this auditor)

`PYTHONDONTWRITEBYTECODE=1 python3 design/src/check_ui.py`
→ exit 0:

> RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims
> 26/26, contrast 36/36, focus 25/25, state focus 99/99 (+6
> redirect, 20 N/A = 125), hero band PASS, day contrast 36/36,
> state dims 38/38, terminology/gallery PASS, hit-slop 18/18,
> parity 18/18, grid PASS, focus-pixel 50/50, primary-fill/rail
> 76/76, bundle-rail 11/11, font-floor PASS, self-test PASS)

Supporting lines: 36 HU targets exactly 76px tall, 12
primaries exactly 88px, 03 grid 96x76/10px gaps thinnest;
proven key row x316..1124, **49/92 HU targets extend outside
it** (design zone x180..1140 inferred, touch beyond key row
UNVERIFIED); font floor >=14px, decision points >=15px;
contrast is palette-pair arithmetic, not legibility/glare
proof; day switch trigger TBD. All-pass coexists with
C15-01/02 below — that is the point of both findings.

## Findings

### C15-01 (Low, host-fixable; carries CD14-01) — SSH-already-unlocked assumption still not explicit on screens 14/16/nocar, and checker has no guard for it

`docs/constraints.md` is binding: "SSH-already-unlocked is an
explicit assumption wherever MDeck install steps use SSH/ENET
shell access… State this assumption in install docs and
installer UI copy; never imply MDeck opens SSH itself. If SSH
is not already unlocked, the correct behaviour is a clear
refusal with the assumption named, not a workaround." No
Enavevo shortcut exists in design (grep `enavevo` over
`design/src/*.py` + `design/*.md`: **0 hits**; likewise 0 hits
for `already unlocked` / `does not open SSH` / `L4`). But the
explicit line is still absent from every screen that draws
the SSH step, verified on the renders and in source:

- **14-installer-inventory** (night + day, viewed): row reads
  `ENET + temporary SSH inventory` / `List Plugins/ + every
  connector…` (`design/src/render6.py:154`); footer box:
  `Then PC dry-run. No GUI/USB installer; car copy is SSH,
  the maintainer-gated, parked.` Nothing says SSH must already be
  unlocked by the user's existing legitimate tooling, or that
  MDeck does not open SSH.
- **16-installer-backup** (viewed): `Before you start` bullet
  1 is `Parked, charger on. Sidecar verified. ENET in,
  temporary SSH.` (`render6.py:235`). Same gap, at the exact
  pre-write decision point.
- **states/14-installer-nocar** (viewed): `No SSH answer on
  ENET — check cable, HU on, IPs` and `ENET seated ·
  temporary SSH on · gateway IP noted` (`render7.py:434-437`).
  This is the refusal state constraints.md names, yet it
  troubleshoots cable/IPs without naming the unlocked
  assumption — a reader whose SSH was never unlocked is sent
  to check cabling, not told to stop.
- Day variants 14/16 inherit the same copy (`render_day.py`
  re-runs `render6.inst_inventory/inst_backup`), so the gap
  is 5 renders: 14, 14-day, 16, 16-day, nocar. Declared words
  agree with the renders here (`layout.py:168,170,184`:
  `temporary SSH inventory` / `temporary SSH` / `temporary SSH
  on`, no unlocked wording).
- **Checker guard: none.** `check_ui.py` SSH requirements are
  only `manual SSH` / `No SSH answer on ENET` / `chmod 755`
  class phrases (`REQUIRED_INSTALLER` 14/16,
  `REQUIRED_STATE_WORDS` nocar, `REQUIRED_SOURCE`,
  `CONCEPT_BUTTONS`); grep for `unlock|enavevo` in
  `check_ui.py`: 0 hits. Deleting any future explicit line
  would still pass ALL CHECKS.

Severity Low, not Medium, for the reaudit's reasons: nothing
implies MDeck opens SSH (copy consistently says manual SSH /
CLI / the maintainer-gated), no shortcut is promised or drawn, and the
assumption is stated in `docs/constraints.md` +
user-guide. It becomes Medium the moment a parked install
session is run off these screens / shipped INSTALL.md
without the line (INSTALL.md half of CD14-01 is outside this
auditor's design scope; reaudit-CD records it, and fixing it
alters bundle bytes → version bump + repin, never a silent
9.3.11-rc1 rebuild).

Fix direction (not done): one explicit line, >=15px
decision-point size, on all three screens, e.g.
`SSH must already be unlocked by your existing tooling —
MDeck does not open SSH. Not unlocked = stop.`
Placement that fits current geometry: 14 footer box second
line (replace/extend the the maintainer-gated line) or the ENET row
detail; 16 `Before you start` as its own bullet (box
480..656 has 3 bullets at 36px pitch — a 4th needs the box
grown or bullet 1 split, re-check row pitch); nocar under
`Never guess a car…` or in the `What to check` detail.
Re-render 14/16 base + day + nocar + contact sheets,
regenerate GALLERY/SCREEN-SPECS. Checker guard, all four
legs: (1) phrase in `REQUIRED_INSTALLER['14…']` and
`['16…']` declared words; (2) phrase in
`REQUIRED_STATE_WORDS['states/14-installer-nocar']`;
(3) literal in `REQUIRED_SOURCE` so declared-only drift
(C15-02) cannot fake it, plus day declared words for
14-day/16-day (currently generic day/bundle/status text
only, `layout.py` day-words loop); (4) banned-phrase leg for
implications MDeck opens SSH / Enavevo route, and negative
self-tests: line missing from each of 14/16/nocar flagged,
declared-only flagged, source-only flagged.

### C15-02 (Low, host-fixable) — declared-words drift on 16: "Bavarian client" declared, not drawn; checker passes

`layout.py:170` declares screen 16 words `…ENET in temporary
SSH Bavarian client…`, but the render (viewed full-size) and
source (`render6.py:235`) draw only `ENET in, temporary
SSH.` — `Bavarian` occurs nowhere else in design sources or
docs (grep, excluding rounds/emulator: the one layout line).
`REQUIRED_INSTALLER['16-installer-backup']` does not require
it, so ALL PASS coexists with declared words claiming copy
the screen does not show. Harmless in itself (it overstates
tooling specificity, not capability), but it is exactly the
failure mode that would let a C15-01 fix be "done" in
declared words while the PNG still lacks the line.
Fix direction: either draw it (still not a substitute for
the C15-01 unlocked line) or delete it from declared words;
and make the C15-01 guard source-literal + declared (leg 3
above) so decision-point copy cannot drift either way.
A general declared-vs-source token audit would catch the
class; at minimum pin every installer decision phrase both
ways.

### C15-03 (Info, host-fixable) — hero LCI checker coverage stops short of day variants 11/21/25

Hero truth itself holds (below). Coverage gap only:
`check_ui.py` `HERO_LCI_SCREENS` = 01/11/21/25 and
`HERO_LCI_STATES` = `states/01-launcher-day`,
`states/11-strobe-ready` — but hero art also renders in
`states/11-strobe-day`, `states/21-onboard-welcome-day`,
`states/25-onboard-done-day` (all three gitignored as
derivatives, all palette-swap re-runs of the captioned night
screens, so captions are drawn by construction). Their
declared day words are generic (`Day concept 10:43 switch
trigger TBD…`), so a future day-render path that dropped the
caption would pass. Fix direction: add the three day states
to `HERO_LCI_STATES` + declared words, with a negative
self-test. Info because no current render is wrong.

## Holds (verified, no finding)

- **Installer status-only / truth labels:** viewed 14 night,
  14 day, 16, 20, nocar — every installer screen carries
  rail head `STEPS · DISPLAY ONLY` and amber/brown line
  `Rows + steps: status only — not clickable · only the
  buttons below act (CLI/manual)` under the subtitle
  (`render6.py:75,114`, i_shell, so all 7 base + 11 state
  renders by construction; declared on all of them via
  `layout.py:404-409` append loops; checker `fix3_issues`
  enforces declared + source literals). Header `Installer
  plan · concept wizard`, bundle rail `Bundle 9.3.11-rc1 /
  slim 8.9 MB · 120 entries / full 18.6 MB · 215 entries`
  matches canonical, `NBT-AAD foreign / Detection only` on
  the rail, buttons name CLI/manual equivalents
  (`manual SSH inventory`, `CLI --dry-run next`,
  `locked · manual SSH, no start button`, `no GUI · note it
  yourself`); 20 refuses fail-closed (`Refused — nothing
  changed`, sidecar/train/foreign/diagbridge/personal-only).
  No screen claims a GUI/USB installer ships, a backup is
  verified, or car proof (18: `not car-proven`, 0/11).
- **Hero LCI / personal-use truth:** viewed 01 (eyebrow
  `ILLUSTRATION · 2021 LCI LINEART`, caption `2021 LCI
  lineart · your car is pre-LCI · likeness unverified`) and
  11 (same caption + front/rear rail `2021 LCI art`);
  declared words carry it on 01/11/21/25 + 01-day +
  11-ready; banned `YOUR CAR` phrasings absent.
  `design/HERO-LICENCE.md:100-112` anchors on 9.3.11-rc1:
  neither zip contains hero/PNGWing/lineart, 2021 LCI vs
  the maintainer's pre-LCI, likeness UNVERIFIED, no redistribution
  licence, personal-use only, out of slim/full/public
  export, full/personal inclusion not added (the maintainer decision).
  `design/.gitignore` + checker `derivative_issues` /
  `hero_bundle_issues` guard derivatives and bundle
  exclusion mechanically. Nothing calls the art the maintainer's exact
  or pre-LCI car.
- **HU status-only:** viewed 01/05/11 — footer legend plain
  `DISPLAY ONLY Tap…` text (no chips), status rails
  `DISPLAY ONLY / not tappable`, 05 AirPlay + NBT-AAD rows
  `STATUS ONLY — NOT TAPPABLE` / `detection only — NOT
  TAPPABLE` with no chevron, Cluster map `Concept only ·
  source unproven · not AA sender` / `Unknown`, `Motif:
  concept only · shipped art motif-free`, 11 gates-OFF truth
  (`Shipped 265 gates OFF — parked discipline is yours`,
  `OFF — no interlock`) beside the parked-only concept gate.
- **Touch/focus:** checker numbers above; hit-slop 18/18,
  parity 18/18 (controller is complete fallback), focus
  25/25 + state 99/99 (+6 redirect, 20 N/A = 125),
  primary-fill/rail 76/76, bundle-rail 11/11. Residuals
  unchanged and honestly labelled: 49/92 targets outside
  proven key row, touch beyond it UNVERIFIED, day trigger
  TBD, glare/arm-length legibility UNVERIFIED, 03 grid at
  its 96x76/10px floor.

## Verdict

Counts: **High 0, Medium 0, Low 2, Info 1** — all
host-fixable, none car-gated. C15-01 (CD14-01 design half)
is the one substantive item: add the explicit
SSH-already-unlocked line to 14/16/nocar (+day re-renders)
with a four-leg checker guard; C15-02 shows why the guard
must pin source + declared, not declared alone. Everything
else audited — installer status-only/truth labels, hero
LCI/personal-use, touch/focus/parity — holds at 9.3.11-rc1.
Car-proven 0/11, native 0/15, overall 60-70%, unchanged.
Nothing installed, pushed, rebuilt or contacted by this
audit; installer-exe untouched.
