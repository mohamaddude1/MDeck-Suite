# Merge plan — CalgonDD Custom ID6 Apps + iDriveDeck for the maintainer's F90

Team B (merge design), 2026-12-13. Local design only: nothing installed on the
car, nothing pushed, no authors contacted.

Car pinned: 2019 F90 M5 pre-LCI, G30/S15A, HU_NBT2 ID6, `NBTevo_W20204I`,
1440x540, twin-DME S63, CalgonDD already installed, Sq00ky NBT-AAD v1.9.131
Android Auto via NBTApps (kombi-player), iDriveDeck proven on this exact car.
Known pre-existing faults (do not worsen, do not claim to fix): BMW nav not on
cluster, service/Check Control missing in HU, unknown CAN-filter box on HU CAN
pins, kombi-player DisplaySink timeout.

## Evidence base and its limits

Read: `research_notes/nbt-id6-github-survey-20261213/report.md` (§A/§B + fault
conclusion), `research_notes/calgondd-mstrobe-turn-signals/report.md`, both
repos' public READMEs (fetched 2026-12-13), and — once Team A's clones landed
in `repos/` — plain-text inspection of both source trees (no code executed, no
binaries run). Clone-verified facts below cite file paths. Everything else is
survey/README level and marked as such.

**Installer-conflict conclusions are repo-source-based, pending binary
verification.** the maintainer is putting the iDriveDeck installer binary on Google Drive
for Team A to static-inspect (not present at the 20:45 check); the shipped
binary may lag or lead the cloned source. A CalgonDD installer binary would
help the same comparison on that side. Do not execute either binary.

Corrections to the survey found in source:

1. **MStrobe does have Park/speed gate code** (`mstrobe_worker.c`,
   `parking_status()`: EGS 0x18 gear + DME 0x12 speed, checked before the run
   and every step) — but it is **compiled out by default**
   (`MSTROBE_GATES 0`, owner's track-test request). The README's "no Park or
   speed check" describes the shipped build, not the codebase. Merged build:
   compile with gates on (see Safety).
2. **The two suites were designed to coexist** — CalgonDD deliberately picked
   connector IDs clear of iDriveDeck's (`source/coexist_test.go`) and both
   share the same diagnostic-lease protocol (loopback UDP 42861, 500 ms lease;
   `diagnostic_lease.h` in both trees). But that coexistence list is now
   **stale**: iDriveDeck has since added apps whose connector IDs collide with
   CalgonDD's (table in Installer conflicts). Co-install is intended, not
   currently guaranteed.
3. **iDriveDeck is MIT** (`source/LICENSE`, "ID6 Apps contributors") despite
   no licence file at repo root and third-party write-ups saying "no licence".
   CalgonDD is MIT too and already carries iDriveDeck's MIT notice in
   `source/third-party/`. Code-merge is licence-feasible (see Licence).

## Overlap / dedupe table

Verdicts are for **this car** (F90 S63 petrol, W20204I, NBT-AAD present), not
for either suite in general. "Merge" = one app survives, porting the named
features from the loser; the loser is not installed.

| Function | CalgonDD | iDriveDeck | Verdict | Reason |
|---|---|---|---|---|
| Gauges | MBoost: 9 gauges, 31 signals, bar/dial, alerts+chime, petrol only, diesel variant | BoostDeck: 9 configurable gauges, bar/dial, alerts+chime, separate petrol/diesel layouts, proven on the maintainer's car | **MERGE — BoostDeck base, drop MBoost entry** | Near-identical feature sets (shared ancestry). BoostDeck is the one proven on W20204I/F90; port any MBoost-only signals/alerts after a signal-definition diff. One collector, one settings store. Twin-DME signal definitions (which DME, 0x12 vs 0x13) must be diffed in clone — not yet verified. |
| Shift light | MShift: rev bar, speed, **current gear**, shift point 5,500–7,000 | ShiftDeck: speed, RPM bar (10 rpm steps), shift light 6,000–8,000 | **MERGE — ShiftDeck base + MShift gear display, drop MShift entry** | S63 revs past MShift's 7,000 cap; ShiftDeck's range fits the car. Gear readout is MShift's one real extra. |
| Warm-up | MTemps: oil/coolant/gearbox, **configurable targets**, time estimate, rev guide | WarmDeck: same three temps, fixed targets 85/75/40 °C, ETA + advisory RPM guide, reads only while open | **MERGE — one Warm-up app** | Same sensors, same defaults (MTemps defaults are WarmDeck's targets). Keep WarmDeck's read-only-while-open discipline + MTemps target configurability. Name TBD by UI team. |
| Launch timer | MLaunch: 0-60/0-100/60-130/100-200 mph **and** km/h sets incl. 0-200, start tree, split, peak speed, gap-to-best, saved records | LaunchDeck: 0-60, 60-130, 0-100, 100-200, green Ready check, last 3 per mode, dedicated telemetry port | **KEEP MLaunch, drop LaunchDeck** | MLaunch is strictly richer for a km/h car; port LaunchDeck's explicit Ready state. Records/settings migration: MLaunch format wins. |
| Fault codes | MCodes: engine codes read/clear, battery voltage, **exhaust-flap control** (S63TU command untested), clear asks first | Engine Fault Codes: DME codes + descriptions, **re-reads after clear** and reports remaining | **MERGE — MCodes shell + EngineCodes description/re-read behaviour** | Neither does the 36-ECU scan (issue #34); merged app is the home for that later. Flap control is a write — gated, see Safety. DME-only labelling must be honest in UI ("Engine", not "Vehicle"). |
| Light show | MStrobe: front/rear/covert/custom/police patterns, lamp tests, car picture (incl. M5 Competition), FEM/BDC/FRM3 detection; BDC family **not car-tested**, front indicators virtual on F90/FLM01 | BEAMer: Front/Rear/Both/Insane, speed ≤8 km/h checked per step, F3x-tested, Gxx untested | **KEEP MStrobe (gates compiled in), drop BEAMer** | MStrobe is richer and its F90 limits are already mapped (MLights research: 0x0D/0x0E virtual, mirrors work, FLM01 routine unmapped). BEAMer's per-step speed check is the behaviour to copy, not its code. Front-indicator patterns must degrade to mirror/rear on FLM01 cars, labelled as such. |
| Accent / effects | MTools: snow/rain/meteor, **22 + custom accent**, own car picture (378x243, auto-revert safety), Restart iDrive; accent recolours CalgonDD app buttons | iDrive Appearance (DeckAppearance): snow/rain, separate 20-colour palettes for factory UI and iDriveDeck, Restart iDrive in parent menu | **KEEP MTools as sole accent owner, drop iDrive Appearance** | One accent owner only — two writers patching the same factory UI files is the fastest route to a boot loop. MTools wins: custom hue, car picture with 3-failed-boots auto-revert, already installed. Merged apps must read MTools' accent (extend `accent-apps.map` to merged set) instead of shipping their own palette. Connector clash also forces this (243, below). |
| AirPlay mirroring | Airplay: iPhone Screen Mirroring + sound, needs wireless CarPlay, GPL-3 receiver as separate program; frozen-CarPlay-picture auto-fix **off** on W20204I (manual MENU>CarPlay fix) | — (Wired CarPlay / CarPlayDeck are different things, below) | **KEEP Airplay, optional install** | Unique to CalgonDD. Value depends on iPhone use; keep as opt-in tick, document the manual fix for W20204I. GPL receiver stays a separate process/binary. |
| Service history | MService: view/add/delete-own/restore HU service history, exact-bytes preview, saved copies survive reinstall; newer builds add service-status/reset (not car-tested at survey time) | — | **KEEP MService, read-first** | Unique, and directly relevant to the maintainer's missing service data — as a *probe* first. History write + CBS reset are writes: gated/excluded v1 (Safety). Never present it as fixing the missing Check Control. |
| Diagnostics snapshot | Save Diagnostics + installer Pull diagnostics | Trio Collector (PC-side), ID6 App Updates menu | **KEEP SaveDiag + Pull diagnostics** | Proven fault-evidence path (issue #34). Keep upstream SaveDiag cap 3 MiB / 100 MiB free floor / ≤5 snapshots (Phase 5 correction; earlier 15 MB was wrong). |
| MHD control | MHDLive: maps 1-4, exhaust, Max Cooling, **engine read-back per tile**, Classic/V2 look | MHD+ Suite: 4 map slots, Exhaust Flap + Max Cooling under Options, last-accepted state | **MERGE — MHDLive shell, drop MHD+ entry; install only if tune confirmed** | Read-back beats last-accepted. the maintainer's tune platform is unconfirmed (tune present, vendor unknown) — profile-gate: no tune app installed until identified, never two tune apps. |
| bootmod3 | BM3: maps/burbles/flap/Active Sound, tune question before anything sent, read-back; untested on car | Bootmod3 Suite: maps/flap/Active Sound/burbles, MOST fallback; burbles need HSFZ | **KEEP CalgonDD BM3, drop Bootmod3 Suite; excluded v1 unless tune matches** | Same function; CalgonDD's confirm-before-send + read-back is the safer pattern. Unofficial/trademark notices retained. |
| MG Flasher | MGFlasher: slots/burbles/flap/Max Cooling/Valet/antilag/ethanol/radiator flap, setup question + DME gen; untested | MG Flasher: slots/burbles/Max Cooling | **KEEP CalgonDD MGFlasher, drop iDriveDeck's; excluded v1 unless tune matches** | Superset, same reasoning as BM3. One tune app total on the car, enforced by installer (both suites already enforce BM3⊥MGFlasher; merged installer extends it across all three vendors). |
| Hybrid | MHybrid: HV battery live + detail, read-only, untested | HybridDeck: PHEV charge/health/power/voltage/current/temps | **DROP BOTH for F90** | F90 is not a PHEV. Profile-gate out; keep code upstream for other cars. (Also a connector clash: 244.) |
| Diesel DPF | (MBoost/MTemps diesel readings) | DPFDeck: particulate filter + regen status | **DROP for F90** | Petrol car. Profile-gate out. |
| Sport / G-force | — | SportDeck: performance data, G-force plot | **KEEP SportDeck (renumbered connector)** | Unique, read-only. Readouts depend on vehicle signals — verify S63/G30 signal availability in clone before promising tiles. |
| Game | Game Room (separate repo, beta, 1280x480-tested) | Road Jet: throttle/steering jet, ≤8 km/h, pauses without speed data | **KEEP Road Jet optional, Game Room out of scope** | Road Jet is in-bundle and speed-gated; Game Room is a separate beta platform, untested at 1440x540. |
| xDrive RWD | — | xDrive Control (experimental): G-series DSC needs engine off, Park + zero speed | **EXCLUDE v1** | Write to DSC/LMV on an M xDrive car with an unknown CAN box fitted. Revisit only as a deliberate parked experiment after the fault picture clears. |
| HUD gauges | — | HUD Gauges: retired from installer; **unavailable when NBT-AAD installed, even stopped** | **DROP** | Upstream-retired and hard-blocked by NBT-AAD. Do not resurrect. |
| CarPlay extras | — | Wired CarPlay (needs activated factory CarPlay), CarPlayDeck (nav settings for cluster/HUD), opt-in CarPlay Advanced HUD (st1ng) | **DROP / EXCLUDE** | Cluster/HUD channel contention with kombi-player; G-series KOMBI path already faulting. No new cluster/HUD senders in v1. |
| Wired Android Auto | — | Wired AA via NBTApps agent | **DROP** | Second AA path next to NBT-AAD v1.9.131. Forbidden (see NBT-AAD). |
| M Apps bundle | MApps: MShift+MBoost+MTemps+MLaunch+MStrobe in one plugin, left strip; installer enforces MApps XOR the five | ID6LibraryLab + ID6Full* fullscreen variants of each app | **ADOPT as UI model, not as-is** | Proof a single-plugin launcher works in this framework — and proof of its cost (one connector, shared action IDs, all-or-nothing install). See launcher decision. |
| Updates menu | — (desktop installer only) | ID6 App Updates (future signed USB updates) + ID6LibraryLab | **KEEP concept, one entry** | Merged suite gets one updates entry; v1 updates still via desktop installer. Signing design TBD — do not ship unsigned USB update path. |
| M Memory | Preview (F-series M, beta, per release notes) | — | **WATCH, exclude v1** | Untested preview; revisit when car-tested. |
| Restart iDrive | In MTools | In iDrive Appearance parent | **KEEP once (MTools)** | Falls out of accent-owner decision. |

Net merged set for the F90 profile (v1): Gauges (BoostDeck-based), Shift
(ShiftDeck+gear), Warm-up, MLaunch, MCodes-merged, MStrobe (gated), MTools
(accent owner), MService (read-first), SaveDiag, SportDeck, Road Jet
(optional), Airplay (optional), one tune app **only if** tune vendor confirmed,
one Updates entry. That is ~11–13 My Vehicle entries vs ~25 if both suites
were installed whole — dedupe is most of the UI win before any reskin.

## Single launcher vs co-install bundle

**Decision: v1 is a co-install bundle behind one installer and one design
system; a single-launcher shell is a phase-2 option built on top of the same
workers, not a rewrite.**

Why not one mega-plugin now:

- **Menu registration is per-plugin-folder.** Each app is a folder under
  `/var/opt/hmi/data/ID5/Plugins/<Name>/` with a manifest carrying a unique
  connector ID; HMI loads them at iDrive start. A single launcher means one
  connector, one manifest, and every screen's action IDs allocated inside one
  plugin — MApps shows it works for five apps, but it also shows the cost:
  all-or-nothing install, shared OPTION list, one crash domain for the whole
  suite. The merged set includes always-on pieces (MTools effects/accent),
  a GPL separate-process receiver (Airplay), and one-shot diagnostics
  (SaveDiag) that do not belong inside a launcher's lifecycle.
- **Crash isolation matters on a faulting car.** A plugin fault can stop
  iDrive (NBTApps agent precedent in survey). Separate plugins bound the
  blast radius and let the maintainer uninstall one app without losing the suite.
- **The gateway already has a sharing protocol.** Both suites' workers
  timeshare the diagnostic gateway via the identical loopback lease
  (UDP 42861, 500 ms lease, yield-on-request). Co-install does not double
  gateway load *provided only the foreground app polls* — merged workers must
  keep that discipline (WarmDeck reads only while open; effects/accent are
  the only background residents and they don't poll ECUs).
- **Coexistence was the upstream design intent** (disjoint connectors,
  shared lease, CalgonDD derived from iDriveDeck). The bundle formalises it
  with one installer that knows the whole set, instead of two installers
  each guessing about the other.

Phase 2 launcher, if menu clutter still bothers the maintainer after v1: a thin shell
plugin (own connector) whose strip switches between the existing fullscreen
workers — the MApps pattern generalised — while the individual entries can
then be retired by the installer. Gate it on: action-ID allocation audit
across merged apps, focus/step-aside behaviour (reverse/PDC/other screen)
verified per worker, and accent propagation. Do not start it until v1 is
car-proven; it is cosmetics, and this car's fault picture punishes cosmetics
first.

## Installer conflict analysis

Question: does the iDriveDeck installer remove CalgonDD menus?

**Repo-source answer: no — it retires only its own managed menus, and
*refuses* (does not remove) when a foreign plugin holds a connector it
needs.** Evidence level: cloned installer source
(`source/tools/desktop-installer/install.go`) + README/Installer.md.
**Pending binary verification** against the Drive installer the maintainer is supplying
(Team A static inspection); shipped binary version may differ from source.
A CalgonDD installer binary would let Team A verify the mirror-image claim.

Mechanics found in source:

- Retirement candidates are a hardcoded list: iDriveDeck's own standard apps,
  its `ID6Full*` fullscreen variants, and legacy replaced menus
  (ExhaustFlap, AppUpdates, ID6AirPlayLab). Unselected managed menus are
  backed up then removed ("Select every app you want to keep"). No CalgonDD
  app name appears in the installer source.
- Before installing, `checkConnectors` scans every
  `Plugins/*/*.manifest`; if a selected app's connector ID is held by a
  differently-named plugin, install **aborts** with "connector N is already
  used by …". Foreign folders are otherwise left untouched.
- CalgonDD's installer mirrors this: own-app displacement only (MApps XOR
  its five members; BM3 XOR MGFlasher), same connector-refusal check, install
  lock directory, backup on car, Pull diagnostics.

**But there are real connector collisions now** — CalgonDD's coexistence list
was written against iDriveDeck v0.7.19/v0.7.20-source (2026-12-09) and
iDriveDeck has since allocated into CalgonDD's range:

| Connector | CalgonDD | iDriveDeck (current source) | Effect today |
|---|---|---|---|
| 243 | MStrobe | DeckAppearance (iDrive Appearance) | Whichever installs second is refused |
| 244 | MHybrid | SportDeck | Refused (moot on F90 if MHybrid profile-gated out — but only if not already installed) |
| 246 | SaveDiag | ID6FullSportDeck (fullscreen) | Refused |
| 247 | MTools | ID6FullDPFDeck (fullscreen) | Refused — and MTools is already on the maintainer's car |
| 248 | Airplay | ID6FullDeckAppearance (fullscreen) | Refused |

Also noted: 230 is contested territory generally (NBT Tools; iDriveDeck's
retired ID6AirPlayLab; a third-party HUD shift-light plugin) — merged suite
allocates nothing near it. MCodes sits on legacy 105, clear of both lists.

So the practical conflict is not deletion, it is **refusal and partial
installs**: e.g. running today's iDriveDeck full-screen installer with
SportDeck/Appearance selected on the maintainer's car (MTools 247, MStrobe 243 already
present) would abort on connector clash — after possibly having backed up/
retired its own managed menus, depending on transaction order. That order is
exactly what binary verification must confirm.

How the merged installer avoids all of it:

1. **One installer, one registry.** Merged apps get a fresh connector block
   allocated from a written registry (propose 260+ after auditing the car for
   NBT-AAD/NBTApps/NBT Tools and any other resident plugins — final numbers
   are a clone/car-audit output, not a guess here). No merged app reuses a
   legacy ID from either suite, so old and merged sets can be told apart and
   rolled back independently.
2. **Inventory before touch.** Scan `Plugins/*/*.manifest` (name + connector),
   classify each folder: merged-managed / legacy-Cal­gonDD / legacy-iDriveDeck
   / foreign (NBT-AAD, NBTApps, NBT Tools, unknown). Foreign = never moved,
   never retired. Unknown connector clash with a selected merged app = abort
   with the folder named, before any change.
3. **Menu merge, not menu replacement.** Install = add merged folders +
   retire *only* the legacy folders the merged set supersedes, each moved to
   a timestamped backup outside `Plugins/` (settings files preserved at their
   existing paths where formats carry over, as MApps already does). Dry-run
   diff shown first: will-add / will-retire / will-not-touch.
4. **Transaction + lock + rollback.** Keep both suites' existing patterns:
   install lock, stage outside `Plugins/`, verify hashes on readback, publish
   in one move, keep backup path printed, one-click restore. Accent/car-picture
   factory files backed up before any MTools change (existing auto-revert
   stays).
5. **Profile gating.** Installer refuses unknown firmware (both suites
   already do; W20204I is in CalgonDD's `installer-profiles.json` and
   iDriveDeck-approved). F90 profile pre-selects the deduped set above and
   hard-excludes: Hybrid/DPF (wrong powertrain), xDrive/HUD Gauges/Wired AA/
   CarPlay extras (v1 exclusions), tune apps until vendor confirmed, second
   accent owner. 1440x540 layout selected from detected panel, verified
   against profile.
6. **One variable at a time on this car.** First merged install keeps
   NBT-AAD untouched, changes nothing about cluster/HUD, and is preceded by
   SaveDiag/Pull diagnostics baseline so any new fault is attributable.

## NBT-AAD coexistence

NBT-AAD v1.9.131 via NBTApps is the Android Auto owner. Non-negotiables:

- **No second AA path**: no iDriveDeck Wired Android Auto, no NBTFoundry
  nf-android-auto, no AAIdrive, no hand-installed AAD over the NBTApps one.
  Merged installer treats AAD/NBTApps folders as foreign and untouchable, and
  refuses selections that imply a second AA.
- **HUD gauges stay unavailable**: upstream states HUD Gauges are unavailable
  when NBT-AAD is installed, even stopped, and the feature is retired from
  the installer. Merged suite does not ship HUD/cluster senders in v1 — no
  CarPlayDeck, no CarPlay Advanced HUD hook, no shift-light-to-HUD.
- **MOST contention**: both suites' workers can fall back to MOST diagnostics
  when the HSFZ gateway is unreachable; NBT-AAD's audio also uses MOST, and
  kombi-player is already timing out on its DisplaySink path. Merged rule:
  when NBT-AAD is detected on the car, diagnostic workers use HSFZ (gateway
  6801) only and **disable MOST fallback** (the Supra fork of iDriveDeck
  already implements exactly this rule). Gateway access stays under the
  shared 42861 lease; foreground app only.
- **Do not worsen the DisplaySink fault**: merged suite adds no cluster/HUD
  writers, does not touch PF rules, kombi-player, or AAD settings, and does
  not change the G30 cluster-map profile. Baseline Pull diagnostics before
  first install; if DisplaySink behaviour changes after, the merged set is
  the suspect and rollback is one step. Nothing in either suite fixes BMW
  nav-on-cluster or missing Check Control — merged UI must not imply it does.

## Safety gating

Default posture: **read-only**. Every write is opt-in, parked, and
handed back. F90 v1 specifics:

| Write feature | v1 ruling |
|---|---|
| MStrobe patterns / lamp tests | Ship with `MSTROBE_GATES=1`: Park + speed 0 confirmed (EGS gear + DME speed) before start **and before every step**; unconfirmed = no play. No track-mode bypass in the F90 profile. STOP/exit/app-step-aside hands every output back per-output (bulk hand-back proved insufficient on G30 BDC in MLights testing); verify zero held outputs on exit. Dipped beam never flashed (existing rule). FLM01 limits labelled in UI. |
| BEAMer | Dropped (above); its ≤8 km/h per-step check is the floor MStrobe must meet — merged gate is stricter (0 + Park). |
| xDrive Control | **Excluded v1.** Experimental DSC write; revisit only parked, engine-off per G-series requirement, after CAN-box/fault picture clears. |
| Exhaust flap (MCodes / tune apps) | Parked-only toggle, hand back to car on page exit (existing MCodes behaviour), re-send interval disclosed. S63TU flap command is untested — first use is a deliberate parked test with diagnostics pulled, or the tile stays hidden until verified. One flap owner at a time (MCodes vs tune app interlock, as CalgonDD already warns). |
| Fault clear (MCodes-merged) | Parked, ignition on, engine off, explicit confirm, re-read after clear and report what remains (EngineCodes behaviour). Engine/DME scope labelled; no all-ECU clear until the 36-ECU scan exists and is proven read-only first. |
| Tune maps / burbles / Max Cooling / Valet / antilag / ethanol | Only with confirmed matching tune, tune-question gate before first send, read-back after every change. Excluded entirely until the maintainer's tune vendor is identified. |
| MService history write / service reset | History view read-only by default; add/delete-own behind exact-bytes preview + saved-copy restore (existing design). CBS/service **reset excluded v1** (not car-tested; the maintainer's service data is already missing — writing into that is how evidence gets destroyed). |
| Accent / car picture (MTools) | Existing safety kept: factory files saved first, writes checked, 3-failed-boots auto-revert, uninstall restores factory orange. One accent owner enforced by installer. |
| Airplay | Receiver only while page open (existing); document W20204I manual MENU>CarPlay fix. No speedlock bypass (iDriveDeck PR #221 is watch-only). |
| Road Jet | Keep ≤8 km/h cutoff + pause on lost speed data. Parked/low-speed toy, labelled as such. |
| Launch timer / shift / gauges / warm-up / SportDeck | Read-only; launch/shift UI must not encourage public-road use (track/legal-venue labelling, as upstream installers already state). |
| Installer itself | Parked, ignition on, ENET wired, temporary SSH only (no permanent SSH flash), compatibility check before change, backup + rollback, restart iDrive parked. |

General rules for merged workers: extended session only where needed, no
security access, no coding/FSC writes, step aside instantly for reverse/PDC/
other screens (existing CalgonDD behaviour — make it a merged-suite
requirement), and any worker that cannot confirm its safety inputs fails
closed.

## Licence-aware design

- **Code-merge is licence-feasible**: CalgonDD MIT, iDriveDeck MIT
  (`source/LICENSE`), and CalgonDD already derives from iDriveDeck under MIT
  with notices in `source/third-party/`. Merged source keeps both copyright
  notices + MIT text, per-file provenance where code is ported, and the
  existing third-party notice files (BM3/MGFlasher table lineage via
  idrive7-apps, go-webview2, etc.). Trademark notices for bootmod3/MG
  Flasher/MHD retained; tune apps stay labelled unofficial.
- **Airplay receiver is GPL-3** (UxPlay-derived): it remains a **separate
  program** with its source offer intact (`AirPlay-receiver-source.zip`
  pattern), never linked into MIT workers. Merged installer may bundle it as
  a distinct component with its licence file alongside.
- **NBT-AAD is PolyForm Noncommercial** (notice in CalgonDD's third-party
  folder): merged suite copies no AAD code, ships no AAD, and only
  *coexists* with the maintainer's NBTApps-installed copy. Same for NBTApps itself.
- **No BMW proprietary data**: no framework libraries, SGBD/CAFD data, or
  firmware in the merged repo; signal definitions already in the two MIT
  codebases are the boundary. (Fault-code descriptions: check provenance in
  clone — survey notes iDriveDeck summaries derive from gediz/bmw-unified-db;
  licence of that data needs verifying before merged redistribution.)
- **Bundle fallback**: if any component cannot be rebuilt from source
  (built payloads are release attachments, not in git; native builds need
  the QNX 6.5 toolchain + HU framework libraries, neither included), the
  fallback is a **bundle**: one installer that installs unmodified upstream
  app folders side by side with the deduped selection + connector-clash
  avoidance (drop the clashing selections: iDrive Appearance, fullscreen
  SportDeck/DPF/Appearance variants) and a shared accent choice. Bundle
  needs no code-merge rights beyond redistribution under MIT/GPL as-is, but
  it cannot fix the 243/247/248 clashes for kept apps, cannot unify UI, and
  inherits both suites' settings stores. It is the safe v0 if the build
  chain blocks v1 — decision gate is Team A's build/feasibility findings,
  not licence.

## What still needs verification

1. iDriveDeck installer **binary** (Drive, Team A static inspection):
   retirement list, connector-refusal, transaction order vs source claims
   above. CalgonDD installer binary for the mirror check.
2. Clone diffs not yet done: BoostDeck vs MBoost signal definitions on
   twin-DME S63; SportDeck signal availability on G30/F90; fault-description
   data provenance/licence; action-ID allocation across merged apps (phase-2
   launcher gate); fullscreen vs standard variant choice per app at
   1440x540.
3. Car audit (read-only, before any install): resident plugin folders +
   connector IDs (NBT-AAD/NBTApps/NBT Tools/others), current accent owner
   state, tune vendor identification, SaveDiag/Pull baseline.
4. MStrobe on F90 BDC/FLM01 with gates compiled in: hand-back completeness,
   front-indicator degradation labelling. Parked test only, the maintainer's go-ahead.
5. Whether W20204I Airplay frozen-picture manual fix is acceptable to the maintainer,
   or Airplay stays unticked.

## Recommendation in one paragraph

Build one F90-profile bundle: deduped app set above, BoostDeck/ShiftDeck/
WarmDeck logic merged with MLaunch/MCodes/MStrobe/MTools/MService/Airplay/
SaveDiag kept, MTools sole accent owner, fresh connector registry, one
transactional installer that inventories and never touches foreign plugins,
HSFZ-only diagnostics under the shared lease when NBT-AAD is present, no
HUD/cluster senders, read-only default with parked+hand-back writes and
xDrive/service-reset/tune apps excluded until their gates clear. Phase-2
single-launcher shell only after v1 is car-proven. If the QNX build chain
blocks code-merge, ship the bundle fallback (deduped co-install, clash
selections removed) rather than forcing a rewrite.
