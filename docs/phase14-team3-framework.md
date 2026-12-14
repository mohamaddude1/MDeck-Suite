# MDeck Phase 14 Team 3 — framework (signing / slim / native)

2026-12-14, PC only. Nothing installed on a car, nothing
pushed, no authors contacted, `framework/installer-exe/`
untouched, NBT-AAD foreign via NBTApps, detection-only,
untouched (byte-identical; no NBT-AAD material in any bundle
or prepared build).

**Canonical bundles unchanged 9.3.10-rc1** slim conditional
(default 260-270, 8,862,743 B, 120 entries, sha256
`f00c1730…f6a1`) + full personal-only (18,638,237 B, 215
entries, sha256 `72e8b1f2…092b`), both **UNSIGNED**;
candidate 11/11, car-proven **0/11**, MDeck-native QNX
**0/15**, overall 60-70% unchanged. No bundle rebuild, no
version bump, no real signing key — those are coordinator /
the maintainer steps. Slim narrowing below is **prepared behind a
flag** (`PHASE14_DEFAULT = False`, `--phase14-slim`,
manifest marker `phase14_slim: true`), exactly like Phase
13 was prepared before integration. Consequently
`build_bundle.verify(dist/…9.3.10…)` now reports exactly
`bundled installer.py != current installer.py (stale
bundle)` for both bundles — the prepared-state marker,
asserted in the dist-verify tests (`PHASE14-PREPARED`
comments in test_bundle, test_phase11_fix1,
test_phase12_fix1, test_phase12_fix2, test_phase12_framework,
test_phase13_framework, test_phase14_framework). Default-path
rebuild differs from canonical slim in exactly
`installer.py` + `bundle-manifest.json` + `.sha256`; every
payload/notice/INSTALL/licence entry byte-identical.

## 1. Slim conditional narrowing: iDriveDeck images from source/

Phase 13 sourced SportDeck/RoadJet/XDriveControl
manifest/DescFile from `source/` (slim packages-inference
10 → 6 files). Phase 14 measured the remaining image packs
entry by entry against the pinned clone and found the whole
pack is source-generatable:

- base frames: `source/tools/make_sportdeck.py` (182
  entries) / `source/tools/road_jet_art.py` (82);
- accent bars 65200-65220: `source/tools/paint_app_accents.py`
  + palette in `source/native/src/common/deck_accent.h`
  (21 entries, pixel-identical to canonical);
- menu preview 64802: `source/tools/menu_preview.py`
  `artwork()` (pixel-identical to canonical).

`framework/installable-routes/assets/generate_phase14_idd_images.py`
regenerates both packs deterministically (sorted, 1980,
deflate-9; two runs byte-identical) into
`assets/phase14/{SportDeck,RoadJet}_ALL_Images.zip`
(SportDeck 140,684 B/204 entries sha256 `5a4230ec…57f1d`;
RoadJet 274,039 B/104 entries sha256 `fe54ac28…66166`),
input-pinned with the generator + upstream tools (pins
133 → 142). Entry sets and PNG dims are identical to the
canonical packs (test-pinned). Pixel census vs canonical
(this host, Pillow 10.2.0): SportDeck 201/204 entries
pixel-identical (59000 is replaced by MDeck motif-free
preview art in the builder anyway; 59201/59301 differ in
4 fringe pixels each); RoadJet 35/104 pixel-identical,
69 jet/obstacle frames differ only in near-transparent
fringe pixels plus one 1-pixel obstacle edge — a Pillow
resize-version delta, not an art change, but a byte change
that needs coordinator visual QA at integration. PNG bytes
differ almost everywhere (encoder), which is why these are
regenerated packs, not copies.

Prepared builder/installer wiring (flag off by default):
`idd_files(phase14=True)` swaps in the generated packs for
SportDeck/RoadJet only (XDriveControl, full-only, unchanged);
attribution source `idd-source-generated`, licence
`MIT (iDriveDeck source/)`; row licence/provenance note/
folder notices/NOTICE/INSTALL wording switch to
"manifest/DescFile/images from source/; packages scope
inferred for lib/worker"; installer pins mirror exactly
(`phase14` variants; a crafted `phase14_slim: false`
manifest refuses even with a repaired chain hash); builder
`verify()` gates the slim inference census to exactly the
4 lib/worker files on the prepared path.

**Slim packages-inference files: 6 → 4** (lib/worker per
app; binaries still need SDP rebuild or upstream grant).
Prepared builds to /tmp only (same 9.3.10-rc1 filename, not
a release): slim 8,868,048 B/120 entries, full 18,643,584
B/215 entries, builder `verify` **0 problems both**; census
slim `idd-source 4, idd-source-generated 2,
idd:sportdeck.zip 2, idd:road-jet.zip 2, cal-carved 33`.
Installer rehearsal on prepared slim (synthetic Plugins
with foreign `NbtAad/`+`NBTApps/`): dry-run rc 0, 11 ADD
rows, UNSIGNED + conditional lines, foreign folders
untouched.

Remaining slim conditionality is unchanged in kind: carved
CalgonDD provenance (33 files, unknown delta), lib/worker
inference (4), trademark names/art beyond replaced
preview/header (app names, MStrobe M5 Competition picture,
upstream pak/image art), connector allocation unowned.
Slim stays **conditional, not clean**; full stays
personal-only. No trademark substance was removed this
phase beyond what Phase 13 did — the SportDeck generator's
background still contains upstream stripe polygons, but
59000 is replaced by motif-free MDeck art before shipping,
on both paths.

## 2. Signing readiness (no real key, UNSIGNED honest)

- `framework/signing/counter_plan.py` (new): validates
  the maintainer's written C02 counter-allocation plan before any
  keygen. `--template` prints the plan shape (stdout only,
  creates nothing); `--check` refuses a shared/missing
  sibling rule, a floor above the lower allocated counter
  (the silent sibling-downgrade trap), an unimplemented
  format-change, an undecided/unrecorded decision, unknown
  keys and out-of-bound counters. It does not decide A13-A2
  and changes no signer/installer semantics.
- `ceremony_dryrun.py` hardened: D01 stray-material scan is
  now recursive; D03 pins canonical size/sha256/entry-count
  in code (a swapped zip+sidecar pair now fails, not just a
  mismatched sidecar) and parses the sidecar exactly;
  new D13 rehearses the C02 distinct-counters option end to
  end on synthetic slim/full stand-ins (counters 2, 3 under
  one counter-state, both verify, state records the higher
  counter — why the plan needs floor/allow-downgrade).
  Checklist C02 now points at counter_plan. Dry-run report
  phase 14, checks D01-D13 all pass; throwaway key deleted,
  canonical bundles only read and still UNSIGNED, installer
  pin slots still empty (D02).

Ceremony remains ready for the maintainer and blocked on his decisions
(C01 go, C02 allocation option, C03 seed storage). Until
then authenticity is the out-of-band sha256; the sidecar
beside the zip is not out-of-band.

## 3. Native QNX blockers / porter readiness

No blocker changed status: SDP 6.5/qcc absent, framework
pair absent by design, Go absent, native 0/15, SDP
cost/entitlement UNVERIFIED (no figure invented).
`framework/release/release_core/porter_readiness.py` (new)
makes porter evidence machine-checkable before a native
build starts: `--host` probes this machine (qcc / pair dir /
Go / Pillow — correctly NOT READY here: only Pillow 10.2.0
present); `--template`/`--check` validate a porter evidence
JSON against pinned expectations (SDP 6.5 not 8.0-eval,
qcc 4.4.2 `gcc_ntoarmv7le`+`_gpp`, framework-pair hashes =
pinned W20204I (= V20153I) pair, runtime sonames
libm.so.2/libsocket.so.3/libstdc++.so.6, Go 1.27.3,
measured Python/Pillow versions) and refuse evidence that
bundles/redistributes the framework pair (link input only,
never shipped). Build order once SDP + pair legitimately
exist is unchanged from `docs/phase13-native-blockers.md`.

## Tests (exact)

- Signing suite: **19/19** (was 9: ceremony dry-run 9 with
  D13/pinned-canonical assertions + counter_plan 10).
- Bundle/installer suite: **155/155** (was 147:
  test_phase14_framework 8; dist-verify assertions moved to
  the PHASE14-PREPARED stale-only marker, input pins 142).
- Porter readiness: **6/6**
  (`framework/release/test_porter_readiness.py`).
- Prepared slim+full builds verify 0 problems; installer
  dry-run rehearsal rc 0 with foreign NBTApps/NbtAad.
- ci.sh (791) not re-run by this team: no `framework/mdeck`,
  `framework/tests`, native or installer-exe files touched;
  coordinator integration should re-run the full 938+
  (791 + 155 = 946 bundle-inclusive, signing 19, porter 6).

## Coordinator integration checklist (bump required)

1. Visual-QA the RoadJet fringe-pixel delta (contact sheet
   vs canonical) before flipping; SportDeck delta is
   4-pixel fringe + replaced preview.
2. Bump `build_bundle.VERSION` + `installer.MIN_BUNDLE_VERSION`
   together (never reuse 9.3.10-rc1); set
   `PHASE14_DEFAULT = True` (or drop the flag) and remove
   the `phase14_slim` marker handling so only Phase 14 pins
   accept.
3. Rebuild slim + full to dist, sidecars, `verify` 0
   problems both, rebuild byte-identical across
   PYTHONHASHSEEDs, synthetic install/rollback rehearsal
   with foreign NBTApps/NbtAad.
4. Revert PHASE14-PREPARED dist-verify assertions to `[]`;
   update `dist/SUPERSEDED.txt`, README/CHANGELOG/user-guide/
   installable-routes doc/design bundle-truth pins; slim
   wording moves to inference-4 (still conditional, not
   clean; full still personal-only).
5. Re-run GitHub export prepare + audit after the bump.

Residuals unchanged: UNSIGNED bundles, signing decisions
A13-A2/C01-C03 the maintainer's, HealthOwlFS W20204I load unproven,
MStrobe gates OFF, native QNX 0/15, SDP route UNVERIFIED,
273 absent, the maintainer decisions (parked session, extras/launcher,
tune vendor, AirPlay, hero, RoadJet menu name).
