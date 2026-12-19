# MDeck Phase 18 FIX1 — installer/framework host fixes

2026-12-14, PC only. Canonical stays **9.3.14-rc1** (slim
conditional/not clean, 8,904,002 B, 120 entries, sha256
`5d165d0998ee9b49aa5dae23fa05d6e7eb4d35f607eafb37dbae07c69a9c50e0`;
full personal-only, do not redistribute, 18,679,909 B, 215
entries, sha256
`e2e4127c2dea28b2692a636ed4cf8c5f5c05190f1b0c29debf08d1073f66ed06`;
both UNSIGNED, re-measured after this work). No bundle
bumped/rebuilt — integration owns the bump and must never
reuse 9.3.14-rc1 for the changed installer/licence bytes
below. `framework/installer-exe/` untouched, no push, no
car, no authors. Candidate 11/11, car-proven **0/11**,
MDeck-native QNX **0/15**, overall 60–70% — unchanged.
NBT-AAD foreign via NBTApps, detection-only. FLM01 map
unchanged (no front-indicator channel, mirror repeaters).
Scope: audit A host-fixable A18A-05/06/07, audit D
D18-04/D18-05, audit B Info licence field. The audit A/B
reports were not in the tree at fix time; findings were
taken from the coordinator handoff labels and re-probed
against the code before fixing.

## A18A-05 — holder connectorId forms — FIXED, bundle-affecting

`framework/installable-routes/installer.py` `connector_ids`:
`<connectorId>266</connectorId>` beside a parseable `<id>`
claimed nothing (probed: `{260}` only), as did
`connectorID`/`connector_id` spellings, namespaced,
hex/`+266`, inner-tag (`<connectorId><b>266</b>…`),
whitespace-split (`2 66`), `connectorId="266"` attributes
on any tag, and `<connectorId value="266"/>`. All now
claim 266: the element is scanned exactly like `<id>`
(including the RA15A-01 inner-tag/whitespace scan), and a
`connectorId=`/`connector_id=` attribute is a claim on any
tag (unlike bare `id=`, the attribute name itself names
the connector). Negative/non-numeric forms still claim
nothing; shipped manifests gain no false claims (bundle
suite load checks pass).

## A18A-06 — resource (allocation) estimate — FIXED, bundle-affecting

Free-space estimates were logical sizes, so a
many-small-files tree understated by orders of magnitude
(10,000 one-byte files = 10 kB logical, ~40 MB at one
4 KiB block each, far past the 1 MiB margin):

- `_tree_bytes` is allocation-aware: regular files round
  up to `ALLOC_BLOCK_BYTES` (4096, minimum one block;
  hardlinks per link, sparse at logical size as before),
  plus one block per dir/symlink/special entry.
- `_cross_device_bytes` counts a top-level symlink at one
  block cross-device (was skipped as "~nothing");
  same-device renames still count 0.
- Install preflight counts the payload at
  `payload_alloc_bytes` (per-file block rounding + one
  block per app folder) on both filesystems;
  `total_bytes` stays the logical figure in the diff.
  Refusal text names the allocation estimate and the
  logical total. Rollback quarantine/restore needs inherit
  the allocation-aware tree estimate.
- Residual, stated: a destination cluster larger than
  4 KiB (e.g. 64 KiB exFAT) can still exceed the estimate;
  failure direction stays safe (journal kept, partial
  destination removed, rollback/retry).

## A18A-07 — journal estimate — FIXED, bundle-affecting

`_journal_estimate_bytes` undercounted two ways, both
probed: (1) entry paths were measured with `len(rel)`, but
`_write_journal` serialises with `ensure_ascii`, so a
100-char non-ASCII name is ~600 JSON bytes, not 100 — a
unicode-named many-entry tree understated several-fold;
(2) the verified rewrite writes the new journal to a
`.tmp` beside the existing one before `os.replace`, so
peak is two journals, not one. The estimate is now the
JSON-escaped peak: `2 × (4096 fixed + added/replaced
folder names + per-entry escaped rel/value + syntax)`,
and preflight passes the added folder list. Regression
test asserts estimate ≥ 2× actual serialised journal for
ASCII, `é`-named, emoji-named and empty hash maps.

## D18-04 — CMake nm refuse parity — FIXED

`framework/native/CMakeLists.txt`: missing nm was a
`WARNING "nm gate SKIPPED … NOT verified"` and the build
succeeded (host and `-DMDECK_QNX_STUB=ON` alike), while
the Makefile refuses — the "parity" comment was false for
the missing-nm case. CMake now `FATAL_ERROR`s at configure
time: `REFUSED: nm not found (<nm|arm-unknown-nto-
qnx6.5.0eabi-nm> for this mode) -- sole-export
pluginAppInfo / undefined mdeck_*/mw_* gate cannot run,
not a silent pass (Makefile nm-gate parity); …`.
`native_readiness.CMAKE_GATES` gains the nm-absent needle
(17 → 18 gates; Makefile 24, all present), so the audit
catches a regression to the skip. Live-verified: configure
with nm hidden from `find_program` refuses rc 1 with the
exact text; normal host CMake build + ctest 2/2, nm gate
OK. Stub success with licensed qcc + real pair remains
unexercised; native stays 0/15. (Team 3's Phase 18 doc
labelled the CMake nm-missing skip a divergence; this fix
supersedes that line.)

## D18-05 — needle header provenance — VERIFIED already fixed

Team 3 already corrected the `native_readiness.py` header
above `MAKEFILE_GATES` (mixed provenance, MDeck-added
gates named, never upstream). Verified present and pinned
by regression test so the false "each was cited from an
upstream build script" claim cannot return. No code
change needed here.

## Audit B Info — licence field — FIXED, bundle-affecting

`licenses-airplay/playfair-LICENSE.md` licence field was
the vague `playfair licence as reproduced in file` — the
placeholder shape B11-6 was meant to eliminate. The file
is the GPL-3.0 text, so the field now reads
`GPL-3.0 (playfair LICENSE.md text)` in
`build_bundle.LICENCE_BY_BUNDLE_FILE` and the installer
`NON_APP_LICENCE` pin (mirrored). The 9.3.14 era label is
accepted on load/verify (`PLAYFAIR_LICENCE_ERA`) so
canonical and rollback bundles stay loadable until
integration rebuilds; any other label still refuses.
Canonical verify is therefore stale by exactly one item
in both variants: `bundled installer.py != current
installer.py (stale bundle)` — the exact expectation now
pinned across the bundle tests that previously asserted
verify-clean.

## A18A-01/02/03 — exe mediums — GATED, exe-separate, NOT fixed here

The three Medium findings in audit A are in the
installer-exe scope and are **not** fixed by this phase:
`framework/installer-exe/` was not touched, per the
coordinator split. They remain open gated exe work,
alongside the carried RB17-01 exe notice-surface Medium:
the exe still embeds a superseded bundle (9.3.13-era,
per Phase 17/18 team docs), has no conditional/not-clean
surface and no Go licence text, and must **not be handed
to anyone**. Closing A18A-01/02/03 requires the separate
exe scope to rebuild against the post-integration bundle
(never reuse 9.3.14-rc1 or the embedded superseded
bytes), surface the slim conditional/not-clean truth and
licence texts in the exe itself, and re-audit the exe
against audit A before any distribution decision. No
host-side change in this doc closes or mitigates them,
and nothing here should be read as exe readiness.

## Tests (exact, this run)

- New `framework/installable-routes/test_phase18_fix1.py`:
  **5/5 OK** (connectorId element/attribute/inner-tag/
  whitespace forms + no false claims, allocation tree +
  cross-device symlink, payload allocation need exact/
  one-byte-under refusal with nothing written, journal
  escaped-peak ≥ 2× actual for ASCII/unicode/emoji/empty,
  playfair field + canonical stale-exact + full load).
- New `framework/tests/test_phase18_fix1.py`: **2/2 OK**
  (D18-04 refusal text/needle/gate counts 24+18 all
  present, D18-05 header pinned).
- Gate-count expectations updated 17 → 18 CMake gates in
  `test_phase12_improvement.py`, `test_phase16_team3.py`,
  `test_phase18_team3.py`; canonical verify expectations
  updated to the exact stale-installer list in the bundle
  tests that asserted verify-clean; Phase 17 Fix1
  free-space repro updated to the allocation need.
- Scoped framework: phase18-fix1 + phase18-team3 +
  phase16-team3 + phase12-improvement **43/43 OK**.
- CMake live: nm-hidden configure refuses rc 1 (exact
  text above); normal build + ctest **2/2**.
- Full `framework/ci.sh`: **945 tests, CI OK**
  (invariants OK, native vectors 2,843 + workers 1,411,
  ASan OK).
- Bundle suite (`framework/installable-routes/` discover):
  **229 ran, 228 pass, 1 error** — the error is
  `test_rb17_02_exe_truth_on_canonical_surfaces`
  (`FileNotFoundError: framework/installer-exe/
  MDeck-Installer-9.3.13-rc1.exe`), i.e. the exe binary is
  absent from the tree at run time (exe scope, untouched
  by this phase; integration/exe scope owns restoring or
  updating that expectation). Every non-exe bundle test
  passes, including the exact stale-installer verify
  expectations.

## Files changed

- `framework/installable-routes/installer.py` (A18A-05
  holder forms, A18A-06/07 estimates, playfair pin + era
  acceptance, header note).
- `framework/installable-routes/build_bundle.py`
  (playfair licence field + era acceptance in verify).
- `framework/native/CMakeLists.txt` (D18-04 refusal),
  `framework/mdeck/native_readiness.py` (CMake nm-absent
  needle; D18-05 header was Team 3's).
- Tests: new `test_phase18_fix1.py` in both suites;
  expectation updates listed above.
- This doc. No bundle, version, dist, exe, design or
  export change; canonical hashes re-verified unchanged.

## Remaining gated (unchanged)

A18A-01/02/03 + RB17-01 exe scope (above); native QNX
0/15; slim conditional floor; signing the maintainer decisions;
parked install session; tune vendor; AirPlay GPL;
extras/launcher; hero likeness; export push. Car-proven
0/11. Integration: bump + rebuild bundles (never reuse
9.3.14-rc1), recount ci + bundle, then exe scope.
