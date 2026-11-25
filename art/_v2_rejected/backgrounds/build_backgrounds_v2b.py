"""Phase 5. Run with Pillow + numpy; Node/Edge render the existing gate, FFmpeg encodes preview."""
import argparse
import io
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps

import hexhour

BG = Path(__file__).resolve().parent
ART = BG.parent
RAW = ART / '_raw' / 'v6'
AMB = ART / 'ambient'
CIT = ART / 'citadel'
BRAND = ART / 'branding'
SIZE = {'L': (1920, 1080), 'P': (1080, 1920)}
PREVIEW_FRAMES = round(hexhour.TOTAL * 30)
RECT = {'L': (576, 258, 768, 640), 'P': (156, 655, 768, 640)}
SCENES = {'base': ('BG1a','BG1b','BG1c','BG1d','BG1e'), 'bonus': ('BG2a','BG2b','BG2c','BG2d','BG2e'), 'bonus_stage3': ('BG2-red','BG2b','BG2c','BG2d','BG2e')}
# Fractional coordinates on the corrected sources (after the hall border crop).
HALL = {
 'L': [[(0,0),(.105,0),(.255,.235),(.345,.385),(.36,.57),(.363,1),(0,1)],
       [(1,0),(.895,0),(.74,.255),(.665,.405),(.65,.58),(.645,1),(1,1)]],
 'P': [[(0,.34),(.19,.445),(.34,.56),(.40,.68),(.40,.925),(0,1)],
       [(1,.32),(.82,.45),(.67,.56),(.61,.69),(.60,.925),(1,1)]]}
PANES = {
 'L': [[(.199,0),(.273,0),(.300,.205),(.26,.167),(.207,.085)],[(.741,0),(.817,0),(.814,.08),(.75,.182),(.716,.24)]],
 'P': [[(0,0),(.096,0),(.071,.104),(0,.228)],[(.916,0),(1,0),(1,.24),(.957,.195)],[(.156,.248),(.20,.17),(.246,.208),(.256,.467),(.18,.443)],[(.759,.219),(.811,.177),(.842,.267),(.835,.462),(.766,.482)]]}
TREES = {
 'L': [[(0,0),(.405,0),(.38,.19),(.295,.235),(.456,.38),(.414,.59),(.322,.77),(.405,1),(0,1)],[(1,0),(.643,0),(.678,.25),(.676,.53),(.749,.66),(.654,.925),(.665,1),(1,1)]],
 'P': [[(0,0),(.53,0),(.422,.135),(.293,.155),(.242,.203),(.457,.265),(.351,.329),(.21,.365),(.145,.56),(.238,.715),(.435,.80),(.275,.866),(0,.89)],[(1,0),(.606,0),(.654,.157),(.797,.24),(.90,.41),(.821,.60),(.708,.754),(.609,.81),(.754,.881),(.593,1),(1,1)]]}
TRUNKS = {
 'L': [[(0,0),(.20,0),(.157,.17),(.123,.29),(.104,.48),(.09,.66),(.133,.84),(.325,1),(0,1)],[(1,0),(.785,0),(.82,.24),(.925,.57),(.856,.739),(.69,.933),(.697,1),(1,1)]],
 'P': [[(0,0),(.16,0),(.095,.18),(.055,.41),(.125,.647),(.325,.783),(.215,.826),(0,.86)],[(1,0),(.847,0),(.934,.232),(.971,.42),(.936,.583),(.795,.725),(.684,.793),(.8,.82),(.66,.972),(.61,1),(1,1)]]}
TOWERS = {
 'L': [[(.533,.19),(.550,.118),(.567,.19),(.572,.17),(.582,.07),(.597,.164),(.605,.18),(.62,.121),(.632,.228),(.616,.276),(.611,.364),(.64,.445),(.64,.59),(.507,.60),(.515,.45),(.547,.366),(.559,.296)]],
 'P': [[(.558,.12),(.589,.148),(.658,.152),(.684,.205),(.658,.248),(.682,.281),(.715,.326),(.714,.443),(.49,.467),(.483,.362),(.548,.324),(.56,.257),(.535,.192),(.566,.167)]]}
PLATE_CANDLES = {'L':[(.137,.333),(.209,.349),(.196,.389),(.329,.53),(.385,.558),(.661,.55),(.703,.514),(.667,.474),(.804,.342)], 'P':[(.264,.44),(.305,.462),(.359,.552),(.409,.544),(.376,.621),(.602,.58),(.626,.535),(.665,.46),(.715,.475)]}


def rgba(im):
    return im.convert('RGBA')


def blank(size):
    return Image.new('RGBA', size)


def field(im):
    return np.asarray(im).astype('float32') / 255


def image(a):
    return Image.fromarray(np.rint(np.clip(a, 0, 1) * 255).astype('uint8'))


def smooth(a, lo, hi):
    t = np.clip((a-lo)/(hi-lo), 0, 1)
    return t*t*(3-2*t)


def luma(a):
    return a[...,0]*.2126+a[...,1]*.7152+a[...,2]*.0722


def coords(size):
    w,h = size
    return np.ogrid[0:1:complex(0,h),0:1:complex(0,w)]


def mask(size, paths, feather):
    m = Image.new('L', size); d = ImageDraw.Draw(m)
    for points in paths:
        d.polygon([(round(x*(size[0]-1)),round(y*(size[1]-1))) for x,y in points],fill=255)
    return field(m.filter(ImageFilter.GaussianBlur(feather)))


def tone(rgb, size, saturation=.73, exposure=.83, well=.30, cy=.52):
    y,x=coords(size)
    dark=np.exp(-((x-.5)/.265)**2-((y-cy)/.36)**2)
    lum=luma(rgb)[...,None]
    sat=(saturation-.18*dark)[...,None]
    return (lum+(rgb-lum)*sat)*exposure*(1-well*dark[...,None])


def apply_alpha(rgb, a):
    a=np.clip(a,0,1)
    return image(np.dstack((np.where(a[...,None]>=.5/255,rgb,0),a)))


def sharpen(im):
    v=im.convert('RGB').filter(ImageFilter.UnsharpMask(radius=1.15,percent=26,threshold=3))
    v.putalpha(im.getchannel('A'))
    return v


def output(im, size):
    return sharpen(rgba(ImageOps.fit(im,size,Image.Resampling.LANCZOS)))


def raw(name):
    with Image.open(RAW/f'{name}.png') as im:
        return im.copy()


def pull_fill(rgb, removed):
    # Push valid neighbouring colors into the occluded region, not a blurred copy of the occluder.
    h,w=removed.shape; dims=(max(2,w//4),max(2,h//4))
    known=(removed<.045).astype('float32'); res=rgb.copy(); available=np.zeros((h,w),dtype=bool)
    sv=image(known).resize(dims,Image.Resampling.BOX)
    sc=image(rgb*known[...,None]).resize(dims,Image.Resampling.BOX)
    for scale in (3,9,25,62,130):
        v=field(sv.filter(ImageFilter.GaussianBlur(scale)).resize((w,h),Image.Resampling.BILINEAR))
        c=field(sc.filter(ImageFilter.GaussianBlur(scale)).resize((w,h),Image.Resampling.BILINEAR))
        use=(v>.045)&~available
        res[use]=c[use]/v[use,None]; available|=use
    res[~available]=np.array([.058,.069,.078]); return np.clip(res,0,1)


def decompose(scene, view):
    hall=scene==1
    original=raw(('BG1c_L' if view=='L' else 'BG1plate_P') if hall else 'BG2plate_'+view)
    if hall and view=='L':
        original=original.crop((43,20,1333,748))
    s=original.size; rgb=field(original.convert('RGB')); lum=luma(rgb); yy,xx=coords(s)
    far=None
    if hall:
        near=mask(s,HALL[view],2.4 if view=='L' else 3.1)
        pane=mask(s,PANES[view],1.5)
        cool=np.maximum(rgb[...,1],rgb[...,2])-rgb[...,0]
        key=pane*smooth(cool,.058,.235)*smooth(lum,.20,.44)
        # The mullions stay opaque. Keep some colored glass at the feathered boundary.
        alpha=1-np.minimum(1,key*1.20)
    else:
        envelope=mask(s,TREES[view],4.7)
        core=mask(s,TRUNKS[view],6.5)
        far=smooth(yy,.43,.69) if view=='L' else smooth(yy,.40,.61)
        near=envelope*np.maximum(core*.92,(1-smooth(lum,.105,.27))*.95+far*.17)
        near=np.clip(near,0,1)
        protect=mask(s,TOWERS[view],2.65)
        tower=protect*np.maximum(1-smooth(lum,.225,.46),smooth(rgb[...,0]-rgb[...,2],.075,.23))
        alpha=np.maximum(tower,smooth(yy,.42,.645) if view=='L' else smooth(yy,.30,.51))
    # Full-strength fill behind opaque foreground; early part of feather shares edge color.
    filled=pull_fill(rgb,near)
    behind=smooth(near,.24,.85)[...,None]
    back=rgb*(1-behind)+filled*behind
    if far is not None:
        # Do not leave half-transparent copied tree shapes in the keyed sky behind the moving tree.
        alpha*=1-smooth(near,.16,.69)*(1-far)
    b=apply_alpha(tone(back,s,well=.38 if hall and view=='P' else .30),alpha)
    c=apply_alpha(tone(rgb,s,well=.38 if hall and view=='P' else .30),near)
    if hall:
        b=output(b,SIZE[view]); sw,sh=b.size
        # Small distant hangings, cropped from the cloth only, mounted behind the shelf plane.
        cloth=cutout('BG1e_L',(170,2,365,628),.14)
        for px,py,scale,sat,light,flip in ((.338,.165,1,.42,.40,False),(.641,.145,.84,.33,.34,True)) if view=='L' else ((.274,.185,1,.46,.45,False),(.695,.205,.84,.35,.36,True)):
            b.alpha_composite(placed(cloth,b.size,sw*.022*scale,sh*.157*scale,sw*px,sh*py,sat,light,flip))
        return b,output(c,SIZE[view])
    return output(b,SIZE[view]),output(c,SIZE[view])


def glow(im, color, region=None, style='warm', gain=.8, blur=8):
    rgb=field(im); r,g,b,a=rgb.transpose(2,0,1); L=luma(rgb)
    if style=='warm':
        m=smooth(r-b,.08,.32)*smooth(r,.27,.74)
    elif style=='green':
        m=smooth(g-r,.03,.31)*smooth(g,.32,.82)
    elif style=='storm':
        m=smooth(L,.30,.66)*smooth(g,.36,.77)
    else:
        m=smooth(L,.28,.68)
    if region is not None:
        m*=region
    src=image(m*a)
    emission=(field(src)*.27+field(src.filter(ImageFilter.GaussianBlur(blur)))*.58+
              field(src.filter(ImageFilter.GaussianBlur(blur*3.0)))*.45)*gain
    out=Image.new('RGBA',im.size,color); out.putalpha(image(emission)); return out


def local(size, pts, rx, ry):
    yy,xx=coords(size); field_=np.zeros((size[1],size[0]),dtype='float32')
    for x,y in pts:
        field_=np.maximum(field_,np.exp(-((xx-x)/rx)**2-((yy-y)/ry)**2))
    return field_


# Destination disk centers and source-to-destination scale, in 1x pixels.
MOON = {'L': ((1232,108), .49), 'P': ((430,244), .67)}


def moon_sky(view):
    # Build a moon-free sky from the upper source. Reproject just the disk,
    # crater texture and its cloud veil, with a long feather outside the limb.
    raw_sky=raw('BG2a_'+view).convert('RGB')
    l=view=='L'; size=SIZE[view]; w,h=size; sw,_=raw_sky.size
    center,scale=MOON[view]; tx,ty=center
    sx,sy=(688,584) if l else (385,998)
    ceiling=350 if l else 675
    # This dim sky is largely occluded below the horizon.
    sky=raw_sky.crop((0,0,sw,ceiling)).resize(size,Image.Resampling.BICUBIC)
    mapped=raw_sky.transform(size,Image.Transform.AFFINE,(1/scale,0,sx-tx/scale,0,1/scale,sy-ty/scale),Image.Resampling.BICUBIC)
    yy,xx=np.ogrid[:h,:w]
    radius=(162 if l else 235)*scale
    r=np.hypot((xx-tx)/radius,(yy-ty)/radius)
    blend=(1-smooth(r,.97,1.48))*smooth(sy+(yy-ty)/scale,20,60)
    # Avoid sampling past the bottom of the raw plate inside the feather.
    blend*=1-smooth(sy+(yy-ty)/scale,raw_sky.height-42,raw_sky.height-2)
    return Image.composite(mapped,sky,image(blend))


def cutout(name, box, cut: float=0, navy=False):
    im=raw(name).crop(box); p=field(im); rgb,a=p[...,:3],p[...,3]
    a=smooth(a,cut,.88 if cut>.09 else .82)
    if navy:
        r,g,b=rgb.transpose(2,0,1)
        a*=1-smooth(b-np.maximum(r,g),.022,.117)*.99
    if name=='BG2e_P':
        # Lower gold wax and flame pixels are discarded; retain the plant well above the stand.
        yy,_=coords(im.size); a*=1-smooth(yy,.91,1.00)
    return apply_alpha(rgb,a)


def placed(im, size, width, height, x, y, sat, light, flip=False):
    im=ImageOps.mirror(im) if flip else im
    a=im.getchannel('A'); im=rgba(ImageEnhance.Brightness(ImageEnhance.Color(im.convert('RGB')).enhance(sat)).enhance(light)); im.putalpha(a)
    im=sharpen(im.resize((round(width),round(height)),Image.Resampling.LANCZOS))
    out=blank(size); out.alpha_composite(im,(round(x),round(y))); return out


def judges_table(view):
    size=SIZE[view]; portrait=view=='P'
    # Keep the matching ends and center embroidery of a single painted bench.
    # In landscape widen the spans between chairs while keeping their carved
    # uprights comparatively narrow, so the two end seats are outside the gate.
    source=cutout('BG1table_L',(0,0,1376,768),.08)
    if portrait:
        return placed(source,size,1040,580,20,1346,.78,.84)
    dst=(0,286,483,723,958,1390,1590,1710,1856)
    src=(0,430,595,674,829,960,1138,1220,1376)
    mesh=[((a,0,b,768),(i,0,i,768,j,768,j,0)) for a,b,i,j in zip(dst,dst[1:],src,src[1:])]
    source=source.transform((dst[-1],768),Image.Transform.MESH,mesh,Image.Resampling.BICUBIC)
    return placed(source,size,dst[-1],385,32,760,.75,.84)


def props(view):
    w,h=SIZE[view]; s=(w,h); p=view=='P'
    candle=cutout('BG1e_L',(10,0,388,768),.105)
    lilies=cutout('BG2d_L',(228,119,1168,657),.115,True)
    reeds=cutout('BG2e_P',(88,85,720,1124),.153)
    d=judges_table(view)
    e=placed(candle,s,w*(.145 if p else .151),h*(.405 if p else .60),w*(.022 if p else .007),h*(.206 if p else .242),.72,.85)
    e.alpha_composite(placed(candle,s,w*(.141 if p else .135),h*(.366 if p else .54),w*(.85 if p else .857),h*(.268 if p else .314),.59,.72,True))
    pond=placed(lilies,s,w*(.78 if p else .47),h*(.243 if p else .289),w*(.106 if p else .258),h*(.794 if p else .787),.72,.85)
    reed=placed(reeds,s,w*(.30 if p else .23),h*(.31 if p else .45),w*(-.05 if p else -.048),h*(.727 if p else .576),.70,.93)
    reed.alpha_composite(placed(reeds,s,w*(.28 if p else .22),h*(.265 if p else .38),w*(.806 if p else .829),h*(.757 if p else .654),.60,.79,True))
    return d,e,pond,reed


def layers(view):
    s=SIZE[view]; f={}; p=view=='P'
    for scene in (1,2):
        f[f'BG{scene}b'],f[f'BG{scene}c']=decompose(scene,view)
    inputs={'BG1a':raw('BG1a_'+view),'BG2a':moon_sky(view),'BG2-red':raw('BG2red_'+view)}
    for key,im in inputs.items():
        rgb=field(im.convert('RGB'))
        if key=='BG2-red':
            r,g,b=rgb.transpose(2,0,1); hot=smooth(g-r,.005,.21)
            rgb=rgb*(1-hot[...,None]*.78)+luma(rgb)[...,None]*np.array([1.34,.48,.66])*hot[...,None]*.78
        if key=='BG2a':
            # Roll off painted moon highlights before adding its separate bloom.
            lim=luma(rgb); rgb*= (1-.20*smooth(lim,.42,.94))[...,None]
        rgb=tone(rgb,im.size,.82 if key=='BG2-red' else .76,.82,.36 if key=='BG2a' else .25)
        f[key]=output(image(rgb),s)
    f['BG1d'],f['BG1e'],f['BG2d'],f['BG2e']=props(view)
    f['BG1a_glow']=glow(f['BG1a'],(113,209,183),style='green',gain=.40,blur=15)
    f['BG1b_glow']=glow(f['BG1b'],(255,178,98),local(s,PLATE_CANDLES[view],.029,.045),gain=.75)
    f['BG1c_glow']=glow(f['BG1c'],(255,175,96),local(s,PLATE_CANDLES[view],.024,.034),gain=1.0)
    cauldrons=[(.111,.83),(.79,.874)] if not p else [(.203,.807),(.755,.858)]
    lightmask=local(s,cauldrons,.056,.066 if not p else .049)
    tabletop=glow(f['BG1d'],(95,255,165),lightmask,style='green',gain=2.3)
    wax=[(.139,.862),(.743,.889)] if not p else [(.263,.833),(.687,.859)]
    tabletop.alpha_composite(glow(f['BG1d'],(255,185,95),local(s,wax,.021,.034),gain=1.3,blur=5))
    f['BG1d_glow']=tabletop
    f['BG1e_glow']=glow(f['BG1e'],(255,188,103),local(s,[(.062,.301),(.931,.353)] if p else [(.036,.366),(.967,.43)],.035,.085),gain=1.0)
    center,_=MOON[view]
    site=(center[0]/s[0],center[1]/s[1])
    f['BG2a_glow']=glow(f['BG2a'],(126,255,182),local(s,[site],.20 if p else .08,.14 if p else .12),style='bright',gain=.24,blur=12)
    f['BG2b_glow']=glow(f['BG2b'],(255,184,97),local(s,[(.606,.27)] if p else [(.581,.34)],.085,.22),gain=1.10,blur=5)
    swamp_specks=[(.374,.634),(.626,.67),(.228,.864),(.356,.853),(.657,.778)] if not p else [(.14,.704),(.291,.661),(.804,.55),(.78,.854)]
    for k in ('BG2b','BG2c'):
        g=glow(f[k],(193,239,100),local(s,swamp_specks,.030,.031),style='bright',gain=.52,blur=6)
        if k+'_glow' in f: f[k+'_glow'].alpha_composite(g)
        else: f[k+'_glow']=g
    f['BG2d_glow']=glow(f['BG2d'],(255,189,103),style='warm',gain=.88,blur=6)
    f['BG2-red_glow']=glow(f['BG2-red'],(255,130,132),style='storm',gain=.65,blur=10)
    dest=BG/'portrait' if p else BG; dest.mkdir(exist_ok=True)
    for key,im in f.items():
        im.save(dest/f'{key}.png',compress_level=5)
    return f


def loading():
    for view,s in SIZE.items():
        original=raw('G3_'+view); rgb=field(original)
        y,x=coords(original.size); v=1-.24*np.clip(((x-.50)/.64)**2+((y-.51)/.80)**2,0,1)
        out=output(image(rgb*v[...,None]),s)
        green=glow(out,(83,255,163),local(s,[(.50,.64),(.50,.42)],.23,.48),style='green',gain=.98,blur=12)
        warm=glow(out,(255,174,92),style='warm',gain=.58,blur=9)
        warm.alpha_composite(green)
        stem='G3_loading'+('_portrait' if view=='P' else '')
        out.save(BRAND/f'{stem}.png'); warm.save(BRAND/f'{stem}_glow.png')


FRAMES=24
FPS=12
FX={
    'AMB1': ('dust', (384,216), 'alpha'),
    'AMB2': ('fireflies', (384,216), 'add'),
    'AMB3': ('flame', (64,64), 'alpha'),
    'AMB4': ('shafts', (384,216), 'add'),
    'AMB5': ('fog_strip', (384,96), 'alpha'),
    'AMB6': ('toad_rain', (384,216), 'alpha'),
}
SEED=50842


def rain_toad(draw,x,y,r,u,a):
    # Backlit falling silhouette: eyes above a squat body, limbs at different heights.
    a=int(a); c=(23,15,25,a); rim=(201,126,144,int(a*.80)); width=max(1,round(r*.26))
    draw.line((x-r*.62,y+r*.29,x-r*1.22,y-r*.12,x-r*1.47,y-r*.53),fill=rim,width=width)
    draw.line((x+r*.59,y+r*.33,x+r*1.19,y-r*.09,x+r*1.41,y-r*.48),fill=c,width=width+1)
    for side in (-1,1):
        sx=x+side*r
        draw.ellipse((sx-r*.36,y+r*.34,sx+r*.36,y+r*.86),fill=c,outline=rim,width=1)
        tx=x+side*r*1.33; ty=y+r*(1.00+.14*u*side)
        draw.line((sx,y+r*.72,tx,ty),fill=rim,width=width)
        for j in (0,1,2):
            draw.line((tx,ty,tx+side*r*(.32+j*.08),ty+r*(.22-j*.22)),fill=rim,width=1)
    draw.ellipse((x-r*.84,y-r*.64,x+r*.84,y+r*.84),fill=c,outline=rim,width=1)
    for side in (-1,1):
        X=x+side*r*.50
        draw.ellipse((X-r*.29,y-r*.91,X+r*.29,y-r*.38),fill=c,outline=rim,width=1)
    draw.arc((x-r*.53,y-r*.40,x+r*.53,y+r*.17),4,165,fill=rim,width=1)


def ambient_frame(key,i):
    name,s,_=FX[key]; w,h=s; t=i/FRAMES; z=t*math.tau
    rng=np.random.default_rng(SEED+int(key[-1])); y,x=coords(s)
    if key=='AMB1' or key=='AMB2' or key=='AMB6':
        im=blank((w*2,h*2)); d=ImageDraw.Draw(im)
        n={'AMB1':55,'AMB2':22,'AMB6':19}[key]
        for x0,y0,phase,r,speed,side in rng.random((n,6)):
            if key in ('AMB2','AMB6') and .25<x0<.76 and side<.90:
                x0=.11+(x0-.25)*.43 if x0<.50 else .78+(x0-.50)*.47
            Z=z+phase*math.tau
            X=x0+math.sin(Z)*(.021 if key=='AMB1' else .031)
            Y=y0+math.cos(Z*2)*.017
            a=(.55+.45*math.sin(Z))
            if key=='AMB6':
                Y=(y0+t*(1+int(speed>.84)))%1
                X=.03+x0*.94+(Y-.5)*(.12 if side>.28 else -.10)
                a=float(smooth(Y,.00,.09)*(1-smooth(Y,.88,1))*smooth(X,0,.08)*(1-smooth(X,.92,1)))*(.61+r*.38)
                rain_toad(d,X*w*2,Y*h*2,5.6+8.3*r,math.sin(Z),245*a)
                continue
            a*=float(smooth(X,.0,.09)*(1-smooth(X,.91,1))*smooth(Y,.0,.07)*(1-smooth(Y,.92,1)))
            X*=w*2; Y*=h*2
            R=.55+r*1.75 if key=='AMB1' else 1.1+r*2.06
            C=(238,201,139) if key=='AMB1' else (202,255,121)
            d.ellipse((X-R,Y-R,X+R,Y+R),C+(round(a*(105 if key=='AMB1' else 246)),))
        im=im.resize(s,Image.Resampling.LANCZOS)
        if key=='AMB2':
            aura=Image.new('RGBA',s,(156,226,68)); aura.putalpha(im.getchannel('A').filter(ImageFilter.GaussianBlur(2.45)).point([min(255,v*2) for v in range(256)]))
            aura.alpha_composite(im); return aura
        return im
    if key=='AMB3':
        sx=.5+.055*math.sin(z)+.013*math.cos(z+.27); sway=.064*math.cos(z*2)
        yy=(y-.35)/(.25+.027*math.sin(z*3))
        xx=(x-sx+yy*sway)/(.133+.024*math.sin(z*2))
        flame=1-smooth(xx*xx*(1-.28*yy)+yy*yy,.58,1.06)
        core=np.exp(-((x-sx)/.066)**2-((y-.462)/.105)**2)
        rgb=np.dstack((np.ones_like(flame),.43+.50*core,.12+.64*core))
        aura=Image.new('RGBA',s,(255,147,65)); aura.putalpha(image(.26*np.exp(-((x-sx)/.24)**2-((y-.43)/.27)**2)))
        return Image.alpha_composite(aura,apply_alpha(rgb,.86*flame))
    if key=='AMB4':
        alpha=np.zeros((h,w));
        for cx,k,a in ((.18,.23,.11),(.25,.19,.067),(.82,-.23,.093),(.76,-.17,.055)):
            sweep=cx+y*(k+.028*math.sin(z+cx*5))
            alpha+=a*np.exp(-((x-sweep)/(.017+y*.068))**2)*(1-smooth(y,.10,.86))
        rgb=Image.new('RGBA',s,(110,188,196)); rgb.putalpha(image(alpha*(.94+.06*math.cos(z)))); return rgb
    # Spatially tileable along X. Translate an integer number of periods in one temporal loop.
    a=np.zeros((h,w)); ax=np.arange(w)[None,:]/w
    for j in range(9):
        yy=.25+j*.062+.069*np.sin(math.tau*((j%3+1)*ax+(j%2+1)*t)+j)
        shape=.45+.55*np.cos(math.tau*(ax*(j%4+1)+t)+j)**2
        a+=.017*shape*np.exp(-((y-yy)/(.115+.03*math.sin(j)))**2)
    a*=smooth(y,0,.18)*(1-smooth(y,.74,1))
    rgb=Image.new('RGBA',s,(137,183,167)); rgb.putalpha(image(a)); return rgb


def ambient():
    AMB.mkdir(exist_ok=True); images={}; meta={}
    for key,(name,(w,h),blend) in FX.items():
        frames=[ambient_frame(key,i) for i in range(FRAMES)]; images[key]=frames
        assert frames[0].tobytes()==ambient_frame(key,FRAMES).tobytes()
        sheet=blank((w*4,h*6))
        for i,im in enumerate(frames): sheet.paste(im,(i%4*w,i//4*h))
        file=f'{key}_{name}.png'; sheet.save(AMB/file)
        meta[key]={'texture':file,'frameSize':[w,h],'columns':4,'rows':6,'frameCount':FRAMES,'fps':FPS,
                   'loop':True,'duration':FRAMES/FPS,'blendMode':blend,'frameOrder':'left-to-right, top-to-bottom',
                   'tileX':key=='AMB5','seed':SEED+int(key[-1]),'emissive':key in ('AMB2','AMB3','AMB4')}
        if key in ('AMB2','AMB3'):
            out=blank(sheet.size)
            for i,im in enumerate(frames):
                cell=Image.new('RGBA',(w,h),(183,255,101) if key=='AMB2' else (255,163,72))
                cell.putalpha(im.getchannel('A').filter(ImageFilter.GaussianBlur(1.9)))
                out.paste(cell,(i%4*w,i//4*h))
            file=f'{key}_{name}_glow.png'; out.save(AMB/file); meta[key]['glowTexture']=file; meta[key]['glowBlendMode']='add'
    (AMB/'ambient.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf8')
    return images


def gate():
    # Render the exact Citadel vector portal, without the Citadel backdrop or its labels.
    node=os.environ.get('NODE','node')
    js="""const fs=require('fs'), vm=require('vm'); let svg;
const e={style:{setProperty(){}},set innerHTML(x){svg=x}};
vm.runInNewContext(fs.readFileSync(process.argv[1],'utf8')+"\\nbuildGate('a',5);",{document:{querySelector(){return e}}});
console.log(svg);"""
    svg=subprocess.check_output([node,'-e',js,str(CIT/'board-architecture.js')],encoding='utf8').strip()
    browser=os.environ.get('CHROMIUM_PATH','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe' if os.name=='nt' else 'chromium')
    with tempfile.TemporaryDirectory(prefix='phase5-gate-') as tmp:
        tmp=Path(tmp); doc=tmp/'gate.html'; png=tmp/'gate.png'
        style='html,body{margin:0;background:transparent;overflow:hidden}svg{position:absolute;left:16px;top:8px;width:896px;height:875px;filter:drop-shadow(0 5px 5px #080909)}'
        doc.write_text(f'<!doctype html><meta charset="utf-8"><style>{style}</style>{svg}',encoding='utf8')
        proc=subprocess.run([browser,'--headless=new','--disable-gpu','--hide-scrollbars','--no-first-run','--disable-background-networking','--default-background-color=00000000','--window-size=928,896',f'--user-data-dir={tmp/"profile"}',f'--screenshot={png}',doc.as_uri()],capture_output=True,timeout=45)
        if not png.exists(): raise RuntimeError(proc.stderr.decode(errors='replace'))
        with Image.open(png) as im: frame=rgba(im).copy()
        assert frame.size==(928,896) and frame.getpixel((0,0))[3]==0 and frame.getchannel('A').getextrema()[1]==255
        return frame


def board(view, frame):
    size=SIZE[view]; x,y,w,h=RECT[view]; layer=blank(size)
    layer.alpha_composite(frame,(x-80,y-229))
    with Image.open(CIT/'board-throne_1.webp') as im:
        king=ImageOps.contain(rgba(im),(120,111),Image.Resampling.LANCZOS)
    layer.alpha_composite(king,(x+(w-king.width)//2,y-23-king.height))
    with Image.open(CIT/'symbols'/'board_mockup_grid.png') as im:
        grid=rgba(im)
    # Make the stone cell substrate quieter without attenuating the bright symbol faces.
    rgb=field(grid); L=luma(rgb); lift=smooth(L,.13,.49)
    rgb[...,:3]*=(.54+.46*lift)[...,None]
    layer.alpha_composite(image(rgb),(x,y))
    return layer


def stage_tint(im):
    vals=field(im); rgb=vals[...,:3]; x=luma(rgb)
    g=np.maximum(0,rgb[...,1]-rgb[...,0]); lit=np.asarray(smooth(x,.08,.32))
    rgb[...,0]+=g*(.55+lit*.17)+x*.07
    rgb[...,1]*=.83
    rgb[...,2]+=g*.28
    return image(vals)


def premult(im):
    return ImageChops.multiply(im.convert('RGB'),im.getchannel('A').convert('RGB'))


def add(im,light):
    return ImageChops.add(im.convert('RGB'),light).convert('RGBA')


def motion(im,dx,dy):
    dx,dy=round(dx),round(dy)
    if not dx and not dy: return im
    w,h=im.size
    out=Image.new(im.mode,im.size); out.paste(im,(dx,dy))
    # Replicate boundary texels only into the vacated strips. Never reveal a ruler-straight seam.
    if dx>0: out.paste(im.crop((0,0,1,h)).resize((dx,h)),(0,dy))
    if dx<0: out.paste(im.crop((w-1,0,w,h)).resize((-dx,h)),(w+dx,dy))
    if dy>0: out.paste(out.crop((0,dy,w,dy+1)).resize((w,dy)),(0,0))
    if dy<0: out.paste(out.crop((0,h+dy-1,w,h+dy)).resize((w,-dy)),(0,h+dy))
    return out


def pack_scene(f,scene,s):
    packed=[]
    for i,key in enumerate(SCENES[scene]):
        im=f[key]; glow_=f.get(key+'_glow');
        if scene=='bonus_stage3' and 0<i<4:
            im=stage_tint(im)
        im=im.resize(s,Image.Resampling.LANCZOS) if im.size!=s else im
        glow_=premult(glow_.resize(s,Image.Resampling.LANCZOS) if glow_.size!=s else glow_) if glow_ else None
        if i==0:
            im=im.resize((s[0]+24,s[1]+18),Image.Resampling.LANCZOS)
        packed.append((im,glow_))
    # Soft bounce from side sources; continuous across the border of the reel rectangle.
    w,h=s; p=h>w
    pair=(.165,.835) if p else (.288,.712)
    sites=[(pair[0],.44),(pair[1],.50)] if p else [(pair[0],.50),(pair[1],.56)]
    beam=local(s,sites,.095 if p else .081,.265 if p else .32)
    strength={'base':.19 if p else .22,'bonus':.025,'bonus_stage3':.095}[scene]
    if scene=='bonus':
        # Broad moonlight on the two trunk faces and reflected off the pond;
        # do not brighten the opaque portal or the board itself.
        sites=[(.095,.46),(.905,.52),(.50,.70)] if p else [(.22,.51),(.78,.51)]
        beam=np.maximum(beam,local(s,sites,.15 if p else .11,.15 if p else .26))
        strength=.088 if p else .064
    rgb=(175,157,123) if scene=='base' else (184,114,128) if scene=='bonus_stage3' else (175,211,167)
    light=Image.new('RGBA',s,rgb); light.putalpha(image(beam*strength))
    return packed,premult(light)


def loop_texture(frames,i,size):
    k=math.floor(i)%FRAMES; u=i%1
    im=Image.blend(frames[k],frames[(k+1)%FRAMES],u) if u>1e-6 else frames[k]
    return im.resize(size,Image.Resampling.BILINEAR)


def scene_frame(pack,fx,scene,ui,t,drift,pre=False):
    w,h=ui.size; s=(w,h); p=h>w; time=t*FPS
    z=t*math.tau/4
    layers_,spill=pack
    offsets=[(round(a*drift*math.sin(z)*w/1920),round(a*drift*.55*math.sin(z*2+.64)*h/1080)) for a in (2,4,7,11,16)]
    sky,skyglow=layers_[0]; dx,dy=offsets[0]
    out=sky.crop((12-dx,9-dy,w+12-dx,h+9-dy))
    if skyglow: out=add(out,motion(skyglow,dx,dy))
    for j,(im,gl) in enumerate(layers_[1:],1):
        dx,dy=offsets[j]
        out.alpha_composite(motion(im,dx,dy))
        if gl: out=add(out,motion(gl,dx,dy))
        if j==2 and scene=='bonus_stage3':
            rain=loop_texture(fx['AMB6'],time,(w,round(w*(.66 if p else .439))))
            out.alpha_composite(rain,(0,round(h*(.115 if p else .03))))
        if j==2 and scene!='base':
            fog=loop_texture(fx['AMB5'],time,(w,round(.26*h)))
            out.alpha_composite(fog,(0,round(h*(.63 if p else .70))))
    out=add(out,spill)
    if scene=='base':
        shaft=loop_texture(fx['AMB4'],time,s)
        out=add(out,premult(shaft))
        out.alpha_composite(loop_texture(fx['AMB1'],time,s))
        sites=(PLATE_CANDLES['P' if p else 'L'][1:3] + [(.055,.297),(.931,.352)] if p else
               [(.135,.333),(.212,.346),(.803,.344),(.035,.369),(.965,.43)])
        for n,(x,y) in enumerate(sites):
            d=round(31*w/1920) if n<len(sites)-2 else round(45*w/1920)
            dx,dy=offsets[2 if n<len(sites)-2 else 4]
            out.alpha_composite(loop_texture(fx['AMB3'],time+3.7*n,(d,d)),(round(x*w-d/2)+dx,round(y*h-d*.45)+dy))
    else:
        flies=loop_texture(fx['AMB2'],time,s)
        out=add(out,premult(flies))
    if pre:
        return out
    out.alpha_composite(ui)
    return out


def binary(name):
    from_path=shutil.which(name)
    if from_path is not None: return from_path
    path=Path(os.environ.get('FFMPEG_BIN', Path.home()/'AppData/Local/hermes/tools/ffmpeg-9.0.1-win32-x64/bin'))/(name+'.exe')
    if path.is_file(): return str(path)
    raise FileNotFoundError(f'{name}: set FFMPEG_BIN or add to PATH')


def video(layers,fx,ui):
    v=(1280,720); board_=ui.resize(v,Image.Resampling.LANCZOS)
    packs={key:pack_scene(layers,key,v) for key in ('base','bonus')}
    out=BG/'parallax_preview.mp4'
    # Base idle, then the Hex Hour transition (hexhour.py), then the swamp. Bonus time is offset so its
    # drift starts at the collision instead of jumping in mid-cycle.
    hh=hexhour.HexHour(CIT/'symbols'/'S_hexbook_256.png',v); t0,t1=hexhour.START,hexhour.START+hexhour.LENGTH
    bonus_t=lambda t: t-(hexhour.START+hexhour.IMPACT)
    with tempfile.TemporaryDirectory(prefix='phase5-audio-') as tmp:
        wav=Path(tmp)/'preview.wav'; hexhour.mix_audio(ART/'audio'/'wav',wav)
        process=subprocess.Popen([binary('ffmpeg'),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba',
                                  '-s','1280x720','-r','30','-i','-','-i',str(wav),'-map','0:v','-map','1:a',
                                  '-c:v','libx264','-pix_fmt','yuv420p','-crf','17','-preset','fast',
                                  '-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
        assert process.stdin is not None
        try:
            for i in range(PREVIEW_FRAMES):
                t=i/30
                if t<t0:
                    f=scene_frame(packs['base'],fx,'base',board_,t,1)
                elif t<t1:
                    f=hh.frame(t-t0,scene_frame(packs['base'],fx,'base',board_,t,1,True),
                               scene_frame(packs['bonus'],fx,'bonus',board_,bonus_t(t),1,True),board_)
                else:
                    f=scene_frame(packs['bonus'],fx,'bonus',board_,bonus_t(t),1)
                process.stdin.write(f.convert('RGBA').tobytes())
        finally:
            process.stdin.close(); status=process.wait()
    if status: raise RuntimeError(f'ffmpeg exited {status}')


def metrics(im, view):
    x,y,w,h=RECT[view]; scale=1 if view=='L' else .85; n=round(126*scale)
    Y=luma(field(im)); a=np.zeros(Y.shape,dtype=bool); a[y-n:y+h+n,x-n:x+w+n]=True
    a[y:y+h,x:x+w]=False
    return round(float(np.mean(Y[y:y+h,x:x+w])*255),2),round(float(np.mean(Y[a])*255),2)


def verify(fx=None, inspect_video=True):
    """Validate decoded delivery files, not just in-memory images."""
    glows=('BG1a','BG1b','BG1c','BG1d','BG1e','BG2a','BG2b','BG2c','BG2d','BG2-red')
    expected={}; statistics={}
    keys=sorted(set(sum(SCENES.values(),())))
    for view,s in SIZE.items():
        dest=BG/'portrait' if view=='P' else BG
        expected.update({dest/f'{key}.png':s for key in keys})
        expected.update({dest/f'{key}_glow.png':s for key in glows})
        expected.update({dest/f'compose_{key}.png':s for key in SCENES})
        stem='G3_loading'+('_portrait' if view=='P' else '')
        expected[BRAND/f'{stem}.png']=expected[BRAND/f'{stem}_glow.png']=s
    meta=json.loads((AMB/'ambient.json').read_text(encoding='utf8'))
    assert set(meta)==set(FX)
    for key,item in meta.items():
        assert item['frameCount']==item['columns']*item['rows']==FRAMES and item['fps']==FPS and item['loop']
        w,h=item['frameSize']; s=(w*item['columns'],h*item['rows']); assert max(s)<=2048
        expected[AMB/item['texture']]=s
        if 'glowTexture' in item: expected[AMB/item['glowTexture']]=s
        seq=fx[key] if fx is not None else [ambient_frame(key,i) for i in range(FRAMES)]
        assert seq[0].tobytes()==ambient_frame(key,FRAMES).tobytes()
        assert len({im.tobytes() for im in seq})==FRAMES
    actual=set(BG.glob('*.png'))|set((BG/'portrait').glob('*.png'))|set(AMB.glob('*.png'))|set(BRAND.glob('G3_loading*.png'))
    assert actual==set(expected),sorted(str(k) for k in (actual^set(expected)))
    for f,s in expected.items():
        with Image.open(f) as im:
            im.load(); assert im.mode=='RGBA' and im.size==s,(f, im.mode,im.size,s)
            rgba_=np.asarray(im); r,g,b,a=rgba_.transpose(2,0,1)
            assert a.max()>0,f
            if f.name.startswith('BG1') or f.name.startswith('compose_base'):
                magenta=(r>=235)&(b>=226)&(g<=45)&(a>16)
                assert not magenta.any(),f
            if f.name.startswith('compose_'):
                view='P' if f.parent.name=='portrait' else 'L'
                stats=metrics(im,view); statistics[(view,f.stem)]=stats
    print('PNG RGBA decoded:',len(expected),flush=True)
    for key,(reels,ring) in statistics.items():
        print('Luminance',key,reels,ring,flush=True)
        assert reels<ring,(key,reels,ring)
    if inspect_video:
        path=BG/'parallax_preview.mp4'
        info=json.loads(subprocess.check_output([binary('ffprobe'),'-v','error','-show_streams','-show_format','-of','json',str(path)]))
        kinds=sorted(s['codec_type'] for s in info['streams']); assert kinds==['audio','video'],kinds
        v=next(s for s in info['streams'] if s['codec_type']=='video')
        observed=(v['codec_name'],v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))
        assert observed==('h264',1280,720,'30/1',PREVIEW_FRAMES),observed
        assert abs(float(info['format']['duration'])-PREVIEW_FRAMES/30)<.06,info['format']['duration']
        frames=subprocess.check_output([binary('ffmpeg'),'-v','error','-i',str(path),'-vf','scale=160:90','-pix_fmt','rgb24','-f','rawvideo','-'])
        buf=np.frombuffer(frames,dtype='uint8').reshape(-1,90,160,3).astype('float32')
        assert len(buf)==PREVIEW_FRAMES
        lum=luma(buf); mean=lum.mean(axis=(1,2)); step=np.abs(np.diff(mean))
        # Flash guard: count opposing swings of the frame mean larger than 10% within any 1 s window.
        swings=[i for i in range(1,len(mean)-1) if (mean[i]-mean[i-1])*(mean[i+1]-mean[i])<0 and abs(mean[i]-mean[i-1])>.1*max(mean[i],mean[i-1])]
        worst=max((sum(1 for j in swings if i<=j<i+30) for i in range(len(mean))),default=0)
        print('Video:',observed,'max average luma step:',round(float(step.max()),3),'flash swings per second (max):',worst,flush=True)
        assert step.max()<12 and worst<=3 and np.any(lum[20]!=lum[40]) and np.any(lum[230]!=lum[260])


def reviews(with_video=True):
    def thumb(file, box):
        with Image.open(file) as img:
            return ImageOps.contain(img.convert('RGB'),box,Image.Resampling.LANCZOS)

    sheet=Image.new('RGB',(1170,1536),'#191b23'); draw=ImageDraw.Draw(sheet)
    for i,name in enumerate(('base','bonus','bonus_stage3','G3_loading')):
        horiz=BG/f'compose_{name}.png' if i<3 else BRAND/'G3_loading.png'
        vert=BG/'portrait'/f'compose_{name}.png' if i<3 else BRAND/'G3_loading_portrait.png'
        y=384*i
        draw.text((14,y+8),name,fill='white')
        sheet.paste(thumb(horiz,(660,350)),(14,y+27))
        sheet.paste(thumb(vert,(210,350)),(695,y+27))
        if i<3:
            near=BG/(['BG1c','BG2c','BG2b'][i]+'.png')
            with Image.open(near) as src:
                cut=ImageOps.contain(src,(235,170),Image.Resampling.LANCZOS)
            sheet.paste(cut,(910,y+27),cut)
            draw.text((910,y+170),near.stem,fill='white')
            prop=BG/(['BG1d','BG2a','BG2e'][i]+'.png')
            with Image.open(prop) as src:
                cut=ImageOps.contain(src,(235,170),Image.Resampling.LANCZOS)
            sheet.paste(cut,(910,y+193),cut)
            draw.text((910,y+336),prop.stem,fill='white')
        else:
            for j,n in enumerate(('G3_loading_glow','G3_loading_portrait_glow')):
                target=BRAND/f'{n}.png'
                with Image.open(target) as src:
                    cut=ImageOps.contain(src,(235,170),Image.Resampling.LANCZOS)
                sheet.paste(cut,(910,y+27+166*j),cut)
    sheet.save(BG/'phase5_review.jpg',quality=91)
    if not with_video: return
    sheet=Image.new('RGB',(1296,520),'#191b23'); draw=ImageDraw.Draw(sheet)
    for i,t in enumerate((1.5,3.4,3.95,4.25,4.6,7.5)):
        png=subprocess.check_output([binary('ffmpeg'),'-v','error','-ss',str(t),'-i',str(BG/'parallax_preview.mp4'),'-frames:v','1','-vf','scale=416:234','-f','image2pipe','-c:v','png','-'])
        with Image.open(io.BytesIO(png)) as frame:
            x=i%3*432+8; y=i//3*254+12
            sheet.paste(frame,(x,y+13)); draw.text((x,y),f'{t:.2f}s',fill='white')
    sheet.save(BG/'parallax_review.jpg',quality=91)


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--stills-only',action='store_true'); p.add_argument('--verify-only',action='store_true'); args=p.parse_args()
    if args.verify_only:
        verify(inspect_video=not args.stills_only); return
    frame=gate(); fx=ambient(); loading(); landscape=board_l=None
    for view,s in SIZE.items():
        f=layers(view); ui=board(view,frame)
        if view=='L': landscape,board_l=f,ui
        for name in SCENES:
            pack=pack_scene(f,name,s)
            bg=scene_frame(pack,fx,name,ui,1.30,0,True)
            comp=Image.alpha_composite(bg,ui)
            target=BG/('portrait' if view=='P' else '')/f'compose_{name}.png'
            comp.save(target,compress_level=5)
            print(view,name,'background',metrics(bg,view),'composite',metrics(comp,view),flush=True)
    if not args.stills_only:
        assert landscape is not None and board_l is not None
        video(landscape,fx,board_l)
    verify(fx, inspect_video=not args.stills_only)
    reviews(with_video=not args.stills_only)


if __name__=='__main__':
    main()
