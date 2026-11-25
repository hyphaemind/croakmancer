"""Acceptance tests for the phase 6 generated files."""
import json
from collections import Counter
import subprocess
import unittest
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops
from psd_tools import PSDImage
from build_ui import ffmpeg_bin, nine
from phase6_painted import CARDS, TIERS, G2

HERE = Path(__file__).resolve().parent

class UI(unittest.TestCase):
    def test_slices_and_reel_window(self):
        path = HERE / 'slices.json'
        self.assertTrue(path.is_file(), 'No generated slice manifest')
        entries = json.loads(path.read_text())['assets']
        self.assertEqual(len(entries), 11)
        self.assertEqual({s for s in entries if s.startswith(G2)},
                         {f'{G2}{tier}_9slice' for tier in TIERS})
        for stem, entry in entries.items():
            for s, suffix in [(1, ''), (2, '_2x')]:
                p = HERE / entry.get('directory', '.') / f'{stem}{suffix}.png'
                im = Image.open(p)
                self.assertEqual(im.size, tuple(entry[str(s) + 'x']['size']))
                self.assertEqual(im.mode, 'RGBA')
                x, y, r, b = entry[str(s) + 'x']['insets']
                box = (x, y, im.width-r, im.height-b)
                if stem.startswith('F1'):
                    self.assertIsNone(im.getchannel('A').crop(box).getbbox())
                elif stem.startswith(G2):
                    self.assertEqual(entry['useAspect'],[4,1])
                    self.assertGreaterEqual(im.getchannel('A').getpixel((im.width//2, im.height//2)), 253)
                else:
                    self.assertEqual(im.getchannel('A').crop(box).getextrema(), (255, 255))
        for stem in ('QA_hud_mock', 'QA_buy_menu', 'QA_bigwin'):
            with Image.open(HERE / f'{stem}.png') as proof:
                self.assertEqual(proof.size, (1920, 1080))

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

    def test_wide_buttons_keep_native_texture(self):
        entries = json.loads((HERE/'slices.json').read_text())['assets']
        for state in ('normal', 'hover', 'pressed'):
            stem = f'U2_{state}_9slice'
            entry = entries[stem]
            self.assertEqual(entry['centerMode'],'tile-x')
            with Image.open(HERE/f'{stem}.png') as src:
                l, t, r, b = entry['1x']['insets']
                width = src.width-l-r
                wide = nine(src,(384,64),(l,t,r,b),center_mode=entry['centerMode'])
                center = np.asarray(src)[t:64-b,l:192-r]
                dest = np.asarray(wide)[t:64-b,l:384-r]
                np.testing.assert_array_equal(dest[:,:width],center)
                np.testing.assert_array_equal(dest[:,width:width*2],center)
                self.assertGreater(float(np.std(center[:,:,1])), 3)

    def check_painted_pair(self, directory, stem, size):
        for mul, suffix in ((1,''), (2,'_2x')):
            expected = tuple(n*mul for n in size)
            for tag in ('','_glow'):
                with Image.open(directory/f'{stem}{tag}{suffix}.png') as im:
                    self.assertEqual((im.mode,im.size), ('RGBA',expected))
                    self.assertIsNotNone(im.getchannel('A').getbbox())
                    self.assertEqual(im.getchannel('A').getpixel((0,0)),0)
        layered = PSDImage.open(directory/f'{stem}.psd')
        self.assertEqual(layered.size,tuple(n*2 for n in size))
        self.assertGreaterEqual(len(layered),2)
        self.assertEqual(layered[-1].name,'Additive glow')
        self.assertFalse(layered[-1].visible)

    def test_painted_pairs_and_title_space(self):
        buy, brand = (HERE.parent/k for k in ('buy_cards','branding'))
        for stem in CARDS:
            self.check_painted_pair(buy,stem,(320,480))
            with Image.open(buy/f'{stem}.png') as im:
                top = np.asarray(im.crop((52,40,268,117)))[:,:,:3]
                self.assertLess(float(np.percentile(top,99)),80)
        self.check_painted_pair(brand,'G1_emblem',(512,512))
        for tier in TIERS:
            self.check_painted_pair(brand,f'{G2}{tier}_9slice',(128,128))
        for icon in ('fireball','smoke','swirl'):
            self.check_painted_pair(HERE/'W1',f'icon_{icon}',(56,56))

    def check_motion(self, directory, stem, count, size, gif_size, frames_size):
        files = sorted((directory/'frames').glob('*.png'))
        self.assertEqual([p.name for p in files],[f'{n:04d}.png' for n in range(count)])
        subprocess.run(['git','check-ignore','-q',str(files[0])],cwd=HERE.parent.parent,check=True)
        for p in files:
            with Image.open(p) as im:
                self.assertEqual((im.mode,im.size),('RGBA',frames_size))
                im.verify()
        ffmpeg = Path(ffmpeg_bin())
        probe = ffmpeg.with_name('ffprobe'+ffmpeg.suffix)
        out = subprocess.check_output([str(probe),'-v','error','-count_frames','-select_streams','v:0',
                                       '-show_streams','-of','json',str(directory/f'{stem}.mp4')],text=True)
        stream = json.loads(out)['streams'][0]
        self.assertEqual((stream['width'],stream['height']),size)
        self.assertEqual((stream['codec_name'],stream['r_frame_rate']),('h264','60/1'))
        self.assertEqual(int(stream['nb_read_frames']),count)
        self.assertAlmostEqual(float(stream['duration']),count/60,places=4)
        with Image.open(directory/f'{stem}.gif') as gif:
            self.assertEqual(gif.size,gif_size)
            self.assertEqual(gif.n_frames,count*50//60)
            times = []
            for i in range(gif.n_frames):
                gif.seek(i)
                times.append(gif.info['duration'])
            self.assertEqual(sum(times),round(count/60*1000))

    def test_g2_burst(self):
        brand = HERE.parent/'branding'
        file = G2+'burst'
        motion = json.loads((brand/(file+'.json')).read_text())
        self.assertEqual((motion['fps'],motion['frameCount'],motion['durationSeconds']),(60,240,4))
        self.assertEqual(len(motion['poses']),240)
        self.assertEqual([b['tier'] for b in motion['tierBeats']],list(TIERS))
        self.assertEqual(max(p['scale'] for p in motion['poses']) > 1.08,True)
        self.assertEqual(motion['poses'][-1]['tier'],'rainbow')
        self.assertTrue(motion['emptyCenter'])
        count = Counter((p['kind'],p['tier']) for p in motion['particles'])
        for i, b in enumerate(motion['tierBeats']):
            self.assertEqual((count['coin',i],count['toad',i]),(b['coins'],b['toads']))
        self.check_motion(brand,file,240,(768,432),(576,324),(768,432))

    def test_media_wheel(self):
        self.check_motion(HERE/'W1','spin',192,(448,448),(320,320),(224,224))

if __name__ == '__main__':
    unittest.main()
