# MDeck Suite 7.0.0-rc1 — release-candidate rehearsal (Phase 7)

Host/synthetic evidence only. **Nothing was installed on a car, no
public push, no author contact, no Windows exe executed.** The
bundle contains generated manifests/descriptors/notices only:
payload classes A=0 B=12 C=1 D=0 E=2, no QNX binary exists yet
(`QNX-PORT.md` s6 lists the exact blockers).

## Version justification

6.0.0 was the Phase 6 rehearsal bundle. **7.0.0-rc1** is the
Phase 7 release-candidate rehearsal: major bump for the RC gate
(complete licence bundle, install-from-bundle proof, canonical zip
encoding verification), `-rc1` suffix load-bearing — no QNX
payload, UNSIGNED, not installable on a car, never to be presented
as a final 7.0.0. `bundle.RC_VERSION` is the single source; the
release CLI `build` defaults to it.

## Bundle (exact)

| Field | Value |
|---|---|
| Version | `7.0.0-rc1` |
| File | `mdeck-7.0.0-rc1.zip` (built to `/tmp` for rehearsal; rebuild any time) |
| Size | 33,447 B |
| sha256 | `f56f150a15b493cd87f5d3f9307be1b03c1d4c2054e9d166b7caed2cec885a53` |
| chain_root | `bd87fb48da630ef8d7cad533952fb40b174a867d458bee827d6450303a06f328` |
| Entries | 64 (63 manifested files + `bundle-manifest.json`, 20,529 B, sha256 `780cbe89daa10746832e1c44312307d53ce686e84309f4efbe6955881b1a06f9`) |
| Signed | **false — UNSIGNED.** sha256 hash-chain (format 2) proves internal consistency/tamper-evidence against the manifest only, **not authenticity**. No signing key exists and none is invented; a forged `signed: true` is refused. Trust requires comparing the bundle sha256 / chain_root above through a trusted out-of-band channel. |
| Reproducibility | Byte-identical across in-process builds and two subprocesses with `PYTHONHASHSEED=1` and `42` (pinned by test, incl. the sha256 above as a tripwire). Sorted entries, 1980-01-01 timestamps, fixed attrs, deterministic JSON, per-entry deflate level 9. Same-zlib assumption stated: verify recomputes canonical level-9 deflate bytes. |

Build/verify:

```sh
cd framework/release
python3 -m release_core.cli build --out /tmp/mdeck-7.0.0-rc1.zip
python3 -m release_core.cli verify --bundle /tmp/mdeck-7.0.0-rc1.zip
```

## Licence bundle (complete, in-zip `licenses/`)

| Entry | Bytes | sha256 |
|---|---:|---|
| `licenses/MIT-CalgonDD.txt` | 1,277 | `a8541b5e977845008c5f3afd10783b2d429d0dd7d463041259bb6ae2c70a4267` |
| `licenses/MIT-iDriveDeck.txt` | 1,078 | `24df2844c820d956a289637d518974a2baf1dedbebf2d6973307f8be999f6b81` |
| `licenses/MIT-OwlDrive.txt` | 1,086 | `9895d11ddfe52a9ab9f486f0f29b7f4ffefe3b8ea3f9aa8474108b4741a9397d` |
| `licenses/OFL-Barlow.txt` | 4,376 | `10b0e6bb43166a50fbe7cde2895bd7f703738a5da843acb5c97c95dc9ea26817` |
| `licenses/NOTICE-GPL-AirPlay-excluded.txt` | 610 | `05519c98137d575ec8fccd64247a8b05f0ca697c0707ec249759d63af81d25ee` |
| `licenses/NOTICE-PolyForm-excluded.txt` | 488 | `1639584022e8e6e32811e233aa21987c22a70f33ce5f8fc80c68432c60cad1ae` |
| `NOTICE.txt` | 3,739 | `69a7d490fc7571ffc1ac987921e1589c9f1317ab3c3cf30775f96310ee1feac7` |

Full MIT texts at pinned copyright lines (CalgonDD + ID6 Apps
contributors + cauliflowermossgrape; iDriveDeck MIT in
`source/LICENSE` only, rebuild-from-source, `packages/*.zip` never
redistributed; OwlDrive DDS Performance + ID6 Apps attribution).
Barlow OFL 1.1 text retained (Copyright 2017 The Barlow Project
Authors); **no font file ships**. AirPlay GPL-3 receiver excluded,
connector 271 notice-only, ships separately with source or not at
all. NBT-AAD PolyForm excluded, Required Notice retained, never
staged/touched. `licenses/` is builder-reserved: forged/extra
licence entries are refused at build and flagged at verify.

## Install/rollback rehearsal FROM the packaged bundle

`release_core.rc_rehearsal.run_rc_rehearsal` (CLI `rehearse`):
staging is extracted byte-for-byte from the verified zip (each
file hash-checked against `bundle-manifest.json`), never
regenerated from the source tree; only planner/allocation logic and
the synthetic-HU fixture materialiser are shared with the Phase 4
demo. Verified run, `fixtures/both-collisions.json` (27 plugins):
plan add 12 (connectors 260-271) / retire 21 / not-touch 6
(foreign `NBT-AAD`, `NBTApps` with nested binaries); stage 12 apps
/ 47 files from bundle; publish+verify; rollback to exact
pre-state; crash after 23/33 moves, journal recovery (idempotent)
to exact pre-state; republish; final rollback to exact pre-state.
12 checks, foreign byte-identical at every step including
mid-crash. Also rehearsed: crash_after 0/21/32 and clean-car
fixture. Refusals proven: tampered bundle (nothing created), wrong
train (`NBTevo_Y21432J`), foreign squatter fixture, non-empty
workdir, head-unit path workdir, missing bundle/inventory, crafted
non-allocation plan, `--apply` exit 2 on build/verify/rehearse.

## Security / fuzz final sweep

Phase 6 in-suite fuzz: seed 20261214, 2,000 random-byte parser
cases + 500 accent-parse cases. Phase 7 sweep is bigger in every
category, two seeds:

- **Ad hoc sweeps, seeds 20261215 and 20261221: 176,000 cases
  each, 352,000 total, 0 bugs after fixes** (second seed run as
  the early-finish soak cycle, identical category counts) — read-only allowlist 60,000 (exact-8 only), HSFZ frame
  streams 12,000, manifest parser 6,000, scan replies 6,000,
  staging-manifest + journal mutations 6,000, bundle mutations
  3,000 (byte flips/truncation/entry+manifest tamper; none verified
  clean), inventory JSON 3,000, fair-lease-queue ops 60,000,
  numeric/guardrail/input 20,000.
- **In-suite subset, seeds 20261216-20261220: 85,150 cases**
  (`tests/test_phase7_rc.py`) — allowlist 30,000, manifest 3,000,
  inventory 1,500, HSFZ 6,000, scan replies 3,000, bundle
  mutations 250, staging 400, journal 1,000, lease-queue 30,000,
  numeric 10,000. Scaled down only where verify cost dominates
  (bundle/staging verify); the ad hoc sweep above is the full run.

Bugs found by the sweep and fixed, each with a regression test:
1. `verify_staging_tree` crashed `TypeError` (unhashable) on
   `apps[0].name = []` instead of returning problems.
2. `verify_bundle` raised `NotImplementedError` ("zip file
   version 22.5") on a mutated central-directory version field.
3. Single-byte tamper in local headers, central disk/external
   fields, EOCD counts/disk, and deflate padding bits verified
   clean (zipfile reads central directory only). Verify now walks
   local + central headers and EOCD raw fields and recomputes
   canonical level-9 deflate bytes; sampled flips (every 97th byte
   + all header/EOCD bytes, 1,335 flips) all refuse, none raise.
4. Builder deflate was silently level 6: `ZipFile(compresslevel=9)`
   is ignored by `writestr(zinfo)`. Now per-entry `compresslevel=9`
   (bundle 33,513 B → 33,447 B at RC content).

Soak (sim only): 200 full 36-ECU scans identical pattern
(31 ok / 2 faults / 1 refused / 2 no-answer); 20 TCP HSFZ-mock
scans 36 ok; lease contention 16 threads x 200 attempts, max 1
holder (254 grants / 2,946 busy, split varies, invariant does
not); fair queue 32 collectors x 50 rounds exact FIFO.

## Performance (this box, Python 3.12.3, method + caveats)

| Measurement | Result | Method / caveat |
|---|---|---|
| Scan sim, in-process | mean 0.360 ms, median 0.315, min 0.290, max 0.691, stdev 0.082 (n=200) | Simulated ECUs, no I/O. Car scans are timeout-dominated; this predicts nothing on-car. |
| Scan sim, TCP HSFZ mock | mean 4.859 ms, median 4.921, min 4.080, max 6.124, stdev 0.534 (n=20) | Loopback mock gateway, healthy 36-ECU fixture, TCP_NODELAY. Loopback only. |
| Lease contention | 16x200 attempts in 0.2256 s, max holders 1 | Real bind mutex on ephemeral port (never 42861); UDP nudge delivery still sandbox-EPERM, injected-inbox simulated. |
| Bundle build | mean 5.540 ms, median 4.961 (n=20) | In-process `build_bundle`, tmpfs/overlay disk, warm cache. |
| Bundle verify | mean 12.869 ms, median 12.738 (n=20) | Includes canonical rebuild + header walk + deflate recompute (Phase 7 hardening cost). |
| Stage from bundle + verify | mean 27.619 ms, median 26.364 (n=20) | Includes bundle verify + extraction + staging verify. |
| Verify staging alone | mean 8.196 ms, median 8.172 (n=20) | 12 apps / 47 files. |

All timings are single-box host numbers for regression spotting,
not car or QNX predictions.

## Tests / coverage / native parity

Final: **478 tests OK** (462 Phase 6 + 16 Phase 7 in
`tests/test_phase7_rc.py`), `./ci.sh` exit 0 and independent
`unittest discover` 478 OK. Coverage re-measured at 478 tests
(stdlib trace, `COVERAGE.md`): `mdeck/` **4485/4739 = 94.64%**,
`release_core/` 675/746 = 90.48%, `installer_core/` 880/927 =
94.93%, grand total 6040/6412 = 94.20%. This replaces the stale
96.1%-at-347-tests figure; the percentage drop is denominator
growth, not removed tests.

Native parity re-verified personally: `make -C native test` in a
temp copy under gcc 13.3 and clang 23.1.8, **2,839 vectors** each,
outputs byte-identical (`cmp` clean), vector-output sha256
`27d37da36f868d0fd4d0fa0ec3955c010aa421700b8e551f8b79f582438c8f4d`
(same as Phase 6). Python-side parity is asserted in-suite.
`make -C native qnx` refuses (no qcc) — correct, not a failure.

## QNX blockers remaining

Licensed QNX SDP 6.5 + `qcc` 4.4.2; porter-supplied HU framework
pair (+ runtime sonames, PIC libgcc, `libscreen.so.1` if renderer),
never bundled; Go 1.27.3 for installer port; parked-car evidence
(PASS-SCAN, foreign inventory/weights, touch, DID/DA2E/FLM01,
DescFile schema, on-car paths/restart); the maintainer decisions (AirPlay,
RoadJet, tune vendor, signed updates, hero). Detail:
`QNX-PORT.md` s6. DID scalings, FLM01 map and voltage thresholds
remain UNVERIFIED design values. Bundle authenticity remains
UNSIGNED/out-of-band only.

## Phase 9 addendum — 9.0.0-rc1 superseded as current bundle (see Phase 10 addendum below)
7.0.0-rc1 above is historical and must not be reused. Then-current
default (`bundle.RC_VERSION`) then: **9.0.0-rc1**, 35,732 B, sha256
`46b4a482794513a0bbe12bb526d4103541222df3c236dea0b8b5e6fc6c82bd0a`,
chain_root `10e710887baa354d1b03c5bd186c04d450ca0b4be7fba8061b6ee0046bc62037`,
65 entries (canonical `writeops-manifest.txt` added), UNSIGNED,
classes A=0 B=13 C=1 D=0 E=1. Write-capable sequences
built+mock-tested and staged for all connectors 260-273 (271
AirPlay GPL notice-only); installable still 0% (no QNX payload).
Pipeline: `python3 -m release_core.cli pipeline --inventory
../fixtures/both-collisions.json --workdir /tmp/mdeck-p9`.

## Phase 10 addendum — 10.0.0-rc1 supersedes as current bundle
9.0.0-rc1 above is historical and must not be reused: Phase 10
audit-D logic fixes changed the writeops manifest text, so the
bundle bytes changed and the version bumped with them. Current
default (`bundle.RC_VERSION`): **10.0.0-rc1**, 35,759 B, sha256
`b88e2da5581fc210dda077ee04c1951ddf4dc2804da3e05d1b8e95fae69770f1`,
chain_root `cfd6a1511b876c7c0d0fcc77facf70d816d3b7da28c3a9466eca988647ac9f32`,
65 entries, UNSIGNED, classes A=0 B=13 C=1 D=0 E=1,
`simulate_all()` = 41 checks. Pipeline refuses 7.0.0-rc1 and
9.0.0-rc1 reuse. Installable on a car still 0% from this bundle
(no QNX payload); the installable candidate is 9.3.0-rc1
slim/full (`framework/installable-routes/dist/`).
