# MDeck Suite — binding contracts for framework GAPs (Phase 5, cycle 2)

Design-side contracts for the six framework GAPs named in
`SCREEN-SPECS.md`. **Design only: this file edits no framework code.**
It binds the UI to exact proposed framework names, fields and state
strings so the framework team can implement against them and the
emulator can mock them. Renaming a name/state here requires updating
this file and `SCREEN-SPECS.md` in the same commit; silent renames are
how spec and code drift.

Global rules every contract inherits (SCREEN-SPECS, not repeated per
contract): tick-only screen writes, 100 ms tick, 3 writes/tick whole
app, settle 1500 ms / quiet 400 ms; stale past its limit shows `--`,
never a frozen number; gates fail closed with the reason shown and the
element visible-disabled with the reason shown on the element
(explain-only: not focusable, Press cannot reach it, C18-01);
busy = plain words, no
queueing on gateway lease 127.0.0.1:42861; AirPlay (271, personal-only GPL,
full bundle only, explicit opt-in) / foreign NBT-AAD (via NBTApps) is
**status-only everywhere** — never toggles, never
focusable, never tappable (checker asserts); destructive rows are
never default focus in any state variant (`layout.NEVER_DEFAULT`,
checker-enforced over all 125 state cells); no BMW logos/photos/data.
Focus defaults/disabled per state are `layout.STATE_FOCUS` (99 focus /
6 redirect / 20 N/A of 125), mechanically checked by `check_ui.py`.

Unverified inputs stay unverified in these contracts: a field whose
source/scaling is not proven is `None`/unknown on the car build and
renders `--`, however good the emulator mock looks.

---

## 1. Launcher status feed — screen 01 (274 is the optional M Apps alternative)

Proposed module: `framework/mdeck/status.py`

```python
Freshness = Literal['live', 'stale', 'unknown']

@dataclass(frozen=True)
class LauncherStatus:
    t: float                              # snapshot time, monotonic s
    state: Literal['loading', 'live', 'stale', 'link-down', 'busy']
    car_connected: bool | None            # None = not yet known
    boost_headline_psi: float | None      # lower bank, BalanceReading
    boost_left_psi: float | None          # 0x13 gauge = abs - ambient
    boost_right_psi: float | None         # 0x12 gauge = abs - ambient
    boost_freshness: Freshness            # stale limit 3.0 s
    scan_faults: int | None               # last ScanPlan.summary counts
    scan_clear: int | None
    scan_asked: int | None                # of registry.ECUS (36)
    scan_age_s: float | None              # age label is mandatory
    scan_partial: bool
    oil_c: float | None
    oil_ready: bool | None                # None until source+threshold
                                          # verified (warm_coolant_c is
                                          # a placeholder, manifest s5.2)
    diagnostics_busy: bool
    busy_reason: str | None               # plain words, e.g. lease held
    android_auto: Literal['connected', 'active', 'absent', 'unknown']
    airplay: Literal['personal-only', 'absent', 'unknown']  # never 'ready'

class LauncherStatusFeed:
    LAUNCHER_BOOST_STALE_S = 3.0          # = BalanceConfig.stale_s
    def __init__(self, collector, balance_monitor, scan_plan=None): ...
    def snapshot(self, now: float) -> LauncherStatus: ...
```

Binding rules:

- The feed **reads** collector/balance/scan state; it never acquires
  the gateway lease, never starts a scan, never polls while
  backgrounded (`SharedCollector.foreground` is the authority).
- Boost numbers come only from `BankBalanceMonitor.evaluate(...)`
  (`headline_kpa` is the lower bank; one boost definition everywhere).
  Either bank stale/unknown => all three boost fields `None`,
  freshness `stale`/`unknown`, tiles show `--`. No single-bank fallback.
- Fault counts keep the last-scan value **only** with `scan_age_s`
  rendered beside them; `scan_partial=True` must render "partial".
- `android_auto`/`airplay` feed the status rail only. They are not
  elements: not in `layout.TARGETS`, not in any focus order, no tap?
  handler may exist for them.
- State -> focus (checked): loading/stale/error(link-down)/busy all
  keep all 6 tiles focusable, default **Gauges**; busy only changes
  where Full Scan lands (09-diagnostics-busy). Gate: N/A.

Acceptance tests (host, proposed names):
`test_launcher_boost_stale_over_3s_is_none`,
`test_launcher_fault_count_always_has_age`,
`test_launcher_feed_never_acquires_lease`,
`test_launcher_android_auto_is_status_only`.

## 2. Boost centre fields — screens 02/08 centre card, 04 live data

Proposed module: `framework/mdeck/centre.py`

```python
@dataclass(frozen=True)
class ChannelDef:
    name: str            # exact names below, no aliases
    unit: str
    stale_s: float = 3.0
    scaling_verified: bool = False   # DID scalings UNVERIFIED, s5.2

CHANNELS = (
    ChannelDef('rpm', 'rpm'), ChannelDef('gear', ''),
    ChannelDef('oil_c', '°C'), ChannelDef('coolant_c', '°C'),
    ChannelDef('oil_pressure_bar', 'bar'),
    ChannelDef('intake_air_c', '°C'), ChannelDef('gearbox_c', '°C'),
)

@dataclass(frozen=True)
class CentreReading:
    t: float
    state: Literal['loading', 'live', 'stale', 'error', 'busy']
    rpm: float | None
    gear: int | None          # None = unknown; never guess P/R/N/D
    oil_c: float | None
    coolant_c: float | None
    freshness: dict           # channel name -> Freshness, per field

class BoostCentreFeed:
    CENTRE_STALE_S = 3.0
    def snapshot(self, now: float) -> CentreReading: ...
```

Binding rules:

- Per-field freshness: one stale field shows `--` for that field only;
  it never blanks or freezes its neighbours. Centre card layout is
  fixed: delta/headline (contract 1 rules), then `rpm · gear`, then
  `oil_c / coolant_c`.
- Channels ride `BankSample.channels` / `BankSample.channel(name)`;
  per-bank values use `channel_imbalance(...)` (missing/stale either
  bank => `(None, None)`). A value that exists per bank is never
  silently merged into one number; rpm disagreement between banks
  beyond a declared tolerance renders `--`, not an average.
- `scaling_verified=False` channels: emulator may show mock values
  labelled mock; car build shows `--` (or raw + "unverified" label)
  until the scaling is accepted. Mock values must never ship as data.
- Peak hold is local UI state, reset on page exit, dimmed when not
  live. Tap? (touch UNVERIFIED) = Press = long-press on the centre
  card if touch works, one action.
- State -> focus (checked): loading/stale/error/busy keep the centre
  card as sole focusable, default **centre card**. Gate: N/A
  (read-only; alert enable is a parked settings decision, and
  `BalanceConfig.alert_enabled=False` ships until a threshold is
  approved from baseline logs).

Acceptance tests: `test_centre_field_stale_blanks_only_itself`,
`test_centre_unverified_scaling_is_none_on_car_build`,
`test_centre_rpm_bank_disagreement_is_unknown`.

## 3. Tools rows — screen 05 (native Settings face) (+ 24 accent step)

Proposed module: `framework/mdeck/settings.py`

```python
AccentChoice = Literal['m-dark', 'graphite', 'copper']
PaletteChoice = Literal['night', 'day']   # manual only; no 'auto'
                                          # until a day/night signal is
                                          # proven on W20204I

@dataclass(frozen=True)
class SettingsStatus:
    state: Literal['loading', 'ready', 'applying', 'verifying',
                   'applied', 'reverted', 'refused-busy',
                   'refused-gate', 'failed']
    accent: AccentChoice | None       # None while reading
    preview: AccentChoice | None      # local only, writes nothing
    cluster_map: Literal['unknown', 'off', 'g30']
    palette: PaletteChoice
    airplay: Literal['personal-only', 'absent', 'unknown']  # never 'ready'   # status
    android_auto: Literal['connected', 'active', 'absent',
                          'unknown']                            # status
    reason: str | None                # plain-words refusal/failure

class SettingsStore:
    def read(self, now: float) -> SettingsStatus: ...
    def preview_accent(self, choice: AccentChoice) -> None: ...
    def apply_accent(self, choice: AccentChoice, gate, now: float
                     ) -> SettingsStatus: ...
    def set_cluster_map(self, value, gate, now: float
                        ) -> SettingsStatus: ...
    def set_palette(self, choice: PaletteChoice) -> SettingsStatus: ...
```

Binding rules:

- **MTools (connector 266) is the sole accent writer.** Tools face and
  onboarding are its face; no second accent writer may exist anywhere,
  including appearance palettes from upstream decks. Apply is
  parked-only (`VehicleGate.parked_speed0`), written from the tick,
  verified by read-back, auto-reverted on failure
  (`guardrails.AccentRevertGuard`); failure restores the previous
  accent and says so in plain words.
- Preview is local and always allowed, including while moving and
  while MTools is busy; only Apply is gated/busy-refused.
- Cluster map row: value is `unknown` until its source is proven;
  writing follows the same parked + verify + revert rules as accent.
  Diagnostics row is navigation to 12-service, not a setting.
- Palette is a separate axis from accent; switching is a whole-palette
  swap on a tick after settle, never per-element, never mid-scan.
  Night is the safe default. Phase 6: palette has NO row in the
  current 05-settings geometry; `set_palette` is a future manual row,
  not a shipped control, until geometry + focus are added together.
- AirPlay/foreign NBT-AAD rows are status fields only (see contract 1);
  AirPlay renders "Personal-only / Full only" (271 GPL, explicit opt-in),
  never "Ready"; the status field has no ready state.
- State -> focus (checked): loading disables M Dark/Graphite/Copper/
  Apply, default **Accent**; busy/gate disable Apply only, default
  Accent; stale re-reads and resets preview; error keeps base focus.

Acceptance tests: `test_settings_apply_refused_while_moving`,
`test_settings_apply_failure_reverts`,
`test_settings_preview_writes_nothing`,
`test_settings_single_accent_writer`.

## 4. LaunchTimer — screen 10 (connector 263)

Proposed module: `framework/mdeck/launch.py`

```python
LaunchMode = Literal['0-100', '100-200']  # km/h sets (manifest s3/263,
                                      # user guide); not 0-60 mph

@dataclass(frozen=True)
class LaunchRecords:
    mode: LaunchMode
    best_s: float | None
    last_s: float | None
    session_runs: int

class LaunchTimer:
    SPEED_UNIT = 'km/h'               # declared, never implied;
                                      # labels render "0-100 km/h" /
                                      # "100-200 km/h"
    GATE_MAX_AGE_S = 5.0              # witness freshness to arm
    SPEED_STALE_S = 1.0               # run aborts past this gap
    state: Literal['idle', 'checking-gate', 'armed', 'running',
                   'finished', 'aborted', 'refused-gate',
                   'refused-busy', 'unavailable']
    mode: LaunchMode
    records: LaunchRecords
    def select_mode(self, mode: LaunchMode) -> None: ...
    def arm(self, gate, now: float) -> str: ...   # returns state
    def tick(self, speed_kmh: float | None, t: float) -> str: ...
    def abort(self, reason: str) -> None: ...
    def reset_session(self) -> None: ...
    def reset_best(self) -> None: ...  # confirm-first in UI, names best
```

Binding rules:

- Arm requires a fresh positive parked + speed-0 witness
  (`VehicleGate.parked_speed0(now, GATE_MAX_AGE_S)`); unknown/stale
  witness, moving, busy lease, or lost speed source each refuse with
  their own state + reason. Nothing arms while moving, ever.
- Mode chips are selectable parked or moving; Arm is the only gated
  element. A run starts on the first positive speed sample after arm
  (0-100) or at the 100 km/h crossing (100-200), finishes at the mode
  target speed (100 / 200 km/h), and aborts on BACK, step-aside, or a
  speed gap past
  `SPEED_STALE_S` — an aborted run records nothing.
- Timing is sample-bound and labelled as such; no accuracy claim
  beyond the sample rate, which the UI shows with the result.
- Records persist locally per mode. Reset clears the session; clearing
  best is a separate confirm naming the exact best being deleted.
  Reset is never default focus while Arm is available.
- State -> focus (checked, `layout.STATE_FOCUS`): loading/stale/
  error/busy/gate disable Arm timer, mode chips and Reset with
  reasons, default **Back**; ready state default is the selected
  mode chip (never Arm, never Reset).

Acceptance tests: `test_launch_arm_refused_moving`,
`test_launch_arm_refused_stale_witness`,
`test_launch_abort_records_nothing`,
`test_launch_reset_best_needs_confirm`.

## 5. Updates — screen 13 (connector 273 reserved)

Proposed module: `framework/mdeck/updates.py`. Ships only with the
signed-update design; until then the screen is a status face and
Check now must refuse honestly rather than pretend to check.

```python
@dataclass(frozen=True)
class UpdateStatus:
    state: Literal['unknown', 'checking', 'up-to-date', 'available',
                   'installing', 'rolled-back', 'failed',
                   'refused-gate', 'refused-unsigned',
                   'refused-train']
    current_version: str              # packaging/bundle version verbatim
                                      # (current bundle 9.3.17-rc1);
                                      # never an invented "1.0"
    available_version: str | None
    channel: Literal['none'] = 'none'  # no channel in v1; renders
                                      # "None in v1", never "Stable"
    last_check_t: float | None        # None renders "never"; else age
    android_auto: Literal['connected', 'active', 'absent',
                          'unknown']  # status-only, foreign detection-only
    reason: str | None

class UpdateChecker:
    def status(self, now: float) -> UpdateStatus: ...
    def check(self, gate, now: float) -> UpdateStatus: ...
    def install(self, gate, now: float) -> UpdateStatus: ...
```

Binding rules:

- **No unsigned path exists.** An update package without a valid
  signature is `refused-unsigned`; a package for a train outside
  `installer.ACCEPTED_TRAINS` is `refused-train`. There is no
  rename-to-force, no unsigned USB fallback, in v1 or later.
- Check and install are parked-only; nothing installs while driving.
  Install keeps the previous build as rollback; any verify failure
  lands in `rolled-back` with the current version named.
- Last check is always shown: `never` while no check exists in v1,
  else its age; an old check is never rendered as current. Foreign NBT-AAD is never updated by MDeck and shown detection-only
  status-only.
- State -> focus (checked, `layout.STATE_FOCUS`): every state
  keeps Check now explain-only/disabled (273 absent, no channel
  in v1; it is never the remedy and never default), default
  **Back**. Reason is on the button; Press cannot reach it
  (not focusable, C18-01).

Acceptance tests: `test_update_unsigned_refused`,
`test_update_wrong_train_refused`,
`test_update_install_refused_while_moving`,
`test_update_failed_install_rolls_back`.

## 6. Onboarding state — screens 21-25 (first run)

Proposed module: `framework/mdeck/onboarding.py`

```python
OnboardingStep = Literal['welcome', 'touch', 'scan', 'accent',
                         'done', 'skipped', 'complete']

@dataclass(frozen=True)
class OnboardingState:
    version: int = 1                  # ONBOARDING_VERSION
    step: OnboardingStep = 'welcome'
    scan_outcome: Literal['not-run', 'complete', 'partial',
                          'busy', 'skipped'] = 'not-run'
    accent: AccentChoice | None = None
    started_t: float | None = None
    completed_t: float | None = None

class OnboardingStore:
    ONBOARDING_VERSION = 1
    def load(self) -> OnboardingState: ...
    def advance(self, step: OnboardingStep, now: float
                ) -> OnboardingState: ...
    def skip(self, now: float) -> OnboardingState: ...
    def record_scan(self, outcome: str) -> OnboardingState: ...
    def reset(self) -> OnboardingState: ...   # re-run from Tools
```

Binding rules:

- State persists locally and resumes at the saved step; the guide is
  shown on first run and re-shown only when `ONBOARDING_VERSION`
  increases or the user re-runs it from Tools. Skip is available
  from welcome and BACK is never a trap on any step.
- Car facts come from installer inventory + `registry.ECUS` (36,
  KAFAS 0x5D); unidentified car => generic guide, identity fields
  `--`, guide still completable. Install-time facts are labelled.
- The scan step runs the real read-only path
  (`SharedCollector.full_scan()`, `ScanPlan` full-36); busy lands on
  the 09 layout with Later still available, partial is labelled
  partial, and neither blocks completing the guide.
- The accent step writes only through contract 3 (MTools sole owner,
  parked apply, preview always allowed). Done opens Gauges (260);
  a missing Gauges entry is an error state with installer-verify
  guidance, never a dead button. No Updates app is promised (273
  reserved); rollback stays available from the installer.
- Touch step: if the tap demo is unresponsive the controller path
  still completes the guide (touch failure is a finding, not a dead
  end) — checked focus (base): Tap demo focusable, first in order
  (ring follows finger is the lesson), default **Next**; only the
  error variant disables Tap demo ("touch demo unresponsive; use
  controller", layout STATE_FOCUS / EMULATOR-WALKTHROUGH).
- State -> focus (checked): 23 loading/stale/busy/gate disable
  Run first scan, default **Later**; 24 loading disables swatches +
  Use accent, stale disables Use accent until re-read lands,
  busy/gate/error default **Back**; 25 error disables
  Open Gauges, default **Accent again**.

Acceptance tests: `test_onboarding_resumes_saved_step`,
`test_onboarding_skip_never_traps`,
`test_onboarding_busy_scan_still_completes`,
`test_onboarding_reshown_only_on_version_bump`.

---

## What is deliberately not contracted

- Day/night switch signal, DID scalings, delta-alert threshold, DA2E
  Park encoding: unverified (manifest s5.1/s5.2/s5.5). Contracts above
  keep those fields unknown/`None` until proven; no contract here
  invents a source.
- Hero car asset: hero car is sourced PNGWing 2021 LCI lineart,
  reference/personal-use only, out of bundles/export
  (`HERO-LICENCE.md`); the maintainer's car is pre-LCI, likeness unverified
  in-frame on 01/11/21/25 (night+day). The programmatic drawn
  car is only the fallback when that artwork is absent. Art is
  opaque inside its silhouette on night and day panels
  (alpha-composited overlays; checker samples the day door
  band). Likeness is the maintainer's judgement (`HERO-JUDGEMENT.md`;
  `hero-judgement/` contact sheets predate the Phase 5 day-band
  fix and Phase 6 cue fixes), not a framework contract.
- Key-row geometry (36 px proven vs >=76 px mock targets) remains
  emulator/car-verify; `EMULATOR-WALKTHROUGH.md` tests both.

## Phase 10 note (bundle-truth UI + payload resources)

Supersedes allocation wording in earlier phase sections above where
they differ. Bundle truth at the time (superseded; exact version now derived from dist at runtime): default 11 apps 260-270 with
menu text Gauges/Shift/Warm-up/Launch/Fault codes/Strobe/Tools/
Service/Save diagnostics/Sport/RoadJet; 264 Fault codes is
HealthOwlFS (OwlDrive, gateway/ENET needed, no cable-free scan);
271 AirPlay optional (GPL receiver + source in bundle); 272 Tune
pick 1 of 3; 273 Updates absent; 274 M Apps optional alternative
(never with 260-263/265); extras 105/112/118. Installer screens
14-19 and onboarding 21/23/24/25 + Tools 05 re-rendered to that
truth (screenshot-reviewed; before-copies in rounds/p10-before/).
The real installer is installer.py CLI (hash verify, dry-run,
synthetic install/rollback, --apply refused; car copy is the
the maintainer-gated SSH step in INSTALL.md) - screens 14-20 are its UX mock,
not a Windows/USB installer. HU screens 01-13 remain the native
MDeck design target (twin-bank, 36-ECU), not shipped upstream menus.
Payload resources ready for the builder in payload-resources/
(mtools-picture.png 378x243, menu previews 59000, accent
prescription, DescFile/pak audits) - NOT in the bundle yet;
integrating changes hashes. Detail: docs/phase10-ui.md.

## Phase 10 fix round (audit C UI/docs)

All 25 screens + 10 states re-rendered and screenshot-reviewed
(before-copies rounds/p10fix-before/). Installer 14-20 + refusal
states then stated the then-current bundle (superseded; sizes now runtime-derived),
per-app/group sizes, free-space check, installer.py CLI dry-run +
manual SSH copy (ENET, temporary SSH, gateway-ip.txt, chmod 755,
sha256 read-back, volume-knob restart), optional selection
(271 GPL explicit opt-in, 272 pick exactly 1, 274 instead of
260-263/265, extras 105/112/118 writes), refusal reasons (train,
framework hash, foreign clash, diagbridge) and not-car-proven
verify. Onboarding/HU then stated the exact-36 seed as future
(superseded: seed shipped, units.prefs), 260 single-bank limit, 265 gates OFF, guide/native
concept labels, example values, hero illustration caption,
status-only not-tappable rails/rows, day concept at 10:43 with
switch trigger TBD. Focus defaults are never the clamped end on HU
screens (checker-enforced); 13/09/10-gate default Back.
Checker guards extended (required/forbidden words, state words,
render-source phrases, focus-hostile). User guide rewritten to
bundle truth. Remaining: native screens/day palette/guide are
concept until SDP build; hero likeness the maintainer's call; touch
UNVERIFIED; HealthOwlFS first-open and 0/11 car proof pending.

## Phase 10 FIX2 (re-audit C: 9.3.x slim/full relabel)

Supersedes bundle-truth wording in earlier Phase 10 sections above.
Screens/checker/gallery/guide now carry 9.3.x slim/full truth:
slim 8.9 MB default-only, full 18.7 MB with personal-only optionals,
default 11 apps 260-270 = 67.0 MB; exact-36 seed shipped
(units.prefs in HealthOwlFS 264, registry presentation still native
concept); 265 menu text Strobe (parked only), gates OFF;
271/272/105 personal-only (full only, --allow-personal-only, none in
slim); verify .zip.sha256 sidecar before extracting/running;
gateway-ip.txt stamped except HealthOwlFS/ExhaustOwl keep auto
(gateway auto-discovery). Screens show version generically (9.3.x);
check_ui.py reads bundle-manifest.json from the dist slim/full zips
at runtime (design/src/bundle_truth.py) and fails on family/size/
menu/personal-only/gateway-auto/seed drift instead of hard-coding.
Detail: docs/phase10-ui-fix2.md.

## Phase 11 FIX note (UI/docs truth, audit C)

Supersedes earlier allocation/default wording wherever it differs;
stale prose above was also corrected in place so an implementer
reading any section gets current truth. Bundle truth is derived
from the dist slim/full zips at runtime by `check_ui.py` (family,
rounded sizes, entry/file counts, menu text, personal-only set,
gateway-auto exceptions, seed, gates); screens show the family
generically and the user guide carries the exact
version/filenames/byte counts, so a bundle bump fails the checker
until relabelled. Current truth: slim default-only, full with
personal-only optionals; default 260-270; 264 HealthOwlFS exact-36
seed shipped; 265 Strobe (parked only) gates OFF; 271/272/105
personal-only; 273 absent; 274 M Apps alternative never with
260-263/265; 112/118 separate write opt-ins. Installer selection
is explicitly CLI flags: screen 15 draws no tick boxes, each
optional/extra is its own risk row, default focus Print plan.
Safe defaults: 10 selected mode chip, 16 Back with Start locked
until backup verified (no Ready before verified), 23 Later.
Focus language: blue outer ring = focus, installer blue fill =
primary (PC wizard only; HU primary dark + blue spine, no fill),
white/dark inner outline + tag = selected (24 default M Dark,
Use accent primary but not default). Status-only AirPlay/foreign NBT-AAD rows are inset amber-spine strips, never tappable/focusable,
never Ready. Mock/example labelling is headline-level where
values are examples; day footers keep the night truth footer plus
"Day concept · switch trigger TBD". Hero remains a stylized
illustration, likeness UNVERIFIED, the maintainer judges.
Detail: docs/phase11-fix3-ui.md. Before copies:
rounds/p11fix-before/.

## Phase 12 note (Team 2 UI: HU primary-fill truth + installer rail)

Supersedes earlier focus-language wording. Upstream DescFile evidence
(43 files, 1,034 buttons: id/action/text/selectAction/imageModel/model
only, no fill/colour/primary attribute; blank image 58261 over dark
pak tiles; MTools accent recolours knob-ring/Active-frame outlines
only) means an HU primary renders dark, not blue-filled (R-CD-1).
HU primary is now dark tile + blue left spine on every HU screen
(03/05/06/07/10/11/13/21-25, dim spine when disabled); installer
installer blue fill = primary is PC-wizard-only (14-20, dark safety
exceptions 16/17/19). Installer step rail previous steps are panel2,
never green-done on example screens (R-CD-2); 18 Verify is active.
Checker: primary-fill pixel guard + rail-green guard + unqualified
blue-fill phrase guard, all with negative self-tests. Detail:
docs/phase12-team2-ui.md. Before copies: rounds/p12-before/.

## Phase 12 fix2 note (audit C C12-02..06 + lows + NBT-AAD foreign)

Supersedes earlier wording wherever it differs. Bundle truth
9.3.17-rc1: slim 8,913,996 B (120 entries), full 18,689,911 B
(215 entries), default 67.0 MB / 106 files; installer rails + 13
carry the exact version, gallery/current docs exact bytes,
checker fails on a bump until relabelled.
Design zone x180..1140 is inferred, NOT proven touch; proven key
row x316..1124 only, 49/92 HU targets extend outside it, touch
beyond it UNVERIFIED (C12-02). Focus order is spatial reading
order everywhere (03 ECU1 default/grid then Rescan; 05 Accent,
swatches, Cluster, Diagnostics, Apply; 07 BDC default; 21/22/25
primary-right default-last exception; installer Tab wraps)
(C12-03). Mock green no longer asserts live state at headline/
rail/button level; amber/example instead, green only inside
headline-labelled example results (C12-04). Font floor 14px,
decision points >=15px, disabled muted + amber reason; contrast
36/36 is palette arithmetic, not legibility proof, glare/
arm-length UNVERIFIED (C12-05). Installer concept buttons name
the CLI/manual equivalent (Print plan = CLI prints diff, no
printer; Change folder/Start/Stop/Copy/Restore manual, no GUI,
no backup-check state machine in CLI) (C12-06).
Terminology: 05 Tools (266) native Settings face; Live Data/Home
no connector; 12 Service, file 12-service-tools.png; KOMBI=
cluster, HU=head unit, AMP=amplifier; RoadJet one word; 06
KAFAS no-answer matches 03-partial; clocks labelled ex.
NBT-AAD foreign: Android Auto via NBTApps, detection-only/
status-only, never installed/updated/removed/renumbered by
MDeck, no second AA path, no HUD/cluster sender. Checker guards
all of the above with negative self-tests.
Detail: docs/phase12-fix2-ui.md. Before copies:
rounds/p12fix2-before/.

## Phase 13 binding note (hit slop + parity + capture)

Bundle truth 9.3.17-rc1: slim 8,913,996 B (120 entries), full
18,689,911 B (215 entries). A native renderer must implement hit
slop exactly as `layout.hit_targets()`: tap accepted up to 5px
outside the visible rect, clamped x180..1140 / y48..494, hit
rects never overlapping, status-only rows never acquiring a hit
rect. Touch and controller element sets are identical per screen
(focusable + disabled-with-reason); a renderer that adds a
touch-only or controller-only element breaks the contract and
the checker parity rule. Touch beyond proven key row x316..1124
is UNVERIFIED (49/92 targets outside it); first-install capture
protocol and decision rules are in phase13-ui.md — until it
runs, the controller is the fallback and no screen may claim
touch works. Hero 2021 LCI lineart (pre-LCI car, likeness
UNVERIFIED) is design-only, never in bundles, never in the
public export; checker censuses bundle entry names for it.
NBT-AAD foreign via NBTApps, detection-only/status-only, never
installed/updated/removed/renumbered by MDeck, no second AA
path, no HUD/cluster sender (unchanged).

## Phase 13 fix binding note (audit C)

Bundle truth 9.3.17-rc1: slim 8,913,996 B (120 entries), full
18,689,911 B (215 entries). A renderer must draw the footer
input hints as a plain DISPLAY ONLY legend, never as tappable
chips; legend elements acquire no hit rect and no focus. Restore
backup must never be rendered blue-filled/promoted on any screen
or state and never hold default focus. Any bundle version a
screen states must equal the runtime bundle truth; superseded
versions fail the checker generically. Touch beyond proven key
row x316..1124 UNVERIFIED (49/92 outside it); controller is the
fallback; capture protocol in phase13-ui.md. Hero 2021 LCI
lineart (pre-LCI car, likeness UNVERIFIED) design-only, never in
bundles, never in the public export. NBT-AAD foreign via
NBTApps, detection-only, never
installed/updated/removed/renumbered by MDeck, no second AA
path, no HUD/cluster sender.

## Phase 14 binding note (day accent + truth scan)

Bundle truth 9.3.17-rc1: slim 8,913,996 B (120 entries), full
18,689,911 B (215 entries). Day accent is #0054A8 in every day
render path (layout D_ACC, render_day, render7 hand-built
01/02); a renderer must not mix day accents. Onboarding
bookends 21/25 state the bundle version they follow. Any
current-truth design doc stating a bundle version must equal
runtime truth, including payload-resources/HERO-LICENCE/NOTICES
(checker phase14_issues). Hero 2021 LCI lineart (pre-LCI car,
likeness UNVERIFIED) personal-use only, never in bundles,
never in the public export. Touch beyond proven key row
x316..1124 UNVERIFIED (49/92 outside it); controller is the
fallback. NBT-AAD foreign via NBTApps, detection-only, never
installed/updated/removed/renumbered by MDeck, no second AA
path, no HUD/cluster sender.

## Phase 14 FIX3 binding note (audit C)

Bundle truth 9.3.17-rc1 unchanged (slim 8,913,996 B, full
18,689,911 B); no bundle rebuild. Payload-resources design
files are motif-free inputs only: do not install them directly,
no live USB/zip-swap route, generator draws a single accent bar
(three-bar mark removed, checker-banned); shipped picture/
previews are motif-free via the bundle builder + hash pin.
Installer rows + step rail are status only, not clickable,
labelled on every installer screen/state/day render; only the
bottom buttons act and they name CLI/manual equivalents.
Cluster map (05) is concept only, source unproven, Unknown, no
chevron, not an AA sender; it opens the concept explanation and
writes nothing until a source is proven. The /// header/spine
and M Dark split are concept motif only, shipped art is
motif-free: a native build must not carry the motif into
shipped payload art without a the maintainer decision; the concept design
itself is unchanged. Touch beyond proven key row x316..1124
UNVERIFIED (49/92 outside it), controller is the fallback.
NBT-AAD foreign via NBTApps, detection-only, never
installed/updated/removed/renumbered by MDeck, no second AA
path, no HUD/cluster sender. Detail: ../docs/phase14-fix3-ui.md.
Before copies: rounds/p14fix3-before/.

## Phase 14 INTEGRATION note (historical, shipped 9.3.11-rc1; relabelled since)

Phase 14 INTEGRATION historical bundle truth: shipped 9.3.11-rc1, relabelled since to current truth (Phase 19 FINAL note): slim 8,871,416 B (120 entries), full
18,646,956 B (215 entries), default 66,931,427 B = 66.9 MB / 106 files. Rounded sizes unchanged
from the previous bundle; only the version label moved (installer
rails 14-20, 13, onboarding 21/25, installer states + day
variants re-rendered; gallery/specs regenerated; checker
runtime truth derives from the dist zips). SportDeck/RoadJet
image packs are now source-generated in the bundle (slim
inference 4 lib/worker files, still conditional not clean;
full personal-only). Hero/payload truth unchanged: PNGWing
2021 LCI lineart personal-use only, never in bundles/export;
shipped picture/previews motif-free. Touch beyond proven
key row x316..1124 UNVERIFIED, controller fallback. NBT-AAD
foreign via NBTApps, detection-only. Detail:
../docs/phase14-integration.md. Before copies:
rounds/p14int-before/.

## Phase 15 note (audit C15-01/02/03, CD14-01 design half)

Bundle truth unchanged at the time (then-current slim/full,
Phase 14 INTEGRATION historical note below); no bundle
rebuild, rail stayed then-current until coordinator
integration relabelled. Installer screens 14, 16 and
states/14-installer-nocar (+ 14/16 day) now state the
SSH-already-unlocked precondition on screen at SB(16) warn:
SSH must already be unlocked by your tooling, MDeck does not
open SSH, no Enavevo route, stop if not (docs/constraints.md).
Checker guard is four-legged (declared, day declared, source
literal x3, banned implication) with negative self-tests;
declared/source drift of the C15-02 kind is banned. Hero LCI
checker coverage now includes day variants 11/21/25 (2021 LCI
lineart, your car pre-LCI; likeness unverified where drawn).
Status-only labels unchanged; car-proven 0/11, native 0/15.
Detail: phase15-ui.md. Before copies: rounds/p15-before/.

## Phase 15 INTEGRATION note (historical, shipped 9.3.12-rc1; relabelled since)

Phase 15 INTEGRATION historical bundle truth: shipped 9.3.12-rc1, relabelled since to current truth (Phase 19 FINAL note): slim 8,873,902 B (120 entries), full
18,649,825 B (215 entries), default 66.9 MB / 106 files (66,930,941 B). Version/size label only (rails 13-20, onboarding 21/25, installer
states + day re-rendered; SSH-already-unlocked precondition
from Team 2 retained on 14/16/nocar). Five CalgonDD image
packs source-generated in bundle (slim carved 33 -> 28);
slim conditional, not clean; full personal-only; UNSIGNED.
Hero PNGWing 2021 LCI lineart (your car pre-LCI, likeness
unverified) personal-use only, out of bundles/export;
shipped art motif-free. Touch beyond proven key row
x316..1124 UNVERIFIED. NBT-AAD foreign via NBTApps,
detection-only, never installed/updated/removed/renumbered
by MDeck. Detail: ../docs/phase15-integration.md. Before
copies: rounds/p15int-before/.

## Phase 16 INTEGRATION note (historical, shipped 9.3.13-rc1; relabelled since)

Phase 16 INTEGRATION historical bundle truth: shipped 9.3.13-rc1, relabelled since to current truth (Phase 19 FINAL note): slim 8,904,574 B (120 entries), full
18,680,503 B (215 entries), default 67.0 MB / 106 files (66,957,065 B). Rails 13-20, onboarding
21/25, installer states + day relabelled and re-rendered;
SSH-already-unlocked precondition retained on 14/16/nocar;
installer day tag y660 (RC15-03). MBoost/MShift image packs
source-generated, MStrobe partial (20/26 entries regenerated,
6 carved verbatim, pack stays cal-carved); slim carved
28 -> 26, conditional, not clean; full personal-only;
UNSIGNED. Hero PNGWing 2021 LCI lineart (your car pre-LCI,
likeness unverified) personal-use only, out of bundles/
export; shipped art motif-free. Touch beyond proven key row
x316..1124 UNVERIFIED. NBT-AAD foreign via NBTApps,
detection-only, never installed/updated/removed/renumbered
by MDeck. Detail: ../docs/phase16-integration.md. Before
copies: rounds/p16int-before/.

## Phase 17 INTEGRATION note (historical, shipped 9.3.14-rc1; relabelled since)

Phase 17 INTEGRATION historical bundle truth: shipped 9.3.14-rc1, relabelled since to current truth (Phase 19 FINAL note): slim 8,904,002 B (8.9 MB, 120
entries), full 18,679,909 B (18.7 MB, 215 entries), default
67.0 MB / 106 files (66,951,365 B). Rails 13-20, onboarding
21/25, installer states + day relabelled and re-rendered;
SSH-already-unlocked precondition retained on 14/16/nocar;
screen 16 chmod line now includes *.so (A17A-02). MShift
55950 + SaveDiag 55998 MDeck art in bundle (owner M-logo /
upstream header removed); slim carved 26, conditional, not
clean; full personal-only; UNSIGNED. Hero PNGWing 2021 LCI
lineart (your car pre-LCI, likeness unverified)
personal-use only, out of bundles/export; shipped art
motif-free. Touch beyond proven key row x316..1124
UNVERIFIED. NBT-AAD foreign via NBTApps, detection-only,
never installed/updated/removed/renumbered by MDeck.
Detail: ../docs/phase17-integration.md. Before copies:
rounds/p17int-before/.

## Phase 18 Fix2 UI note (C18-01/02/04/05, no bundle bump)

Phase 18 fix historical: canonical then 9.3.14-rc1 unchanged (slim 8,904,002 B/120
entries, full 18,679,909 B/215 entries). Explain-only
actions stay not focusable and no footer claims
Press-explains (C18-01); no Swipe claim anywhere, 02/08
paging is Rotate + Press on the centre card with no
Prev/Next tap targets (C18-02); single-focus footers and
stale focus-default prose corrected to layout truth
(C18-05). bundle_truth now verifies .zip.sha256 sidecars,
zip entry set = manifest files + manifest pair, per-file
size/sha256, bundle-manifest.sha256 and app file/byte
accounting before UI truth is derived (C18-04). Detail:
../docs/phase18-fix2-ui.md.

## Phase 18 INTEGRATION note (historical, shipped 9.3.15-rc1; relabelled since)

Phase 18 INTEGRATION historical bundle truth: shipped 9.3.15-rc1, relabelled since to current truth (Phase 19 FINAL note): slim 8,905,600 B (8.9 MB, 120
entries), full 18,681,506 B (18.7 MB, 215 entries), default
67.0 MB / 106 files (66,951,365 B). Rails 13-20, onboarding
21/25, installer states + day relabelled and re-rendered;
SSH-already-unlocked precondition retained. Slim carved 26,
conditional, not clean; full personal-only; UNSIGNED. Hero
PNGWing 2021 LCI lineart (your car pre-LCI, likeness
unverified) personal-use only, out of bundles/export;
shipped art motif-free. Touch beyond proven key row
x316..1124 UNVERIFIED. NBT-AAD foreign via NBTApps,
detection-only, never installed/updated/removed/renumbered
by MDeck. Detail: ../docs/phase18-integration.md. Before
copies: rounds/p18int-before/.

## Phase 19 Team 2 UI note (unit truth, no bundle bump)

Phase 19 note historical: canonical then 9.3.15-rc1 unchanged, no rebuild/relabel. Display
units now match the ChannelDef units above everywhere:
temperatures read °C (never a bare degree sign) and the bank
delta reads psi, including unknown (`--`) states. Checker
`unit_truth_issues` guards render sources + declared words.
Touch beyond proven key row x316..1124 UNVERIFIED. Hero
2021 LCI lineart (your car pre-LCI, likeness unverified)
personal-use/design-only, out of bundles/export. NBT-AAD
foreign via NBTApps, detection-only. Detail:
../docs/phase19-team2-ui.md. Before copies:
rounds/p19-before/.

## Phase 19 Fix2 UI note (audit C C19-01..04, no bundle bump)

Phase 19 fix historical: canonical then 9.3.15-rc1 unchanged, no rebuild/relabel. Hero
provenance and touch-step focus above corrected to layout
truth (sourced PNGWing 2021 LCI lineart, personal-use/
design-only, out of bundles/export, drawn fallback only;
Tap demo focusable first, Next default, error variant only
disables it). Onboarding bookends 21/25 carry likeness
unverified in-frame (footer, night+day). Gallery Input
column and screen 22 headline/body qualify tap as Tap?;
touch beyond proven key row x316..1124 UNVERIFIED,
controller proven. Checker doc-truth/tap/hero guards with
self-tests pin these. NBT-AAD foreign via NBTApps,
detection-only. Detail: ../docs/phase19-fix2-ui.md. Before
copies: rounds/p19fix2-before/.

## Phase 19 INTEGRATION note (historical, shipped 9.3.16-rc1; relabelled since)

Phase 19 INTEGRATION historical bundle truth: shipped 9.3.16-rc1, relabelled since to current truth (Phase 19 FINAL note): slim 8,912,504 B (8.9 MB, 120
entries), full 18,688,407 B (18.7 MB, 215 entries), default
67.0 MB / 106 files (66,951,365 B). Installer rails 13-20,
onboarding 21/25, installer states + day relabelled and
re-rendered; unit truth (degC/psi) and likeness-unverified
footer retained. Slim carved 26, conditional, not clean;
full personal-only; UNSIGNED. Hero PNGWing 2021 LCI
personal-use only, out of bundles/export. Touch beyond
proven key row x316..1124 UNVERIFIED. NBT-AAD foreign via
NBTApps, detection-only. Detail:
../docs/phase19-integration.md. Before copies:
rounds/p19int-before/.

## Phase 19 Fix2-cycle note (re-audit RCD19-02, no bundle bump)

Tap equivalence qualified above: centre-card tap? = Press
if touch works (touch UNVERIFIED beyond proven key row
x316..1124, controller proven), and gates-fail-closed no
longer carries the tap-explains wording (explain-only
elements are not
focusable, C18-01). Checker tap_qualification_issues
scans these equivalence lines.
Phase 19 fix historical canonical then 9.3.16-rc1 unchanged, no bundle bump;
relabelled to 9.3.17-rc1 at FINAL integration (below).
Detail: ../docs/phase19-fix2-cycle.md.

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
