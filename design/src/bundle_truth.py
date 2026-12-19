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

Phase 18 Fix2 (C18-04): the manifest is no longer trusted on its own.
Each selected zip is verified against its .zip.sha256 sidecar
(hash + filename), the zip entry set must equal the manifest file
set plus bundle-manifest.json/.sha256 (no duplicates, no extras, no
missing), every manifest file's size + sha256 must match the actual
entry bytes, bundle-manifest.sha256 must hash the manifest bytes,
and every app's file list must resolve into the manifest file set
with sizes summing to the app byte count. A tampered/stale zip,
sidecar or manifest therefore fails the UI checker instead of
quietly redefining truth. Read-only: dist is never written.
"""
import glob, hashlib, json, os, re, zipfile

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

_SHA256_LINE = re.compile(r'^([0-9a-f]{64})[ \t]+\*?(.+?)\s*$')


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _sidecar_issues(variant, zip_path, zip_sha256):
    """The .zip.sha256 sidecar beside the zip must name this zip
    and carry its actual hash (C18-04)."""
    sidecar = zip_path + '.sha256'
    if not os.path.exists(sidecar):
        return [f'{variant} sidecar missing: '
                f'{os.path.basename(sidecar)} (C18-04)']
    with open(sidecar) as fh:
        lines = [ln for ln in fh.read().splitlines() if ln.strip()]
    if len(lines) != 1:
        return [f'{variant} sidecar has {len(lines)} lines, want 1 '
                f'(C18-04)']
    m = _SHA256_LINE.match(lines[0])
    if not m:
        return [f'{variant} sidecar unparseable: {lines[0]!r} '
                f'(C18-04)']
    issues = []
    if m.group(2) != os.path.basename(zip_path):
        issues.append(f'{variant} sidecar names {m.group(2)!r} != '
                      f'{os.path.basename(zip_path)!r} (C18-04)')
    if m.group(1) != zip_sha256:
        issues.append(f'{variant} sidecar hash != actual zip sha256 '
                      f'(C18-04)')
    return issues


def _manifest_and_entries(variant, zip_path):
    """Read + verify one bundle zip (C18-04). Returns
    (manifest, entry_count, hero_entries, zip_sha256, issues)."""
    issues = []
    zip_sha256 = _sha256_file(zip_path)
    issues += _sidecar_issues(variant, zip_path, zip_sha256)
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        infos = {i.filename: i for i in z.infolist()}
        if len(names) != len(set(names)):
            issues.append(f'{variant} zip has duplicate entries '
                          f'(C18-04)')
        raw_manifest = z.read('bundle-manifest.json')
        manifest = json.loads(raw_manifest)
        files = manifest.get('files') or {}
        want = set(files) | {'bundle-manifest.json',
                             'bundle-manifest.sha256'}
        if set(names) != want:
            issues.append(
                f'{variant} zip entries != manifest files + '
                f'manifest pair (extra '
                f'{sorted(set(names) - want)[:4]}, missing '
                f'{sorted(want - set(names))[:4]}) (C18-04)')
        # bundle-manifest.sha256 must hash the manifest bytes.
        try:
            mline = z.read('bundle-manifest.sha256').decode(
                'utf-8', 'replace').strip()
        except KeyError:
            mline = ''
        mm = _SHA256_LINE.match(mline)
        if not mm or mm.group(2) != 'bundle-manifest.json' or \
                mm.group(1) != _sha256_bytes(raw_manifest):
            issues.append(f'{variant} bundle-manifest.sha256 does '
                          f'not hash bundle-manifest.json (C18-04)')
        # Every manifest file: size + sha256 vs actual entry bytes.
        bad = []
        for name, meta in files.items():
            info = infos.get(name)
            if info is None:
                continue  # already reported as missing above
            if info.file_size != meta.get('size'):
                bad.append(f'{name} size')
                continue
            if _sha256_bytes(z.read(name)) != meta.get('sha256'):
                bad.append(f'{name} sha256')
        if bad:
            issues.append(f'{variant} manifest file mismatch: '
                          f'{bad[:4]}'
                          f'{"..." if len(bad) > 4 else ""} (C18-04)')
        # Every app file resolves into the manifest set and the
        # sizes sum to the declared app byte count.
        claimed = {}
        for app in manifest.get('apps', []):
            total = 0
            for fname in app.get('files', []):
                key = f"{app.get('group')}/{app.get('folder')}/{fname}"
                if key not in files:
                    issues.append(
                        f"{variant} app {app.get('connector')} file "
                        f'{key!r} not in manifest files (C18-04)')
                    continue
                if key in claimed:
                    issues.append(
                        f'{variant} file {key!r} claimed by both '
                        f"{claimed[key]} and {app.get('connector')} "
                        f'(C18-04)')
                claimed[key] = app.get('connector')
                total += files[key].get('size', 0)
            if total != app.get('bytes'):
                issues.append(
                    f"{variant} app {app.get('connector')} files sum "
                    f"{total} != declared bytes {app.get('bytes')} "
                    f'(C18-04)')
    hero = [n for n in names
            if any(b in n.lower() for b in _HERO_BANNED)]
    return manifest, len(names), hero, zip_sha256, issues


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
    slim_m, slim_n, slim_hero, slim_sha, slim_iss = \
        _manifest_and_entries('slim', paths['slim'])
    full_m, full_n, full_hero, full_sha, full_iss = \
        _manifest_and_entries('full', paths['full'])
    issues += slim_iss + full_iss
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
        'slim_sha256': slim_sha,
        'full_sha256': full_sha,
        # C18-04: sidecars + entry sets + per-file hashes verified
        # above; any mismatch lands in issues, so a clean load is
        # a verified load.
        'sidecars_verified': not (slim_iss or full_iss),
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
