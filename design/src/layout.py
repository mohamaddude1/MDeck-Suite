"""MDeck layout definitions: single source for touch-target + contrast checks.
Rects are (x0,y0,x1,y1) at 1440x540. Design zone x180..1140 (inferred:
BMW frame occludes x<180, emulator taps >~x1140 dead) -- NOT proven
touch. Proven key row x316..1124 only (manifest s1: one fixed 36px
invisible-button row, OwlDrive v2.23); 49/92 HU targets extend outside
it and full-screen touch beyond it is UNVERIFIED on W20204I.
Rule: interactive targets inside design zone x180..1140, >=76x76,
primary >=88 tall, gaps >=10, no overlaps. Anything outside = FAIL.
Target lists are spatial reading order (row bands, then x); FOCUS
order is that order minus disabled (Phase 12 fix2, C12-03)."""
DESIGN_X0, DESIGN_X1 = 180, 1140
KEYROW_X0, KEYROW_X1 = 316, 1124  # proven key row, 36px tall upstream
MIN_T, MIN_PRIMARY, MIN_GAP = 76, 88, 10

# Phase 13 touch-zone UNVERIFIED mitigation: invisible hit slop.
# A native renderer must accept a tap up to HIT_SLOP px outside the
# visible rect (half the 10px minimum gap, so neighbouring hit rects
# at most touch, never overlap), clamped to the design zone in x and
# to the content band in y (header ends y44, footer starts y498).
# This enlarges the effective target without moving any visible
# geometry or stealing taps from status-only rows beyond 5px.
# It is a design requirement for the native renderer, NOT a claim
# that shipped upstream menus do this, and NOT touch proof: touch
# beyond the proven key row x316..1124 stays UNVERIFIED (C12-02).
# Controller parity is the fallback: every hit rect is exactly one
# focusable-or-disabled-with-reason element (checker parity rule).
HIT_SLOP = 5
HIT_Y0, HIT_Y1 = 48, 494

def hit_rect(rect):
    x0, y0, x1, y1 = rect
    return (max(DESIGN_X0, x0 - HIT_SLOP), max(HIT_Y0, y0 - HIT_SLOP),
            min(DESIGN_X1, x1 + HIT_SLOP), min(HIT_Y1, y1 + HIT_SLOP))

def hit_targets(targets):
    return [(n, hit_rect(r), k) for n, r, k in targets]

def _grid(x0,y0,dx,dy,w,h,cols,rows,names):
    return [(names[i],(x0+(i%cols)*dx,y0+(i//cols)*dy,
            x0+(i%cols)*dx+w,y0+(i//cols)*dy+h),'tap') for i in range(len(names))]

TARGETS = {
 # Current screens 01-13 only (cycle 3). Historical phase-2 geometry is
 # preserved in phase2/ + QA-UI.md cycle-2 output, not re-checked here:
 # every entry below is a shipping target, so any violation is a hard FAIL.
 '01-launcher': _grid(662,64,246,144,232,132,2,3,
    ['Gauges','Fault codes','Live Data','Launch','Service','Tools']),
 '02-boost': [('centre card',(590,64,850,486),'primary')],
 # Spatial: grid rows first, Rescan bottom-right last; default ECU1
 # (top-left) so rotate follows the grid (C12-03). Rescan is tap-direct.
 '03-fullscan': _grid(196,56,106,86,96,76,9,4,
    [f'ECU{i+1}' for i in range(36)]) +
    [('Rescan',(840,400,1140,488),'primary')],
 '04-livedata': _grid(196,64,319,218,306,204,3,2,
    ['Oil','Coolant','Boost','Oil pressure','Intake air','Gearbox']),
 # Spatial/grouped: Accent row, its swatches, then Cluster/Diagnostics
 # rows, Apply last (C12-03: swatches belong to the Accent row).
 # Phase 13: action rows 76 -> 84 tall (status strips shrink to 64;
 # swatches/Apply move up so spatial band order is unchanged).
 '05-settings': [('Accent',(196,56,692,140),'tap')] +
    _grid(722,200,134,0,124,84,3,1,['M Dark','Graphite','Copper']) +
    [('Cluster map',(196,292,692,376),'tap'),
     ('Diagnostics',(196,386,692,470),'tap'),
     ('Apply',(722,366,1114,454),'primary')],
 '06-scan-progress': [('Cancel',(840,400,1140,488),'primary')],
 '07-fault-detail': [(n,(662,64+i*110,1140,160+i*110),'tap')
     for i,n in enumerate(['BDC','Head Unit','34 others'])] +
    [('Save snapshot',(224,386,612,474),'primary')],
 '08-boost-warning': [('centre card',(590,64,850,486),'primary')],
 # Phase 13: 240x76 -> 264x88 (card has the room; Back stays default).
 '09-diagnostics-busy': [('Back',(446,300,710,388),'tap'),('Retry later',(730,300,994,388),'tap')],
 # Mode chips first (C11-02: default focus is the selected mode chip,
 # never Arm); then Arm, Reset, Back. Moving state defaults to Back.
 '10-launch': [('0-100 km/h',(196,150,452,238),'tap'),('100-200 km/h',(466,150,722,238),'tap'),
               ('Arm timer',(196,352,556,440),'primary'),
               ('Reset',(570,352,722,440),'tap'),('Back',(880,352,1140,440),'tap')],
 '11-strobe': [('Start',(196,352,556,440),'primary'),
               ('Back',(570,352,722,440),'tap')],
 # Phase 13: rows 76 -> 84 tall, pitch 92 -> 94, gap stays 10.
 '12-service': [(n,(196,100+i*94,1108,184+i*94),'tap')
                for i,n in enumerate(['Save diagnostics','Pull logs','Service reset','Clear faults'])],
 '13-updates': [('Check now',(196,352,556,440),'primary'),
                ('Back',(570,352,722,440),'tap')],
}

# (label, fg, bg, size class) — every text/background pairing used on screens
BG=(7,10,15); PANEL=(17,23,33); PANEL2=(23,32,45)
TXT=(244,247,251); MUT=(167,180,198); DIM=(140,155,175)
ACC=(63,169,245); OK=(53,217,154); FAULT=(255,120,135); WARN=(255,178,36)
FAULTFILL=(46,24,32); WARNFILL=(46,32,18); SWATCHPILL=(10,14,20)
TEXT_PAIRS = [(f'{n} on {b}',fg,bg,cls)
  for n,fg in [('text',TXT),('muted',MUT),('dim',DIM),('accent',ACC),
               ('ok',OK),('fault',FAULT),('warn',WARN)]
  for b,bg in [('bg',BG),('panel',PANEL),('panel-focus',PANEL2)]
  for cls in ['body']] + [
  ('fault on fault-fill',FAULT,FAULTFILL,'body'),
  ('warn on warn-fill',WARN,WARNFILL,'body'),
  ('text on fault-fill',TXT,FAULTFILL,'body'),
  ('text on warn-fill',TXT,WARNFILL,'body'),
  ('text on swatch-pill',TXT,SWATCHPILL,'body'),
  ('dim on panel (footer right)',DIM,PANEL,'body'),
  ('accent headline on panel',ACC,PANEL,'large'),
  ('fault headline on panel',FAULT,PANEL,'large'),
  ('warn headline on warn-fill',WARN,WARNFILL,'large'),
]

# visible strings per phase-3 screen (word-count adversarial check)
WORDS = {
 '01-launcher': 'MDeck Suite Home launcher concept no connector Native concept example clock example Illustration 2021 LCI lineart your car is pre-LCI likeness unverified M5 F90 twin DME 36 ECUs example 34 clear 2 faults Gauges example 18.4 18.1 psi Fault codes example 2 faults Live Data example no connector Oil 104 °C Launch example parked setup Service example save pull Tools example M Dark 266 Status example display only not tappable Oil 104 °C example NBT-AAD foreign detection only example Tap open Rotate choose Press open Back return Native concept not shipped menus example values',
 '02-boost': 'MDeck Suite Home Gauges Native concept example Left bank 0x13 18.4 psi Right bank 0x12 18.1 psi Banks delta 0.3 psi Matched lower 18.1 psi rpm Gear 4 Oil 104 °C coolant 96 °C Tap hold peak Rotate page Press hold peak Back home Example values shipped 260 right bank 0x12 only',
 '03-fullscan': 'MDeck Suite Home Fault codes 264 Example result 36 ECUs 34 clear 2 faults example Gateway free example BDC 804415 HU B7F8E5 Exact-36 seed shipped KOMBI cluster HU head unit AMP amplifier Rescan read-only Display only not tappable Tap module Rotate module Press open Back home Example codes native concept nothing cleared',
 '04-livedata': 'MDeck Suite Home Live Data no connector Mock values example Oil 104 °C 6 values tap graph mock values Oil 104 °C Coolant 96 °C Boost 18.4 psi Oil pressure 4.2 bar Intake air 31 °C Gearbox 88 °C Status display only not tappable Face Native concept Tap graph Rotate value Press graph Back home Mock values no connector scalings unverified',
 '05-settings': 'MDeck Suite Home Tools 266 native Settings face Accent M Dark example AirPlay 271 personal-only GPL status only not tappable Full only Android Auto NBT-AAD foreign via NBTApps detection status only not tappable Detected example Cluster map concept only source unproven not AA sender Cluster map Unknown Motif concept only shipped art motif-free Diagnostics Save pull One accent Tools-owned apps Tools 266 repaints its own apps only baked screens stay Day night switch concept trigger not decided Apply restarts iDrive Tap change Rotate choose Press change Back home Native concept status rows not tappable AirPlay Personal-only Preview example',
 '06-scan-progress': 'MDeck Suite Home Fault codes 264 Scanning example 23 36 20 clear 2 faults 1 no answer KAFAS no ans gateway held Cancel Faults appear in place Display only not tappable Tap cancel Press cancel Back stop scan Example other apps paused gateway held',
 '07-fault-detail': 'MDeck Suite Fault codes BDC Example 2 faults Body domain controller 804415 Present now Clear via extra 105 personal-only Confirm first parked Snapshot age example 2 min Save snapshot Head Unit B7F8E5 34 others clear Display only not tappable Tap module Rotate module Press open Back scan Example codes nothing cleared',
 '08-boost-warning': 'MDeck Suite Home Gauges Native concept example Left bank 0x13 19.8 psi Right bank 0x12 16.2 psi Banks delta 3.6 psi Imbalanced Right bank low lower 16.2 psi Oil 104 °C coolant 96 °C rpm Gear 4 Tap log event Rotate page Press log event Back home Example alert threshold UNVERIFIED shipped 260 single-bank',
 '09-diagnostics-busy': 'MDeck Suite Home Fault codes Gateway busy Diagnostics busy Foreign NBT-AAD via NBTApps holds the car link Detection only MDeck never fights it No queue Retry when free Back Retry later Tap choose Rotate choose Press choose Back home Example state no queue lease holder never fought',
 '10-launch': 'MDeck Suite Home Launch Parked example Speed example 0 Launch timer 0-100 km/h selected focus 100-200 km/h Best example 3.4 s Last example 3.6 s 4 runs Gear example Speed example Oil example 104 °C Blue ring focus tag selected spine primary Arm when parked Arm timer primary not default Reset session Back home Display only not tappable Tap choose Rotate choose Press choose Back home Example times parked setup only',
 '11-strobe': 'MDeck Suite Home Strobe (parked only) 265 Gates OFF in bundle Front rear rail 2021 LCI art 2021 LCI lineart your car is pre-LCI likeness unverified Park your call Native gate concept Shipped 265 Park speed gates OFF parked discipline is yours Gear D not parked example Speed 0 km/h example Lights Auto example Start park to enable Back Shipped gate OFF no interlock Display only not tappable Tap explains Press home Back home Example menu says parked only shipped gates OFF no interlock',
 '12-service': 'MDeck Suite Home Service Example state file 12-service-tools.png Save diagnostics 268 snapshot on head unit Pull logs last session example Service reset 267 history CBS write exact preview parked Clear faults extra 105 DME clear re-read personal-only confirm parked Gateway free example Display only not tappable Tap open Rotate choose Press open Back home Native concept writes ask first example state',
 '13-updates': 'MDeck Suite Home Updates Future 273 reserved MDeck Suite 9.3.17-rc1 slim/full no update check in v1 NBT-AAD foreign via NBTApps detection only not updated by MDeck Last check never no check in v1 Channel None in v1 Check now future explains installs nothing Back Display only not tappable Tap explains Press home Back home Nothing installs while driving',
}
# ---- Phase 4: HU onboarding 21-25 (same design-zone rules as 01-13) ----
TARGETS.update({
 '21-onboard-welcome': [('Skip guide',(196,386,420,474),'tap'),
                        ('Start',(780,386,1140,474),'primary')],
 '22-onboard-touch': [('Tap demo',(196,150,640,330),'tap'),
                      ('Back',(196,386,420,474),'tap'),
                      ('Next',(780,386,1140,474),'primary')],
 '23-onboard-scan': [('Later',(196,386,420,474),'tap'),
                     ('Run first scan',(620,386,1140,474),'primary')],
 '24-onboard-accent': _grid(196,186,308,0,296,144,3,1,
                        ['M Dark','Graphite','Copper']) +
                      [('Back',(196,386,420,474),'tap'),
                       ('Use accent',(780,386,1140,474),'primary')],
 '25-onboard-done': [('Accent again',(196,386,420,474),'tap'),
                     ('Open Gauges',(780,386,1140,474),'primary')],
})
WORDS.update({
 '21-onboard-welcome': 'MDeck Suite First run Welcome to MDeck concept guide bundle 9.3.17-rc1 11 apps would sit in My Vehicle example 260 270 Fault codes 264 exact-36 seed shipped gateway ENET needed Gauges 260 shipped right bank 0x12 only not twin-bank Strobe (parked only) 265 gates OFF in bundle parked discipline is yours Skip guide Start Tap choose Rotate choose Press choose Back exits guide Guide concept not in bundle art 2021 LCI lineart your car pre-LCI likeness unverified',
 '22-onboard-touch': 'MDeck Suite First run Tap? or turn the dial Tap? me demo only design zone x180 1140 touch UNVERIFIED on W20204I Touch UNVERIFIED Tap? an entry to open it if touch works Native concept ring follows finger Controller proven key row x316 1124 Rotate to move the ring Press equals tap? Back one step Back Next Tap choose Rotate Press Back step back Guide concept controller is the proven path Footer Tap? touch UNVERIFIED',
 '23-onboard-scan': 'MDeck Suite First run First scan example Gateway not checked yet ENET in or gateway awake no cable-free scan Fault codes 264 exact-36 seed shipped units.prefs delete seed to re-discover Read-only scan never clears clearing is extra 105 personal-only separate confirm Later Run first scan parked read-only Tap Rotate Press Back Guide concept seed shipped registry presentation native concept',
 '24-onboard-accent': 'MDeck Suite First run Pick your accent Motif concept only shipped art motif-free Tools 266 accent its own apps only White inner outline selected blue ring focus blue spine primary no HU fill M Dark selected default focus Graphite Copper Back Use accent primary not focused Tap Rotate Press Back Guide concept change in Tools 266 restarts iDrive',
 '25-onboard-done': 'MDeck Suite First run Guide done example M5 F90 pre-LCI twin DME bundle 9.3.17-rc1 art 2021 LCI lineart your car pre-LCI Gauges first 260 right bank 0x12 only in shipped bundle Strobe (parked only) 265 gates OFF park first every time Rollback kept PC backup car restore is manual SSH Accent again Open Gauges Tap Rotate Press Back Guide concept not in bundle 2021 LCI lineart your car pre-LCI likeness unverified',
})
# ---- Phase 4: Windows installer 14-20, 1280x800 desktop ----
# Click/touch rule: targets >=64x64, primary >=72 tall, gaps >=10,
# fully inside x32..1248 / y32..768 (32px window margin). Actuals 224x80+.
INSTALLER_W, INSTALLER_H = 1280, 800
_B, _S, _P = (356,688,596,768), (612,688,836,768), (852,688,1232,768)
INSTALLER_TARGETS = {
 '14-installer-inventory': [('Close',_B,'tap'),('Check again',_S,'tap'),
                            ('Review changes',_P,'primary')],
 '15-installer-dryrun': [('Back',_B,'tap'),('Print plan',_S,'tap'),
                         ('Make backup',_P,'primary')],
 '16-installer-backup': [('Back',_B,'tap'),('Change folder',_S,'tap'),
                         ('Start install',_P,'primary')],
 '17-installer-progress': [('Back (locked)',_B,'tap'),
                           ('Cancel safely',_P,'primary')],
 '18-installer-verify': [('Restore backup',_B,'tap'),('Copy summary',_S,'tap'),
                         ('Done',_P,'primary')],
 '19-installer-rollback': [('Keep MDeck',_B,'tap'),
                           ('Restore backup',_P,'primary')],
 '20-installer-gate': [('Copy details',_S,'tap'),('Close',_P,'primary')],
}
INSTALLER_WORDS = {
 '14-installer-inventory': 'MDeck Suite Installer plan concept wizard Bundle 9.3.17-rc1 slim 8.9 MB 120 entries full 18.7 MB 215 entries CLI SSH Check the car first Concept plan Shipped installer.py CLI on PC manual SSH copy Head unit framework hashes NBTevo W20204I App Core sha256 must match manifest mismatch STOP Gate ENET temporary SSH inventory List Plugins every connector foreign clash or diagbridge refuse by name CLI choice Slim or full pick the zip verify .zip.sha256 sidecar first example train not checked yet Slim 8.9 MB default-only Full 18.7 MB personal-only optionals default 67.0 MB NBT-AAD foreign via NBTApps detection only never installed updated removed renumbered by MDeck Foreign First sha256sum -c the .zip.sha256 sidecar before extracting Then PC dry-run installer.py --dry-run No GUI USB installer ships Car copy is SSH the maintainer-gated parked SSH must already be unlocked by your tooling MDeck does not open SSH no Enavevo route Stop if not Close Check again manual SSH inventory Review changes CLI dry-run next NBT-AAD foreign Detection only Steps',
 '15-installer-dryrun': 'MDeck Suite Installer plan concept wizard Bundle 9.3.17-rc1 slim 8.9 MB 120 entries full 18.7 MB 215 entries CLI SSH Review plan choices are CLI flags not checkboxes installer.py --dry-run prints this diff Default 11 apps 260 270 67.0 MB 106 files sizes rounded CLI choice each optional separate risk row Connector MDeck app Ships as upstream size 260 Gauges MBoost CalgonDD 9.3 MB right bank 0x12 only 261 Shift MShift 5.3 MB 262 Warm-up MTemps 8.7 MB 263 Launch MLaunch 12.7 MB 264 Fault codes HealthOwlFS OwlDrive 1.9 MB exact-36 seed shipped gateway auto 265 Strobe (parked only) MStrobe 3.1 MB gates OFF no interlock 266 Tools MTools 10.9 MB accent car picture 267 Service MService 12.8 MB history CBS write 268 Save diagnostics SaveDiag 1.6 MB 269 Sport SportDeck 0.3 MB 270 RoadJet RoadJet 0.4 MB cuts out 8 km/h Optional CLI rows separate risk 271 AirPlay 2.5 MB personal-only GPL opt-in 272 Tune personal-only pick exactly 1 3.0 4.3 7.6 MB vendor CLI choice 274 M Apps 34.7 MB INSTEAD of 260-263 265 never both Extras 105 personal-only 6.9 fault clear separate 112 xDrive write 0.1 separate write opt-in 118 exhaust write 0.1 separate write opt-in Full only --allow-personal-only 271 272 105 slim default only 273 Updates absent free space must fit chosen set NBT-AAD foreign detection only Back Print plan default CLI prints diff no printer Make backup manual SSH copy out',
 '16-installer-backup': 'MDeck Suite Installer plan concept wizard Bundle 9.3.17-rc1 slim 8.9 MB 120 entries full 18.7 MB 215 entries CLI SSH Backup first SSH Example plan no backup verified yet Copy replaced folders off the car before writing anything Replaced app folders SSH copy out Same folder names to PC USB outside Plugins foreign kept Manual not done Verify the backup Hash every copied file record module mileages first Not yet Rollback path Car delete added restore backup via SSH PC copy --rollback Not ready Before you start SSH must already be unlocked by your tooling MDeck does not open SSH no Enavevo route Stop if not Parked charger on Sidecar verified ENET in temporary SSH Stamp gateway-ip.txt EXCEPT HealthOwlFS ExhaustOwl keep auto gateway auto-discovery After copy chmod 755 qnx fsrender sh so read back sha256 Back default Change folder PC folder you pick manually Start SSH copy locked manual SSH no start button backup verified concept only CLI has no backup check',
 '17-installer-progress': 'MDeck Suite Installer plan concept wizard Bundle 9.3.17-rc1 slim 8.9 MB 120 entries full 18.7 MB 215 entries CLI SSH Copying via SSH Parked head unit on Do not unplug ENET Example progress Step 4 of 5 example values Copying chosen folders 62 percent Default 260 270 67.0 MB gateway-ip.txt auto HealthOwlFS ExhaustOwl chmod 755 Bundle hashes verified PC CLI done Replaced folders backed up SSH done Copy folders gateway IP auto exceptions chmod now Read back sha256 check next Restart iDrive hold volume knob next Back locked while writing Stop between folders manual SSH stop copy yourself done example',
 '18-installer-verify': 'MDeck Suite Installer plan concept wizard Bundle 9.3.17-rc1 slim 8.9 MB 120 entries full 18.7 MB 215 entries CLI SSH Example copy verified not car-proven Hashes match First open of each app is still the proof 0 11 as a set Copied folders Sha256 read back stamped gateway-ip.txt excepted auto files match HealthOwlFS ExhaustOwl Matched example NBT-AAD foreign via NBTApps detection only not installed updated removed renumbered Foreign Other plugins Foreign plugins not moved or deleted Untouched Backup rollback Keep PC backup car rollback is manual SSH restore Kept In the car parked one app at a time 264 exact-36 seed shipped first-open unproven on W20204I Strobe (parked only) gates OFF Restore backup manual SSH restore Copy summary no GUI note hashes yourself Done Matched example Kept example',
 '19-installer-rollback': 'MDeck Suite Installer plan concept wizard Bundle 9.3.17-rc1 slim 8.9 MB 120 entries full 18.7 MB 215 entries CLI SSH Put it back manual SSH Delete added folders restore replaced folders byte-for-byte Apps go back 11 MDeck apps out 260 270 replaced folders back in From backup Accent picture Restore in Tools 266 if you changed them Manual NBT-AAD foreign other plugins via NBTApps detection only not in backup never renumbered Foreign One more check after this No one-click car rollback ships this is an SSH restore parked installer.py --rollback rehearses the same move on a PC copy Restart iDrive after restore confirm foreign NBT-AAD still detected Keep MDeck Restore backup manual SSH no confirm screen',
 '20-installer-gate': 'MDeck Suite Installer plan concept wizard Bundle 9.3.17-rc1 slim 8.9 MB 120 entries full 18.7 MB 215 entries CLI SSH Refused nothing changed Fail-closed sidecar hash train foreign clash diagbridge personal-only Found example NBTevo X00000X This build needs W20204I V20153I Installing on the wrong version can break apps so the installer stops here What to do next Verify .zip.sha256 sidecar before extracting note train hashes exactly Foreign 260-274 diagbridge or personal-only without --allow-personal-only stop do not delete it Do not rename files to force it wait for a build for your version Nothing was changed by this refusal example Copy details no GUI note it yourself Close',
}
# State-render declared words (day / gate / busy / partial / installer
# refusal states): checker holds these to the same truth rules.
STATE_WORDS = {
 'states/01-launcher-day': 'Day concept example 10:43 illustration 2021 LCI lineart your car is pre-LCI likeness unverified Gauges Fault codes example Day palette concept switch trigger TBD example values display only not tappable',
 'states/02-boost-day': 'Day concept example 10:43 Gauges Day palette concept switch TBD switch trigger TBD example values',
 'states/03-fullscan-partial': 'Fault codes 264 Partial example 23 36 asked 20 clear 2 faults 1 no answer 13 not asked Example codes read-only nothing cleared display only not tappable',
 'states/10-launch-gate-moving': 'Launch Moving setup locked chips locked while moving Arm timer park to enable Reset park to use Back home Example parked only display only not tappable',
 'states/12-service-busy': 'Service Saving Save diagnostics (268) Pull logs wait Service reset 267 wait Clear faults extra 105 wait confirm parked Example state one job at a time display only not tappable',
 'states/14-installer-nocar': 'Bundle 9.3.17-rc1 slim 8.9 MB 120 entries full 18.7 MB 215 entries No car found yet Concept plan Checked only nothing changed No SSH answer on ENET check cable HU on IPs ENET seated temporary SSH on gateway IP noted SSH must already be unlocked by your tooling MDeck does not open SSH no Enavevo route Stop if not Never guess a car or force a copy Note train framework hashes clashing folder then stop Close Copy details no GUI note it yourself Check again',
 'states/11-strobe-ready': 'Strobe (parked only) 265 Front rear rail 2021 LCI art 2021 LCI lineart your car is pre-LCI likeness unverified Parked gear P speed 0 Start enabled confirm first Back default shipped gates OFF no interlock example native gate concept',
 'states/13-updates-explains': 'Updates 273 reserved Check now explains installs nothing no update channel in v1 Back default example',
 'states/18-installer-firstopen': 'Bundle 9.3.17-rc1 slim 8.9 MB 120 entries full 18.7 MB 215 entries First open check parked one app at a time 260 Gauges To open 264 Fault codes HealthOwlFS first-open unproven 265 Strobe (parked only) gates OFF example not car-proven Copy summary no GUI Restore backup manual SSH',
 'states/20-installer-foreign': 'Bundle 9.3.17-rc1 slim 8.9 MB 120 entries full 18.7 MB 215 entries Refused nothing changed foreign connector diagbridge do not delete it personal-only --allow-personal-only Close Copy details no GUI note it yourself example refusal itself changed nothing',
 'states/23-onboard-scan-busy': 'First scan example Gateway busy example Run first scan disabled Later default exact-36 seed shipped example guide concept',
 'states/02-boost-loading': 'Gauges Reading both banks no answer example shipped 260 right bank 0x12 only',
 'states/02-boost-stale': 'Gauges Left bank stale balance unknown no answer example shipped 260 right bank 0x12 only',
 'states/04-livedata-stale': 'Live Data Mock some stale no answer not live example display only not tappable',
 'states/17-installer-error': 'Bundle 9.3.17-rc1 slim 8.9 MB 120 entries full 18.7 MB 215 entries Stopped safely A file did not verify Restore backup before retrying Copy incomplete restore replaced folders via SSH Parked only restore backup byte-for-byte restart iDrive confirm foreign NBT-AAD detected No half-installed set stays Close Restore backup Try again',
}
# every final PNG in design/ and its exact pixel size
SCREEN_DIMS = {f'{i:02d}': (1440,540) for i in range(1,14)}
SCREEN_DIMS.update({
 '14-installer-inventory': (1280,800), '15-installer-dryrun': (1280,800),
 '16-installer-backup': (1280,800), '17-installer-progress': (1280,800),
 '18-installer-verify': (1280,800), '19-installer-rollback': (1280,800),
 '20-installer-gate': (1280,800),
 '21-onboard-welcome': (1440,540), '22-onboard-touch': (1440,540),
 '23-onboard-scan': (1440,540), '24-onboard-accent': (1440,540),
 '25-onboard-done': (1440,540), 'hero-car': (1440,540),
})
# filename stems for 01-13 (dims keyed by stem in checker)
SCREEN_FILES = {
 '01-launcher': (1440,540), '02-boost': (1440,540), '03-fullscan': (1440,540),
 '04-livedata': (1440,540), '05-settings': (1440,540),
 '06-scan-progress': (1440,540), '07-fault-detail': (1440,540),
 '08-boost-warning': (1440,540), '09-diagnostics-busy': (1440,540),
 '10-launch': (1440,540), '11-strobe': (1440,540),
 '12-service-tools': (1440,540), '13-updates': (1440,540),
}
SCREEN_FILES.update({k:v for k,v in SCREEN_DIMS.items() if '-' in k})
TEXT_PAIRS += [
 ('primary label (bg) on accent', BG, ACC, 'body'),
 ('primary sub on accent', (10,40,70), ACC, 'body'),
 # Phase 6: pairings actually drawn on disabled/warning surfaces
 ('dim on disabled-fill', DIM, (13,17,24), 'body'),
 ('warn on disabled-fill', WARN, (13,17,24), 'body'),
 ('muted on warn-fill', MUT, WARNFILL, 'body'),
 ('accent on warn-fill', ACC, WARNFILL, 'body'),
]

# ---- Phase 5: focus order maps (controller rotate order + touch parity) ----
# order = rotate sequence (clamped at both ends, input.KeyRow.rotate; no
# wrap). default = focused on entry. disabled = touch targets that are
# visible but NOT focusable/activatable in the rendered state, with the
# reason shown on tap; they must still be explained, never silent.
# back = BACK key destination (escape from every screen; no traps).
# Phase 12 fix2 (C12-03): order is spatial reading order on every
# screen. Default-last is allowed only for the named primary-right
# dialogs (21 Start, 22 Next, 25 Open Gauges: reverse detent reaches
# the secondary) and installer desktop screens (Tab wraps; the HU
# clamped-rotate model does not apply to a PC wizard). Checker
# enforces spatial order + that exception list.
# Status-only rows (AirPlay; Android Auto = foreign NBT-AAD via
# NBTApps, detection-only, never managed by MDeck) are in NO target list
# and NO focus order: status-only, never toggles (checker asserts this).
def _f(order, default, back, disabled=None):
    return {'order': list(order), 'default': default, 'back': back,
            'disabled': dict(disabled or {})}

FOCUS = {
 '01-launcher': _f(['Gauges', 'Fault codes', 'Live Data', 'Launch',
                    'Service', 'Tools'], 'Gauges',
                   'BMW home (exit MDeck)'),
 '02-boost': _f(['centre card'], 'centre card', '01-launcher'),
 '03-fullscan': _f([f'ECU{i+1}' for i in range(36)] + ['Rescan'],
                   'ECU1', '01-launcher'),
 '04-livedata': _f(['Oil', 'Coolant', 'Boost', 'Oil pressure',
                    'Intake air', 'Gearbox'], 'Oil', '01-launcher'),
 '05-settings': _f(['Accent', 'M Dark', 'Graphite', 'Copper',
                    'Cluster map', 'Diagnostics', 'Apply'], 'Accent',
                   '01-launcher'),
 '06-scan-progress': _f(['Cancel'], 'Cancel',
                        '03-fullscan (stop scan, partial labelled)'),
 '07-fault-detail': _f(['BDC', 'Head Unit', '34 others',
                        'Save snapshot'], 'BDC', '03-fullscan'),
 '08-boost-warning': _f(['centre card'], 'centre card', '01-launcher'),
 '09-diagnostics-busy': _f(['Back', 'Retry later'], 'Back',
                           '01-launcher'),
 '10-launch': _f(['0-100 km/h', '100-200 km/h', 'Arm timer', 'Reset',
                  'Back'], '0-100 km/h', '01-launcher'),
 '11-strobe': _f(['Back'], 'Back', '01-launcher',
                 {'Start': 'gate blocked: park to enable'}),
 '12-service': _f(['Save diagnostics', 'Pull logs', 'Service reset',
                   'Clear faults'], 'Save diagnostics', '01-launcher'),
 # 13: Back is default; Check now only explains (refusal, C-09).
 # Default-last is allowed only for the named primary-right
 # dialogs below (21 Start, 22 Next, 25 Open Gauges) plus
 # installer Tab-wrap; every other default is spatial-first or
 # the safe element (see exception list above, C19-04).
 '13-updates': _f(['Back'], 'Back', '01-launcher',
                  {'Check now': 'future: explains, installs nothing'}),
 '21-onboard-welcome': _f(['Skip guide', 'Start'], 'Start',
                          'Gauges (260), guide skipped'),
 '22-onboard-touch': _f(['Tap demo', 'Back', 'Next'], 'Next',
                        '21-onboard-welcome'),
 '23-onboard-scan': _f(['Later', 'Run first scan'], 'Later',
                       '22-onboard-touch'),
 '24-onboard-accent': _f(['M Dark', 'Graphite', 'Copper', 'Back',
                          'Use accent'], 'M Dark', '23-onboard-scan'),
 '25-onboard-done': _f(['Accent again', 'Open Gauges'], 'Open Gauges',
                       '24-onboard-accent'),
 '14-installer-inventory': _f(['Close', 'Check again', 'Review changes'],
                              'Review changes', 'Close installer'),
 '15-installer-dryrun': _f(['Back', 'Print plan', 'Make backup'],
                           'Print plan', '14-installer-inventory'),
 # Base 16 is the pre-verification state: Start is visible-disabled
 # (locked until backup verified), default is safe Back (C11-02).
 '16-installer-backup': _f(['Back', 'Change folder'], 'Back',
                           '15-installer-dryrun',
                           {'Start install':
                            'locked until backup verified'}),
 '17-installer-progress': _f(['Cancel safely'], 'Cancel safely',
                             'none while writing: Cancel safely only',
                             {'Back (locked)':
                              'back locked while writing; Cancel safely '
                              'is the escape'}),
 '18-installer-verify': _f(['Restore backup', 'Copy summary', 'Done'],
                           'Done', 'Done (close installer)'),
 '19-installer-rollback': _f(['Keep MDeck', 'Restore backup'],
                             'Keep MDeck', 'Keep MDeck (close, no restore)'),
 '20-installer-gate': _f(['Copy details', 'Close'], 'Close',
                         'Close installer'),
}

# ---- Phase 5: day palette (night = TEXT_PAIRS above, unchanged) ----
# Day is a light palette for glare, same semantic roles. Every pairing
# mirrors a night pairing so the checker re-checks both modes 36/36.
D_BG=(233,238,244); D_PANEL=(255,255,255); D_PANEL2=(219,232,246)
D_TXT=(13,22,36); D_MUT=(52,68,88); D_DIM=(70,86,106)
D_ACC=(0,84,168); D_OK=(0,100,60); D_FAULT=(178,16,52); D_WARN=(138,62,0)
D_FAULTFILL=(252,228,233); D_WARNFILL=(252,240,214); D_SWATCHPILL=(13,22,36)
DAY_TEXT_PAIRS = [(f'day {n} on {b}',fg,bg,cls)
  for n,fg in [('text',D_TXT),('muted',D_MUT),('dim',D_DIM),('accent',D_ACC),
               ('ok',D_OK),('fault',D_FAULT),('warn',D_WARN)]
  for b,bg in [('bg',D_BG),('panel',D_PANEL),('panel-focus',D_PANEL2)]
  for cls in ['body']] + [
  ('day fault on fault-fill',D_FAULT,D_FAULTFILL,'body'),
  ('day warn on warn-fill',D_WARN,D_WARNFILL,'body'),
  ('day text on fault-fill',D_TXT,D_FAULTFILL,'body'),
  ('day text on warn-fill',D_TXT,D_WARNFILL,'body'),
  ('day text on swatch-pill',(255,255,255),D_SWATCHPILL,'body'),
  ('day dim on panel (footer right)',D_DIM,D_PANEL,'body'),
  ('day accent headline on panel',D_ACC,D_PANEL,'large'),
  ('day fault headline on panel',D_FAULT,D_PANEL,'large'),
  ('day warn headline on warn-fill',D_WARN,D_WARNFILL,'large'),
  ('day primary label (white) on accent',(255,255,255),D_ACC,'body'),
  ('day primary sub on accent',(214,232,250),D_ACC,'body'),
  # Phase 11: parity with night additions (disabled/warn surfaces)
  ('day dim on disabled-fill',D_DIM,(226,232,240),'body'),
  ('day warn on disabled-fill',D_WARN,(226,232,240),'body'),
  ('day muted on warn-fill',D_MUT,D_WARNFILL,'body'),
  ('day accent on warn-fill',D_ACC,D_WARNFILL,'body'),
]

# ---- Phase 5: extra state renders (design/states/), exact pixels ----
STATE_FILES = {
 # Phase 11 day completeness: every screen has a day render in states/
 # (01/02 hand-rendered Phase 5; 03-25 palette-swap renders, render_day.py)
 **{f'states/{s}-day': (1280,800) if s[:2] in
    ('14','15','16','17','18','19','20') else (1440,540)
    for s in ('01-launcher','02-boost','03-fullscan','04-livedata',
              '05-settings','06-scan-progress','07-fault-detail',
              '08-boost-warning','09-diagnostics-busy','10-launch',
              '11-strobe','12-service-tools','13-updates',
              '14-installer-inventory','15-installer-dryrun',
              '16-installer-backup','17-installer-progress',
              '18-installer-verify','19-installer-rollback',
              '20-installer-gate','21-onboard-welcome',
              '22-onboard-touch','23-onboard-scan',
              '24-onboard-accent','25-onboard-done')},
 # Phase 11 state-coverage additions (render_states11.py)
 'states/11-strobe-ready': (1440,540),
 'states/13-updates-explains': (1440,540),
 'states/18-installer-firstopen': (1280,800),
 'states/20-installer-foreign': (1280,800),
 'states/23-onboard-scan-busy': (1440,540),
 'states/02-boost-loading': (1440,540),
 'states/02-boost-stale': (1440,540),
 'states/04-livedata-stale': (1440,540),
 'states/03-fullscan-partial': (1440,540),
 'states/10-launch-gate-moving': (1440,540),
 'states/12-service-busy': (1440,540),
 'states/14-installer-nocar': (1280,800),
 'states/17-installer-error': (1280,800),
}

# Phase 11: declared words for day renders (drawn: HU footer tag +
# 10:43 clock; installer tag under content, no clock on desktop mock)
for _s in ('03-fullscan','04-livedata','05-settings','06-scan-progress',
           '07-fault-detail','08-boost-warning','09-diagnostics-busy',
           '10-launch','11-strobe','12-service-tools','13-updates',
           '21-onboard-welcome','22-onboard-touch','23-onboard-scan',
           '24-onboard-accent','25-onboard-done'):
    STATE_WORDS.setdefault(f'states/{_s}-day',
                           'Day concept 10:43 switch trigger TBD example values')
for _s in ('14-installer-inventory','15-installer-dryrun',
           '16-installer-backup','17-installer-progress',
           '18-installer-verify','19-installer-rollback',
           '20-installer-gate'):
    STATE_WORDS.setdefault(f'states/{_s}-day',
                           'Day concept switch trigger TBD example values '
                           'Bundle 9.3.17-rc1 slim 8.9 MB 120 entries '
                           'full 18.7 MB 215 entries')

# Phase 14: onboarding bookend day renders draw the same bundle
# subtitle as night; declare it so a bump cannot drift day-only.
for _s in ('21-onboard-welcome', '25-onboard-done'):
    STATE_WORDS[f'states/{_s}-day'] += ' bundle 9.3.17-rc1'

# C15-01/CD14-01: day variants of 14/16 draw the same SSH
# precondition line as night (render_day palette swap); declare it.
for _s in ('14-installer-inventory', '16-installer-backup'):
    STATE_WORDS[f'states/{_s}-day'] += ' SSH must already be unlocked by your tooling MDeck does not open SSH no Enavevo route Stop if not'

# C15-03: hero day variants 11/21/25 draw the same LCI caption
# as night (palette swap); declare it so the checker covers them.
STATE_WORDS['states/11-strobe-day'] += \
    ' 2021 LCI lineart your car is pre-LCI likeness unverified'
for _s in ('21-onboard-welcome', '25-onboard-done'):
    # drawn: subtitle art_short + footer_caption (likeness clause
    # in-frame since Phase 19 Fix2, C19-02; day inherits ob_*)
    STATE_WORDS[f'states/{_s}-day'] += \
        ' 2021 LCI lineart your car pre-LCI likeness unverified'

# Phase 19: unit truth declared where drawn (temps are degC, bank
# delta is psi; checker unit_truth_issues bans bare-degree and
# unit-less delta in sources + declared words).
for _s in ('01-launcher', '04-livedata', '10-launch'):
    STATE_WORDS[f'states/{_s}-day'] += ' Oil 104 °C'
for _s in ('02-boost', '08-boost-warning'):
    STATE_WORDS[f'states/{_s}-day'] += \
        ' delta psi Oil 104 °C coolant 96 °C'
STATE_WORDS['states/02-boost-loading'] += \
    ' delta -- psi Oil coolant °C'
STATE_WORDS['states/02-boost-stale'] += \
    ' delta -- psi Oil 104 °C coolant 96 °C'
STATE_WORDS['states/04-livedata-stale'] += ' Oil 104 °C'

# C13-03: footer input legend is plain DISPLAY ONLY text on every
# HU/onboarding screen + HU state render (never button-styled chips;
# checker footer_legend_issues parses the footer sources). Screens
# with a status rail draw DISPLAY ONLY twice (rail + footer legend).
for _s in list(WORDS):
    WORDS[_s] += (' Display only footer legend not tappable'
                  ' touch unverified Tap? controller first')
for _s in list(STATE_WORDS):
    if _s[7:9] not in ('14', '15', '16', '17', '18', '19', '20'):
        STATE_WORDS[_s] += (' Display only footer legend not tappable'
                            ' touch unverified Tap? controller first')

# C14-03: installer rows + step rail are status only, labelled
# on every installer screen/state/day render (i_shell line +
# STEPS · DISPLAY ONLY rail head); declare it everywhere drawn.
for _s in list(INSTALLER_WORDS):
    INSTALLER_WORDS[_s] += ' Rows steps status only not clickable'
for _s in list(STATE_WORDS):
    if _s[7:9] in ('14', '15', '16', '17', '18', '19', '20'):
        STATE_WORDS[_s] += ' Rows steps status only not clickable'

# C13-02: primary-fill guard covers rendered state variants, not
# just the 25 base screens. (state, button, rect, expected fill)
# Rule: HU primaries never blue-filled; installer primaries filled
# except destructive Restore backup, which is NEVER filled on any
# screen/state (19 + 17-error + 18 states agree) and never default.
STATE_FILL_TARGETS = [
    ('states/02-boost-loading', 'centre card', (590, 64, 850, 486), 'none'),
    ('states/02-boost-stale', 'centre card', (590, 64, 850, 486), 'none'),
    ('states/03-fullscan-partial', 'Rescan', (840, 400, 1140, 488), 'none'),
    ('states/10-launch-gate-moving', 'Arm timer', (196, 352, 556, 440), 'none'),
    ('states/11-strobe-ready', 'Start', (196, 352, 556, 440), 'none'),
    ('states/12-service-busy', 'Save diagnostics', (196, 100, 1108, 184), 'none'),
    ('states/13-updates-explains', 'Check now', (196, 352, 556, 440), 'none'),
    ('states/23-onboard-scan-busy', 'Later', (196, 386, 420, 474), 'none'),
    ('states/23-onboard-scan-busy', 'Run first scan', (620, 386, 1140, 474), 'none'),
    ('states/14-installer-nocar', 'Close', _B, 'none'),
    ('states/14-installer-nocar', 'Copy details', _S, 'none'),
    ('states/14-installer-nocar', 'Check again', _P, 'filled'),
    ('states/17-installer-error', 'Close', _B, 'none'),
    ('states/17-installer-error', 'Restore backup', _S, 'none'),
    ('states/17-installer-error', 'Try again', _P, 'none'),
    ('states/18-installer-firstopen', 'Restore backup', _B, 'none'),
    ('states/18-installer-firstopen', 'Copy summary', _S, 'none'),
    ('states/18-installer-firstopen', 'Done', _P, 'filled'),
    ('states/20-installer-foreign', 'Copy details', _S, 'none'),
    ('states/20-installer-foreign', 'Close', _P, 'filled'),
]

# ---- Phase 5 cycle 2: state-variant focus (loading/stale/error/busy/gate)
# Every one of the 25 screens x 5 states = 125 cells is declared exactly
# once, matching the SCREEN-SPECS state matrix (gen_screen_specs asserts
# the N/A set cannot drift):
#   focus    99 cells: resting variant; order = base FOCUS order (or the
#            variant `elements` override, for state renders whose button
#            labels differ: 14-nocar, 17-error) minus `disabled`, relative
#            order preserved; `default` None = base default. Disabled =
#            visible, not focusable/activatable, tap explains the reason.
#   redirect  6 cells: variant is not a resting state of this screen; it
#            lands on another screen/state whose focus is checked there.
#   na       20 cells: truly impossible, reason required.
# Rules the checker enforces on every focus variant: completeness
# (order+disabled = elements exactly once), default focusable, rotate
# +/-1 clamped reaches all, BACK declared/not self, disabled reasons,
# status-only rows never elements, and destructive rows (Clear faults /
# Service reset / Restore backup) are NEVER the default in any variant.
# Where a state makes every action inert, the escape/active row stays
# focusable as the wait/explain element (12-busy, 16-busy, 18-loading)
# so no variant is a focus trap.
STATES = ('loading', 'stale', 'error', 'busy', 'gate')
NEVER_DEFAULT = ('Clear faults', 'Service reset', 'Restore backup',
                 'Reset', 'Check now', 'Retry later',
                 # C11-02: consequential actions are never the
                 # default focus on entry, base or variant.
                 'Arm timer', 'Run first scan', 'Start install',
                 'Make backup')
# QA p5c2: in a non-ready state variant, write/arm primaries are
# destructive defaults too -- Apply / Use M Dark / strobe Start
# previously passed the checker as variant defaults. Start
# install / Make backup / Arm timer are already in NEVER_DEFAULT
# above (C11-02), so they are not repeated here (C20-04). (Base
# normal-state defaults may be the primary action; variants may
# not.)
STATE_NEVER_DEFAULT = NEVER_DEFAULT + (
    'Apply', 'Use M Dark', 'Start (disabled)')  # strobe Start; plain
    # 'Start' is the harmless 21-onboard-welcome button

def _sv(disabled=None, default=None, back=None, elements=None):
    return {'kind': 'focus', 'disabled': dict(disabled or {}),
            'default': default, 'back': back, 'elements': elements}
def _na(reason):
    return {'kind': 'na', 'reason': reason}
def _redir(screen, state, reason):
    return {'kind': 'redirect', 'screen': screen, 'state': state,
            'reason': reason}

STATE_FOCUS = {
 '01-launcher': {  # tiles always open; stats degrade, focus does not
  'loading': _sv(), 'stale': _sv(), 'error': _sv(), 'busy': _sv(),
  'gate': _na('launcher arms nothing; gates live in 10/11/12/13')},
 '02-boost': {
  'loading': _sv(), 'stale': _sv(), 'error': _sv(), 'busy': _sv(),
  'gate': _na('read-only gauge, nothing to arm')},
 '03-fullscan': {
  'loading': _redir('06-scan-progress', 'loading',
                    'running scan is screen 06, Cancel only'),
  'stale': _sv(), 'error': _sv(), 'busy': _sv(),  # Rescan tap -> 09
  'gate': _na('read-only; lease/foreground refusals show as busy')},
 '04-livedata': {
  'loading': _sv(), 'stale': _sv(), 'error': _sv(), 'busy': _sv(),
  'gate': _na('read-only; graph detail is parked-only interaction')},
 '05-settings': {
  'loading': _sv({'M Dark': 'reading current accent',
                  'Graphite': 'reading current accent',
                  'Copper': 'reading current accent',
                  'Apply': 'reading current accent'}),
  'stale': _sv(), 'error': _sv(),
  'busy': _sv({'Apply': 'MTools busy; try again'}),
  'gate': _sv({'Apply': 'park to enable'})},
 '06-scan-progress': {
  'loading': _sv(), 'stale': _sv(),
  'error': _redir('03-fullscan', 'error',
                  'step-aside/cancel lands on 03 partial'),
  'busy': _sv(),
  'gate': _na('Cancel/BACK always allowed, never gated')},
 '07-fault-detail': {  # Save only when the snapshot is current
  'loading': _sv({'Save snapshot': 'detail still reading'}, 'BDC'),
  'stale': _sv({'Save snapshot': 'snapshot stale; re-read first'}, 'BDC'),
  'error': _sv({'Save snapshot': 'detail not current'}, 'BDC'),
  'busy': _sv({'Save snapshot': 'diagnostics busy; try again'}, 'BDC'),
  'gate': _sv()},  # clear is absent here by design, nothing to disable
 '08-boost-warning': {
  'loading': _sv(), 'stale': _sv(), 'error': _sv(), 'busy': _sv(),
  'gate': _na('read-only; alert enable is a parked settings decision')},
 '09-diagnostics-busy': {
  'loading': _na('this is the waiting state itself'),
  'stale': _na('no values shown'),
  'error': _sv(default='Back'), 'busy': _sv(default='Back'),
  'gate': _na('nothing armed')},
 '10-launch': {  # non-ready: Arm/chips/Reset locked, default Back
  'loading': _sv({'Arm timer': 'checking gate witnesses',
                  '0-100 km/h': 'locked until gate passes',
                  '100-200 km/h': 'locked until gate passes',
                  'Reset': 'locked until gate passes'}, 'Back'),
  'stale': _sv({'Arm timer': 'gate witness stale',
                '0-100 km/h': 'locked until gate passes',
                '100-200 km/h': 'locked until gate passes',
                'Reset': 'locked until gate passes'}, 'Back'),
  'error': _sv({'Arm timer': 'speed source lost',
                '0-100 km/h': 'locked until gate passes',
                '100-200 km/h': 'locked until gate passes',
                'Reset': 'locked until gate passes'}, 'Back'),
  'busy': _sv({'Arm timer': 'diagnostics busy; try again',
               '0-100 km/h': 'locked until gate passes',
               '100-200 km/h': 'locked until gate passes',
               'Reset': 'locked until gate passes'}, 'Back'),
  'gate': _sv({'Arm timer': 'park to enable',
               '0-100 km/h': 'locked while moving',
               '100-200 km/h': 'locked while moving',
               'Reset': 'park to use'}, 'Back')},
 '11-strobe': {  # Start disabled until gate positively passes
  'loading': _sv({'Start': 'checking gate witnesses'}),
  'stale': _sv({'Start': 'gate witness older than 2 s'}),
  'error': _sv({'Start': 'refused; hand-back first'}),
  'busy': _sv({'Start': 'diagnostics busy; try again'}),
  'gate': _sv({'Start': 'gate blocked: park to enable'})},
 '12-service': {
  'loading': _sv({'Pull logs': 'reading job status',
                  'Service reset': 'reading job status',
                  'Clear faults': 'reading job status'}),
  'stale': _sv({'Clear faults': 'snapshot stale; re-read'}),
  'error': _sv(),
  'busy': _sv({'Pull logs': 'wait for save to finish',
               'Service reset': 'wait for save to finish',
               'Clear faults': 'wait for save to finish'},
              back='01-launcher (waits for the job, then leaves)'),
  'gate': _sv({'Service reset': 'park to enable',
               'Clear faults': 'park to enable'})},
 '13-updates': {  # Check now always explains only; Back default
  'loading': _sv({'Check now': 'future: explains, installs nothing'},
                 'Back'),
  'stale': _sv({'Check now': 'future: explains, installs nothing'},
               'Back'),
  'error': _sv({'Check now': 'future: explains, installs nothing'},
               'Back'),
  'busy': _sv({'Check now': 'future: explains, installs nothing'},
              'Back'),
  'gate': _sv({'Check now': 'future: explains, installs nothing'},
              'Back')},
 '14-installer-inventory': {
  'loading': _sv({'Check again': 'inventory running',
                  'Review changes': 'inventory running'}, 'Close'),
  'stale': _sv({'Review changes': 'inventory stale; check again'},
               'Check again'),
  'error': _sv(default='Check again',
               elements=['Close', 'Copy details', 'Check again']),
  'busy': _sv({'Check again': 'install lock held',
               'Review changes': 'install lock held'}, 'Close'),
  'gate': _redir('20-installer-gate', 'gate',
                 'unknown train lands on the fail-closed gate screen')},
 '15-installer-dryrun': {
  'loading': _sv({'Print plan': 'plan still building',
                  'Make backup': 'plan still building'}, 'Back'),
  'stale': _sv({'Print plan': 'plan invalid; recheck first',
                'Make backup': 'inventory changed; recheck first'},
               'Back'),
  'error': _sv({'Print plan': 'no valid plan',
                'Make backup': 'no valid plan'}, 'Back'),
  'busy': _sv({'Print plan': 'install lock held',
               'Make backup': 'install lock held'}, 'Back'),
  'gate': _sv({'Make backup': 'confirm optional apps first'}, 'Back')},
 '16-installer-backup': {
  'loading': _sv({'Start install': 'backup not verified yet'}, 'Back'),
  'stale': _sv({'Start install': 're-verifying backup'}, 'Back'),
  'error': _sv({'Start install': 'backup failed; retry copy'},
               'Change folder'),
  'busy': _sv({'Change folder': 'copying backup',
               'Start install': 'backup copying'}, 'Back',
              back='15-installer-dryrun (after copy finishes/fails)'),
  'gate': _sv({'Start install':
               'confirm park / head unit on / do not unplug'}, 'Back')},
 '17-installer-progress': {
  'loading': _sv({'Back (locked)': 'back locked while writing'}),
  'stale': _redir('17-installer-progress', 'error',
                  'watchdog expiry lands on the stopped-safely error'),
  'error': _sv(default='Close',
               elements=['Close', 'Restore backup', 'Try again']),
  'busy': _sv({'Back (locked)': 'back locked while writing'}),
  'gate': _sv({'Back (locked)': 'back locked while writing'})},
 '18-installer-verify': {
  'loading': _sv({'Restore backup': 'still verifying',
                  'Copy summary': 'still verifying'}),
  'stale': _sv(),
  'error': _redir('17-installer-progress', 'error',
                  'verify fail uses the 17 error layout'),
  'busy': _sv({'Restore backup': 'still verifying',
               'Copy summary': 'still verifying'}),
  'gate': _sv()},  # Restore opens the 19 confirm, never restores here
 '19-installer-rollback': {
  'loading': _sv({'Restore backup': 'reading backup contents'}),
  'stale': _sv(),
  'error': _sv({'Restore backup': 'restore failed; backup kept'}),
  'busy': _redir('17-installer-progress', 'busy',
                 'restoring uses the 17 progress layout'),
  'gate': _sv()},
 '20-installer-gate': {
  'loading': _sv({'Copy details': 'reading version'}, 'Close'),
  'stale': _na('found train is a static read; Check again re-reads it'),
  'error': _sv(),
  'busy': _na('no job running, nothing was started'),
  'gate': _sv()},
 '21-onboard-welcome': {
  'loading': _sv(), 'stale': _sv(), 'error': _sv(),
  'busy': _na('no job running'),
  'gate': _na('nothing armed here; scan step 23 carries the gate')},
 '22-onboard-touch': {
  'loading': _na('static demo, no car data'),
  'stale': _na('nothing to go stale'),
  'error': _sv({'Tap demo': 'touch demo unresponsive; use controller'},
               'Next'),
  'busy': _na('no job running'),
  'gate': _na('nothing armed')},
 '23-onboard-scan': {
  'loading': _sv({'Run first scan': 'checking gateway'}, 'Later'),
  'stale': _sv({'Run first scan': 're-checking gateway'}, 'Later'),
  'error': _sv({'Run first scan': 'gateway check failed'}, 'Later'),
  'busy': _sv({'Run first scan': 'gateway busy; try again'}, 'Later'),
  'gate': _sv({'Run first scan': 'park to enable'}, 'Later')},
 '24-onboard-accent': {
  'loading': _sv({'M Dark': 'reading current accent',
                  'Graphite': 'reading current accent',
                  'Copper': 'reading current accent',
                  'Use accent': 'reading current accent'}, 'Back'),
  'stale': _sv({'Use accent': 're-reading current accent'}, 'M Dark'),
  'error': _sv(default='M Dark'),
  'busy': _sv({'Use accent': 'MTools busy; try again'}, 'M Dark'),
  'gate': _sv({'Use accent': 'park to enable'}, 'M Dark')},
 '25-onboard-done': {
  'loading': _sv(),
  'stale': _na('static summary of install-time facts, labelled as such'),
  'error': _sv({'Open Gauges': 'Gauges entry missing; installer verify'},
               'Accent again'),
  'busy': _na('no job running'),
  'gate': _na('nothing armed')},
}
