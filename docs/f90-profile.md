# F90 profile — the maintainer's ID6 suite (Team C)

Status: profile/spec only. Nothing here authorises a car install, a write to
the car, or contacting any author. No BMW proprietary data is bundled by this
profile and no VIN is recorded in it.

Evidence base (local only, read 2026-12-13):

- `~/workspace/f90-nbt-ecu-reader/f90_pre_lci_ecus.json` + `README.md`
  (36-ECU registry/spec, ProTool scan 2026-12-12).
- `~/workspace/research_notes/nbt-id6-github-survey-20261213/report.md`.
- `~/workspace/mlights/protocol-spec.md` + `README.md` (car tests to v0.2.3).
- `~/workspace/mradar/README.md` (ISTA capture + car-tested fault read/clear).
- `~/workspace/bmw-coding/research/` skimmed: `car-test-20261213-analysis.md`,
  `rnd/04-live-data-service.md`, `rnd/05-fault-codes.md`, app-scaffold README.
- `~/workspace/id6-f90-suite/repos/` — **empty except an empty
  `Custom-ID6-Apps/.git`**. No clone source was available to verify DID maps,
  collector internals, or layout code. Anything that would need clone evidence
  is flagged **UNVERIFIED-CLONE** below rather than asserted.

Confidence labels used throughout:

- **PROVEN-F90** — observed/car-tested on this exact car.
- **PROFILE-MATCHED** — this firmware/resolution is in the project's supported
  list, but the feature was not car-tested on an F90.
- **OTHER-CAR** — proven only on another car/platform (named).
- **CANDIDATE** — open-source lead, scaling/addressing unvalidated here.
- **UNPROVEN** — no legitimate evidence found; do not ship as fact.

---

## 1. Pinned car

| Item | Pinned value |
|---|---|
| Car | 2019 BMW M5 F90, pre-LCI |
| Platform | G30 / S15A (G30/G11 family). **Not** S18A, not F-series, not LCI/MGU |
| Head unit | HU_NBT2, iDrive 6 (ID6), diagnostic address `0x63` |
| Firmware train | `NBTevo_W20204I` — do not update the train as part of this suite |
| Display | 1440x540, touch fitted |
| Engine | S63, twin DME: `DME8FF_R 0x12` (right), `DME8FF_L 0x13` (left) |
| Body/gateway/cluster | BDC_G11 `0x40`, ZGW_01 `0x10`, KOMB_G11 `0x60` |
| Headlights | FLM01_L `0x43`, FLM01_R `0x44` (not FLM02) |
| ECU count | 36 in registry (17 flagged primary/quick-scan) |
| Already on car | CalgonDD Custom ID6 Apps; Sq00ky NBT-AAD v1.9.131 via NBTApps with kombi-player; iDriveDeck proven on this car (see §8) |

### 1.1 Known faults — design around them, do not paper over them

1. **BMW nav does not show on the cluster.**
2. **Service data and Check Control are missing in the head unit** — the HU
   behaves as if it is not hearing from the car's modules.
3. **Unknown CAN-filter box in series on the HU CAN pins 9/11** (quadlock).
   Identity/purpose unverified; assumed able to disturb the HU's CAN link.
   It is not documented on GitHub (survey §C, hardware).
4. **kombi-player DisplaySink timeout** — NBT-AAD v1.9.131 receives/decodes
   Google Maps frames but delivery to the Kombi display sink times out
   (errno 260 class fault); zero frames delivered. This is a real fault on
   this G30-based car, not expected behaviour, and the G30 cluster-map
   profile is the correct setting.

Consequences for the suite:

- Nothing in the survey repairs nav-on-cluster or missing Check Control.
  The suite must not claim to fix them; at most it can gather read-only
  evidence (§6 gate).
- Any feature that sends to the cluster/HUD (map, arrows, gauges, media
  card) is **blocked on this car until the §6 cluster gate passes**, even if
  the same feature works on other G30s.
- Any on-HU diagnostic feature is **blocked until the §6 gateway gate
  passes**, because the HU-to-car path is exactly what is in doubt.
- External (OBD/ENET, phone/PC) diagnostics already work on this car
  (MLights/MRadar/MCoding, §8) — that proves the car side answers; it does
  **not** prove the HU can reach the same ECUs.

### 1.2 Profile assertion (fail closed)

Before enabling any F90-specific behaviour, the suite must assert, read-only:

- HU firmware reports `NBTevo_W20204I` (exact string) and display is
  1440x540. A different train (e.g. V20153I, X/Y trains) or 1280x480 must
  drop to a generic, read-only, clearly-labelled mode — several projects
  hash-gate or self-disable per train, and W20204I behaviour cannot be
  inferred from V/Y-train testing.
- HU answers as `0x63`; BDC at `0x40` identifies as BDC_G11 family
  (MLights tell: description index `22 F1 50` = `0F 20 50`, `22 F1 97`
  refused NRC 0x31, `22 E3 B9` silent — external-proven, reuse as checks).
- FLM probe `22 D7 A7` at `0x43`/`0x44` is silent/short (FLM01). A long
  positive reply means FLM02 — lighting code must not run the FLM01 routine.
- Twin DME both present (`0x12` and `0x13`). One DME answering is a fault
  state to report, never a reason to present a single-DME profile.
- Identity checks must not store or log a full VIN. Compare locally if
  needed, display/log masked only, never bundle it.

If assertion fails: no writes, no actuation, no scan presented as
"F90 full scan"; show which check failed.

---

## 2. W20204I + 1440x540 layout rules, controller-first

Facts: 1440x540 (aspect 2.67:1), touch fitted, W20204I. iDriveDeck
full-screen layouts including 1440x540 are tested and W20204I is an approved
submission (survey §A); CalgonDD's recent 1440x540 AirPlay/layout fixes are
PC-tested, with a manual MENU>CarPlay fix expected after AirPlay because
W20204I is not in its auto-fix list. CalgonDD Game Room is tested only at
1280x480/V20153I — 1440x540/W20204I untested. Layout code in clones:
**UNVERIFIED-CLONE** (repos empty).

Suite layout rules (design rules for this suite, to be verified on the car
or a faithful 1440x540 emulator before install — not claimed OEM values):

1. **Design at native 1440x540. Never scale a 1280x480 layout up** and
   assume it fits; re-flow lists/gauges for the wider, shorter canvas.
2. **Controller-first, touch-optional.** Every action reachable by rotary
   scroll + push, BACK always cancels/returns. Touch may mirror the same
   targets but nothing may be touch-only, hover-only, long-press-only, or
   drag-only (no sliders that only work by touch; rotary adjusts values).
3. **One visible focus** at all times, high-contrast, not colour-alone
   (outline/weight change too). Focus order follows visual order; lists
   wrap or stop predictably — pick one and keep it suite-wide.
4. **Short canvas discipline (540 px tall):** keep a fixed header/status
   strip and at most one primary list/gauge area; no vertical scrolling
   inside a page that also scrolls by rotary at page level. Long ECU/DTC
   lists scroll as a single list with position indicator (e.g. "12/36").
5. **Type sized for a glance:** primary values/labels large; secondary
   detail (raw hex, status bytes) smaller but still legible parked.
   Raw-code screens are parked-use; driving screens show few, big values.
6. **Status is text, not just colour:** OK / n faults / no answer / busy /
   refused must read as words (colour-blind safe, screenshot-safe).
7. **Step aside for the car:** reverse camera/PDC, incoming call, BMW nav
   guidance and Check Control (when restored) pre-empt suite screens;
   the suite resumes state afterwards instead of fighting for the display.
   (Same stepping-aside pattern the existing collectors use.)
8. **One accent/theme owner:** CalgonDD MTools accent/car picture **or**
   iDriveDeck iDrive Appearance, never both (survey ranked item 1).
   The merged suite must pick one and disable the other path.
9. **No cluster/HUD layout work is "done" on this car** until §6 cluster
   gate passes; emulator/PC rendering at 1440x540 does not prove the
   Kombi path.
10. **W20204I quirks are first-class:** any hash-gated patch, menu fix or
    auto-fix list must name W20204I explicitly or be treated as absent.
    "ID6 supported" without the train is not support for this car.

---

## 3. Twin-DME handling and S63 live data

### 3.1 Never merge 0x12 / 0x13

- `0x12` DME8FF_R and `0x13` DME8FF_L are separate ECUs with separate
  fault memories, ident and live values. Scan, list, count and detail
  them separately everywhere: "DME right 0x12 — 1 fault", "DME left
  0x13 — 0 faults". Never a merged "Engine — 1 fault".
- This is not theoretical: this car has already shown bank-split codes
  (e.g. `138104` on 0x12 vs `138A04` on 0x13, same status; MRadar/MCoding
  logs). Merging would hide exactly the bank information diagnosis needs.
- Bank-specific live channels (boost, temps, trims, flap state if
  per-bank) must be labelled R/L when both are shown. Vehicle-level
  channels (RPM, speed) may be shown once, but the source DME must be
  named in debug/log, and a disagreement between banks is a finding,
  not something to average away.
- If only one DME answers: show the other as "no answer", keep scanning
  the rest, and flag the result incomplete. Do not fall back to
  single-DME (B58/N55-style) assumptions — that is the OwlDrive S63 gap:
  it recognises the ECUs and reads the second DME (cyl 5–8) from BMW
  files, but no V8 car has run it (survey §A).
- Clear/write paths (out of v1 anyway) would need per-DME confirmation;
  there is no "clear engine" bulk action in this profile.

### 3.2 Live data: proven vs unproven

Address + SGBD name gives presence/DTC/ident only. A live value needs a
per-ECU DID/PID **and** a validated decode. Current evidence:

**PROVEN-F90**

| Channel | Source | Evidence |
|---|---|---|
| Battery/terminal-30 voltage | BDC `0x40`, `22 DA D6`, u16/10 V, range-gate 8–17 V | MLights car-tested; independently documented open (svietlik) |
| Mode 01 PID *availability* | DME (bank attribution not recorded) | MCoding car test: 56 Mode 01 PIDs answered on this car |
| Boost/shift/engine-fault *features* | iDriveDeck BoostDeck/ShiftDeck/Engine Fault Codes | Proven on this exact car, W20204I (feature-level; DID/scaling internals UNVERIFIED-CLONE) |
| Ident reads | `22 F1 90/F1 50/F1 01` class reads via ENET | MLights/MCoding car-tested externally; on-HU path still gated (§6) |

**Implemented from the proven PID set, values not individually validated**
(MLights `DashData.kt`, SAE J1979 scalings): fast PIDs `0C` RPM, `0D`
speed, `0B` MAP, `11` throttle; slow `33` baro, `05` coolant, `5C` oil
temp, `0F` intake temp, `04` load, `0E` timing, `24` lambda, `42`
module voltage, `2F` fuel level; boost derived MAP − baro. Each must be
checked against cluster/iDrive/ISTA at two states (cold/warm, idle/load)
before the suite presents it as verified, and probed on **both** `0x12`
and `0x13` to settle bank attribution.

**CANDIDATE — do not ship as verified** (OBDb-derived leads via
`rnd/04-live-data-service.md`; scalings conflict by model year, and
2019 F90 sits in an ambiguous band for several):

- Boost actual `4205` block u16/128 kPa; boost setpoint `4AB0` u16/256.
- Coolant BMW DID in `4205` block (two conflicting scalings).
- Oil temp `4506` (u8 / u16/10−273.15 / raw, year-dependent), alt
  `4402`/`4408`/`57C3`; oil level `4402` raw; oil pressure `586F`
  u16/1000 bar (3-Series set, 5-Series unconfirmed).
- ATF temp `58BA` u8−55 (answering ECU unconfirmed: EGS `0x18` vs DME);
  `DA25` at `0x18`; baro `400B` u16/256.
- Door/lock DIDs `DCDD`/`DEF1` at a `0x56` address that does **not**
  match this car's BDC `0x40` — address mismatch, probe only.

**UNPROVEN / needs-capture** (no legitimate open DID found): CBS/service
remaining, steering angle, wheel speeds, exhaust-flap state, ASD state,
gear/M-drive state, transfer-case/diff temps and torque split, rail
pressure, lambda trims, RDC pressures, odometer, IHKA states, battery
SoC/SoH. Each needs a capture on this car (ISTA/ProTool wire capture,
MRadar method) or stays out. Do not copy scalings from F30/N57
(nbtevo-diag: transport transfers, scalings do not) or from B58 G30
(OwlDrive) and present them as S63 values.

Polling rule: one scheduler, shared budget, tiered rates (fast
RPM/MAP/speed/throttle, slow temps/voltage), stale values greyed with
age, never frozen as if live; out-of-range shows raw + "unverified
scaling", never silently clamped.

---

## 4. 36-ECU full-scan integration (read-only v1)

Source spec: `~/workspace/f90-nbt-ecu-reader/README.md`. This section
integrates it with the later car evidence (MRadar/MCoding), which
corrects one registry error and proves the external fault read.

### 4.1 Registry (with one correction)

36 ECUs, 17 primary. **Correction: KAFASG11 is `0x5D`, not `0x50`.**
The upstream reader registry JSON (`f90_pre_lci_ecus.json` in
`~/workspace/f90-nbt-ecu-reader/`) still says `0x50` — this repo's
`docs/f90-ecu-registry.json` already says `0x5D`
(`corrected_from: 0x50`). MCoding evidence (fault broadcast
replies incl. `0x5D`, none from `0x50`; ident at `0x50` timed out;
later 36/36 scan with KAFAS exact-matched at `0x5D`) proves `0x5D`.
The suite registry must override to `0x5D` and flag the upstream JSON
for fixing. This is also the canonical timeout lesson (§4.4): a
"no answer" can mean *wrong address in our table*, not a dead ECU.

| Addr | ECU | SGBD | Primary |
|---|---|---|---|
| 0x12 | Engine DME right | DME8FF_R | yes |
| 0x13 | Engine DME left | DME8FF_L | yes |
| 0x18 | Transmission (EGS) | GSZFB1 | yes |
| 0x19 | Transfer case | LMV_G11 | yes |
| 0x0F | Rear differential | GSD_F90 | yes |
| 0x5E | Gear selector | GWS_G11B | no |
| 0x29 | Stability control (DSC) | DSC_G11 | yes |
| 0x30 | Electric steering (EPS) | EPS_G11 | yes |
| 0x76 | Virtual dynamics (VDP) | VDP_G11 | yes |
| 0x10 | Central gateway (ZGW) | ZGW_01 | yes |
| 0x40 | Body domain controller (BDC) | BDC_G11 | yes |
| 0x01 | Airbag (ACSM) | ACSM5 | yes |
| 0x60 | Instrument cluster (KOMBI) | KOMB_G11 | yes |
| 0x63 | Head unit NBT EVO (HU_NBT2) | NBTEVO | yes |
| 0x61 | Telematics / emergency caller (ATM) | ATM | yes |
| 0x67 | iDrive controller | ZBE6 | no |
| 0x37 | Amplifier | AMPTHB10 | no |
| 0x3F | Active Sound Design | ASD_10 | no |
| 0x5D | KAFAS camera (**corrected from 0x50**) | KAFASG11 | yes |
| 0x22 | Driver assistance (SAS) | SAS_G11 | yes |
| 0x21 | Active cruise radar (FRR) | FRR_G11 | yes |
| 0x06 | Surround camera (ICAM) | ICAM2 | no |
| 0x20 | Radar front right | SRR01_VR | no |
| 0x28 | Radar front left | SRR01_VL | no |
| 0x08 | Radar rear right | SRR01_HR | no |
| 0x2A | Radar rear left | SRR01_HL | no |
| 0x2C | Ultrasonic / PDC (USS) | USS_G11 | no |
| 0x43 | Light electronics left | FLM01_L | no |
| 0x44 | Light electronics right | FLM01_R | no |
| 0x78 | Climate control (IHKA) | IHKA_G11 | no |
| 0x6D | Seat driver | FAS_G11 | no |
| 0x6E | Seat passenger | BFS_G11 | no |
| 0x53 | Seat pneumatic front left | SPNM_VL | no |
| 0x59 | Seat pneumatic front right | SPNM_VR | no |
| 0x56 | Sunroof (FZD) | FZD_G11 | no |
| 0x0D | Tailgate / trunk (HKFM) | HKFM_G11 | no |

Groups: powertrain 6, chassis 3, body 5, infotainment 6,
driver_assist 9, comfort 7. ZGW `0x10` and GWS `0x5E` have no coding
CAFD (MCoding SVK evidence) — irrelevant to a read-only scan, but the
suite must not report them as "missing coding data" errors.

### 4.2 Transport from the head unit

- One HSFZ socket (TCP 6801) to the gateway, UDS target byte = ECU
  address, tester `0xF4`. The gateway endpoint on the HU's internal
  network must be discovered/pinned the way existing collectors do it
  (gateway-ip pattern) and **verified on this F90** — never assume a
  Supra/F-series address. Exact internal endpoint: UNVERIFIED-CLONE.
- Take the same gateway lock/lease as the other collectors. If
  MBoost/MCodes/NBT-AAD diagnostics hold it, show "gateway busy" and
  wait; never fight another collector (gateway 6801 lease contention
  causes mutual timeouts — survey §C). One diagnostic client at a time,
  including external ENET tools: no phone/PC scan during an HU scan.
- MOST diagnostic tunnel is fallback only, and never while NBT-AAD is
  using MOST for audio.
- Sequential requests only, one ECU at a time (§4.4 timeouts).

### 4.3 Selective scan (required, not optional)

DreckSoft's selective-scan point on CalgonDD issue #34 is adopted:

- **Quick scan:** 17 primary ECUs.
- **Full scan:** all 36.
- **Group scan:** powertrain / chassis / body / infotainment /
  driver_assist / comfort.
- **Single ECU:** re-scan/detail one address (incl. each DME alone).
- **Faulty-only re-scan:** re-check ECUs that reported faults or did
  not answer, without re-running all 36.
- Progress with count ("23/36"), BACK cancels cleanly, partial results
  kept and labelled partial. Faulty ECUs sort first after completion;
  "no answer" ECUs listed separately from "OK", never merged into OK.

### 4.4 Read-only v1 services, DTC + ident, timeout handling

Per ECU, default session, no SecurityAccess (`0x27` never):

1. Presence: TesterPresent `3E 00` to that target.
2. Faults: `19 02 0C` as the default fault-memory read (ISTA-identical;
   functional-broadcast form `F4 DF 19 02 0C` is PROVEN-F90 externally —
   all 36 replied, repeatedly, via MRadar/MCoding). Per-ECU detail/debug
   may use `19 02 FF` (all statuses, labelled as such) — the reader spec's
   FF and MLights' AF are debug/detail masks, not the headline count.
   Response `59 02 <availMask> [<DTC 3B> <status 1B>]…`; show raw
   6-hex code + decoded status bits (present/pending/confirmed/warning).
   **No bundled BMW DTC texts** — descriptions only from user-imported
   or licence-clear open sources; raw code is the honest default.
3. Identification (detail page, cached): `22 F1 87` part number,
   `22 F1 8C` serial, `22 F1 01` SVK/software list, `22 F1 97` system
   name where supported. `22 F1 90` (VIN) only for local match, masked
   in UI/logs, never stored in a report.

Per-ECU sequential addressing is the v1 default from the HU (clean
attribution, clean timeout per ECU). Functional broadcast from the HU
is unproven and, if added later, must collect-until-quiet, dedupe by
source address, and reconcile against the registry (unknown source =
finding, e.g. the `0x5D` lesson; missing source = per-ECU retry).

Timeout handling (copy the MLights-proven discipline):

- Short per-ECU timeout, **retry once** with a longer budget, then mark
  "did not answer this scan" and move on. A sleeping/slow ECU must not
  hang the scan. Suggested starting budgets from external evidence:
  ~700 ms first try, ~2000 ms retry for ident/DTC class reads; tune
  from HU logs, do not present as OEM timings.
- NRC `0x78` (response pending): extend the wait (P2* class, seconds),
  repeatedly, without counting it as failure.
- Late-reply guard: a reply arriving after final timeout is logged and
  dropped; the next request to that ECU waits/settles so responses
  cannot go off-by-one (MLights field fix).
- "No answer" ≠ absent ≠ faulty. Causes seen on this car: wrong
  registry address (KAFAS `0x50`→`0x5D`), gateway lease contention,
  sleep state, session loss. UI wording: "did not answer — retry",
  never "ECU missing/dead". Never permanently blacklist an ECU from
  one scan.
- Log raw request/response per ECU into the diagnostics pull so a
  failed ECU can be debugged without the car (VIN masked).

Explicitly out of v1: clear codes (`14 FF FF FF`) — externally proven
on this car via MRadar, but the suite ships read-first; any later clear
is per-ECU, parked, ignition on, engine off, explicit confirm, fresh
read in the same session, screenshot/record first. No writes at all in
v1: no `2E`, no routines `31`, no reset `11`, no programming session
`10 02`, no coding, no FSC, no SecurityAccess.

---

## 5. FLM01 / BDC lighting corrections (from MLights)

External ENET control is PROVEN-F90 (MLights car tests); **on-HU
lighting control is untested** and is actuation, so it is not v1
read-only scope. Any suite lighting page inherits every correction
below — these override generic F-series/Boring-Lights assumptions,
which treat this BDC_G11 car as a permanent "trial" car and exclude
FLM01 lamps from shows.

### 5.1 FLM01 headlights `0x43`/`0x44`

- Channel routine: extended session `10 03` per side, then
  `31 01 30 00` + 12 × (`32 <PWM 0–100>`) sets all 12 channels at
  once (28-byte frame); stop `31 02 30 00`. Keep full 12-byte state
  per side, send the whole frame every change. Wrong channel count
  draws NRC `0x13`; start at 12 on this car.
- **Channel→lamp map CAR-PROVEN on the maintainer's F90** (the maintainer remapped
  parked 2026-12-14 07:30 CST; symmetric both sides `0x43`/`0x44`;
  CHn = nth `32 <PWM>` pair in the frame). Tier: the channel map
  only — not the whole MStrobe app, not on-HU execution.

  | Element | Channels |
  |---|---|
  | DRL / ring | CH1 + CH10 |
  | Low beam | CH2 + CH3 + CH9 |
  | High beam | CH5 + CH7 |
  | Cornering | CH6 |
  | Side marker | CH4 |
  | Nothing | CH8 + CH11 + CH12 |
  | Front indicator | **no FLM01 channel exists** |

  Front indicator therefore remains the mirror-repeater/BDC
  held-output route (§5.3), which is why Boring Lights and
  CalgonDD MStrobe fall back to mirror repeaters on this car.
  MStrobe still never switches dipped/low beam on
  (`lamp_allowed`): low channels are forced 0 in every composed
  frame, map notwithstanding. Occasional FLM timeout when
  toggling fast (observed 2026-12-14): MDeck paces FLM frame
  toggles to ≥250 ms per side, coalesces identical frames, and
  on timeout emits routine-stop hand-back plus a cooldown
  (1 s, backoff ×2/×3/×4 on consecutive timeouts); hand-back/
  stop itself is never paced. Pacing/cooldown values are host
  bounds, not car facts.
- **FLM02 path refused:** timed distribution DID `2E D6 DC …`
  (incl. fn `0x49` indicator "Blinken") is the FLM02 job and is
  refused on this FLM01 car. Do not send D6DC; probe `22 D7 A7`
  silence confirms FLM01 (§1.2).
- Routine can refuse `7F 31 22` (conditions not correct) depending on
  car state (observed evening test: engine running, light switch OFF,
  parked; midday accepted). Suspect variables: switch position,
  engine vs ignition-only, normal light function active, ordering,
  routine already active. The suite must report refusal honestly —
  never show ON when the routine was refused — and must not attempt
  to defeat a moving/conditions lockout.
- While the FLM routine holds a headlight, BDC beam/DRL functions may
  be masked, and vice versa: stop one before driving the other.
- Keepalive `3E 80` per open module every ~1.5 s; session loss
  (NRC `0x7E`/`0x7F`) → re-open `10 03`, retry once. Routine timeout/
  refresh need is unverified; re-send state at ≤1 s during a show is
  insurance to verify for flicker/DTCs, not established fact.

### 5.2 BDC `0x40` timed functions — `2E D5 42 00 <fn> <ticks BE>`

Ticks are 10 ms units; self-ending at expiry; end early by resending
with ticks=1 (`…00 00` does not end a running function). Proven/
relevant functions: `0x01` position, `0x03` low beams (both),
`0x04` DRL (both), `0x05` high beams (both), `0x09`/`0x0A` cornering
L/R, `0x0C` brake (+`0x0D` brake extension right after, same ticks),
`0x0E` rear fog, `0x0F` reverse, `0x12` hazards (renew in ~1600 ms
windows), `0x13` interior, `0x14` ambient (on/off only — no colour/
zone/brightness actuator path; colour is persistent coding, out of
scope), `0x19` door-handle/surround (may light nothing on G30 —
unverified here). Front fogs `0x08` are **not fitted** on this F90.
Front indicators are **not** a timed function (`0x06`/`0x07` → NRC
`0x31`). BDC_G05-only functions (`0x1D`/`0x1E` welcome/goodbye) must
never be sent. Status readback: `22 D5 42`.

Namespace trap: timed-function `0x10`/`0x11` = parking light L/R
(car chimes), while held-output `0x10`/`0x11` = mirror/side-repeater
L/R (§5.3). Code and UI must never confuse the two tables.

### 5.3 BDC held outputs — `2F 45 01 03 <output> <value>`

Held until hand-back or ~15 s IO timeout; track every output written
(incl. held-off) for hand-back. Corrections for this FLM01 car:

- **Front indicators `0x0D`/`0x0E` are virtual:** accepted, nothing
  lights, and there is **no front-indicator channel on FLM01**
  (car-proven map §5.1). Front indicator L/R is the
  mirror/repeater output `0x10`/`0x11` only, which **does work**
  (steady on/off in manual control).
- **Individual low/high beam via BDC outputs `0x01`/`0x02`/`0x07`/`0x08`
  is accepted-but-invisible** — beams live in FLM01. Per-side beam =
  FLM side only; adding BDC timed fn `0x03`/`0x05` lights **both**
  sides (the v0.2.0 both-headlights bug). Both-sides beam is the
  explicit BDC function button only.
- Rear indicators `0x20`/`0x21` work as held outputs; rear lamps are
  BDC-driven on this car (no REM `0x72` — gateway error `0x0043`
  unknown-destination for absent modules must be remembered, not
  retried). Tail/brake/reverse/rear-fog/plate/third-brake outputs
  follow the MLights table; per-output *visible* vs accepted-but-
  invisible must be verified per output (rings `0x30`/`0x31`, side
  `0x05`/`0x06`, extras `0x32`–`0x35` especially).
- Value byte is percent 0–100 (`0x64` = full) in the proven dimming
  form; normal shows used `0x01` and lit fully, so whether `0x01`
  is 1% or boolean-on is car-dependent. Suite sends `100` for
  full-on; per-output linearity is unverified.
- Indicators in manual control are **steady on/off** (the maintainer's explicit
  preference); blinking belongs to hazards function and show patterns
  only. Prior FLM levels are restored when an indicator turns off.

### 5.4 Hand-back (return control to ECU)

- Bulk form `2F 45 01 00 FE` is **refused** (`7F 2F 13`) on this
  BDC_G11. Per-output hand-back is the path; on this car the
  trailing-00 form `2F 45 01 00 <output> 00` is sent **first**
  (short form always drew NRC `0x13` in MLights car test).
- Hand back every held output individually (lit first), indicator
  outputs promptly so the car's own lamp control owns them again.
  Busy NRCs (`0x21`/`0x22`) retry bounded; hard refusals fall through
  forms; if all fail, switch outputs off and log — car reclaims at
  IO timeout.
- STOP always: end timed functions (ticks=1) → hand back outputs →
  stop FLM routines (`31 02 30 00`) → `10 01` sessions. `10 01`
  alone does not release held outputs on this car. Backgrounding/
  disconnect also stops and hands back; never auto-resume a show on
  reconnect. MLights car tests verified STOP leaves zero held outputs.
- Door-handle pins: `22 D5 DE` maps interior pins (byte `0x18` =
  handle output `0x27+i`); per-door split unknown, 500 ms minimum
  dwell per state (fast cycling stored short-circuit DTCs on FEM;
  apply here too). Interior steps <250 ms were stripped by the
  original — keep a dwell floor until proven clean on this car.

---

## 6. Gateway-reachability gate — MUST pass before car install

Purpose: prove, read-only, that the **head unit itself** can reach
ZGW `0x10` and through it KOMBI `0x60`, BDC `0x40` and both DMEs
`0x12`/`0x13`, despite the nav/service fault and the CAN box. External
OBD success does not substitute. No suite build is installed on the
car for general use until this gate passes; the gate probe itself is a
minimal, read-only, removable test (existing collector diagnostics /
Pull-diagnostics style), one variable at a time, nothing else changed
in the same session.

### 6.1 Preconditions

- Parked, ignition fully on (diagnostic mode alone leaves the cluster
  blank and invalidates cluster observations), battery support/charger
  fitted, voltage recorded (BDC `22 DA D6`; expect ≥12.4 V engine-off
  or charging voltage engine-on — record actual, do not proceed on a
  sagging battery).
- No other diagnostic client connected (no ENET phone/PC tool, no
  second collector); NBT-AAD state recorded (running/stopped) and held
  constant across runs.
- Baseline first, same session, external read-only scan (MRadar/
  MCoding class): 36-ECU fault read + ident of `0x10/0x60/0x40/0x12/
  0x13`, saved with timestamps. This is the comparison truth.
- Record symptom state before touching anything: BMW nav guidance
  active yes/no, cluster nav display yes/no, service/Check Control
  present in HU yes/no, kombi-player log state, tamper dot present
  yes/no, odometer reading photographed.
- **Mileage-sync warning:** do not unplug, bypass or disturb the CAN
  box, HU, cluster or gateway wiring as part of this gate. Before any
  future unplugging, first read and record the mileage stored in each
  module that stores it (gateway/cluster/others via ISTA/ProTool),
  plus DTCs and tamper-dot state, with photos. Unplugging can let
  stored mileages sync and light the tamper dot; that damage is done
  by the unplug, not by the test afterwards. If mileages cannot be
  read first, nothing gets unplugged.

### 6.2 Probe sequence (read-only only)

From the HU collector, in order, sequential, §4.4 timeout/retry rules:

1. Resolve/pin the internal gateway HSFZ endpoint; connect TCP 6801;
   answer alive-checks. Log endpoint and connect result.
2. ZGW `0x10`: `3E 00`, `22 F1 97` or `22 F1 01`, `19 02 0C`.
3. KOMBI `0x60`: same three reads.
4. BDC `0x40`: same three reads (+ `22 DA D6` voltage).
5. DME right `0x12`: same three reads.
6. DME left `0x13`: same three reads.
7. HU self `0x63`: same three reads (control — proves collector/HU
   local path independent of the car bus).
8. Repeat steps 2–7 for **3 runs**: run A as-is, run B after HU
   reboot/ignition cycle, run C after a full sleep/wake cycle.
   Keep NBT-AAD state and all other variables constant; log raw
   TX/RX, NRCs, gateway control-word errors, and per-ECU latency.

No `2E`/`31`/`11`/`14`/`27`, no session escalation beyond what a read
demands, no clear, no coding during the gate.

### 6.3 Pass / fail criteria (exact)

**PASS-SCAN** (read-only scan/gauge features may proceed to install
testing) requires **all** of:

- Gateway connects in all 3 runs; no unresolved gateway-busy/lease
  failure; no gateway error `0x0043` (unknown destination) or
  `0x0045` (not ready) for any gate target.
- Each of `0x10`, `0x60`, `0x40`, `0x12`, `0x13` answers all three
  reads positively (or with a documented, repeatable NRC on an ident
  DID only — `3E 00` and `19 02 0C` must be positive) in **3/3 runs**,
  within the retry budget (first try or one longer retry; `0x78`
  extensions allowed and logged).
- DTC sets from the HU match the external baseline per ECU, allowing
  only status-bit movement explainable by car state (present↔stored);
  no ECU visible externally is missing from the HU view, and no
  phantom ECU appears.
- Ident (part/SVK/name) per ECU is consistent across runs and with
  the baseline; DME R/L are distinct and correctly sided.
- No new communication DTCs appear in the post-gate external re-read
  that were not in the baseline, and symptom state (§6.1) is
  unchanged or improved — the probe must not make the car worse.

**PASS-CLUSTER** (cluster/HUD-sending features may proceed) requires
PASS-SCAN **plus all** of, observed with ignition fully on:

- BMW nav guidance displays on the cluster during an active route.
- Service data and Check Control are present in the HU.
- kombi-player (or suite equivalent) delivers frames to the Kombi
  display sink with no DisplaySink timeout over a full test drive/
  route, frames-delivered counter advancing.

**FAIL** is any of: a gate target timing out after retry in any run;
only ZGW answering; intermittent answers across runs; HU DTC view
missing an externally-visible ECU; new comm DTCs after the probe;
gateway lease cannot be obtained cleanly. A FAIL means: no car
install, keep the suite PC/emulator-only, and use the interpretation
matrix — do not "install and see".

Note the deliberate split: PASS-SCAN without PASS-CLUSTER is a
plausible outcome (diagnostic path healthy, display/HMI path still
faulty). That authorises read-only scan work only; cluster features
stay blocked and the nav/service fault remains an open hardware/
coding investigation, not a suite feature.

### 6.4 Interpretation matrix (evidence, not verdicts)

| External (OBD) | HU probe | Nav/service | Reading |
|---|---|---|---|
| 36/36 OK | Gate targets fail/timeout | Missing | HU-to-car path suspect: CAN box in series on HU CAN, HU internal routing/endpoint, lease contention. Fix path before any HU app work. |
| 36/36 OK | PASS-SCAN | Still missing | Diagnostic plane healthy; fault is in HMI/coding/display path (APIX/Kombi display, coding, profile), not ECU reachability. Scan may proceed; cluster work may not. |
| 36/36 OK | PASS-SCAN | Restored | Re-run full gate to confirm repeatability before crediting any change; one good run is not a fix. |
| External also missing ECUs | Any | Any | Car-side fault beyond the HU; stop suite work, diagnose car first with ISTA/ProTool. |
| HU self `0x63` fails | — | — | Collector/install problem, not a car-bus finding; fix the probe before drawing conclusions. |

Any ECU ProTool/external sees but the HU misses is a routing/gateway
clue — log it per ECU; that diff is the diagnostic product of the gate.

---

## 7. Safety gates (suite-wide)

- **G0 Profile:** §1.2 assertion passes; otherwise generic read-only.
- **G1 Gateway:** §6 PASS-SCAN before car install of scan/gauge
  features; PASS-CLUSTER before any cluster/HUD sending.
- **G2 Read-only v1:** presence/DTC/ident/validated live reads only.
  No clear, write, routine, reset, coding, FSC, firmware, SecurityAccess.
  Actuation (lighting, flaps, xDrive, exhaust) is a later, separately
  gated phase — parked, explicit confirm, hand-back/STOP discipline
  (§5.4), never while moving, refusal reported honestly.
- **G3 One collector:** gateway lease respected; suite steps aside for
  reverse/PDC/calls/nav; no MOST diagnostics while NBT-AAD audio uses
  MOST; no parallel external tester during HU scans.
- **G4 Power/state:** full scan parked, ignition on, battery support;
  voltage checked before and during; abort cleanly on low voltage,
  sleep, or socket loss with partial results labelled partial.
- **G5 No duplicate platforms:** one Android Auto path (NBTApps
  NBT-AAD), one accent/theme owner, one app store/agent. Installing a
  second AA daemon/agent (NBTFoundry, AAIdrive, wired-AA) requires
  removing the first — a deliberate migration decision, not an add-on.
- **G6 Backup/rollback:** installer backup taken and uninstall path
  verified before confirming; verify existing CalgonDD/iDriveDeck
  menus survive any installer that manages menus.
- **G7 Privacy/proprietary:** no VIN in logs/reports/bundles (masked
  only); no BMW DTC texts, CAFD/PSdZData, SGBD/PRG data or workshop
  text bundled — user-import or licence-clear open data only, with
  licence honoured (e.g. OBDb CC-BY-SA needs a decision before use).
- **G8 Honest UI:** accepted ≠ lit, no-answer ≠ absent, candidate
  scaling ≠ verified, PC/emulator render ≠ car-proven. Every screen
  that can mislead carries its evidence state.

---

## 8. Per-app evidence table

| App / feature | F90-proven (this car) | F22/other-car only | Untested / blocked here |
|---|---|---|---|
| iDriveDeck BoostDeck, ShiftDeck, Engine Fault Codes (DME-only) | **Yes** — proven on this exact car, W20204I, 1440x540 layouts tested | — | Full-scan (not a feature; DME-only) |
| iDriveDeck WarmDeck, LaunchDeck, Road Jet, Appearance | Installed-suite context only; not individually recorded as tested | Suite broadly tested | Treat as untested until run; Appearance = accent-owner choice (§2.8) |
| iDriveDeck HUD Gauges | — | — | **Unavailable with NBT-AAD** even stopped; do not enable |
| iDriveDeck BEAMer, xDrive Control, wired AA | — | BEAMer Gxx-untested; xDrive experimental | Skip: untested/experimental/duplicate AA |
| CalgonDD MBoost/MShift/MHDLive/MTemps/MLaunch | Suite installed on car; per-app F90 test not recorded | Tested F22 M240i V20153I + F22 M235i N18092L; W20204I profile-matched | S63 values unproven; verify per §3.2 before trusting |
| CalgonDD MCodes | — (DME-only; issue #34 requests 36-ECU scan) | F22 only | All-ECU scan not implemented; S63 exhaust-flap untested |
| CalgonDD MService, MTools | MTools accent/car-picture path available | F22/PC; 1440x540 fixes PC-tested | MService vs missing service data: unproven, may show nothing until fault fixed |
| CalgonDD AirPlay | — | One car/iPhone; needs wireless CarPlay | Expect manual MENU>CarPlay fix on W20204I; parked use |
| CalgonDD MStrobe | — | F22 only; no Park/speed check in original | Actuation: §7 G2 later phase only, parked |
| CalgonDD BM3/MGFlasher/MHybrid | — | Untested on car (survey) | Skip; never alongside MHD/stock confusion |
| NBT-AAD v1.9.131 (NBTApps) + kombi-player | AA installed via NBTApps; kombi-player present, frames received/decoded | G30 cluster profile exists | **Cluster map delivery FAILING** (DisplaySink timeout, §1.1); v1.9.132 pre-release not in NBTApps, do not hand-install over managed copy |
| OwlDrive Health Owl (Primary/Full scan) | — | G30 B58, 1440x540 proven to v2.28 | **S63/F90 untested** (would be first V8); ask author / Health-only experiment only; no Tuning/xDrive/Exhaust writes |
| NBTFoundry Manager/SDK/nf-AA/nf-gauges | — | ID6 QNX generic; simulator 1440x540; nf-gauges F-series test build | Duplicate AA + install-time coding on a faulting car: watch only |
| CalgonDD Game Room | — | 1280x480, V20153I, non-touch, one car | 1440x540 touch W20204I untested; parked beta only if wanted |
| st1ng CarPlay Advanced / Klepic95 G-series / ftojke HUD | — | MINI/F30 MOST; G30 520d Y23236I; G30 Y21432J hash-gated | G-series Ethernet KOMBI unproven/conflicts with NBT-AAD; W20204I likely self-skips; blocked by §6 cluster gate regardless |
| FreZZZeR nbtevo-diag + evocode (PC) | Transport class proven externally on this car via MLights/MRadar/MCoding | F30 N57 tested; scalings do not transfer | PC read-only diagnostics OK now; no clear/coding/FSC/root/fw writes |
| MLights (phone, ENET) | **Yes** — BDC/FLM01 lighting, hand-back, STOP, voltage, 36-ECU probe | — | On-HU port untested; FLM channel map car-proven 2026-12-14 (§5.1, map tier only) |
| MRadar (phone, ENET) | **Yes** — functional fault read 36/36, clear, radar correction reset with BDC state precondition | — | Suite v1 still ships read-only (§4.4) |
| MCoding (phone, ENET) | **Yes** — 36/36 scan, KAFAS `0x5D`, 56 Mode 01 PIDs, ident/CAFD match | — | Coding writes remain gated/disabled; not an HU app |
| New suite MScan/full-scan page | — | OwlDrive/nbtevo-diag are prior art | Blocked until §6 PASS-SCAN; read-only v1 (§4) |

---

## 9. Open unknowns / next evidence to collect

1. Clone evidence missing: `repos/` empty — DID maps, collector lease
   details, internal gateway endpoint, layout code all UNVERIFIED-CLONE.
2. HU internal gateway endpoint + lease behaviour on this car (§6 probe).
3. CAN box identity/purpose; module stored mileages recorded before
   any unplug (§6.1). No GitHub documentation found for the box.
4. ~~FLM01 lamp map~~ DONE 2026-12-14 (§5.1, car-proven, symmetric, no indicator channel); per-output visible/invisible
   list; dimming linearity; routine-refusal conditions (§5).
5. Mode 01 bank attribution (`0x12` vs `0x13`) and per-PID two-state
   validation; every Tier-B BMW DID scaling (§3.2).
6. Upstream reader registry JSON KAFAS `0x50`→`0x5D` fix still
   owed upstream (§4.1; this repo's registry already `0x5D`).
7. Whether PASS-SCAN and PASS-CLUSTER diverge on this car (§6.3) —
   the single most informative next test.
8. DTC description source with a licence the suite can honour, or
   permanent raw-code display (§4.4).

*End of profile. Companion: `docs/f90-summary.txt`.*
