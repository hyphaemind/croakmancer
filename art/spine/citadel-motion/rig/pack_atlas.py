"""Pack all region images IM{} from build_rig into one atlas page + .atlas file."""
from pathlib import Path
import math
from PIL import Image
import build_rig as B

OUT = Path(__file__).resolve().parent

def pack():
    B.wise(); B.h2(); B.h3(); B.h4(); B.h5()
    items = sorted(B.IM.items(), key=lambda kv: -kv[1].size[1])
    # Shelf pack.
    page_w = 4096
    x = y = row_h = 0
    pad = 2
    placements = []
    for name, im in items:
        w, h = im.size
        if x + w + pad > page_w:
            x = 0; y += row_h + pad; row_h = 0
        placements.append((name, im, x, y))
        x += w + pad
        row_h = max(row_h, h)
    page_h = 1
    while page_h < y + row_h: page_h *= 2
    while page_w < max(p[2] + p[1].width for p in placements): page_w *= 2
    sheet = Image.new('RGBA', (page_w, page_h), (0, 0, 0, 0))
    lines = ['images.png', 'size: %d,%d' % (page_w, page_h), 'format: RGBA8888', 'filter: Linear,Linear', 'repeat: none']
    for name, im, x, y in placements:
        sheet.paste(im, (x, y), im)
        w, h = im.size
        lines += [name, '  rotate: false', f'  xy: {x}, {y}', f'  size: {w}, {h}',
                  f'  orig: {w}, {h}', '  offset: 0, 0', '  index: -1']
    img_dir = OUT / 'images'
    img_dir.mkdir(exist_ok=True)
    sheet.save(img_dir / 'images.png')
    (OUT / 'images.atlas').write_text('\n'.join(lines) + '\n', encoding='utf8')
    print('packed', len(placements), 'regions into', sheet.size)

if __name__ == '__main__':
    pack()
