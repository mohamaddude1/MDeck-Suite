#!/usr/bin/env python3
"""Phase 11 day-palette completeness: render every screen in day mode.

01/02 day renders are hand-built (render7.py, Phase 5) and kept. For
03-25 this re-runs the exact night screen functions with the day
palette swapped into every render module's globals, so geometry, text
and focus are identical to the night finals by construction -- only
colour changes. Clock reads 10:43 and the footer carries
'Day concept · switch trigger TBD' (switch trigger still undecided, C-19).
Installer day screens carry the same tag under the content card.

Hardcoded night fills in the screen functions (fault/warn/disabled/
track/rail-outline/primary-sub) are exact-colour remapped after the
render; swatch name pills (dark pill, night-white label) are repainted
with a white label, as in the hand-built 01 day render's icon fix.
Output: design/states/<stem>-day.png for 03-25 plus
states/day-contact-sheet.png (all 25, incl. hand-built 01/02).
Day palette = layout.py D_* (checker re-checks contrast, 36/36).
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import render2 as R
import render3, render4, render5, render6
from PIL import Image, ImageDraw, ImageFont

DESIGN = os.path.join(os.path.dirname(__file__), '..')
STATES = os.path.join(DESIGN, 'states')
os.makedirs(STATES, exist_ok=True)

DAY = dict(BG=(233, 238, 244), PANEL=(255, 255, 255),
           PANEL2=(219, 232, 246), LINE=(178, 194, 212),
           TXT=(13, 22, 36), MUT=(52, 68, 88), DIM=(70, 86, 106),
           ACC=(0, 84, 168), OK=(0, 100, 60), FAULT=(178, 16, 52),
           WARN=(138, 62, 0))
# hardcoded night fills -> day equivalents (layout D_* fills/track)
REMAP = {(46, 24, 32): (252, 228, 233),    # fault fill
         (46, 32, 18): (252, 240, 214),    # warn fill
         (13, 17, 24): (226, 232, 240),    # disabled fill
         (30, 38, 50): (178, 194, 212),    # rail/disabled outline
         (35, 48, 64): (203, 216, 230),    # gauge/bar track
         (10, 40, 70): (214, 232, 250)}    # primary sublabel

_captured = []

def _capture_save(im, name):
    _captured.append((im.copy(), name))

def _capture_save_as(im, name, w, h):
    _captured.append((im.copy(), name))

def _day_canvas():
    im = Image.new('RGB', (R.W * R.S, R.H * R.S), DAY['BG'])
    return im, ImageDraw.Draw(im, 'RGBA')

def _patch():
    orig_header, orig_footer = R.header, R.footer
    for mod in (R, render3, render4, render5, render6):
        for k, v in DAY.items():
            if hasattr(mod, k):
                setattr(mod, k, v)
        mod.canvas = _day_canvas
        mod.header = lambda d, crumb, status, dot=None, clock='10:43 ex.', \
            _h=orig_header: _h(d, crumb, status,
                               dot if dot is not None else DAY['OK'],
                               clock='10:43 ex.')
        def footer(d, hints, right='', _f=orig_footer):
            tag = 'Day concept · switch trigger TBD'
            _f(d, hints, f'{right} · {tag}' if right else tag)
        mod.footer = footer
        mod.save = _capture_save
        # Substitute hardcoded night fills at draw time (not post-remap)
        # so text anti-aliasing blends with the day fill, no dark halo.
        orig_rr, orig_line = R.rr, R.line
        def rr(d, box, r, fill=None, outline=None, width=1, _f=orig_rr):
            _f(d, box, r, fill=REMAP.get(fill, fill),
               outline=REMAP.get(outline, outline), width=width)
        def line(d, pts, fill, width=2, _f=orig_line):
            _f(d, pts, REMAP.get(fill, fill), width=width)
        mod.rr, mod.line = rr, line
    render6.save_as = _capture_save_as
    # render3 rail / render4 left_rail read their module globals (patched
    # above); hero paste is palette-independent (dark car on light panel).

def _remap(im):
    px = im.load()
    lut = {}
    data = list(im.getdata())
    out = []
    for p in data:
        q = lut.get(p)
        if q is None:
            q = REMAP.get(p, p)
            lut[p] = q
        out.append(q)
    im.putdata(out)
    return im

F = '/usr/share/fonts/truetype/noto/'
def _label(im, box, text, size, anchor='la'):
    """Repaint a dark swatch pill + white label at final scale, 4x SS."""
    x0, y0, x1, y1 = box
    ss = 4
    layer = Image.new('RGBA', ((x1 - x0) * ss, (y1 - y0) * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([0, 0, (x1 - x0) * ss - 1, (y1 - y0) * ss - 1],
                        radius=7 * ss, fill=(10, 14, 20, 235))
    font = ImageFont.truetype(F + 'NotoSansDisplay-ExtraBold.ttf',
                              size * ss)
    if anchor == 'ra':
        d.text(((x1 - x0 - 10) * ss, 5 * ss), text, font=font,
               fill=(244, 247, 251), anchor='ra')
    else:
        d.text((10 * ss, 5 * ss), text, font=font, fill=(244, 247, 251))
    im.paste(layer.resize((x1 - x0, y1 - y0), Image.LANCZOS),
             (x0, y0), layer.resize((x1 - x0, y1 - y0), Image.LANCZOS))

def _fix_swatches(stem, im):
    if stem == '05-settings':
        for i, (name, w) in enumerate((('M DARK', 88), ('GRAPHITE', 108),
                                       ('COPPER', 94))):
            x = 722 + i * 134
            _label(im, (x + 8, 248, x + 8 + w, 276), name, 15)
        _label(im, (722 + 44, 206, 722 + 120, 232), 'SELECTED', 15,
               anchor='ra')
    if stem == '24-onboard-accent':
        for i, (name, w) in enumerate((('M DARK', 96), ('GRAPHITE', 112),
                                       ('COPPER', 100))):
            x = 196 + i * 308
            _label(im, (x + 16, 282, x + 16 + w, 314), name, 15)
        # SELECTED tag sits on the red third: white on a dark pill
        _label(im, (196 + 176, 198, 196 + 284, 224), 'SELECTED', 15,
               anchor='ra')
        # Day selected outline is dark, not white: repaint the subtitle
        d = ImageDraw.Draw(im)
        d.rectangle([226, 134, 1130, 162], fill=DAY['PANEL'])
        font = ImageFont.truetype(F + 'NotoSansDisplay-SemiBold.ttf', 17)
        d.text((228, 136), 'Tools (266) only. Dark inner = selected '
               '· blue ring = focus · blue spine = primary (no HU fill).',
               font=font, fill=DAY['MUT'])

PRIMARY_SUBS = {'14-installer-inventory': 'CLI --dry-run next',
                '15-installer-dryrun': 'manual SSH copy out'}

def _installer_tag(im, stem=''):
    if stem in PRIMARY_SUBS:
        d0 = ImageDraw.Draw(im)
        f0 = ImageFont.truetype(F + 'NotoSansDisplay-SemiBold.ttf', 15)
        d0.text((1042, 738), PRIMARY_SUBS[stem], font=f0,
                fill=(244, 247, 251), anchor='ma')
    d = ImageDraw.Draw(im)
    # Step circles for upcoming steps are direct-ellipse night track
    # fill; repaint light with a readable number (done/active keep
    # their blue fill + light label; previous steps are panel2).
    for i in range(5):
        y = 176 + i * 80
        if im.getpixel((90, y + 16)) == (203, 216, 230):
            d.ellipse([84, y, 116, y + 32], fill=(203, 216, 230))
            font = ImageFont.truetype(
                F + 'NotoSansDisplay-ExtraBold.ttf', 16)
            d.text((100, y + 3), str(i + 1), font=font,
                   fill=DAY['MUT'], anchor='ma')
    font = ImageFont.truetype(F + 'NotoSansDisplay-SemiBold.ttf', 15)
    # RC15-03: y660, not 666 -- content card ends y656 and the
    # focused-button outer ring starts y681 (buttons y688-7),
    # so the 15px tag clears both; at 666 the 16-day focused
    # Back ring obscured the tag's descenders.
    d.text((356, 660), 'Day concept · switch trigger TBD · example values',
           font=font, fill=DAY['DIM'])

SCREENS = [
    ('03-fullscan', render4.fullscan, (1440, 540)),
    ('04-livedata', render5.livedata, (1440, 540)),
    ('05-settings', render4.settings, (1440, 540)),
    ('06-scan-progress', render4.scan_progress, (1440, 540)),
    ('07-fault-detail', render4.fault_detail, (1440, 540)),
    ('08-boost-warning', R.boost_warning, (1440, 540)),
    ('09-diagnostics-busy', R.status_busy, (1440, 540)),
    ('10-launch', render3.launch, (1440, 540)),
    ('11-strobe', render3.strobe, (1440, 540)),
    ('12-service-tools', render3.service, (1440, 540)),
    ('13-updates', render3.updates, (1440, 540)),
    ('14-installer-inventory', render6.inst_inventory, (1280, 800)),
    ('15-installer-dryrun', render6.inst_dryrun, (1280, 800)),
    ('16-installer-backup', render6.inst_backup, (1280, 800)),
    ('17-installer-progress', render6.inst_progress, (1280, 800)),
    ('18-installer-verify', render6.inst_verify, (1280, 800)),
    ('19-installer-rollback', render6.inst_rollback, (1280, 800)),
    ('20-installer-gate', render6.inst_gate, (1280, 800)),
    ('21-onboard-welcome', render6.ob_welcome, (1440, 540)),
    ('22-onboard-touch', render6.ob_touch, (1440, 540)),
    ('23-onboard-scan', render6.ob_scan, (1440, 540)),
    ('24-onboard-accent', render6.ob_accent, (1440, 540)),
    ('25-onboard-done', render6.ob_done, (1440, 540)),
]

def main(argv=None):
    # Phase 13 perf: --only 05,09,12 re-renders just those day
    # screens (contact sheet skipped; full run regenerates it).
    argv = sys.argv[1:] if argv is None else argv
    only = None
    if argv[:1] == ['--only'] and len(argv) == 2:
        only = {s.strip() for s in argv[1].split(',') if s.strip()}
    screens = [s for s in SCREENS
               if only is None or s[0][:2] in only or s[0] in only]
    if only is not None and len(screens) != len(only):
        raise SystemExit(f'--only {sorted(only)} matched '
                         f'{[s[0] for s in screens]}')
    _patch()
    for stem, fn, (w, h) in screens:
        R.W, R.H, R.S = w, h, (2 if w == 1280 else 3)
        _captured.clear()
        fn()
        assert len(_captured) == 1, (stem, _captured)
        im, name = _captured[0]
        assert name == stem + '.png', (stem, name)
        im = im.resize((w, h), Image.LANCZOS)
        im = _remap(im)
        _fix_swatches(stem, im)
        if w == 1280:
            _installer_tag(im, stem)
        out = os.path.join(STATES, stem + '-day.png')
        im.save(out)
        print(out, im.size)
    if only is None:
        contact_sheet()

def contact_sheet():
    stems = ['01-launcher', '02-boost'] + [s for s, _, _ in SCREENS]
    cols, cw, ch, title_h, label_h = 5, 760, 470, 80, 44
    sheet = Image.new('RGB', (cols * cw, title_h + 5 * ch), (233, 238, 244))
    d = ImageDraw.Draw(sheet)
    bold = ImageFont.truetype(F + 'NotoSansDisplay-Bold.ttf', 34)
    reg = ImageFont.truetype(F + 'NotoSansDisplay-Regular.ttf', 22)
    d.text((28, 18), 'MDeck Suite — day palette, all 25 screens '
           '(concept, switch trigger TBD, 10:43)', fill=(13, 22, 36), font=bold)
    d.text((28, 56), 'Same geometry/text/focus as night finals; '
           '01/02 hand-built, 03-25 palette-swap renders (render_day.py).',
           fill=(52, 68, 88), font=reg)
    small = ImageFont.truetype(F + 'NotoSansDisplay-Bold.ttf', 24)
    for i, stem in enumerate(stems):
        x, y = (i % cols) * cw, title_h + (i // cols) * ch
        d.rectangle([x + 8, y + 8, x + cw - 8, y + ch - 8],
                    outline=(178, 194, 212), width=2)
        d.text((x + 20, y + 14), stem + '-day.png',
               fill=(0, 84, 168), font=small)
        im = Image.open(os.path.join(STATES, stem + '-day.png')).convert('RGB')
        box_w, box_h = cw - 32, ch - label_h - 44
        im.thumbnail((box_w, box_h), Image.LANCZOS)
        sheet.paste(im, (x + (cw - im.width) // 2,
                         y + label_h + 36 + (box_h - im.height) // 2))
    out = os.path.join(STATES, 'day-contact-sheet.png')
    sheet.save(out)
    print(out, sheet.size)

if __name__ == '__main__':
    main()
