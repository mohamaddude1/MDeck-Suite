#!/usr/bin/env python3
"""Phase 10: MDeck UI resources that upstream payloads can accept WITHOUT
a QNX compile, generated into design/payload-resources/ as design
inputs. Phase 19 truth: bundle 9.3.17-rc1 ships a motif-free
derivative picture/previews (builder hash-pinned, generated in
framework/installable-routes/assets/); the files generated here are
the motif-free design inputs, not the shipped files. Regenerating here
does not refresh shipped bundle art (coordinator/builder does).

Design-input truth (C14-01 FIX3): these files are NOT a live install
route. Do not install the design picture/previews directly, do not
copy them to USB, and do not swap them into shipped image zips: the
bundle ships its own motif-free picture/previews (builder
hash-pinned) and any refresh must go through that builder route,
never this folder. Sizes/formats below only record what the design
inputs were drawn to (378x243 RGBA picture validated against the
upstream png_check rules; 549x484 RGB previews, SportDeck
1260x461 RGBA), so a future builder refresh starts from true inputs.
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
# C14-01 FIX3: single accent bar only. The former three-bar mark
# (even in monochrome blues) recreated the motif the shipped art
# removed, so the generator must not draw it again -- checker bans
# the mark-drawing code in this file. Shipped art is motif-free.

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
    # soft panel band + single accent bar, car is subject
    d.rounded_rectangle([10*S, 18*S, 368*S, 212*S], radius=18*S, fill=PANEL + (255,))
    # Phase 12 integration: payload-resources/ is bundle-ingested
    # (build_bundle.py extras-usb/mtools-picture.png), so it must
    # carry ONLY the original programmatic car. The PNGWing hero
    # variant lives in gitignored design/hero-art/
    # (mtools-picture-hero.png, reference/personal, the maintainer decision
    # pending; HERO-LICENCE.md) and must never be written here.
    car = render_car(348 * S)
    im.paste(car, (15 * S, 52 * S), car)
    d.rounded_rectangle([24*S, 220*S, 96*S, 226*S], radius=3*S,
                        fill=ACC + (255,))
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
    # single accent bar centred above the name (motif-free)
    bw = 120 if w < 1000 else 220
    d.rounded_rectangle([(cx-bw//2)*S, (h//2-104)*S,
                         (cx+bw//2)*S, (h//2-94)*S],
                        radius=5*S, fill=ACC + (255,))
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
    manifest = {'bundle_target': '9.3.17-rc1 slim/full: shipped '
                                  'extras-usb/mtools-picture.png is the '
                                  'motif-free derivative sha256 '
                                  'f12c3ff2851e4d8b77c39f1e0f1c87326c637f430de4a966c38b8225d9bd5530 '
                                  '(41026 B, builder hash-pinned); '
                                  'design/payload-resources/mtools-picture.png '
                                  'is the motif-free design input, not the shipped '
                                  'file; design previews NOT in bundle as-is '
                                  '(shipped previews are motif-free text art)',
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
        'size': [378, 243],
        'route': 'design input only -- do not install directly; '
                 'shipped motif-free derivative is in the bundle '
                 'extras-usb/ (builder hash-pinned)',
        'validated': 'upstream png_check.h valid_picture() rules reimplemented: PASS'})
    for folder, name, conn, size, mode, in_map in PREVIEWS:
        data = preview(folder, name, conn, size, mode)
        manifest['files'].append({
            'path': f'previews/{folder}-59000.png', 'sha256': sha(data),
            'bytes': len(data), 'size': list(size), 'mode': mode,
            'route': 'design input only -- do not install directly; '
                     'shipped preview is motif-free text art in the '
                     f'bundle {folder}_ALL_Images.zip',
            'accent_apps_map_listed_zip': in_map,
            'builder_note': 'any refresh goes through the bundle '
                            'builder + hash pin, never a hand swap '
                            'of this design file'})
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
