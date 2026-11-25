"""Grotesque direction (user change after phase 3): darker, weirder, uncanny dark comedy.

    ../.venv-art/Scripts/python art/_src/grotesque.py [--review DIR]      (from the repo root)

Same renderer and light rules as before (pixellight: key light from the top left, cool rim, point
lights, selective outlines, glow masks), on a darkened 64-color palette: muted sickly greens, bruise
purples, dirty yellows, deep shadows; fire, spell glow and gold stay saturated so symbols read at 1x.
Writes art/_anchor/palette.hex (the one-time palette change the user allowed) and palette_ramps.png.

Content limits: no blood, gore, wounds or explicit content; characters clearly adult. Bloodshot eyes
are thin red vein pixels on a yellowed eye white, never wounds.
"""

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT.parent / "slot-studio" / "skills" / "pixel-art-8bit" / "scripts"))
from pixellight import Light, Materials, Sprite, Style, palette_ramps_image, ramp  # noqa: E402
from PIL import Image  # noqa: E402

ART = ROOT / "art"
TAU = 2 * math.pi

RAMPS = {  # name: (hue, sat, n, lo, hi, extra) -> 64 colors
    "ink": (268, 0.28, 5, 0.03, 0.26, {}),                 # deep shadows
    "stone": (88, 0.09, 6, 0.07, 0.80, {"shift": 16}),     # sickly grey-green neutrals
    "wood": (30, 0.34, 5, 0.07, 0.48, {}),
    "toad": (38, 0.36, 5, 0.08, 0.52, {"shift": 18}),      # dirty olive-brown skin
    "gold": (46, 0.80, 5, 0.16, 0.80, {"shift": 14}),      # tarnished but saturated
    "red": (350, 0.48, 5, 0.09, 0.56, {}),                 # muted crimson, eye veins
    "velvet": (292, 0.30, 5, 0.07, 0.52, {}),              # bruise purple
    "skin": (42, 0.30, 5, 0.12, 0.76, {"shift": 20}),      # sallow skin, bruised shadows
    "moss": (78, 0.40, 5, 0.07, 0.54, {}),                 # sickly green
    "beige": (54, 0.42, 5, 0.16, 0.80, {"shift": 10}),     # dirty yellow
    "water": (186, 0.34, 4, 0.12, 0.70, {}),               # murky water, cool rim
    "fire": (24, 0.98, 5, 0.34, 0.92, {"shift": 34}),      # saturated magic
    "glow": (112, 0.92, 4, 0.26, 0.86, {}),                # saturated spell green
}


def materials() -> Materials:
    m = Materials()
    for name, (h, s, n, lo, hi, ex) in RAMPS.items():
        m.add(name, ramp(h, s, n, lo, hi, **ex))
    C = m
    m.add("hair", C["stone"].colors, bias=0.10, round=2)
    m.add("grey", C["stone"].colors, bias=-0.06, round=2)
    m.add("beard", C["stone"].colors, bias=0.0, round=2)
    m.add("belly", C["beige"].colors, bias=-0.12, round=4)
    m.add("dewlap", C["beige"].colors, bias=-0.06, round=3)
    m.add("wetred", C["red"].colors, bias=-0.06, round=4)
    m.add("embersteam", C["stone"].colors, bias=0.06, soft=True)
    m.add("hood", C["ink"].colors, bias=0.16, round=6)
    m.add("shadow", C["ink"].colors, bias=-0.45)
    m.add("bone", C["skin"].colors, bias=-0.04, round=1)
    m.add("lamp", C["fire"].colors, emissive=True)
    m.add("cap", C["red"].colors, bias=0.04, round=2)
    m.add("slate", C["stone"].colors, bias=-0.08)
    m.add("rain", C["water"].colors, bias=0.3, soft=True)
    for k in ("fire", "glow"):
        m[k].emissive = True
    return m


STYLE = Style(ambient=0.16, diffuse=1.0, rim="water", rim_level=1, outline="selective", dither=0.0, vertical=0.16)


def wisp(s: Sprite, x, y, rx, ry, m="embersteam", only=(None,)):
    for yy in range(int(y - ry), int(y + ry) + 1):
        for xx in range(int(x - rx), int(x + rx) + 1):
            if ((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2 <= 1:
                s.set(xx, yy, m, only=only)


def veins(s: Sprite, paths, only, level=2, m="velvet"):
    for pts in paths:
        s.polyline(pts, m, level=level, only=only)


def sheen(s: Sprite, pts, only, m="stone", lv=5):
    for x, y in pts:
        s.fix(x, y, m, lv, only=only)


# ============================================================================ H1 Croaksworth
THROAT = [0, 0.6, 1.3, 2.0, 1.3, 0.6]            # dewlap sag per idle frame
GLINT = [None, (0, 1), (1, 2), (2, 3), (2, 1), None]
SPIKES = [(4.5, 1.5), (11.5, 2.5), (18.5, 1.5)]
CROWN_AT = (45, 26, 14)                          # crown pivot x, y and tilt


def crown() -> Sprite:
    c = Sprite(24, 15)
    c.rect(1, 9, 22, 5, "gold")
    for i, x0 in enumerate((1, 8, 15)):
        tip = 1 + (1 if i == 1 else 0) + (1 if i == 2 else 0)            # one bent spike
        c.poly([(x0, 10), (x0 + 3.5 + (1 if i == 2 else 0), tip), (x0 + 7, 10)], "gold")
        c.ellipse(x0 + 3.5 + (1 if i == 2 else 0), tip + 0.5, 1.3, 1.3, "gold")
    c.crease([(1, 9), (23, 9)], 0.8, 1.0)
    c.crease([(1, 13.5), (23, 13.5)], 0.6, 1.0)
    c.crease([(9, 10), (11, 13)], 0.9, 1.0)                               # a dent
    for jx, jm in ((4, "red"), (11, "glow"), (18, "red")):
        c.stamp(["jJ", "jj"], {"j": (jm, 1), "J": (jm, 3 if jm == "glow" else 2)}, jx, 10)
    for x in range(2, 22, 3):
        c.fix(x, 13, "gold", 1)
    return c


EYE = [  # 9x9 bulging bloodshot eye: yellowed white, veins running to a tiny iris, pinprick pupil
    "  lllll  ",
    " lchWWWl ",
    "lhWrWgrWl",
    "lWWrgkgWl",
    "lWrWWgWwl",
    "lwWWrWwwl",
    " lwwwwwl ",
    "  sssss  ",
    "   bbb   ",
]
EYE_KEY = {"l": ("toad", 0), "h": ("beige", 4), "W": ("beige", 3), "w": ("beige", 2), "r": ("red", 2),
           "c": ("stone", 5), "g": ("gold", 2), "k": ("ink", 0), "s": ("toad", 1), "b": ("velvet", 1)}


def H1(f: int = 0):
    """A fat ordinary toad, slumped and stiff: saggy wrinkled rolls, purple veins, sweaty glistening
    warts, a bulging bloodshot eye with a pinprick pupil, crooked human teeth in a flat mouth, a
    dented crown slipping over the other eye (which bulges out under the band), a sweat-stained sash
    with a tarnished medal, on a stained sagging cushion. He never moves except the dewlap."""
    s = Sprite(64, 64)
    # stained, sagging bruise-purple cushion with frayed tassels
    s.poly([(4, 53), (12, 49), (52, 49), (60, 53), (59, 59), (50, 62), (14, 62), (5, 59)], "velvet")
    s.crease([(6, 55), (32, 57), (58, 55)], 0.9, 1.4)
    for x0 in (17, 32, 47):
        s.crease([(x0, 50), (x0 + (x0 - 32) // 6, 61)], 0.45, 1.0)
    for x, y in ((22, 58), (23, 58), (41, 59), (42, 60), (43, 59)):        # stains
        s.fix(x, y, "velvet", 0)
    for tx in (4, 59):
        s.stamp(["G", "g", "gG", "g g", "G  g"], {"G": ("gold", 2), "g": ("gold", 1)}, tx - 1, 55)
    # body: obese, slumped, belly sagging over the cushion edge
    s.ellipse(32, 45, 23, 11.5, "toad")
    s.poly([(12, 48), (52, 48), (48, 56), (40, 58), (24, 58), (16, 56)], "toad")
    s.ellipse(32, 31, 19.5, 10, "toad")
    s.ellipse(19.5, 21.5, 7, 6, "toad")                                  # eye bulges
    s.ellipse(44.5, 22, 7, 6, "toad")
    # saggy rolls and wrinkles (curved creases drooping at the sides)
    for y, d in ((40, 1.0), (47, 1.0), (53, 0.9)):
        s.crease([(11, y - 2), (20, y + 1), (32, y + 2), (44, y + 1), (53, y - 2)], d, 1.2)
    s.crease([(13, 34), (22, 37), (42, 37), (51, 34)], 0.8, 1.2)        # jowl
    for x in (14, 50):                                                   # side wrinkles
        s.crease([(x, 26), (x + (1 if x < 32 else -1), 32)], 0.6, 0.9)
    # belly and the sagging dewlap (the only thing that moves)
    sag = THROAT[f]
    s.poly([(20, 42), (44, 42), (46, 50), (40, 56 + sag * 0.3), (24, 56 + sag * 0.3), (18, 50)], "belly")
    s.crease([(21, 49), (32, 51), (43, 49)], 0.6, 1.0)
    s.poly([(23, 37), (41, 37), (40, 41 + sag), (35, 44 + sag), (29, 44 + sag), (24, 41 + sag)], "dewlap")
    s.crease([(26, 40 + sag * 0.5), (38, 40 + sag * 0.5)], 0.5, 0.9)
    # thin spindly front legs with knobby knuckles and long splayed fingers, stiffly placed
    for fx, flip in ((13, False), (51, True)):
        s.ellipse(fx, 49, 3.5, 4, "toad")
        s.stamp([
            "  t   t ",
            " t t t t",
            " t  t  t",
            "TT  T  T",
        ], {"t": ("toad", 2), "T": ("toad", 3)}, fx - 4, 52, flip=flip)
    # flat mouth, slightly open on the right, crooked human teeth
    s.polyline([(13, 34), (15, 36), (49, 36), (51, 34)], "toad", level=0)
    s.stamp([
        "kTkTTkkTk",
        " TkT  Tk ",
        "  k    k ",
    ], {"T": ("beige", 3), "k": ("ink", 0)}, 30, 36)
    s.fix(31, 37, "beige", 3)
    s.fix(36, 37, "beige", 2)
    s.fix(29, 29, "toad", 0)                                             # nostrils
    s.fix(35, 29, "toad", 0)
    # drool string from the mouth corner (wet, glistening)
    s.fix(50, 36, "water", 3)
    s.fix(50, 37, "water", 2)
    s.fix(51, 38, "water", 3)
    # bulging bloodshot left eye, pinprick pupil staring at nothing
    s.stamp(EYE, EYE_KEY, 15, 16)
    # purple veins over the skull and the eye bulges
    veins(s, [[(23, 15), (26, 18), (27, 22)], [(26, 18), (29, 17)], [(36, 22), (39, 25), (38, 28)],
              [(10, 24), (12, 28), (11, 31)], [(55, 41), (52, 44), (53, 47)], [(9, 42), (12, 45)]], only=("toad",), level=3)
    # droopy eye bag and cheek fold under the bulging eye
    s.polyline([(14, 26), (17, 28), (22, 28), (25, 26)], "toad", level=1, only=("toad",))
    s.polyline([(12, 30), (15, 33)], "toad", level=1, only=("toad",))
    # sweat-stained sash and tarnished medal
    s.poly([(8, 37), (15, 34), (55, 51), (50, 57)], "wetred", only=("toad", "belly", "dewlap"))
    s.crease([(12, 36), (52, 54)], 0.4, 1.0)
    for x, y in ((24, 41), (25, 42), (33, 46)):
        s.fix(x, y, "red", 0, only=("wetred",))
    s.ellipse(40, 49.5, 2.8, 2.8, "gold")
    s.stamp([" r ", "rRr"], {"r": ("red", 1), "R": ("red", 2)}, 39, 45)
    s.fix(39, 48, "gold", 3)
    s.fix(41, 51, "gold", 0)
    # glistening warts: pale tip + highlight + shadow
    for x, y in ((15, 29), (24, 27), (39, 28), (48, 31), (11, 42), (51, 43), (9, 35), (55, 36)):
        if s.mat[y][x] == "toad" and s.mat[y + 1][x + 1] == "toad":
            s.fix(x, y, "beige", 2)
            s.fix(x - 1, y, "toad", 3)
            s.fix(x + 1, y + 1, "toad", 0)
    # sweaty sheen: clusters of specular pixels on the top-left of each mass
    sheen(s, [(15, 16), (16, 16), (21, 23), (22, 23), (23, 22), (12, 37), (12, 38), (24, 38), (25, 38)],
          only=("toad", "dewlap"))
    # dented crown slipping over the right eye; the eye bulges out under the band
    cx, cy, ang = CROWN_AT
    s.blit_rot(crown(), cx, cy, ang, 12, 14)
    s.stamp([" lll ", "lWrhl", "lrkWl", " www ", "  s  "], EYE_KEY, 43, 27)
    return s, []


def h1_glint(f: int):
    g = GLINT[f]
    if g is None:
        return []
    i, size = g
    lx, ly = SPIKES[i]
    if i == 2:
        lx += 1
    cx, cy, ang = CROWN_AT
    a = math.radians(ang)
    dx, dy = lx - 12, ly - 14
    x = round(cx + dx * math.cos(a) - dy * math.sin(a) - 0.5)
    y = round(cy + dx * math.sin(a) + dy * math.cos(a) - 0.5)
    pts = [(x, y, 5)]
    for k in range(1, size + 1):
        lv = 5 if k == 1 else 4
        pts += [(x + k, y, lv), (x - k, y, lv), (x, y + k, lv), (x, y - k, lv)]
    return pts


# ============================================================================ H2 Ignatia Soot
PUPIL = [0, 0, 0, 1, 1, 0, 0, -1]               # eyes twitch sideways


def H2(f: int = 0):
    """Tall gaunt elderly pyromancer, stiffly hunched forward: long veiny neck with tendons, saggy
    jowls and deep wrinkles, huge bulging bloodshot eyes with pinprick pupils, a hooked nose with a
    wart, a wide grin of crooked gapped teeth, stringy grey bun unravelling with wet strands stuck to
    her face, sweat glistening in the firelight. The soaked robe clings and drips. One long rigid arm
    holds out a bucket of water that burns with saturated orange fire lighting her from below.
    Idle (8): flames dance, steam rises, drips fall, her eyes twitch."""
    s = Sprite(64, 64)
    ph = f / 8 * TAU
    # soaked robe, clinging to a bony frame, heavy at the hem
    s.poly([(17, 23), (30, 22), (34, 40), (40, 61), (7, 61), (12, 40)], "wetred")
    s.poly([(12, 30), (13, 23), (18, 20), (22, 22), (17, 27)], "wetred")            # hunched back
    s.poly([(17, 24), (12, 34), (11, 48), (15, 48), (19, 35)], "wetred")      # hanging sleeve
    s.poly([(28, 23), (34, 24), (43, 31), (41, 35), (31, 29)], "wetred")      # rigid arm out
    for a, b, c in (((15, 26), (13, 44), (10, 60)), ((21, 28), (20, 45), (18, 60)), ((26, 29), (27, 45), (28, 60)),
                    ((31, 40), (33, 51), (36, 60)), ((13, 36), (13, 41), (12, 47))):
        s.crease([a, b, c], 1.2, 1.3)
    for x0, y0, n in ((15, 28, 4), (22, 38, 4), (31, 47, 3)):
        for k in range(n):
            s.fix(x0 + (k > 2), y0 + k, "red", 4 if k < 2 else 3, only=("wetred",))
    for x in range(8, 40, 4):
        s.set(x, 61, None)
    # long bony hand hanging, knobby knuckles, long fingers
    s.stamp([" bb ", "bBbb", "b b b", "b b b", "  b"], {"b": ("skin", 1), "B": ("skin", 2)}, 10, 47)
    veins(s, [[(12, 46), (12, 49)]], only=("skin",), level=1)
    # long veiny neck with tendons
    s.poly([(21, 18), (27, 18), (28, 24), (20, 24)], "skin")
    s.crease([(22, 19), (21, 24)], 0.7, 0.9)
    s.crease([(26, 19), (27, 24)], 0.7, 0.9)
    veins(s, [[(24, 19), (25, 23)]], only=("skin",), level=1)
    # elongated head in 3/4 view with a long chin
    s.poly([(18, 6), (24, 3), (30, 5), (32, 10), (32, 15), (29, 20), (25, 21), (21, 19), (18, 14)], "skin")
    s.poly([(30, 9), (35, 12), (34, 14), (31, 14)], "skin")                   # hooked nose
    s.fix(34, 13, "skin", 1)
    s.fix(33, 11, "skin", 2)                                                   # wart
    s.fix(32, 10, "stone", 5)
    # stringy grey hair, bun unravelling, wet strands stuck to the face
    s.ellipse(24, 4.5, 6, 2, "grey")                                           # thin, flat hair
    s.ellipse(17.5, 3, 2.6, 2.2, "grey")                                       # lumpy bun at the back
    s.ellipse(15.5, 5, 1.6, 1.5, "grey")
    for pts in (((18, 5), (15, 11), (16, 17), (15, 21)), ((19, 6), (18, 12)), ((21, 1), (24, 0)),
                ((27, 4), (30, 6)), ((22, 5), (21, 8)), ((14, 6), (12, 13))):
        s.polyline(list(pts), "grey")
    # face: two bulging bloodshot eyes with pinprick pupils that twitch
    p = PUPIL[f % 8]
    s.stamp([
        "llll lll ",
        "hrWWlhWrW",
        "WWWWlWWWW",
        "wWWrlwWWw",
        "sss  sss ",
    ], {"l": ("skin", 0), "h": ("beige", 4), "W": ("beige", 3), "w": ("beige", 2), "r": ("red", 2), "s": ("velvet", 1)}, 21, 7)
    s.fix(23 + p, 9, "ink", 0)
    s.fix(28 + p, 9, "ink", 0)
    s.fix(22, 8, "stone", 5)
    s.fix(27, 8, "stone", 5)
    # deep wrinkles, saggy jowls, crooked gapped grin
    s.polyline([(19, 12), (20, 15)], "skin", level=1)                          # cheek fold
    s.polyline([(31, 15), (30, 18)], "skin", level=1)                          # nasolabial fold
    s.stamp([
        "kTkTTkTk",
        "rTkT kTr",
        " rrrrrr ",
    ], {"T": ("beige", 4), "k": ("ink", 0), "r": ("red", 0)}, 22, 15)
    s.fix(25, 15, "beige", 3)
    s.polyline([(20, 18), (22, 20)], "skin", level=1)                          # jowl
    s.polyline([(23, 4), (28, 5)], "skin", level=1)                            # forehead line
    # sweat glistening (warm, it is lit by the fire)
    sheen(s, [(19, 9), (31, 13), (29, 18), (20, 16), (24, 20)], only=("skin",), m="beige", lv=4)
    # rigid hand on the bucket handle, knuckles
    s.stamp(["bbb", "BbB", "bbb"], {"b": ("skin", 2), "B": ("skin", 3)}, 41, 31)
    # wooden bucket with iron hoops
    s.poly([(40, 37), (58, 37), (56, 54), (42, 54)], "wood")
    for x in (44, 48, 52):
        s.crease([(x, 38), (x + (x - 49) / 9, 53)], 0.7, 1.0)
    for y in (40, 51):
        s.line(40, y, 58, y, "stone", only=("wood",))
    s.polyline([(41, 36), (45, 31), (51, 30), (56, 34)], "stone")
    s.ellipse(49, 37, 8.5, 1.6, "water")
    s.line(43, 37, 53, 37, "water", level=3)
    # the water burns
    t1 = 25 + 2 * math.sin(ph)
    t2 = 16 + 3 * math.sin(ph + 2.1)
    t3 = 21 + 2 * math.sin(ph + 4.2)
    s.poly([(41, 36), (43, t1), (46, 30), (48 + math.sin(ph), t2), (51, 27), (53, t3), (57, 36)], "fire", level=2)
    s.poly([(43, 36), (46, t1 + 3), (48, 31), (50 + math.sin(ph + 1), t2 + 6), (52, 30), (55, 36)], "fire", level=3)
    s.poly([(46, 36), (48, 30 + math.sin(ph)), (50, 33), (52, 36)], "fire", level=4)
    if f % 4 in (1, 2):
        s.fix(54, int(t3) - 3 - f % 4, "fire", 3)
    # one curling column of dirty steam rising out of the flames (seamless over 8 frames)
    for i in range(-1, 7):
        t = (i + f / 8) / 7
        if not 0 <= t < 1:
            continue
        y = 18 - t * 17
        x = 49 + math.sin(t * 5 + ph) * 3.5 + t * 4
        r = (1.6 + t * 1.9) * min(1.0, (1 - t) / 0.18)
        if r >= 0.8:
            wisp(s, x, y, r, r * 0.8)
    for x, y0, off in ((24, 61, 0), (12, 52, 4), (35, 61, 2)):                # drips
        k = (f + off) % 8
        if k < 3:
            s.fix(x, y0 + k, "water", 3 - (k > 1))
    flick = 1 + 0.06 * math.sin(ph * 2)
    return s, [Light(49, 31, 34, 0.40 * flick, tint="fire", tint_at=0.62), Light(49, 30, 18, 0.25 * flick),
               Light(27, 22, 12, 0.16 * flick)]                                # under-lighting on the chin


# ============================================================================ output
def x2(im, k=2):
    return im.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)


def render_h1(f, mats):
    s, L = H1(f)
    img, glow = s.render(mats, STYLE, L)
    px, gp = img.load(), glow.load()
    for x, y, lv in h1_glint(f):
        if 0 <= x < 64 and 0 <= y < 64:
            px[x, y] = (*mats["stone"].colors[lv], 255)
            gp[x, y] = (255, 255, 255, 255)
    return img, glow


def render_h2(f, mats):
    s, L = H2(f)
    return s.render(mats, STYLE, L)


SYMBOLS = {"H1": ("H1_croaksworth", render_h1, 6), "H2": ("H2_ignatia", render_h2, 8)}


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--review", default="")
    a = ap.parse_args()
    mats = materials()
    pal = mats.palette(set(RAMPS))
    assert len(pal) == 64, len(pal)
    (ART / "_anchor" / "palette.hex").write_text("\n".join("%02x%02x%02x" % c for c in pal) + "\n")
    palette_ramps_image(mats, list(RAMPS), 16).save(ART / "_anchor" / "palette_ramps_grotesque.png")
    palset = set(pal)
    bgc = (*mats["ink"].colors[1], 255)
    for d in ("symbols", "animations"):
        (ART / d).mkdir(exist_ok=True)
    out = {}
    for sid, (name, fn, n) in SYMBOLS.items():
        rendered = [fn(i, mats) for i in range(n)]
        img, glow = rendered[0]
        out[sid] = img
        img.save(ART / "symbols" / f"{name}_1x.png")
        x2(img).save(ART / "symbols" / f"{name}.png")
        if any(c[3] for c in glow.get_flattened_data()):
            glow.save(ART / "symbols" / f"{name}_glow_1x.png")
        strip = Image.new("RGBA", (64 * n, 64), (0, 0, 0, 0))
        gstrip = strip.copy()
        for i, (im, g) in enumerate(rendered):
            strip.alpha_composite(im, (i * 64, 0))
            gstrip.alpha_composite(g, (i * 64, 0))
        strip.save(ART / "animations" / f"{sid}_idle_sheet_1x.png")
        x2(strip).save(ART / "animations" / f"{sid}_idle_sheet.png")
        gstrip.save(ART / "animations" / f"{sid}_idle_glow_sheet_1x.png")
        gif = []
        for im, _ in rendered:
            c = Image.new("RGBA", (64, 64), bgc)
            c.alpha_composite(im)
            gif.append(x2(c, 4).convert("RGB"))
        gif[0].save(ART / "animations" / f"{sid}_idle_preview.gif", save_all=True, append_images=gif[1:], duration=83, loop=0)
        data = list(strip.get_flattened_data())
        off = {c[:3] for c in data if c[3] and c[:3] not in palset}
        print(sid, img.size, f"frames {n}", "off-palette:", len(off), "binary alpha:", {c[3] for c in data} <= {0, 255},
              "colors:", len({c[:3] for c in img.get_flattened_data() if c[3]}), "glow px:", sum(1 for c in glow.get_flattened_data() if c[3]))
        if a.review:
            c = Image.new("RGBA", (72, 72), bgc)
            c.alpha_composite(img, (4, 4))
            x2(c, 8).save(Path(a.review) / f"{sid}_8x.png")
    # old H1 (cinematic, archived) next to the new H1, at 1x and 4x
    old = Image.open(ART / "_archive_cinematic" / "symbols" / "H1_croaksworth_1x.png").convert("RGBA")
    cmp_ = Image.new("RGBA", (2 * 64 + 12 + 2 * 256 + 12, 268), bgc)
    cmp_.alpha_composite(old, (4, 200))
    cmp_.alpha_composite(out["H1"], (72, 200))
    cmp_.alpha_composite(x2(old, 4), (140, 6))
    cmp_.alpha_composite(x2(out["H1"], 4), (140 + 256 + 8, 6))
    cmp_.save(ART / "_anchor" / "H1_old_vs_grotesque.png")
    duo = Image.new("RGBA", (2 * 64 + 12, 72), bgc)
    duo.alpha_composite(out["H1"], (4, 4))
    duo.alpha_composite(out["H2"], (72, 4))
    x2(duo, 4).save(ART / "_anchor" / "H1_H2_grotesque_4x.png")


if __name__ == "__main__":
    main()
