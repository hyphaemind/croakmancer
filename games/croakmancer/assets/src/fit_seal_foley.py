"""Fit private Royal Seal takes or bake them into Croakmancer's original foley."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import numpy as np

RATE = 48000
RUNTIME = Path(__file__).resolve().parents[1] / 'runtime/assets/audio/ogg'
CODECS = [('ogg', ['-c:a', 'libvorbis', '-q:a', '4']), ('m4a', ['-c:a', 'aac', '-b:a', '128k'])]


def ffmpeg(*args: str, data: bytes | None = None) -> bytes:
    return subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', *args], input=data, capture_output=True, check=True).stdout


def decode(file: Path) -> np.ndarray:
    return np.frombuffer(ffmpeg('-i', str(file), '-ar', str(RATE), '-ac', '1', '-f', 'f32le', 'pipe:1'), dtype='<f4').copy()


def loudest_window(x: np.ndarray) -> float:
    width = RATE // 20
    total = np.pad(np.cumsum(x.astype('float64') ** 2), (1, 0))
    return float(np.sqrt(np.max(total[width:] - total[:-width]) / width))


def fit(art: Path, spec: dict) -> dict:
    part = spec['part']
    stem = f'sfx_seal_{part}'
    public = decode(RUNTIME / f'{stem}.ogg')
    raw = art / 'ai/raw' / f'{stem}_el.mp3'
    x = decode(raw)
    # Keep the contact transient on the visual strike; sweep/latch keep their quieter lead-in.
    active = np.flatnonzero(np.abs(x) >= np.max(np.abs(x)) * (.5 if part == 'contact' else .10))
    start = max(0, int(active[0]) - (144 if part == 'contact' else 240))
    end = min(len(x), int(active[-1]) + RATE // 8)
    take = x[start:end]
    if part == 'drive' and len(take) > len(public):
        take = np.frombuffer(ffmpeg('-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-i', 'pipe:0', '-af', f'atempo={len(take)/len(public):.8f}', '-f', 'f32le', 'pipe:1', data=take.tobytes()), dtype='<f4').copy()
    take = take[:len(public)]
    take[:72] *= np.linspace(0, 1, 72)
    tail = min(480, len(take) // 4)
    take[-tail:] *= np.linspace(1, 0, tail)
    take *= min(loudest_window(public)/loudest_window(take), .80/np.max(np.abs(take)))
    out = np.pad(take, (0, len(public)-len(take))).astype('<f4')
    for ext, codec in CODECS:
        file = art / ext / f'{stem}_el.{ext}'
        ffmpeg('-y', '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-i', 'pipe:0', '-map_metadata', '-1', '-fflags', '+bitexact', '-flags:a', '+bitexact', *codec, str(file), data=out.tobytes())
    return {'part': part, 'raw_sha256': hashlib.sha256(raw.read_bytes()).hexdigest(), 'onset_trim_ms': round(start * 1000/RATE, 2), 'length_seconds': round(len(out)/RATE, 3), 'peak_db': round(float(20*np.log10(np.max(np.abs(out)))), 2), 'rms_window_delta_db': round(20*np.log10(loudest_window(out)/loudest_window(public)), 2)}


def bake_mixes(output: Path) -> None:
    """Export only the baked game mixes as build input, not either source layer."""
    from tempfile import TemporaryDirectory

    mixes = {}
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        for part in ('drive', 'contact', 'release'):
            stem = f'sfx_seal_{part}'
            own, take = (decode(RUNTIME / f'{name}.ogg') for name in (stem, f'{stem}_el'))
            n = len(own)
            take = np.pad(take[:n], (0, max(0, n - len(take))))
            mixed = .65 * take + .55 * own
            mixed *= min(loudest_window(own) / loudest_window(mixed), .80 / np.max(np.abs(mixed)))
            data = mixed.astype('<f4').tobytes()
            sources = []
            for ext, codec in CODECS:
                f = Path(tmp) / f'mix.{ext}'
                ffmpeg('-y', '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-i', 'pipe:0', *codec, str(f), data=data)
                sources.append(f'data:audio/{ext};base64,' + base64.b64encode(f.read_bytes()).decode('ascii'))
            mixes[f'seal_{part}'] = sources
            print(f'{stem}: {n/RATE:.3f}s, peak {20*np.log10(np.max(np.abs(mixed))):.2f} dBFS')
    output.write_text(json.dumps(mixes), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument('art_audio', type=Path, nargs='?')
    actions.add_argument('--bake-mixes', type=Path, metavar='JSON')
    args = parser.parse_args()
    if args.bake_mixes:
        bake_mixes(args.bake_mixes)
    else:
        spec = args.art_audio / 'ai/royal-seal.json'
        for take in json.loads(spec.read_text(encoding='utf-8'))['takes']:
            print(json.dumps(fit(args.art_audio, take)))
