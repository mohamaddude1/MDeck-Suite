# S63 DID capture protocol — refined (Phase 3, Team 1)

Status: protocol only. Nothing here authorises a car session, a write,
or contacting any author. No BMW proprietary data is bundled; DID
numbers below are identifiers from the pinned open-source clones and
Phase 2 docs, scalings are candidates, not facts.

Car: 2019 F90 pre-LCI, `NBTevo_W20204I`, 1440x540 touch, twin-DME S63
(`0x12` right / `0x13` left, never merged), 36 ECUs (KAFAS `0x5D`),
NBT-AAD v1.9.131 untouched. Read-only capture; external ENET capture
may run before the gateway PASS-SCAN gate (`docs/f90-profile.md` §6),
on-HU reads may not.

Sources: `docs/v1-manifest.md` §5.2/§5.3, `docs/f90-profile.md` §3,
`docs/QA-improvement.md` §4.1–4.2, pinned clones CalgonDD v1.8.9
`e1c34a2`, iDriveDeck `9c947a5`, OwlDrive v2.34 `13c2ecd`.

## 1. Why capture is mandatory

Corroborated ≠ proven. iDriveDeck's own header says none of its
dme8ff rows "has been read on a car except the existing dme8ff_r
reference values" (`dme_signal_table.h:1-6`, verified in clone
2026-12-13). OwlDrive's scalings are B58-MG1-proven; its V8 handling
recognises the ECUs and reads the second DME from BMW files, but no V8
car has run it (manifest §5.1/§5.3), and its misfire loop reads
cylinders 5–8 from the wrong DME (`tuning_data.c` `rd16()` hardwires
`0x12`). **B58 scaling is rejected as S63 evidence**: a B58-proven
decode is a candidate to test, never a value to display. Same for
F30/N57 scalings (nbtevo-diag: transport transfers, scalings do not)
and F22-proven CalgonDD signals.

Until a scaling passes §5, the UI shows raw + "unverified scaling" or
blank, out-of-range shows raw, never silently clamped (profile §3.2).
Bank-balance alerting stays disabled until baseline logs from this
car set a the maintainer-approved threshold (manifest §5.1;
`framework/mdeck/f90logic.py` `BalanceConfig.alert_enabled=False`).

## 2. Candidate DIDs (from manifest §5.2, unchanged)

| DID | Quantity | Scaling candidates | Status |
|---|---|---|---|
| 4205 | Boost abs | iDD dme8ff_l/r raw×2/256 kPa (`dme_signal_table.h:34-35`) = raw/128 kPa; OwlDrive raw×20/256 hPa — same value | Upstream form used, raw 2560–57600 only, sentinel rejected; F90-unproven |
| 586F | Oil pressure | iDD raw×0.001 bar (unsigned); OwlDrive s16 hPa — **not identical** (differ at sentinel/high raw 0xFFFF/0x8000) | Upstream unsigned form used, 0–20000, sentinel rejected; F90-unproven, low-pressure signedness UNVERIFIED, verify vs ProTool |
| 4201 | Ambient | iDD raw/256 kPa | Unproven |
| 5889 | AFR/lambda | iDD raw×16/65536 | Unproven; conflicts with 5640/4704 |
| 5640 / 4704 | AFR act/tgt | OwlDrive raw×1470/4096 | Unproven |
| 4A49 | Timing | iDD s16/10 | Unproven; OwlDrive 4000-block + 59FD target |
| 580F | Intake temp | iDD raw×0.75−48 | Unproven |
| 56D7 | Rail pressure | iDD raw×0.02 bar | Unproven; conflicts with 5658/56C1 |
| 5658 / 56C1 | Rail act/tgt | OwlDrive raw/5 dbar | Unproven |
| 4300 | Coolant | iDD s16×0.1−273.14 (2-byte); S55 car-verified 1-byte raw×0.75−48 | Unproven + length trap: accept only validated reply length |
| 4AB0 | Boost target | OwlDrive raw×10/256 hPa | Unproven |
| 554A | Knock retard | OwlDrive raw = ddeg | Unproven |
| 5717 | Torque | OwlDrive raw = deci-Nm, one DME | Unproven; bank-vs-total unknown |
| 5822 / 4402 | Oil temp | OwlDrive u8 raw−60 / fallback u16×0.75−48 | Unproven; fallback never silently substitutes |
| 4436 | Oil pressure fallback | OwlDrive (raw−1013)/10 cbar | Unproven; same rule |
| 4310 | Coolant target | OwlDrive raw/10 | Unproven |
| 59FD | Timing target | OwlDrive s8×15/2 ddeg | Unproven |
| 4000 block | Omnibus (rpm@6/2, IAT@14, coolant@15, timing@17, torque@23, batt@25, knock@31+4n) | OwlDrive B58-proven | Unproven on S63; layout anchor (batt sane + rpm = OBD `01 0C`) adopted as live check |
| 4B23-25, 4B30-34 | Misfire counters | OwlDrive | Unproven + wrong-DME bug: cyl 1–4 → `0x12`, cyl 5–8 → `0x13`, per-bank DID lists not assumed identical |
| DA12 / DA2E / DBE1 / DBDF / DAD6 | EGS temp / gear-Park / DSC xDrive / brake pads / BDC voltage | various | DAD6 PROVEN-F90 (`22 DA D6`, u16/10 V, 8–17 V gate, MLights); rest unproven. DA2E Park encoding gates MStrobe — capture first (§4 step 5) |

Profile §3.2 candidates not in the clones (OBDb-derived leads,
year-ambiguous scalings: 4205-block coolant, 4506/4408/57C3 oil temp,
4402 oil level, 58BA ATF temp, DA25, 400B baro, DCDD/DEF1 door DIDs
at a `0x56` address that does not match this car's BDC `0x40`) stay
CANDIDATE/probe-only and are captured only if the round has budget;
address-mismatch DIDs are never presented as BDC values.

No legitimate open DID found (needs capture or stays out): CBS/service
remaining, steering angle, wheel speeds, exhaust-flap state, ASD
state, gear/M-drive state, transfer-case/diff temps and torque split,
lambda trims, RDC pressures, odometer, IHKA states, battery SoC/SoH.

## 3. Ground truth rules

- Reference = ProTool live values on this car, same minute as the raw
  capture. **Which ProTool channels exist for S63 is UNVERIFIED**:
  screenshot the channel list first, record channel names as seen,
  never hunt for assumed names (QA §4.2).
- Twin-DME separate throughout: every DID read on both `0x12` and
  `0x13`, recorded per bank. A value that only answers on one bank is
  recorded as such — never copied to the other bank, never merged
  into a whole-engine label. Vehicle-level channels (RPM/speed) name
  their source DME; bank disagreement is a finding.
- Mode 01 PIDs: 56 answered on this car (MCoding). Bank attribution
  (`0x12` vs `0x13`) and two-state validation per PID are part of
  this capture; SAE J1979 scalings in MLights are implemented, not
  individually validated (profile §3.2).

## 4. Capture session (parked, one session, read-only)

Prep: charger/battery support on, voltage recorded (BDC `22 DA D6`),
cold vs warm start noted, phone screen-record or second person
logging, no other diagnostic client connected, NBT-AAD state recorded
and held constant. Nothing written, no session escalation beyond what
a read demands, no clear/coding.

1. Connect external ENET (MCoding class); confirm `0x12` and `0x13`
   both answer ident separately. One DME silent = stop and report;
   do not capture a single-bank profile.
2. ProTool DME live data: screenshot the channel list first.
3. **State A** (cold or warm idle, hold 30 s): capture the full raw
   DID set — 4201, 4205, 4300, 4310, 4402, 4436, 4704, 4A49, 4AB0,
   554A, 56C1, 56D7, 5640, 5658, 5717, 580F, 5822, 586F, 5889, 59FD,
   4000 block — from **both banks in the same round**, plus ProTool
   values in the same minute. Conflicting candidates are captured
   together, never sequentially minutes apart (values move).
4. **State B** (raised rpm parked, ~2,500 rpm, 20 s, no load):
   repeat. Boost/rail/AFR barely move parked — that proves idle
   scaling only; load quantities stay UNVERIFIED until a
   passenger-logged road/dyno capture. No public-road full-load
   testing for a gauge.
5. **DA2E Park check** in the same session: read EGS `22 DA2E` in P,
   R, N, D (foot on brake, parked), record the full raw reply +
   length per position, **engine running and again engine
   off/ignition on**. Upstream candidates conflict and none is
   F90-proven (Phase 7 re-check): CalgonDD `mstrobe_worker.c:206-214`
   accepts only reply[3]=0, reply[4]=6, exact 5-byte reply;
   OwlDrive `xdrive_g30.c:55-66` accepts reply[4]=6 (engine off) /
   1 (running), or reply[4]=0 only with second witness DME
   `22 5542`=0x04 (its dev car P=00 00, R=01 01, N=02 02,
   D=03 03; 5542 P=04/R=02/N=01/D=05). Capture DME `22 5542`
   in P/R/N/D in both states too (record which bank answers).
   `00 00` alone is never Park (empty-answer trap). Speed witness
   `01 0D`=0 recorded alongside; speed-reading-lost = gate stop
   (iDriveDeck `ca24fbb`). This unblocks MStrobe gate
   verification only after review against both candidates;
   until then the gate fails closed on Park-unknown
   (`f90logic.VehicleGate`).
6. Send capture sheet + screenshots back. Raw fixtures become
   host-test data; no scaling ships on a single-state match.

Per capture record: timestamp, bank (`0x12`/`0x13`), DID, raw hex,
reply length, decoded value per candidate scaling, ProTool reference
value + channel name as seen, engine state (coolant/oil temp, rpm,
load), voltage + source. No VIN in the sheet (masked/local only).
Single requests only — no grouped reads in the capture session
(OwlDrive v2.21 grouped `22` ≤7 DIDs complicates per-DID reply
lengths, esp. 4300; grouped-read policy is a later design decision
with refusal fallback to single requests, first round and after
any refusal). Sentinel/empty replies are recorded raw and rendered
`--`, never as a plausible value (OwlDrive v2.10–2.15 −40 °C
gearbox lesson). Freshness, if live values are later polled, counts
diagnostic-reply wait against sample age (iDriveDeck v0.7.20
`ce31e12` WarmDeck rule) — a slow reply must not look fresh.

## 5. Scaling verification criteria (pre-registered)

Accept a scaling only if the decoded value tracks the reference
within tolerance at **every** captured state on **both** banks:

| Quantity | Tolerance (QA §4.2) |
|---|---|
| Boost | ±5 kPa |
| Oil pressure | ±0.2 bar |
| Temperatures | ±3 °C |
| AFR | ±0.03 lambda |
| Rail pressure | ±5 bar |
| Timing | ±1° |
| Torque | ±20 Nm, and bank-vs-total resolved (`0x12` vs `0x13` vs ProTool total if shown) |

Conflict rules (QA §4.1): the candidate that tracks at every state
wins; the loser leaves the F90 table, never kept as silent fallback.
If two track (e.g. actual vs target), label actual/target only if
they diverge under load in the expected direction, else keep one and
park the other UNVERIFIED. Plausible-but-static = rejected (frozen ≠
correct). Fallback DIDs (4402, 4436) never silently substitute for a
primary. 4300: reply length is part of the verdict. 586F: cold-start
low pressure is the sign test — decoded must stay ≥0 and rise with
rpm. 4000 block: layout anchor must hold (battery sane, rpm matches
OBD `01 0C`) or the whole block is rejected, not cherry-picked.

Bank-balance thresholds come from the same baseline logs: delta
distribution at idle/cruise/load per bank pair, then a the maintainer-approved
warn on/off pair with hysteresis (off < on) and debounce, replacing
the `f90logic` test placeholders. Until then delta is information
only, alert disabled.

## 6. What stays UNVERIFIED after one parked session

Load-state boost/rail/AFR/torque scalings; every DID ProTool has no
channel for; misfire per-bank DID identity; 5717 bank-vs-total if
ProTool shows no total; DA2E encoding if any position was not
captured. Each is labelled UNVERIFIED in the table, not rounded up
to proven.
