"""Crop the supplied button face and remove only the exterior matte."""
from pathlib import Path
import sys

from PIL import Image, ImageDraw

BOX = (151, 158, 361, 353)
RADIUS = 43


def export(source: Path, target: Path) -> None:
    with Image.open(source) as raw:
        assert raw.size == (512, 512), 'Unexpected source artwork dimensions'
        image = raw.crop(BOX).convert('RGBA')
    w, h = image.size
    n = 4
    alpha = Image.new('L', (w*n, h*n))
    ImageDraw.Draw(alpha).rounded_rectangle((0, 0, w*n-1, h*n-1), radius=RADIUS*n, fill=255)
    image.putalpha(alpha.resize(image.size, Image.Resampling.LANCZOS))
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target, lossless=True, method=6)
    with Image.open(target) as result:
        mask = result.getchannel('A')
        assert mask.getpixel((0, 0)) == 0 and mask.getpixel((w//2, h//2)) == 255
        print(result.size, result.mode, target.stat().st_size, 'bytes')


if __name__ == '__main__':
    export(*map(Path, sys.argv[1:]))
