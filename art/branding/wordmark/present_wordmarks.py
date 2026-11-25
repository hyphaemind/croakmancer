
"""Present the CROAKMANCER wordmark options: dark, light, lobby tile, small-size check."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter
H=Path(__file__).resolve().parent; O=H/'out'; C=H.parent.parent/'citadel'
OPTS=[('A_royal_capitals','A  Royal Capitals'),('B_gothic_charter','B  Gothic Charter'),('C_carved_banner','C  Carved Banner'),('C_carved_banner_stacked','C  Carved Banner, stacked (chosen)')]
def trim(im,pad=36):
    b=im.getchannel('A').point(lambda a:255 if a>8 else 0).getbbox(); im=im.crop(b)
    out=Image.new('RGBA',(im.width+2*pad,im.height+2*pad)); out.alpha_composite(im,(pad,pad)); return out
def fit(im,w=None,h=None):
    r=min(w/im.width if w else 9e9,h/im.height if h else 9e9); return im.resize((max(1,round(im.width*r)),max(1,round(im.height*r))),Image.Resampling.LANCZOS)
def bg_dark(w,h):
    g=Image.new('RGBA',(w,h),(12,26,22,255)); d=ImageDraw.Draw(g)
    for i in range(0,h,2): d.line((0,i,w,i),fill=(12+i*10//h,26+i*14//h,22+i*10//h,255))
    return g
def bg_light(w,h): return Image.new('RGBA',(w,h),(238,227,199,255))
hall=Image.open(C/'board-hall-1.webp').convert('RGBA'); king=Image.open(C/'H1_wise.png').convert('RGBA')
def tile(mark,size=300):
    t=hall.copy(); s=max(size/t.width,size/t.height); t=t.resize((round(t.width*s),round(t.height*s)),Image.Resampling.LANCZOS)
    t=t.crop(((t.width-size)//2,(t.height-size)//2,(t.width-size)//2+size,(t.height-size)//2+size)); t=ImageEnhance.Brightness(t).enhance(.55)
    v=Image.new('L',(size,size),0); ImageDraw.Draw(v).ellipse((-size*.2,-size*.25,size*1.2,size*1.05),fill=255); v=v.filter(ImageFilter.GaussianBlur(size/8))
    dark=Image.new('RGBA',(size,size),(4,12,10,255)); t=Image.composite(t,dark,v)
    k=fit(king,h=round(size*.66)); t.alpha_composite(k,((size-k.width)//2,round(size*.02)))
    m=fit(mark,w=round(size*.94),h=round(size*.42)); t.alpha_composite(m,((size-m.width)//2,size-m.height-round(size*.03)))
    return t
def font(n):
    for f in ('segoeui.ttf','DejaVuSans.ttf'):
        try: return ImageFont.truetype(f,n)
        except OSError: pass
    return ImageFont.load_default()
rows=[]
for key,label in OPTS:
    mark=trim(Image.open(O/f'CROAKMANCER_{key}.png').convert('RGBA'))
    mark.save(H/f'CROAKMANCER_{key}.png')
    for name,bg in (('dark',bg_dark),('light',bg_light)):
        m=fit(mark,w=1100); c=bg(1200,m.height+100); c.alpha_composite(m,(50,50)); c.convert('RGB').save(H/f'CROAKMANCER_{key}_{name}.png')
    t=tile(mark); t.convert('RGB').save(H/f'CROAKMANCER_{key}_tile300.png')
    rows.append((label,mark,t))
em=Image.open(O/'CROAKMANCER_emblem_textfree_512.png').convert('RGBA'); em.save(H/'CROAKMANCER_emblem_textfree_512.png')
# Review sheet: dark | light | 300 tile | 150 tile | 96 px wide mark (readability floor)
W=1880; RH=330; sh=Image.new('RGB',(W,RH*3+70),(20,24,23)); d=ImageDraw.Draw(sh)
d.text((20,18),'CROAKMANCER wordmark directions   /   dark   /   light   /   lobby tile 300   /   150   /   mark at 120 px wide',font=font(20),fill=(235,220,180))
for i,(label,mark,t) in enumerate(rows):
    y=60+i*RH; d.text((20,y),label,font=font(22),fill=(245,230,190))
    for j,bg in enumerate((bg_dark,bg_light)):
        m=fit(mark,w=560,h=250); c=bg(600,280); c.alpha_composite(m,((600-m.width)//2,(280-m.height)//2)); sh.paste(c.convert('RGB'),(20+j*620,y+34))
    sh.paste(t.convert('RGB'),(1260,y+10)); sh.paste(t.resize((150,150),Image.Resampling.LANCZOS).convert('RGB'),(1580,y+10))
    s=fit(mark,w=120); c=bg_light(150,s.height+20); c.alpha_composite(s,(15,10)); sh.paste(c.convert('RGB'),(1580,y+180))
sh.save(H/'CROAKMANCER_wordmark_options.jpg',quality=93)
print('ok',[r[1].size for r in rows],em.size)
