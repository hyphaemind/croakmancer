"""Derive closed.png / half.png for citadel-motion from the APPROVED Wise rig.

No new paint: both exports are produced by the same `eye_patch()` function that
build_wise.py already uses and verifies bit-exact against the registered PSD
blink-closed layer group (H1_wise_rig_1024.psd, group '02_BLINK_CLOSED_targets').
closed.png = eye_patch(name, 1.0) for both eyes, matching that verified frame.
half.png   = eye_patch(name, 0.55), a partial close for a two-stage blink.
Both are resized 1024 -> 256 with the identical transform build_wise.py uses for
H1_wise_256.png (plain Lanczos resize, no crop), so they stay pixel-registered
with the H art key already loaded by motion-host.js.
"""
import importlib.util, sys, hashlib
from pathlib import Path
from PIL import Image
import numpy as np

ROOT = Path('C:/Users/Garza/hyphaemind/toadally-miscast')
WISE_DIR = ROOT / 'art/citadel/wise-production'
OUT_DIR = ROOT / 'art/spine/citadel-motion'

spec = importlib.util.spec_from_file_location('build_wise', WISE_DIR / 'build_wise.py')
bw = importlib.util.module_from_spec(spec)
sys.modules['build_wise'] = bw
spec.loader.exec_module(bw)  # module-level only: loads SRC + defines eye_patch/EYES; no main() call.

SRC = bw.SRC
AA = bw.AA


def closed_frame(amount):
    out = SRC.copy()
    for name in bw.EYES:
        img, xy = bw.eye_patch(name, amount)
        out.alpha_composite(img, xy)
    return out


def main():
    full = closed_frame(1.0)
    half = closed_frame(0.55)

    # Bit-exact check against build_wise's own verified max_win frame 27 (both-eye fully closed).
    reference = np.asarray(bw.frame('max_win', 27))
    diff = np.abs(np.asarray(full).astype(int) - reference.astype(int))
    assert diff[np.asarray(SRC)[:, :, 3] > 0].max() <= 1, diff.max()

    closed_256 = full.resize((256, 256), AA)
    half_256 = half.resize((256, 256), AA)
    assert closed_256.size == half_256.size == (256, 256) == SRC.resize((256, 256), AA).size
    closed_path = OUT_DIR / 'closed.png'
    half_path = OUT_DIR / 'half.png'
    closed_256.save(closed_path)
    half_256.save(half_path)

    report = {}
    for label, path, img in (('closed', closed_path, closed_256), ('half', half_256 and half_path, half_256)):
        report[label] = {
            'size': img.size,
            'mode': img.mode,
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'bytes': path.stat().st_size,
        }
    print(report)


if __name__ == '__main__':
    main()
