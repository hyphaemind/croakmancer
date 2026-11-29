# asset-pipeline

Generic, game-agnostic asset tooling for the studio. It contains **no creative content**: every
title supplies its own generators in `games/<id>/assets/src/`.

What it does

- `rasterize(svg, width, height)` / `rasterizeAsync(...)` - SVG to RGBA PNG with
  [resvg](https://github.com/yisibl/resvg-js) (`@resvg/resvg-js` 2.6.2). Fonts are passed
  explicitly (`fontFiles`); system fonts are never loaded, so output is reproducible.
- `encodeWebp` (quality 90 default, lossless alpha), `encodePng` (zlib 9) via
  [sharp](https://sharp.pixelplumbing.com/) 0.35.5.
- `buildContactSheet(spec)` - labelled review sheet of any set of images.
- `sha256File` / `sha256Buffer`.
- `syncManifest(gameDir, managed)` - reads/writes `assets/manifest.yaml` with the `yaml`
  package (2.9.1), keeping header comments, line endings and top-level keys; fills `file`,
  `resolution` (WxH for images, `<seconds>s` from ffprobe for audio, `n/a` otherwise), `sha256`,
  `optimization` and the declared licence fields.
- `verifyGame(gameDir)` - licence gate (see below).
- WOFF2 conversion of TTF/OTF via `wawoff2` 2.0.1 (WASM, no native build).
- `audio/synth.py`, `audio/encode.py` - numpy-only synthesis helpers and the ffmpeg/ffprobe
  encoder (see "Audio").

All dependency versions are pinned exactly in `package.json`; `@resvg/resvg-js` and `sharp` ship
prebuilt win32-x64 / linux / macOS binaries and are allowed to run install scripts through
`onlyBuiltDependencies` in the root `pnpm-workspace.yaml`.

## CLI: `studio-assets`

```
studio-assets build <gameDir> [--only a,b] [--no-contact-sheet]
studio-assets manifest <gameDir>
studio-assets verify <gameDir> [--release]
studio-assets woff2 <in.ttf> <out.woff2>
```

Paths are resolved against the current working directory. pnpm does not link a package's own
`bin` into its own `node_modules/.bin`, so inside the workspace use the `studio-assets` script
(it runs `node ./bin/studio-assets.mjs` with cwd = `packages/asset-pipeline`):

```
# from the repo root
pnpm --filter asset-pipeline studio-assets build ../../games/obsidian-forge
pnpm --filter asset-pipeline studio-assets verify ../../games/obsidian-forge
# or directly, paths relative to the repo root
node packages/asset-pipeline/bin/studio-assets.mjs build games/obsidian-forge
node packages/asset-pipeline/bin/studio-assets.mjs verify games/obsidian-forge
```

### `build`

Imports `<gameDir>/assets/src/art.config.mjs`. Its default export is an object or a function
`({ pipelineVersion, gameDir }) => config`:

```js
export default ({ pipelineVersion }) => ({
  fonts: ['fonts/Some-Font.ttf'],          // relative to art.config.mjs, used by resvg
  defaultFontFamily: 'Some Font',
  images: [{ out, width, height, format?: 'webp'|'png', quality?, supersample?, svg: () => string,
             manifest: { type, use, source, author, license, commercial_use, status, title_specific, ... } }],
  data:   [{ out, json, manifest }],         // JSON sidecars (e.g. layout rects)
  woff2:  [{ src, out, manifest }],          // TTF -> WOFF2
  external: [{ out, manifest }],             // files produced elsewhere (audio, downloaded fonts)
  contactSheet: { out, width, background, fontFamily, sections: [{ title, tileWidth, tileHeight, items: [{ path, label }] }] },
});
```

`out` paths are relative to the game folder. Images render in parallel (resvg thread pool),
then every declared file that exists is hashed into the manifest; `generator` defaults to
`assets/src/art.config.mjs via asset-pipeline@<version>`. `--only` limits rendering to outputs
whose path contains one of the given substrings (the manifest is still fully re-synced).

### `manifest`

Re-hashes and registers every declared file without rendering (used after audio regeneration).

### `verify`

By default, walks `<gameDir>/frontend/static/assets` and `<gameDir>/assets/submission`.
If the frontend publishes assets from another location, set `shipped_dirs` in
`assets/manifest.yaml` to the game-relative directories it ships. Each declared directory
must exist and every manifest entry must be within the declared inventory.

Fails (exit 1) when a
file is not listed in the manifest, its sha256 differs, `commercial_use` is not `true`, any of
`type, resolution, use, source, generator, author, license, optimization, status, sha256` is
missing, `type`/`source`/`status` hold unknown values, `title_specific` is not a boolean, a
`third-party`/`ai-generated` asset has no `evidence`, or a manifest entry points to a missing
file. `--release` additionally rejects `status: placeholder`. Placeholders are reported as
warnings otherwise. The total size of each shipped folder is printed.

## Audio

`audio/synth.py` (numpy only, 48 kHz float pipeline): band-limited oscillators (sine, saw,
square, triangle, FM, inharmonic partials), white/pink/brown noise from a seeded PCG64 generator,
ADSR / exponential envelopes and fades, zero-phase FFT Butterworth-magnitude filters, a
time-varying overlap-add sweep filter, convolution reverb with a synthetic stereo impulse
response, a vectorised feedback delay, saturation, panning, peak normalisation, `fold_loop`
(wraps tails into the start for seamless loops) and a 16-bit PCM WAV writer that refuses to clip.

`audio/encode.py` detects encoders with `ffmpeg -encoders` and writes:

| slot | preferred | fallback if missing |
| --- | --- | --- |
| modern | `.webm` Opus 96 kbps VBR (`libopus`) | `.ogg` Vorbis q5 (`libvorbis`) |
| compatible | `.mp3` 128 kbps (`libmp3lame`) | `.m4a` AAC 128 kbps (`aac`) |

Every output is checked with ffprobe (codec, duration, sample rate, channels). On the current
studio machine (ffmpeg n9.0.1) both `libopus` and `libmp3lame` are available, so no fallback is
used. Note that Opus reports ~8 ms more duration than the WAV (encoder pre-skip/padding); for
gapless music loops prefer decoding to an AudioBuffer and looping it in Web Audio.

Game scripts import the helpers by adding `packages/asset-pipeline/audio` to `sys.path`.
