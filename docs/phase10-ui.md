# MDeck Suite Phase 10 — Team 2 Simple Modern UI

2026-12-14. PC only, nothing on car, no push, licences preserved.
Scope honoured: work in `design/` + this file only; dist bundle not
rebuilt, framework code not edited. Canonical bundle audited read-only:
`mdeck-suite-9.2.1-rc1.zip` (181 entries, connectors 260–270 default).

## What changed

### Installer / onboarding / Settings screens vs actual bundle (mock drift fixed)

The Phase 4–9 installer mocks described a pre-bundle allocation.
Every claim below was checked against the shipped zip (manifests,
DescFiles, `installer.py`, `INSTALL.md`) and corrected on screen:

| Was (mock) | Bundle truth (now on screen) |
|---|---|
| 264 Fault codes = MCodes+EngineCodes, 36 ECUs | HealthOwlFS (OwlDrive), gateway/ENET needed |
| OwlDrive untouched/foreign everywhere | OwlDrive IS 264 (ExhaustOwl extra 118); only NBT-AAD/foreign untouched |
| 271 AirPlay notice-only, GPL excluded | Optional GPL receiver + source in bundle |
| 274 launcher reserved, not installed | 274 M Apps optional alternative, never with 260–263/265 |
| 265 MStrobe / 266 MTools / 270 Road Jet | Menu text is Strobe / Tools / RoadJet (DescFile `text=`) |
| 260 BoostDeck+MBoost etc. (merged pairs) | Single upstream folder per connector, named in dry-run table |
| USB backup, one-click installer, every app answered | PC backup folder + journal, `installer.py --rollback`, hashes read back; real installer is CLI, `--apply` refused, car copy is the maintainer-gated SSH per INSTALL.md |
| Onboarding: 36 ECUs, both banks, guide in Settings | Fault codes gateway note, Gauges values, Tools (266) accent + iDrive restart, guide labelled concept/not in bundle |
| Settings 05: AirPlay Notice only | AirPlay Optional, 271 if installed, status only |

Screens re-rendered + screenshot-reviewed full-size: 05, 14, 15, 16,
17, 18, 19, 21, 23, 24, 25 (before-copies `design/rounds/p10-before/`).
No clipping, one focus ring each, geometry/targets unchanged.
Gallery regenerated (`gallery-contact-sheet.png` 3800×2430, `GALLERY.md`
bundle-truth header). Phase 10 supersede notes appended to
`DESIGN.md`, `SCREEN-SPECS.md`, `BINDING-CONTRACTS.md` (historical
sections keep original wording; checker now holds only the current
section + gallery to bundle truth).

Checker terminology guards inverted to bundle truth with negative
self-tests (264-not-HealthOwlFS, notice-only, OwlDrive-untouched,
274-launcher, Road Jet, Change USB all flagged).
**Result: ALL CHECKS PASS** — HU touch 18/18, installer 7/7, dims
26/26, contrast 36/36 night (min 5.79:1) + 32/32 day (min 4.70:1),
focus 25/25, state focus 99/99 (+6 redirect, 20 N/A = 125), hero
band PASS, state dims 10/10, terminology/gallery PASS, self-test PASS.

HU screens 01–13 remain the native MDeck design target (twin-bank
boost, 36-ECU scan, launcher shell) — explicitly not the shipped
upstream menus, now labelled as such in the gallery. the maintainer's design
is unchanged; only false bundle claims were removed.

### Payload resources: as far as config/resource routes allow

New `design/payload-resources/` (builder-ready, **not in bundle yet**;
integrating changes hashes, builder must rebuild + re-verify):

- `mtools-picture.png` 378×243 RGBA hero car for Tools (266) Car
  picture → Install from USB. Validated by reimplementing upstream
  `png_check.h valid_picture()` (CRC/inflate/filters): PASS. Needs no
  bundle change; factory backup + probation + restore are upstream.
- `previews/<App>-59000.png` ×11 MDeck menu-preview art at exact
  shipped sizes (549×484 RGB; SportDeck 1260×461 RGBA), replacing
  `59000.png` in `<App>_ALL_Images.zip` (imageIdModel 951,
  previewModel 950). Screenshot-reviewed via contact sheet; Sport
  preview and car picture resized after first review. Caveat:
  MTools manifest lacks `ImageDBFile` (zip ships anyway) — preview
  load UNVERIFIED until builder adds that config line. MShift/
  RoadJet/HealthOwlFS have no 59000, none invented.
- Accent prescription: exact `#3FA9F5` is not on the Tools UI grid
  (Factory + 22 named + 36×5 custom); closest UI Custom hue 21
  Strong `#3399FF`, named Sky blue `#0099FF`; exact only via SSH
  `mtools-accent-qnx --apply 3FA9F5` parked (iDrive restart).
- `descfile-audit.json`: all 19 apps — connector, menu text, weight
  (273→259 descending = menu order 260→274), geometry extent,
  ImageDB/TextDB. CalgonDD DescFiles already 1440×540;
  SportDeck/RoadJet 1260×461/410, HealthOwlFS fallback 1240×470.
- `pak-audit.json` + `design/src/pak_probe.py`: all **18/18**
  `*_screen.pak` parse exactly (MSP1 v1 images-only / v2 + slots,
  texts, glyph styles, index trailer verified). Backgrounds are
  near-black upstream (`FF08090B` etc.), close to MDeck `#070A0F`.

### Payload-route limits (precise)

- **Accepts without compile:** connector ID, menu text/weight/order
  (DescFile), preview image 59000, car picture via USB, accent
  colour (grid or SSH hex), gateway-ip.txt, screen.txt geometry,
  TextDB strings (MTools only in practice; other TextDBs hold only
  the language name).
- **Possible but not done (risk):** pak repack on PC (format proven,
  upstream pack tools exist) — changes sha256, accent-listed paks
  (MTools/MCodes/MHDLive/MStrobe/MLaunch) need `accent-apps.map`
  regeneration, component/model IDs must match the `.so`, DescFile
  buttons must stay aligned with pak tiles. Full MDeck theme inside
  upstream full-screen pages therefore remains a builder decision,
  not a safe resource swap.
- **Does not accept:** folder/lib rename (baked paths), HealthOwlFS
  art (inside `fsrender`, no ImageDB), twin-bank/36-ECU/native
  launcher UI (needs QNX compile), exact accent from the UI grid,
  273 Updates (absent).

## User guide / install instructions visual accuracy

`docs/user-guide.md` is outside Team 2's write scope, so it was
audited, not edited. It is stale vs bundle 9.2.1-rc1 and must not be
shown to the maintainer as current. Drift found (guide → bundle truth):

- Header: RC 7.0.0-rc1, no QNX payload, 478 tests → 9.2.1-rc1
  installable candidate, 260–270 upstream payloads, 552 tests.
- Gauges both banks / headline lower bank → upstream MBoost
  single-DME; twin-bank is native design only.
- Fault codes all-36, selective modes, DME clear gated → HealthOwlFS
  upstream scan (learned-skip), gateway/ENET needed, no diagbridge;
  clear is MCodes extra 105.
- MStrobe Park+speed gates → shipped build gates OFF, parked
  discipline is the maintainer's.
- MService read-first, no CBS reset → upstream service history
  read/write + CBS ships.
- AirPlay notice, bundle ships no receiver → optional GPL receiver
  + source in bundle.
- xDrive/exhaust excluded → optional extras 112/118 in bundle
  (DSC_G11 unverified; exhaust DME 0x12 only).
- 274 launcher reserved → optional M Apps alternative in bundle.
- Installer: PC asks HU password, staging publish → `installer.py`
  CLI dry-run/synthetic + rollback, `--apply` refused, SSH copy per
  INSTALL.md; no Windows/USB installer exists.
- OwlDrive never co-installed → HealthOwlFS is the 264 app.
- First-run guide, touch-equal everywhere → no guide in payload;
  upstream menus, touch proof still parked-session work.

`INSTALL.md` inside the bundle matches the bundle contents checked
here (folders, connectors, optionals, gaps) — no visual drift found.
Recommended: guide owner rewrites user-guide from INSTALL.md +
delivery-summary Phase 9 truth before any parked session.

## Unverified / next

- Preview replacement + MTools ImageDBFile line: car/emulator proof
  needed; builder integration + hash regeneration required.
- Car picture + accent on W20204I: parked proof, restore paths exist.
- Hero likeness: still the maintainer's judgement, stylized not photo-exact.
- Nothing installed on car; MStrobe gates OFF and HealthOwlFS
  early-beta labels stand.
