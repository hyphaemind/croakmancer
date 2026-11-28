#!/usr/bin/env node
// studio-assets: generic asset pipeline CLI.
//   studio-assets build <gameDir> [--only <substr>[,<substr>...]] [--no-contact-sheet]
//   studio-assets manifest <gameDir>      re-hash and register every declared file
//   studio-assets verify <gameDir> [--release]
//   studio-assets woff2 <in.ttf> <out.woff2>
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import wawoff2 from 'wawoff2';
import { buildGame, syncGameManifest } from '../src/build.mjs';
import { verifyGame } from '../src/verify.mjs';
import { PIPELINE_VERSION } from '../src/version.mjs';

// Paths are resolved against the current working directory. Note that
// `pnpm --filter asset-pipeline exec ...` runs with cwd = packages/asset-pipeline.
const baseDir = process.cwd();
const usage = `studio-assets ${PIPELINE_VERSION}
usage:
  studio-assets build <gameDir> [--only a,b] [--no-contact-sheet]
  studio-assets manifest <gameDir>
  studio-assets verify <gameDir> [--release]
  studio-assets woff2 <in.ttf> <out.woff2>`;

function flag(args, name) {
  const i = args.indexOf(name);
  if (i < 0) return undefined;
  const v = args[i + 1];
  args.splice(i, 2);
  return v;
}

async function main(argv) {
  const args = [...argv];
  const cmd = args.shift();
  if (!cmd || cmd === '-h' || cmd === '--help') {
    console.log(usage);
    return 0;
  }
  if (cmd === 'build') {
    const only = flag(args, '--only');
    const noSheet = args.includes('--no-contact-sheet');
    const gameDir = args.find((a) => !a.startsWith('--'));
    if (!gameDir) throw new Error('build: missing <gameDir>');
    await buildGame(resolve(baseDir, gameDir), { only: only ? only.split(',') : undefined, contactSheet: !noSheet });
    return 0;
  }
  if (cmd === 'manifest') {
    const gameDir = args.find((a) => !a.startsWith('--'));
    if (!gameDir) throw new Error('manifest: missing <gameDir>');
    const { missing } = await syncGameManifest(resolve(baseDir, gameDir));
    return missing.length ? 1 : 0;
  }
  if (cmd === 'verify') {
    const gameDir = args.find((a) => !a.startsWith('--'));
    if (!gameDir) throw new Error('verify: missing <gameDir>');
    const r = await verifyGame(resolve(baseDir, gameDir), { release: args.includes('--release') });
    for (const w of r.warnings) console.log(`warning: ${w}`);
    for (const e of r.errors) console.log(`ERROR: ${e}`);
    for (const [d, b] of Object.entries(r.sizes)) console.log(`size ${d}: ${(b / 1024 / 1024).toFixed(2)} MiB (${b} bytes)`);
    console.log(`files shipped: ${r.counts.shipped}, manifest entries: ${r.counts.manifest}`);
    console.log(r.errors.length ? `verify FAILED: ${r.errors.length} error(s)` : 'verify OK');
    return r.errors.length ? 1 : 0;
  }
  if (cmd === 'woff2') {
    const [src, out] = args;
    if (!src || !out) throw new Error('woff2: usage woff2 <in.ttf> <out.woff2>');
    const buf = await wawoff2.compress(await readFile(resolve(baseDir, src)));
    await mkdir(dirname(resolve(baseDir, out)), { recursive: true });
    await writeFile(resolve(baseDir, out), buf);
    console.log(`${out}: ${buf.length} bytes`);
    return 0;
  }
  console.error(usage);
  return 2;
}

main(process.argv.slice(2)).then(
  (code) => process.exit(code),
  (err) => {
    console.error(`studio-assets: ${err.stack ?? err}`);
    process.exit(1);
  },
);
