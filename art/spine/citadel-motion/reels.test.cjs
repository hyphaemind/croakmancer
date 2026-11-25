const assert = require('node:assert/strict');
const {existsSync, readFileSync} = require('node:fs');
const {join} = require('node:path');
const vm = require('node:vm');

const script = join(__dirname, 'reels.js');
assert(existsSync(script), 'The browser scene module is not implemented yet');
const timeline = require('./timeline.js');
const window = {CitadelScenes: {existing: true}, CitadelTimeline: timeline};
vm.runInNewContext(readFileSync(script, 'utf8'), {window}, {filename: script});
const durations = {reelSpin:138, hexbookTease:222, symbolLand:15, scatter:138, hexbookLand:42, hexWheel:144,
  fireball:78, toadStorm:96, transmute:84, dud:96};
assert.deepEqual(Object.keys(window.CitadelScenes), ['existing', ...Object.keys(durations)]);
const art = Object.fromEntries(Object.entries({base:[1920,1080], H:[1024,1024], R:[258,320],
  B:[149,320], S:[272,320], T:[128,128], crest:[101,114]}).map(([key,[naturalWidth,naturalHeight]]) =>
  [key,{key,naturalWidth,naturalHeight}]));
const grid = {x:288,y:129,w:384,h:320,cell:64};
const clamp = t => Math.max(0, Math.min(1,t));
const gradientStub = {addColorStop(){}};
function sample(name, f, reduce = false, N = durations[name], extra = {}) {
  let depth = 0;
  const calls = [];
  const ctx = new Proxy({}, {
    get: (_, key) => key === 'save' ? () => {depth++;} : key === 'restore' ? () => {
      assert(depth > 0, `restore without save: ${name}/${f}`); depth--;
    } : (...args) => {
      calls.push([key, ...args]);
      assert(args.every(a => typeof a !== 'number' || Number.isFinite(a)), `${name}/${f}: ${key}`);
      if (key === 'createLinearGradient' || key === 'createRadialGradient') return gradientStub;
    },
    set: (_, key, value) => {calls.push([key,value]); return true;}
  });
  window.CitadelScenes[name]({ctx, f, N, reduce, art, grid, clamp, ease:t => 1-(1-t)**3,
    draw:(img,...args) => {
      assert(img && Object.values(art).includes(img), 'Draw only supplied art');
      assert(args.every(Number.isFinite));
      calls.push(['draw',img,...args]);
    }, particle:(x,y,age,n,c,r) => {
      assert([x,y,age,n,r].every(Number.isFinite) && age >= 0 && age <= 1 && n > 0 && r > 0);
      calls.push(['particle',x,y,age,n,c,r]);
    }, hit:(x,y,age,c,r) => {
      assert(!reduce, `${name} used impact lighting in reduced-motion mode`);
      assert([x,y,age,r].every(Number.isFinite) && age >= 0 && age <= 1 && r > 0 && r <= 78);
      calls.push(['hit',x,y,age,c,r]);
    }, ...extra});
  assert.equal(depth, 0, `unbalanced canvas state: ${name}/${f}`);
  return calls;
}
for (const [name, N] of Object.entries(durations)) {
  const frames = Array.from({length:N}, (_, f) => sample(name,f));
  assert(new Set(frames.map(JSON.stringify)).size > 3, `${name} has no meaningful motion`);
  for (let f = N-1; f >= 0; f--) assert.deepEqual(sample(name,f), frames[f]);
  for (let f = 0; f < N; f++) sample(name,f,true);
  sample(name,0,false,1);
}
const reel = sample('reelSpin',32);
assert(reel.some(([op]) => op === 'clip'));
assert(reel.filter(([op]) => op === 'draw').length >= 30, 'Render live reel symbols inside the grid');
const wheel = sample('hexWheel',48);
assert(wheel.some(([op,img,...coords]) => op === 'drawImage' && img === art.base &&
  coords.length === 8 && coords[0] < 300 && coords[1] > 400 && coords[2] < 260), 'Use the photographed base dial');
const books = sample('scatter',70).filter(([op,img]) => op === 'draw' && img === art.S);
assert(books.length >= 2, 'Show two books at the trigger');

// ---- New timing-law checks (reelSpin + hexbookTease rewrite) --------------

// Pure helpers, loaded through a normal require() (not vm) so module.exports fires.
const priorWindow = global.window;
global.window = {CitadelTimeline: timeline};
delete require.cache[require.resolve('./reels.js')];
const pure = require('./reels.js');
global.window = priorWindow;
const stub = {reduce:false, ease:t => 1-(1-Math.max(0,Math.min(1,t)))**3, clamp:t => Math.max(0,Math.min(1,t))};
const RS = pure.TIMELINE.reelSpin, HT = pure.TIMELINE.hexbookTease;

// Reel starts staggered by 3 frames (50ms), stops by 12 frames (200ms), in reelSpin.
for (let c = 1; c < 6; c++) {
  assert.equal(RS.reelStart[c] - RS.reelStart[c-1], 3, 'reel starts staggered by 3 frames');
  assert.equal(RS.reelStop[c] - RS.reelStop[c-1], 12, 'reel stops staggered by 12 frames');
}
assert.equal(HT.reelStart[1] - HT.reelStart[0], 3, 'hexbookTease reel 0/1 also staggered by 3 frames');

// Overshoot present at stop+2..3, settled back out by stop+springFrames, in both scenes.
for (const TL of [RS, HT]) {
  const o2 = pure.springPx(stub, 2, TL.overshootPx, TL.springFrames);
  const o3 = pure.springPx(stub, 3, TL.overshootPx, TL.springFrames);
  const settled = pure.springPx(stub, TL.springFrames, TL.overshootPx, TL.springFrames);
  assert(Math.abs(o2) > 0.3, 'overshoot present at stop+2');
  assert(Math.abs(o3) > 0.3, 'overshoot present at stop+3');
  assert.equal(settled, 0, 'spring fully settled by stop+springFrames');
  assert(TL.springFrames / 60 * 1000 >= 180 && TL.springFrames / 60 * 1000 <= 250, 'springFrames inside 180-250ms');
}

// Stretch never exceeds 1.15/0.9 (peak, inclusive) across every column and frame of the spin.
for (const TL of [RS, HT]) {
  for (let col = 0; col < 6; col++) {
    const prof = pure.reelProfile(stub, TL, col);
    for (let t = 0; t <= TL.reelStop[col]; t++) {
      const st = pure.columnState(stub, prof, t);
      const {sy, sx} = pure.stretchFor(stub, TL, prof.V, st.speed);
      assert(sy <= 1.15 + 1e-9, 'stretchY never exceeds 1.15');
      assert(sx >= 0.9 - 1e-9, 'stretchX never goes below 0.9');
    }
  }
}

// Hit-stop: frames 171, 172, 173 render byte-for-byte identical (50ms freeze).
const hs0 = sample('hexbookTease', HT.hitStop[0]);
const hs1 = sample('hexbookTease', HT.hitStop[0] + 1);
const hs2 = sample('hexbookTease', HT.hitStop[1]);
assert.deepEqual(hs0, hs1, 'hit-stop frames must be identical');
assert.deepEqual(hs0, hs2, 'hit-stop frames must be identical');
assert.equal((HT.hitStop[1] - HT.hitStop[0] + 1) / 60 * 1000, 50, 'hit-stop is exactly 3 frames (50ms)');
// A miss never freezes (no trigger contact), so that same frame differs once miss changes outcome.
const missFrame = sample('hexbookTease', HT.hitStop[0] + 1, false, undefined, {miss: true});
assert.notDeepEqual(hs1, missFrame, 'miss path must not hit-stop');

// Reduced motion: camera zoom (the unique 1.03 scale) never appears; it does appear mid-tease in normal mode.
for (const f of [60, 80, 100, 130, 160, 175, 195, 215]) {
  const calls = sample('hexbookTease', f, true);
  assert(!calls.some(([op,a,b]) => op === 'scale' && Math.abs(a - HT.zoom) < 1e-6 && Math.abs(b - HT.zoom) < 1e-6),
    `zoom must stay exactly 1 in reduced motion (frame ${f})`);
}
const zoomed = sample('hexbookTease', 120);
assert(zoomed.some(([op,a,b]) => op === 'scale' && Math.abs(a - HT.zoom) < 1e-6 && Math.abs(b - HT.zoom) < 1e-6),
  'camera zoom should reach 1.03 during the tease hold in normal motion');

console.log('All ten scenes: full frame ranges in normal and reduced modes, deterministic reverse sampling,',
  'balanced canvas state, live reel/board crop, two-book trigger, staggered starts/stops, overshoot/spring,',
  'peak stretch bounds, hit-stop freeze, and reduced-motion zoom lock all verified.');
