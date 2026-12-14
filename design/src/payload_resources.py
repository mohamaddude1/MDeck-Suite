#!/usr/bin/env python3
"""Phase 10: MDeck UI resources that upstream payloads can accept WITHOUT
a QNX compile, generated into design/payload-resources/ for the bundle
builder. Nothing here is in bundle 9.2.1-rc1 yet; integrating any file
changes bundle hashes (builder must rebuild + re-verify, Team 2 does not).

Routes proven from the shipped bundle + upstream source:
- mtools-picture.png: MTools (266) Car picture > Install from USB reads
  mtools-picture.png from USB root; png_check.h requires exactly
  378x243 8-bit RGBA non-interlaced. Validated below by reimplementing
  valid_picture() (chunk CRCs, IDAT inflate size, row filters).
- previews/<App>-59000.png: menu preview image (DescFile imageIdModel
  951 -> imageId 59000, entryButton previewModel 950) inside
  <App>_ALL_Images.zip, 549x484 RGB in every CalgonDD app that has one.
  SportDeck's 59000 is 1260x461 RGBA (iDriveDeck) - generated at that size.
- accent: MTools accent UI offers Factory orange + 22 named + Custom
  36 hues x 5 strengths; exact MDeck accent #3FA9F5 is NOT on that grid.
  Closest custom is #3399FF (hue step 21, Strong). Exact hex is accepted
  only by mtools-accent-qnx --apply RRGGBB over SSH (accent_tool.c).
"""
import hashlib, io, json, os, struct, sys, zlib
sys.path.insert(0, os.path.dirname(__file__))
from PIL import Image, ImageDraw
import render2 as R
from hero import render_car

OUT = os.path.join(os.path.dirname(__file__), '..', 'payload-resources')
os.makedirs(os.path.join(OUT, 'previews'), exist_ok=True)
BG, PANEL, TXT, MUT, ACC = R.BG, R.PANEL, R.TXT, R.MUT, R.ACC
# MDeck monochrome-blue signature (Phase 10 FIX2, audit B-1: the
# former light-blue/dark-blue/red parallelograms were BMW M
# tricolour stripes; replaced in previews + car picture).
TRI = [(63, 169, 245), (38, 110, 180), (18, 58, 105)]

def sha(b): return hashlib.sha256(b).hexdigest()

def valid_picture(b):
    """Reimplementation of upstream png_check.h valid_picture()."""
    if len(b) < 8 + 25 + 12 or b[:8] != b'\x89PNG\r\n\x1a\n': return False
    be = lambda o: struct.unpack('>I', b[o:o+4])[0]
    if be(8) != 13 or b[12:16] != b'IHDR': return False
    if be(16) != 378 or be(20) != 243: return False
    if b[24] != 8 or b[25] != 6 or b[26] or b[27] or b[28]: return False
    off, seen, done, idat = 8, False, False, b''
    while off + 12 <= len(b):
        ln, typ = be(off), b[off+4:off+8]
        if ln > len(b) - off - 12: break
        if be(off + 8 + ln) != zlib.crc32(typ + b[off+8:off+8+ln]) & 0xffffffff: break
        if typ == b'IEND':
            if not seen: return False
            raw = zlib.decompress(idat)
            if len(raw) != (1 + 378 * 4) * 243: return False
            return all(raw[r * (1 + 378 * 4)] <= 4 for r in range(243))
        if typ == b'IDAT':
            if done: break
            seen = True; idat += b[off+8:off+8+ln]
        elif seen:
            done = True
        off += 12 + ln
    return False

def car_picture():
    S = 3
    im = Image.new('RGBA', (378 * S, 243 * S), BG + (255,))
    d = ImageDraw.Draw(im)
    # soft panel band + monochrome-blue signature, car is subject
    d.rounded_rectangle([10*S, 18*S, 368*S, 212*S], radius=18*S, fill=PANEL + (255,))
    # Phase 12 integration: payload-resources/ is bundle-ingested
    # (build_bundle.py extras-usb/mtools-picture.png), so it must
    # carry ONLY the original programmatic car. The PNGWing hero
    # variant lives in gitignored design/hero-art/
    # (mtools-picture-hero.png, reference/personal, the maintainer decision
    # pending; HERO-LICENCE.md) and must never be written here.
    car = render_car(348 * S)
    im.paste(car, (15 * S, 52 * S), car)
    x = 24
    for c in TRI:
        d.polygon([(x*S, 216*S), ((x+26)*S, 216*S), ((x+18)*S, 228*S), ((x-8)*S, 228*S)], fill=c + (255,))
        x += 30
    im = im.resize((378, 243), Image.LANCZOS).convert('RGBA')
    buf = io.BytesIO(); im.save(buf, 'PNG')
    data = buf.getvalue()
    assert valid_picture(data), 'mtools-picture.png fails upstream png_check rules'
    open(os.path.join(OUT, 'mtools-picture.png'), 'wb').write(data)
    return data

# (folder, menu text in shipped DescFile, connector, preview size/mode,
#  ALL_Images.zip listed in accent-apps.map?)
PREVIEWS = [
    ('MBoost', 'Gauges', 260, (549, 484), 'RGB', False),
    ('MLaunch', 'Launch', 263, (549, 484), 'RGB', False),
    ('MTemps', 'Warm-up', 262, (549, 484), 'RGB', False),
    ('MStrobe', 'Strobe', 265, (549, 484), 'RGB', False),
    ('MTools', 'Tools', 266, (549, 484), 'RGB', False),
    ('MService', 'Service', 267, (549, 484), 'RGB', False),
    ('SaveDiag', 'Save diagnostics', 268, (549, 484), 'RGB', False),
    ('Airplay', 'AirPlay', 271, (549, 484), 'RGB', False),
    ('BM3', 'Tune', 272, (549, 484), 'RGB', False),
    ('MGFlasher', 'Tune', 272, (549, 484), 'RGB', False),
    ('SportDeck', 'Sport', 269, (1260, 461), 'RGBA', False),
]

def preview(folder, name, conn, size, mode):
    S = 2; w, h = size
    im = Image.new('RGBA', (w * S, h * S), BG + (255,))
    d = ImageDraw.Draw(im)
    # subtle diagonal texture bands (original, no upstream art reused)
    for i in range(-h, w, 46):
        d.line([(i*S, h*S), ((i+h)*S, 0)], fill=(13, 19, 29, 255), width=10*S)
    cx = w // 2
    # monochrome-blue mark centred above the name (no M stripes)
    x = cx - 66
    for c in TRI:
        d.polygon([(x*S, (h//2-118)*S), ((x+52)*S, (h//2-118)*S),
                   ((x+34)*S, (h//2-72)*S), ((x-18)*S, (h//2-72)*S)], fill=c + (255,))
        x += 58
    R.S = S
    R.txt(d, cx, h//2 - 52, 'MDECK', R.XB(30 if w < 1000 else 52), ACC, anchor='ma', spacing=6)
    fs = 64 if w < 1000 else 118
    while R.tw(d, name.upper(), R.XB(fs)) > w - 70 and fs > 30:
        fs -= 4
    R.txt(d, cx, h//2 - 6, name.upper(), R.XB(fs), TXT, anchor='ma')
    R.txt(d, cx, h//2 + fs + 14, f'connector {conn}', R.SB(20 if w < 1000 else 28), MUT, anchor='ma')
    # Phase 12 integration: MStrobe preview here stays original
    # art; the top-view hero variant is gitignored
    # design/hero-art/MStrobe-59000-hero.png (reference/personal).
    im = im.resize(size, Image.LANCZOS).convert(mode)
    buf = io.BytesIO(); im.save(buf, 'PNG')
    data = buf.getvalue()
    open(os.path.join(OUT, 'previews', f'{folder}-59000.png'), 'wb').write(data)
    return data

if __name__ == '__main__':
    manifest = {'bundle_target': '9.3.9-rc1 slim/full: mtools-picture '
                                  'integrated as extras-usb/mtools-picture.png '
                                  '(original programmatic art); previews NOT '
                                  'in bundle',
                'hero_artwork': 'PNGWing F90 lineart variants are NOT in '
                                'payload-resources/: gitignored '
                                'design/hero-art/mtools-picture-hero.png + '
                                'MStrobe-59000-hero.png (reference/personal, '
                                'design/HERO-LICENCE.md, the maintainer decision '
                                'pending) -- excluded from slim/full bundles '
                                'and public GitHub export',
                'accent': {'mdeck_hex': '3FA9F5',
                           'ui_closest_custom': {'hex': '3399FF', 'hue_step': 21,
                                                 'strength': 'Strong (0.8)'},
                           'ui_named_closest': {'name': 'Sky blue', 'hex': '0099FF'},
                           'exact_route': 'mtools-accent-qnx --apply 3FA9F5 (SSH, parked; restarts iDrive)'},
                'files': []}
    data = car_picture()
    manifest['files'].append({
        'path': 'mtools-picture.png', 'sha256': sha(data), 'bytes': len(data),
        'size': [378, 243], 'route': 'USB root -> Tools (266) Car picture > Install from USB',
        'validated': 'upstream png_check.h valid_picture() rules reimplemented: PASS'})
    for folder, name, conn, size, mode, in_map in PREVIEWS:
        data = preview(folder, name, conn, size, mode)
        manifest['files'].append({
            'path': f'previews/{folder}-59000.png', 'sha256': sha(data),
            'bytes': len(data), 'size': list(size), 'mode': mode,
            'route': f'replace 59000.png in {folder}_ALL_Images.zip (menu preview, imageIdModel 951)',
            'accent_apps_map_listed_zip': in_map,
            'builder_note': 'zip hash changes: bundle-manifest must be regenerated; '
                            'accent-apps.map unaffected (this zip is not listed)'})
    # contact sheet for screenshot review (not a payload file)
    thumbs = []
    for folder, *_ in PREVIEWS:
        thumbs.append((folder, Image.open(os.path.join(OUT, 'previews', f'{folder}-59000.png')).convert('RGB')))
    thumbs.append(('mtools-picture', Image.open(os.path.join(OUT, 'mtools-picture.png')).convert('RGB')))
    cols, tw_, th_ = 3, 380, 360
    sheet = Image.new('RGB', (cols * tw_, ((len(thumbs) + cols - 1) // cols) * th_), (10, 14, 20))
    sd = ImageDraw.Draw(sheet); R.S = 1
    for i, (label, t) in enumerate(thumbs):
        t2 = t.copy(); t2.thumbnail((tw_ - 24, th_ - 48))
        x, y = (i % cols) * tw_ + 12, (i // cols) * th_ + 36
        sheet.paste(t2, (x, y)); R.txt(sd, x, y - 28, label, R.B(17), TXT)
    sheet.save(os.path.join(OUT, 'contact-sheet.png'))
    json.dump(manifest, open(os.path.join(OUT, 'manifest.json'), 'w'), indent=1)
    print(f"{len(manifest['files'])} resource files -> {OUT}")
    for f in manifest['files']:
        print(f['path'], f['bytes'], f['sha256'][:12])
