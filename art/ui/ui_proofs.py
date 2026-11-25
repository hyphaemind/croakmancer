"""Proof-only layout and typography. Never rendered into production textures."""
import os
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def serif(px, bold=False):
    roots=[Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts',Path('/usr/share/fonts/truetype/dejavu')]
    files=('georgiab.ttf','timesbd.ttf','DejaVuSerif-Bold.ttf') if bold else ('georgia.ttf','times.ttf','DejaVuSerif.ttf')
    for root in roots:
        for f in files:
            if (root/f).is_file():
                return ImageFont.truetype(str(root/f),px)
    return ImageFont.load_default(size=px)


def text(im, xy, words, px=24, fill='#f3deaa', bold=False, anchor=None):
    ImageDraw.Draw(im).text(xy,words,font=serif(px,bold),fill=fill,anchor=anchor,
                              stroke_width=1 if px>21 else 0,stroke_fill='#141420')


def load(path):
    with Image.open(path) as im:
        return im.convert('RGBA')


def proofs(kit,assets,wheel,banners):
    out=kit.OUT
    f1,u1,p1,m1=kit.FRAME_IDS
    files=sorted((kit.CITADEL/'symbols').glob('*_128.png'))+sorted((kit.CITADEL/'premiums').glob('*_128.png'))
    syms=[load(p) for p in files if p.name[0:1] in 'LHST' and p.name[1:2] in '12345_']
    def sliced(im,key,xy,size):
        base,ins=assets[key]
        im.alpha_composite(kit.nine(base,size,ins,center_mode='tile-x' if key.startswith('U2') else 'stretch'),xy)
    def board(rows):
        w,h=768,rows*128
        im=Image.new('RGBA',(w+64,h+64));d=ImageDraw.Draw(im)
        d.rounded_rectangle((9,9,im.width-10,im.height-10),radius=22,fill='#161721')
        d.rectangle((27,27,w+36,h+36),fill='#82613d')
        d.rectangle((29,29,w+34,h+34),fill='#11131b')
        for iy in range(rows):
            for ix in range(6):
                x,y=32+ix*128,32+iy*128
                d.rectangle((x,y,x+127,y+127),fill=('#242a31','#292736')[(ix+iy)%2],outline='#513d31')
                im.alpha_composite(syms[(ix+iy*4+(iy*ix)%3)%len(syms)],(x,y))
        sliced(im,f1,(0,0),im.size)
        return im
    def candles(im,x,y,w,charged,large):
        suffix='_large' if large else ''
        states={name:load(out/f'M1_pip_{name}{suffix}.png') for name in ('charged','charged_glow','empty')}
        for i in range(9):
            pip=states['charged' if i<charged else 'empty']
            ix=round(x+(i+0.5)*w/9-pip.width/2)
            im.alpha_composite(pip,(ix,y))
            if i<charged:
                region=im.crop((ix,y,ix+pip.width,y+pip.height))
                im.paste(kit.additive(region,states['charged_glow'],0.42),(ix,y))
    qa=Image.new('RGBA',(2616,1515),'#191a28')
    text(qa,(36,21),'F1 / 9-slice reel frame at native 128 px cells',30,bold=True)
    for i,n in enumerate((5,6,7)):
        x=36+i*856
        text(qa,(x,69),f'6 x {n}  /  768 x {n*128} px inner',22)
        qa.alpha_composite(board(n),(x,102))
    text(qa,(36,1080),'Panels at small, medium and wide / native pixels',27,bold=True)
    layout=[(u1,'U1 / menu panel',[(138,90),(228,117),(390,104)]),
            (p1,'P1 / Royal Hoard',[(138,90),(228,117),(390,104)]),
            (m1,'M1 / Backfire Candles',[(218,56),(336,76),(552,76)])]
    for ix,(key,label,sizes) in enumerate(layout):
        x=36+ix*856;y=1159
        text(qa,(x,1120),label,25)
        for j,(w,h) in enumerate(sizes):
            sliced(qa,key,(x,y),(w,h))
            text(qa,(x+w+12,y+8),f'{w} x {h}',17,fill='#bdb7b3')
            if ix==1:
                text(qa,(x+w//2,y+h//2),['3','128','1,280'][j],28,bold=True,anchor='mm')
            if ix==2:
                candles(qa,x+13,y+(h-32)//2,w-26,[0,5,9][j],False)
            y+=h+15
    kit.save(qa.convert('RGB'),out/'QA_9slice.png')

    qa=Image.new('RGBA',(1080,544),'#1d1d29')
    text(qa,(33,20),'U2 / interaction states and tiled wide button',30,bold=True)
    text(qa,(33,63),'192 x 64 native; 384 x 64 wide. Copy drawn here only.',18,fill='#bdb7b3')
    for j,(state,label) in enumerate(zip(kit.STATES,['Cast','Autoplay','Buy bonus'])):
        y=102+j*128; offset=2 if state=='pressed' else 0
        source=load(out/f'U2_{state}.png')
        text(qa,(34,y),state.capitalize(),21)
        qa.alpha_composite(source,(34,y+29))
        text(qa,(130,y+60+offset),label,22,bold=True,anchor='mm')
        sliced(qa,'U2_'+state+'_9slice',(282,y+29),(384,64))
        text(qa,(474,y+60+offset),label,22,bold=True,anchor='mm')
        d=ImageDraw.Draw(qa); x0=716; y0=y+22
        for r in range(5):
            for c in range(15):
                x1=x0+c*16;y1=y0+r*16
                d.rectangle((x1,y1,x1+15,y1+15),fill=('#8d8993','#e4dfd5')[(r+c)%2])
        qa.alpha_composite(source,(740,y+29))
    kit.save(qa.convert('RGB'),out/'QA_buttons.png')

    yy,xx=np.mgrid[:1080,:1920]; r=np.hypot((xx-966)/1170,(yy-465)/810)
    ambient=(1-kit.smooth(r))*18; bands=(1+np.cos(xx/32))*1.1*np.clip(r,0,1)
    stone=np.dstack((15+ambient*.62+bands,16+ambient*.83+bands,25+ambient*.96+bands))
    hud=kit.rgba(stone,np.full(r.shape,255)); d=ImageDraw.Draw(hud)
    d.rectangle((0,943,1919,1079),fill='#141620'); d.line((0,943,1919,943),fill='#796240',width=2)
    text(hud,(254,119),'Croakmancer',42,bold=True,anchor='mm')
    text(hud,(254,160),'HUD layout proof',19,fill='#b7aca6',anchor='mm')
    hud.alpha_composite(board(5),(544,220))
    hud.alpha_composite(wheel,(848,5))
    text(hud,(1108,104),'Hex Wheel',22,fill='#c1b5a0')
    sliced(hud,u1,(65,326),(384,463))
    judge=load(kit.ART/'symbols'/'H1_croakus_2x.png')
    bb=judge.getchannel('A').getbbox()
    if bb:
        judge=judge.crop(bb)
    judge.thumbnail((333,355),kit.L)
    hud.alpha_composite(judge,(257-judge.width//2,372))
    text(hud,(257,748),'Croakus / The Judge',25,bold=True,anchor='mm')
    sliced(hud,p1,(1432,330),(412,252))
    for title,y,px in [('Royal Hoard',384,29),('128',452,49),('Hex Toads banked',524,21)]:
        text(hud,(1638,y),title,px,bold=px>22,anchor='mm')
    text(hud,(1638,660),'Backfire Candles',28,bold=True,anchor='mm')
    sliced(hud,m1,(1432,686),(412,109))
    candles(hud,1450,707,376,5,True)
    text(hud,(1638,825),'5 / 9',22,anchor='mm')
    for name,amount,x in [('Bet','2.00',64),('Balance','1,280.00',244)]:
        sliced(hud,u1,(x,965),(166,78))
        text(hud,(x+83,988),name,19,fill='#c2baab',anchor='mm')
        text(hud,(x+83,1017),amount,24,bold=True,anchor='mm')
    for name,state,x,w in [('Cast','hover',836,248),('Autoplay','normal',1437,182),('Buy bonus','normal',1640,206)]:
        sliced(hud,'U2_'+state+'_9slice',(x,973),(w,64))
        text(hud,(x+w//2,1005),name,26 if name=='Cast' else 21,bold=True,anchor='mm')
    kit.save(hud.convert('RGB'),out/'QA_hud_mock.png')

    desk=load(kit.ART/'backgrounds'/'compose_base.png')
    dim=Image.alpha_composite(desk, Image.new('RGBA',desk.size,(9,9,21,153)))
    menu=dim.copy()
    sliced(menu,u1,(543,139),(834,803))
    text(menu,(960,207),'Buy Bonus',46,bold=True,anchor='mm')
    text(menu,(960,253),'Choose your spell',23,fill='#cfba98',anchor='mm')
    for j,(stem,title,price,descr) in enumerate([
        ('B1_bribe_the_king','Bribe the King','100× bet','A storm of Hex Toads'),
        ('B2_royal_backfire','Royal Backfire','300× bet','Unleash the Royal Backfire')]):
        x=(611,989)[j]; y=296
        card=load(kit.ART/'buy_cards'/f'{stem}.png')
        glow=load(kit.ART/'buy_cards'/f'{stem}_glow.png')
        menu.alpha_composite(kit.additive(card,glow,.14),(x,y))
        text(menu,(x+160,y+70),title,29,bold=True,anchor='mm')
        text(menu,(x+160,y+106),descr,17,fill='#dfcfb7',anchor='mm')
        sliced(menu,'U2_'+('hover' if j else 'normal')+'_9slice',(x,y+494),(320,64))
        text(menu,(x+160,y+526),price,25,bold=True,anchor='mm')
    text(menu,(960,902),'Proof only / titles and prices are engine text',18,fill='#c2b7a7',anchor='mm')
    kit.save(menu.convert('RGB'),out/'QA_buy_menu.png')

    bw=dim.copy()
    bw.alpha_composite(board(5),(544,202))
    bw=Image.alpha_composite(bw,Image.new('RGBA',bw.size,(12,9,20,98)))
    text(bw,(960,118),'Win banner tiers',42,bold=True,anchor='mm')
    text(bw,(960,160),'4:1 at 1× / sample titles and values are proof only',22,fill='#e6d1b7',anchor='mm')
    for i,((art,glow),title,amount) in enumerate(zip(banners,
            ('Big Hex','Mega Hex','Epic Hex','CROAKMANCER'),('20.00','80.00','240.00','1,280.00'))):
        x=(388,1020)[i%2]; y=(328,594)[i//2]
        bw.alpha_composite(kit.additive(art,glow,.22),(x,y))
        text(bw,(x+256,y+47),title,25,bold=True,anchor='mm')
        text(bw,(x+256,y+81),amount,31,bold=True,anchor='mm')
    kit.save(bw.convert('RGB'),out/'QA_bigwin.png')
