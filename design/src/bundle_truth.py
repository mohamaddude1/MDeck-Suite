#!/usr/bin/env python3
"""Bundle truth for UI checker/gallery: read at runtime from the actual
dist bundles, never hard-coded (Phase 10 FIX2, audit C-16).

Discovers framework/installable-routes/dist/mdeck-suite-*.zip, picks the
highest version that ships BOTH slim and full variants, and reads each
zip's bundle-manifest.json. Screens show the version generically
(e.g. '9.3.x') plus rounded sizes, so a patch bump (9.3.0 -> 9.3.1)
does not stale them; the checker derives the family, sizes, menu text,
personal-only set, gateway-auto exceptions and exact-36 seed state from
the manifest and fails if screens/gallery/guide no longer match.
"""
import glob, json, os, re, zipfile

DIST = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                    '..', '..', 'framework', 'installable-routes', 'dist')
_NAME = re.compile(r'^mdeck-suite-(\d+)\.(\d+)\.(\d+)(?:-rc(\d+))?'
                   r'(-slim)?\.zip$')


def mb(nbytes):
    """Decimal MB, 1dp -- the rounding screens/guide/gallery use."""
    return f'{nbytes / 1e6:.1f} MB'


# Phase 13: reference-only hero lineart must never appear in a
# bundle entry name (design-only; checker hero_bundle_issues).
_HERO_BANNED = ('hero-src', 'hero-art', 'pngwing', 'lineart',
                'mtools-picture-hero', 'mstrobe-59000-hero')

def _manifest_and_entries(zip_path):
    # One open per zip (was two: manifest + namelist).
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        manifest = json.loads(z.read('bundle-manifest.json'))
    hero = [n for n in names
            if any(b in n.lower() for b in _HERO_BANNED)]
    return manifest, len(names), hero


def load_bundle_truth(dist=DIST):
    """Return (truth_dict, issues). truth is None if no slim+full pair."""
    issues = []
    by_version = {}
    for path in glob.glob(os.path.join(dist, 'mdeck-suite-*.zip')):
        m = _NAME.match(os.path.basename(path))
        if not m:
            continue
        ver = tuple(int(x) for x in m.groups()[:3]) + (int(m.group(4) or 0),)
        variant = 'slim' if m.group(5) else 'full'
        by_version.setdefault(ver, {})[variant] = path
    pairs = [v for v, d in by_version.items() if {'slim', 'full'} <= set(d)]
    if not pairs:
        return None, [f'no slim+full bundle pair in {dist} '
                      f'(found {sorted(by_version)})']
    ver = max(pairs)
    paths = by_version[ver]
    version = f'{ver[0]}.{ver[1]}.{ver[2]}' + (f'-rc{ver[3]}' if ver[3] else '')
    slim_m, slim_n, slim_hero = _manifest_and_entries(paths['slim'])
    full_m, full_n, full_hero = _manifest_and_entries(paths['full'])
    for variant, man in (('slim', slim_m), ('full', full_m)):
        if man.get('variant') != variant:
            issues.append(f'{variant} manifest variant={man.get("variant")!r}')
        if version not in man.get('bundle', ''):
            issues.append(f'{variant} manifest bundle={man.get("bundle")!r} '
                          f'!= filename version {version}')
    if slim_m.get('groups') != ['apps']:
        issues.append(f"slim groups {slim_m.get('groups')} != ['apps'] "
                      '(slim must be default-only, no personal/GPL payload)')
    apps = full_m['apps']
    default = [a for a in apps if a['group'] == 'apps']
    slim_default = [a for a in slim_m['apps'] if a['group'] == 'apps']
    # Byte-exact slim/full defaults may differ (9.3.1 image-zip
    # repacks); UI truth is connectors/menu/rounded sizes, which must
    # agree or screens would need variant-specific labels.
    if [(a['connector'], a['menu_text'], mb(a['bytes']))
            for a in default] != \
       [(a['connector'], a['menu_text'], mb(a['bytes']))
            for a in slim_default]:
        issues.append('slim/full default sets differ (connector/menu/size)')
    by_conn = {}
    for a in apps:
        by_conn.setdefault(a['connector'], []).append(a)
    personal = sorted({a['connector'] for a in apps
                       if a.get('redistribution') == 'personal-only'})
    if any(a.get('redistribution') == 'personal-only'
           for a in slim_m['apps']):
        issues.append('slim contains personal-only apps')
    gateway_auto = sorted({a['folder'] for a in apps
                           if a.get('gateway_mode') == 'auto-discovery'})
    fault = by_conn.get(264, [{}])[0]
    strobe = by_conn.get(265, [{}])[0]
    truth = {
        'version': version,
        'family': f'{ver[0]}.{ver[1]}.x',
        'slim_zip': os.path.basename(paths['slim']),
        'full_zip': os.path.basename(paths['full']),
        'slim_bytes': os.path.getsize(paths['slim']),
        'full_bytes': os.path.getsize(paths['full']),
        'slim_mb': mb(os.path.getsize(paths['slim'])),
        'full_mb': mb(os.path.getsize(paths['full'])),
        'default_mb': mb(sum(a['bytes'] for a in default)),
        'default_files': sum(len(a['files']) for a in default),
        'slim_entries': slim_n,
        'full_entries': full_n,
        'hero_entries': slim_hero + full_hero,
        'default_apps': [(a['connector'], a['menu_text'], a['folder'],
                          mb(a['bytes'])) for a in default],
        'airplay_mb': mb(by_conn[271][0]['bytes']) if 271 in by_conn else None,
        'tune_mbs': [mb(a['bytes']) for a in by_conn.get(272, [])],
        'launcher_mb': mb(by_conn[274][0]['bytes']) if 274 in by_conn else None,
        'extras': {c: mb(by_conn[c][0]['bytes'])
                   for c in (105, 112, 118) if c in by_conn},
        'personal_only': personal,
        'gateway_auto': gateway_auto,
        'seed_shipped': ('units.prefs' in fault.get('files', [])
                         and 'exact-36' in fault.get('note', '')),
        'strobe_menu': strobe.get('menu_text'),
        'strobe_gates_off': 'gates OFF' in strobe.get('note', ''),
        'updates_absent': any(m.get('connector') == 273
                              for m in full_m.get('missing', [])),
        'groups': full_m.get('groups'),
    }
    return truth, issues


if __name__ == '__main__':
    truth, issues = load_bundle_truth()
    print(json.dumps(truth, indent=1))
    print('issues:', issues or 'none')
