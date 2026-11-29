// Licence manifest (assets/manifest.yaml) reader/writer.
// Keeps the file's header comments and top-level keys; rewrites the `assets` list.
import { readFile, writeFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { join } from 'node:path';
import YAML from 'yaml';
import { sha256File } from './hash.mjs';
import { resolutionOf } from './media.mjs';

export const FIELD_ORDER = [
  'file',
  'type',
  'resolution',
  'use',
  'source',
  'generator',
  'author',
  'license',
  'commercial_use',
  'evidence',
  'optimization',
  'status',
  'title_specific',
  'sha256',
];

export const ASSET_TYPES = new Set([
  'background',
  'symbol',
  'special-symbol',
  'logo',
  'cover',
  'tile',
  'particle',
  'ui',
  'spritesheet',
  'sfx',
  'music',
  'font',
  'loading',
]);

export const SOURCES = new Set(['original-procedural', 'original-handmade', 'ai-generated', 'third-party']);

/** Parse the manifest; returns { doc, assets (plain array), eol }. */
export async function loadManifest(path) {
  const text = await readFile(path, 'utf8');
  const eol = text.includes('\r\n') ? '\r\n' : '\n';
  const doc = YAML.parseDocument(text);
  if (doc.errors.length) throw new Error(`${path}: ${doc.errors.map((e) => e.message).join('; ')}`);
  const assets = doc.toJS()?.assets ?? [];
  return { doc, assets: Array.isArray(assets) ? assets : [], eol };
}

function ordered(entry) {
  const out = {};
  for (const k of FIELD_ORDER) if (entry[k] !== undefined) out[k] = entry[k];
  for (const k of Object.keys(entry)) if (!(k in out) && entry[k] !== undefined) out[k] = entry[k];
  return out;
}

/** Write the manifest back, preserving header comments, line endings and other keys. */
export async function saveManifest(path, doc, assets, eol = '\n') {
  const sorted = [...assets].sort((a, b) => a.file.localeCompare(b.file));
  doc.set('assets', doc.createNode(sorted.map(ordered)));
  let text = doc.toString({ lineWidth: 0, indentSeq: true });
  text = text.replace(/\r?\n/g, eol);
  await writeFile(path, text, 'utf8');
}

/**
 * Fill computed fields (sha256, resolution) and merge declared metadata for every
 * managed file. `managed` is [{ file, meta }] with `file` relative to gameDir.
 * Existing manifest entries for files that are not managed are left untouched.
 * Returns { assets, missing } where missing lists managed files that do not exist.
 */
export async function syncManifest(gameDir, managed, opts = {}) {
  const manifestPath = join(gameDir, opts.manifest ?? 'assets/manifest.yaml');
  const { doc, assets, eol } = await loadManifest(manifestPath);
  const byFile = new Map(assets.map((a) => [a.file, a]));
  const missing = [];
  for (const { file, meta } of managed) {
    const abs = join(gameDir, file);
    if (!existsSync(abs)) {
      missing.push(file);
      continue;
    }
    const prev = byFile.get(file) ?? {};
    const resolution = (await resolutionOf(abs)) ?? prev.resolution ?? meta.resolution ?? 'unknown';
    byFile.set(file, { ...prev, ...meta, file, resolution, sha256: await sha256File(abs) });
  }
  if (opts.prune) {
    for (const f of [...byFile.keys()]) if (!existsSync(join(gameDir, f))) byFile.delete(f);
  }
  const out = [...byFile.values()];
  await saveManifest(manifestPath, doc, out, eol);
  return { assets: out, missing, manifestPath };
}
