"""Croakmancer phase 8: final full-screen mockups, base game and bonus stage 3,
landscape and portrait. Pure Python + Pillow/NumPy; Node + headless Edge render
the existing portal gate SVG (art/citadel/board-architecture.js, read-only).

Every background, symbol, UI and VFX pixel comes from committed final assets
under art/backgrounds, art/citadel, art/ui, art/branding and art/vfx (all
read-only to this script). The only pixels this script draws itself are the
reel-cell slate, the F1/U1/P1/M1 9-slice panels (stretched from their own
source textures), the Hex Toad sign multipliers, and all HUD text and numbers,
using the OFL Cinzel / Cinzel Decorative fonts in art/branding/fonts.

This script writes only inside art/mockups/. It reads (never writes) every
other art/ directory, including art/symbols, art/citadel/premiums and
art/dragonbones, which other agents may be editing concurrently.

Run from the repository root:
    C:/Users/Garza/hyphaemind/.venv-art/Scripts/python.exe -B art/mockups/build_mockups.py
"""
from __future__ import annotations

import importlib.util
import json
import random
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
ART = HERE.parent
ROOT = ART.parent
BGDIR = ART / 'backgrounds'
CIT = ART / 'citadel'
SYM = CIT / 'symbols'
PREM = CIT / 'premiums'
UI = ART / 'ui'
WHEEL = UI / 'W1'
BRAND = ART / 'branding'
FONTS = BRAND / 'fonts'
VFX = ART / 'vfx'
OUT = HERE
L = Image.Resampling.LANCZOS
EPS = 1e-5

# ---------------------------------------------------------------------------
# Load art/backgrounds/build_backgrounds.py as a module for its scene math
# (pack_scene, scene_frame, tone/glow helpers). It writes files only inside
# functions we never call (layers(), ambient(), video(), main()); we only use
# its pure compositing functions and constants.
sys.dont_write_bytecode = True
sys.path.insert(0, str(BGDIR))
spec = importlib.util.spec_from_file_location('build_backgrounds', BGDIR / 'build_backgrounds.py')
assert spec is not None and spec.loader is not None
BB = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BB)

CANVAS = BB.SIZE  # {'L': (1920,1080), 'P': (1080,1920)}
CELL = 128

# ---------------------------------------------------------------------------
# Generic helpers (nine-slice stretch and additive glow), adapted in miniature
# from art/ui/build_ui.py so this script has no import-time side effects on
# that module. Pure functions only; no asset bytes are duplicated.


def rgba(rgb, alpha):
    return Image.fromarray(np.round(np.clip(np.dstack((rgb, alpha)), 0, 255)).astype('uint8'), 'RGBA')


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def mix(a, b, t):
    a = a.astype(np.float32)
    b = b.astype(np.float32)
    aa = a[..., 3:4] / 255
    ba = b[..., 3:4] / 255
    alpha = aa * (1 - t) + ba * t
    rgb = (a[..., :3] * aa * (1 - t) + b[..., :3] * ba * t) / np.maximum(alpha, EPS)
    return np.round(np.clip(np.concatenate((rgb, alpha * 255), axis=-1), 0, 255)).astype('uint8')


def repeated(im, size, taper=8):
    out = Image.new('RGBA', size)
    for y in range(0, size[1], im.height):
        for x in range(0, size[0], im.width):
            pw, ph = min(im.width, size[0] - x), min(im.height, size[1] - y)
            patch = im.crop((0, 0, pw, ph))
            if pw < im.width:
                a = np.array(patch)
                n = min(pw, taper)
                target = np.broadcast_to(np.array(im)[:ph, :1], (ph, n, 4))
                a[:, -n:] = mix(a[:, -n:], target, smooth((np.arange(n) + 1) / n)[None, :, None])
                patch = Image.fromarray(a, 'RGBA')
            elif ph < im.height:
                a = np.array(patch)
                n = min(ph, taper)
                target = np.broadcast_to(np.array(im)[:1, :pw], (n, pw, 4))
                a[-n:] = mix(a[-n:], target, smooth((np.arange(n) + 1) / n)[:, None, None])
                patch = Image.fromarray(a, 'RGBA')
            out.paste(patch, (x, y))
    return out


def nine(im, size, insets, center_mode='stretch'):
    l, t, r, b = insets
    a = [0, l, im.width - r, im.width]
    v = [0, t, im.height - b, im.height]
    u = [0, l, size[0] - r, size[0]]
    w = [0, t, size[1] - b, size[1]]
    out = Image.new('RGBA', size)
    for j in range(3):
        for i in range(3):
            dim = (u[i + 1] - u[i], w[j + 1] - w[j])
            if min(dim) <= 0:
                continue
            patch = im.crop((a[i], v[j], a[i + 1], v[j + 1]))
            if (i, j) != (1, 1):
                piece = repeated(patch, dim, 8)
            elif center_mode == 'tile-x':
                patch = patch.resize((patch.width, dim[1]), L) if patch.height != dim[1] else patch
                piece = repeated(patch, dim, 8)
            elif center_mode == 'transparent':
                continue
            else:
                piece = patch.resize(dim, L)
            out.paste(piece, (u[i], w[j]))
    return out


def additive(im, light, power):
    base = np.array(im, dtype=np.float32)
    lit = np.asarray(light.resize(im.size, L) if light.size != im.size else light, dtype=np.float32)
    signal = (lit[:, :, 3:4] / 255) * power
    return rgba(base[:, :, :3] + lit[:, :, :3] * signal, base[:, :, 3])


def safe_composite(dest, im, xy):
    """alpha_composite that tolerates a source rectangle overhanging dest's edges."""
    x, y = xy
    dw, dh = dest.size
    sw, sh = im.size
    cl, ct = max(0, -x), max(0, -y)
    cr, cb = max(0, (x + sw) - dw), max(0, (y + sh) - dh)
    if cl or ct or cr or cb:
        if cl >= sw or ct >= sh or cr >= sw or cb >= sh:
            return
        im = im.crop((cl, ct, sw - cr, sh - cb))
        x, y = x + cl, y + ct
    dest.alpha_composite(im, (x, y))


def contain(im, box):
    w, h = box
    bbox = im.getchannel('A').getbbox()
    if bbox:
        im = im.crop(bbox)
    scale = min(w / im.width, h / im.height)
    size = (max(1, round(im.width * scale)), max(1, round(im.height * scale)))
    return im.resize(size, L)


@lru_cache(maxsize=None)
def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


HEAD = 'CinzelDecorative-Bold.ttf'
HEAVY = 'CinzelDecorative-Black.ttf'
BODY = 'Cinzel[wght].ttf'
GOLD = (243, 222, 170, 255)
INK = (18, 14, 14, 255)


def text(im, xy, s, size, face=HEAD, fill=GOLD, anchor=None, stroke=1, stroke_fill=INK):
    ImageDraw.Draw(im).text(xy, s, font=font(face, size), fill=fill, anchor=anchor,
                             stroke_width=stroke, stroke_fill=stroke_fill)


# ---------------------------------------------------------------------------
# Portal gate: render art/citadel/board-architecture.js buildGate() at the row
# count we need (5 for the base board, 7 for stage 3), via Node + headless Edge,
# exactly like art/backgrounds/build_backgrounds.py's gate() but parameterized.
GATE_CACHE: dict[int, tuple[Image.Image, int]] = {}


def render_gate(rows):
    if rows in GATE_CACHE:
        return GATE_CACHE[rows]
    node = 'node'
    js = ("const fs=require('fs'), vm=require('vm'); let svg;\n"
          "const e={style:{setProperty(){}},set innerHTML(x){svg=x}};\n"
          "vm.runInNewContext(fs.readFileSync(process.argv[1],'utf8')+"
          "\"\\nbuildGate('a',%d);\",{document:{querySelector(){return e}}});\n"
          "console.log(svg);" % rows)
    svg = subprocess.check_output([node, '-e', js, str(CIT / 'board-architecture.js')], encoding='utf8').strip()
    h = rows * 128
    rise = 64 if rows == 7 else 183
    svg_h = rise + 38 + h + 14
    win_w, win_h = 928, round(svg_h) + 21
    browser = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'
    with tempfile.TemporaryDirectory(prefix='mockup-gate-', dir=HERE) as tmp:
        tmp = Path(tmp)
        doc = tmp / 'gate.html'
        png = tmp / 'gate.png'
        style = (f'html,body{{margin:0;background:transparent;overflow:hidden}}'
                  f'svg{{position:absolute;left:16px;top:8px;width:896px;height:{svg_h}px;'
                  f'filter:drop-shadow(0 5px 5px #080909)}}')
        doc.write_text(f'<!doctype html><meta charset="utf-8"><style>{style}</style>{svg}', encoding='utf8')
        proc = subprocess.run([browser, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run',
                                '--disable-background-networking', '--default-background-color=00000000',
                                f'--window-size={win_w},{win_h}', f'--user-data-dir={tmp / "profile"}',
                                f'--screenshot={png}', doc.as_uri()], capture_output=True, timeout=45)
        if not png.exists():
            raise RuntimeError(proc.stderr.decode(errors='replace'))
        with Image.open(png) as im:
            frame = im.convert('RGBA').copy()
    offset_y = 46 + rise
    GATE_CACHE[rows] = (frame, offset_y)
    return frame, offset_y


# ---------------------------------------------------------------------------
# Background layers: load the already-built final PNGs (never regenerate or
# overwrite them) and reuse build_backgrounds' own pack_scene/scene_frame.
AMBIENT_FX = None


def ambient_fx():
    global AMBIENT_FX
    if AMBIENT_FX is None:
        AMBIENT_FX = {key: [BB.ambient_frame(key, i) for i in range(BB.FRAMES)] for key in BB.FX}
    return AMBIENT_FX


def load_layers(view, scene):
    dest = BGDIR / 'portrait' if view == 'P' else BGDIR
    keys = BB.SCENES[scene]
    f = {}
    for key in keys:
        with Image.open(dest / f'{key}.png') as im:
            f[key] = im.convert('RGBA').copy()
        gp = dest / f'{key}_glow.png'
        if gp.is_file():
            with Image.open(gp) as im:
                f[key + '_glow'] = im.convert('RGBA').copy()
    return f


def storm_grade(im, sky=False):
    """Warm the shadows and preserve pale lightning in the approved storm plate."""
    a = np.array(im, dtype=np.float32) / 255
    rgb = a[..., :3].copy()
    lum = BB.luma(rgb)
    lift = BB.smooth(lum, .02, .34)
    neutral = BB.smooth(lum, .28, .82)
    blend = .34 if sky else .20
    rgb = rgb * (1 - blend) + lum[..., None] * blend
    a[..., 0] = rgb[..., 0] * (1.85 if sky else 1.26) + lift * (.13 if sky else .055)
    a[..., 1] = rgb[..., 1] * (.63 + .34 * neutral if sky else .72 + .20 * neutral)
    a[..., 2] = rgb[..., 2] * (.63 + .26 * neutral if sky else .68 + .22 * neutral)
    return BB.image(a)


def storm_pack(pack, size):
    layers, spill = pack
    # Reveal the distant clouds in the upper opening without lowering or moving
    # tree silhouettes. Attenuate premultiplied glows with the same canopy mask.
    w, h = size
    yy, xx = np.ogrid[:h, :w]
    opening = np.exp(-((xx / w - .51) / .43) ** 4)
    canopy = (1 - BB.smooth(yy / h, .13, .58)) * (.52 + .48 * opening)
    sky, glow = layers[0]
    result = [(storm_grade(sky, sky=True), glow)]
    for i, (im, glow) in enumerate(layers[1:], 1):
        coverage = 1 - canopy * (.87, .72, .62, .38)[i - 1]
        im = im.copy()
        im.putalpha(BB.image(BB.field(im.getchannel('A')) * coverage))
        if glow:
            glow = BB.image(BB.field(glow) * coverage[..., None])
        result.append((im, glow))
    return result, spill


def scene_background(view, scene):
    f = load_layers(view, scene)
    pack = BB.pack_scene(f, scene, CANVAS[view])
    stage3 = scene == 'bonus_stage3'
    if stage3:
        pack = storm_pack(pack, CANVAS[view])
    blank = Image.new('RGBA', CANVAS[view])
    out = BB.scene_frame(pack, ambient_fx(), scene, blank, 1.30, 0, pre=True)
    return storm_grade(out) if stage3 else out


# ---------------------------------------------------------------------------
# Symbols: load only the 128 px finals from art/citadel (read-only), never
# from art/symbols or art/dragonbones (other agents own those).

def _one(pattern, root):
    hits = sorted(root.glob(pattern))
    if not hits:
        raise FileNotFoundError(f'{pattern} not found under {root}')
    return hits[0]


def load_symbols():
    paths = {
        'H1': _one('H1_wise_128.png', CIT),
        'H2': _one('H2*_128.png', PREM),
        'H3': _one('H3*_128.png', PREM),
        'H4': _one('H4*_128.png', PREM),
        'H5': _one('H5*_128.png', PREM),
        'L1': _one('L1*_128.png', SYM),
        'L2': _one('L2*_128.png', SYM),
        'L3': _one('L3*_128.png', SYM),
        'L4': _one('L4*_128.png', SYM),
        'L5': _one('L5*_128.png', SYM),
        'S': _one('S_hexbook_128.png', SYM),
        'T': _one('T_hex_toad_128.png', SYM),
    }
    images = {k: Image.open(p).convert('RGBA') for k, p in paths.items()}
    glow_paths = {
        'S': SYM / 'S_glow_add_256.png',
        'T': SYM / 'T_glow_add_256.png',
        'L1': SYM / 'L1_glow_add_256.png',
        'L2': SYM / 'L2_glow_add_256.png',
        'L3': SYM / 'L3_glow_add_256.png',
        'L4': SYM / 'L4_glow_add_256.png',
        'L5': SYM / 'L5_glow_add_256.png',
    }
    glows = {}
    for k, p in glow_paths.items():
        if p.is_file():
            with Image.open(p) as im:
                glows[k] = im.convert('RGBA').resize((CELL, CELL), L)
    return images, glows


SYMBOLS, SYMBOL_GLOW = load_symbols()
F1_1X = Image.open(UI / 'F1_reel_frame_9slice.png').convert('RGBA')
SLICES = json.loads((UI / 'slices.json').read_text(encoding='utf8'))
F1_INSETS = tuple(SLICES['assets']['F1_reel_frame_9slice']['1x']['insets'])
U1_1X = Image.open(UI / 'U1_panel_9slice.png').convert('RGBA')
U1_INSETS = tuple(SLICES['assets']['U1_panel_9slice']['1x']['insets'])
P1_1X = Image.open(UI / 'P1_royal_hoard_9slice.png').convert('RGBA')
P1_INSETS = tuple(SLICES['assets']['P1_royal_hoard_9slice']['1x']['insets'])
M1_1X = Image.open(UI / 'M1_candle_frame_9slice.png').convert('RGBA')
M1_INSETS = tuple(SLICES['assets']['M1_candle_frame_9slice']['1x']['insets'])
U2_NORMAL = Image.open(UI / 'U2_normal_9slice.png').convert('RGBA')
U2_HOVER = Image.open(UI / 'U2_hover_9slice.png').convert('RGBA')
U2_HOVER_GLOW = Image.open(UI / 'U2_hover_9slice_glow.png').convert('RGBA')
U2_NORMAL_INSETS = tuple(SLICES['assets']['U2_normal_9slice']['1x']['insets'])
U2_HOVER_INSETS = tuple(SLICES['assets']['U2_hover_9slice']['1x']['insets'])
PIP_CHARGED = Image.open(UI / 'M1_pip_charged_large.png').convert('RGBA')
PIP_CHARGED_GLOW = Image.open(UI / 'M1_pip_charged_glow_large.png').convert('RGBA')
PIP_EMPTY = Image.open(UI / 'M1_pip_empty_large.png').convert('RGBA')
WHEEL_ART = Image.open(WHEEL / 'W1_spell_wheel_2x.png').convert('RGBA')
LOGO = Image.open(BRAND / 'wordmark' / 'CROAKMANCER_C_carved_banner_stacked.png').convert('RGBA')
JUDGE_ART = Image.open(CIT / 'board-throne_1.webp').convert('RGBA')
G2_RAINBOW = Image.open(BRAND / 'G2_bigwin_rainbow_9slice.png').convert('RGBA')
G2_RAINBOW_GLOW = Image.open(BRAND / 'G2_bigwin_rainbow_9slice_glow.png').convert('RGBA')
G2_INSETS = tuple(SLICES['assets']['G2_bigwin_rainbow_9slice']['1x']['insets'])


def vfx_frame(stem, index):
    meta = json.loads((VFX / f'{stem}.json').read_text(encoding='utf8'))
    fr = meta['frames'][index]
    atlas = Image.open(VFX / meta['atlases']['color']).convert('RGBA')
    glow_atlas = Image.open(VFX / meta['atlases']['glow']).convert('RGBA')
    box = (fr['x'], fr['y'], fr['x'] + fr['w'], fr['y'] + fr['h'])
    return atlas.crop(box), glow_atlas.crop(box), meta


# ---------------------------------------------------------------------------
# Board content: deterministic symbol layouts (no engine math involved; these
# are display mockups only).

NON_TOAD = ['H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'L5']


def make_base_grid(seed=20260):
    rng = random.Random(seed)
    rows, cols = 5, 6
    cells = [(r, c) for r in range(rows) for c in range(cols)]
    rng.shuffle(cells)
    pool = (['L1', 'L2', 'L3', 'L4', 'L5'] * 4 + ['H1', 'H2', 'H3', 'H4', 'H5'] * 2 + ['S'] * 2)
    rng.shuffle(pool)
    counts = {}
    grid = {}
    i = 0
    for rc in cells:
        tries = 0
        while True:
            sym = pool[(i + tries) % len(pool)]
            cap = 2 if sym == 'S' else 6
            if counts.get(sym, 0) >= cap:
                tries += 1
                continue
            break
        grid[rc] = (sym, None)
        counts[sym] = counts.get(sym, 0) + 1
        i += 1
    return grid


def make_stage3_grid(seed=777):
    rng = random.Random(seed)
    rows, cols = 7, 6
    cells = [(r, c) for r in range(rows) for c in range(cols)]
    rng.shuffle(cells)
    toad_cells = [rc for rc in cells if rc[0] not in (1, 2)][:5]
    remaining = [rc for rc in cells if rc not in toad_cells]
    win_symbol = 'L2'
    win_count = 9
    showcase = [rc for rc in remaining if rc[0] >= 3][:5]
    other_wins = [rc for rc in remaining if rc not in showcase][:win_count - len(showcase)]
    win_cells = showcase + other_wins
    remaining = [rc for rc in remaining if rc not in win_cells]
    grid = {}
    for rc in win_cells:
        grid[rc] = (win_symbol, None)
    pool = ['L1', 'L3', 'L4', 'L5', 'H1', 'H2', 'H3', 'H4', 'H5', 'S']
    counts = {win_symbol: win_count}
    for rc in remaining:
        tries = 0
        while True:
            sym = pool[rng.randrange(len(pool))]
            cap = 3 if sym == 'S' else 7
            if counts.get(sym, 0) >= cap:
                tries += 1
                if tries > 200:
                    sym = 'L1'
                    break
                continue
            break
        grid[rc] = (sym, None)
        counts[sym] = counts.get(sym, 0) + 1
    toad_values = ['x2', 'x5', 'x10', 'x25', 'x100']
    rng.shuffle(toad_values)
    for rc, val in zip(toad_cells, toad_values):
        grid[rc] = ('T', val)
    # Keep the sparkle accents out of rows 1-2, which the big win banner
    # backdrop covers in compose(); a sparkle hidden under the banner would
    # never be seen.
    visible_wins = [c for c in win_cells if c[0] not in (1, 2)]
    sparkle_cells = (visible_wins or win_cells)[:3]
    return grid, win_cells, sparkle_cells, toad_cells


CELL_A = (34, 38, 46, 255)
CELL_B = (39, 36, 51, 255)
CELL_OUTLINE = (81, 61, 49, 255)
WIN_OUTLINE = (255, 211, 107, 255)


def draw_toad_sign(canvas, x, y, label):
    # The sign board sits roughly in the upper-left-of-center third of the
    # 128x128 Hex Toad cell, held above its head with both hands.
    cx, cy = x + 60, y + 31
    f = font(HEAVY, 24 if len(label) > 3 else 28)
    d = ImageDraw.Draw(canvas)
    d.text((cx, cy), label, font=f, fill=(255, 235, 174, 255), anchor='mm',
           stroke_width=1, stroke_fill=(50, 31, 20, 255))


def sparkle_cell(canvas, x, y, frame_index=4):
    color, glow, meta = vfx_frame('X6_win_sparkle_burst', frame_index)
    size = meta['recommendedScale']['frameWidthAt1920x1080']
    color = color.resize((size, size), L)
    glow = glow.resize((size, size), L)
    cx, cy = x + CELL // 2, y + CELL // 2
    px, py = cx - size // 2, cy - size // 2
    region_box = (max(px, 32), max(py, 32), min(px + size, canvas.width - 32), min(py + size, canvas.height - 32))
    if region_box[2] <= region_box[0] or region_box[3] <= region_box[1]:
        return
    sub_x0, sub_y0 = region_box[0] - px, region_box[1] - py
    color_c = color.crop((sub_x0, sub_y0, sub_x0 + (region_box[2] - region_box[0]), sub_y0 + (region_box[3] - region_box[1])))
    glow_c = glow.crop((sub_x0, sub_y0, sub_x0 + (region_box[2] - region_box[0]), sub_y0 + (region_box[3] - region_box[1])))
    region = canvas.crop(region_box)
    region.alpha_composite(color_c)
    blended = additive(region, glow_c, 0.9)
    canvas.paste(blended, region_box[:2])


def render_board(rows, grid, win_cells=(), sparkle_cells=(), stage3=False):
    w, h = 6 * CELL, rows * CELL
    canvas = Image.new('RGBA', (w + 64, h + 64))
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((9, 9, canvas.width - 10, canvas.height - 10), radius=22, fill=(18, 19, 27, 255))
    d.rectangle((27, 27, w + 36, h + 36), fill=(130, 97, 61, 255))
    d.rectangle((29, 29, w + 34, h + 34), fill=(14, 15, 21, 255))
    win_set = set(win_cells)
    slate = ((35, 32, 35, 255), (40, 34, 39, 255)) if stage3 else (CELL_A, CELL_B)
    for iy in range(rows):
        for ix in range(6):
            x, y = 32 + ix * CELL, 32 + iy * CELL
            outline = WIN_OUTLINE if (iy, ix) in win_set else CELL_OUTLINE
            d.rectangle((x, y, x + CELL - 1, y + CELL - 1), fill=slate[(ix + iy) % 2],
                        outline=outline, width=2 if (iy, ix) in win_set else 1)
            key, label = grid[(iy, ix)]
            sym = SYMBOLS[key]
            canvas.alpha_composite(sym, (x, y))
            glow = SYMBOL_GLOW.get(key)
            if glow is not None:
                region = canvas.crop((x, y, x + CELL, y + CELL))
                canvas.paste(additive(region, glow, 0.4), (x, y))
            if key == 'T' and label:
                draw_toad_sign(canvas, x, y, label)
    for (iy, ix) in sparkle_cells:
        sparkle_cell(canvas, 32 + ix * CELL, 32 + iy * CELL)
    framed = nine(F1_1X, canvas.size, F1_INSETS, center_mode='transparent')
    canvas.alpha_composite(framed)
    return canvas


# ---------------------------------------------------------------------------
# HUD chrome: logo, Hex Wheel, Croakus panel, Royal Hoard, Backfire Candles,
# bottom bar. Drawn directly onto the full-canvas UI layer, in both
# orientations, per brief section 12.5.

def panel(size, insets=U1_INSETS, source=U1_1X):
    return nine(source, size, insets, center_mode='stretch')


def candles_row(canvas, x, y, w, charged, pip_h):
    for i in range(9):
        pip = PIP_CHARGED if i < charged else PIP_EMPTY
        scale = pip_h / pip.height
        sized = pip.resize((round(pip.width * scale), pip_h), L)
        ix = round(x + (i + 0.5) * w / 9 - sized.width / 2)
        canvas.alpha_composite(sized, (ix, y))
        if i < charged:
            glow = PIP_CHARGED_GLOW.resize(sized.size, L)
            region = canvas.crop((ix, y, ix + sized.width, y + sized.height))
            canvas.paste(additive(region, glow, 0.5), (ix, y))


def button(canvas, xy, size, label, state='normal', label_size=24, face=HEAD):
    x, y = xy
    w, h = size
    src, insets = (U2_HOVER, U2_HOVER_INSETS) if state == 'hover' else (U2_NORMAL, U2_NORMAL_INSETS)
    base = nine(src, size, insets, center_mode='tile-x')
    canvas.alpha_composite(base, (x, y))
    if state == 'hover':
        glow = nine(U2_HOVER_GLOW, size, insets, center_mode='tile-x')
        region = canvas.crop((x, y, x + w, y + h))
        canvas.paste(additive(region, glow, 0.5), (x, y))
    text(canvas, (x + w // 2, y + h // 2), label, label_size, face=face, fill=GOLD, anchor='mm')


def croakus_panel(canvas, x, y, w, h):
    canvas.alpha_composite(panel((w, h)), (x, y))
    art = contain(JUDGE_ART, (w - 50, h - 110))
    canvas.alpha_composite(art, (x + (w - art.width) // 2, y + 24))
    text(canvas, (x + w // 2, y + h - 53), 'CROAKUS', 28, anchor='mm')
    text(canvas, (x + w // 2, y + h - 24), 'The Judge', 22, face=BODY, anchor='mm')


def royal_hoard_panel(canvas, x, y, w, h, value, portrait=False):
    canvas.alpha_composite(panel((w, h), P1_INSETS, P1_1X), (x, y))
    size = 28 if portrait else 22
    text(canvas, (x + w // 2, y + round(h * .27)), 'Royal Hoard', size + 2, anchor='mm')
    text(canvas, (x + w // 2, y + round(h * .55)), value, 42, face=HEAVY, anchor='mm')
    text(canvas, (x + w // 2, y + round(h * .80)), 'Hex Toads banked', size, face=BODY, anchor='mm')


def candles_panel(canvas, x, y, w, h, charged, portrait=False):
    canvas.alpha_composite(panel((w, h), M1_INSETS, M1_1X), (x, y))
    size = 28 if portrait else 22
    text(canvas, (x + w // 2, y + 27), 'Backfire Candles', size, anchor='mm')
    pip_h = min(64, round((h - 92) * .90), round((w - 36) / 9 * 64 / 40))
    candles_row(canvas, x + 18, y + (h - pip_h) // 2, w - 36, charged, pip_h)
    text(canvas, (x + w // 2, y + h - 25), f'{charged} / 9', size, face=BODY, anchor='mm')


def bottom_bar(canvas, view, bar_y, bar_h):
    w, h = CANVAS[view]
    portrait = view == 'P'
    d = ImageDraw.Draw(canvas)
    d.rectangle((0, bar_y, w - 1, h - 1), fill=(14, 15, 22, 242))
    d.line((0, bar_y, w - 1, bar_y), fill=(121, 98, 64, 255), width=2)
    bh = 90 if portrait else min(78, bar_h - 10)
    by = h - 60 - bh if portrait else bar_y + (bar_h - bh) // 2
    margin = 30 if portrait else 56
    box_w = 158 if portrait else 168
    gap = 12 if portrait else 14
    size = 28 if portrait else 22
    for i, (label, val) in enumerate((('BET', '1.00'), ('BALANCE', '1,000.00'))):
        bx = margin + i * (box_w + gap)
        canvas.alpha_composite(panel((box_w, bh)), (bx, by))
        text(canvas, (bx + box_w // 2, by + bh // 2 - 14), label, size, face=BODY, anchor='mm')
        text(canvas, (bx + box_w // 2, by + bh // 2 + 15), val, size, anchor='mm')
    cast_w = 194 if portrait else 220
    button(canvas, ((w - cast_w) // 2, by), (cast_w, bh), 'CAST', state='hover', label_size=size + 4)
    bw = 188 if portrait else 178
    bx = w - margin - bw
    button(canvas, (bx - gap - bw, by), (bw, bh), 'AUTOPLAY', label_size=size, face=BODY)
    button(canvas, (bx, by), (bw, bh), 'BUY BONUS', label_size=size, face=BODY)


def lightning_accent(canvas, view, cx, top_y, frame_index=34):
    color, glow, meta = vfx_frame('X4_lightning_bolt', frame_index)
    width = 520 if view == 'L' else 430
    scale = width / color.width
    size = (width, round(color.height * scale))
    color = color.resize(size, L)
    glow = glow.resize(size, L)
    px, py = cx - size[0] // 2, top_y
    box = (max(px, 0), max(py, 0), min(px + size[0], canvas.width), min(py + size[1], canvas.height))
    if box[2] <= box[0] or box[3] <= box[1]:
        return
    sx0, sy0 = box[0] - px, box[1] - py
    cc = color.crop((sx0, sy0, sx0 + (box[2] - box[0]), sy0 + (box[3] - box[1])))
    gc = glow.crop((sx0, sy0, sx0 + (box[2] - box[0]), sy0 + (box[3] - box[1])))
    region = canvas.crop(box)
    region.alpha_composite(cc)
    blended = additive(region, gc, 1.1)
    canvas.paste(blended, box[:2])


def bigwin_banner(canvas, backdrop_box, amount, banner_w=600, banner_h=150):
    bx0, by0, bx1, by1 = backdrop_box
    d = ImageDraw.Draw(canvas, 'RGBA')
    d.rounded_rectangle((bx0, by0, bx1, by1), radius=20, fill=(8, 9, 14, 221))
    d.rounded_rectangle((bx0, by0, bx1, by1), radius=20, outline=(201, 168, 96, 180), width=2)
    cx, cy = (bx0 + bx1) // 2, (by0 + by1) // 2
    size = (banner_w, banner_h)
    base = nine(G2_RAINBOW, size, G2_INSETS, center_mode='stretch')
    glow = nine(G2_RAINBOW_GLOW, size, G2_INSETS, center_mode='stretch')
    x, y = cx - size[0] // 2, cy - size[1] // 2
    region_box = (x, y, x + size[0], y + size[1])
    region = canvas.crop(region_box)
    region.alpha_composite(base)
    blended = additive(region, glow, 0.5)
    canvas.paste(blended, region_box[:2])
    text(canvas, (cx, y + size[1] * 0.32), 'CROAKMANCER', 32, face=HEAVY, anchor='mm')
    text(canvas, (cx, y + size[1] * 0.70), amount, 40, face=HEAVY, anchor='mm')


# ---------------------------------------------------------------------------
# Layout constants per scene/orientation.

# Opening top and cell pitch, in pixels.
LAYOUT = {'base': {'L': (258, 128), 'P': (672, 152)},
          'stage3': {'L': (100, 128), 'P': (488, 144)}}
ROWS = {'base': 5, 'stage3': 7}


def compose(scene, view):
    rows = ROWS[scene]
    stage3 = scene == 'stage3'
    cw, ch = CANVAS[view]
    y, cell = LAYOUT[scene][view]
    scale = cell / CELL
    w, h = 6 * cell, rows * cell
    x = (cw - w) // 2
    bg = scene_background(view, 'bonus_stage3' if stage3 else 'base')
    ui = Image.new('RGBA', CANVAS[view])

    if stage3:
        # Sky VFX stays behind the reels and the HUD, not over the candles.
        lightning_accent(bg, view, 1490 if view == 'L' else 822,
                         -68 if view == 'L' else -10, frame_index=30)

    frame, offset_y = render_gate(rows)
    if stage3:
        frame = storm_grade(frame)
    if scale != 1:
        frame = frame.resize(tuple(round(a * scale) for a in frame.size), L)
    safe_composite(ui, frame, (x - round(80 * scale), y - round(offset_y * scale)))

    if stage3:
        grid, win_cells, sparkle_cells, toads = make_stage3_grid()
        assert len(toads) == 5 and all(r not in (1, 2) for r, _ in toads)
        assert len(sparkle_cells) == 3 and all(r >= 3 for r, _ in sparkle_cells)
        board = render_board(rows, grid, win_cells, sparkle_cells, stage3=True)
    else:
        if view == 'L':
            king = contain(JUDGE_ART, (120, 111))
            safe_composite(ui, king, (x + (w - king.width) // 2, y - 23 - king.height))
        board = render_board(rows, make_base_grid())
    if scale != 1:
        board = board.resize(tuple(round(a * scale) for a in board.size), L)
    pad = round(32 * scale)
    safe_composite(ui, board, (x - pad, y - pad))

    if view == 'L':
        logo = contain(LOGO, (420, 190))
        ui.alpha_composite(logo, (36, 20))
        wheel_size = 96 if stage3 else 190
        wheel = WHEEL_ART.resize((wheel_size, wheel_size), L)
        ui.alpha_composite(wheel, ((cw - wheel_size) // 2, 2 if stage3 else 15))
        croakus_panel(ui, 70, y + h // 2 - 215, 330, 430)
        rx = cw - 400
        rh_y = y + (196 if stage3 else 40)
        royal_hoard_panel(ui, rx, rh_y, 330, 208, '212' if stage3 else '0')
        candles_panel(ui, rx, rh_y + 234, 330, 170, 9 if stage3 else 0)
        bar_h = 74 if stage3 else 130
        bottom_bar(ui, view, ch - bar_h, bar_h)
    else:
        logo = contain(LOGO, (388 if stage3 else 430, 190))
        ui.alpha_composite(logo, ((cw - logo.width) // 2, 20))
        header_y = 172 if stage3 else 235
        header_h = 265 if stage3 else 286
        header = panel((666, header_h))
        ui.alpha_composite(header, ((cw - header.width) // 2, header_y))
        judge = contain(JUDGE_ART, (270, header_h - 42))
        ui.alpha_composite(judge, (376 - judge.width // 2, header_y + 8))
        text(ui, (376, header_y + header_h - 23), 'CROAKUS', 28, anchor='mm')
        wheel_size = header_h - 26
        wheel = WHEEL_ART.resize((wheel_size, wheel_size), L)
        ui.alpha_composite(wheel, (700 - wheel_size // 2, header_y + 13))

        strip_y = y + h + pad - 1
        strip_h = 156 if stage3 else 176
        royal_hoard_panel(ui, 55, strip_y, 465, strip_h, '212' if stage3 else '0', portrait=True)
        candles_panel(ui, 536, strip_y, 489, strip_h, 9 if stage3 else 0, portrait=True)
        bottom_bar(ui, view, 1720, 140)

    if stage3:
        # Dim two complete reel rows, leaving all five toads outside the overlay.
        backdrop = (x + 1, y + cell, x + w - 2, y + 3 * cell - 1)
        bigwin_banner(ui, backdrop, '12,480.00', banner_w=600 if view == 'L' else 620)

    return Image.alpha_composite(bg, ui), (x, y, w, h)


def verify(images):
    for name, (im, rect) in images.items():
        view = name[-1]
        scene = 'stage3' if 'stage3' in name else 'base'
        pitch = LAYOUT[scene][view][1]
        assert im.mode == 'RGBA' and im.getchannel('A').getextrema() == (255, 255)
        assert im.size == CANVAS[view]
        x, y, w, h = rect
        assert (w, h) == (6 * pitch, ROWS[scene] * pitch)
        assert 0 <= x < x + w <= im.width and 0 <= y < y + h <= im.height
        assert view != 'L' or pitch == CELL
        print(f'{name}: {im.size}, board {rect}, {pitch}px cells')


def contact_sheet(images):
    gap, height, landscape, portrait = 24, 540, 960, 304
    sheet = Image.new('RGB', (landscape + portrait + gap * 3, height * 2 + gap * 3), '#171319')
    for row, stem in enumerate(('final_base', 'final_bonus_stage3')):
        for x, view in ((gap, 'L'), (landscape + gap * 2, 'P')):
            im = images[f'{stem}_{view}'][0].copy()
            im.thumbnail((landscape, height), L)
            sheet.paste(im, (x, gap + row * (height + gap)))
    sheet.save(OUT / 'contact_sheet.png', compress_level=6)


def main():
    images = {}
    for scene, stem in (('base', 'final_base'), ('stage3', 'final_bonus_stage3')):
        for view in ('L', 'P'):
            images[f'{stem}_{view}'] = compose(scene, view)
    verify(images)
    for name, (im, _) in images.items():
        im.save(OUT / f'{name}.png', compress_level=6)
    contact_sheet(images)


if __name__ == '__main__':
    main()
