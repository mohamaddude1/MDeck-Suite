#!/usr/bin/env python3
"""MDeck Phase 3: launcher (new hero, targets in design zone x180..1140;
proven key row x316..1124 only, touch beyond it UNVERIFIED)
+ screens 10-13. Reuses render2 design system; geometry in layout.py."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import render2 as R
from render2 import *
from hero import render_car
import hero_art

_hero=None
def hero_paste(im,x,y,w):
    global _hero
    if _hero is None or _hero.width!=w*S: _hero=render_car(w*S)
    im.paste(_hero,(x*S,y*S),_hero)

def rail(d,lines):
    """Right rail x1154..1402: visual status only, never tappable (dead zone)."""
    rr(d,(1154,64,1402,486),20,fill=BG,outline=(30,38,50))
    txt(d,1180,88,'STATUS',XB(15),DIM,spacing=3)
    y=124
    for label,val,col in lines:
        txt(d,1180,y,label,SB(15),MUT); txt(d,1180,y+22,val,B(19),col); y+=86
    txt(d,1180,440,'DISPLAY ONLY',XB(15),WARN,spacing=1)
    txt(d,1180,464,'not tappable',SB(15),MUT)

def launcher3():
    im,d=canvas(); header(d,'Home','Native concept · example',WARN)
    rr(d,(38,64,640,486),20,fill=PANEL,outline=LINE)
    txt(d,66,84,hero_art.eyebrow(),XB(15),ACC,spacing=2)
    txt(d,66,104,'M5',XB(54),TXT); txt(d,66+tw(d,'M5 ',XB(54)),104,'F90',XB(54),ACC)
    txt(d,68,162,hero_art.caption(),SB(15),MUT)
    hero_art.hero_side_paste(im,(58,196,620,424),S)
    txt(d,66,438,'36 ECUs',B(17),TXT); txt(d,176,438,'·',B(17),DIM)
    txt(d,196,438,'34 clear',B(17),OK); txt(d,292,438,'·',B(17),DIM)
    txt(d,312,438,'2 faults',B(17),FAULT); txt(d,412,438,'· example',B(17),DIM)
    tiles=[('boost','Gauges','example 18.4 / 18.1 psi'),('scan','Fault codes','example · 2 faults'),
           ('live','Live Data','example · no connector'),('launch','Launch','example · parked setup'),
           ('tools','Service','example · save / pull'),('gear','Tools','example · M Dark · 266')]
    for i,(k,name,stat) in enumerate(tiles):
        col,row=i%2,i//2; x=662+col*246; y=64+row*144; box=(x,y,x+232,y+132)
        rr(d,box,18,fill=PANEL2 if i==0 else PANEL,outline=LINE)
        icon(d,k,x+40,y+42)
        txt(d,x+24,y+70,name,XB(26),TXT)
        txt(d,x+24,y+104,stat,B(15),ACC if i==0 else MUT)
        if i==0: focus(d,box,18)
    rail(d,[('Oil (example)','104°',WARN),('Faults (example)','2 present',FAULT),
            ('NBT-AAD foreign (ex.)','Detection only',WARN)])
    footer(d,[('Tap','open'),('Rotate','choose'),('Press','open'),('Back','return')],'Native concept · not shipped menus · example values')
    save(im,'01-launcher.png')

def shell(crumb,status,dot=OK):
    im,d=canvas(); header(d,crumb,status,dot)
    rr(d,(38,64,182,486),20,fill=PANEL,outline=LINE)   # visual-only left rail
    rr(d,(196,64,1140,486),20,fill=PANEL,outline=LINE)
    return im,d

def bigbtn(d,box,label,focused=False,enabled=True,sub=None,primary=False):
    # Phase 12 (R-CD-1): HU primary has NO blue fill -- upstream DescFile
    # buttons are blank image 58261 over dark pak tiles; accent upstream
    # recolours knob ring / Active frame outlines only. Primary marker
    # is a blue left spine (dim when disabled); blue ring = focus.
    rr(d,box,16,fill=PANEL2 if enabled else (13,17,24),outline=LINE if enabled else (30,38,50))
    if primary:
        rr(d,(box[0]+10,box[1]+18,box[0]+16,box[3]-18),3,
           fill=ACC if enabled else (35,48,64))
    col=TXT if enabled else MUT
    txt(d,(box[0]+box[2])/2,box[1]+(18 if sub else 28),label,XB(24),col,anchor='ma')
    if sub: txt(d,(box[0]+box[2])/2,box[1]+52,sub,SB(15),MUT if enabled else WARN,anchor='ma')
    if focused: focus(d,box,16)

def launch():
    im,d=shell('Home  ›  Launch','Parked · 0 km/h · example',WARN)
    txt(d,110,110,'0–100',XB(26),ACC,anchor='ma'); txt(d,110,150,'km/h timer',SB(15),MUT,anchor='ma')
    txt(d,228,88,'Launch timer',XB(40),TXT)
    txt(d,790,96,'Best (example)',SB(15),MUT); txt(d,790,120,'3.4 s',XB(40),OK)
    txt(d,920,128,'Last (example) 3.6 s · 4 runs',SB(15),MUT)
    for i,(lab,sel) in enumerate([('0–100 km/h',True),('100–200 km/h',False)]):
        x=196+i*270; box=(x,150,x+256,238)
        rr(d,box,16,fill=PANEL2 if sel else PANEL,outline=LINE,width=1)
        txt(d,x+128,172,lab,XB(28),TXT,anchor='ma')
        if sel:
            # selected = white inner outline + tag; focus = blue
            # ring on perimeter. Default focus is this chip, not Arm.
            rr(d,(box[0]+7,box[1]+7,box[2]-7,box[3]-7),12,outline=TXT,width=3)
            txt(d,x+128,204,'SELECTED',XB(15),TXT,anchor='ma')
            focus(d,box,16)
    txt(d,228,262,'Blue ring = focus · tag = selected · spine = primary.',SB(17),MUT)
    txt(d,228,296,'Arm when parked. Nothing is written to the car.',SB(17),MUT)
    txt(d,790,262,'Speed (example)',SB(15),MUT); txt(d,790,286,'0 km/h',XB(40),TXT)
    rr(d,(790,352,856,364),6,fill=(35,48,64))
    bigbtn(d,(196,352,556,440),'Arm timer',sub='primary · parked only',primary=True)
    bigbtn(d,(570,352,722,440),'Reset',sub='session')
    bigbtn(d,(880,352,1140,440),'Back',sub='home')
    rail(d,[('Gear (example)','P',WARN),('Speed (example)','0 km/h',WARN),('Oil (example)','104°',WARN)])
    footer(d,[('Tap','choose'),('Rotate','choose'),('Press','choose'),('Back','home')],'Example times · parked setup only')
    save(im,'10-launch.png')

def strobe_art(im,d):
    # Phase 12 hero artwork: top view = light-zone pattern preview in
    # the main panel; front/rear views display-only in the left rail.
    # Geometry/targets unchanged (Start/Back boxes, focus default).
    txt(d,110,176,'LIGHTS',XB(15),DIM,anchor='ma')
    hero_art.plate_paste(im,(50,196,170,280),'front',S,
        glow=((0.14,0.55,hero_art.ACC,10),(0.86,0.55,hero_art.ACC,10)))
    txt(d,110,284,'FRONT',XB(15),MUT,anchor='ma')
    hero_art.plate_paste(im,(50,310,170,394),'rear',S,
        glow=((0.14,0.48,hero_art.TAIL,10),(0.86,0.48,hero_art.TAIL,10)))
    txt(d,110,398,'REAR',XB(15),MUT,anchor='ma')
    # Phase 14 (audit C nit): caption adjacent to the front/rear
    # rail art itself, not only under the top-view plate.
    txt(d,110,428,'2021 LCI art',SB(15),DIM,anchor='ma')
    txt(d,1108,140,'Pattern preview · top view',SB(15),MUT,anchor='ra')
    hero_art.plate_paste(im,(648,160,1108,324),'top',S,
        glow=((0.03,0.24,hero_art.ACC,14),(0.03,0.76,hero_art.ACC,14),
              (0.97,0.24,hero_art.TAIL,14),(0.97,0.76,hero_art.TAIL,14)))
    txt(d,228,330,'Preview only — lights off',SB(15),DIM)
    # R-C12-1: front/rear/top set is 2021 LCI lineart; the maintainer's car is
    # pre-LCI. Caption sits under the top-view plate (ends y324,
    # clear of the dark plate in day palette), same screen.
    txt(d,1108,330,hero_art.caption(('front','rear','top')),SB(15),MUT,
        anchor='ra')

def strobe():
    im,d=shell('Home  ›  Strobe (parked only) 265','Gates OFF in bundle',WARN)
    txt(d,110,110,'Park',XB(28),WARN,anchor='ma'); txt(d,110,150,'your call',SB(15),MUT,anchor='ma')
    txt(d,228,88,'Strobe (parked only) 265',XB(40),TXT)
    txt(d,228,140,'Native gate concept. Shipped 265 gates OFF — parked discipline is yours.',SB(16),WARN)
    gates=[('Gear (example)','D — not parked',FAULT),('Speed (example)','0 km/h',WARN),('Lights (example)','Auto',WARN)]
    for i,(n,v,c) in enumerate(gates):
        y=196+i*52
        d.ellipse([228*S,(y+4)*S,244*S,(y+20)*S],fill=c)
        txt(d,260,y,n,B(19),TXT); txt(d,420,y,v,B(19),c)
    strobe_art(im,d)
    bigbtn(d,(196,352,556,440),'Start',enabled=False,sub='park to enable',primary=True)
    bigbtn(d,(570,352,722,440),'Back',focused=True)
    rail(d,[('Shipped gate','OFF — no interlock',FAULT),('Hand-back','STOP in app',ACC),('Pattern','—',DIM)])
    footer(d,[('Tap','choose'),('Rotate','choose'),('Press','choose'),('Back','home')],'Example · menu says parked only · shipped gates OFF, no interlock')
    save(im,'11-strobe.png')

def service():
    # Named Service everywhere (launcher tile, 12-service-busy state,
    # gallery/spec id 12-service); 'Tools' clashes with MTools (266).
    im,d=shell('Home  ›  Service','Example state',WARN)
    txt(d,110,110,'Service',XB(26),ACC,anchor='ma')
    rows=[('Save diagnostics (268)','snapshot on head unit'),('Pull logs','last session · example'),
          ('Service reset (267)','history/CBS write · exact preview · parked'),('Clear faults (extra 105)','DME clear+re-read · personal-only · confirm · parked')]
    for i,(n,sub) in enumerate(rows):
        y=100+i*94; box=(196,y,1108,y+84)  # Phase 13: 84-tall rows
        rr(d,box,16,fill=PANEL2 if i==0 else PANEL,outline=LINE)
        txt(d,228,y+16,n,XB(24),TXT); txt(d,228,y+50,sub,SB(15),MUT)
        txt(d,1076,y+28,'›',XB(24),ACC if i==0 else MUT,anchor='ra')
        if i==0: focus(d,box,16)
    rail(d,[('Faults (example)','2 present',FAULT),('Gateway (example)','Free',WARN),('Writes','Confirm first',WARN)])
    footer(d,[('Tap','open'),('Rotate','choose'),('Press','open'),('Back','home')],'Native concept · writes ask first · example state')
    save(im,'12-service-tools.png')

def updates():
    im,d=shell('Home  ›  Updates','Future · 273 reserved',WARN)
    txt(d,110,110,'273',XB(34),ACC,anchor='ma'); txt(d,110,154,'reserved',SB(15),MUT,anchor='ma')
    txt(d,228,88,'Updates',XB(40),TXT)
    rows=[('MDeck Suite','9.3.13-rc1 slim/full · no update check in v1',WARN),('NBT-AAD foreign','via NBTApps · detection only · not updated by MDeck',WARN),
          ('Last check','never · no check in v1',MUT)]
    for i,(n,v,c) in enumerate(rows):
        y=156+i*62
        txt(d,228,y,n,B(20),TXT); txt(d,228,y+28,v,SB(15),c)
    txt(d,790,156,'Channel',SB(15),MUT); txt(d,790,180,'None in v1',XB(34),TXT)
    txt(d,790,236,'Rollback kept (example)',SB(15),MUT); txt(d,790,260,'Previous build',B(20),WARN)
    bigbtn(d,(196,352,556,440),'Check now',enabled=False,sub='future · explains, installs nothing',primary=True)
    bigbtn(d,(570,352,722,440),'Back',focused=True)
    rail(d,[('Install','Parked only',WARN),('While driving','Never',ACC),('Rollback (example)','Kept',WARN)])
    footer(d,[('Tap','choose'),('Rotate','choose'),('Press','explains'),('Back','home')],'Nothing installs while driving')
    save(im,'13-updates.png')

if __name__=='__main__':
    launcher3(); launch(); strobe(); service(); updates()
