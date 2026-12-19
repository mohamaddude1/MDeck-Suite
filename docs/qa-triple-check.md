# QA triple-check — MDeck Suite Phase 2

the maintainer's rule: every team checks its work 3 times and compares between the
builds. Implemented as (1) self-check vs pinned source/docs, (2)
cross-check vs the other upstream builds, (3) independent QA by a
different agent. Detail: `docs/QA-improvement.md`, `design/QA-UI.md`,
`framework/QA-framework.md`, `framework/UPSTREAM-EVIDENCE.md`,
`docs/v1-manifest.md` §7. Pins: CalgonDD v1.8.9 `e1c34a20`,
iDriveDeck v0.7.20 `9c947a55`, OwlDrive v2.34 `13c2ecd0`.
Clones are shallow (51/63/31 commits) — history beyond that UNVERIFIED.

## Comparison table

| Claim / feature | CalgonDD build | iDriveDeck build | OwlDrive build | MDeck decision | Verified how (3 checks) |
|---|---|---|---|---|---|
| Licence | MIT root; AirPlay GPL-3+LGPL | MIT in `source/` only, no root LICENSE | MIT + attribution, Barlow OFL | Rebuild from source, notices kept, AirPlay separate-or-drop | 1 manifest audit 2 licence files all 3 clones 3 QA re-read; PASS |
| W20204I support | Profile present, =V20153I pair | Profile present, identical pair | Framework Y21432J/T21424I, W20204I refused w/o flag | Accept W20204I/V20153I only, fail-closed | 1 profiles diff 2 both installers binary-verified 3 QA citation check + gate tests; PASS |
| Connector collisions | Max 252; holds 243/244/246/247/248 sides | Max 248; holds other sides | Max 136, no clash | Fresh block 260–274, no legacy reuse | 1 manifest parse 2 all 61 upstream IDs parsed 3 QA recomputed + allocation tests; PASS (foreign car plugins UNVERIFIED) |
| Installer foreign plugins | Refuses on collision, never deletes | Refuses (`install.go:1313`), backs up own | Removes archived iDD folders unless `--keep-archived` | Inventory-first, refuse named, never touch foreign, dry-run default | 1 source read 2 refusal semantics compared 3 adversarial fixtures (Evil-folder, squatter, corrupt inventory) — bugs FIXED |
| Gateway lease | 127.0.0.1:42861, 500ms | Same lease | Same + MOST tunnel, ports 42880/42881 | Shared 42861 lease, HSFZ-only, step-aside for NBT-AAD | 1 lease code 2 ×3 upstream compare 3 contention/holder-death tests; UDP nudge simulated (sandbox EPERM) |
| Fault scan scope | MCodes DME-only | EngineCodes DME-only | Health Owl primary 12 / full all | 36-ECU registry scan, selective modes, no learned-skip | 1 registry recompute 2 all 36 ∈ Owl 76 candidates 3 sim-ECU tests silent/flaky/pending; PASS |
| KAFAS address | — | — | 0x5D in candidate list | 0x5D (0x50 was wrong) | 1 registry fix 2 Owl list corroborates 3 0x5D answers / 0x50 silent fixture; PASS |
| Twin DME | Single-DME assumption | Single-DME | V8 recognised, misfire cyl5–8 reads wrong DME (bug) | Banks never merged, balance + delta, misfire fix spec | 1 source `tuning_data.c` 2 DID arithmetic iDD vs Owl 3 imbalance fixtures; scalings UNVERIFIED on F90 |
| S63 DID scaling | F22-proven only | B58/F-series proven | B58 MG1 proven, V8 files-only | Only 4205/586F corroborated; ProTool capture protocol before trusting | 1 DID table 2 conflicts 5889/5640, 56D7/5658 named 3 QA conflict rules; UNVERIFIED until parked capture |
| Touch full-screen | Controller-only (no handler) | Controller-only FS | Touch v2.23 car-tested, key row x316..1124 | Adopt OwlDrive key-row + focus sync, ≥76px targets as drawn | 1 grep handlers 2 changelog v2.23 3 UI QA measured targets — false claim FIXED; on-car UNVERIFIED |
| Touch menu apps | RHMI native, no code | RHMI native | RHMI native | Rely on HMI tap mapping, parked tap check gate | 1 installer touch-coding warn 2 all 3 same 3 flagged UNVERIFIED on W20204I |
| MStrobe gates | Park/speed gate compiled OFF (`MSTROBE_GATES 0`) | BEAMer Gxx-untested | Exhaust ungated, xDrive gated | Gates compiled IN, FLM01 routine, per-output hand-back; xDrive/exhaust out of v1 | 1 `mstrobe_worker.c:83-84` 2 gating compared ×3 3 manifest QA; FLM01 map UNVERIFIED |
| Accent owner | MTools accent + revert | iDrive Appearance | — | MTools sole owner, Appearance dropped | 1 dedupe 2 collision 243/248 evidence 3 QA verdict count 72/72; PASS |
| HSFZ framing | `[0xF4, ecu, UDS]` | Same | Same | Same; late-reply drop, NRC 0x78 wait-not-resend | 1 sim tests 2 upstream framing compare 3 QA found reversed bytes FIXED + tests |
| Menu weight | Higher weight lists first | Same | Same | Descending weights 273→260 | 1 planner code 2 upstream ranges 197–252 3 QA found inversion FIXED |
| Read-only safety | Writes in strobe/tune | xDrive/tune writes | xDrive/exhaust writes | Allowlist exact bytes; 14/10/27/2E/2F/31 unsendable in scan path | 1 allowlist 2 upstream write inventory 3 bypass attempts in adversarial tests; PASS |
| UI simplicity | MLaunch tiles + descriptions | BoostDeck circular gauges | Sport/Health Owl semantic colour | 9 screens, words halved, all-36 grid, status-only AA/AirPlay | 1 DESIGN rules 2 upstream screenshots 3 QA viewed all + phase1; focus/contrast FIXED, hero car improved-not-exact |
| NBT-AAD coexistence | AirPlay port clash risk | HUD gauges unavailable w/ AAD | MOST-first collides | HSFZ-only, no 2nd AA, no HUD senders, folder untouched | 1 merge-plan 2 port/lease compare 3 busy-state screen + planner warning tests; on-car UNVERIFIED |

## Counts

- Improvement: 72/72 upstream entries verdicted; 24 citation
  spot-checks; 6 fixes (4 citations, collision 105, edge cases, backlog).
- UI: 19 claims — 11 pass, 5 fixed, 1 improved-but-fail (hero car),
  2 minor remaining; 9 render rounds total, finals 1440×540 verified.
- Framework: 59 tests verified ×10 runs; +35 adversarial = **94 tests
  green** (coordinator re-ran `./run_tests.sh`: 94, OK); 12 bug classes
  fixed with failing-before tests; allocation reconciled to
  272 Tune / 273 Updates / 274 launcher across all artifacts.
- Phase1 vs phase2 UI: real simplification (descriptions deleted,
  scroll list → all-36 grid, toggles removed, touch first-class),
  not a reskin — QA verdict.

## Still UNVERIFIED (never shipped as fact)

On-car everything (gateway PASS-SCAN, touch/focus sync, lease, renderer
fidelity, foreign connector inventory, framework hashes); S63 DID
scalings beyond corroborated pair; RHMI touch/swipe; SportDeck signals;
DA2E Park encoding; S63 exhaust flap; FLM01 channel map; hero-car
likeness; QNX payload build (no licensed SDP here); UDP lease nudge
(sandbox-blocked, simulated).

## Next gates

1. the maintainer decisions: tune vendor, AirPlay GPL in/out, RoadJet, hero artwork
   route (licensed 3D / own photo / accept stylized), entry names.
2. Parked read-only session: gateway PASS-SCAN probe, foreign inventory,
   ProTool DID/DA2E capture (protocol in QA-improvement.md).
3. QNX build host or upstream-binary route; then bench/emulator,
   parked install test with rollback rehearsed, drive test.
Nothing installed on the car, nothing pushed, no authors contacted.

## Phase 3 — independent QA (retry, execution-verified)

Scope: f90logic (Team 1), UI cycle 2 re-grid (Team 2), staging/lease/
HSFZ/touch/CI hardening (Team 3). Independent QA re-ran everything by
execution on this box (Python stdlib host code, synthetic FS, simulated
ECUs, localhost TCP; no car, no Windows exe executed, `--apply`
refused). README/CHANGELOG Phase-3 update is the coordinator's, not
done here.

### Claim verification (exact numbers)

| Claim | Verdict | Evidence (independent re-run) |
|---|---|---|
| 196 tests OK ×3 (94 + 61 f90logic + 41 framework) | PASS, then superseded | 196 OK ×2 full runs + ci.sh ×2 exit 0 before QA fixes; per-file counts 20+23+11+2+3+35=94, 61, 11+20+10=41 exact. After QA fixes + 40 new adversarial tests (`tests/test_qa_phase3.py`): **236 OK ×2, ci.sh ×2 exit 0** |
| Coverage 94.5% | PASS exact, then superseded | stdlib trace recount 2016/2133 = 94.5%, per-module table in `framework/COVERAGE.md` reproduced exactly. After QA code+tests: 2230/2366 = 94.3% (more refusal branches) |
| 13 screens touch/contrast pass | PARTIAL — claim overstated | Contrast 30/30 PASS (min 5.79:1). Touch: cycle-1 checker FLAGged 03/05/06/07 + phase-2 launcher; UI cycle 2 re-gridded 03/05/06/07 to PASS. Current: **12/13 screens touch PASS, 04-livedata FLAG CAR-VERIFY** (outer cards x38..478, x950..1390) + historical phase-2 launcher entry. Checker exit 0, QA-UI.md cycle-2 block verified byte-identical to fresh `check_ui.py` stdout; cycle-1 empty checker block fixed by QA |
| PNG dims | PASS | All 13 screens + hero-car exactly 1440×540 (Pillow) |
| Connector allocation | PASS | APPS = 260..273 contiguous, 274 reserved, no 230/243/244/246/247/248, weights descending, action blocks 260–274 disjoint (ci invariants + QA test) |
| Licences | PASS | CalgonDD MIT root + GPL-3 AirPlay receiver licence file present; iDriveDeck MIT in `source/` only, no root LICENSE; OwlDrive MIT; NBT-AAD PolyForm Noncommercial file present |
| `--apply` refused | PASS | plan + stage `--apply` exit 2, nothing staged (QA test) |
| design-summary current | FAIL → FIXED by QA | Was Phase-1 (4 screens, old palette/sizes); rewritten Phase-3 cycle-2 with verified dims/bytes, 12/13 + 04 FLAG stated |

### Phase 3 comparison: CalgonDD / iDriveDeck / OwlDrive / MDeck

| Feature | CalgonDD | iDriveDeck | OwlDrive | MDeck Phase 3 | Verified how |
|---|---|---|---|---|---|
| Twin-DME balance | Single-DME assumption | Single-DME | V8 recognised, misfire reads wrong DME | Banks never merged/swapped, headline = lower bank, stale = unknown, alert disabled until baseline logs | f90logic tests + QA swapped/float/stale probes; PASS (thresholds UNVERIFIED) |
| Full scan | MCodes DME-only | EngineCodes DME-only | Health Owl primary/full, learned-skip prefs | 36-ECU, selective modes, no learned-skip, KAFAS 0x5D, MOST refused, busy = refuse no queue | ScanPlan + engine/sim integration; QA silent-history/MOST/truthy-lease probes; PASS host-only |
| Fault clear | — (read tools) | No-retransmit lesson | — | Per-ECU DME-only, parked+speed0+ign on+engine off rechecked at send, single-send, mandatory re-read, audit | QA clear-all/moving/ambiguous-no-resend/still-present; PASS |
| MStrobe gate | Park/speed gate compiled OFF | BEAMer Gxx-untested | Exhaust ungated | Gate compiled IN, fresh Park+0 before start and every step, FLM01 whole-side, virtual 0x0D/0x0E + timed 0x06/0x07 never sent, per-output hand-back, STOP ungated | QA moving/stale/bad-byte/manual-off-tracking; PASS host-only, DA2E/FLM01 map UNVERIFIED |
| Installer staging | Refuse on collision, lock, backup | Refuse, backup/replace, empty-folder recovery | Removes archived folders unless flag | Stage outside Plugins/ + sha256 manifest + journalled publish/crash recovery, foreign byte-identical, tamper (incl. rehashed/structural) caught | QA tamper×6 structural, crash-recover, journal-traversal, blocked-recovery; PASS synthetic FS |
| Gateway lease | 42861, 500/140 ms | Same | Same + MOST tunnel | Shared 42861, HSFZ-only, NBT-AAD-active = no contention at all, in-process FIFO only (no wire fairness claimed) | QA port-0/None-grant/nested-scan/NBT-AAD probes; UDP nudge still sandbox-EPERM simulated |
| HSFZ faults | Framing [F4,ecu] | Same | Late-answer hardening v2.28 | Late/duplicate (positive AND negative) dropped, 0x78 wait-not-resend, reset = no-answer+retry, oversize refused, read-only allowlist exact | QA duplicate-7F/duplicate-DID/corrupt/TCP late+duplicate; PASS |
| Touch | Controller-only FS | Controller-only FS | Touch v2.23 key row x316..1124 | Key row + focus sync + swipe model; mocks ≥76/≥88 in x180..1140 (12/13), framework row 36px = OwlDrive geometry, discrepancy pinned not hidden | QA dead-zone/centre/height tests + checker; on-car UNVERIFIED |
| UI screens | MLaunch tiles | BoostDeck gauges | Sport/Health semantic colour | 13 screens, one focus ring, status-only AA/AirPlay, hero improved not photo-exact | Checker + dims; hero likeness the maintainer's call |

### Bugs found by independent QA Phase 3 and FIXED (regression tests in `tests/test_qa_phase3.py`, 40 tests)

1. **Fail-open gate clock**: `VehicleGate.parked_speed0` with NaN/inf
   `max_age_s` called every stale witness fresh. Config ages/timeouts
   now finite-validated (StrobeGate/ClearFlow/BalanceConfig).
2. **Strobe crashes + hand-back holes**: held-output/timed-fn bytes
   out of range crashed instead of refusing; manual indicator-off
   hand-back was untracked (zero-held claimable unconfirmed);
   hand-back retry budget never reset per hold; off-fallback resent
   unboundedly; NaN/backwards tick clock never timed out.
3. **ClearFlow crashes**: confirm codes None/non-string and non-bytes
   clear-reply crashed; float ECU address accepted as DME.
4. **Scan poisoning**: duplicate/late **negative** reply (7F 3E during
   19 02) and duplicate ident DID reply poisoned the current request
   (positive duplicates were already dropped); mask/timeout/max_pending
   type holes crashed or hung; non-bytes transport reply crashed.
5. **Staging structural tamper passed verify**: deleted app folder +
   pruned file entries, train/format drift, size lies, empty apps
   list, rehashed DescFile connector drift all verified OK; malformed
   manifest shapes crashed verify. Payload could overwrite generated
   manifest/DescFile or use non-normalised paths; payloads for
   unstaged apps silently dropped.
6. **Journal recovery moved foreign folders / false success**:
   journal `backup_dir: ../outside` moved a foreign folder into
   Plugins/ during recovery; non-dict journal crashed; blocked undo
   (both copies exist) still reported "recovered" and deleted the
   journal. Journal now shape/component-validated; blocked recovery
   refuses and keeps the journal.
7. **Rollback deleted foreign manifest**: standalone `rollback_local`
   deleted a pre-existing manifest it never wrote; now only the exact
   apply-created manifest text is removed.
8. **Manifest trust**: malformed XML escaped CLI refusal handling as
   traceback (ParseError ≠ ValueError); unicode-digit connector
   crashed; symlinked manifest file was followed out of Plugins/.
9. **Lease/collector**: `GatewayLease(port=0)` bound ephemeral sockets
   (two holders both "acquire", no mutex); `FairLeaseQueue.try_grant
   (None)` granted; nested `full_scan` released the outer scan's lease
   mid-scan; heartbeat could crash on ConnectionResetError.
10. **Input/registry/CLI**: single key 6px off-centre; bool tap
    coordinates; float registry address accepted; `--select ""`
    silently meant default selection instead of refusal.

All 196 pre-existing tests still pass unedited after fixes (one QA
idea — mask-echo mismatch as stale-retry — was reverted because QA 3B
tests pin it as refused corruption evidence).

### Still UNVERIFIED (Phase 3, unchanged + new)

On-car everything (PASS-SCAN, DA2E Park encoding, FLM01 channel map,
S63 scalings/thresholds, touch/focus/swipe on W20204I, lease nudge,
renderer fidelity); 04-livedata touch zone; framework 36px key row vs
≥76px mock rule (cross-team decision); hero-car likeness; QNX payload
build; checker geometry/word-counts are declared in `layout.py`, not
extracted from PNGs (overlap-gap logic also cannot see overlapping
targets); staging publish TOCTOU between preflight and lock on a real
filesystem; hand-back retry after STOP closes sessions (worker session
handling unproven). Nothing installed on the car, nothing pushed, no
authors contacted.

## Phase 4 — independent QA (execution-verified)

Scope: Team 1 payload-map + user-guide, Team 2 installer/onboarding
mocks + hero v2, Team 3 E2E demo/payload policy/soak/fuzz/QNX-PORT.
Baseline BEFORE Phase 4 landed (re-run by QA): **251 tests OK,
`./ci.sh` exit 0, UI checker 13/13 touch + 30/30 contrast, exit 0**
(cycle-3 had already fixed 04-livedata; the Phase 3 section's 12/13
is superseded). Final: **293 tests OK** (251 + 21 Team 3
[7 e2e + 5 payload + 9 soak/fuzz] + 21 QA phase-4), `./ci.sh`
exit 0 incl. payload-policy invariants, coverage **2933/3069 =
95.6%** (stdlib trace recount by QA, per-module table in
`framework/COVERAGE.md` reproduced exactly), UI checker **HU touch
18/18, installer 7/7, dims 26/26, contrast 32/32 (min 5.79:1),
self-test PASS, exit 0**, QA-UI.md checker block byte-identical to
fresh stdout, all 25 screens + hero dims verified with Pillow
(HU/onboarding/hero 1440×540, installer 1280×800), finals
byte-identical to `design/rounds/p4r3/`, hero/launcher md5s as
claimed. README/CHANGELOG/roadmap untouched (coordinator's).

### Claim verification

| Claim | Verdict | Evidence (independent re-run) |
|---|---|---|
| Payload-map paths exist, counts | PASS exact | QA replicated §9 extraction: **255/255 paths present, 0 missing**; CalgonDD `.so` 0 / iDriveDeck `.so` 0 / OwlDrive installer `.so` 13; AirPlay source zip 95 entries; installer zips 18/16 entries; iDriveDeck packages 15 zips with claimed entry counts; CalgonDD `payload/` README only; iDriveDeck installer `payload/` absent |
| Licence classifications | PASS, 1 fix | CalgonDD MIT root+source, iDriveDeck MIT `source/` ONLY (root LICENSE verified absent), OwlDrive MIT, AirPlay GPL-3 + libplist LGPL-2.1, NBT-AAD PolyForm — licence file heads read. `framework/QNX-PORT.md` wrongly said "LICENSE at each repo root" — FIXED by QA. Payload-map stale "251 tests" + installer line refs — FIXED by QA |
| Staging classes A=0 B=12 C=1 D=0 E=2 (260–274) | PASS | Consistent with allocation 260–273 + 274 reserved, payload policy kinds (271 notice-only-gpl, 273 placeholder-but-reserved in manifest terms), no QNX compile possible here |
| User guide vs manifest/framework | PASS as designed-v1, PARTIAL as implemented | Entries/connectors/gates/clear/strobe rules match `v1-manifest.md`; header honestly draft/not-car-tested. Voltage-abort, VIN-masked, frozen-headline, accent auto-revert, 15 MB cap are manifest DESIGN with no framework code yet — must not be read as implemented behaviour |
| Installer/onboarding mocks + checker | PASS mechanical, FAIL mock data | Checker/dims/contrast/word counts reproducible (above). BUT `15-installer-dryrun` renumber table is wrong vs allocation (MLaunch 243→260, MTools 245, Health/Sport Owl shown retiring — OwlDrive is foreign/untouched) and 17/18/19 say "connectors 260–274" incl. reserved 273/274. DESIGN.md caveats it as illustrative; QA flagged in `design/design-summary.txt` (was stale Phase 3, rewritten) — redraw with real `installer.APPS` data before building, do not ship the mock numbers |
| E2E demo 13 checks, foreign byte-identical | PASS, bugs fixed | Clean/both-collisions + all fixtures re-run; `--apply` exit 2. QA found/fixed traversal, XML injection, keep-apps false-fail (below) |
| Payload policy 260–273 + NBT-AAD excluded | PASS, holes fixed | `payload-policy` CLI re-run; AirPlay notice-only, no zip/binary staged. QA found/fixed policy-deletion + default-placeholder holes (below) |
| Soak claims | PASS | QA re-ran `cli soak`: 50 scans pattern 31 ok/2 faults/1 refused/2 no-answer identical, TCP 5, lease 8×100 max holders 1 (grant/busy split varies), fair-queue 16×25 exact FIFO. Timing is this-box sim only, as stated |
| Fuzz new seeds, no crashes | PASS | Suite green incl. 9 soak/fuzz tests; counts in TEST-RESULTS §21 |
| QNX-PORT flags/citations | PASS, 1 fix | Spot-checked build.sh lines all three upstreams (qcc variants, `-include stddef.h -mno-unaligned-access`, visibility, libscreen, nm gate, `qcc -V` licence) exact; root-LICENSE error fixed (above). Nothing compiled — stated honestly |

### Phase 4 comparison: CalgonDD / iDriveDeck / OwlDrive / MDeck

| Feature | CalgonDD | iDriveDeck | OwlDrive | MDeck Phase 4 | Verified how |
|---|---|---|---|---|---|
| Payload in clone | None (README only, 0 `.so`), embedded in EXE | `packages/*.zip` prebuilts, no-redistribute | `installer/apps/*` 13 `.so` prebuilts, Y-pair | Placeholder descriptors + notices only, AirPlay notice-only, sha256+policy verified | Path/count replication 255/255; staging tamper tests |
| Licence boundary | MIT + GPL-3 AirPlay separate | MIT in `source/` only | MIT + attribution/OFL | MIT notices staged, GPL excluded-or-separate, PolyForm never staged | Licence heads; policy tamper/deletion probes |
| Installer flow | Refuse/lock/backup, embedded payload | Refuse/backup, embedded payload | Python installer, removes archived | Inventory→dry-run→stage→verify→publish→rollback→crash-recover demo, foreign byte-identical, `--apply` refused | E2E demo re-run all fixtures + crash points |
| First-run UX | MLaunch tiles | BoostDeck gauges | Touch key row v2.23 | Onboarding 21–25 + installer mocks 14–20, one focus, plain words | Checker 18/18 + 7/7; mock-data FAIL flagged |
| Build route | SDP 6.5 + private framework pair | Same + fullscreen/OpenSSL | SDP 6.5, author-local paths | QNX-PORT turnkey checklist, porter-supplied libs, nothing compiled | Citation spot-checks ×3 build scripts |

### Bugs found by independent QA Phase 4 and FIXED (21 regression tests, `framework/tests/test_qa_phase4.py`)

1. **Crafted journal moved foreign folders**: `_read_journal` only
   shape-checked names, so `published_done=["NBT-AAD"]` made recovery
   move NBT-AAD into staging (retired_done likewise into Plugins/).
   Journal now validates backup-dir name, duplicates, add ⊆
   allocation, retire ⊆ superseded legacy, *_done ⊆ add/retire,
   disjoint add/retire, journal not a symlink.
2. **Empty staging verified OK**: `{"apps":[],"files":{}}` → `[]` and
   CLI "staging OK". Now a problem, CLI exit 1.
3. **DescFile comment smuggling**: substring check passed
   `<applicationWeight>999</…>` + wanted string in a comment after
   rehashing. DescFile now XML-parsed, element text exact.
4. **Namespaced-manifest squatter invisible**: `<plugin xmlns=…>`
   parsed name=folder/connector=None, so a foreign holder of 260 did
   not trigger connector refusal. Namespaced/non-plugin root,
   multi/missing `<name>`, multiple connector elements now refuse.
5. **Rollback symlink deletion**: `rollback_local` deleted a manifest
   through a symlinked app folder outside Plugins/; retire symlink
   could be moved in. Both guarded.
6. **Partial staging trees + staging crashes**: bad payload for the
   second app left a partial tree blocking retries; backslash
   traversal (`..\..\evil`), file/dir conflicts, non-dict payloads,
   duplicate/bogus-train/empty plans crashed or staged. Everything
   validated in memory before any write; all Refusal.
7. **AirPlay notice-only holes**: deleting `payload_policy` disabled
   the AirPlay file check (rehashed GPL payload verified clean), and
   default staging gave AirPlay a `payload.txt`. Restriction now
   unconditional in build + verify; default is NOTICE-GPL only;
   with policy present, staged files must be exactly canonical
   placeholder/notice content (rehashed forged notice caught).
   Payload-meta supersedes/extra-keys now checked; duplicate plan
   and foreign app objects refused.
8. **Demo holes**: inventory folder `../../evil` materialised outside
   the synthetic HU; crafted name injected a second `<name>`;
   workdir-as-file crashed; keep-apps car false-failed publish
   verify; crash_after validated only after publish+rollback. All
   fixed (component check, XML escape, want = add+keep+unselected).
9. **Type/crash holes**: soak argument validation (tcp scans,
   threads/port, fair-queue), `fault_details` status byte,
   StrobeGate unhashable side/kind/output crashes + rear/front-mirror
   BDC held outputs emitted without BDC extended session (now
   refused, gate-loss hand-back still first, OFF never blocked),
   ScanPlan float address 18.0 accepted, scan `7F 19 78`+junk
   treated as responsePending, registry faulty malformed previous,
   build_plan train/timestamp/selection/inventory types,
   recover/rollback head-unit staging path unchecked.

All 272 pre-QA tests (251 + 21 Team 3) still pass unedited.

### Still UNVERIFIED (Phase 4)

On-car everything (PASS-SCAN, touch/focus/swipe, lease nudge,
renderer, foreign inventory/weights); QNX compile/link/ABI, DescFile
exact schema, Go installer build; S63 scalings/thresholds, DA2E,
FLM01 map; hero likeness (the maintainer); installer mock data (dry-run table
wrong, backup size illustrative — redraw from allocation);
user-guide design-only behaviours (voltage abort, VIN masking,
accent auto-revert, SaveDiag cap) have no framework code; staging
without `payload_policy` still verifies if files are canonical
(phase-3 compat; AirPlay restriction is unconditional regardless);
checker geometry/words are declared in `layout.py`, not extracted
from PNGs. Nothing installed on the car, nothing pushed, no
Windows exe executed, no authors contacted.

## Phase 5 — independent QA (adversarial, execution-verified)

QA did not author Phase 5. Everything below was re-run or probed by
execution, not taken from team reports. Nothing on car, nothing
pushed, no authors contacted, NBT-AAD untouched, AirPlay GPL
separate/excluded, `--apply` refused (exit 2) in mdeck CLI,
installer-core CLI and release CLI (all three re-run by QA).
README/CHANGELOG/roadmap untouched (coordinator's).

### Claim verification

| Claim | Verdict | Evidence (independent re-run) |
|---|---|---|
| T1 bench 8 scenarios exact counts + 24 tests; suite 317 at T1 close | PASS (317 = 293+24 arithmetic; historical close not re-runnable) | `bench.run_all()` counts exact: healthy 36/0/0/0, recorded 31/2/2/1, faulting-hu 31/2/3/0, silent-kafas 35/0/1/0, twin-dme 36/0/0/0, gateway-busy 17/0/0/0 (quick after refusal), nbt-aad 36/0/0/0, voltage-sag 10/0/0/0 partial. All wire requests read-only, 0x50 never asked |
| T1 PASS-SCAN logic | PARTIAL → fixed | Gate-answer logic correct, but partial reports passed, duplicate addresses last-wins hid a no-answer, and one report x3 passed as "3 runs". All now fail; bench healthy/faulting use 3 independent scans. Still only the gate-answer sub-check: ident consistency, external-baseline DTC match, lease/gateway-error evidence (f90-profile §6.3) are session evidence the function does not see. DTC status-byte movement also fails (stricter than §6.3, fail-closed) |
| T1 voltage guardrail, thresholds UNVERIFIED placeholders | PASS | DA D6 decode u16/10, 8-17 V sanity; NaN/inf/bool/stale/future/implausible all abort fail-closed; 12.4 V exactly passes, sag aborts, hysteresis to 12.7, no auto-resume. 12.4/12.7 labelled UNVERIFIED in code, bench doc, parked script and user guide; no upstream abort gate exists to copy (CalgonDD displays OBD voltage only) |
| T1 VIN masking | FAIL → fixed | Uppercase punctuated VIN masked, but lowercase VIN and `vin_<VIN>_end` leaked (case-sensitive regex, `_` is a word char). Now case-insensitive with alphanumeric boundaries. OwlDrive citations verified in pinned clone: full VIN printed `health_data.c` scan_vin (mode 09 02), diagbridge never logs VIN (`diagbridge.c:274-276`) |
| T1 accent revert = picture_guard port | PARTIAL → fixed | 3 failed / 3 healthy / 60 s and corrupt=fresh verified vs `picture_guard.h` (enum line 16, guard_on_start/healthy). But parse was stricter than upstream `fscanf`: trailing junk/leading space/sign lost pending=3, delaying auto-restore; >4300-digit count crashed int(). Parse now mirrors fscanf, huge counts = fresh probation. `on_healthy(ran_ms)` check is a safer deviation (upstream caller guarantees 60 s) |
| T1 SaveDiag corrected 3 MiB/100 MiB/1 KB/<=5, not 15 MB | PASS numbers, 1 wording fix | Pinned `savediag-snapshot.sh:13-14` CAP_KB=3072, FLOOR_KB=102400; `:82` 1 KB closing reserve; rotation `while >4` before save = at most 5 incl. new. Correct value is **3 MiB**, coordinator's three stale spots already read corrected at QA time (`v1-manifest.md:150`, `payload-map.md:395`, `merge-plan.md:65` all 3 MiB/100 MiB/<=5); remaining "15 MB" mentions are historical/corrective (QA-improvement Phase 2, Phase 4 table above, guardrails header). Difference: upstream truncates a section at cap (dd), `plan_savediag` omits a crossing section whole — conservative, now labelled, was "exactly as upstream" |
| T1 docs bench-scenarios / parked-session / user-guide edits | PASS | Counts table matches code/test EXPECTED; parked script read-only, charger, nothing unplugged, module mileages before any future unplug, PASS-SCAN != PASS-CLUSTER, abort criteria, exact data list; user guide marks thresholds UNVERIFIED, host-logic-only. Parked Block 3 "verdict against §6.3 exactly" overstates bench function scope (see PASS-SCAN row) |
| T2 SCREEN-SPECS 787 lines generated | PASS | 787 lines; regeneration byte-identical (sha256 `9f64b062...`, diff empty). 25 per-screen sections, 25x5 state matrix, GAPs named (11 GAP mentions) |
| T2 checker ALL PASS exact counts | PASS exact | Re-run exit 0: HU touch 18/18, installer 7/7, dims 26/26, contrast 32/32, focus 25/25, day contrast 32/32, state dims 10/10, self-test PASS (12 negative cases). QA re-derived: TARGETS 18 + INSTALLER 7 = FOCUS 25 keys, no duplicate target names, all targets in-bounds, no self-BACK |
| T2 bindings exist | PASS | 39 distinct `module.name` bindings / 86 mentions extracted; all resolve (incl. instance attrs `SharedCollector.foreground`, `ScanPlan.state`); BalanceReading fields, ScanPlan.summary keys, StrobeGate/ClearFlow attrs+defaults, lease constants 500/140/165/300 + port 42861, KeyRow.tap all verified by import |
| T2 10 state PNGs + hero-judgement pack | PASS renders, hero NOT exact | All 10 viewed: loading/stale `--` never frozen, partial labelled with not-asked dim, launch gate-moving Arm disabled + focus Reset, service busy inert, installer no-car/error Close-focused backup-kept, day launcher/boost legible. Honest flaws: day hero upper body is a white two-tone band; hero v2 is a stylized long-hood sedan (calmer kidney/DRL) but cabin/roof still tall/sail-like, front overhang and wheels generic — not photo-exact pre-LCI F90, the maintainer judges. State-variant focus (10 moving, 14 no-car 3 buttons, 17 error 3 buttons) is spec'd/rendered but NOT checker-verified (checker checks state dims only) |
| T3 native 1552 vectors C/Python parity gcc+clang | PASS exact | vectors.txt 1556 lines = 4 header + 1552 (allow 1039 / bal 236 / alloc 125 / reply 117 / gate 18 / config 13 / bal_reset 4); `make -C native test` vectors=1552, nm gate sole export pluginAppInfo; gcc 13.3.0 + clang 23.1.8 both in suite. `make qnx` refuses (no qcc), exit nonzero, no out-qnx. Alloc weight parity is formula-vs-formula (533-conn both sides; installer weight separately pinned). C classify truncation bug found+fixed (below) |
| T3 build flags mirror upstream | PASS | Spot-checked pinned clones: CalgonDD `build.sh` c/cxx qcc 4.4.2 variants c99/gnu++98 -Wall -Wextra -Werror, worker HSFZ+MOST, plugin soname/allow-shlib-undefined; iDriveDeck adds `-include stddef.h -mno-unaligned-access -D_QNX_SOURCE`, nm `bd_` gate; OwlDrive gnu99 no -Werror, visibility-hidden + exclude-libs, aeabi/export list, `qcc -V` licence check. MDeck takes strictest union, HSFZ-only, MSTROBE_GATES=1. OwlDrive touch: key row x316..1124, frame left of x180, emulator taps >~x1140 dead (`fs_screens.c:40-43`) |
| T3 installer-core | PARTIAL → fixed | Structured results, screen_state 14-20, out-of-order refusals, measured-or-null backup, gate screen, apply refused — all re-run. Bugs: string selection char-split bypassed tune gate; CLI publish-local validated presence only, leaving a staged tree on bad plugins path; backup_preview folder traversal/symlink size leak. All fixed |
| T3 release reproducible zip build-twice identical | PASS + forgery holes fixed | Build twice byte-identical (24416 B, 58 files at v2.0.0 probe), sorted/1980/fixed attrs. But renamed ELF extra (`tools/helper.txt`) built+verified clean, and forged format=999 / connector=999 / class A / executable extra all verified `[]`. Now content-sniffed (ELF/PE/shebang/zip/gzip/Mach-O), format/connector/class/metadata exact, 64 MiB entry cap |
| T3 6 security bugs fixed, 30 tests, ci 347, coverage 96.1% | PASS exact | 30 = native 6 + installer/release 10 + security 14; ci.sh pre-QA 347 tests OK exit 0; coverage re-measured stdlib trace 347 tests: mdeck **3408/3546 = 96.1%** exact (bench 99.2%, guardrails 98.9%); installer_core 334/360 = 92.8%, release_core 226/253 = 89.3% at QA time. Six fix groups re-probed: symlinked staging root, extra empty dirs, snapshot traversal/symlink, /var exact, journal hardlink, lease NaN clock, CLI validate-first (7 items in 6 bullets) |
| Fuzz new seeds | PASS | QA seeds 777001-777010 HSFZ 3000 streams + probe 10000: only read-only request + alive acks ever sent, reply/timeout only, no crashes; allowlist biased fuzz 10000 (probe 30000) exact-8 only |

### Phase 5 comparison: CalgonDD / iDriveDeck / OwlDrive / MDeck

| Feature | CalgonDD v1.8.9 | iDriveDeck 9c947a55 | OwlDrive v2.34 | MDeck Phase 5 | Verified how |
|---|---|---|---|---|---|
| Bench/mock gateway | Worker/page host tests, no gateway scenarios | Same | Mock-gateway harness (adopted pattern) | 8 named scenarios, exact counts, PASS-SCAN rehearsal | run_all + wire-log allowlist |
| Voltage abort | Displays OBD 01 42 only | No gate | No gate | DA D6 fail-closed guard, thresholds UNVERIFIED placeholders | NaN/stale/sag probes |
| VIN handling | — | — | Prints full VIN (rejected); diagbridge never logs it (followed) | Mask WMI+11+last3, scrub logs, F190 unsendable | Lowercase/underscore leak found+fixed |
| Accent revert | picture_guard probation 3/3/60 s | DeckAppearance, no guard (dropped) | No accent writer | Port + factory-backup-first refusal | fscanf parse parity fixed |
| SaveDiag cap | 3 MiB / 100 MiB floor / 1 KB reserve / <=5 | Pull diagnostics | — | Upstream numbers, conservative section omission | Pinned script lines 13-14, 82 |
| Screen specs/focus | Guides, controller FS | Controller FS | Touch key row x316..1124, >x1140 dead | Generated specs from checker data, focus 25/25, day 32/32 | Regeneration idempotent, bindings import-checked |
| Native build | qcc c99/gnu++98, Werror, MSTROBE_GATES 0 | + unaligned-access, nm bd_ gate | gnu99, visibility-hidden, exclude-libs | Strictest union, gates compiled IN, QNX refuses w/o SDP | Flag spot-checks x3, make host+qnx |
| Release/licence | Embedded payload, GPL receiver separate | packages/*.zip no-redistribute | Prebuilt .so, MIT+attribution | Reproducible notice/placeholder bundle, GPL/PolyForm excluded, forgery-checked | Build-twice + forgery probes |

### Bugs found by independent QA Phase 5 and FIXED (17 regression tests, `framework/tests/test_qa_phase5.py`)

1. **VIN scrub leak**: lowercase and underscore-delimited VINs passed
   `scrub_vins` unmasked. Case-insensitive, alphanumeric boundaries.
2. **Accent parse lost pending**: stricter than upstream fscanf
   (trailing junk/space/sign reset pending=3, delaying auto-restore);
   >4300-digit count crashed. Now fscanf-mirroring, huge = fresh.
3. **PASS-SCAN false pass**: partial report passed, duplicate ECU
   address last-wins hid no-answer, same report x3 counted as 3 runs;
   `BenchResult.ok` vacuously True with no checks. All fail now;
   bench scenarios run 3 independent scans (one Phase 5 test updated
   to independent reports).
4. **Lease raising clock**: acquire left socket bound/held with
   until=None, heartbeat crashed. Broken clock = no hold / step aside
   / expired.
5. **Release forgery**: renamed ELF/shebang/zip extra built+verified
   clean; forged format/connector/staging-class and executable-mode
   extra verified `[]`. Content sniff, exact metadata/format/
   connector/class, entry-size cap, partial-write loop in builder.
6. **Installer symlink roots**: `snapshot_tree(symlink_root, names)`
   hashed the outside tree; recover/rollback moved folders through
   symlinked roots (publish already refused); `_check_local` allowed
   HU `/fs/sda0/...`. All refused/recorded, never followed.
7. **C reply-classify truncation**: `ecu=0x112` aliased 0x12 and
   ACCEPTed (same for expect_sid). Out-of-byte never accepts.
8. **Installer-core**: string selection char-split bypassed tune
   gate; CLI publish-local left staged tree on bad plugins/backup
   path (presence-only validation); backup_preview traversal/symlink
   size leak. Selection normalised, CLI validates paths pre-stage,
   preview guards folder/root.
9. **SaveDiag wording/crash**: "exactly as upstream" hid the
   truncate-vs-omit difference (now labelled conservative);
   `section_sizes=None` crashed TypeError, now ValueError.

### Exact final counts (QA close)

- `./ci.sh` exit 0: **364 tests** (347 Phase 5 + 17 QA Phase 5),
  invariants OK (allocation/registry/action-blocks/stdlib/
  apply-refused/payload-policy).
- Design checker exit 0: HU 18/18, installer 7/7, dims 26/26,
  contrast 32/32, focus 25/25, day 32/32, state dims 10/10,
  self-test PASS. SCREEN-SPECS 787 lines, regeneration idempotent.
- Native: 1552 vectors gcc+clang parity, sole export pluginAppInfo,
  QNX refusal correct. Coverage (pre-QA-fix tree, 347 tests):
  mdeck 3408/3546 = 96.1%.

### Still UNVERIFIED (Phase 5)

On-car everything: PASS-SCAN full §6.3 (ident/baseline/lease
evidence), PASS-CLUSTER, touch/focus/swipe incl. state-variant
focus and >=76px targets vs 36px key row, renderer/glare/day-night
signal, voltage thresholds 12.4/12.7, accent probation on W20204I,
SaveDiag on HU filesystem, S63 scalings, hero likeness (the maintainer, not
photo-exact), QNX compile/link/ABI + DescFile schema, GUI itself
(core+mock binding only), signed updates/tune vendor/AirPlay
decisions. Release bundle has no signature: a fully rehashed
canonical-looking bundle with a clean-text extra file still verifies
(extras are a builder feature); content sniff is magic-based, not a
proof of licence. Nothing installed, nothing pushed, no authors
contacted, NBT-AAD untouched.

## Phase 6 triple-check (2026-12-13/14)
Self: each team recorded QA (docs/qa-phase6-improvement.md, design/QA-PHASE6-UI.md, framework/QA-PHASE6-FRAMEWORK.md). Cross-build: bundle byte-identical across processes/PYTHONHASHSEED, C==Python 2,839 vectors gcc+clang, spec/binding/render consistency. Independent QA: docs/qa-phase6-independent.md re-ran ci.sh (462 OK), discover, checker (36/36); found walkthrough disabled-count header defect, fixed + regenerated by coordinator. UNVERIFIED: on-car everything, QNX SDP payload, DID scalings, FLM01 map, hero likeness, bundle authenticity (unsigned).

## Build Phase 7 triple-check (2026-12-13/14, independent QA final)

Independent QA did not author Phase 7 work and re-ran everything below
personally; team numbers were not trusted. Format per claim:
claim → CalgonDD → iDriveDeck → OwlDrive → MDeck → 3 checks
(self / cross-build / independent QA). Team 1 phase7-improvement §6
table is folded into rows 1–8.

| # | Claim | CalgonDD `e1c34a2` | iDriveDeck `9c947a5` | OwlDrive `13c2ecd` | MDeck Phase 7 | 3 checks |
|---|---|---|---|---|---|---|
| 1 | Pack is read-only Session 1 | Strobe write path exists upstream | Tune/BEAMer writes exist | xDrive/exhaust writes exist | `docs/parked-session-pack.md` (484 lines) §0 NOT-done list; Blocks 0–7 evidence only, no install/write/clear/strobe/unplug | Self: §0 vs profile/parked hard rules. Cross: all upstream write paths named excluded. QA: grepped write services `14/10/27/2E/2F/31/11` — every hit is in §0 NOT-done only; allowlist `3E 00`, `19 02 0C`, ident `22 F187/F18C/F101/F197`, F190 never requested |
| 2 | PASS-SCAN ≠ PASS-CLUSTER, NOT TESTED distinct | — | Link-test honesty adopted | v2.33 `247db98` "not tested" wording | Pack §5 five verdict rows + separate PASS-CLUSTER observation; absent probe = NOT TESTED, never PASS/FAIL | Self: rows = profile §6.3. Cross: OwlDrive wording. QA: pack text + bench sub-check labelled partial (rows 3–5 manual sheet) |
| 3 | DA2E not invented (conflict F1) | `mstrobe_worker.c:206-214`: exact 5-byte reply, reply[3]=0 and reply[4]=6 | xDrive Park checks are DSC-specific, not this EGS | `xdrive_g30.c:55-66`: reply[4]=6/1, or 0 only with DME `22 5542`=0x04 | Neither rule adopted; pack Block 5 captures DA2E+5542 P/R/N/D both engine states; gate fail-closed | Self: both rules quoted file:line. Cross: conflict explicit. QA: re-read both clone sources at those lines — quotes exact |
| 4 | No invented DID/scaling/channel | 4205 F22-proven only | dme8ff rows unread on car (`dme_signal_table.h`) | B58/MG1 scalings, misfire wrong-DME | Only 4205/586F corroborated, F90-unproven; FLM01 positions unnamed; DA D6 decode proven-F90 externally, thresholds UNVERIFIED placeholders | Self: S1–S18 table. Cross: three-way candidate conflicts kept. QA: spot-checks + placeholder labelling grep; no scaling presented as proven |
| 5 | Writes gated parked/speed-0/hand-back | Gates compiled OFF upstream | BEAMer Gxx-untested, speed-lost stop | Exhaust ungated, xDrive gated | Gates compiled IN, no track bypass, fresh Park+0 per step, STOP ungated; F6–F8 worker items deferred with gates | Self: f90logic read. Cross: upstream OFF/ungated vs MDeck IN. QA: disposition rows sampled; host logic emits intents only |
| 6 | Touch 36 vs ≥76 unresolved honestly | Controller-only FS | Controller-only FS | 36 px key row car-tested v2.23 | Mocks ≥76 px are visual padding; pack Block 4 tap proof incl. negative controls decides | Self: caveat in GALLERY/SCREEN-SPECS. Cross: OwlDrive proven vs mock. QA: checker counts unchanged, no claim either way |
| 7 | 36-ECU list exact | DME-only scan | DME-only scan | Health scan + learned-skip (rejected) | Registry 36, KAFAS 0x5D, 0x50 never asked, no learned-skip | Self: appendix generated from registry. Cross: KAFAS correction. QA: recomputed registry (36 unique, 17 quick, groups 6/3/5/6/9/7) and diffed all 36 appendix rows — 0 mismatches |
| 8 | Gaps closed vs deferred, none silent | — | — | — | G1–G15, A1–A12, backlog 32 dispositioned once each with owner/gate | Self: phase7-improvement §2–§5. Cross: backlog/QA/user-guide/phase6 cross-listed. QA: counted rows (15/12/32; backlog 13 CLOSED host/spec + 19 DEFERRED) |
| 9 | UI consistent, gallery delivered | Guides | Changelog terms | Touch/changelog terms | 12 inconsistencies fixed; 25 screens + 10 state renders; gallery 3800×2430 + GALLERY.md; hero v3, likeness UNVERIFIED | Self: QA-PHASE7-UI. Cross: guide/manifest/allocation terms. QA: re-ran checker ALL PASS, viewed gallery sheet (25 labelled, km/h, Notice only, no invented version); found+fixed stale pre-RC version example in specs/contracts + DESIGN AirPlay wording, added checker doc-terminology guard with negative self-test |
| 10 | RC bundle reproducible, licences complete | MIT core, GPL AirPlay separate | MIT in source/, packages never redistributed | MIT + Barlow OFL | Bundle 7.0.0-rc1, 33,447 B, sha256 `f56f150a…`, 64 entries, UNSIGNED; licences/ MIT×3 + OFL + GPL/PolyForm excluded notices; AirPlay notice-only, NBT-AAD absent, no binaries | Self: RELEASE-RC. Cross: payload policy A=0 B=12 C=1 D=0 E=2. QA: built twice byte-identical, verify exit 0, licence hashes match RELEASE-RC table, 4 tamper probes (local/mid/EOCD) all refused |
| 11 | Framework hardened, parity exact | qcc flags | qcc flags | qcc flags | 478 tests, fuzz 352,000 ad-hoc + 85,150 in-suite, 4 bug classes fixed, native 2,839 vectors | Self: TEST-RESULTS/RELEASE-RC. Cross: C==Python. QA: ci.sh exit 0 (478), coverage trace re-run exact (below), gcc+clang parity byte-identical sha256 `27d37da3…`, `make qnx` refuses without qcc |

### Bugs found by independent QA Phase 7 and FIXED

1. **Stale version example (cross-team drift):** rendered Updates
   screen correctly claims no version number, but SCREEN-SPECS /
   BINDING-CONTRACTS / QA-PHASE7-UI carried a pre-RC format example
   while the bundle is 7.0.0-rc1. Fixed in generator + regenerated
   SCREEN-SPECS (1-line diff) + contracts + QA doc; checker now
   guards current-status design docs against the stale example and
   pre-notice-only AirPlay wording (negative self-test added).
2. **DESIGN.md current sections** still said AirPlay "optional"
   (and RoadJet entry name) contradicting the Phase 7 notice-only
   terminology. Fixed to notice-only / Road Jet.
3. **Entry-count wording:** "59→65" in TEST-RESULTS/COVERAGE is the
   test-fixture bundle (incl. extra doc); RC bundle is 64 entries.
   Clarified in both docs so the numbers cannot be conflated.
4. **Parked pack precondition** cited the Phase 6 test count;
   updated to 478 at Phase 7 close.
5. **Roadmap phase-name clash:** roadmap "Phase 6 parked / Phase 7
   drive" vs build phases 2–7. Renamed Build Phases 1–7 (PC, done)
   vs Car Phases A–B (parked/drive, gates unchanged); README /
   CHANGELOG / user-guide reconciled to Phase 7 final counts, old
   numbers retained only where clearly historical.

No code defects found beyond the checker guard gap in (1); no
severity-flagged unfixed bugs. Pre-existing note: `docs/audit.md`
contains a GitHub handle from upstream evidence (not Phase 7, no
VIN/personal data; only VIN-shaped strings in tree are fake test
fixtures).

### Exact final counts (independent QA close)

- Tests: **478** (`./ci.sh` exit 0, `Ran 478 tests … OK`; 462 Phase 6
  + 16 Phase 7).
- Coverage at 478 (stdlib trace, QA re-run exact): mdeck
  **4485/4739 = 94.64%**, release_core 675/746 = 90.48%,
  installer_core 880/927 = 94.93%, grand **6040/6412 = 94.20%**.
- Screens: **25 + 10 state renders**; gallery contact sheet
  3800×2430; hero-car 1440×540 md5 `d18b1203…` (v3, UNVERIFIED).
- Checker: exit 0, **259 output lines**, ALL CHECKS PASS (HU touch
  18/18, installer 7/7, dims 26/26, contrast 36/36 night + 32/32
  day, focus 25/25, state focus 99/99 +6 redirect +20 N/A = 125,
  hero band PASS, state dims 10/10, terminology/gallery PASS,
  self-test PASS).
- Fuzz: **352,000 ad-hoc** (2×176,000) + **85,150 in-suite**
  (category sums re-added by QA: 176,000 and 85,150 exact).
- Bundle: **7.0.0-rc1, 33,447 B, sha256
  `f56f150a15b493cd87f5d3f9307be1b03c1d4c2054e9d166b7caed2cec885a53`**,
  chain_root `bd87fb48…`, 64 entries, UNSIGNED, build-twice
  byte-identical.
- Native parity: **2,839 vectors**, gcc == clang byte-identical,
  output sha256 `27d37da3…`; QNX build refuses (no qcc/SDP).
- Registry: **36 ECUs**, 17 quick, KAFAS 0x5D.
- Gaps: G1–G15 (13 closed-procedurally/spec with named deferred
  remainders, 2 deferred-only), A1–A12 dispositioned, backlog 32
  (13 CLOSED host/spec, 19 DEFERRED). None silent.

### Still UNVERIFIED / blockers (Phase 7 close)

On-car everything: PASS-SCAN Session 1 (pack ready, probe-tool
decision + the maintainer go-ahead needed), PASS-CLUSTER, touch/swipe, DID
scalings, DA2E encoding, FLM01 map, lease wire behaviour. QNX
payload: licensed SDP 6.5 host + porter framework libs + Go
installer port. the maintainer decisions: tune vendor, AirPlay GPL in/out,
RoadJet in/out, hero likeness/artwork route, signed-update design.
Bundle UNSIGNED (out-of-band hash only). Nothing installed on the
car, nothing pushed, no authors contacted, NBT-AAD untouched,
read-only default, AirPlay GPL separate, licences preserved, no
BMW proprietary data.

## Build Phase 8 triple-check (2026-12-13/14, independent QA — delivery summary)

Independent QA did not author Phase 8 work. Scope: Team 1's
`docs/delivery-summary.md` (354 lines as received) checked line by
line against README / CHANGELOG / roadmap / this file /
parked-session-pack / DESIGN / RELEASE-RC / v1-manifest /
payload-map / GALLERY / HERO-JUDGEMENT, plus mechanical re-measure
(personally re-run, team numbers not trusted). Team 2
(`design/QA-PHASE8-UI.md`) and Team 3
(`framework/QA-PHASE8-FRAMEWORK.md`) landed after that QA pass;
their results were verified from those source files and folded
into the marked rows/counts below in the final fold-in QA —
Phase 8 is complete, no slots remain open.

Format per claim: claim → CalgonDD → iDriveDeck → OwlDrive →
MDeck → 3 checks (self / cross-build / independent QA).

| # | Delivery claim | CalgonDD `e1c34a2` | iDriveDeck `9c947a5` | OwlDrive `13c2ecd` | MDeck | 3 checks |
|---|---|---|---|---|---|---|
| 1 | Car profile: 2019 F90 pre-LCI, `NBTevo_W20204I`, 1440×540, twin DME 0x12 R / 0x13 L never merged, 36 ECUs, KAFAS 0x5D | W20204I profile | W20204I profile, single-DME | Y-pair framework, 0x5D candidate | Exact-car only, banks never merged | Self: README/manifest/pack agree. Cross: pins/profiles Phase 7 rows. QA: registry JSON recomputed — 36 ECUs, 17 quick, KAFAS 0x5D `corrected_from 0x50`, 0x12+0x13 present |
| 2 | Pins/licences: CalgonDD v1.8.9 MIT + GPL-3 AirPlay separate; iDriveDeck MIT in `source/`, no `packages/*.zip` redistribution; OwlDrive v2.34 MIT, design adopted not co-installed | MIT core, GPL receiver | MIT `source/` only | MIT + attribution | Rebuild from source, notices kept, AirPlay separate-or-drop | Self: README source table. Cross: manifest §3 licence column. QA: bundle `licenses/` listing re-measured (MIT×3 + OFL + GPL/PolyForm excluded notices, 64 entries) |
| 3 | NBT-AAD v1.9.131 untouched, PolyForm excluded, never staged/modified; no BMW data/VIN, nothing pushed, no authors contacted | — | — | — | Android Auto owner stays NBT-AAD | Self: README/manifest/RELEASE-RC. Cross: payload class D=0 in-block. QA: rebuilt bundle contains no NBT-AAD entry; delivery text claims no car contact |
| 4 | Allocation 260–274 = 15: 10 core 260–269, 270 optional/default-included, 271 optional notice-only, 272 conditional, 273/274 reserved; default set 11 (260–270); renumbered to avoid 243–248 | Holds 243/244/246/247/248 sides | Holds other sides, max 248 | Max 136 | Fresh block, legacy retired to backup | Self: manifest §2 table + §3 title (10+2+1) + 273 row + 274 §2. Cross: payload-map §4, GALLERY allocation line. QA: arithmetic 10+2+1+2=15, default 260–270=11; **README verdict shorthand summed to 13 — FIXED (below)** |
| 5 | Read-only default; writes parked + speed-0 + hand-back or excluded; xDrive write + ungated exhaust excluded v1 | MStrobe gates OFF upstream | BEAMer Gxx-untested | xDrive gated, exhaust ungated | Gates compiled IN, exclusions kept | Self: manifest §3 R/W column, §5.8. Cross: Phase 7 row 5. QA: delivery wording matches manifest; no write claimed as done |
| 6 | Framework 478 host tests, `./ci.sh` exit 0; coverage mdeck 94.64% (4485/4739), grand 94.20% (6040/6412); `--apply` refused, no car path | — | — | Sim harness adopted | Host/synthetic only | Self: RELEASE-RC + COVERAGE. Cross: README/CHANGELOG Phase 7. QA: **re-ran `./ci.sh` personally — exit 0, `Ran 478 tests … OK`, invariants OK incl. `--apply` refusal**; coverage fractions re-divided (94.640% / 94.198% → stated roundings exact). Coverage itself not re-traced this phase (Phase 7 QA re-ran trace exact) |
| 7 | Fuzz 352,000 ad-hoc + 85,150 in-suite, 0 bugs after fixes, 4 bug classes fixed Phase 7 | — | — | — | Hardening sweep | Self: RELEASE-RC category lists. Cross: README/CHANGELOG. QA: category sums re-added — ad-hoc 176,000×2=352,000, in-suite sums to 85,150 exact; 4 classes listed in RELEASE-RC. **Phase 8 Team 3 hardening folded in: new-seed fuzz 20270111+20270112 = 352,000 + probe 20270113 = 33,000, 0 bugs, 0 code changes (framework/QA-PHASE8-FRAMEWORK.md)** |
| 8 | Native parity 2,839 vectors, gcc == clang byte-identical | qcc flags | qcc flags | qcc flags | Portable C99 host parity | Self: RELEASE-RC. Cross: Phase 6/7 rows (same output sha). QA: not re-run this phase (no framework change in scope; Phase 7 QA verified personally) — stated as Phase 7 result in delivery, correct. **Team 3 Phase 8 re-verification folded in: 2,839 vectors gcc==clang byte-identical, same output sha** |
| 9 | RC bundle 7.0.0-rc1, 33,447 B, sha256 `f56f150a…885a53`, 64 entries, reproducible, licence bundle inside, rehearsal from packaged bundle foreign byte-identical; no QNX binary, cannot install | MIT/GPL split in licences | MIT, zips never redistributed | MIT + OFL | Rehearsal bundle of manifests/descriptors/notices, UNSIGNED | Self: RELEASE-RC table. Cross: payload classes. QA: **rebuilt personally — 33,447 B, sha256 `f56f150a15b493cd87f5d3f9307be1b03c1d4c2054e9d166b7caed2cec885a53`, chain_root `bd87fb48…`, 64 entries, `signed: false`, verify exit 0**; entry list inspected (manifests/XML/notices/licences only, no `.so`/binary) |
| 10 | UI 25 screens + 10 state renders; checker ALL PASS (HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36 night + 32/32 day, focus 25/25, state focus 99/99, state dims 10/10, terminology/gallery PASS); 13 HU + 7 installer + 5 first-run | Guides/terms | Changelog terms | Touch/changelog terms | One design system, mocks only | Self: DESIGN Phase 7 note + GALLERY. Cross: README/CHANGELOG. QA: **re-ran `check_ui.py` personally — exit 0, 259 lines, RESULT ALL CHECKS PASS with exactly those counts**; PNG census re-measured 25 screens (01–13 + 21–25 at 1440×540, 14–20 at 1280×800) + 10 states. **Phase 8 Team 2 visual QA folded in: 37 images viewed (25+10+hero+gallery), 2 terminology defects fixed at source (05 AirPlay 'Receiver separate · status only'; 12 breadcrumb/rail 'Service'), checker hardened with negative self-test, ALL PASS exact line in design/QA-PHASE8-UI.md, hero v3 byte-identical md5 d18b1203... likeness UNVERIFIED, gallery regenerated 3800x2430, other renders byte-identical** |
| 11 | Touch/controller first-class; HU targets ≥76×76 inside x180..1140; proven key row only 36 px x316..1124; swipe unverified, tap equivalents | Controller-only FS | Controller-only FS | 36 px key row car-tested v2.23 | ≥76 px is drawn padding until Block 4 tap proof | Self: manifest §1/§3 touch column. Cross: DESIGN touch spec. QA: delivery sentence qualified in QA fix — ≥76/x180..1140 is HU/onboarding; installer desktop mocks have separate target rules (checker installer 7/7). On-car touch still UNVERIFIED, stated |
| 12 | Hero v3 original drawn pre-LCI profile, stylized, likeness UNVERIFIED, the maintainer judges | — | — | — | No logos/photos/traced assets | Self: HERO-JUDGEMENT Phase 7 pass. Cross: DESIGN Phase 7 note. QA: `hero-car.png` re-measured 1440×540, md5 `d18b1203ea7f86e8d774a02226c47ba5` exact; likeness not claimed. Round counting clarified (below) |
| 13 | Parked pack 484 lines, Blocks 0–7, 160 min + close-out, minute table, abort criteria, evidence bundle, G1–G15/A1–A12/backlog 32 dispositioned, DA2E conflict neither rule adopted | DA2E rule A (`mstrobe_worker.c`) | DSC-specific, not EGS | DA2E rule B (`xdrive_g30.c`) | Fail-closed, capture Block 5 | Self: pack §0–§2 + phase7-improvement. Cross: Phase 7 rows 1–8. QA: `wc -l` 484 exact; delivery minute table diffed vs pack §2 — identical clocks/blocks/gates; allowlist, F190-never, voltage-placeholder, Run C fallback, NOT OBTAINED evidence rule all match pack §1/§8/§9 |
| 14 | Payload map 260–274, classes A=0 B=12 (260–270, 272) C=1 (271) D=0 E=2 (273, 274); 255/255 cited paths verified | Embedded payload only | Zip payloads no-redistribute | Prebuilts Y-pair | Zero stageable QNX entries today | Self: payload-map §1/§4. Cross: RELEASE-RC classes. QA: sums 0+12+1+0+2=15; roadmap Phase 4 omitted D — **FIXED**; 255/255 is Phase 4 mechanical result, labelled by source in appendix, not re-run this phase |
| 15 | No QNX payload; needs licensed SDP 6.5 + porter HU framework libs (proprietary, not bundled); `make qnx` refuses without `qcc` | Needs SDP + framework pair | Same | Same | Correct refusal, not a bug | Self: RELEASE-RC blockers + QNX-PORT. Cross: payload-map §1 three reasons. QA: consistent across README/roadmap/delivery; no build claimed |
| 16 | Bundle UNSIGNED; hash chain = tamper-evidence vs manifest, not authenticity; no signing key invented | — | — | — | Out-of-band sha256 comparison only | Self: RELEASE-RC signed row. Cross: verify output wording. QA: rebuilt bundle `signature: null, signed: false`; delivery wording exact |
| 17 | DID scalings unproven; only boost 4205 + oil pressure 586F corroborated across two codebases, neither F90-read; unknown renders `--`; load-state unverified after Session 1 | 4205 F22-proven only | dme8ff rows unread on car | B58/MG1 scalings | 21-DID capture both banks idle + ~2,500 rpm | Self: manifest §5.2 table. Cross: pack Block 5 (21-DID list, 84-record validation). QA: 4205/586F arithmetic-identical rows confirmed in manifest; delivery claims no scaling as proven |
| 18 | DA2E unresolved + FLM01 channel→lamp map incomplete (front indicator/DRL/low-beam unmapped); MStrobe untrusted until captured; FLM01 separate later session | DA2E rule A | — | DA2E rule B | Fail-closed | Self: pack §0/Block 5, flm01 protocol separate-session rule. Cross: Phase 7 rows 3–4. QA: delivery matches; no channel invented |
| 19 | Percentages: PC phases / installable-today 0% / overall ~45–55% judgement, denominators stated, phase-count 78% explicitly rejected as flattering | — | — | — | No inflated headline | Self: roadmap phase list. Cross: A=0 + 0/12 built + 0 car sessions. QA: 0% exact (A=0). **Denominator drift FIXED and Phase 8 now closed: Build Phases 8/8 PC cycles complete (100% of that denominator only); phase-count alternative 8/10 = 80% still rejected as headline; installable exact 0%, overall 45–55% judgement unchanged (Phase 8 added QA evidence, no car/QNX progress).** 45–55% labelled judgement with basis, not derived from phase count — not inflated |
| 20 | Decisions 1–7 (tune vendor, AirPlay GPL, Road Jet, hero, Session 1 + probe tool G1 routes a/b/c, QNX SDP host, signed updates 273) | AirPlay GPL separate-or-drop | RoadJet ≤8 km/h | NOT TESTED wording | No default silently chosen | Self: manifest §5.7/§3, pack §1.1 G1, RELEASE-RC blockers. Cross: README blockers. QA: each decision traces to a named gate; route (b) = NOT TESTED never PASS/FAIL, no HU probe in `framework/` — matches pack |
| 21 | Session 1 outcomes PASS-SCAN / NOT TESTED / FAIL + PASS-CLUSTER separate, neither rounds up; PASS-SCAN ≠ install authorisation; connector clash = NO_GO_INSTALL_PLANNING; rollback before drive; no writes in motion | Write paths excluded | Tune/BEAMer excluded | xDrive/exhaust excluded | Evidence only, the maintainer go/no-go on day | Self: pack §5 verdict rows + §8 abort. Cross: roadmap Car A/B gates. QA: five verdict rows, gate ECUs (ZGW 0x10, KOMBI 0x60, BDC 0x40, DME 0x12/0x13, HU 0x63 control), PASS-CLUSTER UNVERIFIED-if-no-log wording all match pack/profile |
| 22 | Gallery pointers: contact sheet 3800×2430 all 25 labelled, GALLERY.md index, individual screens, states/, hero + judgement; mock values, nothing installed | — | — | — | Start-at-gallery guidance | Self: GALLERY.md. Cross: checker gallery guard. QA: contact sheet re-measured 3800×2430 exact; GALLERY lists 25 rows; states/ census 10 |
| 23 | Appendix verification table (21 rows) + historical numbers labelled superseded (293/364/462 tests, 95.6% coverage) | — | — | — | Source file named per claim | Self: each appendix source opened. Cross: README vs CHANGELOG vs source doc. QA: all 21 rows verified against named sources + re-measure above; historical figures appear only in historical phase sections (CHANGELOG Phase 3/4, README Phase 6 labelled superseded) |

Claims checked: 23 grouped claim rows covering every numbered/
factual claim in the 354-line summary (profile, pins, allocation,
tests, coverage, fuzz, parity, bundle, screens, checker, hero,
pack, payload, percentages, decisions, session plan, gates,
gallery, appendix). No delivery claim was found false; drift was
wording/denominator only (below).

### Bugs / drift found by independent QA Phase 8 and FIXED

1. **README verdict allocation summed to 13:** "10 core +
   2 conditional/reserved + 1 v2 launcher" vs manifest/payload/
   gallery 10 core (260–269) + 2 optional (270/271) + 1 conditional
   (272) + 2 reserved (273/274) = 15, default 11. Fixed README
   verdict; delivery appendix mismatch note updated to resolved.
2. **Roadmap Phase 4 omitted D=0:** payload classes listed
   A/B/C/E only. Fixed to include "D=0 in-block (NBT-AAD outside
   the block)", matching payload-map/RELEASE-RC.
3. **Percentages denominator (Phase 8 itself):** delivery claimed
   "7 of 7 (100%)" while roadmap reconciliation adds Build
   Phase 8. Fixed delivery + roadmap + README + CHANGELOG to
   Build Phases 1–8; at final fold-in Phase 8 closed, so 8/8 PC
   cycles complete (that denominator only, not installable);
   phase-count alternative recomputed (8/10 = 80%) and still
   explicitly rejected as headline. Installable-today stays
   exact 0% (A=0, 0/12 QNX entries built, 0 car sessions);
   overall 45–55% stays labelled judgement with basis.
4. **Hero round counting:** README "7 director rounds + judgement
   rounds" read as a grand total. Verified: Phase 2 r1–r3,
   Phase 3 p3r1–p3r7 (7 director rounds, DESIGN Phase 3 + cycle 2),
   Phase 4 v2 polish (`rounds/p4-hero/`), Phase 6 cue fixes,
   Phase 7 v3. README now spells out the sequence; delivery made
   no round-count claim and needed none.
5. **DESIGN.md header (verified, not edited):** header "(Phase 2,
   Team 2)" + 5-screen table is the historical Phase 2 section of
   a chronological file (Phase 3/4/5 sections + Phase 6/7 notes
   follow; Phase 7 note + GALLERY.md carry current 25-screen
   state). Left as labelled history per file ownership; delivery
   appendix now says so explicitly so the maintainer is not misled.
6. **Touch-target scope:** delivery "every target ≥76×76 inside
   x180..1140" could read as all 25 screens. Qualified to
   HU/onboarding targets; installer desktop mocks use separate
   target rules (checker installer 7/7).

No code defects in scope; no severity-flagged unfixed bugs.
Files edited by this QA: `docs/delivery-summary.md` (354 → 369
lines at independent-QA close; 385 after final Team 2/3 fold-in),
`README.md`, `CHANGELOG.md`, `docs/roadmap.md`,
`docs/qa-triple-check.md` (this section); final fold-in also
`framework/README.md`, `docs/f90-profile.md`,
`docs/owldrive-addendum.md` (stale-defect fixes). Not edited:
design PNGs, framework code, team QA docs, DESIGN.md.

### Exact counts (Phase 8 final, Team 2/3 folded in)

- Tests: **478** re-run personally (`./ci.sh` exit 0, Ran 478 OK);
  Team 3 Phase 8: **478 unchanged, 0 bugs, 0 code changes**.
- Checker: **ALL CHECKS PASS**, 259 output lines at independent-QA
  re-run (260 at final fold-in re-run after Team 2 checker
  hardening, exit 0, identical RESULT line), re-run
  personally (HU touch 18/18, installer 7/7, dims 26/26, contrast
  36/36 night + 32/32 day, focus 25/25, state focus 99/99,
  state dims 10/10, terminology/gallery PASS). Team 2 Phase 8:
  **37 images viewed (25 screens + 10 states + hero + gallery),
  2 terminology defects fixed at source** (05 Settings AirPlay
  `Runs alongside` -> `Receiver separate · status only`; 12
  Service breadcrumb/rail `Tools` -> `Service`), checker hardened
  with negative self-test, checker ALL PASS (exact RESULT line in
  `design/QA-PHASE8-UI.md`), hero v3 kept byte-identical md5
  `d18b1203...` likeness UNVERIFIED, gallery regenerated
  3800x2430, all other renders byte-identical.
- Bundle: **7.0.0-rc1, 33,447 B, sha256
  `f56f150a15b493cd87f5d3f9307be1b03c1d4c2054e9d166b7caed2cec885a53`,
  64 entries, UNSIGNED**, rebuilt + verified personally; Team 3
  Phase 8 rebuild exact (same size/hash/entries, tamper 4/4
  refused, licence audit PASS) — delivery-summary hash/size
  unchanged and still correct.
- Registry: **36 ECUs, 17 quick, KAFAS 0x5D** (JSON recomputed).
- Screens: **25 + 10 states** (PNG census + dims re-measured);
  gallery **3800×2430**; hero **1440×540 md5 `d18b1203…`** v3
  UNVERIFIED.
- Parked pack: **484 lines** (`wc -l`); delivery summary
  **385 lines** after final Team 2/3 fold-in (369 at
  independent-QA close).
- Allocation: **15 connectors 260–274** (10+2+1+2), default
  **11**; payload **A=0 B=12 C=1 D=0 E=2**.
- Fuzz/parity/coverage: Phase 7 figures (352,000 + 85,150; 2,839
  vectors; 94.64%/94.20% at 478) plus Team 3 Phase 8: **new-seed
  fuzz 20270111+20270112 = 352,000 + extra-surface probe
  20270113 = 33,000, 0 bugs; coverage identical mdeck 94.64% /
  grand 94.20%; native parity 2,839 gcc==clang; licence audit
  PASS**. Stale defects Team 3 flagged (framework/README.md
  unlabelled Phase 4 293/95.6% + missing current 478, Phase 7
  fuzz line omitting second seed/352,000, registry-JSON `0x50`
  ambiguity in docs/f90-profile.md + docs/owldrive-addendum.md)
  fixed in final fold-in.

### Still UNVERIFIED (Phase 8 close)

On-car everything: PASS-SCAN Session 1 (probe-tool
decision + the maintainer go-ahead), PASS-CLUSTER, touch/swipe, DID
scalings, DA2E encoding, FLM01 map, lease wire behaviour,
accent probation, SaveDiag caps, day/night signal. QNX payload:
licensed SDP 6.5 host + porter framework libs. the maintainer decisions:
tune vendor, AirPlay GPL in/out, RoadJet in/out, hero
likeness/artwork, signed-update design. Bundle UNSIGNED
(out-of-band hash only). Nothing installed on the car, nothing
pushed, no authors contacted, NBT-AAD untouched, read-only
default, AirPlay GPL separate, PolyForm excluded, licences
preserved, no BMW proprietary data.

Verdict: delivery summary PASS as an honest Phase 7-final
delivery document after the wording/denominator fixes above;
**Phase 8 complete — Build Phases 8/8 PC cycles done,
installable today exact 0%, overall 45–55% judgement unchanged.**
Team 2 (37 images, 2 fixes, checker ALL PASS) and Team 3 (0 bugs,
478 unchanged, 352,000+33,000 fuzz/probe, bundle/coverage/parity
exact, licence PASS) folded in above.

## Phase 5 cycle 2 — independent QA (adversarial, execution-verified; appended late)

QA did not author cycle 2. Claims were re-run by execution at cycle-2
close (ci **405**, checker ALL PASS below); Phases 6–8 landed in this
tree before this section was appended, so current-tree counts differ
and are stated separately. Fixes were applied to the current tree
without regressing later phases. Nothing on car, nothing pushed, no
authors contacted, licences preserved, read-only default, writes
gated, NBT-AAD untouched, AirPlay GPL separate/excluded, `--apply`
refused (ci invariants + CLI tests). README/CHANGELOG/roadmap
untouched (coordinator's).

### Claim verification (cycle-2 close, exact)

| Claim | Verdict | Evidence (independent re-run) |
|---|---|---|
| T1 rehearsal 22 steps / 8 deviations | PASS shape, evidence gate FAIL → fixed | 22/22 rows ok, 8/8 deviation decisions exact (sag ABORT, PASS-SCAN FAIL_VERDICT_STOP, busy FAIL, KAFAS CONTINUE_WITH_FINDING, external-missing ABORT, one-DME STOP_BLOCK, clash NO_GO_INSTALL, touch CONTINUE_WITH_FINDING). But manual evidence was truthiness-only (below) |
| T1 DID capture 84 records + validator | PASS count, validator holes → fixed | Synthetic sheet 84 records = 2 states × 2 banks × 21 DIDs, COMPLETE, DA2E 4. Bypasses found/fixed below; VIN tokens (lower/underscore) refused, masked shape only |
| T1 fuzz 250 cases, 45996 requests, 0 violations; 24 tests; suite 388 at T1 close | PASS exact | Default fuzz reproduced: 250 cases, **45996** wire requests, totals ok 4879/faults 2276/no-answer 1093/refused 752, PASS-SCAN 59 pass/191 fail, 250 partials, 0 violations. New seeds 1 + 999983 (50 cases each) also 0 violations. 388 = 364 + 24 arithmetic |
| T2 state focus 125 cells 99/6/20; checker ALL PASS incl. hero band | PASS exact, destructive-default gap → fixed | Checker exit 0 at close: HU 18/18, installer 7/7, dims 26/26, contrast 32/32, focus 25/25, **state 99/99 (+6 redirect, 20 N/A = 125)**, hero band PASS (day mean RGB 63,81,102 vs night 59,77,99), day contrast 32/32, state dims 10/10, self-test PASS. Day launcher/boost viewed: door band is opaque paint, no white two-tone band; hero still stylized (tall cabin/long hood), not photo-exact pre-LCI F90 — the maintainer judges |
| T2 SCREEN-SPECS 809, BINDING-CONTRACTS 388, EMULATOR-WALKTHROUGH 107 elements once | PASS exact | `wc -l` 809/388 at close; walkthrough tap rows recounted **107** = sum of FOCUS orders over 25 screens, each focusable element once (+1 disabled tap, variant-disabled spot taps are extra and stated). Generators idempotent on re-run (sha256 unchanged) |
| T3 C vectors 2784 parity gcc+clang+ASan | PASS exact at close, overflow/config holes → fixed | Category census summed **2784** (allow 1039, bal 236, alloc 125, reply 117, gate 18, config 13, bal_reset 4 + guardrails 1232). Current tree: 2839 vectors, gcc 13.3 == clang 23.1 byte-identical, ASan+UBSan clean, sole export pluginAppInfo, QNX refuses without SDP |
| T3 installer contracts 14–20 + nocar/error | PASS, honesty gaps → fixed | 9 contract screens (14,14-nocar,15,16,17,17-error,18,19,20) bound, gaps named not faked. Holes below |
| T3 release format-2 chain, tamper 59 files + 19 mutations, unsigned honest | PASS exact | 59 entries at close (65 now, +6 licence files Phase 7), every-file byte-flip refused, 19 manifest-field mutations refused, rehash-without-rechain and rechained-canonical refused, fully-rechained extra doc verifies = stated unsigned limit (signed=false, out-of-band sha256 required). Extra code/excluded-name hole fixed below |
| T3 fuzz 30k HSFZ etc; ci 405 | PASS exact | HSFZ 20 seeds × 1500 = 30000, lease-queue model 30000, heartbeat decision 30000, journal mutation 12000 + 300 crafted-recover, all in suite; ci at close **405 tests OK**, invariants OK |

### Bugs found by independent QA (cycle 2) and FIXED

Regression tests: `framework/tests/test_qa_phase5_cycle2.py`
(**21 tests**). Two pre-existing test expectations updated with the
fix (17-progress effective default focus; journal planted-.tmp).

1. **Rehearsal evidence fail-open**: `validate_evidence` was
   truthiness-only — `charger_on="no"`, `voltage_v="banana"`/NaN,
   `block_260_274_free="false"`, `foreign_byte_identical="no"`,
   `capture_validates="no"` all passed every manual abort gate.
   Strict per-field types now (bool is True, voltage finite
   8–17 V, tamper yes/no, positions exactly P/R/N/D, unknown
   fields rejected).
2. **DID validator bypasses**: rounds=[A] or [A,A] with A+B records
   validated COMPLETE (no B voltage evidence); candidate decodes
   were free-form (`{"verified_boost_kpa": 99999}` COMPLETE — now
   recomputed from raw bytes, exact); whole state copied across
   banks validated COMPLETE (now refused); DA2E identical P/R/N/D
   and 4300 1-byte length trap labelled COMPLETE (now PARTIAL);
   ok-record with NRC and refused-record with decodes passed;
   `parse_did_reply` accepted empty payload as ok.
3. **State-focus destructive defaults**: checker only forbade
   Clear/Service/Restore as variant defaults; gate-state defaults
   on Start install / Make backup / Arm timer / Apply / Use M Dark
   passed. `STATE_NEVER_DEFAULT` now covers write/arm primaries
   (base normal-state primary defaults unchanged). Hero-band
   threshold 140 let a light-grey (140,140,140) band pass; now 115
   (paint mean ~82).
4. **Installer-core honesty/type holes**: `tune_vendor_confirmed=
   "no"` (truthy) passed the tune gate in `gate()` and
   `build_plan` (now `is True` everywhere, incl. `with_airplay`);
   forged nested Result data crashed `screen_state`
   (android_auto="x", progress steps [{}], legacy_back=[1] —
   now degrades to unknown rows); 17-progress `default_focus`
   pointed at disabled cancel-safely (effective default is now
   first enabled or None, contract default kept separately).
5. **Release extra-file hole**: `tools/evil.py`, `nbt_aad.txt`,
   `airplay/evil.txt` built and verified clean. Extras are now
   .txt/.md documents only and must not name an excluded
   component, in builder and verifier (canonical licence/app
   names unaffected). The fully-rechained extra *document* limit
   remains, stated unsigned.
6. **Journal false recovery + symlink + dup keys**: recovery with
   both copies of a journalled folder missing reported
   "recovered" (data loss as success — now blocked, journal
   kept); symlinked `MDeck-Backup-*` subdir moved an outside
   folder into Plugins/ (roots were checked, subdir was not);
   duplicate JSON keys last-won. Journal write now fsyncs.
7. **Temp-file deletion**: bundle build, installer save and
   journal write unlinked any pre-existing `.tmp` file (deleted
   a planted "precious" file in probe). All three now use unique
   O_EXCL temps and clean up only their own.
8. **C fail-open/UB**: NaN voltage config made every comparison
   false and `mdeck_voltage_check` returned OK at 11.0 V with an
   ancient sample (now config-validated in the check, fail
   closed); balance on/off counters at INT_MAX were signed-
   overflow UB under UBSan (now saturating, like accent healthy).

### Exact final counts (QA close, current tree)

- `./ci.sh` exit 0: **499 tests** (478 Phase-8 tree + 21 QA
  cycle-2), invariants OK (allocation/registry/action-blocks/
  stdlib/apply-refused/payload-policy).
- Design checker exit 0: HU 18/18, installer 7/7, dims 26/26,
  contrast 36/36 (Phase 7+), focus 25/25, state focus 99/99
  (+6 redirect, 20 N/A = 125), hero band PASS, day contrast
  32/32, state dims 10/10, terminology/gallery PASS, self-test
  PASS. Walkthrough 107 tap rows recounted; generators
  idempotent.
- Native: 2839 vectors gcc == clang byte-identical, ASan+UBSan
  clean. Cycle-2-close figures (405 ci / 2784 vectors / 809+388
  design lines / 59 bundle files) verified above as historical.

### Still UNVERIFIED (cycle 2)

On-car everything: parked-session execution, PASS-SCAN full §6.3
evidence, DID scalings/DA2E encoding (validator proves sheet
shape, not scaling truth; synthetic=False sheets and identical
individual DID values across banks cannot be distinguished from
real data by format alone), touch/focus incl. 36 px key row vs
≥76 px mocks, day/night signal and glare, hero likeness (the maintainer),
voltage thresholds, QNX compile/link/ABI, GUI binding beyond
core+mock contract, signed updates (bundle unsigned; rechained
extra document still verifies by design), lease wire fairness
(in-process model only; frozen/backwards clock is outside the
monotonic assumption), journal recovery vs a live publish
(cooperative lock cannot distinguish crash from concurrent
holder), C classify empty/truncated reply = ACCEPT meaning
"not stale" only (engine malformed handling downstream is the
guard). Nothing installed, nothing pushed, no authors contacted,
NBT-AAD untouched, AirPlay GPL separate.

## Phase 9 Team 3 triple-check (write payload vs upstreams)
| Behaviour | CalgonDD | iDriveDeck | OwlDrive | MDeck Phase 9 |
|---|---|---|---|---|
| Exhaust flap | twin-DME probe/ownership/hand-back `collector.c:629-716` | `2F 60 FD` worker bytes | ungated `exhaust_flap.c` 0x12 only | twin 0x12/0x13, confirm+park, 1s re-send, auto hand-back, one owner |
| xDrive | — | G-series DSC notes, read-only profile | `xdrive_g30.c` DBE1 capability/park/NRC21/read-back | OwlDrive pattern; DSC_G11 F90 unverified, capability gates write |
| CBS reset | `cbs.h` owners/offered/15B reset/reset-took | — | — | exact bytes, one item, confirm, re-read, no date built |
| Fault clear | MCodes DME clear+re-read | EngineCodes clear+re-read | Health scan design | per-ECU full 36, snapshot+confirm codes, single-send, re-read |
| Tune slot | BM3/MGF/MHD question+read-back | MhdMaps/BM3/MG tables | MHDMapSwitch | one vendor profile, no trial sends, restore previous |
| QNX build | SDP 6.5 + private pair | SDP 6.5 + SSH pair + myQNX guidance | SDP 6.5 ABI-exact, anti-clang-shim | docs/qnx-host-options.md, UNVERIFIED marked |
Evidence: 532 tests, ci.sh exit 0, pipeline 8 steps, installer
screens 14-20 render proof. Tier built+mock-tested, not car-proven.

## Phase 9 independent QA + integration (2026-12-14, PC only)

Canonical decision: **9.2.1-rc1 supersedes both** 9.2.0-rc1 and the
9.1.x candidate. Rationale: 9.2 fills 267/268/proper-265/266 from
carved CalgonDD payload (9.1 substitutes BEAMer/DeckAppearance, no
267/268, extras 109/112/118 always-on); 9.2 installer had foreign-
connector refusal 9.1.0 lacked. No merge of the two bundles: same
renumber method, 9.2 is a strict superset selection. Version bumps
unique, superseded versions never reused; 9.2.0 zip removed from
dist (hash retained here), 9.1.1 builder-only.

### Claim verification (independent re-run)

| Claim | Verdict | Evidence |
|---|---|---|
| 9.1.0-rc1 2,414,969 B sha 99825644..., 82 entries | PASS exact | rebuilt byte-identical; manifest ids read back 260-266,269,270,109,112,118,272x3; 30 ELF32LE; licences MITx3+NOTICE; no NBT-AAD/diagbridge/AirPlay |
| 9.2.0-rc1 19,427,905 B sha 16e0b8b3..., 181 entries | PASS exact | rebuilt byte-identical = dist; ids 260-271,272x3,274,105,112,118; 55 ELF32LE; licences MITx3+source+Owl notices+Barlow OFL, AirPlay GPL/LGPL/OpenSSL/llhttp+source zip separate; no NBT-AAD/diagbridge |
| Synthetic install/rollback, foreign NBT-AAD identical | PASS both | dry-run unchanged; install folders exact; NbtAad hash identical mid-install; rollback snapshot byte-identical; replaced folder restored |
| Tamper refused, --apply refused | PASS | payload byte-flip refused by hash both; --apply exit 2 in both builders + both installers |
| Connector = manifest config | PASS | OwlDrive car_install.py:393 set_manifest_slot, :749 slot lives only in manifest; PANELS_OK 1440x540 :160; early-beta framework :237 |
| W20204I = V20153I, Boost/Shift/EngineCodes on F90 | PASS | iDriveDeck COMPATIBILITY.md W20204I row (maintainer report); framework pair hashes identical in both bundle manifests |
| MStrobe shipped gates OFF | PASS | mstrobe_worker.c:83 MSTROBE_GATES default, :37 installer build has none |
| Flap variant bytes | PASS exact | workers FLAP_FORCE == CalgonDD collector.c flap_force table (03E8/2328, 1999FF/E666FF, 0333/1CCD); twin 0x12+0x13 |
| xDrive DBE1 / ExhaustOwl single-DME | PASS | OwlDrive xdrive_g30.c:4-6, libExhaustOwl.cpp:2 ungated 0x12 |
| iDriveDeck licence | PASS | no root LICENSE (verified absent), source/LICENSE MIT; bundle ships notice; personal install, public redistribution still labelled |
| Native workers 862 vectors, +17 tests | PASS | ci native stage 2839 + 862 lines, ASan/UBSan OK |
| Emulator 25+10, 19 write frames, checker ALL PASS | PASS | re-ran emulator + checker exit 0; 154 focus checks, 11 writes, 7 refusals; contact-write-flows.png (2920x1398) director-viewed: Cancel defaults, witness rows, mock/not-car-proven labels, STOP default, gate-blocked frame |
| CI 533 before bundle tests | PASS, now 541+11 | ci.sh exit 0 Ran 541 (533 + 8 QA regression); bundle Ran 11 OK; total 552 |

### Bugs found by independent QA and FIXED (both installers)

Regression: `framework/tests/test_qa_phase9_installable.py` (8 tests).
1. **Unlisted zip entries installed**: hash check covered only
   manifest-listed files; adding `apps/<App>/evil-qnx` +
   `apps/<App>/../escape.txt` installed both, rc 0. Now duplicate/
   extra/traversal entries and malformed app rows refuse.
2. **Journal traversal**: rollback journal `added:["../victim"]`
   deleted an arbitrary directory, rc 0. Journal folders must now
   be single path components.
3. **9.1 candidate had no foreign-connector refusal**: foreign
   holder of 260 installed over, rc 0. Now conflicts refuse
   (dry-run exit 1), matching routes installer. Tune arg choices.
4. **Gateway 999.999.999.999 accepted** (regex only). Now
   ipaddress.IPv4Address, unspecified/multicast refused.
5. **Backup inside Plugins allowed** (pollutes plugin dir, breaks
   rollback shape). Backup/Plugins overlap now refused; existing
   journal in backup refused (second-install clobber).
Fixes bumped versions: 9.2.0-rc1 -> **9.2.1-rc1** (19,428,697 B,
sha256 19f3ed31...70a63, rebuild byte-identical), 9.1.0-rc1 ->
9.1.1-rc1 (2,416,120 B, sha256 913b9260...7795, /tmp only).
Adversarial re-probe on new bundles: every case above refuses;
clean install/rollback/foreign-identical/tamper/--apply unchanged.
Also fixed `strobe_sessions` docstring drift (helper cannot gate;
caller must).

### Fuzz (new seeds)

Workers seeds 20261214/15/16 x 30,000 = 90,000 cases: 0 gate
violations (strobe/flap-force/CBS/history/restart/clear never emit
ungated; no virtual 0x0D/0x0E or bulk FE; timed ticks never 0;
flap always twin-DME). Clear emitting 14 three times in 5 cases is
the designed path (initial -> NRC21 retry -> NRC22 extended-session
erase; each retransmit only after explicit refusal, never
no-answer). Writeops VehicleGate matrix 315 combos: 0 bad
(NaN/inf/string/bool witnesses fail closed). Typed-API boundary
noted, not changed: workers.py confirm/backup args are C-int typed
(truthiness mirrors C); Python callers must pass 0/1/bool.

### Final truth

Candidate exists 11/11 default 260-270 (+271/272x3/274/extras,
273 absent); car-proven as set 0/11; MDeck-native QNX 0/15;
write features built+mock-tested (workers 260-269+272, writeops
263/264/265/266/267/269/272/273, emulator 19 frames); overall
55-65% judgement to car-proven v1. Missing: 273, twin-bank /
36-registry / MDeck UI in payload, MStrobe gates compiled in,
HealthOwlFS load proof on W20204I, cable-free scan, tune vendor,
AirPlay in/out, QNX SDP 6.5 route (entitlement/cost UNVERIFIED).
the maintainer decisions: approve parked install session, candidate set,
tune vendor, AirPlay. Nothing on car, nothing pushed, no authors
contacted, licences preserved, NBT-AAD untouched.

## Phase 10 audit-fix integration (2026-12-14, PC only)

Canonical decision: **9.3.0-rc1 slim (clean default) + full
(personal-only) supersede 9.2.1-rc1** (kept in dist as evidence,
do not install). Host RC **10.0.0-rc1 supersedes 9.0.0-rc1**
(writeops manifest changed under audit-D fixes; version bumps
with bytes, never reused; pipeline refuses both superseded
versions). Records: `docs/audit-phase10-A/B/C/D-*.md`,
`docs/phase10-fix-framework.md`, `docs/phase10-logic-fix.md`,
`docs/phase10-ui-fix.md`, `docs/phase10-improvement.md`,
`docs/phase10-ui.md`, `framework/PHASE10-FRAMEWORK.md`.

### Claim verification (integration re-run)

| Claim | Verdict | Evidence |
|---|---|---|
| Full 9.3.0-rc1 18,653,669 B, 215 entries, sha256 ec5a01d7... | PASS exact | sha256sum + sidecar `sha256sum -c` OK; builder verify 0 problems; rebuild to /tmp byte-identical (`cmp` clean) |
| Slim 9.3.0-rc1-slim 8,878,403 B, 128 entries, sha256 cbc796fb... | PASS exact | sidecar OK; verify 0; `--groups apps` rebuild byte-identical; groups=[apps] only, no AirPlay/tune/MCodes/GPL entries |
| Exact-36 units.prefs seed in both bundles | PASS | `apps/HealthOwlFS/units.prefs` byte-equal to `payload_config.units_prefs_seed()`; 36 ones/40 zeros; simulated asked set = 36-ECU registry (KAFAS 0x5D, 0x12+0x13, no 0x50) |
| Host RC 10.0.0-rc1 35,759 B sha256 b88e2da5... chain cfd6a151... 65 files | PASS exact | CLI build+verify OK UNSIGNED; pin updated in test_phase7_rc; reproducible across hashseeds (in-suite) |
| ci.sh green honestly | PASS | 602 tests OK exit 0 (was 3 failures + 1 error: RC hash pin x3, installer gateway arg x1 — both fixed at root, below); bundle/installer suite 35/35; total 637 |
| UI checker ALL PASS | PASS | re-ran `design/src/check_ui.py`: RESULT ALL CHECKS PASS (touch 18/18, installer 7/7, dims 26/26, contrast 36/36+32/32 day, focus 25/25, state focus 99/99+6+20=125) |
| Candidate/car/native denominators | PASS | manifest apps 260-270 both bundles (11/11); nothing installed on car (0/11); no MDeck QNX binary in either bundle (0/15) |

### Integration fixes (root cause, not test weakening)
1. **RC hash pin**: audit-D changed writeops manifest text, so
   9.0.0-rc1 bytes changed (e1340895...). Fix: bump host RC to
   10.0.0-rc1, recompute pin/size/chain, pipeline refuses
   7.0.0-rc1 and 9.0.0-rc1 reuse, ci invariant + docs updated.
2. **Installer gateway arg**: phase-9 candidate test did plain
   `import installer`; routes `build_bundle` had already imported
   its sibling installer as top-level `installer` (install()
   requires gateway), so the test silently got the wrong module
   depending on order. Fix: load candidate builder+installer by
   path under unique names (same pattern as phase-10/QA9 tests).
   Candidate API unchanged; routes gateway requirement kept.

### Residuals (stated, not hidden)
Authenticity is out-of-band sidecar hash only (no signing key);
AirPlay corresponding source unproven and MCodes private DTC
titles have no public binary — both personal-only, excluded from
slim; iDriveDeck packages scope is inference (public release
needs upstream grant or rebuild-from-source); HU/bind-mount
detection is path-based, TOCTOU remains in principle; design
screens 01-25 are concept and still labelled 9.2.1-rc1 (bundle
truth 9.3.0-rc1 in README/user-guide/INSTALL.md); DA2E/speed/
ignition/engine witnesses, FLM01 map, flap variant, DSC_G11
xDrive and HealthOwlFS load await car evidence; hero likeness,
tune vendor, AirPlay, launcher/extras are the maintainer decisions.

### Final truth
Candidate exists 11/11 default 260-270 in slim+full (+271/272x3/
274/extras in full only, personal-only where labelled, 273
absent); car-proven as set 0/11; MDeck-native QNX 0/15; write
logic built+mock-tested (workers+native 906 vectors, simulate_all
41); overall **60-70%** judgement to car-proven v1 (up from
55-65%: installer/licence/logic/scan PC risks reduced; capped by
0/11 car proof, HealthOwl load, SDP/native 0/15, missing
273/twin-bank/gated-Strobe, the maintainer decisions). Tests 602+35=637
exit 0, checker ALL PASS. Nothing on car, nothing pushed, no
authors contacted, NBT-AAD untouched.

## Phase 10 FIX2 final integration (2026-12-14, PC only)

Supersedes the 9.3.0-rc1 Phase 10 section above for install
purposes (that section is the integration record at the time;
9.3.0-rc1/9.2.1-rc1 remain in dist as evidence, do not install).
Records: `docs/phase10-fix-framework.md` (FIX2 installer),
`docs/phase10-fix2-logic-licence.md`, `docs/phase10-ui-fix2.md`
plus final-integration addenda in each.

| Claim | Verdict | Evidence (final integration re-run) |
|---|---|---|
| Full 9.3.1-rc1 18,700,554 B, 215 entries, sha256 043564efc2808f83a80ea995f8ade7f19295c161a75bceea6ceb4887844187cd | PASS exact | sha256sum matches sidecar, `sha256sum -c` OK; builder verify 0 problems; rebuild (PYTHONHASHSEED=999) byte-identical `cmp` clean |
| Slim 9.3.1-rc1-slim 8,900,824 B, 128 entries, sha256 80bd11f3eb0af99b10e6b569856a16f11caca1f0ea1b2c7bbb19b2ec6fbef198 | PASS exact | sidecar OK; verify 0; `--groups apps` rebuild (PYTHONHASHSEED=42) byte-identical; conditional default 260-270, not 'clean', no personal-only/GPL apps |
| ci.sh green honestly | PASS | 613 tests OK exit 0 (invariants + native 2,839 + workers 935 vectors gcc/ASan + simulate_all 41); format-1 synthetic fixtures reconciled to format-2, no test removed/weakened |
| Bundle/installer suite | PASS | 64/64: test_bundle 16 + test_phase10_fix 19 + test_phase10_fix2 20 + test_phase10_fix2_licence 9; **total 613+64=677** |
| UI checker ALL PASS | PASS | `design/src/check_ui.py` exit 0: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36 + day 32/32, focus 25/25, state focus 99/99+6+20=125, hero band, terminology/gallery, self-test); runtime bundle truth 9.3.1-rc1 family 9.3.x slim 8.9/full 18.7/default 67.0 MB (106 files), personal-only [105,271,272], gateway-auto [ExhaustOwl, HealthOwlFS], seed shipped, Strobe (parked only) gates OFF. Screens 14/15/17 + gallery regenerated for 67.0 MB, screenshot-reviewed; all other renders byte-identical |
| Host RC 10.0.0-rc1 | PASS exact | rebuild 35,759 B sha256 b88e2da5...70f1 chain_root cfd6a151...9f32, 65 files, UNSIGNED, verify OK; FIX2 did not change RC bytes |
| Candidate/car/native denominators | PASS | manifest default 260-270 both bundles = **11/11** (+271/272x3/274/extras full only, 273 absent 0/1); nothing on car = **0/11**; no MDeck QNX binary = **0/15** |
| Overall judgement | 60-70% | Basis: PC-side installer trust/rollback, licence gating (conditional slim), exact-36 seed, canonical gated write logic (935 vectors) and UI/docs runtime truth materially reduce parked-session risk; capped by 0/11 car proof, HealthOwlFS W20204I load unproven, MDeck-native/SDP 0/15 UNVERIFIED, 273/twin-bank/MStrobe-gates-compiled-in missing, the maintainer decisions (parked session, extras/launcher, tune vendor, AirPlay, hero) |

Residuals unchanged and stated: unsigned bundles (authenticity =
out-of-band sidecar hash), AirPlay corresponding source unproven
+ MCodes private DTC titles (personal-only, full not
redistributable), iDriveDeck packages scope inference (slim
conditional), trademark/provenance residuals beyond replaced
preview/header art, path-based HU detection/TOCTOU, DA2E/speed/
ignition/engine witnesses + FLM01 map + flap/DSC_G11 + HealthOwlFS
load await car evidence. Nothing on car, nothing pushed, no
authors contacted, NBT-AAD untouched.

## Phase 11 integration (2026-12-14, PC only)

Supersedes Phase 10 FIX2 section above for install purposes
(9.3.2/9.3.1/9.3.0/9.2.1-rc1 evidence only, do not install;
installer refuses superseded). Records: phase11 team1-3,
audit A-D, fix1-3, `docs/phase11-integration.md`. All rows
below re-run by integration, not copied from team reports.

| Claim | Verdict | Evidence (integration re-run) |
|---|---|---|
| Slim 9.3.3-rc1 8,907,389 B, 120 entries, sha256 `c48cc32e063f691724f767aa200c7aad8b9488d23f171e5d95c56215b3848e4e` | PASS exact | `sha256sum -c` OK in dist/; zip listing 120 entries; builder `verify` [] |
| Full 9.3.3-rc1 18,718,613 B, 215 entries, sha256 `aa5e7c58a87679bbae0634defba12c3860a9c6ba203bace879c8a4d5390055c7` | PASS exact | sidecar OK; 215 entries; builder `verify` [] |
| Rebuild byte-identical | PASS | slim `--groups apps` PYTHONHASHSEED=42 and full PYTHONHASHSEED=999 rebuilt to /tmp, `cmp` clean vs dist both |
| ci.sh green honestly | PASS after fix | First run 667 tests 1 failure: design census layout focus 106 vs stale walkthrough/test 107. Fixed at source (13 Check now + 16 Start install disabled-only; gen_walkthrough/gen_screen_specs/test updated, walkthrough regenerated 106 taps/93 variant-disabled). Re-run exit 0, 667 OK, invariants + native 2,839 + workers 1,016 vectors |
| Bundle/installer suite | PASS | 99/99 (16+19+20+9+16+19); total 667+99=766 |
| Logic parity | PASS | vectors_workers.txt 1,016 non-comment lines; native gcc + ASan/UBSan in ci.sh |
| UI checker ALL PASS | PASS | exit 0 exact line in phase11-integration.md; bundle truth 9.3.3-rc1 slim 120/full 215 entries, default 67.0 MB/106 files |
| Screenshot review | PASS with residuals | 01 launcher, 03 fullscan, 14/15 installer viewed full-size at integration: example/native-concept/CLI-choice labels honest, Print plan default ring on 15, hero still stylized/unverified, 01 tiles not 1:1 with 11-app set (known, labelled) |
| Candidate/car/native | PASS | 11/11, 0/11, 0/15; 273 absent |
| Overall judgement | 60-70% unchanged | candidate **11/11**, car-proven **0/11**, MDeck-native QNX **0/15**, overall judgement **60-70%** to car-proven v1 — unchanged band, not raised: Phase 11 removed PC-side audit blockers (installer streaming caps/rollback-preserve/identity pinning, licence attribution/slim surplus, logic Highs, UI truth) which reduces parked-session failure modes, but added no car proof and no native payload; cap remains 0/11, HealthOwlFS W20204I load unproven, SDP/native 0/15 UNVERIFIED, 273/twin-bank/MStrobe-gates-compiled-in missing, the maintainer decisions (parked session, extras/launcher, tune vendor, AirPlay, hero) |

Residuals stated, not hidden: UNSIGNED bundles; slim
conditional (packages inference, carved provenance, trademark
names/motif); full personal-only (MCodes DTC titles, tune
private binaries, AirPlay source mismatch); HealthOwlFS load
unproven; MStrobe gates OFF; DA2E/FLM01/flap/DSC_G11 car
evidence pending; hero likeness unverified. Nothing on car,
nothing pushed, no authors contacted, NBT-AAD untouched.

## Phase 12 integration (2026-12-14, PC only)

Supersedes Phase 11 section above for install purposes
(9.3.6/9.3.5/9.3.4/9.3.3/9.3.2/9.3.1/9.3.0/9.2.1-rc1 evidence
only, do not install; installer refuses superseded installs,
rollback with own bundle allowed 9.3.0-9.3.6). Records:
phase12 team1-3, audit A-D (on 9.3.3-rc1), fix1-3,
hero-artwork, `docs/phase12-integration.md`. All rows below
re-run by integration, not copied from team reports.

| Claim | Verdict | Evidence (integration re-run) |
|---|---|---|
| Slim 9.3.7-rc1 8,924,853 B, 120 entries, sha256 `1982d33de1abd5797f0dd191f3e2c5e01c80389f0613f780f619edd9c673f13c` | PASS exact | `sha256sum -c` OK in dist/; zip listing 120 entries; builder `verify` [] |
| Full 9.3.7-rc1 18,737,065 B, 215 entries, sha256 `d342735c163daedd54b28c3927b6db50e912ec1e89d0898eaabe118453267078` | PASS exact | sidecar OK; 215 entries; builder `verify` []; personal-only as a whole |
| Rebuild byte-identical | PASS | slim `--groups apps` PYTHONHASHSEED=42 and full PYTHONHASHSEED=999 rebuilt to /tmp, `cmp` clean vs dist both, after hero-guard fix (no bundle bytes changed, no version bump) |
| ci.sh green honestly | PASS | exit 0, **720 tests** (invariants + native logic 2,839 + workers 1,189 vectors gcc/ASan+UBSan) |
| Bundle/installer suite | PASS after drift fix | First run 127 ran, 1 error: fix1 test treated 9.3.7 as newer-than-installer (9.3.6-era); synthetic newer bumped to 9.3.8-rc1, test-only. Re-run **127/127** (16+19+20+9+19+16+15+13); **total 720+127=847** |
| Parity counts honest | PASS | vectors.txt 2,839 total / 2,663 unique; vectors_workers.txt 1,189 / 905, counted directly (non-comment lines) |
| UI checker ALL PASS | PASS | exit 0: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36 + day 36/36, focus 25/25, state focus 99/99+6+20=125, hero band, state dims 38/38, terminology/gallery, grid, focus-pixel 50/50, primary-fill/rail 56/56, font-floor, self-test); bundle truth 9.3.7-rc1 slim 120/full 215 |
| Hero art excluded | PASS after hazard fix | No hero/PNGWing entry or byte-identical hero file in either zip; shipped car picture is original art 42,098 B sha256 `9bd86eb1…5208`. Hazard: hero variant had overwritten bundle-ingested payload picture; variants moved to gitignored `design/hero-art/`, generator restored to original art (byte-identical), builder hash-pin-refuses other pictures, root `.gitignore` added. Design-only reference/personal, LCI not pre-LCI, likeness UNVERIFIED, no redistribution licence, out of slim/full/public export, full inclusion NOT added (the maintainer pending) |
| NBT-AAD foreign detection-only | PASS | Via NBTApps; never installed/updated/removed/renumbered/managed, no second AA path/HUD sender, HSFZ-only; foreign folders byte-identical through install+rollback in bundle tests; no nbt-aad/nbtapps bundle entries |
| Host RC 12.0.0-rc1 | PASS exact | Rebuilt 36,635 B sha256 `f2984bd9…0306` chain_root `fc1494b5…47b3`, 65 entries, UNSIGNED, verify OK |
| Candidate/car/native | PASS | **11/11**, **0/11**, **0/15**; 273 absent |
| Overall judgement | 60-70% unchanged | Phase 12 closed host-side audit/parity findings, reducing parked-session risk; capped by 0/11 car proof, HealthOwlFS load unproven, SDP/native 0/15 UNVERIFIED, 273/twin-bank/gated-Strobe missing, the maintainer decisions (parked session, extras/launcher, tune vendor, AirPlay, hero) |

Residuals stated, not hidden: UNSIGNED bundles; slim
conditional (packages inference, carved provenance, trademark
names/motif), never clean; full personal-only (MCodes DTC
titles, tune private binaries, AirPlay source mismatch —
B12-1/2/3 not closed); HealthOwlFS load unproven; MStrobe
gates OFF; DA2E/FLM01/flap/DSC_G11/twin-mirroring car evidence
pending; hero likeness unverified, hero art not in any bundle.
Nothing on car, nothing pushed, no authors contacted, NBT-AAD
untouched.

## Phase 12 FINAL INTEGRATION2 (2026-12-14, PC only)

Supersedes the Phase 12 integration section above for install
purposes (9.3.7/9.3.6/9.3.5/9.3.4/9.3.3/9.3.2/9.3.1/9.3.0/
9.2.1-rc1 evidence only, do not install; installer refuses
superseded installs, rollback with own bundle allowed
9.3.0-9.3.7; 9.3.8-rc1 failed-verify, never canonical, never
reused). Records: phase12 reaudit A-D, fix2 framework/F90/UI,
hero-artwork, `docs/phase12-integration.md`. All rows below
re-run by FINAL INTEGRATION2, not copied from team reports.

| Claim | Verdict | Evidence (FINAL INTEGRATION2 re-run) |
|---|---|---|
| Slim 9.3.9-rc1 8,931,691 B, 120 entries, sha256 `fe0b71a6bf40ac5d7588238cb98a2a695117d31dce90cbc22622b9901c291ea1` | PASS exact | `sha256sum -c` OK in dist/; zip listing 120 entries; builder `verify` [] |
| Full 9.3.9-rc1 18,743,910 B, 215 entries, sha256 `bdcf3e7884690deed1b4731b806b81c821eca9061e4edc7830e208bd653f090b` | PASS exact | sidecar OK; 215 entries; builder `verify` []; personal-only as a whole |
| Rebuild byte-identical | PASS | slim `--groups apps` PYTHONHASHSEED=999 and full PYTHONHASHSEED=42 rebuilt to /tmp, `cmp` clean vs dist both (dist built 42/999); embedded installer.py identical slim/full/on-disk |
| Superseded refusal + synthetic install/rollback | PASS | Dry-run probes on 9.3.7 slim+full and 9.3.6 slim refuse exit 2 (superseded); synthetic slim dry-run/install/rollback verified, old MBoost restored, user file quarantined, foreign NbtAad/NBTApps (nested/symlink/FIFO/hardlink) byte-identical throughout; `dist/dry-run-diff.txt` regenerated |
| ci.sh green honestly | PASS | exit 0, **750 tests** (invariants + native logic 2,839 + workers 1,261 vectors gcc/ASan+UBSan) |
| Bundle/installer suite | PASS after drift fix | First run 137 ran, 1 failure: fix2 test still expected pre-integration stale-embedded-installer verify problem; updated to `verify == []`. Re-run **137/137** (16+19+20+9+19+16+15+13+10); **total 750+137=887** |
| Parity counts honest | PASS | vectors.txt 2,839 total / 2,663 unique; vectors_workers.txt 1,261 / 971, counted directly (non-comment lines) |
| UI checker ALL PASS | PASS | exit 0: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36 + day 36/36, focus 25/25, state focus 99/99+6+20=125, hero band, state dims 38/38, terminology/gallery, grid, focus-pixel 50/50, primary-fill/rail 56/56, font-floor, self-test); bundle truth 9.3.9-rc1 slim 120/full 215; 13/14 screenshot-reviewed |
| FLM01 map tier honesty | PASS | Map car-proven 2026-12-14 (DRL CH1+CH10, low CH2+CH3+CH9, high CH5+CH7, cornering CH6, side marker CH4, CH8/11/12 nothing, NO front-indicator FLM channel) baked into workers/native/adapter/profile/bundle note/INSTALL with pacing; upstream MStrobe + renumbered set still 0/11, native 0/15; no FLM front-indicator claim anywhere |
| Hero art excluded | PASS | No hero/PNGWing entry or byte-identical hero file in either zip; shipped car picture original art 42,098 B sha256 `9bd86eb1…5208`, builder hash-pin guard. Design-only reference/personal, 2021 LCI not pre-LCI labelled on screens, likeness UNVERIFIED, no redistribution licence, out of slim/full/public export, full inclusion NOT added (the maintainer pending) |
| Public export prepare + audit (no push) | PASS local | prepare.py rerun: 246 files (exact size in EXPORT.md); derived pins exactly 9.3.9 slim/full; no hero files/PNGs/URLs/byte-identical hero content (prose mentions only); phone, Drive-link, home-path and private-key patterns clean, VIN-like = sanitized fake only, email = QNX symbol false positive, name hit = MIT LICENSE line. Fixes: hero-artwork doc excluded (direct PNGWing URLs), LICENSE generated by prepare. Nothing pushed |
| NBT-AAD foreign detection-only | PASS | Via NBTApps; never installed/updated/removed/renumbered/managed, no second AA path/HUD sender, HSFZ-only; foreign folders byte-identical through rehearsal install+rollback; no nbt-aad/nbtapps bundle entries |
| Host RC 12.0.1-rc1 | PASS exact | Bumped (Fix2 writeops-manifest bytes changed; 12.0.0 never reused, pipeline refuses it), rebuilt twice across hashseeds byte-identical 36,657 B sha256 `7f36d671…ff0` chain_root `e4cd2c17…d2`, 65 entries, UNSIGNED, verify OK; test pin repinned |
| Candidate/car/native | PASS | **11/11**, **0/11**, **0/15**; 273 absent |
| Overall judgement | 60-70% unchanged | Re-audit/Fix2 closed remaining host-side residuals + FLM01 map car-proven at map tier; capped by 0/11 car proof, HealthOwlFS load unproven, SDP/native 0/15 UNVERIFIED, 273/twin-bank/gated-Strobe missing, the maintainer decisions (parked session, extras/launcher, tune vendor, AirPlay, hero, signing key, SDP, export push) |

Residuals stated, not hidden: UNSIGNED bundles; slim
conditional (packages inference, carved provenance, trademark
names/motif), never clean; full personal-only (MCodes DTC
titles, tune private binaries, AirPlay source mismatch —
B12-1/2/3 not closed); counter-state opt-in until a release
key exists; HealthOwlFS load unproven; MStrobe gates OFF;
DA2E/flap/DSC_G11/twin-mirroring car evidence pending (FLM01
map itself now car-proven, map tier only); hero likeness
unverified, hero art not in any bundle or the export tree.
Nothing on car, nothing pushed, no authors contacted, NBT-AAD
untouched.

## Phase 13 INTEGRATION QA (2026-12-14, PC only)

| Check | Result | Evidence |
|---|---|---|
| Slim 9.3.10-rc1 8,862,743 B, 120 entries, sha256 `f00c1730…a1` | PASS exact | sidecar OK; builder verify []; rebuild PYTHONHASHSEED=999 cmp clean |
| Full 9.3.10-rc1 18,638,237 B, 215 entries, sha256 `72e8b1f2…2b` | PASS exact | sidecar OK; verify []; rebuild PYTHONHASHSEED=42 cmp clean; personal-only |
| All dist sidecars | PASS | `sha256sum -c *.sha256` 21/21 OK in dist/ |
| Synthetic rehearsal | PASS | dry-run diff regenerated; install+rollback; foreign NbtAad/NBTApps byte-identical (nested binary/symlink/FIFO/hardlink); quarantine + journal `.done.json` |
| Superseded 9.3.9 refuses | PASS | slim+full dry-run install exit 2; rollback-load allowed |
| ci.sh | PASS | exit 0, **791 tests**, logic 2,839/2,663 + workers 1,274/980 vectors gcc/ASan+UBSan |
| Bundle/installer suite | PASS after drift fix | first run 147 ran, 2 failures (stale-bundle assertion + picture equality, both Phase 13 integration drift); fixed, affected 20/20, full re-run in integration doc; **total 791+147=938** |
| Signing suite | PASS | **9/9** |
| UI checker | PASS | ALL CHECKS PASS after user-guide relabel; bundle-rail 11/11, primary-fill-rail 76/76, hit-slop 18/18; 14/15 screenshot-reviewed (9.3.10, 18.6/66.9/2.5 MB) |
| Host RC 13.0.0-rc1 | PASS exact | 36,937 B sha256 `6e4d873b…b7` chain_root `1d97d9c0…f4`, 65 entries, UNSIGNED |
| Re-audit probes A/B/C/D | PASS | D STOP hand-back 23/23 ungated; A FIFO cross-device refuses nothing moved, same-device preserved; C bundle truth 9.3.10/18.6/66.9/2.5 + rail guard; B export prepare.py audited + installer-exe excluded (see integration doc) |
| Candidate/car/native | PASS | **11/11**, **0/11**, **0/15**; overall **60-70%** unchanged |

Nothing on car, nothing pushed, NBT-AAD untouched.

## Phase 14 INTEGRATION QA (2026-12-14, PC only)

| Check | Result | Evidence |
|---|---|---|
| Visual QA generated packs | PASS flip | SportDeck 201/204 pixel-identical (59000 builder-replaced, shipped identical; 59201/59301 4 corner px each); RoadJet 35/104 identical, 69 fringe, max composite delta 13/255, 70% of differing px delta <=1; contact/zoom sheets reviewed |
| Slim 9.3.11-rc1 8,871,416 B, 120 entries, sha256 `039d6d42…91` | PASS exact | sidecar OK; builder verify []; rebuild PYTHONHASHSEED=42 cmp clean |
| Full 9.3.11-rc1 18,646,956 B, 215 entries, sha256 `0a9b1e3e…9b` | PASS exact | sidecar OK; verify []; rebuild PYTHONHASHSEED=999 cmp clean; personal-only |
| All dist sidecars | PASS | `sha256sum -c *.sha256` 23/23 OK in dist/ |
| Synthetic rehearsal | PASS | dry-run diff regenerated (66,931,427 B); install+rollback; foreign NbtAad/NBTApps byte-identical (nested binary/symlink/FIFO/hardlink); quarantine + journal `.done.json`; old MTools restored |
| Superseded 9.3.10 refuses | PASS | slim+full dry-run install exit 2; rollback-load allowed (also 9.3.0) |
| ci.sh | PASS | exit 0, **847 tests**, logic 2,839/2,663 + workers 1,358/1,026 vectors gcc/ASan+UBSan |
| Bundle/installer suite | PASS after drift fix | first run 149 ran, 2 failures + 2 import errors (stray prepared-comment fragments + Phase 13 census/label expectations, integration drift); fixed, affected 27/27, full re-run **164/164**; **total 847+164=1011** |
| Signing / porter | PASS | signing **26/26**; porter readiness **6/6** |
| UI checker | PASS | ALL CHECKS PASS x3 byte-identical after 9.3.11 relabel/re-render; bundle-rail 11/11, primary-fill-rail 76/76, hit-slop 18/18; 14/21 screenshot-reviewed, diffs confined to version glyph |
| Host RC 14.0.0-rc1 | PASS exact | 36,936 B sha256 `e338542d…8e` chain_root `f82cb8b4…2e`, 65 entries, UNSIGNED; Fix1 unbumped hash `cd4c02ba…0f` reproduced under 13.0.0-rc1 name |
| Candidate/car/native | PASS | **11/11**, **0/11**, **0/15**; overall **60-70%** unchanged |

Nothing on car, nothing pushed, NBT-AAD untouched.

## Phase 15 INTEGRATION QA (2026-12-14, PC only)

| Claim | Check 1 | Check 2 | Check 3 | Verdict |
|---|---|---|---|---|
| Canonical 9.3.12-rc1 slim 8,873,902 B/120 `b333ef91b92c…` conditional, full 18,649,825 B/215 `56a2f1e47c3e…` personal-only, UNSIGNED | builder verify [] both | sidecars 25/25 `sha256sum -c` OK | rebuild byte-identical across PYTHONHASHSEED, cmp clean | PASS |
| Five Cal packs flip defensible | entry order/set + PNG dims identical all five | contact sheets/zooms: layout/labels unchanged, glyph/fringe deltas only | MService/MTools pixel-identical shipped-equivalent; Liberation Sans disclosed, never byte-identical claimed | PASS, flip all five |
| Slim carved 33 -> 28, still conditional | census cal-carved 28, cal-source-generated 5 | 25 ELF + MBoost/MShift/MStrobe packs remain carved | 4 inference files + trademark residuals remain | PASS, not clean |
| Marker dropped | manifest has no `phase15_cal_images` | crafted marker refuses as unknown key (new test) | PHASE15_DEFAULT=True, minimums 9.3.12 | PASS |
| A15-04 signing mirror | EOCD disk-count refusal test | central offset/volume/create_system/internal_attr/DOS tests | signing suite 37/37 synthetic, no real key | PASS |
| Foreign NBT-AAD untouched | synthetic dry-run/install/rollback rc 0 | NbtAad/NBTApps trees byte-identical incl. symlink/FIFO/hardlink | user file quarantined on rollback, old MTools restored | PASS |
| Superseded refused | 9.3.11 slim/full install exit 2 | rollback-load 9.3.11 + 9.3.0 OK | SUPERSEDED.txt + dry-run-diff updated | PASS |
| Counts | ci.sh 865 exit 0 | bundle 179/179, total 1044 | signing 37/37, porter 9/9, UI checker ALL CHECKS PASS | PASS |
| Percentages | candidate 11/11 | car-proven 0/11, native 0/15 | overall 60-70% unchanged, not raised | PASS |

Integration drift fixes: stale PHASE15-PREPARED verify lists
reverted to []; fixture source_counts computed per app row;
ceremony syntax error caught by signing suite and fixed;
user-guide superseding-list typo corrected. Hero personal-use
out of bundles/export; NBT-AAD foreign detection-only;
nothing on car/pushed/authors. Record:
`docs/phase15-integration.md`.

## Phase 16 INTEGRATION QA (2026-12-14, PC only)

| Claim | Check 1 | Check 2 | Check 3 | Verdict |
|---|---|---|---|---|
| Canonical 9.3.13-rc1 slim 8,904,574 B/120 `5e35578615e3…` conditional, full 18,680,503 B/215 `2fd7935d8101…` personal-only, UNSIGNED | builder verify [] both | sidecars 27/27 `sha256sum -c` OK | rebuild byte-identical across PYTHONHASHSEED (slim 999/full 42), cmp clean | PASS |
| MBoost/MShift flip + MStrobe partial defensible | entry order/set + PNG dims identical (246/191/26) | contact sheets eyeballed: layout/labels identical, glyphs legible, no clipping; 55998/59000 builder-replaced as before | MShift 55950 pixel-identical; MStrobe 6 carved entries verbatim, not redrawn; per-pack font disclosure exact (RB15-01) | PASS, flip both, MStrobe stays cal-carved |
| Slim carved 28 -> 26, still conditional | census cal-carved 26, cal-source-generated 7 | 25 ELF + MStrobe pack remain carved | 4 inference files + trademark residuals remain | PASS, not clean |
| Marker dropped | manifest has no `phase16_cal_images` | crafted marker (any value) refuses as unknown key | PHASE16_DEFAULT=True, minimums 9.3.13, app-row `primary_source` | PASS |
| Framework residuals | nested-tag id holder scan (RA15A-01) | pin-slot rebind refusals (RA15A-02/R-L2, signing 40/40) | nested-zip container audit (RA15A-03) | PASS |
| Native/UI residuals | CMake QNX gates mirror Makefile, bounded 4.4.2 token (R-M1/R-L1) | 30-row upstream gate provenance table, MDeck-added safety labelled | UI location pins + day tag y660 (RC15-01..03), checker ALL CHECKS PASS | PASS, native still 0/15 |
| Foreign NBT-AAD untouched | synthetic dry-run/install/rollback rc 0 | NbtAad/NBTApps trees byte-identical incl. symlink/FIFO/hardlink | user file quarantined on rollback, old MTools restored | PASS |
| Superseded refused | 9.3.12 slim/full install refuse | rollback-load 9.3.12 + 9.3.11 + 9.3.0 OK | SUPERSEDED.txt + dry-run-diff updated | PASS |
| Counts | ci.sh 878 exit 0 | bundle 196/196, total 1074 | signing 40/40, porter 10/10, UI checker ALL CHECKS PASS | PASS |
| Percentages | candidate 11/11 | car-proven 0/11, native 0/15 | overall 60-70% unchanged, not raised | PASS |

Integration drift fixes: stale-bundle verify assertions
reverted to []; synthetic fixtures + mutation tests moved to
`primary_source`; phase13/14/15 census expectations 28/5 ->
26/7; newer-bundle test moved to 9.3.14; plugin_stub
proprietary-header test now strips comments (ABI-honesty
comment names the header it does not include). Hero
personal-use out of bundles/export; NBT-AAD foreign
detection-only; installer-exe untouched; nothing on
car/pushed/authors. Record: `docs/phase16-integration.md`.

## Phase 17 INTEGRATION QA (2026-12-14, PC only)

| Claim | Check 1 | Check 2 | Check 3 | Verdict |
|---|---|---|---|---|
| Canonical 9.3.14-rc1 slim 8,904,002 B/120 `5d165d0998ee…` conditional, full 18,679,909 B/215 `e2e4127c2dea…` personal-only, UNSIGNED | builder verify [] both | sidecars 29/29 `sha256sum -c` OK | rebuild byte-identical across PYTHONHASHSEED (slim 999/full 42), cmp clean | PASS |
| MShift/SaveDiag flip defensible | entry set/dims identical (191/3), exactly 55950/55998 differ vs 9.3.13 | contact sheet eyeballed: M-logo gone, text legible, no clipping | assets input-pinned, regeneration byte-identical, generator reads no carved/clone/design/hero input; RB16-01 wording exact | PASS, flip ON |
| Census unchanged, still conditional | census cal-carved 26 slim / 53 full, cal-source-generated 7 | 25 ELF + MStrobe pack (6 carved entries) remain | 4 inference files + trademark residuals remain | PASS, not clean |
| Marker dropped | manifest has no `phase17_licence` | crafted marker (any value) refuses as unknown key | PHASE17_DEFAULT=True, installer/signing minimums 9.3.14, ceremony pins repinned | PASS |
| Framework residuals | pin-slot called-body/dynamic/mutable refusals (RA16A-01, signing 45/45) | nested-zip local-field audit (RA16A-02) | free-space preflight + manual-SSH process + holder/folder forms (A17A-01..05) | PASS |
| Native/logic residuals | gate provenance re-verified, MDeck-added safety labelled | leased selective scan + DSC_G11 status-only identity gate (D17-01/02, simulate 49) | vectors logic 2,843/2,666, workers 1,385/1,048, ASan/UBSan OK | PASS, native still 0/15 |
| Foreign NBT-AAD untouched | synthetic dry-run/install/rollback rc 0 | NbtAad/NBTApps trees byte-identical incl. symlink/FIFO/hardlink | user file quarantined on rollback, old MTools restored | PASS |
| Superseded refused | 9.3.13 slim/full install refuse | rollback-load 9.3.13 + 9.3.12 + 9.3.0 OK, 9.2.1 format-1 refuses | SUPERSEDED.txt + dry-run-diff updated | PASS |
| Counts | ci.sh 904 exit 0 | bundle 224/224, total 1128 | signing 45/45, porter 10/10, UI checker ALL CHECKS PASS | PASS |
| Percentages | candidate 11/11 | car-proven 0/11, native 0/15 | overall 60-70% unchanged, not raised | PASS |

Integration drift fixes: stale-bundle verify assertions
reverted to []; phase16 licence notice phrases moved to
Phase 17 RB16-01 wording; newer-bundle test moved to 9.3.15;
ci.sh simulate/RC pins 49/17.0.0-rc1; vector-count test
2,843; ceremony string syntax error caught by signing suite
and fixed; screen 16 chmod line includes *.so. Hero
personal-use out of bundles/export; NBT-AAD foreign
detection-only; installer-exe untouched (embedded 9.3.13
superseded, RB17-01 handoff open); nothing on
car/pushed/authors. Record: `docs/phase17-integration.md`.

## Phase 17 RE-AUDIT FIX QA (2026-12-14, PC only)

| Claim | Check 1 | Check 2 | Check 3 | Verdict |
|---|---|---|---|---|
| RD17-01 verify-then-restore closed | adapter probe DSC_G11/unknown/none x mode 0/1: verify emits 22 DBE1 only, restore [] before and after read-back | canonical workers same shapes GATE/[]; verified + pending-write restore still emit 2E DBE1 01 | C mirror wrote flag + 26 vectors (workers 1,411/1,052), gcc/clang/ASan parity via ci.sh; simulate 50 checks | PASS |
| RD17-02 historical notes honest | GALLERY/SCREEN-SPECS/DESIGN/BINDING Phase 14/15/16 = shipped 9.3.11/9.3.12/9.3.13-rc1 historical, relabelled since | generators edited + regenerated, contact sheet byte-identical | checker exemption clause-scoped; mega-line stale-clause self-tests PASS | PASS |
| RD17-03 scan plan state | background/NBT-AAD/pre-held refusals keep last real plan (or None) | bad engine kwarg (mask/timeout/bogus) raises before lease, plan untouched | exception mid-scan cancels plan to partial, lease released | PASS |
| RD17-04 font guard forms | parenthesised/keyword/concatenated/variable flagged | split-string + implicit-concat SSH flagged; 16px forms clean | font-floor spaced helper flagged; checker ALL CHECKS PASS on real sources | PASS |
| RA17AB-01 export exclusion | EXCLUDED_DOCS names phase17-reaudit-AB/CD | export re-prepared + audited, re-audit docs absent | not pushed (the maintainer-gated) | PASS |
| Bundle unchanged | slim/full sha256 re-measured exact vs 9.3.14 pins | no dist rebuild/relabel (host logic not in shipped bundle) | sidecars unchanged | PASS, no bump |
| Host RC bumped | manifest bytes changed (RD17-01 handback text) | 17.0.1-rc1 37,080 B sha256 8a4850ec…, chain e4755111…, 65 entries | 17.0.0-rc1 never reused; pins repinned | PASS |
| Counts | ci.sh 913 exit 0 | bundle 224/224, total 1137 | signing 45/45, porter 10/10, UI checker ALL CHECKS PASS | PASS |
| Percentages | candidate 11/11 | car-proven 0/11, native 0/15 | overall 60-70% unchanged, not raised | PASS |

Hero personal-use out of bundles/export; NBT-AAD foreign
detection-only; installer-exe untouched (embedded 9.3.13
superseded, RB17-01 handoff open, do not hand to anyone);
nothing on car/pushed/authors. Record:
`docs/phase17-reaudit-fix.md`.

## Phase 18 INTEGRATION QA (2026-12-14, PC only)

| Claim | Check 1 | Check 2 | Check 3 | Verdict |
|---|---|---|---|---|
| Canonical 9.3.15-rc1 slim 8,905,600 B/120 `c9140efb63ac…` conditional, full 18,681,506 B/215 `329a87c89d4e…` personal-only, UNSIGNED | builder verify [] both | sidecars 31/31 `sha256sum -c` OK | rebuild byte-identical across PYTHONHASHSEED (slim 999/full 42), cmp clean | PASS |
| A18A-05/06/07 + playfair | reaudit probes: connectorId element/attr/inner/whitespace claim 266, negative none | allocation tree 100x1B = 413,696 B; journal escaped peak grows ASCII<é<emoji | playfair field GPL-3.0 both pins; canonical verify [] | PASS |
| D18-01..06 logic/native | malformed [None,handback] hand-back sent, structured refusal | flap bool + FLM unhashable refuse; xDrive other-NRC read-back 22 DBE1 state 3 | CMake nm-absent FATAL needle, gates 24+18; provenance header pinned | PASS |
| C18 UI + Team2 footer | no Swipe/Press-explains claims, Tap? demoted | bundle_truth sidecar/entry/hash tamper self-tests | 27 PNG relabel census, 39 byte-identical; checker ALL CHECKS PASS | PASS |
| Synthetic install/rollback | dry-run rc0 11 apps 66,951,365 B, KEEP foreign | install rc0 verified, rollback rc0 quarantine user file | foreign NbtAad/NBTApps byte-identical incl symlink/FIFO/hardlink inode | PASS |
| Superseded handling | 9.3.14 slim/full install-load refuse (exact 9.3.15) | rollback-load 9.3.14/9.3.13/9.3.0 OK | 9.2.1 format-1 refuses; SUPERSEDED.txt 31 bundles | PASS |
| Host RC bumped | manifest phase 18 bytes changed | 18.0.0-rc1 37,072 B sha256 e574034e…, chain 90113718…, 65 entries | 17.0.1-rc1 never reused; pins repinned | PASS |
| Counts | ci.sh 945 exit 0 | bundle 229/229, total 1174 | signing 45/45, porter 10/10, UI checker ALL CHECKS PASS | PASS |
| Percentages | candidate 11/11 | car-proven 0/11, native 0/15 | overall 60-70% unchanged, not raised | PASS |
| Exe separate | untouched, embeds superseded 9.3.14 slim byte-identically | 15,853,056 B sha256 2e6f869d93d5… | rebuild vs 9.3.15 needed; A18A-01/02/03 + RB17-01 gated | GATED |

Hero personal-use out of bundles/export; NBT-AAD foreign
detection-only; installer-exe untouched (embedded 9.3.14
superseded, rebuild needed, A18A-01/02/03 gated, do not hand
to anyone); nothing on car/pushed/authors. Record:
`docs/phase18-integration.md`.

## Phase 19 INTEGRATION QA (2026-12-14, PC only)

| Claim | Check 1 | Check 2 | Check 3 | Verdict |
|---|---|---|---|---|
| Canonical 9.3.16-rc1 slim 8,912,504 B/120 `a56887deeb56…` conditional, full 18,688,407 B/215 `e482d9fcace3…` personal-only, UNSIGNED | builder verify [] both | sidecars 33/33 `sha256sum -c` OK | rebuild byte-identical across PYTHONHASHSEED (slim 999/full 42), cmp clean | PASS |
| A19A-01/02/03 + signing mirror | holder forms claim 266 beside 136, shipped shape exactly 264 | outer-zip mutations refuse installer + signing identity; real census pinned | nested traversal/symlink/gutted-notice load refusal; RB19-01 prepare fail-closed | PASS |
| D19 logic/native/signing | strobe caps/backwards clock hand-back; BaseException hand-backs | twin replay Python+C; C balance/overflow ASan/UBSan | frozenset pin shadow, write race, #if 0 audit; D19-10 not taken | PASS |
| C19 UI + Team2 units | degC/psi everywhere, bare degree banned | living-doc truth checker-guarded; likeness in-frame 21/25 | 27 PNG relabel census, 39 byte-identical; checker ALL CHECKS PASS | PASS |
| Synthetic install/rollback | dry-run 11 apps 66,951,365 B, KEEP foreign, REPLACE MTools | install verified true signed false, rollback quarantine user file | foreign NbtAad/NBTApps byte-identical incl symlink/FIFO/hardlink inode | PASS |
| Superseded handling | install-load OK exactly 9.3.16 slim+full, refuse 31 | rollback-load OK 32 (9.3.0-9.3.16) | 9.2.1 format-1 refuses; SUPERSEDED.txt 33 bundles | PASS |
| Host RC bumped | manifest phase 19 bytes changed | 19.0.0-rc1 37,065 B sha256 084d6e24…, chain ddef8ef1…, 65 entries | 18.0.0-rc1 never reused; pins repinned | PASS |
| Counts | ci.sh 1020 exit 0 | bundle 236/236, total 1256 | signing 53/53, porter 10/10, UI checker ALL CHECKS PASS | PASS |
| Percentages | candidate 11/11 | car-proven 0/11, native 0/15 | overall 60-70% unchanged, not raised | PASS |
| Exe separate | untouched, embeds the superseded 9.3.15-rc1 slim byte-identically | 15,991,296 B sha256 789e4a67… | rebuild vs 9.3.16 needed; A18A-01/02/03 + RB19-03 gated, RB17-01 notice fixed in exe | GATED |

Hero personal-use out of bundles/export; NBT-AAD foreign
detection-only; installer-exe untouched (embedded 9.3.15
superseded, rebuild needed, A18A-01/02/03 gated, do not hand
to anyone); nothing on car/pushed/authors. Record:
`docs/phase19-integration.md`.

## Phase 19 FINAL INTEGRATION QA (2026-12-14, PC only)

| Claim | Check 1 | Check 2 | Check 3 | Verdict |
|---|---|---|---|---|
| Canonical 9.3.17-rc1 slim 8,913,996 B/120 `c5b2379d396f…` conditional, full 18,689,911 B/215 `51050b3099ed…` personal-only, UNSIGNED | builder verify [] both | sidecars 35/35 `sha256sum -c` OK | rebuild byte-identical across PYTHONHASHSEED (slim 999/full 42), cmp clean | PASS |
| R19AB-01..04 | export re-audit pattern excludes phase19-reaudit-*.md, fix doc included | holder inner-tag+space/data_connector_id/generic id=/unclosed claim 266, shipped shape exactly 264 | CLOCK$ + minimal-notice refuse installer load and builder verify alike; stale labels fixed | PASS |
| RCD19-01..05 | legacy render.py guard + HTML historical, checker-scanned | tap? qualification in specs/binding/gallery; unit escape/entity forms flagged | release_condition forged steps release nothing, no crash; StrobeGate clock domain at start/step/tick | PASS |
| Synthetic install/rollback | dry-run 11 apps 66,951,365 B, KEEP foreign, REPLACE MTools | install verified true signed false, rollback quarantine user file | foreign NbtAad/NBTApps byte-identical incl symlink/FIFO/hardlink inode | PASS |
| Superseded handling | install-load OK exactly 9.3.17 slim+full, refuse 33 | rollback-load OK 34 (9.3.0-9.3.17) | 9.2.1 format-1 refuses; SUPERSEDED.txt 35 bundles | PASS |
| Host RC patch-bumped | RCD19-04/05 logic semantics changed | 19.0.1-rc1 37,070 B sha256 d587154d…, chain 7e43dbd2…, 65 entries | 19.0.0-rc1 never reused; pins repinned | PASS |
| Counts | ci.sh 1030 exit 0 | bundle 243/243, total 1273 | signing 53/53, porter 10/10, UI checker ALL CHECKS PASS | PASS |
| Percentages | candidate 11/11 | car-proven 0/11, native 0/15 | overall 60-70% unchanged, not raised | PASS |
| Exe separate | untouched, embeds the superseded 9.3.15-rc1 slim byte-identically | 15,991,296 B sha256 789e4a67… | rebuild vs 9.3.17 needed; A18A-01/02/03 + RB19-03 gated, RB17-01 notice fixed in exe | GATED |

Hero personal-use out of bundles/export; NBT-AAD foreign
detection-only; installer-exe untouched (embedded 9.3.15
superseded, rebuild needed, A18A-01/02/03 + RB19-03 gated,
do not hand to anyone); nothing on car/pushed/authors.
Record: `docs/phase19-integration.md` (FINAL section).
