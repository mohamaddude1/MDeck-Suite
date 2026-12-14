# MDeck Phase 13 Audit D — F90 logic / write-ops (independent)

2026-12-14, PC only, read-only except this file. No rebuild, push,
installer-exe work, car contact, or NBT-AAD contact. Tree audited:
Phase 12 FINAL INTEGRATION2 / 9.3.9-rc1 truth in README/CHANGELOG.
Adversarial probes: `/tmp/phase13_probe_d.py` (not in tree).

Baseline: 2019 F90 M5 pre-LCI, twin DME `0x12 DME8FF_R` /
`0x13 DME8FF_L`, BDC_G11 `0x40`, FLM01 `0x43/0x44`, KAFASG11
`0x5D` (not `0x50`), exact-36, quick-17.

## Verdict

- **Car-proven renumbered set 0/11; MDeck-native QNX 0/15;
  candidate 11/11; overall 60–70%** — all stated honestly in
  current README/delivery/roadmap/user-guide/integration. Nothing
  here raises a tier. FLM01 map is car-proven **at map tier only**.
- Registry/FLM bytes themselves are correct (below). The residual
  risk is integration/state-machine edges around hand-back, which
  is exactly where a parked session would feel it.
- **1 High, 7 Medium, 4 Low.** All host-fixable except the
  car/SDP/the maintainer list at the end. “Full write-capable” should be
  qualified until M7 is fixed (placeholder-only features exist).

Tests run by this auditor (no rebuild):
`test_phase12_fix2_f90 + test_phase12_fix3_f90 + test_f90logic +
test_phase9_workers + test_invariants` = **129 tests OK**
(`PYTHONDONTWRITEBYTECODE=1`). `writeops.simulate_all()` ok,
48 checks. Parity files counted directly: workers **1,261 total /
971 unique**, logic **2,839 / 2,663** — matches current claims.
Native C was read, not compiled (rebuild was out of scope);
integration's gcc/ASan claim was not re-verified here.

---

# High

## H1. Adapter STOP/hand-back actions carry `handback=False` — the bound runner refuses them ungated, sending nothing

- Canonical `workers.strobe_stop_all()` and native
  `mw_strobe_stop_all`: all 23 actions `handback=True` (probe).
  Adapter `StrobeGate.stop()` (`f90logic.py:1608`): **all 23
  actions `handback=False`** — timed ends, per-output hand-backs,
  FLM stops, session defaults. Same for `_handback_one`
  (`f90logic.py:1559`, so `front_indicator(off)`, `rear_indicator
  (off)`, `hold_output(0)`), `retry_handback` off-fallback, and
  clear-flow `pending_actions` incl. the `10 01` session restore
  (canonical `ClearFlow._finish` restore also unflagged).
- Probe: `run_sequence(transport, StrobeGate().stop(now))` with no
  lease/gate → error at step 0, **zero bytes sent**. Passing the
  same list as the separate `handback_actions=` argument sends
  all 23. So hand-back works only if every caller knows to
  re-route adapter output into the second argument — but the
  stated contract is the opposite: “Hand-back actions carry
  `handback=True` and are never gated” (`workers.py` header),
  “canonical and adapter actions share the ecu/payload/sendable/
  handback contract” (`writeops.run_sequence`). Gate-loss paths
  return these actions inline (`_step_gate` → `stop()`), i.e. in
  precisely the situation where lease/gate binding is gone.
- Fix (host): flag every adapter/canonical hand-back at
  construction (`stop`, `_handback_one`, retry fallback, clear
  session-restore + re-read-again), add a regression that runs
  adapter STOP through `run_sequence(actions)` ungated and
  asserts 23 sends. Timed-end/brake-end/FLM-stop adapter actions
  already flag correctly — this is inconsistency, not design.

# Medium

## M1. Exhaust-flap hand-back: unconfirmed chain clears `pending_handback`

- Probe (unknown variant, primary no-answer ×3):
  `60FD → 611E → 60C1` all no-answer ends
  `pending_handback=[]`, `unresolved=False`, `held=False`
  (`writeops.py:551` clears on chain exhaustion). The return
  string says “unconfirmed; reported, not claimed”, but state
  then permits a fresh `set_mode` as if auto were confirmed.
- Same class: `60FD` primary positive + `0x13` NRC, then `611E`
  positive on both banks → “hand-back confirmed both DMEs”,
  pending cleared — the earlier second-bank failure is
  overwritten by the later identifier's success
  (`writeops.py:571-576` judges only the last identifier).
  R7 retained a failed second bank only when it was last.
- Fix: accumulate per-bank hand-back outcome across the whole
  chain; exhaustion with any no-answer/NRC retains those banks
  pending (hand-back retry remains available, force does not).

## M2. Canonical `strobe_step(pwm=0)` switches held outputs ON at 100

- Probe: `strobe_step(mask=0xBF, pwm=0, ticks=1, …)` emits
  mirror/rear held `2F 45 01 03 <out> 100` (full on), all-zero
  FLM frames (labelled unverified, not routine stop), and timed
  high end. Held bits ignore `pwm` entirely
  (`workers.py:1278`, `strobe_held_action(HELD[bit], 100)`).
  A pattern step meaning “dark” therefore lights four outputs.
  Adapter paths don't have this bug (element/beam off = stop /
  hand-back); canonical pattern consumers do.
- Also canonical step/sessions/flap/xDrive/accent/tune plans
  accept bare `confirm=1` (`confirm_ok`), while adapters require
  named confirms (`strobe:start`, `flap:open`, …). A QNX worker
  built on canonical plans alone inherits the weaker confirm the
  adapter layer was hardened against. Either name confirms in
  canonical plans or state plainly that canonical confirm is
  caller-named-target-free.
- Fix: `pwm=0` held = hand-back/off action (or INVALID);
  held value = pwm with unverified labelling for intermediates.

## M3. Fault-clear: snapshot during `sequence-incomplete`/`reread-unknown` abandons the outstanding sequence

- `record_snapshot[_reply]` refuses only in `awaiting-reread`
  (`f90logic.py:708,725`). Probe: clear `0x12` → early re-read
  (`sequence-incomplete`, erase reply outstanding) → snapshot
  reply for `0x13` succeeds, state becomes `snapshot`,
  `_addr=0x13`. `_clear_unresolved={0x12}` correctly still
  blocks re-clearing `0x12`, but the canonical sequence object,
  pending step and any session-restore for `0x12` are silently
  dropped when the other bank is then confirmed. Twin banks are
  separate for clearing; they are not separate for losing an
  in-flight sequence's evidence/restore.
- Fix: refuse snapshot while state is `sequence-incomplete` or
  `reread-unknown` for any ECU (or keep per-ECU sequence state);
  recovery stays `resolve_unresolved_reply` / step replies.

## M4. xDrive adapter `write_reply` is re-entrant: a second call can re-send the write

- No write-vs-readback phase is tracked. Probe: RWD write →
  `write_reply(6E DB E1)` (“accepted; read-back required”) →
  `write_reply(7F 2E 21)` again → returns `busy` with a fresh
  `2E DB E1 00` retry action. A duplicated/late reply (or a
  runner retry bug) thus retransmits a possibly-delivered write,
  against the module's own “never blind resend” rule; canonical
  `workers.XDrive` state machine does not have this hole.
- Fix: phase flag; `write_reply` valid once per write attempt,
  thereafter only `readback()` / `restore()`.

## M5. Tune slot: twin send is unconditional pair, post-write read-back is singular

- With captured BM3 evidence, `set_slot` emits `[0x12, 0x13]`
  sendable actions in one list (no conditional second bank as
  flap has), and `readback(reported_slot)` takes one int — not
  per-bank reply bytes. If `0x12` accepts and `0x13` refuses /
  gate is lost between sends, state cannot represent split-bank
  slots, and a single reported slot can confirm `current` for
  both. Pre-write twin evidence is reply-bound (good, R2);
  post-write confirmation is not, which is where split-brain
  would actually be created. The twin-send itself remains a
  labelled UNVERIFIED assumption vs upstream single-DME — that
  labelling is honest and should stay.
- Fix: conditional second-bank send after `0x12` answer (flap
  pattern) and per-bank read-back replies; mismatch on either
  bank = unresolved + restore offered, never `current` claimed.

## M6. CBS sequence resets with DSC evidence absent; “all-module reads saved” overstates

- Probe: item `0x01` (owner `0x12`), KOMBI+DME F150/list valid
  CBS-6, DSC F150 = NRC → sequence reaches `await-save` with
  save blob line `29 000000 ` (no index, no raw list) and
  `evidence_saved` emits the reset. `_reads_complete` checks
  owner+cluster only. That may match upstream need, but
  FEATURES/docstrings claim “all-module reads + poll-module
  fallback” / “all replies saved” — for a non-owner DSC nothing
  was read or saved, and the blob proves it. Either require all
  three modules listed/F90 (fail closed) or reword to
  owner+cluster evidence with DSC attempted.
- Related: cluster-relist malformed → state `unresolved`, and
  `begin` refuses from `unresolved` forever (no recovery API);
  outcome (took/unchanged) is already known by then. Add a
  relist-retry or terminal-with-outcome path.

## M7. “Full write-capable” vs placeholder-only features and tier wording

- Claims: `workers.py:11` “Full write-capable feature set for
  connectors 260-269 (+272)”, `writeops.py:4` “builds the full
  write sequences”, `framework/native/README.md:53` “full
  write-capable logic for 260-269 + 272”.
- Reality, correctly implemented but not “full”: launch-arm
  (263) and accent-tools (266) emit only placeholder HU-local
  plans (`sendable=False`, no file worker); tune MHD is never
  sendable and BM3/MGF need captured evidence + unverified twin
  send; native C has no History/CBS sequence ports (standalone
  native plans fail closed — stated in native README's missing
  list, contradicting its own “full” sentence above it);
  270 RoadJet and 274 launcher have no FEATURES entry at all.
- `FEATURES` labels every non-273 entry `built+mock-tested`
  including placeholder-only 263/266; manifest policy is honest
  (0/11, 0/15, 273 absent, unsigned) but per-feature tier should
  say `placeholder plan only` where no sendable sequence exists.
  273 ABSENT tier is correct and should not change.
- Fix is wording/tier only; no code behaviour is unsafe here.

# Low

## L1. NBT-AAD-active policy differs by layer; raising probe escapes `full_scan`

- `SharedCollector.full_scan/run_write`: NBT-AAD active = busy,
  no contention (hand-back still runs — explicit fix2 decision,
  error names contention; NBT-AAD itself never touched).
  `ScanPlan.start(nbt_aad_active=True)` and bench/rehearsal:
  HSFZ scan **runs** with NBT-AAD active. Both are
  detection-only re NBT-AAD, but they cannot both be the v1
  coexistence rule; a runner wiring ScanPlan directly contends
  where collector refuses. Pick one and label the other.
- Probe: `SharedCollector(nbt_aad_active=raising).full_scan()`
  propagates `RuntimeError`; `run_write` correctly fails closed
  via `_nbt_aad_active`. Use the same helper in `full_scan`.

## L2. FLM pacing clock domain: huge `now` crashes adapter; pacer accepts backwards record/timeout

- Probe: gate/`now=1e308` → `flm_element` and `flm_timeout`
  raise `OverflowError` (`int(now*1000)`, `f90logic.py:1225,
  1331`) instead of refusing/hand-back. Real monotonic clocks
  won't do this; the rest of the codebase bounds clock domains
  (launch, gate) and this path should too.
- `FlmPacer.record` overwrites last-toggle with an earlier time
  (probe: record 10000, record 0, check 250 → allowed), and
  `timeout` at an earlier time moves cooldown backwards.
  Monotonic input is the stated contract; enforcing
  `max(last, now)` is one line in Python and C.

## L3. All-zero FLM composed frame is sendable and not hand-back

- `flm_composed_action(ecu, [0]*12)`: `handback=False`,
  `unverified=True`, `sendable=True`. Documented (“not a
  hand-back — stop is”), and adapter element-off correctly
  emits routine stop instead. But a canonical consumer sending
  the zero frame leaves the routine running at 0% with prior
  levels unrestored, and runner gate-binding treats it as
  actuation. Consider INVALID for all-zero composed/element/
  channel frames (stop is the only off), matching low/none
  refusal style. Native mirror has the same shape.

## L4. Stale FLM prose in delivery summary body

- `docs/delivery-summary.md:334` (unlabelled body section after
  the historical banners): “FLM01 channel→lamp map incomplete
  (front indicator/DRL/low-beam elements unmapped)… mapping is
  a separate later session.” Superseded by the Phase 12 banner
  in the same file (map car-proven, no indicator channel).
  Label the body historical or update it; the maintainer-facing doc.

---

# Verified good (probed, no finding)

- **Registry exact-36**: `registry.py` == `workers.REGISTRY`
  order/addresses (probe), 36 unique, quick-17, KAFAS `0x5D`
  KAFASG11, `0x50` absent, twin DMEs separate `DME8FF_R/L`,
  FLM01_L/R `0x43/0x44`. ScanPlan drops `0x50` replies.
- **FLM01 map bytes**: element frames exactly DRL CH1+10,
  high CH5+7, cornering CH6, side CH4; low CH2+3+9 and
  none CH8+11+12 refused on and forced 0 in composed/whole-side
  frames (probe `[100,0,0,100,100,100,100,0,0,100,0,0]`);
  indicator element refused with mirror-route message;
  front indicator = mirror held `0x10/0x11` only, virtual
  `0x0D/0x0E` and timed `0x06/0x07` unrepresentable; dipped
  never on (held/timed/FLM). Native `FLM_EL_CH` table and
  forced-zero channels match. Pacing 250 ms/side, identical-frame
  coalesce, timeout stop + 1 s×backoff cooldown, hand-back
  unpaced — as documented (clock edges L2 aside).
- **Twin-DME**: headline = lower bank, one silent/stale bank =
  unknown with silent bank named (`twin_boost` probe), gauge
  delta (not abs), alert off by default, 4205/586F sentinel/
  range rejection, clear per-bank separately, flap `0x13` only
  after `0x12` final answer, CBS oil/NOx twin-mirroring labelled
  unverified, tune twin-send labelled unverified.
- **Fault clear**: DME-only, snapshot reply-parsed only,
  confirm names exact codes, Park/speed0/ignition/engine-off,
  NRC21 retry-once, session escalation/restore, info erase only
  after positive erase, no-answer never retransmitted,
  verified only on full sequence + zero-DTC reply-parsed
  re-read, unresolved set blocks retransmit (M3 is about
  sequence abandonment, not retransmit).
- **Strobe/exhaust/xDrive/service/accent**: timed allowlist +
  hazards 160-tick cap + brake pair-only + door-handle
  unverified label; canonical STOP 23-action superset; flap
  variant probe judged on `0x12`, per-bank reply classes;
  xDrive capability-first, DBE1 bytes, bounded NRC21/read-back,
  restore supersedes (adapter + canonical); CBS F150-bound
  CBS-6-only version, poll fallback, named confirm, reset once;
  history copy/marker/lease/rewrite/file-verify, mine-only
  delete, no standalone erase/add; accent backup+probation
  before write, restart gated both directions, placeholder
  type-separation. Service standalone plans refuse.
- **Hand-back (canonical/runner)**: `run_sequence` gate is
  exactly-True, conditional/placeholder refused structured,
  hand-back argument always runs incl. gate loss/NBT-AAD
  contention with contention named; collector never defaults
  gate, lease/foreground bound. (Adapter flag gap is H1.)
- **NBT-AAD detect-only**: no code path installs/updates/
  removes/renumbers/manages NBT-AAD/NBTApps, no second AA path,
  no HUD/cluster sender, HSFZ-only, MOST refused; payload/
  installer classify it foreign. (Active-policy split is L1.)
- **Tiers**: candidate 11/11, car-proven 0/11, native 0/15,
  273 absent, bundles unsigned, FLM map tier separated from
  MStrobe/renumbered-set proof — consistently stated in current
  docs. (Per-feature “full/built” wording is M7.)

# Host-fixable vs car/SDP/the maintainer-gated

Host-fixable now: H1, M1–M7, L1–L4 (all above; M5 twin
confirmation shape is host, twin-send validity is car).

Car/SDP/the maintainer-gated, unchanged: on-HU execution of renumbered set
(0/11), HealthOwlFS load on W20204I, MStrobe gates compiled in,
DA2E/speed/ignition/engine witness capture, FLM pacing values +
prior-level restoration + per-output linearity, flap S63 variant
+ per-bank replies, DSC_G11 DBE1 mechanism, CBS twin mirroring,
DID scaling capture, tune vendor identification + twin-send
validity, accent/launch file workers, native History/CBS C
ports + HSFZ/RHMI/DescFiles/worker mains (0/15), SDP route,
273 + signing key, parked-session approval.

# Recommended fix order

1. H1 hand-back flags + ungated adapter-STOP regression.
2. M1 flap hand-back pending accumulation; M3 clear snapshot guard.
3. M2 strobe_step pwm=0; M4 xDrive write phase; M5 tune per-bank
   conditional send/read-back.
4. M6 CBS DSC evidence rule + relist recovery; M7 tier wording.
5. L1 NBT-AAD-active single rule + probe fail-closed; L2/L3/L4.
