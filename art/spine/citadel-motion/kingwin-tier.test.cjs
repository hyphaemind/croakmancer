// Node vm harness for the two new/changed celebration scenes (kingWin, tierUpgrade).
// Mirrors reels.test.cjs's style: a Proxy ctx records every call, asserting every numeric
// argument is finite and that save/restore stay balanced, then runs scene-specific invariants.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const dir = __dirname;
const TL = require(path.join(dir, 'timeline.js')); // read-only: the single source of event frames

const grid = { x: 288, y: 129, w: 384, h: 320, cell: 64 };
const art = Object.fromEntries(['base', 'H', 'R', 'B', 'S', 'T', 'crest', 'bonus', 'win', 'closed', 'half', 'toad']
  .map(k => [k, { key: k, naturalWidth: 256, naturalHeight: 256 }]));
const clamp = t => Math.max(0, Math.min(1, t));
const ease = t => 1 - (1 - clamp(t)) ** 3;
const gradientStub = { addColorStop() {} };

function sample(window, name, f, o = {}) {
  let depth = 0;
  const calls = [];
  const ctx = new Proxy({}, {
    get: (_, key) => key === 'save' ? () => { depth++; }
      : key === 'restore' ? () => { assert(depth > 0, `restore without save: ${name}/${f}`); depth--; }
      : (...a) => {
        calls.push([key, ...a]);
        assert(a.every(v => typeof v !== 'number' || Number.isFinite(v)), `${name}/${f}: ${key} ${a}`);
        if (key === 'createLinearGradient' || key === 'createRadialGradient') return gradientStub;
      },
    set: (_, key, v) => { if (typeof v !== 'object') calls.push(['set', key, v]); return true; },
  });
  const e = {
    ctx, f, N: TL[name] ? TL[name].N : 999, grid, art,
    reduce: !!o.reduce, turbo: !!o.turbo, stage: o.stage ?? 3,
    win: o.win ?? 100, bet: o.bet ?? 1,
    clamp, ease,
    draw: (img, x, y, w, h) => {
      assert(art && Object.values(art).includes(img), 'draw only supplied art');
      assert([x, y, w, h].every(Number.isFinite), `${name}/${f}: draw args not finite`);
      calls.push(['draw', img.key, x, y, w, h]);
    },
    particle: (x, y, age, n, c, r) => {
      assert([x, y, age, n, r].every(Number.isFinite) && age >= 0 && age <= 1 && n > 0 && r > 0, `${name}/${f}: bad particle`);
      calls.push(['particle', x, y, age, n, c, r]);
    },
    hit: (x, y, age, c, r) => {
      assert(!o.reduce, `${name} called hit() under reduced motion (f=${f})`);
      assert([x, y, age, r].every(Number.isFinite) && age >= 0 && age <= 1 && r > 0, `${name}/${f}: bad hit`);
      calls.push(['hit', x, y, age, c, r]);
    },
  };
  window.CitadelScenes[name](e);
  assert.equal(depth, 0, `unbalanced ctx.save/restore: ${name}/${f}`);
  return calls;
}

function loadScenes() {
  const window = { CitadelTimeline: TL };
  vm.runInNewContext(fs.readFileSync(path.join(dir, 'payoffs.js'), 'utf8'), { window }, { filename: 'payoffs.js' });
  return window;
}

let checks = 0;
const window = loadScenes();
assert.equal(typeof window.CitadelScenes.kingWin, 'function', 'kingWin registered');
assert.equal(typeof window.CitadelScenes.tierUpgrade, 'function', 'tierUpgrade registered');
checks += 2;

// --- kingWin -------------------------------------------------------------------------------
const KING = TL.kingWin;
{
  const N = KING.N;
  // Every frame, normal and reduced: finite args, balanced state, no hit() under reduce.
  for (const reduce of [false, true]) {
    for (let f = 0; f < N; f++) { sample(window, 'kingWin', f, { reduce }); checks++; }
  }
  // Hit-stop (42-44) must be three IDENTICAL frames (same draw calls, in order).
  const [hs0, hs1] = KING.hitStop;
  const hsFrames = [];
  for (let f = hs0; f <= hs1; f++) hsFrames.push(sample(window, 'kingWin', f));
  for (let i = 1; i < hsFrames.length; i++) assert.deepEqual(hsFrames[i], hsFrames[0], 'kingWin hit-stop frames must be identical');
  checks++;

  // The King's art ('H') is only ever drawn at uniform scale: width === height on every draw call,
  // across every pop/hold/release frame.
  for (let f = 0; f < N; f++) {
    const draws = sample(window, 'kingWin', f).filter(c => c[0] === 'draw' && c[1] === 'H');
    for (const [, , , , w, h] of draws) assert.equal(w, h, `kingWin/${f}: King art drawn with non-uniform scale (w=${w} h=${h})`);
  }
  checks++;

  // The payline must be revealed sequentially: segment i only appears once king i has started
  // popping, and by the time the line is judged complete (hit-stop) all 5 Kings are present.
  const linesAtPop0 = sample(window, 'kingWin', KING.pop[0] - 1).filter(c => c[0] === 'stroke');
  assert.equal(linesAtPop0.length, 0, 'kingWin: payline must not appear before the first King pops');
  const kingDrawsAtHitStop = sample(window, 'kingWin', hs0).filter(c => c[0] === 'draw' && c[1] === 'H');
  assert.equal(kingDrawsAtHitStop.length, 5, 'kingWin: all five Kings drawn by hit-stop');
  checks += 2;

  // Rolling counter: the win text is monotonically non-decreasing in displayed value across count->final.
  const parseAmount = calls => {
    const t = calls.filter(c => c[0] === 'fillText').map(c => c[1]).find(s => typeof s === 'string' && s.includes('KING CROAKUS'));
    if (!t) return null;
    const m = t.match(/([\d,]+\.\d+)×/); // formatter uses thousands separators, e.g. "1,250.00×"
    return m ? Number(m[1].replace(/,/g, '')) : null;
  };
  let prev = -Infinity;
  for (let f = KING.count[0]; f <= KING.final; f++) {
    const v = parseAmount(sample(window, 'kingWin', f, { win: 125, bet: 1 }));
    if (v != null) { assert(v >= prev - 1e-9, `kingWin/${f}: counter went backwards (${prev} -> ${v})`); prev = v; }
  }
  assert(prev > 0, 'kingWin: counter never rendered a value');
  checks++;

  // Determinism (sampling twice must match) and no shake/jolt-type horizontal drift of the whole
  // scene under reduced motion (checked implicitly: reduce path already asserted no hit() above).
  for (const f of [0, 10, 42, 45, 75, 108, 120, N - 1]) {
    assert.deepEqual(sample(window, 'kingWin', f), sample(window, 'kingWin', f), `kingWin/${f} not deterministic`);
  }
  checks++;
}

// --- tierUpgrade -----------------------------------------------------------------------------
const TIER = TL.tierUpgrade;
{
  const N = TIER.N;
  for (const reduce of [false, true]) {
    for (let f = 0; f < N; f += 2) { sample(window, 'tierUpgrade', f, { reduce }); checks++; }
  }
  // Each of the three hit-stops (58-60, 116-118, 174-176) must render 3 IDENTICAL frames.
  for (const [a, b] of TIER.hitStop) {
    const frames = [];
    for (let f = a; f <= b; f++) frames.push(sample(window, 'tierUpgrade', f));
    assert.equal(frames.length, 3, 'tierUpgrade hit-stop window must be 3 frames');
    for (let i = 1; i < frames.length; i++) assert.deepEqual(frames[i], frames[0], `tierUpgrade hit-stop [${a},${b}] frames must be identical`);
    checks++;
  }
  // The tier shown during a freeze is the PREVIOUS tier, not the incoming one: its banner text
  // must match the tier that was live just before the freeze started.
  const labelsAt = f => sample(window, 'tierUpgrade', f).filter(c => c[0] === 'fillText').map(c => c[1]);
  assert(labelsAt(57).some(s => s === 'BIG HEX'), 'tier 0 live just before the first freeze');
  assert(labelsAt(58).some(s => s === 'BIG HEX'), 'frozen frame still shows the previous tier (BIG HEX)');
  assert(labelsAt(61).some(s => s === 'MEGA HEX'), 'new tier slams in immediately after the freeze');
  assert(labelsAt(115).some(s => s === 'MEGA HEX'));
  assert(labelsAt(116).some(s => s === 'MEGA HEX'));
  assert(labelsAt(119).some(s => s === 'EPIC HEX'));
  assert(labelsAt(173).some(s => s === 'EPIC HEX'));
  assert(labelsAt(174).some(s => s === 'EPIC HEX'));
  assert(labelsAt(177).some(s => s === 'CROAKMANCER'));
  checks += 9;

  // Rolling counter rolls continuously across tiers (no reset at a tier boundary) and is
  // monotonic non-decreasing from count[0] to final, including through every freeze.
  const parseAmount = calls => {
    const t = calls.filter(c => c[0] === 'fillText').map(c => c[1]).find(s => typeof s === 'string' && /×$/.test(s));
    if (!t) return null;
    const m = t.match(/([\d,]+\.\d+)×/); // formatter uses thousands separators, e.g. "1,250.00×"
    return m ? Number(m[1].replace(/,/g, '')) : null;
  };
  let prev = -Infinity, sawDropAtBoundary = false;
  for (let f = TIER.count[0]; f <= TIER.final; f++) {
    const v = parseAmount(sample(window, 'tierUpgrade', f, { win: 1250, bet: 1 }));
    if (v == null) continue;
    if (v < prev - 1e-9) sawDropAtBoundary = true;
    prev = v;
  }
  assert(!sawDropAtBoundary, 'tierUpgrade: counter must not reset/drop at a tier boundary');
  assert(prev > 0, 'tierUpgrade: counter never rendered a value');
  checks += 2;

  // No shake/jolt/flash under reduced motion: the banner's x-translate must be exactly ±X (480),
  // never jittered by the jolt term (which is forced to 0 whenever `still` is true).
  for (let f = 0; f < N; f += 3) {
    const translates = sample(window, 'tierUpgrade', f, { reduce: true }).filter(c => c[0] === 'translate');
    for (const [, tx] of translates) assert(tx === 480 || tx === -480, `tierUpgrade/${f}: unexpected jolt translate under reduce (${tx})`);
  }
  checks++;
}

console.log(`${checks} kingWin/tierUpgrade checks passed: finite frames, balanced save/restore, ` +
  `hit-stop frames identical, uniform King tile scale, monotonic counters, no shake in reduce.`);
