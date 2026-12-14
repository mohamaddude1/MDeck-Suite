# MDeck Suite Phase 12 Re-audit D — F90 logic / write-ops

2026-12-14, PC only. Nothing on the car, nothing pushed, no authors
contacted, NBT-AAD untouched. **No source was fixed by this
re-auditor**; adversarial probes lived in `/tmp/phase12_reprobe_d.py`
and `/tmp/probe_native.c`. Inputs: `phase12-audit-d-f90.md`,
`phase12-team1-improvement.md`, `phase12-fix3-f90.md`,
`phase12-integration.md`, plus the current tree and the pinned
CalgonDD clone for the CBS/history sequence shapes.

Car baseline unchanged: 2019 F90 M5 pre-LCI, G30/S15A, HU_NBT2
iDrive 6, `NBTevo_W20204I`, 1440x540, twin DME `0x12`/`0x13`,
BDC_G11 `0x40`, FLM01 `0x43`/`0x44`, KAFASG11 `0x5D`, exact-36,
quick-17.

## Verdict

- **Car-proven as the renumbered set: 0/11. MDeck-native QNX
  payload: 0/15.** No host result here raises either tier; both
  are stated honestly in README/integration/native README.
- Audit D **H1–H3 are substantially fixed** in host logic:
  standalone history erase/add and standalone CBS reset are
  refused, the evidence sequences exist and drive correctly in
  probes, and arbitrary tune bytes are placeholder-only. None of
  the three is fully closed as *provenance*: the evidence inputs
  are shape-checked caller-supplied values (see R2), and the
  native C ports of the history/CBS sequences do not exist
  (standalone native plans fail closed, as fix3 states).
- Mediums/lows: most fixed; residuals are concentrated in
  runner binding (M8), native domain edges (M10), readiness
  wording outside the files fix3 touched (M11/L5), and
  per-function strobe caps beyond hazards/brake (M6).
- **New/residual findings: 0 High, 5 Medium, 3 Low** (R1–R8
  below). Nothing found re-opens a standalone destructive send
  through the intended APIs; the Mediums are a wedging crash, a
  shape-only evidence check, runner incompatibility/optional
  gate, native NULL/overflow edges, and overstated readiness
  prose. Claims to keep qualified: "evidence-bound" (shape, not
  source), "full write-capable logic" in the native header,
  "everything except the QNX compile is done" / "turnkey" in
  `docs/qnx-host-options.md` and `framework/QNX-PORT.md`.

## Tests / probes run by this re-auditor

- `test_phase12_fix3_f90 + test_phase12_improvement +
  test_phase9_workers + test_f90logic + test_invariants`:
  **122 tests, OK**.
- `framework/ci.sh`: **exit 0** (invariants, native test +
  ASan/UBSan, discover). Discover count re-measured by loader:
  **720**, matching integration. Bundle/installer 127 and the UI
  checker were not re-run (outside D scope); integration's
  numbers stand as reported, not independently re-verified here.
- `make -C framework/native test`: exit 0, logic **2,839** +
  workers **1,189** vector lines. `make test-asan`: OK.
  `make qnx-check`: refuses, `qcc not found`, make exit 2
  (correct; nothing QNX-compiled).
- Parity files counted directly: `vectors_workers.txt`
  **1,189 total / 905 unique**, 52 kinds; `vectors.txt`
  **2,839 total / 2,663 unique**, 22 kinds. Integration/fix3
  parity claim **verified exactly**. Duplicates (284 workers,
  176 logic) remain inherited; unique counts are the honest
  coverage figure and are now the ones quoted in README,
  CHANGELOG, integration and native README.
- `writeops.simulate_all()`: ok, **48 checks** (probe).
- `native_readiness.audit_native()`: workers **51/51/51**
  declared/defined/harness-exercised, logic 24/25 exercised +
  1 classified edge-only (`mdeck_voltage_config_default`),
  Makefile gates 15/15, checklist 4 pass / 0 gap / 5 blocked
  (qcc, framework pair, Go, real RHMI plugin, parked-car proof).
  SDP citations **15/15 found**; routes A–F verdicts unchanged,
  cost UNVERIFIED. Gap matrix 16 = 1 closed-by-config +
  4 bounded + 1 label-only + 6 SDP-only + 3 car-capture +
  1 the maintainer-decision, as Team 1 reported (counts re-derived, now
  with fix3's 51-function/1,189-vector tree).
- Independent probes: history 64+1/restore>64, validator edges,
  erase-skip claim; tune fabricated evidence, ROM-row string,
  MGFlasher echo, bool read-backs, stale previous, slot bounds;
  CBS third-module failure, bare confirm, F150 trailing bytes;
  flap condition release; strobe caps; runner with canonical
  `workers.Action`, collector without `gate_check`, raising
  `gate_check`; native NULL/overflow/cast probes under
  ASan/UBSan. Findings below reproduce from them.

Passing tests do not close the residuals: they sit outside vector
coverage or in caller-provenance the state machines cannot see.

---

# Highs re-checked

## H1. Service history — FIXED in sequence, residual R1/R6

- Standalone erase/add refused: probe
  `history_plan(1, b'', 1,0,0,1, backup_saved=1)` →
  `UNRESOLVED, []`; native `mw_history_plan` likewise.
- `workers.HistoryChange` implements copy (exact blob) → marker
  `{copy,expect,add}` → lease/foreground → erase only if current
  non-empty → re-add target one step at a time to HU `0x63`,
  each step requiring the `71 01 A0 80/81` reply **and** the file
  exactly the expected intermediate blob; delete is mine-only;
  restore keeps non-mine current entries missing from the copy;
  failure restores old or ends `needs-restore`. This matches the
  upstream `change()/rewrite()/step()` shape; a non-zero status
  byte with the file exactly as expected is accepted, as upstream
  (`mservice_worker.c` step logs the status, file decides).
- Validator: Feb 31 refused, dealer bytes-after-NUL refused,
  new-entry codes known-only {1,4,11,16} non-duplicate; existing
  unknown codes remain readable/restorable. Caps file 4096 /
  entries 64 in `history_split`.
- Residuals: R1 (target >64 entries crashes), R6 (year 9999 and
  empty dealer still valid; erase step skippable on a caller
  claim; copy/marker/lease evidence is exact-content echo, not
  proof a file worker wrote anything — fix3 states the file
  worker is missing and lease evidence is a boolean token).
  Native C has validators + fail-closed standalone only; the
  sequence is Python-canonical, not ported. **Not car-proven.**

## H2. TuneSlot — FIXED for arbitrary bytes, residual R2

- Arbitrary twin bytes labelled bm3/mhd/mgflasher are
  placeholder-only, unsendable. MHD never sendable (evidence
  absent, UNVERIFIED). Restore-after-third-slot fixed (probe in
  fix3 tests: current becomes the read-back slot, restore to the
  pre-change slot offered). Re-identify while pending refused.
  Named confirm `tune:<slot>`. Twin send labelled UNVERIFIED
  without twin read-back proof; upstream single-DME `0x12`
  assumption stated in code.
- Residual R2: evidence is shape-only. Probe: fabricated
  255-byte `BM3_` marker + `rom_row="X"` (or `"rowA,rowB"`, or
  `BM3_R` anywhere in the marker) + self-computed
  `profile_digest` + read-backs `{0x12: True, 0x13: True}`
  (bool == slot 1) identifies and emits **sendable** twin-DME
  actions. MGFlasher accepts any `63 xx xx` echo except
  `0x9696/0x6969`, unbound to DID/profile/current slot. The
  digest binds bytes to the evidence dict, not to a vendor
  source; a trusted runner supplying captured marker/echo/
  read-backs is the actual provenance, as fix3's "synthetic
  evidence in tests/simulate is mock only" admits. Also:
  re-identify after a completed change keeps a stale `_previous`
  from the old profile (restore then refuses slot-not-in-profile
  rather than offering the new profile's previous), and slot ids
  are unbounded (`-1`, `999` accepted). Medium, not High: the
  accidental-arbitrary-bytes path audit D probed is closed; what
  remains is deliberate fabrication by the caller the API trusts.

## H3. CBS — FIXED in sequence, minor residuals R6

- Caller-asserted version/before-state refused
  (`cbs_reset_plan` v5 → INVALID, v6 → UNRESOLVED; legacy
  `request`/`verify` refuse). `workers.CbsSequence` derives
  family/version from source-bound `22 F150` replies (cluster
  reply labelled DME proves nothing), F90 owner/cluster families
  pinned CBS 6 (version-5 reset bytes unrepresentable), reads
  F150 + `22 10 01` per module in upstream order, owner must
  list the item, poll module = owner else cluster fallback,
  all-module save blob exact-evidence, named confirm
  `cbs-reset:<item>` at reset emission, reset once to owner,
  bounded poll 10, refusal `22 10 02` at cluster, cluster
  re-list. Ragged list tail ignored (upstream);
  `cbs_reset_took` offered-items only. Twin oil/NOx mirroring
  labelled UNVERIFIED on the reset action.
- Probe: third module (DSC) F150 NRC → its list is never read,
  save blob carries `29 000000 `, reset still proceeds for an
  oil item. Checked against upstream: `cbs_read_modules` also
  skips the list when F150 fails, `cbs_save_before` writes the
  empty raw, and resettable depends on the owner only — so this
  is upstream-shaped, **not** a finding; "all replies saved"
  means saved-as-read, including empty.
- Minor: canonical `CbsSequence.begin` still accepts bare
  confirm `1` (reads only; reset emission requires the named
  confirm, and the adapter always passes it); F150 replies with
  trailing bytes accepted; `cbs_state_from_reply` mints a bound
  state from the cluster alone without checking the owner's
  family (unused by `ServiceReset`, which is sequence-only).
  Native C: family check + fail-closed standalone; poll
  sequence not ported. **Not car-proven.**

---

# Mediums re-checked

- **M1 twin delta — FIXED.** Gauge difference in `f90logic` and
  native `mdeck_logic.c`; ambient missing both → delta/headline
  unknown, status unknown; `channel_imbalance` reports
  lower/higher, with `channel_imbalance_detail` explicit.
  Equal-gauge/different-ambient and equal-abs/unequal-gauge
  probes now behave (fix3 tests + code read).
- **M2 scaling — FIXED in code, docs residual R5.** 4205 raw
  2560–57600 only, 586F unsigned 0–20000, `0xFFFF`/`0x8000`
  UNKNOWN, `sport_channel` verified flag follows; probe
  confirms sentinel → `(0, 65535)` unverified passthrough.
  Signedness at low pressure still UNVERIFIED (capture-gated).
  `docs/phase9-native-workers.md` and `docs/s63-did-capture.md`
  still call the forms "identical" (s63 doc at least adds
  "signedness differs in form, verify").
- **M3 flap — FIXED in adapter, residual R7.** `0x13` emitted
  only after a parsed `0x12` positive/final NRC
  (`flap_reply_class` separates other-NRC from
  no-answer/pending/malformed); boolean `ack` refused; per-bank
  NRC class recorded; hand-back identifier chain
  reply-conditional, never gated; vacuum variant 4 labelled
  MDeck/UNVERIFIED. Canonical plan's second bank is conditional/
  unsendable. Residual: `release_condition` clears any
  conditional action on the exact condition *string* alone
  (probe: hand-back step-1 `0x13` released with no reply
  evidence), so the canonical layer's enforcement is only as
  strong as the runner's discipline; adapter does not use it
  that way. Hand-back chain advance is judged on the primary
  class; a `0x13` refusal ends the chain reported-unconfirmed
  rather than advancing identifiers for the second bank.
- **M4 xDrive — FIXED.** Canonical/native restore is stateful
  and supersedes pending (target AWD, write only, read-back on
  reply judged vs AWD); same-target verify is gated and cannot
  wedge; A155 split action labelled unverified; DSC_G11
  mechanism UNVERIFIED. Adapter restore supersedes likewise.
- **M5 clear — FIXED.** Snapshot/re-read must be reply-parsed
  (`59 02 <mask>` strict, duplicates refused in
  `parse_dtc_reply` and `fault_details`); caller lists can show
  still-present but never verify or resolve unresolved.
- **M6 strobe — MOSTLY FIXED, residual R7.** Brake `0x0C`+`0x0D`
  pair-only, hazards capped 160 ticks, door-handle `0x19`
  UNVERIFIED at action level, canonical STOP = adapter STOP =
  23 actions, FLM OFF = routine stop with prior-level restore
  UNVERIFIED, held intermediate values UNVERIFIED linearity,
  `lamp_allowed` deviation documented. Residual: no tick cap
  for other timed functions — probe `0x01/0x05/0x13/0x14` at
  65535 ticks (655 s) accepted in canonical and adapter; fix3
  states no cap was invented without profile evidence, so this
  is honestly remaining, bounded only by the adapter's
  step/max-run timeouts if the runner ticks.
- **M7 launch — FIXED.** Upstream splits (48280; 0–100 km/h
  50000; modes 6/7 no longer invented), integer-kph
  quantization, refine_start, one-step start+finish aborts,
  drop-to-zero and lift (peak−4) abort, per-mode bests,
  mid-run `set_mode` refused UNRESOLVED, invalid mode refused.
  Probe run matches upstream shape. Native overflow edge: R4.
- **M8 interlocks — PARTIALLY FIXED, residual R3.** Named
  confirms across flap/xDrive/tune/launch/accent/CBS/history;
  bare boolean refused except strobe start (legacy True or
  `strobe:start`, documented) and canonical-layer `confirm_ok`
  (int 1) which adapters wrap with named confirms.
  `run_sequence` requires lease+foreground+gate for actuation,
  re-checks gate per step, refuses conditional/placeholder,
  index-aligned replies, hand-back always runs and does not
  mask the primary error. VehicleGate records witness
  provenance; DA2E Park refused unless calibrated.
  Speed/ignition/engine witness DIDs remain UNVERIFIED
  (car-capture). Residual R3 below.
- **M9 parity — FIXED as claimed, residual R8.** 1,189/905 +
  2,839/2,663 verified; 52 worker kinds; strobe
  held/timed/brake/session constructors, xDrive status/restore,
  `history_valid`, `gate_max`, `launch_mode` now have parity
  ops. Exact-total asserts replace `>= 800`. Unique counts are
  documented but not asserted; twin custom `stale_ms` still has
  no parity variation. Parity still proves mirror agreement on
  sampled inputs, not upstream correctness.
- **M10 native domain — MOSTLY FIXED, residual R4.**
  Fixed-width `int64_t`/`uint32_t`, no `long` in workers;
  `plan_add` truncation/oversize → `MW_INVALID`;
  `MW_MAX_ACTIONS=32`; NULL guards on most entry points.
  Residuals probed under UBSan: R4.
- **M11 readiness/manifest — PARTIALLY FIXED, residual R5.**
  `FEATURES` 15 entries, connectors 260–269 + 272 + 273,
  format 2 phase 12, 273 tier ABSENT/unsigned/anti-downgrade
  unwired; native README lists the missing QNX pieces and
  states `MSTROBE_GATES=1` is not referenced by MDeck C source;
  integration residuals honest. But the overstated shell audit D
  named survives outside fix3's scope: R5.

# Lows re-checked

- **L1 scan labels — FIXED.** Presence-proven (3E positive) then
  timeout/NRC `0x25`/`0x78` → `unresolved` with "presence
  proven" detail; 3E NRC `0x25` → `no-answer`, `0x78` →
  `unresolved`. (Scan still keeps duplicate DTC codes with
  different status bytes as two records; clear flow refuses
  duplicates. Labelling only.)
- **L2 launch-arm/accent — FIXED, minor R8.**
  `speed_kmh=False` refused, settings schema validated, accent
  restore no-op when nothing applied, effect plan labelled
  abstract/ungated upstream behaviour. Empty settings dict
  `{}` still arms; `ack()` accepts any truthy value.
- **L3 runner — FIXED** for structured results (index-aligned,
  hand-back errors appended, primary not masked), subject to R3.
- **L4 SaveDiag — FIXED.** `existing > 64` refused,
  subtraction-form budget check, both mirrors.
- **L5 docs drift — PARTIALLY FIXED, residual R5.** In-scope
  docs updated (native README 1,189, manifest, integration
  truth); Phase 9 doc still carries 862 vectors / "exact Python
  mirror" / "identical" scalings unlabelled as historical, and
  the native header still says "Full write-capable logic" and
  "Only DID 4205/586F scalings are corroborated" while the
  history/CBS sequences and tune bytes are not in C.

---

# Residual / new findings by severity

## Medium

### R1. HistoryChange crashes and wedges on a >64-entry target

Probe: current = 64 valid records, `begin_write` adding one
more (target 65 entries, 1755 B < 4096) is accepted; after copy
and marker evidence, `evidence_lease(True, True)` raises
`TypeError: 'NoneType' object is not iterable`
(`_rewrite_steps` iterates `history_split(target)`, which
returns None over the 64-entry cap). Same for `begin_restore`
whose merged target exceeds 64 entries. No diagnostic step is
emitted before the crash (fail-closed in effect), but the
sequence is left unresolved in `await-lease` with no
`needs-restore`/terminal outcome and the runner gets an
exception instead of a status. `_begin` checks target length
(`>= 4096`) but not target entry count. Fix direction (not
done): refuse targets over `HISTORY_MAX_ENTRIES` at begin, and
make `_rewrite_steps` total.

### R2. Tune evidence is shape-only (H2 provenance residual)

As H2 above: fabricated marker/ROM-row/echo/digest/bool
read-backs yield sendable twin-DME actions; ROM row is any
non-empty string, MGFlasher echo any non-rejected value,
read-back slot comparison is `==` (bool passes), slot ids
unbounded, stale `_previous` survives re-identify. Until the
runner binds evidence to captured DME replies (source ECU +
request echo, as CBS/history sequences do), "evidence-bound"
should be read as "evidence-shaped". MHD correctly never
sendable.

### R3. Runner binding gaps (M8 residual)

- Canonical `workers.Action` cannot run through
  `writeops.run_sequence`: it reads `a.payload`, canonical
  actions carry `a.data`. Probe: fully bound run →
  `step 0 (1) AttributeError: 'Action' object has no attribute
  'payload'`, nothing sent, hand-back in canonical form fails
  the same way. The canonical layer a QNX worker would use and
  the bound runner speak different action shapes; adapters
  translate, but nothing enforces or tests the canonical path.
- `collector.run_write(actions)` with no `gate_check` actuates:
  `bound_gate` defaults the vehicle gate to True, so
  lease+foreground+NBT-AAD are bound but Park/speed-0 is
  optional. Probe: flap force bytes sent with no gate evidence.
  Fix3's "binds lease/foreground/NBT-AAD-busy/gate" holds only
  when the caller supplies `gate_check`.
- A raising `gate_check` escapes `run_sequence` as an exception
  (hand-back still runs via `finally`, but no structured
  index-aligned result is returned).
- Hand-back actions run through the transport even when
  NBT-AAD is active / lease held elsewhere / background
  (deliberate, test-asserted): hand-back-never-gated and
  no-contention are in tension here; on the car this sends
  diagnostic bytes while the foreign collector is active.
  Stated so the parked-session design decides it consciously.

### R4. Native domain edges remain (M10 residual)

Probed with gcc ASan/UBSan against `mdeck_workers.c`:

- `mw_clear_start(NULL, …)` dereferences `c->state`
  (`mdeck_workers.c:365`); `mw_clear_start(…, delay_ms=NULL)`
  stores through NULL (`:354`) before any guard. Every other
  clear/xDrive entry point guards; this one does not, contra
  fix3's "NULL guards".
- Launch crossing overflow: rolling mode, 90 km/h at t=0 then
  100 km/h at `now_ms=INT64_MAX` → signed overflow in
  `(target-lo)*(t1-t0)` (`:209`); Python mirror returns a
  result. Fixed-width types moved the overflow from 32-bit
  `long` to int64 extremes; input domains (timestamps, mkph)
  are still unbounded in both mirrors, so "exact parity" holds
  only in the sampled domain.
- `mw_cbs_reset_took` casts int64 item ids to `int` for the
  offered check: id `0x100000001` truncates to offered `0x01`
  and returns took=1; Python returns 0. Parity divergence
  outside vector coverage.
- `plan_add` truncation sets `plan->status = MW_INVALID` but
  most callers return hard-coded `MW_OK`; unreachable with
  current plan sizes (max 23 < 32), so latent only.

### R5. Readiness prose still overstates outside fix3's files (M11/L5 residual)

- `docs/qnx-host-options.md`: "Everything except the QNX compile
  is done", "§6 checklist is turnkey from there", "a compile +
  parked-car verification step, not a redesign" — still present,
  unlabelled. `framework/QNX-PORT.md`: "turnkey on an SDP host",
  "Phase 7 final turnkey checklist", "The QNX payload is the
  only remaining build step". Against the native README's own
  missing list (HSFZ transport/lease client, RHMI C++ plugin,
  DescFiles, worker mains, witness acquisition, history/CBS C
  ports, accent file worker, UI/launcher, signing/update,
  staging) these remain the overstated shell audit D flagged.
  Integration/native README are honest; a reader landing on
  qnx-host-options/QNX-PORT gets the old claim.
- `docs/phase9-native-workers.md`: 862 vectors, "exact Python
  mirror", 586F forms "identical", not labelled historical.
  `docs/s63-did-capture.md`: 586F "identical" (with signedness
  caveat). Native header: "Full write-capable logic",
  "corroborated" scalings.
- Team 1's readiness module itself is sound and re-verified
  (51/51/51, 15/15 gates, 15/15 SDP citations, 4 pass/5
  blocked); its route-C text "compile + parked proof, not a
  redesign" repeats the same compression in code.

## Low

### R6. History/CBS validator and interface edges

Year 9999 and all-NUL dealer pass `history_record_valid`
(new-entry); erase step can be skipped by feeding
`step_reply(None, b'', current_before=b'')` against a non-empty
current (file-verify on later steps still catches a fabricated
blob only if the runner reports the real file); copy/marker
evidence is exact-content echo. CBS: bare confirm at `begin`,
F150 trailing bytes, `cbs_state_from_reply` owner-family
unchecked (unused by the reset path).

### R7. Flap/strobe conditional and cap edges

`release_condition` string-only release (M3); hand-back chain
judged on primary class only; timed functions other than
hazards/brake uncapped at 65535 ticks (M6, honestly
un-invented); strobe start still accepts legacy boolean True.

### R8. Parity/assertion and misc type edges

Unique vector counts documented, not asserted (total-only
exact asserts); twin `stale_ms` variation has no parity op;
`LaunchArm({})` arms; `ack()` truthiness in LaunchArm/
AccentTools; scan duplicate DTC code with differing status
kept twice. None actuates anything.

---

# NBT-AAD detection-only / HSFZ (verified)

- Wording and behaviour consistent across `f90logic.py`,
  `scan.py`, `collector.py`, `writeops.py` (manifest exclusion),
  `payload.py` (excluded, never staged), `native/include/
  mdeck_workers.h`, native README: NBT-AAD via NBTApps is
  foreign, detection-only; MDeck never installs/updates/
  removes/renumbers it; no second Android Auto path; no
  HUD/cluster sender; diagnostics HSFZ-only, MOST refused
  (`ScanPlan.start` refuses non-HSFZ even without NBT-AAD;
  `HsfzTransport` framing `[0xF4, ecu, UDS]` /
  `[ecu, 0xF4, UDS]`, read-only allowlist exact bytes).
- Collector: NBT-AAD active → busy, no lease acquire, no queue,
  for scan and for write actuation; hand-back still runs (R3
  tension noted). Fix3 test `test_nbt_aad_detection_only`
  passes within the 122 above; ci invariants assert the
  payload-policy exclusion and simulate_all.
- No wording in D scope implies MDeck manages Android Auto.
  Bundle-level NBT-AAD preservation is integration/installer
  scope, not re-verified here.

# Native readiness (verified, honest tier)

- Portable logic only: workers 51/51/51, logic 24/25 + 1
  edge-only, parity 1,189/905 + 2,839/2,663, gcc ASan/UBSan
  clean on vectors, `qnx-check` refuses without qcc.
- Missing before any connector exists (native README list,
  confirmed by tree): HSFZ transport + lease client, RHMI C++
  plugin (only `plugin_stub.c`, 0 `.cpp`), DescFiles, worker
  mains, witness acquisition, history file/marker sequence C
  port, CBS poll sequence C port, accent file worker,
  UI/launcher, signing/update, install staging. Tune native
  plan is placeholder-only by design.
- SDP 6.5 cost/entitlement UNVERIFIED; framework pair
  porter-supplied, absent; Go absent. **Native QNX 0/15.**
  Readiness prose residual: R5.

# Verified good (re-probed, no finding)

- Registry exact-36/quick-17/KAFAS 0x5D/twin separate; scan
  read-only allowlist, HSFZ framing direction, late/stale reply
  dropping, no learned-skip, MOST refused, scan labels (L1).
- Clear canonical sequence, verified-only completion,
  reply-parsed snapshot/re-read, duplicates refused, DME-only.
- Flap payloads per variant, second-bank conditional on parsed
  primary answer, boolean ack refused, hand-back ungated.
- Strobe allowlist, dipped never on, STOP 23 both layers,
  brake pair, hazards cap, 0x19 labelled.
- xDrive stateful restore both layers, gated verify, bounded
  NRC21/read-back.
- CBS F150-bound version, poll fallback, save evidence, reset
  bytes/took/refusal routing; history sequence shape, mine-only
  delete, file-verify per step, standalone refused both layers.
- Launch upstream splits/refinement/aborts/per-mode bests.
- Twin gauge delta, scaling sentinel/range rejection.
- Manifest format 2/phase 12, 273 ABSENT, 15 features,
  connectors 260–269+272+273; simulate_all 48 checks.
- Tiers: candidate 11/11 (integration), car-proven **0/11**,
  native QNX **0/15**, overall 60–70% band basis unchanged by
  this re-audit. No finding here adds or removes car proof.

# Car / SDP / the maintainer-gated (unchanged, not host-fixable)

DA2E/speed/ignition/engine witness capture + binding, FLM01
channel map, flap S63 variant + per-bank reply classes, DSC_G11
DBE1 capability, CBS F150 indexes + twin mirroring, DID scaling
capture vs ProTool (586F signedness), HealthOwlFS load on
W20204I, service-history file behaviour on HU, clear sequence
per DME, timed-function visibility (0x19 especially), SDP 6.5
entitlement/cost, signing ceremony, tune vendor identification
on the car, AirPlay in/out, hero likeness, parked-session
approval.

# Recommended fix order (for fix teams; not done here)

1. R1: history target entry-count refusal at begin; total
   `_rewrite_steps`.
2. R3: one action shape for canonical + runner (or an explicit
   translator with tests); `collector.run_write` gate required,
   not optional; structured result on raising `gate_check`;
   decide hand-back vs NBT-AAD contention explicitly.
3. R2: tune evidence source-binding (captured reply provenance,
   ROM-row/echo parsing, strict read-back types, slot bounds,
   stale-previous reset on re-identify).
4. R4: `mw_clear_start` NULL guards; launch input-domain bounds
   both mirrors; `mw_cbs_reset_took` id range check before cast.
5. R5: relabel qnx-host-options/QNX-PORT/phase9/s63/native
   header readiness and scaling wording to the integration
   truth.
6. R6–R8: validator/interface edges, strobe caps if profile
   evidence appears, unique-count asserts.
