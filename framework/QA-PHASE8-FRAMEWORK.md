# QA Phase 8 — framework final hardening (Team 3)

2026-12-13/14, this Linux box, Python 3.12.3 stdlib only.
Host/synthetic evidence only: **nothing installed on a car, no public
push, no author contact, no `inputs/*.exe` executed, `--apply`
refused.** Car context unchanged: F90 `NBTevo_W20204I`, twin DME
`0x12`/`0x13`, KAFAS `0x5D`, NBT-AAD untouched.

**Headline: 0 bugs found, 0 code changes, test count unchanged at
478.** Bundle, coverage and native parity all re-verify exactly
against the Phase 7 RC record (`RELEASE-RC.md`). Because nothing
changed, `TEST-RESULTS.md` / `COVERAGE.md` / `RELEASE-RC.md` needed
no count updates; this file is the Phase 8 record. Stale-number
defects found outside `framework/` are listed for the QA/coordinator
fold-in and were **not** edited here.

## 1. Security/fuzz sweep — new seeds

Harness reuses the Phase 7 categories (`tests/test_phase7_rc.py`
in-suite subset + `RELEASE-RC.md` ad-hoc list) with wider mutation
pools (unicode/entity/CDATA/DOCTYPE manifests, NaN/bool/unhashable/
nested inventory+staging+journal values, plausible-frame HSFZ,
rezipped entry tamper, foreign-sentinel check in journal recovery).
New seeds only — none of 20261215–20261221 reused for the sweep:

| Seed | Cases | Result |
|---|---:|---|
| 20270111 | 176,000 | 0 bugs |
| 20270112 | 176,000 | 0 bugs (2 staging-clean explained below) |
| 20270113 (extra surfaces) | 33,000 | 0 bugs |

Per-seed category counts (20270111 and 20270112, identical):
read-only allowlist 60,000 (exact-8 only: accepted iff in the
allowlist, write SIDs 14/10/27/2E/2F/31 never accepted), HSFZ frame
streams 12,000, manifest parser 6,000, scan replies 6,000,
staging-manifest mutations 2,000 + journal mutations 4,000,
bundle mutations 3,000 (byte flips / truncation / append /
rezipped entry+licence tamper / random bytes — none verified
clean, none raised), inventory JSON 3,000, fair-lease-queue ops
60,000 (holder invariant held; garbage names/clock jumps refused
or ignored), numeric/guardrail/input 20,000. Sum re-added:
60+12+6+6+2+4+3+3+60+20 = 176k per seed, 352,000 total — same
volume as Phase 7, fresh seeds.

Extra-surface probe (seed 20270113, 33,000 cases, surfaces the
Phase 7 sweep did not fuzz): `bundle_files` extra-file
traversal/reserved/binary names 3,000, `validate_payload_meta`
5,000, rehearsal capture validate/load 5,000, bench evaluate
3,000, F90 state machines (ClearFlow/StrobeGate/BankBalance/
ScanPlan random op sequences) 3,000, KeyRow 5,000,
installer-core `screen_state` 3,000, mdeck CLI argv 500,
release CLI argv 500, AccentRevertGuard 5,000. Only documented
refusal/validation exceptions; no crashes, no clean-verify of
tampered state, `--apply` still exit 2.

Staging-clean investigation (seed 20270112, 2/2,000 mutated
staging manifests verified clean, both `payload_policy`
mutations): exhaustive single-field sweep of every policy entry
(12 staged apps × 7 keys × 21 values = 1,764 mutations) found
exactly 14 clean results — 13 are identity writes (the mutation
pool contains the original `staged=True` / `name="MDeckGauges"`
values, so nothing actually changed) and 1 is
`connector: 260.0`, which equals 260 numerically in JSON/Python
and grants no different connector. No semantic tamper verifies
clean. Judged not a bug: no privilege/connector/policy change is
achievable this way, so no code change and no regression test
were made (count stays 478). If a future hardening pass wants
strict JSON typing (`type(x) is int`), that is a deliberate
change to make with its own test, not a silent fix.

Cumulative fuzz record after Phase 8: Phase 7 ad-hoc 352,000
(seeds 20261215/20261221) + in-suite 85,150 (20261216–20) +
Phase 8 ad-hoc 352,000 (20270111/20270112) + extra-surface
33,000 (20270113), 0 bugs in Phase 8 (Phase 7's 4 bug classes
remain fixed; their regressions are in-suite).

## 2. Bundle rebuild reproducibility — exact match

Built twice via the release CLI with different hash seeds
(`PYTHONHASHSEED=7` and `99`; Phase 7 used 1/42, in-suite test
pins those):

```sh
cd framework/release
PYTHONHASHSEED=7  python3 -m release_core.cli build --out /tmp/p8-a.zip
PYTHONHASHSEED=99 python3 -m release_core.cli build --out /tmp/p8-b.zip
python3 -m release_core.cli verify --bundle /tmp/p8-a.zip   # exit 0
cmp /tmp/p8-a.zip /tmp/p8-b.zip                            # identical
```

| Field | Phase 8 rebuild | `RELEASE-RC.md` | Match |
|---|---|---|---|
| Version | `7.0.0-rc1` | `7.0.0-rc1` | yes |
| Size | 33,447 B | 33,447 B | yes |
| sha256 | `f56f150a15b493cd87f5d3f9307be1b03c1d4c2054e9d166b7caed2cec885a53` | same | yes |
| chain_root | `bd87fb48da630ef8d7cad533952fb40b174a867d458bee827d6450303a06f328` | same | yes |
| Entries | 64 (63 manifested + `bundle-manifest.json` 20,529 B, sha256 `780cbe89…a06f9`) | same | yes |
| Signed | false, signature null, UNSIGNED | same | yes |

Tamper probes (4 forms, all refused by CLI verify, exit 1;
`--apply` exit 2):
1. Single byte flip at offset 1000 → decompress/hash problems.
2. Truncation to 20,000 B → "bundle unreadable: File is not a zip file".
3. Rezipped canonical zip with `licenses/MIT-CalgonDD.txt`
   replaced → hash/size mismatch + canonical-entry altered.
4. Rezipped with forged `signed: true` + signature in the
   manifest → "bundle claims a signature; no signing key exists"
   + non-canonical manifest. (Plus the 6,000 bundle mutations in
   §1: none verified clean.)

## 3. Test + coverage recount — unchanged, exact

- `./ci.sh` exit 0 (compileall + invariants + full suite),
  run personally this phase.
- Independent count via `unittest.TestLoader().discover`:
  **478 tests, 27 test files**, per-file counts sum to 478
  (largest: `test_f90logic` 61, `test_qa_phase3` 40,
  `test_qa_adversarial` 35, `test_phase6_framework` 33,
  `test_phase6_installer_release` 22, `test_qa_phase4` 21,
  `test_installer`/`test_phase3_lease_scan` 20,
  `test_phase7_rc` 16). No tests added or removed in Phase 8 —
  **count change: none** (478 Phase 7 → 478 Phase 8).
- Coverage re-measured with stdlib trace, same method as
  `COVERAGE.md`:
  `python3 -m trace --count --missing --coverdir=/tmp/mdeck-cover8 --module unittest discover -s tests`
  (478 tests under trace; line coverage = executed /
  (executed + `>>>>>>` missed); branch coverage not measured).
  Result, exact and identical to `COVERAGE.md` per module and
  in total: `mdeck/` **4485/4739 = 94.64%**, `release_core/`
  675/746 = 90.48%, `installer_core/` 880/927 = 94.93%,
  grand total **6040/6412 = 94.20%**. (Trace run exit 0;
  counts recomputed from the `.cover` files, not copied.)
- Native parity re-verified personally in a temp copy:
  `make -C native test` under gcc and clang, **2,839 vectors**
  each, outputs byte-identical (`cmp` clean), vector-output
  sha256 `27d37da36f868d0fd4d0fa0ec3955c010aa421700b8e551f8b79f582438c8f4d`
  (same as Phase 6/7). `make qnx` refuses (no qcc) — correct.

## 4. Stale-number grep — all docs

Swept `README.md`, `CHANGELOG.md`, `docs/*.md`, `design/*.md`,
`framework/**/*.md` (excluding `design/phase*/`, `design/rounds/`
historical render folders) for superseded test counts
(462/405/364/347/293/251/236/196/94), old coverage
(96.1/95.6/94.4%), `6.0.0` as current, wrong bundle size/hash
(any 64-hex string censused), KAFAS `0x50`, screen counts
(9/13 vs 25), vector counts (1,552/2,784 vs 2,839), fuzz totals.
Current truth: 478 tests, mdeck 4485/4739 = 94.64%, grand
6040/6412 = 94.20%, bundle 7.0.0-rc1 33,447 B
`f56f150a…885a53` 64 entries UNSIGNED, 25 screens + 10 states,
2,839 vectors, KAFAS `0x5D`.

**Verdict: top-level README/CHANGELOG, `docs/roadmap.md`,
`docs/user-guide.md`, `docs/delivery-summary.md`,
`docs/qa-triple-check.md` (Phase 7/8 sections), design current
docs and framework RC docs are all current.** Every superseded
number found is inside a phase-labelled historical section
(CHANGELOG phase entries, roadmap phase sections, TEST-RESULTS
cycle log, COVERAGE history line, QA phase files, DESIGN phase
notes with explicit "earlier lines are historical" markers,
payload-map "293 tests at Phase 4 close", README "historically
462 … superseded by 478", 6.0.0 always labelled Phase 6
historical, `0x50` always "corrected from / never asked / silent",
1,552/2,784 only in Phase 5/6 records). No wrong bundle
size/hash anywhere: the only bundle hashes in docs are
`f56f150a…` (RC, current), `bff07823…` (6.0.0, historical),
chain_root and licence hashes matching §2/§5.

Defects / fold-in items (report only; not edited — outside
`framework/` or README-class files for QA/coordinator):
1. `framework/README.md:181-182` — "**Counts**: **293 tests OK**
   … coverage **95.6%**" sits in the Phase 4 section but the
   bullet itself carries no "at Phase 4 close" label, and the
   Phase 7 section (`:234-259`) never states the current 478 /
   94.64% / 94.20%. A reader landing on the Counts bullet gets a
   stale-current impression. Fix: label the bullet historical
   and add current counts to the Phase 7 section (or a Phase 8
   section citing this file + Phase 8 fuzz seeds).
2. `framework/README.md:248-251` — Phase 7 fuzz line (seed
   20261215, 176,000) omits the second seed 20261221 / 352,000
   total that `RELEASE-RC.md` records; incomplete rather than
   wrong. Fold in with item 1.
3. `docs/f90-profile.md:232` — "The registry JSON still says
   `0x50`" is ambiguous: `docs/f90-ecu-registry.json` in this
   repo already says `0x5D` (`corrected_from: 0x50`); the
   sentence refers to the upstream reader JSON. Same ambiguity
   at `docs/f90-profile.md:669` and
   `docs/owldrive-addendum.md:433` ("fix still owed upstream").
   Wording fix only; the address itself is correct everywhere.
4. Pending-fold-in (not defects yet): README/CHANGELOG/roadmap/
   delivery-summary/qa-triple-check Phase 8 sections say Team 3
   results were pending and claim only Phase 7 fuzz totals.
   This file is that result: fold in seeds 20270111/20270112
   (352,000) + 20270113 probe (33,000), 0 bugs, count still
   478, bundle/coverage/parity re-verified exact. Until folded,
   "Phase 8 pending" wording is the only stale-current text.

## 5. Licence bundle audit vs `docs/payload-map.md`

Bundle contents census: 64 entries = 55 app files (13 apps × 4
+ AirPlay × 3) + `NOTICE.txt` + `README-RELEASE.txt` +
`bundle-manifest.json` + 6 `licenses/` files. Extensions only
`.json/.manifest/.txt/.xml`; every entry decodes as UTF-8 text;
no ELF/MZ magic, no NUL bytes, no `.so/.exe/.dll/.ttf/.otf/
*-qnx`, no `airplay-receiver`/`nbt-aad` payload entries, no
VIN/BMW-data strings. **No binaries, no font file, no BMW data
in the bundle.**

Per-connector (manifest `payload_policy` vs payload-map
classes A=0 B=12 C=1 D=0 E=2): 260–270 + 272 class B
`placeholder-mit` (manifest+xml+`payload.txt` descriptor+
`NOTICE.txt` MIT attribution, identical 429 B notice ×13);
271 class C `notice-only-gpl` (manifest+xml+`NOTICE-GPL.txt`
450 B, **no payload.txt**); 273 class E placeholder (signed
design only); 274 class E reserved (no folder); NBT-AAD class D
excluded (`staged: false`, no folder). `NOTICE.txt` (3,739 B,
sha256 `69a7d490…feac7`) lists every connector with class/kind/
licence and the excluded components. Matches payload-map §1/§3.

Licence texts (sizes/hashes match `RELEASE-RC.md` table
exactly; upstream comparison done against the local clones):
- `licenses/MIT-CalgonDD.txt` 1,277 B `a8541b5e…4267` —
  byte-identical to `repos/Custom-ID6-Apps/LICENSE`; copyright
  lines CalgonDD + ID6 Apps contributors +
  cauliflowermossgrape + translator. (The `source/LICENSE`
  variant carries the same holders in different layout; root
  text shipped is sufficient and exact.)
- `licenses/MIT-iDriveDeck.txt` 1,078 B `24df2844…6b81` —
  byte-identical to `repos/iDriveDeck/source/LICENSE`
  (ID6 Apps contributors); NOTICE states rebuild-from-source,
  `packages/*.zip` never redistributed, none included.
- `licenses/MIT-OwlDrive.txt` 1,086 B `9895d11d…9397d` —
  byte-identical to `repos/dds-owldrive-mg1/LICENSE`
  (DDS Performance); ID6 Apps attribution carried in
  `NOTICE.txt` + MIT-CalgonDD line (OwlDrive
  `THIRD-PARTY-NOTICES.md` not shipped verbatim — attribution
  present, judged complete for a notices-only bundle).
- `licenses/OFL-Barlow.txt` 4,376 B `10b0e6bb…6817` —
  byte-identical to iDriveDeck's `fonts/OFL.txt`, Copyright
  2017 The Barlow Project Authors, full OFL 1.1 text; **no
  font file ships**.
- `licenses/NOTICE-GPL-AirPlay-excluded.txt` 610 B
  `05519c98…5ee` — receiver EXCLUDED, GPL-3.0, ships
  separately with source + LGPL/OpenSSL/llhttp notices or not
  at all; connector 271 notice-only.
- `licenses/NOTICE-PolyForm-excluded.txt` 488 B
  `16395840…1ae` — NBT-AAD EXCLUDED, Required Notice
  (Copyright (c) 2026 nanaisu) retained verbatim, PolyForm
  Noncommercial, never staged/touched.
- idrive7-apps/cauliflowermossgrape MIT lineage (payload-map
  §7 "always; mandatory with 272"): copyright line present in
  MIT-CalgonDD; 272 vendor payload excluded, placeholder only.

**Licence verdict: PASS for the RC rehearsal bundle** — every
must-ship notice for what actually ships (generated
manifests/descriptors/notices only) is present and correct.
Conditional must-adds before any real payload ships (already
stated in bundle NOTICE / payload-map §7, re-confirmed):
Go/x-crypto/x-sys (+ go-webview2/winloader if that shell is
reused) with a Go installer; GPL-3.0 + libplist LGPL-2.1 +
OpenSSL + llhttp notices and corresponding source if 271 ever
ships; BM3/MGFlasher trademark/lineage notice
(`CAL/source/third-party/BM3-MGFlasher-NOTICE.txt`, not in this
bundle) if 272 tune code ships. None of those components is in
this bundle, so none is a defect today.

## 6. Files changed

- Added: `framework/QA-PHASE8-FRAMEWORK.md` (this file).
- No code, test, or other doc changes. Fuzz harness and probe
  scripts were ad-hoc in `/tmp` (seeds/counts above are the
  record; in-suite fuzz remains the Phase 7 subset).
- Nothing on the car, no push, no authors, `--apply` refused,
  NBT-AAD untouched.
