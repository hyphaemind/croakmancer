"""Frame the selected H2-H5 portraits on the lily-crown lancet and build the five-premium lineup.

Prerequisites: Pillow, numpy; Node with @resvg/resvg-js (set RESVG_MODULE if not resolvable).
Picks (best of 4, see art/prompts.md): H2 take 5, H3 take 2, H4 take 2, H5 take 2 from art/_raw/v4/.
Frame material rises with value (brief section 2): H1 ornate gold + crest (unchanged), H2 gold,
H3 silver, H4 bronze, H5 stone. Each frame keeps the H1 lancet geometry; only the leaf gradient,
the dark/inner strokes and the gem colour change, so the family reads as one set.
Outputs (art/citadel/premiums/): H{n}_{name}.png (1024 RGBA), _256.png, _128.png,
premiums_lineup_128.png (native 128 px, no enlargement), premiums_review.jpg.
"""
from pathlib import Path
import io, os, re, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
CIT = HERE.parent
RAW = CIT.parent / '_raw' / 'v4'
AA = Image.Resampling.LANCZOS
RESVG = os.environ.get('RESVG_MODULE', 'C:/Users/Garza/stake-slot-studio/node_modules/.pnpm/@resvg+resvg-js@2.6.2/node_modules/@resvg/resvg-js')

PICKS = {  # id: (name, take, zoom, (cx, cy) focus in the raw 0..1 space)
    'H2': ('ignatia', 5, 1.06, (0.50, 0.47)),
    'H3': ('grimsby', 2, 1.04, (0.50, 0.47)),
    'H4': ('mossbeard', 2, 1.04, (0.50, 0.46)),
    'H5': ('gerald', 2, 1.0, (0.50, 0.43)),
}
# leaf gradient stops (6), dark outline, inner line, highlight line, gem gradient (4), gem highlight
MATERIALS = {
    'H2': dict(leaf=['#ffe7a0', '#a86a26', '#fff3b6', '#ab752e', '#f6d57c', '#805022'], dark='#241c15', inner='#6e4c27', hi='#efcc78',
               gem=['#ffb3a8', '#d2343c', '#7a0f1e', '#3e0a12'], gemhi='#ffd2c8'),
    'H3': dict(leaf=['#ffffff', '#7d8790', '#f2f6f8', '#8a949c', '#dfe6ea', '#4f585f'], dark='#16191c', inner='#454d54', hi='#e8eef2',
               gem=['#c4ffcf', '#3fe07a', '#0f7a3c', '#0a3a22'], gemhi='#dcffe4'),
    'H4': dict(leaf=['#f6c79a', '#7a4524', '#ffd9b0', '#8a5230', '#e0a774', '#5a311a'], dark='#1f150e', inner='#5c3a22', hi='#e8b98c',
               gem=['#d8f5a6', '#6fa83a', '#33611c', '#1c3a10'], gemhi='#eaffc4'),
    # Stone: matte warm grey with a narrow tonal range (no mirror-like highlight), so it never reads as silver.
    'H5': dict(leaf=['#a89f90', '#5e574c', '#b3aa9b', '#6b6458', '#958c7d', '#4a443b'], dark='#1c1a16', inner='#3f3a32', hi='#9d9484',
               gem=['#c8e2ff', '#5b8fd6', '#24508f', '#132c52'], gemhi='#e2f0ff'),
}
ORDER = [('H1', 'king croakus'), ('H2', 'ignatia'), ('H3', 'grimsby'), ('H4', 'mossbeard'), ('H5', 'gerald')]


def raster(svg, scale_to=1024):
    js = ("const fs=require('fs');const {Resvg}=require(process.argv[1]);"
          f"process.stdout.write(new Resvg(fs.readFileSync(0),{{fitTo:{{mode:'width',value:{scale_to}}}}}).render().asPng())")
    data = subprocess.run(['node', '-e', js, RESVG], input=svg.encode(), capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(data)).convert('RGBA')


def frame_svg(src, m):
    """Recolour the lily-crown frame: leaf (metal) gradient, outline strokes and gems."""
    stops = re.findall(r'(<linearGradient id="leaf"[^>]*>)(.*?)(</linearGradient>)', src, re.S)[0]
    offs = re.findall(r'<stop( offset="[^"]+")?', stops[1])
    new_leaf = ''.join(f'<stop{o} stop-color="{c}"/>' for o, c in zip(offs, m['leaf']))
    src = src.replace(stops[0] + stops[1] + stops[2], stops[0] + new_leaf + stops[2])
    g = re.findall(r'(<linearGradient id="gem"[^>]*>)(.*?)(</linearGradient>)', src, re.S)[0]
    goffs = re.findall(r'<stop( offset="[^"]+")?', g[1])
    src = src.replace(g[0] + g[1] + g[2], g[0] + ''.join(f'<stop{o} stop-color="{c}"/>' for o, c in zip(goffs, m['gem'])) + g[2])
    for old, new in (('#241c15', m['dark']), ('#6e4c27', m['inner']), ('#efcc78', m['hi']), ('#aeedb8', m['gemhi']),
                     ('#453011', m['dark']), ('#d5ab56', m['hi'])):
        src = src.replace(old, new)
    return src


def aperture_mask(src):
    path = re.search(r'<path id="aperture" d="([^"]+)"', src)
    if not path:
        raise ValueError('Missing named aperture in lily-frame.svg')
    return raster(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256"><path d="{path.group(1)}" fill="white"/></svg>').getchannel('A')


def place(raw, zoom, focus, shape):
    """Fit the frameless portrait into the lancet: cover the aperture box (24,18)-(232,226) of 256."""
    box = (24 * 4, 18 * 4, 232 * 4, 226 * 4)
    bw, bh = box[2] - box[0], box[3] - box[1]
    w, h = raw.size
    s = max(bw / w, bh / h) * zoom
    cw, ch = bw / s, bh / s
    cx, cy = focus[0] * w, focus[1] * h
    left = min(max(0, cx - cw / 2), w - cw)
    top = min(max(0, cy - ch / 2), h - ch)
    crop = raw.transform((bw, bh), Image.Transform.EXTENT, (left, top, left + cw, top + ch), Image.Resampling.BICUBIC)
    canvas = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0))
    canvas.paste(crop, box[:2])
    canvas.putalpha(shape)
    return canvas


def font(n, serif=False):
    for f in (('georgia.ttf' if serif else 'segoeui.ttf'), ('DejaVuSerif.ttf' if serif else 'DejaVuSans.ttf')):
        try:
            return ImageFont.truetype(f, n)
        except OSError:
            pass
    return ImageFont.load_default()


def main():
    src = (CIT / 'lily-frame.svg').read_text()
    shape = aperture_mask(src).resize((1024, 1024), AA)
    out = {}
    for hid, (name, take, zoom, focus) in PICKS.items():
        raw = Image.open(RAW / f'{hid}_{take}.png').convert('RGBA')
        im = place(raw, zoom, focus, shape)
        im.alpha_composite(raster(frame_svg(src, MATERIALS[hid])))
        stem = f'{hid}_{name}'
        im.save(HERE / f'{stem}.png')
        im.resize((256, 256), AA).save(HERE / f'{stem}_256.png')
        im.resize((128, 128), AA).save(HERE / f'{stem}_128.png')
        out[hid] = im
    out['H1'] = Image.open(CIT / 'H1_wise.png').convert('RGBA')

    # Native 128 px lineup on the board's dark stone colour, no enlargement.
    line = Image.new('RGBA', (5 * 128 + 6 * 12, 128 + 24), (14, 30, 27, 255))
    for i, (hid, _) in enumerate(ORDER):
        line.alpha_composite(out[hid].resize((128, 128), AA), (12 + i * 140, 12))
    line.save(HERE / 'premiums_lineup_128.png')

    sheet = Image.new('RGB', (1500, 640), '#0c1c1b')
    d = ImageDraw.Draw(sheet)
    d.text((32, 22), 'THE LILY CROWN COURT', font=font(34, True), fill='#f4dda6')
    d.text((35, 76), 'PREMIUMS H1 TO H5   /   FRAME METAL RISES WITH VALUE   /   NATIVE 128 PX BELOW', font=font(15), fill='#b0c9b3')
    d.line((35, 106, 1465, 106), fill='#917642', width=1)
    for i, (hid, label) in enumerate(ORDER):
        x = 32 + i * 290
        d.text((x, 122), f'{hid}   {label.upper()}', font=font(18), fill='#f1dfb9')
        med = out[hid].resize((270, 270), AA)
        sheet.paste(med, (x, 152), med)
        small = out[hid].resize((128, 128), AA)
        sheet.paste(small, (x + 71, 450), small)
    sheet.save(HERE / 'premiums_review.jpg', quality=95, subsampling=0)
    print('ok', sorted(p.name for p in HERE.glob('H*_*.png')))


if __name__ == '__main__':
    main()
