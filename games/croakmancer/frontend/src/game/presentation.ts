/**
 * Croakmancer Pixi presentation: board aperture, board resizing, Hex Toads (toad + multiplier sign as one
 * container), spell effect flipbooks and the celebration plate. Values shown come from book events only.
 */
import { Assets, Container, NineSliceSprite, Rectangle, Sprite, Text, Texture, UPDATE_PRIORITY } from 'pixi.js';
import { backOut, cubicBezier, quadIn, tween, wait } from 'studio-slot-animation';
import type { Position } from 'studio-slot-core';
import type { PresenterContext } from 'studio-slot-game';
import { computeLayout, ReelSet, type Layout, type LayoutInput, type SymbolView } from 'studio-slot-pixi';
import { GAME } from '../generated/game';
import { courtOf, reducedMotion } from './court.svelte';
import { ROYAL_SEAL_ART } from './hexbook';
import { M } from './rules';

export const asset = (name: string) => `./assets/${name}${/^symbols\/H[1-5](?:_glow)?\.png$/.test(name) ? '?v=original-portraits' : ''}`;
export const symbolIds = ['H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'L5', 'S', 'T'];
export const winMetal: Record<string, string> = { big: 'bronze', mega: 'silver', epic: 'gold', croakmancer: 'rainbow' };
export const buyCards = {
	bribe: { art: 'buy_cards/B1_bribe_the_king.png', label: 'bribeCard', detail: 'bribeDetail', backdrop: true },
	backfire: { art: 'buy_cards/B2_royal_backfire.png', label: 'backfireCard', detail: 'backfireDetail', backdrop: true },
	decree: { art: 'buy_cards/B3_royal_decree.webp', label: 'decreeCard', detail: 'decreeDetail', backdrop: true },
	toadpocalypse: { art: 'buy_cards/B4_toadpocalypse_now.webp', label: 'toadpocalypseCard', detail: 'toadpocalypseDetail', backdrop: true },
	ante: { art: 'symbols/H1.png', label: 'anteCard', detail: 'anteDetail', backdrop: false },
} as const;
export type BuyMode = keyof typeof buyCards;
export const buyModes = Object.keys(buyCards) as BuyMode[];

/** A legacy response without a mode listing falls back to the title config and session max-bet check. */
export function isBonusOffered(mode: BuyMode, offers: readonly { mode: string }[], disabled: boolean) {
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
	const dockHeight = portrait ? 112 : stacked ? 104 : Math.min(92, Math.max(78, Math.round(height * .084)));
	const dockTop = height - 10 - dockHeight;
	// Keep the bottom edge fixed and reserve space for the portrait meters.
	const gap = portrait ? (bonus ? 104 : 94) : 9;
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
		dock: { x: x - frameInset, top: dockTop, width: w + 2 * frameInset, height: dockHeight, stacked },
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

/** Fireball: one bolt from the spell slot to every burned cell; the cells scorch, the book's tumble removes them. */
export async function fireballs(ctx: PresenterContext, positions: Position[]) {
	const fx = fxOf(ctx);
	if (!fx || ctx.instant) return;
	const cell = ctx.config.cell.width;
	const origin = { x: ctx.reels.boardWidth / 2, y: -cell * 1.4 };
	ctx.sound.play('spell_fire');
	const cells = positions.filter((p) => inBoard(ctx, p));
	await Promise.all(cells.map(async (p, i) => {
		await wait(ctx.clock, i * 55);
		const to = cellCenter(ctx, p);
		const book = await flipbook('X1_fireball');
		if (!book) return;
		const bolt = new Sprite(book.frames[8]);
		bolt.anchor.set(book.pivot.x, book.pivot.y);
		bolt.scale.set((cell * 1.25) / book.size);
		bolt.rotation = Math.atan2(to.y - origin.y, to.x - origin.x);
		bolt.position.set(origin.x, origin.y);
		fx.layer.addChild(bolt);
		const box = { t: 0 };
		await tween(ctx.clock, box, { t: 1 }, { duration: 340, ease: quadIn, onUpdate: () => {
			bolt.position.set(origin.x + (to.x - origin.x) * box.t, origin.y + (to.y - origin.y) * box.t);
			bolt.texture = book.frames[8 + (Math.floor(box.t * 14) % 14)];
		} });
		bolt.destroy();
		const view = ctx.reels.view(p);
		if (view) {
			view.art.tint = 0xff9a4a;
			const s = ctx.stage.boardToStage(to.x + ctx.reels.x, to.y + ctx.reels.y);
			ctx.particles.burst(s.x, s.y, 10, 0.35);
			void tween(ctx.clock, { v: 0 }, { v: 1 }, { duration: 260, onUpdate: (k) => { view.art.tint = mix(0xff9a4a, 0x2a1408, k); } });
		}
	}));
	await wait(ctx.clock, 260);
}

/** Transmute: the X2 wave sweeps the board; each changed cell flips to the book's premium as the wave passes. */
export async function transmuteWave(ctx: PresenterContext, positions: Position[], replace: (p: Position) => void) {
	const fx = fxOf(ctx);
	if (!fx || ctx.instant) { positions.forEach(replace); return; }
	const book = await flipbook('X2_transmute_wave');
	const w = ctx.reels.boardWidth, h = ctx.reels.boardHeight;
	const cellW = ctx.config.cell.width;
	ctx.sound.play('spell_transmute');
	let sprite: Sprite | null = null;
	if (book) {
		sprite = new Sprite(book.frames[0]);
		sprite.anchor.set(book.pivot.x, book.pivot.y);
		sprite.scale.set((h * 1.15) / book.size);
		sprite.position.set(cellW * 0.25, h / 2);
		fx.layer.addChild(sprite);
	}
	const pending = new Set(positions.filter((p) => inBoard(ctx, p)));
	// The wave stays inside the board opening (the effect layer is not masked).
	const box = { x: cellW * 0.25 };
	await tween(ctx.clock, box, { x: w - cellW * 0.25 }, { duration: 900, ease: (t) => t, onUpdate: (k) => {
		if (sprite && book) { sprite.x = box.x; sprite.texture = book.frames[Math.floor(k * (book.frames.length - 1))]; }
		for (const p of [...pending]) {
			if (cellCenter(ctx, p).x > box.x + cellW * 0.3) continue;
			pending.delete(p);
			replace(p);
			const view = ctx.reels.view(p);
			if (view) void pop(ctx, view);
		}
	} });
	for (const p of pending) replace(p);
	sprite?.destroy();
}

async function pop(ctx: PresenterContext, view: SymbolView) {
	const base = view.art.scale.x;
	view.glow.alpha = 0.9;
	await tween(ctx.clock, view.art.scale, { x: base * 1.22, y: base * 1.22 }, { duration: 120 });
	await tween(ctx.clock, view.art.scale, { x: base, y: base }, { duration: 300, ease: backOut(2.2) });
	await tween(ctx.clock, view.glow, { alpha: 0 }, { duration: 300 });
}

/** Dud: a smoke ring over the board centre. */
export async function dudPuff(ctx: PresenterContext) {
	const fx = fxOf(ctx);
	if (!fx) return;
	const cell = ctx.config.cell.width;
	await playFlipbook(ctx, fx.layer, 'X3_smoke_ring', ctx.reels.boardWidth / 2, ctx.reels.boardHeight / 2, { size: cell * 3, alpha: 0.95 });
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
	landing: boolean;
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
		const entry = { reel: toad.reel, order: toad.row, plate: toad.plate, body, sign, landing };
		const to = cellCenter(this.ctx, toad);
		body.position.set(to.x, to.y);
		this.toads.push(entry);
		this.layer.addChild(body);
		return { entry, to };
	}

	/** A held Crown Toad is reattached after a reveal, with its existing plate and no new landing. */
	hold(toad: Position & { plate: number }) {
		if (this.at(toad)) return;
		this.place(toad, false);
		this.follow();
	}

	/** Toad Storm landing: drop from above the board onto its cell, squash, splash, sign pops in. */
	async drop(toad: Position & { plate: number }) {
		const { entry, to } = this.place(toad, !this.ctx.instant);
		if (this.ctx.instant) return;
		const { body, sign } = entry;
		const h = this.ctx.config.cell.height;
		body.position.set(to.x, to.y - h * 2.4 - toad.row * h * 0.35);
		body.alpha = 0;
		const signScale = sign.scale.x;
		sign.scale.set(0.01);
		await Promise.all([
			tween(this.ctx.clock, body, { alpha: 1 }, { duration: 120 }),
			tween(this.ctx.clock, body, { y: to.y }, { duration: 330, ease: quadIn }),
		]);
		this.ctx.sound.play('toad_land');
		const fx = fxOf(this.ctx);
		if (fx) void playFlipbook(this.ctx, fx.layer, 'X5_splash', to.x, to.y + h * 0.36, { size: h * 1.2, alpha: 0.85 });
		body.scale.set(1.12, 0.84);
		await tween(this.ctx.clock, body.scale, { x: 1, y: 1 }, { duration: 260, ease: backOut(2.4) });
		await tween(this.ctx.clock, sign.scale, { x: signScale, y: signScale }, { duration: 260, ease: backOut(2.6) });
		entry.landing = false;
	}

	/** Every frame: attached toads stand on their column's T cells (order-preserving), the reel's T art hides. */
	private follow() {
		if (!this.toads.length) return;
		const reels = this.ctx.reels;
		const { width: w, height: h } = this.ctx.config.cell;
		const rows = visibleRows(this.ctx);
		reels.reels.forEach((reel, r) => {
			const tViews = reel.views
				.filter((v) => v.id === 'T' && v.y + reel.mover.y > -h * 0.6 && v.y + reel.mover.y < h * (rows - 0.4))
				.sort((a, b) => a.y - b.y);
			const list = this.toads.filter((t) => t.reel === r).sort((a, b) => a.order - b.order);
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
/** Plate art per tier (G2 nine-slices at 2x: insets 112/56/112/50 on a 256 px tile, authored for a 4:1 banner). */
const PLATE = { left: 112, top: 56, right: 112, bottom: 50, tile: 256 };
const plateTint: Record<string, number> = { max: 0xffc8a0 };
/** The Max Win plate lands larger than every tier plate. */
const plateSize = (id: string) => (id === 'max' ? 1.16 : 1);
const glowTint: Record<string, number> = { big: 0xffb46a, mega: 0xd8e4ff, epic: 0xffe08a, croakmancer: 0x9dffb8, max: 0xff6a3c };

/** Falling coins and toads in front of the celebration shade and behind the banner. */
class Shower {
	readonly root = new Container({ label: 'Coin and toad shower' });
	private drops: { sprite: Sprite; vx: number; vy: number; spin: number; life: number }[] = [];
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

	/** One burst out of the banner centre at a tier slam. */
	burst(x: number, y: number, beat: { coins: number; toads: number }) {
		for (let i = 0; i < beat.coins + beat.toads; i++) {
			const a = -Math.PI / 2 + (Math.random() - .5) * Math.PI * 1.1;
			const v = .55 + Math.random() * .7;
			this.add(i < beat.coins ? 'coin' : 'toad', x + (Math.random() - .5) * 120, y, Math.cos(a) * v, Math.sin(a) * v);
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
		this.drops.push({ sprite, vx, vy, spin: (Math.random() - .5) * .012, life: 0 });
	}

	private step(dt: number) {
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
			if (d.sprite.y > height + 60 || d.life > 4000) {
				d.sprite.destroy();
				this.drops.splice(i, 1);
			}
		}
	}

	clear() {
		this.rate = { coins: 0, toads: 0 };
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
	stage.onLayout((layout) => placeBoard(ctx, layout));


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


	// Shared WinCelebration owns fade, tap-skip, counter and payout text. The title adds the tier plate
	// (G2 nine-slice at its authored 4:1 aspect, with an additive glow behind it), a coin and toad shower,
	// the plate slam per tier crossing and Croakus' reaction.
	// One plate pair (face + additive glow) per metal, built once its textures have loaded.
	const slice = { leftWidth: PLATE.left, rightWidth: PLATE.right, topHeight: PLATE.top, bottomHeight: PLATE.bottom };
	const shower = new Shower(ctx);
	const plates = new Container({ label: 'Tier plates' });
	plates.eventMode = 'none';
	celebration.addChildAt(shower.root, 1);
	celebration.addChildAt(plates, 2);
	type Pair = { face: NineSliceSprite; glow: NineSliceSprite };
	let plateScale = 1;
	let placeAt = { width: 1920, height: 1080 };
	const place = (pair: Pair) => {
		const { width, height } = placeAt;
		const w = Math.min(980, width * .94);
		plateScale = w / 4.2 / PLATE.tile;
		for (const view of [pair.glow, pair.face]) {
			view.width = w / plateScale;
			view.height = PLATE.tile;
			view.pivot.set(view.width / 2, view.height / 2);
			view.scale.set(plateScale);
			view.position.set(width / 2, height * .4);
		}
	};
	const pairs = new Map<string, Promise<Pair | null>>();
	const built: Pair[] = [];
	const art = (id: string) => {
		const metal = winMetal[id] ?? 'gold';
		let p = pairs.get(metal);
		if (!p) {
			p = Promise.all([load(`branding/G2_bigwin_${metal}_9slice.png`), load(`branding/G2_bigwin_${metal}_9slice_glow.png`)]).then(([face, halo]) => {
				if (!face || !halo) return null;
				const pair = { face: new NineSliceSprite({ texture: face, ...slice }), glow: new NineSliceSprite({ texture: halo, ...slice }) };
				pair.glow.blendMode = 'add';
				for (const view of [pair.glow, pair.face]) {
					view.visible = false;
					plates.addChild(view);
				}
				place(pair);
				built.push(pair);
				return pair;
			});
			pairs.set(metal, p);
		}
		return p;
	};
	stage.onLayout(({ width, height }) => {
		placeAt = { width, height };
		built.forEach(place);
	});
	let shown: Pair | null = null;
	const play = celebration.play.bind(celebration);
	celebration.play = async (segments, target, format, hooks) => {
		const s = courtOf(ctx.view);
		let cheering = false;
		let register = 0;
		let beat = 0;
		let lastClick = -Infinity;
		let pulse: Promise<void> | null = null;
		const showTier = async (id: string) => {
			const pair = await art(id);
			for (const other of built) other.face.visible = other.glow.visible = false;
			shown = pair;
			if (!pair) return;
			pair.face.tint = plateTint[id] ?? 0xffffff;
			pair.glow.tint = glowTint[id] ?? 0xffffff;
			for (const view of [pair.face, pair.glow]) view.scale.set(plateScale * plateSize(id));
			pair.face.visible = pair.glow.visible = true;
		};
		const slam = async (id: string, durationMs: number) => {
			const beat = SHOWER[id] ?? SHOWER.big;
			const pair = await art(id);
			if (reducedMotion() || !pair) return;
			// Plate slam: punch past the resting scale and settle (backOut overshoot) on the crossing frame.
			const size = plateScale * plateSize(id);
			for (const view of [pair.face, pair.glow]) {
				view.scale.set(size * 1.22);
				void tween(ctx.clock, view.scale, { x: size, y: size }, { duration: 420, ease: backOut(2.4) });
			}
			pair.glow.alpha = 1;
			pulse ??= (async () => {
				while (celebration.visible && shown) {
					const glow = shown.glow;
					await tween(ctx.clock, glow, { alpha: glow.alpha > .7 ? .45 : 1 }, { duration: 520 });
				}
			})();
			shower.burst(pair.face.x, pair.face.y, { coins: Math.round(beat.coins * .6), toads: Math.round(beat.toads * .6) });
			shower.set(beat, Math.max(900, durationMs));
		};
		const wrapped: typeof hooks = {
			...hooks,
			onTierEnter: (tier, i, n) => {
				hooks?.onTierEnter?.(tier, i, n);
				register = COUNTER_REGISTER[tier.id as keyof typeof COUNTER_REGISTER] ?? 0;
				beat = 0;
				void showTier(tier.id);
				void slam(tier.id, tier.durationMs);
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
				void showTier(tier.id);
			},
			onLand: (tier) => {
				hooks?.onLand?.(tier);
				shower.set(null);
			},
		};
		// The shared formatter shows every API digit it needs; snap the running roll-up to cents
		// (10,000 API units) so it never flashes sub-cent decimals. The final value is untouched.
		const rolled = (v: number) => format(v >= target ? target : Math.round(v / 10_000) * 10_000);
		try {
			await play(segments, target, rolled, wrapped);
		} finally {
			for (const pair of built) pair.face.visible = pair.glow.visible = false;
			shown = null;
			shower.clear();
			if (cheering) s.croakus = { pose: 'idle', key: s.key() };
		}
	};
}
