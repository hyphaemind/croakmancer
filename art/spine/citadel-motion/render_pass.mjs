// Render a Croakmancer review sequence to video with its mixed soundtrack.
//   node render_pass.mjs --seq teaseTrigger --scenes hexbookTease,hexHour --audio ../../audio/mix/teaseTrigger.wav --out comparisons/pass3/teaseTrigger.mp4 [--opts '{"miss":true}'] [--label "AFTER"] [--root <repo root>]
// Frames come from window.motionFrame (the same code the player runs), 60 fps, deterministic.
import assert from 'node:assert/strict';
import { mkdtemp, readFile, writeFile, rm, mkdir } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { createServer } from 'node:http';
import { spawn, spawnSync } from 'node:child_process';
import { resolve, join, extname, sep, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const arg = k => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : undefined; };
const root = resolve(arg('root') || resolve(here, '../../..'));
const scenes = (arg('scenes') || '').split(',').filter(Boolean);
const opts = JSON.parse(arg('opts') || '{}');
const out = resolve(here, arg('out'));
const audio = arg('audio') ? resolve(here, arg('audio')) : null;
const label = arg('label') || '';
const ffmpeg = process.env.FFMPEG_PATH || 'C:/Users/Garza/AppData/Local/hermes/tools/ffmpeg-9.0.1-win32-x64/bin/ffmpeg.exe';
const browser = process.env.CHROMIUM_PATH || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
assert(scenes.length && out, 'need --scenes and --out');

const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.ogg': 'audio/ogg', '.m4a': 'audio/mp4' };
const srv = createServer(async (req, res) => {
  try {
    const p = resolve(root, '.' + decodeURIComponent(new URL(req.url, 'http://x').pathname));
    if (!p.startsWith(root + sep)) throw Error('outside');
    res.setHeader('Content-Type', types[extname(p)] || 'application/octet-stream');
    res.end(await readFile(p));
  } catch { res.writeHead(404).end(); }
});
await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
const scratch = process.env.LOCALAPPDATA ? join(process.env.LOCALAPPDATA, 'hermes/cache/scratch') : here;
const profile = await mkdtemp(join(scratch, 'pass3-'));
const frames = await mkdtemp(join(scratch, 'pass3-frames-'));
const proc = spawn(browser, ['--headless=new', '--disable-extensions', '--no-first-run', '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], { stdio: 'ignore' });
const delay = n => new Promise(r => setTimeout(r, n));
let ws;
try {
  let port;
  for (let i = 0; i < 120 && !port; i++) { try { port = (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split(/\s/)[0]; } catch { await delay(60); } }
  const target = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page');
  ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise(ok => (ws.onopen = ok));
  let n = 0; const pending = new Map(), errors = [];
  ws.onmessage = ({ data }) => { const m = JSON.parse(data); if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.text); if (m.id) { const [a, b] = pending.get(m.id); pending.delete(m.id); m.error ? b(Error(m.error.message)) : a(m.result); } };
  const call = (method, params = {}) => new Promise((a, b) => { pending.set(++n, [a, b]); ws.send(JSON.stringify({ id: n, method, params })); });
  const ev = async e => { const r = await call('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
  await call('Runtime.enable');
  await call('Page.navigate', { url: `http://127.0.0.1:${srv.address().port}/art/spine/citadel-motion/review.html` });
  for (let i = 0; i < 150 && !(await ev('!!window.motionReady').catch(() => false)); i++) await delay(60);
  await ev('window.motionReady');
  let k = 0;
  for (const id of scenes) {
    const N = await ev(`CitadelMotion.N[${JSON.stringify(id)}]`);
    assert(N > 0, 'unknown scene ' + id);
    for (let f = 0; f < N; f += 6) {
      const urls = await ev(`(()=>{const o=${JSON.stringify(opts)},out=[],src=document.getElementById('view'),c=document.createElement('canvas');c.width=960;c.height=540;const x=c.getContext('2d');for(let f=${f};f<Math.min(${N},${f}+6);f++){motionFrame(${JSON.stringify(id)},f,o);x.drawImage(src,0,0);const L=${JSON.stringify(label)};if(L){x.font='600 15px Segoe UI, sans-serif';const w=x.measureText(L).width+20;x.fillStyle='rgba(8,14,12,.82)';x.fillRect(10,10,w,26);x.fillStyle='#f1dfb2';x.fillText(L,20,28)}out.push(c.toDataURL('image/png'))}return out})()`);
      for (const u of urls) await writeFile(join(frames, String(k++).padStart(5, '0') + '.png'), Buffer.from(u.split(',')[1], 'base64'));
    }
  }
  assert.deepEqual(errors, []);
  await mkdir(dirname(out), { recursive: true });
  const args = ['-v', 'error', '-y', '-framerate', '60', '-i', join(frames, '%05d.png')];
  if (audio) args.push('-i', audio); else args.push('-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo');
  // Hold the last frame while the sound tail (resolve stings, reverb) finishes; the mix is never shorter than the picture.
  const tail = audio ? ['-vf', 'tpad=stop_mode=clone:stop_duration=3', '-shortest'] : ['-t', (k / 60).toFixed(4)];
  args.push('-map', '0:v', '-map', '1:a', ...tail, '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', out);
  const r = spawnSync(ffmpeg, args, { encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
  console.log(`${out} · ${k} frames @ 60 fps · ${(k / 60).toFixed(3)} s · audio ${audio ? 'mixed' : 'silent'}`);
} finally {
  ws?.close(); proc.kill(); srv.closeAllConnections?.(); srv.close(); await delay(250);
  await rm(profile, { recursive: true, force: true, maxRetries: 8, retryDelay: 150 }).catch(() => {});
  await rm(frames, { recursive: true, force: true, maxRetries: 8, retryDelay: 150 }).catch(() => {});
}
