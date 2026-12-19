#!/usr/bin/env python3
"""Mechanical UI checks: touch targets (>=76, primary >=88, gaps >=10,
state-variant focus (25x5=125 cells: 99 focus / 6 redirect / 20 N/A),
target lists in spatial reading order, focus order = spatial minus
disabled (Phase 12 fix2 C12-03; a drawn disabled button must be
declared, e.g. 17 Back (locked)),
day-hero band regression (opaque paint, no white two-tone band),
no overlaps, design zone x180..1140 -- NOT proven touch; proven key
row x316..1124 only (C12-02, 49/92 HU targets extend outside it),
WCAG palette-pair contrast (arithmetic, not legibility proof C12-05),
word counts, mock-green / concept-button / NBT-AAD-foreign guards.
TARGETS holds HU screens 01-13 + onboarding 21-25; installer 14-20 checked at 1280x800; final PNG dimensions checked exactly, so every violation is a hard
FAIL (exit 1); there are no car-verify flags left to hide behind.

Overlap vs gap (cycle 3 fix): the old gap test required gx>=0 or gy>=0,
so a pair overlapping in both axes (gx<0 and gy<0) was silently skipped
-- overlapping targets passed. It also required gx,gy > -76, so wide
stacked rows with a <10px vertical gap were skipped too. pair_issues()
below tests overlap first (positive-area intersection, containment
included), then tight gaps for every non-overlapping pair.
--self-test runs only the negative self-test; a normal run includes it."""
import ast, itertools, json, re, sys
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from layout import (TARGETS, TEXT_PAIRS, WORDS, DESIGN_X0, DESIGN_X1,
                    KEYROW_X0, KEYROW_X1, MIN_T, HIT_SLOP, HIT_Y0,
                    HIT_Y1, hit_targets,
                    MIN_PRIMARY, MIN_GAP, INSTALLER_TARGETS, INSTALLER_WORDS,
                    INSTALLER_W, INSTALLER_H, SCREEN_FILES, FOCUS,
                    DAY_TEXT_PAIRS, STATE_FILES, STATES, STATE_FOCUS,
                    NEVER_DEFAULT, STATE_NEVER_DEFAULT, STATE_WORDS,
                    STATE_FILL_TARGETS)
import os, struct
from bundle_truth import load_bundle_truth

def lum(c):
    def f(v):
        v /= 255; return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = [f(v) for v in c]; return 0.2126 * r + 0.7152 * g + 0.0722 * b

def ratio(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True); return (la + 0.05) / (lb + 0.05)

def pair_issues(targets):
    """Return (overlaps, tight_gaps) for one screen's targets.

    Overlap = positive-area intersection (touching edges are gap 0, not
    overlap). Tight gap = non-overlapping pair whose x and y separations
    are both < MIN_GAP (separation <= 0 on an axis means the projections
    overlap on that axis, so the other axis carries the gap)."""
    overlaps, gaps = [], []
    for (n1, a, _), (n2, b, _) in itertools.combinations(targets, 2):
        ox = min(a[2], b[2]) - max(a[0], b[0])   # >0: x projections overlap
        oy = min(a[3], b[3]) - max(a[1], b[1])   # >0: y projections overlap
        if ox > 0 and oy > 0:
            overlaps.append(f'{n1}/{n2} overlap {ox}x{oy}')
            continue
        gx = max(b[0] - a[2], a[0] - b[2])       # >0: separated in x by gx
        gy = max(b[1] - a[3], a[1] - b[3])       # >0: separated in y by gy
        if gx < MIN_GAP and gy < MIN_GAP:
            gaps.append(f'{n1}/{n2} gap {max(gx, gy)}')
    return overlaps, gaps


STATUS_ONLY = ('AirPlay', 'Android Auto', 'NBT-AAD', 'NBTApps')

def spatial_order(targets):
    """Reading order: row bands (y-interval overlap), then x, then y.
    Phase 12 fix2 (C12-03): rotate order must follow geometry."""
    items = sorted(targets, key=lambda t: (t[1][1], t[1][0]))
    bands = []
    for t in items:
        if bands and t[1][1] < bands[-1][0]:
            bands[-1][1].append(t)
            bands[-1][0] = max(bands[-1][0], t[1][3])
        else:
            bands.append([t[1][3], [t]])
    out = []
    for _y1, band in bands:
        out += [n for n, _r, _k in sorted(
            band, key=lambda t: (t[1][0], t[1][1]))]
    return out

# Default-last exceptions (C12-03): primary-right dialogs where a
# reverse detent reaches the secondary, and installer desktop
# screens where Tab wraps (HU clamped rotate does not apply).
DEFAULT_LAST_OK = {
    '21-onboard-welcome': 'Start primary right; reverse reaches Skip',
    '22-onboard-touch': 'Next primary right; reverse reaches Back/demo',
    '25-onboard-done': 'Open Gauges primary right; reverse reaches Accent',
    '14-installer-inventory': 'desktop Tab wraps',
    '16-installer-backup': 'desktop Tab wraps (error default Change folder)',
    '18-installer-verify': 'desktop Tab wraps',
    '20-installer-gate': 'desktop Tab wraps',
}

def focus_issues(screen, targets, spec):
    """Focus-order completeness / no traps / touch parity for one screen.

    - completeness: order + disabled == touch target names, exactly once
    - default is focusable; rotate (+1 from first, -1 from last, clamped
      per input.KeyRow.rotate) reaches every focusable element
    - no trap: a BACK destination is declared and is not the screen itself
      (17-installer-progress is the one declared exception: Back locked
      while writing, Cancel safely is the escape and is focusable)
    - touch parity: every focusable element is a touch target (by the
      completeness equality) and every non-focusable touch target is a
      declared disabled element with a reason
    - status-only rows (AirPlay; foreign NBT-AAD via NBTApps,
      detection-only) are never targets/focusable
    - order is spatial reading order (C12-03)
    """
    issues = []
    names = [n for n, _, _ in targets]
    order, disabled = spec['order'], spec['disabled']
    if len(order) != len(set(order)):
        issues.append('duplicate in focus order')
    if set(order) & set(disabled):
        issues.append('element both focusable and disabled')
    if set(order) | set(disabled) != set(names):
        issues.append(f'focus+disabled != targets '
                      f'(missing {sorted(set(names)-set(order)-set(disabled))}, '
                      f'extra {sorted((set(order)|set(disabled))-set(names))})')
    if spec['default'] not in order:
        issues.append(f"default {spec['default']!r} not focusable")
    elif (len(order) > 1 and spec['default'] == order[-1]
          and screen not in DEFAULT_LAST_OK):
        # clamped rotate: forward from a last-position default is dead
        issues.append(f"focus-hostile default {spec['default']!r} "
                      f'is last in order (clamped end)')
    # spatial order (skip dummy rects in synthetic self-tests)
    rects = {n: r for n, r, _k in targets}
    if len(set(rects.values())) == len(rects) and len(rects) > 1:
        want = [n for n in spatial_order(targets) if n not in disabled]
        if order != want:
            issues.append(f'focus order {order} != spatial {want}')
    for n, reason in disabled.items():
        if not reason.strip():
            issues.append(f'disabled {n!r} has no reason')
    # rotate reachability, clamped ends (input.KeyRow.rotate semantics)
    if order:
        seen, i = set(), 0
        for _ in range(len(order) + 2):
            seen.add(order[i]); i = min(len(order) - 1, i + 1)
        if seen != set(order):
            issues.append('rotate +1 does not reach every element')
        seen, i = set(), len(order) - 1
        for _ in range(len(order) + 2):
            seen.add(order[i]); i = max(0, i - 1)
        if seen != set(order):
            issues.append('rotate -1 does not reach every element')
    back = spec['back'].strip()
    if not back:
        issues.append('no BACK destination (trap)')
    elif back == screen:
        issues.append('BACK loops to itself (trap)')
    elif screen == '17-installer-progress' and not (
            {'Cancel safely', 'Close'} & set(order)):
        # writing state: Cancel safely is the escape; error layout
        # (elements override): Close is. One must always be focusable.
        issues.append('installer progress: no focusable escape')
    for n in names + order:
        if any(s in n for s in STATUS_ONLY):
            issues.append(f'status-only row {n!r} is a target/focusable')
    return issues

# Exact state-variant census (Phase 5 cycle 2). Changing a variant kind
# must update this census in the same commit, or the checker fails.
STATE_CENSUS = {'focus': 99, 'redirect': 6, 'na': 20}
# Only these two state renders relabel buttons vs the base screen; any
# other elements override (or a changed label set) fails, so an element
# cannot silently vanish from a variant.
STATE_ELEMENTS = {
    ('14-installer-inventory', 'error'):
        ('Close', 'Copy details', 'Check again'),
    ('17-installer-progress', 'error'):
        ('Close', 'Restore backup', 'Try again'),
}

def variant_spec(screen, var):
    """Resolve one focus variant to a focus_issues spec + element list.
    Order = element list minus disabled (relative order preserved);
    default/back fall back to the base FOCUS entry when not overridden."""
    base = FOCUS[screen]
    _all = dict(TARGETS); _all.update(INSTALLER_TARGETS)
    elements = var['elements'] or [n for n, _r, _k in _all[screen]]
    spec = {'order': [e for e in elements if e not in var['disabled']],
            'default': var['default'] or base['default'],
            'back': var['back'] or base['back'],
            'disabled': var['disabled']}
    return spec, elements

def state_focus_issues(state_focus=None):
    """Validate all 125 state cells. Returns (lines, counts, issues)."""
    state_focus = STATE_FOCUS if state_focus is None else state_focus
    lines, issues = [], []
    counts = {'focus': 0, 'redirect': 0, 'na': 0}
    if set(state_focus) != set(FOCUS):
        issues.append(f'state screens != focus screens '
                      f'({sorted(set(state_focus) ^ set(FOCUS))})')
    for screen in sorted(set(state_focus) & set(FOCUS),
                         key=lambda k: int(k[:2])):
        cells = state_focus[screen]
        if set(cells) != set(STATES):
            issues.append(f'{screen}: states {sorted(cells)} != {STATES}')
        parts = []
        for state in STATES:
            var = cells.get(state)
            if var is None:
                parts.append(f'{state}[MISSING]'); continue
            kind = var.get('kind')
            if kind not in counts:
                issues.append(f'{screen}/{state}: bad kind {kind!r}')
                parts.append(f'{state}[bad kind]'); continue
            counts[kind] += 1
            if kind == 'na':
                if not var.get('reason', '').strip():
                    issues.append(f'{screen}/{state}: N/A without reason')
                parts.append(f'{state}[N/A]')
            elif kind == 'redirect':
                tgt = state_focus.get(var.get('screen'), {}).get(
                    var.get('state'), {})
                if tgt.get('kind') != 'focus':
                    issues.append(f'{screen}/{state}: redirect to '
                                  f"{var.get('screen')}/{var.get('state')} "
                                  f'is not a focus variant')
                if (var.get('screen'), var.get('state')) == (screen, state):
                    issues.append(f'{screen}/{state}: redirect to itself')
                if not var.get('reason', '').strip():
                    issues.append(f'{screen}/{state}: redirect w/o reason')
                parts.append(f"{state}[->{var.get('screen')}/"
                             f"{var.get('state')}]")
            else:
                if var['elements'] is not None and tuple(
                        var['elements']) != STATE_ELEMENTS.get(
                        (screen, state)):
                    issues.append(f'{screen}/{state}: elements override '
                                  f"{var['elements']} not whitelisted")
                spec, elements = variant_spec(screen, var)
                _all = dict(TARGETS); _all.update(INSTALLER_TARGETS)
                _rect = {n: r for n, r, _k in _all[screen]}
                _slots = [(356, 688, 596, 768), (612, 688, 836, 768),
                          (852, 688, 1232, 768)]
                dummy = [(e, _slots[i] if var['elements'] else
                          _rect.get(e, (0, 0, 1, 1)), 'tap')
                         for i, e in enumerate(elements)]
                iss = focus_issues(screen, dummy, spec)
                if spec['default'] in STATE_NEVER_DEFAULT:
                    iss.append(f"destructive default {spec['default']!r}")
                if iss:
                    issues.append(f"{screen}/{state}: {'; '.join(iss)}")
                dis = ','.join(sorted(var['disabled'])) or 'none'
                parts.append(f"{state}[default {spec['default']}; "
                             f"disabled {dis}]")
        lines.append(f"- {screen}: " + ' '.join(parts) + ' | '
                     + ('FAIL' if any(i.startswith(screen + '/')
                                      for i in issues) else 'PASS'))
    if counts != STATE_CENSUS:
        issues.append(f'state census {counts} != {STATE_CENSUS}')
    for screen, base in FOCUS.items():
        if base['default'] in NEVER_DEFAULT:
            issues.append(f"{screen}: destructive base default")
    return lines, counts, issues

def band_issues(day_mean, night_mean):
    """Day-hero regression: the door band must be opaque paint, not the
    white day panel showing through translucent overlay polygons.
    day_mean/night_mean = mean RGB of the same band region on the day
    and night launcher renders. Opaque paint => day ~= night and far
    from white; the cycle-1 bug gave day ~(235,240,245)."""
    issues = []
    if sum(day_mean) / 3 > 115:  # QA p5c2: 140 let a light-grey band pass; paint mean is ~82
        issues.append(f'day band near-white {day_mean}')
    if max(abs(a - b) for a, b in zip(day_mean, night_mean)) > 10:
        issues.append(f'day/night band differ {day_mean} vs {night_mean} '
                      f'(panel showing through: alpha hole)')
    return issues


# Phase 7: terminology/allocation + delivery-gallery guards. The checker
# previously validated geometry/contrast/focus only, so stale words
# (0-60 mph, AirPlay Ready, invented 1.0/Stable, RoadJet entry name,
# Back step back on 21) passed while contradicting user-guide/manifest.
# WORDS/INSTALLER_WORDS are the declared visible strings; GALLERY.md +
# contact sheet are the delivery artefacts.
FORBIDDEN_WORDS = ('0-60', 'mph', 'AirPlay Ready', 'MDeck Suite 1.0',
                   'Channel Stable', 'Last check 2 min ago',
                   # Phase 8: AirPlay does not run alongside (only
                   # Android Auto/NBT-AAD does); 12 is Service, not Tools.
                   # Phase 10 bundle truth: 271 receiver IS in the bundle
                   # (optional GPL), 264 IS OwlDrive HealthOwlFS, 274 M Apps
                   # IS an optional alternative - the old notice-only /
                   # OwlDrive-untouched / 274-reserved words are stale.
                   'AirPlay Runs alongside', 'Home Settings',
                   'notice-only', 'OwlDrive untouched', 'OwlDrive foreign',
                   '274 launcher', 'Road Jet', 'Change USB', 'On USB',
                   # Phase 10 fix round (audit C): stale names/claims
                   'Full Scan', 'Home MStrobe', 'Save report', 'Save plan',
                   'report to USB', 'USB link', 'All checks passed',
                   'Every screen', 'Both work everywhere',
                   'Guide lives', 'one click', 'Found your car',
                   '5 clashes', 'Excluded in v1', 'Mode Read-only',
                   'YOUR CAR M5', 'Step 3 of 5',
                   # FIX2: pre-current bundle truth is stale;
                   # version tokens are banned generically vs the
                   # runtime truth (superseded_version_issues,
                   # C13-01), not by a hand list that goes stale.
                   '19.4 MB', '67.5 MB', 'seed next bundle',
                   'seed possible', 'learned-skip', 'units.prefs not in',
                   'exact-36 seed possible',
                   # Phase 12 fix2: proven-zone overclaim, AA-managed
                   # implication, live-looking mock claims
                   'proven x180', 'proven zone', 'proven touch zone',
                   'Android Auto Connected', 'Runs alongside',
                   'runs alongside', 'verify Android Auto',
                   'Your current apps still work',
                   'Snapshot · 2 min ago', 'asks to confirm first',
                   # R-C12-1: hero art is 2021 LCI, not the maintainer's car
                   'Your car illustration', 'YOUR CAR')
REQUIRED_WORDS = {
    '01-launcher': ('2021 LCI lineart your car is pre-LCI', 'Gauges',
                    'Fault codes', 'example values', 'Tools',
                    'NBT-AAD foreign detection only',
                    'not shipped menus', 'not tappable'),
    '02-boost': ('Example values', 'right bank 0x12 only'),
    '03-fullscan': ('Fault codes 264', 'Exact-36 seed shipped',
                    'KOMBI cluster', 'HU head unit', 'AMP amplifier',
                    'Gateway free example',
                    'Example codes', 'not tappable'),
    '05-settings': ('271 personal-only GPL',
                    'status only not tappable',
                    'NBT-AAD foreign via NBTApps detection',
                    'not AA sender', 'Cluster map concept only',
                    'Motif concept only', 'Tools 266',
                    'Tools-owned apps', 'Day night switch concept'),
    '07-fault-detail': ('Save snapshot', 'extra 105', 'Example codes'),
    '08-boost-warning': ('Example', 'UNVERIFIED', 'single-bank'),
    '09-diagnostics-busy': ('No queue', 'Retry later',
                            'Foreign NBT-AAD via NBTApps',
                            'Detection only'),
    '10-launch': ('0-100 km/h', '100-200 km/h', 'Example times'),
    '11-strobe': ('Strobe (parked only) 265', 'gates OFF',
                  '2021 LCI lineart your car is pre-LCI',
                  'menu says parked only'),
    '12-service': ('Home Service', 'extra 105', 'example state'),
    '13-updates': ('273 reserved', 'slim/full',
                   'Last check never', 'Channel None in v1',
                   'explains installs nothing'),
    '21-onboard-welcome': ('Back exits guide', 'exact-36 seed shipped',
                           'Strobe (parked only)',
                           'right bank 0x12 only', 'gates OFF',
                           'not in bundle',
                           '2021 LCI lineart your car pre-LCI'),
    '22-onboard-touch': ('touch UNVERIFIED', 'design zone x180',
                         'proven key row x316',
                         'controller is the proven'),
    '23-onboard-scan': ('exact-36 seed shipped', 'units.prefs',
                        'extra 105 personal-only'),
    '24-onboard-accent': ('its own apps only', 'selected', 'focus'),
    '25-onboard-done': ('gates OFF', 'manual SSH',
                        '2021 LCI lineart your car pre-LCI'),
}
# C15-01/CD14-01: SSH-already-unlocked precondition (constraints.md:
# no Enavevo shortcut; MDeck never opens SSH). One canonical line,
# drawn SB(16) on 14/16/nocar (+14/16 day palette swaps), declared
# punctuation-free in layout words. Guard is four-legged in
# ssh_unlock_issues(): declared, day declared, source literal x3
# (one copy per screen, so declared-only drift cannot fake it),
# banned implication. C15-02: 'Bavarian' declared drift is banned
# from declared words + sources until/unless actually drawn.
SSH_LINE = ('SSH must already be unlocked by your tooling '
            '\u2014 MDeck does not open SSH; no Enavevo route. '
            'Stop if not.')
SSH_DECLARED = ('SSH must already be unlocked by your tooling '
                'MDeck does not open SSH no Enavevo route Stop if not')
SSH_BANNED = ('mdeck opens ssh', 'mdeck will open ssh',
              'mdeck unlocks ssh', 'unlock ssh for you',
              'enavevo unlock', 'enavevo exploit',
              'via enavevo', 'using enavevo', 'enavevo shortcut',
              'bavarian')
REQUIRED_STATE_WORDS = {
    'states/01-launcher-day': ('10:43', 'switch trigger TBD', 'example'),
    'states/02-boost-day': ('10:43', 'switch trigger TBD', 'example'),
    'states/03-fullscan-partial': ('20 clear', '13 not asked'),
    'states/10-launch-gate-moving': ('locked while moving', 'Back'),
    'states/12-service-busy': ('extra 105', 'wait'),
    'states/14-installer-nocar': ('No SSH answer on ENET', 'Never guess',
                                  SSH_DECLARED),
    'states/14-installer-inventory-day': (SSH_DECLARED,),
    'states/16-installer-backup-day': (SSH_DECLARED,),
    'states/17-installer-error': ('Restore backup', 'byte-for-byte'),
    # Phase 11 state-coverage additions
    'states/11-strobe-ready': ('Parked', 'Start enabled', 'Back default',
                               'gates OFF'),
    'states/13-updates-explains': ('explains', 'installs nothing',
                                   'Back default'),
    'states/18-installer-firstopen': ('First open', '264 Fault codes',
                                      'first-open unproven',
                                      'not car-proven'),
    'states/20-installer-foreign': ('Refused', 'foreign', 'diagbridge',
                                    'do not delete'),
    'states/23-onboard-scan-busy': ('Gateway busy', 'Run first scan disabled',
                                   'Later default'),
}
# Phrases that must exist in the render sources themselves, so declared
# WORDS cannot drift from what is actually drawn (C-16 blind spot).
REQUIRED_SOURCE = ('concept wizard', 'installer.py --dry-run',
                   '.zip.sha256 sidecar', 'before extracting',
                   'personal-only', '--allow-personal-only',
                   'slim', 'full', 'gateway auto',
                   'HealthOwlFS/ExhaustOwl',
                   'INSTEAD of 260-263/265', 'gates OFF',
                   'Strobe (parked only)',
                   'exact-36 seed shipped', 'right bank 0x12 only',
                   'illustration', 'likeness unverified',
                   'NOT TAPPABLE', 'not tappable', 'Example values',
                   'Refused — nothing changed', 'diagbridge',
                   'chmod 755', 'manual SSH', '10:43',
                   'switch trigger TBD', 'locked while moving',
                   'choices are CLI flags',
                   'locked · manual SSH, no start button',
                   'SEPARATE RISK', 'NBTApps', 'Detection only',
                   'design zone x180', 'proven key row x316',
                   'CLI prints diff', 'no GUI', SSH_LINE)
# Semantic requirements only: version/sizes/menu/personal/gateway/seed
# values are derived from bundle-manifest.json at runtime (bundle_issues),
# never hard-coded here, so a bundle bump cannot pass stale (C-16).
REQUIRED_INSTALLER = {
    '14-installer-inventory': ('installer.py CLI', 'manual SSH copy',
                               'framework hashes', 'diagbridge',
                               '.zip.sha256 sidecar', 'before extracting',
                               'Slim', 'Full', 'personal-only',
                               'No GUI USB installer', SSH_DECLARED),
    '15-installer-dryrun': ('270 RoadJet', '264 Fault codes HealthOwlFS',
                            'exact-36 seed shipped', 'gateway auto',
                            'Strobe (parked only)',
                            '271 AirPlay', 'personal-only GPL opt-in',
                            '272 Tune personal-only pick exactly 1',
                            '273 Updates absent', '274 M Apps',
                            'INSTEAD of 260-263', 'Extras 105 personal-only',
                            '112 xDrive write', '118 exhaust write',
                            '--allow-personal-only', 'slim default only',
                            'free space', 'NBT-AAD foreign detection only',
                            'CLI prints diff no printer', 'gates OFF'),
    '16-installer-backup': ('SSH', 'chmod 755', 'gateway-ip.txt',
                            'HealthOwlFS', 'ExhaustOwl', 'keep auto',
                            'Sidecar verified', 'mileages',
                            'PC folder you pick manually',
                            'no start button', 'CLI has no backup check',
                            SSH_DECLARED),
    '17-installer-progress': ('Step 4 of 5', 'Example progress',
                              'chmod 755', 'hold volume knob',
                              'manual SSH stop copy yourself',
                              'auto HealthOwlFS ExhaustOwl'),
    '18-installer-verify': ('not car-proven', '0 11 as a set',
                            'exact-36 seed shipped',
                            'first-open unproven', 'gates OFF',
                            'NBT-AAD foreign via NBTApps detection only',
                            'Copy summary no GUI', 'auto files match'),
    '19-installer-rollback': ('manual SSH', 'byte-for-byte',
                              'no confirm screen', 'No one-click'),
    '20-installer-gate': ('Refused', 'sidecar', 'before extracting',
                          'diagbridge', 'personal-only',
                          'Copy details no GUI',
                          '--allow-personal-only', 'do not delete'),
}
GALLERY_DIMS = (3800, 2430)  # src/gen_gallery.py SHEET_W x SHEET_H
# Phase 10: current-status design docs must not carry the stale
# pre-RC version example or pre-bundle AirPlay/OwlDrive wording.
# ('271 optional' alone is now TRUE for the bundle, so it is not banned;
# the stale claim was notice-only/excluded.)
# (Historical QA logs are not scanned; phrases are specific so that
# 'not 0-60 mph' / 'never Ready' negations stay clean.)
FORBIDDEN_DOC_TERMS = ('0.5.0-phase5', '271 AirPlay notice-only',
                       'notice-only', 'Road Jet', 'Found your car',
                       '5 clashes', 'OwlDrive untouched',
                       'OwlDrive/foreign untouched',
                       'receiver separate/excluded',
                       '274 reserved', '273/274 reserved',
                       'OwlDrive / NBT-AAD: untouched',
                       '274 launcher reserved',
                       # FIX2: latest Phase-10 section + gallery must
                       # not carry pre-9.3 truth
                       '19.4 MB', '67.5 MB', 'seed next bundle',
                       'possible in the next bundle', 'learned-skip',
                       # Phase 12 fix2 current docs
                       'proven x180', 'proven zone',
                       'Android Auto Connected', 'Runs alongside',
                       'runs alongside', 'verify Android Auto',
                       'Your current apps still work',
                       'asks to confirm first',
                       # R-C12-3: stale DESIGN/specs rows (19 is
                       # manual SSH, no confirm screen; fallback
                       # drawing is not an unmistakable pre-LCI)
                       'unmistakable pre-LCI',
                       'swept pre-LCI headlight',
                       'replaced folders back, confirm-first',
                       'restore is confirm-first via 19',
                       'Confirm-first: this screen changes nothing',
                       'explicit confirm naming what returns',
                       # Phase 19 Fix2 (C19-01/03): stale living-doc
                       # hero provenance / palette / font / re-render
                       # / tap-demo / unqualified-tap claims. Specific
                       # phrases only, so dated phase history that
                       # does not repeat the claim stays clean.
                       'original stylized drawing', '#FF5468',
                       'Minimum on-screen text 12',
                       'render2.py final',
                       'tap demo tile 444\u00d7180 focused',
                       'Tap demo disabled, default',
                       'tap or turn the dial',
                       'Tap an entry to open it')


# C13-01: superseded bundle versions are banned GENERICALLY against
# the runtime bundle truth, not by a hand list (the hand list omitted
# the then-superseded version and two stale state PNGs passed). Any
# bundle-shaped version token (x.y.z-rcN, or 9.y.z family) in current
# declared words / design docs / render+gen sources that is not the
# exact runtime truth fails, including a future bump before relabel.
# OCR-free: declared words + sources are checked as text, and the
# installer bundle rail is pixel-checked against a reference render
# (bundle_rail_issues below), so a PNG that was not re-rendered after
# a relabel fails without OCR. docs/user-guide.md is excluded: it
# legitimately lists superseded versions as refused/superseded.
_VERSION_TOKEN = re.compile(r'\b(?:\d+\.\d+\.\d+-rc\d+|9\.\d+\.\d+)\b')

_PHASE_HISTORY_LINE = re.compile(
    r'Phase 1[0-9]+ (?:INTEGRATION|note|fix|FIX)[^\n]*'
    r'(?:relabel|historical|at the time|then-current)',
    re.I)

def superseded_version_issues(truth, texts):
    """C13-01 ban, with RC16-01 exemption narrowed RD17-02:
    a dated phase-history CLAUSE that says so (relabel/
    historical/at the time) may name the bundle that phase
    actually shipped; rewriting history to current truth
    misleads.  The exemption is clause-scoped (split on
    ';' and '. '), never whole-line: a stale token anywhere
    else on a mega-line still flags, and integration
    relabels must skip phase-history clauses.  Current-
    truth lines and screens still ban every other token."""
    if truth is None:
        return ['bundle version guard: no bundle truth']
    issues = []
    for where, text in texts.items():
        bad = set()
        for ln in (text or '').splitlines():
            for clause in re.split(r';|\.\s+', ln):
                if _PHASE_HISTORY_LINE.search(clause):
                    continue
                bad.update(tok for tok in
                           _VERSION_TOKEN.findall(clause)
                           if tok != truth['version'])
        for tok in sorted(bad):
            issues.append(
                f'{where}: superseded bundle version {tok!r} '
                f"(runtime truth {truth['version']!r}, C13-01)")
    return issues

# Phase 19: unit truth. Temperatures on this design are degC and
# the bank delta is psi (04 cards / BINDING ChannelDef units), but
# rails and the 02/08 centre card drew a bare degree sign and a
# unit-less delta -- ambiguous at a glance (degF? kPa?) and
# inconsistent with the explicit units elsewhere. Ban the bare
# forms in render sources + declared words; a temperature label
# with a bare number in declared words is likewise incomplete.
def _normalize_unit_text(text):
    """RCD19-03: escape/entity spellings of degree/delta
    draw the same glyph as the literal character, so
    normalise them before the bare-form bans -- a render
    source carrying the six-character escape for degree,
    an HTML degree entity, or a chr() call used to pass
    while drawing a bare degree.  Explicit degC / delta
    psi in any spelling stays clean."""
    text = text or ''
    text = re.sub(r'\\u00b0|\\xb0|&deg;|&#0*176;|&#x0*b0;'
                  r'|chr\(\s*176\s*\)', '\u00b0', text,
                  flags=re.I)
    text = re.sub(r'\\u0394|&Delta;|&#0*916;|&#x0*394;'
                  r'|chr\(\s*916\s*\)', '\u0394', text,
                  flags=re.I)
    return text

def unit_truth_issues(source_text=None, words=None,
                      state_words=None):
    words = WORDS if words is None else words
    state_words = STATE_WORDS if state_words is None else state_words
    issues = []
    texts = [('render sources',
              _normalize_unit_text(source_text))]
    texts += [(where, _normalize_unit_text(text))
              for where, text in
              list(words.items()) + list(state_words.items())]
    for where, text in texts:
        for m in re.finditer(r'\u00b0(?!C)', text):
            issues.append(f'{where}: bare degree sign at '
                          f'{text[max(0, m.start()-12):m.start()+8]!r} '
                          f'(temperatures must read degC)')
        for m in re.finditer(
                r'\u0394\s*(?:\d+(?:\.\d+)?|--)(?![\d.])(?!\s*psi)', text):
            issues.append(f'{where}: bank delta without psi: '
                          f'{m.group(0)!r}')
    for where, text in [(where, _normalize_unit_text(text))
                        for where, text in
                        list(words.items())
                        + list(state_words.items())]:
        # RCD19-03 declared variants: Delta/delta with an
        # optional colon, lower-case oil, Oil: 104.
        for m in re.finditer(
                r'\b[Dd]elta\s*:?\s*(?:\d+(?:\.\d+)?|--)'
                r'(?![\d.])(?!\s*psi)', text):
            issues.append(f'{where}: declared delta without psi: '
                          f'{m.group(0)!r}')
        for m in re.finditer(
                r'\b(?:[Oo]il|[Cc]oolant|[Gg]earbox|'
                r'[Ii]ntake air)\s*:?\s*'
                r'\d+(?:\.\d+)?(?![\d.])(?!\s*\u00b0C)', text):
            issues.append(f'{where}: temperature without degC: '
                          f'{m.group(0)!r}')
    return issues

# C13-03: footer input legend must be plain DISPLAY ONLY text in
# both footer implementations (render2 night/day-swap + render7
# states/day), never filled/outline chips that read as dead taps.
# Declared HU words must say so too.
def footer_legend_issues(source_text=None, words=None,
                         state_words=None):
    words = WORDS if words is None else words
    state_words = STATE_WORDS if state_words is None else state_words
    issues = []
    for screen, text in words.items():
        if 'display only' not in text.lower() or \
                'footer legend' not in text.lower():
            issues.append(f'{screen}: footer legend not declared '
                          'DISPLAY ONLY (C13-03)')
        # Phase 18: legend demotes Tap to Tap? last, controller
        # first -- touch beyond x316..1124 UNVERIFIED.
        if 'touch unverified' not in text.lower() or \
                'controller first' not in text.lower():
            issues.append(f'{screen}: footer touch qualifier not '
                          'declared (Phase 18 Tap?)')
        # Fix2 C18-01/02: no Swipe claim (02/08 paging has no
        # Prev/Next tap targets; Rotate pages) and no Press-
        # explains claim (explain-only actions are not focusable,
        # so Press cannot reach them; reason is on the button).
        if 'swipe' in text.lower():
            issues.append(f'{screen}: Swipe claimed in declared '
                          'words but no Prev/Next tap targets '
                          'exist (C18-02)')
        if 'press explains' in text.lower():
            issues.append(f'{screen}: Press-explains claimed but '
                          'explain-only actions are not focusable '
                          '(C18-01)')
    for screen, text in state_words.items():
        if screen[7:9] in ('14', '15', '16', '17', '18', '19', '20'):
            continue  # installer desktop: no HU footer legend
        if 'display only' not in text.lower() or \
                'footer legend' not in text.lower():
            issues.append(f'{screen}: footer legend not declared '
                          'DISPLAY ONLY (C13-03)')
        if 'touch unverified' not in text.lower() or \
                'controller first' not in text.lower():
            issues.append(f'{screen}: footer touch qualifier not '
                          'declared (Phase 18 Tap?)')
        if 'swipe' in text.lower():
            issues.append(f'{screen}: Swipe claimed in declared '
                          'words but no Prev/Next tap targets '
                          'exist (C18-02)')
        if 'press explains' in text.lower():
            issues.append(f'{screen}: Press-explains claimed but '
                          'explain-only actions are not focusable '
                          '(C18-01)')
    if source_text is not None:
        # Fix2 C18-01/02 source half: footer hint tuples must not
        # advertise Swipe (no Prev/Next tap targets) or Press-
        # explains (explain-only actions not focusable).
        if re.search(r"\(\s*['\"]Swipe['\"]\s*,", source_text):
            issues.append('render sources: Swipe footer hint '
                          'advertised but no Prev/Next tap targets '
                          'exist (C18-02)')
        if re.search(r"\(\s*['\"]Press['\"]\s*,\s*"
                     r"['\"]explains['\"]", source_text):
            issues.append('render sources: Press-explains footer '
                          'hint but explain-only actions are not '
                          'focusable (C18-01)')
        bodies = []
        for m in re.finditer(r'(?m)^def footer\(', source_text):
            end = source_text.find('\ndef ', m.start() + 1)
            bodies.append(source_text[m.start():end if end >= 0
                                      else len(source_text)])
        if len(bodies) < 2:
            issues.append(f'render sources: {len(bodies)} footer '
                          'definitions, want 2 (render2 + render7, '
                          'C13-03)')
        for i, body in enumerate(bodies):
            if 'DISPLAY ONLY' not in body:
                issues.append(f'footer definition {i + 1}: missing '
                              'DISPLAY ONLY legend label (C13-03)')
            # Phase 18: both footer bodies must qualify + demote
            # touch keys (Tap? last, controller first); an
            # unqualified Tap presented equal to Rotate/Press, or a
            # qualifier in only one implementation, fails.
            if "touch_keys = ('Tap', 'Swipe')" not in body or \
                    "k + '?'" not in body or \
                    'not in touch_keys' not in body or \
                    'UNVERIFIED' not in body:
                issues.append(f'footer definition {i + 1}: touch '
                              'keys not qualified/demoted '
                              '(Phase 18 Tap?)')
            if 'rr(' in body or 'PANEL2' in body or 'panel2' in body:
                issues.append(f'footer definition {i + 1}: chip '
                              'styling (rr/fill) in footer legend; '
                              'legend must be plain text, not '
                              'button-styled dead taps (C13-03)')
    return issues

# C13-02 (source half): Restore backup is destructive and must
# never be drawn as the blue-filled primary in any render source.
# Pixel half: STATE_FILL_TARGETS sampled in main().
def restore_fill_source_issues(source_text):
    issues = []
    for m in re.finditer(r'Restore backup', source_text):
        before = source_text[max(0, m.start() - 40):m.start()]
        # this i_btn call only: stop at the next i_btn (a following
        # Done/Close primary must not incriminate a dark Restore)
        window = source_text[m.start():m.start() + 180]
        nxt = window.find('i_btn(', 1)
        if nxt >= 0:
            window = window[:nxt]
        if 'i_btn' in before and ("'primary'" in window or
                                  '"primary"' in window):
            issues.append('render sources: Restore backup drawn '
                          'blue-filled primary; destructive restore '
                          'is never filled (C13-02)')
    return issues

def bundle_issues(truth, words=None, installer_words=None,
                  gallery_text=None, guide_text=None, source_text=None,
                  doc_texts=None, state_words=None):
    """Cross-check screens/gallery/guide against the dist bundle
    manifests read at runtime (bundle_truth.load_bundle_truth).
    Phase 12 fix2: installer rails + 13 carry the exact version;
    gallery/current design docs carry exact version + byte counts.
    A bundle bump fails here until relabelled everywhere design
    states it. Guide (outside design scope) likewise exact.
    """
    if truth is None:
        return ['bundle: no slim+full pair found in dist']
    words = WORDS if words is None else words
    installer_words = (INSTALLER_WORDS if installer_words is None
                       else installer_words)
    state_words = STATE_WORDS if state_words is None else state_words
    issues = []
    fam = truth['family']
    def need(where, text, reqs):
        for req in reqs:
            if req.lower() not in text.lower():
                issues.append(f'{where}: bundle-truth missing {req!r} '
                              f"(manifest {truth['version']})")
    # every installer screen rail: exact version + slim/full sizes
    for screen, text in installer_words.items():
        need(screen, text, (f"Bundle {truth['version']}", 
                            f"slim {truth['slim_mb'].split()[0]}",
                            f"full {truth['full_mb']}"))
    need('13-updates', words.get('13-updates', ''), (truth['version'],))
    # Phase 14: onboarding bookends state the bundle they follow
    # (guide itself is concept/not in bundle); day variants too.
    for _ob in ('21-onboard-welcome', '25-onboard-done'):
        need(_ob, words.get(_ob, ''), (f"bundle {truth['version']}",))
        need(f'states/{_ob}-day',
             state_words.get(f'states/{_ob}-day', ''),
             (f"bundle {truth['version']}",))
    need('14-installer-inventory',
         installer_words.get('14-installer-inventory', ''),
         (truth['slim_mb'], truth['full_mb'], truth['default_mb']))
    dry = installer_words.get('15-installer-dryrun', '')
    need('15-installer-dryrun', dry, (truth['default_mb'],
                                      f"{truth['default_files']} files"))
    # Phase 11: slim/full entry counts on every installer rail
    for screen, text in installer_words.items():
        need(screen, text, (f"{truth['slim_entries']} entries",
                            f"{truth['full_entries']} entries"))
    for conn, menu, folder, size in truth['default_apps']:
        need('15-installer-dryrun', dry,
             (f'{conn} {menu}', folder, size))
    if truth['airplay_mb']:
        need('15-installer-dryrun', dry,
             (f"271 AirPlay {truth['airplay_mb']}",))
    for size in truth['tune_mbs']:
        need('15-installer-dryrun', dry, (size.split()[0],))
    if truth['launcher_mb']:
        need('15-installer-dryrun', dry,
             (f"274 M Apps {truth['launcher_mb']}",))
    for conn, size in truth['extras'].items():
        need('15-installer-dryrun', dry, (f'{conn}', size.split()[0]))
    # personal-only set must be named as such wherever it appears
    for conn in truth['personal_only']:
        if f'{conn}' not in dry or 'personal-only' not in dry:
            issues.append(f'15-installer-dryrun: personal-only {conn} '
                          'not labelled')
    if set(truth['personal_only']) != {105, 271, 272}:
        issues.append(f"bundle personal-only set {truth['personal_only']} "
                      'changed; relabel screens/guide')
    # gateway-auto exceptions named on backup/progress/verify
    for screen in ('16-installer-backup', '17-installer-progress',
                   '18-installer-verify'):
        need(screen, installer_words.get(screen, ''),
             tuple(truth['gateway_auto']))
    # exact-36 seed + strobe menu/gates as shipped
    if truth['seed_shipped']:
        for screen in ('03-fullscan', '21-onboard-welcome',
                       '23-onboard-scan'):
            need(screen, words.get(screen, ''), ('exact-36 seed shipped',))
        need('15-installer-dryrun', dry, ('exact-36 seed shipped',))
    else:
        issues.append('bundle: exact-36 seed not shipped; screens '
                      'claiming it must be relabelled')
    if truth['strobe_menu']:
        for screen in ('11-strobe', '21-onboard-welcome',
                       '25-onboard-done'):
            need(screen, words.get(screen, ''), (truth['strobe_menu'],))
        need('15-installer-dryrun', dry, (truth['strobe_menu'],))
    if not truth['strobe_gates_off']:
        issues.append('bundle: strobe gates no longer OFF; relabel '
                      'gates-OFF warnings')
    if not truth['updates_absent']:
        issues.append('bundle: 273 no longer absent; relabel Updates')
    # C13-01: installer state/day renders draw the same bundle rail;
    # their declared words must carry it (14-nocar/17-error omitted
    # it and stale PNGs passed).
    for screen, text in state_words.items():
        if screen[7:9] in ('14', '15', '16', '17', '18', '19', '20'):
            need(screen, text, (f"Bundle {truth['version']}",
                                f"slim {truth['slim_mb'].split()[0]}",
                                f"full {truth['full_mb']}",
                                f"{truth['slim_entries']} entries",
                                f"{truth['full_entries']} entries"))
    _version_texts = dict(words)
    _version_texts.update(installer_words)
    _version_texts.update(state_words)
    if gallery_text is not None:
        _version_texts['GALLERY.md'] = gallery_text
    if source_text is not None:
        _version_texts['render sources'] = source_text
    _version_texts.update(doc_texts or {})
    issues += superseded_version_issues(truth, _version_texts)
    if gallery_text is not None:
        need('GALLERY.md', gallery_text,
             (truth['version'], f"{truth['slim_bytes']:,}",
              f"{truth['full_bytes']:,}",
              truth['slim_mb'], truth['full_mb'],
              truth['default_mb'], truth['strobe_menu'] or '',
              f"{truth['slim_entries']} entries",
              f"{truth['full_entries']} entries",
              f"{truth['default_files']} files"))
    if guide_text is not None:
        need('docs/user-guide.md', guide_text,
             (truth['version'], truth['slim_zip'], truth['full_zip'],
              f"{truth['slim_bytes']:,}", f"{truth['full_bytes']:,}",
              truth['default_mb'], truth['strobe_menu'] or '',
              'exact-36', 'personal-only', '.zip.sha256',
              '--allow-personal-only') + tuple(truth['gateway_auto']))
        for stale in ('still labelled', '67.5 MB', '19.4 MB',
                      'seed next bundle'):
            if stale in guide_text:
                issues.append(f'docs/user-guide.md: stale {stale!r}')
    if source_text is not None:
        for stale in ('19.4 MB', '67.5 MB',
                      'next bundle', 'learned-skip'):
            if stale in source_text:
                issues.append(f'render sources: stale {stale!r}')
        need('render sources', source_text, (truth['version'],))
    for doc_name, doc_text in (doc_texts or {}).items():
        need(doc_name, doc_text,
             (truth['version'], f"{truth['slim_bytes']:,}",
              f"{truth['full_bytes']:,}",
              f"{truth['slim_entries']} entries",
              f"{truth['full_entries']} entries"))
    return issues


# ---- Phase 12 fix2 guards (C12-02/04/05/06 + NBT-AAD foreign) ----
def proven_wording_issues(texts):
    """Design zone x180..1140 is inferred, not proven; proven key
    row is x316..1124 (C12-02). Any 'proven x180/zone' claim fails;
    current docs must state both ranges + the 49/92 census."""
    issues = []
    for where, text in texts.items():
        for bad in ('proven x180', 'proven zone', 'proven touch zone',
                    'inside proven', 'targets in proven'):
            if bad in text.lower():
                issues.append(f'{where}: proven-zone overclaim {bad!r} '
                              '(design zone x180..1140; proven key '
                              'row x316..1124)')
    return issues

AA_FORBIDDEN = ('Android Auto Connected', 'Runs alongside',
                'runs alongside', 'verify Android Auto',
                'Android Auto Untouched', 'Android Auto + foreign',
                'Android Auto + other', 'update Android Auto',
                'install Android Auto', 'remove Android Auto',
                'renumber Android Auto', 'Android Auto sender')
AA_REQUIRED = ('NBT-AAD foreign', 'NBTApps', 'detection-only',
               'never installed/updated/removed/renumbered',
               'no second AA path', 'no HUD/cluster sender')

def aa_issues(texts, required_in=()):
    """NBT-AAD/Android Auto is foreign via NBTApps: detection-only,
    status-only, never installed/updated/removed/renumbered by
    MDeck, no second AA path, no MDeck HUD/cluster sender."""
    issues = []
    for where, text in texts.items():
        for bad in AA_FORBIDDEN:
            if bad in text:
                issues.append(f'{where}: AA-managed implication {bad!r} '
                              '(foreign NBT-AAD via NBTApps, '
                              'detection-only)')
    for where in required_in:
        text = texts.get(where, '')
        for req in AA_REQUIRED:
            if req not in text:
                issues.append(f'{where}: missing AA-foreign {req!r}')
    return issues

# Semantic green in mocks must not assert live/verified state at
# headline/rail/button level (C12-04). Clear/matched cells inside a
# headline-labelled example result keep green; these pairings don't.
MOCK_GREEN_BANNED = (
    "('Gateway','Free',OK)", "('Gateway', 'Free', OK)",
    "('Android Auto','Connected',OK)", "'Connected',OK",
    "('Preview','Instant',OK)", "('Oil','104°',OK)",
    "MO(17), OK", "'Matched')", "'Kept')", "'done', OK",
    "('Gear','P',OK)", "('Speed','0 km/h',OK)",
    "'Live', XB(30)", 'Your current apps still work',
)

def mock_green_issues(source_text):
    return [f'mock-green live claim {bad!r} (example state must be '
            'amber/labelled, C12-04)'
            for bad in MOCK_GREEN_BANNED if bad in source_text]

# Installer concept buttons with no shipped equivalent must name the
# CLI/manual equivalent in their sublabel (C12-06).
CONCEPT_BUTTONS = {
    'Print plan': 'CLI prints diff',
    'Change folder': 'PC folder you pick manually',
    'Start SSH copy': 'manual SSH, no start button',
    'Stop between folders': 'manual SSH: stop copy yourself',
    'Copy summary': 'no GUI',
    'Copy details': 'no GUI',
    'Restore backup': 'manual SSH',
}

def concept_button_issues(source_text):
    issues = []
    for label, equiv in CONCEPT_BUTTONS.items():
        # every drawn occurrence of the label must carry sub= with
        # the equivalent on the same call (next 160 chars)
        for m in re.finditer(re.escape(label), source_text):
            window = source_text[m.start():m.start() + 220]
            if 'i_btn' in source_text[max(0, m.start() - 40):m.start()] \
                    and equiv not in window:
                issues.append(f'concept button {label!r} without '
                              f'CLI/manual equivalent {equiv!r} (C12-06)')
    return issues

def decision_font_issues(source_text):
    """Decision-point text >=15px (C12-05): footers, rails, button
    subs, status-only lines, cell sublabels, installer optional/
    risk + bundle rail. Global floor is 14 (font_floor_issues).
    RC15-01: every font helper (XB/B/SB/MD/MO) at 10-14px flags,
    not SB only -- a helper swap must not drop decision text
    below 15px silently."""
    # RC16-02: whitespace/newline between the string, comma
    # and helper must not bypass; a bare variable font after
    # a decision string is unverifiable and flags too.
    _f = r"(?:XB|B|SB|MD|MO)\s*\(\s*1[0-4]\s*\)"
    _s = r"['\"]\s*,\s*"
    issues = []
    for pat, what in (
            (r"DISPLAY ONLY" + _s + _f, 'DISPLAY ONLY rail'),
            (r"not tappable" + _s + _f, 'not-tappable rail'),
            (r"STATUS ONLY[^'\"]*" + _s + _f, 'status-only line'),
            (r"sub\s*,\s*" + _f + r"\s*,\s*(MUT|WARN)",
             'button sublabel'),
            (r"right\s*,\s*" + _f, 'footer truth line'),
            (r"Bundle 9\.[^'\"]*" + _s + _f,
             'installer bundle rail'),
            (r"no Enavevo route\. Stop if not\." + _s + _f,
             'SSH precondition line')):
        if re.search(pat, source_text):
            issues.append(f'decision-point font <15px: {what} (C12-05)')
    for pat, what in (
            (r"no Enavevo route\. Stop if not\." + _s +
             r"(?!(?:XB|B|SB|MD|MO)\s*\()[A-Za-z_]\w*\s*[,)]",
             'SSH precondition line'),
            (r"DISPLAY ONLY" + _s +
             r"(?!(?:XB|B|SB|MD|MO)\s*\()[A-Za-z_]\w*\s*[,)]",
             'DISPLAY ONLY rail')):
        if re.search(pat, source_text):
            issues.append(
                f'decision-point font unverifiable (variable): '
                f'{what} (C12-05/RC16-02)')
    # RD17-04 AST pass: formatting must not bypass -- a
    # parenthesised font (AST strips parens), keyword font=,
    # concatenated font expression (SB(1)+SB(4)), variable
    # font, or a split-string decision line (implicit or
    # explicit concatenation, folded here) beside a decision
    # marker all judge the same as the plain form.  Fragments
    # that do not parse keep the regex verdict above only.
    issues += _decision_font_ast_issues(source_text)
    return issues


_DECISION_MARKERS = ('DISPLAY ONLY', 'not tappable',
                     'STATUS ONLY', 'no Enavevo route',
                     'Bundle 9.')
_FONT_HELPERS = ('XB', 'B', 'SB', 'MD', 'MO')


def _fold_str(node):
    if isinstance(node, ast.Constant) \
            and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.BinOp) \
            and isinstance(node.op, ast.Add):
        left, right = _fold_str(node.left), _fold_str(node.right)
        if left is not None and right is not None:
            return left + right
    return None


def _font_expr_verdict(node):
    """'small' | 'unverifiable' | None (provably >=15)."""
    if isinstance(node, ast.Call) \
            and isinstance(node.func, ast.Name) \
            and node.func.id in _FONT_HELPERS:
        if len(node.args) == 1 and not node.keywords \
                and isinstance(node.args[0], ast.Constant) \
                and isinstance(node.args[0].value, int) \
                and not isinstance(node.args[0].value, bool):
            return 'small' if node.args[0].value < 15 else None
        return 'unverifiable'
    if isinstance(node, ast.BinOp):
        # Concatenated/arithmetic font: never a provable size.
        if any(isinstance(n, ast.Call)
               and isinstance(n.func, ast.Name)
               and n.func.id in _FONT_HELPERS
               for n in ast.walk(node)):
            return 'unverifiable'
    return None


def _decision_font_ast_issues(source_text):
    try:
        tree = ast.parse(source_text or '')
    except SyntaxError:
        return []
    issues = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        marker = None
        marker_at = None
        for i, arg in enumerate(node.args):
            text = _fold_str(arg)
            if text:
                marker = next((m for m in _DECISION_MARKERS
                               if m in text), None)
                if marker:
                    marker_at = i
                    break
        if not marker:
            continue
        # Font follows the text in render txt() calls; only
        # arguments after the decision string (plus font=
        # keywords) can be its font -- coordinates before it
        # (x/H) and spacing=/anchor= are not fonts.
        candidates = list(node.args[marker_at + 1:]) + \
            [kw.value for kw in node.keywords
             if kw.arg in ('font', 'font_size', 'size')]
        for cand in candidates:
            verdict = _font_expr_verdict(cand)
            if verdict == 'small':
                issues.append(
                    f'decision-point font <15px: {marker} '
                    f'(C12-05/RD17-04 AST)')
            elif verdict == 'unverifiable':
                issues.append(
                    f'decision-point font unverifiable: '
                    f'{marker} (C12-05/RD17-04 AST)')
            elif isinstance(cand, (ast.Name, ast.Attribute)) \
                    and _fold_str(cand) is None:
                # Bare variable/attribute where a font belongs
                # beside decision text: unverifiable.  Colour
                # names (WARN/MUT/TXT) are the known non-font
                # neighbours in render sources.
                name = getattr(cand, 'id', None) or \
                    getattr(cand, 'attr', '')
                if name.isupper() and len(name) <= 5:
                    continue
                if name in ('d', 'p'):
                    continue
                issues.append(
                    f'decision-point font unverifiable '
                    f'(variable): {marker} (C12-05/RD17-04 AST)')
    # Dedupe, keep order (regex pass may already name it).
    return list(dict.fromkeys(issues))


# R-C12-1: sourced hero set depicts a 2021 LCI car; the maintainer's is a
# 2019 pre-LCI. Every screen drawing the art (01/11/21/25 + day/
# ready variants, hero-car via render source) must label that on
# screen, adjacent to the art -- docs-only honesty is the defect.
HERO_LCI_SCREENS = ('01-launcher', '11-strobe',
                    '21-onboard-welcome', '25-onboard-done')
HERO_LCI_STATES = ('states/01-launcher-day', 'states/11-strobe-ready',
                   # C15-03: day palette swaps draw the caption too
                   'states/11-strobe-day',
                   'states/21-onboard-welcome-day',
                   'states/25-onboard-done-day')
HERO_LCI_BANNED = ('YOUR CAR \u00b7 ILLUSTRATION',
                   'Your car pre-LCI \u00b7 lineart',
                   'Your car illustration')

def _func_node(source_text, name):
    """AST node of a top-level def (RC15-02 location pins: a
    needle counts only as a real call inside the function that
    draws the screen -- a comment or unused string assignment
    anywhere, including inside that function, does not)."""
    try:
        tree = ast.parse(source_text or '')
    except SyntaxError:
        return None
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == name:
            return node
    return None

def _live_nodes(node):
    """AST walk skipping constant-false branches (RC16-02:
    `if False: txt(SSH_LINE)` draws nothing and must not
    satisfy a location pin).  Constant-true keeps body,
    drops else."""
    stack = [node]
    while stack:
        n = stack.pop()
        yield n
        if isinstance(n, (ast.If, ast.While)) and \
                isinstance(n.test, ast.Constant):
            stack.extend(n.body if n.test.value else n.orelse)
            continue
        stack.extend(ast.iter_child_nodes(n))

def _call_drawn(source_text, func, needle):
    """needle 'hero_art.caption' = that attribute called inside
    func(); 'strobe_art(' = that plain name called inside func()."""
    node = _func_node(source_text, func)
    if node is None:
        return False
    for sub in _live_nodes(node):
        if not isinstance(sub, ast.Call):
            continue
        f = sub.func
        if needle.endswith('('):
            if isinstance(f, ast.Name) and f.id == needle[:-1]:
                return True
        elif isinstance(f, ast.Attribute) \
                and isinstance(f.value, ast.Name) \
                and f'{f.value.id}.{f.attr}' == needle:
            return True
    return False

def _ssh_line_drawn(source_text, func):
    """SSH_LINE as a string argument of a call inside func()
    (the txt(...) draw), not a comment/assignment copy."""
    node = _func_node(source_text, func)
    if node is None:
        return False
    for sub in _live_nodes(node):
        if isinstance(sub, ast.Call):
            for arg in list(sub.args) + [k.value for k in sub.keywords]:
                if isinstance(arg, ast.Constant) \
                        and arg.value == SSH_LINE:
                    return True
    return False

def hero_lci_issues(words=None, state_words=None, source_text=None,
                    source_texts=None):
    words = WORDS if words is None else words
    state_words = STATE_WORDS if state_words is None else state_words
    issues = []
    for screen in HERO_LCI_SCREENS:
        text = words.get(screen, '')
        # C19-02: likeness clause must be declared (and drawn --
        # footer_caption/caption) on every hero screen, incl.
        # onboarding bookends 21/25, not only 01/11.
        for req in ('2021 LCI lineart', 'your car', 'pre-LCI',
                    'likeness unverified'):
            if req not in text:
                issues.append(f'{screen}: hero caption missing {req!r} '
                              '(art is 2021 LCI, the maintainer car pre-LCI, '
                              'R-C12-1)')
    for screen in HERO_LCI_STATES:
        text = state_words.get(screen, '')
        for req in ('2021 LCI lineart', 'pre-LCI',
                    'likeness unverified'):
            if req not in text:
                issues.append(f'{screen}: hero caption missing '
                              f'{req!r} (R-C12-1/C15-03)')
    for where, text in (('words', ' '.join(words.values())),
                        ('state words', ' '.join(state_words.values())),
                        ('render sources', source_text or '')):
        for bad in HERO_LCI_BANNED:
            if bad in text:
                issues.append(f'{where}: hero implied to be the maintainer '
                              f'pre-LCI car {bad!r} (R-C12-1)')
    if source_text is not None:
        for req in ('2021 LCI lineart', 'your car is pre-LCI',
                    'hero_art.caption', 'hero_art.eyebrow',
                    'hero_art.art_short', 'hero_art.footer_caption'):
            if req not in source_text:
                issues.append(f'render sources: hero LCI caption '
                              f'missing {req!r} (R-C12-1)')
        # 01 night+day, 11, 21, 25, hero-car each draw a caption
        uses = sum(source_text.count(k) for k in
                   ('hero_art.caption', 'hero_art.eyebrow',
                    'hero_art.art_short', 'hero_art.footer_caption'))
        if uses < 8:
            issues.append(f'render sources: only {uses} hero caption '
                          'uses, want >=8 (01 night+day/11/21/25 caption '
                          'helpers; hero-car literal, R-C12-1)')
    if source_texts is not None:
        # RC15-02: pin the day/ready captions to the functions
        # that draw them + the render_day inheritance mapping,
        # so dropping a caption while declared words remain (or
        # duplicating a helper elsewhere) flags.
        pins = (
            ('render7.py', 'launcher_day',
             ('hero_art.eyebrow', 'hero_art.caption'),
             'states/01-launcher-day'),
            ('render_states11.py', 'strobe_ready',
             ('strobe_art(',), 'states/11-strobe-ready'),
            ('render3.py', 'strobe_art',
             ('hero_art.caption',), 'states/11-strobe-day'),
            ('render3.py', 'strobe',
             ('strobe_art(',), 'states/11-strobe-day'),
            ('render6.py', 'ob_welcome',
             ('hero_art.art_short', 'hero_art.footer_caption'),
             'states/21-onboard-welcome-day'),
            ('render6.py', 'ob_done',
             ('hero_art.art_short', 'hero_art.footer_caption'),
             'states/25-onboard-done-day'),
        )
        for fname, func, needles, screen in pins:
            for needle in needles:
                if not _call_drawn(source_texts.get(fname, ''),
                                   func, needle):
                    issues.append(
                        f'{screen}: {fname} {func}() missing '
                        f'{needle!r} (hero day caption location '
                        'pin, RC15-02)')
        day = source_texts.get('render_day.py', '')
        for stem, fn in (('11-strobe', 'render3.strobe'),
                         ('21-onboard-welcome', 'render6.ob_welcome'),
                         ('25-onboard-done', 'render6.ob_done')):
            if f"('{stem}', {fn}" not in day:
                issues.append(
                    f'render_day.py: {stem}-day no longer '
                    f'inherits {fn} (hero day caption location '
                    'pin, RC15-02)')
    return issues


# R-C12-2: renders embedding the reference-only PNGWing lineart
# must be gitignored mechanically, not by export procedure alone.
DERIVATIVE_GITIGNORE = (
    'hero-src/', 'hero-art/',
    '/01-launcher.png', '/11-strobe.png',
    '/21-onboard-welcome.png', '/25-onboard-done.png',
    '/hero-car.png', '/gallery-contact-sheet.png',
    '/states/01-launcher-day.png', '/states/11-strobe-day.png',
    '/states/11-strobe-ready.png',
    '/states/21-onboard-welcome-day.png',
    '/states/25-onboard-done-day.png',
    '/states/day-contact-sheet.png',
    'rounds/**/01-launcher*.png', 'rounds/**/11-strobe*.png',
    'rounds/**/21-onboard-welcome*.png',
    'rounds/**/25-onboard-done*.png', 'rounds/**/hero-car*.png',
    'rounds/**/gallery-contact-sheet.png',
    'rounds/**/day-contact-sheet.png',
    # Phase 20: before-copies of the personal hero variants under
    # rounds/ were NOT covered (only screen names were), so a
    # before-copy would have leaked a derivative render.
    'rounds/**/mtools-picture-hero.png',
    'rounds/**/MStrobe-59000-hero.png',
    'emulator-phase9/**/01-launcher*.png',
    'emulator-phase9/**/11-strobe*.png',
    'emulator-phase9/**/21-onboard-welcome*.png',
    'emulator-phase9/**/25-onboard-done*.png',
    'emulator-phase9/**/13-launcher.png',
    'emulator-phase9/**/06-welcome.png',
    'emulator-phase9/**/12-done.png',
    'emulator-phase9/contact-*.png',
    'hero-judgement/contact-*.png',
)

def derivative_issues(gitignore_text):
    """design/.gitignore must carry every derivative-render pattern
    and no negation (!) that un-ignores one (R-C12-2)."""
    if gitignore_text is None:
        return ['design/.gitignore: missing (derivative renders '
                'embedding reference-only hero art, R-C12-2)']
    lines = [ln.strip() for ln in gitignore_text.splitlines()
             if ln.strip() and not ln.strip().startswith('#')]
    issues = [f'design/.gitignore: missing derivative pattern {pat!r} '
              '(render embeds reference-only hero art, R-C12-2)'
              for pat in DERIVATIVE_GITIGNORE if pat not in lines]
    for ln in lines:
        if ln.startswith('!') and any(
                stem in ln for stem in
                ('01-launcher', '11-strobe', '21-onboard',
                 '25-onboard', 'hero-car', 'contact-sheet',
                 'hero-src', 'hero-art', 'picture-hero',
                 '59000-hero')):
            issues.append(f'design/.gitignore: negation {ln!r} '
                          'un-ignores a derivative render (R-C12-2)')
    return issues


# Phase 13: touch-zone UNVERIFIED mitigation. Hit slop enlarges the
# effective tap rect by <=5px/side (layout.hit_targets); the checker
# proves hit rects contain the visible rect, stay in the design zone
# + content band, never overlap each other, and cover exactly the
# controller element set (focusable + disabled-with-reason), so
# there is no touch-only and no controller-only element and the
# iDrive controller is a complete fallback if touch beyond the
# proven key row does not work on W20204I. None of this is touch
# proof: capture protocol in phase13-ui.md decides on first install.
def hit_issues(targets, hits=None):
    hits = hit_targets(targets) if hits is None else hits
    issues = []
    if [n for n, _r, _k in hits] != [n for n, _r, _k in targets]:
        issues.append('hit rects != touch targets (names/order)')
        return issues
    for (n, r, _k), (_hn, hr, _hk) in zip(targets, hits):
        if not (hr[0] <= r[0] and hr[1] <= r[1]
                and hr[2] >= r[2] and hr[3] >= r[3]):
            issues.append(f'{n}: hit rect {hr} does not contain {r}')
        if (r[0] - hr[0] > HIT_SLOP or r[1] - hr[1] > HIT_SLOP
                or hr[2] - r[2] > HIT_SLOP or hr[3] - r[3] > HIT_SLOP):
            issues.append(f'{n}: hit slop >{HIT_SLOP}px {r} -> {hr}')
        if hr[0] < DESIGN_X0 or hr[2] > DESIGN_X1 \
                or hr[1] < HIT_Y0 or hr[3] > HIT_Y1:
            issues.append(f'{n}: hit rect {hr} outside design zone '
                          f'x{DESIGN_X0}..{DESIGN_X1} y{HIT_Y0}..{HIT_Y1}')
    overlaps, _gaps = pair_issues(hits)
    issues += [f'hit rects overlap: {o}' for o in overlaps]
    return issues

def parity_issues(screen, targets, spec, hits=None):
    """Touch/controller parity: one element set, both input paths.
    Every touch target is focusable or disabled-with-reason; every
    focusable element is a touch target with a hit rect; default is
    reachable both ways; BACK is declared (controller escape)."""
    issues = []
    touch = {n for n, _r, _k in targets}
    ctrl = set(spec['order']) | set(spec['disabled'])
    if touch - ctrl:
        issues.append(f'{screen}: touch-only {sorted(touch - ctrl)} '
                      '(no controller path)')
    if ctrl - touch:
        issues.append(f'{screen}: controller-only '
                      f'{sorted(ctrl - touch)} (no touch target)')
    hits = hit_targets(targets) if hits is None else hits
    if {n for n, _r, _k in hits} != touch:
        issues.append(f'{screen}: hit rects != touch targets')
    if spec['default'] not in touch or spec['default'] not in ctrl:
        issues.append(f"{screen}: default {spec['default']!r} not "
                      'reachable by both tap and controller')
    if not spec['back']:
        issues.append(f'{screen}: no BACK (controller trap)')
    for n, reason in spec['disabled'].items():
        if not reason:
            issues.append(f'{screen}: disabled {n!r} tap would be '
                          'silent (no reason)')
    return issues

# Phase 13 hero guard: reference-only LCI lineart is design-only.
# The dist bundles are read (never written) by bundle_truth; any
# hero/lineart entry name in slim or full fails the checker.
HERO_BUNDLE_BANNED = ('hero-src', 'hero-art', 'pngwing', 'lineart',
                      'mtools-picture-hero', 'mstrobe-59000-hero')

def hero_bundle_issues(truth):
    if truth is None:
        return ['hero bundle check: no bundle truth']
    return [f'hero artwork in bundle entry {name!r} '
            '(reference-only LCI lineart is design-only, '
            'never in bundles/public export)'
            for name in truth.get('hero_entries', [])]

# Phase 20: personal hero variants (mtools-picture-hero /
# MStrobe-59000-hero) were the only hero derivatives with no
# in-image LCI label and no in-tree generator. Pin the generator:
# hero_art.variants() must exist, write both files, burn the full
# caption in, and refuse when the lineart is absent (a fallback
# car under an LCI caption would be a false label). Phase 20
# Fix2 (C20-02): the caption pin is an AST check of the
# VARIANT_CAPTION assignment value + its draw sites, not a text
# search -- the explanatory comment contains the full caption,
# so a gutted assignment used to pass. C20-03: variants() must
# gate on _all_art(('side', 'top')) before writing either file
# (no half-regeneration).
HERO_VARIANT_CAPTION = ('2021 LCI lineart \u00b7 your car pre-LCI '
                        '\u00b7 likeness unverified')

def hero_variant_issues(hero_art_text):
    if hero_art_text is None:
        return ['hero variants: hero_art.py not scanned '
                '(caption pin, Phase 20)']
    issues = []
    for req in ('def variants():', 'mtools-picture-hero.png',
                'MStrobe-59000-hero.png', 'lineart absent',
                "_all_art(('side', 'top'))"):
        if req not in hero_art_text:
            issues.append(f'hero variants: hero_art.py missing '
                          f'{req!r} (captioned personal variants, '
                          'Phase 20)')
    # C20-02: AST-check the assignment value (comments cannot
    # satisfy it) and count real draw sites (Name loads), not
    # textual mentions. Implicit/explicit string concatenation
    # of literals is constant-folded.
    def _const_str(node):
        if isinstance(node, ast.Constant) and \
                isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.BinOp) and \
                isinstance(node.op, ast.Add):
            left, right = _const_str(node.left), _const_str(node.right)
            if left is not None and right is not None:
                return left + right
        return None
    try:
        tree = ast.parse(hero_art_text)
    except SyntaxError:
        return issues + ['hero variants: hero_art.py unparseable '
                         '(caption pin, C20-02)']
    caption_value = None
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(
                isinstance(tg, ast.Name) and
                tg.id == 'VARIANT_CAPTION' for tg in node.targets):
            caption_value = _const_str(node.value)
    if caption_value != HERO_VARIANT_CAPTION:
        issues.append('hero variants: VARIANT_CAPTION assignment '
                      f'value {caption_value!r} != full caption '
                      '(2021 LCI / pre-LCI / likeness unverified '
                      'must be burned into both variants; a '
                      'comment mention does not count, C20-02)')
    draws = sum(1 for node in ast.walk(tree)
                if isinstance(node, ast.Name) and
                node.id == 'VARIANT_CAPTION' and
                isinstance(node.ctx, ast.Load))
    if draws < 2:
        issues.append('hero variants: VARIANT_CAPTION drawn fewer '
                      'than twice (both variants must carry it, '
                      'Phase 20)')
    return issues

# Phase 20 contrast margin: WCAG body floor is 4.5, but every
# shipped body pair already clears 5.5 (night min dim-on-panel-
# focus, day min fault-on-panel-focus). Pin the margin so a
# palette drift that eats it fails here, not at glare time.
CONTRAST_MARGIN = 5.5

def contrast_margin_issues(pairs, floor=CONTRAST_MARGIN):
    return [f'{label}: {ratio(fg, bg):.2f}:1 below Phase 20 '
            f'margin {floor}:1 (WCAG body floor is 4.5; margin '
            'is the shipped truth, do not drift under it)'
            for label, fg, bg, cls in pairs
            if cls == 'body' and ratio(fg, bg) < floor]

# Phase 20 touch exposure pin: 49/92 HU targets extend outside
# the proven key row x316..1124 (touch beyond it UNVERIFIED).
# This is an EXACT pin, not a ceiling (C20-04): geometry drift
# in either direction -- worsening OR improving the exposure --
# fails loudly and must be re-argued, not slip in under a
# still-passing touch section (which only checks the inferred
# design zone).
TOUCH_EXPOSURE = (49, 92)

def touch_exposure_issues(targets=None):
    targets = TARGETS if targets is None else targets
    all_hu = [t for ts in targets.values() for t in ts]
    outside = sum(1 for _n, r, _k in all_hu
                  if r[0] < KEYROW_X0 or r[2] > KEYROW_X1)
    if (outside, len(all_hu)) != TOUCH_EXPOSURE:
        return [f'touch exposure {outside}/{len(all_hu)} HU '
                f'targets outside proven key row '
                f'x{KEYROW_X0}..{KEYROW_X1}, want '
                f'{TOUCH_EXPOSURE[0]}/{TOUCH_EXPOSURE[1]} '
                '(Phase 20 pin; re-argue before moving)']
    return []

PHASE13_REQUIRED = ('capture protocol', 'controller is the fallback',
                    'hit slop', 'UNVERIFIED', '49/92',
                    'never in bundles', 'never in the public export',
                    '2021 LCI', 'pre-LCI', 'first install',
                    'proven key row x316..1124',
                    'design zone x180..1140')

def phase13_doc_issues(doc_texts):
    if not doc_texts or 'phase13-ui.md' not in doc_texts:
        return []
    text = doc_texts['phase13-ui.md']
    return [f'phase13-ui.md: missing {req!r} (Phase 13 touch/'
            'capture/hero contract)'
            for req in PHASE13_REQUIRED if req not in text]

# Phase 14: current-truth docs outside the Phase 13 scanned set
# (payload-resources README/manifest/generator, HERO-LICENCE,
# NOTICES) stated a superseded bundle + the pre-motif-free picture
# as shipped. They are now scanned: superseded-version ban plus
# required current phrases. Shipped picture is the motif-free
# derivative (hash-pinned in the builder); the design original is
# its input, not the shipped file. Hero stays personal-use only.
PHASE14_REQUIRED = {
    'payload-resources/README.md': ('motif-free', 'f12c3ff2',
        'not the shipped', 'PNGWing', 'personal', 'do not install'),
    'payload-resources/manifest.json': ('motif-free', 'f12c3ff2',
        'not the shipped', 'do not install'),
    'HERO-LICENCE.md': ('2021 LCI', 'pre-LCI', 'personal',
        'public GitHub export', 'slim/full'),
    'NOTICES.md': ('slim/full', 'personal', '2021 LCI'),
    'src/payload_resources.py': ('motif-free', 'not the shipped',
        'do not install'),
}
# C14-01 FIX3: payload-resources must not recreate motif art or
# offer a live route reintroducing it. The generator drawing the
# three-bar mark, or any payload doc/manifest giving a direct
# install route for the design files, fails -- shipped art is
# motif-free and refreshes go through the bundle builder.
PHASE14_PAYLOAD_BANNED = ('Install from USB', 'USB root',
    'replace 59000.png', 'TRI =', 'for c in TRI', 'parallelogram')
def payload_manifest_issues(manifest, blobs):
    issues = []
    for f in (manifest or {}).get('files', []):
        path = f.get('path', '')
        data = (blobs or {}).get(path)
        if data is None:
            issues.append(f'payload-resources/{path}: missing file '
                          '(manifest truth, C14-01)')
            continue
        if len(data) != f.get('bytes'):
            issues.append(f'payload-resources/{path}: {len(data)} B '
                          f"!= manifest {f.get('bytes')} B (C14-01)")
        import hashlib as _hl
        if _hl.sha256(data).hexdigest() != f.get('sha256'):
            issues.append(f'payload-resources/{path}: sha256 != '
                          'manifest (C14-01)')
        if 'do not install' not in f.get('route', ''):
            issues.append(f'payload-resources/{path}: route lacks '
                          'do-not-install design-input truth (C14-01)')
    if not (manifest or {}).get('files'):
        issues.append('payload-resources/manifest.json: no files')
    return issues

def phase14_issues(extra_texts, truth):
    if truth is None:
        return ['phase14 doc check: no bundle truth']
    issues = superseded_version_issues(truth, extra_texts or {})
    for where in ('payload-resources/README.md',
                  'payload-resources/manifest.json',
                  'src/payload_resources.py'):
        text = (extra_texts or {}).get(where, '')
        for bad in PHASE14_PAYLOAD_BANNED:
            if bad in text:
                issues.append(f'{where}: banned motif/live-route '
                              f'{bad!r} (C14-01 FIX3)')
    for where, reqs in PHASE14_REQUIRED.items():
        text = (extra_texts or {}).get(where, '')
        if not text:
            issues.append(f'{where}: missing (Phase 14 scanned doc)')
            continue
        for req in (truth['version'],) + reqs:
            if req not in text:
                issues.append(f'{where}: missing {req!r} '
                              '(Phase 14 bundle/art truth)')
    return issues

# C14-03/04 FIX3: installer rows/rail not-clickable label, Cluster
# map concept-only (no chevron into an unsourced setting), and the
# concept motif (/// header/spine, M Dark split) labelled concept
# only -- shipped art is motif-free. Design itself unchanged.
FIX3_SOURCE = ('Rows + steps: status only — not clickable',
    'STEPS · DISPLAY ONLY',
    'Concept only · source unproven · not AA sender',
    'Motif: concept only · shipped art motif-free',
    'Motif split: concept only')
def fix3_issues(source_text=None, words=None, installer_words=None,
                state_words=None, gallery_text=None, doc_texts=None):
    issues = []
    if source_text is not None:
        for req in FIX3_SOURCE:
            if req not in source_text:
                issues.append(f'render sources: missing {req!r} '
                              '(C14-03/04 FIX3 label)')
    for screen, text in (installer_words or {}).items():
        if 'status only not clickable' not in text:
            issues.append(f'{screen}: installer rows/rail not '
                          'declared status only (C14-03)')
    for screen, text in (state_words or {}).items():
        if screen[7:9] in ('14','15','16','17','18','19','20') and \
                'status only not clickable' not in text:
            issues.append(f'{screen}: installer rows/rail not '
                          'declared status only (C14-03)')
    w05 = (words or {}).get('05-settings', '')
    if w05 and ('Cluster map concept only' not in w05 or
                'Motif concept only shipped art motif-free' not in w05):
        issues.append('05-settings: cluster/motif concept truth '
                      'not declared (C14-04)')
    if gallery_text is not None and \
            'concept motif only' not in gallery_text:
        issues.append('GALLERY.md: concept motif only truth '
                      'missing (C14-04)')
    for dn in ('DESIGN.md', 'BINDING-CONTRACTS.md'):
        if doc_texts and dn in doc_texts and \
                'concept motif only' not in doc_texts[dn]:
            issues.append(f'{dn}: concept motif only truth '
                          'missing (C14-04)')
    return issues

def ssh_unlock_issues(installer_words=None, state_words=None,
                      source_text=None, source_texts=None):
    """C15-01/CD14-01 four-leg guard + C15-02 drift pin.
    (1) declared phrase on 14/16, (2) declared on nocar + 14/16
    day, (3) source literal once per drawn screen (14/16 in
    render6, nocar in render7: >=3 copies, so deleting any one
    screen's line or faking it in declared words flags),
    (4) no banned implication MDeck opens SSH / Enavevo route,
    and no 'Bavarian' declared/source drift (C15-02).
    RC15-02: with per-file source_texts, leg (3) is location-
    pinned to inst_inventory/inst_backup/installer_states
    bodies + the render_day 14/16 inheritance mapping, so
    deleting the nocar copy and duplicating the line elsewhere
    (even a comment) still flags."""
    installer_words = (INSTALLER_WORDS if installer_words is None
                       else installer_words)
    state_words = STATE_WORDS if state_words is None else state_words
    issues = []
    for screen in ('14-installer-inventory', '16-installer-backup'):
        if SSH_DECLARED not in installer_words.get(screen, ''):
            issues.append(f'{screen}: SSH precondition not declared '
                          '(C15-01)')
    for screen in ('states/14-installer-nocar',
                   'states/14-installer-inventory-day',
                   'states/16-installer-backup-day'):
        if SSH_DECLARED not in state_words.get(screen, ''):
            issues.append(f'{screen}: SSH precondition not declared '
                          '(C15-01)')
    if source_text is not None:
        copies = source_text.count(SSH_LINE)
        if copies < 3:
            issues.append(f'render sources: SSH precondition line '
                          f'x{copies}, want >=3 (14/16/nocar, '
                          'C15-01)')
    if source_texts is not None:
        for fname, func, screen in (
                ('render6.py', 'inst_inventory',
                 '14-installer-inventory'),
                ('render6.py', 'inst_backup',
                 '16-installer-backup'),
                ('render7.py', 'installer_states',
                 'states/14-installer-nocar')):
            if not _ssh_line_drawn(source_texts.get(fname, ''),
                                   func):
                issues.append(
                    f'{screen}: SSH precondition line missing '
                    f'from {fname} {func}() (location pin, '
                    'RC15-02)')
        day = source_texts.get('render_day.py', '')
        for stem, fn in (
                ('14-installer-inventory', 'render6.inst_inventory'),
                ('16-installer-backup', 'render6.inst_backup')):
            if f"('{stem}', {fn}" not in day:
                issues.append(
                    f'render_day.py: {stem}-day no longer '
                    f'inherits {fn} (SSH day location pin, '
                    'RC15-02)')
    texts = [('installer words', ' '.join(installer_words.values())),
             ('state words', ' '.join(state_words.values()))]
    if source_text is not None:
        texts.append(('render sources', source_text))
    for where, text in texts:
        low = text.lower()
        for bad in SSH_BANNED:
            if bad in low:
                issues.append(f'{where}: banned SSH implication / '
                              f'drift {bad!r} (C15-01/C15-02)')
    return issues

def installer_day_tag_issues(source_text):
    """RC15-03: installer day tag (render_day._installer_tag)
    must sit in the gap between the content card (ends y656)
    and the focused-button outer ring (buttons y688, ring
    y681): tag top 658..663 at 15px, so 16-day's focused Back
    ring cannot obscure it. Geometry pin, not a pixel proof."""
    m = re.search(r"d\.text\(\(356, (\d+)\), 'Day concept",
                  source_text or '')
    if not m:
        return ['render_day.py: installer day tag draw not found '
                '(RC15-03)']
    y = int(m.group(1))
    if not 658 <= y <= 663:
        return [f'render_day.py: installer day tag y={y} outside '
                '658..663 (content card ends 656, focus ring '
                'starts 681; RC15-03)']
    return []

# Phase 19 Fix2 (C19-01): living docs an implementer reads first
# must carry current layout truth, not Phase-2 geometry/defaults.
# Required strings pin DESIGN defaults/geometry/palette/font/
# tap-demo and SCREEN-SPECS/BINDING hero provenance; stale forms
# are in FORBIDDEN_DOC_TERMS. Only named docs present are checked,
# so partial self-test doc dicts stay meaningful.
DOC_TRUTH_REQUIRED = {
    'DESIGN.md': ('| Gauges |', 'ECU1 (Rescan last)',
                  '232\u00d7132', '496\u00d784', '96\u00d776',
                  '300\u00d788', '124\u00d784', '392\u00d788',
                  '#FF7887', 'Minimum on-screen text 14',
                  'tap demo tile 444\u00d7180, unfocused',
                  'historical Phase-1 only (RCD19-01)'),
    'SCREEN-SPECS.md': ('hero car is sourced PNGWing 2021 LCI',
                        'personal-use only, out of bundles/export'),
    'BINDING-CONTRACTS.md': (
        'hero car is sourced PNGWing 2021 LCI lineart',
        'Tap demo focusable, first in order'),
}
def doc_truth_issues(doc_texts=None):
    issues = []
    for name, reqs in DOC_TRUTH_REQUIRED.items():
        text = (doc_texts or {}).get(name)
        if text is None:
            continue
        for req in reqs:
            if req not in text:
                issues.append(f'{name}: living-doc truth missing '
                              f'{req!r} (C19-01)')
    return issues

# Phase 19 Fix2 (C19-03): tap qualification must reach the
# gallery table and screen 22 headline/body, not only footers.
# Gallery table cells (title/purpose/input/gate) may name the
# Tap demo element, but any other tap claim needs the ? --
# touch beyond x316..1124 is UNVERIFIED, controller proven.
# Phase 20 Fix2 (C20-01): the REVERSED equivalence "Press = tap"
# was banned nowhere -- it sat on screen 22 itself and in
# DESIGN's touch spec, and DESIGN was not scanned at all. Both
# directions (plus tap = focus / tap/Press / never one tap) are
# now banned unqualified in render sources, declared words,
# SCREEN-SPECS, BINDING-CONTRACTS and DESIGN's living sections
# (top/design-system/touch + touch interaction spec + HU
# onboarding; dated phase history stays historical).
TAP_EQUIV_PATTERNS = (
    r'\btap\s*=\s*Press\b',
    r'\bPress\s*=\s*tap(?![?\w])',
    r'\bPress\s+equals\s+tap(?![?\w])',
    r'\btap\s*=\s*focus\b',
    r'\btap/Press\b',
    r'\(tap\s*=',
    r'\bnever one tap(?![?\w])',
    r'\bTap and Press are the same\b',
    r'\btap equivalent\b')
TAP_DOC_PATTERNS = TAP_EQUIV_PATTERNS + (
    r'touch \+ controller, both first-class',
    r'\(tap explains\)',
    r'\btap (?:opens|explains|handler)\b',
    r'\btap-(?:to|direct)\b')

def _design_living_text(text):
    """DESIGN.md living sections only (C20-01): everything up to
    the historical hero section, the touch interaction spec and
    the HU onboarding section. A text without those headings
    (self-test fragment) is treated as living whole."""
    def _slice(start_marker, end_marker):
        a = text.find(start_marker)
        if a < 0:
            return ''
        b = text.find(end_marker, a)
        return text[a:] if b < 0 else text[a:b]
    top_end = text.find('## Hero car')
    parts = [text if top_end < 0 else text[:top_end],
             _slice('### Touch interaction spec',
                    '### New screens'),
             _slice('### HU first-run onboarding',
                    '### Iterations')]
    return '\n'.join(parts)

def tap_qualification_issues(gallery_text=None, source_text=None,
                             words=None, doc_texts=None):
    issues = []
    # RCD19-02: gallery prose is scanned whole, not only
    # table cells (a non-table "Tap tile" line used to
    # pass).  Allowances are the element name (Tap demo /
    # tap-demo), the qualified form (Tap?/tap?), and
    # non-claim nouns (tap targets/claims, tappable).
    for line in (gallery_text or '').splitlines():
        scrubbed = re.sub(
            r'\b[Tt]ap demo\b|\btap-demo\b|\btap targets\b'
            r'|\btap claims\b|\btappable\b', '', line)
        for m in re.finditer(r'\b[Tt]ap(?!\?)(?:s|ped|ping)?\b',
                             scrubbed):
            issues.append(
                f'GALLERY.md: unqualified tap claim {m.group(0)!r} '
                f'in {line.strip()[:60]!r} (touch UNVERIFIED, '
                f'C19-03/RCD19-02)')
    for where, text in (('render sources', source_text or ''),
                        ('declared words',
                         ' '.join((words or {}).values()))):
        for bad in ('Tap, or turn the dial', 'Tap or turn the dial',
                    'Tap an entry to open it'):
            if bad in text:
                issues.append(f'{where}: unqualified screen-22 tap '
                              f'claim {bad!r} (C19-03)')
        # C20-01: equivalence in either direction, drawn or
        # declared (screen 22 body / layout WORDS mirror).
        for pat in TAP_EQUIV_PATTERNS:
            for m in re.finditer(pat, text):
                issues.append(
                    f'{where}: unqualified tap equivalence '
                    f'{m.group(0)!r} (touch UNVERIFIED, C20-01)')
    # RCD19-02 + C20-01: spec/binding equivalence prose and
    # DESIGN living sections (phase history excluded, see
    # _design_living_text).
    doc_surfaces = [(name, (doc_texts or {}).get(name))
                    for name in ('SCREEN-SPECS.md',
                                 'BINDING-CONTRACTS.md')]
    design_text = (doc_texts or {}).get('DESIGN.md')
    if design_text is not None:
        doc_surfaces.append(
            ('DESIGN.md (living)',
             _design_living_text(design_text)))
    for name, text in doc_surfaces:
        if text is None:
            continue
        for pat in TAP_DOC_PATTERNS:
            for m in re.finditer(pat, text):
                issues.append(
                    f'{name}: unqualified tap equivalence '
                    f'{m.group(0)!r} (touch UNVERIFIED, '
                    f'RCD19-02/C20-01)')
    return issues

def legacy_mirror_issues(legacy_texts=None):
    """RCD19-01: legacy Phase-1 HTML mirror + render.py
    are outside the render-source list, so they carried
    stale bare units / unqualified Tap / stale defaults
    invisibly.  They are now labelled historical in
    place (render.py behind a SystemExit guard) and this
    scan pins label + guard + unit/Tap truth for every
    legacy text handed in.  Only named texts present are
    checked, so partial self-test dicts stay meaningful."""
    issues = []
    for name, text in (legacy_texts or {}).items():
        if 'HISTORICAL' not in text:
            issues.append(f'{name}: legacy Phase-1 text not '
                          f'labelled HISTORICAL (RCD19-01)')
        if name.endswith('render.py') and \
                'historical Phase-1 geometry, retired' not in text:
            issues.append('render.py: SystemExit guard missing '
                          '(RCD19-01)')
        # HTML tags between value and unit
        # (&Delta; 0.3 <small>psi</small>) are markup,
        # not a missing unit: strip tags for unit scan.
        issues += [f'{name}: {i}' for i in
                   unit_truth_issues(
                       re.sub(r'<[^>]+>', ' ', text), {}, {})]
        scrubbed = re.sub(r'\b[Tt]ap demo\b', '', text)
        for m in re.finditer(r'\b[Tt]ap(?!\?)(?:s|ped|ping)?\b',
                             scrubbed):
            issues.append(f'{name}: unqualified tap claim '
                          f'{m.group(0)!r} (RCD19-01)')
    return issues

def terminology_issues(words=None, installer_words=None,
                       gallery_text=None, gallery_dims=None,
                       doc_texts=None, state_words=None,
                       source_text=None, truth=None, guide_text=None,
                       gitignore_text=None, extra_texts=None,
                       source_texts=None, legacy_texts=None):
    words = WORDS if words is None else words
    installer_words = (INSTALLER_WORDS if installer_words is None
                       else installer_words)
    state_words = STATE_WORDS if state_words is None else state_words
    issues = []
    for screen, text in (list(words.items()) + list(installer_words.items())
                         + list(state_words.items())):
        for bad in FORBIDDEN_WORDS:
            if bad in text:
                issues.append(f'{screen}: forbidden stale term {bad!r}')
    # Phase 11: every screen has a day render, declared as concept
    for stem in SCREEN_FILES:
        if stem == 'hero-car':
            continue
        dw = state_words.get(f'states/{stem}-day', '')
        for req in ('Day concept', 'switch trigger TBD'):
            if req not in dw:
                issues.append(f'states/{stem}-day: missing declared '
                              f'{req!r} (day completeness)')
    for req_map, src in ((REQUIRED_WORDS, words),
                         (REQUIRED_INSTALLER, installer_words),
                         (REQUIRED_STATE_WORDS, state_words)):
        for screen, reqs in req_map.items():
            for req in reqs:
                if req not in src.get(screen, ''):
                    issues.append(f'{screen}: missing required {req!r}')
    if gallery_text is not None:
        for stem in SCREEN_FILES:
            if stem == 'hero-car':
                continue
            if stem + '.png' not in gallery_text:
                issues.append(f'GALLERY.md: missing {stem}.png')
        for req in ('271 AirPlay personal-only', '272 Tune',
                    '273 Updates absent', '274 M Apps', 'HealthOwlFS',
                    'NBT-AAD', 'UNVERIFIED', 'slim', 'full',
                    'installer.py CLI', 'gates OFF',
                    'exact-36 seed shipped', 'personal-only',
                    '--allow-personal-only', '.zip.sha256 sidecar',
                    'gateway', 'auto', 'Strobe (parked only)',
                    'design zone x180..1140',
                    'proven key row x316..1124', '49/92',
                    'NBT-AAD foreign', 'NBTApps', 'detection-only',
                    'never installed/updated/removed/renumbered',
                    'no second AA path', 'no HUD/cluster sender',
                    'spatial reading order',
                    'illustration', 'example'):
            if req not in gallery_text:
                issues.append(f'GALLERY.md: missing {req!r}')
    for doc_name, doc_text in (doc_texts or {}).items():
        for bad in FORBIDDEN_DOC_TERMS:
            if bad in doc_text:
                issues.append(f'{doc_name}: forbidden stale term {bad!r}')
    # Phase 12 (R-CD-1): "blue fill = primary" is installer-PC-wizard
    # language only; HU primaries have no fill (DescFile evidence).
    # Any use must carry the installer qualifier on the same line.
    _phrase_texts = [('words', ' '.join(words.values())),
                     ('installer words', ' '.join(installer_words.values())),
                     ('state words', ' '.join(state_words.values()))]
    if gallery_text is not None:
        _phrase_texts.append(('GALLERY.md', gallery_text))
    if source_text is not None:
        _phrase_texts.append(('render sources', source_text))
    _phrase_texts += list((doc_texts or {}).items())
    for _where, _text in _phrase_texts:
        for _line in _text.splitlines():
            if 'blue fill = primary' in _line.lower() and \
                    'installer' not in _line.lower():
                issues.append(f'{_where}: unqualified blue-fill primary '
                              f'claim (HU has no fill): {_line.strip()[:80]!r}')
    if source_text is not None:
        for req in REQUIRED_SOURCE:
            if req not in source_text:
                issues.append(f'render sources: missing required {req!r}')
        if '[ ]' in source_text:
            issues.append('render sources: fake checkbox [ ] drawn '
                          '(selection is CLI flags, C11-01)')
    if gallery_dims is not None and tuple(gallery_dims) != GALLERY_DIMS:
        issues.append(f'gallery-contact-sheet.png dims {gallery_dims} '
                      f'!= {GALLERY_DIMS}')
    _texts = dict(_phrase_texts)
    issues += proven_wording_issues(_texts)
    issues += aa_issues(_texts, required_in=tuple(
        w for w in ('GALLERY.md', 'DESIGN.md', 'SCREEN-SPECS.md',
                    'BINDING-CONTRACTS.md') if w in _texts))
    issues += hero_lci_issues(words, state_words, source_text,
                              source_texts=source_texts)
    if source_texts is not None:
        issues += hero_variant_issues(source_texts.get('hero_art.py'))
    if gitignore_text is not None:
        issues += derivative_issues(gitignore_text)
    issues += footer_legend_issues(source_text, words, state_words)
    issues += unit_truth_issues(source_text, words, state_words)
    issues += doc_truth_issues(doc_texts)
    issues += tap_qualification_issues(gallery_text, source_text,
                                       words, doc_texts)
    issues += legacy_mirror_issues(legacy_texts)
    if source_text is not None:
        issues += mock_green_issues(source_text)
        issues += concept_button_issues(source_text)
        issues += decision_font_issues(source_text)
        issues += restore_fill_source_issues(source_text)
        issues += installer_day_tag_issues(source_text)
    issues += phase13_doc_issues(doc_texts)
    issues += fix3_issues(source_text, words, installer_words,
                          state_words, gallery_text, doc_texts)
    issues += ssh_unlock_issues(installer_words, state_words,
                                source_text,
                                source_texts=source_texts)
    if truth is not None:
        issues += bundle_issues(truth, words, installer_words,
                                gallery_text, guide_text, source_text,
                                doc_texts=doc_texts,
                                state_words=state_words)
        issues += hero_bundle_issues(truth)
        if extra_texts is not None:
            issues += phase14_issues(extra_texts, truth)
    return issues


# ---- Phase 11 mechanical extensions ----
def grid_issues(ecus, targets03, registry=None):
    """03/06 36-cell grid completeness: labels, geometry, registry."""
    issues = []
    if len(ecus) != 36 or len(set(ecus)) != 36:
        issues.append(f'grid labels {len(ecus)} unique '
                      f'{len(set(ecus))} != 36')
    for must in ('DME R', 'DME L', 'BDC', 'HU', 'KAFAS'):
        if must not in ecus:
            issues.append(f'grid missing {must}')
    cells = [r for n, r, k in targets03 if n.startswith('ECU')]
    if len(cells) != 36:
        issues.append(f'grid cells {len(cells)} != 36')
    else:
        for i, (x0, y0, x1, y1) in enumerate(cells):
            want = (196 + (i % 9) * 106, 56 + (i // 9) * 86,
                    196 + (i % 9) * 106 + 96, 56 + (i // 9) * 86 + 76)
            if (x0, y0, x1, y1) != want:
                issues.append(f'grid cell {i+1} {(x0,y0,x1,y1)} '
                              f'!= {want}')
                break
    if registry is not None:
        addrs = [e['address'] for e in registry.get('ecus', [])]
        if registry.get('ecu_count') != 36 or len(addrs) != 36 \
                or len(set(addrs)) != 36:
            issues.append('registry ecu_count/addresses != 36 unique')
        for must in ('0x12', '0x13', '0x5D'):
            if must not in addrs:
                issues.append(f'registry missing address {must}')
    return issues

def ring_counts(im, rect, accent, outline):
    """Accent-ring vs outline-ring pixels on a target perimeter.
    Night: tap focus = accent ring, primary focus = white outline.
    Day: tap focus = day-accent ring, primary focus = dark outline.
    Selected swatch (white/dark outline, tap kind) must not count."""
    # Phase 13 perf: pixel-access object + inline channel diff.
    # Same sampled points/thresholds as before; getpixel()+sum(abs())
    # over ~500k points was the checker hot spot (profiled).
    x0, y0, x1, y1 = [int(v) for v in rect]
    px = im.load()
    ar, ag, ab = accent
    orr, og, ob = outline
    a = o = 0
    for inset in range(3):
        rows = ((y0 + inset, x0 + 10, x1 - 10),
                (y1 - 1 - inset, x0 + 10, x1 - 10))
        for y, xa, xb in rows:
            for x in range(xa, xb):
                r, g, b = px[x, y][:3]
                if abs(r - ar) + abs(g - ag) + abs(b - ab) < 90:
                    a += 1
                if abs(r - orr) + abs(g - og) + abs(b - ob) < 60:
                    o += 1
        for x in (x0 + inset, x1 - 1 - inset):
            for y in range(y0 + 10, y1 - 10):
                r, g, b = px[x, y][:3]
                if abs(r - ar) + abs(g - ag) + abs(b - ab) < 90:
                    a += 1
                if abs(r - orr) + abs(g - og) + abs(b - ob) < 60:
                    o += 1
    return a, o

def focus_rendered(kind, counts, filled=False):
    # filled primaries (installer PC wizard only, Phase 12) focus =
    # outline ring; HU primaries (dark + spine, no fill) and tap
    # targets focus = accent ring. Layout kind 'primary' alone only
    # means >=88px tall.
    a, o = counts
    return o > 500 if (kind == 'primary' and filled) else a > 500

def font_floor_issues(source_text, floor=14):
    """No drawn text below 14px in render sources (Phase 12 fix2
    C12-05; decision points >=15 via decision_font_issues). Palette
    contrast 36/36 is arithmetic, not rendered-legibility proof."""
    return [f'font size {n} below floor {floor}'
            for n in sorted({int(m) for m in re.findall(
                r'\b(?:XB|B|SB|MD|MO)\s*\(\s*(\d+)\s*\)',
                source_text)})
            if n < floor]

# Phase 12 (R-CD-1/R-CD-2): primary-fill truth + installer step rail.
# HU primaries must NOT be accent-filled (upstream DescFile buttons are
# blank image over dark pak tiles; accent = ring/frame outline only);
# installer primaries ARE blue-filled except the named safety
# exceptions. Centre cards (02/08) are gauge cards, not buttons.
FILL_EXCEPTIONS = {
    ('02-boost', 'centre card'): 'gauge card, not a button',
    ('08-boost-warning', 'centre card'): 'gauge card, not a button',
    ('16-installer-backup', 'Start install'): 'locked until backup verified',
    ('17-installer-progress', 'Cancel safely'): 'escape while writing',
    ('19-installer-rollback', 'Restore backup'): 'destructive, never promoted',
    ('states/17-installer-error', 'Restore backup'):
        'destructive, never promoted (C13-02)',
    ('states/18-installer-firstopen', 'Restore backup'):
        'destructive, never promoted (C13-02)',
}

def expected_fill(screen, name):
    # C13-02 one rule everywhere: destructive Restore backup is
    # never blue-filled, base screen or state render.
    if name.startswith('Restore backup'):
        return 'none'
    if (screen, name) in FILL_EXCEPTIONS:
        return 'none'
    return 'filled' if screen in INSTALLER_TARGETS else 'none'

def fill_fraction(im, rect, accent):
    """Accent-close fraction of the button's top interior strip
    (above the label, clear of spine/focus ring at the edges)."""
    x0, y0, x1, y1 = [int(v) for v in rect]
    px = im.load()
    ar, ag, ab = accent
    hit = total = 0
    for y in range(y0 + 6, y0 + 13):
        for x in range(x0 + 24, x1 - 24):
            r, g, b = px[x, y][:3]
            total += 1
            if abs(r - ar) + abs(g - ag) + abs(b - ab) < 90:
                hit += 1
    return hit / max(1, total)

def fill_issues(screen, name, frac, want=None):
    want = expected_fill(screen, name) if want is None else want
    if want == 'filled' and frac < 0.5:
        return [f'{screen}/{name}: primary not blue-filled '
                f'(accent fraction {frac:.2f})']
    if want == 'none' and frac > 0.05:
        return [f'{screen}/{name}: primary blue-filled '
                f'(accent fraction {frac:.2f}) but HU/safety truth '
                f'is no fill']
    return []

def rail_green_issues(screen, circle_cols, ok_col):
    """Installer step-rail circles must never be green: previous
    steps on example screens are not verified-done (R-CD-2)."""
    return [f'{screen}: step {i + 1} rail circle green {c} '
            f'(previous != verified)'
            for i, c in enumerate(circle_cols)
            if sum(abs(a - b) for a, b in zip(c, ok_col)) < 90]


# C13-01 pixel half (OCR-free): the installer bundle rail text is
# re-rendered here from the runtime truth with the exact font/size/
# position render6.i_shell uses (80,552 B16 / 80,578+604 SB16 at 2x,
# Lanczos to 1280x800) and pixel-compared with every night installer
# base + state PNG. A PNG not re-rendered after a relabel differs in
# the version glyphs (measured: stale digit = 73 px at diff>60,
# current render = 0 px) and fails; threshold 10 px.
BUNDLE_RAIL_IMAGES = (
    '14-installer-inventory', '15-installer-dryrun',
    '16-installer-backup', '17-installer-progress',
    '18-installer-verify', '19-installer-rollback',
    '20-installer-gate', 'states/14-installer-nocar',
    'states/17-installer-error', 'states/18-installer-firstopen',
    'states/20-installer-foreign')
_BUNDLE_RAIL_CROP = (76, 548, 324, 628)

def bundle_rail_reference(truth):
    from PIL import Image, ImageDraw, ImageFont
    scale = 2
    font_dir = '/usr/share/fonts/truetype/noto/'
    bold = ImageFont.truetype(
        font_dir + 'NotoSansDisplay-Bold.ttf', 16 * scale)
    semi = ImageFont.truetype(
        font_dir + 'NotoSansDisplay-SemiBold.ttf', 16 * scale)
    im = Image.new('RGB', (1280 * scale, 800 * scale), (17, 23, 33))
    d = ImageDraw.Draw(im)
    d.text((80 * scale, 552 * scale), f"Bundle {truth['version']}",
           font=bold, fill=(244, 247, 251))
    d.text((80 * scale, 578 * scale),
           f"slim {truth['slim_mb']} \u00b7 {truth['slim_entries']} entries",
           font=semi, fill=(167, 180, 198))
    d.text((80 * scale, 604 * scale),
           f"full {truth['full_mb']} \u00b7 {truth['full_entries']} entries",
           font=semi, fill=(167, 180, 198))
    return im.resize((1280, 800), Image.LANCZOS).crop(
        _BUNDLE_RAIL_CROP)

def bundle_rail_diff(image, reference):
    crop = image.crop(_BUNDLE_RAIL_CROP)
    return sum(1 for a, b in zip(crop.getdata(),
                                 reference.getdata())
               if sum(abs(a[i] - b[i]) for i in range(3)) > 60)

def bundle_rail_issues(truth, images):
    """images: {stem: PIL RGB image 1280x800}. Missing = issue."""
    if truth is None:
        return ['bundle rail pixel check: no bundle truth']
    reference = bundle_rail_reference(truth)
    issues = []
    for stem in BUNDLE_RAIL_IMAGES:
        image = images.get(stem)
        if image is None:
            issues.append(f'{stem}: bundle rail render missing '
                          '(C13-01)')
            continue
        diff = bundle_rail_diff(image, reference)
        if diff > 10:
            issues.append(
                f'{stem}: bundle rail pixels differ from runtime '
                f"truth {truth['version']} reference by {diff}px "
                '(stale render not re-rendered after relabel, '
                'C13-01)')
    return issues

def self_test():
    """Negative self-test: known-bad geometry MUST be flagged, known-good
    geometry MUST be clean. Returns (lines, ok)."""
    cases = [
        # (label, targets, expect_overlap, expect_gap)
        ('overlapping pair flagged',
         [('A', (196, 64, 502, 268), 'tap'), ('B', (400, 64, 706, 268), 'tap')], True, False),
        ('contained target flagged',
         [('A', (196, 64, 706, 340), 'tap'), ('B', (300, 100, 400, 200), 'tap')], True, False),
        ('wide stacked rows, 5px gap flagged',
         [('A', (196, 64, 692, 140), 'tap'), ('B', (196, 145, 692, 221), 'tap')], False, True),
        ('touching edges flagged as gap 0',
         [('A', (196, 64, 502, 268), 'tap'), ('B', (502, 64, 808, 268), 'tap')], False, True),
        ('13px gap clean',
         [('A', (196, 64, 502, 268), 'tap'), ('B', (515, 64, 821, 268), 'tap')], False, False),
    ]
    lines, ok = [], True
    _t = [('A', (196, 64, 400, 140), 'tap'), ('B', (420, 64, 624, 140), 'tap')]
    _good = {'order': ['A', 'B'], 'default': 'A', 'back': 'home',
             'disabled': {}}
    focus_cases = [
        ('focus complete order clean', _good, False),
        ('focus missing element flagged',
         {**_good, 'order': ['A']}, True),
        ('focus duplicate flagged',
         {**_good, 'order': ['A', 'A', 'B']}, True),
        ('focus default not focusable flagged',
         {**_good, 'default': 'B', 'order': ['A'],
          'disabled': {'B': 'gate'}}, True),
        ('focus trap (no BACK) flagged', {**_good, 'back': ''}, True),
        ('focus disabled without reason flagged',
         {'order': ['A'], 'default': 'A', 'back': 'home',
          'disabled': {'B': ''}}, True),
        ('status-only target flagged', _good, True),  # targets swapped below
        ('focus-hostile default-last flagged',
         {'order': ['A', 'B'], 'default': 'B', 'back': 'home',
          'disabled': {}}, True),
        ('focus non-spatial order flagged',
         {'order': ['B', 'A'], 'default': 'B', 'back': 'home',
          'disabled': {}}, True),
    ]
    for label, spec, want_bad in focus_cases:
        tg = [('AirPlay', (196, 64, 400, 140), 'tap'),
              ('B', (420, 64, 624, 140), 'tap')] \
            if label.startswith('status-only') else _t
        if label.startswith('status-only'):
            spec = {'order': ['AirPlay', 'B'], 'default': 'B',
                    'back': 'home', 'disabled': {}}
        iss = focus_issues('self-test', tg, spec)
        good = bool(iss) == want_bad
        ok = ok and good
        lines.append(f'- {label}: {"; ".join(iss) or "no issues"}'
                     f' | {"PASS" if good else "FAIL"}')
    import copy
    def _mut(fn):
        m = copy.deepcopy(STATE_FOCUS); fn(m); return m
    state_cases = [
        ('state variants 125 cells clean', STATE_FOCUS, False),
        ('state missing cell flagged',
         _mut(lambda m: m['01-launcher'].pop('gate')), True),
        ('state N/A without reason flagged',
         _mut(lambda m: m['01-launcher'].__setitem__(
             'gate', {'kind': 'na', 'reason': ''})), True),
        ('state redirect to unknown flagged',
         _mut(lambda m: m['03-fullscan'].__setitem__(
             'loading', {'kind': 'redirect', 'screen': '99-nope',
                         'state': 'loading', 'reason': 'x'})), True),
        ('state default disabled flagged',
         _mut(lambda m: m['10-launch']['gate'].__setitem__(
             'default', 'Arm timer')), True),
        ('state destructive default flagged',
         _mut(lambda m: m['12-service']['gate'].__setitem__(
             'default', 'Clear faults')), True),
        ('state elements override incomplete flagged',
         _mut(lambda m: m['17-installer-progress']['error'].__setitem__(
             'elements', ['Close', 'Try again'])), True),
    ]
    for label, sf, want_bad in state_cases:
        _, _, iss = state_focus_issues(sf)
        good = bool(iss) == want_bad
        ok = ok and good
        lines.append(f'- {label}: {"; ".join(iss[:2]) or "no issues"}'
                     f' | {"PASS" if good else "FAIL"}')
    for label, dm, nm, want_bad in [
            ('day hero band opaque clean', (62, 80, 104), (62, 80, 104),
             False),
            ('day hero white band flagged', (235, 240, 245), (40, 52, 68),
             True)]:
        iss = band_issues(dm, nm)
        good = bool(iss) == want_bad
        ok = ok and good
        lines.append(f'- {label}: {"; ".join(iss) or "no issues"}'
                     f' | {"PASS" if good else "FAIL"}')
    import copy as _copy
    _bad_words = _copy.deepcopy(WORDS)
    _bad_words['10-launch'] = _bad_words['10-launch'].replace(
        '0-100 km/h', '0-60 mph')
    _bad_inst = _copy.deepcopy(INSTALLER_WORDS)
    _bad_inst['15-installer-dryrun'] = _bad_inst[
        '15-installer-dryrun'].replace('HealthOwlFS', 'MCodes')
    _bad_words8 = _copy.deepcopy(WORDS)
    _bad_words8['05-settings'] = _bad_words8['05-settings'].replace(
        'detection status only', 'Runs alongside')
    _bad_words8['12-service'] = _bad_words8['12-service'].replace(
        'Home Service', 'Home Tools')
    term_cases = [
        ('terminology/allocation clean',
         terminology_issues(gallery_text=' '.join(
             s + '.png' for s in SCREEN_FILES if s != 'hero-car')
             + ' 271 AirPlay personal-only 272 Tune 273 Updates absent'
               ' 274 M Apps HealthOwlFS NBT-AAD UNVERIFIED slim full'
               ' installer.py CLI gates OFF exact-36 seed shipped'
               ' personal-only --allow-personal-only .zip.sha256 sidecar'
               ' gateway auto Strobe (parked only)'
               ' design zone x180..1140 proven key row x316..1124 49/92'
               ' NBT-AAD foreign NBTApps detection-only'
               ' never installed/updated/removed/renumbered'
               ' no second AA path no HUD/cluster sender'
               ' spatial reading order illustration example concept motif only',
             gallery_dims=GALLERY_DIMS), False),
        ('stale 0-60 mph flagged',
         terminology_issues(words=_bad_words), True),
        ('264 not HealthOwlFS flagged',
         terminology_issues(installer_words=_bad_inst), True),
        ('AirPlay runs-alongside / 12 Tools flagged',
         terminology_issues(words=_bad_words8), True),
        ('gallery missing screen flagged',
         terminology_issues(gallery_text='01-launcher.png'), True),
        ('gallery wrong dims flagged',
         terminology_issues(gallery_dims=(100, 100)), True),
        ('missing render-source phrase flagged',
         terminology_issues(source_text='concept wizard only'), True),
        ('stale state words flagged',
         terminology_issues(state_words={
             'states/01-launcher-day': '20:43 Full Scan'}), True),
        ('stale doc version/271-notice-only flagged',
         terminology_issues(doc_texts={
             'SCREEN-SPECS.md': 'e.g. 0.5.0-phase5 format',
             'DESIGN.md': '271 AirPlay notice-only'}), True),
    ]
    for label, iss, want_bad in term_cases:
        good = bool(iss) == want_bad
        ok = ok and good
        lines.append(f'- {label}: {"; ".join(iss[:2]) or "no issues"}'
                     f' | {"PASS" if good else "FAIL"}')
    # bundle-truth cross-check (runtime manifest, FIX2): clean against
    # the real dist pair; a mutated manifest truth must flag stale UI.
    _truth, _truth_issues = load_bundle_truth()
    _guide = ''
    _gp2 = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        '..', '..', 'docs', 'user-guide.md')
    if os.path.exists(_gp2):
        with open(_gp2) as fh:
            _guide = fh.read()
    _gallery = ''
    _galp = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         '..', 'GALLERY.md')
    if os.path.exists(_galp):
        with open(_galp) as fh:
            _gallery = fh.read()
    _src = ''
    for _rn in ('render3.py', 'render4.py', 'render6.py'):
        _rp = os.path.join(os.path.dirname(os.path.abspath(__file__)), _rn)
        if os.path.exists(_rp):
            with open(_rp) as fh:
                _src += fh.read()
    import copy as _copy2
    _mut_truth = _copy2.deepcopy(_truth) if _truth else None
    if _mut_truth:
        _mut_truth['default_mb'] = '99.9 MB'
        _mut_truth['family'] = '9.9.x'
        _mut_truth['version'] = '9.9.9-rc1'
        _mut_truth['slim_bytes'] = 9999999
    bundle_cases = [
        ('bundle-truth clean vs dist manifest',
         (_truth_issues or []) + bundle_issues(
             _truth, gallery_text=_gallery, guide_text=_guide,
             source_text=_src), False),
        ('bundle bump (family/size) flags stale screens',
         bundle_issues(_mut_truth, gallery_text=_gallery,
                       guide_text=_guide, source_text=_src)
         if _mut_truth else ['no truth'], True),
    ]
    for label, iss, want_bad in bundle_cases:
        good = bool(iss) == want_bad
        ok = ok and good
        lines.append(f'- {label}: {"; ".join(iss[:2]) or "no issues"}'
                     f' | {"PASS" if good else "FAIL"}')
    # Fix2 C18-04 negatives: synthetic dist pair; sidecar/entry/
    # per-file-hash tampering must flag, clean pair must pass.
    import hashlib as _hl, tempfile as _tf, zipfile as _zf
    def _mk_bundle(dist, variant, payload=b'abc', extra=None,
                   sidecar='ok'):
        files = {'INSTALL.md': b'install',
                 'apps/A/a.txt': payload}
        man = {'variant': variant,
               'bundle': 'mdeck-suite-9.9.9-rc1',
               'groups': ['apps'],
               'missing': [{'connector': 273}],
               'apps': [{'connector': 260, 'menu_text': 'Gauges',
                         'folder': 'A', 'group': 'apps',
                         'bytes': 3, 'files': ['a.txt'],
                         'redistribution': 'notice-preserved',
                         'gateway_mode': 'pinned', 'note': ''}],
               'files': {k: {'size': len(v),
                             'sha256': _hl.sha256(v).hexdigest()}
                         for k, v in files.items()}}
        # manifest always describes payload b'abc' (tamper = zip
        # bytes differ from manifest hash, same size)
        man['files']['apps/A/a.txt'] = {
            'size': 3, 'sha256': _hl.sha256(b'abc').hexdigest()}
        raw = json.dumps(man, sort_keys=True).encode()
        name = ('mdeck-suite-9.9.9-rc1-slim.zip' if variant == 'slim'
                else 'mdeck-suite-9.9.9-rc1.zip')
        path = os.path.join(dist, name)
        with _zf.ZipFile(path, 'w') as z:
            for k, v in files.items():
                z.writestr(k, v)
            if extra:
                z.writestr(extra, b'x')
            z.writestr('bundle-manifest.json', raw)
            z.writestr('bundle-manifest.sha256',
                       _hl.sha256(raw).hexdigest()
                       + '  bundle-manifest.json\n')
        if sidecar != 'missing':
            digest = _hl.sha256(open(path, 'rb').read()).hexdigest()
            if sidecar == 'bad':
                digest = '0' * 64
            with open(path + '.sha256', 'w') as fh:
                fh.write(f'{digest}  {name}\n')
    def _bundle_fixture(**kw):
        with _tf.TemporaryDirectory() as dist:
            _mk_bundle(dist, 'slim', **kw)
            _mk_bundle(dist, 'full')
            _t, _i = load_bundle_truth(dist)
            return _i
    for label, iss, want_bad in [
            ('bundle sidecar+entries verified clean (C18-04)',
             _bundle_fixture(), False),
            ('bundle bad sidecar hash flagged (C18-04)',
             _bundle_fixture(sidecar='bad'), True),
            ('bundle missing sidecar flagged (C18-04)',
             _bundle_fixture(sidecar='missing'), True),
            ('bundle extra zip entry flagged (C18-04)',
             _bundle_fixture(extra='apps/A/evil.txt'), True),
            ('bundle entry hash mismatch flagged (C18-04)',
             _bundle_fixture(payload=b'xyz'), True)]:
        good = bool(iss) == want_bad
        ok = ok and good
        lines.append(f'- {label}: {"; ".join(iss[:2]) or "no issues"}'
                     f' | {"PASS" if good else "FAIL"}')
    # Phase 11 negatives: grid / focus-pixel / font floor / counts
    import render2 as _r2
    _reg = None
    _regp = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         '..', '..', 'docs', 'f90-ecu-registry.json')
    if os.path.exists(_regp):
        with open(_regp) as fh:
            _reg = json.load(fh)
    _mut_reg = copy.deepcopy(_reg) if _reg else None
    if _mut_reg:
        _mut_reg['ecus'] = [e for e in _mut_reg['ecus']
                            if e['address'] != '0x5D']
    _mut_counts = copy.deepcopy(_truth) if _truth else None
    if _mut_counts:
        _mut_counts['slim_entries'] = 999
    # C13-01/02/03 self-test fixtures: rail reference images built
    # from a synthetic truth; stale rail = superseded version glyphs.
    _rail_truth = {'version': '9.3.10-rc1', 'slim_mb': '8.9 MB',
                   'full_mb': '18.7 MB', 'slim_entries': 120,
                   'full_entries': 215}
    def _rail_images(version):
        from PIL import Image as _Im
        ref = bundle_rail_reference({**_rail_truth,
                                     'version': version})
        images = {}
        for stem in BUNDLE_RAIL_IMAGES:
            canvas = _Im.new('RGB', (1280, 800), (17, 23, 33))
            canvas.paste(ref, _BUNDLE_RAIL_CROP[:2])
            images[stem] = canvas
        return images
    _footer_touch = (
        "    # touch beyond key row UNVERIFIED\n"
        "    touch_keys = ('Tap', 'Swipe')\n"
        "    hints = [h for h in hints if h[0] not in touch_keys] + "
        "[(k + '?', v) for k, v in hints if k in touch_keys]\n")
    _footer_clean = (
        "def footer(d, hints, right=''):\n" + _footer_touch +
        "    txt(d, 38, 502, 'DISPLAY ONLY', XB(15), WARN)\n"
        "def footer(d, p, hints, right=''):\n" + _footer_touch +
        "    txt(d, 38, 502, 'DISPLAY ONLY', XB(15), p['warn'])\n")
    _footer_chip = _footer_clean.replace(
        "txt(d, 38, 502, 'DISPLAY ONLY', XB(15), WARN)",
        "rr(d, (38, 498, 90, 524), 7, fill=PANEL2, outline=LINE)\n"
        "    txt(d, 38, 502, 'DISPLAY ONLY', XB(15), WARN)")
    p11_cases = [
        ('grid 36 complete clean',
         grid_issues(_r2.ECUS, TARGETS['03-fullscan'], _reg), False),
        ('grid missing ECU flagged',
         grid_issues(_r2.ECUS[:-1], TARGETS['03-fullscan'], _reg), True),
        ('registry missing KAFAS 0x5D flagged',
         grid_issues(_r2.ECUS, TARGETS['03-fullscan'], _mut_reg), True),
        ('focus-pixel primary outline clean',
         [] if focus_rendered('primary', (0, 2028), filled=True) else ['x'], False),
        ('focus-pixel unfocused primary flagged',
         [] if not focus_rendered('primary', (2425, 0), filled=True) else ['x'],
         False),
        ('focus-pixel selected swatch not focus',
         [] if not focus_rendered('tap', (0, 838)) else ['x'], False),
        ('focus-pixel missing ring flagged',
         ['no ring'] if not focus_rendered('tap', (0, 0)) else [],
         True),
        ('font floor 14 clean', font_floor_issues('XB(14) SB(15)'),
         False),
        ('font floor 13 flagged', font_floor_issues('MO(13)'), True),
        ('decision font 15 clean',
         decision_font_issues("DISPLAY ONLY',XB(15)"), False),
        ('decision font 14 flagged',
         decision_font_issues("DISPLAY ONLY',XB(14)"), True),
        ('bundle entry-count drift flagged',
         bundle_issues(_mut_counts, gallery_text=_gallery)
         if _mut_counts else ['no truth'], True),
        # Phase 12 negatives: primary fill + step rail + phrase
        ('HU primary dark clean',
         fill_issues('10-launch', 'Arm timer', 0.0), False),
        ('HU primary blue fill flagged',
         fill_issues('10-launch', 'Arm timer', 0.99), True),
        ('onboarding primary blue fill flagged',
         fill_issues('24-onboard-accent', 'Use accent', 0.99), True),
        ('installer primary filled clean',
         fill_issues('14-installer-inventory', 'Review changes', 0.99),
         False),
        ('installer primary unfilled flagged',
         fill_issues('14-installer-inventory', 'Review changes', 0.0),
         True),
        ('destructive Restore unfilled clean',
         fill_issues('19-installer-rollback', 'Restore backup', 0.0),
         False),
        ('destructive Restore blue fill flagged',
         fill_issues('19-installer-rollback', 'Restore backup', 0.99),
         True),
        ('step rail previous not green clean',
         rail_green_issues('15-installer-dryrun',
                           [(23, 32, 45), (63, 169, 245)], (53, 217, 154)),
         False),
        ('step rail green done flagged',
         rail_green_issues('15-installer-dryrun',
                           [(53, 217, 154), (63, 169, 245)], (53, 217, 154)),
         True),
        ('unqualified blue-fill phrase flagged',
         terminology_issues(doc_texts={'X.md': 'blue fill = primary'}),
         True),
        ('installer-qualified blue-fill phrase clean',
         [i for i in terminology_issues(
             doc_texts={'X.md': 'installer blue fill = primary'})
          if 'blue-fill' in i], False),
        # Phase 12 fix2 negatives
        ('proven-zone overclaim flagged',
         proven_wording_issues({'X.md': 'targets inside proven x180..1140'}),
         True),
        ('design-zone wording clean',
         proven_wording_issues({'X.md': 'design zone x180..1140; '
                                'proven key row x316..1124'}), False),
        ('AA-managed implication flagged',
         aa_issues({'X.md': 'Android Auto Connected, verify Android Auto'}),
         True),
        ('AA foreign detection-only clean',
         aa_issues({'GALLERY.md': 'NBT-AAD foreign NBTApps detection-only '
                    'never installed/updated/removed/renumbered '
                    'no second AA path no HUD/cluster sender'},
                   required_in=('GALLERY.md',)), False),
        ('AA required phrases missing flagged',
         aa_issues({'GALLERY.md': 'NBT-AAD untouched'},
                   required_in=('GALLERY.md',)), True),
        ('mock-green gateway flagged',
         mock_green_issues("rail(d,[('Gateway','Free',OK)])"), True),
        ('mock amber gateway clean',
         mock_green_issues("rail(d,[('Gateway (example)','Free',WARN)])"),
         False),
        ('concept button without equivalent flagged',
         concept_button_issues("i_btn(d, SEC, 'Print plan', focused=True)"),
         True),
        ('hero LCI caption clean', hero_lci_issues(), False),
        ('hero LCI caption missing flagged',
         hero_lci_issues(words={**WORDS, '01-launcher':
                                'Your car illustration'}), True),
        ('hero likeness missing on 21 flagged (C19-02)',
         hero_lci_issues(words={**WORDS, '21-onboard-welcome':
                                '2021 LCI lineart your car pre-LCI'}),
         True),
        ('hero likeness missing on 25-day flagged (C19-02)',
         hero_lci_issues(state_words={**STATE_WORDS,
             'states/25-onboard-done-day':
             '2021 LCI lineart your car pre-LCI'}), True),
        ('living-doc stale hero/palette flagged (C19-01)',
         terminology_issues(doc_texts={
             'SCREEN-SPECS.md': 'hero car is an original '
                                'stylized drawing',
             'DESIGN.md': 'fault #FF5468'}), True),
        ('living-doc truth clean (C19-01)',
         doc_truth_issues({
             'DESIGN.md': '| Gauges | ECU1 (Rescan last) '
                          '232\u00d7132 496\u00d784 96\u00d776 '
                          '300\u00d788 124\u00d784 392\u00d788 '
                          '#FF7887 Minimum on-screen text 14 '
                          'tap demo tile 444\u00d7180, unfocused '
                          'historical Phase-1 only (RCD19-01)',
             'SCREEN-SPECS.md': 'hero car is sourced PNGWing '
                                '2021 LCI personal-use only, '
                                'out of bundles/export',
             'BINDING-CONTRACTS.md': 'hero car is sourced '
                 'PNGWing 2021 LCI lineart Tap demo focusable, '
                 'first in order'}), False),
        ('gallery unqualified tap flagged (C19-03)',
         tap_qualification_issues(
             gallery_text='| 1 | `01-launcher.png` X | Y | '
                          'Tap tile | Z |'), True),
        ('gallery Tap? + Tap demo name clean (C19-03)',
         tap_qualification_issues(
             gallery_text='| 22 | `22-onboard-touch.png` '
                          'tap? or turn | Y | Spatial Tap demo, '
                          'Next | Z |'), False),
        ('screen-22 unqualified headline flagged (C19-03)',
         tap_qualification_issues(
             source_text="hu_shell(2, 'Tap, or turn the dial')"),
         True),
        # RCD19-02: gallery prose + spec/binding equivalence
        ('gallery non-table Tap tile flagged (RCD19-02)',
         tap_qualification_issues(
             gallery_text='Tap tile to open'), True),
        ('gallery tap targets/claims prose clean (RCD19-02)',
         tap_qualification_issues(
             gallery_text='no Prev/Next tap targets; body tap '
                          'claims qualified; not tappable; '
                          'Tap? tile'), False),
        ('spec tap=Press equivalence flagged (RCD19-02)',
         tap_qualification_issues(doc_texts={
             'SCREEN-SPECS.md': 'Elements (tap = Press):'}),
         True),
        ('binding tap explains flagged (RCD19-02)',
         tap_qualification_issues(doc_texts={
             'BINDING-CONTRACTS.md':
                 'visible-disabled (tap explains)'}),
         True),
        ('spec/binding tap? equivalence clean (RCD19-02)',
         tap_qualification_issues(doc_texts={
             'SCREEN-SPECS.md':
                 'Elements (tap? = Press if touch works):',
             'BINDING-CONTRACTS.md':
                 'Tap? = Press = long-press if touch works'}),
         False),
        # C20-01: reversed equivalence, every surface
        ('source Press = tap flagged (C20-01)',
         tap_qualification_issues(
             source_text="'Rotate ring. Press = tap. Back.'"),
         True),
        ('source Press = tap? clean (C20-01)',
         tap_qualification_issues(
             source_text="'Rotate ring. Press = tap?. Back.'"),
         False),
        ('declared Press equals tap flagged (C20-01)',
         tap_qualification_issues(
             words={'22-onboard-touch': 'Press equals tap Back'}),
         True),
        ('spec Press = tap flagged (C20-01)',
         tap_qualification_issues(doc_texts={
             'SCREEN-SPECS.md': 'Press = tap equivalent'}),
         True),
        ('DESIGN living Press = tap flagged (C20-01)',
         tap_qualification_issues(doc_texts={
             'DESIGN.md': '## Touch\nPress = tap\n'
                          '## Hero car\nhistorical'}),
         True),
        ('DESIGN touch-spec tap = focus flagged (C20-01)',
         tap_qualification_issues(doc_texts={
             'DESIGN.md': 'top\n## Hero car\nhist\n'
                          '### Touch interaction spec (every '
                          'screen)\ntap = focus + activate; '
                          'tap/Press same; never one tap.\n'
                          '### New screens\nx'}),
         True),
        ('DESIGN onboarding Press = tap flagged (C20-01)',
         tap_qualification_issues(doc_texts={
             'DESIGN.md': 'top\n## Hero car\nhist\n'
                          '### HU first-run onboarding 21-25\n'
                          'Press = tap\n### Iterations\nx'}),
         True),
        ('DESIGN historical Press = tap clean (C20-01)',
         tap_qualification_issues(doc_texts={
             'DESIGN.md': 'Press = tap? equivalent\n'
                          '## Hero car\nPress = tap (old)'}),
         False),
        # RCD19-01 legacy mirror scan
        ('legacy bare degree + Tap flagged (RCD19-01)',
         legacy_mirror_issues(
             {'mdeck.html': 'Oil 104\u00b0 Tap open'}), True),
        ('legacy labelled + guard clean (RCD19-01)',
         legacy_mirror_issues({
             'mdeck.html': 'HISTORICAL Oil 104\u00b0C Tap? open',
             'render.py': 'HISTORICAL historical Phase-1 '
                          'geometry, retired 104\u00b0C'}),
         False),
        ('legacy render guard missing flagged (RCD19-01)',
         legacy_mirror_issues(
             {'render.py': 'HISTORICAL 104\u00b0C'}), True),
        ('derivative gitignore clean',
         derivative_issues('\n'.join(DERIVATIVE_GITIGNORE)), False),
        ('derivative gitignore missing pattern flagged',
         derivative_issues('hero-src/\nhero-art/\n'), True),
        ('derivative gitignore negation flagged',
         derivative_issues('\n'.join(DERIVATIVE_GITIGNORE)
                           + '\n!/01-launcher.png\n'), True),
        # Phase 20: hero variant caption / contrast margin /
        # touch exposure pins
        ('hero variant caption clean (Phase 20)',
         hero_variant_issues(
             "def variants():\n"
             "    'mtools-picture-hero.png'\n"
             "    'MStrobe-59000-hero.png'\n"
             "    'lineart absent'\n"
             "    _all_art(('side', 'top'))\n"
             "    VARIANT_CAPTION = ('2021 LCI lineart \u00b7 '\n"
             "                       'your car pre-LCI \u00b7 '\n"
             "                       'likeness unverified')\n"
             "    draw(VARIANT_CAPTION); draw(VARIANT_CAPTION)\n"),
         False),
        ('hero variant caption missing flagged (Phase 20)',
         hero_variant_issues(
             "def variants():\n"
             "    'mtools-picture-hero.png'\n"
             "    'MStrobe-59000-hero.png'\n"
             "    'lineart absent'\n"), True),
        ('hero variant generator missing flagged (Phase 20)',
         hero_variant_issues('# no variants here\n'), True),
        # C20-02: comment carries the full caption, value gutted
        ('hero variant gutted caption flagged (C20-02)',
         hero_variant_issues(
             "def variants():\n"
             "    'mtools-picture-hero.png'\n"
             "    'MStrobe-59000-hero.png'\n"
             "    'lineart absent'\n"
             "    _all_art(('side', 'top'))\n"
             "    # '2021 LCI lineart \u00b7 your car pre-LCI "
             "\u00b7 likeness unverified'\n"
             "    VARIANT_CAPTION = 'M5 F90'\n"
             "    draw(VARIANT_CAPTION); draw(VARIANT_CAPTION)\n"),
         True),
        ('hero variant one draw flagged (C20-02)',
         hero_variant_issues(
             "def variants():\n"
             "    'mtools-picture-hero.png'\n"
             "    'MStrobe-59000-hero.png'\n"
             "    'lineart absent'\n"
             "    _all_art(('side', 'top'))\n"
             "    VARIANT_CAPTION = ('2021 LCI lineart \u00b7 "
             "your car pre-LCI \u00b7 likeness unverified')\n"
             "    draw(VARIANT_CAPTION)  # VARIANT_CAPTION\n"),
         True),
        # C20-03: any-art gate (half-regeneration) must fail
        ('hero variant any-art gate flagged (C20-03)',
         hero_variant_issues(
             "def variants():\n"
             "    'mtools-picture-hero.png'\n"
             "    'MStrobe-59000-hero.png'\n"
             "    'lineart absent'\n"
             "    _any_art(('side', 'top'))\n"
             "    VARIANT_CAPTION = ('2021 LCI lineart \u00b7 "
             "your car pre-LCI \u00b7 likeness unverified')\n"
             "    draw(VARIANT_CAPTION); draw(VARIANT_CAPTION)\n"),
         True),
        ('derivative hero-variant rounds pattern flagged '
         '(Phase 20)',
         derivative_issues('\n'.join(
             p for p in DERIVATIVE_GITIGNORE
             if 'picture-hero' not in p)), True),
        ('contrast margin clean (Phase 20)',
         contrast_margin_issues(TEXT_PAIRS)
         + contrast_margin_issues(DAY_TEXT_PAIRS), False),
        ('contrast margin drift flagged (Phase 20)',
         contrast_margin_issues(
             [('dim drift', (110, 122, 140), (23, 32, 45),
               'body')]), True),
        ('contrast margin large exempt (Phase 20)',
         contrast_margin_issues(
             [('headline', (110, 122, 140), (23, 32, 45),
               'large')]), False),
        ('touch exposure pin clean (Phase 20)',
         touch_exposure_issues(), False),
        ('touch exposure drift flagged (Phase 20)',
         touch_exposure_issues(
             {'x': [('A', (196, 56, 400, 140), 'tap')]}), True),
        ('concept button with equivalent clean',
         concept_button_issues("i_btn(d, SEC, 'Print plan', "
                               "sub='CLI prints diff · no printer')"),
         False),
        # Phase 13 negatives: hit slop + parity + hero-in-bundle
        ('hit slop clean', hit_issues(_t), False),
        ('hit slop overlap flagged',
         hit_issues(_t, [('A', (191, 59, 430, 145), 'tap'),
                         ('B', (415, 59, 629, 145), 'tap')]), True),
        ('hit slop outside zone flagged',
         hit_issues(_t, [('A', (170, 59, 405, 145), 'tap'),
                         ('B', (415, 59, 629, 145), 'tap')]), True),
        ('hit slop too wide flagged',
         hit_issues(_t, [('A', (180, 48, 420, 160), 'tap'),
                         ('B', (430, 59, 629, 145), 'tap')]), True),
        ('hit rect missing element flagged',
         hit_issues(_t, [('A', (191, 59, 405, 145), 'tap')]), True),
        ('parity clean', parity_issues('self-test', _t, _good), False),
        ('parity touch-only flagged',
         parity_issues('self-test', _t,
                       {**_good, 'order': ['A']}), True),
        ('parity controller-only flagged',
         parity_issues('self-test', _t,
                       {**_good, 'order': ['A', 'B', 'C']}), True),
        ('parity silent disabled flagged',
         parity_issues('self-test', _t,
                       {'order': ['A'], 'default': 'A',
                        'back': 'home', 'disabled': {'B': ''}}), True),
        ('hero in bundle flagged',
         hero_bundle_issues({'hero_entries':
                             ['apps/x/hero-art/side-lineart.png']}),
         True),
        ('hero absent from bundle clean',
         hero_bundle_issues({'hero_entries': []}), False),
        ('phase13 doc missing capture flagged',
         phase13_doc_issues({'phase13-ui.md': 'hit slop only'}), True),
        # Phase 14: payload/hero docs scanned for bundle/art truth
        ('phase14 docs clean', phase14_issues(
            {k: '9.3.10-rc1 motif-free f12c3ff2 not the shipped '
                'PNGWing personal 2021 LCI pre-LCI do not install '
                'public GitHub export slim/full'
             for k in PHASE14_REQUIRED}, _rail_truth), False),
        ('phase14 payload live route flagged', phase14_issues(
            {k: '9.3.10-rc1 motif-free f12c3ff2 not the shipped '
                'PNGWing personal 2021 LCI pre-LCI do not install '
                'public GitHub export slim/full Install from USB'
             for k in PHASE14_REQUIRED}, _rail_truth), True),
        ('phase14 payload motif generator flagged', phase14_issues(
            {k: '9.3.10-rc1 motif-free f12c3ff2 not the shipped '
                'PNGWing personal 2021 LCI pre-LCI do not install '
                'public GitHub export slim/full TRI = [(1,2,3)]'
             for k in PHASE14_REQUIRED}, _rail_truth), True),
        ('payload manifest aligned clean', payload_manifest_issues(
            {'files': [{'path': 'x.png', 'bytes': 3,
                        'sha256': __import__('hashlib').sha256(
                            b'abc').hexdigest(),
                        'route': 'design input -- do not install'}]},
            {'x.png': b'abc'}), False),
        ('payload manifest stale hash flagged',
         payload_manifest_issues(
            {'files': [{'path': 'x.png', 'bytes': 3, 'sha256': '0'*64,
                        'route': 'USB route'}]},
            {'x.png': b'abc'}), True),
        ('fix3 labels clean', fix3_issues(
            ' '.join(FIX3_SOURCE),
            {'05-settings': 'Cluster map concept only Motif concept '
                            'only shipped art motif-free'},
            {'14-installer-inventory': 'status only not clickable'},
            {'states/14-installer-nocar': 'status only not clickable'},
            'concept motif only',
            {'DESIGN.md': 'concept motif only',
             'BINDING-CONTRACTS.md': 'concept motif only'}), False),
        ('fix3 installer label missing flagged', fix3_issues(
            'concept wizard', {}, {'14-installer-inventory': 'rows'},
            {}, 'no motif truth', {}), True),
        ('phase14 stale payload version flagged', phase14_issues(
            {k: '9.3.9-rc1 motif-free f12c3ff2 not the shipped '
                'PNGWing personal 2021 LCI pre-LCI '
                'public GitHub export slim/full'
             for k in PHASE14_REQUIRED}, _rail_truth), True),
        ('phase14 missing motif-free truth flagged', phase14_issues(
            {k: '9.3.10-rc1 original art is shipped'
             for k in PHASE14_REQUIRED}, _rail_truth), True),
        # C13-01: generic superseded-version ban (no hand list)
        ('superseded 9.3.7-rc1 flagged',
         superseded_version_issues(
             _rail_truth, {'states/17-installer-error':
                           'Bundle 9.3.7-rc1 slim 8.9 MB'}), True),
        ('superseded plain 9.3.4 flagged',
         superseded_version_issues(
             _rail_truth, {'doc': 'bundle 9.3.4'}), True),
        ('future bump before relabel flagged',
         superseded_version_issues(
             _rail_truth, {'doc': 'Bundle 9.4.0-rc1'}), True),
        ('current bundle version clean',
         superseded_version_issues(
             _rail_truth, {'doc': 'Bundle 9.3.10-rc1 slim/full'}),
         False),
        ('bundle rail current render clean',
         bundle_rail_issues(_rail_truth, _rail_images('9.3.10-rc1')),
         False),
        ('bundle rail stale 9.3.7 render flagged',
         bundle_rail_issues(_rail_truth, _rail_images('9.3.7-rc1')),
         True),
        # C13-02: state-render primary fill + Restore rule
        ('state Restore unfilled clean',
         fill_issues('states/17-installer-error', 'Restore backup',
                     0.0), False),
        ('state Restore blue fill flagged',
         fill_issues('states/17-installer-error', 'Restore backup',
                     0.99), True),
        ('state installer primary filled clean',
         fill_issues('states/14-installer-nocar', 'Check again',
                     0.99, want='filled'), False),
        ('state installer primary unfilled flagged',
         fill_issues('states/14-installer-nocar', 'Check again',
                     0.0, want='filled'), True),
        ('Restore primary in source flagged',
         restore_fill_source_issues(
             "i_btn(d, SEC, 'Restore backup', kind='primary')"),
         True),
        ('Restore dark in source clean',
         restore_fill_source_issues(
             "i_btn(d, SEC, 'Restore backup', "
             "sub='manual SSH restore')"), False),
        # C13-03: footer legend plain DISPLAY ONLY, no chips
        ('footer legend plain clean',
         footer_legend_issues(_footer_clean, {}, {}), False),
        ('footer chip styling flagged',
         footer_legend_issues(_footer_chip, {}, {}), True),
        ('footer legend label missing flagged',
         footer_legend_issues(
             _footer_clean.replace('DISPLAY ONLY', 'Tap'),
             {}, {}), True),
        ('footer legend undeclared flagged',
         footer_legend_issues(None, {'01-launcher': 'Tap open'},
                              {}), True),
        # Phase 18 touch qualifier: one footer unqualified, and
        # declared words without the qualifier, both flag.
        ('footer touch qualifier one-sided flagged',
         footer_legend_issues(
             _footer_clean.replace(_footer_touch, '', 1), {}, {}),
         True),
        ('footer touch qualifier undeclared flagged',
         footer_legend_issues(
             None,
             {'01-launcher': 'Display only footer legend'},
             {}), True),
        ('footer touch qualifier declared clean',
         footer_legend_issues(
             _footer_clean,
             {'01-launcher': 'Display only footer legend '
                             'touch unverified controller first'},
             {}), False),
        # Fix2 C18-01/02 negatives
        ('footer Swipe hint flagged (C18-02)',
         footer_legend_issues(
             _footer_clean + "footer(d,[('Swipe','page')])\n",
             {}, {}), True),
        ('footer Press-explains hint flagged (C18-01)',
         footer_legend_issues(
             _footer_clean + "footer(d,[('Press','explains')])\n",
             {}, {}), True),
        ('declared Swipe claim flagged (C18-02)',
         footer_legend_issues(
             None,
             {'02-boost': 'Display only footer legend touch '
                          'unverified controller first Swipe page'},
             {}), True),
        # Phase 19 unit truth negatives + clean
        ('bare degree flagged (P19)',
         unit_truth_issues("'104\u00b0 / 96\u00b0'", {}, {}), True),
        ('delta without psi flagged (P19)',
         unit_truth_issues("'\u0394 0.3'", {}, {}), True),
        ('declared temp/delta without unit flagged (P19)',
         unit_truth_issues('', {'02-boost': 'Oil 104 delta 0.3'},
                           {}), True),
        ('explicit degC/psi clean (P19)',
         unit_truth_issues("'104\u00b0C' '\u0394 -- psi'",
                           {'02-boost': 'Oil 104 \u00b0C '
                                        'delta -- psi'}, {}),
         False),
        # RCD19-03 escape/entity + declared variants
        ('escape bare degree flagged (RCD19-03)',
         unit_truth_issues(r"'104\u00b0 / 96\u00b0'", {}, {}),
         True),
        ('entity bare degree flagged (RCD19-03)',
         unit_truth_issues("'104&deg; / 96&deg;C'", {}, {}),
         True),
        ('escape delta without psi flagged (RCD19-03)',
         unit_truth_issues(r"'\u0394 0.3'", {}, {}), True),
        ('declared oil/Oil:/Delta variants flagged (RCD19-03)',
         unit_truth_issues('', {'02-boost':
                                'oil 104 Oil: 104 Delta 0.3'},
                           {}), True),
        ('escape/entity explicit degC/psi clean (RCD19-03)',
         unit_truth_issues(r"'104\u00b0C' '104&deg;C' "
                           r"'\u0394 -- psi'",
                           {'02-boost': 'oil: 104 \u00b0C '
                                        'Delta: -- psi'}, {}),
         False),
        ('declared Press-explains claim flagged (C18-01)',
         footer_legend_issues(
             None,
             {'13-updates': 'Display only footer legend touch '
                            'unverified controller first Press '
                            'explains'},
             {}), True),
    ]
    p11_cases += [
        # C15-01/CD14-01 four-leg guard + C15-02 drift pin
        ('ssh precondition clean (declared+day+source x3)',
         ssh_unlock_issues(source_text=SSH_LINE * 3), False),
        ('ssh precondition missing declared 14 flagged',
         ssh_unlock_issues(installer_words={
             **INSTALLER_WORDS, '14-installer-inventory': 'x'},
             source_text=SSH_LINE * 3), True),
        ('ssh precondition missing declared 16 flagged',
         ssh_unlock_issues(installer_words={
             **INSTALLER_WORDS, '16-installer-backup': 'x'},
             source_text=SSH_LINE * 3), True),
        ('ssh precondition missing declared nocar flagged',
         ssh_unlock_issues(state_words={
             **STATE_WORDS, 'states/14-installer-nocar': 'x'},
             source_text=SSH_LINE * 3), True),
        ('ssh precondition missing declared 14-day flagged',
         ssh_unlock_issues(state_words={
             **STATE_WORDS,
             'states/14-installer-inventory-day': 'Day concept'},
             source_text=SSH_LINE * 3), True),
        ('ssh precondition missing declared 16-day flagged',
         ssh_unlock_issues(state_words={
             **STATE_WORDS,
             'states/16-installer-backup-day': 'Day concept'},
             source_text=SSH_LINE * 3), True),
        ('ssh declared-only (source copy deleted) flagged',
         ssh_unlock_issues(source_text=SSH_LINE * 2), True),
        ('ssh source-only (declared missing) flagged',
         ssh_unlock_issues({}, {}, SSH_LINE * 3), True),
        ('ssh banned MDeck-opens/Enavevo implication flagged',
         ssh_unlock_issues(source_text=SSH_LINE * 3
                           + ' MDeck opens SSH via Enavevo unlock'),
         True),
        ('bavarian declared drift flagged (C15-02)',
         ssh_unlock_issues(installer_words={
             **INSTALLER_WORDS,
             '16-installer-backup': INSTALLER_WORDS[
                 '16-installer-backup'] + ' Bavarian client'},
             source_text=SSH_LINE * 3), True),
        ('decision font ssh line 16 clean',
         decision_font_issues(f"'{SSH_LINE}', SB(16)"), False),
        ('decision font ssh line 14 flagged',
         decision_font_issues(f"'{SSH_LINE}', SB(14)"), True),
        # C15-03 hero day caption coverage
        ('hero day 11 caption missing flagged',
         hero_lci_issues(state_words={**STATE_WORDS,
             'states/11-strobe-day': 'Day concept'}), True),
        ('hero day 21 caption missing flagged',
         hero_lci_issues(state_words={**STATE_WORDS,
             'states/21-onboard-welcome-day': 'Day concept'}), True),
        ('hero day 25 caption missing flagged',
         hero_lci_issues(state_words={**STATE_WORDS,
             'states/25-onboard-done-day': 'Day concept'}), True),
        # RC15-01: decision font helper variants, not SB only
        ('decision font ssh line B(14) flagged (RC15-01)',
         decision_font_issues(f"'{SSH_LINE}', B(14)"), True),
        ('decision font ssh line XB(14) flagged (RC15-01)',
         decision_font_issues(f"'{SSH_LINE}', XB(14)"), True),
        ('decision font ssh line MO(14) flagged (RC15-01)',
         decision_font_issues(f"'{SSH_LINE}', MO(14)"), True),
        ('decision font ssh line MD(10) flagged (RC15-01)',
         decision_font_issues(f"'{SSH_LINE}', MD(10)"), True),
        ('decision font ssh line B(15) clean (RC15-01)',
         decision_font_issues(f"'{SSH_LINE}', B(15)"), False),
        # RC16-02: formatting/variable/dead-code bypasses
        ('decision font ssh newline split flagged (RC16-02)',
         decision_font_issues(f"'{SSH_LINE}',\n SB(14)"), True),
        ('decision font ssh space-before-comma flagged (RC16-02)',
         decision_font_issues(f"'{SSH_LINE}' , SB(14)"), True),
        ('decision font ssh variable flagged (RC16-02)',
         decision_font_issues(f"'{SSH_LINE}', f)"), True),
        ('decision font ssh variable clean helper (RC16-02)',
         decision_font_issues(f"'{SSH_LINE}',\n SB(16)"), False),
        # RD17-04: formatting forms judge like the plain form
        ('decision font parenthesised flagged (RD17-04)',
         decision_font_issues(
             "txt(d, 0, 0, 'DISPLAY ONLY', (SB(14)), WARN)"), True),
        ('decision font keyword flagged (RD17-04)',
         decision_font_issues(
             "txt(d, 0, 0, 'DISPLAY ONLY', font=SB(14))"), True),
        ('decision font concatenated flagged (RD17-04)',
         decision_font_issues(
             "txt(d, 0, 0, 'DISPLAY ONLY', SB(1)+SB(4), WARN)"),
         True),
        ('decision font variable AST flagged (RD17-04)',
         decision_font_issues(
             "txt(d, 0, 0, 'DISPLAY ONLY', font_var, WARN)"), True),
        ('decision font split-string ssh flagged (RD17-04)',
         decision_font_issues(
             "txt(d, 0, 0, %r + %r, SB(14), WARN)"
             % (SSH_LINE[:40], SSH_LINE[40:])), True),
        ('decision font implicit-concat ssh flagged (RD17-04)',
         decision_font_issues(
             "txt(d, 0, 0, %r %r, SB(14), WARN)"
             % (SSH_LINE[:40], SSH_LINE[40:])), True),
        ('decision font parenthesised 16 clean (RD17-04)',
         decision_font_issues(
             "txt(d, 0, 0, 'DISPLAY ONLY', (SB(16)), WARN)"), False),
        ('decision font keyword 16 clean (RD17-04)',
         decision_font_issues(
             "txt(d, 0, 0, 'DISPLAY ONLY', font=SB(16))"), False),
        ('font floor spaced helper flagged (RD17-04)',
         font_floor_issues('SB( 13 )'), True),
        ('ssh dead-code draw flagged (RC16-02)',
         ssh_unlock_issues(
             source_text=SSH_LINE * 3,
             source_texts={
                 'render6.py': 'def inst_inventory():\n    txt(d, 0, 0, %r)\n'
                               'def inst_backup():\n    txt(d, 0, 0, %r)\n'
                               % (SSH_LINE, SSH_LINE),
                 'render7.py': 'def installer_states():\n'
                               '    if False:\n        txt(d, 0, 0, %r)\n' % SSH_LINE,
                 'render_day.py':
                     "('14-installer-inventory', "
                     "render6.inst_inventory, (1280, 800)),\n"
                     "('16-installer-backup', "
                     "render6.inst_backup, (1280, 800)),\n"}),
         True),
        ('hero dead-code caption flagged (RC16-02)',
         hero_lci_issues(source_texts={
             'render6.py': 'def ob_welcome():\n    hero_art.art_short()\n'
                           '    hero_art.footer_caption()\n'
                           'def ob_done():\n    if False:\n'
                           '        hero_art.art_short()\n'
                           '    hero_art.footer_caption()\n'}),
         True),
        # RC16-01: dated phase-history line exempt, current not
        ('phase-history version exempt (RC16-01)',
         superseded_version_issues(
             {'version': '9.3.17-rc1'},
             {'doc': 'Phase 15 INTEGRATION historical, '
                     'relabelled since: then 9.3.12-rc1\n'
                     'Bundle 9.3.17-rc1'}), False),
        ('current stale version still flagged (RC16-01)',
         superseded_version_issues(
             {'version': '9.3.17-rc1'},
             {'doc': 'Bundle 9.3.12-rc1 current'}), True),
        # RD17-02: exemption is clause-scoped, not whole-line
        ('phase-history mega-line stale clause flagged (RD17-02)',
         superseded_version_issues(
             {'version': '9.3.17-rc1'},
             {'doc': 'Phase 14 INTEGRATION historical: shipped '
                     '9.3.11-rc1, relabelled since; '
                     'Bundle 9.3.12-rc1 current'}), True),
        ('phase-history clause + current clean (RD17-02)',
         superseded_version_issues(
             {'version': '9.3.17-rc1'},
             {'doc': 'Phase 14 INTEGRATION historical: shipped '
                     '9.3.11-rc1, relabelled since; '
                     'Bundle 9.3.17-rc1 current'}), False),
        ('phase-history stale after period flagged (RD17-02)',
         superseded_version_issues(
             {'version': '9.3.17-rc1'},
             {'doc': 'Phase 15 INTEGRATION historical, '
                     'relabelled since. Bundle 9.3.12-rc1'}), True),
        # RC15-02: location pins (synthetic per-file sources)
        ('ssh location pins clean (RC15-02)',
         ssh_unlock_issues(
             source_text=SSH_LINE * 3,
             source_texts={
                 'render6.py': 'def inst_inventory():\n    txt(d, 0, 0, %r)\n'
                               'def inst_backup():\n    txt(d, 0, 0, %r)\n'
                               % (SSH_LINE, SSH_LINE),
                 'render7.py': 'def installer_states():\n'
                               '    txt(d, 0, 0, %r)\n' % SSH_LINE,
                 'render_day.py':
                     "('14-installer-inventory', "
                     "render6.inst_inventory, (1280, 800)),\n"
                     "('16-installer-backup', "
                     "render6.inst_backup, (1280, 800)),\n"}),
         False),
        ('ssh nocar deleted + duplicated elsewhere flagged '
         '(RC15-02)',
         ssh_unlock_issues(
             source_text=SSH_LINE * 3,
             source_texts={
                 'render6.py': 'def inst_inventory():\n    txt(d, 0, 0, %r)\n'
                               'def inst_backup():\n    txt(d, 0, 0, %r)\n'
                               % (SSH_LINE, SSH_LINE),
                 'render7.py': 'def installer_states():\n'
                               '    pass\n# %s\n' % SSH_LINE,
                 'render_day.py':
                     "('14-installer-inventory', "
                     "render6.inst_inventory, (1280, 800)),\n"
                     "('16-installer-backup', "
                     "render6.inst_backup, (1280, 800)),\n"}),
         True),
        ('hero day location pins clean (RC15-02)',
         hero_lci_issues(source_texts={
             'render7.py': 'def launcher_day():\n'
                           '    hero_art.eyebrow()\n'
                           '    hero_art.caption()\n',
             'render_states11.py': 'def strobe_ready():\n'
                                   '    strobe_art(im, d)\n',
             'render3.py': 'def strobe_art(im, d):\n'
                           '    hero_art.caption()\n'
                           'def strobe():\n'
                           '    strobe_art(im, d)\n',
             'render6.py': 'def ob_welcome():\n'
                           '    hero_art.art_short()\n'
                           '    hero_art.footer_caption()\n'
                           'def ob_done():\n'
                           '    hero_art.art_short()\n'
                           '    hero_art.footer_caption()\n',
             'render_day.py':
                 "('11-strobe', render3.strobe, (1440, 540)),\n"
                 "('21-onboard-welcome', render6.ob_welcome, "
                 "(1440, 540)),\n"
                 "('25-onboard-done', render6.ob_done, "
                 "(1440, 540)),\n"}),
         False),
        ('hero day caption dropped from ob_done flagged '
         '(RC15-02)',
         hero_lci_issues(source_texts={
             'render7.py': 'def launcher_day():\n'
                           '    hero_art.eyebrow()\n'
                           '    hero_art.caption()\n',
             'render_states11.py': 'def strobe_ready():\n'
                                   '    strobe_art(im, d)\n',
             'render3.py': 'def strobe_art(im, d):\n'
                           '    hero_art.caption()\n'
                           'def strobe():\n'
                           '    strobe_art(im, d)\n',
             'render6.py': 'def ob_welcome():\n'
                           '    hero_art.art_short()\n'
                           '    hero_art.footer_caption()\n'
                           'def ob_done():\n'
                           '    pass\n'
                           '# hero_art.art_short '
                           'hero_art.footer_caption\n',
             'render_day.py':
                 "('11-strobe', render3.strobe, (1440, 540)),\n"
                 "('21-onboard-welcome', render6.ob_welcome, "
                 "(1440, 540)),\n"
                 "('25-onboard-done', render6.ob_done, "
                 "(1440, 540)),\n"}),
         True),
        # RC15-03: installer day tag geometry
        ('installer day tag y660 clean (RC15-03)',
         installer_day_tag_issues(
             "d.text((356, 660), 'Day concept x')"), False),
        ('installer day tag y666 flagged (RC15-03)',
         installer_day_tag_issues(
             "d.text((356, 666), 'Day concept x')"), True),
    ]
    for label, iss, want_bad in p11_cases:
        good = bool(iss) == want_bad
        ok = ok and good
        lines.append(f'- {label}: {"; ".join(iss[:2]) or "no issues"}'
                     f' | {"PASS" if good else "FAIL"}')
    for label, targets, want_ov, want_gap in cases:
        ov, gaps = pair_issues(targets)
        good = bool(ov) == want_ov and bool(gaps) == want_gap
        ok = ok and good
        detail = '; '.join(ov + gaps) or 'no issues'
        lines.append(f'- {label}: {detail} | {"PASS" if good else "FAIL"}')
    return lines, ok

def main():
    if '--self-test' in sys.argv:
        lines, ok = self_test()
        print('## Self-test (negative: bad geometry must be flagged)')
        print('\n'.join(lines))
        print('\nRESULT:', 'SELF-TEST PASS' if ok else 'SELF-TEST FAIL')
        return 0 if ok else 1

    fails = []
    print('## Touch targets (design zone x180..1140, not proven; '
          'proven key row x316..1124)')
    touch_pass = 0
    for screen, targets in TARGETS.items():
        small = [f'{n} {r[2]-r[0]}x{r[3]-r[1]}' for n, r, k in targets
                 if r[2] - r[0] < MIN_T or r[3] - r[1] < (MIN_PRIMARY if k == 'primary' else MIN_T)]
        zone = [f'{n} x{r[0]}..{r[2]}' for n, r, k in targets if r[0] < DESIGN_X0 or r[2] > DESIGN_X1]
        overlaps, gaps = pair_issues(targets)
        bad = bool(small or overlaps or gaps or zone)
        if bad:
            fails.append(screen)
        else:
            touch_pass += 1
        print(f'- {screen}: {len(targets)} targets, min '
              f'{min(r[2]-r[0] for _, r, _ in targets)}x{min(r[3]-r[1] for _, r, _ in targets)}'
              f' | undersize: {small or "none"} | overlaps: {overlaps or "none"}'
              f' | tight gaps: {gaps or "none"}'
              f' | outside design zone x{DESIGN_X0}..{DESIGN_X1}: {zone or "none"}'
              f' | {"FAIL" if bad else "PASS"}')

    print('\n## Installer click/touch targets (1280x800, >=64, primary >=72,'
          ' gaps >=10, inside 32px window margin)')
    inst_pass = 0
    for screen, targets in INSTALLER_TARGETS.items():
        small = [f'{n} {r[2]-r[0]}x{r[3]-r[1]}' for n, r, k in targets
                 if r[2]-r[0] < 64 or r[3]-r[1] < (72 if k == 'primary' else 64)]
        zone = [f'{n} x{r[0]}..{r[2]} y{r[1]}..{r[3]}' for n, r, k in targets
                if r[0] < 32 or r[2] > INSTALLER_W-32 or r[1] < 32 or r[3] > INSTALLER_H-32]
        overlaps, gaps = pair_issues(targets)
        bad = bool(small or overlaps or gaps or zone)
        if bad: fails.append(screen)
        else: inst_pass += 1
        print(f'- {screen}: {len(targets)} targets, min '
              f'{min(r[2]-r[0] for _, r, _ in targets)}x{min(r[3]-r[1] for _, r, _ in targets)}'
              f' | undersize: {small or "none"} | overlaps: {overlaps or "none"}'
              f' | tight gaps: {gaps or "none"} | outside margin: {zone or "none"}'
              f' | {"FAIL" if bad else "PASS"}')

    _all_hu = [t for ts in TARGETS.values() for t in ts]
    _floor_h = sum(1 for n, r, k in _all_hu if r[3] - r[1] == MIN_T)
    _floor_p = sum(1 for n, r, k in _all_hu
                   if k == 'primary' and r[3] - r[1] == MIN_PRIMARY)
    print(f'- floor margin: {_floor_h} HU targets exactly {MIN_T}px tall, '
          f'{_floor_p} primaries exactly {MIN_PRIMARY}px '
          f'(03 grid 96x76/10px gaps is the thinnest, C-17)')
    _outside_keyrow = sum(1 for _n, _r, _k in _all_hu
                          if _r[0] < KEYROW_X0 or _r[2] > KEYROW_X1)
    print(f'- proven key row x{KEYROW_X0}..{KEYROW_X1}: '
          f'{_outside_keyrow}/{len(_all_hu)} HU targets extend outside '
          f'it (design zone is inferred, touch beyond key row '
          f'UNVERIFIED, C12-02)')
    for _iss in touch_exposure_issues():
        fails.append(_iss)
        print(f'- touch exposure pin: {_iss} | FAIL')

    # Phase 13: hit-slop + touch/controller parity census (HU only;
    # installer is a desktop mouse surface, no slop model).
    print('\n## Hit slop + touch/controller parity (Phase 13, '
          'touch beyond key row UNVERIFIED)')
    hit_pass = parity_pass = 0
    _eff_floor = 0
    for screen, targets in TARGETS.items():
        hits = hit_targets(targets)
        h_iss = hit_issues(targets, hits)
        p_iss = parity_issues(screen, targets, FOCUS[screen], hits)
        hit_pass += not h_iss
        parity_pass += not p_iss
        if h_iss:
            fails.append(screen + ' hit-slop')
        if p_iss:
            fails.append(screen + ' parity')
        _eff_floor += sum(1 for _n, r, _k in hits
                          if r[3] - r[1] <= MIN_T)
        print(f'- {screen}: {len(targets)} targets, effective min '
              f"{min(r[2]-r[0] for _n, r, _k in hits)}x"
              f"{min(r[3]-r[1] for _n, r, _k in hits)} "
              f'| hit {"; ".join(h_iss) or "PASS"} '
              f'| parity {"; ".join(p_iss) or "PASS"}')
    print(f'- effective floor: {_eff_floor} HU hit rects <= {MIN_T}px '
          f'tall (visible floor targets get +{HIT_SLOP}px slop/side, '
          'clamped; controller is the fallback, capture on first '
          'install decides touch truth)')

    print('\n## Dimensions (final PNGs in design/, exact pixels)')
    design_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    dim_pass = 0
    for stem, want in SCREEN_FILES.items():
        path = os.path.join(design_dir, stem + '.png')
        got = None
        if os.path.exists(path):
            with open(path, 'rb') as fh:
                head = fh.read(24)
            if head[:8] == bytes([137,80,78,71,13,10,26,10]):
                got = struct.unpack('>II', head[16:24])
        ok = got == want
        dim_pass += ok
        if not ok: fails.append(stem + ' dims')
        print(f'- {stem}.png: {got} want {want} | {"PASS" if ok else "FAIL"}')

    print('\n## Contrast (WCAG, body >=4.5:1, large >=3:1)')
    worst = []
    for label, fg, bg, cls in TEXT_PAIRS:
        r = ratio(fg, bg); need = 4.5 if cls == 'body' else 3.0
        worst.append((r, label, need))
        if r < need:
            fails.append(label)
    contrast_pass = 0
    for r, label, need in sorted(worst):
        contrast_pass += r >= need
        print(f'- {label}: {r:.2f}:1 (need {need}) {"PASS" if r >= need else "FAIL"}')
    for _iss in contrast_margin_issues(TEXT_PAIRS):
        fails.append(_iss)
        print(f'- contrast margin (Phase 20): {_iss} | FAIL')

    print('\n## Focus order (completeness, no traps, touch parity)')
    focus_pass = 0
    all_targets = dict(TARGETS); all_targets.update(INSTALLER_TARGETS)
    for screen in sorted(set(all_targets) | set(FOCUS)):
        if screen not in FOCUS or screen not in all_targets:
            fails.append(screen + ' focus')
            print(f'- {screen}: missing focus spec or targets | FAIL')
            continue
        iss = focus_issues(screen, all_targets[screen], FOCUS[screen])
        got_order = [n for n, _, _ in all_targets[screen]]
        if got_order != spatial_order(all_targets[screen]):
            iss.append(f'target order {got_order} != spatial '
                       f'{spatial_order(all_targets[screen])}')
        focus_pass += not iss
        if iss: fails.append(screen + ' focus')
        print(f"- {screen}: {len(FOCUS[screen]['order'])} focusable, "
              f"default {FOCUS[screen]['default']!r}, "
              f"disabled {sorted(FOCUS[screen]['disabled']) or 'none'}, "
              f"BACK -> {FOCUS[screen]['back']} | "
              f"{'; '.join(iss) if iss else 'PASS'}")

    print('\n## State-variant focus (25 screens x 5 states = 125 cells:'
          ' 99 focus, 6 redirect, 20 N/A)')
    sf_lines, sf_counts, sf_issues = state_focus_issues()
    print('\n'.join(sf_lines))
    for iss in sf_issues:
        fails.append(iss)
    print(f"- census: {sf_counts} want {STATE_CENSUS} | "
          f"{'FAIL ' + '; '.join(sf_issues) if sf_issues else 'PASS'}")

    print('\n## Contrast, day palette (WCAG, body >=4.5:1, large >=3:1)')
    day_pass = 0
    for r, label, cls in sorted(
            (ratio(fg, bg), label, cls) for label, fg, bg, cls
            in DAY_TEXT_PAIRS):
        need = 4.5 if cls == 'body' else 3.0
        day_pass += r >= need
        if r < need: fails.append(label)
        print(f'- {label}: {r:.2f}:1 (need {need}) '
              f'{"PASS" if r >= need else "FAIL"}')
    for _iss in contrast_margin_issues(DAY_TEXT_PAIRS):
        fails.append(_iss)
        print(f'- day contrast margin (Phase 20): {_iss} | FAIL')

    print('\n## Dimensions (Phase 5 state renders in design/states/)')
    state_pass = 0
    for stem, want in STATE_FILES.items():
        path = os.path.join(design_dir, stem + '.png')
        got = None
        if os.path.exists(path):
            with open(path, 'rb') as fh:
                head = fh.read(24)
            if head[:8] == bytes([137,80,78,71,13,10,26,10]):
                got = struct.unpack('>II', head[16:24])
        ok = got == want
        state_pass += ok
        if not ok: fails.append(stem + ' dims')
        print(f'- {stem}.png: {got} want {want} | {"PASS" if ok else "FAIL"}')

    print('\n## Day hero band (opaque paint regression, sampled pixels)')
    from PIL import Image
    # Phase 13 perf: decode each PNG once and share it across the
    # band / focus-pixel / primary-fill sections (was 102 opens +
    # converts for 50 files). Same pixels, same thresholds.
    _img_cache = {}
    def _load_rgb(path):
        im = _img_cache.get(path)
        if im is None:
            raw = Image.open(path)
            im = raw if raw.mode == 'RGB' else raw.convert('RGB')
            im.load()
            _img_cache[path] = im
        return im
    def _band_mean(rel):
        im = _load_rgb(os.path.join(design_dir, rel))
        px = [im.getpixel((x, y)) for x in range(300, 501, 10)
              for y in range(285, 306, 5)]
        return tuple(round(sum(c[i] for c in px) / len(px))
                     for i in range(3))
    day_band = _band_mean('states/01-launcher-day.png')
    night_band = _band_mean('01-launcher.png')
    hb_issues = band_issues(day_band, night_band)
    if hb_issues:
        fails.append('day hero band')
    print(f'- door band x300..500 y285..305 mean RGB day {day_band} '
          f'night {night_band} | '
          f"{'; '.join(hb_issues) if hb_issues else 'PASS'}")

    print('\n## Grid completeness (03/06 36-cell grid vs registry)')
    import render2 as _r2
    _reg = None
    _regp = os.path.join(design_dir, '..', 'docs', 'f90-ecu-registry.json')
    if os.path.exists(_regp):
        with open(_regp) as fh:
            _reg = json.load(fh)
    grid_iss = grid_issues(_r2.ECUS, TARGETS['03-fullscan'], _reg)
    if grid_iss:
        fails.append('grid completeness')
    print(f'- 36 labels/cells 9x4 96x76 pitch 106x86, registry 36 '
          f'addresses incl 0x12/0x13/0x5D | '
          f'{"; ".join(grid_iss) if grid_iss else "PASS"}')

    print('\n## Focus ring rendered (sampled pixels, night + day)')
    fp_pass = fp_total = 0
    for mode, accent, outline in (
            ('night', (63, 169, 245), (244, 247, 251)),
            ('day', (0, 84, 168), (13, 22, 36))):
        for screen, targets in all_targets.items():
            stem = ('12-service-tools' if screen == '12-service'
                    else screen)
            path = os.path.join(
                design_dir, stem + '.png' if mode == 'night'
                else os.path.join('states', stem + '-day.png'))
            fp_total += 1
            if not os.path.exists(path):
                fails.append(f'{screen} {mode} focus-pixel missing')
                print(f'- {screen} {mode}: missing render | FAIL')
                continue
            im = _load_rgb(path)
            # 17 Cancel safely is an unfilled escape button (accent
            # ring). Phase 12: only installer primaries are filled;
            # HU/onboarding primaries are dark + spine (accent ring).
            filled = screen[:2] in ('14','15','16','18','19','20')
            rendered = [n for n, r, k in targets
                        if focus_rendered(k, ring_counts(
                            im, r, accent, outline), filled)]
            ok = rendered == [FOCUS[screen]['default']]
            fp_pass += ok
            if not ok:
                fails.append(f'{screen} {mode} focus-pixel')
            print(f'- {screen} {mode}: rendered focus {rendered} '
                  f'want [{FOCUS[screen]["default"]!r}] | '
                  f'{"PASS" if ok else "FAIL"}')

    print('\n## Primary-fill truth + installer step rail (Phase 12)')
    pf_pass = pf_total = 0
    for mode, accent, ok_col in (
            ('night', (63, 169, 245), (53, 217, 154)),
            ('day', (0, 84, 168), (0, 100, 60))):
        for screen, targets in all_targets.items():
            stem = ('12-service-tools' if screen == '12-service'
                    else screen)
            path = os.path.join(
                design_dir, stem + '.png' if mode == 'night'
                else os.path.join('states', stem + '-day.png'))
            if not os.path.exists(path):
                continue
            im = _load_rgb(path)
            for n, r, k in targets:
                if k != 'primary':
                    continue
                pf_total += 1
                iss = fill_issues(screen, n,
                                  fill_fraction(im, r, accent))
                pf_pass += not iss
                if iss:
                    fails.append(f'{screen} {mode} primary-fill')
                    print(f'- {screen} {mode} {n}: {iss[0]} | FAIL')
            if screen in INSTALLER_TARGETS:
                pf_total += 1
                cols = [im.getpixel((100, 176 + i * 80 + 16))
                        for i in range(5)]
                iss = rail_green_issues(screen, cols, ok_col)
                pf_pass += not iss
                if iss:
                    fails.append(f'{screen} {mode} step-rail')
                    print(f'- {screen} {mode}: {iss[0]} | FAIL')
    # C13-02: rendered state variants sampled too (was base only;
    # 17-error Restore was blue-filled outside the guard).
    for stem, name, rect, want in STATE_FILL_TARGETS:
        path = os.path.join(design_dir, stem + '.png')
        pf_total += 1
        if not os.path.exists(path):
            fails.append(f'{stem} state primary-fill missing')
            print(f'- {stem} {name}: missing render | FAIL')
            continue
        iss = fill_issues(stem, name,
                          fill_fraction(_load_rgb(path), rect,
                                        (63, 169, 245)),
                          want=want)
        pf_pass += not iss
        if iss:
            fails.append(f'{stem} state primary-fill')
            print(f'- {stem} {name}: {iss[0]} | FAIL')
    print(f'- primary-fill/rail {pf_pass}/{pf_total} '
          f'(HU dark+spine, installer filled except safety '
          f'exceptions, Restore never filled incl. states, '
          f'rail never green) | '
          f'{"PASS" if pf_pass == pf_total else "FAIL"}')

    print('\n## Terminology/allocation + delivery gallery (Phase 7)')
    _gallery_text = ''
    _gp = os.path.join(design_dir, 'GALLERY.md')
    if os.path.exists(_gp):
        with open(_gp) as fh:
            _gallery_text = fh.read()
    _gallery_dims = None
    _sp = os.path.join(design_dir, 'gallery-contact-sheet.png')
    if os.path.exists(_sp):
        with open(_sp, 'rb') as fh:
            _head = fh.read(24)
        if _head[:8] == bytes([137,80,78,71,13,10,26,10]):
            _gallery_dims = struct.unpack('>II', _head[16:24])
    _doc_texts = {}
    for _dn in ('DESIGN.md', 'SCREEN-SPECS.md', 'BINDING-CONTRACTS.md',
                'GALLERY.md', 'phase13-ui.md'):
        _dp = os.path.join(design_dir, _dn)
        if os.path.exists(_dp):
            with open(_dp) as fh:
                _t = fh.read()
            # Whole file held to current truth (C11-04): stale prose
            # in an old phase section still misleads an implementer,
            # so phase sections are corrected/superseded in place.
            _doc_texts[_dn] = _t
        elif _dn == 'phase13-ui.md':
            _doc_texts[_dn] = ''  # missing Phase 13 doc must FAIL
    _src_text = ''
    _src_texts = {}
    for _rn in ('render2.py', 'render3.py', 'render4.py', 'render5.py',
                'render6.py', 'render7.py', 'render_day.py',
                'render_states11.py', 'hero_art.py', 'gen_gallery.py',
                'layout.py', 'gen_screen_specs.py',
                'gen_walkthrough.py'):
        _rp = os.path.join(os.path.dirname(os.path.abspath(__file__)), _rn)
        if os.path.exists(_rp):
            with open(_rp) as fh:
                _src_texts[_rn] = fh.read()
            _src_text += _src_texts[_rn]
    _truth, _truth_issues = load_bundle_truth()
    _guide_text = ''
    _guide_path = os.path.join(design_dir, '..', 'docs', 'user-guide.md')
    if os.path.exists(_guide_path):
        with open(_guide_path) as fh:
            _guide_text = fh.read()
    _gitignore_text = None
    _gip = os.path.join(design_dir, '.gitignore')
    if os.path.exists(_gip):
        with open(_gip) as fh:
            _gitignore_text = fh.read()
    _extra_texts = {}
    for _en in PHASE14_REQUIRED:
        _ep = os.path.join(design_dir, _en)
        _extra_texts[_en] = (open(_ep).read()
                             if os.path.exists(_ep) else '')
    _legacy_texts = {}
    for _ln in ('mdeck.html', '01-launcher.html',
                '02-boost.html', '03-fullscan.html',
                '04-settings.html', 'render.py'):
        _lp = os.path.join(os.path.dirname(
            os.path.abspath(__file__)), _ln)
        # Missing legacy file must FAIL, not silently
        # drop out of the scan (empty text has no label).
        _legacy_texts[_ln] = (open(_lp).read()
                              if os.path.exists(_lp) else '')
    term_issues = terminology_issues(gallery_text=_gallery_text,
                                     gallery_dims=_gallery_dims,
                                     doc_texts=_doc_texts,
                                     source_text=_src_text,
                                     truth=_truth, guide_text=_guide_text,
                                     gitignore_text=_gitignore_text,
                                     extra_texts=_extra_texts,
                                     source_texts=_src_texts,
                                     legacy_texts=_legacy_texts)
    term_issues = list(_truth_issues) + term_issues
    _pm_path = os.path.join(design_dir, 'payload-resources',
                            'manifest.json')
    try:
        with open(_pm_path) as fh:
            _pm = json.load(fh)
        _blobs = {}
        for _f in _pm.get('files', []):
            _fp = os.path.join(design_dir, 'payload-resources',
                               _f.get('path', ''))
            if os.path.exists(_fp):
                with open(_fp, 'rb') as fh:
                    _blobs[_f['path']] = fh.read()
        term_issues += payload_manifest_issues(_pm, _blobs)
    except Exception as _e:
        term_issues.append(f'payload-resources manifest unreadable: {_e}')
    font_iss = font_floor_issues(_src_text)
    if font_iss:
        fails.append('font floor')
    print(f'- font floor >=14px, decision points >=15px (C12-05; '
          f'contrast pairs are palette arithmetic, not legibility) | '
          f'{"; ".join(font_iss) if font_iss else "PASS"}')
    if _truth:
        print(f"- bundle truth (runtime manifest): {_truth['version']} "
              f"family {_truth['family']}, slim {_truth['slim_bytes']:,} B "
              f"({_truth['slim_mb']}), full {_truth['full_bytes']:,} B "
              f"({_truth['full_mb']}), default {_truth['default_mb']} "
              f"({ _truth['default_files']} files, "
              f"slim {_truth['slim_entries']} / full "
              f"{_truth['full_entries']} entries), personal-only "
              f"{_truth['personal_only']}, gateway-auto "
              f"{_truth['gateway_auto']}, seed shipped "
              f"{_truth['seed_shipped']}, strobe "
              f"{_truth['strobe_menu']!r} gates OFF "
              f"{_truth['strobe_gates_off']}")
    if term_issues:
        fails.append('terminology/gallery')
    print(f'- 25 screens indexed, sheet {_gallery_dims} want '
          f'{GALLERY_DIMS}, allocation terms checked | '
          f'{"; ".join(term_issues) if term_issues else "PASS"}')

    print('\n## Bundle rail pixels vs runtime truth (C13-01, OCR-free)')
    _rail_images = {}
    for _stem in BUNDLE_RAIL_IMAGES:
        _path = os.path.join(design_dir, _stem + '.png')
        if os.path.exists(_path):
            _rail_images[_stem] = _load_rgb(_path)
    rail_iss = bundle_rail_issues(_truth, _rail_images)
    rail_pass = len(BUNDLE_RAIL_IMAGES) - len(rail_iss)
    if rail_iss:
        fails.append('bundle rail pixels')
    print(f'- bundle-rail {rail_pass}/{len(BUNDLE_RAIL_IMAGES)} '
          f'(installer base+state rails pixel-match '
          f"{_truth['version'] if _truth else 'no truth'} reference; "
          f'stale render = glyph diff) | '
          f'{"; ".join(rail_iss) if rail_iss else "PASS"}')

    print('\n## Word counts (HU 18 + installer 7 screens, adversarial: fewer words)')
    for s, w in list(WORDS.items()) + list(INSTALLER_WORDS.items()):
        print(f'- {s}: {len(w.split())} words')

    print('\n## Self-test (negative: bad geometry must be flagged)')
    lines, ok = self_test()
    print('\n'.join(lines))
    if not ok:
        fails.append('self-test')

    print(f'\nRESULT: {"FAIL " + str(fails) if fails else "ALL CHECKS PASS"}'
          f' (HU touch {touch_pass}/{len(TARGETS)},'
          f' installer {inst_pass}/{len(INSTALLER_TARGETS)},'
          f' dims {dim_pass}/{len(SCREEN_FILES)},'
          f' contrast {contrast_pass}/{len(TEXT_PAIRS)},'
          f' focus {focus_pass}/{len(FOCUS)},'
          f" state focus {sf_counts['focus']}/{STATE_CENSUS['focus']}"
          f" (+{sf_counts['redirect']} redirect, {sf_counts['na']} N/A"
          f" = {sum(sf_counts.values())}),"
          f' hero band {"FAIL" if hb_issues else "PASS"},'
          f' day contrast {day_pass}/{len(DAY_TEXT_PAIRS)},'
          f' state dims {state_pass}/{len(STATE_FILES)},'
          f' terminology/gallery {"FAIL" if term_issues else "PASS"},'
          f' hit-slop {hit_pass}/{len(TARGETS)},'
          f' parity {parity_pass}/{len(TARGETS)},'
          f' grid {"FAIL" if grid_iss else "PASS"},'
          f' focus-pixel {fp_pass}/{fp_total},'
          f' primary-fill/rail {pf_pass}/{pf_total},'
          f' bundle-rail {rail_pass}/{len(BUNDLE_RAIL_IMAGES)},'
          f' font-floor {"FAIL" if font_iss else "PASS"},'
          f' self-test {"PASS" if ok else "FAIL"})')
    return 1 if fails else 0

if __name__ == '__main__':
    sys.exit(main())
