# MDeck Phase 19 Team 3 — native/signing/framework robustness

2026-12-14, PC only. Canonical unchanged **9.3.15-rc1** slim
(conditional/not clean, default 260–270, 8,905,600 B, 120
entries, sha256
`c9140efb63ac1706d7db6930b0815c040c271b155df390ac0ea3ab619d90b71d`)
+ full (personal-only, do not redistribute, 18,681,506 B, 215
entries, sha256
`329a87c89d4e1da151a90c6577b2c42f6c938a4ffb55116eb2f020cb16bb15e4`),
both **UNSIGNED** (hashes re-verified this run, no `.sig.json`
beside either); candidate 11/11, car-proven **0/11**,
MDeck-native QNX **0/15**, overall 60–70% — nothing here raises
a tier. Scope honoured: `framework/native/`,
`framework/signing/`, porter/QNX gates
(`framework/release/release_core/porter_readiness.py`,
`framework/mdeck/native_readiness.py` gate needles,
`framework/QNX-PORT.md`) + tests + this doc. No bundle,
version, README, CHANGELOG, design, logic or installer-exe
change by this team; no push, no car, no authors, no
purchases, no real signing key. NBT-AAD foreign via NBTApps,
detection-only. Hero/PNGWing personal-use/design-only, out of
bundles/export. Inputs: Phase 18 integration residuals
(`docs/phase18-integration.md`: PIC libgcc/`__aeabi` not gated,
licence-flake retry not mirrored, CMake soname/env divergences,
signing counter) + Phase 18 Team 3 record.

Provenance labels used below, exactly: **upstream** (pinned
clone line does this), **adapted** (upstream basis, MDeck
shape differs), **MDeck-added safety** (no upstream basis;
never presented as upstream), **opposite upstream**,
**divergence kept**.

## 1. PIC libgcc / `__aeabi` — now linked and gated

Upstream basis is **OwlDrive only**: `tools/build.sh:32-33`
`LIBGCC="${QNX_LIBGCC:-$QNX_HOST/usr/lib/gcc/
arm-unknown-nto-qnx6.5.0eabi/4.4.2/pic/libgcc.a}"` ("PIC
libgcc.a (has __aeabi_idiv/idivmod): linked in statically so
each .so is self-contained"), `:83-85` plugin link
`… pair -lm -lsocket "$LIBGCC"`, `:90-93` prints
`aeabi=<undefined count> exports=…` — a print, not a gate.
CalgonDD/iDriveDeck main `native/build.sh` link no libgcc and
mention no `__aeabi` (test-pinned absence); do not present
this as their behaviour.

Fixes (host-fixable part only; real SDP compile still
unexercised):

- Makefile `qnx-stub`: `QNX_LIBGCC` env/make override or the
  OwlDrive default path under `QNX_HOST`; refuses **before
  compiling** if absent/not a file (`REFUSED: PIC libgcc.a
  not found at …`); links `"$(QNX_LIBGCC)"` after
  `-lm -lsocket` (OwlDrive order). `qnx` payload refusal
  order is unchanged (libgcc gate is stub-only, after
  qnx-check, so `make qnx` still refuses as no-payload).
- CMake stub: same resolution (`-DQNX_LIBGCC`, else
  `$ENV{QNX_LIBGCC}`, else OwlDrive default), same
  pre-compile refusal, archive linked last. Relative
  `QNX_LIBGCC` resolves vs source dir (existing CMake porter
  dir convention, labelled divergence vs Makefile cwd).
- Undefined-`__aeabi_*` nm gate (**MDeck-added safety**,
  stricter than OwlDrive's print): Makefile host `nm-gate`
  and `qnx-stub` nm check, plus `cmake/nm_gate.cmake`, now
  refuse `U __aeabi_*` alongside undefined `mdeck_*`/`mw_*`
  and sole-export `pluginAppInfo`. Gate message says so.
- Porter: evidence gains required `pic_libgcc` attestation
  (template `$QNX_HOST/usr/lib/gcc/arm-unknown-nto-qnx6.5.0
  eabi/4.4.2/pic/libgcc.a`; `QNX_LIBGCC=<…4.4.2…>/pic/
  libgcc.a` override form and Windows backslash paths
  accepted; bundled/downloaded/forum wording refuses) and
  `--host` gains a `pic-libgcc` item probing
  `$QNX_LIBGCC`/default file existence. Evidence remains
  attestation, not proof — no libgcc hash is pinned (none
  exists upstream to pin). This is a breaking evidence-key
  addition by design: pre-Phase-19 evidence JSON now refuses
  for missing `pic_libgcc` (no real porter evidence exists;
  no SDP). `runtime_sonames`/`qcc_targets` also tightened:
  strings only, no duplicates (superset still allowed).

## 2. Licence-flake retry — probe only, adapted

Upstream basis is **CalgonDD mtools only**:
`source/native/mtools/build_mtools.sh:23`
`qccr() { qcc "$@" || qcc "$@" || qcc "$@"; }  # the QNX
licence check sometimes fails once`, used for every qcc call
in that script. No main upstream `build.sh` retries;
OwlDrive `tools/build.sh:132` is the single `qcc -V` licence
exit. MDeck **adapted/narrowed**: retry only the `qcc -V`
licence/version probe, up to 3 attempts total, only on
nonzero exit — Makefile qnx-check, CMake configure, porter
`--host`. Exit-0 wrong version (14.4.20 etc.) is final, one
call. Compile/link are **never** retried (a real error must
not be masked; that narrowing is MDeck-added safety, stated
in code). Makefile previously invoked `qcc -V` twice (licence
then version parse, so a flake on the second read as wrong
version); now one captured output per attempt is parsed.
Refusals keep their needles (`unlicensed after 3 attempts`,
`does not report 4.4.2` bounded-token rule unchanged).
Fake-qcc tests pin call counts: flaky fail×2→pass = 3 calls
then pair-hash refusal; always-fail = 3 calls, unlicensed;
wrong-version = 1 call.

## 3. CMake soname/env divergences — closed, two kept labelled

Upstream: CalgonDD/iDriveDeck `native/build.sh:4-8` export
`QNX_HOST/QNX_TARGET/QNX_CONFIGURATION` with `${VAR:-default}`
(empty = unset) and `NBTEVO_FRAMEWORKS_DIR/RUNTIME_DIR`
defaults; `:14-18` symlink versioned runtime sonames
(`libm.so.2`, `libsocket.so.3`, `libstdc++.so.6`) to
unversioned names in `out/` when present, `-Lout` at link.
OwlDrive `tools/build.sh:16-18` same QNX env defaults.

- CMake stub was note-only for sonames (no links, no search
  dir). Now `framework/native/cmake/runtime_links.cmake`
  creates the unversioned symlinks in
  `<build>/mdeck-qnx-runtime/` with absolute targets and
  `target_link_directories` searches it. Absent soname =
  NOTE + stale symlink removal; present-but-not-a-regular
  file = REFUSED; link path is a directory = REFUSED fresh
  build dir (stale/refusal handling is MDeck-added safety;
  upstream silently skips non-files). Extracted as a
  function so host tests exercise it with fake runtime dirs
  — full stub configure cannot reach it without the real
  pinned pair, by design.
- Makefile bug fixed: relative `NBTEVO_RUNTIME_DIR` (the
  `./runtime` default) produced `out-qnx/libm.so ->
  ./runtime/libm.so.2`, resolving inside `out-qnx/` and
  dangling. Runtime dir is now absolutised before `ln -sf`;
  same absent/stale/present-but-not-file handling as CMake.
- Empty env = unset with upstream defaults, now on Makefile
  (`QNX_HOST/TARGET/CONFIGURATION`, `NBTEVO_*_DIR`,
  `QNX_LIBGCC`), CMake (`QNX_HOST/TARGET/CONFIGURATION`;
  NBTEVO/QNX_LIBGCC empty already fell through) and porter
  (`QNX_HOST`, `QNX_LIBGCC`). Explicit empty Makefile
  command-line assignment still overrides (make semantics,
  deliberate porter error).
- CMake now reads `QNX_TARGET`/`QNX_CONFIGURATION` (env or
  upstream defaults) and freezes `QNX_HOST/TARGET/
  CONFIGURATION` at configure time into compiler+linker
  launchers (`cmake -E env …`), parity with Makefile's
  explicit env on every qcc line; configure prints the
  frozen values. Linker-launcher variable needs CMake
  ≥ 3.21; older CMake gets the compile launcher and must
  export the env for the link step — labelled in code, not
  silent. Minimum CMake stays 3.16.
- **Divergences kept, labelled**: CMake relative porter
  dirs resolve vs source dir, Makefile vs cwd (upstream
  `cd`s to its own dir first, so `make -C framework/native`
  matches upstream; `make -f …` from elsewhere does not);
  OwlDrive variant env-overridable (`tools/build.sh:20`) vs
  MDeck hardcoded 4.4.2 like CalgonDD/iDriveDeck; stub C
  function symbol ≠ upstream C++ `PluginAppInfo` struct ABI;
  no DescFiles in stub; CMake stub also builds host test
  executables with qcc (build `MDeckCodes` target only on a
  porter host; ctest of QNX binaries on host is meaningless).

Copied-tree fake-qcc stub rehearsal (Makefile, `PAIR_HASHES`
override + dummy pair/libgcc/runtime, fake qcc copying a
host .so): stub links, soname links absolute and resolving,
libgcc path + frozen QNX env in the qcc log, stale-link
removal on rerun; missing libgcc refuses before compile;
undefined-`__aeabi` .so refuses at nm gate; runtime-dir
entry refuses. This proves Makefile/CMake gate shape only —
**not** a QNX compile, not a payload, native stays 0/15.

## 4. Signing counter — claim hardening, C02 untouched

C02 allocation remains **the maintainer's decision**; nothing here
decides it, no real key exists, bundles UNSIGNED, envelope/
counter-state format and bounds unchanged (counter
0..999999999 per `docs/signed-updates.md`; `counter_plan.py`
start ≥ 1 is the separate C02 plan rule — test pins the
distinction). Ceremony dry-run D01–D13 re-run green,
checklist C01–C14 / 13 blocking, report `phase` stays 18
matching canonical 9.3.15 pins (integration owns any bump).

Real bug found by probing the library API:
`write_counter_state` validated nothing, so it could write
a state its own reader then refused as malformed — string/
bool/negative/over-bound counter, empty/non-string bundle,
wrong-length pubkey creating a bogus key entry consuming a
slot — bricking counter memory, plus unbounded bundle label
could exceed the 16,384-byte read cap. CLI path was safe
(argparse int + `make_signature` bound + seed-derived pub),
library path was not. Fixes in `framework/signing/
mdeck_sign.py` only:

- `_validate_counter_claim` before any disk touch: pubkey
  exactly 32 bytes, counter int non-bool in
  [0, `MAX_RELEASE_COUNTER`], bundle non-empty string
  ≤ 256 chars. Invalid claim creates no state/lock/tmp and
  leaves an existing state byte-identical.
- Serialised state capped at `MAX_COUNTER_STATE_BYTES`
  before replace; refusing rather than writing an
  unreadable state (existing long-label entries + one more
  key is the reachable case, test-pinned at the cap edge).
- Exclusive claim lock: `O_CREAT|O_EXCL|O_NOFOLLOW`
  `<state>.lock` held across read-check-replace, so two
  concurrent signers cannot both pass the reuse check with
  one counter (thread test: exactly one claims). Pre-existing
  lock refuses and is never silently broken (concurrent
  signer or stale-after-crash; inspect manually, mirroring
  the stale-`.tmp` refusal). Release unlinks only the lock
  inode this process created. CLI synthetic sign + reuse
  refusal leaves no envelope/lock/tmp.
- **Residual labelled**: installer-side counter-state write
  (embedded in both bundles) has no lock and no equivalent
  input validation; fixing it needs a bundle/version phase
  in installer scope. Sign-side lock does not serialise
  against an installer writing the same state file —
  ceremony practice remains one operator, state backed up
  with the pin (C10). Counter memory still opt-in until a
  key exists; journal checksum is integrity, not
  authentication.

## 5. Gate audit counts

`native_readiness` needles: Makefile gates 24 → **28**
(+PIC libgcc path, +`__aeabi` gate, +licence retry,
+runtime absolutise), CMake gates 18 → **23** (+PIC libgcc,
+runtime-links module, +`QNX_TARGET` env, +licence retry,
+env launcher); all present, checklist pass 4 / gap 0 /
blocked 5 unchanged. Count assertions updated wherever they
lived (`test_phase12_improvement`, `test_phase16_team3`,
`test_phase18_fix1`, `test_phase18_team3`) — a full ci run
during this phase caught the two stale ones, since fixed
and re-run scoped green. `framework/QNX-PORT.md` §2 updated
to current truth and §8 Phase 19 addendum added (§7 kept as
Phase 18 history). Native/signing READMEs untouched per
scope: `framework/native/README.md` post-link row and
`framework/signing/README.md` Phase 18 section are now
stale on aeabi/libgcc/retry and counter-claim hardening —
integration should refresh them.

## Tests (exact, this run)

- New `framework/tests/test_phase19_team3.py`: **21/21 OK**
  (provenance citations incl. upstream absences, Makefile
  licence-retry call counts + empty-env default, copied-tree
  fake-qcc stub rehearsal ×4, CMake retry/env/runtime-links
  module/nm-aeabi, porter pic_libgcc evidence + host-probe
  retry/libgcc, gate counts 28/23, canonical identity).
- New `framework/signing/test_phase19_signing.py`: **7/7 OK**
  (invalid claims before disk ×14 shapes, existing-state
  unchanged, bounds 0/MAX + plan distinction, stale lock,
  concurrent claim exactly-one, oversized-state cap, CLI
  reuse refusal). Throwaway seed only.
- Scoped regression: phase16+17+18+19 team3 **50/50 OK**;
  phase12-improvement native-audit + phase18-fix1 **8/8 OK**
  (after count fixes); porter suite **10/10 OK** (count
  unchanged, host-probe shape now 5 items incl. pic-libgcc);
  signing suite **52/52 OK** (45 + 7 new); ceremony dry-run
  D01–D13 pass, checklist 14/13 blocking; porter `--host`
  NOT READY rc 2 correct here (no qcc/pair/libgcc/Go,
  Pillow 10.2.0 present).
- Native: `make test` vectors logic **2,843** + workers
  **1,411** lines, `test-asan` OK; host CMake build +
  ctest **2/2**, nm gate OK incl. `__aeabi_*`;
  `make qnx` / `qnx-stub` refuse rc 2 (no qcc, exact
  message unchanged).
- Full `framework/ci.sh`: **989 tests, exit 0, CI OK**
  (invariants OK, vectors 2,843 + 1,411, ASan/UBSan OK).
  A mid-phase run caught 2 stale gate-count assertions
  caused by this team's needle additions; fixed above, and
  the final run is green. Other Phase 19 teams edited the
  tree concurrently (989 ≠ 945 + 21), so integration owns
  the final recount. Bundle/installer suite not re-run
  (out of scope, canonical hashes re-verified unchanged
  above).

## Files changed

- `framework/native/Makefile` (empty-env defaults,
  `QNX_LIBGCC`, licence-retry probe, stub libgcc gate/link,
  runtime-link absolutise/stale/refusal, aeabi nm gates).
- `framework/native/CMakeLists.txt` (same parity + env
  launchers), `framework/native/cmake/nm_gate.cmake`
  (aeabi gate), `framework/native/cmake/runtime_links.cmake`
  (new).
- `framework/release/release_core/porter_readiness.py`
  (retry, `pic_libgcc` evidence + host item, type/duplicate
  strictness), `framework/release/test_porter_readiness.py`
  (host-probe shape).
- `framework/mdeck/native_readiness.py` (gate needles
  28/23 + provenance comment), `framework/QNX-PORT.md`
  (§2 + §8).
- `framework/signing/mdeck_sign.py` (counter-claim
  validation, size cap, claim lock; header honesty note).
- Tests: `framework/tests/test_phase19_team3.py` (new),
  `framework/signing/test_phase19_signing.py` (new),
  gate-count assertions in `test_phase12_improvement.py`,
  `test_phase16_team3.py`, `test_phase18_fix1.py`,
  `test_phase18_team3.py` (+ QNX-PORT aeabi assertion there).
- This doc. No bundle/version/README/CHANGELOG/design/
  logic/installer-exe change by this team.

## Remaining gated (unchanged)

Native QNX 0/15 (licensed SDP 6.5 + real pair + PIC libgcc
on a porter host + RHMI C++ plugin/SDK/DescFiles + worker
mains + HSFZ/lease + parked proof; stub success with real
qcc/pair unexercised); signing C01 go / C02 counter
allocation / C03 seed storage (the maintainer), installer-side counter
lock in bundle scope; slim conditional floor; parked
install session; tune vendor; AirPlay GPL; extras/launcher;
RoadJet menu name; hero likeness; export push. Car-proven
0/11.
