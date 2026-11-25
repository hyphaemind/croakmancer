"""H1 Archmage Croaksworth: final symbol, glow mask, 6-frame idle, screen-layout mockup (phase 2).

    ../.venv-art/Scripts/python art/_src/h1_croaksworth.py      (from the repo root)

Direction A00b (cinematic), standard lighting, locked palette art/_anchor/palette.hex.
Idle (brief section 6): only the throat pulses and a glint runs across the crown; he never blinks.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import anchors_v2 as A  # noqa: E402  (materials, ramps, style, pixellight import path)
from pixellight import Sprite  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

ROOT = HERE.parents[1]
ART = ROOT / "art"
THROAT = [2.4, 3.0, 3.8, 4.4, 3.8, 3.0]           # throat sac half-height per idle frame
GLINT = [None, (0, 1), (1, 2), (2, 3), (2, 1), None]  # (spike index, size) per idle frame
WARTS = [(15, 27), (22, 25), (40, 24), (47, 29), (12, 40), (19, 46), (49, 40), (44, 47), (27, 22), (36, 21), (10, 33), (53, 35)]


def crown() -> Sprite:
    c = Sprite(24, 15)
    c.rect(1, 9, 22, 5, "gold")
    for i, x0 in enumerate((1, 8, 15)):
        c.poly([(x0, 10), (x0 + 3.5, 1 + (1 if i == 1 else 0)), (x0 + 7, 10)], "gold")
        c.ellipse(x0 + 3.5, 1.5 + (1 if i == 1 else 0), 1.3, 1.3, "gold")
    c.crease([(1, 9), (23, 9)], 0.8, 1.0)
    c.crease([(1, 13.5), (23, 13.5)], 0.6, 1.0)
    for jx, jm in ((4, "red"), (11, "water"), (18, "red")):   # cabochons
        c.stamp(["jJ", "jj"], {"j": (jm, 1), "J": (jm, 3)}, jx, 10)
    for x in range(2, 22, 2):                                   # punched dots on the band
        c.fix(x, 13, "gold", 1)
    return c


SPIKES = [(4.5, 1.5), (11.5, 2.5), (18.5, 1.5)]                 # crown-local spike tips


def H1(frame: int = 0) -> tuple[Sprite, list]:
    s = Sprite(64, 64)
    # tasseled velvet cushion with piping
    s.ellipse(32, 54.5, 28.5, 7, "velvet")
    s.crease([(5, 54), (59, 54)], 0.9, 1.4)
    for x0 in (16, 32, 48):
        s.crease([(x0, 49), (x0 + (x0 - 32) // 8, 61)], 0.45, 1.0)
    for tx in (3, 60):
        s.stamp(["G", "G", "gG", "GgG", "ggg", "g g"], {"G": ("gold", 3), "g": ("gold", 1)}, tx - 1, 54)
    # body: squat pear, flat wide head, eye bulges on top
    s.ellipse(32, 43, 22, 12.5, "toad")
    s.ellipse(32, 30, 19.5, 10.5, "toad")
    s.ellipse(19.5, 21, 6.5, 5.5, "toad")
    s.ellipse(44.5, 21, 6.5, 5.5, "toad")
    s.crease([(13, 34), (22, 36.5), (42, 36.5), (51, 34)], 0.7, 1.2)          # jaw fold
    # belly and the throat sac that pulses
    s.ellipse(32, 46, 12.5, 6.5, "belly")
    s.ellipse(32, 37.5 + THROAT[frame] * 0.35, 10, THROAT[frame], "belly")
    s.crease([(24, 37.5 + THROAT[frame] * 1.3), (40, 37.5 + THROAT[frame] * 1.3)], 0.5, 1.0)
    # front legs with splayed toes on the cushion
    for fx, flip in ((14, False), (50, True)):
        s.ellipse(fx, 50, 5.5, 3.8, "toad")
        s.crease([(fx - 4, 50), (fx + 4, 50)], 0.4, 0.9)
        s.stamp([" t  t t", "tTttTtT", " TT TT "], {"t": ("toad", 2), "T": ("toad", 1)}, fx - 3, 52, flip=flip)
    # mouth: long, flat, expressionless
    s.polyline([(14, 33), (16, 35), (48, 35), (50, 33)], "toad", level=0)
    s.polyline([(17, 36), (47, 36)], "toad", level=1)
    s.fix(16, 34, "toad", 1)
    s.fix(48, 34, "toad", 1)
    # nostrils
    s.fix(29, 29, "toad", 0)
    s.fix(35, 29, "toad", 0)
    # the left eye: gold iris, horizontal pupil, heavy lid, wet catchlight = blank stare
    s.ellipse(19.5, 21.5, 4.2, 3.4, "gold")
    s.stamp([
        "  LLLLL  ",
        " LTTTTTL ",
        "LT     TL",
        "gGkkkkkGg",
        " gGgggGg ",
        "  ggggg  ",
    ], {"L": ("toad", 1), "T": ("toad", 3), "g": ("gold", 2), "G": ("gold", 3), "k": ("ink", 0)}, 15, 17)
    s.fix(17, 20, "stone", 5)
    s.fix(18, 20, "beige", 4)
    # red velvet sash with a gold medal
    s.poly([(8, 37), (15, 34), (55, 51), (50, 57)], "red", only=("toad", "belly"))
    s.crease([(12, 36), (52, 54)], 0.4, 1.0)
    s.ellipse(39, 48.5, 2.8, 2.8, "gold")
    s.stamp([" r ", "rRr"], {"r": ("red", 1), "R": ("red", 3)}, 38, 44)
    s.fix(38, 47, "gold", 4)
    s.fix(40, 49, "gold", 1)
    # hand-placed warts: lit top-left pixel, shadow pixel bottom-right
    for x, y in WARTS:
        if s.mat[y][x] == "toad" and s.mat[y + 1][x + 1] == "toad":
            s.fix(x, y, "toad", 3)
            s.fix(x + 1, y + 1, "toad", 1)
    # wet sheen: short highlight strokes on the top-left of each mass
    for x, y in ((21, 26), (22, 26), (23, 25), (14, 38), (15, 37), (25, 23), (16, 17), (41, 17), (42, 16)):
        if s.mat[y][x] == "toad":
            s.fix(x, y, "beige", 4)
    # heavy crown, tilted and slipping down over the right eye
    c = crown()
    s.blit_rot(c, 45, 21, 16, 12, 14)
    s.fix(45, 24, "ink", 0)                                    # the covered eye, a sliver under the band
    s.fix(46, 24, "gold", 2)
    s.fix(44, 24, "gold", 1)
    return s, []


def glint_pixels(frame: int) -> list[tuple[int, int, int]]:
    """Crown glint (x, y, level 4/5) for an idle frame, in sprite coordinates."""
    g = GLINT[frame]
    if g is None:
        return []
    import math
    i, size = g
    lx, ly = SPIKES[i]
    a = math.radians(16)
    dx, dy = lx - 12, ly - 14
    x = round(45 + dx * math.cos(a) - dy * math.sin(a) - 0.5)
    y = round(21 + dx * math.sin(a) + dy * math.cos(a) - 0.5)
    pts = [(x, y, 5)]
    for k in range(1, size + 1):
        lv = 5 if k == 1 else 4
        pts += [(x + k, y, lv), (x - k, y, lv), (x, y + k, lv), (x, y - k, lv)]
    return pts


def render(frame: int, mats, style):
    s, lights = H1(frame)
    img, glow = s.render(mats, style, lights)
    px, gp = img.load(), glow.load()
    for x, y, lv in glint_pixels(frame):
        if 0 <= x < 64 and 0 <= y < 64:
            px[x, y] = (*mats["stone"].colors[lv], 255)
            gp[x, y] = (255, 255, 255, 255)
    return img, glow


def x2(im):
    return im.resize((im.width * 2, im.height * 2), Image.Resampling.NEAREST)


def mockup(mats, h1: Image.Image) -> Image.Image:
    """960x540 base-game layout (brief 12.5) with H1 in place. Background, frame and UI are
    placeholders in palette colors until phases 5 and 6."""
    W, H = 960, 540
    ink, stone, gold, velvet = (mats[k].colors for k in ("ink", "stone", "gold", "velvet"))
    im = Image.new("RGBA", (W, H), (*ink[1], 255))
    px = im.load()
    for y in range(H):                                          # dithered vertical falloff
        for x in range(W):
            t = y / H
            if (t < 0.35 and (x + y) % 2 == 0) or (t > 0.8 and (x * 3 + y) % 4 == 0):
                px[x, y] = (*ink[0], 255)
            elif 0.35 <= t <= 0.8 and (x + 2 * y) % 5 == 0:
                px[x, y] = (*ink[2], 255)
    d = ImageDraw.Draw(im)
    bx, by = 288, 104                                           # 6x5 board, 384x320
    d.rectangle([bx - 6, by - 6, bx + 384 + 5, by + 320 + 5], fill=(*gold[1], 255))
    d.rectangle([bx - 4, by - 4, bx + 384 + 3, by + 320 + 3], fill=(*gold[3], 255))
    d.rectangle([bx - 2, by - 2, bx + 384 + 1, by + 320 + 1], fill=(*gold[0], 255))
    for r in range(5):
        for c in range(6):
            col = ink[1] if (r + c) % 2 else ink[2]
            d.rectangle([bx + c * 64, by + r * 64, bx + c * 64 + 63, by + r * 64 + 63], fill=(*col, 255))
    for r, c in ((0, 1), (1, 3), (2, 0), (2, 4), (3, 2), (4, 5), (1, 5), (4, 1)):
        im.alpha_composite(h1, (bx + c * 64, by + r * 64))
    def panel(x0, y0, x1, y1):
        d.rectangle([x0, y0, x1, y1], fill=(*stone[1], 255))
        d.rectangle([x0 + 2, y0 + 2, x1 - 2, y1 - 2], fill=(*ink[1], 255))
    panel(48, 40, 228, 112)                                     # logo
    panel(48, 220, 228, 380)                                    # Croaksworth, the judge
    im.alpha_composite(h1, (106, 268))
    d.ellipse([452, 22, 508, 78], fill=(*stone[2], 255))        # spell wheel
    d.ellipse([456, 26, 504, 74], fill=(*velvet[1], 255))
    panel(736, 136, 912, 220)                                   # pond
    panel(736, 236, 912, 340)                                   # miscast meter, 9 pips
    for i in range(9):
        x = 754 + i * 17 + (i // 3) * 6
        d.rectangle([x, 300, x + 10, 316], fill=(*(velvet[3] if i < 4 else stone[1]), 255))
    d.rectangle([0, 470, W, H], fill=(*stone[0], 255))          # control bar
    d.rectangle([0, 470, W, 471], fill=(*stone[2], 255))
    d.rounded_rectangle([420, 482, 540, 528], 6, fill=(*gold[2], 255))
    for x0 in (40, 160, 700, 820):
        d.rounded_rectangle([x0, 488, x0 + 100, 522], 4, fill=(*stone[1], 255))
    return im


def main():
    d = A.DIRECTIONS["A00b"]
    mats = A.materials(d)
    style = d["style"]
    pal = {tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in (ART / "_anchor" / "palette.hex").read_text().split()}
    out_s, out_a = ART / "symbols", ART / "animations"
    out_s.mkdir(parents=True, exist_ok=True)
    out_a.mkdir(parents=True, exist_ok=True)
    frames = [render(f, mats, style) for f in range(6)]
    img, glow = frames[0]
    img.save(out_s / "H1_croaksworth_1x.png")
    x2(img).save(out_s / "H1_croaksworth.png")
    glow.save(out_s / "H1_croaksworth_glow_1x.png")
    strip = Image.new("RGBA", (64 * 6, 64), (0, 0, 0, 0))
    gstrip = strip.copy()
    for i, (f, g) in enumerate(frames):
        strip.alpha_composite(f, (i * 64, 0))
        gstrip.alpha_composite(g, (i * 64, 0))
    strip.save(out_a / "H1_idle_sheet_1x.png")
    gstrip.save(out_a / "H1_idle_glow_sheet_1x.png")
    x2(strip).save(out_a / "H1_idle_sheet.png")
    # preview GIF at 12 fps, 4x, on a dark cell
    bgc = (*mats["ink"].colors[1], 255)
    gif = []
    for f, _ in frames:
        cell = Image.new("RGBA", (64, 64), bgc)
        cell.alpha_composite(f)
        gif.append(cell.resize((256, 256), Image.Resampling.NEAREST).convert("RGB"))
    gif[0].save(out_a / "H1_idle_preview.gif", save_all=True, append_images=gif[1:], duration=83, loop=0)
    m = mockup(mats, img)
    m.save(ART / "_anchor" / "H1_mockup_1x.png")
    x2(m).save(ART / "_anchor" / "H1_mockup.png")
    # QA: size, palette, binary alpha
    for name, im in (("H1_croaksworth_1x", img), ("H1_idle_sheet_1x", strip)):
        data = list(im.get_flattened_data())
        off = {c[:3] for c in data if c[3] and c[:3] not in pal}
        alpha = {c[3] for c in data} <= {0, 255}
        print(name, im.size, "off-palette:", len(off), "binary alpha:", alpha, "colors:", len({c[:3] for c in data if c[3]}))
    print("glow pixels per frame:", [sum(1 for c in g.get_flattened_data() if c[3]) for _, g in frames])


if __name__ == "__main__":
    main()
