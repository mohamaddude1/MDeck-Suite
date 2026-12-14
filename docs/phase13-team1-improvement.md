# MDeck Suite Phase 13 — Team 1 improvement

2026-12-14, PC only. Scope: signing-ceremony readiness,
native blocked-items research, FLM01 map verification. No car,
no push, no authors, no purchases; `framework/installer-exe/`
untouched; bundle version not bumped, bundles not rebuilt
(coordinator integration). Canonical **9.3.9-rc1 slim
(conditional 260-270, 8,931,691 B/120, sha256
`fe0b71a6...291ea1`) + full (personal-only, 18,743,910 B/215,
sha256 `bdcf3e78...f090b`)**, both UNSIGNED, hashes re-verified
unchanged after this team's work. Candidate 11/11, car-proven
0/11, MDeck-native QNX 0/15, overall 60-70% unchanged.
NBT-AAD foreign/detection-only; full write capability stands.

## 1. Signing ceremony readiness (dry-run, no real key)

`framework/signing/ceremony_dryrun.py` + checklist C01-C14
(13 blocking) + `framework/signing/test_ceremony_dryrun.py`
(9 tests) + `docs/phase13-signing-ceremony.md`. Dry-run checks
D01-D12 all pass: no key/pin/signature material in tree,
installer pin/revoked slots empty, canonical hashes match
sidecars and stay unsigned, throwaway keygen 0600 outside the
tree, pin/fingerprint recompute, synthetic-bundle sign/verify,
tamper + wrong-fingerprint refusal, counter-reuse refusal,
UNSIGNED reporting, throwaway deleted, no seed in report.
`--checklist` creates nothing. **Finding (blocking, C02):**
slim+full envelopes cannot share one release counter under one
counter-state file, and distinct counters make the
lower-counter sibling look like a downgrade to an installer
that recorded the higher one — allocation must be decided (or
format changed by integration) before a real key exists.
Seed file is raw hex 0600; encryption is the storage layer's
job (C03). No real key created/pinned/published.

## 2. Native blocked-items research update

`docs/phase13-native-blockers.md` +
`native_readiness.verify_blocker_evidence()` (22/22 new
citations from `repos/` changelogs/BUILD/build scripts, on top
of 15/15 SDP citations) + `BLOCKED_ITEMS` (16 items: sdp 1,
framework-pair 3, toolchain 2, build-work 5, car-capture 3,
moe-decision 2). Audit unchanged 4 pass / 0 gap / 5 blocked;
workers 58/58, 1,261 vectors (971 unique); logic 24/25 +
1 edge-only, 2,839 (2,663 unique); Makefile gates 15/15.
No SDP route changed status; cost UNVERIFIED. Clarified with
citations: W20204I is an exact-hash framework alias of
V20153I with F90 upstream reports (iDriveDeck COMPATIBILITY
:139) but other pairs are early beta (:101) and static ABI
similarity is not runtime proof (BUILD :67) — MDeck set and
HealthOwlFS stay unproven; OwlDrive v2.34 itself is not yet
tested on the car (CHANGELOG :9) and other-framework load is
unproven (car_install.py:237); MStrobe gates ship OFF
(MSTROBE_PATTERNS :16) so compiled-in gates are an SDP
rebuild; upstream signed USB updates are future
(iDriveDeck CHANGELOG :34), 273 still absent; host tests do
not establish QNX timing/PluginApp behaviour (CalgonDD
BUILD :11/:22); diagbridge stays excluded (HSFZ-only).

## 3. FLM01 car-proven map verification

`framework/mdeck/flm01_verify.py` (`verify_flm01()`, F01-F07)
+ tests in `framework/tests/test_phase13_flm01_native.py`.
Map verified mechanically in every layer, symmetric
FLM01_L 0x43 / FLM01_R 0x44: **DRL CH1+10, low CH2+3+9,
high CH5+7, cornering CH6, side marker CH4, none CH8/11/12,
no front-indicator channel**. Checks: workers map is an exact
CH1..12 partition with no indicator entry; element frames
byte-identical L/R with exact levels, low/none/indicator
refused on; every channel both sides (ON 1/4/5/6/7/10 exact,
low/none refused); composed/whole-side force low/none 0;
native C `FLM_EL_CH` table parsed and equal, indicator row
empty, header comment present; f90logic front indicator =
mirror held 0x10/0x11 only, virtual 0x0D/0x0E and timed
0x06/0x07 never emitted; pacing 250 ms/side + 1000 ms
cooldown exercised, hand-back exempt (upstream: steps much
shorter than ~250 ms untested, MSTROBE_PATTERNS :88). StrobeGate
tests cover every ON element, refusals, beam high/low and
mirror-only indicator on both sides. Map tier only — upstream
MStrobe execution and the renumbered set remain 0/11.

## Tests (exact)

- `framework/ci.sh`: **762 tests OK** (Phase 12: 750; +12 new
  Phase 13 FLM/native tests), invariants OK, native vectors
  2,839 + workers 1,261, ASan/UBSan OK (`make -C
  framework/native test` + `test-asan` also run directly).
- `framework/signing` suite: **9 tests OK** (separate from
  ci.sh discovery; coordinator decides wiring).
- Ceremony dry-run: D01-D12 pass; FLM verify F01-F07 pass;
  blocker citations 22/22, SDP citations 15/15.
- Bundle/installer suite (137 at Phase 12) not re-run by this
  team — no bundle/installer files touched and both canonical
  hashes re-verified identical. Expected integration recount
  if bundle suite is unchanged: 762 + 137 = 899, plus the 9
  signing tests if wired in. Canonical total stays the
  coordinator's to recount; 887 is the Phase 12 figure.

## Files

New: `framework/signing/ceremony_dryrun.py`,
`framework/signing/test_ceremony_dryrun.py`,
`framework/mdeck/flm01_verify.py`,
`framework/tests/test_phase13_flm01_native.py`,
`docs/phase13-signing-ceremony.md`,
`docs/phase13-native-blockers.md`, this file.
Edited: `framework/mdeck/native_readiness.py` (§2b blocker
citations/items only), `framework/signing/README.md`
(Phase 13 dry-run section). Nothing else touched; in
particular no installer, builder, bundle, design or
`framework/installer-exe/` changes. Integration note: new
`mdeck/flm01_verify.py` is host logic — if a host RC bundle
that includes `mdeck/*.py` is rebuilt, its bytes change and
the version must bump, never reuse.
