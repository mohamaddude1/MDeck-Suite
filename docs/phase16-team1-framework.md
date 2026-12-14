# MDeck Phase 16 Team 1 — framework/installer

2026-12-14, PC only. Canonical stays **9.3.12-rc1** (1044
tests at Phase 15 integration); car-proven **0/11**,
MDeck-native QNX **0/15**, connector 273 absent — all
unchanged. No bundle rebuilt, no version bump (coordinator
integration does both), `framework/installer-exe/` untouched,
README/CHANGELOG/delivery-summary untouched. Scope: the
host-fixable residuals from `docs/phase15-reaudit-A-installer.md`
(RA15A-01/02/03) and `docs/phase15-reaudit-D-logic.md` (R-L2,
same pin parser as RA15A-02).

## RA15A-01 (Low) — nested-tag connector id — FIXED, bundle-affecting

`framework/installable-routes/installer.py`:
`_connector_ids_stripped` now also scans id elements whose
contents carry an inner tag, claiming from the tag-stripped
contents. Both readings claim: the concatenated text's
leading number (textContent/atoi, `26<b/>6` -> 266) and every
number in the tag-separated text nodes (`<b>266</b><b>136</b>`
-> 266 and 136), with the plain form's leading-`-` no-claim
preserved and the A15-01 leading-zero/sentinel conversion
shared. Forward-only cursor over open/close tags (no nested
content regex), so unclosed-id repeats stay linear; a
no-close-anywhere early return keeps the pre-existing
`<id `-repeat cost from growing.

- `<id>136</id><id><b>266</b></id>` -> `{136, 266}` (was `{136}`)
- `<id>136</id><id>26<b/>6</id>` -> contains 266 (was `{136}`;
  split chunks 26/6 also claim — fail-closed, a false holder
  is resolved by the manual Plugins inventory)
- Foreign holder scan end-to-end: an `Evil.manifest` claiming
  136 plain + 266 nested-tag now registers Evil as holder of
  266 in `_scan_plugins`, both audited shapes.
- Unchanged: plain `<id>260</id>`, `<id>abc260</id>` (no
  claim), nested negative/number-free contents (no claim).

**Bundle-affecting: YES.** `installer.py` is embedded in both
bundles; this rides the coordinator's version bump + rebuild
and must never reuse 9.3.12-rc1. Canonical dist bundles are
untouched; builder `verify()` against them now reports
exactly `['bundled installer.py != current installer.py
(stale bundle)']` (measured in the suite run below).

## RA15A-02 / R-L2 (Info/Low) — pin-slot parser rebind forms — FIXED, not bundle-affecting

`framework/signing/mdeck_sign.py` `_installer_pin_slots`:
exactly one plain top-level Assign per slot is still required,
and every other rebind form in module-executed scope (module
and class bodies, decorators/defaults/annotations,
comprehensions) now refuses with ValueError:

- walrus (`_x = (PINNED_PUBKEYS_HEX := ('aa',))`, incl. in
  `if` tests, comprehensions, function/lambda defaults);
- `exec`/`eval`/`globals`/`locals`/`vars`/`__builtins__` use,
  incl. `builtins.exec`, and `globals()['PINNED_PUBKEYS_HEX']
  = ...` (also caught as a subscript slot store);
- import bindings: `from x import y as PINNED_PUBKEYS_HEX`,
  `from x import PINNED_PUBKEYS_HEX`, `import x as
  REVOKED_KEY_IDS`, `import PINNED_PUBKEYS_HEX`, star import;
- `global` naming a slot anywhere (class-body global
  assignment and function global alike; reading a slot never
  needs the declaration);
- `for`/`with`/`except`/match-pattern targets, `def`/`class`
  names equal to a slot, type-alias names;
- attribute/subscript stores naming a slot
  (`m.PINNED_PUBKEYS_HEX = ...`, `d['REVOKED_KEY_IDS'] = ...`),
  `setattr`/`delattr` with a slot-name constant.
- Prior AB14-01 forms (AugAssign/AnnAssign/conditional/
  duplicate/`del`) still refuse; spaced hex still normalises.

Not refused, correctly: class-body, comprehension-target and
function-local bindings named like a slot (not module
rebinds), and function/lambda bodies (not executed at import;
their defaults/decorators are scanned). Real installer still
parses `((), frozenset())`.

Residual, stated in the docstring: a static parser cannot
cover all of Python (dynamic `getattr` aliasing of `exec` in a
crafted file remains possible). Defence-in-depth only — the
shipped installer is hash-pinned inside both bundles and
`validate_real_bundle` executes that same file. Source is
still parsed with `ast`, never executed.

**Bundle-affecting: NO** (signing tool only, no bundle bytes).

## RA15A-03 (Info) — nested-zip container fields — FIXED, not bundle-affecting

`framework/installable-routes/build_bundle.py`: the nested
audit is extracted to `_nested_zip_problems(name, data)`,
called by `verify()` for every `.zip` entry. Existing
per-entry checks kept (traversal/absolute/backslash/duplicate/
comment/extra/flags, world-writable mode with the disclosed
AirPlay-source 0666 exemption); archive-level A15-04 field
set added one level down:

- archive comment refused (reported alongside, not instead
  of, per-entry problems);
- EOCD at exact EOF (appended junk refused), comment-length
  agreement, multi-disk `disk`/`cd_disk`, entry counts
  `n_disk == n_total ==` central entries (zip64 EOCD fails
  this closed), central directory ending at the EOCD,
  prepended junk / no local header at offset 0;
- per-entry central fields: `volume`, `internal_attr` and
  external-attr low byte must be 0, and `create_system` must
  be in the shipped set **{0, 3}** — measured on canonical:
  image packs are 3, text packs and the AirPlay source
  archive are 0, everything else zero/exact, so requiring 3
  alone would have false-refused canonical packs. Any other
  system (probed 10) refuses. First- and second-entry
  mutations both caught.

Canonical nested packs (slim 18, full 33) audit clean under
the new helper, asserted in tests against both dist bundles.

**Bundle-affecting: NO** (builder `verify()` only; output
bytes unchanged).

## Tests

New regression tests (12):

- `framework/installable-routes/test_phase16_framework.py` —
  **9 tests**: audited RA15A-01 forms beside a parseable id,
  nested variants (namespaced/uppercase/hex/leading-zero/
  entity/comment), no-number no-claim, foreign holder scan;
  RA15A-03 clean create_system 0/3, canonical nested packs
  clean, archive comment + EOCD counts/disk + prepended/
  appended junk, central volume/internal/create_system/
  low-byte (first + second entry), comment beside
  traversal/duplicate.
- `framework/signing/test_phase16_signing.py` — **3 tests**
  (30 refuse forms + 8 allow forms as subTests, real installer
  slots parse).

Suites run (exact counts):

- Signing (`framework/signing/`, discover): **40 ran, OK**
  (37 prior + 3 new).
- Bundle/installer (Phase 15 reaudit's 179-test list +
  `test_phase16_framework`): **188 ran, 177 passed, 11
  failed**. All 11 are pre-integration tree state, none is a
  logic failure in these fixes:
  - 10 are `verify(...) == []` assertions whose only problem
    is `bundled installer.py != current installer.py (stale
    bundle)` — expected until the coordinator bumps +
    rebuilds (test_bundle ×2, phase11_fix1, phase12_fix1,
    phase12_fix2, phase12_framework, phase13_framework,
    phase14_fix2, phase14_framework, phase15_framework).
    This also proves the RA15A-03 nested audit adds no
    problem on either canonical bundle.
  - 1 is `test_input_pins_present_and_drift_refused`:
    `174 != 166` — a concurrent Phase 16 team added 8
    input pins (`assets/phase16/…`) during the run; the
    expectation update belongs to that team/integration.
- `py_compile` clean on all five touched/new Python files.

Concurrency note: other Phase 16 teams were editing the same
tree during this work (phase16 cal-image assets/pins appeared;
`installer.py`/`build_bundle.py` mtimes moved mid-suite, which
is also why the phase15 temp-build verify reported stale).
At doc time `build_bundle.verify()` on canonical raises
`TypeError: expected_file_attribution_full() got an
unexpected keyword argument 'phase16'` from that team's
in-progress attribution edit — not Team 1 code, left for
coordinator integration to reconcile. Team 1 markers
(RA15A-01/02/03) re-verified present and functional in the
current tree after those edits. `/tmp` was 100% full during
the run; suites ran with `TMPDIR` on workspace scratch,
cleaned up after.

## For coordinator integration

1. Bump version (never reuse 9.3.12-rc1), rebuild slim+full —
   RA15A-01's installer change is the bundle-affecting part;
   the 10 stale-bundle assertions should then pass.
2. Reconcile the concurrent phase16 attribution edit
   (`phase16` kwarg) and the input-pins count expectation
   (166 -> current) with the owning team.
3. RA15A-02/R-L2 and RA15A-03 need no bundle action.
