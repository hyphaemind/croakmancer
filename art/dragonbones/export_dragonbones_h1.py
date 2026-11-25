"""Export H1 (King Croakus) to a DragonBones 5.5 project.

H1's crown never lifts in the approved choreography (the brief: he is 'perfectly
still, only a light glint crosses the crown'), so there is no moving 'part' bone here
-- but the armature still carries a static 'crown' bone/slot (over the newly painted
skin) so the rig is ready if a future animation needs to lift it, matching section 9's
'rig-ready layers with hidden areas painted'. Animations: 'idle' (crown glint) and
'win' (slow blink + a representative gold-burst glow, see README.md).
"""
import json
import math
import sys
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ART = HERE.parent
PREMIUMS = ART / 'citadel' / 'premiums'
WISE = ART / 'citadel' / 'wise-production'
sys.path.insert(0, str(PREMIUMS))
sys.path.insert(0, str(WISE))
from export_dragonbones import bbox_crop, pack_atlas, write_tex_json, bone, slot, display, color_frame, write_ske  # noqa: E402
import build_wise as bw  # noqa: E402
import hidden_plate_h1 as hph1  # noqa: E402

FPS = 25
N = 75  # 3s at 25fps, matches H1_wise_idle/max_win.mp4


def smooth(x):
    return max(0.0, min(1.0, x)) ** 2 * (3 - 2 * max(0.0, min(1.0, x)))


def build():
    stem = 'H1_croakus'
    out_dir = ART / 'dragonbones' / 'H1_croakus'
    out_dir.mkdir(parents=True, exist_ok=True)

    inset, seen = hph1.prior_masks()
    crown_only = seen  # crown + eye sockets, same footprint used for the painted plate
    base = bw.BASE.copy()
    crown_im_full = base.copy()
    crown_im_full[~crown_only] = 0
    crown_im, cl, ct = bbox_crop(Image.fromarray(crown_im_full))

    base_only = base.copy()
    base_only[crown_only] = 0
    base_im, bl, bt = bbox_crop(Image.fromarray(base_only))

    painted = np.load(WISE / '_hidden_plate.npy')
    alpha = np.load(WISE / '_hidden_alpha.npy')
    skin_full = base.copy()
    skin_full[:, :, :3] = np.clip(painted, 0, 255).astype(np.uint8)
    skin_full[:, :, 3] = np.rint(alpha * 255).astype(np.uint8)
    skin_im, sl, st = bbox_crop(Image.fromarray(skin_full))

    glow_im, gl, gt = bbox_crop(bw.GLOW)
    glint_im, il, it = bbox_crop(bw.GLINT)
    gold_im, gdl, gdt = bbox_crop(bw.gold(2.2))

    blink_images = {}
    for name in bw.EYES:
        img, xy = bw.eye_patch(name, 1.0)
        full = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0))
        full.paste(img, xy)
        blink_images[name] = bbox_crop(full)

    images = {'base': base_im, 'skin': skin_im, 'crown': crown_im,
              'glow': glow_im, 'glint': glint_im, 'gold': gold_im}
    for name, (img, _, _) in blink_images.items():
        images['blink_' + name] = img
    atlas, placements, aw_, ah_ = pack_atlas(list(images.items()))
    atlas.save(out_dir / f'{stem}_tex.png')
    write_tex_json(stem, placements, aw_, ah_, out_dir)

    bones = [bone('root'), bone('base', 'root'), bone('skin', 'root'), bone('crown', 'root'),
             bone('glow', 'root'), bone('glint', 'root'), bone('gold', 'root')]
    slots = [slot('base', 'base'), slot('skin', 'skin'), slot('crown', 'crown'),
             slot('glow', 'glow'), slot('glint', 'glint'), slot('gold', 'gold')]
    skin = [
        {'name': 'base', 'display': [display('base', bl, bt)]},
        {'name': 'skin', 'display': [display('skin', sl, st)]},
        {'name': 'crown', 'display': [display('crown', cl, ct)]},
        {'name': 'glow', 'display': [display('glow', gl, gt)]},
        {'name': 'glint', 'display': [display('glint', il, it)]},
        {'name': 'gold', 'display': [display('gold', gdl, gdt)]},
    ]
    for name, (img, l, t) in blink_images.items():
        bname = 'blink_' + name
        bones.append(bone(bname, 'root'))
        slots.append(slot(bname, bname))
        skin.append({'name': bname, 'display': [display(bname, l, t)]})

    def idle_frames():
        a = []
        for i in range(N):
            t = i / FPS
            p = max(0.0, 1 - abs(t - 1.48) / .58)
            a.append(smooth(p))
        return a

    def blink_curve(t):
        if .40 < t < 1.04:
            return smooth((t - .40) / .64)
        if 1.04 <= t <= 1.16:
            return 1.0
        if 1.16 < t < 1.60:
            return 1 - smooth((t - 1.16) / .44)
        return 0.0

    def gold_window(t):
        if 1.64 < t < 2.92:
            u = (t - 1.64) / (2.92 - 1.64)
            return smooth(min(u / .12, 1.0)) * (1 - smooth(max(0.0, (u - .55) / .45)))
        return 0.0

    animations = []
    idle_anim = {'name': 'idle', 'duration': N, 'playTimes': 0, 'bone': [],
                 'slot': [{'name': 'glint', 'colorFrame': color_frame(idle_frames())},
                          {'name': 'glow', 'colorFrame': color_frame([0.0] * N)},
                          {'name': 'gold', 'colorFrame': color_frame([0.0] * N)}]}
    for name in bw.EYES:
        idle_anim['slot'].append({'name': 'blink_' + name, 'colorFrame': color_frame([0.0] * N)})
    animations.append(idle_anim)

    win_anim = {'name': 'win', 'duration': N, 'playTimes': 1, 'bone': [],
                'slot': [{'name': 'glint', 'colorFrame': color_frame([0.0] * N)},
                         {'name': 'glow', 'colorFrame': color_frame([smooth(max(0.0, 1 - abs(i / FPS - 2.2) / .9)) for i in range(N)])},
                         {'name': 'gold', 'colorFrame': color_frame([gold_window(i / FPS) for i in range(N)])}]}
    for name in bw.EYES:
        win_anim['slot'].append({'name': 'blink_' + name, 'colorFrame': color_frame([blink_curve(i / FPS) for i in range(N)])})
    animations.append(win_anim)

    write_ske(stem, stem, FPS, bones, slots, skin, animations, {'x': 0, 'y': 0, 'width': 1024, 'height': 1024}, out_dir)
    print('H1 exported', out_dir)
    return out_dir, stem


if __name__ == '__main__':
    build()
