# MDeck Suite Phase 10 — Auditor C: UI / Touch (independent)

Date: 2026-12-14. Scope: `design/` 25 screens (13 HU 1440×540, 7 installer
1280×800, 5 onboarding 1440×540) + 10 state renders in `design/states/` +
`design/hero-car.png`, audited against the actual canonical bundle
`framework/installable-routes/dist/mdeck-suite-9.2.1-rc1.zip`
(19,428,697 B, 181 entries; default `apps/` = connectors 260–270,
optional 271 AirPlay / 272 Tune ×3 / 274 MApps launcher, extras
105/112/118, 273 absent). Every one of the 35 images was viewed
individually. No screens were fixed or redrawn.

## Mechanical checker (run, not trusted blindly)

`python3 design/src/check_ui.py` → exit 0:

> RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims 26/26,
> contrast 36/36, focus 25/25, state focus 99/99 (+6 redirect, 20 N/A =
> 125), hero band PASS, day contrast 32/32, state dims 10/10,
> terminology/gallery PASS, self-test PASS)

That result is real but narrow (finding C-16): the checker validates
hand-declared rects/strings/palette pairs in `design/src/layout.py`,
not the rendered pixels, not the bundle, and not any running code.
Almost every finding below is invisible to it.

## Counts

- **High: 6** (C-01…C-06) — screens promise behaviour/safety the
  9.2.1-rc1 payload does not have, or misstate what will be installed.
- **Medium: 8** (C-07…C-14) — terminology/name drift, focus-order and
  affordance problems, unlabelled mock data, missing sizes/selection.
- **Low: 5** (C-15…C-19) — checker blind spots, hero likeness honesty
  on-screen, small-text/day-coverage gaps, minor visual tightness.

---

## High

### C-01 — Installer screens depict a Windows GUI + USB flow that does not exist in the bundle
Screens 14–20 show a polished 1280×800 wizard: "Found your car",
one-click backup to a "USB drive · MDeck-backup folder" (16),
"Do not unplug the USB drive" progress (17), "every app answered /
Passed" (18), "one click in this installer" rollback (16/19),
"Save plan / Save report" buttons (15/18/20).
Reality in 9.2.1-rc1: `installer.py` is a PC **CLI** that dry-runs /
applies to a *local/synthetic Plugins copy* and explicitly refuses
real head-unit paths; the car step is manual per `INSTALL.md` —
ENET cable, temporary SSH (Bavarian client), inventory
`/var/opt/hmi/data/ID5/Plugins/`, hand-copy folders, rewrite
`gateway-ip.txt` per app, `chmod 755` the `*-qnx`/`fsrender`/`*.sh`
files, read back sha256s, restart iDrive by holding the volume knob.
None of ENET/SSH/gateway-IP/chmod/restart/framework-hash appears on
any installer screen; instead a USB flow that the bundle never
mentions is presented as the mechanism. Anyone rehearsing from these
screens rehearses the wrong install. (16 "Change USB", 17/19
"backup stays on USB", 12 "report to USB" all inherit this.)

### C-02 — 15 dry-run table misstates the default set's identity (mock-data drift)
Screen 15 vs `bundle-manifest.json` `apps[]` in the zip:

| Conn | Screen 15 says | Bundle actually ships |
|---|---|---|
| 260 Gauges | "BoostDeck + MBoost" | MBoost only (single-DME collector; twin-bank is in manifest `missing[]`) |
| 261 Shift | "ShiftDeck + MShift" | MShift only |
| 262 Warm-up | "WarmDeck + MTemps" | MTemps only |
| 263 Launch | "MLaunch + LaunchDeck" | MLaunch only |
| 264 Fault codes | "MCodes + EngineCodes · 36 ECUs" | **HealthOwlFS** (OwlDrive, Y21432J-built, early-beta on W20204I, own ECU list + learned-skip; F90 36-ECU registry scan is in `missing[]`). MCodes is the optional extra at **105**, not 264 |
| 265 | named "**MStrobe**" | menu text "**Strobe**"; note "M5 Competition picture; Park/speed gates OFF" — neither disclosed |
| 266 | named "**MTools**" | menu text "**Tools**" |
| 267 | named "**MService** · writes confirmed" | menu text "**Service**"; CBS/history write is upstream exact-preview |
| 268 Save diagnostics | "SaveDiag · 246 clash / ID6FullSportDeck" | SaveDiag — clash claim unverifiable from bundle |
| 269 Sport | "SportDeck · 244 clash / MHybrid" | SportDeck — clash claim unverifiable from bundle |
| 270 | "**Road Jet** · optional, included" | menu text "**RoadJet**"; it is in default `apps/`, so "optional, included" is self-contradictory, and its ≤8 km/h cutoff is not shown |

The "REPLACES (MAIN) · CLASH RESOLVED" column also asserts legacy
apps are replaced/retired; the bundle installer never deletes foreign
folders and *refuses by name* on a foreign connector clash — the
opposite failure mode, and it has no screen. Screen 14 likewise
asserts "CalgonDD + iDriveDeck · 5 clashes: 243·244·246·247·248" and
"OwlDrive … Never touched", while the bundle itself now *installs*
an OwlDrive app (HealthOwlFS 264, ExhaustOwl extra 118) — "OwlDrive
untouched" (14/15/16/18/19, and onboarding rail) is no longer true
as a blanket statement.

### C-03 — Optional/reserved status is stale: 271 and 274 are installable, extras are invisible
Screen 15 footer: "Not in default: 271 AirPlay notice-only (GPL
receiver separate/excluded) · 272 Tune (conditional)" and "Reserved,
not installed: 273 Updates · 274 launcher". Screen 05 repeats
AirPlay "Notice only / Receiver separate · status only"; screen 01
is a launcher concept whose connector (274) is called reserved in
`SCREEN-SPECS.md`.
Bundle reality: **271 AirPlay is a full optional install**
(`optional-airplay/Airplay/`, receiver binary + GPL source in
`licenses-airplay/`, opt-in only); **274 MApps is a full optional
launcher** (`optional-launcher/`, 34.7 MB uncompressed) that
*replaces* 260/261/262/263/265 and must never be co-installed with
them — a mutual-exclusion the screens never state; **272** is three
mutually exclusive tune options (MHD / bootmod3 / MG Flasher, pick
exactly one after vendor ID), shown only as "conditional"; and the
**extras 105 Engine codes / 112 xDrive / 118 Exhaust** appear on no
screen at all, despite 112/118 being writes (xDrive RWD/AWD,
DSC_G11 unverified; exhaust flap, DME 0x12 only). Only 273
"reserved/absent" is still accurate. There is also **no selection
UI anywhere** for any optional group — the wizard goes inventory →
dry-run → backup with the set already decided.

### C-04 — 11 Strobe promises a Park/speed gate the shipped payload has OFF
Screen 11 is built around the gate: "Parked only", Gear "D — not
parked", Start disabled "park to enable", status "Gate: Blocked",
footer "No start while moving". The bundle manifest note for 265
says the upstream build ships with **Park/speed gates OFF
(MSTROBE_GATES=0)** and parked discipline is the user's until an SDP
rebuild. The design therefore documents the one safety interlock
that the installable candidate does not enforce. Same class, lesser:
10 Launch "Arm timer / parked only" and its moving-gate state, and
12 "Clear faults / Service reset — confirm first · parked", are
design intent, not verified upstream behaviour (12's busy state even
contradicts itself: "Service reset — Excluded in v1 · explains",
while base 12 offers it and 267 MService in the bundle does write).

### C-05 — Onboarding (21–25) describes a first-run guide and capabilities that are not in the payload
- There is **no MDeck first-run guide in 9.2.1-rc1** (upstream menus
  ship; no MDeck-native QNX payload). 18 "open Gauges (260) — a short
  first-run guide walks you through it", 21–25 as a flow, and 25
  "Guide lives in Settings" all promise software that will not
  appear. Opening Gauges opens upstream MBoost.
- 21 "All 36 ECUs — one full scan screen" and 23 "36 ECUs — twin
  DME, KAFAS 0x5D, all modules / Run first scan": 264 is HealthOwlFS
  with its own candidate list/learned-skip and needs the gateway
  reachable (ENET in / gateway awake; diagbridge excluded). 23
  instead asserts "Gateway free — no other app is using the car
  link" as a green precondition, with no ENET/gateway-awake mention.
- 21 "Boost, both banks — left 0x13 · right 0x12": 260 ships the
  upstream **single-DME** collector; bank-balance is host-built only
  (manifest `missing[]`). Screens 02/08 (twin gauges, Δ, "Right bank
  low") inherit this.
- 21/22/25 status rail "Mode: Read-only" for a suite whose default
  set includes writes (265 Strobe, 267 Service CBS) — and 22 "Both
  work everywhere / The ring follows your finger" asserts touch
  behaviour that is unproven on W20204I (RHMI native touch is listed
  UNVERIFIED in `docs/v1-manifest.md` §8; the "proven zone"
  x180..1140 is an emulator/key-row inference, per `layout.py`).
- 24/05 accent: "One accent, every screen. MTools (266) owns it —
  nothing else repaints" + Graphite/Copper swatches. In the bundle
  266 Tools is upstream MTools with an accent map for its own apps;
  it cannot repaint the other upstream apps' baked `.pak` screens,
  and the three named accents are design inventions, not verified
  MTools options. "Change any time in Settings" (24) points at a
  Settings screen (05) that has no connector in the bundle.
- 25 "Rollback kept — restore from the installer any time" repeats
  C-01's one-click fiction.

### C-06 — HU screens 01–13 are a v2 shell, but are presented as the v1 product
01's tiles (Boost / Full Scan / Live Data / Launch / Service /
Settings), 03/06's 36-tile registry grid, 04 Live Data, 05 Settings,
13 Updates have no corresponding connectors in the default set
(Gauges/Shift/Warm-up/Launch/Fault codes/Strobe/Tools/Service/Save
diagnostics/Sport/RoadJet). Shift, Warm-up, Sport and RoadJet — four
of the eleven default apps — have no screen at all, while Live Data,
Settings and Updates have screens but no app. Nothing on the images
labels them "concept / v2 / not in 9.2.1-rc1" (13 alone admits
"273 reserved"). Combined with C-05, a viewer cannot tell which
screens they will actually see after installing the candidate:
answer, none of them — upstream menus ship.

---

## Medium

### C-07 — Terminology drift across screens and vs bundle menu text
Full Scan (01/03/06/09) vs Fault codes (15/264); Boost (01/02) vs
Gauges (15/18/21/25/260); MStrobe (11/15) vs Strobe (bundle);
MTools/MService (15) vs Tools/Service (bundle) vs Service (01/12);
Road Jet (15) vs RoadJet (bundle); "Save report" (07/18/20) vs
"Save diagnostics" (12/15/268) vs "Save plan" (15); "Home" breadcrumb
(01–13) vs "My Vehicle" (21) vs launcher (01); "Read-only" (03/04/06/
21–25) vs "Writes ask first" (12) vs "writes confirmed" (15).
The checker's terminology guard passes because it only forbids a
small stale-term list in the declared `WORDS` strings.

### C-08 — No sizes, no version, no free-space check on any installer screen
No screen names the bundle version (9.2.1-rc1), the zip size
(19.4 MB), the default set's uncompressed size (`apps/` ≈ 67.5 MB,
94 files), or the optional groups' sizes (271 ≈ 2.5 MB, one 272
option ≈ 3.0–7.5 MB, 274 ≈ 34.7 MB, extras ≈ 7.1 MB; whole zip
≈ 127.6 MB uncompressed). 16 explicitly punts: "size measured on
copy". For a head unit with unknown free space, the dry-run (15)
should carry per-app/total sizes; currently a user cannot sanity-
check that the install fits, and cannot confirm which build they
are installing (20's gate checks the *car's* train, never the
bundle's identity/hash).

### C-09 — Focus order: declared-complete but spatially hostile in places
Checker proves completeness/no-traps in `layout.py` declarations.
Reading the declared orders against the images:
- **03 Full Scan**: order ECU1…ECU36 → Rescan, but default focus is
  Rescan (last, clamped). Rotating "forward" from entry does
  nothing; reaching a fault tile means rotating backwards through
  up to 36 stops. 37 stops at 96×76 px with 10 px gaps is also the
  densest touch surface in the set — legal per checker (≥76), the
  least forgiving in a moving/parked-glance context.
- **05 Settings**: Accent → M Dark → Graphite → Copper → Apply →
  Cluster map → Diagnostics. The ring jumps left column → right
  panel swatches → right panel bottom → back to left column lower
  rows. Spatially unpredictable for rotary users.
- **07 Fault detail / 24 Accent**: default (Save report / Use
  accent) is last in order; same clamped-end dead-rotate as 03.
  On 24 the selected swatch wears a white outline while focus wears
  the accent ring on "Use accent" — two ring languages on one
  screen; at a glance the swatch looks focused.
- **22 Touch demo**: default focus is the "Tap me" demo, not Next;
  pressing it presumably does nothing, so the primary path requires
  discovering rotate/tap-to-Next. The screen teaching navigation
  is itself the least direct.
- **13 Updates**: default focus is "Check now — future · parked
  only", a button whose honest behaviour is to refuse. The most
  prominent, pre-focused control on the screen is a no-op.
- **10 gate-moving state**: Arm is disabled but the 0–100 / 100–200
  mode chips still render fully enabled, and default focus lands on
  **Reset** (session-destructive) while moving.
- **09 Diagnostics busy**: "Wait" is default with no timeout,
  progress, or queue position; the on-screen "Back" button and the
  footer "Back — home" duplicate the same escape with different
  labels. "Scan will start when it frees up" also contradicts the
  footer "No queue-jumping".

### C-10 — Status-only rows look tappable; display rails look interactive
05: AirPlay and Android Auto rows are pixel-identical in shape to
the tappable Accent/Cluster map/Diagnostics rows (same card, same
right-aligned value); only the missing "›" and small "status only"
subtext distinguish them — and per C-03 AirPlay's status text is
now wrong anyway. Every HU screen carries left/right rails outside
the proven touch zone labelled only by a tiny "Display only" at the
bottom; the right STATUS rail (x>1140) is exactly where a user will
tap "2 present" / "Connected". The design knows these are dead
zones but communicates it in 13–15 px grey text.

### C-11 — Unlabelled mock data presented as car truth
04 honestly labels "mock values / scalings unverified". Elsewhere
specific invented values render as fact: 01/03/06/07 fault codes
BDC 804415 / HU B7F8E5 "2 present · 2 min ago", 02/08 boost
18.4/18.1 psi Δ0.3/Δ3.6 at 4,850 rpm Gear 4, 10 "Best 3.4 s · Last
3.6 s · 4 runs", 14 "5 clashes", 17 "62%", 18 "every app answered".
As design mocks this is normal; as the only visual record of the
product it will be read (and has been read) as capability evidence.
03-partial state arithmetic is also muddy: "23/36 asked · 2 faults ·
1 no answer · 13 not asked" sums past 36 unless "asked" silently
includes the no-answer.

### C-12 — Contrast: palette pairs pass; rendered reality is thinner
Night 36/36 and day 32/32 declared pairs pass WCAG body ≥4.5
(worst night: dim on panel-focus 5.79; worst day: ok on panel-focus
4.70 — close to the floor, and that is before HU glare/ageing).
But: (a) only 2 of 25 screens have day renders (01, 02) — the day
palette for installer, onboarding, scan grid, warnings is asserted,
not shown; (b) disabled text (11 Start, 17 Back locked, 10 Arm
while moving) is intentionally dimmed below body contrast and is
the text explaining *why* — the reason-giving sublabels ("park to
enable") are the smallest, dimmest text on their screens; (c) small
text is pervasive: 15 px table/footer/body on 1440×540 and 1280×800
(15's dry-run rows, footers, rail sublabels) is ~2.5 mm cap-height
class on a 10.25″ HU — legible parked, marginal at a glance;
(d) semantic colour is load-bearing (green clear / red fault / amber
warn) with text labels present — good — except 03/06's grid where
"clear" is small green text repeated 34× and fault tiles rely on
fill + code.

### C-13 — Installer flow gaps vs bundle failure modes
No screens for: foreign-connector refusal (the bundle's headline
hardening), framework-hash mismatch (INSTALL.md step 2, distinct
from 20's train gate), gateway-IP entry/discovery, optional-group
selection (C-03), 274-vs-individual-apps exclusion, tune-vendor
identification, AirPlay GPL opt-in consent, chmod/restart steps,
or post-install per-app first-open verification (18 claims "every
app answered" with no per-app list — HealthOwlFS load on W20204I
is precisely the unproven one). 20's gate also tells the user to
"Save a report below and send it" — to whom, via what, is undefined,
and the bundle has no report feature. 14-nocar state's "No answer
on the cable / USB link" again invents the USB link (C-01).

### C-14 — 18 Verify overclaims; 19 Rollback under-specifies
18 "All checks passed / MDeck is in" with rows Passed/Untouched/
Kept is a stronger claim than the bundle can make pre-car-proof
(0/11 car-proven as a set; HealthOwlFS early-beta; MStrobe gates
off). No screen carries an "rc / not yet car-proven" marker
anywhere in 14–20 or 21–25. 19 says settings/accent "go back …
From backup", but the bundle backup is plugin folders; accent/
saved-values restoration is not in `installer.py`'s journal model
(added/replaced folders only).

---

## Low

### C-15 — Hero likeness: honest in docs, unlabelled on screen
`design/HERO-JUDGEMENT.md` is admirably blunt (likeness UNVERIFIED,
stylized, kidney glyph wrong in profile, generic wheels not the maintainer's
S101SC, colour/stance unknown, "almost exact" not claimed).
The screens are not: 01 labels it "YOUR CAR / M5 F90 / Pre-LCI ·
twin DME", 21/25 present it uncaptioned. Viewed at full size
(`hero-car.png`): long flat deck and sail-like C-pillar read
coupe-ish, both kidney slivers + twin hex DRLs float on the flank
in pure profile, front intake is a black trapezoid, mirror is a
chunky wedge, door handles float, shark fin is a plain triangle,
near-side exhaust pair is correct-for-profile. It reads "dark BMW-ish
sedan", not the maintainer's car. Either caption it as illustration in-product
or accept the doc/screen honesty gap. (Decision already pending
the maintainer per the judgement pack; this audit only flags the on-screen
claim.)

### C-16 — Checker blind spots (why ALL PASS ≠ UI truth)
`check_ui.py` checks: declared rects in `layout.py` (hand-mirrored
from render code — a render/layout divergence passes silently),
declared `WORDS` strings (not OCR of the PNGs), declared palette
pairs (not sampled pixels, gradients, glow, hero, or swatch fills),
declared focus orders (not implemented behaviour), exact PNG
dimensions, and a forbidden-term list that itself encodes the stale
271/274 status (it *requires* "271 AirPlay notice-only" on 15 and
flags "271 optional" as stale — the checker now actively prevents
correcting C-03). It has no bundle-manifest cross-check, so C-02/
C-03/C-08 drift is structurally undetectable by it. Its negative
self-tests are good; its scope is geometry, not truth.

### C-17 — Touch-target legality vs usability margin
All HU targets ≥76 px, primaries ≥88, gaps ≥10, inside x180..1140 —
pass. Margins are thinnest where it matters: 03 grid 96×76/10 px
gaps (C-09), 05 swatches 124×84, 10/11/13 secondary buttons
152×88 hard against the primary. Installer buttons (224–380×80)
are generous. Nothing exceeds the proven zone except display rails
(C-10). No target is undersize; several are exactly at the floor
with no allowance for HU touch miscalibration, which is itself
unmeasured on this car.

### C-18 — Minor visual defects
12 Service: fourth row's bottom sits ~14 px from the panel edge
(tighter than every other screen's padding; reads as clipped at
thumbnail size). 01/21/25 hero car overlaps nothing but sits low
with dead space above the roofline. 15 table rows are 29 px pitch
with 15 px text — dense vs the rest of the system. 17 progress:
"Step 3 of 5" inside the card while the rail highlights step 4
Install — two step counters disagreeing on one screen. 24 swatch
labels sit on near-black pills over saturated fills (legible, but
the M Dark swatch's red third dominates the "accent" it names).

### C-19 — Clock/status fiction consistency
Every HU screen shows 20:43, including both day-palette states
(01-day, 02-day) — day mode at 20:43 with no explanation of what
triggers day/night (HU ambient? manual? MTools?). 05 has no
day/night control; 24 accent picker has no day/night step. If day
palette is a real feature, its switch has no screen; if it is
exploratory, the two day states overstate coverage (C-12a).

---

## What is genuinely good (verified by viewing)

- Consistent design system across all 35 images: one accent, one
  focus-ring language, footer input hints (Tap/Rotate/Press/Back)
  on every HU screen, status rail in a fixed place.
- Honest state design where it exists: boost loading/stale shows
  "-- / NO ANSWER / Balance unknown" rather than frozen values;
  livedata-stale likewise; scan-partial labels itself partial;
  installer-error/nocar states fail closed with "Nothing changed".
- Disabled-with-reason pattern (11 Start, 10 Arm, 17 Back locked)
  and safe defaults on destructive screens (19 Keep MDeck focused,
  12 Save diagnostics first, Clear faults last).
- Word counts are disciplined (24–58 words HU, ≤107 installer);
  screens are glanceable and uncluttered at full size.
- Geometry/dimension/contrast declarations are mechanically
  enforced with negative self-tests — the floor is solid; the
  findings above are about truth-to-bundle and usability margin,
  not sloppiness.

## Bottom line

As a design system the 25+10 set is coherent and checker-clean.
As a description of **9.2.1-rc1** it is one phase stale: it
documents a USB GUI installer, a notice-only AirPlay, a reserved
launcher, a 36-ECU registry scan, twin-bank boost, a gated strobe,
a first-run guide and a read-only mode — none of which the
candidate contains — while omitting the optional groups, extras,
sizes, version, and manual ENET/SSH reality that it does contain.
Fixing that is a redraw/relabel decision for the parent/the maintainer; per
task, nothing was changed.

---

## RE-AUDIT (Phase 10 fix round vs 9.3.0 bundle truth)

Date: 2026-12-14. Re-auditor C. Read `docs/phase10-ui-fix.md`;
viewed gallery contact sheet (all 25) plus full-size 01, 05, 11,
14–20, 21, 23, 24, 25 and states 01-day, 03-partial,
10-gate-moving, 14-nocar. Ran checker; cross-checked installer
screens against the actual 9.3.0 bundles in
`framework/installable-routes/dist/` (manifest + INSTALL.md +
installer.py inside the zip), not the 9.2.1-rc1 the fix targeted.

Checker: `python3 design/src/check_ui.py` → exit 0, ALL CHECKS
PASS (HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36,
focus 25/25, state focus 99/99 +6 redirect +20 N/A, hero band
PASS, day contrast 32/32 worst 5.10:1, state dims 10/10,
terminology/gallery PASS, self-test PASS). Confirmed as claimed.

### 9.3.0 truth the screens do not yet carry

Screens/checker/gallery/user-guide still state 9.2.1-rc1
throughout; no "9.3.0" anywhere in `design/` or the guide.

| Item | Screens say (9.2.1) | 9.3.0-rc1 actual |
|---|---|---|
| Version / zip | 9.2.1-rc1, 19.4 MB | full `mdeck-suite-9.3.0-rc1.zip` 18,653,669 B (18.7 MB, 215 entries, 126.9 MB uncompressed); **plus slim variant** `…-9.3.0-rc1-slim.zip` 8,878,403 B, apps-only, no personal-only/GPL payload — no screen mentions slim/full choice |
| Default set | 67.5 MB | 66,939,321 B = **66.9 MB, 106 files** (11 apps 260–270, same connectors) |
| Per-app (15) | 260 9.4 / 262 8.8 / 263 12.8 / 265 3.2 / 266 11.0 / 267 12.9 / 268 1.7 MB | 9.3 / 8.7 / 12.7 / 3.1 / 10.9 / 12.8 / 1.6 MB (261 5.3, 264 1.9, 269 0.3, 270 0.4 unchanged) |
| 264 exact-36 seed | "possible next bundle / not in 9.2.1-rc1 / upstream list, learned-skip" (21, 23) | **Shipped**: `apps/HealthOwlFS/units.prefs` in both zips, verified 36 ones in the 76-position mask; manifest: "exact-36 asked set via units.prefs seed (delete to re-discover)"; registry presentation still missing[] (SDP). Screens now understate 264 |
| 265 Strobe | menu "Strobe", gates OFF | menu text now **"Strobe (parked only)"**; gates still OFF (`MSTROBE_GATES=0`, manifest + INSTALL.md) — screens' gates-OFF warning remains correct and necessary |
| Optional | 271 2.5 MB GPL opt-in; 272 3.0/4.4/7.7 pick-1; 274 34.7 instead-of; extras 105/112/118 | 271 **2.4 MB**, tune **3.0/4.3/7.6 MB**, 274 34.7 MB, extras 7.1 MB — sizes ~right; but 271/272/**105 are now PERSONAL-ONLY** (`--allow-personal-only` required; AirPlay corresponding-source hash mismatch B-2; MCodes private DTC titles B-1), excluded from slim. Screen 15's single extras checkbox lumps personal-only 105 with 112/118; no personal-only consent wording |
| Installer flow | CLI dry-run + manual SSH, concept wizard | Still true: 9.3.0 `installer.py` (39.5 KB) is dry-run/synthetic-apply, refuses real HU paths/`--apply`, foreign connector/diagbridge refuse-by-name. New unscreened gates: verify external `.zip.sha256` sidecar **before extracting/running** (refuses without `--sha256-file`/`--expected-sha256`), internal manifest hash chain, `--allow-personal-only`, gateway auto-discovery exception for HealthOwlFS/ExhaustOwl (keep "auto", not stamped) |

### Verdict per finding

- **C-01 High — FIXED.** 14–20 + nocar relabelled "Installer
  plan · concept wizard", CLI + ENET/temporary-SSH/gateway-ip/
  chmod 755/sha256/volume-knob stated on screen, USB/one-click/
  Save-report gone (16's "PC/USB outside Plugins/" is a backup
  destination, not the mechanism — acceptable). Flow still
  matches 9.3.0 installer.py.
- **C-02 High — PARTIAL (9.3.0 drift).** Table identity fixed
  (HealthOwlFS 264, right-bank-only 260, gates OFF 265, CBS
  write 267, ≤8 km/h 270, refuse-by-name). Stale vs 9.3.0:
  265 menu text, 264 seed, per-app sizes (table above).
- **C-03 High — PARTIAL (9.3.0 drift).** Optional selection
  with checkboxes/exclusion/extras present and correct in
  structure; slim variant, personal-only gate and B-1/B-2
  status absent; sizes 0.1 MB stale.
- **C-04 High — FIXED.** Gates-OFF banner/rail/footer on 11,
  repeated 15/18/21/25; verified still OFF in 9.3.0. Native
  gate remains concept-only, now labelled as such.
- **C-05 High — PARTIAL.** Guide-concept, single-bank 260,
  touch UNVERIFIED, Tools-owned accent, manual-SSH rollback
  all labelled (21/23/24/25 viewed). Exact-36 seed lines on
  21/23 are now false for 9.3.0 (seed ships; guide itself
  still does not).
- **C-06 High — FIXED (disclosure).** 01–13 carry native-
  concept/example labelling; Shift/Warm-up/Sport/RoadJet still
  have no screens and Live Data/Settings/Updates still have
  no connector — remaining by design, no longer misleading.
- **C-07 Med — PARTIAL (minor).** Terminology unified as
  claimed; residual drift is the 9.3.0 "Strobe (parked only)"
  menu text and concept-only Home/My Vehicle/Live Data names.
- **C-08 Med — REOPENED (stale).** Version/sizes/free-space
  now present on every installer screen — but they are
  9.2.1-rc1 numbers (19.4/67.5 MB) against a 9.3.0 bundle
  (18.7 or 8.9 MB zip / 66.9 MB default). A user checking
  free space or bundle identity from these screens checks
  the wrong build.
- **C-09 Med — FIXED.** Defaults verified in checker output
  and viewed screens (03 Rescan, 22 Next, 24 M Dark +
  SELECTED/focus labels, 13 Back with Check-now disabled,
  10-gate chips/Reset locked with Back default, 09 Back).
  03 grid density (37 stops, 96×76) remains, as a concept.
- **C-10 Med — FIXED.** 05 status rows flat with amber
  "STATUS ONLY — NOT TAPPABLE"; amber DISPLAY ONLY rails on
  viewed HU/state screens.
- **C-11 Med — FIXED (substantially).** Example/mock labels
  on viewed screens; partial arithmetic now 20+2+1+13=36.
  Residual: 01 status rail still shows "2 present" without
  an example tag in the rail itself (tile + footer carry it).
- **C-12 Med — PARTIAL (remaining).** Day worst pair
  4.70→5.10:1 verified; disabled reasons amber/readable.
  Day renders still only 01/02; 15 px table/footer text
  unchanged. Coverage gap now stated on 05/gallery.
- **C-13 Med — PARTIAL.** Refusal/hash/diagbridge/GPL/
  gateway/chmod/per-app-proof screens present (20/14/16/18
  viewed). 9.3.0's sidecar-verify-first, personal-only and
  slim/full gates have no screen or line.
- **C-14 Med — FIXED.** 18 "Copy verified — not car-proven
  (0/11 as a set)", 264 unproven + gates OFF called out;
  19 manual-SSH rollback, accent manual.
- **C-15 Low — FIXED (caption).** "ILLUSTRATION · likeness
  unverified" on 01/21/25/day viewed. Likeness itself
  unchanged — the maintainer's judgement, correctly not claimed fixed.
- **C-16 Low — REOPENED (same trap, new version).** Guards
  genuinely added (focus-hostile, never-default, state words,
  render-source cross-check, negative self-tests). But the
  checker now *requires* "9.2.1-rc1", "19.4 MB", "67.5 MB"
  and "units.prefs not in 9.2.1-rc1" — it actively prevents
  correcting C-02/C-05/C-08 to 9.3.0, and still has no
  bundle-manifest cross-check, which is exactly how this
  drift passed ALL CHECKS PASS.
- **C-17 Low — PARTIAL (remaining by design).** No target
  shrunk, 10 gained Back in-zone; floor-size targets and
  03 density unchanged.
- **C-18 Low — FIXED.** 17 "Step 4 of 5" agrees with rail;
  24 ring languages labelled; 12 padding per gallery.
- **C-19 Low — FIXED.** Day states 10:43, "day palette
  concept · switch TBD" on day screens + 05.

### Re-audit counts

- **Fixed: 10** (C-01, C-04, C-06, C-09, C-10, C-11, C-14,
  C-15, C-18, C-19)
- **Partial / remaining: 7** (C-02, C-03, C-05, C-07, C-12,
  C-13, C-17) — of these C-02/C-03/C-05/C-07 were fixed
  correctly against 9.2.1-rc1 and are partial only because
  9.3.0 moved; C-12/C-17 are genuine remaining margins.
- **Reopened / stale: 2** (C-08, C-16)
- High: 3 fixed, 3 partial (all 9.3.0 drift, no safety
  regression — strobe gates-OFF and concept labelling hold).
  No new High. The one action that closes most of the
  remainder is a 9.3.0 relabel pass (version/sizes/seed/
  menu text/slim+personal-only) **plus** making the checker
  read bundle-manifest.json instead of hard-coding version
  strings, so the next bundle bump fails the checker instead
  of passing it. Nothing was changed by this re-audit.

## FINAL RE-AUDIT (FIX2 UI relabel vs current 9.3.1-rc1 dist)

Date: 2026-12-14. Independent final re-auditor C. Read the re-audit
verdicts above + `docs/phase10-ui-fix2.md`. Viewed contact sheet
(all 25) plus full-size 03, 05, 11, 14, 15, 16, 18, 20, 21, 23.
Ran `python3 design/src/check_ui.py` myself and cross-checked
against the actual current dist zips/manifests + sidecars, not
the fix doc's numbers.

### Timing trap found (checker works; screens stale again, minor)

FIX2 was correct against the intermediate 9.3.1-rc1 it targeted
(slim 8,882,741 B, full 18,658,930 B, default 66.9 MB). At
11:52 UTC dist was rebuilt under the **same version name**
9.3.1-rc1 (licence assets): slim now 8,900,824 B, full
18,700,554 B, default **67.0 MB** (106 files); sidecars verify OK
against the new zips. Screens/gallery/guide still carry 66.9 MB
(14, 15, GALLERY.md) and the guide's exact byte counts + sha256
values are the intermediate build's. My checker run therefore
**FAILS** (exit 1): HU touch 18/18, installer 7/7, dims 26/26,
contrast 36/36, focus 25/25, state focus 99/99 +6 +20, hero PASS,
day 32/32, state dims 10/10 — but terminology/gallery FAIL and
self-test FAIL, both solely on bundle-truth `67.0 MB` (14/15/
gallery) and guide exact `8,900,824` / `18,700,554` / `67.0 MB`.
Rounded slim 8.9 / full 18.7 and every per-app rounded size still
match. This is C-16's trap closed in practice: the runtime
manifest cross-check caught a same-version rebuild the old
hard-coded checker would have passed. Fix is a relabel of
66.9→67.0 (14/15/gallery/guide) + guide exact bytes/hashes;
until then do not quote the guide hashes as current.

### Verdict per previously partial/reopened finding

- **C-02 High — PARTIAL (minor, new drift only).** Viewed 15:
  table identity, per-app sizes, exact-36 seed shipped, gateway
  auto, "Strobe (parked only)" + gates OFF all correct vs current
  manifest. Only the header total 66.9 vs current 67.0 MB is stale.
- **C-03 High — FIXED.** Slim/full choice (14), personal-only
  271/272/105 with `--allow-personal-only`, slim = default only,
  sizes 2.4 / 3.0/4.3/7.6 / 6.9 / 0.1 ea all viewed on 14/15 and
  match manifest (personal-only [105, 271, 272]). Cross-audit
  flag for B: user-guide still calls slim a "Clean default set";
  FIX2 licence verdict is slim *conditional, not clean* — guide
  wording should follow, checker does not catch it.
- **C-05 High — FIXED.** 21/23 viewed: exact-36 seed shipped
  (units.prefs), delete-to-re-discover, guide concept-only,
  single-bank 260, gates OFF 265. Seed verified inside both
  current zips (`apps/HealthOwlFS/units.prefs`).
- **C-07 Med — FIXED.** "Strobe (parked only)" exact menu text on
  11/15/21/25 + gallery; gates-OFF/no-interlock retained.
  Concept-only names remain labelled concept, by design.
- **C-08 Med — PARTIAL (was reopened).** Family/slim/full rounded
  truth present and correct on 14–20; default total and guide
  exact values stale after the 11:52 same-version rebuild (above).
- **C-12 Med — PARTIAL (remaining, unchanged).** Day renders only
  01/02, 15 px table text; day contrast 32/32 worst 5.10:1.
- **C-13 Med — FIXED.** Sidecar-verify-first (14/20), personal-only
  + slim/full gates (14/15/20), gateway-auto exception
  HealthOwlFS/ExhaustOwl (15/16/18) all viewed and match manifest
  gateway-auto set.
- **C-16 Low — FIXED (mechanism).** `bundle_truth.py` discovers
  highest slim+full pair, derives truth from bundle-manifest.json;
  no version/size literals in required-word tables; negative
  self-tests present. Proven live twice: mid-FIX2 bump and my
  FAIL run above. The current FAIL is the checker working, not a
  blind spot (the coupled "clean vs real manifest" self-test
  failing on the same stale screens is expected, not a defect).
- **C-17 Low — PARTIAL (remaining by design, unchanged).**
  Floor-size targets / 03 density (37 stops, 96×76) unchanged.

Previously fixed C-01/C-04/C-06/C-09/C-10/C-11/C-14/C-15/C-18/
C-19 stand (spot-viewed 03/05/11/18/21 consistent).

### Final counts (19 findings)

- **Fixed: 15** (C-01, C-03, C-04, C-05, C-06, C-07, C-09, C-10,
  C-11, C-13, C-14, C-15, C-16, C-18, C-19)
- **Partial: 4** (C-02, C-08 — both solely the 66.9→67.0 /
  guide-exact drift from the 11:52 same-version rebuild;
  C-12, C-17 — remaining margins by design)
- **Remaining/reopened: 0.** High: 5 fixed, 1 partial (C-02,
  0.1 MB total only, no safety regression). Against the
  intermediate build FIX2 targeted, counts would have been
  17 fixed / 2 partial. One relabel pass (66.9→67.0 + guide
  exact bytes/hashes + slim "clean" wording) closes C-02/C-08;
  native screens/guide/twin-bank/gated-Strobe/day palette remain
  concept until SDP build, hero likeness the maintainer's call, 0/11
  car-proof unchanged. Nothing was changed by this re-audit
  except this appended verdict.
