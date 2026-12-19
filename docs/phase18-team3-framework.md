# MDeck Phase 18 Team 3 — framework/native

2026-12-14, PC only. Canonical unchanged **9.3.14-rc1** slim
(conditional/not clean, default 260–270, 8,904,002 B, 120
entries, sha256
`5d165d0998ee9b49aa5dae23fa05d6e7eb4d35f607eafb37dbae07c69a9c50e0`)
+ full (personal-only, do not redistribute, 18,679,909 B, 215
entries, sha256
`e2e4127c2dea28b2692a636ed4cf8c5f5c05190f1b0c29debf08d1073f66ed06`),
both **UNSIGNED**; candidate 11/11, car-proven **0/11**,
MDeck-native QNX **0/15**, overall 60–70% — nothing here raises
a tier. No bundle rebuilt/bumped, `installer-exe/` untouched
(RB17-01 still open there, embedded 9.3.13 superseded, do not
hand to anyone), no push, no car, no authors, no purchases, no
real signing key. NBT-AAD foreign via NBTApps, detection-only.
Hero/PNGWing personal-use/design-only, out of bundles/export.
FLM01 map car-proven symmetric (DRL CH1+CH10, low CH2+CH3+CH9,
high CH5+CH7, cornering CH6, side CH4, CH8/CH11/CH12 nothing,
NO front-indicator channel, mirror repeaters only).

## 1. Native QNX gates provenance — re-verified vs clones

Every headline citation in the Phase 16 gate table (30 rows,
`docs/phase16-team3-native.md`) + Phase 17 deltas
(`docs/phase17-team3-native.md`) was re-checked line-by-line
against the pinned clones (CalgonDD `e1c34a2`, iDriveDeck
`9c947a5`, OwlDrive `13c2ecd`) and is now pinned mechanically
by `framework/tests/test_phase18_team3.py` (citation test reads
the exact cited lines and asserts the claimed tokens; a clone
update that moves a line fails the test instead of silently
rotting the table). Basis labels stand:

- **Upstream**: pair presence + env names/defaults
  (CalgonDD/iDriveDeck `source/native/build.sh:7-11`), runtime
  sonames (`:14-18`), `QNX_HOST/TARGET/CONFIGURATION` (`:4-6`;
  OwlDrive `tools/build.sh:16-18`), C/C++ variants
  (`build.sh:21-22` both; OwlDrive gnu99/gnu++98
  `tools/build.sh:35-36`, no `-Werror`), worker/plugin link
  shape (`build.sh:32,44-46` CalgonDD; `:27,50-52` iDriveDeck;
  OwlDrive `tools/build.sh:81-86`), `-static fileops.c`
  (CalgonDD `:122`, iDriveDeck `:47`), `qcc -V` licence-exit
  (**OwlDrive only**, `tools/build.sh:132`), DescFile copy
  (iDriveDeck fullscreen `build.sh:34`, CalgonDD mtools
  `build_mtools.sh:32` — main plugin builds copy none).
- **Adapted**: qcc presence refusal (CalgonDD
  `source/tools/build_native.py:18-20`), visibility-hidden +
  `--exclude-libs,ALL` (OwlDrive only, `tools/build.sh:37-38,83`),
  nm undefined-symbol gate (iDriveDeck `build.sh:111-119` `bd_`
  → `mdeck_`/`mw_`), `QNX_HOST/usr/bin` lookup (upstream PATH
  prepend `build.sh:12` / OwlDrive `:19`; lookup-without-PATH-
  mutation is MDeck plumbing).
- **MDeck-added safety, never upstream**: bounded-token
  `qcc -V` 4.4.2 parse (no clone parses `-V` output; SDP 8.0
  evaluation ≠ 6.5, iDriveDeck `source/docs/BUILD.md:31-34`),
  build-time pair sha256 (pins upstream, iDriveDeck
  `source/docs/installer-profiles.json:75-82` W20204I=V20153I;
  upstream hashing is installer car qualification, e.g.
  CalgonDD `source/profiles.go:4-6`, never pre-link),
  stub/refusal modes + banner, sole-export enforcement
  (OwlDrive `tools/build.sh:90-93` prints exports/`__aeabi`,
  does not gate), porter evidence gate, audit needles
  (Makefile 24 + CMake 17, textual only).
- **Opposite upstream**: `MSTROBE_GATES=1` compiled in, `=0`
  compile `#error` (CalgonDD `build.sh:97-99` default 0, no
  checks; shipped 265 still gates OFF).
- **Divergences explicit, none presented as upstream**: PIC
  `libgcc.a`/`__aeabi` not linked/gated (OwlDrive
  `tools/build.sh:32-33,85,91-93`), licence-flake retry not
  mirrored (CalgonDD mtools `build_mtools.sh:23`), CMake
  runtime-soname symlink + QNX env defaults not mirrored
  (note-only; CMake relative paths resolve vs source dir,
  Makefile/upstream vs cwd), OwlDrive variant env-overridable
  (`tools/build.sh:20`) vs hardcoded, stub C function symbol
  ≠ upstream C++ `PluginAppInfo` struct ABI (CalgonDD
  `source/native/src/mboost.cpp:783`, OwlDrive
  `src/libHealthOwl.cpp:197`, `-Isdk` vs `bmw_list.h:1-5`),
  no DescFiles in stub, CMake nm-missing WARNING/skip.

Stale-claim fixes this phase (host docs/code comments only,
no shipped-bundle bytes):

- `framework/QNX-PORT.md` §6.2 still said `make qnx` was the
  "QNX scaffold build" — wrong since Phase 15 D-M6. Now exact:
  `make qnx` / `-DMDECK_QNX=ON` **refuse** after qnx-check;
  `make qnx-stub` / `-DMDECK_QNX_STUB=ON` is the banner-labelled
  link-shape stub, NOT a payload, do not stage/install.
- `framework/QNX-PORT.md` §2 "adopt both" (aeabi + export
  print) corrected: sole-export enforced (MDeck-added),
  `__aeabi`/PIC libgcc **not** gated/linked. New §7 Phase 18
  addendum summarises provenance + divergences.
- `framework/mdeck/native_readiness.py` gate comment claimed
  every needle was upstream-cited — corrected to mixed
  provenance with the three MDeck-added headline gates named.

Live behaviour re-verified: `make -C framework/native qnx`
and `qnx-stub` both refuse here (rc 2, `REFUSED: qcc not
found … PATH and QNX_HOST=/opt/qnx650/host/linux/x86/usr/bin
checked; nothing QNX-compiled`); host `make test` vectors
logic 2,843 + workers 1,411, `test-asan` OK; host CMake build
+ ctest 2/2, nm gate OK (`exports=pluginAppInfo`, no undefined
`mdeck_*`/`mw_*`). Stub **success** compile with real licensed
qcc + real pinned pair remains unexercised. Native stays 0/15:
licensed SDP 6.5 + real pair + RHMI C++ plugin/SDK/DescFiles +
worker mains + HSFZ/lease + parked-car proof.

## 2. Slim source-generated narrowing — floor proven exact

No further host-side narrowing exists without a gated cure;
this phase proves the floor from the canonical manifest and
pins it in tests, rather than relabelling or redrawing:

- Slim census (118 listed): cal 34, **cal-carved 26**,
  **cal-source-generated 7**, idd-source 4,
  **idd-source-generated 2**, idd:sportdeck.zip 2,
  idd:road-jet.zip 2, mdeck-generated 29, owl 5, upstream
  licence/notice 7. Generated packs = 9 `_ALL_Images.zip`
  (7 CalgonDD + SportDeck/RoadJet), all entry/dims-identical
  to carved, Liberation-for-Arial disclosed per pack.
- Carved 26 = **25 ELF** (every `.so`/worker; ELF magic
  verified per file; MTools 5, MStrobe 3 ELF, MBoost/MLaunch/
  MService/MShift/MTemps 3 each, SaveDiag 2) + **1 pack**
  (`apps/MStrobe/MStrobe_ALL_Images.zip`, 26 entries, 20
  regenerated from clone tools, 6 carved verbatim:
  57620–57624 buttons, 57626 hint).
- The 6 entries have **no generator in the pinned clone**:
  searching `source/native/tools/` + `source/tools/` for
  57620/57626 hits only `native/tools/layouts/MStrobe.xml`
  (imageIdModels 60–66) and `source/tools/stage_payload.py:61`
  (runtime ID list) — spec/IDs, not a generator; labels exist
  in `mstrobe.cpp` comments only. Redrawing from the carved
  art would derive from carved material, so labelling it
  source-generated would be fake provenance (Phase 16
  decision stands, not revisited silently).
- iDriveDeck inference = **4 ELF** (SportDeck/RoadJet
  lib+worker, packages scope inferred); manifest/DescFile/
  images already source-sourced/generated. Full adds XDrive
  inference + personal-only blockers; unchanged.
- `_screen.pak`/texts/manifests labelled `cal` are clone
  files (byte-exact or config-edited, MIT); regenerating
  screen packs from source tools would not change
  conditionality (carved-ELF floor governs) and is not
  claimed as narrowing.

Cures, all gated: (a) SDP 6.5 rebuild of the 25+4 ELF from
MIT source (also the native 0/15 path); (b) upstream grant/
confirmation for carved + packages scope; (c) upstream
generator for the 6 MStrobe entries; (d) **the maintainer decision**:
MDeck-original button/hint art (honestly labelled
mdeck-generated, visual change to shipped 265, screenshot QA
+ coordinator bump required) — prepared only on his say-so,
not done here. Slim stays conditional/not clean; trademark
names/art, connector allocation 260–270 unowned, 273 absent
unchanged.

## 3. Signing readiness — re-verified, still UNSIGNED

- Ceremony dry-run re-run: **D01–D13 all pass** against pinned
  canonical 9.3.14 identity (slim/full size/sha256/entries,
  sidecars OK, no signature beside either, throwaway key
  outside tree deleted, distinct-counter pair rehearsal
  slim=2/full=3 in D13). Report `phase` field corrected
  15 → **18** (`framework/signing/ceremony_dryrun.py`; it had
  lagged the Phase 17 pins) and pinned by test.
- Signing suite **45/45**; `MIN_SIGNABLE_VERSION` (9,3,14,1);
  installer `PINNED_PUBKEYS_HEX = ()`,
  `REVOKED_KEY_IDS = frozenset()`; no `.key`/`.sig.json`/
  `pin.json` in `framework/signing/` or `dist/` (test-pinned).
- Checklist C01–C14, 13 blocking. Blocking the maintainer decisions
  unchanged: C01 explicit go, C02 counter allocation
  (distinct monotonic per envelope + floor/allow-downgrade
  rule, validated by `counter_plan.py` before keygen), C03
  seed storage + sealed offline backup. No real key created,
  pinned or published; authenticity remains out-of-band
  sha256 (sidecar beside zip is not out-of-band). Connector
  273 Updates still absent/reserved; signing does not raise
  car-proven 0/11 or native 0/15.
- Addenda: `framework/signing/README.md` Phase 18 section,
  `docs/signed-updates.md` Phase 18 section.

## Tests (exact, this run)

- New `framework/tests/test_phase18_team3.py`: **8/8 OK**
  (citation lines/tokens for env/pair/variant/flags/gates/
  divergences, QNX-PORT honesty + gate counts 24/17 + audit
  all-present, slim identity/census/carved-floor/MStrobe
  20-of-26/no-generator search, generated 9 + inference 4,
  signing pins/slots/no-key-material/checklist/phase field).
- Scoped: phase18 + phase17-team3 + phase16-team3 +
  phase12-improvement **49/49 OK**; porter readiness
  **10/10 OK**.
- `make -C framework/native test` (2,843 + 1,411 vectors) +
  `test-asan` OK; host CMake + ctest **2/2**, nm gate OK;
  `make qnx`/`qnx-stub` refuse rc 2 (no qcc, exact message
  above).
- Signing: dry-run D01–D13 pass (phase 18), suite **45/45**
  re-run after the phase-field fix.
- Full ci/bundle suites not re-run by this team (other
  Phase 18 teams editing concurrently; integration owns the
  recount from 913 + 224 = 1137 — this team adds 8
  ci-discovered tests, no bundle change).

## Files changed

- `framework/QNX-PORT.md` (§2 aeabi/export correction, §6.2
  refusal/stub correction, §7 Phase 18 addendum).
- `framework/mdeck/native_readiness.py` (gate provenance
  comment only).
- `framework/signing/ceremony_dryrun.py` (report phase 18),
  `framework/signing/README.md`, `docs/signed-updates.md`
  (Phase 18 addenda).
- `framework/tests/test_phase18_team3.py` (new), this doc.
- No bundle, version, installer, builder, dist, exe, design
  or export change. Canonical hashes re-verified unchanged
  (above).

## Remaining gated (unchanged)

Native QNX 0/15 (SDP/pair/plugin/DescFiles/workers/HSFZ/
parked proof; stub success unexercised); slim conditional
floor 25 carved ELF + MStrobe 6 entries + 4 inference ELF +
trademark/allocation; signing C01–C03 the maintainer decisions;
RB17-01 exe scope; parked install session; tune vendor;
AirPlay GPL; extras/launcher; RoadJet menu name; hero
likeness; export push. Car-proven 0/11.
