#!/usr/bin/env python3
"""MDeck UI cycle 3: re-grid 04 Live Data into design zone x180..1140 (proven key row x316..1124 only).
6 cards 306x204 at x196..1140 (3 cols, 13px gaps; 2 rows, 14px gap),
>=76x76 targets, left/right rails display-only. Hero (p3r7) untouched:
this script renders 04 only. Geometry mirrored in layout.py,
checked by check_ui.py. Bars are scaled: label under each bar is the
full-scale range, fill = value / full-scale (0-based)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import render2 as R
from render2 import *
from render3 import rail
from render4 import left_rail

# (name, value, unit, full-scale) — fill fraction = value/full-scale
ITEMS = [('Oil', 104, '°C', 150), ('Coolant', 96, '°C', 150),
         ('Boost', 18.4, 'psi', 30), ('Oil pressure', 4.2, 'bar', 8),
         ('Intake air', 31, '°C', 80), ('Gearbox', 88, '°C', 150)]
GX, GY, DX, DY, CW, CH = 196, 64, 319, 218, 306, 204

def livedata():
    im, d = canvas(); header(d, 'Home  ›  Live Data', 'Mock · no connector', WARN)
    left_rail(d, 'Mock', ['6 values', 'tap? = graph', 'no connector'])
    for i, (name, val, unit, full) in enumerate(ITEMS):
        col, row = i % 3, i // 3
        x, y = GX + col * DX, GY + row * DY
        box = (x, y, x + CW, y + CH)
        rr(d, box, 20, fill=PANEL2 if i == 0 else PANEL, outline=LINE)
        txt(d, x + 26, y + 24, name.upper(), XB(15), MUT, spacing=2)
        s = f'{val:g}'
        txt(d, x + 26, y + 56, s, XB(64), TXT)
        txt(d, x + 30 + tw(d, s, XB(64)), y + 98, unit, B(20), MUT)
        bw = CW - 52
        rr(d, (x + 26, y + 150, x + 26 + bw, y + 162), 6, fill=(35, 48, 64))
        rr(d, (x + 26, y + 150, x + 26 + bw * val / full, y + 162), 6, fill=ACC)
        txt(d, x + 26, y + 172, '0', SB(15), MUT)
        txt(d, x + CW - 26, y + 172, f'{full:g} {unit}', SB(15), MUT, anchor='ra')
        if i == 0:
            focus(d, box, 20)
    rail(d, [('Oil (example)', '104°C', WARN), ('Boost (example)', '18.4 psi', TXT),
             ('Face', 'Native concept', WARN)])
    footer(d, [('Tap', 'graph'), ('Rotate', 'value'), ('Press', 'graph'),
               ('Back', 'home')], 'Mock values · no connector · scalings unverified')
    save(im, '04-livedata.png')

if __name__ == '__main__':
    livedata()
