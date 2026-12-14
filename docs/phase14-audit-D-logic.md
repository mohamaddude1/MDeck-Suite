# MDeck Phase 14 Audit D — F90 logic / write-ops (independent)

2026-12-14, PC only, read-only except this file. No fix, rebuild,
push, car contact, NBT-AAD contact, or `framework/installer-exe/`
work. Tree audited: canonical **9.3.10-rc1** (Phase 13 integration
truth), candidate 11/11, **car-proven renumbered set 0/11**,
MDeck-native QNX **0/15**, overall 60–70% — nothing in this audit
raises a tier. Adversarial probes: `/tmp/p14probe.py` (not in tree).

Baseline: 2019 F90 M5 pre-LCI, twin DME `0x12 DME8FF_R` /
`0x13 DME8FF_L`, BDC_G11 `0x40`, FLM01 `0x43/0x44`, KAFASG11
`0x5D` (not `0x50`), exact-36, quick-17. FLM01 map car-proven
2026-12-14 **at map tier only**: DRL CH1+CH10, low CH2+CH3+CH9,
high CH5+CH7, cornering CH6, side marker CH4, CH8/CH11/CH12
nothing, **no front-indicator FLM channel** (mirror repeaters).

Tests run by this auditor (no rebuild):
`test_phase13_fix_logic_installer + test_phase12_fix2_f90 +
test_phase12_fix3_f90 + test_f90logic + test_phase9_workers +
test_invariants` = **158 tests OK** (`PYTHONDONTWRITEBYTECODE=1`).
`writeops.simulate_all()` ok, 48 checks. Native C was read, not
compiled; integration's gcc/ASan claim was not re-verified here.

## Verdict

- Registry, FLM01 bytes, twin-DME separation and the canonical
  byte sequences themselves are correct (Verified good, below).
  Phase 13 D findings H1/M1–M7/L1–L4 are closed as documented;
  none of the findings below is a re-report of those.
- The residual risk is again state-machine re-entrancy around
  hand-back: two paths can strand an outstanding sequence or
  silently not send a hand-back that the caller reasonably
  believes is ungated.
- **2 High, 6 Medium, 5 Low.** All host-fixable except the
  car/SDP/the maintainer list at the end.

---

# High

## H1. Fault-clear adapter: `request_clear` / failed re-read strand the outstanding sequence (M3-class, new doors)

- `ClearFlow.request_clear` (`f90logic.py:773`) has no state
  guard. Probe: snapshot `0x12` → request → confirm (erase sent,
  state `awaiting-reread`, canonical state 1) → `request_clear
  (0x12)` again returns **True** and moves the adapter to
  `awaiting-confirm`. `clear_reply(0x12, 54)` is then dropped
  (state check), and — because the Phase 13 M3 snapshot guard
  only covers `awaiting-reread`/`sequence-incomplete`/
  `reread-unknown` — a snapshot for the other bank `0x13` is now
  **allowed**, abandoning the in-flight `0x12` sequence, its
  pending step and any session restore. `_clear_unresolved`
  still blocks a retransmit to `0x12`, but the sequence evidence
  and restore are lost, exactly what M3 was meant to prevent.
- Same class: `record_reread_reply(addr, None)` (or a malformed
  59 02) **before** the outstanding canonical step reply moves
  the adapter to `reread-unknown` while canonical state is still
  1–5; `clear_reply` then drops the step reply
  (`awaiting-reread`/`sequence-incomplete` only). Probe
  confirmed. Recovery requires a valid reply-parsed re-read to
  reach `sequence-incomplete` first — the step reply itself,
  which is the missing evidence, cannot be fed.
- Related: a caller-asserted zero-DTC `record_reread` drives the
  canonical sequence to terminal state 7 (adapter correctly
  labels `not-verified`, unresolved retained), after which a
  genuine reply-parsed zero re-read is dropped as "already
  terminal" — verified can never be reached from there;
  `resolve_unresolved_reply` recovers to a fresh snapshot but
  the verified outcome is permanently lost.
- Fix (host): refuse `request_clear` in
  `awaiting-reread`/`sequence-incomplete`/`reread-unknown`
  (any ECU); accept step replies in `reread-unknown` when
  canonical state is 1–5 (or refuse the failed-re-read
  transition until steps complete); do not advance the canonical
  sequence on a caller-asserted re-read (label only), so a later
  reply-parsed re-read can still verify. Regressions for all
  three probes.

## H2. Collector: hand-back-flagged actions inside `actions` are silently not sent on early refusal

- `SharedCollector.run_write` (`collector.py:96`) documents
  "Hand-back always runs … (step-aside, gate loss, exception,
  NBT-AAD active, lease held elsewhere)". That is true only for
  the separate `handback_actions=` argument. Probe:
  `run_write(StrobeGate().stop(now))` (23 actions, all
  `handback=True` — the exact shape Phase 13 H1 fixed so adapter
  STOP runs ungated through `run_sequence`) sends **0/23** when
  NBT-AAD is active, and **0/23** when no `gate_check` is
  supplied; the same list as `handback_actions=` sends 23/23 in
  both cases. Lease-held and not-foreground early returns have
  the same shape.
- A runner that passes a mixed list (actuations + their
  hand-backs, the natural adapter output) therefore loses the
  hand-backs precisely in the contention/gate-loss situations
  the hand-back-always rule exists for, with only a generic
  busy/refused error naming no lost hand-back.
- Fix (host): in every early-refusal path, partition `actions`
  and run the `handback=True` subset through `run_sequence`
  (replies index-aligned), or refuse the mixed shape loudly at
  entry. Regression: adapter STOP as `actions` under NBT-AAD
  active / lease held / no gate_check sends 23/23.

# Medium

## M1. Flap hand-back chain deviates from upstream: NRC never threaded, extra identifiers sent

- `workers.flap_handback_next(variant, index, reply_class,
  nrc=None)` (`workers.py:835`) ignores `nrc` entirely and
  advances on **any** failure. Upstream `collector.c` flap()
  mode 0: known regulated (variant 3) falls through to 60FD
  **only on NRC 0x31**; any other NRC/no-answer on 611E ends
  the hand-back with a failure report. Probe:
  `flap_handback_next(3, 0, 3, nrc=0x22)` → 1 (sends 60FD, then
  611E again, then vacuum 60C1); `flap_handback_next(3, 0, 4)`
  (no-answer) → 1. The adapter (`writeops.py:593`) never passes
  an NRC, so the distinction is unrepresentable end-to-end.
- Unknown variant: upstream releases 611E after a positive 60FD
  and stops regardless of that result; MDeck advances from a
  failed 611E to vacuum 60C1 (`flap_handback_next(0, 1, 3)` → 2).
  Extra release sends are idempotent in effect, but the docs/
  docstrings claim the upstream reply-conditional order
  ("falls through on NRC 31"), and 60C1 is the UNVERIFIED vacuum
  path — sending it to both DMEs on a known-regulated car after
  a non-31 refusal is not the cited sequence.
- Fix (host): thread the parsed NRC through
  `flap_reply_class`/`handback_reply` into `flap_handback_next`;
  variant 3 advances only on NRC 31; unknown-variant positive
  60FD → 611E is terminal. Keep the Phase 13 M1 per-bank
  pending accumulation on top.

## M2. Flap hand-back reply phase is not tracked; 60C1 actions unlabelled UNVERIFIED outside variant 4

- `ExhaustFlap.handback_reply` has no primary/second phase flag
  (the probe path does). Probes: a `0x13` reply fed **before**
  the `0x12` reply is consumed as the second-bank result,
  pops the identifier, and leaves `pending_handback=[0x12]`
  with a non-empty queue whose next identifier no longer matches
  the outstanding primary; a duplicated `0x12` reply re-emits
  the `0x13` send. A late/duplicated reply can thus confirm or
  skip identifiers that were never sent to that bank — the same
  class Phase 13 M4 fixed for xDrive.
- Labelling: vacuum 60C1 is UNVERIFIED on this S63, but
  `unverified=True` is set only when `variant == 4`. Probe:
  unknown-variant hand-back chain and the probe
  `FLAP_NEXT_RELEASE_60C1` step both emit 60C1 actions with
  `unverified=False` (canonical `flap_actions(0, 0, …)` and
  adapter `_next_handback_primary`/second-bank alike).
- Fix (host): phase flag per identifier (primary awaiting →
  second awaiting → advance), duplicate/out-of-phase replies
  dropped; mark every 60C1 action `unverified=True` regardless
  of variant.

## M3. Service-history restore treats an unknown current file as empty

- `HistoryChange._fail(file_blob)` (`workers.py:2305`): if the
  file state is unknown (`None`/non-bytes — e.g. the file worker
  could not read it back after a failed step), the restore
  rewrite is built with `current_blob=None`, which
  `_rewrite_steps` treats as empty, so **no erase step is
  emitted** and the old records are re-added on top of whatever
  is actually in the file. Probe: write onto a 1-record history,
  step reply `None`, `file_blob=None` → emits a hand-back add of
  the old record with no preceding erase (duplicate history if
  the file was intact). With an empty old history the same path
  crashes: `TypeError: cannot convert 'NoneType' object to
  bytes` in `_finish`.
- Fix (host): unknown/non-bytes `file_blob` on failure is
  `needs-restore` (copy named, marker retained), never a
  rewrite; or erase-first whenever current content is not
  proven empty. Regression both probes.

## M4. Strobe gate-loss hand-back depends on which session happens to be open

- `_step_gate` hands back on gate loss, but several entry points
  check the BDC session **before** the gate: `timed_function`
  (`f90logic.py:1489`), `brake` (1547), `hold_output` (1579)
  and `_flm_emit` (1268, FLM session) return a plain refusal
  with no hand-back actions. Probe: strobe running, FLM left
  high on, BDC session never opened, gate now moving →
  `brake()`/`timed_function()`/`hold_output()` all refuse with
  `[]`, state stays `running`, FLM stays on until the 5 s step
  timeout tick. `front_indicator`/`rear_indicator` check the
  gate first and hand back correctly — the inconsistency is the
  finding.
- Fix (host): run `_step_gate` before session checks in every
  actuation entry point (session refusal only after the gate
  passes), matching front/rear indicator order.

## M5. Accent factory restore disarms probation before the restore is acked

- `AccentTools.restore_factory` (`writeops.py:1613`) calls
  `guard.restore()` at emit time. Probe: accent applied,
  probation armed → `restore_factory()` → `guard.armed=False`
  while `_pending="factory"` and the accent is still the
  applied one; `ack(False)` leaves pending factory, applied
  accent, and **no probation** — the 3-failed-boots auto-revert
  is gone while the unproven accent may still be on the car.
  Upstream `accent_tool.c` ends probation after a successful
  restore (`end_probation` on the restore path), not on intent.
  Placeholder tier, so no wire risk today; the sequence shape
  is what a file worker would inherit.
- Fix (host): disarm in `ack(True)` for the factory pending
  state (or re-arm on `ack(False)`); emit-time note must not
  claim probation ended.

## M6. Canonical clear: bounded re-read exhaustion strands the extended session

- `workers.ClearFlow.reply` state 6: after 5 failed re-reads it
  lands in state 8 with **no actions** and `extended` still 1 —
  no `10 01` session restore is emitted (probe: session-escalated
  clear, info erase ok, 5× re-read failure → state 8,
  `extended=1`, `[]`). Upstream `clear_dme` restores the default
  session after the re-read attempt regardless of its result.
  Recovery exists (`retry_reread()` then a terminal re-read
  emits the restore), but a caller that abandons at
  `UNRESOLVED` leaves the DME in extended session until its own
  timeout, and nothing in the return value says so.
- Fix (host): emit the hand-back `10 01` alongside the
  state-8 transition (re-read recovery remains available in
  default session), or return the restore as a pending
  hand-back action the runner must send. Adapter
  `pending_actions` must carry it either way.

# Low

## L1. Tune/xDrive reply phase: second-bank/read-back accepted out of phase

- `TuneSlot.write_reply(0x13, …)` is accepted before the `0x12`
  reply (and repeatedly): probe on a placeholder-pending change
  records `_bank_write[0x13]="positive"` for a send that never
  happened. Confirmation still requires per-bank `readback()`,
  so nothing is claimed, but `_bank_write` evidence is polluted
  and a later primary-positive still releases the 0x13 send.
- `XDrive.readback()` during the write phase (before
  `write_reply`) judges and clears pending: probe RWD write
  pending → `readback(62 DB E1 00)` → "confirmed RWD", pending
  cleared. A read-back showing the target is real evidence the
  write landed, but it bypasses the write-reply accounting
  (NRC21 retry state, refusal reporting) the phase flag was
  added to protect.
- Fix (host): phase flags both (tune: 0x13 reply only after
  release; xDrive: readback only in read-back phase, or
  explicitly document/test the early-readback confirmation).

## L2. `ServiceReset.evidence_saved` crashes before `begin`

- Probe: `ServiceReset().evidence_saved(b"x", gate, now)` with a
  good gate raises `TypeError` formatting `seq.item=None`
  (`writeops.py:926`) instead of a structured refusal. Every
  other adapter entry point fails closed with a reason.
- Fix (host): state/item guard before formatting the confirm
  target.

## L3. Strobe `retry_handback` crashes on a pending virtual/bulk output

- `handback_result(0xFE, False, now)` records 0xFE pending
  (any byte accepted); `retry_handback` then raises
  `ValueError` from `strobe_handback_action` instead of
  reporting. Same for virtual 0x0D/0x0E. These outputs can only
  become pending via a worker report, never via a hold, but a
  hand-back retry must not crash the STOP path.
- Fix (host): validate output in `handback_result` (refuse
  virtual/bulk) and/or skip-and-log in `retry_handback`.

## L4. `strobe_step(pwm=0)` is not a dark step when the timed bit is set

- Probe: `strobe_step(mask=0x80, pwm=0, ticks=100, …)` emits
  timed high-beam ON for 100 ticks (`2E D5 42 00 05 0064`,
  `handback=False`). Held/FLM bits correctly hand back at
  pwm=0 (Phase 13 M2), but the docstring's "pwm=0 is a dark
  step" is false for the timed bit, whose on/off is governed by
  `ticks` alone. A pattern author using pwm as the step level
  lights the high beam on a "dark" step.
- Fix (host): pwm=0 forces timed ticks=1 (end), or reword to
  state timed bits ignore pwm. Native mirror likewise.

## L5. Stale tier/version prose in writeops

- `writeops.py:11` still names "canonical upstream-payload
  bundles (9.3.9-rc1 slim/full)" and `feature_manifest()`
  reports `"phase": 12` (`writeops.py:230`); canonical is
  9.3.10-rc1 / Phase 13. The manifest is staged into bundles, so
  the shipped writeops manifest understates its own phase.
  Per-feature tiers themselves are honest (Phase 13 M7 holds).
- Fix (host): update both; consider deriving phase/version from
  the same constant the bundle builder pins.

---

# Verified good (probed, no finding)

- **Registry exact-36**: `registry.py` == `docs/f90-ecu-registry
  .json` (address/SGBD/group/quick, probe) == `workers.REGISTRY`
  order/addresses/groups; 36 unique, quick-17, KAFAS `0x5D`
  KAFASG11, `0x50` absent everywhere except correction notes,
  twin DMEs separate `DME8FF_R/L`, FLM01_L/R `0x43/0x44`.
  HealthOwlFS `units.prefs` exact seed asks exactly the 36
  (primary 11 of upstream 12, 0x07 excluded, both DMEs + KAFAS
  included); a seeded-fitted unit that goes silent stays fitted
  (no learned-skip of registry ECUs); tile-name mismatches
  (0x13 "DME 2", 0x08 "LCW") are documented, not hidden.
- **FLM01 map bytes**: element frames exactly DRL CH1+10, high
  CH5+7, cornering CH6, side CH4 (probe, both canonical and
  native `FLM_EL_CH` table); low CH2+3+9 and none CH8+11+12
  refused on and forced 0 in composed/whole-side frames
  (`[100,0,0,100,100,100,100,0,0,100,0,0]`); indicator element
  refused with mirror-route message; front indicator = mirror
  held `0x10/0x11` only, virtual `0x0D/0x0E` and timed
  `0x06/0x07` unrepresentable; dipped never on (held/timed/FLM).
  Pacing 250 ms/side, identical-frame coalesce, timeout stop +
  1 s×backoff cooldown, hand-back unpaced/ungated.
- **Twin-DME**: headline = lower bank, one silent/stale bank =
  unknown with the silent bank named, gauge delta (not abs),
  alert off by default with UNVERIFIED thresholds labelled,
  4205/586F sentinel/range rejection with signedness caveat,
  clear per bank separately, flap/tune `0x13` only after `0x12`
  answers, CBS oil/NOx twin-mirroring and tune twin-send
  labelled UNVERIFIED, no invented DID scalings (4201 ambient
  unproven, other channels raw+unverified).
- **Fault clear (canonical + happy-path adapter)**: DME-only,
  snapshot reply-parsed only, confirm names exact codes,
  Park/speed0/ignition/engine-off, NRC21 retry-once after
  350 ms, session escalation/restore, info erase only after
  positive erase, no-answer never retransmitted, verified only
  on full sequence + zero-DTC reply-parsed re-read — matching
  upstream `clear_dme` (collector.c) sequence and citations.
  (Re-entrancy doors are H1; session-restore exhaustion is M6.)
- **Strobe/exhaust/xDrive/service/accent sequences vs upstream**:
  timed allowlist + hazards 160-tick cap + brake pair-only +
  door-handle unverified label; canonical/adapter STOP 23-action
  superset, all `handback=True`, ungated through `run_sequence`;
  flap variant probe judged on `0x12`, force bytes exact vs
  collector.c table (v1 `03 03E8/2328`, v2 `03 1999FF/E666FF`,
  v3 `03 0333/1CCD`, vacuum `03 FF00/01FEFF`), OwlDrive/BM3
  `03 14 FE` bytes not used; xDrive capability-first, DBE1
  bytes, bounded NRC21 (6 sends) / read-back polls, restore
  supersedes, exact 0/1 capability stricter than upstream
  nonzero=AWD; CBS F150-bound CBS-6-only, all-three-module
  evidence, poll fallback, named confirm, reset once, relist
  recovery; history copy/marker/lease/rewrite/file-verify,
  mine-only delete, no standalone erase/add; accent
  backup+probation before write, restart gated both directions,
  placeholder type-separation. Service standalone plans refuse.
  (Deviations: M1/M2 flap chain, M3 history unknown-file, M5
  accent disarm order.)
- **Hand-back/interlocks (runner)**: `run_sequence` gate is
  exactly-True, conditional/placeholder refused structured,
  `handback_actions` always runs incl. gate loss/NBT-AAD
  contention with contention named; collector never defaults the
  gate, lease/foreground bound, raising probes fail closed.
  (Mixed-list hand-backs are H2.)
- **NBT-AAD detect-only**: no code path installs/updates/
  removes/renumbers/manages NBT-AAD/NBTApps, no second AA path,
  no HUD/cluster sender, HSFZ-only, MOST refused; one
  NBT-AAD-active = busy rule across collector and ScanPlan.
- **Tiers**: candidate 11/11, car-proven 0/11, native 0/15,
  273 absent, 274 reserved, bundles unsigned, FLM map tier
  separated from MStrobe/renumbered-set proof, placeholder-only
  features labelled per-feature — consistently stated in
  current docs and `FEATURES`. (Stale phase/version strings are
  L5.)

# Host-fixable vs car/SDP/the maintainer-gated

Host-fixable now: H1, H2, M1–M6, L1–L5 (all above; M1/M2 flap
chain shape is host, flap variant validity on this S63 is car).

Car/SDP/the maintainer-gated, unchanged: on-HU execution of the renumbered
set (0/11), HealthOwlFS load on W20204I, MStrobe gates compiled
in, DA2E/speed/ignition/engine witness capture, FLM pacing
values + prior-level restoration + per-output linearity, flap
S63 variant + per-bank replies, DSC_G11 DBE1 mechanism, CBS twin
mirroring, DID scaling capture (4205/586F/4201), tune vendor
identification + twin-send validity, accent/launch file workers,
native History/CBS C ports + HSFZ/RHMI/DescFiles/worker mains
(0/15), SDP route, 273 + signing key, parked-session approval.

# Recommended fix order

1. H1 clear state guards + H2 collector mixed-list hand-backs
   (both strand hand-back/sequence evidence; regressions first).
2. M1 flap NRC threading + M2 flap phase/labelling; M6 clear
   session restore on exhaustion.
3. M3 history unknown-file, M4 strobe gate-before-session,
   M5 accent disarm-on-ack.
4. L1–L5 phase guards, crash guards, pwm=0 timed semantics,
   stale prose.
