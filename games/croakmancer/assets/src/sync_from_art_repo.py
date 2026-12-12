#!/usr/bin/env python3
"""Stage approved Croakmancer runtime exports; never modify the art checkout."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image
from throne import throne_atlas
# YAML scalar quoting uses JSON syntax (a YAML 1.2 subset).

GAME = Path(__file__).resolve().parents[2]
RUNTIME = GAME / 'assets/runtime/assets'
REPO = 'hyphaemind/croakmancer'
LEGAL = f'{REPO}:docs/LEGAL_REVIEW.md'
SOUNDS = '''ui_cast_press_v1 sfx_spin_windup_v1 sfx_reel_stop_v1 sfx_hexbook_land_1 sfx_hexbook_land_2 sfx_hexbook_land_3
sfx_tease_riser sfx_win_neutral_soft sting_win_resolve sfx_win_impact sfx_count_tick_v1
sting_hexhour_arrival mus_base_loop mus_bonus_l0 mus_bonus_l3 sting_tier_bighex
sting_tier_megahex sting_tier_epichex sting_tier_croakmancer sting_bigwin_resolve
sfx_count_tick_v2 sfx_flash_shimmer sfx_tease_miss_deflate sfx_symbol_pop_v1 croak_comic_v1 croak_royal
sfx_magic_shockwave sfx_banner_rattle_v1 sfx_books_fly_whoosh sfx_sparkle_burst_v1 sfx_coin_shower_v1
sfx_coin_shower_v2 sfx_coin_shower_v3 sfx_coin_shower_v4 croak_comic_v2 croak_comic_v3 croak_comic_v6
sfx_sparkle_burst_v2 sfx_count_tick_v3'''.split()
# ElevenLabs Eleven Music cues (art/audio/RECIPES.md, "ElevenLabs Music"): base loop, Hex Hour stage layers
# l0-l3 (same key and tempo) and the Hex Hour intro/outro stings. The procedural loops stay as fallback.
ELEVEN_MUSIC = ('mus_base_loop_el', 'mus_bonus_l0_el', 'mus_bonus_l1_el', 'mus_bonus_l2_el', 'mus_bonus_l3_el',
                'sting_hexhour_intro_el', 'sting_hexhour_outro_el')
MUSIC_LICENSE = ('ElevenLabs Music Terms (09 Oct 2026), self-serve Starter plan held by an individual subscriber; '
                 'Indie Game condition (section 4.8: Studio Game exclusion does not apply), 60-day upgrade rule '
                 '(section 4.7) if it stops qualifying; development/demo only, see LEGAL_REVIEW.md section 9')
# Spell effects used on the board (X4 lightning and X6 sparkle are not used by the title).
VFX = ('X1_fireball', 'X2_transmute_wave', 'X3_smoke_ring', 'X5_splash')


def crop_flipbook(meta: dict):
    """Keep only the atlas rows that hold frames (the art exports pad every atlas to a square)."""
    def run(image):
        rows = -(-meta['frameCount'] // meta['columns'])
        return image.crop((0, 0, image.width, rows * meta['frameSize']['height']))
    return run


def clean_cutout(image):
    """Croakus throne cutout: drop the export's stray halo, noise and the rectangular hole in the alpha.

    Keeps the solid silhouette connected to the body, fills its interior and feathers the edge by ~1 px.
    """
    from PIL import ImageChops, ImageDraw, ImageFilter
    image = image.convert('RGBA')
    w, h = image.size
    mask = image.getchannel('A').point(lambda v: 255 if v >= 200 else 0)
    # The halo behind the crest is near-black paint at high alpha: exclude dark pixels from the seed
    # silhouette in the top band only (lower interior darks are cape shadows and come back with the hole fill).
    lit = image.convert('L').point(lambda v: 255 if v >= 48 else 0)
    lit.paste(255, (0, int(h * .22), w, h))
    mask = ImageChops.multiply(mask, lit)
    # Seed the flood fill at the lit pixel that yields the largest component (the throne and king).
    best = None
    for fx in (.4, .5, .6):
        for fy in (.4, .5, .6, .7):
            seed = (int(w * fx), int(h * fy))
            if mask.getpixel(seed) != 255:
                continue
            trial = mask.copy()
            ImageDraw.floodfill(trial, seed, 128)
            area = trial.histogram()[128]
            if best is None or area > best[0]:
                best = (area, trial)
    main = best[1].point(lambda v: 255 if v == 128 else 0).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
    border = Image.new('L', (w + 2, h + 2), 0)
    border.paste(main, (1, 1))
    ImageDraw.floodfill(border, (0, 0), 100)
    outside = border.crop((1, 1, w + 1, h + 1)).point(lambda v: 255 if v == 100 else 0)
    alpha = ImageChops.invert(outside).filter(ImageFilter.GaussianBlur(0.8))
    image.putalpha(alpha)
    box = alpha.point(lambda v: 255 if v > 8 else 0).getbbox()
    return image.crop(box)


THRONE = 'ui/croakus_rig.webp'
TRANSFORMS = {'ui/croakus_stand.webp': clean_cutout, THRONE: throne_atlas}
ROYAL_COURT = {f'{scene}-{orientation}': use for scene, use in (
    ('base', 'Flooded archive'), ('sanctuary', 'Hex Hour sanctuary'), ('omen', 'Toadpocalypse sanctuary grade'),
) for orientation in ('wide', 'tall')}
# New exports not yet approved by the owner ship as `placeholder` (blocks a release package until approved).
FEATURE_BUTTON = 'branding/feature-button.webp'
PENDING = {f'backgrounds/royal-court/{name}{suffix}.webp' for name in ROYAL_COURT for suffix in ('', '-hd')} | {FEATURE_BUTTON, THRONE}


def inventory(repo: Path, throne_only: bool = False):
    plan = []

    def add(src, out, kind, use, recipe='art/prompts.md', origin='ai-generated', duration=None, limits=None):
        plan.append((src, out, kind, use, recipe, origin, duration, limits))

    add('art/_raw/v3b/throne_1.png', THRONE, 'spritesheet', 'Throne character: underpaint, face, chin, crown, clasp and mantle',
        'art/prompts.md + assets/src/throne.py')
    if throne_only:
        return plan

    backgrounds = ['BG1' + s for s in 'abcde'] + ['BG2' + s for s in 'abcde'] + ['BG2-red']
    art_bg = 'art/backgrounds/build_backgrounds.py + art/prompts.md'
    for orientation in ('', 'portrait/'):
        for key in backgrounds:
            for suffix in ('', '_glow') if key != 'BG2e' else ('',):
                ref = f'{orientation}{key}{suffix}'
                add(f'art/backgrounds/{ref}.png', f'backgrounds/{ref}.webp', 'background', 'Hall / Hex Hour parallax plane or additive lighting', art_bg)
    for name, use in ROYAL_COURT.items():
        ref = f'backgrounds/royal-court/{name}.webp'
        add(f'art/{ref}', ref, 'background', use, 'art/backgrounds/royal-court/build_plates.py + plates.json')
        add(f'art/backgrounds/royal-court/hd/{name}-hd.webp', ref.replace('.webp', '-hd.webp'),
            'background', f'{use}, high-resolution grade', 'assets/src/build_court_hd.py + Real-ESRGAN x4plus')
    ambient = json.loads((repo / 'art/ambient/ambient.json').read_text(encoding='utf-8'))
    for item in ambient.values():
        for prop in ('texture', 'glowTexture'):
            if prop in item:
                name = item[prop]
                add('art/ambient/' + name, 'ambient/' + name, 'spritesheet', 'Ambient animated atlas', art_bg, 'original-procedural')
    add('art/ambient/ambient.json', 'ambient/ambient.json', 'spritesheet', 'Atlas geometry and timing', art_bg, 'original-procedural')

    premiums = ['wise', 'ignatia', 'grimsby', 'mossbeard', 'gerald']
    lows = dict(zip(('L1', 'L2', 'L3', 'L4', 'L5', 'S', 'T'), ('crimson_flask', 'eye_flask', 'skull_bottle', 'sealed_scroll', 'spiral_tablet', 'hexbook', 'hex_toad')))
    for idx, name in enumerate(premiums, 1):
        key = f'H{idx}'
        folder = 'art/citadel/wise-production' if idx == 1 else f'art/citadel/premiums/{key}-production'
        for suffix, ending in (('256', ''), ('glow_add_256', '_glow')):
            add(f'{folder}/{key}_{name}_{suffix}.png', f'symbols/{key}{ending}.png', 'symbol', 'Premium reel symbol or win glow')
    for key, name in lows.items():
        for file, ending in ((f'{key}_{name}_256.png', ''), (f'{key}_glow_add_256.png', '_glow')):
            add('art/citadel/symbols/' + file, f'symbols/{key}{ending}.png', 'symbol' if key.startswith('L') else 'special-symbol', 'Reel symbol or win glow', 'art/citadel/symbols/finish_symbols.py + art/prompts.md')
    add('art/citadel/board-throne_1.webp', 'ui/croakus_stand.webp', 'ui', 'Croakus on his throne, standing in the hall (cleaned alpha cutout)',
        'art/prompts.md + assets/src/sync_from_art_repo.py clean_cutout')
    for rows in (3, 5, 6, 7):
        add('art/citadel/board-architecture.js', f'ui/gate-{rows}.svg', 'ui', 'Stone architecture surrounding the reel opening', 'art/citadel/board-architecture.js', 'original-procedural', limits=rows)

    ui = 'art/ui/build_ui.py + art/ui/phase6_painted.py + art/prompts.md'
    names = '''F1_reel_frame_9slice U1_panel_9slice U2_normal_9slice U2_hover_9slice U2_pressed_9slice
P1_royal_hoard_9slice M1_candle_frame_9slice M1_pip_empty_large M1_pip_charged_large M1_pip_charged_glow_large'''.split()
    for name in names:
        add(f'art/ui/{name}.png', f'ui/{name}.png', 'ui', 'Reel or HUD material / state', ui)
    add('art/ui/slices.json', 'ui/slices.json', 'ui', 'UI 9-slice insets', ui, 'original-procedural')
    controls = 'art/ui/build_controls.py + art/_raw/ui3/jobs.json'
    for name in ('C1_cast_crest_2x', 'C1_bezel_ring_2x', 'C1_bezel_slate', 'C1_enamel_disc'):
        add(f'art/ui/{name}.png', f'ui/{name}.png', 'ui', 'Control bar CAST crest, button bezel or enamel (pending owner approval)', controls)
        PENDING.add(f'ui/{name}.png')
    add('art/ui/C1_plinth_slate.png', 'ui/C1_plinth_slate.webp', 'ui', 'Control bar plinth slate from the U1 panel (pending owner approval)', controls)
    PENDING.add('ui/C1_plinth_slate.webp')
    for name in ('W1_spell_wheel_2x.png', 'segment_disc_2x.png', 'pointer_2x.png', 'rim_spokes_hub_2x.png', 'spin.json'):
        add(f'art/ui/W1/{name}', f'ui/W1/{name}', 'ui', 'Hex Wheel art or spin timing', ui, 'original-procedural' if name.endswith('.json') else 'ai-generated')
    for segment in ('fireball', 'swirl', 'toad', 'smoke'):
        add(f'art/ui/W1/flare_{segment}_glow_2x.png', f'ui/W1/flare_{segment}_glow_2x.png', 'ui', 'Hex Wheel landed-segment light', ui, 'original-procedural')
        add(f'art/ui/W1/icon_{segment}_2x.png', f'ui/W1/icon_{segment}_2x.png', 'ui', 'Hex Wheel spell icon (result card, spell slot, help)', ui)
    for stem in VFX:
        meta = json.loads((repo / f'art/vfx/{stem}.json').read_text(encoding='utf-8'))
        add(f'art/vfx/{stem}.json', f'vfx/{stem}.json', 'spritesheet', 'Spell effect flipbook timing and geometry', 'art/vfx/build_vfx.py', 'original-procedural')
        add(f'art/vfx/{stem}_flipbook.png', f'vfx/{stem}.webp', 'spritesheet', 'Spell effect flipbook (used rows only)', 'art/vfx/build_vfx.py', 'original-procedural')
        TRANSFORMS[f'vfx/{stem}.webp'] = crop_flipbook(meta)
    for name in ('B1_bribe_the_king', 'B2_royal_backfire'):
        add(f'art/buy_cards/{name}.png', f'buy_cards/{name}.png', 'ui', 'Buy bonus mode illustration')
    name = 'CROAKMANCER_C_carved_banner_stacked.png'
    add(f'art/branding/wordmark/{name}', 'branding/logo.png', 'logo', 'Approved graphic wordmark', 'art/branding/wordmark/build_wordmarks.mjs + art/APPROVALS.md')
    for name, kind, use in (('royal-wordmark.webp', 'logo', 'Forged title wordmark'), ('royal-monogram.webp', 'ui', 'Forged feature seal monogram')):
        out = f'branding/{name}'
        add(f'art/branding/royal-wordmark/{name}', out, kind, use, 'art/branding/royal-wordmark/source.json')
        PENDING.add(out)
    add(f'art/{FEATURE_BUTTON}', FEATURE_BUTTON, 'ui', 'Feature menu button face', 'art/branding/feature-button.source.json', 'third-party')
    for variant in ('', '_portrait'):
        for suffix in ('', '_glow'):
            name = f'G3_loading{variant}{suffix}'
            add(f'art/branding/{name}.png', f'branding/{name}.webp', 'loading', 'Loading scene plate or additive light', art_bg)
    for tier in ('bronze', 'silver', 'gold', 'rainbow'):
        # 2x exports (256 px tile, insets 112/56/112/50 per art/ui/slices.json): the banner spans up to ~1000 px.
        name = f'G2_bigwin_{tier}_9slice'
        add(f'art/branding/{name}_2x.png', f'branding/{name}.png', 'ui', 'Big-win tier banner (2x nine-slice)', 'art/ui/phase6_painted.py + art/prompts.md')
        add(f'art/branding/{name}_glow_2x.png', f'branding/{name}_glow.png', 'ui', 'Big-win tier banner additive glow (2x nine-slice)',
            'art/ui/phase6_painted.py + art/prompts.md')
    for name in ('coin', 'toad'):
        name = 'G2_bigwin_particle_' + name
        add(f'art/branding/{name}.png', f'branding/{name}.png', 'particle', 'Celebration particle', 'art/ui/phase6_painted.py', 'original-procedural')
    for name in ('sparks', 'stars_glow_add'):
        add(f'art/vfx/particles/{name}.png', f'vfx/particles/{name}.png', 'particle', 'Shared effects particle', 'art/vfx/build_vfx.py', 'original-procedural')
    add('art/branding/G2_bigwin_burst.json', 'branding/G2_bigwin_burst.json', 'spritesheet',
        'Big-win escalating banner choreography: per-tier beat frames, banner pose curve (scale/alpha/flash/sweep) and coin/toad shower particle recipe (positions, velocities, gravity)',
        'art/ui/phase6_painted.py + art/prompts.md', 'original-procedural')
    for name in ('Cinzel[wght].ttf', 'CinzelDecorative-Bold.ttf', 'OFL_cinzel.txt', 'OFL_cinzeldecorative.txt'):
        out = 'Cinzel.ttf' if name == 'Cinzel[wght].ttf' else name
        add(f'art/branding/fonts/{name}', f'fonts/{out}', 'font', 'Display font or its OFL notice', 'Google Fonts / art/branding/fonts', 'third-party')

    audio = {item['name']: item for item in json.loads((repo / 'art/audio/manifest.json').read_text(encoding='utf-8'))['files']}
    for name in SOUNDS:
        item = audio[name]
        ai = 'elevenlabs' in item['source']
        for ext in ('ogg', 'm4a'):
            add(f'art/audio/{ext}/{name}.{ext}', f'audio/{ext}/{name}.{ext}', 'music' if name.startswith('mus_') else 'sfx',
                'Loop or single mapped cue; see art/audio/cues.json', 'art/audio/ai/build_ai.py + art/audio/manifest.json' if ai else 'art/audio/src/build_library.py + art/audio/manifest.json',
                'ai-generated' if ai else 'original-procedural', duration=item['durationS'])
    for name in ELEVEN_MUSIC:
        for ext in ('ogg', 'm4a'):
            add(f'art/audio/{ext}/{name}.{ext}', f'audio/{ext}/{name}.{ext}', 'music',
                'Eleven Music ' + ('Hex Hour intro/outro sting' if name.startswith('sting_') else 'loop (base hall or Hex Hour stage layer)'),
                'art/audio/RECIPES.md (ElevenLabs Music) + art/audio/ai/music/plans + art/audio/ai/jobs.json', 'ai-generated',
                duration=probe_duration(repo / f'art/audio/ogg/{name}.ogg'))
    for part in ('drive', 'contact', 'release'):
        name = f'sfx_seal_{part}_el'
        duration = probe_duration(repo / f'art/audio/ogg/{name}.ogg')
        for ext in ('ogg', 'm4a'):
            add(f'art/audio/{ext}/{name}.{ext}', f'audio/{ext}/{name}.{ext}', 'sfx',
                f'ElevenLabs Royal Seal {part}, private preview only', 'art/audio/ai/royal-seal.json',
                'ai-generated', duration=duration)
    for stage in (1, 2, 3):
        for ext in ('ogg', 'm4a'):
            add(f'art/audio/ogg/mus_bonus_l{stage}.ogg', f'audio/{ext}/mus_bonus_stage{stage}.{ext}', 'music',
                f'Hex Hour stage {stage}: cumulative mix of mus_bonus_l0 through mus_bonus_l{stage}',
                f'art/audio/RECIPES.md; sum art/audio/ogg/mus_bonus_l0..{stage}.ogg in phase via assets/src/sync_from_art_repo.py',
                'original-procedural', duration=64)
    # Big-win roll-up bed: four cumulative stages (big/mega/epic/croakmancer), each the sum of
    # mus_bigwin_l0 through l<stage>, same cumulative-mix technique as the Hex Hour stages above.
    for stage in (0, 1, 2, 3):
        for ext in ('ogg', 'm4a'):
            add(f'art/audio/ogg/mus_bigwin_l{stage}.ogg', f'audio/{ext}/mus_bigwin_stage{stage}.{ext}', 'music',
                f'Big-win roll-up stage {stage}: cumulative mix of mus_bigwin_l0 through mus_bigwin_l{stage}',
                f'art/audio/RECIPES.md; sum art/audio/ogg/mus_bigwin_l0..{stage}.ogg in phase via assets/src/sync_from_art_repo.py',
                'original-procedural', duration=7.7333)
    for name, (duration, use, _) in LOCAL_SFX.items():
        for ext in ('ogg', 'm4a'):
            add('art/audio/cues.json', f'audio/{ext}/{name}.{ext}', 'sfx', use,
                'stake-slot-studio:games/croakmancer/assets/src/sync_from_art_repo.py', 'original-procedural', duration=duration)
    return plan


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)], text=True)
    return round(float(out.strip()), 3)


# Original, deterministic one-shots for public builds. Frequencies are in Hz; time is in seconds.
LOCAL_SFX = {
    'sfx_tumble_tick': (.075, 'Neutral paying-cell tick', '0.18*(sin(2*PI*540*t)+0.35*sin(2*PI*1703*t))*exp(-94*t)'),
    'sfx_hexbook_drop': (.24, 'Pitched tumble Hexbook landing', '0.20*(sin(2*PI*293.665*t)+0.28*sin(2*PI*587.33*t))*exp(-21*t)'),
    'sfx_court_clack': (.13, 'Dry stone and wood stop; reels, controls and wheel detent', '.24*min(1,700*t)*(sin(2*PI*133*t)*exp(-47*t)+.55*sin(2*PI*523*t)*exp(-96*t)+.22*sin(2*PI*1667*t)*exp(-140*t))'),
    'sfx_court_sweep': (.28, 'Air and paper sweep; cast windup, Hexbook opening and plate flight', '.29*sin(PI*t/.28)^2*(.55*sin(2*PI*(92*t+330*t*t))+.34*sin(2*PI*(244*t+1500*t*t))*sin(2*PI*187*t)+.32*sin(2*PI*(1530*t+3249*t*t))*sin(2*PI*643*t))'),
    'sfx_court_fizzle': (.32, 'Descending puff for a dud or a near miss', '.24*min(1,80*t)*exp(-14*t)*(sin(2*PI*(102*t+34*(1-exp(-10*t))))+.30*sin(2*PI*680*t)*sin(2*PI*1127*t))'),
    'sfx_court_chime': (.31, 'Keyed magic shimmer for transmute, candles and paying cells', '.17*min(1,170*t)*exp(-16*t)*(sin(2*PI*587.33*t)+.62*sin(2*PI*880*t)+.36*sin(2*PI*1174.66*t)*cos(2*PI*9*t))'),
    'sfx_court_croak': (.24, 'Low resonant frog croak for hops and the King', '.24*sin(PI*t/.24)^2*(.72*sin(2*PI*(101*t+9*sin(PI*t/.24)))+.26*sin(2*PI*(203*t+13*sin(PI*t/.24))))*(.6+.4*sin(2*PI*28*t))'),
    'sfx_court_impact': (.34, 'Low impact for Fireball, stage transitions and big wins', '.30*min(1,330*t)*(sin(2*PI*(56*t+3*(1-exp(-48*t))))*exp(-15*t)+.55*sin(2*PI*382*t)*exp(-44*t)+.32*sin(2*PI*2131*t)*sin(2*PI*147*t)*exp(-75*t))'),
    'sfx_seal_drive': (.64, 'Royal Seal moving: granite rasp, iron teeth and bronze flex',
        'sin(PI*t/.64)^1.25*(.12*sin(2*PI*(57*t+18*t*t))+.095*sin(2*PI*(154*t+132*t*t))*sin(2*PI*23*t)+.14*sin(2*PI*(712*t+886*t*t))*sin(2*PI*137*t)*sin(2*PI*337*t)+.08*exp(-52*mod(t,.087))*sin(2*PI*1157*t))'),
    'sfx_seal_contact': (.58, 'Royal Seal contact: sharp iron transient, low body and settling stone',
        'min(1,1200*t)*(.48*sin(2*PI*(55*t+1.6*(1-exp(-28*t))))*exp(-9*t)+.19*sin(2*PI*173*t)*exp(-19*t)+.10*sin(2*PI*459*t)*exp(-13*t)+.21*sin(2*PI*1747*t)*sin(2*PI*391*t)*exp(-90*t)+.10*sin(2*PI*682*t)*sin(2*PI*(211*t+1830*t*t))*exp(-13*t))'),
    'sfx_seal_release': (.38, 'Royal Seal release: iron latch then an air and grit tail',
        'min(1,750*t)*(.12*(sin(2*PI*755*t)+.67*sin(2*PI*1283*t))*exp(-40*t)+.22*sin(PI*t/.38)^2*sin(2*PI*(341*t+2100*t*t))*sin(2*PI*159*t)*sin(2*PI*433*t))'),
    'sting_seal_arrival': (1.32, 'Sanctuary reveal: three keyed D-A-D horns over a short breath',
        '.51*min(1,30*t)*exp(-2.6*t)*min(1,12*(1.32-t))*(.22*sin(2*PI*146.832*t)+.12*sin(2*PI*293.665*t)+.06*sin(2*PI*587.33*t))+.27*gte(t,.15)*min(1,19*max(0,t-.15))*exp(-3.2*max(0,t-.15))*min(1,12*(1.32-t))*(.65*sin(2*PI*220*t)+.27*sin(2*PI*440*t)+.12*sin(2*PI*660*t))+.29*gte(t,.33)*min(1,13*max(0,t-.33))*exp(-3.7*max(0,t-.33))*min(1,12*(1.32-t))*(.66*sin(2*PI*293.665*t)+.36*sin(2*PI*587.33*t)+.13*sin(2*PI*880.995*t))'),
    'sfx_rollup_metal': (.062, 'Win roll-up: short struck bronze with a dry high edge',
        '.32*min(1,1600*t)*exp(-79*t)*(sin(2*PI*587.33*t)+.31*sin(2*PI*1174.66*t)+.25*sin(2*PI*2483*t)*exp(-84*t))'),
}


def render_audio(repo: Path, destination: Path) -> bytes:
    stem = destination.stem
    if stem.startswith('mus_bonus_stage') or stem.startswith('mus_bigwin_stage'):
        prefix = 'mus_bonus_l' if stem.startswith('mus_bonus_stage') else 'mus_bigwin_l'
        n = int(stem.rsplit('stage', 1)[1]) + 1
        inputs = [arg for i in range(n) for arg in ('-i', str(repo / f'art/audio/ogg/{prefix}{i}.ogg'))]
        duration = 64 if prefix == 'mus_bonus_l' else 7.7333
        inputs += ['-filter_complex', f'amix=inputs={n}:normalize=0,atrim=duration={duration}']
    else:
        duration, _, wave = LOCAL_SFX[stem]
        inputs = ['-f', 'lavfi', '-i', f"aevalsrc='{wave}':s=48000:d={duration}"]
    codec = ['-c:a', 'libvorbis', '-q:a', '4'] if destination.suffix == '.ogg' else ['-c:a', 'aac', '-b:a', '128k']
    with TemporaryDirectory(dir=os.getenv('STUDIO_SCRATCH')) as tmp:
        out = Path(tmp) / destination.name
        subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', *inputs, '-map_metadata', '-1', '-fflags', '+bitexact',
                        '-flags:a', '+bitexact', *codec, str(out)], check=True)
        return out.read_bytes()


GATE = """const fs=require('fs'), vm=require('vm'); let svg;
const e={style:{setProperty(){}},set innerHTML(x){svg=x}};
vm.runInNewContext(fs.readFileSync(process.argv[1],'utf8')+`\\nbuildGate('a',${Number(process.argv[2])});`,
{document:{querySelector(){return e}}});
process.stdout.write(svg+'\\n');"""


def stage(repo: Path, check: bool, court_hd_only: bool = False, seal_foley_only: bool = False, throne_only: bool = False) -> None:
    plan = inventory(repo, throne_only)
    if court_hd_only:
        plan = [item for item in plan if item[1].startswith('backgrounds/royal-court/') and item[1].endswith('-hd.webp')]
    if seal_foley_only:
        plan = [item for item in plan if Path(item[1]).stem.startswith('sfx_seal_') and Path(item[1]).stem.endswith('_el')]
    partial = court_hd_only or seal_foley_only or throne_only
    missing = sorted({src for src, *_ in plan if not (repo / src).is_file()})
    if missing:
        raise SystemExit('Missing art sources: ' + ', '.join(missing))
    entries = []
    payloads = {}
    for src, out, kind, use, recipe, origin, duration, limits in plan:
        original, destination = repo / src, RUNTIME / out
        content = original.read_bytes()
        resolution = f'{duration}s' if duration is not None else 'metadata'
        if destination.stem.startswith(('mus_bonus_stage', 'mus_bigwin_stage')) or destination.stem in LOCAL_SFX:
            content = render_audio(repo, destination)
        elif destination.suffix == '.svg':
            content = subprocess.check_output(['node', '-e', GATE, str(original), str(limits)])
            resolution = f'896x{limits * 128 + (64 if limits == 7 else 183) + 52}'
        elif original.suffix in ('.png', '.webp'):
            with Image.open(original) as image:
                metadata = {k: v for k, v in image.info.items() if k in ('icc_profile', 'exif', 'xmp') and v}
                transform = TRANSFORMS.get(out)
                if transform:
                    image = transform(image)
                resolution = f'{image.width}x{image.height}'
                if original.suffix != destination.suffix or transform:
                    from io import BytesIO
                    buffer = BytesIO()
                    image.save(buffer, 'WEBP', quality=89, method=5, exact=True, **metadata)
                    content = buffer.getvalue()
        elif src == 'art/ambient/ambient.json':
            metadata = json.loads(content)
            for item in metadata.values():
                item.pop('scale2x', None)
            content = (json.dumps(metadata, indent=2) + '\n').encode('utf-8')
        elif kind == 'font':
            resolution = 'font notice' if original.suffix == '.txt' else 'TrueType'
        supplied_button = out == FEATURE_BUTTON
        restricted = supplied_button or (kind in ('sfx', 'music') and origin == 'ai-generated')
        eleven_music = destination.stem in ELEVEN_MUSIC
        license_id = ('Owner-supplied; distribution clearance not recorded' if supplied_button else
                      MUSIC_LICENSE if eleven_music else 'ElevenLabs paid plan, see LEGAL_REVIEW.md' if restricted else
                      'OFL-1.1' if kind == 'font' else 'Meshy paid plan, see LEGAL_REVIEW.md' if origin == 'ai-generated' else 'studio-proprietary')
        art_note = ('art/ASSET_INDEX.md + art/APPROVALS.md' if kind not in ('sfx', 'music') else
                    'art/audio/RECIPES.md + art/audio/ai/jobs.json' if eleven_music else 'art/audio/cues.json')
        entries.append(dict(file=destination.relative_to(GAME).as_posix(), type=kind, resolution=resolution, use=use,
                            source=origin, generator=f'{REPO}:{recipe}; export {src}',
                            author='Owner-supplied artwork' if supplied_button else 'Cinzel font authors (see OFL notices)' if kind == 'font' else 'Hyphaemind / Croakmancer',
                            license=license_id, commercial_use=not restricted,
                            evidence=f'{REPO}:{art_note}; {LEGAL}' if origin == 'ai-generated' else f'{REPO}:{src}',
                            optimization='atlas' if kind == 'spritesheet' and destination.suffix != '.json' else 'optimized',
                            status='placeholder' if out in PENDING else 'final', title_specific=kind != 'font', sha256=hashlib.sha256(content).hexdigest()))
        payloads[destination] = content
    manifest = GAME / 'assets/manifest.yaml'
    head = ('# Approved runtime exports. Generated by assets/src/sync_from_art_repo.py.\n'
            '# ElevenLabs entries are development/demo-only; no real-money clearance is asserted.\n'
            'schema_version: 1\ngame: croakmancer\nshipped_dirs: [assets/runtime]\nassets:\n')
    blocks: dict[str, str] = {}
    if partial:
        # Preserve the unrelated runtime and manifest entries on a scoped sync.
        import re
        head, *old = re.split(r'(?=^  - file: )', manifest.read_text(encoding='utf-8'), flags=re.M)
        blocks = {json.loads(block.splitlines()[0].removeprefix('  - file: ')): block for block in old}
    for entry in entries:
        block = []
        for i, (key, value) in enumerate(entry.items()):
            block.append(f'{"  - " if i == 0 else "    "}{key}: {json.dumps(value)}')
        blocks[entry['file']] = '\n'.join(block) + '\n'
    order = blocks if throne_only else sorted(blocks)
    expected = (head + ''.join(blocks[name] for name in order)).encode('utf-8')
    if throne_only:
        if check:
            if manifest.read_text(encoding='utf-8') != expected.decode() or (RUNTIME / THRONE).read_bytes() != payloads[RUNTIME / THRONE]:
                raise SystemExit('Croakus atlas or manifest differs from the throne master')
        else:
            (RUNTIME / THRONE).write_bytes(payloads[RUNTIME / THRONE])
            manifest.write_bytes(expected)
        print(f'{"Verified" if check else "Staged"} {THRONE}')
        return
    if partial:
        development_file = GAME / 'assets/src/dev_audio.json'
        dev_audio = set(json.loads(development_file.read_bytes()))
        dev_audio.update(Path(e['file']).stem for e in entries if not e['commercial_use'])
        development_names = (json.dumps(sorted(dev_audio), indent=2) + '\n').encode('utf-8')
        if check:
            if manifest.read_bytes() != expected or any(not p.is_file() or p.read_bytes() != b for p, b in payloads.items()) or development_file.read_bytes() != development_names:
                raise SystemExit('Scoped runtime assets, private audio list or manifest differ from art exports')
        else:
            for path, content in payloads.items():
                path.write_bytes(content)
            manifest.write_bytes(expected)
            if seal_foley_only:
                development_file.write_bytes(development_names)
        group = 'Royal Seal private audio exports' if seal_foley_only else 'Royal Court HD plates'
        print(f'{"Verified" if check else "Staged"} {len(payloads)} {group}')
        return

    dev_audio = sorted(Path(e['file']).stem for e in entries if e['type'] in ('sfx', 'music') and not e['commercial_use'])
    development_names = json.dumps(sorted(set(dev_audio)), indent=2) + '\n'
    development_file = GAME / 'assets/src/dev_audio.json'
    extra = {p for p in RUNTIME.rglob('*') if p.is_file()} - payloads.keys()
    if extra:
        raise SystemExit('Unmanaged files (move/remove explicitly): ' + ', '.join(str(p) for p in sorted(extra)))
    if check:
        wrong = [str(p) for p, content in payloads.items() if not p.is_file() or p.read_bytes() != content]
        if not manifest.is_file() or manifest.read_bytes() != expected:
            wrong.append(str(manifest))
        if not development_file.is_file() or development_file.read_bytes() != development_names.encode('utf-8'):
            wrong.append(str(development_file))
        if wrong:
            raise SystemExit('Runtime sync drift: ' + ', '.join(wrong))
    else:
        for p, content in payloads.items():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(content)
        manifest.write_bytes(expected)
        development_file.write_bytes(development_names.encode('utf-8'))
    print(f'{"Verified" if check else "Staged"} {len(entries)} runtime files ({sum(map(len, payloads.values())):,} bytes); '
          f'{len(dev_audio)} development-only audio exports.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path(os.getenv('CROAKMANCER_ART_REPO', GAME.parents[1])))
    parser.add_argument('--check', action='store_true', help='Verify emitted bytes and complete manifest without writing')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--throne-only', action='store_true', help='Stage or verify only the Croakus animation atlas')
    group.add_argument('--court-hd-only', action='store_true', help='Stage or verify only the high-resolution court plates')
    group.add_argument('--seal-foley-only', action='store_true', help='Stage or verify only the private Royal Seal foley')
    args = parser.parse_args()
    stage(args.source.resolve(), args.check, args.court_hd_only, args.seal_foley_only, args.throne_only)
