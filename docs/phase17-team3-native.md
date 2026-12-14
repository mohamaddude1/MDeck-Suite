# MDeck Phase 17 Team 3 — native gates provenance + UI/logic

2026-12-14, PC only. Canonical unchanged **9.3.13-rc1**
slim/full UNSIGNED, car-proven **0/11**, MDeck-native QNX
**0/15**, overall 60-70% — nothing here raises a tier. No
bundle rebuilt, no version bump, `installer-exe/` and the
bundle builder/dist untouched, no car contact, no push.
Inputs: `docs/phase16-team3-native.md`,
`docs/phase16-integration.md`,
`docs/phase16-reaudit-C-ui.md` (RC16-01/02),
`docs/phase16-reaudit-D-logic.md` (D16-02/03/04; D16-01
pin-parser mutation is signing scope, not Team 3 — left
for its owner, not touched here). FLM01 map stays
car-proven symmetric (DRL CH1+CH10, low CH2+CH3+CH9, high
CH5+CH7, cornering CH6, side CH4, CH8/CH11/CH12 nothing,
NO front-indicator channel, mirror repeaters only);
NBT-AAD stays foreign via NBTApps, detection-only.

## Gate provenance — re-verification + Phase 17 deltas

The Phase 16 gate table (30 data rows) was re-checked
against the clones for every gate this phase touched;
basis labels stand. In particular the three headline
**MDeck-added safety** gates remain ours, not upstream:
bounded-token `qcc -V` parse, build-time pair sha256,
stub/refusal modes. D16-03 citation corrections accepted
and recorded here (Phase 16 doc left as history): table is
30 rows not 31; CMake regex in code is
`(^|[^0-9.])4\.4\.2($|[^0-9.]|\.[^0-9]|\.$)` (prose
misquote would accept 4.4.2.1, code does not); OwlDrive
"never staged or shipped" is `tools/build.sh:65` only;
OwlDrive SDK include is `-I"$SDK"` (`tools/build.sh:81`,
SDK synced from prerelease `sdk/*.h` at :29); DescFiles
copy basis is iDriveDeck fullscreen/companions + CalgonDD
mtools, the three main plugin builds copy no
`.manifest`/`.xml`; adjacent upstream pair hashing exists
(fullscreen check-frameworks print, capture/audit tools)
but none compares a pinned pair before linking.

New/changed gates this phase, each upstream-cited or
labelled MDeck-added:

| Gate (where) | Basis | Citation / label |
|---|---|---|
| Porter `qcc -V` licence-exit (D16-02) | Upstream (OwlDrive only) | OwlDrive `tools/build.sh:132`; porter now matches Makefile/CMake: nonzero exit = unlicensed, not ready even if 4.4.2 printed. Go version probe likewise requires exit 0 (**MDeck-added** strictness, no upstream porter). |
| `QNX_HOST/usr/bin` qcc/nm lookup (Makefile `QCC`/`QNX_NM`, CMake `HINTS`, porter `_find_qcc`) | Upstream pattern | All three clones prepend it to PATH: CalgonDD/iDriveDeck `native/build.sh:12`, OwlDrive `tools/build.sh:19`. Lookup-without-PATH-mutation is MDeck plumbing; PATH still wins, `QCC=`/`-DMDECK_QCC` override. |
| CMake `NBTEVO_FRAMEWORKS_DIR`/`NBTEVO_RUNTIME_DIR` env fallback | Upstream names/defaults | CalgonDD/iDriveDeck `native/build.sh:7-8` (`${VAR:-$PWD/...}`). CMake `-D` still wins; relative resolution against source dir remains **MDeck-added** divergence (Makefile/upstream: cwd/`$PWD`). |
| CMake stub no porter-dir rpath (`SKIP_BUILD_RPATH`) | Adapted | Makefile/upstream pass full pair paths, no rpath (CalgonDD `native/build.sh:44-46`, OwlDrive `tools/build.sh:83-86`); CMake `-L/-l`+rpath shape was the divergence, now suppressed. Verified host build: no RPATH/RUNPATH. Stub still do-not-stage. |
| `MSTROBE_GATES` consumer `#error` on `=0` | **MDeck decision, opposite upstream default** | CalgonDD `native/build.sh:97-99`: default 0, "no checks"; `=1` restores Park/speed checks. MDeck logic (`mw_strobe_step`/`mw_strobe_sessions`) always gates; the macro now refuses a gates-off compile instead of being dead. Defined `=1` on host Makefile/CMake too, so the guard is exercised, vectors unchanged. Shipped 265 still gates OFF upstream — screen 11 says so. |
| Makefile nm-absent named refusal (host `nm-gate` + `qnx-stub`) | **MDeck-added safety** | iDriveDeck nm gate `native/build.sh:111-119` assumes nm; CMake already warned loudly. Makefile no longer fails as misleading `exports []`. |
| Audit needles 24 Makefile + 17 CMake (was 22+13) | **MDeck-added** | Textual audit only (`native_readiness.py`), labelled as such; new needles pin the five gates above so they cannot silently regress. Counts in `test_phase12_improvement`/`test_phase16_team3` updated. |

Still divergences, explicit: PIC `libgcc.a`/`__aeabi` not
gated (OwlDrive `tools/build.sh:32-33,85,91-93` prints,
not gates); licence-flake retry not mirrored (CalgonDD
mtools `build_mtools.sh:23`); CMake runtime-soname
symlink/QNX env defaults not mirrored (note-only);
OwlDrive variant env-overridable (`tools/build.sh:20`),
MDeck hardcodes like CalgonDD/iDriveDeck; stub is a C
function symbol, not the upstream C++ `PluginAppInfo`
struct ABI; no DescFiles. None presented as upstream,
none moves native past 0/15. Stub success compile with
real licensed qcc + real pinned pair remains unexercised.

## UI residuals closed (host-side, no render change)

- **RC16-01** historical relabel: `superseded_version_issues`
  now exempts a dated phase-history line that says so
  (Phase NN INTEGRATION/note/fix + relabel/historical/at
  the time); current-truth lines still ban every non-truth
  token. GALLERY/SCREEN-SPECS Phase 14/15 notes restored
  to what those phases shipped — 9.3.11-rc1
  (8,871,416/18,646,956 B) and 9.3.12-rc1
  (8,873,902/18,649,825 B) — marked historical/relabelled
  since, current truth in the Phase 16 note/bundle-truth
  lines. Before copies `design/rounds/p17-before/`.
- **RC16-02** guard hardening: `decision_font_issues` is
  whitespace/newline tolerant (split font, space before
  comma flag) and a bare variable font after the SSH /
  DISPLAY ONLY decision strings flags as unverifiable;
  location pins walk live AST nodes only, so
  `if False: txt(SSH_LINE)` / dead `hero_art.art_short()`
  no longer satisfy SSH/hero pins. 8 new checker self-test
  cases (incl. RC16-01 exempt vs current-stale).
- Screenshot review: `design/11-strobe.png` and
  `design/states/16-installer-backup-day.png` viewed
  full-size — no render changed this phase; 11 keeps
  gates-OFF/no-interlock + 2021 LCI caption, 16-day keeps
  SSH line, day tag clear of card/focus ring, rail
  9.3.13-rc1 slim 8.9 MB 120 / full 18.7 MB 215,
  NBT-AAD detection-only.

## Writeops/logic

No writeops logic changed; `simulate_all()` 48 checks OK,
all features still not car-proven. Native vectors
unchanged: logic 2,839 lines, workers 1,358 lines,
ASan/UBSan OK. FLM/no-front-indicator and NBT-AAD
detect-only invariants asserted in the new test file.

## Tests (exact, this run)

- New `framework/tests/test_phase17_team3.py`: **8/8 OK**
  (porter licence-exit + lookalike + QNX_HOST lookup,
  Makefile qcc-via-QNX_HOST-only + nm-absent refusal,
  CMake env frameworks dir, MSTROBE_GATES=0 compile
  refusal / =1 OK, FLM + NBT-AAD invariants).
- Scoped suite: phase17 + phase16-team3 + porter +
  phase12-improvement + phase13-FLM01 + phase5/6 native:
  **71 ran, OK**.
- `make -C framework/native test`: vectors 2,839 +
  workers 1,358; `test-asan`: OK. Host CMake build +
  ctest 2/2, nm gate OK, no rpath/runpath.
- `design/src/check_ui.py`: exit 0, **ALL CHECKS PASS**
  (same counts as Phase 16; self-test incl. 8 new
  RC16 cases).
- Full ci/bundle suites not re-run by this team (other
  Phase 17 teams editing concurrently; integration owns
  the recount from 1074 — this team adds 8 ci-discovered
  tests, no bundle change).

## Files changed

- `framework/native/Makefile`, `CMakeLists.txt`,
  `src/mdeck_workers.c`, `README.md` (strobe row).
- `framework/release/release_core/porter_readiness.py`,
  `framework/release/test_porter_readiness.py` (fake rc).
- `framework/mdeck/native_readiness.py` (needles),
  `framework/tests/test_phase17_team3.py` (new),
  `test_phase12_improvement.py`/`test_phase16_team3.py`
  (gate counts 24/17).
- `design/src/check_ui.py`, `design/GALLERY.md`,
  `design/SCREEN-SPECS.md`, `design/rounds/p17-before/`.
- This doc. No bundle, version, README, CHANGELOG,
  installer-exe or dist change.

## Remaining gated (unchanged)

Native QNX 0/15: licensed SDP 6.5 + real pair + RHMI C++
plugin/SDK/DescFiles + worker mains + HSFZ/lease +
parked-car proof. D16-01 (signing pin-parser mutation)
open for its owner. Car-proven 0/11.
