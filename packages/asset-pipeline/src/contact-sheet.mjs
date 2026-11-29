// Contact sheet builder: lays out images in labelled sections on a solid background.
import { readFile } from 'node:fs/promises';
import sharp from 'sharp';
import { rasterize } from './raster.mjs';

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

/**
 * Build a contact sheet PNG.
 * spec = {
 *   width: 2400, background: '#101014', padding: 32, gap: 24, labelSize: 22, titleSize: 30,
 *   fontFamily: 'Inter', fontFiles: [...], textColor: '#e8e2d8',
 *   sections: [{ title, tileWidth, tileHeight, tileBackground?, items: [{ path | buffer, label }] }]
 * }
 * Returns a PNG buffer.
 */
export async function buildContactSheet(spec) {
  const W = spec.width ?? 2400;
  const pad = spec.padding ?? 32;
  const gap = spec.gap ?? 24;
  const labelSize = spec.labelSize ?? 22;
  const titleSize = spec.titleSize ?? 30;
  const labelH = Math.round(labelSize * 1.6);
  const texts = [];
  const composites = [];
  const rects = [];
  let y = pad;
  for (const section of spec.sections) {
    texts.push({ x: pad, y: y + titleSize, size: titleSize, text: section.title, weight: 700 });
    y += Math.round(titleSize * 1.7);
    const tw = section.tileWidth;
    const th = section.tileHeight;
    const cols = Math.max(1, Math.floor((W - 2 * pad + gap) / (tw + gap)));
    section.items.forEach((item, i) => {
      const c = i % cols;
      const r = Math.floor(i / cols);
      const x = pad + c * (tw + gap);
      const ty = y + r * (th + labelH + gap);
      if (section.tileBackground) rects.push({ x, y: ty, w: tw, h: th, fill: section.tileBackground });
      composites.push({ item, x, y: ty, w: tw, h: th });
      if (item.label) texts.push({ x, y: ty + th + labelSize * 1.25, size: labelSize, text: item.label, weight: 400 });
    });
    const rows = Math.ceil(section.items.length / cols);
    y += rows * (th + labelH + gap) + gap;
  }
  const H = y + pad;

  const layers = [];
  for (const c of composites) {
    const src = c.item.buffer ?? (await readFile(c.item.path));
    const resized = await sharp(src)
      .resize(c.w, c.h, { fit: 'contain', background: { r: 0, g: 0, b: 0, alpha: 0 }, kernel: 'lanczos3' })
      .png()
      .toBuffer();
    layers.push({ input: resized, left: c.x, top: c.y });
  }
  const family = spec.fontFamily ?? 'Inter';
  const color = spec.textColor ?? '#e8e2d8';
  const overlay =
    `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">` +
    rects.map((r) => `<rect x="${r.x}" y="${r.y}" width="${r.w}" height="${r.h}" fill="${r.fill}"/>`).join('') +
    texts
      .map(
        (t) =>
          `<text x="${t.x}" y="${t.y}" font-family="${family}" font-size="${t.size}" font-weight="${t.weight}" fill="${color}">${esc(t.text)}</text>`,
      )
      .join('') +
    '</svg>';
  const overlayPng = rasterize(overlay, W, H, { fontFiles: spec.fontFiles ?? [], defaultFontFamily: family });
  // Tile backgrounds and text go first; images are composited on top of their tile.
  return sharp({ create: { width: W, height: H, channels: 4, background: spec.background ?? '#101014' } })
    .composite([{ input: overlayPng, left: 0, top: 0 }, ...layers])
    .png({ compressionLevel: 9 })
    .toBuffer();
}
