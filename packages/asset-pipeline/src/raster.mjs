// SVG rasterisation (resvg) and image encoding (sharp).
// Generic: nothing in this module knows about any particular game.
import { Resvg, renderAsync } from '@resvg/resvg-js';
import sharp from 'sharp';

function resvgOptions(width, opts = {}) {
  return {
    fitTo: { mode: 'width', value: width },
    font: {
      fontFiles: opts.fontFiles ?? [],
      loadSystemFonts: opts.loadSystemFonts ?? false,
      defaultFontFamily: opts.defaultFontFamily ?? '',
    },
    shapeRendering: 2, // geometricPrecision (anti-aliased)
    textRendering: 2, // geometricPrecision
    imageRendering: 0,
    logLevel: 'error',
  };
}

function checkSize(img, width, height) {
  if (img.width !== width || img.height !== height) {
    throw new Error(
      `rasterize: SVG rendered at ${img.width}x${img.height}, expected ${width}x${height}. ` +
        'Make sure the SVG viewBox aspect ratio matches the requested size.',
    );
  }
}

/**
 * Rasterise an SVG string to an RGBA PNG buffer of exactly width x height pixels.
 * opts.supersample (default 1) renders at N x the size and downsamples with Lanczos,
 * which improves anti-aliasing of thin strokes. opts.fontFiles lists TTF/OTF files.
 */
export function rasterize(svgString, width, height, opts = {}) {
  const ss = Math.max(1, Math.round(opts.supersample ?? 1));
  const r = new Resvg(svgString, resvgOptions(width * ss, opts));
  const img = r.render();
  checkSize(img, width * ss, height * ss);
  return img.asPng();
}

/** Async variant running resvg on the libuv thread pool; supports supersampling. */
export async function rasterizeAsync(svgString, width, height, opts = {}) {
  const ss = Math.max(1, Math.round(opts.supersample ?? 1));
  const img = await renderAsync(svgString, resvgOptions(width * ss, opts));
  checkSize(img, width * ss, height * ss);
  const png = img.asPng();
  if (ss === 1) return png;
  return sharp(png).resize(width, height, { kernel: 'lanczos3' }).png().toBuffer();
}

/** Encode a PNG/raw buffer to WebP keeping the alpha channel. */
export async function encodeWebp(input, opts = {}) {
  return sharp(input)
    .webp({
      quality: opts.quality ?? 90,
      alphaQuality: opts.alphaQuality ?? 100,
      effort: opts.effort ?? 6,
      lossless: opts.lossless ?? false,
      smartSubsample: true,
    })
    .toBuffer();
}

/** Encode to an optimised PNG (zlib level 9, adaptive filtering, alpha kept). */
export async function encodePng(input, opts = {}) {
  return sharp(input)
    .png({
      compressionLevel: opts.compressionLevel ?? 9,
      adaptiveFiltering: true,
      palette: opts.palette ?? false,
      effort: 10,
    })
    .toBuffer();
}

/** Encode to the format implied by `format` ('webp' | 'png'). */
export async function encode(input, format, opts = {}) {
  if (format === 'webp') return encodeWebp(input, opts);
  if (format === 'png') return encodePng(input, opts);
  throw new Error(`encode: unsupported format '${format}'`);
}

/** Read width/height/alpha of an encoded image. */
export async function imageInfo(input) {
  const m = await sharp(input).metadata();
  return { width: m.width, height: m.height, hasAlpha: Boolean(m.hasAlpha), format: m.format };
}
