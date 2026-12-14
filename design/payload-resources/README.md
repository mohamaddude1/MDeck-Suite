# MDeck payload resources (Phase 10, Team 2 UI)

Motif-free design inputs for shipped payload art — **not** a live
install route (C14-01 FIX3). Phase 16 truth for bundle **9.3.13-rc1**: the shipped
`extras-usb/mtools-picture.png` in slim/full is the **motif-free**
derivative (sha256 `f12c3ff2…5530`, 41,026 B, hash-pinned in the
builder, generated under `framework/installable-routes/assets/`);
the `mtools-picture.png` in this folder (motif-free design input,
sha256 `d0582971…cbe2`, 41,409 B) is **not the shipped**
file. Likewise the shipped menu previews are motif-free text art;
the previews in this folder are design inputs, not in any bundle
as-is. PNGWing hero variants stay personal-use only (below).
Generate (design inputs only): `python3 design/src/payload_resources.py`.
pak audit: `python3 design/src/pak_probe.py`.

## Files

- `mtools-picture.png` — 378×243 RGBA original programmatic car
  picture, motif-free (single accent bar; C14-01 FIX3 removed the
  three-bar mark from the generator so regenerating cannot recreate
  it). **Design input only — do not install this file directly, do
  not copy it to USB.** The shipped file is the motif-free
  derivative in the bundle `extras-usb/` (hash above); any refresh
  goes through the bundle builder + hash pin, never this folder.
  (Phase 12 PNGWing hero variant is
  `../hero-art/mtools-picture-hero.png`, gitignored reference/
  personal only, excluded from slim/full and public export, the maintainer
  decision pending, see ../HERO-LICENCE.md; same for the hero
  MStrobe preview `../hero-art/MStrobe-59000-hero.png`.)
  Validated against upstream `png_check.h valid_picture()` rules
  (size, 8-bit RGBA, chunk CRCs, IDAT inflate, row filters): PASS —
  format truth for the design input, not an install instruction.
- `previews/<App>-59000.png` ×11 — motif-free menu-preview design
  inputs (single accent bar, no three-bar mark), drawn at the
  shipped sizes: 549×484 RGB (CalgonDD apps), SportDeck 1260×461
  RGBA. **Design inputs only — do not install directly and do not
  swap them into shipped image zips.** Shipped previews are the
  bundle's motif-free text art; any refresh goes through the bundle
  builder + hash pin. Caveats kept for that future builder work:
  MTools' manifest has no `ImageDBFile` parameter although the zip
  ships, so its preview may not load until the builder adds that
  config line (UNVERIFIED on car); MShift/RoadJet/HealthOwlFS have
  no 59000 preview, so none was made.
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
  model IDs must match the `.so`. Not done in Phase 10 — any preview/picture refresh goes
  through the bundle builder + hash pin, never a hand swap.
- TextDB zips mostly contain only the language name; menu text lives
  in DescFile `text=`. MTools TextDB is the exception (real strings).
- HealthOwlFS has no ImageDB/TextDB/preview; `screen.txt` (`1440 540`)
  is its only UI config. Its full-screen art is inside `fsrender`.
