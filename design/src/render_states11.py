#!/usr/bin/env python3
"""Phase 11 state-coverage additions -> design/states/ (5 PNGs).

Closes host-fixable gaps from audit C-13 / state matrix: strobe ready
(parked, Start enabled but never default), updates explains-only,
installer per-app first-open checklist, foreign-connector refusal,
onboarding scan gateway-busy (Run disabled, Later default). Same
geometry/focus rules as base screens (layout.py); values are example
state, labelled on screen. Shipped truth unchanged: 265 gates OFF,
273 absent, 264 first-open unproven, foreign never deleted.
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import render2 as R
from render2 import *
import render3, render6
from render3 import shell, bigbtn, rail
from render6 import i_shell, i_btn, hu_shell, hu_btn, hu_footer, HBACK

STATES = os.path.join(os.path.dirname(__file__), '..', 'states')
os.makedirs(STATES, exist_ok=True)
R.OUT = STATES
render6.OUT = STATES

def strobe_ready():
    R.W, R.H, R.S = 1440, 540, 3
    im, d = shell('Home  ›  Strobe (parked only) 265', 'Gates OFF in bundle', WARN)
    txt(d, 110, 110, 'Park', XB(28), WARN, anchor='ma')
    txt(d, 110, 150, 'ready', SB(15), MUT, anchor='ma')
    txt(d, 228, 88, 'Strobe (parked only) 265', XB(40), TXT)
    txt(d, 228, 140, 'Native gate concept. Shipped 265: Park/speed gates OFF — parked discipline is yours.', SB(16), WARN)
    gates = [('Gear (example)', 'P — parked', WARN), ('Speed (example)', '0 km/h', WARN),
             ('Lights (example)', 'Auto', WARN)]
    for i, (n, v, c) in enumerate(gates):
        y = 196 + i * 52
        d.ellipse([228 * S, (y + 4) * S, 244 * S, (y + 20) * S], fill=c)
        txt(d, 260, y, n, B(19), TXT); txt(d, 420, y, v, B(19), c)
    txt(d, 790, 196, 'Pattern preview', SB(15), MUT)
    for i in range(6):
        d.ellipse([(790 + i * 52) * S, 232 * S, (822 + i * 52) * S, 264 * S],
                  fill=ACC if i % 2 == 0 else (35, 48, 64))
    txt(d, 790, 282, 'Preview only — lights off', SB(15), DIM)
    # Start enabled in the concept gate, but Back stays default focus:
    # a write/start action is never the default (STATE_NEVER_DEFAULT).
    bigbtn(d, (196, 352, 556, 440), 'Start', enabled=True,
           sub='confirm first · STOP hands back', primary=True)
    bigbtn(d, (570, 352, 722, 440), 'Back', focused=True)
    rail(d, [('Shipped gate', 'OFF — no interlock', FAULT),
             ('Hand-back', 'STOP in app', ACC), ('Pattern', '—', DIM)])
    footer(d, [('Tap', 'choose'), ('Rotate', 'choose'),
               ('Press', 'choose'), ('Back', 'home')],
           'Example · native gate concept · shipped gates OFF, no interlock')
    save(im, '11-strobe-ready.png')

def updates_explains():
    R.W, R.H, R.S = 1440, 540, 3
    im, d = shell('Home  ›  Updates', 'Future · 273 reserved', WARN)
    txt(d, 110, 110, '273', XB(34), ACC, anchor='ma')
    txt(d, 110, 154, 'reserved', SB(15), MUT, anchor='ma')
    txt(d, 228, 88, 'Updates', XB(40), TXT)
    rr(d, (228, 150, 1108, 250), 16, fill=(46, 32, 18), outline=LINE)
    txt(d, 256, 168, 'Check now explains only.', XB(24), WARN)
    txt(d, 256, 206, 'No update channel in v1 (273 reserved). Nothing was checked, nothing installs.',
        SB(16), MUT)
    rows = [('MDeck Suite', '9.3.x slim/full · no update check in v1', WARN),
            ('Last check', 'never · no check in v1', MUT)]
    for i, (n, v, c) in enumerate(rows):
        y = 272 + i * 42
        txt(d, 228, y, n, B(20), TXT)
        txt(d, 520, y + 2, v, SB(16), c)
    bigbtn(d, (196, 352, 556, 440), 'Check now', enabled=False,
           sub='future · explains, installs nothing', primary=True)
    bigbtn(d, (570, 352, 722, 440), 'Back', focused=True)
    rail(d, [('Install', 'Parked only', WARN),
             ('While driving', 'Never', ACC), ('Rollback (example)', 'Kept', WARN)])
    footer(d, [('Tap', 'choose'), ('Rotate', 'choose'),
               ('Press', 'choose'), ('Back', 'home')],
           'Example · nothing installs while driving')
    save(im, '13-updates-explains.png')

def onboard_scan_busy():
    R.W, R.H, R.S = 1440, 540, 3
    im, d = hu_shell(3, 'First scan (example)?', 'Gateway busy · example')
    rows = [('Gateway busy', 'another app holds the car link — no queue, nothing starts by itself', WARN),
            ('Fault codes (264)', 'exact-36 seed shipped (units.prefs) · delete seed to re-discover', WARN),
            ('Read-only scan', 'never clears · clearing is extra 105 (personal-only), separate confirm', ACC)]
    for i, (a, b, c) in enumerate(rows):
        y = 152 + i * 72
        d.ellipse([228 * S, (y + 8) * S, 248 * S, (y + 28) * S], fill=c)
        txt(d, 268, y, a, XB(24), TXT)
        txt(d, 268, y + 36, b, SB(16), MUT)
    txt(d, 452, 352, 'Wait for the link to free up, or tap Later — the guide continues either way.',
        SB(15), DIM)
    hu_btn(d, HBACK, 'Later', focused=True)
    # Run disabled: grey, reason on the button, tap explains (never silent)
    box = (620, 386, 1140, 474)
    rr(d, box, 16, fill=(13, 17, 24), outline=(30, 38, 50))
    rr(d, (630, 404, 636, 456), 3, fill=(35, 48, 64))  # dim primary spine
    txt(d, 880, 404, 'Run first scan', XB(24), MUT, anchor='ma')
    txt(d, 880, 440, 'gateway busy — try again when free', SB(15), WARN,
        anchor='ma')
    hu_footer(d, 'Example · guide concept · seed shipped')
    render6.save_as(im, '23-onboard-scan-busy.png', 1440, 540)

def installer_firstopen():
    im, d = i_shell(5, 'First open check',
                    'Parked, one app at a time. Example checklist — not car-proven (0/11 as a set).',
                    chip='NBTevo_W20204I (example)', chip_col=WARN)
    apps = [(260, 'Gauges', 'To open', MUT), (261, 'Shift', 'To open', MUT),
            (262, 'Warm-up', 'To open', MUT), (263, 'Launch', 'To open', MUT),
            (264, 'Fault codes', 'To open — unproven', WARN),
            (265, 'Strobe (parked only)', 'To open · gates OFF', WARN),
            (266, 'Tools', 'To open', MUT), (267, 'Service', 'To open', MUT),
            (268, 'Save diagnostics', 'To open', MUT),
            (269, 'Sport', 'To open', MUT), (270, 'RoadJet', 'To open', MUT)]
    for i, (conn, name, state, col) in enumerate(apps):
        col_i, row_i = divmod(i, 6)
        x = 356 + col_i * 444
        y = 216 + row_i * 72
        rr(d, (x, y, x + 432, y + 60), 14, fill=PANEL, outline=LINE)
        txt(d, x + 20, y + 16, str(conn), MO(17), MUT)
        txt(d, x + 76, y + 8, name, B(17), TXT)
        txt(d, x + 76, y + 34, state, SB(15), col)
    txt(d, 356, 656 - 24, '264 HealthOwlFS first-open on W20204I is the unproven one — open it parked, alone.',
        SB(15), WARN)
    i_btn(d, render6.BACK, 'Restore backup…', sub='manual SSH restore')
    i_btn(d, render6.SEC, 'Copy summary', sub='no GUI · note hashes yourself')
    i_btn(d, render6.PRIM, 'Done', 'primary', focused=True)
    render6.save_as(im, '18-installer-firstopen.png', 1280, 800)

def installer_foreign():
    im, d = i_shell(-1, 'Refused — nothing changed',
                    'Foreign connector / diagbridge found. Example state.',
                    chip='NBTevo_W20204I (example)', chip_col=WARN)
    rr(d, (356, 216, 1232, 400), 16, fill=(46, 24, 32), outline=LINE)
    txt(d, 388, 240, 'FOUND (EXAMPLE)', XB(15), DIM, spacing=2)
    txt(d, 388, 264, 'Foreign app on a 260–274 connector', XB(28), FAULT)
    txt(d, 388, 312, 'or a foreign diagbridge. The installer stops here — it never deletes foreign apps.',
        SB(17), MUT)
    txt(d, 388, 344, 'Personal-only apps (271/272/105) also refuse without --allow-personal-only.',
        SB(17), MUT)
    txt(d, 356, 428, 'What to do next', XB(22), TXT)
    for i, s in enumerate([
            'Note the exact folder name + connector, then stop. Do not delete it.',
            'Remove or renumber the foreign app yourself, or pick a free set.',
            'Re-run the PC dry-run; the refusal itself changed nothing.']):
        d.ellipse([356 * R.S, (478 + i * 52) * R.S, 384 * R.S,
                   (506 + i * 52) * R.S], fill=ACC)
        txt(d, 370, 480 + i * 52, str(i + 1), XB(16), BG, anchor='ma')
        txt(d, 404, 478 + i * 52, s, SB(18), TXT)
    i_btn(d, render6.SEC, 'Copy details', sub='no GUI · note it yourself')
    i_btn(d, render6.PRIM, 'Close', 'primary', focused=True)
    render6.save_as(im, '20-installer-foreign.png', 1280, 800)

if __name__ == '__main__':
    strobe_ready(); updates_explains(); onboard_scan_busy()
    installer_firstopen(); installer_foreign()
