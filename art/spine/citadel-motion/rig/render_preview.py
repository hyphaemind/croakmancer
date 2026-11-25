"""Render QA preview PNGs straight from VALIDATION_RUNTIME.json (the
official spine-core runtime's sampled bone/slot state) plus the IM{}
atlas source images, so the previews prove what the validated runtime
actually produced rather than a separate from-scratch compositor.
Writes only into this rig/ directory.
"""
import json
from pathlib import Path
from PIL import Image, ImageDraw
import build_rig as B

HERE = Path(__file__).resolve().parent
RUN = json.loads((HERE / 'VALIDATION_RUNTIME.json').read_text())
BY = {r['file']: r for r in RUN}


def h1_composite():
    B.wise()
    idle = BY['H1_wise']['animations']['idle']['samples']
    mw = BY['H1_wise']['animations']['max_win']['samples']
    data = json.loads((HERE / 'H1_wise.json').read_text())
    skin = data['skins'][0]['attachments']

    def frame_at(samples, frame):
        return min(samples, key=lambda s: abs(s['frame'] - frame))

    def render(sample, name):
        canvas = Image.new('RGBA', (1024, 1024), (10, 16, 22, 255))
        for slot in data['slots']:
            sname = slot['name']
            st = sample['slots'].get(sname, {})
            att_name = st.get('attachment')
            alpha = st.get('alpha', 1.0)
            if not att_name or alpha <= 0.002 or sname not in skin or att_name not in skin[sname]:
                continue
            reg = skin[sname][att_name]
            im = B.IM.get(att_name)
            if im is None:
                continue
            bx, by, _ = sample['bones'][slot['bone']]
            px = 512 + bx + reg['x'] - reg['width'] / 2
            py = 512 - by - reg['y'] - reg['height'] / 2
            layer = im
            if alpha < 0.999:
                layer = im.copy()
                a = layer.getchannel('A').point(lambda v: int(v * alpha))
                layer.putalpha(a)
            if slot.get('blend') == 'additive':
                base = canvas.crop((int(px), int(py), int(px) + layer.width, int(py) + layer.height)).convert('RGB')
                src = layer.convert('RGB')
                import numpy as np
                b = np.asarray(base).astype('int32')
                s = np.asarray(src).astype('int32')
                a = np.asarray(layer.getchannel('A')).astype('int32')[..., None]
                out = np.clip(b + s * a // 255, 0, 255).astype('uint8')
                patch = Image.fromarray(out)
                canvas.paste(patch, (int(px), int(py)), Image.new('L', patch.size, 255))
            else:
                canvas.alpha_composite(layer, (int(round(px)), int(round(py))))
        canvas.convert('RGB').save(HERE / name)

    render(frame_at(idle, 44), 'QA_runtime_H1_idle_glint_peak_f44.png')
    render(frame_at(mw, 31), 'QA_runtime_H1_maxwin_eyes_closed_f31.png')
    render(frame_at(mw, 60), 'QA_runtime_H1_maxwin_gold_hero_f60.png')


BONE_CHAINS = {
    'H2_bucket_UNBOUND': [('body', 'arms'), ('arms', 'bucket'), ('bucket', 'handle'),
                           ('body', 'bun'), ('arms', 'cuff'),
                           ('bucket', 'flame_1'), ('flame_1', 'flame_tip_1'),
                           ('bucket', 'flame_2'), ('flame_2', 'flame_tip_2'),
                           ('bucket', 'flame_3'), ('flame_3', 'flame_tip_3'),
                           ('bucket', 'steam_1'), ('bucket', 'steam_2'), ('bucket', 'steam_3')],
    'H3_chair_UNBOUND': [('wizard', 'hood'), ('hood', 'beard'),
                         ('chair_base', 'chair_back'), ('chair_base', 'leg_L'), ('chair_base', 'leg_R'),
                         ('chair_back', 'chair_eyes')],
    'H4_beard_UNBOUND': [('chest', 'head'), ('head', 'beard_root'), ('beard_root', 'beard_mid'),
                        ('beard_mid', 'beard_tip'), ('staff', 'nest'),
                        ('beard_root', 'window_1'), ('beard_mid', 'window_2'), ('beard_mid', 'window_3'), ('beard_tip', 'window_4')],
    'H5_storm_UNBOUND': [('chest', 'head'), ('head', 'mouth'), ('mouth', 'smile_L'), ('mouth', 'smile_R'),
                        ('head', 'brow'), ('chest', 'cardigan'), ('root', 'cloud'), ('cloud', 'lightning'),
                        ('cloud', 'rain_1'), ('cloud', 'rain_2'), ('cloud', 'rain_3'), ('cloud', 'rain_4')],
}
CUE_FRAMES = {
    'H2_bucket_UNBOUND': [0, 5, 8, 16, 42, 60],
    'H3_chair_UNBOUND': [0, 7, 16, 28, 35, 60],
    'H4_beard_UNBOUND': [0, 8, 16, 33, 55, 60],
    'H5_storm_UNBOUND': [0, 8, 20, 22, 36, 60],
}


def stick_preview(file):
    rec = BY[file]
    anim_name, anim = next(iter(rec['animations'].items()))
    samples = {s['frame']: s for s in anim['samples']}
    frames = CUE_FRAMES[file]
    cols = len(frames)
    cell = 340
    sheet = Image.new('RGB', (cell * cols, cell), (14, 18, 24))
    d = ImageDraw.Draw(sheet)
    for i, f in enumerate(frames):
        nearest = min(samples.keys(), key=lambda k: abs(k - f))
        s = samples[nearest]
        ox = i * cell + cell // 2
        oy = int(cell * 0.78)
        scale = 0.72
        d.rectangle([i * cell, 0, i * cell + cell - 1, cell - 1], outline=(70, 76, 86))
        d.text((i * cell + 8, 6), f'frame {f}/{anim["nframes"]} t={f/anim["fps"]:.3f}s', fill=(225, 225, 230))
        for a, b in BONE_CHAINS[file]:
            if a not in s['bones'] or b not in s['bones']:
                continue
            ax, ay, _ = s['bones'][a]
            bx, by, _ = s['bones'][b]
            d.line([ox + ax * scale, oy - ay * scale, ox + bx * scale, oy - by * scale], fill=(120, 200, 255), width=3)
        for n, (bx, by, _) in s['bones'].items():
            if n == 'root':
                continue
            d.ellipse([ox + bx * scale - 3, oy - by * scale - 3, ox + bx * scale + 3, oy - by * scale + 3], fill=(255, 150, 90))
    sheet.save(HERE / f'QA_runtime_{file}_stick.png')


if __name__ == '__main__':
    h1_composite()
    for f in BONE_CHAINS:
        stick_preview(f)
    print('wrote previews')
