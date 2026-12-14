# MDeck Suite Phase 10 — Auditor D: F90 logic / write-ops (independent)

Scope: host/mock logic only, nothing sent to a car, no fixes made.
Car baseline: 2019 F90 pre-LCI, NBTevo_W20204I, twin DME 0x12/0x13,
BDC_G11 0x40, FLM01 0x43/0x44, KAFASG11 0x5D (not 0x50).
Code audited: `framework/mdeck/{f90logic,writeops,workers,scan,registry,guardrails,rehearsal}.py`,
`framework/native/{src,include}/mdeck_workers.*`, registry JSON, phase-9 docs.
Upstream evidence checked in-tree: CalgonDD `repos/Custom-ID6-Apps/source`,
OwlDrive `repos/dds-owldrive-mg1`, iDriveDeck `repos/iDriveDeck` (plain-text read).

## Counts

- **High: 5 · Medium: 7 · Low: 3 · Total findings: 15**
- Verified-good areas: 8 (listed at end). No finding is car-proven harm:
  everything audited is PC/mock logic; severity = risk if this logic is
  ported to the QNX worker as-is.

## High

### D-H1. Two parallel write implementations diverge; no single source of truth
`writeops.py`+`f90logic.py` and `workers.py`+native `mdeck_workers.c` both
implement fault-clear, flap, xDrive, CBS, strobe, accent, tune — with
different bytes, gates and hand-backs (details D-H2/H3/H4, D-M4). Payload
docs cite both (`docs/payload-map.md:754-756` writeops;
`docs/phase9-native-workers.md:83-160` workers). A porter can pick either
and get different car behaviour; parity vectors only bind workers.py↔C,
not writeops↔workers. Pick one canonical sequence per feature before port.

### D-H2. Exhaust flap: writeops bytes are the wrong variant family for S63TU; workers variant resolution mis-models upstream
- `writeops.ExhaustFlap.MODES`: open `2F 60 FD 03 14 FE`, closed
  `03 23 28`, no variant probe, hand-back only `2F 60 FD 00`. Those bytes
  trace to OwlDrive `src/exhaust_flap.c:16-19` / CalgonDD BM3 proto
  (B58/BM3-proven), **not** CalgonDD MCodes collector variants
  (`collector.c:634-643,670-677`): v1 duty×100 open `03 03 E8` (B58/DME8),
  **v2 S63TU-family duty×655.36+hold open `03 19 99 FF` / closed
  `03 E6 66 FF`**, v3 `2F 61 1E` regulated. On this S63 car writeops
  would send an unproven duty format to both DMEs and, if the DME wanted
  611E, hand back the wrong identifier. Twin-DME addressing itself is
  correct (both 0x12/0x13 always).
- `workers.flap_actions/flap_variant` has the right variant table but the
  resolution logic does not match upstream: upstream release-probe only
  identifies electric-vs-regulated, then force v1 → NRC 0x13 ⇒ v2 →
  NRC 0x22/0x31 ⇒ try v3 (`collector.c:685-742`). Workers maps
  "release probe positive ⇒ variant 1" and "release NRC13 ⇒ variant 2"
  (`workers.py:345-360`), states upstream never produces; a v2 car would
  be mislabelled v1. Test `test_phase9_workers.py:275` locks in the
  wrong mapping. Docs claim "variant resolved from replies (NRC 13 →
  variant 2…)" (`phase9-native-workers.md:98-101`) without the force-step
  that produces that NRC.

### D-H3. Fault clear widened to all 36 ECUs; the two implementations each drop half the upstream sequence
- `writeops.fault_clear_flow()` allows every registry ECU incl. ACSM
  airbag 0x01, DSC 0x29, EGS 0x18, KAFAS 0x5D with plain `14 FF FF FF`.
  Upstream CalgonDD clear is DME-only by owner choice
  (`collector.c:558-567` "Engine (DME, 0x12) only"); f90logic's own v1
  policy is DME-only (`f90logic.py:517-525`). Phase-9 widening is a
  deliberate-looking line (`writeops.py:555-560`) with no per-ECU-class
  justification (session/security needs, safety ECUs) in evidence.
- `f90logic.ClearFlow` has snapshot+confirm-codes+Park/speed0+ignition-on+
  engine-off+single-send+mandatory re-read, but **no** upstream NRC 0x21
  retry-once, no NRC 22/31/7E/7F extended-session escalation, no DME
  info-memory erase `31 01 0F 06`, no session restore
  (`collector.c:567-622`).
- `workers.ClearFlow` has exactly those upstream steps but **none** of
  snapshot, confirm-naming-codes, ignition/engine witnesses — only
  `fault_count>0`, a truthy confirm and Park/speed0 (`workers.py:255-285`).
  Neither implementation alone is the cited sequence + F90 interlocks.

### D-H4. Accent plan emits an ungated iDrive restart (apply and factory-restore)
`workers.accent_plan` returns `[FILE_OP, RESTART]` for both apply and
`rgb==0` factory restore with no confirm/Park/speed check
(`workers.py:462-476`), bypassing the gated `restart_plan` directly below
it. Docs state "Restart iDrive: confirm + Park/speed-0"
(`phase9-native-workers.md:119-126`). `writeops.AccentTools` gates
correctly (confirm+park, backup+probation via guardrails) but its wire
payloads `accent=<name>` / `accent=factory` to HU 0x63 are invented
placeholders, as is `LaunchArm`'s JSON/`b"disarm"` to 0x63 — labelled
synthetic in one place, not type-separated from real Actions, so a naive
transport wiring would send them.

### D-H5. Strobe generic held-output path allows arbitrary/invented channels incl. dipped beam
`StrobeGate.hold_output` accepts any byte except virtual 0x0D/0x0E and
bulk 0xFE (`f90logic.py:826-845`) — including BDC outputs 0x01/0x02
(dipped AL_L/R), 0x12/0x13, and unmapped ids. Upstream MStrobe
`lamp_allowed()` refuses dipped beam and 0xFE in both gate modes
(`mstrobe_worker.c:102-115`), and MLights mapping on this car is
incomplete (front elements unmapped in FLM01). `beam("both","low")` also
emits timed fn 0x03 for 6000 ticks (60 s low beam), contrary to upstream
"dipped beam is never pulsed or switched on". If the maintainer wants low-beam
control that is his call on his car, but it currently arrives via a
generic unlabelled channel path, not an explicit named feature.
Workers' mask design (virtual/forbidden unrepresentable) is the safer shape.

## Medium

### D-M1. DA2E Park encoding conflict is handled fail-closed, but witness acquisition does not exist
Upstreams genuinely conflict: CalgonDD gate requires DA2E reply
`00 06` exactly (`mstrobe_worker.c:206-214`); OwlDrive accepts
`00 06`/`00 01`, or `00 00` only with DME selector `22 5542 == 0x04`
(`xdrive_g30.c:49-69`, G30 dev car measured P=`00 00`); iDriveDeck notes
an EGS variant reporting identical DA2E in P/N/D, worked around via DA27
(`xdrive_control.h:97-98`). MDeck correctly refuses to guess:
`workers.da2e_park` uncalibrated ⇒ unknown always; `VehicleGate.park`
must be a positive report. Gaps: (a) nothing in-tree captures/produces a
calibration, a speed witness, or ignition/engine witnesses — every gate
is caller-asserted booleans, so interlock strength is unproven end-to-end;
(b) calibrated exact-match with `need_witness=0` would accept a `00 00`
calibration, the exact empty-answer ambiguity OwlDrive warns about;
(c) scan allowlist (`scan.py:34-55`) cannot even read DA2E/5542/4205, so
the witness source must be a separate, unaudited path.

### D-M2. MStrobe gates-OFF upstream risk is real if any upstream worker code is reused
Upstream ships `MSTROBE_GATES 0` — no Park/speed check at all, owner
decision 2026-11-18 (`mstrobe_worker.c:78-84,245,1295`;
`docs/MSTROBE_PATTERNS.md:16`). MDeck logic compiles gates in and has no
track bypass — good — but `workers.strobe_sessions()` is an ungated
helper whose docstring pushes gating to the caller, there is no pattern
runner in workers/native enforcing fresh gate per step (only
`strobe_step` checks), and `StrobeGate.start` needs no explicit confirm.
Port must not inherit upstream `show()`/session handling without the gate.

### D-M3. CBS/service: correct bytes, weak provenance and a retransmit hole
Offered set, owners, 15-byte reset and reset-took rule match CalgonDD
`cbs.h:146-178` exactly in both implementations. Issues: (a) oil/NOx
items route to DME 0x12 only — upstream single-DME assumption, unverified
for twin-DME S63 (does 0x13 mirror CBS?); (b) CBS version 5/6 and
before-state are caller-asserted, nothing reads `22 10 01`/`22 10 02`
(refusal reason) in the sequence; (c) `writeops.ServiceReset.verify`
clears `_pending` **before** validating the re-read, so a malformed
re-read loses the unresolved state and a fresh reset can be requested —
blind retransmit of a possibly-delivered CBS reset; (d) service-history
add/erase (workers) takes caller record bytes ≤28 with backup/restore
left to caller, no exact-bytes preview enforced in logic.

### D-M4. Hand-back/restore is not "always" despite header claims
- Exhaust: `set_mode("auto", other_owner=…)` is refused by the ownership
  check before the auto branch (`writeops.py:199-207`) — hand-back blocked
  by the other owner. `handback()` no-ops if `held` is False even after an
  unacknowledged force (no ack tracking at all; mode/held set before reply).
- Tune: `restore_previous` is Park-gated and consumes `_previous` before
  `set_slot` succeeds, so a gate refusal loses the restore target
  (`writeops.py:435-440`); it also synthesises `confirm=True`.
- Strobe: `front_indicator/rear_indicator(off)` require running state and
  (front) an open FLM session, so manual off can be refused;
  `workers.strobe_stop(mask)` only hands back outputs present in a
  caller-supplied mask — an incomplete mask strands held outputs, and
  there is no retry/pending tracking (f90logic has it).
- xDrive: `writeops.XDrive.restore()` no-ops when cached `mode==1`
  (stale cache ⇒ no AWD restore sent); workers' restore always sends +
  read-back — the safer shape.

### D-M5. State claimed before acknowledgement; unbounded/ unused retry machinery
Exhaust mode, tune `_previous/_pending`, accent `applied` are set on
intent emission, not on ack/read-back. `writeops.XDrive.BUSY_RETRIES=6`
is defined but never used — retry bounding is caller's problem, while
workers bounds NRC 0x21 correctly (6 sends, matching OwlDrive
`xdrive_g30.c:104-115`) but its read-back state re-polls forever on
`readback=-1` with no deadline (upstream: 2 s poll then "unconfirmed").
xDrive capability accepts any non-zero DBE1 byte as AWD in both
implementations (upstream same, but F90 DSC_G11 unverified — a garbage
byte would read as capability+AWD).

### D-M6. ClearFlow re-read-unknown deadlock
After a failed re-read (`reread-unknown`), the ECU stays in
`_clear_unresolved` (correct never-retransmit), but `record_reread` is
only accepted in `awaiting-reread`, so there is no path to resolve it:
new snapshot → request → confirm refused forever for that ECU in this
flow object. Safe direction, but a permanent wedge with no documented
recovery (new flow object silently resets the protection).

### D-M7. Tune-slot placeholder bytes are sendable-shaped; twin-DME not addressed
`workers.tune_plan` emits abstract `[change, value]` and read-back
`00 00` Actions to DME 0x12 only — documented as replaced at port time,
but indistinguishable in type from real UDS actions; if wired to a
transport it sends invented bytes to one bank. `writeops.TuneSlot`
correctly refuses to invent vendor bytes and requires an identified
profile, but the profile's single ECU is trusted as-is (no twin-DME
check for map/flap on S63).

## Low

### D-L1. 586F signedness conflict; candidate scalings present but labelled
Only 4205 (raw/128 kPa) and 586F are decoded as corroborated in
workers/native (`sport_channel` passes everything else raw+unverified —
correct). But `rehearsal._candidate_decodes` computes 586F as unsigned
`u16*0.001 bar` vs workers' signed s16 hPa — opposite results below
zero/low pressure, exactly where s63 doc says verify signedness. It also
computes 4201 raw/256, labelled UNVERIFIED in records; acceptable for
rehearsal, must not leak into gauges. Ambient sharing in
`BankBalanceMonitor` (one bank's ambient used for both gauges, labelled
by source) is disclosed, not merged boost — acceptable, watch UI labelling.

### D-L2. Confirm checks inconsistent between implementations
writeops requires `confirm is True`; workers/native accept any truthy
confirm. `ServiceReset.request(confirm_item=True)` passes for item 0x01
(`True == 1`). Gate ages differ by feature (ClearFlow 5 s vs strobe/
writeops/workers 2 s) without stated rationale.

### D-L3. Registry mirror drift risk (currently consistent)
`registry.py`, `docs/f90-ecu-registry.json` and `workers.REGISTRY` all
hold the same 36 addresses, KAFAS 0x5D, FLM01 0x43/0x44, BDC 0x40,
quick-scan = 17 — verified by address-set comparison. But workers'
ordering differs (FLM after USS vs body block), so scan order differs
between implementations, and nothing mechanically diffs the three copies.

## Verified good (evidence)

1. Twin DME never merged/averaged: headline = lower bank, one bank
   missing/stale ⇒ unknown, bank-swap raises (`f90logic.py:216-263`,
   `workers.twin_boost`); scan/clear/flap address 0x12 and 0x13 separately.
2. Registry: 36 ECUs, KAFAS 0x5D with 0x50 asserted absent and dropped as
   unknown source; no learned-skip; late replies dropped, never
   attributed to next ECU (`scan.py`, `f90logic.ScanPlan`).
3. Scan transport is read-only by allowlist (3E/19 02/22 ident DIDs only;
   14/10/27/2E/2F/31 unsendable) and HSFZ-only, MOST refused.
4. xDrive sequence shape matches OwlDrive: capability `22 DBE1` first,
   confirm+Park+speed0, `2E DBE1 00/01`, NRC 0x21 bounded retry,
   read-back, AWD auto-restore next ignition noted, DSC_G11 F90 mechanism
   honestly tiered mock-tested/unverified.
5. CBS bytes/owners/offered/reset-took byte-identical to CalgonDD cbs.h.
6. Strobe f90logic: per-step fresh gate, gate loss ⇒ hand-back, STOP
   never gated, per-output hand-back (bulk FE refused), timed end
   ticks=1, FLM whole-side labelled unmapped, per-channel FLM and
   D6DC/virtual 0x0D/0x0E/timed 0x06/0x07 refused, no auto-resume,
   timeout/max-run auto hand-back, bounded hand-back retry + off fallback.
7. Accent guardrails: factory-backup-verified + probation before first
   write, 3-failed-boots auto-revert ported from CalgonDD picture_guard.
8. No invented DID scalings in the gauge path: only 4205/586F decode,
   rest raw+unverified; alert thresholds ship disabled as unverified.

## Top risks to resolve before any car port (no fixes made here)

1. Choose one canonical implementation per write feature (D-H1) — today
   flap bytes and clear sequence differ by which file a porter reads.
2. Flap variant for S63TU must be probe-resolved per upstream force/NRC
   sequence, not fixed BM3/Owl bytes (D-H2).
3. Decide fault-clear scope (DME-only upstream vs 36-ECU) explicitly,
   especially ACSM/DSC/EGS (D-H3).
4. Gate the accent restart and close the generic strobe channel path
   (D-H4, D-H5); acquire real Park/speed witnesses (DA2E calibration
   capture on this car) before trusting any gate (D-M1).

---

## Re-audit (Phase 10 fix verification, independent)

Scope: host/mock only, nothing sent to a car, no fixes made in this
pass. Checked `docs/phase10-logic-fix.md` claims against code in
`workers.py`/`writeops.py`/`f90logic.py`/`rehearsal.py`, native
`mdeck_workers.c/.h`, docs, plus adversarial probes beyond the
shipped tests (all-36 clear refusal, full flap-variant table,
accent gate matrix, lamp table, beam/timed/hold OFF paths, DA2E
calibration matrix, hand-back edges, confirm typing).

Tests run: `test_phase10_logic_fix` (30) + `test_phase9_workers`
(17, incl. gcc/clang/ASan native parity, 906 vector lines) = 47 OK;
`test_f90logic` + `test_phase9_framework` + `test_invariants` = 80
OK; `writeops.simulate_all()` = 41 checks OK. Full suite / bundle
hash pin not re-run (coordinator integration, per fix doc).

### Counts

- **Fixed: 9 · Partial: 6 · Remaining (host-fixable, untouched): 0**
  of 15. No finding is wholly unaddressed; every partial below has
  the main hazard closed and a named residual. Car-evidence items
  (DA2E/speed witnesses, twin CBS, FLM map, S63 flap variant,
  DSC_G11) remain mock-tested only, as the fix doc states.

### Verdicts

- **D-H1 PARTIAL — canonical declared, delegation incomplete.**
  `workers.py`+native declared canonical; flap/CBS/clear genuinely
  delegate; parity tests bind flap (all variants+hand-back), CBS,
  xDrive restore, registry three-way. Residual: strobe frames and
  xDrive READ/WRITE bytes are still constructed independently in
  `f90logic.StrobeGate`/`writeops.XDrive` (probe-verified
  byte-identical today: held `2f4501031064`, timed
  `2ed54200050032`, FLM frame, xDrive `2edbe100`), accent/tune
  abstract payloads differ between layers (both unsendable), and
  no parity test binds strobe/xDrive-write/clear-adapter bytes.
  `docs/payload-map.md` still cites writeops + stale 862 vectors /
  30 checks. Divergence is now detectable only where tested.
- **D-H2 FIXED — flap probe.** BM3/Owl `03 14 FE` gone (comment
  only). Full stage×reply table matches upstream force/NRC:
  release 60FD positive → force v1 (never labels v1), v1 NRC13 →
  force v2 `2f60fd031999ff`/`03e666ff`, NRC22/31 → v3 611E,
  regulated/vacuum branches, abort → hand-back. Twin DMEs always;
  unknown-variant hand-back releases 60FD+611E+60C1 to both.
  Writeops probe end-to-end (S63 path) verified; mode claimed on
  0x12 ack with 0x13 ack explicitly pending.
- **D-H3 PARTIAL — clear DME-only + full sequence, one contract
  hazard.** All 34 non-DME registry ECUs refused in workers
  (ACSM/DSC/EGS/KAFAS incl.), f90 `allowed=(0x12,0x13)`, snapshot +
  confirm-naming + Park/speed-0 + ignition-on + engine-off, and
  the cited sequence verified byte-for-byte incl. session path on
  0x13 (`1003,14ffffff,31010f06,19020c,1001`), NRC21 retry-once,
  no-answer never retransmitted. Residual: workers/native
  `ClearFlow.reply` in re-read state treats any code ≠ 4 (incl.
  NRC-class 1/2/3) as done (state 7) — a porter feeding an NRC
  code instead of the documented code 4 ("re-read failed") would
  claim completion without a successful re-read. The f90 adapter
  maps correctly (`dtcs=None` → 4, success → 0), so the hazard is
  contract-level, not in the adapter path.
- **D-H4 FIXED — accent gate + placeholders.** Gate matrix
  verified: apply refuses whole without strict confirm + Park/
  speed-0; factory restore always emits file-op, restart only
  when gated, in workers and writeops. Accent/launch actions are
  ecu 0, placeholder, `sendable=False`; `run_sequence` and
  `SimECU` refuse them (incl. as hand-back, reported as error).
- **D-H5 FIXED — lamp_allowed / generic channel closed.**
  `lamp_allowed` refuses timed fn 0x03, held 0x01/0x02, bulk 0xFE
  when switching on (OFF always allowed) in workers/native/
  f90logic; workers dipped mask bit refused on step+sessions;
  `hold_output` allowlist is mirror/rear only (0x10/0x11/0x20/
  0x21), virtual/dipped/unmapped refused; `beam("both","low",on)`
  refused, ticks=1 end allowed. Notes: `lamp_allowed` alone
  permits virtual 0x0D/timed 0x06 (blocked by allowlist/mask/
  TIMED_FORBIDDEN at call sites); per-side `beam("left","low")`
  still drives FLM whole-side, labelled unmapped — explicit
  named path, not the generic channel. `hold_output(0x01,0)`
  (off direction) emits and tracks 0x01 as held until STOP.
- **D-M1 PARTIAL — DA2E logic fixed, witnesses still caller-
  asserted.** 00 00 calibration requires selector witness even
  with `need_witness=0`; `da2e_calibration` rejects P/N/D-
  identical and P/N same-selector, accepts witness-distinguished
  00 00; `witness_read_plan` = EGS `22da2e` + DME `225542`;
  uncalibrated fails closed. Remaining exactly as fix doc:
  on-car capture, speed/ignition/engine witnesses have no cited
  DID and stay caller-asserted, scan allowlist ident-only.
- **D-M2 PARTIAL — sessions/start gated, no pattern runner.**
  `strobe_sessions` strict-confirm + gate, dipped bit refused;
  `StrobeGate.start` requires explicit confirm; no track bypass;
  per-step gate in `strobe_step`/`_step_gate`. Residual:
  `strobe_step` itself takes no confirm and does not require a
  prior session call — a porter must still sequence
  sessions→steps; there is no runner enforcing it.
- **D-M3 PARTIAL — retransmit hole closed, version/twin evidence
  open.** Malformed/bool re-read keeps CBS unresolved, no blind
  resend; `confirm_item=True` rejected; before-state must be
  numeric avail/count/value; `cbs_before_plan`/`cbs_refusal_plan`
  (`221001`/`221002`) exist; twin-DME items labelled unverified;
  history add requires saved backup + exact-bytes preview (erase
  requires backup, no preview). Residual: CBS version 5/6 and
  before-state are still caller-asserted — nothing parses/enforces
  the `22 10 01` read before `ServiceReset.request`; 0x13 CBS
  mirroring unverified (car evidence).
- **D-M4 PARTIAL — named hand-backs fixed, OFF-path edges remain.**
  Flap auto never blocked by owner/gate, unacked-force hand-back
  emits; tune restore needs explicit confirm, target retained on
  refusal, consumed only on read-back; front/rear indicator OFF
  always emitted ungated; `strobe_stop_all` full hand-back
  regardless of mask; xDrive restore always sends + read-back
  even with cached AWD. Residuals: `workers.strobe_stop(mask)`
  still exists and an incomplete mask still strands outputs if a
  caller uses it instead of `strobe_stop_all`; f90
  `beam(...,False)`, `timed_function(fn,1)`, `hold_output(out,0)`
  and `flm_whole_side(pwm=0)` OFF paths still require
  running/session/gate when called directly (STOP/`stop()` is
  the always-available route and gate loss triggers it);
  `ExhaustFlap.handback()` default still no-ops when never held
  (`set_mode("auto")`/`always=True` always emit).
- **D-M5 FIXED — ack-claimed state, bounded retries.** Flap mode,
  tune current, accent applied, launch armed, xDrive mode all
  claimed only on ack/read-back/capability; NRC21 bounded at 6
  sends both layers; read-back polls bounded 8×250 ms both
  layers; xDrive capability byte must be exactly 0/1 (garbage
  `07` → unknown/INVALID, never AWD).
- **D-M6 FIXED — clear recovery.** Workers `retry_reread()`
  (re-read only, never re-erase) and f90 `record_reread` retry in
  `reread-unknown` + `resolve_unresolved` with fresh read both
  verified; plain snapshot still does not re-arm a clear.
- **D-M7 FIXED — tune placeholders + twin profile.**
  `tune_plan` actions PLACEHOLDER/ecu 0/unsendable, `SimECU`
  refuses; `TuneSlot.identify` refuses any slot (incl. `"read"`)
  not addressing both 0x12+0x13.
- **D-L1 FIXED — 586F signed.** Rehearsal decode is s16
  (`FF9C` → -0.1 bar) matching workers/native; 4201 candidate
  remains rehearsal-only, labelled unproven in code.
- **D-L2 FIXED — strict confirm, unified gate age.** Workers
  `confirm_ok` = True/int-1 only (2/"yes"/1.0 refused);
  writeops/f90logic are stricter still (`confirm is True`, int 1
  refused — fail-closed asymmetry, noted); ClearFlow gate age
  unified to 2 s; CBS `True == 1` hole closed.
- **D-L3 FIXED — registry parity.** Three-way test binds order,
  quick-scan and group across registry.py / workers.REGISTRY /
  docs JSON (36, KAFAS 0x5D); scan order now identical.

### Residual risks for the porter (in priority order)

1. D-H1: delegate or parity-bind strobe/xDrive-write bytes;
   refresh payload-map citations/counts.
2. D-H3: make re-read-state NRC codes unresolved, not done, in
   workers+native (and vectors).
3. D-M4: retire/alias `strobe_stop(mask)` to stop-all semantics;
   make beam/timed/hold OFF ungated like indicator OFF.
4. D-M1/M3 car evidence: DA2E + speed witness capture, CBS
   version/twin read — unchanged, parked proof pending.

## FINAL RE-AUDIT (FIX2 logic residuals, independent)

Date: 2026-12-14. Host/mock only, nothing sent to a car. Read the
re-audit verdicts above + `docs/phase10-fix2-logic-licence.md`
(D section). Verified targeted tests myself, not from the doc:
`test_phase10_fix2_logic` (11) + `test_phase10_logic_fix` (30) =
41 OK; `test_phase9_workers` + `test_f90logic` + `test_invariants`
+ `test_phase9_framework` = 97 OK (incl. native gcc/clang/ASan
parity); total 138 OK as claimed. `writeops.simulate_all()` =
41 checks OK. Native vectors: 935 non-comment lines in
`vectors_workers.txt` as claimed. Plus adversarial probes beyond
the shipped tests (below).

### Verdict per previously partial finding

- **D-H1 FIXED (wire bytes; substantially).** Canonical
  constructors in workers (`strobe_held/handback/timed_action`,
  `flm_frame/stop_action`, `session_action`,
  `xdrive_read/write_action`); grep confirms f90logic/writeops
  build strobe/xDrive bytes only through them (no local byte
  table; remaining `bytes([...])` in writeops is SimECU response
  synthesis). Parity tests bind strobe frames, xDrive
  read/write/cached-verify/restore, clear-adapter sequence
  byte-for-byte. payload-map superseding note carries 935
  vectors / 41 checks (historical 862 below it is labelled
  historical). Residual, non-wire: accent/tune abstract
  placeholder payloads still differ between layers — both ecu 0,
  `sendable=False`, refused by SimECU; no divergence can reach a
  car. Counted fixed on that basis.
- **D-H3 FIXED.** Probed ClearFlow re-read state directly: codes
  1/2/3/4/99/-1/True all stay in re-read (state 6, re-emit
  `19020c`), never done; only code 0 completes (state 7).
  Extended-session path: 5 failed re-reads → unresolved state 8,
  further reply refused, `retry_reread()` re-arms re-read only,
  code 0 then completes with session restore `1001`. Session
  restore only on done. Native parity via vectors above.
- **D-M1 PARTIAL (remaining, car evidence).** Unchanged: DA2E /
  speed / ignition / engine witnesses caller-asserted, no cited
  DID; on-car capture pending parked session. Not host-fixable.
- **D-M2 FIXED.** Probed `workers.strobe_step`: confirm
  None/False/2/"yes"/1.0 refused, True/int-1 accepted;
  session_mask 0 / non-covering refused, covering/superset
  accepted, bool/str mask INVALID; fail-closed defaults (no
  confirm/session args) refused; moving gate refused even with
  confirm+session. Sequencing sessions→steps now enforced by
  the arguments in workers + native (8-arg harness in vectors).
- **D-M3 PARTIAL (remaining, evidence).** Unchanged: CBS version
  5/6 and before-state caller-asserted (nothing enforces parsing
  the `22 10 01` read before `ServiceReset.request`), twin-DME
  0x13 CBS mirroring unverified. Retransmit hole stays closed.
- **D-M4 FIXED (substantially).** Probed: `strobe_stop(0)` ==
  `strobe_stop(0x01)` == `strobe_stop_all()` (11 actions: timed
  ends, per-output hand-backs, FLM stops, default sessions) —
  incomplete mask cannot strand outputs. Direct OFF paths on a
  fresh, never-started StrobeGate under a moving gate (and
  gate=None where probed): beam per-side/both OFF, timed ticks=1
  end (incl. dipped 0x03), hold_output(out,0) mapped/dipped/
  unmapped, flm pwm=0 all emit hand-back, track nothing as held;
  virtual 0x0D/0x0E and bulk 0xFE refused both directions; every
  ON path probed still refused ungated/session-less. Residual
  noted, not counted against: `ExhaustFlap.handback()` default
  still no-ops when never held (`always=True`/`set_mode("auto")`
  emit) — nothing held means nothing stranded; unacked-force
  hand-back emits (tested).

Previously fixed D-H2/H4/H5/M5/M6/M7/L1/L2/L3 stand (covered by
the 138 targeted tests above; D-H5's `hold_output(0x01,0)` tracked-
held note is closed by the D-M4 OFF fix).

### Final counts (15 findings)

- **Fixed: 13** (D-H1, D-H2, D-H3, D-H4, D-H5, D-M2, D-M4, D-M5,
  D-M6, D-M7, D-L1, D-L2, D-L3 — H1/M4 substantially, residuals
  named above and non-sendable/non-stranding)
- **Partial: 2** (D-M1 DA2E/witness capture, D-M3 CBS
  version/twin evidence — both car-evidence, mock-tested only)
- **Remaining (host-fixable, untouched): 0.** Remaining car
  proof unchanged: DA2E/speed/ignition/engine witness capture,
  CBS version/twin-DME 0x13, FLM01 channel map, S63 flap variant
  + DSC_G11 on-car proof. Nothing was changed by this re-audit
  except this appended verdict.
