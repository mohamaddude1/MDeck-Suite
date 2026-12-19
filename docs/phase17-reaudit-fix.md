# Phase 17 RE-AUDIT FIX — RD17-01..04 + RA17AB-01 (2026-12-14, PC only)

Fix-after-reaudit for `docs/phase17-reaudit-CD.md`
(High 0, Medium 1, Low 2, Info 1) and
`docs/phase17-reaudit-AB.md` (Low 1 new; RB17-01 exe
Medium remains open in the separate exe scope).
Nothing on the car, nothing pushed, no authors contacted,
no purchases, no real signing key.
`framework/installer-exe/` untouched (embedded superseded
9.3.13 slim; RB17-01 conditional/not-clean notice surface
+ Go-dependency licence text still open there — do not
hand the exe to anyone). NBT-AAD is foreign via NBTApps,
detection-only. Hero artwork is personal-use/design-only
and out of bundles and export. Percentages unchanged, not
raised: candidate **11/11**, car-proven **0/11**,
MDeck-native QNX **0/15**, overall **60–70%**. Slim
conditional/not clean, full personal-only, both UNSIGNED;
273 Updates absent/reserved.

## Bundle dist: unchanged, no rebuild

Shipped bundle bytes did not change (host logic, checker
and docs are not in the shipped bundle), so no rebuild and
no version bump. Re-measured after the fix, exact match
with Phase 17 integration:

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| `framework/installable-routes/dist/mdeck-suite-9.3.14-rc1-slim.zip` (conditional default 260–270, not clean) | 8,904,002 B | 120 | `5d165d0998ee9b49aa5dae23fa05d6e7eb4d35f607eafb37dbae07c69a9c50e0` |
| `framework/installable-routes/dist/mdeck-suite-9.3.14-rc1.zip` (full, personal-only, do not redistribute) | 18,679,909 B | 215 | `e2e4127c2dea28b2692a636ed4cf8c5f5c05190f1b0c29debf08d1073f66ed06` |

All 29/29 `dist/*.zip.sha256` sidecars `sha256sum -c` OK.

## RD17-01 (Medium) — xDrive verify-then-restore bypass: FIXED

Write-sent is now tracked separately from verify-pending
in all three layers: `workers.XDrive.wrote`,
`writeops.XDrive._wrote`, C `mw_xdrive.wrote` (struct +
header comment). A verify-only pending state
(capability == target, only the `22 DBE1` status read
emitted) is no longer a hand-back: restore there — like
restore with nothing pending — is a fresh `2E DBE1` write
needing verified-write F150 identity
(`0F1860/0F2510/0F2850`). Status-only DSC_G11 `0F2100`,
unknown and no identity never emit `2E DBE1` (adapter
returns `[]` + logged refusal, canonical/C return
GATE/no plan; verify state retained for its read-back).
Pending-write restore still supersedes ungated in both
write-sent and write-read-back phases; verified-identity
verify-then-restore still emits. Related Info fixed too:
`identity_from_f150` while pending returns the stored
identity, never a newly parsed one that did not bind.
`writeops.FEATURES` xDrive handback text and
`simulate_all` updated (49 → **50 checks**, new check
"xdrive DSC_G11 verify-then-restore never writes").
Regression: `tests.test_phase17_reaudit_fix` (adapter +
canonical, DSC_G11/unknown/none × mode 0/1, verified and
pending-write controls) and 26 C/Python parity vectors
(workers **1,411 total / 1,052 unique**).

Host RC: RD17-01 changed manifest bytes, so bumped
**17.0.0-rc1 → 17.0.1-rc1** (never reuse either; 16
skipped): 37,080 B, sha256
`8a4850ece42e4a81bdef77610d0faf7588f88fcd8a15d80368c449a2283aa5ac`,
chain_root
`e47551116bcac86976f8a75f5719768de2f25656a0665fa5da60b3ff3e9dd339`,
65 entries, UNSIGNED, builder verify `[]`; pins repinned
(ci.sh, test_phase7_rc, test_phase9_framework, pipeline).

## RD17-02 (Low) — historical phase notes: FIXED

Phase 14/15/16 INTEGRATION notes restored to per-phase
shipped truth, marked historical/relabelled-since, in
`design/GALLERY.md` + `design/SCREEN-SPECS.md` (via their
generators `gen_gallery.py` / `gen_screen_specs.py`,
regenerated; gallery contact sheet byte-identical) and
the same notes in `design/DESIGN.md` +
`design/BINDING-CONTRACTS.md`: Phase 14 shipped
9.3.11-rc1 (slim 8,871,416 B, full 18,646,956 B), Phase 15
shipped 9.3.12-rc1 (8,873,902 / 18,649,825 B), Phase 16
shipped 9.3.13-rc1 (8,904,574 / 18,680,503 B); current
truth stays in the Phase 17 note. Checker exemption
narrowed from whole-line to clause-scoped (split on `;`
and `. `): a stale token in any other clause of a
mega-line now flags, with self-tests. Integration
relabels must skip phase-history clauses.

## RD17-03 (Low) — selective-scan plan state: FIXED

`SharedCollector.scan`: engine constructed (kwargs
validated: mask/timeouts/max_pending/unknown) before
lease/plan-start, `last_scan_plan` assigned only once the
lease is held, and the plan is cancelled (partial, reason
recorded) on any exception path. Background / NBT-AAD /
pre-held-lease / nested refusals and bad engine kwargs
leave the last real plan (or None) in place, lease
untouched/released, nothing sent. Success binding
`report.plan is collector.last_scan_plan` unchanged.

## RD17-04 (Info) — decision-font guard forms: FIXED

AST pass in `decision_font_issues`: parenthesised font
`(SB(14))`, keyword `font=SB(14)`, concatenated
`SB(1)+SB(4)`, bare variable font after the decision
string, and split-string decision lines (explicit `+`
and implicit concatenation, folded) all judge like the
plain form; 16px forms stay clean. Font-floor regex now
allows spaced helpers `SB( 13 )`. Self-test cases added;
checker passes on the real sources (no false positives:
coordinates before the text and `spacing=`/`anchor=` are
not fonts). Residual, honestly: a font computed through
a helper function or stored in a container is still only
caught as unverifiable when it sits beside a decision
marker in the same call; current sources/renders are
correct and viewed.

## RA17AB-01 (Low) — export exclusion: FIXED

`prepare.py` `EXCLUDED_DOCS` now names
`docs/phase17-reaudit-AB.md` and
`docs/phase17-reaudit-CD.md` (same gated-contents class,
excluded as a class like Phase 16 re-audits). Export
re-prepared locally and full-tree audited (309 files,
4,873,216 bytes excl. EXPORT.md; re-audit docs absent,
no PNGs/binaries/zips, no `framework/installer-exe/`
code, phone/Drive/home-path/private-key scans clean,
VIN-like hits only sanitized fake `WBS00000000000000`);
**not pushed** (push is the maintainer-gated). Canonical pins in
EXPORT.md remain 9.3.14 slim 8,904,002 `5d165d09…0e0` /
full 18,679,909 `e2e4127c…d06`.

## Verification (exact counts)

- `framework/ci.sh`: **913 tests, exit 0, CI OK**
  (904 + 9 re-audit regression); invariants OK
  (writeops-17.0.1-rc1-273-absent-50-checks); native
  logic vectors 2,843/2,666, workers **1,411/1,052**,
  gcc/clang parity + ASan/UBSan OK.
- Bundle/installer suite: **224/224 OK**. Combined
  ci + bundle = **1137**.
- Signing suite: **45/45 OK**. Porter suite: **10/10 OK**.
- UI checker `design/src/check_ui.py`: **ALL CHECKS
  PASS** (incl. RD17-02 clause and RD17-04 font self-tests).
- Dist hashes/sidecars re-verified unchanged (above).

## Residuals and the maintainer decisions (unchanged)

RB17-01 exe notice surface + Go licence text (separate
exe scope, embedded 9.3.13 superseded, do not hand to
anyone; exe distribution intent is the maintainer's decision);
signing ceremony/counter allocation; parked install
session (slim first); tune vendor; AirPlay GPL in/out;
extras/launcher set; RoadJet menu name; hero likeness;
QNX SDP route; public export push. Slim conditional and
full personal-only residuals unchanged. DSC_G11 write
remains status-only until car evidence + the maintainer-approved
first-write gate — now with no verify-then-restore
bypass in host logic or the C mirror.
