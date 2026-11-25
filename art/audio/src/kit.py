"""
Croakmancer procedural instrument kit.
100% original synthesis in numpy. No samples, no AI audio generation, no
third-party recordings anywhere in this pipeline -- every waveform below is
built from oscillators, noise and filters driven by a seeded RNG so the
studio owns all rights outright.

Filter design note: "one-pole" and "biquad" filters are implemented with the
standard RBJ cookbook / one-pole transfer functions, but *applied* in the
frequency domain (evaluate H(z) at each FFT bin, multiply the spectrum, then
inverse-FFT) instead of a sample-by-sample recursion. This is mathematically
the same linear filter, just vectorized -- no pure-Python per-sample loops,
no stability edge cases, and it gives us an easy `circular=True` mode that
filters perfectly periodically for loops (zero spectral leakage at the seam).

Key: D minor (Dorian colour: natural 6th/B natural), resolving to D major.
"""
import numpy as np

SR = 48000

# --------------------------------------------------------------------------
# Pitch / scale helpers
# --------------------------------------------------------------------------
_NOTE = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5,
         'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9, 'A#': 10,
         'Bb': 10, 'B': 11}


def midi_to_freq(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


def note_freq(name, octave=4, cents=0.0):
    midi = (octave + 1) * 12 + _NOTE[name] + cents / 100.0
    return midi_to_freq(midi)


# D natural-minor-with-Dorian-6th scale degrees (root D)
D_DORIAN = ['D', 'E', 'F', 'G', 'A', 'B', 'C']
D_MAJOR = ['D', 'E', 'F#', 'G', 'A', 'B', 'C#']
# Common fantasy-modal triads built on the Dorian scale (root position)
CHORDS_DM = {
    'i': ('D', 'F', 'A'),
    'VI': ('Bb', 'D', 'F'),
    'VII': ('C', 'E', 'G'),
    'IVdor': ('G', 'B', 'D'),   # Dorian IV (raised 6th colour)
    'v': ('A', 'C', 'E'),
    'iv_nat': ('G', 'Bb', 'D'),
}
CHORD_D_MAJOR = ('D', 'F#', 'A')
CHORD_D_MAJOR9 = ('D', 'F#', 'A', 'E')


def rng_for(seed):
    return np.random.default_rng(seed)


def n_samples(dur_s, sr=SR):
    return int(round(dur_s * sr))


def t_axis(dur_s, sr=SR):
    n = n_samples(dur_s, sr)
    return np.arange(n) / sr, n


# --------------------------------------------------------------------------
# Noise
# --------------------------------------------------------------------------
def white(n, rng):
    return rng.uniform(-1.0, 1.0, n)


def pink_like(n, rng):
    """Spectral 1/f-ish noise via frequency-domain shaping (periodic-safe)."""
    w = white(n, rng)
    spec = np.fft.rfft(w)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    shape = 1.0 / np.sqrt(np.maximum(freqs, 1.0))
    spec *= shape
    out = np.fft.irfft(spec, n)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out


# --------------------------------------------------------------------------
# Frequency-domain filters (one-pole & RBJ biquad, applied via FFT)
# --------------------------------------------------------------------------
def _pow2(n):
    return 1 << max(1, int(n) - 1).bit_length()


def _poly_at(coeffs, z):
    out = np.zeros_like(z, dtype=complex)
    for i, c in enumerate(coeffs):
        out = out + c * z ** i
    return out


def _apply_rational(x, b, a, sr=SR, tail=3000, circular=False):
    n = len(x)
    if circular:
        nfft = n
    else:
        nfft = _pow2(n + tail)
    freqs = np.fft.rfftfreq(nfft, d=1.0 / sr)
    w = 2 * np.pi * freqs / sr
    zi = np.exp(-1j * w)
    H = _poly_at(b, zi) / _poly_at(a, zi)
    X = np.fft.rfft(x, nfft)
    y = np.fft.irfft(X * H, nfft)
    if circular:
        return y[:n]
    return y[:n + (0 if tail == 0 else min(tail, nfft - n))]


def one_pole_lp_coeffs(fc, sr=SR):
    p = np.exp(-2 * np.pi * fc / sr)
    return np.array([1 - p, 0.0, 0.0]), np.array([1.0, -p, 0.0])


def one_pole_hp_coeffs(fc, sr=SR):
    p = np.exp(-2 * np.pi * fc / sr)
    return np.array([(1 + p) / 2, -(1 + p) / 2, 0.0]), np.array([1.0, -p, 0.0])


def rbj_lowpass(f0, q=0.707, sr=SR):
    w0 = 2 * np.pi * f0 / sr
    alpha = np.sin(w0) / (2 * q)
    cosw0 = np.cos(w0)
    b0 = (1 - cosw0) / 2; b1 = 1 - cosw0; b2 = (1 - cosw0) / 2
    a0 = 1 + alpha; a1 = -2 * cosw0; a2 = 1 - alpha
    return np.array([b0, b1, b2]) / a0, np.array([1.0, a1 / a0, a2 / a0])


def rbj_highpass(f0, q=0.707, sr=SR):
    w0 = 2 * np.pi * f0 / sr
    alpha = np.sin(w0) / (2 * q)
    cosw0 = np.cos(w0)
    b0 = (1 + cosw0) / 2; b1 = -(1 + cosw0); b2 = (1 + cosw0) / 2
    a0 = 1 + alpha; a1 = -2 * cosw0; a2 = 1 - alpha
    return np.array([b0, b1, b2]) / a0, np.array([1.0, a1 / a0, a2 / a0])


def rbj_bandpass(f0, q=2.0, sr=SR):
    w0 = 2 * np.pi * f0 / sr
    alpha = np.sin(w0) / (2 * q)
    cosw0 = np.cos(w0)
    b0 = alpha; b1 = 0.0; b2 = -alpha
    a0 = 1 + alpha; a1 = -2 * cosw0; a2 = 1 - alpha
    return np.array([b0, b1, b2]) / a0, np.array([1.0, a1 / a0, a2 / a0])


def rbj_peak(f0, q, gain_db, sr=SR):
    A = 10 ** (gain_db / 40)
    w0 = 2 * np.pi * f0 / sr
    alpha = np.sin(w0) / (2 * q)
    cosw0 = np.cos(w0)
    b0 = 1 + alpha * A; b1 = -2 * cosw0; b2 = 1 - alpha * A
    a0 = 1 + alpha / A; a1 = -2 * cosw0; a2 = 1 - alpha / A
    return np.array([b0, b1, b2]) / a0, np.array([1.0, a1 / a0, a2 / a0])


def lowpass(x, fc, sr=SR, order=1, q=0.707, tail=3000, circular=False):
    y = x
    for _ in range(order):
        b, a = (rbj_lowpass(fc, q, sr) if order > 1 else one_pole_lp_coeffs(fc, sr))
        y = _apply_rational(y, b, a, sr, tail, circular)[:len(x) if circular else None]
        if not circular:
            y = y[:len(x) + (0 if tail == 0 else min(tail, len(y) - len(x)))]
    return y


def highpass(x, fc, sr=SR, q=0.707, tail=3000, circular=False):
    b, a = rbj_highpass(fc, q, sr)
    return _apply_rational(x, b, a, sr, tail, circular)


def bandpass(x, fc, q=2.0, sr=SR, tail=3000, circular=False):
    b, a = rbj_bandpass(fc, q, sr)
    return _apply_rational(x, b, a, sr, tail, circular)


def peak_eq(x, fc, q, gain_db, sr=SR, tail=3000, circular=False):
    b, a = rbj_peak(fc, q, gain_db, sr)
    return _apply_rational(x, b, a, sr, tail, circular)


def formant_filter(x, formants, sr=SR, tail=3000, circular=False):
    """Sum of resonant bandpasses at (freq, q, gain_db) -> vowel-ish colour."""
    n = len(x)
    out = np.zeros(n if circular else n + tail)
    for f0, q, gdb in formants:
        b, a = rbj_bandpass(f0, q, sr)
        y = _apply_rational(x, b, a, sr, tail, circular)
        g = 10 ** (gdb / 20)
        out[:len(y)] += y * g
    return out


def sweep_filter(x, sr, cutoff_env, kind='lowpass', frame=1024, hop=256):
    """Time-varying one-pole filter via STFT overlap-add (for whooshes)."""
    n = len(x)
    win = np.hanning(frame)
    y = np.zeros(n + frame)
    norm = np.zeros(n + frame)
    for start in range(0, n, hop):
        seg = x[start:start + frame]
        if len(seg) < frame:
            seg = np.pad(seg, (0, frame - len(seg)))
        idx = min(start + frame // 2, n - 1)
        fc = max(20.0, min(sr * 0.49, cutoff_env[idx]))
        b, a = one_pole_lp_coeffs(fc, sr) if kind == 'lowpass' else one_pole_hp_coeffs(fc, sr)
        filt = _apply_rational(seg * win, b, a, sr, tail=0, circular=True)
        y[start:start + frame] += filt[:frame]
        norm[start:start + frame] += win
    norm[norm < 1e-6] = 1.0
    return (y / norm)[:n]


# --------------------------------------------------------------------------
# Envelopes
# --------------------------------------------------------------------------
def adsr(n, sr=SR, a=0.01, d=0.08, s=0.6, r=0.15, hold=0.0):
    a_n = max(1, n_samples(a, sr)); d_n = max(1, n_samples(d, sr))
    h_n = n_samples(hold, sr); r_n = max(1, n_samples(r, sr))
    s_n = max(0, n - a_n - d_n - h_n - r_n)
    env = np.concatenate([
        np.linspace(0, 1, a_n, endpoint=False),
        np.linspace(1, s, d_n, endpoint=False),
        np.full(h_n, s),
        np.full(s_n, s),
        np.linspace(s, 0, r_n),
    ])
    if len(env) < n:
        env = np.concatenate([env, np.zeros(n - len(env))])
    return env[:n]


def exp_decay(n, tau, sr=SR, start=1.0):
    t = np.arange(n) / sr
    return start * np.exp(-t / max(tau, 1e-6))


def fade_io(x, fin_ms=3.0, fout_ms=5.0, sr=SR):
    x = x.copy()
    n = len(x)
    fin = min(n_samples(fin_ms / 1000, sr), n // 2)
    fout = min(n_samples(fout_ms / 1000, sr), n // 2)
    if fin > 0:
        if x.ndim == 2:
            x[:fin] *= np.linspace(0, 1, fin)[:, None]
        else:
            x[:fin] *= np.linspace(0, 1, fin)
    if fout > 0:
        if x.ndim == 2:
            x[-fout:] *= np.linspace(1, 0, fout)[:, None]
        else:
            x[-fout:] *= np.linspace(1, 0, fout)
    return x


def trim_leading_silence(x, thresh_db=-50.0, max_trim_ms=2.0, sr=SR):
    """Keep the transient landing within 0-2ms: trim near-zero head samples."""
    max_trim = n_samples(max_trim_ms / 1000, sr)
    mono = x if x.ndim == 1 else np.mean(np.abs(x), axis=-1)
    thresh = 10 ** (thresh_db / 20)
    idx = 0
    for i in range(min(max_trim, len(mono))):
        if abs(mono[i]) > thresh:
            idx = i
            break
    else:
        idx = 0
    return x[idx:]


# --------------------------------------------------------------------------
# Band-limited oscillators (additive -> no aliasing)
# --------------------------------------------------------------------------
def osc_saw(t, freq, sr=SR, n_harm=None):
    if n_harm is None:
        n_harm = max(1, int(min(60, (sr * 0.45) / max(freq, 1.0))))
    out = np.zeros_like(t)
    for k in range(1, n_harm + 1):
        out += ((-1) ** (k + 1)) * (1.0 / k) * np.sin(2 * np.pi * freq * k * t)
    return out * (2 / np.pi)


def osc_square(t, freq, sr=SR, n_harm=None):
    if n_harm is None:
        n_harm = max(1, int(min(60, (sr * 0.45) / max(freq, 1.0))))
    out = np.zeros_like(t)
    for k in range(1, n_harm + 1, 2):
        out += (1.0 / k) * np.sin(2 * np.pi * freq * k * t)
    return out * (4 / np.pi)


def osc_pulse(t, freq, duty=0.3, sr=SR, n_harm=None):
    if n_harm is None:
        n_harm = max(1, int(min(80, (sr * 0.45) / max(freq, 1.0))))
    out = np.full_like(t, 2 * duty - 1)
    for k in range(1, n_harm + 1):
        out += (2.0 / (k * np.pi)) * np.sin(np.pi * k * duty) * np.cos(2 * np.pi * freq * k * t)
    return out


def osc_pulse_phase(phase, duty=0.3, n_harm=40):
    """Band-limited pulse driven by a precomputed instantaneous phase array,
    for time-varying-pitch pulse trains (vocal sac croaks) without aliasing."""
    out = np.full_like(phase, 2 * duty - 1)
    for k in range(1, n_harm + 1):
        out += (2.0 / (k * np.pi)) * np.sin(np.pi * k * duty) * np.cos(k * phase)
    return out


def osc_sine(t, freq):
    return np.sin(2 * np.pi * freq * t)


def osc_saw_phase(phase, n_harm):
    """Additive sawtooth driven by a precomputed instantaneous phase array
    (radians) -- lets callers do true FM (vibrato) via phase accumulation
    instead of amplitude tremolo."""
    out = np.zeros_like(phase)
    for k in range(1, n_harm + 1):
        out += ((-1) ** (k + 1)) * (1.0 / k) * np.sin(k * phase)
    return out * (2 / np.pi)


def osc_tri(t, freq, sr=SR, n_harm=None):
    if n_harm is None:
        n_harm = max(1, int(min(60, (sr * 0.45) / max(freq, 1.0))))
    out = np.zeros_like(t)
    for k in range(1, n_harm + 1, 2):
        m = (k - 1) // 2
        out += ((-1) ** m) / (k ** 2) * np.sin(2 * np.pi * freq * k * t)
    return out * (8 / np.pi ** 2)


# --------------------------------------------------------------------------
# Reverb: synthetic exponential-noise IR, convolved (stereo). `circular=True`
# folds the decaying tail back onto the start so seamless loops stay seamless.
# --------------------------------------------------------------------------
def make_ir(seed, dur_s=1.6, decay_tau=0.45, hp=200.0, lp=7000.0, sr=SR):
    rng = rng_for(seed)
    n = n_samples(dur_s, sr)
    noise = rng.uniform(-1, 1, n)
    env = np.exp(-np.arange(n) / sr / decay_tau)
    ir = noise * env
    ir = highpass(ir, hp, sr, tail=0, circular=True)
    ir = lowpass(ir, lp, sr, order=1, tail=0, circular=True)
    peak = np.max(np.abs(ir)) + 1e-9
    ir = ir / peak
    # slight early reflection comb for realism
    for d_ms, g in [(11, 0.35), (19, 0.22), (29, 0.14)]:
        d = n_samples(d_ms / 1000, sr)
        if d < n:
            ir[d:] += ir[:-d] * g * 0.3
    return ir


def _fft_convolve_linear(x, ir):
    n = len(x) + len(ir) - 1
    nfft = _pow2(n)
    X = np.fft.rfft(x, nfft)
    H = np.fft.rfft(ir, nfft)
    y = np.fft.irfft(X * H, nfft)[:n]
    return y


def _fft_convolve_circular(x, ir):
    n = len(x)
    ir_c = ir[:n] if len(ir) >= n else np.pad(ir, (0, n - len(ir)))
    X = np.fft.rfft(x, n)
    H = np.fft.rfft(ir_c, n)
    y = np.fft.irfft(X * H, n)
    return y


def reverb(mono, seed, wet=0.28, dur_s=1.6, decay_tau=0.45, circular=False,
           width=0.9, sr=SR):
    """Return stereo (dry excluded) reverb signal, L/R from decorrelated IRs."""
    ir_l = make_ir(seed, dur_s, decay_tau, sr=sr)
    ir_r = make_ir(seed + 9973, dur_s, decay_tau, sr=sr)
    if circular:
        wl = _fft_convolve_circular(mono, ir_l)
        wr = _fft_convolve_circular(mono, ir_r)
    else:
        wl = _fft_convolve_linear(mono, ir_l)
        wr = _fft_convolve_linear(mono, ir_r)
        n = max(len(wl), len(wr))
        wl = np.pad(wl, (0, n - len(wl))); wr = np.pad(wr, (0, n - len(wr)))
    wl_n = wl / (np.max(np.abs(wl)) + 1e-9)
    wr_n = wr / (np.max(np.abs(wr)) + 1e-9)
    mono_peak = np.max(np.abs(mono)) + 1e-9
    stereo = np.stack([wl_n, wr_n], axis=-1) * mono_peak * wet
    stereo[:, 0] *= (1 - 0.15 * (1 - width))
    stereo[:, 1] *= (1 - 0.15 * (1 - width)) * -1 * -1
    return stereo


def with_reverb_tail(dry_mono, seed, wet=0.28, dur_s=1.4, decay_tau=0.4, sr=SR):
    """One-shot helper: dry (mono->stereo center) + linear reverb tail, same length extended."""
    wet_st = reverb(dry_mono, seed, wet=wet, dur_s=dur_s, decay_tau=decay_tau, circular=False, sr=sr)
    n = len(wet_st)
    dry_st = np.zeros((n, 2))
    dry_st[:len(dry_mono), 0] = dry_mono
    dry_st[:len(dry_mono), 1] = dry_mono
    return dry_st + wet_st


def seamless_fold(mix, n_loop, cf_n):
    """Fold samples [n_loop, n_loop+cf_n) back into [0, cf_n) with an
    equal-power crossfade, so a reverb tail (or oscillator drift) generated
    slightly past the loop point wraps musically instead of clicking."""
    n_total = len(mix)
    cf_n = min(cf_n, n_loop // 2, max(0, n_total - n_loop))
    out = mix[:n_loop].copy()
    if cf_n <= 0:
        return out
    tail = mix[n_loop:n_loop + cf_n]
    fade = np.linspace(0, 1, cf_n)
    if mix.ndim == 2:
        fade = fade[:, None]
    head = out[:cf_n]
    out[:cf_n] = tail * (1 - fade) + head * fade
    return out


# --------------------------------------------------------------------------
# Dynamics
# --------------------------------------------------------------------------
def soft_clip(x, drive=1.3):
    d = max(drive, 1e-3)
    return np.tanh(x * d) / np.tanh(d)


def normalize_peak(x, target_db=-3.0):
    peak = np.max(np.abs(x)) + 1e-12
    target = 10 ** (target_db / 20)
    return x * (target / peak)


def mono_to_stereo(mono, pan=0.0, width=0.0, sr=SR):
    l_gain = np.sqrt(0.5 * (1 - pan))
    r_gain = np.sqrt(0.5 * (1 + pan))
    if width > 0:
        d = max(1, n_samples(0.0007 * width, sr))
        r = np.concatenate([np.zeros(d), mono])[:len(mono)]
        l = mono
    else:
        l = mono; r = mono
    return np.stack([l * l_gain, r * r_gain], axis=-1)


def new_stereo(dur_s, sr=SR):
    return np.zeros((n_samples(dur_s, sr), 2))


def place(buf, sig, start_s, sr=SR, gain=1.0):
    start = n_samples(start_s, sr)
    if sig.ndim == 1:
        sig = mono_to_stereo(sig)
    end = min(start + len(sig), len(buf))
    if start >= len(buf) or end <= start:
        return buf
    buf[start:end] += sig[:end - start] * gain
    return buf


# --------------------------------------------------------------------------
# Instrument voices
# --------------------------------------------------------------------------
def pluck_karplus(freq, dur_s, seed, sr=SR, damping=0.5, brightness=0.6,
                   pick=0.35):
    """Karplus-Strong plucked string -> lute."""
    rng = rng_for(seed)
    n = n_samples(dur_s, sr)
    period = max(2, int(round(sr / freq)))
    buf = rng.uniform(-1, 1, period)
    # pick position lowpass on excitation for tone brightness
    buf = buf * brightness + np.roll(buf, 1) * (1 - brightness)
    out = np.zeros(n)
    idx = 0
    buf = list(buf)
    bl = len(buf)
    prev = buf[0]
    filt_coef = damping
    for i in range(n):
        cur = buf[idx]
        nxt = buf[(idx + 1) % bl]
        avg = (cur + nxt) * 0.5 * (1 - filt_coef * 0.08)
        out[i] = cur
        buf[idx] = avg
        idx = (idx + 1) % bl
    env = exp_decay(n, dur_s * 0.45, sr, start=1.0)
    out *= env
    return out / (np.max(np.abs(out)) + 1e-9)


def strings_pad(freqs, dur_s, seed, sr=SR, voices=6, detune_cents=7.0,
                 attack=0.25, release=0.3, vibrato_hz=5.0, vibrato_depth=0.004,
                 brightness=10):
    rng = rng_for(seed)
    t, n = t_axis(dur_s, sr)
    out = np.zeros(n)
    for f0 in freqs:
        for v in range(voices):
            detune = rng.uniform(-detune_cents, detune_cents)
            fv = f0 * (2 ** (detune / 1200))
            phase0 = rng.uniform(0, 2 * np.pi)
            f_inst = fv * (1 + vibrato_depth * np.sin(2 * np.pi * vibrato_hz * t + phase0))
            phase = np.cumsum(2 * np.pi * f_inst / sr)
            out += osc_saw_phase(phase, brightness) * (1.0 / voices)
    env = adsr(n, sr, a=attack, d=0.15, s=0.85, r=release, hold=max(0, dur_s - attack - release - 0.15))
    out *= env
    out = lowpass(out, 3200, sr, order=1, tail=0, circular=True)[:n]
    return out / (np.max(np.abs(out)) + 1e-9)


def brass_hit(freqs, dur_s, seed, sr=SR, attack=0.025, release=0.2,
              brightness=14, breath=0.03):
    rng = rng_for(seed)
    t, n = t_axis(dur_s, sr)
    out = np.zeros(n)
    for f0 in freqs:
        out += osc_saw(t, f0, sr, n_harm=brightness)
    out /= max(1, len(freqs))
    env = adsr(n, sr, a=attack, d=0.1, s=0.75, r=release, hold=max(0, dur_s - attack - release - 0.1))
    out *= env
    breathn = white(n, rng) * breath * env
    out = out + breathn
    out = peak_eq(out, 1100, 1.1, 4.0, sr, tail=0, circular=True)[:n]
    out = lowpass(out, 5200, sr, order=1, tail=0, circular=True)[:n]
    out = soft_clip(out, 1.4)
    return out / (np.max(np.abs(out)) + 1e-9)


def choir_aah(freqs, dur_s, seed, sr=SR, voices=5, detune_cents=9.0,
              attack=0.18, release=0.35, vibrato_hz=5.2, vibrato_depth=0.006):
    rng = rng_for(seed)
    t, n = t_axis(dur_s, sr)
    out = np.zeros(n)
    formants_ah = [(700, 8, 0), (1220, 10, -6), (2600, 12, -14)]
    for f0 in freqs:
        voice_sum = np.zeros(n)
        for v in range(voices):
            detune = rng.uniform(-detune_cents, detune_cents)
            fv = f0 * (2 ** (detune / 1200))
            phase0 = rng.uniform(0, 2 * np.pi)
            vrate = vibrato_hz + rng.uniform(-0.3, 0.3)
            f_inst = fv * (1 + vibrato_depth * np.sin(2 * np.pi * vrate * t + phase0))
            phase = np.cumsum(2 * np.pi * f_inst / sr)
            src = osc_saw_phase(phase, 18)
            voice_sum += src / voices
        voiced = formant_filter(voice_sum, formants_ah, sr, tail=0, circular=True)[:n]
        out += voiced / max(1, len(freqs))
    env = adsr(n, sr, a=attack, d=0.2, s=0.8, r=release, hold=max(0, dur_s - attack - release - 0.2))
    out *= env
    out = out / (np.max(np.abs(out)) + 1e-9)
    return out


def timpani_hit(freq, dur_s, seed, sr=SR, pitch_drop=0.12, tone=0.8):
    rng = rng_for(seed)
    t, n = t_axis(dur_s, sr)
    pitch_env = freq * (1 + pitch_drop * np.exp(-t / 0.05))
    phase = 2 * np.pi * np.cumsum(pitch_env) / sr
    tone_sig = np.sin(phase) * tone + 0.3 * np.sin(2 * phase) * tone
    noise = white(n, rng)
    noise = lowpass(noise, 300, sr, order=1, tail=0, circular=True)[:n]
    click_env = exp_decay(n, 0.01, sr)
    body_env = exp_decay(n, dur_s * 0.28, sr)
    out = tone_sig * body_env + noise * click_env * 0.6
    return out / (np.max(np.abs(out)) + 1e-9)


def war_drum_hit(freq, dur_s, seed, sr=SR):
    return timpani_hit(freq, dur_s, seed, sr=sr, pitch_drop=0.06, tone=0.55)


def hurdy_gurdy_drone(freq, dur_s, seed, sr=SR, buzz_amount=0.25):
    rng = rng_for(seed)
    t, n = t_axis(dur_s, sr)
    base = osc_saw(t, freq, sr, n_harm=22) * 0.6 + osc_saw(t, freq * 1.5, sr, n_harm=18) * 0.25
    buzz_lfo = 0.5 + 0.5 * osc_square(t, 7.0, sr, n_harm=5)
    buzz_noise = white(n, rng)
    buzz_noise = bandpass(buzz_noise, freq * 3, 3.0, sr, tail=0, circular=True)[:n]
    out = base + buzz_amount * buzz_lfo * buzz_noise
    wobble = 1 + 0.01 * np.sin(2 * np.pi * 0.7 * t)
    out *= wobble
    out = lowpass(out, 4200, sr, order=1, tail=0, circular=True)[:n]
    return out / (np.max(np.abs(out)) + 1e-9)


def bell_hit(freq, dur_s, seed, sr=SR, partial_ratios=None, n_partials=7):
    if partial_ratios is None:
        partial_ratios = [1.0, 2.0, 2.76, 3.0, 4.07, 5.4, 6.8][:n_partials]
    t, n = t_axis(dur_s, sr)
    out = np.zeros(n)
    rng = rng_for(seed)
    for i, r in enumerate(partial_ratios):
        tau = dur_s * (0.9 / (1 + i * 0.6))
        amp = 1.0 / (1 + i * 0.9)
        phase = rng.uniform(0, 2 * np.pi)
        out += amp * np.sin(2 * np.pi * freq * r * t + phase) * exp_decay(n, tau, sr)
    return out / (np.max(np.abs(out)) + 1e-9)


def croak_voice(freq, dur_s, seed, sr=SR, ribbit=False, formant=500.0,
                 tremolo_hz=18.0, n_pulses=None):
    rng = rng_for(seed)

    def one_croak(d):
        t, n = t_axis(d, sr)
        pitch_env = freq * (1 + 0.15 * np.exp(-t / 0.04)) * (1 - 0.1 * t / max(d, 1e-6))
        duty = 0.22
        phase = np.cumsum(2 * np.pi * pitch_env / sr)
        n_harm = max(1, int(min(60, (sr * 0.45) / max(float(np.max(pitch_env)), 1.0))))
        src = osc_pulse_phase(phase, duty, n_harm)
        trem = 1 + 0.35 * np.sin(2 * np.pi * tremolo_hz * t)
        env = adsr(n, sr, a=0.01, d=0.03, s=0.7, r=max(0.03, d * 0.4), hold=max(0, d * 0.25))
        out = src * trem * env
        out = formant_filter(out, [(formant, 6, 0), (formant * 1.8, 5, -8)], sr, tail=0, circular=True)[:n]
        # tiny filtered "wet mouth" transient only at the onset (not sustained hiss)
        breath = lowpass(white(n, rng), 900, sr, order=1, tail=0, circular=True)[:n]
        breath *= exp_decay(n, 0.015, sr)
        out += 0.025 * breath
        return out

    if ribbit:
        d1 = dur_s * 0.45
        gap = dur_s * 0.12
        d2 = dur_s * 0.43
        c1 = one_croak(d1)
        c2 = one_croak(d2)
        gap_n = n_samples(gap, sr)
        out = np.concatenate([c1, np.zeros(gap_n), c2])
    else:
        out = one_croak(dur_s)
    return out / (np.max(np.abs(out)) + 1e-9)


def noise_burst(dur_s, seed, sr=SR, lp=4000, hp=200, env_tau=None, shape='exp'):
    rng = rng_for(seed)
    n = n_samples(dur_s, sr)
    x = white(n, rng)
    x = lowpass(x, lp, sr, order=1, tail=0, circular=True)[:n]
    x = highpass(x, hp, sr, tail=0, circular=True)[:n]
    if shape == 'exp':
        env = exp_decay(n, env_tau or dur_s * 0.3, sr)
    else:
        env = adsr(n, sr, a=dur_s * 0.1, d=dur_s * 0.3, s=0.3, r=dur_s * 0.4)
    return x * env


def crack_transient(dur_s, seed, sr=SR, hp=800):
    rng = rng_for(seed)
    n = n_samples(dur_s, sr)
    x = white(n, rng)
    x = highpass(x, hp, sr, tail=0, circular=True)[:n]
    env = exp_decay(n, dur_s * 0.18, sr)
    return x * env


def sub_boom(freq, dur_s, seed, sr=SR):
    t, n = t_axis(dur_s, sr)
    pitch_env = freq * (1 + 0.6 * np.exp(-t / 0.08))
    phase = 2 * np.pi * np.cumsum(pitch_env) / sr
    out = np.sin(phase)
    env = exp_decay(n, dur_s * 0.4, sr)
    return out * env


def coin_tick(freq, dur_s, seed, sr=SR):
    t, n = t_axis(dur_s, sr)
    out = np.sin(2 * np.pi * freq * t) * 0.6 + np.sin(2 * np.pi * freq * 2.76 * t) * 0.4
    env = exp_decay(n, dur_s * 0.25, sr)
    return out * env


def whoosh(dur_s, seed, sr=SR, f_start=300, f_end=3000, hp=120, accel=1.0):
    rng = rng_for(seed)
    n = n_samples(dur_s, sr)
    x = white(n, rng)
    tnorm = (np.linspace(0, 1, n)) ** accel
    cutoff_env = f_start + (f_end - f_start) * tnorm
    x = sweep_filter(x, sr, cutoff_env, 'lowpass')
    x = highpass(x, hp, sr, tail=0, circular=True)[:n]
    return x


def dust_puff(dur_s, seed, sr=SR):
    rng = rng_for(seed)
    n = n_samples(dur_s, sr)
    x = white(n, rng)
    x = lowpass(x, 1800, sr, order=1, tail=0, circular=True)[:n]
    env = adsr(n, sr, a=0.01, d=dur_s * 0.3, s=0.1, r=dur_s * 0.5)
    return x * env
