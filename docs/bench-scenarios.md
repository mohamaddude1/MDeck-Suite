# Bench scenarios — mock gateway library (Phase 5, Team 1)

2026-12-13. Executable with no car: `framework/mdeck/bench.py` drives the
existing sim/scan/f90logic/guardrails through eight named patterns;
`framework/tests/test_phase5_bench.py` asserts every table below exact
(24 tests incl. guardrails). Deterministic: seed `20261213`, in-process
transport, no sockets, no clock reads, no VIN, no BMW data. Run:

```
cd framework && python3 -c "from mdeck import bench; [print(r.name, r.counts, r.ok) for r in bench.run_all()]"
python3 -m unittest tests.test_phase5_bench
```

Patterns are models, not car facts. The only recorded car data used is
the Dec-13 pattern (BDC `804415` st2F, HU `B7F8E5` st2F remaining after
ISTA clear; KAFAS answering at `0x5D`). Synthetic choices are labelled.
Every scenario asserts: all wire requests pass the read-only allowlist
(`3E 00` / `19 02 {0C,FF,AF}` / `22 {F187,F18C,F101,F197}`), wrong
KAFAS `0x50` never asked, twin DME `0x12`/`0x13` never merged.

Cross-build basis: OwlDrive's mock-gateway harness
(`tests/mock/test_healthdeck_gateway.py`) is the adopted pattern
(sim.py header); CalgonDD/iDriveDeck host-test workers/pages but have
no whole-gateway scenario library and model none of twin-DME balance,
gateway-busy refusal, NBT-AAD coexistence or voltage abort — those
scenarios rehearse MDeck-added logic (f90logic.py, guardrails.py).

## Expected results (asserted exact)

| Scenario | ok | faults | no-answer | refused | Headline verdict |
|---|---:|---:|---:|---:|---|
| healthy-f90 | 36 | 0 | 0 | 0 | PASS-SCAN single + 3/3 pass |
| recorded-pattern | 31 | 2 | 2 | 1 | BDC/HU faults, KAFAS ok after `0x78` |
| faulting-hu-canbox | 31 | 2 | 3 | 0 | PASS-SCAN **fails** (KOMBI silent) |
| silent-kafas | 35 | 0 | 1 | 0 | PASS-SCAN passes; re-asked every scan |
| twin-dme-imbalance | 36 | 0 | 0 | 0 | headline = lower bank, alert disabled |
| gateway-busy | 17 | 0 | 0 | 0 | refused first (0 asked), quick-17 after |
| nbt-aad-active | 36 | 0 | 0 | 0 | HSFZ refused busy while NBT-AAD active, runs once inactive; MOST refused |
| voltage-sag | 10 | 0 | 0 | 0 | abort at ECU 11, partial labelled |

## Per scenario

### healthy-f90
All 36 ECUs answer clean; ident read on (`F187/F18C/F101/F197`, 216 wire
requests), DME ident distinct and sided (`DME8FF_R`/`DME8FF_L` synthetic
ident strings). `evaluate_pass_scan` passes; `evaluate_pass_scan_3`
passes on three identical runs. QA hooks: fewer than 3 runs never
passes, differing DTC sets across runs fail, a gate target *refusing*
(not just silent) fails — all unit-tested.

### recorded-pattern
`sim.f90_fixture()` unchanged: BDC/HU faults above, seat pneumatics
`0x53`/`0x59` silent, amplifier `0x37` refuses `19 02` (NRC `0x31`),
KAFAS `0x5D` pending-then-answers, DME left flaky-then-answers.
Regression anchor against soak claims (31/2/2/1, Phase 4).

### faulting-hu-canbox (synthetic)
HU-view shape of the known symptoms (nav/service missing in HU):
HU `0x63` + BDC `0x40` faults as recorded, KOMBI `0x60` / ATM `0x61` /
iDrive controller `0x67` silent **from the HU view** — the silent set
is a bench choice, not a claim about the car. PASS-SCAN fails naming
`0x60`; HU self answers, so the collector path is alive and the
failure reads as HU-to-car, not probe-broken (f90-profile §6.4).
Install stays off the car on this verdict.

### silent-kafas
KAFAS `0x5D` silent, rest healthy. Asked again on the second scan
(no learned-skip — OwlDrive `units.prefs` rejected, manifest §5.3);
faulty-only re-scan set is exactly `[0x5D]`; PASS-SCAN still passes
(KAFAS is not a gate target) but the silence is a finding, never
"not fitted".

### twin-dme-imbalance (seeded synthetic samples)
Scan healthy; seeded samples right bank ~30 kPa stronger (4205 scaling
corroborated only, **UNVERIFIED** on S63 — this rehearses logic, not a
measurement). Headline = lower (left) bank, weaker bank named, delta
shown, status `alert-disabled` by default. Enabled placeholder config
warns only after 3-sample debounce (`ok, ok, warning`); one bank stale
→ `unknown`, headline `None`, no single-bank fallback.

### gateway-busy
Lease held elsewhere: `ScanPlan.start` refuses, 0/36 asked, nothing
queued, no auto-resume. A new plan after the lease frees runs quick-17
clean. (Wire-level lease contention is soak-tested in Phase 4; bench
rehearses the refusal semantics deterministically.)

### nbt-aad-active
NBT-AAD v1.9.131 navigating: one v1 coexistence rule (Phase 13
D-L1) -- NBT-AAD active = diagnostics busy, HSFZ scan refused with
no contention and nothing queued (collector and ScanPlan agree);
once inactive a new HSFZ plan runs the full scan 36 ok. MOST
transport refused outright, wire log contains read-only requests
only — nothing sent to cluster/HUD, NBT-AAD untouched. On-car
coexistence remains **UNVERIFIED** until the parked/drive tests.

### voltage-sag (synthetic voltages, UNVERIFIED threshold)
13.2 V for 10 ECUs, then 11.9 V: `VoltageGuard` aborts before ECU 11,
26 ECUs never asked, report partial and labelled `PARTIAL`. 12.5 V
does not resume (hysteresis band); 12.8 V allows a **new** scan only.
Abort/resume thresholds (12.4/12.7 V) are placeholders — see
guardrails.py header; DA D6 decode (u16/10, 8–17 V sanity) is the
proven part.

## Guardrails closed with this phase (framework/mdeck/guardrails.py)

Phase-4 QA listed these as user-guide design with no code; all four now
implemented + tested (host logic; QNX worker port still pending):

| Guardrail | Implementation | Upstream evidence |
|---|---|---|
| Voltage abort | `VoltageGuard` + `decode_dad6`, fail-closed unknown/stale/NaN, hysteresis, no auto-resume | DA D6 proven-F90 (MLights); no upstream abort gate exists (CalgonDD displays OBD voltage only) — threshold UNVERIFIED placeholder |
| VIN masking | `mask_vin` (WMI + 11 masked + last 3), `scrub_vins` for logs/snapshots, `vin_matches_local` bool-only | OwlDrive prints VIN unmasked (`health_data.c:143-151`, rejected); its diagbridge never logs VIN (`diagbridge.c:274-276`, followed) |
| Accent revert | `AccentRevertGuard`, exact probation semantics, corrupt state = fresh probation, apply refused without verified factory backup | CalgonDD `picture_guard.h` (3 failed / 3 healthy / 60 s) + `accent_tool.c:7-27`; no equivalent in iDriveDeck/OwlDrive |
| SaveDiag cap | `plan_savediag`: 3 MiB cap, 100 MiB free floor, 1 KB closing reserve, ≤5 snapshots rotation | CalgonDD `savediag-snapshot.sh:13-14,82` — **corrects the 15 MB** in manifest/payload-map/user-guide (cap value was flagged not re-derived in QA-improvement) |

Still UNVERIFIED: voltage thresholds on this car, accent guard on
W20204I (needs MTools loading at every start), SaveDiag numbers on the
HU filesystem, every scenario vs the real gateway (parked session,
docs/parked-session.md). QA hooks for independent check: re-run the
commands above; counts in the table must match `EXPECTED` in the test
file; grep guardrails.py citations against the pinned clones.

## Phase 5 cycle 2 — rehearsal, DID-capture dry-run, scenario fuzz

2026-12-13, Team 1. New module `framework/mdeck/rehearsal.py` +
`framework/tests/test_phase5_cycle2_bench.py` (24 tests); cycle-1
bench/guardrails untouched. Same constraints: no car, no sockets,
seed `20261213`, synthetic data only, read-only allowlist on every
wire request, NBT-AAD untouched, AirPlay GPL separate. Run:
`cd framework && python3 -m unittest tests.test_phase5_cycle2_bench`.

### Tabletop rehearsal (summary; full matrix in parked-session.md)

All 22 parked-session steps (Blocks 0-7) executed as rows
step -> scenario -> expected evidence -> decision: 10 automated rows
drive the eight cycle-1 scenarios above, 12 manual rows validate an
evidence checklist against a synthetic complete bundle. Expected-
path decisions: 20 CONTINUE, 1 ABORT_SESSION (step 2.2, external
baseline missing ECUs), 1 FAIL_VERDICT_STOP (step 3.4, PASS-SCAN
FAIL shape). Eight deviation cases executed separately: voltage sag
mid-probe (asked 0x10/0x60/0x40, 0x12/0x13/0x63 never asked, partial
labelled, PASS-SCAN false) -> ABORT_SESSION; PASS-SCAN fail and
gateway-busy (0 asked, no queue, no auto-resume) ->
FAIL_VERDICT_STOP; external baseline missing 0x60 -> ABORT_SESSION;
one DME silent at DID capture -> STOP_BLOCK; connector-block clash
-> NO_GO_INSTALL_PLANNING; silent KAFAS (35 ok / 1 no-answer,
PASS-SCAN passes, re-asked every scan) and touch-ignored surface ->
CONTINUE_WITH_FINDING, explicitly not aborts.

### DID capture dry-run (format + validator, synthetic replies)

Capture-sheet format from docs/s63-did-capture.md s4 as JSON
(`mdeck-did-capture` v1): per record state, t_s, bank, side, DID,
raw_hex (payload after `62 <DID>`), reply_len (total UDS reply),
status ok/refused (+NRC), candidate_decodes, protool
{channel-as-seen, value} or null, scaling_status; per round voltage;
DA2E raw bytes per position; vin_masked masked-shape only.
`synthetic_capture()` builds both banks x both states (A-idle,
B-raised-rpm) x the 21-DID s4-step-3 set = 84 records + DA2E P/R/N/D,
seeded, banks deliberately non-identical; `validate_capture()`
labels it COMPLETE (84/84 coverage cells, 0 errors, 0 warnings).
Validator refuses (INVALID): any unmasked VIN-shaped token anywhere
in the sheet (`guardrails.scrub_vins` detector; masked shape is
WMI + 11 masked + last 3 per `mask_vin`), merged or mis-sided bank
(0x12=right, 0x13=left), any scaling_status other than UNVERIFIED
(a capture verifies nothing — s63 s5 needs both states, both banks
and a ProTool reference), reply_len/raw_hex mismatch, duplicates,
unknown DID/state, malformed ProTool entry. Missing bank/state/DA2E
coverage is PARTIAL, not INVALID (one-bank sheet: 42/84 cells,
PARTIAL; refused DID on one bank recorded with its NRC, never copied
across banks; 4300 1-byte reply warns "length trap", s63 s2/s5).
Candidate decodes computed only for the s63 s2 candidates 4205
(raw/128 kPa), 4201 (raw/256 kPa), 586F (raw x 0.001 bar), always
under the UNVERIFIED flag. The dry-run parses synthetic replies; it
never sends one — every capture DID plus DA2E/DAD6 is outside the
scan ident-only `22` allowlist (`scan.ALLOWED_DIDS` =
F187/F18C/F101/F197), unit-tested, so this code cannot become a
sender. On the car the capture read remains the external ENET
tool's (parked Block 5). Synthetic payload lengths/centres are a
bench choice; real reply lengths are the car's to decide.

### Scenario fuzz (seeded, invariants exact)

`fuzz_scenarios(seed=20261213, cases=250)`: per case a random
silence/refusal/fault/pending/flaky pattern over all 36 ECUs
(12% silent, 8% refuse, 25% faults, pending/flaky on answerers),
two full scans + one cancelled partial. Invariants per case: wrong
KAFAS `0x50` never asked; every wire request read-only; 36 unique
results, twin DME `0x12`/`0x13` separate and tracking ground truth
independently (never merged); second scan asks all 36 again (no
learned-skip, scan.py header rule); status counts sum to 36;
PASS-SCAN verdict matches an independent gate recomputation;
cancelled scan partial, labelled PARTIAL, never PASS-SCAN.
Exact seeded totals (asserted in the test file): 250 cases, 45,996
wire requests, status totals over headline scans ok 4,879 / faults
2,276 / no-answer 1,093 / refused 752 (= 9,000 = 250 x 36),
PASS-SCAN pass 59 / fail 191, 250 partial cases, 0 violations.
Deterministic: same seed -> identical summary; seed 7 also clean
with different totals. Fuzz patterns are models, not car facts;
pending/flaky shapes reuse sim.SimEcu semantics (0x78 wait, retry
once) from cycle 1.
