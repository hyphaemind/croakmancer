"""Character restart, step 1 (redo): uncanny cartoon caricature busts, ink and cel.

    ../.venv-art/Scripts/python art/_src/busts_ink.py [--review DIR]     (from the repo root)

Skill uncanny-cartoon-pixel-art (toolkit inkcel.py). H1 Croaksworth at three intensities and H2
Ignatia at the strongest, 64x64 head-and-shoulders busts: black ink outlines, flat color with one
cel shadow, every wrinkle, bag, tendon and tooth drawn as a line, wide eyes with tiny irises, pink
flush, big outlined teeth with gums. Original characters only.
"""

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT.parent / "slot-studio" / "skills" / "uncanny-cartoon-pixel-art" / "scripts"))
from inkcel import Ink, Part, check_palette  # noqa: E402
from PIL import Image  # noqa: E402

ART = ROOT / "art"


def h(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


PAL = {k: h(v) for k, v in {
    "ink": "#140e12", "bg": "#1f1a24",
    # human skin, pale and a little sallow, with pink flush
    "skin": "#e9c3a2", "skin_sh": "#c9967a", "skin_hi": "#f7e0c8", "skin_line": "#8c4f42",
    "flush": "#e79a8e", "flush_dk": "#c96a64",
    # toad skin
    "toad": "#8a9a4e", "toad_sh": "#647538", "toad_hi": "#b3c27a", "toad_line": "#3b4722",
    "toad_flush": "#c99a82", "belly": "#e2d49a", "belly_sh": "#bfae70", "belly_line": "#8a7a45",
    # eyes
    "white": "#f6f1e6", "white_sh": "#d8d0c0", "rim": "#e2787a", "vein": "#cf5a5e",
    "iris_b": "#5f93c8", "iris_bd": "#2f5a88", "iris_g": "#c9a23a", "iris_gd": "#8a6418",
    # mouth
    "tooth": "#f2e8c6", "tooth_sh": "#cdbb88", "gum": "#e48a90", "gum_dk": "#b85a66", "mouth": "#3c1219",
    "tongue": "#c85d68", "drool": "#cfeaf2", "drool_dk": "#94c6da",
    # props
    "gold": "#f0c23e", "gold_sh": "#bf871c", "gold_hi": "#fff0a0", "jewel": "#5ee05a", "jewel_hi": "#d8ffc0",
    "red": "#c63c3a", "red_sh": "#8f2632", "red_hi": "#e5675a",
    "hair": "#cfccc2", "hair_sh": "#a09d92", "hair_line": "#6e6b62",
    "fire": "#ff7a1a", "fire_y": "#ffc93c", "fire_w": "#fff3b0", "fire_r": "#d7401b",
    "steam": "#c9ccc8", "steam_sh": "#a7aba8",
}.items()}

TIERS = {
    "mild": dict(eye=6.0, eye_r=6.0, grin=15, lift=3, gape=3, rows=1, wr=3, bags=1, flush=1, sweat=0, sag=0, head=25),
    "strong": dict(eye=7.0, eye_r=6.6, grin=19, lift=5, gape=5, rows=1, wr=6, bags=2, flush=2, sweat=1, sag=1, head=26),
    "extreme": dict(eye=8.2, eye_r=6.8, grin=22, lift=6, gape=8, rows=2, wr=9, bags=3, flush=3, sweat=2, sag=3, head=27),
}


# ---------------------------------------------------------------------------- face kit
def eye(k: Ink, cx, cy, rx, ry, look, iris, bags, skin_parts, line, flush, veins=2, lid=0.0):
    """Wide round eye, white all around a small iris; pupil 1 px; catchlight; red rim on the lower
    lid; veins at the corners; bag lines and an upper-lid crease drawn as lines."""
    k.ellipse(cx, cy, rx, ry, "eye")
    ix, iy = round(cx + look[0]), round(cy + look[1])
    k.fill_ellipse(ix, iy, 1.6, 1.6, iris)
    k.px(ix + 1, iy + 1, iris + "d")
    k.px(ix, iy, "ink")
    k.px(ix - 1, iy - 1, "white")
    # red rim inside the lower lid, veins at the outer corners
    for x in range(round(cx - rx * 0.75), round(cx + rx * 0.75) + 1):
        u = (x + 0.5 - cx) / rx
        y = round(cy + ry * math.sqrt(max(0, 1 - u * u)) - 1.2)
        k.px(x, y, "rim", only=("eye",))
    for s in range(veins):
        side = -1 if s % 2 == 0 else 1
        x0 = round(cx + side * (rx - 1))
        k.line(x0, round(cy + (s // 2)), round(cx + side * (rx * 0.45)), round(cy - 1 + s), "vein", only=("eye",))
    # lid crease above, bags below (arcs), flush on the lids
    k.arc(cx, cy - ry - 1.2 + lid, rx * 0.95, 1.8, 200, 340, line, only=skin_parts)
    for i in range(bags):
        k.arc(cx, cy + ry + 1.0 + i * 1.7, rx * (0.85 - i * 0.12), 1.6, 25, 155, line, only=skin_parts)
    if flush:
        for x in (round(cx - rx - 1), round(cx + rx + 1)):
            k.px(x, round(cy), flush, only=skin_parts)
            k.px(x, round(cy + 1), flush, only=skin_parts)


def mouth(k: Ink, cx, y0, hw, lift, gape, rows, line=None, skin_parts=()):
    """Strained grin: curved opening (corners up), pink gums, big outlined teeth (2 px wide with
    1 px ink gaps, right side shaded), optional lower row and tongue."""
    top, bot = {}, {}
    for x in range(round(cx - hw), round(cx + hw) + 1):
        u = (x + 0.5 - cx) / hw
        t = y0 - lift * u * u
        b = t + 1 + gape * math.sqrt(max(0.0, 1 - u * u))
        top[x], bot[x] = round(t), round(b)
    pts = [(x, top[x]) for x in sorted(top)] + [(x + 1, bot[x] + 1) for x in sorted(bot, reverse=True)]
    k.poly(pts, "mouth")
    xs = sorted(top)
    for x in xs:
        for y in range(top[x], bot[x] + 1):
            k.px(x, y, "mouth", only=("mouth",))
    inner = [x for x in xs if k.part[top[x]][x] == "mouth"]
    # gums
    for x in inner:
        k.px(x, top[x], "gum", only=("mouth",))
        if bot[x] - top[x] >= 5:
            k.px(x, top[x] + 1, "gum", only=("mouth",))
    # upper teeth
    for i, x in enumerate(inner[1:-1]):
        g = 2 if bot[x] - top[x] >= 5 else 1
        span = bot[x] - top[x] - g
        th = max(1, min(4, span if rows == 1 else span // 2))
        col = (x - inner[0]) % 3
        if col == 0:
            for j in range(th):
                k.px(x, top[x] + g + j, "ink", only=("mouth",))
            continue
        for j in range(th):
            k.px(x, top[x] + g + j, "tooth" if col == 1 else "tooth_sh", only=("mouth",))
    if rows == 2:
        for x in inner[1:-1]:
            k.px(x, bot[x], "gum_dk", only=("mouth",))
            th = max(1, min(3, (bot[x] - top[x]) // 2 - 1))
            col = (x - inner[0] + 1) % 3
            for j in range(th):
                yy = bot[x] - 1 - j
                if col == 0:
                    k.px(x, yy, "ink", only=("mouth",))
                else:
                    k.px(x, yy, "tooth_sh" if col == 2 else "tooth", only=("mouth",))
        mid = round(cx)
        for x in range(mid - 3, mid + 4):
            if k.part[bot[mid] - 4][x] == "mouth" and abs(x - mid) < 3:
                k.px(x, bot[x] - 4, "tongue", only=("mouth",))
    return top, bot


def drool(k: Ink, x, y, n):
    for j in range(n):
        k.px(x, y + j, "drool" if j % 2 == 0 else "drool_dk")
    k.px(x, y + n, "drool")
    k.px(x + 1, y + n, "drool_dk")


def sweat_drop(k: Ink, x, y):
    k.poly([(x + 1, y), (x + 3, y + 3), (x + 3, y + 5), (x + 1, y + 6), (x - 1, y + 5), (x - 1, y + 3)], "drop")
    k.px(x, y + 3, "white")


# ---------------------------------------------------------------------------- crown
def crown() -> Ink:
    c = Ink(26, 16)
    c.rect(1, 10, 24, 5, "crown")
    for i, x0 in enumerate((1, 9, 17)):
        tip = (2, 1, 3)[i]
        c.poly([(x0, 11), (x0 + 4, tip), (x0 + 8, 11)], "crown")
        c.ellipse(x0 + 4, tip, 1.6, 1.6, "crown")
    c.line(1, 12, 24, 12, "gold_sh")
    c.px(12, 12, "jewel")
    c.px(13, 12, "jewel")
    c.px(12, 11, "jewel_hi")
    c.px(5, 12, "red")
    c.px(20, 12, "red")
    c.line(10, 6, 11, 9, "gold_sh")                                   # a dent
    return c


# ---------------------------------------------------------------------------- H1
def H1(tier: str):
    """Archmage Croaksworth: a toad, rendered like a cartoon gone uncanny. Wide human eyes with
    pinprick irises staring past you, a proud enormous grin of outlined human teeth and pink gums,
    every wrinkle drawn, flushed snout, a crown slipping over one eye, official sash and medal."""
    T = TIERS[tier]
    k = Ink(64, 64)
    k.ellipse(32, 71, 34, 17, "body")
    k.poly([(0, 59), (9, 55), (64, 63), (64, 64), (44, 64)], "sash", only=("body",))
    k.ellipse(41, 60, 2.6, 2.6, "medal")
    k.ellipse(32, 51 + T["sag"] * 0.4, 15 + T["sag"], 5.5 + T["sag"] * 0.5, "throat")
    hw = T["head"]
    k.ellipse(32, 36, hw, 15, "head")
    E, Er = T["eye"], T["eye_r"]
    lx, rx_ = 19.5, 44.5
    k.ellipse(lx, 23, E + 2.4, E + 2, "head")
    k.ellipse(rx_, 23.5, Er + 2.4, Er + 2, "head")
    skin = ("head",)
    # flush first so lines sit on top
    if T["flush"]:
        k.fill_ellipse(32, 33.5, 5 + T["flush"], 2.2, "toad_flush", only=skin)
        for cx in (11.5, 52.5):
            k.fill_ellipse(cx, 34, 2.5 + T["flush"] * 0.6, 2, "toad_flush", only=skin)
    look = (-1.6 - E * 0.15, -1.4)
    eye(k, lx, 23, E, E * 0.95, look, "iris_g", T["bags"], skin, "toad_line", "toad_flush" if T["flush"] else None, veins=2 + (T["flush"] > 1))
    eye(k, rx_, 23.5, Er, Er * 0.95, look, "iris_g", T["bags"], skin, "toad_line", "toad_flush" if T["flush"] else None, veins=2)
    # nostrils
    k.px(29, 33, "ink")
    k.px(35, 33, "ink")
    k.px(30, 32, "toad_line")
    k.px(34, 32, "toad_line")
    # wrinkles, drawn as lines (order = severity)
    wr = [
        lambda: k.arc(32, 30, 4.5, 1.5, 200, 340, "toad_line", only=skin),          # brow pinch
        lambda: k.polyline([(26, 34), (22, 37), (32 - T["grin"] + 2, 38)], "toad_line", only=skin),
        lambda: k.polyline([(38, 34), (42, 37), (32 + T["grin"] - 2, 38)], "toad_line", only=skin),
        lambda: k.arc(32, 28, 3, 1.2, 200, 340, "toad_line", only=skin),
        lambda: k.arc(32, 48, 10, 1.6, 20, 160, "toad_line", only=skin),             # chin fold
        lambda: k.polyline([(8, 30), (9, 34), (8, 38)], "toad_line", only=skin),
        lambda: k.polyline([(56, 30), (55, 34), (56, 38)], "toad_line", only=skin),
        lambda: k.arc(32, 50, 13, 1.8, 15, 165, "toad_line", only=skin),
        lambda: k.polyline([(27, 15), (29, 18)], "toad_line", only=skin),
    ]
    for f in wr[:T["wr"]]:
        f()
    # throat folds
    for i in range(1 + (T["sag"] > 1)):
        k.arc(32, 51 + i * 2 + T["sag"] * 0.4, 9 - i * 2, 1.4, 20, 160, "belly_line", only=("throat",))
    # warts: a dark dot with a light dot
    for x, y in ((12, 27), (16, 42), (48, 43), (53, 28), (24, 29), (40, 29)):
        if k.part[y][x] == "head" and k.fixed[y][x] is None:
            k.px(x, y, "toad_sh")
            k.px(x - 1, y - 1, "toad_hi")
    mouth(k, 32, 41, T["grin"], T["lift"], T["gape"], T["rows"])
    drool(k, round(32 + T["grin"] * 0.72), 42, 2 + T["rows"] + T["gape"] // 3)
    if T["sweat"]:
        sweat_drop(k, 8, 16)
    if T["sweat"] > 1:
        sweat_drop(k, 55, 30)
    k.blit(crown(), 46, 18 + Er * 0.2, 16, 13, 15)
    parts = {
        "body": Part("toad", "toad_sh", depth=3), "sash": Part("red", "red_sh", "red_hi", depth=2),
        "medal": Part("gold", "gold_sh", "gold_hi", depth=1), "throat": Part("belly", "belly_sh", depth=2),
        "head": Part("toad", "toad_sh", "toad_hi", depth=3), "eye": Part("white", "white_sh", depth=1),
        "mouth": Part("mouth"), "crown": Part("gold", "gold_sh", "gold_hi", depth=1),
        "drop": Part("drool", "drool_dk", depth=1),
    }
    return k, parts


# ---------------------------------------------------------------------------- H2
def H2(tier: str = "extreme"):
    """Ignatia Soot: elderly pyromancer with a neck stretched far too long, a long face, a swollen
    hooked nose, wide eyes with tiny irises staring past you, a huge proud grin of outlined teeth and
    gums, every wrinkle and tendon drawn, flushed nose and cheeks, stringy grey hair and a bun, a
    soaked robe. Her bucket of burning water is just below the frame; the flames lick up into it."""
    k = Ink(64, 64)
    k.poly([(0, 64), (3, 56), (15, 51), (27, 53), (40, 53), (50, 56), (56, 64)], "robe")
    k.poly([(25, 34), (36, 34), (35, 45), (37, 54), (24, 54), (26, 45)], "neck")
    k.poly([(17, 13), (21, 5), (29, 2), (37, 4), (42, 10), (43, 19), (41, 28), (37, 35), (31, 39), (25, 37), (20, 30), (17, 21)], "head")
    k.poly([(15, 15), (17, 6), (24, 1), (34, 0), (41, 3), (44, 10), (40, 7), (31, 5), (23, 8), (19, 16)], "hair")
    k.ellipse(13.5, 6, 4.2, 3.6, "hair")
    k.poly([(38, 16), (42, 18), (45, 22), (47, 26), (44, 28), (39, 27)], "nose")
    skin = ("head", "neck", "nose")
    line = "skin_line"
    # flush
    k.fill_ellipse(44, 25.5, 2.4, 1.8, "flush", only=("nose",))
    k.px(45, 24, "skin_hi", only=("nose",))
    for cx, cy in ((23, 25), (39, 24)):
        k.fill_ellipse(cx, cy, 2.6, 1.6, "flush", only=("head",))
    look = (1.4, -1.3)
    eye(k, 26, 17, 4.6, 4.2, look, "iris_b", 3, ("head",), line, "flush", veins=3)
    eye(k, 36.5, 17, 4.0, 3.9, look, "iris_b", 3, ("head",), line, "flush", veins=2)
    # strained raised brows (hair color), forehead lines, crow's feet
    k.polyline([(21, 11), (24, 9), (30, 10)], "hair_sh", only=("head",))
    k.polyline([(33, 10), (37, 9), (41, 11)], "hair_sh", only=("head",))
    k.arc(31, 9, 7, 1.4, 200, 340, line, only=("head",))
    k.arc(31, 11.5, 5, 1.2, 200, 340, line, only=("head",))
    for dy in (-1, 1):
        k.line(41, 17 + dy, 43, 17 + dy * 2, line, only=("head",))
    k.line(20, 17, 18, 16, line, only=("head",))
    k.line(20, 19, 18, 20, line, only=("head",))
    # nose: nostril, wart, bridge line
    k.px(42, 27, "ink")
    k.px(43, 21, "skin_sh", only=("nose",))
    k.px(42, 20, "skin_hi", only=("nose",))
    # big grin
    top, bot = mouth(k, 31, 32, 9, 4, 4, 2)
    # nasolabial folds, jowls, chin
    k.polyline([(38, 27), (40, 30), (40, 33)], line, only=("head",))
    k.polyline([(24, 27), (22, 30), (22, 33)], line, only=("head",))
    k.polyline([(21, 33), (23, 36), (26, 38)], line, only=("head",))
    k.polyline([(41, 32), (39, 35), (36, 37)], line, only=("head",))
    k.arc(31, 38, 3, 1, 20, 160, line, only=("head",))
    # neck: tendons, rings, throat knob
    k.polyline([(28, 39), (27, 46), (25, 53)], line, only=("neck",))
    k.polyline([(33, 39), (34, 46), (35, 53)], line, only=("neck",))
    for y in (42, 48):
        k.line(29, y, 32, y, line, only=("neck",))
    k.px(30, 45, "skin_hi")
    k.px(31, 45, "skin_hi")
    # hair strands
    for pts in (((20, 7), (26, 4), (33, 3)), ((22, 9), (30, 6), (38, 6)), ((11, 5), (15, 4)), ((12, 8), (16, 7))):
        k.polyline(list(pts), "hair_line", only=("hair",))
    for pts in (((18, 15), (17, 22), (18, 29)), ((42, 9), (44, 15), (43, 20))):
        k.polyline(list(pts), "hair_sh")
        k.polyline([(x + 1, y) for x, y in pts], "hair_line")
    drool(k, 26, 36, 4)
    # robe: wet folds and sheen
    for a, b in (((10, 54), (7, 63)), ((21, 55), (20, 63)), ((43, 56), (46, 63))):
        k.line(*a, *b, "red_sh", only=("robe",))
    for x, y in ((12, 55), (13, 57), (23, 57), (24, 59), (44, 58)):
        k.px(x, y, "red_hi", only=("robe",))
    # flames from the bucket below the frame, and steam
    k.poly([(44, 64), (46, 55), (48, 58), (51, 47), (54, 56), (57, 50), (60, 57), (63, 51), (64, 64)], "fire")
    k.poly([(47, 64), (49, 58), (51, 60), (53, 53), (55, 60), (58, 56), (61, 64)], "fire_in")
    k.poly([(50, 64), (52, 60), (54, 62), (57, 59), (59, 64)], "fire_core")
    for i, (x, y, r) in enumerate(((54, 43, 2.6), (52, 37, 3.2), (55, 30, 3.6), (52, 22, 3.4), (55, 15, 2.8))):
        k.ellipse(x, y, r, r * 0.85, "steam", only=(None, "steam"))
    parts = {
        "robe": Part("red", "red_sh", "red_hi", depth=3), "neck": Part("skin", "skin_sh", depth=2),
        "head": Part("skin", "skin_sh", "skin_hi", depth=3), "nose": Part("skin", "skin_sh", "skin_hi", depth=2),
        "hair": Part("hair", "hair_sh", depth=2), "eye": Part("white", "white_sh", depth=1),
        "mouth": Part("mouth"), "fire": Part("fire_r", "fire_r", depth=1), "fire_in": Part("fire", "fire", depth=1, inner=False),
        "fire_core": Part("fire_y", "fire_w", depth=1, outline=False), "steam": Part("steam", "steam_sh", depth=2, outline=False),
    }
    return k, parts


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--review", default="")
    a = ap.parse_args()
    out = ART / "_anchor" / "step1"
    out.mkdir(parents=True, exist_ok=True)
    (ART / "_anchor" / "palette.hex").write_text("\n".join("%02x%02x%02x" % c for c in dict.fromkeys(PAL.values())) + "\n")
    names = list(PAL)
    cell = 16
    pim = Image.new("RGB", (cell * 8, cell * math.ceil(len(names) / 8)), PAL["bg"])
    for i, n in enumerate(names):
        pim.paste(PAL[n], ((i % 8) * cell, (i // 8) * cell, (i % 8 + 1) * cell, (i // 8 + 1) * cell))
    pim.save(ART / "_anchor" / "palette_ramps.png")
    results = []
    for name, fn, t in [(f"H1_{t}", H1, t) for t in ("mild", "strong", "extreme")] + [("H2_extreme", H2, "extreme")]:
        k, parts = fn(t)
        img = k.render(PAL, parts)
        img.save(out / f"{name}_1x.png")
        img.resize((256, 256), Image.Resampling.NEAREST).save(out / f"{name}_4x.png")
        data = list(img.get_flattened_data())
        print(name, img.size, "off-palette:", check_palette(img, PAL), "binary alpha:", {c[3] for c in data} <= {0, 255},
              "colors:", len({c[:3] for c in data if c[3]}))
        results.append((name, img))
    bg = (*PAL["bg"], 255)
    sheet = Image.new("RGBA", (4 * 256 + 5 * 8, 256 + 16 + 64 + 16), bg)
    for i, (name, img) in enumerate(results):
        x = 8 + i * 264
        sheet.alpha_composite(img.resize((256, 256), Image.Resampling.NEAREST), (x, 8))
        sheet.alpha_composite(img, (x + 96, 256 + 24))
    sheet.save(out / "step1_sheet.png")
    print("palette colors:", len(set(PAL.values())))
    if a.review:
        for name, img in results:
            c = Image.new("RGBA", (72, 72), bg)
            c.alpha_composite(img, (4, 4))
            c.resize((576, 576), Image.Resampling.NEAREST).save(Path(a.review) / f"{name}_8x.png")


if __name__ == "__main__":
    main()
