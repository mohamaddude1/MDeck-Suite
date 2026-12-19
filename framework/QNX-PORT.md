# QNX port package — MDeck Suite framework (phase 4, finalised phase 7 RC)

Turnkey checklist for the one step this box cannot do: compiling for
the head unit. **Nothing here has been compiled for QNX.** No licensed
QNX SDP 6.5, no HU framework libraries, and no Go exist on this box;
every flag/path below is cited from the upstream build scripts in
`../repos/` (pins: CalgonDD `e1c34a2` v1.8.9 line, iDriveDeck
`9c947a5` v0.7.20, OwlDrive `13c2ecd` v2.34 — UPSTREAM-EVIDENCE.md).
Licences: all three cores MIT (CalgonDD + OwlDrive LICENSE at repo
root; iDriveDeck MIT in `source/LICENSE` only, NO root licence file
-- rebuild from source, never redistribute `packages/*.zip`); AirPlay
receiver GPL-3 separate program, excluded from staging
(`mdeck/payload.py`); NBT-AAD PolyForm, notice-only, never staged.
No BMW data, texts or framework libraries are bundled or redistributed
by this package — the porter supplies them under their own licence.

## 1. Exact file list to port

Host module → target artifact. "Reuse" = MIT upstream source to adapt
(not copy blindly: renumber connectors 260–273, HSFZ-only, F90 rules).

| Host source | Target file(s) | Reuse (MIT) |
|---|---|---|
| `mdeck/registry.py` (36 ECUs, KAFAS 0x5D) | `native/src/mdeck_registry.h` (static table) | OwlDrive HealthOwl candidate logic, replaced by F90 table |
| `mdeck/scan.py` allowlist + engine | `native/src/mdeck_scan.c/.h` in Codes worker | OwlDrive `src/hsfz_core.c/.h`; CalgonDD `native/src/diag_link.c` HSFZ half only (drop MOST) |
| `mdeck/lease.py` 42861/500/140/165 | `native/src/diagnostic_lease.h` (adopted) | CalgonDD `native/src/diagnostic_lease.h:12-13` (yield 350→165 to match iDriveDeck/OwlDrive) |
| `mdeck/collector.py` foreground/busy | worker main loop per app | CalgonDD `native/src/collector.c`, OwlDrive `gw_reserve` busy-report |
| `mdeck/input.py` key row x316..1124 y494..530, action blocks 10000+connector*100 | plugin C++ RHMI models + invisible-button XML per app | OwlDrive fs screens geometry; CalgonDD `native/src/dash_ctl.h` |
| `mdeck/installer.py` planner/staging/journal | desktop Go installer (host, not QNX) | CalgonDD `source/install.go`, iDriveDeck `tools/desktop-installer/`; planner output + staging-manifest.json are the contract |
| `mdeck/payload.py` policy | installer payload table + NOTICE files | — (new; policy already enforced host-side) |
| `mdeck/f90logic.py` (Team 1) | per-app worker logic (gauges/strobe/service) | CalgonDD `native/src/gauge_core.c`, `mstrobe_worker.c` with `MSTROBE_GATES=1` |
| `mdeck/sim.py`, `demo.py`, `soak.py`, `cli.py`, tests | **do not port** — host verification only | OwlDrive `tests/mock/` pattern already adopted |

Per-app QNX artifacts (connectors 260–273, 274 reserved): plugin
`libMDeck<Name>.so` + worker `mdeck<name>-qnx` + `<Name>.manifest` +
`<Name>.xml` DescFile (`applicationWeight` 273→260 descending, e.g.
upstream form `plugin/MBoost.xml:3`) under
`/var/opt/hmi/data/ID5/Plugins/MDeck<Name>/`. AirPlay (271): manifest/
DescFile + NOTICE-GPL.txt only unless the GPL receiver is shipped
separately with source. Static helper: `fileops.c` built `-static`
(CalgonDD `native/build.sh` last line; iDriveDeck
`native/build.sh:47` `gaugedeck-fileops`).

## 2. Compiler flags (cited, do not improvise)

Environment (all three upstreams agree):
- `QNX_HOST=/opt/qnx650/host/linux/x86`,
  `QNX_TARGET=/opt/qnx650/target/qnx6`, `QNX_CONFIGURATION=/etc/qnx`
  (CalgonDD `native/build.sh:4-6`; iDriveDeck `native/build.sh:4-6`;
  OwlDrive `tools/build.sh:16-18`).
- Variant `4.4.2,gcc_ntoarmv7le` (OwlDrive `tools/build.sh:20`),
  C++ variant suffix `_gpp` (`tools/build.sh:36`).

C workers:
- CalgonDD: `qcc -V4.4.2,gcc_ntoarmv7le -Wc,-std=c99 -Wall -Wextra
  -Werror` (`native/build.sh:21`); worker link `-O2 … -lm -lsocket`
  (`native/build.sh:32` — MDeck drops `src/most/*.c` from that line).
- iDriveDeck adds `-include stddef.h -mno-unaligned-access`
  (`native/build.sh:21`) — adopt: ARMv7 unaligned access is the
  conservative choice and costs nothing here.
- OwlDrive C is `gnu99` without `-Werror` (`tools/build.sh:35`);
  MDeck follows the stricter CalgonDD/iDriveDeck line.

C++ plugins:
- `qcc -V4.4.2,gcc_ntoarmv7le_gpp -lang-c++ -Wc,-std=gnu++98 -Wall
  -Wextra -Werror` (CalgonDD `native/build.sh:22`); iDriveDeck adds
  `-D_QNX_SOURCE -mno-unaligned-access` (`native/build.sh:22`) — adopt.
- Per-plugin: `-O2 -fno-exceptions -fPIC -shared`, some apps
  `-fno-strict-aliasing`, link framework libs + `-lm -lsocket`,
  `-Wl,--allow-shlib-undefined -Wl,-soname,lib<Name>.so`
  (CalgonDD `native/build.sh:46` pattern; iDriveDeck
  `native/build.sh` plugin block, same shape).
- OwlDrive additionally: `COMMON="-O2 -fPIC -fvisibility=hidden"`,
  `CXXF="-fno-exceptions -fvisibility-inlines-hidden"`
  (`tools/build.sh:37-38`), link `-Wl,--exclude-libs,ALL`
  (`tools/build.sh:83`), static PIC `libgcc.a` for `__aeabi_*`
  (`tools/build.sh:33`). Adopt visibility-hidden: only
  `pluginAppInfo` is exported (OwlDrive `src/hsfz_core.h:14`;
  CalgonDD `native/src/bm3.cpp:577` shows the symbol shape).
- Full-screen renderer (if built): `-D_QNX_SOURCE -O2 … -lscreen
  -lsocket -Wl,--allow-shlib-undefined` (OwlDrive
  `tools/build.sh:119-121`); `libscreen.so.1` is a link input from an
  HU dump, provided by the car at runtime (`tools/build.sh:113`) —
  never redistributed by us.
- Post-link gate: no undefined project symbols (iDriveDeck
  `native/build.sh:115` `nm -D -u | grep ' U bd_'` pattern, adapted to
  the MDeck symbol prefix); OwlDrive prints `aeabi=` undefined count
  and export list per app (`tools/build.sh:90-93`). MDeck enforces
  exactly-one-export `pluginAppInfo` and no undefined `__aeabi_*`
  (**MDeck-added safety**, stricter than OwlDrive's print; Phase 19).
  PIC `libgcc.a` **is** linked by the stub (OwlDrive-only basis,
  `tools/build.sh:32-33,85`; CalgonDD/iDriveDeck main builds link
  no libgcc) and the stub refuses before compiling if it is absent
  (`QNX_LIBGCC` env or the OwlDrive default path under `QNX_HOST`).
- Host-side (installer): Go 1.27.3 (`Custom-ID6-Apps/source/go.mod:3`;
  iDriveDeck `tools/desktop-installer/go.mod:3`). No Go on this box.
- Filesystem trap: 32-bit QNX host tools cannot read drvfs `/mnt/c`
  (EOVERFLOW on huge inodes); sync sources to a native FS first
  (OwlDrive `tools/build.sh:7-9`). Licence check first:
  `qcc -V` or exit (`tools/build.sh:132`); Phase 19 retries a
  nonzero `qcc -V` exit up to 3 attempts total, probe only
  (adapted/narrowed from CalgonDD mtools
  `source/native/mtools/build_mtools.sh:23` `qccr` — no main
  upstream build retries, and compile/link are never retried).

## 3. Framework library requirements (porter-supplied, never bundled)

1. Licensed QNX SDP 6.5 with `qcc`/`ntoarm-gcc` 4.4.2
   (`gcc_ntoarmv7le` + `_gpp` variants) and PIC `libgcc.a`
   (`tools/build.sh:33` path shape).
2. HU framework link inputs `libAppFramework.A.so` +
   `libCoreFramework.A.so` in `$NBTEVO_FRAMEWORKS_DIR` (default
   `./frameworks`); build refuses without them (CalgonDD
   `native/build.sh:7-11`, iDriveDeck `native/build.sh:7-11`).
   These are BMW/HU libraries: link-time only, supplied by the car at
   runtime, never committed or shipped by MDeck.
3. Runtime soname links `libm.so→libm.so.2`, `libsocket.so→
   libsocket.so.3`, `libstdc++.so→libstdc++.so.6` from
   `$NBTEVO_RUNTIME_DIR` when present (CalgonDD `native/build.sh:14-18`).
4. SDK header `sdk/bmw_list.h` (present in both CalgonDD and
   iDriveDeck `native/sdk/`; MIT, reuse as-is with notice).
5. `libscreen.so.1` link input only if the full-screen renderer is
   built (above). dlopen/pthreads are in QNX libc; the MOST DSI
   library is runtime-opened upstream — MDeck is HSFZ-only with
   NBT-AAD present, so no DSI dependency is ported at all.
6. Gateway discovery on-car: `gateway-ip.txt` beside the plugin
   (CalgonDD `native/src/diagnostic_worker.h:20`), rediscovered from
   the `DIAGADR10` tag (CalgonDD `native/src/collector.c:147-158`).

## 4. Port checklist (ordered; build work remains on an SDP host)

1. Provision SDP 6.5 host; set `QNX_HOST/QNX_TARGET/QNX_CONFIGURATION`;
   verify `qcc -V` (licence) before anything else.
2. Sync sources to native FS (drvfs EOVERFLOW trap, §2).
3. Place porter-supplied `libAppFramework.A.so`/`libCoreFramework.A.so`
   (+ runtime sonames, `libscreen.so.1` if renderer) — never commit.
4. Port registry/scan/lease/collector to C per §1; keep the read-only
   allowlist (`3E 00`, `19 02 {0C,FF,AF}`, `22 {F187,F18C,F101,F197}`)
   and 0x78-wait-never-resend exactly; HSFZ framing request
   `[0xF4,ecu,UDS]`, reply `[ecu,0xF4,UDS]`.
5. Build workers with §2 C flags; Codes worker first (36-ECU scan is
   the v1 differentiator), then gauges/shift/warmup/launch.
6. Port plugins (RHMI models, key-row geometry, action blocks);
   generate manifest + DescFile XML from the allocation (connectors
   260–273, weights 273→260); sole accent owner = MDeckTools 266.
7. Build plugins with §2 C++ flags; run the undefined-symbol and
   export-list gates per app.
8. Build static `fileops` helper; assemble staging tree with
   `mdeck.payload` policy (AirPlay notice-only) + sha256 manifest;
   host `verify-staging` must pass before any upload.
9. Port installer planner to Go 1.27.3 (ask-user SSH credentials,
   never an embedded default); transport = staging upload + on-car
   sha256 verify + journal/lock publish rehearsed host-side in
   `mdeck/demo.py`.
10. Parked-car gate (the maintainer present): HU→ZGW reachability probe first,
    then inventory audit (foreign weights/connectors), publish,
    iDrive restart, menu order + NBT-AAD coexistence check, rollback
    rehearsal on the car before calling it installed.

## 5. Honest unverified list

- No QNX compilation, linking or execution has happened; ABI exactness
  of the cited flags for MDeck code is assumed from upstream, unproven.
- DescFile exact schema: host model pins name/connector/weight only;
  real fields must be taken from upstream XML at build time.
- On-car paths/permissions, busybox `sha256sum` availability, iDrive
  restart behaviour, menu ordering vs foreign resident weights:
  unproven until the parked gate.
- HU→ZGW gateway reachability on the maintainer's car (missing nav/service data,
  unknown CAN box): the scan worker is useless if the HU cannot reach
  the gateway; probe is step 10, before publish.
- Touch: 36 px key row is upstream-proven; swipe thresholds
  (80 px / 2:1) are host-model choices needing parked verification.
- Lease nudge delivery end-to-end (sandbox UDP EPERM host-side);
  bind-mutex semantics are tested, datagram delivery is not.
- AirPlay/Tune/Updates payloads: excluded/gated by policy; any future
  inclusion is a new licence/vendor/signature decision, not a port step.

## 6. Phase 7 final port checklist (RC gate; not turnkey)

Status at 7.0.0-rc1: host framework, native portable C logic
(parity vectors, gcc==clang==Python), reproducible UNSIGNED
bundle and install-from-bundle rehearsal are done. The QNX
payload is **not** the only remaining build step and this is
not compile-only (Phase 12 re-audit R5): HSFZ transport + lease
client, RHMI C++ plugin, DescFiles, worker mains, witness
acquisition, history/CBS sequence C ports, accent file worker,
UI/launcher, signing/update and install staging still have to
be built, and the SDP side is additionally blocked here: this
box has no licensed QNX SDP 6.5, no `qcc`, no HU framework
libraries and no Go (`make -C native qnx` refuses with exactly
that message -- the correct result here). No proprietary
library is bundled in the RC bundle or anywhere in `framework/`;
the porter supplies every item below under their own licence.

### 6.1 Exact licensed inputs the porter must supply

| # | Input | Exact requirement | Source/evidence |
|---|---|---|---|
| 1 | QNX SDP 6.5 licence + host | `qcc` 4.4.2, variants `gcc_ntoarmv7le` and `gcc_ntoarmv7le_gpp`; `qcc -V` must pass before anything | OwlDrive `tools/build.sh:20,36,132` |
| 2 | SDP layout | `QNX_HOST=/opt/qnx650/host/linux/x86`, `QNX_TARGET=/opt/qnx650/target/qnx6`, `QNX_CONFIGURATION=/etc/qnx` (or porter equivalents exported) | CalgonDD/iDriveDeck `native/build.sh:4-6` |
| 3 | HU framework link inputs | `libAppFramework.A.so` + `libCoreFramework.A.so` in `$NBTEVO_FRAMEWORKS_DIR` (default `./frameworks`), copied from the head unit by the porter; link-time only, supplied by the car at runtime, **never committed, bundled or redistributed** | CalgonDD/iDriveDeck `native/build.sh:7-11` refuse without them |
| 4 | Runtime soname inputs (if present) | `libm.so.2`, `libsocket.so.3`, `libstdc++.so.6` in `$NBTEVO_RUNTIME_DIR`, symlinked to unversioned names at build time only | CalgonDD `native/build.sh:14-18` |
| 5 | PIC libgcc | SDP `libgcc.a` (PIC) for `__aeabi_*` helpers in plugins | OwlDrive `tools/build.sh:33` |
| 6 | Full-screen renderer input (only if built) | `libscreen.so.1` link input from an HU dump; runtime copy is the car's; never redistributed | OwlDrive `tools/build.sh:113,119-121` |
| 7 | Go toolchain (desktop installer only) | Go 1.27.3; no Go exists on this box, installer-core is the Python contract to port | both upstream `go.mod:3` |
| 8 | Resource tooling | Python + Pillow for `_screen.pak`/image regeneration if upstream resources are regenerated rather than reused | CalgonDD `docs/BUILD.md` |
| 9 | Car-side facts (not files) | Parked-car PASS-SCAN (HU->ZGW reachability), foreign connector/weight inventory, touch-coding state, DID/DA2E/FLM01 captures -- the maintainer present, read-only first | `docs/payload-map.md` s10 |

Explicitly **not** inputs and never to be bundled: BMW framework
libraries as payload, PSdZData/CAFD/SGBD data, DTC description
databases (licence unverified), iDriveDeck `packages/*.zip`
binaries, CalgonDD installer-embedded payload, AirPlay GPL receiver
(unless shipped separately with source), NBT-AAD anything.

### 6.2 Build commands (in order, on the SDP host)

```sh
# 0. Licence + input gate (refuses cleanly if anything is absent)
export QNX_HOST=/opt/qnx650/host/linux/x86
export QNX_TARGET=/opt/qnx650/target/qnx6
export QNX_CONFIGURATION=/etc/qnx
export NBTEVO_FRAMEWORKS_DIR=/path/to/porter/frameworks   # item 3
export NBTEVO_RUNTIME_DIR=/path/to/porter/runtime         # item 4, optional
qcc -V                                                    # licence check

# 1. Host sanity first (any box): portable logic + parity vectors
make -C framework/native test HOST_CC=gcc                 # parity vectors
make -C framework/native test HOST_CC=clang               # identical output

# 2. QNX modes (Phase 15 D-M6 / Phase 16 R-M1, re-verified Phase 18):
#    `make -C framework/native qnx` REFUSES -- there is no real QNX
#    payload build (no RHMI C++ plugin, DescFiles, worker executable
#    or HSFZ/lease sources; native 0/15). It runs qnx-check first
#    (qcc found, `qcc -V` licence exit, bounded-token 4.4.2 parse,
#    pair present, pair sha256 = pinned W20204I), then refuses.
#    The bounded-token parse, build-time pair sha256 and the
#    refusal/stub modes are MDeck-added safety: no upstream build
#    script parses `qcc -V` output, hashes the pair before linking,
#    or has a stub/refusal mode.
make -C framework/native qnx-stub
#    = stub link shape ONLY (plugin_stub.c, pluginAppInfo returns
#      NULL, NOT the upstream C++ PluginAppInfo struct ABI, no
#      DescFiles): qcc -V4.4.2,gcc_ntoarmv7le -Wc,-std=c99
#      -include stddef.h -mno-unaligned-access -Wall -Wextra
#      -Werror -DMSTROBE_GATES=1 -O2 -fPIC -fvisibility=hidden
#      + plugin link -shared -Wl,--exclude-libs,ALL
#      -Wl,--allow-shlib-undefined -Wl,-soname,libMDeckCodes.so
#      against $NBTEVO_FRAMEWORKS_DIR/lib{App,Core}Framework.A.so
#      -lm -lsocket, then nm gate: no undefined mdeck_*/mw_*, sole
#      export pluginAppInfo. Banner: NOT a payload, do not stage
#      or install. CMake parity: -DMDECK_QNX=ON refuses,
#      -DMDECK_QNX_STUB=ON is the same stub (fresh build dir).

# 3. Per-app plugins/workers (the port itself, s1 table): C++ line
qcc -V4.4.2,gcc_ntoarmv7le_gpp -lang-c++ -Wc,-std=gnu++98 \
    -D_QNX_SOURCE -mno-unaligned-access -Wall -Wextra -Werror \
    -O2 -fno-exceptions -fvisibility=hidden \
    -fvisibility-inlines-hidden -fPIC -shared <plugin>.cpp \
    <worker-logic>.o \
    "$NBTEVO_FRAMEWORKS_DIR/libAppFramework.A.so" \
    "$NBTEVO_FRAMEWORKS_DIR/libCoreFramework.A.so" \
    -lm -lsocket -Wl,--exclude-libs,ALL \
    -Wl,--allow-shlib-undefined -Wl,-soname,libMDeck<Name>.so \
    -o libMDeck<Name>.so

# 4. Static fileops helper, staging assembly, host verify
#    (fileops.c -static per CalgonDD native/build.sh last line;
#     staging tree + sha256 manifest per mdeck.payload policy;
#     host verify-staging and bundle verify must pass before upload)

# 5. Desktop installer (Go 1.27.3 port of installer-core contract;
#    ask-user SSH credentials, never an embedded default)
# 6. Parked-car gate (s4 step 10) before any publish is called done.
```

Sync sources to a native filesystem first: 32-bit QNX host tools
cannot read drvfs `/mnt/c` (EOVERFLOW, OwlDrive `tools/build.sh:7-9`).

### 6.3 Mechanical vs judgement

Mechanical (no decision needed; host code/tests are the contract):
registry table (36 ECUs, KAFAS 0x5D), read-only allowlist bytes,
HSFZ framing `[0xF4,ecu,UDS]`/`[ecu,0xF4,UDS]`, 0x78
wait-never-resend, lease constants 42861/500/140/165 + busy-report,
connector renumbering 260-273 + weights 273->260, action blocks
10000+connector*100, key-row geometry x316..1124/y494..530,
staging/journal/lock publish + rollback + crash recovery, payload
licence policy (AirPlay notice-only, NBT-AAD excluded), bundle
hash-chain verification, `MSTROBE_GATES=1` compiled in.

Judgement (porter/the maintainer decisions, not derivable from host code):
RHMI model/screen implementation per app and DescFile exact schema
fields beyond name/connector/weight; full-screen renderer build or
not (`libscreen` input); S63 DID scalings and thresholds once
captured (4205/586F upstream unsigned forms only, 586F
signedness UNVERIFIED); DA2E Park encoding and
FLM01 channel map from car captures; swipe thresholds retune after
parked touch test; gateway discovery failure behaviour on the maintainer's car
(unknown CAN box, missing nav/service data); AirPlay GPL in/out,
RoadJet in/out, tune vendor (272 stays empty until confirmed),
signed-update design (273), hero artwork; whether foreign resident
weights force menu-order changes after the car audit.

### 6.4 Payload classes A-E at RC (docs/payload-map.md s1/s4)

A=0, B=12, C=1, D=0 in-block, E=2 over connectors 260-274.
B (needs QNX compile from MIT source): 260 Gauges, 261 Shift,
262 Warmup, 263 Launch, 264 Codes, 265 Strobe (gates in),
266 Tools (sole accent owner), 267 Service, 268 SaveDiag,
269 Sport, 270 RoadJet, 272 Tune (conditional, vendor-gated).
C (GPL-separate): 271 AirPlay -- notice-only in the RC bundle;
receiver ships separately with source or not at all.
D (PolyForm/untouched): NBT-AAD, deliberately outside 260-274,
never staged or touched. E (reserved, no v1 payload): 273 Updates
(signed design first), 274 launcher shell (phase 2).
A=0 is honest: every working entry needs a QNX plugin `.so` that
cannot be built without items 1-3 above, and no upstream prebuilt
may be redistributed as the MDeck binary.

### 6.5 Blockers remaining (complete list)

1. Licensed QNX SDP 6.5 + `qcc` 4.4.2 (absent here).
2. Porter-supplied HU framework pair (+ runtime sonames, PIC
   libgcc, `libscreen.so.1` if renderer) -- never bundled.
3. Go 1.27.3 for the desktop installer port (absent here).
4. Parked-car evidence: PASS-SCAN/gateway reachability, foreign
   inventory/weights, touch, DID/DA2E/FLM01 captures, DescFile
   schema confirmation, on-car paths/permissions/restart,
   busybox `sha256sum` availability.
5. the maintainer decisions: AirPlay, RoadJet, tune vendor, signed updates,
   hero artwork.
Nothing else blocks the port; everything host-side is rehearsed.

## 7. Phase 18 addendum — gate provenance re-verified (2026-12-14)

Canonical installable candidate is **9.3.15-rc1** slim
(conditional, 8,905,600 B/120, sha256 `c9140efb…b71d`) + full
(personal-only, 18,681,506 B/215, sha256 `329a87c8…15e4`), both
UNSIGNED; car-proven 0/11, MDeck-native QNX **0/15**. Every
Makefile/CMake/porter gate citation was re-checked line-by-line
against the pinned clones (CalgonDD `e1c34a2`, iDriveDeck
`9c947a5`, OwlDrive `13c2ecd`); the full 30-row table is
`docs/phase16-team3-native.md` with Phase 17 deltas in
`docs/phase17-team3-native.md`, re-verified in
`docs/phase18-team3-framework.md` and pinned by
`framework/tests/test_phase18_team3.py`. Headline honesty rules,
unchanged: bounded-token `qcc -V` 4.4.2 parse, build-time pair
sha256 (pins from iDriveDeck
`source/docs/installer-profiles.json:75-82`, W20204I = V20153I)
and stub/refusal modes are **MDeck-added safety**, never upstream
behaviour; `qcc -V` licence-exit is OwlDrive-only
(`tools/build.sh:132`); pair presence/env names are
CalgonDD/iDriveDeck (`source/native/build.sh:7-11`); C/C++
variants and plugin link shape are upstream as cited in §2;
`MSTROBE_GATES=1` compiled in (with `=0` a compile `#error`
since Phase 17) is the **opposite** of the CalgonDD default 0
(`source/native/build.sh:97-99`) — shipped 265 still gates OFF.
Divergences kept explicit: PIC `libgcc.a`/`__aeabi` not
linked/gated (OwlDrive `tools/build.sh:32-33,85,91-93` prints),
licence-flake retry not mirrored (CalgonDD
`source/native/mtools/build_mtools.sh:23`), CMake runtime-soname
symlink/QNX env defaults not mirrored (note-only), OwlDrive
variant env-overridable (`tools/build.sh:20`) vs MDeck hardcoded
like CalgonDD/iDriveDeck, stub is a C function symbol not the
upstream C++ `PluginAppInfo` struct ABI (CalgonDD
`source/native/src/mboost.cpp:783`, OwlDrive
`src/libHealthOwl.cpp:197`), no DescFiles in the stub. Stub
success compile with real licensed qcc + real pinned pair
remains unexercised; `make qnx` / `-DMDECK_QNX=ON` refuse.

## 8. Phase 19 addendum — native/signing robustness (2026-12-14)

Canonical unchanged **9.3.15-rc1** slim/full UNSIGNED (hashes in
§7); car-proven 0/11, MDeck-native QNX **0/15** — nothing here
raises a tier, and stub success with real licensed qcc + real
pinned pair remains unexercised. Record:
`docs/phase19-team3-native-signing.md`. The §7 divergence list
is historical; Phase 19 closes the host-fixable parts:

- **PIC libgcc/`__aeabi` (OwlDrive-only basis)**: Makefile and
  CMake stub now resolve `QNX_LIBGCC` (env/`-D`) or the OwlDrive
  default `$QNX_HOST/usr/lib/gcc/arm-unknown-nto-qnx6.5.0eabi/
  4.4.2/pic/libgcc.a` (`tools/build.sh:32-33`), refuse before
  compiling if absent/not a file, link it last (`:85` order),
  and gate undefined `__aeabi_*` in the nm gate (host + stub +
  `cmake/nm_gate.cmake`). Gating is **MDeck-added safety**;
  OwlDrive `:91-93` only prints `aeabi=`/exports. Porter
  evidence gains a required `pic_libgcc` attestation and
  `--host` probes the file (evidence is attestation, not proof).
- **Licence-flake retry (CalgonDD mtools only)**: `qcc -V`
  probe retries nonzero exits, 3 attempts total, in Makefile
  qnx-check, CMake configure and porter `--host`; one captured
  output is version-parsed (Makefile previously probed twice).
  Exit-0 wrong version is final; compile/link never retry.
  Adapted/narrowed — upstream `qccr` retries every qcc call in
  that one script; no main build.sh retries.
- **CMake soname/env parity**: stub configure now creates the
  unversioned runtime soname symlinks in the build dir
  (`cmake/runtime_links.cmake`, absolute targets, `-L` search;
  CalgonDD/iDriveDeck `build.sh:14-18`), absent = NOTE + stale
  link removal, present-but-not-a-file = REFUSED. Makefile
  absolutises a relative `NBTEVO_RUNTIME_DIR` before `ln -sf`
  (the `./runtime` default previously dangled inside
  `out-qnx/`). `QNX_HOST/QNX_TARGET/QNX_CONFIGURATION` empty
  env = unset with upstream defaults (`build.sh:4-6`, OwlDrive
  `tools/build.sh:16-18`) on Makefile, CMake and porter;
  CMake freezes them at configure into compiler/linker
  launchers (linker launcher needs CMake >= 3.21; older CMake
  must export the env for the link step). Relative porter
  dirs still resolve vs source dir in CMake vs cwd in
  Makefile/upstream-after-`cd` — labelled divergence, kept.
- **Signing counter (C02 still the maintainer's)**: no allocation decided,
  no real key, bundles UNSIGNED, format/bounds unchanged
  (0..999999999; `counter_plan.py` start >= 1 is the plan
  rule). `write_counter_state` now validates pub/counter/
  bundle before disk, caps the serialised state at the read
  cap, and claims under an exclusive lock file; installer-side
  counter-write race (embedded in bundle) remains labelled.
- Remaining divergences/gates: OwlDrive variant
  env-overridable vs MDeck hardcoded, stub C function vs
  upstream C++ `PluginAppInfo` struct ABI, no DescFiles,
  licensed SDP 6.5 + real pair + RHMI plugin/workers/HSFZ +
  parked proof (native 0/15), signing C01-C03 the maintainer decisions.

## 9. Phase 19 INTEGRATION (2026-12-14)

Canonical installable candidate is **9.3.16-rc1** slim
(conditional, 8,912,504 B/120, sha256 `a56887de…914d`) + full
(personal-only, 18,688,407 B/215, sha256 `e482d9fc…ef11`), both
UNSIGNED; car-proven 0/11, MDeck-native QNX **0/15**. §8
host-side closures integrated (PIC libgcc/`__aeabi` gate,
licence-retry probe, CMake soname/env parity; gate needles
Makefile 28 / CMake 23). Stub success compile with real
licensed qcc + real pinned pair remains unexercised;
`make qnx` / `-DMDECK_QNX=ON` refuse. Record:
`docs/phase19-integration.md`.

## 10. Phase 19 FINAL INTEGRATION (2026-12-14)

Canonical installable candidate is **9.3.17-rc1** slim
(conditional, 8,913,996 B/120, sha256 `c5b2379d…03bb`) +
full (personal-only, 18,689,911 B/215, sha256
`51050b30…25e`), both UNSIGNED; car-proven 0/11,
MDeck-native QNX **0/15**. Fix2-cycle RCD19-04/05 logic
fixes patch-bumped host RC to 19.0.1-rc1; native gate
needles unchanged (Makefile 28 / CMake 23). Stub success
compile with real licensed qcc + real pinned pair remains
unexercised; `make qnx` / `-DMDECK_QNX=ON` refuse.
Record: `docs/phase19-integration.md` (FINAL section).

## 11. Phase 20 Team 3 (2026-12-14, source only)

Canonical installable candidate remains **9.3.17-rc1** slim
(conditional, 8,913,996 B/120, sha256 `c5b2379d…03bb`) +
full (personal-only, 18,689,911 B/215, sha256
`51050b30…25e`), both UNSIGNED; car-proven 0/11,
MDeck-native QNX **0/15**; no dist rebuild or version bump
in this team (coordinator integration owns both). Host-side
closures: nm gates (Makefile nm-gate + qnx-stub, CMake
`nm_gate.cmake`) now refuse weak-undefined (`w`) `mdeck_`/
`mw_`/`__aeabi_*` symbols -- a weak reference previously
passed every gate (MDeck-added safety; OwlDrive
`tools/build.sh:91` prints the aeabi count only); porter
evidence forbidden-source wording matches case-insensitively
(capitalised "Downloaded copy from the maintainer's HU" previously
passed) and the host Go version is a bounded token
(go1.27.3.1 no longer reads as go1.27.3). Gate needles
unchanged in count (Makefile 28 / CMake 23; the aeabi
needle now pins the `[Uw]` shape). Stub success compile
with real licensed qcc + real pinned pair remains
unexercised; `make qnx` / `-DMDECK_QNX=ON` refuse.
Record: `docs/phase20-team3-framework.md`.
