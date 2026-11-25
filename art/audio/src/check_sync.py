"""Check that key impacts in a rendered review video start on their picture frame.

  python check_sync.py <video.mp4> <mix.cues.json> [cue ids ...]
For each fired cue, find the strongest energy onset (>1.5 kHz band) in the video's audio within +-40 ms of the cue
frame and report the offset in ms (rule: within one frame, 16.7 ms).
"""
import json, subprocess, sys
import numpy as np

FF = 'C:/Users/Garza/AppData/Local/hermes/tools/ffmpeg-9.0.1-win32-x64/bin/ffmpeg.exe'
SR = 48000


def main():
    video, log = sys.argv[1], json.load(open(sys.argv[2]))
    want = set(sys.argv[3:]) or {'reel_stop', 'trigger_impact', 'collide_impact', 'win_impact', 'tier_sting', 'book_land', 'teeth_snap', 'cast_press'}
    raw = subprocess.run([FF, '-v', 'error', '-i', video, '-vn', '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, '<f4').astype(np.float64)
    # Transients live above the music and sub-heavy impact bodies: detect onsets in the >1.5 kHz band.
    X = np.fft.rfft(x)
    X[np.fft.rfftfreq(len(x), 1 / SR) < 1500] = 0
    x = np.fft.irfft(X, len(x))
    hop = 48  # 1 ms
    e = np.sqrt(np.convolve(x ** 2, np.ones(240) / 240, 'same')[::hop] + 1e-12)
    flux = np.maximum(0, np.diff(20 * np.log10(e), prepend=-120))
    worst = 0
    for c in log['cues']:
        if c.get('cue') not in want or 'timeS' not in c:
            continue
        t = int(round(c['timeS'] * 1000))
        lo, hi = max(0, t - 40), min(len(flux), t + 41)
        k = lo + int(np.argmax(flux[lo:hi]))
        off = k - t
        worst = max(worst, abs(off))
        print(f"{c['cue']:16s} frame {c['frame']:4d} t={c['timeS']:.3f}s onset {off:+d} ms  rise {flux[k]:.1f} dB/ms")
    print('worst offset ms', worst, 'PASS' if worst <= 17 else 'CHECK')


if __name__ == '__main__':
    main()
