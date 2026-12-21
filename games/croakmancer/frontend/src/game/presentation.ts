/**
 * Croakmancer Pixi presentation: board aperture, board resizing, Hex Toads (toad + multiplier sign as one
 * container), spell effect flipbooks and the celebration plate. Values shown come from book events only.
 */
import { arcFlight, cinderImpact, ignition, transmuteContact, pageWidth } from './arcana';
import { plateRate } from './court-score';
import { Assets, Container, Graphics, Rectangle, Sprite, Text, Texture, UPDATE_PRIORITY } from 'pixi.js';
import { backOut, cubicBezier, quadIn, tween, wait } from 'studio-slot-animation';
import type { Position } from 'studio-slot-core';
import type { PresenterContext } from 'studio-slot-game';
import { computeLayout, ReelSet, type Layout, type LayoutInput } from 'studio-slot-pixi';
import { GAME } from '../generated/game';
import { courtOf, reducedMotion } from './court.svelte';
import { ROYAL_SEAL_ART } from './hexbook';
import { M } from './rules';

export const asset = (name: string) => `./assets/${name}${/^symbols\/H[1-5](?:_glow)?\.png$/.test(name) ? '?v=original-portraits' : ''}`;
export const symbolIds = ['H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'L5', 'S', 'T'];
export const winMetal: Record<string, string> = { big: 'bronze', mega: 'silver', epic: 'gold', croakmancer: 'rainbow' };
export const buyCards = {
	bribe: { art: 'buy_cards/B1_bribe_the_king.png', label: 'bribeCard', detail: 'bribeDetail' },
	decree: { art: 'buy_cards/B3_royal_decree.webp', label: 'decreeCard', detail: 'decreeDetail' },
	toadpocalypse: { art: 'buy_cards/B4_toadpocalypse_now.webp', label: 'toadpocalypseCard', detail: 'toadpocalypseDetail' },
} as const;
export type BuyMode = keyof typeof buyCards;
export const buyModes = Object.keys(buyCards) as BuyMode[];

/** A legacy response without a mode listing falls back to the title config and session max-bet check. */
export function isBonusOffered(mode: BuyMode | 'ante', offers: readonly { mode: string }[], disabled: boolean) {
	return !disabled && (offers.length === 0 || offers.some((offer) => offer.mode.toLowerCase() === mode));
}

export function courtLayout(input: LayoutInput): Layout {
	const layout = computeLayout(input);
	if (layout.orientation === 'landscape' && !layout.compact) {
		layout.uiBarHeight = Math.round(Math.max(64, input.height * .09));
		layout.board.height = Math.max(1, input.height - layout.board.y - layout.uiBarHeight);
	}
	return layout;
}

export function courtColumns({ width, height, orientation }: Pick<Layout, 'width' | 'height' | 'orientation'>) {
	if (orientation !== 'landscape' || width < 1120 || height < 650 || width / height > 2) return null;
	const edge = Math.round(width * .025);
	const gap = 21;
	const usable = width - 2 * edge - gap;
	const board = usable * .618;
	const support = usable - board;
	return { edge, gap, board, support, x: edge + support + gap };
}

const maxBonusRows = Math.max(...GAME.board.rows, ...Object.values(M.backfire.rows));

/** During Hex Hour the seven-row envelope keeps the scale and dock fixed while rows grow upward. */
export function aperture(layout: Pick<Layout, 'width' | 'height' | 'orientation'>, columns: number, rows: number, bonus = false) {
	const { width, height, orientation } = layout;
	const portrait = orientation === 'portrait';
	const spread = courtColumns(layout);
	const fittedRows = bonus ? Math.max(rows, maxBonusRows) : rows;
	const stacked = portrait || height <= 600 || width < 1000;
	// Spend four pixels of the bottom inset on the stacked receipt. The top
	// stays anchored, so the legend and reel aperture do not move on settlement.
	const receiptSpace = stacked && !bonus ? 4 : 0;
	const roomy = portrait && !bonus && width >= 375 && height >= Math.max(740, width * 1.7);
	const dockHeight = portrait ? (bonus ? 112 : roomy ? 154 : 132) : stacked ? 104 : Math.min(92, Math.max(78, Math.round(height * .084)));
	const dockTop = height - 10 - dockHeight;
	// Keep the bottom edge fixed and reserve space for the portrait meters.
	const gap = portrait ? (bonus ? 104 : 74) : 9;
	// Wide five-row play puts the title beside the frame; taller bonus boards keep the meter clearance.
	const top = height * (portrait ? (fittedRows > 5 ? .20 : .14) : stacked ? .105 : spread && fittedRows === 5 ? .055 : .121);
	const frameBottom = dockTop - gap;
	// The bonus keeps a lane on either side of the board, even on nearly square screens.
	const frameWidth = bonus && !portrait ? width * .55 : spread?.board ?? (portrait ? width - 12 : width * (height <= 600 ? .72 : .65));
	const rim = 4;
	const minRail = 4;
	const railScale = .071;
	// Both fit limits include both rails and the frame's solid outline, not its soft shadow.
	const fit = (space: number, cells: number) => Math.min((space - 2 * (rim + minRail)) / cells, (space - 2 * rim) / (cells + 2 * railScale));
	const cell = Math.max(1, Math.min(fit(frameWidth, columns), fit(frameBottom - top, fittedRows)));
	const rail = Math.max(minRail, cell * railScale);
	const frameInset = rail + rim;
	const w = cell * columns;
	const h = cell * rows;
	const shift = portrait || height <= 600 ? 0 : Math.min(width * .032, height * .055);
	const x = spread && !bonus ? spread.x + (spread.board - w) / 2 : (width - w) / 2 + shift;
	return {
		x, y: frameBottom - frameInset - h, width: w, height: h, cell, rail, rim,
		envelopeTop: frameBottom - 2 * frameInset - cell * fittedRows,
		dock: { x: x - frameInset, top: dockTop, width: w + 2 * frameInset, height: dockHeight + receiptSpace, stacked },
	};
}

const load = (name: string) => Assets.load<Texture>(asset(name)).catch(() => null);

const layouts = new WeakMap<PresenterContext, Map<number, ReelSet>>();
const contexts = new WeakMap<PresenterContext['view'], PresenterContext>();

/** Return the player to the same idle board and counters after a non-wallet presentation. */
export function snapshotGuidedBoard(view: PresenterContext['view']) {
	const ctx = contexts.get(view);
	if (!ctx || view.scene !== 'base') throw new Error('Base presentation is not ready');
	const { bet, cost, turbo, winCueShown } = ctx;
	const { win, roundBet, multiplier } = view;
	const court = courtOf(view);
	const rows = Math.round(ctx.reels.boardHeight / ctx.config.cell.height);
	const board = ctx.reels.reels.map((reel) => reel.views.map(({ id }) => ({ name: id })));
	const speed = ctx.clock.speed;
	ctx.turbo = false;
	ctx.clock.speed = 1;
	return async () => {
		if (!ctx.stage.app.stage || ctx.stage.app.stage.destroyed) return;
		Object.assign(ctx, { bet, cost, turbo, winCueShown });
		ctx.clock.speed = speed;
		Object.assign(view, { win, roundBet, multiplier, scene: 'base', freeSpins: null });
		court.resetBonus();
		court.takeover = null;
		court.takeoverAction = undefined;
		court.croakus = { pose: 'idle', key: court.key() };
		toadsOf(ctx)?.clear();
		resizePresentationBoard(ctx, rows);
		ctx.reels.setBoard(board);
		ctx.reels.clearHighlight();
		await ctx.stage.showScene('base', 0);
		ctx.sound.playMusic('music_base');
	};
}
function placeBoard(ctx: PresenterContext, layout: Layout) {
	const { reels, stage } = ctx;
	const cell = ctx.config.cell;
	const a = aperture(layout, ctx.config.game.board.reels, Math.round(reels.boardHeight / cell.height), ctx.view.scene === 'free');
	stage.boardRoot.position.set(a.x, a.y);
	stage.boardRoot.scale.set(a.width / reels.boardWidth);
}

/** ReelSet has a fixed mask. Reuse a separate set per book-reported depth rather than mutating its internals. */
export function resizePresentationBoard(ctx: PresenterContext, rows: number) {
	const { reels, stage, config } = ctx;
	const h = config.cell.height;
	const cache = layouts.get(ctx);
	if (!cache || rows < 3 || rows > 7 || !Number.isInteger(rows)) return;
	if (rows * h === reels.boardHeight) {
		placeBoard(ctx, stage.layout);
		return;
	}
	let next = cache.get(rows);
	if (!next) {
		next = new ReelSet(reels.textures, { reels: config.game.board.reels, rows, cellWidth: config.cell.width,
			cellHeight: h, gap: config.cell.gap, padding: true, filler: config.filler }, ctx.clock, stage.app.ticker);
		stage.boardRoot.addChildAt(next, 0);
		cache.set(rows, next);
	}
	// The incoming reveal lands the authoritative board; no new cells are fabricated here.
	reels.visible = false;
	next.visible = true;
	ctx.reels = next;
	placeBoard(ctx, stage.layout);
	courtOf(ctx.view).rows = rows;
}

const openEase = cubicBezier(.16, 1, .3, 1);

/** Open the frame above the existing reels, then let the recorded reveal land in the larger board. */
export async function growPresentationBoard(ctx: PresenterContext, rows: number) {
	const previous = ctx.reels;
	const added = rows - previous.boardHeight / ctx.config.cell.height;
	resizePresentationBoard(ctx, rows);
	if (previous === ctx.reels || added <= 0 || ctx.view.scene !== 'free') return false;
	if (ctx.instant || reducedMotion()) return true;
	const next = ctx.reels;
	const state = courtOf(ctx.view);
	const oldY = previous.y;
	previous.visible = true;
	previous.y = oldY + added * ctx.config.cell.height;
	next.visible = false;
	state.opening = added;
	try {
		await tween(ctx.clock, state, { opening: 0 }, { duration: 320, ease: openEase, signal: ctx.presentationSignal });
	} finally {
		previous.y = oldY;
		previous.visible = false;
		next.visible = true;
		state.opening = 0;
	}
	return true;
}

// ---------------------------------------------------------------------------------------------- VFX
interface Flipbook { frames: Texture[]; fps: number; pivot: { x: number; y: number }; size: number }
const flipbooks = new Map<string, Promise<Flipbook | null>>();
export function flipbook(name: string) {
	let p = flipbooks.get(name);
	if (!p) {
		p = Promise.all([fetch(asset(`vfx/${name}.json`)).then((r) => r.json()), Assets.load<Texture>(asset(`vfx/${name}.webp`))])
			.then(([meta, texture]) => {
				const { width: fw, height: fh } = meta.frameSize as { width: number; height: number };
				const frames = Array.from({ length: meta.frameCount as number }, (_, i) => new Texture({
					source: texture.source,
					frame: new Rectangle((i % meta.columns) * fw, Math.floor(i / meta.columns) * fh, fw, fh),
				}));
				return { frames, fps: meta.fps as number, pivot: meta.pivot as { x: number; y: number }, size: fw };
			})
			.catch((error) => {
				// Let the next cast retry (a CDN hiccup must not disable the effect for the session).
				flipbooks.delete(name);
				console.warn(`Croakmancer effect ${name} could not load`, error);
				return null;
			});
		flipbooks.set(name, p);
	}
	return p;
}

/** One-shot flipbook at (x, y) in `parent` space; `size` is the drawn frame width. Resolves when done. */
export async function playFlipbook(ctx: PresenterContext, parent: Container, name: string, x: number, y: number,
	opts: { size: number; rotation?: number; alpha?: number; loops?: number; tint?: number } ) {
	if (ctx.instant) return;
	const book = await flipbook(name);
	if (!book) return;
	const sprite = new Sprite(book.frames[0]);
	sprite.anchor.set(book.pivot.x, book.pivot.y);
	sprite.position.set(x, y);
	sprite.rotation = opts.rotation ?? 0;
	sprite.alpha = opts.alpha ?? 1;
	if (opts.tint !== undefined) sprite.tint = opts.tint;
	sprite.scale.set(opts.size / book.size);
	sprite.eventMode = 'none';
	parent.addChild(sprite);
	const count = book.frames.length * (opts.loops ?? 1);
	const box = { f: 0 };
	await tween(ctx.clock, box, { f: count - 1 }, {
		duration: (count / book.fps) * 1000, ease: (t) => t,
		onUpdate: () => { sprite.texture = book.frames[Math.min(book.frames.length - 1, Math.floor(box.f) % book.frames.length)]; },
	});
	sprite.destroy();
}

// ---------------------------------------------------------------------------------------------- Board FX
interface Fx { layer: Container; toads: ToadLayer }
const fxs = new WeakMap<PresenterContext, Fx>();
const fxOf = (ctx: PresenterContext) => fxs.get(ctx);

/** Pixi board-space centre of an SDK position (row 1 = first visible row). */
const cellCenter = (ctx: PresenterContext, p: Position) => ctx.reels.cellCenter(p);
const visibleRows = (ctx: PresenterContext) => Math.round(ctx.reels.boardHeight / ctx.config.cell.height);
const inBoard = (ctx: PresenterContext, p: Position) => p.reel >= 0 && p.reel < ctx.config.game.board.reels && p.row >= 1 && p.row <= visibleRows(ctx);

export function resetTints(ctx: PresenterContext) {
	for (const reel of ctx.reels.reels) for (const v of reel.views) { v.art.tint = 0xffffff; }
}

const skipped = (ctx: PresenterContext) => ctx.instant || ctx.clock.instant || ctx.presentationSignal?.aborted;
const quiet = (ctx: PresenterContext) => skipped(ctx) || reducedMotion();

function sigil(parent: Container, x: number, y: number, radius: number, tint: number) {
	const seal = new Graphics();
	seal.circle(0, 0, radius).stroke({ color: tint, width: radius * .055 });
	seal.circle(0, 0, radius * .84).stroke({ color: 0xffe6a1, width: radius * .025 });
	for (let i = 0; i < 6; i++) {
		const angle = i * Math.PI / 3;
		const u = Math.cos(angle) * radius, v = Math.sin(angle) * radius;
		seal.poly([u * .68, v * .68, u - .1 * v, v + .1 * u, u * 1.13, v * 1.13, u + .1 * v, v - .1 * u]).fill(i % 2 ? tint : 0xffeca9);
	}
	seal.position.set(x, y);
	return parent.addChild(seal);
}

function frame(parent: Container, book: Flipbook, width: number) {
	const sprite = new Sprite(book.frames[0]);
	sprite.anchor.set(book.pivot.x, book.pivot.y);
	sprite.scale.set(width / book.size);
	sprite.visible = false;
	return parent.addChild(sprite);
}

async function magic(ctx: PresenterContext, layer: Container, duration: number, draw: (ms: number) => void) {
	try {
		await tween(ctx.clock, {}, {}, { duration, signal: ctx.presentationSignal, onUpdate: p => {
			if (quiet(ctx)) layer.visible = false;
			if (layer.visible) draw(duration * p);
		} });
	} finally {
		layer.destroy({ children: true });
	}
}

export async function fireballs(ctx: PresenterContext, positions: Position[]) {
	const fx = fxOf(ctx);
	const cells = positions.filter(p => inBoard(ctx, p));
	if (!fx || !cells.length || skipped(ctx)) return;
	if (reducedMotion()) { ctx.sound.play('spell_fire'); return; }
	const book = await flipbook('X1_fireball');
	if (!book || quiet(ctx)) return;
	courtOf(ctx.view).act('fireball');
	const layer = fx.layer.addChild(new Container({ label: 'Cinder volley' }));
	const w = ctx.config.cell.width;
	const origin = { x: ctx.reels.boardWidth / 2, y: w * .35 };
	const ring = sigil(layer, origin.x, origin.y, .39 * w, 0xff8534);
	const heart = frame(layer, book, 1.32 * w);
	heart.position.copyFrom(origin);
	heart.rotation = Math.PI / 2;
	const embers = new Container();
	const bolts = cells.map((p, i) => {
		const to = cellCenter(ctx, p);
		const bolt = frame(layer, book, w * (cells.length > 12 ? 1.15 : 1.55));
		const sparks = embers.addChild(new Graphics());
		sparks.visible = false;
		sparks.position.copyFrom(to);
		sparks.rotation = i * 2.4;
		sparks.star(0, 0, 6, w * .37, w * .15).fill(0xe84417);
		sparks.star(0, 0, 6, w * .32, w * .08).fill(0xffb32e);
		sparks.star(0, 0, 4, w * .25, w * .085).fill(0xfff7c5);
		return { to, bolt, sparks, scale: bolt.scale.x, art: ctx.reels.view(p)?.art, launch: ignition(i, cells.length), hit: false };
	});
	layer.addChild(embers);
	let lastHit = -1000;
	ctx.sound.play('cinder_draw');
	await magic(ctx, layer, bolts[bolts.length - 1].launch + 740, ms => {
		ring.rotation = ms * .003;
		ring.alpha = Math.min(1, ms / 140, Math.max(0, (bolts[bolts.length - 1].launch + 140 - ms) / 140));
		ring.scale.set(.4 + .6 * Math.min(1, ms / 230));
		heart.visible = ms < 330;
		heart.texture = book.frames[Math.min(11, Math.floor(ms / 24))];
		for (const b of bolts) {
			const age = ms - b.launch;
			if (age < 0) continue;
			const k = Math.min(1, age / 420);
			const p = k * (.48 + .52 * k);
			const lift = w * .31;
			const at = arcFlight(origin, b.to, p, lift);
			const impact = cinderImpact(age - 420);
			b.bolt.visible = impact.length > 0;
			const scale = b.scale * (.38 + .62 * p);
			b.bolt.scale.set(scale * impact.length, scale);
			b.bolt.position.copyFrom(at);
			b.bolt.rotation = Math.atan2(b.to.y - origin.y - 4 * lift * (1 - 2 * p), b.to.x - origin.x);
			b.bolt.texture = book.frames[age < 420 ? 8 + Math.floor(k * 13) : Math.min(35, 22 + Math.floor((age - 420) / 19))];
			if (age < 420) {
				if (b.art && age > 290) b.art.tint = mix(0xffffff, 0xffbe79, (age - 290) / 130);
				continue;
			}
			b.sparks.visible = impact.light > 0;
			b.sparks.scale.set(.76 + impact.radius * .56, .72 + impact.radius * .38);
			b.sparks.alpha = impact.light;
			if (!b.hit) {
				b.hit = true;
				if (ms - lastHit >= (ctx.turbo ? 325 : 180)) {
					ctx.sound.play(lastHit < 0 ? 'spell_fire' : 'cinder_crack');
					lastHit = ms;
				}
			}
			if (b.art) b.art.tint = mix(0xffcb72, 0x561d16, Math.min(1, (age - 420) / 285) ** .65);
		}
	});
	if (quiet(ctx)) resetTints(ctx);
}

export async function transmuteWave(ctx: PresenterContext, positions: Position[], replace: (p: Position) => void) {
	const fx = fxOf(ctx);
	const cells = positions.filter(p => inBoard(ctx, p));
	if (!fx || quiet(ctx)) {
		cells.forEach(replace);
		if (fx && !skipped(ctx)) ctx.sound.play('spell_transmute');
		return;
	}
	const book = await flipbook('X2_transmute_wave');
	if (quiet(ctx)) { cells.forEach(replace); return; }
	courtOf(ctx.view).act('transmute');
	const layer = fx.layer.addChild(new Container({ label: 'Alchemist seals' }));
	const w = ctx.reels.boardWidth, h = ctx.reels.boardHeight;
	const size = ctx.config.cell.width;
	const wave = book && frame(layer, book, h * .94);
	const targets = cells.map(pos => {
		const { x, y } = cellCenter(ctx, pos);
		const seam = layer.addChild(new Graphics());
		seam.position.set(x, y);
		seam.poly([0, -size * .42, size * .032, 0, 0, size * .42, -size * .032, 0]).fill(0xffebff);
		seam.visible = false;
		const art = ctx.reels.view(pos)?.art;
		return { pos, seam, art, width: art?.scale.x ?? 1, contact: transmuteContact(pos.reel, ctx.config.game.board.reels), changed: false };
	});
	let last = -1000;
	ctx.sound.play('spell_transmute');
	try {
		await magic(ctx, layer, 1190, ms => {
			const p = Math.min(1, Math.max(0, (ms - 180) / 740));
			if (wave && book) {
				wave.visible = p < 1;
				wave.position.set(w * p - h * .105, h / 2);
				wave.texture = book.frames[Math.floor(p * (book.frames.length - 1))];
				wave.alpha = .5 * Math.min(1, ms / 180, (1 - p) * 9);
			}
			for (const t of targets) {
				const age = ms - t.contact;
				if (age < -126) continue;
				if (age >= 0 && !t.changed) {
					if (t.art) t.art.scale.x = t.width;
					replace(t.pos);
					t.changed = true;
					t.art = ctx.reels.view(t.pos)?.art;
					t.width = t.art?.scale.x ?? 1;
					if (ms - last >= (ctx.turbo ? 280 : 170)) {
						ctx.sound.play('prism_turn');
						last = ms;
					}
				}
				const width = pageWidth(age);
				if (t.art) t.art.scale.x = t.width * width;
				t.seam.visible = width < .67;
				t.seam.alpha = 1 - width;
			}
		});
	} finally {
		for (const t of targets) {
			if (t.art && !t.art.destroyed) t.art.scale.x = t.width;
			if (!t.changed) replace(t.pos);
		}
	}
}

export async function dudPuff(ctx: PresenterContext) {
	const fx = fxOf(ctx);
	if (!fx || skipped(ctx)) return;
	if (reducedMotion()) { ctx.sound.play('spell_dud'); return; }
	const book = await flipbook('X3_smoke_ring');
	if (quiet(ctx)) return;
	courtOf(ctx.view).act('dud');
	const layer = fx.layer.addChild(new Container({ label: 'Royal misfire' }));
	const w = ctx.config.cell.width, x = ctx.reels.boardWidth / 2, y = ctx.reels.boardHeight / 2;
	const spark = layer.addChild(new Graphics());
	spark.star(0, 0, 4, w * .31, w * .06).fill(0xffe8a9);
	spark.position.set(x, y);
	const puff = book && frame(layer, book, w * 1.55);
	let spent = false;
	await magic(ctx, layer, 1330, ms => {
		spark.scale.set(Math.min(1, ms / 195) * Math.max(.01, Math.min(1, (300 - ms) / 95)));
		spark.rotation = ms * .005;
		spark.visible = ms < 300;
		if (ms < 300) return;
		if (!spent) { ctx.sound.play('spell_dud'); spent = true; }
		if (book && puff) {
			const p = Math.min(1, (ms - 300) / 680);
			puff.visible = p < 1;
			puff.position.set(x + p * w * .22, y + w * (.68 * p * p - .37 * p));
			puff.alpha = 1 - p * p;
			puff.texture = book.frames[Math.floor(p * (book.frames.length - 1))];
			puff.rotation = -.28 * p;
		}
	});
}

const mix = (a: number, b: number, t: number) => {
	const ch = (s: number) => Math.round(((a >> s) & 255) + (((b >> s) & 255) - ((a >> s) & 255)) * t);
	return (ch(16) << 16) | (ch(8) << 8) | ch(0);
};

// ---------------------------------------------------------------------------------------------- Hex Toads
/** Position of the blank wooden sign on the T symbol art, relative to the cell (from the art: 24-78% x, 12-36% y). */
const SIGN = { x: 0.51, y: 0.24, width: 0.5 };
/** The T art leaves a wide margin around the toad; the stand-in toad is drawn larger so its sign reads at phone size. */
const TOAD_SCALE = 1.3;

export interface ToadEntry {
	reel: number;
	order: number;
	plate: number;
	/** Toad art + its multiplier sign: one container, so every move carries the sign. Null once it left. */
	body: Container | null;
	sign: Text | null;
	crown?: Container;
	landing: boolean;
	pinned?: boolean;
}

/** The pin fits the gutter left of the widest multiplier, outside the text's bounds. */
function crownPin() {
	const clasp = new Container({ label: 'Crown Toad · jade clasp' });
	const pin = clasp.addChild(new Graphics());
	pin.poly([-11, -9, -5, -5, 0, -13, 5, -5, 11, -9, 8, 6, 0, 12, -8, 6]).fill(0x23140c);
	pin.poly([-9.5, -6, -4, -2, 0, -10, 4, -2, 9.5, -6, 6.5, 5, 0, 10, -6.5, 5]).fill(0xffdb67);
	pin.poly([-9.5, -6, -4, -2, -6.5, 5]).fill(0xfff7c2);
	pin.poly([0, -10, 4, -2, 0, 1]).fill(0xb97423);
	pin.poly([9.5, -6, 6.5, 5, 3, 4]).fill(0xb86c1a);
	pin.poly([-7, 2, 7, 2, 6.5, 5, 0, 10, -6.5, 5]).fill(0xa55c1b);
	pin.poly([-7, 1, 7, 1, 6.5, 3, -6.5, 3]).fill(0xfff8bf);
	pin.poly([0, -4, 5, 2, 0, 9, -5, 2]).fill(0xffdd76);
	pin.poly([0, -2.5, 4, 2, 0, 7, -4, 2]).fill(0x075344);
	pin.poly([0, -2.5, 4, 2, 0, 4, -4, 2]).fill(0x1cdb96);
	pin.poly([0, -2.5, 0, 1, -4, 2]).fill(0xbbffdf);
	return clasp;
}

/** An open laurel behind the crowned toad, legible even when the clasp is only eight pixels wide. */
function laurel() {
	const leaf = new Graphics({ label: 'Crown Toad · laurel' });
	leaf.circle(0, 12, 45).fill({ color: 0xd98a24, alpha: .24 });
	leaf.circle(0, 12, 44).stroke({ color: 0xffda78, width: 2, alpha: .62 });
	leaf.circle(0, 12, 38).fill({ color: 0xffe28a, alpha: .12 });
	for (const side of [-1, 1]) {
		leaf.moveTo(0, 58).quadraticCurveTo(57 * side, 50, 50 * side, -8)
			.stroke({ color: 0x512615, width: 5 });
		leaf.moveTo(0, 58).quadraticCurveTo(57 * side, 50, 50 * side, -8)
			.stroke({ color: 0xffce6b, width: 2 });
		for (const [x, y, u, v] of [[49, 11, 60, -7], [43, 28, 60, 13], [33, 41, 55, 34], [18, 52, 39, 50]]) {
			leaf.poly([x * side, y, (x + 1) * side, y - 8, u * side, v, (x + 10) * side, y - 1]).fill(0xb77529);
			leaf.poly([x * side, y, (x + 1) * side, y - 8, u * side, v]).fill(0xffe695);
		}
	}
	leaf.poly([-9, 56, 0, 50, 9, 56, 0, 63]).fill(0xffdc72);
	leaf.poly([-5, 56, 0, 53, 5, 56, 0, 60]).fill(0x4cf2be);
	return leaf;
}

/** Crimson-and-gold royal ribbon at the foot of the Crown Toad so sticky persistence reads at a glance. */
function crownPlaque(label: string) {
	const badge = new Container({ label: 'Crown Toad · plaque' });
	const plate = badge.addChild(new Graphics());
	plate.roundRect(-45, -10.5, 90, 21, 5).fill(0x2b0e18).stroke({ color: 0x12070c, width: 3 });
	plate.roundRect(-43.5, -9, 87, 18, 4).stroke({ color: 0xf5c869, width: 1.6 });
	for (const side of [-1, 1]) {
		plate.poly([(38 * side) - 2.5, 0, 38 * side, -2.5, (38 * side) + 2.5, 0, 38 * side, 2.5]).fill(0xffe596);
	}
	const text = badge.addChild(new Text({
		text: label,
		style: {
			fontFamily: 'Plus Jakarta Sans, sans-serif',
			fontWeight: '800',
			fontSize: 12.5,
			letterSpacing: 1.1,
			fill: 0xfff1be,
		},
	}));
	text.anchor.set(0.5);
	const fit = 64 / Math.max(1, text.width);
	if (fit < 1) text.scale.set(fit);
	return badge;
}

/**
 * Hex Toads follow their reel cell. Toads keep their order inside a column under gravity, so the k-th toad of
 * a reel (top to bottom) is the k-th T symbol of that column; the reel's own T art is hidden while a toad
 * container stands in for it.
 */
export class ToadLayer {
	readonly layer = new Container({ label: 'Hex Toads' });
	toads: ToadEntry[] = [];
	constructor(private readonly ctx: PresenterContext) {
		ctx.board.addChild(this.layer);
		// After the normal updates and just before Pixi renders (LOW), so the drawn frame always has toad and cell together.
		ctx.stage.app.ticker.add(() => this.follow(), undefined, UPDATE_PRIORITY.LOW + 1);
	}

	private make(plate: number) {
		const { width: w, height: h } = this.ctx.config.cell;
		const body = new Container({ label: `Hex Toad x${plate}` });
		const tex = this.ctx.reels.textures.get('T');
		const art = new Sprite(tex);
		art.anchor.set(0.5);
		art.scale.set(Math.min(w / Math.max(1, tex.width), h / Math.max(1, tex.height)) * 0.96 * TOAD_SCALE);
		const sign = new Text({ text: `x${plate}`, style: { fontFamily: 'Cinzel Decorative', fontWeight: '700', fontSize: 46, fill: 0xfff1c4,
			stroke: { color: 0x2e1606, width: 6, join: 'round' }, dropShadow: { color: 0x000000, alpha: 0.55, blur: 3, distance: 2, angle: Math.PI / 2 } } });
		sign.anchor.set(0.5);
		sign.position.set((SIGN.x - 0.5) * w * 0.96 * TOAD_SCALE, (SIGN.y - 0.5) * h * 0.96 * TOAD_SCALE + 2);
		const fit = (SIGN.width * w * TOAD_SCALE) / Math.max(1, sign.width);
		if (fit < 1) sign.scale.set(fit);
		body.addChild(art, sign);
		return { body, sign };
	}

	clear() {
		for (const t of this.toads) t.body?.destroy({ children: true });
		this.toads = [];
		for (const reel of this.ctx.reels.reels) for (const v of reel.views) v.art.visible = true;
	}

	private place(toad: Position & { plate: number }, landing: boolean) {
		const { body, sign } = this.make(toad.plate);
		const entry = { reel: toad.reel, order: toad.row, plate: toad.plate, body, sign, landing, pinned: false };
		const to = cellCenter(this.ctx, toad);
		body.position.set(to.x, to.y);
		this.toads.push(entry);
		this.layer.addChild(body);
		return { entry, to };
	}

	/** Keep the sticky Crown Toad pinned above the moving strip during a new reveal while clearing other toads. */
	retainCrown(toad: Position & { plate: number }, label = 'CROWN') {
		let kept: ToadEntry | null = null;
		for (const t of this.toads) {
			if (!kept && t.crown && t.body && !t.body.destroyed) kept = t;
			else t.body?.destroy({ children: true });
		}
		this.toads = [];
		for (const reel of this.ctx.reels.reels) for (const v of reel.views) v.art.visible = true;
		if (kept?.body) {
			kept.reel = toad.reel;
			kept.order = toad.row;
			kept.plate = toad.plate;
			kept.landing = false;
			kept.pinned = true;
			const to = cellCenter(this.ctx, toad);
			kept.body.position.set(to.x, to.y);
			this.toads.push(kept);
		} else {
			const { entry } = this.place(toad, false);
			entry.pinned = true;
			void this.crown(toad, false, label);
		}
	}

	/** A held Crown Toad is reattached (or unpinned if retained across reveal) with its existing plate. */
	hold(toad: Position & { plate: number }) {
		const existing = this.at(toad);
		if (existing) {
			existing.pinned = false;
			this.follow();
			return;
		}
		this.place(toad, false);
		this.follow();
	}

	async crown(position: Position, animate: boolean, label = 'CROWN') {
		const entry = this.at(position);
		if (!entry?.body || !entry.sign || entry.crown) return;
		const ctx = this.ctx;
		const pin = entry.body.addChild(crownPin());
		entry.crown = pin;
		const unit = ctx.config.cell.width / 128;
		const pinScale = unit * 1.12;
		const wreath = entry.body.addChildAt(laurel(), 0);
		wreath.scale.set(unit);
		const plaque = entry.body.addChild(crownPlaque(label));
		plaque.position.set(0, 51 * unit);
		plaque.scale.set(unit);
		const y = entry.sign.y;
		pin.position.set(-51.5 * unit, y);
		pin.scale.set(pinScale);
		if (!animate || quiet(ctx)) return;
		const gleam = pin.addChild(new Graphics());
		gleam.star(0, 0, 4, 6, 1.4).fill(0xfffde0);
		gleam.alpha = pin.alpha = 0;
		wreath.alpha = plaque.alpha = 0;
		let seated = false;
		const seat = () => {
			seated = true;
			pin.alpha = wreath.alpha = plaque.alpha = 1;
			wreath.scale.set(unit);
			plaque.scale.set(unit);
			pin.y = y;
			pin.scale.set(pinScale);
			gleam.alpha = 0;
		};
		try {
			await tween(ctx.clock, {}, {}, { duration: 450, signal: ctx.presentationSignal, onUpdate: p => {
				if (pin.destroyed || seated) return;
				if (quiet(ctx)) return seat();
				const fall = Math.min(1, p / .48);
				const shine = Math.max(0, (p - .48) / .52);
				const unfurl = 1 - (1 - Math.max(0, p - .12) / .88) ** 3;
				wreath.scale.set(unit * (.52 + .48 * unfurl), unit);
				wreath.alpha = unfurl;
				plaque.alpha = unfurl;
				plaque.scale.set(unit * (.82 + .18 * unfurl), unit);
				pin.alpha = Math.min(1, fall * 3);
				pin.y = y - unit * 9 * (1 - fall * fall);
				pin.scale.set(pinScale * (.7 + .3 * fall));
				gleam.position.set(9 * shine - 4.5, 3 - 6 * shine);
				gleam.alpha = Math.sin(Math.PI * shine);
			} });
		} finally {
			if (!pin.destroyed) {
				seat();
				gleam.destroy();
			}
		}
	}

	async drop(toad: Position & { plate: number }) {
		const ctx = this.ctx;
		const { entry, to } = this.place(toad, !quiet(ctx));
		if (!entry.landing) return;
		const { body, sign } = entry;
		const h = ctx.config.cell.height;
		const side = to.x < ctx.reels.boardWidth / 2 ? 1 : -1;
		const origin = { x: to.x + side * h * .95, y: Math.max(.48 * h, to.y - 2.3 * h) };
		const fit = sign.scale.x;
		body.alpha = 0;
		const layer = this.layer.addChild(new Container({ label: 'Lily splash' }));
		const book = await flipbook('X5_splash');
		const splash = book && frame(layer, book, h * 1.32);
		splash?.position.set(to.x, to.y + h * .35);
		let landed = false;
		try {
			await magic(ctx, layer, 945, ms => {
				const p = Math.min(1, ms / 495);
				const age = ms - 495;
				body.alpha = Math.min(1, p * 4);
				body.position.copyFrom(arcFlight(origin, to, p, Math.min(origin.y * .38, h * .81)));
				body.rotation = side * .18 * Math.sin(p * Math.PI);
				if (age < 0) return;
				if (!landed) {
					landed = true;
					const rate = ctx.sound.rate;
					try {
						ctx.sound.rate = rate * plateRate(toad.plate);
						ctx.sound.play('toad_land');
					} finally { ctx.sound.rate = rate; }
				}
				const bounce = Math.cos(age / 43) * Math.exp(-age / 110);
				body.scale.set(1 + .14 * bounce, 1 - .21 * bounce);
				body.y += h * .084 * bounce;
				sign.scale.set(fit * (1 - .16 * Math.sin(age / 36) * Math.exp(-age / 135)));
				if (splash && book) {
					splash.visible = true;
					splash.texture = book.frames[Math.floor(age / 450 * (book.frames.length - 1))];
				}
			});
		} finally {
			body.position.copyFrom(to);
			body.alpha = 1;
			body.rotation = 0;
			body.scale.set(1);
			sign.scale.set(fit);
			entry.landing = false;
		}
	}

	/** Every frame: attached toads stand on their column's T cells (order-preserving), the reel's T art hides. */
	private follow() {
		if (!this.toads.length) return;
		const reels = this.ctx.reels;
		const { width: w, height: h } = this.ctx.config.cell;
		const rows = visibleRows(this.ctx);
		reels.reels.forEach((reel, r) => {
			const list = this.toads.filter((t) => t.reel === r).sort((a, b) => a.order - b.order);
			if (list.some((t) => t.pinned)) {
				for (const v of reel.views) {
					const row = Math.round((v.y + reel.mover.y) / h) + 1;
					v.art.visible = !(v.id === 'T' && list.some((t) => t.order === row));
				}
				for (const t of list) {
					if (t.body && t.pinned && t.body.parent === this.layer) {
						const to = cellCenter(this.ctx, { reel: t.reel, row: t.order });
						t.body.position.set(to.x, to.y);
					}
				}
				return;
			}
			const tViews = reel.views
				.filter((v) => v.id === 'T' && v.y + reel.mover.y > -h * 0.6 && v.y + reel.mover.y < h * (rows - 0.4))
				.sort((a, b) => a.y - b.y);
			const matched = tViews.length === list.length && list.length > 0;
			for (const v of reel.views) v.art.visible = !(matched && tViews.includes(v));
			if (!matched) return;
			tViews.forEach((v, i) => {
				const t = list[i];
				const y = v.y + reel.mover.y;
				t.order = Math.round(y / h) + 1;
				if (t.body && !t.landing && t.body.parent === this.layer) t.body.position.set(reel.x + w / 2, y + h / 2);
			});
		});
	}

	/** The attached toad currently at an SDK position (book positions after the last tumble). */
	at(p: Position) {
		return this.toads.find((t) => t.reel === p.reel && t.order === p.row && t.body) ?? null;
	}

	/** Detach a toad from its cell into stage space (the T cell stays hidden: the toad has left it). */
	detach(t: ToadEntry) {
		const body = t.body;
		if (!body) return null;
		const g = body.getGlobalPosition();
		const s = this.ctx.stage.boardRoot.scale.x;
		this.ctx.stage.effectsLayer.addChild(body);
		body.position.set(g.x, g.y);
		body.scale.set(s);
		return body;
	}
}

export const toadsOf = (ctx: PresenterContext) => fxOf(ctx)?.toads;
/** Global (stage/CSS px) position of a toad's sign. */
export function signGlobal(t: ToadEntry) {
	return t.sign ? t.sign.getGlobalPosition() : null;
}

// ---------------------------------------------------------------------------------------------- decorate
// Big-win tier escalation. Shower rates per tier follow the art team's G2_bigwin_burst.json tierBeats
// (bronze 15 coins/3 toads, silver 20/4, gold 27/5, rainbow 37/7 per beat), spread over each beat as a
// continuous rain; Max Win doubles the top tier.
const SHOWER: Record<string, { coins: number; toads: number }> = {
	big: { coins: 15, toads: 3 }, mega: { coins: 20, toads: 4 }, epic: { coins: 27, toads: 5 }, croakmancer: { coins: 37, toads: 7 },
	max: { coins: 60, toads: 12 },
};
const COUNTER_REGISTER = { big: 0, mega: 2, epic: 4, croakmancer: 7, max: 12 } as const;
/** Falling coins and toads in front of the celebration shade and behind the banner. */
class Shower {
	readonly root = new Container({ label: 'Coin and toad shower' });
	private drops: { sprite: Sprite; vx: number; vy: number; spin: number; life: number; radius: number; coin: boolean }[] = [];
	private rate = { coins: 0, toads: 0 };
	private carry = { coins: 0, toads: 0 };
	private textures: { coin: Texture | null; toad: Texture | null } = { coin: null, toad: null };

	constructor(private readonly ctx: PresenterContext) {
		this.root.eventMode = 'none';
		void load('branding/G2_bigwin_particle_coin.png').then((t) => (this.textures.coin = t));
		void load('branding/G2_bigwin_particle_toad.png').then((t) => (this.textures.toad = t));
		ctx.stage.app.ticker.add((t) => this.step(t.deltaMS * ctx.clock.speed));
	}

	/** Drops per second for the current tier beat (0 stops the rain; drops in flight finish their fall). */
	set(beat: { coins: number; toads: number } | null, beatMs = 1000) {
		this.rate = beat ? { coins: beat.coins * 1000 / beatMs * 1.6, toads: beat.toads * 1000 / beatMs * 1.6 } : { coins: 0, toads: 0 };
	}

	/** Cast two fans from the metal end caps. Keep the middle clear for the figures. */
	burst(beat: { coins: number; toads: number }) {
		const { width, height } = this.ctx.stage.layout;
		const offset = Math.min(.94 * width, 1.16 * height, 1050) * .29;
		const count = beat.coins + beat.toads;
		for (let i = 0; i < count; i++) {
			const side = i % 2 ? -1 : 1;
			const angle = .06 + (i / count) * 1.19;
			const speed = .56 + Math.random() * .42;
			this.add(i < beat.coins ? 'coin' : 'toad', width / 2 + side * offset, height * .46,
				side * Math.sin(angle) * speed, -Math.cos(angle) * speed);
		}
	}

	private add(kind: 'coin' | 'toad', x: number, y: number, vx: number, vy: number) {
		const texture = this.textures[kind];
		if (!texture || this.drops.length > 260) return;
		const { width, height } = this.ctx.stage.layout;
		const s = Math.min(width / 1920, height / 1080) * (height > width ? 1.6 : 1);
		const sprite = new Sprite(texture);
		sprite.anchor.set(.5);
		sprite.scale.set((kind === 'coin' ? .9 + Math.random() * .8 : 1 + Math.random() * .5) * Math.max(.45, s) * 1.2);
		sprite.position.set(x, y);
		sprite.rotation = Math.random() * Math.PI * 2;
		this.root.addChild(sprite);
		this.drops.push({ sprite, vx, vy, spin: (Math.random() - .5) * .006, life: 0,
			radius: sprite.scale.x, coin: kind === 'coin' });
	}

	private step(dt: number) {
		if (!this.drops.length && !this.rate.coins && !this.rate.toads) return;
		if (reducedMotion()) return this.clear();
		const { width, height } = this.ctx.stage.layout;
		const scale = Math.max(.5, Math.min(width / 1920, height / 1080) * (height > width ? 1.6 : 1));
		for (const kind of ['coins', 'toads'] as const) {
			this.carry[kind] += this.rate[kind] * dt / 1000;
			while (this.carry[kind] >= 1) {
				this.carry[kind] -= 1;
				this.add(kind === 'coins' ? 'coin' : 'toad', Math.random() * width, -40, (Math.random() - .5) * .08, .25 + Math.random() * .25);
			}
		}
		const gravity = .0011 * scale;
		for (let i = this.drops.length - 1; i >= 0; i--) {
			const d = this.drops[i];
			d.life += dt;
			d.vy += gravity * dt;
			d.sprite.x += d.vx * dt * scale;
			d.sprite.y += d.vy * dt * scale;
			d.sprite.rotation += d.spin * dt;
			if (d.coin) {
				const face = Math.abs(Math.cos(d.life * .009 + d.sprite.rotation));
				d.sprite.scale.x = d.radius * (.18 + .82 * face);
				d.sprite.alpha = .70 + .30 * face;
			}
			if (d.sprite.y > height + 60 || d.life > 4000) {
				d.sprite.destroy();
				this.drops.splice(i, 1);
			}
		}
	}

	clear() {
		this.rate = { coins: 0, toads: 0 };
		this.carry = { coins: 0, toads: 0 };
		for (const d of this.drops) d.sprite.destroy();
		this.drops = [];
	}
}

/** Nice win: short twinkles on the winning cells (no banner). Global coordinates match the effects layer. */
export async function cellSparkle(ctx: PresenterContext, positions: Position[]) {
	if (ctx.instant || !positions.length) return;
	const texture = await load('vfx/particles/stars_glow_add.png');
	if (!texture) return;
	ctx.sound.play('cell_sparkle');
	const cell = ctx.config.cell.width * ctx.stage.boardRoot.scale.x;
	const seen = new Set<string>();
	const jobs = positions.filter((p) => !seen.has(`${p.reel}:${p.row}`) && seen.add(`${p.reel}:${p.row}`)).slice(0, 16).map(async (pos, i) => {
		const centre = ctx.stage.effectsLayer.toLocal(ctx.reels.toGlobal(ctx.reels.cellCenter(pos)));
		const star = new Sprite(texture);
		star.anchor.set(.5);
		star.blendMode = 'add';
		star.tint = i % 2 ? 0xfff1c4 : 0xffd27a;
		star.position.set(centre.x + (Math.random() - .5) * cell * .4, centre.y + (Math.random() - .5) * cell * .4);
		star.scale.set(0);
		ctx.stage.effectsLayer.addChild(star);
		const size = cell / texture.width * (reducedMotion() ? .7 : 1.1);
		try {
			await wait(ctx.clock, i * 45);
			if (reducedMotion()) {
				star.scale.set(size);
				await wait(ctx.clock, 420);
			} else {
				await tween(ctx.clock, star, { rotation: .9 }, { duration: 260, onUpdate: (p) => star.scale.set(size * backOut(2)(p)) });
				await tween(ctx.clock, star, { rotation: 1.6, alpha: 0 }, { duration: 420, onUpdate: () => star.scale.set(star.scale.x * .985) });
			}
		} finally {
			star.destroy();
		}
	});
	await Promise.all(jobs);
}

/** Near miss: the three Hexbooks sag and grey out for the held beat, then recover. */
export async function deflateBooks(ctx: PresenterContext, positions: Position[], ms: number) {
	const views = positions.flatMap((p) => {
		const view = ctx.reels.view(p);
		return view ? [{ art: view.art, sx: view.art.scale.x, sy: view.art.scale.y, y: view.art.y, tint: view.art.tint }] : [];
	});
	const motion = !reducedMotion();
	const box = { p: 0 };
	try {
		await tween(ctx.clock, box, { p: 1 }, { duration: ms * .45, ease: quadIn, onUpdate: () => {
			for (const v of views) {
				if (motion) {
					v.art.scale.set(v.sx * (1 + .04 * box.p), v.sy * (1 - .16 * box.p));
					v.art.y = v.y + v.art.height * .08 * box.p;
				}
				v.art.tint = mix(0xffffff, 0x8f88a6, box.p);
			}
		} });
		await wait(ctx.clock, ms * .3);
		await tween(ctx.clock, box, { p: 0 }, { duration: ms * .25, onUpdate: () => {
			for (const v of views) {
				if (motion) {
					v.art.scale.set(v.sx * (1 + .04 * box.p), v.sy * (1 - .16 * box.p));
					v.art.y = v.y + v.art.height * .08 * box.p;
				}
				v.art.tint = mix(0xffffff, 0x8f88a6, box.p);
			}
		} });
	} finally {
		for (const v of views) {
			v.art.scale.set(v.sx, v.sy);
			v.art.y = v.y;
			v.art.tint = v.tint;
		}
	}
}

let sealImage: HTMLImageElement | undefined;
/** Start decoding the seal when a recorded round reports a pending Hex Hour. */
export function warmRoyalSeal() {
	if (sealImage || typeof Image === 'undefined') return;
	const image = new Image();
	sealImage = image;
	image.src = asset(ROYAL_SEAL_ART);
	void image.decode().catch(() => { sealImage = undefined; });
}

/** Title-owned layers around the shared reels and celebration. */
export function decorate(ctx: PresenterContext) {
	const { stage, reels, celebration } = ctx;
	contexts.set(ctx.view, ctx);
	layouts.set(ctx, new Map([[ctx.config.game.board.rows[0], reels]]));
	stage.app.renderer.background.alpha = 0;
	stage.backgroundLayer.visible = false;
	stage.ambientLayer.visible = false;
	let previous = stage.layout;
	stage.onLayout((layout) => {
		placeBoard(ctx, layout);
		// Pixi's resize tick may have painted the old reel coordinates before
		// ResizeObserver moved the HTML frame. Present both in the same paint.
		if (layout.width !== previous.width || layout.height !== previous.height) {
			previous = layout;
			stage.app.resize();
		}
	});

	// Each symbol view still gets the shared win/landing animation, with its own authored glow.
	const glows = new Map<string, Texture>();
	for (const id of symbolIds) void load(`symbols/${id}_glow.png`).then((texture) => { if (texture) glows.set(id, texture); });
	stage.app.ticker.add(() => {
		for (const reel of ctx.reels.reels) for (const view of reel.views) {
			const texture = glows.get(view.id);
			if (texture && view.glow.texture !== texture) view.glow.texture = texture;
		}
	});

	// Shared win/tumble bursts: fewer, calmer particles so every symbol win does not fill the board with debris.
	const burst = ctx.particles.burst.bind(ctx.particles);
	ctx.particles.burst = (x, y, count = 40, power = 0.6) => burst(x, y, Math.max(3, Math.round(count * 0.4)), power * 0.8);

	// Spell effects and Hex Toads render above the reels but below the celebration.
	const layer = new Container({ label: 'Spell effects' });
	ctx.board.addChild(layer);
	fxs.set(ctx, { layer, toads: new ToadLayer(ctx) });


	// Pixi retains its hit area, clock, counter, tier order, rays and skip handling. Composite
	// the medal and its type together in the HUD, clear of the particle and ray layers.
	const shower = new Shower(ctx);
	celebration.addChildAt(shower.root, 1);
	celebration.title.renderable = celebration.amount.renderable = false;
	const play = celebration.play.bind(celebration);
	celebration.play = async (segments, target, format, hooks) => {
		const s = courtOf(ctx.view);
		let cheering = false;
		let register = 0;
		let beat = 0;
		let lastClick = -Infinity;
		const fade = () => {
			if (s.tribute) s.tribute.alpha = celebration.alpha;
		};
		const showTier = (tier: typeof segments[number]['tier'], skipped = false) => {
			const still = Boolean(skipped || tier.reducedMotion || reducedMotion());
			s.tribute = { id: tier.id, title: tier.label, amount: celebration.amount.text,
				landed: false, alpha: celebration.alpha, still };
			if (still) return shower.clear();
			const drops = SHOWER[tier.id] ?? SHOWER.big;
			shower.burst({ coins: Math.round(drops.coins * .6), toads: Math.round(drops.toads * .6) });
			shower.set(drops, Math.max(900, tier.durationMs));
		};
		const wrapped: typeof hooks = {
			...hooks,
			onTierEnter: (tier, i, n) => {
				hooks?.onTierEnter?.(tier, i, n);
				register = COUNTER_REGISTER[tier.id as keyof typeof COUNTER_REGISTER] ?? 0;
				beat = 0;
				showTier(tier);
				if (tier.id === 'max') {
					ctx.sound.play('royal_max_impact');
				}
				if ((tier.id === 'croakmancer' || tier.id === 'max') && !cheering) {
					cheering = true;
					s.croakus = { pose: 'cheer', key: s.key() };
				}
			},
			onSilence: (tier) => {
				hooks?.onSilence?.(tier);
				shower.set(null);
			},
			onTick: (v) => {
				hooks?.onTick?.(v);
				const now = performance.now();
				if (now - lastClick < 95) return;
				lastClick = now;
				const rate = ctx.sound.rate;
				const variation = [0, .35, -.2][beat++ % 3] ?? 0;
				try {
					ctx.sound.rate = rate * 2 ** ((register + variation) / 12);
					ctx.sound.play('bigwin_tick');
				} finally { ctx.sound.rate = rate; }
			},
			onSkip: (tier) => {
				hooks?.onSkip?.(tier);
				showTier(tier, true);
			},
			onLand: (tier) => {
				hooks?.onLand?.(tier);
				if (s.tribute) s.tribute.landed = true;
				shower.set(null);
			},
		};
		// The shared formatter shows every API digit it needs; snap the running roll-up to cents
		// (10,000 API units) so it never flashes sub-cent decimals. The final value is untouched.
		const rolled = (v: number) => {
			const text = format(v >= target ? target : Math.round(v / 10_000) * 10_000);
			if (s.tribute) s.tribute.amount = text;
			return text;
		};
		stage.app.ticker.add(fade);
		try {
			await play(segments, target, rolled, wrapped);
		} finally {
			stage.app.ticker.remove(fade);
			s.tribute = null;
			shower.clear();
			if (cheering) s.croakus = { pose: 'idle', key: s.key() };
		}
	};
}
