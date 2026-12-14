# Parked-car session script — read-only first (Phase 5, Team 1)

2026-12-13. Minute-by-minute plan for the first parked session with the maintainer
present (roadmap Phase 6 pre-gates). **This script authorises nothing by
itself**: the maintainer confirms go/no-go on the day, and any install/publish is a
separate decision after this session's evidence is reviewed. Nothing in
this session writes to the car: no install, no clear, no coding, no
session escalation beyond what a read demands, no unplugging anything.
Times are planning budgets, not car facts; overrunning a block means
stop and reassess, not rush the next block.

Car: 2019 F90 pre-LCI, `NBTevo_W20204I`, 1440×540 touch, twin DME
`0x12`/`0x13`, 36 ECUs (KAFAS `0x5D`), NBT-AAD v1.9.131 untouched.
Bench rehearsal first: all eight scenarios in docs/bench-scenarios.md
green on the PC that morning (`python3 -m unittest tests.test_phase5_bench`
+ `./ci.sh`), so every verdict shape below has been seen before the car
produces a real one.

## Hard rules for the whole session

- **Charger/battery support on** before ignition-on work; voltage
  recorded at every block boundary (BDC `22 DA D6`, u16/10 V). Expect
  ≥12.4 V engine-off on support or charging voltage engine-on
  (f90-profile §6.1) — record actual; a sagging battery ends the
  session (abort criteria). Abort threshold itself is **UNVERIFIED**
  (guardrails.py placeholder), so the rule is conservative: sag =
  stop, not "push through".
- **Nothing unplugged, bypassed or disturbed** — not the CAN box, HU,
  cluster or gateway wiring. Before any *future* unplugging, module
  mileages (gateway/cluster/others via ISTA/ProTool), DTCs and
  tamper-dot state must be read and photographed first; unplugging can
  let stored mileages sync and light the tamper dot, and that damage
  is done by the unplug itself. If mileages cannot be read, nothing
  gets unplugged, ever, until they can.
- **One diagnostic client at a time.** External ENET tool and HU probe
  never run together; NBT-AAD state recorded and held constant across
  PASS-SCAN runs.
- **Read-only allowlist only** from any MDeck tooling: `3E 00`,
  `19 02 0C`, ident `22 F187/F18C/F101/F197`, plus the DID-capture
  reads in Block 5. No `14/10/27/2E/2F/31`, no clear, no coding.
- **VIN masked/local only** in every note, photo caption and file that
  leaves the car (guardrails `mask_vin` shape: WMI + masked + last 3).
- **PASS-SCAN ≠ PASS-CLUSTER.** This session can pass PASS-SCAN
  (HU reaches gateway/ECUs read-only) while PASS-CLUSTER (BMW nav on
  cluster, service/Check Control in HU, kombi-player frames delivered
  with no DisplaySink timeout) still fails. PASS-SCAN alone authorises
  read-only scan/gauge install *testing* later; cluster/HUD features
  stay blocked until PASS-CLUSTER passes on its own evidence. Neither
  result is rounded up into the other.

## Script (T+0 = charger connected, car parked, the maintainer present)

### Block 0 — Setup and symptom baseline (T+0 to T+15)
- T+0 Charger on, ignition fully on (diagnostic mode alone leaves the
  cluster blank and invalidates cluster observations).
- T+2 Record: voltage, odometer photo, tamper dot yes/no, BMW nav
  guidance active yes/no, cluster nav display yes/no, service/Check
  Control present in HU yes/no, NBT-AAD running/stopped, Android Auto
  state. Photograph HU home + My Vehicle menu order as found.
- T+8 Module mileages read + photographed (gateway/cluster/any module
  the tool shows) — the tamper-dot insurance record. If the tool
  cannot show them, note that explicitly; it blocks future unplugging,
  not this read-only session.
- T+12 Baseline diagnostics pull (existing SaveDiag/Pull diagnostics
  path), saved untouched as the pre-session snapshot.

### Block 1 — Foreign plugin inventory, read-only (T+15 to T+30)
- T+15 Installer inventory/dry-run mode only (`--apply` stays refused):
  list every Plugins folder, connector ID, weight; name foreign
  plugins (NBT-AAD/NBTApps, MTools 247, anything else) explicitly.
- T+22 Check the 260–274 block is free on this car; any clash is a
  finding that aborts future install planning, not something fixed
  today. Foreign folders are never touched, renamed or deleted.
- T+27 Save inventory output with the baseline snapshot. Voltage check.

### Block 2 — External baseline scan (T+30 to T+45)
- T+30 External read-only scan (MCoding/MRadar class, ENET): 36-ECU
  fault read `19 02 0C` + ident of `0x10/0x60/0x40/0x12/0x13`, saved
  with timestamps. This is the comparison truth for the HU probe.
- T+40 Note any ECU silent/refusing externally. If the external scan
  itself is missing ECUs, stop: car-side fault beyond the HU, diagnose
  the car first (f90-profile §6.4) — PASS-SCAN cannot be judged
  against a broken baseline.

### Block 3 — PASS-SCAN probe ×3 (T+45 to T+90)
HU-side read-only probe (minimal, removable, existing collector/Pull
style — no suite install), sequential, per f90-profile §6.2. Each run:
ZGW `0x10`, KOMBI `0x60`, BDC `0x40` (+ `22 DA D6`), DME R `0x12`,
DME L `0x13`, HU self `0x63` (control); each `3E 00`, ident, `19 02 0C`;
raw TX/RX, NRCs and latency logged; one retry with longer budget,
`0x78` extensions logged, never resent.
- T+45 Run A as-is. External tool disconnected first.
- T+55 Run B after HU reboot/ignition cycle. NBT-AAD state unchanged.
- T+65 Run C after a full sleep/wake cycle (budget the sleep honestly;
  if the car will not sleep in the window, Run C is rescheduled, not
  faked — 2 runs cannot pass).
- T+80 Verdict against §6.3 on the pack sheet (`docs/parked-session-pack.md`
  §5; bench `evaluate_pass_scan_3` is only the gate-answer
  sub-check — ident/baseline/lease/no-new-DTC rows are judged
  from session evidence, Phase 6 G2): gate five + HU self answer positively 3/3,
  DTC sets match external baseline (status-bit movement only), ident
  consistent and DME R/L distinct/sided, no new comm DTCs, symptoms
  unchanged or improved. Any gate target timing out after retry,
  intermittent answers, HU view missing an externally-visible ECU, or
  lease failure = **FAIL**: no car install, suite stays PC/bench, the
  probe diff is the diagnostic product.
- PASS-CLUSTER observed and recorded separately in this block (nav on
  cluster during an active route, service/Check Control in HU,
  kombi-player log) — expected to still fail; recording it is the
  point, fixing it is not today's job.

### Block 4 — Touch proof on existing apps only (T+90 to T+105)
No MDeck screens exist on the car yet; this proves the panel/HMI
behaviour MDeck design assumes (**UNVERIFIED** on W20204I until now).
- T+90 Native menu (RHMI) surfaces already installed: tap a menu row,
  swipe-scroll a list, tap BACK-equivalent. Record per surface:
  tap works / tap ignored / swipe works / swipe ignored, with video.
- T+97 Full-screen app already installed (CalgonDD/iDriveDeck page):
  tap targets incl. bottom key-row zone x316..1124 and outside it
  (right of ~x1140 reached no button in OwlDrive emulator evidence).
  Controller focus vs tap focus: does a tap move the focus ring?
- T+103 Driving-screen rule check parked only: nothing arms by tap.
  Any surface that ignores taps is a design input (invisible-button
  overlay, OwlDrive pattern), not a fault the maintainer caused.

### Block 5 — S63 DID capture (T+105 to T+135)
Per docs/s63-did-capture.md §4, external ENET, read-only:
- T+105 Confirm `0x12` and `0x13` answer ident separately. One DME
  silent = stop this block, report; no single-bank profile.
- T+108 ProTool DME live data: screenshot the channel list first,
  record channel names as seen (which S63 channels exist is
  **UNVERIFIED** — never hunt for assumed names).
- T+112 State A (idle, hold 30 s): full raw DID set from **both banks
  in the same round** + ProTool values in the same minute; conflicting
  candidates captured together. Cold vs warm start noted.
- T+122 State B (~2,500 rpm parked, 20 s, no load): repeat. Load
  quantities stay **UNVERIFIED** after this — no public-road full-load
  testing for a gauge.
- T+130 DA2E Park check: EGS `22 DA2E` full raw reply + length in
  P, R, N, D (foot on brake, parked), engine running and engine
  off, plus DME `22 5542` second witness per position/state
  (upstream candidates conflict; `00 00` alone is never Park —
  see `docs/s63-did-capture.md` §4 step 5). Until reviewed the
  gate fails closed on Park-unknown.

### Block 6 — Rollback rehearsal, before any publish (T+135 to T+150)
Rehearsal only — nothing is published to the car in this session.
- T+135 On the PC against the Block 1 inventory: installer dry-run
  diff reviewed with the maintainer (entries to add, legacy to retire to
  timestamped backup, foreign left alone), staging + verify, publish
  to the synthetic HU, rollback, foreign byte-identical check
  (framework demo path). Crash-recovery journal shown once.
- T+145 Confirm the exact rollback command/steps the maintainer would run parked,
  where the backup folder lives, and that accent factory restore +
  probation behaviour (guardrails) is understood. Publish remains a
  separate, explicitly authorised session after evidence review.

### Block 7 — Close-out (T+150 to T+160)
- T+150 Post-session external re-read: no new comm DTCs vs Block 2,
  symptom state unchanged, voltage recorded, charger off last.
- T+155 Data bundle assembled (checklist below), VIN scrubbed from
  every text file before it leaves the car.

## Abort criteria (any one stops the session)
Voltage sagging or charger fault; ignition/HU reboot loop; new warning
lights or Check Control messages appearing during the session; external
baseline missing ECUs; a gate target intermittently answering (that is
a FAIL verdict to record, then stop — not a reason to keep probing);
any tool asking for a write/session/security step; the maintainer says stop.
Aborting is a successful outcome if the evidence is clean: partial
results stay labelled partial.

## Exact data to bring back
1. Block 0: voltage log, odometer + tamper-dot photos, symptom sheet,
   module mileages (or explicit "tool could not show them").
2. Baseline diagnostics snapshot (pre) + post-session re-read.
3. Foreign plugin inventory output (folders/connectors/weights).
4. External 36-ECU baseline scan with timestamps.
5. PASS-SCAN raw logs for runs A/B/C (TX/RX, NRCs, latency, lease
   behaviour) + verdict per §6.3; PASS-CLUSTER observations separately.
6. Touch-proof video + per-surface tap/swipe/focus results.
7. DID capture sheet: timestamp, bank, DID, raw hex, reply length,
   candidate decodes, ProTool channel name + value as seen, engine
   state, voltage; DA2E bytes per gear position; ProTool channel-list
   screenshot. No VIN in the sheet.
8. Rollback rehearsal result (dry-run diff, synthetic publish/rollback
   outcome) and the maintainer's publish go/no-go for a later session.

## Still UNVERIFIED after this session (by design)
PASS-CLUSTER unless its own evidence passes; load-state DID scalings;
touch on MDeck's own screens (none installed yet); lease behaviour
under drive conditions; accent probation on W20204I; SaveDiag cap
behaviour on the HU filesystem. Each stays labelled, none rounded up.

## Appendix — Tabletop rehearsal matrix (Phase 5 cycle 2, Team 1)

2026-12-13. The script above, executed on the bench before the car
ever produces a verdict: `framework/mdeck/rehearsal.py`
(`run_tabletop()` + `run_deviation_cases()`), asserted exact by
`framework/tests/test_phase5_cycle2_bench.py` (24 tests). Automated
rows run the cycle-1 bench scenario named; manual rows (photos,
touch, inventory review) are rehearsed as evidence checklists
validated against a synthetic complete bundle — the tabletop proves
the team knows what evidence each step must produce and what stops
the day, it does not fake the car producing it. Decisions:
CONTINUE / CONTINUE_WITH_FINDING / HOLD_INCOMPLETE_EVIDENCE /
STOP_BLOCK / FAIL_VERDICT_STOP / ABORT_SESSION /
NO_GO_INSTALL_PLANNING. This appendix authorises nothing the script
above does not; the maintainer's go/no-go on the day is unchanged.

| Step | Ref | Action | Scenario | Expected evidence | Decision |
|---|---|---|---|---|---|
| 0.1 | T+0 | Charger on, ignition fully on, voltage recorded | manual-evidence | voltage_v recorded at block boundary; charger on | CONTINUE |
| 0.2 | T+2 | Symptom baseline + odometer/tamper-dot photos | manual-evidence | symptom sheet complete; odometer photo; tamper dot yes/no; NBT-AAD state recorded | CONTINUE |
| 0.3 | T+8 | Module mileages read + photographed (or explicit cannot-show) | manual-evidence | mileages photographed OR explicit tool-cannot-show note | CONTINUE |
| 0.4 | T+12 | Baseline diagnostics snapshot saved untouched | recorded-pattern | 31 ok / 2 faults / 2 no-answer / 1 refused anchor shape; BDC 804415 + HU B7F8E5 st2F | CONTINUE |
| 1.1 | T+15 | Foreign plugin inventory, dry-run only (--apply refused) | manual-evidence | folders/connectors/weights listed; foreign plugins named | CONTINUE |
| 1.2 | T+22 | Connector block 260-274 free on this car | manual-evidence | 260-274 free, or clash recorded as finding | CONTINUE |
| 2.1 | T+30 | External baseline scan 36 ECUs + gate ident | healthy-f90 | 36/36 ok shape; DME ident distinct and sided | CONTINUE |
| 2.2 | T+40 | External scan missing ECUs = car-side fault, stop | faulting-hu-canbox | missing gate target named (0x60 in rehearsal) | ABORT_SESSION |
| 3.1 | T+45 | PASS-SCAN run A as-is (external tool disconnected) | healthy-f90 | gate five + HU self answer positively | CONTINUE |
| 3.2 | T+55 | PASS-SCAN run B after HU reboot, NBT-AAD unchanged | nbt-aad-active | HSFZ refused busy while NBT-AAD active (no contention), runs once inactive; MOST refused, NBT-AAD untouched | CONTINUE |
| 3.3 | T+65 | PASS-SCAN run C after sleep/wake (never faked, 2 runs cannot pass) | healthy-f90 | 3/3 independent runs pass; DTC sets identical across runs | CONTINUE |
| 3.4 | T+80 | Verdict vs f90-profile s6.3; PASS-CLUSTER recorded separately | faulting-hu-canbox | FAIL shape: PASS-SCAN fails naming 0x60, HU self answers; no install on this verdict | FAIL_VERDICT_STOP |
| 4.1 | T+90 | Touch proof: native RHMI surfaces (tap/swipe/BACK, video) | manual-evidence | per-surface tap/swipe result; video saved | CONTINUE |
| 4.2 | T+97 | Touch proof: full-screen app incl. bottom key-row zone | manual-evidence | tap targets incl. x316..1124 and outside it recorded; focus-ring behaviour recorded | CONTINUE |
| 5.1 | T+105 | DID capture: 0x12 and 0x13 answer ident separately | healthy-f90 | twin DME ident distinct and sided | CONTINUE |
| 5.2 | T+108 | ProTool channel list screenshotted, names as seen | manual-evidence | channel-list screenshot; names recorded as seen | CONTINUE |
| 5.3 | T+112 | State A idle: full DID set both banks same round + ProTool | manual-evidence | capture sheet validates COMPLETE for state A; scaling flags UNVERIFIED | CONTINUE |
| 5.4 | T+122 | State B ~2500 rpm parked: repeat; load stays UNVERIFIED | twin-dme-imbalance | headline = lower bank, never averaged; alert disabled by default | CONTINUE |
| 5.5 | T+130 | DA2E Park check: raw bytes in P/R/N/D | manual-evidence | DA2E bytes for all four positions | CONTINUE |
| 6.1 | T+135 | Rollback rehearsal on PC vs Block 1 inventory (nothing published) | manual-evidence | dry-run diff reviewed with the maintainer; synthetic publish/rollback outcome; foreign byte-identical | CONTINUE |
| 7.1 | T+150 | Post-session re-read: no new comm DTCs, voltage, charger off last | recorded-pattern | same 31/2/2/1 shape as baseline anchor | CONTINUE |
| 7.2 | T+155 | Data bundle assembled, VIN scrubbed from every text file | manual-evidence | bundle checklist complete; VIN masked shape only | CONTINUE |

22 steps, Blocks 0-7 all covered; 10 automated rows, 12 manual-
evidence rows. Missing evidence flips a manual row to its deviation
decision (HOLD for baseline/bundle, NO_GO_INSTALL_PLANNING for the
connector block, CONTINUE_WITH_FINDING for touch) — unit-tested with
an empty bundle.

### Deviation cases executed (abort paths trigger, non-aborts do not)

| Case | Script ref | Observed (executed) | Decision |
|---|---|---|---|
| voltage-sag-mid-probe | Hard rules + Abort criteria | asked 0x10/0x60/0x40, then sag: 0x12/0x13/0x63 never asked, partial labelled PARTIAL, PASS-SCAN false | ABORT_SESSION |
| pass-scan-fail | Block 3 T+80 | 31 ok / 2 faults / 3 no-answer (KOMBI 0x60 silent from HU view, HU self answers) | FAIL_VERDICT_STOP |
| gateway-busy | Block 3 verdict (lease failure = FAIL) | refused with 0 asked, no queue, no auto-resume; quick-17 clean after lease frees | FAIL_VERDICT_STOP |
| silent-kafas-not-abort | Block 2/3 (KAFAS not a gate target) | 35 ok / 1 no-answer; PASS-SCAN passes, KAFAS re-asked every scan, silence is a finding, never "not fitted" | CONTINUE_WITH_FINDING |
| external-baseline-missing-ecus | Block 2 T+40 | external no-answer = [0x60] | ABORT_SESSION |
| one-dme-silent-did-capture | Block 5 T+105 | DME R 0x12 ok, DME L 0x13 no-answer; no single-bank profile, banks never merged | STOP_BLOCK |
| connector-block-clash | Block 1 T+22 | 260-274 not free: finding recorded, foreign folders untouched | NO_GO_INSTALL_PLANNING |
| touch-ignored-surface | Block 4 T+103 | tap ignored recorded per surface with video; overlay is the design input | CONTINUE_WITH_FINDING |

Voltage-sag detail: probe order is gate five + HU self
(`bench.GATE_TARGETS` + 0x63), guard checked before each ECU
(`guardrails.VoltageGuard`, abort < 12.4 V / resume >= 12.7 V,
thresholds still UNVERIFIED placeholders); sag after 3 ECUs leaves
the remaining 3 never asked, and a partial probe can never
PASS-SCAN (`bench.evaluate_pass_scan` refuses partial reports).
Sag-before-first-ECU (0 asked) and no-sag (full probe passes) are
also unit-tested. QA hook: `cd framework && python3 -m unittest
tests.test_phase5_cycle2_bench` — matrix decisions, deviation
decisions and counts must match this appendix exact.
