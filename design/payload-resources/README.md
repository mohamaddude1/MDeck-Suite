# MDeck payload resources (Phase 10, Team 2 UI)

Resources the shipped upstream payloads can accept **without a QNX
compile**. `mtools-picture.png` **is** in 9.3.9-rc1 slim/full as
`extras-usb/mtools-picture.png` (original programmatic art, sha256
`9bd86eb1…5208`, hash-pinned in the builder); the previews are not
in any bundle.
Generate: `python3 design/src/payload_resources.py`;
pak audit: `python3 design/src/pak_probe.py`.

## Files

- `mtools-picture.png` — 378×243 RGBA original programmatic car
  picture (bundle-safe; Phase 12 PNGWing hero variant is
  `../hero-art/mtools-picture-hero.png`, gitignored reference/
  personal only, excluded from slim/full and public export, the maintainer
  decision pending, see ../HERO-LICENCE.md; same for the hero
  MStrobe preview `../hero-art/MStrobe-59000-hero.png` — the
  preview in this folder is original art) for Tools (266)
  Car picture → Install from USB (file at USB root, exact name).
  Validated against upstream `png_check.h valid_picture()` rules
  (size, 8-bit RGBA, chunk CRCs, IDAT inflate, row filters): PASS.
  This route needs no bundle change at all; the maintainer can use it parked
  after install, factory picture is backed up + probation-guarded
  upstream, Restore factory picture undoes it.
- `previews/<App>-59000.png` ×11 — MDeck menu-preview art replacing
  `59000.png` inside `<App>_ALL_Images.zip` (DescFile
  `imageIdModel 951 → imageId 59000`, `entryButton previewModel 950`).
  549×484 RGB (CalgonDD apps), SportDeck 1260×461 RGBA — exact sizes
  of the shipped files. Original art; monochrome-blue MDeck mark only -- the former
  BMW M tricolour parallelograms were removed in Phase 10 FIX2
  (audit B-1), previews + mtools-picture regenerated.
  Caveats: MTools' manifest has no `ImageDBFile` parameter although
  the zip ships, so its preview may not load until the builder adds
  that config line (UNVERIFIED on car); MShift/RoadJet/HealthOwlFS
  have no 59000 preview, so none was made. None of these zips is
  listed in `accent-apps.map`, so accent recolour is unaffected;
  `bundle-manifest.json` hashes must be regenerated.
- `manifest.json` — sha256/bytes/route per file + accent prescription.
- `descfile-audit.json` — every shipped app: connector, menu text,
  applicationWeight, DescFile geometry extent, ImageDB/TextDB presence.
- `pak-audit.json` — all 18 `*_screen.pak` parsed exactly (MSP1 v1/v2).
- `contact-sheet.png` — screenshot-review sheet (not a payload file).

## Accent prescription

MDeck accent `#3FA9F5` is **not** on the Tools accent UI grid
(Factory orange + 22 named + Custom 36 hues × 5 strengths).
Closest in-UI: Custom hue step 21, Strong = `#3399FF`; closest named:
Sky blue `#0099FF`. Exact hex only via SSH parked:
`mtools-accent-qnx --apply 3FA9F5` (restarts iDrive; factory restore
+ probation guard upstream). Accent recolours iDrive accent files +
listed app button outlines/rings only — gauges/art are excluded
upstream by design, so full MDeck theme does not follow.

## Hard limits (proven, not assumed)

- Folder/lib names and baked `/Plugins/<Name>/` paths cannot rename.
- DescFile button geometry must stay aligned with pak-drawn tiles;
  moving buttons without repacking the pak breaks tap/focus alignment.
  CalgonDD DescFiles already extend to 1440×540; SportDeck/RoadJet
  1260×461/410 and HealthOwlFS fallback 1240×470 are upstream-native.
- Pak repacking is PC-possible (format fully parsed, upstream
  `fs_pack.py`/`make_screen_pack.py` exist) but any pak edit changes
  its sha256: accent-listed paks (MTools/MCodes/MHDLive/MStrobe/
  MLaunch) then need `accent-apps.map` regeneration, and component/
  model IDs must match the `.so`. Not done in Phase 10 — preview +
  picture + accent are the safe resource routes.
- TextDB zips mostly contain only the language name; menu text lives
  in DescFile `text=`. MTools TextDB is the exception (real strings).
- HealthOwlFS has no ImageDB/TextDB/preview; `screen.txt` (`1440 540`)
  is its only UI config. Its full-screen art is inside `fsrender`.
