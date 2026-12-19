# MDeck Phase 18 Fix2 — UI (C18-01/02/04/05)

2026-12-14, PC only, `design/` + this doc. Canonical
**9.3.14-rc1 unchanged** — no bundle bump/rebuild/relabel,
no exe, no push, no car. Slim 8,904,002 B / 120 entries
sha256 `5d165d0998ee9b49aa5dae23fa05d6e7eb4d35f607eafb37dbae07c69a9c50e0`,
full 18,679,909 B / 215 entries sha256
`e2e4127c2dea28b2692a636ed4cf8c5f5c05190f1b0c29debf08d1073f66ed06`
(re-measured after the work, exact; dist read-only).
Car-proven **0/11**, MDeck-native QNX **0/15**, overall
**60–70%** — nothing raised. Slim conditional/not clean,
full personal-only, both UNSIGNED; 273 Updates
absent/reserved; NBT-AAD foreign via NBTApps,
detection-only; hero 2021 LCI lineart, the maintainer's car pre-LCI,
likeness UNVERIFIED, personal-use, out of bundles/export.
Before copies: `design/rounds/p18fix2-before/`.

## C18-01 — explain-actions: drop the Press claim

Explain-only actions (11 Start, 13 Check now, 10-gate
chips/Arm/Reset, 23-busy Run first scan) are not
focusable, so Press could never reach them — yet 13's
footer claimed `Press explains` and 11/13-explains/
10-gate/23-busy claimed `Rotate/Press choose` with only
one focusable element. Chosen branch: drop the claim,
not remodel focus (focusable-explain would put the safe
default at the clamped end on 11/13 and diverge from the
framework input model). Footers now read
`Press home · Back home · Tap? explains` (23-busy:
`Press Later · Back step back · Tap? explains`); the
reason stays on the button itself (`park to enable`,
`future · explains, installs nothing`, `gateway busy —
try again when free`), so a controller-only reader loses
nothing. Checker guard: `footer_legend_issues` bans
`('Press','explains')` hint tuples and `Press explains`
in declared words, with negative self-tests.

## C18-02 — Prev/Next: drop the swipe footer

02/08 (and 02 loading/stale/day) advertised `Swipe? page`
but have no Prev/Next tap targets — centre card only, and
tap there is hold-peak/log, not paging. Chosen branch:
drop the swipe claim everywhere (footers, declared words,
screen-22 definition now `Footer Tap? = touch
UNVERIFIED.`, gallery/specs/DESIGN prose, historical
render2 03/04/07 hints + `Swipe for full list` body).
Paging truth is now stated as-is: `Rotate page · Press
hold peak/log event · Back home · Tap? hold peak/log
event` — Press verb added for the centre card (it was
missing). 08 body `tap to log` → `press to log`. Checker
guard bans `('Swipe',…)` hint tuples and `Swipe` in
declared words until Prev/Next targets exist; the footer
transform still demotes a future Swipe hint if they land.

## C18-04 — bundle_truth verifies sidecars/entries

`design/src/bundle_truth.py` no longer trusts the
manifest alone. For each selected zip it now verifies,
read-only: `.zip.sha256` sidecar exists, names this zip
and matches its actual sha256; zip entry set equals
manifest `files` + `bundle-manifest.json` +
`bundle-manifest.sha256` (no duplicates/extras/missing);
`bundle-manifest.sha256` hashes the manifest bytes;
every manifest file's size + sha256 matches the actual
entry bytes; every app file resolves into the manifest
set, is claimed by one app only, and sizes sum to the
declared app bytes. Truth gains `slim_sha256`,
`full_sha256`, `sidecars_verified`. Real dist verifies
clean (hashes above). Checker self-tests build a
synthetic slim/full pair in a temp dir: clean passes;
bad sidecar hash, missing sidecar, extra entry and
entry-hash mismatch all flag.

## C18-05 — focus inconsistencies (safe set)

- Single-focus footers name only real inputs: 06 drops
  `Rotate cancel` (rotate does not cancel; Press/Back/
  Tap? cancel), 12-busy drops `Rotate row`, plus the
  C18-01 screens above. 02/08 gain the missing Press verb.
- `DESIGN.md` touch table corrected to layout truth:
  defaults Gauges / ECU1 (Rescan last) / BDC / Back (09) /
  selected mode chip (never Arm) / Back (13, Check now
  never default), paging column replaces the swipe column.
- `BINDING-CONTRACTS.md` stale state→focus prose fixed in
  place: 01 default Gauges (not Boost), 10 gate default
  Back with chips/Arm/Reset disabled and ready default =
  mode chip (not Reset/Arm), 13 Check now explain-only in
  every state, default Back (not enabled/default in
  stale/error).
- `gen_screen_specs.py` input model, gates rule and
  per-screen preamble state the same truth; SCREEN-SPECS
  and GALLERY regenerated via their generators with a
  Fix2 note. Geometry, targets, focus orders/defaults,
  contrast and bundle rails untouched.

## Re-render + screenshot review

Re-rendered 02/06/08/11/13/22 base, 02 loading/stale/day,
10-gate, 12-busy, 13-explains, 23-busy states, day
variants 06/08/11/13/22, both contact sheets. Census vs
before hashes: **20 PNGs changed** (6 base + 7 state +
5 day + 2 sheets), everything else byte-identical —
installer screens untouched. (One render pass initially
landed base PNGs in `design/states/` via import-order
`OUT` redirection; moved to `design/`, census confirms
no stray files.)

Screenshot-reviewed full-size: 02, 06, 08, 11, 13, 22,
23-busy, 13-day. Footers read controller-first, no
Swipe/Press-explains claim anywhere viewed, `Tap?`
warn-demoted last, focus rings on the declared defaults
(centre card, Cancel, Back, Next, Later), no overlap
with right-hand truth text night or day, hero LCI
captions and DISPLAY ONLY rails unchanged.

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

New self-tests in that run: footer Swipe hint flagged,
Press-explains hint flagged, declared Swipe/Press-explains
flagged; bundle sidecar+entries verified clean, bad/
missing sidecar, extra entry, entry-hash mismatch flagged.

Honest residuals unchanged: touch beyond x316..1124
UNVERIFIED, 49/92 targets outside the proven row,
explain-only actions still not controller-reachable
(reason on button; focusable-explain remains a possible
future model change, deliberately not done here), 02/08
paging has no tap equivalent (Rotate only, now stated),
day switch trigger TBD, contrast is palette-pair
arithmetic not glare/arm-length proof, hero likeness
pending the maintainer. Nothing installed, pushed, rebuilt or
contacted; `framework/installer-exe/` untouched.
