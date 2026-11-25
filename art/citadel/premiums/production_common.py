"""Deterministic 1024px cutout rigs and offline symbol previews. No input writes."""
import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from psd_tools import PSDImage
from psd_tools.api.layers import Group, PixelLayer
from psd_tools.constants import BlendMode

from finish_premiums import AA, CIT, HERE, MATERIALS, PICKS, RAW, aperture_mask, frame_svg, place, raster

N = 1024
MATTE = (12, 20, 27)
FPS = 30
LENGTH = {'idle': 90, 'max_win': 60}
Y, X = np.mgrid[:N, :N].astype(np.float32)
PIL_AFFINE = Image.Transform.AFFINE
BIC = Image.Resampling.BICUBIC
# Screen coordinates on the approved 1024 canvases; fingers stay attached to the grabbed prop.
CUTS = {
    'H2': [(139,412),(140,350),(162,318),(204,274),(219,212),(269,129),(407,120),(440,185),(448,281),(466,349),(477,371),(478,465),(483,493),(504,541),(516,589),(535,611),(560,634),(549,660),(544,705),(513,712),(487,681),(453,653),(425,628),(398,649),(356,674),(325,679),(327,703),(320,736),(273,745),(245,725),(236,684),(222,676),(177,658),(160,613),(148,556),(141,513)],
    'H3': [(1023,1030),(652,1030),(649,858),(645,742),(627,710),(607,692),(612,644),(601,613),(570,627),(552,649),(520,634),(524,596),(539,565),(546,535),(558,509),(568,479),(594,463),(619,445),(645,426),(695,422),(726,432),(747,424),(728,403),(757,370),(780,352),(819,333),(846,320),(883,318),(911,341),(932,367),(953,381),(1023,367)],
    'H5': [(241,240),(246,221),(263,202),(287,196),(300,180),(326,166),(339,142),(394,127),(433,98),(461,85),(530,88),(558,108),(605,130),(641,145),(677,157),(714,172),(742,199),(775,204),(792,222),(794,246),(782,259),(749,267),(711,271),(665,279),(629,273),(594,275),(557,269),(522,280),(480,274),(422,274),(380,274),(345,282),(302,276),(266,277),(247,260)],
}
LABEL = {'H2':'Cubo, llamas y agarre','H3':'Silla y mano de contacto','H4':'Barba y colonia de hongos','H5':'Nube de lluvia'}
WINDOWS = [(365,548,5,8),(476,564,7,9),(561,585,6,7),(382,653,7,10),(490,648,8,10),(518,692,8,9),(488,695,5,7),(395,557,9,4),(531,502,9,5)]
EYES3 = [(382,329,12,7),(482,346,10,7),(800,596,13,9),(878,601,11,8)]
EYES5 = [((458,390,533,419),[(475,405,405),(483,400,409),(490,398,409.5),(498,397,409),(507,397.8,408.5),(515,400,407.9),(522,404,407),(526,407,407)]), ((555,390,616,418),[(563,405,405),(568,400,408.5),(577,398,409.5),(585,397.5,409.3),(596,399.3,408.2),(603,403,406.8),(607,406.5,406.5)])]


def smooth(x):
    x = np.clip(x, 0, 1)
    return x*x*(3-2*x)


def s(x):
    x = max(0., min(1., x))
    return x*x*(3-2*x)


def ease_out(x):
    return 1-(1-max(0., min(1., x)))**3


def ease_out_back(t):
    z=t-1
    return 1+2.45*z**3+1.45*z**2


def chair_motion(i):
    # (horizontal translation, vertical lift, rotation, X/Y squash), in screen coordinates.
    # A midpoint pivot keeps the entire brow visible at 28 degrees, rather than
    # swinging it out of the lancet and compensating with a large sideways jump.
    keys=[(0,(0,0,0,1,1)),(5,(2,12,-3,1.035,.965)),(12,(-8,-62,-3,.99,1.03)),
          (17,(-32,-50,19,.98,1.01)),(20,(-54,-49,28,.99,1)),(22,(-54,-49,28,.99,1)),
          (25,(-27,-25,20,1.02,.98)),(29,(1,4,0,1.12,.85)),(31,(1,4,0,1.12,.85)),
          (35,(-3,-18,-5,.985,1.032)),(41,(1,4,2,1.015,.987)),(49,(0,0,0,1,1)),(59,(0,0,0,1,1))]
    for (a,u),(b,v) in zip(keys,keys[1:]):
        if i<=b:
            t=(i-a)/(b-a)
            t=ease_out(t) if b in (12,20,35) else t*t*t if b==29 else s(t)
            dx,dy,angle,sx,sy=[x+(y-x)*t for x,y in zip(u,v)]
            return dict(dx=dx,dy=dy,angle=angle,sx=sx,sy=sy,pivot=(785,607 if i<25 else 607+258*s((i-25)/4)))
    raise ValueError(i)


def bucket_motion(i):
    if 5<i<=14:
        # Evaluate the Back curve through its first peak, then freeze it for two frames.
        t=(i-5)/9*(1-2*1.45/(3*2.45))
        return -.18+1.18*ease_out_back(t)
    return curves(i,[(0,0),(5,-.18),(14,1.062),(15,1.062),(21,.83),(25,.92),(35,.40),(43,-.065),(49,.026),(55,0),(59,0)])


def curves(i, keys):
    for (a,v), (b,w) in zip(keys, keys[1:]):
        if i <= b:
            f = (i-a)/(b-a)
            return v+(w-v)*(ease_out(f) if b in (14, 34) else s(f))
    return keys[-1][1]


def gauss(cx, cy, sx, sy):
    return np.exp(-.5*(((X-cx)/sx)**2+((Y-cy)/sy)**2))


def rgba(rgb, alpha):
    alpha = np.asarray(alpha, dtype=np.uint8)
    out = np.empty((N,N,4), np.uint8)
    out[:,:,:3] = rgb
    out[:,:,3] = alpha
    out[alpha == 0,:3] = 0
    return Image.fromarray(out)


def mask_polygon(points, feather=3):
    mask = Image.new('L',(N,N)); ImageDraw.Draw(mask).polygon(points,fill=255)
    return mask.filter(ImageFilter.GaussianBlur(feather))


def colorize(amount, color, clip=None):
    if clip is not None:
        amount = amount*clip
    return rgba(color, np.rint(np.clip(amount,0,1)*255))


def matte(im, size=512):
    return Image.alpha_composite(Image.new('RGBA', im.size, (*MATTE,255)),im).convert('RGB').resize((size,size),AA)


def sample(rgb, x, y):
    # Bilinear on straight RGB with independently fixed aperture alpha, avoiding fringe drag.
    x = np.clip(x,0,N-1); y = np.clip(y,0,N-1)
    ix=x.astype(np.int32); iy=y.astype(np.int32)
    jx=np.minimum(ix+1,N-1); jy=np.minimum(iy+1,N-1)
    dx=(x-ix).astype(np.float32)[...,None]; dy=(y-iy).astype(np.float32)[...,None]
    return np.rint((rgb[iy,ix]*(1-dx)+rgb[iy,jx]*dx)*(1-dy)+(rgb[jy,ix]*(1-dx)+rgb[jy,jx]*dx)*dy).astype(np.uint8)


def inpaint(rgb, mask, valid, seed):
    # Coarse-to-fine harmonic continuation. Trusted pixels exclude the antialiased edge
    # and the unpainted space outside the source crop. Add restrained high-frequency grain.
    known = valid & (mask == 0)
    weight = known.astype(np.float32)
    levels = (16,32,64,128,256,512,1024)
    plate = []
    for ch in range(3):
        chan = rgb[:,:,ch].astype(np.float32)
        weighted = Image.fromarray(chan*weight); kw = Image.fromarray(weight)
        z = None
        for n in levels:
            norm = np.asarray(kw.resize((n,n),Image.Resampling.BOX))
            value = np.asarray(weighted.resize((n,n),Image.Resampling.BOX))/np.maximum(norm,1e-4)
            fix = norm > .035
            if z is None:
                z = np.full((n,n),np.median(chan[known]),np.float32)
            else:
                z = np.array(Image.fromarray(z).resize((n,n),Image.Resampling.BILINEAR))
            for _ in range(36 if n <= 128 else 15):
                p = np.pad(z,1,mode='edge')
                z = np.where(fix,value,(p[:-2,1:-1]+p[2:,1:-1]+p[1:-1,:-2]+p[1:-1,2:])*.25)
        plate.append(z)
    rr = np.random.default_rng(seed)
    fine = rr.normal(0,1.05,(N,N)).astype(np.float32)
    return np.clip(np.rint(np.stack(plate,axis=2)+fine[:,:,None]),0,255).astype(np.uint8)


def transformed(im, dx=0.,dy=0.,sx=1.,sy=1.,angle=0,pivot=(512,512)):
    a = math.radians(angle); c=math.cos(a); t=math.sin(a)
    u,v=pivot; x=u+dx; y=v+dy
    aa,bb,dd,ee=c/sx,t/sx,-t/sy,c/sy
    return im.transform((N,N),PIL_AFFINE,(aa,bb,u-aa*x-bb*y,dd,ee,v-dd*x-ee*y),BIC)


def track(x,y,pose):
    ox,oy=pose['pivot']; a=math.radians(pose.get('angle',0)); c=math.cos(a); s=math.sin(a)
    x,y=(x-ox)*pose['sx'],(y-oy)*pose['sy']
    return ox+pose['dx']+c*x-s*y,oy+pose['dy']+s*x+c*y


def eyes_patch(rgb, amount):
    out=Image.new('RGBA',(N,N))
    for (l,t,r,b), knots in EYES5:
        x=np.arange(l,r)[None,:]; y=np.arange(t,b)[:,None]; k=np.asarray(knots)
        u=np.interp(x,k[:,0],k[:,1]); d=np.interp(x,k[:,0],k[:,2]); gap=d-u
        seam=u+gap*.78; u2=u+(seam-u)*amount; d2=d+(seam-d)*amount
        top=u-8; bot=d+6
        upper=top+(y-top)/np.maximum(u2-top,.01)*(u-top-.5*amount)
        lower=bot-(bot-y)/np.maximum(bot-d2,.01)*(bot-d-.5*amount)
        mid=u+(y-u2)/np.maximum(d2-u2,.001)*gap
        sy=np.where(y<=u2,upper,np.where(y>=d2,lower,mid))
        sy=np.where((y>top)&(y<bot),sy,y)
        color=sample(rgb,np.broadcast_to(x,sy.shape),sy)
        contact=np.exp(-((y-seam)/.73)**2)*s((amount-.8)/.2)*smooth(gap/3)
        color=np.rint(color*(1-.43*contact[...,None])).astype(np.uint8)
        alpha=smooth((x-k[0,0])/3)*smooth((k[-1,0]-x)/3)*smooth((y-top)/3)*smooth((bot-y)/3)
        out.paste(Image.fromarray(np.dstack((color,np.rint(alpha*255).astype(np.uint8)))),(l,t))
    return out


def put(parent, name, im, blend=None):
    box=im.getchannel('A').getbbox()
    assert box, name
    result=PixelLayer.frompil(im.crop(box),parent,name=name,left=box[0],top=box[1])
    if blend is not None:
        result.blend_mode=blend
    return result


class Rig:
    def __init__(self, hid):
        self.id=hid
        self.name,take,zoom,focus=PICKS[hid]
        self.stem=f'{hid}_{self.name}'
        self.out=HERE/f'{hid}-production'; self.out.mkdir(exist_ok=True)
        self.source=HERE/f'{self.stem}.png'
        self.approved=Image.open(self.source).convert('RGBA')
        svg=(CIT/'lily-frame.svg').read_text()
        self.ap=aperture_mask(svg)
        self.apa=np.asarray(self.ap); self.apf=self.apa.astype(np.float32)/255
        self.frame=raster(frame_svg(svg,MATERIALS[hid]))
        self.portrait=place(Image.open(RAW/f'{hid}_{take}.png').convert('RGBA'),zoom,focus,self.ap)
        assert np.array_equal(np.asarray(Image.alpha_composite(self.portrait,self.frame)),np.asarray(self.approved)), hid
        self.rgb=np.asarray(self.portrait)[:,:,:3].copy()
        # Extend the paint beyond SVG clipping so rotated cropped parts have no hard canvas-edge seam.
        self.rgb=np.pad(self.rgb[72:904,96:928],((72,120),(96,96),(0,0)),mode='edge' if hid=='H3' else 'reflect')
        if hid=='H4':
            a=smooth((1-(((X-480)/275)**2+((Y-656)/305)**2)**.5)/.30)
            a*=smooth((Y-422)/91)
            self.mask=Image.fromarray(np.rint(a*255).astype(np.uint8))
        else:
            self.mask=mask_polygon(CUTS[hid], {'H2':5,'H3':5,'H5':8}[hid])
        self.m=np.asarray(self.mask)
        # Runtime part and separate clean plate (beard is a texture warp, not a rigid part).
        self.part=rgba(self.rgb,self.m)
        self.clean=None
        hidden_plate_path=self.out/'_hidden_plate.npy'
        hidden_alpha_path=self.out/'_hidden_alpha.npy'
        if hidden_plate_path.exists() and hidden_alpha_path.exists():
            # Painted plate (art/_raw/v8/*_behind.png), registered to this exact portrait and
            # colour-matched, built by hidden_plates.py. Only ever shows through self.m, same
            # as the old procedural fill, so every downstream assert on the visible composite
            # (which never shows this region) is unaffected.
            painted=np.load(hidden_plate_path)
            self.clean=np.where((self.m>0)[...,None],painted,self.rgb).clip(0,255).astype(np.uint8)
        elif hid!='H4':
            valid=(X>=96)&(X<928)&(Y>=72)&(Y<904)
            self.clean=inpaint(self.rgb,self.m,valid,int(hid[1]))
            if hid=='H2':
                # Keep the maroon garment textured under the lifted wrists. Mirror a
                # neighboring fold in the torso rather than diffusing bright skin into it.
                cloth=sample(self.rgb,650+(586-X)*.55, Y+42).astype(np.float32)
                cloth*=np.array([.78,.75,.76],np.float32)
                knit=smooth((self.m.astype(np.float32)-30)/170)*smooth((Y-545)/145)*smooth((X-298)/121)*.86
                self.clean=np.rint(self.clean*(1-knit[...,None])+cloth*knit[...,None]).clip(0,255).astype(np.uint8)
            if hid=='H3':
                # Borrow real low-contrast cloth grain; never spread green eye pixels,
                # hand highlights or wood across the underpainting. Anchor top/right to
                # the night colors already behind the chair.
                fabric=sample(self.rgb,600+(680-X)*.26*np.sin(Y*.015),Y+36)
                fabric=Image.fromarray(fabric).filter(ImageFilter.GaussianBlur(2.4))
                grain=np.asarray(fabric).astype(np.float32)*.58+np.array([8,13,23])
                night=self.rgb[375:419,623:735].mean(axis=(0,1))
                mix=smooth((Y-505)/238)*(.45+.55*smooth((856-X)/232))
                plate=night*(1-mix[...,None])+grain*mix[...,None]
                outer=smooth((self.m.astype(np.float32)-45)/210)*(.48+.4*smooth((X-655)/210))
                self.clean=np.clip(np.rint(self.clean*(1-outer[...,None])+plate*outer[...,None]),0,255).astype(np.uint8)
            self.clean=np.where((self.m>0)[...,None],self.clean,self.rgb)
        self.h2_color=tuple(np.rint(np.median(self.rgb[305:389,245:350][self.rgb[305:389,245:350,0]>220],axis=0)).astype(int)) if hid=='H2' else (255,175,68)
        self.static=self.light_plates()
        self.breath_zone=smooth((Y-160)/150)*smooth((Y-190)/145)*smooth((900-Y)/30)
        if hid=='H5':
            self.breath_zone*=smooth((Y-503)/115)
        self.y_anchor=884
        rng=np.random.default_rng(401+int(hid[1]))
        self.seeds=rng.random((120,7))

    def light_plates(self):
        r,g,b = self.rgb.astype(np.float32).transpose(2,0,1)
        if self.id=='H2':
            local=gauss(308,337,91,110)
            heat=smooth((r-155)/95)*smooth((g-85)/120)*smooth((r-b-17)/95)*local
            return [('Corazon de llama',colorize(.50*heat+.13*gauss(310,360,72,55),self.h2_color,self.apf)),('Rebote ambar en la cara',colorize(.11*gauss(531,431,46,54)+.08*gauss(539,492,41,36),(255,151,64),self.apf))]
        if self.id=='H3':
            out=[]
            for name,pts in [('Ojos de Grimsby',EYES3[:2]),('Ojos de la silla',EYES3[2:])]:
                hot=sum(.56*gauss(x,y,sx,sy)+.15*gauss(x,y,sx*2,sy*2) for x,y,sx,sy in pts)
                out.append((name,colorize(hot,(94,255,73),self.apf)))
            return out
        if self.id=='H4':
            windows=sum(gauss(x,y,sx,sy) for x,y,sx,sy in WINDOWS)
            broad=sum(gauss(x,y,sx*2.35,sy*2.15) for x,y,sx,sy in WINDOWS)
            hot=windows*smooth((r-104)/93)*smooth((g-b+8)/72)
            out=[('Ventanas de hongo',colorize(.48*hot+.10*broad,(255,174,72),self.apf))]
            out.append(('Esporas tenues',colorize(sum(.24*gauss(x,y,2.7,2.7)+.07*gauss(x,y,8,8) for x,y in [(256,397),(278,357),(315,298),(371,475),(487,796),(471,777),(596,412)]),(255,208,109),self.apf)))
            return out
        hot=(gauss(677,447,28,95)+gauss(657,605,64,125)+gauss(278,680,59,90))*smooth((g-r-1)/85)*smooth((b-44)/110)
        return [('Perfil turquesa',colorize(.31*hot,(111,235,237),self.apf)),('Tinte electrico dormido',colorize(.105*gauss(506,234,107,40),(139,165,238),self.apf))]

    def beard_warp(self, rgb, amount):
        dx=X-487; dy=Y-641
        a=smooth((1-((dx/270)**2+(dy/308)**2)**.5)/.44)*smooth((Y-431)/92)
        x=487+dx/(1+amount*a)
        y=641+dy/(1+amount*a*.72)
        return sample(rgb,x,y)

    def body_breath(self,rgb,amount):
        if abs(amount)<1e-7:
            return rgb
        return sample(rgb,X,Y+(self.y_anchor-Y)*amount*self.breath_zone)

    def part_pose(self, p):
        if self.id=='H2':
            return dict(dx=24*p,dy=-82*p,sx=1+.025*p,sy=1-.015*p,angle=-7*p,pivot=(343,566))
        if self.id=='H3':
            return dict(dx=-102*p,dy=-59*p,sx=1-.10*p,sy=1+.03*p-.32*max(-p,0),angle=18.2*p,pivot=(820,869))
        return dict(dx=0,dy=-9*p,sx=1+.31*p,sy=1+.17*p,pivot=(514,210))

    def posed_paint(self,p,breath,blink,pose=None):
        if self.id=='H4':
            rgb=self.body_breath(self.rgb,breath)
            if abs(p)>1e-6:
                rgb=self.beard_warp(rgb,.15*p)
            return Image.fromarray(rgb)
        if abs(p)<1e-6:
            rgb=self.body_breath(self.rgb,breath)
            paint=Image.fromarray(rgb).convert('RGBA')
        else:
            # Fade the inpaint into untouched paint only where the original soft extraction ends.
            blend=smooth(self.m.astype(np.float32)/64)[...,None]
            rgb=np.rint(self.rgb*(1-blend)+self.clean*blend).astype(np.uint8)
            pose=self.part_pose(p) if pose is None else pose
            if self.id in ('H2','H3'):
                # Transfer the cuff offset to the underlying sleeve as a smooth pinned
                # displacement. The hand itself is part of the moving cut, not painted twice.
                joints=[(538,686,46,102),(283,727,43,100)] if self.id=='H2' else [(546,631,67,110)]
                tx=X.copy(); ty=Y.copy()
                for x,y,sx,sy in joints:
                    u,v=track(x,y,pose)
                    influence=gauss(u,v,sx,sy)*smooth((Y-(467 if self.id=='H2' else 426))/89)
                    if self.id=='H3': influence*=smooth((X-493)/70)
                    tx-=(u-x)*influence*.88; ty-=(v-y)*influence*.88
                rgb=sample(rgb,tx,ty)
            rgb=self.body_breath(rgb,breath)
            part=transformed(self.part,**pose)
            if self.id=='H5':
                a=np.asarray(part).copy(); dark=max(0,p)
                a[:,:,:3]=np.rint(a[:,:,:3]*(1-dark*np.array([.48,.40,.28])[None,None,:])).clip(0,255).astype(np.uint8)
                # Screen-right and left can spill down; preserve Gerald's hairline and face.
                protection=1-smooth((Y-264)/17)*smooth((X-375)/48)*smooth((660-X)/55)
                a[:,:,3]=np.rint(a[:,:,3]*protection).astype(np.uint8)
                part=Image.fromarray(a)
            paint=Image.fromarray(rgb).convert('RGBA'); paint.alpha_composite(part)
            # At the first/last subpixel, cross-fade any clean-plate residual rather than popping.
            if abs(p)<.115:
                orig=Image.fromarray(self.body_breath(self.rgb,breath)).convert('RGBA')
                paint=Image.blend(orig,paint,s(abs(p)/.115))
        if blink:
            paint.alpha_composite(eyes_patch(self.rgb,blink))
        return paint

    def effects(self, paint, idle, i, p, pose=None):
        # RGB light accumulation in the aperture before putting the immovable frame on top.
        arr=np.asarray(paint.convert('RGB')).astype(np.float32)
        pulse=math.sin(math.pi*i/(LENGTH['idle']-1))**2 if idle else 0
        flare=curves(i,[(0,0),(7,0),(14,1),(15,1),(23,.68),(34,.26),(53,0),(59,0)]) if not idle else 0
        if self.id=='H5' and not idle:
            flare=curves(i,[(0,0),(7,0),(14,1),(15,1),(23,.93),(34,.63),(53,0),(59,0)])
        def add(img, strength=1):
            if strength<=0: return
            a=np.asarray(img).astype(np.float32)
            arr[:]+=a[:,:,:3]*a[:,:,3,None]*(strength/255)
        def light(field, c):
            arr[:]+=np.clip(field,0,1)[...,None]*np.asarray(c,dtype=np.float32)
        if self.id=='H2':
            flicker=(.68+.32*math.sin(i*.72)**2)*(pulse*.53+flare*.75)
            glow=self.static[0][1]
            if not idle and p: glow=transformed(glow,**self.part_pose(p))
            add(glow,flicker); add(self.static[1][1],pulse*.44+flare*2.80)
            if flare:
                light(.27*flare*gauss(588,434,72,51)+.19*flare*gauss(625,493,65,53),(233,128,43))
        elif self.id=='H3':
            v=pulse*(.33+.19*math.sin(i*.15)**2)
            add(self.static[0][1],v+flare*1.23)
            chair_flare=curves(i,[(0,0),(11,0),(17,.65),(20,1),(22,1),(25,.68),(29,.30),(39,0),(59,0)]) if not idle else 0
            add(transformed(self.static[1][1],**pose) if pose else self.static[1][1],v+chair_flare*2.0)
            if chair_flare and pose:
                eyes=[track(x,y,pose) for x,y,*_ in EYES3[2:]]
                for x,y in eyes:
                    light(chair_flare*(.19*gauss(x,y,34,26)+.23*gauss(x,y,13,10)),(107,249,82))
                self.particles(arr,i,[(381,333),(480,347),*eyes],(126,255,120),35,'magic')
        elif self.id=='H4':
            if p:
                warped=self.beard_warp(np.repeat(np.asarray(self.static[0][1])[:,:,3,None],3,axis=2),.15*p)[:,:,0]
                add(rgba((255,174,72),warped),.39*pulse+2.32*flare)
            else:
                add(self.static[0][1],.39*pulse+2.32*flare)
            add(self.static[1][1],.32*pulse)
            if flare:
                light(.30*flare*(gauss(408,590,101,83)+gauss(501,541,75,71)),(184,83,26))
                self.particles(arr,i,[(460,515),(370,583),(531,588),(500,655),(335,482),(584,503)],(255,211,112),92,'spore')
        else:
            add(self.static[0][1],.35*pulse+.35*flare); add(self.static[1][1],.50*pulse)
            self.rain(arr,i,pulse,flare)
            if not idle:
                # Exactly two local events; each decays once, with no repeated strobe.
                for start, flip in [(15,False),(33,True)]:
                    if start<=i<=start+3:
                        self.bolt(arr, (1,.70,.24,.08)[i-start],flip)
        return Image.fromarray(np.rint(np.clip(arr,0,255)).astype(np.uint8))

    def fire_plume(self, i, p):
        power=curves(i,[(0,0),(7,0),(10,.21),(14,1),(15,1),(19,.80),(24,.51),(33,.18),(40,0),(59,0)])
        if not power:
            return Image.new('RGBA',(N,N))
        pose=self.part_pose(p)
        ash=np.zeros((N,N),np.float32); heat=ash.copy(); core=ash.copy()
        for j in range(12):
            a=self.seeds[j]
            # The extra flame tongues have a 105 px nominal reach, up to 315 px at impact.
            footx,foot=track(202+19*j,423-(j%3)*11,pose)
            height=(86+26*a[0])*(1+2*power)
            u=(foot-Y)/height
            branch=np.sin(u*(5.8+a[2]*2)+j*.79+i*.37)
            center=footx+(a[1]-.70)*(93+105*power)*u+(7+22*power*u)*branch
            width=(20+13*a[5])*(1+.42*power)*np.maximum(.08,1-u)**.59
            taper=smooth(u/.11)*smooth((1-u)/.17)
            tongue=taper*np.exp(-.5*((X-center)/width)**2)
            ash=np.maximum(ash,tongue*(.64+.25*a[6])); heat=np.maximum(heat,tongue**1.85)
            core=np.maximum(core,tongue**3*(.51+.49*a[4])*smooth((1-u)/.62))
        cutoff=smooth((Y-7)/28)*(1-smooth((X-489)/72)*smooth((Y-118)/126))
        alpha=np.clip(power*(1.04*ash+.18*heat)*cutoff,0,.98)
        hot=np.stack([np.full_like(heat,255),84+114*heat+55*core,17+71*heat+140*core],axis=2)
        return rgba(np.rint(hot).clip(0,255).astype(np.uint8),np.rint(alpha*255).astype(np.uint8))

    def steam(self, i, p):
        if not 11<i<30: return Image.new('RGBA',(N,N))
        pose=self.part_pose(p)
        acc=np.zeros((N,N),np.float32); edge=acc.copy()
        for j,a in enumerate(self.seeds[:29]):
            t=(i-11-3*a[0])/16
            if not 0<t<1: continue
            x,y=track(250+150*a[1],416-20*a[2],pose)
            right=(j%6!=0)
            # Compression at emission, then a wide, dry billow across the crown line.
            x+=(205+536*a[3])*t**1.18 if right else -(120+180*a[3])*t
            y-=(220+146*a[4])*ease_out(min(t,1))-(54+55*a[2])*t
            rx=17+(64+46*a[6])*t; ry=11+(24+35*a[5])*t
            g=gauss(x,y,rx,ry); veil=s(t/.16)*(1-s((t-.38)/.62))
            acc=np.maximum(acc,(.32+.24*a[6])*veil*smooth((g-.085)/.82))
            edge=np.maximum(edge,(.25+.29*a[5])*veil*smooth((g-.025)/.31))
        exclusion=1-.98*gauss(632,347,112,95)
        border=smooth((Y-8)/30)*smooth((X-16)/73)*smooth((1014-X)/78)
        tint=np.stack([231-37*edge+19*acc,237-63*edge+9*acc,231-72*edge-26*acc],axis=2)
        return rgba(np.rint(tint).clip(0,255).astype(np.uint8),np.rint((.70*acc+.48*edge)*exclusion*border*255).clip(0,255).astype(np.uint8))

    def particles(self,arr,i,anchors,tint,count,style):
        canvas=Image.new('L',(N,N)); draw=ImageDraw.Draw(canvas)
        for j,a in enumerate(self.seeds[:count]):
            age=(i-11)/30-.27*a[0]
            ttl=.48+.71*a[1]
            if not 0<age<ttl: continue
            x,y=anchors[j%len(anchors)]; theta=a[2]*math.tau
            vx=math.cos(theta)*(66+284*a[3]); vy=math.sin(theta)*(72+160*a[3])-(76 if style=='magic' else 165)
            x+=vx*age+(a[4]-.5)*25; y+=vy*age+98*age**2
            alpha=s(age/.16)*(1-s((age/ttl-.33)/.67))
            if self.id=='H3': alpha*=1-.89*math.exp(-.5*(((x-450)/94)**2+((y-369)/111)**2))
            if self.id=='H4': alpha*=1-.86*math.exp(-.5*(((x-505)/83)**2+((y-316)/114)**2))
            if self.id=='H2': alpha*=1-.94*math.exp(-.5*(((x-579)/98)**2+((y-374)/106)**2))
            rad=1.5+a[5]*3.5
            if style=='spore' and j%7==0:
                draw.line([(x-rad*1.7,y),(x+rad*1.7,y)],fill=int(173*alpha),width=2)
                draw.line([(x,y-rad*1.7),(x,y+rad*1.7)],fill=int(173*alpha),width=2)
            draw.ellipse((x-rad,y-rad,x+rad,y+rad),fill=int(242*alpha))
        a=np.asarray(canvas,dtype=np.float32)/255
        halo=np.asarray(canvas.filter(ImageFilter.GaussianBlur(4)),dtype=np.float32)/255
        arr[:]+=(a*.77+halo*.82)[...,None]*np.array(tint)

    def rain(self,arr,i,pulse,flare):
        if not (pulse or flare): return
        canvas=Image.new('L',(N,N)); d=ImageDraw.Draw(canvas)
        for j,a in enumerate(self.seeds[:100 if flare else 29]):
            if flare and j/100>flare*.93+.07: continue
            x=230+610*a[0]; top=254+37*a[1]
            progress=(a[2]+i*(.033+.015*a[3]+flare*.026))%1
            yp=top+(330+243*a[4])*progress
            xx=x-95*progress*flare
            face=math.exp(-.5*(((xx-519)/96)**2+((yp-455)/133)**2))
            v=(pulse*.21+flare*.69)*(1-.86*face)*s(progress/.08)*s((1-progress)/.16)
            size=8+(24+29*flare)*a[5]
            d.line((xx,yp,xx-2-12*flare,yp+size),fill=int(255*v),width=1+int(3*a[6]*flare))
        a=np.asarray(canvas,dtype=np.float32)/255
        arr[:]+=a[...,None]*np.array([152,190,230])

    def bolt(self, arr, intensity, flip):
        path=[(309,212),(284,280),(309,274),(258,354),(277,347),(229,436)]
        fork=[(284,280),(256,312),(237,314),(216,346)]
        if flip: path=[(1025-x,y+4) for x,y in path]; fork=[(1025-x,y+4) for x,y in fork]
        img=Image.new('L',(N,N)); d=ImageDraw.Draw(img); d.line(path,fill=255,width=6,joint='curve'); d.line(fork,fill=194,width=3,joint='curve')
        a=np.asarray(img,dtype=np.float32)/255
        halo=np.asarray(img.filter(ImageFilter.GaussianBlur(11)),dtype=np.float32)/255
        g=gauss(711 if flip else 311,248,104,91)*(1-.86*gauss(518,440,109,138))
        arr[:]+=intensity*(a*.87+halo*1.1+g*.21)[...,None]*np.array([151,184,255])

    def animation(self,kind,i):
        if i in (0,LENGTH[kind]-1):
            return self.approved.copy()
        idle=kind=='idle'
        pose=None
        if idle:
            cycle=math.sin(math.pi*i/(LENGTH[kind]-1))**2
            breath=(.016 if self.id=='H4' else .010)*cycle
            p=.21*cycle if self.id=='H4' else 0
            blink=curves(i,[(0,0),(38,0),(42,1),(43,1),(49,0),(89,0)]) if self.id=='H5' else 0
        else:
            hold=i if i!=15 else 14
            p=curves(hold,[(0,0),(6,-.17),(14,1.12),(15,1.12),(23,.86),(28,.66),(34,-.13 if self.id=='H3' else .32),(40,.065),(48,0),(59,0)])
            if self.id=='H5':
                p=curves(hold,[(0,0),(6,-.13),(14,1.07),(15,1.07),(23,.91),(34,.57),(47,0),(59,0)])
            if self.id=='H4': p*=1.03
            breath=curves(hold,[(0,0),(6,-.017),(14,.019),(15,.019),(24,.008),(40,0),(59,0)])
            blink=0
            if i==15 and self.id!='H5': i=14
        if not idle and self.id=='H2':
            p=bucket_motion(i)
            breath=curves(i,[(0,0),(5,-.022),(14,.016),(20,.012),(38,0),(59,0)])
        elif not idle and self.id=='H3':
            if i in (21,22):
                i=20
                breath=curves(i,[(0,0),(6,-.017),(14,.019),(15,.019),(24,.008),(40,0),(59,0)])
            pose=chair_motion(i)
            p=max(abs(pose['dy'])/60,abs(pose['angle'])/28,abs(1-pose['sy'])*4,abs(1-pose['sx'])*4)
        body=self.posed_paint(p,breath,blink,pose)
        colored=self.effects(body,idle,i,p,pose).convert('RGBA'); colored.putalpha(self.ap)
        colored.alpha_composite(self.frame)
        if not idle and self.id=='H2':
            colored.alpha_composite(self.steam(i,p))
            colored.alpha_composite(self.fire_plume(i,p))
            if i>15:
                pose=self.part_pose(p)
                embers=np.zeros((N,N,3),np.float32)
                self.particles(embers,i,[track(x,390,pose) for x in (238,300,385)],(255,174,65),34,'ember')
                alpha=embers.max(axis=2)*smooth((Y-12)/35)
                rgb=embers*255/np.maximum(embers.max(axis=2)[...,None],1)
                colored.alpha_composite(rgba(np.rint(rgb).clip(0,255).astype(np.uint8),np.rint(alpha).clip(0,255).astype(np.uint8)))
        return colored

    def psd(self):
        approved=np.asarray(self.approved)
        portrait=np.asarray(self.portrait)
        core=(self.m==255)&(self.apa==255)
        base=portrait.copy()
        fill=self.clean if self.clean is not None else self.beard_warp(self.rgb,-.15)
        base[core,:3]=fill[core]
        part_alpha=np.minimum(self.m,np.where(self.apa==255,255,0)).astype(np.uint8)
        doc=PSDImage.frompil(self.approved)
        art=Group.new(doc,'01_APPROVED_ART')
        put(art,'Retrato y placa reconstruida',Image.fromarray(base))
        put(art,LABEL[self.id]+' | registro original',rgba(portrait[:,:,:3],part_alpha))
        put(art,'Marco lancet | fijo',self.frame)
        targets=Group.new(doc,'02_RIG_TARGETS')
        if self.id=='H4':
            warped=self.beard_warp(self.rgb,.165)
            mask=np.rint(np.clip(self.m.astype(np.float32)*1.7,0,255)*self.apf).astype(np.uint8)
            put(targets,'Barba inflada | superponer',rgba(warped,mask))
        else:
            # Alternate targets are hidden individually; show only one pose/plate as needed.
            clean=self.portrait.copy(); clean=rgba(self.clean,self.apa)
            put(targets,'Placa limpia completa | activar sola',clean).visible=False
            peak=chair_motion(20) if self.id=='H3' else self.part_pose(bucket_motion(14) if self.id=='H2' else 1.08)
            pos=transformed(self.part,**peak)
            a=np.asarray(pos).copy()
            if self.id=='H5':
                a[:,:,:3]=np.rint(a[:,:,:3]*np.array([.49,.58,.71])).astype(np.uint8)
                a[:,:,3]=np.rint(a[:,:,3]*(1-smooth((Y-264)/17)*smooth((X-375)/48)*smooth((660-X)/55))).astype(np.uint8)
            a[:,:,3]=np.minimum(a[:,:,3],np.rint(a[:,:,3]*self.apf).astype(np.uint8))
            put(targets,{'H2':'Cubo alzado','H3':'Inclinacion de la silla','H5':'Nube de tormenta'}[self.id],Image.fromarray(a)).visible=False
            if self.id=='H3':
                for name,i in [('Silla de pie',12),('Compresion al caer',29)]:
                    alt=np.array(transformed(self.part,**chair_motion(i)))
                    alt[:,:,3]=np.rint(alt[:,:,3]*self.apf).astype(np.uint8)
                    put(targets,name,Image.fromarray(alt)).visible=False
            if self.id=='H5': put(targets,'Parpados cerrados | sobre ojos abiertos',eyes_patch(self.rgb,1)).visible=False
        targets.visible=False
        fx=Group.new(doc,'03_FX_additive')
        for name,img in self.static: put(fx,name,img,BlendMode.LINEAR_DODGE)
        if self.id=='H2':
            put(fx,'Llamarada sobre el marco | referencia',self.fire_plume(14,bucket_motion(14)),BlendMode.LINEAR_DODGE)
        if self.id=='H5':
            a=np.zeros((N,N,3),np.float32); self.bolt(a,1,False)
            peak=a.max(2); color=a*255/np.maximum(peak[:,:,None],1)
            put(fx,'Relampago lateral | target',rgba(np.rint(color).clip(0,255).astype(np.uint8),np.rint(peak*self.apf).clip(0,255).astype(np.uint8)),BlendMode.LINEAR_DODGE)
        fx.visible=False
        path=self.out/f'{self.stem}_rig_1024.psd'; doc.save(path)
        doc=PSDImage.open(path)
        doc._record.layer_and_mask_information.layer_info.layer_count=-abs(doc._record.layer_and_mask_information.layer_info.layer_count)
        doc._update_preview(); doc.save(path)
        doc=PSDImage.open(path)
        comp=np.asarray(doc.composite(force=True).convert('RGBA'))
        mx=np.abs(comp.astype(np.int16)-approved.astype(np.int16))
        ae=int(mx[:,:,3].max()); re=int(mx[approved[:,:,3]>0,:3].max())
        mm=int(np.abs(np.asarray(matte(doc.topil().convert('RGBA'),1024)).astype(np.int16)-np.asarray(matte(self.approved,1024))).max())
        assert ae<=1 and re<=1 and mm<=2,(self.id,ae,re,mm)
        assert [g.visible for g in doc]==[True,False,False]
        assert all(l.blend_mode==BlendMode.LINEAR_DODGE for l in doc[2])
        return {'editable_alpha_max_error':ae,'editable_max_rgb_error_where_alpha_positive':re,'merged_matte_max_rgb_error':mm,'cutout_core_pixels':int(core.sum()),'layers':{g.name:{'visible':g.visible,'children':[{'name':l.name,'bbox':l.bbox,'blend':str(l.blend_mode),'visible':l.visible} for l in g]} for g in doc}}

    def textures(self):
        rt=self.approved.resize((256,256),AA)
        rgb=np.zeros((N,N,3),np.float32)
        for _,plate in self.static:
            a=np.asarray(plate,dtype=np.float32); rgb+=a[:,:,:3]*a[:,:,3,None]/255
        peak=np.max(rgb,axis=2)
        gl=rgba(np.rint(rgb*255/np.maximum(peak,1)[:,:,None]).clip(0,255).astype(np.uint8),np.rint(peak).clip(0,255).astype(np.uint8))
        img=np.asarray(gl.resize((256,256),AA)).copy(); img[np.asarray(rt)[:,:,3]==0]=0
        glow=Image.fromarray(img)
        rt.save(self.out/f'{self.stem}_256.png'); glow.save(self.out/f'{self.stem}_glow_add_256.png')
        assert rt.mode==glow.mode=='RGBA' and rt.size==glow.size==(256,256) and glow.getbbox()
        add=np.asarray(rt).copy(); add[:,:,:3]=np.rint(add[:,:,:3]+img[:,:,:3]*img[:,:,3,None].astype(np.float32)/255).clip(0,255).astype(np.uint8)
        checked=PSDImage.open(self.out/f'{self.stem}_rig_1024.psd').composite(force=True).convert('RGBA')
        sheet([matte(p,256) for p in (self.approved,checked,rt,Image.fromarray(add))],4).save(self.out/'QA_registration.png')
        return {'runtime_bbox':rt.getbbox(),'glow_bbox':glow.getbbox()}


FF_BIN=Path(os.environ.get('PREMIUM_FFMPEG_BIN',Path.home()/'AppData/Local/hermes/tools/ffmpeg-9.0.1-win32-x64/bin'))


def tool(name):
    path=shutil.which(name) or FF_BIN / (name+'.exe')
    return str(path)


def run(*args, **kwargs):
    p=subprocess.run([str(v) for v in args],check=False,capture_output=True,**kwargs)
    if p.returncode:
        raise RuntimeError(f'{args[0]}: {p.stderr.decode(errors="replace")}')
    return p.stdout


def probe(path):
    return json.loads(run(tool('ffprobe'),'-v','error','-count_frames','-show_entries','stream=codec_name,width,height,avg_frame_rate,nb_read_frames,duration','-of','json',path))['streams'][0]


def sheet(images,cols,tile=256):
    gap=4; out=Image.new('RGB',(cols*(tile+gap)+gap,math.ceil(len(images)/cols)*(tile+gap)+gap),MATTE)
    for j,im in enumerate(images):
        out.paste(im.convert('RGB').resize((tile,tile),AA),(gap+(j%cols)*(tile+gap),gap+(j//cols)*(tile+gap)))
    return out


def decode(path,w,h,filters=None):
    args=['-vf',filters] if filters else []
    data=run(tool('ffmpeg'),'-v','error','-threads','2','-filter_threads','2','-i',path,*args,'-f','rawvideo','-pix_fmt','rgb24','-threads','2','-')
    return np.frombuffer(data,np.uint8).reshape(-1,h,w,3)


VIDEO_OPTS=['-c:v','libx264','-threads','3','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709']


def blink_proof(out, decoded):
    crop=Image.new('RGB',(548,534),MATTE)
    for j,i in enumerate((0,39,42,45,89)):
        region=Image.fromarray(decoded[i]).crop((222,193,313,210))
        crop.paste(region.resize((540,102),BIC),(4,4+j*106))
    crop.save(out/'QA_blink_decoded.png')


def previews(rig,kind):
    stem=f'{rig.stem}_{kind}'; n=LENGTH[kind]
    focus=([0,23,42,55,74,89] if kind=='idle' else [0,5,10,14,15,21,27,35,41,59] if rig.id=='H2' else [0,5,12,20,22,25,29,31,35,59] if rig.id=='H3' else [0,6,10,14,15,21,28,33,40,59])
    shapes=[]; fps=FPS
    with tempfile.TemporaryDirectory(prefix='_render_',dir=rig.out) as work:
        work=Path(work)
        for i in range(n):
            fr=rig.animation(kind,i)
            shapes.append(int(np.count_nonzero(np.any(np.asarray(fr)!=np.asarray(rig.approved),axis=2))))
            if rig.id!='H2' or kind=='idle':
                assert np.array_equal(np.asarray(fr)[:,:,3],np.asarray(rig.approved)[:,:,3]),(rig.id,kind,i)
            matte(fr).save(work/f'{i:03}.png',compress_level=1)
        assert shapes[0]==shapes[-1]==0 and max(shapes)>1000,(rig.id,kind,shapes)
        ff=tool('ffmpeg')
        cmd=[ff,'-v','error','-y','-filter_threads','2','-filter_complex_threads','2','-framerate',fps,'-i',work/'%03d.png']
        mp4=rig.out/f'{stem}.mp4'
        # Reuse the very same encoded IDR at both ends: a normal CRF encode keeps the
        # master frames equal but reconstructs them differently as an I-frame and a P/B-frame.
        opts=['-vf','scale=out_color_matrix=bt709',*VIDEO_OPTS,'-bf','0']
        run(*cmd,'-frames:v','1',*opts,work/'edge.mp4')
        mid=cmd.copy(); mid[-2:-2]=['-start_number','1']
        run(*mid,'-frames:v',str(n-2),*opts,work/'motion.mp4')
        (work/'concat.txt').write_bytes(f'ffconcat version 1.0\nfile edge.mp4\nduration {1/fps:.9f}\nfile motion.mp4\nduration {(n-2)/fps:.9f}\nfile edge.mp4\n'.encode('ascii'))
        run(ff,'-v','error','-y','-f','concat','-i',work/'concat.txt','-c','copy','-movflags','+faststart',mp4)
        run(*cmd,'-filter_complex','split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4','-loop','0',rig.out/f'{stem}.gif')
    info={ext:probe(rig.out/f'{stem}.{ext}') for ext in ('mp4','gif')}
    assert all(int(m['nb_read_frames'])==n and abs(float(m['duration'])-n/FPS)<=.015 and m['width']==m['height']==512 for m in info.values()),info
    mp=decode(rig.out/f'{stem}.mp4',512,512,'scale=in_color_matrix=bt709')
    assert len(mp)==n
    sheet([Image.fromarray(mp[i]) for i in focus],3 if kind=='idle' else 5).save(rig.out/f'QA_{kind}.png')
    if rig.id=='H5' and kind=='idle':
        blink_proof(rig.out,mp)
    sample_n=42 if kind=='idle' else 15
    with Image.open(rig.out/f'{stem}.gif') as gif:
        gif.seek(0); gf=np.array(gif.convert('RGB')); gif.seek(n-1); gl=np.array(gif.convert('RGB'))
        gif.seek(sample_n); g=np.array(gif.convert('RGB'))
    assert np.array_equal(mp[0],mp[-1]) and np.array_equal(gf,gl),(rig.id,kind,'decoded loop seam')
    peer=float(np.abs(g.astype(np.int16)-mp[sample_n].astype(np.int16)).mean()); assert peer<12,(rig.id,kind,peer)
    sheet([Image.fromarray(x) for x in (g,mp[sample_n])],2,384).save(rig.out/f'QA_{kind}_formats.png')
    return {'clips':info,'qa_frames_in_reading_order':focus,'source_first_last_exact':True,'source_max_changed_pixels':max(shapes),'gif_mp4_sample_mean_abs_rgb':round(peer,4),'decoded_mp4_endpoint_mae':round(float(np.abs(mp[0].astype(np.int16)-mp[-1].astype(np.int16)).mean()),4),'decoded_gif_endpoint_mae':round(float(np.abs(gf.astype(np.int16)-gl.astype(np.int16)).mean()),4)}


def action_proof(rig):
    if rig.id=='H2':
        pose=rig.part_pose(bucket_motion(14)); dip=rig.part_pose(bucket_motion(5))
        pt=(343,566); apex=track(*pt,pose); load=track(*pt,dip)
        plume=rig.fire_plume(14,bucket_motion(14)).getchannel('A')
        px=np.asarray(plume); f=np.asarray(rig.frame)[:,:,3]
        steam=rig.steam(22,bucket_motion(22)).getchannel('A')
        result={'bucket_marker_xy':pt,'hoist_px':round(pt[1]-apex[1],2),'travel_from_dip_px':round(load[1]-apex[1],2),'anticipation_down_px':round(load[1]-pt[1],2),
                'peak_hold_frames':[14,15],'procedural_tongue_length_ratio':3.0,'flame_visible_bounds_alpha_gt_20':Image.fromarray(np.uint8(px>20)*255).getbbox(),
                'flame_pixels_over_frame_alpha_gt_20':int(np.count_nonzero((px>20)&(f>20))),
                'flame_pixels_outside_approved_alpha':int(np.count_nonzero((px>20)&(np.asarray(rig.approved)[:,:,3]==0))),
                'steam_bounds_frame_22':steam.getbbox()}
        assert 70<=result['hoist_px']<=90 and result['flame_pixels_outside_approved_alpha']>500
        assert np.array_equal(np.asarray(rig.animation('max_win',14)),np.asarray(rig.animation('max_win',15)))
        return result
    if rig.id=='H3':
        rise=chair_motion(12); bow=chair_motion(20); impact=chair_motion(29)
        anchor=(785,607); moved=track(*anchor,rise)
        assert 58<=anchor[1]-moved[1]<=64
        assert bow['angle']==28 and (impact['sx'],impact['sy'])==(1.12,.85)
        hold=[np.asarray(rig.animation('max_win',i)) for i in (20,21,22)]
        assert all(np.array_equal(hold[0],im) for im in hold[1:])
        assert all(chair_motion(i)==impact for i in (29,30,31))
        return {'chair_marker_xy':anchor,'stand_rise_px':anchor[1]-moved[1],'bow_angle_degrees':bow['angle'],'bow_hold_frames':[20,21,22],
                'collapse_scale_x':impact['sx'],'collapse_scale_y':impact['sy'],'collapse_hold_frames':[29,30,31]}
    raise ValueError(rig.id)


DOCS={
'H2':('Ignatia','El cubo y ambas manos que lo agarran son un recorte conjunto, con las mangas desplazadas para seguir las muñecas. Pivote `(343,566)`: cinco cuadros de bajada, subida de ~87 px por curva Back y pausa en los cuadros 14 y 15. Las lenguas sintéticas triplican su longitud nominal por encima del marco; el penacho pintado original no se escala tres veces. Vapor durante unos 0,6 s por el tercio superior, brasas y rebote cálido sobre mejilla y mentón.','Repintar muñecas, las mangas y el fondo anteriormente tapados por el cubo para ampliar el rango de movimiento.'),
'H3':('Grimsby','La silla y la mano de apoyo se mueven como pieza plana separada; la manga acompaña la muñeca. El pivote intermedio `(785,607)` sube 62 px en el cuadro 12; la silla se inclina 28° y mantiene la reverencia en 20–22. Al caer, el pivote baja a la base y la escala se mantiene en X 1,12 / Y 0,85 en los cuadros 29–31, con rebote y reposo. Los ojos de la silla siguen la misma transformación; los de Grimsby permanecen anclados al rostro.','Repintar brazo, capa inferior y decoración oculta de la silla. La placa de fondo es una interpolación difusa, no un cuerpo ni una silla reconstruidos en volumen.'),
'H4':('Mossbeard','La barba es un recorte editable en reposo y una deformación continua de la pintura en la animación. El desplazamiento radial alrededor de `(487,641)` alcanza aproximadamente 17 % en el núcleo con caída suave; respeta ojos y boca. Los halos cálidos muestrean los píxeles de las ventanas, siguen la deformación y levantan esporas.','Separar mechones y pintar debajo de ellos si se necesita volumen independiente o movimiento fuera del rango del ronquido.'),
'H5':('Gerald','La nube es un recorte independiente. Crece y oscurece alrededor de `(514,287)`; dos relámpagos locales espaciados 0,60 s y lluvia oblicua acompañan la tormenta. El gesto no se modifica en win. El parpadeo en idle deforma localmente los dos bordes de cada párpado a partir de la pintura; no toca la sonrisa.','Repintar los bordes inferiores de la nube y los mechones tapados si se anima la nube más allá de este rango; no hay capas originales de lluvia ni de cara oculta.'),
}


def documentation(rig, metrics):
    name,recipe,limits=DOCS[rig.id]
    p=metrics['psd']; idle=metrics['idle']; win=metrics['max_win']; stem=rig.stem
    text=f'''# {rig.id} {name}: build, rig y QA

Entrada aprobada de 1024 × 1024: `../{stem}.png`. SHA-256 `{metrics['source_sha256']}`. Los insumos no se modifican. Desde esta carpeta:

```sh
C:/Users/Garza/hyphaemind/.venv-art/Scripts/python.exe -B ../production_common.py {rig.id}
```

Para regenerar los cuatro símbolos, la hoja conjunta y el vídeo de comparación, cambiar `{rig.id}` por `all`. Requiere Pillow, NumPy, psd-tools 1.27, Node con resvg (mismo montaje que `finish_premiums.py`) y FFmpeg/FFprobe en PATH o en `PREMIUM_FFMPEG_BIN`.

## Entrega e integración

- `{stem}_256.png`: PNG RGBA de runtime, reducción Lanczos del original. `{stem}_glow_add_256.png`: mismo lienzo, registro `(0,0)`; sumar `RGB × alfa` a RGB destino sin cambiar alfa destino. Usar `SRC_ALPHA, ONE` para RGB recto o `ONE, ONE` para RGB premultiplicado. No recortar las dos texturas sin conservar sus desplazamientos.
- `{stem}_rig_1024.psd`: `01_APPROVED_ART` tiene retrato con placa, recorte registrado y marco fijo; `02_RIG_TARGETS` y `03_FX_additive` están ocultos. El segundo grupo contiene poses de referencia, no animación embebida. Para mover una pieza rígida, ocultar su recorte registrado y activar la placa limpia completa y la pose de referencia; conservar el marco por encima de las poses y los efectos al importar. Los targets FX son Linear Dodge. Un target superpuesto de párpado debe conservar los ojos abiertos debajo.
- `{stem}_idle.{{gif,mp4}}` y `{stem}_max_win.{{gif,mp4}}`: 512 × 512 sobre mate oscuro. Idle en bucle; win una vez y vuelta a idle. {recipe}

## QA y límites

- PSD reabierto y compuesto por psd-tools: máximo alfa {p['editable_alpha_max_error']}/255 y RGB visible {p['editable_max_rgb_error_where_alpha_positive']}/255. Vista combinada sobre mate: máximo {p['merged_matte_max_rgb_error']}/255. `QA_registration.png`: original, PSD, runtime y runtime con glow, en ese orden.
- FFprobe: idle GIF/MP4 {idle['clips']['gif']['nb_read_frames']}/{idle['clips']['mp4']['nb_read_frames']} cuadros ({idle['clips']['gif']['duration']}/{idle['clips']['mp4']['duration']} s); win GIF/MP4 {win['clips']['gif']['nb_read_frames']}/{win['clips']['mp4']['nb_read_frames']} cuadros ({win['clips']['gif']['duration']}/{win['clips']['mp4']['duration']} s). Primer y último cuadro fuente idénticos al aprobado. Las hojas `QA_*.png` de animación se construyen con los clips decodificados; `QA_metrics.json` enumera los cuadros en orden de lectura e informa la diferencia de codificación.
- {limits} No incluye atlas, rig Spine ni validación en Photoshop o en el juego.
'''
    (rig.out/'BUILD_RIG_QA.md').write_text(text,encoding='utf-8')


def build(hid):
    rig=Rig(hid)
    result={'source_sha256':hashlib.sha256(rig.source.read_bytes()).hexdigest(),'psd':rig.psd()}
    print(hid,'PSD',result['psd']['editable_max_rgb_error_where_alpha_positive'],flush=True)
    result.update(rig.textures())
    if hid in ('H2','H3'):
        result['action']=action_proof(rig)
        print(hid,'ACTION',result['action'],flush=True)
    for kind in LENGTH:
        result[kind]=previews(rig,kind)
        print(hid,kind,result[kind]['clips'],flush=True)
    (rig.out/'QA_metrics.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    documentation(rig,result)


def lineup():
    allwin=[]; streams={kind:[] for kind in LENGTH}
    focus={'H2':[0,5,10,14,15,21,27,59],'H3':[0,5,12,20,22,29,35,59],'H4':[0,6,14,15,23,33,40,59],'H5':[0,6,14,15,23,33,40,59]}
    for hid in ('H1',*PICKS):
        for kind,n in LENGTH.items():
            path=(CIT/'wise-production'/f'H1_wise_{kind}.mp4' if hid=='H1' else HERE/f'{hid}-production'/f'{hid}_{PICKS[hid][0]}_{kind}.mp4')
            tiny=decode(path,128,128,'fps=30,scale=128:128:flags=lanczos:in_color_matrix=bt709')
            assert len(tiny)==(90 if hid=='H1' else n),(hid,kind,len(tiny))
            # Preserve H1's three-second win exactly; shorter wins hold the settled frame.
            if len(tiny)<90:
                tiny=np.concatenate((tiny,np.repeat(tiny[-1:],90-len(tiny),axis=0)),axis=0)
            streams[kind].append(tiny)
            if kind=='max_win' and hid!='H1':
                large=decode(path,256,256,'scale=256:256:flags=lanczos:in_color_matrix=bt709')
                allwin.extend(Image.fromarray(large[i]) for i in focus[hid])
    sheet(allwin,8,192).save(HERE/'premiums_win_sheet.png')
    frames=np.concatenate([np.concatenate(streams[kind],axis=2) for kind in LENGTH],axis=0)
    out=HERE/'premiums_idle_win_lineup.mp4'
    run(tool('ffmpeg'),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','640x128','-r',FPS,'-i','-','-vf','scale=out_color_matrix=bt709',*VIDEO_OPTS,out,input=frames.tobytes())
    info=probe(out)
    assert int(info['nb_read_frames'])==180 and float(info['duration'])==6 and (info['width'],info['height'])==(640,128),info
    (HERE/'premiums_lineup_QA.json').write_text(json.dumps({'clip':info,'order':['H1',*PICKS],'win_sheet_frames':focus,'win_sheet_row_order':list(PICKS),'h1_note':'Uses both existing H1 previews at source timing. The shorter H2-H5 wins hold their final idle pose until H1 settles.'},indent=2)+'\n',encoding='utf-8')
    print('LINEUP',info,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('id',choices=(*PICKS,'all','lineup'))
    arg=parser.parse_args()
    if arg.id=='all':
        for hid in PICKS: build(hid)
        lineup()
    elif arg.id=='lineup':
        lineup()
    else:
        build(arg.id)
