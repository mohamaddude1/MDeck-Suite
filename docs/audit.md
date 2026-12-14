# Team A audit — CalgonDD Custom-ID6-Apps vs iDriveDeck

Date: 2026-12-13 (CST), local work only in `~/workspace/id6-f90-suite/`.
Target car context (from coordinator, not re-verified here): 2019 BMW M5 F90
pre-LCI, G30/S15A, HU_NBT2 iDrive 6, `NBTevo_W20204I`, 1440×540, twin-DME
S63 at 0x12/0x13, 36 ECUs; CalgonDD apps, Sq00ky NBT-AAD v1.9.131 and
iDriveDeck already proven/installed on that car. Nothing was installed on a
car, pushed, or sent to either author. No VIN/personal data and no BMW
proprietary binaries are in this report (framework SHA-256 hashes only,
copied from the repos).

## 0. Method and a hard limitation

Both repos were cloned (depth 50) into `repos/`:

- `repos/Custom-ID6-Apps` from https://github.com/CalgonDD/Custom-ID6-Apps
- `repos/iDriveDeck` from https://github.com/inotbarnacle/iDriveDeck

**Execution-risk flag:** the runtime flagged both clone results as untrusted
content that can run code during ordinary processing. Under that notice I
did **not** run, build, test, import, extract or source anything from either
clone, and did not run git/package-manager commands inside them. The audit
below is plain-text reading only (file listings, README/LICENSE/docs, source
text, manifest XML, `.git/HEAD`, `.git/logs/HEAD`, `.git/refs/**` read as
text). Consequences:

- Commit **dates** could not be read with `git log` (barred) — flagged
  unverified below. Clone time and tag↔hash equivalence are from ref files.
- **No build was attempted.** Section 7 lists the exact toolchain blockers
  found by inspection; actually compiling either tree needs the maintainer's explicit
  go-ahead to process the flagged clones, plus the missing toolchains.
- Zip payloads in the clones (`packages/*.zip`, `*_ALL_Texts.zip`,
  AirPlay receiver source zip) were **not** opened/extracted.

## 1. Pinned revisions

| | CalgonDD Custom-ID6-Apps | iDriveDeck |
|---|---|---|
| HEAD (`main`, from `.git/refs/heads/main`) | `e1c34a205814dad13483cc8c7801a9c4a988178c` | `9c947a55efd6a197d061fc9aa2828380d62a6ebb` |
| Tag at HEAD | `v1.8.9` points at exactly this hash (`.git/refs/tags/v1.8.9`) | none; newest tag `installer-v0.7.20` = `ce31e123ec4a20b44a8579f2da3d5a0af8463de1`, i.e. HEAD is not the v0.7.20 tag |
| Version claimed in tree | root README app list matches v1.8.x; no version constant found in installer Go code | `README.md`/`Installer.md`/`CHANGELOG.md` all say installer **v0.7.20** (so HEAD docs describe v0.7.20, but HEAD ≠ that tag — treat as post-0.7.20 main, unverified) |
| Commit date | unverified (see §0); cloned 2026-12-13 ~20:44 CST | unverified (see §0); cloned 2026-12-13 ~20:45 CST |
| Size (excl. `.git`) | 1,329 files, ~199 MB (incl. screenshots, vendored Go deps) | 599 files, ~30 MB (incl. `packages/` zips ~12.9 MB) |
| Licence file(s) | `LICENSE` (root) **and** `source/LICENSE`, both MIT (see §6) | **no root LICENSE**; `source/LICENSE` MIT, `source/entrynav/LICENSE` MIT (see §6) |

Other tags present locally: CalgonDD `v1.4.0`…`v1.8.9` plus
`test-mshift-gear-33`; iDriveDeck `installer-v0.7.0`…`installer-v0.7.20`
(gaps: no 0.7.7–0.7.17 tags in the clone).

## 2. App inventory

### 2.1 CalgonDD (15 installer entries)

Source of truth: `source/install.go` `var apps` (lines 1182–1225), matching
`source/native/plugin/*.manifest` (16 manifests; MTools appears twice —
`plugin/` and `native/mtools/package/`, same connector 247) and root
`README.md` table. Note `source/README.md` is stale ("ten native apps",
omits BM3/MGFlasher/MHybrid/SaveDiag).

| App | Connector | Worker (QNX) | Notes |
|---|---|---|---|
| MBoost | 224 | `mboost-collector-qnx` + `dash-screen-qnx` | 9 gauges, 31 signals, alerts |
| MHDLive | 225 | `mhdlive-qnx` | MHD maps/exhaust/cooling, Classic/V2 |
| MShift | 226 | `mshift-qnx` | shift light 5,500–7,000 rpm |
| MTemps | 227 | `mtemp-qnx` | oil/coolant/gearbox warm-up |
| MLaunch | 228 | `mlaunch-qnx` | accel timer, records |
| MStrobe | 243 | `mstrobe-qnx` | light patterns, **no Park/speed check**, FEM+REM tested, BDC/FRM3 untested |
| MHybrid | 244 | `mhybrid-qnx` | PHEV battery, read-only, untested on car |
| SaveDiag | 246 | `savediag-snapshot.sh` | on-car diagnostics snapshot, untested |
| MTools | 247 | `mtools-snow-qnx` (+picture/accent tools) | snow/rain/meteor, car picture, accent colour, restart |
| Airplay | 248 | `airplay-receiver-qnx` (**GPL-3**, §6) | iPhone mirroring, needs wireless CarPlay |
| MApps | 249 | five workers + `mapps-screen-qnx` | MShift+MBoost+MTemps+MLaunch+MStrobe in one; mutually exclusive with the five |
| MService | 250 | `mservice-qnx` | service-history add/delete/restore |
| BM3 | 251 | `bm3-qnx` | bootmod3 CustomROM, untested, tune-confirmation gated |
| MGFlasher | 252 | `mgflasher-qnx` | MG Flasher 7.3–7.3.4, untested, gated |
| MCodes | 105 | `mcodes-qnx` | fault read/clear, battery, exhaust flap |

BM3/MGFlasher are mutually exclusive (`tuneApps`, install.go:1232–1252) and
excluded from "Install everything".

### 2.2 iDriveDeck (standard + full-screen + EntryNav2 + projection)

Standard NBT Evo menus: `source/tools/desktop-installer/install.go`
`var apps` (283–299) + `wired.go` + `carplay.go`/`projection.go`;
manifests in `source/native/manifests/`:

BoostDeck (100), EngineCodes (102), MhdMaps/MHD+ Suite (103), ShiftDeck
(104), Bootmod3Suite (111), XDriveControl (112), WarmDeck (115),
MgFlasher (116), HybridDeck (117), LaunchDeck (120), DPFDeck (123),
BEAMer (218), RoadJet (217), DeckAppearance/iDrive Appearance (243),
SportDeck (244), WiredCarPlay (245, `wired.go:11`). Plus, installed via
separate paths in the same installer: **CarPlayDeck** (CarPlay Advanced
settings/HUD nav, `carplay.go`) and **Wired Android Auto** (via the
NBTApps agent, `projection.go`, README) — neither has a manifest in
`source/native/manifests/`.

Full-screen bundle (`fullscreenApps` + `fullscreenCompanions`, install.go
301–321; generated manifests in `source/fullscreen/native/generated/`):
ID6LibraryLab (229, also registers **ID6 App Updates** for signed USB
updates), ID6FullBoostDeck 231, ShiftDeck 232, MhdMaps 233, EngineCodes
234, RoadJet 235, BEAMer 236, LaunchDeck 237, WarmDeck 238,
Bootmod3Suite 239, MgFlasher 240, XDriveControl 241, HybridDeck 242,
SportDeck 246, DPFDeck 247, DeckAppearance 248.

EntryNav2 (early beta, **not relevant to the F90**): 12 menus in
`source/entrynav/plugin/` (BoostDeck 100, EngineCodes 102, Bm3Maps 103,
ShiftDeck 104, MhdMaps 105, XDriveControl 112, WarmDeck 115, MgFlasher
116, HybridDeck 117, LaunchDeck 120, RoadJet 217, BEAMer 218).

Retired: HUD Gauges (excluded since v0.7.18, CHANGELOG; still mentioned in
older docs). `packages/` holds 14 prebuilt app zips + Trio Collector
(Windows/macOS) — contents not inspected (§0).

## 3. Architecture (they are forks of one lineage)

CalgonDD README Credits: "iDriveDeck … is the original project this one
started from; parts of its code are used under its MIT licence."
iDriveDeck in turn bundles CalgonDD's licence in
`source/third-party/CalgonDD-Custom-ID6-Apps-LICENSE.txt`. The trees share
file names and design throughout (`collector.c`, `diag_link.c`,
`diagnostic_lease.h`, `gauge_core.c`, `boost_signals.def`, `fileops.c`,
Go installer with embedded payload, identical `installer-profiles.json`).

Common architecture, both:

- **HMI plugin (C++)**: one `bmw::PluginApp` subclass per app
  (CalgonDD `source/native/src/*.cpp`; iDriveDeck
  `source/native/src/plugins/*.cpp`), registered by an XML **manifest**
  (`<plugin><name>…<type>App</type><file>{pluginDir}/Name</file>`, Etch
  `pluginAppConnector` with a numeric **connector ID**, `autoStart yes`,
  DescFile/ImageDBFile[/TextDBFile] parameters — e.g.
  `Custom-ID6-Apps/source/native/plugin/MBoost.manifest`,
  `iDriveDeck/source/native/manifests/BoostDeck.manifest`). Menu position
  is `applicationWeight` in the app XML: iDriveDeck standard 206–221,
  CalgonDD 224–237, iDriveDeck full-screen 238–252 — deliberately
  non-overlapping so both sets can coexist in My Vehicle
  (`Custom-ID6-Apps/source/native/tests/test_upstream_ports.py`).
  Installed location: `/var/opt/hmi/data/ID5/Plugins/<App>/`.
- **Native C worker/collector per app** (`*-qnx` executables; CalgonDD
  `source/native/src/collector.c` multi-mode + per-app `*_worker.c`;
  iDriveDeck `source/native/src/workers/*_worker.c`). The plugin spawns the
  worker; they talk over loopback UDP ports (42860s–42910s range) with
  framed state (`drive_frame.h`, `warm_frame.h`, …). CalgonDD additionally
  has a shared full-screen renderer `dash-screen-qnx` + `*_screen.pak`
  picture packs (QNX Screen window over iDrive, route credited to
  NBT-AAD); iDriveDeck full-screen has its own renderer in
  `source/fullscreen/native/src/` (`fullscreen.c`, `surface_draw.c`,
  `layer_manager.c`) shared via the `ID6LibraryLab` folder.
- **Diagnostics**: HSFZ to the ZGW gateway, TCP 6801, UDS
  (`22` DID reads, OBD Mode 01 fallbacks, `19 02` faults, `14` clear).
  Gateway discovery: saved/shared `gateway-ip.txt`
  (`/var/opt/hmi/data/ID5/gateway-ip.txt`), reference 169.254.21.3,
  link-local HSFZ rediscovery. **MOST/DSI tunnel fallback** when ENET/HSFZ
  is unreachable (`diag_link.c`, `most_link.c`, `dsi_client.c`;
  iDriveDeck `source/docs/MOST.md`): reaches the DME reliably, other ECUs
  largely unverified; some writes (BM3 burbles, xDrive) are HSFZ-only.
- **Gateway lease/lock**: identical protocol both sides — a loopback UDP
  bind on **127.0.0.1:42861** is the mutex; a waiter sends a 1-byte
  "waiting" datagram, holder yields after a 500 ms lease / 140 ms minimum
  (`diagnostic_lease.h` in both trees; only `DIAGNOSTIC_YIELD_MS` differs:
  CalgonDD 350 vs iDriveDeck EntryNav 165). CalgonDD's
  `test_upstream_ports.py` explicitly keeps 42861 shared "so their gateway
  turns are ordered across both" and asserts no other loopback port
  collides with iDriveDeck v0.7.20's set. **This is the single best
  coexistence feature in either tree — a merged suite must keep it.**
- **Signals/DIDs**: reference set is Gen-1 B58 (iDriveDeck
  `source/docs/SIGNALS.md`: boost `4205/4201`, AFR `5889`, timing `4A49`,
  intake `580F`, EGS temp `DA12`, rail `56D7`, oil pressure `586F`,
  coolant `4300`/OBD `01 05`, RPM/speed/oil-temp/voltage OBD). Both have
  per-engine signal tables now (iDriveDeck
  `source/native/src/common/dme_signal_table.h`, `egs_signal_table.h`,
  `f150_table.h`; CalgonDD `engine_family.h`, `boost_signals.def`,
  `gearbox_temp.h`). iDriveDeck's `f150_table.h` already knows the F90:
  `{0x13, 0x0F2460, "DME8FF_L"} /* DME F90 */` and `dme8ff_l/r` DID rows;
  CalgonDD's `cbs.h` knows `DME8FF_R` indexes. Neither tree has a general
  36-ECU registry (see §5).
- **Languages**: C (workers), C++ (plugins, C++98-era QNX GCC 4.4.2),
  Python 3 + Pillow (resource/art generators, host tests), Go (desktop
  installers, `go 1.27.3` in both `go.mod`s), HTML/CSS/JS (installer UI),
  shell (on-car transaction scripts generated by Go; SaveDiag snapshot).
- **Tests**: extensive host tests both sides (CalgonDD: Go tests in
  `source/*_test.go`, C/C++/Python in `source/native/tests/` incl. fake
  DME/DSI/MOST simulators; iDriveDeck: `source/native/tests/`, installer
  Go tests). Not run here (§0).

Differences that matter for a merge:

- CalgonDD: Windows-only installer (WebView2 window, `source/main.go`,
  vendored `go-webview2`/`go-winloader`), user types the SSH root
  password, Pull diagnostics, accent colour/car-picture/snow in MTools,
  AirPlay, MService, SaveDiag, MApps bundle, i18n (11 locales in
  `source/web/i18n/`).
- iDriveDeck: macOS (universal, ad-hoc signed) + Windows x64/ARM64
  installer (browser UI on loopback with a random URL prefix,
  `source/tools/desktop-installer/main.go`), EntryNav2 support,
  Wired CarPlay/Android Auto/CarPlayDeck, xDrive, SportDeck, DPFDeck,
  signed USB updates, Trio Collector. Its installer embeds a **default SSH
  password** for NBT Evo (value redacted here; `install.go` sshConnect)
  whereas CalgonDD asks the user — a merged installer should follow
  CalgonDD's approach and not ship a credential.
- Fault scope: **both are DME-only at HEAD.** iDriveDeck EngineCodes reads
  0x12 only. CalgonDD MCodes has multi-module infrastructure
  (`read_module()`, module-name table incl. `0x13 "DME 2"`, gateway-list
  scan in comments) but `main()` fixes `list[0]=0x12; count=1`
  (`collector.c` ~line 823) and clear is DME-only by design
  (`clear_dme()`). So the maintainer's 36-ECU full-scan (issue #34) is **not** in
  either tree yet; CalgonDD is closer (scan loop, `19 02 0C` + `22 20 00`,
  trace files, 55 s/90 s job deadlines, MOST any-ECU attempt).

## 4. Installer mechanics, backup, uninstall

Both installers are Go, embed the QNX payload (`//go:embed payload`;
CalgonDD `source/payload/` is empty in git — "Generated locally";
iDriveDeck payload staged from `packages/` + release archive,
`stage-payload.py`), connect over wired ENET, enable/check temporary SSH
(external unlock tool, e.g. Bavarian SSH Client), verify SSH host-key
fingerprint with the user, check firmware (see §5), stage files over SSH,
read back/verify hashes, then publish by rename inside a **transaction
backup folder** on the car, under an **install lock directory**:

- CalgonDD: lock `/var/opt/hmi/data/ID5/AppInstaller-install-lock`,
  backups `AppInstaller-Backup-<16 hex>` (`source/install.go:28-36`),
  file-ops helper `appinstaller-fileops`; recovery/inspection of stale
  locks, "Clear lock and install", backup retention/pruning, Delete
  backups, Pull diagnostics (read-only), optional explicit remount-rw.
  Uninstall moves selected/all plugin folders into a fresh transaction
  backup (nothing deleted outright), releases MCodes flap and restores
  MTools factory picture/accent first, keeps MService copies/settings.
- iDriveDeck: lock `…/GaugeDeck-install-lock`, helper `gaugedeck-fileops`
  (different names — the two installers do **not** lock against each
  other; running both at once is unguarded). Install **backs up and
  removes previously managed menus outside the new selection**
  (`replacedMenuBackups()`, install.go:331-355; README: "Select every app
  you want to keep"), including retiring standard menus when full-screen
  is chosen. Uninstall is the same locked rename transaction; restore =
  move the intact folder back and restart iDrive (AgentReadMe.md).
- Neither installer touches the other's apps **except** via connector-ID
  refusal (CalgonDD `checkConnectors`, selected apps only) — see §8 for
  the collisions that now exist.
- Signing: iDriveDeck macOS app is ad-hoc signed (desktop-installer
  README); no evidence of Windows code-signing or notarisation in either
  tree (unverified for release binaries — see §9). iDriveDeck USB update
  packages are signature-checked on-car (OpenSSL, `fullscreen/README.md`).

## 5. Firmware gating and the F90 (`NBTevo_W20204I`, 1440×540)

- Both use the **identical** `installer-profiles.json` (26 entries;
  CalgonDD `source/installer-profiles.json`, iDriveDeck
  `source/docs/installer-profiles.json` + embedded copy): firmware label →
  SHA-256 pair of `libAppFramework.A.so` / `libCoreFramework.A.so`.
  Acceptance is by **exact framework-pair match**, whatever label the car
  reports; `NBTevo_J16383I` is `capture_only` (recognised, not installed).
  CalgonDD refuses unrecognised firmware outright; iDriveDeck additionally
  offers unverified firmware as "early beta" and EntryNav2 fallbacks.
- **`NBTevo_W20204I` is present in both**, mapped to the same pair as
  `NBTevo_V20153I` (app `085b7f2a…c67`, core `56705e56…cb2` — full hashes
  in the JSON). iDriveDeck `source/docs/COMPATIBILITY.md` records the
  evidence: "Both frameworks match V20153I… maintainer reported
  BoostDeck, ShiftDeck and Engine Fault Codes working on an F90" and its
  installer test asserts W20204I reuses the V20153I pair. CalgonDD's
  `install_test.go:261` asserts the same equality and 26 profiles.
  So on the maintainer's car both installers should pass Check compatibility —
  **provided the live framework hashes match** (not verified here; that
  needs the car/installer).
- Display: CalgonDD supports 800×480 / 1280×480 / 1440×540 (user picks,
  installer verifies against LayerManager, `source/display.go`);
  iDriveDeck detects 800×480, 960×480, 1280×480, **1440×540**, 1920×720
  and stages the matching layout. F90's 1440×540 is covered by both.
- Caveats for this car: CalgonDD apps were car-tested only on F22
  M240i `V20153I` / M235i `N18092L` (README); BM3/MGFlasher/MHybrid/
  SaveDiag and BDC/FRM3 MStrobe are explicitly untested — the F90 has a
  BDC (0x40), so MStrobe lamp codes are the untested path. MCodes flap
  commands for S63TU/DME8 are untested (only B58 tested), though twin-DME
  0x13 flap handling exists in code/tests (`collector.c` flap paths,
  `tests/test_mcodes.py` twin cases). iDriveDeck xDrive switching is
  **not** enabled for G30 DSC_G11/LMV 0F2180 (status only, pending a
  verified Park signal, COMPATIBILITY.md) — relevant because the F90 is
  G30-platform; do not assume xDrive works on the maintainer's car.

## 6. Licence and mergeability

**Core code: mergeable.** Both projects are MIT:

- CalgonDD root `LICENSE`: "MIT License / Copyright (c) 2026 CalgonDD /
  Copyright (c) 2026 ID6 Apps contributors (iDriveDeck, …) / Copyright
  (c) 2026 cauliflowermossgrape / Copyright (c) 2026 小白151
  (GitHub: JackieZ123430), Chinese translation" + standard MIT grant
  (use/copy/modify/merge/publish/distribute/sublicense/sell, keep notices,
  as-is). `source/LICENSE` is the same grant with the contributors listed
  as "Portions … based on earlier MIT-licensed work".
- iDriveDeck `source/LICENSE` (and `source/entrynav/LICENSE`): "MIT
  License / Copyright (c) 2026 ID6 Apps contributors" + standard grant.
  **Gap:** there is **no root-level LICENSE**, so root material outside
  `source/` (README, Installer.md, images/, and the prebuilt
  `packages/*.zip` binaries) has no explicit licence grant in-tree —
  strictly, all-rights-reserved for those files until clarified, even
  though the source they were built from is MIT and the README invites
  download/use. A merged suite should rebuild from `source/` rather than
  redistributing `packages/*.zip`, or get the root licence clarified.
  (GitHub's licence detector likewise sees no root licence — consistent
  with the missing file; not independently relied on here.)

Obligations/implications for a merged, redistributed suite:

1. **Attribution**: keep all MIT copyright + permission notices (CalgonDD,
   ID6 Apps contributors, cauliflowermossgrape, JackieZ123430 translation,
   plus per-component notices below) in every copy/substantial portion.
   No copyleft from the MIT core; the merged suite may be MIT (or other)
   for its own code.
2. **GPL-3 AirPlay receiver** (CalgonDD): `airplay-receiver-qnx` is a
   separate program built from UxPlay 1.73.7 + OpenSSL 1.1.1w +
   libplist 2.8.1; complete source in
   `source/third-party/AirPlay-receiver-source.zip` (not opened, §0),
   licences alongside (`AirPlay-receiver-UxPlay-GPL-3.0-LICENSE`,
   `libplist-2.8.1-LGPL-2.1-LICENSE`, `OpenSSL-1.1.1w-LICENSE`,
   `llhttp-MIT-LICENSE`). Keep it a separate program (mere aggregation),
   ship its source + GPL/LGPL notices with any binary, and do not link
   GPL code into the MIT plugins/installer — that would copyleft the
   combined work. Dropping AirPlay removes this entirely.
3. **PolyForm Noncommercial 1.0.0** (both): NBT-AAD-derived header/notices
   (CalgonDD `source/third-party/NBT-AAD-*`; iDriveDeck
   `source/fullscreen/native/sdk/NBT-AAD-LICENSE.md`,
   `source/tools/desktop-installer/Licenses/NBT-AAD-*`) and iDriveDeck's
   CarPlayDeck/Wired-CarPlay parts (`Licenses/CarPlayDeck-NOTICE.txt`:
   PolyForm, with Mapbox ISC/CC0 glyph parts). Noncommercial only:
   personal/hobby use and noncommercial redistribution with the Required
   Notice are fine; **selling** the suite or using it in a commercial
   product/service is not, for those parts. the maintainer's personal F90 use is
   squarely noncommercial; a public release must carry the notices and
   must not be commercialised without separate licences. Note the maintainer also
   runs NBT-AAD itself — coexistence, not code merging, is the issue there.
4. **Other notices to carry**: idrive7-apps MIT (BM3/MGFlasher protocol
   lineage: ezl0l → cauliflowermossgrape → iDriveDeck → CalgonDD,
   `BM3-MGFlasher-NOTICE.txt`), go-webview2 MIT / go-winloader ISC,
   Go/x-crypto/x-sys BSD-style, Barlow Condensed OFL
   (`source/fullscreen/native/fonts/OFL.txt`), EntryNav MIT copies in
   installer templates. Trademarks (bootmod3, MG Flasher, BMW, CarPlay)
   are nominative only — keep the "unofficial, not endorsed" wording.
5. **No-licence = all rights reserved** applies only to: iDriveDeck root
   files/packages (above), any BMW framework/runtime libraries (not in
   either repo; must never be redistributed — both BUILD docs say so),
   QNX SDP (licensed toolchain), and release payload binaries whose
   licence is only implied. The merged project must keep private link
   inputs (frameworks, `libscreen`, QNX OpenSSL) out of any public repo.

This is an engineering summary, not legal advice.

## 7. Build system and build attempt on this box

Build systems: Make + shell + Python generators for QNX ARM payloads
(CalgonDD `source/native/Makefile`, `build.sh`, `source/tools/build_native.py`,
`stage_payload.py`, `build_release.py`; iDriveDeck `source/native/Makefile`,
`build.sh`, `source/fullscreen/native/build*.sh`,
`source/tools/desktop-installer/build-release.sh`, `stage-payload.py`),
Go for installers, host test suites in C/C++/Python/Go/Node.

**No build was run** (§0 flag). Toolchain inventory on this Linux box
(checked 2026-12-13): gcc/g++ 13.3.0, clang 23.1.8, cmake 3.28.3,
make 4.3, Python 3.12.3 with Pillow 10.2.0, Node v24.22.1 present.
**Blockers, exact:**

1. **No Go** (`go: command not found`); both installers require Go 1.27.3
   (`go.mod`). Installing Go is a small toolchain, but compiling the
   flagged clones still needs the maintainer's go-ahead (§0).
2. **No QNX SDP 6.5** (no `qcc`, no `~/qnx*`/`/opt/qnx*`): native payloads
   require licensed QNX SDP 6.5, ARM GCC 4.4.2
   (`qcc -V4.4.2,gcc_ntoarmv7le`) — a large, licence-gated toolchain;
   iDriveDeck `source/docs/BUILD.md` details obtaining it legitimately
   (30-day SDP 8.0 eval does **not** cover 6.5). Not installed, per task.
3. **No BMW framework link inputs** (`libAppFramework.A.so`,
   `libCoreFramework.A.so`, plus runtime `libm/libsocket/libstdc++`, and
   `libscreen.so.1` + QNX OpenSSL for iDriveDeck full-screen/USB updater):
   proprietary, deliberately absent from both repos; must come from an
   authorised head unit capture and stay private. Without them the QNX
   plugins cannot link even with QNX installed.
4. CalgonDD release payload is not in git (`source/payload/` empty;
   built apps ship in release zips), and its installer is Windows/WebView2
   (cross-building the Go part may work, the WebView2 window won't run
   here). iDriveDeck installer builds on macOS/Windows; EntryNav2 needs
   an ARM hard-float Linux sysroot.
5. Host tests are the only thing buildable here in principle
   (`make -C native test`, Python unittests; Go tests need Go) — still
   barred by §0 until the maintainer approves processing the clones.

Practical route: host tests + installer UI work on this box (after
approval + Go install); QNX payload builds need a licensed SDP 6.5 host
(Windows or Linux) with private framework inputs, or reuse of release
payload binaries (licence caveat §6.5).

## 8. Merge/coexistence hazards found

1. **Connector-ID collisions at current HEADs.** CalgonDD's
   `source/coexist_test.go` only excludes iDriveDeck IDs up to 242
   (v0.7.19/0.7.20-source list dated 2026-12-09). iDriveDeck HEAD now
   also uses 243/244/245/246/247/248, colliding with CalgonDD:
   243 MStrobe ↔ DeckAppearance, 244 MHybrid ↔ SportDeck,
   246 SaveDiag ↔ ID6FullSportDeck, 247 MTools ↔ ID6FullDPFDeck,
   248 Airplay ↔ ID6FullDeckAppearance. (245 WiredCarPlay is free on the
   CalgonDD side.) Installing both current sets in full will be refused
   for the colliding selected apps / clash in Etch registration. A merged
   suite must renumber one side (manifest + installer `apps` table +
   tests) — renumbering breaks upgrade/backup matching for existing
   installs, so do it once, in the merged installer, with migration.
2. **Different install locks** (`AppInstaller-` vs `GaugeDeck-`) and
   backup prefixes: installers don't exclude each other; iDriveDeck
   install removes its managed menus not selected (could remove apps a
   merged/CalgonDD install just placed if names overlap — they don't
   currently, except conceptually duplicate functions).
3. **Duplicate functions** to dedupe in one UI: gauges (MBoost/BoostDeck),
   shift (MShift/ShiftDeck), temps (MTemps/WarmDeck), launch
   (MLaunch/LaunchDeck), faults (MCodes/EngineCodes), MHD (MHDLive/
   MhdMaps), BM3, MGFlasher, hybrid (MHybrid/HybridDeck), lights
   (MStrobe/BEAMer — note BEAMer has an 8 km/h cutoff, MStrobe has none),
   appearance/snow (MTools/DeckAppearance — both rewrite accent/snow;
   running both accent systems is asking for a fight), restart iDrive.
   Unique to CalgonDD: AirPlay, MService, SaveDiag, MApps, car picture.
   Unique to iDriveDeck: xDrive (not F90-enabled), SportDeck, DPFDeck,
   RoadJet, Wired CarPlay/AA, CarPlayDeck, USB updates, EntryNav2.
4. **Shared lease 42861 and non-overlapping weights/ports** (§3) are
   already engineered for coexistence — keep them; re-audit ports after
   any renumbering (AirPlay receiver ports 42879/42880 are explicitly
   unchecked in CalgonDD's port test).
5. **NBT-AAD coexistence**: both renderers use the QNX Screen/
   LayerManager route credited to NBT-AAD; neither tree contains
   NBT-AAD's Android Auto. Nothing in either installer manages NBT-AAD
   folders (unverified against a car with NBT-AAD + both suites); the
   merged installer should inventory and leave foreign plugins untouched
   (both already refuse/skip unknown folders in places — verify per app).
6. Stale docs to not trust: CalgonDD `source/README.md` app count,
   `mcodes.cpp` "every module" header, iDriveDeck CHANGELOG duplicate
   `## v0.7.20` headings, HUD Gauges references.

## 9. Installer binaries from the maintainer (Drive) — static inspection

Both installers arrived in Drive at 20:48 CST and were downloaded to
`inputs/` and inspected **statically only** (zip listing/extraction of the
outer zip, `file`, SHA-256, PE header parse, string/manifest carving from
the Go binaries). Neither Windows exe was executed.

| | iDriveDeck | CalgonDD |
|---|---|---|
| File | `inputs/ID6Apps-Installer-v0.7.20-Windows.zip` | `inputs/ID6-App-Installer-Windows-x64.zip` |
| Size | 86,995,118 B | 30,485,168 B |
| SHA-256 (verified here, twice for iDriveDeck) | `6b19b0afdfc7319646a50295ac20c9b82a07d38b925e7687ad12a3819f837ab8` | `a307e1821de70ba6c8d912ac7e214468b7720bfd7f850e515f882484738cd6b6` |
| Entries | 16: `x64/`+`arm64/` `ID6AppsInstaller.exe`, README, `Licenses/` (incl. CalgonDD licence, NBT-AAD licence/notice, CarPlayDeck licence/notice, Wired-CarPlay-Sources.zip) | 18: `ID6 App Installer.exe`, Quick Start.md, LICENSE, `third-party/` (incl. iDriveDeck-MIT-LICENSE, AirPlay UxPlay GPL-3.0 + receiver source zip, NBT-AAD PolyForm notice) |
| Exe | x64: 62,559,744 B, sha256 `276463084ad5cdbf1325c8a40ab026f4a30a1c2830734baf3c1e4714b2171338`, PE32+ console x86-64, Go 1.27.5 | 186,223,616 B, sha256 `41de2c69477453c5399ff70962355a0754344f7af9345dceecece465f5259d7b`, PE32+ GUI x86-64, Go 1.27.4 |
| Signing | **unsigned** (PE certificate table empty) | **unsigned** (PE certificate table empty) |
| Version evidence | bundled README title: **"iDriveDeck Desktop Installer v0.7.20-test.12"** — a test build, not necessarily the v0.7.20 release; no version string found in exe | no version string in exe; Quick Start is the stale "ten native apps" `source/README.md`; LICENSE = `source/LICENSE` (CRLF) |

Discrepancies/flags:

- Coordinator supplied iDriveDeck zip sha256 `daf3f602…a985`; the Drive
  file downloaded here (twice, byte-identical) hashes to `6b19b0af…7ab8`
  at the same size. CalgonDD hash matches coordinator exactly. Treat
  `daf3…` as unverified/different copy until reconciled.
- The iDriveDeck zip's **arm64 exe entry fails decompression**
  (`zlib.error: invalid literal/length code`) in the Drive copy; x64 and
  all licence/README entries extract and CRC-check fine, as does the
  whole CalgonDD zip (`testzip` clean). So this copy cannot install on
  Windows-on-ARM; x64 payload inspection below is unaffected.

Binary-verified (embedded Go payload carved from exe, vs source-only):

- **W20204I gating present in both binaries**: `NBTevo_W20204I` and both
  framework hashes (`085b7f2a…`, `56705e56…`, twice each = V20153I +
  W20204I entries) embedded in each exe, matching
  `installer-profiles.json` in source.
- **Connector collisions 243–248 are real in the shipped payloads**, not
  just source: carved manifests — CalgonDD MStrobe 243, MHybrid 244,
  SaveDiag 246, MTools 247, Airplay 248 (plus 105, 224–228, 249–252);
  iDriveDeck DeckAppearance 243, SportDeck 244, WiredCarPlay 245,
  ID6FullSportDeck 246, ID6FullDPFDeck 247, ID6FullDeckAppearance 248
  (plus standard/full-screen/EntryNav sets, EntryNav payload embedded
  too: Bm3Maps/MhdMaps 103/105 variants ×7 layouts etc.).
- **Refusal, not deletion, on collision**: both exes contain
  `connector %s is already used by %s` — each installer refuses a
  selected app whose connector another installed plugin uses. Neither
  binary shows a path that deletes the *other* suite's apps to resolve a
  collision; iDriveDeck's menu removal is limited to its own managed
  set (source §4), CalgonDD's to its own/displaced apps. Practical
  effect on the maintainer's car: whichever suite installed second would refuse
  the five colliding apps until renumbered.
- Lock/backup strings match source: CalgonDD `AppInstaller-install-lock`
  / `AppInstaller-Backup-` (×32) and it also checks iDriveDeck's
  `GaugeDeck-install-lock` before a restart (`restart_idrive.go`
  upstream lock check, binary-verified); iDriveDeck
  `GaugeDeck-install-lock` scripts embedded. Install locks still don't
  exclude each other during install itself.
- Each bundles the other's licence (above); non-MIT pieces to isolate
  remain AirPlay GPL-3/LGPL (CalgonDD) and NBT-AAD/CarPlayDeck PolyForm
  Noncommercial (both/iDriveDeck). No OwlDrive strings/notices in either
  binary or zip (see §11).

Still source-only/unverified from binaries: exact removal/backup
transaction behaviour on a car, payload file-by-file equality with a
source build (no QNX build to compare), macOS signing/notarisation
(Windows exes are unsigned; macOS build not supplied).

## 10. Unverified / open

- Commit dates and whether iDriveDeck HEAD is pre/post v0.7.20 release
  content (docs say 0.7.20, tag ≠ HEAD).
- Live framework hashes, panel, gateway and MOST reachability on the maintainer's
  F90; BDC MStrobe, S63 flap, xDrive-on-G30 behaviour.
- Contents of `packages/*.zip` in the clone (not opened, §0); installer
  binaries now inspected (§9) but payload-vs-source-build equality and
  macOS signing remain unverified; iDriveDeck zip hash discrepancy and
  corrupt arm64 entry (§9).
- Whether either installer preserves NBT-AAD and the other suite on a
  real car with all three present.
- Root-licence intent for iDriveDeck `packages/`/images (ask author only
  with the maintainer's go-ahead; not contacted).

## 11. Third input: OwlDrive

the maintainer added OwlDrive (https://github.com/mygse/dds-owldrive-mg1, MIT
v2.34 per coordinator, G30 B58 only, S63 untested, Health Owl full
scan) as a third source. It is audited separately by Team E in
`docs/owldrive-addendum.md` — not duplicated here. Cross-check from this
audit: neither CalgonDD nor iDriveDeck source trees, installer zips, or
exe string tables contain any OwlDrive reference, bundled notice, or
connector/lock interaction found by text search; any coexistence
(connector IDs, lease port 42861, install lock/backup naming) must be
verified against the addendum before a three-way merge.
