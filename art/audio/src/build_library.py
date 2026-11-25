"""
Croakmancer audio library builder.
Deterministic, from-scratch synthesis only (see kit.py docstring) -- run this
single script to regenerate every WAV/OGG/M4A/sprite/manifest/recipe file
under art/audio/ byte-for-byte identically every time (same seeded RNG calls
in the same order -> identical floating point results -> identical PCM).

Usage:
    python build_library.py            # builds everything
    python build_library.py --wav-only # skip ffmpeg encode/sprite (fast iter)
"""
import os
import sys
import json
import wave
import zlib
import argparse
import subprocess
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit

SR = 48000
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
WAV_DIR = os.path.join(ROOT, 'wav')
OGG_DIR = os.path.join(ROOT, 'ogg')
M4A_DIR = os.path.join(ROOT, 'm4a')
SPRITE_DIR = os.path.join(ROOT, 'sprite')
QA_DIR = os.path.join(ROOT, '_qa')
FFMPEG = os.environ.get('FFMPEG_BIN', 'ffmpeg')
FFPROBE = os.environ.get('FFPROBE_BIN', 'ffprobe')

for d in (WAV_DIR, OGG_DIR, M4A_DIR, SPRITE_DIR, QA_DIR):
    os.makedirs(d, exist_ok=True)

RECIPES = []       # list of dict(name, recipe, seed)
MANIFEST_FILES = []  # list of dict matching the mixer schema


def seed_for(name, variant=0, extra=0):
    h = zlib.crc32(f"croakmancer|{name}|{variant}|{extra}".encode('utf-8'))
    return int(h) & 0x7FFFFFFF


def nf(note, octave):
    return kit.note_freq(note, octave)


def chord(names, octave):
    return [nf(n, octave) for n in names]


# --------------------------------------------------------------------------
# WAV IO (stdlib `wave` only)
# --------------------------------------------------------------------------
def write_wav(path, stereo, sr=SR, bitdepth=24):
    stereo = np.clip(stereo, -1.0, 1.0)
    if stereo.ndim == 1:
        stereo = np.stack([stereo, stereo], axis=-1)
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(2)
        wf.setframerate(sr)
        if bitdepth == 16:
            wf.setsampwidth(2)
            data = np.round(stereo * 32767.0).astype('<i2')
            wf.writeframes(data.tobytes())
        else:
            wf.setsampwidth(3)
            ints = np.clip(np.round(stereo * 8388607.0), -8388608, 8388607).astype(np.int32)
            flat = ints.reshape(-1)
            lo = (flat & 0xFF).astype(np.uint8)
            mid = ((flat >> 8) & 0xFF).astype(np.uint8)
            hi = ((flat >> 16) & 0xFF).astype(np.uint8)
            inter = np.empty((len(flat), 3), dtype=np.uint8)
            inter[:, 0] = lo; inter[:, 1] = mid; inter[:, 2] = hi
            wf.writeframes(inter.tobytes())


# --------------------------------------------------------------------------
# Finalize helpers
# --------------------------------------------------------------------------
def finalize_oneshot(x, peak_db=-3.0, fin_ms=2.0, fout_ms=4.0):
    if x.ndim == 1:
        x = kit.mono_to_stereo(x, width=0.2)
    x = kit.trim_leading_silence(x, thresh_db=-50.0, max_trim_ms=2.0)
    x = kit.soft_clip(x, drive=1.15)
    x = kit.fade_io(x, fin_ms=fin_ms, fout_ms=fout_ms)
    x = kit.normalize_peak(x, peak_db)
    return x


def finalize_loop(x, peak_db=-3.0):
    if x.ndim == 1:
        x = kit.mono_to_stereo(x, width=0.15)
    x = kit.soft_clip(x, drive=1.15)
    x = kit.normalize_peak(x, peak_db)
    return x


def mix_layers(dur_s, layers, pans=None):
    """layers: list of (mono_array, start_s, gain). Returns stereo buffer sized
    to cover dur_s plus the longest tail."""
    end_s = dur_s
    for sig, start, gain in layers:
        end_s = max(end_s, start + len(sig) / SR)
    buf = kit.new_stereo(end_s + 0.02)
    for i, (sig, start, gain) in enumerate(layers):
        pan = 0.0 if pans is None else pans[i % len(pans)]
        st = kit.mono_to_stereo(sig, pan=pan, width=0.25)
        kit.place(buf, st, start, gain=gain)
    return buf


# ==========================================================================
# SFX / STING BUILDERS
# ==========================================================================

def build_ui_cast_press(variant):
    seed = seed_for('ui_cast_press', variant)
    rng = kit.rng_for(seed)
    click = kit.crack_transient(0.012, seed, hp=2800)
    thunk = kit.sub_boom(nf('D', 3) * (1 + rng.uniform(-0.02, 0.02)), 0.05, seed + 1)
    thunk = kit.lowpass(thunk, 900, tail=0, circular=True)[:len(thunk)]
    buf = mix_layers(0.05, [(click, 0.0, 0.9), (thunk, 0.001, 0.7)])
    return finalize_oneshot(buf, -5.0, 1.0, 6.0), seed, \
        "click transient (0-12ms highpassed crack) + felt thunk body (sub-boom low-passed ~900Hz, D3)"


def build_sfx_spin_windup(variant):
    seed = seed_for('sfx_spin_windup', variant)
    rng = kit.rng_for(seed)
    dur = 0.25
    wh = kit.whoosh(dur, seed, f_start=350 + variant * 20, f_end=2400, hp=140, accel=0.65)
    t, n = kit.t_axis(dur)
    glide = np.sin(2 * np.pi * np.cumsum(nf('D', 3) * (1 + 1.6 * t / dur)) / SR) * 0.18
    env = kit.adsr(n, a=0.02, d=0.05, s=0.8, r=0.08, hold=dur * 0.4)
    mono = wh * kit.adsr(n, a=0.01, d=0.02, s=0.9, r=0.1, hold=dur * 0.5) + glide * env
    return finalize_oneshot(mono, -8.0, 1.0, 6.0), seed, \
        "rising filtered-noise whoosh (sweep 350->2400Hz) + quiet D3 pitch glide for magical colour"


def build_sfx_spin_loop():
    seed = seed_for('sfx_spin_loop', 0)
    dur = 1.25  # exactly 2 beats @ 96 BPM
    n = kit.n_samples(dur)
    rng = kit.rng_for(seed)
    # rattle: periodic click train, period 0.125s (10 ticks/loop) so it tiles exactly
    tick_period_n = n // 10
    rattle = np.zeros(n)
    base_click = kit.crack_transient(tick_period_n / SR, seed + 1, hp=1200)
    for k in range(10):
        start = k * tick_period_n
        rattle[start:start + len(base_click)] += base_click * (0.7 + 0.3 * np.sin(k))
    rattle = kit.lowpass(rattle, 2600, order=1, tail=0, circular=True)[:n]
    # magical whoosh bed: circular bandpass noise with a 1-cycle-per-loop swell (periodic)
    noise = kit.white(n, rng)
    bed = kit.bandpass(noise, 1400, 1.6, tail=0, circular=True)[:n]
    t = np.arange(n) / SR
    swell = 0.55 + 0.45 * np.sin(2 * np.pi * (1.0 / dur) * t - np.pi / 2)  # 1 cycle exactly
    bed *= swell
    low_rumble = kit.lowpass(kit.white(n, kit.rng_for(seed + 2)), 220, tail=0, circular=True)[:n] * 0.3
    mono = rattle * 0.55 + bed * 0.5 + low_rumble
    mono = kit.lowpass(mono, 3200, tail=0, circular=True)[:n]
    stereo = kit.mono_to_stereo(mono, width=0.3)
    # circular reverb keeps the loop perfectly seamless
    wet = kit.reverb(mono, seed + 3, wet=0.2, dur_s=dur, decay_tau=0.3, circular=True)
    stereo = stereo + wet
    return finalize_loop(stereo, -8.0), seed, \
        ("seamless 1.25s (2 beats @96 BPM) loop built entirely with circular FFT filtering so every " +
         "layer tiles exactly: periodic 10-tick rattle (lowpass 2.6kHz), bandpass magical-whoosh noise " +
         "bed with a 1-cycle amplitude swell, sub rumble, circular reverb")


def build_sfx_reel_stop(variant):
    seed = seed_for('sfx_reel_stop', variant)
    crack = kit.crack_transient(0.02, seed, hp=1500)
    thunk = kit.sub_boom(nf('D', 2) * (1 + variant * 0.01), 0.22, seed + 1)
    wood = kit.noise_burst(0.08, seed + 2, lp=2600, hp=500, env_tau=0.02)
    tail = kit.reverb(thunk, seed + 3, wet=0.18, dur_s=0.3, decay_tau=0.12, circular=False)
    buf = mix_layers(0.35, [(crack, 0.0, 1.0), (wood, 0.0, 0.5), (thunk, 0.002, 0.8)])
    n = min(len(buf), len(tail))
    buf[:n] += tail[:n] * 0.9
    return finalize_oneshot(buf, -5.0, 1.0, 8.0), seed, \
        "stone crack transient + wood crack burst + low D2 thunk body + short room reverb tail (~350ms)"


def build_sfx_symbol_land(variant):
    seed = seed_for('sfx_symbol_land', variant)
    mono = kit.dust_puff(0.2, seed)
    return finalize_oneshot(mono, -11.0, 1.0, 10.0), seed, \
        "soft low-passed dust puff, ADSR shaped (~200ms)"


def build_hexbook_land(level):
    # level 1/2/3 escalating
    seed = seed_for('sfx_hexbook_land', level)
    layers = []
    pizz = kit.pluck_karplus(nf('D', 4), 0.5, seed, damping=0.4, brightness=0.7)
    bell = kit.bell_hit(nf('D', 5), 0.8, seed + 1)
    layers.append((pizz, 0.0, 0.9))
    layers.append((bell, 0.0, 0.6))
    dur = 0.6
    desc = "pizzicato pluck (D4, Karplus-Strong) + bell partial hit (D5) on D"
    if level >= 2:
        ch = kit.choir_aah(chord(['F', 'A', 'C'], 4), 1.0, seed + 2, voices=4, attack=0.05)
        layers.append((ch, 0.0, 0.55))
        dur = 0.95
        desc += "; + choir chord on F"
    if level >= 3:
        br = kit.brass_hit(chord(['A', 'C', 'E'], 3), 1.1, seed + 3, attack=0.015)
        layers.append((br, 0.0, 0.7))
        dur = 1.3
        desc += "; + brass chord on A"
    buf = mix_layers(dur, layers)
    peak = -7.0 + level * 1.2
    return finalize_oneshot(buf, peak, 1.0, 20.0), seed, f"escalating stinger level {level}: " + desc


def build_sfx_tease_riser():
    seed = seed_for('sfx_tease_riser', 0)
    total = 2.15  # 1.75s rise + 0.4s tail, peak at 1.75s
    rise = 1.75
    n = kit.n_samples(total)
    t = np.arange(n) / SR
    # crescendo envelope: slow exponential rise to 1.75s then decay over 0.4s
    env = np.where(t <= rise, (t / rise) ** 1.6, np.exp(-(t - rise) / 0.14))
    strings = kit.strings_pad(chord(['D', 'F', 'A'], 3), total, seed, voices=6, attack=0.6, release=0.3)
    tremolo = 0.75 + 0.25 * np.sin(2 * np.pi * 8.0 * t)
    strings = strings[:n] * tremolo[:len(strings)]
    choir = kit.choir_aah(chord(['D', 'F', 'A'], 4), total, seed + 1, voices=5, attack=0.9, release=0.25)
    noise = kit.white(n, kit.rng_for(seed + 2))
    cutoff_env = 300 + 7000 * np.clip(t / rise, 0, 1) ** 1.3
    noise = kit.sweep_filter(noise, SR, cutoff_env, 'lowpass')
    mono = (strings[:n] * 0.55 + choir[:n] * 0.5 + noise[:n] * 0.35) * env
    return finalize_oneshot(mono, -6.0, 2.0, 30.0), seed, \
        ("string tremolo crescendo + choir swell + rising low-pass-swept noise, exact 1.75s rise " +
         "(peak) + 0.4s release tail = 2.15s total, chord D minor i")


def build_sfx_heartbeat(variant):
    seed = seed_for('sfx_heartbeat', variant)
    lub = kit.sub_boom(nf('D', 1) * 1.05, 0.16, seed)
    dub = kit.sub_boom(nf('D', 1), 0.16, seed + 1) * 0.85
    buf = mix_layers(0.45, [(lub, 0.0, 1.0), (dub, 0.19, 1.0)])
    return finalize_oneshot(buf, -8.0, 1.0, 20.0), seed, \
        "lub-dub: two low sub-boom thumps (D1-ish) ~190ms apart, ~450ms total"


def build_sfx_hexbook_trigger_impact():
    seed = seed_for('sfx_hexbook_trigger_impact', 0)
    total = 2.5
    crack = kit.crack_transient(0.03, seed, hp=1000)
    boom = kit.sub_boom(nf('D', 1), 1.4, seed + 1)
    choir = kit.choir_aah(chord(['D', 'F', 'A'], 3) + [nf('D', 4)], 2.0, seed + 2, voices=6, attack=0.02, release=1.2)
    debris = kit.noise_burst(1.8, seed + 3, lp=5000, hp=1500, env_tau=0.5)
    rng = kit.rng_for(seed + 4)
    shimmer_layers = []
    for i in range(6):
        t0 = rng.uniform(0.1, 1.8)
        bh = kit.bell_hit(nf('D', 5) * (1 + rng.uniform(-0.02, 0.05)), 0.9, seed + 10 + i)
        shimmer_layers.append((bh, t0, 0.3))
    layers = [(crack, 0.0, 1.0), (boom, 0.0, 1.0), (choir, 0.0, 0.6), (debris, 0.02, 0.35)] + shimmer_layers
    buf = mix_layers(total, layers)
    tail = kit.reverb(boom, seed + 5, wet=0.3, dur_s=1.8, decay_tau=0.6)
    n = min(len(buf), len(tail))
    buf[:n] += tail[:n] * 0.8
    return finalize_oneshot(buf, -3.0, 2.0, 60.0), seed, \
        ("crack transient + sub boom (D1) + choir hit chord (Dm) + noise debris + 6 randomized bell " +
         "shimmer hits scattered across a 1.8s tail, ~2.5s total")


def build_sfx_magic_shockwave():
    seed = seed_for('sfx_magic_shockwave', 0)
    dur = 1.0
    n = kit.n_samples(dur)
    t = np.arange(n) / SR
    noise = kit.white(n, kit.rng_for(seed))
    ripple = 1200 + 2200 * (0.5 + 0.5 * np.sin(2 * np.pi * 2.2 * t)) * np.exp(-t * 0.6)
    mono = kit.sweep_filter(noise, SR, ripple, 'lowpass')
    env = kit.adsr(n, a=0.01, d=0.3, s=0.25, r=0.4, hold=0.1)
    mono = mono * env
    rng = kit.rng_for(seed + 1)
    for i in range(4):
        t0 = rng.uniform(0.05, 0.6)
        bh = kit.bell_hit(nf('A', 5), 0.5, seed + 2 + i)
        start = kit.n_samples(t0)
        end = min(n, start + len(bh))
        mono[start:end] += bh[:end - start] * 0.25
    return finalize_oneshot(mono, -7.0, 1.0, 25.0), seed, \
        "rippling band-swept noise (sine-modulated lowpass cutoff) + 4 scattered bell shimmer accents, ~1s"


def build_sfx_hexbook_teeth_snap(variant):
    seed = seed_for('sfx_hexbook_teeth_snap', variant)
    snap1 = kit.crack_transient(0.015, seed, hp=900)
    snap2 = kit.crack_transient(0.02, seed + 1, hp=600) * 0.7
    wet = kit.noise_burst(0.06, seed + 2, lp=1800, hp=300, env_tau=0.02)
    buf = mix_layers(0.18, [(snap1, 0.0, 1.0), (snap2, 0.03, 0.8), (wet, 0.01, 0.5)])
    return finalize_oneshot(buf, -6.0, 1.0, 12.0), seed, \
        "two quick bony-crack transients (upper/lower jaw) + short wet-noise burst, ~180ms"


def build_croak_comic(variant):
    seed = seed_for('croak_comic', variant)
    freq = 150 + variant * 12
    mono = kit.croak_voice(freq, 0.32 + variant * 0.01, seed, tremolo_hz=22, formant=550)
    return finalize_oneshot(mono, -8.0, 1.0, 20.0), seed, \
        f"surprised comic croak: pulse-train vocal sac ({freq:.0f}Hz) through a {550}Hz formant, fast tremolo"


def build_sfx_tease_miss_deflate():
    seed = seed_for('sfx_tease_miss_deflate', 0)
    dur = 1.0
    n = kit.n_samples(dur)
    t = np.arange(n) / SR
    f0 = nf('D', 3)
    f_env = f0 * (1 - 0.5 * (t / dur))
    phase = 2 * np.pi * np.cumsum(f_env) / SR
    tone = sum((1.0 / k) * np.sin(k * phase) for k in (1, 2, 3)) * (2 / np.pi)
    env = kit.adsr(n, a=0.04, d=0.2, s=0.4, r=0.6, hold=0.1)
    rng = kit.rng_for(seed)
    breath = kit.white(n, rng) * 0.05
    mono = (tone + breath) * env
    mono = kit.lowpass(mono, 2200, tail=0, circular=True)[:n]
    return finalize_oneshot(mono, -8.0, 2.0, 30.0), seed, \
        "descending brass glissando (D3 sliding down a 4th) with breath noise, soft deflating release, ~1s"


def build_sfx_books_windup():
    seed = seed_for('sfx_books_windup', 0)
    dur = 0.4
    n = kit.n_samples(dur)
    rng = kit.rng_for(seed)
    t = np.arange(n) / SR
    rattle = kit.white(n, rng)
    rattle = kit.bandpass(rattle, 3200, 2.0, tail=0, circular=True)[:n]
    flutter = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 24 * t))
    rattle *= (0.5 + 0.5 * flutter)
    inhale = kit.white(n, kit.rng_for(seed + 1))
    cutoff = 400 + 2600 * (t / dur)
    inhale = kit.sweep_filter(inhale, SR, cutoff, 'lowpass')
    env = kit.adsr(n, a=0.02, d=0.1, s=0.6, r=0.1, hold=0.15)
    mono = (rattle * 0.6 + inhale * 0.5) * env
    return finalize_oneshot(mono, -9.0, 1.0, 10.0), seed, \
        "page-rattle noise gated at 24Hz flutter + rising filtered inhale noise, ~0.4s"


def build_sfx_books_fly_whoosh():
    seed = seed_for('sfx_books_fly_whoosh', 0)
    dur = 0.7
    layers = []
    pans = [-0.6, -0.2, 0.2, 0.6]
    for i in range(4):
        start = i * 0.06
        d = dur - start - i * 0.03
        wh = kit.whoosh(max(0.15, d), seed + i, f_start=2000 - i * 150, f_end=600 - i * 40,
                         hp=200, accel=1.4 + i * 0.2)
        layers.append((wh, start, 0.8 - i * 0.08))
    buf = mix_layers(dur, layers, pans=pans)
    return finalize_oneshot(buf, -5.0, 1.0, 15.0), seed, \
        "four whooshes staggered 60ms apart, panned L->R, each accelerating and converging toward the impact, ~0.7s"


def build_sfx_books_collide_impact():
    seed = seed_for('sfx_books_collide_impact', 0)
    total = 3.0
    crack = kit.crack_transient(0.03, seed, hp=1200)
    boom = kit.sub_boom(nf('D', 1) * 0.95, 1.8, seed + 1)
    choir = kit.choir_aah(chord(['D', 'F', 'A'], 3) + chord(['D'], 4), 2.2, seed + 2, voices=7, attack=0.01, release=1.6)
    glass = kit.noise_burst(2.2, seed + 3, lp=9000, hp=3000, env_tau=0.7)
    rng = kit.rng_for(seed + 4)
    shimmer = []
    for i in range(10):
        t0 = rng.uniform(0.05, 2.5)
        bh = kit.bell_hit(nf('A', 5) * (1 + rng.uniform(-0.03, 0.06)), 1.1, seed + 20 + i)
        shimmer.append((bh, t0, 0.28))
    layers = [(crack, 0.0, 1.0), (boom, 0.0, 1.0), (choir, 0.0, 0.65), (glass, 0.02, 0.3)] + shimmer
    buf = mix_layers(total, layers)
    tail = kit.reverb(boom, seed + 5, wet=0.32, dur_s=2.0, decay_tau=0.75)
    n = min(len(buf), len(tail))
    buf[:n] += tail[:n] * 0.85
    return finalize_oneshot(buf, -2.5, 2.0, 80.0), seed, \
        ("biggest impact: crack + deep sub boom (D1) + big choir hit + glass-shimmer noise + 10 scattered " +
         "bell hits across a long reverb tail, ~3s")


def build_sfx_flash_shimmer():
    seed = seed_for('sfx_flash_shimmer', 0)
    dur = 1.5
    n = kit.n_samples(dur)
    rng = kit.rng_for(seed)
    layers = []
    for i, note in enumerate(['D', 'F', 'A', 'D']):
        t0 = i * 0.08
        bh = kit.bell_hit(nf(note, 5 if i < 3 else 6), 1.2, seed + i)
        layers.append((bh, t0, 0.5))
    sparkle_noise = kit.white(n, rng)
    cutoff = 5000 + 4000 * np.exp(-np.arange(n) / SR / 0.3)
    sparkle_noise = kit.sweep_filter(sparkle_noise, SR, cutoff, 'lowpass')
    sparkle_noise = kit.highpass(sparkle_noise, 3500, tail=0, circular=True)[:n]
    env = kit.adsr(n, a=0.005, d=0.4, s=0.1, r=0.8, hold=0.1)
    buf = mix_layers(dur, layers)
    sp_st = kit.mono_to_stereo(sparkle_noise * env, width=0.4)
    kit.place(buf, sp_st, 0.0, gain=0.4)
    return finalize_oneshot(buf, -8.0, 2.0, 40.0), seed, \
        "bell-partial arpeggio (D-F-A-D) + high-passed sparkle noise swell with decaying cutoff, ~1.5s"


def build_sfx_swoop_whoosh():
    seed = seed_for('sfx_swoop_whoosh', 0)
    dur = 1.1
    n = kit.n_samples(dur)
    rng = kit.rng_for(seed)
    noise = kit.white(n, rng)
    t = np.arange(n) / SR
    cutoff = 3500 * np.exp(-((t - dur * 0.45) ** 2) / (2 * (dur * 0.22) ** 2)) + 250
    mono = kit.sweep_filter(noise, SR, cutoff, 'lowpass')
    mono = kit.highpass(mono, 100, tail=0, circular=True)[:n]
    env = kit.adsr(n, a=0.15, d=0.3, s=0.5, r=0.4, hold=0.1)
    mono *= env
    pan = np.clip((t - dur / 2) / (dur / 2) * 1.2, -1, 1)
    l_gain = np.sqrt(0.5 * (1 - pan)); r_gain = np.sqrt(0.5 * (1 + pan))
    stereo = np.stack([mono * l_gain, mono * r_gain], axis=-1)
    return finalize_oneshot(stereo, -7.0, 2.0, 40.0), seed, \
        "long camera-swoop whoosh: gaussian bandpass-sweep noise panned L->R over 1.1s"


def build_sting_hexhour_arrival():
    seed = seed_for('sting_hexhour_arrival', 0)
    total = 3.0
    brass1 = kit.brass_hit(chord(['D', 'F', 'A'], 3), 0.9, seed, attack=0.015, release=0.5)
    brass2 = kit.brass_hit(chord(['D', 'F', 'A'], 3) + [nf('D', 4)], 1.8, seed + 1, attack=0.02, release=1.1)
    choir = kit.choir_aah(chord(['D', 'F', 'A'], 4), 2.6, seed + 2, voices=6, attack=0.25, release=1.0)
    timp = kit.timpani_hit(nf('D', 2), 1.2, seed + 3)
    layers = [(timp, 0.0, 0.8), (brass1, 0.0, 0.9), (brass2, 0.42, 0.85), (choir, 0.42, 0.6)]
    buf = mix_layers(total, layers)
    tail = kit.reverb(np.concatenate([brass1, brass2]), seed + 4, wet=0.26, dur_s=1.6, decay_tau=0.55)
    n = min(len(buf), len(tail))
    buf[:n] += tail[:n] * 0.6
    return finalize_oneshot(buf, -4.0, 3.0, 80.0), seed, \
        "brass fanfare (two hits, D minor i, on the beat) + sustained choir + timpani downbeat, ~3s"


def build_amb_swamp_frogs():
    seed = seed_for('amb_swamp_frogs', 0)
    loop_dur = 16.0
    cf = 0.6
    total = loop_dur + cf
    n_total = kit.n_samples(total)
    n_loop = kit.n_samples(loop_dur)
    rng = kit.rng_for(seed)
    # water bed: circular-safe bandpass noise, periodic over n_total via plain fft (not circular at n_loop,
    # but since we fold n_total->n_loop afterward, imperfection at the very seam is corrected by the fold).
    water = kit.white(n_total, rng)
    water = kit.lowpass(water, 900, tail=0, circular=True)[:n_total]
    water = kit.bandpass(water, 500, 0.8, tail=0, circular=True)[:n_total] * 0.5 + water * 0.5
    crickets = np.zeros(n_total)
    n_cricket_voices = 5
    for v in range(n_cricket_voices):
        f = 3800 + v * 420 + rng.uniform(-80, 80)
        chirp_rate = 7.5 + v * 0.6
        t = np.arange(n_total) / SR
        gate = (np.sin(2 * np.pi * chirp_rate * t + v) > 0.6).astype(float)
        gate = kit.lowpass(gate, 40, tail=0, circular=True)[:n_total]
        tone = np.sin(2 * np.pi * f * t)
        crickets += tone * gate * (0.06 / n_cricket_voices ** 0.5)
    frogs = np.zeros(n_total)
    n_frog_hits = int(loop_dur * 1.6)
    for i in range(n_frog_hits):
        t0 = rng.uniform(0.1, loop_dur - 0.2)
        dur = rng.uniform(0.25, 0.5)
        freq = rng.uniform(90, 170)
        ribbit = rng.random() < 0.35
        cr = kit.croak_voice(freq, dur, seed + 100 + i, ribbit=ribbit, formant=rng.uniform(420, 600))
        start = kit.n_samples(t0)
        end = min(n_total, start + len(cr))
        frogs[start:end] += cr[:end - start] * rng.uniform(0.18, 0.4)
    mono = water * 0.45 + crickets * 1.4 + frogs
    mono = kit.lowpass(mono, 7000, tail=0, circular=True)[:n_total]
    stereo = kit.mono_to_stereo(mono, width=0.5)
    folded = kit.seamless_fold(stereo, n_loop, kit.n_samples(cf))
    return finalize_loop(folded, -16.0), seed, \
        ("16s seamless swamp ambience: bandpassed water-noise bed, 5 cricket voices (gated tones at " +
         "distinct chirp rates), ~26 scattered frog croaks/ribbits at randomized pitch/formant, folded " +
         "at the loop point via crossfade so the seam is inaudible")


def build_sfx_symbol_pop(variant):
    seed = seed_for('sfx_symbol_pop', variant)
    freq = nf('D', 5) * (2 ** (variant * 2 / 12))
    pluck = kit.pluck_karplus(freq, 0.25, seed, damping=0.3, brightness=0.8)
    blip = kit.brass_hit([freq * 0.5], 0.15, seed + 1, attack=0.004, release=0.1)
    buf = mix_layers(0.25, [(pluck, 0.0, 0.8), (blip, 0.0, 0.5)])
    return finalize_oneshot(buf, -8.0, 1.0, 15.0), seed, \
        f"bright Karplus-Strong pluck pop + short brass blip, pitch escalates per symbol (variant {variant}), ~250ms"


def build_sfx_win_impact():
    seed = seed_for('sfx_win_impact', 0)
    total = 1.8
    crack = kit.crack_transient(0.025, seed, hp=1100)
    timp = kit.timpani_hit(nf('D', 2), 1.2, seed + 1)
    brass = kit.brass_hit(chord(['D', 'F', 'A'], 3), 1.0, seed + 2, attack=0.01, release=0.5)
    rng = kit.rng_for(seed + 3)
    sparkle = []
    for i in range(4):
        t0 = rng.uniform(0.05, 1.3)
        bh = kit.bell_hit(nf('A', 5), 0.7, seed + 10 + i)
        sparkle.append((bh, t0, 0.3))
    layers = [(crack, 0.0, 1.0), (timp, 0.0, 0.9), (brass, 0.0, 0.85)] + sparkle
    buf = mix_layers(total, layers)
    return finalize_oneshot(buf, -3.5, 2.0, 60.0), seed, \
        "crack transient + timpani (D2) + brass stab chord (D minor) + 4 scattered bell sparkle accents, ~1.8s"


def build_sfx_sparkle_burst(variant):
    seed = seed_for('sfx_sparkle_burst', variant)
    dur = 1.0
    rng = kit.rng_for(seed)
    layers = []
    for i in range(6):
        t0 = 0.0 if i == 0 else rng.uniform(0.02, 0.6)
        note = rng.choice(['D', 'F', 'A', 'C'])
        bh = kit.bell_hit(nf(note, rng.choice([5, 6])), 0.6, seed + i)
        layers.append((bh, t0, 0.35))
    buf = mix_layers(dur, layers)
    return finalize_oneshot(buf, -10.0, 1.0, 30.0), seed, \
        "six randomized bell-partial hits (D minor scale tones) scattered over ~1s"


def build_sfx_count_tick(variant):
    seed = seed_for('sfx_count_tick', variant)
    freq = nf('D', 6) * (2 ** (variant * 2 / 12))
    mono = kit.coin_tick(freq, 0.08, seed)
    return finalize_oneshot(mono, -9.0, 1.0, 6.0), seed, \
        f"two-partial metallic coin tick, pitched D-major-scale step {variant}, ~80ms"


def build_sting_win_resolve():
    seed = seed_for('sting_win_resolve', 0)
    total = 2.5
    brass = kit.brass_hit(chord(['D', 'F#', 'A'], 3) + [nf('D', 4)], 2.0, seed, attack=0.012, release=1.2)
    choir = kit.choir_aah(chord(['D', 'F#', 'A'], 4), 2.3, seed + 1, voices=6, attack=0.08, release=1.4)
    strings = kit.strings_pad(chord(['D', 'F#', 'A'], 3), 2.3, seed + 2, voices=6, attack=0.05, release=1.3)
    timp = kit.timpani_hit(nf('D', 2), 1.0, seed + 3)
    layers = [(timp, 0.0, 0.7), (brass, 0.0, 0.85), (choir, 0.0, 0.6), (strings, 0.0, 0.55)]
    buf = mix_layers(total, layers)
    tail = kit.reverb(np.concatenate([brass]), seed + 4, wet=0.3, dur_s=1.8, decay_tau=0.6)
    n = min(len(buf), len(tail))
    buf[:n] += tail[:n] * 0.7
    return finalize_oneshot(buf, -3.0, 2.0, 100.0), seed, \
        "D MAJOR resolving chord: brass + choir + strings + timpani hit together, long reverb tail, ~2.5s"


def build_croak_royal():
    seed = seed_for('croak_royal', 0)
    mono = kit.croak_voice(72.0, 0.6, seed, tremolo_hz=9, formant=380, ribbit=False)
    return finalize_oneshot(mono, -6.0, 1.0, 40.0), seed, \
        "one dignified low croak (72Hz vocal sac, slow tremolo, low 380Hz formant), ~0.6s"


TIER_BPM = 3600.0 / 29.0  # 124.1379...
TIER_BEAT = 60.0 / TIER_BPM


def build_sting_tier(level, name):
    seed = seed_for(name, 0)
    beat = TIER_BEAT
    total = 1.8 + (level - 1) * 0.18
    strings = kit.strings_pad(chord(['D', 'F', 'A'], 3), total - 0.1, seed, voices=6, attack=0.02, release=total * 0.4)
    brass = kit.brass_hit(chord(['D', 'F', 'A'], 3) + [nf('D', 4)], beat * 2, seed + 1, attack=0.012, release=0.6)
    layers = [(strings, 0.0, 0.55), (brass, 0.0, 0.8)]
    desc = "brass hit + string pad (D minor i)"
    if level >= 2:
        choir = kit.choir_aah(chord(['D', 'F', 'A'], 4), total - 0.2, seed + 2, voices=5, attack=0.05, release=total * 0.35)
        layers.append((choir, 0.0, 0.55))
        desc += "; + choir"
    if level >= 3:
        drum = kit.war_drum_hit(nf('D', 2), beat * 2, seed + 3)
        layers.append((drum, 0.0, 0.8))
        drum2 = kit.war_drum_hit(nf('D', 2) * 1.12, beat, seed + 4)
        layers.append((drum2, beat, 0.6))
        desc += "; + war drums"
    if level >= 4:
        timp = kit.timpani_hit(nf('D', 1), beat * 3, seed + 5)
        layers.append((timp, 0.0, 0.9))
        cymbal = kit.noise_burst(total * 0.8, seed + 6, lp=11000, hp=3500, env_tau=total * 0.3)
        layers.append((cymbal, 0.0, 0.45))
        rng = kit.rng_for(seed + 7)
        for i in range(3):
            cr = kit.croak_voice(100 + i * 25, 0.3, seed + 50 + i, tremolo_hz=18)
            layers.append((cr, 0.05 * i, 0.3))
        desc += "; + full orchestra tutti + cymbal crash + 3-voice croak chorus"
    buf = mix_layers(total, layers)
    tail = kit.reverb(brass, seed + 8, wet=0.22 + level * 0.03, dur_s=1.2, decay_tau=0.4)
    n = min(len(buf), len(tail))
    buf[:n] += tail[:n] * 0.7
    peak = -7.0 + level * 1.1
    return finalize_oneshot(buf, peak, 2.0, 60.0), seed, \
        f"tier {level}/4 escalating stinger @ {TIER_BPM:.3f} BPM: " + desc


def build_sfx_banner_rattle(variant):
    seed = seed_for('sfx_banner_rattle', variant)
    dur = 0.35 + variant * 0.03
    rng = kit.rng_for(seed)
    n = kit.n_samples(dur)
    t = np.arange(n) / SR
    noise = kit.white(n, rng)
    noise = kit.bandpass(noise, 2000 + variant * 150, 1.4, tail=0, circular=True)[:n]
    flap = 0.5 + 0.5 * np.sin(2 * np.pi * (10 + variant * 2) * t)
    env = kit.adsr(n, a=0.02, d=dur * 0.3, s=0.4, r=dur * 0.4)
    mono = noise * flap * env
    return finalize_oneshot(mono, -11.0, 1.0, 15.0), seed, \
        f"fabric/metal rattle: bandpassed noise gated at ~{10+variant*2}Hz flap rate, ~{dur*1000:.0f}ms"


def build_sfx_coin_shower(variant):
    seed = seed_for('sfx_coin_shower', variant)
    dur = 0.9
    rng = kit.rng_for(seed)
    layers = []
    n_coins = 22 + variant * 4
    for i in range(n_coins):
        t0 = (i / n_coins) * dur * rng.uniform(0.85, 1.0)
        freq = nf('D', 6) * (2 ** (rng.uniform(-2, 7) / 12))
        ct = kit.coin_tick(freq, 0.07, seed + i)
        layers.append((ct, t0, rng.uniform(0.25, 0.5)))
    buf = mix_layers(dur, layers)
    return finalize_oneshot(buf, -8.0, 1.0, 40.0), seed, \
        f"{n_coins} coin-tick hits scattered across ~0.9s with randomized D-major-scale pitches"


def build_sfx_confetti_pop(variant):
    seed = seed_for('sfx_confetti_pop', variant)
    pop = kit.crack_transient(0.01, seed, hp=2200)
    paper = kit.noise_burst(0.1, seed + 1, lp=5000, hp=1500, env_tau=0.03)
    sparkle = kit.bell_hit(nf('A', 6), 0.3, seed + 2)
    buf = mix_layers(0.3, [(pop, 0.0, 1.0), (paper, 0.0, 0.5), (sparkle, 0.0, 0.25)])
    return finalize_oneshot(buf, -10.0, 1.0, 20.0), seed, \
        "crack transient + brief paper-noise burst + tiny high bell sparkle, ~250ms"


def build_croak_chorus():
    seed = seed_for('croak_chorus', 0)
    dur = 1.5
    rng = kit.rng_for(seed)
    layers = []
    for i in range(9):
        t0 = rng.uniform(0, 0.9)
        freq = rng.uniform(85, 200)
        ribbit = rng.random() < 0.4
        cr = kit.croak_voice(freq, rng.uniform(0.25, 0.45), seed + i, ribbit=ribbit, formant=rng.uniform(400, 620))
        layers.append((cr, t0, rng.uniform(0.35, 0.6)))
    buf = mix_layers(dur, layers)
    return finalize_oneshot(buf, -7.0, 1.0, 40.0), seed, \
        "nine overlapping comic frog croaks/ribbits at scattered pitches and times, ~1.5s"


def build_sting_bigwin_resolve():
    seed = seed_for('sting_bigwin_resolve', 0)
    total = 3.0
    brass = kit.brass_hit(chord(['D', 'F#', 'A'], 3) + chord(['D'], 4), 2.4, seed, attack=0.01, release=1.5, brightness=18)
    choir = kit.choir_aah(chord(['D', 'F#', 'A'], 4) + [nf('E', 5)], 2.7, seed + 1, voices=7, attack=0.03, release=1.8)
    strings = kit.strings_pad(chord(['D', 'F#', 'A'], 3), 2.7, seed + 2, voices=7, attack=0.02, release=1.7)
    timp = kit.timpani_hit(nf('D', 1), 1.4, seed + 3)
    drum = kit.war_drum_hit(nf('D', 2), 1.0, seed + 4)
    cymbal = kit.noise_burst(2.0, seed + 5, lp=12000, hp=4000, env_tau=0.8)
    layers = [(timp, 0.0, 0.85), (drum, 0.0, 0.6), (brass, 0.0, 0.9), (choir, 0.0, 0.65),
              (strings, 0.0, 0.5), (cymbal, 0.0, 0.4)]
    buf = mix_layers(total, layers)
    tail = kit.reverb(brass, seed + 6, wet=0.34, dur_s=2.2, decay_tau=0.8)
    n = min(len(buf), len(tail))
    buf[:n] += tail[:n] * 0.75
    return finalize_oneshot(buf, -2.0, 2.0, 120.0), seed, \
        ("full-orchestra D MAJOR resolve: brass + choir + strings + timpani + war drum + cymbal, big reverb " +
         "tail, ~3s; doubles as the skippable big-win end sting")


def build_sfx_win_neutral_soft():
    seed = seed_for('sfx_win_neutral_soft', 0)
    dur = 0.5
    n = kit.n_samples(dur)
    t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * nf('A', 4) * t) * 0.6 + np.sin(2 * np.pi * nf('D', 4) * t) * 0.25
    env = kit.adsr(n, a=0.02, d=0.12, s=0.3, r=0.25, hold=0.05)
    mono = tone * env
    mono = kit.lowpass(mono, 2500, tail=0, circular=True)[:n]
    return finalize_oneshot(mono, -12.0, 2.0, 20.0), seed, \
        "plain two-note soft tone (A4+D4, no chord/fanfare), short and understated so it never reads as a celebration, ~0.5s"


# ==========================================================================
# MUSIC
# ==========================================================================

def lute_arp_pattern(chord_notes, n_notes, note_dur, seed, octave_shift=0):
    """Return list of (freq, rel_time) 8th-note style arpeggio over n_notes."""
    out = []
    for i in range(n_notes):
        f = chord_notes[i % len(chord_notes)] * (2 ** (octave_shift / 12.0 * 12))
        out.append((f, i * note_dur))
    return out


def build_mus_base_loop():
    seed = seed_for('mus_base_loop', 0)
    bpm = 96.0
    beat = 60.0 / bpm
    bar = beat * 4
    bars = 24
    loop_dur = bar * bars  # 60.0s
    cf = 1.2
    total = loop_dur + cf
    n_total = kit.n_samples(total)

    progression = (['i'] * 6 + ['VI'] * 6 + ['VII'] * 6 + ['i'] * 6)
    chords = {
        'i': chord(['D', 'F', 'A'], 3), 'VI': chord(['Bb', 'D', 'F'], 2),
        'VII': chord(['C', 'E', 'G'], 3),
    }
    mono = np.zeros(n_total)

    # hurdy-gurdy drone, root D sustained for whole loop (periodic-safe via circular filters already inside)
    drone_dur = total
    drone = kit.hurdy_gurdy_drone(nf('D', 2), drone_dur, seed, buzz_amount=0.22)
    mono[:len(drone)] += drone * 0.28

    # strings pad per chord section (6 bars each)
    rng = kit.rng_for(seed + 1)
    for i, name in enumerate(progression):
        t0 = i * bar
        if t0 >= total:
            break
        dur = min(bar * 6, total - t0) if i % 6 == 0 else 0
        if i % 6 != 0:
            continue
        pad = kit.strings_pad(chords[name], min(bar * 6 + 0.6, total - t0), seed + 2 + i,
                               voices=5, attack=0.8, release=0.8)
        start = kit.n_samples(t0)
        end = min(n_total, start + len(pad))
        mono[start:end] += pad[:end - start] * 0.22

    # lute arpeggio: 8th notes through the whole progression
    note_dur = beat / 2
    idx = 0
    t_cursor = 0.0
    while t_cursor < total - note_dur:
        bar_idx = int(t_cursor // bar)
        chord_name = progression[bar_idx % len(progression)] if bar_idx < len(progression) else 'i'
        notes = chords[chord_name]
        f = notes[idx % len(notes)] * 2  # one octave up for lute register
        pl = kit.pluck_karplus(f, note_dur * 1.8, seed + 1000 + idx, damping=0.45, brightness=0.55)
        start = kit.n_samples(t_cursor)
        end = min(n_total, start + len(pl))
        mono[start:end] += pl[:end - start] * 0.1
        t_cursor += note_dur
        idx += 1

    # light war drum on beats 1 & 3 of every bar
    n_bars_total = int(total // bar) + 1
    for b in range(n_bars_total):
        for beat_off in (0, 2):
            t0 = b * bar + beat_off * beat
            if t0 >= total - 0.05:
                continue
            d = kit.war_drum_hit(nf('D', 2), 0.3, seed + 2000 + b * 2 + beat_off)
            start = kit.n_samples(t0)
            end = min(n_total, start + len(d))
            mono[start:end] += d[:end - start] * 0.12

    # occasional brass phrase every 8 bars
    for b in range(0, n_bars_total, 8):
        t0 = b * bar + beat * 0.5
        if t0 >= total - 1.0:
            continue
        bar_idx = min(b, len(progression) - 1)
        notes = chords[progression[bar_idx]]
        ph = kit.brass_hit(notes, beat * 2.2, seed + 3000 + b, attack=0.06, release=0.8)
        start = kit.n_samples(t0)
        end = min(n_total, start + len(ph))
        mono[start:end] += ph[:end - start] * 0.14

    mono = kit.lowpass(mono, 9000, tail=0, circular=True)[:n_total]
    mono = kit.soft_clip(mono, 1.1)
    stereo = kit.mono_to_stereo(mono, width=0.4)
    wet = kit.reverb(mono, seed + 9, wet=0.22, dur_s=min(2.0, total), decay_tau=0.6, circular=False)
    n = min(len(stereo), len(wet))
    combo = stereo.copy()
    combo[:n] += wet[:n]
    n_loop = kit.n_samples(loop_dur)
    folded = kit.seamless_fold(combo, n_loop, kit.n_samples(cf))
    return folded, seed, loop_dur, bpm, 4, bars, \
        ("96 BPM 4/4, 24 bars (6 bars each: i-VI-VII-i), D Dorian. Layers: hurdy-gurdy drone (D2, bowed " +
         "saw + buzz), string pad per chord section, Karplus-Strong lute 8th-note arpeggios outlining each " +
         "chord, light war drum on beats 1 & 3, an 8-bar brass phrase. Reverb tail folded back to the " +
         "start via crossfade so the loop is seamless.")


def build_mus_bonus_stems():
    seed_base = seed_for('mus_bonus', 0)
    bpm = 120.0
    beat = 60.0 / bpm
    bar = beat * 4
    bars = 32
    loop_dur = bar * bars  # 64.0s
    cf = 1.2
    total = loop_dur + cf
    n_total = kit.n_samples(total)
    n_loop = kit.n_samples(loop_dur)

    progression = (['i'] * 8 + ['VII'] * 8 + ['VI'] * 8 + ['VII'] * 8)
    chords = {
        'i': chord(['D', 'F', 'A'], 3), 'VI': chord(['Bb', 'D', 'F'], 2),
        'VII': chord(['C', 'E', 'G'], 3),
    }

    def chord_at(t):
        bar_idx = int(t // bar)
        return progression[bar_idx % len(progression)]

    stems = {}

    # l0: strings ostinato + drone + lute (higher energy than base)
    mono0 = np.zeros(n_total)
    drone = kit.hurdy_gurdy_drone(nf('D', 2), total, seed_base, buzz_amount=0.3)
    mono0[:len(drone)] += drone * 0.3
    note_dur = beat / 2
    t_cursor = 0.0
    idx = 0
    while t_cursor < total - note_dur:
        notes = chords[chord_at(t_cursor)]
        f = notes[idx % len(notes)] * 2
        pl = kit.pluck_karplus(f, note_dur * 1.6, seed_base + 1000 + idx, damping=0.4, brightness=0.65)
        start = kit.n_samples(t_cursor); end = min(n_total, start + len(pl))
        mono0[start:end] += pl[:end - start] * 0.13
        t_cursor += note_dur; idx += 1
    for b in range(int(total // bar) + 1):
        t0 = b * bar
        if t0 >= total - 1.0:
            continue
        notes = chords[chord_at(t0)]
        pad = kit.strings_pad(notes, min(bar + 0.5, total - t0), seed_base + 2 + b, voices=5,
                               attack=0.15, release=0.3, vibrato_depth=0.007)
        start = kit.n_samples(t0); end = min(n_total, start + len(pad))
        mono0[start:end] += pad[:end - start] * 0.2
    mono0 = kit.lowpass(mono0, 9000, tail=0, circular=True)[:n_total]
    stems['l0'] = mono0

    # l1: war drums / percussion
    mono1 = np.zeros(n_total)
    for b in range(int(total // bar) + 1):
        for beat_off in range(4):
            t0 = b * bar + beat_off * beat
            if t0 >= total - 0.05:
                continue
            strong = beat_off in (0, 2)
            d = kit.war_drum_hit(nf('D', 2) * (1.1 if not strong else 1.0), 0.28,
                                  seed_base + 3000 + b * 4 + beat_off)
            start = kit.n_samples(t0); end = min(n_total, start + len(d))
            mono1[start:end] += d[:end - start] * (0.26 if strong else 0.15)
    stems['l1'] = mono1

    # l2: choir
    mono2 = np.zeros(n_total)
    for b in range(0, int(total // bar) + 1, 2):
        t0 = b * bar
        if t0 >= total - 1.0:
            continue
        notes = [f * 2 for f in chords[chord_at(t0)]]
        ch = kit.choir_aah(notes, min(bar * 2 + 0.4, total - t0), seed_base + 4000 + b, voices=5,
                            attack=0.4, release=0.5)
        start = kit.n_samples(t0); end = min(n_total, start + len(ch))
        mono2[start:end] += ch[:end - start] * 0.22
    stems['l2'] = mono2

    # l3: full brass
    mono3 = np.zeros(n_total)
    for b in range(0, int(total // bar) + 1, 4):
        t0 = b * bar
        if t0 >= total - 1.0:
            continue
        notes = chords[chord_at(t0)] + [chords[chord_at(t0)][0] * 2]
        br = kit.brass_hit(notes, min(bar * 1.6, total - t0), seed_base + 5000 + b, attack=0.03, release=0.6)
        start = kit.n_samples(t0); end = min(n_total, start + len(br))
        mono3[start:end] += br[:end - start] * 0.24
    stems['l3'] = mono3

    # Fold each stem to a seamless 64s loop, stereo, individually normalized later
    out = {}
    for key, mono in stems.items():
        stereo = kit.mono_to_stereo(mono, width=0.35)
        wet = kit.reverb(mono, seed_base + zlib.crc32(key.encode()) % 1000, wet=0.2, dur_s=min(1.8, total), decay_tau=0.55)
        n = min(len(stereo), len(wet))
        combo = stereo.copy(); combo[:n] += wet[:n]
        folded = kit.seamless_fold(combo, n_loop, kit.n_samples(cf))
        out[key] = folded
    return out, seed_base, loop_dur, bpm, 4, bars


def build_mus_bigwin_stems():
    seed_base = seed_for('mus_bigwin', 0)
    bpm = TIER_BPM  # 124.1379
    beat = TIER_BEAT
    bar = beat * 2  # 2/4 time, 0.966667s
    bars = 8
    loop_dur = bar * bars  # 7.7333...s
    cf = 0.48
    total = loop_dur + cf
    n_total = kit.n_samples(total)
    n_loop = kit.n_samples(loop_dur)

    progression = ['i', 'i', 'VI', 'VII', 'i', 'VI', 'VII', 'i']
    chords = {
        'i': chord(['D', 'F', 'A'], 3), 'VI': chord(['Bb', 'D', 'F'], 2),
        'VII': chord(['C', 'E', 'G'], 3),
    }

    def chord_at(t):
        bar_idx = int(t // bar)
        return progression[bar_idx % len(progression)]

    stems = {}

    # l0: strings + timpani pulse
    mono0 = np.zeros(n_total)
    for b in range(int(total // bar) + 1):
        t0 = b * bar
        if t0 >= total - 0.3:
            continue
        notes = chords[chord_at(t0)]
        pad = kit.strings_pad(notes, min(bar + 0.3, total - t0), seed_base + 1 + b, voices=5,
                               attack=0.04, release=0.2)
        start = kit.n_samples(t0); end = min(n_total, start + len(pad))
        mono0[start:end] += pad[:end - start] * 0.26
        timp = kit.timpani_hit(nf('D', 2), min(bar, total - t0), seed_base + 100 + b)
        end2 = min(n_total, start + len(timp))
        mono0[start:end2] += timp[:end2 - start] * 0.3
    stems['l0'] = mono0

    # l1: + brass
    mono1 = np.zeros(n_total)
    for b in range(int(total // bar) + 1):
        t0 = b * bar
        if t0 >= total - 0.3:
            continue
        notes = chords[chord_at(t0)] + [chords[chord_at(t0)][0] * 2]
        br = kit.brass_hit(notes, min(bar * 0.95, total - t0), seed_base + 200 + b, attack=0.01, release=0.3)
        start = kit.n_samples(t0); end = min(n_total, start + len(br))
        mono1[start:end] += br[:end - start] * 0.26
    stems['l1'] = mono1

    # l2: + choir
    mono2 = np.zeros(n_total)
    for b in range(0, int(total // bar) + 1, 2):
        t0 = b * bar
        if t0 >= total - 0.3:
            continue
        notes = [f * 2 for f in chords[chord_at(t0)]]
        ch = kit.choir_aah(notes, min(bar * 2, total - t0), seed_base + 300 + b, voices=5, attack=0.08, release=0.3)
        start = kit.n_samples(t0); end = min(n_total, start + len(ch))
        mono2[start:end] += ch[:end - start] * 0.22
    stems['l2'] = mono2

    # l3: full tutti + cymbals + croak percussion
    mono3 = np.zeros(n_total)
    rng = kit.rng_for(seed_base + 400)
    for b in range(int(total // bar) + 1):
        t0 = b * bar
        if t0 >= total - 0.3:
            continue
        drum = kit.war_drum_hit(nf('D', 2), min(bar, total - t0), seed_base + 400 + b)
        start = kit.n_samples(t0); end = min(n_total, start + len(drum))
        mono3[start:end] += drum[:end - start] * 0.22
        cym = kit.noise_burst(min(bar * 0.8, total - t0), seed_base + 500 + b, lp=11000, hp=4000,
                               env_tau=bar * 0.4)
        end2 = min(n_total, start + len(cym))
        mono3[start:end2] += cym[:end2 - start] * 0.12
        if b % 2 == 0:
            cr = kit.croak_voice(95 + (b % 3) * 20, min(0.3, total - t0), seed_base + 600 + b, tremolo_hz=16)
            end3 = min(n_total, start + len(cr))
            mono3[start:end3] += cr[:end3 - start] * 0.18
    stems['l3'] = mono3

    out = {}
    for key, mono in stems.items():
        stereo = kit.mono_to_stereo(mono, width=0.3)
        wet = kit.reverb(mono, seed_base + zlib.crc32(key.encode()) % 1000, wet=0.18, dur_s=min(1.2, total), decay_tau=0.4)
        n = min(len(stereo), len(wet))
        combo = stereo.copy(); combo[:n] += wet[:n]
        folded = kit.seamless_fold(combo, n_loop, kit.n_samples(cf))
        out[key] = folded
    return out, seed_base, loop_dur, bpm, 2, bars


# ==========================================================================
# Read-back helpers (for sprite packing / measurement)
# ==========================================================================
def read_wav_float(path):
    with wave.open(path, 'rb') as wf:
        n = wf.getnframes(); sw = wf.getsampwidth(); ch = wf.getnchannels()
        raw = wf.readframes(n)
    if sw == 2:
        data = np.frombuffer(raw, dtype='<i2').astype(np.float64) / 32768.0
    elif sw == 3:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
        as_int = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16))
        as_int = np.where(as_int >= 0x800000, as_int - 0x1000000, as_int)
        data = as_int.astype(np.float64) / 8388608.0
    else:
        raise ValueError(f'unsupported sampwidth {sw}')
    return data.reshape(-1, ch)


def sample_peak_dbfs(path):
    data = read_wav_float(path)
    peak = np.max(np.abs(data)) + 1e-12
    return 20 * np.log10(peak)


def measure_loudness_ffmpeg(path):
    """ffmpeg ebur128 (peak=true) -> (integrated LUFS, true peak dBTP)."""
    try:
        result = subprocess.run(
            [FFMPEG, '-nostats', '-hide_banner', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
            capture_output=True, text=True, timeout=120)
    except Exception as e:
        return None, None
    out = result.stderr
    integrated, true_peak = None, None
    for line in out.splitlines():
        s = line.strip()
        if s.startswith('I:') and 'LUFS' in s:
            try:
                integrated = float(s.split(':', 1)[1].replace('LUFS', '').strip().split()[0])
            except Exception:
                pass
        if s.startswith('Peak:'):
            try:
                true_peak = float(s.split(':', 1)[1].replace('dBFS', '').strip().split()[0])
            except Exception:
                pass
    return integrated, true_peak


# ==========================================================================
# Orchestration
# ==========================================================================
def _wpath(name):
    return os.path.join(WAV_DIR, name + '.wav')


def render_all():
    MANIFEST_FILES.clear()
    RECIPES.clear()

    def add(name, buf_or_dur, loop, recipe, seed, loop_start=None, loop_end=None,
            bpm=None, beats_per_bar=None, bars=None):
        RECIPES.append({'name': name, 'recipe': recipe, 'seed': seed})
        dur = buf_or_dur
        entry = {'name': name, 'durationS': round(dur, 6), 'loop': bool(loop),
                 'layers': recipe, 'seed': seed}
        if loop:
            entry['loopStart'] = round(loop_start if loop_start is not None else 0.0, 6)
            entry['loopEnd'] = round(loop_end if loop_end is not None else dur, 6)
        if bpm is not None:
            entry['bpm'] = bpm
            entry['beatsPerBar'] = beats_per_bar
            entry['bars'] = bars
        MANIFEST_FILES.append(entry)

    variant_specs = [
        ('ui_cast_press', 3, build_ui_cast_press),
        ('sfx_spin_windup', 3, build_sfx_spin_windup),
        ('sfx_reel_stop', 5, build_sfx_reel_stop),
        ('sfx_symbol_land', 4, build_sfx_symbol_land),
        ('sfx_hexbook_teeth_snap', 3, build_sfx_hexbook_teeth_snap),
        ('croak_comic', 5, build_croak_comic),
        ('sfx_symbol_pop', 4, build_sfx_symbol_pop),
        ('sfx_sparkle_burst', 3, build_sfx_sparkle_burst),
        ('sfx_count_tick', 5, build_sfx_count_tick),
        ('sfx_banner_rattle', 3, build_sfx_banner_rattle),
        ('sfx_coin_shower', 3, build_sfx_coin_shower),
        ('sfx_confetti_pop', 3, build_sfx_confetti_pop),
        ('sfx_heartbeat', 3, build_sfx_heartbeat),
    ]
    for name, count, fn in variant_specs:
        for v in range(1, count + 1):
            buf, seed, recipe = fn(v - 1)
            fname = f"{name}_v{v}"
            write_wav(_wpath(fname), buf)
            add(fname, len(buf) / SR, False, recipe, seed)

    single_specs = [
        ('sfx_tease_miss_deflate', build_sfx_tease_miss_deflate),
        ('sfx_hexbook_trigger_impact', build_sfx_hexbook_trigger_impact),
        ('sfx_magic_shockwave', build_sfx_magic_shockwave),
        ('sfx_books_windup', build_sfx_books_windup),
        ('sfx_books_fly_whoosh', build_sfx_books_fly_whoosh),
        ('sfx_books_collide_impact', build_sfx_books_collide_impact),
        ('sfx_flash_shimmer', build_sfx_flash_shimmer),
        ('sfx_swoop_whoosh', build_sfx_swoop_whoosh),
        ('sting_hexhour_arrival', build_sting_hexhour_arrival),
        ('sfx_win_impact', build_sfx_win_impact),
        ('sting_win_resolve', build_sting_win_resolve),
        ('croak_royal', build_croak_royal),
        ('croak_chorus', build_croak_chorus),
        ('sting_bigwin_resolve', build_sting_bigwin_resolve),
        ('sfx_win_neutral_soft', build_sfx_win_neutral_soft),
        ('sfx_tease_riser', build_sfx_tease_riser),
    ]
    for name, fn in single_specs:
        buf, seed, recipe = fn()
        write_wav(_wpath(name), buf)
        add(name, len(buf) / SR, False, recipe, seed)

    for level in (1, 2, 3):
        buf, seed, recipe = build_hexbook_land(level)
        name = f"sfx_hexbook_land_{level}"
        write_wav(_wpath(name), buf)
        add(name, len(buf) / SR, False, recipe, seed)

    for level, name in [(1, 'sting_tier_bighex'), (2, 'sting_tier_megahex'),
                        (3, 'sting_tier_epichex'), (4, 'sting_tier_croakmancer')]:
        buf, seed, recipe = build_sting_tier(level, name)
        write_wav(_wpath(name), buf)
        add(name, len(buf) / SR, False, recipe, seed)

    # ---- loops ----
    buf, seed, recipe = build_sfx_spin_loop()
    write_wav(_wpath('sfx_spin_loop'), buf)
    add('sfx_spin_loop', len(buf) / SR, True, recipe, seed, 0.0, len(buf) / SR)

    buf, seed, recipe = build_amb_swamp_frogs()
    write_wav(_wpath('amb_swamp_frogs'), buf)
    add('amb_swamp_frogs', len(buf) / SR, True, recipe, seed, 0.0, len(buf) / SR)

    # ---- music ----
    base_buf, base_seed, base_dur, base_bpm, base_bpb, base_bars, base_recipe = build_mus_base_loop()
    base_buf = kit.normalize_peak(base_buf, -3.0)
    write_wav(_wpath('mus_base_loop'), base_buf)
    add('mus_base_loop', base_dur, True, base_recipe, base_seed, 0.0, base_dur, base_bpm, base_bpb, base_bars)

    target = 10 ** (-3.0 / 20)

    bonus_stems, bonus_seed, bonus_dur, bonus_bpm, bonus_bpb, bonus_bars = build_mus_bonus_stems()
    summed = sum(bonus_stems.values())
    scale = target / (np.max(np.abs(summed)) + 1e-9)
    for key in ('l0', 'l1', 'l2', 'l3'):
        buf = bonus_stems[key] * scale
        name = f"mus_bonus_{key}"
        write_wav(_wpath(name), buf)
        recipe = (f"120 BPM 4/4, 32 bars (64.0s), adaptive bonus stem {key} "
                  f"(progression i-VII-VI-VII, 8 bars/chord, D Dorian). " +
                  {'l0': "Layer: hurdy-gurdy drone + Karplus-Strong lute 8th notes + string pad (higher energy than base).",
                   'l1': "Layer: war-drum/percussion hits on all 4 beats, strong accents on 1 & 3.",
                   'l2': "Layer: sustained choir 'aah' chords, 2 bars per hit.",
                   'l3': "Layer: full brass chord stabs, 4 bars per hit."}[key] +
                  " Scaled together with l0..l3 siblings so the full sum peaks ~-3dBFS; loops from sample 0.")
        add(name, bonus_dur, True, recipe, bonus_seed, 0.0, bonus_dur, bonus_bpm, bonus_bpb, bonus_bars)

    bigwin_stems, bigwin_seed, bigwin_dur, bigwin_bpm, bigwin_bpb, bigwin_bars = build_mus_bigwin_stems()
    summed2 = sum(bigwin_stems.values())
    scale2 = target / (np.max(np.abs(summed2)) + 1e-9)
    for key in ('l0', 'l1', 'l2', 'l3'):
        buf = bigwin_stems[key] * scale2
        name = f"mus_bigwin_{key}"
        write_wav(_wpath(name), buf)
        recipe = (f"124.138 BPM (beat=29 frames@60fps), 2/4, 8 bars (7.7333s), big-win fanfare stem {key} "
                  f"(progression i-i-VI-VII-i-VI-VII-i, D Dorian). " +
                  {'l0': "Layer: string pad + timpani pulse on every bar.",
                   'l1': "Layer: adds brass chord stabs every bar.",
                   'l2': "Layer: adds sustained choir chords every 2 bars.",
                   'l3': "Layer: adds full tutti war drums + cymbal crashes + croak percussion."}[key] +
                  " Scaled together with l0..l3 siblings so the full sum peaks ~-3dBFS; loops from sample 0.")
        add(name, bigwin_dur, True, recipe, bigwin_seed, 0.0, bigwin_dur, bigwin_bpm, bigwin_bpb, bigwin_bars)


def measure_all():
    for entry in MANIFEST_FILES:
        path = _wpath(entry['name'])
        entry['peakDbfs'] = round(float(sample_peak_dbfs(path)), 2)
        lufs, tp = measure_loudness_ffmpeg(path)
        entry['lufs'] = round(lufs, 2) if lufs is not None else None
        entry['truePeakDbtp'] = round(tp, 2) if tp is not None else None


def write_manifest():
    with open(os.path.join(ROOT, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump({'files': MANIFEST_FILES}, f, indent=1)


def write_recipes_md():
    lines = [
        "# Croakmancer Audio -- Synthesis Recipes & Provenance",
        "",
        "Every sound in this library is produced by original, deterministic Python/numpy code",
        "(`kit.py` + `build_library.py`) driven by a seeded RNG. **No AI audio-generation tool,",
        "no third-party sample library and no recorded material of any kind was used anywhere in",
        "this pipeline.** Every waveform is built from oscillators, noise and filters synthesized",
        "from scratch, so the studio owns all rights outright.",
        "",
        "Running `python build_library.py` from `art/audio/src/` regenerates every file",
        "byte-for-byte identically (fixed seeds -> identical floating point samples -> identical PCM).",
        "Filters are RBJ-cookbook one-pole/biquad designs evaluated in the frequency domain (see the",
        "`kit.py` module docstring); reverb is a synthetic exponential-noise impulse response, convolved",
        "(stereo, decorrelated L/R IRs); loops are generated slightly long and the tail is folded back",
        "onto the head with an equal-power crossfade (`kit.seamless_fold`) so reverb/arrangement energy",
        "wraps musically instead of clicking.",
        "",
        "## Per-file recipes",
        "",
    ]
    for r in sorted(RECIPES, key=lambda x: x['name']):
        lines.append(f"### {r['name']}")
        lines.append(f"- Seed: `{r['seed']}`")
        lines.append(f"- Recipe: {r['recipe']}")
        lines.append("")
    with open(os.path.join(ROOT, 'RECIPES.md'), 'w', encoding='utf-8') as f:
        f.write("\n".join(lines))


def encode_formats():
    names = [e['name'] for e in MANIFEST_FILES]
    for name in names:
        wavpath = _wpath(name)
        oggpath = os.path.join(OGG_DIR, name + '.ogg')
        m4apath = os.path.join(M4A_DIR, name + '.m4a')
        subprocess.run([FFMPEG, '-y', '-loglevel', 'error', '-i', wavpath,
                        '-c:a', 'libvorbis', '-q:a', '5', oggpath], check=True)
        subprocess.run([FFMPEG, '-y', '-loglevel', 'error', '-i', wavpath,
                        '-c:a', 'aac', '-b:a', '160k', m4apath], check=True)


def build_sprite():
    gap_s = 0.1
    segments = []
    for entry in MANIFEST_FILES:
        name = entry['name']
        if name.startswith('mus_') or name == 'amb_swamp_frogs':
            continue
        if entry['durationS'] >= 3.0:
            continue
        segments.append((name, entry['durationS']))
    total_s = sum(d for _, d in segments) + gap_s * max(0, len(segments) - 1) + 0.05
    sprite_buf = kit.new_stereo(total_s + 0.2)
    cursor = 0.0
    sprite_entries = {}
    for name, dur in segments:
        data = read_wav_float(_wpath(name))
        kit.place(sprite_buf, data, cursor)
        sprite_entries[name] = {'start': round(cursor, 6), 'duration': round(dur, 6)}
        cursor += dur + gap_s
    sprite_buf = sprite_buf[:kit.n_samples(cursor + 0.05)]
    sprite_buf = kit.normalize_peak(sprite_buf, -3.0)
    tmp_wav = os.path.join(SPRITE_DIR, '_sfx_sprite_tmp.wav')
    write_wav(tmp_wav, sprite_buf)
    subprocess.run([FFMPEG, '-y', '-loglevel', 'error', '-i', tmp_wav,
                    '-c:a', 'libvorbis', '-q:a', '5', os.path.join(SPRITE_DIR, 'sfx_sprite.ogg')], check=True)
    subprocess.run([FFMPEG, '-y', '-loglevel', 'error', '-i', tmp_wav,
                    '-c:a', 'aac', '-b:a', '160k', os.path.join(SPRITE_DIR, 'sfx_sprite.m4a')], check=True)
    os.remove(tmp_wav)
    with open(os.path.join(SPRITE_DIR, 'sfx_sprite.json'), 'w', encoding='utf-8') as f:
        json.dump({'files': sprite_entries}, f, indent=1)
    return len(segments)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--wav-only', action='store_true', help='skip ffmpeg encode + sprite (fast iteration)')
    ap.add_argument('--skip-measure', action='store_true', help='skip ffmpeg ebur128 loudness measurement')
    args = ap.parse_args()

    render_all()
    print(f"Rendered {len(MANIFEST_FILES)} WAV files.")

    if not args.skip_measure:
        measure_all()
        print("Measured peak/LUFS/true-peak for all files.")

    write_manifest()
    write_recipes_md()
    print("Wrote manifest.json and RECIPES.md.")

    if not args.wav_only:
        encode_formats()
        n_sprite = build_sprite()
        print(f"Encoded ogg/m4a and built sprite ({n_sprite} clips).")

    print("Done.")


if __name__ == '__main__':
    main()
