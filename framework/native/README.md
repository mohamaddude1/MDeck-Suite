# native/ — QNX-port build scaffolding + portable C logic (phase 5)

Host compiler on this box, verified phase 5: **gcc/cc 13.3.0, clang
23.1.8, Python 3.12.3, make 4.3, cmake 3.28.3**. No `qcc`, no QNX SDP,
no Go. So: the portable logic is real C99 compiled and tested here;
the QNX target is scaffolding that **refuses cleanly** until a porter
with a licensed SDP 6.5 + HU framework libs runs it. **Nothing has
been QNX-compiled; no car artifact exists.**

## Layout
- `include/mdeck_logic.h`, `src/mdeck_logic.c` — portable C99, no
  QNX/BMW headers, no I/O: read-only scan allowlist, vehicle gate,
  twin-DME bank-balance monitor (hysteresis/debounce), connector
  weight/action-ID arithmetic, HSFZ reply classification. Mirrors
  `mdeck/f90logic.py` + `mdeck/scan.py` + `mdeck/input.py`.
- `src/plugin_stub.c` — link-shape stub: sole export `pluginAppInfo`
  under `-fvisibility=hidden`; replaced by the real RHMI C++ plugin
  on the QNX port. Never staged.
- `tests/vectors.txt` — 2,843 shared vectors (Phase 17 fix3); `tests/test_native.c`
  prints canonical lines, `framework/tests/test_phase5_native.py`
  generates the same lines from Python and diffs exactly (gcc + clang).
- `Makefile`, `CMakeLists.txt` — host-stub and QNX modes.

## Run
```sh
make -C framework/native test     # host build + nm/soname gates + vectors
make -C framework/native qnx      # REFUSED: no real QNX payload build (0/15)
make -C framework/native qnx-stub # stub link shape only, NOT a payload; refuses without qcc 4.4.2 + pinned pair
cmake -S framework/native -B /tmp/mdeck-native && cmake --build /tmp/mdeck-native
```

## Flags: triple-check vs upstream build scripts
| Choice | CalgonDD v1.8.9 | iDriveDeck 9c947a55 | OwlDrive v2.34 | MDeck |
|---|---|---|---|---|
| C variant | `qcc -V4.4.2,gcc_ntoarmv7le -Wc,-std=c99 -Wall -Wextra -Werror` (`source/native/build.sh:21`) | same + `-include stddef.h -mno-unaligned-access` (`source/native/build.sh:21`) | `gnu99`, no `-Werror` (`tools/build.sh:35`) | strictest: CalgonDD + iDriveDeck additions |
| C++ variant | `_gpp -lang-c++ -Wc,-std=gnu++98` (`build.sh:22`) | + `-D_QNX_SOURCE -mno-unaligned-access` (`build.sh:22`) | `_gpp gnu++98` (`tools/build.sh:36`) | iDriveDeck line |
| Worker link | `worker()` HSFZ+MOST `-lm -lsocket` (`build.sh:32`) | same shape (`build.sh:27`) | diagbridge MOST (`tools/build.sh` bridge) | HSFZ-only (NBT-AAD rule), `-lm -lsocket` on QNX |
| Plugin link | `-fPIC -shared -fno-exceptions --allow-shlib-undefined -soname` (`build.sh:46`) | same shape | + `-fvisibility=hidden`, `--exclude-libs,ALL` (`tools/build.sh:37-38,83`) | all of it; sole export `pluginAppInfo` |
| Post-link gate | — | `nm -D -u \| grep bd_` (`build.sh:115`) | aeabi count + export list (`tools/build.sh:90-93`, print only) | nm gate adapted to `mdeck_`/`mw_`, exact export list, undefined `__aeabi_*` gated (Phase 19, MDeck-added safety); PIC libgcc linked last |
| Licence gate | framework-pair refusal (`build.sh:9-11`) | same (`build.sh:9-11`) | `qcc -V` or exit (`tools/build.sh:132`) | both refusals, in `qnx-check` |
| Strobe gates | `MSTROBE_GATES` default 0 (`build.sh:97-99`) | BEAMer worker | — | gates in logic; macro `=1` consumed by `mdeck_workers.c` `#error` guard since Phase 17 (`=0` refuses to compile, no ungated build) |
| Static helper | `fileops.c -static` (`build.sh:122`) | `fileops.c -static` (`build.sh:47`) | — | porter step (QNX-PORT.md), not host-built |

`-mno-unaligned-access` is ARM-only: host gcc/clang on x86 reject it
(verified), so host mode omits it and QNX mode keeps it — the one
deliberate host/QNX flag difference, besides `-lsocket` (QNX-only)
and the framework libs (porter-supplied, never bundled).

## Unverified
QNX compile/link/ABI, RHMI plugin C++, DescFile exact schema, on-car
paths/permissions, HU→ZGW reachability. See `../QNX-PORT.md` §5.

## Phase 9 workers (2026-12-14)
`include/mdeck_workers.h` + `src/mdeck_workers.c`: write-capable
logic for 260-269 + 272 tune slot where a sendable sequence exists
(clear, flap, strobe actuation, accent/effects/restart,
CBS/history validators, xDrive, tune interlocks) -- not full:
launch/accent are placeholder plans only, tune is placeholder-only
without captured vendor+twin evidence, and there are no native
History/CBS sequence ports (standalone plans fail closed; see
missing list below). Mirrored in `mdeck/workers.py`.
1,411 shared vectors
(`tests/vectors_workers.txt`, 1,052 unique; Phase 17 fix3 +27,
RD17-01 verify-then-restore +26) byte-identical
gcc == clang == Python; gcc ASan+UBSan clean (`make test-asan`;
clang sanitizer runtimes absent on this box). Spec + citations:
`docs/phase9-native-workers.md`, `docs/phase12-fix2-f90.md`
(FLM01 car-proven map + pacing mirrored in native plans;
map tier only, native payload still 0/15).
Built+mock-tested only; no QNX payload, nothing on the car.
Missing for a QNX payload (0/15): HSFZ transport/lease client,
RHMI C++ plugin, DescFiles, worker mains, witness acquisition,
service-history file/marker sequence port, CBS poll sequence port
(Python canonical; native standalone plans fail closed), accent
file worker, UI/launcher, signing/update, install staging.
NBT-AAD via NBTApps is foreign, detection-only: never
installed/updated/removed/renumbered by MDeck; HSFZ-only
diagnostics, no second Android Auto path, no HUD/cluster sender.

## Phase 19 FINAL INTEGRATION note

PIC libgcc/`__aeabi` gate, `qcc -V` licence-retry probe
(never compile/link), CMake runtime-soname links + QNX env
defaults at Makefile parity (gate needles Makefile 28 /
CMake 23). Canonical 9.3.17-rc1 slim/full UNSIGNED;
car-proven 0/11, MDeck-native QNX 0/15. Record:
`../../docs/phase19-integration.md` (FINAL section).
