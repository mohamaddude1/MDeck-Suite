# Test results — all runs recorded (2026-12-13, this Linux box)

Toolchain: Python 3.12.3 stdlib only. No Go (`go: command not found`),
Node 24.22.1 / gcc 13.3 present but unused. No network, no car, no
Windows exe execution.

Command: `cd ~/workspace/id6-f90-suite/framework && python3 -m unittest discover -s tests -v`
(or `./run_tests.sh`, which byte-compiles first.)

## Cycles
1. **40 tests, FAILED (errors=2)** — lease contention tests:
   `PermissionError: [Errno 1]` on UDP `sendto` from unbound socket.
   Isolated with a standalone probe: this sandbox blocks UDP sendto
   entirely (`send err [Errno 1] Operation not permitted`), even bound
   ephemeral. Fix: bind ephemeral before nudge + nudge best-effort
   (busy verdict stands); bind-as-mutex itself works and is tested real.
2. **40 tests, FAILED (failures=1)** — holder consumed the waiting
   nudge inside its 140 ms minimum lease and forgot it. Fix:
   `waiter_seen` remembered until yield/release (upstream relies on
   waiter 300 ms retry; remembering is strictly safer, wire-identical).
   Nudge delivery in tests simulated via injected inbox because of the
   sandbox UDP block above — stated plainly, not hidden.
3. **40 tests, OK** (0.475 s). CLI smoke: `allocation`,
   `plan both-collisions --with-airplay` (13 add / 22 retire / 5
   not-touch incl. NBT-AAD+NBTApps), `scan-sim` full 36 (BDC 804415,
   HU B7F8E5, 2 silent, 1 refused, KAFAS 0x5D ok), wrong-train plan
   exit 1, `--apply` exit 2 refused.
4. **+11 failure-injection/collector tests → 51, OK.** Gateway-busy
   refusal, step-aside mid-scan partial, background-never-polls,
   all-silent car, pending exhaustion, malformed reply, 20-DTC ECU,
   malformed manifest, foreign at every new connector, apply-failure
   leaves Plugins/ untouched.
5. **+touch-coding warning test → 52, OK** (both upstream installers'
   `touch_screen` detection adopted).
6. **+seeded invariant sweeps → 54, OK ×3 consecutive runs**
   (300 random inventories: foreign never retired, connectors unique
   260–272; 60 random sim cars: 36 results, valid statuses).
   `compileall` OK.
7. **+generated-manifest roundtrip + CLI exit-code tests → 57, OK**
   (0.515 s, exit 0).
8. **+applicationWeight audit + action-ID blocks → 59, OK** (0.523 s).
   Weights audited from upstream XMLs (197-252), MDeck 260-273 clear
   above; per-app action blocks disjoint. Final state.

## Coverage map
- Installer: allocation/collisions, 6 synthetic inventories (clean,
  CalgonDD-only, iDriveDeck-only, both+all-5-collisions incl. 247
  twice, foreign squatter refused named, Owl present), manifest-dir
  parsing, firmware gate (W20204I/V20153I accept; Y21432J/T21424I/
  unknown refuse), tune gate, idempotent replan, apply→rollback exact
  restore, head-unit path refusal.
- Scan: F90 pattern, KAFAS 0x5D vs 0x50, twin-DME imbalance separate,
  silent/refused/pending/flaky-retry, no learned-skip, sequential order,
  read-only allowlist (14/10/27/2E/2F/31 rejected), selective modes,
  cancel-partial, ident, real-TCP HSFZ framing with late-reply drop +
  alive-check.
- Lease/collector: constants, contention, step-aside, busy context,
  busy scan refusal, foreground discipline.
- Input: tap focus-sync, controller clamp, dead zones (BMW frame /
  tap-reach / picture), duplicate action-ID refusal, swipe, centred
  single key.

## Known test limitation
UDP nudge delivery cannot run in this sandbox (EPERM, cycle 1).
Everything else runs for real, including TCP HSFZ framing on localhost.
On-car lease/tap behaviour remains a parked-car verification item.
9. **QA 3B independent pass: 59 verified ×10 runs OK, then +35
   adversarial tests → 94, OK ×3** (`tests/test_qa_adversarial.py`).
   Bugs found+fixed (see `QA-framework.md`): HSFZ request bytes
   reversed ([ecu,F4]→[F4,ecu], sim mirrored it), 0x78 resend→wait,
   allocation 272/273 reconciled to manifest, weight direction
   inverted, legacy/misplaced holder collision, name/folder mismatch
   retirement, corrupt-JSON false-clean + string-connector bypass,
   duplicate selection, apply-into-existing-folder + rollback deleting
   foreign files, oversize/junk HSFZ frames, garbage reply acceptance,
   lease double-acquire/stale waiter, input type corruption.
   CLI dry-runs all 6 fixtures: clean 12 add/0 retire; CalgonDD-only
   12/10; iDriveDeck-only 12/11 (ID6LibraryLab kept, Updates reserved);
   both-collisions 12/21; foreign-present REFUSED exit 1 (261);
   owl-present 12/10, HealthOwlFS untouched. `--with-airplay` in all.

## Phase 3 (2026-12-13, staging/lease/HSFZ/touch/CI hardening)
10. Baseline re-verified before work: **94 tests OK** (2.88 s).
    Team 1 `f90logic.py`/`test_f90logic.py` landed in parallel during
    this phase (58 → 61 tests, not edited by Team 3; full suite green
    with them throughout).
11. Staging tree + sha256 manifest + journalled publish/rollback/crash
    recovery (`tests/test_phase3_staging.py`, 11 tests): tamper forms
    (flip/delete/extra/weight/corrupt-manifest/rehashed-connector),
    crash after k moves for k in {0,1,3,retire,retire+1,total-1} with
    exact pre-state recovery + foreign (NBT-AAD nested binary)
    byte-identical snapshots, collision renumbering end-to-end
    (247 twice), CLI stage/verify exit codes, `--apply` still exit 2.
12. Lease/collector contention + HSFZ fault injection
    (`tests/test_phase3_lease_scan.py`, 20 tests). Bugs found+fixed:
    duplicate HSFZ reply poisoned the next request (transport now drops
    stale-SID frames; engine defence bounded — garbage SID still refused
    as malformed, caught by QA-3B baseline test); gateway reset crashed
    scan (now no-answer + retry, full scan survives); attempts lost on
    timeout (now recorded); huge DTC reply >4096 B frame cap refused,
    render capped, duplicate records deduped; ident oversize ignored;
    fair-queue ticket heartbeat refresh. UDP nudge still injected-inbox
    (sandbox EPERM, cycle 1) — bind mutex/contention real.
13. Touch model (`tests/test_phase3_input.py`, 10 tests): geometry
    1–5 slots, boundaries/gaps/dead zones, tap→controller focus sync,
    swipe 80 px/2:1 thresholds, duplicate action IDs.
14. **Final: 196 tests OK ×3 consecutive full runs** (~3.7 s each;
    94 phase-2 + 61 Team 1 + 41 phase-3), `./ci.sh` exit 0
    (compileall + invariants + tests). Coverage: `COVERAGE.md`
    (stdlib trace, no `coverage` module on box).

## Cycle 3 (2026-12-13, key-row decision + staging TOCTOU + fuzz)
15. Baseline re-verified: **236 tests OK** (196 phase-3 + 40 independent
    QA phase-3, `tests/test_qa_phase3.py`, landed after the phase-3
    docs above; counts here/COVERAGE.md now reconciled).
16. **+15 cycle-3 tests (`tests/test_cycle3.py`) → 251, OK.**
    - Key-row height resolved: 36 px kept (OwlDrive fs_screens.c
      drawn-key/invisible-button geometry, car-tested v2.23); mocks'
      ≥76 px rule has no tap-delivery evidence, a 76 px drawn key over
      a 36 px button is a dead band. Pinned all slot counts + y454–493
      dead band; decision in `mdeck/input.py` docstring.
    - Staging TOCTOU fixed: publish snapshots staging hashes +
      Plugins/ inventory tree + backup destination + journal absence
      at preflight and re-verifies byte-for-byte after acquiring the
      lock; 9 mutation kinds injected between preflight and lock
      (staged flip/extra, squatter, retire content/symlink swap, add
      destination, backup destination, planted journal, foreign
      content) all refuse with lock released, nothing moved.
    - Seeded fuzz (seed 20261213): 1,500 mutated manifests, 318
      connector strings, 400 inventory JSONs, 400 staging manifests,
      800 HSFZ frame streams, 1,000 random scan replies, 2,014
      read-only-allowlist cases — Plugin/Refusal, bytes/TransportTimeout
      or valid status only, no crashes. Bugs found+fixed: >4300-digit
      connector ValueError, deep-JSON RecursionError (inventory/
      staging/journal), unhashable staging name/train TypeError,
      missing plugins dir FileNotFoundError, HSFZ reset/broken-pipe
      escaping as raw OSError, junk/alive frame flood bounded only by
      deadline (now 1,000-frame cap), sim ECU short-UDS IndexError,
      sim gateway huge-length thread park.
    - Coverage re-measured (stdlib trace, 251 tests): 2,311/2,448
      lines = 94.4% (`COVERAGE.md`). `./ci.sh` exit 0 ×2 consecutive.

## Phase 4 (2026-12-13, E2E demo + payload policy + soak/fuzz + QNX port)
17. Baseline re-verified: **251 tests OK**. Final: **293 tests OK**
    (251 + 21 phase-4 Team 3 + 21 independent QA phase-4 landed in
    parallel), `./ci.sh` exit 0 (payload-policy invariants added).
    Coverage **95.6%** (2933/3069, stdlib trace, 293 tests; cycle-3
    was 94.4%). See `COVERAGE.md`.
18. **E2E CLI demo** (`mdeck/demo.py`, `cli demo|e2e --workdir DIR`,
    7 tests): inventory -> plan -> dry-run diff -> stage -> verify ->
    publish (synthetic FS) -> verify -> rollback -> verify exact
    pre-state -> crash rehearsal (crash_after=k, journal recovery,
    idempotent) -> republish -> final rollback; 13 checks, foreign
    NBT-AAD/NBTApps byte-identical throughout. All 5 usable fixtures,
    crash k in {0,1,21,32}, foreign-squatter/non-empty/symlink/
    wrong-train/HU-path refusals, `--apply` exit 2.
19. **Payload staging policy** (`mdeck/payload.py`, 5 tests): per
    connector 260-273; 260-270/272/273 MIT-derived placeholder
    (`payload.txt` descriptor + `NOTICE.txt` MIT attribution, no
    upstream binary, no iDriveDeck `packages/*.zip`); **271 AirPlay
    notice-only** (`NOTICE-GPL.txt`, no payload.txt, GPL-3 receiver
    excluded/separate-with-source); **NBT-AAD PolyForm excluded**,
    never staged. Policy embedded in `staging-manifest.json` and
    re-validated by `verify_staging_tree`; tamper forms caught:
    payload/notice flips, AirPlay extra file, rehashed AirPlay
    payload, policy flip/add-NBT-AAD/drop/connector-drift/malformed.
    CLI `stage` now stages policy payloads; `payload-policy` lists it.
20. **Soak** (`mdeck/soak.py`, `cli soak`): 50 full 36-ECU scans,
    identical status pattern every scan (31 ok / 2 faults BDC 804415
    + HU B7F8E5 / 1 refused / 2 no-answer), mean 0.338 ms, median
    0.274, min 0.256, max 1.511, stdev 0.182 (in-process sim, this
    box — car scans are timeout-dominated, not predicted by this);
    5 TCP HSFZ-mock scans mean 0.256 ms; lease contention 8 threads
    x 100 attempts real bind mutex (ephemeral port, never 42861):
    62 grants / 738 busy / max concurrent holders 1 / 0.0595 s
    (grant/busy split varies per run, invariant does not);
    fair-queue 16 collectors x 25 rounds exact FIFO, equal grants.
21. **Fuzz, new seeds** (20261214/42/7, deterministic; 9 soak/fuzz
    tests): 1,800 mutated manifests, 600 inventory JSONs, 750
    staging+payload-policy manifests, 300 journals, 1,200 HSFZ frame
    streams, 1,200 random scan replies, 3,014 read-only-allowlist
    cases, 200 payload-validator shapes — Plugin/Refusal,
    bytes/TransportTimeout, valid status or problems-list only, no
    crashes, no forged policy verifies clean. Team-3 fuzz/soak found
    no new bugs; independent QA phase-4 (21 tests, parallel) found
    and fixed real ones in the new + existing code: crafted-journal
    foreign moves, empty-staging verified OK, DescFile comment
    smuggling, namespaced-manifest squatter invisibility, rollback
    symlink deletion, partial staging trees, AirPlay notice-only
    holes (policy deletion / default placeholder), demo path
    traversal + keep-apps, soak/payload/f90logic/scan type holes
    (see `tests/test_qa_phase4.py` header; fixes marked QA phase 4).
22. **QNX port package** (`QNX-PORT.md`): exact host->target file
    list, compiler flags cited file:line from all three upstream
    build scripts, framework-lib requirements (SDP 6.5, porter-
    supplied libAppFramework/libCoreFramework, runtime sonames,
    libscreen link-only), 10-step ordered turnkey checklist, honest
    unverified list. Nothing compiled for QNX; no Go/SDP here.

23. **Phase 6 framework hardening** (2026-12-13/14, this box):
    baseline 405 tests OK (`./ci.sh` and `unittest discover`, both
    run personally) -> **462 tests OK** (+57 in
    `tests/test_phase6_framework.py`,
    `tests/test_phase6_installer_release.py`,
    `tests/test_phase6_native.py`; one existing parity-count test
    updated for +55 vectors). Final `./ci.sh` exit 0 (462 tests,
    ~20 s) and independent `unittest discover` 462 OK. Native
    parity 2,839 shared vectors gcc==clang==Python. Bundle 6.0.0
    reproducible byte-identical across processes (sha256
    bff07823210b5f98cf70f0131bea8329062f352c1ff82904ac1ec84c1c300fe5).
    Detail: `QA-PHASE6-FRAMEWORK.md`.

24. **Phase 7 RC rehearsal** (2026-12-13, this box): baseline 462
    tests OK (`./ci.sh` exit 0, run personally) -> **478 tests OK**
    (+16 `tests/test_phase7_rc.py`; 2 pre-existing phase-5 cycle-2
    tests updated for the licence bundle (test-fixture bundle
    59->65 entries incl. its extra doc; RC bundle is 64 entries) and
    canonical deflate level 9). Bundle **7.0.0-rc1**, 33,447 B,
    sha256
    `f56f150a15b493cd87f5d3f9307be1b03c1d4c2054e9d166b7caed2cec885a53`,
    chain_root
    `bd87fb48da630ef8d7cad533952fb40b174a867d458bee827d6450303a06f328`,
    64 entries, UNSIGNED, byte-identical across processes /
    PYTHONHASHSEED 1+42. Licence bundle complete (`licenses/` MIT
    x3 + Barlow OFL + GPL/PolyForm excluded notices).
    Install/rollback/crash-recovery rehearsal FROM the packaged
    bundle on synthetic HU (both-collisions + clean, crash
    k=0/21/23/32), foreign NBT-AAD/NBTApps byte-identical,
    refusal cases incl. `--apply` exit 2. Fuzz seeds 20261215 +
    20261221 ad hoc 176,000 cases each (352,000 total) + in-suite
    seeds 20261216-20 subset 85,150; bugs found+fixed: staging
    verify unhashable-name crash, bundle verify zip-version
    crash, local/central/EOCD/deflate-padding tamper verifying
    clean, builder deflate silently level 6. Coverage re-measured
    at 478 tests: mdeck 4485/4739 = 94.64%, release_core
    675/746 = 90.48%, installer_core 880/927 = 94.93%
    (`COVERAGE.md`; replaces stale 96.1% @ 347). Native parity
    2,839 vectors gcc==clang byte-identical, output sha256
    `27d37da3...` as phase 6; `make qnx` refuses (no qcc).
    Detail: `RELEASE-RC.md`, `QNX-PORT.md` s6.
