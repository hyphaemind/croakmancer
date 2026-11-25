"""Build selected emerald H1 from the approved RGBA master, without editing it."""
from pathlib import Path
import hashlib, json, math, shutil, subprocess
import numpy as np
from PIL import Image, ImageDraw
from psd_tools import PSDImage
from psd_tools.api.layers import Group, PixelLayer
from psd_tools.constants import BlendMode


HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'H1_wise.png'
SRC = Image.open(SOURCE).convert('RGBA')
W, H = SRC.size
assert (W,H) == (1024,1024)
BASE = np.asarray(SRC)
Y, X = np.mgrid[:H,:W].astype(np.float32)
AA = Image.Resampling.LANCZOS
FPS, FRAMES = 25, 75
MATTE = (12,20,27,255)
# Coordinates from the 4x enlarged H1_wise.png, intentionally asymmetric.
# Each knot: x, upper slit edge, lower slit edge. Boxes surround original lid texture.
EYES = {
 'L_screen': ((428,282,522,357), [(436,320,320),(443,317,321),(453,313.7,324.7),(465,311,327.6),(478,311,330),(488,312.8,329.6),(499,316.4,326.6),(509,321.3,325.1),(515,324.6,324.6)]),
 'R_screen': ((671,292,711,354), [(678,330,330),(682,327,329.2),(688,320.5,329.1),(695,316.2,331.2),(701,314.1,331),(704,314.7,328.6),(706,319,323),(707,321.5,321.5)]),
}


def smooth(x):
    x=np.clip(x,0.,1.); return x*x*(3.-2.*x)


def eye_patch(name, amount, split=None):
    (l,t,r,b), knots=EYES[name]
    x=np.arange(l,r)[None,:]; y=np.arange(t,b)[:,None]
    k=np.array(knots)
    u=np.interp(x,k[:,0],k[:,1]); d=np.interp(x,k[:,0],k[:,2]); gap=d-u
    seam=u+gap*.76
    u2=u+(seam-u)*amount; d2=d+(seam-d)*amount
    # Keep the surrounding contours fixed; texture from each original lid travels to the seam.
    top=u-np.minimum(22 if name.startswith('L') else 17, (u-t)*.77)
    bot=d+np.minimum(17 if name.startswith('L') else 14, (b-d)*.80)
    upper=top+(y-top)/np.maximum(u2-top,.01)*(u-top-.65*amount)
    lower=bot-(bot-y)/np.maximum(bot-d2,.01)*(bot-d-.65*amount)
    middle=u+(y-u2)/np.maximum(d2-u2,.001)*gap
    sy=np.where(y<=u2,upper,np.where(y>=d2,lower,middle))
    sy=np.where((y>top)&(y<bot),sy,y)
    sy=np.clip(sy,t,b-1); i=sy.astype(int); f=(sy-i)[...,None]
    rgb=BASE[i,x,:3]*(1-f)+BASE[np.minimum(i+1,b-1),x,:3]*f
    # Preserve the crease, and suppress the white catchlight at full contact.
    crease=np.exp(-((y-seam)/.72)**2)*smooth((amount-.72)/.28)*smooth(gap/7.)
    rgb=rgb*(1-.56*crease[...,None])
    mask=smooth((x-k[0,0])/3)*smooth((k[-1,0]-x)/3)
    mask=mask*smooth((y-top)/4)*smooth((bot-y)/4)
    if split=='upper': mask*=y<=seam
    if split=='lower': mask*=y>seam
    out=np.dstack((np.rint(rgb).astype('uint8'),np.rint(255*mask).astype('uint8')))
    return Image.fromarray(out), (l,t)


def gauss(cx,cy,sx,sy):
    return np.exp(-.5*(((X-cx)/sx)**2+((Y-cy)/sy)**2))


def fx_image(amount, color, cut=True):
    alpha=np.uint8(np.rint(np.clip(amount,0,1)*255)); alpha[alpha<2]=0
    if cut: alpha[BASE[:,:,3]==0]=0
    out=np.zeros_like(BASE); out[:,:,:3]=color; out[alpha==0,:3]=0; out[:,:,3]=alpha
    return Image.fromarray(out)


def star(cx,cy,r,intensity,color=(255,225,153), angle=0):
    dx,dy=X-cx,Y-cy; c,s=math.cos(angle),math.sin(angle)
    u,v=np.abs(c*dx+s*dy),np.abs(-s*dx+c*dy)
    a=.34*gauss(cx,cy,r*.34,r*.29)
    a+=.78*np.clip(1-u/r-v/(r*.12),0,1)**1.25
    a+=.86*np.clip(1-v/(r*.80)-u/(r*.10),0,1)**1.25
    return fx_image(intensity*a,color)


def additive(img, overlay, strength=1.):
    a=np.asarray(img).copy(); f=np.asarray(overlay)
    a[:,:,:3]=np.clip(np.rint(a[:,:,:3]+f[:,:,:3].astype(np.float32)*(strength/255)*f[:,:,3,None]),0,255).astype('uint8')
    return Image.fromarray(a)


GLOW=fx_image(.28*gauss(582,189,20,25)+.19*gauss(451,215,15,20)+.10*gauss(614,654,13,18),(96,255,171))
GLINT=star(580,177,24,.99)
RNG=np.random.default_rng(202602)
# Anchors in the side apertures and ornaments; fixed seed, no emitters over the face.
ANCHORS=[(222,275),(173,385),(205,533),(155,680),(282,769),
         (795,270),(844,370),(813,490),(865,607),(864,761),(318,822),(744,822)]
PARTICLES=[]
for i,(cx,cy) in enumerate(ANCHORS):
    for j in range(11):
        theta=RNG.uniform(0,math.tau); speed=RNG.uniform(43,145)
        PARTICLES.append((cx,cy, math.cos(theta)*speed,math.sin(theta)*speed,
                          1.64+RNG.uniform(0,.24),RNG.uniform(.46,1.04),RNG.uniform(1.4,4.3),j))


def gold(t):
    # Render separate additive impulses on their own layer, never via normal compositing.
    accum=np.zeros((H,W),dtype=np.float32)
    def deposit(cx,cy,r,a,ray=False):
        rad=math.ceil(r*(1 if ray else 3)); x0=max(0,int(cx)-rad); x1=min(W,int(cx)+rad+2)
        y0=max(0,int(cy)-rad); y1=min(H,int(cy)+rad+2)
        if x0>=x1 or y0>=y1: return
        dx=np.abs(X[y0:y1,x0:x1]-cx); dy=np.abs(Y[y0:y1,x0:x1]-cy)
        if ray:
            v=.37*np.exp(-.5*((dx/(r*.32))**2+(dy/(r*.32))**2))
            v+=.88*np.maximum(1-dx/r-dy/(r*.13),0)**1.3
            v+=.92*np.maximum(1-dy/(r*.85)-dx/(r*.115),0)**1.3
        else:
            v=np.exp(-.5*((dx/r)**2+(dy/r)**2)); v[v<.018]=0
        accum[y0:y1,x0:x1]+=a*v
    for i,(x,y) in enumerate(ANCHORS):
        p=(t-(1.64+.048*(i%5)))/.64
        if 0<p<1:
            a=float(smooth(p/.20)*(1-smooth((p-.27)/.73)))
            deposit(x,y,17+24*p,.69*a,True); deposit(x,y,11+8*p,.22*a)
    for x,y,vx,vy,start,life,r,j in PARTICLES:
        age=t-start; p=age/life
        if 0<p<1:
            travel=age*(1-.28*p); a=float(smooth(p/.18)*(1-smooth((p-.28)/.72)))
            px=x+vx*travel; py=y+vy*travel-18*age+38*age**2
            deposit(px,py,r*(2.35 if j%4==0 else 1),a*(.8 if j%4==0 else .7),j%4==0)
    # Smooth exclusion around the entire facial/crown region; guarantee the eyes stay untouched.
    elliptical=((X-534)/227)**2+((Y-386)/268)**2
    accum*=smooth((elliptical-1)/.25)
    return fx_image(accum,(255,200,103))


def put(parent,name,img,xy=(0,0),visible=True,blend=None):
    box=img.getchannel('A').getbbox(); assert box, name
    a,b,_,_=box
    layer=PixelLayer.frompil(img.crop(box),parent,name=name,left=a+xy[0],top=b+xy[1]); layer.visible=visible
    if blend: layer.blend_mode=blend
    return layer


def polygon(points):
    m=Image.new('1',SRC.size); ImageDraw.Draw(m).polygon(points,fill=1); return np.asarray(m)


def part(mask):
    a=BASE.copy(); a[~mask]=0; return Image.fromarray(a)


def make_psd():
    # Mutually exclusive cuts from the approved painting, not AI redraws or overlapping copies.
    inset=polygon([(132,826),(132,402),(147,327),(177,276),(231,232),(302,199),(369,172),
                   (436,139),(493,108),(542,104),(608,132),(678,164),(763,201),(818,234),
                   (866,282),(892,348),(898,430),(898,826)])
    crown=inset & polygon([(324,179),(386,231),(429,132),(482,189),(521,193),(553,128),
        (595,132),(644,181),(676,161),(680,258),(660,280),(527,296),(501,272),(465,263),(422,278),(399,306),(374,327),(355,264)])
    eye_masks={}
    for name,(box,_) in EYES.items():
        l,t,r,b=box; eye_masks[name]=(X>=l)&(X<r)&(Y>=t)&(Y<b)&inset
    eye_union=eye_masks['L_screen'] | eye_masks['R_screen']
    crown=crown & ~eye_union
    seen=crown | eye_union
    doc=PSDImage.frompil(SRC)
    base=Group.new(doc,'01_APPROVED_ART')
    put(base,'Portrait and backdrop',part(inset & ~seen))
    hidden_path=HERE/'_hidden_plate.npy'; hidden_alpha_path=HERE/'_hidden_alpha.npy'
    if hidden_path.exists() and hidden_alpha_path.exists():
        # Painted top-of-head plate (art/_raw/v8/H1_behind.png), registered to this exact
        # frame and colour-matched, built by hidden_plate_h1.py. Sits BELOW the crown and
        # eye-socket layers in stacking order, so it never changes the visible composite
        # while the crown is in place; lifting the crown away reveals real painted skin
        # instead of a transparent hole.
        painted=np.load(hidden_path); a=np.load(hidden_alpha_path)
        skin=BASE.copy(); skin[:,:,:3]=np.clip(painted,0,255).astype(np.uint8)
        skin[:,:,3]=np.rint(a*255).astype(np.uint8)
        put(base,'Craneo bajo la corona | placa pintada',Image.fromarray(skin))
    put(base,'Crown paint registered',part(crown))
    for name,m in eye_masks.items(): put(base,name+' open socket paint',part(m))
    put(base,'Outer frame and rim',part(~inset))
    lids=Group.new(doc,'02_BLINK_CLOSED_targets')
    for name in EYES:
        for split in ('upper','lower'):
            img,xy=eye_patch(name,1,split); put(lids,name+' '+split+' lid CLOSED',img,xy)
    lids.visible=False
    fx=Group.new(doc,'03_FX_additive_targets')
    for name,img in [('Emerald jewel glow',GLOW),('Crown facet glint',GLINT),('Peripheral gold at 2.0s',gold(2.0))]:
        put(fx,name,img,blend=BlendMode.LINEAR_DODGE)
    fx.visible=False
    path=HERE/'H1_wise_rig_1024.psd'; doc.save(path)
    # Mark the merged transparency per PSD convention and regenerate the white-matted preview.
    p=PSDImage.open(path); comp=p.composite(force=True).convert('RGBA')
    diff=np.abs(np.asarray(comp).astype(int)-BASE)
    assert diff[:,:,3].max()==0 and diff[BASE[:,:,3]>0].max()<=1, diff[BASE[:,:,3]>0].max()
    info=p._record.layer_and_mask_information.layer_info
    info.layer_count=-abs(info.layer_count)
    p._update_preview()
    p.save(path)
    p=PSDImage.open(path)
    merged=p.topil(); assert merged.mode=='RGBA'
    m=np.asarray(merged); assert np.array_equal(m[:,:,3],BASE[:,:,3])
    assert np.array_equal(m[BASE[:,:,3]==255],BASE[BASE[:,:,3]==255])
    matte=Image.new('RGBA',SRC.size,MATTE)
    matte_diff=np.abs(np.asarray(Image.alpha_composite(matte,merged)).astype(int)-np.asarray(Image.alpha_composite(matte,SRC)))
    assert matte_diff.max()<=2, matte_diff.max()
    assert [g.visible for g in p]==[True,False,False]
    assert [len(g) for g in p]==[6 if hidden_path.exists() else 5,4,3]
    assert p.size==SRC.size and all(l.visible for g in p for l in g)
    p[1].visible=True
    closed=np.asarray(p.composite(force=True).convert('RGBA'))
    lid_diff=np.abs(closed.astype(int)-np.asarray(frame('max_win',27)))
    assert lid_diff[BASE[:,:,3]>0].max()<=1
    p[1].visible=False
    return {'editable_alpha_max_error':int(diff[:,:,3].max()),'editable_max_error_where_alpha_positive':int(diff[BASE[:,:,3]>0].max()),'merged_alpha_and_opaque_rgb_exact':True,'merged_matte_max_rgb_error':int(matte_diff.max()),
            'enabled_lids_vs_blink_frame_max_error':int(lid_diff[BASE[:,:,3]>0].max()),
            'layers':{g.name:{'visible':g.visible,'children':[{'name':l.name,'bbox':l.bbox,'blend':str(l.blend_mode)} for l in g]} for g in p}}


def blink(t):
    if .40<t<1.04: return float(smooth((t-.40)/.64))
    if 1.04<=t<=1.16: return 1.
    if 1.16<t<1.60: return float(1-smooth((t-1.16)/.44))
    return 0.


def frame(kind,i):
    t=i/FPS; out=SRC.copy()
    if kind=='idle':
        p=max(0.,1-abs(t-1.48)/.58); a=float(smooth(p))
        if a: out=additive(out,GLINT,a)
    else:
        a=blink(t)
        if a:
            for name in EYES:
                img,xy=eye_patch(name,a); out.alpha_composite(img,xy)
        if 1.64<t<2.92: out=additive(out,gold(t))
    assert np.array_equal(np.asarray(out)[:,:,3],BASE[:,:,3])
    return out


def run(*cmd):
    return subprocess.run(cmd,cwd=HERE,check=True,capture_output=True).stdout


def video(kind):
    ff=shutil.which('ffmpeg'); probe=shutil.which('ffprobe'); assert ff and probe
    work=HERE/('_frames_'+kind); work.mkdir(exist_ok=True)
    stem='H1_wise_'+kind
    focus=[0,37,74] if kind=='idle' else [0,18,27,35,40,50,61,74]
    frames={}
    for i in range(FRAMES):
        art=frame(kind,i); matte=Image.alpha_composite(Image.new('RGBA',SRC.size,MATTE),art)
        matte.convert('RGB').resize((512,512),AA).save(work/f'{i:03}.png')
        if i in focus: frames[i]=art
    for ext in ('gif','mp4'):
        inp=['-framerate',str(FPS),'-i',f'{work.name}/%03d.png']
        opt=['-filter_complex','split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4','-loop','0'] if ext=='gif' else ['-c:v','libx264','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709']
        try: run(ff,'-v','error','-y',*inp,*opt,stem+'.'+ext)
        except subprocess.CalledProcessError as e: raise RuntimeError(e.stderr.decode(errors='replace')) from e
    metadata={}
    for ext in ('gif','mp4'):
        f=stem+'.'+ext
        d=json.loads(run(probe,'-v','error','-count_frames','-show_entries','stream=codec_name,width,height,avg_frame_rate,nb_read_frames,duration','-of','json',f))['streams'][0]
        assert d['width']==d['height']==512 and int(d['nb_read_frames'])==FRAMES and abs(float(d['duration'])-3)<.001, d
        metadata[f]=d
    assert np.array_equal(np.asarray(frames[0]),BASE) and np.array_equal(np.asarray(frames[74]),BASE)
    qa=Image.new('RGB',(768,260*math.ceil(len(focus)/3)),MATTE[:3]); draw=ImageDraw.Draw(qa)
    for j,i in enumerate(focus):
        out=work/f'decoded{i}.png'; run(ff,'-v','error','-y','-ss',f'{i/FPS:.2f}','-i',stem+'.mp4','-frames:v','1',str(out))
        with Image.open(out) as im: qa.paste(im.resize((240,240),AA),(j%3*256+8,j//3*260))
        draw.text((j%3*256+10,j//3*260+242),f'MP4  {i/FPS:.2f} s  |  #{i}',fill='white')
    qa.save(HERE/f'QA_{kind}.png')
    if kind=='max_win':
        qa=Image.new('RGB',(628,940),MATTE[:3]); draw=ImageDraw.Draw(qa)
        for j,i in enumerate([0,18,27,35,50]):
            out=work/f'decoded{i}.png'
            with Image.open(out) as im: patch=im.crop((212,140,361,182)).resize((596,168),Image.Resampling.BICUBIC)
            qa.paste(patch,(16,188*j)); draw.text((16,188*j+170),f'MP4  {i/FPS:.2f} s | viewer left and right',fill='white')
        qa.save(HERE/'QA_blink_decoded.png')
        for name,((l,t,r,b),knots) in EYES.items():
            kx,ku,kd=max(knots,key=lambda p:p[2]-p[1]); y=round((ku+kd)/2)
            pix0=BASE[y,kx,:3]; pix1=np.asarray(frames[27])[y,kx,:3]
            assert int(pix1.sum())-int(pix0.sum())>65,(name,pix0,pix1)
            metadata[name]={'sample_xy':[kx,y],'open_rgb':pix0.tolist(),'closed_rgb':pix1.tolist()}
        delta=np.any(np.asarray(frames[50])!=BASE,axis=2)
        assert delta.sum()>300 and not np.any(delta[289:356,433:708])
        metadata['gold_at_2s_changed_pixels']=int(delta.sum())
    else:
        delta=np.any(np.asarray(frames[37])!=BASE,axis=2); mask=np.asarray(GLINT)[:,:,3]>0
        assert delta.sum()>30 and not np.any(delta&~mask)
        metadata['idle_peak_changed_pixels']=int(delta.sum())
    # Independent actual GIF decode check and preview pairing with the decoded MP4 products.
    gif=Image.open(HERE/(stem+'.gif')); sample=37 if kind=='idle' else 50; gif.seek(sample)
    g=gif.convert('RGB'); out=work/f'gif_peer{sample}.png'
    run(ff,'-v','error','-y','-ss',f'{sample/FPS:.2f}','-i',stem+'.mp4','-frames:v','1',str(out))
    with Image.open(out) as m:
        gd=np.abs(np.asarray(g).astype(int)-np.asarray(m).astype(int)); metadata['gif_mp4_peak_mean_abs_rgb']=round(float(gd.mean()),3)
        assert gd.mean()<8.0
        qa=Image.new('RGB',(768,400),MATTE[:3]); draw=ImageDraw.Draw(qa)
        for j,(image,label) in enumerate(((g,'GIF'),(m,'MP4'))):
            qa.paste(image.resize((384,384),AA),(384*j,0)); draw.text((384*j+8,384),f'{label} decoded @ {sample/FPS:.2f} s',fill='white')
        qa.save(HERE/f'QA_{kind}_formats.png')
    gif.close(); shutil.rmtree(work)
    return metadata


def plates(rt,glow):
    im=SRC.crop((412,270,721,375)).resize((1236,420),Image.Resampling.BICUBIC)
    d=ImageDraw.Draw(im)
    for x in range(420,721,10):
        a=(x-412)*4; d.line((a,16,a,26),fill='white'); d.text((a,0),str(x))
    for y in range(280,375,5):
        a=(y-270)*4; d.line((0,a,22,a),fill='white'); d.text((24,a),str(y))
    im.save(HERE/'QA_geometry.png')
    merged=PSDImage.open(HERE/'H1_wise_rig_1024.psd').topil()
    qa=Image.new('RGB',(1024,278),MATTE[:3]); d=ImageDraw.Draw(qa)
    for j,(im,label) in enumerate(((SRC,'Approved (256 proof)'),(merged,'PSD default (256 proof)'),
                                  (rt,'256 runtime'),(additive(rt,glow),'256 runtime + additive glow'))):
        matte=Image.new('RGBA',(256,256),MATTE)
        qa.paste(Image.alpha_composite(matte,im.resize((256,256),AA)).convert('RGB'),(256*j,0))
        d.text((256*j+8,260),label,fill='white')
    qa.save(HERE/'QA_registration.png')


def main():
    SRC.resize((256,256),AA).save(HERE/'H1_wise_256.png')
    # Resampling yields straight RGBA; restore clip against the gameplay sprite after resample.
    rt=Image.open(HERE/'H1_wise_256.png'); glow=np.asarray(GLOW.resize(rt.size,AA)).copy()
    glow[np.asarray(rt)[:,:,3]==0]=0
    Image.fromarray(glow).save(HERE/'H1_wise_glow_add_256.png')
    f=Image.open(HERE/'H1_wise_glow_add_256.png'); assert rt.mode==f.mode=='RGBA' and rt.size==f.size==(256,256)
    assert np.array_equal(np.asarray(rt),np.asarray(SRC.resize(rt.size,AA)))
    assert not np.any(np.asarray(f)[np.asarray(rt)[:,:,3]==0])
    report={'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(), 'runtime_bbox':rt.getbbox(),'glow_bbox':f.getbbox(), 'psd':make_psd()}
    plates(rt,f)
    for kind in ('idle','max_win'): report[kind]=video(kind)
    text=json.dumps(report,indent=2); (HERE/'QA_metrics.json').write_text(text+'\n',encoding='utf-8'); print(text)

if __name__=='__main__': main()
