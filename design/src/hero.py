#!/usr/bin/env python3
"""MDeck hero car: original programmatic pre-LCI F90 side profile.
Bezier-sampled outline + gradient-clipped surfacing, Pillow only.
No traced/photo/logo assets. Local space 1000x300, ground y=292.

p3r5/p3r6 director fix (generic-sedan read at launcher size):
cabin moved back + roof lowered/flattened + glass shrunk so the
dash-to-axle / hood proportion carries the F90 read, not the glasshouse.
  hood (cowl x676 -> nose x982) 306 | decklid (tail -> C base x235) 205
  roof y34 flat x378..540          | glass base x318..656, height ~88
  belt/shoulder y~146              | wheelbase 578 (axles 240/818)
"""
import math
from PIL import Image, ImageDraw, ImageFilter

SS = 4

def _bez(p0,p1,p2,p3,n=28):
    out=[]
    for i in range(n+1):
        t=i/n; u=1-t
        out.append((u**3*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t**3*p3[0],
                    u**3*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t**3*p3[1]))
    return out

def path(segs):
    pts=[]; cur=None
    for s in segs:
        if s[0]=='M': cur=s[1]; pts.append(cur)
        elif s[0]=='L': cur=s[1]; pts.append(cur)
        elif s[0]=='C':
            pts+=_bez(cur,s[1],s[2],s[3])[1:]; cur=s[3]
        elif s[0]=='Q':
            c=s[1]; p=s[2]
            pts+=_bez(cur,(cur[0]+2/3*(c[0]-cur[0]),cur[1]+2/3*(c[1]-cur[1])),
                      (p[0]+2/3*(c[0]-p[0]),p[1]+2/3*(c[1]-p[1])),p)[1:]; cur=p
    return pts

# outline: tail -> short deck -> steep C -> flat low roof -> raked A ->
# long hood -> blunt nose -> splitter -> sill -> rear bumper -> tail
BODY = path([
 ('M',(30,202)),
 ('C',(28,178),(34,160),(50,152)),          # tail face to deck edge
 ('C',(110,142),(175,138),(235,136)),       # SHORT decklid, low
 ('C',(285,94),(335,52),(385,36)),          # C-pillar outer
 ('C',(438,30),(496,30),(542,37)),          # roof: low, flat, soft corners
 ('C',(594,66),(644,104),(676,132)),        # windshield, faster rake
 ('C',(686,139),(704,141),(730,141)),       # cowl
 ('C',(810,141),(902,144),(954,151)),       # LONG hood, flat
 ('C',(972,160),(982,170),(982,190)),       # blunt nose top
 ('C',(981,216),(974,236),(956,248)),       # nose face
 ('C',(938,258),(910,262),(884,263)),       # splitter
 ('L',(330,268)),                            # sill
 ('C',(180,267),(92,262),(54,252)),         # rear bumper lower
 ('C',(36,246),(30,226),(30,202)),
])
REAR_AXLE, FRONT_AXLE, WHEEL_Y, TYRE_R = 240, 818, 223, 69
ARCH_R = 77

def _grad(w,h,stops):
    im=Image.new('RGB',(1,h)); px=im.load()
    for y in range(h):
        t=y/max(1,h-1)
        for (t0,c0),(t1,c1) in zip(stops,stops[1:]):
            if t0<=t<=t1:
                f=0 if t1==t0 else (t-t0)/(t1-t0)
                px[0,y]=tuple(round(c0[i]+(c1[i]-c0[i])*f) for i in range(3)); break
        else: px[0,y]=stops[-1][1]
    return im.resize((w,h))

def _wheel(size):
    im=Image.new('RGBA',(size,size),(0,0,0,0)); d=ImageDraw.Draw(im,'RGBA')
    c=size/2; r=size/2-2
    d.ellipse([c-r,c-r,c+r,c+r],fill=(10,11,13,255))
    d.ellipse([c-r,c-r,c+r,c+r],outline=(58,64,72,255),width=max(2,size//90))
    rs=r*0.86
    d.ellipse([c-rs,c-rs,c+rs,c+rs],outline=(40,45,52,255),width=max(2,size//70))
    ri=r*0.78
    d.ellipse([c-ri,c-ri,c+ri,c+ri],fill=(16,19,24,255))
    rd=r*0.52
    d.ellipse([c-rd,c-rd,c+rd,c+rd],fill=(96,104,114,255))
    for k in range(36):
        a=math.radians(k*10); rr2=rd*0.82
        x,y=c+math.cos(a)*rr2,c+math.sin(a)*rr2; s=max(1.5,size*0.006)
        d.ellipse([x-s,y-s,x+s,y+s],fill=(52,58,66,255))
    d.pieslice([c-rd,c-rd,c+rd,c+rd],-30,22,fill=(30,84,190,255))
    for k in range(5):
        for off in (-11,11):
            a=math.radians(k*72+off-90); perp=a+math.pi/2
            def pt(rad,w):
                return (c+math.cos(a)*rad+math.cos(perp)*w, c+math.sin(a)*rad+math.sin(perp)*w)
            w0,w1=r*0.038,r*0.024
            d.polygon([pt(r*0.10,-w0),pt(r*0.10,w0),pt(ri*0.99,w1),pt(ri*0.99,-w1)],
                      fill=(150,164,180,255))
            d.line([pt(r*0.12,-w0*0.7),pt(ri*0.97,-w1*0.7)],fill=(226,236,246,255),
                   width=max(2,size//110))
    d.ellipse([c-ri,c-ri,c+ri,c+ri],outline=(190,202,216,255),width=max(2,size//80))
    rh=r*0.16
    d.ellipse([c-rh,c-rh,c+rh,c+rh],fill=(150,162,176,255))
    d.ellipse([c-rh*0.45,c-rh*0.45,c+rh*0.45,c+rh*0.45],fill=(24,29,37,255))
    return im

def render_car(w_px, variant=3):  # p7: v3 door/C-pillar/headlight/kidney; v2 preserved in rounds/ + hero-judgement/
    W=w_px*SS; H=int(w_px*0.300)*SS; sc=W/1000.0
    def P(p): return (p[0]*sc,p[1]*sc)
    def PS(pts): return [P(p) for p in pts]
    layer=Image.new('RGBA',(W,H),(0,0,0,0))
    sh=Image.new('RGBA',(W,H),(0,0,0,0)); sd=ImageDraw.Draw(sh)
    sd.ellipse([P((30,278)),P((975,300))],fill=(0,0,0,165))
    layer.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6*SS)))
    mask=Image.new('L',(W,H),0); md=ImageDraw.Draw(mask)
    md.polygon(PS(BODY),fill=255)
    for ax in (REAR_AXLE,FRONT_AXLE):
        md.ellipse([P((ax-ARCH_R,WHEEL_Y-ARCH_R)),P((ax+ARCH_R,WHEEL_Y+ARCH_R))],fill=0)
    paint=_grad(W,H,[(0.0,(114,142,172)),(0.36,(78,102,130)),(0.52,(60,82,108)),
                     (0.74,(36,50,70)),(1.0,(20,28,40))]).convert('RGBA')
    sheen=Image.new('RGBA',(W,H),(0,0,0,0)); shd=ImageDraw.Draw(sheen)
    shd.polygon(PS([(80,300),(430,0),(560,0),(210,300)]),fill=(150,190,230,40))
    shd.polygon(PS([(620,300),(880,40),(960,40),(720,300)]),fill=(140,180,220,26))
    paint.alpha_composite(sheen.filter(ImageFilter.GaussianBlur(10*SS)))
    body=Image.new('RGBA',(W,H),(0,0,0,0)); body.paste(paint,(0,0),mask)
    layer.alpha_composite(body)
    # Overlay details go on a separate transparent layer and are
    # alpha-composited over the paint. Drawing them straight onto
    # `layer` with ImageDraw REPLACES pixels (alpha included), so a
    # translucent shoulder/shade polygon punched the body alpha down
    # to 52/38 and the panel showed through: invisible on the night
    # panel, a white two-tone band on the day panel (Phase 5 QA).
    # Compositing keeps the body opaque inside its silhouette on
    # either palette; checker samples the day band as a regression.
    _ov=[Image.new('RGBA',(W,H),(0,0,0,0))]
    def _flush():
        layer.alpha_composite(_ov[0])
        _ov[0]=Image.new('RGBA',(W,H),(0,0,0,0))
    def ln(pts,fill,width=2.0):
        ImageDraw.Draw(_ov[0],'RGBA').line(
            PS(pts),fill=fill,width=max(1,int(width*sc)),joint='curve')
    def poly(pts,fill=None,outline=None,width=1.6):
        d=ImageDraw.Draw(_ov[0],'RGBA'); q=PS(pts); d.polygon(q,fill=fill)
        if outline: d.line(q+[q[0]],fill=outline,width=max(1,int(width*sc)),joint='curve')
    for ax in (REAR_AXLE,FRONT_AXLE):
        ImageDraw.Draw(_ov[0],'RGBA').ellipse([P((ax-ARCH_R,WHEEL_Y-ARCH_R)),P((ax+ARCH_R,WHEEL_Y+ARCH_R))],fill=(5,7,10,255))
        ImageDraw.Draw(_ov[0],'RGBA').arc([P((ax-ARCH_R,WHEEL_Y-ARCH_R)),P((ax+ARCH_R,WHEEL_Y+ARCH_R))],178,362,
              fill=(150,180,212,255),width=max(1,int(2.4*sc)))
    # --- strong shoulder: light volume above crease, groove + shade below.
    # One dominant crease taillight -> handles -> headlight rear tip.
    poly(path([('M',(48,150)),('C',(300,140),(620,140),(852,152)),
               ('L',(852,164)),('C',(600,152),(300,152),(52,164))]),
         fill=(126,156,188,52))
    ln(path([('M',(46,158)),('C',(300,147),(640,147),(856,160))]),
       (214,234,250,225),2.6)
    ln(path([('M',(48,166)),('C',(320,156),(640,156),(840,168))]),
       (16,24,36,140),2.4)
    poly(path([('M',(60,168)),('C',(340,158),(640,158),(820,170)),
               ('L',(800,196)),('C',(560,186),(300,188),(80,198))]),
         fill=(30,44,62,38))
    # hood power lines (F90 twin creases, subtle, converge to kidney)
    ln(path([('M',(700,146)),('C',(820,146),(920,152),(958,160))]),(170,200,230,150),1.8)
    # lower door sculpt + sill blade (subtle, no black slab)
    ln(path([('M',(340,224)),('C',(480,238),(620,238),(712,222))]),(20,30,44,150),2.4)
    ln(path([('M',(348,210)),('C',(500,222),(640,220),(706,206))]),(140,170,202,90),1.8)
    ln(path([('M',(338,252)),('C',(500,260),(620,260),(714,250))]),(150,182,212,190),2.2)
    # haunch / fender creases
    ln(path([('M',(112,198)),('C',(176,162),(292,160),(348,190))]),(176,206,234,220),2.6)
    ln(path([('M',(688,192)),('C',(756,158),(866,158),(914,192))]),(176,206,234,220),2.6)
    # door shuts + handles (rear door shorter than front)
    for x0,x1 in ((358,352),(510,506),(692,698)):
        ln(path([('M',(x0,142)),('C',(x0-4,190),(x1,226),(x1,252))]),(12,18,27,220),2.0)
    for hx in (408,538):
        ln([(hx,158),(hx+38,157)],(214,232,248,255),4.2)
    # ---- glasshouse: smaller, lower, darker than paint
    glass=path([('M',(324,134)),('C',(352,92),(378,62),(408,48)),
                ('C',(448,41),(504,41),(542,49)),('C',(588,73),(630,108),(656,134)),
                ('C',(540,139),(430,139),(324,134))])
    gmask=Image.new('L',(W,H),0); ImageDraw.Draw(gmask).polygon(PS(glass),fill=255)
    gpaint=_grad(W,H,[(0.0,(50,82,114)),(0.45,(26,46,70)),(1.0,(12,22,36))]).convert('RGBA')
    gsh=Image.new('RGBA',(W,H),(0,0,0,0))
    ImageDraw.Draw(gsh).polygon(PS([(380,140),(500,30),(560,30),(445,140)]),fill=(190,222,248,52))
    gpaint.alpha_composite(gsh.filter(ImageFilter.GaussianBlur(6*SS)))
    gimg=Image.new('RGBA',(W,H),(0,0,0,0)); gimg.paste(gpaint,(0,0),gmask)
    _flush(); layer.alpha_composite(gimg)
    # C-pillar volume (paint, left of glass rear edge) + Hofmeister hook
    poly(path([('M',(235,136)),('C',(285,94),(335,52),(385,36)),('L',(408,48)),
               ('C',(378,62),(352,92),(324,134)),('C',(292,138),(260,138),(235,136))]),
         fill=(60,80,106,255))
    ln(path([('M',(252,128)),('C',(298,88),(342,54),(382,40))]),(150,182,214,120),2.0)
    ln(path([('M',(324,134)),('C',(352,92),(378,62),(408,48))]),(222,240,254,255),2.6)
    ln(path([('M',(324,134)),('C',(342,122),(362,122),(374,134))]),(222,240,254,255),2.8)
    ln(path([('M',(542,49)),('C',(588,73),(630,108),(656,134))]),(14,20,30,255),9)   # A
    ln([(510,44),(506,136)],(14,20,30,255),8)                                          # B
    ln(path([('M',(396,56)),('C',(390,86),(386,112),(386,136))]),(14,20,30,200),4)    # quarter
    ln(path([('M',(408,48)),('C',(452,41),(504,41),(542,49))]),(222,240,254,255),2.6)  # roof chrome
    ln(path([('M',(358,136)),('C',(480,140),(590,139),(656,134))]),(222,240,254,255),2.6)
    poly([(392,38),(408,25),(422,37)],fill=(52,70,94,255),outline=(170,200,228,255),width=1.3)
    # M mirror at A base: angular cap, stalk to door
    poly([(622,128),(630,112),(656,106),(678,110),(682,122),(668,134),(638,135),(624,133)],
         fill=(70,92,118,255),outline=(208,230,250,255),width=2.0)
    ln(path([('M',(628,117)),('C',(646,112),(664,112),(676,117))]),(228,244,255,255),2.8)
    poly([(630,132),(656,131),(672,150),(644,152)] if variant>=2
         else [(634,134),(654,133),(666,147),(646,148)],fill=(28,40,56,255))
    # M side gill behind front arch, ahead of door
    poly([(706,152),(740,148),(741,160),(710,164)],fill=(10,15,22,255),
         outline=(204,226,248,255),width=1.6)
    ln([(713,158),(735,154)],(238,248,255,255),3.2)
    # pre-LCI headlight: long swept wedge, rear tip over arch, eyebrow + hex DRL
    poly([(822,146),(946,149),(971,165),(932,188),(848,179),(824,160)],
         fill=(15,27,43,255),outline=(196,222,248,255),width=1.8)
    ln(path([('M',(832,152)),('C',(884,152),(928,156),(962,164))]),(150,210,255,255),
       3.6 if variant>=2 else 5.0)
    for cx in (884,928):
        hexp=[(cx+dx,168+dy) for dx,dy in ((-13,-6),(-5,-9),(9,-9),(14,-2),(8,7),(-7,7),(-13,-6))]
        ln(hexp,(130,185,232,255) if variant>=2 else (150,205,250,255),
           2.2 if variant>=2 else 2.8)
        if variant<2:
            ImageDraw.Draw(_ov[0],'RGBA').ellipse([P((cx-3,166)),P((cx+3,172))],fill=(218,240,255,255))
    # kidney: foreshortened twin sliver inset in nose, double slats
    for kx0 in (952,966):
        if variant>=2:  # v3: smaller/dimmer kidney (v2 was larger)
            poly(path([('M',(kx0,165)),('C',(kx0+7,166),(kx0+10,170),(kx0+9,180)),
                       ('C',(kx0+8,190),(kx0+4,194),(kx0,194)),('C',(kx0-2,185),(kx0-2,174),(kx0,165))]),
                 fill=(8,12,18,255),outline=(140,166,196,255),width=1.5)
            for dx in (3,5):
                ln([(kx0+dx,170),(kx0+dx-1,189)],(126,152,182,255),1.3)
        else:
            poly(path([('M',(kx0,158)),('C',(kx0+9,159),(kx0+12,164),(kx0+11,180)),
                       ('C',(kx0+10,194),(kx0+5,200),(kx0,200)),('C',(kx0-3,188),(kx0-3,170),(kx0,158))]),
                 fill=(8,12,18,255),outline=(208,230,250,255),width=2.2)
            for dx in (3,6):
                ln([(kx0+dx,164),(kx0+dx-1,194)],(192,216,240,255),1.8)
    # front bumper intake: wide trapezoid, fin, slat, splitter lip
    poly(path([('M',(840,204)),('C',(890,198),(932,198),(954,203)),
               ('C',(952,224),(948,240),(940,250)),('L',(878,254)),
               ('C',(856,240),(842,224),(840,204))]),
         fill=(7,10,15,255),outline=(116,142,170,255),width=1.8)
    ln([(908,200),(892,252)],(100,126,154,255),5)
    ln([(844,256),(954,250)],(176,204,232,255),3.2)
    # taillight L wraparound + deck lip + trunk shut
    poly([(32,158),(108,152),(112,164),(84,170),(36,168)],fill=(198,38,58,255),
         outline=(255,152,164,255),width=1.6)
    ln([(42,163),(102,158)],(255,192,200,255),3.2)
    ln(path([('M',(42,152)),('C',(106,143),(176,139),(234,137))]),(210,234,252,255),3.4)
    ln(path([('M',(128,144)),('C',(124,174),(126,202),(134,226))]),(14,20,30,200),2.0)
    ln(path([('M',(38,208)),('C',(92,216),(142,218),(170,214))]),(134,166,198,200),2.2)
    poly([(40,226),(168,232),(164,256),(50,252)],fill=(9,13,19,255))
    for i in range(4):
        ln([(64+i*26,234),(60+i*26,252)],(72,94,118,255),3.4)
    for ex in (84,118):  # round tips (pre-LCI quad, near pair in profile)
        ImageDraw.Draw(_ov[0],'RGBA').ellipse([P((ex-14,246)),P((ex+14,268))],
                            fill=(170,180,192,255),outline=(36,44,54,255),width=max(1,int(1.8*sc)))
        ImageDraw.Draw(_ov[0],'RGBA').ellipse([P((ex-9,250)),P((ex+9,264))],fill=(18,22,28,255))
    ln(BODY+[BODY[0]],(156,188,220,170),1.8)
    _flush()
    wsize=int(TYRE_R*2*sc); wh=_wheel(wsize)
    for ax in (REAR_AXLE,FRONT_AXLE):
        layer.alpha_composite(wh,(int((ax-TYRE_R)*sc),int((WHEEL_Y-TYRE_R)*sc)))
    return layer.resize((w_px,int(w_px*0.300)),Image.LANCZOS)

if __name__=='__main__':
    import sys
    out=sys.argv[1] if len(sys.argv)>1 else '/tmp/hero.png'
    im=Image.new('RGB',(1440,540),(17,23,33))
    car=render_car(1280); im.paste(car,(80,110),car)
    im.save(out); print(out,im.size)
