"""Export the premium H1-H5 rigs to DragonBones 5.5 projects.

For each character: a root bone, a static 'frame' bone/slot, a static 'base' bone/slot
(the clean plate with the moving part's resting footprint painted in, from Part 1), a
'part' bone (pivoted at the same point used by the python rig's own pose math) carrying
the moving cutout, and 1-2 'glow' slots reusing the rig's own additive light plates.
H1 has no moving part (the crown never lifts in the approved choreography) but keeps a
static 'crown' bone/slot plus 'blink' eyelid overlays and 'glint'/'glow'/'gold' fx slots.

Animations 'idle' and 'win' are baked frame-by-frame (one DragonBones keyframe per
source frame, duration 1) directly from the exact same python pose/curve functions
used to render the approved MP4 previews (bucket_motion, chair_motion, part_pose,
curves, the pulse/flare intensity formulas), so DragonBones playback at the rig's
native frame rate reproduces the shipped clips as closely as a skeletal 2D format
allows. See README.md (Spanish) per character folder for what was approximated.

Run: C:/Users/Garza/hyphaemind/.venv-art/Scripts/python.exe -B export_dragonbones.py
"""
import json
import math
import sys
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent               # art/dragonbones
ART = HERE.parent
PREMIUMS = ART / 'citadel' / 'premiums'
WISE = ART / 'citadel' / 'wise-production'
sys.path.insert(0, str(PREMIUMS))
from production_common import Rig, bucket_motion, chair_motion, curves, eyes_patch  # noqa: E402

AA = Image.Resampling.LANCZOS
PAD = 2
MAXTEX = 2048


def bbox_crop(im):
    box = im.getchannel('A').getbbox()
    if not box:
        box = (0, 0, 1, 1)
    return im.crop(box), box[0], box[1]


def smooth01(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


# --------------------------------------------------------------------------- atlas
def pack_atlas(images):
    """images: list of (name, PIL RGBA). Shelf-pack with PAD px gaps, max MAXTEX wide."""
    items = sorted(images, key=lambda kv: -kv[1].height)
    x = y = shelf_h = 0
    placements = {}
    for name, im in items:
        w, h = im.size
        if x + w + PAD > MAXTEX:
            x = 0
            y += shelf_h + PAD
            shelf_h = 0
        placements[name] = (x, y, w, h)
        x += w + PAD
        shelf_h = max(shelf_h, h)
    atlas_h = y + shelf_h + PAD
    atlas_h = min(((atlas_h + 3) // 4) * 4, MAXTEX)
    assert atlas_h <= MAXTEX, f'atlas too tall: {atlas_h}'
    atlas = Image.new('RGBA', (MAXTEX, atlas_h), (0, 0, 0, 0))
    for name, im in items:
        x0, y0, w, h = placements[name]
        atlas.paste(im, (x0, y0))
    # Trim unused width on the right to keep the png reasonably small (still <=2048).
    used_w = max(x0 + w for x0, y0, w, h in placements.values())
    used_w = min(MAXTEX, ((used_w + 3) // 4) * 4)
    atlas = atlas.crop((0, 0, used_w, atlas_h))
    return atlas, placements, used_w, atlas_h


def write_tex_json(stem, placements, w, h, out_dir):
    subs = [{'name': name, 'x': x, 'y': y, 'width': ww, 'height': hh}
            for name, (x, y, ww, hh) in placements.items()]
    data = {'name': stem, 'imagePath': stem + '_tex.png', 'width': w, 'height': h, 'SubTexture': subs}
    (out_dir / f'{stem}_tex.json').write_text(json.dumps(data, indent=1), encoding='utf-8')


# --------------------------------------------------------------------------- DB helpers
def bone(name, parent=None, x=0.0, y=0.0):
    b = {'name': name}
    if parent:
        b['parent'] = parent
    if x or y:
        b['transform'] = {'x': round(x, 2), 'y': round(y, 2)}
    return b


def slot(name, parent, blend=None):
    s = {'name': name, 'parent': parent}
    if blend:
        s['blendMode'] = blend
    return s


def display(name, left, top, pivot_x=0.0, pivot_y=0.0):
    return {'name': name, 'type': 'image',
            'transform': {'x': round(left - pivot_x, 2), 'y': round(top - pivot_y, 2)},
            'pivot': {'x': 0, 'y': 0}}


def translate_frame(seq):
    """seq: list of (dx,dy). One DB keyframe per entry, duration 1."""
    return [{'duration': 1, 'tweenEasing': 0, 'x': round(dx, 3), 'y': round(dy, 3)} for dx, dy in seq]


def rotate_frame(seq_deg):
    return [{'duration': 1, 'tweenEasing': 0, 'rotate': round(math.radians(a), 5)} for a in seq_deg]


def scale_frame(seq):
    return [{'duration': 1, 'tweenEasing': 0, 'x': round(sx, 4), 'y': round(sy, 4)} for sx, sy in seq]


def color_frame(alphas):
    return [{'duration': 1, 'tweenEasing': 0, 'color': {'aM': int(round(max(0, min(1, a)) * 100))}} for a in alphas]


def display_frame(flags):
    """flags: list of bool (visible). value 0 = show display 0, -1 = hide."""
    return [{'duration': 1, 'value': 0 if v else -1} for v in flags]


def write_ske(stem, armature_name, frame_rate, bones, slots, skin_entries, animations, aabb, out_dir):
    data = {
        'frameRate': frame_rate, 'name': stem, 'version': '5.5', 'compatibleVersion': '5.5',
        'armature': [{
            'name': armature_name, 'frameRate': frame_rate, 'type': 'Armature', 'aabb': aabb,
            'bone': bones, 'slot': slots,
            'skin': [{'name': '', 'slot': skin_entries}],
            'animation': animations,
        }],
    }
    (out_dir / f'{stem}_ske.json').write_text(json.dumps(data, indent=1), encoding='utf-8')


# --------------------------------------------------------------------------- per-hid build
HID_META = {
    'H2': {'name': 'ignatia', 'pivot': (343, 566), 'glow_names': ['glow_flame', 'glow_cheek']},
    'H3': {'name': 'grimsby', 'pivot': (785, 607), 'glow_names': ['glow_eyes_grimsby', 'glow_eyes_chair']},
    'H4': {'name': 'mossbeard', 'pivot': (487, 641), 'glow_names': ['glow_windows', 'glow_spores']},
    'H5': {'name': 'gerald', 'pivot': (514, 210), 'glow_names': ['glow_cloudedge', 'glow_nightskin']},
}
LENGTH = {'idle': 90, 'win': 60}
FPS = 30


def h2_h5_frame_poses(hid, kind, n):
    """Return list of (dx,dy,angle_deg,sx,sy) for the 'part' bone, per source frame."""
    out = []
    for i in range(n):
        if kind == 'idle':
            out.append((0.0, 0.0, 0.0, 1.0, 1.0))
            continue
        if hid == 'H2':
            p = bucket_motion(i)
            pose = Rig.part_pose(DummySelf('H2'), p)
        elif hid == 'H3':
            pose = chair_motion(i)
        elif hid == 'H5':
            hold = i if i != 15 else 14
            p = curves(hold, [(0, 0), (6, -.13), (14, 1.07), (15, 1.07), (23, .91), (34, .57), (47, 0), (59, 0)])
            pose = Rig.part_pose(DummySelf('H5'), p)
        else:
            raise ValueError(hid)
        out.append((pose['dx'], pose['dy'], pose.get('angle', 0), pose['sx'], pose['sy']))
    return out


class DummySelf:
    """part_pose() only reads self.id; avoid building a full Rig twice."""
    def __init__(self, hid):
        self.id = hid


def h4_scale_seq(kind, n):
    out = []
    for i in range(n):
        if kind == 'idle':
            cycle = math.sin(math.pi * i / (n - 1)) ** 2
            p = .21 * cycle
        else:
            hold = i if i != 15 else 14
            p = curves(hold, [(0, 0), (6, -.17), (14, 1.12), (15, 1.12), (23, .86), (28, .66), (34, .32), (40, .065), (48, 0), (59, 0)])
            p *= 1.03
        amt = .15 * p
        out.append((1 + amt, 1 + amt * .85))
    return out


def glow_alpha_seq(hid, kind, n):
    out0, out1 = [], []
    for i in range(n):
        idle = kind == 'idle'
        pulse = math.sin(math.pi * i / (n - 1)) ** 2 if idle else 0.0
        if hid == 'H5':
            flare = 0.0 if idle else curves(i, [(0, 0), (7, 0), (14, 1), (15, 1), (23, .93), (34, .63), (53, 0), (59, 0)])
        else:
            flare = 0.0 if idle else curves(i, [(0, 0), (7, 0), (14, 1), (15, 1), (23, .68), (34, .26), (53, 0), (59, 0)])
        if hid == 'H2':
            flicker = (.68 + .32 * math.sin(i * .72) ** 2) * (pulse * .53 + flare * .75)
            out0.append(flicker)
            out1.append(pulse * .44 + flare * 2.80)
        elif hid == 'H3':
            v = pulse * (.33 + .19 * math.sin(i * .15) ** 2)
            chair_flare = 0.0 if idle else curves(i, [(0, 0), (11, 0), (17, .65), (20, 1), (22, 1), (25, .68), (29, .30), (39, 0), (59, 0)])
            out0.append(v + flare * 1.23)
            out1.append(v + chair_flare * 2.0)
        elif hid == 'H4':
            out0.append(.39 * pulse + 2.32 * flare)
            out1.append(.32 * pulse)
        else:  # H5
            out0.append(.35 * pulse + .35 * flare)
            out1.append(.50 * pulse)
    return out0, out1


def build_h2_h5(hid):
    meta = HID_META[hid]
    stem = f'{hid}_{meta["name"]}'
    rig = Rig(hid)
    out_dir = ART / 'dragonbones' / f'{hid}_{meta["name"]}'
    out_dir.mkdir(parents=True, exist_ok=True)

    frame_im, fl, ft = bbox_crop(rig.frame)
    hidden = rig.clean if rig.clean is not None else rig.rgb
    base_full = Image.fromarray(hidden.astype(np.uint8)).convert('RGBA')
    base_full.putalpha(rig.ap)
    base_im, bl, bt = bbox_crop(base_full)
    part_im, pl, pt = bbox_crop(rig.part)
    glow_ims = [bbox_crop(img) for _, img in rig.static]

    images = {'frame': frame_im, 'base': base_im, 'part': part_im}
    for name, (img, _, _) in zip(meta['glow_names'], glow_ims):
        images[name] = img
    atlas, placements, aw, ah = pack_atlas(list(images.items()))
    atlas.save(out_dir / f'{stem}_tex.png')
    write_tex_json(stem, placements, aw, ah, out_dir)

    pu, pv = meta['pivot']
    bones = [bone('root'), bone('frame', 'root'), bone('base', 'root'), bone('part', 'root', pu, pv)]
    slots = [slot('frame', 'frame'), slot('base', 'base'), slot('part', 'part')]
    skin = [
        {'name': 'frame', 'display': [display('frame', fl, ft)]},
        {'name': 'base', 'display': [display('base', bl, bt)]},
        {'name': 'part', 'display': [display('part', pl, pt, pu, pv)]},
    ]
    for gname, (img, gl, gt) in zip(meta['glow_names'], glow_ims):
        bones.append(bone(gname, 'root'))
        slots.append(slot(gname, gname, blend=None))
        skin.append({'name': gname, 'display': [display(gname, gl, gt)]})

    animations = []
    for kind, dbname in (('idle', 'idle'), ('win', 'win')):
        n = LENGTH[kind]
        poses = h2_h5_frame_poses(hid, kind, n) if hid != 'H4' else None
        anim = {'name': dbname, 'duration': n, 'playTimes': 0 if kind == 'idle' else 1}
        bone_tl = []
        if hid == 'H4':
            seq = h4_scale_seq(kind, n)
            bone_tl.append({'name': 'part', 'scaleFrame': scale_frame(seq)})
        else:
            bone_tl.append({'name': 'part', 'translateFrame': translate_frame([(dx, dy) for dx, dy, *_ in poses]),
                             'rotateFrame': rotate_frame([a for _, _, a, _, _ in poses]),
                             'scaleFrame': scale_frame([(sx, sy) for *_, sx, sy in poses])})
        anim['bone'] = bone_tl
        a0, a1 = glow_alpha_seq(hid, kind, n)
        anim['slot'] = [
            {'name': meta['glow_names'][0], 'colorFrame': color_frame(a0)},
            {'name': meta['glow_names'][1], 'colorFrame': color_frame(a1)},
        ]
        if hid == 'H5' and kind == 'idle':
            blink = [curves(i, [(0, 0), (38, 0), (42, 1), (43, 1), (49, 0), (89, 0)]) for i in range(n)]
            if any(blink):
                blink_im, bbl, bbt = bbox_crop(eyes_patch(rig.rgb, 1.0))
                images['blink'] = blink_im
                bones.append(bone('blink', 'root'))
                slots.append(slot('blink', 'blink'))
                skin.append({'name': 'blink', 'display': [display('blink', bbl, bbt)]})
                anim['slot'].append({'name': 'blink', 'colorFrame': color_frame(blink)})
        animations.append(anim)

    # Re-pack if we added the blink display after the first pack (H5 idle only).
    if 'blink' in images and 'blink' not in placements:
        atlas, placements, aw, ah = pack_atlas(list(images.items()))
        atlas.save(out_dir / f'{stem}_tex.png')
        write_tex_json(stem, placements, aw, ah, out_dir)

    write_ske(stem, stem, FPS, bones, slots, skin, animations, {'x': 0, 'y': 0, 'width': 1024, 'height': 1024}, out_dir)
    print(hid, 'exported', out_dir)
    return out_dir, stem


if __name__ == '__main__':
    for h in ('H2', 'H3', 'H4', 'H5'):
        build_h2_h5(h)
