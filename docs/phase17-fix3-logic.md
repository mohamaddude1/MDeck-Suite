# MDeck Phase 17 Fix3 — logic/UI (audit D + C residuals)

2026-12-14, PC only. Canonical bundles unchanged, UNSIGNED,
car-proven **0/11**, MDeck-native QNX **0/15**, overall
60–70% — nothing here raises a tier. No bundle rebuilt, no
version bump, `installer-exe/`, bundle builder and dist
untouched, no car contact, no push. Inputs:
`docs/phase17-audit-D-logic.md` (D17-01..07),
`docs/phase17-audit-C-ui.md` (RC17-01/02),
`docs/phase17-team3-native.md`. FLM01 map unchanged
(car-proven symmetric, NO front-indicator channel, mirror
repeaters only); NBT-AAD foreign via NBTApps,
detection-only, unchanged.

## D17-01 (Medium) — selective scan leased path: FIXED

`SharedCollector.scan(mode, group, address, previous,
progress=None, **engine_kw)` now runs full / quick-17 /
group / single / faulty re-scan under the identical
foreground + 42861 lease + NBT-AAD-busy discipline as
`full_scan` (which delegates to it). Selection is validated
(`f90logic.ScanPlan` construction) **before** any lease
acquire, so a bad mode/address (incl. 0x50) takes no lease
and polls nothing. The ScanPlan for the exact run is bound
to the report (`report.plan`, `collector.last_scan_plan`):
started only after the lease is held, recorded per ECU,
cancelled-partial on step-aside/cancel, never auto-resumed.
`previous` accepts a ScanReport or its results list.
Passing `mode/group/address/previous` to `full_scan()` (or
`cancel/progress` as engine kwargs) is an explicit
`TypeError` naming the leased API, replacing the old
ScanEngine-kwarg TypeError / silent-full-scan shapes.
Nested scan, background, NBT-AAD-active and pre-held lease
refusals are the same code path for every mode.

## D17-02 (Medium) — xDrive DSC identity gate: FIXED, fail-closed

Upstream conflict resolved toward the stricter upstream,
not invented: OwlDrive `xdrive_g30.c` is capability-based;
iDriveDeck `dsc_control_table.h` + `COMPATIBILITY.md`
allowlists the **write** to F150 indices
`0F1860/0F2510/0F2850` (`verified_write=1`) and treats
DSC_G11 `0F2100` — this F90's DSC — as status-only
("switching remains unavailable"). MDeck now follows
iDriveDeck:

- Identity first: `22 F150` from DSC 0x29, exact-length
  reply parsed and source-bound
  (`workers.xdrive_identity_from_f150`,
  `writeops.XDrive.identity_from_f150(reply, ecu=0x29)`,
  C `mw_xdrive_identity`). A caller-asserted index is never
  accepted by the adapter; malformed/wrong-ECU replies
  clear identity (fail closed). Status plan is now
  F150 → DBE1 → A155 (labelled unverified).
- Write (`2E DBE1`, capability ≠ target) requires
  `verified_write` identity in canonical workers, the
  writeops adapter and C `mw_xdrive_start(..., dsc_index)`.
  DSC_G11 / unknown / absent identity = status-only:
  capability/status reads and mode-verify read-back still
  work; writes refuse with the index named. **No bypass
  flag**: enabling DSC_G11 needs car capture evidence plus
  a deliberate the maintainer-approved first-write code change.
- Restore: superseding a **pending** write/read-back is
  always emitted ungated (hand-back). With nothing pending,
  restore is a fresh write and needs the same identity
  evidence; status-only/unknown returns no action
  (`GATE, []` canonical / `[]` + log adapter). Nothing
  MDeck wrote needs handing back there, and the car
  auto-restores AWD next ignition (upstream). This narrows
  the old "restore always sends" claim deliberately and is
  labelled in `writeops.FEATURES` (269 xdrive tier now
  "DSC_G11 status-only") and `simulate_all` (48 → **49**
  checks; new check is the DSC_G11 refusal).
- OwlDrive capability-only behaviour is preserved only as
  the documented rejected alternative; DBE1 bytes, NRC21
  bounded retry and read-back polls are unchanged.

## Lows

- **D17-03 CBS already-100**: `cbs_reset_took` /
  `mw_cbs_reset_took` now require a change — avail rises
  **to** 100 from below, or count/value increase.
  Already-100 before=after and count-wrap 31→0 with no
  other rise are not-took (fail closed, indistinguishable
  from no-change). Deliberately stricter than upstream
  CalgonDD `cbs.h` (bare `after.avail == 0x64`), labelled
  in code; sequence polling therefore reports unchanged
  instead of a false took.
- **D17-04 strobe refusal levels**: `record_refusal` on an
  FLM side clears tracked levels + last frame (like
  `_flm_stop`), so the next compose cannot re-emit the
  refused element; re-lighting needs an explicit request.
  STOP remains the superset hand-back.
- **D17-05 twin gauge/equal weaker**: f90logic adapter and
  C logic mirror port the canonical −100..450 kPa gauge
  bound — implausible bank = unknown, gauges/headline/
  delta/weaker all cleared, bank named. Equal banks:
  workers/C `weaker = -1` at delta 0 (f90logic already
  `None`); status-1 still names the silent/stale bank.
- **D17-06 canonical strobe pacing**: `workers.strobe_step`
  / `mw_strobe_step` now take `now_ms` + pacer; FLM bits
  with pwm>0 require a real `FlmPacer`, both sides checked
  before anything is emitted (paced side refuses the whole
  step), recorded on emit. Missing/forged pacer = GATE,
  bad clock = INVALID. pwm=0 FLM stop hand-back and
  non-FLM steps need no pacer. A QNX worker driving the
  canonical plan can no longer skip pacing; reply timeouts
  still feed `pacer.timeout()` (adapter `flm_timeout`).
- **D17-07 partial OFF**: composed partial OFF stays
  gated/session/paced while running (it re-emits remaining
  ON levels — never ungated). When composition is
  impossible because the show is not running or the FLM
  session is open-less (tracking-loss/restart), partial
  OFF emits the whole-side routine-stop hand-back instead
  of nothing. Pacing refusal while running+session remains
  a wait refusal (remaining levels already on; retry/STOP).
  Gate loss already stop-alls.
- **D17-07 duplicate DTC**: scan now refuses **any**
  duplicate DTC code (exact or differing status), matching
  `parse_dtc_reply`/`fault_details` — one code, one record,
  evidence never silently deduped. No upstream duplicate
  rule exists in the clones; fail-closed alignment is
  MDeck's, labelled in `scan.py`. (Rehearsal pattern
  generation already deduped its own truth; comment updated.)
- **D17-07 stale registry comment**: KAFAS line now cites
  `docs/f90-ecu-registry.json` `corrected_from: 0x50` and
  names the upstream reader JSON as the 0x50 source.

## Audit C / UI

RC17-01/02 were already closed by Team 3 (historical-line
exemption + guard hardening; GALLERY/SCREEN-SPECS restored
to per-phase truth). No current screen claims an xDrive
switch (269 is SportDeck; 112 row is the upstream optional
app, factual), so **no render changed and no screenshot
was taken**; the Phase-9 emulator write-flow mock is
historical concept, not a current screen. Checker re-run
by this fix: all sections PASS except terminology/gallery,
which flags `design/HERO-LICENCE.md:100,102` superseded-
version lines edited concurrently by the licence team
(17:06) — outside this fix's scope, left for its owner /
integration; no design file was touched here.

## Tests (exact, this run)

- New `framework/tests/test_phase17_fix3_logic.py`:
  **18/18 OK** (leased selective modes + refusals +
  step-aside partial plan; DSC_G11/unknown/wrong-ECU
  refusal, verified-identity write/restore, canonical
  gate; CBS took; refusal compose; twin implausible/equal;
  canonical pacing; partial OFF; duplicate DTC; registry).
- Scoped logic suite (fix3 + phase9/10/11/12/13/14/15
  logic/framework + f90logic + lease/scan): **329 ran, OK**.
- Native parity/counts suite (fix3 + phase17/16 team3 +
  phase12 improvement + phase13 FLM01 + phase9 workers +
  phase5 native + QA/cycle/invariants/e2e/phase6):
  **247 ran, OK** (first run 1 failure: vector-kind count
  60→62 assertion, fixed and re-run clean).
- `make -C framework/native test`: vectors **2,843** logic
  + **1,385** workers, nm gate OK. `test-asan`: OK.
  Vector deltas: workers +27 (1,048 unique, 62 kinds,
  declared/defined/exercised 62 incl. `mw_xdrive_identity`),
  logic +4 (2,666 unique). Existing `xd_start` vectors now
  carry a verified-write index and `strobe_step` vectors a
  spaced `now_ms`, preserving OK-path coverage; new lines
  cover identity/refusal/pacing/CBS/twin-equal parity.
- `writeops.simulate_all()`: **49 checks** OK.
- Full ci/bundle suites not re-run (concurrent Phase 17
  teams; integration owns the recount; bundle/installer-exe
  untouched by instruction).

## Files changed

- `framework/mdeck/collector.py`, `scan.py`, `registry.py`,
  `f90logic.py`, `workers.py`, `writeops.py`, `rehearsal.py`
  (comment).
- `framework/native/include/mdeck_workers.h`,
  `src/mdeck_workers.c`, `src/mdeck_logic.c`,
  `tests/test_workers.c`, `tests/vectors.txt`,
  `tests/vectors_workers.txt`, `README.md` (counts).
- `framework/tests/test_phase17_fix3_logic.py` (new) +
  count/API updates in phase5/7/9/10/11/12/13/14/15 tests
  (identity setup, pacer argument, duplicate-DTC refusal,
  simulate 49, vector counts; phase15 gate-label assertion
  updated to Team 3's nm-absent label).
- This doc. No bundle, version, design render, README/
  CHANGELOG, installer-exe or dist change.

## Remaining gated (unchanged)

Car-proven 0/11, native QNX 0/15. DSC_G11 xDrive write
stays status-only until car evidence + the maintainer-approved
first-write gate; DA2E/speed witnesses, flap variant, CBS
twin mirroring, FLM prior-level restoration unchanged.
