# Phase 12 FIX2 — F90 logic (re-audit D R1–R8 + FLM01 map)

2026-12-14. PC/mock only: nothing sent to the maintainer's car, nothing
pushed, no authors contacted, NBT-AAD untouched/detection-only.
No bundle rebuilt (integration owns bundle + pin + count
references outside this scope).

Honest tiers unchanged: car-proven renumbered set **0/11**,
MDeck-native QNX payload **0/15**. One new car-proven item at
its own tier: the **FLM01 channel map** (below) — map only,
not the whole MStrobe app, not on-HU execution.

## FLM01 channel map (car-proven 2026-12-14 07:30 CST)

the maintainer remapped parked, symmetric both sides `0x43`/`0x44`,
CHn = nth `32 <PWM>` pair in the 28-byte routine frame:

| Element | Channels |
|---|---|
| DRL / ring | CH1 + CH10 |
| Low beam | CH2 + CH3 + CH9 |
| High beam | CH5 + CH7 |
| Cornering | CH6 |
| Side marker | CH4 |
| Nothing | CH8 + CH11 + CH12 |
| Front indicator | **no FLM01 channel** |

Baked into canonical `workers.FLM01_CHANNELS` /
`flm_element_action` / `flm_channel_action` /
`flm_composed_action`, native `mw_flm_element_plan` /
`mw_flm_channel_plan`, adapter `StrobeGate.flm_element` /
`flm_channel` (composed per-side channel levels), profile
§5.1/§5.3 and `docs/flm01-test-protocol.md` (result banner).

Decisions:

- Front indicator = mirror-repeater held output **only**
  (`0x10`/`0x11`); the old whole-side-FLM-plus-mirror path is
  retired, BDC `0x0D`/`0x0E` and timed `0x06`/`0x07` remain
  never sent. (A BDC blinker-function lead is MLights Debug
  territory, not claimed here.)
- Low beam is mapped but MStrobe still never switches dipped
  beam on (`lamp_allowed`, D-H5): CH2/3/9 and nothing-channels
  CH8/11/12 are forced 0 in every composed frame, including
  whole-side (now = ON elements only) and per-side beam
  (`beam(side,"low",True)` refused; high = CH5+7 only).
- PWM parameter retained (patterns may dim); the maintainer's MLights
  "headlights stay at 100%" direction is not silently imposed
  on MDeck — integration/the maintainer decision if it should be.
- **Pacing/debounce** (occasional FLM timeout toggling fast):
  canonical `workers.FlmPacer` + native `mw_flm_pacer` mirror.
  ≥250 ms between frame toggles per side (host bound, not a
  car fact); identical frame inside the interval coalesces
  (not re-sent); a different frame inside interval/cooldown
  is refused with the wait, levels unchanged, nothing queued
  blind. Timeout (`flm_timeout`/`flm_reply_result`) emits
  routine-stop hand-back, clears levels, imposes 1 s cooldown
  with ×2/×3/×4 consecutive-timeout backoff; a positive reply
  resets backoff. Hand-back/stop is never paced or gated.
  Other side unaffected.

## R1 — HistoryChange 64-entry crash: fixed

`_begin` runs `history_split(target)` and refuses `INVALID`
at begin if unreadable or >64 entries (write onto a full
64-entry history, restore merge >64), before copy/marker/
lease. `_rewrite_steps` is total (`None` on unreadable
target); `_start_rewrite` turns that into terminal
`done`/`needs-restore` with `UNRESOLVED`. No crash, no wedge;
the object stays usable after a refused begin.

## R2 — Tune evidence shape-only: fixed

Flat evidence (`marker`/`rom_row` strings, bool/int
read-backs, fabricated digest) no longer yields sendable
actions. Sendable requires a captured source-bound envelope
parsed in `TuneSlot`: BM3 marker request/reply bound to the
four marker addresses or F301 form, ROM row *derived* from
the marker layout (binary `~|~ #tag`, S58 hash, older text
`#ROM`) and matched exactly (`"X"`, `"rowA,rowB"`,
BM3-plus-zeros identify nothing); MGFlasher generation
profile selects echo/map addresses and the decoded echo must
equal map DID `0x6945` (arbitrary/`0x9696`/`0x6969` echoes
fail); twin read-backs must be parsed reply bytes from both
`0x12` and `0x13` under the same request. Slot bounds:
BM3 1..4, MGFlasher 0..4, MHD 0..255 (still never sendable);
`-1`/`999` refused. Re-identify clears stale `_previous`.

Limit, stated plainly: a trusted runner fabricating captured
replies can still lie — no host API can see the wire. The
runner contract is now captured replies, and accidental/
shape-only evidence fails closed.

## R3 — Runner Action/gate: fixed

`workers.Action.payload` aliases `.data` (and adapter
`.data` aliases `.payload`); `run_sequence` accepts canonical
and adapter actions, refuses conditional canonical steps
structured (never sent blind), requires `gate_check() is
True` (truthy does not open), and turns a raising gate into a
structured refusal with hand-back still running.
`collector.run_write` never defaults the vehicle gate:
missing/non-callable `gate_check` refuses actuation
structured. Check order: foreground/NBT-AAD and lease-held
contention are reported before the missing-gate refusal so
the busy reason is not masked; a raising NBT-AAD probe fails
closed as busy.

**Hand-back contention decision (explicit):** hand-back
always runs, including during NBT-AAD active, lease held
elsewhere, background, and gate loss. Returning held outputs
to auto outweighs contention; the actions are idempotent
releases and the error string names the contention so it is
never silent. NBT-AAD itself remains detection-only.

## R4 — Native NULL/overflow/cast: fixed

`mw_clear_start`/`mw_clear_reply` NULL-guard `c`, `plan`,
`delay_ms` before any dereference (edge probe
`framework/native/tests/test_edge_probe.c`). Launch input
domain bounded in C and Python mirror (`now_ms` 0..10^12,
`mkph` −1000..400000; out-of-domain = event 0, state
untouched — INT64_MAX rolling sample cannot overflow).
`mw_cbs_reset_took` range-checks item ids 0..0xFF before
cast (`0x100000001` no longer truncates to offered `0x01`;
parity kind `cbs_took_raw`). Plan-building functions return
`plan->status`, not hard-coded `MW_OK`, so truncation cannot
report success (latent: public plans stay <32 actions, so
this is code-inspected, not directly triggered).

## R5 — Readiness prose relabelled

`docs/qnx-host-options.md`, `framework/QNX-PORT.md`,
`docs/phase9-native-workers.md` (historical-snapshot banner),
`docs/s63-did-capture.md`, native header, and
`native_readiness.py` route-C text no longer claim
turnkey/compile-only/full-write-capable. Missing native
pieces are named everywhere readiness is claimed: HSFZ
transport + lease client, RHMI plugin, DescFiles, worker
mains, witness acquisition, history/CBS C ports (Python-
canonical), accent file worker, UI/launcher, signing/update,
install staging. 4205/586F wording corrected to the upstream
unsigned forms (586F signedness UNVERIFIED; s16 form not
identical). Regression test asserts the overstated phrases
stay absent.

## R6–R8 — Lows: fixed

- History: new entry year 2000–2100 and non-empty dealer
  required; existing year-9999/empty-dealer records remain
  readable/restorable. Erase-skip on caller claim removed
  (`current_before` must match the tracked blob; erase reply
  must parse). Marker evidence type-strict exact keys/content
  — evidence-shaped, not proof a file worker wrote it;
  provenance is the runner's.
- CBS: bare `1`/`True` confirm at `begin` refused (named
  `cbs-reset:<item:02x>` only); F150 reply exact 6 bytes
  (trailing bytes refused, Python + C); cluster-sourced
  `cbs_state_from_reply` requires the owner's F150 reply
  proving the F90 CBS-6 family.
- `release_condition` requires source-bound dict evidence
  (exact condition, source, non-empty proof bytes); a bare
  condition string releases nothing. Flap `probe_reply`
  accepts reply bytes only (int class codes fail closed, no
  second bank); hand-back chain retains unconfirmed bank(s)
  in `pending_handback` when the second bank fails.
- Timed strobe cap: generic timed/brake functions capped at
  12000 ticks (120 s host renew bound, explicitly not profile
  evidence; hazards 160 unchanged), Python + C. Strobe start
  named confirm only (`strobe:start`); legacy `True` retired.
- Unique vector counts asserted (below); twin custom
  `stale_ms` parity (`twin_stale` kind); `LaunchArm({})`
  raises; `ack()` claims only on `ok is True` (launch +
  accent); scan duplicate DTC code with differing status
  marks the ECU `refused` (exact duplicates still dedupe).

## Parity and exact counts

- Workers vectors: **1261 total / 971 unique / 57 kinds**
  (was 1189 before fix2; +33 R-lows, +39 FLM map/pacing).
- Logic vectors: **2839 total / 2663 unique / 22 kinds**
  (unchanged).
- Native declared/defined/harness-exercised: **58/58/58**
  (+7 FLM element/channel/pacer functions).
- `native_readiness` audit reports `vector_unique`;
  checklist evidence carries total + unique.

## Verification (exact)

- New regressions: `framework/tests/test_phase12_fix2_f90.py`
  — **27 tests OK** (R1–R8 probes + FLM map/pacing/timeout).
- Targeted: fix2 + fix3 + phase12 improvement + phase9
  workers — **86 tests OK**. `writeops.simulate_all()` ok,
  48 checks. compileall clean.
- Full framework discover: **750 tests, 4 failures** at first
  run; one was this team's native-count assert (58, fixed
  and re-verified). The remaining **3 are the RC bundle pin**
  (`test_phase7_rc`: bundle sha256
  `381cd7f9…` vs pinned `f2984bd9…`, reproducible across
  hashseeds) — expected, because framework sources changed
  and no bundle was rebuilt per instructions. Integration
  rebuilds the bundle and updates the pin; nothing else in
  those tests failed.
- Native: `make -C framework/native test HOST_CC=gcc` OK and
  `HOST_CC=clang` OK (logic 2839, workers 1261 lines each);
  `make test-asan` (gcc ASan+UBSan) OK, output identical.
  Edge probe OK under gcc, gcc ASan+UBSan, and clang.
  **Clang ASan/UBSan could not run**: this box has no clang
  sanitizer runtimes (`libclang_rt.asan/ubsan` missing at
  link) — clang parity is plain-build only, stated not
  claimed otherwise.
- `framework/ci.sh` not re-run end-to-end (it re-runs the
  full discover above and will hit the same RC pin until
  integration rebuilds).

## Still gated / unchanged

Car/SDP/the maintainer-gated items unchanged: on-HU execution, QNX SDP
route, tune vendor identification on the real car, DA2E Park
capture, signing key, hero artwork. FLM pacing values and
the 12000-tick cap are host bounds to verify parked, not car
facts. Integration: rebuild bundle, update RC pin and any
count references outside this scope (README/CHANGELOG).
