"""Register the v8 hidden-area plates to their sources and build color-matched,
feathered fill plates for each premium rig (H2-H5 here; H1 handled separately in
hidden_plate_h1.py since its reference is the already-framed H1_wise.png).

For each hid: brute-force a small raw-space translation + uniform scale that best
aligns art/_raw/v8/H{n}_behind.png to its art/_raw/v4 source outside the rig's own
existing part-cutout mask (CUTS polygon / H4's beard gaussian), then colour-match the
plate to the source on a thin ring just outside that mask, and build a dilated,
feathered alpha so the plate is only ever used where the moving part used to be.

The search samples directly from the untouched raw plate via a single affine (no
intermediate full-res warp per candidate), so it stays cheap even at full resolution.

Run standalone to inspect QA_hidden_plate_registration.png per hid before the rig
build (production_common.Rig) consumes the saved .npy plate + alpha.
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

from finish_premiums import PICKS, RAW, place, aperture_mask, CIT

HERE = Path(__file__).resolve().parent
V8 = CIT.parent / '_raw' / 'v8'
N = 1024
BOX = (96, 72, 928, 904)  # same box as finish_premiums.place()
BW, BH = BOX[2] - BOX[0], BOX[3] - BOX[1]
AA = Image.Resampling.LANCZOS
BIC = Image.Resampling.BICUBIC


def box_affine_params(zoom, focus, w, h, dx, dy, scale, out_size):
    """Fold place()'s crop + an extra raw-space (dx,dy,scale) correction into one
    affine sampling directly from the untouched raw/plate image, at any output size."""
    s = max(BW / w, BH / h) * zoom
    cw, ch = BW / s, BH / s
    cx, cy = focus[0] * w, focus[1] * h
    left = min(max(0, cx - cw / 2), w - cw)
    top = min(max(0, cy - ch / 2), h - ch)
    cx0, cy0 = w / 2, h / 2
    k = (1 / s) / scale
    a = k * (BW / out_size)
    e = k * (BH / out_size)
    c = cx0 + (left - cx0 - dx) / scale
    f = cy0 + (top - cy0 - dy) / scale
    return (a, 0.0, c, 0.0, e, f)


def sample_box(raw_rgb, zoom, focus, dx, dy, scale, out_size):
    w, h = raw_rgb.size
    m = box_affine_params(zoom, focus, w, h, dx, dy, scale, out_size)
    out = raw_rgb.transform((out_size, out_size), Image.Transform.AFFINE, m, BIC, fillcolor=(0, 0, 0))
    return np.asarray(out).astype(np.float32)


def mask_polygon(points, feather=3, size=N):
    m = Image.new('L', (size, size))
    ImageDraw.Draw(m).polygon(points, fill=255)
    return m.filter(ImageFilter.GaussianBlur(feather)) if feather else m


def dilate(mask_img, radius):
    r = max(1, int(radius))
    return mask_img.filter(ImageFilter.MaxFilter(2 * r + 1))


def part_prior_mask(hid):
    """Reuse the rig's own existing part-cutout geometry as the prior 'moving part'
    mask (hard, in the same 1024 placed-canvas space as the approved portrait)."""
    from production_common import CUTS
    if hid == 'H4':
        Y, X = np.mgrid[:N, :N].astype(np.float32)

        def smooth(x):
            x = np.clip(x, 0, 1)
            return x * x * (3 - 2 * x)
        a = smooth((1 - (((X - 480) / 275) ** 2 + ((Y - 656) / 305) ** 2) ** .5) / .30)
        a *= smooth((Y - 422) / 91)
        return Image.fromarray(np.rint(a * 255).astype(np.uint8))
    return mask_polygon(CUTS[hid], feather=0)


def search_alignment(plate_raw, portrait_box_small, zoom, focus, w, h, excl_small, out_size=160):
    weight = (1 - excl_small)

    def score(dx, dy, sc):
        cand = sample_box(plate_raw, zoom, focus, dx, dy, sc, out_size)
        diff = ((cand - portrait_box_small) ** 2).sum(axis=2) * weight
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
    return best


def colour_match(plate_rgb, src_rgb, ring_mask):
    """Per-channel linear gain/offset fit on a ring just outside the part mask."""
    m = ring_mask > 10
    out = plate_rgb.copy()
    if m.sum() < 200:
        return out
    for c in range(3):
        p = plate_rgb[:, :, c][m]
        sgt = src_rgb[:, :, c][m]
        pm, pstd = p.mean(), p.std() + 1e-4
        sm, sstd = sgt.mean(), sgt.std() + 1e-4
        gain = np.clip(sstd / pstd, 0.6, 1.6)
        offset = sm - gain * pm
        out[:, :, c] = plate_rgb[:, :, c] * gain + offset
    return np.clip(out, 0, 255)


def build(hid):
    name, take, zoom, focus = PICKS[hid]
    svg = (CIT / 'lily-frame.svg').read_text()
    ap = aperture_mask(svg)
    raw = Image.open(RAW / f'{hid}_{take}.png').convert('RGBA')
    portrait = place(raw, zoom, focus, ap)
    portrait_rgb = np.asarray(portrait)[:, :, :3].astype(np.float32)
    portrait_box = portrait_rgb[BOX[1]:BOX[3], BOX[0]:BOX[2]]
    plate_raw = Image.open(V8 / f'{hid}_behind.png').convert('RGB')
    prior = np.asarray(part_prior_mask(hid))
    prior_box = prior[BOX[1]:BOX[3], BOX[0]:BOX[2]]
    excl_box = np.asarray(dilate(Image.fromarray(prior_box), 22)) > 10

    out_size = 160
    portrait_box_small = np.asarray(Image.fromarray(portrait_box.astype(np.uint8)).resize((out_size, out_size), AA)).astype(np.float32)
    excl_small = np.asarray(Image.fromarray((excl_box * 255).astype(np.uint8)).resize((out_size, out_size), AA)).astype(np.float32) / 255
    excl_small = (excl_small > 0.3).astype(np.float32)
    w, h = raw.size
    dx, dy, scale, resid = search_alignment(plate_raw, portrait_box_small, zoom, focus, w, h, excl_small, out_size)

    # Final full-res box sample with the winning transform, pasted into the 1024 canvas.
    box_full = sample_box(plate_raw, zoom, focus, dx, dy, scale, BW)
    plate_canvas = np.zeros((N, N, 3), np.float32)
    plate_canvas[BOX[1]:BOX[3], BOX[0]:BOX[2]] = box_full

    # Colour-match first (a ring tight around the known prior mask), so a global tone
    # shift from the generator (e.g. H5's background turning warm brown) never gets
    # mistaken for extra "moving part" footprint once we diff against the source.
    prior_img = Image.fromarray(prior)
    ring0_outer = np.asarray(dilate(prior_img, 26))
    ring0_inner = np.asarray(dilate(prior_img, 6))
    ring0 = np.clip(ring0_outer.astype(np.int16) - ring0_inner.astype(np.int16), 0, 255).astype(np.uint8)
    pre_matched = colour_match(plate_canvas, portrait_rgb, ring0)

    diff = np.abs(pre_matched - portrait_rgb).max(axis=2)
    diff[~(np.asarray(dilate(prior_img, 55)) > 10)] = 0  # extra footprint must stay near the known part
    extra = (diff > 30).astype(np.uint8) * 255
    extra_img = Image.fromarray(extra).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(9))
    union = np.maximum(prior, np.asarray(extra_img))
    core = Image.fromarray(union)
    dilated = dilate(core, 14)
    feathered = dilated.filter(ImageFilter.GaussianBlur({'H2': 7, 'H3': 7, 'H4': 10, 'H5': 9}[hid]))
    ring_outer = np.asarray(dilate(core, 26))
    ring_inner = np.asarray(dilate(core, 14))
    ring = np.clip(ring_outer.astype(np.int16) - ring_inner.astype(np.int16), 0, 255).astype(np.uint8)
    matched = colour_match(plate_canvas, portrait_rgb, ring)

    out_dir = HERE / f'{hid}-production'
    out_dir.mkdir(exist_ok=True)
    np.save(out_dir / '_hidden_plate.npy', matched.astype(np.float32))
    np.save(out_dir / '_hidden_alpha.npy', (np.asarray(feathered).astype(np.float32) / 255))
    meta = {'hid': hid, 'dx': dx, 'dy': dy, 'scale': scale, 'residual_ssd_per_px': resid,
            'extra_diff_px': int((extra > 0).sum()), 'prior_px': int((prior > 10).sum())}

    def mat(a):
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    ident_box = sample_box(plate_raw, zoom, focus, 0, 0, 1.0, BW)
    ident_canvas = np.zeros((N, N, 3), np.float32)
    ident_canvas[BOX[1]:BOX[3], BOX[0]:BOX[2]] = ident_box
    tiles = [mat(portrait_rgb), mat(ident_canvas), mat(plate_canvas), mat(matched),
             Image.merge('RGB', (feathered, feathered, feathered))]
    sheet = Image.new('RGB', (5 * 256 + 24, 256 + 40), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    labels = ['source portrait', 'plate identity', 'plate registered', 'plate matched', 'feather alpha']
    for i, t in enumerate(tiles):
        sheet.paste(t.resize((256, 256), AA), (6 + i * 262, 6))
        d.text((10 + i * 262, 264), labels[i], fill='white')
    sheet.save(out_dir / 'QA_hidden_plate_registration.png')
    (out_dir / '_hidden_plate_meta.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    print(hid, meta)
    return meta


if __name__ == '__main__':
    for h in ('H2', 'H3', 'H4', 'H5'):
        build(h)
