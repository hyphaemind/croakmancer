import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { join, resolve, extname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { setTimeout as wait } from 'node:timers/promises';

const dir = fileURLToPath(new URL('.', import.meta.url));
const browserExe = process.env.CITADEL_BROWSER || [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  '/usr/bin/chromium', '/usr/bin/google-chrome',
].find(existsSync);
assert(browserExe, 'Set CITADEL_BROWSER to your Edge or Chromium executable.');
const scratch = process.env.BH_AGENT_WORKSPACE || (process.env.LOCALAPPDATA ? join(process.env.LOCALAPPDATA, 'hermes', 'cache', 'scratch') : process.env.TMPDIR) || dir;
const profile = await mkdtemp(join(scratch, 'citadel-menu-render-'));
const allowed = new Set(['menus.html', 'menus.css', 'menus.js', 'menus-illumination.svg', 'base_A.png', 'crest.png']);
const types = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.png': 'image/png' };
const server = createServer(async (req, res) => {
  const file = new URL(req.url, 'http://localhost').pathname.slice(1);
  if (file === 'favicon.ico') return res.writeHead(204).end();
  if (!allowed.has(file)) return res.writeHead(404).end();
  try {
    const data = await readFile(join(dir, file));
    res.writeHead(200, { 'Content-Type': types[extname(file)], 'Cache-Control':'no-store' }).end(data);
  } catch { res.writeHead(404).end(); }
});
await new Promise((done) => server.listen(0, '127.0.0.1', done));
const origin = `http://127.0.0.1:${server.address().port}`;
let browser, socket;
try {
  browser = spawn(browserExe, ['--headless=new', '--disable-gpu', '--disable-extensions', '--no-first-run', '--no-default-browser-check', '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], { stdio:'ignore' });
  let port;
  for (let n = 0; n < 120 && !port; n++) {
    try { port = (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split(/\s+/)[0]; }
    catch { await wait(100); }
  }
  assert(port, 'Browser DevTools did not start.');
  const [tab] = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).filter((entry) => entry.type === 'page');
  socket = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise((ok, fail) => { socket.addEventListener('open', ok, { once: true }); socket.addEventListener('error', fail, { once: true }); });
  let seq = 0;
  const pending = new Map();
  const exceptions = [];
  socket.addEventListener('message', ({ data }) => {
    const message = JSON.parse(data);
    if (message.method === 'Runtime.exceptionThrown') exceptions.push(message.params.exceptionDetails.text);
    if (!message.id) return;
    const { ok, fail } = pending.get(message.id);
    pending.delete(message.id);
    if (message.error) fail(Error(JSON.stringify(message.error))); else ok(message.result);
  });
  function cdp(method, params = {}) {
    return new Promise((ok, fail) => {
      const id = ++seq;
      pending.set(id, { ok, fail });
      socket.send(JSON.stringify({ id, method, params }));
    });
  }
  const ev = async (expression) => {
    const r = await cdp('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
    return r.result.value;
  };
  await cdp('Page.enable'); await cdp('Runtime.enable');
  const size = (width, height) => cdp('Emulation.setDeviceMetricsOverride', { width, height, mobile: false, deviceScaleFactor: 1 });
  const navigate = async (menu) => {
    await cdp('Page.navigate', { url: `${origin}/menus.html?menu=${menu}` });
    for (let n = 0; n < 100; n++) {
      try {
        if (await ev(`location.search === '?menu=${menu}' && document.readyState === 'complete' && Boolean(document.querySelector('#${menu}-tab[aria-current=page]'))`)) return;
      } catch { /* the prior document may have just unloaded */ }
      await wait(50);
    }
    throw Error(`Menu did not load: ${menu}`);
  };
  const ax = async () => (await cdp('Accessibility.getFullAXTree')).nodes.filter((n) => !n.ignored).map((n) => [n.role.value, n.name?.value]);
  const checkAx = async (pairs) => {
    const all = await ax();
    for (const [role, name] of pairs) assert(all.some(([r, v]) => r === role && v?.toLowerCase() === name.toLowerCase()), `${role}: ${name} not exposed; got ${JSON.stringify(all.map(([r, v]) => r === role ? v : null).filter(Boolean))}`);
  };
  const assetState = async () => {
    const a = await ev(`(async () => {
      await document.fonts.ready;
      const bounds = [...document.querySelectorAll('section:not([hidden]) svg > use')].map(el => el.getBBox().width);
      return { bounds, base: !document.querySelector('.backdrop').hidden, crest: [...document.querySelectorAll('.seal img')].every(el => el.complete && el.naturalWidth > 0) && Boolean(document.querySelector('.seal img')) };
    })()`);
    assert(a.bounds.length && a.bounds.every((w) => w > 0), 'Illumination missing');
    for (const [flag, file] of [['base','base_A.png'], ['crest','crest.png']]) {
      if (existsSync(join(dir,file))) assert(a[flag], `${file} exists but did not decode`);
    }
    return a;
  };
  const render = async (menu) => {
    const a = await assetState();
    assert.deepEqual(await ev('[innerWidth, innerHeight]'), [1920, 1080]);
    const shot = await cdp('Page.captureScreenshot', { format: 'png', fromSurface: true, captureBeyondViewport: false });
    const bytes = Buffer.from(shot.data, 'base64');
    assert.deepEqual([bytes.readUInt32BE(16), bytes.readUInt32BE(20)], [1920, 1080]);
    await writeFile(join(dir, `${menu}.png`), bytes);
    console.log(`${menu}.png: 1920x1080, ${bytes.length} bytes, base_A=${a.base}, crest=${a.crest}, illustration=${a.bounds.join('/')}`);
  };
  const key = async (key, code, windowsVirtualKeyCode) => {
    const text = ({ Enter: '\r', Space: ' ' })[code];
    await cdp('Input.dispatchKeyEvent', { key, code, type: text ? 'keyDown' : 'rawKeyDown', windowsVirtualKeyCode, ...(text ? { text, unmodifiedText: text } : {}) });
    await cdp('Input.dispatchKeyEvent', { key, code, type: 'keyUp', windowsVirtualKeyCode });
  };
  await size(1920, 1080);
  await navigate('buy');
  await checkAx([['heading','Buy Bonus'],['heading','Bribe the King'],['heading','Royal Backfire'],['button','Preview Bribe the King, 100x bet'],['button','Preview Royal Backfire, 300x bet']]);
  assert.equal(await ev(`document.querySelector('.bribe .terms').innerText.replace(/\\s+/g,' ')`), 'HEX HOUR SPINS 10 START STAGE 0');
  assert.equal(await ev(`document.querySelector('.super .terms').innerText.replace(/\\s+/g,' ')`), 'HEX HOUR SPINS 10 START STAGE 1 ROYAL HOARD 5x');
  await render('buy');
  for (const [offer, title, terms] of [['bribe','Bribe the King','100x bet. 10 Hex Hour spins starting at stage 0.'],['super','Royal Backfire','300x bet. 10 Hex Hour spins starting at stage 1 with the Royal Hoard at 5x.']]) {
    await ev(`document.querySelector('[data-offer=${offer}]').focus()`);
    await key('Enter', 'Enter', 13);
    assert.deepEqual(await ev(`[document.querySelector('dialog').open, document.querySelector('#preview-title').textContent, document.querySelector('#preview-details').textContent]`), [true, title, terms]);
    await checkAx([['dialog',title], ['button','Close preview']]);
    await key('Escape', 'Escape', 27);
    assert.deepEqual(await ev(`[document.querySelector('dialog').open, document.activeElement.dataset.offer]`), [false, offer]);
  }
  await navigate('settings');
  await checkAx([['heading','Settings'],['slider','Music volume'],['slider','Effects volume'],['switch','Reduced motion'],['switch','High contrast'],['button','Restore defaults']]);
  await render('settings');
  await ev("document.querySelector('#music').focus()"); await key('ArrowLeft', 'ArrowLeft', 37);
  assert.equal(await ev("document.querySelector('#music-value').value"), '65%');
  await ev("document.querySelector('#effects').focus()"); await key('ArrowRight', 'ArrowRight', 39);
  assert.equal(await ev("document.querySelector('#effects-value').value"), '85%');
  for (const id of ['motion','contrast']) {
    await ev(`document.querySelector('#${id}').focus()`);
    await key(' ', 'Space', 32);
  }
  assert.deepEqual(await ev('[document.documentElement.dataset.motion,document.documentElement.dataset.contrast]'), ['reduce','high']);
  await navigate('buy'); await navigate('settings');
  const prefs = () => ev("['music','effects','motion','contrast'].map(id=>{const field=document.getElementById(id);return field.type==='checkbox'?field.checked:field.value})");
  assert.deepEqual(await prefs(), ['65','85',true,true]);
  await ev("document.querySelector('#reset').focus()"); await key('Enter','Enter',13);
  assert.deepEqual(await prefs(), ['70','80',false,false]);
  await cdp('Emulation.setEmulatedMedia', {features:[{name:'prefers-reduced-motion',value:'reduce'},{name:'prefers-contrast',value:'more'}]});
  for (let i = 0; i < 10 && (await prefs())[2] === false; i++) await wait(25);
  assert.deepEqual(await prefs(), ['70','80',true,true]);
  await size(390, 844);
  for (const menu of ['buy', 'settings']) {
    await navigate(menu);
    const [contentWidth, availableWidth] = await ev('[document.documentElement.scrollWidth, document.documentElement.clientWidth]');
    assert(contentWidth <= availableWidth, `Mobile ${menu} overflows horizontally: ${contentWidth} > ${availableWidth}`);
    assert(await ev(`[...document.querySelectorAll('section:not([hidden]) button,section:not([hidden]) input')].every(el=>el.getBoundingClientRect().height>=44)`), `Mobile ${menu} target shorter than 44px`);
  }
  assert.deepEqual(exceptions, []);
  console.log('Verified accessible names, offer terms, keyboard previews/Escape/focus return, ranges, accessibility modes and OS defaults, reload persistence, reset, mobile fit/targets, and no uncaught JS errors.');
} finally {
  socket?.close();
  browser?.kill();
  server.closeAllConnections();
  server.close();
  for (let i = 0; i < 12; i++) {
    try { await rm(resolve(profile), { recursive: true, force: true }); break; }
    catch { await wait(150); }
  }
}
