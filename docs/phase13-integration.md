# MDeck Phase 13 — INTEGRATION (2026-12-14, PC only)

Nothing installed on the car, nothing pushed publicly, no authors
contacted, no purchases. `framework/installer-exe/` untouched.
Inputs: Phase 13 teams, auditors A (installer), B (licence),
C (UI), D (logic), fix teams logic/installer + UI,
slim-conditional team, signing-ceremony and native-blockers
docs. This doc is the Phase 13 truth; Phase 12 and older bundle
numbers elsewhere are historical.

## Canonical bundles (exact, re-measured at integration)

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| `framework/installable-routes/dist/mdeck-suite-9.3.10-rc1-slim.zip` (conditional default 260-270, not clean; PHASE13 slim canonical, `PHASE13_DEFAULT=True`) | 8,862,743 B | 120 | `f00c1730000d13ebe9f2429a77e9f69408167f372cee9481e8a3f17ab0c9f6a1` |
| `framework/installable-routes/dist/mdeck-suite-9.3.10-rc1.zip` (full, personal-only as a whole, do not redistribute) | 18,638,237 B | 215 | `72e8b1f2e6d7af7b7bebf6e3596a848b21220f0df6b8cbddb3ff5ed0e3f0092b` |

All 21 `dist/*.zip.sha256` sidecars `sha256sum -c` OK in
`dist/`; builder `verify` 0 problems both; rebuild
byte-identical both across PYTHONHASHSEED (slim `--groups apps`
PYTHONHASHSEED=999, full PYTHONHASHSEED=42, `cmp` clean vs
dist). Embedded `installer.py` byte-identical in slim, full
and on disk (194,124 B, sha256
`325cc6035602e9f0ae1d0ca848ac971933f0989a9a78428eac9e3c09173e60ac`).
Default installed set: 11 apps 260-270, 106 files,
66,928,017 B = 66.9 MB. Slim 8.9 MB, full 18.6 MB,
AirPlay 271 = 2.5 MB (design truth, runtime-derived).

Version chain: 9.3.9 -> 9.3.10 (never reuse 9.3.9-rc1 for new
bytes; 9.3.8-rc1 was a failed-verify build, never canonical,
never reused). 9.3.9 and older are evidence only
(`dist/SUPERSEDED.txt`, updated); the 9.3.10 installer installs
exactly 9.3.10-rc1 and refuses superseded installs (verified:
9.3.9 slim+full dry-run install exit 2; rollback-load of 9.3.9
slim+full via `allow_superseded` OK, rollback range
9.3.0-9.3.9; 9.2.1 format-1 exception stated in
SUPERSEDED.txt). Bundles UNSIGNED, no release key, pin slot
empty; authenticity is the out-of-band sha256 only (sidecar
beside the zip is not out-of-band).

Slim conditionality narrowed, not cured: MDeck's own art is
motif-free (text-only previews/headers, picture hash-pinned
`f12c3ff2851e4d8b77c39f1e0f1c87326c637f430de4a966c38b8225d9bd5530`,
shipped in both bundles) and SportDeck/RoadJet (+XDrive in
full) manifest/DescFile are iDriveDeck `source/`-sourced
(DescFile preview injection byte-exact); slim
packages-inference files 10 -> 6 (lib/worker/images remain).
Carved CalgonDD provenance, upstream names/art and trademark
residuals remain; slim stays conditional, never clean; full
stays personal-only (MCodes DTC titles, tune private binaries,
AirPlay GPL corresponding-source mismatch).

Synthetic rehearsal (PC copy only, `/tmp/mdeck-synth`):
dry-run diff regenerated to `dist/dry-run-diff.txt` (11 apps,
TOTAL 66,928,017 B, KEEP NBTApps/NbtAad), install verified,
user file added to MTools quarantined on rollback
(`mdeck-rollback-quarantine/MTools/user-added.txt`), old marked
MTools restored byte-for-byte, journal invalidated to
`mdeck-install-journal.done.json`, and both foreign trees
(nested binary, symlink, FIFO, hardlink) byte-identical
through dry-run + install + rollback.

Host RC bundle **13.0.0-rc1** (bumped, not merely repinned:
audit-D tier wording changed writeops-manifest bytes, so
12.0.1-rc1 is never reused): 36,937 B, sha256
`6e4d873bb16ec9c28e63353507cda0629482e8a0e30d92dd13c6e3f9bccdc0b7`,
chain_root
`1d97d9c067aedbef36ad81f363f3a925ef6bc300703aa301b29d1c349c627ff4`,
65 entries, UNSIGNED, classes A=0 B=12 C=1 D=0 E=2 (host
rehearsal only, installs nothing on a car). Test pin
`framework/tests/test_phase7_rc.py` repinned to these values.

## Percentages (denominators unblurred)

- Installable candidate: **11/11** default connectors 260-270
  in slim+full (+271 AirPlay, 272 tune x3, 274 launcher, extras
  105/112/118 full only; **273 Updates absent 0/1**).
- Car-proven as the renumbered set: **0/11 (0%)**.
- MDeck-native QNX payload: **0/15 (0%)**.
- Overall judgement **60-70%** to car-proven v1 — unchanged
  band, not raised. Basis: A-D audit findings fixed host-side
  (hand-back, FIFO move, stale renders, export blind spots)
  and slim conditionality narrowed, reducing parked-session
  and redistribution failure modes; cap is still 0/11 car
  proof, HealthOwlFS W20204I load unproven, SDP/native 0/15
  UNVERIFIED, 273/twin-bank/MStrobe-gates-compiled-in missing,
  and the maintainer decisions outstanding (incl. signing counter
  allocation). No evidence this round changes the band.

## Verification (exact, integration re-run)

- `framework/ci.sh` exit 0: **791 tests** (invariants + native
  logic **2,839 total / 2,663 unique** vectors + workers
  **1,274 total / 980 unique** parity vectors, gcc/ASan+UBSan).
- Bundle/installer suite **147/147 OK** (test_bundle 16 +
  test_phase10_fix 19 + test_phase10_fix2 20 +
  test_phase10_fix2_licence 9 + test_phase11_fix1 19 +
  test_phase11_framework 16 + test_phase12_fix1 13 +
  test_phase12_fix2 10 + test_phase12_framework 15 +
  test_phase13_framework 10). First integration run: 147 ran,
  2 failures, both integration drift (phase12_fix2 still
  expected the PHASE13-PREPARED stale-bundle verify problem;
  phase13 picture test still expected shipped picture !=
  Phase 13 picture). Fixed to `verify == []` and picture
  equality; affected files 20/20, then full suite re-run.
  **Total 791 + 147 = 938.**
- Signing suite (`framework/signing`): **9/9 OK**.
- UI checker `python3 design/src/check_ui.py` exit 0:
  `RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims
  26/26, contrast 36/36, focus 25/25, state focus 99/99 (+6
  redirect, 20 N/A = 125), hero band PASS, day contrast 36/36,
  state dims 38/38, terminology/gallery PASS, hit-slop 18/18,
  parity 18/18, grid PASS, focus-pixel 50/50,
  primary-fill/rail 76/76, bundle-rail 11/11, font-floor PASS,
  self-test PASS)`. Design relabelled to 9.3.10-rc1 /
  slim 8.9 MB / full 18.6 MB / default 66.9 MB / AirPlay
  2.5 MB (sources, declared words, DESIGN/BINDING/GALLERY/
  SCREEN-SPECS/phase13-ui; before copies
  `design/rounds/p13int-before/`), re-rendered 13-20 base +
  installer states + day variants + contact sheets, gallery/
  specs regenerated, 14/15 screenshot-reviewed full-size.
  First checker run failed only on user-guide bundle truth
  (pre-relabel); ALL PASS after docs reconcile.
- Parity files counted directly: `vectors.txt` 2,839
  non-comment lines / 2,663 unique; `vectors_workers.txt`
  1,274 / 980. Duplicates remain inherited; unique counts are
  the honest coverage figure.
- `writeops.simulate_all()`: ok, 48 checks.

## Independent re-audit probes (A/B/C/D fixed findings)

Run fresh at integration, not just the fix teams' tests:

- **D hand-back (H1):** `StrobeGate().stop()` = 23 actions,
  all `handback=True`; ungated `run_sequence` sent 23/23,
  no error. PASS.
- **A FIFO move (A13-A1):** cross-filesystem `_move` of a tree
  containing a FIFO refuses before anything moves (source
  intact, destination absent, message names special file +
  nothing moved); same-filesystem FIFO move preserved via
  rename. PASS. A13-A3 sidecar wording + signing path covered
  by signing/bundle suites (zeroed sidecar neither warns nor
  blocks sign/verify). A13-A2 counter allocation NOT decided
  (the maintainer decision, below).
- **C stale renders (C13-01/02/03):** runtime bundle truth
  9.3.10-rc1 / 18.6 / 66.9 / 2.5 MB; generic superseded-token
  ban + bundle-rail pixel guard 11/11 in checker; state
  Restore unfilled, footer DISPLAY ONLY plain text, all in
  checker self-tests. PASS (PNG text beyond the bundle rail
  remains declared-words/source checked, not OCR).
- **B export (B13-4/5):** prepare.py self-audit includes
  prepare.py (sanitize tokens split-concatenated, no literal
  leak) and `framework/installer-exe/` is in EXCLUDED_DIRS;
  verified in the re-prepared export tree below (no
  installer-exe path, audit covers every file). PASS.
  B13-1/2/3 substance not closed (full personal-only, slim
  conditional) — stated above, the maintainer/upstream decisions.

## Hero artwork (design-only, reference/personal)

Unchanged from Phase 12: the maintainer-supplied PNGWing F90 lineart,
2021 LCI not pre-LCI, likeness UNVERIFIED, no redistribution
licence, design-only, gitignored derivatives, out of slim,
full and public export. Neither 9.3.10 zip contains a
hero/PNGWing entry (runtime truth `hero_entries: []`); shipped
`extras-usb/mtools-picture.png` is the motif-free Phase 13
picture (hash above), builder hash-pin-refusing any other.
Full/personal hero inclusion NOT added — the maintainer decision.

## Public export (re-prepare + audit, NO push)

`~/workspace/mdeck-github-export/prepare.py` re-run locally;
nothing pushed. Canonical pins derived from the tree read
exactly 9.3.10-rc1 slim 8,862,743 B `f00c1730…a1` / full
18,638,237 B `72e8b1f2…2b` (sidecars must match or export
refuses). Export tree: **259 files** (exact byte size
in the export's EXPORT.md; limits 2000 files / 16 MiB).
Audit: phone, Drive-link, home-path and private-key patterns
clean including prepare.py itself; VIN-like hits are the
sanitized fake only; email hits are the QNX symbol false
positive; maintainer-name hit is the MIT LICENSE line only.
No hero files/PNGs/binaries/PNGWing URLs, no
`framework/installer-exe/` path. Push remains a separate
the maintainer-gated step; re-audit before any push.

## NBT-AAD (foreign, detection-only)

Android Auto / NBT-AAD via NBTApps is foreign to MDeck:
detection/inventory only, never installed, updated, removed,
renumbered or managed, no second Android Auto path, no
HUD/cluster sender, HSFZ-only diagnostics. Synthetic
rehearsal preserved `NbtAad` + `NBTApps` byte-identical
through dry-run + install + rollback; neither bundle contains
an `nbt-aad`/`nbtapps` entry.

## Integration drift fixes (only)

1. Two bundle-suite assertions updated for the rebuilt
   canonical bundles (above). No installer/builder/framework
   logic changed at integration; `framework/installer-exe/`
   untouched.
2. Design relabel + re-render (above); historical
   `design/src/payload_resources.py` probe comment still names
   its era bundle (excluded from checker scanned set, as in
   Phase 13 fix record).
3. Docs reconciled to 9.3.10/13.0.0 truth and exact counts
   (791 + 147 = 938; signing 9; workers 1,274/980; logic
   2,839/2,663): README, CHANGELOG (new entry), delivery
   summary, roadmap (new Phase 13 section), qa-triple-check
   (new section), user-guide, installable-routes,
   signed-updates, RELEASE-RC (addendum), framework README
   (addendum), installable-routes README, signing README,
   release README. Historical sections keep era numbers,
   labelled historical/superseded. `dist/SUPERSEDED.txt` and
   `dist/dry-run-diff.txt` regenerated.

## Decisions / residuals (stated, not hidden)

- **the maintainer decisions:** A13-A2 signing counter allocation (three
  options in `docs/phase13-signing-ceremony.md`; C02 blocking,
  no key ceremony until he picks) + ceremony go; parked
  install session (slim first, staged HealthOwlFS); tune
  vendor; AirPlay GPL in/out; extras/launcher set; hero
  likeness + hero in full/personal bundle (not added);
  release signing key; QNX SDP route; RoadJet menu name;
  public export push.
- UNSIGNED bundles; authenticity = out-of-band sha256.
  Counter-state anti-downgrade memory opt-in until a key
  exists; journal checksum is integrity, not authentication.
- HealthOwlFS/ExhaustOwl load on W20204I unproven; MStrobe
  gates OFF upstream, parked discipline is the maintainer's; touch
  beyond proven key row (49/92 targets outside it), legibility/
  glare, DA2E/speed/ignition witnesses, flap variant,
  DSC_G11 DBE1, CBS/tune twin mirroring await car evidence.
  Native QNX 0/15, SDP route UNVERIFIED; clang ASan/UBSan
  unavailable on this box (plain-build parity only).
- Slim conditional / full personal-only substance (B13-1/2/3)
  not closed; cure is upstream grant / matching source /
  rebuild-from-source / dropping apps.

Nothing on car, nothing pushed, no authors contacted, NBT-AAD
untouched.
