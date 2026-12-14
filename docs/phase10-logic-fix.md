# MDeck Phase 10 — Logic/write-ops fix (audit D)

PC/mock only. Nothing sent to a car. Design and installer/bundle code
untouched; bundle version/pin integration is the coordinator's (the
writeops manifest text changed, so the RC bundle hash pin must move
with a version bump — never reuse rc bytes with new content).

## Canonical source (D-H1)

`framework/mdeck/workers.py` + `framework/native/src/mdeck_workers.c`
are the single source of truth for write byte sequences, gates and
hand-backs. `writeops.py`/`f90logic.py` are adapters adding host
interlocks (snapshot/confirm naming, audit, hand-back tracking) and
delegate byte construction to workers. Parity is mechanical:
workers↔native shared vectors (906 lines) plus
`tests/test_phase10_logic_fix.py` writeops↔workers byte parity and
registry.py↔workers↔docs-JSON three-way parity.

## Fixed

- **D-H1** canonical workers+native; adapters delegate; parity tests.
- **D-H2** BM3/Owl flap bytes removed. Upstream force/NRC probe:
  release 60FD (electric vs regulated/vacuum only) → force v1 →
  NRC13 force v2 S63TU `03 19 99 FF`/`03 E6 66 FF` → NRC22/31 force
  v3 611E → vacuum 60C1. Release replies never label a variant.
  Hand-back releases the resolved identifier, all three if unknown.
- **D-H3** fault clear DME-only default (0x12/0x13 separately;
  ACSM/DSC/EGS/KAFAS refused) with snapshot + confirm naming codes +
  Park/speed-0 + ignition-on + engine-off and the full cited
  sequence: NRC21 retry-once (350 ms), NRC22/31/7E/7F session
  escalation, info erase `31 01 0F 06`, session restore `10 01`,
  mandatory re-read, no-answer never retransmitted.
- **D-H4** accent restart gated (strict confirm + Park/speed-0) for
  apply and factory restore in workers+native+writeops; restore
  file-op always emitted, restart only when gated. Accent/launch
  payloads are placeholder-typed (ecu 0, `sendable=False`);
  transports refuse them.
- **D-H5** `lamp_allowed` in workers/native/f90logic: dipped held
  0x01/0x02, timed fn 0x03 and bulk 0xFE refused when switching on;
  generic held channel closed to mapped mirror/rear outputs only;
  timed low-beam 60 s path removed (ticks=1 end still allowed);
  workers strobe mask dipped bit refused on step/sessions.
- **D-M1** (partial) 00 00 Park calibration requires selector
  witness; `witness_read_plan` (22 DA2E + 22 5542) and
  `da2e_calibration` capture logic (P must be distinguishable).
  Remaining: real capture on the maintainer's car; speed/ignition/engine
  witnesses still caller-asserted (no cited DID, not invented);
  scan allowlist deliberately unchanged (ident-only).
- **D-M2** strobe sessions gated + strict confirm; StrobeGate start
  requires explicit confirm; no ungated helper, no track bypass.
- **D-M3** CBS verify retransmit hole closed (malformed re-read
  keeps unresolved); confirm_item bool rejected; before-state must
  be numeric avail/count/value; `cbs_before_plan`/`cbs_refusal_plan`
  (22 10 01/02); twin-DME CBS mirroring labelled unverified;
  history requires saved backup + exact-bytes preview.
- **D-M4** hand-back always: flap auto never blocked by owner/gate,
  unacked force hand-back emits; tune restore needs explicit
  confirm and retains target on refusal; indicator OFF always
  emitted ungated; `strobe_stop_all` full hand-back regardless of
  caller mask; xDrive restore always sends + read-back.
- **D-M5** state claimed only on ack/read-back (flap mode, tune
  current, accent applied, launch armed, xDrive mode); bounded
  NRC21 retries (6 sends) and read-back polls (8×250 ms);
  xDrive capability byte must be exactly 0/1.
- **D-M6** ClearFlow recovery: `retry_reread()` (workers/native)
  and `record_reread`/`resolve_unresolved` (f90logic) resolve
  reread-unknown by fresh read evidence; plain snapshot still does
  not re-arm a clear.
- **D-M7** tune_plan actions are PLACEHOLDER/ecu 0/unsendable
  (SimECU and run_sequence refuse); TuneSlot profile must address
  both DMEs per slot.
- **D-L1** rehearsal 586F signed s16 decode, matching workers.
- **D-L2** strict confirm everywhere (True/int 1 only); ClearFlow
  gate age unified to 2 s.
- **D-L3** registry three-way parity test (order, quick, group).

## Remaining / not host-fixable

- DA2E/speed/ignition/engine witness capture on the car (D-M1).
- Twin-DME CBS mirroring on 0x13, CBS version read on car (D-M3a/b
  evidence; plans exist, car read pending).
- FLM01 channel map, S63 flap variant on car, DSC_G11 xDrive
  mechanism: mock-tested only, parked car proof pending.
- Bundle hash pin/version bump for the changed writeops manifest,
  and an installer test failure from a concurrent installer change
  (`install()` gateway argument) — coordinator/installer team.

## Tests

- New: `framework/tests/test_phase10_logic_fix.py` — 30 tests.
- Updated: phase9 workers/framework, f90logic beam, strobe-start
  call sites, rehearsal 586F key. Native vectors 906 lines.
- `simulate_all`: 41 checks (was 30).
- CI: invariants + native (gcc/clang/ASan parity in unittest) pass;
  full suite 602 tests with 3 failures + 1 error, all in
  bundle-hash-pin/installer integration above, none in logic.
