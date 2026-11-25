// CROAKMANCER wordmark directions. Lettering is the only drawn text in the art set.
// Fonts: SIL Open Font License files in ../fonts (Cinzel Decorative, Pirata One, Uncial Antiqua).
// Run from anywhere: node art/branding/wordmark/build_wordmarks.mjs
// Needs @resvg/resvg-js (set RESVG_MODULE to its path if it is not resolvable).
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { Resvg } = require(process.env.RESVG_MODULE || '@resvg/resvg-js');
const here = dirname(fileURLToPath(import.meta.url));
const fonts = join(here, '..', 'fonts');
const out = join(here, 'out'); mkdirSync(out, { recursive: true });
const crest = 'data:image/png;base64,' + readFileSync(join(here, '..', '..', 'citadel', 'crest.png')).toString('base64');
const fontFiles = ['CinzelDecorative-Black.ttf', 'CinzelDecorative-Bold.ttf', 'PirataOne-Regular.ttf', 'UncialAntiqua-Regular.ttf'].map(f => join(fonts, f));
const NAME = 'CROAKMANCER';

const defs = `
<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#fff6c4"/><stop offset=".34" stop-color="#f2c862"/>
  <stop offset=".52" stop-color="#a8701f"/><stop offset=".6" stop-color="#d9a648"/>
  <stop offset=".82" stop-color="#ffe08a"/><stop offset="1" stop-color="#8d5a1c"/></linearGradient>
<linearGradient id="emerald" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#2f9a72"/><stop offset=".5" stop-color="#0f5b43"/><stop offset="1" stop-color="#073326"/></linearGradient>
<linearGradient id="ribbon" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#1f7c5b"/><stop offset=".55" stop-color="#0b4a37"/><stop offset="1" stop-color="#05261c"/></linearGradient>
<filter id="drop" x="-20%" y="-30%" width="140%" height="170%" color-interpolation-filters="sRGB">
  <feGaussianBlur stdDeviation="7"/><feOffset dy="9"/><feComponentTransfer><feFuncA type="linear" slope=".7"/></feComponentTransfer></filter>`;

// Gold leaf letters with an ink keyline and an emerald enamel border; reads on dark and light.
function gilded(textAttrs, content, size, inner = '') {
  const t = (style) => `<text ${textAttrs} ${style}>${content}</text>`;
  return `<g>
  ${t(`fill="#000" stroke="#000" stroke-width="${size * .2}" stroke-linejoin="round" filter="url(#drop)" opacity=".85"`)}
  ${t(`fill="none" stroke="#0b1510" stroke-width="${size * .2}" stroke-linejoin="round"`)}
  ${t(`fill="none" stroke="url(#emerald)" stroke-width="${size * .13}" stroke-linejoin="round"`)}
  ${t(`fill="none" stroke="#5e3b12" stroke-width="${size * .055}" stroke-linejoin="round"`)}
  ${t(`fill="url(#gold)"`)}
  ${inner}
  </g>`;
}

const svg = (w, h, body, bg) => `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">
<defs>${defs}</defs>${bg || ''}${body}</svg>`;

// A: Royal Capitals. Crest crowns an arched line of decorative capitals.
function optionA() {
  const s = 146;
  return svg(1600, 760, `
  <path id="arc" d="M 70 650 Q 800 500 1530 650" fill="none"/>
  <image href="${crest}" x="652" y="96" width="296" height="314"/>
  <g fill="url(#gold)" stroke="#0b1510" stroke-width="5">
    <path d="M470 700 L740 692 L800 712 L860 692 L1130 700 L860 704 L800 724 L740 704 Z"/>
    <path d="M800 700 l18 12 -18 12 -18 -12z" fill="#1f8a63"/></g>
  ${gilded(`font-family="Cinzel Decorative" font-weight="900" font-size="${s}" letter-spacing="2" text-anchor="middle"`, `<textPath href="#arc" xlink:href="#arc" startOffset="50%">${NAME}</textPath>`, s)}`);
}

// B: Gothic Charter. Crest as a wax-seal capital, blackletter name, gilded rule.
function optionB() {
  const s = 230;
  return svg(1600, 560, `
  <circle cx="250" cy="280" r="178" fill="url(#emerald)" stroke="#0b1510" stroke-width="10"/>
  <circle cx="250" cy="280" r="160" fill="none" stroke="url(#gold)" stroke-width="12"/>
  <image href="${crest}" x="128" y="150" width="244" height="259"/>
  <path d="M470 392 H1530" stroke="#0b1510" stroke-width="20" stroke-linecap="round"/>
  <path d="M470 392 H1530" stroke="url(#gold)" stroke-width="9" stroke-linecap="round"/>
  <path d="M1000 392 l22 -16 22 16 -22 16z" fill="#1f8a63" stroke="#0b1510" stroke-width="4"/>
  ${gilded(`font-family="Pirata One" font-size="${s}" x="1000" y="352" text-anchor="middle" letter-spacing="4"`, 'Croakmancer', s)}`);
}

// C: Carved Uncial on an emerald banner; the crest breaks the banner's top edge.
function optionC() {
  const s = 128;
  return svg(1600, 760, `
  <g stroke="#0b1510" stroke-width="10" stroke-linejoin="round">
    <path d="M40 500 L170 450 L170 640 L40 690 L92 596 Z" fill="#073326"/>
    <path d="M1560 500 L1430 450 L1430 640 L1560 690 L1508 596 Z" fill="#073326"/>
    <path d="M140 430 Q800 380 1460 430 L1460 640 Q800 590 140 640 Z" fill="url(#ribbon)"/></g>
  <path d="M156 446 Q800 397 1444 446 M156 624 Q800 575 1444 624" fill="none" stroke="url(#gold)" stroke-width="8"/>
  ${gilded(`font-family="Uncial Antiqua" font-size="${s}" x="800" y="566" text-anchor="middle" letter-spacing="2"`, NAME, s)}
  <image href="${crest}" x="690" y="192" width="220" height="234"/>`);
}

// C stacked (user pick, 2026-11-25): the same carved banner, hung fully below a larger crest.
function optionCStacked() {
  const s = 128, dy = -30;
  return svg(1600, 700, `
  <image href="${crest}" x="640" y="20" width="320" height="340"/>
  <g transform="translate(0 ${dy})">
  <g stroke="#0b1510" stroke-width="10" stroke-linejoin="round">
    <path d="M40 500 L170 450 L170 640 L40 690 L92 596 Z" fill="#073326"/>
    <path d="M1560 500 L1430 450 L1430 640 L1560 690 L1508 596 Z" fill="#073326"/>
    <path d="M140 430 Q800 380 1460 430 L1460 640 Q800 590 140 640 Z" fill="url(#ribbon)"/></g>
  <path d="M156 446 Q800 397 1444 446 M156 624 Q800 575 1444 624" fill="none" stroke="url(#gold)" stroke-width="8"/>
  ${gilded(`font-family="Uncial Antiqua" font-size="${s}" x="800" y="566" text-anchor="middle" letter-spacing="2"`, NAME, s)}
  </g>`);
}

// Text-free emblem: the crest over crossed wands with an empty banner (brief asset G1).
function emblem() {
  return svg(512, 512, `
  <g stroke="#0b1510" stroke-width="7" stroke-linecap="round">
    <path d="M86 440 L426 92" /><path d="M426 440 L86 92"/></g>
  <g stroke="url(#gold)" stroke-width="11" stroke-linecap="round"><path d="M92 434 L420 98"/><path d="M420 434 L92 98"/></g>
  <circle cx="86" cy="92" r="14" fill="#2fbf83" stroke="#0b1510" stroke-width="5"/><circle cx="426" cy="92" r="14" fill="#2fbf83" stroke="#0b1510" stroke-width="5"/>
  <image href="${crest}" x="126" y="30" width="260" height="276"/>
  <g stroke="#0b1510" stroke-width="7" stroke-linejoin="round">
    <path d="M40 392 L96 372 L96 450 L40 470 L62 430Z" fill="#073326"/><path d="M472 392 L416 372 L416 450 L472 470 L450 430Z" fill="#073326"/>
    <path d="M84 350 Q256 322 428 350 L428 440 Q256 412 84 440Z" fill="url(#ribbon)"/></g>
  <path d="M94 362 Q256 335 418 362 M94 428 Q256 401 418 428" fill="none" stroke="url(#gold)" stroke-width="5"/>`);
}

function render(source, file, width) {
  const r = new Resvg(source, { font: { fontFiles, loadSystemFonts: false, defaultFontFamily: 'Cinzel Decorative' }, fitTo: width ? { mode: 'width', value: width } : { mode: 'original' } });
  const png = r.render().asPng(); writeFileSync(join(out, file), png); return png.length;
}
const options = { A_royal_capitals: optionA(), B_gothic_charter: optionB(), C_carved_banner: optionC(), C_carved_banner_stacked: optionCStacked() };
for (const [k, s] of Object.entries(options)) { writeFileSync(join(out, `CROAKMANCER_${k}.svg`), s); console.log(k, render(s, `CROAKMANCER_${k}.png`)); }
const e = emblem(); writeFileSync(join(out, 'CROAKMANCER_emblem_textfree.svg'), e); console.log('emblem', render(e, 'CROAKMANCER_emblem_textfree_512.png'));
