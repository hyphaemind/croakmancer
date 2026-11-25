"""Phase 2 (brief v3, direction C): H1 Archmage Croaksworth, finished.

    ../.venv-art/Scripts/python art/_src/h1_pipeline.py        (from the repo root)

Pick: art/_raw/H1/H1_v4.png (Meshy nano-banana-pro, best of 4, see prompts.md).
Steps (brief section 7): clean cutout (border flood-fill key), paint-over pass (color separation,
crisp edges, repainted pupil and catchlight, painted crown glint), rig-ready layers (layered PSD),
glow layer, exports (2x master 256, 1x 128), idle and max win animations rendered from the layers
(GIF and MP4 previews plus PNG frame sequences), and a 1920x1080 screen-layout mockup.
"""

import math
import random
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ART = ROOT / "art"
sys.path.insert(0, str(HERE))
from style_frame import key_out  # noqa: E402

SRC = ART / "_raw" / "H1" / "H1_v4.png"
FFMPEG = r"C:/Users/Garza/AppData/Local/hermes/tools/ffmpeg-9.0.1-win32-x64/bin/ffmpeg.exe"
N = 1024                                    # source resolution
EYE = (632, 371, 61)                        # eye white centre and radius (measured on the pick)
PUPIL = (655, 367, 9)
CROWN = [(110, 240), (205, 270), (290, 95), (355, 200), (430, 75), (470, 150), (510, 30), (545, 190),
         (570, 215), (575, 275), (250, 440), (215, 420)]
BAND = ((240, 380), (545, 235))             # crown band mid-line, left to right
INK = (24, 16, 20)


def mask_poly(pts, size=N):
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m


def ellipse_mask(cx, cy, rx, ry, size=N):
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255)
    return m


# ------------------------------------------------------------------------- paint-over
def paint_over(sym: Image.Image) -> Image.Image:
    """Global pass: push the brown and gold apart from the background and other symbols, crisp up
    edges; local pass: repaint the pupil smaller and rounder with a fresh catchlight."""
    rgb, a = sym.convert("RGB"), sym.getchannel("A")
    rgb = ImageEnhance.Color(rgb).enhance(1.10)
    rgb = ImageEnhance.Contrast(rgb).enhance(1.06)
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1.6, percent=60, threshold=2))
    d = ImageDraw.Draw(rgb)
    ex, ey, er = EYE
    px, py, pr = PUPIL
    # paint the old pupil out with eye white, then a smaller pinprick pupil a bit off-axis
    white = rgb.getpixel((ex - 20, ey + 10))
    d.ellipse((px - pr - 2, py - pr - 2, px + pr + 2, py + pr + 2), fill=white)
    npx, npy, npr = px + 2, py - 1, 7
    d.ellipse((npx - npr, npy - npr, npx + npr, npy + npr), fill=INK)
    d.ellipse((npx - 3, npy - 4, npx, npy - 1), fill=(255, 255, 250))
    out = rgb.convert("RGBA")
    out.putalpha(a)
    return out


# ------------------------------------------------------------------------- painted layers
def eyelid(sym: Image.Image, t: float) -> Image.Image:
    """Upper eyelid closing over the eye: t = 0 open, 1 closed. Painted in the cel style: lid in
    the skin's lit and shadow tones, a dark ink edge on the lid's lower rim, a crease line."""
    ex, ey, er = EYE
    lid = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    if t <= 0:
        return lid
    arr = np.array(sym.convert("RGB")).astype(int)
    ring = []
    for k in range(0, 360, 6):
        a = math.radians(k)
        x, y = int(ex + math.cos(a) * (er + 14)), int(ey + math.sin(a) * (er + 14))
        c = arr[y, x]
        if c.sum() > 180 and c[0] > c[2] + 40:
            ring.append(c)
    skin = tuple(int(v) for v in np.median(np.array(ring), axis=0)) if ring else (170, 110, 50)
    shade = tuple(int(v * 0.72) for v in skin)
    hi = tuple(min(255, int(v * 1.18)) for v in skin)
    edge_y = ey - er + 2 * er * t                           # lower edge of the lid
    eye_m = ellipse_mask(ex, ey, er + 1, er + 1)
    cover = Image.new("L", (N, N), 0)
    cd = ImageDraw.Draw(cover)
    # lid edge bows downward like a real lid
    pts = [(ex - er - 4, ey - er - 4)] + [(ex + er * math.cos(math.radians(a)), edge_y + 10 * t * math.sin(math.radians(a)))
                                          for a in range(180, 361, 10)][::-1] + [(ex + er + 4, ey - er - 4)]
    pts = [(ex - er - 4, ey - er - 4), (ex + er + 4, ey - er - 4)] + [(ex + er * math.cos(math.radians(a)), edge_y + 10 * t * math.sin(math.radians(a))) for a in range(0, 181, 10)]
    cd.polygon(pts, fill=255)
    m = ImageChops.multiply(cover, eye_m)
    body = Image.new("RGBA", (N, N), (*skin, 255))
    # cel shadow: lower third of the lid darker, a lit stripe near the top
    sh = Image.new("L", (N, N), 0)
    ImageDraw.Draw(sh).rectangle((0, edge_y - 16, N, edge_y + 20), fill=255)
    body = Image.composite(Image.new("RGBA", (N, N), (*shade, 255)), body, sh)
    li = Image.new("L", (N, N), 0)
    ImageDraw.Draw(li).ellipse((ex - er * 0.7, ey - er * 0.92, ex - er * 0.05, ey - er * 0.72), fill=255)
    body = Image.composite(Image.new("RGBA", (N, N), (*hi, 255)), body, li)
    lid.paste(body, (0, 0), m)
    d = ImageDraw.Draw(lid)
    edge = [(ex + er * math.cos(math.radians(a)), edge_y + 10 * t * math.sin(math.radians(a))) for a in range(0, 181, 5)]
    edge = [(x, y) for x, y in edge if (x - ex) ** 2 + (y - ey) ** 2 <= (er + 2) ** 2]
    if len(edge) > 1:                                        # bold ink lid edge (reads at 128 px)
        d.line(edge, fill=(*INK, 255), width=13, joint="curve")
    if t > 0.5:                                              # lid crease and a wet highlight on the lid
        d.arc((ex - er * 0.85, ey - er * 1.0, ex + er * 0.85, ey + er * 0.35), 205, 335, fill=(*INK, 255), width=8)
        d.arc((ex - er * 0.55, ey - er * 0.78, ex + er * 0.25, ey - er * 0.2), 200, 290, fill=(255, 245, 220, 255), width=9)
    return lid


def glint(u: float, size: float = 1.0) -> Image.Image:
    """Four-point star glint at position u (0..1) along the crown band, clipped to the crown."""
    g = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    if size <= 0:
        return g
    (x0, y0), (x1, y1) = BAND
    x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u - 10
    d = ImageDraw.Draw(g)
    L, w = 70 * size, 9 * size
    d.polygon([(x - L, y), (x - w, y - w), (x, y - L), (x + w, y - w), (x + L, y), (x + w, y + w), (x, y + L), (x - w, y + w)], fill=(255, 250, 215, 235))
    d.ellipse((x - 14 * size, y - 14 * size, x + 14 * size, y + 14 * size), fill=(255, 255, 255, 255))
    soft = g.filter(ImageFilter.GaussianBlur(10 * size))
    out = Image.alpha_composite(soft, g)
    crown = mask_poly(CROWN).filter(ImageFilter.GaussianBlur(2))
    a = ImageChops.multiply(out.getchannel("A"), crown.point(lambda v: min(255, v * 2)))
    out.putalpha(a)
    return out


def glow_layer(sym: Image.Image) -> Image.Image:
    """Additive glow for the engine bloom: the crown's brightest gold and the frame's green gems."""
    arr = np.array(sym).astype(int)
    r, g, b, a = arr[..., 0], arr[..., 1], arr[..., 2], arr[..., 3]
    crown = np.array(mask_poly(CROWN)) > 0
    hot = (r > 235) & (g > 205) & (b < 170) & crown
    gem = (g > 120) & (g > r + 50) & (g > b + 30) & (a > 0)
    m = np.zeros(arr.shape[:2], np.uint8)
    m[hot | gem] = 255
    mask = Image.fromarray(m).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(6))
    out = Image.new("RGBA", (N, N), (255, 236, 160, 0))
    col = sym.convert("RGB")
    out = Image.merge("RGBA", (*col.split(), mask))
    return out


# ------------------------------------------------------------------------- animation
def particles(t: float, rnd_seed=7, front=False):
    """Gold explosion. Behind the symbol: radiating gold rays and big coins thrown out past the frame.
    In front: only star sparkles near the rim, so nothing covers the face."""
    rnd = random.Random(rnd_seed)
    layer = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    fade = max(0.0, 1 - t / 1.1)
    if fade <= 0:
        return layer
    cx = cy = N / 2
    if not front:
        for k in range(16):                                  # rays
            a = math.radians(k * 22.5 + t * 40)
            L = 300 + 420 * min(1.0, t / 0.35)
            w = math.radians(4.5)
            d.polygon([(cx, cy), (cx + math.cos(a - w) * L, cy + math.sin(a - w) * L), (cx + math.cos(a + w) * L, cy + math.sin(a + w) * L)],
                      fill=(255, 214, 90, int(150 * fade)))
        layer = layer.filter(ImageFilter.GaussianBlur(6))
        d = ImageDraw.Draw(layer)
    for i in range(46 if not front else 30):
        ang = rnd.uniform(0, 2 * math.pi)
        spd = rnd.uniform(500, 1100)
        s = rnd.uniform(26, 52) if not front else rnd.uniform(14, 30)
        x = cx + math.cos(ang) * (spd * t + (360 if front else 120))
        y = cy + math.sin(ang) * (spd * t + (360 if front else 120)) + 520 * t * t
        if front and math.hypot(x - cx, y - cy) < 400:
            continue
        al = int(255 * fade)
        if not front and i % 2 == 0:                         # coin, outlined like the art
            d.ellipse((x - s, y - s * 0.72, x + s, y + s * 0.72), fill=(242, 188, 44, al), outline=(*INK, al), width=5)
            d.ellipse((x - s * 0.55, y - s * 0.4, x + s * 0.15, y + s * 0.05), fill=(255, 242, 170, al))
        else:                                                # four-point star
            L = s * 1.3
            d.polygon([(x - L, y), (x - L * 0.18, y - L * 0.18), (x, y - L), (x + L * 0.18, y - L * 0.18), (x + L, y),
                       (x + L * 0.18, y + L * 0.18), (x, y + L), (x - L * 0.18, y + L * 0.18)], fill=(255, 246, 200, al))
    return layer


def flare(strength: float):
    f = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    if strength <= 0:
        return f
    d = ImageDraw.Draw(f)
    r = 380
    d.ellipse((N / 2 - r, N / 2 - r, N / 2 + r, N / 2 + r), fill=(255, 215, 90, int(170 * strength)))
    return f.filter(ImageFilter.GaussianBlur(70))


def frame_at(sym, t_idle=None, t_max=None):
    """Compose one animation frame at source resolution on a dark cell."""
    bg = Image.new("RGBA", (N, N), (16, 14, 30, 255))
    lid_t, gl, scale, burst, fl = 0.0, None, 1.0, None, 0.0
    if t_idle is not None:                                   # 3 s loop: one glint pass at 1.0-2.0 s
        u = (t_idle - 1.0) / 1.0
        if 0 <= u <= 1:
            gl = (u, math.sin(u * math.pi))
    if t_max is not None:                                    # 3 s max win
        t = t_max
        if 0.6 <= t < 1.0:
            lid_t = (t - 0.6) / 0.4                          # lid comes down, slowly
        elif 1.0 <= t < 1.35:
            lid_t = 1.0                                      # hold closed
        elif 1.35 <= t < 1.75:
            lid_t = 1 - (t - 1.35) / 0.4                     # lid goes up
        if 1.75 <= t:
            bt = t - 1.75
            burst = bt
            fl = max(0.0, 1 - bt / 0.9)
            scale = 1 + 0.10 * math.exp(-bt * 5) * math.cos(bt * 18)
            gl = (min(1.0, bt / 0.6), 1.3 * max(0.0, 1 - bt / 0.8))
    if fl:
        bg.alpha_composite(flare(fl))
    if burst is not None:
        bg.alpha_composite(particles(burst, 3))
    s = sym.copy()
    if lid_t > 0:
        s.alpha_composite(eyelid(sym, lid_t))
    if gl:
        s.alpha_composite(glint(gl[0], gl[1]))
    if scale != 1.0:
        k = int(N * scale)
        big = s.resize((k, k), Image.Resampling.LANCZOS)
        s = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        s.alpha_composite(big, ((N - k) // 2, (N - k) // 2)) if k <= N else s.alpha_composite(big.crop(((k - N) // 2, (k - N) // 2, (k - N) // 2 + N, (k - N) // 2 + N)))
    bg.alpha_composite(s)
    if burst is not None:
        bg.alpha_composite(particles(burst, 11, front=True))
    return bg


def render_anim(sym, name, dur, kind, fps=30, size=512):
    out = ART / "spine" / "H1_croaksworth" / "preview" / name
    out.mkdir(parents=True, exist_ok=True)
    frames = []
    for i in range(int(dur * fps)):
        t = i / fps
        f = frame_at(sym, t_idle=t if kind == "idle" else None, t_max=t if kind == "max" else None)
        f = f.resize((size, size), Image.Resampling.LANCZOS).convert("RGB")
        f.save(out / f"{i:03d}.png")
        frames.append(f)
    gif = ART / "spine" / "H1_croaksworth" / f"H1_{name}.gif"
    small = [f.resize((256, 256), Image.Resampling.LANCZOS) for f in frames[::2]]
    small[0].save(gif, save_all=True, append_images=small[1:], duration=int(2000 / fps), loop=0)
    mp4 = ART / "spine" / "H1_croaksworth" / f"H1_{name}.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(out / "%03d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", str(mp4)], check=True)
    return frames


# ------------------------------------------------------------------------- PSD
def write_psd(layers, path):
    from psd_tools import PSDImage
    from psd_tools.api.layers import PixelLayer
    psd = PSDImage.new("RGBA", (N, N))
    for name, im in layers:
        psd.append(PixelLayer.frompil(im, psd, name))
    psd.save(str(path))


# ------------------------------------------------------------------------- mockup
def mockup(sym_1x_src: Image.Image):
    """1920x1080 base-game layout (brief 12.5) with H1 in place; background is the SF-C crop,
    other symbols are the SF-C raw lows keyed (placeholders until phase 4), UI is placeholder."""
    W, H, C = 1920, 1080, 128
    bg = Image.open(ART / "_raw" / "SF-C" / "BG.png").convert("RGB")
    s = max(W / bg.width, H / bg.height)
    bg = bg.resize((round(bg.width * s), round(bg.height * s)), Image.Resampling.LANCZOS)
    bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H)).convert("RGBA")
    vig = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vig).rectangle((560, 120, 1360, 900), fill=170)
    bg = Image.composite(Image.new("RGBA", (W, H), (8, 6, 14, 255)), bg, vig.filter(ImageFilter.GaussianBlur(90)))
    lows = {k: key_out(Image.open(ART / "_raw" / "SF-C" / f"{k}.png")) for k in ("L1", "L2", "L5", "S")}
    def fit(im, k):
        return im.convert("RGBa").resize((k, k), Image.Resampling.LANCZOS).convert("RGBA")
    h1 = fit(sym_1x_src, C)
    board = [["L1", "H1", "L5", "L2", "L1", "H1"], ["L2", "L5", "H1", "L1", "S", "L5"], ["H1", "L1", "L2", "H1", "L2", "L1"],
             ["L5", "S", "L1", "L5", "H1", "L2"], ["L1", "L2", "L5", "L1", "L2", "H1"]]
    bx, by = (W - 6 * C) // 2, 150
    d = ImageDraw.Draw(bg)
    d.rounded_rectangle((bx - 24, by - 24, bx + 6 * C + 24, by + 5 * C + 24), 26, fill=(14, 10, 24, 230), outline=(206, 160, 60), width=6)
    for r, row in enumerate(board):
        for c, k in enumerate(row):
            bg.alpha_composite(h1 if k == "H1" else fit(lows[k], C), (bx + c * C, by + r * C))
    judge = fit(sym_1x_src, 300)                              # Croaksworth, the judge, left of the reels
    d.rounded_rectangle((90, 300, 450, 700), 24, fill=(14, 10, 24, 200), outline=(120, 100, 70), width=4)
    bg.alpha_composite(judge, (120, 340))
    d.ellipse((W // 2 - 70, 12, W // 2 + 70, 140), fill=(30, 22, 44, 230), outline=(206, 160, 60), width=5)   # spell wheel
    for y0, y1 in ((300, 470), (500, 760)):                  # pond, miscast meter
        d.rounded_rectangle((1500, y0, 1830, y1), 20, fill=(14, 10, 24, 220), outline=(120, 100, 70), width=4)
    for i in range(9):
        x = 1530 + i * 32 + (i // 3) * 10
        d.rounded_rectangle((x, 690, x + 22, 730), 6, fill=(90, 220, 90) if i < 4 else (50, 50, 60))
    d.rectangle((0, 960, W, H), fill=(12, 9, 20, 255))
    d.line((0, 960, W, 960), fill=(206, 160, 60), width=3)
    d.rounded_rectangle((W // 2 - 110, 978, W // 2 + 110, 1062), 40, fill=(206, 160, 60))
    for x0 in (80, 330, 1380, 1630):
        d.rounded_rectangle((x0, 990, x0 + 210, 1050), 14, fill=(40, 32, 58))
    return bg.convert("RGB")


def main():
    raw = Image.open(SRC).convert("RGBA")
    cut = key_out(raw)
    sym = paint_over(cut)
    sym_dir, spine_dir = ART / "symbols", ART / "spine" / "H1_croaksworth"
    sym_dir.mkdir(exist_ok=True)
    spine_dir.mkdir(parents=True, exist_ok=True)
    glow = glow_layer(sym)
    # exports (2x master 256, 1x 128, glow at 2x)
    def fit(im, k):
        return im.convert("RGBa").resize((k, k), Image.Resampling.LANCZOS).convert("RGBA")
    fit(sym, 256).save(sym_dir / "H1_croaksworth_2x.png")
    fit(sym, 128).save(sym_dir / "H1_croaksworth_1x.png")
    fit(glow, 256).save(sym_dir / "H1_croaksworth_glow_2x.png")
    sym.save(spine_dir / "H1_croaksworth_source_1024.png")
    # rig-ready layers
    crown_m = ImageChops.multiply(mask_poly(CROWN), sym.getchannel("A"))
    crown_l = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    crown_l.paste(sym, (0, 0), crown_m)
    ex, ey, er = EYE
    eye_m = ImageChops.multiply(ellipse_mask(ex, ey, er, er), sym.getchannel("A"))
    eye_l = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    eye_l.paste(sym, (0, 0), eye_m)
    base_m = ImageChops.subtract(sym.getchannel("A"), crown_m)
    base_l = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    base_l.paste(sym, (0, 0), base_m)
    layers = [("base_frame_body_sash", base_l), ("crown", crown_l), ("eye_open", eye_l),
              ("eyelid_half", eyelid(sym, 0.5)), ("eyelid_closed", eyelid(sym, 1.0)),
              ("fx_crown_glint", glint(0.5, 1.0)), ("fx_glow_additive", glow)]
    write_psd(layers, sym_dir / "H1_croaksworth.psd")
    for name, im in layers:
        im.save(spine_dir / f"layer_{name}.png")
    # animations
    render_anim(sym, "idle", 3.0, "idle")
    render_anim(sym, "maxwin", 3.0, "max")
    # mockup and review sheet
    mockup(sym).save(ART / "_anchor" / "H1_mockup.png")
    sheet = Image.new("RGBA", (1024 + 256 + 128 + 48, 1024), (16, 14, 30, 255))
    sheet.alpha_composite(sym, (0, 0))
    sheet.alpha_composite(fit(sym, 256), (1040, 40))
    sheet.alpha_composite(fit(sym, 128), (1040 + 256 + 16, 40))
    blink = Image.new("RGBA", (N, N), (16, 14, 30, 255))
    blink.alpha_composite(sym)
    blink.alpha_composite(eyelid(sym, 1.0))
    sheet.alpha_composite(fit(blink, 256), (1040, 340))
    g = Image.new("RGBA", (N, N), (0, 0, 0, 255))
    g.alpha_composite(glow)
    sheet.alpha_composite(fit(g, 256), (1040, 640))
    sheet.convert("RGB").save(ART / "_anchor" / "H1_review.png")
    a = np.array(fit(sym, 128).getchannel("A"))
    print("1x alpha values:", len(np.unique(a)), "fully transparent corners:", int(a[0, 0]), int(a[-1, -1]))
    print("done")


if __name__ == "__main__":
    main()
