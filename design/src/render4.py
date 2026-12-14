#!/usr/bin/env python3
"""MDeck UI cycle 2: launcher (p3r7 hero) + re-gridded 03/05/06/07.
Every target inside design zone x180..1140 (proven key row x316..1124
only; 49/92 targets extend outside it, touch there UNVERIFIED), >=76x76,
gaps >=10 (geometry mirrored in layout.py, checked by check_ui.py).
Left/right rails are display-only. Reuses render2/render3 design system."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import render2 as R
from render2 import *
from render3 import rail, launcher3
from hero import render_car
from PIL import Image

def left_rail(d,big,small,col=ACC):
    rr(d,(38,64,182,486),20,fill=PANEL,outline=LINE)
    txt(d,110,104,big,XB(30),col,anchor='ma')
    y=152
    for line in small:
        txt(d,110,y,line,SB(15),MUT,anchor='ma'); y+=26
    txt(d,110,440,'DISPLAY ONLY',XB(15),WARN,anchor='ma')
    txt(d,110,464,'not tappable',SB(15),MUT,anchor='ma')

# 03/06 shared grid: 9x4 cells 96x76 at x196..1140, bottom primary bar
GX,GY,DX,DY,CW,CH = 196,56,106,86,96,76
BTN=(840,400,1140,488)   # Rescan / Cancel, 300x88 primary

def scan_grid(d,mode):
    faults={'BDC':'804415','HU':'B7F8E5'}
    for i,name in enumerate(ECUS):
        col,row=i%9,i//9; x=GX+col*DX; y=GY+row*DY; box=(x,y,x+CW,y+CH)
        if mode=='done':
            bad=name in faults
            fill=(46,24,32) if bad else PANEL; tc=FAULT if bad else TXT
            sub=faults[name] if bad else 'clear'; sc=FAULT if bad else OK
            bar=FAULT if bad else None
        else:
            if name in faults: fill,tc,sub,sc,bar=(46,24,32),FAULT,'1 fault',FAULT,FAULT
            elif name=='KAFAS': fill,tc,sub,sc,bar=(46,32,18),WARN,'no ans.',WARN,WARN  # same 23/36 moment as partial
            elif i<23: fill,tc,sub,sc,bar=PANEL,TXT,'clear',OK,None
            elif i==23: fill,tc,sub,sc,bar=PANEL2,TXT,'asking…',ACC,ACC
            else: fill,tc,sub,sc,bar=(13,17,24),DIM,'waiting',DIM,None
        rr(d,box,12,fill=fill,outline=LINE,width=1)
        if bar: rr(d,(x,y+12,x+5,y+64),2,fill=bar)
        txt(d,x+11,y+10,name,XB(16),tc)
        txt(d,x+11,y+44,sub,MO(15) if sub[0].isdigit() else SB(15),sc)

def bottom_bar(d,summary,sub,btn_label,btn_sub,btn_focus=True):
    rr(d,(196,400,826,488),16,fill=PANEL,outline=LINE)
    txt(d,224,418,summary,XB(26),TXT)
    txt(d,224,454,sub,SB(15),MUT)
    rr(d,BTN,16,fill=PANEL2,outline=LINE)
    # HU primary: blue spine, no blue fill (Phase 12, R-CD-1)
    rr(d,(850,418,856,470),3,fill=ACC)
    txt(d,868,428,btn_label,XB(24),TXT)
    txt(d,1112,436,btn_sub,SB(15),MUT,anchor='ra')
    if btn_focus: focus(d,BTN,16)

def fullscan():
    im,d=canvas(); header(d,'Home  ›  Fault codes (264)','Example result')
    left_rail(d,'36',['ECUs','34 clear','2 faults'])
    scan_grid(d,'done')
    rr(d,(196,56,292,132),12,outline=ACC,width=3)  # default ECU1 ring (no spine: cell text)
    rr(d,(193,53,295,135),14,outline=ACC,width=2)
    bottom_bar(d,'34 clear · 2 faults (example)','Exact-36 seed shipped · KOMBI cluster · HU head unit · AMP amplifier','Rescan','read-only ›',btn_focus=False)
    rail(d,[('Faults (example)','2 present',FAULT),('Gateway (example)','Free',WARN),('Scan','Read-only',ACC)])
    footer(d,[('Tap','module'),('Rotate','module'),('Press','open'),('Back','home')],
           'Example codes · native concept · nothing cleared')
    save(im,'03-fullscan.png')

def scan_progress():
    im,d=canvas(); header(d,'Home  ›  Fault codes (264)','Scanning… example',ACC)
    left_rail(d,'23/36',['scanning','gateway held','apps paused'])
    scan_grid(d,'live')
    bottom_bar(d,'Scanning 23 / 36 (example)','20 clear · 2 faults · 1 no answer · faults appear in place','Cancel','tap / press ›')
    rail(d,[('Faults (example)','2 so far',FAULT),('Gateway (example)','Held',WARN),('Scan','Read-only',ACC)])
    footer(d,[('Tap','cancel'),('Rotate','cancel'),('Press','cancel'),('Back','stop scan')],
           'Example · other apps paused · gateway held')
    save(im,'06-scan-progress.png')

def settings():
    im,d=canvas(); header(d,'Home  ›  Tools (266)','Accent · M Dark · example',WARN)
    left_rail(d,'M Dark',['accent','Tools 266','day: concept'])
    # Phase 13: action rows 84 tall, status strips 64 (layout.py).
    rows=[('Accent','M Dark',True,56,84),('AirPlay','Full only',False,148,64),
          ('NBT-AAD foreign','Detected (ex.)',False,220,64),
          ('Cluster map','Unknown · not AA sender',True,292,84),
          ('Diagnostics','Save / pull',True,386,84)]
    for i,(name,val,action,y,h) in enumerate(rows):
        box=(196,y,692,y+h)
        # status-only rows: flat, no card/chevron, explicit pill (C-10)
        if action:
            rr(d,box,16,fill=PANEL2 if i==0 else PANEL,outline=LINE)
        else:
            # status-only: inset flat strip + amber spine, no card,
            # no chevron — must not mimic tappable rows (C11-05)
            rr(d,(212,y+6,676,y+h-6),10,fill=BG,outline=(70,52,16))
            rr(d,(212,y+6,217,y+h-6),2,fill=WARN)
        if name!='Cluster map':
            txt(d,228 if action else 244,y+(10 if not action else 28),name,XB(24),TXT)
        if not action:
            # AirPlay 271 is a personal-only GPL receiver (full bundle only); this
            # native Settings face only reports it. NBT-AAD foreign, detection-only.
            sub=('271 personal-only GPL · STATUS ONLY — NOT TAPPABLE' if name=='AirPlay'
                 else 'Android Auto via NBTApps · detection only — NOT TAPPABLE')
            txt(d,244,y+40,sub,SB(15),WARN)
            vc=WARN
            dx=664-tw(d,val,B(18))-26; d.ellipse([dx*S,(y+26)*S,(dx+12)*S,(y+38)*S],fill=vc)
            txt(d,664,y+20,val,B(18),vc,anchor='ra')
        elif name=='Cluster map':
            # C14-04: no chevron into a setting MDeck cannot source
            # or write yet; row opens the concept explanation only.
            txt(d,228,y+14,name,XB(24),TXT)
            txt(d,228,y+48,'Concept only · source unproven · not AA sender',
                SB(15),WARN)
            txt(d,664,y+32,'Unknown',B(18),MUT,anchor='ra')
        else:
            txt(d,664,y+32,val+'  ›',B(18),ACC if i==0 else MUT,anchor='ra')
        if i==0: focus(d,box,16)
    rr(d,(706,56,1140,470),20,fill=PANEL,outline=LINE)
    txt(d,722,78,'ACCENT',XB(15),ACC,spacing=3)
    txt(d,722,104,'One accent.',XB(36),TXT)
    txt(d,722,148,'Tools-owned apps.',XB(36),TXT)
    sw=[('M DARK',ML,MDK,MR,True),('GRAPHITE',(70,80,94),(45,54,66),(30,36,46),False),
        ('COPPER',(190,120,80),(140,85,55),(95,58,38),False)]
    for i,(name,c1,c2,c3,sel) in enumerate(sw):
        x=722+i*134; box=(x,200,x+124,284)
        m=Image.new('L',(124*S,84*S),0)
        ImageDraw.Draw(m).rounded_rectangle([0,0,124*S-1,84*S-1],radius=14*S,fill=255)
        sw_im=Image.new('RGB',(124*S,84*S),c1); sd=ImageDraw.Draw(sw_im)
        sd.rectangle([41*S,0,82*S,84*S],fill=c2); sd.rectangle([82*S,0,124*S,84*S],fill=c3)
        im.paste(sw_im,(x*S,200*S),m)
        rr(d,box,14,outline=TXT if sel else LINE,width=3 if sel else 1)  # white=selected; blue ring+spine=focus (Accent row)
        if sel:
            rr(d,(x+52,208,x+116,230),6,fill=(10,14,20,220))
            txt(d,x+108,212,'SELECTED',XB(15),TXT,anchor='ra')
        rr(d,(x+8,248,x+8+tw(d,name,XB(15))+16,276),6,fill=(10,14,20,215))
        txt(d,x+16,254,name,XB(15),TXT)
    txt(d,722,300,'Tools (266) repaints its own apps only; baked screens stay.',SB(15),MUT)
    txt(d,722,322,'Selected: inner outline · Focus: blue ring · Day switch TBD',SB(15),WARN)
    # C14-04: /// header/spine + M Dark split are concept motif only;
    # shipped bundle art is motif-free (payload-resources truth).
    txt(d,722,342,'Motif: concept only · shipped art motif-free',SB(15),WARN)
    rr(d,(722,366,1114,454),14,fill=PANEL2,outline=LINE)
    rr(d,(732,384,738,436),3,fill=ACC)  # primary spine, no fill
    txt(d,746,398,'Apply (restarts iDrive)  ›',B(18),TXT)
    rail(d,[('AirPlay','Personal-only',WARN),('NBT-AAD foreign','Detection only',WARN),('Preview (example)','Instant',WARN)])
    footer(d,[('Tap','change'),('Rotate','choose'),('Press','change'),('Back','home')],
           'Native concept · status rows not tappable')
    save(im,'05-settings.png')

def fault_detail():
    im,d=canvas(); header(d,'Fault codes  ›  BDC','Example · 2 faults',FAULT)
    left_rail(d,'2',['faults','present now','clear in Service'],FAULT)
    rr(d,(196,64,640,486),20,fill=PANEL,outline=LINE)
    txt(d,224,88,'0x40',MO(16),ACC); txt(d,224,112,'BDC',XB(54),TXT)
    txt(d,224,182,'Body domain controller',SB(18),MUT)
    txt(d,224,232,'804415',MO(34),FAULT)
    txt(d,224,282,'Present now',B(18),TXT)
    txt(d,224,316,'Clear via extra 105 (personal-only).',SB(16),MUT)
    txt(d,224,342,'Confirm first, parked + 0 km/h.',SB(16),MUT)
    txt(d,224,366,'Snapshot age (example): 2 min',SB(15),MUT)
    rr(d,(224,386,612,474),14,fill=PANEL2,outline=LINE)
    rr(d,(234,404,240,456),3,fill=ACC)  # primary spine, no fill
    txt(d,250,418,'Save snapshot  ›',XB(20),TXT)  # focus default is BDC row (spatial)
    rows=[('BDC','804415',True),('Head Unit','B7F8E5',True),('34 others','clear',False)]
    for i,(n,c,bad) in enumerate(rows):
        y=64+i*110; box=(662,y,1140,y+96)
        rr(d,box,16,fill=(46,24,32) if bad else PANEL,outline=LINE,width=1)
        if bad: rr(d,(662,y+16,667,y+80),2,fill=FAULT)
        txt(d,694,y+26,n,XB(26),FAULT if bad else TXT)
        txt(d,1108,y+32,c,MO(18) if bad else B(18),FAULT if bad else WARN,anchor='ra')
        if i==0: focus(d,box,16)
    txt(d,662,412,'34 others opens full list · 36 ECUs',SB(16),MUT)
    rail(d,[('Faults (example)','2 present',FAULT),('Clearing','In Service',WARN),('Writes','Confirm first',WARN)])
    footer(d,[('Tap','module'),('Rotate','module'),('Press','open'),('Back','scan')],
           'Example codes · nothing cleared')
    save(im,'07-fault-detail.png')

def hero_standalone():
    # Phase 12: sourced F90 lineart (side) on blueprint plate;
    # falls back to the programmatic car when artwork is absent
    # (public checkout). Source/licence: design/HERO-LICENCE.md.
    import hero_art
    from PIL import ImageDraw, ImageFont
    im=Image.new('RGB',(1440,540),(17,23,33))
    used=hero_art.hero_side_paste(im,(220,70,1220,438),1)
    if not used:
        car=render_car(1280); im.paste(car,(80,110),car)
    d=ImageDraw.Draw(im)
    f=ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoSansDisplay-SemiBold.ttf',16)
    # R-C12-1: name the LCI-vs-pre-LCI mismatch on the judgement
    # screen itself; fallback caption when no sourced art is present.
    d.text((720,478),('2021 LCI F90 lineart · your car is pre-LCI · '
           'likeness unverified · PNGWing reference-only '
           '(HERO-LICENCE.md)' if used else
           'Drawn F90 illustration · your car is pre-LCI · '
           'likeness unverified (fallback, no sourced art)'),
           font=f,fill=(167,180,198),anchor='ma')
    im.save(os.path.join(OUT,'hero-car.png')); print('hero-car.png',im.size)

if __name__=='__main__':
    hero_standalone(); launcher3(); fullscan(); settings(); scan_progress(); fault_detail()
