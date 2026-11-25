"""Character restart, step 1: H1 Croaksworth busts (mild, strong, extreme) and an H2 Ignatia bust
at the strongest level, grotesque horror-comedy style (skill grotesque-pixel-art).

    ../.venv-art/Scripts/python art/_src/busts_step1.py [--review DIR]     (from the repo root)

64x64 head-and-shoulders busts, painted with pixellight (skill pixel-art-8bit): shapes and
materials, lighting (key top left, cool rim, fire underlight), then the face detail layer (eyes,
bags, veins, pores, mottling, sweat, teeth, gums, drool) placed per pixel by the functions below.
Palette rebuilt from the user's anchor colors: bile greens, bruise purples, nicotine yellows, liver
reds, deep shadows; gold, spell green and fire stay saturated.
"""

import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT.parent / "slot-studio" / "skills" / "pixel-art-8bit" / "scripts"))
from pixellight import Light, Materials, Sprite, Style  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

ART = ROOT / "art"


def hx(*cs):
    return [tuple(int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) for c in cs]


# Ramps, dark to light. User anchors marked *.
RAMPS = {
    "ink": hx("#0e0b10", "#18141a", "#241d27", "#322835", "#43384a"),                # * #18141A
    "bile": hx("#262a14", "#3d4421", "#5a6332", "#7b8442", "#9da35e", "#c0c084"),    # * #5A6332 #7B8442
    "nicotine": hx("#4a3d20", "#7a6638", "#b89f5d", "#d4be7a", "#ecdcaa"),           # * #B89F5D #D4BE7A
    "bruise": hx("#2a1e2f", "#4a354f", "#6e4b6b", "#93708c"),                        # * #4A354F #6E4B6B
    "liver": hx("#3c1d21", "#6e3535", "#8f4747", "#b0675a"),                         # * #6E3535 #8F4747
    "jaundice": hx("#3a2b27", "#5f4836", "#87724c", "#ad9b66", "#cdbf8e"),           # sallow human skin
    "grey": hx("#2c2d28", "#4a4b43", "#6d6d62", "#949388", "#bcb9ac"),               # sickly grey hair
    "wood": hx("#28190f", "#47301d", "#6b4a2c", "#8f683d"),
    "water": hx("#1b292b", "#334848", "#546e6c", "#85a099"),                         # cool rim, murk
    "gold": hx("#4a3010", "#8a5d14", "#c99a22", "#f0cb4a", "#fff0a2"),               # saturated
    "glow": hx("#1d5a1b", "#3fa82e", "#8ceb4f", "#e0ffb0"),                          # saturated
    "fire": hx("#6a1a08", "#c2410c", "#f07c1c", "#ffc24a", "#fff3b0"),               # saturated
}


def materials() -> Materials:
    m = Materials()
    for k, v in RAMPS.items():
        m.add(k, v)
    R = RAMPS
    m.add("skin", R["bile"], round=6)                     # toad skin
    m.add("mottle", R["bile"], bias=-0.13, round=6)
    m.add("pore", R["bile"], bias=-0.24, round=6)
    m.add("throat", R["nicotine"], bias=-0.20, round=4)
    m.add("sclera", R["nicotine"], bias=0.02, round=3)
    m.add("bag", R["bruise"], bias=0.12, round=3)
    m.add("sash", R["liver"], bias=-0.02, round=4)
    m.add("hskin", R["jaundice"], round=5)               # human skin
    m.add("hmottle", R["jaundice"], bias=-0.13, round=5)
    m.add("hpore", R["jaundice"], bias=-0.24, round=5)
    m.add("hair", R["grey"], bias=0.02, round=2)
    m.add("robe", R["liver"], bias=-0.10, round=5)
    m.add("steam", R["grey"], bias=0.10, soft=True)
    m["glow"].emissive = True
    m["fire"].emissive = True
    return m


STYLE = Style(ambient=0.10, diffuse=1.12, rim="water", rim_level=1, outline="selective", dither=0.0, vertical=0.12)

TIERS = {
    "mild": dict(eye=5.0, bags=1, veins=3, eveins=3, wrinkles=3, warts=5, sweat=3, mottle=5, pores=22, mouth="smile", sag=0, head=26, seed=3),
    "strong": dict(eye=6.4, bags=2, veins=7, eveins=5, wrinkles=6, warts=9, sweat=6, mottle=9, pores=42, mouth="grin", sag=2, head=27, seed=3),
    "extreme": dict(eye=7.8, bags=3, veins=11, eveins=7, wrinkles=9, warts=13, sweat=10, mottle=13, pores=64, mouth="slack", sag=5, head=28.5, seed=3),
}


# ---------------------------------------------------------------------------- face detail kit
def eye(s, cx, cy, r, look, nveins, nbags, skin, rnd, lid=0.0, ramp="bile", red_rim=False, crows=0):
    """Bulging bloodshot eye, shaded by hand as a wet sphere: nicotine white (highlight top left,
    shadow bottom right, dark rim), red veins running in toward a small iris, 1 px pupil looking
    past the viewer, wet catchlight, the lower lid sagging to show its red inner rim, stacked bruise
    bags below and a heavy lid line above."""
    ry = r * 0.92
    # bags: crescents under the eye only (never a ring, which reads as glasses)
    for i in range(nbags):
        yy = cy + ry + 1 + i * 1.6
        for x in range(round(cx - r + 1 + i), round(cx + r - i)):
            u = (x - cx) / r
            y = round(yy - 1.2 * u * u)
            s.fix(x, y, "bruise", 1 if i == 0 else 2, only=(skin, "mottle", "pore", "hmottle", "hpore"))
            if s.inside(x, y + 1):
                s.fix(x, y + 1, ramp, 3, only=(skin, "mottle", "pore", "hmottle", "hpore"))
    # sclera
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            u, v = (x + 0.5 - cx) / r, (y + 0.5 - cy) / ry
            d = u * u + v * v
            if d > 1:
                continue
            lv = 3
            if d > 0.72:
                lv = 1
            elif u + v > 0.55:
                lv = 2
            elif u + v < -0.75:
                lv = 4
            if red_rim and d > 0.72:
                s.fix(x, y, "liver", 1 if u + v > 0 else 2)       # bloodshot rim
            else:
                s.fix(x, y, "nicotine", lv)
    # lower lid sagging: red inner rim under the white
    for x in range(round(cx - r * 0.7), round(cx + r * 0.7) + 1):
        u = (x - cx) / r
        y = round(cy + ry * math.sqrt(max(0, 1 - u * u)))
        s.fix(x, y, "liver", 2)
    # veins
    for k in range(nveins):
        a = rnd.uniform(0, 2 * math.pi)
        x0, y0 = cx + math.cos(a) * (r - 0.5), cy + math.sin(a) * (ry - 0.5)
        xm, ym = cx + math.cos(a + 0.4) * r * 0.62, cy + math.sin(a + 0.4) * ry * 0.62
        x1, y1 = cx + math.cos(a - 0.15) * r * 0.36, cy + math.sin(a - 0.15) * ry * 0.36
        lv = 2 if k % 3 == 0 else 1
        for (ax, ay), (bx, by) in (((x0, y0), (xm, ym)), ((xm, ym), (x1, y1))):
            s.line(round(ax), round(ay), round(bx), round(by), "liver", level=lv, only=("nicotine", "liver"))
    # small iris ring and pinprick pupil, looking past the viewer
    ix, iy = round(cx + look[0]), round(cy + look[1])
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        s.fix(ix + dx, iy + dy, "gold", 2)
    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        s.fix(ix + dx, iy + dy, "gold", 1)
    s.fix(ix, iy, "ink", 0)
    # wet catchlight
    hx0, hy0 = round(cx - r * 0.42), round(cy - ry * 0.5)
    s.fix(hx0, hy0, "nicotine", 4)
    s.fix(hx0 + 1, hy0, "nicotine", 4)
    s.fix(hx0, hy0 + 1, "nicotine", 4)
    for k in range(crows):                                       # crow's feet at the outer corner
        a = -0.5 + k * 0.5
        x0, y0 = cx + r + 1, cy + k - 1
        s.line(round(x0), round(y0), round(x0 + math.cos(a) * 3), round(y0 + math.sin(a) * 2), ramp, level=1,
               only=(skin, "mottle", "pore", "hmottle", "hpore"))
    # heavy upper lid line hugging the top of the bulge
    pts = [(cx - r - 0.5, cy - ry * 0.1 + lid), (cx - r * 0.55, cy - ry - 0.6 + lid), (cx + r * 0.55, cy - ry - 0.6 + lid), (cx + r + 0.5, cy - ry * 0.1 + lid)]
    s.polyline([(round(x), round(y)) for x, y in pts], skin, level=0)
    if lid > 0:                                                  # droopy lid covers the top
        for y in range(int(cy - ry) - 1, round(cy - ry + lid)):
            for x in range(int(cx - r), int(cx + r) + 1):
                if s.inside(x, y) and s.mat[y][x] == "nicotine":
                    s.set(x, y, skin)


def fold(s, pts, only, ramp, dark=1, light=3):
    """A skin fold drawn by hand: dark line with a lit line under it."""
    pts = [(round(x), round(y)) for x, y in pts]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        s.line(ax, ay + 1, bx, by + 1, ramp, level=light, only=only)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        s.line(ax, ay, bx, by, ramp, level=dark, only=only + (ramp,))


def veins(s, n, region, only, rnd, level=2):
    x0, y0, x1, y1 = region
    for _ in range(n):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        a = rnd.uniform(0, 2 * math.pi)
        pts = [(x, y)]
        for _ in range(rnd.randint(3, 5)):
            a += rnd.uniform(-0.8, 0.8)
            x, y = x + math.cos(a) * 2, y + math.sin(a) * 2
            pts.append((x, y))
        s.polyline([(round(px), round(py)) for px, py in pts], "bruise", level=level, only=only)
        if rnd.random() < 0.6:                                   # one branch
            bx, by = pts[len(pts) // 2]
            b = a + rnd.choice((-1.2, 1.2))
            s.line(round(bx), round(by), round(bx + math.cos(b) * 3), round(by + math.sin(b) * 3), "bruise", level=level, only=only)


def mottle(s, n, region, only, m, rnd):
    x0, y0, x1, y1 = region
    for _ in range(n):
        s.ellipse(rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(1.2, 2.8), rnd.uniform(1.0, 2.2), m, only=only)


def pores(s, n, region, only, m, rnd):
    x0, y0, x1, y1 = region
    for _ in range(n):
        s.set(round(rnd.uniform(x0, x1)), round(rnd.uniform(y0, y1)), m, only=only)


def sweat(s, n, region, only, rnd, ramp="bile", top=5):
    """Beads: highlight pixel, body pixel, shadow pixel; plus a short sheen streak on the lit side."""
    x0, y0, x1, y1 = region
    for i in range(n):
        x, y = round(rnd.uniform(x0, x1)), round(rnd.uniform(y0, y1))
        if s.inside(x, y + 2) and s.mat[y][x] in only and s.mat[y + 2][x] in only:
            s.fix(x, y, "nicotine", 4)
            s.fix(x, y + 1, "water", 3)
            s.fix(x, y + 2, ramp, 1)
            if i % 2 == 0 and s.mat[y + 3][x] in only if s.inside(x, y + 3) else False:
                s.fix(x, y + 3, "water", 2)                       # running trail


def warts(s, n, region, only, rnd):
    x0, y0, x1, y1 = region
    for _ in range(n):
        x, y = round(rnd.uniform(x0, x1)), round(rnd.uniform(y0, y1))
        if s.inside(x + 1, y + 1) and s.mat[y][x] in only and s.mat[y + 1][x + 1] in only:
            s.fix(x, y, "nicotine", 2)
            s.fix(x - 1, y, "bile", 4)
            s.fix(x + 1, y + 1, "bile", 0)


def mouth(s, xc, hw, y0, lift, gape, rows, rnd, lip_ramp="bile", strings=0):
    """Strained grin as a curved opening (corners hauled up by `lift`, centre open by `gape`): thick
    wet gums, crooked yellow teeth of uneven size and tilt with brown stains at the gumline, dark
    gaps, an optional lower row (slack jaw), a dark lip line around it."""
    cols = {}
    for x in range(round(xc - hw), round(xc + hw) + 1):
        u = (x - xc) / hw
        top = round(y0 - lift * u * u)
        bot = round(top + 1 + gape * math.sqrt(max(0.0, 1 - u * u)))
        cols[x] = (top, bot)
        for y in range(top, bot + 1):
            s.fix(x, y, "ink", 0)
    xs = sorted(cols)
    for x in xs:                                                 # lips
        t, b = cols[x]
        s.fix(x, t - 1, lip_ramp, 0)
        s.fix(x, b + 1, lip_ramp, 0)
        if s.inside(x, b + 2):
            s.fix(x, b + 2, lip_ramp, 3)
    for x in (xs[0] - 1, xs[-1] + 1):
        s.fix(x, cols[xs[0] if x < xc else xs[-1]][0] - 1, lip_ramp, 0)
    for x in xs[1:-1]:                                           # upper gums, 2 px, wet
        t, b = cols[x]
        s.fix(x, t, "liver", 2)
        if b - t >= 4:
            s.fix(x, t + 1, "liver", 3 if x % 4 == 1 else 2)
    i = 1
    while i < len(xs) - 1:                                       # upper teeth
        w = rnd.choice((2, 2, 3, 1, 2))
        if rnd.random() < 0.12:
            i += 1
            continue
        t, b = cols[xs[i]]
        g = 2 if b - t >= 4 else 1
        room = max(1, (b - t - g) if rows == 1 else (b - t - g) // 2 + 1)
        th = max(1, min(room, rnd.choice((2, 3, 3, 4, 5))))
        tilt = rnd.choice((0, 0, 0, 1, -1))
        for k in range(w):
            if i + k >= len(xs) - 1:
                break
            x = xs[i + k]
            for j in range(th):
                y = cols[x][0] + g + j + (1 if (tilt == 1 and k == w - 1 and j == th - 1) else 0)
                lv = 1 if j == 0 else (4 if k == 0 and j < th - 1 else 3 if j < th - 1 else 2)
                if y < cols[x][1] + 1:
                    s.fix(x, y, "nicotine", lv)
        i += w + 1                                               # every tooth separate
    if rows == 2:
        for x in xs[1:-1]:                                       # lower gums
            s.fix(x, cols[x][1], "liver", 1)
        i = 2
        while i < len(xs) - 2:
            w = rnd.choice((1, 2, 2))
            th = rnd.choice((2, 2, 3))
            for k in range(w):
                if i + k >= len(xs) - 2:
                    break
                x = xs[i + k]
                for j in range(th):
                    s.fix(x, cols[x][1] - 1 - j, "nicotine", 1 if j == 0 else 3 if j < th - 1 else 4)
            i += w + 1
    for k in range(strings):                                     # saliva strings across the gape
        x = xs[len(xs) * (k + 1) // (strings + 1)] + (1 if k % 2 else -1)
        t, b = cols[x]
        for y in range(t + 2, b):
            if s.fixed[y][x] is not None and s.mat[y][x] == "ink":
                s.fix(x + ((y - t) // 3) % 2 * (1 if k % 2 else 0), y, "water", 3 if (y - t) % 3 else 2)
    return cols


def drool(s, x, y, n):
    for k in range(n):
        s.fix(x + (k > n // 2), y + k, "water", 3 if k % 2 == 0 else 2)
    s.fix(x + (n - 1 > n // 2), y + n, "nicotine", 4)               # glistening drop


# ---------------------------------------------------------------------------- crown
def crown():
    c = Sprite(26, 15)
    c.rect(1, 9, 24, 5, "gold")
    for i, x0 in enumerate((1, 9, 17)):
        tip = (1, 2, 3)[i]
        c.poly([(x0, 10), (x0 + 4 + (1 if i == 2 else 0), tip), (x0 + 8, 10)], "gold")
        c.ellipse(x0 + 4 + (1 if i == 2 else 0), tip + 0.5, 1.3, 1.3, "gold")
    c.crease([(1, 9), (25, 9)], 0.8, 1.0)
    c.crease([(1, 13.5), (25, 13.5)], 0.6, 1.0)
    c.crease([(10, 10), (12, 13)], 0.9, 1.0)                       # dent
    for jx, jm in ((4, "liver"), (12, "glow"), (20, "liver")):
        c.stamp(["jJ", "jj"], {"j": (jm, 1), "J": (jm, 3 if jm == "glow" else 2)}, jx, 10)
    return c


# ---------------------------------------------------------------------------- H1 bust
def H1(tier: str):
    """Archmage Croaksworth, head and shoulders. A toad face rendered with real skin: bile-green,
    mottled, pored, veined, sweating; bulging bloodshot eyes staring past you; a proud, sincere grin
    full of crooked yellow human teeth; a dented crown slipping over one eye; official sash and
    medal on the shoulders. Proud and dignified, which is the joke."""
    T = TIERS[tier]
    rnd = random.Random(T["seed"])
    s = Sprite(64, 64)
    # shoulders and sash
    s.ellipse(32, 67, 31, 14, "skin")
    s.poly([(2, 57), (10, 53), (62, 63), (62, 64), (46, 64)], "sash", only=("skin",))
    s.poly([(4, 60), (12, 55), (26, 59), (20, 64), (4, 64)], "sash", only=("skin",))
    s.ellipse(40, 59.5, 2.6, 2.6, "gold")
    s.fix(39, 58, "gold", 4)
    # throat sac, sagging more per tier
    s.ellipse(32, 50 + T["sag"] * 0.5, 15 + T["sag"] * 0.6, 5 + T["sag"] * 0.6, "throat")
    s.crease([(21, 50 + T["sag"] * 0.6), (32, 52 + T["sag"]), (43, 50 + T["sag"] * 0.6)], 0.7, 1.0)
    # head: wide, flat; eye bulges on top
    hw = T["head"]
    s.ellipse(32, 36, hw, 13.5, "skin")
    E = T["eye"]
    lx, ly, rx_, ry = 19.5, 24, 45, 25
    s.ellipse(lx, ly, E + 2.2, E + 1.6, "skin")
    s.ellipse(rx_, ry, E + 2.2, E + 1.6, "skin")
    # skin texture before features
    mottle(s, T["mottle"], (8, 18, 56, 48), ("skin",), "mottle", rnd)
    pores(s, T["pores"], (6, 22, 58, 48), ("skin", "mottle"), "pore", rnd)
    sk = ("skin", "mottle", "pore")
    folds = [  # hand-drawn folds in order of severity
        [(26, 29), (32, 27), (38, 29)],                          # earnest raised brow ridge
        [(9, 36), (12, 41), (15, 44)], [(55, 36), (52, 41), (49, 44)],   # cheek folds
        [(14, 46), (32, 48), (50, 46)],                          # jowl
        [(27, 31), (32, 30), (37, 31)],
        [(7, 31), (9, 35)], [(57, 31), (55, 35)],
        [(17, 48), (32, 50), (47, 48)],
        [(23, 18), (26, 15)],
    ]
    for f in folds[:T["wrinkles"]]:
        fold(s, f, sk, "bile", 1, 3)
    half = (T["veins"] + 1) // 2                                   # temples and cheeks, not between the eyes
    veins(s, half, (5, 26, 14, 40), ("skin", "mottle", "pore"), rnd, level=2)
    veins(s, T["veins"] - half, (50, 28, 59, 40), ("skin", "mottle", "pore"), rnd, level=2)
    # eyes: staring past the viewer (up and to their right)
    look = (-E * 0.38, -E * 0.3)
    rr = tier != "mild"
    eye(s, lx, ly, E, look, T["eveins"], T["bags"], "skin", rnd, red_rim=rr, crows=T["bags"] + 1)
    eye(s, rx_, ry, E, look, T["eveins"], T["bags"], "skin", rnd, lid=E * 0.25, red_rim=rr, crows=T["bags"] + 1)
    # nostrils
    sw = 1 if tier == "extreme" else 0
    s.ellipse(28.5, 33, 1.2 + sw * 0.6, 1, "skin")
    s.ellipse(35.5, 33, 1.2 + sw * 0.6, 1, "skin")
    s.fix(28, 33, "ink", 1)
    s.fix(36, 33, "ink", 1)
    # mouth: proud strained grin, corners hauled up
    if T["mouth"] == "smile":
        mouth(s, 32, 17, 41, 4, 3, 1, rnd)
        drool(s, 46, 41, 3)
    elif T["mouth"] == "grin":
        mouth(s, 32, 21, 41, 5, 5, 1, rnd, strings=2)
        drool(s, 48, 42, 5)
    else:
        mouth(s, 32, 23, 40, 5, 9, 2, rnd, strings=3)
        drool(s, 47, 47, 7)
        drool(s, 19, 46, 4)
    warts(s, T["warts"], (6, 20, 58, 46), ("skin", "mottle", "pore"), rnd)
    sweat(s, T["sweat"], (10, 16, 54, 34), ("skin", "mottle", "pore"), rnd)
    for x, y in ((14, 19), (15, 18), (40, 20), (11, 30), (12, 29), (10, 31), (24, 30), (25, 30), (7, 38), (8, 37),
                 (20, 52), (21, 52)):                              # wet gloss, lit side
        if s.mat[y][x] in ("skin", "mottle", "throat"):
            s.fix(x, y, "bile" if s.mat[y][x] != "throat" else "nicotine", 5 if s.mat[y][x] != "throat" else 4)
    # dented crown slipping down over the right eye
    s.blit_rot(crown(), 46, 23 + E * 0.25, 15, 13, 14)
    return s, []


# ---------------------------------------------------------------------------- H2 bust
def H2(tier: str = "extreme"):
    """Ignatia Soot, head and shoulders: neck stretched far too long and roped with tendons, a long
    jaundiced face in 3/4 view, swollen hooked nose with a wart, sunken cheeks, sagging jowls, bulging
    bloodshot eyes staring past you, a proud strained grin of crooked yellow teeth and gums, stringy
    wet grey hair and a lumpy bun, sweat glistening. Soaked crimson robe at the shoulders. Her bucket
    of burning water is just below the frame: saturated flames lick up at the bottom right and light
    her face from below. She is very proud of it."""
    rnd = random.Random(11)
    s = Sprite(64, 64)
    # soaked robe shoulders, hunched
    s.poly([(2, 64), (6, 55), (16, 50), (26, 52), (38, 52), (48, 55), (54, 64)], "robe")
    for a, b in (((12, 53), (9, 63)), ((22, 54), (21, 63)), ((40, 55), (44, 63))):
        s.crease([a, b], 1.0, 1.2)
    for x, y in ((11, 55), (12, 56), (23, 57), (41, 57), (42, 58)):  # wet sheen
        s.fix(x, y, "liver", 3)
    # neck stretched too long, tendons, rings, a vein
    s.poly([(27, 34), (35, 34), (34, 44), (36, 52), (25, 52), (27, 44)], "hskin")   # long thin neck
    nk = ("hskin",)
    fold(s, [(28, 36), (27, 44), (25, 51)], nk, "jaundice", 1, 3)        # tendons
    fold(s, [(33, 36), (34, 44), (35, 51)], nk, "jaundice", 1, 3)
    s.fix(30, 42, "jaundice", 3)                                         # throat knob
    s.fix(31, 42, "jaundice", 4)
    s.fix(30, 43, "jaundice", 1)
    for y in (39, 47):
        s.line(29, y, 32, y, "jaundice", level=1, only=nk)
    s.polyline([(31, 45), (32, 48), (31, 51)], "bruise", level=2, only=nk)
    # long head in 3/4 view, long chin, sunken cheeks
    s.poly([(19, 9), (25, 4), (34, 4), (40, 9), (42, 17), (41, 26), (38, 33), (33, 38), (28, 38), (23, 34), (20, 26), (18, 17)], "hskin")
    hs = ("hskin", "hmottle", "hpore")
    for y in range(23, 30):                                         # sunken cheeks: deep hollows
        s.fix(22 + (y - 23) // 3, y, "jaundice", 1, only=hs)
        s.fix(23 + (y - 23) // 3, y, "jaundice", 2, only=hs)
        s.fix(38 - (y - 23) // 4, y, "jaundice", 1, only=hs)
    s.ellipse(25, 21, 2.5, 1.2, "jaundice", only=hs)                # cheekbone highlights
    s.ellipse(37.5, 21, 2, 1.1, "jaundice", only=hs)
    for x in range(23, 28):
        s.fix(x, 21, "jaundice", 4, only=("jaundice",))
    for x in range(36, 40):
        s.fix(x, 21, "jaundice", 4, only=("jaundice",))
    mottle(s, 9, (20, 8, 41, 36), ("hskin",), "hmottle", rnd)
    pores(s, 34, (20, 8, 41, 36), ("hskin", "hmottle"), "hpore", rnd)
    fold(s, [(25, 9), (30, 8), (36, 9)], hs, "jaundice", 1, 3)     # one deep forehead line
    fold(s, [(22, 31), (23, 34), (26, 37)], hs, "jaundice", 1, 3)   # jowls
    fold(s, [(39, 30), (38, 34), (35, 37)], hs, "jaundice", 1, 3)
    fold(s, [(39, 26), (40, 29)], hs, "jaundice", 1, 3)             # nasolabial
    veins(s, 4, (20, 6, 40, 14), ("hskin", "hmottle", "hpore"), rnd, level=2)
    # stringy wet hair, lumpy bun, strands stuck to the face
    s.poly([(18, 10), (21, 4), (28, 1), (36, 2), (41, 7), (38, 6), (30, 4), (24, 6), (20, 12)], "hair")
    s.ellipse(15, 5, 3.6, 3, "hair")
    s.ellipse(12, 8, 2, 1.8, "hair")
    for pts in (((19, 9), (17, 17), (18, 25), (17, 31)), ((21, 7), (20, 14)), ((37, 5), (41, 10), (42, 16)), ((33, 3), (35, 8))):
        s.polyline(list(pts), "hair")
    # eyes, bulging, staring past the viewer
    look = (1.6, -1.2)
    eye(s, 27, 16.5, 4.2, look, 6, 2, "hskin", rnd, ramp="jaundice", red_rim=True, crows=0)
    eye(s, 36.5, 16.5, 3.7, look, 5, 2, "hskin", rnd, ramp="jaundice", red_rim=True, crows=3)
    for y, x0, x1 in ((11, 22, 31), (11, 33, 41)):                   # strained raised brows
        s.polyline([(x0, y + 1), ((x0 + x1) // 2, y - 1), (x1, y + 1)], "hair", level=1)
    # swollen hooked nose with a wart
    s.ellipse(41, 24, 3.6, 3.2, "hskin")
    s.poly([(38, 18), (42, 20), (44, 24), (42, 22), (39, 22)], "hskin")
    s.fix(42, 26, "jaundice", 0)
    s.fix(40, 26, "jaundice", 0)
    s.fix(43, 22, "jaundice", 3)
    s.fix(44, 23, "nicotine", 2)                                    # wart
    s.fix(43, 21, "nicotine", 4)
    # proud strained grin: gums and crooked yellow teeth, drool
    mouth(s, 31.5, 8, 30, 3, 4, 1, rnd, lip_ramp="jaundice", strings=2)
    drool(s, 25, 33, 4)
    sweat(s, 6, (21, 6, 40, 26), ("hskin", "hmottle", "hpore"), rnd, ramp="jaundice")
    # the burning bucket below the frame: flames lick up at the bottom right; steam rises
    s.poly([(44, 64), (46, 54), (48, 58), (51, 47), (54, 56), (57, 50), (60, 58), (63, 52), (64, 64)], "fire", level=2)
    s.poly([(47, 64), (49, 58), (51, 60), (53, 53), (55, 60), (58, 56), (61, 64)], "fire", level=3)
    s.poly([(50, 64), (52, 60), (54, 62), (57, 59), (59, 64)], "fire", level=4)
    for i in range(9):                                              # soft curling steam column
        t = i / 9
        x, y, r = 54 + math.sin(t * 5) * 3 + t * 2, 46 - t * 38, 2.4 + t * 2.2
        for yy in range(int(y - r), int(y + r) + 1):
            for xx in range(int(x - r), int(x + r) + 1):
                if ((xx - x) / r) ** 2 + ((yy - y) / (r * 0.85)) ** 2 <= 1:
                    s.set(xx, yy, "steam", only=(None,))
    return s, [Light(54, 60, 40, 0.30, tint="fire", tint_at=0.72), Light(54, 58, 22, 0.25)]


# ---------------------------------------------------------------------------- output
def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--review", default="")
    a = ap.parse_args()
    mats = materials()
    pal = mats.palette(set(RAMPS))
    (ART / "_anchor" / "palette.hex").write_text("\n".join("%02x%02x%02x" % c for c in pal) + "\n")
    # palette ramps image
    cell = 16
    pim = Image.new("RGB", (cell * 6, cell * len(RAMPS)), RAMPS["ink"][0])
    for j, (k, v) in enumerate(RAMPS.items()):
        for i, c in enumerate(v):
            pim.paste(c, (i * cell, j * cell, (i + 1) * cell, (j + 1) * cell))
    pim.save(ART / "_anchor" / "palette_ramps.png")
    out = ART / "_anchor" / "step1"
    out.mkdir(parents=True, exist_ok=True)
    palset = set(pal)
    results = []
    jobs = [(f"H1_{t}", H1, t) for t in ("mild", "strong", "extreme")] + [("H2_extreme", H2, "extreme")]
    for name, fn, t in jobs:
        s, L = fn(t)
        img, glow = s.render(mats, STYLE, L)
        img.save(out / f"{name}_1x.png")
        img.resize((256, 256), Image.Resampling.NEAREST).save(out / f"{name}_4x.png")
        if any(c[3] for c in glow.get_flattened_data()):
            glow.save(out / f"{name}_glow_1x.png")
        data = list(img.get_flattened_data())
        off = {c[:3] for c in data if c[3] and c[:3] not in palset}
        print(name, img.size, "off-palette:", len(off), "binary alpha:", {c[3] for c in data} <= {0, 255},
              "colors:", len({c[:3] for c in data if c[3]}))
        results.append((name, img))
    # review sheet: 4x row on top, 1x row below
    bg = (*RAMPS["ink"][1], 255)
    W = 4 * 256 + 5 * 8
    sheet = Image.new("RGBA", (W, 256 + 16 + 64 + 16), bg)
    for i, (name, img) in enumerate(results):
        x = 8 + i * 264
        sheet.alpha_composite(img.resize((256, 256), Image.Resampling.NEAREST), (x, 8))
        sheet.alpha_composite(img, (x + 96, 256 + 24))
    sheet.save(out / "step1_sheet.png")
    print("palette colors:", len(pal))
    if a.review:
        for name, img in results:
            c = Image.new("RGBA", (72, 72), bg)
            c.alpha_composite(img, (4, 4))
            c.resize((576, 576), Image.Resampling.NEAREST).save(Path(a.review) / f"{name}_8x.png")


if __name__ == "__main__":
    main()
