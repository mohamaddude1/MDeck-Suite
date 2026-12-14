# MDeck Phase 15 Audit D — F90 logic / write-ops / native blockers / signing readiness

2026-12-14, PC only, read-only except this file. No car contact, no
push, no authors contacted, no purchases, no real signing key or
ceremony, `framework/installer-exe/` not touched or read. Canonical
audited: **9.3.11-rc1** slim/full UNSIGNED, candidate 11/11,
car-proven renumbered set **0/11**, MDeck-native QNX **0/15**,
overall **60-70%** — nothing here raises a tier. Inputs:
`docs/constraints.md`, Phase 14 integration + re-audits A+B / C+D,
Phase 13 native-blockers + signing-ceremony docs. Probes synthetic
only (`/tmp/p15d_probe*.py`, throwaway in-memory seed, canonical
slim read-only for the standalone sign-tool probe).

Counts independently re-run in a `/tmp` copy of `framework/`
(excluding `installer-exe/`; `dist/`/`installable/`/`docs/`/
`design/`/`repos/`/`inputs/` symlinked read-only, so the workspace
tree was not written): `framework/ci.sh` stages invariants OK,
native vectors **2,839** lines, workers **1,358** lines,
ASan/UBSan OK, test stage **847 tests OK**; signing suite
**26/26 OK**; porter readiness **6/6 OK**. Bundle/installer suite
164 is canonical/Phase-14-re-audit-A+B territory and was not
re-run by D; 847 + 164 = **1011** as claimed.
`writeops.simulate_all()`: ok, **48 checks**. Native audit
re-measured: checklist **4 pass / 0 gap / 5 blocked**; workers
**61/61/61** declared/defined/harness-exercised, **1,358 total /
1,026 unique** vectors, 60 kinds; logic **25 declared / 25 defined
/ 24 exercised** (+1 classified edge-only
`mdeck_voltage_config_default`), **2,839 / 2,663**, 22 kinds;
Makefile gates **15/15** needles; no qcc, no Go, no framework
pair. SDP citations **15/15**, blocker citations **22/22**,
blocked items **16** (sdp 1, framework-pair 3, toolchain 2,
build-work 5, car-capture 3, moe-decision 2), payload gaps **16**
(1 closed-by-config, 4 bounded, 6 sdp-only, 1 label-only,
3 car-capture, 1 moe-decision).

## Verdict

Phase 14 D findings H1-H2/M1-M6/L1-L5 remain fixed (re-audit C+D
46/46; this audit's probes are new doors, not re-reports).
Registry exact-36, FLM01 map bytes, twin-DME separation, flap
NRC/phase chain and canonical byte sequences remain correct
(Verified good). The new residual risk is again re-entrancy and
trust-boundary shape: two clear-flow doors can strand a sequence
or re-send an erase on stale evidence, and the runner's
hand-back partition both reorders mixed lists and trusts the
`handback_actions=` argument without the flag check its own
docstring promises. Signing mechanics are sound in-tree;
AB14-01 standalone labelling is re-proven below and remains
fail-closed Low, but the C02 counter-plan validator — the
ceremony's blocking evidence — validates allocations the signer
itself will refuse. Native blockers are unchanged and honestly
gated; the porter/Makefile readiness labels around them are
weaker than the blockers they guard.

**Severity: Critical 0 · High 2 · Medium 6 · Low 6.** All
findings host-fixable except the car/SDP/the maintainer list at the end.
AB14-01 is Low L1 below (counted once, shared with re-audit A+B).

---

# High

## H1. Clear: resolving the *other* bank's unresolved clear abandons an outstanding sequence

- `ClearFlow.resolve_unresolved_reply` (`f90logic.py:1148`)
  guards sequence-incomplete and the same-ECU awaiting states,
  but if the unresolved address differs from the outstanding
  sequence's ECU it falls through to the fresh-snapshot branch:
  discards that address from `_clear_unresolved`, overwrites
  `_addr`/`_snapshot`, sets `state="snapshot"` — while the
  canonical sequence for the other bank is still in flight.
- Probe: clear 0x12 → `abandon()` (unresolved `{0x12}`) →
  snapshot/request/confirm 0x13 (state `awaiting-reread`,
  canonical state 1, unresolved `{0x12, 0x13}`) →
  `resolve_unresolved_reply(0x12, 59 02 0C)` returns
  `(True, "resolved by fresh read…")`, adapter now
  `snapshot` on 0x12 with canonical state still 1.
  `clear_reply(0x13, 54)` is then dropped (address mismatch)
  and a fresh 0x13 snapshot raises "clear sequence outstanding
  (snapshot on 0x12)" — the 0x13 step evidence, pending step
  and any session restore are stranded exactly as Phase 14 H1
  fixed for request/snapshot, through the resolve door.
  Recovery is only `abandon()` (which now logs against 0x12).
- Fix (host): refuse `resolve_unresolved_reply` (and the
  caller-asserted twin) for **any** address while
  `_sequence_outstanding()` and the address is not the
  outstanding ECU in a resolvable state; never overwrite
  `_addr`/`_snapshot`/`state` while a canonical sequence is
  in flight. Regression: the two-bank probe above.

## H2. Clear: snapshot is not consumed — a second erase re-sends on pre-clear evidence

- After a terminal outcome the snapshot, `_addr` and
  reply-parsed flag all survive, and `request_clear`/
  `confirm` (`f90logic.py:787/841`) check only snapshot age
  (120 s), not that a clear already consumed it.
- Probe: snapshot 0x12 `[123456]` → request → confirm
  (`14 FF FF FF` emitted) → positive erase + info erase →
  reply-parsed zero re-read → `verified`, canonical state 7.
  Immediately: `request_clear(0x12)` returns True and
  `confirm(0x12, ['123456'])` emits a **second**
  `14 FF FF FF` naming codes the verified re-read just proved
  absent. Same shape after `still-present`: a second erase
  can be confirmed against the pre-clear snapshot without a
  fresh read of what actually remains.
- This breaks the stated interlocks ("fresh snapshot",
  confirm naming the snapshot codes, single-send/never
  retransmit in substance): the evidence is age-fresh but
  outcome-stale. A legitimate second clear needs a new
  reply-parsed snapshot showing faults present.
- Fix (host): consume/invalidate the snapshot on `confirm`
  (or on any terminal re-read/abandon outcome), so
  request/confirm after verified/still-present/not-verified
  refuse until `record_snapshot_reply` runs again.
  Regressions: verified-then-reconfirm and
  still-present-then-reconfirm both refuse; fresh snapshot
  with faults re-arms.

# Medium

## M1. Collector partition reorders mixed actuation/hand-back lists

- `SharedCollector.run_write` (`collector.py:96`) partitions
  `actions` into actuation + hand-back and runs **all
  actuations first**, then hand-backs (Phase 14 H2 fix shape).
  Relative order within each class is preserved; order
  *between* classes is not.
- Probe: `run_write([handback 10 01, actuation 2E 01],
  gate_check=True)` sends `2E 01` **before** `10 01` —
  the exact reverse of the caller's list. A mixed adapter
  output whose semantics are sequential (release identifier,
  then force; hand-back one output, then actuate another;
  session-default between steps) is silently resequenced,
  with replies still index-aligned so nothing looks wrong.
  Early-refusal paths are unaffected (no actuation runs);
  this is the bound success path.
- Fix (host): in the bound path run `actions` in original
  order through `run_sequence` (which already gates
  per-actuation and never gates hand-backs), partitioning
  only for early-refusal/actuation-failure extraction; or
  refuse mixed lists loudly at entry. Regression: mixed
  order preserved on success, hand-backs still 23/23 under
  contention (Phase 14 H2 probes).

## M2. `handback_actions=` runs ungated without the hand-back flag check

- `run_sequence` (`writeops.py:1744`) docstring: "only
  `handback is True` bypasses the binding". True for
  `actions`; false for the separate argument — the finally
  block sends every sendable `handback_actions` entry with
  no lease/foreground/gate and never checks
  `handback is True`.
- Probe: `run_sequence(transport, [],
  handback_actions=[Action('act', 0x40, b'\x2e\x01')])`
  (handback=False, no binding supplied) sends `2E 01` and
  returns no error. `SharedCollector.run_write` inherits it.
  The argument name is the only thing making an actuation
  byte sequence a "hand-back" — a caller/UI bug that puts a
  force/write action in the wrong list actuates ungated,
  precisely what the Phase 14 strict-flag work closed for
  the `actions` list.
- Fix (host): require `handback is True` for every
  `handback_actions` entry, refusing others structured
  (index-aligned, error named, remaining true hand-backs
  still run). Audit in-tree callers first (STOP/restore
  lists are all flagged); regression: unflagged actuation
  in `handback_actions` sends nothing.

## M3. Tune read-back confirms before any write reply — including placeholder pending

- `TuneSlot.readback` (`writeops.py:1490`) has no phase
  guard: it judges a caller-asserted `{0x12: slot,
  0x13: slot}` dict whenever `_pending` exists, regardless
  of whether the primary write was sent/answered, the
  second bank released, or the pending action was a
  placeholder.
- Probes: identify BM3 with **no evidence** (placeholder
  tier) → `set_slot(2, …)` emits the unsendable placeholder
  → `readback({0x12: 2, 0x13: 2})` returns
  `(True, "slot 2 confirmed by per-bank read-back")`,
  `current=2`, unresolved cleared — a placeholder plan
  "confirmed" a map change nothing sent. Same door on the
  sendable path: read-back before `write_reply(0x12)`
  clears `_await_second`/`_second_released` and confirms,
  bypassing the write-reply accounting Phase 14 L1 added
  for xDrive/tune second-bank.
- Caller-asserted read-back values are already the stated
  contract limit; the finding is phase/tier, not provenance:
  confirmation must not precede the sends it confirms, and
  placeholder pending must never confirm.
- Fix (host): phase flags like xDrive L1 — read-back judged
  only after primary positive + second-bank reply (or
  explicitly after a refused/unknown primary, labelled
  split/unresolved); placeholder pending read-back records
  bank state at most, never `current`/confirmed.
  Regressions: both probes.

## M4. Counter-plan validator (C02 blocking evidence) approves allocations the signer refuses

- `counter_plan.py:51` bounds counters at `2**31 - 1`; the
  signer/installer bound is `MAX_RELEASE_COUNTER =
  999999999` (`mdeck_sign.py:198`, test-pinned equal to the
  installer's). The validator's stated purpose is that "the
  ceremony cannot start on an allocation that the signer/
  installer will refuse mid-release".
- Probe: plan `start_counter=1500000000`, distinct-counters,
  floor 1, decided_by the maintainer, date `2026-99-99` validates
  `(True, [], {slim: 1500000000, full: 1500000001})` — both
  counters un-signable. Also `version: true` validates
  (`True == 1`), the date is regex-only (month 99 passes),
  and `--check` reads the plan with unbounded
  `Path.read_text()` + `json.loads`: duplicate keys silently
  last-win (probe: `decided_by` Mallory then the maintainer validates
  as the maintainer's decision), symlinks followed, no size cap —
  weaker than every other signing-path read (capped,
  no-follow, duplicate-refusing).
- Fix (host): bound `start_counter`/`floor_counter` by the
  signer's `MAX_RELEASE_COUNTER` (import or pin-equal test),
  type-strict `version`, real calendar date, and read the
  plan through the same capped/no-follow/no-duplicate JSON
  path as the envelope. Regressions: all probes. the maintainer's
  A13-A2 choice itself remains his; this is validator shape.

## M5. Porter readiness: `--host` can report READY on wrong versions/hashes; `libscreen` never validated

- `porter_readiness.host_probe` (`release/release_core/
  porter_readiness.py:144`) marks each item ready on mere
  presence: any `qcc` on PATH (SDP 8.0 evaluation included),
  any Go version, pair files present (detail admits "hash
  check still required" while `ready` flips True), any
  Pillow. `ready = all(...)` can therefore be True on a
  machine the evidence validator would refuse outright —
  the opposite of the module's "fails closed on the wrong
  toolchain" claim. `audit_native()` is more honest here
  (present-but-unverified = `gap`, never pass).
- `validate_evidence` never checks `libscreen` at all
  (key is in `EVIDENCE_KEYS`/template, absent from the
  checks): probe evidence with `libscreen` deleted, then
  with `libscreen="bundled and redistributed"`,
  `pair_source="downloaded from a forum"`,
  `python_version="banana"`, `pillow_version="banana"`,
  `date="2026-99-99"`, `version=true` all validate
  `(True, [])`. `--check` file read has the same
  unbounded/duplicate-key shape as M4.
- Fix (host): host probe reports presence as
  present-unverified (never overall READY without version/
  hash checks — run `qcc -V`, `go version`, pair sha256
  against `EXPECTED_PAIR`); validate `libscreen` (absent-or-
  HU-dump-link-input wording), version shapes, real date,
  type-strict version; capped/no-duplicate evidence read.

## M6. Makefile `qnx` target builds the stub and echoes "QNX build OK"

- With qcc + pair present, `make -C framework/native qnx`
  compiles `mdeck_logic.c` + `mdeck_workers.c` +
  `plugin_stub.c` (whose `pluginAppInfo` returns NULL, no
  framework object), links `libMDeckCodes.so`, and echoes
  `QNX build OK (still needs parked-car gate before any
  install)`. No RHMI C++ plugin, DescFiles, worker
  executable, HSFZ/lease, or any of the other 0/15 pieces
  is built; the real plugin line exists only as a comment.
  A porter following the Makefile gets a success banner and
  a stageable-looking `.so` that is the link-shape stub.
- `qnx-check` is presence-only: `qcc -V` exit 0 (any SDP
  version/licence state that prints), pair files exist (no
  W20204I hash check — that lives only in porter evidence,
  M5). Runtime soname symlinks are silently optional. The
  QNX nm gate checks undefined `mdeck_` only, not `mw_`
  (the workers prefix) and not sole-export, unlike the host
  gate. `MSTROBE_GATES = 1` is counted as a present gate by
  `native_readiness` although no C source references the
  macro (README states this honestly; the gate label
  "MStrobe gates compiled in" overstates what the needle
  proves — gates live in the logic functions either way).
- Fix (host): rename/relable the target `qnx-stub` with a
  refusal-or-stub banner ("stub link shape only, NOT a
  payload, do not stage"), or make `qnx` refuse until the
  real plugin/worker sources exist; hash-check the pair and
  parse `qcc -V` for 4.4.2 in `qnx-check`; extend nm gate
  to `mw_` + sole export. Native payload stays 0/15 until
  SDP + pair + build-work + parked proof, unchanged.

# Low

## L1. AB14-01 — standalone sign-tool verify mislabels real bundles (re-proven, logic/signing angle)

- Mechanism confirmed in code and by probe. In
  `check_signature` (`mdeck_sign.py:694`), missing
  `installer.py` beside the tool sets the promised
  `slots_note` ("installer pin/revocation NOT checked …
  pin-consistency only"), but for a real-named bundle
  `validate_real_bundle` (`:560`) then raises
  `ValueError("installer.py not found beside signing tool;
  refusing to sign a real bundle unvalidated")`, which the
  generic handler relabels
  `malformed signature envelope (ValueError)`.
- Probe: throwaway-key envelope over canonical 9.3.11-rc1
  slim verifies in-tree
  `(True, "…authenticated by trusted key …; installer
  pin/revocation slots checked (slots empty, UNSIGNED
  era)")`; the same envelope + bundle with `mdeck_sign.py`
  copied alone to `/tmp` returns
  `(False, "malformed signature envelope (ValueError)")`
  with `_installer_pin_slots() is None`. Standalone *sign*
  of a real bundle raises the clear installer-missing
  message (not mislabelled); standalone verify of a
  synthetic bundle works and labels pin-consistency only.
  So the residual is verify-of-real-bundle labelling only,
  and it is fail-closed: nothing is blessed, a valid
  envelope is refused with a wrong reason. Hence Low,
  agreeing with re-audit A+B.
- Why it matters at ceremony time: C11 verify-before-release
  on a machine where the tool was copied without the tree
  would report a good envelope as malformed, inviting a
  re-sign/counter burn or a workaround. Fix (host): surface
  the `validate_real_bundle` ValueError reason in
  `check_signature` (distinct refusal naming the missing
  installer + NOT-checked label), or skip real-bundle
  validation standalone with the pin-consistency-only label
  and a stated not-installer-validated caveat — never
  silently bless. Add the standalone-copy test the shipped
  suite lacks (it mocks `_installer_pin_slots` in-tree).

## L2. Accent named `factory` collides with the restore sentinel

- `AccentTools.apply_accent("factory", …)` is a legal name;
  `_pending` becomes `"factory"`, which `ack(True)` treats
  as the factory-restore pending state: probe shows
  `applied=None` and `guard.armed` True → **False**
  (probation disarmed) although an accent write, not a
  restore, was acked. Placeholder tier, no wire risk; the
  sequence shape is what a file worker would inherit, and
  probation is the 3-failed-boots safety net.
- Fix (host): reserve/refuse the name `factory` in
  `apply_accent`, or tag pending kind separately from name.

## L3. Truthiness/type-shape cluster (gate witness, scan, strobe, flap tick)

- `VehicleGate.parked_speed0`: `park_source="da2e"`
  (lowercase) bypasses the DA2E-calibration check that
  `"DA2E"` triggers — probe: uncalibrated DA2E Park passes
  as parked/speed-0. Provenance strings are free-form;
  normalise case or enumerate sources.
- `ScanPlan.accept_reply(0x50, 0x50)` returns True while
  running: expected address is never checked against the
  plan's addresses, so the wrong-KAFAS address is
  "attributable" if a caller asks it. `record()` correctly
  drops 0x50 as unknown; align `accept_reply`.
- `StrobeGate.front_indicator/rear_indicator/beam` treat
  `on="false"` as ON (probe: mirror held emitted);
  `handback_result/timed_end_result/flm_stop_result`
  treat `ok="false"` as success (probe: pending cleared,
  awaiting shrunk). Other adapters are type-strict
  (`ack` only `ok is True`); align.
- `ExhaustFlap.tick(gate, now, last_sent=nan)` re-sends
  immediately (nan comparison false) instead of failing
  closed on a broken clock stamp; non-numeric `last_sent`
  is only saved by the pending check ordering. Validate
  finite numeric `last_sent`/`now` like the FLM pacer.

## L4. Shape-acceptance cluster (history copy name, CBS empty relist, xDrive extra bytes)

- `HistoryChange._begin` refuses `/` in `copy_name` but
  accepts `..` and `a\..\b` (probes emit
  `history-copy:..:` / `history-copy:a\..\b:` FILE_OP
  plans). The future file worker inherits the name;
  refuse `.`/`..`/backslash/control characters now.
- CBS cluster-relist accepts a header-only list
  (`62 10 01`, zero items) as relist evidence and lands
  `done`; polling/reading empty lists are handled, relist
  emptiness is not distinguished from a real relist.
- Adapter `XDrive.capability` accepts trailing junk
  (`62 DB E1 01 FF FF` → mode 1); canonical/F150 parsing
  elsewhere is exact-length. Align to exact 4 bytes.

## L5. Signing envelope strictness/labelling edges

- `check_signature` accepts `format: true` (`True == 1`)
  as SIG_FORMAT 1 (probe verifies OK). Type-strict the
  format field like `release_counter` already is.
- Caller-input errors are mislabelled as envelope errors:
  `expected_fingerprint=123` →
  `malformed signature envelope (ValueError)`,
  `expected_pub="x"` → `(TypeError)`. Same generic-handler
  shape as L1; name the actual failing input. Fail-closed
  throughout; labelling only.

## L6. Ceremony/design/native-audit labelling drift

- Ceremony D01 scans only `*.key`/`*.sig.json`/`pin.json`
  names in `framework/signing/` + `dist/`: a seed saved as
  `seed.txt`/`rehearsal` in-tree is invisible to the
  dry-run. D03 `signature_beside` uses `exists()`: a broken
  symlink envelope beside a canonical bundle reports
  unsigned. Widen D01 names / use `lexists`.
- `docs/signed-updates.md` Design section still describes
  manifest-format-3 + `bundle-manifest.sig` + counter in
  the signed manifest; the implemented/ceremony shape is
  the detached `.sig.json` envelope (format 1) binding
  bundle+manifest hashes+counter. Header is Phase-14
  current, design body is not reconciled — a 273 porter
  following the doc builds an incompatible verifier.
  Reconcile or label the design section superseded.
- `native_readiness` mechanical audit is regex/needle
  based: `_declared`/`_harness_used` count names in
  comments (probe: `// mw_fake(int);` declares), Makefile
  gates pass on comment needles, RHMI/parked checklist
  items are hard-`blocked` regardless of evidence. Counts
  are correct today (re-measured above); the audit would
  not catch a comment-only regression. Strip comments or
  label the audit textual. SDP route E cost reads
  `"$0 and worth it"` for the closed shim route — presumably
  "not worth it"; fix the label.

---

# Verified good (probed, no finding)

- **Registry/FLM01/twin-DME**: exact-36, KAFAS 0x5D (0x50
  absent from registry/payload asks), twin DMEs separate,
  FLM01 map bytes (DRL CH1+10, high CH5+7, cornering CH6,
  side CH4; low CH2+3+9 and none CH8+11+12 forced 0;
  no front-indicator channel, mirror route), 250 ms/side
  pacing, hand-back unpaced/ungated — unchanged from
  Phase 14 re-audit, spot-re-probed via ci/invariants.
- **Phase 14 D fixes hold**: clear re-entrancy guards
  (request/snapshot), collector STOP-as-actions 23/23 under
  contention, flap NRC-31-only fall-through + phase drops +
  60C1 `unverified=True` everywhere, history unknown-file
  needs-restore, strobe gate-before-session, accent
  probation disarm-on-ack, clear exhaustion session
  restore, tune/xDrive phase guards, pwm=0 dark timed —
  847-test ci green in the copy, incl. the 30 Phase 14
  FIX1 regressions.
- **Signing in-tree**: Ed25519 envelope binds bundle name +
  bundle/manifest sha256 + counter; revoked/non-pinned
  refuse, empty slots label UNSIGNED era, no-pin labels
  self-consistency only; counter-state refuses reuse;
  ceremony dry-run D01-D13 + counter-plan + FIX2 tests
  26/26. Bundles UNSIGNED, pin slots empty, no real key.
- **Native blockers honest**: 0/15, SDP route UNVERIFIED
  (cost/entitlement), citations 15/15 + 22/22 machine-
  checked, FLM01 map car-proven at map tier only,
  MStrobe gates OFF in shipped payload, HealthOwlFS
  W20204I load unproven, host vectors (1,358/1,026 +
  2,839/2,663) labelled host parity, not HU proof.
- **Constraint**: no Enavevo SSH shortcut anywhere in
  `framework/mdeck/`, `framework/native/`,
  `framework/signing/`, `framework/release/` (grep: only
  the `docs/constraints.md` prohibition); no SSH code in
  logic/native/signing at all; NBT-AAD foreign/
  detection-only, HSFZ-only, no second AA path, no
  HUD/cluster sender. CD14-01 (SSH-already-unlocked not
  yet explicit in shipped INSTALL.md/installer copy) is
  A+B/C+D territory, not re-counted here.

# Host-fixable vs car/SDP/the maintainer-gated

Host-fixable now: H1, H2, M1-M6, L1-L6 (all above; M6 is
labelling/gating of the stub target, not the SDP build).

Car/SDP/the maintainer-gated, unchanged: car-proven 0/11 (renumbered
set, HealthOwlFS W20204I load, touch beyond key row,
DA2E/speed/ignition/engine witnesses, flap S63 variant,
DSC_G11 DBE1, CBS/tune twin mirroring, DID scaling);
native QNX 0/15 (licensed SDP 6.5 + framework pair +
RHMI/DescFiles/HSFZ/worker mains/history-CBS C ports/
accent file worker/273 build); signing ceremony (the maintainer
C01 go, C02 counter allocation A13-A2, C03 seed storage —
validator shape M4 is host, the decision is the maintainer's);
tune vendor, AirPlay GPL in/out, extras/launcher, hero,
parked install session, export push, installer-exe
rebuild. Overall 60-70% unchanged; no finding here, fixed
or not, moves car/native proof.

# Recommended fix order

1. H1 resolve-door guard + H2 snapshot consumption (both
   strand/re-send clear evidence; regressions first).
2. M2 handback-flag check + M1 mixed-list order (runner
   trust boundary), M3 tune read-back phase/tier.
3. M4 counter-plan bound/read shape (before any ceremony
   evidence is written), L1 AB14-01 standalone label +
   standalone-copy test.
4. M5 porter probe/evidence shape, M6 Makefile stub
   labelling + qnx-check hashes/version.
5. L2-L6 name/type/shape/labelling clusters.
