# QA Phase 9 — executable emulator walkthrough + write flows (Team 2 UI)

PC only. Nothing on car, nothing pushed, no authors contacted, licences
preserved. Direction (the maintainer): build, don't go read-only — write features
are real usable flows with confirm prompts + Park/speed witness.
AirPlay (271) remains GPL-separate status-only, never Ready (licence,
not a read-only restriction); NBT-AAD Android Auto untouched.
**Mock-tested ≠ car-proven**: every write below ran against `MockCar`
mock ECUs only. Installable/car-proven remains 0%.

## Emulator

`design/src/emulator_phase9.py` — run: `python3 design/src/emulator_phase9.py`
(exit 0). Host renderer/simulator: `MockCar` (36 ECUs, twin DME separate,
faults BDC 804415 + HU B7F8E5), one shared focus model (tap = focus +
activate, rotate clamped no-wrap, Press = tap, Back declared, disabled
tap explains). Screenshots in `design/emulator-phase9/`:

- `screens/` 25 base screens, `states/` 10 state renders (framebuffer
  copies of the checked finals, tap-through verified per target)
- `write-flows/` 19 new write-flow frames w01–w19 (rendered fresh)
- `first-run/` 13-frame fresh-install rehearsal
- `contact-screens-states.png` (2448×2164), `contact-write-flows.png`
  (2920×1398), `contact-first-run.png` (2920×1840), `results.json`

## Tap-through + focus sync (mechanical)

154 target checks across 25 screens + 19 write screens: every target
tapped at its centre — enabled tap moves the same focus ring the
controller uses and activates; rotate then moves **from the tapped
item**, clamped at both ends; Press activates exactly what tap did;
disabled tap explains and neither moves focus nor activates; Back
declared on every screen (no traps). HU targets ≥76×76, primaries
≥88 tall, all inside proven x180..1140 (write screens: min target
296×88, zero zone/size violations; installer desktop rule ≥64/≥72,
actual 224×80+). Caveat unchanged: upstream OwlDrive key row is 36px
tall — our ≥76px targets are mock geometry, still need emulator/car
proof that in-page targets beyond the key row receive taps.

## Write flows (mock ECUs, confirm + witness)

Executed in order, 11 writes logged: `clear_faults(2)`,
`strobe_start(Wig-wag)`, `strobe_stop(hand-back)`,
`exhaust_flap(Open)`, `xdrive(RWD)`, `service_reset(oil)`,
`accent(Copper)`, `launch_arm(0-100)`, `launch_run(3.5s)`,
`tune_write(Map 1)`, `cluster_map(True)`.

Frames: w01 fault-clear confirm (Cancel default, never one tap) →
w02 cleared + Rescan; w03 MStrobe ready (pattern chips Wig-wag/
Alternate/Steady + Start) → w04 running, big STOP default, hand-back;
w05 exhaust flap Open/Auto/Closed → w06 written; w07 xDrive switch to
RWD confirm (Cancel default) → w08 RWD active + Back to AWD; w09
service reset confirm → w10 done; w11 accent Copper applied (MTools
266, AirPlay Notice only / Android Auto Untouched in rail); w12 launch
armed (Cancel arm default) → w13 result 3.5 s mock; w14 tune 272
identify (vendor mock, unconfirmed) → w15 Write Map 1 confirm → w16
writing 62% locked → w17 Map 1 active + Back to Stock; w18 cluster
map on (tools write); w19 xDrive gate-blocked moving (D, 12 km/h,
Switch disabled "park to enable", Back default).

Refusals proven (7): clear without confirm; and at D/12 km/h every
write refused — xDrive, flap, clear, strobe start, tune, service
reset — witness fail (need P + 0 km/h). Final mock state: faults {},
flap Open, xDrive RWD, accent Copper, cluster map on, service reset,
tune Map 1, strobe off, AirPlay "Notice only", NBT-AAD untouched.

## First-run rehearsal (exactly the maintainer's sequence)

Fresh install mock → inventory → dry-run → backup → install → verify →
welcome → touch demo → first-scan ask → scan running (23/36) → scan
done (36 ECUs, 34 clear, 2 faults) → accent → done → launcher.
13 frames in `first-run/`; mock dwell per step in `results.json`,
**mock total 295 s** (inventory 20, dry-run 30, backup 45, install 90,
verify 20, welcome 10, touch 15, scan ask 10, scan 20, scan done 15,
accent 10, done 10, launcher 0). Dwell is a labelled mock estimate,
not a measured car time.

## Performance (HOST ONLY — not HU/QNX numbers)

Median of repeats, this PC, Pillow 3× supersampled renderer:
full-scan grid render (36 cells) 317 ms; fault-list render (36 rows)
378 ms; 1000 tap hit-tests 1.8 ms; mock 36-ECU scan loop <0.1 ms.
These measure the host mock renderer, not the head unit: HU/QNX frame
time remains UNVERIFIED. Hit-testing is not a bottleneck; supersampled
full-frame redraw is the host cost and is not the shipping path.

## Director review + defects fixed at source

All 3 contact sheets viewed, plus 07/12/w03 full-size. Write frames:
clean, fewer words, witness row (Gear/Speed/Lights) consistent,
confirm screens default to Cancel, STOP/Done defaults safe. Defects
found in base screens vs the build direction, fixed at source and
re-rendered (07, 12, 15), specs/gallery regenerated from generators:

1. **12 Service** said "Service reset excluded in v1", rail "Mode
   Read-only", footer "Read-only first" → "confirm first · parked",
   rail "Writes Confirm first", footer "Writes ask first"
   (`render3.py`, `layout.py` WORDS).
2. **07 Fault detail** said "Read-only here", rail "Mode Read-only" →
   "Clear in Service. Confirm first, parked + 0 km/h", rail "Clearing
   In Service / Writes Confirm first", left rail "clear in Service"
   (`render4.py`, WORDS).
3. **15 Dry run** table "267 MService read-first" → "writes confirmed"
   (`render6.py`, WORDS).
4. **Specs/gallery** stale lines (11 ready/running "NOT designed yet",
   12 reset excluded, 07 clear gate-blocked) → updated in
   `gen_screen_specs.py`/`gen_gallery.py`, regenerated
   `SCREEN-SPECS.md`/`GALLERY.md`/gallery sheet (diff = those lines
   only). Scan itself (03/06/23) stays labelled read-only — a scan
   reads; clearing is the write, in Service.

## Triple-check vs upstream touch behaviour

1. **OwlDrive v2.23+ (touch proven)**: invisible-button key row
   x316..1124, keys keep place/width, tap = key. Our targets sit
   inside x180..1140 with fixed footer key row; ≥76px height vs
   upstream 36px row is the documented caveat above — geometry is
   mock-proven, on-car tap receipt beyond the key row is not.
2. **CalgonDD / iDriveDeck (FS controller-only)**: no touch precedent
   to copy; we adopt their focus semantics (one ring, rotate = reading
   order, Press = activate, Back one level) and add tap = focus +
   activate on the same ring, verified mechanically above. Swipe
   remains unverified; every swipe action has a tap equivalent.
3. **Adversarial**: destructive/write actions never default focus
   (Cancel/Done/Back defaults on w01/w07/w09/w15/w19), never one tap,
   moving witness disables + explains, AirPlay/NBT-AAD never targets.

## Checker evidence

`python3 design/src/check_ui.py` exit 0, before and after fixes:
`RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims 26/26,
contrast 36/36, focus 25/25, state focus 99/99 (+6 redirect, 20 N/A =
125), hero band PASS, day contrast 32/32, state dims 10/10,
terminology/gallery PASS, self-test PASS)`.
Emulator exit 0: screens 25, states 10, write 19, first-run 13,
focus_checks 154, writes 11, refusals 7.

Hero v3 stylized likeness remains UNVERIFIED (the maintainer judges). Tune vendor
unconfirmed — w14 identify is mock. Nothing here is car-proven.
