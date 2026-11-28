"""Make a readable embossed wordmark and matching letter mask from original bronze art."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps


def engrave(word, size, font_path, texture):
    font = ImageFont.truetype(font_path, size)
    l, t, r, b = map(round, font.getbbox(word))
    mask = Image.new('L', (r - l + 64, b - t + 64))
    ImageDraw.Draw(mask).text((32-l, 26-t), word, font=font, fill=255)
    tex = ImageOps.fit(texture.convert('RGB'), mask.size, method=Image.Resampling.LANCZOS)
    a = np.asarray(tex).astype('float32')
    light = np.linspace(1.2, .66, mask.height)[:, None, None]
    a = np.clip((a*.77 + [57, 39, 17])*light, 0, 255).astype('uint8')
    filled = Image.fromarray(a).convert('RGBA')
    filled.putalpha(mask)
    cut = mask.filter(ImageFilter.MinFilter(9))
    highlight = ImageChops.subtract(mask, ImageChops.offset(cut, 2, 4))
    lowlight = ImageChops.subtract(mask, ImageChops.offset(cut, -2, -4))
    image = Image.new('RGBA', mask.size)
    def layer(color, alpha):
        face = Image.new('RGBA', mask.size, color)
        face.putalpha(alpha)
        image.alpha_composite(face)
    stroke = mask.filter(ImageFilter.MaxFilter(9))
    layer('#0c0d0c', ImageChops.offset(stroke, 1, 12).filter(ImageFilter.GaussianBlur(7)))
    for n in range(10, -1, -1):
        layer('#291c12' if n > 5 else '#574124', ImageChops.offset(stroke, 0, n))
    image.alpha_composite(filled)
    layer('#361e10', lowlight.point(lambda x: int(x*.61)))
    layer('#ffdf9f', highlight.point(lambda x: int(x*.55)))
    return image.crop(image.getbbox())


if __name__ == '__main__':
    source, out = map(Path, sys.argv[1:])
    fonts = Path(__file__).resolve().parents[1] / 'runtime/assets/fonts'
    out.mkdir(parents=True, exist_ok=True)
    with Image.open(source) as texture:
        for word, size, file in [('CROAKMANCER', 142, 'royal-wordmark.webp'), ('A', 200, 'royal-monogram.webp')]:
            im = engrave(word, size, str(fonts / 'CinzelDecorative-Bold.ttf'), texture)
            im.save(out / file, lossless=True, method=6)
            print(file, im.size, (out / file).stat().st_size)
