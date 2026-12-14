# Phase 7 — Improvement: safety review, gap disposition, triple-check

2026-12-13/14 (Team 1, Improvement / parked-car readiness). Local
only: nothing on the car, nothing pushed, no authors contacted,
NBT-AAD untouched, AirPlay GPL separate, licences preserved, no BMW
proprietary data. `design/` and `framework/` code not edited by
this team; `docs/qa-triple-check.md` not edited (QA owns it this
phase — §6 is the table for QA to fold in). Deliverable pack:
`docs/parked-session-pack.md`.

Pins re-verified mechanically this phase: CalgonDD
`e1c34a205814dad13483cc8c7801a9c4a988178c`, iDriveDeck
`9c947a55efd6a197d061fc9aa2828380d62a6ebb`, OwlDrive
`13c2ecd0227b5d1902192f7f30dd1562b1427d0f`. Registry recomputed:
36 ECUs, 17 quick, groups 6/3/5/6/9/7, KAFAS `0x5D`.

Status words: **CLOSED** = doc/spec/host-logic done this phase or
already, evidence cited. **DEFERRED** = explicitly not done, with
owner + gate. There are no silent open items in §3–§5: every item
from `docs/qa-triple-check.md` (Still UNVERIFIED lists),
`docs/user-guide.md` (GATE/UNVERIFIED/decisions),
`docs/improvement-backlog.md` (V1/V1.1/P2) and
`docs/phase6-*.md` (G1–G15, archaeology §1, claim corrections §3)
appears exactly once as CLOSED or DEFERRED.

## 1. S63 / FLM01 / f90-profile safety review (upstream archaeology)

Method: pinned-clone source + changelog + `git log` subjects read
directly this phase; every hash below verified present in its
clone. Diffs beyond the pinned tree are subject-line evidence and
labelled as such. No value was adopted from upstream into an F90
fact: candidates stay candidates until the parked capture.

| # | Claim checked | CalgonDD `e1c34a2` | iDriveDeck `9c947a5` | OwlDrive `13c2ecd` | MDeck verdict |
|---|---|---|---|---|---|
| S1 | 4205 boost scaling | F22-proven only | dme8ff_l/r raw×2/256 kPa, `dme_signal_table.h:34-35`; header `:1-6` says dme8ff rows not car-read except reference | raw×20/256 hPa, `tuning_data.c:62` — arithmetically identical | Corroborated, F90-unproven. Capture both banks; no display as fact before §5 criteria |
| S2 | 586F oil pressure | — | raw×0.001 bar unsigned form `:34-35` | s16 hPa, `engine_data.c:106`, `tuning_data.c:182` | Corroborated; signedness differs in form. Low-pressure sign test in pack Block 5 |
| S3 | AFR/rail conflicts | — | 5889 ×16/65536; 56D7 ×0.02 bar | 5640/4704 ×1470/4096; 5658/56C1 raw/5 dbar (`tuning_data.c:56,63-64`) | Both candidate pairs captured same round; loser leaves table, never silent fallback |
| S4 | 4300 coolant length trap | — | dme8ff 2-byte s16×0.1−273.14; s55 1-byte ×0.75−48 car-verified issue #117 (`:55-58`) | 4300 listed dead on its MG1 car (`trackdeck_data.c:19`) | Reply length is part of verdict; length-mismatched decode rejected |
| S5 | Twin-DME / misfire | Single-DME assumption | dme8ff_l/r rows exist, unread on car | V8 recognised; misfire cyl 5–8 reads wrong DME (`rd16()` hardwires `0x12`) | Banks never merged/swapped/copied; cyl 1–4→`0x12`, 5–8→`0x13`, per-bank DID lists not assumed identical |
| S6 | DA2E Park encoding | `mstrobe_worker.c:206-214`: reply[3]=0 **and** reply[4]=6, exact 5-byte reply, else not Park | xDrive Park checks exist (DSC_25/LMV-specific, changelog rc5) — not this EGS | `xdrive_g30.c:55-66`: reply[4]=6 off / 1 running, or 0 only with DME `22 5542`=0x04; dev-car P=00 00…D=03 03 | **CONFLICT — finding F1.** Neither rule adopted. Pack captures DA2E+5542, P/R/N/D, both engine states. Gate fail-closed until reviewed |
| S7 | Speed witness | `01 0D` on `0x12`, exact 3-byte reply (`:212`) | BEAMer/RoadJet 8 km/h, pause/stop on exceed **or reading lost** (`ca24fbb`, changelog v0.7.20) | `01 0D`=0 required (`xdrive_g30.c:52`) | Speed-unknown/lost = stop, same as speed-high. `VehicleGate` already fail-closed; pack states it |
| S8 | MStrobe gates shipped | Gates compiled **OFF** (`MSTROBE_GATES 0`, `:83-84`), `--track` bypass exists | BEAMer Gxx-untested | Exhaust ungated; xDrive gated | Gates compiled IN, no track bypass in F90 profile, fresh Park+0 before start and every step, STOP ungated |
| S9 | FLM01 vs FLM02 | BDC-car patterns; coupled flap+LED high beam (`6681f85`), end-reason log (`d76d64d`) | BEAMer dropped as entry | — | FLM01 routine only, `2E D6 DC` never sent, `22 D7 A7` probe first; coupled-output + end-reason columns added to protocol sheet (F5) |
| S10 | Per-channel FLM01 map | Original app exposes 10 of 12 positions | — | — | Map unknown; `StrobeGate.flm_channel` refuses; whole-side labelled; positions 0–11 are frame positions, not lamp names; no symmetry assumption |
| S11 | Hand-back | Timed expiry patterns | Clear: possibly-delivered never retransmitted (changelog rc2) | xDrive read-back confirm | Per-output hand-back (bulk `FE` refused on BDC_G11), timed end ticks=1, FLM stop, then `10 01`; zero-held only when pending+awaiting empty |
| S12 | Touch geometry | Controller-only FS | Controller-only FS | v2.23 `aa94cc2` car-tested: key row x316..1124, 36 px (`fs_screens.c:42-43,59`), >~x1140 dead in emulator | 36 px row is the only proven geometry; ≥76 px mocks are visual padding until pack Block 4 tap proof. Drawn key and invisible button raised together or not at all |
| S13 | Grouped reads | — | — | v2.21 `8186260`: grouped `22` ≤7 / `01` ≤6, single first round + after refusal (`hsfz_core.h:80`) | **Not in Session 1** (F2): single requests only; grouped policy + refusal fallback is a later design decision |
| S14 | Sentinel replies | — | — | v2.10–2.15: gearbox −40 °C empty answer ignored (changelog:166) | Record raw, render `--`; sentinel table is a capture-validator expectation (F3) |
| S15 | Freshness clock | — | v0.7.20 `ce31e12`: WarmDeck counts reply wait against freshness | v2.30 `187ae06`: keep link while answering; reconnect 4 s silence / 20 s no success | Freshness starts at request, not reply (F4); link-retention rule deferred to collector port |
| S16 | Link-test honesty | — | ENET on-link edge peers accepted (v0.7.19) | v2.33 `247db98`: link test reported failure on working cars; fix says "not tested", never link down | Pack §1.1/§5 + user guide: absent/failed probe = `NOT TESTED`. ENET addressing failure ≠ car fault |
| S17 | Scan discipline | MCodes DME-only | EngineCodes DME-only | Health primary/full; learned-skip prefs; late-answer drop v2.28 `02ca6d7` | 36-ECU registry, no learned-skip (skip applies to live values only, never ECU presence), late/duplicate dropped, `0x78` wait-not-resend |
| S18 | Voltage gate | Displays OBD voltage only; no abort gate | No gate | No gate | DA D6 decode host-proven; 12.4/12.7 V UNVERIFIED placeholders; DA D6 not in scan allowlist (G3) |

### Findings (safety-relevant, all dispositioned)

- **F1 DA2E conflict (above S6).** Closed as protocol: pack Block 5
  + `s63-did-capture.md` §4 step 5 + `flm01-test-protocol.md` §2.1
  amended. Encoding itself DEFERRED-CAR (owner: parked session;
  gate: capture reviewed vs both candidates before any actuation).
- **F2 Grouped reads** could silently break per-DID length traps.
  Closed for Session 1 (single only); policy DEFERRED (owner:
  Team 3 Framework; gate: design + refusal-fallback tests before
  any grouped polling ships).
- **F3 Sentinel/empty replies** rendering as plausible values.
  Closed as capture rule; validator sentinel table DEFERRED
  (owner: Team 1/3; gate: before DID importer, G8).
- **F4 Freshness** measured from reply overstates liveness.
  Closed as spec sentence in s63 doc; binding-contract stale
  limits DEFERRED (owner: Team 2 UI + Team 3; gate: QNX port).
- **F5 Coupled outputs / end-reason** missing from FLM01 sheet.
  Closed: protocol sheet columns added.
- **F6 Generic write surface in host logic.** `StrobeGate.hold_output`
  / `timed_function` accept any byte except the named forbidden set
  (virtual 0x0D/0x0E, FE, timed 0x06/0x07/0x08/0x1D/0x1E). Per-output
  visible-vs-invisible on this car is unverified (profile §5.3).
  DEFERRED (owner: Team 3 Framework; gate: worker allowlist =
  observed outputs only, before QNX worker; host logic emits
  intents only and sends nothing, so no car risk today).
- **F7 Front-indicator off leaves FLM routine active at PWM 0**
  (`flm_whole_side(side,0)`; `flm_active` cleared only by STOP).
  A held routine may mask BDC functions (profile §5.1). DEFERRED
  (owner: Team 3; gate: manual-off must stop routine or prove
  PWM-0 releases masking, parked test; STOP path already correct).
- **F8 `StrobeGate` has no ignition witness** (Park+speed only);
  FLM01 protocol requires ignition fully on + recorded engine/
  switch state. DEFERRED (owner: Team 3; gate: worker re-checks
  ignition/state witnesses before first frame; protocol already
  requires it procedurally).
- **F9 Scan allowlist admits masks FF/AF** (detail) as well as
  headline 0C. Session 1 restricted to `19 02 0C` in pack §1.2.
  Closed for Session 1; detail-mask UI labelling DEFERRED
  (owner: Team 2/3; gate: fault-detail screen binding).
- **F10 Bench PASS-SCAN is stricter than §6.3** (DTC status bytes
  must match exactly across runs; §6.3 allows status-bit
  movement vs baseline). Fail-closed direction, kept. Closed as
  documented in pack §5; comparator alignment DEFERRED with G2.
- **F11 No invented values found.** Re-checked s63 table, FLM01
  protocol, f90-profile §3/§5, `f90logic.py` placeholders
  (alert disabled, thresholds labelled), `input.py` 36 px
  decision, `scan.py` allowlist (F190 unsendable), `bench.py`
  gate targets (0x10/0x60/0x40/0x12/0x13 + HU 0x63), registry
  (KAFAS 0x5D, 0x50 never asked). Placeholder numbers are
  labelled UNVERIFIED at every surface checked. CLOSED.

## 2. Phase 6 parked-readiness gaps G1–G15

| ID | Disposition | Owner / gate |
|---|---|---|
| G1 No HU probe tool | CLOSED as decision procedure (pack §1.1 a/b/c, NOT TESTED wording); tool itself DEFERRED | the maintainer/Coordinator choose before the day; gate: named + rehearsed, or PASS-SCAN NOT TESTED |
| G2 §6.3 comparator partial | CLOSED as manual sheet (pack §5 rows 1–5); code comparator DEFERRED | Team 3; gate: implement + tests before relying on automated verdict |
| G3 Voltage unreadable via allowlist | CLOSED procedurally (external source recorded per reading); allowlist change DEFERRED | Team 3 + allowlist review; thresholds DEFERRED-MOE (approve car numbers) |
| G4 Real-car inventory unimplemented | CLOSED as named-path requirement (pack §1.1/Block 1); implementation DEFERRED | Coordinator names upstream path/version pre-day; Team 3 for native inventory |
| G5 No bundle validator | CLOSED as checklist+manifest+scrub procedure (pack §9); validator code DEFERRED | Team 1/3; gate: before bundle leaves PC routinely |
| G6 Lease uninstrumented on car | CLOSED as logging requirement (pack Block 3); wire behaviour DEFERRED-CAR | Parked session evidence; UDP nudge sandbox-untestable |
| G7 Timing budgets / sleep | CLOSED as split-session rule (pack §1.1/§2); budgets DEFERRED-CAR | Parked session latency logs tune 0.7 s/2.0 s |
| G8 DID importer/sentinel/grouped | CLOSED for Session 1 (dry-run + single + sentinel rule); importer DEFERRED | Team 1/3; gate: fake-export dry-run passed pre-day |
| G9 Touch capture format | CLOSED (pack §6 target list incl. negative controls) | Parked session resolves 36 vs ≥76 |
| G10 Abort detection manual | CLOSED procedurally (pre/post same tool/mask/files, named caller); diff tool DEFERRED | Team 3; gate: before publish session |
| G11 PASS-CLUSTER method thin | CLOSED as observe-or-UNVERIFIED rule (pack §5); log source DEFERRED | Coordinator names kombi-player log source pre-day or UNVERIFIED stands |
| G12 Bench scenario gaps | DEFERRED (speed-lost, short-silence 4 s/20 s, grouped-refusal, link-test false failure, ECHILD, accent/SaveDiag scenario-level, HU reboot mid-scan, lease holder crash) | Team 3 Framework; gate: before bench is relied on as publish rehearsal. Speed-lost + link-test already closed as rules (S7/S16) |
| G13 User guide bench/parked stale | CLOSED (pack reference + NOT TESTED + AirPlay lag + service-reset deferral added) | — |
| G14 Roadmap Phase 6 wording | DEFERRED | Coordinator (roadmap owner); gate: wording matches pack (probe → evidence review → separate publish decision) |
| G15 FLM01/clear/coding absent from parked script | CLOSED — kept absent; pack §0 explicit NOT-done list | FLM01 = separate session after PASS-SCAN+DA2E+the maintainer go-ahead |

## 3. Archaeology A1–A12 (phase6-improvement-audit §1)

| ID | Item (hash) | Disposition |
|---|---|---|
| A1 | BM3 marker NRC 0x72 move-on (`edbbca2`, `bm3_proto.c:124-125`) | DEFERRED: tune-identification tree needs NRC-0x72 = inconclusive branch. Owner Team 1; gate: before 272 vendor ID. Refusal ≠ vendor absent (same rule as scan) |
| A2 | 16-font screen budget (`d19a9eb`, `dash_view.h:22,94`) | DEFERRED: font-count budget in binding contracts/QNX port. Owner Team 2/3; gate: QNX screen-pack build |
| A3 | waitpid ECHILD live child (`0a6a80f`) | DEFERRED: never treat ECHILD as worker death; `kill(pid,0)` liveness. Owner Team 3; gate: QNX worker supervision spec |
| A4 | Car-picture list lookup (`e9a3055`) | CLOSED as observation (pack Block 0); picture work DEFERRED-MOE (hero route) |
| A5 | Coupled flap+LED / end-reason (`6681f85`/`d76d64d`) | CLOSED (F5, protocol sheet) |
| A6 | Service reset shipped upstream (`fa2c063`/`abcf4e7`); AirPlay ~0.8 s lag | CLOSED in user guide (deferral named, lag stated); reset itself DEFERRED (backlog 1.1-5/P2-6) |
| A7 | SaveDiag busybox tool limits (`b7fedb1`) | DEFERRED: no coreutils assumption on HU. Owner Team 3; gate: QNX-PORT remainder |
| A8 | MStrobe off NBT Tools connector 230 (`880039f`) | CLOSED as citation here; 230 stays avoided (installer allocation comment). Manifest citation DEFERRED-Coordinator |
| A9 | iDriveDeck: speed-lost (`ca24fbb`), freshness/format-rejection (`ce31e12`), GS7D36SG/locale/ENET-edge (`6dee263`), telemetry port (`07b9f7e`/`0bb0b0e`), split-node/Jacinto (`3968f15`), ABI export-diff (`76d7ea0`…), low-oil 5–25 psi clamp (rc4) | Speed-lost/freshness CLOSED as rules (S7/S15). Rest DEFERRED: trans-temp DID capture (not GS7D36SG inherit), locale-proof installer tests, ENET-edge troubleshooting in pack abort notes (addressing ≠ car fault), port registry beside 42861/42880-81, split-node topology proof for this HU, export-diff vs W20204I/V20153I at QNX gate, clamp migrated alert thresholds. Owners Team 1/2/3 as named in audit; gates QNX port / DID capture |
| A10 | OwlDrive tape function emulator-only (`13c2ecd` v2.34) | CLOSED as non-adoption (DESIGN already); tape rendering DEFERRED-CAR parked proof. Temp bands are MG1 values, not S63 |
| A11 | Link-test (`247db98`), link-retention (`187ae06`), grouped (`8186260`), skip-scope (`e5870b5`/`f02ad24`), 12 s attach/dimmed peaks (`90b6bd3`/`078475a`), sentinel −40 (v2.10–2.15) | Link-test/sentinel CLOSED (S14/S16); grouped CLOSED-for-Session-1 (F2); skip-scope CLOSED (S17, live values only); link-retention/attach/dimmed-peaks DEFERRED Team 2/3, gate collector/UI port |
| A12 | Claim corrections §3.1–3.12 | Mostly CLOSED by Phase 6 coordinator/QA (462 tests, ci exit 0, checker 36/36, vectors 2,839, README/CHANGELOG current). Remaining DEFERRED: coverage re-measure at current count (stale 96.1% at 347, labelled), SCREEN-SPECS/walkthrough regeneration idempotence at current sizes, installer-core/release README gaps (SCREEN_CONTRACTS, hash-chain unsigned limit — unsigned limit now in pack Block 6 + user-guide rollback context), bench-scenarios "15 MB" wording. Owners Coordinator/QA/Team 2/3; gate: next docs reconciliation |

## 4. Backlog disposition (improvement-backlog.md)

CLOSED = host/spec done; every CLOSED row still needs its car/QNX
gate before it is a car fact. DEFERRED rows name the gate.

| ID | Status | Gate / note |
|---|---|---|
| V1-1 Renumber+installer | CLOSED host | QNX payload + PASS-SCAN + publish decision |
| V1-2 Touch key-row | CLOSED host/spec | Pack Block 4 tap proof; RHMI touch DEFERRED-CAR |
| V1-3 36-ECU scan | CLOSED host | PASS-SCAN; scan-vs-ProTool Appendix A |
| V1-4 Bank-balance | CLOSED host, alert disabled | 4205 capture; threshold DEFERRED-MOE baseline |
| V1-5 MStrobe gates | CLOSED host | DA2E capture (F1) + parked actuation session, the maintainer present |
| V1-6 FLM01 routine | CLOSED host whole-side | FLM01 mapping session; on-HU untested |
| V1-7 MTools sole accent | CLOSED host guardrails | Accent probation DEFERRED-CAR W20204I |
| V1-8 HSFZ-only/lease | CLOSED host | Lease wire behaviour DEFERRED-CAR (G6) |
| V1-9 Action-ID registry | CLOSED host | QNX DescFile schema DEFERRED-QNX |
| V1-10 Profile assertion | CLOSED spec/host | Split-node topology DEFERRED (A9) |
| V1-11 Dedupe merges | CLOSED spec | QNX build |
| V1-12 Mock fixtures | CLOSED host | G12 scenario additions DEFERRED Team 3 |
| V1-13 DID capture | CLOSED protocol | DEFERRED-CAR execution (pack Block 5) |
| V1-14 AirPlay GPL | DEFERRED-MOE | Opt-in vs drop; GPL separate-or-drop either way |
| V1-15 Tune slot empty | DEFERRED-MOE | Vendor ID route; A1 NRC-0x72 branch first |
| 1.1-1 Exhaust flap | DEFERRED | Parked both-bank verification + hand-back proof |
| 1.1-2 Delta alert | DEFERRED-MOE | Baseline logs set threshold |
| 1.1-3 Per-bank gauges | DEFERRED | DIDs accepted in V1-13 |
| 1.1-4 Sport signals | DEFERRED | S63/G30 capture; tiles blank until proven |
| 1.1-5 Service write | DEFERRED | Read-first evidence; CBS reset still excluded |
| 1.1-6 Signed updates 273 | DEFERRED | Signing design review; no unsigned path |
| 1.1-7 FLM01 map | DEFERRED-CAR | Mapping session (protocol ready) |
| 1.1-8 DTC import UX | DEFERRED | User files only; no bundled texts |
| 1.1-9 Gauge presets | DEFERRED-MOE | Preference after v1 car-proven |
| P2-1 Launcher 274 | DEFERRED | V1 car-proven first |
| P2-2 Tuning page | DEFERRED | All DIDs accepted both banks; wrong-DME fix |
| P2-3 xDrive tile read-only | DEFERRED | A155 scaling + F90 ratio validation |
| P2-4 xDrive switch | DEFERRED | Fault picture + PASS-SCAN + the maintainer explicit go-ahead + DSC_G11 proof |
| P2-5 All-ECU clear | DEFERRED | Scan proven read-only over time |
| P2-6 CBS reset | DEFERRED | Missing-service fault understood first |
| P2-7 Cluster/HUD | DEFERRED | PASS-CLUSTER (currently failing) |
| P2-8 M Memory/Game Room | DEFERRED | Upstream car-tested at 1440×540/W20204I |

Never/excluded list re-affirmed unchanged: second AA, HUD gauges
with NBT-AAD, learned-skip, MOST diagnostics with NBT-AAD,
unsigned USB updates, bundled BMW data, iDriveDeck packages
redistribution, GPL linking into MIT, trial-send tune ID, track
bypass, 0x12-only as whole-engine.

## 5. User-guide + QA unverified disposition

User-guide GATE/UNVERIFIED items, each: PASS-SCAN (pack Block 3,
DEFERRED-CAR), foreign inventory (Block 1, G4), baseline/mileages
(Block 0, CLOSED procedure), voltage numbers (DEFERRED-MOE),
installer host-only/`--apply` refused (CLOSED, publish gate
Block 6), S63 scalings (Block 5), delta alert (DEFERRED-MOE),
FLM01 map (DEFERRED-CAR), accent probation (DEFERRED-CAR),
AirPlay MENU step + lag (lag CLOSED doc; step DEFERRED-CAR),
rollback (synthetic CLOSED; car rollback DEFERRED publish
session), FAQ exclusions (CLOSED, re-affirmed §4), open decisions
— tune vendor, AirPlay, RoadJet, MStrobe go-ahead, entry names,
exhaust-flap verification — all DEFERRED-MOE, listed for the maintainer in
the coordinator report, none decided here.

QA triple-check Still-UNVERIFIED (Phases 2–6), consolidated once:
on-car everything (PASS-SCAN full §6.3, PASS-CLUSTER, touch/focus/
swipe incl. state-variant focus, lease nudge, renderer/glare/
day-night signal, foreign inventory/weights) DEFERRED-CAR pack;
S63 scalings/thresholds, DA2E, FLM01 map DEFERRED-CAR Blocks 5 +
mapping session; SportDeck signals DEFERRED capture; hero
likeness DEFERRED-MOE; QNX compile/link/ABI + DescFile schema +
Go installer build DEFERRED-QNX (licensed SDP host); GUI itself
DEFERRED-QNX; signed updates/tune/AirPlay DEFERRED-MOE; bundle
authenticity unsigned CLOSED as stated limit; checker geometry
declared-not-extracted DEFERRED Team 2 (emulator proof);
staging TOCTOU on real FS + hand-back-after-STOP worker sessions
DEFERRED Team 3 QNX worker; shallow-clone history beyond
51/63/31 commits UNVERIFIED permanently unless deeper clones are
pinned (no author contact to obtain them).

## 6. Triple-check table (for QA to fold into qa-triple-check.md)

| Claim | Self-check | Cross-build compare | Independent-QA hook |
|---|---|---|---|
| Pack is read-only Session 1 | §0 NOT-done list vs parked-session hard rules + profile §7 G2: no write/clear/strobe/unplug anywhere in Blocks 0–7 | CalgonDD/iDriveDeck/OwlDrive write paths (strobe/tune/xDrive/exhaust) all named excluded | Grep pack for write services; each must appear only in NOT-done/abort context |
| PASS-SCAN ≠ PASS-CLUSTER, NOT TESTED distinct | Pack §5 verdict rows = profile §6.3 five rows; bench sub-check labelled partial | OwlDrive v2.33 `247db98` not-tested wording adopted | Run bench evaluate on partial/duplicate reports: must FAIL |
| DA2E not invented | Both upstream rules quoted with file:line; neither adopted | CalgonDD `mstrobe_worker.c:206-214` vs OwlDrive `xdrive_g30.c:55-66` conflict explicit | Verify hashes/lines in clones; gate code takes positive witness only |
| No invented DID/scaling/channel | S1–S5 table; only 4205/586F corroborated; FLM positions unnamed | iDD dme8ff header unread-on-car vs Owl B58-proven vs Calgon F22 | Spot-check `dme_signal_table.h:34-35`, `tuning_data.c:56-64` |
| Writes gated parked/speed-0/hand-back | f90logic VehicleGate/StrobeGate/ClearFlow read; F6–F8 deferred worker items named | Upstream gates OFF/ungated vs MDeck compiled-in | Adversarial: stale/NaN/missing witness, speed-lost, manual-off tracking |
| Touch 36 vs ≥76 unresolved honestly | Pack Block 4 tests delivery incl. negative controls | OwlDrive 36 px proven vs mocks ≥76 drawn | Checker counts unchanged; no claim either way pre-car |
| 36-ECU list exact | Appendix A generated from registry JSON, 36 rows/17 quick recomputed | KAFAS 0x5D vs Owl candidate list; 0x50 never asked | Recompute registry; grep pack appendix count = 36 |
| Gaps closed vs deferred, none silent | §2–§5 every source item once | Backlog/QA/user-guide/phase6 cross-listed | Count CLOSED/DEFERRED rows; sample owners/gates |

## 7. Verification cycle (this phase, mechanical)

Re-verified mechanically 2026-12-13/14 (second cycle):
clone HEADs = pins above, commit counts 51/63/31; all 32 cited
commit hashes present in their clones (13 CalgonDD / 8 iDriveDeck
/ 11 OwlDrive); registry 36 ECUs / 17 quick, pack Appendix A
36 rows in registry order, exact match; cited `docs/` paths in
pack + this file exist (one intentional glob `docs/phase6-*.md`);
table column counts consistent in pack, this file and the FLM01
sheet (one separator mismatch found and fixed); write-service
bytes in the pack appear only in the NOT-done list; spot line
refs re-read (`bm3_proto.c:124-125`, `dash_view.h:22,94`,
`fs_screens.c:42-43,59`, `hsfz_core.h:80`, OwlDrive
`CHANGELOG.md:166`, `mstrobe_worker.c:84`). Disposition rows:
G1–G15 = 15 (13 closed-procedurally/spec, 2 deferred-only, most
with a named deferred remainder), A1–A12 = 12, backlog = 32
(13 closed host/spec, 19 deferred). Any number that could not be
re-derived mechanically is labelled UNVERIFIED/placeholder at
its surface.
