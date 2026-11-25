"""Deterministic Croakmancer Phase 7 flipbooks, sprites, previews and QA.

Python 3 + NumPy + Pillow; FFmpeg and FFprobe on PATH or --ffmpeg-bin.
All coordinates in preview code are for the supplied 1280x720 board plate.
"""
from __future__ import annotations

import argparse
from functools import lru_cache
import json
import math as m
from pathlib import Path
import subprocess as sp

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
BOARD = ROOT.parent / 'citadel' / 'symbols' / 'board_mockup_6x5.png'
N, FPS = 256, 30
RES = Image.Resampling.LANCZOS
SPECS = {
    'X1_fireball': (36, (.66,.50), 375, (4,15,27,34), 'spellCast:fireball'),
    'X2_transmute_wave': (24, (.52,.49), 765, (4,10,15,20), 'spellCast:transmute'),
    'X3_smoke_ring': (18, (.50,.68), 302, (3,7,10,14), 'spellCast:dud'),
    'X4_lightning_bolt': (60, (.50,.83), 840, (8,14,23,40), 'stageUp'),
    'X5_splash': (15, (.50,.61), 260, (2,4,7,11), 'toadToHoard'),
    'X6_win_sparkle_burst': (9, (.50,.5), 215, (1,3,5,7), 'tumble'),
}

def clip(x):
    return np.clip(x, 0, 1)


def smooth(x):
    u = clip(x)
    return u*u*(3-2*u)


def ramp(x, start, stop):
    return smooth((x-start)/(stop-start))


def env(t, a, b, c, d):
    return float(ramp(t,a,b)*(1-ramp(t,c,d)))


def gauss(q):
    return np.exp(-np.minimum(14, q*q))


def noise_field(seed, dim):
    return np.random.default_rng(seed).random((dim,dim), dtype=np.float32)


FIELDS = [noise_field(1901+i*103, 64) for i in range(7)]
GRAIN = np.random.default_rng(7221).uniform(-.49,.49,(N,N)).astype(np.float32)


@lru_cache(maxsize=3)
def raster(scale):
    # Coordinates are always in the original 256-unit square. The seeded
    # shading fields and dither cells stay anchored to those design units.
    coord = (np.arange(round(N*scale), dtype=np.float32)+.5)/scale
    x,y = np.meshgrid(coord,coord)
    edge = smooth(np.minimum(np.minimum(x,y), np.minimum(N-x,N-y))/8-.45)
    ix = coord.astype(int)
    return x,y,edge,GRAIN[np.ix_(ix,ix)]


def noise(x, y, i):
    """Wrapped value noise with smooth interpolation, vectorized."""
    ix, iy = np.floor(x).astype('int32'), np.floor(y).astype('int32')
    fx, fy = smooth(x-ix), smooth(y-iy)
    f = FIELDS[i]
    a,b,c,d = f[iy%64,ix%64], f[iy%64,(ix+1)%64], f[(iy+1)%64,ix%64], f[(iy+1)%64,(ix+1)%64]
    return (a+(b-a)*fx)*(1-fy)+(c+(d-c)*fx)*fy


def marble(x, y, t):
    # Two-coordinate warp creates rolling eddies; offsets travel with the flow.
    dx = noise(x*.051+t,y*.059,0)-.5
    dy = noise(x*.052,y*.061-t,1)-.5
    u,v = x+20*dy, y-20*dx
    return (noise(u*.056,v*.09,2)*.49 + noise(u*.12,v*.159,3)*.32 + noise(u*.224,v*.29,4)*.19)


def pal(v, colors):
    rgb = np.array(colors, dtype=np.float32)
    return np.stack([np.interp(v,np.linspace(0,1,len(rgb)),rgb[:,k]) for k in range(3)],axis=-1).astype(np.float32)


class Paint:
    def __init__(self, scale=1):
        self.scale = scale
        self.size = round(N*scale)
        self.x,self.y,self.edge,self.grain = raster(scale)
        self.rgb = np.zeros((self.size,self.size,3), dtype=np.float32)  # premult only while painting
        self.alpha = np.zeros((self.size,self.size), dtype=np.float32)
        self.light = np.zeros_like(self.rgb)  # accumulated emission (RGB energy)

    def bell(self, cx, cy, rx, ry):
        return gauss(np.hypot((self.x-cx)/rx,(self.y-cy)/ry))

    def coat(self, color, opacity):
        a = np.asarray(clip(opacity),dtype=np.float32)
        self.rgb = self.rgb*(1-a[...,None])+a[...,None]*np.asarray(color,dtype=np.float32)
        self.alpha = self.alpha*(1-a)+a

    def glow(self,color,energy):
        self.light += np.asarray(energy,dtype=np.float32)[...,None]*np.asarray(color,dtype=np.float32)

    def mark(self, pts, color, opacity, emit=None, line=0):
        # Subpixel paths: supersample only their bounding box, not the whole sheet.
        a = np.asarray(pts)*self.scale
        line *= self.scale
        x0,y0 = np.maximum(0,np.floor(a.min(axis=0)-4-line)).astype(int)
        x1,y1 = np.minimum(self.size,np.ceil(a.max(axis=0)+4+line)).astype(int)
        if x1<=x0 or y1<=y0 or opacity<=0:
            return
        mask = Image.new('L', ((x1-x0)*3,(y1-y0)*3))
        d = ImageDraw.Draw(mask)
        p = [(float(x-x0)*3,float(y-y0)*3) for x,y in a]
        if line:
            d.line(p,fill=255,width=max(1,round(line*3)),joint='curve')
        else:
            d.polygon(p, fill=255)
        a = np.asarray(mask.resize((x1-x0,y1-y0),RES),dtype=np.float32)*(opacity/255)
        sl = np.s_[y0:y1,x0:x1]
        view = self.rgb[sl]
        view *= 1-a[...,None]
        view += a[...,None]*color
        b = self.alpha[sl]
        b *= 1-a
        b += a
        if emit is not None:
            self.light[sl] += a[...,None]*np.array(emit)

    def finish(self, strength=1.):
        base = pack(self.rgb,self.alpha,strength,self.edge,self.grain,max(1,round(self.scale)))
        # Normalizing emission by peak channel makes alpha carry energy and RGB
        # carry chroma; a nearly transparent fiery pixel retains orange, not black.
        strongest = self.light.max(axis=-1)
        glow = pack(self.light,strongest/255,strength,self.edge,self.grain,max(1,round(self.scale)))
        return base,glow


def pack(premult,alpha,strength,edge,grain,pixel_scale):
    rgb = np.divide(premult,np.maximum(alpha[...,None],1e-6))
    aa = clip(alpha)*edge*strength
    a8 = np.clip(np.floor(aa*255+.5+grain*.8),0,255).astype('uint8')
    # Two pixels of true straight-color dilation for bilinear atlas edges.
    valid = a8>0
    rgb[~valid]=0
    for _ in range(2*pixel_scale):
        old = valid.copy(); src = rgb.copy()
        for direction,axis in ((1,0),(-1,0),(1,1),(-1,1)):
            fill = ~valid & np.roll(old,direction,axis)
            rgb[fill] = np.roll(src,direction,axis)[fill]
            valid |= fill
    rgba = np.dstack((np.clip(np.rint(rgb),0,255).astype('uint8'),a8))
    rgba[:pixel_scale]=rgba[-pixel_scale:]=rgba[:,:pixel_scale]=rgba[:,-pixel_scale:]=0
    return Image.fromarray(rgba)


def diamond(p,x,y,length,width,angle,opacity,color,ember=False):
    c,s=m.cos(angle),m.sin(angle)
    def pts(poly):
        return [(x+a*c-b*s,y+a*s+b*c) for a,b in poly]
    p.mark(pts([(-length*.76,0),(-length*.14,-width*.52),(length*.43,-width*.25),(length*.56,width*.12),(length*.13,width*.51)]),color,opacity,color if ember else None)
    p.mark(pts([(-length*.36,-width*.09),(length*.34,-width*.24),(length*.26,width*.09),(-length*.08,width*.17)]),(255,237,163),opacity*.82)


def star(p,x,y,r,angle,opacity,col=(255,194,83)):
    # Curved taper by intermediate vertices; asymmetric north/south tips.
    def outline(scale,offset=0):
        points=[]
        for i in range(16):
            a=angle+i*m.tau/16+offset
            rr=([1.04,.27,.15,.28,.62,.22,.15,.26,.91,.25,.14,.22,.62,.23,.15,.27][i])*r*scale
            points.append((x+m.cos(a)*rr,y+m.sin(a)*rr))
        return points
    p.mark(outline(1),col,opacity,tuple(int(k*.57) for k in col))
    p.mark(outline(.55),(255,244,196),opacity*.91)


def drop(p,x,y,rx,ry,angle,opacity):
    c,s=m.cos(angle),m.sin(angle)
    def outline(arr):
        return [(x+u*rx*c-v*ry*s, y+u*rx*s+v*ry*c) for u,v in arr]
    p.mark(outline([(0,-1.26),(.62,-.55),(1,.04),(.82,.62),(.4,.9),(-.25,.93),(-.83,.53),(-.98,.03),(-.62,-.58)]),(15,107,89),opacity)
    p.mark(outline([(-.69,.29),(-.62,-.04),(-.21,-.56),(.04,-.64),(.52,-.18),(.63,.30),(.15,.68),(-.27,.66)]),(61,202,147),opacity*.83,(26,122,88))
    p.mark(outline([(-.65,.16),(-.31,-.32),(.01,-.49),(.04,-.25),(-.42,.16),(-.54,.42)]),(206,247,179),opacity*.96,(128,160,94))


def fire(t,scale=1):
    p=Paint(scale); X,Y=p.x,p.y
    cy=128+3*m.sin(t*9)
    u=X-170; v=Y-cy
    tail=clip(-u/132)
    vv=v+6*np.sin(u*.067+t*14)*tail+10*np.sin(u*.095+t*19)*tail**2
    n=marble(X*.81+t*153,Y,t*2)
    # Hot head, three oscillating flame tongues with progressively cooler wakes.
    head=np.hypot(u/39,(v+.07*u)/29)
    wake=np.abs(vv)/(30*(1-tail)**.75+2)+tail*.34
    veil=np.minimum(head,np.where(u<0,wake+1.8*ramp(-u,112,143),3))
    wis=(n-.5)*(.50+tail*1.13)
    body=1-ramp(veil+wis,.62,1.2)
    plume=p.bell(139,cy+3,66,31)*(1-ramp(X,182,222))*(.60+.40*n)
    p.coat((89,37,56),plume*.31)
    val=clip(1.09-veil*.53-tail*.67+(n-.5)*.93+.10*np.sin(vv*.32+u*.14+2*n+t*11))
    p.coat(pal(val,[(88,27,50),(155,45,36),(222,67,25),(255,128,33),(255,192,62),(255,237,136),(255,251,200)]),body*.99)
    seam=gauss((vv+6-8*np.sin(u*.085+t*12))/(2.7+tail*2))*p.bell(138,cy-5,54,26)*(0.41+0.59*n)
    p.coat((255,235,129),seam*.73)
    p.glow((255,109,24),p.bell(165,cy,47,40)*.35+plume*.24)
    p.glow((255,181,65),body*ramp(val,.43,.98)*.27)
    rng=np.random.default_rng(502)
    for i in range(42):
        a,b,c,d=rng.random(4)
        age=(t*(1.02+b*.35)+a)%1
        x=174-age*(65+102*b); y=cy+(c-.5)*(9+(37+73*d)*age)+5*m.sin(i*3+age*7)*age
        o=env(age,0,.07,.23,.98)*(.36+.64*d)
        diamond(p,x,y,3+12*b*(1-age),1.4+2.8*d,-(c-.5)*.52,o,(239,86+int(c*93),33),True)
    return p.finish(env(t,0,.055,.79,1))


def transmute(t,scale=1):
    p=Paint(scale); X,Y=p.x,p.y; cx=133
    v=(Y-128)/94
    curve=cx+26*(1-v*v)+10*np.sin(v*3.1+t*6)
    q=X-curve
    top=1-ramp(np.abs(v),.64,1.28)
    n=marble(X*.8+t*20,Y*.6-t*58,t*3.2)
    n2=marble(X*1.6-t*9,Y*1.1+t*33,t*1.7+11)
    edge_break=smooth((n2-.28)/.55)
    # Wide soft sheet: the body of the wave reads as a broad painted membrane,
    # not a thin gradient line, with a ragged noise-driven dissolve at its edge.
    sheet=gauss((q+34+(n2-.5)*14)/(30+16*n))*top
    body=pal(n,[(18,9,42),(36,17,88),(84,36,148),(140,68,206)])
    p.coat(body,sheet*(.55+.4*n)*(.6+.4*edge_break))
    p.glow((96,40,170),sheet*.14)
    # Trailing curling wisps, each with its own fragmented, decaying breakup.
    for i,(lag,w,col) in enumerate([(14,10,(132,68,196)),(30,14,(103,52,172)),(50,20,(80,42,140)),(74,26,(63,36,112))]):
        wob=(i*2.2+6)*np.sin(v*(5+i*1.3)+t*(7+i*.6)+i*1.1)
        wisp=gauss((q+lag+wob+(n2-.5)*10)/w)*top
        frag=smooth((n2-.15-i*.05)/.45)
        p.coat(col,wisp*(.52-.07*i)*frag)
        p.glow(col,wisp*.08*frag)
    # Crisp bright leading-edge highlight: a hard painted stroke, not a blend.
    rim=gauss((q+4)/3)*top*(.65+.35*edge_break)
    p.coat((249,232,255),rim*.9)
    p.glow((214,172,255),rim*.45)
    p.glow((150,70,245),gauss((q+14)/20)*top*.3)
    rng=np.random.default_rng(442)
    for i in range(40):
        a,b,c,d=rng.random(4); age=(a+t*(.7+.5*b))%1
        y=29+197*c+(d-.5)*age*17; s=(y-128)/94
        x=cx+26*(1-s*s)+10*m.sin(s*3.1+t*6)-(16+70*b)*age+8*d
        o=env(age,.03,.14,.51,.95)*(.46+.49*d)
        diamond(p,x,y,2+5*d,1+1.3*b,.2*c,o,(188+int(d*50),119,251),True)
        if i%9==0:
            star(p,x,y,4+5*b,.16+i,o*.85,(223,177,248))
    return p.finish(env(t,0,.09,.85,1))


def torus_normal(u,v,rc,z_bulge):
    # Fake per-pixel torus shading: rc is the in-plane radial offset across
    # the tube (-1 inner wall .. +1 outer wall), z_bulge is the surface's
    # height toward the viewer. This gives one continuous rounded shell
    # instead of a ring of separately-shaded lobes.
    r=np.hypot(u,v)+1e-6
    nx=rc*(u/r); ny=rc*(v/r)
    norm=np.sqrt(nx*nx+ny*ny+z_bulge*z_bulge)+1e-6
    return nx/norm,ny/norm,z_bulge/norm


def smoke(t,scale=1):
    p=Paint(scale); X,Y=p.x,p.y
    # Droop (sad dip) before the ring rises; puffs out of the wand cell and
    # climbs while slowly widening, then thins and frays apart at the end.
    sag=9*np.exp(-((t-.09)/.1)**2)
    cx=128-7*t; cy=179+sag-93*t
    grow=ramp(t,.03,.85)
    ring_r=9+55*grow
    squash=.60+.05*np.sin(t*4.4)
    spin=t*1.35
    thin=ramp(t,.66,1.)
    tube_r=(21-5*grow)*(1-.42*thin)
    u=X-cx; v=(Y-cy)/squash
    r=np.hypot(u,v); ang=np.arctan2(v,u)
    # Seamless angular noise (sampled on a circle in noise-space loops with
    # no seam) gives soft density variation around the ring's circumference,
    # not discrete lobes; the phase advances with spin so it rolls with it.
    k1=8.5
    an1=noise(np.cos(ang+spin*.6)*k1+k1+2,np.sin(ang+spin*.6)*k1+k1+2,5)
    an2=noise(np.cos(ang*3-spin*1.1)*k1*1.7+30,np.sin(ang*3-spin*1.1)*k1*1.7+30,6)
    density_mod=.70+.22*an1+.16*(an2-.5)
    # Fuzzy noise-broken outer boundary: warps the radial profile so the
    # silhouette is ragged, never a hard circle.
    edge_n=noise(X*.085+spin*1.3,Y*.085-spin*.8,4)
    wobble=(edge_n-.5)*(9+10*thin)
    rc=np.clip((r-ring_r+wobble)/tube_r,-2.2,2.2)
    profile=gauss(rc)
    rc1=np.clip(rc,-1,1)
    z=np.sqrt(np.clip(1-np.abs(rc1)**2,0,1))
    nx,ny,nz=torus_normal(u,v,rc1,z)
    # Continuous fake-sphere shading across the whole shell: top-left key
    # light, soft shadow elsewhere (replaces per-lobe shading).
    light=clip(nx*(-.60)+ny*(-.46)+nz*.70)
    body=profile*density_mod
    if thin>0:
        # Large-scale noise mask breaks the thinning shell into separate
        # drifting wisps rather than uniformly fading it.
        frag_n=noise(X*.052+t*2.6,Y*.05-t*1.6,2)
        keep=smooth((frag_n-thin*.95+.30)/.42)
        body=body*keep
    # Internal curl streaks tangential to the shell, advected by its own
    # spin so they visibly follow the ring's rotation.
    tang=ang*2.4+r*.05-spin*2.6
    curl=noise(np.cos(tang)*7+20,np.sin(tang)*7+20,3)-.5
    curl2=noise(np.cos(tang*1.7+1.3)*7+40,np.sin(tang*1.7+1.3)*7+40,0)-.5
    streak=(curl*.6+curl2*.4)*smooth((.95-np.abs(rc1))/.9)
    tones=[(20,15,32),(100,88,130),(228,218,244)]
    shade=pal(clip(light*1.15-.08+streak*.48),tones)
    p.coat(shade,clip(body)*.97)
    # Darker core underside: the lower-inner wall seen through the hole
    # stays in shadow, so the hole reads as a hole in a volume, not a hollow.
    underside=p.bell(cx,cy+ring_r*squash*.38,ring_r*.62,ring_r*squash*.46)
    under_mask=underside*clip(v/(ring_r*squash*.5+1e-6))*(1-thin*.35)
    p.coat((12,9,18),clip(under_mask)*.62*(1-thin*.45))
    # Soft lilac rim light, top-left only, riding the outer edge of the shell.
    rim_dir=clip(-u/ring_r*1.05-v/ring_r*.95)
    rim=gauss((np.abs(rc1)-.70)/.5)*rim_dir*smooth((.9-np.abs(rc1))/1.4)
    p.coat((226,206,248),rim*body*.85)
    p.glow((214,194,246),rim*body*.5)
    p.glow((150,138,180),body*clip(light-.4)*.22)
    # Soft noise-broken tendrils drifting off the thinning shell at the end.
    rng=np.random.default_rng(130)
    for i in range(9):
        an,d,e=rng.random(3); an*=m.tau
        x=cx+m.cos(an)*(ring_r+5*d+10*t); y=cy+m.sin(an)*(ring_r*squash+2+7*t)-9*t
        q=p.bell(x,y,2.6+6*thin*d,1.8+4*thin*e)
        p.coat((150,140,170),q*thin*(.10+.16*e)*ramp(an2,.15,.6))
    return p.finish(env(t,0,.1,.62,1))


def bolt_path(a,b,seed,amplitude,steps):
    rng=np.random.default_rng(seed)
    path=[np.array(a,dtype=float),np.array(b,dtype=float)]
    for i in range(steps):
        out=[]
        for start,end in zip(path,path[1:]):
            v=end-start; v=np.array([-v[1],v[0]])/max(1,np.linalg.norm(v))
            out.extend((start,(start+end)/2+v*rng.uniform(-amplitude,amplitude)))
        path=out+[path[-1]]; amplitude*=.56
    return np.array(path)


TRUNK=bolt_path((128,9),(128,212),7401,30,5)
BRANCHES=[]
for j,k in enumerate([4,8,11,17,19,23,27]):
    a=TRUNK[k]; b=(a[0]+(1 if j%2 else -1)*(23+j%3*10),a[1]+16+(j%3)*6)
    branch=bolt_path(a,b,981+j,8,3)
    BRANCHES.append((k/32,branch,1.42-(j%3)*.22))
    BRANCHES.append((k/32+.055,bolt_path(branch[4],(b[0]+(b[0]-a[0])*.22,b[1]+13),201+j,5,2),.65))


def trace(p,points,progress,width,opacity,colors):
    if progress<=0 or opacity<=.003:
        return
    n=len(points)-1; s=min(progress,1)*n; k=int(s)
    pts=list(points[:k+1]);
    if k<n:
        pts.append(points[k]+(points[k+1]-points[k])*(s-k))
    if len(pts)<2:
        return
    p.mark(pts,colors[0],opacity*.27,colors[0],line=width*4.2)
    p.mark(pts,colors[1],opacity*.76,tuple(int(c*.65) for c in colors[1]),line=width*1.80)
    p.mark(pts,colors[2],opacity, line=width*.76)


def lightning(t,scale=1):
    p=Paint(scale); X,Y=p.x,p.y; timing=t*59
    charge=env(t,0,.085,.15,.24)
    down=float(ramp(timing,8,12))
    # One fast strike. The rest is a single monotone decay, with slow particles.
    live=float(ramp(timing,10.5,13.4))*m.exp(-max(0,timing-14)/6.3)
    tail=float(ramp(timing,12,14))*(1-float(ramp(timing,24,55)))
    p.glow((128,67,224),p.bell(121,62,49,37)*charge*.30)
    p.coat((134,86,188),p.bell(126,27,49,10)*charge*.12)
    p.glow((104,173,255),p.bell(125,110,46,91)*live*.35)
    p.glow((70,218,165),p.bell(127,212,62,25)*live*.46)
    p.glow((153,191,238),p.bell(126,211,14,11)*live*.56)
    leader = env(timing,7,8.8,10.5,13)
    if leader:
        trace(p,TRUNK,down,.87,leader*.65,((95,65,166),(166,134,247),(218,199,249)))
    for j,(start,pts,w) in enumerate(BRANCHES):
        trace(p,pts,min(1,(down-start)*2.9),w,live*(.78-j*.025),((82,58,190),(142,143,255),(208,235,251)))
    trace(p,TRUNK,down,2.4,live,((48,91,191),(108,197,249),(228,245,238)))
    if tail:
        u=(X-128); v=Y-212
        radius=9+71*ramp(timing,11,35)
        wav=gauss((np.hypot(u,v*3.4)-radius)/2.55)*(.35+.65*noise(X*.12,Y*.27-t*3,2))
        wav*=p.bell(128,211,97,33)
        p.coat((94,210,164),wav*tail*.51)
        p.glow((64,232,190),wav*tail*.42)
    rng=np.random.default_rng(9391)
    for i in range(47):
        a,b,c,d=rng.random(4); age=(timing-12-8*a)/(19+26*d)
        o=env(age,0,.08,.30,1)*(.38+.58*b)
        if o:
            x=128+(b-.5)*(11+142*age); y=208-(29+115*c)*age+(32+46*a)*age*age
            diamond(p,x,y,3+6*d*(1-age),1+1.5*d,2.2*b-1,o,(97+int(89*a),221,187),True)
    return p.finish(env(t,0,.06,.92,1))


def splash(t,scale=1):
    p=Paint(scale); X,Y=p.x,p.y; cx,cy=128,157
    n=marble(X,Y*.79-t*94,t*4)
    x,y=X-cx,Y-cy
    radius=10+92*ramp(t,0,.96)
    rr=np.hypot(x,y*4)
    rip=gauss((rr-radius)/2.9)*(.30+.70*n)
    rip+=.51*gauss((rr-radius*.72)/2)*ramp(t,.22,.44)
    p.coat((27,152,103),rip*.81)
    p.glow((87,199,111),rip*.35)
    # An asymmetrical crown: ballistic spikes joined by an evolving liquid sheet.
    a=clip((x+62)/124)
    width=20+41*ramp(t,.02,.75)
    spread=np.abs(x)/width
    top=-(12+47*m.sin(m.pi*min(1,t*1.18)))*(.35+.65*spread**1.18)
    top += (6*np.sin(a*25+t*2)+2*np.sin(a*45-.6))*m.sin(m.pi*t)+8*(n-.5)
    base=3+8*gauss(x/34)
    body=(1-ramp(y,base,base+4))*ramp(y,top-2,top+6)*(1-ramp(spread,.90,1.08))
    ribs=.5+.5*np.sin(x*.36+y*.116*np.sign(x)+n*1.8)
    grain=clip(.22+.35*n+.23*ribs+.38*gauss((y-top-3)/6)-.12*gauss((y+9)/11))
    env_body=env(t,0,.11,.51,.84)
    p.coat(pal(grain,[(10,56,53),(18,103,76),(37,166,113),(116,218,139),(229,248,180)]),body*env_body*(.72+.24*n))
    # A softer under-sheet sits behind the crest for volumetric depth.
    under=(1-ramp(y,base+3,base+11))*ramp(y,top+5,top+15)*(1-ramp(spread,.95,1.15))
    p.coat((12,70,62),under*.30*env_body)
    lip=gauss((y-top-2)/2)*(1-ramp(spread,.96,1.08))*ramp(ribs,.13,.75)
    p.coat((209,245,173),lip*env(t,0,.13,.48,.78)*.88)
    # Crisp bright crest highlight, a hard painted stroke along the lip.
    crest=gauss((y-top+1)/1.3)*(1-ramp(spread,.9,1.06))
    p.coat((238,255,220),crest*env(t,0,.12,.46,.8)*.62)
    # Foam: noise-broken white flecks cling to the crest, not a flat tint.
    foam_n=noise(X*.32,Y*.34+t*7,4)
    foam=smooth((foam_n-.4)/.32)*gauss((y-top-1)/5)*(1-ramp(spread,.92,1.08))*ramp(ribs,.18,.62)
    p.coat((255,255,255),foam*env(t,0,.12,.5,.82)*.7)
    # Fine green-lit spray mist drifting above the crown.
    mist_n=noise(X*.52+t*9,Y*.5-t*5,0)
    mist=smooth((mist_n-.56)/.24)*gauss((y-top+7)/24)*(1-ramp(spread,.85,1.22))
    p.coat((150,230,180),mist*.20*env(t,0,.12,.5,.8))
    p.glow((133,255,168),mist*.32*env(t,0,.12,.5,.8))
    p.glow((111,225,117),(lip*.44+body*.16)*env(t,0,.11,.5,.84))
    rng=np.random.default_rng(6365)
    for i in range(34):
        u,v,w,h=rng.random(4); age=(t-u*.32)/(.59+.31*w)
        o=env(age,0,.13,.64,1)*(.37+.62*h)
        if o:
            dx=(v-.5)*2
            dy=-(102+131*w)*age+(68+74*u)*age*age
            drop(p,128+dx*(8+104*age),157+dy,1.4+3.3*w,2.1+5.9*h*(1-age*.62),dx*.73,o)
    return p.finish(env(t,0,.055,.83,1))


def win(t,scale=1):
    p=Paint(scale); X,Y=p.x,p.y; age=float(ramp(t,0,1))**.57
    hot=env(t,0,.18,.30,.66)
    n=marble(X,Y,t*3)
    p.glow((255,169,46),p.bell(128,128,33+22*t,34+14*t)*hot*.47)
    p.glow((255,231,139),p.bell(128,128,13+9*t,14+8*t)*hot*.59)
    q=np.hypot(X-128,(Y-128)*1.12)
    arc=gauss((q-8-62*age)/(1.4+2.4*(1-t)))*ramp(n,.28,.66)
    p.coat((241,182,78),arc*env(t,.06,.19,.27,.67)*.51)
    p.glow((240,155,65),arc*env(t,.06,.19,.27,.67)*.29)
    rng=np.random.default_rng(4302)
    for i in range(37):
        u,v,w,h=rng.random(4); a=i*2.39996+w*.47
        tx,ty=m.cos(a),m.sin(a)
        x=128+tx*(12+v*74)*age; y=128+ty*(13+v*74)*age+12*t*t
        o=env(t,u*.34,.18+u*.35,.25+h*.46,.77+.23*w)*(.63+.37*w)
        if i%5==0:
            star(p,x,y,(7+15*w)*(.76+.24*hot),a*.39,o,((255,198,89) if i%2 else (197,240,160)))
        else:
            diamond(p,x,y,3+16*h*(1-t),1+3*w,a,o,(250,161+int(u*58),61+int(h*62)),True)
    star(p,128,128,22+19*age,-.19,hot*.93)
    return p.finish(env(t,0,.10,.87,1))


RENDERERS = dict(zip(SPECS,(fire,transmute,smoke,lightning,splash,win)))


def sprite(kind,scale=1):
    # Preserve the original 4x AA footprint at each density. Never sample the
    # finished 64 px texture to create its 128 px counterpart.
    p=Paint(scale); X,Y=p.x,p.y
    if kind=='sparks':
        diamond(p,128,128,99,24,-.32,.99,(245,151,59),True)
        p.glow((255,159,66),p.bell(132,126,42,16)*.52)
    elif kind=='embers':
        n=marble(X,Y,0)
        f=np.hypot((X-128+.36*(Y-128))/31,(Y-128)/30)+(n-.5)*.66
        p.coat(pal(clip(.94-.53*f+(n-.5)*1.03),[(86,29,39),(145,47,37),(221,81,29),(255,184,66),(255,240,138)]),1-ramp(f,.64,1.09))
        p.glow((255,99,21),p.bell(128,128,50,48)*.54)
    elif kind=='droplets':
        drop(p,128,128,31,39,-.30,1)
        p.glow((83,197,131),p.bell(122,122,37,40)*.22)
    else:
        star(p,128,128,56,-.11,1)
        p.glow((255,195,81),p.bell(128,128,35,35)*.54)
    return [im.resize((64*scale,64*scale),RES) for im in p.finish()]


# Board plate at 1280: 6x5 cells, 128 px master, 128*2/3 here.
# These selections affect only the preview; the game should use the event's cells.
LOWS = ((0,0),(0,2),(0,3),(0,4),(0,5),(1,0),(1,1),(1,4),
        (2,1),(2,2),(2,3),(2,4),(3,0),(3,2),(3,3),(3,4),(3,5),(4,1),(4,2),(4,4))
ASH = ((2,1),(2,2),(2,3),(2,4))
WIN = ((1,0),(2,1),(2,3),(3,0))


def center(r,c):
    return ((320+64*c)*4/3,(162+64*r)*4/3)


def board_tiles(board):
    tiles={}
    tx,ty=np.meshgrid(np.arange(83,dtype=np.float32)-41,np.arange(83,dtype=np.float32)-41)
    edge=(1-ramp(np.abs(tx),36,41))*(1-ramp(np.abs(ty),36,41))
    for cell in LOWS:
        x,y=(round(i)-41 for i in center(*cell))
        roi=board.crop((x,y,x+83,y+83))
        rgb=np.asarray(roi,dtype=np.float32)
        bg=np.median(rgb[(np.abs(tx)>33)|(np.abs(ty)>35)],axis=0)
        d=np.max(np.abs(rgb-bg),axis=-1)
        alpha=ramp(d,12,39)*edge
        # Cell plate estimate from its clear outer rim; keep all untouched cells exact.
        lightgrid=1-.052*np.hypot((tx+9)/42,(ty+27)/45)
        vacant=np.clip(lightgrid[...,None]*bg*1.047,0,255)
        vacant=rgb*(1-edge[...,None])+vacant*edge[...,None]
        tiles[cell]=(x,y,rgb,alpha,vacant)
    return tiles, tx,ty


def u8(a):
    return np.clip(np.rint(a),0,255).astype('uint8')


def paste_rgb(board,rgb,xy):
    board.paste(Image.fromarray(u8(rgb)),xy)


def effect_pos(key,t):
    if key.startswith('X1'):
        f=.10*t+.90*float(ramp(t,-.08,1.0))
        return (298+705*f, 381+6*m.sin(t*m.pi*2))
    if key.startswith('X2'):
        return (309+655*t,380)
    if key.startswith('X3'):
        # Crawl up from the leftmost second-row low; not a whole-board fog.
        return center(1,0)
    if key.startswith('X4'):
        return (*center(4,3)[:1],589)
    if key.startswith('X5'):
        return (1074,366)
    raise ValueError(key)


def ash_tiles(scene,ctx,t):
    tiles,xg,yg=ctx
    for idx,cell in enumerate(ASH):
        x,y,rgb,alpha,vacant=tiles[cell]
        f=(center(*cell)[0]-298)/705
        touch=float(np.interp(f,[.10*s+.90*ramp(s,-.08,1) for s in np.linspace(0,1,101)],np.linspace(0,1,101)))
        a=(t-touch+.055)/.37
        if a<=0:
            continue
        n=noise(xg*.18+11, yg*.20+idx*6+15,2)*.72+noise(xg*.46,yg*.42,4)*.28
        burn=ramp(a+.24*n,.0,.29)*alpha
        erosion=ramp(a*1.11+(n-.5)*.62+yg*.009,.19,.95)*alpha
        luma=rgb@np.array([.22,.69,.09]); soot=22+luma*.27
        gray=soot[...,None]*np.array([1.12,.99,1.02])
        hot=(gauss((a-.23+(n-.5)*.38+yg*.004)/.11)*ramp(n,.42,.79)*alpha)[...,None]
        mat=rgb*(1-burn[...,None])+gray*burn[...,None]+hot*np.array([151,45,5])
        mat=mat*(1-erosion[...,None])+vacant*erosion[...,None]
        paste_rgb(scene,mat,(x,y))
        rng=np.random.default_rng(872+idx)
        d=ImageDraw.Draw(scene,'RGBA')
        for _ in range(28):
            u,v,w,h=rng.random(4); q=(a-.55*u)/(.60+.69*v)
            o=env(q,0,.09,.25,1)
            if o:
                k=x+16+51*w+q*(10+21*h); l=y+19+44*h-q*(11+41*v)
                col=(229,98+int(h*58),35) if h>.68 and q<.45 else (123,103,100)
                d.polygon(((k,l-2*w),(k+1.7+2.7*v,l),(k,l+1+2*h),(k-2,l+1)),fill=(*col,int(218*o)))


def flip_tiles(scene,ctx,t):
    tiles,_,_=ctx
    for idx,cell in enumerate(LOWS):
        x,y,rgb,alpha,vacant=tiles[cell]
        cx,cy=center(*cell); wave=309+655*t+47
        age=(wave-cx-7*(cell[0]-2))/103
        if age <=0:
            continue
        alt=tiles[LOWS[(idx+3)%len(LOWS)]]
        new_rgb, new_alpha=(rgb,alpha) if age<.5 else (alt[2],alt[3])
        width=max(2,round(83*abs(m.cos(m.pi*min(age,1)))**.84))
        f=env(age,0,.33,.66,1)
        base=Image.fromarray(u8(vacant))
        face=Image.fromarray(np.dstack((u8(new_rgb+f*np.array([48,14,61])),u8(new_alpha*255))))
        face=face.resize((width,83),RES)
        base.paste(face,((83-width)//2,0),face.getchannel('A'))
        scene.paste(base,(x,y))


def boost_cells(scene,ctx,t):
    tiles,xg,yg=ctx
    for idx, cell in enumerate(WIN):
        x,y,rgb,alpha,vacant=tiles[cell]
        age=t-idx*.016
        hot=env(age,.02,.14,.29,.62)
        gone=float(ramp(age,.11,.52))
        fall=float(ramp(age,.51,.88))
        if not gone:
            paste_rgb(scene,rgb+hot*alpha[...,None]*[56,37,10],(x,y))
            continue
        frag=noise(xg*.22+idx,yg*.25,3)-.5
        remove=ramp(gone*1.32+frag*.61+yg*.006,.14,1)*alpha
        mat=rgb*(1-remove[...,None])+vacant*remove[...,None]
        mat+=hot*alpha[...,None]*[56,37,10]
        base=Image.fromarray(u8(mat))
        if fall:
            alt=tiles[LOWS[(idx+7)%len(LOWS)]]
            face=Image.fromarray(np.dstack((u8(alt[2]),u8(alt[3]*255))))
            offset=round(-36*(1-fall)+4*m.sin(fall*m.pi)*fall)
            base.paste(face,(0,offset),face.getchannel('A'))
        scene.paste(base,(x,y))


def add_pair(scene,body,glow,xy,pivot,size):
    size=round(size); x,y=(round(v-size*k) for v,k in zip(xy,pivot))
    left,top=max(0,x),max(0,y)
    right,bot=min(scene.width,x+size),min(scene.height,y+size)
    if right<=left or bot<=top:
        return
    box=left-x,top-y,right-x,bot-y
    a=body.resize((size,size),RES).crop(box)
    g=glow.resize((size,size),RES).crop(box)
    scene.paste(a,(left,top),a.getchannel('A'))
    lit=np.asarray(g,dtype=np.uint16)
    rgb=np.asarray(scene.crop((left,top,right,bot)),dtype=np.uint16)
    rgb=np.minimum(rgb+((lit[:,:,:3]*lit[:,:,3:]+127)//255),255).astype('uint8')
    scene.paste(Image.fromarray(rgb),(left,top))


def composite(key,t,board,ctx,body,glow):
    scene=board.copy()
    _,pivot,px,_,_=SPECS[key]
    size=px*2/3
    if key.startswith('X1'):
        ash_tiles(scene,ctx,t)
    elif key.startswith('X2'):
        flip_tiles(scene,ctx,t)
    elif key.startswith('X6'):
        boost_cells(scene,ctx,t)
        for i,cell in enumerate(WIN):
            add_pair(scene,body,glow,center(*cell),pivot,size*(.85+(i%3)*.095))
        return scene
    add_pair(scene,body,glow,effect_pos(key,t),pivot,size)
    return scene


def executable(bin_dir,name):
    if bin_dir:
        return str(Path(bin_dir)/ (name+('.exe' if (Path(bin_dir)/(name+'.exe')).is_file() else '')))
    return name


def cache_dir():
    p=ROOT/'_frames'; p.mkdir(exist_ok=True)
    return p


def mp4_writer(ffmpeg,out):
    return sp.Popen([ffmpeg,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1280x720','-framerate',str(FPS),'-i','-','-an','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p','-vf','scale=out_color_matrix=bt709','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(out)],stdin=sp.PIPE)


def atlas_grid(count):
    cols=8 if count>16 else 4
    rows=1 << (((count+cols-1)//cols-1).bit_length())
    return cols,rows


def payload(key,count,pivot,px,event,cols,rows,scale=1):
    n=N*scale
    suffix='_2x' if scale==2 else ''
    return {
        'id':key.split('_')[0], 'event':event, 'fps':FPS, 'frameCount':count, 'durationSeconds': count/FPS, 'loop':False,
        'frameSize':{'width':n,'height':n}, 'atlasSize':{'width':cols*n,'height':rows*n}, 'columns':cols,'rows':rows,
        'frameOrder':'row-major, left-to-right, top-to-bottom','pivot':{'x':pivot[0],'y':pivot[1],'units':'normalized top-left origin'},
        'blendModes':{'color':'normal','glow':'additive (srcAlpha, one)'}, 'textureAlpha':'straight',
        'atlases':{'color':key+'_flipbook'+suffix+'.png','glow':key+'_glow_add'+suffix+'.png'},
        'sampling':{'filter':'linear','mipmaps':False,'tileGutterPixels':3*scale},
        'recommendedScale':{'multiplierAt1920x1080':px/n,'frameWidthAt1920x1080':px,'frameWidthIn128pxCells':px/128},
        'frames':[{'x':(i%cols)*n,'y':(i//cols)*n,'w':n,'h':n} for i in range(count)]
    }


def save_json(path,data):
    path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')


def render_atlases(key,count,cols,rows,scale=1,preview=None):
    n=N*scale
    size=cols*n,rows*n
    assert max(size)<=4096
    color=Image.new('RGBA',size)
    emit=Image.new('RGBA',size)
    for i in range(count):
        t=i/(count-1)
        body,glow=RENDERERS[key](t,scale)
        xy=((i%cols)*n,(i//cols)*n)
        color.paste(body,xy); emit.paste(glow,xy)
        if preview is not None:
            preview(t,body,glow)
    suffix='_2x' if scale==2 else ''
    color.save(ROOT/(key+'_flipbook'+suffix+'.png'),compress_level=6)
    emit.save(ROOT/(key+'_glow_add'+suffix+'.png'),compress_level=6)


def build(ffmpeg):
    with Image.open(BOARD) as original:
        assert original.size==(1920,1080),original.size
        board=original.convert('RGB').resize((1280,720),RES)
    ctx=board_tiles(board)
    for key,(count,pivot,px,keys,event) in SPECS.items():
        print('render',key,count,flush=True)
        cols,rows=atlas_grid(count)
        pending=cache_dir()/(key+'.mp4')
        proc=mp4_writer(ffmpeg,pending)
        try:
            def preview(t,body,glow):
                scene=composite(key,t,board,ctx,body,glow)
                proc.stdin.write(scene.tobytes())
            render_atlases(key,count,cols,rows,preview=preview)
        finally:
            proc.stdin.close()
            rc=proc.wait()
        if rc:
            raise RuntimeError(f'FFmpeg failed ({rc}): {key}')
        pending.replace(ROOT/(key+'_preview.mp4'))
        render_atlases(key,count,cols,rows,scale=2)
        meta=payload(key,count,pivot,px,event,cols,rows)
        meta['scale2x']=payload(key,count,pivot,px,event,cols,rows,scale=2)
        save_json(ROOT/(key+'.json'),meta)
    path=ROOT/'particles'; path.mkdir(exist_ok=True)
    for scale in (1,2):
        suffix='_2x' if scale==2 else ''
        for kind in ('sparks','embers','droplets','stars'):
            a,b=sprite(kind,scale)
            a.save(path/(kind+suffix+'.png')); b.save(path/(kind+'_glow_add'+suffix+'.png'))


def decoded(ffmpeg,key,frames):
    cmd=[ffmpeg,'-hide_banner','-loglevel','error','-i',str(ROOT/(key+'_preview.mp4')),
         '-vf','select='+ '+'.join(f'eq(n\\,{i})' for i in frames),'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']
    raw=sp.check_output(cmd); step=1280*720*3
    assert len(raw)==step*len(frames),(key,len(raw))
    return [Image.frombytes('RGB',(1280,720),raw[x:x+step]) for x in range(0,len(raw),step)]


def qa_sheet(ffmpeg):
    w,h=1536,1376
    sheet=Image.new('RGB',(w,h),(16,12,25)); d=ImageDraw.Draw(sheet)
    sans=ImageFont.load_default(size=16); title=ImageFont.load_default(size=26)
    d.text((28,18),'CROAKMANCER  /  PHASE 07',font=title,fill='#f7d58c')
    d.text((29,55),'ATLAS + ADDITIVE  /  FOUR KEY FRAMES FROM THE ENCODED BOARD PREVIEW',font=sans,fill='#a49cb9')
    review=Image.new('RGB',(1280,3*360));
    spots={'X1':15,'X2':10,'X3':7,'X4':14,'X5':4,'X6':3}
    for row,(key,(count,pivot,px,keys,event)) in enumerate(SPECS.items()):
        y=92+row*193
        d.line((28,y-4,w-28,y-4),fill='#433450')
        d.text((28,y+2),key.replace('_',' ').upper(),font=sans,fill='#f0d9a6')
        d.text((281,y+2),f'{count} frames  /  {count/FPS:.2f}s',font=sans,fill='#a49cb9')
        frames=decoded(ffmpeg,key,keys)
        idx=spots[key[:2]]; hero=frames[keys.index(idx)]
        if key[:2]=='X1': crop=(325,261,928,497)
        elif key[:2]=='X2': crop=(365,166,909,605)
        elif key[:2]=='X3': crop=(316,189,549,386)
        elif key[:2]=='X4': crop=(562,75,890,616)
        elif key[:2]=='X5': crop=(964,243,1191,458)
        else: crop=(360,224,770,532)
        hero.save(cache_dir()/(key+'_decoded.png'))
        review.paste(hero.resize((640,360),RES),((row%2)*640,(row//2)*360))
        cols,_=atlas_grid(count); sx,sy=(idx%cols)*N,(idx//cols)*N
        box=sx,sy,sx+N,sy+N
        swatch=Image.new('RGB',(146,146),(28,19,37))
        with Image.open(ROOT/(key+'_flipbook.png')) as a, Image.open(ROOT/(key+'_glow_add.png')) as b:
            add_pair(swatch,a.crop(box),b.crop(box),(0,0),(0,0),146)
        sheet.paste(swatch,(28,y+26))
        for j,(i,frame) in enumerate(zip(keys,frames)):
            x=193+j*333
            sheet.paste(frame.resize((308,173),RES).crop((0,0,308,151)),(x,y+25))
            # Small zoom inset avoids hiding framing/context in the MP4 sample.
            z=frame.crop(crop); z.thumbnail((95,102),RES)
            d.rectangle((x+304-z.width-3,y+29,x+305,y+31+z.height),fill='#d4a663')
            sheet.paste(z,(x+304-z.width,y+30))
            d.rectangle((x+5,y+152,x+51,y+172),fill='#1c1327')
            d.text((x+9,y+152),f'{i:02d}f',font=sans,fill='#ead2a0')
    d.text((28,1265),'PARTICLE TEXTURES',font=sans,fill='#d3b786')
    for j,k in enumerate(('sparks','embers','droplets','stars')):
        x=28+j*142
        swatch=Image.new('RGB',(60,60),(28,19,37))
        with Image.open(ROOT/'particles'/(k+'.png')) as a, Image.open(ROOT/'particles'/(k+'_glow_add.png')) as b:
            add_pair(swatch,a,b,(0,0),(0,0),60)
        sheet.paste(swatch,(x,1294))
        d.text((x+63,1315),k,font=sans,fill='#c4b7d2')
    sheet.save(ROOT/'QA_vfx.png',compress_level=6)
    review.save(cache_dir()/'decoded_peaks.png')


def verify_lightning(ffmpeg):
    """Regression check for one localized bright phase, not a WCAG certification."""
    path=ROOT/'X4_lightning_bolt_preview.mp4'
    cmd=[ffmpeg,'-v','error','-i',str(path),'-f','rawvideo','-pix_fmt','rgb24','-']
    areas=[]; base=None; step=1280*720*3
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        assert proc.stdout is not None
        while raw:=proc.stdout.read(step):
            assert len(raw)==step
            rgb=np.frombuffer(raw,dtype=np.uint8).reshape((720,1280,3)).astype(np.uint16)
            # Integer BT.709 luma coefficients, enough for code-value comparison.
            luma=((54*rgb[:,:,0]+183*rgb[:,:,1]+19*rgb[:,:,2])>>8).astype(np.int16)
            if base is None:
                base=luma
            areas.append(float(np.mean(luma-base>=32)))
        assert proc.wait()==0
    active=np.array(areas)>.005
    onsets=np.flatnonzero(np.diff(np.r_[False,active].astype(int))==1)
    assert len(areas)==60 and len(onsets)==1 and max(areas)<.10,(areas,onsets)
    print(f'X4 decoded luma audit: one bright phase from frame {onsets[0]}, peak affected area {max(areas):.2%} (delta >=32 of 255).',flush=True)


def verify(ffmpeg,ffprobe):
    for key,(count,pivot,px,keys,event) in SPECS.items():
        cols,rows=atlas_grid(count)
        meta=json.loads((ROOT/(key+'.json')).read_text(encoding='utf-8'))
        assert meta.pop('scale2x')==payload(key,count,pivot,px,event,cols,rows,scale=2),key
        assert meta==payload(key,count,pivot,px,event,cols,rows),key
        for scale in (1,2):
            n,gutter=N*scale,3*scale
            assert max(cols*n,rows*n)<=4096
            suffix='_2x' if scale==2 else ''
            for kind in ('_flipbook','_glow_add'):
                with Image.open(ROOT/(key+kind+suffix+'.png')) as im:
                    assert im.mode=='RGBA' and im.size==(cols*n,rows*n)
                    data=np.asarray(im)
                    maxima=[]
                    for i in range(cols*rows):
                        x,y=i%cols*n,i//cols*n
                        tile=data[y:y+n,x:x+n]; a=tile[:,:,3]
                        assert not a[:gutter].any() and not a[-gutter:].any() and not a[:,:gutter].any() and not a[:,-gutter:].any(),(key,i)
                        peak=int(a.max()); maxima.append(peak)
                        if i in (0,count-1) or i>=count:
                            assert not peak and not tile.any(),(key,suffix,i)
                        if kind=='_glow_add' and peak:
                            assert np.min(tile[:,:,:3][a>0].max(axis=1))>=254, (key,suffix,i)
                    assert max(maxima)>9,(key,suffix,max(maxima))
        out=sp.check_output([ffprobe,'-v','error','-select_streams','v:0','-count_frames','-show_entries','stream=codec_name,width,height,avg_frame_rate,nb_read_frames,duration,pix_fmt','-of','json',str(ROOT/(key+'_preview.mp4'))])
        stream=json.loads(out)['streams'][0]
        assert (stream['width'],stream['height'],stream['avg_frame_rate'],int(stream['nb_read_frames']),stream['codec_name'],stream['pix_fmt'])==(1280,720,'30/1',count,'h264','yuv420p'),stream
        assert abs(float(stream['duration'])-count/FPS)<1e-5,stream
        print(key,f'{cols*N}x{rows*N}',f"{stream['nb_read_frames']} frames / {stream['duration']} s",flush=True)
    for p in sorted((ROOT/'particles').glob('*.png')):
        with Image.open(p) as a:
            n=128 if p.name.endswith('_2x.png') else 64
            assert a.mode=='RGBA' and a.size==(n,n) and a.getchannel('A').getbbox(),p
    assert len(list((ROOT/'particles').glob('*.png')))==16
    verify_lightning(ffmpeg)
    bulk=sum(p.stat().st_size for p in ROOT.rglob('*') if p.is_file() and not {'_frames','__pycache__'}.intersection(p.relative_to(ROOT).parts))
    assert bulk<60_000_000,bulk
    print(f'Verified 24 atlases, 6 previews, 6 metadata files and 16 particle maps; {bulk:,} deliverable bytes.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ffmpeg-bin', help='directory with ffmpeg and ffprobe')
    parser.add_argument('--verify-only',action='store_true')
    args=parser.parse_args()
    ffmpeg=executable(args.ffmpeg_bin,'ffmpeg'); ffprobe=executable(args.ffmpeg_bin,'ffprobe')
    if not args.verify_only:
        build(ffmpeg)
        qa_sheet(ffmpeg)
    verify(ffmpeg,ffprobe)


if __name__=='__main__':
    main()
