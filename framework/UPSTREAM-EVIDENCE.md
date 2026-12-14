# Upstream evidence — mechanisms adopted, not reinvented

the maintainer direction 2026-12-13 21:02: learn from changelogs/code changes first;
new code only for F90 gaps (twin DME, 36-ECU registry, FLM01, dedupe,
renumbering). Pins: CalgonDD `e1c34a2` (v1.8.9 line), iDriveDeck
`9c947a5` (v0.7.20), OwlDrive `13c2ecd` (v2.34). All MIT cores; AirPlay
GPL-3 separate; NBT-AAD PolyForm notice-only.

## How apps run on ID6 (all three, same lineage)
- Plugin folder `/var/opt/hmi/data/ID5/Plugins/<Name>/`, XML manifest,
  Etch `pluginAppConnector` numeric ID, `autoStart yes` (audit §3).
  iDriveDeck v0.7.5-rc6 adopted the standalone QNX worker + RHMI plugin
  layout (Andreas Boehm PR #109) that CalgonDD/OwlDrive inherit.
- Desktop Go installer over SSH: inventory → connector check → lock →
  backup → stage → publish. CalgonDD `install.go:1292 checkConnectors`
  "refuses when another plugin already uses the connector";
  `install.go:1313` exact refusal string, also in both shipped exes.
  iDriveDeck `install.go:395 checkConnectors`, `easy.go:236
  checkConnectorsReplacing`. Neither deletes the other suite.
- Install-lock failure history: CalgonDD `d42c09e` "fix stuck install
  lock", `56a647f` "release the install lock before the best-effort
  steps (issue 19)", `0334ce7` upload time ∝ size. iDriveDeck v0.7.19
  "recovers from empty managed plugin folders left behind after a reset";
  v0.7.18 "backs up and replaces previously installed managed menus".
- Firmware/framework-pair gating: iDriveDeck v0.7.5-rc1 "adds W20204I";
  v0.7.6 "qualifies firmware variants by two matching framework hashes";
  W20204I maps to the V20153I pair in both `installer-profiles.json`
  (line 79) and both exes. OwlDrive pair is Y21432J/T21424I and refuses
  W20204I without `--allow-other-framework` (early beta) — MDeck does
  not offer that escape hatch on the F90 profile.
- Gateway lease 127.0.0.1:42861 UDP bind-as-mutex, 1-byte waiting nudge,
  500 ms lease / 140 ms minimum / 300 ms retry identical in all three
  (`diagnostic_lease.h` ×2, `gw_lease.h`); yield 350 ms CalgonDD vs
  165 ms iDriveDeck/OwlDrive. CalgonDD `test_upstream_ports.py` keeps
  42861 shared deliberately. OwlDrive one-shot `gw_reserve` = busy
  report, no queueing (adopted for full scan).
- Collector discipline: OwlDrive v2.17 "menu-page apps no longer read in
  the background… reads only while its page is open"; v2.19 failed
  request skipped 30 s; v2.27 blank-value retry 1.5 s; v2.30 keep link
  while it answers. WarmDeck read-while-open (merge-plan). MDeck:
  foreground-only shared collector.
- Scan: OwlDrive v2.20 Health Primary 12/Full 76; v2.28 late answers
  dropped, fault reads wait longer, refusal counts as fitted, "not
  fitted" only after two silent scans — MDeck adopts late-drop +
  refusal logic, **rejects** learned suppression (F90 profile rule) and
  the 76-candidate list (36-ECU registry instead), rejects MOST tunnel
  (`diagbridge` 42880/42881, tunnel-first v2.17) for NBT-AAD coexistence.
- Crash/recovery: CalgonDD `e1c34a2` AirPlay quality-change crash fix +
  test; `abcf4e7` v1.8.7 accent re-apply never resurrects old screen;
  `6cab6bd` faster app opening (lazy packs, 100 ms show delay);
  iDriveDeck v0.7.20 MOST DSI client kept alive until stop returns;
  OwlDrive v2.29 controller-dead after page drop — stop no longer waits
  a whole read round (adopted as step-aside-immediately).
- Action-ID collisions kill buttons: OwlDrive v2.32 Change buttons
  shared IDs with value texts; CalgonDD `fda27ae` MStrobe pattern
  actions 50/51/60-63 "never reached the plugin on a BDC car",
  generator+test refuse shared numbers; `706e8d3` action 9091.
  MDeck `input.KeyRow` refuses duplicate action IDs at construction.
- Twin-DME precedent: CalgonDD `ecce3b2` "V8/V12 cars get every flap
  command on the second DME (0x13) too"; OwlDrive v2.22 V8 knock 5-8
  from second unit, "from BMW's files only: no V8 car has run it yet".
  MDeck treats 0x12/0x13 as separate ECUs everywhere, always.
- 1440×540: iDriveDeck panels 800×480…1920×720 (`entrynav_test.go:107`),
  full-screen gated to 1440×540/1920×720 (`install.go:567`); CalgonDD
  `37bdecb` read iDrive layer size, fill wide screens; OwlDrive v2.16
  full-screen takes screen size from installer, not assumed 1440×540.

## Touch (the maintainer direction 21:02)
- Menu-page apps: no touch code in any tree — RHMI models get controller
  focus+press and tap from the HMI as the same action. Touch is free
  only where model and picture agree.
- Both installers detect touch coding: `display.go` regex
  `#Coded is: …touch_screen` → "Touch coded for factory CarPlay. Tap
  behavior in the gauge menus needs a parked check." Unknown →
  "Use the iDrive controller to navigate." (identical strings both
  trees). MDeck plan builder emits the same warnings.
- Full-screen drawn picture: OwlDrive v2.23 (commit `aa94cc2`,
  car-tested 2026-12-08) invisible RHMI buttons under drawn keys, fixed
  centred slot row x316..1124 (BMW frame <x180; emulator taps >~x1140
  reach no button, `fs_screens.c`), slot i = key i every page, one focus
  index, "controller unchanged". Adopted verbatim as geometry rules in
  `mdeck/input.py`.
- Key-row height decision (cycle 3): the row stays 36 px
  (y494..530), the only upstream-proven drawn-key/invisible-button
  geometry above. The design mocks' ≥76 px target rule has no
  tap-delivery evidence; a 76 px drawn key over a 36 px button is a
  dead band. Revisit only with parked/emulator proof a ≥76 px
  invisible button receives taps across its full height.
- No swipe/scroll gesture handling exists upstream. MDeck swipe = focus
  move onto the same actions (new, host-tested, labelled as new).
- QA 3B spot-checks (15+, plain-text): lease constants/yield-retry_at,
  checkConnectors both installers, identical profiles + W20204I pair,
  OwlDrive v2.17/v2.20/v2.23/v2.28/v2.32 changelog, fs_screens.c key
  row x316..1124 h36, touch-coding strings both installers, HSFZ
  request [0xF4,ecu] in all three trees, diagbridge 42880/42881,
  --allow-other-framework, go 1.27.3 both go.mods, commits d42c09e/
  56a647f/fda27ae/ecce3b2/aa94cc2. Corrections: upstream XML weights
  CalgonDD 211-237 / iDriveDeck 206-252 / OwlDrive 197-216 (not
  224-237/197-214); applicationWeight higher-first, so MDeck weights
  descend with connector. Connector maxima 252/248/136 re-verified:
  260-274 collision-free vs all three suites.
- What breaks: action-ID collision (dead for both inputs), keys drawn
  outside tap-reach, focus highlight not synced after tap, touch coding
  absent. All covered by host tests except on-car tap verification
  (parked check, QNX remainder).
