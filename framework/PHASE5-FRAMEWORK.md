# Phase 5 — Team 3 framework: build-system realism

Local only: nothing on the car, no public push, no authors contacted.
Pins: CalgonDD v1.8.9, iDriveDeck 9c947a55, OwlDrive v2.34. MIT cores
preserved; AirPlay GPL separate/excluded; NBT-AAD PolyForm untouched,
never staged; iDriveDeck rebuild-from-source, never redistribute
packages; no BMW/QNX proprietary libs bundled; read-only default,
writes gated, `--apply` refused everywhere.

Compilers verified on this box: gcc/cc 13.3.0, clang 23.1.8, Python
3.12.3, make 4.3, cmake 3.28.3. No qcc/QNX SDP, no Go.

## 1. native/ — QNX scaffolding + portable C logic
Makefile + CMake, host-stub and QNX modes. Flags mirror upstream
(triple-check table with file:line citations in `native/README.md`):
qcc variants `4.4.2,gcc_ntoarmv7le[_gpp]`, C99/gnu++98, `-Wall
-Wextra -Werror`, iDriveDeck `-mno-unaligned-access`/`-D_QNX_SOURCE`,
OwlDrive visibility-hidden + `--exclude-libs,ALL`, soname,
`--allow-shlib-undefined`, nm gate adapted from iDriveDeck's `bd_`
pattern to `mdeck_`, `MSTROBE_GATES=1` compiled in. QNX mode refuses
cleanly without qcc/licence/framework libs — that refusal is the
correct result here. **QNX compile remains impossible on this box
and is not claimed.**

Portable C99 (`mdeck_logic.c`, no QNX/BMW headers): read-only
allowlist, vehicle gate, twin-DME bank balance, connector/action
arithmetic, HSFZ reply classification. 1,552 shared vectors run
through C (gcc and clang) and Python with exact line parity
(allow 1,039 / bal 236 / alloc 125 / reply 117 / gate 18 / config 13
/ bal_reset 4). Plugin stub: sole export `pluginAppInfo`, soname
verified, no undefined `mdeck_*`.

## 2. installer-core/ — GUI-ready core
Toolkit-free `InstallerCore` returning structured JSON results +
progress events; CLI is a thin renderer; `screen_state()` binds to
phase-4 mocks 14–20. Session state machine, out-of-order refusals,
measured-or-null backup sizes, gate screen (train/tune/AirPlay-GPL/
NBT-AAD/apply/QNX-payload), `apply_to_car` refused.

## 3. release/ — reproducible packaging rehearsal
Versioned bundle builder, NOTICE bundle generated from payload
policy + pins, sha256 hash manifest, deterministic zip (sorted,
1980 timestamps, fixed attrs): build twice → byte-identical,
hashes equal (proven in tests). Builder and verifier both refuse
GPL/PolyForm/binary/framework payloads, traversal, symlink entries,
app-folder extras, forged NOTICE/policy/pins/class-counts
(A=0 B=12 C=1 E=2).

## 4. Security review — bugs found and fixed (regression-tested)
Existing modules touched only for these bugfixes:
- `installer.verify_staging_tree`: symlinked staging root verified
  `[]` standalone → refused; extra empty directories verified clean
  (files-only hashing) → directory shape checked.
- `installer.snapshot_tree`: `names=["../outside"]` hashed outside
  the root; symlinked base was followed by rglob → single-component
  names, symlinks recorded never followed.
- `installer._check_local`: exact `/var` slipped past `/var/` prefix.
- `installer._write_journal`: tmp write truncated through a planted
  hardlink → unlink + `O_CREAT|O_EXCL`.
- `lease.GatewayLease`: NaN clock made `until=NaN`, heartbeat never
  yielded → broken clock refuses/steps aside; non-list inbox guarded.
- `installer-core` CLI: publish-local staged before validating
  plugins/backup → validate first, no partial side effects.
Adversarial coverage: crafted journals (foreign/traversal/duplicate/
subset), symlink swaps at publish, lock symlink, payload traversal
batch, staging/journal/manifest mutation fuzz (1,500+1,500+2,000),
allowlist fuzz 20,000, HSFZ parser fuzz 5,000 streams (only the
read-only request ever sent). Foreign byte-identical throughout.

## Counts
30 new phase-5 Team-3 tests (`test_phase5_native.py` 6,
`test_phase5_installer_release.py` 10, `test_phase5_security.py` 14).
`./ci.sh` exit 0 at phase-5 run (347 tests total incl. parallel
teams' additions on top of phase-4 293; total moves as they land). Coverage (stdlib trace,
full suite): `mdeck/` 96.1% (3408/3546, incl. parallel bench/
guardrails modules), `installer_core/` 83.5% and `release_core/`
89.3% measured before the final CLI-flow test was added.

## Unverified (honest)
QNX compile/link/ABI and RHMI plugin C++; DescFile exact schema;
on-car paths/permissions/restart; HU→ZGW reachability; GUI itself
(core + mock binding only); signed updates/tune vendor/AirPlay
decisions; S63 scalings. Nothing installed, nothing pushed.
