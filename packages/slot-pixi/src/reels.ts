/**
 * Reels: continuous spin with motion-blurred textures, server-driven stop with overshoot bounce,
 * per-reel anticipation, slam stop, and win/dim presentation on the final board.
 *
 * Board coordinates follow the SDK: `reveal.board[reel]` contains rows+2 symbols when the math uses
 * padding (index 0 = symbol above the window, last = symbol below). Win positions in winInfo are already
 * shifted by +1 for padding, so `view(reel, row)` takes SDK rows directly.
 */
import { Container, Graphics, type Ticker } from 'pixi.js';
import { backOut, cubicOut, tween, wait, type Clock, type Easing } from 'studio-slot-animation';
import type { BoardSymbol, Position } from 'studio-slot-core';
import { SymbolTextureSet, SymbolView } from './symbols';

export interface ReelSetOptions {
	reels: number;
	rows: number;
	cellWidth: number;
	cellHeight: number;
	gap?: number;
	padding: boolean; // SDK include_padding
	/** Symbols used while spinning (cosmetic only; outcomes always come from the book). */
	filler: string[];
	spinSpeed?: number; // px per ms at speed 1
	stopGap?: number; // ms between reel stops
	anticipationMs?: number;
}

type ReelState = 'idle' | 'spinning' | 'stopping';

export interface ReelLanding {
	stagger: number;
	fall: number;
	settle: number;
	overshoot: number;
	ease: Easing;
	/** Crossfade the authoritative result without moving the reels. */
	dissolve?: number;
}

export interface RefillDrop {
	view: SymbolView;
	reel: number;
	row: number;
	from: number;
}

export interface TumbleMotion {
	clear: number;
	fall: number;
	dissolve?: boolean;
	signal?: AbortSignal;
	/** Opt into continuous symbol views and one synchronized, title-directed fall. */
	refill?: (drops: RefillDrop[]) => Promise<void>;
}

/**
 * Pure Math SDK tumble of one column (`column` = rows+2 entries incl. padding, `gone` = removed rows 1..rows,
 * `incoming` = the tumbleBoard event's newSymbols for this reel, top to bottom). Returns the next column and,
 * per visible row, the row each symbol falls from (<= 0 = entered from above the window).
 */
export function tumbleColumn(column: string[], gone: Set<number>, incoming: string[], padding: boolean, rows: number) {
	if (incoming.length !== gone.size) throw new Error(`tumble removes ${gone.size} symbols but receives ${incoming.length}`);
	const keptRows = Array.from({ length: rows }, (_, i) => i + 1).filter((row) => !gone.has(row));
	// Padded boards (SDK tumble_board): the new strip symbols newSymbols[1..] enter on top of the old padding
	// symbol, which drops in first (lowest), and newSymbols[0] becomes the new padding above the window.
	const entering = padding ? [...incoming.slice(1), column[0]] : incoming;
	const top = padding ? incoming[0] : column[0];
	const next = [top, ...entering, ...keptRows.map((row) => column[row]), column[column.length - 1]];
	const m = entering.length;
	const from = Array.from({ length: rows }, (_, i) => (i + 1 <= m ? i + 1 - m : keptRows[i - m]));
	return { next, from };
}

class Reel extends Container {
	readonly mover = new Container();
	readonly views: SymbolView[] = [];
	state: ReelState = 'idle';
	private offset = 0;
	private readonly slots: number;

	constructor(
		readonly index: number,
		private readonly textures: SymbolTextureSet,
		private readonly opts: Required<ReelSetOptions>,
		private readonly random: () => number,
	) {
		super();
		this.slots = opts.rows + 2;
		this.addChild(this.mover);
		this.mover.sortableChildren = true;
		for (let i = 0; i < this.slots * 2; i++) {
			const v = new SymbolView(textures, opts.cellWidth, opts.cellHeight);
			this.views.push(v);
			this.mover.addChild(v);
		}
		this.layoutStatic(Array.from({ length: this.slots }, () => this.fillerSymbol()));
	}

	private fillerSymbol() {
		const f = this.opts.filler;
		return f[Math.floor(this.random() * f.length) % f.length];
	}

	/** Place `column` (rows+2 entries, padding included) at rest. */
	layoutStatic(column: string[]) {
		this.mover.y = 0;
		this.offset = 0;
		const h = this.opts.cellHeight;
		this.views.forEach((v, i) => {
			if (i < this.slots) {
				v.setSymbol(column[i] ?? this.fillerSymbol());
				v.y = (i - 1) * h;
			} else {
				v.setSymbol(this.fillerSymbol());
				v.y = (i - 1 - this.slots * 2) * h; // stacked above the window
			}
			v.reset();
		});
	}

	/** Views ordered top to bottom of the visible column (index 0 = top padding). */
	visibleViews(): SymbolView[] {
		return [...this.views].sort((a, b) => a.y + this.mover.y - (b.y + this.mover.y)).filter((v) => {
			const y = v.y + this.mover.y;
			return y >= -this.opts.cellHeight * 1.5 && y <= this.opts.cellHeight * (this.opts.rows + 0.5);
		});
	}

	startSpin() {
		this.state = 'spinning';
		for (const v of this.views) {
			v.reset();
			v.setSymbol(v.id, true);
		}
	}

	update(dtMs: number) {
		if (this.state !== 'spinning') return;
		const h = this.opts.cellHeight;
		const total = this.views.length * h;
		this.mover.y += this.opts.spinSpeed * dtMs;
		const bottom = (this.opts.rows + 1) * h;
		for (const v of this.views) {
			if (v.y + this.mover.y > bottom) {
				v.y -= total;
				v.setSymbol(this.fillerSymbol(), true);
			}
		}
	}

	/** Land `column` (padding included) with a decelerating bounce. */
	async stop(column: string[], clock: Clock, quick: boolean, signal?: AbortSignal, motion?: ReelLanding) {
		const h = this.opts.cellHeight;
		this.state = 'stopping';
		const sorted = [...this.views].sort((a, b) => a.y - b.y);
		const incoming = sorted.slice(0, this.slots);
		incoming.forEach((v, j) => v.setSymbol(column[j], true));
		const distance = -h - (incoming[0].y + this.mover.y);
		const v0 = this.opts.spinSpeed;
		const target = this.mover.y + distance;
		const sharpen = () => incoming.forEach((v, j) => v.setSymbol(column[j], false));
		if (motion) {
			sharpen();
			await tween(clock, this.mover, { y: target + (quick ? 0 : motion.overshoot) }, { duration: quick ? 0 : motion.fall, ease: motion.ease, signal });
			await tween(clock, this.mover, { y: target }, { duration: quick ? 0 : motion.settle, ease: cubicOut, signal });
		} else if (quick) {
			sharpen();
			await tween(clock, this.mover, { y: target }, { duration: 140, ease: backOut(0.6) });
		} else {
			// Two phases: keep full spin speed until the column is almost in place, then a short
			// overshoot-and-settle. A single eased tween over the whole distance felt sluggish (~1.7 s/reel).
			const settle = Math.min(distance, h * 0.4);
			const linear = distance - settle;
			if (linear > 0) await tween(clock, this.mover, { y: target - settle }, { duration: linear / v0, ease: (t) => t, signal });
			sharpen();
			await tween(clock, this.mover, { y: target }, { duration: 260, ease: backOut(1.4) });
		}
		this.layoutStatic(column);
		this.state = 'idle';
	}

	view(row: number): SymbolView | undefined {
		// SDK rows include the top padding at 0; layoutStatic keeps views[0..slots-1] in that order.
		return this.views[row];
	}
}

export class ReelSet extends Container {
	readonly reels: Reel[] = [];
	private readonly content = new Container();
	private readonly opts: Required<ReelSetOptions>;
	private readonly maskShape = new Graphics();
	private slam: AbortController | null = null;
	private columns: string[][] = [];

	constructor(
		readonly textures: SymbolTextureSet,
		options: ReelSetOptions,
		private readonly clock: Clock,
		ticker: Ticker,
		random: () => number = Math.random,
	) {
		super();
		this.opts = { gap: 0, spinSpeed: 3.2, stopGap: 140, anticipationMs: 1400, ...options };
		const { reels, rows, cellWidth, cellHeight, gap } = this.opts;
		for (let r = 0; r < reels; r++) {
			const reel = new Reel(r, textures, this.opts, random);
			reel.x = r * (cellWidth + gap);
			this.reels.push(reel);
			this.content.addChild(reel);
		}
		this.maskShape.rect(0, 0, this.boardWidth, rows * cellHeight).fill(0xffffff);
		this.addChild(this.content, this.maskShape);
		this.content.mask = this.maskShape;
		ticker.add((t) => {
			const dt = t.deltaMS * this.clock.speed;
			for (const reel of this.reels) reel.update(dt);
		});
	}

	get boardWidth() {
		return this.opts.reels * this.opts.cellWidth + (this.opts.reels - 1) * this.opts.gap;
	}
	get boardHeight() {
		return this.opts.rows * this.opts.cellHeight;
	}

	/** Show a board immediately (initial screen, resume fast-forward, Storybook). */
	setBoard(board: BoardSymbol[][]) {
		this.columns = board.map((col) => this.normaliseColumn(col));
		this.reels.forEach((reel, r) => { reel.layoutStatic(this.columns[r]); reel.state = 'idle'; });
		this.slam = null;
	}

	/** Commit the authoritative board, exposing the same stop control to bespoke transitions. */
	async landBoard(board: BoardSymbol[][], present: (signal: AbortSignal) => Promise<void>) {
		this.setBoard(board);
		const stop = this.slam = new AbortController();
		try {
			if (!this.clock.instant) await present(stop.signal);
		} finally {
			if (this.slam === stop) this.slam = null;
		}
	}

	private normaliseColumn(col: BoardSymbol[]): string[] {
		const names = col.map((s) => s.name);
		if (this.opts.padding) return names;
		return [this.opts.filler[0], ...names, this.opts.filler[0]];
	}

	spinAll() {
		this.slam = new AbortController();
		this.reels.forEach((r) => r.startSpin());
	}

	/** Request an immediate stop of every reel (slam stop / turbo). */
	slamStop() {
		this.slam?.abort();
	}

	/**
	 * Stop reels in order onto `board`. `anticipation[r] > 0` holds reel r spinning longer with a
	 * highlight. `onReelStop(r)` fires as each reel lands (sound, scatter landing).
	 */
	async stopAll(board: BoardSymbol[][], anticipation: number[] = [], onReelStop?: (reel: number, column: string[]) => void, onAnticipate?: (reel: number) => void, motion?: ReelLanding) {
		if (motion?.dissolve && !this.clock.instant) {
			const half = motion.dissolve / 2;
			await tween(this.clock, this.content, { alpha: 0 }, { duration: half });
			this.setBoard(board);
			await tween(this.clock, this.content, { alpha: 1 }, { duration: half });
			onReelStop?.(0, this.columns[0]);
			return;
		}
		this.columns = board.map((col) => this.normaliseColumn(col));
		const signal = this.slam?.signal;
		// Reels start stopping one after another (stopGap apart) and land concurrently, like a
		// physical machine. An anticipation reel waits until every reel before it has landed.
		const landings: Promise<void>[] = [];
		for (let r = 0; r < this.reels.length; r++) {
			const quick = Boolean(signal?.aborted) || this.clock.instant;
			if (!quick) {
				if (anticipation[r] > 0) {
					await Promise.all(landings);
					onAnticipate?.(r);
					await wait(this.clock, this.opts.anticipationMs, signal);
				} else await wait(this.clock, motion ? (r === 0 ? 0 : motion.stagger) : r === 0 ? 260 : this.opts.stopGap, signal);
			}
			const column = this.columns[r];
			if (this.clock.instant) {
				this.reels[r].layoutStatic(column);
				onReelStop?.(r, column);
			} else {
				landings.push(this.reels[r].stop(column, this.clock, Boolean(signal?.aborted), signal, motion).then(() => onReelStop?.(r, column)));
			}
		}
		await Promise.all(landings);
		this.slam = null;
	}

	view(pos: Position): SymbolView | undefined {
		return this.reels[pos.reel]?.view(this.opts.padding ? pos.row : pos.row + 1);
	}

	/** Highlight winning positions and dim the rest of the visible board. */
	async highlight(positions: Position[], animate = true) {
		const keys = new Set(positions.map((p) => `${p.reel}:${this.opts.padding ? p.row : p.row + 1}`));
		const jobs: Promise<unknown>[] = [];
		this.reels.forEach((reel, r) => {
			for (let row = 1; row <= this.opts.rows; row++) {
				const v = reel.view(row);
				if (!v) continue;
				const selected = keys.has(`${r}:${row}`);
				if (selected && animate) jobs.push(v.win(this.clock));
				else {
					jobs.push(v.dim(this.clock, !selected));
					if (selected) v.glow.alpha = 0.32;
				}
			}
		});
		await Promise.all(jobs);
	}

	clearHighlight() {
		for (const reel of this.reels) for (const v of reel.views) v.reset();
	}

	/** Centre of a board position in ReelSet coordinates. */
	cellCenter(pos: Position) {
		const row = this.opts.padding ? pos.row - 1 : pos.row;
		return {
			x: pos.reel * (this.opts.cellWidth + this.opts.gap) + this.opts.cellWidth / 2,
			y: row * this.opts.cellHeight + this.opts.cellHeight / 2,
		};
	}

	/** Symbols currently shown (padding excluded), reel-major. */
	visibleSymbols(): string[][] {
		return this.columns.map((c) => c.slice(1, 1 + this.opts.rows));
	}

	/** Replace the symbol at an SDK position (padding-adjusted rows), e.g. a mechanic transforming a cell. */
	replace(pos: Position, name: string) {
		const row = this.opts.padding ? pos.row : pos.row + 1;
		const column = this.columns[pos.reel];
		if (!column || row < 1 || row > this.opts.rows) throw new Error(`replace: position ${pos.reel}:${pos.row} is outside the board`);
		column[row] = name;
		const v = this.reels[pos.reel].view(row);
		v?.setSymbol(name);
		v?.reset();
		return v;
	}

	/**
	 * Tumble (cascade) with the Math SDK semantics: remove `exploding` positions (SDK rows) and let the
	 * remaining symbols fall. `newSymbols[reel]` is listed top to bottom; on padded boards its first entry is
	 * the new padding symbol above the window and the previous padding symbol drops into the board.
	 * Every symbol falls exactly by the number of removed cells below it.
	 */
	async tumble(exploding: Position[], newSymbols: BoardSymbol[][], onExplode?: (pos: Position) => void, onRefill?: () => void, motion?: TumbleMotion) {
		const pad = this.opts.padding ? 0 : 1;
		const rows = this.opts.rows;
		await Promise.all(
			exploding.map(async (pos) => {
				const v = this.reels[pos.reel]?.view(pos.row + pad);
				onExplode?.(pos);
				if (!v) return;
				const duration = motion?.clear ?? 220;
				await Promise.all([
					tween(this.clock, v, { alpha: 0 }, { duration, signal: motion?.signal }),
					motion?.dissolve ? undefined : tween(this.clock, v.art.scale, { x: v.art.scale.x * 0.6, y: v.art.scale.y * 0.6 }, { duration, signal: motion?.signal }),
				]);
			}),
		);
		onRefill?.();
		const h = this.opts.cellHeight;
		const jobs: Promise<unknown>[] = [];
		const drops: RefillDrop[] = [];
		this.columns.forEach((column, r) => {
			const gone = new Set(exploding.filter((p) => p.reel === r).map((p) => p.row + pad));
			if (!gone.size) return;
			const { next, from } = tumbleColumn(column, gone, (newSymbols[r] ?? []).map((s) => s.name), this.opts.padding, rows);
			this.columns[r] = next;
			const reel = this.reels[r];
			if (motion?.refill && this.opts.padding) {
				// Recycle removed views for the new strip. The old top pad is the last entrant.
				const released = [...gone].map(row => reel.views[row]);
				const kept = reel.views.slice(0, rows + 1).filter((_, i) => !gone.has(i));
				reel.views.splice(0, rows + 1, ...released, ...kept);
				released.forEach((v, i) => {
					v.setSymbol(next[i]);
					v.reset();
					v.y = (i - released.length - 1) * h;
				});
				reel.views[0].y = -h;
				from.forEach((start, i) => {
					if (start !== i + 1) drops.push({ view: reel.views[i + 1], reel: r, row: i + 1, from: start });
				});
				return;
			}
			reel.layoutStatic(next);
			for (let row = 1; row <= rows; row++) {
				const v = reel.view(row);
				if (!v) continue;
				const cells = row - from[row - 1];
				if (cells <= 0) continue;
				if (motion?.dissolve) {
					v.alpha = 0;
					jobs.push(tween(this.clock, v, { alpha: 1 }, { duration: motion.fall }));
				} else {
					const finalY = v.y;
					v.y = finalY - cells * h;
					jobs.push(tween(this.clock, v, { y: finalY }, { duration: motion?.fall ?? 240 + cells * 45 + (rows - row) * 12, ease: motion ? cubicOut : backOut(0.6) }));
				}
			}
		});
		if (drops.length && motion?.refill) {
			try { await motion.refill(drops); }
			finally {
				for (const { view, row } of drops) {
					view.y = (row - 1) * h;
					view.alpha = 1;
				}
			}
		}
		await Promise.all(jobs);
	}

	get spinning() {
		return this.reels.some((r) => r.state !== 'idle');
	}
}
