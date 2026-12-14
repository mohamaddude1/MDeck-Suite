# MDeck Phase 16 Team 3 — native/UI build

2026-12-14, PC only. Canonical unchanged **9.3.12-rc1**
slim/full UNSIGNED, car-proven **0/11**, MDeck-native QNX
**0/15**, overall 60-70% — nothing here raises a tier. No
bundles rebuilt, no version bump, README/CHANGELOG/
delivery-summary untouched, no car contact, no push.
Inputs: `docs/phase15-reaudit-D-logic.md` (R-M1, R-L1, R-L3),
`docs/phase15-reaudit-C-ui.md` (RC15-01..03), plus the maintainer's
addendum: every CMake/Makefile QNX gate verified against
the CalgonDD / iDriveDeck / OwlDrive clones in `repos/`,
with the gate table below citing upstream file/line or
labelling the gate **MDeck-added safety**. Auditors: repo
paths below are relative to `repos/`; CalgonDD =
`Custom-ID6-Apps/`, OwlDrive = `dds-owldrive-mg1/`.

Note: `/tmp` was 100% full on this box during the run
(other teams' probes, as in the Phase 15 re-audit), so
test scratch used a workspace `TMPDIR`, removed afterwards.

## R-M1 — CMake mirror of Makefile M6 (fixed)

`framework/native/CMakeLists.txt` no longer builds the stub
under `MDECK_QNX=ON` on qcc presence alone. It now mirrors
the Makefile's two honest modes:

- `-DMDECK_QNX=ON` **refuses** (parity `make qnx`): the
  qnx-check gates run first (qcc found, `qcc -V` licence
  exit, bounded 4.4.2 token, pair present, pair sha256 =
  pinned W20204I), then
  `REFUSED: no real QNX payload build exists yet …`.
- `-DMDECK_QNX_STUB=ON` is the stub link-shape compile
  (parity `make qnx-stub`): same gates, configure-time
  `WARNING` banner before the gates plus a post-build echo
  of the exact Makefile banner (`QNX STUB link-shape only:
  plugin_stub.c, NOT a payload, do not stage or install;
  MDeck-native QNX remains 0/15, …`), runtime-soname
  absence notes, pair linked with `-lm -lsocket`,
  `--allow-shlib-undefined`, soname.
- Compiler is chosen before `project()` (the old file set
  `CMAKE_C_COMPILER` after it); toggling modes needs a
  fresh build directory. `-DMDECK_QCC=<path>` overrides
  PATH lookup; `NBTEVO_FRAMEWORKS_DIR`/`NBTEVO_RUNTIME_DIR`
  default to `<source>/frameworks|runtime`, relative paths
  resolve against the source dir (Makefile parity).
- Post-link nm gate (`framework/native/cmake/nm_gate.cmake`,
  host `nm` / stub `arm-unknown-nto-qnx6.5.0eabi-nm`):
  no undefined `mdeck_`/`mw_`, sole export `pluginAppInfo`;
  missing nm is a loud `WARNING … SKIPPED`, never silent.
  Host CMake build exercises it and passes.

Fake-qcc probes (tests below): qcc reporting
`8.0.0 evaluation` / `14.4.20` / `4.4.20` / `4.4.2.1` +
dummy pair refuse at the version gate in both modes, exact
`4.4.2` + dummy pair refuses at the pair hash, stub mode
prints the banner before refusing, and no
`libMDeckCodes.so` is produced in any refused configure.
The stub *success* path remains unexercised: it needs the
real licensed qcc and the real pinned pair (the sha256
cannot be fabricated), exactly as `make qnx-stub`.

## R-L1 — bounded qcc version token everywhere (fixed)

Substring `"4.4.2" in out` / `grep -q "4\.4\.2"` replaced
in all three places with one rule — 4.4.2 not flanked by a
digit or dot-digit, so `14.4.20`, `4.4.20`, `14.4.2`,
`4.4.2.1`, `1.4.4.2` refuse while
`gcc_ntoarmv7le 4.4.2` and `4.4.2,gcc_ntoarmv7le` pass:

- porter: `porter_readiness.QCC_442_RE` /
  `_qcc_reports_442()` (`(?<![0-9.])4\.4\.2(?![0-9]|\.[0-9])`),
  used by `host_probe`.
- Makefile `qnx-check`: same regex via `python3 -c`
  (python3 was already a qnx-check dependency for hashing).
- CMake: consumed-flank equivalent
  `(^|[^0-9.])4\.4\.2($|[^0-9.]|\.[0-9]|\.$)` (CMake regex
  has no lookahead/behind).

Evidence `qcc_version` was already exact-equality. No other
substring version check remains in framework/design code.

## R-L3 — textual audit needles (fixed)

`framework/mdeck/native_readiness.py`:

- `_strip_c_comments(strip_literals=True)` for
  declared/defined/harness-used: `"mw_fake(int);"` no
  longer declares `mw_fake`. `_harness_kinds` keeps
  literals (kind names live in `strcmp` strings).
- `_strip_hash_comments` (Makefile + CMake): trailing
  comments stripped quote-aware, so
  `FOO=bar # -V4.4.2,…` is not a gate; quoted `#` kept.
- Gate needles: Makefile 15 → **22** (added qnx refusal
  target+text, qnx-stub target+banner, bounded-token regex,
  both pinned pair hashes); new `cmake_gates` **13**
  (stub option, qcc/licence/bounded refusals, pair
  presence + `file(SHA256` + both hashes, payload refusal,
  banner, C variant, nm-gate script). Checklist item is
  now "Makefile/CMake QNX flag/refusal/nm gates present";
  counts unchanged **4 pass / 0 gap / 5 blocked**, workers
  61/61/61 + 1,358 vectors, logic 25 declared / 24
  exercised + 1 edge-only, 2,839 vectors.
  `test_phase12_improvement` gate-count assertion updated
  15 → 22 (+13 CMake).

## UI re-audit Info residuals (all fixed, host-side)

- **RC15-01** `decision_font_issues`: all patterns widened
  from SB-only to `(?:XB|B|SB|MD|MO)\(1[0-4]\)`; B/XB/MO(14)
  and MD(10) SSH-line variants now flag, B(15) clean.
- **RC15-02** location pins: `check_ui.py` main now passes
  per-file `source_texts`; SSH line must be a `txt()` string
  argument inside `render6.inst_inventory`,
  `render6.inst_backup`, `render7.installer_states`
  (AST-checked, so a comment/unused-string copy anywhere —
  including inside the function — does not count), and
  `render_day.py` must still map 14/16-day to those
  functions. Hero day captions pinned likewise:
  `render7.launcher_day` eyebrow+caption,
  `render_states11.strobe_ready` → `strobe_art`,
  `render3.strobe_art`/`strobe`, `render6.ob_welcome`/
  `ob_done` art_short+footer_caption, plus the render_day
  11/21/25 inheritance mapping. Deleting the nocar copy and
  duplicating it in a comment, or dropping the ob_done
  caption helpers, now flags (self-test cases).
- **RC15-03** installer day tag moved y666 → **y660**
  (`render_day._installer_tag`), clear of the content card
  (ends y656) and the focused-button outer ring (starts
  y681); `installer_day_tag_issues` pins y to 658..663.
  Installer day renders 14–20 and `day-contact-sheet.png`
  regenerated; 16-day viewed full-size: tag legible above
  the focused Back ring, SSH line intact, bundle rail
  9.3.12-rc1 / slim 8.9 MB 120 / full 18.6 MB 215.

## Gate table — upstream basis or MDeck-added safety

Basis classes: **Upstream** = same gate/flag in a clone;
**Adapted** = upstream pattern with MDeck names/strictness;
**MDeck-added safety** = no upstream gate; never present
these as upstream behaviour. In particular, **no upstream
build script parses `qcc -V` output, hashes the framework
pair at build time, or has a stub/refusal mode** — those
three are ours, using upstream-published variant strings
and profile hashes.

| Gate (where) | Basis | Upstream citation / label |
|---|---|---|
| qcc presence refusal (Makefile/CMake/porter) | Adapted | CalgonDD `source/tools/build_native.py:18-20` (which + "licensed SDP 6.5"); OwlDrive `tools/build.sh:132` (combined not-found/licensed). CMake `MDECK_QCC` override: MDeck-added. |
| `qcc -V` licence-exit refusal | Upstream (OwlDrive only) | OwlDrive `tools/build.sh:132`. CalgonDD/iDriveDeck have no such check; CalgonDD mtools retries compiles because "the QNX licence check sometimes fails once" (`source/native/mtools/build_mtools.sh:23`) — our single `-V` check can false-refuse on that flake; labelled, not hidden. |
| Bounded 4.4.2 token parse of `qcc -V` output | **MDeck-added safety** | No clone parses `-V` output. Basis for the version itself: variant `-V4.4.2,gcc_ntoarmv7le[_gpp]` CalgonDD `source/native/build.sh:21-22`, iDriveDeck `source/native/build.sh:21-22`, OwlDrive `tools/build.sh:20,35-36`; SDP 8.0 evaluation ≠ 6.5 entitlement iDriveDeck `source/docs/BUILD.md:31-34`. Upstream relies on qcc rejecting an absent variant at compile time. |
| Framework pair presence (`test -f` both) | Upstream | CalgonDD `source/native/build.sh:9-11`, iDriveDeck `source/native/build.sh:9-11`, CalgonDD `source/tools/build_native.py:21-25`. OwlDrive only copies silently (`tools/build.sh:30`) and fails at link. Fullscreen requires the env vars set (iDriveDeck `source/fullscreen/native/build.sh:4-5`). |
| Pair dir env/default `NBTEVO_FRAMEWORKS_DIR` | Upstream | CalgonDD `source/native/build.sh:7`, iDriveDeck `source/native/build.sh:7`; docs CalgonDD `source/docs/BUILD.md:83`, iDriveDeck `source/docs/BUILD.md:49`. CMake relative-path resolution: MDeck-added. |
| Pair sha256 = pinned W20204I at build time | **MDeck-added safety** (hashes upstream) | Hashes: iDriveDeck `source/docs/installer-profiles.json:75-82` (V20153I and W20204I identical), `source/docs/COMPATIBILITY.md:14` (V20153I) and `:139` (W20204I "Both frameworks match V20153I", exact-hash alias). Upstream use is installer car qualification: iDriveDeck `CHANGELOG.md:41` ("qualifies firmware variants by two matching framework hashes"), `:64` (adds W20204I), CalgonDD `source/profiles.go:4-6`. No clone build script hashes before linking. |
| Pair never bundled/redistributed | Upstream (docs) | CalgonDD `source/docs/BUILD.md:83` ("Do not redistribute them"); iDriveDeck `source/docs/BUILD.md:35-36,44-49` (copy from own HU, keep private). |
| `make qnx` / `MDECK_QNX=ON` payload refusal | **MDeck-added safety** | No upstream refusal/stub mode; clones build real C++ plugins (e.g. CalgonDD `source/native/build.sh:44-46`, iDriveDeck `source/native/build.sh:50-52`, OwlDrive `tools/build.sh:81-86`). Refusal exists because MDeck has no RHMI plugin/DescFiles/workers yet (0/15). |
| `qnx-stub` / `MDECK_QNX_STUB` banner, do-not-stage | **MDeck-added safety** | Analogous labelling only: OwlDrive emulator-only plugins "never staged or shipped" (`tools/build.sh:65-66`). |
| Stub plugin ABI (`plugin_stub.c`) | **MDeck-added stub, not upstream ABI** | Upstream `pluginAppInfo` is a `PluginAppInfo` struct object: CalgonDD `source/native/src/mboost.cpp:783`, OwlDrive `src/libHealthOwl.cpp:197`, built `-Isdk` against reconstructed `bmw_list.h` (iDriveDeck `source/native/sdk/bmw_list.h:1-5`; `-Isdk` CalgonDD `source/native/build.sh:44`, iDriveDeck `source/native/build.sh:50`, OwlDrive `tools/build.sh:81`). Our stub exports a same-named C function returning NULL, includes no SDK header. Symbol-name shape only. |
| DescFiles/manifest+XML beside plugin | Upstream requirement, absent in stub | iDriveDeck fullscreen `source/fullscreen/native/build.sh:34`, `build-companions.sh:36` copy `.manifest`/`.xml`; CalgonDD mtools `build_mtools.sh:32`. Stub has none — part of why it must not stage. |
| Runtime sonames libm.so.2/libsocket.so.3/libstdc++.so.6 symlink-if-present | Upstream (Makefile) | CalgonDD `source/native/build.sh:14-18`, iDriveDeck `source/native/build.sh:14-18`, CalgonDD `source/tools/build_native.py:39-41` (copy), iDriveDeck fullscreen `build.sh:11-17` (adds libscreen). Absence **note** is MDeck-added (upstream is silent); CMake is note-only with no symlink/`-L` runtime dir — divergence, stub links `-lm -lsocket` via qcc sysroot. |
| libscreen.so.1 link input | Upstream, not gated here | OwlDrive `tools/build.sh:111-118` (HU dump, link input only, missing = refuse for fsrender); iDriveDeck fullscreen `build.sh:11,61-64`. MDeck stub neither links nor checks it; future full-screen renderer only. |
| `QNX_HOST/TARGET/CONFIGURATION` defaults | Upstream (Makefile) | CalgonDD `source/native/build.sh:4-6`, iDriveDeck `source/native/build.sh:4-6`, OwlDrive `tools/build.sh:16-18`. CMake does not set them (porter env) — divergence. |
| C compile variant/flags `-V4.4.2,gcc_ntoarmv7le -Wc,-std=c99 -include stddef.h -mno-unaligned-access` | Upstream | iDriveDeck `source/native/build.sh:21` exact; CalgonDD `source/native/build.sh:21` same minus stddef/unaligned. OwlDrive uses `-std=gnu99` (`tools/build.sh:35`), CalgonDD mtools gnu99 (`build_mtools.sh:24`) — we follow CalgonDD/iDriveDeck c99. |
| C++ real-plugin line (comment only, not compiled) | Upstream-derived | `-V4.4.2,gcc_ntoarmv7le_gpp -lang-c++ -Wc,-std=gnu++98 -fno-exceptions -fPIC -shared -Isdk`: CalgonDD `source/native/build.sh:22,44-46`, iDriveDeck `source/native/build.sh:22,50-52` (adds `-D_QNX_SOURCE -mno-unaligned-access`), OwlDrive `tools/build.sh:36,81-86`, iDriveDeck fullscreen `build.sh:29-33`. |
| `-Wall -Wextra -Werror` | Upstream (CalgonDD/iDriveDeck) | CalgonDD `source/native/build.sh:21-22`, iDriveDeck `source/native/build.sh:21-22`. OwlDrive CC/CXX have no `-Werror` (`tools/build.sh:35-36`) — stricter than OwlDrive. |
| `-O2 -fPIC -shared`, pair on link line, `-lm -lsocket` | Upstream | CalgonDD `source/native/build.sh:44-46`, iDriveDeck `source/native/build.sh:54-56`, OwlDrive `tools/build.sh:83-86`. (Some upstream plugins omit `-lm`/`-lsocket`; stub links both.) |
| `-fvisibility=hidden` (+ inlines in real-plugin comment) | Adapted (OwlDrive only) | OwlDrive `tools/build.sh:37-38` ("only pluginAppInfo is marked default"). CalgonDD/iDriveDeck plugin lines do not use it. |
| `-Wl,--exclude-libs,ALL` | Adapted (OwlDrive only) | OwlDrive `tools/build.sh:83`. |
| `-Wl,--allow-shlib-undefined`, `-Wl,-soname,lib<Name>.so` | Upstream | CalgonDD `source/native/build.sh:46`, iDriveDeck `source/native/build.sh:52`, OwlDrive `tools/build.sh:83`. |
| PIC `libgcc.a` static link | Upstream (OwlDrive), **not mirrored** | OwlDrive `tools/build.sh:32-33,85`; undefined `__aeabi` count is printed, not gated (`tools/build.sh:91-93`). MDeck stub does not link it and the nm gate does not check `__aeabi` — known divergence/gap for a real payload. |
| `MSTROBE_GATES=1` compiled in | **MDeck decision, opposite upstream default** | CalgonDD `source/native/build.sh:97-99`: default 0, no Park/speed checks. MDeck deliberately builds gates in; never present as upstream default. |
| nm undefined project-symbol gate | Adapted | iDriveDeck `source/native/build.sh:111-119` (`bd_` prefix, arm nm, exit 1). Ours: `mdeck_`/`mw_` prefix, Makefile + CMake script. CalgonDD/OwlDrive have no such gate. |
| Sole-export `pluginAppInfo` enforcement | **MDeck-added safety** (stricter) | Basis: OwlDrive `tools/build.sh:37` comment and export list **printed** not gated (`tools/build.sh:92-93`); OwlDrive `src/hsfz_core.h:14`. Enforcing exactly-one-export is ours. |
| CMake nm-missing WARNING/skip; fresh-build-dir; option split | **MDeck-added safety** | No CMake build exists in the clones' native dirs checked; Makefile assumes nm present. |
| Host stub build, vectors, ASan/UBSan | **MDeck-added** | Upstream host tests exist but prove no car behaviour: CalgonDD `source/docs/BUILD.md:22`, iDriveDeck `source/docs/BUILD.md:3,6`. Our host/nm/ASan results are host parity only. |
| `ntoarm-gcc -dumpversion/-dumpmachine` print | Upstream, not mirrored | CalgonDD `source/native/build.sh:19-20`, iDriveDeck `source/native/build.sh:19-20` (print only, not a gate). |
| Porter host-probe/evidence qcc+pair gates | **MDeck-added safety** | Uses upstream variant/profile pins above; no clone has a porter evidence gate. |
| Audit gate needles / comment+string stripping | **MDeck-added** | Textual audit only, labelled as such; not a compiler proof. |

Divergences kept explicit: CMake runtime-soname symlink
and QNX env defaults not mirrored; PIC libgcc/`__aeabi`
not gated; licence-flake retry not mirrored; stub is C
with a function symbol, upstream plugins are C++ struct
objects with SDK headers + DescFiles. None of these is
presented as upstream, and none moves native past 0/15.

## Tests (exact, this run)

- New `framework/tests/test_phase16_team3.py`: **13/13 OK**
  (bounded token, Makefile fake-qcc qnx-check x6 probes,
  CMake fake-qcc configure x10 probes incl. banner/refusal
  parity and no `.so` produced, nm-gate script pass/refuse,
  audit string/trailing-comment/needles).
- `framework/release/test_porter_readiness.py`: **10/10 OK**
  (9 + bounded-token host-probe variants).
- `tests.test_phase12_improvement` + `tests.test_phase15_team1`:
  **38/38 OK**.
- `tests.test_phase5_native` + `test_phase6_native` +
  `test_phase13_flm01_native`: **20/20 OK** (includes host
  CMake configure/build/ctest with the nm gate).
- `make -C framework/native test`: vectors 2,839 +
  workers 1,358 lines; `test-asan`: OK.
- `design/src/check_ui.py`: exit 0, **ALL CHECKS PASS**
  (HU touch 18/18, installer 7/7, dims 26/26, contrast
  36/36, focus 25/25, state focus 99/99 (+6 redirect,
  20 N/A = 125), hero band PASS, day contrast 36/36,
  state dims 38/38, terminology/gallery PASS, hit-slop
  18/18, parity 18/18, grid PASS, focus-pixel 50/50,
  primary-fill/rail 76/76, bundle-rail 11/11, font-floor
  PASS, self-test PASS; 11 new RC15 self-test cases pass).
- Full framework suite not re-run by this team (other
  Phase 16 teams editing concurrently; integration owns
  the recount from the stated 1044).

## Files changed

- `framework/native/CMakeLists.txt` (rewritten mirror),
  `framework/native/cmake/nm_gate.cmake` (new),
  `framework/native/Makefile` (bounded parse + provenance
  comments), `framework/native/src/plugin_stub.c`
  (ABI-honesty comment).
- `framework/release/release_core/porter_readiness.py`,
  `framework/release/test_porter_readiness.py`.
- `framework/mdeck/native_readiness.py`,
  `framework/tests/test_phase12_improvement.py` (count),
  `framework/tests/test_phase16_team3.py` (new).
- `design/src/check_ui.py`, `design/src/render_day.py`,
  regenerated `design/states/14..20-installer-*-day.png`
  + `design/states/day-contact-sheet.png`.
- This doc. No bundle, version, README, CHANGELOG or
  delivery-summary change.

## Remaining gated (unchanged)

Native QNX 0/15: licensed SDP 6.5 + real pair + RHMI C++
plugin/SDK/DescFiles + worker mains + HSFZ/lease +
parked-car proof. Stub success compile (Makefile and
CMake) unexercised without qcc/pair. Car-proven 0/11.
