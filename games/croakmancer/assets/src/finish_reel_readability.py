"""Finish the existing Croakmancer art for small reels; no new illustration.

Usage: python finish_reel_readability.py <original-symbol-dir> <output-dir>
Requires Pillow and NumPy. Originals and outputs must be different directories.
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

# Per-portrait center, lens radius, magnification, and shadow lift. The lens
# and the lift taper to zero inside the original gilded/silver aperture.
PORTRAITS = {
    'H1': (132, 110, 84, 67, .32, .24),  # frog eye and jaw; keep the crown
    'H2': (164, 91, 58, 55, .34, .21),   # face; leave the fire and book alone
    'H3': (110, 113, 67, 63, .37, .44),  # hood and green-lit face
    'H4': (123, 123, 72, 77, .37, .38),  # beard and its silhouette
    'H5': (130, 111, 74, 62, .39, .37),  # face under the slate hat
}
# Source silhouette box -> target width, height. Round flask stays low and
# round, blue alembic stretches tall, green poison becomes a stout square.
POTIONS = {
    'L1': ((66, 31, 191, 226), 164, 198),
    'L2': ((73, 31, 182, 226), 112, 224),
    'L3': ((53, 28, 203, 228), 191, 186),
}


def portrait(image: Image.Image, symbol: str, glow: bool) -> Image.Image:
    cx, cy, rx, ry, zoom, lift = PORTRAITS[symbol]
    y, x = np.indices((256, 256), dtype=np.float32)
    falloff = np.maximum(0., 1. - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2) ** 2
    # Sample both the base and the authored glow on the same deformed grid.
    # Bilinear sampling uses premultiplied color so edges do not pick up a matte.
    ax = x - (x - cx) * zoom * falloff
    ay = y - (y - cy) * zoom * falloff
    ix, iy = ax.astype(int), ay.astype(int)
    jx, jy = np.minimum(ix + 1, 255), np.minimum(iy + 1, 255)
    fx, fy = (ax - ix)[..., None], (ay - iy)[..., None]
    src = np.asarray(image.convert('RGBa'), dtype=np.float32)
    pixels = (src[iy, ix] * (1 - fx) + src[iy, jx] * fx) * (1 - fy) + (src[jy, ix] * (1 - fx) + src[jy, jx] * fx) * fy
    out = np.array(Image.fromarray(np.round(pixels).astype('uint8'), 'RGBa').convert('RGBA'))
    strength = falloff
    if not glow:
        rgb = out[..., :3] / 255.
        if symbol == 'H3':  # the hand's green light is the second identifying mark
            hand = np.maximum(0., 1. - ((x - 181) / 35) ** 2 - ((y - 139) / 43) ** 2) ** 2
            strength = np.maximum(strength, hand * .62)
        out[..., :3] = np.round((rgb + lift * strength[..., None] * np.sqrt(rgb) * (1 - rgb)) * 255.).astype('uint8')
    # Keep the unchanged frame pixels bit-exact, including translucent trim.
    keep = (falloff == 0) if glow else ((falloff == 0) & (strength == 0))
    out[keep] = np.asarray(image)[keep]
    return Image.fromarray(out)


def potion(image: Image.Image, symbol: str) -> Image.Image:
    box, width, height = POTIONS[symbol]
    tile = image.crop(box).convert('RGBa').resize((width, height), Image.Resampling.LANCZOS).convert('RGBA')
    out = Image.new('RGBA', image.size)
    out.paste(tile, ((256 - width) // 2, (256 - height) // 2))
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.source.resolve() == args.output.resolve():
        parser.error('input and output must be different; keep the originals intact')
    rendered = {}
    for symbol in (*PORTRAITS, *POTIONS):
        for suffix in ('', '_glow'):
            name = f'{symbol}{suffix}.png'
            with Image.open(args.source / name) as image:
                assert image.mode == 'RGBA' and image.size == (256, 256), name
                rendered[name] = portrait(image, symbol, bool(suffix)) if symbol in PORTRAITS else potion(image, symbol)
    args.output.mkdir(parents=True, exist_ok=True)
    for name, image in rendered.items():
        image.save(args.output / name, optimize=True)
        print(f'{name:12} {image.width}x{image.height} {(args.output / name).stat().st_size:6} B alpha bounds={image.getbbox()}')


if __name__ == '__main__':
    main()
