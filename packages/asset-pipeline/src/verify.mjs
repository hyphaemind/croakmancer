// `studio-assets verify`: every shipped file must be in the manifest with matching
// sha256 and complete licence data.
import { readdir, stat } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { join, relative, resolve, sep } from 'node:path';
import { loadManifest, ASSET_TYPES, SOURCES } from './manifest.mjs';
import { sha256File } from './hash.mjs';

export const SHIPPED_DIRS = ['frontend/static/assets', 'assets/submission'];
const posix = (p) => p.split(sep).join('/');

async function walk(dir) {
  const out = [];
  if (!existsSync(dir)) return out;
  for (const e of await readdir(dir, { withFileTypes: true })) {
    const p = join(dir, e.name);
    if (e.isDirectory()) out.push(...(await walk(p)));
    else if (e.isFile()) out.push(p);
  }
  return out;
}

const REQUIRED = ['type', 'resolution', 'use', 'source', 'generator', 'author', 'license', 'optimization', 'status', 'sha256'];

// Empty VCS directory markers carry no content and need no licence entry.
const IGNORED_MARKERS = new Set(['.gitkeep', '.keep']);

/**
 * Verify a game folder. opts.release: also reject status 'placeholder'.
 * Returns { errors, warnings, files, sizes: { [dir]: bytes }, counts }.
 */
export async function verifyGame(gameDir, opts = {}) {
  gameDir = resolve(gameDir);
  const { doc, assets } = await loadManifest(join(gameDir, 'assets/manifest.yaml'));
  const declared = doc.toJS()?.shipped_dirs;
  const dirs = opts.dirs ?? declared ?? SHIPPED_DIRS;
  if (!Array.isArray(dirs) || !dirs.length || dirs.some((dir) =>
    typeof dir !== 'string' || !dir.split('/').every((part) => /^[\w.-]+$/.test(part) && part !== '.' && part !== '..'))) {
    throw new Error('shipped_dirs requires at least one game-relative directory');
  }
  const byFile = new Map();
  const errors = [];
  const warnings = [];
  for (const a of assets) {
    if (!a || typeof a.file !== 'string') {
      errors.push(`manifest entry without 'file': ${JSON.stringify(a)}`);
      continue;
    }
    if (byFile.has(a.file)) errors.push(`${a.file}: listed more than once`);
    byFile.set(a.file, a);
  }
  const sizes = {};
  const files = [];
  const shipped = new Set();
  for (const d of dirs) {
    sizes[d] = 0;
    if (declared !== undefined && !existsSync(join(gameDir, d))) {
      errors.push(`${d}: declared shipped directory is missing`);
    }
    for (const abs of await walk(join(gameDir, d))) {
      const rel = posix(relative(gameDir, abs));
      const size = (await stat(abs)).size;
      if (IGNORED_MARKERS.has(rel.split('/').pop()) && size === 0) {
        warnings.push(`${rel}: empty directory marker ignored`);
        continue;
      }
      files.push(rel);
      shipped.add(rel);
      sizes[d] += size;
      const a = byFile.get(rel);
      if (!a) {
        errors.push(`${rel}: not listed in assets/manifest.yaml`);
        continue;
      }
      for (const k of REQUIRED) if (a[k] === undefined || a[k] === null || a[k] === '') errors.push(`${rel}: missing '${k}'`);
      if (a.commercial_use !== true) errors.push(`${rel}: commercial_use must be true`);
      if (a.type && !ASSET_TYPES.has(a.type)) errors.push(`${rel}: unknown type '${a.type}'`);
      if (a.source && !SOURCES.has(a.source)) errors.push(`${rel}: unknown source '${a.source}'`);
      if ((a.source === 'third-party' || a.source === 'ai-generated') && !a.evidence) errors.push(`${rel}: ${a.source} asset needs 'evidence'`);
      if (a.status && !['placeholder', 'final'].includes(a.status)) errors.push(`${rel}: status must be placeholder|final`);
      if (typeof a.title_specific !== 'boolean') errors.push(`${rel}: title_specific must be a boolean`);
      if (opts.release && a.status === 'placeholder') errors.push(`${rel}: status placeholder is not allowed in a release`);
      if (a.status === 'placeholder') warnings.push(`${rel}: status placeholder`);
      if (a.sha256) {
        const h = await sha256File(abs);
        if (h !== a.sha256) errors.push(`${rel}: sha256 mismatch (manifest ${String(a.sha256).slice(0, 12)}..., file ${h.slice(0, 12)}...)`);
      }
    }
  }
  for (const f of byFile.keys()) {
    if (!existsSync(join(gameDir, f))) errors.push(`${f}: listed in manifest but missing on disk`);
    else if (declared !== undefined && !shipped.has(f)) errors.push(`${f}: outside the declared shipped inventory`);
  }
  const counts = { manifest: byFile.size, shipped: files.length };
  return { errors, warnings, files, sizes, counts };
}
