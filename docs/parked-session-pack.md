# Parked-car session pack — Session 1, read-only (Phase 7, Team 1)

2026-12-13/14. The exact first-session checklist for the maintainer's 2019 F90
pre-LCI (`NBTevo_W20204I`, 1440×540 touch, twin DME `0x12` right /
`0x13` left, 36 ECUs, KAFAS `0x5D`, NBT-AAD v1.9.131 untouched).
Companions: `docs/parked-session.md` (script + tabletop appendix),
`docs/f90-profile.md` §6 (gate criteria), `docs/s63-did-capture.md`,
`docs/phase6-parked-readiness.md` (gaps G1–G15, dispositioned in
`docs/phase7-improvement.md`).

**This pack authorises nothing.** the maintainer confirms go/no-go on the day.
Session 1 is evidence collection only. Any install/publish, write,
clear, coding, strobe or unplugging is a separate later decision
after this evidence is reviewed. Nothing in Session 1 may be
improvised into a write because "we're already here".

## 0. Explicitly NOT done in Session 1

- No install, publish, staging-to-car, or `--apply` (refused in code).
- No writes of any kind: no `14` clear, `10` session escalation
  beyond what a read demands, `27` security, `2E`/`2F` write/IO,
  `31` routine, `11` reset, coding, FSC, accent/picture change,
  service reset/history write, tune/flap/xDrive command.
- No MStrobe actuation, no FLM01 channel mapping
  (`docs/flm01-test-protocol.md` is a separate later session after
  PASS-SCAN + DA2E capture + the maintainer's explicit go-ahead).
- No unplugging, bypassing or disturbing the CAN box, HU, cluster,
  gateway or any wiring. No connector wiggle "to see".
- No toggling NBT-AAD/Android Auto/AirPlay to provoke a result;
  its state is recorded and held constant. No second Android Auto.
- No public-road or full-load testing for a gauge. No drive test.
- No contacting authors, no public push, no sharing the bundle
  before the VIN scrub in Block 7.

## 1. Preconditions (all must hold before T+0; fail closed)

### 1.1 Before the day (PC, no car)

- [ ] `./ci.sh` green in `framework/` at the then-current test count
      (478 at Phase 7 close; re-count and record the number run).
      Bench scenarios + tabletop rehearsal run that morning
      (`docs/bench-scenarios.md`, `docs/parked-session.md` appendix)
      so every verdict shape has been seen before the car makes one.
- [ ] **Probe tool decided and named (G1).** There is no HU-side
      PASS-SCAN probe tool in `framework/` today (CLI subcommands
      are plan/allocation/stage/verify-staging/scan-sim/demo/
      payload-policy/soak). Before the day, the maintainer/coordinator picks
      exactly one, in writing, in the bundle header:
      (a) an existing on-car collector/Pull-diagnostics path, named
      with version; (b) external ENET only — in which case
      PASS-SCAN is **not tested** and must be recorded
      `NOT TESTED`, never FAIL and never PASS (OwlDrive v2.33
      link-test lesson, `247db98`: a failed/absent test says
      "not tested", never "link down"); or (c) a host-built probe
      rehearsed on bench/sim first. Improvising a probe at the car
      is a no-go.
- [ ] **PASS-SCAN comparator ready (G2).** `bench.evaluate_pass_scan_3`
      is only the gate-answer sub-check (gate five + HU self answer,
      DTC sets equal across 3 runs, status bytes included — stricter
      than profile §6.3). Full §6.3 also needs ident consistency/
      sidedness, external-baseline DTC match (status-bit movement
      only), lease/gateway-error evidence and no-new-comm-DTCs.
      Those are judged on the Block 3 sheet in §5 below, pre-printed.
      Verdict wording must distinguish: gate sub-check result /
      full §6.3 PASS-SCAN / PASS-CLUSTER / NOT TESTED.
- [ ] **Voltage source decided (G3).** BDC `22 DA D6` (u16/10 V,
      8–17 V sanity, PROVEN-F90 externally) is **not** in the scan
      allowlist (`scan.ALLOWED_DIDS` = F187/F18C/F101/F197), so
      MDeck scan code cannot read it. Session 1 voltage comes from
      the external ENET tool (or charger display), and the source is
      written next to every reading. Abort/resume numbers
      12.4/12.7 V are UNVERIFIED placeholders (`guardrails.py`);
      the agreed rule is conservative: sag = stop.
- [ ] **Inventory path named (G4).** Real-car plugin inventory is
      not implemented in `framework/` (fixtures/trees only,
      `--apply` refused, no SSH/ENET inventory code). Name the
      existing upstream installer inventory/Pull path + version and
      its output format before the day, or Block 1 is recorded as
      screenshots-only evidence and labelled as such.
- [ ] Evidence bundle folder created on the PC with the §9 checklist
      file inside it; VIN-scrub step (§9) rehearsed on a dummy file.
- [ ] DID capture sheet ready + transcription dry-run done (G8):
      `rehearsal.validate_capture` exercised on a fake export
      (84 records = 2 banks × 2 states × 21 DIDs + DA2E P/R/N/D).
      Single requests only in Session 1 — no grouped reads
      (OwlDrive v2.21 grouped `22` ≤7 DIDs is a later design
      decision; grouped replies complicate the 4300 length trap).
- [ ] Touch target list printed from §6 (G9), incl. the 36 px key
      row vs ≥76 px mock question stated as the thing being tested.
- [ ] Abort caller named (the maintainer, or the maintainer + one named second), abort
      criteria (§8) read aloud, Run C sleep fallback agreed (G7):
      if the car will not sleep in-window, Run C is rescheduled to
      a second visit. 2 runs cannot pass. Session splits, never fakes.
- [ ] Charger/battery support, ENET cable/tool, ProTool device,
      phone for photos/video, second person or screen-record for
      logging. Bundle storage with room for video.

### 1.2 At the car, before T+0

- [ ] the maintainer present for the whole session. Car parked, Park, parking
      brake as the maintainer normally leaves it, wheels straight not required.
- [ ] Charger/battery support connected **first**, removed **last**.
- [ ] Ignition fully on for observations (diagnostic mode alone
      leaves the cluster blank and invalidates cluster evidence).
- [ ] One diagnostic client at a time, all day. External ENET tool
      and HU probe never run together.
- [ ] Read-only allowlist from any MDeck tooling, Session 1 subset:
      `3E 00`, `19 02 0C` (headline mask only — not FF/AF detail
      masks), ident `22 F187/F18C/F101/F197`, plus the external-tool
      DID-capture reads in Block 5 and BDC `22 DA D6` voltage /
      EGS `22 DA2E` / DME `22 5542` reads named there. `F190` (VIN)
      is never requested. Anything else a tool asks for = abort
      that block (§8).
- [ ] VIN masked/local only in every note, photo caption and file
      that leaves the car (WMI + masked + last 3 shape).

## 2. Minute plan (budgets, not car facts)

Overrunning a block means stop and reassess, not rush the next.
Total planned 160 min + close-out; a split across two visits
(Run C sleep, or any abort) is a normal outcome.

| Clock | Block | Gate to proceed |
|---|---|---|
| T+0–15 | 0 Setup, symptoms, mileages, baseline pull | Voltage + symptoms recorded |
| T+15–30 | 1 Foreign plugin inventory (read-only) | 260–274 status known |
| T+30–45 | 2 External baseline scan (36 ECUs) | Baseline trustworthy |
| T+45–90 | 3 PASS-SCAN probe ×3 + PASS-CLUSTER observation | Full §6.3 verdict or recorded FAIL / NOT TESTED |
| T+90–105 | 4 Touch proof, existing apps only | Per-surface results recorded |
| T+105–135 | 5 S63 DID capture + DA2E/5542 (external ENET) | Sheet validates COMPLETE or labelled PARTIAL |
| T+135–150 | 6 Rollback rehearsal (PC only) | Dry-run diff reviewed with the maintainer |
| T+150–160 | 7 Close-out, post re-read, bundle + VIN scrub | Bundle complete before charger off |

If Block 3 cannot run (no probe tool, option 1.1(b)): Blocks 4–7
still run, PASS-SCAN is recorded `NOT TESTED`, and no install
planning follows from this session.

## 3. Block 0 — Setup, symptom baseline, mileages (T+0–15)

- [ ] T+0 Charger on, ignition fully on. Voltage recorded with
      source. Expect ≥12.4 V engine-off on support or charging
      voltage engine-on (profile §6.1) — record actual; sagging
      battery ends the session (§8).
- [ ] T+2 Symptom sheet, as found, before touching anything:
      odometer photo; tamper dot yes/no; BMW nav guidance active
      yes/no; cluster nav display yes/no; service/Check Control
      present in HU yes/no; NBT-AAD running/stopped; Android Auto
      state; light-switch position; engine on/off. Photograph HU
      home + My Vehicle menu order as found. Record which car-
      picture entry the F90 resolves to if the menu shows it
      (CalgonDD `e9a3055`: picture identity is list-driven, not
      filename-driven — observation only, no picture change).
- [ ] T+8 **Module mileages read + photographed before anything is
      touched** (gateway/cluster/any module the tool shows), plus
      DTCs and tamper-dot state. This is the tamper-dot insurance
      record: unplugging can let stored mileages sync and light
      the tamper dot, and that damage is done by the unplug itself.
      Nothing is unplugged in Session 1 regardless. If the tool
      cannot show mileages, write that explicitly — it blocks any
      future unplugging until they can be read; it does not block
      this read-only session.
- [ ] T+12 Baseline diagnostics pull (existing SaveDiag/Pull path),
      saved untouched as the pre-session snapshot. Do not edit,
      rename-in-place or "tidy" it; copies only.

## 4. Blocks 1–2 — Inventory, external baseline (T+15–45)

### Block 1 — Foreign plugin inventory, read-only (T+15–30)

- [ ] T+15 Inventory/dry-run mode only (`--apply` stays refused):
      every Plugins folder, connector ID, weight. Foreign plugins
      named explicitly (NBT-AAD/NBTApps, MTools 247, anything else).
      Foreign folders are never touched, renamed or deleted.
- [ ] T+22 Connector block 260–274 free on this car, or clash
      recorded as a finding. A clash is `NO_GO_INSTALL_PLANNING`;
      it is not fixed today and does not abort evidence collection.
- [ ] T+27 Inventory output saved with the baseline snapshot, in
      the named format (G4). Voltage re-checked + source.

### Block 2 — External baseline scan (T+30–45)

- [ ] T+30 External read-only scan (MCoding/MRadar class, ENET):
      all 36 ECUs in Appendix A, fault read `19 02 0C` per ECU,
      ident of `0x10/0x60/0x40/0x12/0x13`, timestamped. Twin DME
      recorded separately, never merged. KAFAS is `0x5D`; `0x50`
      is never asked. This is the comparison truth for Block 3
      and the scan-vs-ProTool 36 list (§7).
- [ ] T+40 Silent/refusing ECUs noted as "did not answer / refused
      (NRC …)", never "absent/dead". If the external scan itself
      is missing gate ECUs: **abort** — car-side fault beyond the
      HU, diagnose the car first (profile §6.4); PASS-SCAN cannot
      be judged against a broken baseline. Silent non-gate ECUs
      (e.g. KAFAS) are findings, not aborts, and are re-asked
      every scan (no learned-skip, ever).

## 5. Block 3 — PASS-SCAN probe ×3 (T+45–90)

HU-side read-only probe only if the §1.1 probe decision was (a) or
(c). Sequential, per profile §6.2. Order per run: ZGW `0x10` →
KOMBI `0x60` → BDC `0x40` → DME R `0x12` → DME L `0x13` → HU self
`0x63` (control). Per target: `3E 00`, ident (`22 F197` or
`22 F101`), `19 02 0C`. BDC voltage `22 DA D6` only via the
external source rule (§1.1 G3) unless the named probe path is
allowlist-reviewed for it in writing before the day.

- [ ] T+45 Run A as-is. External tool disconnected first.
- [ ] T+55 Run B after HU reboot/ignition cycle. NBT-AAD state
      unchanged. Record reboot method + time to menus back.
- [ ] T+65 Run C after a full sleep/wake cycle. Budget the sleep
      honestly; if the car will not sleep, Run C is rescheduled,
      not faked — 2 runs cannot pass.
- [ ] Per run, log: raw TX/RX, NRCs, per-ECU latency, retry used
      (one retry, longer budget), `0x78` extensions (logged,
      waited, never resent), gateway errors (`0x0043` unknown
      destination / `0x0045` not ready), lease acquire/busy/yield
      events (G6 — which resident apps hold `127.0.0.1:42861` and
      what NBT-AAD does to it is UNVERIFIED; unlogged lease =
      §6.3 lease evidence absent by construction). Gateway busy
      with no clean acquire = FAIL evidence, not a reason to fight
      another collector or queue.
- [ ] T+80 Verdict on this sheet, all rows required for PASS-SCAN:
      1. Gateway connected 3/3; no unresolved busy/lease failure;
         no `0x0043`/`0x0045` for any gate target.
      2. `0x10/0x60/0x40/0x12/0x13` answer `3E 00` + `19 02 0C`
         positively 3/3 (documented repeatable ident-DID NRC
         allowed; `3E 00`/`19 02 0C` must be positive), HU self
         `0x63` answers (control).
      3. HU DTC sets match Block 2 external baseline per ECU,
         status-bit movement only; no externally-visible ECU
         missing from HU view; no phantom ECU.
      4. Ident consistent across runs and vs baseline; DME R/L
         distinct and correctly sided.
      5. No new comm DTCs in Block 7 post re-read; symptoms
         unchanged or improved.
      Any gate target timing out after retry, intermittent answers,
      or lease failure = **FAIL**: record it, stop probing, no car
      install, suite stays PC/bench, the probe diff is the product.
      Bench `evaluate_pass_scan_3` may be run on the recorded
      reports as the gate sub-check only; it does not replace
      rows 3–5.
- [ ] **PASS-CLUSTER recorded separately, same block, never merged
      into PASS-SCAN.** Observe only: BMW nav on cluster during an
      active route yes/no; service/Check Control in HU yes/no;
      kombi-player/DisplaySink evidence if a log source was named
      before the day (G11 — if none is obtainable parked, write
      `UNVERIFIED`, not "observed"). Expected to still fail;
      recording it is the point. PASS-SCAN without PASS-CLUSTER
      authorises read-only scan/gauge install *testing* later;
      cluster/HUD features stay blocked. Neither result rounds
      up into the other.

## 6. Block 4 — Touch proof, existing apps only (T+90–105)

No MDeck screens exist on the car. This proves the panel/HMI
behaviour the design assumes (UNVERIFIED on W20204I until now).
Video everything; record per surface: tap works / tap ignored /
swipe works / swipe ignored / focus ring follows tap yes/no.
An ignored tap is a design input (invisible-button overlay,
OwlDrive pattern), `CONTINUE_WITH_FINDING`, not an abort and not
a fault the maintainer caused.

Target list (G9), in order:

- [ ] T+90 Native RHMI menu surfaces already installed: tap a menu
      row centre; tap row edges; swipe-scroll a list; tap
      BACK-equivalent. Note whether tap moves the focus ring and
      whether rotate then moves from the tapped item (one shared
      focus) or from the old position (two foci = finding).
- [ ] T+97 Full-screen app already installed (CalgonDD/iDriveDeck
      page): tap each drawn key; tap the bottom key-row zone
      x316..1124; tap just above the proven row (y494 boundary:
      the framework row is 36 px, y494..530, OwlDrive
      `fs_screens.c` car-tested v2.23 `aa94cc2`; design mocks draw
      ≥76 px targets — tap the upper half of a ≥76 px drawn target
      and record whether it delivers, delivers only in the lower
      36 px, or not at all; that answer resolves 36 vs ≥76);
      tap left of x180 (BMW frame) and right of ~x1140 (emulator
      dead zone) as negative controls; tap a ≥76 px in-page target
      inside x180..1140 if the installed app has one.
- [ ] T+103 Parked only: confirm nothing arms by tap on a driving
      screen. Do not test tap-arming while moving, ever.
- [ ] Record: panel response feel (missed taps, double delivery),
      glare/legibility note, day/night behaviour as found. Swipe
      has no upstream precedent; a working swipe here is new
      evidence, a dead swipe retires swipe-dependent design.

## 7. Block 5 — S63 DID capture (T+105–135, external ENET, read-only)

Per `docs/s63-did-capture.md` §4–§5 as amended Phase 7. No invented
values: every scaling stays a candidate until §5 criteria pass on
both banks at every captured state. Only 4205/586F are corroborated
(iDriveDeck dme8ff rows `dme_signal_table.h:34-35` vs OwlDrive
`tuning_data.c:62` / `engine_data.c:106`; both F90-unproven).

- [ ] T+105 Confirm `0x12` and `0x13` answer ident separately.
      One DME silent = `STOP_BLOCK`, report; no single-bank profile,
      banks never merged or copied across.
- [ ] T+108 ProTool DME live data: screenshot the channel list
      first; record channel names **as seen** (which S63 channels
      exist is UNVERIFIED — never hunt for assumed names).
- [ ] T+112 State A (idle, hold 30 s; cold vs warm noted): full
      21-DID raw set — 4201, 4205, 4300, 4310, 4402, 4436, 4704,
      4A49, 4AB0, 554A, 56C1, 56D7, 5640, 5658, 5717, 580F, 5822,
      586F, 5889, 59FD, 4000 block — from **both banks in the same
      round**, single requests, + ProTool values in the same
      minute. Conflicting candidates (5889 vs 5640/4704; 56D7 vs
      5658/56C1) captured together, never minutes apart.
- [ ] T+122 State B (~2,500 rpm parked, 20 s, no load): repeat.
      Load quantities stay UNVERIFIED after this session.
- [ ] Per record: timestamp, bank, DID, raw hex, **reply length**,
      candidate decodes, ProTool channel + value as seen, engine
      state (rpm, coolant/oil temp if shown), voltage + source.
      4300 reply length is part of the verdict (1-byte S55-verified
      vs 2-byte dme8ff candidate). 586F signedness is tested at low
      pressure (decoded ≥0, rises with rpm). Sentinel/empty
      replies (OwlDrive −40 °C gearbox lesson) are recorded raw
      and rendered `--`, never as a plausible value. Fallback DIDs
      (4402/4436) never silently substitute for a primary.
- [ ] T+130 **DA2E Park capture, both engine states.** EGS
      `22 DA2E` raw reply (full bytes + length) in P, R, N, D,
      foot on brake, parked — engine running, then engine off /
      ignition on if the tool still answers. Upstream candidates
      conflict and none is F90-proven: CalgonDD
      `mstrobe_worker.c:206-214` accepts only reply[3]=0,
      reply[4]=6, exact 5-byte reply; OwlDrive `xdrive_g30.c:55-66`
      accepts reply[4]=6 (engine off) / 1 (running), or reply[4]=0
      only with second witness DME `22 5542`=0x04 (its dev car:
      P=00 00, R=01 01, N=02 02, D=03 03; 5542 P=04/R=02/N=01/D=05).
      So also capture DME `22 5542` (both banks if it answers on
      both; record which) in P/R/N/D, same states. `00 00` alone
      is never accepted as Park (empty-answer trap). Until this
      capture is reviewed, MStrobe/FLM01 gates fail closed on
      Park-unknown. Speed witness `01 0D` = 0 recorded alongside;
      speed-reading-lost = gate stop (iDriveDeck `ca24fbb`).
- [ ] Sheet validated (`validate_capture`): COMPLETE or labelled
      PARTIAL with missing cells named. Partial is valid evidence;
      it just cannot accept a scaling.

Scan-vs-ProTool 36 check (closes Block 2/5): Appendix A list ticked
against (i) external baseline, (ii) ProTool module list as seen,
(iii) HU probe view if Block 3 ran. Any ECU in one list and not
another is a named finding with address; unknown source address =
finding (the KAFAS `0x5D` lesson), never silently dropped.

## 8. Blocks 6–7, abort criteria

### Block 6 — Rollback demonstration gate (T+135–150, PC only)

Nothing is published to the car in Session 1. The gate is a
demonstration, and it must pass before any later publish session
is even scheduled:

- [ ] T+135 Against the Block 1 inventory: installer dry-run diff
      reviewed with the maintainer (entries to add 260–272 selection, legacy
      to retire to timestamped backup — never deleted, foreign
      incl. NBT-AAD left alone), staging + sha256 verify, publish
      to the synthetic HU, rollback, foreign byte-identical check
      (framework demo path), crash-recovery journal shown once.
- [ ] T+145 Exact rollback steps the maintainer would run parked, backup
      folder location, accent factory-restore + probation
      behaviour understood. Bundle authenticity stated plainly:
      release bundle is UNSIGNED (hash-chain format 2, internal
      consistency only) — trust comes from the out-of-band hash
      comparison, not the bundle itself.
- [ ] Gate wording recorded: rollback demonstrated on synthetic
      HU = gate passed for *planning* a publish session. It is
      not a publish authorisation. Publish needs PASS-SCAN +
      evidence review + the maintainer's explicit go-ahead, separately.

### Block 7 — Close-out (T+150–160)

- [ ] T+150 Post-session external re-read (gate five + any ECU
      that faulted in Block 2): diff vs Block 2 by the pre-agreed
      method (G10 — same tool, same mask `19 02 0C`, files named
      pre/post; status-bit movement noted, new comm DTCs = FAIL
      row 5). Symptom state re-recorded; voltage + source;
      charger off last.
- [ ] T+155 Bundle assembled per §9, VIN scrubbed from every text
      file before anything leaves the car/PC, hashes recorded.

### Abort criteria (any one stops the session or block as marked)

Voltage sagging or charger fault; ignition/HU reboot loop; new
warning lights or Check Control messages during the session;
external baseline missing gate ECUs (abort); intermittent gate
target (record FAIL, then stop probing — not a reason to keep
trying); gateway busy that will not clear cleanly; any tool asking
for a write/session/security step; NBT-AAD/Android Auto behaviour
changing unexpectedly (disturbance — stop, record, do not toggle
to "fix" it); unexpected write-shaped prompt from any tool;
the maintainer says stop. Aborting with clean partial evidence is a
successful outcome; partial stays labelled partial.

## 9. Exact data/logs/photos to bring back

Bundle checklist file travels inside the bundle; every item either
present or explicitly `NOT OBTAINED — reason`. No silent gaps.

1. Header: date, probe-tool decision (a/b/c + name/version),
   inventory path/version, voltage source, abort caller, ci.sh
   test count run that morning, NBT-AAD state held.
2. Block 0: voltage log (value, source, time per block boundary),
   odometer + tamper-dot photos, symptom sheet, HU home/My
   Vehicle photos, module mileages or explicit cannot-show note.
3. Baseline diagnostics snapshot (pre, untouched) + Block 7 post
   re-read + diff note.
4. Foreign plugin inventory output (folders/connectors/weights)
   or labelled screenshots-only substitute.
5. External 36-ECU baseline scan with timestamps (Appendix A
   ticked) + ProTool module-list screenshot.
6. PASS-SCAN raw logs runs A/B/C (TX/RX, NRCs, latency, retries,
   `0x78`, gateway errors, lease events) + §5 verdict sheet;
   or `NOT TESTED` with the §1.1 decision. PASS-CLUSTER
   observations separately, `UNVERIFIED` where unobtainable.
7. Touch-proof video + per-surface tap/swipe/focus sheet (§6),
   incl. 36 px vs ≥76 px delivery answer and negative controls.
8. DID capture sheet (validated COMPLETE/PARTIAL) + ProTool
   channel-list screenshot + DA2E/5542 raw bytes per position per
   engine state. No VIN in the sheet.
9. Rollback rehearsal result (dry-run diff, synthetic
   publish/rollback outcome, foreign byte-identical) + the maintainer's
   publish go/no-go for a later session (default: no decision
   yet, evidence review first).
10. `MANIFEST.txt`: every bundle file with sha256; VIN-scrub grep
    result over all text files (masked shape only) recorded
    before the bundle is copied anywhere.

## 10. Still UNVERIFIED after a perfect Session 1

PASS-CLUSTER (unless its own evidence passes); load-state DID
scalings; every DID ProTool has no channel for; touch on MDeck's
own screens (none installed); lease behaviour under drive
conditions; accent probation + SaveDiag caps on the HU filesystem;
FLM01 channel→lamp map; DA2E encoding until the Block 5 capture is
reviewed against both upstream candidates; QNX payload build
(no licensed SDP here); hero-car likeness (the maintainer judges); bundle
authenticity (unsigned). Each stays labelled, none rounded up.

## Appendix A — Scan-vs-ProTool 36-ECU list

Generated from `docs/f90-ecu-registry.json` (36 ECUs, 17 quick,
KAFAS `0x5D` corrected from `0x50`). Tick: E = external baseline,
P = ProTool list as seen, H = HU probe view (gate five + HU self
only in Session 1; full HU 36 is a later install-test item).

| Addr | ECU | SGBD | Group | Quick | E | P | H |
|---|---|---|---|---|---|---|---|
| `0x12` | Engine DME right | DME8FF_R | powertrain | yes | [ ] | [ ] | [ ] |
| `0x13` | Engine DME left | DME8FF_L | powertrain | yes | [ ] | [ ] | [ ] |
| `0x18` | Transmission (EGS) | GSZFB1 | powertrain | yes | [ ] | [ ] | [ ] |
| `0x19` | Transfer case | LMV_G11 | powertrain | yes | [ ] | [ ] | [ ] |
| `0x0F` | Rear differential | GSD_F90 | powertrain | yes | [ ] | [ ] | [ ] |
| `0x5E` | Gear selector | GWS_G11B | powertrain | no | [ ] | [ ] | [ ] |
| `0x29` | Stability control (DSC) | DSC_G11 | chassis | yes | [ ] | [ ] | [ ] |
| `0x30` | Electric steering (EPS) | EPS_G11 | chassis | yes | [ ] | [ ] | [ ] |
| `0x76` | Virtual dynamics (VDP) | VDP_G11 | chassis | yes | [ ] | [ ] | [ ] |
| `0x10` | Central gateway (ZGW) | ZGW_01 | body | yes | [ ] | [ ] | [ ] |
| `0x40` | Body domain controller (BDC) | BDC_G11 | body | yes | [ ] | [ ] | [ ] |
| `0x01` | Airbag (ACSM) | ACSM5 | body | yes | [ ] | [ ] | [ ] |
| `0x60` | Instrument cluster (KOMBI) | KOMB_G11 | infotainment | yes | [ ] | [ ] | [ ] |
| `0x63` | Head unit NBT EVO (HU_NBT2) | NBTEVO | infotainment | yes | [ ] | [ ] | [ ] |
| `0x61` | Telematics / emergency caller (ATM) | ATM | infotainment | yes | [ ] | [ ] | [ ] |
| `0x67` | iDrive controller | ZBE6 | infotainment | no | [ ] | [ ] | [ ] |
| `0x37` | Amplifier | AMPTHB10 | infotainment | no | [ ] | [ ] | [ ] |
| `0x3F` | Active Sound Design | ASD_10 | infotainment | no | [ ] | [ ] | [ ] |
| `0x5D` | KAFAS camera | KAFASG11 | driver_assist | yes | [ ] | [ ] | [ ] |
| `0x22` | Driver assistance (SAS) | SAS_G11 | driver_assist | yes | [ ] | [ ] | [ ] |
| `0x21` | Active cruise radar (FRR) | FRR_G11 | driver_assist | yes | [ ] | [ ] | [ ] |
| `0x06` | Surround camera (ICAM) | ICAM2 | driver_assist | no | [ ] | [ ] | [ ] |
| `0x20` | Radar front right | SRR01_VR | driver_assist | no | [ ] | [ ] | [ ] |
| `0x28` | Radar front left | SRR01_VL | driver_assist | no | [ ] | [ ] | [ ] |
| `0x08` | Radar rear right | SRR01_HR | driver_assist | no | [ ] | [ ] | [ ] |
| `0x2A` | Radar rear left | SRR01_HL | driver_assist | no | [ ] | [ ] | [ ] |
| `0x2C` | Ultrasonic / PDC (USS) | USS_G11 | driver_assist | no | [ ] | [ ] | [ ] |
| `0x43` | Light electronics left | FLM01_L | body | no | [ ] | [ ] | [ ] |
| `0x44` | Light electronics right | FLM01_R | body | no | [ ] | [ ] | [ ] |
| `0x78` | Climate control (IHKA) | IHKA_G11 | comfort | no | [ ] | [ ] | [ ] |
| `0x6D` | Seat driver | FAS_G11 | comfort | no | [ ] | [ ] | [ ] |
| `0x6E` | Seat passenger | BFS_G11 | comfort | no | [ ] | [ ] | [ ] |
| `0x53` | Seat pneumatic front left | SPNM_VL | comfort | no | [ ] | [ ] | [ ] |
| `0x59` | Seat pneumatic front right | SPNM_VR | comfort | no | [ ] | [ ] | [ ] |
| `0x56` | Sunroof (FZD) | FZD_G11 | comfort | no | [ ] | [ ] | [ ] |
| `0x0D` | Tailgate / trunk (HKFM) | HKFM_G11 | comfort | no | [ ] | [ ] | [ ] |

