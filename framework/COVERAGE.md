# Coverage — MDeck framework (Phase 7 RC, 2026-12-13)

No `coverage` module on this box (`ModuleNotFoundError`); measured with
stdlib trace instead:

```sh
python3 -m trace --count --missing --coverdir=/tmp/mdeck-cover7 \
    --module unittest discover -s tests   # 478 tests under trace
```

Line coverage = executed lines / (executed + `>>>>>>` missed) per
`.cover` file. Trace counts executable lines only (not
docstrings/comments); branch coverage is not measured — stated plainly.
This replaces the stale Phase 5 figure (96.1% at 347 tests) and the
Phase 4 figure (95.6% at 293): the denominator grew with bench/
guardrails/rehearsal (Team 1) and the Phase 7 RC rehearsal, and the
percentage is not comparable across those scopes without the counts.

## Phase 7 (478 tests)

| Module | Executed | Total | Line % |
|---|---:|---:|---:|
| `mdeck/__init__.py` | 2 | 2 | 100.0% |
| `mdeck/bench.py` | 276 | 279 | 98.9% |
| `mdeck/cli.py` | 180 | 184 | 97.8% |
| `mdeck/collector.py` | 43 | 44 | 97.7% |
| `mdeck/demo.py` | 157 | 161 | 97.5% |
| `mdeck/f90logic.py` (Team 1) | 778 | 834 | 93.3% |
| `mdeck/guardrails.py` (Team 1) | 201 | 201 | 100.0% |
| `mdeck/input.py` | 114 | 120 | 95.0% |
| `mdeck/installer.py` | 968 | 1051 | 92.1% |
| `mdeck/lease.py` | 170 | 179 | 95.0% |
| `mdeck/payload.py` | 104 | 107 | 97.2% |
| `mdeck/registry.py` | 83 | 85 | 97.6% |
| `mdeck/rehearsal.py` (Team 1) | 698 | 752 | 92.8% |
| `mdeck/scan.py` | 297 | 308 | 96.4% |
| `mdeck/sim.py` | 250 | 265 | 94.3% |
| `mdeck/soak.py` | 164 | 167 | 98.2% |
| **total `mdeck/`** | **4485** | **4739** | **94.6%** |
| `release/release_core/__init__.py` | 4 | 4 | 100.0% |
| `release/release_core/bundle.py` | 415 | 450 | 92.2% |
| `release/release_core/cli.py` | 47 | 63 | 74.6% |
| `release/release_core/rc_rehearsal.py` (Phase 7) | 209 | 229 | 91.3% |
| **total `release_core/`** | **675** | **746** | **90.5%** |
| `installer-core/installer_core/__init__.py` | 3 | 3 | 100.0% |
| `installer-core/installer_core/cli.py` | 79 | 82 | 96.3% |
| `installer-core/installer_core/core.py` | 798 | 842 | 94.8% |
| **total `installer_core/`** | **880** | **927** | **94.9%** |
| **grand total (all three)** | **6040** | **6412** | **94.2%** |

Exact fractions: `mdeck/` 4485/4739 = 94.64%, `release_core/`
675/746 = 90.48%, `installer_core/` 880/927 = 94.93%, grand total
6040/6412 = 94.20%. Uncovered lines are mostly refusal/error
branches (cross-filesystem publish, corrupt-journal variants, CLI
error exits, bundle-verify rare tamper shapes) — enumerated in the
trace `.cover` files, not hidden. `release_core/cli.py` is the
lowest module: its `__main__`/error-print paths are exercised via
subprocess in Phase 7 tests, which trace does not follow.

History: Phase 4 2933/3069 = 95.6% (293 tests, `mdeck/` only);
Phase 5 3408/3546 = 96.1% (347 tests, `mdeck/` only, incl. parallel
bench/guardrails); Phase 7 4485/4739 = 94.6% (478 tests). The drop
is denominator growth (rehearsal/f90logic/installer refusal
branches), not removed tests: 462 Phase 6 tests + 16 Phase 7 tests
all run, `./ci.sh` exit 0.

## Test count map (478 total, Phase 7)
462 at Phase 6 close (`QA-PHASE6-FRAMEWORK.md`) + 16 in
`tests/test_phase7_rc.py` (RC bundle/licence/reproducibility 4,
install-from-bundle rehearsal + refusals 4, Phase 7 bug regressions
3, fuzz subset 5) = **478**. Two pre-existing Phase 5 cycle-2 tests
were updated for intentional Phase 7 changes (test-fixture
bundle entry count 59→65 incl. its extra doc, RC bundle 64 entries,
with the licence bundle; mutated-zip helper now writes the
canonical deflate level 9).
