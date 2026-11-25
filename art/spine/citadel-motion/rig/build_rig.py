"""Build 4.2 JSON and shared atlas from local art; no editor or paid services."""
from pathlib import Path
import json, runpy
from PIL import Image
from psd_tools import PSDImage

OUT = Path(__file__).resolve().parent
ART = OUT.parents[2]
FPS = 30
IM = {}
CUES = {}

def dump(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2) + '\n', encoding='utf8')

def t(f): return round(f / FPS, 9)

def keys(fields, rows, mode='ease'):
    result = []
    for i, (f, *v) in enumerate(rows):
        row = dict(time=t(f), **dict(zip(fields, v, strict=True)))
        if i + 1 < len(rows):
            n, *w = rows[i + 1]
            assert n > f
            if mode == 'step': row['curve'] = 'stepped'
            elif mode != 'linear' and v != w:
                a,b,c,d = {'ease':(.22,0,.72,1), 'fast':(.19,.70,.71,1), 'slow':(.31,0,.83,.23)}[mode]
                row['curve'] = [round(z,9) for p,q in zip(v,w) for z in (t(f+(n-f)*a),p+(q-p)*b,t(f+(n-f)*c),p+(q-p)*d)]
        result.append(row)
    return result

class Rig:
    def __init__(self, name, w=1024, h=1024):
        self.name = name
        self.skin = {}
        self.out = dict(skeleton=dict(spine='4.2.00',fps=FPS,x=-w/2,y=-h/2,width=w,height=h,images='./images/'),
                        bones=[dict(name='root')],slots=[],skins=[dict(name='default',attachments=self.skin)],events={},animations={})
        CUES[name] = {}
    def bone(self,n,parent='root',x=0,y=0,length=0):
        self.out['bones'].append(dict(name=n,parent=parent,x=x,y=y,length=length))
        return n
    def slot(self,n,b,region=None,blend=None,color=None):
        s = dict(name=n,bone=b)
        if region: s['attachment']=region
        if blend: s['blend']=blend
        if color: s['color']=color
        self.out['slots'].append(s)
        return n
    def region(self,slot,region,x=0,y=0,w=None,h=None):
        iw,ih=IM[region].size
        self.skin.setdefault(slot,{})[region] = dict(type='region',path=region,x=x,y=y,width=iw if w is None else w,height=ih if h is None else h)
    def image(self,slot,b,region,x=0,y=0,w=None,h=None,blend=None,hidden=False):
        self.slot(slot,b,region,blend,'ffffff00' if hidden else None)
        self.region(slot,region,x,y,w,h)
    def clip(self,name,end,cues):
        assert cues[-1][0] == end
        CUES[self.name][name] = dict(end_frame=end,cues=[dict(frame=f,event=n) for f,n in cues])
        self.a = dict(bones={},slots={},events=[])
        self.out['animations'][name] = self.a
        for f,n in cues:
            self.out['events'][n] = {}
            self.a['events'].append(dict(time=t(f),name=n))
    def track(self,b,ty,*rows,mode='ease'):
        fields = ('x','y') if ty in ('translate','scale','shear') else ('value',)
        self.a['bones'].setdefault(b,{})[ty] = keys(fields,rows,mode)
    def alpha(self,slot,*rows,mode='ease'):
        self.a['slots'].setdefault(slot,{})['alpha']=keys(('value',),rows,mode)
    def swap(self,slot,*rows):
        self.a['slots'].setdefault(slot,{})['attachment']=[dict(time=t(f),name=n) for f,n in rows]
    def save(self): dump(self.name+'.json',self.out)


def wise():
    src=ART/'citadel'/'wise-production'
    psd=PSDImage.open(src/'H1_wise_rig_1024.psd')
    layers={l.name:l for l in psd.descendants() if not l.is_group()}
    old=runpy.run_path(str(src/'build_wise.py'))
    r=Rig('H1_wise')
    for b,x,y in [('portrait',0,0),('crown',68,335),('eye_L',-34,192),('eye_R',187,190),('frame',0,0),('gold_side',0,0)]:
        r.bone(b,x=x,y=y)
    positions={b['name']:(b['x'],b['y']) for b in r.out['bones'][1:]}
    def registered(slot,b,name,layer,add=False):
        l=layers[layer]; im=l.topil().convert('RGBA'); x,y=positions[b]
        IM[name]=im
        r.image(slot,b,name,l.left+im.width/2-512-x,512-l.top-im.height/2-y,blend='additive' if add else None,hidden=add)
    for name,b,layer in [
        ('H1_portrait','portrait','Portrait and backdrop'),('H1_crown','crown','Crown paint registered'),
        ('H1_open_L','eye_L','L_screen open socket paint'),('H1_open_R','eye_R','R_screen open socket paint'),
        ('H1_frame','frame','Outer frame and rim')]:
        registered(name,b,name,layer)
    # Overlay the closed PSD pieces; leave the open socket paint underneath.
    for side in 'LR':
        b='eye_'+side; bx,by=positions[b]
        for half in ('upper','lower'):
            slot=f'H1_lid_{side}_{half}'; closed=slot+'_closed'
            r.slot(slot,b)
            layer=layers[f'{side}_screen {half} lid CLOSED']; IM[closed]=layer.topil().convert('RGBA')
            r.region(slot,closed,layer.left+layer.width/2-512-bx,512-layer.top-layer.height/2-by)
            for pct in (15,32,52,72,88,96):
                im,(l,top)=old['eye_patch'](side+'_screen',pct/100,half)
                x0,y0,x1,y1=im.getchannel('A').getbbox(); name=f'{slot}_{pct}'
                IM[name]=im.crop((x0,y0,x1,y1)); r.region(slot,name,l+(x0+x1)/2-512-bx,512-top-(y0+y1)/2-by)
    registered('H1_emerald','portrait','H1_emerald','Emerald jewel glow',True)
    registered('H1_glint','crown','H1_glint','Crown facet glint',True)
    registered('H1_gold','gold_side','H1_gold_psd','Peripheral gold at 2.0s',True)
    # Texture swaps sample the existing production FX path; use the registered PSD at the approved hero F60.
    gold=[(0,None)]
    for f in (50,52,54,56,58,60,62,64,66,68,70,72,74,76,78,80,82,84):
        if f==60:
            gold.append((f,'H1_gold_psd')); continue
        im=old['gold'](f/FPS); box=im.getchannel('A').getbbox()
        if not box: continue
        x,y,u,v=box; name=f'H1_gold_{f:02}'; IM[name]=im.crop(box); r.region('H1_gold',name,(x+u)/2-512,512-(y+v)/2)
        gold.append((f,name))
    gold.append((87,None))
    r.clip('idle',90,[(0,'idle_start'),(27,'crown_glint_in'),(44,'crown_glint_peak'),(62,'crown_glint_out'),(90,'loop_end')])
    r.alpha('H1_glint',(0,0),(27,0),(44,1),(62,0),(90,0))
    r.clip('max_win',90,[(0,'max_win_start'),(12,'blink_in'),(31,'eyes_closed'),(35,'blink_release'),(48,'eyes_open'),(50,'gold_in'),(60,'gold_hero'),(87,'gold_out'),(90,'max_win_end')])
    blink=[(0,None),(17,15),(20,32),(22,52),(25,72),(27,88),(29,96),(31,'closed'),(37,96),(38,88),(40,72),(41,52),(43,32),(45,15),(48,None)]
    for side in 'LR':
        for half in ('upper','lower'):
            slot=f'H1_lid_{side}_{half}'
            r.swap(slot,*[(f,None if pct is None else f'{slot}_{pct}') for f,pct in blink])
    r.swap('H1_gold',*gold)
    r.alpha('H1_gold',(0,0),(49,0),(50,1),(86,1),(87,0),(90,0))
    r.save()


def h2():
    r=Rig('H2_bucket_UNBOUND'); B=r.bone; S=r.slot
    B('body',y=-170,length=145); B('arms','body',65,72,110); B('bucket','arms',108,24,95)
    B('handle','bucket',0,57,54); B('bun','body',-60,276,48); B('cuff','arms',82,-4,49)
    S('bind_body','body'); S('bind_arms','arms'); S('bind_cuff','cuff'); S('bind_bun','bun'); S('bind_bucket','bucket'); S('bind_handle','handle')
    for i,x in enumerate((-45,0,44),1):
        B(f'flame_{i}','bucket',x,66,78); B(f'flame_tip_{i}',f'flame_{i}',0,69,42)
        S(f'bind_flame_{i}',f'flame_{i}'); S(f'bind_flame_tip_{i}',f'flame_tip_{i}')
    for i,x in enumerate((-63,8,61),1):
        B(f'steam_{i}','bucket',x,80,55); S(f'bind_steam_{i}',f'steam_{i}',color='ffffff00')
    r.clip('bucket_hoist_triple_flame_steam',60,[(0,'windup_in'),(5,'windup_loaded'),(6,'lift_smear_in'),(8,'lift_overshoot_stop_in'),(9,'flame_1'),(10,'flame_2'),(11,'flame_3_stop_out'),(12,'steam_1'),(14,'steam_2'),(16,'steam_3'),(22,'handle_rebound'),(32,'return_start'),(42,'bucket_dock'),(52,'steam_clear'),(60,'settled')])
    r.track('body','rotate',(0,0),(5,9),(8,-7),(11,-7),(20,2),(32,-2),(43,3),(60,0))
    r.track('arms','rotate',(0,0),(5,-18),(6,-7),(8,48),(11,48),(14,37),(23,40),(32,37),(42,-5),(47,3),(60,0))
    r.track('bucket','translate',(0,0,0),(5,0,-24),(6,0,10),(8,0,111),(11,0,111),(15,0,92),(32,0,93),(42,0,-8),(47,0,4),(60,0,0))
    r.track('bucket','scale',(0,1,1),(5,1.04,.94),(6,.65,1.44),(7,.75,1.3),(8,1.09,.94),(11,1.09,.94),(15,1,1),(60,1,1),mode='step')
    r.track('handle','rotate',(0,0),(7,0),(10,-31),(15,23),(22,-11),(27,5),(38,0),(43,17),(49,-7),(58,0))
    r.track('cuff','rotate',(0,0),(8,0),(12,30),(18,-15),(24,9),(31,0),(44,-13),(49,7),(60,0))
    r.track('bun','rotate',(0,0),(8,0),(13,-17),(19,12),(25,-5),(38,0),(45,11),(53,-4),(60,0))
    for i in range(1,4):
        f=8+i
        r.track(f'flame_{i}','scale',(0,1,1),(f-1,.85,.78),(f,1.24,1.85+i*.14),(f+4,.92,1.43),(f+8,1.12,1.68),(f+15,.91,.96),(f+21,1.04,1.17),(f+29,1,1),(60,1,1),mode='fast')
        r.track(f'flame_tip_{i}','rotate',(0,0),(f+1,0),(f+4,(-1)**i*36),(f+9,(-1)**(i+1)*18),(f+15,(-1)**i*10),(f+26,0),(60,0))
        g=10+2*i
        r.track(f'steam_{i}','translate',(0,0,0),(g-1,0,0),(g,0,19),(g+7,(i-2)*25,75),(g+19,(i-2)*56,135),(52,(i-2)*65,160),(60,0,0))
        r.track(f'steam_{i}','scale',(0,.41,.41),(g-1,.41,.41),(g,.75,.84),(g+12,1.35,1.7),(52,2,2.1),(60,.41,.41))
        r.alpha(f'bind_steam_{i}',(0,0),(g-1,0),(g,.84),(g+8,.63),(52,0),(60,0))
    r.save()


def h3():
    r=Rig('H3_chair_UNBOUND'); B=r.bone; S=r.slot
    B('wizard',x=-105,y=-134,length=150); B('hood','wizard',0,169,66); B('beard','hood',18,-39,102)
    B('chair_base',x=132,y=-166,length=100); B('chair_back','chair_base',0,53,166)
    B('leg_L','chair_base',-46,0,68); B('leg_R','chair_base',48,0,68); B('chair_eyes','chair_back',0,105,30)
    for n in ('wizard','hood','beard','chair_base','chair_back','leg_L','leg_R','chair_eyes'): S('bind_'+n,n)
    r.clip('chair_bow_collapse',60,[(0,'windup_in'),(4,'windup_loaded'),(5,'stand_smear_in'),(7,'stand_overshoot'),(10,'bow_in'),(16,'bow_overshoot'),(19,'bow_stop_out'),(25,'leg_buckle'),(26,'collapse_smear_in'),(28,'floor_stop_in'),(32,'floor_stop_out'),(35,'back_rebound'),(40,'beard_rebound'),(60,'settled')])
    r.track('chair_base','translate',(0,0,0),(4,-6,-22),(5,0,8),(7,4,88),(10,4,88),(16,17,70),(19,17,70),(25,16,52),(26,12,34),(28,0,-28),(32,0,-28),(35,-4,16),(42,3,-5),(50,0,3),(60,0,0))
    r.track('chair_base','scale',(0,1,1),(4,1.08,.85),(5,.66,1.52),(6,.8,1.36),(7,1,1),(25,1,1),(26,.68,1.32),(27,.83,1.24),(28,1.3,.68),(32,1.3,.68),(35,.95,1.14),(44,1.03,.97),(60,1,1),mode='step')
    r.track('chair_back','rotate',(0,0),(4,15),(7,-13),(10,-8),(16,-46),(19,-46),(22,-35),(25,-26),(28,38),(32,38),(35,-23),(41,11),(48,-5),(60,0))
    for i,n in enumerate(('leg_L','leg_R')):
        k=(-1)**i
        r.track(n,'rotate',(0,0),(4,k*22),(7,k*-10),(10,k*2),(16,k*8),(19,k*8),(23+i,k*12),(26+i,k*62),(29+i,k*46),(34+i,k*-18),(41+i,k*9),(60,0))
    r.track('wizard','rotate',(0,0),(7,0),(12,-8),(24,2),(30,15),(35,7),(43,-3),(60,0))
    r.track('hood','rotate',(0,0),(28,0),(33,-17),(39,8),(47,-3),(60,0))
    r.track('beard','rotate',(0,0),(30,0),(35,-19),(40,16),(48,-7),(54,3),(60,0))
    r.alpha('bind_chair_eyes',(0,1),(25,1),(27,.2),(29,.08),(35,.7),(42,.5),(60,1))
    r.save()


def h4():
    r=Rig('H4_beard_UNBOUND'); B=r.bone; S=r.slot
    B('chest',y=-95,length=136); B('head','chest',0,145,80); B('beard_root','head',4,-70,100)
    B('beard_mid','beard_root',0,-76,101); B('beard_tip','beard_mid',12,-93,95); B('staff',x=-205,y=-130,length=320); B('nest','staff',0,300,58)
    for n in ('chest','head','beard_root','beard_mid','beard_tip','staff','nest'): S('bind_'+n,n)
    for i,(parent,x,y) in enumerate((('beard_root',-60,-35),('beard_mid',-34,-15),('beard_mid',64,-42),('beard_tip',3,-42)),1):
        B(f'window_{i}',parent,x,y,22); S(f'bind_window_{i}',f'window_{i}',blend='additive',color='ffffff00')
    r.clip('beard_inflate_window_cascade',60,[(0,'windup_in'),(5,'inhalation_loaded'),(6,'inflate_smear_in'),(8,'inflate_overshoot_stop_in'),(10,'window_1'),(11,'inflate_stop_out'),(12,'window_2'),(14,'window_3'),(16,'window_4'),(18,'beard_tip_rebound'),(20,'nest_rebound'),(33,'exhale_in'),(45,'window_douse_in'),(55,'windows_dark'),(60,'settled')])
    r.track('chest','scale',(0,1,1),(5,.93,.87),(6,.97,1.16),(8,1.12,1.23),(11,1.12,1.23),(17,1.07,1.13),(33,1.08,1.11),(45,.96,.95),(51,1.02,1.02),(60,1,1))
    r.track('head','rotate',(0,0),(5,-8),(8,12),(11,12),(18,4),(33,5),(43,-5),(49,2),(60,0))
    r.track('beard_root','scale',(0,1,1),(5,.88,.89),(6,.72,1.48),(7,.89,1.35),(8,1.45,1.28),(11,1.45,1.28),(16,1.23,1.17),(33,1.2,1.15),(44,.89,.88),(50,1.06,1.05),(60,1,1),mode='step')
    r.track('beard_mid','rotate',(0,0),(7,0),(10,-17),(15,9),(23,-3),(33,0),(42,13),(47,-7),(60,0))
    r.track('beard_tip','rotate',(0,0),(9,0),(13,-26),(18,17),(23,-8),(30,2),(37,0),(46,18),(51,-8),(60,0))
    r.track('staff','rotate',(0,0),(8,0),(13,-5),(17,3),(23,0),(45,4),(50,-2),(60,0))
    r.track('nest','rotate',(0,0),(11,0),(15,9),(20,-6),(28,2),(33,0),(48,-7),(53,3),(60,0))
    for i in range(1,5):
        f=8+2*i; d=43+2*i
        r.track(f'window_{i}','scale',(0,1,1),(f-1,.76,.76),(f,1.27,1.27),(f+4,1,1),(60,1,1))
        r.alpha(f'bind_window_{i}',(0,0),(f-1,0),(f,1),(f+3,.62),(f+7,.86),(d-1,.82),(d,.44),(d+4,0),(60,0))
    r.save()


def h5():
    r=Rig('H5_storm_UNBOUND'); B=r.bone; S=r.slot
    B('chest',y=-96,length=150); B('head','chest',0,153,92); B('mouth','head',0,-48,48)
    B('smile_L','mouth',-39,0,29); B('smile_R','mouth',39,0,29); B('brow','head',0,32,52); B('cardigan','chest',3,34,85)
    B('cloud',x=53,y=227,length=100); B('lightning','cloud',15,-34,186); B('storm_fill','root',0,50,120)
    for n in ('chest','head','mouth','smile_L','smile_R','brow','cardigan','cloud','lightning','storm_fill'):
        S('bind_'+n,n,blend='additive' if n in ('lightning','storm_fill') else None,color='ffffff00' if n in ('lightning','storm_fill') else None)
    for i,x in enumerate((-68,-18,27,79),1):
        B(f'rain_{i}','cloud',x,-25,146); S(f'bind_rain_{i}',f'rain_{i}',color='ffffff00')
    r.clip('forced_smile_thunderstorm',60,[(0,'windup_in'),(5,'grimace_loaded'),(6,'smile_smear_in'),(8,'smile_overshoot_stop_in'),(11,'smile_stop_out'),(13,'cloud_sag'),(15,'rain_surge_in'),(20,'lightning_primary'),(22,'thunder_recoil'),(26,'lightning_echo'),(29,'cardigan_rebound'),(36,'release_smile'),(53,'rain_clear'),(60,'settled')])
    r.track('mouth','scale',(0,1,1),(5,.72,1.15),(6,1.83,.64),(7,1.64,.72),(8,1.42,.77),(11,1.42,.77),(14,1.28,.84),(20,1.33,.83),(22,1.18,.95),(27,1.34,.83),(36,1.31,.84),(43,.91,1.08),(49,1.04,.97),(60,1,1),mode='step')
    for i,n in enumerate(('smile_L','smile_R')):
        d=(-1)**i
        r.track(n,'translate',(0,0,0),(5,d*7,-5),(6,-d*12,9),(8,-d*17,13),(11,-d*17,13),(15,-d*9,8),(21,-d*10,8),(22+i,-d*7,2),(25+i,-d*12,9),(36,-d*8,8),(44,d*2,-1),(60,0,0))
    r.track('head','rotate',(0,0),(5,8),(8,-6),(11,-6),(16,1),(21,1),(22,12),(25,-5),(28,5),(36,1),(43,-3),(60,0))
    r.track('brow','translate',(0,0,0),(7,0,0),(12,0,12),(21,0,7),(24,0,22),(30,0,9),(42,0,0),(60,0,0))
    r.track('cardigan','rotate',(0,0),(9,0),(14,-7),(19,0),(23,0),(26,-15),(29,10),(34,-4),(43,0),(60,0))
    r.track('cloud','translate',(0,0,0),(8,0,0),(13,-6,-24),(16,-12,-37),(20,1,-29),(23,8,-43),(28,-4,-32),(40,-8,-26),(49,4,6),(56,0,-3),(60,0,0))
    r.track('cloud','scale',(0,1,1),(8,1,1),(13,1.21,.83),(17,1.35,1.11),(20,1.46,1.19),(22,1.18,.98),(26,1.36,1.09),(35,1.26,.92),(54,1,1),(60,1,1))
    r.track('lightning','scale',(0,1,1),(20,1.06,1.54),(21,.8,.95),(26,.67,1.18),(27,.5,.8),(60,1,1),mode='step')
    r.alpha('bind_lightning',(0,0),(20,1),(21,.55),(22,0),(26,.52),(27,0),(60,0),mode='step')
    r.alpha('bind_storm_fill',(0,0),(20,.72),(21,.2),(22,0),(26,.29),(27,0),(60,0),mode='step')
    for i in range(1,5):
        n=f'rain_{i}'; f=14+i; rows=[(0,0,0)]; vis=[(0,0)]
        for start in range(f,47,8):
            rows.extend([(start,0,0),(start+5,-37,-155),(start+6,-48,-196)])
            vis.extend([(start,1),(start+4,.61),(start+6,0)])
        r.track(n,'translate',*rows,(60,0,0),mode='linear')
        r.alpha('bind_'+n,*vis,(60,0),mode='step')
    r.save()


if __name__ == '__main__':
    wise(); h2(); h3(); h4(); h5()
    dump('CUES.json', CUES)
    print('built', list(CUES.keys()))
