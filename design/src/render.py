#!/usr/bin/env python3
"""HISTORICAL Phase-1 render -- retired, do not run (RCD19-01).

This was the Phase-1 1440x540 mock renderer (mirroring the
Phase-1 HTML/CSS in this folder).  Its geometry, tile set,
defaults and units are stale (bare degree, Boost focused);
running it would overwrite current 01-04 finals.  Current
finals are render3-render7 (+ render_day/render_states11);
render2 is a library + historical rounds.  The guard below
refuses execution/import exactly so this file can never
silently overwrite a current screen; it is kept only as
Phase-1 source history.  Checker legacy_mirror_issues
pins the guard + historical label.
"""
raise SystemExit(
    'render.py: historical Phase-1 geometry, retired '
    '(RCD19-01); use render3-7 for finals, render2 for '
    'historical rounds')
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math, os

S = 2
W, H = 1440, 540
OUT = os.path.join(os.path.dirname(__file__), "..")
FD = "/usr/share/fonts/truetype/noto/NotoSansDisplay-%s.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
def F(size, weight="Bold"):
    return ImageFont.truetype(FD % weight, int(size * S))
def MONO(size): return ImageFont.truetype(FM, int(size * S))

BG=(10,14,20); PANEL=(20,27,38); PANEL2=(26,35,49); LINE=(39,51,68)
TEXT=(244,247,251); MUTED=(167,180,198); DIM=(140,155,175)
ACC=(63,169,245); ML=(81,167,213); MD=(36,86,200); MR=(226,39,57)
OK=(53,217,154); FAULT=(255,84,104); WARN=(255,178,36)

class C:
    def __init__(self):
        self.im = Image.new("RGB", (W*S, H*S), BG)
        # ambient glows
        glow = Image.new("RGB", (W*S, H*S), (0,0,0)); g = ImageDraw.Draw(glow)
        g.ellipse([900*S,-260*S,1650*S,300*S], fill=(16,34,72))
        g.ellipse([-320*S,300*S,420*S,760*S], fill=(8,30,44))
        glow = glow.filter(ImageFilter.GaussianBlur(90*S))
        self.im = Image.fromarray(__import__("numpy").clip(
            __import__("numpy").asarray(self.im).astype(int) +
            __import__("numpy").asarray(glow).astype(int), 0, 255).astype("uint8")) \
            if False else Image.blend(self.im, Image.new("RGB",(W*S,H*S),(13,18,27)), .35)
        # simpler: paste glow additively via screen-ish blend
        self.im = Image.blend(self.im, glow, .55)
        self.d = ImageDraw.Draw(self.im, "RGBA")
    def rr(self, box, r=16, fill=PANEL, outline=LINE, width=1):
        self.d.rounded_rectangle([v*S for v in box], radius=r*S, fill=fill,
                                 outline=outline, width=max(1,int(width*S)))
    def card(self, box, focus=False, spine=True):
        if focus:
            self.d.rounded_rectangle([(box[0]-5)*S,(box[1]-5)*S,(box[2]+5)*S,(box[3]+5)*S],
                radius=22*S, outline=ACC+(70,), width=7*S)
        self.rr(box, 18, fill=(29,42,61) if focus else PANEL,
                outline=ACC if focus else LINE, width=3 if focus else 1)
        if focus and spine:  # tri-stripe spine
            x,y0,y1 = box[0]+2, box[1]+14, box[3]-14; h=(y1-y0)/3
            for i,col in enumerate([ML,MD,MR]):
                self.d.rectangle([x*S,(y0+i*h)*S,(x+5)*S,(y0+(i+1)*h)*S], fill=col)
    def t(self, x, y, s, size=16, col=TEXT, weight="Bold", anchor="la", font=None, spacing=0):
        if spacing:
            cx = x
            for ch in s:
                self.d.text((cx*S, y*S), ch, font=font or F(size,weight), fill=col, anchor="la")
                cx += self.tw(ch,size,weight,font) + spacing
            return cx - spacing
        self.d.text((x*S, y*S), s, font=font or F(size,weight), fill=col, anchor=anchor)
    def tw(self, s, size=16, weight="Bold", font=None):
        return self.d.textlength(s, font=font or F(size,weight)) / S
    def wrap(self, x, y, s, size, col, maxw, weight="SemiBold", lh=1.35):
        words, lines, cur = s.split(), [], ""
        for w in words:
            if self.tw(cur+" "+w, size, weight) > maxw and cur: lines.append(cur); cur=w
            else: cur = (cur+" "+w).strip()
        if cur: lines.append(cur)
        for i,l in enumerate(lines): self.t(x, y+i*size*lh, l, size, col, weight)
        return y + len(lines)*size*lh
    def tri(self, x, y):
        for i,col in enumerate([ML,MD,MR]):
            ox = x + i*22
            self.d.polygon([(ox*S,y*S),((ox+18)*S,y*S),((ox+13)*S,(y+6)*S),((ox-5)*S,(y+6)*S)], fill=col)
    def header(self, crumb, pill):
        self.tri(43, 40)
        self.t(118, 31, "F90", 16, TEXT, "ExtraBold", spacing=3)
        x = 118 + self.tw("F90",16,"ExtraBold") + 14
        self.t(x, 31, "SUITE", 16, ACC, "ExtraBold", spacing=3)
        self.t(x+118, 32, crumb, 16, MUTED, "SemiBold")
        pw = self.tw(pill,15)+52
        self.rr([1402-pw-86, 27, 1402-86, 59], 16, fill=(16,23,34))
        self.d.ellipse([(1402-pw-68)*S,38*S,(1402-pw-58)*S,48*S], fill=OK)
        self.t(1402-pw-48, 34, pill, 15, MUTED)
        self.t(1402, 33, "20:43", 16, MUTED, anchor="ra")
    def footer(self, items, right):
        x = 38
        for key, label in items:
            kw = self.tw(key,14)+16
            self.rr([x,497,x+kw,525],6,fill=(18,25,38))
            self.t(x+kw/2, 502, key, 14, MUTED, "ExtraBold", anchor="ma")
            x += kw + 9
            self.t(x, 502, label, 14, DIM, "SemiBold"); x += self.tw(label,14,"SemiBold") + 28
        self.t(1402, 502, right, 14, DIM, "SemiBold", anchor="ra")
    def save(self, name):
        self.im.resize((W,H), Image.LANCZOS).save(os.path.join(OUT,name))
        print(name, (W,H))

def car(c, ox, oy, sc):
    def P(x,y): return ((ox+x*sc)*S,(oy+y*sc)*S)
    c.d.ellipse([P(20,176)[0],P(20,176)[1],P(552,196)[0],P(552,196)[1]], fill=(0,0,0,110))
    body=[(26,146),(30,120),(44,106),(78,98),(128,92),(172,60),(222,43),(292,40),
          (356,50),(408,76),(452,88),(516,96),(542,106),(550,126),(544,144),(528,152),
          (88,154),(42,154),(28,151)]
    c.d.polygon([P(x,y) for x,y in body], fill=(34,52,76), outline=(96,130,170))
    c.d.line([P(x,y) for x,y in body]+[P(*body[0])], fill=(96,130,170), width=int(2*S), joint="curve")
    # glasshouse
    glass=[(176,88),(206,62),(238,51),(288,49),(340,56),(384,74),(404,88)]
    c.d.polygon([P(x,y) for x,y in glass], fill=(84,138,178))
    c.d.line([P(284,47),P(284,88)], fill=(22,35,58), width=int(7*S))
    c.d.line([P(352,58),P(366,88)], fill=(22,35,58), width=int(6*S))
    # shoulder line + doors + handles
    c.d.line([P(42,112),P(200,102),P(400,102),P(532,118)], fill=(170,205,238), width=int(2.4*S))
    for x in (238,368): c.d.line([P(x,92),P(x-5,146)], fill=(14,22,36), width=int(2.4*S))
    for x in (252,386): c.d.rounded_rectangle([P(x,104)[0],P(x,104)[1],P(x+30,110)[0],P(x+30,110)[1]], radius=3*S, fill=(169,198,226))
    c.d.polygon([P(498,108),P(540,116),P(536,128),P(500,124)], fill=(207,234,255))   # headlight
    c.d.polygon([P(30,112),P(58,106),P(58,120),P(32,124)], fill=MR)                  # tail light
    c.d.polygon([P(410,94),P(438,86),P(442,96),P(414,102)], fill=(34,52,76), outline=(96,130,170))  # mirror
    c.d.polygon([P(492,132),P(540,134),P(536,148),P(496,148)], fill=(10,16,25))
    c.d.polygon([P(404,100),P(428,102),P(424,116),P(404,114)], fill=(14,22,36))
    for (x0,x1,col) in [(196,294,ML),(294,340,MD),(340,392,MR)]:                     # skirt stripe
        c.d.line([P(x0,149),P(x1,149)], fill=col, width=int(4*S))
    for cx in (132,456):
        # arch cut then wheel
        c.d.ellipse([P(cx-46,108)[0],P(cx-46,108)[1],P(cx+46,200)[0],P(cx+46,200)[1]], fill=PANEL)
        c.d.ellipse([P(cx-39,115)[0],P(cx-39,115)[1],P(cx+39,193)[0],P(cx+39,193)[1]], fill=(9,14,21), outline=(64,86,112), width=int(3*S))
        c.d.ellipse([P(cx-21,133)[0],P(cx-21,133)[1],P(cx+21,175)[0],P(cx+21,175)[1]], outline=(157,184,212), width=int(4*S))
        for a in range(0,360,45):
            c.d.line([P(cx,154),P(cx+19*math.cos(math.radians(a)),154+19*math.sin(math.radians(a)))],
                     fill=(126,156,189), width=int(4*S))
        c.d.ellipse([P(cx-5,149)[0],P(cx-5,149)[1],P(cx+5,159)[0],P(cx+5,159)[1]], fill=(201,220,238))


def icon(c,kind,x,y):
    d=c.d
    if kind=="boost":
        d.arc([x*S,y*S,(x+40)*S,(y+40)*S],150,390,fill=ACC,width=int(5*S))
        d.line([(x+20)*S,(y+22)*S,(x+32)*S,(y+10)*S],fill=TEXT,width=int(4*S))
        d.ellipse([(x+16)*S,(y+18)*S,(x+24)*S,(y+26)*S],fill=TEXT)
    elif kind=="scan":
        d.ellipse([x*S,y*S,(x+38)*S,(y+38)*S],outline=ACC,width=int(4*S))
        d.line([(x+11)*S,(y+20)*S,(x+17)*S,(y+27)*S,(x+28)*S,(y+12)*S],fill=OK,width=int(5*S),joint="curve")
    elif kind=="live":
        pts=[(x,y+24),(x+9,y+24),(x+15,y+8),(x+23,y+32),(x+28,y+18),(x+40,y+18)]
        d.line([(a*S,b*S) for a,b in pts],fill=ACC,width=int(4*S),joint="curve")
    elif kind=="play":
        c.rr([x,y+2,x+40,y+36],8,fill=None,outline=ACC,width=4)
        d.polygon([((x+16)*S,(y+11)*S),((x+16)*S,(y+27)*S),((x+29)*S,(y+19)*S)],fill=TEXT)
    elif kind=="tools":
        for i,yy in enumerate([8,19,30]):
            d.line([x*S,(y+yy)*S,(x+40)*S,(y+yy)*S],fill=ACC,width=int(4*S))
            kx=x+[26,12,30][i]; d.ellipse([(kx-6)*S,(y+yy-6)*S,(kx+6)*S,(y+yy+6)*S],fill=TEXT)
    else:  # gear
        for a in range(0,360,45):
            d.line([((x+19+13*math.cos(math.radians(a)))*S,(y+19+13*math.sin(math.radians(a)))*S),
                    ((x+19+19*math.cos(math.radians(a)))*S,(y+19+19*math.sin(math.radians(a)))*S)],fill=ACC,width=int(5*S))
        d.ellipse([(x+8)*S,(y+8)*S,(x+30)*S,(y+30)*S],outline=ACC,width=int(4*S))
        d.ellipse([(x+15)*S,(y+15)*S,(x+23)*S,(y+23)*S],fill=TEXT)

# ---------------- 01 launcher ----------------
c=C(); c.header("Home","Car connected")
c.card([38,78,604,486])
c.t(66,100,"YOUR CAR",13,ACC,"ExtraBold",spacing=3)
c.t(66,120,"M5",52,TEXT,"ExtraBold"); c.t(66+c.tw("M5",52,"ExtraBold")+14,120,"F90",52,ACC,"ExtraBold")
c.t(66,184,"Pre-LCI  ·  iDrive 6  ·  1440 × 540",17,MUTED,"SemiBold")
car(c,62,214,0.905)
x=66
for b,rest in [("36"," ECUs"),("Twin"," DME"),("NBT-AAD ","v1.9.131")]:
    w=c.tw(b+rest,14)+26; c.rr([x,432,x+w,464],16,fill=(16,23,34))
    c.t(x+13,439,b,14,TEXT); c.t(x+13+c.tw(b,14),439,rest,14,MUTED,"SemiBold"); x+=w+10
tiles=[("boost","Boost","Both banks, side by side. Imbalance at a glance.","18.4 / 18.1","psi · L / R",True),
("scan","Full Scan","Every ECU on the car, not just the engine.","36 / 36","answered",False),
("live","Live Data","Temps, pressures and values that matter.","Oil 104°C","· ready",False),
("play","AirPlay","Mirror your phone to the big screen.","Ready","to connect",False),
("tools","Tools","Diagnostics save & pull, service info.","Last pull","today",False),
("gear","Settings","One accent, one theme, no duplicates.","M Dark","accent",False)]
for i,(ico,h,p,stat,sub,foc) in enumerate(tiles):
    x0=626+(i%3)*262; y0=78+(i//3)*212; x1,y1=x0+246,y0+196
    c.card([x0,y0,x1,y1],focus=foc)
    icon(c,ico,x0+22,y0+16)
    c.t(x1-22,y0+16,"›",26,ACC if foc else DIM,"ExtraBold",anchor="ra")
    c.t(x0+22,y0+62,h,26,TEXT,"ExtraBold")
    c.wrap(x0+22,y0+100,p,15.5,MUTED,202)
    c.t(x0+22,y1-36,stat,15,TEXT)
    c.t(x0+22+c.tw(stat,15)+7,y1-36,sub,15,DIM,"SemiBold")
c.footer([("Rotate","choose"),("Press","open"),("Back","return")],"Controller first · touch optional")
c.save("01-launcher.png")

# ---------------- 02 boost ----------------
c=C(); c.header("Home  ›  Boost","Live · twin DME")
def gauge(x0,label,addr,val,col,iat):
    c.card([x0,78,x0+502,486])
    s=f"{label}  ·  "; tot=c.tw(s,14)+c.tw(addr,15,font=MONO(15))
    c.t(x0+251-tot/2,98,s,14,MUTED,"ExtraBold")
    c.t(x0+251-tot/2+c.tw(s,14),97,addr,15,ACC,font=MONO(15))
    box=[(x0+91)*S,118*S,(x0+411)*S,438*S]
    c.d.arc(box,150,390,fill=(34,48,74),width=int(17*S))
    c.d.arc(box,150,150+240*val/30,fill=col,width=int(17*S))
    for ang,lab in [(150,"0"),(390,"30")]:
        gx=x0+251+188*math.cos(math.radians(ang)); gy=278+188*math.sin(math.radians(ang))
        c.t(gx,gy-10,lab,15,DIM,"SemiBold",anchor="ma")
    for tv in range(0,31,5):
        a=math.radians(150+240*tv/30)
        c.d.line([((x0+251+140*math.cos(a))*S,(278+140*math.sin(a))*S),
                  ((x0+251+150*math.cos(a))*S,(278+150*math.sin(a))*S)],fill=DIM,width=int(3*S))
    c.t(x0+251,224,f"{val:.1f}",70,TEXT,"ExtraBold",anchor="ma")
    c.t(x0+251,308,"PSI BOOST",14,DIM,"ExtraBold",anchor="ma",spacing=3)
    c.t(x0+30,438,"Target",15,MUTED,"SemiBold"); c.t(x0+30+c.tw("Target ",15,"SemiBold"),438,"18.6",15,TEXT)
    r=f"IAT  {iat}"; c.t(x0+472,438,r,15,TEXT,anchor="ra")
gauge(38,"LEFT BANK","0x13",18.4,ACC,"31°C")
gauge(900,"RIGHT BANK","0x12",18.1,ML,"32°C")
for i,(lab,val,sub,col) in enumerate([("BANK BALANCE","Δ 0.3 psi","Banks matched",OK),
        ("ENGINE SPEED","4,850 rpm","Gear 4 · M xDrive",TEXT),
        ("OIL / COOLANT","104°C / 96°C","Fully warm",TEXT)]):
    y0=78+i*140; c.card([560,y0,880,y0+128])
    c.t(584,y0+20,lab,13,DIM,"ExtraBold",spacing=2)
    c.t(584,y0+42,val,36,col,"ExtraBold")
    c.t(584,y0+92,sub,15,MUTED,"SemiBold")
c.footer([("Rotate","page: Boost / Temps / Pressures"),("Press","hold peak"),("Back","home")],"Peak 19.2 psi this drive")
c.save("02-boost.png")

# ---------------- 03 full scan ----------------
c=C(); c.header("Home  ›  Full Scan","Scan complete")
c.card([38,78,430,486])
c.t(66,102,"WHOLE CAR",13,ACC,"ExtraBold",spacing=3)
c.t(66,126,"36 ECUs,",42,TEXT,"ExtraBold"); c.t(66,176,"one pass.",42,TEXT,"ExtraBold")
c.wrap(66,238,"Every module answered. Two are carrying a fault — start there.",17,MUTED,330)
for i,(n,lab,col) in enumerate([("34","CLEAR",OK),("2","FAULTS",FAULT),("36","ANSWERED",TEXT)]):
    x0=66+i*116; c.rr([x0,322,x0+104,398],14,fill=(16,23,34))
    c.t(x0+16,336,n,33,col,"ExtraBold"); c.t(x0+16,376,lab,11.5,DIM,"ExtraBold",spacing=1)
c.card([66,414,402,466],focus=True,spine=False)
c.t(90,427,"Rescan car",20,TEXT,"ExtraBold"); c.t(378,431,"~20 sec  ›",15,MUTED,"SemiBold",anchor="ra")
rows=[("0x40","BDC","Body domain controller","1 fault","804415",FAULT,"FAULT"),
("0x63","Head Unit","NBTEVO · iDrive 6","1 fault","B7F8E5",FAULT,"FAULT"),
("0x13","DME Left","Engine, left bank","No faults","",OK,"CLEAR"),
("0x12","DME Right","Engine, right bank","No faults","",OK,"CLEAR"),
("0x10","ZGW","Central gateway","No faults","",OK,"CLEAR")]
for i,(addr,name,sub,res,code,col,badge) in enumerate(rows):
    y0=78+i*74; c.card([452,y0,1402,y0+62])
    c.t(478,y0+19,addr,16,ACC,font=MONO(16))
    c.t(560,y0+9,name,20,TEXT,"ExtraBold"); c.t(560,y0+36,sub,14,DIM,"SemiBold")
    c.t(1246,y0+11,res,16,col,anchor="ra")
    if code: c.t(1246,y0+34,code,13,DIM,"SemiBold",anchor="ra")
    bw=c.tw(badge,13)+24; c.rr([1378-bw,y0+15,1378,y0+47],16,fill=(col[0]//6,col[1]//6,col[2]//6),outline=col)
    c.t(1378-bw/2,y0+22,badge,13,col,"ExtraBold",anchor="ma")
c.t(927,452,"Rotate to scroll  ·  31 more modules below",14,DIM,"SemiBold",anchor="ma")
c.footer([("Rotate","scroll modules"),("Press","open module"),("Option","save report")],
         "Read-only scan · nothing is cleared without you")
c.save("03-fullscan.png")

# ---------------- 04 settings ----------------
c=C(); c.header("Home  ›  Settings & Tools","All systems ready")
srows=[("Accent & theme","Owned by MDeck Suite — one system only","M Dark","chev",True),
("AirPlay","Mirror phone to this screen","Ready","toggle",False),
("Android Auto · NBT-AAD","v1.9.131 · runs alongside, untouched","Connected","toggle",False),
("Cluster map profile","For NBT-AAD map projection","G30","chev",False),
("Diagnostics","Save / pull logs for support","Today","chev",False)]
for i,(name,sub,res,kind,foc) in enumerate(srows):
    y0=78+i*74; c.card([38,y0,928,y0+62],focus=foc)
    c.t(66,y0+9,name,20,TEXT,"ExtraBold"); c.t(66,y0+36,sub,14,DIM,"SemiBold")
    if kind=="toggle":
        c.t(826,y0+19,res,16,OK,anchor="ra")
        c.rr([842,y0+15,900,y0+47],16,fill=ACC,outline=ACC)
        c.d.ellipse([868*S,(y0+19)*S,896*S,(y0+43)*S],fill=(255,255,255))
    else:
        c.t(864,y0+19,res,16,TEXT,anchor="ra")
        c.t(900,y0+14,"›",24,ACC if foc else DIM,"ExtraBold",anchor="ra")
c.t(483,452,"Rotate to move  ·  press to change",14,DIM,"SemiBold",anchor="ma")
c.card([950,78,1402,486])
c.t(978,102,"ACCENT OWNER",13,ACC,"ExtraBold",spacing=3)
c.t(978,126,"One accent.",34,TEXT,"ExtraBold"); c.t(978,168,"No fighting.",34,TEXT,"ExtraBold")
# swatches
sw=[("M DARK",None,True),("GRAPHITE",(26,35,49),False),("COPPER",(58,42,28),False)]
for i,(lab,col,sel) in enumerate(sw):
    x0=978+i*136
    if col is None:
        mask=Image.new("L",(126*S,56*S),0); ImageDraw.Draw(mask).rounded_rectangle([0,0,126*S-1,56*S-1],radius=12*S,fill=255)
        sw_im=Image.new("RGB",(126*S,56*S)); sd=ImageDraw.Draw(sw_im)
        for j,cc in enumerate([ML,MD,MR]): sd.rectangle([j*42*S,0,(j+1)*42*S,56*S],fill=cc)
        c.im.paste(sw_im,(x0*S,226*S),mask); c.d=ImageDraw.Draw(c.im,"RGBA")
        c.rr([x0,226,x0+126,282],12,fill=None,outline=ACC,width=3)
    else:
        c.rr([x0,226,x0+126,282],12,fill=col)
    c.t(x0+10,258,lab,11.5,TEXT if i!=1 else MUTED,"ExtraBold",spacing=1)
c.rr([978,298,1374,404],12,fill=(16,23,34))
c.d.rectangle([978*S,298*S,983*S,404*S],fill=ACC)
c.t(1000,312,"MDeck Suite owns the accent",16,TEXT,"ExtraBold")
c.t(1000,336,"and menus.",16,TEXT,"ExtraBold")
c.wrap(1000,364,"Other apps keep their features, no duplicate entries.",14.5,MUTED,352)
c.card([978,414,1374,466])
c.t(1002,427,"Apply to all screens",19,TEXT,"ExtraBold"); c.t(1350,427,"›",22,MUTED,"ExtraBold",anchor="ra")
c.footer([("Rotate","choose"),("Press","change"),("Back","home")],"Changes preview instantly, save on press")
c.save("04-settings.png")
