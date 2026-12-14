# Phase 6 — Parked-session readiness: gaps + ordered checklist

2026-12-13 (Phase 6, Improvement team). Companion to
docs/parked-session.md (the script) and docs/bench-scenarios.md.
This file authorises nothing: the maintainer confirms go/no-go on the day,
read-only first, any install/publish is a separate later decision.
Nothing here was run on a car.

## 1. Gap list (script vs framework code, verified by reading)

### Blockers — session cannot produce its headline evidence without these

G1. **No HU-side PASS-SCAN probe tool exists.** Parked Block 3 assumes
"minimal, removable, existing collector/Pull style" probe.
framework/mdeck/cli.py subcommands are plan/allocation/stage/
verify-staging/scan-sim/demo/payload-policy/soak — no probe, no
raw TX/RX + latency log format, no gate-order (0x10/0x60/0x40/0x12/
0x13/0x63) runner. `scan.HsfzTransport` (scan.py:58) and
`bench.GATE_TARGETS` (bench.py:34) are parts, not a tool. Decide
before the day: existing CalgonDD collector/Pull path, external ENET
tool only (then PASS-SCAN is not tested at all), or build the probe
host-side first. Do not improvise on the day.

G2. **PASS-SCAN full §6.3 comparator unimplemented.**
`bench.evaluate_pass_scan(_3)` checks gate answers + DTC-set equality
across 3 runs only (bench.py:37-75, self-labelled sub-check at :45-47).
Ident consistency/sidedness, external-baseline DTC match
(status-bit movement only), lease/gateway-error evidence, "no new
comm DTCs" have no code. Verdict on the day would be manual —
pre-register the manual comparison sheet or implement the comparator
+ tests before the session.

G3. **Voltage guard cannot read voltage.** `guardrails.VoltageGuard`
+ `decode_dad6` exist, but `scan.ALLOWED_DIDS` = F187/F18C/F101/F197
(scan.py:37) — DA D6 is unsendable by design, and rehearsal simulates
volts. Parked hard rules list the allowlist without DA D6/DA2E yet
Block 0/3 require BDC `22 DA D6` readings. Resolve explicitly:
external tool reads voltage (record source per reading), or a
separate read-only voltage path is specified + allowlist-reviewed.
Thresholds 12.4/12.7 V remain UNVERIFIED placeholders.

G4. **Real-car inventory unimplemented.** Block 1 dry-run inventory
vs the actual HU: installer-core works on local fixtures/trees only,
`--apply` refused, no SSH/ENET read-only inventory in framework
(no ssh/enet code in mdeck/ or installer_core/). Existing upstream
installer inventory/Pull diagnostics is the realistic path — name it,
version it, and record its output format in the evidence list, or
Block 1 produces screenshots instead of data. OwlDrive v2.33 lesson:
a failed link test must say "not tested", never "link down".

G5. **No evidence-bundle validator.** Tabletop validates manual rows
against a synthetic bundle (rehearsal.py:258-306) and DID sheets have
`validate_capture`, but the parked "exact data to bring back" list
(8 items) has no checker: no VIN-scrub pass over bundle text files,
no hash manifest, no completeness gate before leaving the car.
Minimum: a checklist file in the bundle + scrub grep run on the PC
before anything leaves; better: small validator + tests (host work).

### Major — evidence quality / safety of interpretation

G6. **Lease behaviour on the car unknown and uninstrumented.** Bench
gateway-busy rehearses ScanPlan refusal, not wire lease contention;
UDP nudge delivery is sandbox-untestable (TEST-RESULTS cycle 1).
Which resident apps hold 127.0.0.1:42861, and what NBT-AAD does to
it, is UNVERIFIED. Block 3 must log lease acquire/yield/busy per run
or PASS-SCAN lease evidence (§6.3) is absent by construction.

G7. **Timing budgets unvalidated.** Scan timeouts 0.7 s / retry 2.0 s
(scan.py:221) vs OwlDrive "fault reads wait longer" (v2.28) and
Health-scan duration on a real gateway: unknown. Block 3 T+45–90
for 3 runs incl. HU reboot + sleep/wake is optimistic; sleep may not
happen in-window (script already says reschedule Run C, never fake).
Pre-decide: session splits across two visits if Run C cannot run.

G8. **DID capture has validator, no importer.** Real capture comes
from external ENET tool + ProTool screenshots; transcription into
`mdeck-did-capture` v1 JSON is manual and error-prone (4300 length
trap, bank siding). No CSV/export importer, no sentinel/empty-reply
table (-40 °C gearbox lesson, OwlDrive v2.10-15), grouped-read
replies (OwlDrive v2.21) not addressed. Dry-run the transcription
with a fake export before the day.

G9. **Touch proof has no capture format.** Block 4 per-surface
tap/swipe/focus results + video: no sheet, no element list tied to
design layout targets (x316..1124 key row, >x1140 dead zone), no
state-variant focus check. Without a pre-printed target list the
result is anecdote. Also unresolved: ≥76 px mock targets vs proven
36 px key row — parked proof is the only resolver.

G10. **Abort detection is manual.** "New warning lights / new comm
DTCs / symptom change" — no pre/post DTC diff tool, no symptom-sheet
template in tree. Block 7 re-read comparison will be eyeballed.
Pre-register: exact pre/post files, diff method, who calls abort.

G11. **NBT-AAD / PASS-CLUSTER observation method thin.** Script says
record state + observe nav/service/kombi-player, but no log source
named for kombi-player/DisplaySink evidence on this car, and
AirPlay/Android-Auto status-only rule means no toggling to provoke
it. Decide what evidence is actually obtainable parked; label the
rest UNVERIFIED rather than "observed".

G12. **Bench scenario gaps vs upstream failure history** (add before
relying on bench as rehearsal): speed-reading-lost gate stop
(iDriveDeck ca24fbb/v0.7.20), live-page short-silence link retention
(OwlDrive v2.30, 4 s/20 s rule), grouped-read refusal fallback
(OwlDrive v2.21), installer link-test false failure (OwlDrive
v2.33), child-reap ECHILD supervision (CalgonDD 0a6a80f), accent
probation + SaveDiag cap as scenarios (guardrails unit-tested, not
scenario-level), HU reboot mid-scan, lease holder crash.

### Minor

G13. User guide bench/parked section (user-guide.md:232-244) does
not mention tabletop rehearsal, DID dry-run validator, or deviation
cases — update after coordinator reconciliation.
G14. Roadmap Phase 6 (roadmap.md:56-63) says "Install read-only v1
only" in the same phase as PASS-SCAN pre-gates; parked script
correctly separates install into a later authorised session.
Roadmap wording should match the script (probe first, install
decision after evidence review, rollback demonstrated before drive).
G15. FLM01 mapping, MStrobe actuation, fault clear, coding: correctly
absent from parked script. Keep absent; flm01-test-protocol.md is a
separate later session after PASS-SCAN + the maintainer go-ahead.

## 2. Ordered parked-session checklist (read-only first)

Gate rule: a block starts only when the previous gate passes or is
explicitly recorded as finding/abort. the maintainer present throughout.
Charger on first, off last. Nothing unplugged, ever, in this session.

### Before the day (PC, no car)
- [ ] ci.sh green at current test count recorded (405 discoverable
      at Phase 6 audit; re-count on the day) + bench scenarios run.
- [ ] Probe tool decided (G1) and rehearsed on bench/sim; raw log
      format fixed (TX/RX, NRC, latency, lease events, timestamps).
- [ ] PASS-SCAN comparator sheet/tool ready (G2); verdict wording
      distinguishes gate sub-check vs full §6.3 vs PASS-CLUSTER.
- [ ] Voltage source decided (G3); abort threshold stated as
      UNVERIFIED placeholder, conservative rule agreed with the maintainer.
- [ ] Inventory path named + output format known (G4).
- [ ] Evidence bundle folder + checklist + VIN-scrub step ready (G5).
- [ ] DID capture sheet/validator + transcription dry-run done (G8).
- [ ] Touch target list printed from design geometry (G9).
- [ ] Abort caller + criteria agreed; Run C sleep fallback agreed (G7).

### Block 0 — Setup / baseline (gate: voltage + symptoms recorded)
- [ ] Charger on, ignition fully on, voltage recorded with source.
- [ ] Odometer + tamper-dot photos; symptom sheet (nav guidance,
      cluster nav, service/Check Control, NBT-AAD/AA state).
- [ ] Module mileages read + photographed, or explicit
      "tool cannot show them" (blocks future unplugging only).
- [ ] Baseline diagnostics snapshot saved untouched.
- Abort: voltage sag/charger fault, reboot loop, new warnings.

### Block 1 — Foreign inventory, read-only (gate: 260–274 status known)
- [ ] Every Plugins folder/connector/weight listed; foreign named
      (NBT-AAD/NBTApps, MTools 247, anything else).
- [ ] 260–274 free or clash recorded as finding (NO_GO install
      planning; foreign never touched/renamed/deleted).
- [ ] Inventory output saved with baseline; voltage re-checked.

### Block 2 — External baseline (gate: baseline trustworthy)
- [ ] External read-only 36-ECU fault read + gate ident, timestamped.
- [ ] Silent/refusing ECUs noted. External missing ECUs =
      ABORT_SESSION (car-side fault first; PASS-SCAN unjudgeable).
- [ ] One diagnostic client at a time from here on.

### Block 3 — PASS-SCAN ×3 (gate: full §6.3 or recorded FAIL)
- [ ] Run A as-is (external tool disconnected); Run B after HU
      reboot; Run C after sleep/wake — reschedule, never fake;
      2 runs cannot pass.
- [ ] Per run: gate five + HU self, 3E 00 / ident / 19 02 0C,
      raw TX/RX, NRCs, latency, 0x78 logged never resent, lease log.
- [ ] Verdict vs §6.3 incl. ident sidedness, baseline DTC match,
      no new comm DTCs, symptoms unchanged/improved.
- [ ] PASS-CLUSTER recorded separately; expected fail is a finding,
      not a session failure. Intermittent gate answer = FAIL, stop
      probing, keep evidence.

### Block 4 — Touch proof, existing apps only
- [ ] Native RHMI + full-screen surfaces: tap/swipe/BACK per target
      list incl. key-row zone and outside it; video saved.
- [ ] Focus-ring follows tap? Record per surface. Ignored tap =
      design input (CONTINUE_WITH_FINDING), not abort.

### Block 5 — S63 DID capture (external ENET, read-only)
- [ ] 0x12/0x13 ident separately; one silent = STOP_BLOCK.
- [ ] ProTool channel list screenshot first, names as seen.
- [ ] State A idle + State B ~2,500 rpm parked: both banks same
      round, raw hex + reply length + ProTool value same minute,
      voltage per round, DA2E P/R/N/D bytes.
- [ ] Sheet validates (COMPLETE/PARTIAL labelled); scalings stay
      UNVERIFIED; load quantities UNVERIFIED by design.

### Block 6 — Rollback rehearsal (PC only, nothing published)
- [ ] Dry-run diff vs Block 1 inventory reviewed with the maintainer; synthetic
      publish/rollback + foreign byte-identical shown.
- [ ] Exact rollback steps + backup location confirmed. Publish =
      separate authorised session after evidence review.

### Block 7 — Close-out (gate: bundle complete before charger off)
- [ ] Post-session external re-read diffed vs Block 2 (method G10).
- [ ] Bundle checklist complete, VIN scrubbed from every text file,
      hashes recorded. Charger off last.

### Abort criteria (any one stops the session)
Voltage sag/charger fault; ignition/HU reboot loop; new warning
lights or Check Control messages; external baseline missing ECUs;
intermittent gate target (record FAIL, then stop); any tool asking
for write/session/security step; connector clash discovered mid-
publish-planning (planning only); the maintainer says stop. Aborting with clean
partial evidence is a successful outcome; partial stays labelled.

## 3. Still UNVERIFIED after a perfect session
PASS-CLUSTER (unless its own evidence passes), load-state DID
scalings, touch on MDeck's own screens, lease under drive
conditions, accent probation on W20204I, SaveDiag cap on HU
filesystem, FLM01 channel map, QNX build, hero likeness.
