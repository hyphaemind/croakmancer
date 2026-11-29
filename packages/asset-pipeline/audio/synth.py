"""Generic procedural audio synthesis helpers (numpy only).

Reusable across games: nothing here is specific to a title. All functions work on float64
numpy arrays at 48 kHz; mono signals are 1-D, stereo signals are shaped (n, 2).

Building blocks
  - oscillators: sine, saw, square, triangle (band-limited by additive synthesis), fm
  - noise: white, pink, brown (seeded numpy Generator -> deterministic output)
  - envelopes: adsr, exp_decay, ramp, fades
  - filters: zero-phase FFT lowpass / highpass / bandpass (Butterworth magnitude),
    time-varying sweep filter (overlap-add), one-pole smoothing
  - effects: convolution reverb with a synthetic stereo impulse response, feedback delay,
    soft saturation, stereo pan / width
  - mastering: normalise to a peak in dBFS, loop folding for seamless loops, WAV writer
"""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

SR = 48_000


# --------------------------------------------------------------------------- basics

def rng(seed: int) -> np.random.Generator:
    """Deterministic random generator (PCG64)."""
    return np.random.Generator(np.random.PCG64(seed))


def samples(dur: float, sr: int = SR) -> int:
    return max(1, int(round(dur * sr)))


def t_axis(dur: float, sr: int = SR) -> np.ndarray:
    return np.arange(samples(dur, sr)) / sr


def silence(dur: float, stereo: bool = False) -> np.ndarray:
    n = samples(dur)
    return np.zeros((n, 2)) if stereo else np.zeros(n)


def db(x: float) -> float:
    """dB to linear gain."""
    return 10.0 ** (x / 20.0)


def _freq_array(freq, n: int) -> np.ndarray:
    f = np.asarray(freq, dtype=float)
    return np.full(n, float(f)) if f.ndim == 0 else f[:n]


def phase_of(freq, n: int, phase0: float = 0.0) -> np.ndarray:
    """Integrated phase (radians) for a constant or per-sample frequency."""
    f = _freq_array(freq, n)
    return phase0 + 2 * np.pi * np.cumsum(f) / SR


def glide(f0: float, f1: float, dur: float, curve: str = "exp") -> np.ndarray:
    """Per-sample frequency from f0 to f1 (exponential or linear)."""
    n = samples(dur)
    x = np.linspace(0.0, 1.0, n)
    if curve == "exp":
        return f0 * (f1 / f0) ** x
    return f0 + (f1 - f0) * x


# --------------------------------------------------------------------------- oscillators

def sine(freq, dur: float, phase0: float = 0.0) -> np.ndarray:
    n = samples(dur)
    return np.sin(phase_of(freq, n, phase0))


def _additive(freq, dur: float, harmonic_gain, max_h: int = 64) -> np.ndarray:
    n = samples(dur)
    f = _freq_array(freq, n)
    ph = phase_of(f, n)
    out = np.zeros(n)
    nyq = SR / 2
    for h in range(1, max_h + 1):
        g = harmonic_gain(h)
        if g == 0:
            continue
        # Fade harmonics out smoothly as they approach Nyquist (band-limiting).
        mask = np.clip((nyq * 0.9 - f * h) / (nyq * 0.1), 0.0, 1.0)
        if not mask.any():
            break
        out += g * mask * np.sin(h * ph)
    return out


def saw(freq, dur: float, max_h: int = 48) -> np.ndarray:
    return _additive(freq, dur, lambda h: (2 / np.pi) * ((-1) ** (h + 1)) / h, max_h)


def square(freq, dur: float, max_h: int = 48) -> np.ndarray:
    return _additive(freq, dur, lambda h: (4 / np.pi) / h if h % 2 else 0.0, max_h)


def triangle(freq, dur: float, max_h: int = 31) -> np.ndarray:
    return _additive(
        freq, dur, lambda h: (8 / np.pi**2) * ((-1) ** ((h - 1) // 2)) / h**2 if h % 2 else 0.0, max_h
    )


def fm(carrier, ratio: float, index, dur: float) -> np.ndarray:
    """Two-operator FM: modulator at carrier*ratio, index may be an envelope array."""
    n = samples(dur)
    fc = _freq_array(carrier, n)
    mod = np.sin(phase_of(fc * ratio, n))
    idx = _freq_array(index, n)
    return np.sin(phase_of(fc, n) + idx * mod)


def partials(f0: float, ratios, gains, decays, dur: float, seed: int = 0) -> np.ndarray:
    """Inharmonic struck-metal tone: sum of exponentially decaying sines."""
    r = rng(seed)
    t = t_axis(dur)
    out = np.zeros_like(t)
    for ratio, g, d in zip(ratios, gains, decays):
        out += g * np.sin(2 * np.pi * f0 * ratio * t + r.uniform(0, 2 * np.pi)) * np.exp(-t / d)
    return out


# --------------------------------------------------------------------------- noise

def white(dur: float, seed: int = 0) -> np.ndarray:
    return rng(seed).standard_normal(samples(dur))


def _spectral_noise(dur: float, seed: int, slope_db_per_oct: float) -> np.ndarray:
    n = samples(dur)
    spec = np.fft.rfft(rng(seed).standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    f[0] = f[1]
    spec *= (f / 1000.0) ** (slope_db_per_oct / 6.0206)
    x = np.fft.irfft(spec, n)
    return x / (np.std(x) + 1e-12)


def pink(dur: float, seed: int = 0) -> np.ndarray:
    return _spectral_noise(dur, seed, -3.0)


def brown(dur: float, seed: int = 0) -> np.ndarray:
    return _spectral_noise(dur, seed, -6.0)


# --------------------------------------------------------------------------- envelopes

def adsr(dur: float, a: float, d: float, s: float, r: float, curve: float = 4.0) -> np.ndarray:
    """ADSR over `dur` seconds total (release included at the end). curve > 0 = exponential."""
    n = samples(dur)
    na, nd, nr = samples(a), samples(d), samples(r)
    ns = max(0, n - na - nd - nr)

    def seg(m, y0, y1):
        if m <= 0:
            return np.zeros(0)
        x = np.linspace(0, 1, m, endpoint=False)
        shaped = (1 - np.exp(-curve * x)) / (1 - np.exp(-curve)) if curve else x
        return y0 + (y1 - y0) * shaped

    env = np.concatenate([seg(na, 0, 1), seg(nd, 1, s), np.full(ns, s), seg(nr, s, 0)])
    if len(env) < n:
        env = np.pad(env, (0, n - len(env)))
    return env[:n]


def exp_decay(dur: float, tau: float, attack: float = 0.002) -> np.ndarray:
    t = t_axis(dur)
    env = np.exp(-t / tau)
    na = samples(attack)
    if na > 1:
        env[:na] *= np.linspace(0, 1, na)
    return env


def ramp(dur: float, y0: float, y1: float, power: float = 1.0) -> np.ndarray:
    x = np.linspace(0, 1, samples(dur)) ** power
    return y0 + (y1 - y0) * x


def fade(x: np.ndarray, fade_in: float = 0.0, fade_out: float = 0.0) -> np.ndarray:
    y = x.copy()
    ni, no = samples(fade_in) if fade_in else 0, samples(fade_out) if fade_out else 0
    if ni > 1:
        w = np.sin(np.linspace(0, np.pi / 2, ni)) ** 2
        y[:ni] *= w if y.ndim == 1 else w[:, None]
    if no > 1:
        w = np.cos(np.linspace(0, np.pi / 2, no)) ** 2
        y[-no:] *= w if y.ndim == 1 else w[:, None]
    return y


# --------------------------------------------------------------------------- filters

def _butter_mag(f: np.ndarray, fc: float, order: int, kind: str) -> np.ndarray:
    fc = max(1.0, fc)
    with np.errstate(divide="ignore"):
        r = f / fc if kind == "low" else fc / np.maximum(f, 1e-9)
    return 1.0 / np.sqrt(1.0 + r ** (2 * order))


def _fft_apply(x: np.ndarray, resp_fn) -> np.ndarray:
    if x.ndim == 2:
        return np.stack([_fft_apply(x[:, c], resp_fn) for c in range(x.shape[1])], axis=1)
    n = len(x)
    pad = 1 << int(np.ceil(np.log2(n + 4096)))
    spec = np.fft.rfft(x, pad)
    spec *= resp_fn(np.fft.rfftfreq(pad, 1 / SR))
    return np.fft.irfft(spec, pad)[:n]


def lowpass(x: np.ndarray, fc: float, order: int = 2) -> np.ndarray:
    """Zero-phase Butterworth-magnitude lowpass (offline, FFT based)."""
    return _fft_apply(x, lambda f: _butter_mag(f, fc, order, "low"))


def highpass(x: np.ndarray, fc: float, order: int = 2) -> np.ndarray:
    return _fft_apply(x, lambda f: _butter_mag(f, fc, order, "high"))


def bandpass(x: np.ndarray, lo: float, hi: float, order: int = 2) -> np.ndarray:
    return _fft_apply(x, lambda f: _butter_mag(f, hi, order, "low") * _butter_mag(f, lo, order, "high"))


def resonant(x: np.ndarray, fc: float, q: float = 8.0, gain: float = 1.0) -> np.ndarray:
    """Peak (resonance) around fc with bandwidth fc/q, added to the dry signal."""
    def resp(f):
        return 1.0 + gain / (1.0 + ((f - fc) / (fc / q)) ** 2)
    return _fft_apply(x, resp)


def sweep_filter(x: np.ndarray, cutoff, kind: str = "low", order: int = 2, block: int = 2048) -> np.ndarray:
    """Time-varying filter via windowed overlap-add. `cutoff` is per-sample (array) or constant.
    kind: 'low' | 'high' | 'band' (band uses cutoff as centre, one octave wide)."""
    mono = x.ndim == 1
    xs = x[:, None] if mono else x
    n = xs.shape[0]
    cut = _freq_array(cutoff, n) if np.ndim(cutoff) else np.full(n, float(cutoff))
    hop = block // 2
    win = np.hanning(block + 1)[:-1]  # periodic Hann: sums to 1 at 50 % overlap
    padded = np.vstack([np.zeros((block, xs.shape[1])), xs, np.zeros((block, xs.shape[1]))])
    out = np.zeros_like(padded)
    f = np.fft.rfftfreq(block, 1 / SR)
    for start in range(0, padded.shape[0] - block, hop):
        centre = min(n - 1, max(0, start + hop - block))
        fc = cut[centre]
        if kind == "low":
            h = _butter_mag(f, fc, order, "low")
        elif kind == "high":
            h = _butter_mag(f, fc, order, "high")
        else:
            h = _butter_mag(f, fc * 1.41, order, "low") * _butter_mag(f, fc / 1.41, order, "high")
        seg = padded[start:start + block] * win[:, None]
        spec = np.fft.rfft(seg, axis=0) * h[:, None]
        out[start:start + block] += np.fft.irfft(spec, block, axis=0)
    y = out[block:block + n]
    return y[:, 0] if mono else y


def smooth(x: np.ndarray, tau: float) -> np.ndarray:
    """One-pole smoothing (loop; use for short control signals only)."""
    a = np.exp(-1.0 / (tau * SR))
    y = np.empty_like(x)
    acc = x[0]
    for i, v in enumerate(x):
        acc = a * acc + (1 - a) * v
        y[i] = acc
    return y


# --------------------------------------------------------------------------- stereo, effects

def stereo(x: np.ndarray, pan: float = 0.0, width: float = 0.0, delay_ms: float = 0.0) -> np.ndarray:
    """Mono -> stereo with constant-power pan (-1..1) and optional Haas width."""
    if x.ndim == 2:
        return x
    a = (pan + 1) * np.pi / 4
    left, right = np.cos(a) * x, np.sin(a) * x
    if width and delay_ms:
        d = samples(delay_ms / 1000.0)
        right = (1 - width) * right + width * np.concatenate([np.zeros(d), right[:-d] if d else right])
    return np.stack([left, right], axis=1) * np.sqrt(2)


def mix(*signals, length: int | None = None) -> np.ndarray:
    """Sum signals (mono are promoted to stereo if any input is stereo) padding to the longest."""
    st = any(s.ndim == 2 for s in signals)
    sigs = [stereo(s) if st and s.ndim == 1 else s for s in signals]
    n = length or max(len(s) for s in sigs)
    out = np.zeros((n, 2)) if st else np.zeros(n)
    for s in sigs:
        m = min(n, len(s))
        out[:m] += s[:m]
    return out


def place(buf: np.ndarray, sig: np.ndarray, at: float, gain: float = 1.0) -> np.ndarray:
    """Add `sig` into `buf` starting at time `at` (seconds); clips at the buffer end."""
    i = samples(at) if at > 0 else 0
    if sig.ndim == 1 and buf.ndim == 2:
        sig = stereo(sig)
    m = min(len(buf) - i, len(sig))
    if m > 0:
        buf[i:i + m] += gain * sig[:m]
    return buf


def impulse_response(decay: float, seed: int = 1, damp: float = 6000.0, predelay: float = 0.012,
                     early: int = 12) -> np.ndarray:
    """Synthetic stereo room IR: sparse early reflections + exponentially decaying filtered noise
    whose high frequencies die faster (air/wall damping)."""
    r = rng(seed)
    dur = decay * 1.2 + predelay
    n = samples(dur)
    t = t_axis(dur)
    ir = np.zeros((n, 2))
    for c in range(2):
        tail = r.standard_normal(n) * np.exp(-6.9 * t / decay)
        bright = highpass(tail, damp * 0.5, 1) * np.exp(-6.9 * t / (decay * 0.35))
        ir[:, c] = lowpass(tail, damp, 1) + 0.3 * bright
        for _ in range(early):
            k = samples(predelay + r.uniform(0.0, 0.06))
            if k < n:
                ir[k, c] += r.uniform(-1, 1) * 0.8
    ir[: samples(predelay)] = 0.0
    return ir / np.sqrt(np.sum(ir**2) / 2 + 1e-12)


def convolve(x: np.ndarray, ir: np.ndarray) -> np.ndarray:
    """FFT convolution; mono x with stereo IR -> stereo; stereo x uses channel-wise IR."""
    xs = stereo(x) / np.sqrt(2) if x.ndim == 1 else x
    n = xs.shape[0] + ir.shape[0] - 1
    size = 1 << int(np.ceil(np.log2(n)))
    out = np.zeros((n, 2))
    for c in range(2):
        out[:, c] = np.fft.irfft(np.fft.rfft(xs[:, c], size) * np.fft.rfft(ir[:, c], size), size)[:n]
    return out


def reverb(x: np.ndarray, decay: float = 1.6, wet: float = 0.25, seed: int = 1, damp: float = 6000.0,
           predelay: float = 0.012, keep_tail: bool = True) -> np.ndarray:
    """Dry/wet convolution reverb. Output is stereo, length extended by the tail if keep_tail."""
    ir = impulse_response(decay, seed, damp, predelay)
    w = convolve(x, ir)
    d = stereo(x) if x.ndim == 1 else x
    out = mix(d * (1 - wet), w * wet)
    return out if keep_tail else out[: len(d)]


def delay(x: np.ndarray, time: float, feedback: float = 0.35, wet: float = 0.3, taps: int = 8,
          pingpong: bool = True, lp: float | None = 5000.0) -> np.ndarray:
    """Feedback delay rendered as a finite sum of taps (vectorised)."""
    xs = stereo(x) if x.ndim == 1 else x
    d = samples(time)
    n = xs.shape[0] + d * taps
    out = np.zeros((n, 2))
    out[: xs.shape[0]] += xs * (1 - wet)
    src = lowpass(xs, lp, 1) if lp else xs
    for k in range(1, taps + 1):
        g = wet * feedback ** (k - 1)
        s = src[:, ::-1] if (pingpong and k % 2) else src
        out[k * d:k * d + xs.shape[0]] += g * s
    return out


def saturate(x: np.ndarray, drive: float = 1.5) -> np.ndarray:
    return np.tanh(drive * x) / np.tanh(drive)


# --------------------------------------------------------------------------- mastering

def peak_dbfs(x: np.ndarray) -> float:
    p = float(np.max(np.abs(x)))
    return 20 * np.log10(p) if p > 0 else -np.inf


def rms_dbfs(x: np.ndarray) -> float:
    r = float(np.sqrt(np.mean(np.square(x))))
    return 20 * np.log10(r) if r > 0 else -np.inf


def normalise(x: np.ndarray, peak_db: float = -1.0) -> np.ndarray:
    p = np.max(np.abs(x))
    return x if p == 0 else x * (db(peak_db) / p)


def trim_tail(x: np.ndarray, threshold_db: float = -70.0, fade_out: float = 0.02) -> np.ndarray:
    """Cut trailing silence below threshold (relative to peak) and fade the end."""
    env = np.max(np.abs(x), axis=1) if x.ndim == 2 else np.abs(x)
    thr = np.max(env) * db(threshold_db)
    idx = np.nonzero(env > thr)[0]
    end = int(idx[-1]) + samples(fade_out) if len(idx) else len(x)
    return fade(x[: min(len(x), end)], 0.0, fade_out)


def fold_loop(x: np.ndarray, loop_dur: float) -> np.ndarray:
    """Make a seamless loop: everything rendered after `loop_dur` (reverb/decay tails) is
    wrapped around and summed into the beginning, so the end flows into the start."""
    n = samples(loop_dur)
    out = x[:n].copy()
    k = n
    while k < len(x):
        m = min(n, len(x) - k)
        out[:m] += x[k:k + m]
        k += n
    return out


def write_wav(path: str | Path, x: np.ndarray, sr: int = SR) -> dict:
    """Write 16-bit PCM WAV (mono or stereo). Raises if the signal would clip."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    peak = float(np.max(np.abs(x)))
    if peak > 1.0:
        raise ValueError(f"{path.name}: signal peak {peak:.4f} would clip; normalise first")
    data = np.round(np.clip(x, -1.0, 1.0) * 32767.0).astype("<i2")
    ch = 1 if x.ndim == 1 else x.shape[1]
    with wave.open(str(path), "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data.tobytes())
    return {"path": str(path), "duration": len(x) / sr, "channels": ch, "peak_dbfs": peak_dbfs(x), "rms_dbfs": rms_dbfs(x)}
