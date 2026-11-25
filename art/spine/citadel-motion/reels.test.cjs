const assert = require('node:assert/strict');
const {existsSync, readFileSync} = require('node:fs');
const {join} = require('node:path');
const vm = require('node:vm');

const script = join(__dirname, 'reels.js');
assert(existsSync(script), 'The browser scene module is not implemented yet');
const window = {CitadelScenes: {existing: true}};
vm.runInNewContext(readFileSync(script, 'utf8'), {window}, {filename: script});
const durations = {reelSpin:96, symbolLand:15, scatter:138, hexbookLand:42, hexWheel:144,
  fireball:78, toadStorm:96, transmute:84, dud:96};
assert.deepEqual(Object.keys(window.CitadelScenes), ['existing', ...Object.keys(durations)]);
const art = Object.fromEntries(Object.entries({base:[1920,1080], H:[1024,1024], R:[258,320],
  B:[149,320], S:[272,320], T:[128,128], crest:[101,114]}).map(([key,[naturalWidth,naturalHeight]]) =>
  [key,{key,naturalWidth,naturalHeight}]));
const grid = {x:288,y:129,w:384,h:320,cell:64};
const clamp = t => Math.max(0, Math.min(1,t));
const gradientStub = {addColorStop(){}};
function sample(name, f, reduce = false, N = durations[name]) {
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
    }});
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
console.log('All nine scenes: full frame ranges in normal and reduced modes, deterministic reverse sampling, balanced canvas state, live reel/board crop, and two-book trigger verified.');
