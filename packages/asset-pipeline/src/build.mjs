// `studio-assets build`: renders a game's art.config.mjs and syncs the manifest.
import { mkdir, readFile, writeFile, stat } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { dirname, join, relative, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { performance } from 'node:perf_hooks';
import wawoff2 from 'wawoff2';
import { rasterizeAsync, encode } from './raster.mjs';
import { syncManifest } from './manifest.mjs';
import { buildContactSheet } from './contact-sheet.mjs';
import { PIPELINE_VERSION } from './version.mjs';

const posix = (p) => p.split('\\').join('/');

async function pool(items, limit, fn) {
  const results = new Array(items.length);
  let next = 0;
  const workers = Array.from({ length: Math.min(limit, items.length) }, async () => {
    while (next < items.length) {
      const i = next++;
      results[i] = await fn(items[i], i);
    }
  });
  await Promise.all(workers);
  return results;
}

/** Import <gameDir>/assets/src/art.config.mjs; the default export may be an object or (async) function. */
export async function loadArtConfig(gameDir, configRel = 'assets/src/art.config.mjs') {
  const configPath = join(gameDir, configRel);
  if (!existsSync(configPath)) throw new Error(`art config not found: ${configPath}`);
  const mod = await import(pathToFileURL(configPath).href + `?t=${Date.now()}`);
  let cfg = mod.default;
  if (typeof cfg === 'function') cfg = await cfg({ pipelineVersion: PIPELINE_VERSION, gameDir });
  const configDir = dirname(configPath);
  return {
    cfg,
    configPath,
    configRel: posix(configRel),
    fontFiles: (cfg.fonts ?? []).map((f) => resolve(configDir, f)),
  };
}

/** Collect every file the config declares, with merged manifest metadata. */
export function managedEntries(cfg, configRel) {
  const generator = `${configRel} via asset-pipeline@${PIPELINE_VERSION}`;
  const defaults = { generator, optimization: 'optimized', ...(cfg.defaults ?? {}) };
  const list = [];
  for (const img of cfg.images ?? []) list.push({ file: img.out, meta: { ...defaults, ...(img.manifest ?? {}) } });
  for (const d of cfg.data ?? []) list.push({ file: d.out, meta: { ...defaults, ...(d.manifest ?? {}) } });
  for (const f of cfg.woff2 ?? []) list.push({ file: f.out, meta: { ...(f.manifest ?? {}) } });
  for (const e of cfg.external ?? []) list.push({ file: e.out, meta: { ...(e.manifest ?? {}) } });
  return list;
}

export async function syncGameManifest(gameDir, log = console.log) {
  gameDir = resolve(gameDir);
  const { cfg, configRel } = await loadArtConfig(gameDir);
  const { assets, missing, manifestPath } = await syncManifest(gameDir, managedEntries(cfg, configRel));
  for (const m of missing) log(`  warning: declared but not on disk (not registered): ${m}`);
  log(`manifest: ${assets.length} entries -> ${posix(relative(process.cwd(), manifestPath))}`);
  return { assets, missing };
}

/**
 * Build all assets of a game.
 * opts.only: substring filter on output paths (manifest sync still covers every file).
 * opts.contactSheet: false to skip the contact sheet.
 */
export async function buildGame(gameDir, opts = {}, log = console.log) {
  gameDir = resolve(gameDir);
  const { cfg, configRel, fontFiles } = await loadArtConfig(gameDir);
  for (const f of fontFiles) if (!existsSync(f)) throw new Error(`font file missing: ${f}`);
  const match = (out) => !opts.only || opts.only.some((s) => out.includes(s));
  const images = (cfg.images ?? []).filter((i) => match(i.out));
  const t0 = performance.now();

  await pool(images, opts.concurrency ?? 4, async (img) => {
    const t = performance.now();
    const svg = await img.svg();
    const png = await rasterizeAsync(svg, img.width, img.height, {
      fontFiles,
      defaultFontFamily: cfg.defaultFontFamily,
      supersample: img.supersample ?? 1,
    });
    const fmt = img.format ?? (img.out.endsWith('.png') ? 'png' : 'webp');
    const buf = await encode(png, fmt, { quality: img.quality ?? 90, lossless: img.lossless ?? false });
    const abs = join(gameDir, img.out);
    await mkdir(dirname(abs), { recursive: true });
    await writeFile(abs, buf);
    log(`  ${img.out}  ${img.width}x${img.height}  ${(buf.length / 1024).toFixed(1)} KiB  ${((performance.now() - t) / 1000).toFixed(1)}s`);
  });

  for (const d of (cfg.data ?? []).filter((x) => match(x.out))) {
    const abs = join(gameDir, d.out);
    await mkdir(dirname(abs), { recursive: true });
    await writeFile(abs, JSON.stringify(d.json, null, 2) + '\n', 'utf8');
    log(`  ${d.out}  (json)`);
  }

  for (const f of (cfg.woff2 ?? []).filter((x) => match(x.out))) {
    const src = resolve(dirname(join(gameDir, configRel)), f.src);
    const out = join(gameDir, f.out);
    const woff = await wawoff2.compress(await readFile(src));
    await mkdir(dirname(out), { recursive: true });
    await writeFile(out, woff);
    log(`  ${f.out}  (woff2 from ${posix(relative(gameDir, src))}, ${(woff.length / 1024).toFixed(1)} KiB)`);
  }

  await syncGameManifest(gameDir, log);

  if (cfg.contactSheet && opts.contactSheet !== false) {
    const cs = cfg.contactSheet;
    const sections = cs.sections.map((s) => ({
      ...s,
      items: s.items.filter((it) => existsSync(join(gameDir, it.path))).map((it) => ({ ...it, path: join(gameDir, it.path) })),
    }));
    const buf = await buildContactSheet({ ...cs, sections, fontFiles: [...fontFiles, ...(cs.fontFiles ?? [])] });
    const abs = join(gameDir, cs.out);
    await mkdir(dirname(abs), { recursive: true });
    await writeFile(abs, buf);
    const s = await stat(abs);
    log(`contact sheet: ${posix(relative(process.cwd(), abs))} (${(s.size / 1024).toFixed(0)} KiB)`);
  }
  log(`build finished in ${((performance.now() - t0) / 1000).toFixed(1)}s`);
}
