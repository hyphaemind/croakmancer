// Real-browser audio playback check for the review player (headless Edge, autoplay allowed).
//   node test-audio.mjs
// Plays every cue-sheet scene through review.html with sound on and asserts: the AudioContext runs,
// the cue sheet scheduled sources, none were dropped as late, and no page errors were thrown.
import assert from 'node:assert/strict';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { createServer } from 'node:http';
import { spawn } from 'node:child_process';
import { resolve, join, extname, sep, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url)), root = resolve(here, '../../..');
const browser = process.env.CHROMIUM_PATH || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.ogg': 'audio/ogg', '.m4a': 'audio/mp4' };
const srv = createServer(async (req, res) => {
  try {
    const p = resolve(root, '.' + decodeURIComponent(new URL(req.url, 'http://x').pathname));
    if (!p.startsWith(root + sep)) throw Error('outside');
    res.setHeader('Content-Type', types[extname(p)] || 'application/octet-stream'); res.end(await readFile(p));
  } catch { res.writeHead(404).end(); }
});
await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
const scratch = process.env.LOCALAPPDATA ? join(process.env.LOCALAPPDATA, 'hermes/cache/scratch') : here;
const profile = await mkdtemp(join(scratch, 'audio-test-'));
const proc = spawn(browser, ['--headless=new', '--autoplay-policy=no-user-gesture-required', '--no-first-run', '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], { stdio: 'ignore' });
const delay = n => new Promise(r => setTimeout(r, n));
let ws;
try {
  let port;
  for (let i = 0; i < 120 && !port; i++) { try { port = (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split(/\s/)[0]; } catch { await delay(60); } }
  const target = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === 'page');
  ws = new WebSocket(target.webSocketDebuggerUrl); await new Promise(ok => (ws.onopen = ok));
  let n = 0; const pending = new Map(), errors = [];
  ws.onmessage = ({ data }) => { const m = JSON.parse(data); if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text); if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') errors.push(m.params.args.map(a => a.value).join(' ')); if (m.id) { const [a, b] = pending.get(m.id); pending.delete(m.id); m.error ? b(Error(m.error.message)) : a(m.result); } };
  const call = (method, params = {}) => new Promise((a, b) => { pending.set(++n, [a, b]); ws.send(JSON.stringify({ id: n, method, params })); });
  const ev = async e => { const r = await call('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
  await call('Runtime.enable');
  await call('Page.navigate', { url: `http://127.0.0.1:${srv.address().port}/art/spine/citadel-motion/review.html` });
  for (let i = 0; i < 150 && !(await ev('!!window.motionReady').catch(() => false)); i++) await delay(60);
  await ev('window.motionReady');
  const runs = [['reelSpin', false], ['hexbookTease', false], ['hexbookTease', true], ['hexHour', false], ['kingWin', false], ['tierUpgrade', false]];
  for (const [id, miss] of runs) {
    const before = await ev(`(async()=>{const s=document.getElementById('scene');s.value=${JSON.stringify(id)};document.getElementById('miss').checked=${miss};document.getElementById('sound').checked=true;const b={...(CroakAudio.stats)};document.getElementById('play').click();return b})()`);
    let st;
    for (let i = 0; i < 200; i++) { await delay(100); st = await ev(`({status:document.getElementById('status').textContent,state:CroakAudio.context?.state,stats:{...CroakAudio.stats}})`); if (st.status.startsWith('Finished')) break; }
    const scheduled = st.stats.scheduled - before.scheduled, dropped = st.stats.dropped - before.dropped;
    console.log(`${id}${miss ? ' (miss)' : ''}: ${st.status} · context ${st.state} · ${scheduled} cues scheduled · ${dropped} dropped`);
    assert.equal(st.state, 'running'); assert(st.status.startsWith('Finished'), st.status); assert(scheduled > 0, 'no cues scheduled'); assert.equal(dropped, 0, 'late cues dropped');
  }
  // Skip lands on a resolving sting; gate-blocked win plays only the neutral tone.
  await ev(`(()=>{document.getElementById('scene').value='tierUpgrade';document.getElementById('play').click()})()`); await delay(900);
  const sk = await ev(`(()=>{const a=CroakAudio.stats.scheduled;window.motionSkip();return {status:document.getElementById('status').textContent}})()`);
  assert.equal(sk.status, 'Skipped to final pose.');
  await delay(400);
  const gate = await ev(`(()=>{const a=CroakAudio.stats.scheduled;return new Promise(r=>{const ok=window.motionPlay('kingWin',{win:1,bet:1});setTimeout(()=>r({ok,added:CroakAudio.stats.scheduled-a,status:document.getElementById('status').textContent}),700)})})()`);
  console.log('gate blocked:', gate.status, '· sources scheduled', gate.added);
  assert.equal(gate.ok, false); assert.equal(gate.added, 1, 'a blocked celebration plays only the neutral tone');
  assert.deepEqual(errors, []);
  console.log('Audio playback passed in a real browser.');
} finally {
  ws?.close(); proc.kill(); srv.closeAllConnections?.(); srv.close(); await delay(250);
  await rm(profile, { recursive: true, force: true, maxRetries: 8, retryDelay: 150 }).catch(() => {});
}
