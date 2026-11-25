"""Hex Hour transition for the phase 5 preview: base hall to night swamp.

Beats (seconds from the start of the transition, brief section 12.6):
  0.00-0.50  windup: the two Hexbooks on the board rattle, the hall dims, the camera starts to push in
  0.50-1.20  flight: the books tear out of their cells and arc to the center, trailing green light
  1.20       collision: soft bloom (not a full-frame white flash), shockwave ring, short shake
  1.25-2.00  portal: a ragged ring of green fire opens from the impact point and reveals the swamp
  1.20-2.60  settle: page and spark debris falls, the camera eases back out
Pure Pillow + numpy, deterministic (fixed seeds). The board and symbols are reused, never redrawn.
"""
import math
import wave

import numpy as np
from PIL import Image, ImageChops, ImageDraw

START = 3.0          # transition start in the preview timeline
LENGTH = 2.6         # transition length
IMPACT = 1.2         # collision, relative to START
TOTAL = 10.0         # preview length
MASTER_DB = 4.0      # lifts the cue-sheet levels to roughly the -16 LUFS session target
CENTER = (640, 330)  # collision point in the 1280x720 preview
K = 1280 / 1920
BOOK_CELLS = ((5, 2), (3, 4), (0, 1), (1, 3))   # (col, row) of the 4 S_hexbook symbols; see board_grid_hexhour.png
# Design triggers Hex Hour on the 4th Hexbook; the two original preview cells (5,2) and
# (3,4) are kept as-is (never moved), and (0,1)/(1,3) are the two added cells, on reels
# 0 and 1, mirroring art/spine/citadel-motion/timeline.js books [[0,1],[1,3],[3,0],[5,2]]
# as closely as the already-built 2-book mockup allows (its second book sits at (3,4),
# not timeline's (3,0), so that one slot keeps its existing position).


def clamp(x):
    return min(1.0, max(0.0, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp(x)
    return x ** 2.2


def cell_center(col, row):
    return ((576 + 128 * col + 64) * K, (258 + 128 * row + 64) * K)


class HexHour:
    def __init__(self, book_png, size=(1280, 720)):
        self.w, self.h = size
        with Image.open(book_png) as im:
            self.book = im.convert('RGBA')
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype('float32')
        self.xs, self.ys = xx[0][None, :], yy[:, 0][:, None]
        dx, dy = xx - CENTER[0], yy - CENTER[1]
        self.d = np.hypot(dx, dy)
        self.theta = np.arctan2(dy, dx)
        self.rmax = float(self.d.max()) + 60
        rng = np.random.default_rng(4207)
        n = 90
        self.debris = dict(
            ang=rng.uniform(0, math.tau, n), speed=rng.uniform(180, 620, n), size=rng.uniform(1.5, 4.5, n),
            page=rng.random(n) < .28, spin=rng.uniform(-9, 9, n), life=rng.uniform(.55, 1.3, n),
            hue=rng.random(n))
        self.ring_sparks = rng.uniform(0, math.tau, 70)
        self.shake = rng.normal(0, 1, (40, 2))

    # ---------- pieces ----------
    def book_sprite(self, px, angle, tint=0.0):
        im = self.book.resize((max(2, round(px)), max(2, round(px))), Image.Resampling.LANCZOS)
        if tint:
            glow = Image.new('RGBA', im.size, (120, 255, 150, 0))
            glow.putalpha(im.getchannel('A').point(lambda a: a * tint))
            im = Image.alpha_composite(im, glow)
        return im.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)

    def paste_center(self, dst, sprite, x, y, alpha=1.0):
        if alpha < 1:
            sprite = sprite.copy()
            sprite.putalpha(sprite.getchannel('A').point(lambda a: a * alpha))
        dst.alpha_composite(sprite, (round(x - sprite.width / 2), round(y - sprite.height / 2)))

    def book_path(self, i, p):
        sx, sy = cell_center(*BOOK_CELLS[i])
        cx, cy = CENTER
        # Each book is lifted toward the camera first, then curls in from its own side.
        lift = (sx + (120 if sx > cx else -120), min(sy, cy) - 190)
        u = 1 - p
        # Small per-book lateral offset during the final approach (fades to 0 at the exact
        # collision instant p=1) so 4 books converging on the same point don't overlap
        # pixel-for-pixel while flying in; each book offsets away from its own origin side.
        side = 1 if sx > cx else -1
        spread = 18 + 10 * (i % 2)
        x = u * u * sx + 2 * u * p * lift[0] + p * p * (cx + side * spread * (1 - p))
        y = u * u * sy + 2 * u * p * lift[1] + p * p * cy
        return x, y

    def additive(self, frame, rgb_float):
        rgb_float = np.clip(rgb_float, 0, 255).astype('uint8')
        return ImageChops.add(frame.convert('RGB'), Image.fromarray(rgb_float, 'RGB')).convert('RGBA')

    def spot(self, x, y, sigma, gain, color):
        g = np.exp(-(((self.xs - x) ** 2) + ((self.ys - y) ** 2)) / (2 * sigma ** 2)) * gain
        return g[..., None] * np.array(color, dtype='float32')

    def radial(self, radius, color, strength):
        g = np.exp(-(self.d / radius) ** 2) * strength
        return g[..., None] * np.array(color, dtype='float32')

    # ---------- frame ----------
    def frame(self, tt, base_bg, bonus_bg, ui):
        """tt in [0, LENGTH]; base_bg / bonus_bg are full-frame backgrounds without the board."""
        # 1. background: hall dims during the windup, then the portal reveals the swamp.
        dim = 1 - .28 * ease(tt / .5) * (1 - ease((tt - 1.2) / .4))
        base = np.asarray(base_bg.convert('RGB'), dtype='float32') * dim
        open_ = ease((tt - 1.25) / .75)
        if open_ > 0:
            R = open_ * self.rmax
            wob = 22 * np.sin(5 * self.theta + 7 * tt) + 11 * np.sin(11 * self.theta - 5 * tt) + 6 * np.sin(17 * self.theta + 3 * tt)
            edge = R + wob * min(1, R / 120)
            m = np.clip((edge - self.d) / 38, 0, 1)
            bonus = np.asarray(bonus_bg.convert('RGB'), dtype='float32')
            # Fresh side of the portal starts brighter green and cools to its own grade.
            bonus = bonus + (1 - ease((tt - 1.25) / 1.1)) * np.array([4, 26, 10], dtype='float32')
            bg = base * (1 - m[..., None]) + bonus * m[..., None]
        else:
            edge = None
            bg = base
        out = Image.fromarray(np.clip(bg, 0, 255).astype('uint8'), 'RGB').convert('RGBA')

        # 2. board, slightly dimmed while the books charge; the S cells go dark once their books leave.
        board = ui
        bdim = .16 * ease(tt / .5) * (1 - ease((tt - 1.2) / .3))
        if bdim > 0:
            a = np.asarray(ui, dtype='float32').copy()
            a[..., :3] *= 1 - bdim
            board = Image.fromarray(a.astype('uint8'), 'RGBA')
        out.alpha_composite(board)
        holes = Image.new('RGBA', out.size, (0, 0, 0, 0))
        hole_a = ease((tt - .45) / .2) * (1 - ease((tt - 1.6) / .5))
        if hole_a > 0:
            cell = round(128 * K) - 6
            for col, row in BOOK_CELLS:
                x, y = cell_center(col, row)
                patch = Image.new('RGBA', (cell, cell), (10, 22, 16, round(235 * hole_a)))
                holes.alpha_composite(patch, (round(x - cell / 2), round(y - cell / 2)))
            out.alpha_composite(holes)

        light = np.zeros((self.h, self.w, 3), dtype='float32')
        # 3. books: rattle in place, then fly with trails.
        if tt < IMPACT:
            if tt < .5:
                r = ease(tt / .5)
                for i, (col, row) in enumerate(BOOK_CELLS):
                    x, y = cell_center(col, row)
                    ang = 7 * r * math.sin(tt * 52 + i * 1.7)
                    jump = -3 * r * abs(math.sin(tt * 26 + i))
                    spr = self.book_sprite(round(128 * K) * (1 + .1 * r), ang, tint=.15 * r)
                    self.paste_center(out, spr, x, y + jump)
                    light += self.spot(x, y, 46 + 10 * r, 70 * r, (.55, 1, .62))
            else:
                p = ease_in((tt - .5) / (IMPACT - .5))
                for i in range(len(BOOK_CELLS)):
                    scol, srow = BOOK_CELLS[i]
                    sx0, _ = cell_center(scol, srow)
                    spin = 1 if sx0 > CENTER[0] else -1   # each book tumbles away from its own origin side
                    for j in range(5, 0, -1):          # trail ghosts, older first
                        q = max(0.0, p - j * .055)
                        if q <= 0: continue
                        gx, gy = self.book_path(i, q)
                        size = round(128 * K) * (1.1 + 1.3 * q)
                        ghost = self.book_sprite(size, spin * 400 * q, tint=1)
                        self.paste_center(out, ghost, gx, gy, alpha=.34 * (1 - j / 6) * min(1, p * 3))
                    x, y = self.book_path(i, p)
                    size = round(128 * K) * (1.1 + 1.3 * p)
                    spr = self.book_sprite(size, spin * 400 * p, tint=.08 + .17 * p)
                    self.paste_center(out, spr, x, y)
                    light += self.spot(x, y, 55, 42, (.5, 1, .6))
                # charge gathering at the collision point
                light += self.radial(70 + 80 * p, (40, 120, 60), .9 * p)

        # 4. impact: bloom, shockwave, portal ring and debris.
        s = tt - IMPACT
        if s >= -.12:
            attack = ease((s + .12) / .3)
            bloom = attack * math.exp(-max(0.0, s - .14) / .24)
            light += self.radial(230, (210, 255, 215), .5 * bloom)
            light += self.radial(560, (40, 140, 70), .24 * bloom)
            if 0 <= s < .55:
                r = ease_out(s / .55) * 820
                band = np.exp(-((self.d - r) / 16) ** 2) * (1 - s / .55) * 150
                light += band[..., None] * np.array([.75, 1, .8], dtype='float32')
        if edge is not None:
            fade = 1 - ease((tt - 1.9) / .6)
            if fade > 0:
                ring = np.exp(-((self.d - edge) / 20) ** 2) * 135 * fade
                inner = np.exp(-((self.d - edge + 34) / 30) ** 2) * 45 * fade
                light += ring[..., None] * np.array([.42, 1, .5], dtype='float32')
                light += inner[..., None] * np.array([.6, .3, 1], dtype='float32')
        out = self.additive(out, light)
        if s > 0:
            out = self.debris_layer(out, s, edge)

        # 5. camera: push in during the charge, punch at impact, ease back out over the swamp.
        if tt < IMPACT:
            z = 1 + .055 * ease(tt / IMPACT)
        elif tt < IMPACT + .12:
            z = 1.055 + .03 * ease((tt - IMPACT) / .12)
        else:
            z = 1.085 - .085 * ease_out((tt - IMPACT - .12) / (LENGTH - IMPACT - .12))
        sx = sy = 0.0
        if 0 <= s < .3:
            k = min(len(self.shake) - 1, int(s * 30)); amp = 7 * (1 - s / .3)
            sx, sy = self.shake[k] * amp
        return self.camera(out, z, sx, sy)

    def debris_layer(self, out, s, edge):
        d = self.debris
        layer = Image.new('RGBA', out.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(layer)
        for i in range(len(d['ang'])):
            life = d['life'][i]
            if s > life: continue
            f = s / life
            dist = d['speed'][i] * s * (1 - .45 * f)
            x = CENTER[0] + math.cos(d['ang'][i]) * dist
            y = CENTER[1] + math.sin(d['ang'][i]) * dist + 260 * s * s
            a = round(255 * (1 - f) ** 1.3)
            if d['page'][i]:
                w_, h_ = 7, 9
                c = math.cos(d['spin'][i] * s); w2 = max(1, abs(c) * w_)
                draw.polygon([(x - w2, y - h_ / 2), (x + w2, y - h_ / 2 + 2), (x + w2, y + h_ / 2), (x - w2, y + h_ / 2 - 2)], fill=(236, 226, 196, a))
            else:
                r = d['size'][i] * (1 - .5 * f)
                col = (150, 255, 170, a) if d['hue'][i] < .6 else (255, 214, 120, a)
                draw.ellipse([x - r, y - r, x + r, y + r], fill=col)
        if edge is not None and s < .9:
            fade = 1 - s / .9
            R = self.portal_radius(s + IMPACT)
            for k, th in enumerate(self.ring_sparks):
                x = CENTER[0] + math.cos(th + s * .6) * (R + 6 * math.sin(k + s * 9))
                y = CENTER[1] + math.sin(th + s * .6) * (R + 6 * math.sin(k + s * 9))
                r = 1.5 + (k % 3)
                draw.ellipse([x - r, y - r, x + r, y + r], fill=(200, 255, 200, round(230 * fade)))
        out.alpha_composite(layer)
        return out

    def portal_radius(self, tt):
        return ease((tt - 1.25) / .75) * self.rmax

    def camera(self, im, z, sx, sy):
        if abs(z - 1) < 1e-4 and not sx and not sy:
            return im
        w, h = im.size
        cw, ch = w / z, h / z
        cx, cy = CENTER[0] * .35 + w / 2 * .65 - sx, CENTER[1] * .35 + h / 2 * .65 - sy
        x0 = min(max(0, cx - cw / 2), w - cw); y0 = min(max(0, cy - ch / 2), h - ch)
        return im.transform((w, h), Image.Transform.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.Resampling.BICUBIC)


# ---------- audio ----------
def read_wav(path):
    with wave.open(str(path)) as w:
        n, ch, sw, sr = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
        raw = w.readframes(n)
    assert sr == 48000 and ch == 2 and sw == 3, (path, sr, ch, sw)
    b = np.frombuffer(raw, dtype='uint8').reshape(-1, 3)
    v = (b[:, 0].astype('int32') | (b[:, 1].astype('int32') << 8) | (b[:, 2].astype('int32') << 16))
    v = np.where(v >= 1 << 23, v - (1 << 24), v)
    return (v.astype('float32') / (1 << 23)).reshape(-1, 2)


def db(x):
    return 10 ** (x / 20)


def mix_audio(wav_dir, out_path):
    """Score the preview from the shipped cue library; levels follow art/audio/cues.json."""
    sr = 48000; n = int(TOTAL * sr); mix = np.zeros((n, 2), dtype='float32')
    t_imp = START + IMPACT

    def place(name, at, gain_db, fade_in=0.0, fade_out=0.0, until=None):
        x = read_wav(wav_dir / f'{name}.wav')
        i0 = int(at * sr)
        if until is not None: x = x[:max(0, int((until - at) * sr))]
        x = x[:max(0, n - i0)].copy()
        env = np.ones(len(x), dtype='float32')
        if fade_in: k = min(len(x), int(fade_in * sr)); env[:k] *= np.linspace(0, 1, k)
        if fade_out: k = min(len(x), int(fade_out * sr)); env[len(x) - k:] *= np.linspace(1, 0, k)
        mix[i0:i0 + len(x)] += x * env[:, None] * db(gain_db)

    # Base music runs into the windup, ducks under the riser and is cut by the hit-stop before the collision.
    place('mus_base_loop', 0, -9, fade_in=.3, fade_out=.35, until=t_imp - .06)
    place('sfx_books_windup', START, -12)
    place('sfx_books_windup', START + .22, -14)
    place('sfx_tease_riser', t_imp - 2.15 + .05, -14, fade_in=.4)
    place('sfx_books_fly_whoosh', t_imp - .62, -7)
    place('sfx_books_collide_impact', t_imp - .06, -4)   # its crack peaks ~60 ms in
    place('sfx_flash_shimmer', t_imp + .02, -12)
    place('sfx_swoop_whoosh', t_imp + .1, -8)
    place('amb_swamp_frogs', t_imp + .3, -8, fade_in=.8)
    place('sting_hexhour_arrival', START + 1.95, -4)
    place('mus_bonus_l0', START + LENGTH, -6, fade_in=1.2)
    mix *= db(MASTER_DB)
    peak = float(np.abs(mix).max()); ceil = db(-1.5)
    if peak > ceil: mix *= ceil / peak
    pcm = (np.clip(mix, -1, 1) * 32767).astype('<i2')
    with wave.open(str(out_path), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())
    return peak
