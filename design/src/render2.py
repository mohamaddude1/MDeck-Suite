#!/usr/bin/env python3
"""MDeck Suite phase-2 mocks, 1440x540. Pillow, 3x supersample.
Hero car: original programmatic pre-LCI F90-profile drawing (no traced/photo assets)."""
import math, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S=3; W,H=1440,540
OUT=os.path.join(os.path.dirname(__file__),'..')
ROUND=sys.argv[1] if len(sys.argv)>1 else 'final'
F='/usr/share/fonts/truetype/noto/'
# Phase 13 perf: cache fonts (every txt() call re-opened the TTF)
# and the glow canvas base (rebuilt+blended at 3x per screen).
# Keyed by pixel size / (W,H,S,BG), so HU/installer/day geometry
# cannot cross-contaminate; output pixels are unchanged.
_font_cache = {}
def font(n,s):
    key = (n, int(s*S))
    f = _font_cache.get(key)
    if f is None:
        f = _font_cache[key] = ImageFont.truetype(F+n, key[1])
    return f
XB=lambda s:font('NotoSansDisplay-ExtraBold.ttf',s)
B =lambda s:font('NotoSansDisplay-Bold.ttf',s)
SB=lambda s:font('NotoSansDisplay-SemiBold.ttf',s)
MD=lambda s:font('NotoSansDisplay-Medium.ttf',s)
MO=lambda s:font('NotoSansMono-Bold.ttf',s)
BG=(7,10,15); PANEL=(17,23,33); PANEL2=(23,32,45); LINE=(38,50,66)
TXT=(244,247,251); MUT=(167,180,198); DIM=(140,155,175)
ACC=(63,169,245); OK=(53,217,154); FAULT=(255,120,135); WARN=(255,178,36)  # QA r7 fault lightened 5.3->6.5:1
ML=(81,167,213); MDK=(36,86,200); MR=(226,39,57)

_canvas_cache = {}
def canvas():
    key = (W, H, S, BG)
    base = _canvas_cache.get(key)
    if base is None:
        im=Image.new('RGB',(W*S,H*S),BG)
        glow=Image.new('RGB',(W*S,H*S),(0,0,0)); g=ImageDraw.Draw(glow)
        g.ellipse([(W-420)*S,-260*S,(W+180)*S,240*S],fill=(10,26,44))
        g.ellipse([-300*S,(H-180)*S,320*S,(H+260)*S],fill=(8,20,36))
        base = Image.blend(im,Image.composite(glow,im,glow.convert('L').point(lambda v:min(255,v*3))),0.9)
        _canvas_cache[key] = base
    im = base.copy()
    return im,ImageDraw.Draw(im,'RGBA')
def rr(d,box,r,fill=None,outline=None,width=1):
    d.rounded_rectangle([c*S for c in box],radius=r*S,fill=fill,outline=outline,width=int(width*S))
def txt(d,x,y,s,f,fill=TXT,anchor='la',spacing=0):
    if spacing:
        cx=x
        for ch in s:
            d.text((cx*S,y*S),ch,font=f,fill=fill,anchor='la')
            cx+=d.textlength(ch,font=f)/S+spacing
        return cx-spacing
    d.text((x*S,y*S),s,font=f,fill=fill,anchor=anchor)
def tw(d,s,f): return d.textlength(s,font=f)/S
def line(d,pts,fill,width=2):
    d.line([(x*S,y*S) for x,y in pts],fill=fill,width=int(width*S),joint='curve')
def tri(d,x,y,w=44,h=9):
    for i,c in enumerate([ML,MDK,MR]):
        d.polygon([((x+i*w/3)*S,(y+h)*S),((x+i*w/3+9)*S,y*S),((x+(i+1)*w/3+3)*S,y*S),((x+(i+1)*w/3-6)*S,(y+h)*S)],fill=c)
def header(d,crumb,status,dot=WARN,clock='20:43 ex.'):
    tri(d,38,24); txt(d,96,17,'MDECK',XB(19),TXT); txt(d,96+tw(d,'MDECK ',XB(19)),17,'SUITE',XB(19),ACC)
    txt(d,268,20,crumb,SB(16),MUT)
    w=tw(d,status,B(15))+44; rr(d,(W-158-w,14,W-158,44),15,fill=PANEL,outline=LINE)
    d.ellipse([(W-142-w)*S,25*S,(W-132-w)*S,35*S],fill=dot)
    txt(d,W-124-w,20,status,B(15),TXT)
    txt(d,W-38,20,clock,B(15),DIM,anchor='ra')  # example clock, labelled
def footer(d,hints,right=''):
    # C13-03: input legend, NOT controls -- plain DISPLAY ONLY text,
    # no filled/outline chips (chips read as dead tap targets below
    # the 76px floor and outside the design zone). Keys bold, values
    # muted, dot-separated; nothing here is in TARGETS.
    # Phase 18 touch truth: proven controller keys first; Tap
    # demoted last and drawn Tap? in warn -- touch beyond the
    # proven key row x316..1124 is UNVERIFIED (49/92 targets outside
    # it), so the legend must not present tap as equal to Rotate/
    # Press. Screen 22 defines the '?' on screen. Fix2 (C18-02):
    # no Swipe hint is advertised anywhere -- 02/08 paging has no
    # Prev/Next tap targets, so Rotate pages and Press acts on the
    # centre card; the transform still demotes a future Swipe hint
    # if Prev/Next targets ever land (checker bans the hint until then).
    touch_keys = ('Tap', 'Swipe')
    hints = ([h for h in hints if h[0] not in touch_keys]
             + [h for h in hints if h[0] in touch_keys])
    x=38
    txt(d,x,H-38,'DISPLAY ONLY',XB(15),WARN); x+=tw(d,'DISPLAY ONLY',XB(15))+18
    for i,(k,v) in enumerate(hints):
        if k in touch_keys:
            k = k + '?'
            txt(d,x,H-38,k,B(15),WARN)
        else:
            txt(d,x,H-38,k,B(15),TXT)
        x+=tw(d,k,B(15))+8
        txt(d,x,H-38,v,SB(15),MUT); x+=tw(d,v,SB(15))
        if i<len(hints)-1:
            txt(d,x,H-38,'  ·  ',SB(15),DIM); x+=tw(d,'  ·  ',SB(15))
    if right: txt(d,W-38,H-38,right,SB(15),MUT,anchor='ra')
def focus(d,box,r=18):
    rr(d,(box[0]-3,box[1]-3,box[2]+3,box[3]+3),r+3,outline=ACC+(70,),width=7)
    rr(d,box,r,outline=ACC,width=3)
    # tri-stripe spine, inset
    x,y0,y1=box[0]+7,box[1]+18,box[3]-18; seg=(y1-y0)/3
    for i,c in enumerate([ML,MDK,MR]): rr(d,(x,y0+i*seg,x+5,y0+(i+1)*seg-2),2,fill=c)

# ---------- hero car: original F90-profile drawing ----------
def smooth(pts,closed=False):
    p=pts[:]; out=[]
    rng=range(len(p)) if closed else range(len(p)-1)
    for i in rng:
        p0=p[i-1] if i>0 or closed else p[0]; p1=p[i]; p2=p[(i+1)%len(p)]
        p3=p[(i+2)%len(p)] if closed or i+2<len(p) else p2
        for t in [j/14 for j in range(14)]:
            t2,t3=t*t,t*t*t
            out.append(tuple(0.5*((2*p1[k])+(-p0[k]+p2[k])*t+(2*p0[k]-5*p1[k]+4*p2[k]-p3[k])*t2+(-p0[k]+3*p1[k]-3*p2[k]+p3[k])*t3) for k in (0,1)))
    out.append(p[0] if closed else p[-1]); return out
def wheel(d,cx,cy,r):
    d.ellipse([ (cx-r)*S,(cy-r)*S,(cx+r)*S,(cy+r)*S],fill=(12,14,17),outline=(52,60,70),width=int(2*S))
    ri=r*0.72
    d.ellipse([(cx-ri)*S,(cy-ri)*S,(cx+ri)*S,(cy+ri)*S],fill=(22,27,34),outline=(164,178,194),width=int(2.4*S))
    # brake disc + caliper hint
    rd=r*0.5; d.ellipse([(cx-rd)*S,(cy-rd)*S,(cx+rd)*S,(cy+rd)*S],fill=(74,82,92))
    d.pieslice([(cx-rd)*S,(cy-rd)*S,(cx+rd)*S,(cy+rd)*S],-24,20,fill=(38,86,200))
    # double-5-spoke (706M-like, generic)
    for k in range(5):
        for off in (-7,7):
            a=math.radians(k*72+off-90)
            line(d,[(cx+math.cos(a)*r*0.14,cy+math.sin(a)*r*0.14),(cx+math.cos(a)*ri*0.97,cy+math.sin(a)*ri*0.97)],(178,190,204),width=r*0.1)
    d.ellipse([(cx-r*0.15)*S,(cy-r*0.15)*S,(cx+r*0.15)*S,(cy+r*0.15)*S],fill=(170,182,196))
    d.ellipse([(cx-r*0.06)*S,(cy-r*0.06)*S,(cx+r*0.06)*S,(cy+r*0.06)*S],fill=(30,36,44))
def car(d,x,y,w,variant=2):
    """QA r7/r8 redraw. Local 1000x315, ground 300. F90 dims: wheelbase 60% of
    length (axles 195/795), tyre dia ~14% of length (r70), height ~30% (roof
    y28), 3-box sedan: flat roof, short rear glass, visible deck, thick
    C-pillar with Hofmeister forward hook at glass base. Original drawing."""
    sc=w/1000.0
    def P(px,py): return (x+px*sc,y+py*sc)
    def poly(pts,fill=None,outline=None,width=1.5):
        q=[(a*S,b*S) for a,b in [P(*p) for p in pts]]
        d.polygon(q,fill=fill)
        if outline: d.line(q+[q[0]],fill=outline,width=max(1,int(width*sc*S)),joint='curve')
    def ln(pts,fill,width=2): line(d,[P(*p) for p in pts],fill,width*sc)
    d.ellipse([P(25,286)[0]*S,P(0,286)[1]*S,P(980,0)[0]*S,P(0,310)[1]*S],fill=(0,0,0,130))
    rear,front,gy,wr=195,795,230,70
    body=[(34,208),(30,170),(38,150),(84,140),(168,132),(228,126),   # tail + decklid
          (300,62),(392,28),(472,20),(566,26),(638,66),(688,114),    # C-pillar/roof/windshield
          (798,118),(898,128),(952,140),(974,162),(973,204),(950,232), # hood + blunt nose
          (884,242),(868,242),(722,248),(560,250),(392,250),(278,246),(118,242),(48,232)]
    poly(smooth(body,closed=True),fill=(45,61,82),outline=(150,182,214),width=2.2)
    # shoulder volume + lower shade
    poly(smooth([(44,152),(360,128),(720,124),(950,146),(956,164),(700,150),(320,152),(54,170)],closed=True),fill=(64,84,108))
    poly(smooth([(48,214),(400,232),(820,230),(950,220),(940,238),(360,250),(62,236)],closed=True),fill=(23,33,47))
    # glasshouse: flat roof, short rear glass, kink hook at base
    glass=[(298,116),(394,40),(470,32),(558,38),(632,74),(668,114),(486,120),(338,120),(312,106),(298,120)]
    poly(smooth(glass,closed=True),fill=(64,106,144),outline=(176,210,238),width=1.6)
    poly([(420,34),(492,31),(452,119),(392,119)],fill=(92,140,180))  # light band, straight edges
    ln([(394,40),(306,118)],(45,61,82),34)          # thick C-pillar
    ln(smooth([(338,120),(312,104),(300,118)]),(176,210,238),3)  # Hofmeister hook chrome
    ln([(558,38),(668,114)],(22,30,42),10)          # A-pillar
    ln([(484,33),(478,120)],(22,30,42),8)           # B-pillar
    ln([(300,120),(668,116)],(214,233,250),2.6)     # window chrome
    poly([(382,24),(406,7),(424,22)],fill=(45,61,82),outline=(128,158,188),width=1.3)  # shark fin
    # character line through handles + door shuts + handles
    ln(smooth([(70,146),(400,136),(720,132),(920,142)]),(156,192,222),2.2)
    ln(smooth([(478,122),(474,190),(476,244)]),(15,22,33),2.2)
    ln(smooth([(306,124),(300,190),(306,244)]),(15,22,33),2.2)
    ln(smooth([(688,122),(696,190),(690,244)]),(15,22,33),2.2)
    for hx in (322,438): ln([(hx,140),(hx+36,139)],(196,216,236),4.5)
    ln(smooth([(120,206),(420,216),(680,208)]),(104,132,162),2)   # lower door crease
    # haunch + front fender creases over arches
    ln(smooth([(84,172),(195,152),(308,166)]),(156,192,222),2.6)
    ln(smooth([(692,168),(795,152),(902,164)]),(156,192,222),2.6)
    # M gill: chrome spear on fender between front arch and door
    poly([(684,150),(726,146),(728,160),(688,166)],fill=(16,24,36),outline=(196,220,244),width=1.8)
    ln([(690,157),(720,153)],(230,242,252),4.5)
    # mirror on A-pillar base
    poly([(646,94),(690,84),(706,96),(696,116),(650,115)],fill=(52,70,92),outline=(196,220,244),width=2)
    ln([(656,114),(668,126)],(28,40,56),5)
    # pre-LCI headlight: wedge, DRL brow, twin corona rings
    poly([(822,126),(946,136),(964,154),(866,166),(816,146)],fill=(168,204,234),outline=(190,220,246),width=1.6)
    ln(smooth([(830,134),(942,143)]),(70,145,220),5)
    for cx in (872,914):
        a=P(cx,150); r=8*sc; d.ellipse([(a[0]-r)*S,(a[1]-r)*S,(a[0]+r)*S,(a[1]+r)*S],outline=(60,120,185),width=max(1,int(2.6*sc*S)))
    # kidney sliver at blunt nose (twin verticals, side view)
    poly([(954,138),(974,146),(973,192),(956,196)],fill=(12,18,26),outline=(196,220,244),width=2)
    ln([(964,142),(964,193)],(196,220,244),3)
    # M front intake + splitter
    poly([(872,196),(958,192),(954,226),(888,232),(868,214)],fill=(9,13,19),outline=(96,122,148),width=1.5)
    ln([(876,214),(950,210)],(70,92,116),3)
    ln([(914,196),(912,230)],(70,92,116),4)
    # pre-LCI taillight L + deck lip
    poly([(34,150),(122,143),(124,164),(44,170),(34,166)],fill=(212,48,66),outline=(255,140,152),width=1.3)
    ln([(44,159),(114,153)],(255,170,178),3)
    ln(smooth([(40,148),(120,138),(205,131)]),(176,206,234),3.5)
    # diffuser + quad exhaust
    poly([(40,216),(152,222),(152,242),(52,238)],fill=(11,16,23))
    for ex in (80,112):
        a=P(ex,238); d.rounded_rectangle([(a[0]-13*sc)*S,(a[1]-6*sc)*S,(a[0]+13*sc)*S,(a[1]+6*sc)*S],radius=5*sc*S,fill=(158,168,180),outline=(40,48,58),width=max(1,int(1.5*sc*S)))
    # arches (cut + flare) then wheels; dark rocker between, no skirt stripe
    poly([(278,234),(712,234),(712,250),(278,250)],fill=(13,19,29))
    for cx in (rear,front):
        a=P(cx,gy); r=(wr+10)*sc
        d.pieslice([(a[0]-r)*S,(a[1]-r)*S,(a[0]+r)*S,(a[1]+r)*S],180,360,fill=PANEL)
        d.arc([(a[0]-r)*S,(a[1]-r)*S,(a[0]+r)*S,(a[1]+r)*S],180,360,fill=(168,200,232),width=max(1,int(3*sc*S)))
        wheel(d,a[0],a[1],wr*sc)

def icon(d,kind,cx,cy,r=20):
    if kind=='boost':
        d.arc([(cx-r)*S,(cy-r)*S,(cx+r)*S,(cy+r)*S],140,400,fill=ACC,width=int(5*S))
        a=math.radians(-35); line(d,[(cx,cy),(cx+math.cos(a)*r*0.8,cy+math.sin(a)*r*0.8)],TXT,5)
        d.ellipse([(cx-4)*S,(cy-4)*S,(cx+4)*S,(cy+4)*S],fill=TXT)
    elif kind=='scan':
        d.ellipse([(cx-r)*S,(cy-r)*S,(cx+r)*S,(cy+r)*S],outline=ACC,width=int(5*S))
        line(d,[(cx-10,cy),(cx-3,cy+8),(cx+12,cy-9)],OK,6)
    elif kind=='live':
        line(d,[(cx-22,cy),(cx-10,cy),(cx-4,cy-14),(cx+5,cy+13),(cx+11,cy),(cx+22,cy)],ACC,5)
    elif kind=='play':
        rr(d,(cx-22,cy-17,cx+22,cy+17),8,outline=ACC,width=4)
        d.polygon([((cx-6)*S,(cy-9)*S),((cx-6)*S,(cy+9)*S),((cx+11)*S,cy*S)],fill=TXT)
    elif kind=='tools':
        for i,yy in enumerate((cy-13,cy,cy+13)):
            line(d,[(cx-22,yy),(cx+22,yy)],ACC,4)
            hx=cx+(-8,10,-2)[i]; d.ellipse([(hx-6)*S,(yy-6)*S,(hx+6)*S,(yy+6)*S],fill=TXT)
    elif kind=='launch':
        line(d,[(cx-14,cy+20),(cx-14,cy-20)],TXT,5)
        d.polygon([((cx-14)*S,(cy-20)*S),((cx+18)*S,(cy-11)*S),((cx-14)*S,(cy-2)*S)],fill=ACC)
        line(d,[(cx-20,cy+20),(cx+20,cy+20)],ACC,4)
    elif kind=='gear':
        for k in range(8):
            a=math.radians(k*45); line(d,[(cx+math.cos(a)*r*0.72,cy+math.sin(a)*r*0.72),(cx+math.cos(a)*r*1.05,cy+math.sin(a)*r*1.05)],ACC,6)
        d.ellipse([(cx-11)*S,(cy-11)*S,(cx+11)*S,(cy+11)*S],outline=ACC,width=int(5*S))

def save(im,name):
    im.resize((W,H),Image.LANCZOS).save(os.path.join(OUT,name))
    print(name,im.size)

def launcher():
    im,d=canvas(); header(d,'Home','Car connected')
    rr(d,(38,64,640,486),20,fill=PANEL,outline=LINE)
    txt(d,66,88,'YOUR CAR',XB(14),ACC,spacing=3)
    txt(d,66,108,'M5',XB(54),TXT); txt(d,66+tw(d,'M5 ',XB(54)),108,'F90',XB(54),ACC)
    txt(d,68,166,'Pre-LCI · twin DME',SB(16),MUT)
    car(d,48,188,584)
    txt(d,66,438,'36 ECUs',B(17),TXT); txt(d,176,438,'·',B(17),DIM)
    txt(d,196,438,'34 clear',B(17),OK); txt(d,292,438,'·',B(17),DIM)
    txt(d,312,438,'2 faults',B(17),FAULT)
    tiles=[('boost','Boost','18.4 / 18.1 psi'),('scan','Full Scan','2 faults · 36 ECUs'),
           ('live','Live Data','Oil 104°C · ready'),('play','AirPlay','Ready'),
           ('tools','Tools','Save / pull'),('gear','Settings','M Dark')]
    for i,(k,name,stat) in enumerate(tiles):
        col,row=i%3,i//3; x=662+col*250; y=64+row*216; box=(x,y,x+236,y+202)
        rr(d,box,20,fill=PANEL2 if i==0 else PANEL,outline=LINE)
        icon(d,k,x+42,y+46)
        txt(d,x+26,y+84,name,XB(29),TXT)
        txt(d,x+26,y+148,stat,B(16),ACC if i==0 else MUT)
        if i==0: focus(d,box,20)
    footer(d,[('Tap','open'),('Rotate','choose'),('Press','open'),('Back','return')],'Touch + controller')
    save(im,'01-launcher.png')

def gauge(d,box,label,addr,val):
    rr(d,box,20,fill=PANEL,outline=LINE)
    cx=(box[0]+box[2])/2; cy=box[1]+212; r=132
    txt(d,cx,box[1]+24,label,XB(15),MUT,anchor='ma',spacing=2)
    txt(d,cx,box[1]+48,addr,MO(15),ACC,anchor='ma')
    d.arc([(cx-r)*S,(cy-r)*S,(cx+r)*S,(cy+r)*S],150,390,fill=(35,48,64),width=int(17*S))
    frac=val/30; d.arc([(cx-r)*S,(cy-r)*S,(cx+r)*S,(cy+r)*S],150,150+240*frac,fill=ACC,width=int(17*S))
    for v in (0,10,20,30):
        a=math.radians(150+240*v/30)
        txt(d,cx+math.cos(a)*(r+30),cy+math.sin(a)*(r+30)-9,str(v),B(15),MUT,anchor='ma')
    txt(d,cx,cy-58,f'{val:.1f}',XB(84),TXT,anchor='ma')
    txt(d,cx,cy+42,'PSI',XB(15),MUT,anchor='ma',spacing=4)
def boost():
    im,d=canvas(); header(d,'Home  ›  Gauges','Native concept · example')
    gauge(d,(38,64,570,486),'LEFT BANK','0x13',18.4)
    gauge(d,(870,64,1402,486),'RIGHT BANK','0x12',18.1)
    rr(d,(590,64,850,486),20,fill=PANEL,outline=LINE)
    txt(d,720,104,'BANKS',XB(15),MUT,anchor='ma',spacing=3)
    txt(d,720,132,'Δ 0.3 psi',XB(56),OK,anchor='ma')
    txt(d,720,202,'Matched · lower 18.1 psi',B(18),MUT,anchor='ma')
    line(d,[(640,258),(800,258)],LINE,2)
    txt(d,720,282,'4,850',XB(44),TXT,anchor='ma')
    txt(d,720,338,'rpm · Gear 4',SB(16),MUT,anchor='ma')
    txt(d,720,396,'104°C / 96°C',XB(30),TXT,anchor='ma')
    txt(d,720,438,'Oil / coolant',SB(15),MUT,anchor='ma')
    focus(d,(590,64,850,486),20)
    footer(d,[('Tap','hold peak'),('Rotate','page'),('Press','hold peak'),('Back','home')],'Example values · shipped 260 = right bank 0x12 only')
    save(im,'02-boost.png')

ECUS=['DME R','DME L','EGS','LMV','GSD','GWS','DSC','EPS','VDP',
'ZGW','BDC','ACSM','KOMBI','HU','ATM','ZBE','AMP','ASD',
'KAFAS','SAS','FRR','ICAM','SRR FR','SRR FL','SRR RR','SRR RL','PDC',
'FLM L','FLM R','IHKA','SEAT D','SEAT P','SPNM L','SPNM R','FZD','HKFM']
def fullscan():
    im,d=canvas(); header(d,'Home  ›  Full Scan','Scan complete')
    txt(d,38,66,'36 ECUs',XB(44),TXT)
    txt(d,300,82,'34 clear',XB(24),OK); txt(d,470,82,'2 faults',XB(24),FAULT)
    rr(d,(1130,60,1402,136),16,fill=PANEL2,outline=LINE)
    txt(d,1158,84,'Rescan',XB(22),TXT); txt(d,1376,90,'~20 s ›',SB(15),MUT,anchor='ra')
    focus(d,(1130,60,1402,136),16)
    faults={'BDC':'804415','HU':'B7F8E5'}
    for i,name in enumerate(ECUS):
        col,row=i%9,i//9; x=38+col*152; y=148+row*82; box=(x,y,x+140,y+76)
        bad=name in faults
        rr(d,box,13,fill=(46,24,32) if bad else PANEL,outline=LINE,width=1)
        if bad: rr(d,(x,y+12,x+5,y+64),2,fill=FAULT)  # fault bar, not a focus ring
        txt(d,x+14,y+9,name,XB(17),FAULT if bad else TXT)
        txt(d,x+14,y+42,faults[name] if bad else 'clear',MO(14) if bad else SB(14),FAULT if bad else OK)
    footer(d,[('Tap','module'),('Rotate','module'),('Press','open'),('Back','home')],'Read-only · nothing cleared')
    save(im,'03-fullscan.png')

def livedata():
    im,d=canvas(); header(d,'Home  ›  Live Data','Live')
    items=[('Oil','104','°C',0.72),('Coolant','96','°C',0.64),('Boost','18.4','psi',0.61),
           ('Oil pressure','4.2','bar',0.58),('Intake air','31','°C',0.34),('Gearbox','88','°C',0.55)]
    for i,(name,val,unit,frac) in enumerate(items):
        col,row=i%3,i//3; x=38+col*456; y=64+row*216; box=(x,y,x+440,y+202)
        rr(d,box,20,fill=PANEL2 if i==0 else PANEL,outline=LINE)
        txt(d,x+30,y+26,name.upper(),XB(15),MUT,spacing=2)
        txt(d,x+30,y+58,val,XB(68),TXT)
        txt(d,x+34+tw(d,val,XB(68)),y+102,unit,B(20),MUT)
        rr(d,(x+30,y+158,x+410,y+170),6,fill=(35,48,64))
        rr(d,(x+30,y+158,x+30+380*frac,y+170),6,fill=ACC)
        if i==0: focus(d,box,20)
    footer(d,[('Tap','graph'),('Rotate','value'),('Press','graph'),('Back','home')],'Warm · ready')
    save(im,'04-livedata.png')

def settings():
    im,d=canvas(); header(d,'Home  ›  Settings','All ready')
    rows=[('Accent','M Dark',True),('AirPlay','Ready',False),('NBT-AAD foreign','Detected (ex.)',False),
          ('Cluster map','G30',True),('Diagnostics','Save / pull',True)]
    for i,(name,val,action) in enumerate(rows):
        y=64+i*84; box=(38,y,880,y+76)
        rr(d,box,16,fill=PANEL2 if i==0 else (PANEL if action else BG),outline=LINE if action else (30,38,50))
        txt(d,70,y+14 if not action else y+22,name,XB(24),TXT)
        if not action: txt(d,70,y+46,'Via NBTApps · detection/status only',SB(15),WARN)
        if action:
            txt(d,848,y+26,val+'  ›',B(18),ACC if i==0 else MUT,anchor='ra')
        else:  # status only, no toggle
            d.ellipse([700*S,(y+32)*S,712*S,(y+44)*S],fill=OK)
            txt(d,848,y+26,val,B(18),OK,anchor='ra')
        if i==0: focus(d,box,16)
    rr(d,(902,64,1402,486),20,fill=PANEL,outline=LINE)
    txt(d,934,90,'ACCENT',XB(14),ACC,spacing=3)
    txt(d,934,116,'One accent.',XB(38),TXT)
    txt(d,934,162,'Every screen.',XB(38),TXT)
    sw=[('M DARK',ML,MDK,MR,True),('GRAPHITE',(70,80,94),(45,54,66),(30,36,46),False),('COPPER',(190,120,80),(140,85,55),(95,58,38),False)]
    for i,(name,c1,c2,c3,sel) in enumerate(sw):
        x=934+i*148; box=(x,238,x+136,322)
        m=Image.new('L',(136*S,84*S),0); ImageDraw.Draw(m).rounded_rectangle([0,0,136*S-1,84*S-1],radius=14*S,fill=255)
        sw_im=Image.new('RGB',(136*S,84*S),c1); sd=ImageDraw.Draw(sw_im)
        sd.rectangle([45*S,0,90*S,84*S],fill=c2); sd.rectangle([90*S,0,136*S,84*S],fill=c3)
        im.paste(sw_im,(x*S,238*S),m)
        rr(d,box,14,outline=ACC if sel else LINE,width=3 if sel else 1)
        rr(d,(x+8,288,x+8+tw(d,name,XB(14))+16,312),6,fill=(10,14,20,215)); txt(d,x+16,292,name,XB(14),TXT)
    txt(d,934,340,'MTools owns it.',B(19),TXT)
    txt(d,934,368,'Nothing else repaints.',SB(16),MUT)
    rr(d,(934,398,1370,474),12,fill=PANEL2,outline=LINE)
    txt(d,958,424,'Apply everywhere  ›',B(17),TXT)
    footer(d,[('Tap','change'),('Rotate','choose'),('Press','change'),('Back','home')],'Preview is instant')
    save(im,'05-settings.png')


# ---- extra states (Phase 2b) ----
def scan_progress():
    im,d=canvas(); header(d,'Home  ›  Full Scan','Scanning…',ACC)
    txt(d,38,66,'Scanning',XB(44),TXT)
    txt(d,330,82,'23 / 36',XB(24),ACC)
    rr(d,(1130,60,1402,136),16,fill=PANEL,outline=LINE)
    txt(d,1158,84,'Cancel',XB(22),TXT); txt(d,1376,90,'press ›',SB(15),MUT,anchor='ra')
    focus(d,(1130,60,1402,136),16)
    for i,name in enumerate(ECUS):
        col,row=i%9,i//9; x=38+col*152; y=148+row*82; box=(x,y,x+140,y+76)
        if name in ('BDC','HU'): fill,oc,tc,sub,sc=(46,24,32),FAULT,FAULT,'1 fault',FAULT
        elif i<23: fill,oc,tc,sub,sc=PANEL,LINE,TXT,'clear',OK
        elif i==23: fill,oc,tc,sub,sc=PANEL2,ACC,TXT,'asking…',ACC
        else: fill,oc,tc,sub,sc=(13,17,24),LINE,DIM,'waiting',DIM
        rr(d,box,13,fill=fill,outline=LINE,width=1)
        if oc in (FAULT,ACC): rr(d,(x,y+12,x+5,y+64),2,fill=oc)  # state bar, not focus
        txt(d,x+14,y+9,name,XB(17),tc); txt(d,x+14,y+42,sub,SB(14),sc)
    footer(d,[('Tap','cancel'),('Rotate','cancel'),('Press','cancel'),('Back','stop scan')],'Other apps paused · gateway held')
    save(im,'06-scan-progress.png')
def fault_detail():
    im,d=canvas(); header(d,'Full Scan  ›  BDC','2 faults',FAULT)
    rr(d,(38,64,640,486),20,fill=PANEL,outline=LINE)
    txt(d,66,88,'0x40',MO(16),ACC); txt(d,66,112,'BDC',XB(54),TXT)
    txt(d,66,182,'Body domain controller',SB(18),MUT)
    txt(d,66,232,'804415',MO(34),FAULT)
    txt(d,66,282,'Present now',B(18),TXT)
    txt(d,66,316,'Read-only here. Clearing is a',SB(16),MUT)
    txt(d,66,342,'separate, confirmed step.',SB(16),MUT)
    rr(d,(66,396,612,472),14,fill=PANEL2,outline=LINE)
    txt(d,92,420,'Save report  ›',XB(20),TXT); focus(d,(66,396,612,472),14)
    rows=[('BDC','804415',True),('Head Unit','B7F8E5',True),('34 other ECUs','clear',False)]
    for i,(n,c,bad) in enumerate(rows):
        y=64+i*110; box=(662,y,1402,y+96)
        rr(d,box,16,fill=(46,24,32) if bad else PANEL,outline=LINE,width=1)
        if bad: rr(d,(662,y+16,667,y+80),2,fill=FAULT)
        txt(d,694,y+26,n,XB(26),FAULT if bad else TXT)
        txt(d,1370,y+32,c,MO(18) if bad else B(18),FAULT if bad else OK,anchor='ra')
    txt(d,662,412,'34 others opens full list · 36 ECUs',SB(16),DIM)
    footer(d,[('Tap','module'),('Rotate','module'),('Press','open'),('Back','scan')],'Nothing cleared')
    save(im,'07-fault-detail.png')
def boost_warning():
    im,d=canvas(); header(d,'Home  ›  Gauges','Native concept · example',WARN)
    gauge(d,(38,64,570,486),'LEFT BANK','0x13',19.8)
    gauge(d,(870,64,1402,486),'RIGHT BANK','0x12',16.2)
    rr(d,(590,64,850,486),20,fill=(46,32,18),outline=LINE,width=1)
    txt(d,720,104,'BANKS',XB(15),MUT,anchor='ma',spacing=3)
    txt(d,720,132,'Δ 3.6 psi',XB(56),WARN,anchor='ma')
    txt(d,720,202,'Imbalanced',XB(22),WARN,anchor='ma')
    txt(d,720,240,'Right bank low · lower 16.2 psi',SB(16),MUT,anchor='ma')
    line(d,[(640,282),(800,282)],LINE,2)
    txt(d,720,306,'4,850',XB(44),TXT,anchor='ma')
    txt(d,720,362,'rpm · Gear 4',SB(16),MUT,anchor='ma')
    txt(d,720,420,'104°C / 96°C · press to log',B(17),ACC,anchor='ma')
    focus(d,(590,64,850,486),20)
    footer(d,[('Tap','log event'),('Rotate','page'),('Press','log event'),('Back','home')],'Example · alert threshold UNVERIFIED · shipped 260 single-bank')
    save(im,'08-boost-warning.png')
def status_busy():
    im,d=canvas(); header(d,'Home  ›  Fault codes','Gateway busy',WARN)
    rr(d,(238,110,1202,430),24,fill=PANEL,outline=LINE)
    txt(d,720,152,'Diagnostics busy',XB(44),TXT,anchor='ma')
    txt(d,720,216,'Foreign NBT-AAD (via NBTApps) holds the car link.',SB(19),MUT,anchor='ma')
    txt(d,720,248,'Detection only — MDeck never fights it. No queue; retry when free.',SB(19),MUT,anchor='ma')
    # Phase 13: 264x88 targets (was 240x76); Back stays default focus.
    rr(d,(446,300,710,388),16,fill=PANEL2,outline=LINE)
    txt(d,578,328,'Back',XB(24),TXT,anchor='ma'); focus(d,(446,300,710,388),16)
    rr(d,(730,300,994,388),16,fill=PANEL,outline=LINE)
    txt(d,862,328,'Retry later',XB(24),TXT,anchor='ma')
    footer(d,[('Tap','choose'),('Rotate','choose'),('Press','choose'),('Back','home')],'Example state · no queue · lease holder never fought')
    save(im,'09-diagnostics-busy.png')
EXTRA=[scan_progress,fault_detail,boost_warning,status_busy]

if __name__=='__main__':
    if ROUND=='final':
        # Phase 6 guard: render2 mains are the OLD phase-2 geometry
        # (AirPlay tile, targets outside design zone). Running them
        # into design/ would silently overwrite current screens while
        # check_ui (declared geometry + dims) still passed. Finals are
        # render3/4/5/6/7; render2 is a library + historical rounds.
        raise SystemExit('render2: historical geometry; pass a round '
                         'name (e.g. r10) or use render3-7 for finals')
    if ROUND!='final':
        globals()['OUT']=os.path.join(OUT,'rounds',ROUND); os.makedirs(OUT,exist_ok=True)
    launcher(); boost(); fullscan(); livedata(); settings()
    for f in EXTRA: f()
