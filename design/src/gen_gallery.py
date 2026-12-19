#!/usr/bin/env python3
"""Generate design/gallery-contact-sheet.png + design/GALLERY.md (Phase 7).

All 25 final screens, labelled, in delivery order. HU/onboarding are
1440x540, installer 1280x800; thumbs preserve aspect inside a fixed
cell so nothing is stretched. GALLERY.md is generated from the same
table, so sheet and index cannot drift. check_ui.py verifies the
sheet dimensions and that every screen is indexed.
"""
import os
from PIL import Image, ImageDraw, ImageFont

DESIGN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
COLS, CELL_W, CELL_H, TITLE_H, LABEL_H = 5, 760, 470, 80, 44
SHEET_W = COLS * CELL_W
SHEET_H = TITLE_H + 5 * CELL_H

# file, title, purpose, input, gate/status
SCREENS = [
 ('01-launcher.png', 'Launcher (native shell concept, not in bundle)',
  '2021 LCI lineart illustration (your car pre-LCI, likeness unverified) + 6 tiles, example values; Live Data/Home have no connector',
  'Tap? tile / rotate+Press; BACK to BMW home',
  'Native design only; bundle 274 is M Apps alternative; status rows only'),
 ('02-boost.png', 'Gauges twin-bank native concept (260 face)',
  'Left 0x13 / right 0x12 boost, delta, lower-bank headline',
  'Rotate pages; Press/tap? centre = hold peak; BACK home',
  'Example values; shipped 260 right bank 0x12 only; delta UNVERIFIED'),
 ('03-fullscan.png', 'Fault codes result (264), example',
  '36-ECU native grid, example codes; exact-36 seed shipped',
  'Spatial: ECU cells row-wise (ECU1 default), Rescan last; BACK home',
  'HealthOwlFS exact-36 seed shipped; clearing is extra 105 personal-only'),
 ('04-livedata.png', 'Live Data, 6 values',
  'Oil/coolant/boost/oil pressure/intake/gearbox, scaled bars',
  'Tap? card = graph; rotate value; BACK home',
  'Read-only; mock values, scalings UNVERIFIED'),
 ('05-settings.png', 'Tools / accent (266 MTools face; native Settings face)',
  'Accent swatches; AirPlay personal-only/full-only + NBT-AAD foreign status row; KOMBI/HU/AMP names reconciled on 03',
  'Accent, its swatches, Cluster/Diagnostics, Apply (spatial); rotate+Press; BACK home',
  'Tools-owned apps only; day switch concept; status rows not tappable'),
 ('06-scan-progress.png', 'Scan in progress',
  'Live 36-cell grid fills in; faults appear in place',
  'Cancel only (tap?/Press/BACK stops, partial labelled)',
  'Gateway lease held, other apps paused, stated on screen'),
 ('07-fault-detail.png', 'Fault detail (BDC example)',
  'One ECU, present-now code, snapshot age, module list',
  'Spatial: BDC (default), Head Unit, 34 others, Save snapshot; BACK to scan',
  'Clear via extra 105, confirm parked; example codes'),
 ('08-boost-warning.png', 'Gauges imbalance warning, example',
  'Imbalanced banks, amber centre, same layout as 02',
  'Rotate pages; Press/tap? centre = log event; BACK home',
  'Example; threshold UNVERIFIED; shipped 260 single-bank'),
 ('09-diagnostics-busy.png', 'Diagnostics busy',
  'Foreign NBT-AAD (via NBTApps) busy in plain words, detection-only, no queue-jumping',
  'Back default / Retry later, tap? or rotate+Press',
  'No queue; nothing auto-starts; lease holder never fought'),
 ('10-launch.png', 'Launch timer setup (263)',
  '0-100 / 100-200 km/h modes, best/last, arm parked',
  'Default focus: selected mode chip (never Arm); tap? chip / Arm / Reset; BACK home',
  'Example times; moving locks Arm/chips/Reset, Back default'),
 ('11-strobe.png', 'Strobe (parked only) native gate concept (265)',
  'Concept gate shown; shipped 265 gates OFF, no interlock; front/rear/top art is 2021 LCI lineart, your car pre-LCI',
  'Back default; Start explain-only (reason on button), never starts',
  'Parked discipline is the maintainer\'s until SDP rebuild; example state'),
 ('12-service-tools.png', 'Service (267/268 face; file name keeps -tools)',
  'Save 268 / logs / Service 267 write / clear extra 105',
  'Tap? row; rotate+Press; BACK home',
  'Writes confirm-first parked, never default; example state'),
 ('13-updates.png', 'Updates (273 absent in bundle, future mock)',
  'Bundle 9.3.17-rc1, no channel, last check never, rollback kept (example); NBT-AAD foreign detection-only',
  'Back default; Check now explain-only (reason on button), installs nothing',
  'Not installed in v1; no unsigned update path'),
 ('14-installer-inventory.png', 'Installer plan: check car (concept wizard)',
  'Sidecar verify first, slim/full choice, train/hashes, ENET/SSH inventory; SSH precondition stated (already unlocked by your tooling, MDeck does not open SSH, no Enavevo route, stop if not)',
  'Desktop click: Close / Check again / Review changes',
  'Shipped: installer.py CLI + manual SSH; refusal fails closed to 20'),
 ('15-installer-dryrun.png', 'Installer plan: review plan, choices are CLI flags',
  'Default 67.0 MB per-app sizes; slim/full, 271/272/105 personal-only, 274 instead, extras',
  'Desktop click: Back / Print plan (default, CLI prints diff, no printer) / Make backup (manual SSH); optionals are CLI rows, each separate risk, no tick boxes',
  'CLI --dry-run; seed shipped; gateway auto; gates OFF 265; --allow-personal-only'),
 ('16-installer-backup.png', 'Installer plan: backup first (SSH)',
  'SSH copy out, hash verify, mileages, gateway auto exceptions, chmod 755',
  'Desktop click: Back (default) / Change folder (PC folder you pick) / Start SSH copy (locked; manual SSH, no start button; CLI has no backup check)',
  'Example plan, no backup verified yet; rollback Not ready until verified; SSH precondition bullet first (already unlocked, stop if not)'),
 ('17-installer-progress.png', 'Installer plan: copying via SSH (62% example)',
  'Step 4 of 5, example progress, gateway auto exceptions + chmod, Back locked',
  'Stop between folders only while writing (manual SSH: stop copy yourself)',
  'Concept button names manual equivalent; restore backup if partial'),
 ('18-installer-verify.png', 'Installer plan: example copy verified, not car-proven',
  'Sha256 read back; 0/11 car-proven; 264 seed shipped, first-open unproven',
  'Desktop click: Restore backup (manual SSH) / Copy summary (no GUI) / Done',
  'Open each app parked one at a time; Strobe gates OFF'),
 ('19-installer-rollback.png', 'Installer plan: put it back (manual SSH)',
  'Delete added, restore replaced byte-for-byte via SSH',
  'Keep MDeck is default focus; Restore is manual SSH, no confirm screen',
  'No one-click car rollback; --rollback is PC-copy rehearsal'),
 ('20-installer-gate.png', 'Installer plan: refused (fail closed)',
  'Sidecar/hash, train, foreign clash/diagbridge, personal-only refusal',
  'Desktop click: Copy details (no GUI, note it yourself) / Close',
  'Nothing changed; note hashes/clash, never delete foreign, never force'),
 ('21-onboard-welcome.png', 'First run 1/5: welcome',
  'Bundle 9.3.17-rc1 subtitle; 11 apps 260-270; exact-36 seed shipped; 260 single-bank; 265 gates OFF',
  'Spatial Skip guide then Start (default focus); BACK exits guide',
  'Guide concept not in bundle; 2021 LCI lineart, your car pre-LCI, likeness unverified'),
 ('22-onboard-touch.png', 'First run 2/5: tap? or turn the dial',
  'Native concept; touch UNVERIFIED on W20204I, controller proven',
  'Spatial Tap demo, Back, Next (default focus)',
  'Guide concept only; no first-run guide in bundle'),
 ('23-onboard-scan.png', 'First run 3/5: first scan (example)',
  'Gateway/ENET needed; exact-36 seed shipped (units.prefs)',
  'Later (default focus) / Run first scan primary, unfocused (parked, read-only)',
  'Clearing is extra 105 personal-only; busy/gate disable Run, Later default'),
 ('24-onboard-accent.png', 'First run 4/5: pick your accent',
  'White inner outline + tag = selected, blue ring = focus, blue spine = primary (no HU fill); M Dark selected + default focus, Use accent not default',
  'Tap? swatch / Back / Use accent',
  'Tools-owned apps only; exact hex via SSH; restarts iDrive'),
 ('25-onboard-done.png', 'First run 5/5: guide done (example)',
  'Bundle 9.3.17-rc1 subtitle; Gauges 260 single-bank, Strobe (parked only) gates OFF, manual SSH rollback',
  'Spatial Accent again then Open Gauges (default focus)',
  'Guide concept not in bundle; 2021 LCI lineart, your car pre-LCI, likeness unverified'),
]
assert len(SCREENS) == 25


def _font(size, bold=True):
    name = 'NotoSansDisplay-Bold.ttf' if bold else 'NotoSansDisplay-Regular.ttf'
    for base in ('/usr/share/fonts/truetype/noto/', '/usr/share/fonts/'):
        p = os.path.join(base, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def contact_sheet():
    sheet = Image.new('RGB', (SHEET_W, SHEET_H), (13, 17, 24))
    d = ImageDraw.Draw(sheet)
    d.text((28, 18), 'MDeck Suite — delivery gallery, 25 screens '
           '(13 HU 1440x540 · 7 installer 1280x800 · 5 onboarding 1440x540)',
           fill=(244, 247, 251), font=_font(34))
    d.text((28, 56), 'Mocks only: nothing installed on the car. Hero car is a '
           '2021 LCI lineart (reference-only); the maintainer car is pre-LCI, '
           'likeness UNVERIFIED pending the maintainer.',
           fill=(167, 180, 198), font=_font(22, bold=False))
    for i, (fn, title, *_rest) in enumerate(SCREENS):
        x = (i % COLS) * CELL_W
        y = TITLE_H + (i // COLS) * CELL_H
        d.rectangle([x + 8, y + 8, x + CELL_W - 8, y + CELL_H - 8],
                    outline=(38, 50, 66), width=2)
        d.text((x + 20, y + 14), f'{fn}', fill=(63, 169, 245),
               font=_font(24))
        d.text((x + 20, y + 14 + 28), title, fill=(244, 247, 251),
               font=_font(21, bold=False))
        im = Image.open(os.path.join(DESIGN, fn)).convert('RGB')
        box_w, box_h = CELL_W - 32, CELL_H - LABEL_H - 44
        im.thumbnail((box_w, box_h), Image.LANCZOS)
        sheet.paste(im, (x + (CELL_W - im.width) // 2,
                         y + LABEL_H + 36 + (box_h - im.height) // 2))
    out = os.path.join(DESIGN, 'gallery-contact-sheet.png')
    sheet.save(out)
    print(out, sheet.size)
    return sheet.size


def gallery_md():
    lines = [
        '# MDeck Suite — delivery gallery index (Phase 7)',
        '',
        'Contact sheet: `gallery-contact-sheet.png` (all 25 screens, '
        'labelled, generated by `src/gen_gallery.py` from the same table '
        'as this index). HU + onboarding screens are 1440x540 touch + '
        'iDrive controller, every target >=76x76 inside design zone '
        'x180..1140 -- inferred, NOT proven touch; '
        'proven key row x316..1124 only (one fixed 36px invisible-button row, '
        'OwlDrive v2.23); 49/92 HU targets extend outside it and '
        'full-screen touch beyond it is UNVERIFIED on W20204I '
        '(36px vs >=76px height likewise). Installer screens are '
        '1280x800 desktop mocks. State renders (38: 25 day + 13 state) '
        'live in `states/`. Nothing here is installed on the car; '
        'values are mock/example state (green only inside a '
        'headline-labelled example result; rails/headlines amber). '
        'Hero car is sourced F90 lineart (PNGWing, reference-only, '
        'HERO-LICENCE.md) recoloured on a blueprint plate; the set is '
        'a 2021 LCI car, the maintainer\'s is pre-LCI -- likeness UNVERIFIED, '
        'the maintainer judges (HERO-JUDGEMENT.md). Artwork is NOT in the slim '
        'bundle or public export; derivative renders embedding it '
        '(01/11/21/25, hero-car, day/state variants, contact sheets) '
        'are gitignored in design/.gitignore (checker-guarded) and '
        'must be excluded or re-rendered for export; renders fall '
        'back to the original drawn car when it is absent. Screens '
        'label the art 2021 LCI vs the maintainer pre-LCI car on screen. '
        'Phase 13: floor targets 45 -> 36 (05/12 rows 84 tall, '
        '09 buttons 264x88; 03 grid at its limit), hit slop '
        '+5px/side clamped to the design zone, touch/controller '
        'parity checker-enforced, first-install capture protocol '
        'in phase13-ui.md; controller is the fallback until '
        'capture proves touch. Phase 13 fix (audit C): footer '
        'input legend is plain DISPLAY ONLY text (no button-'
        'styled chips), Restore backup is never blue-filled on '
        'any screen/state, superseded bundle versions are '
        'banned generically vs runtime truth and installer '
        'bundle rails are pixel-checked (OCR-free); detail '
        'phase13-fix-ui.md. Phase 14: deeper day accent '
        '(#0054A8; day contrast min 5.10 -> 5.60:1), 11 front/rear '
        'rail carries its own 2021 LCI art caption, onboarding '
        'bookends 21/25 state the then-current bundle, '
        'payload/hero '
        'docs scanned for bundle/art truth (shipped picture is '
        'motif-free derivative, design original is input not '
        'shipped; PNGWing lineart personal-use only, out of '
        'slim/full + public export); detail phase14-ui.md. '
        'Phase 14 FIX3 (audit C): payload-resources generator '
        'draws motif-free art only and offers no live install '
        'route for design files (do not install directly; '
        'shipped art motif-free via builder); installer rows + '
        'step rail labelled status only, not clickable; Cluster '
        'map is concept only, source unproven, no chevron; the '
        '/// header/spine + M Dark split are concept motif only, '
        'shipped art is motif-free -- a native build must not '
        'carry the motif into shipped payload art. '
        'Phase 14 INTEGRATION historical: shipped 9.3.11-rc1, '
        'relabelled since to current truth (Phase 18 note); '
        '(slim 8,871,416 B, full 18,646,956 B) '
        'rails/onboarding/states/day relabelled '
        'and re-rendered, detail ../docs/phase14-integration.md.',
        'Phase 15 INTEGRATION historical: shipped 9.3.12-rc1, '
        'relabelled since to current truth (Phase 18 note); '
        '(slim 8,873,902 B, full 18,649,825 B) '
        'rails/onboarding/states/day relabelled '
        'and re-rendered, SSH precondition retained, five '
        'CalgonDD image packs source-generated (slim carved '
        '28, conditional), detail ../docs/phase15-integration.md.',
        'Phase 16 INTEGRATION historical: shipped 9.3.13-rc1, '
        'relabelled since to current truth (Phase 18 note); '
        '(slim 8,904,574 B 8.9 MB, full 18,680,503 B '
        '18.7 MB, default 67.0 MB) '
        'rails/onboarding/states/day '
        'relabelled and re-rendered, SSH precondition '
        'retained, MBoost/MShift source-generated + '
        'MStrobe partial 20/26 (slim carved 26, '
        'conditional), installer day tag y660, detail '
        '../docs/phase16-integration.md.',
        'Phase 17 INTEGRATION historical: shipped 9.3.14-rc1, '
        'relabelled since to current truth (Phase 18 note); '
        '(slim 8,904,002 B 8.9 MB, full 18,679,909 B 18.7 MB, '
        'default 67.0 MB); rails/onboarding/states/day '
        'relabelled and re-rendered, SSH precondition '
        'retained, MShift 55950 + SaveDiag 55998 MDeck art '
        '(slim carved 26, conditional), screen 16 chmod '
        'includes *.so, detail '
        '../docs/phase17-integration.md. '
        'Phase 18 note historical (Team 2 UI, canonical then 9.3.14-rc1 unchanged, no bundle bump): footer legend is controller-'
        'first and touch keys are demoted last as warn '
        'Tap? on every HU/onboarding/state/day render '
        '-- touch beyond proven key row x316..1124 stays '
        'UNVERIFIED, screen 22 defines the ?; body tap claims '
        'qualified likewise (04 tap?, 06 press, onboarding '
        'rotate/tap?, 23-busy choose Later). Checker guards '
        'both footer implementations + declared words. '
        'Detail ../docs/phase18-team2-ui.md; before copies '
        'rounds/p18-before/. Phase 18 Fix2 UI (C18-01/02/04/05, '
        'no bundle bump): no Swipe footer claim (02/08 paging has '
        'no Prev/Next tap targets; Rotate pages, Press acts on '
        'centre card), no Press-explains claim (explain-only '
        'actions not focusable, reason on button), single-focus '
        'footers name only real inputs, bundle_truth verifies '
        'sidecars/entry sets/per-file hashes. Detail '
        '../docs/phase18-fix2-ui.md. Phase 18 INTEGRATION historical: bundles 9.3.15-rc1 (slim 8,905,600 B 8.9 MB, full '
        '18,681,506 B 18.7 MB, default 67.0 MB); rails/'
        'onboarding/states/day relabelled and re-rendered, '
        'SSH precondition retained, slim carved 26 '
        'conditional, detail ../docs/phase18-integration.md; '
        'before copies rounds/p18int-before/. Phase 19 note historical (unit truth, canonical then 9.3.15-rc1 '
        'unchanged, no bundle '
        'bump): every temperature reads degC and the bank delta '
        'reads psi (rails, 02/08 centre, unknown states; no bare '
        'degree sign), checker unit_truth_issues guards sources '
        '+ declared words. Detail ../docs/phase19-team2-ui.md; '
        'before copies rounds/p19-before/. Phase 19 fix historical (audit C C19-01..04, canonical then 9.3.15-rc1 unchanged, '
        'no bundle bump): living-doc hero provenance/defaults/'
        'touch geometry/palette/font/tap-demo corrected to '
        'layout truth and checker-guarded; onboarding bookends '
        '21/25 now carry likeness unverified in-frame (footer, '
        'night+day); Input column and screen 22 headline/body '
        'qualify touch as Tap? (touch UNVERIFIED, controller '
        'proven). Detail ../docs/phase19-fix2-ui.md; before '
        'copies rounds/p19fix2-before/. '
        'Phase 19 INTEGRATION historical shipped 9.3.16-rc1 relabelled since: '
        'installer/onboarding/states/day relabelled and '
        're-rendered, unit truth + likeness footer retained, '
        'detail ../docs/phase19-integration.md; before copies '
        'rounds/p19int-before/. Phase 19 Fix2-cycle historical '
        '(Phase 19 fix historical canonical then 9.3.16-rc1 '
        'unchanged, no bundle bump): '
        'tap? qualification, checker escape/legacy guards, '
        'detail ../docs/phase19-fix2-cycle.md. Phase 19 FINAL '
        'INTEGRATION: bundles 9.3.17-rc1 (slim 8,913,996 B '
        '8.9 MB, full 18,689,911 B 18.7 MB, default 67.0 MB); '
        'installer/onboarding/states/day relabelled and '
        're-rendered, slim carved 26 conditional, detail '
        '../docs/phase19-integration.md (FINAL section); '
        'before copies rounds/p19final-before/.',
        '',
        'Bundle truth 9.3.17-rc1 (exact version/bytes/entry counts '
        'cross-checked against the dist zips by check_ui.py at '
        'runtime; contact sheet proves layout/colour only -- open '
        'screens full-size to read installer text; contrast 36/36 '
        'is palette-pair arithmetic, not legibility proof; font '
        'floor 14px, decision points >=15px, glare/arm-length '
        'UNVERIFIED):',
        '',
        '- slim 8,913,996 B (8.9 MB) default-only, 120 entries; '
        'full 18,689,911 B (18.7 MB) with personal-only optionals, '
        '215 entries',
        '- default 11 apps 260-270 = 67.0 MB uncompressed (106 files); '
        '264 Fault codes is HealthOwlFS, exact-36 seed shipped via '
        'units.prefs; 265 menu Strobe (parked only), gates OFF; '
        '260 right bank 0x12 only',
        '- 271 AirPlay personal-only (GPL, explicit opt-in); 272 Tune '
        'personal-only pick exactly 1 of 3; 105 Engine codes '
        'personal-only (--allow-personal-only for 271/272/105; none '
        'in slim); extras 112/118 are separate write opt-ins',
        '- 273 Updates absent; 274 M Apps optional alternative (never '
        'with 260-263/265)',
        '- verify the .zip.sha256 sidecar before extracting/running; '
        'gateway-ip.txt stamped except HealthOwlFS/ExhaustOwl keep '
        'auto (gateway auto-discovery)',
        '- shipped install is installer.py CLI (PC dry-run/rehearsal) '
        '+ manual SSH copy; installer screens 14-20 are a concept '
        'wizard plan, not a GUI/USB installer; optional selection is '
        'CLI flags, each optional/extra a separate risk row, no tick '
        'boxes on screen 15; concept buttons name their CLI/manual '
        'equivalent in the sublabel (Print plan = CLI prints diff, '
        'no printer; Change folder/Start/Stop/Copy/Restore = manual)',
        '- focus: spatial reading order on every screen (row bands, '
        'then x); blue outer ring = focus, installer blue fill = '
        'primary (PC wizard only; HU primary = dark tile + blue '
        'spine, no fill -- DescFile buttons have no fill attribute), '
        'white inner outline + tag = selected; consequential '
        'actions are never default focus (10 chip, 15 Print plan, '
        '16 Back with Start locked, 23 Later); default-last only '
        'primary-right dialogs 21/22/25 + installer Tab-wrap',
        '- NBT-AAD foreign: Android Auto is installed via NBTApps, '
        'not by MDeck. MDeck detection-only/status-only, never '
        'installed/updated/removed/renumbered by MDeck, no second '
        'AA path, no HUD/cluster sender (cluster map is not an AA '
        'sender). Foreign plugins likewise untouched; HU screens '
        '01-13/21-25 are the native design target with example '
        'values, not shipped upstream menus; Live Data/Home have '
        'no connector; 05 is Tools (266), native Settings face; '
        '12 screen name Service, file 12-service-tools.png; '
        '03 KOMBI=cluster, HU=head unit, AMP=amplifier; hero is '
        'an illustration, likeness UNVERIFIED',
        '- day palette concept (switch trigger TBD), all 25 screens '
        'in states/*-day.png at 10:43 ex. (states/day-contact-'
        'sheet.png; 01/02 hand-built, 03-25 palette-swap, identical '
        'geometry/text/focus, truth footers kept)',
        '',
        '| # | Screen | Purpose | Input | Gate / status |',
        '|---|---|---|---|---|',
    ]
    for i, (fn, title, purpose, inp, gate) in enumerate(SCREENS, 1):
        lines.append(f'| {i} | `{fn}` {title} | {purpose} | {inp} | {gate} |')
    lines += [
        '',
        'Checker: `python3 src/check_ui.py` (touch, installer, dims, '
        'contrast night+day 36/36, focus, state focus, grid '
        'completeness, focus-ring pixels night+day, font floor, '
        'terminology/allocation, gallery, self-test). '
        'Per-screen bindings/states: '
        'SCREEN-SPECS.md; framework GAP contracts: BINDING-CONTRACTS.md; '
        'Phase 7 audit: QA-PHASE7-UI.md.',
        '',
    ]
    out = os.path.join(DESIGN, 'GALLERY.md')
    with open(out, 'w') as fh:
        fh.write('\n'.join(lines))
    print(out, len(lines), 'lines')


if __name__ == '__main__':
    contact_sheet()
    gallery_md()
