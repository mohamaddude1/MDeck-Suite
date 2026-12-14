#!/usr/bin/env python3
"""Phase 10 read-only probe: parse every *_screen.pak in the shipped
bundle zip (no extraction, no rebuild) to prove what the full-screen
resource format accepts. Format v2 (upstream tools/fs_pack.py +
pack_index.py): little-endian u32 words, magic 0x3150534D ('MSP1'),
version, background ARGB, component/model-default/image counts;
components 5 words each, defaults 2 each; images (id, ox, oy, w, h,
per-row RLE spans of premultiplied RGBA); then model slots, text
placements (9 words), font styles with glyph RLE; optional appended
picture index ending in 0x4950534D. A pak is 'understood' only if the
walk consumes the pack exactly (index trailer verified separately)."""
import json, os, struct, sys, zipfile

BUNDLE = os.path.join(os.path.dirname(__file__), '..', '..',
                      'framework', 'installable-routes', 'dist',
                      'mdeck-suite-9.2.1-rc1.zip')

def _image(w, at):
    iid, ox, oy, cw, ch = w[at:at+5]; at += 5
    for _ in range(ch):
        spans = w[at]; at += 1
        for _ in range(spans):
            at += 2 + w[at+1]
    return iid, ox, oy, cw, ch, at

def probe(data):
    if len(data) % 4: return {'ok': False, 'why': 'size not multiple of 4'}
    w = struct.unpack(f'<{len(data)//4}I', data)
    if w[0] != 0x3150534D: return {'ok': False, 'why': f'magic {w[0]:#x}'}
    version, bg = w[1], w[2]
    ncomp, nmod, nimg = w[3], w[4], w[5]
    at = 6 + 5 * ncomp + 2 * nmod
    ids, maxx, maxy = [], 0, 0
    try:
        for _ in range(nimg):
            iid, ox, oy, cw, ch, at = _image(w, at)
            ids.append(iid); maxx = max(maxx, ox + cw); maxy = max(maxy, oy + ch)
        images_end = at
        if version == 1:  # make_screen_pack.py: images only, then index
            nslots = ntexts = nstyles = glyphs = 0
            pack_end = at
            indexed = w[-1] == 0x4950534D
            ok = (indexed and w[-2] == nimg and w[-3] == pack_end
                  and w[-4] == images_end
                  and pack_end + 7 * nimg + 4 == len(w)) if indexed else pack_end == len(w)
            return {'ok': ok, 'version': version,
                    'background_argb': f'{bg:08X}', 'components': ncomp,
                    'model_defaults': nmod, 'images': nimg, 'image_ids': ids,
                    'max_x': maxx, 'max_y': maxy, 'slots': 0, 'texts': 0,
                    'styles': 0, 'glyphs': 0, 'indexed': indexed,
                    'pack_words': pack_end, 'words_total': len(w)}
        nslots = w[at]; at += 1 + 2 * nslots
        ntexts = w[at]; at += 1 + 9 * ntexts
        nstyles = w[at]; at += 1
        glyphs = 0
        for _ in range(nstyles):
            ng = w[at+1]; at += 2; glyphs += ng
            for _ in range(ng):
                cw, ch = w[at+4], w[at+5]; at += 6
                for _y in range(ch):
                    spans = w[at]; at += 1
                    for _s in range(spans):
                        at += 2 + w[at+1]
        pack_end = at
        indexed = w[-1] == 0x4950534D
        if indexed:
            # trailer: entries(7*nimg) + [images_end, pack_end, nimg, magic]
            ok = (w[-2] == nimg and w[-3] == pack_end and w[-4] == images_end
                  and pack_end + 7 * nimg + 4 == len(w))
        else:
            ok = pack_end == len(w)
    except IndexError:
        return {'ok': False, 'why': 'walk ran past end'}
    return {'ok': ok, 'version': version, 'background_argb': f'{bg:08X}',
            'components': ncomp, 'model_defaults': nmod, 'images': nimg,
            'image_ids': ids, 'max_x': maxx, 'max_y': maxy,
            'slots': nslots, 'texts': ntexts, 'styles': nstyles,
            'glyphs': glyphs, 'indexed': indexed,
            'pack_words': pack_end, 'words_total': len(w)}

if __name__ == '__main__':
    z = zipfile.ZipFile(BUNDLE)
    out = {}
    for name in sorted(z.namelist()):
        if name.endswith('_screen.pak'):
            out[name] = probe(z.read(name))
            r = out[name]
            print(name, 'OK' if r['ok'] else 'FAIL ' + r.get('why', ''),
                  f"v{r.get('version')} bg={r.get('background_argb')} "
                  f"comp={r.get('components')} images={r.get('images')} "
                  f"texts={r.get('texts')} styles={r.get('styles')} "
                  f"extent={r.get('max_x')}x{r.get('max_y')} indexed={r.get('indexed')}")
    dest = os.path.join(os.path.dirname(__file__), '..', 'payload-resources',
                        'pak-audit.json')
    json.dump(out, open(dest, 'w'), indent=1)
    bad = [n for n, r in out.items() if not r['ok']]
    print(f"{len(out)-len(bad)}/{len(out)} paks parse exactly; audit -> {dest}")
    sys.exit(1 if bad else 0)
