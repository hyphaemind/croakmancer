// Node 22+ / Chromium or Edge. Launches a real headless browser through CDP.
// Run from any directory: node path/to/art/citadel/board-render.mjs
import { spawn } from 'node:child_process';
import { mkdtemp, readFile, writeFile, rm } from 'node:fs/promises';
import { join, dirname, extname } from 'node:path';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';
import { createServer } from 'node:http';
import assert from 'node:assert/strict';
const dir=dirname(fileURLToPath(import.meta.url));
const formats={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.svg':'image/svg+xml','.png':'image/png','.webp':'image/webp'};
// Serve only immediate render assets from this directory; menu SVG <use> needs a shared origin.
const server=createServer(async(req,res)=>{
 const path=new URL(req.url,'http://localhost').pathname;
 const asset=/^\/([a-z0-9_.-]+)$/i.exec(path)?.[1], type=asset&&formats[extname(asset)];
 if(!type){res.writeHead(404).end();return;}
 try{const content=await readFile(join(dir,asset));res.writeHead(200,{'Content-Type':type,'Cache-Control':'no-store'}).end(content);}
 catch{res.writeHead(404).end();}
});
await new Promise((ok,fail)=>{server.once('error',fail);server.listen(0,'127.0.0.1',ok);});
const browser=process.env.CHROMIUM_PATH || (process.platform==='win32'?'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe':'chromium');
const profile=await mkdtemp(join(tmpdir(),'citadel-render-'));
const chrome=spawn(browser,['--headless=new','--disable-gpu','--no-first-run','--disable-background-networking','--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'],{stdio:'ignore'});
let launchError;chrome.on('error',e=>{launchError=e;});
const delay=ms=>new Promise(r=>setTimeout(r,ms));
let ws;
try{
 let port;
 for(let i=0;i<100&&!port;i++){
   if(launchError)throw launchError;
   try{port=(await readFile(join(profile,'DevToolsActivePort'),'utf8')).split(/\r?\n/)[0];}catch{await delay(150);}
 }
 assert(port,'Chromium did not expose a DevTools port');
 const targets=await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
 const target=targets.find(t=>t.type==='page'&&t.url==='about:blank');assert(target,'No Chromium page target');
 ws=new WebSocket(target.webSocketDebuggerUrl);
 await new Promise((res,rej)=>{ws.addEventListener('open',res,{once:true});ws.addEventListener('error',rej,{once:true});});
 let id=0;const pending=new Map(),errors=[];
 const requests=new Map();
 ws.addEventListener('message',({data})=>{const m=JSON.parse(data);if(m.id){const [resolve,reject]=pending.get(m.id);pending.delete(m.id);m.error?reject(m.error):resolve(m.result);}else if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text);else if(m.method==='Network.requestWillBeSent')requests.set(m.params.requestId,m.params.request.url);else if(m.method==='Network.loadingFailed'&&!m.params.canceled)errors.push(`${requests.get(m.params.requestId)}: ${m.params.errorText || m.params.blockedReason || 'load failed'}`);});
 const cdp=(method,params={})=>new Promise((res,rej)=>{pending.set(++id,[res,rej]);ws.send(JSON.stringify({id,method,params}));});
 const evalJS=async expression=>{const r=await cdp('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);return r.result.value;};
 await cdp('Page.enable');await cdp('Runtime.enable');await cdp('Network.enable');
 await cdp('Emulation.setDeviceMetricsOverride',{width:1920,height:1080,deviceScaleFactor:1,mobile:false});
 const url=`http://127.0.0.1:${server.address().port}/board.html`;
 const go=async suffix=>{
   await cdp('Page.navigate',{url:url+suffix});
   for(let i=0;i<100;i++){
     if(await evalJS(`location.search===${JSON.stringify(suffix)} && document.readyState==='complete' && !!document.querySelector('.cell') && [...document.images].every(e=>e.complete&&e.naturalWidth)`))return;
     await delay(100);
   }
   const detail=await evalJS(`({href:location.href,status:document.readyState,cell:!!document.querySelector('.cell'),assets:[...new Set([...document.images].filter(i=>!i.naturalWidth).map(i=>i.src))]})`);
   throw Error(`Layout or assets did not load: ${suffix} ${JSON.stringify({detail,errors})}`);
 };
 const capture=async name=>{
   const {data}=await cdp('Page.captureScreenshot',{format:'png',fromSurface:true,captureBeyondViewport:false});
   const png=Buffer.from(data,'base64');
   assert.deepEqual([png.readUInt32BE(16),png.readUInt32BE(20)],[1920,1080]);
   await writeFile(name,png);
 };
 for(const [name,count,file] of [['a',30,'base_A.png'],['b',30,'base_B.png'],['bonus',42,'bonus_fit.png']]){
   await go(`?layout=${name}`);
   const proof=await evalJS(`(()=>{
     const d=s=>document.querySelector(s), all=s=>[...document.querySelectorAll(s)];
     const r=s=>{const a=d(s).getBoundingClientRect();return [a.x,a.y,a.width,a.height]};
     const cells=all('.cell'), k=d('.king img'), king=r('.king img'), fit=Math.min(king[2]/k.naturalWidth,king[3]/k.naturalHeight);
     const inside=x=>{const a=x.getBoundingClientRect();return a.x>=0&&a.y>=0&&a.right<=1920&&a.bottom<=1080&&a.width>0};
     return {stage:r('#stage'),grid:r('#grid'),cell:r('.cell'),header:r('.reel-top'),hud:r('.hud'),visible:all('.hud :is(button,a)').every(inside),count:cells.length,
       tiers:all('#candelabrum .candle-tier').map(e=>e.querySelectorAll('.candle').length),stands:all('#candelabrum svg').length,flames:all('#candelabrum .flame').filter(inside).length,charge:d('#charge').textContent,
       arch:r('#arch-outline'),piers:[r('#left-pier'),r('#right-pier')],gateBehind:getComputedStyle(d('#gate-frame')).pointerEvents==='none' && Number(getComputedStyle(d('#gate-frame')).zIndex)<Number(getComputedStyle(d('.reels')).zIndex),
       clear:cells.every(e=>{const a=e.getBoundingClientRect();return [[4,4],[64,64],[124,124]].every(([x,y])=>e.contains(document.elementFromPoint(a.left+x,a.top+y)))}),
       king,portrait:[k.naturalWidth*fit,k.naturalHeight*fit],images:[...new Set(all('.cell img').map(e=>e.getAttribute('src')))]};
   })()`);
   assert.deepEqual(proof.stage,[0,0,1920,1080]);assert.deepEqual(proof.grid.slice(2),[768,count/6*128]);assert.deepEqual(proof.cell.slice(2),[128,128]);assert.equal(proof.count,count);
   const charge=name==='bonus'?9:0; assert.deepEqual([proof.stands,proof.tiers,proof.flames,proof.charge],[1,[3,3,3],charge,`${charge} / 9`]);
   assert(proof.visible&&proof.clear&&proof.gateBehind);assert(proof.grid[1]+proof.grid[3]<proof.hud[1]);
   assert(proof.images.includes('H1_wise.png')&&proof.images.includes('board-diamond-stone.svg'));assert(!proof.images.some(s=>/h2|l5/i.test(s)));
   const [gx,gy,gw,gh]=proof.grid,[lp,rp]=proof.piers,[kx,ky,kw,kh]=proof.king;
   assert.deepEqual([lp[0]+lp[2],rp[0],lp[1],rp[1],lp[3],rp[3]],[gx,gx+gw,gy,gy,gh,gh]);
   assert(proof.arch[0]<gx && proof.arch[0]+proof.arch[2]>gx+gw && proof.arch[1]<ky && Math.abs(proof.arch[1]+proof.arch[3]-gy)<1);
   assert.equal(kx+kw/2,gx+gw/2);assert(ky>=0&&ky+kh<=proof.header[1]&&proof.portrait[1]>=50&&proof.portrait[0]>=30);
   assert.deepEqual(errors,[]);await capture(join(dir,file));console.log(file,JSON.stringify(proof));
 }
 await go('?layout=a&proclamation=1');
 assert.deepEqual(await evalJS(`[document.querySelector('#proclamation').open,document.querySelectorAll('#trumpets svg').length,document.querySelectorAll('#confetti i').length]`),[true,2,90]);
 await capture(join(dir,'proclamation.png'));console.log('proclamation.png: modal, two trumpets, 90 confetti pieces.');
 assert.deepEqual(await evalJS(`(()=>{const d=s=>document.querySelector(s);d('#proclamation .close').click();d('#plus').click();const bet=d('#bet').value;d('#cast').click();const balance=d('#balance').value;d('#auto').click();const active=d('#auto').getAttribute('aria-pressed');d('#auto').click();return [bet,balance,active];})()`),['$1.50','$1,248.50','true']);
 for(const menu of ['buy','settings']){
   await go('?layout=a');
   const click=await evalJS(`(()=>{const a=document.getElementById(${JSON.stringify(menu)}), href=a.getAttribute('href');setTimeout(()=>a.click(),0);return href;})()`);
   assert.equal(click,`menus.html?menu=${menu}`);
   let actual;
   for(let i=0;i<100;i++){
     try{actual=await evalJS(`location.pathname.endsWith('/menus.html')&&location.search===${JSON.stringify(`?menu=${menu}`)}&&document.getElementById(${JSON.stringify(`${menu}-tab`)})?.getAttribute('aria-current')==='page'&&document.getElementById(${JSON.stringify(menu)}).hidden===false`);}catch{}
     if(actual)break;await delay(100);
   }
   assert(actual,`${menu} did not open its real menu`);console.log(`Verified navigation: menus.html?menu=${menu}`);
 }
 await go('?layout=a');
 await cdp('Emulation.setDeviceMetricsOverride',{width:1440,height:900,deviceScaleFactor:1,mobile:false});
 await delay(150);
 assert.deepEqual(await evalJS(`(()=>{let r=document.querySelector('#stage').getBoundingClientRect();return [r.x,r.y,r.width,r.height]})()`),[0,45,1440,810]);
 assert.deepEqual(errors,[]);console.log('Proclamation, demo controls, and 1440×900 letterbox verified; zero page/network errors.');
}finally{
 if(ws)ws.close();chrome.kill();server.close();await delay(300);await rm(profile,{recursive:true,force:true,maxRetries:8,retryDelay:200}).catch(()=>{});
}
