#!/usr/bin/env python3
"""MDeck Phase 9 host emulator (PC only, mock ECUs, nothing touches a car).

Executable walkthrough: tap-throughs all 25 screens + 10 states, the
write-capable flows (fault clear, MStrobe, exhaust flap, xDrive, service
reset, accent/tools writes, launch, tune slot 272) against mock ECUs,
and a fresh-install first-run rehearsal. Screenshots every frame to
design/emulator-phase9/. Verifies touch+controller focus sync
mechanically and measures host rendering performance (host-only numbers).

Direction (the maintainer, Phase 9): write features are real usable flows with
confirm prompts + Park/speed witness, not read-only/status-only.
AirPlay (271) stays GPL-separate status-only (licence, never Ready);
NBT-AAD Android Auto untouched. Mock-tested != car-proven: every write
here is against MockCar only.

Usage: python3 design/src/emulator_phase9.py
"""
import json, os, shutil, statistics, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import render2 as R
from render2 import *          # design system: canvas/header/footer/rr/txt...
from render3 import rail, shell, bigbtn
import layout
from PIL import Image, ImageDraw

DESIGN = os.path.join(os.path.dirname(__file__), '..')
OUT = os.path.join(DESIGN, 'emulator-phase9')
for sub in ('screens', 'states', 'write-flows', 'first-run'):
    os.makedirs(os.path.join(OUT, sub), exist_ok=True)

# ---------------------------------------------------------------- mock car
ECU_NAMES = ECUS  # 36, from render2 (KAFAS included, twin DME separate)
assert len(ECU_NAMES) == 36

class Refused(Exception):
    pass

class MockCar:
    """Mock ECUs + witnesses. Writes need confirm=True and Park + 0 km/h
    (launch arm / strobe start likewise). Every write is logged."""
    def __init__(self):
        self.faults = {'BDC': '804415', 'HU': 'B7F8E5'}
        self.gear, self.speed, self.lights = 'P', 0, 'Auto'
        self.accent, self.flap, self.xdrive = 'M Dark', 'Auto', 'AWD'
        self.cluster_map, self.service_due = False, True
        self.strobe, self.strobe_pattern = 'off', 'Wig-wag'
        self.launch_armed, self.launch_best = False, 3.4
        self.tune_vendor, self.tune_slot = 'MHD (mock identify)', 'Stock'
        self.airplay, self.nbt_aad = 'Notice only', 'Connected (untouched)'
        self.writes = []
    def witness(self):
        return self.gear == 'P' and self.speed == 0
    def _gate(self, what, confirm):
        if not confirm:
            raise Refused(f'{what}: confirm prompt not accepted')
        if not self.witness():
            raise Refused(f'{what}: witness fail gear={self.gear} '
                          f'speed={self.speed} (need P + 0 km/h)')
    def _log(self, what):
        self.writes.append(what)
    def scan(self):
        return {n: self.faults.get(n) for n in ECU_NAMES}
    def clear_faults(self, confirm=False):
        self._gate('clear faults', confirm)
        n = len(self.faults); self.faults = {}
        self._log(f'clear_faults({n})'); return n
    def strobe_start(self, pattern, confirm=False):
        self._gate('MStrobe start', confirm)
        self.strobe, self.strobe_pattern = 'running', pattern
        self._log(f'strobe_start({pattern})')
    def strobe_stop(self):
        self.strobe = 'off'; self._log('strobe_stop(hand-back)')
    def set_flap(self, mode, confirm=False):
        self._gate('exhaust flap', confirm)
        self.flap = mode; self._log(f'exhaust_flap({mode})')
    def set_xdrive(self, mode, confirm=False):
        self._gate('xDrive switch', confirm)
        self.xdrive = mode; self._log(f'xdrive({mode})')
    def service_reset(self, confirm=False):
        self._gate('service reset', confirm)
        self.service_due = False; self._log('service_reset(oil)')
    def set_accent(self, accent, confirm=False):
        self._gate('accent write', confirm)
        self.accent = accent; self._log(f'accent({accent})')
    def set_cluster_map(self, on, confirm=False):
        self._gate('cluster map write', confirm)
        self.cluster_map = on; self._log(f'cluster_map({on})')
    def launch_arm(self, confirm=False):
        self._gate('launch arm', confirm)
        self.launch_armed = True; self._log('launch_arm(0-100)')
    def launch_run(self, seconds=3.5):
        if not self.launch_armed:
            raise Refused('launch run: not armed')
        self.launch_armed = False
        self.launch_best = min(self.launch_best, seconds)
        self._log(f'launch_run({seconds}s)'); return seconds
    def tune_write(self, slot, confirm=False):
        self._gate('tune write', confirm)
        self.tune_slot = slot; self._log(f'tune_write({slot})')

# ------------------------------------------------------------ focus model
class FocusModel:
    """One shared focus: tap? = focus + activate if touch works (touch
    UNVERIFIED beyond proven key row x316..1124), rotate clamped (no
    wrap, input.KeyRow), Press = tap? equivalent, Back declared.
    Disabled tap? explains and does not move focus or activate."""
    def __init__(self, targets, order, default, back, disabled=None):
        self.targets = dict((n, b) for n, b, _ in targets)
        self.order, self.back = list(order), back
        self.disabled = dict(disabled or {})
        assert default in self.order, default
        self.focus = default
        self.activated = []
    def tap_xy(self, x, y):
        for name, (x0, y0, x1, y1) in self.targets.items():
            if x0 <= x <= x1 and y0 <= y <= y1:
                return self.tap(name)
        return ('miss', None)
    def tap(self, name):
        if name in self.disabled:
            return ('explain', self.disabled[name])
        assert name in self.order, name
        self.focus = name
        self.activated.append(name)
        return ('activate', name)
    def rotate(self, d):
        i = self.order.index(self.focus)
        self.focus = self.order[max(0, min(len(self.order) - 1, i + d))]
        return self.focus
    def press(self):
        self.activated.append(self.focus)
        return ('activate', self.focus)

def verify_focus_sync(name, targets, order, default, back, disabled=None, min_t=76, min_primary=88):
    """Mechanical touch+controller sync for one screen. Returns checks."""
    disabled = disabled or {}
    checks = 0
    names = [n for n, _, _ in targets]
    assert set(order) | set(disabled) == set(names), (name, names, order)
    assert back and back != name, (name, back)
    for n, (x0, y0, x1, y1), kind in targets:
        assert x1 - x0 >= min_t and y1 - y0 >= min_t, (name, n, 'target undersize')
        if kind == 'primary':
            assert y1 - y0 >= min_primary, (name, n, 'primary undersize')
        m = FocusModel(targets, order, default, back, disabled)
        kind_r, val = m.tap_xy((x0 + x1) // 2, (y0 + y1) // 2)
        if n in disabled:
            assert kind_r == 'explain' and val, (name, n)
            assert m.focus == default and not m.activated, (name, n)
        else:
            # tap moves the same ring the controller uses...
            assert (kind_r, val) == ('activate', n) and m.focus == n, (name, n)
            # ...rotate then moves FROM the tapped item, clamped...
            i = order.index(n)
            assert m.rotate(1) == order[min(i + 1, len(order) - 1)], (name, n)
            back_to = order[min(i + 1, len(order) - 1) - 1] if i < len(order) - 1 else order[-2] if len(order) > 1 else n
            assert m.rotate(-1) == back_to, (name, n)
            # ...and Press activates exactly what tap activated.
            m2 = FocusModel(targets, order, default, back, disabled)
            m2.focus = n
            assert m2.press() == ('activate', n), (name, n)
        checks += 1
    # rotate from default reaches every focusable element, both ends clamp
    m = FocusModel(targets, order, default, back, disabled)
    m.tap(order[0])  # default may be last (03 Rescan); start rotate at first
    seen = {m.focus}
    for _ in order:
        seen.add(m.rotate(1))
    assert seen == set(order) and m.focus == order[-1], name
    for _ in order:
        m.rotate(-1)
    assert m.focus == order[0], name
    return checks

# ------------------------------------------------------- write-flow screens
# Geometry: same proven zone x180..1140, >=76 targets, primary >=88.
CHIPS3 = [(196 + i * 308, 216, 196 + i * 308 + 296, 304) for i in range(3)]
BTN_L, BTN_R = (196, 352, 556, 440), (570, 352, 1108, 440)
BTN_SOLO = (196, 352, 1108, 440)

def witness_row(d, car, y=168):
    ok = car.witness()
    items = [('Gear', car.gear, ok), ('Speed', f'{car.speed} km/h',
             car.speed == 0), ('Lights', car.lights, True)]
    x = 228
    for label, val, good in items:
        c = OK if good else FAULT
        d.ellipse([x * S, (y + 4) * S, (x + 16) * S, (y + 20) * S], fill=c)
        txt(d, x + 26, y, f'{label} {val}', B(19), TXT)
        x += 26 + tw(d, f'{label} {val}', B(19)) + 44
    return ok

def title_block(d, rail_big, rail_small, head, sub):
    txt(d, 110, 110, rail_big, XB(26), ACC, anchor='ma')
    txt(d, 110, 150, rail_small, SB(15), MUT, anchor='ma')
    txt(d, 228, 84, head, XB(40), TXT)
    if sub:
        txt(d, 228, 136, sub, SB(17), MUT)

def chips(d, labels, selected, focused):
    for box, lab in zip(CHIPS3, labels):
        rr(d, box, 16, fill=PANEL2 if lab == selected else PANEL, outline=LINE)
        txt(d, (box[0] + box[2]) / 2, box[1] + 28, lab, XB(26), TXT,
            anchor='ma')
        if lab == selected:
            d.ellipse([((box[0] + box[2]) / 2 - 10) * S, (box[1] + 68) * S,
                       ((box[0] + box[2]) / 2 + 10) * S, (box[1] + 76) * S],
                      fill=ACC)
        if lab == focused:
            focus(d, box, 16)

def save_write(im, name):
    im.resize((1440, 540), Image.LANCZOS).save(
        os.path.join(OUT, 'write-flows', name))
    return f'write-flows/{name}'

# Each write screen: targets/order/default/back/disabled + render(car).
WRITE_SCREENS = {}
def write_screen(key, targets, order, default, back, disabled=None):
    def deco(fn):
        WRITE_SCREENS[key] = dict(targets=targets, order=order,
                                  default=default, back=back,
                                  disabled=disabled or {}, render=fn)
        return fn
    return deco

def _t(pairs):
    return [(n, b, k) for n, b, k in pairs]

@write_screen('w01-fault-clear-confirm',
    _t([('Cancel', BTN_L, 'tap'), ('Clear faults', BTN_R, 'primary')]),
    ['Cancel', 'Clear faults'], 'Cancel', '07-fault-detail')
def w01(car):
    im, d = shell('Service  ›  Clear faults', 'Parked · 0 km/h')
    title_block(d, 'Clear', 'confirm first', 'Clear 2 faults?',
                'BDC 804415 · HU B7F8E5. Codes return if still present.')
    witness_row(d, car)
    txt(d, 228, 232, 'Saved report first?', SB(17), MUT)
    txt(d, 228, 262, 'Save diagnostics keeps a copy on USB.', SB(17), MUT)
    bigbtn(d, BTN_L, 'Cancel', focused=True)
    bigbtn(d, BTN_R, 'Clear faults', sub='writes to BDC + HU')
    rail(d, [('Faults', '2 present', FAULT), ('Witness', 'P · 0 km/h', OK),
             ('Mock', 'Not car-proven', WARN)])
    footer(d, [('Tap', 'choose'), ('Rotate', 'choose'), ('Press', 'choose'),
               ('Back', 'cancel')], 'Never one tap')
    return save_write(im, 'w01-fault-clear-confirm.png')

@write_screen('w02-fault-clear-done',
    _t([('Done', BTN_L, 'tap'), ('Rescan', BTN_R, 'primary')]),
    ['Done', 'Rescan'], 'Rescan', '03-fullscan')
def w02(car):
    im, d = shell('Service  ›  Clear faults', 'Cleared · mock')
    title_block(d, 'Done', 'mock ECU', 'Faults cleared',
                'BDC + HU answered. Rescan to confirm they stay gone.')
    witness_row(d, car)
    txt(d, 228, 240, '0 faults now', XB(34), OK)
    bigbtn(d, BTN_L, 'Done')
    bigbtn(d, BTN_R, 'Rescan', focused=True, sub='all 36 ECUs')
    rail(d, [('Faults', '0 now', OK), ('Witness', 'P · 0 km/h', OK),
             ('Mock', 'Not car-proven', WARN)])
    footer(d, [('Tap', 'choose'), ('Rotate', 'choose'), ('Press', 'choose'),
               ('Back', 'scan')], 'Mock-tested only')
    return save_write(im, 'w02-fault-clear-done.png')

@write_screen('w03-strobe-ready',
    _t([('Wig-wag', CHIPS3[0], 'tap'), ('Alternate', CHIPS3[1], 'tap'),
        ('Steady', CHIPS3[2], 'tap'), ('Back', BTN_L, 'tap'),
        ('Start', BTN_R, 'primary')]),
    ['Wig-wag', 'Alternate', 'Steady', 'Back', 'Start'], 'Wig-wag',
    '01-launcher')
def w03(car):
    im, d = shell('Home  ›  MStrobe', 'Parked · ready')
    title_block(d, 'MStrobe', '265', 'MStrobe ready',
                'Pick a pattern. STOP hands lights back.')
    witness_row(d, car)
    chips(d, ['Wig-wag', 'Alternate', 'Steady'], car.strobe_pattern, 'Wig-wag')
    bigbtn(d, BTN_L, 'Back')
    bigbtn(d, BTN_R, 'Start', sub='parked only · hand-back auto')
    rail(d, [('Gate', 'Passed', OK), ('Hand-back', 'Automatic', OK),
             ('Mock', 'Not car-proven', WARN)])
    footer(d, [('Tap', 'pattern / start'), ('Rotate', 'choose'),
               ('Press', 'choose'), ('Back', 'home')], 'Parked only')
    return save_write(im, 'w03-strobe-ready.png')

@write_screen('w04-strobe-running',
    _t([('STOP', BTN_SOLO, 'primary')]),
    ['STOP'], 'STOP', 'w03-strobe-ready (stop + hand-back)')
def w04(car):
    im, d = shell('Home  ›  MStrobe', 'Running · mock')
    title_block(d, 'STOP', 'any time', f'{car.strobe_pattern} running',
                'Lights hand back on STOP, Back, or moving.')
    witness_row(d, car)
    for i in range(6):
        d.ellipse([(228 + i * 64) * S, 238 * S, (228 + i * 64 + 36) * S,
                   274 * S], fill=ACC if i % 2 == 0 else (35, 48, 64))
    bigbtn(d, BTN_SOLO, 'STOP', focused=True, sub='hand lights back now')
    rail(d, [('Pattern', car.strobe_pattern, ACC), ('Hand-back', 'Automatic', OK),
             ('Mock', 'Not car-proven', WARN)])
    footer(d, [('Tap', 'STOP'), ('Rotate', 'STOP'), ('Press', 'STOP'),
               ('Back', 'stop')], 'No start while moving')
    return save_write(im, 'w04-strobe-running.png')

@write_screen('w05-exhaust-flap',
    _t([('Open', CHIPS3[0], 'tap'), ('Auto', CHIPS3[1], 'tap'),
        ('Closed', CHIPS3[2], 'tap'), ('Cancel', BTN_L, 'tap'),
        ('Write flap', BTN_R, 'primary')]),
    ['Open', 'Auto', 'Closed', 'Cancel', 'Write flap'], 'Open', '05-settings')
def w05(car):
    im, d = shell('Settings  ›  Exhaust flap', 'Parked · 0 km/h')
    title_block(d, 'Flap', 'exhaust', 'Exhaust flap',
                f'Now {car.flap}. Pick, then write. Confirm first.')
    witness_row(d, car)
    chips(d, ['Open', 'Auto', 'Closed'], 'Open', 'Open')
    bigbtn(d, BTN_L, 'Cancel')
    bigbtn(d, BTN_R, 'Write flap', sub='confirm · parked only')
    rail(d, [('Now', car.flap, ACC), ('Witness', 'P · 0 km/h', OK),
             ('Mock', 'Not car-proven', WARN)])
    footer(d, [('Tap', 'choose'), ('Rotate', 'choose'), ('Press', 'choose'),
               ('Back', 'settings')], 'Write asks first')
    return save_write(im, 'w05-exhaust-flap.png')

@write_screen('w06-exhaust-flap-done',
    _t([('Done', BTN_L, 'tap'), ('Change again', BTN_R, 'primary')]),
    ['Done', 'Change again'], 'Done', '05-settings')
def w06(car):
    im, d = shell('Settings  ›  Exhaust flap', 'Written · mock')
    title_block(d, 'Flap', 'exhaust', f'Flap {car.flap.lower()}',
                'Mock ECU answered. Car proof still needed.')
    witness_row(d, car)
    txt(d, 228, 240, f'Exhaust flap: {car.flap}', XB(32), OK)
    bigbtn(d, BTN_L, 'Done', focused=True)
    bigbtn(d, BTN_R, 'Change again')
    rail(d, [('Now', car.flap, OK), ('Witness', 'P · 0 km/h', OK),
             ('Mock', 'Not car-proven', WARN)])
    footer(d, [('Tap', 'choose'), ('Rotate', 'choose'), ('Press', 'choose'),
               ('Back', 'settings')], 'Mock-tested only')
    return save_write(im, 'w06-exhaust-flap-done.png')

@write_screen('w07-xdrive-confirm',
    _t([('Cancel', BTN_L, 'tap'), ('Switch to RWD', BTN_R, 'primary')]),
    ['Cancel', 'Switch to RWD'], 'Cancel', '05-settings')
def w07(car):
    im, d = shell('Settings  ›  xDrive', 'Parked · 0 km/h')
    title_block(d, 'xDrive', 'AWD now', 'Switch to RWD?',
                'Rear-drive only. Switch back any time, parked.')
    witness_row(d, car)
    txt(d, 228, 232, 'Traction control still on.', SB(17), MUT)
    txt(d, 228, 262, 'Front axle reconnects on AWD.', SB(17), MUT)
    bigbtn(d, BTN_L, 'Cancel', focused=True)
    bigbtn(d, BTN_R, 'Switch to RWD', sub='confirm · parked only')
    rail(d, [('Now', car.xdrive, ACC), ('Witness', 'P · 0 km/h', OK),
             ('Mock', 'Not car-proven', WARN)])
    footer(d, [('Tap', 'choose'), ('Rotate', 'choose'), ('Press', 'choose'),
               ('Back', 'cancel')], 'Never one tap')
    return save_write(im, 'w07-xdrive-confirm.png')

@write_screen('w08-xdrive-done',
    _t([('Done', BTN_L, 'tap'), ('Back to AWD', BTN_R, 'primary')]),
    ['Done', 'Back to AWD'], 'Done', '05-settings')
def w08(car):
    im, d = shell('Settings  ›  xDrive', 'Written · mock')
    title_block(d, 'xDrive', 'RWD now', 'RWD active',
                'Mock ECU answered. Car proof still needed.')
    witness_row(d, car)
    txt(d, 228, 240, 'Drive: RWD', XB(34), OK)
    bigbtn(d, BTN_L, 'Done', focused=True)
    bigbtn(d, BTN_R, 'Back to AWD', sub='confirm · parked only')
    rail(d, [('Now', car.xdrive, OK), ('Witness', 'P · 0 km/h', OK),
             ('Mock', 'Not car-proven', WARN)])
    footer(d, [('Tap', 'choose'), ('Rotate', 'choose'), ('Press', 'choose'),
               ('Back', 'settings')], 'Mock-tested only')
    return save_write(im, 'w08-xdrive-done.png')

@write_screen('w09-service-reset-confirm',
    _t([('Cancel', BTN_L, 'tap'), ('Reset service', BTN_R, 'primary')]),
    ['Cancel', 'Reset service'], 'Cancel', '12-service')
def w09(car):
    im, d = shell('Service  ›  Service reset', 'Parked · 0 km/h')
    title_block(d, 'Reset', 'confirm first', 'Reset oil service?',
                'Only after the oil is changed.')
    witness_row(d, car)
    txt(d, 228, 232, 'Next due resets in KOMBI.', SB(17), MUT)
    bigbtn(d, BTN_L, 'Cancel', focused=True)
    bigbtn(d, BTN_R, 'Reset service', sub='writes to KOMBI')
    rail(d, [('Due', 'Oil service', WARN), ('Witness', 'P · 0 km/h', OK),
             ('Mock', 'Not car-proven', WARN)])
    footer(d, [('Tap', 'choose'), ('Rotate', 'choose'), ('Press', 'choose'),
               ('Back', 'cancel')], 'Never one tap')
    return save_write(im, 'w09-service-reset-confirm.png')

@write_screen('w10-service-reset-done',
    _t([('Done', BTN_L, 'tap'), ('Service home', BTN_R, 'primary')]),
    ['Done', 'Service home'], 'Done', '12-service')
def w10(car):
    im, d = shell('Service  ›  Service reset', 'Written · mock')
    title_block(d, 'Done', 'mock ECU', 'Service reset',
                'KOMBI answered. Car proof still needed.')
    witness_row(d, car)
    txt(d, 228, 240, 'Oil service: reset', XB(32), OK)
    bigbtn(d, BTN_L, 'Done', focused=True)
    bigbtn(d, BTN_R, 'Service home')
    rail(d, [('Due', 'None', OK), ('Witness', 'P · 0 km/h', OK),
             ('Mock', 'Not car-proven', WARN)])
    footer(d, [('Tap', 'choose'), ('Rotate', 'choose'), ('Press', 'choose'),
               ('Back', 'service')], 'Mock-tested only')
    return save_write(im, 'w10-service-reset-done.png')

@write_screen('w11-accent-applied',
    _t([('Done', BTN_L, 'tap'), ('Change accent', BTN_R, 'primary')]),
    ['Done', 'Change accent'], 'Done', '05-settings')
def w11(car):
    im, d = shell('Settings  ›  Accent', 'Written · mock')
    title_block(d, 'Accent', 'MTools 266', f'{car.accent} everywhere',
                'One accent, every screen. MTools owns it.')
    witness_row(d, car)
    txt(d, 228, 240, f'Accent: {car.accent}', XB(32), OK)
    bigbtn(d, BTN_L, 'Done', focused=True)
    bigbtn(d, BTN_R, 'Change accent')
    rail(d, [('Accent', car.accent, ACC), ('AirPlay', 'Notice only', WARN),
             ('Android Auto', 'Untouched', OK)])
    footer(d, [('Tap', 'choose'), ('Rotate', 'choose'), ('Press', 'choose'),
               ('Back', 'settings')], 'AirPlay status only')
    return save_write(im, 'w11-accent-applied.png')

@write_screen('w12-launch-armed',
    _t([('Cancel arm', BTN_L, 'tap'), ('Reset', BTN_R, 'primary')]),
    ['Cancel arm', 'Reset'], 'Cancel arm', '10-launch (disarm)')
def w12(car):
    im, d = shell('Home  ›  Launch', 'Armed · 0 km/h')
    title_block(d, 'Armed', '0-100 km/h', 'Launch armed',
                'Timing starts when the car moves.')
    witness_row(d, car)
    txt(d, 228, 240, 'Best 3.4 s', XB(34), OK)
    txt(d, 560, 240, 'Speed 0 km/h', XB(34), TXT)
    bigbtn(d, BTN_L, 'Cancel arm', focused=True)
    bigbtn(d, BTN_R, 'Reset', sub='session')
    rail(d, [('Gear', 'P', OK), ('Speed', '0 km/h', OK),
             ('Mock', 'Not car-proven', WARN)])
    footer(d, [('Tap', 'cancel'), ('Rotate', 'choose'), ('Press', 'choose'),
               ('Back', 'disarm')], 'Parked arm only')
    return save_write(im, 'w12-launch-armed.png')

@write_screen('w13-launch-result',
    _t([('Done', BTN_L, 'tap'), ('Arm again', BTN_R, 'primary')]),
    ['Done', 'Arm again'], 'Done', '10-launch')
def w13(car):
    im, d = shell('Home  ›  Launch', 'Run saved · mock')
    title_block(d, '0-100', 'km/h', '3.5 s',
                f'Best {car.launch_best:.1f} s · mock run, not a car time.')
    witness_row(d, car)
    bigbtn(d, BTN_L, 'Done', focused=True)
    bigbtn(d, BTN_R, 'Arm again', sub='parked only')
    rail(d, [('Best', f'{car.launch_best:.1f} s', OK), ('Speed', '0 km/h', OK),
             ('Mock', 'Not car-proven', WARN)])
    footer(d, [('Tap', 'choose'), ('Rotate', 'choose'), ('Press', 'choose'),
               ('Back', 'launch')], 'Mock-tested only')
    return save_write(im, 'w13-launch-result.png')

@write_screen('w14-tune-identify',
    _t([('Stock', CHIPS3[0], 'tap'), ('Map 1', CHIPS3[1], 'tap'),
        ('Map 2', CHIPS3[2], 'tap'), ('Back', BTN_L, 'tap'),
        ('Continue', BTN_R, 'primary')]),
    ['Stock', 'Map 1', 'Map 2', 'Back', 'Continue'], 'Map 1', '05-settings')
def w14(car):
    im, d = shell('Settings  ›  Tune 272', 'Mock identify')
    title_block(d, 'Tune', '272', 'Tune slot',
                f'Vendor: {car.tune_vendor}. Pick a map.')
    witness_row(d, car)
    chips(d, ['Stock', 'Map 1', 'Map 2'], 'Map 1', 'Map 1')
    bigbtn(d, BTN_L, 'Back')
    bigbtn(d, BTN_R, 'Continue', sub='confirm next · parked')
    rail(d, [('Now', car.tune_slot, ACC), ('Vendor', 'Unconfirmed', WARN),
             ('Mock', 'Not car-proven', WARN)])
    footer(d, [('Tap', 'map'), ('Rotate', 'choose'), ('Press', 'choose'),
               ('Back', 'settings')], 'Vendor to confirm')
    return save_write(im, 'w14-tune-identify.png')

@write_screen('w15-tune-confirm',
    _t([('Cancel', BTN_L, 'tap'), ('Write Map 1', BTN_R, 'primary')]),
    ['Cancel', 'Write Map 1'], 'Cancel', 'w14-tune-identify')
def w15(car):
    im, d = shell('Settings  ›  Tune 272', 'Parked · 0 km/h')
    title_block(d, 'Tune', 'confirm first', 'Write Map 1?',
                'Keep head unit on. Do not drive.')
    witness_row(d, car)
    txt(d, 228, 232, 'Stock stays one tap away.', SB(17), MUT)
    txt(d, 228, 262, 'Battery support recommended.', SB(17), MUT)
    bigbtn(d, BTN_L, 'Cancel', focused=True)
    bigbtn(d, BTN_R, 'Write Map 1', sub='confirm · parked only')
    rail(d, [('Now', 'Stock', ACC), ('Witness', 'P · 0 km/h', OK),
             ('Mock', 'Not car-proven', WARN)])
    footer(d, [('Tap', 'choose'), ('Rotate', 'choose'), ('Press', 'choose'),
               ('Back', 'cancel')], 'Never one tap')
    return save_write(im, 'w15-tune-confirm.png')

@write_screen('w16-tune-writing',
    _t([('Writing', BTN_SOLO, 'primary')]),
    ['Writing'], 'Writing', 'none while writing')
def w16(car):
    im, d = shell('Settings  ›  Tune 272', 'Writing · mock')
    title_block(d, 'Tune', 'writing', 'Writing Map 1… 62%',
                'Do not turn off. Do not drive.')
    witness_row(d, car)
    rr(d, (228, 244, 1108, 262), 9, fill=(35, 48, 64))
    rr(d, (228, 244, 228 + int(880 * 0.62), 262), 9, fill=ACC)
    bigbtn(d, BTN_SOLO, 'Writing', focused=True, sub='wait · mock ECU')
    rail(d, [('Progress', '62%', ACC), ('Witness', 'P · 0 km/h', OK),
             ('Mock', 'Not car-proven', WARN)])
    footer(d, [('Tap', 'wait'), ('Rotate', 'wait'), ('Press', 'wait'),
               ('Back', 'locked')], 'Never interrupt a write')
    return save_write(im, 'w16-tune-writing.png')

@write_screen('w17-tune-done',
    _t([('Done', BTN_L, 'tap'), ('Back to Stock', BTN_R, 'primary')]),
    ['Done', 'Back to Stock'], 'Done', '05-settings')
def w17(car):
    im, d = shell('Settings  ›  Tune 272', 'Written · mock')
    title_block(d, 'Tune', '272', f'{car.tune_slot} active',
                'Mock ECU answered. Car proof still needed.')
    witness_row(d, car)
    txt(d, 228, 240, f'Map: {car.tune_slot}', XB(34), OK)
    bigbtn(d, BTN_L, 'Done', focused=True)
    bigbtn(d, BTN_R, 'Back to Stock', sub='confirm · parked only')
    rail(d, [('Now', car.tune_slot, OK), ('Vendor', 'Unconfirmed', WARN),
             ('Mock', 'Not car-proven', WARN)])
    footer(d, [('Tap', 'choose'), ('Rotate', 'choose'), ('Press', 'choose'),
               ('Back', 'settings')], 'Mock-tested only')
    return save_write(im, 'w17-tune-done.png')

@write_screen('w18-cluster-map-on',
    _t([('Done', BTN_L, 'tap'), ('Turn off', BTN_R, 'primary')]),
    ['Done', 'Turn off'], 'Done', '05-settings')
def w18(car):
    im, d = shell('Settings  ›  Cluster map', 'Written · mock')
    title_block(d, 'Tools', 'MTools 266', 'Cluster map on',
                'Written by MTools. Android Auto untouched.')
    witness_row(d, car)
    txt(d, 228, 240, 'Cluster map: On', XB(32), OK)
    bigbtn(d, BTN_L, 'Done', focused=True)
    bigbtn(d, BTN_R, 'Turn off', sub='confirm · parked only')
    rail(d, [('Cluster', 'On', OK), ('AirPlay', 'Notice only', WARN),
             ('Android Auto', 'Untouched', OK)])
    footer(d, [('Tap', 'choose'), ('Rotate', 'choose'), ('Press', 'choose'),
               ('Back', 'settings')], 'NBT-AAD untouched')
    return save_write(im, 'w18-cluster-map-on.png')

@write_screen('w19-xdrive-gate-moving',
    _t([('Back', BTN_L, 'tap'), ('Switch to RWD', BTN_R, 'primary')]),
    ['Back'], 'Back', '05-settings',
    disabled={'Switch to RWD': 'park to enable: gear D, 12 km/h'})
def w19(car):
    im, d = shell('Settings  ›  xDrive', 'Moving · locked', WARN)
    title_block(d, 'xDrive', 'park first', 'Park to switch',
                'xDrive writes need P + 0 km/h.')
    witness_row(d, car)  # car set to D / 12 by caller for this frame
    txt(d, 228, 240, 'Now: AWD', XB(32), TXT)
    bigbtn(d, BTN_L, 'Back', focused=True)
    bigbtn(d, BTN_R, 'Switch to RWD', enabled=False, sub='park to enable')
    rail(d, [('Now', 'AWD', ACC), ('Witness', 'D · 12 km/h', FAULT),
             ('Mock', 'Not car-proven', WARN)])
    footer(d, [('Tap', 'back'), ('Rotate', 'back'), ('Press', 'back'),
               ('Back', 'settings')], 'No write while moving')
    return save_write(im, 'w19-xdrive-gate-moving.png')

# ------------------------------------------------------------- base screens
BASE_FILES = {  # screen id -> design PNG (12 file stem differs)
    '01-launcher': '01-launcher.png', '02-boost': '02-boost.png',
    '03-fullscan': '03-fullscan.png', '04-livedata': '04-livedata.png',
    '05-settings': '05-settings.png', '06-scan-progress': '06-scan-progress.png',
    '07-fault-detail': '07-fault-detail.png',
    '08-boost-warning': '08-boost-warning.png',
    '09-diagnostics-busy': '09-diagnostics-busy.png',
    '10-launch': '10-launch.png', '11-strobe': '11-strobe.png',
    '12-service': '12-service-tools.png', '13-updates': '13-updates.png',
    '14-installer-inventory': '14-installer-inventory.png',
    '15-installer-dryrun': '15-installer-dryrun.png',
    '16-installer-backup': '16-installer-backup.png',
    '17-installer-progress': '17-installer-progress.png',
    '18-installer-verify': '18-installer-verify.png',
    '19-installer-rollback': '19-installer-rollback.png',
    '20-installer-gate': '20-installer-gate.png',
    '21-onboard-welcome': '21-onboard-welcome.png',
    '22-onboard-touch': '22-onboard-touch.png',
    '23-onboard-scan': '23-onboard-scan.png',
    '24-onboard-accent': '24-onboard-accent.png',
    '25-onboard-done': '25-onboard-done.png',
}
STATE_FILES = sorted(os.listdir(os.path.join(DESIGN, 'states')))

def targets_for(screen):
    if screen in layout.TARGETS:
        return layout.TARGETS[screen]
    return layout.INSTALLER_TARGETS[screen]

def contact_sheet(paths, out_name, cols, thumb_w=480):
    thumbs = []
    for p in paths:
        im = Image.open(p).convert('RGB')
        thumbs.append(im.resize((thumb_w, int(thumb_w * im.height / im.width)),
                                Image.LANCZOS))
    rows = (len(thumbs) + cols - 1) // cols
    cell_h = max(t.height for t in thumbs) + 8
    sheet = Image.new('RGB', (cols * (thumb_w + 8) + 8, rows * cell_h + 8),
                      (7, 10, 15))
    for i, t in enumerate(thumbs):
        sheet.paste(t, (8 + (i % cols) * (thumb_w + 8),
                        8 + (i // cols) * cell_h))
    sheet.save(os.path.join(OUT, out_name))
    return out_name, sheet.size

def bench(fn, reps=7):
    times = []
    for _ in range(reps):
        t0 = time.perf_counter(); fn(); times.append(
            (time.perf_counter() - t0) * 1000)
    return round(statistics.median(times), 2)

def main():
    results = {'mock_only': True, 'car_proven': False, 'screens': [],
               'states': [], 'write_flows': [], 'first_run': [],
               'focus_checks': 0, 'refusals': [], 'writes': [], 'perf_ms': {}}
    car = MockCar()

    # 1) tap-through every base screen + screenshot (framebuffer copy)
    for screen, fname in BASE_FILES.items():
        spec = layout.FOCUS[screen]
        inst = screen in layout.INSTALLER_TARGETS  # desktop: >=64, primary >=72 (actual 80)
        n = verify_focus_sync(screen, targets_for(screen), spec['order'],
                              spec['default'], spec['back'], spec['disabled'],
                              min_t=64 if inst else 76,
                              min_primary=72 if inst else 88)
        results['focus_checks'] += n
        src = os.path.join(DESIGN, fname)
        dst = os.path.join(OUT, 'screens', fname)
        t0 = time.perf_counter(); shutil.copyfile(src, dst)
        ms = (time.perf_counter() - t0) * 1000
        with Image.open(dst) as im:
            dims = im.size
        results['screens'].append(dict(screen=screen, file=f'screens/{fname}',
            dims=dims, default=spec['default'], back=spec['back'],
            targets=len(targets_for(screen)), frame_ms=round(ms, 2)))
    for fname in STATE_FILES:
        if not fname.endswith('.png'):
            continue
        shutil.copyfile(os.path.join(DESIGN, 'states', fname),
                        os.path.join(OUT, 'states', fname))
        with Image.open(os.path.join(OUT, 'states', fname)) as im:
            dims = im.size
        results['states'].append(dict(file=f'states/{fname}', dims=dims))

    # 2) write flows against mock ECUs, in the maintainer's order, screenshot each.
    #    Confirm screens render BEFORE the write; done screens after.
    def render(key):
        spec = WRITE_SCREENS[key]
        results['focus_checks'] += verify_focus_sync(
            key, spec['targets'], spec['order'], spec['default'],
            spec['back'], spec['disabled'])
        t0 = time.perf_counter()
        path = spec['render'](car)
        results['write_flows'].append(dict(
            screen=key, file=path, default=spec['default'],
            render_ms=round((time.perf_counter() - t0) * 1000, 2)))
    def refused(label, fn):
        try:
            fn()
        except Refused as e:
            results['refusals'].append(f'{label}: {e}'); return
        raise AssertionError(f'{label} should have been refused')

    render('w01-fault-clear-confirm')
    refused('clear without confirm', lambda: car.clear_faults())
    assert car.clear_faults(confirm=True) == 2 and not car.faults
    render('w02-fault-clear-done')
    render('w03-strobe-ready')
    car.strobe_start('Wig-wag', confirm=True); render('w04-strobe-running')
    car.strobe_stop(); assert car.strobe == 'off'
    render('w05-exhaust-flap'); car.set_flap('Open', confirm=True)
    render('w06-exhaust-flap-done')
    render('w07-xdrive-confirm'); car.set_xdrive('RWD', confirm=True)
    render('w08-xdrive-done')
    render('w09-service-reset-confirm'); car.service_reset(confirm=True)
    render('w10-service-reset-done')
    car.set_accent('Copper', confirm=True); render('w11-accent-applied')
    car.launch_arm(confirm=True); render('w12-launch-armed')
    car.launch_run(3.5); render('w13-launch-result')
    render('w14-tune-identify'); render('w15-tune-confirm')
    render('w16-tune-writing'); car.tune_write('Map 1', confirm=True)
    render('w17-tune-done')
    car.set_cluster_map(True, confirm=True); render('w18-cluster-map-on')
    # gate witness: moving car refuses every write; frame shows it locked
    car.gear, car.speed = 'D', 12
    for label, fn in [('xDrive moving', lambda: car.set_xdrive('AWD', True)),
                      ('flap moving', lambda: car.set_flap('Auto', True)),
                      ('clear moving', lambda: car.clear_faults(True)),
                      ('strobe moving', lambda: car.strobe_start('Steady', True)),
                      ('tune moving', lambda: car.tune_write('Stock', True)),
                      ('service moving', lambda: car.service_reset(True))]:
        refused(label, fn)
    render('w19-xdrive-gate-moving')
    car.gear, car.speed = 'P', 0
    assert car.airplay == 'Notice only' and 'untouched' in car.nbt_aad
    results['writes'] = car.writes
    results['final_mock_state'] = dict(
        faults=car.faults, flap=car.flap, xdrive=car.xdrive,
        accent=car.accent, cluster_map=car.cluster_map,
        service_due=car.service_due, tune_slot=car.tune_slot,
        strobe=car.strobe, airplay=car.airplay, nbt_aad=car.nbt_aad)

    # 3) first-run rehearsal, exactly the maintainer's sequence (mock dwell labelled)
    fresh = MockCar()
    seq = [('01-inventory', '14-installer-inventory.png', 20),
           ('02-dry-run', '15-installer-dryrun.png', 30),
           ('03-backup', '16-installer-backup.png', 45),
           ('04-install', '17-installer-progress.png', 90),
           ('05-verify', '18-installer-verify.png', 20),
           ('06-welcome', '21-onboard-welcome.png', 10),
           ('07-touch', '22-onboard-touch.png', 15),
           ('08-first-scan-ask', '23-onboard-scan.png', 10),
           ('09-scan-running', '06-scan-progress.png', 20),
           ('10-scan-done-36', '03-fullscan.png', 15),
           ('11-accent', '24-onboard-accent.png', 10),
           ('12-done', '25-onboard-done.png', 10),
           ('13-launcher', '01-launcher.png', 0)]
    scan = fresh.scan()
    assert len(scan) == 36 and sum(1 for v in scan.values() if v) == 2
    total_mock_s = 0
    for i, (step, fname, dwell) in enumerate(seq, 1):
        dst = os.path.join(OUT, 'first-run', f'{step}.png')
        t0 = time.perf_counter()
        shutil.copyfile(os.path.join(DESIGN, fname), dst)
        ms = (time.perf_counter() - t0) * 1000
        total_mock_s += dwell
        results['first_run'].append(dict(step=step, file=f'first-run/{step}.png',
            source=fname, mock_dwell_s=dwell, cum_mock_s=total_mock_s,
            frame_ms=round(ms, 2)))
    results['first_run_mock_total_s'] = total_mock_s

    # 4) host performance (HOST ONLY, not HU/QNX numbers)
    def render_scan_grid():
        im, d = canvas()
        from render4 import scan_grid
        scan_grid(d, 'done'); im.resize((1440, 540), Image.LANCZOS)
    def render_fault_list():
        im, d = canvas()
        for i, n in enumerate(ECU_NAMES):  # 36-row list, paged 6/page x6
            y = 64 + (i % 6) * 76
            rr(d, (196, y, 1140, y + 68), 12, fill=PANEL, outline=LINE)
            txt(d, 228, y + 18, n, XB(20), TXT)
            txt(d, 1108, y + 18, 'clear', B(17), OK, anchor='ra')
        im.resize((1440, 540), Image.LANCZOS)
    def hit_tests():
        spec = layout.FOCUS['03-fullscan']
        m = FocusModel(layout.TARGETS['03-fullscan'], spec['order'],
                       spec['default'], spec['back'])
        for i in range(1000):
            m.tap_xy(196 + (i % 944), 56 + (i % 432))
    def mock_scan():
        c = MockCar(); assert len(c.scan()) == 36
    results['perf_ms'] = {
        'fullscan_grid_render_36cells_median': bench(render_scan_grid),
        'fault_list_render_36rows_median': bench(render_fault_list),
        'hit_test_1000_taps_median': bench(hit_tests),
        'mock_scan_36ecu_loop_median': bench(mock_scan, reps=21),
        'note': 'host PC only; HU/QNX frame time UNVERIFIED',
    }

    # 5) contact sheets for director review
    sheets = {}
    sheets['screens'] = contact_sheet(
        [os.path.join(OUT, s['file']) for s in results['screens']] +
        [os.path.join(OUT, s['file']) for s in results['states']],
        'contact-screens-states.png', cols=5)
    sheets['write'] = contact_sheet(
        [os.path.join(OUT, s['file']) for s in results['write_flows']],
        'contact-write-flows.png', cols=4, thumb_w=720)
    sheets['first_run'] = contact_sheet(
        [os.path.join(OUT, s['file']) for s in results['first_run']],
        'contact-first-run.png', cols=4, thumb_w=720)
    results['contact_sheets'] = sheets

    with open(os.path.join(OUT, 'results.json'), 'w') as f:
        json.dump(results, f, indent=1, default=str)
    print(f"screens {len(results['screens'])} states {len(results['states'])} "
          f"write {len(results['write_flows'])} first-run "
          f"{len(results['first_run'])} focus_checks {results['focus_checks']}")
    print('writes:', ', '.join(car.writes))
    print('refusals:', len(results['refusals']))
    for r in results['refusals']:
        print('  REFUSED', r)
    print('perf_ms:', results['perf_ms'])
    print('first-run mock total s:', total_mock_s)
    print('sheets:', sheets)

if __name__ == '__main__':
    main()
