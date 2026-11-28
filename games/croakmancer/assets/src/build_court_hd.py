"""Finish Royal Court WebPs from the four lossless Real-ESRGAN x4 upscales.

Run the official realesrgan-ncnn-vulkan with -n realesrgan-x4plus -s 4 on
base-wide, base-tall, sanctuary-wide and sanctuary-tall PNGs from the art repo.
Usage: python build_court_hd.py <upscaled-png-dir> <output-webp-dir>
Use the art repo's art/backgrounds/royal-court/hd as the output for studio asset sync.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter


def ease(x):
    p = np.clip(x, 0, 1)
    return p * p * (3 - 2 * p)


def restore_water(rgb):
    # Same normalized matte repair as the original base-wide plate.
    scale = rgb.shape[0] // 768
    x, y, h = 240 * scale, 494 * scale, rgb.shape[0]
    a = rgb.astype(np.float32)
    water = a[y:, x:2 * x][:, ::-1].copy()
    water *= .36 + .60 * ease(np.linspace(0, 1, x)[None, :, None])
    border = a[y - 5 * scale:y - scale, :x].mean(0, keepdims=True)
    fade = (1 - ease(np.arange(h - y) / (40 * scale)))[:, None, None]
    a[y:, :x] = water + (border - water[:1]) * fade
    return np.clip(a, 0, 255).round().astype('uint8')


def storm_grade(rgb):
    # Port of the approved art recipe. Keep the two grades pixel-registered.
    a = rgb.astype(np.float32) / 255
    h, w = a.shape[:2]
    u, v = np.linspace(0, 1, w)[None, :], np.linspace(0, 1, h)[:, None]
    r, g, b = np.moveaxis(a, -1, 0)
    violet = ease((b - g - .024) / .15)
    horizon = (1 - ease((v - .22) / .58)) * (.48 + .52 * ease((u - .28) / .55))
    mask = np.maximum(violet * .90, horizon * .34)[..., None]
    y = r * .2126 + g * .7152 + b * .0722
    red = y[..., None] * np.array([1.88, .61, .45], dtype=np.float32) + [.034, .001, .001]
    hot = ease((y - .60) / .36)[..., None]
    red = red * (1 - hot * .54) + np.array([1., .89, .70]) * hot * .54
    return (np.clip(a * (1 - mask) + red * mask, 0, 1) * 255).round().astype('uint8')


def build(source: Path, out: Path) -> None:
    out.mkdir(exist_ok=True, parents=True)
    for orientation in ('wide', 'tall'):
        wide = orientation == 'wide'
        engine_size = (5504, 3072) if wide else (3072, 5504)
        target = (3840, 2160) if wide else (2160, 3840)
        for scene in ('base', 'sanctuary'):
            name = f'{scene}-{orientation}'
            with Image.open(source / f'{name}.png') as master:
                if master.size != engine_size:
                    raise ValueError(f'{name}: expected an x4 master, got {master.size}')
                image = master.convert('RGB')
                if name == 'base-wide':
                    image = Image.fromarray(restore_water(np.asarray(image)))
                image = image.resize(target, Image.Resampling.LANCZOS)
            variants = [(name, image)]
            if scene == 'sanctuary':
                variants.append((f'omen-{orientation}', Image.fromarray(storm_grade(np.asarray(image)))))
            for key, plate in variants:
                # Small chroma/lighting lift on the artwork only; no filters applied to the game canvas.
                plate = ImageEnhance.Color(plate).enhance(1.14)
                plate = ImageEnhance.Brightness(plate).enhance(1.055)
                plate = plate.filter(ImageFilter.UnsharpMask(radius=1.2, percent=28, threshold=4))
                file = out / f'{key}-hd.webp'
                plate.save(file, 'WEBP', quality=91, method=5)
                with Image.open(file) as result:
                    result.load()
                    assert result.size == target and result.mode == 'RGB'
                print(f'{file.name}: {target[0]}x{target[1]}, {file.stat().st_size:,} bytes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    build(args.source, args.output)
