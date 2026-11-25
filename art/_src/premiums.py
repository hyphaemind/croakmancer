"""Premiums H2 to H5: final symbols, glow masks, idle loops (phase 3).

    ../.venv-art/Scripts/python art/_src/premiums.py [--review DIR]      (from the repo root)

Same direction, lighting and palette as H1 (A00b, standard, art/_anchor/palette.hex). Each function
takes the idle frame index; the idle motion follows brief section 6.
"""

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import anchors_v2 as A  # noqa: E402
from pixellight import Light, Sprite  # noqa: E402
from PIL import Image  # noqa: E402

ART = HERE.parents[1] / "art"
TAU = 2 * math.pi


def wisp(s: Sprite, x, y, rx, ry, m="steam", only=(None, "fire"), checker=True):
    """Translucent puff: solid core, checkered rim (checker=False: solid soft puff)."""
    for yy in range(int(y - ry), int(y + ry) + 1):
        for xx in range(int(x - rx), int(x + rx) + 1):
            e = ((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2
            if e <= 0.45 or (e <= 1 and (not checker or (xx + yy) % 2 == 0)):
                s.set(xx, yy, m, only=only)


# ============================================================================ H2 Ignatia Soot
def H2(f: int = 0):
    """Tall elderly pyromancer, soaking wet crimson robe clinging and dripping, grey bun coming
    loose, proud grin, a wooden bucket of burning water lighting her face and robe from below.
    Idle (8): flames dance, steam curls upward, drips fall from the hem and sleeve."""
    s = Sprite(64, 64)
    ph = f / 8 * TAU
    # robe: narrow at the shoulders, clinging, flared and heavy at the hem
    s.poly([(18, 20), (31, 20), (36, 40), (41, 61), (7, 61), (13, 38)], "wetred")
    s.poly([(18, 21), (11, 34), (12, 46), (16, 46), (20, 33)], "wetred")          # hanging sleeve
    s.poly([(29, 21), (35, 23), (43, 32), (40, 36), (31, 28)], "wetred")         # arm to the bucket
    for a, b, c in (((16, 24), (14, 42), (11, 60)), ((22, 26), (21, 44), (19, 60)), ((27, 27), (28, 44), (29, 60)),
                    ((32, 38), (34, 50), (37, 60)), ((14, 35), (13, 40), (13, 45))):
        s.crease([a, b, c], 1.2, 1.3)
    for x in range(8, 41, 4):                                                  # ragged wet hem
        s.set(x, 61, None)
    for x, y0, n in ((15, 27, 4), (20, 33, 5), (27, 34, 3), (32, 45, 4), (13, 38, 3), (24, 50, 3)):   # wet sheen streaks
        for k in range(n):
            s.fix(x + (k > 2), y0 + k, "red", 4 if k < 2 else 3, only=("wetred",))
    s.stamp(["ss", "sS", " s"], {"s": ("skin", 1), "S": ("skin", 2)}, 13, 46)  # bony left hand
    # head in 3/4 view facing right, long neck, sharp features
    s.ellipse(25, 12.5, 5.2, 6.6, "skin")
    s.rect(23, 18, 4, 3, "skin")
    s.ellipse(24, 7.5, 6, 3.2, "grey")
    s.rect(19, 7, 2, 6, "grey")
    s.ellipse(20, 4.5, 3, 2.6, "grey")                                         # bun, coming loose
    s.crease([(18, 4.5), (22, 4.5)], 0.6, 0.9)
    for pts in (((19, 9), (17, 14), (18, 17)), ((22, 2), (25, 0)), ((27, 7), (30, 10))):
        s.polyline(list(pts), "grey")
    s.stamp([
        "  bbbb ",
        "   k  k",
        " w    n",
        " w    n",
        "  mMMMm",
        "   mmm ",
    ], {"b": ("stone", 1), "k": ("ink", 0), "n": ("skin", 1), "w": ("skin", 1), "m": ("red", 0), "M": ("stone", 5)}, 23, 9)
    s.fix(30, 13, "skin", 3)
    s.ellipse(42, 33, 2, 2, "skin")                                            # hand on the handle
    # wooden bucket with iron hoops and planks
    s.poly([(40, 37), (58, 37), (56, 54), (42, 54)], "wood")
    for x in (44, 48, 52):
        s.crease([(x, 38), (x + (x - 49) / 9, 53)], 0.7, 1.0)
    for y in (40, 51):
        s.line(40, y, 58, y, "stone", only=("wood",))
    s.polyline([(41, 36), (45, 31), (51, 30), (56, 34)], "stone")
    s.ellipse(49, 37, 8.5, 1.6, "water")
    s.line(43, 37, 53, 37, "water", level=3)
    # the water is on fire: three tongues whose tips dance per frame
    t1 = 25 + 2 * math.sin(ph)
    t2 = 16 + 3 * math.sin(ph + 2.1)
    t3 = 21 + 2 * math.sin(ph + 4.2)
    s.poly([(41, 36), (43, t1), (46, 30), (48 + math.sin(ph), t2), (51, 27), (53, t3), (57, 36)], "fire", level=2)
    s.poly([(43, 36), (46, t1 + 3), (48, 31), (50 + math.sin(ph + 1), t2 + 6), (52, 30), (55, 36)], "fire", level=3)
    s.poly([(46, 36), (48, 30 + math.sin(ph)), (50, 33), (52, 36)], "fire", level=4)
    if f % 4 in (1, 2):                                                        # an ember leaving
        s.fix(54, int(t3) - 3 - f % 4, "fire", 3)
    # steam rising and curling: puffs climb 1 px per frame on an 8-frame cycle
    # one curling steam column: overlapping solid puffs on an S curve, drifting up per frame
    for i in range(-1, 7):
        t = (i + f / 8) / 7
        if not 0 <= t < 1:
            continue
        y = 18 - t * 17
        x = 49 + math.sin(t * 5 + ph) * 3.5 + t * 4                  # full period: seamless loop
        r = (2.2 + t * 2.4) * min(1.0, (1 - t) / 0.18)                 # thins out at the top
        if r >= 0.8:                                                   # emerges from behind the flames
            wisp(s, x, y, r, r * 0.8, m="embersteam", only=(None,), checker=False)
    # drips: one from the hem, one from the sleeve
    for x, y0, off in ((24, 61, 0), (13, 49, 4), (35, 61, 2)):
        k = (f + off) % 8
        if k < 3:
            s.fix(x, y0 + k, "water", 3 - (k > 1))
    flick = 1 + 0.06 * math.sin(ph * 2)
    return s, [Light(49, 31, 34, 0.42 * flick, tint="fire", tint_at=0.62), Light(49, 30, 18, 0.25 * flick)]


# ============================================================================ H3 Grimsby
CHAIR_TURN = [0, 0, -1, -1, -2, -2, -1, 0]   # chair face slides toward Grimsby and back
BEARD_SWAY = [0, 0.5, 1, 1, 0.5, 0, -0.5, -0.5]
EYE_PULSE = [0.30, 0.33, 0.36, 0.38, 0.36, 0.33, 0.30, 0.28]


def H3(f: int = 0):
    """Gaunt old necromancer, long white beard, tattered black hood, glowing green eyes, one bony
    hand raised, beside a high-backed chair with glowing green eyes. Idle (8): the chair slowly
    turns its head toward him, the beard sways, the eye glow pulses."""
    s = Sprite(64, 64)
    t = CHAIR_TURN[f]
    # the chair: carved high back with a crest, seat, legs, stretcher
    s.rect(40, 6, 3, 56, "wood")
    s.rect(58, 6, 3, 56, "wood")
    s.poly([(40, 9), (44, 4), (50, 2), (56, 4), (61, 9), (61, 33), (40, 33)], "wood")
    s.crease([(43, 10), (58, 10), (58, 30), (43, 30), (43, 10)], 0.6, 1.0)
    s.rect(36, 38, 26, 4, "wood")
    s.rect(37, 42, 3, 20, "wood")
    s.rect(57, 42, 3, 20, "wood")
    s.rect(41, 34, 3, 4, "wood")
    s.line(39, 54, 58, 54, "wood")
    s.crease([(36, 41), (62, 41)], 0.5, 1.0)
    for y in (16, 24):                                                         # wood grain
        s.crease([(45, y), (56, y + 1)], 0.3, 0.8)
    g = 3 if EYE_PULSE[f] > 0.34 else 2
    s.stamp([
        "bb      bb",
        " bb    bb ",
        " gGg  gGg ",
        "  g    g  ",
    ], {"b": ("wood", 0), "g": ("glow", g - 1), "G": ("glow", g)}, 46 + t, 12)
    s.crease([(47 + t, 22), (54 + t, 22)], 0.9, 1.0)                          # grim carved mouth
    s.crease([(47 + t, 22), (46 + t, 24)], 0.6, 1.0)
    # Grimsby: tall tattered hood and robe
    s.poly([(18, 1), (24, 7), (28, 19), (33, 62), (4, 62), (9, 19), (12, 7)], "hood")
    for x in range(5, 33, 4):
        s.poly([(x, 62), (x + 2, 57), (x + 4, 62)], None)
    for a, b in (((12, 24), (9, 60)), ((20, 30), (21, 60)), ((26, 28), (29, 60))):
        s.crease([a, b], 0.9, 1.3)
    # raised sleeve and bony hand with a spell wisp
    s.poly([(10, 24), (4, 14), (8, 11), (14, 21)], "hood")
    s.stamp([
        " p p p  ",
        " p p p  ",
        " p p p p",
        "pp ppppp",
        " pppppp ",
        "  pppp  ",
        "   PPP  ",
    ], {"p": "bone", "P": ("stone", 1)}, 0, 5)
    s.stamp([" g ", "gGg", " g "], {"g": ("glow", 2), "G": ("glow", 3)}, 3, 0 - (f % 4 in (2, 3)) + 1)
    # face in the hood shadow, sunken cheeks, long white beard that sways
    s.ellipse(18.5, 13, 5, 5.8, "shadow")
    s.ellipse(18.5, 14, 3, 4.6, "pale")
    w = BEARD_SWAY[f]
    s.poly([(15, 17), (22, 17), (24 + w * 0.5, 28), (21 + w, 41), (18 + w * 1.5, 45), (16 + w, 34)], "hair")
    for a, b in (((17, 19), (17 + w, 38)), ((20, 19), (20 + w, 40))):
        s.crease([a, b], 0.5, 0.9)
    s.stamp(["G  G", "g  g", " nn "], {"G": ("glow", g), "g": ("glow", g - 1), "n": ("pale", 0)}, 16, 12)
    k = EYE_PULSE[f]
    lights = [Light(18, 13.5, 9, k, tint="glow", tint_at=0.62), Light(4, 2, 7, 0.2),
              Light(50.5 + t, 14.5, 9, k, tint="glow", tint_at=0.66)]
    return s, lights


# ============================================================================ H4 Old Mossbeard
BREATH = [0, 0.5, 1, 1.5, 2, 1.5, 1, 0.5]      # beard rise with the snore
SNORE = [1.2, 1.6, 2.0, 2.5, 3.0, 2.2, 1.4, 1.0]
BIRD = [1, 1, None, None, None, 1, 0, 0]       # bird head above the nest (None = ducked)
DARK_WINDOW = [None, 2, None, 4, None, 0, None, 3]


def H4(f: int = 0):
    """Ancient sleeping druid, eyes closed, snoring, an enormous grey beard holding a mushroom town
    with lit windows and a mayor's banner, mossy robe, gnarled staff with a bird's nest.
    Idle (8): the beard rises and falls with the snore, windows blink, the bird peeks out."""
    s = Sprite(64, 64)
    b = BREATH[f]
    # gnarled staff, nest, bird
    s.poly([(55, 9), (58, 9), (57, 62), (54, 62)], "wood")
    for y in (18, 31, 44):
        s.bump(56, y, 2.4, 1.6)
        s.set(53, y, "wood")
        s.set(59, y + 1, "wood")
    if BIRD[f] is not None:
        by = 4 + BIRD[f]
        s.ellipse(57, by, 2.2, 2, "water")
        s.fix(57, by - 1, "ink", 0)
        s.fix(60, by, "gold", 3)
    s.ellipse(56.5, 8.5, 6.5, 3.2, "toad")                                       # round nest
    for y in (7.5, 9.5):
        s.crease([(51, y), (62, y)], 0.5, 0.8)
    for x0, y0, x1, y1 in ((50, 8, 48, 7), (62, 9, 63, 7), (52, 11, 50, 12)):    # stray twigs
        s.line(x0, y0, x1, y1, "toad", level=2)
    # mossy robe with moss texture
    s.poly([(9, 22), (47, 22), (53, 62), (3, 62)], "moss")
    s.poly([(46, 26), (54, 34), (52, 38), (44, 32)], "moss")
    s.ellipse(53, 36, 2.4, 2.2, "skin")
    for a, c in (((8, 30), (5, 60)), ((47, 34), (50, 60))):
        s.crease([a, c], 0.8, 1.3)
    for x, y in ((5, 50), (7, 44), (49, 50), (51, 57), (6, 57)):
        s.fix(x, y, "moss", 3)
        s.fix(x + 1, y + 1, "moss", 1)
    # floppy moss hat with a mushroom
    s.poly([(25, 0), (31, 0), (41, 5), (46, 12), (10, 12)], "moss")
    s.rect(8, 11, 41, 3, "moss")
    s.crease([(9, 12), (48, 12)], 0.6, 1.0)
    s.stamp([" ccc ", "cCcCc", "  s  "], {"c": "cap", "C": ("beige", 4), "s": ("beige", 3)}, 36, 2)
    s.ellipse(28, 17.5, 9.5, 4.5, "skin")
    # the beard rises with the breath (lower half moves more)
    pts = [(15, 20), (41, 20), (48, 31 - b * .3), (47 + b * .3, 49 - b * .6), (43, 62 - b), (38, 57 - b), (33, 62 - b),
           (28, 57 - b), (23, 62 - b), (18, 57 - b), (13, 62 - b), (9 - b * .3, 49 - b * .6), (8, 31 - b * .3)]
    s.poly(pts, "beard")
    for x0, x1 in ((12, 11), (17, 15), (22, 21), (28, 28), (34, 35), (39, 41), (44, 46)):
        s.crease([(x0, 23), ((x0 + x1) / 2 + 1, 40 - b * .5), (x1, 58 - b)], 1.0, 1.1)
    s.stamp([
        "HHHHH    HHHHH",
        " kkk      kkk ",
        "      NN      ",
        "    HHHHHH    ",
        "  HhHHHHHHhH  ",
    ], {"H": ("stone", 5), "h": ("stone", 3), "k": ("ink", 1), "N": ("skin", 1)}, 21, 14)
    houses = [(11, 31), (30, 28), (19, 41), (35, 43), (24, 51)]
    lights = []
    for i, (hx, hy) in enumerate(houses):
        hy = int(round(hy - b * (0.3 + 0.2 * (hy > 40))))
        s.ellipse(hx + 3, hy + 1.5, 4.5, 2.6, "cap")
        s.rect(hx + 1, hy + 3, 5, 4, "beige")
        lit = DARK_WINDOW[f] != i
        s.fix(hx + 2, hy + 4, "lamp" if lit else "ink", 3 if lit else 1)
        s.fix(hx + 2, hy + 5, "lamp" if lit else "ink", 2 if lit else 1)
        s.fix(hx + 4, hy + 5, "ink", 0)
        s.fix(hx + 4, hy + 6, "ink", 0)
        s.fix(hx + 1, hy + 1, "beige", 4)
        s.fix(hx + 5, hy, "beige", 4)
        if lit:
            lights.append(Light(hx + 2, hy + 4, 5, 0.22))
    s.line(33, 22, 33, 27, "ink", level=1)                                    # the mayor's banner
    s.stamp(["rrr", "rRr", "rr "], {"r": ("red", 2), "R": ("gold", 4)}, 34, 22 + (f % 4 == 2))
    r = SNORE[f]
    wisp(s, 41 + r * 0.6, 17 - r * 0.6, r, r, m="rain", only=(None,))          # snore bubble
    s.fix(int(40 + r * 0.3), int(16 - r), "stone", 5)
    return s, lights


# ============================================================================ H5 Gerald
SHIFT = [0, 0, 1, 1, 1, 0]                     # awkward weight shift (upper body)
RAIN = [0, 1, 2, 0, 1, 2]


def H5(f: int = 0):
    """Polite middle-aged wizard, beige knitted cardigan over a plain robe, small wand, apologetic
    smile, a tiny grey raincloud raining only on his own shoe. Idle (6): the cloud drips on the
    shoe, he shifts his weight awkwardly."""
    s = Sprite(64, 64)
    o = SHIFT[f]
    # shoes stay planted; the right one under the cloud is wet
    s.ellipse(22, 60, 5, 2.2, "toad")
    s.ellipse(47, 60.5, 5.5, 2.2, "toad")
    body = Sprite(64, 64)
    body.poly([(21, 23), (39, 23), (44, 59), (15, 59)], "slate")
    body.poly([(19, 23), (28, 23), (27, 56), (16, 56)], "beige")
    body.poly([(33, 23), (41, 23), (44, 56), (35, 56)], "beige")
    for x in range(18, 44, 2):
        body.crease([(x, 25), (x + (1 if x > 30 else 0), 55)], 0.35, 0.7)
    body.crease([(16, 53), (44, 53)], 0.5, 1.0)
    for y in (30, 37, 44):
        body.fix(27, y, "wood", 2)
    body.poly([(19, 24), (14, 38), (17, 46), (21, 34)], "beige")
    body.ellipse(16.5, 46.5, 2.2, 2, "skin")
    body.poly([(38, 25), (45, 30), (49, 38), (45, 40), (39, 32)], "beige")
    body.ellipse(48.5, 39, 2.3, 2.1, "skin")
    body.line(49, 37, 56, 30, "wood")
    body.fix(57, 29, "fire", 4)
    body.ellipse(30, 15, 6.2, 7, "skin")
    body.rect(28, 21, 5, 3, "skin")
    body.stamp([
        "h          h",
        "h  b    b  h",
        "h   k  k   h",
        "        n   ",
        "    MMMMM   ",
        "     ---    ",
    ], {"h": ("toad", 2), "b": ("toad", 1), "k": ("ink", 0), "n": ("skin", 1), "M": ("toad", 2), "-": ("skin", 1)}, 24, 10)
    body.fix(29, 20, "ink", 1)
    body.fix(33, 19, "ink", 1)
    body.poly([(24, 9), (28, 3), (30, 0), (33, 0), (37, 2), (39, 4), (36, 4), (35, 5), (36, 9)], "slate")
    body.rect(21, 8, 19, 3, "slate")
    body.crease([(22, 9), (39, 9)], 0.6, 1.0)
    body.crease([(25, 7), (35, 7)], 0.5, 0.9)                                    # hat band
    s.blit(body, o, 0)
    for x, y in ((46, 60), (47, 60), (51, 60)):
        s.fix(x, y, "water", 3)
    # the cloud stays put; it casts a small shadow on the shoe; rain falls on a 3-frame cycle
    for x, y, rx, ry in ((42.5, 46, 3.2, 2.4), (47, 43.5, 4, 3.6), (52, 44.5, 3.6, 3), (55.5, 46.5, 2.6, 2)):
        s.ellipse(x, y, rx, ry, "raincloud")
    s.rect(40, 46, 18, 2, "raincloud")
    for x in range(41, 57):                                                      # darker underside
        s.fix(x, 47, "stone", 1, only=("raincloud",))
    for x in (44, 45, 48, 49, 50):                                               # cloud shadow on the shoe
        s.fix(x, 59, "toad", 0)
    k = RAIN[f]
    for x, y0 in ((43, 50), (47, 51), (51, 50), (55, 51), (45, 54), (53, 54)):
        y = y0 + k
        if y < 58:
            s.line(x, y, x - 1, y + 1, "rain")
    sp = ((42, 58), (52, 58)) if k == 2 else ((43, 57), (51, 57)) if k == 0 else ()
    for x, y in sp:
        s.fix(x, y, "rain", 3)
    return s, []


PREMIUMS = {"H2": ("H2_ignatia", H2, 8), "H3": ("H3_grimsby", H3, 8), "H4": ("H4_mossbeard", H4, 8), "H5": ("H5_gerald", H5, 6)}


def x2(im, k=2):
    return im.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--review", default="")
    a = ap.parse_args()
    d = A.DIRECTIONS["A00b"]
    mats = A.materials(d)
    pal = {tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in (ART / "_anchor" / "palette.hex").read_text().split()}
    bgc = (*mats["ink"].colors[1], 255)
    (ART / "symbols").mkdir(exist_ok=True)
    (ART / "animations").mkdir(exist_ok=True)
    for sid, (name, fn, n) in PREMIUMS.items():
        frames = [fn(i) for i in range(n)]
        rendered = [s.render(mats, d["style"], L) for s, L in frames]
        img, glow = rendered[0]
        img.save(ART / "symbols" / f"{name}_1x.png")
        x2(img).save(ART / "symbols" / f"{name}.png")
        has_glow = any(c[3] for c in glow.get_flattened_data())
        if has_glow:
            glow.save(ART / "symbols" / f"{name}_glow_1x.png")
        strip = Image.new("RGBA", (64 * n, 64), (0, 0, 0, 0))
        gstrip = strip.copy()
        for i, (im, g) in enumerate(rendered):
            strip.alpha_composite(im, (i * 64, 0))
            gstrip.alpha_composite(g, (i * 64, 0))
        strip.save(ART / "animations" / f"{sid}_idle_sheet_1x.png")
        x2(strip).save(ART / "animations" / f"{sid}_idle_sheet.png")
        if has_glow:
            gstrip.save(ART / "animations" / f"{sid}_idle_glow_sheet_1x.png")
        gif = []
        for im, _ in rendered:
            c = Image.new("RGBA", (64, 64), bgc)
            c.alpha_composite(im)
            gif.append(x2(c, 4).convert("RGB"))
        gif[0].save(ART / "animations" / f"{sid}_idle_preview.gif", save_all=True, append_images=gif[1:], duration=83, loop=0)
        data = list(strip.get_flattened_data())
        off = {c[:3] for c in data if c[3] and c[:3] not in pal}
        print(sid, img.size, f"frames {n}", "off-palette:", len(off), "binary alpha:", {c[3] for c in data} <= {0, 255},
              "colors:", len({c[:3] for c in img.get_flattened_data() if c[3]}), "glow px:", sum(1 for c in glow.get_flattened_data() if c[3]))
        if a.review:
            c = Image.new("RGBA", (72, 72), bgc)
            c.alpha_composite(img, (4, 4))
            x2(c, 8).save(Path(a.review) / f"{sid}_8x.png")
            b = Image.new("RGBA", strip.size, bgc)
            b.alpha_composite(strip)
            x2(b, 3).save(Path(a.review) / f"{sid}_idle_3x.png")
    # lineup of all five premiums at 1x and 2x
    row = Image.new("RGBA", (5 * 64 + 6 * 4, 72), bgc)
    for i, n in enumerate(("H1_croaksworth", "H2_ignatia", "H3_grimsby", "H4_mossbeard", "H5_gerald")):
        row.alpha_composite(Image.open(ART / "symbols" / f"{n}_1x.png"), (4 + i * 68, 4))
    row.save(ART / "symbols" / "_premiums_lineup_1x.png")
    x2(row).save(ART / "symbols" / "_premiums_lineup.png")


if __name__ == "__main__":
    main()
