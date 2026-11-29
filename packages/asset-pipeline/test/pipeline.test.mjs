// node --test: build a throwaway game folder, verify it, then tamper with it.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, mkdir, writeFile, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { buildGame, verifyGame, rasterize, loadManifest } from '../src/index.mjs';

const HEADER = '# test manifest\n# keep this comment\nschema_version: 1\ngame: t\nassets: []\n';

async function makeGame() {
  const dir = await mkdtemp(join(tmpdir(), 'asset-pipeline-'));
  await mkdir(join(dir, 'assets/src'), { recursive: true });
  await writeFile(join(dir, 'assets/manifest.yaml'), HEADER);
  await writeFile(
    join(dir, 'assets/src/art.config.mjs'),
    `export default () => ({
      images: [{ out: 'frontend/static/assets/a.webp', width: 64, height: 32,
        svg: () => '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="32" viewBox="0 0 64 32"><circle cx="16" cy="16" r="12" fill="#f80"/></svg>',
        manifest: { type: 'ui', use: 'test', source: 'original-procedural', author: 'me', license: 'studio-proprietary', commercial_use: true, status: 'final', title_specific: true } }],
      data: [{ out: 'frontend/static/assets/a.json', json: { ok: true },
        manifest: { type: 'ui', use: 'test', source: 'original-procedural', author: 'me', license: 'studio-proprietary', commercial_use: true, status: 'placeholder', title_specific: true, optimization: 'raw' } }],
    });\n`,
  );
  return dir;
}

test('rasterize returns a PNG of the requested size', () => {
  const png = rasterize('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="5" viewBox="0 0 10 5"/>', 10, 5);
  assert.equal(png.subarray(1, 4).toString(), 'PNG');
  assert.equal(png.readUInt32BE(16), 10);
  assert.equal(png.readUInt32BE(20), 5);
});

test('declared shipped root checks files used by an alternate static adapter', async () => {
  const dir = await makeGame();
  try {
    const manifest = join(dir, 'assets/manifest.yaml');
    await writeFile(manifest, HEADER.replace('assets: []', 'shipped_dirs: [assets/runtime]\nassets: []'));
    const config = join(dir, 'assets/src/art.config.mjs');
    await writeFile(config, (await readFile(config, 'utf8')).replaceAll('frontend/static/assets', 'assets/runtime'));
    await buildGame(dir, {}, () => {});
    const runtime = join(dir, 'assets/runtime');
    assert.equal((await verifyGame(dir)).counts.shipped, 2);
    assert.deepEqual((await verifyGame(dir)).errors, []);
    assert.match((await verifyGame(dir, { release: true })).errors.join('\n'), /a.json: status placeholder/);

    await rm(join(runtime, 'a.webp'));
    await writeFile(join(runtime, 'extra.txt'), 'not in the manifest');
    await writeFile(join(runtime, 'a.json'), '{"ok":false}');
    const { errors } = await verifyGame(dir);
    assert.ok(errors.some((e) => e.includes('a.webp: listed in manifest but missing')));
    assert.ok(errors.some((e) => e.includes('extra.txt: not listed')));
    assert.ok(errors.some((e) => e.includes('a.json: sha256 mismatch')));
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});

test('build registers files, verify passes, tampering fails', async () => {
  const dir = await makeGame();
  try {
    await buildGame(dir, {}, () => {});
    const text = await readFile(join(dir, 'assets/manifest.yaml'), 'utf8');
    assert.match(text, /# keep this comment/);
    const { assets } = await loadManifest(join(dir, 'assets/manifest.yaml'));
    assert.equal(assets.length, 2);
    const img = assets.find((a) => a.file.endsWith('a.webp'));
    assert.equal(img.resolution, '64x32');
    assert.match(img.sha256, /^[0-9a-f]{64}$/);
    let r = await verifyGame(dir);
    assert.deepEqual(r.errors, []);
    assert.equal((await verifyGame(dir, { release: true })).errors.length, 1); // placeholder

    await writeFile(join(dir, 'frontend/static/assets/a.json'), '{"ok":false}\n');
    await writeFile(join(dir, 'assets/submission.txt'), 'x');
    await mkdir(join(dir, 'assets/submission'), { recursive: true });
    await writeFile(join(dir, 'assets/submission/extra.png'), 'x');
    r = await verifyGame(dir);
    assert.ok(r.errors.some((e) => e.includes('a.json: sha256 mismatch')));
    assert.ok(r.errors.some((e) => e.includes('extra.png: not listed')));
  } finally {
    await rm(dir, { recursive: true, force: true });
  }
});
