"""Acceptance tests for the phase 6 generated files."""
import json
import unittest
from pathlib import Path
from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent

class UI(unittest.TestCase):
    def test_slices_and_reel_window(self):
        path = HERE / 'slices.json'
        self.assertTrue(path.is_file(), 'No generated slice manifest')
        entries = json.loads(path.read_text())['assets']
        self.assertEqual(len(entries), 7)
        for stem, entry in entries.items():
            for s, suffix in [(1, ''), (2, '_2x')]:
                im = Image.open(HERE / f'{stem}{suffix}.png')
                self.assertEqual(im.size, tuple(entry[str(s) + 'x']['size']))
                self.assertEqual(im.mode, 'RGBA')
                x, y, r, b = entry[str(s) + 'x']['insets']
                box = (x, y, im.width-r, im.height-b)
                if stem.startswith('F1'):
                    self.assertIsNone(im.getchannel('A').crop(box).getbbox())
                else:
                    self.assertEqual(im.getchannel('A').crop(box).getextrema(), (255, 255))
        with Image.open(HERE / 'QA_hud_mock.png') as hud:
            self.assertEqual(hud.size, (1920, 1080))

    def test_candles_and_buttons(self):
        for suffix, mul in [('', 1), ('_2x', 2), ('_large', 2), ('_large_2x', 4)]:
            for state in ['empty', 'charged', 'charged_glow']:
                im = Image.open(HERE / f'M1_pip_{state}{suffix}.png')
                self.assertEqual(im.size, (20*mul, 32*mul))
                self.assertIsNotNone(im.getchannel('A').getbbox())
        n, h, p = [Image.open(HERE / f'U2_{key}.png') for key in ('normal','hover','pressed')]
        self.assertEqual(n.size, (192,64))
        self.assertIsNotNone(ImageChops.difference(n.convert('RGB'),h.convert('RGB')).getbbox())
        p_box, n_box = p.getchannel('A').getbbox(), n.getchannel('A').getbbox()
        assert p_box is not None and n_box is not None
        self.assertEqual(p_box[1], n_box[1]+2)
        for stem in ('F1_reel_frame_9slice_glow','U2_hover_glow','U2_hover_9slice_glow'):
            for suffix in ('','_2x'):
                with Image.open(HERE / (stem+suffix+'.png')) as im:
                    self.assertIsNotNone(im.getchannel('A').getbbox())

    def test_wheel_timing_and_layers(self):
        d = HERE / 'W1'
        path = d / 'spin.json'
        self.assertTrue(path.is_file(), 'No generated wheel rig manifest')
        t = json.loads(path.read_text())
        self.assertEqual(t['fps'], 60)
        self.assertEqual(t['pivotPx']['1x'], [112, 112])
        self.assertEqual(len(list((d / 'frames').glob('*.png'))), t['frameCount'])
        self.assertGreaterEqual(len(t['tickFrames']), 8)
        self.assertGreater(t['poses'][t['beats']['overshoot']]['clockwiseDeg'], t['poses'][t['beats']['settle']]['clockwiseDeg'])
        self.assertGreater(t['poses'][t['beats']['flarePeak']]['flare'], 0.8)
        for file in t['wheelLayers']:
            for suffix, size in [('',224),('_2x',448)]:
                im = Image.open(d / (file+suffix+'.png'))
                self.assertEqual(im.size, (size,size))
                self.assertIsNotNone(im.getchannel('A').getbbox())
        for icon in t['segments']:
            for suffix, size in [('',56),('_2x',112)]:
                with Image.open(d / ('icon_'+icon+suffix+'.png')) as im:
                    self.assertEqual(im.size, (size,size))
        self.assertTrue((d / 'spin.mp4').stat().st_size > 0)
        self.assertTrue((d / 'spin.gif').stat().st_size > 0)

if __name__ == '__main__':
    unittest.main()
