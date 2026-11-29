"""Finish the existing Croakmancer art for small reels; no new illustration.

Usage: python finish_reel_readability.py <original-symbol-dir> <output-dir>
Requires Pillow. Original portrait art is not processed.
"""

import argparse
from pathlib import Path

from PIL import Image

# Source silhouette box -> target width, height. Round flask stays low and
# round, blue alembic stretches tall, green poison becomes a stout square.
POTIONS = {
    'L1': ((66, 31, 191, 226), 164, 198),
    'L2': ((73, 31, 182, 226), 112, 224),
    'L3': ((53, 28, 203, 228), 191, 186),
}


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
    for symbol in POTIONS:
        for suffix in ('', '_glow'):
            name = f'{symbol}{suffix}.png'
            with Image.open(args.source / name) as image:
                assert image.mode == 'RGBA' and image.size == (256, 256), name
                rendered[name] = potion(image, symbol)
    args.output.mkdir(parents=True, exist_ok=True)
    for name, image in rendered.items():
        image.save(args.output / name, optimize=True)
        print(f'{name:12} {image.width}x{image.height} {(args.output / name).stat().st_size:6} B alpha bounds={image.getbbox()}')


if __name__ == '__main__':
    main()
