"""Register art/_raw/v8/H1_behind.png (Croakus without the crown) to the approved
art/citadel/H1_wise.png, and build a colour-matched, feathered skin plate for the
area the crown and eye sockets occupy, reusing wise-production/build_wise.py's own
crown/eye polygon geometry as the prior mask (the real 'existing part masks').

Outputs into art/citadel/wise-production/: _hidden_plate.npy (float32 RGB, full 1024
canvas), _hidden_alpha.npy (float32 0..1), QA_hidden_plate_registration.png,
_hidden_plate_meta.json.
"""
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

HERE = Path(__file__).resolve().parent  # art/citadel/premiums
CIT = HERE.parent
WISE = CIT / 'wise-production'
sys.path.insert(0, str(WISE))
from build_wise import SRC, BASE, polygon, EYES  # noqa: E402

V8 = CIT.parent / '_raw' / 'v8'
N = 1024
AA = Image.Resampling.LANCZOS
BIC = Image.Resampling.BICUBIC


def pad_edge(arr, pad):
    return np.pad(arr, ((pad, pad), (pad, pad), (0, 0)), mode='edge')


def affine_shift_scale(pil_rgb, dx, dy, scale):
    if dx == 0 and dy == 0 and scale == 1.0:
        return pil_rgb
    w, h = pil_rgb.size
    pad = 48
    arr = pad_edge(np.asarray(pil_rgb), pad)
    big = Image.fromarray(arr)
    bw, bh = big.size
    cx, cy = bw / 2, bh / 2
    inv = 1.0 / scale
    a, b_, c = inv, 0.0, cx - inv * (cx + dx)
    d, e, f = 0.0, inv, cy - inv * (cy + dy)
    out = big.transform((bw, bh), Image.Transform.AFFINE, (a, b_, c, d, e, f), BIC)
    out = np.asarray(out)[pad:pad + h, pad:pad + w]
    return Image.fromarray(out)


def dilate(mask_img, radius):
    r = max(1, int(radius))
    return mask_img.filter(ImageFilter.MaxFilter(2 * r + 1))


def prior_masks():
    inset = polygon([(132, 826), (132, 402), (147, 327), (177, 276), (231, 232), (302, 199), (369, 172),
                      (436, 139), (493, 108), (542, 104), (608, 132), (678, 164), (763, 201), (818, 234),
                      (866, 282), (892, 348), (898, 430), (898, 826)])
    crown = inset & polygon([(324, 179), (386, 231), (429, 132), (482, 189), (521, 193), (553, 128),
                              (595, 132), (644, 181), (676, 161), (680, 258), (660, 280), (527, 296),
                              (501, 272), (465, 263), (422, 278), (399, 306), (374, 327), (355, 264)])
    X, Y = np.meshgrid(np.arange(N), np.arange(N))
    eye_union = np.zeros((N, N), bool)
    for name, (box, _) in EYES.items():
        l, t, r, b = box
        eye_union |= (X >= l) & (X < r) & (Y >= t) & (Y < b) & inset
    crown = crown & ~eye_union
    seen = crown | eye_union
    return inset, seen


def build():
    plate_raw = Image.open(V8 / 'H1_behind.png').convert('RGB')
    src_rgb = BASE[:, :, :3].astype(np.float32)
    inset, seen = prior_masks()
    prior = (seen.astype(np.uint8) * 255)
    excl = np.asarray(dilate(Image.fromarray(prior), 24)) > 10
    excl |= ~inset  # never score outside the frame interior (plate background is white there)

    s = 4
    small_ref = src_rgb[::s, ::s]
    small_excl = excl[::s, ::s]
    weight = (~small_excl).astype(np.float32)

    def score(dx, dy, scale):
        shifted = affine_shift_scale(plate_raw, dx, dy, scale)
        arr = np.asarray(shifted).astype(np.float32)
        small = arr[::s, ::s]
        diff = ((small - small_ref) ** 2).sum(axis=2) * weight
        return float(diff.sum() / max(weight.sum(), 1))

    best = (0, 0, 1.0, score(0, 0, 1.0))
    for step, srange, sstep in ((6, 18, 0.02), (2, 6, 0.008), (1, 2, 0.003)):
        cdx, cdy, cs, _ = best
        for dx in range(cdx - srange, cdx + srange + 1, step):
            for dy in range(cdy - srange, cdy + srange + 1, step):
                for k in (-2, -1, 0, 1, 2):
                    sc = round(cs + k * sstep, 4)
                    if sc <= 0.5:
                        continue
                    v = score(dx, dy, sc)
                    if v < best[3]:
                        best = (dx, dy, sc, v)
    dx, dy, scale, resid = best
    shifted = affine_shift_scale(plate_raw, dx, dy, scale)
    plate_canvas = np.asarray(shifted).astype(np.float32)

    def colour_match(plate_rgb, src, ring_mask):
        m = ring_mask > 10
        out = plate_rgb.copy()
        if m.sum() < 200:
            return out
        for c in range(3):
            p = plate_rgb[:, :, c][m]
            sgt = src[:, :, c][m]
            pm, pstd = p.mean(), p.std() + 1e-4
            sm, sstd = sgt.mean(), sgt.std() + 1e-4
            gain = np.clip(sstd / pstd, 0.6, 1.6)
            offset = sm - gain * pm
            out[:, :, c] = plate_rgb[:, :, c] * gain + offset
        return np.clip(out, 0, 255)

    prior_img = Image.fromarray(prior)
    ring0 = np.clip(np.asarray(dilate(prior_img, 26)).astype(np.int16) - np.asarray(dilate(prior_img, 6)).astype(np.int16), 0, 255).astype(np.uint8)
    ring0[~inset] = 0
    matched = colour_match(plate_canvas, src_rgb, ring0)

    core = Image.fromarray(prior)
    dilated = dilate(core, 10)
    feathered = dilated.filter(ImageFilter.GaussianBlur(6))
    feather_arr = np.asarray(feathered).astype(np.float32) / 255
    feather_arr[~seen] = 0  # never extend past the crown/eye footprint: that ring is
    # already correctly painted by the 'Portrait and backdrop' layer and must stay opaque.

    out_dir = WISE
    np.save(out_dir / '_hidden_plate.npy', matched.astype(np.float32))
    np.save(out_dir / '_hidden_alpha.npy', feather_arr)
    meta = {'hid': 'H1', 'dx': dx, 'dy': dy, 'scale': scale, 'residual_ssd_per_px': resid,
            'prior_px': int(prior.astype(bool).sum())}

    def mat(a):
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    ident = np.asarray(plate_raw).astype(np.float32)
    tiles = [mat(src_rgb), mat(ident), mat(plate_canvas), mat(matched),
             Image.fromarray((feather_arr * 255).astype(np.uint8))]
    sheet = Image.new('RGB', (5 * 256 + 24, 256 + 40), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    labels = ['source (framed)', 'plate identity', 'plate registered', 'plate matched', 'feather alpha']
    for i, t in enumerate(tiles):
        sheet.paste(t.convert('RGB').resize((256, 256), AA), (6 + i * 262, 6))
        d.text((10 + i * 262, 264), labels[i], fill='white')
    sheet.save(out_dir / 'QA_hidden_plate_registration.png')
    (out_dir / '_hidden_plate_meta.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    print('H1', meta)
    return meta


if __name__ == '__main__':
    build()
