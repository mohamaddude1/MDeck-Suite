# MDeck Suite Phase 11 — FIX Team 2: F90 logic / write-ops

2026-12-14, PC only. Nothing on the car, nothing pushed, no authors
contacted, NBT-AAD untouched. Installer/bundle builder and design
were not edited by this team (concurrent teams own them; see §6).
Basis: `docs/phase11-audit-D-logic.md` (4 High, 9 Medium) +
`docs/phase11-team1-improvement.md`. Car-proven as the renumbered
set remains **0/11**; MDeck-native QNX payload remains **0/15**.
No values were invented: every byte/bound below cites upstream
code or `docs/f90-profile.md`.

## 1. Highs fixed

### H1. Service history: ECU 0x63 + record bounds 27–123

- `workers.history_plan` / native `mw_history_plan` now target the
  head unit **0x63** (`SH_ECU`, CalgonDD `sh_request.h:13`), never
  KOMBI 0x60, for both add (`31 01 A0 81 + record`) and erase
  (`31 01 A0 80`).
- Record shape is the upstream stored record: 19-byte head +
  8 bytes/item, 1–13 items — valid lengths exactly
  27/35/…/123, count byte `record[18]` must agree with length,
  head/item fields in `sh_build_add` ranges (day/month/year,
  status 1–3, item codes non-zero, dealer printable-or-NUL).
  1–26, 28, 53, 124+ byte records are refused; erase carrying a
  record (or a negative native length) is refused.
  Note: the audit's suggested "53-byte valid record" is not a
  valid shape (19+8k never equals 53); vectors pin 27/51/123
  valid and 53 invalid instead.
- Native `MW_MAX_DATA` widened 32 → 128 so the 127-byte max
  request (`SH_MAX_REQUEST`) is representable.
- `workers.HISTORY_ECU/HISTORY_*` + `history_record_valid()`
  mirror the native validator.

### H2. Native xDrive bounded polls mirror Python

- `mw_xdrive_reply` now increments `polls`; the 8th unknown
  read-back returns `MW_UNRESOLVED`, state 4, no action — exact
  Python `MAX_POLLS=8` mirror. Invalid read-back values poll
  bounded as unknown in both mirrors.
- Vectors: 8 unknown read-backs + a 9th (invalid), and
  start-overwrite refusal while pending (both mirrors).

### H3. Fault-clear completion + strict reply parsing

- Canonical `ClearFlow` (Python + native, new fields
  `erase_ok/info_ok/session_ok/session_needed`): reply code 0 in
  re-read state now means *positive re-read with zero DTCs*;
  code 5 = faults remain; code 6 = malformed. State 7
  **verified** requires positive erase **and** positive info
  erase **and** positive extended session when one was needed
  **and** zero-DTC re-read. Anything else terminal is state 9
  **not-verified** (`UNRESOLVED` status), session restore still
  emitted. Erase-refused / session-failed / info-failed /
  faults-remain sequences can no longer claim done.
- Adapter `f90logic.ClearFlow` parses replies strictly per step:
  erase accepts exactly `54` or `54 FF FF FF`; session requires
  `50 03` echo; info requires `71 01 0F 06` echo; negatives must
  be exactly `7F <expected SID> <NRC>`; empty/truncated/
  wrong-SID/non-bytes are malformed (re-read only, never
  positive); NRC `0x78` pending advances nothing.
- `record_reread` never fabricates step replies: a re-read
  recorded with steps outstanding is `sequence-incomplete`,
  pending step retained, unresolved retained; feeding the real
  replies then recovers. Zero DTCs without sequence provenance
  is `not-verified`, never `verified`.

### H4. Timed-function allowlist (f90-profile §5.2)

- `workers.TIMED_ALLOWLIST` = {01, 03, 04, 05, 09, 0A, 0C, 0D,
  0E, 0F, 12, 13, 14, 19}; `strobe_timed_action` refuses
  anything else (and dipped 0x03 except ticks=1 end).
- Adapter `timed_function` replaces the denylist with the
  allowlist: 0x00/0x02/0x10/0x11 (parking-light chime trap)/
  0x15/0xFF etc. refused in both directions; ticks=1 end stays
  available ungated for every allowlisted function (restart
  hand-back). Named traps 06/07/08/1D/1E keep specific messages.

## 2. Mediums fixed (host-fixable)

- **M1 weaker_ecu**: silent/stale bank is named (right fresh →
  0x13, left fresh → 0x12), Python + native; parity vectors
  updated (they previously locked in the inversion).
- **M3 pending-write overwrite / unknown outcome**: flap,
  xDrive (canonical + adapter), tune, accent, launch all refuse
  a second write while one is pending; unknown outcomes
  (`readback(None)`, `ack(False)`, unknown xDrive read-back)
  retain unresolved state instead of clearing it. xDrive
  adapter judges read-back against the **stored** target; a
  caller-supplied mismatched target is refused with state
  retained. Hand-backs (flap auto, AWD restore, factory restore,
  disarm) still supersede.
- **M4 adapter STOP = stop-all**: `StrobeGate.stop()` always
  emits 23 actions regardless of tracked state — ends for all
  14 allowlisted timed functions, hand-back for 0x10/0x11/0x20/
  0x21, both FLM stops, all three session defaults (superset of
  canonical `strobe_stop_all`). Direct OFF paths now track
  awaiting confirmation (`awaiting_handback/timed/flm`), so
  `zero_held` cannot be true before confirmation. FLM
  keepalive plan (`3E 80` per open module) and session-loss
  NRC 7E/7F → re-open `10 03` retry-once modelled (profile
  §5.1; cadence/timeout remain runner/car items).
- **M5 CBS before-state binding**: `ServiceReset` requires a
  bound state (item + owner ECU + CBS version + avail 0–100 /
  count 0–31 / value 0–65535 + capture time, ≤120 s old host
  policy); `cbs_bound_state()` / `cbs_state_from_reply()` build
  it from an actual `22 10 01` reply. Unbound/stale/wrong-owner
  before or after states offer/confirm nothing and keep the
  reset unresolved. `cbs_reset_took` range-checks both tuples.
- **M6 type/domain**: `gate_ok` type-strict (bool/float
  witnesses never open a gate); `scan_plan`, `strobe_sessions`,
  xDrive start, clear counts, flap/strobe/CBS/tune/savediag/
  sport/decode inputs reject bool/float/str lookalikes;
  `da2e_park` validates byte ranges and flag domains
  (`calibrated="yes"` → unknown); `Warmup(need<1)` never ready;
  Python `Launch(mode=99)` raises `ValueError` at construction
  and native `mw_launch_init` invalid mode is a sentinel
  (update returns 0, `set_mode` recovers) — no OOB/UB.
  Adapters now pass int `1` (not `True`) as the Park witness
  into canonical workers.
- **M7 flap twin completion**: mode is confirmed only when
  every 0x13 send across probe stages is acked (FIFO counter);
  tick never re-sends while twin ack is pending; hand-back
  pending is deduped per ECU so unknown-variant release can
  complete; probe actions carry the upstream sequencing note
  (0x12 first, 0x13 after it answers); `state_dict()`/
  `from_state()` persist variant/owner across restart without
  resurrecting a pending/confirmed hold as proven.
- **M8 ClearFlow widening**: non-DME `allowed_ecus` refused at
  construction; `confirm()` runs the canonical start before
  mutating any adapter state (no wedged half-confirmed flow,
  no assert).
- **M9 synthetic capture + screen verdict**: capture validators
  (DA2E, CBS, rehearsal DID sheet) carry `synthetic` through,
  label `COMPLETE-SYNTHETIC`/`PARTIAL-SYNTHETIC`/
  `INVALID-SYNTHETIC`, and set `evidence=False` — synthetic
  calibrations/offerable items are dry-run only, refused as
  evidence. `screen_txt_verdict` now mirrors `fs_session.h`:
  missing/garbage/other content defaults to this car's
  1440x540 (upstream-safe); only present 1280x480 / 1920x720
  overrides are findings; extra tokens ignored.
  `gateway_ip_verdict` truncates the token at 15 chars (`%15s`)
  before parsing, matching upstream.

M2 (live DA2E/speed/ignition/engine witness acquisition) is not
host-fixable alone: gates stay fail-closed on caller-asserted
witnesses until the parked capture + acquisition binding exist
(§5). Its type/range sub-item (`da2e_park`) is fixed above.

## 3. Parity vectors

`framework/native/tests/vectors_workers.txt`: **946 → 1016**
non-comment vectors (+70 net: history block replaced with 17
upstream-shape vectors; xDrive bounded-poll/overwrite, clear
not-verified paths, warmup need<1, DA2E out-of-range sequences
appended). Python and native agree line-for-line on all 1016.

## 4. Tests (exact counts, this team)

- New `framework/tests/test_phase11_fix2_logic.py`: **20 tests**,
  all passing (H1–H4 + M1/M3–M9 probes from the audit).
- Relevant suites together (fix2 + phase11 improvement +
  phase10 fix2/logic-fix + phase9 workers + f90logic +
  invariants + phase9 framework + phase5 cycle2 bench +
  phase6 framework): **244 tests, OK**.
- Native: `make -C native test` gcc **and** clang — 2839 +
  1016 vector lines each; gcc ASan+UBSan (`make test-asan`)
  OK and byte-identical output. Clang ASan/UBSan cannot link
  on this box (libclang_rt.asan/ubsan runtimes absent, clang
  23.1.8 — pre-existing, documented in the Makefile); clang
  parity is unsanitized, gcc carries the sanitizers.
- `writeops.simulate_all()`: ok, **41 checks** (count unchanged;
  flap twin-ack assertion folded into the existing check).
- Pinned-wrong tests updated (not weakened): history ECU/shape,
  clear info-reply step, STOP stop-all, synthetic labels,
  screen verdict, CBS bound states, xDrive restore read-back,
  adapter-STOP superset parity.

## 5. Remaining: car / SDP / coordinator

Car (parked session, unchanged): DA2E capture + engine-state
witness, CBS F150/list capture + twin-mirroring verdict, FLM01
channel map, flap S63 variant resolution, DSC_G11 xDrive
mechanism, HealthOwlFS load on W20204I, service-history add/
erase on the HU, clear sequence on each DME, timed-function
visibility per allowlist entry (0x19 especially), CBS version
on car. SDP: MStrobe gates compiled in, MDeck-native QNX
payload (still 0/15), twin-bank gauges/headline, registry
presentation, 273 Updates, signing. Host follow-ups if wanted:
live witness acquisition binding (M2), flap variant/ownership
file persistence in the QNX worker, CBS poll-module selection
plan. the maintainer decisions unchanged: parked session, extras/launcher,
tune vendor, AirPlay, hero.

## 6. ci.sh status

`./ci.sh` exit 1 at report time: compileall, invariants, and
native workers (gcc + ASan/UBSan) all pass; unittest discover
**667 tests, 1 failure + 3 errors**, all outside this team's
scope and in concurrent teams' areas — installer/bundle
(`test_verify_catches_unlisted_and_weight_drift`,
`test_journal_first_partial_crash_rollback`,
`test_clean_install_rollback_still_works`) and design census
(`test_census_and_walkthrough_recount`, 106 != 107). This team
edited no installer/bundle/design files; coordinator to
re-run ci.sh at integration once those teams land.

Tiers, unblurred: candidate 11/11 default 260–270, car-proven
**0/11**, MDeck-native QNX **0/15**. This phase removes the
audit-D host-logic blockers to describing the sequences as
canonical; it adds no car proof and no payload change, so the
overall judgement cap basis is unchanged.
