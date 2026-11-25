"""Mix a Croakmancer sequence soundtrack from the cue sheet, sample-accurately.

Every cue resolves its frame from timeline.js (exported by node) plus its offset, so audio
follows the same events as the visuals (slot-game-sound-design 6). The same rules run in the
browser host (motion-host.js); this offline mixer renders the review videos.

  python mix_sequence.py --all                 # mix every sequence at the calibrated master gain
  python mix_sequence.py --calibrate           # set master gain so the session sits at -16 LUFS
  python mix_sequence.py teaseTrigger --miss   # one sequence, near-miss variant

Outputs art/audio/mix/<sequence>.wav and <sequence>.cues.json (each fired cue with frame, time,
file, rate and gain), and art/audio/mix/loudness.json.
"""
import argparse, hashlib, json, math, subprocess, sys, wave
from pathlib import Path
import numpy as np

AUDIO = Path(__file__).resolve().parents[1]
REPO = AUDIO.parents[1]
MOTION = REPO / 'art/spine/citadel-motion'
FFMPEG = Path('C:/Users/Garza/AppData/Local/hermes/tools/ffmpeg-9.0.1-win32-x64/bin/ffmpeg.exe')
SR = 48000
FPS = 60


def frame_s(f):
    return f / FPS


def db(x):
    return 10 ** (x / 20)


def load_timeline():
    js = "process.stdout.write(JSON.stringify(require(process.argv[1])))"
    out = subprocess.run(['node', '-e', js, str(MOTION / 'timeline.js')], capture_output=True, check=True, text=True).stdout
    return json.loads(out)


_cache = {}


def load_wav(name):
    if name in _cache:
        return _cache[name]
    p = AUDIO / 'wav' / f'{name}.wav'
    with wave.open(str(p), 'rb') as w:
        ch, width, rate, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    if width == 2:
        a = np.frombuffer(raw, '<i2').astype(np.float32) / 32768
    elif width == 3:
        b = np.frombuffer(raw, np.uint8).reshape(-1, 3)
        v = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16))
        v = np.where(v >= 1 << 23, v - (1 << 24), v)
        a = v.astype(np.float32) / (1 << 23)
    elif width == 4:
        a = np.frombuffer(raw, '<i4').astype(np.float32) / (1 << 31)
    else:
        raise ValueError(f'{p}: unsupported sample width {width}')
    a = a.reshape(-1, ch)
    if ch == 1:
        a = np.repeat(a, 2, axis=1)
    if rate != SR:
        raise ValueError(f'{p}: {rate} Hz, expected {SR}')
    _cache[name] = a
    return a


def resample(x, rate):
    """Pitch by playback rate (the same thing Web Audio's playbackRate does)."""
    if abs(rate - 1) < 1e-6:
        return x
    n = int(len(x) / rate)
    pos = np.arange(n) * rate
    i = np.floor(pos).astype(int)
    frac = (pos - i)[:, None]
    i1 = np.minimum(i + 1, len(x) - 1)
    return x[i] * (1 - frac) + x[i1] * frac


class Rng:
    """Deterministic per-cue random numbers (video renders must be reproducible)."""

    def __init__(self, key):
        self.key, self.n = key, 0

    def uniform(self, lo, hi):
        self.n += 1
        h = hashlib.sha256(f'{self.key}:{self.n}'.encode()).digest()
        return lo + (hi - lo) * int.from_bytes(h[:8], 'big') / 2 ** 64


def occurrences(scene_tl, cue, opts):
    """Frames (scene-local) at which a cue fires."""
    ev = scene_tl.get(cue['event'])
    if ev is None:
        return []
    if cue.get('onlyWith') and not opts.get(cue['onlyWith']):
        return []
    if cue.get('unlessWith') and opts.get(cue['unlessWith']):
        return []
    if cue['event'] == 'gateBlocked':
        return [(0, 0)] if opts.get('gateBlocked') else []
    if opts.get('gateBlocked'):
        return []  # a blocked celebration plays only the neutral tone
    frames = ev if isinstance(ev, list) else [ev]
    if cue.get('loop') or cue.get('stretchToEvent'):
        frames = [frames[0]]
    if 'index' in cue:
        frames = [frames[cue['index']]]
    elif 'indexes' in cue:
        frames = [frames[i] for i in cue['indexes']]
    return [(k, f + cue.get('offset', 0)) for k, f in enumerate(frames)]


def build(seq_name, opts, master_db=0.0):
    tl = load_timeline()
    sheet = json.loads((AUDIO / 'cues.json').read_text(encoding='utf-8'))
    manifest = {m['name']: m for m in json.loads((AUDIO / 'manifest.json').read_text(encoding='utf-8'))['files']}
    seq = sheet['sequences'][seq_name]
    offsets, total = {}, 0
    for sc in seq['scenes']:
        offsets[sc] = total
        total += tl[sc]['N']
    tail = 2.5
    n = int((frame_s(total) + tail) * SR)
    bus = {b: np.zeros((n, 2), np.float32) for b in ('music', 'sfx', 'ui', 'voice')}
    music_env = np.ones(n, np.float32)
    master_env = np.ones(n, np.float32)
    log = []

    def place(buf, x, start_s, gain):
        s = int(round(start_s * SR))
        if s >= n:
            return
        e = min(n, s + len(x))
        buf[s:e] += x[: e - s] * gain

    def env_dip(env, s_s, e_s, depth, attack, release):
        s, e = int(s_s * SR), int(e_s * SR)
        a, r = max(1, int(attack * SR)), max(1, int(release * SR))
        seg = np.ones(n, np.float32)
        seg[max(0, s): max(0, e)] = depth
        ramp = np.linspace(1, depth, a)
        seg[max(0, s - a): max(0, s)] = ramp[: max(0, s) - max(0, s - a)] if s > 0 else seg[0:0]
        rel = np.linspace(depth, 1, r)
        seg[e: min(n, e + r)] = rel[: min(n, e + r) - e]
        np.minimum(env, seg, out=env)

    for cue in sheet['cues']:
        for sc in seq['scenes']:
            if sc not in cue.get('scenes', []):
                continue
            stl, base = tl[sc], offsets[sc]
            if cue.get('type') == 'silence':
                if cue.get('unlessWith') and opts.get(cue['unlessWith']):
                    continue
                ev = stl[cue['event']]
                wins = ev if isinstance(ev[0], list) else [ev]
                for s, e in wins:
                    env_dip(master_env, frame_s(base + s), frame_s(base + e + 1), db(cue['depthDb']), .003, .003)
                    log.append(dict(cue=cue['id'], type='silence', frames=[base + s, base + e + 1]))
                continue
            if cue.get('type') == 'duck':
                if opts.get('gateBlocked'):
                    continue
                s, e = stl[cue['from']], stl[cue['to']]
                env_dip(music_env, frame_s(base + s), frame_s(base + e), db(cue['db']), cue['attackMs'] / 1000, cue['releaseMs'] / 1000)
                log.append(dict(cue=cue['id'], type='duck', frames=[base + s, base + e], db=cue['db']))
                continue
            occ = occurrences(stl, cue, opts)
            rng = Rng(f"{seq_name}:{sc}:{cue['id']}")
            prev_rate, prev_var = 0, None
            for k, f in occ:
                name = cue['soundSequence'][k] if 'soundSequence' in cue else cue['sound']
                variants = cue.get('variants', 1)
                if variants > 1:
                    choices = [v for v in range(1, variants + 1) if v != prev_var]
                    v = choices[int(rng.uniform(0, len(choices))) % len(choices)]
                    prev_var = v
                    file = f'{name}_v{v}'
                else:
                    file = name
                semis = 0.0
                if 'pitchSemis' in cue:
                    semis = cue['pitchSemis'][min(k, len(cue['pitchSemis']) - 1)]
                elif 'pitchRampSemis' in cue:
                    a, b = cue['pitchRampSemis']
                    semis = a + (b - a) * (k / max(1, len(occ) - 1))
                pct = cue.get('pitchRandomPct', 0) / 100
                escalating = 'pitchSemis' in cue or 'pitchRampSemis' in cue
                rate = 2 ** (semis / 12)
                for _ in range(50):  # keep escalation audible: each step must still rise
                    jitter = rng.uniform(-pct, pct) if pct else 0
                    rate = 2 ** (semis / 12) * (1 + jitter)
                    if not escalating or k == 0 or rate > prev_rate * 1.004:
                        break
                prev_rate = rate
                vol = cue['volumeDb'][k] if isinstance(cue['volumeDb'], list) else cue['volumeDb']
                vr = cue.get('volRandomDb', 0)
                vol += rng.uniform(-vr, vr) if vr else 0
                x = load_wav(file)
                start = frame_s(base + f)
                if cue.get('loop'):
                    m = manifest.get(file, {})
                    ls, le = int(m.get('loopStart', 0) * SR), int(m.get('loopEnd', len(x) / SR) * SR)
                    ev = stl[cue['event']]
                    end_f = (base + stl['N']) if cue.get('until') == 'end' else base + ev[1]
                    if cue.get('until') == 'end':
                        end_f = total
                    length = int((frame_s(end_f) - start) * SR)
                    body = x[ls:le]
                    reps = int(math.ceil(max(0, length - ls) / max(1, len(body)))) + 1
                    y = np.concatenate([x[:ls]] + [body] * reps)[:max(1, length)].copy()
                    fo = int(cue.get('fadeOutMs', 60) / 1000 * SR)
                    if fo and len(y) > fo:
                        y[-fo:] *= np.linspace(1, 0, fo)[:, None]
                    fi = int(cue.get('fadeInMs', 0) / 1000 * SR)
                    if fi and len(y) > fi:
                        y[:fi] *= np.linspace(0, 1, fi)[:, None]
                    x = y
                else:
                    x = resample(x, rate)
                place(bus[cue['bus']], x, start, db(vol))
                d = cue.get('duck')
                if d:
                    dur = min(len(x) / SR, .35)
                    env_dip(music_env, start, start + dur, db(d['db']), .015, d['releaseMs'] / 1000)
                log.append(dict(cue=cue['id'], frame=base + f, timeS=round(start, 5), file=file,
                                rate=round(rate, 5), semis=round(semis, 3), gainDb=round(vol, 2), bus=cue['bus']))

    # Music: loops aligned to bar lines, crossfades and layered stems.
    for tr in seq.get('music', []):
        if opts.get('gateBlocked') and 'bigwin' in tr['track']:
            continue
        m = manifest[tr['track']]
        x = load_wav(tr['track'])
        loop_len = len(x)
        bar_s = m['beatsPerBar'] * 60 / m['bpm']
        align = tr['from'] if tr.get('barStart') else tr.get('alignBar', tr['from'])
        fade_in = tr.get('fadeInMs', 0) / 1000
        t0 = max(0.0, frame_s(tr['from']) - fade_in / 2)
        ends = [n / SR]  # (fade start, fade length) candidates; the earliest wins
        fades = []
        if 'fadeOutAt' in tr:
            f = tr['fadeMs'] / 1000
            fades.append((frame_s(tr['fadeOutAt']) - f / 2, f))
        if 'stopAt' in tr:
            fades.append((frame_s(tr['stopAt']), tr['fadeMs'] / 1000))
        stop_all = seq.get('musicStopAll')
        if stop_all:
            fades.append((frame_s(stop_all['at']), stop_all['fadeMs'] / 1000))
        fade_start, fade_len = min(fades) if fades else (n / SR, 0.0)
        t1 = min(n / SR, fade_start + fade_len)
        s0, s1 = int(t0 * SR), int(t1 * SR)
        if s1 <= s0:
            continue
        pos = (np.arange(s0, s1) - int(round(frame_s(align) * SR))) % loop_len
        y = x[pos].copy()
        t = np.arange(s0, s1) / SR
        g = np.ones(len(y))
        if fade_in:
            ramp = np.clip((t - t0) / fade_in, 0, 1)
            g *= np.sin(ramp * np.pi / 2)
        if fade_len:
            ramp = np.clip((t - fade_start) / fade_len, 0, 1)
            g *= np.cos(ramp * np.pi / 2)
        y *= g[:, None]
        place(bus['music'], y, s0 / SR, db(tr.get('gainDb', 0)))
        log.append(dict(cue='music', track=tr['track'], fromFrame=tr['from'], barAlignFrame=align, startS=round(s0 / SR, 4), endS=round(s1 / SR, 4), barS=round(bar_s, 5)))

    buses = sheet['buses']
    mix = (bus['music'] * music_env[:, None] * db(buses['music']) + bus['sfx'] * db(buses['sfx'])
           + bus['ui'] * db(buses['ui']) + bus['voice'] * db(buses['voice']))
    mix *= master_env[:, None] * db(master_db)
    # Trim the tail to the last audible sample (+ 50 ms) but never before the picture ends.
    loud = np.where(np.abs(mix).max(axis=1) > db(-70))[0]
    end = max(int(frame_s(total) * SR), (loud[-1] + int(.05 * SR)) if len(loud) else 0)
    return mix[:end], log, total


def limit(x, ceiling_db=-1.5):
    """Look-ahead peak limiter on an inter-sample peak estimate (keeps true peak under the ceiling)."""
    from numpy.lib.stride_tricks import sliding_window_view
    c = db(ceiling_db)
    mid = np.abs(np.vstack([(x[1:] + x[:-1]) / 2, x[-1:]])).max(axis=1)
    peak = np.maximum(np.abs(x).max(axis=1), mid) * 1.03
    need = np.minimum(1, c / np.maximum(peak, 1e-9))
    look, rel = int(.0015 * SR), int(.08 * SR)
    g = sliding_window_view(np.r_[need, np.ones(look)], look + 1).min(axis=1)[: len(x)]
    if g.min() >= 1:
        return x, 1.0
    out = np.empty_like(g)
    cur, a = 1.0, 1 / rel
    for i, v in enumerate(g):
        cur = v if v < cur else min(v, cur + a)
        out[i] = cur
    return x * out[:, None], float(out.min())


def write_wav(path, x):
    x = np.clip(x, -1, 1)
    pcm = (x * 32767).astype('<i2')
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def loudness(path):
    r = subprocess.run([str(FFMPEG), '-hide_banner', '-nostats', '-i', str(path), '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True)
    txt = r.stderr[r.stderr.rfind('Summary:'):]
    i = float(txt.split('I:')[1].split('LUFS')[0])
    tp = float(txt.split('Peak:')[1].split('dBFS')[0])
    return i, tp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('sequence', nargs='?')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--calibrate', action='store_true')
    ap.add_argument('--miss', action='store_true')
    ap.add_argument('--gate-blocked', action='store_true')
    a = ap.parse_args()
    out = AUDIO / 'mix'
    out.mkdir(exist_ok=True)
    settings_p = AUDIO / 'mix_settings.json'
    settings = json.loads(settings_p.read_text()) if settings_p.exists() else {'masterDb': 0.0, 'targetLufs': -16, 'ceilingDbtp': -1.5}
    sheet = json.loads((AUDIO / 'cues.json').read_text(encoding='utf-8'))
    names = list(sheet['sequences']) if (a.all or a.calibrate) else [a.sequence]
    if a.calibrate:
        parts = [build(nm, sheet['sequences'][nm].get('options', {}))[0] for nm in names]
        session = np.concatenate(parts)
        write_wav(out / '_session_raw.wav', session * .5)
        i, tp = loudness(out / '_session_raw.wav')
        settings['masterDb'] = round(settings['targetLufs'] - (i + 20 * math.log10(2)), 2)
        settings_p.write_text(json.dumps(settings, indent=1))
        (out / '_session_raw.wav').unlink()
        print('session raw (at -6 dB)', i, 'LUFS', tp, 'dBTP -> masterDb', settings['masterDb'])
    report = {}
    for nm in names:
        opts = dict(sheet['sequences'][nm].get('options', {}))
        opts.update({k: v for k, v in (('miss', a.miss), ('gateBlocked', a.gate_blocked)) if v})
        x, log, total = build(nm, opts, settings['masterDb'])
        x, gmin = limit(x, settings['ceilingDbtp'])
        suffix = ('_miss' if a.miss else '') + ('_gate' if a.gate_blocked else '')
        p = out / f'{nm}{suffix}.wav'
        write_wav(p, x)
        i, tp = loudness(p)
        (out / f'{nm}{suffix}.cues.json').write_text(json.dumps({'sequence': nm, 'frames': total, 'fps': FPS, 'cues': log}, indent=1))
        report[nm + suffix] = {'lufs': i, 'truePeakDbtp': tp, 'limiterMinGainDb': round(20 * math.log10(max(gmin, 1e-9)), 2), 'seconds': round(len(x) / SR, 3)}
        print(nm + suffix, report[nm + suffix])
    if a.all or a.calibrate:
        session = np.concatenate([np.zeros((0, 2), np.float32)] + [build(nm, sheet['sequences'][nm].get('options', {}), settings['masterDb'])[0] for nm in names])
        session, _ = limit(session, settings['ceilingDbtp'])
        write_wav(out / '_session.wav', session)
        report['session'] = dict(zip(('lufs', 'truePeakDbtp'), loudness(out / '_session.wav')))
        (out / '_session.wav').unlink()
        print('session', report['session'])
    lp = out / 'loudness.json'
    old = json.loads(lp.read_text()) if lp.exists() else {}
    old.update(report)
    lp.write_text(json.dumps(old, indent=1))


if __name__ == '__main__':
    main()
