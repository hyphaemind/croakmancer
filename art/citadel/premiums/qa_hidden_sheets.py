"""QA sheets for the hidden-area paint pass: per character, show the base plate alone
(moving part hidden, painted background revealed), the part lifted/offset to its peak
rig pose (revealing the same area through the actual animation math), and the full
approved composite, so nothing tearing or misaligned can hide behind the part's resting
position. Also runs a byte-identical check against each rig's approved PNG.
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from production_common import Rig, matte, sheet as grid_sheet

HERE = Path(__file__).resolve().parent
AA = Image.Resampling.LANCZOS


def font(n):
    try:
        return ImageFont.truetype('segoeui.ttf', n)
    except OSError:
        return ImageFont.load_default()


def panel(hid):
    rig = Rig(hid)
    hidden = rig.clean if rig.clean is not None else rig.rgb
    base_plate = Image.fromarray(hidden.astype(np.uint8)).convert('RGBA')
    base_plate.putalpha(rig.ap)
    base_plate.alpha_composite(rig.frame)
    peak_i = {'H2': 15, 'H3': 20, 'H4': 15, 'H5': 15}[hid]
    lifted = rig.animation('max_win', peak_i)
    full = rig.approved
    assert np.array_equal(np.asarray(rig.animation('max_win', 0)), np.asarray(full)), (hid, 'frame0 != approved')
    return matte(base_plate, 340), matte(lifted, 340), matte(full, 340)


def build():
    rows = []
    labels = []
    for hid in ('H2', 'H3', 'H4', 'H5'):
        rows.append(panel(hid))
        labels.append(hid)
    w, h = 340, 340
    gap = 10
    sheet = Image.new('RGB', (3 * w + 4 * gap, len(rows) * (h + 46) + gap), (18, 18, 18))
    d = ImageDraw.Draw(sheet)
    col_labels = ['parts hidden (plate alone)', 'parts lifted/offset (peak rig pose)', 'full composite (approved)']
    for i, title in enumerate(col_labels):
        d.text((gap + i * (w + gap), 6), title, font=font(14), fill='white')
    for r, (imgs, label) in enumerate(zip(rows, labels)):
        y = gap + 24 + r * (h + 46)
        d.text((gap, y - 20), label, font=font(16), fill='#f4dda6')
        for c, im in enumerate(imgs):
            sheet.paste(im, (gap + c * (w + gap), y))
    sheet.save(HERE / 'QA_hidden_areas_H2-H5.png')
    print('saved', HERE / 'QA_hidden_areas_H2-H5.png')


if __name__ == '__main__':
    build()
