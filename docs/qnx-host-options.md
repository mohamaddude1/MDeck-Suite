# QNX host options for the maintainer — honest routes, costs, risks (Phase 9)

2026-12-14. Sources: **only** the upstream clones in `repos/`
(CalgonDD `e1c34a2`, iDriveDeck `9c947a5`, OwlDrive `13c2ecd`) and
local docs (`framework/QNX-PORT.md`, `docs/payload-map.md`). No web
search, no author contact, no purchases. Anything not in those
sources is marked **UNVERIFIED**. No prices exist in the clones, so
no dollar figure is quoted anywhere below — inventing one would be
a guess.

## What every upstream agrees on (triple-check)

| Fact | CalgonDD | iDriveDeck | OwlDrive |
|---|---|---|---|
| Toolchain | licensed QNX SDP 6.5, ARM GCC 4.4.2 (`source/docs/BUILD.md:3`) | SDP 6.5 Linux x86, `qcc -V4.4.2,gcc_ntoarmv7le` (`source/docs/BUILD.md:17-19`) | "REAL QNX SDP 6.5 toolchain (qcc) — same compiler BMW used, ABI-exact" (`tools/build.sh:2-4`) |
| Env | `/opt/qnx650`, `QNX_HOST/TARGET/CONFIGURATION` (`native/build.sh:4-6`) | same (`native/build.sh:4-6`) | same (`tools/build.sh:16-18`) |
| Framework pair | private `libAppFramework.A.so` + `libCoreFramework.A.so` in `native/frameworks/`, do not redistribute (BUILD.md ARM payload §1) | copy from head unit over SSH `/opt/hmi/ID5/lib/…`, split-node via Qnet `/net/hu-omap/fs/sda0/…` (BUILD.md §2) | `work/hu_libs/lib{App,Core}Framework.A.so` copied to build tree (`tools/build.sh:31`) |
| Runtime libs | optional `NBTEVO_RUNTIME_DIR`: `libm.so.2`, `libsocket.so.3`, `libstdc++.so.6`, link inputs never payload (BUILD.md §3) | same, from authorized unit/reference image (BUILD.md §2) | PIC `libgcc.a` from SDP for `__aeabi_*` (`tools/build.sh:33`); `libscreen.so.1` from HU dump for renderer (`tools/build.sh:113`) |
| Licence gate | builder hard-exits without qcc (`tools/build_native.py:13-20`) | "legitimately licensed" (`AgentReadMe.md:24`) | `qcc -V` or exit "not found/licensed" (`tools/build.sh:132`); licence check sometimes fails once, retry x3 (CalgonDD `native/mtools/build_mtools.sh:23`) |
| Host tests w/o SDP | POSIX gcc + Python, loopback simulators (BUILD.md Host tests) | C compiler + Make + Python, "no car or BMW files needed" (BUILD.md:3-8) | host test mains in `src/*_test_main.c` |
| Filesystem trap | Win32 linker rejects spaces in framework paths; builder copies pair to relative link-inputs (BUILD.md §2) | — | 32-bit QNX tools cannot read drvfs `/mnt/c` (EOVERFLOW); sync to native FS (`tools/build.sh:7-9`) |

How the authors actually build, in one line each: CalgonDD —
`build_native.py` + `stage_payload.py --check` + Go Windows installer
with embedded payload; iDriveDeck — `native/build.sh` + Pillow
resources + Go desktop installer, payload regenerated from packages;
OwlDrive — `tools/build.sh` syncs sources to `/opt/qnxbuild` on
WSL-native FS, builds per-app `.so` + diagbridge + fsrender, prints
aeabi/export counts per app. All three: **SDP 6.5 + framework pair
from a head unit they own**. None documents a free/legit shortcut.

## Options for the maintainer

### A. Licensed SDP 6.5 via QNX (the upstream-documented route)
iDriveDeck BUILD.md:17-36 is the only acquisition guidance in any
clone: obtain installer + licence "through QNX or another source
authorized to provide them"; check existing entitlement via myQNX /
QNX Download Center (legacy products listed); if unavailable, ask
QNX licensing whether SDP 6.5 + compiler can legitimately be
supplied for this use; the advertised 30-day evaluation is SDP 8.0
commercial and "does not establish entitlement to SDP 6.5 or
compatibility with this build."
- Cost: **UNVERIFIED** — no price/terms in clones. Legacy-product
  availability itself is unconfirmed (BUILD.md says confirm).
- Risk: SDP 6.5 is legacy; host OS support, licence server/node
  locking, and whether a personal/non-commercial licence exists are
  all **UNVERIFIED**. SDP 8.0 eval ≠ this build (compiler 4.4.2,
  QNX 6.5 ABI) — do not buy/assume it works.
- Then: framework pair copied from the maintainer's own HU over SSH (parked,
  read-only copy), runtime libs if needed, and the
  `framework/QNX-PORT.md` §6 checklist -- which is a port/build
  checklist, not turnkey: the missing native pieces below still
  have to be built on that host (Phase 12 re-audit R5).

### B. Existing entitlement / workplace / second-hand licence
Check myQNX entitlement first (BUILD.md). Any transfer/second-hand
route: licence transferability **UNVERIFIED**, not mentioned in
clones. employer/work licences: out of scope, do not mix work assets
with this personal build. Cost/risk unknown until QNX answers.

### C. No SDP: keep building host-side (current state, $0)
Host logic is built+mock-tested (write sequences in
`framework/mdeck/writeops.py`, installer shell screens 14-20,
bundle/pipeline rehearsal, native portable C parity), but that
is **not** "everything except the QNX compile": still missing
before any MDeck-native connector exists are the HSFZ transport
+ lease client, RHMI C++ plugin, DescFiles, worker mains,
witness acquisition, history/CBS sequence C ports, accent file
worker, UI/launcher, signing/update and install staging
(native QNX payload 0/15, `framework/native/README.md`).
Host tests upstream also run without SDP.
- Cost: nothing. Risk: installable stays 0%; no `.so` exists.
- This is the correct holding state until A/B resolves or the maintainer
  decides the car-side value is worth the licence hunt.

### D. Prebuilt upstream binaries as-is (not MDeck)
OwlDrive clone carries 13 prebuilt `lib*.so`; CalgonDD/iDriveDeck
installers embed payloads. Using an upstream suite **as its author
ships it** needs no SDP — but it is not MDeck: connectors collide
(243-248), OwlDrive W20204I is early-beta in its own installer,
iDriveDeck `packages/*.zip` must never be redistributed (MIT in
`source/` only), CalgonDD embedded payload is not the renumbered
MDeck binary. Renaming/repackaging prebuilts as MDeck = licence +
honesty failure. **Not recommended** as an MDeck route; installing
an upstream app unchanged is the maintainer's separate decision, parked-car
gate still applies.

### E. Cross-compile approximation (clang/gcc ARM, header shims)
OwlDrive explicitly rejects this: "not a clang approximation. No
header shim (real QNX headers), no soname-only stubs, no soft-FP
workarounds (real libgcc)" (`tools/build.sh:2-4`). No clone
documents a working shim build. ABI/vtable/exception-model risk on
a head unit that must not boot-loop; framework pair still needed as
link input. **UNVERIFIED and upstream-discouraged** — listed only
so the option is consciously closed, not rediscovered later.

### F. Someone else builds it (author/community/contractor)
Not pursued: task constraint is no contacting authors. Any future
route here needs the maintainer's explicit go-ahead, source+licence hygiene
(MIT notices, AirPlay GPL separate, NBT-AAD untouched), and the
builder's own SDP/framework inputs. Cost/risk **UNVERIFIED**.

## Recommendation (for the maintainer to decide)
1. First, free check: myQNX entitlement / Download Center legacy
   listing (option B/A step 1). No purchase without QNX confirming
   SDP 6.5 + ARM GCC 4.4.2 can be legitimately supplied, terms and
   price in writing.
2. Do not buy SDP 8.0 eval expecting compatibility — upstream says
   it does not establish it.
3. Meanwhile option C continues: host-side logic built and
   mock-tested, so an SDP host, if it arrives, starts from that
   contract -- but it is a build of the missing native pieces
   listed in option C plus compile + parked-car verification
   (`QNX-PORT.md` §6), not a compile-only step.
4. Framework pair acquisition is a parked, read-only SSH copy from
   the maintainer's HU when/if needed — never bundled, never redistributed.

## the maintainer decisions needed
- Pursue QNX licensing enquiry (A) or park at host-only (C)?
- If A: personal licence budget ceiling (price UNVERIFIED until
  QNX quotes) and acceptable host setup (Linux x86 / WSL native FS).
- AirPlay GPL in/out, tune vendor identification, hero artwork —
  unchanged from earlier phases, independent of SDP route.

## Phase 10: precise native-build order once SDP exists

Full record `framework/PHASE10-FRAMEWORK.md`. Order by
risk-reduction per diff size, each step gated by host tests ->
nm gate -> elf_audit novel-symbol gate vs the W20204I-proven
union -> staged `--only` install -> restart proof:
(1) qcc -V + framework-pair hash check vs bundle-manifest.json;
(2) MStrobe rebuild with MSTROBE_GATES=1 (one flag, upstream
source); (3) native Codes 264 (36-ECU registry/scan; removes
HealthOwlFS early-beta dependency); (4) twin-DME gauges 260;
(5) 273 Updates + signing; (6) MDeck UI/launcher 274.
Until then the slim bundle + staged rollout is the installable
route and needs no SDP. SDP cost/entitlement remains UNVERIFIED;
do not buy SDP 8.0 expecting 6.5 compatibility.

## Phase 11: evidence re-check + porter checklist (Team 3)

Evidence re-verified 2026-12-14 against the same clones (no web,
no authors, no purchases): CalgonDD `source/docs/BUILD.md:3`
(licensed SDP 6.5, ARM GCC 4.4.2, private BMW frameworks);
iDriveDeck `source/docs/BUILD.md:17-40` (SDP 6.5 Linux x86,
`qcc -V4.4.2,gcc_ntoarmv7le`, myQNX/Download Center entitlement
check, ask QNX licensing, 30-day evaluation is SDP 8.0 and does
not establish SDP 6.5 entitlement/compatibility); OwlDrive
`tools/build.sh:2,35-36,132` (real SDP 6.5 qcc, licence check
exits). Nothing in the clones prices any route: cost remains
**UNVERIFIED** for A/B/F, $0 for C, and E stays
upstream-discouraged. No route changed status in Phase 11; the
installable route (9.3.2-rc1 slim/full, renumbered upstream
payloads) still needs no SDP.

What Phase 11 changed for a future porter:

- Signing is no longer design-only on the host: Ed25519
  keygen/sign/verify is implemented and rehearsed
  (`framework/signing/mdeck_sign.py`, RFC 8032 vectors,
  installer verify-only copy). The QNX 273 Updates port is
  verify-only against the same envelope
  (`bundle`/`bundle_sha256`/`manifest_sha256`/
  `release_counter`) and the same test vectors; it must pin
  the maintainer's real public key, which does not exist yet. Current
  bundles remain UNSIGNED.
- Installer trust checks a porter must not weaken: external
  sha256 or pinned-key signature before staging, format-2
  chain, pinned car/framework pair, exact app/file allowlists,
  foreign-holder scan incl. non-canonical XML, journal
  identity + validated-before-delete rollback.

Porter checklist (once SDP 6.5 + framework pair legitimately
exist; order is the Phase 10 native-build order, each step
gated):

1. `qcc -V` shows 4.4.2 gcc_ntoarmv7le licensed; framework pair
   sha256 matches `bundle-manifest.json` `framework_pair`
   (app `085b7f2a...`, core `56705e56...`); mismatch = stop.
2. Host gates green first: `framework/ci.sh` and the bundle
   suite exact counts in `docs/phase11-team3-framework.md`.
3. MStrobe rebuild `MSTROBE_GATES=1` (one flag) -> nm gate ->
   elf_audit novel-symbol gate vs the W20204I-proven union ->
   staged `--only` install -> parked restart proof.
4. Native Codes 264 (36-ECU registry/scan), then twin-DME
   gauges 260, then 273 Updates + Ed25519 verify, then MDeck
   UI/launcher 274. One app per parked restart; foreign
   NbtAad byte-identical and rollback rehearsed before each.
5. Never bundle/redistribute the framework pair, SDP, or
   private-build payloads; AirPlay GPL stays separate/opt-in;
   NBT-AAD untouched. Licence notices travel per folder
   (`MDECK-NOTICE.txt`) as in 9.3.2-rc1.
6. A native build that changes bundle bytes bumps the version
   (never reuse), rebuilds byte-identical on the same
   toolchain, and re-runs builder verify (0 problems) +
   sidecars + synthetic dry-run/install/rollback before any
   car step. Car-proven stays 0/11 and MDeck-native QNX 0/15
   until the parked restart proves each app.
