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
# Fractional coordinates on the single coherent hall plate (BG1coherent_<view>).
# VAULT: ceiling ribs plus the two near interior columns framing the apse.
# SHELF: side bookshelves and the wall banners, each a near pair and a far pair.
# TABLE: judges table, cloth and both cauldrons. CANDLE_STAND: the two edge stands.
VAULT = {
 'L': [[(0,0),(1,0),(1,.225),(.735,.065),(.645,.028),(.5,.012),(.355,.028),(.265,.065),(0,.225)],
       [(.258,0),(.293,0),(.293,.76),(.258,.76)],[(.707,0),(.742,0),(.742,.76),(.707,.76)]],
 'P': [[(0,0),(1,0),(1,.115),(.77,.045),(.64,.02),(.5,.01),(.36,.02),(.23,.045),(0,.115)],
       [(.228,0),(.277,0),(.277,.46),(.228,.46)],[(.723,0),(.772,0),(.772,.46),(.723,.46)]]}
SHELF = {
 'L': [[(.127,.182),(.283,.182),(.283,.80),(.127,.80)],[(.293,.30),(.357,.30),(.357,.755),(.293,.755)],
       [(.113,.02),(.218,.02),(.218,.51),(.113,.51)],[(.285,.295),(.358,.295),(.358,.52),(.285,.52)],
       [(.717,.182),(.873,.182),(.873,.80),(.717,.80)],[(.643,.30),(.707,.30),(.707,.755),(.643,.755)],
       [(.782,.02),(.887,.02),(.887,.51),(.782,.51)],[(.642,.295),(.715,.295),(.715,.52),(.642,.52)]],
 'P': [[(0,.26),(.187,.26),(.187,.70),(0,.70)],[(.238,.37),(.33,.37),(.33,.665),(.238,.665)],
       [(0,.03),(.135,.03),(.135,.44),(0,.44)],[(.238,.165),(.33,.165),(.33,.44),(.238,.44)],
       [(.813,.26),(1,.26),(1,.70),(.813,.70)],[(.67,.37),(.762,.37),(.762,.665),(.67,.665)],
       [(.865,.03),(1,.03),(1,.44),(.865,.44)],[(.67,.165),(.762,.165),(.762,.44),(.67,.44)]]}
TABLE = {'L': [[(.127,.735),(.878,.735),(.878,1),(.127,1)]], 'P': [[(0,.70),(1,.70),(1,.905),(0,.905)]]}
CANDLE_STAND = {
 'L': [[(0,.50),(.077,.50),(.077,1),(0,1)],[(.923,.50),(1,.50),(1,1),(.923,1)]],
 'P': [[(0,.68),(.09,.68),(.09,1),(0,1)],[(.91,.68),(1,.68),(1,1),(.91,1)]]}
# Flame cores at the tips of the two edge candle stands, for cauldron/table glow
# and the matching particle overlay in scene_frame.
CANDLE_FLAME = {'L': [(.045,.566),(.955,.566)], 'P': [(.0495,.716),(.951,.716)]}
# Base scene drift amplitudes (1x-canvas px); shallower than the bonus swamp
# because the new coherent hall plate has thin column/banner strips to feather.
AMPLITUDE = {'base': (1,2,3,5,7)}
TREES = {
 'L': [[(0,0),(.405,0),(.38,.19),(.295,.235),(.456,.38),(.414,.59),(.322,.77),(.405,1),(0,1)],[(1,0),(.643,0),(.678,.25),(.676,.53),(.749,.66),(.654,.925),(.665,1),(1,1)]],
 'P': [[(0,0),(.53,0),(.422,.135),(.293,.155),(.242,.203),(.457,.265),(.351,.329),(.21,.365),(.145,.56),(.238,.715),(.435,.80),(.275,.866),(0,.89)],[(1,0),(.606,0),(.654,.157),(.797,.24),(.90,.41),(.821,.60),(.708,.754),(.609,.81),(.754,.881),(.593,1),(1,1)]]}
TRUNKS = {
 'L': [[(0,0),(.20,0),(.157,.17),(.123,.29),(.104,.48),(.09,.66),(.133,.84),(.325,1),(0,1)],[(1,0),(.785,0),(.82,.24),(.925,.57),(.856,.739),(.69,.933),(.697,1),(1,1)]],
 'P': [[(0,0),(.16,0),(.095,.18),(.055,.41),(.125,.647),(.325,.783),(.215,.826),(0,.86)],[(1,0),(.847,0),(.934,.232),(.971,.42),(.936,.583),(.795,.725),(.684,.793),(.8,.82),(.66,.972),(.61,1),(1,1)]]}
TOWERS = {
 'L': [[(.533,.19),(.550,.118),(.567,.19),(.572,.17),(.582,.07),(.597,.164),(.605,.18),(.62,.121),(.632,.228),(.616,.276),(.611,.364),(.64,.445),(.64,.59),(.507,.60),(.515,.45),(.547,.366),(.559,.296)]],
 'P': [[(.558,.12),(.589,.148),(.658,.152),(.684,.205),(.658,.248),(.682,.281),(.715,.326),(.714,.443),(.49,.467),(.483,.362),(.548,.324),(.56,.257),(.535,.192),(.566,.167)]]}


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


def decompose(view):
    # The swamp plate only; the hall is now built in decompose_hall from a
    # single coherent camera, never mixed with this plate.
    original=raw('BG2plate_'+view)
    s=original.size; rgb=field(original.convert('RGB')); lum=luma(rgb); yy,xx=coords(s)
    envelope=mask(s,TREES[view],4.7)
    core=mask(s,TRUNKS[view],6.5)
    far=smooth(yy,.43,.69) if view=='L' else smooth(yy,.40,.61)
    near=envelope*np.maximum(core*.92,(1-smooth(lum,.105,.27))*.95+far*.17)
    near=np.clip(near,0,1)
    protect=mask(s,TOWERS[view],2.65)
    tower=protect*np.maximum(1-smooth(lum,.225,.46),smooth(rgb[...,0]-rgb[...,2],.075,.23))
    alpha=np.maximum(tower,smooth(yy,.42,.645) if view=='L' else smooth(yy,.30,.51))
    filled=pull_fill(rgb,near)
    behind=smooth(near,.24,.85)[...,None]
    back=rgb*(1-behind)+filled*behind
    # Do not leave half-transparent copied tree shapes in the keyed sky behind the moving tree.
    alpha*=1-smooth(near,.16,.69)*(1-far)
    b=apply_alpha(tone(back,s,well=.30),alpha)
    c=apply_alpha(tone(rgb,s,well=.30),near)
    return output(b,SIZE[view]),output(c,SIZE[view])


def decompose_hall(view):
    # One camera, five depth cuts: far wall+windows (a, full backdrop), vault
    # and near columns (b), side bookshelves and banners (c), judges table and
    # cauldrons (d), the two edge candle stands (e). Never mixes in any other take.
    original=raw('BG1coherent_'+view)
    s=original.size; rgb=field(original.convert('RGB'))
    m_vault=mask(s,VAULT[view],3.2)
    m_shelf=mask(s,SHELF[view],3.4)
    m_table=mask(s,TABLE[view],3.0)
    m_candle=mask(s,CANDLE_STAND[view],3.0)
    occluded=np.clip(m_vault+m_shelf+m_table+m_candle,0,1)
    filled=pull_fill(rgb,occluded)
    behind=smooth(occluded,.22,.80)[...,None]
    back=rgb*(1-behind)+filled*behind
    a=output(image(tone(back,s,well=.52)),SIZE[view])
    graded=tone(rgb,s,exposure=.91,well=.20)
    b=output(apply_alpha(graded,m_vault),SIZE[view])
    c=output(apply_alpha(graded,m_shelf),SIZE[view])
    d=output(apply_alpha(graded,m_table),SIZE[view])
    e=output(apply_alpha(graded,m_candle),SIZE[view])
    return a,b,c,d,e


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
# Center of the three-window group on the coherent hall plate, for its glow mask.
WINDOW_SITE = {'L': (.495,.385), 'P': (.515,.21)}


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


def props(view):
    # The swamp lily pond and the pair of reed clumps, cut from their own
    # earlier isolated takes; unrelated to the hall, untouched by this fix.
    w,h=SIZE[view]; s=(w,h); p=view=='P'
    lilies=cutout('BG2d_L',(228,119,1168,657),.115,True)
    reeds=cutout('BG2e_P',(88,85,720,1124),.153)
    pond=placed(lilies,s,w*(.78 if p else .47),h*(.243 if p else .289),w*(.106 if p else .258),h*(.794 if p else .787),.72,.85)
    reed=placed(reeds,s,w*(.30 if p else .23),h*(.31 if p else .45),w*(-.05 if p else -.048),h*(.727 if p else .576),.70,.93)
    reed.alpha_composite(placed(reeds,s,w*(.28 if p else .22),h*(.265 if p else .38),w*(.806 if p else .829),h*(.757 if p else .654),.60,.79,True))
    return pond,reed


def layers(view):
    s=SIZE[view]; f={}; p=view=='P'
    f['BG1a'],f['BG1b'],f['BG1c'],f['BG1d'],f['BG1e']=decompose_hall(view)
    f['BG2b'],f['BG2c']=decompose(view)
    inputs={'BG2a':moon_sky(view),'BG2-red':raw('BG2red_'+view)}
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
    f['BG2d'],f['BG2e']=props(view)
    window=local(s,[WINDOW_SITE[view]],.123 if not p else .16,.166 if not p else .106)
    f['BG1a_glow']=glow(f['BG1a'],(126,241,196),window,style='bright',gain=.42,blur=12)
    f['BG1b_glow']=glow(f['BG1b'],(190,210,255),style='bright',gain=.30,blur=9)
    f['BG1c_glow']=glow(f['BG1c'],(255,205,120),style='warm',gain=.55,blur=8)
    cauldrons=[(.222,.797),(.776,.794)] if not p else [(.195,.752),(.805,.750)]
    lightmask=local(s,cauldrons,.052 if not p else .046,.060 if not p else .044)
    tabletop=glow(f['BG1d'],(95,255,165),lightmask,style='green',gain=2.3)
    wax=[(.28,.86),(.72,.86)] if not p else [(.25,.80),(.75,.80)]
    tabletop.alpha_composite(glow(f['BG1d'],(255,185,95),local(s,wax,.021,.034),gain=1.3,blur=5))
    f['BG1d_glow']=tabletop
    f['BG1e_glow']=glow(f['BG1e'],(255,188,103),local(s,CANDLE_FLAME[view],.035,.085),gain=1.0)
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


def rain_toad(draw,x,y,r,u,a,scale=1):
    # Backlit falling silhouette: eyes above a squat body, limbs at different heights.
    a=int(a); c=(23,15,25,a); rim=(201,126,144,int(a*.80)); width=max(1,round(r/scale*.26)*scale)
    draw.line((x-r*.62,y+r*.29,x-r*1.22,y-r*.12,x-r*1.47,y-r*.53),fill=rim,width=width)
    draw.line((x+r*.59,y+r*.33,x+r*1.19,y-r*.09,x+r*1.41,y-r*.48),fill=c,width=width+scale)
    for side in (-1,1):
        sx=x+side*r
        draw.ellipse((sx-r*.36,y+r*.34,sx+r*.36,y+r*.86),fill=c,outline=rim,width=scale)
        tx=x+side*r*1.33; ty=y+r*(1.00+.14*u*side)
        draw.line((sx,y+r*.72,tx,ty),fill=rim,width=width)
        for j in (0,1,2):
            draw.line((tx,ty,tx+side*r*(.32+j*.08),ty+r*(.22-j*.22)),fill=rim,width=scale)
    draw.ellipse((x-r*.84,y-r*.64,x+r*.84,y+r*.84),fill=c,outline=rim,width=scale)
    for side in (-1,1):
        X=x+side*r*.50
        draw.ellipse((X-r*.29,y-r*.91,X+r*.29,y-r*.38),fill=c,outline=rim,width=scale)
    draw.arc((x-r*.53,y-r*.40,x+r*.53,y+r*.17),4,165,fill=rim,width=scale)


def ambient_frame(key,i,scale=1):
    _,(w,h),_=FX[key]; w,h=w*scale,h*scale; s=(w,h)
    t=i/FRAMES; z=t*math.tau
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
                rain_toad(d,X*w*2,Y*h*2,(5.6+8.3*r)*scale,math.sin(Z),245*a,scale)
                continue
            a*=float(smooth(X,.0,.09)*(1-smooth(X,.91,1))*smooth(Y,.0,.07)*(1-smooth(Y,.92,1)))
            X*=w*2; Y*=h*2
            R=(.55+r*1.75 if key=='AMB1' else 1.1+r*2.06)*scale
            C=(238,201,139) if key=='AMB1' else (202,255,121)
            d.ellipse((X-R,Y-R,X+R,Y+R),C+(round(a*(105 if key=='AMB1' else 246)),))
        im=im.resize(s,Image.Resampling.LANCZOS)
        if key=='AMB2':
            aura=Image.new('RGBA',s,(156,226,68)); aura.putalpha(im.getchannel('A').filter(ImageFilter.GaussianBlur(2.45*scale)).point([min(255,v*2) for v in range(256)]))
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


def ambient_atlas(key, scale=1):
    name,(w,h),blend = FX[key]; w,h = w*scale,h*scale
    frames = [ambient_frame(key,i,scale) for i in range(FRAMES)]
    assert frames[0].tobytes() == ambient_frame(key,FRAMES,scale).tobytes()
    assert len({im.tobytes() for im in frames}) == FRAMES
    sheet = blank((w*4,h*6))
    assert max(sheet.size) <= 4096
    for i,im in enumerate(frames): sheet.paste(im,(i%4*w,i//4*h))
    suffix = '_2x' if scale == 2 else ''
    file=f'{key}_{name}{suffix}.png'; sheet.save(AMB/file)
    meta={'texture':file,'frameSize':[w,h],'columns':4,'rows':6,'frameCount':FRAMES,'fps':FPS,
          'loop':True,'duration':FRAMES/FPS,'blendMode':blend,'frameOrder':'left-to-right, top-to-bottom',
          'tileX':key=='AMB5','seed':SEED+int(key[-1]),'emissive':key in ('AMB2','AMB3','AMB4')}
    if key in ('AMB2','AMB3'):
        out=blank(sheet.size)
        for i,im in enumerate(frames):
            cell=Image.new('RGBA',(w,h),(183,255,101) if key=='AMB2' else (255,163,72))
            cell.putalpha(im.getchannel('A').filter(ImageFilter.GaussianBlur(1.9*scale)))
            out.paste(cell,(i%4*w,i//4*h))
        file=f'{key}_{name}_glow{suffix}.png'; out.save(AMB/file)
        meta['glowTexture']=file; meta['glowBlendMode']='add'
    return frames,meta


def ambient():
    AMB.mkdir(exist_ok=True); images={}; meta={}
    for key in FX:
        images[key],meta[key] = ambient_atlas(key,scale=1)
        _,meta[key]['scale2x'] = ambient_atlas(key,scale=2)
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


def board(view, frame, grid='board_mockup_grid.png'):
    size=SIZE[view]; x,y,w,h=RECT[view]; layer=blank(size)
    layer.alpha_composite(frame,(x-80,y-229))
    with Image.open(CIT/'board-throne_1.webp') as im:
        king=ImageOps.contain(rgba(im),(120,111),Image.Resampling.LANCZOS)
    layer.alpha_composite(king,(x+(w-king.width)//2,y-23-king.height))
    grid_path=BG/grid if (BG/grid).is_file() else CIT/'symbols'/grid
    with Image.open(grid_path) as im:
        gridimg=rgba(im)
    # Make the stone cell substrate quieter without attenuating the bright symbol faces.
    rgb=field(gridimg); L=luma(rgb); lift=smooth(L,.13,.49)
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
    offsets=[(round(a*drift*math.sin(z)*w/1920),round(a*drift*.55*math.sin(z*2+.64)*h/1080)) for a in AMPLITUDE.get(scene,(2,4,7,11,16))]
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
        # Only the two edge candle stands remain; both drift with BG1e (index 4).
        dx,dy=offsets[4]
        for n,(x,y) in enumerate(CANDLE_FLAME['P' if p else 'L']):
            d=round(45*w/1920)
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
        high=item['scale2x']; w2,h2=high['frameSize']
        assert (w2,h2)==(2*w,2*h)
        assert all(high[k]==v for k,v in item.items() if k not in ('scale2x','frameSize','texture','glowTexture'))
        high_size=(w2*high['columns'],h2*high['rows']); assert max(high_size)<=4096
        for field in ('texture','glowTexture'):
            if field in item:
                assert high[field]==Path(item[field]).stem+'_2x.png'
                expected[AMB/high[field]]=high_size
        seq=fx[key] if fx is not None else [ambient_frame(key,i) for i in range(FRAMES)]
        assert seq[0].tobytes()==ambient_frame(key,FRAMES).tobytes()
        assert len({im.tobytes() for im in seq})==FRAMES
    # The 2x masters (build_2x.py) and the Hex Hour 4-book board grid (video only) live
    # alongside the 1x files with their own naming; exclude them from this 1x set check.
    def is_1x(p):
        return not p.name.endswith('_2x.png') and p.name != 'board_grid_hexhour.png'
    actual=set(filter(is_1x,BG.glob('*.png')))|set(filter(is_1x,(BG/'portrait').glob('*.png')))|set(AMB.glob('*.png'))|set(filter(is_1x,BRAND.glob('G3_loading*.png')))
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
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--stills-only',action='store_true'); p.add_argument('--verify-only',action='store_true')
    p.add_argument('--ambient-only',action='store_true',help='rebuild 1x and 2x ambient atlases and metadata only'); args=p.parse_args()
    if args.ambient_only:
        ambient(); return
    if args.verify_only:
        verify(inspect_video=not args.stills_only); return
    frame=gate(); fx=ambient(); loading(); landscape=board_l=board_video=None
    for view,s in SIZE.items():
        f=layers(view); ui=board(view,frame)
        if view=='L':
            landscape,board_l=f,ui
            # Hex Hour preview only: a 4-Hexbook board grid (the game design triggers Hex
            # Hour on the 4th Hexbook), used for the whole base section of parallax_preview.mp4.
            # The still compose_*.png frames keep the original 2-Hexbook board_mockup_grid.png.
            board_video=board(view,frame,grid='board_grid_hexhour.png')
        for name in SCENES:
            pack=pack_scene(f,name,s)
            bg=scene_frame(pack,fx,name,ui,1.30,0,True)
            comp=Image.alpha_composite(bg,ui)
            target=BG/('portrait' if view=='P' else '')/f'compose_{name}.png'
            comp.save(target,compress_level=5)
            print(view,name,'background',metrics(bg,view),'composite',metrics(comp,view),flush=True)
    if not args.stills_only:
        assert landscape is not None and board_video is not None
        video(landscape,fx,board_video)
    verify(fx, inspect_video=not args.stills_only)
    reviews(with_video=not args.stills_only)


if __name__=='__main__':
    main()
