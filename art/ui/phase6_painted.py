"""Finishing and motion for the supplied phase 6 paintings. No generator calls."""
import json
import math
import random
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer
from psd_tools.constants import BlendMode

from ui_proofs import load, text

CARDS = ('B1_bribe_the_king', 'B2_royal_backfire')
TIERS = ('bronze', 'silver', 'gold', 'rainbow')
NAMES = ('Big Hex', 'Mega Hex', 'Epic Hex', 'CROAKMANCER')
G2 = 'G2_bigwin_'
INSETS = (112, 56, 112, 50)
FPS = 60
FRAMES = 240
BEATS = (10, 72, 124, 174)
PALETTE = ((255, 156, 102), (170, 222, 255), (255, 211, 112), (211, 156, 255))
PARTICLES = ((15, 3), (20, 4), (27, 5), (37, 7))


def psd(path, art, glow, *layers):
    doc = PSDImage.new('RGBA', art.size)
    for image, name in layers or ((art, 'Painted base'),):
        PixelLayer.frompil(image, doc, name=name)
    emission = PixelLayer.frompil(glow, doc, name='Additive glow')
    emission.blend_mode = BlendMode.LINEAR_DODGE
    emission.visible = False
    doc.save(path)


def channel(im, amount, radius):
    light = Image.fromarray(np.uint8(np.clip(amount, 0, 1)*255))
    bloom = np.asarray(light.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32)
    return np.clip(np.asarray(light)*.70 + bloom*.38, 0, 255)


def cleaned(kit, im):
    q = np.array(im.convert('RGBA'), dtype=np.float32)
    q[..., 3] = np.clip((q[..., 3]-14)*(255/223), 0, 255)
    q[q[..., 3] == 0] = 0
    return kit.rgba(q[..., :3], q[..., 3])


def painted_icons(kit, toad):
    fire = cleaned(kit, kit.raw('W1i_fire')).crop((179, 120, 885, 864))
    swirl = kit.raw('W1i_swirl').convert('RGBA').crop((166, 170, 850, 854))
    yy, xx = np.mgrid[:684, :684]
    a = kit.smooth((336-np.hypot(xx-341.5, yy-341.5))/8)
    swirl.putalpha(Image.fromarray(np.uint8(255*a)))
    smoke = kit.raw('W1i_smoke').convert('RGBA')
    q = np.array(smoke, dtype=np.float32)
    # Cloud and its warm rim are brighter than the purple field. Constrain the
    # key to a hand-set outline inside the gold arch, keeping the spark attached.
    m = Image.new('L', smoke.size)
    ImageDraw.Draw(m).polygon([(520, 118), (700, 120), (828, 207), (866, 408),
        (919, 498), (858, 734), (728, 839), (522, 872), (291, 773),
        (182, 688), (130, 522), (181, 410), (208, 285), (370, 189)], fill=255)
    y = q[..., :3] @ np.array([.25, .57, .18])
    a = kit.smooth((y-36)/28) * (np.asarray(m.filter(ImageFilter.GaussianBlur(5)))/255)
    # The smoke is one connected shape; rule out detached fragments of its arch.
    cloud = Image.fromarray(np.uint8(a>.34)*255).copy()
    ImageDraw.floodfill(cloud, (510,440), 127)
    attached = Image.fromarray(np.uint8(np.asarray(cloud)==127)*255).filter(ImageFilter.MaxFilter(11))
    a *= np.asarray(attached.filter(ImageFilter.GaussianBlur(2)))/255
    # Remove the dark-violet backing from the partly transparent edge, not the interior.
    rgb = np.array([23, 12, 37]) + (q[..., :3]-[23, 12, 37])/np.maximum(.35, a[..., None])
    smoke = kit.rgba(rgb, a*255).crop((114, 111, 922, 884))
    def fit(im, max_size):
        im.thumbnail((max_size, max_size), kit.L)
        return kit.place(im, (112, 112), ((112-im.width)//2, (112-im.height)//2))
    return {'fireball': fit(fire, 106), 'swirl': fit(swirl, 100),
            'toad': toad, 'smoke': fit(smoke, 106)}


def icon_glow(kit, name, icon):
    r, g, b, a = np.moveaxis(np.asarray(icon, dtype=np.float32), -1, 0)
    if name == 'fireball':
        hot, tint = (g-82)/117, (255, 151, 49)
    elif name == 'swirl':
        hot, tint = (b-78)/154, (183, 101, 255)
    else:
        hot, tint = (r-b-8)/67, (255, 184, 103)
    return kit.intensity(icon, tint, channel(icon, np.clip(hot, 0, 1)*a/255, 4))


def cards(kit):
    dest = kit.ART/'buy_cards'
    source = load(kit.OUT/'F1_reel_frame_9slice_2x.png')
    light = load(kit.OUT/'F1_reel_frame_9slice_glow_2x.png')
    size = (640, 960)
    frame = kit.resized(kit.nine(source, (960, 1440), (64,)*4, 2), size)
    gems = kit.resized(kit.nine(light, (960, 1440), (64,)*4, 2), size)
    yy, xx = np.mgrid[:960, :640]
    card_im = kit.resized(kit.raw('B1').crop((51, 103, 798, 1218)), size)
    storm = kit.resized(kit.raw('B2').crop((57, 421, 790, 1217)), (640, 672))
    sky = kit.resized(kit.raw('B2').crop((69, 70, 779, 375)), (640, 404))
    sky = sky.filter(ImageFilter.GaussianBlur(14))
    seam = Image.new('RGB', size)
    seam.paste(sky, (0, 0))
    seam.paste(storm, (0, 288))
    seam.paste(storm.crop((0, 0, 640, 116)), (0, 288),
               Image.fromarray(np.uint8(255*kit.smooth((yy[:116]-6)/96))))
    # Restore the uncut sky under the feathered start of the storm illustration.
    seam.paste(sky.crop((0, 288, 640, 404)), (0, 288),
               Image.fromarray(np.uint8(255*(1-kit.smooth((yy[:116]-4)/101)))))
    for i, (plate, stem) in enumerate(zip((card_im, seam), CARDS)):
        q = np.asarray(plate, dtype=np.float32)
        shade = (1-kit.smooth((yy-175)/175)) * (.48 + .10*np.exp(-((xx-320)/214)**2))
        q = q*(1-shade[..., None])
        # Leave the art as a separate clipped plate under the common F1 trim.
        inset = np.maximum(np.maximum(13-xx, xx-626), np.maximum(13-yy, yy-946))
        alpha = 255*kit.smooth((4-inset)/5)
        plate = kit.rgba(q, alpha)
        full = Image.alpha_composite(plate, frame)
        r, g, b = np.moveaxis(q, -1, 0)
        if i == 0:
            hot = np.clip((g-100)/144, 0, 1)*np.clip((r-b-10)/106, 0, 1)*kit.smooth((yy-645)/155)
            rgb = (255, 193, 76)
        else:
            hot = np.clip((g-119)/124, 0, 1)*np.clip((g-np.minimum(r,b)-13)/123, 0, 1)*kit.smooth((yy-287)/76)
            rgb = (126, 255, 103)
        glow = kit.intensity(full, rgb, channel(full, hot*alpha/255, 12))
        glow.alpha_composite(gems)
        kit.pair(full, stem, dest)
        kit.pair(glow, stem+'_glow', dest)
        psd(dest/(stem+'.psd'), full, glow, (plate, 'Illustration'), (frame, 'Shared stone and gold frame'))


def emblem(kit, dest):
    src = cleaned(kit, kit.raw('G1'))
    q = np.asarray(src, dtype=np.float32)
    # The take dropped opacity in the painted shadow behind the crossed wands.
    # Restore only that interior of the robe, not the open gaps above the ermine.
    torso = Image.new('L', src.size)
    ImageDraw.Draw(torso).polygon([(316,594),(411,550),(516,572),(615,550),
        (709,593),(780,733),(758,798),(654,829),(368,829),(269,798),(250,748)],fill=255)
    a = np.maximum(q[...,3], np.asarray(torso.filter(ImageFilter.GaussianBlur(11))))
    src = kit.rgba(q[...,:3],a)
    r, g, b, a = np.moveaxis(np.asarray(src, dtype=np.float32), -1, 0)
    yy, xx = np.mgrid[:1024, :1024]
    crown = np.exp(-((xx-514)/158)**4-((yy-155)/147)**4)*kit.smooth((264-yy)/25)
    ends = np.maximum.reduce([np.exp(-((xx-131)/120)**4-((yy-367)/100)**4),
                      np.exp(-((xx-896)/115)**4-((yy-375)/101)**4),
                      np.exp(-((xx-247)/62)**4-((yy-770)/55)**4),
                      np.exp(-((xx-766)/68)**4-((yy-775)/55)**4)])
    hot = np.clip((g-np.maximum(r,b)-9)/88, 0, 1)*np.clip((g-70)/125, 0, 1)*np.maximum(crown,ends)*a/255
    emerald = kit.intensity(src, (81,255,149), channel(src, hot, 13))
    violet = np.clip((b-g-29)/87, 0, 1)*np.clip((r-80)/129, 0, 1)*ends*(a/255)
    emerald.alpha_composite(kit.intensity(src, (217,113,255), channel(src, violet*.65, 12)))
    kit.pair(src, 'G1_emblem', dest)
    kit.pair(emerald, 'G1_emblem_glow', dest)
    psd(dest/'G1_emblem.psd', src, emerald)


def hsv_rgb(h, s, v):
    """Standard HSV to RGB, vectorized, h/s/v in 0..1 (arrays broadcast)."""
    h = np.clip(h, 0, 0.999999) * 6
    i = np.floor(h)
    f = h - i
    p = v * (1 - s)
    q = v * (1 - s * f)
    t_ = v * (1 - s * (1 - f))
    conds = [i == k for k in range(6)]
    r = np.select(conds, [v, q, p, p, t_, v], default=v)
    g = np.select(conds, [t_, v, v, q, p, p], default=t_)
    b = np.select(conds, [p, p, t_, v, v, q], default=p)
    return r, g, b


def tint_metal(kit, im, tier, origin):
    q = np.asarray(im, dtype=np.float32)
    r, g, b, a = np.moveaxis(q, -1, 0)
    metal = kit.smooth((r-g+2)/22)*kit.smooth((r-b)/30)
    luma = .31*r+.54*g+.15*b
    if tier == 'bronze':
        new = luma[...,None]*[1.10,.68,.51]+[4,1,0]
    elif tier == 'silver':
        new = luma[...,None]*[.88,1.02,1.14]+[0,4,10]
    elif tier == 'rainbow':
        y, x = np.mgrid[:im.height, :im.width]
        # Hue sweeps the full visible spectrum along the unrolled scrollwork,
        # red at the left rail through orange, gold, green, blue to violet at
        # the right rail. Value keeps the original relief so the sculpt still
        # reads; a slow sheen band rides the metal for lighting-driven
        # variation without flattening the rainbow into a solid gradient.
        hue = np.clip(origin[None,:]*0.80 + (luma/255-.5)*.04 + (y/(im.height-1)-.5)*.04, 0, 1)
        value = np.clip(luma/255*1.08, 0, 1)
        rC, gC, bC = hsv_rgb(hue, 0.86, value)
        sheen = np.cos((origin[None,:]*2.1 + y/(im.height-1)*.6 + luma/255*.5)*math.tau)
        rgb = np.stack([rC, gC, bC], axis=-1)
        new = np.clip(rgb*255*(1+.14*sheen[...,None]) + (1+sheen[...,None])*6, 0, 255)
    else:
        new = q[..., :3]
    rgb = q[..., :3]*(1-metal[...,None]) + new*metal[...,None]
    return kit.rgba(rgb, a), metal


def compact_banner(kit, src):
    # Keep both sculpted toad ends at native proportions. The repeatable rails
    # come from a clean strip left of the central jewel, not a squashed full image.
    left = np.array(src.crop((0, 0, 112, 256)))
    right = np.array(src.crop((src.width-112, 0, src.width, 256)))
    mid = np.array(src.crop((240, 0, 256, 256)))
    mid = np.concatenate((mid, mid[:, ::-1]), axis=1)
    # Fade the narrow terminal edges of each end to the same rail profile.
    phase = kit.smooth(np.linspace(0, 1, 17))[None, :, None]
    left[:, -17:] = kit.mix(left[:, -17:], np.repeat(mid[:, :1], 17, 1), phase)
    right[:, :17] = kit.mix(right[:, :17], np.repeat(mid[:, -1:], 17, 1), phase[:, ::-1])
    q = np.concatenate((left, mid, right), axis=1)
    # Fill pinholes only in the painted enamel, never around the ornate silhouette.
    q[INSETS[1]:256-INSETS[3], INSETS[0]:256-INSETS[2], 3] = 255
    return Image.fromarray(q, 'RGBA')


def banners(kit, dest):
    raw = cleaned(kit, kit.raw('G2')).crop((22, 87, 1354, 652))
    geom = kit.place(kit.resized(raw, (590, 250)), (590, 256), (0, 3))
    base = compact_banner(kit, geom)
    origin = np.r_[np.linspace(0, .20, 112), np.full(32, .5), np.linspace(.80, 1, 112)]
    # The glaze holds a consistent phase through the repeating rail and its joins.
    origin[92:112] = np.linspace(.17, .5, 20)
    origin[144:164] = np.linspace(.5, .83, 20)
    manifest = json.loads((kit.OUT/'slices.json').read_text(encoding='utf8'))
    previews = []
    # Derive emission from the original surface so silver/rainbow get the same
    # isolated gemstones and highlights rather than lighting the enamel field.
    r, g, b, a = np.moveaxis(np.asarray(base,dtype=np.float32), -1, 0)
    yy, xx = np.mgrid[:256,:256]
    edge = ((yy<56)|(yy>=206)|(xx<91)|(xx>=165))
    facet = kit.smooth((g-np.maximum(r,b)-10)/80)*kit.smooth((g-80)/70)*(a/255)*edge
    for name, tint in zip(TIERS,PALETTE):
        art, metal = tint_metal(kit, base, name, origin)
        spark = kit.smooth((g-114)/103)*metal*(a/255)*edge
        glow = kit.intensity(art, tint, channel(art, spark*.64, 4))
        glow.alpha_composite(kit.intensity(art, (72,255,147), channel(art, facet*.84, 5)))
        stem = G2+name+'_9slice'
        kit.pair(art, stem, dest)
        kit.pair(glow, stem+'_glow', dest)
        psd(dest/(stem+'.psd'), art, glow)
        i1 = tuple(p//2 for p in INSETS)
        manifest['assets'][stem] = {
            'directory': '../branding', 'useAspect': [4,1], 'edgeMode': 'tile',
            'partialEdgeEndTaperPx': {'1x': 8, '2x': 16}, 'centerMode': 'stretch',
            '1x': {'size':[128,128], 'insets':list(i1)},
            '2x': {'size':[256,256], 'insets':list(INSETS)}, 'glow':stem+'_glow',
        }
        previews.append((kit.nine(kit.resized(art, (128,128)), (512,128), i1),
                         kit.nine(kit.resized(glow, (128,128)), (512,128), i1)))
    kit.dump(manifest, kit.OUT/'slices.json')
    return previews


def coin(kit):
    p = Image.new('RGBA', (72,72)); d = ImageDraw.Draw(p)
    d.ellipse((6,7,66,69), fill='#673517', outline='#2e1922', width=4)
    d.ellipse((6,4,65,60), fill='#f2b449', outline='#ffc96d', width=4)
    d.ellipse((16,12,55,52), fill='#ba6923', outline='#ffdc86', width=2)
    d.polygon([(34,16),(43,24),(51,28),(42,35),(38,47),(29,38),(21,31),(29,26)], fill='#ffe496')
    d.arc((8,6,62,56), 200, 298, fill='#fff3b1', width=4)
    return p


def burst(kit, dest, previews):
    size = (768, 432)
    prefix = dest/(G2+'burst')
    folder = dest/'frames'; folder.mkdir(exist_ok=True)
    (folder/'.gitignore').write_text('/*\n!/.gitignore\n', encoding='utf8')
    keyframes = [0, 16, 27, 54, 78, 117, 130, 170, 180, 218]
    board = Image.new('RGBA', size, (17, 18, 28, 255))
    out = Image.new('RGB', (1280, 332), '#191923')
    toad = load(kit.WHEEL/'icon_toad_2x.png')
    toad = toad.crop(toad.getchannel('A').getbbox())
    coin_sprite = coin(kit)
    kit.pair(coin_sprite, G2+'particle_coin', dest)
    kit.pair(toad, G2+'particle_toad', dest)
    sprites = {'coin': coin_sprite, 'toad': toad}
    rng = random.Random(61751)
    particles = []
    for event, (start, counts) in enumerate(zip(BEATS, PARTICLES)):
        for kind, count in zip(sprites, counts):
            for j in range(count):
                side = 1 if j%2 else -1
                particles.append({'kind':kind, 'tier':event, 'start':start+rng.randrange(9),
                    'side':side, 'life':rng.randrange(27,62), 'x':rng.uniform(194,241),
                    'y':rng.uniform(-26,24), 'vx':rng.uniform(64,235), 'vy':rng.uniform(91,268),
                    'size':rng.uniform(11,26) if kind=='coin' else rng.uniform(24,42),
                    'spin':rng.uniform(-510,510), 'phase':rng.uniform(0,math.tau)})
    for k in particles:
        for field, value in k.items():
            if isinstance(value,float):
                k[field] = round(value,5)
    poses = []
    yy, xx = np.mgrid[:128,:512]
    ff = kit.ffmpeg_bin()
    cmd = [ff,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
           '-video_size','768x432','-framerate',str(FPS),'-i','-','-c:v','libx264',
           '-preset','fast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(prefix.with_suffix('.mp4'))]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        assert enc.stdin is not None
        for f in range(FRAMES):
            tier = max((i for i, beat in enumerate(BEATS) if f >= beat), default=0)
            t = f-BEATS[tier]
            appear = float(kit.smooth(f/16))
            scale = .55+.45*appear+.135*math.exp(-((f-17)/6.5)**2)-.038*math.exp(-((f-28)/5)**2)
            if tier:
                scale += .079*math.exp(-((t-6)/5.3)**2)-.023*math.exp(-((t-17)/4.4)**2)
            alpha = float(kit.smooth(f/12))
            flash = (math.sin(math.pi*(t+1)/14)**2)*(.44+.065*tier) if 0<=t<13 else 0
            sweep = -100+712*float(kit.smooth((t-5)/27))
            poses.append({'tier':TIERS[tier], 'scale':round(scale,5), 'alpha':round(alpha,5),
                          'flash':round(flash,5), 'sweepX':round(sweep,3)})
            art, light = previews[tier]
            # Light is added on the ornament only; never white out the board or value area.
            art = kit.additive(art, light, .28+flash)
            pq = np.array(art,dtype=np.float32)
            r, g, b = np.moveaxis(pq[:,:,:3],-1,0)
            spec = kit.smooth((np.maximum(r,b)-g+12)/30)*kit.smooth((np.maximum(r,b)-67)/116)
            envelope = np.exp(-((xx+.62*(yy-64)-sweep)/(18+tier*3))**2)
            mask = spec*envelope*(.34+.06*tier)
            pq[:,:,:3] += mask[...,None]*np.array(PALETTE[tier])
            art = kit.rgba(pq[:,:,:3],pq[:,:,3]*alpha)
            art = kit.resized(art, (round(512*scale),round(128*scale)))
            frame = Image.new('RGBA', size)
            ray = Image.new('RGBA', size)
            draw = ImageDraw.Draw(ray)
            for j in range(4+tier*2):
                angle = j*math.tau/(4+tier*2)+tier*.29
                x,y = math.cos(angle),math.sin(angle)
                radius = 154+tier*24+(j%3)*34
                c = (*PALETTE[tier],round(101*flash))
                draw.polygon([(384,216),(384+radius*x-7*y,216+radius*y+7*x),
                    (384+(radius+32)*x,216+(radius+32)*y),(384+radius*x+7*y,216+radius*y-7*x)],fill=c)
            frame.alpha_composite(ray.filter(ImageFilter.GaussianBlur(3)))
            frame.alpha_composite(art, ((768-art.width)//2,(432-art.height)//2))
            for p in particles:
                age = f-p['start']
                if not 0 <= age < p['life']:
                    continue
                sec = age/FPS
                x = 384+p['side']*(p['x']+p['vx']*sec)
                y = 216+p['y']-p['vy']*sec+330*sec*sec
                opacity = float(kit.smooth(age/4)*(1-kit.smooth((age/p['life']-.63)/.37)))
                turn = p['spin']*sec
                width = p['size']*(.25+.75*abs(math.cos(p['phase']+14*sec))) if p['kind']=='coin' else p['size']
                sprite = kit.resized(sprites[p['kind']],(max(1,round(width)),round(p['size'])))
                sprite = sprite.rotate(turn, Image.Resampling.BICUBIC, expand=True)
                sprite.putalpha(sprite.getchannel('A').point(lambda a:round(a*opacity)))
                frame.alpha_composite(sprite,(round(x-sprite.width/2),round(y-sprite.height/2)))
            frame.save(folder/f'{f:04d}.png', compress_level=3)
            matte = Image.alpha_composite(board,frame).convert('RGB')
            enc.stdin.write(matte.tobytes())
            if f in keyframes:
                i=keyframes.index(f); x=i%5*256; y=i//5*166
                out.paste(kit.resized(matte,(256,144)), (x,y+22))
                text(out,(x+7,y+3),f'{f:03d} / {TIERS[tier]}',15)
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError('G2 MP4 encoding failed')
    kit.save(out, dest/'QA_G2_burst.png')
    subprocess.run([ff,'-hide_banner','-loglevel','error','-y','-i',str(prefix.with_suffix('.mp4')),
                   '-filter_complex','fps=50,scale=576:-1:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4',
                   '-loop','0',str(prefix.with_suffix('.gif'))],check=True)
    kit.dump({'fps':FPS,'frameCount':FRAMES,'durationSeconds':FRAMES/FPS,'canvasPx':list(size),
              'bannerSizePx':[512,128],'originPx':[384,216],'emptyCenter':True,'previewAudio':False,
              'tierBeats':[{'tier':k,'engineTitle':n,'frame':f,'coins':p[0],'toads':p[1]} for k,n,f,p in zip(TIERS,NAMES,BEATS,PARTICLES)],
              'poses':poses,'particles':particles,'particleGravityPxPerSecond2':660,
              'engine':{'trigger':'win > bet','skip':'tap','turboDurationMultiplier':.5,
                        'reducedMotion':{'flash':False,'sweep':False,'particles':False,'scale':False},
                        'speakerCues':'not included','drawValueAndTitle':'engine only'}},prefix.with_suffix('.json'))


def build(kit, animate):
    dest = kit.ART/'branding'
    cards(kit)
    emblem(kit,dest)
    previews = banners(kit,dest)
    if animate:
        burst(kit,dest,previews)
    return previews
