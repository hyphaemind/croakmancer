"""Toadally Miscast, brief v2, checkpoint 1: style anchors A00a/A00b/A00c, parameter test, palette.

    ../.venv-art/Scripts/python art/_src/anchors_v2.py        (from the toadally-miscast repo root)

Painted in code with pixellight (skill pixel-art-8bit): materials and shapes per character, hand-placed
faces and props, lit by a key light from the top left, a colored rim light and point lights (fire,
eye glow, windows, candles). Three directions share the same drawings and differ in ramps, outlines,
lighting and texture (Style + material adjustments below).
"""

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT.parent / "slot-studio" / "skills" / "pixel-art-8bit" / "scripts"))
from pixellight import Light, Materials, Sprite, Style, adjust, palette_ramps_image, ramp  # noqa: E402
from PIL import Image  # noqa: E402

RAMPS = {  # name: (hue, sat, n, lo, hi, extra)
    "ink": (258, 0.32, 5, 0.04, 0.36, {}),
    "stone": (228, 0.13, 6, 0.10, 0.90, {"shift": 18}),
    "wood": (24, 0.52, 5, 0.11, 0.62, {}),
    "toad": (24, 0.50, 5, 0.12, 0.58, {"shift": 12}),
    "gold": (44, 0.86, 5, 0.20, 0.88, {"shift": 16}),
    "red": (352, 0.66, 5, 0.13, 0.66, {}),
    "velvet": (284, 0.45, 5, 0.12, 0.60, {}),
    "skin": (20, 0.56, 5, 0.22, 0.86, {"shift": 14}),
    "moss": (92, 0.44, 5, 0.12, 0.62, {}),
    "beige": (38, 0.40, 5, 0.30, 0.87, {"shift": 14}),
    "water": (206, 0.62, 4, 0.22, 0.84, {}),
    "fire": (26, 0.96, 5, 0.36, 0.93, {"shift": 34}),
    "glow": (112, 0.86, 4, 0.28, 0.86, {}),
}

DIRECTIONS = {
    # Rich 16-bit: brighter, saturated, firm dark outlines, simple light, no rim, no haze
    "A00a": dict(sat=1.18, val=1.08, contrast=0.95, style=Style(ambient=0.42, diffuse=0.7, rim=None, outline="firm", dither=0.0, vertical=0.04),
                 bg_bias=0.10, shafts=False, haze=False, texture=0.0, lights=0.8),
    # Cinematic HD pixel: strong colored light, glow, rim, depth (recommended in the brief)
    "A00b": dict(sat=1.0, val=1.0, contrast=1.05, style=Style(ambient=0.26, diffuse=0.92, rim="water", rim_level=2, outline="selective", dither=0.0),
                 bg_bias=0.0, shafts=True, haze=True, texture=0.0, lights=1.0),
    # Dark storybook: desaturated world, high contrast, textured, saturated magic accents
    "A00c": dict(sat=0.6, val=0.92, contrast=1.25, style=Style(ambient=0.22, diffuse=0.95, rim="water", rim_level=1, outline="selective", dither=0.0, texture=0.0, vertical=0.16),
                 bg_bias=-0.06, shafts=True, haze=False, texture=0.10, lights=1.15, keep_sat=("fire", "glow", "gold")),
}


def materials(d: dict) -> Materials:
    m = Materials()
    for name, (h, s, n, lo, hi, ex) in RAMPS.items():
        r = ramp(h, s, n, lo, hi, **ex)
        sat = 1.0 if name in d.get("keep_sat", ()) else d["sat"]
        m.add(name, adjust(r, sat=sat, val=d["val"], contrast=d["contrast"]))
    C = m
    # derived materials share ramps (no new colors), with their own lighting bias / flags
    m.add("hair", C["stone"].colors, bias=0.22, round=3)
    m.add("grey", C["stone"].colors, bias=-0.08, round=2)
    m.add("beard", C["stone"].colors, bias=0.08, round=2)
    m.add("pale", C["stone"].colors, bias=0.12)
    m.add("hood", C["ink"].colors, bias=0.16, round=6)
    m.add("cloud", C["stone"].colors, bias=0.34, round=3)
    m.add("raincloud", C["stone"].colors, bias=0.06, round=3)
    m.add("wetred", C["red"].colors, bias=-0.10, round=4)
    m.add("embersteam", C["beige"].colors, bias=0.02, soft=True)
    m.add("bone", C["stone"].colors, bias=-0.02, round=1)
    m.add("steam", C["stone"].colors, bias=0.16, soft=True)
    m.add("rain", C["water"].colors, bias=0.3, soft=True)
    m.add("belly", C["beige"].colors, bias=0.05)
    m.add("lamp", C["fire"].colors, emissive=True)
    m.add("cap", C["red"].colors, bias=0.08, round=2)
    m.add("slate", C["stone"].colors, bias=-0.05)
    for k in ("fire", "glow"):
        m[k].emissive = True
    m.add("shadow", C["ink"].colors, bias=-0.45)  # inside the hood
    return m


# ============================================================================ characters (64x64)
def H1() -> tuple[Sprite, list[Light]]:
    """Archmage Croaksworth: fat brown toad, glistening warts, blank stare, heavy crown slipping over
    one eye, red velvet sash with a medal, tasseled velvet cushion. He never moves."""
    s = Sprite(64, 64)
    s.ellipse(32, 52.5, 29, 8, "velvet")
    s.crease([(5, 53), (59, 53)], 0.9, 1.4)
    for x0, x1 in ((14, 15), (32, 32), (50, 49)):
        s.crease([(x0, 46), (x1, 60)], 0.5, 1.1)
    for tx in (3, 60):  # gold tassels
        s.stamp(["G", "G", "GG", "gGg", "ggg", "g g"], {"G": "gold", "g": ("gold", 2)}, tx - 1, 53)
    s.ellipse(32, 41, 22, 12.5, "toad")
    s.ellipse(32, 29, 18, 10.5, "toad")
    s.ellipse(20.5, 20, 6.5, 5.5, "toad")
    s.ellipse(43.5, 20, 6.5, 5.5, "toad")
    s.crease([(14, 33), (32, 34), (50, 33)], 0.6, 1.2)  # jaw line
    s.ellipse(32, 45, 12, 6.5, "belly")
    rnd = random.Random(3)
    for _ in range(12):  # warts
        x, y = rnd.uniform(12, 52), rnd.uniform(24, 50)
        if s.mat[int(y)][int(x)] == "toad":
            s.bump(x, y, 2.2, 0.9)
    # front legs and toes resting on the cushion
    for fx, flip in ((15, False), (49, True)):
        s.ellipse(fx, 50, 5, 3.6, "toad")
        s.stamp(["t t t", "TTTTT"], {"t": ("toad", 2), "T": ("toad", 1)}, fx - 2, 52, flip=flip)
    # left eye: gold iris, horizontal pupil, heavy lid = blank stare
    s.ellipse(20.5, 20.5, 4, 3.2, "gold")
    s.stamp([
        "  LLLLL  ",
        " LTTTTTL ",
        " gg   gg ",
        "gGkkkkkGg",
        " gGgggGg ",
        "  ggggg  ",
    ], {"L": ("toad", 1), "T": ("toad", 3), "g": ("gold", 2), "G": ("gold", 3), "k": ("ink", 0)}, 16, 16)
    s.fix(18, 19, "stone", 5)  # wet catchlight
    # mouth: long, flat, no expression
    s.polyline([(11, 31), (13, 33), (50, 33), (52, 31)], "toad", level=0)
    s.polyline([(14, 34), (49, 34)], "toad", level=1)
    # red velvet sash, shoulder to hip, with a medal
    s.poly([(10, 28), (18, 27), (53, 47), (48, 53)], "red", only=("toad", "belly"))
    s.crease([(14, 28), (50, 50)], 0.4, 1.0)
    s.ellipse(38, 43, 2.6, 2.6, "gold")
    s.stamp([" r ", "rRr"], {"r": ("red", 2), "R": ("red", 3)}, 37, 39)
    s.fix(37, 42, "gold", 4)
    # wet sheen
    for x, y in ((22, 25), (23, 25), (24, 24), (15, 36), (16, 35), (27, 23), (45, 15), (17, 15)):
        s.fix(x, y, "beige", 4, only=("toad",))
    # heavy crown, tilted, slipping over the right eye
    c = Sprite(26, 18)
    c.rect(1, 10, 24, 6, "gold")
    for px0 in (1, 9, 17):
        c.poly([(px0, 11), (px0 + 4, 1), (px0 + 8, 11)], "gold")
    for bx in (5, 13, 21):
        c.ellipse(bx, 1.5, 1.5, 1.5, "gold")
        c.fix(bx - 1, 1, "gold", 4)
    c.crease([(1, 10), (25, 10)], 0.8, 1.0)
    c.crease([(1, 15), (25, 15)], 0.6, 1.0)
    for jx, jm in ((5, "red"), (13, "glow"), (21, "red")):
        c.stamp(["jJ", "jj"], {"j": (jm, 1 if jm == "red" else 1), "J": (jm, 3)}, jx - 1, 12)
    s.blit_rot(c, 44, 17, 22, 13, 16)
    s.fix(47, 22, "ink", 0)  # the covered eye, barely visible under the rim
    s.fix(48, 22, "gold", 1)
    return s, []


def H2() -> tuple[Sprite, list[Light]]:
    """Ignatia Soot: tall elderly pyromancer, soaking wet crimson robe clinging and dripping, grey bun
    coming loose, proud grin, a wooden bucket of burning water lighting her from below."""
    s = Sprite(64, 64)
    s.poly([(17, 20), (32, 19), (41, 62), (8, 62)], "red")                 # robe
    s.poly([(17, 21), (11, 35), (13, 45), (19, 33)], "red")                # left sleeve
    s.poly([(29, 21), (35, 23), (44, 33), (40, 37), (31, 29)], "red")      # right arm to the bucket
    for a, b in (((16, 30), (13, 61)), ((21, 26), (19, 61)), ((27, 28), (29, 61)), ((33, 36), (36, 61)), ((14, 36), (12, 44))):
        s.crease([a, b], 1.1, 1.3)
    for x in range(9, 41, 3):  # ragged wet hem
        s.set(x, 62, None)
    for x, y in ((10, 63), (17, 63), (24, 63), (31, 63), (38, 63)):
        s.fix(x, y, "water", 2)
    s.ellipse(13.5, 45, 2.2, 2, "skin")                                    # left hand
    # head (3/4 view, facing right), long neck
    s.ellipse(25, 12.5, 5.2, 6.6, "skin")
    s.rect(23, 18, 4, 3, "skin")
    s.ellipse(24, 7.5, 6, 3.2, "grey")
    s.rect(19, 7, 2, 6, "grey")
    s.ellipse(20, 5, 2.8, 2.4, "grey")                                     # bun at the back, coming loose
    s.crease([(18, 5), (22, 5)], 0.6, 0.9)
    for pts in (((19, 9), (17, 14), (18, 17)), ((26, 3), (29, 1)), ((27, 7), (30, 10))):
        s.polyline(list(pts), "grey")
    # face: stern brow, sharp nose, proud grin, wrinkles
    s.stamp([
        "  bbbb ",
        "   k  k",
        "      n",
        " w    n",
        "  mMMMm",
        "   mmm ",
    ], {"b": ("stone", 2), "k": ("ink", 0), "n": ("skin", 1), "w": ("skin", 1), "m": ("red", 0), "M": ("stone", 5)}, 23, 9)
    s.fix(30, 13, "skin", 3)
    # hand on the bucket handle
    s.ellipse(42, 33, 2, 2, "skin")
    # wooden bucket with iron hoops
    s.poly([(40, 37), (58, 37), (56, 53), (42, 53)], "wood")
    for x in (45, 49, 53):
        s.crease([(x, 38), (x, 52)], 0.7, 1.0)
    for y in (40, 50):
        s.line(40, y, 58, y, "stone", only=("wood",))
    s.polyline([(41, 36), (45, 31), (51, 30), (56, 34)], "stone")          # handle
    s.ellipse(49, 37, 8.5, 1.6, "water")
    s.line(43, 37, 52, 37, "water", level=3)
    # the water is on fire
    s.poly([(41, 36), (43, 25), (46, 30), (48, 16), (51, 27), (53, 21), (57, 36)], "fire", level=2)
    s.poly([(43, 36), (46, 27), (48, 31), (50, 22), (52, 30), (55, 36)], "fire", level=3)
    s.poly([(46, 36), (48, 30), (50, 34), (52, 36)], "fire", level=4)
    s.fix(48, 17, "fire", 3)
    # steam curling off, glowing orange
    for x, y, rx, ry in ((50, 12, 4.5, 3.2), (45, 7, 4, 2.8), (52, 3, 3.5, 2.4), (58, 9, 3, 2.2), (39, 10, 2.6, 2)):
        for yy in range(int(y - ry), int(y + ry) + 1):          # translucent wisps: solid core,
            for xx in range(int(x - rx), int(x + rx) + 1):      # checkered rim
                e = ((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2
                if e <= 0.45 or (e <= 1 and (xx + yy) % 2 == 0):
                    s.set(xx, yy, "steam", only=(None, "fire"))
    return s, [Light(49, 31, 34, 0.42, tint="fire", tint_at=0.62), Light(49, 30, 18, 0.25)]


def H3() -> tuple[Sprite, list[Light]]:
    """Grimsby: gaunt old necromancer, long white beard, tattered black hood, glowing green eyes, one
    bony hand raised, beside a high-backed wooden chair that also has glowing green eyes."""
    s = Sprite(64, 64)
    # the chair, carved high back
    s.rect(40, 6, 3, 56, "wood")
    s.rect(58, 6, 3, 56, "wood")
    s.poly([(40, 9), (44, 4), (50, 2), (56, 4), (61, 9), (61, 33), (40, 33)], "wood")
    s.crease([(43, 10), (58, 10), (58, 30), (43, 30), (43, 10)], 0.6, 1.0)  # carved panel
    s.rect(36, 38, 26, 4, "wood")
    s.rect(37, 42, 3, 20, "wood")
    s.rect(57, 42, 3, 20, "wood")
    s.rect(41, 34, 3, 4, "wood")
    s.line(39, 54, 58, 54, "wood")
    s.crease([(36, 41), (62, 41)], 0.5, 1.0)
    # the chair's face: angry carved brows, glowing eyes, grim mouth
    s.stamp([
        "bb      bb",
        " bb    bb ",
        " gGg  gGg ",
        "  g    g  ",
    ], {"b": ("wood", 0), "g": ("glow", 2), "G": ("glow", 3)}, 46, 12)
    s.crease([(47, 22), (54, 22)], 0.9, 1.0)
    s.crease([(47, 22), (46, 24)], 0.6, 1.0)
    # Grimsby: tall tattered hood and robe
    s.poly([(18, 1), (24, 7), (28, 19), (33, 62), (4, 62), (9, 19), (12, 7)], "hood")
    for x in range(5, 33, 4):  # tattered hem
        s.poly([(x, 62), (x + 2, 57), (x + 4, 62)], None)
    for a, b in (((12, 24), (9, 60)), ((20, 30), (21, 60)), ((26, 28), (29, 60))):
        s.crease([a, b], 0.9, 1.3)
    # sleeve raised, bony hand up
    s.poly([(10, 24), (4, 14), (8, 11), (14, 21)], "hood")
    s.stamp([
        "  p p  ",
        " pp pp ",
        " ppppp ",
        "pppppp ",
        " pPPP  ",
        "  PP   ",
    ], {"p": "pale", "P": ("pale", 1)}, 1, 6)
    s.stamp([" g ", "gGg", " g "], {"g": ("glow", 2), "G": ("glow", 3)}, 3, 1)  # a spell wisp
    # face in the shadow of the hood, long white beard
    s.ellipse(18.5, 13, 5, 5.8, "shadow")
    s.ellipse(18.5, 14, 3, 4.6, "pale")
    s.poly([(15, 17), (22, 17), (24, 28), (21, 41), (18, 44), (16, 34)], "hair")
    for a, b in (((17, 19), (17, 38)), ((20, 19), (20, 40))):
        s.crease([a, b], 0.5, 0.9)
    s.stamp(["G  G", "g  g", " nn "], {"G": ("glow", 3), "g": ("glow", 2), "n": ("pale", 0)}, 16, 12)
    lights = [Light(18, 12.5, 13, 0.32, tint="glow", tint_at=0.5), Light(4, 2, 9, 0.25, tint="glow", tint_at=0.6), Light(50.5, 14, 11, 0.3, tint="glow", tint_at=0.5)]
    return s, lights


def H4() -> tuple[Sprite, list[Light]]:
    """Old Mossbeard: ancient sleeping druid, an enormous grey beard holding a mushroom town with lit
    windows and a little mayor's banner, mossy robe, gnarled staff with a bird's nest."""
    s = Sprite(64, 64)
    # gnarled staff with a nest and a bird peeking out
    s.poly([(55, 8), (58, 8), (57, 62), (54, 62)], "wood")
    for y in (18, 31, 44):
        s.bump(56, y, 2.4, 1.6)
        s.set(53, y, "wood")
        s.set(59, y + 1, "wood")
    s.ellipse(56.5, 7, 6, 3, "toad")
    s.crease([(51, 7), (62, 7)], 0.5, 0.8)
    s.ellipse(57, 3, 2.2, 2, "water")
    s.stamp(["k", ""], {"k": ("ink", 0)}, 57, 2)
    s.fix(60, 3, "gold", 3)
    # mossy robe
    s.poly([(9, 22), (47, 22), (53, 62), (3, 62)], "moss")
    s.poly([(46, 26), (54, 34), (52, 38), (44, 32)], "moss")                # sleeve to the staff
    s.ellipse(53, 36, 2.4, 2.2, "skin")
    for a, b in (((8, 30), (5, 60)), ((47, 34), (50, 60))):
        s.crease([a, b], 0.8, 1.3)
    # floppy moss hat with a mushroom
    s.poly([(25, 0), (31, 0), (41, 5), (46, 12), (10, 12)], "moss")
    s.rect(8, 11, 41, 3, "moss")
    s.crease([(9, 12), (48, 12)], 0.6, 1.0)
    s.stamp([" ccc ", "cCcCc", "  s  "], {"c": "cap", "C": ("beige", 4), "s": ("beige", 3)}, 36, 2)
    # face
    s.ellipse(28, 17.5, 9.5, 4.5, "skin")
    # the beard: huge, flowing, the town lives here
    s.poly([(15, 20), (41, 20), (48, 31), (47, 49), (43, 62), (38, 57), (33, 62), (28, 57), (23, 62), (18, 57), (13, 62), (9, 49), (8, 31)], "beard")
    for x0, x1 in ((12, 11), (17, 15), (22, 21), (28, 28), (34, 35), (39, 41), (44, 46)):
        s.crease([(x0, 23), ((x0 + x1) / 2 + 1, 40), (x1, 58)], 1.0, 1.1)
    # bushy brows, closed eyes, big nose, moustache
    s.stamp([
        "HHHHH    HHHHH",
        " kkk      kkk ",
        "      NN      ",
        "    HHHHHH    ",
        "  HhHHHHHHhH  ",
    ], {"H": ("stone", 5), "h": ("stone", 3), "k": ("ink", 1), "N": ("skin", 1)}, 21, 14)
    # mushroom houses with warm lit windows, and the mayor's banner
    houses = [(11, 31), (30, 28), (19, 41), (35, 43), (24, 52)]
    lights = []
    for hx, hy in houses:
        s.ellipse(hx + 3, hy + 1.5, 4.5, 2.6, "cap")
        s.rect(hx + 1, hy + 3, 5, 4, "beige")
        s.fix(hx + 2, hy + 4, "lamp", 3)
        s.fix(hx + 4, hy + 5, "ink", 0)
        s.fix(hx + 4, hy + 6, "ink", 0)
        s.fix(hx + 1, hy + 1, "beige", 4)  # cap spot
        s.fix(hx + 5, hy + 0, "beige", 4)
        lights.append(Light(hx + 2, hy + 4, 5, 0.22))
    s.line(33, 22, 33, 28, "ink", level=1)                                   # mayor's banner
    s.stamp(["rrr", "rRr", "rr "], {"r": ("red", 2), "R": ("gold", 4)}, 34, 22)
    # snore bubble
    s.ellipse(40.5, 16.5, 2, 2, "rain", only=(None,))
    s.fix(40, 15, "stone", 5)
    return s, lights


def H5() -> tuple[Sprite, list[Light]]:
    """Gerald, Wizard of Mild Inconvenience: polite middle-aged wizard, beige knitted cardigan over a
    plain robe, small wand, apologetic smile, a tiny raincloud raining only on his own shoe."""
    s = Sprite(64, 64)
    s.poly([(21, 23), (39, 23), (44, 59), (15, 59)], "slate")               # plain robe
    s.poly([(19, 23), (28, 23), (27, 56), (16, 56)], "beige")               # cardigan panels
    s.poly([(33, 23), (41, 23), (44, 56), (35, 56)], "beige")
    for x in range(18, 44, 2):                                               # knit ribbing
        s.crease([(x, 25), (x + (1 if x > 30 else 0), 55)], 0.35, 0.7)
    s.crease([(16, 53), (44, 53)], 0.5, 1.0)
    for y in (30, 37, 44):
        s.fix(27, y, "wood", 2)
    s.poly([(19, 24), (14, 38), (17, 46), (21, 34)], "beige")               # left arm hanging
    s.ellipse(16.5, 46.5, 2.2, 2, "skin")
    s.poly([(38, 25), (45, 30), (49, 38), (45, 40), (39, 32)], "beige")     # right arm, wand forward
    s.ellipse(48.5, 39, 2.3, 2.1, "skin")
    s.line(49, 37, 57, 29, "wood")
    s.fix(58, 28, "fire", 4)
    s.fix(59, 27, "fire", 3)
    # shoes: the left one dry, the right one stepping out under the cloud
    s.ellipse(22, 60, 5, 2.2, "toad")
    s.ellipse(47, 60.5, 5.5, 2.2, "toad")
    for x, y in ((45, 59), (46, 59), (49, 59)):
        s.fix(x, y, "water", 3)                                              # the wet shoe shines
    # head: receding brown hair, neat moustache, apologetic smile, raised inner brows
    s.ellipse(30, 15, 6.2, 7, "skin")
    s.rect(28, 21, 5, 3, "skin")
    s.stamp([
        "h          h",
        "h  b    b  h",
        "h   k  k   h",
        "        n   ",
        "    MMMMM   ",
        "     ---    ",
    ], {"h": ("toad", 2), "b": ("toad", 1), "k": ("ink", 0), "n": ("skin", 1), "M": ("toad", 2), "-": ("skin", 1)}, 24, 10)
    s.fix(29, 20, "ink", 1)
    s.fix(33, 19, "ink", 1)
    # modest pointed hat with a tired bent tip
    s.poly([(28, 2), (31, 0), (34, 1), (37, 9), (23, 9)], "slate")
    s.rect(20, 8, 21, 3, "slate")
    s.crease([(21, 9), (40, 9)], 0.6, 1.0)
    # the tiny personal raincloud and its rain
    for x, y, rx, ry in ((42, 45, 3.6, 2.4), (47, 43, 4.4, 3.4), (52, 44, 4, 2.8), (56, 46, 2.8, 1.8)):
        s.ellipse(x, y, rx, ry, "cloud")
    s.rect(40, 46, 18, 2, "cloud")
    for x, y0 in ((43, 50), (47, 52), (51, 50), (55, 52), (45, 55), (53, 55)):
        s.line(x, y0, x - 1, y0 + 1, "rain")
    for x, y in ((42, 58), (52, 58), (43, 57), (51, 57)):
        s.fix(x, y, "rain", 3)                                               # splashes
    return s, []


CHARACTERS = {"H1": H1, "H2": H2, "H3": H3, "H4": H4, "H5": H5}


# ============================================================================ scene (480x270)
def scene(d: dict, mats: Materials):
    W, H = 480, 270
    s = Sprite(W, H)
    rnd = random.Random(11)
    b0 = d["bg_bias"]
    cell = {}

    def grain(x, y):
        k = (x // 3, y // 2)
        if k not in cell:
            cell[k] = rnd.random() - 0.5
        return cell[k]

    tex = d["texture"]
    # back wall: stone blocks, darker toward the vault
    for y in range(0, 196):
        row = y // 12
        for x in range(W):
            off = 12 if row % 2 else 0
            mortar = y % 12 == 0 or (x + off) % 24 == 0
            blk = ((x + off) // 24, row)
            v = 0.27 + ((hash((blk[0] * 31 + blk[1]) * 2654435761 % 97)) % 7 - 3) * 0.012 - (0.2 * (1 - y / 196) if y < 196 else 0)
            v -= 0.09 if mortar else 0
            if tex:
                v += grain(x, y) * tex
            s.set(x, y, "stone", base=v + b0)
    # two tall arched windows with the night sky
    for wx, moon in ((118, True), (322, False)):
        for y in range(18, 132):
            for x in range(wx, wx + 40):
                cy = 38
                if y < cy and (x - (wx + 19.5)) ** 2 + (y - cy) ** 2 > 20 ** 2:
                    continue
                v = 0.18 + 0.25 * (y - 18) / 114
                s.set(x, y, "water" if (x + y) % 7 else "water", base=v * 0.55 + b0)
        for y in range(18, 132):  # mullions
            s.set(wx + 19, y, "stone", base=0.22 + b0)
            s.set(wx + 20, y, "stone", base=0.30 + b0)
        for x in range(wx, wx + 40):
            s.set(x, 76, "stone", base=0.3 + b0)
        if moon:
            s.ellipse(wx + 30, 40, 6, 6, "beige", base=0.95)
            s.ellipse(wx + 32, 39, 2, 2, "beige", base=0.7)
        for _ in range(9):
            sx, sy = wx + rnd.randrange(2, 38), rnd.randrange(30, 120)
            if s.mat[sy][sx] == "water":
                s.set(sx, sy, "beige", base=0.92)
        for y in range(16, 134):  # stone frame
            for x in (wx - 2, wx - 1, wx + 40, wx + 41):
                s.set(x, y, "stone", base=0.42 + b0 if x < wx else 0.25 + b0)
    # bookshelves at both sides
    for bx in (8, 398):
        s.rect(bx, 70, 74, 126, "wood", base=0.24 + b0)
        for sy in range(78, 192, 22):
            s.rect(bx + 3, sy + 18, 68, 3, "wood", base=0.42 + b0)
            x = bx + 4
            while x < bx + 70:
                w = rnd.choice((3, 3, 4, 5))
                hh = rnd.randrange(12, 18)
                m = rnd.choice(("red", "moss", "velvet", "water", "beige", "toad"))
                for yy in range(sy + 18 - hh, sy + 18):
                    for xx in range(x, min(x + w, bx + 70)):
                        s.set(xx, yy, m, base=0.36 + (0.12 if xx == x else 0) + b0)
                x += w + (1 if rnd.random() < 0.3 else 0)
    # banners
    for bx, m in ((200, "red"), (264, "velvet")):
        for y in range(12, 96):
            for x in range(bx, bx + 18):
                v = 0.42 + 0.12 * (1 - abs(x - bx - 8) / 9) - 0.15 * ((x - bx) % 6 == 0)
                s.set(x, y, m, base=v + b0)
        for i in range(9):
            s.set(bx + 9 - i, 96 + i, m, base=0.4 + b0)
            s.set(bx + 9 + i, 96 + i, m, base=0.4 + b0)
            for x in range(bx + i, bx + 18 - i):
                s.set(x, 96 + i // 2, m, base=0.4 + b0)
        s.rect(bx - 3, 10, 24, 3, "gold", base=0.7)
        s.ellipse(bx + 8.5, 44, 4, 4, "gold", base=0.66)
        s.ellipse(bx + 8.5, 44, 2, 2, "gold", base=0.45)
    # floor: stone rows widening toward the viewer
    y, h = 196, 6
    while y < H:
        for yy in range(y, min(H, y + h)):
            for x in range(W):
                off = (y // 3 * 7) % 31
                joint = yy == y or (x + off) % (h * 5) == 0
                v = 0.40 - 0.10 * (yy - 196) / 74 - (0.10 if joint else 0)
                if tex:
                    v += grain(x, yy) * tex
                s.set(x, yy, "stone", base=v + b0)
        y += h
        h += 2
    for x in range(W):
        s.set(x, 196, "stone", base=0.58 + b0)
    # the Archmage's dais
    for yy in range(200, 214):
        for x in range(186, 294):
            s.set(x, yy, "stone", base=(0.62 if yy == 200 else 0.44 - (yy - 200) * 0.01) + b0)
    lights: list[Light] = [Light(240, 236, 150, 0.12)]
    k = d["lights"]
    # floating candles with warm light pools on the wall
    candles = [(96, 64), (172, 52), (304, 50), (382, 66), (60, 112), (424, 110), (236, 34)]
    for cx, cy in candles:
        s.rect(cx - 1, cy, 3, 9, "beige", base=0.72)
        s.set(cx + 1, cy + 1, "beige", base=0.5)
        s.set(cx - 1, cy + 8, "beige", base=0.5)
        s.stamp([" f ", "fFf", "FLF", " F "], {"f": ("fire", 2), "F": ("fire", 3), "L": ("fire", 4)}, cx - 1, cy - 4)
        lights.append(Light(cx, cy - 2, 30, 0.2 * k, tint="toad", tint_at=0.42))
    # moonlight shafts falling across the hall
    shafts = []
    if d["shafts"]:
        for wx in (118, 322):
            shafts.append([(wx, 60), (wx + 40, 60), (wx + 120, 262), (wx + 60, 262)])
    # where the five stand
    spots = [(28, 176, "H5"), (112, 176, "H3"), (208, 140, "H1"), (304, 176, "H2"), (388, 176, "H4")]
    return s, lights, shafts, spots


def apply_shafts(s: Sprite, shafts, amount=0.12):
    for poly in shafts:
        tmp = Sprite(s.w, s.h)
        tmp.poly(poly, "x")
        for y in range(s.h):
            for x in range(s.w):
                if tmp.mat[y][x] and s.base[y][x] is not None and s.mat[y][x] not in ("fire",):
                    edge = any(not tmp.inside(x + dx, y) or not tmp.mat[y][x + dx] for dx in (-3, 3))
                    if not edge or (x + y) % 2:
                        s.base[y][x] += amount


def render_direction(name: str, d: dict, out: Path, scale_lights: float = 1.0, style=None, tag=""):
    mats = materials(d)
    st = style or d["style"]
    bg, lights, shafts, spots = scene(d, mats)
    if shafts:
        apply_shafts(bg, shafts)
    bg_style = Style(ambient=0, diffuse=0, rim=None, outline="none", inner=False, dither=st.dither or 0.06, texture=0, vertical=0)
    for L in lights:
        L.strength *= scale_lights
    img, _ = bg.render(mats, bg_style, lights)
    sheet = []
    for x, y, cid in spots:
        spr, lts = CHARACTERS[cid]()
        for L in lts:
            L.strength *= scale_lights
        cimg, glow = spr.render(mats, st, lts)
        # cast shadow on the floor (dithered, darkest stone step)
        px = img.load()
        fy = y + 62
        for yy in range(fy - 3, fy + 4):
            for xx in range(x + 4, x + 62):
                if ((xx - x - 33) / 29) ** 2 + ((yy - fy) / 3.2) ** 2 <= 1 and ((xx + yy) % 2 == 0 or abs(yy - fy) < 2):
                    px[xx, yy] = (*mats["stone"].colors[0], 255)
        img.alpha_composite(cimg, (x, y))
        sheet.append((cid, cimg, glow))
    out.mkdir(parents=True, exist_ok=True)
    img.save(out / f"{name}{tag}_1x.png")
    img.resize((img.width * 2, img.height * 2), Image.Resampling.NEAREST).save(out / f"{name}{tag}.png")
    return img, sheet, mats


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "art" / "_anchor"))
    a = ap.parse_args()
    out = Path(a.out)
    results = {}
    for name, d in DIRECTIONS.items():
        results[name] = render_direction(name, d, out)
    # characters side by side per direction at 1x and 4x (review)
    for name, (_, sheet, mats) in results.items():
        row = Image.new("RGBA", (5 * 68, 68), (*mats["ink"].colors[1], 255))
        for i, (_, im, _) in enumerate(sheet):
            row.alpha_composite(im, (2 + i * 68, 2))
        row.resize((row.width * 4, row.height * 4), Image.Resampling.NEAREST).save(out / f"_chars_{name}_4x.png")
    # parameter test on A00b (code analog of the Midjourney stylize test)
    d = DIRECTIONS["A00b"]
    variants = {
        "restrained": (Style(ambient=0.34, diffuse=0.7, rim="water", rim_level=-2, dither=0.06, vertical=0.06), 0.7),
        "standard": (d["style"], 1.0),
        "expressive": (Style(ambient=0.18, diffuse=1.1, rim="water", rim_level=-1, dither=0.14, vertical=0.14, texture=0.06), 1.4),
    }
    for v, (st, k) in variants.items():
        render_direction("A00b", d, out / "param_test", scale_lights=k, style=st, tag=f"_{v}")
    # palette from the cinematic anchor, as hue-shifted ramps
    mats = results["A00b"][2]
    base = [n for n in RAMPS]
    pal = mats.palette(set(base))
    (out / "palette_A00b.hex").write_text("\n".join("%02x%02x%02x" % c for c in pal) + "\n")
    palette_ramps_image(mats, base, 16).save(out / "palette_ramps.png")
    print("palette colors:", len(pal))
    for name, (img, _, _) in results.items():
        print(name, "colors used:", len({c[:3] for c in img.getdata() if c[3]}))


if __name__ == "__main__":
    main()
