# MDeck Phase 14 — INTEGRATION (2026-12-14, PC only)

Nothing installed on the car, nothing pushed publicly, no authors
contacted, no purchases. `framework/installer-exe/` untouched
(it still carries the 9.3.10-rc1 exe; rebuilding it is a
separate the maintainer-gated step, not done here). Inputs: Phase 14
teams 1-3, auditors A (installer), B (licence), C (UI),
D (logic), fix teams FIX1 logic / FIX2 installer+export /
FIX3 UI. This doc is the Phase 14 truth; Phase 13 and older
bundle numbers elsewhere are historical.

## Visual QA — generated SportDeck/RoadJet packs (flip decision)

Team 3 prepared source-generated `_ALL_Images.zip` packs
behind `PHASE14_DEFAULT=False` pending coordinator visual QA
of the fringe-pixel deltas vs the canonical 9.3.10-rc1 packs.
Integration re-measured entry by entry (Pillow, RGBA,
composite-over-black/white visible delta) and reviewed
contact sheets (canonical | generated | amplified diff x16,
dark background) plus x6/x10 zooms of the worst entries:

- **SportDeck** (204 entries, entry set + PNG dims identical):
  201/204 pixel-identical. `59000.png` differs wholesale in
  the generated pack (upstream art) but the builder replaces
  it with the MDeck motif-free preview on both paths —
  shipped `59000.png` in 9.3.11 is byte-identical to shipped
  9.3.10 (sha256 prefix `51794a20c20a3870`). `59201.png` /
  `59301.png` (378x12 strips) differ in exactly 4 pixels
  each: the corner pixels of the left end-cap dot
  (x3/x8, y1/y10, light `226,232,238` -> strip grey
  `52,59,68`). At native size the dot reads the same; the
  difference is visible only at x10 zoom as a 1px narrower
  cap. Acceptable.
- **RoadJet** (104 entries, entry set + dims identical):
  35/104 pixel-identical, 69 jet/obstacle frames differ in
  39,922 pixels total, all fringe: max visible composite
  delta **13/255**, 28,429/39,922 differing pixels (71%)
  delta <=1, 9 pixels at delta 13. Worst entry `57335.png`
  (1,057 differing px) reviewed at x6 zoom: jet shape,
  colours and edges indistinguishable from canonical;
  amplified diff is a faint edge halo only. This is the
  Pillow resize-version delta Team 3 disclosed, not an art
  change. Acceptable.

**Decision: flip ON.** `PHASE14_DEFAULT=True`, marker
dropped, only Phase 14 pins accept (below). Slim
packages-inference files 6 -> **4** (SportDeck/RoadJet
lib/worker only). Slim stays **conditional, not clean**
(carved CalgonDD provenance 33 files, lib/worker inference
4, trademark names/art beyond replaced preview/header,
connector allocation unowned); full stays personal-only.

## Canonical bundles (exact, re-measured at integration)

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| `framework/installable-routes/dist/mdeck-suite-9.3.11-rc1-slim.zip` (conditional default 260-270, not clean; PHASE14 slim canonical, `PHASE14_DEFAULT=True`) | 8,871,416 B | 120 | `039d6d42552b1643d4ec1c0a8dd9f88c8407e5e89dacef22710e953b8a072891` |
| `framework/installable-routes/dist/mdeck-suite-9.3.11-rc1.zip` (full, personal-only as a whole, do not redistribute) | 18,646,956 B | 215 | `0a9b1e3ea08d67a8a0f91daeab687085295d3e121efe66360a896541d53d9a9b` |

All 23 `dist/*.zip.sha256` sidecars `sha256sum -c` OK in
`dist/`; builder `verify` 0 problems both; rebuild
byte-identical both across PYTHONHASHSEED (slim `--groups apps`
PYTHONHASHSEED=42, full PYTHONHASHSEED=999, `cmp` clean vs
dist; dist built slim 999 / full 42). Embedded `installer.py`
byte-identical in slim, full and on disk (208,518 B, sha256
`9f57c59a6c98d2cee5b88f43409f029e58723ea75a0fad4391dd2160a78f43df`).
Default installed set: 11 apps 260-270, 106 files,
66,931,427 B = 66.9 MB. Slim 8.9 MB, full 18.6 MB,
AirPlay 271 = 2.5 MB (design truth, runtime-derived).
Slim census: `idd-source 4, idd-source-generated 2,
idd:sportdeck.zip 2, idd:road-jet.zip 2, cal-carved 33`
(inference = the 4 `idd:` lib/worker files).

Version chain: 9.3.10 -> 9.3.11 (never reuse 9.3.10-rc1 for
new bytes; 9.3.8-rc1 was a failed-verify build, never
canonical, never reused). `build_bundle.VERSION` and
`installer.MIN_BUNDLE_VERSION` bumped together to
9.3.11-rc1 / (9,3,11,1); signing `MIN_SIGNABLE_VERSION`
likewise; ceremony dry-run canonical pins updated to the
9.3.11 size/sha256/entries. `phase14_slim` marker dropped
from builder manifest + installer `MANIFEST_KEYS` (a crafted
marker now refuses as unknown key; test-pinned), builder
`build()`/`verify()` and installer `_check_bundle` force
Phase 14 pins, `--phase14-slim` kept as a no-op flag.
9.3.10 and older are evidence only (`dist/SUPERSEDED.txt`,
updated); the 9.3.11 installer installs exactly 9.3.11-rc1
and refuses superseded installs (verified: 9.3.10 slim+full
dry-run install exit 2; rollback-load of 9.3.10 slim+full
and 9.3.0 slim via `allow_superseded` OK, rollback range
9.3.0-9.3.10; 9.2.1 format-1 exception stated in
SUPERSEDED.txt). Bundles UNSIGNED, no release key, pin slot
empty; authenticity is the out-of-band sha256 only (sidecar
beside the zip is not out-of-band).

Synthetic rehearsal (PC copy only, `/tmp/mdeck-synth`):
dry-run diff regenerated to `dist/dry-run-diff.txt` (11 apps,
TOTAL 66,931,427 B, KEEP NBTApps/NbtAad), install verified,
user file added to MTools quarantined on rollback
(`mdeck-rollback-quarantine/MTools/user-added.txt`), old marked
MTools restored byte-for-byte, journal invalidated to
`mdeck-install-journal.done.json`, and both foreign trees
(nested binary, symlink, FIFO, hardlink) byte-identical
through dry-run + install + rollback.

Host RC bundle **14.0.0-rc1** (bumped, not merely repinned:
FIX1 manifest phase 14 changed writeops-manifest bytes, so
13.0.0-rc1 is never reused; the unbumped 13.0.0-rc1 hash
`cd4c02ba0e4b011d81d348d9397c586c4aa5b3a0d3c0e2b99e7c040b153d200f`
from the FIX1 report was reproduced exactly at integration
before bumping): 36,936 B, sha256
`e338542d4aaaf05f5f2b2f9ce862c04b0bae6e972c16160b3d2c21ad26f5aa8e`,
chain_root
`f82cb8b4be79b703d45fb0b1239b85de56177ef672ca2861fc2c96d7479623e2`,
65 entries, UNSIGNED, classes A=0 B=12 C=1 D=0 E=2 (host
rehearsal only, installs nothing on a car). Test pin
`framework/tests/test_phase7_rc.py` repinned to these values;
pipeline refuses 13.0.0-rc1 reuse.

## Percentages (denominators unblurred)

- Installable candidate: **11/11** default connectors 260-270
  in slim+full (+271 AirPlay, 272 tune x3, 274 launcher, extras
  105/112/118 full only; **273 Updates absent 0/1**).
- Car-proven as the renumbered set: **0/11 (0%)**.
- MDeck-native QNX payload: **0/15 (0%)**.
- Overall judgement **60-70%** to car-proven v1 — unchanged
  band, not raised. Basis: A-D audit findings fixed host-side
  (fault-clear/collector hand-back, flap chain, comment-strip
  DoS, zip anchoring, payload motif route, status-only
  labels) and slim conditionality narrowed 6 -> 4, reducing
  parked-session and redistribution failure modes; cap is
  still 0/11 car proof, HealthOwlFS W20204I load unproven,
  SDP/native 0/15 UNVERIFIED, 273/twin-bank/MStrobe-gates-
  compiled-in missing, and the maintainer decisions outstanding (incl.
  signing counter allocation). No evidence this round
  changes the band.

## Verification (exact, integration re-run)

- `framework/ci.sh` exit 0: **847 tests** (invariants + native
  logic **2,839 total / 2,663 unique** vectors + workers
  **1,358 total / 1,026 unique** parity vectors, gcc/ASan+UBSan).
- Bundle/installer suite **164/164 OK** (test_bundle 16 +
  test_phase10_fix 19 + test_phase10_fix2 20 +
  test_phase10_fix2_licence 9 + test_phase11_fix1 19 +
  test_phase11_framework 16 + test_phase12_fix1 13 +
  test_phase12_fix2 10 + test_phase12_framework 15 +
  test_phase13_framework 10 + test_phase14_fix2 9 +
  test_phase14_framework 8). First integration run: 149 ran,
  2 failures + 2 import errors, all integration drift (stray
  PHASE14-PREPARED comment fragments in the two Phase 14 test
  files; Phase 13 census/label expectations pre-narrowing).
  Fixed (verify assertions reverted to `[]`, census
  inference 4, Phase 13 pin comparisons explicit
  `phase14=False`); affected files 27/27, then full suite
  re-run. **Total 847 + 164 = 1011.**
- Signing suite (`framework/signing`): **26/26 OK**
  (ceremony dry-run D01-D13 + counter_plan + FIX2 sign-verify).
- Porter readiness: **6/6 OK**
  (`framework/release/test_porter_readiness.py`; host probe
  correctly NOT READY: no qcc/pair/Go, Pillow only).
- UI checker `python3 design/src/check_ui.py` exit 0 x3,
  byte-identical output: `RESULT: ALL CHECKS PASS (HU touch
  18/18, installer 7/7, dims 26/26, contrast 36/36, focus
  25/25, state focus 99/99 (+6 redirect, 20 N/A = 125), hero
  band PASS, day contrast 36/36, state dims 38/38,
  terminology/gallery PASS, hit-slop 18/18, parity 18/18,
  grid PASS, focus-pixel 50/50, primary-fill/rail 76/76,
  bundle-rail 11/11, font-floor PASS, self-test PASS)`.
  Design relabelled to 9.3.11-rc1 (rounded sizes unchanged:
  slim 8.9 MB / full 18.6 MB / default 66.9 MB / AirPlay
  2.5 MB; exact bytes in gallery/specs), re-rendered 13-20
  base + 21/25 + installer states + day variants + contact
  sheets, gallery/specs regenerated, 14/21 screenshot-reviewed
  full-size, pixel diffs vs before confined to the version
  glyph (before copies `design/rounds/p14int-before/`).
  First checker run failed only on the superseded version
  named in the new integration note; ALL PASS after reword.
- Parity files counted directly: `vectors.txt` 2,839
  non-comment lines / 2,663 unique; `vectors_workers.txt`
  1,358 / 1,026. Duplicates remain inherited; unique counts
  are the honest coverage figure.
- `writeops.simulate_all()`: ok, 48 checks.

## Hero artwork (design-only, reference/personal)

Unchanged: the maintainer-supplied PNGWing F90 lineart, 2021 LCI not
pre-LCI, likeness UNVERIFIED, no redistribution licence,
design-only, gitignored derivatives, out of slim, full and
public export. Neither 9.3.11 zip contains a
hero/PNGWing/lineart entry; shipped
`extras-usb/mtools-picture.png` is the motif-free picture
(41,026 B, sha256
`f12c3ff2851e4d8b77c39f1e0f1c87326c637f430de4a966c38b8225d9bd5530`),
builder hash-pin-refusing any other. Full/personal hero
inclusion NOT added — the maintainer decision.

## Public export (re-prepare + audit, NO push)

`~/workspace/mdeck-github-export/prepare.py` re-run locally
(twice, so this doc is included consistently); nothing
pushed. Canonical pins derived from the tree read exactly
9.3.11-rc1 slim 8,871,416 B `039d6d42…91` / full
18,646,956 B `0a9b1e3e…9b` (sidecars must match or export
refuses). Export tree: **277 files** (exact byte size in the
export's EXPORT.md; limits 2000 files / 16 MiB).
Audit: phone, Drive-link, home-path and private-key patterns
clean including prepare.py itself (no private-key
self-match, B14-4); VIN-like hits are the sanitized fake
only; email hits are the QNX symbol false positive;
maintainer-name hits are exactly the intentional MIT
copyright lines (LICENSE + generated LICENSE_TEXT), labelled
in EXPORT.md. No hero files/PNGs/binaries/PNGWing URLs, no
`framework/installer-exe/` path, `docs/phase14-audit-B-licence.md`
excluded. Push remains a separate the maintainer-gated step; re-audit
before any push.

## NBT-AAD (foreign, detection-only)

Android Auto / NBT-AAD via NBTApps is foreign to MDeck:
detection/inventory only, never installed, updated, removed,
renumbered or managed, no second Android Auto path, no
HUD/cluster sender, HSFZ-only diagnostics. Synthetic
rehearsal preserved `NbtAad` + `NBTApps` byte-identical
through dry-run + install + rollback; neither bundle contains
an `nbt-aad`/`nbtapps` entry.

## Integration drift fixes (only)

1. Version bump + marker removal + test assertion updates
   (above). No installer/builder/framework logic changed at
   integration beyond the bump/marker/default flips;
   `framework/installer-exe/` untouched.
2. Design relabel + re-render (above); historical
   `framework/installable-routes/assets/generate_phase14_idd_images.py`
   docstring still names its era bundle (input-pinned file;
   not checker-scanned).
3. Docs reconciled to 9.3.11/14.0.0 truth and exact counts
   (847 + 164 = 1011; signing 26; porter 6; workers
   1,358/1,026; logic 2,839/2,663; inference 4): README,
   CHANGELOG (new entry), delivery summary (new Phase 14
   truth, Phase 13 demoted historical), roadmap (new Phase 14
   section + Car Phase A candidate), qa-triple-check (new
   section), user-guide, installable-routes (Phase 14
   banner), signed-updates, RELEASE-RC (addendum), framework
   README (addendum), installable-routes README, signing
   README, release README. Historical sections keep era
   numbers, labelled historical/superseded.
   `dist/SUPERSEDED.txt` and `dist/dry-run-diff.txt`
   regenerated.

## Decisions / residuals (stated, not hidden)

- **the maintainer decisions:** signing counter allocation (A13-A2/C02,
  three options in `docs/phase13-signing-ceremony.md`;
  counter_plan now validates the written plan; no key
  ceremony until he picks) + ceremony go/seed storage;
  parked install session (slim first, staged HealthOwlFS);
  tune vendor; AirPlay GPL in/out; extras/launcher set; hero
  likeness + hero in full/personal bundle (not added);
  release signing key; QNX SDP route; RoadJet menu name;
  public export push; installer-exe rebuild for 9.3.11.
- UNSIGNED bundles; authenticity = out-of-band sha256.
  Counter-state anti-downgrade memory opt-in until a key
  exists; journal checksum is integrity, not authentication.
- HealthOwlFS/ExhaustOwl load on W20204I unproven; MStrobe
  gates OFF upstream, parked discipline is the maintainer's; touch
  beyond proven key row (49/92 targets outside it), legibility/
  glare, DA2E/speed/ignition witnesses, flap variant,
  DSC_G11 DBE1, CBS/tune twin mirroring await car evidence.
  Native QNX 0/15, SDP route UNVERIFIED (porter readiness
  machine-checkable, host NOT READY).
- Slim conditional / full personal-only substance (B14-1/2/3)
  not closed; cure is upstream grant / matching source /
  rebuild-from-source / dropping apps. A14-A7 Info (nested
  DescFile scan / builder nested-zip audit) remains optional,
  not done.

Nothing on car, nothing pushed, no authors contacted, NBT-AAD
untouched.
