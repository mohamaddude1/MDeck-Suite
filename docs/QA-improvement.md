# MDeck Suite — QA-improvement (Team 1B independent QA + deepening)

2026-12-13. Independent check of Team 1's `docs/v1-manifest.md`,
`docs/f90-ecu-registry.json`, `docs/improvement-backlog.md` against the
three pinned clones in `repos/` (CalgonDD `e1c34a2`, iDriveDeck `9c947a5`,
OwlDrive `13c2ecd`). Plain-text audit only; nothing executed from clones,
nothing installed/pushed, no authors contacted. This file is check 3
input for `docs/qa-triple-check.md`.

## 1. Mechanical verification (recomputed, not re-read)

| Check | Result |
|---|---|
| Registry JSON parses; `ecu_count` vs entries | PASS — 36 = 36 |
| Unique addresses / unique SGBD names | PASS — 36 unique, 0 dup SGBDs |
| KAFAS `0x5D`, `0x50` absent, `corrected_from` recorded | PASS |
| Twin DME separate `0x12` DME8FF_R / `0x13` DME8FF_L | PASS |
| Quick-scan count recomputed | PASS — 17 |
| Group counts recomputed | PASS — powertrain 6 / chassis 3 / body 5 / infotainment 6 / driver_assist 9 / comfort 7 (sum 36) |
| All 36 registry addresses ∈ OwlDrive 76 candidates (`health_units.h` HU_ADDR parsed) | PASS — subset, 76 unique candidates |
| Connector ids parsed from every `.manifest` in all 3 clones | CalgonDD 15 ids (105, 224-228, 243, 244, 246-252), max 252; iDriveDeck 33 ids (100-248 incl. FS + EntryNav2), max 248; OwlDrive 13 ids (109-136), max 136 |
| 260-279 allocation collision-free vs all three suites | PASS — nothing ≥253 anywhere; 260+ clean. Foreign car plugins still UNVERIFIED (inventory gate stands) |
| Cross-suite collisions | 243, 244, 246, 247, 248, 112 confirmed both sides — **plus 105 MCodes↔EntryNav2 MhdMaps, missed by Team 1** (different HU, never co-installed here; fixed in manifest §2). iDriveDeck 103 also shared internally across HU variants |
| Every upstream app verdicted | PASS with counts: CalgonDD 15/15 in apps table (`install.go:1182`+, 15 entries) + Game Room + M Memory rows; iDriveDeck standard 15/15 (`install.go:283-299`) + WiredCarPlay 245 (`wired.go:11`) + FS 16/16 (9 `fullscreenApps` + 7 `fullscreenCompanions`, `install.go:301-321`) + EntryNav2 12/12 manifests + CarPlayDeck/Wired AA/HUD/Trio/legacy rows; OwlDrive 13/13 (`installer/apps.json` 13 ids, Sport/Track FS merged into shared rows). Total 72 plugin entries verdicted |
| Licences per kept app | PASS — CalgonDD root LICENSE MIT; iDriveDeck `source/LICENSE` MIT, root LICENSE absent (verified `ls`); OwlDrive LICENSE MIT (DDS Performance). AirPlay receiver GPL-3 + libplist LGPL-2.1 notices present in `inputs/extracted-calgondd/third-party/`; NBT-AAD PolyForm Noncommercial notice present in both installers' third-party dirs. Barlow OFL: `THIRD-PARTY-NOTICES.md` exists in OwlDrive clone |
| Touch flags vs source (grep) | PASS — OwlDrive FS touch proven: `CHANGELOG.md` v2.23 "tested on the car", `src/fullscreen/fs_screens.c:41-44` invisible-button key row x316..1124, taps >~x1140 dead. CalgonDD native src: every `touch` hit is prose ("touches this"), no handler. iDriveDeck `source/fullscreen/`: zero touch/tap hits. RHMI native touch: no upstream claim found — correctly UNVERIFIED |

## 2. Spot-checked claims (file:line / changelog) — 24 checked

PASS (hold as written): lease 42861/500 ms all three
(`diagnostic_lease.h:12` ×2, `gw_lease.h:18`); W20204I=V20153I hash pair
and `installer-profiles.json` byte-identical between CalgonDD and
iDriveDeck (`source/docs/` copy); iDriveDeck CHANGELOG :5 (8 km/h),
:19 (empty-folder), :30 five panels (see fix), :41 two-hash, :52
worker/RHMI PR #109, :64 W20204I added, :67 wait-3s; MStrobe gates off
(`mstrobe_worker.c:83-84` MSTROBE_GATES 0, `parking_status` :206-214
EGS `22 DA2E` + DME speed, per-step :245/:1295); FLM02 `2E D6 DC`
(`mstrobe_worker.c:697`); MCodes DME-only (`collector.c:823-824`
list[0]=0x12 count=1); EngineCodes 0x12-only (`engine_codes_worker.c`
read_codes); twin flap (`collector.c:648-660`); learned-skip
(`health_data.c:20-29,60`, two silent scans, ≥5 answering, refusal =
present); Health `19 02 AF` (`health_data.c:187`); KAFAS 0x5D in
HU_ADDR (`health_units.h:18`, name table :31); 4205 arithmetic identical
(iDD raw×2/256 kPa = Owl raw×20/256 hPa, `dme_signal_table.h:34-35` vs
`tuning_data.c:62`); 586F identical (raw×0.001 bar = s16 hPa,
`tuning_data.c:182` area); `dme_signal_table.h:1-6` not-car-read
disclaimer; misfire wrong-DME bug (`tuning_data.c` rd16 hardwires DME
0x12, MIS_DID[8] :44, loop reads all 8 through it, knock 5-8 via DME2
omnibus); f150 both DMEs at 0x0F2460 (:51/:77); ExhaustOwl ungated
`2F 60FD` (`exhaust_flap.c:16-18`); MShift 5,500-7,000 cap
(`mshift.cpp:106`); step-aside README :145/:348; commits 56a647f,
d42c09e, 37bdecb, 880039f, fda27ae (action 50/51/60-63), 706e8d3,
abcf4e7 all exist with matching subjects; OwlDrive v2.17 menu-reads-
only-while-open, v2.24 Park-match, v2.25 busy-retry, v2.28 late-reply,
v2.32 action-ID collision, v2.16 FS screen size; 42880 clash
(`diagbridge.c:43` vs CalgonDD `airplay_app.cpp:43` kStatusPort 42880),
42881 (`hsfz_core.c:308` vs `screen_control.h:32`); accent-apps.map
exists; deck_accent.h exists; DTC descriptions provenance
gediz/bmw-unified-db (`dme_descriptions.h:5`); tuneApps BM3⊥MGFlasher
only (`install.go:1235`, MHD not in upstream exclusion — manifest
correctly extends it); CalgonDD no CHANGELOG.md; changelog sizes
93/187 lines, README 492; shallow clones 51/63/31 commits.

FAIL → FIXED in place in `docs/v1-manifest.md` (6 edits):
1. iDriveDeck five-panel citation `:28` → `:30`.
2. Backup-and-replace citation `:35` → `:33` (§0 table).
3. HUD Gauges retired citation `:35` → `:33` (§4.2).
4. EntryNav2 citation `:18,27` → `:20,29`.
5. Collision list: added 105 MCodes↔EntryNav2 MhdMaps + internal 103 note (§2).
6. Edge-case table: added reverse/PDC-during-MStrobe, ignition/HU-reboot
   mid-scan/write, corrupt-settings-migration rows (§5.9).

Not independently verified here (rest on phase-1 docs / the maintainer's car
evidence, correctly labelled in manifest): MLights FLM01/BDC behaviour,
PASS-SCAN/PASS-CLUSTER state, BoostDeck proven-on-car, NBT-AAD ports,
SaveDiag 15 MB cap (free-space guard code exists, cap value not
re-derived), SportDeck signals, M Memory.

## 3. Edge-case completeness

Manifest §5.9 covers all five required cases (NBT-AAD active, gateway
busy, silent ECU incl. one DME, low voltage, PASS-SCAN fail) plus tune
unknown, GPL boundary, foreign connector clash, accent boot-loop,
touch-while-driving. QA added 3 rows (above). Still thin: numeric
low-voltage threshold (name a BDC DAD6 cutoff + hysteresis before
shipping scan/clear), and NBT-AAD version-change re-inventory trigger
(any NBTApps update = re-run foreign-plugin inventory).

## 4. Deepening

### 4.1 S63 DID conflict resolution (extends manifest §5.2)
Conflicts: AFR 5889 (iDD) vs 5640/4704 (Owl); rail 56D7 (iDD) vs
5658/56C1 (Owl); timing 4A49 vs 4000-block/59FD; coolant 4300 length
trap. Resolution rule per quantity: capture **all candidate DIDs in the
same round** on both banks (never sequentially minutes apart — values
move), decode every candidate, and accept only the candidate that
tracks the reference at every state; if two track (e.g. actual vs
target), label them actual/target only if they diverge under load in
the expected direction, else keep one and park the other as
UNVERIFIED. A candidate that answers with plausible-but-static values
is rejected (frozen ≠ correct). Signedness: 586F low-pressure cold
start is the sign test — decoded must stay ≥0 and rise with rpm.
Record per capture: timestamp, bank, DID, raw hex, reply length,
decoded per candidate, reference value + source, engine state
(coolant/oil temp, rpm, load), voltage. Fixtures file is the host-test
input; no scaling ships on a single-state match.

### 4.2 ProTool verification protocol the maintainer can run parked (one session)
Prep: charger on, PASS-SCAN not required (external ENET), engine warm
or cold noted, phone screen-record or second person logging.
1. Connect MCoding/ENET; confirm 0x12 and 0x13 both answer ident.
2. In ProTool, open DME live data; **screenshot the channel list first**
   (names are UNVERIFIED until seen — do not hunt for assumed names).
3. State A cold/warm idle: hold 30 s; capture raw DID set (4201, 4205,
   4300, 4402, 4436, 4704, 4A49, 554A, 56C1, 56D7, 5640, 5658, 5717,
   580F, 5822, 586F, 5889, 4000 block) from both banks + ProTool values
   in the same minute.
4. State B raised rpm parked (~2,500 rpm, 20 s, no load): repeat.
   Boost/rail/AFR will barely move parked — that only proves idle
   scaling; load quantities stay UNVERIFIED until a passenger-logged
   road/dyno capture, per manifest.
5. DA2E Park check in the same session: read EGS `22 DA2E` in P, R, N, D
   (foot on brake, parked) and record raw bytes — this unblocks
   MStrobe gate verification (V1-5).
6. Send the capture sheet + screenshots back; acceptance per §4.1
   tolerances pre-registered: boost ±5 kPa, oil pressure ±0.2 bar,
   temps ±3 °C, AFR ±0.03 lambda, rail ±5 bar, timing ±1°, torque
   ±20 Nm (bank-vs-total resolved by comparing 0x12 vs 0x13 vs ProTool
   total if shown).

### 4.3 MStrobe FLM01 channel-mapping test plan (extends §5.5)
Parked, charger, the maintainer watching the car, one side at a time, phone video
of the lamp. Preconditions: DA2E Park verified (§4.2 step 5), FLM01
probe (`22 D7 A7` silence), STOP/hand-back proven before mapping.
For ch 0-11 per side: whole-frame routine `31 01 30 00` with only that
channel at PWM, hold 3 s, video + name the lit element, stop
`31 02 30 00`, confirm dark. Then pairs for suspected DRL/indicator
sharing. Record: side, channel, element, brightness behaviour, any
Check-Control complaint. Abort conditions: any fault message, lamp
stuck on after stop, voltage sag. Deliverable: 12×2 named map or
explicit "unreachable" per channel (Boring Lights ch10/11 lesson —
do not assume all 12 exist). Until then whole-side labelling stands.

### 4.4 Tune-vendor identification options (extends §5.7)
In order of preference, all read-only: (1) the maintainer's purchase/flash
records, email receipts, app on phone (MHD / bootmod3 / MG Flasher
apps installed = strong hint, not proof); (2) DME ident/software
version read via MCoding compared against known stock — a non-stock
calibration ID suggests a tune but not the vendor; (3) MHDLive
read-back surface only if MHD is already suspected; (4) ask the
previous owner/seller. Never: trial map/flap sends, flashing anything
to "see", or installing two tune apps. If unidentified, 272 stays
empty and flap stays hidden — that is a valid v1 outcome.

### 4.5 Backlog sanity
Appended to `docs/improvement-backlog.md`: V1-3 treat as L, V1-12
fixtures before V1-3/V1-4, V1-5+V1-6 one car session, V1-2 touch
contingency if RHMI overlay pass needed, V1-13 is the maintainer car-time.

## 5. Remaining UNVERIFIED (consolidated)

RHMI native touch on W20204I; swipe/drag via invisible buttons;
SportDeck S63/G30 signals; ProTool S63 channel names; all DID scalings
except corroborated-but-unproven 4205/586F; DA2E Park encoding on this
F90; S63 flap command; DSC_G11 DBE1; A155/ratio table; iDriveDeck DTC
text licence; M Memory clone evidence; car-resident foreign connector
inventory (incl. any 260+ occupant); live framework hashes on car;
BoostDeck-vs-MBoost signal diff; bank-delta alert threshold; SaveDiag
cap value; low-voltage numeric threshold; history beyond shallow
clones (51/63/31 commits).

## 6. Open decisions for the maintainer

1. Tune vendor: records/phone-app check (§4.4), or leave 272 empty in v1?
2. AirPlay 271: opt in with GPL-3 receiver separation, or drop?
3. RoadJet 270 in or out of v1?
4. One parked session combining §4.2 (DID capture + DA2E) — go-ahead
   and cold vs warm start?
5. MStrobe/FLM01 mapping session (§4.3) after PASS-SCAN — go-ahead?
6. Exhaust flap: parked verification later vs leave hidden?
7. Health-Owl co-install experiment: QA agrees with Team 1 — skip.

## 7. Phase 3 — Team 1 improvement (2026-12-13)

Scope (Team 1 files only): new `framework/mdeck/f90logic.py`,
`framework/tests/test_f90logic.py`, `docs/s63-did-capture.md`,
`docs/flm01-test-protocol.md`, this section. Installer/lease/scan/
input, design/, README/CHANGELOG/qa-triple-check untouched (other
teams/coordinator). Pure host logic: it emits gated *intents*
(`Action`), sends nothing; scan.py's read-only allowlist is unchanged
and still cannot send any write-shaped byte.

Implemented + simulated-tested (61 tests in `test_f90logic.py`;
baseline was 94, full suite re-run at delivery — other teams' Phase 3
tests were landing in parallel, so the suite total moves):

1. **Twin-DME bank balance** (`BankBalanceMonitor`): per-bank gauge
   (abs − ambient, shared ambient labelled with source DME), headline
   = lower bank, never averaged/merged/swapped (swapped slots raise),
   imbalance abs + % (% suppressed near zero mean, never inf),
   hysteresis (off < on enforced in config) + debounce (repainting
   the same samples cannot advance counters), stale/missing/NaN/
   future bank = unknown with no single-bank fallback, warm-up
   gating (both banks positively warm or warning suppressed),
   alert disabled by default — thresholds are test placeholders,
   UNVERIFIED until baseline logs (manifest §5.1).
2. **Scan state machine** (`ScanPlan`): quick-17/full-36/group/
   single/faulty subsets via registry, KAFAS `0x5D` (`0x50` single
   refused, `0x50` result dropped as unknown source), gateway-busy
   refusal with zero asked and no queueing, MOST refused with or
   without NBT-AAD active (HSFZ coexists, AAD untouched), cancel/
   step-aside keep partial labelled partial + lease released + no
   auto-resume (restarting a finished plan refused), no learned-skip
   (silent history accepted and provably ignored), late/duplicate/
   unknown replies dropped and counted, one-DME-silent flagged with
   banks separate. Integration test drives the real `ScanEngine` +
   `SimTransport` F90 fixture through the plan (BDC/HU faults, KAFAS
   0x78-then-ok at `0x5D`, silent seats incomplete).
3. **Fault detail + clear flow** (`fault_details`, `ClearFlow`):
   raw 6-hex + decoded status bits, no bundled descriptions,
   read-only default, clear-all refused by construction, v1
   DME-only each bank separately, parked + speed-0 + ignition-on +
   engine-off re-checked at send moment, fresh snapshot + explicit
   confirm naming exact codes + confirm expiry, single-send
   (possibly-delivered clear never retransmitted), mandatory
   re-read before "verified" (still-present / re-read-unknown are
   distinct states), snapshot cannot erase an awaiting-reread flow,
   append-only audit log incl. refusals, no VIN.
4. **MStrobe gate** (`StrobeGate`): Park + speed-0 fresh before start
   and before every step, fail closed on missing/stale/NaN/negative
   witnesses (DA2E encoding still UNVERIFIED — gate takes a positive
   Park report, never guesses), extended session per module,
   FLM01 whole-side 28-byte routine frame, per-channel refused until
   the mapping session, front indicator = FLM01 side + mirror held
   `0x10`/`0x11` (never virtual `0x0D`/`0x0E`, never timed
   `0x06`/`0x07`, never FLM02 D6DC), per-side beam FLM-only vs
   explicit both-sides timed, forbidden timed fns (`0x08` fogs not
   fitted, `0x1D`/`0x1E` G05-only, ticks=0 trap), per-output
   hand-back (bulk FE refused), STOP always hands back in profile
   §5.4 order and is never gated/idempotent, hand-back confirmation
   tracked (zero-held only after confirm; failure → pending, bounded
   retry, off-fallback, start refused, never claimed clean), step/
   max-run timeout auto hand-back, step-aside = STOP, no auto-resume,
   refusal (`7F 31 22`) removes the side from active — never shown ON.
5. **Docs**: `docs/s63-did-capture.md` (candidate table from manifest
   §5.2, ProTool ground truth, same-round both-bank capture, DA2E
   Park capture, pre-registered tolerances, conflict/frozen/fallback
   rejection, B58 scaling rejected as S63 evidence) and
   `docs/flm01-test-protocol.md` (parked single-position routine
   mapping, 12×2 blank recording sheet — no channel→lamp assignment
   invented, confirm-dark, abort conditions, what-not-to-do).

Triple-check: (1) self vs Phase 2 docs + clone spot-verification
2026-12-13 (`mstrobe_worker.c:78-84` MSTROBE_GATES 0 + parking_status
EGS DA2E/DME speed; OwlDrive `health_data.c:20-29` learned-skip;
`dme_signal_table.h:1-6` not-car-read + dme8ff rows; lease 42861 in
all three clones); (2) cross-build: patterns adopted are the manifest
§0 proven mechanisms (lease, late-reply v2.28, step-aside, per-step
gate, EngineCodes no-retransmit), F90 corrections from profile §5
override upstream FLM02/virtual-output assumptions; (3) adversarial
tests in-file (swapped/NaN/stale banks, repaint debounce, MOST/busy/
background refusal, late/duplicate/unknown replies, clear-all/
moving/stale/expired/mismatched confirm, virtual outputs, hand-back
failure). Bugs found by check 3 and fixed before delivery: ScanPlan
could restart after partial (auto-resume in disguise); ClearFlow
confirm expiry was configured but unenforced; a fresh snapshot could
erase an awaiting-reread clear. Each has a failing-before regression
test (`AdversarialPhase3`).

Still UNVERIFIED (unchanged): every S63 scaling beyond corroborated
4205/586F, bank-delta alert threshold, DA2E Park encoding, FLM01
channel map, on-HU anything (PASS-SCAN not passed), ProTool S63
channel names. Nothing installed on the car, nothing pushed, no
authors contacted, no BMW proprietary data.
