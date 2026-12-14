# QA 3B — framework deepening + independent QA (2026-12-13)

Independent pass over Team 3's framework. Nothing installed on the car,
no public push, no authors contacted, no BMW proprietary data, no
Windows exe executed, clone code read as plain text only.
Tests: **59 before (verified ×10 consecutive runs, all OK, ~0.52 s) →
94 after (+35 adversarial, `tests/test_qa_adversarial.py`), OK ×5
consecutive `./run_tests.sh` runs (~2.9 s; slower due to real-socket
and lease-timing tests).** No flakiness observed in 15 total runs.

## Allocation reconciliation decision

**Adopted Team 1: 272 Tune (conditional) / 273 Updates (reserved) /
274 phase-2 launcher.** Justification: `docs/v1-manifest.md` §2/§3/
§5.7, `docs/improvement-backlog.md` (V1-15, 1.1-6, P2-1) and
`docs/QA-improvement.md` all reference 272 as the tune slot; Team 3's
swap had no stated justification anywhere. Menu order also reads
better (user-facing conditional app before reserved system entry).
Updated all sides: `mdeck/installer.py` (`RESERVED_CONNECTORS={274:…}`),
generated manifests (Tune 272, Updates 273), tests, README, manifest
note. Consequential fix: Updates is now `optional=True` and **not in
the default selection** (manifest: "ships only with signed design, no
unsigned path in v1" — Team 3 installed it by default), so
ID6LibraryLab is no longer retired by a default plan.
Collision-free re-verified from clone manifests (plain-text parse):
connector maxima CalgonDD 252 / iDriveDeck 248 / OwlDrive 136; nothing
≥253 upstream, so 260–274 is clean of all three suites. Car-resident
foreign plugins remain the inventory gate.

## Claim table (for docs/qa-triple-check.md)

| Team 3 claim | Verdict | Evidence |
|---|---|---|
| Python 3 stdlib-only, no Go on box | PASS | imports audited (argparse/json/math/re/socket/struct/sys/threading/time/xml/dataclasses/pathlib); `go: command not found`; both upstream go.mods say 1.27.3 |
| 43 files | PASS (then) | 43 excl. `__pycache__`; 45 after QA (+adversarial tests, +this doc) |
| 59 tests OK | PASS | ×10 runs, all OK, no flake |
| Renumber 260–273, dry-run default, `--apply` refused exit 2 | PASS | CLI demos below; allocation reconciled (above) |
| Foreign never touched incl. 300 seeded inventories | PASS, deepened | invariant holds; but see name/folder + corrupt-JSON holes FIXED below |
| Rollback exact restore | PASS, deepened | exact-restore test passes; pre-existing-folder hole FIXED |
| Firmware gate W20204I/V20153I fail-closed | PASS | case/whitespace/NUL variants all refuse; profiles identical both clones, W20204I=V20153I hash pair at line 79 |
| Lease 127.0.0.1:42861, UDP sendto blocked, nudge simulated | PASS | sendto EPERM re-verified; bind mutex real; holder-death release now tested via subprocess kill |
| Scan 36 ECUs, read-only allowlist | FIXED | allowlist held for write services but was loose (any mask, any F1xx incl. VIN DID, type-error escapes); now exact-byte closed sets |
| Simulated ECUs + TCP HSFZ mock | FIXED | **request bytes were reversed** ([ecu,F4] vs upstream [F4,ecu]) and sim mirrored it — would have failed on a real gateway |
| Touch input model | PASS, deepened | geometry matches OwlDrive fs_screens.c (x316..1124, h36); type/empty-row holes FIXED |
| Weights 260–273 clear above upstream | FIXED | ranges misstated (actual XML: CalgonDD 211–237, iDriveDeck 206–252, OwlDrive 197–216) and **direction inverted**: higher weight lists first, so weight=connector reversed menu order. Now descending 273→260 |
| UPSTREAM-EVIDENCE citations | PASS w/ corrections | 15+ spot-checks below; weight ranges corrected in doc |

## Bugs found and fixed (each with a failing-before test)

1. **HSFZ request reversed** — `scan.py` sent `[ecu,0xF4,UDS]`, all
   three upstreams send `[0xF4,ecu,UDS]` (reply `[ecu,0xF4,UDS]`).
   Sim gateway parsed the wrong order too. Fixed both; sim now also
   sends ctrl-2 gateway echo like OwlDrive's mock. Wire-order test
   asserts exact bytes.
2. **NRC 0x78 resend** — engine resent the request after
   responsePending; correct UDS (and upstream `hsfz_exchange`) is to
   wait for the final reply. Added `wait_reply()` to both transports;
   wire log proves one send. Custom transports without `wait_reply`
   now report 0x78 as refusal instead of resending.
3. **Allocation swap + Updates-by-default** — see decision above.
4. **Weight direction inverted** — see claim table. Weight-tie with a
   foreign resident now warns (undefined menu order, upstream rule);
   inventory JSON can carry `weight`.
5. **Legacy/misplaced holder collision** — refusal only checked
   foreign holders; MTools@260 (Gauges-only plan) or
   MDeckGauges@261 planned a connector collision. Now any holder
   refuses named unless exact-keep or retiring-this-plan (iDriveDeck
   "replaced" exemption). Duplicate/empty selection also refuse.
6. **Name/folder mismatch trusted** — folder `Evil` + manifest name
   `MTools` was retired; `Evil`/`MDeckGauges`@260 counted as
   installed. Folder is identity; mismatch = foreign. Caller-supplied
   `kind` recomputed, never trusted. (86/86 upstream manifests have
   name == folder stem.)
7. **Corrupt inventory false-clean** — `{"plugins":{}}` → empty
   inventory; connector `"260"` (string) bypassed squatter refusal;
   missing keys raw KeyError; duplicate folders accepted. Strict
   validation → `Refusal`, in both JSON loader and `build_plan`.
   Manifest attacks refuse: DOCTYPE/entity expansion, second
   connector id hiding a squatter, non-numeric `+260`. Symlinked
   plugin folders never followed.
8. **Apply/rollback destructive edges** — apply wrote into a
   pre-existing `MDeckTools/` folder and rollback deleted **every**
   file in it; `../` folder/timestamp traversal possible; missing
   retire source silently skipped. Now preflight (sources exist,
   destinations absent, single-component names, resolved head-unit
   path check on both dirs) and rollback removes only its own
   manifest + empty folder.
9. **HSFZ frame hardening** — huge length → uncaught `TimeoutError`;
   partial payload stall same; junk/alive stream reset per-recv
   timeout forever. Now 4096 frame cap (upstream `body[4096]`),
   overall deadline, all stalls → `TransportTimeout`.
10. **Garbage reply acceptance** — empty/garbage `3E` reply counted
    as presence; `59 02` mask echo unchecked; short `7F` accepted;
    ident DID echo unchecked. All now refused/malformed. Faulty
    re-scan dedupes and validates addresses.
11. **Lease semantics** — double-acquire nudged itself and reported
    busy (now idempotent); stale `waiter_seen` carried across holds
    (reset on acquire/release); `YIELD_MS` was defined but unused —
    now sets `retry_at = now+165ms` on yield, matching upstream
    `retry_at=now+DIAGNOSTIC_YIELD_MS`. Note deliberate deviation:
    uncontended holder renews (CalgonDD semantics); iDriveDeck/
    OwlDrive `should_yield` returns true at expiry regardless —
    renewal is what lets a one-shot 36-ECU scan hold the lease, and
    wire behaviour (bind + 1-byte nudge) is identical either way.
12. **Input model type corruption** — `rotate(0.5)` set focus=0.5
    (press would crash); empty-row swipe-right set focus=0;
    `slots=True` accepted; NaN tap. All guarded. `action_block`
    range-checked 260–274.
13. **CLI tracebacks** — missing inventory, group/single without
    argument, bad mask, corrupt JSON now clean stderr + exit 1/2.

## Upstream evidence spot-checks (≥10, plain-text only)

Lease constants 42861/500/140/300, yield 350 vs 165, retry_at usage
(all three headers + diag_link); checkConnectors refusal string +
exact name/path exemption (CalgonDD install.go:1292/1313, iDriveDeck
install.go:395/425); installer-profiles.json identical, W20204I pair
line 79; iDriveDeck CHANGELOG v0.7.5-rc1 W20204I, v0.7.6 two-hash,
v0.7.18 backup/replace, v0.7.19 empty-folder, v0.7.5-rc6 worker split;
OwlDrive CHANGELOG v2.17 background, v2.20 primary/full, v2.23 touch,
v2.28 late-answer + not-fitted, v2.32 action IDs; fs_screens.c key
row x316..1124/frame<180/tap-reach~1140/h36; touch-coding regex +
parked-check string identical both installers; HSFZ [0xF4,ecu] +
alive 0x12→0x13 + body[4096] (hsfz_core.c, collector.c ×2);
diagbridge 42880/42881; `--allow-other-framework` (car_install.py);
go 1.27.3 both go.mods; commits d42c09e, 56a647f, fda27ae, ecce3b2,
aa94cc2 all present with claimed subjects; display.go 1440x540,
entrynav_test.go panel set, install.go:567 fullscreen gate.
Not re-verified: embedded-credential claim (not reproduced here),
AirPlay GPL boundary (Team 1 audit), commit bodies beyond subjects.

## CLI dry-run demos (all 6 fixtures, `--with-airplay --json`)

| Fixture | Exit | Add | Retire | Not touch |
|---|---|---|---|---|
| clean-car | 0 | 12 (260–271) | 0 | NBT-AAD |
| calgondd-only | 0 | 12 | 10 | NBT-AAD |
| idrivedeck-only | 0 | 12 | 11 | WiredCarPlay, ID6LibraryLab, ID6FullDPFDeck, NBT-AAD |
| both-collisions | 0 | 12 | 21 | + MHybrid, NBTApps (6 total) |
| foreign-present | 1 REFUSED | — | — | connector 261 held by SomeUnknownPlugin |
| owl-present | 0 | 12 | 10 | HealthOwlFS, NBT-AAD |

Plus manifest-dir plan, `allocation` (weights + 274 reserved shown),
`scan-sim` full/quick/single. Default selection is now 11 apps
(260–270); `--with-airplay` makes 12.

## Remaining unverified / blockers

- **QNX remainder unchanged**: no licensed SDP 6.5 / HU framework
  libs on this box, no Go 1.27.3. Precise list in README; QA adds:
  plugin XML DescFile must carry descending weights; C workers must
  implement wait-on-0x78 and [0xF4,ecu] framing (now wire-verified
  on host, still unproven on car).
- **On-car gate**: HU→ZGW reachability (PASS-SCAN) still first;
  nothing here has touched the car. Foreign connector/weight
  inventory on the maintainer's car unknown (NBT-AAD/NBTApps/MTools resident).
- **UDP sandbox limit**: nudge delivery still simulated via inbox;
  bind mutex, contention, holder-death release are real. On-car
  lease/tap behaviour is a parked-car verification item.
- **Touch target height**: RESOLVED cycle 3 (below): 36 px kept,
  mocks' ≥76 px differs on purpose; revisit only with tap-delivery
  proof for a ≥76 px invisible button.
- **Scan timing on car unknown**: 700 ms/2 s budgets and retry-once
  are host choices; silent-ECU cost ×36 and KAFAS behaviour need the
  parked scan. Ident DID set is closed — adding a DID is a deliberate
  allowlist change, not a config tweak.
- Tune vendor, AirPlay GPL opt-in, RoadJet in/out: the maintainer decisions,
  unchanged.

## Phase 3 — staging hardening triple-check + adversarial (2026-12-13)

Check 1 (vs upstream mechanisms, UPSTREAM-EVIDENCE.md): stage-outside-
Plugins → verify → publish + install lock + timestamped backup adopted
from both installers (CalgonDD checkConnectors/lock fixes d42c09e,
56a647f; iDriveDeck v0.7.18/v0.7.19); lease constants/yield/busy-report
unchanged; OwlDrive mock-gateway pattern extended for fault injection;
touch geometry x316..1124 unchanged. New (labelled): sha256 staging
manifest, crash journal, FIFO in-process queue, swipe thresholds.
Check 2 (cross-build): renumbering means 243–248 holders never reach
connector refusal (both upstreams refuse; MDeck retires superseded,
leaves profile-excluded DPFDeck in place); foreign/NBT-AAD byte-identical
— stronger than either upstream's leave-alone. Wire fairness: none in
any upstream, none claimed. Check 3 (adversarial tests): rehashed-
connector tamper, crash at every publish phase boundary, corrupt
journal, stale lock, duplicate/late/wrong-target/corrupt HSFZ frames,
gateway reset, huge/duplicate DTCs, hung lease holder, NBT-AAD-active
non-contention, diagonal/dead-zone swipes.
Bugs found+fixed in phase 3: duplicate-reply poisoning, reset crash,
attempts-on-timeout, oversize DTC/ident, ticket-refresh starvation.
Remaining unverified: on-car staging transport/permissions/sha256sum,
DescFile exact schema, swipe thresholds on real touch coding, UDP
nudge delivery (sandbox EPERM), QNX remainder in README. Team 1
f90logic tests (61) pass in full suite; not edited by Team 3.

## Cycle 3 — key-row decision, staging TOCTOU, seeded fuzz (2026-12-13)

Baseline **236 tests OK** (196 phase-3 + 40 QA phase-3) → **251 OK**
(+15 `tests/test_cycle3.py`); `./ci.sh` exit 0 ×2 consecutive;
coverage 2,311/2,448 = 94.4% line (stdlib trace, `COVERAGE.md`).
Host only: synthetic FS, fake sockets, localhost TCP; no car, no exe.

1. **Key-row height: 36 px kept, ≥76 px mock rule rejected for the
   tappable row.** Evidence: OwlDrive `fs_screens.c` key row
   x316..1124 h36 with invisible RHMI buttons under the drawn keys,
   car-tested v2.23 (UPSTREAM-EVIDENCE.md). No evidence an invisible
   button can be 76 px tall or that taps at y454–493 are delivered;
   drawing 76 px over a 36 px button creates a dead band (the
   picture/model disagreement behind upstream dead buttons) and
   overlaps page content. Mocks may use ≥76 px visual padding; the
   drawn tappable key stays in y494..530. Gate to revisit: parked-car
   or emulator proof a ≥76 px invisible button receives taps across
   its full height, then raise drawn key + button together. Pinned:
   all slot counts h=36, y454/470/493 taps dead, y494 live.
2. **Staging preflight→lock TOCTOU fixed.** `publish_staging_local`
   now snapshots staging hashes + whole Plugins/ tree (inventory
   folders + file hashes, foreign included) + backup destination +
   journal absence at preflight, acquires the lock, then re-runs the
   full preflight and requires a byte-identical state before any move
   or journal write; any change releases the lock and refuses.
   Tested with 9 mutations injected inside `_acquire_lock` (staged
   byte flip, extra staged file, connector-266 squatter folder,
   retire content swap, retire→symlink swap, add destination created,
   backup destination created, planted journal, foreign content
   change): all refuse, lock released, staged folder unmoved, foreign
   snapshot intact; restore-then-publish then succeeds. Residual,
   stated plainly: the lock is cooperative (upstream model), so an
   actor ignoring it could still mutate during the move sequence;
   the window shrank from preflight→publish to the moves only.
3. **Seeded adversarial fuzz** (seed 20261213; 1,500 mutated
   manifests, 318 connector strings, 400 inventory JSONs, 400 staging
   manifests, 800 HSFZ frame streams, 1,000 random scan replies,
   2,014 allowlist cases): clean Plugin/Refusal, bytes/
   TransportTimeout, valid scan status only. Bugs found + fixed,
   each with a regression case: >4300-digit connector raw ValueError
   (int-max-str-digits); deep-JSON RecursionError in inventory/
   staging-manifest/journal loaders; unhashable staging app name /
   train TypeError in `verify_staging_tree`; missing/symlink plugins
   dir FileNotFoundError; HSFZ recv/send reset + broken pipe escaping
   as raw OSError (now TransportTimeout); junk/alive frame flood
   bounded only by deadline (now 1,000-frame cap per exchange);
   sim ECU empty/short UDS IndexError (now NRC); sim gateway
   huge declared frame length parking its thread (now 4096 cap +
   close, same as client).

Remaining flags: checker geometry is declared, not PNG-extracted
(UI team, untouched here); on-car gates unchanged (HU→ZGW scan,
parked tap verification incl. any future ≥76 px proof, QNX
remainder); cooperative-lock residual race during publish moves
(above). Nothing installed, nothing pushed.
