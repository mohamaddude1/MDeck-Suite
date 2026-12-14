# FLM01 channel-map test protocol — parked single-channel mapping

Status: **mapping DONE by the maintainer 2026-12-14 07:30 CST** (parked
remap, symmetric both sides `0x43`/`0x44`): DRL/ring CH1+CH10,
low beam CH2+CH3+CH9, high beam CH5+CH7, cornering CH6, side
marker CH4, CH8/CH11/CH12 nothing, **no front-indicator channel
on FLM01** (mirror-repeater/BDC route remains). CHn = nth frame
pair. Tier: channel map car-proven only, not the whole MStrobe
app or on-HU execution. Occasional FLM timeout toggling fast was
observed; MDeck paces toggles ≥250 ms/side with timeout
cooldown + routine-stop hand-back. The protocol below is kept
as the historical method; re-running it needs the maintainer's go-ahead.

Car: 2019 F90 pre-LCI, FLM01_L `0x43` / FLM01_R `0x44` (not FLM02),
BDC_G11 `0x40`, `NBTevo_W20204I`, NBT-AAD v1.9.131 untouched (HSFZ
only, no MOST). External ENET control is PROVEN-F90 (MLights car
tests); on-HU lighting control is untested.

Sources: `docs/f90-profile.md` §5, `docs/v1-manifest.md` §5.5,
`docs/QA-improvement.md` §4.3, `framework/mdeck/f90logic.py`
(`StrobeGate` per-element/per-channel control uses this map).

## 1. Known (PROVEN-F90 externally, profile §5.1)

- Channel routine: extended session `10 03` per side, then
  `31 01 30 00` + 12 × (`32 <PWM 0–100>`) sets all 12 channels at
  once (28-byte frame); stop `31 02 30 00`. Keep full 12-byte state
  per side, send the whole frame every change. Wrong channel count
  draws NRC `0x13`; start at 12 on this car.
- **Channel→lamp map car-proven 2026-12-14** (see status banner;
  `docs/f90-profile.md` §5.1). Before that session the map was
  unpublished and the original app exposed only the first 10
  frame positions — do not copy that bug.
- FLM02 path refused: timed distribution DID `2E D6 DC …` is the
  FLM02 job and is refused on this FLM01 car. Never send D6DC.
  Probe `22 D7 A7` silence/short = FLM01; a long positive reply =
  FLM02 and the FLM01 routine must not run.
- Routine can refuse `7F 31 22` (conditions not correct) depending on
  car state (observed: engine running, light switch OFF, parked,
  evening; midday accepted). Suspect variables: switch position,
  engine vs ignition-only, normal light function active, ordering,
  routine already active. Refusal is recorded honestly, never shown
  as ON, and no lockout is defeated.
- While the FLM routine holds a headlight, BDC beam/DRL functions may
  be masked, and vice versa: stop one before driving the other.
- Keepalive `3E 80` per open module every ~1.5 s; session loss
  (NRC `0x7E`/`0x7F`) → re-open `10 03`, retry once. Routine
  timeout/refresh need is unverified; re-send state at ≤1 s is
  insurance to verify for flicker/DTCs, not established fact.

## 2. Preconditions (all must hold, fail closed)

1. Parked, Park + speed-0 positively confirmed fresh, re-checked
   before every frame (speed-reading-lost = stop, iDriveDeck
   `ca24fbb` rule). DA2E Park encoding verified first
   (`docs/s63-did-capture.md` §4 step 5, incl. `22 5542` second
   witness and both engine states; upstream candidates conflict —
   CalgonDD reply[4]=6 only vs OwlDrive 6/1/0+5542 — so the F90
   capture, not either upstream rule, is the authority). If Park
   cannot be confirmed, the session does not run. This protocol
   is never Session 1: PASS-SCAN + DA2E review + the maintainer's explicit
   go-ahead come first (`docs/parked-session-pack.md` §0).
2. Charger/battery support fitted; voltage recorded before and
   during (BDC `22 DA D6`, u16/10 V; abort on sag).
3. Ignition fully on; engine state and light-switch position chosen,
   recorded, and held constant for the whole session (they are
   suspected refusal variables — one variable at a time).
4. FLM01 probe passed both sides (`22 D7 A7` silent/short at `0x43`
   and `0x44`).
5. STOP/hand-back proven before mapping: one whole-side routine,
   then STOP, lamp dark, zero held outputs verified (per-output
   hand-back; bulk `2F 45 01 00 FE` is refused on BDC_G11 and is
   never sent). If hand-back cannot be proven, mapping does not
   start.
6. One diagnostic client only (no second ENET tool, no HU scan in
   parallel); NBT-AAD state recorded and held constant.
7. the maintainer watching the car, phone video of the lamp under test, second
   person or screen-record logging frames sent. Baseline photo of
   both headlights dark, and any pre-existing Check-Control messages
   noted, before the first frame.

## 3. Procedure (one side at a time, one channel at a time)

For each side (`0x43` left, then `0x44` right), for each frame
position 0–11:

1. Open extended session `10 03` on that side only.
2. Send the whole 28-byte frame with **only that position at PWM**
   (start at a moderate PWM, e.g. 50, then repeat at 100 only if the
   element is ambiguous at 50) and all other positions 0.
3. Hold ~3 s. Video the lamp; name the lit element in plain words
   (observer's words, not a guessed factory name). Note brightness
   behaviour, any second element that also lit, any flicker, and
   any Check-Control complaint.
4. Stop the routine `31 02 30 00`; confirm the lamp is dark on
   video before the next position. If it is not dark, stop the
   session (§5).
5. Keepalive `3E 80` ~1.5 s while a session is open; end with
   `10 01` per module. `10 01` alone does not release held outputs —
   BDC outputs, if any were touched, are handed back per-output.

After the single-position pass, only if needed: pairs for suspected
shared elements (e.g. a position that lit nothing alone but may gate
another), same hold/stop/confirm-dark discipline, recorded as pairs.

Front-indicator confirmation (separate, after mapping): the mapped
indicator position per side is verified against the known behaviour
— front indicators are not BDC held `0x0D`/`0x0E` (virtual, accepted,
nothing lights) and not timed fn `0x06`/`0x07` (NRC `0x31`); mirror
outputs `0x10`/`0x11` do work (profile §5.3). Manual indicators are
steady on/off; prior FLM levels restore when the indicator turns off.

## 4. Recording sheet (one row per position per side)

| Side | Frame pos | PWM | Element lit (observer words) | Also lit (coupled outputs?) | Brightness/flicker | Check-Control | Reply/NRC | End reason (played/no lamp/refused/stopped) | Dark after stop? | Video ref |
|---|---|---|---|---|---|---|---|---|---|---|
| L 0x43 | 0 | | | | | | | |   | |
| L 0x43 | 1 | | | | | | | |   | |
| L 0x43 | 2 | | | | | | | |   | |
| L 0x43 | 3 | | | | | | | |   | |
| L 0x43 | 4 | | | | | | | |   | |
| L 0x43 | 5 | | | | | | | |   | |
| L 0x43 | 6 | | | | | | | |   | |
| L 0x43 | 7 | | | | | | | |   | |
| L 0x43 | 8 | | | | | | | |   | |
| L 0x43 | 9 | | | | | | | |   | |
| L 0x43 | 10 | | | | | | | |   | |
| L 0x43 | 11 | | | | | | | |   | |
| R 0x44 | 0 | | | | | | | |   | |
| R 0x44 | 1 | | | | | | | |   | |
| R 0x44 | 2 | | | | | | | |   | |
| R 0x44 | 3 | | | | | | | |   | |
| R 0x44 | 4 | | | | | | | |   | |
| R 0x44 | 5 | | | | | | | |   | |
| R 0x44 | 6 | | | | | | | |   | |
| R 0x44 | 7 | | | | | | | |   | |
| R 0x44 | 8 | | | | | | | |   | |
| R 0x44 | 9 | | | | | | | |   | |
| R 0x44 | 10 | | | | | | | |   | |
| R 0x44 | 11 | | | | | | | |   | |

Session header to record with the sheet: date/time, engine state,
light-switch position, voltage start/end + source, NBT-AAD state,
probe replies, STOP-proof result, any `7F 31 22` refusals with the
exact car state at that moment. End-reason per position is
mandatory (CalgonDD `d76d64d`: every pattern/test logs played /
no lamp / refused / stopped). Coupled outputs are recorded, not
assumed away (CalgonDD `6681f85`: BDC cars switch flap and LED
high beam together — if a second element lights, it goes in
"Also lit" and that position is not a clean single-channel map
entry until explained). A position that lights nothing is recorded
as "nothing observed" — a valid result (unreachable positions are
expected to be possible), never filled in by symmetry or guesswork.
Left/right disagreement is recorded as-is.

Deliverable: a 12×2 observed map (named element, nothing observed,
or refused per position per side). Only then may `StrobeGate`
per-channel control be enabled, and only for positions observed to
drive a named element; whole-side labelling stands until then.

## 5. Abort conditions

Stop the session, hand back everything (timed end ticks=1 →
per-output hand-back → FLM stop → `10 01`), and record why, on any
of: fault/Check-Control message that was not in the baseline; lamp
stuck on after stop; voltage sag; Park/speed confirmation lost or
car moves; session loss that does not recover with one `10 03`
re-open; repeated `7F 31 22` (record state, do not hunt for a
workaround by changing multiple variables); observer cannot see the
lamp clearly. Never auto-resume after an abort or step-aside;
restarting is a new session with preconditions re-checked.

## 6. What not to do

- Do not send FLM02 `2E D6 DC`, BDC timed fn `0x06`/`0x07`
  (indicators), `0x08` (front fogs not fitted), `0x1D`/`0x1E`
  (BDC_G05-only), held `0x0D`/`0x0E` expecting light (virtual), or
  bulk hand-back `FE` (refused).
- Do not drive per-side beam with BDC timed `0x03`/`0x05` — that
  lights both sides (MLights v0.2.0 bug); per-side is FLM only.
- Do not confuse the namespaces: timed `0x10`/`0x11` = parking light
  L/R (car chimes); held `0x10`/`0x11` = mirror repeaters.
- Do not run two channels/sides "to save time", do not skip the
  confirm-dark step, do not map while moving or with Park/speed
  unknown, do not defeat a conditions refusal.
- Do not invent element names from another car/app, copy the
  original app's 10-position limit, or publish the map as factory
  data — it is an observation record for this car.
- Dipped beam is never flashed as a show effect (upstream rule kept);
  mapping holds are steady, brief, and parked.
