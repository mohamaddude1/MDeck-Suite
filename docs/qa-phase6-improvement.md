# QA — Phase 6 Improvement (triple-check record)

2026-12-13. Scope: docs/phase6-improvement-audit.md +
docs/phase6-parked-readiness.md. Limits honoured: local files only
under ~/workspace/id6-f90-suite/, README/CHANGELOG untouched,
design/ + framework/ code read-only, nothing installed/pushed,
no authors contacted, no message to the maintainer.

## Check 1 — self-check: every claim vs source

- Archaeology hashes from one `git log --reverse --format='%h %ad %d %s'`
  listing per clone (CalgonDD 51, iDriveDeck 63, OwlDrive 31 commits;
  pins e1c34a2 / 9c947a5 / 13c2ecd at HEAD). A security check then
  flagged clone content: no further git commands, no execution inside
  repos/; verification by plain-text reading only. Consequence stated
  in audit: per-commit diffs not re-derived; subject-line-only items
  labelled as such.
- Source-verified items (file:line read directly): CalgonDD NRC 0x72
  `bm3_proto.c:124-125`; 16 fonts `dash_view.h:22,94`; waitpid/ECHILD
  `mtools_spawn.h:50-52`, `test_mtools_reap.c:2-3,36`; AirPlay sound
  lag + 378×243 picture `README.md:342-344,389-428`. iDriveDeck
  CHANGELOG v0.7.20/v0.7.19/v0.7.6/rc2/rc4/rc7 lines read in full
  (93-line file). OwlDrive CHANGELOG v2.34→v1.00 read in full;
  grouped reads `src/hsfz_core.h:80`, `src/engine_data.c:31`,
  `src/sport_data.c:18,85`.
- "Not captured" = grep over docs/, framework/*.md, design/*.md,
  README, CHANGELOG for distinctive terms (NRC 72, 16 fonts, waitpid,
  picture list, flap and LED, sound delay, format rejection,
  GS7D36SG, on-link, subnet, split-node, Jacinto, low-oil, grouped,
  -40, link test, Permission denied, 12 seconds, moving number…):
  zero hits for each item claimed uncaptured. Items with hits
  (9091, lazy packs, second DME, install lock, 8 km/h, tape,
  fingerprint) were excluded or narrowed to the uncaptured part.
- Cycle-2 code claims read directly: rehearsal.py header + def list,
  bench.py:34-75, scan.py:36-37,221, lease.py:177,
  installer.py:994,1021, installer_core/core.py:13,73,160,
  release_core/bundle.py:15-23,119,365, mdeck_logic.h:123,
  vectors.txt:1557, test_phase5_native.py:294-307,
  design/src/check_ui.py:113-115,138.

## Check 2 — cross-check: counts recomputed, not re-read

Method: unittest **discover count only** (task limit; tests not run,
nothing modified), JSON parse of registry, file listings, awk kind
census of vectors.txt, grep line numbers.

| Count | Claimed (docs) | Recomputed | Verdict |
|---|---|---|---|
| Tests total | 364 (README:61) | **405** discoverable | STALE: +24 cycle-2 bench +17 cycle-2 framework |
| Tests by file | — | cli_manifests 3, cycle3 15, f90logic 61, failure_injection 11, installer 20, invariants 2, p3_input 10, p3_lease_scan 20, p3_staging 11, p4_e2e 7, p4_payload 5, p4_soak_fuzz 9, p5_bench 24, p5_cycle2 17, p5_cycle2_bench 24, p5_installer_release 10, p5_native 6, p5_security 14, qa_adversarial 35, qa_phase3 40, qa_phase4 21, qa_phase5 17, scan_lease_input 23 = 405 | arithmetic exact; 364+24+17=405 |
| Screens | 25 (13 HU + 7 installer + 5 first-run) | design/*.png = 25 numbered + hero-car.png; design/states/ = 10 | PASS |
| SCREEN-SPECS lines | 787 (qa-triple-check:292) | **809** | STALE (cycle 2) |
| BINDING-CONTRACTS / WALKTHROUGH | unlisted in README | 388 / 521 lines; 107 taps claimed in both | present; tap count not independently recomputed (generator not run) |
| Connectors | 260–274 block | installer.py APPS = 260–273 (14 apps), 274 reserved; fixtures/generated = 14 manifests | PASS |
| ECUs | 36, KAFAS 0x5D, quick 17 | registry JSON: ecu_count 36, 36 entries, quick_scan 17, KAFAS 0x5D corrected_from 0x50, groups 6/3/5/6/9/7 | PASS |
| Parity vectors | 1,552 (README:67 etc.) | **2,784** data lines (2,789 total − 5 comment lines); kinds: allow 1039, bal 236, alloc 125, reply 117, gate 18, config 13, bal_reset 4 (=1,552) + dad6 306, volt 158, volt_cfg 98, volt_reset 5, vinmask 282, vinscrub 97, vinmatch 28, savediag 101, accent_* 157 (=1,232) | STALE in docs; code/test agree |
| Coverage | 96.1% (README:63) | measured at 347 tests (PHASE5-FRAMEWORK:75); not re-measured | STALE for 405, label required |
| Clone depths | 51/63/31 (manifest §6) | log listing counts match | PASS |

## Check 3 — independent-QA hooks (for coordinator/QA team)

1. Run `./ci.sh` in framework/ — confirm 405 green or report actual;
   this team deliberately did not execute tests.
2. Re-measure coverage at 405; update README:51,63 labelling.
3. Regenerate SCREEN-SPECS + EMULATOR-WALKTHROUGH; diff must be
   empty at 809/521 lines; append cycle-2 checker output (incl.
   state focus 99/99) to design/QA-UI.md (its RESULT line :842
   predates state-focus checking).
4. Native parity at 2,784 vectors gcc+clang (asserted in
   test_phase5_native.py:307, not run here).
5. Spot-grep audit §1 terms against docs after coordinator edits —
   each archaeology item should land in manifest/backlog/QNX-PORT/
   parked docs or be explicitly rejected with reason.
6. Confirm no README/CHANGELOG/design/framework files changed by
   this team: only the three new docs/phase6-*.md +
   docs/qa-phase6-improvement.md were created.

## UNVERIFIED by this phase (explicit)

405 tests green (counted, not run); ci.sh exit 0; coverage at 405;
generator idempotence cycle 2; walkthrough 107-tap census;
per-commit diffs in pinned clones (security-flag limit above);
everything on-car; QNX SDP compile/link/ABI; DID scalings; FLM01
map; hero likeness; voltage thresholds; PASS-SCAN/PASS-CLUSTER.
