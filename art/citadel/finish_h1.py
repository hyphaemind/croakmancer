"""Assemble the three audition picks on one registered lily-crown frame.
Prerequisites: Pillow; Node with @resvg/resvg-js (or set RESVG_MODULE).
"""
from pathlib import Path
import os, re, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
RAW = HERE.parent / '_raw' / 'v3b'
PICKS = [('stoic', 1, (47, 48, 250, 276)), ('wise', 2, (18, 33, 280, 299)), ('imperious', 4, (33, 31, 282, 294))]

def raster(svg):
    import io
    js = "const fs=require('fs');const {Resvg}=require(process.env.RESVG_MODULE||'@resvg/resvg-js');process.stdout.write(new Resvg(fs.readFileSync(0)).render().asPng())"
    data = subprocess.run(['node','-e',js],input=svg.encode(),capture_output=True,check=True).stdout
    return Image.open(io.BytesIO(data)).convert('RGBA')

def font(n,serif=False):
    for f in (('georgia.ttf' if serif else 'segoeui.ttf'),('DejaVuSerif.ttf' if serif else 'DejaVuSans.ttf')):
        try: return ImageFont.truetype(f,n)
        except OSError: pass
    return ImageFont.load_default()

def main():
    frame_src=(HERE/'lily-frame.svg').read_text(); frame=raster(frame_src)
    aperture=re.search(r'<path id="aperture" d="([^"]+)"',frame_src)
    if not aperture: raise ValueError('Missing named aperture in lily-frame.svg')
    path=aperture.group(1)
    shape=raster(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="1024" height="1024"><path d="{path}" fill="white"/></svg>').getchannel('A')
    crest=raster((HERE/'crest.svg').read_text()); crest.save(HERE/'crest.png')
    plate=Image.new('RGB',(1192,734),'#0c1c1b');d=ImageDraw.Draw(plate)
    d.text((32,24),'THE LILY CROWN',font=font(38,True),fill='#f4dda6'); d.text((35,86),'KING CROAKUS THE UNBLINKING   /   CASTING FOLIO  I',font=font(16),fill='#b0c9b3')
    d.line((35,121,1157,121),fill='#917642',width=1);d.text((35,567),'NATIVE REEL SIZE',font=font(13),fill='#cdb980')
    for i,(m,n,box) in enumerate(PICKS):
        im=Image.open(RAW/f'H1_{m}_{n}.png').convert('RGBA'); w,h=im.size
        # Map the interior of the original painted frame to the common lancet.
        left,top,right,bottom=box
        # sample boundaries of viewport x=24..232 / y=18..226
        sx=(right-left)/208; sy=(bottom-top)/208
        crop=((left-24*sx)*w/300,(top-18*sy)*h/300,(left+(256-24)*sx)*w/300,(top+(256-18)*sy)*h/300)
        im=im.transform((1024,1024),Image.Transform.EXTENT,crop,Image.Resampling.BICUBIC);im.putalpha(shape);im.alpha_composite(frame)
        badge=crest.resize((113,120),Image.Resampling.LANCZOS);im.alpha_composite(badge,((1024-badge.width)//2,1)); im.save(HERE/f'H1_{m}.png')
        small=im.resize((128,128),Image.Resampling.LANCZOS);small.save(HERE/f'H1_{m}_128.png')
        x=34+i*390; d.text((x,141),f'0{i+1}    /    {m.upper()}',font=font(21),fill='#f1dfb9'); med=im.resize((356,356),Image.Resampling.LANCZOS);plate.paste(med,(x+5,183),med);plate.paste(small,(x+122,585),small)
    plate.save(HERE/'H1_review.jpg',quality=95,subsampling=0)

if __name__=='__main__': main()
