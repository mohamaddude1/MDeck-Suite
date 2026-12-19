# MDeck Phase 19 — Team 2 UI (unit truth)

2026-12-14, PC only, `design/` + this doc. Canonical
**9.3.15-rc1 unchanged** — no bundle bump/rebuild/relabel,
no exe, no push, no car. Slim 8,905,600 B / 120 entries
sha256 `c9140efb63ac1706d7db6930b0815c040c271b155df390ac0ea3ab619d90b71d`,
full 18,681,506 B / 215 entries sha256
`329a87c89d4e1da151a90c6577b2c42f6c938a4ffb55116eb2f020cb16bb15e4`
(re-measured after the work, exact). Car-proven **0/11**,
MDeck-native QNX **0/15**, overall **60–70%** — nothing
raised. Slim conditional/not clean, full personal-only,
both UNSIGNED; 273 Updates absent/reserved; NBT-AAD
foreign via NBTApps, detection-only; hero 2021 LCI
lineart, the maintainer's car pre-LCI, likeness UNVERIFIED,
personal-use/design-only, out of bundles/export. Before
copies: `design/rounds/p19-before/`.

## Gap found

Units were explicit where the design is most detailed
(04 cards read `104 °C` / `18.4 psi` / `4.2 bar`;
`BINDING-CONTRACTS.md` ChannelDefs are `°C`) but dropped
where a driver glances fastest: status rails on 01/04/10
read bare `104°`, the 02/08 centre card read
`104° / 96°` and a unit-less `Δ 0.3` / `Δ 3.6`, and the
02 loading/stale centre read `Δ --` with `-- / --` over
`Oil / coolant`. A bare degree sign does not say °C vs
°F, and a bare delta does not say psi vs kPa — the two
readings a twin-bank glance exists to compare.

## Change

- Every temperature now reads **°C** and every bank delta
  reads **psi**, including unknown states: rails
  `104°C` (01/04/10 + day/stale), centre
  `Δ 0.3 psi` / `Δ 3.6 psi` / `Δ -- psi`,
  `104°C / 96°C` (02/08 + states/day), loading sublabel
  `Oil / coolant °C`. Sources: `render2.py` (02/08),
  `render3.py` (01/10 rails), `render5.py` (04 rail),
  `render7.py` (02 loading/stale/day, 01 day, 04 stale);
  day variants inherit via palette swap / hand-built day.
  Measured before drawing: `Δ 0.3 psi` at XB(56) is
  ~220px in the 260px centre card (clear of spine and
  focus ring), `104°C / 96°C` ~170px at XB(30), rail
  `104°C` ~53px — no geometry, target, focus, contrast
  or bundle-rail change.
- Declared words (`layout.py`) carry the units where
  drawn (01/02/04/08/10 base; 01/02/04/08/10 day,
  02 loading/stale, 04 stale), including 04's
  psi/bar card units.
- Checker: new `unit_truth_issues` in `check_ui.py`,
  wired into `terminology_issues`, bans bare degree
  signs and unit-less `Δ` in render sources + declared
  words, and unit-less declared `delta`/temperature
  labels; 4 new self-tests (bare degree flagged, delta
  without psi flagged, declared temp/delta flagged,
  explicit °C/psi clean). A first-cut regex backtracked
  (`Oil 10` inside `Oil 104 °C`); digit-boundary
  lookaheads fix it, probed directly.
- `GALLERY.md` / `SCREEN-SPECS.md` regenerated via their
  generators (unit rule in the specs preamble, Phase 19
  notes); `DESIGN.md` / `BINDING-CONTRACTS.md` Phase 19
  notes appended. Historical phase clauses left as
  history.

## Re-render + screenshot review

Re-rendered base 01/02/04/08/10, states 02
loading/stale/day, 01 day, 04 stale, day 04/08/10, and
both contact sheets. Census vs before hashes: **15 PNGs
changed** (5 base + gallery sheet + 8 state/day + day
sheet), **51 byte-identical** — installer screens
untouched. Pixel diffs confined to the unit glyphs:
rails (1217,150)-(1232,169) on 01/04, centre card
(609,146)-(829,431) on 02, (609,146)-(829,445) on 08.

Screenshot-reviewed full-size: 01, 02, 04, 08, 10,
02-loading, 02-day, 08-day. `Δ … psi` fits the centre
card night and day with clearance from spine/ring,
`°C` legible on rails and centre at glance size, focus
rings/defaults and DISPLAY ONLY rails unchanged, hero
LCI captions unchanged, footers still controller-first
with warn `Tap?`.

## Checker (exact)

`PYTHONDONTWRITEBYTECODE=1 python3 design/src/check_ui.py`
→ exit 0:

> RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7,
> dims 26/26, contrast 36/36, focus 25/25, state focus
> 99/99 (+6 redirect, 20 N/A = 125), hero band PASS, day
> contrast 36/36, state dims 38/38, terminology/gallery
> PASS, hit-slop 18/18, parity 18/18, grid PASS,
> focus-pixel 50/50, primary-fill/rail 76/76, bundle-rail
> 11/11, font-floor PASS, self-test PASS)

Honest residuals unchanged: touch beyond x316..1124
UNVERIFIED (49/92 targets outside the proven row),
explain-only actions not controller-reachable (reason on
button), 02/08 paging Rotate-only, day switch trigger
TBD, contrast is palette-pair arithmetic not
glare/arm-length proof, DID scalings unverified (units
now labelled, values still example/mock), hero likeness
pending the maintainer. Nothing installed, pushed, rebuilt or
contacted; `framework/installer-exe/` untouched.
