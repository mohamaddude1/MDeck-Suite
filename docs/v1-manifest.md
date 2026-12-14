# MDeck Suite — v1 manifest (Team 1: improvement / F90)

## Phase 9 final truth (2026-12-14, independent QA)

**Canonical installable candidate: `framework/installable-routes/dist/
mdeck-suite-9.2.1-rc1.zip`** — 19,428,697 B, 181 entries, sha256
`19f3ed31adc683f2dd5d72a0d7c341836acef732ea7357c94912993413d70a63`,
rebuild byte-identical, verify 0 problems. It supersedes 9.2.0-rc1
(installer-hardening fixes; never reuse that version) and the parallel
9.1.x candidate (now 9.1.1-rc1, builder only in
`framework/installable/`, artifact in /tmp): 9.2.1 fills 267 MService /
268 SaveDiag / proper 265 MStrobe / 266 MTools from the statically
carved CalgonDD payload, keeps HealthOwlFS at 264, and has the
foreign-connector refusal 9.1.0 lacked. Do not install 9.1.x or 9.2.0.

Percentages, with denominators (do not blur these):
- Installable candidate exists: **11/11 default connectors 260-270**
  present as renumbered upstream MIT payloads, plus optional 271
  AirPlay (GPL separate, source shipped), 272 tune options 3/3
  (pick exactly one), optional 274 MApps launcher, extras
  105/112/118. **273 Updates absent (0/1).**
- Car-proven as this renumbered set on the maintainer's F90: **0/11 (0%)**.
  Boost/Shift/EngineCodes were reported working upstream
  pre-renumber; that proof does not transfer to this set.
- MDeck-native QNX payload: **0/15 connectors (0%)** — no MDeck
  .so/worker compiled; host logic only (below).
- Write features built+mock-tested (host): workers 260-269 + 272
  (862 C/Python parity vectors), writeops features at
  263/264/265/266/267/269/272/273, emulator 19 write frames /
  11 writes / 7 refusals. Tier is built+mock-tested, never car-proven.
  In the canonical payload the write capability is upstream's:
  MStrobe shipped gates OFF, MService CBS write, MCodes clear
  (extra), xDrive (extra, DSC_G11 unverified), ExhaustOwl
  single-DME 0x12, tune apps, MTools accent.
- Overall to a car-proven v1 co-install: judgement **55-65%**
  (candidate + host logic + UI/emulator done; parked proof,
  HealthOwl load, MOST/NBT-AAD coexistence, and the missing list
  below remain). Tests: **ci.sh 541 + bundle 11 = 552**, exit 0.

Missing, precisely: 273 Updates (SDP build + signing ceremony);
twin-DME bank-balance in payload (upstream single-DME ships);
F90 36-ECU registry scan in payload (HealthOwlFS upstream scan
ships, learned-skip); MDeck UI/launcher shell in payload (upstream
menus ship; 274 MApps is CalgonDD's); MStrobe Park/speed gates
compiled in (shipped build gates OFF — parked discipline is the maintainer's
until SDP rebuild with MSTROBE_GATES=1); HealthOwlFS/ExhaustOwl
load proof on W20204I (early-beta framework pair, symbol-subset
evidence only); cable-free scan (diagbridge MOST excluded, ENET/
gateway-awake needed); tune vendor identification; AirPlay in/out;
QNX SDP 6.5 route for all new MDeck code (docs/qnx-host-options.md,
cost/entitlement UNVERIFIED). Next the maintainer decisions: approve parked
install session, candidate set (default 260-270 +/- extras/launcher),
tune vendor, AirPlay in/out.

Historical Phase 4-8 text below is superseded where it conflicts (read-only/CBS-excluded/xDrive-excluded/A=0/installable-0% rulings).

---

2026-12-13. Local design only: nothing installed on the car, no public push,
no authors contacted, no BMW proprietary data bundled. Read-only by default;
every write parked + speed-0 + hand-back, or excluded.

Car: 2019 BMW M5 F90 pre-LCI, G30/S15A, HU_NBT2 ID6, `NBTevo_W20204I`,
1440x540 **touch**, twin-DME S63 (`0x12` right / `0x13` left, never merged),
36 ECUs (`docs/f90-ecu-registry.json`, KAFAS corrected to `0x5D`),
NBT-AAD Android Auto v1.9.131 via NBTApps coexists untouched (no second AA,
no HUD/cluster senders, HSFZ-only diagnostics, MOST fallback disabled).
Gateway-reachability gate (`docs/f90-profile.md` §6, PASS-SCAN) must pass
before any car install; PASS-CLUSTER is separate and currently failing
(nav/service missing, kombi-player DisplaySink timeout, unknown CAN box).

Pinned sources: CalgonDD/Custom-ID6-Apps v1.8.9 `e1c34a20` (MIT core,
AirPlay receiver GPL-3 separate/drop); inotbarnacle/iDriveDeck `9c947a55`
(post-v0.7.20 main, docs say v0.7.20; MIT in `source/`, **no root LICENSE**
— rebuild from source, never redistribute `packages/*.zip`);
mygse/dds-owldrive-mg1 OwlDrive v2.34 `13c2ecd` (MIT, DDS Performance,
+ inotbarnacle ID6 Apps MIT attribution, Barlow OFL if FS font used).

## 0. Reuse first — proven mechanisms (changelog/commit evidence)

New work is only for F90 gaps: twin DME, 36-ECU registry, FLM01, dedupe,
renumbering, UI/touch. Everything below is adopted, not reinvented:

| Mechanism | Proven how (traceable) | MDeck ruling |
|---|---|---|
| Plugin registration: folder + XML manifest + Etch connector ID under `/var/opt/hmi/data/ID5/Plugins/` | `docs/audit.md` §3; manifests in all three clones (ids verified §7) | Keep; renumber once into 260+ block (§2) |
| W20204I = V20153I framework pair, exact-hash gating | iDriveDeck `CHANGELOG.md:64` (v0.7.5-rc1 adds W20204I), `:41` two-hash qualification; identical `installer-profiles.json` both suites (`docs/audit.md` §5) | Fail-closed profile assert; OwlDrive Y-pair binaries are "early beta" on W20204I (`docs/owldrive-addendum.md` §6) — rebuild design, don't co-install |
| Gateway lease 127.0.0.1:42861, 500 ms, yield-on-request | `diagnostic_lease.h` in CalgonDD + iDriveDeck; OwlDrive `gw_session.h` wire-compatible (`docs/owldrive-addendum.md` §3); iDriveDeck `CHANGELOG.md:67` wait-3s-for-diagnostics | Keep verbatim; foreground app only polls (OwlDrive `CHANGELOG.md` v2.17: menu apps read only while page open) |
| Standalone QNX worker + RHMI plugin split | iDriveDeck `CHANGELOG.md:52` (v0.7.5-rc6, PR #109) | Keep worker/plugin split; one collector scheduler |
| Installer: inventory, connector refusal, backup/rollback, lock | CalgonDD `source/install.go` apps table + `checkConnectors`; iDriveDeck `source/tools/desktop-installer/install.go:395-425` refusal, `:331+` replaced-menu backups; CalgonDD commits `56a647f`/`d42c09e` stuck-lock fixes; iDriveDeck `CHANGELOG.md:19` empty-folder recovery, `:33` backup-and-replace | One installer, foreign plugins never touched, dry-run diff (merge-plan §Installer) |
| 1440x540 layouts | iDriveDeck `CHANGELOG.md:30` five panel sizes, `:64` 8:3 logical layout; CalgonDD `source/display.go:57` panel set incl. 1440x540, commits `37bdecb`/`880039f`; OwlDrive `CHANGELOG.md` v2.16 FS takes installer screen size | Design native 1440x540, never upscale 1280x480 |
| Touch in full-screen | OwlDrive `CHANGELOG.md` v2.23 (car-tested): drawn key row tapped via invisible BMW buttons under picture; `src/fullscreen/fs_screens.c:41-44` fixed slots x316..1124, taps right of ~x1140 reached no button in emulator | Adopt OwlDrive invisible-button key-row pattern for every MDeck full-screen page (§1) |
| Late-reply dropping in scan | OwlDrive `CHANGELOG.md` v2.28 (car-observed: late answer poisoned next ECU) | Mandatory in fault scan (§5.4) |
| Action-ID collisions silently kill buttons | OwlDrive `CHANGELOG.md` v2.32; CalgonDD commits `fda27ae`/`706e8d3` (MStrobe action numbers 50/51/60-63 never reached plugin on BDC car) | Suite-wide action-ID registry + generator/test refusal on duplicates, from day one |
| Step-aside for reverse/PDC/other screen | CalgonDD `README.md:145,348` | Suite-wide requirement |
| Accent auto-revert / factory backup | merge-plan §Safety (MTools 3-failed-boots revert); CalgonDD commit `abcf4e7` accent re-apply fix | MTools sole accent owner (§5.6) |
| Speed cutoffs that fail closed | iDriveDeck `CHANGELOG.md:5` BEAMer/RoadJet 8 km/h, pause on lost speed; OwlDrive xDrive Park confirm+read-back (`CHANGELOG.md` v2.24/v2.25) | Floor for MStrobe/RoadJet gates (§5.5); xDrive still excluded (§5.8) |
| Mock-gateway host tests | OwlDrive `tests/` pattern (`docs/owldrive-addendum.md` §7); CalgonDD/iDriveDeck host suites (`docs/audit.md` §3) | Adopt with F90 fixtures before any car install |

## 1. Touchscreen — first-class criterion (the maintainer, 2026-12-13)

The F90 panel is touch. Touch support is a keep/merge criterion, equal to
controller support: **every v1 screen must be fully operable by tap and by
rotary, with one shared focus** (tap sets focus; rotary moves from the
tapped item; BACK always returns/cancels; nothing touch-only, hover-only,
long-press-only or drag-only).

Upstream reality, verified in clone:

- **Menu-page (RHMI) apps** (iDriveDeck standard, OwlDrive pilot, CalgonDD
  menu models): built from BMW list/button models. Native HMI touch on
  those models is **UNVERIFIED on W20204I** — no upstream changelog claims
  it. Spec: verify per kept app on emulator/car; where a model does not
  take touch, add invisible-button overlays (OwlDrive pattern) rather than
  shipping controller-only.
- **Full-screen drawn pages** (CalgonDD `dash-screen-qnx`, iDriveDeck
  `source/fullscreen/`): **controller-only upstream** — no touch handler
  found in either tree (grep, §7 check 1). Drawn buttons
  (e.g. iDriveDeck `surface_draw.c:168-180`) are selection highlights, not
  tap targets. These need the OwlDrive fix: one fixed invisible-button
  key row aligned under the drawn keys, slots identical on every page,
  centred x316..1124 at 1440 wide (BMW frame occludes x<180; emulator taps
  >~x1140 dead — `fs_screens.c:41-44`), focus frame drawn on the focused
  slot. OwlDrive FS is the only upstream with proven touch (v2.23,
  car-tested) — that is a point in favour of its key-row design, not of
  co-installing its apps.
- **Lists** (fault scan 36 ECUs, DTC detail, settings): tap row to select/
  open; rotary scrolls with position indicator ("12/36"); swipe/drag
  scrolling is **UNVERIFIED** through invisible buttons — do not depend on
  it; provide tap Prev/Next page keys in the key row. Focus sync: tapped
  row becomes rotary focus; page keys keep focus on same row index.
- **Sliders/values** (shift point, warm-up targets, accent hue): tap
  −/+ keys or tap value then rotary adjusts; never drag-only.
- **Driving screens** (gauges/shift/launch): touch is for parked setup
  only; no tap target may arm a write or a timer while moving. RoadJet
  touch steering is excluded (controller/throttle only, ≤8 km/h gate).
- Tap targets: key-row slots are the proven geometry; any additional
  in-page tap target must be ≥64 px tall at 540p (design rule, ours, not
  OEM) and inside x180..1140 unless car-verified wider.

Per-app touch flags are in the §3 table (`Touch upstream` column):
`RHMI?` = native-model touch unverified, verify; `CTRL-ONLY` = full-screen
drawn, needs invisible-button key row; `TOUCH` = proven (OwlDrive FS only,
none kept as-is).

## 2. Connector allocation (renumber once, 260+ block)

Known collisions, manifest-verified (§7): 243 MStrobe↔DeckAppearance,
244 MHybrid↔SportDeck, 246 SaveDiag↔ID6FullSportDeck,
247 MTools↔ID6FullDPFDeck (MTools already on the maintainer's car),
248 Airplay↔ID6FullDeckAppearance; plus 112 XDriveOwl↔XDriveControl and
105 MCodes↔EntryNav2 MhdMaps (different head unit, never co-installed on
this HU, but renumbering retires it anyway; QA 2026-12-13). iDriveDeck
103 is also shared internally across HU variants (standard MhdMaps /
EntryNav2 Bm3Maps).
245 WiredCarPlay is CalgonDD-free but dropped anyway. 230 is contested
(NBT Tools / retired ID6AirPlayLab / third-party HUD) — allocate nothing
near it. No upstream app uses ≥253 (maxima: CalgonDD 252, iDriveDeck 248,
OwlDrive 136), so **260+ is clean of all three suites**; car-resident
foreign plugins (NBT-AAD/NBTApps/NBT Tools) must still be inventoried
before install and any clash aborts (merge-plan installer rules).

| Connector | MDeck v1 entry | Replaces (legacy ids retired) |
|---|---|---|
| 260 | Gauges | BoostDeck 100 / ID6FullBoostDeck 231 / MBoost 224 |
| 261 | Shift | ShiftDeck 104 / 232 / MShift 226 |
| 262 | Warm-up | WarmDeck 115 / 238 / MTemps 227 |
| 263 | Launch | MLaunch 228 / LaunchDeck 120 / 237 / LaunchOwl 121 |
| 264 | Fault codes (all ECUs) | MCodes 105 / EngineCodes 102 / 234 / HealthOwl 109 / 132 (design) |
| 265 | MStrobe (gated) | MStrobe 243 / BEAMer 218 / 236 |
| 266 | MTools (accent owner) | MTools 247 / DeckAppearance 243 / 248 |
| 267 | MService (read-first) | MService 250 |
| 268 | Save Diagnostics | SaveDiag 246 |
| 269 | Sport | SportDeck 244 / ID6FullSportDeck 246 |
| 270 | Road Jet (optional) | RoadJet 217 / 235 |
| 271 | AirPlay (optional, GPL separate) | Airplay 248 |
| 272 | Tune (conditional single slot, §5.7) | MHDLive 225 / MhdMaps 103 / BM3 251 / Bootmod3Suite 111 / MGFlasher 252+116 |
| 273 | Updates (reserved; ships only with signed design) | ID6LibraryLab 229 / ID6 App Updates |
| 274 | Reserved: phase-2 single-launcher shell | MApps 249 (model only) |
| 275-279 | Reserved, unallocated | — |

Legacy folders are retired to timestamped backup by the one installer,
never deleted outright; settings migrate where formats carry over.
Menu weights: one ordered block for 260-273 (exact weights are a UI-team
output, must not interleave with foreign entries by accident).
QA 3B reconciliation (2026-12-13): framework initially allocated
272 Updates / 273 Tune with no 274; reconciled TO this table
(272 Tune / 273 Updates / 274 launcher) across framework code,
generated manifests and tests -- this table + backlog + QA docs all
reference 272 as tune. Framework weights descend 273→260 (higher
applicationWeight lists first upstream); Updates is reserved and not
in the default selection.

## 3. V1 entry list (10 core + 2 optional + 1 conditional)

| # | Entry (working name) | Base + ported from | Licence | R/W + gate | Touch upstream → v1 need |
|---|---|---|---|---|---|
| 260 | Gauges | BoostDeck base (proven on this car) + MBoost-only signals after diff + twin-DME bank-balance (§5.1); Sport/Track/Engine Owl scalings as cross-check only | MIT (iDriveDeck `source/` + CalgonDD) | Read-only | RHMI?/CTRL-ONLY (FS) → key row for setup pages; tap gauge = configure (parked), focus sync |
| 261 | Shift | ShiftDeck base (6,000-8,000 fits S63) + MShift gear display | MIT both | Read-only | CTRL-ONLY FS → tap −/+ shift point (parked), rotary adjust |
| 262 | Warm-up | WarmDeck discipline (reads only while open) + MTemps configurable targets | MIT both | Read-only | RHMI? → tap target rows, −/+ keys, focus sync |
| 263 | Launch | MLaunch (km/h sets, tree, splits, records) + LaunchDeck Ready state | MIT both | Read-only; track/legal labelling | CTRL-ONLY FS → tap mode keys parked; no tap-arm while moving |
| 264 | Fault codes (all ECUs) | MCodes shell + EngineCodes descriptions/re-read + Health Owl scan design rebuilt to F90 registry (§5.4) | MIT all three; **no bundled DTC texts** (user-import only) | Read-only scan; DME-only clear parked+confirm+re-read (§5.4) | CTRL-ONLY FS → tap ECU rows, Prev/Next keys, tap scan-mode keys; list focus sync |
| 265 | MStrobe | CalgonDD MStrobe, gates compiled IN + FLM01/BDC corrections (§5.5); BEAMer speed-check behaviour as floor | MIT | **Write**: Park+speed-0 per step, per-output hand-back, STOP verified | CTRL-ONLY FS → tap pattern keys + big STOP key; tap never bypasses gate |
| 266 | MTools | CalgonDD MTools sole accent owner (§5.6) + snow/rain/meteor, car picture, Restart iDrive | MIT | Write (factory accent/picture files, backed up, auto-revert); restart parked | CTRL-ONLY FS → tap colour swatches/effect keys, focus sync |
| 267 | MService | CalgonDD MService read-first | MIT | Read-only v1 view; history write behind exact-bytes preview; **CBS reset excluded v1** | CTRL-ONLY FS → tap history rows/keys |
| 268 | Save Diagnostics | CalgonDD SaveDiag + installer Pull diagnostics | MIT | Read-only snapshot (upstream 3 MiB cap, 100 MiB free floor, ≤5 snapshots; Phase 5 correction) | CTRL-ONLY FS → single tap target + confirm key |
| 269 | Sport | iDriveDeck SportDeck renumbered | MIT (`source/`) | Read-only; S63/G30 signal availability UNVERIFIED (§7) | RHMI?/CTRL-ONLY → key row; no driving interaction needed |
| 270 | Road Jet (optional) | iDriveDeck RoadJet | MIT (`source/`) | Read-only game; ≤8 km/h cutoff, pause on lost speed | RHMI? → menus tappable; gameplay controller-only by design |
| 271 | AirPlay (optional) | CalgonDD Airplay; receiver GPL-3 separate program + source, or drop | MIT shell + **GPL-3 receiver** (UxPlay) + LGPL libplist | Receiver only while page open; W20204I manual MENU>CarPlay fix documented; no speedlock bypass | CTRL-ONLY waiting page → tap Stop key |
| 272 | Tune (conditional) | Exactly one of MHDLive / BM3 / MGFlasher per §5.7; **not installed until vendor confirmed** | MIT + idrive7-apps lineage notices; unofficial/trademark wording kept | **Write**: tune-question gate, read-back every change, parked for map/flap changes | CTRL-ONLY FS → tap tiles only after confirm page; focus sync |
| 273 | Updates (reserved) | ID6LibraryLab concept only | MIT (`source/`) | No unsigned USB update path in v1 | — |

That is 10 core My Vehicle entries, 12 with both options, 13 with a
confirmed tune app — vs ~25 whole-suite. NBT-AAD remains the Android Auto
owner and is not an MDeck entry.


## 4. Every upstream app — final verdict

Verdicts are for this F90 only. `KEEP` = survives (renumbered §2);
`MERGE→x` = function survives in entry x, this entry dropped;
`DROP` = not in v1; `EXCLUDE` = deliberately barred v1 (safety/coexistence);
`WATCH` = phase-2 candidate. Connector ids manifest-verified (§7).

### 4.1 CalgonDD Custom-ID6-Apps v1.8.9 (15 entries, MIT core)

Source: `source/install.go` apps table (~1182-1225), `source/native/plugin/*.manifest`.

| App | Conn | Verdict | Reason / destination |
|---|---|---|---|
| MBoost | 224 | MERGE→260 Gauges | BoostDeck base is car-proven; port MBoost-only signals/alerts after signal diff |
| MHDLive | 225 | KEEP-conditional→272 | Only if MHD tune confirmed (§5.7); read-back beats MHD+ last-accepted |
| MShift | 226 | MERGE→261 Shift | 5,500-7,000 cap too low for S63; gear display ported |
| MTemps | 227 | MERGE→262 Warm-up | Configurable targets ported; same sensors/defaults as WarmDeck |
| MLaunch | 228 | KEEP→263 | Richest timer, km/h sets; + LaunchDeck Ready state |
| MStrobe | 243 | KEEP→265, gated | Gates compiled in + FLM01/BDC corrections (§5.5); shipped build has NO Park/speed check (`mstrobe_worker.c:83-84` MSTROBE_GATES 0) |
| MHybrid | 244 | DROP | F90 is not PHEV; profile-gate out |
| SaveDiag | 246 | KEEP→268 | Fault-evidence path (issue #34); + Pull diagnostics |
| MTools | 247 | KEEP→266 | Sole accent owner (§5.6); already on car |
| Airplay | 248 | KEEP-optional→271 | Unique; GPL-3 receiver separate program or drop; W20204I manual fix |
| MApps | 249 | DROP v1 / model for 274 | Proof single-plugin launcher works + its cost; phase-2 shell pattern |
| MService | 250 | KEEP→267 read-first | Unique; probe for missing service data, never claimed as fix; reset excluded |
| BM3 | 251 | KEEP-conditional→272 | Only if bootmod3 CustomROM confirmed; confirm-before-send + read-back |
| MGFlasher | 252 | KEEP-conditional→272 | Only if MG Flasher 7.3-7.3.4 confirmed; superset of iDriveDeck's |
| MCodes | 105 | MERGE→264 | Shell survives; today DME-only (`collector.c:823-824` list[0]=0x12 count=1) despite multi-module infra; gains 36-ECU scan |
| Game Room (separate repo, beta) | — | DROP | 1280x480-tested only, separate platform; RoadJet covers the slot |
| M Memory (preview, F-series M) | — | WATCH | Untested preview; revisit when car-tested. UNVERIFIED in clone (release-notes level) |

### 4.2 iDriveDeck 9c947a55 (MIT in `source/`; rebuild, don't redistribute packages)

Source: `source/tools/desktop-installer/install.go:283-321` (apps +
fullscreenApps + fullscreenCompanions), `source/native/manifests/`,
`source/fullscreen/native/generated/`, `wired.go`/`carplay.go`/`projection.go`.

Standard menus (15 in apps table + WiredCarPlay):

| App | Conn | Verdict | Reason |
|---|---|---|---|
| BoostDeck | 100 | KEEP-base→260 | Proven on the maintainer's exact car/W20204I |
| EngineCodes | 102 | MERGE→264 | Descriptions + clear-re-read behaviour; DME 0x12-only today (`engine_codes_worker.c:56-64`) |
| MhdMaps (MHD+ Suite) | 103 | DROP | MHDLive read-back wins; one tune app total |
| ShiftDeck | 104 | KEEP-base→261 | 6,000-8,000 range fits S63 |
| Bootmod3Suite | 111 | DROP | CalgonDD BM3 safer pattern wins |
| XDriveControl | 112 | EXCLUDE v1 | DSC write, G30 DSC_G11/LMV not enabled upstream (`docs/audit.md` §5); §5.8 |
| WarmDeck | 115 | MERGE→262 | Read-only-while-open discipline kept |
| MgFlasher | 116 | DROP | CalgonDD MGFlasher superset wins |
| HybridDeck | 117 | DROP | Not a PHEV |
| LaunchDeck | 120 | DROP | MLaunch richer; Ready state ported |
| DPFDeck | 123 | DROP | Petrol car |
| RoadJet | 217 | KEEP-optional→270 | Unique, ≤8 km/h gated (`CHANGELOG.md:5`) |
| BEAMer | 218 | DROP | MStrobe richer/F90-mapped; per-step speed check copied as behaviour |
| DeckAppearance | 243 | DROP | Second accent owner barred (§5.6); collides MStrobe |
| SportDeck | 244 | KEEP→269 | Unique read-only; signal availability UNVERIFIED on S63/G30 |
| WiredCarPlay | 245 | EXCLUDE | Needs activated factory CarPlay; cluster/HUD contention with kombi-player |
| CarPlayDeck (no manifest; `carplay.go`) | — | EXCLUDE | PolyForm parts + HUD nav sender; PASS-CLUSTER failing |
| Wired Android Auto (`projection.go`) | — | EXCLUDE | Second AA path next to NBT-AAD — forbidden |
| HUD Gauges (retired v0.7.18) | — | DROP | Upstream-retired (`CHANGELOG.md:33`); unavailable with NBT-AAD even stopped |
| Trio Collector (PC-side) | — | DROP | SaveDiag/Pull diagnostics covers evidence path |
| ExhaustFlap/AppUpdates/ID6AirPlayLab (legacy replaced menus) | 120/121/230 | DROP | Retired upstream; 230 contested territory |

Full-screen bundle (16): ID6LibraryLab 229 → concept only, reserved 273
(Updates) + renderer lessons; ID6FullBoostDeck 231, ShiftDeck 232,
MhdMaps 233, EngineCodes 234, RoadJet 235, BEAMer 236, LaunchDeck 237,
WarmDeck 238, Bootmod3Suite 239, MgFlasher 240, XDriveControl 241,
HybridDeck 242, SportDeck 246, DPFDeck 247, DeckAppearance 248 →
**all DROP as separate entries**: v1 is one entry per function (standard
or full-screen presentation chosen per app by UI team, not both).
This also removes collisions 246/247/248 at the source. Full-screen
renderer itself is controller-only upstream (§1) — MDeck FS pages get
OwlDrive-pattern touch keys regardless of renderer lineage.

EntryNav2 (12, early beta): BoostDeck 100, EngineCodes 102, Bm3Maps 103,
ShiftDeck 104, MhdMaps 105, XDriveControl 112, WarmDeck 115, MgFlasher
116, HybridDeck 117, LaunchDeck 120, RoadJet 217, BEAMer 218 →
**all DROP**: wrong head unit (F90 is HU_NBT2), `CHANGELOG.md:20,29`.

### 4.3 OwlDrive v2.34 (13 entries, MIT) — design adopted, suite not co-installed

Source: `installer/apps.json`, `apps/*/*.manifest`. No connector in
243-248; XDriveOwl 112 collides XDriveControl. Loopback 42880/42881
collide CalgonDD Airplay status / MTemps screen-control
(`src/diagbridge.c:43`, `src/hsfz_core.c:187,308`; addendum §6).
Framework pair Y21432J/T21424I; W20204I early-beta in its own installer.

| App | Conn | Verdict | Reason |
|---|---|---|---|
| HealthOwl | 109 | MERGE-design→264 | Scan core/lessons adopted, rebuilt to F90 registry (§5.4); not co-installed |
| HealthOwlFS | 132 | MERGE-design→264 | Structured grid + touch key-row pattern adopted |
| TuningOwl | 114 | WATCH phase-2 | New capability; S63 scaling unproven, twin-DME broken (§5.2/5.3) |
| TuningOwlFS | 131 | WATCH phase-2 | As above; DID-probe concept adopted for gateway gate |
| XDriveOwl | 112 | EXCLUDE write v1; display WATCH | Best gating seen, still DSC write on faulting car (§5.8) |
| XDriveOwlFS | 133 | WATCH | Display-only; split % estimate + 8HP50 table unverified for F90 |
| SportOwl / FS | 127/134 | DROP | Duplicates 260+269; scalings kept as cross-check |
| TrackOwl / FS | 128/135 | DROP | Duplicates 260; tape UI design reference only |
| EngineOwlFS | 136 | DROP | Duplicates 260/261 |
| LaunchOwl | 121 | DROP | MLaunch richer |
| ExhaustOwl | 118 | DROP | Ungated single-DME `2F 60FD`, no hand-back (§5.8) |

## 5. F90 improvements over all three upstreams (implementable spec)

### 5.1 Twin-DME bank-balance boost (260 Gauges) — new

No upstream shows both banks: BoostDeck/MBoost poll one DME (which one is
signal-table dependent; iDriveDeck `f150_table.h:51,77` knows both F90
DMEs at index 0x0F2460 but gauge rows are per-SGBD, not per-bank display);
OwlDrive is 0x12-only except knock 5-8 (§5.3).

Spec:
- Poll `22 4205` (boost abs) on **both** 0x12 and 0x13, interleaved in
  one scheduler under the 42861 lease; ambient from `22 4201` per bank if
  it answers, else one shared ambient labelled with its source DME.
  Gauge boost = per-bank (abs − ambient); headline number = **lower**
  bank (never average, never max — averaging hides a weak bank).
- Display: twin bars R/L + delta readout; delta alert threshold is
  **UNVERIFIED** until baseline logs from this car exist — ship delta as
  information, alert disabled until the maintainer-approved threshold from data.
- Freshness per bank: stale (>3 s class, tune from logs) greys that bank
  only; one DME silent = explicit fault state ("DME left 0x13 no
  answer"), headline frozen/greyed, never single-DME fallback presented
  as whole-engine.
- Rate budget: bank pair counts as one gauge slot in the collector
  budget; if lease contention forces rate down, both banks slow together
  (no bank starvation). Mock-gateway tests: both answer / one silent /
  one stale / delta large / ambient missing.
- Same per-bank treatment later for any bank-specific channel added
  (rail, AFR, oil pressure) once §5.2 validates it; vehicle-level
  channels (RPM/speed) shown once, source DME named in debug log,
  disagreement = finding (`docs/f90-profile.md` §3.1).

### 5.2 S63 DID scaling verification plan (vs ProTool)

Corroborated ≠ proven. Exactly two scalings agree across independent-ish
codebases, and both derive from SGBD research, not F90 car reads:
iDriveDeck `dme_signal_table.h:1-6` states none of its rows has been read
on a car except the dme8ff_r reference in `gauge_core.c`.

| DID | Quantity | Scaling candidates | Status |
|---|---|---|---|
| 4205 | Boost abs | iDD dme8ff_l/r: raw×2/256 kPa (`dme_signal_table.h:34-35`) = raw/128 kPa; OwlDrive raw×20/256 hPa (`tuning_data.c:62`) — identical | **Corroborated**, F90-unproven |
| 586F | Oil pressure | iDD raw×0.001 bar; OwlDrive s16 hPa (`tuning_data.c:182`, /10 → cbar) — identical | **Corroborated**, F90-unproven; signedness differs in form (iDD unsigned slot, Owl s16) — verify sign handling at low pressure |
| 4201 | Ambient | iDD raw/256 kPa | Unproven |
| 5889 | AFR/lambda | iDD raw×16/65536 | Unproven; OwlDrive uses 5640/4704 instead — conflict to resolve |
| 5640 / 4704 | AFR act/tgt | Owl raw×1470/4096 (`tuning_data.c` fast_apply) | Unproven |
| 4A49 | Timing | iDD s16/10 | Unproven; Owl uses 4000-block + 59FD target |
| 580F | Intake temp | iDD raw×0.75−48 | Unproven |
| 56D7 | Rail pressure | iDD raw×0.02 bar | Unproven; Owl uses 5658/56C1 raw/5 dbar — conflict |
| 5658 / 56C1 | Rail act/tgt | Owl raw/5 dbar | Unproven |
| 4300 | Coolant | iDD s16×0.1−273.14 (2-byte); S55 car-verified 1-byte raw×0.75−48 (`dme_signal_table.h` s55 comment) | Unproven + length trap: accept only validated length |
| 4AB0 | Boost target | Owl raw×10/256 hPa | Unproven |
| 554A | Knock retard | Owl raw = ddeg | Unproven |
| 5717 | Torque | Owl raw = deci-Nm, one DME | Unproven; bank-vs-total unknown — poisons power/xDrive estimates |
| 5822 / 4402 | Oil temp | Owl u8 raw−60 / fallback u16×0.75−48 | Unproven; fallback must never silently substitute |
| 4436 | Oil pressure fallback | Owl (raw−1013)/10 cbar | Unproven; same rule |
| 4310 | Coolant target | Owl raw/10 | Unproven |
| 59FD | Timing target | Owl s8×15/2 ddeg | Unproven |
| 4000 block | Omnibus offsets (rpm@6/2, IAT@14, coolant@15, timing@17, torque@23, batt@25, knock@31+4n) | OwlDrive B58-proven (`tuning_data.c:144-160`) | Unproven on S63; layout_ok anchor (batt sane + rpm = OBD 01 0C) adopted as live check |
| MIS_DID 4B23-25,4B30-34 | Misfire counters | OwlDrive | Unproven + wrong-DME bug (§5.3) |
| DA12 / DA2E / DBE1 / DBDF / DAD6 | EGS temp / gear-Park / DSC xDrive / brake pads / BDC voltage | various | DAD6 PROVEN-F90 (MLights, profile §3.2); rest unproven on F90 (DA2E Park encoding is MStrobe gate input — verify first, §5.5) |

Verification protocol (parked, charger, PASS-SCAN first for on-HU reads;
external ENET reads may run before):
1. Capture raw DID replies from **both** DMEs + simultaneous ProTool live
   values (which ProTool channels exist for S63 is **UNVERIFIED** — record
   channel names from the maintainer's ProTool, never invent) at ≥2 states per
   quantity: cold idle / warm idle / raised rpm parked; boost/rail/AFR
   additionally need load — dyno/road log with passenger logging, or stay
   unproven. No public-road full-load testing for a gauge.
2. Accept a scaling only if decoded value tracks ProTool within a
   pre-registered tolerance at all states on both banks; record raw hex,
   decoded, ProTool value, state, timestamp in a fixtures file that
   becomes host-test data.
3. Conflicting DIDs (5889 vs 5640, 56D7 vs 5658): the one that tracks
   wins; loser is removed from the F90 table, not kept as silent fallback.
4. Until accepted: UI shows raw + "unverified scaling" or blank
   (profile §3.2 polling rule); plausibility bounds from iDD slots kept
   as sanity gates only.
5. Mode 01 PIDs: 56 answered on this car (MCoding); bank attribution +
   two-state check per PID before presenting as verified.

### 5.3 OwlDrive cyl 5-8 misfire wrong-DME — fix spec (phase-2 Tuning)

Bug, source-verified: `rd16()` hardwires `DME` 0x12
(`src/tuning_data.c:26-31`); misfire loop reads all `MIS_DID[0..7]`
(`:44`) through it (`:215`), so cylinders 5-8 ask bank 1. Only knock
5-8 correctly reads DME2 0x13 omnibus (`:163`), knock page / speed 0 only.
Fix: parameterise every read helper by target ECU (`rd16(fd, ecu, did)`);
cyl 1-4 → 0x12, cyl 5-8 → 0x13 with per-bank DID lists (do not assume
same DID numbers per bank until §5.2 capture proves); `cyl_absent`
inference disabled on V8 (a silent bank is a fault, not a 4-cylinder);
mock test with distinct per-bank counters must fail on upstream code and
pass on fixed code. Same parameterisation applies to all FAST_DID/oil/
target reads before any Tuning page ships — whole-engine labels on
0x12-only values are barred.

### 5.4 Fault codes (264): corrected registry, selective scan, no learned-skip

- Registry: `docs/f90-ecu-registry.json` — 36 ECUs, 17 quick, groups
  powertrain 6 / chassis 3 / body 5 / infotainment 6 / driver_assist 9 /
  comfort 7, KAFAS `0x5D` corrected from `0x50` (MCoding 36/36 +
  OwlDrive `health_units.h:18` 0x5D KAFAS + profile §4.1). All 36 are in
  OwlDrive's 76 candidates (verified §7) — but MDeck asks the 36, not 76.
- Selective scan (DreckSoft issue-#34 point, profile §4.3): Quick-17 /
  Full-36 / Group / Single-ECU (each DME alone) / Faulty-only re-scan.
  Progress "23/36", BACK cancels, partial labelled partial, faulty first,
  no-answer listed separately from OK.
- Per ECU read-only: `3E 00`, `19 02 0C` (ISTA mask; OwlDrive `19 02 AF`
  at `health_data.c:187` is detail/debug only), ident
  F187/F18C/F101/F197 on detail page, VIN masked/local only (OwlDrive
  shows VIN unmasked — rejected). Raw 6-hex + status bits; descriptions
  only from user-imported files (OwlDrive `dtc_<AA>.txt` mechanism
  adopted, zero text files shipped). iDriveDeck bundled descriptions:
  provenance gediz/bmw-unified-db (`dme_descriptions.h:5`), licence
  **UNVERIFIED** — do not bundle until cleared.
- **Learned-skip explicitly REJECTED**: OwlDrive `units.prefs` marks a
  unit not-fitted after 2 silent scans (≥5 others answering) and skips
  it forever (`health_data.c:20-29,60`). On this car (HU CAN in doubt,
  unknown filter box) two bad scans would hide real ECUs from the
  evidence tool. MDeck: every selected ECU asked every scan; silence =
  "did not answer — retry"; refusal counts as present (kept from
  OwlDrive); ≥5-answered guard kept as reporting logic only.
- Transport: direct HSFZ under 42861 lease, held whole scan and labelled
  ("Diagnostics busy" for others, no queueing — OwlDrive pattern);
  tunnel/diagbridge NOT ported (MOST contention, 42880 clash);
  0x78 extends deadline repeatedly (OwlDrive fixed deadline rejected);
  late replies dropped (v2.28 lesson); one retry with longer budget.
- Clear: v1 DME-only (each bank separately confirmed), parked, ignition
  on, engine off, explicit confirm, re-read and report remaining
  (EngineCodes behaviour, `CHANGELOG.md` v0.7.5-rc2: possibly-delivered
  clear never retransmitted). No all-ECU clear until scan proven.

### 5.5 MStrobe (265): gates compiled in + FLM01/BDC corrections

- Build with `MSTROBE_GATES=1` (upstream default 0, owner track-test
  request: `mstrobe_worker.c:78-84`, `mstrobe.cpp:22-25`); **no track
  bypass in F90 profile** (upstream `--track` skip removed/disabled).
  Gate = `parking_status()` (`mstrobe_worker.c:206-214`: EGS 0x18
  `22 DA2E` gear + DME 0x12 OBD speed) before run **and before every
  step** (`:245`, `:1295`); unconfirmed = no play, fail closed.
  DA2E Park encoding must be verified on this F90 first (OwlDrive
  v2.24: Park check had to match dev car's gearbox report; second-witness
  DME selector check adopted). Speed witness: also accept 0x13 if 0x12
  silent? No — silent DME is a fault state; gate fails.
- FLM01 corrections (MLights PROVEN-F90 externally, profile §5; on-HU
  untested): upstream LED path sends FLM02 timed DID `2E D6 DC`
  (`mstrobe_worker.c` led_set) which FLM01 **refuses** — replace with
  FLM01 routine: `10 03` per side, `31 01 30 00` + 12×(`32 <PWM>`)
  whole-frame state, stop `31 02 30 00`, keepalive `3E 80` ~1.5 s.
  Channel→lamp map incomplete (ch10/11 unreachable upstream in Boring
  Lights; do not copy): whole-side control labelled as such until the maintainer's
  mapping session names all 12/side. Probe `22 D7 A7` silence = FLM01;
  long reply = FLM02, routine must not run.
- BDC corrections: timed `2E D5 42 00 <fn> <ticks BE>` (10 ms; end early
  ticks=1, never 0); front fogs 0x08 not fitted; front indicators are
  NOT timed functions (0x06/0x07 → NRC 0x31); held outputs
  `2F 45 01 03 <out> <100>` with front-indicator outputs 0x0D/0x0E
  **virtual** (accepted, nothing lights) → drive FLM01 side + mirror
  outputs 0x10/0x11 (work); per-side beam = FLM only (BDC timed
  0x03/0x05 lights both sides — the MLights v0.2.0 bug); rear
  indicators 0x20/0x21 work; namespace trap timed-0x10/0x11 (parking
  light) vs held-0x10/0x11 (mirrors) kept separate in code/UI.
- Hand-back: bulk `2F 45 01 00 FE` refused on BDC_G11 (`7F 2F 13`) —
  per-output `2F 45 01 00 <out> 00` first form; STOP = end timed →
  hand back each output → stop FLM routines → `10 01`; verify zero held
  outputs; exit/step-aside/background = STOP; never auto-resume.
  Refusal (`7F 31 22` conditions) reported honestly, never shown as ON.
  Dipped beam never flashed (upstream rule kept).

### 5.6 MTools sole accent owner (266)

DeckAppearance dropped; installer refuses any second accent writer.
Merged apps read MTools accent: extend `accent-apps.map`
(`source/native/plugin/accent-apps.map`, currently CalgonDD packs) to
merged set; iDriveDeck apps' own palette path (`deck_accent.h`) removed/
disabled in merged build. Factory files backed up first, writes checked,
3-failed-boots auto-revert, uninstall restores factory colour. One
Restart-iDrive entry (in MTools), parked only.

### 5.7 Tune-app decision tree (272) — vendor unknown, do not assume

the maintainer's car has a tune (custom exhaust/downpipes context); vendor
**unknown**. No tune app installed until identified. Identification is
read-only first (tune-question pages in BM3/MGFlasher/MHDLive already
gate before sending; MHDLive read-back tiles; installer confirmation
tick, CalgonDD `tuneApps` mutual exclusion `install.go` ~1232+):

1. the maintainer identifies vendor from purchase/flash records → install matching
   app only: MHD → MHDLive; bootmod3 CustomROM → BM3; MG Flasher
   7.3-7.3.4 → MGFlasher. Other vendor / stock → **no tune app**;
   exhaust flap (if wanted) via 264's gated flap only (§5.8).
2. Unknown + the maintainer wants identification help: read-only probe page
   (DID-probe concept) + Pull diagnostics; **never** trial-send map/flap
   commands to see what sticks. BM3/MGFlasher untested on any car in
   survey; MHDLive read-back is the safest identification surface.
3. Exactly one tune app enforced by installer across all three vendors
   (extend upstream BM3⊥MGFlasher to MHD too); flap ownership interlock
   with 264 (one flap owner at a time).
4. Every change: confirm page → send once → read-back → report actual;
   parked for map changes; burbles/antilag/ethanol/valet labelled with
   their risks; unofficial/trademark notices retained.

### 5.8 Exhaust flap + xDrive: excluded-or-gated rationale

- **Exhaust flap**: OwlDrive ExhaustOwl dropped (ungated, 0x12-only,
  no hand-back). MCodes flap pattern is the only candidate: parked-only,
  confirm, hand back to auto on page exit, re-send interval disclosed,
  both DMEs addressed (CalgonDD `collector.c:648-660` twin-flap handling
  exists; S63TU command itself **untested**). V1 ruling: tile hidden
  until a deliberate parked test with diagnostics pulled verifies S63
  flap command on both banks, or a confirmed tune app owns the flap.
  One flap owner total.
- **xDrive RWD switch**: EXCLUDED v1 both implementations. OwlDrive
  gating is best-in-class (confirm, speed-0 + Park two-witness,
  capability read `22 DBE1`, NRC 0x21 retry, read-back, auto-restore
  next ignition; `src/xdrive_g30.c:4-9`) and is the pattern to copy
  **if** revisited — but: DSC_G11 (F90 M xDrive) mechanism unproven
  (dev car G30 non-M), iDriveDeck notes G-series DSC needs engine off
  while OwlDrive dev car allowed running (F90 behaviour unknown),
  unknown CAN box, PASS-SCAN not yet passed. Read-only torque-split
  display = phase-2 WATCH after A155 scaling + ratio-table validation
  (8HP50 table unverified for F90 gearbox). Revisit only as deliberate
  parked experiment after fault picture clears, HSFZ only, the maintainer's
  explicit go-ahead.

### 5.9 Edge cases pressure-tested against this manifest

| Edge case | Manifest behaviour |
|---|---|
| NBT-AAD active (AA navigating, kombi-player faulting) | No MOST diagnostics, no cluster/HUD senders, lease foreground-only; gauges/scan use HSFZ; DisplaySink baseline pulled before/after install, change = rollback suspect |
| Gateway busy (another app/external tool holds lease) | Wait ≤3 s class then "Diagnostics busy. Try again", no queueing, no fighting; scan holds lease labelled; external ENET tool during HU scan barred by UI warning |
| Silent ECU(s) incl. KAFAS timeout, one DME silent | Asked every scan, "did not answer", faulty-only re-scan offered; one-DME-silent = fault state everywhere, no single-bank fallback, MStrobe gate fails closed |
| Tune vendor unknown | 272 slot empty; no trial sends; flap tile hidden (§5.7/5.8) |
| AirPlay GPL boundary | Receiver separate program/process, source + GPL/LGPL notices shipped with binary, never linked into MIT workers; dropping 271 removes GPL entirely; the maintainer decides opt-in |
| HU cannot reach gateway (PASS-SCAN fail) | No car install; suite stays PC/emulator; probe diff is the diagnostic product (profile §6.4) |
| Connector clash with foreign plugin on car | Installer inventory first, abort naming folder, before any change; 260+ block avoids all three suites |
| Accent file corrupt / boot loop | Factory backup + 3-failed-boots auto-revert; uninstall restores |
| Low voltage / sleep mid-scan | Abort cleanly, partial labelled partial; voltage checked before/during (BDC DAD6) |
| Touch tap during driving on write page | Gates are state-based (Park+speed-0), not input-based; tap cannot bypass; driving screens have no arming targets |
| Reverse/PDC/other screen during MStrobe or scan | Step-aside = STOP for MStrobe (hand-back, never auto-resume, §5.5); scan pauses/aborts labelled partial, lease released (QA addition) |
| Ignition off / HU reboot mid-scan or mid-write | Scan result discarded or labelled partial, never presented complete; writes are single-send + read-back, no retransmit of a possibly-delivered command; MStrobe outputs rely on timed expiry + hand-back on next start check (QA addition) |
| Corrupt/foreign settings file after migration | Per-app settings validated, bad file quarantined to backup and defaults loaded; never crash-loop the plugin (QA addition) |


## 6. Changelog / commit archaeology — scope and limits

Read in full: iDriveDeck `CHANGELOG.md` (93 lines, v0.7.20 back to early
beta), OwlDrive `CHANGELOG.md` (187 lines, v2.34 back to v1.00).
CalgonDD has **no CHANGELOG.md** in clone — history is README (492 lines)
+ commit subjects/tags v1.4.0-v1.8.9. Clones are shallow: 51 (CalgonDD) /
63 (iDriveDeck) / 31 (OwlDrive) commits reachable; archaeology beyond
that depth is **UNVERIFIED** here. Key evidence used is cited inline
(§0 table): W20204I addition, framework-hash gating, worker/RHMI split,
lease/wait behaviour, 1440x540 layouts, OwlDrive touch v2.23, late-reply
v2.28, action-ID collisions v2.32 + CalgonDD `fda27ae`, installer lock
fixes `56a647f`/`d42c09e`, empty-folder recovery, HUD retirement.
Reuse ruling: plugin/manifest/connector model, lease, installer
transaction, profile gating, step-aside, accent revert, mock tests are
adopted as-is; new code only for twin-DME, registry scan, FLM01,
dedupe/renumber, touch key-rows on CalgonDD/iDriveDeck FS pages, UI.

## 7. Triple-check record (checks 1 and 2; check 3 = independent QA)

Check 1 = claim vs phase-1 docs + pinned clone source (plain-text only,
nothing executed). Check 2 = cross-check vs other upstreams' actual
behaviour/manifests.

| Claim | Check 1 (source) | Check 2 (cross-build) |
|---|---|---|
| CalgonDD 15 apps + connectors | Manifests parsed: 105,224-228,243,244,246-252; install.go apps table | Collisions vs iDriveDeck manifests 243/244/246/247/248 confirmed both sides |
| iDriveDeck standard 15 + WiredCarPlay 245 + FS 16 + EntryNav 12 | install.go:283-321 + manifest dirs parsed (100-248) | OwlDrive 112 = XDriveControl 112; no Owl id in 243-248 |
| OwlDrive 13 apps | apps.json + manifests 109-136 parsed | 42880/42881 clash vs CalgonDD (addendum §6, diagbridge.c:43) |
| 260+ block clean | Maxima 252/248/136 across all manifest dirs | Foreign car plugins still UNVERIFIED — inventory gate kept |
| W20204I=V20153I pair | installer-profiles.json identical in both clones (diff clean), W20204I present | OwlDrive installer calls W20204I early-beta (addendum §6) — design-only adoption |
| Lease 42861/500 ms shared | diagnostic_lease.h:12 both suites; gw_lease.h:18 OwlDrive | Wire-compatible per addendum §3 |
| MStrobe gates off upstream | mstrobe_worker.c:83-84, parking_status:206, per-step:245 | BEAMer 8 km/h per-step (CHANGELOG:5) as floor; OwlDrive Park two-witness v2.24 |
| FLM02 D6DC refused on FLM01 | led_set sends 2E D6 DC (mstrobe_worker.c) | MLights PROVEN-F90 refusal + FLM01 routine (profile §5.1) |
| MCodes/EngineCodes DME-only | collector.c:823-824; engine_codes_worker.c:56-64 | Health Owl multi-ECU is the only full-scan design (health_data.c) |
| Learned-skip 2 scans | health_data.c:20-29,60 | Rejected vs profile no-answer rule + KAFAS lesson |
| KAFAS 0x5D | health_units.h:18; registry JSON correction applied, 36 unique, 17 quick, groups 6/3/5/6/9/7 recomputed | MCoding 36/36 (profile §4.1); all 36 in OwlDrive 76 (set-checked) |
| 4205/586F corroborated only | dme_signal_table.h:34-35 vs tuning_data.c:62,182 arithmetic identical | Header dme_signal_table.h:1-6: not car-read — corroborated ≠ proven |
| Misfire cyl5-8 wrong DME | tuning_data.c:26-31 rd16 hardwires 0x12; :44 MIS_DID; :215 loop; knock DME2 :163 | No equivalent bug claimed in other suites; fix spec §5.3 |
| Touch: Owl FS proven, Calgon/iDD FS controller-only | Owl CHANGELOG v2.23 + fs_screens.c:41-44; grep found no touch handler in Calgon dash/iDD fullscreen | RHMI native touch UNVERIFIED all three — flagged, not asserted |
| Licences | CalgonDD LICENSE MIT; iDriveDeck source/LICENSE MIT, root LICENSE absent (ls); OwlDrive LICENSE MIT DDS | GPL AirPlay + PolyForm notices in third-party/Licenses dirs (audit §6) |
| Tune apps mutual exclusion | CalgonDD tuneApps install.go; BM3/MGFlasher confirm tick | iDriveDeck equivalents dropped; MHD added to exclusion |

## 8. UNVERIFIED / open decisions for the maintainer

UNVERIFIED (never stated as fact above): RHMI native touch on W20204I;
swipe/drag through invisible buttons; SportDeck S63/G30 signals;
ProTool S63 live-channel names; every DID scaling except corroborated
4205/586F (and those F90-unproven); DA2E Park encoding on this F90;
S63 exhaust-flap command; DSC_G11 DBE1 behaviour; A155/ratio table;
iDriveDeck DTC-description data licence; M Memory clone evidence;
car-resident foreign connector inventory; live framework hashes on car;
BoostDeck-vs-MBoost signal diff; delta-alert threshold; history beyond
shallow-clone depth.

Open decisions: (1) tune vendor identification route (§5.7);
(2) AirPlay opt-in vs drop GPL component; (3) RoadJet optional in/out;
(4) MStrobe parked-test go-ahead after PASS-SCAN; (5) entry names/UI
(team 2); (6) Health-Owl-only co-install experiment — recommended skip
(addendum §8); (7) exhaust-flap parked verification vs leave hidden.

## Phase 9 update (2026-12-14, the maintainer direction: build, not read-only)
Native write-capable workers for 260-269 + 272 are built and
mock-tested on PC (`docs/phase9-native-workers.md`): fault clear
(per-ECU, full upstream sequence), exhaust flap (probe-resolved
variant, twin-DME, hand-back always), MStrobe actuation (gate per
step, STOP hand-back), MTools accent/effects/restart, MService CBS
reset + history writes, xDrive DBE1 switch (capability, busy-retry,
read-back, restore always), tune-slot interlocks. This supersedes
the v1 read-only/excluded rulings for flap (5.8), xDrive (5.8) and
CBS reset (267) as *built logic*; car-proven status is unchanged
(nothing ran on the car, PASS-SCAN + DA2E/FLM01/flap/DSC/CBS captures
still gate any install). Confirm + Park/speed-0 interlocks retained.
