# MDeck Phase 20 Team 1 — improvement (logic/writeops/native parity)

2026-12-14, PC only. Canonical unchanged **9.3.17-rc1**
(slim conditional/not clean, full personal-only, both
UNSIGNED): no bundle rebuilt, no version bump, no
`framework/installer-exe/`, bundles/dist, README/CHANGELOG/
delivery-summary or design/ change (coordinator
integration owns those). No car, no push, no authors, no
key. Candidate 11/11, car-proven **0/11**, MDeck-native
QNX **0/15**, overall 60–70% — unchanged. NBT-AAD foreign
via NBTApps, detection-only.

Inputs: Phase 19 FINAL residuals
(`docs/phase19-integration.md`). Every named residual is
installer-exe scope, signing ceremony/counter, a the maintainer
decision (incl. D19-10 abandon exit, deliberately not
taken), slim conditionality, or car/native evidence
(HealthOwlFS load, DA2E/speed/ignition witnesses, flap
variant, DSC_G11 write status-only, CBS/tune twin
mirroring, SDP/native payload) — none host-logic. So this
team adversarially probed the logic/writeops/native-parity
surface for malformed-input escapes and fail-open
witnesses, as Phase 19 Team 1 did. Four defect clusters
found and fixed, all host-fixable, all with regressions.

## Defects fixed

- **Forged-identity confirms opened write adapters.**
  Named confirms were direct `confirm != "flap:open"`
  comparisons: a foreign object with `__eq__` returning
  True passed flap, launch-arm, accent and strobe-start
  confirms (xDrive/tune were only shielded by their
  earlier capability/vendor refusals), and
  `workers.confirm_named` accepted a `str` subclass
  overriding `__eq__`. `confirm_named` now requires exact
  `str` for both confirm and target, and every adapter
  confirm goes through it: flap, xDrive, tune, launch,
  accent apply/restore-restart-append/restart, strobe
  start. Real named confirms unchanged.
- **Forged-identity witnesses/identities bypassed
  interlocks or crashed structured refusals.**
  - Flap: `owner`/`mode` accepted `__eq__==True` objects
    (mode claimed "auto" hand-back), and an evil
    `other_owner` claimed to be the current holder,
    bypassing the one-flap-owner interlock. Exact `str`
    throughout; a non-`None` other owner that is not
    exactly this owner refuses.
  - xDrive target `0.0` passed the `(0, 1)` membership
    test; tune `identify` with an evil vendor passed
    membership then raised `KeyError` at
    `SLOT_BOUNDS[vendor]`; accent name `EvilStr("factory")`
    hid the reserved restore sentinel behind an overridden
    `lower()`. All exact-type now, structured refusals.
  - Scan: evil `transport` claimed HSFZ; malformed
    `nbt_aad_active` verdicts (`0`/`[]`/`None`) started a
    scan over a possibly-active foreign gateway user —
    only exact `False` clears now (collector doctrine,
    detection-only either way); an evil `record` status
    was stored and counted as every status at once in
    `summary()`; evil `generation`/address types dropped.
  - VehicleGate: a `str`-subclass `park_source` overriding
    `strip`/`upper`, and spellings like `DA2E-x`/`DA2E\0`,
    hid DA2E provenance from the bound-calibration check.
    Exact `str` only, and any source mentioning DA2E
    (alphanumeric-normalised) requires
    `da2e_calibrated is True`.
  - Clear/fault: `EvilStr.upper()` forged the snapshot
    code match in `ClearFlow.confirm` and the stored code
    in `fault_details`; `parse_dtc_reply` accepted
    `mask=True`. Exact `str` codes, exact `int`
    address/status/mask throughout these paths.
- **`lamp_allowed` was truthiness-based (Python + C).**
  A truthy non-flag `d542` (`"x"`/`2`) selected the timed
  branch and allowed held dipped outputs 0x01/0x02 on;
  non-byte codes and non-flag `on` were judged by
  truthiness. Now domain-strict in `workers.lamp_allowed`
  and mirrored in C `mw_lamp_allowed`: exact off
  (`0`/`False`) is always allowed (ending dipped is
  hand-back, D-M6), switching on requires flag
  `d542`/`on` and a byte code, everything else refuses.
  Valid table unchanged. Six new parity vectors
  (`lamp 2 1 1`, `-1 1 1`, `0 256 1`, `0 1 2`, `0 1 -1`,
  `1 256 0`): workers vectors 1411 -> **1417 total /
  1052 -> 1058 unique**, lamp kind 20 -> 26; count pins
  updated in the three pinning tests.
- **Gate clock domain was witness-dependent.**
  `gate_witness` passed `now`/`max_age_s` straight to the
  witness: a permissive/foreign witness opened flap (and
  by the same path xDrive/tune/launch/accent/service/
  clear) on `now=nan/inf/"1000"/10**30/True`, and a huge
  `max_age_s` made any stale witness "fresh". One clock
  contract at the witness boundary (StrobeGate RCD19-05
  domain): `now` finite in 0..1e12 s, `max_age_s` finite
  in 0..60 s (callers use 2 s; host bound), refused
  structured before the witness is asked. Adapters are
  not wedged by a bad clock — a real gate works
  immediately after.

Investigated, deliberately not changed: ack truthiness in
launch/accent/flap (only exact `True` claims, pending
retained — already doctrine), `handback_result` vacuous
True with nothing pending, sim-only fixture shapes,
`ScanReport.render()` on forged rows (presentation, no
send path; Phase 19 residual stands).

## Tests (exact, this run)

- New `framework/tests/test_phase20_team1.py`: **16/16 OK**
  (confirm_named exactness, evil confirms across
  flap/launch/accent/strobe/restart + restore-append,
  real confirms still work, flap owner/mode/other-owner,
  xDrive target, tune vendor, accent reserved name, scan
  transport/NBT/status/generation, DA2E provenance hiding,
  clear/fault code forgery, lamp malformed + valid table,
  gate clock/max-age domains + no wedge).
- Scoped suite (phase20 + phase19 team1/fix3/fix2cycle +
  f90logic + phase9 workers + phase10 logic-fix +
  phase12 improvement + phase13 FLM01 native + scan/lease
  + phase3 lease/scan): **263 ran, OK**.
  `writeops.simulate_all()` still 50 checks OK.
- Native: `make -C native test` OK; vectors logic 2,843
  lines, workers **1,417 lines** (Python/C lamp parity
  via the shared vectors).
- Full `framework/ci.sh`: **1052 tests, exit 0, CI OK**
  (1030 canonical baseline re-measured before changes +
  16 this team + 6 concurrent teams' additions);
  invariants OK, gcc/ASan+UBSan stage passed.
  Bundle suite not re-run (no bundle/builder/installer
  change).

Host-logic bytes changed (workers/f90logic/writeops +
native C), so at integration the host RC manifest moves
and **19.0.1-rc1 must not be reused**; `feature_manifest()`
phase still reads 19 in code (version bumps are
integration-owned per scope). Shipped 9.3.17-rc1 bundle
bytes are unchanged because host logic is not staged as
MDeck native code.

## Files changed

- `framework/mdeck/workers.py` (`confirm_named` exact
  str, `lamp_allowed` domain), `framework/mdeck/f90logic.py`
  (gate clock domain, DA2E provenance, ScanPlan exactness,
  fault/clear exact types, strobe confirm),
  `framework/mdeck/writeops.py` (all named confirms via
  `confirm_named`, flap owner/mode/other-owner, xDrive
  target, tune vendor, accent name),
  `framework/native/src/mdeck_workers.c`
  (`mw_lamp_allowed` parity),
  `framework/native/tests/vectors_workers.txt` (+6 lamp).
- `framework/tests/test_phase20_team1.py` (new, 16 tests);
  vector-count pins 1411/1052 -> 1417/1058 and lamp kind
  20 -> 26 in `test_phase9_workers.py`,
  `test_phase12_improvement.py`,
  `test_phase13_flm01_native.py`.
- This doc. No installer-exe, bundle/dist, README/
  CHANGELOG/delivery-summary, design, signing or version
  change.

## Residuals

- Integration: host RC bump (never reuse 19.0.1-rc1),
  manifest phase, combined test recount with concurrent
  teams.
- Unchanged Phase 19 FINAL residuals: installer-exe
  rebuild against 9.3.17 + A18A-01/02/03 + RB19-03 (do
  not hand the exe to anyone), signing ceremony/counter
  C02/C03, D19-10 abandon exit (the maintainer design call, not
  taken), parked install session, tune vendor, AirPlay
  GPL, extras/launcher, RoadJet name, hero likeness, QNX
  SDP route, export push, slim conditionality floor,
  HealthOwlFS W20204I load, DSC_G11 status-only, 273
  absent. Car-proven 0/11, native 0/15, 60–70%.
