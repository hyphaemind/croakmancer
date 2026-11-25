"""Toadally Miscast: character drafts H1-H5 and the style anchor A00, painted in code.

Run:  .venv-art/Scripts/python art/_src/characters.py   (from the toadally-miscast repo root)

Roles are named "<material>.<step>" (dd/d/m/l/ll); IDEAL gives the target colors, and each candidate
Lospec palette maps them (pixelkit.Palette.map_roles). Light always comes from the top left.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT.parent / "slot-studio" / "skills" / "pixel-art-8bit" / "scripts"
sys.path.insert(0, str(KIT))
from pixelkit import Canvas  # noqa: E402

IDEAL = {
    "ink": "1a1424",
    "bg.d": "141629", "bg.m": "1d2140", "bg.l": "2a3058",
    "stone.d": "3a3b55", "stone.m": "565874", "stone.l": "7d7f9c",
    "toad.d": "5a3b22", "toad.m": "8c6238", "toad.l": "b98d55", "belly.m": "d2b37a", "belly.l": "ead1a0",
    "eye.l": "f4f0dc", "eye.d": "c9c0a0",
    "gold.d": "a86a22", "gold.m": "eaa33a", "gold.l": "ffe27a",
    "red.d": "7a1c30", "red.m": "c4313b", "red.l": "f0614c",
    "velvet.d": "3e1f5c", "velvet.m": "6c3596", "velvet.l": "a05ccb",
    "skin.d": "a5634a", "skin.m": "d9976f", "skin.l": "f2c49c",
    "pale.d": "7d8a78", "pale.m": "aab8a2", "pale.l": "d2dcc8",
    "hair.d": "6f6f88", "hair.m": "a9aabf", "hair.l": "e2e3ee",
    "brown.d": "4a2c1d", "brown.m": "74452b", "brown.l": "9c6a3e",
    "wood.d": "5a341d", "wood.m": "8f5730", "wood.l": "c08548",
    "metal.d": "4c5060", "metal.m": "7e8496", "metal.l": "b8bfd0",
    "water.d": "2f5fb0", "water.m": "4a9be8", "water.l": "9ad8ff",
    "steam.m": "c9d4e6", "steam.l": "eef3fb",
    "fire.d": "c2402a", "fire.m": "f08a2c", "fire.l": "ffd84a", "fire.ll": "fff6c4",
    "hood.dd": "0d0b16", "hood.d": "1f1b2d", "hood.m": "332e47", "hood.l": "4d4766",
    "glow.d": "2e9a3a", "glow.m": "5ee05a", "glow.l": "c6ff9a",
    "moss.d": "2f4a24", "moss.m": "4f7a32", "moss.l": "7fae4a",
    "cap.d": "92282a", "cap.m": "d8453a", "cap.l": "f08a6a", "stem.m": "ead9b4",
    "lamp.m": "ffd84a",
    "beige.d": "9b8160", "beige.m": "cdb184", "beige.l": "efdcb2",
    "slate.d": "3c4562", "slate.m": "5b6788", "slate.l": "8593b5",
    "cloud.m": "aab6cc", "cloud.l": "e9eef7",
    "night.d": "0e1030", "night.m": "1c2156", "moon.l": "fff4c8", "moon.m": "e8d68e",
    "banner.d": "5a1530", "banner.m": "8e2445", "ban2.d": "26215c", "ban2.m": "3c3894",
}


def H1() -> Canvas:
    """Archmage Croaksworth: an ordinary toad, blank stare, crown slipping over one eye, red sash,
    sitting on a velvet cushion."""
    c = Canvas(40, 40)
    # velvet cushion with gold tassels
    c.ellipse(19.5, 33.5, 17, 5, "velvet.m")
    c.shade("velvet.m", hi="velvet.l", lo="velvet.d", lo_w=2)
    c.line(5, 33, 34, 33, "velvet.d")  # seam
    for x in (2, 37):
        c.stamp(["g", "G", "GG"], {"g": "gold.m", "G": "gold.d"}, x - (1 if x > 20 else 0), 34)
    # body and head (one squat mass)
    c.ellipse(19.5, 25, 13.5, 8, "toad.m")
    c.ellipse(19.5, 17.5, 11.5, 6.5, "toad.m")
    # bulging eyes on top
    for ex in (12.5, 26.5):
        c.ellipse(ex, 13, 4, 3.5, "toad.m")
    c.shade("toad.m", hi="toad.l", lo="toad.d", lo_w=2, dither="toad.d")
    c.ellipse(19.5, 28, 8.5, 4.5, "belly.m")
    c.shade("belly.m", hi="belly.l", lo=None)
    # warts
    for x, y in ((9, 22), (30, 21), (14, 19), (27, 25), (8, 27), (32, 27)):
        c.set(x, y, "toad.d")
        c.set(x - 1, y - 1, "toad.l")
    # left eye: blank stare, heavy lid, horizontal pupil
    c.stamp(["DDDDD", "wwwww", "wiiiw", " www "], {"D": "toad.d", "w": "eye.l", "i": "ink"}, 10, 11)
    # wide flat mouth, no expression at all
    c.line(9, 21, 30, 21, "ink")
    c.set(8, 20, "ink")
    c.set(31, 20, "ink")
    # red official sash, shoulder to hip
    c.poly([(8, 20), (12, 19), (31, 30), (27, 32)], "red.m", only=("toad.m", "toad.l", "toad.d", "belly.m", "belly.l"))
    c.shade("red.m", hi="red.l", lo="red.d", lo_w=1)
    c.set(25, 29, "gold.l")  # medal pin
    c.set(25, 30, "gold.m")
    # front feet with splayed toes
    for fx in (10, 28):
        c.stamp([" mmm ", "mmmmm", "l l l"], {"m": "toad.m", "l": "toad.l"}, fx - 1, 30)
    # crown slipping over the right eye, tilted
    crown = Canvas(14, 10)
    crown.stamp([
        "g    g    g  ",
        "Gg  gGg  gG  ",
        "GGggGGGggGG  ",
        "GGGGGrGGGGGg ",
        "GGGGrrrGGGGG ",
        "dGGGGrGGGGGG ",
        "ddddddddddddd",
    ], {"g": "gold.l", "G": "gold.m", "d": "gold.d", "r": "red.m"}, 0, 1)
    tilted = Canvas(16, 14)
    for y in range(crown.h):
        for x in range(crown.w):
            v = crown.get(x, y)
            if v:
                tilted.set(x + 1, y + 1 + (x // 4), v)  # slide down to the right
    c.blit(tilted, 20, 4)
    c.set(30, 14, "ink")  # the covered eye peeks out under the rim
    c.outline("ink")
    return c


def H2() -> Canvas:
    """Ignatia Soot: tall elderly pyromancer, soaking wet red robe, grey bun, a bucket of burning water."""
    c = Canvas(40, 40)
    # robe: long, heavy with water, flaring at the hem
    c.poly([(10, 14), (20, 14), (25, 38), (4, 38)], "red.m")
    c.poly([(18, 15), (23, 16), (28, 23), (25, 25), (19, 20)], "red.m")  # sleeve to the bucket
    c.poly([(10, 15), (7, 22), (9, 27), (11, 21)], "red.m")              # left sleeve hanging
    c.shade("red.m", hi="red.l", lo="red.d", lo_w=2, dither="red.d")
    for x in (8, 11, 14, 17, 20, 23):  # wet streaks
        c.line(x, 22 + (x % 3), x - 1 if x < 14 else x + 1, 37, "red.d", only=("red.m", "red.l"))
    for x in range(5, 25, 3):  # ragged dripping hem
        c.set(x, 38, None)
    for x, y in ((6, 39), (12, 39), (18, 39), (24, 39)):
        c.set(x, y, "water.m")
    c.set(8, 28, "skin.m")  # left hand
    # head: long, thin, wrinkled, stern
    c.ellipse(15, 9, 3.5, 4.5, "skin.m")
    c.shade("skin.m", hi="skin.l", lo="skin.d", lo_w=1)
    c.rect(14, 13, 3, 1, "skin.d")
    # grey hair pulled tight, small bun on top, loose wet strand
    c.ellipse(15, 6, 4, 2, "hair.m")
    c.rect(11, 6, 1, 4, "hair.m")
    c.ellipse(15, 2.5, 2, 1.5, "hair.m")
    c.shade("hair.m", hi="hair.l", lo="hair.d", lo_w=1)
    c.line(13, 5, 17, 5, "hair.d", only=("hair.m", "hair.l"))
    c.set(18, 8, "hair.d")
    c.set(19, 9, "hair.d")
    c.stamp(["e  e", "    ", "  n ", "-  -", " mm "], {"e": "ink", "n": "skin.d", "-": "skin.d", "m": "red.d"}, 13, 8)
    c.stamp(["LL LL"], {"L": "hair.d"}, 12, 7)  # stern brows
    # hand gripping the bucket
    c.rect(26, 22, 2, 2, "skin.m")
    # wooden bucket
    c.poly([(25, 24), (37, 24), (36, 34), (26, 34)], "wood.m")
    c.shade("wood.m", hi="wood.l", lo="wood.d", lo_w=1)
    for x in (29, 33):
        c.line(x, 25, x, 33, "wood.d", only=("wood.m", "wood.l"))
    c.line(25, 26, 37, 26, "metal.m")
    c.line(26, 32, 36, 32, "metal.m")
    c.set(25, 26, "metal.l")
    c.ellipse(31, 24, 5.5, 1.2, "water.m")
    c.line(27, 24, 33, 24, "water.l")
    # the water is on fire
    c.poly([(26, 23), (28, 14), (30, 18), (32, 8), (34, 17), (36, 13), (37, 23)], "fire.m")
    c.poly([(28, 23), (30, 16), (32, 19), (33, 13), (35, 23)], "fire.l")
    c.line(31, 22, 33, 17, "fire.ll")
    c.set(32, 21, "fire.ll")
    c.outline("ink")
    # steam rising off the burning water (soft puffs, no outline)
    for x, y, rx, ry in ((27.5, 5, 3, 2.5), (31, 2.5, 2.5, 2), (36, 5, 2.5, 2.5), (23, 9, 2, 2)):
        c.ellipse(x, y, rx, ry, "steam.m", only=(None,))
    for x, y in list(c.cells("steam.m")):
        if c.get(x - 1, y) is None or c.get(x, y - 1) is None:
            c.set(x, y, "steam.l")
    return c


def H3() -> Canvas:
    """Grimsby: gaunt old necromancer in a black hood with glowing green eyes, and his top general:
    an old wooden chair that also has glowing green eyes."""
    c = Canvas(40, 40)
    # the chair (drawn first, behind the hand)
    c.rect(25, 6, 2, 33, "wood.m")      # back left post
    c.rect(35, 6, 2, 33, "wood.m")      # back right post
    c.rect(25, 6, 12, 11, "wood.m")     # backrest panel = the chair's "face"
    c.rect(23, 24, 16, 3, "wood.m")     # seat
    c.rect(23, 27, 2, 12, "wood.m")     # front legs
    c.rect(33, 27, 2, 12, "wood.m")
    c.line(25, 33, 33, 33, "wood.d")    # stretcher
    c.shade("wood.m", hi="wood.l", lo="wood.d", lo_w=1)
    c.stamp(["ll  ll", "", "", ""], {"l": "wood.l"}, 27, 5)
    c.stamp([
        "d    d",
        " d  d ",
        "GG  GG",
        "Gg  gG",
    ], {"d": "wood.d", "G": "glow.m", "g": "glow.l"}, 28, 8)  # angry glowing eyes
    c.line(29, 15, 32, 15, "wood.d")
    # the necromancer: tall pointed hood, long robe
    c.poly([(10, 0), (16, 6), (18, 15), (21, 38), (3, 38), (5, 15), (6, 6)], "hood.m")
    c.shade("hood.m", hi="hood.l", lo="hood.d", lo_w=2, dither="hood.d")
    c.ellipse(11.5, 10.5, 3.5, 4, "hood.dd")       # face opening in deep shadow
    c.stamp(["G  G", "g  g"], {"G": "glow.l", "g": "glow.m"}, 10, 9)
    c.stamp([" pp ", " pP ", "  p "], {"p": "pale.m", "P": "pale.d"}, 10, 12)  # gaunt chin and long nose
    # green trim down the front
    c.line(11, 17, 12, 37, "glow.d", only=("hood.m", "hood.l", "hood.d"))
    # skeletal hand reaching toward the chair
    c.poly([(16, 20), (21, 21), (21, 23), (16, 23)], "hood.m")
    c.stamp(["PPpp ", "pppppp", "p p  p", "p p   "], {"p": "pale.m", "P": "pale.l"}, 20, 20)
    c.outline("ink")
    # faint glow around the eyes (inside the hood, so after the outline is fine)
    for x, y in ((9, 9), (14, 9), (27, 10), (34, 10)):
        c.set(x, y, "glow.d", only=("hood.dd", "wood.m", "wood.d"))
    return c


def H4() -> Canvas:
    """Old Mossbeard: ancient sleeping druid; his enormous grey beard holds a mushroom town."""
    c = Canvas(40, 40)
    # mossy robe shoulders and sleeves behind the beard
    c.poly([(7, 15), (33, 15), (39, 30), (37, 38), (3, 38), (1, 30)], "moss.m")
    c.shade("moss.m", hi="moss.l", lo="moss.d", lo_w=2, dither="moss.d")
    # floppy moss hat, tip flopping to the right
    c.poly([(17, 0), (21, 0), (28, 4), (31, 9), (9, 9)], "moss.m")
    c.rect(7, 8, 26, 2, "moss.m")
    c.shade("moss.m", hi="moss.l", lo="moss.d", lo_w=1, region=("moss.l", "moss.d"))
    c.stamp([" c ", "ccc", " s "], {"c": "cap.m", "s": "stem.m"}, 27, 3)  # a mushroom grows on the hat
    # face
    c.ellipse(19.5, 12, 7.5, 3, "skin.m")
    c.shade("skin.m", hi="skin.l", lo="skin.d", lo_w=1)
    # the beard: huge, flowing, three wavy tips
    c.poly([(10, 13), (29, 13), (35, 22), (35, 31), (32, 39), (28, 35), (24, 39), (19, 35), (15, 39),
            (11, 35), (7, 39), (4, 31), (4, 22)], "hair.m")
    c.shade("hair.m", hi="hair.l", lo="hair.d", lo_w=1)
    for x0, x1 in ((8, 7), (12, 11), (16, 15), (23, 24), (27, 28), (31, 32)):  # strands
        c.line(x0, 16, x1, 34, "hair.d", only=("hair.m",))
    for x0 in (10, 14, 25, 29):
        c.line(x0, 15, x0, 20, "hair.l", only=("hair.m",))
    # bushy brows, closed sleepy eyes, big nose, moustache
    c.stamp(["LLLL  LLLL", " --    -- ", "    NN    ", "  LLLLLL  "],
            {"L": "hair.l", "-": "ink", "N": "skin.d"}, 15, 10)
    # mushroom houses with lit windows
    house = ["  cCc  ", " cCCCc ", "cccccCc", "  sws  ", "  sss  "]
    key = {"c": "cap.m", "C": "cap.l", "s": "stem.m", "w": "lamp.m"}
    for hx, hy in ((5, 21), (24, 19), (12, 27), (24, 28), (15, 19)):
        c.stamp(house, key, hx, hy)
    c.outline("ink")
    # snore bubble (no outline)
    c.ellipse(28.5, 16.5, 1.6, 1.6, "water.l", only=(None,))
    c.set(28, 16, "eye.l")
    return c


def H5() -> Canvas:
    """Gerald, Wizard of Mild Inconvenience: polite middle-aged wizard, beige cardigan over his robe,
    a small wand, and a tiny raincloud raining on his own shoe."""
    c = Canvas(40, 40)
    # plain slate robe
    c.poly([(11, 18), (21, 18), (25, 36), (7, 36)], "slate.m")
    c.shade("slate.m", hi="slate.l", lo="slate.d", lo_w=1)
    # beige cardigan, open at the front, buttons
    c.poly([(10, 18), (15, 18), (14, 34), (8, 34)], "beige.m")
    c.poly([(17, 18), (22, 18), (24, 34), (18, 34)], "beige.m")
    c.shade("beige.m", hi="beige.l", lo="beige.d", lo_w=1)
    for y in (22, 26, 30):
        c.set(14, y, "brown.m")
    # sensible shoes: the right one is under a cloud
    c.rect(9, 36, 5, 2, "brown.d")
    c.rect(19, 36, 10, 2, "brown.d")
    c.set(20, 36, "brown.m")
    c.set(26, 36, "water.d")  # the wet shoe
    # arm with the wand (a twig, mildly glowing)
    c.poly([(21, 19), (24, 20), (27, 24), (25, 26), (21, 22)], "beige.m")
    c.rect(26, 23, 2, 2, "skin.m")
    c.line(27, 23, 32, 17, "wood.m")
    c.set(33, 16, "gold.l")
    # head: receding hair, neat mustache, polite smile
    c.ellipse(16, 13, 4, 4.5, "skin.m")
    c.shade("skin.m", hi="skin.l", lo="skin.d", lo_w=1)
    c.stamp(["b      b", "b      b"], {"b": "brown.m"}, 12, 11)
    c.stamp(["e  e", "  n ", "MMMM", " -- "], {"e": "ink", "n": "skin.d", "M": "brown.m", "-": "ink"}, 14, 12)
    # modest pointed hat
    c.poly([(16, 0), (21, 9), (11, 9)], "slate.m")
    c.rect(9, 9, 14, 2, "slate.m")
    c.shade("slate.m", hi="slate.l", lo="slate.d", lo_w=1, region=("slate.l", "slate.d"))
    c.outline("ink")
    # the tiny personal raincloud (outlined separately so it floats)
    cl = Canvas(10, 6)
    cl.stamp([" lll  ", "llmlll ", "lmmmmll", " mmmmm "], {"l": "cloud.l", "m": "cloud.m"}, 1, 1)
    cl.outline("ink")
    c.blit(cl, 23, 27)
    for x, y in ((25, 33), (27, 34), (29, 33), (26, 35), (28, 35)):
        c.set(x, y, "water.m")
    c.set(27, 37, "water.l")  # a drop splashing off the shoe
    return c


CHARACTERS = {"H1": H1, "H2": H2, "H3": H3, "H4": H4, "H5": H5}


def anchor() -> Canvas:
    """A00 style anchor (320x180 native): the four wizards and Croaksworth lined up in the contest hall."""
    import random

    rnd = random.Random(7)
    a = Canvas(320, 180, "bg.m")
    # stone wall, dithered toward the dark at the top
    for y in range(0, 150):
        for x in range(320):
            if y < 40 and (x + y) % 2 == 0 and rnd.random() < (40 - y) / 40:
                a.set(x, y, "bg.d")
    for row, y in enumerate(range(6, 150, 12)):
        for x in range((row % 2) * 12, 320, 24):
            a.line(x, y, x, y + 11, "bg.d")
        a.line(0, y, 319, y, "bg.d")
    for _ in range(140):
        a.set(rnd.randrange(320), rnd.randrange(150), "bg.l")
    # tall arched window with the night sky and a moon
    win = Canvas(44, 70, "night.m")
    win.ellipse(21.5, 21, 22, 22, "night.m")
    for y in range(win.h):
        for x in range(win.w):
            if y < 22 and ((x - 21.5) ** 2 + (y - 22) ** 2) > 22 ** 2:
                win.set(x, y, None)
            elif y > 40 and (x + y) % 2 == 0:
                win.set(x, y, "night.d")
    win.ellipse(30, 18, 6, 6, "moon.l")
    win.ellipse(32, 17, 2, 2, "moon.m")
    for sx, sy in ((8, 30), (14, 14), (36, 40), (22, 50), (6, 55)):
        win.set(sx, sy, "moon.l")
    win.rect(21, 0, 2, 70, "stone.d")
    win.rect(0, 34, 44, 2, "stone.d")
    win.outline("stone.m")
    a.blit(win, 138, 14)
    # banners
    for bx, col in ((40, "banner"), (262, "ban2")):
        a.rect(bx, 10, 18, 46, f"{col}.m")
        a.poly([(bx, 56), (bx + 18, 56), (bx + 9, 64)], f"{col}.m")
        a.line(bx + 1, 10, bx + 1, 56, f"{col}.d")
        a.rect(bx - 2, 8, 22, 2, "gold.m")
        a.stamp(["  g  ", " ggg ", "ggGgg", " ggg ", "  g  "], {"g": "gold.m", "G": "gold.l"}, bx + 6, 26)
    # floating candles with warm halos
    for cx, cy in ((92, 40), (110, 30), (206, 34), (226, 44), (76, 58), (244, 60)):
        a.ellipse(cx, cy - 4, 6, 6, "bg.l", only=("bg.m", "bg.d"))
        a.rect(cx - 1, cy, 3, 7, "beige.l")
        a.set(cx + 1, cy + 1, "beige.m")
        a.stamp([" f ", "fFf", " F "], {"f": "fire.m", "F": "fire.l"}, cx - 1, cy - 3)
    # stone floor with a raised step for the Archmage
    a.rect(0, 150, 320, 30, "stone.m")
    for y in range(150, 180, 6):
        a.line(0, y, 319, y, "stone.d")
        for x in range((y // 6 % 2) * 10, 320, 20):
            a.line(x, y, x, y + 5, "stone.d")
    a.line(0, 150, 319, 150, "stone.l")
    a.rect(132, 144, 56, 7, "stone.m")
    a.line(132, 144, 187, 144, "stone.l")
    a.line(187, 145, 187, 150, "stone.d")
    # window sill
    a.rect(136, 84, 48, 3, "stone.m")
    a.line(136, 84, 183, 84, "stone.l")
    # the lineup, each with a dithered contact shadow
    order = ["H5", "H3", "H1", "H2", "H4"]
    xs = [26, 82, 140, 198, 254]
    for cid, x in zip(order, xs):
        fy = 144 if cid == "H1" else 151
        for yy in range(fy - 1, fy + 2):
            for xx in range(x + 3, x + 37):
                if ((xx - x - 20) / 17) ** 2 + ((yy - fy) / 1.6) ** 2 <= 1 and (xx + yy) % 2 == 0:
                    a.set(xx, yy, "stone.d")
    for cid, x in zip(order, xs):
        spr = CHARACTERS[cid]()
        y = 105 if cid == "H1" else 112
        a.blit(spr, x, y)
    return a


if __name__ == "__main__":
    import argparse

    from PIL import Image
    from pixelkit import Palette, contact

    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "art" / "_anchor"))
    ap.add_argument("--palettes", nargs="*", default=[])
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ideal = {k: tuple(int(v[i:i + 2], 16) for i in (0, 2, 4)) for k, v in IDEAL.items()}
    sheets = [("ideal", ideal)]
    for p in a.palettes:
        pal = Palette.load(p)
        sheets.append((pal.name, pal.map_roles(IDEAL)))
    for name, roles in sheets:
        anc = anchor()
        anc.save(out / f"A00_style_anchor_{name}_1x.png", roles)
        anc.save(out / f"A00_style_anchor_{name}.png", roles, scale=3)
        row = Canvas(5 * 44, 44)
        for i, cid in enumerate(CHARACTERS):
            row.blit(CHARACTERS[cid](), i * 44 + 2, 2)
        row.save(out / f"_chars_{name}_8x.png", roles, scale=8, bg=ideal["bg.m"] if name == "ideal" else roles["bg.m"])
    print("ok", [n for n, _ in sheets])
