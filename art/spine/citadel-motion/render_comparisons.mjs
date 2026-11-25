// Node 22+, local Edge/Chrome, ffmpeg and ffprobe. No npm packages.
// From any directory: node <path>/render_comparisons.mjs [--scene ID] [--out DIRECTORY]
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { spawn, spawnSync } from 'node:child_process';
import { once } from 'node:events';
import { createReadStream } from 'node:fs';
import { access, mkdir, mkdtemp, readFile, rename, rm, stat, writeFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { homedir, tmpdir } from 'node:os';
import { dirname, extname, isAbsolute, join, relative, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { setTimeout as delay } from 'node:timers/promises';
import { FPS, SCENE_FRAMES, motionWav } from './motion_audio.mjs';

const dir=dirname(fileURLToPath(import.meta.url));
const root=resolve(dir,'../../..');
const realReview=join(dir,'review.html'), realOut=join(dir,'comparisons');
const reviewRoute='/art/spine/citadel-motion/review.html';
const boardRoute='/art/citadel/board.html';
const premiumSource=join(root,'art/citadel/wise-production/H1_wise_max_win.mp4');
const opts=Object.freeze({reduce:false,turbo:false,win:100,bet:1,stage:3});
const ffmpeg=process.env.FFMPEG_PATH || 'ffmpeg', ffprobe=process.env.FFPROBE_PATH || 'ffprobe';
const [width,height]=[960,540], [outWidth,outHeight]=[1968,656];
const scenes={
 reelSpin:{title:'Reel spin & landing',before:'Original Cast demo',note:'Actual Cast: instant grid swap and status toast; no reel animation.',kind:'cast'},
 premiumWin:{title:'Premium max win',before:'Original Wise max-win clip',note:'H1_wise_max_win.mp4 · 25 fps source · final pose held to match length.',kind:'video'},
 scatter:{title:'Hexbook anticipation & landing',before:'Original static baseline',note:'Royal hexbook in the original board; no Scatter / landing event.',kind:'base'},
 hexWheel:{title:'Hex Wheel',before:'Original static baseline',note:'Original brass Hex Wheel; no spin or result event.',kind:'base'},
 fireball:{title:'Fireball',before:'Original static baseline',note:'Original base board; no Fireball event.',kind:'base'},
 stageUp:{title:'Backfire stage-up',before:'Original static baseline',note:'Original Stage III board (9 / 9); no stage transition event.',kind:'bonus'},
 tierUpgrade:{title:'Big win tiers: Big Hex to CROAKMANCER',before:'Original static baseline',note:'Original proclamation demo opened directly; no tier-upgrade event.',kind:'proclaim'},
};

function args(argv){
 let review=realReview,out=realOut;const ids=[];
 for(let i=0;i<argv.length;i++){
   const flag=argv[i];
   if(flag==='--help'){console.log(`Usage: node render_comparisons.mjs [--scene ID ...] [--review FILE --out DIRECTORY]\nScenes: ${Object.keys(scenes).join(', ')}\nOverrides: CHROMIUM_PATH, FFMPEG_PATH, FFPROBE_PATH, CITADEL_SCRATCH`);return null;}
   if(!['--review','--out','--scene'].includes(flag)||!argv[i+1]||argv[i+1].startsWith('--'))throw Error(`Expected --review FILE, --out DIRECTORY or --scene ID; got ${flag}`);
   const v=argv[++i];
   if(flag==='--review')review=resolve(v);
   if(flag==='--out')out=resolve(v);
   if(flag==='--scene'){if(!Object.hasOwn(scenes,v))throw Error(`Unknown scene: ${v}`);if(!ids.includes(v))ids.push(v);}
 }
 if(review!==realReview && !outside(realOut,out))throw Error('Use --out outside comparisons/ when running a nonproduction --review.');
 return {review,out,ids:ids.length?ids:Object.keys(scenes)};
}
function outside(parent,path){const rel=relative(parent,path);return rel==='..'||rel.startsWith('..'+sep)||isAbsolute(rel);}
const contentTypes={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.mjs':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.svg':'image/svg+xml','.png':'image/png','.webp':'image/webp','.gif':'image/gif','.jpg':'image/jpeg','.jpeg':'image/jpeg','.json':'application/json','.mp4':'video/mp4','.webm':'video/webm','.wav':'audio/wav','.woff2':'font/woff2','.avif':'image/avif'};
async function serve(review){
 const server=createServer(async(req,res)=>{
   try{
     const route=decodeURIComponent(new URL(req.url,'http://localhost').pathname);
     if(route==='/favicon.ico')return res.writeHead(204).end();
     if(!['GET','HEAD'].includes(req.method))return res.writeHead(405).end();
     const file=route===reviewRoute?review:resolve(root,'.'+route);
     if(route!==reviewRoute && outside(root,file))return res.writeHead(404).end();
     const type=contentTypes[extname(file).toLowerCase()];
     if(!type)return res.writeHead(404).end();
     const info=await stat(file);if(!info.isFile())return res.writeHead(404).end();
     const headers={'Content-Type':type,'Cache-Control':'no-store','Accept-Ranges':'bytes'};
     let start=0,end=info.size-1,status=200;
     if(req.headers.range){
       const match=/^bytes=(\d*)-(\d*)$/.exec(req.headers.range);
       if(!match||(!match[1]&&!match[2]))return res.writeHead(416,{'Content-Range':`bytes */${info.size}`}).end();
       if(match[1]){start=Number(match[1]);if(match[2])end=Math.min(end,Number(match[2]));}
       else start=Math.max(0,info.size-Number(match[2]));
       if(start>end)return res.writeHead(416,{'Content-Range':`bytes */${info.size}`}).end();
       status=206;headers['Content-Range']=`bytes ${start}-${end}/${info.size}`;
     }
     headers['Content-Length']=end-start+1;res.writeHead(status,headers);
     if(req.method==='HEAD'||!info.size)return res.end();
     const data=createReadStream(file,{start,end});data.on('error',e=>res.destroy(e));res.on('close',()=>data.destroy());data.pipe(res);
   }catch{if(!res.headersSent)res.writeHead(404).end();else res.destroy();}
 });
 server.listen(0,'127.0.0.1');await once(server,'listening');
 return {server,origin:`http://127.0.0.1:${server.address().port}`};
}
function getProbe(file){
 const r=spawnSync(ffprobe,['-v','error','-show_streams','-show_format','-of','json',file],{encoding:'utf8'});
 if(r.error||r.status!==0)throw Error(`ffprobe could not read ${file}: ${r.error||r.stderr}`);
 return JSON.parse(r.stdout);
}
async function executable(){
 if(process.env.CHROMIUM_PATH)return process.env.CHROMIUM_PATH;
 if(process.platform!=='win32')return 'chromium';
 const roots=[process.env.ProgramFiles,process.env['ProgramFiles(x86)'],process.env.LOCALAPPDATA].filter(Boolean);
 for(const base of roots)for(const suffix of ['Microsoft/Edge/Application/msedge.exe','Google/Chrome/Application/chrome.exe']){
   const p=join(base,suffix);if(await access(p).then(()=>true,()=>false))return p;
 }
 throw Error('Set CHROMIUM_PATH to the local Edge or Chrome executable.');
}
async function connect(profile,resources){
 const browser=spawn(await executable(),['--headless=new','--disable-background-networking','--disable-gpu','--no-first-run','--hide-scrollbars','--disable-background-timer-throttling','--disable-renderer-backgrounding','--autoplay-policy=no-user-gesture-required','--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'],{stdio:'ignore',windowsHide:true});
 resources.browser=browser;
 let launchError;browser.on('error',e=>{launchError=e;});
 let port;
 for(let i=0;i<120&&!port;i++){
   if(launchError||browser.exitCode!==null)throw Error(`Chromium did not launch: ${launchError||browser.exitCode}`);
   try{port=(await readFile(join(profile,'DevToolsActivePort'),'utf8')).split(/\s+/)[0];}catch{await delay(100);}
 }
 assert(port,'Chromium did not expose DevToolsActivePort');
 const tabs=await (await fetch(`http://127.0.0.1:${port}/json/list`,{signal:AbortSignal.timeout(5000)})).json();
 const tab=tabs.find(t=>t.type==='page'&&t.url==='about:blank');assert(tab,'Chromium has no blank page target');
 const ws=resources.ws=new WebSocket(tab.webSocketDebuggerUrl);await once(ws,'open',{signal:AbortSignal.timeout(10000)});
 let seq=0;const pending=new Map(),errors=[];
 ws.addEventListener('message',({data})=>{
   const msg=JSON.parse(data);
   if(msg.id){const p=pending.get(msg.id);if(!p)return;pending.delete(msg.id);clearTimeout(p.timer);msg.error?p.reject(Error(msg.error.message)):p.resolve(msg.result);}
   else if(msg.method==='Runtime.exceptionThrown')errors.push(msg.params.exceptionDetails.exception?.description||msg.params.exceptionDetails.text);
   else if(msg.method==='Network.responseReceived' && msg.params.response.status>=400)errors.push(`${msg.params.response.status}: ${msg.params.response.url}`);
 });
 ws.addEventListener('close',()=>{for(const p of pending.values()){clearTimeout(p.timer);p.reject(Error('Chromium CDP closed'));}pending.clear();});
 const cdp=(method,params={})=>new Promise((resolve,reject)=>{
   const id=++seq;if(ws.readyState!==WebSocket.OPEN){reject(Error('Chromium CDP is not open'));return;}
   const timer=setTimeout(()=>{pending.delete(id);reject(Error(`CDP timed out: ${method}`));},30000);
   pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params}));
 });
 const evaluate=async expression=>{
   const r=await cdp('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});
   if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);
   return r.result.value;
 };
 for(const agent of ['Page','Runtime','Network'])await cdp(`${agent}.enable`);
 await cdp('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false});
 const navigate=async url=>{
   errors.length=0;const r=await cdp('Page.navigate',{url});if(r.errorText)throw Error(r.errorText);
   for(let i=0;i<200;i++){
     let ok;try{ok=await evaluate(`location.href===${JSON.stringify(url)} && document.readyState==='complete'`);}catch(e){if(!/context|navigat/i.test(e.message))throw e;}
     if(ok){const bad=await evaluate(`[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src)`);assert(!bad.length,`Unloaded images: ${bad.join(', ')}`);return;}
     await delay(40);
   }
   throw Error(`Page did not finish loading: ${url} (${errors.join('; ')})`);
 };
 const checkErrors=()=>assert.deepEqual(errors,[],'Chromium page errors');
 const screenshot=async()=>{
   const {data}=await cdp('Page.captureScreenshot',{format:'png',fromSurface:true,captureBeyondViewport:false});
   const png=Buffer.from(data,'base64');assert.deepEqual([png.readUInt32BE(16),png.readUInt32BE(20)],[width,height]);return png;
 };
 return {evaluate,navigate,checkErrors,screenshot};
}

async function snapshotBoard(page,origin,kind,work){
 const query=kind==='bonus'?'?layout=bonus':kind==='proclaim'?'?layout=a&proclamation=1':'?layout=a';
 await page.navigate(origin+boardRoute+query);
 const state=await page.evaluate(`(async()=>{await document.fonts.ready;return [document.querySelectorAll('#grid .cell').length,document.querySelector('#proclamation').open]})()`);
 assert.deepEqual(state,[kind==='bonus'?42:30,kind==='proclaim']);page.checkErrors();
 const snap=async tag=>{const path=join(work,`${kind}-${tag}.png`);await writeFile(path,await page.screenshot());return path;};
 if(kind!=='cast')return [await snap('idle')];
 const idle=await snap('idle');
 const clicked=await page.evaluate(`(async()=>{
  const d=document, grid=d.querySelector('#grid'), toast=d.querySelector('#toast'), before=grid.textContent+grid.innerHTML;
  d.querySelector('#cast').click();getComputedStyle(toast).opacity;
  await Promise.allSettled(toast.getAnimations().map(a=>a.finished));
  await Promise.all([...grid.querySelectorAll('img')].map(i=>i.decode()));
  return [grid.innerHTML!==before,toast.textContent,getComputedStyle(toast).opacity,d.querySelector('#balance').value];
 })()`);
 assert.deepEqual(clicked,[true,'Cast recorded','1','$1,249.00']);page.checkErrors();
 const cast=await snap('cast');
 // Observe the existing timeout and opacity transition; don't reconstruct an old reel sequence.
 const settled=await page.evaluate(`(async()=>{const t=document.querySelector('#toast');while(t.classList.contains('toast-on'))await new Promise(r=>setTimeout(r,30));getComputedStyle(t).opacity;await Promise.allSettled(t.getAnimations().map(a=>a.finished));return getComputedStyle(t).opacity;})()`);
 assert.equal(settled,'0');
 return [idle,cast,await snap('settled')];
}

function graphic(title,before,note,frames){
 const canvas=document.createElement('canvas');canvas.width=1968;canvas.height=656;
 const c=canvas.getContext('2d');c.fillStyle='#101512';c.fillRect(0,0,1968,656);
 c.textBaseline='top';c.fillStyle='#eed9a6';c.font='bold 29px Georgia, serif';c.fillText(title,16,13);
 c.textAlign='right';c.fillStyle='#b1bdaf';c.font='bold 15px sans-serif';c.fillText('CROAKMANCER / CITADEL MOTION',1952,20);c.textAlign='left';
 c.fillStyle='#2d251b';c.fillRect(16,51,960,31);c.fillStyle='#1e342a';c.fillRect(992,51,960,31);
 c.font='bold 17px sans-serif';c.fillStyle='#f5dcae';c.fillText('BEFORE  /  '+before,28,57);
 c.fillStyle='#d5efdc';c.fillText('AFTER  /  Motion review + original procedural audio',1004,57);
 c.font='15px sans-serif';c.fillStyle='#c0ccbd';c.fillText(note,16,634);
 c.textAlign='right';c.fillText(`${frames} frames  ·  60 fps  ·  ${(frames/60).toFixed(2)} s`,1952,634);
 return canvas.toDataURL('image/png').split(',')[1];
}

function encoder({baseline,graphicFile,wav,temp,frames,kind}){
 const still=(n,name)=>`[${n}:v]setsar=1,format=yuv420p,tpad=stop_mode=clone:stop=${frames-1},setpts=N/(${FPS}*TB)[${name}]`;
 const input=['-hide_banner','-loglevel','error','-nostdin','-y','-filter_complex_threads','2','-f','image2pipe','-framerate',String(FPS),'-vcodec','png','-i','pipe:0'];
 for(const file of baseline){if(kind!=='video')input.push('-framerate',String(FPS));input.push('-i',file);}
 const bg=baseline.length+1, audio=bg+1;
 input.push('-framerate',String(FPS),'-i',graphicFile,'-i',wav);
 let left;
 if(kind==='video') left=`[1:v]fps=${FPS},scale=${width}:${height}:force_original_aspect_ratio=decrease:flags=lanczos,pad=${width}:${height}:(ow-iw)/2:(oh-ih)/2:color=0x101512,setsar=1,format=yuv420p,tpad=stop_mode=clone:stop=${frames},trim=end_frame=${frames},setpts=N/(${FPS}*TB)[left]`;
 else if(kind==='cast') left=`${still(1,'idle')};${still(2,'clicked')};${still(3,'settled')};[idle]trim=end_frame=10[a];[clicked]trim=end_frame=84[b];[settled]trim=end_frame=${frames-94}[c];[a][b][c]concat=n=3:v=1:a=0,fps=${FPS}[left]`;
 else left=still(1,'left');
 const filters=[left,still(bg,'bg'),'[0:v]setsar=1,format=yuv420p[right]','[bg][left]overlay=x=16:y=88:repeatlast=0[half]','[half][right]overlay=x=992:y=88:repeatlast=0[video]'].join(';');
 const child=spawn(ffmpeg,[...input,'-filter_complex',filters,'-map','[video]','-map',`${audio}:a:0`,'-map_metadata','-1','-map_chapters','-1','-c:v','libx264','-threads:v','4','-preset','fast','-crf','17','-pix_fmt','yuv420p','-r',String(FPS),'-frames:v',String(frames),'-c:a','aac','-b:a','192k','-movflags','+faststart',temp],{stdio:['pipe','ignore','pipe'],windowsHide:true});
 let stderr='',failure=null;
 child.stderr.setEncoding('utf8');child.stderr.on('data',text=>{stderr=(stderr+text).slice(-12000);});
 child.stdin.on('error',e=>{failure=e;});
 const done=new Promise(resolve=>{
   child.on('error',e=>{failure=e;});child.on('close',code=>resolve(code===0&&!failure?null:Error(`ffmpeg failed (${code}): ${stderr||failure||'no diagnostic'}`)));
 });
 const push=async bytes=>{
   if(failure||child.exitCode!==null||child.stdin.destroyed)throw await done || Error('ffmpeg quit before receiving every frame');
   if(!child.stdin.write(bytes)){
     const result=await new Promise(resolve=>{
       const settle=r=>{child.stdin.off('drain',drained);child.stdin.off('close',closed);resolve(r);},drained=()=>settle(true),closed=()=>settle(false);
       child.stdin.once('drain',drained);child.stdin.once('close',closed);
     });
     if(!result)throw await done || Error('ffmpeg input closed before receiving every frame');
   }
 };
 return {child,done,push};
}

async function render(){
 const cli=args(process.argv.slice(2));if(!cli)return;
 await access(cli.review);
 const scratch=process.env.CITADEL_SCRATCH || (process.platform==='win32' && process.env.LOCALAPPDATA ? join(process.env.LOCALAPPDATA,'hermes','cache','scratch') : process.env.TMPDIR || tmpdir());
 await mkdir(scratch,{recursive:true});
 const work=await mkdtemp(join(scratch,'citadel-encoder-'));
 const resources={};const results=[];
 try{
   if(cli.ids.includes('premiumWin')){
     const p=getProbe(premiumSource);assert.equal(p.streams.filter(s=>s.codec_type==='video').length,1,'Original Wise video is unavailable');
     assert(!p.streams.some(s=>s.codec_type==='audio'),'Wise source unexpectedly has audio; do not silently discard an extant before track');
   }
   const {server,origin}=await serve(cli.review);resources.server=server;
   const page=await connect(join(work,'profile'),resources);
   const sources=new Map([['video',[premiumSource]]]);
   for(const id of cli.ids){const {kind}=scenes[id];if(!sources.has(kind))sources.set(kind,await snapshotBoard(page,origin,kind,work));}
   await page.navigate(origin+reviewRoute);
   const contract=await page.evaluate(`(async()=>{
     if(typeof window.motionReady?.then!=='function'||typeof window.motionFrame!=='function')throw Error('Missing motionReady Promise or motionFrame function');
     await window.motionReady;const c=document.querySelector('canvas#view');return c?[c.width,c.height]:null;
   })()`);
   assert.deepEqual(contract,[width,height],'Review canvas is not at the required logical size');page.checkErrors();
   await mkdir(cli.out,{recursive:true});
   for(const id of cli.ids){
     const scene=scenes[id],frames=SCENE_FRAMES[id], temp=join(cli.out,`.${id}.${process.pid}.partial.mp4`), final=join(cli.out,`${id}.mp4`);
     const graphicFile=join(work,`${id}-layout.png`),wav=join(work,`${id}.wav`);
     const layout=await page.evaluate(`(${graphic.toString()})(${[scene.title,scene.before,scene.note,frames].map(x=>JSON.stringify(x)).join(',')})`);
     await Promise.all([writeFile(graphicFile,Buffer.from(layout,'base64')),writeFile(wav,motionWav(id))]);
     const enc=encoder({baseline:sources.get(scene.kind),graphicFile,wav,temp,frames,kind:scene.kind});
     try{
       for(let frame=0;frame<frames;frame++){
         const data=await page.evaluate(`(async()=>{
           const result=await window.motionFrame(${JSON.stringify(id)},${frame},${JSON.stringify(opts)});
           if(result===false)throw Error('Viewer rejected ${id} frame ${frame}');
           return document.querySelector('canvas#view').toDataURL('image/png').split(',')[1];
         })()`);
         const png=Buffer.from(data||'','base64');assert(png.length>24,`Empty canvas at ${id} frame ${frame}`);
         await enc.push(png);
       }
       page.checkErrors();enc.child.stdin.end();const error=await enc.done;if(error)throw error;
       const probe=getProbe(temp),v=probe.streams.find(s=>s.codec_type==='video'),a=probe.streams.find(s=>s.codec_type==='audio');
       assert.deepEqual([v?.codec_name,v?.width,v?.height,v?.avg_frame_rate,Number(v?.nb_frames),a?.codec_name,Number(a?.sample_rate),a?.channels],['h264',outWidth,outHeight,'60/1',frames,'aac',48000,2]);
       assert(Math.abs(Number(a.duration)-frames/FPS)<.002,`Wrong audio duration on ${id}: ${a.duration}`);
       const sha256=createHash('sha256').update(await readFile(temp)).digest('hex');
       await rename(temp,final);
       const result={id,file:`${id}.mp4`,baseline:scene.before,detail:scene.note,frames,fps:FPS,duration:frames/FPS,width:outWidth,height:outHeight,afterAudio:'Original procedural stereo',beforeAudio:'None in source',sha256};
       results.push(result);console.log(`${result.file} · ${frames} frames @ ${FPS} fps · ${scene.before} · ${sha256.slice(0,12)}`);
     }finally{
       if(enc.child.exitCode===null)enc.child.kill();await enc.done;await rm(temp,{force:true});
     }
   }
   const report=cli.ids.length===Object.keys(scenes).length?'results.json':`results-${cli.ids.join('-')}.json`;
   await writeFile(join(cli.out,report),JSON.stringify({source:cli.review===realReview?reviewRoute:'External review override',options:opts,videos:results},null,2)+'\n');
 }finally{
   resources.ws?.close();resources.browser?.kill();resources.server?.closeAllConnections();resources.server?.close();
   await rm(work,{recursive:true,force:true,maxRetries:8,retryDelay:150}).catch(e=>console.error(`Could not remove scratch directory ${work}: ${e.message}`));
 }
}

render().catch(e=>{console.error(e.stack||e);process.exitCode=1;});
