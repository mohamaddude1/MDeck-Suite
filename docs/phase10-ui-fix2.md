# MDeck Phase 10 — FIX2 UI relabel (re-audit C vs 9.3.x)

2026-12-14. PC only, nothing on car, no push, dist untouched.
Screens/checker/gallery/guide relabelled from 9.2.1-rc1 truth to
9.3.x slim/full truth. During the pass the parallel bundle bumped
9.3.0-rc1 -> 9.3.1-rc1 in dist; screens (generic 9.3.x + rounded
sizes) needed no redraw, guide exact values updated to 9.3.1-rc1
(slim 8,882,741 B, full 18,658,930 B), and the new runtime checker
caught the guide drift before it was updated — the C-16 trap is
closed in practice, not just in design.

Checker: `python3 design/src/check_ui.py` -> **ALL CHECKS PASS**
(HU touch 18/18, installer 7/7, dims 26/26, contrast 36/36,
focus 25/25, state focus 99/99 +6 redirect +20 N/A, hero band PASS,
day contrast 32/32, state dims 10/10, terminology/gallery PASS,
self-test PASS), including bundle-truth line: 9.3.1-rc1 family
9.3.x, slim 8.9 MB, full 18.7 MB, default 66.9 MB (106 files),
personal-only [105, 271, 272], gateway-auto
[ExhaustOwl, HealthOwlFS], seed shipped, Strobe (parked only)
gates OFF. Screenshot-reviewed: contact sheet (all 25) + full-size
03/05/11/13/14/15/16/17/18/20/21/23/25 (before-copies
`design/rounds/p10fix2-before/`; 21 item subtexts shortened after
panel-edge overflow was seen).

## What changed

- **Checker runtime truth (C-16/C-08):** new
  `design/src/bundle_truth.py` discovers the highest slim+full pair
  in `framework/installable-routes/dist/`, reads each zip's
  `bundle-manifest.json`, derives version/family, zip/default/
  per-app/optional sizes, menu text, personal-only set,
  gateway-auto folders, exact-36 seed, strobe menu/gates, 273
  absence. `check_ui.py` cross-checks screens (generic family +
  rounded sizes), gallery, guide (exact version/filenames/byte
  counts) and render sources against it; no version/size literals
  remain in required-word tables. Negative self-tests: mutated
  family/default-size truth flags stale screens; clean vs real
  manifest passes. Slim/full defaults compared by
  connector/menu/rounded size (9.3.1 slim image-zip repacks differ
  byte-exact from full; rounded truth identical).
- **Version/sizes/slim-full (C-08/C-03):** installer rail
  "Bundle 9.3.x · slim 8.9 · full 18.7 MB" on 14-20 + states;
  14 slim-or-full choice row; 13 "9.3.x slim/full"; 15 default
  66.9 MB with corrected per-app sizes (260 9.3, 262 8.7, 263 12.7,
  265 3.1, 266 10.9, 267 12.8, 268 1.6 MB).
- **Exact-36 seed shipped (C-02/C-05):** 03/15/18/21/23 + gallery
  now "exact-36 seed shipped (units.prefs)", delete-to-re-discover
  on 23; native registry presentation still labelled concept.
  "seed next bundle / learned-skip" forbidden in checker.
- **Strobe (parked only) (C-02/C-04/C-07):** exact menu text on
  11/15/18/21/25 + gallery; gates-OFF/no-interlock warnings kept.
- **Personal-only 271/272/105 (C-03/C-13):** labelled on 05
  (Full only / Personal-only rail), 07/12/23 (extra 105), 15
  (271 2.4 MB, 272 pick-1 3.0/4.3/7.6 MB, 105 6.9 MB, 112/118
  writes 0.1 ea, "Full only + --allow-personal-only · slim =
  default only"), 14, 20 refusal.
- **Sidecar verify gate (C-13):** 14 "verify .zip.sha256 sidecar
  first / sha256sum -c … before extracting", 16 "Sidecar
  verified", 20 refusal bullet 1.
- **Gateway-auto exception (C-13):** 15 "gateway auto" (264),
  16 "Stamp gateway-ip.txt EXCEPT HealthOwlFS/ExhaustOwl keep
  auto", 17 auto exceptions, 18 "stamped gateway-ip.txt excepted;
  auto files match".
- **Guide/gallery/docs:** guide exact 9.3.1-rc1 values (derived
  from dist, hashes verified against sidecars), stale
  "still labelled 9.2.1" parenthetical replaced; gallery
  regenerated with 9.3.x truth paragraph; FIX2 superseding note
  appended to DESIGN.md / SCREEN-SPECS.md / BINDING-CONTRACTS.md
  (checker holds latest Phase-10 section + gallery to no-stale
  terms).

## Verdict vs re-audit C

- C-02/C-03/C-05/C-07 partial (9.3.0 drift): **fixed**.
- C-08/C-16 reopened: **fixed** (runtime manifest cross-check;
  proven live by the 9.3.1 bump mid-pass).
- C-13 partial: **fixed** for sidecar/personal-only/slim-full/
  gateway-auto lines.
- Remaining by design (unchanged): C-12 day renders only 01/02 +
  15 px table text; C-17 floor-size targets/03 density; native
  screens/guide/twin-bank/gated-Strobe/day palette concept until
  SDP build; hero likeness the maintainer's call; 0/11 car-proof and
  HealthOwlFS first-open pending parked session. Historical
  phase sections/docs keep original wording (checker slices to
  latest Phase-10 section); emulator_phase9/payload_resources
  sources are historical and not delivery truth.

## Final integration addendum (2026-12-14)
The interim 9.3.1-rc1 sizes above (slim 8,882,741 B / full
18,658,930 B, default 66.9 MB) were superseded by the final
FIX2 rebuild: slim **8,900,824 B** sha256 `80bd11f3...f198`,
full **18,700,554 B** sha256 `043564ef...87cd`, default
**67.0 MB** (106 files). Screens 14/15/17, layout strings,
gallery + DESIGN/SCREEN-SPECS/BINDING latest sections and the
user guide (exact bytes/hashes, conditional not 'clean') were
updated at final integration; `check_ui.py` **ALL CHECKS
PASS** against the final manifest, screenshot-reviewed
(before-copies `design/rounds/p10final-before/`). Tests
ci.sh 613 + bundle/installer 64 = 677.
