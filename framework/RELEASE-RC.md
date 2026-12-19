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

## Phase 10 addendum — 10.0.0-rc1 (HISTORICAL, superseded by Phase 12 addendum below)
9.0.0-rc1 above is historical and must not be reused: Phase 10
audit-D logic fixes changed the writeops manifest text, so the
bundle bytes changed and the version bumped with them. Current
default (`bundle.RC_VERSION`): **10.0.0-rc1**, 35,759 B, sha256
`b88e2da5581fc210dda077ee04c1951ddf4dc2804da3e05d1b8e95fae69770f1`,
chain_root `cfd6a1511b876c7c0d0fcc77facf70d816d3b7da28c3a9466eca988647ac9f32`,
65 entries, UNSIGNED, classes A=0 B=13 C=1 D=0 E=1,
`simulate_all()` = 41 checks. Pipeline refuses 7.0.0-rc1 and
9.0.0-rc1 reuse. Installable on a car still 0% from this bundle
(no QNX payload); the installable candidate was then 9.3.0-rc1 slim/full
(then 9.3.7-rc1; now 9.3.9-rc1, FINAL INTEGRATION2
addendum below).

## Phase 12 addendum — 12.0.0-rc1 host RC bundle (HISTORICAL, superseded by 12.0.1-rc1 below)
10.0.0-rc1 above is historical and must not be reused: Phase 12
Fix3 changed the writeops manifest (15 features, 273 ABSENT,
simulate_all 48 checks) and staging class 273 B->E, so the
bundle bytes changed and the version bumped with them. Current
default (`bundle.RC_VERSION`): **12.0.0-rc1**, 36,635 B, sha256
`f2984bd9891bd6d42e3302321280398d85248bd9145a2b52020b10f28d3a0306`,
chain_root `fc1494b5b4529a6ad522fe378bcfa88b718ed3f97ab47d99bbd02498a9af47b3`,
65 entries, UNSIGNED, classes A=0 B=12 C=1 D=0 E=2 (rebuilt +
verified at Phase 12 integration). Installable on a car still
0% from this host bundle (no QNX payload); the installable
candidate is **9.3.7-rc1** slim (8,924,853 B, 120 entries, sha256 `1982d33de1abd5797f0dd191f3e2c5e01c80389f0613f780f619edd9c673f13c`, conditional) + full
(18,737,065 B, 215 entries, sha256 `d342735c163daedd54b28c3927b6db50e912ec1e89d0898eaabe118453267078`, personal-only) in `framework/installable-routes/dist/`.
Tests ci.sh **720 tests exit 0** (invariants + native logic **2,839 total / 2,663 unique** + workers **1,189 total / 905 unique** parity vectors gcc/ASan+UBSan) + bundle/installer **127/127** (16+19+20+9+19+16+15+13) = **847**; UI checker **ALL CHECKS PASS** (HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36 night + 36/36 day, focus 25/25, state focus 99/99 +6 redirect +20 N/A = 125, state dims 38/38, hero band, grid/focus-pixel 50/50/primary-fill 56/56/font-floor/terminology/gallery/self-test). Percentages: candidate **11/11**, car-proven **0/11**, MDeck-native QNX **0/15**, overall judgement **60-70%** to car-proven v1 — unchanged band, not raised: Phase 12 closed host-side installer/licence/UI/F90-logic audit findings and parity blind spots, which reduces parked-session failure modes, but added no car proof and no native payload; cap remains 0/11, HealthOwlFS W20204I load unproven, SDP/native 0/15 UNVERIFIED, 273/twin-bank/MStrobe-gates-compiled-in missing, the maintainer decisions (parked session, extras/launcher, tune vendor, AirPlay, hero). Hero artwork: the maintainer-supplied PNGWing F90 lineart implemented design-only (screens 01/11/21/25, hero-car, states/gallery) as reference/personal art — **no redistribution licence**, depicts 2021 **LCI not pre-LCI**, likeness **UNVERIFIED**; source/derived art gitignored (`design/hero-src/`, `design/hero-art/`), **out of slim and full bundles and the public export**, builder hash-pins the original programmatic car picture so hero art cannot enter a bundle silently; full/personal inclusion **not added**, the maintainer decision pending (`design/HERO-LICENCE.md`). NBT-AAD/Android Auto is **foreign via NBTApps, detection-only**: MDeck never installs/updates/removes/renumbers/manages it, ships no second Android Auto path and no HUD/cluster sender, diagnostics HSFZ-only.
Record `docs/phase12-integration.md`.

## Phase 12 FINAL INTEGRATION2 addendum — 12.0.1-rc1 current host RC bundle
12.0.0-rc1 above is historical and must not be reused: Phase 12
Fix2 F90 logic (FLM01 car-proven channel map baked into
workers/native/adapter, R1-R8 fixes) changed the
writeops-manifest bytes, so the bundle bytes changed and the
version bumped with them (pipeline refuses 12.0.0-rc1 reuse).
Current default (`bundle.RC_VERSION`): **12.0.1-rc1**,
36,657 B, sha256
`7f36d671bee9037a476c67676f92db27cf5dd3336bd2c1c773ad338e1e132ff0`,
chain_root `e4cd2c17bc859868c603fff99fdd226c98c6c1d9aa8f4aa794538cf149f558d2`,
65 entries, UNSIGNED, classes A=0 B=12 C=1 D=0 E=2 (built
twice across PYTHONHASHSEED=1/42, byte-identical, verify OK at
FINAL INTEGRATION2; test pin repinned). Installable on a car
still 0% from this host bundle (no QNX payload); the
installable candidate is **9.3.9-rc1** slim (8,931,691 B, 120
entries, sha256 `fe0b71a6bf40ac5d7588238cb98a2a695117d31dce90cbc22622b9901c291ea1`,
conditional) + full (18,743,910 B, 215 entries, sha256
`bdcf3e7884690deed1b4731b806b81c821eca9061e4edc7830e208bd653f090b`,
personal-only) in `framework/installable-routes/dist/`.
Tests ci.sh **750 tests exit 0** (invariants + native logic
**2,839 total / 2,663 unique** + workers **1,261 total / 971
unique** parity vectors gcc/ASan+UBSan) + bundle/installer
**137/137** (16+19+20+9+19+16+15+13+10) = **887**; UI checker
**ALL CHECKS PASS**. Percentages: candidate **11/11**,
car-proven **0/11**, MDeck-native QNX **0/15**, overall
judgement **60-70%** to car-proven v1 — unchanged band.
FLM01 channel map car-proven 2026-12-14 at map tier only (no
front-indicator FLM channel). Hero artwork design-only
reference/personal, out of this bundle, slim/full and the
public export (prepare re-run locally, nothing pushed).
NBT-AAD/Android Auto foreign via NBTApps, detection-only,
never installed/updated/removed/renumbered/managed, no second
AA path, no HUD/cluster sender, HSFZ-only.
Record `docs/phase12-integration.md`.

## Phase 13 addendum — 13.0.0-rc1 current host RC bundle

Audit-D tier wording changed writeops-manifest bytes, so
12.0.1-rc1 is never reused (pipeline refuses it). Current
default (`bundle.RC_VERSION`): **13.0.0-rc1**, 36,937 B,
sha256 `6e4d873bb16ec9c28e63353507cda0629482e8a0e30d92dd13c6e3f9bccdc0b7`,
chain_root `1d97d9c067aedbef36ad81f363f3a925ef6bc300703aa301b29d1c349c627ff4`,
65 entries, UNSIGNED, classes A=0 B=12 C=1 D=0 E=2; test pin
repinned. Installable candidate is **9.3.10-rc1** slim
(8,862,743 B, 120 entries, sha256
`f00c1730000d13ebe9f2429a77e9f69408167f372cee9481e8a3f17ab0c9f6a1`,
conditional) + full (18,638,237 B, 215 entries, sha256
`72e8b1f2e6d7af7b7bebf6e3596a848b21220f0df6b8cbddb3ff5ed0e3f0092b`,
personal-only). Tests ci.sh **791 exit 0** + bundle **147/147**
= **938**; signing **9/9**; UI checker **ALL CHECKS PASS**.
Candidate **11/11**, car-proven **0/11**, native QNX **0/15**,
overall **60-70%** unchanged. Record `docs/phase13-integration.md`.

## Phase 14 addendum — 14.0.0-rc1 current host RC bundle

Fix1 logic (writeops-manifest phase 14) changed
writeops-manifest bytes, so 13.0.0-rc1 is never reused
(pipeline refuses it; unbumped hash `cd4c02ba0e4b011d81d348d9397c586c4aa5b3a0d3c0e2b99e7c040b153d200f`
reproduced at integration). Current
default (`bundle.RC_VERSION`): **14.0.0-rc1**, 36,936 B,
sha256 `e338542d4aaaf05f5f2b2f9ce862c04b0bae6e972c16160b3d2c21ad26f5aa8e`,
chain_root `f82cb8b4be79b703d45fb0b1239b85de56177ef672ca2861fc2c96d7479623e2`,
65 entries, UNSIGNED, classes A=0 B=12 C=1 D=0 E=2; test pin
repinned. Installable candidate is **9.3.11-rc1** slim
(8,871,416 B, 120 entries, sha256
`039d6d42552b1643d4ec1c0a8dd9f88c8407e5e89dacef22710e953b8a072891`,
conditional) + full (18,646,956 B, 215 entries, sha256
`0a9b1e3ea08d67a8a0f91daeab687085295d3e121efe66360a896541d53d9a9b`,
personal-only). Tests ci.sh **847 exit 0** + bundle **164/164**
= **1011**; signing **26/26**; porter **6/6**; UI checker **ALL CHECKS PASS**.
Candidate **11/11**, car-proven **0/11**, native QNX **0/15**,
overall **60-70%** unchanged. Record `docs/phase14-integration.md`.

## Phase 15 addendum — 15.0.0-rc1 current host RC bundle

Team 1 writeops logic + feature-manifest phase 15 changed
manifest bytes, so 14.0.0-rc1 is never reused (pipeline
refuses it; unbumped hash `04f37f3b6983ff6e7885f85c47d69a9a9ce23d7d4705d4d7cd3270a47cffea59`
measured at integration). Current
default (`bundle.RC_VERSION`): **15.0.0-rc1**, 36,930 B,
sha256 `035f9a702671bafc1e2710173eb83c21d398561e67ff178c3cf21e242aea4f6a`,
chain_root `7dc9da59f3cf0c24a221fd275c1d5ce8711d989f5a861c469e546437cc646e25`,
65 entries, UNSIGNED, classes A=0 B=12 C=1 D=0 E=2; test pin
repinned. Installable candidate is **9.3.12-rc1** slim
(8,873,902 B, 120 entries, sha256
`b333ef91b92ca8affecb2341237c14f0e8e1d6a5ca00fb9012e38ccc764f28a0`,
conditional) + full (18,649,825 B, 215 entries, sha256
`56a2f1e47c3ef1c81e283b97030c7004b7ed4846ed9201984f6a6d516d6e511e`,
personal-only). Tests ci.sh **865 exit 0** + bundle **179/179**
= **1044**; signing **37/37**; porter **9/9**; UI checker **ALL CHECKS PASS**.
Candidate **11/11**, car-proven **0/11**, native QNX **0/15**,
overall **60-70%** unchanged. Record `docs/phase15-integration.md`.


Phase 16 INTEGRATION: host RC unchanged **15.0.0-rc1**
(36,930 B, UNSIGNED; no writeops logic change). Installable
candidate is **9.3.13-rc1** slim (8,904,574 B, 120 entries,
sha256 `5e35578615e37dabe51dd8e1376c2a6d5fb491d271e6cb7b2c72fbe766ad5a48`,
conditional) + full (18,680,503 B, 215 entries, sha256
`2fd7935d8101461b06527a43113bdaef9b858823314450f7a3e8d34eaae71df8`,
personal-only). Tests ci.sh **878 exit 0** + bundle **196/196**
= **1074**; signing **40/40**; porter **10/10**; UI checker
**ALL CHECKS PASS**. Record `docs/phase16-integration.md`.

Phase 17 INTEGRATION: host RC **17.0.0-rc1** (37,036 B,
sha256 `b16075a0ea928553332e164e25046a467e343d306eafff01a16a362f5cd55cf4`,
chain_root `14f494e21fd63eed3539e2a9d2fdfc8b45a40c5ec3dbff7c47636717a5a00077`,
65 entries, UNSIGNED, classes A=0 B=12 C=1 D=0 E=2; Fix3
writeops logic + feature-manifest phase 17 changed manifest
bytes, so 15.0.0-rc1 is never reused and 16.0.0 is skipped;
test pin repinned). Installable candidate is **9.3.14-rc1**
slim (8,904,002 B, 120 entries, sha256
`5d165d0998ee9b49aa5dae23fa05d6e7eb4d35f607eafb37dbae07c69a9c50e0`,
conditional) + full (18,679,909 B, 215 entries, sha256
`e2e4127c2dea28b2692a636ed4cf8c5f5c05190f1b0c29debf08d1073f66ed06`,
personal-only). Tests ci.sh **904 exit 0** + bundle **224/224**
= **1128**; signing **45/45**; porter **10/10**; UI checker
**ALL CHECKS PASS**. Record `docs/phase17-integration.md`.

Phase 17 RE-AUDIT FIX addendum: host RC **17.0.1-rc1**
(37,080 B, sha256
`8a4850ece42e4a81bdef77610d0faf7588f88fcd8a15d80368c449a2283aa5ac`,
chain_root `e47551116bcac86976f8a75f5719768de2f25656a0665fa5da60b3ff3e9dd339`,
65 entries, UNSIGNED, classes A=0 B=12 C=1 D=0 E=2;
RD17-01 verify-pending restore gate changed the xDrive
handback manifest text, so manifest bytes changed and
17.0.0-rc1 is never reused; test pin repinned).
Installable candidate unchanged **9.3.14-rc1** slim
(8,904,002 B, 120 entries, sha256
`5d165d0998ee9b49aa5dae23fa05d6e7eb4d35f607eafb37dbae07c69a9c50e0`,
conditional) + full (18,679,909 B, 215 entries, sha256
`e2e4127c2dea28b2692a636ed4cf8c5f5c05190f1b0c29debf08d1073f66ed06`,
personal-only) -- shipped bundle bytes did not change, no
rebuild. Tests ci.sh **913 exit 0** + bundle **224/224**
= **1137**; signing **45/45**; porter **10/10**; UI checker
**ALL CHECKS PASS**. Record `docs/phase17-reaudit-fix.md`.

Phase 18 INTEGRATION addendum: host RC **18.0.0-rc1**
(37,072 B, sha256 `e574034e2a63f15fa1bc585bc94f0de282edbebe64cac2d695ad122688ce69bf`,
chain_root `901137185c7467d5c50211a584b1d2ff47ea7ff26435f3ba6b8e74fe4a3e4343`,
65 entries, UNSIGNED; manifest phase 18, 17.0.1-rc1 never
reused, test pin repinned). Installable candidate is
**9.3.15-rc1** slim (8,905,600 B, 120 entries, sha256
`c9140efb63ac1706d7db6930b0815c040c271b155df390ac0ea3ab619d90b71d`,
conditional) + full (18,681,506 B, 215 entries, sha256
`329a87c89d4e1da151a90c6577b2c42f6c938a4ffb55116eb2f020cb16bb15e4`,
personal-only). Tests ci.sh **945 exit 0** + bundle
**229/229** = **1174**; signing **45/45**; porter **10/10**;
UI checker **ALL CHECKS PASS**. Record
`../docs/phase18-integration.md`.

Phase 19 INTEGRATION addendum: host RC **19.0.0-rc1**
(37,065 B, sha256 `084d6e242737cc605bf22b1c4e3d7129526f489aa7b3a577a4dbe733a9dfe094`,
chain_root `ddef8ef14b6e5f3cdbd57268e6b947eab733a34903d57f20068cb98aa7b80bb8`,
65 entries, UNSIGNED; manifest phase 19, 18.0.0-rc1 never
reused, test pin repinned). Installable candidate is
**9.3.16-rc1** slim (8,912,504 B, 120 entries, sha256
`a56887deeb56514f1d4043731324b1f7b21a1edc1b5d2891bc1f9c27a3c7914d`,
conditional) + full (18,688,407 B, 215 entries, sha256
`e482d9fcace38805fc6c8b04ed19043b85282906614f74d6bb94b04d9e4cef11`,
personal-only). Tests ci.sh **1020 exit 0** + bundle
**236/236** = **1256**; signing **53/53**; porter **10/10**;
UI checker **ALL CHECKS PASS**. Record
`../docs/phase19-integration.md`.

Phase 19 FINAL INTEGRATION addendum: host RC **19.0.1-rc1**
(37,070 B, sha256 `d587154d5c85d74ae2ade0b46fd316c46d816a1676a64a2ec7dc6426c885b741`,
chain_root `7e43dbd27437dfa1fa0f4a0b711b0919f9799ffaed28b859c6a90f895383645c`,
65 entries, UNSIGNED; manifest phase 19, patch bump for
Fix2-cycle RCD19-04/05 logic fixes, 19.0.0-rc1 never
reused, test pin repinned). Installable candidate is
**9.3.17-rc1** slim (8,913,996 B, 120 entries, sha256
`c5b2379d396fee8300916d3af0a130e4a3fcfafca96212a5a2d3d0ce5f1803bb`,
conditional) + full (18,689,911 B, 215 entries, sha256
`51050b3099ed6e7da99ac83263758a25886d7285594ccd568b7dfb803ee9225e`,
personal-only). Tests ci.sh **1030 exit 0** + bundle
**243/243** = **1273**; signing **53/53**; porter **10/10**;
UI checker **ALL CHECKS PASS**. Record
`../docs/phase19-integration.md` (FINAL section).
