# Phase 10 — Team 3 framework: installer/bundle refinement

2026-12-14. PC only, nothing on the car, no push, licences
preserved, full write-capable payload unchanged. **Dist bundle NOT
replaced**: `installable-routes/dist/mdeck-suite-9.2.1-rc1.zip`
(19,428,697 B, sha256 `19f3ed31...70a63`) is untouched; the
coordinator integrates the next version bump. Rebuilding with
Phase 10 code intentionally does not reproduce that hash
(installer.py + INSTALL.md + manifest metadata changed):
full candidate built to /tmp = 19,432,376 B (+3,679), 181 entries,
verify 0 problems. Do not ship a /tmp build under the 9.2.1-rc1
name.

## Bundle size / startup (measured, not estimated)

Full bundle anatomy (compressed / raw): apps 9,370,976 /
67,528,423; optional-launcher 4,634,548 / 34,732,716;
tune-options 2,769,140 / 15,142,802; optional-airplay 1,311,597
(+468,210 GPL licences/source); optional-extras 825,107. Raw
total 127,597,041 B, of which `.pak` files are 111,558,260 raw ->
9,199,322 compressed. Default installed footprint on the HU is
67,528,423 B / 94 files; largest apps MService 12,848,185,
MLaunch 12,836,405, MTools 10,981,525, HealthOwlFS 1,922,195.

Implemented: `build_bundle.py --groups apps` slim default-only
bundle = **9,407,285 B, 104 entries (-51.6%)**, verify clean,
AirPlay GPL material excluded with its group (NOTICE adapts).
Optional groups remain available in the full build; nothing is
dropped from the product, the first parked session just does not
need to carry 10.0 MB of optional payload.

Measured and rejected: ZIP_STORED for inner `.zip` entries would
*add* 178,575 B (deflate-9 still wins); deduping the 10 copies of
`dash-screen-qnx` via an installer pool would save ~312 KB
compressed (1.6%) at the cost of a new manifest format and
expand-on-install risk — not worth it. Deflate level 9 kept
(level 6 saves ~5x build CPU but costs ~3-4% on `.pak`).

Installer startup: dry-run previously decompressed + hashed all
127.6 MB into memory (1.11 s). Now planning reads only the
manifest and hash-verifies exactly the selected payload
(selection-scoped `load_bundle(prefixes=...)`): dry-run 0.53 s,
and a tampered *unselected* optional file no longer blocks a
default install (builder `verify()` still hashes everything).

## Installer UX logic polish (`installable-routes/installer.py`)

- **Staged rollout** `--only FOLDER` / `--exclude FOLDER`
  (repeatable/comma-separated; unknown folder or empty selection
  refuses by name). Motivation below: every manifest is
  `autoStart=yes`, so load proof is the iDrive restart with all
  selected apps loading together. Recommended: default minus
  HealthOwlFS -> restart -> `--only HealthOwlFS` -> restart ->
  optional groups one at a time.
- **Journal-first install**: journal written atomically before any
  folder moves (previously written last — a mid-install crash left
  replaced folders in backup with no journal and no rollback
  path). Rollback tolerates partial state (added folder missing,
  replaced folder not yet moved) and removes the journal, so the
  backup is reusable. Pre-existing `backup/<Folder>` refuses
  instead of nesting via `shutil.move`.
- **Verify-after-install**: installed files re-hashed against the
  manifest before success (stamped gateway-ip.txt checked for the
  pinned value; Owl `auto` file hash-checked).
- **Dry-run diff**: sorted by connector (REPLACE rows previously
  trailed the ADD list), per-app file count/bytes/gateway mode,
  total bytes, autoStart warning, HealthOwlFS early-beta and
  MStrobe gates-OFF warnings, selected-hash verification line.
- **Refusals added**: loopback/broadcast gateway, selected folder
  existing as a non-folder, duplicate foreign connector holders
  both named (previously the second overwrote the first in a
  dict), size mismatch in addition to hash mismatch.

## HealthOwlFS load-risk reduction (`installable-routes/elf_audit.py`)

New pure-stdlib ELF32 audit (dynsym + symbol versions + DT_NEEDED
+ RPATH/TEXTREL/SONAME), wired into builder `verify()` as a hard
gate and host-tested against the shipped bundle; results match
readelf exactly. Findings vs the W20204I/V20153I-proven
CalgonDD+iDriveDeck payload union:

- `libHealthOwlFS.so`: 107 undefined symbols, **zero novel
  framework/PluginApp symbols**. Novel = `chmod` (plugin
  self-chmods fsrender, OwlDrive `src/fs_session.h:48`; the HU
  may have no chmod binary, `car_install.py:324`) +
  `getpeername@libsocket.so.2` (same versioned libsocket every
  other bundle binary uses). DT_NEEDED identical in shape to
  CalgonDD plugins (framework pair, libm/libsocket/libstdc++/
  libc), SONAME correct, no RPATH, no TEXTREL, ARM EABI5.
- `libExhaustOwl.so` (extra 118): same, 102 undef, same 2 novel.
- `fsrender` (separate EXEC, runs only when HealthOwlFS opens):
  71 undef, novel = 14 `screen_*` (libscreen.so.1, car-supplied)
  + `system`. This is the real novel surface and it is *not*
  dlopened at restart.
- Slim-bundle audit exposed three more plain-libc symbols
  (`pthread_attr_setdetachstate`, `__div0`, `dup2`) that optional
  groups had been covering in the union; they are now in the
  fixed allowlist with justification, so the gate is stable
  across bundle compositions. Any future novel symbol fails
  `verify()` until audited — that is the point.
- All 19 manifests are `autoStart=yes` (test-pinned). Previous
  docs said "first open is the proof" — wrong; corrected in
  INSTALL.md generation, installer warnings and
  `docs/installable-routes.md`. Load on W20204I remains
  **unproven** (vtable/behaviour differences are invisible to
  symbol audit); staged rollout is the mitigation, the staged
  restart is the proof.

## Install instructions accuracy (generated INSTALL.md)

Fixed against the actual bundle: connector wording (default
260-270, optional 271/272/274, extras 105/112/118, 273 absent —
was "260-274"); gateway-ip.txt Owl `auto` exception (was "each
folder rewritten" / "write the real IP into each", contradicting
installer behaviour and upstream default); autoStart restart =
load proof + staged sequence; chmod caveat + fsrender
self-chmod; per-bundle group list and default installed bytes;
journal/rollback semantics. Manifest now also carries per-app
`bytes`, `weight`, `autostart`, `gateway_mode` and bundle
`groups`, cross-checked by `verify()` (old bundles without the
fields still verify).

## QNX native route — precise next steps

Unchanged blocker: licensed SDP 6.5 (see
`docs/qnx-host-options.md`; no price/entitlement invented).
Once an SDP host + the maintainer's framework pair exist, in this order
(each step: host tests -> QNX build -> nm gate -> `elf_audit`
novel-symbol gate vs the proven union -> staged `--only`
install -> restart proof -> rollback rehearsal):

1. `qcc -V` licence gate; framework pair hashes must equal the
   W20204I/V20153I pair in bundle-manifest.json before linking.
2. MStrobe gates rebuild (`MSTROBE_GATES=1`, upstream source,
   one flag): smallest diff, removes the gates-OFF parked-only
   discipline dependency.
3. Native Codes 264 (36-ECU registry + scan from
   `mdeck/registry.py`/`scan.py`/`workers.py`): removes the
   HealthOwlFS early-beta dependency entirely.
4. Twin-DME bank-balance gauges 260; then 273 Updates (signing
   design in `docs/signed-updates.md`); then MDeck UI/launcher
   274. AirPlay/tune-vendor/RoadJet decisions remain the maintainer's and
   are independent of the SDP route.

`framework/native/Makefile` `make qnx` already encodes the
flags/gates and refuses cleanly without qcc/framework libs;
that refusal is still the correct result on this box.

## Tests

- `framework/tests/test_phase10_framework.py`: +14 (staged
  rollout, unknown/empty selection, journal-first partial-crash
  rollback + backup reuse, backup collision, file-not-dir,
  duplicate foreign holders, gateway refusals, selection-scoped
  loading incl. tampered unselected/selected, diff ordering/
  warnings, gateway stamping + exec bits, ELF audit vs shipped
  bundle, autoStart pin, audit catches bogus DT_NEEDED, builder
  group validation, verify runs ELF audit).
- `framework/installable-routes/test_bundle.py`: 11 -> 14
  (+ELF audit clean, +autoStart, +staged exclude/only Health
  against the real dist bundle).
- Final run 2026-12-14: `./ci.sh` exit 0 (572 discover tests at
  run time, incl. parallel Phase 10 teams' additions; +14 are
  this team's), bundle suite 14/14 OK. Dist sha256 re-verified
  unchanged `19f3ed31...70a63`.

## Risks / open items

- Symbol audit cannot prove vtable layout/behaviour on
  W20204I; HealthOwlFS load stays early-beta until the staged
  restart. fsrender/libscreen behaviour on 1440x540 likewise.
- Slim bundle is a build option, not yet the canonical artifact;
  coordinator decides slim-vs-full for the next version and
  whether optional groups ship as a second zip.
- `/tmp` candidate builds carry version string 9.2.1-rc1 (code
  predates the bump); they must not be installed or renamed as
  that release.
- HU free space for the 67.5 MB default footprint is unverified
  until the parked inventory step.
