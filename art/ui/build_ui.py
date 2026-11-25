"""Croakmancer phase 6. Run with Python + Pillow/NumPy; ffmpeg for motion previews."""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from ui_proofs import serif, proofs

OUT = Path(__file__).resolve().parent
ART = OUT.parent
RAW = ART / '_raw' / 'v7'
CITADEL = ART / 'citadel'
WHEEL = OUT / 'W1'
L = Image.Resampling.LANCZOS
EPS = 1e-5
FRAME_IDS = ('F1_reel_frame_9slice', 'U1_panel_9slice', 'P1_royal_hoard_9slice', 'M1_candle_frame_9slice')
STATES = ('normal', 'hover', 'pressed')
SEGMENTS = ('fireball', 'swirl', 'toad', 'smoke')  # clockwise from north-east


def raw(stem):
    with Image.open(RAW / (stem + '.png')) as im:
        return im.copy()


def rgba(rgb, alpha):
    out = np.dstack((rgb, alpha))
    return Image.fromarray(np.round(np.clip(out, 0, 255)).astype('uint8'), 'RGBA')


def key(im, matte=0, inner=False):
    """Connectivity limits keying to the matte; unmix antialias RGB in straight alpha."""
    rgb = np.asarray(im.convert('RGB'), dtype=np.float32)
    h, w = rgb.shape[:2]
    dist = np.max(np.abs(rgb - matte), axis=2)
    low, high = (8, 39) if matte == 0 else (13, 82)
    strong = Image.fromarray(np.where(dist > low, 255, 0).astype('uint8')).copy()
    # Seed on all sides, plus the explicitly intended reel opening.
    for k in range(0, max(w, h), 8):
        for x, y in [(k, 0), (k, h-1), (0, k), (w-1, k)]:
            if x < w and y < h and strong.getpixel((x, y)) == 0:
                ImageDraw.floodfill(strong, (x, y), 127)
    if inner:
        ImageDraw.floodfill(strong, (w//2, h//2), 127)
    matte_mask = Image.fromarray(np.where(np.asarray(strong) == 127, 255, 0).astype('uint8'))
    # A narrow geometric band localizes correction, protecting contiguous charcoal stone
    # and near-white gold highlights. Remove isolated noise in the matte itself.
    near = np.asarray(matte_mask.filter(ImageFilter.MaxFilter(13))) > 0
    exterior = np.asarray(matte_mask) > 0
    a = np.ones((h, w), dtype=np.float32)
    a[near] = np.clip((dist[near] - low) / (high - low), 0, 1)
    a[exterior] = 0
    rgb = matte + (rgb - matte) / np.maximum(a[:, :, None], EPS)
    rgb[a == 0] = 0
    return rgba(rgb, a * 255)


def resized(im, size):
    # Pillow filters RGBA in premultiplied alpha; no matte color enters the resample.
    return im.resize(size, L)


def save(im, p):
    im.save(p, compress_level=9)


def pair(im, stem, directory=OUT):
    for s, size in [('_2x', im.size), ('', (im.width//2, im.height//2))]:
        save(im if s else resized(im, size), directory / (stem+s+'.png'))


def place(im, size, xy):
    r = Image.new('RGBA', size)
    r.alpha_composite(im, xy)
    return r


def panel_base(stem, crop):
    im = key(raw(stem), inner=(stem == 'F1')).crop(crop)
    return place(resized(im, (188, 188)), (192, 192), (2, 2))


def shift(im, dy):
    out = Image.new('RGBA', im.size)
    out.alpha_composite(im.crop((0, 0, im.width, im.height-dy)), (0, dy))
    return out


def smooth(x):
    x = np.clip(x, 0, 1)
    return x*x*(3-2*x)


def mix(a, b, t):
    """Cross-fade tiles in premultiplied space."""
    a = a.astype(np.float32)
    b = b.astype(np.float32)
    aa = a[..., 3:4] / 255
    ba = b[..., 3:4] / 255
    alpha = aa*(1-t) + ba*t
    rgb = (a[..., :3]*aa*(1-t) + b[..., :3]*ba*t) / np.maximum(alpha, EPS)
    return np.round(np.clip(np.concatenate((rgb, alpha*255), axis=-1), 0, 255)).astype('uint8')


def rebuild(im, inset, kind, emissive=False):
    """Build seamless, reflected edge periods; feather the joins in the corner strips."""
    a = np.array(im)
    h,w = a.shape[:2]
    l,t,r,b = inset
    # Reflect/average the ends of a sampled straight segment to avoid a jump when tiled.
    # Orient each edge as (across its depth, along its run).
    top = a[:t]; bottom = a[h-b:]; left = a[t:h-b,:l].transpose(1,0,2); right = a[t:h-b,w-r:].transpose(1,0,2)
    # Vertical edges use full-height context for corner transitions as well.
    edges = [(top,l,w-r,False), (bottom,l,w-r,False),
             (a[:,:l].transpose(1,0,2),t,h-b,True), (a[:,w-r:].transpose(1,0,2),t,h-b,True)]
    del left, right
    for view, start, end, vertical in edges:
        # Keep F1 filigree in its corner tiles, not in the long rails. A straight
        # brass bead from either side of the central scroll is softened into a rail.
        mid = (start+end)//2
        run = end-start
        n = min(13 if kind == 'F1' else (28 if kind == 'U2' else 18), run//2)
        if kind == 'F1':
            mid += -12 if vertical else 14
        seg = view[:,mid-n//2:mid-n//2+n].copy()
        core = np.concatenate((seg, seg[:, ::-1]), axis=1)
        if len(core[0]) != run:
            core = np.array(resized(Image.fromarray(core,'RGBA'), (run, view.shape[0])))
        join = min(13 if kind != 'U2' else 16, start, view.shape[1]-end)
        orig = view[:,start-join:end+join].copy()
        extended = np.concatenate((np.repeat(core[:,:1],join,1),core,np.repeat(core[:,-1:],join,1)),axis=1)
        phase = smooth((np.arange(join)+1)/(join+1))
        weight = np.r_[phase,np.ones(run),phase[::-1]][None,:,None]
        view[:,start-join:end+join] = mix(orig, extended, weight)
    patch = a[t:h-b,l:w-r]
    if kind == 'F1' or emissive:
        patch[:] = 0
    else:
        # Share a calm color at the boundary of the center tile and all edge tiles.
        # Keep the actual material in the center, fade only along its perimeter.
        from_raw = np.array(im)
        center = from_raw[t:h-b,l:w-r].copy()
        ch,cw = center.shape[:2]
        m = np.median(center[ch//4:3*ch//4,cw//4:3*cw//4,:3], axis=(0,1))
        yy,xx = np.mgrid[:a.shape[0],:a.shape[1]]
        dx = np.maximum.reduce([l-xx, xx-(w-r-1), np.zeros_like(xx)])
        dy = np.maximum.reduce([t-yy, yy-(h-b-1), np.zeros_like(yy)])
        outside = np.hypot(dx,dy)
        # Keep P1's water surface slightly cooler; use deeper contrast on U2.
        band = {'U1': 17, 'P1': 22, 'M1': 16, 'U2': 24}[kind]
        # Only blend inside the panel, clear of the border and integral corner ornaments.
        weight = smooth(1-outside/band) * (a[...,3] == 255)
        if kind == 'U2':
            # Suppress ghost corner swirls at the junction without painting over the bevel.
            chroma = a[:,:,:3].astype(np.float32)
            stone = smooth((chroma[:,:,2]-chroma[:,:,0]+15)/26)
            weight *= np.maximum(stone,smooth(1-outside/7))
        a[:,:,:3] = np.round(a[:,:,:3]*(1-weight[...,None]) + m*weight[...,None])
        cy,cx = np.mgrid[:ch,:cw]
        fade = smooth(np.minimum.reduce([cx,cw-1-cx,cy,ch-1-cy]) / max(2, min(cw,ch)*(0.47 if kind == 'U2' else 0.32)))
        color = center[:,:,:3].astype(float)
        if kind == 'P1':
            # Reintroduce broken low-contrast ripples in the enlarged water field;
            # the perimeter stays in the palette of the photographed basin.
            u=(2*cx/(cw-1)-1)/0.91; v=(2*cy/(ch-1)-1)/0.92
            radius=np.hypot(u,v); theta=np.arctan2(v,u)
            arcs=(0.48+0.39*np.cos(theta*2.0+0.7)+0.13*np.cos(theta*5.0-0.7))
            ripple=np.zeros_like(radius)
            for rad,amp,thick in [(0.31,8,0.030),(0.52,14,0.040),(0.68,19,0.035),(0.86,27,0.046)]:
                rr=radius+0.023*np.sin(3*theta+rad*11)
                ripple+=amp*arcs*np.exp(-((rr-rad)/thick)**2)-5*np.exp(-((rr-rad+0.041)/0.035)**2)
            color += ripple[...,None]*np.array([0.78,1.05,0.91])
        center[:,:,:3] = np.round(np.clip(color*fade[...,None]+m*(1-fade[...,None]),0,255))
        center[:,:,3] = 255
        patch[:] = center
    return Image.fromarray(a, 'RGBA')


def repeated(im, size, taper=8):
    # A partial final tile is cut through its flat center; edge tiles are full-period
    # resampled only in the 2x source bake, never scaled by the layout compositor.
    out = Image.new('RGBA', size)
    for y in range(0,size[1],im.height):
        for x in range(0,size[0],im.width):
            pw,ph=min(im.width,size[0]-x),min(im.height,size[1]-y)
            patch=im.crop((0,0,pw,ph))
            # Blend a clipped final tile to the same profile that begins a full
            # period. This avoids a hard corner seam at non-multiple widths.
            if pw<im.width:
                a=np.array(patch); n=min(pw,taper)
                target=np.broadcast_to(np.array(im)[:ph,:1],(ph,n,4))
                a[:,-n:]=mix(a[:,-n:],target,smooth((np.arange(n)+1)/n)[None,:,None]); patch=Image.fromarray(a,'RGBA')
            elif ph<im.height:
                a=np.array(patch); n=min(ph,taper)
                target=np.broadcast_to(np.array(im)[:1,:pw],(n,pw,4))
                a[-n:]=mix(a[-n:],target,smooth((np.arange(n)+1)/n)[:,None,None]); patch=Image.fromarray(a,'RGBA')
            out.paste(patch,(x,y))
    return out


def nine(im, size, insets, scale=1):
    l,t,r,b = insets
    a = [0,l,im.width-r,im.width]; v = [0,t,im.height-b,im.height]
    u = [0,l,size[0]-r,size[0]]; w = [0,t,size[1]-b,size[1]]
    if u[1] > u[2] or w[1] > w[2]:
        raise ValueError(f'{size} is smaller than insets {insets}')
    out = Image.new('RGBA', size)
    for j in range(3):
        for i in range(3):
            dim = (u[i+1]-u[i],w[j+1]-w[j])
            if min(dim) == 0:
                continue
            patch = im.crop((a[i],v[j],a[i+1],v[j+1]))
            # A quiet continuous fill for slate, water and stone. U2's marble
            # stretches only inside, not along its bevel. F1's center is clear.
            piece = resized(patch,dim) if (i,j)==(1,1) else repeated(patch,dim,8*scale)
            out.paste(piece,(u[i],w[j]))
    return out


def intensity(im, color, mask):
    return rgba(np.broadcast_to(color, (im.height,im.width,3)), mask)


def green_gems(im):
    q = np.asarray(im, dtype=np.float32)
    r,g,b,a = np.moveaxis(q,-1,0)
    hot = np.clip((g-np.maximum(r,b)-12)/94,0,1) * np.clip((g-55)/120,0,1)*(a/255)
    blur = np.asarray(Image.fromarray(np.uint8(hot*255)).filter(ImageFilter.GaussianBlur(2)))
    return intensity(im, (56,255,119), np.maximum(hot*178,blur*0.65))


def render_buttons():
    im = key(raw('U2'), matte=253).crop((100,120,1280,644))
    base = place(resized(im, (376,114)), (384,128), (4,5))
    q = np.array(base, dtype=np.float32)
    q[:,:,:3] = np.clip((q[:,:,:3]-26)*1.04+25,0,255)
    base = rgba(q[:,:,:3],q[:,:,3]); q = np.array(base, dtype=np.float32)
    yy,xx = np.mgrid[:128,:384]
    # Approximate the marble-to-bevel transition, not the exterior alpha edge.
    power = ((np.abs(xx-191.5)/174)**6 + (np.abs(yy-62)/48)**6)**(1/6)
    ring = np.exp(-((power-0.90)/0.106)**2) * (q[:,:,3]/255)
    shadow = 1-0.22*np.exp(-((power-0.83)/0.20)**2)*np.clip((82-yy)/48,0,1)
    hover = rgba(q[:,:,:3]*1.12 + ring[:,:,None]*np.array([13,40,17]), q[:,:,3])
    pressed = shift(rgba(q[:,:,:3]*0.74*shadow[:,:,None], q[:,:,3]), 4)
    glow = intensity(base,(76,255,136), ring*84)
    return dict(zip(STATES,(base,hover,pressed))),glow


def pips():
    src = raw('M1').convert('RGBA')
    # Both share the same coordinate scale and the same baseline, so the body
    # doesn't jump in size when the taller lit flame is swapped in.
    for state, x in [('empty',323),('charged',754)]:
        im = src.crop((x-217,132,x+217,878))
        q = np.array(im, dtype=np.float32)
        q[:,:,3] = np.clip((q[:,:,3]-18)*(255/237),0,255)
        q[q[:,:,3] == 0] = 0
        im = rgba(q[:,:,:3],q[:,:,3]); layers = {state: im}
        if state == 'charged':
            yy,xx = np.mgrid[:im.height,:im.width]
            a = q[:,:,3]/255
            p = np.maximum(q[:,:,1]-np.maximum(q[:,:,0],q[:,:,2]),0)
            flame = np.clip((p-20)/118,0,1)*a*np.clip((444-yy)/108,0,1)
            halo = np.exp(-(((xx-142)/89)**2+((yy-178)/145)**2))*0.4
            blur = np.asarray(Image.fromarray(np.uint8(flame*255)).filter(ImageFilter.GaussianBlur(18)))/255
            layers['charged_glow'] = intensity(im,(49,255,137), np.clip(flame*.76+blur*.31+halo,0,1)*255)
        for name, layer in layers.items():
            big = place(resized(layer,(76,119)),(80,128),(2,5))
            for suffix, scale in [('',1),('_2x',2),('_large',2),('_large_2x',4)]:
                save(resized(big,(20*scale,32*scale)) if scale<4 else big,OUT/f'M1_pip_{name}{suffix}.png')


def dump(obj, path):
    path.write_text(json.dumps(obj,indent=2)+'\n',encoding='utf-8')


def build_ui_assets():
    f1 = panel_base('F1',(30,31,994,993))
    u1 = panel_base('U1',(63,64,962,944))
    p1 = panel_base('P1',(72,78,954,952))
    # U1 slate and border carry the strip; slightly warmer slate links the brass holders.
    q = np.asarray(u1,dtype=np.float32)
    m1 = rgba(q[:,:,:3]*np.array([1.06,1.01,0.87]),q[:,:,3])
    assets = {}; manifest = {'insetOrder':['left','top','right','bottom'],'assets':{}}
    def store(stem,im,insets,emissive=None):
        pair(im,stem)
        one = tuple(i//2 for i in insets)
        assets[stem] = (resized(im,(im.width//2,im.height//2)),one)
        manifest['assets'][stem] = {
            'edgeMode':'tile','partialEdgeEndTaperPx':{'1x':8,'2x':16},'centerMode':'transparent' if stem.startswith('F1') else 'stretch',
            '1x':{'size':list(assets[stem][0].size),'insets':list(one)},
            '2x':{'size':list(im.size),'insets':list(insets)},
        }
        if emissive is not None:
            pair(emissive,stem+'_glow')
            manifest['assets'][stem]['glow'] = stem+'_glow'
    for stem, im in zip(FRAME_IDS,(f1,u1,p1,m1)):
        insets = (64,64,64,64) if not stem.startswith('M1') else (64,26,64,26)
        final = rebuild(im,insets,stem[:2])
        store(stem,final,insets,green_gems(final) if stem.startswith('F1') else None)
    buttons,glow = render_buttons()
    pair(glow,'U2_hover_glow')
    for state, im in buttons.items():
        name = 'U2_'+state
        pair(im,name)
        insets = (68,40,68,32) if state == 'pressed' else (68,36,68,36)
        final = rebuild(im,insets,'U2')
        store(name+'_9slice',final,insets)
        if state == 'hover':
            # Re-use the identical edge algorithm on the brightness field without
            # manufacturing opaque green at its center.
            final_glow = rebuild(glow,insets,'U2',emissive=True)
            pair(final_glow,name+'_9slice_glow')
            manifest['assets'][name+'_9slice']['glow'] = name+'_9slice_glow'
    pips()
    dump(manifest, OUT/'slices.json')
    return assets


def icon_art():
    s = 4
    def canvas():
        return Image.new('RGBA',(112*s,112*s))
    def coords(seq):
        return tuple(round(k*s) for k in seq)
    def ellipse(d, box, color, outline=None, width=1):
        d.ellipse(coords(box),fill=color,outline=outline,width=width*s)
    out = {}
    fire=canvas(); d=ImageDraw.Draw(fire)
    # Curved tapered comet with hand-picked nested temperatures.
    for path,color in [
        ([(17,18),(46,28),(55,19),(59,36),(80,31),(95,50),(100,68),(93,88),(79,100),(57,100),(38,92),(31,78),(25,57)], '#2f140f'),
        ([(20,21),(49,32),(53,23),(57,42),(77,33),(93,50),(97,69),(89,86),(76,97),(57,97),(40,87),(34,75),(29,54)], '#e85220'),
        ([(28,28),(49,40),(53,35),(60,50),(74,43),(88,53),(93,68),(86,83),(73,94),(55,92),(44,84),(37,71)], '#ff9e29'),
        ([(48,49),(60,55),(72,50),(85,58),(89,67),(83,82),(71,90),(58,88),(48,81),(43,68)], '#ffda70'),
        ([(56,60),(70,55),(80,61),(81,74),(71,83),(59,81),(53,73)], '#fff2aa')]:
        d.polygon([coords(p) for p in path],fill=color)
    ellipse(d,(76,15,82,21),'#ffac52'); ellipse(d,(17,51,22,56),'#f58436')
    out['fireball']=fire
    swirl=canvas(); d=ImageDraw.Draw(swirl)
    xy=[]; widths=[]
    for i in range(193):
        u=i/192; an=(-0.32+u*2.35)*math.tau; r=43*(1-u)**1.19
        xy.append((57+r*math.cos(an),56+r*math.sin(an)))
        widths.append((1.5+8.1*math.sin(u*math.pi)**0.65)*(1.0-0.28*u))
    for (x,y),r in zip(xy,widths):
        ellipse(d,(x-r-2,y-r-2,x+r+2,y+r+2),'#26132e')
    for i,((x,y),r) in enumerate(zip(xy,widths)):
        u=i/192; c=(int(145+103*u),int(80+93*u),int(211+43*u),255)
        ellipse(d,(x-r,y-r,x+r,y+r),c)
        if 0.17 < u < 0.85:
            ellipse(d,(x-r*.42,y-r*.72,x+r*.43,y-r*.19),(223,160,249,255))
    for x,y,r in [(20,28,2.1),(92,29,2.9),(93,78,1.7)]:
        ellipse(d,(x-r,y-r,x+r,y+r),'#e6adff')
    out['swirl']=swirl
    toad=canvas(); d=ImageDraw.Draw(toad)
    ellipse(d,(13,13,99,99),'#102623','#a8a266',2)
    with Image.open(CITADEL/'symbols'/'T_hex_toad.png') as src:
        # Exclude the blank multiplier sign and raised hands; a round mask
        # crops the residual upper arms and lower body without a square edge.
        face=resized(src.convert('RGBA').crop((310,398,711,799)),(80*s,80*s))
    mask=Image.new('L',face.size); ImageDraw.Draw(mask).ellipse((0,0,80*s-1,80*s-1), fill=255)
    face.putalpha(ImageChops.multiply(face.getchannel('A'),mask))
    toad.alpha_composite(face,(16*s,16*s)); out['toad']=toad
    smoke=canvas(); d=ImageDraw.Draw(smoke)
    for box,shade in [((19,50,60,84),'#91859f'),((49,56,93,88),'#8b809b'),((43,23,83,69),'#c0b5d1'),((64,40,98,74),'#a99ab8'),((28,36,65,75),'#b9adc6'),((43,51,83,85),'#c2b7d0')]:
        ellipse(d,box,shade,'#504756',2)
        x,y,r,b=box
        d.arc(coords((x+4,y+3,r-4,b-3)),204,295,fill='#e0d7ea',width=2*s)
    ellipse(d,(78,21,92,34),'#b7acc9','#504756',2)
    ellipse(d,(90,12,96,18),'#b7acc9')
    out['smoke']=smoke
    return {name:resized(im,(112,112)) for name,im in out.items()}


def pointer_art():
    s=3
    im=Image.new('RGBA',(448*s,448*s));d=ImageDraw.Draw(im)
    pts=[(x*s,y*s) for x,y in [(209,12),(234,13),(250,34),(259,60),(260,75),(233,55),(220,50),(211,32)]]
    d.polygon([(x+3*s,y+3*s) for x,y in pts],fill=(4,1,5,180))
    d.polygon(pts,fill='#9c5f2a',outline='#301919',width=3*s)
    d.polygon([(x*s,y*s) for x,y in [(213,15),(231,16),(245,33),(256,65),(235,48),(226,42)]],fill='#f3c97a')
    d.line([(231*s,16*s),(245*s,33*s),(256*s,65*s)],fill='#fff2b3',width=2*s)
    d.ellipse((211*s,14*s,234*s,37*s),fill='#43251c',outline='#d19958',width=2*s)
    d.ellipse((217*s,19*s,229*s,31*s),fill='#e0ae68',outline='#673e25',width=s)
    d.ellipse((219*s,20*s,222*s,23*s),fill='#fff0ab')
    return resized(im,(448,448))


def wheel_assets():
    WHEEL.mkdir(exist_ok=True)
    # The original rim is measured around (512,512), with its high-opacity
    # perimeter at radius 440. Keep its antialiasing inside a 452 px envelope.
    q=np.array(raw('W1').convert('RGBA'),dtype=np.float32)
    yy,xx=np.mgrid[:1024,:1024]; x=xx-511.5;y=yy-511.5;r=np.hypot(x,y)
    theta=np.arctan2(x,-y) % math.tau
    sample=(x < -104)&(y > 103)&(r > 144)&(r < 337)&(q[:,:,3] > 146)&(q[:,:,0]<32)
    samples=q[sample,:3]
    lo,hi=np.percentile(samples,[23,80],axis=0)
    lo=np.maximum(lo,[3,24,19]); hi=np.maximum(hi,[9,53,38])
    # Remove the surviving field from the stator too: retain gold rim, cross,
    # and hub with their gem/deboss detail. Colored edge pixels under the gold
    # melt into new enamel rather than leaving a dark SW-only contact shadow.
    reg=(r>154)&(r<361)&(np.abs(x)>58)&(np.abs(y)>58)
    gold=np.clip((q[:,:,0]-q[:,:,2]-12)/27,0,1)
    q[:,:,3] *= np.where(reg,gold,1)*smooth((451-r)/6)
    q[q[:,:,3]<2]=0
    # Rebuild all segment fields from the measured emerald palette. The
    # disc extends under the rim, making it watertight at any angle.
    angle=theta%(math.pi/2); f=smooth((r-120)/230)
    light=np.clip((1-f)*0.65 + 0.26*np.sin(2*angle)**1.4 + 0.06*np.cos(5*theta + r*.045),0,1)
    grain=(np.sin(x*.18+y*.10)+np.sin(x*.052-y*.113))*.58
    enamel_rgb=lo+light[:,:,None]*(hi-lo)+grain[:,:,None]
    enamel=rgba(enamel_rgb,smooth((382-r)/3)*255)
    def norm(im):
        return resized(im.crop((49,49,975,975)),(448,448))
    enamel=norm(enamel); static=norm(rgba(q[:,:,:3],q[:,:,3]))
    icons=icon_art(); pointer=pointer_art(); disc=enamel.copy()
    disc_glow=Image.new('RGBA',disc.size)
    flare_layers={}; icon_positions={}
    for i,(name,icon) in enumerate(icons.items()):
        a=math.radians(45+90*i); cx,cy=round(224+115*math.sin(a)),round(224-115*math.cos(a))
        icon_positions[name]=[cx/2,cy/2]
        disc.alpha_composite(icon,(cx-56,cy-56))
        pair(icon,'icon_'+name,WHEEL)
        if name in ('fireball','swirl'):
            m=np.asarray(icon.getchannel('A').filter(ImageFilter.GaussianBlur(5)),dtype=float)
            glow=intensity(icon,(255,139,32) if name=='fireball' else (195,82,255),m*.53)
            pair(glow,'icon_'+name+'_glow',WHEEL)
            disc_glow.alpha_composite(glow,(cx-56,cy-56))
        wx=x*448/926; wy=y*448/926; wr=np.hypot(wx,wy)
        dt=(theta-a+math.pi)%math.tau-math.pi
        wedge=smooth((0.74-np.abs(dt))/0.24)*smooth((wr-53)/24)*smooth((179-wr)/24)
        gauss=np.exp(-(((wx-(cx-224))/31)**2+((wy-(cy-224))/34)**2))*0.25
        tint=[(255,178,54),(201,112,255),(108,255,132),(190,181,237)][i]
        flare=norm(rgba(np.broadcast_to(tint,(1024,1024,3)),np.minimum(0.9,wedge*.56+gauss)*255))
        flare_layers[name]=flare
        pair(flare,'flare_'+name+'_glow',WHEEL)
    layers={'rim_spokes_hub':static,'enamel_fields':enamel,'segment_disc':disc,'pointer':pointer,
            'rim_spokes_hub_glow':green_gems(static),'segment_disc_glow':disc_glow}
    for name, im in layers.items():
        pair(im,name,WHEEL)
    return layers,flare_layers,icon_positions


FPS=60
NFRAMES=192
DEMO_SEGMENT='fireball'
BEATS={'windup':12,'spinUp':34,'overshoot':134,'settle':151,'flareStart':148,'flarePeak':164,'end':191}


def motion():
    # Piecewise integrated velocity: smooth acceleration, long ease-out,
    # then a slower 12-degree counterstroke. The demo winner is predetermined.
    target=4*360-90*SEGMENTS.index(DEMO_SEGMENT)
    launch=BEATS['windup']; peak=BEATS['spinUp']; over=BEATS['overshoot']; end=BEATS['settle']
    angles=[]
    ramp=(peak-launch)/2
    coast=(over-peak)/2.42
    for f in range(NFRAMES):
        if f<=launch:
            angle=-10*math.sin(math.pi*f/launch)**2
        elif f<=peak:
            u=(f-launch)/(peak-launch)
            angle=(target+12)*(peak-launch)*(u**3-.5*u**4)/(ramp+coast)
        elif f<=over:
            u=(f-peak)/(over-peak)
            angle=(target+12)*(ramp+coast*(1-(1-u)**2.42))/(ramp+coast)
        else:
            angle=target+12*(1-smooth((f-over)/(end-over)))
        angles.append(float(angle))
    ticks=[f for f in range(launch+1,over+1) if math.floor(angles[f]/90)>math.floor(angles[f-1]/90)]
    poses=[]
    for f, angle in enumerate(angles):
        # Use the most recent tick, not a summed curve that would hit the stop
        # harder just because high-speed ticks are grouped close together.
        dt=f-max((k for k in ticks if k<=f),default=-100)
        tick=0 if dt>=10 else 18*math.exp(-dt/3.7)*math.sin((dt+1)*0.65)
        flare=smooth((f-BEATS['flareStart'])/(BEATS['flarePeak']-BEATS['flareStart']))*(1-0.7*smooth((f-BEATS['flarePeak'])/24))
        poses.append({'clockwiseDeg':round(angle,5),'pointerClockwiseDeg':round(tick,5),'flare':round(float(flare),5)})
    return poses,ticks


def additive(im,light,power):
    base=np.array(im,dtype=np.float32)
    lit=np.asarray(light,dtype=np.float32)
    signal=(lit[:,:,3:4]/255)*power
    return rgba(base[:,:,:3]+lit[:,:,:3]*signal,base[:,:,3])


def wheel_frame(layers,flare_layers,pose):
    a=pose['clockwiseDeg']; af=pose['flare']; tick=pose['pointerClockwiseDeg']
    disc=layers['segment_disc'].rotate(-a,resample=Image.Resampling.BICUBIC,center=(224,224))
    if af:
        lit=flare_layers[DEMO_SEGMENT].rotate(-a,resample=Image.Resampling.BICUBIC,center=(224,224))
        disc=additive(disc,lit,af*0.66)
    disc.alpha_composite(layers['rim_spokes_hub'])
    pointer=layers['pointer'].rotate(-tick,resample=Image.Resampling.BICUBIC,center=(222,25))
    disc.alpha_composite(pointer)
    return disc


def preview_matte(im):
    # Opaque matte for widely-compatible preview codecs, not part of the rig.
    out=Image.new('RGB',im.size,(17,19,30)); out.paste(im,(0,0),im.getchannel('A')); return out


def ffmpeg_bin():
    exe=os.getenv('FFMPEG') or shutil.which('ffmpeg')
    if exe:
        return exe
    local=Path(os.environ.get('LOCALAPPDATA',''))/'hermes'/'tools'
    exe=next(iter(sorted(local.glob('ffmpeg-*/bin/ffmpeg.exe'),reverse=True)),None)
    if exe:
        return str(exe)
    raise RuntimeError('ffmpeg not found; add it to PATH or set FFMPEG')


def animation(layers,flare_layers,icon_positions):
    poses,ticks=motion()
    dump({'fps':FPS,'frameCount':NFRAMES,'durationSeconds':NFRAMES/FPS,
          'pivotPx':{'1x':[112,112],'2x':[224,224]},'tickerPivotPx':{'1x':[111,12.5],'2x':[222,25]},
          'perFramePoseUnit':'clockwise degrees, x right and y down','segments':list(SEGMENTS),
          'segmentCentersDeg':[45,135,225,315],'iconCentersPxAt1x':icon_positions,
          'demoChosenSegment':DEMO_SEGMENT,'demoLandingDirection':'north-east','flareGain':0.66,
          'allTargetsRotationModulo360':{'fireball':0,'swirl':270,'toad':180,'smoke':90},
          'beats':BEATS,'tickFrames':ticks,'poses':poses,
          'wheelLayers':list(layers)+['flare_'+s+'_glow' for s in SEGMENTS],
          'stackBottomToTop':['segment_disc (contains enamel and icons, rotating)',
                              'segment_disc_glow (rotating, optional additive)','selected flare (rotating, additive)',
                              'rim_spokes_hub (static)','rim_spokes_hub_glow (static, optional additive)',
                              'pointer (animated, stationary origin)'],
          'alternateAssembly':'Use enamel_fields plus the individual icons instead of segment_disc, not both.',
          'previewAudio':False,'videoMatteRGB':[17,19,30]}, WHEEL/'spin.json')
    frames=WHEEL/'frames'; frames.mkdir(exist_ok=True)
    (frames/'.gitignore').write_text('*\n!.gitignore\n',encoding='utf-8')
    expected={f'{f:04d}.png' for f in range(NFRAMES)}
    for stale in frames.glob('[0-9][0-9][0-9][0-9].png'):
        if stale.name not in expected:
            stale.unlink()
    # Feed raw opaque RGB directly to ffmpeg; PNGs are the alpha sequence.
    exe=ffmpeg_bin()
    cmd=[exe,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-video_size','448x448',
         '-framerate',str(FPS),'-i','-','-c:v','libx264','-preset','fast','-crf','15','-pix_fmt','yuv420p',
         '-movflags','+faststart',str(WHEEL/'spin.mp4')]
    sheet=Image.new('RGB',(1024,538),(17,19,30)); sd=ImageDraw.Draw(sheet)
    ticker_key=max(range(44,65),key=lambda f:abs(poses[f]['pointerClockwiseDeg']))
    keys=[0,6,32,ticker_key,91,BEATS['overshoot'],BEATS['settle'],BEATS['flarePeak']]
    names=['Start','Wind-up','Acceleration','Tick','Deceleration','Overshoot','Settle','Flare peak']
    font=serif(19)
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
        assert enc.stdin is not None
        for f,pose in enumerate(poses):
            frame=wheel_frame(layers,flare_layers,pose)
            save(resized(frame,(224,224)),frames/f'{f:04d}.png')
            enc.stdin.write(preview_matte(frame).tobytes())
            if f in keys:
                i=keys.index(f); x=i%4*256;y=i//4*269
                sheet.paste(preview_matte(resized(frame,(224,224))),(x+16,y+29))
                sd.text((x+16,y+9),f'{f:03d}  {names[i]}',font=font,fill='#dcc790')
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError('MP4 encoding failed')
    save(sheet,WHEEL/'QA_spin.png')
    subprocess.run([exe,'-hide_banner','-loglevel','error','-y','-i',str(WHEEL/'spin.mp4'),'-filter_complex',
                    'fps=50,scale=320:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4',
                    '-loop','0',str(WHEEL/'spin.gif')],check=True)


def build_wheel(make_animation):
    layers,flares,positions=wheel_assets()
    initial=wheel_frame(layers,flares,{'clockwiseDeg':0,'pointerClockwiseDeg':0,'flare':0})
    pair(initial,'W1_spell_wheel',WHEEL)
    glow=layers['segment_disc_glow'].copy()
    for blocker in ('rim_spokes_hub','pointer'):
        glow.putalpha(ImageChops.multiply(glow.getchannel('A'),ImageChops.invert(layers[blocker].getchannel('A'))))
    glow.alpha_composite(layers['rim_spokes_hub_glow'])
    pair(glow,'W1_spell_wheel_glow',WHEEL)
    if make_animation:
        animation(layers,flares,positions)
    return resized(initial,(224,224))


def main():
    import sys
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skip-animation',action='store_true',help='Rebuild static exports and proofs only')
    args=parser.parse_args()
    assets=build_ui_assets()
    wheel=build_wheel(not args.skip_animation)
    proofs(sys.modules[__name__], assets, wheel)
    print('Croakmancer UI exports and proof sheets rebuilt in',OUT)


if __name__=='__main__':
    main()
