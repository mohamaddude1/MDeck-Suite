# MDeck Suite Phase 11 Audit D — F90 logic / write-ops / native workers

Independent, read-only, PC-only audit. No source was edited by this
auditor; adversarial probes lived in `/tmp`
(`/tmp/phase11_probe.py`, `/tmp/phase11_native_probe.c`).

Car baseline: 2019 BMW F90 M5 pre-LCI, G30/S15A, HU_NBT2 iDrive 6,
`NBTevo_W20204I`, 1440x540, twin DME `0x12` (`DME8FF_R`) / `0x13`
(`DME8FF_L`), BDC_G11 `0x40`, FLM01 `0x43`/`0x44`, KAFASG11 `0x5D`
(not `0x50`), exact-36 ECU registry, quick scan 17.

Snapshot note: Phase 11 improvement edits landed during this audit
(CBS refusal routing, `framework/mdeck/capture.py`, payload-config
presentation/risk routes, rehearsal DA2E collision check, new
`test_phase11_improvement`). Key findings below were re-probed after
those edits (2026-12-14 ~12:03 UTC) and still reproduce unless stated
fixed. If the tree moves again, re-probe before quoting line numbers.

## Verdict

- **Car-proven as the renumbered set: 0/11.** Nothing here touches a
  car, and nothing found justifies raising that tier.
- Installable candidate 11/11 and MDeck-native QNX payload 0/15 in
  the README/delivery summary remain the honest tiers.
- Host/mock logic is **not** yet safe to describe as fully canonical:
  4 High, 9 Medium, 4 Low findings below. The worst are a
  wrong-ECU service-history write plan, an unbounded native xDrive
  read-back loop that breaks Python/native parity, fault-clear
  completion that can claim success without proving the cited
  sequence, and an adapter timed-function path that still accepts
  arbitrary/invented BDC channels.
- Claims that should be qualified until fixed: “audit-D
  gates/hand-backs fixed”, “exact Python mirror”, “canonical byte
  sequences”, “full cited sequence”, “hand-back always”.

## Tests run by this auditor

Earlier relevant suite (personally run):

- `test_phase10_fix2_logic`, `test_phase10_logic_fix`,
  `test_phase9_workers`, `test_f90logic`, `test_invariants`,
  `test_phase9_framework`, `test_phase10_improvement`,
  `test_phase5_native`, `test_phase6_native`
- Result: **163 tests, OK**, 23.635 s.

After concurrent Phase 11 edits, re-ran:

- `test_phase11_improvement`, `test_phase10_fix2_logic`,
  `test_phase9_workers`
- Result: **57 tests, OK**, 4.990 s.

Passing tests do not close the findings: several are outside vector
coverage, and parity vectors sometimes lock in a shared wrong value.

Parity vectors: `framework/native/tests/vectors_workers.txt` has
935 non-comment vector lines. Parity proves the mirrors agree on
those vectors; it does not prove either mirror matches upstream.

---

# High

## H1. Service-history writes target the wrong ECU and reject most valid records

Evidence:

- `framework/mdeck/workers.py` `history_plan` (~869-891): docstring
  says “Service-history writes at KOMBI”; add emits
  `Action(ECU_KOMBI, 31 01 A0 81 + record)`, erase emits
  `Action(ECU_KOMBI, 31 01 A0 80)`. KOMBI is `0x60`.
- Native mirror `mw_history_plan` in
  `framework/native/src/mdeck_workers.c` (~673 onward) has the same
  wrong target.
- Upstream CalgonDD says the opposite:
  `repos/Custom-ID6-Apps/source/native/src/mservice_worker.c:11`
  requests go to ECU `0x63` over HSFZ;
  `repos/Custom-ID6-Apps/source/native/src/sh_request.h:13`
  `SH_ECU = 0x63`.
- Record bounds also diverge. MDeck accepts arbitrary records of
  length 1-28 and rejects 29+. Upstream stored record is a 19-byte
  head plus 8 bytes/item, 1-13 items: minimum valid stored record
  27 bytes, maximum 123 bytes (`sh_request.h:14-19`:
  `SH_MAX_ITEMS=13`, `SH_RECORD_HEAD=19`, `SH_MAX_REQUEST=127`
  including the 4-byte routine header).
- Probe: length 1 accepted to `0x60`; 27 accepted to `0x60`; 28
  accepted to `0x60`; 29 refused; 123 refused; erase emitted to
  `0x60`. Native probe confirmed the same ECU/length behaviour.
- Parity vectors lock in the wrong behaviour rather than catching
  it; history vectors do not establish upstream ECU correctness.

Impact: the canonical service-history sequence would send routine
writes to KOMBI instead of the head unit, accept malformed records,
and refuse most valid multi-item records. This directly contradicts
“canonical byte sequences” and Phase 9 service-history claims.
Fix target and bounds from `sh_request.h`, add upstream-cited
vectors for 27/53/123-byte records and erase at `0x63`, and refuse
records that are not a valid head+items shape.

## H2. Native xDrive read-back polling is unbounded and diverges from Python

Evidence:

- Python `workers.XDrive.reply` (`framework/mdeck/workers.py`
  ~984 onward): `MAX_POLLS = 8`; unknown read-back increments
  `polls`; the eighth unknown returns `UNRESOLVED`, state 4, no
  further action.
- Native `mw_xdrive_reply`
  (`framework/native/src/mdeck_workers.c` ~784 onward): the
  read-back `-1` branch (~811) always re-emits `22 DBE1` with
  250 ms delay, never increments `x->polls`, and never reaches the
  bounded unresolved outcome.
- Native ASan/UBSan probe: after write acknowledgement, 12
  consecutive unknown read-backs all returned OK, state 3,
  `polls=0`, one read action, delay 250 ms. Python returned
  unresolved on poll 8 and invalid thereafter.
- Vector coverage explains why tests pass: `xd_reply` vectors
  include only one unknown read-back in the relevant sequence
  (~lines 859-860), not eight or more.

Impact: “exact Python mirror/parity” is false for this state
machine. A QNX porter using the native code could poll DSC
indefinitely, hold a diagnostic lease/session, and never report
unconfirmed. Add 8+ unknown-read-back vectors and mirror the bound.

## H3. Fault-clear completion/reply parsing can claim success without proving the cited sequence or empty fault memory

Evidence:

- Canonical `ClearFlow.reply`: erase other-NRC/no-answer goes to
  re-read; extended-session failure goes to re-read; info-erase
  reply is ignored and always proceeds to re-read; in re-read
  state, code 0 moves to done state 7. Code 0 is documented as
  “positive re-read”, not explicitly “positive re-read with zero
  DTCs”.
- Probes: erase reply code 3 -> re-read, then re-read code 0 ->
  done. Session-class NRC -> `10 03`; session failure code 4 ->
  re-read; then code 0 -> done, even though the session erase
  never happened.
- Upstream CalgonDD `clear_dme` returns `result && ok`, where `ok`
  is the positive erase outcome; MDeck canonical completion does
  not retain erase/info/session success as separate completion
  conditions.
- Adapter `f90logic.ClearFlow.record_reread` does check the
  remaining DTC list for verified/still-present, which mitigates
  the final label if used correctly. But the canonical workers
  contract remains ambiguous/fail-open for a porter mapping any
  positive `59 02` reply to code 0.
- Adapter reply parsing is weaker: `framework/mdeck/f90logic.py`
  `_reply_code` (~738) treats any reply that is not a well-formed
  3-byte `7F` negative as positive code 0. Probes showed `b""`,
  `59 02 0C` during the erase step, truncated `7F`, and `00` were
  all “accepted” and advanced to info erase.
- Adapter `record_reread` (~787, esp. ~811 onward): if the runner
  records a re-read without feeding step replies, it fabricates
  positive replies through canonical states 1-5
  (`while self._seq.state in (1,2,3,4,5): self._seq.reply(0)`).
  Probe: confirm clear, feed no erase/session/info replies, call
  `record_reread(..., [], ...)` -> state `verified`, canonical
  state 7. An empty re-read is evidence faults are absent at that
  moment, but sequence state falsely implies steps were
  acknowledged and can discard pending session/info actions.

Impact: false “cleared/verified” or false sequence provenance if
transport/runner integration is imperfect. Completion semantics
must separately represent erase outcome, info outcome, session
restore, and zero-DTC re-read; reply parsing must validate SID/DID
echo and length per step.

## H4. `f90logic.timed_function` still allows arbitrary/invented BDC timed channels

Evidence:

- `framework/mdeck/f90logic.py` `StrobeGate.timed_function`
  (~1057) refuses only `0x06`, `0x07`, `0x08`, `0x1D`, `0x1E`, and
  dipped `0x03` when switching on. Any other byte is accepted if
  session/gate checks pass.
- Probe with parked gate and BDC session accepted timed functions
  `0x00`, `0x02`, `0x04`, `0x09`, `0x10`, `0x11`, `0x15`, `0xFF`.
- `docs/f90-profile.md` section 5.2 gives the known/proven-relevant
  set and warns about namespace traps: timed `0x10`/`0x11` are
  parking light L/R and can chime, not mirror indicators. Known
  functions include `0x01`, `0x03`, `0x04`, `0x05`, `0x09`, `0x0A`,
  `0x0C`, `0x0D`, `0x0E`, `0x0F`, `0x12`, `0x13`, `0x14`, `0x19`,
  with some unverified.
- The workers/native mask path is safer because only the high-beam
  timed bit is representable.

Impact: the adapter reopens the generic invented-channel problem
Phase 10 closed for held outputs. A porter/UI using
`timed_function` can send unmapped BDC functions not in the F90
profile. Replace the denylist with the profile allowlist, keeping
ticks=1 hand-back available for every function that was ever
started (and ideally for the full allowlist after restart).

---

# Medium

## M1. Twin-boost `weaker_ecu` is inverted when one bank is silent/stale

- Python `framework/mdeck/workers.py` ~162-177; native
  `framework/native/src/mdeck_workers.c` ~79-89.
- Probe: right fresh, left stale -> status 1, weaker ECU `0x12`
  (right, the fresh bank). Left fresh, right stale -> status 1,
  weaker ECU `0x13` (left, the fresh bank). Native probe confirmed.
- Headline/delta correctly become unknown, so banks are not merged.
  But the diagnostic label points at the answering bank instead of
  the silent bank. Parity vectors preserve the shared mistake.

## M2. DA2E and other gate witnesses remain caller-asserted; calibration is single-sample and incomplete

Known Phase 10 partial, still present, partly improved by new
`capture.py` (see Verified good):

- Nothing in-tree captures/produces DA2E calibration from the maintainer's
  car, speed witness, ignition witness, or engine-running witness.
  Every write gate ultimately accepts caller-supplied
  Park/speed/age/ignition/engine values.
- `witness_read_plan` and the new capture plans exist, but no
  audited acquisition/parser/state machine binds live replies to
  gate values in the write path. The scan allowlist cannot read
  DA2E/5542/speed; the witness path must stay separate.
- Upstream speed witness exists as OBD `01 0D` in
  CalgonDD/OwlDrive/iDriveDeck gate code; capture.py now plans it,
  but MDeck write gates have not adopted it as their speed source.
- DA2E calibration accepts one sample per P/R/N/D, with no
  repeated-sample stability requirement, EGS variant/index check,
  or DA27 fallback for the iDriveDeck variant that reports
  identical DA2E in P/N/D. Capture.py adds the engine on/off
  dimension and fails closed when engine state is unknown and Park
  bytes differ by state — good — but the engine witness itself is
  still caller-asserted.
- `da2e_park` type/range handling is loose: probe accepted
  calibrated `"yes"` as truthy; Park bytes outside byte range can
  return “not Park” rather than unknown.

Fail-closed uncalibrated behaviour is good, but interlock strength
end-to-end remains unproven. This is car evidence plus host
integration work, not merely a parked capture.

## M3. Pending write state can be overwritten or cleared on unknown outcome, allowing another send

Probes:

- Exhaust flap adapter: `writeops.ExhaustFlap.set_mode` accepted
  “open”, then accepted “closed” before any ack/probe reply,
  overwriting pending mode/stage.
- xDrive adapter: accepted RWD write, then accepted another
  `set_mode(1)` before read-back because cached mode still equalled
  target; it emitted read-back and overwrote target/tries/polls.
  `writeops.XDrive.readback(reply, target)` trusts the
  caller-supplied `target` instead of stored `_target`. Probe:
  after target had been overwritten to AWD,
  `readback(62 DB E1 00, 0)` returned “confirmed RWD”.
- Tune slot: `readback(None)` clears pending state and reports
  unconfirmed; immediately afterward another `set_slot` was
  accepted and emitted twin-DME bytes, despite the previous map
  change possibly having been delivered.
- Accent/launch: `ack(False)` clears pending state even though the
  file/settings write may have been delivered; no unresolved state
  remains.
- Contrast CBS/clear, which retain unresolved state on
  malformed/unknown re-read.

Impact: violates the stated “possibly-delivered write is never
retransmitted blindly” design in adapter state machines.

## M4. Adapter strobe STOP is tracked-only, unlike canonical stop-all

- Workers/native `strobe_stop_all()` always emits 11 hand-back
  actions.
- `f90logic.StrobeGate.stop` (~1162) emits only tracked timed
  functions, held outputs, FLM sides, and sessions. Probe: fresh
  `StrobeGate().stop(...)` returned `[]`.
- After worker restart, state loss, direct output emission, or
  incomplete tracking, adapter STOP may emit nothing.
- Direct OFF paths can be untracked: `_handback_one(...,
  track=True)` only adds to `awaiting_handback` if the output was
  already in `held`, so `zero_held` can be true before hand-back
  acknowledgement for a direct OFF.
- FLM keepalive/session-loss handling from `docs/f90-profile.md`
  section 5.1 is not modelled: `3E 80` keepalive every ~1.5 s,
  session-loss NRC `0x7E`/`0x7F` -> reopen `10 03`, retry once;
  routine refresh/timeout unverified.

Impact: “STOP always hands back” is true for the canonical workers
plan, not for the adapter state machine after restart/tracking
loss.

## M5. CBS before-state/version are not bound to item, owner, range, or actual read in the adapter

Known partial plus probe evidence; capture.py improves the
evidence side (F150-derived version, claimed-version override
refused, twin probe reported never assumed):

- `workers.cbs_before_plan` exists, but nothing in the reset path
  parses/enforces a `22 10 01` reply before reset. CBS version 5/6
  remains caller-asserted in `writeops.ServiceReset.request`.
  Phase 11 fixed refusal routing: `cbs_refusal_plan(item,
  cluster_version)` now reads `22 10 02` at cluster `0x60` only
  when cluster version is exactly int 6, matching CalgonDD
  `mservice_worker.c do_cbs_reset` / `cbs.h`. That part is closed.
- Adapter accepts any dict with integer `avail/count/value`; it
  does not bind before-state to item ID, owner ECU, CBS version,
  plausible ranges, or freshness. Probe: before
  `{"avail":-999,"count":-5,"value":-1}` accepted; verify
  `{"avail":999,"count":0,"value":0}` returned “reset confirmed”
  because count rose.
- `cbs_reset_took` itself matches upstream, but the adapter input
  contract is weaker than the upstream item tuple.
- Twin-DME CBS mirroring on `0x13` remains unverified; reset routes
  to `0x12` only, correctly labelled.

## M6. Type/domain strictness is inconsistent; some invalid inputs bypass gates or crash/UB

Probes:

- `workers.gate_ok(True, False, False)` returns True;
  `workers.gate_ok(1.0, 0.0, 0.0)` returns True. Confirm is
  strict, but Park/speed/age are not type-strict in the Python
  mirror.
- `workers.scan_plan(True)` returns the quick-scan list because
  `True == 1`; `workers.scan_plan(3, address=True)` returns
  `[True]`.
- `workers.strobe_sessions(True, ...)` opens the BDC session.
- ClearFlow accepts boolean snapshot/confirm counts when fault
  count is 1.
- xDrive: `XDrive().start(True, 1, ...)` treated target as 1 and,
  because capability equalled target, emitted read-back without
  confirm/gate. `XDrive().start(0, True, ...)` treated capability
  as 1 and emitted the RWD write.
- Launch: Python `Launch(mode=99).update(...)` raises
  `IndexError`. Native `mw_launch_init` (`mdeck_workers.c` ~138)
  does not validate mode; `mw_launch_update` indexes
  `LAUNCH_MODES[t->mode]` (~157-159), so invalid mode is
  out-of-bounds/UB in C. `set_mode` validates, constructor/init
  does not.
- Warm-up: `Warmup(need=0).update(0,0)` returns ready=1 while
  cold; native same.

Impact: the Python/native parity domain is narrower than the
public APIs suggest; invalid state can crash, invoke UB, or bypass
intended confirm/gate sequencing. Medium because normal typed
callers may not hit these, but native UB and gate bypass deserve
explicit treatment.

## M7. Exhaust-flap second-bank semantics differ from upstream; mode can be claimed before twin completion

- Upstream CalgonDD `flap_send`: sends to `0x12` first, sends the
  same command to `0x13` only after the first DME answers
  positively or with NRC, reports the first DME's result, and
  persists variant/ownership state files.
- MDeck plan emits both DMEs as one plan; runner sequencing is not
  encoded in the plan.
- Adapter probe logic confirms mode on the `0x12` reply while
  explicitly leaving `0x13` ack pending. `tick` can re-send the
  confirmed hold while second-bank ack is still pending.
- Hand-back pending list can contain duplicate ECU entries for
  unknown-variant multi-identifier release; `handback_result`
  removes only one occurrence per result, so pending may never
  empty after one result per ECU.
- Variant/ownership persistence across worker restart is not
  modelled in host logic.

Twin addressing itself is correct; the issue is completion/
ownership semantics and restart recovery.

## M8. ClearFlow widening API is broken and mutates state before asserting

- `f90logic.ClearFlow.__init__` (~581) accepts any registry ECU in
  `allowed_ecus`, despite canonical workers being DME-only.
- Probe with `allowed_ecus=(0x01,)`: snapshot ACSM accepted;
  `request_clear(0x01)` accepted; `confirm(...)` raised
  `AssertionError: (3, [])`. Before asserting it had already added
  `0x01` to `_clear_unresolved` and set state to
  `awaiting-reread`.

Impact: the documented future widening path is neither safely
refused at construction nor implemented; it wedges flow state. The
default DME-only path is safe, so this is not a default clear-all
hole.

## M9. New capture/presentation helpers: synthetic sheets validate COMPLETE; screen verdict misstates upstream default

Phase 11 additions are directionally good (see Verified good), but:

- `capture.validate_da2e_capture` / `validate_cbs_capture` require
  `synthetic` to be a bool but never use its value. Synthetic
  fixtures therefore return `label="COMPLETE"`, `ok=True`, with
  calibrations/offerable items indistinguishable in the verdict
  from a real parked capture. Tests assert this. A caller that
  forgets to check the input flag can treat an upstream-shape
  fixture as the maintainer's-car evidence. Verdict should carry
  `synthetic` through, or label `COMPLETE-SYNTHETIC` /
  `evidence=False`.
- `payload_config.screen_txt_verdict`: missing/unreadable
  `screen.txt` returns False, but upstream `fs_session.h` defaults
  to 1440x540 when the file is absent and only honours
  1280x480 / 1920x720 overrides; any other content also leaves
  1440x540. The helper is conservative, but its docstring (“only
  exactly '1440 540' is this car; anything else is a geometry
  finding”) misstates the mirror: missing/garbage is upstream-safe
  for this panel, while a present `1920 720` is the real finding.
  Extra tokens are also ignored.
- `gateway_ip_verdict` mirrors `gw_resolve.h` first-token IPv4
  behaviour adequately; note upstream truncates the token at 15
  chars (`%15s`) before `inet_pton`, so overlong tokens diverge
  in edge cases only.

---

# Low

## L1. Registry/seed/documentation drift risks

- Current registry and seed are correct (see Verified good), but
  the builder seed literal `UNITS_PREFS_EXACT` in
  `framework/installable-routes/build_bundle.py` is duplicated and
  not mechanically compared with `payload_config.units_prefs_seed()`
  in bundle tests (byte-equal at audit time; bundle test mainly
  checks 36 ones). Drift risk, not current incorrectness.
- `registry.py` comment says registry JSON says KAFAS `0x50`;
  current JSON says `0x5D`, so the comment is stale.
- `docs/phase9-native-workers.md` still cites 862 vectors and
  9.2.1-rc1 in its Phase 9 record; current vectors are 935 and the
  canonical bundle is 9.3.1-rc1. Historical context, but should not
  be quoted as current truth.
- README/delivery summary claim “audit-D gates/hand-backs fixed”
  and “935 shared parity vectors”; Phase 11 findings mean that
  wording should be qualified.

## L2. Citation/contract nits

- `lamp_allowed`: MDeck allows dipped timed function OFF/end;
  upstream CalgonDD `lamp_allowed(1, code, on)` refuses the dipped
  D542 code regardless of `on`. MDeck ticks=1 end is a deliberate
  hand-back design, but the citation should not claim exact
  upstream equivalence.
- Confirm strictness differs: workers/native accept True/int 1;
  adapters often require `confirm is True` and refuse int 1.
  Fail-closed asymmetry, not a safety hole.
- Accent/tune placeholder payloads differ between layers, but both
  are ECU 0, unsendable, and refused by simulated transports; no
  wire divergence.

## L3. DID sentinel/range caveats

- `586F` raw `0xFFFF`: MDeck decodes as -1 milli-bar and marks
  verified. CalgonDD/iDriveDeck gauge code treats 65535 as an
  invalid sentinel; OwlDrive treats the value as signed s16. This
  conflict should be labelled; -1 hPa may be sentinel rather than
  real oil pressure.
- `4205` decode has no plausibility range gate in workers;
  upstream gauge ranges exist but F90 scaling remains unproven.
- `sport_channel` returns verified=1 for 4205/586F; docs correctly
  call them corroborated but F90-unproven, so UI must not present
  “verified” as car-proven.

## L4. Native/Python edge-domain divergences beyond xDrive

- Native history erase accepts negative `record_len`; Python
  record length cannot be negative.
- Native SaveDiag accepts negative `n_sizes` as no sections;
  Python section list cannot represent that.
- Native arithmetic uses C `long`; Python integers are unbounded.
  Overflow domains are not part of parity vectors.

Lower severity than H1/H2, but supports qualifying “exact parity”
to the vector domain.

---

# Verified good

Independently checked and credited:

1. **Registry exactness.** `registry.py`, `workers.REGISTRY`,
   native registry, and `docs/f90-ecu-registry.json` contain the
   same ordered 36 addresses; quick scan 17; KAFAS `0x5D`, `0x50`
   absent; twin DMEs separate. No learned-skip in MDeck scan logic;
   silence is “no-answer”, never absent/dead. Late/mismatched scan
   replies are dropped rather than attributed to the next ECU.
   Scan transport allowlist is read-only: `3E 00`,
   `19 02 {0C,FF,AF}`, ident DIDs `F187/F18C/F101/F197`;
   clear/session/security/write/routine services are unsendable
   through that path. HSFZ-only; MOST diagnostic fallback refused.

2. **Exact-36 seed.** OwlDrive candidate order in
   `payload_config.OWL_CANDIDATES` matches upstream
   `repos/dds-owldrive-mg1/src/health_units.h` 76-address
   `HU_ADDR`. Exact seed asks 36 ECUs on full scan and 11 of the
   upstream primary 12. Builder `UNITS_PREFS_EXACT` is currently
   byte-equal to `payload_config.units_prefs_seed()`. New
   `exact36_presentation()` tile names match upstream
   `HU_SHORT`/`HU_LONG` for the 36 (including honest mismatches:
   `0x13` “DME 2”/“ENGINE 2”, `0x5D` “FRONT CAMERA”, `0x08`
   “LCW”), tile cap 42, primary-asked 11, quick-17 gap named.
   `validate_dtc_text`/`build_dtc_text` enforce sorted
   `CCCCCC<TAB>text`, line/description caps, and ship no texts.

3. **Twin-bank presentation.** Headline boost is the lower bank
   only when both banks are fresh; one missing/stale bank gives
   unknown headline, not single-bank fallback (M1 label aside).
   Bank-address swaps raise/are rejected. Ambient sharing in
   `BankBalanceMonitor` is labelled by source; boost itself is not
   merged. Alert threshold ships disabled/unverified.
   `twin_bank_routes()` honestly bounds shipped-payload claims
   (boost single, bank-balance headline none, CBS oil `0x12` only).

4. **Exhaust flap bytes.** Wrong BM3/OwlDrive bytes are gone.
   Variant table matches CalgonDD collector: v1
   `2F 60 FD 03 03 E8` / `03 23 28`; v2 S63TU-family
   `03 19 99 FF` / `03 E6 66 FF`; v3 `2F 61 1E 03 03 33` /
   `03 1C CD`; v4 vacuum `2F 60 C1...`. Release probe does not
   label v1/v2. Force-v1 NRC `0x13` leads to v2; NRC `0x22`/`0x31`
   leads toward v3. Both DMEs addressed. Hand-back to auto is
   ungated and releases all identifiers when variant is unknown.
   (Completion semantics: M7. Formats 2/3 remain unproven upstream;
   S63TU variant must be probe-resolved and car-proven later.)

5. **Fault-clear scope and basic sequence.** Default clear is
   DME-only, each bank separately; non-DME ECUs including
   ACSM/DSC/EGS/KAFAS refused by canonical workers. Snapshot,
   confirm naming codes, Park/speed-0, ignition-on, engine-off
   required in the adapter/canonical contract. Sequence includes
   `14 FF FF FF`, NRC `0x21` retry once after 350 ms, NRC
   `22/31/7E/7F` extended-session escalation `10 03`, info-memory
   erase `31 01 0F 06`, mandatory re-read `19 02 0C`, session
   restore `10 01`. No-answer erase is not blindly retransmitted.
   Re-read NRC/no-answer codes no longer falsely complete in
   workers/native; only code 0 completes that state (H3 is about
   what code 0 must mean and adapter parsing). Upstream clear is
   DME `0x12` only by owner choice; MDeck extending separately to
   twin `0x13` is appropriate for F90 but still mock-tested.

6. **Strobe canonical mask path.** Workers/native mask cannot
   represent virtual outputs `0x0D`/`0x0E` or timed functions
   `0x06`/`0x07`/`0x08`; timed dipped-beam bit refused when
   switching on. Held mirror/rear outputs `0x10`/`0x11`/`0x20`/
   `0x21`, value 100 (MLights/F90-profile percent form, not generic
   upstream MStrobe FEM 0/1). FLM01 whole-side frame
   `31 01 30 00 + 12 x (32 PWM)`. `strobe_stop`/`strobe_stop_all`
   in workers/native always emit the full 11-action hand-back
   regardless of caller mask. OFF/hand-back paths are generally
   ungated. Upstream shipped `MSTROBE_GATES 0` is disclosed;
   `strobe_gate_limits()` correctly states only an SDP rebuild
   with `MSTROBE_GATES=1` + DA2E capture can block actuation, and
   MDeck logic compiles gates in with no track bypass. (Adapter
   STOP/timed allowlist: H4/M4.)

7. **Accent.** Apply requires factory-backup verification and
   probation arming before file write, matching CalgonDD
   `accent_tool.c` order. Restart gated by strict confirm plus
   Park/speed-0 for apply and factory restore. Factory restore file
   operation always emitted; restart only when gated.
   Accent/launch/tune abstract actions are placeholder/file/restart
   typed, ECU 0, `sendable=False`, refused by simulated transports.
   Probation guard matches CalgonDD `picture_guard.h`: 3 failed
   starts restore, 3 healthy 60-second starts end probation.

8. **CBS reset bytes and Phase 11 refusal routing.** Offered set,
   owners, 15-byte reset, version 5/6 month/year values, and
   reset-took rule match CalgonDD `cbs.h`. Malformed CBS re-read
   keeps reset unresolved and prevents blind retransmit.
   Twin-DME CBS mirroring for oil/NOx items labelled unverified.
   Refusal read `22 10 02` now routes to cluster `0x60`, CBS 6
   only, in workers/native/writeops. New `capture.py` CBS side:
   F150 family slice matches upstream `cbs_families[]` for
   KOMB_G11/DME8FF_R/DSC_G11 (all CBS 6), unknown index = version
   0 read-only, claimed version cannot override F150, wrong family
   for module is an error, ragged tail/duplicate items flagged,
   `0x13` twin probe reported (identical/differs/not-probed) and
   never assumed; reset stays `0x12`. (Adapter before-state
   binding: M5; synthetic verdict: M9.)

9. **DA2E fail-closed basics and capture readiness.** Uncalibrated
   DA2E returns unknown for every input; `00 00` Park calibration
   requires selector witness `0x04`; calibration rejects
   P/N/D-identical encodings. New capture plan is read-only and
   correctly ordered per cell: OBD speed `01 0D` at `0x12`, EGS
   `22 DA2E`, selector `22 5542` at both `0x12` (gate witness) and
   `0x13` (sidedness probe, never copied). Validator requires
   P/R/N/D x engine running/off, speed-0 in every cell (moving
   speed invalidates the sheet), both states calibrating for
   COMPLETE, state-dependent Park bytes failing closed when engine
   state is unknown, bank selector mismatch reported not averaged.
   Rehearsal sheet now also treats P colliding with any other
   position, or a short DA2E payload, as PARTIAL. Upstream conflict
   is real: CalgonDD `mstrobe_worker.c` requires DA2E reply
   exactly 5 bytes, `reply[3]=0`, `reply[4]=6`, then speed 0;
   OwlDrive `xdrive_g30.c` accepts `reply[4]` in {6,1}, or 0 only
   with `5542=0x04`; iDriveDeck has another variant plus DA27
   workaround. Neither upstream rule is adopted blindly — correct.
   (Live witness binding: M2.)

10. **DID scalings.** Gauge/sport path decodes only corroborated
    `4205` (raw/128 kPa) and `586F` (signed s16 hPa, equivalent to
    milli-bar); arithmetic corroborated by
    CalgonDD/iDriveDeck/OwlDrive. Other DIDs pass raw and flagged
    unverified. Rehearsal candidate decodes labelled UNVERIFIED,
    including `4201`. Alert/voltage thresholds labelled unverified
    placeholders. Neither scaling is F90-car-proven (L3 sentinel).

11. **xDrive bytes (bound aside).** DBE1 capability/write/read-back
    and NRC21 retry match OwlDrive `xdrive_g30.c` shape; F90
    DSC_G11 mechanism remains unverified and is labelled as such.
    Python read-back bound (8 polls -> unresolved) is the correct
    contract; native must mirror it (H2).

12. **HealthOwlFS load-risk logic.** `healthowl_risk_register()`
    names prewarm foreign-diagbridge adoption, framework-pair
    mismatch (built Y21432J/T21424I vs car W20204I/V20153I),
    gateway auto-discovery, screen geometry, stale pre-first-scan
    tiles, VIN/readiness info page with no hide switch, and
    exact-seed assertion risk, each with logic-side mitigation and
    car-proof residual. No config route is overclaimed as gating
    MStrobe or renaming tiles.

## Upstream citation map used

- Fault clear / flap: CalgonDD
  `repos/Custom-ID6-Apps/source/native/src/collector.c` (clear
  ~558-622, flap variants/probe ~628-742).
- Strobe: CalgonDD `mstrobe_worker.c` (`MSTROBE_GATES 0` ~84,
  `lamp_allowed` ~112-115, DA2E exact `00 06` gate ~206-214).
- xDrive/DA2E: OwlDrive `repos/dds-owldrive-mg1/src/xdrive_g30.c`;
  iDriveDeck `xdrive_control.h` DA2E variant + DA27 workaround.
- CBS/history: CalgonDD `cbs.h`, `mservice_worker.c`
  (`do_cbs_reset` ~1052, history ECU `0x63`), `sh_request.h`
  (`SH_ECU=0x63`, record bounds). History citations contradict
  MDeck (H1); CBS refusal citation now matches.
- Accent: CalgonDD `accent_tool.c`, `picture_guard.h`.
- Registry/seed/tiles/gateway/screen: OwlDrive `health_units.h`,
  `gw_resolve.h`, `fs_session.h`.

## Car-proven tier honesty

Top-level README and delivery summary are honest that the candidate
is 11/11, car-proven set is **0/11**, native QNX payload is 0/15,
write logic is built+mock-tested not car-proven, shipped MStrobe
gates are OFF, and DA2E, FLM01 map, S63 flap variant, DSC_G11
xDrive, CBS version/twin mirroring, HealthOwlFS load, and witness
capture remain unproven. Phase 11 findings do not justify changing
0/11. They do justify qualifying “audit-D gates/hand-backs fixed”,
“exact Python mirror”, “canonical byte sequences”, “full cited
sequence”, and “hand-back always” — especially because the
service-history canonical sequence is currently wrong-target and
native xDrive is not an exact mirror.

## Priority order before any QNX/car port

1. H1 history ECU/bounds + upstream vectors; H2 native xDrive poll
   bound + 8-unknown vectors. Both are small, mechanical, and
   currently contradict canonical/parity claims.
2. H3 clear completion semantics + strict per-step reply parsing;
   remove fabricated step replies in `record_reread`.
3. H4 timed-function allowlist from f90-profile 5.2; M4 adapter
   STOP = canonical stop-all regardless of tracked state.
4. M3 pending-write overwrite/unknown-outcome retention across
   flap/xDrive/tune/accent/launch; M7 flap twin-completion and
   hand-back pending dedup; M8 refuse widened ClearFlow at
   construction or implement it without pre-mutation.
5. M1 weaker-ECU label; M5 CBS before-state binding to captured
   item/owner/version; M6 type/domain strictness incl. native
   launch mode validation; M9 synthetic-verdict labelling and
   screen-verdict mirror correction.
6. M2 live witness acquisition binding (DA2E/speed/ignition/engine)
   — host integration plus parked-car capture; gates stay
   fail-closed until both exist. Car-proven remains 0/11 until the
   renumbered set is actually proven on the maintainer's car.
