#!/usr/bin/env python3
"""
Build CROAKMANCER final logos: lockup (emblem with integrated banner), horizontal variant (emblem left, banner right),
previews (dark/light), tile test, and glow layer. Uses C (Carved Banner) wordmark WITHOUT crest + G1 emblem.

Palette: emerald (#0f5b43, #073326), gold (#f2c862, #d9a648, #a8701f), deep purple (#2d1b4e, #3d2b5f).
Run from art/branding/: python3 logo/build_croakmancer_logo.py
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps
import math

# Paths
here = Path(__file__).resolve().parent.parent
logo_dir = here / "logo"
emblem = Image.open(here / "G1_emblem_2x.png").convert("RGBA")  # 1024x1024 at 2x
emblem_1x = Image.open(here / "G1_emblem.png").convert("RGBA")  # 512x512 at 1x
emblem_glow_2x = Image.open(here / "G1_emblem_glow_2x.png").convert("RGBA")
emblem_glow_1x = Image.open(here / "G1_emblem_glow.png").convert("RGBA")
wordmark_full = Image.open(here / "wordmark" / "CROAKMANCER_C_carved_banner.png").convert("RGBA")

# Crop out the old crest from the wordmark; keep only the banner and text
# The crest is at top (y: ~192-426), banner starts at y: ~380-390
wordmark_c = wordmark_full.crop((0, 380, wordmark_full.width, wordmark_full.height))

# Color palette
DARK_BG = (12, 26, 22, 255)
LIGHT_BG = (238, 227, 199, 255)
EMERALD_DARK = (7, 51, 38, 255)
PURPLE_DEEP = (45, 27, 78, 255)

def scale_image(img, max_width=None, max_height=None):
    """Scale image to fit max dimensions, preserving aspect ratio."""
    if max_width is None and max_height is None:
        return img.copy()
    w, h = img.size
    ratio = min(
        max_width / w if max_width else 9e9,
        max_height / h if max_height else 9e9
    )
    if ratio >= 1:
        return img.copy()
    new_w = max(1, round(w * ratio))
    new_h = max(1, round(h * ratio))
    return img.resize((new_w, new_h), Image.Resampling.LANCZOS)

def trim_alpha(img, pad=24):
    """Crop to alpha bounding box, add padding."""
    alpha = img.getchannel('A').point(lambda a: 255 if a > 8 else 0)
    bbox = alpha.getbbox()
    if not bbox:
        return Image.new('RGBA', (1, 1))
    cropped = img.crop(bbox)
    padded = Image.new('RGBA', (cropped.width + 2*pad, cropped.height + 2*pad))
    padded.alpha_composite(cropped, (pad, pad))
    return padded

def create_dark_bg(w, h):
    """Gradient dark background."""
    bg = Image.new('RGBA', (w, h), DARK_BG)
    draw = ImageDraw.Draw(bg)
    for i in range(0, h, 2):
        shade = (
            12 + i*10//h,
            26 + i*14//h,
            22 + i*10//h,
            255
        )
        draw.line((0, i, w, i), fill=shade)
    return bg

def create_light_bg(w, h):
    """Cream light background."""
    return Image.new('RGBA', (w, h), LIGHT_BG)

def composite_centered(bg, fg):
    """Composite fg centered on bg."""
    x = (bg.width - fg.width) // 2
    y = (bg.height - fg.height) // 2
    bg.alpha_composite(fg, (x, y))
    return bg

# ============================================================================
# 1. VERTICAL LOCKUP: Emblem with integrated banner (ribbon area covered by banner)
# ============================================================================
print("Building vertical lockup with integrated emblem and banner...")

# 2x master: emblem ~512 px, banner overlaid on emblem's ribbon area
emblem_2x_scaled = scale_image(emblem, max_width=512)
banner_2x_scaled = scale_image(wordmark_c, max_height=160)

# Create lockup: emblem as base, banner integrated over its ribbon area
# Emblem ribbon is at bottom; lay banner over it, overlapping slightly
lockup_2x_width = emblem_2x_scaled.width + 60  # Tight margins
lockup_2x_height = emblem_2x_scaled.height + banner_2x_scaled.height - 30  # Overlap 30 px

lockup_2x = Image.new('RGBA', (lockup_2x_width, lockup_2x_height), (0, 0, 0, 0))

# Center emblem at top
em_x = (lockup_2x_width - emblem_2x_scaled.width) // 2
lockup_2x.alpha_composite(emblem_2x_scaled, (em_x, 0))

# Overlay banner on the emblem's ribbon area (bottom part of emblem)
# Banner starts at emblem height - 30 (overlap) to position it over the ribbon
bn_y = emblem_2x_scaled.height - 30
bn_x = (lockup_2x_width - banner_2x_scaled.width) // 2
lockup_2x.alpha_composite(banner_2x_scaled, (bn_x, bn_y))

# Pad to target width (~2048) while preserving aspect
aspect = lockup_2x.height / lockup_2x.width
target_width_2x = 2048
scale_factor = target_width_2x / lockup_2x.width
lockup_2x_final = lockup_2x.resize(
    (target_width_2x, max(1, round(lockup_2x.height * scale_factor))),
    Image.Resampling.LANCZOS
)
lockup_2x_final.save(logo_dir / "CROAKMANCER_logo_2x.png")
print(f"  CROAKMANCER_logo_2x.png: {lockup_2x_final.size}")

# 1x version: downscale
lockup_1x = lockup_2x_final.resize(
    (lockup_2x_final.width // 2, lockup_2x_final.height // 2),
    Image.Resampling.LANCZOS
)
lockup_1x.save(logo_dir / "CROAKMANCER_logo.png")
print(f"  CROAKMANCER_logo.png: {lockup_1x.size}")

# ============================================================================
# 2. HORIZONTAL LOCKUP: Emblem (left) + Banner (right, vertically centered)
# ============================================================================
print("Building horizontal lockup...")

emblem_h_2x = scale_image(emblem, max_height=400)
banner_h_2x = scale_image(wordmark_c, max_height=140)

# Tight gap between emblem and banner
h_gap = 20
h_lockup_width = emblem_h_2x.width + banner_h_2x.width + h_gap + 40
h_lockup_height = max(emblem_h_2x.height, banner_h_2x.height) + 40
h_lockup_2x = Image.new('RGBA', (h_lockup_width, h_lockup_height), (0, 0, 0, 0))

# Emblem on left, vertically centered
em_y = (h_lockup_height - emblem_h_2x.height) // 2
h_lockup_2x.alpha_composite(emblem_h_2x, (20, em_y))

# Banner on right, vertically centered
bn_x = emblem_h_2x.width + 40
bn_y = (h_lockup_height - banner_h_2x.height) // 2
h_lockup_2x.alpha_composite(banner_h_2x, (bn_x, bn_y))

# Scale to target width for HUD (aiming for width ~1024 at game resolution)
h_lockup_2x_final = h_lockup_2x.resize(
    (1024, max(1, round(1024 * h_lockup_2x.height / h_lockup_2x.width))),
    Image.Resampling.LANCZOS
)
h_lockup_2x_final.save(logo_dir / "CROAKMANCER_logo_horizontal_2x.png")
print(f"  CROAKMANCER_logo_horizontal_2x.png: {h_lockup_2x_final.size}")

h_lockup_1x = h_lockup_2x_final.resize(
    (h_lockup_2x_final.width // 2, h_lockup_2x_final.height // 2),
    Image.Resampling.LANCZOS
)
h_lockup_1x.save(logo_dir / "CROAKMANCER_logo_horizontal.png")
print(f"  CROAKMANCER_logo_horizontal.png: {h_lockup_1x.size}")

# ============================================================================
# 3. PREVIEWS: Dark and Light backgrounds
# ============================================================================
print("Building previews...")

# Use 1x master lockup for previews
preview_lockup = lockup_1x.copy()
preview_w = max(1200, preview_lockup.width + 100)
preview_h = preview_lockup.height + 100

# Dark preview
dark_preview_bg = create_dark_bg(preview_w, preview_h)
dark_preview = composite_centered(dark_preview_bg, preview_lockup)
dark_preview.convert('RGB').save(logo_dir / "CROAKMANCER_logo_dark.png")
print(f"  CROAKMANCER_logo_dark.png: {dark_preview.size}")

# Light preview
light_preview_bg = create_light_bg(preview_w, preview_h)
light_preview = composite_centered(light_preview_bg, preview_lockup)
light_preview.convert('RGB').save(logo_dir / "CROAKMANCER_logo_light.png")
print(f"  CROAKMANCER_logo_light.png: {light_preview.size}")

# ============================================================================
# 4. LOBBY TILE TEST: 300x300 and 150x150 checks for legibility
# ============================================================================
print("Building lobby tile...")

# Load hall background (placeholder dark gradient if not found)
hall_path = here.parent / "citadel" / "board-hall-1.webp"
if hall_path.exists():
    try:
        hall = Image.open(hall_path).convert('RGBA')
    except:
        hall = Image.new('RGBA', (300, 300), DARK_BG)
else:
    hall = Image.new('RGBA', (300, 300), DARK_BG)

def make_tile(size=300):
    """Create lobby tile with integrated emblem and banner."""
    # Scaled hall
    if hall.size != (size, size):
        s = max(size / hall.width, size / hall.height)
        t = hall.resize((round(hall.width*s), round(hall.height*s)), Image.Resampling.LANCZOS)
        t = t.crop(((t.width-size)//2, (t.height-size)//2, (t.width-size)//2+size, (t.height-size)//2+size))
    else:
        t = hall.copy()

    # Darken
    t = ImageEnhance.Brightness(t).enhance(0.55)

    # Vignette
    v = Image.new('L', (size, size), 0)
    ImageDraw.Draw(v).ellipse((-size*.2, -size*.25, size*1.2, size*1.05), fill=255)
    v = v.filter(ImageFilter.GaussianBlur(size/8))
    dark = Image.new('RGBA', (size, size), (4, 12, 10, 255))
    t = Image.composite(t, dark, v)

    # Integrated lockup: emblem with banner overlay at this scale
    em = scale_image(emblem_1x, max_width=round(size * 0.5))
    bn = scale_image(wordmark_c, max_height=round(size * 0.25))

    # Compose emblem + banner in temporary image
    lockup_tile = Image.new('RGBA', (round(size * 0.9), round(size * 0.75)), (0, 0, 0, 0))
    em_tile_x = (lockup_tile.width - em.width) // 2
    lockup_tile.alpha_composite(em, (em_tile_x, 0))

    # Banner overlay on emblem's bottom
    bn_tile_y = em.height - round(em.height * 0.15)
    bn_tile_x = (lockup_tile.width - bn.width) // 2
    lockup_tile.alpha_composite(bn, (bn_tile_x, bn_tile_y))

    # Center on tile
    t.alpha_composite(lockup_tile, ((size - lockup_tile.width) // 2, (size - lockup_tile.height) // 2))

    return t

tile_300 = make_tile(300)
tile_300.convert('RGB').save(logo_dir / "CROAKMANCER_tile_300.png")
print(f"  CROAKMANCER_tile_300.png: {tile_300.size}")

tile_150 = make_tile(150)
tile_150.convert('RGB').save(logo_dir / "CROAKMANCER_tile_150.png")
print(f"  CROAKMANCER_tile_150.png: {tile_150.size}")

# ============================================================================
# 5. GLOW LAYER: Emblem glow at multiple scales for effects
# ============================================================================
print("Building glow layer...")

# 2x master glow (emblem + wordmark composition for effects layer)
glow_2x = Image.new('RGBA', (lockup_2x_final.width, lockup_2x_final.height), (0, 0, 0, 0))
emblem_glow_scaled = scale_image(emblem_glow_2x, max_width=512)
em_glow_x = (glow_2x.width - emblem_glow_scaled.width) // 2
glow_2x.alpha_composite(emblem_glow_scaled, (em_glow_x, 20))
glow_2x.save(logo_dir / "CROAKMANCER_logo_glow_2x.png")
print(f"  CROAKMANCER_logo_glow_2x.png: {glow_2x.size}")

# 1x glow
glow_1x = glow_2x.resize(
    (glow_2x.width // 2, glow_2x.height // 2),
    Image.Resampling.LANCZOS
)
glow_1x.save(logo_dir / "CROAKMANCER_logo_glow.png")
print(f"  CROAKMANCER_logo_glow.png: {glow_1x.size}")

# Horizontal glow
h_glow_2x = Image.new('RGBA', (h_lockup_2x_final.width, h_lockup_2x_final.height), (0, 0, 0, 0))
emblem_glow_h = scale_image(emblem_glow_2x, max_height=400)
em_glow_y = (h_glow_2x.height - emblem_glow_h.height) // 2
h_glow_2x.alpha_composite(emblem_glow_h, (20, em_glow_y))
h_glow_2x.save(logo_dir / "CROAKMANCER_logo_horizontal_glow_2x.png")
print(f"  CROAKMANCER_logo_horizontal_glow_2x.png: {h_glow_2x.size}")

h_glow_1x = h_glow_2x.resize(
    (h_glow_2x.width // 2, h_glow_2x.height // 2),
    Image.Resampling.LANCZOS
)
h_glow_1x.save(logo_dir / "CROAKMANCER_logo_horizontal_glow.png")
print(f"  CROAKMANCER_logo_horizontal_glow.png: {h_glow_1x.size}")

# ============================================================================
# 6. LEGIBILITY CHECK: Mark at 150 px width on light background
# ============================================================================
print("Legibility check at 150 px...")

check_lockup = scale_image(lockup_1x, max_width=150)
check_bg = create_light_bg(200, check_lockup.height + 20)
check_bg.alpha_composite(check_lockup, ((200 - check_lockup.width) // 2, 10))
check_bg.convert('RGB').save(logo_dir / "CROAKMANCER_legibility_check_150px.png")
print(f"  CROAKMANCER_legibility_check_150px.png: {check_bg.size}")

print("\n✓ Logo build complete. All variants created with integrated emblem and banner.")
