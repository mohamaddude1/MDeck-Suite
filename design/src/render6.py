#!/usr/bin/env python3
"""MDeck Phase 4: Windows installer mocks 1280x800 (14-20) + HU first-run
onboarding 1440x540 (21-25). Same design system as render2-5.
Installer: inventory-first, dry-run, backup, progress, verify, rollback,
fail-closed train gate. Mock data follows framework installer.APPS +
docs/v1-manifest.md s2 (Phase 4 fix round, rounds/p4fix/): default set is
11 apps on connectors 260-270 (260 Gauges, 261 Shift, 262 Warm-up,
263 Launch, 264 Fault codes, 265 Strobe (parked only), 266 Tools,
267 Service, 268 Save diagnostics, 269 Sport, 270 RoadJet) exactly as
the 9.3.x slim/full bundles ship them (menu text/sizes cross-checked
against bundle-manifest.json by check_ui.py at runtime, FIX2);
271 AirPlay / 272 Tune / 105 Engine codes are personal-only (full
bundle only, --allow-personal-only), 274 M Apps launcher alternative
(never with 260-263/265), extras 112/118; 273 Updates absent.
264 ships the exact-36 units.prefs seed; HealthOwlFS/ExhaustOwl keep
gateway-ip.txt 'auto' (auto-discovery exception). Verify the
.zip.sha256 sidecar before extracting/running anything.
The real installer is installer.py (CLI: hash verify, dry-run diff,
synthetic install + rollback; --apply to the car is refused, car copy
is the the maintainer-gated SSH step in INSTALL.md). These screens are the UX
mock for that flow and must not claim a Windows/USB installer exists.
HealthOwlFS (OwlDrive) IS the 264 Fault codes app. NBT-AAD (Android
Auto via NBTApps) is foreign: detection-only/status-only, never
installed/updated/removed/renumbered by MDeck, no second AA path,
no MDeck HUD/cluster sender. Foreign plugins likewise untouched.
Onboarding: every target inside design zone x180..1140 (proven key
row x316..1124 only), >=76x76, primary >=88,
one focus ring, tap + rotary both named. Geometry mirrored in layout.py,
checked by check_ui.py. Usage: render6.py [p4r1|p4r2|final]"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import render2 as R
from render2 import *
from render3 import rail
from render4 import left_rail
from hero import render_car
import hero_art
from PIL import Image

ROUND = sys.argv[1] if len(sys.argv) > 1 else 'final'
OUT = os.path.join(os.path.dirname(__file__), '..')
if ROUND != 'final':
    OUT = os.path.join(OUT, 'rounds', ROUND)
os.makedirs(OUT, exist_ok=True)

def save_as(im, name, w, h):
    im.resize((w, h), Image.LANCZOS).save(os.path.join(OUT, name))
    print(name, (w, h))

# ---------------- installer (1280x800, scale 2) ----------------
IW, IH = 1280, 800
# footer geometry (mirrored in layout.py INSTALLER_TARGETS)
BACK = (356, 688, 596, 768)      # 240x80
SEC  = (612, 688, 836, 768)      # 224x80
PRIM = (852, 688, 1232, 768)     # 380x80 primary
STEPS = ['Check car', 'Review changes', 'Backup', 'Install', 'Verify']

def i_canvas():
    R.W, R.H, R.S = IW, IH, 2
    return canvas()

def i_shell(step, title, sub, chip='NBTevo_W20204I', chip_col=OK):
    """step: 0-4 active, -1 = gate refusal (no step). Returns im,d."""
    im, d = i_canvas()
    tri(d, 48, 40, 52, 11)
    txt(d, 116, 30, 'MDECK', XB(24), TXT)
    txt(d, 116 + tw(d, 'MDECK ', XB(24)), 30, 'SUITE', XB(24), ACC)
    txt(d, 300, 36, 'Installer plan · concept wizard', SB(19), MUT)
    w = tw(d, chip, MO(15)) + 52
    rr(d, (IW - 48 - w, 28, IW - 48, 72), 22, fill=PANEL, outline=LINE)
    d.ellipse([(IW - 32 - w) * R.S, 44 * R.S, (IW - 20 - w) * R.S, 56 * R.S], fill=chip_col)
    txt(d, IW - 48 - w + 36, 39, chip, MO(15), TXT)
    # left step rail (display only)
    rr(d, (48, 104, 328, 768), 20, fill=PANEL, outline=LINE)
    txt(d, 80, 132, 'STEPS · DISPLAY ONLY', XB(15), DIM, spacing=2)
    for i, name in enumerate(STEPS):
        y = 176 + i * 80  # pitch 80: active Verify box clears bundle text
        # Phase 12 (R-CD-2): previous steps are NOT green "done" -- these
        # are example screens (14: nothing checked, 16: no backup
        # verified), so green would claim a verification that has not
        # happened. Previous = panel2 circle + outline; active = blue;
        # upcoming = track. Green stays for in-content verified rows.
        prev = step > i or step == 5
        active = step == i
        if active:
            rr(d, (68, y - 14, 308, y + 52), 14, fill=PANEL2, outline=LINE)
            rr(d, (68, y - 14, 73, y + 52), 2, fill=ACC)
        d.ellipse([84 * R.S, y * R.S, 116 * R.S, (y + 32) * R.S],
                  fill=ACC if active else (PANEL2 if prev else (35, 48, 64)),
                  outline=LINE if prev and not active else None,
                  width=int(2 * R.S))
        txt(d, 100, y + 3, str(i + 1), XB(16),
            BG if active else (TXT if prev else MUT), anchor='ma')
        txt(d, 132, y + 2, name, B(19) if active else SB(19),
            TXT if (active or prev) else MUT)
    foot = {0: ('Nothing changes', 'until you say so.'),
            1: ('Dry run only.', 'Nothing written yet.'),
            2: ('Backup first.', 'Rollback kept on PC.'),
            3: ('Do not turn off', 'the head unit.'),
            4: ('Backup kept.', 'Restore any time.'),
            5: ('Backup kept.', 'Restore any time.'),
            -1: ('Stopped safely.', 'Nothing was changed.')}[step]
    txt(d, 80, 692, foot[0], SB(15), MUT)
    txt(d, 80, 716, foot[1], SB(15), MUT)
    txt(d, 80, 552, 'Bundle 9.3.17-rc1', B(16), TXT)
    txt(d, 80, 578, 'slim 8.9 MB · 120 entries', SB(16), MUT)
    txt(d, 80, 604, 'full 18.7 MB · 215 entries', SB(16), MUT)
    txt(d, 80, 636, 'NBT-AAD foreign', SB(16), MUT)
    txt(d, 80, 660, 'Detection only', B(16), WARN)
    txt(d, 356, 104, title, XB(42), TXT)
    txt(d, 356, 160, sub, SB(19), MUT)
    # C14-03: rows + step rail look clickable but are not targets
    # (only the bottom buttons act, naming CLI/manual equivalents).
    txt(d, 356, 188, 'Rows + steps: status only — not clickable · '
        'only the buttons below act (CLI/manual)', SB(15), WARN)
    return im, d

def i_btn(d, box, label, kind='normal', focused=False, sub=None):
    if kind == 'primary':
        rr(d, box, 16, fill=ACC)
        col, scol = BG, (10, 40, 70)
    elif kind == 'disabled':
        rr(d, box, 16, fill=(13, 17, 24), outline=(30, 38, 50))
        col, scol = MUT, WARN
    else:
        rr(d, box, 16, fill=PANEL2, outline=LINE)
        col, scol = TXT, MUT
    cx = (box[0] + box[2]) / 2
    txt(d, cx, box[1] + (16 if sub else 26), label, XB(22), col, anchor='ma')
    if sub:
        txt(d, cx, box[1] + 48, sub, SB(15), scol, anchor='ma')
    if focused:
        # C11-03/Phase 12: solid blue outer ring = focus; installer
        # installer blue fill = primary (PC only), white inner = focused
        # filled primary. HU primaries have no fill (see hu_btn).
        rr(d, (box[0] - 7, box[1] - 7, box[2] + 7, box[3] + 7), 22,
           outline=ACC, width=4)
        rr(d, box, 16, outline=TXT if kind == 'primary' else ACC, width=3)

def i_row(d, y, name, detail, state, col=OK, h=76):
    box = (356, y, 1232, y + h)
    rr(d, box, 16, fill=PANEL, outline=LINE)
    d.ellipse([388 * R.S, (y + h / 2 - 8) * R.S, 404 * R.S, (y + h / 2 + 8) * R.S], fill=col)
    txt(d, 428, y + 12, name, XB(21), TXT)
    txt(d, 428, y + 42, detail, SB(15), MUT)
    txt(d, 1200, y + h / 2 - 13, state, B(17), col, anchor='ra')

def inst_inventory():
    im, d = i_shell(0, 'Check the car first',
                    'Concept plan, example train — nothing checked yet. Shipped: installer.py CLI + manual SSH.',
                    chip='NBTevo_W20204I (example)', chip_col=WARN)
    i_row(d, 216, 'Head unit + framework hashes',
          'NBTevo_W20204I · App/Core sha256 must match manifest · mismatch = STOP', 'Gate', WARN)
    i_row(d, 304, 'ENET + temporary SSH inventory',
          'List Plugins/ + every connector · foreign clash or diagbridge = refuse by name', 'Manual', WARN)
    i_row(d, 392, 'CLI choice: slim or full — verify .zip.sha256 sidecar first',
          'Pick the zip in the CLI · Slim 8.9 MB default-only · Full 18.7 MB · default 67.0 MB', 'CLI choice', WARN)
    i_row(d, 480, 'NBT-AAD foreign (via NBTApps) + foreign plugins',
          'Detection only · never installed/updated/removed/renumbered by MDeck', 'Foreign', WARN)
    rr(d, (356, 568, 1232, 656), 16, fill=PANEL2, outline=LINE)
    txt(d, 388, 578, 'First: sha256sum -c the .zip.sha256 sidecar — before extracting.', B(18), TXT)
    # C15-01/CD14-01: SSH-already-unlocked precondition, explicit
    # on screen (docs/constraints.md); SB(16) decision-point size.
    txt(d, 388, 604, 'SSH must already be unlocked by your tooling — MDeck does not open SSH; no Enavevo route. Stop if not.', SB(16), WARN)
    txt(d, 388, 628, 'Then PC dry-run. No GUI/USB installer; car copy is SSH, the maintainer-gated, parked.', SB(16), MUT)
    i_btn(d, BACK, 'Close')
    i_btn(d, SEC, 'Check again', sub='manual SSH inventory')
    i_btn(d, PRIM, 'Review changes  ›', 'primary', focused=True, sub='CLI --dry-run next')
    save_as(im, '14-installer-inventory.png', IW, IH)

def inst_dryrun():
    # Bundle 9.3.x apps/ group exactly: folder -> menu text + size.
    # Optional groups are named below; NBT-AAD/foreign never retired.
    im, d = i_shell(1, 'Review plan — choices are CLI flags',
                    'installer.py --dry-run prints this diff. Default 11 apps 260–270 = 67.0 MB (106 files, sizes rounded).',
                    chip='NBTevo_W20204I (example)', chip_col=WARN)
    rr(d, (356, 216, 1232, 656), 16, fill=PANEL, outline=LINE)
    txt(d, 388, 234, 'CONNECTOR', XB(15), DIM, spacing=2)
    txt(d, 520, 234, 'MDECK APP', XB(15), DIM, spacing=2)
    txt(d, 700, 234, 'SHIPS AS · UPSTREAM · SIZE', XB(15), DIM, spacing=2)
    apps = [
        (260, 'Gauges', 'MBoost · CalgonDD · 9.3 MB · right bank 0x12 only'),
        (261, 'Shift', 'MShift · CalgonDD · 5.3 MB'),
        (262, 'Warm-up', 'MTemps · CalgonDD · 8.7 MB'),
        (263, 'Launch', 'MLaunch · CalgonDD · 12.7 MB'),
        (264, 'Fault codes', 'HealthOwlFS · OwlDrive · 1.9 MB · exact-36 seed shipped · gateway auto'),
        (265, 'Strobe (parked only)', 'MStrobe · CalgonDD · 3.1 MB · gates OFF — no interlock'),
        (266, 'Tools', 'MTools · 10.9 MB · accent + car picture'),
        (267, 'Service', 'MService · CalgonDD · 12.8 MB · history/CBS write'),
        (268, 'Save diagnostics', 'SaveDiag · CalgonDD · 1.6 MB'),
        (269, 'Sport', 'SportDeck · iDriveDeck · 0.3 MB'),
        (270, 'RoadJet', 'RoadJet · iDriveDeck · 0.4 MB · cuts out >8 km/h'),
    ]
    for i, (conn, name, detail) in enumerate(apps):
        y = 254 + i * 22
        if i:
            line(d, [(388, y - 3), (1200, y - 3)], (30, 38, 50), 1)
        txt(d, 388, y, str(conn), MO(17), MUT)
        txt(d, 520, y, name, B(17), TXT)
        txt(d, 700, y, detail, SB(15), MUT)
    # C11-01: no fake checkboxes. Selection is CLI flags; every
    # optional/extra gets its own row with its own risk class.
    line(d, [(388, 500), (1200, 500)], (30, 38, 50), 1)
    txt(d, 388, 506, 'OPTIONAL — CLI CHOICE, EACH SEPARATE RISK (not tick boxes here)',
        XB(15), WARN, spacing=1)
    opts = [
        ('271 AirPlay 2.5 MB', 'personal-only GPL opt-in', WARN),
        ('272 Tune: pick exactly 1 vendor (3.0/4.3/7.6 MB)',
         'personal-only write', WARN),
        ('274 M Apps 34.7 MB', 'INSTEAD of 260-263/265, never both', MUT),
        ('105 Engine codes 6.9 MB', 'personal-only fault clear', WARN),
        ('112 xDrive write 0.1 MB', 'separate write opt-in', WARN),
        ('118 exhaust write 0.1 MB', 'separate write opt-in', WARN),
    ]
    for i, (name, risk, col) in enumerate(opts):
        y = 528 + i * 17
        txt(d, 388, y, name, B(15), TXT)
        txt(d, 1200, y, risk, SB(15), col, anchor='ra')
    txt(d, 388, 632, 'Full only + --allow-personal-only · slim default only · 273 absent · '
                     'NBT-AAD foreign, detection only', SB(16), ACC)
    i_btn(d, BACK, '‹  Back')
    i_btn(d, SEC, 'Print plan', focused=True, sub='CLI prints diff · no printer')
    i_btn(d, PRIM, 'Make backup  ›', 'primary', sub='manual SSH copy out')
    save_as(im, '15-installer-dryrun.png', IW, IH)

def inst_backup():
    im, d = i_shell(2, 'Backup first (SSH)',
                    'Example plan — no backup verified. Concept only: CLI has no backup check.',
                    chip='NBTevo_W20204I (example)', chip_col=WARN)
    i_row(d, 216, 'Replaced app folders (SSH copy out)',
          'Same folder names to PC/USB outside Plugins/ · foreign kept', 'Not done', WARN)
    i_row(d, 304, 'Verify the backup',
          'Hash every copied file · record module mileages first', 'Not yet', WARN)
    i_row(d, 392, 'Rollback path',
          'Car: delete added, restore backup via SSH · PC copy: --rollback', 'Not ready', WARN)
    rr(d, (356, 480, 1232, 656), 16, fill=PANEL2, outline=LINE)
    txt(d, 388, 496, 'Before you start', XB(20), TXT)
    # C15-01/CD14-01: precondition bullet first, SB(16); the other
    # three bullets follow at 32px pitch inside the same box.
    d.ellipse([388 * R.S, 540 * R.S, 400 * R.S, 552 * R.S], fill=WARN)
    txt(d, 416, 532, 'SSH must already be unlocked by your tooling — MDeck does not open SSH; no Enavevo route. Stop if not.', SB(16), WARN)
    for i, s in enumerate(['Parked, charger on. Sidecar verified. ENET in, temporary SSH.',
                           'Stamp gateway-ip.txt EXCEPT HealthOwlFS/ExhaustOwl keep "auto".',
                           'After copy: chmod 755 *-qnx / fsrender / *.sh / *.so, read back sha256.']):
        d.ellipse([388 * R.S, (572 + i * 32) * R.S, 400 * R.S, (584 + i * 32) * R.S], fill=ACC)
        txt(d, 416, 564 + i * 32, s, SB(16), MUT)
    # C11-02: safe default Back; Start visible-disabled until the
    # backup-verified state (then it enables, still not default).
    i_btn(d, BACK, '‹  Back', focused=True)
    i_btn(d, SEC, 'Change folder', sub='PC folder you pick manually')
    i_btn(d, PRIM, 'Start SSH copy', 'disabled',
          sub='locked · manual SSH, no start button')
    save_as(im, '16-installer-backup.png', IW, IH)

def inst_progress():
    im, d = i_shell(3, 'Copying via SSH…', 'Parked, head unit on. Do not unplug ENET. Example progress.',
                    chip='NBTevo_W20204I (example)', chip_col=WARN)
    rr(d, (356, 216, 1232, 420), 16, fill=PANEL, outline=LINE)
    txt(d, 388, 244, 'Step 4 of 5 · example values', SB(16), WARN)
    txt(d, 388, 272, 'Copying chosen folders', XB(30), TXT)
    txt(d, 1200, 272, '62%', XB(30), ACC, anchor='ra')
    rr(d, (388, 336, 1200, 360), 12, fill=(35, 48, 64))
    rr(d, (388, 336, 388 + 812 * 0.62, 360), 12, fill=ACC)
    txt(d, 388, 376, 'Default 260–270 · 67.0 MB · gateway-ip.txt (auto: HealthOwlFS/ExhaustOwl) · chmod 755', SB(15), MUT)
    rows = [('Bundle hashes verified (PC CLI)', 'done (example)', WARN), ('Replaced folders backed up (SSH)', 'done (example)', WARN),
            ('Copy folders + gateway IP (auto exceptions) + chmod', 'now', ACC), ('Read back + sha256 check', 'next', DIM),
            ('Restart iDrive (hold volume knob)', 'next', DIM)]
    for i, (name, state, col) in enumerate(rows):
        y = 444 + i * 44
        d.ellipse([388 * R.S, (y + 4) * R.S, 404 * R.S, (y + 20) * R.S], fill=col)
        txt(d, 424, y, name, B(18) if state == 'now' else SB(18),
            TXT if state != 'next' else MUT)
        txt(d, 1200, y, state, SB(15), col, anchor='ra')
    i_btn(d, BACK, 'Back locked', 'disabled', sub='while writing')
    i_btn(d, PRIM, 'Stop between folders', focused=True, sub='manual SSH: stop copy yourself')
    save_as(im, '17-installer-progress.png', IW, IH)

def inst_verify():
    im, d = i_shell(4, 'Example: copy verified — not car-proven', 'Hashes match in this example. First open of each app is still the proof (0/11).',
                    chip='NBTevo_W20204I (example)', chip_col=WARN)
    i_row(d, 216, 'Copied folders', 'Sha256 read back (stamped gateway-ip.txt excepted; auto files match)', 'Matched (ex.)', WARN)
    i_row(d, 304, 'NBT-AAD foreign (via NBTApps)', 'Detection only · not installed/updated/removed/renumbered by MDeck', 'Foreign', WARN)
    i_row(d, 392, 'Other plugins', 'Foreign plugins: not moved or deleted', 'Untouched', ACC)
    i_row(d, 480, 'Backup + rollback', 'Keep PC backup · car rollback is manual SSH restore', 'Kept (ex.)', WARN)
    rr(d, (356, 568, 1232, 656), 16, fill=PANEL2, outline=LINE)
    txt(d, 388, 588, 'In the car, parked, one app at a time:', B(18), TXT)
    txt(d, 388, 616, '264 exact-36 seed shipped; first-open unproven. Strobe (parked only) gates OFF.',
        SB(16), WARN)
    i_btn(d, BACK, 'Restore backup…', sub='manual SSH restore')
    i_btn(d, SEC, 'Copy summary', sub='no GUI · note hashes yourself')
    i_btn(d, PRIM, 'Done', 'primary', focused=True)
    save_as(im, '18-installer-verify.png', IW, IH)

def inst_rollback():
    im, d = i_shell(5, 'Put it back? (manual SSH)', 'Delete added folders, restore replaced folders byte-for-byte.',
                    chip='NBTevo_W20204I (example)', chip_col=WARN)
    i_row(d, 216, 'Apps go back',
          '11 MDeck apps out (260–270) · replaced folders back in', 'From backup', WARN)
    i_row(d, 304, 'Accent + picture', 'Restore in Tools (266) if you changed them', 'Manual', WARN)
    i_row(d, 392, 'NBT-AAD foreign + other plugins',
          'Via NBTApps · detection only · not in backup, never renumbered', 'Foreign', WARN)
    rr(d, (356, 480, 1232, 656), 16, fill=(46, 32, 18), outline=LINE)
    txt(d, 388, 504, 'One more check after this', XB(20), WARN)
    txt(d, 388, 540, 'No one-click car rollback ships: this is an SSH restore, parked.', SB(17), MUT)
    txt(d, 388, 576, 'installer.py --rollback rehearses the same move on a PC copy.', SB(17), MUT)
    txt(d, 388, 612, 'Restart iDrive after restore; confirm foreign NBT-AAD still detected.', SB(17), MUT)
    i_btn(d, BACK, '‹  Keep MDeck', focused=True)
    i_btn(d, PRIM, 'Restore backup  ›', sub='manual SSH · no confirm screen')
    save_as(im, '19-installer-rollback.png', IW, IH)

def inst_gate():
    # Accepted trains (installer.ACCEPTED_TRAINS): W20204I + V20153I, same
    # V20153I framework pair. Found string is an example unknown train.
    im, d = i_shell(-1, "Refused — nothing changed",
                    'Fail-closed: sidecar/hash, train, foreign clash/diagbridge, personal-only.',
                    chip='NBTevo_X00000X', chip_col=FAULT)
    rr(d, (356, 216, 1232, 400), 16, fill=(46, 24, 32), outline=LINE)
    txt(d, 388, 240, 'FOUND (EXAMPLE)', XB(15), DIM, spacing=2)
    txt(d, 388, 264, 'NBTevo_X00000X', MO(30), FAULT)
    txt(d, 388, 318, 'THIS BUILD NEEDS', XB(15), DIM, spacing=2)
    txt(d, 388, 342, 'W20204I / V20153I', MO(30), ACC)
    txt(d, 800, 264, 'Installing on the wrong', SB(17), MUT)
    txt(d, 800, 292, 'version can break apps,', SB(17), MUT)
    txt(d, 800, 320, 'so the installer stops here.', SB(17), MUT)
    txt(d, 356, 428, 'What to do next', XB(22), TXT)
    for i, s in enumerate(['Verify .zip.sha256 sidecar before extracting; note train + hashes exactly.',
                           'Foreign 260-274/diagbridge, or personal-only w/o --allow-personal-only: stop.',
                           'Do not rename files to force it — wait for a build for your version.']):
        d.ellipse([356 * R.S, (478 + i * 52) * R.S, 384 * R.S, (506 + i * 52) * R.S], fill=ACC)
        txt(d, 370, 480 + i * 52, str(i + 1), XB(16), BG, anchor='ma')
        txt(d, 404, 478 + i * 52, s, SB(18), TXT)
    rr(d, (356, 620, 1232, 656), 12, fill=PANEL, outline=LINE)
    txt(d, 388, 629, 'Nothing was changed by this refusal (example).', SB(16), MUT)
    i_btn(d, SEC, 'Copy details', sub='no GUI · note it yourself')
    i_btn(d, PRIM, 'Close', 'primary', focused=True)
    save_as(im, '20-installer-gate.png', IW, IH)

# ---------------- HU onboarding (1440x540) ----------------
NEXT = (780, 386, 1140, 474)     # 360x88 primary
HBACK = (196, 386, 420, 474)     # 224x88

def hu_shell(step, title, status='First run'):
    R.W, R.H, R.S = 1440, 540, 3
    im, d = canvas(); header(d, 'MDeck  ›  First run', status)
    left_rail(d, f'{step}/5', ['first run', 'rotate · tap?'])
    rr(d, (196, 64, 1140, 486), 20, fill=PANEL, outline=LINE)
    txt(d, 228, 86, title, XB(38), TXT)
    for i in range(5):  # progress dots, display only
        cx = 1030 + i * 24
        d.ellipse([(cx - 6) * S, 100 * S, (cx + 6) * S, 112 * S],
                  fill=ACC if i == step - 1 else (35, 48, 64))
    rail(d, [('NBT-AAD foreign', 'Detection only', WARN), ('Guide', 'Concept only', WARN),
             ('Step', f'{step} of 5', TXT)])
    return im, d

def hu_btn(d, box, label, primary=False, focused=False, sub=None):
    # Phase 12 (R-CD-1): HU primary = dark tile + blue left spine, NO
    # blue fill. Upstream evidence: DescFile buttons carry no fill/
    # colour/primary attribute (blank image 58261 over pak art);
    # MTools accent recolours knob-ring/Active-frame outlines only.
    # Blue fill remains installer-PC-wizard language only (i_btn).
    rr(d, box, 16, fill=PANEL2, outline=LINE)
    if primary:
        rr(d, (box[0] + 10, box[1] + 18, box[0] + 16, box[3] - 18), 3,
           fill=ACC)
    cx = (box[0] + box[2]) / 2
    txt(d, cx, box[1] + (18 if sub else 30), label, XB(24), TXT,
        anchor='ma')
    if sub:
        txt(d, cx, box[1] + 54, sub, SB(15), MUT, anchor='ma')
    if focused:
        rr(d, (box[0] - 7, box[1] - 7, box[2] + 7, box[3] + 7), 22,
           outline=ACC, width=4)
        rr(d, box, 16, outline=ACC, width=3)

def hu_footer(d, right, back='step back'):
    footer(d, [('Tap', 'choose'), ('Rotate', 'choose'), ('Press', 'choose'),
               ('Back', back)], right)

def ob_welcome():
    im, d = hu_shell(1, 'Welcome to MDeck')
    hero_art.hero_side_paste(im, (196, 188, 760, 380), S)
    txt(d, 228, 150, 'Concept guide · bundle 9.3.17-rc1 · 11 apps 260–270 · '
        + hero_art.art_short(), SB(16), MUT)
    items = [('Fault codes (264)', 'exact-36 seed shipped · ENET needed'),
             ('Gauges (260)', 'shipped: right bank 0x12 only'),
             ('Strobe (parked only) (265)', 'gates OFF — parked discipline is yours')]
    for i, (a, b) in enumerate(items):
        y = 150 + i * 76
        d.ellipse([800 * S, (y + 6) * S, 816 * S, (y + 22) * S], fill=WARN)
        txt(d, 832, y, a, XB(21), TXT)
        txt(d, 832, y + 30, b, SB(15), MUT)
    hu_btn(d, HBACK, 'Skip guide')
    hu_btn(d, NEXT, 'Start  ›', primary=True, focused=True)
    hu_footer(d, 'Not in bundle · ' + hero_art.footer_caption(),
              back='exits guide')
    save_as(im, '21-onboard-welcome.png', 1440, 540)

def ob_touch():
    im, d = hu_shell(2, 'Tap? or turn the dial')
    demo = (196, 150, 640, 330)   # 444x180 tap target
    rr(d, demo, 18, fill=PANEL2, outline=LINE)
    txt(d, 418, 196, 'Tap? me', XB(34), TXT, anchor='ma')
    txt(d, 418, 248, 'demo only · design zone x180..1140', SB(15), WARN, anchor='ma')
    txt(d, 418, 274, 'touch UNVERIFIED on W20204I', SB(15), WARN, anchor='ma')
    txt(d, 676, 160, 'Touch — UNVERIFIED', XB(22), TXT)
    txt(d, 676, 192, 'Tap? an entry to open it (if touch works).', SB(17), MUT)
    txt(d, 676, 224, 'Native concept: ring follows finger.', SB(17), MUT)
    txt(d, 676, 262, 'Controller — proven path', XB(22), TXT)
    txt(d, 676, 294, 'Proven key row x316..1124 only.', SB(17), WARN)
    txt(d, 676, 326, 'Rotate ring. Press = tap?. Back = step.', SB(17), MUT)
    txt(d, 676, 358, 'Footer Tap? = touch UNVERIFIED.', SB(15), WARN)
    hu_btn(d, HBACK, '‹  Back')
    hu_btn(d, NEXT, 'Next  ›', primary=True, focused=True)
    hu_footer(d, 'Guide concept · controller is the proven path')
    save_as(im, '22-onboard-touch.png', 1440, 540)

def ob_scan():
    im, d = hu_shell(3, 'First scan (example)?')
    rows = [('Gateway — not checked yet', 'ENET in or gateway awake — no cable-free scan', WARN),
            ('Fault codes (264)', 'exact-36 seed shipped (units.prefs) · delete seed to re-discover', WARN),
            ('Read-only scan', 'never clears · clearing is extra 105 (personal-only), separate confirm', ACC)]
    for i, (a, b, c) in enumerate(rows):
        y = 152 + i * 72
        d.ellipse([228 * S, (y + 8) * S, 248 * S, (y + 28) * S], fill=c)
        txt(d, 268, y, a, XB(24), TXT)
        txt(d, 268, y + 36, b, SB(16), MUT)
    txt(d, 452, 352, 'Known faults may show. That is normal — this only reads.',
        SB(15), DIM)
    # C11-02: Later is the safe default; Run is primary, unfocused.
    hu_btn(d, HBACK, 'Later', focused=True)
    hu_btn(d, (620, 386, 1140, 474), 'Run first scan  ›', primary=True,
           sub='parked · read-only')
    hu_footer(d, 'Guide concept · seed shipped · registry presentation is native concept')
    save_as(im, '23-onboard-scan.png', 1440, 540)

def ob_accent():
    im, d = hu_shell(4, 'Pick your accent')
    txt(d, 228, 136, 'Tools (266) only. White inner = selected · blue ring = focus · blue spine = primary (no HU fill).',
        SB(17), MUT)
    # C14-04: M Dark split is concept motif only; shipped art motif-free.
    txt(d, 228, 160, 'Motif split: concept only · shipped art motif-free',
        SB(15), WARN)
    sw = [('M DARK', ML, MDK, MR, True), ('GRAPHITE', (70, 80, 94), (45, 54, 66), (30, 36, 46), False),
          ('COPPER', (190, 120, 80), (140, 85, 55), (95, 58, 38), False)]
    for i, (name, c1, c2, c3, sel) in enumerate(sw):
        x = 196 + i * 308; box = (x, 186, x + 296, 330)   # 296x144 targets
        m = Image.new('L', (296 * S, 144 * S), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, 296 * S - 1, 144 * S - 1],
                                            radius=18 * S, fill=255)
        sw_im = Image.new('RGB', (296 * S, 144 * S), c1); sd = ImageDraw.Draw(sw_im)
        sd.rectangle([99 * S, 0, 198 * S, 144 * S], fill=c2)
        sd.rectangle([198 * S, 0, 296 * S, 144 * S], fill=c3)
        im.paste(sw_im, (x * S, 186 * S), m)
        rr(d, box, 18, outline=LINE, width=1)
        if sel:
            # selected = white INNER outline + tag; focus = blue
            # ring on the target perimeter (C11-03, checker-sampled)
            rr(d, (box[0] + 7, box[1] + 7, box[2] - 7, box[3] - 7), 13,
               outline=TXT, width=3)
            rr(d, (x + 176, 198, x + 284, 224), 7, fill=(10, 14, 20, 220))
            txt(d, x + 272, 203, 'SELECTED', XB(15), TXT, anchor='ra')
            rr(d, (box[0] - 7, box[1] - 7, box[2] + 7, box[3] + 7), 22,
               outline=ACC, width=4)
            rr(d, box, 18, outline=ACC, width=3)
        rr(d, (x + 16, 282, x + 16 + tw(d, name, XB(15)) + 24, 314), 8, fill=(10, 14, 20, 220))
        txt(d, x + 28, 289, name, XB(15), TXT)
    # default focus = selected swatch (first in order); rotate forward
    # reaches Back then Use accent. Exact accent hex needs SSH (guide).
    hu_btn(d, HBACK, '‹  Back')
    hu_btn(d, NEXT, 'Use accent  ›', primary=True)
    hu_footer(d, 'Guide concept · change in Tools (266) · restarts iDrive')
    save_as(im, '24-onboard-accent.png', 1440, 540)

def ob_done():
    im, d = hu_shell(5, 'Guide done (example)', 'Guide concept')
    hero_art.hero_side_paste(im, (196, 188, 760, 380), S)
    txt(d, 228, 150, 'M5 F90 pre-LCI · twin DME · bundle 9.3.17-rc1 · '
        + hero_art.art_short(), SB(17), MUT)
    items = [('Gauges first (260)', 'right bank 0x12 only in shipped bundle'),
             ('Strobe (parked only) (265)', 'gates OFF — park first, every time'),
             ('Rollback kept', 'PC backup · car restore is manual SSH')]
    for i, (a, b) in enumerate(items):
        y = 150 + i * 76
        d.ellipse([800 * S, (y + 6) * S, 816 * S, (y + 22) * S], fill=WARN)
        txt(d, 832, y, a, XB(21), TXT)
        txt(d, 832, y + 30, b, SB(15), MUT)
    hu_btn(d, HBACK, 'Accent again')
    hu_btn(d, NEXT, 'Open Gauges  ›', primary=True, focused=True)
    hu_footer(d, 'Not in bundle · ' + hero_art.footer_caption())
    save_as(im, '25-onboard-done.png', 1440, 540)

if __name__ == '__main__':
    inst_inventory(); inst_dryrun(); inst_backup(); inst_progress()
    inst_verify(); inst_rollback(); inst_gate()
    ob_welcome(); ob_touch(); ob_scan(); ob_accent(); ob_done()
