# MDeck Phase 19 Fix2-cycle — re-audit residuals (host-fixable)

2026-12-14, PC only. Second fix cycle after the Phase 19
re-audits (`docs/phase19-reaudit-AB.md`,
`docs/phase19-reaudit-CD.md`); not the earlier Phase 19
Fix2 UI doc. Canonical stays **9.3.16-rc1** (slim
conditional/not clean, 8,912,504 B, 120 entries, sha256
`a56887deeb56514f1d4043731324b1f7b21a1edc1b5d2891bc1f9c27a3c7914d`;
full personal-only, do not redistribute, 18,688,407 B,
215 entries, sha256
`e482d9fcace38805fc6c8b04ed19043b85282906614f74d6bb94b04d9e4cef11`;
both UNSIGNED, re-measured after this work). No bundle
bumped/rebuilt, no README test counts changed (integration
recounts; actual counts below), exe untouched
(`framework/installer-exe/` read/hash only, still the
superseded-embed 9.3.15-rc1 exe), nothing pushed, no car,
no authors contacted, no real signing key. Integration
owns the bump and must never reuse 9.3.16-rc1 for the
changed installer bytes below. Candidate 11/11,
car-proven **0/11**, MDeck-native QNX **0/15**, overall
60-70% — unchanged. NBT-AAD foreign via NBTApps,
detection-only. Connector 273 absent/reserved. Scope:
R19AB-01..04 + RCD19-01..05, all host-fixable Low/Info.

## R19AB-01 — export re-audit denylist — FIXED, no push

`~/workspace/mdeck-github-export/prepare.py`:
`docs/phase19-reaudit-AB.md` and
`docs/phase19-reaudit-CD.md` are in `EXCLUDED_DOCS`, and
new `EXCLUDED_DOC_PATTERNS = ("docs/phase19-reaudit-*.md",)`
is matched with `fnmatch.fnmatchcase` in `included()`, so
any later phase19 re-audit sibling (e.g. a reaudit-fix
doc) is excluded as a class, not only the two named
files. `EXPORT.md` generation lists the pattern.
Team/fix/integration docs remain included per pattern
(this doc included). The prepared export tree on disk
was not re-prepared and nothing was pushed; re-prepare +
full-tree re-audit remain integration/push-gated.

## R19AB-02 — holder forms — FIXED, bundle-affecting

`framework/installable-routes/installer.py`
`connector_ids` now also claims, beside a parseable
`<id>136</id>`: inner-tag plus whitespace combined
(`<connectorId><b>2</b> 66</connectorId>` and connector /
pluginAppConnector equivalents claim 266 via the
whitespace-stripped tag-stripped concatenation when that
text is digits/whitespace only), `data_connector_id="266"`
(plain and whitespace-split; the underscore form had no
word boundary before `connector`, so the `data[-_]`
prefix is matched explicitly), generic `id="266"` /
`id="2 66"` on any tag (fail-closed like every other
holder form; shipped payload manifests carry no `id=`
attribute, so the exact payload-connector check is
unaffected), and unclosed holder elements
(`<connector>266` after a parseable id, and with no
holder close anywhere, via a bounded-attribute opening
scan so unclosed repeats stay linear). No false claims:
shipped `<pluginAppConnector><type>Etch</type><id>264</id>`
shape still claims exactly `{264}`; negative and
comment-hidden forms claim nothing. Plan-level conflict
regression-tested (foreign generic `id="2 60"` blocks
MBoost).

## R19AB-03 — CLOCK$ + notice parity — FIXED, bundle-affecting

Nested-pack checker (shared installer/builder):
`CLOCK$` added to `_NESTED_RESERVED_NAMES`, so `CLOCK$`,
`clock$.txt` and `dir/CLOCK$` entries report problems in
both checkers identically (COM0/LPT0 already refused).

Notice parity, safe form: installer load required only
`Permission is hereby granted` + `Trademarks:`, so a
two-line minimal notice loaded while builder verify
flagged it. New shared `_folder_notice_problems()` in
`installer.py` requires the invariant lines every shipped
folder notice carries (re-measured slim 11 + full 19:
suite header, `Upstream:`, `Licence:`, full-licence-text
and preserve-with-copy lines, `Permission is hereby
granted, free of charge`, `THE SOFTWARE IS PROVIDED`,
and the full trademark sentence). Installer load refuses
a minimal/gutted notice with the missing lines named;
builder `verify()` delegates to the same helper, so both
fail alike. Per-folder exact wording stays builder-side;
synthetic rehearsal notices (non-real bundle name) still
need only be present/non-empty, and superseded rollback
loads stay exempt. The synthetic `make_bundle` fixture
notice now carries the invariant lines, as a
builder-written bundle does. A recomputed-manifest slim
with a minimal notice or a `CLOCK$` nested pack now
refuses installer load and builder verify alike.

## R19AB-04 — stale labels — FIXED

`framework/installable-routes/README.md` superseding list
now starts `9.3.15-rc1/9.3.14-rc1/...` (9.3.16 no longer
supersedes itself, 9.3.15 no longer omitted; no 9.3.8
exists in dist). `build_bundle.py` comment now reads
`installer.MIN_BUNDLE_VERSION (9,3,16,1)`. README
phase/test-count labels deliberately unchanged here
(integration recounts at bump/rebuild).

## RCD19-01 — legacy HTML / render.py — FIXED (guard + retire)

`design/src/render.py` is labelled HISTORICAL Phase-1 in
its docstring and raises `SystemExit` before any import
or write (`historical Phase-1 geometry, retired`), like
render2's guard but unconditional: it can no longer
overwrite current 01-04 finals. Its bare-degree string
is also corrected to degC. Legacy HTML
(`mdeck.html`, `01-launcher.html`, `02-boost.html`,
`03-fullscan.html`, `04-settings.html`) is labelled
HISTORICAL Phase-1 in place; `mdeck.html` reads
`Oil 104°C` with a controller-first footer (`Tap?` last,
touch UNVERIFIED); `02-boost.html` reads `104&deg;C`.
`design/DESIGN.md` no longer presents the HTML as a
layout/palette mirror for browser review: historical
Phase-1 only, Pillow render3-7 + layout.py authoritative.
New checker `legacy_mirror_issues()` scans the HTML +
render.py for historical label, render.py guard, bare
units and unqualified Tap; `check_ui.py` main reads all
six legacy files (a missing file fails, not silently
drops out) and terminology checks include them.
`gen_gallery.py` regenerated `GALLERY.md` +
`gallery-contact-sheet.png` (3800x2430, dims unchanged)
for the one wording change under RCD19-02.

## RCD19-02 — tap equivalence docs/checker — FIXED

Generator source first (`design/src/gen_screen_specs.py`,
regenerated `SCREEN-SPECS.md`, diff tap-qualification
only): opening line is controller proven / touch
UNVERIFIED (no touch first-class), input model reads
tap? equivalent, per-screen `Elements (tap? = Press if
touch works; touch UNVERIFIED):` headings (27), centre-
card tap? = Press actions, and tap?-to-log / Cell tap?
opens / tap?-direct / tap? on Arm/Start explains /
never one tap?/Press / tap? handler forms.
`design/BINDING-CONTRACTS.md`: centre-card Tap? = Press
if touch works; gates-fail-closed no longer says tap
explains (reason on the element, explain-only not
focusable, C18-01); no tap? handler for status rows.
`design/DESIGN.md` living top: Press = tap? equivalent,
tap? focus/activate forms. Checker
`tap_qualification_issues()` now scans all gallery prose
(not only table cells; allowances Tap demo/tap-demo, tap
targets/claims, tappable, Tap?) and the SCREEN-SPECS /
BINDING equivalence patterns (tap = Press, Tap and Press
are the same, tap equivalent, touch first-class,
(tap explains), tap opens/explains/handler, tap-to/
tap-direct, never one tap). DESIGN phase history below
its living top remains labelled historical and is not
an equivalence claim surface.

## RCD19-03 — checker escapes — FIXED

`unit_truth_issues()` normalises escape/entity spellings
before the bare-form bans: degree via unicode/x escape,
HTML degree entity, numeric/hex character references and
`chr(176)`; delta likewise (`chr(916)`). Declared-word
variants now flag: lower-case `oil 104`, `Oil: 104`,
`Delta 0.3` / `Delta:` forms. Explicit degC / delta psi
in any spelling stays clean. Self-tests use raw escape
strings so the bypass form itself is what is probed.
Known limit unchanged and still stated: the textual
native-gate audit can count gate needles in dead
Makefile/CMake variables; it labels itself textual, not
compiler proof.

## RCD19-04 — release_condition forged crash — FIXED

`framework/mdeck/workers.py` `release_condition`: the
flap-handback step suffix must be ASCII digits, length
at most 6, checked before `int()` — a 5000-digit step
(int-max-str-digits) and superscript/Arabic-Indic digit
steps (`isdigit()` true, `int()` rejects) now return
None like every other malformed evidence shape, instead
of raising ValueError. A forged non-string condition
also releases nothing instead of crashing on
`startswith`. Valid `flap-handback-step-1` with source
0x12 and a final flap reply still releases sendable.

## RCD19-05 — strobe absurd clock — FIXED

`framework/mdeck/f90logic.py` `StrobeGate`: one clock
contract everywhere. `_clock_in_domain()` applies
`0 <= now <= _CLOCK_MAX_S` (1e12 monotonic seconds, the
existing FLM `_now_ms` bound) at `start()`, `_step_gate()`
and `tick()`, not only in `_now_ms`. `start(gate, 10**400)`
and negative/inf clocks refuse idle; boundary 1e12
starts and ticks clean, 1e12+1 hands back; a running
strobe stepping/ticking to a huge clock hands back.
The Phase 13 huge-clock test was updated to the new
contract (start refuses 1e308; running step to 1e308
hands back with the FLM stop in the set; FLM timeout
clock-out-of-domain hand-back unchanged).

## Tests (exact, this run)

- New `framework/installable-routes/test_phase19_fix2cycle.py`:
  **7/7 OK** (prepare pattern + synthetic clean prepare
  with re-audit docs excluded and fix doc included,
  holder forms + no false claims, holder plan conflict,
  CLOCK$ checker parity, minimal-notice helper/shipped
  notices/recomputed minimal-notice + CLOCK$ load
  refusal, stale README/comment, canonical loads +
  verify stale-exact).
- New `framework/tests/test_phase19_fix2cycle.py`:
  **10/10 OK** (forged step forms release nothing without
  crash, valid step releases, non-string condition,
  huge/negative start refused, 1e12 boundary, huge
  step/tick hand-back, checker unit-escape/tap/legacy
  functions, render.py guard subprocess refuses with
  design PNG mtimes unchanged).
- Bundle suite (`framework/installable-routes/`
  `python3 -m unittest discover -p 'test_*.py'`):
  **Ran 243 tests, OK** (236 Phase 19 integration + 7
  new; README count not bumped here). Canonical
  `verify()` expectations updated to the exact
  stale-installer list in the bundle tests that asserted
  verify-clean; tmp-built-bundle verify-clean assertions
  unchanged. Canonical verify is stale by exactly one
  item in both variants: `bundled installer.py !=
  current installer.py (stale bundle)`.
- Framework CI (`framework/ci.sh`: compileall +
  invariants + native test/test-asan + discover):
  **CI OK, Ran 1030 tests, OK** (1020 + 10 new; README
  count not bumped here). Combined actual 1030 + 243 =
  1273 (README still states 1256 until integration).
- Design checker (`design/src/check_ui.py`): exit 0,
  exact RESULT: `ALL CHECKS PASS (HU touch 18/18,
  installer 7/7, dims 26/26, contrast 36/36, focus
  25/25, state focus 99/99 (+6 redirect, 20 N/A = 125),
  hero band PASS, day contrast 36/36, state dims 38/38,
  terminology/gallery PASS, hit-slop 18/18, parity
  18/18, grid PASS, focus-pixel 50/50, primary-fill/rail
  76/76, bundle-rail 11/11, font-floor PASS, self-test
  PASS)`. Self-test gained RCD19-01/02/03 negatives +
  clean cases (gallery non-table tap, spec/binding
  equivalence, legacy label/guard/units, escape/entity
  degree/delta, declared oil/Delta variants).
- Targeted cross-checks: framework
  `test_phase19_fix3 + test_phase19_team1 +
  test_phase19_team3 + test_f90logic` **136/136 OK**;
  signing `test_phase19*.py` **8/8 OK**.
- Export simulation against the current tree (no
  re-prepare): Phase 19 re-audit docs excluded by the
  pattern, this doc included, unexpected audit hits
  exactly none, canonical pins derived as 9.3.16 slim/full
  header values.
- Canonical slim/full size + sha256 re-measured
  unchanged (header above); exe sha256 unchanged
  `789e4a6756e29a58863a135e181571b50d9e87f546e1fd916c2bdc733caecd5d`.

## Files changed

- `~/workspace/mdeck-github-export/prepare.py`
  (R19AB-01 pattern; export tree untouched, no push).
- `framework/installable-routes/installer.py`
  (R19AB-02 holder, R19AB-03 CLOCK$ + notice helper),
  `build_bundle.py` (notice helper delegation +
  R19AB-04 comment), `README.md` (R19AB-04 list only,
  counts untouched).
- `framework/mdeck/workers.py` (RCD19-04),
  `framework/mdeck/f90logic.py` (RCD19-05).
- Design: `src/render.py` (guard/label/degC),
  `src/mdeck.html` + `src/0*.html` (historical labels,
  units/Tap?), `DESIGN.md` (mirror claim retired, living
  tap? lines), `src/gen_screen_specs.py` +
  regenerated `SCREEN-SPECS.md`, `BINDING-CONTRACTS.md`,
  `src/gen_gallery.py` + regenerated `GALLERY.md` /
  contact sheet, `src/check_ui.py` (unit normalisation,
  tap doc/gallery scan, legacy scan, self-tests).
- Tests: two new `test_phase19_fix2cycle.py` files;
  canonical-verify stale-exact expectation updates in
  bundle tests; `test_phase10_fix.py` fixture notice
  invariant lines; Phase 13 huge-clock test updated to
  the RCD19-05 contract.
- This doc. No bundle, version, dist, exe, CHANGELOG,
  signing or native change.

## Remaining gated (unchanged)

Integration: bump + rebuild slim/full (never reuse
9.3.16-rc1), recount suites/README (actual 243 bundle /
1030 ci / 1273 combined), export re-prepare + full-tree
re-audit before any push decision (re-audit docs now
pattern-excluded), then exe scope (superseded 9.3.15
embed + A18A-01/02/03 + RB19-03; do not hand the exe to
anyone). Slim conditional floor (Medium), full
personal-only High x2 redistribution-only, signing
ceremony/counter/seed, D19-10 abandon exit design call,
parked install session, tune vendor, AirPlay GPL in/out,
hero likeness/inclusion, QNX SDP route. Car-proven 0/11,
native QNX 0/15, overall 60-70% unchanged.
