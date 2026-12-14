# MDeck Phase 12 — FINAL INTEGRATION2 (2026-12-14, PC only)

Nothing installed on the car, nothing pushed publicly, no authors
contacted, no purchases. Inputs read: all `docs/phase12-*.md`
(3 teams, 4 auditors on 9.3.3-rc1, 3 fix teams, hero-artwork
team, integration on 9.3.7-rc1, 4 re-auditors A-D, Fix2
framework/F90/UI). This doc is the Phase 12 truth; Phase 11 and
older bundle numbers elsewhere are historical, and the 9.3.7-rc1
integration section it supersedes is recorded in
`docs/qa-triple-check.md` + CHANGELOG.

## Canonical bundles (exact, re-measured at FINAL INTEGRATION2)

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| `framework/installable-routes/dist/mdeck-suite-9.3.9-rc1-slim.zip` (conditional default 260-270, not clean) | 8,931,691 B | 120 | `fe0b71a6bf40ac5d7588238cb98a2a695117d31dce90cbc22622b9901c291ea1` |
| `framework/installable-routes/dist/mdeck-suite-9.3.9-rc1.zip` (full, personal-only as a whole, do not redistribute) | 18,743,910 B | 215 | `bdcf3e7884690deed1b4731b806b81c821eca9061e4edc7830e208bd653f090b` |

Sidecars `sha256sum -c` OK both (in `dist/`), builder `verify`
0 problems both, rebuild byte-identical both at FINAL
INTEGRATION2 (slim `--groups apps` PYTHONHASHSEED=999, full
PYTHONHASHSEED=42, `cmp` clean vs dist; dist built 42/999).
Version chain this phase, never reused for new bytes: 9.3.3 ->
9.3.4 -> 9.3.5 (Team 3) -> 9.3.6 (Fix1) -> 9.3.7 (Fix3) ->
9.3.9 (Fix2 framework/F90/UI). 9.3.8-rc1 was a failed-verify
integration build (builder/installer MStrobe-note derivation
mismatch, caught by builder `verify`), never canonical,
deleted, and the version is never reused — hence 9.3.9, not
9.3.8. 9.3.7 and older are evidence only
(`dist/SUPERSEDED.txt`); the 9.3.9 installer installs exactly
9.3.9-rc1 and refuses superseded installs (verified by dry-run
refusal probes on 9.3.7 slim+full and 9.3.6 slim, exit 2;
rollback with own bundle allowed 9.3.0-9.3.7; 9.2.1 format-1
exception stated in SUPERSEDED.txt). Bundles UNSIGNED, no
release key, pin slot empty; authenticity is the out-of-band
sha256 only. Embedded `installer.py` byte-identical in slim,
full and on disk (186,354 B, sha256
`d4f03f048393c0dd47609e5ae76f4cf075f71e0ad1a8be18e4520029017aaedc`).

Synthetic rehearsal (PC copy only, `/tmp/mdeck-synth`): dry-run
diff regenerated to `dist/dry-run-diff.txt` (11 apps, KEEP
NBTApps/NbtAad), install verified, user file added to MBoost
quarantined on rollback, old marked MBoost restored
byte-for-byte, journal invalidated to `.done.json`, and both
foreign trees (nested binary, symlink, FIFO, hardlink)
byte-identical through dry-run + install + rollback.

Host RC bundle **12.0.1-rc1** (bumped, not merely repinned:
Fix2 F90 logic changed the writeops-manifest bytes, so
12.0.0-rc1 is never reused): 36,657 B, sha256
`7f36d671bee9037a476c67676f92db27cf5dd3336bd2c1c773ad338e1e132ff0`,
chain_root
`e4cd2c17bc859868c603fff99fdd226c98c6c1d9aa8f4aa794538cf149f558d2`,
65 entries, UNSIGNED, classes A=0 B=12 C=1 D=0 E=2 (built
twice across PYTHONHASHSEED=1/42, byte-identical, verify OK;
host rehearsal only, installs nothing on a car). Test pin
`framework/tests/test_phase7_rc.py` repinned to these exact
values; pipeline refuses 12.0.0-rc1 reuse.

## Percentages (denominators unblurred)

- Installable candidate: **11/11** default connectors 260-270
  in slim+full (+271 AirPlay, 272 tune x3, 274 launcher, extras
  105/112/118 full only; **273 Updates absent 0/1**).
- Car-proven as the renumbered set: **0/11 (0%)**.
- MDeck-native QNX payload: **0/15 (0%)**.
- Overall judgement **60-70%** to car-proven v1 — unchanged
  band, not raised. Basis: re-audit/Fix2 closed the remaining
  host-side installer/licence/UI/F90-logic residuals (exact
  attribution pinning incl. cal/cal-carved, per-key counter
  state + claim ordering, local-header differentials, foreign
  scan blind spots, History/CBS/tune/runner/native-edge
  fixes, LCI hero labelling) and the FLM01 map is now
  car-proven at map tier, reducing parked-session failure
  modes; cap is still 0/11 car proof, HealthOwlFS W20204I
  load unproven, SDP/native 0/15 UNVERIFIED,
  273/twin-bank/MStrobe-gates-compiled-in missing, and the maintainer
  decisions outstanding. No evidence this round changes the
  band.

## FLM01 channel map (car-proven tier only)

the maintainer remapped parked 2026-12-14 07:30 CST, symmetric both
sides FLM01_L `0x43` / FLM01_R `0x44`: DRL/ring CH1+CH10,
low beam CH2+CH3+CH9, high beam CH5+CH7, cornering CH6,
side marker CH4, CH8+CH11+CH12 nothing, and **no
front-indicator FLM channel exists** (mirror repeaters only;
that is why Boring Lights / CalgonDD MStrobe fall back to
mirror repeaters on this car). Baked into canonical
`workers.FLM01_CHANNELS` + element/channel/composed actions,
native `mw_flm_*` plans, adapter `StrobeGate.flm_element`/
`flm_channel`, profile §5.1/§5.3, `docs/flm01-test-protocol.md`,
the pinned MStrobe app note in both bundles, installer
dry-run warning and bundle INSTALL.md. Pacing/debounce baked
(>=250 ms between frame toggles per side, timeout hand-back +
1 s cooldown with backoff; host bounds, not car facts; FLM
timeouts occur toggling fast). Low beam mapped but MStrobe
still never switches dipped beam on. **Tier honesty: the map
is car-proven; upstream MStrobe execution, on-HU execution
and the renumbered set are not (0/11, native 0/15).** No
wording anywhere claims FLM front indicators.

## Verification (exact, quiescent tree, FINAL INTEGRATION2 re-run)

- `framework/ci.sh` exit 0: **750 tests** (invariants + native
  logic **2,839 total / 2,663 unique** vectors + workers
  **1,261 total / 971 unique** parity vectors, gcc/ASan+UBSan).
- Bundle/installer suite **137/137 OK** (test_bundle 16 +
  test_phase10_fix 19 + test_phase10_fix2 20 +
  test_phase10_fix2_licence 9 + test_phase11_fix1 19 +
  test_phase11_framework 16 + test_phase12_framework 15 +
  test_phase12_fix1 13 + test_phase12_fix2 10).
  **Total 750 + 137 = 887.**
- UI checker `python3 design/src/check_ui.py` exit 0:
  `RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims
  26/26, contrast 36/36, focus 25/25, state focus 99/99 (+6
  redirect, 20 N/A = 125), hero band PASS, day contrast 36/36,
  state dims 38/38, terminology/gallery PASS, grid PASS,
  focus-pixel 50/50, primary-fill/rail 56/56, font-floor PASS,
  self-test PASS)`. Design relabelled to 9.3.9-rc1 truth
  (screens 13/14-20/18-firstopen/20-foreign/13-explains +
  day variants + gallery/specs re-rendered, 13/14
  screenshot-reviewed full-size).
- Parity files counted directly: `vectors.txt` 2,839
  non-comment lines / 2,663 unique; `vectors_workers.txt`
  1,261 / 971. Duplicates remain inherited; unique counts are
  the honest coverage figure.

## Hero artwork (design-only, reference/personal)

the maintainer-supplied PNGWing F90 lineart (side/top/front/rear) is
implemented in design only: side hero on 01-launcher,
21/25 onboarding, hero-car (+ day/state variants); top/front/
rear on 11-strobe. The set depicts a **2021 LCI** car, not
the maintainer's 2019 pre-LCI, and every screen drawing it now says so
adjacent to the art (R-C12-1); likeness **UNVERIFIED**, the maintainer
judges. PNGWing terms grant **no redistribution licence**
(user-shared images, downloader bears full responsibility;
listings name no licence/rights holder;
`design/HERO-LICENCE.md`).

FINAL INTEGRATION2 verified and enforced exclusion:

- Neither 9.3.9 zip contains any hero/PNGWing entry, and no
  entry is byte-identical to any file in `design/hero-src/` or
  `design/hero-art/`. The shipped `extras-usb/mtools-picture.png`
  in both bundles is the original programmatic art (42,098 B,
  sha256
  `9bd86eb156366bca80ddd8be2272e1366d674888bc874a5d5020ad1a704f5208`),
  builder hash-pin-refusing any other picture.
- Derivative renders embedding the artwork are gitignored
  (`design/.gitignore`, R-C12-2, checker-guarded); render code
  falls back to the programmatic car when `hero-art/` is
  absent. **Full/personal bundle inclusion NOT added** — the maintainer's
  decision, accepting the at-own-risk terms.

## Public export (prepare rerun, local audit, NO push)

`~/workspace/mdeck-github-export/prepare.py` re-run locally;
nothing pushed. Canonical pins are derived from the tree and
now read exactly 9.3.9-rc1 slim 8,931,691 B `fe0b71a6…ea1` /
full 18,743,910 B `bdcf3e78…090b` (sidecars must match or
export refuses). Export tree: **246 files** (exact byte size in the export's EXPORT.md;
limits 2000 files / 16 MiB). Audit: phone, Drive-link,
home-path and private-key patterns clean; VIN-like hits are the
sanitized fake `WBS00000000000000` only; email hits are the
`getpeername@libsocket.so.2` QNX symbol false positive;
maintainer-name hit is the MIT LICENSE copyright line only.
Hero: **no hero files, no PNGs/binaries, no byte-identical
hero content, no PNGWing URLs** in the export tree (prose/code mentions of PNGWing/hero-src/hero-art/HERO-LICENCE
remain in docs/design-source stating the exclusion — mentions,
not artwork). Two prepare fixes at FINAL INTEGRATION2:
`docs/phase12-hero-artwork.md` excluded (it names direct
PNGWing source URLs/hashes, same class as HERO-LICENCE/
NOTICES), and the MIT LICENSE is now generated by prepare.py
so a rerun (which rebuilds the export tree from scratch)
cannot delete it; THIRD-PARTY-NOTICES licence wording
corrected to MIT-chosen. Push remains a separate the maintainer-gated
step; re-audit before any push.

## NBT-AAD (foreign, detection-only)

Android Auto / NBT-AAD is installed via **NBTApps** and is
foreign to MDeck. Everywhere current it is detection/inventory
only: MDeck never installs, updates, removes, renumbers or
manages NBT-AAD/NBTApps/Android Auto, ships no second Android
Auto path and no HUD/cluster sender, diagnostics HSFZ-only.
Regression tests + the FINAL INTEGRATION2 synthetic rehearsal
preserve `NbtAad` + `NBTApps` folders byte-identical through
install + rollback; neither bundle contains an
`nbt-aad`/`nbtapps` entry.

## Integration drift fixes (only)

1. Version bump 9.3.7 -> 9.3.9 (9.3.8 failed-verify, above):
   builder/installer/signing version pins, MStrobe app note
   (FLM01 map) in installer + builder derivations, dry-run
   warning, bundle INSTALL.md, all current-version test pins
   (synthetic newer bumped to 9.3.10-rc1), host RC
   12.0.0 -> 12.0.1 + test repin + pipeline reuse refusal.
2. `test_phase12_fix2.test_exact_attribution_pinning` still
   expected the pre-integration stale-embedded-installer
   verify problem; updated to `verify == []` post-rebuild.
   Bundle suite first FINAL INTEGRATION2 run: 137 ran, that
   1 failure; re-run 137/137.
3. Top-doc relabel to 9.3.9/12.0.1 truth/counts (750 + 137 =
   887; workers 1,261/971; logic 2,839/2,663): README,
   CHANGELOG (new entry, 9.3.7 entry historical),
   `docs/roadmap.md`, `docs/delivery-summary.md`,
   `docs/user-guide.md`, `docs/installable-routes.md`,
   `docs/signed-updates.md`, `framework/RELEASE-RC.md`
   (FINAL INTEGRATION2 addendum; 12.0.0 addendum historical),
   `framework/release/README.md`, `framework/README.md`,
   `framework/installable-routes/README.md`,
   `framework/signing/README.md`, `framework/native/README.md`,
   design bundle-truth sources/docs + re-renders.
   Historical sections keep their era numbers, labelled
   historical/superseded. `dist/SUPERSEDED.txt` and
   `dist/dry-run-diff.txt` regenerated.
4. Export prepare fixes above (hero doc excluded, LICENSE
   generated). No push.

## Residuals (stated, not hidden)

- B12-1/2/3 substance not closed: full is personal-only
  (MCodes private DTC titles, tune private-build binaries,
  AirPlay GPL corresponding-source mismatch); slim stays
  conditional, never clean (iDriveDeck packages licence
  inference, carved private-build provenance, trademark
  names/art/motif). Cure is upstream grant / matching source /
  rebuild-from-source / dropping apps — the maintainer/upstream decisions.
- UNSIGNED bundles; authenticity = out-of-band sha256.
  Counter-state anti-downgrade memory remains opt-in until a
  release key exists (loud warning when unused); journal
  checksum is integrity, not authentication (backup dir
  trusted). Synthetic-name bundles skip exact label pinning
  by design, now CLI-gated behind `--allow-synthetic-bundle`.
- HealthOwlFS/ExhaustOwl load on W20204I unproven (staged
  restart is the proof); MStrobe gates OFF upstream, parked
  discipline is the maintainer's; touch beyond the proven key row
  (49/92 targets outside it), rendered legibility/glare,
  DA2E/speed/ignition/engine witnesses, flap/DSC_G11,
  twin CBS/tune mirroring all await car evidence. FLM pacing
  values are host bounds to verify parked. Native
  History/CBS sequences are Python-canonical, not ported to
  C; native QNX 0/15, SDP route UNVERIFIED; clang
  ASan/UBSan unavailable on this box (plain-build parity only).
- the maintainer decisions: parked install session (slim first, staged
  HealthOwlFS), extras/launcher set, tune vendor, AirPlay
  in/out, hero likeness + hero art in full/personal bundle
  (not added), release signing key, QNX SDP route, public
  export push.

Nothing on car, nothing pushed, no authors contacted, NBT-AAD
untouched.
