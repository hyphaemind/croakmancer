"""Section 5 inventory audit. Run with Pillow, NumPy, psd-tools and optional ffprobe.
Writes audit.json and audit_table.md beside this script; never builds production art.
Use --strict to return exit code 1 for a brief failure, and --sheets for contact sheets.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess as sp
from typing import Any

import numpy as np
from PIL import Image
from psd_tools import PSDImage

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PASS, NOTE, FAIL = 'Pass', 'Pass with note', 'Fail'
SYMBOLS = dict(zip('H1 H2 H3 H4 H5 L1 L2 L3 L4 L5 S T'.split(), (
    'H1_wise H2_ignatia H3_grimsby H4_mossbeard H5_gerald L1_crimson_flask L2_eye_flask '
    'L3_skull_bottle L4_sealed_scroll L5_spiral_tablet S_hexbook T_hex_toad').split()))
BGS = [f'BG{n}{c}' for n in (1, 2) for c in 'abcde'] + ['BG2-red']
AMBS = dict(zip((f'AMB{i}' for i in range(1, 7)), 'dust fireflies flame shafts fog_strip toad_rain'.split()))
XS = dict(zip((f'X{i}' for i in range(1, 7)), 'fireball transmute_wave smoke_ring lightning_bolt splash win_sparkle_burst'.split()))
PARTICLES = 'sparks embers droplets stars'.split()
VFX_ATLASES = dict(zip(XS, [(2048,2048),(2048,1024),(2048,1024),(2048,2048),(1024,1024),(1024,1024)]))
VFX_FRAMES = dict(zip(XS, [36,24,18,60,15,9]))


def load(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def pair(stem, size, high=None, kind='color', alpha='cutout'):
    return [dict(path=stem+'.png', size=size, scale='1x', kind=kind, alpha=alpha),
            dict(path=high or stem+'_2x.png', size=tuple(x*2 for x in size), scale='2x', kind=kind, alpha=alpha)]


def one(path, size, kind='glow'):
    return dict(path=path, size=size, scale='2x', kind=kind, alpha='cutout')


def inventory():
    rows = {}

    def add(id, exports, sources, provenance, extras=(), glow='not applicable', meta=None):
        rows[id] = dict(exports=exports, sources=sources, provenance=provenance, extras=list(extras), glow=glow, metadata=meta)

    for id, stem in SYMBOLS.items():
        premium = id.startswith('H')
        folder = 'art/citadel/' if id == 'H1' else 'art/citadel/premiums/' if premium else 'art/citadel/symbols/'
        prod = folder + ('wise-production/' if id == 'H1' else f'{id}-production/' if premium else '')
        p = pair(folder+stem+'_128', (128,128), prod+stem+'_256.png' if premium else folder+stem+'_256.png')
        p += [one(prod+(stem if premium else id)+'_glow_add_256.png',(256,256))]
        db = 'H1_croakus' if id == 'H1' else stem
        sources = [(prod+stem+'_rig_1024.psd','PSD'), (f'art/dragonbones/{db}/{db}_ske.json','DragonBones')] if premium else [(folder+stem+'.psd','PSD')]
        extras = [folder+stem+'.png']
        extras += [prod+stem+'_'+clip+'.'+ext for clip in (('idle','max_win') if premium else ('win','land') if id in ('L1','S') else ('win',)) for ext in ('gif','mp4')]
        if premium:
            extras += [prod+x for x in ('_hidden_alpha.npy','_hidden_plate.npy','_hidden_plate_meta.json')]
            extras += [f'art/dragonbones/{db}/{db}_tex.{x}' for x in ('png','json')]
            if id != 'H1': extras += [folder+stem+'_256.png']
        pick = 'H1_wise_2' if id == 'H1' else id+'_'+str(dict(H2=5,L5=2,T=3).get(id,2 if premium else 1))
        prov = [('v3b' if id == 'H1' else 'v4' if premium else 'v5',pick+'.png')]
        if premium: prov += [('v8',id+'_behind.png')]
        add(id,p,sources,prov,extras,'2x additive only; no separate 1x emission PNG')

    for id in BGS + ['G3']:
        g3 = id == 'G3'
        a = 'opaque' if g3 or id in ('BG1a','BG2a','BG2-red') else 'cutout'
        group = 'BG1_base' if id.startswith('BG1') else 'BG2_bonus_stage3' if id == 'BG2-red' else 'BG2_bonus'
        stem = 'art/backgrounds/'+id
        psd = 'art/backgrounds/psd/'+group
        if g3:
            pths = ['art/branding/G3_loading','art/branding/G3_loading_portrait']
            srcs = ['art/branding/psd/G3_loading.psd','art/branding/psd/G3_loading_portrait.psd']
            takes = ['G3_L','G3_P']
        else:
            pths = [stem,'art/backgrounds/portrait/'+id]
            srcs = [psd+'_'+d+'.psd' for d in 'LP']
            if id in ('BG2b','BG2c','BG2d','BG2e'):
                srcs += ['art/backgrounds/psd/BG2_bonus_stage3_'+d+'.psd' for d in 'LP']
            takes = (['BG1coherent_L','BG1coherent_P'] if id.startswith('BG1') else
                     {'BG2a':['BG2a_L','BG2a_P'],'BG2-red':['BG2red_L','BG2red_P'],
                      'BG2d':['BG2d_L'],'BG2e':['BG2e_P']}.get(id,['BG2plate_L','BG2plate_P']))
        p = []
        for path,size in zip(pths,[(1920,1080),(1080,1920)]):
            p += pair(path,size,alpha=a)
            if id != 'BG2e': p += pair(path+'_glow',size,kind='glow')
        add(id,p,[(q,'regenerable PSD') for q in srcs],[('v6',t+'.png') for t in takes],
            ['art/backgrounds/build_2x.py'], 'not applicable' if id == 'BG2e' else 'separate emission')

    for id, stem in AMBS.items():
        dims = dict(AMB3=(256,384),AMB5=(1536,576)).get(id,(1536,1296))
        base = f'art/ambient/{id}_{stem}'
        p = pair(base,dims)
        if id in ('AMB2','AMB3'): p += [dict(path=base+'_glow.png',size=dims,scale='1x',kind='glow',alpha='cutout')]
        glow = 'the native texture is itself the additive light layer' if id == 'AMB4' else 'separate native emission' if id in ('AMB2','AMB3') else 'not applicable'
        add(id,p,[('art/backgrounds/build_backgrounds.py','procedural')],[('prompts',id)],['art/ambient/ambient.json'],glow,'ambient')

    ui = 'art/ui/'
    wh = ui+'W1/'
    br = 'art/branding/'
    proc = [(ui+'phase6_painted.py','procedural')]
    for id, filename in {'F1':'F1_reel_frame_9slice','P1':'P1_royal_hoard_9slice','U1':'U1_panel_9slice'}.items():
        stem = ui+filename
        add(id,pair(stem,(96,96))+ (pair(stem+'_glow',(96,96),kind='glow') if id=='F1' else []),proc,[('v7',id+'.png')],
            [ui+'slices.json'],'separate emission' if id=='F1' else 'not applicable')
    p = pair(wh+'W1_spell_wheel',(224,224)) + pair(wh+'W1_spell_wheel_glow',(224,224),kind='glow')
    for n in ('enamel_fields','pointer','segment_disc','rim_spokes_hub'): p += pair(wh+n,(224,224))
    for n in ('segment_disc','rim_spokes_hub'): p += pair(wh+n+'_glow',(224,224),kind='glow')
    for icon in ('fireball','swirl','smoke','toad'):
        p += pair(wh+'icon_'+icon,(56,56)) + pair(wh+'flare_'+icon+'_glow',(224,224),kind='glow')
        if icon != 'toad': p += pair(wh+'icon_'+icon+'_glow',(56,56),kind='glow')
    add('W1',p,proc+[(wh+'icon_'+n+'.psd','PSD') for n in ('fireball','swirl','smoke')],
        [('v7',n+'.png') for n in ('W1','W1i_fire','W1i_swirl','W1i_smoke')]+[('v5','T_3.png')],
        [wh+'spin.'+x for x in ('json','gif','mp4')],'separate emission and flare plates')
    p = pair(ui+'M1_candle_frame_9slice',(96,96))
    for variant,sz in [('',(20,32)),('_large',(40,64))]:
        for n in ('empty','charged'): p += pair(ui+'M1_pip_'+n+variant,sz)
        p += pair(ui+'M1_pip_charged_glow'+variant,sz,kind='glow')
    add('M1',p,proc,[('v7','M1.png'),('v7','U1.png')],[ui+'slices.json'],'separate charged-pip emission')
    p=[]
    for n in ('normal','hover','pressed'):
        for v in ('','_9slice'): p += pair(ui+'U2_'+n+v,(192,64))
    for v in ('','_9slice'): p += pair(ui+'U2_hover'+v+'_glow',(192,64),kind='glow')
    add('U2',p,proc,[('v7','U2.png')],[ui+'slices.json'],'separate hover emission')
    for id,stem,sz in [('B1','art/buy_cards/B1_bribe_the_king',(320,480)),('B2','art/buy_cards/B2_royal_backfire',(320,480)),('G1',br+'G1_emblem',(512,512))]:
        add(id,pair(stem,sz)+pair(stem+'_glow',sz,kind='glow'),[(stem+'.psd','PSD')],[('v7',id+'.png')],glow='separate emission')
    p=[]; src=[]
    for tier in ('bronze','silver','gold','rainbow'):
        stem=br+'G2_bigwin_'+tier+'_9slice'
        p += pair(stem,(128,128))+pair(stem+'_glow',(128,128),kind='glow')
        src.append((stem+'.psd','PSD'))
    for n,px in [('coin',36),('toad',46)]: p += pair(br+'G2_bigwin_particle_'+n,(px,px))
    add('G2',p,src,[('v7','G2.png')],[br+'G2_bigwin_burst.'+x for x in ('json','gif','mp4')],'separate tier emission')

    for id,n in XS.items():
        stem=f'art/vfx/{id}_{n}'
        sz=VFX_ATLASES[id]
        p=pair(stem+'_flipbook',sz)+[dict(path=stem+'_glow_add.png',size=sz,scale='1x',kind='glow',alpha='cutout')]
        add(id,p,[('art/vfx/build_vfx.py','procedural')],[('prompts',id)],[stem+'.json',stem+'_preview.mp4'],'separate native emission','vfx')
    p=[]
    for n in PARTICLES:
        stem='art/vfx/particles/'+n
        p += pair(stem,(64,64))+[dict(path=stem+'_glow_add.png',size=(64,64),scale='1x',kind='glow',alpha='cutout')]
    add('particles',p,[('art/vfx/build_vfx.py','procedural')],[('prompts','particles')],glow='separate native emission')
    ids = list(SYMBOLS)+BGS+list(AMBS)+['F1','W1','P1','M1','U1','U2','B1','B2','G1','G2','G3']+list(XS)+['particles']
    assert len(ids)==len(set(ids))==len(rows)==47
    return {i:rows[i] for i in ids}


def edge_probe(im, glow):
    """Compare the observed edge to nearby stronger-alpha color on two mattes.

    Deterministic row-major sample of alpha 32..223 (max 4096), requiring a
    nearby reference (alpha >=224; 1..6 px radius). Estimate gray matte
    contamination only when the observed RGB is compatible with mixing toward
    black/white. This is a triage heuristic, not a ground-truth de-matting test.
    Intentional highlights, soft glows, colored mattes and nonlocal color changes
    require inspection. Alpha-flat exports are explicitly recorded, not scored.
    """
    ar = np.asarray(im)
    a = ar[:,:,3]
    h,w = a.shape
    edge = np.flatnonzero((a>=32)&(a<=223))
    total=len(edge)
    if not total: return dict(eligible=0, reference_pairs=0)
    edge=edge[::max(1,(total+4095)//4096)]
    y,x=np.divmod(edge,w)
    best=np.full(len(edge),1000.0); ref=np.zeros((len(edge),3))
    for d in (1,2,3,4,6):
        for dx,dy in ((-d,0),(d,0),(0,-d),(0,d),(-d,-d),(d,-d),(-d,d),(d,d)):
            yy=np.clip(y+dy,0,h-1); xx=np.clip(x+dx,0,w-1)
            dist=dx*dx+dy*dy
            take=(a[yy,xx]>=224)&(dist<best)
            ref[take]=ar[yy[take],xx[take],:3]; best[take]=dist
    use=best<1000
    stats: dict[str, Any]=dict(eligible=total,sampled=len(edge),reference_pairs=int(use.sum()))
    if not use.any(): return stats
    y,x=y[use],x[use]; ref=ref[use]
    actual=ar[y,x,:3].astype(float); strength=a[y,x,None]/255.0
    delta=actual-ref

    def linear_luma(srgb):
        c=srgb/255.0
        return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4) @ [.2126,.7152,.0722]

    for name, matte, suspect in [('dark', np.array([12.,20.,27.]),0.),('light',np.array([241.,235.,222.]),255.)]:
        composed=actual*strength+matte*(1-strength)
        expected=ref*strength+matte*(1-strength)
        visible=np.sqrt(np.mean((composed-expected)**2,axis=1))
        direction=suspect-ref
        coeff=(delta*direction).sum(1)/np.maximum((direction**2).sum(1),1.)
        off_axis=np.sqrt(np.mean((delta-coeff[:,None]*direction)**2,axis=1))
        candidate=(coeff>=.28)&(coeff<=1.15)&(off_axis<=12)&(visible>=18)
        stats[name+'_matte']=dict(p95_visible_rgb_rms=round(float(np.percentile(visible,95)),2),
                                p95_visible_linear_luma_delta=round(float(np.percentile(np.abs(linear_luma(composed)-linear_luma(expected)),95)),4),
                                suspected_fraction=round(float(candidate.mean()),4))
    stats['review'] = not glow and len(ref)>=32 and max(stats[k]['suspected_fraction'] for k in ('dark_matte','light_matte')) >= .12
    return stats


def image_result(spec):
    r={**spec,'issues':[]}
    p=ROOT/spec['path']
    if not p.is_file(): return {**r,'exists':False,'issues':['missing']}
    r['exists']=True
    try:
        with Image.open(p) as im:
            im.load()
            r.update(mode=im.mode,actual_size=im.size)
            if im.size!=tuple(spec['size']): r['issues'].append('wrong dimensions')
            if im.mode!='RGBA': r['issues'].append('not RGBA'); return r
            amin,amax=im.getchannel('A').getextrema()
            r['alpha_range']=[amin,amax]
            if amax==0: r['issues'].append('fully transparent')
            if spec['alpha']=='cutout' and amin!=0: r['issues'].append('no fully clear pixels')
            if spec['alpha']=='opaque' and amin!=255: r['issues'].append('expected opaque plate')
            r['edge_probe']=edge_probe(im,spec['kind']=='glow')
    except (OSError, ValueError) as e:
        r['issues'].append(f'decode: {e}')
    return r


def source_result(path, kind):
    p=ROOT/path
    issues: list[str]=[]
    r: dict[str, Any]=dict(path=path,kind=kind,present=p.is_file(),status=PASS,issues=issues)
    if kind=='regenerable PSD':
        r['status']=NOTE
        r['generator']='art/backgrounds/build_2x.py'
        ignored=sp.run(['git','check-ignore','-q','--',path],cwd=ROOT).returncode==0
        tracked=sp.run(['git','ls-files','--error-unmatch','--',path],cwd=ROOT,capture_output=True).returncode==0
        r['ignored']=ignored; r['tracked']=tracked
        if not (ROOT/r['generator']).is_file() or not ignored or tracked: r['issues'].append('regenerable PSD contract not met')
    elif kind=='procedural':
        r['status']=NOTE
    if not r['present'] and kind!='regenerable PSD': r['issues'].append('missing source')
    if r['present']:
        try:
            if 'PSD' in kind:
                psd=PSDImage.open(p)
                r['size']=psd.size
                r['layers']=[layer.name for layer in psd.descendants()]
                if len(r['layers'])<2: r['issues'].append('PSD has fewer than two layers')
                if kind=='PSD':
                    if '_rig_1024' in p.stem: expected=(1024,1024)
                    elif p.stem.startswith('G2_'): expected=(256,256)
                    elif p.stem.startswith('B'): expected=(640,960)
                    elif p.stem=='G1_emblem': expected=(1024,1024)
                    elif p.stem.startswith('icon_'): expected=(112,112)
                    else: expected=None
                    if expected and psd.size!=expected: r['issues'].append('wrong layered-master dimensions')
                if kind=='regenerable PSD':
                    bounds=(2160,3840) if p.stem.endswith(('_P','portrait')) else (3840,2160)
                    if psd.size!=bounds: r['issues'].append('wrong layered-master dimensions')
                    r['additive_layers']=[layer.name for layer in psd.descendants() if layer.blend_mode.value==b'lddg']
                    if not r['additive_layers']: r['issues'].append('no additive layers')
            if kind=='DragonBones':
                sk=load(path); arms=sk['armature']; stem=path.removesuffix('_ske.json')
                tx=load(stem+'_tex.json')
                includes={it['name'] for it in arms[0]['animation']}
                r['animations']=sorted(includes)
                with Image.open(ROOT/(stem+'_tex.png')) as im:
                    im.load()
                    if im.mode!='RGBA' or im.size!=(tx['width'],tx['height']): r['issues'].append('atlas header mismatch')
                    if any(t['x']<0 or t['y']<0 or t['x']+t['width']>im.width or t['y']+t['height']>im.height for t in tx['SubTexture']): r['issues'].append('atlas rectangle outside image')
                if sk['version']!='5.5' or not arms[0]['bone'] or not tx['SubTexture'] or not {'idle','win'}<=includes:
                    r['issues'].append('missing rig data or idle/win (the MP4/GIF name is max_win)')
        except (OSError, KeyError, ValueError, IndexError, AttributeError) as e:
            r['issues'].append(str(e))
    if r['issues']: r['status']=FAIL
    return r


def check_metadata(id, item, ffprobe):
    kind=item['metadata']
    issues=[]; detail={}
    if not kind: return dict(issues=issues)
    try:
        if kind=='ambient':
            j=load('art/ambient/ambient.json')[id]; fw,fh=j['frameSize']
            detail=j
            if (fw*j['columns'],fh*j['rows']) != item['exports'][0]['size'] or j['frameCount']!=j['columns']*j['rows'] or not j['loop'] or j['fps']!=12 or j['duration']!=2:
                issues.append('ambient grid or timing disagrees with the production spec')
            if (id=='AMB5')!=j['tileX']: issues.append('fog tiling flag mismatch')
            if j['texture'] != Path(item['exports'][0]['path']).name: issues.append('ambient texture path mismatch')
        if kind=='vfx':
            j=load(item['extras'][0]); w,h=item['exports'][0]['size']; fw,fh=j['frameSize']['width'],j['frameSize']['height']
            n=j['frameCount']; expected=VFX_FRAMES[id]
            detail={k:j[k] for k in ('fps','frameCount','frameSize','atlasSize','atlases')}
            if n!=expected or len(j['frames'])!=n or j['fps']!=30 or fw!=fh or j['id']!=id or j['durationSeconds']!=round(n/30,4): issues.append('VFX timing/tile metadata mismatch')
            if (w,h)!=(j['atlasSize']['width'],j['atlasSize']['height']) or (w,h)!=(fw*j['columns'],fh*j['rows']): issues.append('atlas grid mismatch')
            if any(f != dict(x=i%j['columns']*fw,y=i//j['columns']*fh,w=fw,h=fh) for i,f in enumerate(j['frames'])): issues.append('wrong frame rectangle or order')
            if list(j['atlases'].values())!=[Path(item['exports'][i]['path']).name for i in (0,2)]: issues.append('atlas filename mismatch')
            if ffprobe:
                proc=sp.run([ffprobe,'-v','error','-select_streams','v:0','-count_frames','-show_entries','stream=avg_frame_rate,nb_read_frames','-of','json',str(ROOT/item['extras'][1])],capture_output=True,text=True,check=True)
                video=json.loads(proc.stdout)['streams'][0]; detail['video']=video
                if video['avg_frame_rate']!='30/1' or int(video['nb_read_frames'])!=n: issues.append('video decode timing mismatch')
            else: detail['video']='ffprobe unavailable'
    except (OSError, KeyError, ValueError, IndexError, sp.CalledProcessError) as e:
        issues.append(str(e))
    return dict(issues=issues,detail=detail)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--ffprobe', default=shutil.which('ffprobe'))
    ap.add_argument('--strict',action='store_true')
    ap.add_argument('--sheets',action='store_true')
    args=ap.parse_args()
    items=inventory()
    if args.sheets:
        from contact_sheets import generate
        generate(items)
    previews=ROOT/'art/prompts.md'
    prompts=previews.read_text(encoding='utf-8').partition('## Phase 8 provenance addendum')[2]
    jobs={p.parent.name:{x['file']:x for x in load(p.relative_to(ROOT))} for p in (ROOT/'art/_raw').glob('v*/jobs.json')}
    source_cache={}
    out={}
    for id,item in items.items():
        imgs=[image_result(x) for x in item['exports']]
        sources=[]
        for path,kind in item['sources']:
            if path not in source_cache: source_cache[path]=source_result(path,kind)
            s=source_cache[path]
            if kind=='regenerable PSD' and s.get('layers'):
                layer=Path(path).stem if id=='G3' else id
                em='glow (linear dodge)' if id=='G3' else id+'_glow (linear dodge)'
                needs_em=item['glow']!='not applicable'
                missing=[n for n in [layer]+([em] if needs_em else []) if n not in s['layers']]
                if missing: s={**s,'status':FAIL,'issues':s['issues']+['missing named layers: '+', '.join(missing)]}
            sources.append(s)
        provenance=[]
        for batch,key in item['provenance']:
            if batch=='prompts':
                valid=f'`{key}`' in prompts
                provenance.append(dict(path='art/prompts.md#phase-8-provenance-addendum',entry=key,located=valid))
            else:
                job=jobs.get(batch,{}).get(key,{})
                valid=bool(job.get('prompt') and job.get('id') and (ROOT/f'art/_raw/{batch}/{key}').is_file())
                provenance.append(dict(path=f'art/_raw/{batch}/jobs.json',entry=key,located=valid))
        extra={x:(ROOT/x).is_file() for x in item['extras']}
        m=check_metadata(id,item,args.ffprobe)
        size=FAIL if any(x['issues'] for x in imgs if x['kind']=='color') or any(x['status']==FAIL for x in sources) or m['issues'] or not all(extra.values()) else NOTE if any(x['status']==NOTE for x in sources) else PASS
        alpha=FAIL if any(set(x['issues'])&{'not RGBA','fully transparent','no fully clear pixels','expected opaque plate'} or any(y.startswith('decode:') for y in x['issues']) for x in imgs) else NOTE if any(not x['exists'] or x.get('edge_probe',{}).get('review') for x in imgs) else PASS
        glow=FAIL if any(x['issues'] for x in imgs if x['kind']=='glow') or (item['glow']!='not applicable' and id!='AMB4' and not any(x['kind']=='glow' for x in imgs)) else NOTE if item['glow']=='not applicable' or id=='AMB4' or id in SYMBOLS else PASS
        status=dict(size_source=size,rgba_alpha=alpha,glow=glow,provenance=PASS if all(x['located'] for x in provenance) else FAIL)
        out[id]=dict(status=status,images=imgs,sources=sources,provenance=provenance,extras=extra,metadata=m,glow_basis=item['glow'])
    failures=[id for id,row in out.items() if FAIL in row['status'].values()]
    data=dict(scope='47 requested Section 5 production IDs/groups; the three historical style frames are indexed separately.',
              visual='Manual only: text/logos, phone read, lighting, artifacts, color, character age, style.',
              density_basis='Explicit brief dimensions where given. AMB/VFX/particles take documented native production sheets as 1x because no pixel dimensions are specified; a missing independent 2x is a strict delivery failure, not an invitation to upscale.',
              fringe_basis=edge_probe.__doc__,total=len(out),failures=failures,assets=out)
    (HERE/'audit.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
    table=['# Phase 8 automated audit','', f'{len(out)} rows; {len(failures)} with strict failures. Manual checks are in `../qa_report.md`. Missing exports are not covered by the alpha verdict. A note on a nonemissive asset means not applicable.', '',
           '| ID | Size/source | RGBA/alpha | Glow | Provenance | Evidence to review |','| --- | --- | --- | --- | --- | --- |']
    for id,row in out.items():
        issue=[f"{Path(img['path']).name}: {', '.join(img['issues'])}" for img in row['images'] if img['issues']]
        issue += [f"{Path(s['path']).name}: {', '.join(s['issues'])}" for s in row['sources'] if s['issues']]
        flags=[Path(img['path']).name for img in row['images'] if img.get('edge_probe',{}).get('review')]
        if flags: issue += ['matte heuristic: '+', '.join(flags)]
        issue += ['missing '+Path(x).name for x,present in row['extras'].items() if not present]+row['metadata']['issues']
        issue += ['missing provenance '+p['entry'] for p in row['provenance'] if not p['located']]
        table.append('| '+' | '.join([id,*row['status'].values(),'; '.join(issue) or 'None'])+' |')
    (HERE/'audit_table.md').write_text('\n'.join(table)+'\n',encoding='utf-8')
    print(f'{len(out)} rows; {len(failures)} with strict failures: '+', '.join(failures))
    return int(args.strict and bool(failures))


if __name__=='__main__':
    raise SystemExit(main())
