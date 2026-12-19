#!/usr/bin/env python3
"""MDeck Phase 5 state renders -> design/states/ (10 PNGs).

Missing states only: loading / stale / partial-error / gate-blocked /
busy / day palette (HU 1440x540) + installer no-car / install-error
(1280x800). Same design system + geometry as finals (layout.py);
values are mock/example state, labelled on screen where illustrative.
Stale rule (CalgonDD MBOOST guide): past the stale limit show --,
never freeze the last number as if live. Day palette = layout.py
DAY_TEXT_PAIRS (checker re-checks contrast both modes)."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import render2 as R
from render2 import (XB, B, SB, MO, rr, txt, tw, line, tri, icon, ECUS,
                     BG, PANEL, PANEL2, LINE, TXT, MUT, DIM, ACC, OK,
                     FAULT, WARN)
from hero import render_car
import hero_art
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(__file__), '..', 'states')
os.makedirs(OUT, exist_ok=True)
S = 3

DAY = dict(bg=(233,238,244), panel=(255,255,255), panel2=(219,232,246),
           line=(178,194,212), txt=(13,22,36), mut=(52,68,88),
           dim=(70,86,106), acc=(0,84,168), ok=(0,100,60),
           fault=(178,16,52), warn=(138,62,0), track=(203,216,230))
NIGHT = dict(bg=BG, panel=PANEL, panel2=PANEL2, line=LINE, txt=TXT,
             mut=MUT, dim=DIM, acc=ACC, ok=OK, fault=FAULT, warn=WARN,
             track=(35,48,64))

def canvas(p):
    R.W, R.H, R.S = 1440, 540, S
    im = Image.new('RGB', (1440*S, 540*S), p['bg'])
    return im, ImageDraw.Draw(im, 'RGBA')

def header(d, p, crumb, status, dot=None, clock='20:43 ex.'):
    tri(d, 38, 24)
    txt(d, 96, 17, 'MDECK', XB(19), p['txt'])
    txt(d, 96+tw(d, 'MDECK ', XB(19)), 17, 'SUITE', XB(19), p['acc'])
    txt(d, 268, 20, crumb, SB(16), p['mut'])
    w = tw(d, status, B(15)) + 44
    rr(d, (1440-158-w, 14, 1440-158, 44), 15, fill=p['panel'],
       outline=p['line'])
    d.ellipse([(1440-142-w)*S, 25*S, (1440-132-w)*S, 35*S],
              fill=dot or p['warn'])
    txt(d, 1440-124-w, 20, status, B(15), p['txt'])
    txt(d, 1402, 20, clock, B(15), p['dim'], anchor='ra')

def footer(d, p, hints, right=''):
    # C13-03: plain DISPLAY ONLY legend text, no button-styled chips
    # (see render2.footer). Nothing here is a tap target.
    # Phase 18 touch truth (mirror render2.footer): proven controller
    # keys first; Tap demoted last as Tap? in warn (Fix2 C18-02:
    # no Swipe hint advertised, no Prev/Next tap targets) --
    # touch beyond proven key row x316..1124 is UNVERIFIED.
    touch_keys = ('Tap', 'Swipe')
    hints = ([h for h in hints if h[0] not in touch_keys]
             + [h for h in hints if h[0] in touch_keys])
    x = 38
    txt(d, x, 502, 'DISPLAY ONLY', XB(15), p['warn'])
    x += tw(d, 'DISPLAY ONLY', XB(15)) + 18
    for i, (k, v) in enumerate(hints):
        if k in touch_keys:
            k = k + '?'
            txt(d, x, 502, k, B(15), p['warn'])
        else:
            txt(d, x, 502, k, B(15), p['txt'])
        x += tw(d, k, B(15)) + 8
        txt(d, x, 502, v, SB(15), p['mut']); x += tw(d, v, SB(15))
        if i < len(hints) - 1:
            txt(d, x, 502, '  ·  ', SB(15), p['dim'])
            x += tw(d, '  ·  ', SB(15))
    if right:
        txt(d, 1402, 502, right, SB(15), p['mut'], anchor='ra')

def focus_ring(d, p, box, r=18):
    rr(d, (box[0]-3, box[1]-3, box[2]+3, box[3]+3), r+3,
       outline=p['acc']+(70,), width=7)
    rr(d, box, r, outline=p['acc'], width=3)
    x, y0, y1 = box[0]+7, box[1]+18, box[3]-18
    seg = (y1-y0)/3
    for i, c in enumerate([(81,167,213), (36,86,200), (226,39,57)]):
        rr(d, (x, y0+i*seg, x+5, y0+(i+1)*seg-2), 2, fill=c)

def save(im, name, w=1440, h=540):
    im.resize((w, h), Image.LANCZOS).save(os.path.join(OUT, name))
    print(name, (w, h))

def gauge(d, p, box, label, addr, val, state='live'):
    """val None -> -- (loading/stale: never a frozen number)."""
    rr(d, box, 20, fill=p['panel'], outline=p['line'])
    cx = (box[0]+box[2])/2; cy = box[1]+212; r = 132
    txt(d, cx, box[1]+24, label, XB(15), p['mut'], anchor='ma', spacing=2)
    txt(d, cx, box[1]+48, addr, MO(15), p['acc'], anchor='ma')
    d.arc([(cx-r)*S, (cy-r)*S, (cx+r)*S, (cy+r)*S], 150, 390,
          fill=p['track'], width=int(17*S))
    if val is not None:
        d.arc([(cx-r)*S, (cy-r)*S, (cx+r)*S, (cy+r)*S], 150,
              150+240*val/30, fill=p['acc'], width=int(17*S))
    for v in (0, 10, 20, 30):
        a = math.radians(150+240*v/30)
        txt(d, cx+math.cos(a)*(r+30), cy+math.sin(a)*(r+30)-9, str(v),
            B(15), p['mut'], anchor='ma')
    if val is None:
        txt(d, cx, cy-58, '--', XB(84), p['dim'], anchor='ma')
        txt(d, cx, cy+42, state.upper(), XB(15), p['warn'],
            anchor='ma', spacing=3)
    else:
        txt(d, cx, cy-58, f'{val:.1f}', XB(84), p['txt'], anchor='ma')
        txt(d, cx, cy+42, 'PSI', XB(15), p['mut'], anchor='ma', spacing=4)

def boost_centre(d, p, big, big_col, sub, mid, mid_sub, low, low_sub):
    box = (590, 64, 850, 486)
    rr(d, box, 20, fill=p['panel'], outline=p['line'])
    txt(d, 720, 104, 'BANKS', XB(14), p['mut'], anchor='ma', spacing=3)
    txt(d, 720, 132, big, XB(56), big_col, anchor='ma')
    txt(d, 720, 202, sub, B(18), p['mut'], anchor='ma')
    line(d, [(640, 258), (800, 258)], p['line'], 2)
    txt(d, 720, 282, mid, XB(44), p['txt'], anchor='ma')
    txt(d, 720, 338, mid_sub, SB(16), p['mut'], anchor='ma')
    txt(d, 720, 396, low, XB(30), p['txt'], anchor='ma')
    txt(d, 720, 438, low_sub, SB(15), p['mut'], anchor='ma')
    focus_ring(d, p, box, 20)

# ---- 02 loading: no sample yet, both banks --, no headline invented ----
def boost_loading():
    p = NIGHT; im, d = canvas(p)
    header(d, p, 'Home  ›  Gauges', 'Reading…', p['warn'])
    gauge(d, p, (38, 64, 570, 486), 'LEFT BANK', '0x13', None, 'reading')
    gauge(d, p, (870, 64, 1402, 486), 'RIGHT BANK', '0x12', None, 'reading')
    boost_centre(d, p, 'Δ -- psi', p['dim'], 'Waiting for both banks',
                 '--', 'rpm · gear', '-- / --', 'Oil / coolant °C')
    footer(d, p, [('Tap', 'hold peak'), ('Rotate', 'page'),
                  ('Press', 'hold peak'), ('Back', 'home')],
           'Native concept · shipped 260 right bank only')
    save(im, '02-boost-loading.png')

# ---- 02 stale: left bank silent >3 s, headline unknown, no fallback ----
def boost_stale():
    p = NIGHT; im, d = canvas(p)
    header(d, p, 'Home  ›  Gauges', 'Left bank stale', p['warn'])
    gauge(d, p, (38, 64, 570, 486), 'LEFT BANK', '0x13', None, 'no answer')
    gauge(d, p, (870, 64, 1402, 486), 'RIGHT BANK', '0x12', 18.1)
    boost_centre(d, p, 'Δ -- psi', p['warn'], 'Balance unknown',
                 '4,850', 'rpm · Gear 4', '104°C / 96°C', 'Oil / coolant')
    footer(d, p, [('Tap', 'hold peak'), ('Rotate', 'page'),
                  ('Press', 'hold peak'), ('Back', 'home')],
           'Example · DME left 0x13 no answer')
    save(im, '02-boost-stale.png')

# ---- 02 day palette ----
def boost_day():
    p = DAY; im, d = canvas(p)
    header(d, p, 'Home  ›  Gauges', 'Day concept · example', clock='10:43 ex.')
    gauge(d, p, (38, 64, 570, 486), 'LEFT BANK', '0x13', 18.4)
    gauge(d, p, (870, 64, 1402, 486), 'RIGHT BANK', '0x12', 18.1)
    boost_centre(d, p, 'Δ 0.3 psi', p['ok'], 'Matched · lower 18.1 psi',
                 '4,850', 'rpm · Gear 4', '104°C / 96°C', 'Oil / coolant')
    footer(d, p, [('Tap', 'hold peak'), ('Rotate', 'page'),
                  ('Press', 'hold peak'), ('Back', 'home')],
           'Shipped 260 right bank 0x12 only · Day concept · switch trigger TBD')
    save(im, '02-boost-day.png')

# ---- 01 day palette (same geometry as final launcher) ----
def launcher_day():
    p = DAY; im, d = canvas(p)
    header(d, p, 'Home', 'Day concept · example', clock='10:43 ex.')
    rr(d, (38, 64, 640, 486), 20, fill=p['panel'], outline=p['line'])
    txt(d, 66, 84, hero_art.eyebrow(), XB(15), p['acc'], spacing=2)
    txt(d, 66, 104, 'M5', XB(54), p['txt'])
    txt(d, 66+tw(d, 'M5 ', XB(54)), 104, 'F90', XB(54), p['acc'])
    txt(d, 68, 162, hero_art.caption(), SB(15), p['mut'])
    # dark blueprint plate in both palettes (hero_art): light lineart
    # reads identically day/night; checker day-hero band stays dark.
    hero_art.hero_side_paste(im, (58, 196, 620, 424), S)
    txt(d, 66, 438, '36 ECUs', B(17), p['txt'])
    txt(d, 176, 438, '·', B(17), p['dim'])
    txt(d, 196, 438, '34 clear', B(17), p['ok'])
    txt(d, 292, 438, '·', B(17), p['dim'])
    txt(d, 312, 438, '2 faults', B(17), p['fault'])
    txt(d, 412, 438, '· example', B(17), p['dim'])
    tiles = [('boost', 'Gauges', 'example 18.4 / 18.1 psi'),
             ('scan', 'Fault codes', 'example · 2 faults'),
             ('live', 'Live Data', 'example · no connector'),
             ('launch', 'Launch', 'example · parked setup'),
             ('tools', 'Service', 'example · save / pull'),
             ('gear', 'Tools', 'example · M Dark · 266')]
    for i, (k, name, stat) in enumerate(tiles):
        col, row = i % 2, i // 2
        x, y = 662+col*246, 64+row*144
        box = (x, y, x+232, y+132)
        rr(d, box, 18, fill=p['panel2'] if i == 0 else p['panel'],
           outline=p['line'])
        # day icon: same glyphs as night, day accent/ink (night icon()
        # draws white details that would vanish on a light tile)
        cx, cy, r = x+40, y+42, 20
        if k == 'boost':
            d.arc([(cx-r)*S,(cy-r)*S,(cx+r)*S,(cy+r)*S],140,400,
                  fill=p['acc'],width=int(5*S))
            a=math.radians(-35)
            line(d,[(cx,cy),(cx+math.cos(a)*r*0.8,cy+math.sin(a)*r*0.8)],
                 p['txt'],5)
        elif k == 'scan':
            d.ellipse([(cx-r)*S,(cy-r)*S,(cx+r)*S,(cy+r)*S],
                      outline=p['acc'],width=int(5*S))
            line(d,[(cx-10,cy),(cx-3,cy+8),(cx+12,cy-9)],p['ok'],6)
        elif k == 'live':
            line(d,[(cx-22,cy),(cx-10,cy),(cx-4,cy-14),(cx+5,cy+13),
                    (cx+11,cy),(cx+22,cy)],p['acc'],5)
        elif k == 'gear':
            for kk in range(8):
                a=math.radians(kk*45)
                line(d,[(cx+math.cos(a)*r*0.72,cy+math.sin(a)*r*0.72),
                        (cx+math.cos(a)*r*1.05,cy+math.sin(a)*r*1.05)],
                     p['acc'],6)
            d.ellipse([(cx-11)*S,(cy-11)*S,(cx+11)*S,(cy+11)*S],
                      outline=p['acc'],width=int(5*S))
        elif k == 'launch':
            line(d,[(cx-14,cy+20),(cx-14,cy-20)],p['txt'],5)
            d.polygon([((cx-14)*S,(cy-20)*S),((cx+18)*S,(cy-11)*S),
                       ((cx-14)*S,(cy-2)*S)],fill=p['acc'])
            line(d,[(cx-20,cy+20),(cx+20,cy+20)],p['acc'],4)
        else:  # tools
            for j,yy in enumerate((cy-13,cy,cy+13)):
                line(d,[(cx-22,yy),(cx+22,yy)],p['acc'],4)
                hx=cx+(-8,10,-2)[j]
                d.ellipse([(hx-6)*S,(yy-6)*S,(hx+6)*S,(yy+6)*S],
                          fill=p['txt'])
        txt(d, x+24, y+70, name, XB(26), p['txt'])
        txt(d, x+24, y+104, stat, B(15), p['acc'] if i == 0 else p['mut'])
        if i == 0:
            focus_ring(d, p, box, 18)
    rr(d, (1154, 64, 1402, 486), 20, fill=p['panel'], outline=p['line'])
    txt(d, 1180, 88, 'STATUS', XB(15), p['dim'], spacing=3)
    y = 124
    for label, val, col in [('Oil (example)', '104°C', p['warn']),
                            ('Faults (example)', '2 present', p['fault']),
                            ('NBT-AAD foreign (ex.)', 'Detection only', p['warn'])]:
        txt(d, 1180, y, label, SB(15), p['mut'])
        txt(d, 1180, y+22, val, B(19), col); y += 86
    txt(d, 1180, 440, 'DISPLAY ONLY', XB(15), p['warn'])
    txt(d, 1180, 464, 'not tappable', SB(15), p['mut'])
    footer(d, p, [('Tap', 'open'), ('Rotate', 'choose'),
                  ('Press', 'open'), ('Back', 'return')],
           'Native concept · not shipped menus · Day concept · switch trigger TBD')
    save(im, '01-launcher-day.png')

# ---- 04 stale: two values past limit -> --, bars empty, rest live ----
def livedata_stale():
    p = NIGHT; im, d = canvas(p)
    header(d, p, 'Home  ›  Live Data', 'Mock · some stale', p['warn'])
    rr(d, (38, 64, 182, 486), 20, fill=p['panel'], outline=p['line'])
    txt(d, 110, 104, 'Mock', XB(30), p['warn'], anchor='ma')
    for i, t in enumerate(['6 values', '2 stale', 'no connector']):
        txt(d, 110, 152+i*26, t, SB(15), p['mut'], anchor='ma')
    txt(d, 110, 440, 'DISPLAY ONLY', XB(15), p['warn'], anchor='ma')
    txt(d, 110, 464, 'not tappable', SB(15), p['mut'], anchor='ma')
    items = [('Oil', '104', '°C', 104/150, '150 °C'),
             ('Coolant', '96', '°C', 96/150, '150 °C'),
             ('Boost', '--', 'psi', None, 'stale'),
             ('Oil pressure', '4.2', 'bar', 4.2/8, '8 bar'),
             ('Intake air', '31', '°C', 31/80, '80 °C'),
             ('Gearbox', '--', '°C', None, 'stale')]
    for i, (name, val, unit, frac, scale) in enumerate(items):
        col, row = i % 3, i // 3
        x, y = 196+col*319, 64+row*218
        box = (x, y, x+306, y+204)
        rr(d, box, 20, fill=p['panel2'] if i == 0 else p['panel'],
           outline=p['line'])
        txt(d, x+26, y+22, name.upper(), XB(15), p['mut'], spacing=2)
        stale = frac is None
        txt(d, x+26, y+52, val, XB(64), p['dim'] if stale else p['txt'])
        if not stale:
            txt(d, x+30+tw(d, val, XB(64)), y+96, unit, B(20), p['mut'])
        rr(d, (x+26, y+150, x+280, y+162), 6, fill=p['track'])
        if not stale:
            rr(d, (x+26, y+150, x+26+254*frac, y+162), 6, fill=p['acc'])
        txt(d, x+26, y+170, 'no answer — not live' if stale
            else f'full scale {scale}', SB(15),
            p['warn'] if stale else p['dim'])
        if i == 0:
            focus_ring(d, p, box, 20)
    rr(d, (1154, 64, 1402, 486), 20, fill=p['bg'], outline=(30,38,50))
    txt(d, 1180, 88, 'STATUS', XB(15), p['dim'], spacing=3)
    y = 124
    for label, val, col in [('Oil (example)', '104°C', p['warn']),
                            ('Boost (example)', 'Stale', p['warn']),
                            ('Face', 'Native concept', p['warn'])]:
        txt(d, 1180, y, label, SB(15), p['mut'])
        txt(d, 1180, y+22, val, B(19), col); y += 86
    txt(d, 1180, 440, 'DISPLAY ONLY', XB(15), p['warn'])
    txt(d, 1180, 464, 'not tappable', SB(15), p['mut'])
    footer(d, p, [('Tap', 'graph'), ('Rotate', 'value'),
                  ('Press', 'graph'), ('Back', 'home')],
           'Stale shows --, never frozen')
    save(im, '04-livedata-stale.png')

# ---- 03 partial: stepped aside mid-scan, no-answer != clear != fault ----
def fullscan_partial():
    p = NIGHT; im, d = canvas(p)
    header(d, p, 'Home  ›  Fault codes (264)', 'Partial · example', p['warn'])
    rr(d, (38, 64, 182, 486), 20, fill=p['panel'], outline=p['line'])
    txt(d, 110, 104, '23/36', XB(30), p['warn'], anchor='ma')
    for i, t in enumerate(['asked of 36', '20 clear · 2 faults', '1 no answer', '13 not asked']):
        txt(d, 110, 152+i*26, t, SB(15), p['mut'], anchor='ma')
    txt(d, 110, 440, 'DISPLAY ONLY', XB(15), p['warn'], anchor='ma')
    txt(d, 110, 464, 'not tappable', SB(15), p['mut'], anchor='ma')
    faults = {'BDC': '804415', 'HU': 'B7F8E5'}
    for i, name in enumerate(ECUS):
        col, row = i % 9, i // 9
        x, y = 196+col*106, 56+row*86
        box = (x, y, x+96, y+76)
        if name in faults:
            fill, tc, sub, sc, bar = (46,24,32), p['fault'], faults[name], p['fault'], p['fault']
        elif name == 'KAFAS':
            fill, tc, sub, sc, bar = (46,32,18), p['warn'], 'no ans.', p['warn'], p['warn']
        elif i < 23:
            fill, tc, sub, sc, bar = p['panel'], p['txt'], 'clear', p['ok'], None
        else:
            fill, tc, sub, sc, bar = (11,15,22), p['dim'], 'not asked', p['dim'], None
        rr(d, box, 13, fill=fill, outline=p['line'])
        if bar:
            rr(d, (x, y+12, x+5, y+64), 2, fill=bar)
        txt(d, x+12, y+9, name, XB(15), tc)
        txt(d, x+12, y+42, sub, MO(15) if name in faults else SB(15), sc)
    txt(d, 196, 412, 'Stepped aside for the car.', XB(24), p['txt'])
    txt(d, 196, 446, 'Partial is labelled partial. Nothing cleared.',
        SB(16), p['mut'])
    btn = (840, 400, 1140, 488)
    rr(d, btn, 16, fill=p['panel2'], outline=p['line'])
    txt(d, 990, 424, 'Rescan', XB(24), p['txt'], anchor='ma')
    txt(d, 990, 456, 'read-only', SB(15), p['mut'], anchor='ma')
    focus_ring(d, p, btn, 16)
    rr(d, (1154, 64, 1402, 486), 20, fill=p['bg'], outline=(30,38,50))
    txt(d, 1180, 88, 'STATUS', XB(15), p['dim'], spacing=3)
    y = 124
    for label, val, col in [('Gateway (example)', 'Free', p['warn']),
                            ('Faults', '2 present', p['fault']),
                            ('KAFAS 0x5D', 'No answer', p['warn'])]:
        txt(d, 1180, y, label, SB(15), p['mut'])
        txt(d, 1180, y+22, val, B(19), col); y += 86
    txt(d, 1180, 440, 'DISPLAY ONLY', XB(15), p['warn'])
    txt(d, 1180, 464, 'not tappable', SB(15), p['mut'])
    footer(d, p, [('Tap', 'module'), ('Rotate', 'module'),
                  ('Press', 'open'), ('Back', 'home')],
           'Example codes · read-only · nothing cleared')
    save(im, '03-fullscan-partial.png')

# ---- 10 gate-blocked while moving: Arm disabled with reason, focus Reset
def launch_gate():
    p = NIGHT; im, d = canvas(p)
    header(d, p, 'Home  ›  Launch', 'Moving — setup locked', p['warn'])
    rr(d, (38, 64, 182, 486), 20, fill=p['panel'], outline=p['line'])
    txt(d, 110, 104, '42', XB(34), p['warn'], anchor='ma')
    for i, t in enumerate(['km/h', 'Gear D', 'not parked']):
        txt(d, 110, 152+i*26, t, SB(15), p['mut'], anchor='ma')
    txt(d, 110, 440, 'DISPLAY ONLY', XB(15), p['warn'], anchor='ma')
    txt(d, 110, 464, 'not tappable', SB(15), p['mut'], anchor='ma')
    txt(d, 196, 80, 'Launch timer', XB(40), p['txt'])
    txt(d, 196, 127, 'Park to arm. Nothing arms while moving.',
        SB(17), p['warn'])
    for i, name in enumerate(['0–100 km/h', '100–200 km/h']):
        x = 196+i*270
        box = (x, 150, x+256, 238)
        rr(d, box, 16, fill=(13,17,24), outline=(30,38,50))
        txt(d, x+128, 170, name, XB(26), p['mut'], anchor='ma')
        txt(d, x+128, 208, 'locked while moving', SB(15), p['warn'], anchor='ma')
    txt(d, 196, 262, 'Best 3.4 s (example) · kept', SB(17), p['mut'])
    arm = (196, 352, 556, 440)
    rr(d, arm, 16, fill=(13,17,24), outline=(30,38,50))
    txt(d, 376, 376, 'Arm timer', XB(24), p['mut'], anchor='ma')
    txt(d, 376, 408, 'park to enable', SB(15), p['warn'], anchor='ma')
    rst = (570, 352, 722, 440)
    rr(d, rst, 16, fill=(13,17,24), outline=(30,38,50))
    txt(d, 646, 372, 'Reset', XB(22), p['mut'], anchor='ma')
    txt(d, 646, 404, 'park to use', SB(15), p['warn'], anchor='ma')
    bk = (880, 352, 1140, 440)
    rr(d, bk, 16, fill=p['panel2'], outline=p['line'])
    txt(d, 1010, 372, 'Back', XB(24), p['txt'], anchor='ma')
    txt(d, 1010, 404, 'home', SB(15), p['mut'], anchor='ma')
    focus_ring(d, p, bk, 16)
    rr(d, (1154, 64, 1402, 486), 20, fill=p['bg'], outline=(30,38,50))
    txt(d, 1180, 88, 'STATUS', XB(15), p['dim'], spacing=3)
    y = 124
    for label, val, col in [('Gate', 'Blocked', p['warn']),
                            ('Timer', 'Not armed', p['mut']),
                            ('Best (example)', '3.4 s', p['warn'])]:
        txt(d, 1180, y, label, SB(15), p['mut'])
        txt(d, 1180, y+22, val, B(19), col); y += 86
    txt(d, 1180, 440, 'DISPLAY ONLY', XB(15), p['warn'])
    txt(d, 1180, 464, 'not tappable', SB(15), p['mut'])
    footer(d, p, [('Tap', 'explains'), ('Press', 'home'),
                  ('Back', 'home')], 'Example · parked only')
    save(im, '10-launch-gate-moving.png')

# ---- 12 busy: saving diagnostics, other rows inert, Back waits ----
def service_busy():
    p = NIGHT; im, d = canvas(p)
    header(d, p, 'Home  ›  Service', 'Saving…', p['acc'])
    rr(d, (38, 64, 182, 486), 20, fill=p['panel'], outline=p['line'])
    txt(d, 110, 104, 'Busy', XB(30), p['acc'], anchor='ma')
    for i, t in enumerate(['one job', 'at a time', 'gateway held']):
        txt(d, 110, 152+i*26, t, SB(15), p['mut'], anchor='ma')
    txt(d, 110, 440, 'DISPLAY ONLY', XB(15), p['warn'], anchor='ma')
    txt(d, 110, 464, 'not tappable', SB(15), p['mut'], anchor='ma')
    rows = [('Save diagnostics (268)', 'Saving snapshot…', True),
            ('Pull logs', 'Wait for save to finish', False),
            ('Service reset (267)', 'Wait for save to finish', False),
            ('Clear faults (extra 105)', 'Wait for save · confirm parked', False)]
    for i, (name, sub, active) in enumerate(rows):
        y = 100+i*94  # Phase 13: match 12-service 84-tall rows
        box = (196, y, 1108, y+84)
        rr(d, box, 16, fill=p['panel2'] if active else (11,15,22),
           outline=p['line'] if active else (30,38,50))
        txt(d, 228, y+16, name, XB(23), p['txt'] if active else p['mut'])
        txt(d, 228, y+48, sub, SB(15), p['acc'] if active else p['mut'])
        if active:
            # progress bar: determinate fill, no spinner animation needed
            rr(d, (760, y+34, 1076, y+46), 6, fill=p['track'])
            rr(d, (760, y+34, 760+316*0.62, y+46), 6, fill=p['acc'])
            focus_ring(d, p, box, 16)
    rr(d, (1154, 64, 1402, 486), 20, fill=p['bg'], outline=(30,38,50))
    txt(d, 1180, 88, 'STATUS', XB(15), p['dim'], spacing=3)
    y = 124
    for label, val, col in [('Job', 'Saving', p['acc']),
                            ('Gateway', 'Held', p['warn']),
                            ('NBT-AAD foreign', 'Detection only', p['warn'])]:
        txt(d, 1180, y, label, SB(15), p['mut'])
        txt(d, 1180, y+22, val, B(19), col); y += 86
    txt(d, 1180, 440, 'DISPLAY ONLY', XB(15), p['warn'])
    txt(d, 1180, 464, 'not tappable', SB(15), p['mut'])
    footer(d, p, [('Tap', 'wait'), ('Press', 'wait'),
                  ('Back', 'waits, then home')],
           'Example state · one job at a time')
    save(im, '12-service-busy.png')

# ---- installer states (1280x800, render6 shell) ----
def installer_states():
    import render6 as I
    # no car found: error, nothing changed, retry primary
    im, d = I.i_shell(0, 'No car found yet',
                      'Concept plan. Checked only — nothing changed.',
                      chip='No head unit', chip_col=WARN)
    I.i_row(d, 216, 'Head unit', 'No SSH answer on ENET — check cable, HU on, IPs',
            'Not found', WARN)
    I.i_row(d, 304, 'What to check',
            'ENET seated · temporary SSH on · gateway IP noted', 'Then retry', MUT)
    I.i_row(d, 392, 'NBT-AAD foreign + your current apps',
            'Via NBTApps · detection only · untouched either way', 'Foreign', WARN)
    txt(d, 356, 512, 'Never guess a car or force a copy. Note train,', SB(17), MUT)
    txt(d, 356, 540, 'framework hashes and any clashing folder, then stop.',
        SB(17), MUT)
    # C15-01/CD14-01: refusal names the unlocked precondition --
    # no answer may mean SSH was never unlocked, not just cabling.
    rr(d, (356, 584, 1232, 656), 16, fill=PANEL2, outline=LINE)
    txt(d, 388, 610, 'SSH must already be unlocked by your tooling — MDeck does not open SSH; no Enavevo route. Stop if not.', SB(16), WARN)
    I.i_btn(d, I.BACK, 'Close')
    I.i_btn(d, I.SEC, 'Copy details', sub='no GUI · note it yourself')
    I.i_btn(d, I.PRIM, 'Check again', kind='primary', focused=True, sub='manual SSH inventory')
    im.resize((1280, 800), Image.LANCZOS).save(
        os.path.join(OUT, '14-installer-nocar.png'))
    print('14-installer-nocar.png', (1280, 800))
    # install error: stopped safely, backup/rollback offered, keep = focus
    im, d = I.i_shell(3, 'Stopped safely',
                      'A file did not verify. Restore backup before retrying.',
                      chip='NBTevo_W20204I', chip_col=WARN)
    I.i_row(d, 216, 'Backup', 'Verified before writing (example) · still kept',
            'Kept (ex.)', WARN)
    I.i_row(d, 304, 'MDeck apps', 'Copy incomplete · restore replaced folders via SSH',
            'Not installed', WARN)
    I.i_row(d, 392, 'NBT-AAD foreign + other plugins',
            'Via NBTApps · detection only · never renumbered', 'Foreign', WARN)
    txt(d, 356, 512, 'Parked only: restore the backup byte-for-byte, restart', SB(17), MUT)
    txt(d, 356, 540, 'iDrive, confirm foreign NBT-AAD detected. No half-installed set stays.',
        SB(17), MUT)
    rr(d, (68, 684, 316, 756), 10, fill=PANEL)
    txt(d, 80, 692, 'Stopped safely.', SB(15), MUT)
    txt(d, 80, 716, 'Backup still kept.', SB(15), MUT)
    I.i_btn(d, I.BACK, 'Close', focused=True)
    # C13-02: Restore backup is destructive and NEVER blue-filled on
    # any screen/state (same rule as 19-rollback); Close keeps focus,
    # Try again stays demoted until after the restore (C11-03).
    I.i_btn(d, I.SEC, 'Restore backup', sub='manual SSH restore')
    I.i_btn(d, I.PRIM, 'Try again', sub='only after restore')
    im.resize((1280, 800), Image.LANCZOS).save(
        os.path.join(OUT, '17-installer-error.png'))
    print('17-installer-error.png', (1280, 800))

if __name__ == '__main__':
    boost_loading(); boost_stale(); livedata_stale(); fullscan_partial()
    launch_gate(); service_busy(); launcher_day(); boost_day()
    installer_states()
