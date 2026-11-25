"""Build Citadel's unframed symbols. Python/Pillow/NumPy + ffmpeg/ffprobe; no services.

Run with the art venv. Override FFMPEG and FFPROBE with executable paths if needed.
PNG frames are retained under frames/ as 1024 RGBA for reuse; clip plates are 512 opaque.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
from fractions import Fraction

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
CIT = HERE.parent
RAW = CIT.parent / '_raw' / 'v5'
AA = Image.Resampling.LANCZOS
BC = Image.Resampling.BICUBIC
N = 1024
SIZE = (N, N)
MATTE = (12, 20, 27, 255)  # H1 Wise preview matte
WIN_FPS, WIN_COUNT, LAND_FPS, LAND_COUNT = 30, 40, 60, 12
Y, X = np.ogrid[:N, :N]
PICKS = {
    'L1': ('crimson_flask', 1, 765, (255, 91, 60)),
    'L2': ('eye_flask', 1, 765, (71, 167, 255)),
    'L3': ('skull_bottle', 1, 780, (106, 255, 105)),
    'L4': ('sealed_scroll', 1, 812, (255, 219, 136)),
    'L5': ('spiral_tablet', 2, 770, (54, 241, 255)),
    'S': ('hexbook', 1, 832, (203, 99, 255)),
    'T': ('hex_toad', 3, 778, (166, 248, 82)),
}
HIGH = {'H1':'H1_wise', 'H2':'H2_ignatia', 'H3':'H3_grimsby', 'H4':'H4_mossbeard', 'H5':'H5_gerald'}
BOARD = [
    'L3 H2 L1 L4 L5 L2',
    'L1 L5 H4 H2 L3 T',
    'H4 L2 L3 L1 L4 S',
    'L1 H3 L4 L5 L3 L2',
    'H5 L5 L2 S L4 H1',
]
# Guard splines prevent object-colored spill selecting the floor, and explicitly
# remove the silhouette of both generated candles. Coordinates are source pixels.
SUPPORT = {
    'L1': [(92,0),(885,0),(885,702),(759,754),(727,817),(690,855),(653,882),(608,902),(551,915),(494,917),(442,913),(398,904),(356,887),(322,865),(298,840),(276,798),(92,750)],
    'L2': [(25,0),(930,0),(930,645),(752,701),(749,767),(733,815),(710,849),(676,876),(635,894),(591,906),(535,914),(480,914),(436,905),(395,890),(359,870),(328,842),(299,794),(272,732),(25,698)],
    'L3': [(103,0),(645,0),(699,72),(690,129),(731,219),(900,285),(961,1006),(127,1006),(103,430)],
    'L5': [(0,1024),(0,290),(150,290),(186,250),(207,170),(217,141),(229,126),(266,117),(293,117),(343,108),(510,77),(790,1),(1023,1),(1023,1023)],
    'S': [(0,1023),(0,610),(244,355),(299,293),(351,233),(399,180),(435,154),(460,144),(482,147),(524,155),(586,159),(637,87),(674,29),(829,20),(956,98),(1023,268),(1023,1023)],
}
# Page/cover boundary follows the front leather and clasp. The leftmost part
# represents the binding; the far corner is the hinge in image space.
SEAM = [(77,568),(112,591),(162,605),(220,624),(292,645),(359,664),(435,685),(513,703),(577,723),(627,737),(644,713),(678,661),(729,595),(772,534),(803,482),(834,429),(865,377),(895,318)]
HINGE = (895,318)
CRACKS = [([(556,509),(635,492),(690,450),(738,437)],8), ([(620,426),(671,383),(692,336),(738,318)],7), ([(454,646),(429,680),(386,684),(350,738),(323,753)],7), ([(685,640),(730,685),(783,694),(802,735)],7), ([(382,530),(335,548),(307,592),(275,601)],6), ([(543,391),(520,347),(560,309),(570,278)],6)]


def lb(value):
    return Image.fromarray(np.uint8(np.clip(value, 0, 255) + .5))


def rgba():
    return Image.new('RGBA', SIZE)


def smooth(a, b, x):
    u = np.clip((x-a)/(b-a), 0, 1)
    return u*u*(3-2*u)


def ease_out(u):
    return 1-(1-u)**3


def ease_in(u):
    return u*u*u


def back(u):
    return 1 + 2.35*(u-1)**3 + 1.35*(u-1)**2


def keyed(i, keys):
    for (a,x,_), (b,y,f) in zip(keys,keys[1:]):
        if i <= b:
            u = max(0., (i-a)/(b-a))
            return x + (y-x)*f(u)
    return keys[-1][1]


def gate(i,a,b,c,d):
    return float(smooth(a,b,i)*(1-smooth(c,d,i)))


def mask(poly, feather=0):
    p = Image.new('L', SIZE)
    ImageDraw.Draw(p).polygon(poly, fill=255)
    return p.filter(ImageFilter.GaussianBlur(feather)) if feather else p


def flood(eligible, interior=()):
    # Always connect all four edges to one seed by padding with eligible pixels.
    region = Image.fromarray(np.pad(eligible.astype('uint8')*255, 1, constant_values=255)).copy()
    ImageDraw.floodfill(region, (0,0), 128)
    for x,y in interior:
        assert eligible[y,x],(x,y)
        ImageDraw.floodfill(region,(x+1,y+1),128)
    return np.asarray(region)[1:-1,1:-1] == 128


def navy_field(rgb):
    # Robust row-by-row approximation from both margins; the samples omit the
    # actual candle/flask region and recover the low-frequency blue falloff.
    left = np.median(rgb[:, 7:44],axis=1)
    right = np.median(rgb[:, -45:-8],axis=1)
    def soft(c):
        return np.asarray(Image.fromarray(np.uint8(c+.5).reshape(N,1,3)).filter(ImageFilter.GaussianBlur(24)),dtype=np.float32)
    return soft(left)*(1-X[...,None]/1023) + soft(right)*(X[...,None]/1023)


def patch_wax(key, src):
    if key == 'L5':
        p = [(189,258),(203,221),(207,174),(218,137),(232,123),(268,111),(297,112),(309,132),(295,159),(275,184),(246,205),(224,246)]
        shift, tint = (-79,9), (.82,.86,.91)
    elif key == 'S':
        p = [(227,355),(267,302),(305,250),(353,194),(407,145),(453,136),(481,163),(481,191),(471,218),(436,245),(410,265),(372,296),(322,331),(277,342),(249,361)]
        shift, tint = (-76,-61), (.70,.77,1.04)
    else:
        return src
    m = mask(p,7)
    v = np.asarray(src.transform(SIZE,Image.Transform.AFFINE,(1,0,-shift[0],0,1,-shift[1]),BC),dtype=np.float32)
    sample = Image.fromarray(np.uint8(np.clip(v*np.array(tint)[None,None,:],0,255)))
    out = Image.composite(sample,src,m)
    if key=='S':
        arr=np.asarray(out,dtype=np.float32).copy()
        r,g,b=np.moveaxis(arr,-1,0)
        warm=smooth(11,63,r-b)*np.exp(-(((X-423)/106)**2+((Y-226)/85)**2))
        r*=1-.35*warm; g*=1-.26*warm; b+=21*warm
        out=Image.fromarray(np.uint8(np.clip(arr,0,255)+.5))
    return out


def trim(im):
    a = np.asarray(im).copy()
    a[a[...,3]==0,:3] = 0
    return Image.fromarray(a)


def resize(im, size):
    # Pillow's RGBA Lanczos performs premultiplied filtering internally;
    # explicit RGBa keeps it consistent with the motion transforms.
    return trim(im.convert('RGBa').resize(size,AA).convert('RGBA'))


def cut(key, src):
    rgb = np.asarray(src,dtype=np.float32)
    field = navy_field(rgb)
    navy = np.median(field.reshape(-1,3),axis=0)
    clean = np.asarray(patch_wax(key,src),dtype=np.float32)
    allow = np.asarray(mask(SUPPORT[key],1.05),dtype=np.float32)/255 if key in SUPPORT else np.ones(SIZE,dtype=np.float32)
    delta = np.linalg.norm(clean-field,axis=2)
    # Derivative gate rejects smooth warm bloom left on the candle side of the traces.
    if key in ('S','L5'):
        allow = allow.copy()
        if key=='S':
            suspect = (X<451)&(Y<332)&(Y<(.0+(431-X)*1.17+187))
        else:
            suspect = (X<320)&(Y<239)&(Y<(-.28*(X-216)+141))
        allow[suspect] *= smooth(38,88,delta[suspect])
    # Enclosed dark tones stay opaque. Remove isolated high-delta wisps by
    # growing the main silhouette from a known opaque interior, including bubbles.
    lo, hi = (17,52) if key=='S' else (16,53) if key in ('L1','L2','L3') else (14,45)
    # The sign, arms and brow form one closed loop around real background.
    # Seed that hole explicitly without deleting dark areas of the character.
    enclosed = ((531,389),(351,420),(646,456),(474,417)) if key=='T' else ()
    outside = flood((delta < hi) | (allow < .45),enclosed)
    a = np.where(outside,smooth(lo,hi,delta),1.) * allow
    cand = np.asarray(lb(a*255).filter(ImageFilter.MaxFilter(19))).copy()
    region = Image.fromarray(np.uint8(cand>98)*255).copy()
    seed = {'L1':(505,623),'L2':(510,675),'L3':(455,500),'L4':(480,460),'L5':(472,500),'S':(522,489),'T':(503,627)}[key]
    assert region.getpixel(seed)==255, key
    ImageDraw.floodfill(region,seed,128)
    keep = np.asarray(region)==128
    if key == 'L3':  # high fizz can be separated from the glass lip
        keep |= ((X>409)&(X<681)&(Y<141)) & (delta>45)
    # One pixel contraction stops floor spill without carving a hard rim.
    a = np.asarray(lb(a*keep*255).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.72)),dtype=np.float32)/255
    a[a<.018]=0
    # Unmix the navy from transition pixels before the color pass. A modest
    # denominator floor keeps remote low-alpha noise from saturating violently.
    unmixed = np.clip((clean-field*(1-a[...,None]))/np.maximum(a[...,None],.23),0,255)
    base = Image.fromarray(np.uint8(unmixed+.5))
    base = ImageEnhance.Color(base).enhance(1.10)
    # Fixed contrast center: don't let transparent pixels affect the grade.
    c = np.asarray(base,dtype=np.float32)
    c = (c-104)*1.06+104
    rr,gg,bb = np.moveaxis(c,-1,0)
    if key=='L1':
        p = smooth(10,105,rr-np.maximum(gg,bb)); rr += 13*p; gg -= 6*p
    elif key=='L2':
        p = smooth(10,105,bb-rr); bb += 11*p; rr -= 5*p
    elif key=='L3':
        p = smooth(8,100,gg-np.maximum(rr,bb)); gg += 12*p; rr -= 7*p
    elif key=='L4':
        p = smooth(112,231,(rr+gg)/2)*(1-smooth(28,105,rr-gg)); gg += 5*p; bb += 8*p
    elif key=='L5':
        p = smooth(16,119,np.minimum(gg,bb)-rr); gg += 11*p; bb += 8*p
    elif key=='S':
        p = smooth(8,100,bb-gg)*smooth(55,176,bb); rr += 14*p; bb += 21*p
    grade = Image.fromarray(np.uint8(np.clip(c,0,255)+.5)).filter(ImageFilter.UnsharpMask(1.6,60,2))
    grade.putalpha(lb(a*255))
    return trim(grade), navy


def texture_glow(key, art):
    c = np.asarray(art,dtype=np.float32)
    r,g,b,a = np.moveaxis(c,-1,0)
    if key == 'L1':
        hot = smooth(65,184,r-g)*smooth(135,246,r)*smooth(508,675,Y)
    elif key == 'L2':
        hot = smooth(29,112,b-r)*smooth(135,241,np.maximum(g,b))*smooth(398,601,Y)
    elif key == 'L3':
        hot = smooth(16,110,g-np.maximum(r,b))*smooth(121,240,g)
    elif key == 'L4':
        hot = smooth(18,75,r-b)*smooth(143,247,g)*np.exp(-(((X-447)/180)**2+((Y-571)/225)**2))
    elif key == 'L5':
        hot = smooth(20,113,np.minimum(g,b)-r)*smooth(105,229,(g+b)/2)
    elif key == 'S':
        hot = smooth(6,94,b-g)*smooth(100,223,b)*np.exp(-(((X-784)/300)**2+((Y-240)/252)**2))
    else:
        hot = smooth(18,110,g-b)*smooth(120,240,g)*np.exp(-(((X-515)/244)**2+((Y-570)/190)**2))
    hot *= a/255
    core = lb(hot*(153 if key=='S' else 99))
    halo = core.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(13 if key=='S' else 8))
    g = (np.asarray(core,dtype=np.float32)*.45 + np.asarray(halo,dtype=np.float32)*.93)
    glow = Image.new('RGBA',SIZE,(*PICKS[key][3],0))
    glow.putalpha(lb(g))
    return trim(glow)


def scatter_aura():
    # Tilt the light ellipse with the book. Keep the radiance within the cell,
    # not on the gold dividers; the bright arc is interrupted by the book itself.
    x, y = (X-508)/465, (Y-509)/435
    u, v = .96*x+.28*y, -.28*x+.96*y
    r = np.hypot(u,v)
    falloff = 1-smooth(.90,1.03,r)
    band = np.exp(-((r-.73)/.128)**2)
    strand = np.exp(-((r-.81)/.024)**2)
    sweep = .56+.44*np.clip((-u-v+.68)/1.4,0,1)
    light = np.clip((band*.62+strand*.25)*sweep,0,1)
    violet = np.array((143,74,223),dtype=np.float32)+light[...,None]*np.array((105,145,32))
    strength = falloff*(.94-.13*r+.12*band)
    return trim(Image.fromarray(np.dstack((np.uint8(violet+.5),np.uint8(strength*255+.5)))))


def scatter_rim(book):
    # Paint light into the existing silhouette, rather than replacing any of
    # the teeth, leather or clasp. Soft purple key with a cool reflected edge.
    a = book.getchannel('A')
    edge = np.maximum(0, np.asarray(a,dtype=np.float32)-np.asarray(a.filter(ImageFilter.MinFilter(13)).filter(ImageFilter.GaussianBlur(8)),dtype=np.float32))/255
    rgb = np.asarray(book,dtype=np.float32).copy()
    cool = smooth(340,890,X)*smooth(250,770,Y)
    light = np.array((206,119,255)) + cool[...,None]*np.array((-98,110,-9))
    broad = np.exp(-(((X-671)/460)**2+((Y-337)/375)**2))
    weight = ((.46+.31*broad)*edge)[...,None]
    rgb[...,:3] = rgb[...,:3]*(1-weight)+light*weight + broad[...,None]*np.array((35,17,52))
    return trim(Image.fromarray(np.uint8(np.clip(rgb,0,255)+.5)))


class Symbol:
    def __init__(self,key):
        self.key = key
        name,take,length,self.color = PICKS[key]
        self.stem = f'{key}_{name}'
        self.raw_path = RAW / f'{key}_{take}.png'
        with Image.open(self.raw_path) as raw:
            assert raw.size==SIZE and raw.mode=='RGB',self.raw_path
            self.raw, self.navy = cut(key,raw)
        self.raw_glow = texture_glow(key,self.raw)
        source = self.orient(self.raw)
        box = source.getchannel('A').point(lambda a: 255 if a>=15 else 0).getbbox()
        self.box = tuple(max(0,x-7) if k<2 else min(source.size[k-2],x+7) for k,x in enumerate(box))
        l,t,r,b = self.box
        self.factor = length/max(box[2]-box[0],box[3]-box[1])
        # Resting baseline is an animated pivot, not a shared symbol baseline.
        self.canvas_box = (round((r-l)*self.factor),round((b-t)*self.factor))
        self.offset = tuple((N-v)//2 for v in self.canvas_box)
        self.master = self.register(self.raw)
        self.glow = self.register(self.raw_glow)
        self.opaque_box = self.master.getchannel('A').point(lambda a: 255 if a>=128 else 0).getbbox()
        self.spark_rng = np.random.default_rng(229 + list(PICKS).index(key))
        self.sparkles = [(self.spark_rng.uniform(0,math.tau),self.spark_rng.uniform(0,1),self.spark_rng.uniform(.63,1.0),self.spark_rng.uniform(.5,1.3)) for _ in range(44 if key=='S' else 23)]
        self.cover = self.body = None
        if key=='S':
            self.cutout = self.master
            self.raw = scatter_rim(self.raw)
            self.book = self.register(self.raw)
            self.flame = self.glow
            self.aura = scatter_aura()
            self.master = Image.alpha_composite(self.aura,self.book)
            halo = np.asarray(self.aura.getchannel('A'),dtype=np.float32)
            alpha = np.asarray(self.glow.getchannel('A'),dtype=np.float32)
            self.glow = self.glow.copy()
            self.glow.putalpha(lb(alpha+halo*.27))
            self.glow = trim(self.glow)
            front = mask([(0,0),(1023,0),(1023,264),(938,282),*SEAM[::-1],(54,553),(0,549)],.7)
            self.cover = apply_mask(self.raw,front)
            self.cover_glow = apply_mask(self.raw_glow,front)
            self.body = apply_mask(self.raw,front.point(lambda v:255-v))
        if key=='L5':
            line = Image.new('L',SIZE)
            d = ImageDraw.Draw(line)
            for ps,w in CRACKS:
                d.line(ps,fill=158,width=w,joint='curve')
            blurred = line.filter(ImageFilter.GaussianBlur(7))
            a = (np.asarray(line,dtype=np.float32)*.58+np.asarray(blurred,dtype=np.float32)*.90)*np.asarray(self.raw.getchannel('A'),dtype=np.float32)/255
            cracked = Image.new('RGBA',SIZE,(*self.color,0))
            cracked.putalpha(lb(a))
            self.cracks = self.register(cracked)

    def orient(self,img):
        # Flatten the parchment diagonal so it reads as a horizontal silhouette.
        return img.rotate(29,BC,expand=True) if self.key=='L4' else img

    def register(self,img):
        out = rgba()
        out.paste(resize(self.orient(img).crop(self.box),self.canvas_box),self.offset)
        return out
    def register_motion(self,img):
        # The resting trim box is not a clip mask for hinged or lifted art.
        l,t,_,_=self.box
        ox,oy=self.offset
        inv=1/self.factor
        return img.transform(SIZE,Image.Transform.AFFINE,(inv,0,l-ox*inv,0,inv,t-oy*inv),BC)


def apply_mask(im,m):
    out=im.copy()
    out.putalpha(lb(np.asarray(im.getchannel('A'),dtype=np.float32)*np.asarray(m,dtype=np.float32)/255))
    return out


def graded_alpha(im,opacity):
    out=im.copy()
    out.putalpha(out.getchannel('A').point(lambda a:min(255,round(a*opacity))))
    return out


def affine(im,sx,sy,dy=0,pivot=(512,512),dx=0):
    x,y=pivot
    if sx==sy==1 and dx==dy==0:
        return im
    return im.transform(SIZE,Image.Transform.AFFINE,(1/sx,0,x-(x+dx)/sx,0,1/sy,y-(y+dy)/sy),BC)


def add_to_sprite(base, glow, level):
    # Straight-alpha additive contribution inside the silhouette. Keep the
    # runtime frame's own alpha, not the additive map's alpha.
    if level<=.001:
        return base
    p = np.asarray(base,dtype=np.float32).copy()
    q = np.asarray(glow,dtype=np.float32)
    p[...,:3] += q[...,:3]*(q[...,3:]/255*level)*(p[...,3:]>0)
    return Image.fromarray(np.uint8(np.clip(p,0,255)+.5))


def glint(sym, i):
    color = (255,236,205) if sym.key in ('L1','L4') else (218,252,255)
    f = ease_out(np.clip((i-6)/19,0,1))
    center = 112 + 820*f
    z = X + (Y - 512)*.26 - center
    a = (22*np.exp(-(z/13)**2)+38*np.exp(-(z/38)**2))*gate(i,6,10,20,26)
    a *= np.asarray(sym.master.getchannel('A'),dtype=np.float32)/255
    layer = Image.new('RGBA',SIZE,(*color,0))
    layer.putalpha(lb(a))
    return layer


def sparkle(backdrop,sym,i,launch,scatter=False):
    d = ImageDraw.Draw(backdrop)
    if scatter:
        t = np.clip((i-launch)/14,0,1)
        if 0<t<1:
            rx = 77+368*ease_out(t); ry = rx*.69; cy=545
            outline = (rx,ry)
            ring = rgba(); rd=ImageDraw.Draw(ring)
            for width,color,mult in [(29,(147,46,248),.17),(12,(200,103,255),.40),(4,(244,197,255),.82)]:
                rd.ellipse((512-rx,cy-ry,512+rx,cy+ry),outline=(*color,round(235*(1-t)**1.3*mult)),width=width)
            backdrop.alpha_composite(ring)
    for j,(theta,seed,vel,mag) in enumerate(sym.sparkles):
        u = (i-launch-4*seed)/(14+12*vel)
        if not 0<u<1:
            continue
        r = 212 + (175+73*vel)*u
        x = 512 + math.cos(theta)*r
        y = 512 + math.sin(theta)*r*.96 - 36*u
        size = (5+10*(j%5==0))*mag*(.72+.28*math.sin(u*math.pi))*(1-.5*u)
        a = round(255*min(1,u*9)*(1-u)**1.35*(.93 if scatter else .73))
        if j%3==0:
            d.polygon([(x,y-size*1.55),(x+size*.29,y-size*.24),(x+size,y),(x+size*.29,y+size*.24),(x,y+size*1.55),(x-size*.29,y+size*.24),(x-size,y),(x-size*.29,y-size*.24)],fill=(*sym.color,a))
            d.ellipse((x-1.7,y-1.7,x+1.7,y+1.7),fill=(255,236,243,a))
        else:
            d.ellipse((x-size*.46,y-size*.46,x+size*.46,y+size*.46),fill=(*sym.color,a))


def toad_warp(im,lift):
    if lift <= .001:
        return im
    # Sign and fingers translate rigidly. The remap fades only into the sides
    # down to the elbows, while the eye/face region remains stationary.
    xs = np.arange(N,dtype=np.float32)[None,:]
    ys = np.arange(N,dtype=np.float32)[:,None]
    sides = np.maximum(1-smooth(310,346,xs),smooth(650,694,xs))
    def inverse(rigid_end,stationary):
        # Monotone inverse warp: the interval after the moving block stretches
        # to meet stationary pixels, so it cannot fold and duplicate the eyes.
        cut=rigid_end-lift
        scale=(stationary-rigid_end)/(stationary-cut)
        return np.where(ys<=cut,ys+lift,np.where(ys>=stationary,ys,rigid_end+(ys-cut)*scale))
    grid = np.clip(inverse(386,395)*(1-sides)+inverse(407,577)*sides,0,1023)
    row = np.uint16(grid)
    frac = (grid-row)[...,None]
    p = np.asarray(im.convert('RGBa'),dtype=np.float32)
    z = p[row, np.arange(N)]*(1-frac)+p[np.minimum(row+1,1023),np.arange(N)]*frac
    return trim(Image.fromarray(np.uint8(z+.5),mode='RGBa').convert('RGBA'))


def book_pose(sym,angle):
    if abs(angle)<.001:
        return sym.book, sym.flame
    upper = sym.cover.rotate(angle,BC,center=HINGE)
    flame = sym.cover_glow.rotate(angle,BC,center=HINGE)
    moving = rgba()
    a = math.radians(-angle); cs,sn=math.cos(a),math.sin(a)
    def turned(p):
        x,y=p[0]-HINGE[0],p[1]-HINGE[1]
        return (HINGE[0]+x*cs-y*sn,HINGE[1]+x*sn+y*cs)
    new = [turned(p) for p in SEAM]
    d=ImageDraw.Draw(moving)
    def along(u):
        return [(x+u*(xx-x),y+u*(yy-y)) for (x,y),(xx,yy) in zip(SEAM,new)]
    # Painted-looking banding rather than a flat fill for the temporary interior.
    for n in range(23):
        u=n/23
        sat=.24*math.exp(-((u-.15)/.17)**2)+.86*math.exp(-((u-.86)/.20)**2)
        col=tuple(round(c+v*sat) for c,v in zip((21,9,29),(94,39,60)))
        d.polygon([*along(u),*along((n+1)/23)[::-1]],fill=(*col,255))
    d.line(SEAM,fill=(103,62,95,255),width=5,joint='curve')
    d.line(new,fill=(67,33,80,255),width=5,joint='curve')
    for k in (1,2,3,4,5,6):
        x,y=SEAM[k]; xx,yy=SEAM[k+1]; x=x*.57+xx*.43; y=y*.57+yy*.43
        h=min(21,max(2,-angle*(2.52-k*.19)))
        d.polygon([(x-9,y+2),(x+8,y+4),(x+5,y-h*.53),(x+1,y-h),(x-4,y-h*.53)],fill=(150,105,99,255))
        d.line([(x+1,y-h),(x-3,y-h*.52),(x-5,y+1)],fill=(206,155,144,255),width=2)
    moving.alpha_composite(sym.body)
    moving.alpha_composite(upper)
    return sym.register_motion(moving),sym.register_motion(flame)


def flame_fx(sym,i,strength):
    layer=rgba()
    if strength<=.001:
        return layer
    # Continuous curved tongues at the original flame corner, not emission over the book face.
    for j,(x,y,ht,w) in enumerate([(737,315,165,40),(780,322,206,49),(818,326,136,35)]):
        path=[]
        for k in range(25):
            u=k/24
            sway=math.sin(u*5.8+i*.24+j*.9)*34*u+u*21
            path.append((x+sway,y-ht*u*(.49+.51*strength)))
        for scale,col,a in [(1.52,(118,38,226),70),(1,(175,61,255),131),(.56,(241,123,255),186),(.23,(255,211,255),211)]:
            d=ImageDraw.Draw(layer)
            for k,(p,q) in enumerate(zip(path,path[1:])):
                width=max(1,round(w*scale*(1-k/25)**1.32))
                d.line([p,q],fill=(*col,round(a*strength*(1-k/29)**.45)),width=width)
    blur=layer.filter(ImageFilter.GaussianBlur(9))
    blur.alpha_composite(layer.filter(ImageFilter.GaussianBlur(2.4)))
    return blur


def win_frame(sym,i):
    bg=rgba()
    if sym.key=='S':
        # Frames 16,17,18 are the same rendered pose at impact.
        j=16 if 16<=i<=18 else i
        angle=keyed(j,[(0,0,ease_out),(4,0,ease_out),(11,-10,back),(13,-10,ease_out),(16,0,ease_in)])
        zoom=keyed(j,[(0,1,ease_out),(4,.96,ease_out),(11,1.03,back),(15,1.04,ease_out),(16,1.073,ease_out),(22,1.032,ease_out),(38,1,ease_out)])
        book,glow=book_pose(sym,angle)
        heat=gate(j,5,12,16,35)
        flame=flame_fx(sym,j,heat)
        bg.alpha_composite(graded_alpha(sym.aura,1+heat*.07))
        bg.alpha_composite(flame)
        sparkle(bg,sym,j,15.25,True)
        bg.alpha_composite(affine(add_to_sprite(book,glow,.26+heat*2.35),zoom,zoom))
        return bg
    if sym.key=='T':
        lift=keyed(i,[(0,0,ease_out),(4,0,ease_out),(11,43,back),(17,38,ease_out),(31,0,ease_out)])
        hop=keyed(i,[(0,0,ease_out),(4,3,ease_out),(11,-42,ease_out),(15,-39,ease_out),(22,0,ease_in),(24,13,ease_out),(34,0,ease_out)])
        sy=keyed(i,[(0,1,ease_out),(4,.925,ease_out),(10,1.038,back),(16,1.001,ease_out),(22,1.009,ease_out),(24,.955,ease_out),(34,1,ease_out)])
        pose=sym.register_motion(toad_warp(sym.raw,lift)) if lift>.01 else sym.master
        light=sym.register_motion(toad_warp(sym.raw_glow,lift)) if lift>.01 else sym.glow
        sparkle(bg,sym,i,9)
        bg.alpha_composite(affine(add_to_sprite(pose,light,gate(i,5,12,15,29)*.73),1/sy,sy,hop))
        return bg
    sy=keyed(i,[(0,1,ease_out),(4,.92,ease_out),(12,1.15,back),(21,1.015,ease_out),(27,.991,ease_out),(37,1,ease_out)])
    sx=keyed(i,[(0,1,ease_out),(4,1.055,ease_out),(12,1.15,back),(21,1.013,ease_out),(27,.991,ease_out),(37,1,ease_out)])
    dy=keyed(i,[(0,0,ease_out),(4,15,ease_out),(12,-17,back),(22,0,ease_out),(39,0,ease_out)])
    burst=gate(i,4,12,15,34)
    lit=add_to_sprite(sym.master,sym.glow,burst*(1.75 if sym.key=='L5' else 1.30))
    if sym.key=='L5':
        lit=add_to_sprite(lit,sym.cracks,gate(i,8,13,16,31)*1.13)
    else:
        lit=add_to_sprite(lit,glint(sym,i),1)
    sparkle(bg,sym,i,8)
    bg.alpha_composite(affine(lit,sx,sy,dy))
    return bg


def land_frame(sym,i):
    # 30% impact squash. Reciprocal X for the narrow flask, reciprocal
    # sqrt on X and implied Z for the wide book (constant 3D volume).
    keyset=[(0,1.,ease_out),(2,1.04,ease_in),(3,.70,ease_out),(6,1.045,back),(8,.976,ease_out),(11,1.,ease_out)]
    sy=keyed(i,keyset)
    x0,y0,x1,y1=sym.opaque_box
    dy=keyed(i,[(0,max(10-y0,-125),ease_out),(2,-30,ease_in),(3,0,ease_in),(6,-13,ease_out),(8,0,ease_in),(11,0,ease_out)])
    if sym.key=='S':
        return Image.alpha_composite(sym.aura,affine(sym.book,1/math.sqrt(sy),sy,dy,(512,y1)))
    return affine(sym.master,1/sy,sy,dy,(512,y1))


def binpath(name):
    bundled=Path.home()/'AppData/Local/hermes/tools/ffmpeg-9.0.1-win32-x64/bin'/f'{name}.exe'
    return os.environ.get(name.upper()) or shutil.which(name) or str(bundled)


def run(args):
    return subprocess.run([str(a) for a in args],check=True,stdout=subprocess.PIPE).stdout


def encode(stem,frame_dir,fps,count):
    common=[binpath('ffmpeg'),'-hide_banner','-loglevel','error','-y','-threads','1','-filter_threads','1','-filter_complex_threads','1','-framerate',fps,'-start_number',0,'-i',frame_dir/'%03d.png','-f','lavfi','-i',f'color=c=0x0c141b:s=1024x1024:r={fps}']
    scale='[1:v]format=rgba[matte];[matte][0:v]overlay=format=rgb:shortest=1,scale=512:512:flags=lanczos,setsar=1'
    run(common+['-filter_complex',scale+'[v]','-map','[v]','-frames:v',count,'-an','-c:v','libx264','-threads','1','-preset','medium','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart','-map_metadata','-1',HERE/f'{stem}.mp4'])
    run(common+['-filter_complex',scale+',split[a][b];[a]palettegen=stats_mode=full:reserve_transparent=0[p];[b][p]paletteuse=dither=sierra2_4a[v]','-map','[v]','-frames:v',count,'-loop','0','-an',HERE/f'{stem}.gif'])


def take(frame):
    return Image.alpha_composite(Image.new('RGBA',SIZE,MATTE),frame).resize((186,186),AA)


def font(n):
    try:
        return ImageFont.truetype('segoeui.ttf',n)
    except OSError:
        return ImageFont.load_default()


def sheet(filename,entries,update_row=None):
    width=202*max(len(a) for _,a in entries)+12
    out=Image.new('RGBA',(width,212*len(entries)+8),MATTE)
    d=ImageDraw.Draw(out)
    for row,(label,images) in enumerate(entries):
        for k,(i,p) in enumerate(images):
            x,y=10+k*202,8+row*212
            out.alpha_composite(p,(x,y+20))
            d.text((x+6,y),f'{label}  |  f{i:02}',fill='#d9c7a0',font=font(15))
    if update_row is not None:
        with Image.open(HERE/filename) as prior:
            updated=prior.copy()
        y=update_row*212
        updated.paste(out.crop((0,8,width,214)),(0,y+8))
        out=updated
    out.save(HERE/filename)


def render_clip(sym,kind,focus,metrics):
    fps,count,draw=(WIN_FPS,WIN_COUNT,win_frame) if kind=='win' else (LAND_FPS,LAND_COUNT,land_frame)
    stem=f'{sym.stem}_{kind}'
    folder=HERE/'frames'/stem
    folder.mkdir(parents=True,exist_ok=True)
    thumbs=[]; bounds=[]; means=[]
    for i in range(count):
        p=trim(draw(sym,i))
        p.save(folder/f'{i:03d}.png',compress_level=1)
        a=png_check(folder/f'{i:03d}.png',SIZE,True)
        bounds.append(a.getchannel('A').point(lambda v:255 if v>8 else 0).getbbox())
        assert bounds[-1] and min(*bounds[-1][:2],N-bounds[-1][2],N-bounds[-1][3])>0,(stem,i,bounds[-1])
        # Measure the whole 512 composite, not an effect mask.
        thumbnail=take(a)
        means.append(round(float(np.asarray(thumbnail.convert('L')).mean()),3))
        if i in focus:
            thumbs.append((i,thumbnail))
    assert sorted(folder.glob('*.png'))==[folder/f'{i:03d}.png' for i in range(count)],folder
    if kind=='win' and sym.key=='S':
        assert len({digest(folder/f'{i:03d}.png') for i in (16,17,18)})==1
        assert digest(folder/'015.png')!=digest(folder/'016.png')!=digest(folder/'019.png')
    if kind=='land':
        assert land_frame(sym,11).tobytes()==sym.master.tobytes()
    encode(stem,folder,fps,count)
    metrics[stem]={'png_frames':count,'fps':fps,'union_alpha_gt8':[min(b[0] for b in bounds),min(b[1] for b in bounds),max(b[2] for b in bounds),max(b[3] for b in bounds)],'mean_luma_per_frame':means,'max_mean_luma_step':round(max(abs(b-a) for a,b in zip(means,means[1:])),3),'clips':probe(stem,fps,count)}
    print(f'{stem}: {count} frames / {fps} fps, GIF + MP4 checked',flush=True)
    return thumbs


def probe(stem,fps,count):
    data={}
    for ext in ('mp4','gif'):
        path=HERE/f'{stem}.{ext}'
        doc=json.loads(run([binpath('ffprobe'),'-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=codec_name,pix_fmt,width,height,r_frame_rate,avg_frame_rate,nb_read_frames,duration','-of','json',path]))['streams'][0]
        assert (doc['width'],doc['height'],int(doc['nb_read_frames']))==(512,512,count),(path,doc)
        assert abs(float(doc['duration'])-count/fps)<=.025,(path,doc)
        if ext=='mp4':
            assert Fraction(doc['avg_frame_rate'])==fps and doc['pix_fmt']=='yuv420p',doc
        else:
            with Image.open(path) as gif:
                delays=[]
                for i in range(gif.n_frames):
                    gif.seek(i)
                    delays.append(gif.info['duration'])
                assert len(delays)==count and all(d>0 for d in delays)
                doc['frame_delays_ms']=delays
        data[ext]=doc
    return data


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def png_check(path,size,transparent):
    with Image.open(path) as im:
        im.load()
        assert im.format=='PNG' and im.mode=='RGBA' and im.size==size,(path,im.mode,im.size)
        if transparent:
            a=im.getchannel('A')
            assert all(a.getpixel(p)==0 for p in [(0,0),(size[0]-1,0),(0,size[1]-1),(size[0]-1,size[1]-1)]),path
            assert a.getextrema()[1]>0,path
        else:
            assert im.getchannel('A').getextrema()==(255,255),path
        return im.copy()


def measure_edge(im,navy):
    p=np.asarray(im,dtype=np.float32)
    edge=(p[...,3]>=32)&(p[...,3]<=224)
    ds=np.linalg.norm(p[...,:3][edge]-navy,axis=1)
    assert ds.size > 10
    return {'sample_pixels':int(ds.size),'mean_rgb_distance_to_navy':round(float(ds.mean()),2),'p05_rgb_distance_to_navy':round(float(np.percentile(ds,5)),2),'fraction_within_20_rgb_units':round(float(np.mean(ds<=20)),4)}


def scatter_psd_passes(sym):
    # Pillow rounds source-over alpha; psd-tools quantizes fractional coverage by
    # truncation. Choose the nearest editable layer alpha codes that reproduce
    # the approved composite in an 8-bit PSD, only in the overlap.
    from psd_tools.composite.utils import union

    back = np.asarray(sym.aura).copy()
    front = np.asarray(sym.cutout).copy()
    rim = np.asarray(sym.book).copy()
    ref = np.asarray(sym.master)
    b,f = back[...,3],front[...,3]
    values = np.arange(256,dtype=np.float32)/255
    cover = 255*union(values[:,None],values[None,:])
    trunc = np.where(cover >= 255*(1-np.finfo(np.float32).eps),255,cover).astype(np.uint8)
    changed = trunc[b,f] != ref[...,3]
    pairs = np.unique(np.stack((b[changed],f[changed],ref[...,3][changed]),axis=1),axis=0)
    lut_b,lut_f = [a.astype(np.uint8) for a in np.indices((256,256))]
    for target in np.unique(pairs[:,2]):
        c = pairs[pairs[:,2] == target,:2].astype(np.int32)
        # Never introduce a new silhouette pixel in either layer.
        a = np.argwhere((trunc==target)&(lut_b>0)&(lut_f>0))
        best = a[np.argmin(np.sum((c[:,None,:]-a[None,:,:])**2,axis=2),axis=1)]
        lut_b[c[:,0],c[:,1]],lut_f[c[:,0],c[:,1]] = best.T
    bb,ff = lut_b[b[changed],f[changed]],lut_f[b[changed],f[changed]]
    b[changed],f[changed] = bb,ff

    # Rebalance the stronger contributor to restore the approved overlap
    # color. If a channel hits its gamut limit, solve the residual in the other.
    fw = ff.astype(np.float64)/255
    bw = bb.astype(np.float64)/255*(1-fw)
    goal = ref[changed,:3]*(fw+bw)[:,None]
    for stronger in (True,False):
        for dest,w,other,ow in ((rim,fw,back,bw),(back,bw,rim,fw)):
            rgb,other_rgb = dest[changed,:3],other[changed,:3]
            dominant = w >= ow if dest is rim else w > ow
            wanted = goal - other_rgb*ow[:,None]
            use = np.broadcast_to(dominant[:,None],rgb.shape) if stronger else (
                ((~dominant)&(w>0))[:,None] & (np.abs(wanted-rgb*w[:,None]) > .5001*w[:,None]+.5001*ow[:,None]))
            corrected = np.rint(wanted/np.maximum(w[:,None],1e-12)).clip(0,255)
            rgb[use] = corrected[use]
            dest[changed,:3] = rgb
    rim[...,3] = np.where(f>0,255,0)
    return tuple(Image.fromarray(p) for p in (back,front,rim))


def write_psd(sym):
    from psd_tools import PSDImage
    from psd_tools.api.layers import PixelLayer
    from psd_tools.api.numpy_io import encode_image_data
    from psd_tools.constants import BlendMode, Compression

    doc = PSDImage.new('RGBA', SIZE, compression=Compression.ZIP)

    def put(name, image, *, visible=True, blend=BlendMode.NORMAL, clipping=False):
        box = image.getchannel('A').getbbox()
        assert box, name
        layer = PixelLayer.frompil(image.crop(box), doc, name=name, left=box[0], top=box[1],
                                   compression=Compression.ZIP)
        layer.blend_mode = blend
        layer.visible = visible
        layer.clipping = clipping

    if sym.key == 'S':
        back,front,rim = scatter_psd_passes(sym)
        put('Radiant backplate', back)
        put('Object cutout', front)
        # Use the registered relight as a clipped pass: the existing rim is
        # painted into source RGB before resampling, not over transparent air.
        put('Rim and reflected light', rim, clipping=True)
    else:
        put('Object cutout', sym.master)
    if sym.key == 'L5':
        put('Inner light (win only)', sym.cracks, visible=False, blend=BlendMode.LINEAR_DODGE)
    put('Glow (linear dodge)', sym.glow, visible=False, blend=BlendMode.LINEAR_DODGE)

    path = HERE / f'{sym.stem}.psd'
    # A negative count marks the merged image's fourth channel as transparency.
    info = doc._record.layer_and_mask_information.layer_info
    info.layer_count = -abs(info.layer_count)
    # Write the approved alpha to the compatibility preview too. PSD stores
    # that preview white-matted, so test its displayed color separately from
    # the straight RGB of the recomposed layers.
    channels = np.asarray(sym.master,dtype=np.float32)/255
    record = doc._record
    record.image_data.set_data(encode_image_data(doc,channels[...,:3],channels[...,3:]),record.header)
    doc._updated = False  # do not regenerate the already-encoded compatibility preview
    doc.save(path)
    checked = PSDImage.open(path)
    ref = np.asarray(sym.master, dtype=np.int16)
    pixels = np.asarray(checked.composite(force=True).convert('RGBA'), dtype=np.int16).copy()
    # The compositor leaves its backdrop RGB in fully transparent pixels.
    pixels[pixels[...,3] == 0,:3] = 0
    diff = np.abs(pixels - ref)
    rgb, alpha = int(diff[..., :3].max()), int(diff[..., 3].max())
    preview = np.asarray(checked.topil().convert('RGBA'),dtype=np.int16)
    assert np.array_equal(preview[...,3],ref[...,3]),path
    assert np.max(np.abs(preview[...,:3]-ref[...,:3])*ref[...,3:]/255) <= 1,(path,'matte')
    assert checked.size == SIZE and checked[-1].blend_mode == BlendMode.LINEAR_DODGE
    assert not checked[-1].visible and rgb <= 1 and alpha == 0, (path, rgb, alpha)
    print(f'{path.name}: RGB max error {rgb}/255, alpha max error {alpha}', flush=True)


def write_exports(sym):
    write_psd(sym)
    sizes={1024:sym.master,256:resize(sym.master,(256,256)),128:resize(sym.master,(128,128))}
    stats={}
    for n,im in sizes.items():
        target=HERE/(f'{sym.stem}.png' if n==1024 else f'{sym.stem}_{n}.png')
        im.save(target)
        re=png_check(target,(n,n),True)
        ref=sym.master if n==1024 else resize(sym.master,(n,n))
        assert re.tobytes()==ref.tobytes(),target
        stats[str(n)]={'edge':measure_edge(re,sym.navy),'alpha_bbox':re.getchannel('A').getbbox(),'opaque_px':int(np.count_nonzero(np.asarray(re.getchannel('A'))>=128))}
    glow=resize(sym.glow,(256,256))
    glow_path=HERE/f'{sym.key}_glow_add_256.png'
    # Reapply the known solid light color after sizing the alpha to keep true
    # straight-alpha RGB even in the lowest nonzero mip texels.
    g=Image.new('RGBA',(256,256),(*sym.color,0)); g.putalpha(glow.getchannel('A')); g=trim(g)
    g.save(glow_path)
    got=png_check(glow_path,(256,256),True)
    gp=np.asarray(got); assert np.all(gp[gp[...,3]>0,:3]==sym.color)
    guards={'L1':(742,840,865,942),'L2':(752,851,873,965),'L5':(209,0,275,79),'S':(373,93,415,145),'T':(521,387,544,394)}
    guard_data={}
    if sym.key in guards:
        p=guards[sym.key]; maximum=sym.raw.getchannel('A').crop(p).getextrema()[1]
        assert maximum==0,(sym.key,p,maximum)
        guard_data={'source_exclusion_xyxy':p,'max_alpha':maximum}
    return sizes[128],{'raw':sym.raw_path.name,'sha256_raw':digest(sym.raw_path),'navy_key_rgb':[round(float(v),2) for v in sym.navy], 'background_guard':guard_data,'raw_fit_box':sym.box,'long_dim_alpha_ge128':max(sym.opaque_box[2]-sym.opaque_box[0],sym.opaque_box[3]-sym.opaque_box[1]),'exports':stats,'glow_add_256':{'bbox':got.getchannel('A').getbbox(),'max_alpha':got.getchannel('A').getextrema()[1],'straight_rgb':sym.color}}


def cell_plate(base,x,y,alternate):
    # Reconstruct the obscured part of the original CSS cell matte: static
    # lower-right diagonal gradient and a green radial highlight. Preserve
    # the real cell rims and gold intersections from base_A pixel for pixel.
    yy,xx=np.ogrid[:128,:128]
    across=np.clip((.819*(xx+.5)+.574*(yy+.5))/(127*(.819+.574)),0,1)
    if alternate:
        left,right,light,cy,hi=(34,39,34),(20,24,22),(54,57,46),.30,1.
    else:
        left,right,light,cy,hi=(34,43,35),(20,29,24),(53,66,52),.32,.56
    rr=np.sqrt(((xx+.5-64)/90)**2+((yy+.5-128*cy)/(math.sqrt(2)*128*(1-cy)))**2)
    s=np.maximum(0,1-rr/.83)*hi
    p=np.array(left)+(np.array(right)-left)*across[...,None]
    p=p*(1-s[...,None])+np.array(light)*s[...,None]
    p=np.uint8(np.clip(p,0,255)+.5)
    cell=base.crop((x,y,x+128,y+128))
    cell.paste(Image.fromarray(p).convert('RGBA').crop((4,4,124,124)),(4,4))
    return cell


def board(small, scatter_glow):
    for k,v in HIGH.items():
        p=(CIT if k=='H1' else CIT/'premiums')/f'{v}_128.png'
        with Image.open(p) as im:
            assert im.size==(128,128) and im.mode=='RGBA',p
            small[k]=im.copy()
    layout=[row.split() for row in BOARD]; flat=sum(layout,[])
    assert len(layout)==5 and all(len(r)==6 and len(set(r))==6 for r in layout) and set(flat)==set(small) and flat.count('S')==2 and flat.count('T')==1
    assert all(not (flat[i]==flat[j]) for i in range(30) for j in (i+1,i+5,i+6,i+7) if j<30 and abs(i%6-j%6)<=1)
    with Image.open(CIT/'base_A.png') as im:
        assert im.size==(1920,1080)
        base=im.convert('RGBA')
    out=base.copy()
    for i,key in enumerate(flat):
        x,y=576+i%6*128,258+i//6*128
        tile=cell_plate(base,x,y,(i%6+i//6)%2==1)
        art=small[key]
        shadow=Image.new('RGBA',(128,128),(3,6,4,0))
        shadow.putalpha(art.getchannel('A').filter(ImageFilter.GaussianBlur(4)).point(lambda a:round(a*.69)))
        tile.alpha_composite(shadow,(0,4))
        tile.alpha_composite(art)
        if key=='S':
            # Only the scatter gets an active bloom in the resting board proof.
            q=np.asarray(scatter_glow,dtype=np.float32)
            a=np.asarray(tile,dtype=np.float32).copy()
            haze=np.asarray(scatter_glow.getchannel('A').filter(ImageFilter.GaussianBlur(4)),dtype=np.float32)
            a[...,:3]+=q[...,:3]*q[...,3:]/255*.25 + haze[...,None]*np.array((.30,.09,.41))
            tile=Image.fromarray(np.uint8(np.clip(a,0,255)+.5))
        out.paste(tile,(x,y))
    rect=(576,258,1344,898)
    assert np.array_equal(np.asarray(out)[:258],np.asarray(base)[:258])
    assert np.array_equal(np.asarray(out)[898:],np.asarray(base)[898:])
    assert np.array_equal(np.asarray(out)[:,:576],np.asarray(base)[:,:576])
    assert np.array_equal(np.asarray(out)[:,1344:],np.asarray(base)[:,1344:])
    out.save(HERE/'board_mockup_6x5.png')
    out.crop(rect).save(HERE/'board_mockup_grid.png')
    assert png_check(HERE/'board_mockup_grid.png',(768,640),False).tobytes()==png_check(HERE/'board_mockup_6x5.png',(1920,1080),False).crop(rect).tobytes()
    # 1:1 composition, never scale our decoded tiles or the existing premium exports.
    lineup=Image.new('RGBA',(6*144+8,2*153+9),MATTE)
    d=ImageDraw.Draw(lineup)
    order=[*HIGH,*PICKS]
    for i,k in enumerate(order):
        x,y=10+i%6*144,6+i//6*153
        d.text((x+4,y),k,fill='#ecd5a5',font=font(15))
        lineup.alpha_composite(small[k],(x,y+20))
    lineup.save(HERE/'symbols_lineup_128.png')
    png_check(HERE/'symbols_lineup_128.png',lineup.size,False)
    return {'size':[1920,1080],'grid_rect_xywh':[576,258,768,640],'layout':layout,'counts':{k:flat.count(k) for k in order},'outside_grid_unchanged':True,'native_tile_size':128}


def salience(small):
    def values(im):
        p=np.asarray(im.convert('RGB'),dtype=np.float32)
        top=p.max(axis=2); chroma=top-p.min(axis=2)
        return np.array([(p @ [.2126,.7152,.0722]).mean(), (chroma/np.maximum(1,top)).mean(),chroma.mean()])
    matte=Image.new('RGBA',(128,128),MATTE); baseline=values(matte)
    out={}
    for k,im in small.items():
        val=values(Image.alpha_composite(matte,im)); delta=val-baseline
        out[k]=dict(zip(('mean_luma','mean_hsv_saturation','mean_chroma','delta_luma','delta_hsv_saturation','delta_chroma'),[round(float(v),4) for v in (*val,*delta)]))
    for field in ('delta_luma','delta_chroma'):
        assert all(out['S'][field]>v[field] for k,v in out.items() if k!='S'),(field,out)
    return out


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--stills-only',action='store_true',help='Review cutouts and board quickly; do not touch clips or write final metrics')
    ap.add_argument('--scatter-only',action='store_true',help='Rebuild S and shared board/S QA only')
    arg=ap.parse_args()
    small={}; qa={'symbols':{},'animations':{}}; syms={}; views={}
    if arg.scatter_only:
        qa=json.loads((HERE/'QA_metrics.json').read_text(encoding='utf-8'))
    for k,(name,*_) in PICKS.items():
        if arg.scatter_only and k!='S':
            small[k]=png_check(HERE/f'{k}_{name}_128.png',(128,128),True)
            continue
        s=Symbol(k); syms[k]=s
        small[k],qa['symbols'][k]=write_exports(s)
        print(f'{k}: alpha>=128 long side {qa["symbols"][k]["long_dim_alpha_ge128"]}; edge delta {qa["symbols"][k]["exports"]["128"]["edge"]["mean_rgb_distance_to_navy"]}',flush=True)
    qa['board']=board(small,resize(syms['S'].glow,(128,128)))
    qa['salience_128_matte']=salience(small)
    print('Salience vs nearest peers:',qa['salience_128_matte']['S'],flush=True)
    if arg.stills_only:
        return
    b=[(0,4,9,12,19,31),(0,4,10,13,19,32),(0,4,9,12,19,30),(0,4,9,12,19,30),(0,4,9,13,19,31),(0,6,11,15,16,22),(0,4,10,15,24,36)]
    specs=[(key,'win',focus) for key,focus in zip(PICKS,b) if key in syms] + [(key,'land',(0,2,3,5,7,11)) for key in ('L1','S') if key in syms]
    def render(spec):
        key,kind,focus=spec
        measured={}
        images=render_clip(syms[key],kind,focus,measured)
        return (key,kind),images,measured
    # Work in separate output directories, then merge QA in manifest order.
    with ThreadPoolExecutor(max_workers=3) as pool:
        for key_kind,images,measured in pool.map(render,specs):
            views[key_kind]=images
            qa['animations'].update(measured)
    if arg.scatter_only:
        sheet('QA_win_specials.png',[('S',views['S','win'])],update_row=0)
        sheet('QA_land.png',[('S',views['S','land'])],update_row=1)
    else:
        sheet('QA_win_lows.png',[(k,views[k,'win']) for k in list(PICKS)[:5]])
        sheet('QA_win_specials.png',[(k,views[k,'win']) for k in ('S','T')])
        sheet('QA_land.png',[(k,views[k,'land']) for k in ('L1','S')])
    for f in ('QA_win_lows.png','QA_win_specials.png','QA_land.png'):
        rows={'QA_win_lows.png':5,'QA_win_specials.png':2,'QA_land.png':2}
        png_check(HERE/f,(1224,212*rows[f]+8),False)
    print(f'QA: {len(specs)} frame sequences and {len(specs)*2} clips rebuilt; board and reviews checked',flush=True)
    qa['verified_png_counts']={'frame_pngs':sum(a['png_frames'] for a in qa['animations'].values()),'asset_pngs':len(PICKS)*4,'board_and_lineup_pngs':3,'review_pngs':3}
    qa['raw_inputs_unchanged']=all(digest(RAW/f'{k}_{pick[1]}.png')==qa['symbols'][k]['sha256_raw'] for k,pick in PICKS.items())
    assert qa['raw_inputs_unchanged']
    (HERE/'QA_metrics.json').write_text(json.dumps(qa,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
