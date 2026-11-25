"""Reproducible static QA contact sheets. Labels are not part of asset art."""
from PIL import Image, ImageDraw, ImageFont

from audit import AMBS, BGS, HERE, PARTICLES, ROOT, SYMBOLS, XS, load

DARK = (12, 20, 27)
LIGHT = (241, 235, 222)
FONT = ImageFont.load_default(size=14)


def image(path):
    with Image.open(ROOT / path) as im:
        return im.convert('RGBA')


def sheet(name, tiles, cols, cell, matte=DARK):
    w,h=cell
    canvas=Image.new('RGB',(cols*w,((len(tiles)+cols-1)//cols)*h),(26,32,40))
    d=ImageDraw.Draw(canvas)
    for i,(label,im) in enumerate(tiles):
        x,y=(i%cols)*w,(i//cols)*h
        d.rectangle((x+2,y+2,x+w-3,y+h-20),fill=matte)
        im=im.copy()
        im.thumbnail((w-10,h-27),Image.Resampling.LANCZOS)
        canvas.paste(im,(x+(w-im.width)//2,y+2+(h-23-im.height)//2),im)
        d.text((x+6,y+h-18),label,fill='white',font=FONT)
    canvas.save(HERE/f'contact_{name}.jpg',quality=94,subsampling=0)


def generate(items):
    get=lambda id: image(items[id]['exports'][0]['path'])
    syms=[(id+' '+s.split('_',1)[1],get(id)) for id,s in SYMBOLS.items()]
    sheet('symbols',syms,6,(148,156))
    ui=[(id,get(id)) for id in ['F1','W1','P1','M1','U1','U2','B1','B2','G1','G2']]
    for label, stem in [('U2 hover','art/ui/U2_hover'),('U2 pressed','art/ui/U2_pressed'),('M1 empty','art/ui/M1_pip_empty_large'),('M1 charged','art/ui/M1_pip_charged_large')]:
        ui.append((label,image(stem+'.png')))
    for knob in ('fireball','swirl','toad','smoke'):
        ui.append(('W1 '+knob,image(f'art/ui/W1/icon_{knob}.png')))
    for tier in ('silver','gold','rainbow'):
        ui.append(('G2 '+tier,image(f'art/branding/G2_bigwin_{tier}_9slice.png')))
    ui.append(('Approved wordmark',image('art/branding/wordmark/CROAKMANCER_C_carved_banner_stacked.png')))
    ui += [('9-slice installation proof',image('art/ui/QA_9slice.png')),('G2 burst proof (labels added)',image('art/branding/QA_G2_burst.png'))]
    sheet('ui',ui,6,(172,150))
    land=[(id+' L',get(id)) for id in BGS]
    portrait=[(id+' P',image(f'art/backgrounds/portrait/{id}.png')) for id in BGS]
    comps=[('Base composite',image('art/backgrounds/compose_base.png')),('Bonus composite',image('art/backgrounds/compose_bonus.png')),('Stage 3 composite',image('art/backgrounds/compose_bonus_stage3.png')),('G3 L',get('G3')),('G3 P',image('art/branding/G3_loading_portrait.png'))]
    amb=load('art/ambient/ambient.json')
    fx=[]
    for key, row in amb.items():
        im=get(key); fw,fh=row['frameSize']
        fx.append((key+' '+AMBS[key],im.crop((fw*2,fh,fw*3,fh*2))))
    sheet('backgrounds',land+portrait+comps+fx,6,(178,140))
    v=[]
    for id,n in XS.items():
        j=load(f'art/vfx/{id}_{n}.json'); im=get(id)
        for idx in (j['frameCount']//3,j['frameCount']//2,2*j['frameCount']//3):
            f=j['frames'][idx]; label=id+' f'+str(idx)
            v.append((label,im.crop((f['x'],f['y'],f['x']+f['w'],f['y']+f['h']))))
    v.extend((p,image('art/vfx/particles/'+p+'.png')) for p in PARTICLES)
    sheet('vfx',v,6,(170,136))
