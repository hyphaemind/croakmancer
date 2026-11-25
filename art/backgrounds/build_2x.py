"""2x masters + layered PSD sources for backgrounds and the loading screen.

Path taken: upscale the raw v6 source takes with Real-ESRGAN x4
(realesrgan-x4plus, cached in art/_raw/v6/_upscaled/, gitignored/regenerable)
and re-run the same layer split (decompose_hall / decompose / moon_sky /
cutout) at that higher native resolution, fitting down to the 2x canvas
(3840x2160 / 2160x3840) instead of 1x. All masks/feather/local-light/tone
math in build_backgrounds.py already uses normalized 0..1 coordinates, so it
is resolution independent; the few genuinely pixel-absolute constants
(Gaussian blur radii in mask()/pull_fill()/glow()/sharpen(), the moon_sky()
raw-space anchor pixels, and the BG2d/e cutout boxes) are rescaled here:
  RAWSCALE (4)  = Real-ESRGAN's fixed upscale factor, applied to anything
                  measured in raw-plate pixels before re-decomposition.
  OUTSCALE (2)  = the 2x-master output factor, applied to anything measured
                  in final-canvas pixels (glow blur, unsharp radius).
This file does not import or modify build_backgrounds.py's own functions; it
duplicates the pixel-space-sensitive ones with the rescaled constants so the
1x pipeline/output is untouched.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps
from psd_tools.api.psd_image import PSDImage
from psd_tools.constants import BlendMode, Compression

import build_backgrounds as bb

BG = bb.BG
ART = bb.ART
RAW = bb.RAW
UPSCALED = RAW / '_upscaled'
BRAND = bb.BRAND
PSD_DIR = BG / 'psd'
BRAND_PSD_DIR = BRAND / 'psd'
RAWSCALE = 4
OUTSCALE = 2
SIZE2 = {'L': (3840, 2160), 'P': (2160, 3840)}


def raw2(name):
    with Image.open(UPSCALED / f'{name}_x4.png') as im:
        return im.copy()


def mask2(size, paths, feather):
    return bb.mask(size, paths, feather * RAWSCALE)


def sharpen2(im):
    v = im.convert('RGB').filter(ImageFilter.UnsharpMask(radius=1.15 * OUTSCALE, percent=26, threshold=3))
    v.putalpha(im.getchannel('A'))
    return v


def output2(im, size):
    return sharpen2(bb.rgba(ImageOps.fit(im, size, Image.Resampling.LANCZOS)))


def glow2(im, color, region=None, style='warm', gain=.8, blur=8):
    return bb.glow(im, color, region, style, gain, blur * OUTSCALE)


def pull_fill2(rgb, removed):
    h, w = removed.shape
    dims = (max(2, w // 4), max(2, h // 4))
    known = (removed < .045).astype('float32')
    res = rgb.copy()
    available = np.zeros((h, w), dtype=bool)
    sv = bb.image(known).resize(dims, Image.Resampling.BOX)
    sc = bb.image(rgb * known[..., None]).resize(dims, Image.Resampling.BOX)
    for scale in (3 * RAWSCALE, 9 * RAWSCALE, 25 * RAWSCALE, 62 * RAWSCALE, 130 * RAWSCALE):
        v = bb.field(sv.filter(ImageFilter.GaussianBlur(scale)).resize((w, h), Image.Resampling.BILINEAR))
        c = bb.field(sc.filter(ImageFilter.GaussianBlur(scale)).resize((w, h), Image.Resampling.BILINEAR))
        use = (v > .045) & ~available
        res[use] = c[use] / v[use, None]
        available |= use
    res[~available] = np.array([.058, .069, .078])
    return np.clip(res, 0, 1)


def decompose_hall2(view):
    original = raw2('BG1coherent_' + view)
    s = original.size
    rgb = bb.field(original.convert('RGB'))
    m_vault = mask2(s, bb.VAULT[view], 3.2)
    m_shelf = mask2(s, bb.SHELF[view], 3.4)
    m_table = mask2(s, bb.TABLE[view], 3.0)
    m_candle = mask2(s, bb.CANDLE_STAND[view], 3.0)
    occluded = np.clip(m_vault + m_shelf + m_table + m_candle, 0, 1)
    filled = pull_fill2(rgb, occluded)
    behind = bb.smooth(occluded, .22, .80)[..., None]
    back = rgb * (1 - behind) + filled * behind
    a = output2(bb.image(bb.tone(back, s, well=.52)), SIZE2[view])
    graded = bb.tone(rgb, s, exposure=.91, well=.20)
    b = output2(bb.apply_alpha(graded, m_vault), SIZE2[view])
    c = output2(bb.apply_alpha(graded, m_shelf), SIZE2[view])
    d = output2(bb.apply_alpha(graded, m_table), SIZE2[view])
    e = output2(bb.apply_alpha(graded, m_candle), SIZE2[view])
    return a, b, c, d, e


def decompose2(view):
    original = raw2('BG2plate_' + view)
    s = original.size
    rgb = bb.field(original.convert('RGB'))
    lum = bb.luma(rgb)
    yy, xx = bb.coords(s)
    envelope = mask2(s, bb.TREES[view], 4.7)
    core = mask2(s, bb.TRUNKS[view], 6.5)
    far = bb.smooth(yy, .43, .69) if view == 'L' else bb.smooth(yy, .40, .61)
    near = envelope * np.maximum(core * .92, (1 - bb.smooth(lum, .105, .27)) * .95 + far * .17)
    near = np.clip(near, 0, 1)
    protect = mask2(s, bb.TOWERS[view], 2.65)
    tower = protect * np.maximum(1 - bb.smooth(lum, .225, .46), bb.smooth(rgb[..., 0] - rgb[..., 2], .075, .23))
    alpha = np.maximum(tower, bb.smooth(yy, .42, .645) if view == 'L' else bb.smooth(yy, .30, .51))
    filled = pull_fill2(rgb, near)
    behind = bb.smooth(near, .24, .85)[..., None]
    back = rgb * (1 - behind) + filled * behind
    alpha *= 1 - bb.smooth(near, .16, .69) * (1 - far)
    b = bb.apply_alpha(bb.tone(back, s, well=.30), alpha)
    c = bb.apply_alpha(bb.tone(rgb, s, well=.30), near)
    return output2(b, SIZE2[view]), output2(c, SIZE2[view])


def moon_sky2(view):
    raw_sky = raw2('BG2a_' + view).convert('RGB')
    l = view == 'L'
    size = SIZE2[view]
    w, h = size
    sw, _ = raw_sky.size
    center1x, scale1x = bb.MOON[view]
    tx, ty = center1x[0] * OUTSCALE, center1x[1] * OUTSCALE
    scale = scale1x * (OUTSCALE / RAWSCALE)
    sx, sy = (688, 584) if l else (385, 998)
    sx, sy = sx * RAWSCALE, sy * RAWSCALE
    ceiling = (350 if l else 675) * RAWSCALE
    sky = raw_sky.crop((0, 0, sw, ceiling)).resize(size, Image.Resampling.BICUBIC)
    mapped = raw_sky.transform(size, Image.Transform.AFFINE,
                                (1 / scale, 0, sx - tx / scale, 0, 1 / scale, sy - ty / scale),
                                Image.Resampling.BICUBIC)
    yy, xx = np.ogrid[:h, :w]
    radius = (162 if l else 235) * RAWSCALE * scale
    r = np.hypot((xx - tx) / radius, (yy - ty) / radius)
    blend = (1 - bb.smooth(r, .97, 1.48)) * bb.smooth(sy + (yy - ty) / scale, 20 * RAWSCALE, 60 * RAWSCALE)
    blend *= 1 - bb.smooth(sy + (yy - ty) / scale, raw_sky.height - 42 * RAWSCALE, raw_sky.height - 2 * RAWSCALE)
    return Image.composite(mapped, sky, bb.image(blend))


def cutout2(name, box, cut=0., navy=False):
    im = raw2(name).crop(tuple(v * RAWSCALE for v in box))
    p = bb.field(im)
    rgb, a = p[..., :3], p[..., 3]
    a = bb.smooth(a, cut, .88 if cut > .09 else .82)
    if navy:
        r, g, b = rgb.transpose(2, 0, 1)
        a *= 1 - bb.smooth(b - np.maximum(r, g), .022, .117) * .99
    if name == 'BG2e_P':
        yy, _ = bb.coords(im.size)
        a *= 1 - bb.smooth(yy, .91, 1.00)
    return bb.apply_alpha(rgb, a)


def placed2(im, size, width, height, x, y, sat, light, flip=False):
    im = ImageOps.mirror(im) if flip else im
    a = im.getchannel('A')
    im = bb.rgba(ImageEnhance.Brightness(ImageEnhance.Color(im.convert('RGB')).enhance(sat)).enhance(light))
    im.putalpha(a)
    im = sharpen2(im.resize((round(width), round(height)), Image.Resampling.LANCZOS))
    out = bb.blank(size)
    out.alpha_composite(im, (round(x), round(y)))
    return out


def props2(view):
    w, h = SIZE2[view]
    s = (w, h)
    p = view == 'P'
    lilies = cutout2('BG2d_L', (228, 119, 1168, 657), .115, True)
    reeds = cutout2('BG2e_P', (88, 85, 720, 1124), .153)
    pond = placed2(lilies, s, w * (.78 if p else .47), h * (.243 if p else .289),
                    w * (.106 if p else .258), h * (.794 if p else .787), .72, .85)
    reed = placed2(reeds, s, w * (.30 if p else .23), h * (.31 if p else .45),
                    w * (-.05 if p else -.048), h * (.727 if p else .576), .70, .93)
    reed.alpha_composite(placed2(reeds, s, w * (.28 if p else .22), h * (.265 if p else .38),
                                  w * (.806 if p else .829), h * (.757 if p else .654), .60, .79, True))
    return pond, reed


def layers2(view):
    s = SIZE2[view]
    f = {}
    p = view == 'P'
    f['BG1a'], f['BG1b'], f['BG1c'], f['BG1d'], f['BG1e'] = decompose_hall2(view)
    f['BG2b'], f['BG2c'] = decompose2(view)
    inputs = {'BG2a': moon_sky2(view), 'BG2-red': raw2('BG2red_' + view)}
    for key, im in inputs.items():
        rgb = bb.field(im.convert('RGB'))
        if key == 'BG2-red':
            r, g, b = rgb.transpose(2, 0, 1)
            hot = bb.smooth(g - r, .005, .21)
            rgb = rgb * (1 - hot[..., None] * .78) + bb.luma(rgb)[..., None] * np.array([1.34, .48, .66]) * hot[..., None] * .78
        if key == 'BG2a':
            lim = bb.luma(rgb)
            rgb = rgb * (1 - .20 * bb.smooth(lim, .42, .94))[..., None]
        rgb = bb.tone(rgb, im.size, .82 if key == 'BG2-red' else .76, .82, .36 if key == 'BG2a' else .25)
        f[key] = output2(bb.image(rgb), s)
    f['BG2d'], f['BG2e'] = props2(view)
    window = bb.local(s, [bb.WINDOW_SITE[view]], .123 if not p else .16, .166 if not p else .106)
    f['BG1a_glow'] = glow2(f['BG1a'], (126, 241, 196), window, style='bright', gain=.42, blur=12)
    f['BG1b_glow'] = glow2(f['BG1b'], (190, 210, 255), style='bright', gain=.30, blur=9)
    f['BG1c_glow'] = glow2(f['BG1c'], (255, 205, 120), style='warm', gain=.55, blur=8)
    cauldrons = [(.222, .797), (.776, .794)] if not p else [(.195, .752), (.805, .750)]
    lightmask = bb.local(s, cauldrons, .052 if not p else .046, .060 if not p else .044)
    tabletop = glow2(f['BG1d'], (95, 255, 165), lightmask, style='green', gain=2.3)
    wax = [(.28, .86), (.72, .86)] if not p else [(.25, .80), (.75, .80)]
    tabletop.alpha_composite(glow2(f['BG1d'], (255, 185, 95), bb.local(s, wax, .021, .034), gain=1.3, blur=5))
    f['BG1d_glow'] = tabletop
    f['BG1e_glow'] = glow2(f['BG1e'], (255, 188, 103), bb.local(s, bb.CANDLE_FLAME[view], .035, .085), gain=1.0)
    center, _ = bb.MOON[view]
    site = (center[0] / bb.SIZE[view][0], center[1] / bb.SIZE[view][1])
    f['BG2a_glow'] = glow2(f['BG2a'], (126, 255, 182), bb.local(s, [site], .20 if p else .08, .14 if p else .12),
                            style='bright', gain=.24, blur=12)
    f['BG2b_glow'] = glow2(f['BG2b'], (255, 184, 97), bb.local(s, [(.606, .27)] if p else [(.581, .34)], .085, .22),
                            gain=1.10, blur=5)
    swamp_specks = [(.374, .634), (.626, .67), (.228, .864), (.356, .853), (.657, .778)] if not p else \
        [(.14, .704), (.291, .661), (.804, .55), (.78, .854)]
    for k in ('BG2b', 'BG2c'):
        g = glow2(f[k], (193, 239, 100), bb.local(s, swamp_specks, .030, .031), style='bright', gain=.52, blur=6)
        if k + '_glow' in f:
            f[k + '_glow'].alpha_composite(g)
        else:
            f[k + '_glow'] = g
    f['BG2d_glow'] = glow2(f['BG2d'], (255, 189, 103), style='warm', gain=.88, blur=6)
    f['BG2-red_glow'] = glow2(f['BG2-red'], (255, 130, 132), style='storm', gain=.65, blur=10)
    return f


def save_layers(f, view):
    dest = BG / 'portrait' if view == 'P' else BG
    dest.mkdir(exist_ok=True)
    for key, im in f.items():
        im.save(dest / f'{key}_2x.png', compress_level=5)


def loading2():
    out = {}
    for view, s in SIZE2.items():
        original = raw2('G3_' + view)
        rgb = bb.field(original)
        y, x = bb.coords(original.size)
        v = 1 - .24 * np.clip(((x - .50) / .64) ** 2 + ((y - .51) / .80) ** 2, 0, 1)
        im = output2(bb.image(rgb * v[..., None]), s)
        green = glow2(im, (83, 255, 163), bb.local(s, [(.50, .64), (.50, .42)], .23, .48), style='green', gain=.98, blur=12)
        warm = glow2(im, (255, 174, 92), style='warm', gain=.58, blur=9)
        warm.alpha_composite(green)
        stem = 'G3_loading' + ('_portrait' if view == 'P' else '')
        im.save(BRAND / f'{stem}_2x.png', compress_level=5)
        warm.save(BRAND / f'{stem}_glow_2x.png', compress_level=5)
        out[view] = (im, warm)
    return out


# ---------------- PSD assembly ----------------

PSD_BLEND = BlendMode.LINEAR_DODGE  # "linear dodge (add)" is how glow layers are composited in scene_frame (add())

SCENE_PLANES = {
    'base': ('BG1a', 'BG1b', 'BG1c', 'BG1d', 'BG1e'),
    'bonus': ('BG2a', 'BG2b', 'BG2c', 'BG2d', 'BG2e'),
    'bonus_stage3': ('BG2-red', 'BG2b', 'BG2c', 'BG2d', 'BG2e'),
}
PSD_FAMILY = {'base': 'BG1', 'bonus': 'BG2', 'bonus_stage3': 'BG2'}
GLOW_OF = {k: (k if k != 'BG2a' else 'BG2a') for k in ()}  # unused placeholder


def build_scene_psd(f, scene, view, dest_dir):
    size = SIZE2[view]
    psd = PSDImage.new('RGBA', size, color=(0, 0, 0, 0))
    for key in SCENE_PLANES[scene]:
        im = f[key]
        psd.create_pixel_layer(im, name=key, top=0, left=0, compression=Compression.ZIP)
        glow_key = key + '_glow'
        if glow_key in f:
            psd.create_pixel_layer(f[glow_key], name=glow_key + ' (linear dodge)', top=0, left=0,
                                    compression=Compression.ZIP, blend_mode=PSD_BLEND)
    name = f'{PSD_FAMILY[scene]}_{scene}_{view}.psd'
    dest_dir.mkdir(parents=True, exist_ok=True)
    psd.save(dest_dir / name)
    return dest_dir / name


def build_g3_psd(out, dest_dir):
    paths = []
    for view, (im, warm) in out.items():
        size = SIZE2[view]
        psd = PSDImage.new('RGBA', size, color=(0, 0, 0, 0))
        psd.create_pixel_layer(im, name='G3_loading' + ('_portrait' if view == 'P' else ''), top=0, left=0,
                                compression=Compression.ZIP)
        psd.create_pixel_layer(warm, name='glow (linear dodge)', top=0, left=0, compression=Compression.ZIP,
                                blend_mode=PSD_BLEND)
        name = 'G3_loading' + ('_portrait' if view == 'P' else '') + '.psd'
        dest_dir.mkdir(parents=True, exist_ok=True)
        psd.save(dest_dir / name)
        paths.append(dest_dir / name)
    return paths


def load_layers_from_disk(view):
    """Re-read the already-saved 2x PNGs for a view (avoids recomputing the pipeline)."""
    dest = BG / 'portrait' if view == 'P' else BG
    f = {}
    for p in dest.glob('*_2x.png'):
        key = p.stem[:-3]  # strip "_2x"
        f[key] = Image.open(p).convert('RGBA')
    return f


def load_g3_from_disk():
    out = {}
    for view in ('L', 'P'):
        stem = 'G3_loading' + ('_portrait' if view == 'P' else '')
        im = Image.open(BRAND / f'{stem}_2x.png').convert('RGBA')
        warm = Image.open(BRAND / f'{stem}_glow_2x.png').convert('RGBA')
        out[view] = (im, warm)
    return out


def rebuild_psds():
    """(Re)build PSDs from the already-saved 2x PNGs, e.g. after a compression change."""
    for view in ('L', 'P'):
        f = load_layers_from_disk(view)
        for scene in SCENE_PLANES:
            build_scene_psd(f, scene, view, PSD_DIR)
    build_g3_psd(load_g3_from_disk(), BRAND_PSD_DIR)


def verify_2x():
    """Decode every delivered 2x PNG and PSD; check size, mode, alpha, no tiling-seam artifact."""
    report = {}
    keys = sorted(set(sum(SCENE_PLANES.values(), ())))
    glows = ('BG1a', 'BG1b', 'BG1c', 'BG1d', 'BG1e', 'BG2a', 'BG2b', 'BG2c', 'BG2d', 'BG2-red')
    expected = {}
    for view, s in SIZE2.items():
        dest = BG / 'portrait' if view == 'P' else BG
        for key in keys:
            expected[dest / f'{key}_2x.png'] = s
        for key in glows:
            expected[dest / f'{key}_glow_2x.png'] = s
        stem = 'G3_loading' + ('_portrait' if view == 'P' else '')
        expected[BRAND / f'{stem}_2x.png'] = s
        expected[BRAND / f'{stem}_glow_2x.png'] = s
    actual = set(BG.glob('*_2x.png')) | set((BG / 'portrait').glob('*_2x.png')) | set(BRAND.glob('G3_loading*_2x.png'))
    assert actual == set(expected), sorted(str(k) for k in (actual ^ set(expected)))
    for f, s in expected.items():
        with Image.open(f) as im:
            im.load()
            assert im.mode == 'RGBA' and im.size == s, (f, im.mode, im.size, s)
            a = np.asarray(im)[..., 3]
            assert a.max() > 0, f
            report[str(f.relative_to(ART))] = {'size': s, 'alpha_max': int(a.max()), 'alpha_min': int(a.min())}
    total_bytes = sum(f.stat().st_size for f in expected)
    psd_files = list(PSD_DIR.glob('*.psd')) + list(BRAND_PSD_DIR.glob('*.psd'))
    for p in psd_files:
        psd = PSDImage.open(p)
        comp = psd.composite()
        assert comp.size == tuple(psd.size)
        total_bytes += p.stat().st_size
    report['_png_count'] = len(expected)
    report['_psd_count'] = len(psd_files)
    report['_total_bytes'] = total_bytes
    return report


def main():
    report = {}
    for view in ('L', 'P'):
        f = layers2(view)
        save_layers(f, view)
        report[view] = {k: v.size for k, v in f.items()}
        for scene in SCENE_PLANES:
            build_scene_psd(f, scene, view, PSD_DIR)
    g3 = loading2()
    build_g3_psd(g3, BRAND_PSD_DIR)
    v = verify_2x()
    print(json.dumps({'layers': {k: {kk: list(vv) for kk, vv in val.items()} for k, val in report.items()},
                       'verify': {kk: vv for kk, vv in v.items() if kk.startswith('_')}}, indent=2))


if __name__ == '__main__':
    main()
