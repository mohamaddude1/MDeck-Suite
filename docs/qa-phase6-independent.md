# QA Phase 6 — independent verification

2026-12-13/14. Local only: nothing on car, no push, no author/the maintainer
contact, no code fixed. Only this file created by this QA; test/checker
runs used their normal temp dirs. Reports from the three teams were
treated as claims, not evidence.

## FAILs first

1. **FAIL (doc, UI) — walkthrough header undercounts base-disabled.**
   `design/EMULATOR-WALKTHROUGH.md:10` (generator
   `design/src/gen_walkthrough.py:43`) says "1 base disabled element
   (11-strobe Start)". There are now **2**: 11 Start and
   17 Back (locked) — recomputed from `layout.FOCUS` disabled maps,
   and both have "Disabled tap:" steps (walkthrough :261, :363).
   107 focusable taps is still exact; the header sentence is wrong.
   Fix in generator, regenerate; do not hand-edit the walkthrough.
2. **FAIL (stale-if-copied, improvement audit) — audit correction
   numbers were superseded by the concurrent UI/framework teams.**
   Audit mtime 04:39 UTC predates framework QA 04:46 and UI QA 04:55.
   Its numbers were right for the pre-Phase-6 tree (see §3), but the
   coordinator must NOT copy them as current: tests **462** not 405,
   vectors **2,839** not 2,784, SCREEN-SPECS **810** lines not 809,
   BINDING-CONTRACTS **393** not 388, EMULATOR-WALKTHROUGH **523**
   not 521, rehearsal.py **1,029** lines not 934, night contrast
   **36/36** not 32/32.
3. **FAIL (incomplete, stale-claims list) — audit §3 missed current
   stale spots** (grep evidence §4): `design/DESIGN.md:385`
   "Warm / oil ready", `:475` "Use M Dark", `:519,545,574,602`
   night contrast 32/32 as current checker result;
   `design/design-summary.txt:4` contrast 32/32 (Phase-4-labelled,
   so historical — label or refresh, not silently current);
   `design/QA-UI.md:752,842` Use M Dark / contrast 32/32 final
   RESULT (audit flagged :842 only for missing state-focus).
   UI QA itself flagged DESIGN/QA-UI; improvement audit did not.
4. **Minor weakness (not a failure of the suite):** two Phase 6 fuzz
   tests assert by not crashing rather than by value
   (`test_numeric_entry_points`, partly `test_random_bytes_parsers`
   in test_phase6_framework.py), and `ClearFlowUnresolved` is defined
   after the `if __name__ == "__main__": unittest.main()` guard in
   that file, so running the file directly would miss it (discover,
   which is what ci.sh uses, includes it — counted in the 33).

Everything else below PASSes. No on-car, QNX, hero-likeness or DID
claim is verified by this QA; those remain UNVERIFIED as the teams
stated.

## 1. Framework tests — PASS

Run personally, exact:

- `framework/./ci.sh` → **exit 0**, `invariants OK`, **Ran 462 tests
  in 26.147s, OK**, `CI OK`.
- `python3 -m unittest discover -s tests` (in framework/) →
  **exit 0**, **Ran 462 tests in 25.335s, OK**.
- Per-file census (discover, recomputed): phase6_framework 33,
  phase6_installer_release 22, phase6_native 2 = **57 new**;
  405 + 57 = 462. All other files match the improvement team's
  pre-Phase-6 census (cli 3, cycle3 15, f90logic 61,
  failure_injection 11, installer 20, invariants 2, p3_input 10,
  p3_lease_scan 20, p3_staging 11, p4_e2e 7, p4_payload 5,
  p4_soak_fuzz 9, p5_bench 24, p5_cycle2 17, p5_cycle2_bench 24,
  p5_installer_release 10, p5_native 6, p5_security 14,
  qa_adversarial 35, qa_phase3 40, qa_phase4 21, qa_phase5 17,
  scan_lease_input 23).
- Bundle claim verified in both ci output and a targeted re-run:
  sha256 `bff07823210b5f98cf70f0131bea8329062f352c1ff82904ac1ec84c1c300fe5`,
  chain_root `80de101a…7789d`, size 27,187 B — matches framework QA.
  UNSIGNED hash-chain limit stands (authenticity not claimed).

Sampled 12 new tests for meaningful assertions (not tautologies;
grep found no `assertTrue(True)`-style filler; assert counts
83/59/4 across the three files):

1. `test_wait_reply_non_bytes_refused_not_crash` — None/str/int/list/
   dict wait_reply → status refused, per-value.
2. `test_pending_then_stale_then_final` — stale post-0x78 dropped,
   final DTC exactly `[("804415", 0x2F)]`.
3. `test_nrc_matrix` — 0x25→no-answer, 0x31/0x22/0x33/0x78-exhausted
   →refused.
4. `test_dead_socket_reacquire` — closed-under-holder socket: other
   holder binds, original re-acquires for real.
5. `test_heartbeat_yield_boundaries` — 139 ms no yield, 141 ms yield,
   retry_at = +165 ms exact.
6. `test_collector_shared_lease_object_is_busy` — DiagnosticsBusy and
   holder's lease still held after; then 36-result scan.
7. `test_accent_parse_huge_zeros_and_unicode` — 5,000 zeros parse to
   pending=3/armed; Arabic-Indic digit rejected (C parity).
8. `test_capture_validator_hardening` — version:true, smuggled key,
   extra record key, huge t_s, circular doc all INVALID; clean
   synthetic COMPLETE.
9. `test_ambiguous_clear_never_rearmed_by_snapshot` — ambiguous clear
   + failed re-read + new snapshot → second confirm refused,
   "unresolved" in reason.
10. `test_publish_rollback_byte_identical_foreign` — publish, foreign
    snapshot identical, rollback restores pre-tree exactly, second
    rollback "nothing-to-rollback".
11. `test_staging_manifest_strict_shape` — format:true / smuggled /
    extra app key / extra file key each fail verify; restored good
    manifest verifies clean.
12. `test_c_edge_cases_sanitizers` (native) — compiled C edge program:
    NULL guards, INT_MIN serialize contains -2147483648, INT_MAX
    healthy saturates, LLONG savediag, buffer caps; exit 0 +
    "edge-ok". Plus `test_vector_count_phase6` = 2784+55 lines.

Verdict: PASS, with the two weak-assertion notes in FAIL 4.

## 2. Design checker + changed screens — PASS except FAIL 1

- `python3 design/src/check_ui.py` → **exit 0**, final line verbatim:
  `RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims
  26/26, contrast 36/36, focus 25/25, state focus 99/99 (+6
  redirect, 20 N/A = 125), hero band PASS, day contrast 32/32,
  state dims 10/10, self-test PASS)`. Night contrast min 5.79:1
  (dim on panel-focus); the 4 added pairings are present in output
  (dim/warn on disabled-fill 6.68/10.49, muted/accent on warn-fill
  7.50/6.16). Day band day (63,82,104) night (59,78,100) PASS.
  17-installer-progress: 2 targets, 1 focusable (Cancel safely),
  disabled ['Back (locked)'].
- Spot-checked 3 screens visually (PNG read, not just checker —
  checker validates declared geometry, not words):
  - **01-launcher**: hero "36 ECUs · 34 clear · 2 faults · 2 min ago",
    Full Scan tile "2 faults · 2 min ago", Live Data "Oil 104°"
    (no "ready"). Matches layout.py:68, render3.py:34-36,
    SCREEN-SPECS/BINDING contract 1 age rule. PASS.
  - **24-onboard-accent**: primary button reads "Use accent ›" with
    focus ring on it, white outline on selected M DARK swatch.
    Matches layout.py:95,103,209, SCREEN-SPECS:703,714,
    BINDING-CONTRACTS:369, walkthrough:472,480. No "Use M Dark"
    in current render/spec/bindings. PASS.
  - **17-installer-progress**: "Back locked / while writing" drawn
    dimmed, "Cancel safely" ringed. Matches layout.py:120,220,
    SCREEN-SPECS:555,563, walkthrough:363. PASS (header count
    aside, FAIL 1).
- Hero: not judged here; HERO-JUDGEMENT.md correctly leaves
  likeness UNVERIFIED pending the maintainer. Checker hero-band PASS only
  proves paint opacity, not likeness.

## 3. Improvement audit headline corrections — PASS as history, superseded as current

Recomputed independently:

- **Vectors**: pre-Phase-6 2,784 is consistent (1,552 + 1,232;
  test_phase6_native asserts 2784+55; framework QA baseline 405
  tests). Current: **2,839 data lines** (2,845 total − 6 comment),
  kind census recomputed: allow 1039, bal 239, alloc 129, reply 120,
  gate 27, config 15, bal_reset 6, dad6 310, volt 166, volt_cfg 99,
  volt_reset 6, vinmask 283, vinscrub 99, vinmatch 29, savediag 106,
  accent_* 166 (6+11+31+16+1+53+48) = 2,839. Audit's 2,784 was
  correct pre-framework-Phase-6; README/CHANGELOG 1,552 is stale
  either way.
- **SCREEN-SPECS**: 787 (qa-triple-check, cycle 1) → 809 (audit,
  cycle 2) → **810 now** (UI Phase 6 regen; header now states night
  contrast 36/36). BINDING-CONTRACTS 388 → **393**;
  EMULATOR-WALKTHROUGH 521 → **523**, still 107 focusable taps
  (recomputed sum of FOCUS orders = 107; variant-disabled = 75,
  census 99/6/20 — all exact).
- **Manifest 10+2+1**: v1-manifest.md:138 heading, :157 "10 core,
  12 with both options, 13 with conditional". Default plan
  recomputed: 11 apps 260–270 (core + RoadJet), 271 optional,
  272 conditional, 273/274 reserved-not-installed
  (SCREEN-SPECS:515). Nuance: framework APPS/payload still allocate
  a 273 placeholder (staged 260–273 in ci invariants) — reserved
  means not in default selection / no signed design, not absent
  from allocation. Audit wording is acceptable with that nuance.
- **Connectors 260–273 + 274**: installer.APPS recomputed =
  260 MDeckGauges … 273 MDeckUpdates (14), RESERVED {274:
  phase-2 launcher}; fixtures/generated = 14 manifests. PASS.
- **36 ECUs, KAFAS 0x5D**: registry JSON parsed: ecu_count 36,
  36 entries, quick_scan_count 17 = 17 flagged, groups
  powertrain 6 / chassis 3 / body 5 / infotainment 6 /
  driver_assist 9 / comfort 7, KAFAS 0x5D corrected_from 0x50,
  0x12/0x13 present, 0x50 absent (also ci invariants). PASS.
- No audit claim found that was wrong **for the tree it audited**;
  every divergence above is a later concurrent-team change
  (mtimes in FAIL 2). Its §3 correction list must be re-based to
  462 / 2,839 / 810 / 393 / 523 / 36-36 before the coordinator
  applies it.

## 4. Cross-build stale-claims sweep — FAIL (incomplete list)

Grepped repo excluding `repos/` clones and `inputs/` binaries for
364/293/1552/1,552/787 and old labels. Current-state stale (must
fix or label historical):

- README.md:47 contrast 32/32; :51 "293 host tests, 95.6%";
  :61 "364 tests green"; :63 coverage 96.1% unlabelled (measured
  at 347); :67 "1,552 vectors". Correct current: 462 tests,
  2,839 vectors, night contrast 36/36, coverage stale-at-347.
- CHANGELOG.md:16,22,39 — Phase 5/4 entries, correct as history;
  needs Phase 5-cycle-2 + Phase 6 entries, not edits (audit §3.1
  right on this).
- docs/roadmap.md:43,45 (Phase 4 section, historical), :51-52
  Phase 5 "1,552 / 364" — historical section but no cycle-2/6
  update; Phase 6 section still says "Install read-only v1 only"
  (parked-readiness G14 already flags).
- framework/README.md:181-182 "293 tests OK, 95.6%" current-state
  wording — stale. framework/COVERAGE.md:8,14,32,40 Phase-4
  293/95.6% — needs label or re-measure.
  framework/PHASE5-FRAMEWORK.md:27 1,552; framework/native/README.md:19
  1,552 and layout omits guardrails — stale.
  framework/TEST-RESULTS.md now DOES carry Phase 6 (462, 2,839,
  bundle sha at :201-208) — audit §3.7 partially fixed by framework
  team; its earlier 293 sections are labelled history.
- docs/qa-triple-check.md:170,285,292,296,352,357-358 — cycle-1 QA
  record (293/787/1552/364); mark superseded, don't rewrite.
- docs/payload-map.md:62 "293 tests at Phase 4 close" — explicitly
  historical, PASS as written.
- **Missed by audit (FAIL 3)**: design/DESIGN.md:385,475,519,545,
  574,602; design/QA-UI.md:752,842 (final RESULT also predates
  state-focus and night 36/36); design/design-summary.txt:4
  (Phase-4 labelled).
- Old labels in current renders/specs/bindings: none. "Use M Dark"
  and "oil ready" survive only in DESIGN.md/QA-UI.md history and
  in QA-PHASE6-UI.md describing the fix. Historical render sources
  (render.py:170, render2.py:204 "Oil 104° · ready", 01-launcher.html)
  still contain them — render2 main now refuses to overwrite finals
  per UI QA; coordinator should confirm render.py/html mirrors are
  labelled historical, as mdeck.html was aligned but
  01-launcher.html:41 was not mentioned.

## 5. Adversarial bug-fix spot-checks — PASS 3/3

1. **tcp_scan_soak connects**: code read — soak.py:74-81 factory
   builds healthy 36-ECU fixture, `transport.connect()` at :80,
   asserts counts == {"ok": 36} at :93-94. Targeted test
   `test_soak_tcp_actually_connects_and_caps` re-run: ok.
2. **Retire-foreign refusal**: code read — installer.py:574-629
   `_validate_plan` requires allocation-exact adds and
   superseded-legacy-only retires, called before any move
   (apply_plan_local:639). Targeted test
   `test_crafted_plan_cannot_move_foreign` re-run: ok, tree
   snapshot unchanged.
3. **Bundle tamper rejection**: targeted tests
   `test_tamper_matrix` (byte flips at 0/mid/end all fail verify)
   and `test_reproducible_twice_byte_identical` re-run: ok, sha256
   matches claimed `bff07823…fe5`. Known limit stands: a fully
   re-chained bundle verifies — unsigned, out-of-band comparison
   required; documented, not a hidden failure.

Targeted run: 4 tests, OK, exit 0.

## Coordinator action list (from FAILs)

1. Fix gen_walkthrough header to 2 base-disabled, regenerate
   walkthrough (523→? lines), re-run checker.
2. Apply README/CHANGELOG/roadmap/framework-doc corrections at
   Phase 6 numbers (462 / 2,839 / 810 / 393 / 523 / 36-36), not
   audit numbers; label coverage 96.1% as at-347 or re-measure.
3. Refresh or historical-label DESIGN.md, QA-UI.md final RESULT,
   design-summary.txt; confirm 01-launcher.html/render.py status.
4. Optional: move ClearFlowUnresolved above the main guard; add
   value assertions to the two fuzz tests.
