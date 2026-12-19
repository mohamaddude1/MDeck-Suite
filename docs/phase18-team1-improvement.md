# MDeck Phase 18 Team 1 — improvement (logic/writeops + slim narrowing)

2026-12-14, PC only. Canonical unchanged **9.3.14-rc1**:
slim conditional/not clean (8,904,002 B, 120 entries,
sha256 `5d165d0998ee9b49aa5dae23fa05d6e7eb4d35f607eafb37dbae07c69a9c50e0`),
full personal-only (18,679,909 B, 215 entries, sha256
`e2e4127c2dea28b2692a636ed4cf8c5f5c05190f1b0c29debf08d1073f66ed06`),
both UNSIGNED, re-measured after this work — no bundle
rebuilt, no version bump (integration owns both),
`framework/installer-exe/` untouched (RB17-01 open there,
embedded 9.3.13 superseded, do not hand to anyone), no push,
no car, no authors. Candidate 11/11, car-proven **0/11**,
MDeck-native QNX **0/15**, overall 60–70% — unchanged.
NBT-AAD foreign via NBTApps, detection-only. FLM01 map
unchanged (no front-indicator channel, mirror repeaters).
Inputs: Phase 17 integration + re-audit fix, and the
concurrent Phase 18 audit D (`docs/phase18-audit-D-logic.md`,
D18-01..06; D18-04 CMake nm-skip and D18-05 needle header
are Team 3/framework scope — D18-05 already corrected there,
D18-04 labelled divergence, not fixed here).

## Logic/writeops residuals fixed

- **NBT-AAD activating mid-scan contended for the rest of
  the scan.** `SharedCollector.scan` checked foreign
  NBT-AAD activity only at entry; the between-ECU cancel
  checked foreground + lease heartbeat only, so NBT-AAD
  starting to use the gateway mid-scan was polled against
  until the scan finished (probed: quick scan completed
  17/17 after activation at ECU 1). Cancel now re-checks
  `_nbt_aad_active()` between ECUs (raising probe = busy,
  fail closed), report/plan labelled partial, lease
  released. Detection-only either way; NBT-AAD untouched.
- **Raising lease checks escaped and stranded hand-backs.**
  `run_write`'s own docstring promised "a raising
  gate/active/lease check fails closed structured, never
  escapes", but a raising `lease.held`/`lease.acquire()`
  (broken GatewayLease clock/port, foreign lease object)
  propagated before `refused()` could run any hand-back
  (probed: hand-back list sent nothing). Both `run_write`
  and `scan` now fail closed structured: hand-backs in
  `actions` and `handback_actions` run index-aligned with
  the lease error named; scan raises `DiagnosticsBusy`,
  nothing sent, `last_scan_plan` still names the last real
  scan. A raising `lease.release()` no longer masks scan
  evidence (report labelled partial, refusal note names the
  release failure) or write replies (error appended, lease
  state unknown stated); on an exception path the original
  error wins.
- **D18-01 (Medium) malformed action crashed the runner.**
  `run_sequence([None, <handback>])` raised `AttributeError`
  formatting `a.ecu` in the unsendable refusal, and through
  `collector.run_write` the hand-back in the same list never
  ran. Every caller-action attribute read in `run_sequence`
  and the collector partition now goes through a safe
  accessor (None / missing / raising-property actions refuse
  structured as actuation); hand-backs after a malformed
  entry run in both lists, replies index-aligned.
- **CBS/history sequences had no abandon exit.**
  `CbsSequence` reading/await-save wedged `begin()` forever
  if evidence/gate never arrived, and post-reset states had
  no terminal shape outside relist; `HistoryChange`
  await-copy/marker/lease wedged every later `begin_*`, and
  mid-rewrite abandon was undefined (ClearFlow got abandon
  in Phase 14; these did not). New `abandon()` on both
  canonical sequences + `ServiceReset.abandon()` adapter:
  pre-write states refuse cleanly with nothing sent
  (history marker-remove hand-back iff the marker may have
  been written) and unwedge begin; post-write states
  terminate honestly — CBS outcome retained
  (took/unchanged/refused) or unresolved with
  `relist_failed`, never a reset resend; history mid-rewrite
  judged like a failed step against the supplied current
  file blob (still-old = unchanged + marker-remove, known
  changed = restore rewrite, unknown = needs-restore with
  marker retained and copy named). Idle/terminal abandon is
  INVALID, no actions.
- **D18-02 flap variant bool/float + canonical status.**
  `ExhaustFlap(variant=True/1.0)` bound variant 1, then
  canonical `flap_actions` refused type-strict and
  `set_mode` indexed `acts[0]` — IndexError with
  `pending_mode` wedged (also via `from_state` JSON
  `variant: true`). Constructor is type-strict now, and
  `set_mode`/`tick` check the canonical status/non-empty
  plan before setting pending: structured refusal with
  nothing sent (set_mode) or hand-back (tick re-send),
  never an index crash or wedged pending.
- **D18-03 FLM unhashable element crashed.**
  `flm_element_action(0x43, ["drl"], 100)` raised
  `TypeError` at the dict membership test; element must be
  `str` now, refusing `ValueError` like every other bad
  element (adapter inherits it).
- **D18-06 canonical xDrive other-NRC terminated without
  read-back.** `workers.XDrive.reply(code=2)` and C
  `mw_xdrive_reply` went state 2 → 4 done with no read-back,
  while the adapter reads back every non-busy outcome.
  Aligned canonical + C to the adapter: other-NRC emits the
  `22 DBE1` read-back (state 3, 250 ms), pending retained
  until read-back judges it, restore still supersedes, no
  write retransmitted. Existing `xd_reply 2 -1` vector now
  exercises the read-back shape in Python/C parity; vector
  counts unchanged (logic 2,843/2,666, workers 1,411/1,052).
- **Launch-arm settings aliasing + re-arm claim.**
  `LaunchArm(settings)` shallow-copied the dict, so mutating
  the caller's `target_kmh` list after construction smuggled
  unvalidated targets (999) into the arm payload past the
  schema check; settings/saved are list-copied now.
  Re-arming while already armed claimed `armed` throughout
  the new pending write (ack(False) left armed + unresolved);
  re-arm now refuses until disarm (hand-back) first.

Investigated, deliberately not changed: duplicate xDrive
`restore()` re-emits the AWD hand-back and resets the NRC21
try count — each call is an explicit hand-back supersede of
an idempotent write, and refusing it would strand a caller
whose first restore action never reached the transport;
bounded-retry accounting stays per emitted restore, as with
flap/accent hand-back retries. Foreground loss during the
final scan ECU still completes that ECU (cancel is
between-ECU by design); results are complete evidence and
the lease is released on exit.

## Slim narrowing opportunities (measured, none applied)

No bundle/builder/installer change this phase; census and
conditionality are exactly as Phase 17 (slim carved 26 =
25 ELF + MStrobe pack, iDriveDeck inference 4, generated
packs 7+2, trademark residuals disclosed). Team 3 proved
the source-generated floor exact this phase
(`docs/phase18-team3-framework.md` §2); the opportunities
below are ranked by what they would actually narrow:

1. **Duplicate-store (size only, no provenance narrowing).**
   Slim stores byte-identical duplicates: `dash-screen-qnx`
   ×7 (73,766 B each, 34,656 B compressed each),
   `*_ALL_Texts.zip` ×7 identical (1,113 B / 377 B
   compressed; MTools differs), and `mlaunch-qnx` ==
   `mshift-qnx` (48,957 B / 24,216 B compressed). Storing
   each once and materialising per-folder copies at install
   would save at most **234,414 B compressed** (6×34,656 +
   6×377 + 24,216; 2.6% of the 8,904,002 B slim) before
   format overhead, and 498,231 B of installed duplicate
   bytes. It narrows nothing licence-wise: installed carved
   files would still be 26, and claiming carved 20 would be
   fake provenance. It needs a bundle-format + installer
   materialisation/rollback/hash change with HU filesystem
   semantics unproven — framework/integration scope, not a
   drive-by.
2. **MDeck-original MStrobe button/hint art (the maintainer decision).**
   The 6 carved entries (57620–57624, 57626) have no clone
   generator (Team 3 floor proof); redrawing from carved art
   stays fake provenance. Honestly-labelled MDeck-original
   art would retire the last carved pack (census carved
   26 → 25 ELF only) at the cost of a visual change to
   shipped 265 + screenshot QA + builder licence wording.
   Prepared only on the maintainer's say-so.
3. **Trademark art residuals (function/the maintainer-gated).**
   MShift wing tricolour segment 55918/55919 is functional
   shift-indication art — recolouring changes indication
   semantics, UI/the maintainer call. `BMW Orange` ×2 (MBoost.xml +
   carved `libMBoost.so`) cannot be renamed in the XML alone
   without desyncing from the carved binary. MStrobe M5
   Competition picture/badge and RoadJet menu text remain
   the maintainer decisions; folder/lib/worker names are baked into
   `.so` paths. Glyph-entry packs (MTemps/MLaunch/MBoost/
   MShift) already disclose Liberation-for-Arial per pack.
4. **`_screen.pak` regeneration (exactness, not census).**
   Screen packs (7 in slim, 1.38–12.37 MB installed each,
   already `cal` MIT clone-sourced) embed upstream picture
   runs; regenerating from the replaced/generated image
   packs could improve trademark exactness but needs per-app
   equivalence proof and changes neither census nor
   conditionality (carved-ELF floor governs). Own phase.
5. **Gated cures unchanged:** licensed QNX SDP 6.5 rebuild
   of the 25 carved + 4 inference ELF (also native 0/15),
   upstream grant/confirmation for carved/packages scope,
   connector allocation 260–270 unowned, 273 absent. Slim
   stays conditional/not clean; full stays personal-only.

## Tests (exact, this run)

- New `framework/tests/test_phase18_team1.py`: **22/22 OK**
  (NBT-AAD mid-scan + raising probe cancel, scan/run_write
  raising held/acquire/release with hand-backs sent and
  index-aligned, CBS abandon reading/await-save/post-reset/
  cluster-relist + adapter, history abandon
  await-copy/marker/lease/rewriting-unknown/rewriting-old,
  launch alias + re-arm refusal, flap variant type-strict,
  D18-01 malformed/forged actions both lists + collector,
  D18-02 canonical refusal no wedge, D18-03 unhashable
  element, D18-06 other-NRC read-back).
- Scoped: phase18-team1 + phase9-workers + phase17-fix3 +
  phase17-reaudit-fix **66 ran, OK**; earlier scoped logic
  suite (phase18/17/15/14/13/9 + f90logic + scan/lease +
  invariants) **250 ran, OK** before the D18 additions.
- `make -C framework/native test`: vectors logic **2,843**,
  workers **1,411**, nm gate OK (D18-06 C mirror included).
- Full `framework/ci.sh`: **943 tests, CI OK** at this
  team's final state (913 canonical + 22 this team + 8
  Team 3 concurrent; invariants OK, ASan/UBSan OK,
  `simulate_all()` still 50 checks). Bundle suite not
  re-run (no bundle/builder/installer change; integration
  owns the 224 recount and the combined total).
  Host-logic changes here mean the host RC manifest bytes
  move at integration (their bump, never reuse 17.0.1-rc1);
  shipped bundle bytes are unchanged because host logic is
  not staged as MDeck native code.

## Files changed

- `framework/mdeck/collector.py` (NBT mid-scan cancel,
  raising lease held/acquire/release structured),
  `framework/mdeck/workers.py` (CBS/history abandon, FLM
  element type, xDrive other-NRC read-back),
  `framework/mdeck/writeops.py` (run_sequence malformed
  actions, flap variant/status, ServiceReset.abandon,
  launch-arm copy/re-arm),
  `framework/native/src/mdeck_workers.c` (D18-06 mirror).
- `framework/tests/test_phase18_team1.py` (new), this doc.
- No bundle, version, design, README/CHANGELOG,
  installer-exe or dist change.
