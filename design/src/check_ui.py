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
import itertools, json, re, sys
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from layout import (TARGETS, TEXT_PAIRS, WORDS, DESIGN_X0, DESIGN_X1,
                    KEYROW_X0, KEYROW_X1, MIN_T,
                    MIN_PRIMARY, MIN_GAP, INSTALLER_TARGETS, INSTALLER_WORDS,
                    INSTALLER_W, INSTALLER_H, SCREEN_FILES, FOCUS,
                    DAY_TEXT_PAIRS, STATE_FILES, STATES, STATE_FOCUS,
                    NEVER_DEFAULT, STATE_NEVER_DEFAULT, STATE_WORDS)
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
                   # FIX2: pre-9.3 bundle truth is stale everywhere
                   '9.2.1', '19.4 MB', '67.5 MB', 'seed next bundle',
                   'seed possible', 'learned-skip', 'units.prefs not in',
                   'exact-36 seed possible',
                   # Phase 12 fix2: proven-zone overclaim, AA-managed
                   # implication, live-looking mock claims
                   'proven x180', 'proven zone', 'proven touch zone',
                   'Android Auto Connected', 'Runs alongside',
                   'runs alongside', 'verify Android Auto',
                   'Your current apps still work', '9.3.3',
                   'Snapshot · 2 min ago', 'asks to confirm first')
REQUIRED_WORDS = {
    '01-launcher': ('illustration likeness unverified', 'Gauges',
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
                    'not AA sender', 'Tools 266',
                    'Tools-owned apps', 'Day night switch concept'),
    '07-fault-detail': ('Save snapshot', 'extra 105', 'Example codes'),
    '08-boost-warning': ('Example', 'UNVERIFIED', 'single-bank'),
    '09-diagnostics-busy': ('No queue', 'Retry later',
                            'Foreign NBT-AAD via NBTApps',
                            'Detection only'),
    '10-launch': ('0-100 km/h', '100-200 km/h', 'Example times'),
    '11-strobe': ('Strobe (parked only) 265', 'gates OFF',
                  'menu says parked only'),
    '12-service': ('Home Service', 'extra 105', 'example state'),
    '13-updates': ('273 reserved', 'slim/full',
                   'Last check never', 'Channel None in v1',
                   'explains installs nothing'),
    '21-onboard-welcome': ('Back exits guide', 'exact-36 seed shipped',
                           'Strobe (parked only)',
                           'right bank 0x12 only', 'gates OFF',
                           'not in bundle',
                           'illustration likeness unverified'),
    '22-onboard-touch': ('touch UNVERIFIED', 'design zone x180',
                         'proven key row x316',
                         'controller is the proven'),
    '23-onboard-scan': ('exact-36 seed shipped', 'units.prefs',
                        'extra 105 personal-only'),
    '24-onboard-accent': ('its own apps only', 'selected', 'focus'),
    '25-onboard-done': ('gates OFF', 'manual SSH',
                        'illustration likeness unverified'),
}
REQUIRED_STATE_WORDS = {
    'states/01-launcher-day': ('10:43', 'switch trigger TBD', 'example'),
    'states/02-boost-day': ('10:43', 'switch trigger TBD', 'example'),
    'states/03-fullscan-partial': ('20 clear', '13 not asked'),
    'states/10-launch-gate-moving': ('locked while moving', 'Back'),
    'states/12-service-busy': ('extra 105', 'wait'),
    'states/14-installer-nocar': ('No SSH answer on ENET', 'Never guess'),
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
                   'CLI prints diff', 'no GUI')
# Semantic requirements only: version/sizes/menu/personal/gateway/seed
# values are derived from bundle-manifest.json at runtime (bundle_issues),
# never hard-coded here, so a bundle bump cannot pass stale (C-16).
REQUIRED_INSTALLER = {
    '14-installer-inventory': ('installer.py CLI', 'manual SSH copy',
                               'framework hashes', 'diagbridge',
                               '.zip.sha256 sidecar', 'before extracting',
                               'Slim', 'Full', 'personal-only',
                               'No GUI USB installer'),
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
                            'no start button', 'CLI has no backup check'),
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
                       '9.2.1', '19.4 MB', '67.5 MB', 'seed next bundle',
                       'possible in the next bundle', 'learned-skip',
                       # Phase 12 fix2 current docs
                       'proven x180', 'proven zone', '9.3.3',
                       'Android Auto Connected', 'Runs alongside',
                       'runs alongside', 'verify Android Auto',
                       'Your current apps still work',
                       'asks to confirm first')

def bundle_issues(truth, words=None, installer_words=None,
                  gallery_text=None, guide_text=None, source_text=None,
                  doc_texts=None):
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
        for stale in ('9.2.1', '9.3.3', '19.4 MB', '67.5 MB',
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
    risk + bundle rail. Global floor is 14 (font_floor_issues)."""
    issues = []
    for pat, what in (
            (r"DISPLAY ONLY', ?X?B\(1[34]\)", 'DISPLAY ONLY rail'),
            (r"not tappable', ?SB\(1[34]\)", 'not-tappable rail'),
            (r"STATUS ONLY[^']*', ?SB\(1[34]\)", 'status-only line'),
            (r"sub, ?SB\(1[34]\), ?(MUT|WARN)", 'button sublabel'),
            (r"right, ?SB\(1[34]\)", 'footer truth line'),
            (r"Bundle 9\.[^']*', ?B\(1[34]\)", 'installer bundle rail')):
        if re.search(pat, source_text):
            issues.append(f'decision-point font <15px: {what} (C12-05)')
    return issues


def terminology_issues(words=None, installer_words=None,
                       gallery_text=None, gallery_dims=None,
                       doc_texts=None, state_words=None,
                       source_text=None, truth=None, guide_text=None):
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
    if source_text is not None:
        issues += mock_green_issues(source_text)
        issues += concept_button_issues(source_text)
        issues += decision_font_issues(source_text)
    if truth is not None:
        issues += bundle_issues(truth, words, installer_words,
                                gallery_text, guide_text, source_text,
                                doc_texts=doc_texts)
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
    x0, y0, x1, y1 = [int(v) for v in rect]
    a = o = 0
    for inset in range(3):
        pts = ([(x, y0 + inset) for x in range(x0 + 10, x1 - 10)] +
               [(x, y1 - 1 - inset) for x in range(x0 + 10, x1 - 10)] +
               [(x0 + inset, y) for y in range(y0 + 10, y1 - 10)] +
               [(x1 - 1 - inset, y) for y in range(y0 + 10, y1 - 10)])
        for x, y in pts:
            p = im.getpixel((x, y))
            if sum(abs(i - j) for i, j in zip(p, accent)) < 90:
                a += 1
            if sum(abs(i - j) for i, j in zip(p, outline)) < 60:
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
                r'\b(?:XB|B|SB|MD|MO)\((\d+)\)', source_text)})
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
}

def expected_fill(screen, name):
    if (screen, name) in FILL_EXCEPTIONS:
        return 'none'
    return 'filled' if screen in INSTALLER_TARGETS else 'none'

def fill_fraction(im, rect, accent):
    """Accent-close fraction of the button's top interior strip
    (above the label, clear of spine/focus ring at the edges)."""
    x0, y0, x1, y1 = [int(v) for v in rect]
    pts = [(x, y) for y in range(y0 + 6, y0 + 13)
           for x in range(x0 + 24, x1 - 24)]
    hit = sum(1 for x, y in pts
              if sum(abs(i - j) for i, j in
                     zip(im.getpixel((x, y)), accent)) < 90)
    return hit / max(1, len(pts))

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
               ' spatial reading order illustration example',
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
        ('concept button with equivalent clean',
         concept_button_issues("i_btn(d, SEC, 'Print plan', "
                               "sub='CLI prints diff · no printer')"),
         False),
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
    def _band_mean(rel):
        im = Image.open(os.path.join(design_dir, rel)).convert('RGB')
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
            ('day', (0, 94, 184), (13, 22, 36))):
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
            im = Image.open(path).convert('RGB')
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
            ('day', (0, 94, 184), (0, 100, 60))):
        for screen, targets in all_targets.items():
            stem = ('12-service-tools' if screen == '12-service'
                    else screen)
            path = os.path.join(
                design_dir, stem + '.png' if mode == 'night'
                else os.path.join('states', stem + '-day.png'))
            if not os.path.exists(path):
                continue
            im = Image.open(path).convert('RGB')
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
    print(f'- primary-fill/rail {pf_pass}/{pf_total} '
          f'(HU dark+spine, installer filled except safety '
          f'exceptions, rail never green) | '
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
                'GALLERY.md'):
        _dp = os.path.join(design_dir, _dn)
        if os.path.exists(_dp):
            with open(_dp) as fh:
                _t = fh.read()
            # Whole file held to current truth (C11-04): stale prose
            # in an old phase section still misleads an implementer,
            # so phase sections are corrected/superseded in place.
            _doc_texts[_dn] = _t
    _src_text = ''
    for _rn in ('render2.py', 'render3.py', 'render4.py', 'render5.py',
                'render6.py', 'render7.py', 'render_day.py',
                'render_states11.py'):
        _rp = os.path.join(os.path.dirname(os.path.abspath(__file__)), _rn)
        if os.path.exists(_rp):
            with open(_rp) as fh:
                _src_text += fh.read()
    _truth, _truth_issues = load_bundle_truth()
    _guide_text = ''
    _guide_path = os.path.join(design_dir, '..', 'docs', 'user-guide.md')
    if os.path.exists(_guide_path):
        with open(_guide_path) as fh:
            _guide_text = fh.read()
    term_issues = terminology_issues(gallery_text=_gallery_text,
                                     gallery_dims=_gallery_dims,
                                     doc_texts=_doc_texts,
                                     source_text=_src_text,
                                     truth=_truth, guide_text=_guide_text)
    term_issues = list(_truth_issues) + term_issues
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
          f' grid {"FAIL" if grid_iss else "PASS"},'
          f' focus-pixel {fp_pass}/{fp_total},'
          f' primary-fill/rail {pf_pass}/{pf_total},'
          f' font-floor {"FAIL" if font_iss else "PASS"},'
          f' self-test {"PASS" if ok else "FAIL"})')
    return 1 if fails else 0

if __name__ == '__main__':
    sys.exit(main())
