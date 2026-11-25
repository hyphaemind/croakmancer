"""Assemble the checkpoint 1 style frames (brief v3, section 5: SF-A, SF-B, SF-C).

    ../.venv-art/Scripts/python art/_src/style_frame.py [SF-A SF-B SF-C]      (from the repo root)

Inputs, untouched generator picks: art/_raw/<SF>/{H1,L1,L2,L5,S,BG}.png (symbols generated on a
plain dark navy background). For each frame: key out the navy background (distance from the corner
color, soft edge, no halo), place H1 large beside a 3x3 board mock at the 1x cell size (128 px) on
the background crop, darkened toward the center behind the reels. Outputs: art/_anchor/<SF>.png
(1920x1080), <SF>_phone.png (the frame at phone width, 640x360) and SF_side_by_side.png.
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
RAW, OUT = ROOT / "art" / "_raw", ROOT / "art" / "_anchor"
W, H, CELL = 1920, 1080, 128
BOARD = [["L1", "H1", "L5"], ["S", "L2", "H1"], ["L5", "L1", "L2"]]


def cover(im: Image.Image, w: int, h: int) -> Image.Image:
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.Resampling.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def key_out(im: Image.Image, tol: float = 38, soft: float = 30) -> Image.Image:
    """Remove a plain background. Only background-colored pixels connected to the image border are
    cleared (flood fill), so blue rim light and dark details inside the subject stay opaque; the
    edge gets a soft alpha from the color distance and is pulled in 1 px against navy fringes."""
    im = im.convert("RGBA")
    px = im.load()
    w, h = im.size
    cs = [px[x, y][:3] for x, y in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3))]
    bg = tuple(sum(c[i] for c in cs) / 4 for i in range(3))
    dist = Image.new("L", (w, h))
    dp = dist.load()
    for y in range(h):
        for x in range(w):
            r, g, b, _ = px[x, y]
            dp[x, y] = min(255, int(((r - bg[0]) ** 2 + (g - bg[1]) ** 2 + (b - bg[2]) ** 2) ** 0.5))
    near = dist.point(lambda d: 255 if d < tol + soft else 0)        # background-like pixels
    region = near.copy()
    for seed in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1), (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2)):
        if region.getpixel(seed) == 255:
            ImageDraw.floodfill(region, seed, 128)
    outside = region.point(lambda v: 255 if v == 128 else 0)          # connected to the border
    soft_a = dist.point(lambda d: 0 if d < tol else 255 if d > tol + soft else int((d - tol) / soft * 255))
    a = Image.composite(soft_a, Image.new("L", (w, h), 255), outside)
    a = a.filter(ImageFilter.MinFilter(3))
    im.putalpha(a)
    clear = Image.new("RGBA", im.size, (0, 0, 0, 0))
    return Image.composite(im, clear, a)


def fit(im: Image.Image, size: int) -> Image.Image:
    """Resize with premultiplied alpha so keyed edges never pull in the old background color."""
    return im.convert("RGBa").resize((size, size), Image.Resampling.LANCZOS).convert("RGBA")


def frame(sf: str) -> Image.Image:
    d = RAW / sf
    bg = cover(Image.open(d / "BG.png").convert("RGB"), W, H).convert("RGBA")
    # darken toward the center (calm area behind the reels)
    vig = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vig).ellipse((W * 0.30, H * 0.10, W * 0.70, H * 0.90), fill=150)
    vig = vig.filter(ImageFilter.GaussianBlur(120))
    bg = Image.composite(Image.new("RGBA", (W, H), (8, 6, 14, 255)), bg, vig)
    sym = {k: key_out(Image.open(d / f"{k}.png")) for k in ("H1", "L1", "L2", "L5", "S")}
    # H1 large on the left (the symbol at 4x the cell, as the hero of the frame)
    big = fit(sym["H1"], 560)
    bg.alpha_composite(big, (90, (H - 560) // 2))
    # 3x3 board mock at the real 1x cell size, in a simple dark plate with a gold edge
    bx, by = (W - 3 * CELL) // 2, (H - 3 * CELL) // 2              # reels own the center (brief 12.5)
    plate = Image.new("RGBA", (3 * CELL + 40, 3 * CELL + 40), (0, 0, 0, 0))
    pd = ImageDraw.Draw(plate)
    pd.rounded_rectangle((0, 0, plate.width - 1, plate.height - 1), 18, fill=(12, 10, 20, 215), outline=(201, 160, 64, 255), width=4)
    bg.alpha_composite(plate, (bx - 20, by - 20))
    for r, row in enumerate(BOARD):
        for c, k in enumerate(row):
            bg.alpha_composite(fit(sym[k], CELL), (bx + c * CELL, by + r * CELL))
    return bg.convert("RGB")


def main():
    sfs = sys.argv[1:] or ["SF-A", "SF-B", "SF-C"]
    OUT.mkdir(parents=True, exist_ok=True)
    done = []
    for sf in sfs:
        missing = [k for k in ("H1", "L1", "L2", "L5", "S", "BG") if not (RAW / sf / f"{k}.png").exists()]
        if missing:
            print(f"{sf}: missing {', '.join(missing)} in {RAW / sf}")
            continue
        im = frame(sf)
        im.save(OUT / f"{sf}.png")
        im.resize((640, 360), Image.Resampling.LANCZOS).save(OUT / f"{sf}_phone.png")
        done.append((sf, im))
        print(f"{sf}: {OUT / (sf + '.png')}")
    if done:
        sheet = Image.new("RGB", (len(done) * 960 + (len(done) - 1) * 12, 540), (10, 8, 16))
        for i, (_, im) in enumerate(done):
            sheet.paste(im.resize((960, 540), Image.Resampling.LANCZOS), (i * 972, 0))
        sheet.save(OUT / "SF_side_by_side.png")


if __name__ == "__main__":
    main()
