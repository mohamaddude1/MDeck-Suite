# MDeck Suite — emulator-ready screen specs (Phase 5, Team 2 UI)

25 screens: 13 HU (1440x540) + 7 installer (1280x800) + 5 first-run
(1440x540). Renders in `design/*.png`, extra states in `design/states/`.
Geometry/targets: `src/layout.py`; mechanical checks: `src/check_ui.py`
(HU touch 18/18, installer 7/7, dims 26/26 incl. hero-car, night contrast 36/36,
focus 25/25, state focus 99/99 (+6 redirect, 20 N/A = 125 cells),
day contrast 36/36, state dims 38/38, hero band PASS, grid PASS, focus-pixel 50/50, font-floor PASS, terminology/gallery PASS, self-test PASS).
Framework GAP contracts: `BINDING-CONTRACTS.md`; emulator script:
`EMULATOR-WALKTHROUGH.md` (generated from `layout.FOCUS`, 106 taps).
Focus orders below are generated from `layout.FOCUS`, the same data the
checker validates — spec and checker cannot drift.

Car: 1440x540 controller proven, touch designed-for but UNVERIFIED
beyond proven key row x316..1124 (Tap? everywhere below), one shared focus.
AirPlay is status-only; NBT-AAD foreign (Android Auto via NBTApps)
is **detection-only/status-only everywhere, never installed/updated/
removed/renumbered by MDeck, no second AA path, no HUD/cluster
sender**, never a toggle, never focusable, never tappable.
No BMW logos/photos/data; hero car is sourced PNGWing 2021 LCI
lineart, reference/personal-use only, out of bundles/export
(`HERO-LICENCE.md`); the maintainer's car is pre-LCI, likeness unverified
in-frame on 01/11/21/25. The programmatic drawn car is only the
fallback when that artwork is absent (see `hero-judgement/`).

## Global rules (every screen)

- **Freeze rule (upstream, adopted verbatim):** only a timer tick writes
  to the screen, a few writes per tick, never from a button/page/focus
  handler. Handlers set pending flags/state only. Tick 100 ms, budget
  **3 writes/tick whole app**, unchanged values never re-sent (cache),
  round-robin so no value starves, next tick scheduled **after** this
  tick's writes. Settle 1500 ms after a page change before first write;
  quiet 400 ms after a press. No writes while unfocused/backgrounded;
  foreground app only polls. (CalgonDD `MBOOST_REDESIGN_GUIDE.md`:9-11,
  206-236, 310-316, 343-376; settle/quiet constants in CalgonDD
  `docs/superpowers/plans/2026-12-09-bm3-mgflasher.md`:21.)
- **Stale rule:** past a value's stale limit show `--`, never freeze the
  last number as live (CalgonDD guide:376). Limits: boost/bank 3 s
  (`BalanceConfig.stale_s`), strobe gate witness 2 s
  (`StrobeGate.gate_max_age_s`), clear gate 5 s / snapshot 120 s /
  confirm 60 s (`ClearFlow`). Peak marks dim when not live (OwlDrive
  v2.18). Keep last values only where labelled with age (scan results).
- **Input model (`framework/mdeck/input.py`):** one focus index, one
  dispatch. Tap? = focus + activate if touch works (ring follows
  finger; footer Tap? = touch UNVERIFIED, controller first);
  rotate moves
  focus, **clamped at both ends, no wrap** (`KeyRow.rotate`); Press =
  tap? equivalent (touch UNVERIFIED); BACK = one level / cancel, never
  destructive, never a
  dead end. Long-press is never the only path. Swipe is NOT
  advertised anywhere (Phase 18 Fix2 C18-02): 02/08 paging has no
  Prev/Next tap targets, so Rotate pages and Press acts on the
  centre card; no footer/body copy claims swipe. Framework
  `classify_swipe` thresholds (`SWIPE_MIN_PX=80`,
  `SWIPE_AXIS_RATIO=2.0`) stay a capability, not a UI claim.
  Design zone x180..1140 (inferred from frame occlusion x<180 and
  dead emulator taps >~x1140; NOT proven touch), targets ≥76x76,
  primaries ≥88 tall (HU); installer ≥64, primary ≥72. Proven key
  row x316..1124 only (one fixed 36px row); 49/92 HU targets extend
  outside it, distributed over the whole screen, not key-row slots.
  Key-row height conflict (36 px proven vs ≥76 px mock targets) and
  touch beyond the key row remain car/emulator-verify UNVERIFIED.
- **Focus/primary/selected (C11-03, Phase 12 R-CD-1):** blue outer
  ring = focus on every target. HU primary (01-13/21-25) = dark tile
  + blue left spine, NO blue fill: upstream DescFile buttons carry no
  fill/colour/primary attribute (blank image 58261 over dark pak
  tiles; 1,034 buttons audited) and MTools accent recolours knob-ring
  / Active-frame outlines only, so a filled HU primary would claim a
  render the shipped route does not produce. Installer blue fill =
  primary is PC-wizard-only language (14-20; exceptions: 16 Start
  locked, 17 Stop escape, 19 Restore destructive -- all dark).
  White inner outline (dark in day) + SELECTED tag = selected value.
  A focused installer filled primary also carries a white inner
  outline; focused HU primary carries the blue ring like any target.
  Consequential actions (Arm, Run first scan, Start install, Make
  backup, writes) are never default focus (`layout.NEVER_DEFAULT`).
  Rotate order is spatial reading order on every screen (row bands,
  then x; checker-enforced). Default-last only primary-right
  dialogs 21 Start / 22 Next / 25 Open Gauges (reverse detent
  reaches the secondary) and installer desktop screens (Tab wraps;
  clamped HU rotate does not apply to a PC wizard).
- **Semantic colour:** green = clear only inside a headline-labelled
  example result (mock rails/headlines/buttons are amber/example,
  never live-green), red = fault, amber =
  caution/gate/example, blue = accent/focus/primary only (OwlDrive v2.34: meaning
  colours withdrawn from decoration; tri-stripe/M Dark red is the one
  declared signature exception). One boost definition everywhere
  (OwlDrive v2.31): per-bank gauge = abs − ambient, headline = lower bank.
- **Units explicit (Phase 19):** every temperature reads degC
  (never a bare degree sign) and the bank delta reads psi,
  including rails, the 02/08 centre card and unknown (`--`)
  states; checker `unit_truth_issues` bans the bare forms in
  render sources + declared words.
- **Gates fail closed:** unknown/stale witness = blocked, reason shown
  on the button, element visible-disabled (never hidden) and
  explain-only: not focusable, so Press cannot reach it and no
  footer claims Press-explains (Phase 18 Fix2 C18-01); tap? on it
  explains, never activates. Destructive/
  clear never default focus, never one tap?/Press, confirm names the exact
  target/codes. Busy = plain words + try again, **no queueing**
  (gateway lease 127.0.0.1:42861).
- **Step-aside:** reverse/PDC/call/other screen stops scan (partial
  labelled, lease released) and STOPs strobe (hand-back, never
  auto-resume).

## Motion / transition spec

Simple and modern means almost no motion — the freeze rule forbids
per-frame screen writes, so animation is budgeted like data:

- Page change: instant swap after the 1500 ms settle; no slide/fade
  (a fade is a burst of writes). First draw is staged over ticks within
  budget, never a refresh-all burst (CalgonDD guide:353-354; MShift
  guide:130,221 first-draw freeze).
- Focus move: ring moves in one tick write. No focus animation.
- Value change: number + arc/bar in one write; hysteresis on step
  boundaries so a wobbling value does not write every tick (CalgonDD
  guide:286-287). No needle sweep animation.
- Progress: determinate bar/count stepping on tick; no spinner (a
  spinner is writes with no information). Busy screens say who/what.
- Warning entry/exit: one write, amber centre; **no full-screen flash**
  (shift-flash is an unproven freeze trigger, CalgonDD MSHIFT guide:199).
  Strobe patterns flash car lamps, never the screen.
- **Reduced motion:** the above already is the reduced-motion design.
  A reduced-motion setting additionally disables: peak-hold pulse (if
  any), preview transitions in Tools/onboarding, and any future
  decorative transition — with zero loss of information. Emulator
  toggle must produce identical state outcomes, only fewer writes.
- Motion budget proof for emulator: count writes/tick in every
  transition; any tick >3 writes or any handler-originated write fails.

## Night / day brightness spec

- **Night (default, shipped palette):** bg `#070A0F`, panel `#111721`,
  panel-focus `#17202D`, text `#F4F7FB`, muted `#A7B4C6`, dim
  `#8C9BAF`, accent `#3FA9F5`, ok `#35D99A`, fault `#FF7887`, warn
  `#FFB224`. Contrast 36/36 pairings pass (min 5.79:1 dim on
  panel-focus) -- palette-pair arithmetic, NOT rendered-legibility
  proof (C12-05): font floor 14px, decision points >=15px (footers,
  rails, button subs, status-only lines, cell sublabels, installer
  optional/risk + bundle rail), disabled labels muted with amber
  reason; glare/arm-length legibility UNVERIFIED, day switch TBD.
  No full-white fields; largest bright area is a gauge
  number. MDeck sets **no brightness of its own**: it follows iDrive
  display brightness, so night dimming stays the car's decision.
- **Day (glare palette, spec-ready):** bg `#E9EEF4`, panel `#FFFFFF`,
  panel-focus `#DBE8F6`, text `#0D1624`, muted `#344458`, dim
  `#46566A`, accent `#0054A8`, ok `#007448`, fault `#B21034`, warn
  `#8A3E00`, fault-fill `#FCE4E9`, warn-fill `#FCF0D6`. Same semantic
  roles, darker meaning colours for light backgrounds. Contrast
  re-checked mechanically: **day 36/36 pass, min 5.60:1** (day fault on panel-focus; day primary sub on accent 5.92:1, Phase 14 deeper day accent); (ok on
  panel-focus); installer primary button inverts to white label on
  accent (7.41:1) — white-on-accent is day-installer-only, night
  installer primary keeps dark label (7.75:1); HU primary label is
  text-on-panel2 in both palettes (no fill to invert). Renders: all 25 screens in day palette,
  `states/*-day.png` (01/02 hand-built, 03-25 palette-swap with
  identical geometry/text/focus), footer/tag "Day concept · switch
  trigger TBD" appended to the night truth footer, clock 10:43 ex. Hero asset is opaque inside its
  silhouette on both palettes: overlay details are alpha-composited
  over the paint in `src/hero.py` (cycle-1 direct draws punched the
  body alpha down and the white day panel showed through as a
  two-tone band; fixed cycle 2, checker samples the day door band
  against night as a regression).
- **Switch source UNVERIFIED:** no proven day/night signal on W20204I
  in upstream sources checked. Until verified: night palette always
  (safe default), day palette behind a manual Tools choice (future
  row, not in current geometry). If a signal is proven, switching is a
  whole-palette swap on a tick after settle, never per-element, and
  never mid-write/mid-scan. Accent (MTools) and palette (day/night)
  are separate axes: MTools owns accent colour in both modes.
- Installer day renders exist for palette parity (same tag, example
  values); the shipped installer is the PC CLI, not this wizard.

## State matrix (all 25 screens x 5 states)

● = behaviour spec'd below (rendered where a states/ PNG exists);
N/A = truly impossible, reason in per-screen section.

| Screen | Loading | Stale | Error | Busy | Gate-blocked |
|---|---|---|---|---|---|
| 01-launcher | ● | ● | ● | ● | N/A |
| 02-boost | ● | ● | ● | ● | N/A |
| 03-fullscan | ● | ● | ● | ● | N/A |
| 04-livedata | ● | ● | ● | ● | N/A |
| 05-settings | ● | ● | ● | ● | ● |
| 06-scan-progress | ● | ● | ● | ● | N/A |
| 07-fault-detail | ● | ● | ● | ● | ● |
| 08-boost-warning | ● | ● | ● | ● | N/A |
| 09-diagnostics-busy | N/A | N/A | ● | ● | N/A |
| 10-launch | ● | ● | ● | ● | ● |
| 11-strobe | ● | ● | ● | ● | ● |
| 12-service | ● | ● | ● | ● | ● |
| 13-updates | ● | ● | ● | ● | ● |
| 14-installer-inventory | ● | ● | ● | ● | ● |
| 15-installer-dryrun | ● | ● | ● | ● | ● |
| 16-installer-backup | ● | ● | ● | ● | ● |
| 17-installer-progress | ● | ● | ● | ● | ● |
| 18-installer-verify | ● | ● | ● | ● | ● |
| 19-installer-rollback | ● | ● | ● | ● | ● |
| 20-installer-gate | ● | N/A | ● | N/A | ● |
| 21-onboard-welcome | ● | ● | ● | N/A | N/A |
| 22-onboard-touch | N/A | N/A | ● | N/A | N/A |
| 23-onboard-scan | ● | ● | ● | ● | ● |
| 24-onboard-accent | ● | ● | ● | ● | ● |
| 25-onboard-done | ● | N/A | ● | N/A | N/A |

## Per-screen specs

Element actions: Tap? (touch UNVERIFIED) and Press are the same
action on focusable elements if touch works (tap? also moves the
ring); explain-only disabled elements
are not focusable and Press cannot reach them (C18-01). Rotate
moves focus in the stated order (02/08: Rotate pages, single
centre-card focus). No swipe action is advertised (C18-02).

### 01-launcher — Launcher (phase-2 shell concept; connector 274 is the optional M Apps alternative, never with 260-263/265; fault counts always carry scan age, oil-ready is not claimed until its threshold is verified)

Render: `01-launcher.png` · 1440x540. Focus order (rotate, clamped, no wrap): Gauges → Fault codes → Live Data → Launch → Service → Tools. Default: **Gauges**. BACK → BMW home (exit MDeck).

Bindings:
- Tile stats: `f90logic.BankBalanceMonitor.evaluate(right,left,now)` -> `BalanceReading.headline_kpa/gauge_right_kpa/gauge_left_kpa` (Gauges tile); `f90logic.ScanPlan.summary()` `counts/asked/selected` (Fault codes tile + hero counts); oil-ready + foreign NBT-AAD detection are display-only status fields (no framework class yet: GAP, feed from collector status)
- `input.KeyRow` focus model; `collector.SharedCollector.foreground` / `nbt_aad_active` for the status rail

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **Gauges**: open 02-boost
- **Fault codes**: open 03-fullscan (or 09 if lease busy)
- **Live Data**: open 04-livedata
- **Launch**: open 10-launch
- **Service**: open 12-service
- **Tools**: open 05-settings (Tools 266 face)

Refresh/tick: Stats on 100 ms tick, budget 3 writes; unchanged stats never re-sent. No polling while backgrounded.

States:
- loading: tile stats `--` until first sample/scan summary; tiles still open
- stale: stat older than its limit (boost 3 s) -> `--`; fault count keeps last-scan value only with age label
- error: car link down: header chip fault state, stats `--`, tiles open to their own error states
- busy: diagnostics-busy chip; Fault codes tile opens 09, other tiles unaffected
- gate: N/A: launcher arms nothing; gates live in 10/11/12/13

### 02-boost — Gauges, twin bank (native concept; shipped 260 right bank 0x12 only)

Render: `02-boost.png (+ states/02-boost-loading|stale|day)` · 1440x540. Focus order (rotate, clamped, no wrap): centre card. Default: **centre card**. BACK → 01-launcher.

Bindings:
- `f90logic.BankSample(address=0x13/0x12,t,boost_abs_kpa,ambient_kpa,coolant_c)` per bank, never merged
- `f90logic.BankBalanceMonitor(BalanceConfig(stale_s=3.0,alert_enabled=False)).evaluate(right,left,now)` -> `BalanceReading.status/headline_kpa` (lower bank)`/gauge_right_kpa/gauge_left_kpa/delta_abs_kpa/delta_pct/weaker_bank/ambient_source/detail`
- centre card fixed layout: delta + lower-bank headline, rpm/gear, oil/coolant (08 keeps the same layout, tap?-to-log in the low line); rpm/gear/oil/coolant centre fields: GAP (no collector channel class yet; DID scalings unverified, manifest s5.2)

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **centre card**: hold peak (tap? = Press = long-press if touch works, same action)

Refresh/tick: Tick 100 ms, budget 3: left value, right value, delta rotate round-robin; arc + number are one model write each. Peak held locally, reset on page exit.

States:
- loading: states/02-boost-loading: both `--`, delta `--`, no headline invented
- stale: states/02-boost-stale: bank past `stale_s` -> `--` + NO ANSWER, headline/delta unknown, never single-bank fallback
- error: both banks silent = stale layout both sides + detail text; ambient missing both banks -> gauge unknown, abs delta still shown
- busy: lease busy -> values go stale on schedule, then `--`; no queueing
- gate: N/A: read-only gauge, nothing to arm

### 03-fullscan — Full scan result, all 36 ECUs

Render: `03-fullscan.png (+ states/03-fullscan-partial)` · 1440x540. Focus order (rotate, clamped, no wrap): ECU1 → ECU2 → ECU3 → ECU4 → … (37 total, registry order) → Rescan. Default: **ECU1**. BACK → 01-launcher.

Bindings:
- `registry.ECUS` order = grid order (ECU1..ECU36 in layout.py; KAFAS 0x5D is cell 19), `registry.BY_ADDR`, `registry.select(mode,group,address,previous)`
- `f90logic.ScanPlan.state/results/progress/summary()` -> `counts{ok,faults,no-answer,refused}/not_asked/partial/incomplete/dme_no_answer/lease_held`; `scan.ScanEngine.scan()`, `scan.ScanReport.by_status()`
- `collector.SharedCollector.full_scan()` raises `collector.DiagnosticsBusy`

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **ECU1**: open 07-fault-detail for this ECU
- **ECU2**: open 07-fault-detail for this ECU
- **ECU3**: open 07-fault-detail for this ECU
- **ECU4**: open 07-fault-detail for this ECU
- **ECU5**: open 07-fault-detail for this ECU
- **ECU6**: open 07-fault-detail for this ECU
- **ECU7**: open 07-fault-detail for this ECU
- **ECU8**: open 07-fault-detail for this ECU
- **ECU9**: open 07-fault-detail for this ECU
- **ECU10**: open 07-fault-detail for this ECU
- **ECU11**: open 07-fault-detail for this ECU
- **ECU12**: open 07-fault-detail for this ECU
- **ECU13**: open 07-fault-detail for this ECU
- **ECU14**: open 07-fault-detail for this ECU
- **ECU15**: open 07-fault-detail for this ECU
- **ECU16**: open 07-fault-detail for this ECU
- **ECU17**: open 07-fault-detail for this ECU
- **ECU18**: open 07-fault-detail for this ECU
- **ECU19**: open 07-fault-detail for this ECU
- **ECU20**: open 07-fault-detail for this ECU
- **ECU21**: open 07-fault-detail for this ECU
- **ECU22**: open 07-fault-detail for this ECU
- **ECU23**: open 07-fault-detail for this ECU
- **ECU24**: open 07-fault-detail for this ECU
- **ECU25**: open 07-fault-detail for this ECU
- **ECU26**: open 07-fault-detail for this ECU
- **ECU27**: open 07-fault-detail for this ECU
- **ECU28**: open 07-fault-detail for this ECU
- **ECU29**: open 07-fault-detail for this ECU
- **ECU30**: open 07-fault-detail for this ECU
- **ECU31**: open 07-fault-detail for this ECU
- **ECU32**: open 07-fault-detail for this ECU
- **ECU33**: open 07-fault-detail for this ECU
- **ECU34**: open 07-fault-detail for this ECU
- **ECU35**: open 07-fault-detail for this ECU
- **ECU36**: open 07-fault-detail for this ECU
- **Rescan**: start new ScanPlan (read-only); refused -> 09

Refresh/tick: Static result screen: writes only on tick after scan state change. Cell tap? opens 07 for that ECU (faulty cells first-class, clear cells show ident/status only).

States:
- loading: is 06-scan-progress while `ScanPlan.state==running`
- stale: previous result shown only with scan age; ECU1 is default focus (spatial), Rescan last/tap?-direct
- error: states/03-fullscan-partial: partial labelled, no-answer amber, not-asked dim, faults red; never presented complete
- busy: Rescan while lease held -> 09-diagnostics-busy, no queue
- gate: N/A park gate: read-only; foreground + lease are the only refusals (shown as busy)

### 04-livedata — Live Data, 6 values (native concept, no connector)

Render: `04-livedata.png (+ states/04-livedata-stale)` · 1440x540. Focus order (rotate, clamped, no wrap): Oil → Coolant → Boost → Oil pressure → Intake air → Gearbox. Default: **Oil**. BACK → 01-launcher.

Bindings:
- `f90logic.BankSample.channels` + `BankSample.channel(name)` per bank; `f90logic.channel_imbalance(right,left,name,now,stale_s=3.0)` for any per-bank value (missing/stale either bank -> `(None,None)`)
- Value scalings UNVERIFIED on S63 (manifest s5.2): emulator shows mock values; car build shows raw + unverified label or blank until accepted

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **Oil**: open graph (parked detail)
- **Coolant**: open graph
- **Boost**: open graph
- **Oil pressure**: open graph
- **Intake air**: open graph
- **Gearbox**: open graph

Refresh/tick: Tick 100 ms budget 3, round-robin over 6 cards (each card value+bar = 1 write); bar full-scales labelled (oil/coolant/gearbox 150 C, boost 30 psi, oil pressure 8 bar, intake 80 C); mock values labelled mock.

States:
- loading: cards `--`, bars empty, until first sample per value
- stale: states/04-livedata-stale: past limit -> `--`, empty bar, "no answer — not live"; other cards stay live
- error: all values stale = link-down header + all `--`
- busy: lease busy: values stale on schedule; no blanking burst
- gate: N/A: read-only; graph detail is parked-only interaction

### 05-settings — Tools / accent (266 MTools face; native Settings face)

Render: `05-settings.png` · 1440x540. Focus order (rotate, clamped, no wrap): Accent → M Dark → Graphite → Copper → Cluster map → Diagnostics → Apply. Default: **Accent**. BACK → 01-launcher.

Bindings:
- Accent owner is MTools connector 266 (`installer.APPS`, manifest s5.6): this screen is its face; no second accent writer may exist
- AirPlay (271, personal-only GPL, full bundle only, explicit opt-in, never shown Ready) + foreign NBT-AAD (via NBTApps) row is STATUS-ONLY, detection-only, never installed/updated/removed/renumbered by MDeck, no second AA path, no HUD/cluster sender: not in layout targets, not in focus order, never toggles (checker asserts)
- Cluster map is concept only: value Unknown, source unproven, no chevron into an unsourced setting, opens the concept explanation only and writes nothing; not an AA sender (never G30 by assertion); day/night palette has NO row in current geometry (future manual row, see night/day spec)

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **Accent**: focus accent panel
- **M Dark**: preview swatch (white outline = selected, accent ring = focus)
- **Graphite**: preview swatch
- **Copper**: preview swatch
- **Cluster map**: concept explanation only (source unproven, writes nothing)
- **Diagnostics**: open 12-service
- **Apply**: apply accent everywhere via MTools (parked)

Refresh/tick: Static screen; preview is local only. Apply writes factory files from the tick, never from the tap? handler; auto-revert rules in manifest s5.6.

States:
- loading: current accent read first; swatches disabled until read returns
- stale: accent changed elsewhere -> re-read on entry, preview resets
- error: apply/verify fail -> previous accent restored, plain-words error
- busy: MTools busy -> Apply inert with reason, no queue
- gate: Apply + any restart parked-only; while moving Apply disabled with "park to enable", preview still works

### 06-scan-progress — Scan in progress

Render: `06-scan-progress.png` · 1440x540. Focus order (rotate, clamped, no wrap): Cancel. Default: **Cancel**. BACK → 03-fullscan (stop scan, partial labelled).

Bindings:
- `f90logic.ScanPlan.state==running`, `.progress` (asked,selected), `.results`, `.lease_held`, `.dropped_late/dropped_duplicate/dropped_unknown`; `ScanPlan.cancel()/step_aside()` -> partial
- `scan.ScanEngine` per-ECU `scan_one()`; late replies dropped via `ScanPlan.accept_reply(expected,reply,generation)`

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **Cancel**: cancel scan: partial labelled, lease released, back to 03

Refresh/tick: Progress writes on tick only, budget 3: count, current cell, fault cell. Faults appear in place while running (OwlDrive v2.29). BACK = Cancel.

States:
- loading: this screen is the loading state of 03
- stale: an ECU past its reply deadline is recorded no-answer and the scan moves on; progress never freezes on one cell
- error: step-aside/cancel -> states/03-fullscan-partial
- busy: holds the 42861 lease whole scan, labelled; other apps get 09
- gate: N/A: Cancel/BACK always allowed, never gated

### 07-fault-detail — Fault detail, one ECU

Render: `07-fault-detail.png` · 1440x540. Focus order (rotate, clamped, no wrap): BDC → Head Unit → 34 others → Save snapshot. Default: **BDC**. BACK → 03-fullscan.

Bindings:
- `f90logic.fault_details(address,dtcs)` -> `FaultDetail(address,code,status_byte,description=None)`; `.status_names` via `decode_status()`, `.render()`; descriptions user-import only, never bundled
- Module list from `ScanPlan.results` faulty-first; ident F187/F18C/F101/F197 on detail (manifest s5.4), VIN masked/local only

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **BDC**: show BDC faults
- **Head Unit**: show HU faults
- **34 others**: show remaining ECUs
- **Save snapshot**: save snapshot (268)

Refresh/tick: Static snapshot screen; re-read only on explicit row open, tick-written. Snapshot age always visible (rendered example: 2 min). Save snapshot disabled whenever snapshot is not current (state variants).

States:
- loading: detail read in progress: code area `--`, rows still focusable
- stale: snapshot older than session -> age label + re-read offered; stale snapshot cannot feed ClearFlow
- error: ECU no-answer on detail re-read: named, previous codes kept labelled old, never shown as current
- busy: lease busy: save/re-read wait state, no queue-jumping
- gate: clear lives in 12 Service via ClearFlow + confirm/Park witness (Phase 9 w01/w02 mock-tested, not car-proven)

### 08-boost-warning — Boost imbalance warning

Render: `08-boost-warning.png` · 1440x540. Focus order (rotate, clamped, no wrap): centre card. Default: **centre card**. BACK → 01-launcher.

Bindings:
- Same bindings as 02; warning only when `BalanceReading.status=="warning"`, which requires `BalanceConfig.alert_enabled=True` with a the maintainer-approved threshold from baseline logs (manifest s5.1). Shipped default `alert_enabled=False` -> status `alert-disabled`, delta is information only. This mock is the future enabled state.
- Hysteresis/debounce: `BalanceConfig.warn_on/off_pct`, `warn_on/off_abs_kpa`, `debounce_on/off`; re-evaluating same samples never advances counters (`BankBalanceMonitor._last_key`)

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **centre card**: log event (tap? = Press = long-press if touch works)

Refresh/tick: Same tick/budget as 02. Amber = caution only; red stays fault-only. Warning entry/exit is one tick write, never a flash.

States:
- loading: as 02 loading; no warning can exist without both banks
- stale: as 02 stale; status unknown outranks warning, warning not silently cleared by data loss
- error: as 02 error
- busy: as 02 busy
- gate: N/A: read-only; alert enable is a parked settings decision

### 09-diagnostics-busy — Diagnostics busy

Render: `09-diagnostics-busy.png` · 1440x540. Focus order (rotate, clamped, no wrap): Back → Retry later. Default: **Back**. BACK → 01-launcher.

Bindings:
- `collector.DiagnosticsBusy` from `SharedCollector.full_scan()` (lease held / NBT-AAD active / not foreground / nested scan); `lease.GatewayLease.acquire()` False = busy, waiter nudged once; constants `lease.LEASE_MS=500, MIN_LEASE_MS=140, YIELD_MS=165, RETRY_MS=300`, port 42861

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **Back**: return home
- **Retry later**: re-check lease on tick; start when free

Refresh/tick: Retry later re-checks on tick (no handler writes, no queue). No progress spinner: plain words + who holds the link if known.

States:
- loading: N/A: this is the waiting state itself
- stale: N/A: no values shown
- error: lease never frees -> stays here with Back; never fights holder
- busy: this screen is the busy state
- gate: N/A: nothing armed

### 10-launch — Launch timer setup

Render: `10-launch.png (+ states/10-launch-gate-moving)` · 1440x540. Focus order (rotate, clamped, no wrap): 0-100 km/h → 100-200 km/h → Arm timer → Reset → Back. Default: **0-100 km/h**. BACK → 01-launcher.

Bindings:
- Gate: `f90logic.VehicleGate(t,park,speed_kmh,ignition_on,engine_on).parked_speed0(now,max_age_s)`; unknown/stale witness = fail closed
- Timer/records logic: GAP (no LaunchTimer class in framework yet; MLaunch/LaunchDeck behaviour is the port source, manifest s3/263)

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **0-100 km/h**: select mode (km/h sets, manifest s3/263 + user guide)
- **100-200 km/h**: select mode
- **Arm timer**: arm (parked only)
- **Reset**: clear session only; clearing best is a separate confirm naming the best (no element yet: GAP)
- **Back**: return home

Refresh/tick: Setup screen static; armed run updates on tick budget 3. Mode chips selectable parked or moving; Arm is the only gated element. Default focus is the selected mode chip, never Arm (C11-02).

States:
- loading: gate witnesses unknown -> Arm disabled "checking…"
- stale: witness past max age -> Arm disabled, reason shown
- error: speed source lost -> timer unavailable, best kept
- busy: lease busy -> Arm disabled with busy reason, no queue
- gate: states/10-launch-gate-moving: Arm visible-disabled "park to enable", focus default moves to Back; tap? on Arm explains, never arms

### 11-strobe — MStrobe, gate blocked (rendered state; entry is 265 My Vehicle app, not a launcher tile; ready/running layouts Phase 9 emulator w03/w04: pattern chips + Start, big STOP, mock-tested not car-proven)

Render: `11-strobe.png` · 1440x540. Focus order (rotate, clamped, no wrap): Back. Default: **Back**. BACK → 01-launcher. Start disabled (gate blocked: park to enable).

Bindings:
- `f90logic.StrobeGate(gate_max_age_s=2.0,step_timeout_s=5.0,max_run_s=120.0).state` idle|running|handing-back|stopped; `.held/timed/flm_active/pending_handback/awaiting_handback/zero_held/log`; `start(gate,now)/stop(now)/tick(now)/step_aside(now)`; STOP always hands back, never gated, never auto-resume
- FLM01 whole-side only (`flm_whole_side`); per-channel refused until mapping session; BDC virtual outputs 0x0D/0x0E never emitted

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **Back**: return home (STOP first if running)
- **Start**: disabled in rendered gate state: explains, never starts

Refresh/tick: Gate witnesses re-checked before start and every step; screen writes on tick. Pattern preview is visual only, screen itself never flashes.

States:
- loading: gate witnesses unknown -> Start disabled "checking…"
- stale: witness older than 2 s -> blocked, reason shown
- error: refusal (NRC) reported honestly, output never shown ON; hand-back pending -> start refused until zero_held
- busy: session/lease busy -> Start disabled with reason
- gate: rendered: Gear D -> Start visible-disabled, focus on Back; tap? on Start explains "park to enable"

### 12-service — Service (file 12-service-tools.png)

Render: `12-service-tools.png (+ states/12-service-busy)` · 1440x540. Focus order (rotate, clamped, no wrap): Save diagnostics → Pull logs → Service reset → Clear faults. Default: **Save diagnostics**. BACK → 01-launcher.

Bindings:
- Clear: `f90logic.ClearFlow(allowed_ecus=(0x12,0x13),snapshot_max_age_s=120,confirm_max_age_s=60,gate_max_age_s=5).state` idle|snapshot|awaiting-confirm|awaiting-reread|verified|still-present|reread-unknown|refused; `.audit` log; per-ECU only, single-send, mandatory re-read (`record_snapshot/request_clear/confirm/clear_reply/record_reread`)
- Save/pull: connector 268; service reset is a real write flow (Phase 9 w09/w10: confirm + Park/speed witness, mock-tested)

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **Save diagnostics**: save snapshot
- **Pull logs**: pull diagnostics
- **Service reset**: confirm prompt + Park witness, then write (w09/w10)
- **Clear faults**: confirm prompt + Park witness, then clear + rescan (w01/w02), never default

Refresh/tick: One job at a time; progress on tick. Destructive rows never default focus, never one tap?/Press: snapshot -> request -> confirm naming codes.

States:
- loading: job/status read on entry; rows inert until known
- stale: fault snapshot past 120 s -> clear refused "snapshot stale; re-read" (ClearFlow), shown plainly
- error: job fail / clear refused / re-read unknown: outcome named, never claimed cleared without re-read
- busy: states/12-service-busy: active row progress, other rows inert, BACK waits for the job then leaves
- gate: reset/clear parked + speed-0 + ignition-on + engine-off (ClearFlow._clear_gate); moving -> disabled with reason

### 13-updates — Updates (273 reserved, not installed in v1: no entry point, future-state mock; Check now refuses honestly until signed design)

Render: `13-updates.png` · 1440x540. Focus order (rotate, clamped, no wrap): Back. Default: **Back**. BACK → 01-launcher. Check now disabled (future: explains, installs nothing).

Bindings:
- Connector 273 reserved, ships only with signed design (manifest s2); `installer.ACCEPTED_TRAINS` for train display; foreign NBT-AAD row detection/status-only via NBTApps, never a toggle, never updated by MDeck
- Update check/install logic: GAP (no unsigned USB update path in v1)

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **Back**: return home
- **Check now**: check for update (parked)

Refresh/tick: Static; check progress on tick if ever enabled. Nothing installs while driving, ever.

States:
- loading: bundle version read on entry (packaging version, current bundle 9.3.17-rc1; never an invented 1.0/Stable)
- stale: no check in v1: last check renders never; a future check must carry its age, never shown as current when old
- error: check fail -> rollback kept, current version named
- busy: check running -> Check now inert, Back allowed
- gate: check/install parked-only; moving -> disabled "park to enable"

### 14-installer-inventory — Installer: check the car first (concept wizard)

Render: `14-installer-inventory.png (+ states/14-installer-nocar)` · 1280x800. Focus order (rotate, clamped, no wrap): Close → Check again → Review changes. Default: **Review changes**. BACK → Close installer.

Bindings:
- `installer.inventory_from_dir()/inventory_from_json()`, `installer.parse_manifest()/classify()`, `installer.build_plan(inventory,train,selection=DEFAULT_SELECTION)` -> `installer.Plan(train,add,retire,keep,not_touch,warnings,backup_dir,rollback)` or `installer.Refusal`; `installer.APPS/DEFAULT_SELECTION/COLLISIONS/ACCEPTED_TRAINS/FOREIGN_HINTS`
- SSH precondition on 14/16/nocar (+day): already unlocked by your tooling; MDeck does not open SSH; no Enavevo route; stop if not (C15-01)

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **Close**: close, nothing changed
- **Check again**: re-inventory
- **Review changes**: go to dry run 15

Refresh/tick: Desktop: no freeze rule; still one job at a time, progress labelled. Inventory is read-only.

States:
- loading: checking state: rows `--`, Review disabled until inventory done
- stale: inventory older than this session -> Check again required
- error: states/14-installer-nocar: no head unit, checks listed, SSH precondition named (stop if not unlocked), retry primary, nothing changed
- busy: install lock held (`installer._acquire_lock` Refusal) -> named, manual clear only
- gate: unknown train -> 20-installer-gate, fail closed

### 15-installer-dryrun — Installer: dry run

Render: `15-installer-dryrun.png` · 1280x800. Focus order (rotate, clamped, no wrap): Back → Print plan → Make backup. Default: **Print plan**. BACK → 14-installer-inventory.

Bindings:
- `installer.inventory_from_dir()/inventory_from_json()`, `installer.parse_manifest()/classify()`, `installer.build_plan(inventory,train,selection=DEFAULT_SELECTION)` -> `installer.Plan(train,add,retire,keep,not_touch,warnings,backup_dir,rollback)` or `installer.Refusal`; `installer.APPS/DEFAULT_SELECTION/COLLISIONS/ACCEPTED_TRAINS/FOREIGN_HINTS`
- Table = `Plan.add` (11 apps 260-270 default) + 271 271 AirPlay personal-only GPL / 272 Tune personal-only pick 1 of 3 / 273 Updates absent / 274 M Apps optional alternative (never with 260-263/265), extras 105 personal-only + 112/118 writes; `Plan.not_touch` = NBT-AAD/foreign (264 HealthOwlFS is in the default set)

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **Back**: back to 14
- **Print plan**: concept: CLI prints diff, no printer (Plan.render() text)
- **Make backup**: go to 16

Refresh/tick: Dry run writes nothing. Plan rebuilt if inventory changes.

States:
- loading: plan building: table placeholder, Make backup disabled
- stale: inventory changed since 14 -> plan invalid, recheck forced
- error: connector clash / unknown app -> Refusal named, no plan
- busy: lock held -> named refusal
- gate: 272 Tune personal-only pick exactly 1; 271/105 personal-only need --allow-personal-only; selection is via CLI flags, not checkbox targets in this mock (rows are display only)

### 16-installer-backup — Installer: backup first

Render: `16-installer-backup.png` · 1280x800. Focus order (rotate, clamped, no wrap): Back → Change folder. Default: **Back**. BACK → 15-installer-dryrun. Start install disabled (locked until backup verified).

Bindings:
- `installer.inventory_from_dir()/inventory_from_json()`, `installer.parse_manifest()/classify()`, `installer.build_plan(inventory,train,selection=DEFAULT_SELECTION)` -> `installer.Plan(train,add,retire,keep,not_touch,warnings,backup_dir,rollback)` or `installer.Refusal`; `installer.APPS/DEFAULT_SELECTION/COLLISIONS/ACCEPTED_TRAINS/FOREIGN_HINTS`
- `installer.snapshot_tree()`, backup outside Plugins/, size measured on copy (never invented)
- SSH precondition bullet first: already unlocked by your tooling; MDeck does not open SSH; no Enavevo route; stop if not (C15-01)

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **Back**: back to 15
- **Change folder**: concept: PC folder you pick manually
- **Start install**: concept: manual SSH copy, no start button; CLI has no backup check

Refresh/tick: Copy progress determinate; verify before Start install enables.

States:
- loading: measuring/copying progress
- stale: backup from earlier session -> re-verify before install
- error: copy/verify fail -> Start disabled, reason + retry
- busy: copying: Back/Change folder inert
- gate: park/head-unit/do-not-unplug shown as text, not checkbox targets; rendered base state is pre-verification: Start visible-disabled (locked until backup verified), Back default; Start enables only in the backup-verified state, still not default

### 17-installer-progress — Installer: installing

Render: `17-installer-progress.png (+ states/17-installer-error)` · 1280x800. Focus order (rotate, clamped, no wrap): Cancel safely. Default: **Cancel safely**. BACK → none while writing: Cancel safely only. Back (locked) disabled (back locked while writing; Cancel safely is the escape).

Bindings:
- `installer.inventory_from_dir()/inventory_from_json()`, `installer.parse_manifest()/classify()`, `installer.build_plan(inventory,train,selection=DEFAULT_SELECTION)` -> `installer.Plan(train,add,retire,keep,not_touch,warnings,backup_dir,rollback)` or `installer.Refusal`; `installer.APPS/DEFAULT_SELECTION/COLLISIONS/ACCEPTED_TRAINS/FOREIGN_HINTS`
- `installer.build_staging_tree()/verify_staging_tree()/publish_staging_local()`, journal `.mdeck-transaction.json`, lock `.mdeck-install.lock`, `recover_transaction()`

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **Cancel safely**: finish current file, then stop safely
- **Back (locked)**: disabled while writing: explains, never leaves

Refresh/tick: Step list + percent from journal state; Back locked while writing (declared focus exception: Cancel safely is the escape).

States:
- loading: current step named; percent is example state in mock
- stale: no journal progress past watchdog -> stopped-safely error, never a frozen percent
- error: states/17-installer-error: verify fail -> rolled back, backup kept, Close focused, Restore/Try again offered
- busy: this screen is the busy state; one transaction only
- gate: Cancel safely only; no force-quit path offered

### 18-installer-verify — Installer: copy verified, not car-proven

Render: `18-installer-verify.png` · 1280x800. Focus order (rotate, clamped, no wrap): Restore backup → Copy summary → Done. Default: **Done**. BACK → Done (close installer).

Bindings:
- `installer.inventory_from_dir()/inventory_from_json()`, `installer.parse_manifest()/classify()`, `installer.build_plan(inventory,train,selection=DEFAULT_SELECTION)` -> `installer.Plan(train,add,retire,keep,not_touch,warnings,backup_dir,rollback)` or `installer.Refusal`; `installer.APPS/DEFAULT_SELECTION/COLLISIONS/ACCEPTED_TRAINS/FOREIGN_HINTS`
- `installer.verify_staging_tree()` + per-app answer check; backup kept for `rollback_published()`

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **Restore backup**: go to 19 (manual SSH restore)
- **Copy summary**: concept: no GUI, note hashes yourself
- **Done**: close installer

Refresh/tick: Static result; verify age shown if revisited.

States:
- loading: verifying state before pass/fail is claimed
- stale: old verify result labelled with time
- error: verify fail -> error state (17 error layout), restore offered
- busy: verifying: Done inert
- gate: restore is manual SSH via 19, no confirm screen

### 19-installer-rollback — Installer: put it back?

Render: `19-installer-rollback.png` · 1280x800. Focus order (rotate, clamped, no wrap): Keep MDeck → Restore backup. Default: **Keep MDeck**. BACK → Keep MDeck (close, no restore).

Bindings:
- `installer.inventory_from_dir()/inventory_from_json()`, `installer.parse_manifest()/classify()`, `installer.build_plan(inventory,train,selection=DEFAULT_SELECTION)` -> `installer.Plan(train,add,retire,keep,not_touch,warnings,backup_dir,rollback)` or `installer.Refusal`; `installer.APPS/DEFAULT_SELECTION/COLLISIONS/ACCEPTED_TRAINS/FOREIGN_HINTS`
- `installer.rollback_local()/rollback_published()`; foreign/NBT-AAD never in backup, never touched

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **Keep MDeck**: close, no restore (default focus)
- **Restore backup**: manual SSH restore, no confirm screen

Refresh/tick: Static: this screen changes nothing; restore itself is manual SSH with no confirm screen. Destructive path is never default focus.

States:
- loading: backup contents read before Restore enables
- stale: backup age shown; old backup still restorable, labelled
- error: restore fail -> journal recovery state named, backup kept
- busy: restoring progress (17 layout), Cancel safely rules
- gate: manual SSH restore, no confirm screen; park/head-unit-on shown

### 20-installer-gate — Installer: fail-closed train gate

Render: `20-installer-gate.png` · 1280x800. Focus order (rotate, clamped, no wrap): Copy details → Close. Default: **Close**. BACK → Close installer.

Bindings:
- `installer.inventory_from_dir()/inventory_from_json()`, `installer.parse_manifest()/classify()`, `installer.build_plan(inventory,train,selection=DEFAULT_SELECTION)` -> `installer.Plan(train,add,retire,keep,not_touch,warnings,backup_dir,rollback)` or `installer.Refusal`; `installer.APPS/DEFAULT_SELECTION/COLLISIONS/ACCEPTED_TRAINS/FOREIGN_HINTS`
- `installer.ACCEPTED_TRAINS` = W20204I / V20153I pair; found string in mock is labelled EXAMPLE

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **Copy details**: concept: no GUI, note it yourself
- **Close**: close installer

Refresh/tick: Static refusal; nothing changed, current apps keep working.

States:
- loading: version read in progress (14 checking state)
- stale: N/A: found train is a static read; Check again re-reads it
- error: copy-details fail -> plain error, gate result unchanged
- busy: N/A: no job running, nothing was started
- gate: this screen is the gate-blocked state; no rename-to-force path

### 21-onboard-welcome — First run: welcome

Render: `21-onboard-welcome.png` · 1440x540. Focus order (rotate, clamped, no wrap): Skip guide → Start. Default: **Start**. BACK → Gauges (260), guide skipped.

Bindings:
- First-run guide state is local UI state (GAP: no framework onboarding class); car facts from installer inventory + `registry.ECUS` (36, KAFAS 0x5D)

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **Skip guide**: exit guide to Gauges (260)
- **Start**: go to 22

Refresh/tick: Static; hero car is display-only. BACK exits guide (never a trap).

States:
- loading: car identity `--` until inventory known; Start still works
- stale: install-time facts labelled; guide never blocks on freshness
- error: car not identified -> generic guide, scan step explains
- busy: N/A: no job running
- gate: N/A here; scan step (23) carries the park/lease gate

### 22-onboard-touch — First run: tap? or turn

Render: `22-onboard-touch.png` · 1440x540. Focus order (rotate, clamped, no wrap): Tap demo → Back → Next. Default: **Next**. BACK → 21-onboard-welcome.

Bindings:
- First-run guide state is local UI state (GAP: no framework onboarding class); car facts from installer inventory + `registry.ECUS` (36, KAFAS 0x5D)
- `input.KeyRow.tap/rotate/press` one shared focus; `input.classify_swipe` thresholds SWIPE_MIN_PX=80, axis ratio 2.0

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **Tap demo**: demo: ring follows finger
- **Back**: back to 21
- **Next**: go to 23

Refresh/tick: Demo tile reacts on tick; both inputs named in footer.

States:
- loading: N/A: static demo, no car data
- stale: N/A: nothing to go stale
- error: tap demo unresponsive -> controller path still completes guide; touch failure is a finding, not a dead end
- busy: N/A: no job running
- gate: N/A: nothing armed

### 23-onboard-scan — First run: first scan

Render: `23-onboard-scan.png` · 1440x540. Focus order (rotate, clamped, no wrap): Later → Run first scan. Default: **Later**. BACK → 22-onboard-touch.

Bindings:
- First-run guide state is local UI state (GAP: no framework onboarding class); car facts from installer inventory + `registry.ECUS` (36, KAFAS 0x5D)
- `collector.SharedCollector.full_scan()` / `DiagnosticsBusy`; `ScanPlan` full-36 read-only

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **Later**: skip scan, go to 24
- **Run first scan**: run scan -> 06 -> 03

Refresh/tick: Gateway state checked on entry, tick-written. No scan-duration claim.

States:
- loading: gateway check on entry: Run disabled until known free/busy
- stale: gateway state re-checked on entry, never cached across steps
- error: scan partial/no-answer -> 03 partial layout, guide continues
- busy: gateway busy -> states/23-onboard-scan-busy, Run disabled, Later default
- gate: parked + foreground + lease; moving/busy -> Run disabled with reason, Later focused

### 24-onboard-accent — First run: accent

Render: `24-onboard-accent.png` · 1440x540. Focus order (rotate, clamped, no wrap): M Dark → Graphite → Copper → Back → Use accent. Default: **M Dark**. BACK → 23-onboard-scan.

Bindings:
- First-run guide state is local UI state (GAP: no framework onboarding class); car facts from installer inventory + `registry.ECUS` (36, KAFAS 0x5D)
- MTools 266 sole accent owner (as 05)

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **M Dark**: preview
- **Graphite**: preview
- **Copper**: preview
- **Back**: back to 23
- **Use accent**: apply + go to 25

Refresh/tick: Preview local; apply from tick. White inner outline + SELECTED tag = selected, blue ring = focus, blue spine = primary, no HU fill (starts on M Dark, selected and focused; Use accent is primary but not default focus).

States:
- loading: current accent read first
- stale: accent changed elsewhere -> re-read, preview resets, Use accent disabled until re-read lands
- error: apply fail -> previous accent kept, plain error
- busy: MTools busy -> Use accent inert with reason
- gate: apply parked-only; preview always allowed

### 25-onboard-done — First run: done

Render: `25-onboard-done.png` · 1440x540. Focus order (rotate, clamped, no wrap): Accent again → Open Gauges. Default: **Open Gauges**. BACK → 24-onboard-accent.

Bindings:
- First-run guide state is local UI state (GAP: no framework onboarding class); car facts from installer inventory + `registry.ECUS` (36, KAFAS 0x5D)

Elements (tap? = Press if touch works; touch UNVERIFIED):
- **Accent again**: back to 24
- **Open Gauges**: open Gauges (260)

Refresh/tick: Static summary (example). No Updates app promised (273 absent); rollback kept.

States:
- loading: summary facts `--` until known
- stale: N/A: static summary of install-time facts, labelled as such
- error: Gauges entry missing -> installer verify guidance, not a dead button
- busy: N/A: no job running
- gate: N/A: nothing armed

## Focus-order maps (summary, mechanically checked)

`check_ui.py` validates for all 25 screens: spatial reading order
(row bands, then x), focus order = spatial minus disabled, touch
targets exactly once (completeness + touch parity),
default focusable, rotate ±1 reaches every element (no traps), BACK
destination declared and not self-looping, status-only rows never
targets. Negative self-tests cover missing/duplicate/default-disabled/
no-BACK/disabled-without-reason/status-only-target. Result: **focus
25/25 PASS**. Per-screen orders are in each section above (generated
from `layout.FOCUS`). Declared exceptions: 11-strobe Start disabled in
gate state (focus = Back); 17-installer-progress Back locked while
writing (Cancel safely is the escape, sole focusable; its error layout
escapes via Close).

State-variant focus is mechanically checked for all 25 x 5 = 125
cells (`layout.STATE_FOCUS`): **99 focus variants** (order = spatial
minus variant-disabled, default focusable, rotate reachability, BACK,
disabled reasons, destructive rows never default), **6 redirects**
(03 loading -> 06, 06 error -> 03 partial, 14 gate -> 20, 17 stale ->
17 error, 18 error -> 17 error, 19 busy -> 17 busy), **20 N/A** with
reasons. Two state renders relabel buttons (14-nocar, 17-error); their
element sets are whitelisted in the checker so an element cannot
silently vanish. Defaults: 10-launch base -> selected mode chip, any non-ready state ->
Back; 15-installer-dryrun -> Print plan; 16-installer-backup -> Back
(Start locked until backup verified); 23-onboard-scan -> Later;
13-updates -> Back; 24-onboard-accent -> M Dark (loading -> Back);
03-fullscan -> ECU1 (spatial, Rescan last); 07-fault-detail -> BDC
(Save snapshot last; disabled when snapshot not current). Full per-cell
table is checker output; emulator sequence is
`EMULATOR-WALKTHROUGH.md`.

## Triple-check vs upstream (changelogs/screens, citations)

1. **Self:** checker exact counts above; 38 state renders (25 day + 13 state), changed screens viewed full-size
   (contact sheets), day icons + installer-error rail footer fixed and
   re-viewed; focus/day/state checks added with negative self-tests.
2. **Upstream:** freeze/tick/budget/settle/stale-`--` from CalgonDD
   MBOOST/MSHIFT redesign guides (cited inline; CalgonDD has no
   CHANGELOG, guides are its record). Touch key row fixed place/width +
   tap=key from OwlDrive CHANGELOG v2.23; faults listed while scanning
   v2.29; late-reply dropping v2.28; peak dim when not live v2.18;
   foreground-only reading v2.17; one boost definition v2.31; semantic
   colour withdrawal v2.34; action-ID collisions v2.32 (focus/action
   registry). iDriveDeck: caption shortening v0.7.5-rc8, five panel
   sizes v0.7.18 (these specs are the 1440x540 stage only), appearance
   palettes v0.7.20 (rejected as second accent owner; MTools sole
   owner), W20204I profile v0.7.5-rc1. Screens cross-checked against
   DESIGN.md upstream section (MLaunch/MBoost, BoostDeck, Sport/Health
   Owl screenshots).
3. **Adversarial:** every screen forced through loading/stale/error/
   busy/gate (matrix; N/A only with reason); disabled elements must
   explain on tap; stale never freezes a number; partial never reads
   complete; warning cannot exist with alert disabled; status-only
   rows mechanically barred from targets/focus.

## Unverified / gaps (not claimed)

- On-car/emulator: touch beyond OwlDrive key row, 36 px vs ≥76 px key
  height, swipe, renderer fidelity, font substitution, glare/brightness,
  day/night switch signal, freeze behaviour of staged first draw.
- Framework GAPs named per screen are contracted in
  `BINDING-CONTRACTS.md` (launcher status feed, boost centre channels,
  settings rows, LaunchTimer, updates, onboarding) with exact proposed
  names/states; implementation is framework-team work, not claimed here.
- DID scalings, delta-alert threshold, DA2E Park encoding: unverified
  (manifest s5.1/s5.2/s5.5); mock values are mock.
- Hero likeness is the maintainer's judgement (`hero-judgement/`); stylized, not
  photo-exact.

## Phase 11 FIX note (UI/docs truth, audit C)

Supersedes earlier allocation/default wording wherever it differs.
Bundle truth is derived from the dist slim/full zips at runtime by
`check_ui.py` (family, rounded sizes, entry/file counts, menu text,
personal-only set, gateway-auto exceptions, seed, gates); screens
show the family generically and the user guide carries the exact
version/filenames/byte counts, so a bundle bump fails the checker
until relabelled. Current truth: slim default-only, full with
personal-only optionals; default 260-270; 264 HealthOwlFS exact-36
seed shipped; 265 Strobe (parked only) gates OFF; 271/272/105
personal-only; 273 absent; 274 M Apps alternative never with
260-263/265; 112/118 separate write opt-ins. Installer selection is
explicitly CLI flags: screen 15 draws no tick boxes, each
optional/extra is its own risk row, default focus Print plan.
Safe defaults: 10 selected mode chip, 16 Back with Start locked
until backup verified (no Ready before verified), 23 Later.
Focus language: blue outer ring = focus, installer blue fill =
primary (PC wizard only), HU primary = dark tile + blue spine, no
fill; white/dark inner outline + tag = selected (24 default M Dark).
Status-only AirPlay + foreign NBT-AAD rows are inset amber-spine strips,
never tappable/focusable, never Ready. Mock/example labelling is
headline-level where values are examples; day footers keep the night
truth footer plus "Day concept · switch trigger TBD". Hero remains
a stylized illustration, likeness UNVERIFIED, the maintainer judges.
Detail: docs/phase11-fix3-ui.md. Before copies:
rounds/p11fix-before/.

## Phase 12 note (Team 2 UI: HU primary-fill truth + installer rail)

Supersedes the Phase 11 focus-language line above. Evidence:
upstream DescFiles (CalgonDD plugin + iDriveDeck fullscreen/entrynav,
43 files, 1,034 buttons) carry only id/action/text/selectAction/
imageModel/model -- no fill, colour, style or primary attribute;
full-screen buttons are blank image 58261 over pak-drawn dark tiles
(MLaunch.xml comment + stage_payload.py), and MTools accent
(make_accent_maps.py / accent_tool.c) recolours knob rings and
Active/On frames (outlines) only. So on the HU a primary button
renders dark like any tile; blue fill was mock-only language that
held on onboarding/installer but not HU app screens (R-CD-1).
Now: HU primary = dark tile + blue left spine (dim spine when
disabled: 11 Start, 13 Check now), blue ring = focus, inner outline
+ tag = selected; installer blue fill = primary remains PC-wizard
language with dark safety exceptions (16 locked, 17 escape, 19
destructive Restore). Checker samples primary-fill pixels night+day
and forbids unqualified blue-fill claims. Installer step rail:
previous steps are panel2, never green -- example screens have not
verified anything (R-CD-2; 18 Verify is now the active step).
Bundle truth at runtime then: slim 120 entries / full 215 entries,
default 67.0 MB / 106 files (superseded by fix2 note below).
Detail: docs/phase12-team2-ui.md. Before copies: rounds/p12-before/.

## Phase 12 fix2 note (audit C C12-02..06 + lows + NBT-AAD)

Bundle truth 9.3.17-rc1: slim 8,913,996 B (8.9 MB, 120 entries),
full 18,689,911 B (18.7 MB, 215 entries), default 67.0 MB / 106
files. Installer rails + 13 carry the exact version; gallery and
current design docs carry exact bytes; checker fails on a bump
until relabelled wherever design states it.
C12-02: design zone x180..1140 is inferred, not proven; proven
key row x316..1124 only, 49/92 HU targets extend outside it,
touch beyond it UNVERIFIED. Checker prints the census and bans
proven-zone wording in current docs/sources.
C12-03: focus order is spatial reading order everywhere (03 ECU1
default, grid then Rescan; 05 Accent, swatches, Cluster,
Diagnostics, Apply; 07 BDC default then rows then Save; 21/22/25
spatial with primary-right default-last exception; installer
spatial, Tab wraps). Checker enforces spatial order.
C12-04: mock green no longer asserts live state at headline/rail/
button level (04-stale Mock, 05/03/12/23/18/20 amber/example,
connector numbers muted); green stays only for clear/matched
inside headline-labelled example results. Checker bans the old
green pairings in render sources.
C12-05: font floor 14px, decision points >=15px, disabled labels
muted + amber reason. Contrast 36/36 is palette arithmetic, not
legibility evidence; glare/arm-length UNVERIFIED.
C12-06: installer concept buttons name the CLI/manual equivalent
(Print plan = CLI prints diff, no printer; Change folder = PC
folder you pick; Start/Stop/Copy/Restore = manual SSH / no GUI;
no backup-verified state machine in the CLI). Checker-enforced.
Lows: 05 is Tools (266) native Settings face; Live Data/Home no
connector; 12 screen Service, file 12-service-tools.png; 03
KOMBI=cluster, HU=head unit, AMP=amplifier; RoadJet one word;
12-busy Save diagnostics (268); snapshot age labelled example;
06 KAFAS no-answer matches 03-partial at 23/36 (20 clear, 2
faults, 1 no answer); clocks labelled ex.; 10 rail/Last example.
NBT-AAD foreign: Android Auto via NBTApps, detection-only/
status-only, never installed/updated/removed/renumbered by
MDeck, no second AA path, no HUD/cluster sender. Checker guard
bans AA-managed wording and requires the foreign phrases in
gallery/specs/design/binding docs.
Detail: docs/phase12-fix2-ui.md. Before copies:
rounds/p12fix2-before/.

## Phase 13 note (touch-zone mitigation, perf, hero guard)

Bundle truth 9.3.17-rc1: slim 8,913,996 B (120 entries), full
18,689,911 B (215 entries), default 67.0 MB / 106 files.
Touch beyond proven key row x316..1124 UNVERIFIED (49/92 HU
targets outside it; design zone x180..1140 inferred). Floor-size
targets 45 -> 36: 05 rows 84 tall, 09 buttons 264x88, 12 rows
84 tall; remaining 36 are 03 grid cells at their limit. Hit slop
+5px/side clamped to zone/content band (layout.hit_targets,
checker hit_issues); touch/controller parity checker-enforced
(parity_issues, no touch-only/controller-only element); first-
install capture protocol + decision rules in phase13-ui.md; the
controller is the fallback until capture proves touch. Checker
and render performance work (pixel-access sampling, image/font/
canvas caches, render_day --only) with pixel-identical renders
where geometry did not change. Hero 2021 LCI lineart (the maintainer car
pre-LCI, likeness UNVERIFIED) design-only, never in bundles,
never in the public export; checker censuses bundle entry names.
NBT-AAD foreign via NBTApps, detection-only, never
installed/updated/removed/renumbered by MDeck, no second AA
path, no HUD/cluster sender. Before copies: rounds/p13-before/.

## Phase 13 fix note (audit C: stale state renders, Restore fill, footer legend)

Bundle truth 9.3.17-rc1: slim 8,913,996 B (120 entries), full
18,689,911 B (215 entries), default 67.0 MB / 106 files.
Installer state/day declared words carry the bundle rail line;
any superseded bundle-version token in declared words, current
design docs or render/gen sources fails generically against the
runtime truth (no hand list), and night installer base+state
bundle rails are pixel-compared with a reference render of the
truth (OCR-free), so a render not refreshed after a relabel
fails. Restore backup is never blue-filled on any screen or
state render and never default focus; primary-fill sampling
covers rendered state variants. Footer input hints are a plain
DISPLAY ONLY legend (bold key, muted value, dot-separated), not
button-styled chips and not tap targets. Touch beyond proven
key row x316..1124 remains UNVERIFIED (49/92 outside it; design
zone x180..1140 inferred); controller is the fallback; capture
protocol in phase13-ui.md. Hero 2021 LCI lineart (the maintainer car
pre-LCI, likeness UNVERIFIED) design-only, never in bundles,
never in the public export. NBT-AAD foreign via NBTApps,
detection-only, never installed/updated/removed/renumbered by
MDeck, no second AA path, no HUD/cluster sender. Detail:
phase13-fix-ui.md. Before copies: rounds/p13fix-before/.

## Phase 14 note (day accent, rail caption, onboarding/payload truth)

Bundle truth 9.3.17-rc1: slim 8,913,996 B (120 entries), full
18,689,911 B (215 entries), default 67.0 MB / 106 files. Day
accent deepened #005EB8 -> #0054A8: day contrast 36/36, min
5.10 -> 5.60:1 (fault on panel-focus; primary sub on accent
5.92:1, white on accent 7.41:1); geometry/text/focus unchanged,
switch trigger still TBD, glare/arm-length UNVERIFIED. Screen
11 front/rear rail art now carries its own "2021 LCI art"
caption adjacent to the rail (audit C nit), in addition to the
top-view caption. Onboarding bookends 21/25 (night + day) state
bundle 9.3.17-rc1 in the subtitle; guide remains concept, not
in bundle. Payload/hero current-truth docs (payload-resources
README/manifest/generator, HERO-LICENCE, NOTICES) are now
checker-scanned for superseded versions + required phrases:
shipped picture/previews are motif-free derivatives, design
originals are inputs not the shipped files; PNGWing 2021 LCI
lineart (the maintainer car pre-LCI, likeness UNVERIFIED) is personal-use
only, never in bundles, never in the public export. Touch
beyond proven key row x316..1124 UNVERIFIED (49/92 outside it;
design zone x180..1140 inferred); controller is the fallback;
capture protocol in phase13-ui.md. NBT-AAD foreign via NBTApps,
detection-only, never installed/updated/removed/renumbered by
MDeck, no second AA path, no HUD/cluster sender. Detail:
phase14-ui.md. Before copies: rounds/p14-before/.

## Phase 14 FIX3 note (audit C14-01/03/04)

Payload-resources: generator draws motif-free art only (single
accent bar; three-bar mark removed) and neither README, manifest
nor generator offers a live install route for the design files
(do not install directly; shipped picture/previews are motif-free
via the bundle builder, checker bans the mark/live route and
hash-checks manifest vs files). Installer screens 14-20 + states
+ day: rows + step rail labelled status only, not clickable
(STEPS DISPLAY ONLY rail head + shell line; only bottom buttons
act, naming CLI/manual equivalents). Screen 05 Cluster map:
concept only, source unproven, Unknown, no chevron, not an AA
sender; destination is the concept explanation, writes nothing.
The /// header/spine + M Dark split are concept motif only,
shipped art is motif-free; labelled on 05/24, design unchanged.
Bundle truth unchanged at the time; no bundle rebuild.
Detail: ../docs/phase14-fix3-ui.md. Before copies: rounds/p14fix3-before/.

## Phase 14 INTEGRATION note (historical, shipped 9.3.11-rc1; relabelled since)

Phase 14 INTEGRATION historical bundle truth: shipped 9.3.11-rc1, relabelled since to current truth (Phase 18 note): slim 8,871,416 B (120 entries), full
18,646,956 B (215 entries), default 66.9 MB / 106 files (66,931,427 B).
Version/size label only (rails 13-20,
onboarding 21/25, states + day re-rendered). SportDeck/RoadJet
images source-generated in bundle; slim conditional, full
personal-only. Hero PNGWing 2021 LCI personal-use only, out
of bundles/export; shipped art motif-free. Touch beyond
proven key row x316..1124 UNVERIFIED. NBT-AAD foreign via
NBTApps, detection-only. Detail: ../docs/phase14-integration.md.
Before copies: rounds/p14int-before/.

## Phase 15 INTEGRATION note (historical, shipped 9.3.12-rc1; relabelled since)

Phase 15 INTEGRATION historical bundle truth: shipped 9.3.12-rc1, relabelled since to current truth (Phase 18 note): slim 8,873,902 B (120 entries), full
18,649,825 B (215 entries), default 66.9 MB / 106 files (66,930,941 B).
Version/size label only (rails 13-20,
onboarding 21/25, installer states + day re-rendered;
SSH-already-unlocked precondition retained on 14/16/nocar).
Five CalgonDD image packs source-generated in bundle (slim
carved 33 -> 28); slim conditional, not clean; full
personal-only; UNSIGNED. Hero PNGWing 2021 LCI personal-use
only, out of bundles/export; shipped art motif-free. Touch
beyond proven key row x316..1124 UNVERIFIED. NBT-AAD foreign
via NBTApps, detection-only. Detail:
../docs/phase15-integration.md. Before copies:
rounds/p15int-before/.

## Phase 16 INTEGRATION note (historical, shipped 9.3.13-rc1; relabelled since)

Phase 16 INTEGRATION historical bundle truth: shipped 9.3.13-rc1, relabelled since to current truth (Phase 18 note): slim 8,904,574 B (120 entries), full
18,680,503 B (215 entries), default 67.0 MB / 106 files (66,957,065 B).
Rails 13-20, onboarding
21/25, installer states + day relabelled and re-rendered;
SSH-already-unlocked precondition retained; installer day
tag at y660 clear of card/focus ring (RC15-03). MBoost/
MShift image packs source-generated, MStrobe partial
(20/26 entries, 6 carved verbatim); slim carved 28 -> 26,
conditional, not clean; full personal-only; UNSIGNED.
Hero PNGWing 2021 LCI personal-use only, out of bundles/
export; shipped art motif-free. Touch beyond proven key
row x316..1124 UNVERIFIED. NBT-AAD foreign via NBTApps,
detection-only. Detail: ../docs/phase16-integration.md.
Before copies: rounds/p16int-before/.

## Phase 17 INTEGRATION note (historical, shipped 9.3.14-rc1; relabelled since)

Phase 17 INTEGRATION historical bundle truth: shipped 9.3.14-rc1, relabelled since to current truth (Phase 18 note): slim 8,904,002 B (8.9 MB, 120
entries), full 18,679,909 B (18.7 MB, 215 entries), default
67.0 MB / 106 files (66,951,365 B). Rails 13-20, onboarding
21/25, installer states + day relabelled and re-rendered;
SSH-already-unlocked precondition retained; screen 16 chmod
line includes *.so (A17A-02). MShift 55950 + SaveDiag 55998
MDeck art; slim carved 26, conditional, not clean; full
personal-only; UNSIGNED. Hero PNGWing 2021 LCI personal-use
only, out of bundles/export; shipped art motif-free. Touch
beyond proven key row x316..1124 UNVERIFIED. NBT-AAD foreign
via NBTApps, detection-only. Detail:
../docs/phase17-integration.md. Before copies:
rounds/p17int-before/.

## Phase 18 Team 2 UI note (touch-truth footer, no bundle bump)

Phase 18 note historical: canonical bundle unchanged at the time 9.3.14-rc1 (slim 8,904,002 B /
120 entries, full 18,679,909 B / 215 entries, default
67.0 MB / 106 files); no rebuild, no relabel. Every
HU/onboarding/state/day footer legend now reads
controller-first (Rotate/Press/Back) with touch demoted
last as warn Tap? -- touch beyond proven key row
x316..1124 remains UNVERIFIED (49/92 HU targets outside
it, design zone x180..1140 inferred), and screen 22
defines the ? on screen. Body copy qualified the same
way: 04 rail tap? = graph, 06 Cancel sub press only,
onboarding rail rotate/tap?, 23-busy choose Later.
Geometry, targets, focus defaults, contrast and bundle
rails unchanged. Checker footer guard covers both footer
implementations (render2 + render7) and declared words,
with self-tests. Hero 2021 LCI lineart (the maintainer car pre-LCI,
likeness UNVERIFIED) design-only, out of bundles/export.
NBT-AAD foreign via NBTApps, detection-only. Detail:
../docs/phase18-team2-ui.md. Before copies:
rounds/p18-before/.

## Phase 18 Fix2 UI note (C18-01/02/04/05, no bundle bump)

Phase 18 fix historical: canonical bundle unchanged at the time 9.3.14-rc1, no rebuild/relabel.
C18-01: Press-explains footer claim dropped (13 + 13-explains;
11/10-gate/23-busy aligned) -- explain-only actions are not
focusable, reason stays on the button, footer reads Press
home/Later + Tap? explains. C18-02: Swipe footer claim
dropped everywhere (02/08 + 02 states) -- no Prev/Next tap
targets exist, Rotate pages, Press hold-peak/log-event added
for the centre card. C18-05: single-focus footers name only
real inputs (06 Press cancel, 12-busy Press wait, no Rotate
choose/cancel/row where nothing rotates); DESIGN/BINDING
focus-default prose corrected to layout truth. C18-04:
bundle_truth verifies .zip.sha256 sidecars, zip entry set =
manifest files + manifest pair, per-file size/sha256,
bundle-manifest.sha256, and app file/byte accounting;
checker self-tests cover tampered sidecar/entry/hash.
Detail: ../docs/phase18-fix2-ui.md. Before copies:
rounds/p18fix2-before/.

## Phase 18 INTEGRATION note (historical, shipped 9.3.15-rc1; relabelled since)

Phase 18 INTEGRATION historical bundle truth: shipped 9.3.15-rc1, relabelled since to current truth (Phase 19 note): slim 8,905,600 B (8.9 MB, 120
entries), full 18,681,506 B (18.7 MB, 215 entries), default
67.0 MB / 106 files (66,951,365 B). Rails 13-20, onboarding
21/25, installer states + day relabelled and re-rendered;
SSH-already-unlocked precondition retained. Slim carved 26,
conditional, not clean; full personal-only; UNSIGNED. Hero
PNGWing 2021 LCI personal-use only, out of bundles/export;
shipped art motif-free. Touch beyond proven key row
x316..1124 UNVERIFIED. NBT-AAD foreign via NBTApps,
detection-only. Detail: ../docs/phase18-integration.md.
Before copies: rounds/p18int-before/.

## Phase 19 Team 2 UI note (unit truth, no bundle bump)

Phase 19 note historical: canonical then 9.3.15-rc1 unchanged, no rebuild/relabel. Rails and
the 02/08 centre card drew temperatures with a bare degree
sign and the bank delta with no unit, while 04 cards and the
binding contracts state degC/psi explicitly -- ambiguous at a
glance and inconsistent. Now every temperature reads degC and
every delta (including unknown) reads psi on 01/02/04/08/10,
02 loading/stale/day and 04 stale/day; geometry, targets,
focus, contrast and bundle rails unchanged. Checker
unit_truth_issues + self-tests guard sources and declared
words. Touch beyond proven key row x316..1124 UNVERIFIED.
Hero 2021 LCI lineart (the maintainer car pre-LCI, likeness UNVERIFIED)
personal-use/design-only, out of bundles/export. NBT-AAD
foreign via NBTApps, detection-only. Detail:
../docs/phase19-team2-ui.md. Before copies:
rounds/p19-before/.

## Phase 19 Fix2 UI note (audit C C19-01..04, no bundle bump)

Phase 19 fix historical: canonical then 9.3.15-rc1 unchanged, no rebuild/relabel. Living-doc
truth corrected at source: hero provenance above (sourced
PNGWing 2021 LCI lineart, personal-use/design-only, out of
bundles/export; drawn car is fallback only), DESIGN defaults/
touch geometry/palette/font/tap-demo pinned to layout.py by
checker doc-truth guard. Onboarding bookends 21/25 carry
likeness unverified in-frame (footer caption, night+day;
checker requires it in declared words for every hero screen/
state). Screen 22 headline/body and the gallery Input column
qualify tap as Tap? -- touch beyond proven key row x316..1124
UNVERIFIED, controller proven. NBT-AAD foreign via NBTApps,
detection-only. Detail: ../docs/phase19-fix2-ui.md. Before
copies: rounds/p19fix2-before/.

## Phase 19 Fix2-cycle note (re-audit RCD19-01/02/03, no bundle bump)

Tap equivalence qualified at source: Elements headings and
centre-card actions read tap? = Press if touch works (touch
UNVERIFIED beyond proven key row x316..1124, controller
proven); opening/input-model lines no longer state touch
first-class or tap equivalence unqualified. Checker
tap_qualification_issues now scans this doc + BINDING
equivalence lines and all gallery prose; unit_truth_issues
normalises escape/entity degree/delta forms and declared
oil/Delta variants; legacy Phase-1 HTML + render.py are
labelled historical (render.py guard) and checker-scanned.
Phase 19 fix historical: canonical then 9.3.16-rc1
unchanged, no rebuild/relabel in that cycle.
Detail: ../docs/phase19-fix2-cycle.md.

## Phase 19 INTEGRATION note (historical, shipped 9.3.16-rc1; relabelled since)

Phase 19 INTEGRATION historical bundle truth:
Phase 19 INTEGRATION historical shipped 9.3.16-rc1 relabelled since, slim 8,912,504 B (8.9 MB, 120 entries), full
18,688,407 B (18.7 MB, 215 entries), default 67.0 MB / 106
files (66,951,365 B). Installer rails 13-20, onboarding
21/25, installer states + day relabelled and re-rendered;
unit truth (degC/psi) and likeness-unverified footer
retained. Slim carved 26, conditional, not clean; full
personal-only; UNSIGNED. Hero PNGWing 2021 LCI
personal-use only, out of bundles/export. Touch beyond
proven key row x316..1124 UNVERIFIED. NBT-AAD foreign via
NBTApps, detection-only. Detail:
../docs/phase19-integration.md. Before copies:
rounds/p19int-before/.

## Phase 19 FINAL INTEGRATION note (9.3.17-rc1 relabel)

Bundle truth 9.3.17-rc1: slim 8,913,996 B (8.9 MB, 120
entries), full 18,689,911 B (18.7 MB, 215 entries), default
67.0 MB / 106 files (66,951,365 B). Installer rails 13-20,
onboarding 21/25, installer states + day relabelled and
re-rendered; unit truth (degC/psi), tap? qualification and
likeness-unverified footer retained. Slim carved 26,
conditional, not clean; full personal-only; UNSIGNED.
Hero PNGWing 2021 LCI personal-use only, out of
bundles/export. Touch beyond proven key row x316..1124
UNVERIFIED. NBT-AAD foreign via NBTApps, detection-only.
Detail: ../docs/phase19-integration.md (FINAL section).
Before copies: rounds/p19final-before/.
