import { Graphics } from 'pixi.js';
import { tween } from 'studio-slot-animation';
import type { Position, RevealEvent } from 'studio-slot-core';
import type { PresenterContext } from 'studio-slot-game';
import type { RefillDrop } from 'studio-slot-pixi';
import { courtOf, reducedMotion } from './court.svelte';

const unit = (x: number) => Math.min(1, Math.max(0, x));
const linear = (x: number) => x;

export function fallTime(cells: number, turbo: boolean) {
	return Math.min(202, 49 + 68 * Math.sqrt(cells)) * (turbo ? .49 : 1);
}

/** Integrate a trapezoidal velocity curve. Both halves of a reel coast at
 * the same speed and brake to rest before the small wooden-stop rebound. */
export function stripTravel(t: number) {
	const ramp = .36, brake = .21;
	const speed = 1 / (1 - (ramp + brake) / 2);
	if (t < ramp) return speed * t * t / (2 * ramp);
	if (t > 1 - brake) return 1 - speed * (1 - t) ** 2 / (2 * brake);
	return speed * (t - ramp / 2);
}

export function dropHeight(time: number, travel: number, distance: number, settle: number, lip: number) {
	const t = unit(time / travel);
	const tail = unit((time - travel) / settle);
	return distance * (1 - stripTravel(t)) - lip * t ** 5 * (1 - tail) ** 3;
}

function wood(ctx: PresenterContext, depth: number, echo = false) {
	const rate = ctx.sound.rate;
	try {
		ctx.sound.rate = (echo ? .88 : 1) * (1 + Math.min(4, depth) * .055);
		ctx.sound.play(depth ? 'seal_ivory' : 'seal_wood');
	} finally {
		ctx.sound.rate = rate;
	}
}

/** All timings are wall milliseconds. One tween drives the views, rim and impact sounds together. */
async function track(ctx: PresenterContext, duration: number, draw: (ms: number) => void, stop?: AbortSignal, dissolve = false) {
	const s = courtOf(ctx.view);
	const cut = new AbortController();
	const cancel = () => cut.abort();
	const signals = [ctx.presentationSignal, stop].filter((v): v is AbortSignal => !!v);
	for (const signal of signals) {
		if (signal.aborted) cancel();
		else signal.addEventListener('abort', cancel, { once: true });
	}
	try {
		await tween(ctx.clock, {}, {}, {
			duration: duration * ctx.clock.speed, ease: linear, signal: cut.signal,
			onUpdate: p => {
				if (cut.signal.aborted || ctx.clock.instant) return;
				if (!dissolve && reducedMotion()) { cancel(); return; }
				draw(p * duration);
			},
		});
	} finally {
		for (const signal of signals) signal.removeEventListener('abort', cancel);
		s.seal = null;
	}
}

/** Put the gold leaf on the masked reel itself. A DOM overlay can run a frame
 * ahead of Pixi when the browser is busy decoding art or resizing the stage. */
function tracer(width: number, bonus: boolean) {
	const leaf = new Graphics({ label: 'Moving gilt edge', eventMode: 'none' });
	leaf.scale.set(width / 120);
	leaf.alpha = 0;
	const gold = bonus ? 0xeab2ff : 0xffc065;
	for (const radius of [11, 7, 4]) {
		leaf.ellipse(60, 0, 28 + radius * 2, radius).fill({ color: gold, alpha: .085 });
	}
	leaf.moveTo(2, -7).quadraticCurveTo(22, -1, 47, -1).lineTo(60, 2).lineTo(73, -1)
		.quadraticCurveTo(98, -1, 118, -7).quadraticCurveTo(97, 1, 74, 1).lineTo(60, 5)
		.lineTo(46, 1).quadraticCurveTo(23, 1, 2, -7).fill(gold);
	leaf.poly([36, -5, 60, -1, 84, -5, 60, 4]).fill(0xffeabb);
	leaf.poly([52, 0, 60, -8, 68, 0, 60, 8]).fill(0x633219).stroke({ width: 1, color: 0xffeba0 });
	leaf.poly([55, 0, 60, -5, 65, 0, 60, 5]).fill(0xfff9d4);
	return leaf;
}

export async function stamp(ctx: PresenterContext, event: RevealEvent, previous: string[][], pinned?: Position) {
	const { reels, turbo } = ctx;
	const court = courtOf(ctx.view);
	const rows = event.board[0].length - 2;
	const h = ctx.config.cell.height;
	const dissolve = reducedMotion();
	const stagger = turbo ? 12 : 29;
	const fall = (turbo ? 157 : 364) + (rows - 5) * (turbo ? 5 : 12);
	const settle = turbo ? 52 : 100;
	const lip = Math.min(.04 * h, 3 / Math.max(.01, ctx.stage.boardRoot.scale.y));
	const step = turbo ? 3 : 7;
	const starts = reels.reels.map((_, i) => i * stagger + (turbo ? 0 : (event.anticipation?.[i] || 0) * 55));
	const last = Math.max(...starts);
	const duration = dissolve ? 150 : fall + last + (rows - 1) * step + settle;
	reels.clearHighlight();
	await reels.landBoard(event.board, async stop => {
		// Borrow the hidden half of each strip. Only the previous and delivered symbols enter the mask.
		const lanes = reels.reels.map((reel, col) => {
			const old = previous[col] ?? [];
			const cells = Array.from({ length: rows }, (_, i) => {
				const held = pinned?.reel === col && pinned.row === i + 1;
				const view = reel.views[i + 1];
				const out = reel.views[rows + 2 + i];
				const home = view.y, park = out.y;
				const id = held ? undefined : old[i + old.length - rows];
				if (id) out.setSymbol(id);
				out.y = home;
				out.alpha = id ? 1 : 0;
				view.alpha = 0;
				return { view, out, home, park, id, held, delay: (rows - i - 1) * step };
			});
			const leaf = dissolve ? null : reel.addChild(tracer(ctx.config.cell.width, ctx.view.scene === 'free'));
			return { cells, leaf, reel: col, start: starts[col] };
		});
		let beats = 0;
		try {
			if (dissolve) {
				await track(ctx, duration, ms => {
					const p = ms / duration;
					for (const { cells } of lanes) for (const { view, out, id, held } of cells) {
						out.alpha = id ? 1 - p : 0;
						view.alpha = held ? 0 : p;
					}
				}, stop, true);
				if (!stop.aborted && !ctx.presentationSignal?.aborted && !ctx.clock.instant) wood(ctx, 0);
				return;
			}
			await track(ctx, duration, ms => {
				const marks = [];
				for (const { start, cells, reel, leaf } of lanes) {
					const time = ms - start;
					// Keep the trailing strip one board below the incoming edge, even on a slow frame.
					const leading = unit(time / fall);
					// The bottom of the incoming strip and the top of the outgoing one
					// share this boundary. The gilding can never overtake a symbol.
					const offset = rows * h - dropHeight(time, fall, rows * h, settle, lip);
					if (leaf) {
						leaf.y = offset;
						leaf.alpha = unit(Math.min(offset, rows * h - offset) / (h * .5)) * (turbo ? .58 : .9);
					}
					// A departing strip remains legible until the mask crops its last cell.
					const opacity = 1 - .48 * leading ** 2;
					for (const { view, out, home, id, held, delay } of cells) {
						out.y = home + offset;
						out.alpha = id ? opacity : 0;
						view.y = held ? home : home - dropHeight(time - delay, fall, h * rows, settle, lip);
						view.alpha = held ? 0 : unit((time - delay) / (fall * .24));
					}
					const age = (time - fall) / (settle + (rows - 1) * step);
					if (age >= 0 && age < 1) marks.push({ reel, row: rows, age });
				}
				court.seal = { sweep: unit(ms / (last + fall * .32)), marks };
				if (ms >= fall && !beats) { wood(ctx, 0); beats++; }
				else if (!turbo && beats === 1 && ms >= fall + last && ms < duration) { wood(ctx, 0, true); beats++; }
			}, stop);
		} finally {
			for (const { leaf } of lanes) leaf?.destroy();
			for (const { cells } of lanes) for (const { view, out, home, park, held } of cells) {
				view.y = home;
				out.y = park;
				out.alpha = view.alpha = 1;
				if (held && 'art' in view && view.art) view.art.visible = false;
			}
		}
	});
}

function contactPose({ view, reel, row }: RefillDrop) {
	const { id, art } = view;
	if (!art) return;
	const { x, y } = art.scale;
	const angle = art.rotation;
	const direction = (reel + row) % 2 ? 1 : -1;
	const squash = id === 'T' ? .105 : id === 'L5' ? .022 : id === 'L4' ? .035 :
		id === 'S' ? .047 : id.startsWith('H') ? 0 : .065;
	const tilt = direction * (id === 'L4' ? .087 : id === 'L5' ? 0 : id === 'S' ? .044 : id.startsWith('H') ? .015 : .055);
	return (age: number) => {
		const weight = age >= 1 ? 0 : Math.sin(age * Math.PI * 2) * (1 - age);
		art.scale.x = x * (1 + squash * weight * .72);
		art.scale.y = y * (1 - squash * weight);
		art.rotation = angle + tilt * weight;
	};
}

export async function refill(ctx: PresenterContext, drops: RefillDrop[], depth: number) {
	const court = courtOf(ctx.view);
	const h = ctx.config.cell.height;
	const { turbo } = ctx;
	const settle = turbo ? 42 : 126;
	// A single moving foot per column. New tiles follow it, without relighting every row.
	const feet = new Map<number, number>();
	for (const { reel, row } of drops) feet.set(reel, Math.max(feet.get(reel) ?? 0, row));
	const firstReel = Math.min(...feet.keys());
	const lip = Math.min(.03 * h, 2 / Math.max(.01, ctx.stage.boardRoot.scale.y));
	const falls = drops.map(({ reel, view, row, from }) => {
		const cells = row - from;
		const travel = fallTime(cells, turbo);
		const entry = from > 0 ? 0 : 10 - from * 4;
		const delay = ((reel - firstReel) * 6 + entry) * (turbo ? .5 : 1);
		return { reel, view, row, from, travel, delay, distance: h * cells, contact: travel + delay, pose: turbo ? undefined : contactPose({ reel, view, row, from }) };
	});
	const last = Math.max(...falls.map(item => item.contact));
	const first = Math.min(...falls.map(item => item.contact));
	if (reducedMotion()) {
		court.matchStill = true;
		await tween(ctx.clock, {}, {}, { duration: 75 * ctx.clock.speed, signal: ctx.presentationSignal, onUpdate: p => {
			if (court.matchCells.length) court.matchRelease = .5 + .5 * p;
			for (const { view, row } of drops) {
				view.y = (row - 1) * h;
				view.alpha = p;
			}
		} });
		return;
	}
	let sounded = false;
	for (const { view, from } of falls) if (from <= 0) view.alpha = 0;
	try {
		await track(ctx, last + settle, ms => {
			if (court.matchCells.length) court.matchRelease = .5 + .5 * unit(ms / (last + settle));
			const marks = [];
			for (const { reel, row, view, from, travel, distance, delay, contact, pose } of falls) {
				view.y = (row - 1) * h - dropHeight(ms - delay, travel, distance, settle, lip);
				if (from <= 0) view.alpha = unit((ms - delay) / (travel * .65));
				const age = (ms - contact) / settle;
				if (age >= 0) pose?.(age);
				if (age >= 0 && age < 1 && row === feet.get(reel)) marks.push({ reel, row, age });
			}
			court.seal = marks.length ? { sweep: 1, marks } : null;
			if (!sounded && ms >= first) { wood(ctx, depth); sounded = true; }
		});
	} finally {
		for (const { pose } of falls) pose?.(1);
	}
}
