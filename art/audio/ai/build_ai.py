"""Build the shipped Croakmancer audio library: procedural layers + ElevenLabs foley.

  python build_ai.py            # rebuild everything (code library, AI fits, manifest, ogg/m4a, sprite)
  python build_ai.py --qa       # also write per-file QA numbers to ai/qa.json

1. build_library.render_all() renders every procedural file into wav/ (deterministic).
2. Each sound in specs.py is rebuilt from its ElevenLabs take(s) in ai/raw/: fitted to the cue
   (onset on sample 0, whoosh peak on the impact frame, loop, split), optionally layered over the
   procedural version (tonal parts stay in D minor), then level-matched to the procedural file it
   replaces so the cue sheet balance holds. The procedural version is archived in _synth/wav/.
3. Manifest, RECIPES.md, ogg/m4a and the SFX sprite are regenerated from the final wav/.
"""
import json, os, shutil, subprocess, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
AUDIO = HERE.parent
sys.path.insert(0, str(AUDIO / 'src'))
os.environ.setdefault('FFMPEG_BIN', 'C:/Users/Garza/AppData/Local/hermes/tools/ffmpeg-9.0.1-win32-x64/bin/ffmpeg.exe')
import build_library as bl  # noqa: E402
from specs import SPECS  # noqa: E402

SR = 48000
FF = os.environ['FFMPEG_BIN']
SYNTH = AUDIO / '_synth' / 'wav'


def db(x):
    return 10 ** (x / 20)


def decode(path):
    """Any take -> float32 stereo at 48 kHz (ffmpeg resampler)."""
    r = subprocess.run([FF, '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, '<f4').reshape(-1, 2).astype(np.float64)


def env(x, win=48):
    a = np.abs(x).max(axis=1)
    n = len(a) // win * win
    return a[:n].reshape(-1, win).max(axis=1)  # 1 ms blocks


def fade(y, fin_ms=2.0, fout_ms=12.0):
    y = y.copy()
    a, b = int(fin_ms * SR / 1000), int(fout_ms * SR / 1000)
    if a:
        y[:a] *= np.linspace(0, 1, a)[:, None]
    if b and len(y) > b:
        y[-b:] *= np.linspace(1, 0, b)[:, None] ** 2
    return y


def fit_onset(x, s):
    e = env(x)
    skip = int(s.get('onsetAfterS', 0) * 1000)
    peak = e[skip:].max()
    # anchorDb: impacts anchor on the hit itself (-6 dB of peak) so pre-noise never delays the
    # transient past its frame; softer sounds anchor where they become audible (-20 dB).
    i = skip + int(np.argmax(e[skip:] > peak * db(s.get('anchorDb', -20))))
    start = max(0, (i - 3) * 48)
    y = x[start:start + int(s['maxS'] * SR)]
    ey = env(y)
    alive = np.where(ey > db(-60))[0]
    if len(alive):
        y = y[:min(len(y), (alive[-1] + 1) * 48)]
    fo = min(40.0, max(6.0, len(y) / SR * 1000 * .12))
    return fade(y, 2.0, fo), dict(cutStartS=round(start / SR, 4), onsetMs=4)


def fit_peak_at(x, s):
    w = int(.01 * SR)
    p = np.convolve((x ** 2).sum(1), np.ones(w), 'same')
    k = int(np.argmax(p))
    start = k - int(s['atS'] * SR)
    if start < 0:
        x = np.vstack([np.zeros((-start, 2)), x]); start = 0
    y = x[start:start + int(s['cutS'] * SR)]
    return fade(y, 30.0, 20.0), dict(peakAtS=s['atS'], sourcePeakS=round(k / SR, 4))


def fit_loop(x, s):
    """Model loops are near-seamless; fold the last 40 ms over the head so the seam cannot click."""
    n = int(.04 * SR)
    y = x[:-n].copy()
    t = np.linspace(0, np.pi / 2, n)[:, None]
    y[:n] = y[:n] * np.sin(t) + x[-n:] * np.cos(t)
    jump = float(np.abs(y[0] - y[-1]).max())
    return y, dict(loop=True, seamJump=round(jump, 4))


def fit_split(x, s):
    e = env(x)
    peak = e.max()
    on, hits, quiet = e > peak * db(-26), [], 40
    i = 0
    while i < len(e):
        if on[i] and (not hits or i - hits[-1] > quiet):
            hits.append(i)
            i += 40
        else:
            i += 1
    ranked = sorted(hits, key=lambda h: -e[h:h + 20].max())[:s['count']]
    outs = []
    for h in sorted(ranked):
        st = max(0, (h - 2) * 48)
        outs.append(fade(x[st:st + int(s['maxS'] * SR)], 1.0, 18.0))
    return outs, dict(hitsFound=len(hits))


def active_rms(y):
    a = np.abs(y).max(1)
    m = a > db(-40)
    return float(np.sqrt((y[m] ** 2).mean())) if m.any() else 1e-9


def punch_rms(y, win=.05):
    """Loudest 50 ms window RMS: how loud a one-shot hits."""
    e = (y ** 2).sum(1) / 2
    w = int(win * SR)
    if len(e) <= w:
        return float(np.sqrt(e.mean()))
    c = np.convolve(e, np.ones(w) / w, 'valid')
    return float(np.sqrt(c.max()))


def level_match(y, ref, loop=False):
    """Hit as loud as the procedural file it replaces (loops: same active RMS); peak capped at -1.5 dBFS."""
    g = active_rms(ref) / active_rms(y) if loop else punch_rms(ref) / punch_rms(y)
    y = y * g
    pk = np.abs(y).max()
    if pk > db(-1.5):
        y *= db(-1.5) / pk
    return y


def finish(name, y, s, info):
    code_ref = bl.read_wav_float(str(SYNTH / f'{name}.wav'))
    if code_ref.shape[1] == 1:
        code_ref = np.repeat(code_ref, 2, 1)
    if s.get('code'):
        n = max(len(y), len(code_ref))
        mix = np.zeros((n, 2))
        mix[:len(y)] += y / (np.abs(y).max() + 1e-9)
        mix[:len(code_ref)] += code_ref / (np.abs(code_ref).max() + 1e-9) * db(s['codeDb'])
        y = fade(mix, 0.5, 15.0)
        info['codeLayerDb'] = s['codeDb']
    y = level_match(y, code_ref, bool(info.get('loop')))
    bl.write_wav(bl._wpath(name), y)
    return dict(name=name, durationS=round(len(y) / SR, 6), **info)


def build_ai():
    SYNTH.mkdir(parents=True, exist_ok=True)
    results = {}
    for s in SPECS:
        if 'levels' in s:
            names = [f"{s['name']}_{i + 1}" for i in range(s['levels'])]
        elif s['fit'] == 'split' or s.get('variants', 1) > 1:
            names = [f"{s['name']}_v{v}" for v in range(1, s['variants'] + 1)]
        else:
            names = [s['name']]
        for n in names:
            shutil.copyfile(bl._wpath(n), SYNTH / f'{n}.wav')  # archive the procedural version
        if s['fit'] == 'split':
            take = HERE / 'raw' / f"{s['name']}.mp3"
            outs, info = fit_split(decode(take), s)
            assert len(outs) == len(names), f"{s['name']}: found {len(outs)} hits, need {len(names)}"
            for n, y in zip(names, outs):
                results[n] = finish(n, y, s, dict(info, take=take.name, fit='split'))
            continue
        for n in names:
            take = HERE / (s['take'] if 'take' in s else f'raw/{n}.mp3')
            x = decode(take)
            y, info = {'onset': fit_onset, 'peak_at': fit_peak_at, 'loop': fit_loop}[s['fit']](x, s)
            results[n] = finish(n, y, s, dict(info, take=take.name, fit=s['fit']))
    return results


def prompt_of(name):
    for s in SPECS:
        base = s['name']
        if name == base or name.startswith(base + '_'):
            if 'prompts' in s:
                k = int(name.rsplit('_', 1)[1].lstrip('v')) - 1
                return s['prompts'][k]
            return s['prompt']
    return None


def main():
    bl.render_all()
    print('procedural files', len(bl.MANIFEST_FILES))
    ai = build_ai()
    for e in bl.MANIFEST_FILES:
        r = ai.get(e['name'])
        if not r:
            e['source'] = 'procedural'
            continue
        e['durationS'] = r['durationS']
        e['source'] = 'elevenlabs+procedural' if 'codeLayerDb' in r else 'elevenlabs'
        e['layers'] = (f"ElevenLabs SFX take {r['take']} fitted by '{r['fit']}'"
                       + (f", over the procedural layer at {r['codeLayerDb']} dB ({e['layers']})" if 'codeLayerDb' in r else '')
                       + '; level-matched to the procedural version (archived in _synth/wav/)')
        e['prompt'] = prompt_of(e['name'])
        e.pop('seed', None) if 'codeLayerDb' not in r else None
        if r.get('loop'):
            e['loopStart'], e['loopEnd'] = 0.0, r['durationS']
    bl.measure_all()
    bl.write_manifest()
    bl.write_recipes_md()
    rec = AUDIO / 'RECIPES.md'
    t = rec.read_text(encoding='utf-8')
    t = t.replace("**No AI audio-generation tool,\nno third-party sample library and no recorded material of any kind was used anywhere in\nthis pipeline.**",
                  "Exception: the foley files marked `source: elevenlabs` in manifest.json use ElevenLabs Text to\nSound Effects takes (paid Starter plan, commercial use); prompts and fits are in `ai/specs.py`,\n`ai/jobs.json` and `ai/PROMPTS.md`, and the procedural versions they replace are archived in\n`_synth/wav/`. No third-party sample library or recorded material was used.")
    rec.write_text(t, encoding='utf-8')
    bl.encode_formats()
    n = bl.build_sprite()
    (HERE / 'fits.json').write_text(json.dumps(ai, indent=1))
    print('ai files', len(ai), 'sprite clips', n)


if __name__ == '__main__':
    main()
