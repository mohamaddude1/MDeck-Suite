# MDeck Suite Phase 12 Audit D — F90 logic / write-ops (independent)

2026-12-14, PC only. Nothing on the car, nothing pushed, no authors
contacted, NBT-AAD untouched. **No source was fixed by this auditor**;
adversarial probes lived in `/tmp/phase12_probe_d.py`.

Car baseline: 2019 BMW F90 M5 pre-LCI, G30/S15A, HU_NBT2 iDrive 6,
`NBTevo_W20204I`, 1440x540, twin DME `0x12` (`DME8FF_R`) / `0x13`
(`DME8FF_L`), BDC_G11 `0x40`, FLM01 `0x43`/`0x44`, KAFASG11 `0x5D`
(not `0x50`), exact-36 registry, quick scan 17.

Snapshot note: Phase 12 work landed *during* this audit.
`framework/native/tests/vectors_workers.txt` +
`test_workers.c` + `framework/tests/test_phase9_workers.py` changed
12:34–12:35 UTC (parity-gap vectors: witness/da2ecal/clear_retry/
flapprobe/lamp/cbs_owner), taking workers vectors **1,016 → 1,111**
non-comment lines. Logic sources audited
(`workers.py` 12:11, `writeops.py` 12:16, `f90logic.py` 12:18,
`mdeck_workers.c` 12:12 UTC) did not move. Re-probe if the tree
moves again; README/CHANGELOG still claim 1,016 (see M11).

## Verdict

- **Car-proven as the renumbered set: 0/11. MDeck-native QNX
  payload: 0/15.** Nothing found justifies raising either tier;
  both are stated honestly in README/integration.
- Phase 11 H1–H4 fixes (history ECU 0x63 + record shape, bounded
  xDrive polls, verified-only clear, timed allowlist) **still hold**
  under re-probe.
- But host logic is **not** yet "canonical/full cited sequence"
  for service history, CBS, or tune: **3 High, 11 Medium, 5 Low**
  below. The pattern is provenance: several adapters accept
  caller-asserted identity/version/backup/read-back evidence that
  upstream obtains itself, and two canonical plans expose a
  destructive step without upstream's surrounding sequence.
- Claims to qualify until fixed: "full cited sequence",
  "exact Python mirror" (ARM `long` domain), "1,016 parity
  vectors" (now 1,111, 259 duplicate input lines), "turnkey /
  everything except the QNX compile is done", 273
  "built+mock-tested" in the writeops manifest, 4205/586F
  scalings "identical" across upstreams.

## Tests / probes run by this auditor

- `test_phase11_fix2_logic + test_phase9_workers + test_f90logic +
  test_phase10_fix2_logic + test_phase10_logic_fix +
  test_invariants`: **141 tests, OK**.
- `make -C framework/native test`: exit 0, **2,839 + 1,111**
  vector lines. `make test-asan`: OK, byte-identical.
  `make qnx`: refuses cleanly, `qcc not found` (correct).
- `writeops.simulate_all()`: ok, **41 checks**.
- Independent probe script (twin ambient, scaling sentinels,
  launch splits/one-step, xDrive restore state, flap sequencing,
  clear strictness, strobe timed, CBS provenance, history shape,
  tune restore/re-identify, accent, scan classification):
  findings below reproduce from it.
- Registry cross-check: `docs/f90-ecu-registry.json` ==
  `registry.py` == `workers.REGISTRY` (order, groups, quick-17,
  KAFAS 0x5D, twin DMEs separate). **No registry finding.**

Passing tests do not close the findings: most are outside vector
coverage or are shared Python/native assumptions parity cannot catch.

---

# High

## H1. Service-history canonical plan exposes standalone erase/add without upstream's copy/marker/target/file-verify sequence

- `workers.history_plan` (`framework/mdeck/workers.py:1036`) and
  native `mw_history_plan` emit a lone erase
  `31 01 A0 80` at HU `0x63`, or a lone add, gated only by
  confirm + Park/speed-0 + caller-asserted `backup_saved` flag
  (+ exact-bytes preview for add).
- Upstream never sends erase alone: `mservice_worker.c`
  `change()` (~582–631) saves a copy, writes a job marker
  (copy + expected target + added entry), takes the lease,
  `rewrite()` (~492–512) erases only if non-empty then re-adds
  every target entry, `step()` (~461–490) checks the
  `71 01 A0 80/81` reply **and waits for the history file to
  become exactly the expected blob** after each step, and on
  failure puts the old history back or reports
  `needs-restore <copy>`. Delete additionally refuses entries
  MService did not add (`mine` flags, ~696).
- MDeck has none of: current-history read/split, copy identity,
  marker/recovery, target set, ownership check, reply-status
  parse (`sh_parse_add_reply`), file-change verification, or
  restore-on-failure. `backup_saved=1` is an unverifiable boolean;
  probe: `history_plan(1, b'', 1,0,0,1, backup_saved=1)` returns
  the erase action. A runner built on this plan can erase the
  whole HU service history with no proven way back.
- Validator gaps compound it: probe record day 31 / month 2 /
  year 9999, dealer `A\0B\0\0\0\0` (bytes after NUL), duplicate
  unknown item codes (200,200) is `history_record_valid == True`
  and plans OK. Upstream `sh_build_add` builds dealer from a C
  string (NUL-padded, nothing after NUL) and the UI path
  (`sh_parse_codes`) rejects unknown/duplicate codes.

## H2. TuneSlot accepts arbitrary twin-DME bytes as an "identified vendor profile"; restore/re-identify state bugs

- `writeops.TuneSlot.identify` (`writeops.py:738`) accepts **any**
  non-empty `{slot: {0x12: bytes, 0x13: bytes}}` dict labelled
  `mhd|bm3|mgflasher`. No marker/ROM identification evidence is
  bound: upstream BM3 reads the bootmod3 marker and requires
  exactly one ROM row before map/burbles (`bm3_worker.c:8-13,
  258-266`); MGFlasher/MHD have their own identify/echo checks.
  Probe: profile `{1:{0x12:b'\x01',0x13:b'\x02'},…}` identifies
  as BM3 and `set_slot` emits those bytes to both DMEs as
  sendable actions. The canonical `workers.tune_plan` placeholder
  layer is safe; the adapter is not — "vendor profile required"
  is not "vendor identified".
- Twin requirement itself is **invented relative to upstream**:
  BM3/MGF workers address a single DME (`BM3_DME = MGF_DME =
  0x12`, `bm3_proto.h:14`, `mgf_proto.h:16`); no upstream code
  sends map bytes to `0x13`. Requiring both banks may be right
  for S63, but it is an unverified F90 assumption, and sending a
  single-DME vendor's bytes to `0x13` is exactly the kind of
  trial send the docs say never happens. Label it as such.
- Restore bug (probe): current 1 → set 2 → read-back reports
  **3** (definite mismatch): `current` stays 1 (stale),
  `_previous` becomes 1, so `restore_previous()` returns
  "nothing to restore" while the car is on slot 3.
- Re-identify bug (probe): `identify()` for the same vendor
  while a map change is pending replaces profile + current slot
  underneath the pending write; the pending read-back is then
  judged against the new profile. Identify must refuse while
  unresolved (as `set_slot` does).

## H3. CBS reset: version and before-state provenance are caller-asserted; upstream owner/poll sequence missing

- `ServiceReset.request` (`writeops.py:652`) binds a before-state
  dict (item/owner/version/ranges/time, Phase 11 M5), but the
  binding is only as honest as the caller:
  `cbs_state_from_reply(item, owner, version, reply, t)` never
  proves the reply came from `owner`, and `version` is never
  derived from a `22 F150` index. Probe: a cluster-shaped reply
  labelled owner `0x12`, version **5** produces a bound state and
  a reset action `2E 10 01 01 01 64 1F 80 00 0F FF FF FF FF 00`
  to the DME — on this car every owner family in upstream's
  table is CBS 6 (`KOMB_G11`, `DME8FF_R`, `DSC_G11`, `cbs.h`
  families), so version 5 bytes (`FF FF` instead of `0F 3F`)
  should be unrepresentable for the F90 profile, or version must
  be bound to a captured F150 index.
- Upstream sequence (`mservice_worker.c:954-1102`) also requires:
  owner module's `22 10 01` **listed**, item seen in the poll
  module (owner, else cluster fallback — MDeck's owner-only bound
  state cannot represent the fallback, so a caller must either
  refuse a valid upstream case or mislabel a cluster reply as
  owner), before-state from that poll module, **all** modules'
  replies saved, DSC-version-5 `22 F101` pre-read, bounded poll
  re-reads, cluster re-list. MDeck has the reset bytes, refusal
  read routing, and reset-took rule right; the surrounding
  evidence sequence is missing (fix2 already noted poll-module
  selection as a host follow-up — it is load-bearing, not polish).
- Minor: `cbs_state_from_reply` rejects a ragged tail outright
  (upstream ignores it, `mservice_worker.c:948`);
  `cbs_reset_took` returns 1 for unknown item `0xFF` if avail
  hits 100 (no offered/id sanity beyond equality).

---

# Medium

## M1. Twin-bank delta uses absolute-boost difference against gauge mean — warning can fire on equal banks and miss unequal banks

- `f90logic.BankBalanceMonitor.evaluate` (`f90logic.py:206`):
  `delta_abs_kpa = |abs_r − abs_l|`, but `delta_pct` divides by
  mean **gauge**, and weaker/headline use gauge. With per-bank
  ambient, these disagree. Probe (alert enabled, warm, 3 samples):
  gauge both 100 kPa (abs 200/170, ambient 100/70) →
  `status='warning'`, headline 100, weaker `None`, delta 30%.
  Inverse probe: gauge 150 vs 100, abs both 200 → delta 0,
  status `ok` forever. Native `mdeck_logic.c:176-188` mirrors
  the same formula, so parity vectors lock it in. Alert ships
  OFF, which caps severity; the displayed delta/% is still wrong
  whenever ambients differ, and enabling the alert later inherits
  the inversion. `channel_imbalance` likewise always names the
  lower value "weaker" for any channel (temps/trims included).

## M2. 4205/586F "corroborated/identical" scalings have no sentinel/range handling; signedness forms are not identical

- `workers.decode_4205_milli_kpa` / `decode_586f_milli_bar`
  (`workers.py:163-176`), native mirror, `sport_channel` verified
  flag. Probe: 4205 raw `0xFFFF` → 511,992 mkPa **verified**;
  raw 0 → 0 verified. Upstream CalgonDD `gauge_core.c:25-41`
  rejects outside 20–450 kPa. 586F raw `0xFFFF` → **−1 mbar
  verified**, `0x8000` → −32,768, `0x4E21` → 20,001 accepted;
  upstream unsigned form is `r/1000` bar, `0xFFFF` invalid,
  range 0–20 bar. Docs (`phase9-native-workers.md:53-61`,
  `s63-did-capture.md:42-43`) call s16-hPa and raw×0.001-bar
  "identical" — they differ exactly at sentinel/high raw, and
  s63 doc itself says signedness must be verified at low
  pressure. Until capture, verified flag should at minimum
  reject `0xFFFF` and out-of-range raw in both mirrors.

## M3. Exhaust flap: both-DME actions emitted upfront; upstream second-DME send is conditional, variant judged on 0x12 only

- Canonical/adapter plans always contain `[0x12, 0x13]` actions
  (probe: known-variant force and every probe step). Upstream
  `flap_send` (`collector.c:652-664`) sends to `0x13` **only
  after** `0x12` answers positive or NRC — never after
  no-answer — and the result is the first DME's. A runner that
  simply executes the plan (as `run_sequence`/`simulate_all` do)
  forces/releases `0x13` in cases upstream would not, including
  probe forces whose variant is still being resolved from the
  `0x12` reply. The adapter note ("send 0x12 first, 0x13 only
  after 0x12 answers") is advisory; nothing in the action model
  enforces it, and `ack(ecu, ok)` is a caller boolean with no
  reply parsing (NRC class per bank is lost: `0x13` could refuse
  v2 with NRC 13 while `0x12` accepts, and mode still confirms
  on `ack(0x13, True)`).
- Unknown-variant hand-back releases all three identifiers to
  both DMEs unconditionally (6 actions, probe); upstream
  hand-back is reply-conditional (`collector.c:691-705`).
  Safer in effect, but not the "upstream sequence" claimed, and
  it sends `60C1`/`611E` releases to an S63 that upstream would
  only reach on refusal paths. Vacuum "variant 4" is also an
  MDeck invention: upstream vacuum is a separate path with
  variant file cleared, never a `flap_force` variant.

## M4. Canonical/native xDrive restore is stateless — pending write wedges, restore read-back judged against old target

- `workers.XDrive.restore_plan` / `mw_xdrive_restore_plan`
  return AWD write + read actions but do not touch
  `state/target/polls`. Probe: start RWD (state 2, target 0) →
  `restore_plan()` → state still 2/target 0 → next `start`
  refused UNRESOLVED → feeding the restore read-back `1` via
  `reply()` is judged as a write reply and moves to readback
  state 3 against target 0. The adapter `writeops.XDrive.restore`
  correctly supersedes (target=1, pending); canonical/native —
  the layer a QNX worker would use — does not. Hand-back must
  supersede in the canonical state machine, not only the adapter.
- Related: `start(capability == target)` enters pending
  readback with **no confirm and no gate** (probe: park=-1,
  speed=999, confirm=0 → OK, state 3) and then blocks a real
  switch until a reply is fed. Read-only verify is defensible;
  wedging the switch on an ungated call is not.
- Adapter `_parse_capability` accepts trailing bytes
  (`62 DB E1 01 FF` → AWD); upstream `lmv_active` also only
  checks `r[3]`, so this matches upstream — noted, not counted
  against. `status_plan` A155 split scaling remains
  car-verify (upstream `xdrive_g30.c:39-45`), correctly undecoded
  here, but the plan emits the read with no unverified label in
  the action model.

## M5. Fault-clear adapter trusts caller-parsed re-read; duplicate snapshot codes accepted

- Canonical verified-only completion (Phase 11 H3) still holds.
  But `f90logic.ClearFlow.record_reread(address, dtcs, t)`
  accepts a caller-supplied DTC list: after erase+info positives,
  `record_reread(0x12, [], t)` → `verified` with no proof a
  `59 02 0C` reply was ever received, its mask echo, or its
  source ECU. Same provenance class as H3. Snapshot is likewise
  caller-supplied `(code, status)` pairs.
- Probe: snapshot with the same code twice
  (`138104, 138104`) requests and confirms happily (count 2);
  scan engine dedupes DTC records, clear flow does not, so
  confirm-naming can name a duplicated set that never existed.
- Session/info positive parsing accepts any trailing bytes after
  the echo prefix (`50 03 00 32 01 F4`, `71 01 0F 06 00` —
  probe). That matches UDS timing-parameter reality and upstream
  prefix checks; noted as deliberate, not a defect. Clear scope
  extension to `0x13` is a labelled F90 deviation from upstream
  `0x12`-only (`collector.c:558-567`) — correct direction,
  still car-unproven per bank.

## M6. Strobe timed-function completeness: brake extension, hazard renew window, per-function tick caps, canonical STOP gap

- Adapter `timed_function` allows brake `0x0C` alone and
  extension `0x0D` alone (probe); f90-profile §5.2 requires
  `0x0D` right after `0x0C` with same ticks. It allows hazards
  `0x12` with ticks=65535 (655 s, probe); profile says renew in
  ~1600 ms windows. No per-function tick cap exists in canonical
  `strobe_timed_action` either (any allowlisted fn, 1–65535).
  Door-handle `0x19` is allowlisted while profile says
  unverified/may light nothing on G30 — it should be labelled
  unverified at the action level, not indistinguishable from
  proven functions.
- Canonical `strobe_stop_all` (11 actions) ends only timed
  low/high; adapter `StrobeGate.stop` ends all 14 allowlisted
  (23 actions). A runner mixing adapter timed starts with
  canonical STOP strands timed functions. The superset is
  documented, but "canonical STOP" is therefore not complete
  for the canonical allowlist.
- `lamp_allowed(True, 0x03, on=False)` returns True here;
  upstream `mstrobe_worker.c:112-115` returns `code != 0x03`
  regardless of `on`. Ending dipped is the right hand-back
  behaviour, but the docstring claim of an upstream mirror is
  false; say "deliberate deviation".
- FLM front-indicator/beam OFF sends whole-side PWM 0 frame, not
  routine stop, and does not restore prior FLM levels
  (profile §5.3: prior levels restored when indicator turns
  off). Held-output intermediate values (probe: mirror value 1)
  are accepted while per-output linearity is unverified.

## M7. Launch timer diverges from upstream MLaunch in splits, start refinement, one-step finish, best-record scope

- Modes 6/7 splits are invented: MDeck `0-60 km/h` split
  30,000 and `0-200` split 100,000 (`workers.py:261-270`,
  native table identical); upstream `launch_timer.c:17` split is
  48,280 (30 mph) for every mode except `0-100 km/h` (50,000).
  Docs claim "split speeds 30 mph / 50 km/h" — true upstream,
  false for two MDeck modes. Probe confirms split fires at
  30 km/h / 100 km/h respectively.
- One-step start+finish: upstream aborts as not measurable
  (`launch_timer.c:104-107`); MDeck explicitly finishes
  (probe: 0 → 100,000 mkph in 1 s → state done, result 1000 ms,
  split 500 ms). Start refinement also differs: upstream
  extrapolates first two integer-kph steps back to 0 bounded by
  last standstill (`refine_start`); MDeck interpolates to
  1 mkph on continuous input. Times will not match MLaunch.
- Drop-to-zero from low peak does not abort (probe: peak
  3,000 mkph → 0 → still running); upstream aborts on
  `!kph` or lift (`launch_timer.c:60`). `set_mode` retains
  `best_ms`/`peak_mkph` across modes (probe), so a 0-60 best
  contaminates 0-100; upstream `lt_set_mode` memsets the timer
  and records are per-mode files. `set_mode` mid-run resets
  silently; upstream ignores mode tiles mid-run.

## M8. Interlocks are plan-level only: no lease/foreground/watchdog binding, confirm does not name the actuation

- Write plans carry no lease token, foreground state, or
  gate-witness provenance. `SharedCollector` only scans;
  `writeops.run_sequence` sends any sendable actions through any
  transport with no lease, gate re-check, or step-aside.
  Gate age/speed/Park are caller-asserted integers/booleans
  (`VehicleGate(park=True, speed_kmh=0)` constructed in
  `simulate_all`); DA2E calibration (`workers.da2e_calibration`,
  `capture.py`) is never bound into `VehicleGate`/writeops, and
  speed/ignition/engine witnesses have no cited DID (known M2,
  still open). A QNX runner *could* honour all of it; nothing in
  the canonical layer *requires* it, so "interlocks compiled in"
  overstates what the code enforces.
- Confirm is a bare boolean/int for flap mode, strobe start,
  xDrive target, accent colour, launch arm, history op — it does
  not name the target the way clear (codes) and CBS (item) do.
  A UI bug confirming the wrong mode/colour passes every check.

## M9. Parity vectors: count claim stale, duplicates inflate coverage, key constructors have no parity op

- README/CHANGELOG/integration claim **1,016**; tree now has
  **1,111** non-comment lines (Phase 12 parity-gap additions
  during this audit, unrecorded in docs). Of 1,111, only **852
  unique** input lines; **259 duplicates** (stateful sequences
  legitimately repeat inputs, but "1,111 vectors" is not 1,111
  distinct cases). Logic vectors: 2,839 lines, 2,663 unique.
- Still no parity op for: strobe held/timed/FLM/session frame
  constructors (adapter-only, no native equivalents), xDrive
  read/write action constructors, `history_record_valid` direct,
  gate custom `max_age_ms`, twin custom `stale_ms` (harness
  hard-codes 2000/3000 in both mirrors), launch invalid-mode
  sentinel via `launch_reset` set-mode path only. Parity proves
  mirrors agree on sampled integer inputs; it does not prove
  upstream correctness (M1/M2/M7 are parity-locked).
- `test_vector_count` asserts only `>= 800`, so count drift in
  either direction passes silently.

## M10. Native C domain: ARM 32-bit `long` overflow and NULL-unsafe API are invisible to host parity

- Host parity runs x86_64 (`long` 64-bit); QNX target is
  ARMv7le (`long` 32-bit). `mdeck_workers.h` uses `long`
  throughout: launch `cross_ms` numerator
  `(target−v0)*(t1−t0)` overflows int32 for e.g. 200,000 mkph
  over a 60 s sample gap (1.2e10); `now_ms` monotonic overflows
  after ~24.8 days (upstream launch uses `uint64_t`);
  `mw_shift_lamp` `approach*12`, twin delta `r−l`,
  savediag `used+section` / `existing+1` similarly unbounded.
  Python mirror is unbounded, so "exact parity" holds only in
  the sampled small-integer domain. Fixed-width types
  (`int32_t`/`int64_t`) + range checks are needed before SDP.
- Most native entry points dereference `plan`/`out`/state
  pointers without NULL checks (`plan_init`, `mw_scan_plan`
  `out/n`, `mw_da2e_calibration`, `mw_twin_boost`,
  `mw_cbs_reset_took`, `mw_fnv1a` data with len>0).
  `plan_add` silently drops actions beyond `MW_MAX_ACTIONS=16`
  or `MW_MAX_DATA` while status stays `MW_OK` — a truncated
  hand-back plan would report success. No current plan exceeds
  16, but the failure mode is silent by construction.

## M11. Native readiness / SDP claims overstate; 273 manifest tier inflated

- Honest core: 0/15, no qcc, refusal clean, SDP 6.5
  cost/entitlement UNVERIFIED, framework pair porter-supplied.
  Overstated shell: `docs/qnx-host-options.md` "Everything
  except the QNX compile is done", "compile + parked-car
  verification step, not a redesign", QNX-PORT "turnkey".
  What exists is portable logic plans + one plugin-stub `.so`
  Makefile target. Missing before any connector exists: HSFZ
  transport + lease client, RHMI C++ plugin, DescFiles,
  per-connector worker mains, witness acquisition, history
  file/marker logic, accent recolour/file worker, CBS poll
  sequence, UI/launcher, signing/update path, install staging
  for native artifacts. `MSTROBE_GATES=1` is passed by the
  Makefile but no MDeck C source references the macro (gates are
  hard-coded in logic; the upstream-rebuild claim is separate).
- `writeops.FEATURES` lists 273 Updates as
  "built+mock-tested" while README/integration correctly say
  273 absent 0/1, bundles UNSIGNED, anti-downgrade unwired.
  The manifest (format 1, phase 9) also omits 260–262, 268,
  service-history, and sport features, so it is neither complete
  nor current as a bundle-staging contract.
- `framework/native/README.md` still says 862 worker vectors and
  omits workers from the layout list (Phase 9 text).

---

# Low

## L1. Scan classification: presence-proven ECU can report "no-answer"; NRC 0x25 and pending-exhaustion mislabelled

Probe (`ScanEngine.scan_one`): `3E` positive then `19 02`
timeout → status `no-answer`, detail "did not answer this scan"
— presence was proven. `3E` NRC `0x25` (gateway: unit not
responding) → `refused`, while the same NRC on `19 02` →
`no-answer`. `19 02` NRC `0x78` forever (max_pending=2) →
`refused / 19 02 NRC 78`, not unresolved/no-answer. Registry,
mask echo, dedupe, late-reply, read-only allowlist all verified
good; these are labelling defects in a safety-adjacent report
("no-answer never means absent" is undermined by the first).

## L2. LaunchArm/AccentTools placeholder ack semantics and type holes

Probe: `LaunchArm.arm(..., speed_kmh=False)` arms (False == 0);
settings dict is unvalidated JSON (`target_kmh` arbitrary).
`AccentTools.restore_factory()` with nothing applied sets
pending "factory" and blocks a subsequent apply until ack —
hand-back creating an unresolved state. `effect_plan` is
ungated (snow/rain/meteor while driving is upstream MTools
behaviour; label it, since every other actuation is gated).
Accent plan carries no brand, known-file check, apps-map, or
probation-file semantics — abstract placeholder only, correctly
unsendable, but "sole accent owner" is not yet implemented
beyond the guard state machine.

## L3. Hand-back runner: placeholder hand-backs error but diag hand-backs still run; error masking

`run_sequence` with a placeholder hand-back records
`hand-back ValueError` and still sends later diag hand-backs
(probe) — good. But a mid-sequence placeholder error and a
hand-back error collapse into one string, and replies list
length no longer aligns with actions after an exception.
Callers cannot tell which step failed from the return value.

## L4. SaveDiag / misc canonical bounds

`savediag_plan(existing=100)` → delete_oldest 96 (probe): a
planner that would delete 96 snapshots to keep 5, with no cap
or sanity bound on `existing`. `gate_ok` with negative
`max_age_ms` fails closed (good). `da2e_calibration` correctly
refuses P/R both `00 00` + selector 04 (probe), and
`da2e_park` requires witness for `00 00` even if calibration
said otherwise (good).

## L5. Docs drift in logic-adjacent claims

Phase 9 doc: 862 vectors, candidate 9.2.1-rc1, "logic ready to
consume answers without redesign" — historical, but not labelled
historical in that file. README Phase 10 section retains
935-vector/9.3.1 truth under a historical heading (labelled,
acceptable). Native README 862 (M11). Writeops header says
"installer --apply to a real HU is still refused this PC phase"
while canonical bundles are installable candidates — the
refusal is about MDeck-native code, wording invites misreading.

---

# Verified good (re-probed, no finding)

- Registry exact-36 / quick-17 / KAFAS 0x5D / twin separate in
  JSON, Python, workers, native; scan read-only allowlist
  (3E 00, 19 02 {0C,FF,AF}, ident DIDs only, no F190 VIN),
  HSFZ framing direction, late/stale reply dropping, no
  learned-skip, MOST refused.
- Clear canonical sequence bytes/order, NRC21 retry-once 350 ms,
  session escalation + restore, info erase only after positive
  erase, no-answer never retransmitted, verified-only completion,
  DME-only scope, strict adapter reply parsing, NRC78 pending.
- Flap force payloads per variant (v1/v2/v3/vacuum bytes exact
  vs `collector.c:670-677,724-726`), release-probe never labels
  1 vs 2, hand-back always ungated, twin ack required before
  mode claimed, pending overwrite refused.
- Strobe allowlist exhaustive (Phase 11 reaudit + spot probe),
  dipped never on, virtual/bulk outputs unrepresentable,
  adapter STOP stop-all superset with awaiting-confirmation
  tracking, keepalive/session-loss retry-once modelled.
- xDrive DBE1 bytes, capability-first, NRC21 bounded 6,
  read-back bounded 8 both mirrors, adapter restore supersedes,
  DSC_G11 mechanism labelled unverified.
- CBS owner/offered/reset bytes/reset-took/refusal routing exact
  vs `cbs.h`; history ECU 0x63 + 27–123 shape exact vs
  `sh_request.h`; accent backup+probation order, restart gated
  both directions, placeholder type-separation (`sendable`
  False, transports refuse).
- DA2E uncalibrated fails closed; calibration distinguishability;
  gate type-strictness; confirm strictness in canonical layer.
- Tiers: candidate 11/11, car-proven **0/11**, native QNX
  **0/15**, overall 60–70% band basis unchanged by this audit.
  No finding here adds or removes car proof.

# Car / SDP / the maintainer-gated (unchanged, not host-fixable)

DA2E/speed/ignition/engine witness capture + binding (M8),
FLM01 channel map, flap S63 variant + per-bank reply classes,
DSC_G11 DBE1 capability, CBS F150 indexes + twin mirroring,
DID scaling capture vs ProTool (M2), HealthOwlFS load on
W20204I, service-history file behaviour on HU, clear sequence
per DME, timed-function visibility (0x19 especially), SDP 6.5
entitlement/cost, signing ceremony, tune vendor identification,
AirPlay in/out, hero likeness, parked-session approval.

# Recommended fix order (for fix teams; not done here)

1. H1: history change-sequence (copy/marker/target/file-verify/
   ownership) or remove standalone erase from canonical plan.
2. H2: tune identification evidence binding, restore/re-identify
   state fixes, label twin-send assumption.
3. H3: CBS F150-bound version + poll-module sequence; F90
   profile pins CBS 6 owners.
4. M1/M2: gauge-delta formula; scaling sentinel/range rejection.
5. M3/M4: flap conditional second-DME enforcement; canonical
   xDrive restore supersede.
6. M6/M7: strobe per-function completeness; launch upstream
   splits/refinement/best scope.
7. M9–M11: vector count/duplicates/coverage honesty, fixed-width
   native types, readiness/manifest claim corrections.
