# MDeck Suite — user guide

Rewritten 2026-12-14 to bundle truth (Phase 19 FINAL INTEGRATION; candidate 11/11, car-proven 0/11, MDeck-native QNX 0/15, overall 60-70%).
**Nothing here has been installed or tested on the car yet.** MDeck is
a local build for one exact car: 2019 BMW M5 F90 pre-LCI, iDrive 6
(`NBTevo_W20204I`, V20153I framework pair), 1440×540 touch screen,
twin-DME S63 (right `0x12`, left `0x13`), KAFAS `0x5D`, 36 ECUs.

Current bundles (9.3.17-rc1, superseding 9.3.16-rc1/9.3.15-rc1/9.3.14-rc1/9.3.13-rc1/9.3.12-rc1/9.3.11-rc1/9.3.10-rc1/9.3.9-rc1/9.3.7-rc1/9.3.6-rc1/9.3.5-rc1/
9.3.4-rc1/9.3.3-rc1/9.3.2-rc1/9.3.1-rc1/9.3.0-rc1/9.2.1-rc1 —
do not install the old ones; this installer refuses superseded
versions, and `dist/SUPERSEDED.txt` marks them evidence-only):
- **Slim (start here): `mdeck-suite-9.3.17-rc1-slim.zip`** —
  8,913,996 bytes, 120 entries, sha256 `c5b2379d396fee8300916d3af0a130e4a3fcfafca96212a5a2d3d0ce5f1803bb`.
  Conditional default set 260-270 only (not 'clean': seven Cal
  image packs (MService/SaveDiag/MTemps/MLaunch/MTools/MBoost/
  MShift) are source-generated with Liberation Sans substitution
  disclosed per pack, MStrobe pack partial (20/26 entries
  regenerated, 6 carved verbatim), slim carved files 26
  (25 ELF + MStrobe pack),
  4 packages-inference files (SportDeck/RoadJet lib/worker) +
  trademark residuals remain; MShift 55950 + SaveDiag 55998 are MDeck motif-free/text art (owner M-logo/upstream header removed, RB16-01 scoped font wording); MDeck art is motif-free and
  SportDeck/RoadJet manifest/DescFile/images are iDriveDeck
  source-sourced/generated, see Licences): no
  MCodes, no tune, no AirPlay, no GPL component, and no surplus
  tune/xDrive licence material.
- **Full: `mdeck-suite-9.3.17-rc1.zip`** — 18,689,911 bytes,
  215 entries, sha256 `51050b3099ed6e7da99ac83263758a25886d7285594ccd568b7dfb803ee9225e`.
  Adds the optional groups below and is **personal-only as a
  whole — do not redistribute it** (MCodes/tune/AirPlay, see
  Licences).
Authenticity: compare the bundle sha256 against the value given
**out-of-band** (above / from the maintainer) **before** extracting or
running `installer.py` from either zip. The `.zip.sha256`
sidecar beside the zip is **not** out-of-band — whoever replaces
the zip can replace it too; `sha256sum -c` against it only proves
the pair agree. Bundles are unsigned (optional Ed25519 envelope
supported, no release key yet; unpinned signature is not
authenticity). Destructive install/rollback require
`--expected-sha256 <out-of-band hash>` (or explicit
`--confirm-sidecar-sha256` after verifying the sidecar value
out-of-band).
Both are installable candidates made of working upstream payloads
(CalgonDD core MIT / iDriveDeck MIT in `source/` with packages
inference for lib/worker only (SportDeck/RoadJet; XDriveControl images in full remain package payload) / OwlDrive MIT + Barlow OFL in fsrender; full adds the
GPL-3 AirPlay receiver) renumbered to MDeck connectors by
manifest/DescFile config edits, plus exactly: replaced
preview/header art where the folder notice lists it, MTools
`ImageDBFile` insertion, exact-36 `units.prefs`/`screen.txt`
seeds, gateway placeholders and generated notices. No binary is
patched. Folder/file names are not renamed
(paths are baked into the binaries). There is **no MDeck-native QNX
payload yet** (0/15), the set is **0/11 car-proven**, and there is
**no first-run guide, no MDeck-native launcher shell, and no
GUI/USB installer** in the bundle (the full bundle's optional
274 is CalgonDD's upstream M Apps launcher, not an MDeck shell). The design screens in `design/` (01–13, 21–25) are
the native design target with example values (labelled 9.3.x
slim/full generically; exact bundle truth is 9.3.17-rc1 here and
in `INSTALL.md`, cross-checked by `design/src/check_ui.py`);
the installer screens (14–20) are a concept-wizard plan. What you
will actually see after installing is the upstream menus listed
below. Android Auto stays with NBT-AAD v1.9.131, foreign via NBTApps,
detection-only and untouched — MDeck never installs/updates/
removes/renumbers/manages it, ships no second Android Auto
path, and sends nothing to the cluster/HUD.

## What ships by default (`apps/`, 67.0 MB uncompressed, 106 files, in both bundles)

| Conn | Menu text | Folder (upstream) | Size | Read/write + limits |
|---|---|---|---|---|
| 260 | Gauges | MBoost (CalgonDD) | 9.3 MB | Read-only. **Single-DME: right bank `0x12` only.** No twin-bank boost/balance in the payload |
| 261 | Shift | MShift (CalgonDD) | 5.3 MB | Read-only shift light |
| 262 | Warm-up | MTemps (CalgonDD) | 8.7 MB | Read-only warm-up values |
| 263 | Launch | MLaunch (CalgonDD) | 12.7 MB | Timer; arm parked. Moving-gate behaviour is upstream, not MDeck-verified |
| 264 | Fault codes | HealthOwlFS (OwlDrive) | 1.9 MB | Read-only scan, **exact-36 asked set** via shipped `units.prefs` seed. Needs gateway reachable (ENET in / gateway awake; diagbridge excluded, no cable-free scan). Y21432J-built, **early-beta on W20204I — staged restart is the load proof** |
| 265 | Strobe (parked only) | MStrobe (CalgonDD) | 3.1 MB | **Write. Park/speed gates are OFF in the shipped build (`MSTROBE_GATES=0`) — there is no interlock. Parked use only; discipline is yours** until an SDP rebuild. M5 Competition picture upstream |
| 266 | Tools | MTools (CalgonDD) | 10.9 MB | Accent colour + car picture + Restart iDrive. Accent repaints Tools-owned apps only; other apps' baked screens do not repaint |
| 267 | Service | MService (CalgonDD) | 12.8 MB | Service history read/**write + CBS reset** (upstream exact-preview). Confirm parked before any write |
| 268 | Save diagnostics | SaveDiag (CalgonDD) | 1.6 MB | Diagnostics snapshot on the head unit |
| 269 | Sport | SportDeck (iDriveDeck) | 0.3 MB | Sport displays, read-only |
| 270 | RoadJet | RoadJet (iDriveDeck) | 0.4 MB | Game, in the default set; upstream cutoff ≤8 km/h |

273 Updates is **absent** (no upstream equivalent; needs an SDP
build). There is no update check and no unsigned update path.

## Optional groups — full bundle only, you choose, nothing auto-installs

These are **not in the slim bundle** and nothing optional
installs by default in either bundle. On the PC the installer
selects them only via `--airplay`, `--tune <MHDLive|BM3|
MGFlasher>`, `--extras` and/or `--launcher` (plus
`--only`/`--exclude` staging); there is no selection UI, and
the car step is still a manual folder copy (see Install).
The PC installer requires `--allow-personal-only` before it
will plan/install any personal-only app (271, 272, 105).

- **271 AirPlay** (`optional-airplay/Airplay/`, 2.5 MB,
  **personal-only**): GPL-3 receiver as a separate program.
  Corresponding source is **unproven** (receiver/source hash
  mismatch + missing OpenSSL/libplist source, disclosed in
  `licenses-airplay/SOURCE-NOTE.txt`) — do not redistribute the
  receiver. Install **only on explicit opt-in**; dropping it
  removes the GPL component entirely. Manual MENU>CarPlay step
  may be needed on W20204I (UNVERIFIED); upstream sound can lag
  picture ~0.8 s.
- **272 Tune** (`tune-options/`, **personal-only**, pick
  **exactly one**, only after the tune vendor is identified from
  records — never trial-send commands): MHD `MHDLive` 3.0 MB,
  bootmod3 `BM3` 4.3 MB, or MG Flasher `MGFlasher` 7.6 MB.
  Write app: confirm, send once, read back, parked for map
  changes.
- **274 M Apps launcher** (`optional-launcher/MApps/`, 34.7 MB):
  alternative to 260/261/262/263/265 individually — **never install
  both** the launcher and those five.
- **Extras** (`optional-extras/`, 7.1 MB total):
  - **105 Engine codes** (`MCodes`, 6.9 MB, **personal-only** —
    its binary embeds private BMW DTC titles with no public
    alternative): DME fault clear +
    re-read at its proven upstream connector. This — not 264 — is
    the clear path. Record a scan first; confirm parked.
  - **112 xDrive** (`XDriveControl`, 0.1 MB): RWD/AWD **write**,
    Park+speed-0 upstream; DSC_G11 addressing UNVERIFIED on F90.
  - **118 Exhaust** (`ExhaustOwl`, 0.1 MB): exhaust flap **write,
    DME `0x12` only** — the left bank is not commanded by this app.

Check head-unit free space against the chosen set before copying:
default 67.0 MB, plus 2.5 MB (271), 3.0–7.6 MB (one 272),
34.7 MB (274 instead of five defaults), 7.1 MB (all extras).
`extras-usb/mtools-picture.png` (full and slim) goes on a USB
stick root for the Tools car-picture install, not into Plugins.

## Known limits (precise, do not over-read the design screens)

- **Fault scan exactness:** 9.3.17-rc1 HealthOwlFS ships the
  **exact-36 seed**: `apps/HealthOwlFS/units.prefs` (`U3 76 …`,
  36 ones/40 zeros) makes the full scan ask exactly the 36
  registry ECUs (incl. KAFAS `0x5D`, both DMEs; primary scan asks
  11), stable under its learning (silence never removes a seeded
  unit). Presentation stays upstream (its names/tiles, no MDeck
  group/selective modes — that needs the SDP build). If the
  seeded list ever looks wrong, deleting `units.prefs` from
  `Plugins/HealthOwlFS/` returns to re-discovery (76 candidates,
  upstream learning).
- **Twin-bank:** no shipped payload reads `0x13` boost, so no
  bank-balance/delta headline exists on the car. Fuel-trim bank
  labels come from the single `0x12` source. The one twin-bank
  presentation found is knock cylinders 5–8 in OwlDrive
  TuningOwlFS (not in this bundle; optional-extra candidate,
  unproven on a car, ~+1.9 MB). True twin-bank gauges need the
  SDP build.
- **Strobe gate:** no config/env/menu route re-enables the gate;
  the honest fixes are the parked-only label and, later, an SDP
  rebuild with `MSTROBE_GATES=1` plus a Park-witness capture.
  FLM01 channel map is car-proven 2026-12-14 at map tier only
  (DRL CH1+CH10, low CH2+CH3+CH9, high CH5+CH7, cornering CH6,
  side marker CH4, CH8/CH11/CH12 nothing, **no front-indicator
  FLM channel — mirror repeaters only**); upstream MStrobe
  execution of that map is not car-proven (0/11).
- **Touch:** native menu touch on W20204I is UNVERIFIED. If a menu
  does not take taps, use the controller; that is an open check,
  not a fault you caused. The design's day palette is concept
  only — what triggers day/night is not decided (switch trigger
  TBD); all 25 screens are drawn in day colours as a palette
  concept (design/states/*-day.png), truth footers kept.
- **Hero car** on design screens is Phase 12 PNGWing F90
  lineart (2021 LCI, not your 2019 pre-LCI), design-only
  reference/personal art with no redistribution licence;
  likeness is unverified and the maintainer's call. It is in neither
  bundle (the shipped car picture is the original programmatic
  art) nor the public export; adding it to a full/personal
  bundle is your decision, not yet taken. All values on design
  screens (fault codes, boost, times, 62%) are examples.
- **Accent:** exact MDeck blue `#3FA9F5` is not on the Tools UI
  grid (closest Custom hue 21 Strong `#3399FF`, named Sky blue
  `#0099FF`); exact hex needs the SSH accent tool, parked, then an
  iDrive restart. Factory backup/probation/restore are upstream
  Tools behaviour.
- Missing nav/service data and the unknown CAN box on this car are
  unresolved and are not claimed fixed by anything here. Record
  module mileages before unplugging anything (tamper-dot risk).

## Install — CLI on PC, then manual SSH copy (the maintainer-gated, parked)

There is no Windows/USB installer. `installer.py` in the bundle is
a PC **CLI** that verifies hashes and dry-runs / rehearses against
a local copy of `Plugins/`; it refuses real head-unit paths. The
car step is manual, per the bundle's `INSTALL.md`, which is the
authority if this guide and it ever differ.

### Before the car (PC)

0. Verify first: compare `sha256sum
   mdeck-suite-9.3.17-rc1-slim.zip` against the out-of-band hash
   at the top of this guide **before** extracting/running
   anything from the zip. (`sha256sum -c ...zip.sha256` only
   checks the sibling sidecar, which is not out-of-band.)
1. Dry-run (`--bundle`, `--plugins`, a fresh `--backup`,
   `--gateway` and the out-of-band hash are all required for
   install/dry-run; dry-run validates exactly what install
   validates; rollback needs bundle/plugins/backup/hash, no
   gateway):
   `python3 installer.py --bundle mdeck-suite-9.3.17-rc1-slim.zip --plugins <copy-of-actual-car-Plugins> --backup <fresh-backup-dir> --gateway <gateway-ip> --expected-sha256 <out-of-band hash> --dry-run`
   Use a copy of the **actual** car `Plugins/`: only then do the
   foreign-connector/diagbridge scans run against the real
   inventory (NBT-AAD/NBTApps included, detection-only). An empty
   dir is a first-ever synthetic rehearsal only — it proves the
   payload, clears nothing on the car, and the installer warns it
   saw no inventory. Review the ADD/REPLACE/KEEP diff. Hashes
   verify first; a
   connector clash with a foreign app (including UTF-16/entity/
   CDATA/namespaced manifest forms), or a foreign `diagbridge`
   with Owl apps selected, **refuses by name**. Personal-only
   apps (full bundle) need `--allow-personal-only`. Staged
   rollout: add `--exclude HealthOwlFS` first, then
   `--only HealthOwlFS`.
2. Rehearse on a synthetic Plugins copy: same command without
   `--dry-run`; then rollback with
   `python3 installer.py --bundle mdeck-suite-9.3.17-rc1-slim.zip --plugins <dir> --backup <dir> --expected-sha256 <out-of-band hash> --rollback`
   (`--rollback --dry-run` prints the delete/quarantine/restore
   plan) and confirm byte-identical. Rollback deletes only
   payload-matching files; anything added or changed inside an
   installed folder is quarantined to
   `<backup>/mdeck-rollback-quarantine/` and reported, never
   deleted.

### Parked car install (nothing auto-runs)

1. Park, charger on, head unit on, ENET cable in. Enable temporary
   SSH (Bavarian SSH client). Note head-unit IP + gateway IP.
   **SSH-already-unlocked assumption (explicit):** MDeck does not
   open SSH. Per Sq00ky issue #86 there is no Enavevo exploit for
   opening SSH without the L4 key, so no MDeck route is built
   around one; SSH must already be unlockable via your existing
   legitimate unlock tooling before this step, otherwise stop.
   See `docs/constraints.md`. Verify the SSH **host-key
   fingerprint** against the one recorded from a previous trusted
   parked session before typing anything; a changed/unexpected
   host key = stop, never accept it blindly (no fingerprint is in
   the bundle — it is car-specific; first-use recording on a wired
   parked connection is not authenticity proof). One operator
   only, no other SSH session copying into `Plugins/`, no iDrive
   restart while a copy is in flight.
2. **Gates — any failure is a refusal, stop:** train must be
   `NBTevo_W20204I`; framework hashes must match the manifest
   (`libAppFramework.A.so` sha256 `085b7f2a…`,
   `libCoreFramework.A.so` sha256 `56705e56…`, full hashes in
   `bundle-manifest.json`); inventory
   `/var/opt/hmi/data/ID5/Plugins/` and every `*.manifest`
   connector — a foreign app on 260–274, or a **foreign
   `diagbridge`** binary anywhere in `Plugins/` (HealthOwlFS would
   adopt it ~12 s after start), means stop and resolve first.
   Never delete foreign folders; NBT-AAD/NBTApps are foreign,
   detection-only — never install/update/remove/renumber them.
   If this inventory differs from the copy the PC dry-run used,
   stop and re-run the dry-run against a fresh copy of the actual
   car `Plugins/`. Record module mileages first.
3. Backup: **first record a sha256 reference list** of every
   original file that will be replaced (kept with the backup),
   then copy every folder that will be replaced (same folder
   names) to PC/USB outside `Plugins/` and verify the copies
   against that recorded reference list.
4. **Stage, then rename-publish:** copy each selected group
   folder into a staging folder outside `Plugins/` on the same
   filesystem (e.g. `/var/opt/hmi/data/ID5/mdeck-staging/<Folder>/`)
   exactly as named (default = `apps/` only; optionals per the
   rules above), verify staged hashes/modes, `sync`, then rename
   each staged folder into
   `/var/opt/hmi/data/ID5/Plugins/<Folder>/` and `sync` again.
   Never copy directly into live `Plugins/` — an interrupted copy
   must leave a partial staging folder, never a partial
   `autoStart` folder. Rename publish is per folder, not atomic
   for the set; restart only after every folder is renamed and
   read back.
   `MDECK-NOTICE.txt` in each folder **does** go to the car
   (attribution); `licenses/`, `licenses-airplay/`,
   `bundle-manifest.json`/`.sha256`, `installer.py`,
   `extras-usb/` and `INSTALL.md` stay on the PC. Write the real
   gateway IP into each folder's `gateway-ip.txt` **except**
   HealthOwlFS/ExhaustOwl, which keep upstream `auto`
   (HSFZ auto-discovery); `chmod 755` the `*-qnx` / `fsrender` /
   `*.sh` programs **and the `.so` files** (the PC installer
   sets 755 programs/.so, 644 data, 755 folders).
5. Read back every copied file and compare sha256 against
   `bundle-manifest.json` (stamped `gateway-ip.txt` excepted;
   Owl `auto` files must match), check exec bits on
   `*-qnx`/`fsrender`/`*.sh`/`*.so`, then `sync` before restart.
6. Every app is `autoStart=yes`: **all selected apps load at
   iDrive restart, before any app is opened** — the restart is
   the load proof, so stage it: (a) default set **without**
   HealthOwlFS, restart parked (hold volume knob until dark),
   verify; (b) add HealthOwlFS alone, restart, verify (gateway
   unreachable first for load/render proof, then primary scan,
   then full exact-36 scan); (c) only then optional groups, one
   at a time. Check My Vehicle order 260-270, open **one app at
   a time** parked, confirm NBT-AAD Android Auto still works and
   no Check Control / tamper warnings. Remember: **Strobe (265)
   has no Park/speed gate**; Fault codes needs the gateway
   reachable (ENET in / gateway awake).

### Rollback

Manual SSH, parked (same host-key check as install): **first
preserve anything added or changed
inside the added `Plugins/<Folder>/` folders since install**
(settings/logs/notes) by moving it aside — do not blindly delete
whole folders. Then delete the payload files, restore replaced
folders from the step-3 backup via staging + rename (verify
against the recorded reference hash list, exec bits on
`*-qnx`/`fsrender`/`*.sh`/`*.so`), `sync`, restart iDrive,
verify My Vehicle + Android Auto. Accent/picture changes are
restored manually in Tools (266). The PC equivalent
(`installer.py --bundle <zip> --rollback --plugins <dir>
--backup <dir> --expected-sha256 <out-of-band hash>`, journal
invalidated to a fresh `.done` name afterwards, extras
quarantined and reported) only rehearses this on a PC copy;
there is no one-click car rollback.

## Day-to-day notes

- **Gauges (260)** shows the right bank only. A blank/unverified
  value is deliberate until S63 scalings are captured; do not tune
  or diagnose from an unverified number.
- **Fault codes (264)** is read-only; a scan never clears. Known
  faults showing is normal. "No answer" is a finding, not proof a
  module is absent. Clearing is extra **105** (DME, confirm +
  re-read) — save a snapshot (268) before clearing anything.
- **Diagnostics busy** means another app/tool holds the gateway;
  there is no queue and nothing auto-starts. Retry when free; do
  not run an external ENET tool during a scan.
- **Service (267)** writes are real: exact preview first, parked,
  confirm. Missing service data on this car is a probe result,
  not something Service claims to fix.
- **Strobe (265, menu `Strobe (parked only)`):** park first, every
  time, lights hand back with STOP in the app. It will not refuse
  to start while moving — the gate is OFF.
- **xDrive (112) / Exhaust (118)** are deliberate parked
  experiments only, with the unverified-addressing and
  single-DME limits above.
- Nothing is sent off the car. Snapshots stay local unless you
  share them; no VIN/personal data is bundled.

## Licences

Licences are per-file in `bundle-manifest.json` (machine-readable)
and in full in `licenses/` plus each folder's `MDECK-NOTICE.txt`:
CalgonDD core MIT; iDriveDeck MIT in `source/` (SportDeck/RoadJet
manifest/DescFile source-sourced and image packs regenerated
from source/ tools, fringe-pixel deltas vs package packs
disclosed in the bundle NOTICE; lib/worker package scope
inferred; XDriveControl in full: manifest/DescFile source,
lib/worker/images package); OwlDrive
MIT with Barlow OFL-1.1 in HealthOwlFS `fsrender` only; MDeck
material MIT. The slim bundle is conditional (not 'clean':
26 carved files (25 ELF + MStrobe pack, 6/26 entries carved;
seven Cal packs source-generated Phase 15/16, Liberation Sans
disclosed per pack) + 4 packages-inference files +
upstream trademark names/artwork; MDeck's own replaced art is
motif-free — no clean claim is made for the bundle as a whole). In the
full bundle, MCodes, the tune apps and AirPlay are
**personal-only**: MCodes embeds private BMW DTC titles, tune
apps carry vendor material, and the AirPlay folder is MIT shell
+ **GPL-3.0 receiver** (`airplay-receiver-qnx`, labelled GPL in
manifest, app row and folder notice) whose corresponding source
is unproven (see `licenses-airplay/SOURCE-NOTE.txt`) — do not
redistribute the full bundle or those apps. NBT-AAD is PolyForm
Noncommercial, foreign via NBTApps, detection-only and
untouched, and no PolyForm software ships; its Required Notice
is retained only for coexistence. See `docs/payload-map.md`
(older exclusions there are superseded by Phase 16 truth in
`docs/phase16-integration.md`).

## Open decisions for the maintainer

Approve the parked install session (slim default set, staged
HealthOwlFS restart); tune vendor identification; AirPlay GPL
opt-in or drop; 274 launcher vs individual apps; extras
105/112/118 in or out; TuningOwlFS knock extra; hero likeness
and hero art in a full/personal bundle (not added);
day/night trigger; Strobe parked-test go-ahead. (Exact-36
`units.prefs` seed: shipped since 9.3.1-rc1, no longer a decision.)
Until the parked session passes, this guide describes a
candidate, not a car-tested product. Session plan:
`docs/parked-session-pack.md`; bundle authority: `INSTALL.md`
inside the zip; design truth notes: `design/GALLERY.md`.
