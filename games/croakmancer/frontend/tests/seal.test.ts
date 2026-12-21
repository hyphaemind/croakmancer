import { expect, it } from 'vitest';
import { createManualClock } from 'studio-slot-animation';
import type { PresenterContext } from 'studio-slot-game';
import { courtOf } from '../src/game/court.svelte';
import { fallTime, dropHeight, refill, stamp, stripTravel } from '../src/game/seal';

it('accelerates into a single contact, then damps to the exact baseline', () => {
	const height = (ms: number) => dropHeight(ms, 360, 500, 100, 3);
	expect(height(-25)).toBe(500);
	expect(height(0) - height(90)).toBeLessThan(height(270) - height(360));
	expect(height(360)).toBe(-3);
	expect(height(410)).toBeCloseTo(-.375);
	expect(height(460)).toBe(0);
	expect(fallTime(3, false)).toBeGreaterThan(fallTime(1, false));
	expect(fallTime(7, false)).toBeLessThanOrEqual(228);
});

it.each([false, true])('lands a surviving sign before a new entrant with only one impact, turbo=%s', async turbo => {
	const sounds: string[] = [];
	const clock = createManualClock();
	clock.speed = turbo ? 2.2 : 1;
	const ctx = {
		clock, turbo, view: {}, config: { cell: { height: 100 } }, stage: { boardRoot: { scale: { y: 1 } } },
		sound: { rate: 1, play: (cue: string) => sounds.push(cue) },
	} as unknown as PresenterContext;
	const survivor = { y: 0, alpha: 1 };
	const entrant = { y: -100, alpha: 1 };
	const play = refill(ctx, [
		{ reel: 1, from: 1, row: 2, view: survivor },
		{ reel: 1, from: 0, row: 1, view: entrant },
	] as unknown as Parameters<typeof refill>[1], 3);
	const ms = fallTime(1, turbo);
	clock.advance(ms - 1);
	expect(sounds).toEqual([]);
	clock.advance(2);
	expect(survivor.y).toBeGreaterThan(100);
	expect(entrant.y).toBeLessThan(0);
	expect(sounds).toEqual(['seal_ivory']);
	clock.advance(220);
	await play;
	expect(survivor.y).toBe(100);
	expect(entrant.y).toBe(0);
	expect(sounds).toHaveLength(1);
	expect(clock.pending).toBe(0);
	expect(ctx.sound.rate).toBe(1);
});

it.each([false, true])('gives glass, paper and stone different contact and restores pooled art, abort=%s', async abort => {
	const clock = createManualClock();
	const stop = new AbortController();
	const ctx = {
		clock, view: {}, presentationSignal: stop.signal, config: { cell: { height: 100 } },
		stage: { boardRoot: { scale: { y: 1 } } }, sound: { rate: 1, play: () => {} },
	} as unknown as PresenterContext;
	const tiles = ['L1', 'L4', 'L5', 'H2', 'S', 'T'].map((id, i) => ({
		reel: 0, row: i + 2, from: i + 1,
		view: { id, y: 0, art: { scale: { x: 2, y: 3 }, rotation: .01 } },
	}));
	const play = refill(ctx, tiles as unknown as Parameters<typeof refill>[1], 2);
	clock.advance(fallTime(1, false) + 24);
	const poses = tiles.map(({ view: { art } }) => [art.scale.x, art.scale.y, art.rotation]);
	expect(new Set(poses.map(pose => pose.join())).size).toBe(6);
	expect(poses[5][1]).toBeLessThan(poses[2][1]);
	expect(poses[3][1]).toBe(3);
	if (abort) stop.abort();
	else clock.advance(250);
	await play;
	for (const { view } of tiles) expect(view.art).toEqual({ scale: { x: 2, y: 3 }, rotation: .01 });
	expect(clock.pending).toBe(0);
});

it('cancels an in-flight refill without playing a deferred landing', async () => {
	const sounds: string[] = [];
	const clock = createManualClock();
	const stop = new AbortController();
	const ctx = {
		clock, view: {}, presentationSignal: stop.signal, config: { cell: { height: 100 } },
		stage: { boardRoot: { scale: { y: 1 } } },
		sound: { rate: 1, play: (cue: string) => sounds.push(cue) },
	} as unknown as PresenterContext;
	const play = refill(ctx, [
		{ reel: 0, from: 1, row: 3, view: { y: 0, alpha: 1 } },
	] as unknown as Parameters<typeof refill>[1], 2);
	clock.advance(40);
	expect(clock.pending).toBeGreaterThan(0);
	stop.abort();
	await play;
	expect(clock.pending).toBe(0);
	clock.advance(1000);
	expect(sounds).toEqual([]);
});

it('moves both strips together and eases into the stop without reversing', () => {
	let previous = 0;
	for (let frame = 0; frame <= 120; frame++) {
		const p = frame / 120;
		const offset = stripTravel(p);
		expect(offset).toBeGreaterThanOrEqual(previous);
		expect(offset * 7 + dropHeight(frame, 120, 7, 35, 0)).toBeCloseTo(7);
		previous = offset;
	}
	expect(stripTravel(1)).toBe(1);
	expect(stripTravel(1) - stripTravel(.9)).toBeLessThan(stripTravel(.7) - stripTravel(.6));
});

it('lights only the actual foot of each drop, even when it is a surviving symbol', async () => {
	const clock = createManualClock();
	const ctx = {
		clock, view: {}, config: { cell: { height: 100 } }, stage: { boardRoot: { scale: { y: 1 } } },
		sound: { rate: 1, play: () => {} },
	} as unknown as PresenterContext;
	const drops = [5, 1].flatMap(reel => [1, 2, 3].map(row => ({
		reel, row, from: row - 1, view: { y: (row - 2) * 100, alpha: 1 },
	})));
	const court = courtOf(ctx.view);
	const play = refill(ctx, drops as unknown as Parameters<typeof refill>[1], 1);
	clock.advance(fallTime(1, false) + 1);
	expect(court.seal?.marks.map(m => [m.reel, m.row])).toEqual([[1, 3]]);
	clock.advance(40);
	expect(court.seal?.marks.map(m => [m.reel, m.row])).toEqual([[5, 3], [1, 3]]);
	clock.advance(200);
	await play;
	expect(court.seal).toBeNull();
	for (const { row, view } of drops) expect(view.y).toBe((row - 1) * 100);
});

it.each([5, 6, 7])('pins the lit edge to both strips, then clears it on stop (%i rows)', async rows => {
	const clock = createManualClock();
	const stop = new AbortController();
	const leaves: { y: number; destroyed: boolean }[] = [];
	const lanes = [0, 1].map(() => ({
		addChild(leaf: (typeof leaves)[number]) { leaves.push(leaf); return leaf; },
		views: Array.from({ length: rows * 2 + 2 }, (_, i) => ({ y: (i - 1) * 100, alpha: 1, setSymbol() {} })),
	}));
	const ctx = {
		clock, view: {}, config: { cell: { width: 100, height: 100 } }, stage: { boardRoot: { scale: { y: 1 } } },
		reels: { reels: lanes, clearHighlight() {},
			landBoard: (_: unknown, draw: (signal: AbortSignal) => Promise<void>) => draw(stop.signal) },
		sound: { rate: 1, play() {} },
	} as unknown as PresenterContext;
	const board = lanes.map(() => Array.from({ length: rows + 2 }, () => ({ name: 'L1' })));
	const play = stamp(ctx, { index: 0, type: 'reveal', board, paddingPositions: [0, 0], anticipation: [0, 0], gameType: 'basegame' }, board.map(col => col.map(v => v.name)));
	const state = courtOf(ctx.view);
	for (const elapsed of [5, 50, 90, 153]) {
		clock.advance(elapsed);
		expect(leaves).toHaveLength(lanes.length);
		lanes.forEach(({ views }, i) => {
			const edge = leaves[i].y;
			expect(edge).toBeCloseTo(views[rows].y + 100);
			expect(edge).toBeCloseTo(views[rows + 2].y);
		});
	}
	stop.abort();
	await play;
	expect(state.seal).toBeNull();
	expect(leaves.every(leaf => leaf.destroyed)).toBe(true);
	expect(clock.pending).toBe(0);
});

it('brakes the last frame without a velocity jump at either end of the coast', () => {
	const dt = .0001;
	for (const edge of [.36, .79]) {
		const left = (stripTravel(edge) - stripTravel(edge - dt)) / dt;
		const right = (stripTravel(edge + dt) - stripTravel(edge)) / dt;
		expect(Math.abs(right - left)).toBeLessThan(.001);
	}
	expect((1 - stripTravel(1 - dt)) / dt).toBeLessThan(.001);
	// At 60 Hz a full 7-row strip should travel less than a tenth of a tile
	// on the very last frame, even including the three-pixel stop.
	expect(dropHeight(371, 388, 700, 100, 3) + 3).toBeLessThan(10);
});

it('keeps a pinned Crown Toad cell hidden on both strips during stamp while neighbouring cells sweep', async () => {
	const rows = 7;
	const clock = createManualClock();
	const stop = new AbortController();
	const lanes = [0, 1].map(() => ({
		addChild(leaf: { destroy(): void }) { return leaf; },
		views: Array.from({ length: rows * 2 + 2 }, (_, i) => ({
			y: (i - 1) * 100, alpha: 1, art: { visible: true }, setSymbol() {},
		})),
	}));
	const ctx = {
		clock, view: {}, config: { cell: { width: 100, height: 100 } }, stage: { boardRoot: { scale: { y: 1 } } },
		reels: {
			reels: lanes, clearHighlight() {},
			landBoard: (_: unknown, draw: (signal: AbortSignal) => Promise<void>) => draw(stop.signal),
		},
		sound: { rate: 1, play() {} },
	} as unknown as PresenterContext;
	const board = lanes.map(() => Array.from({ length: rows + 2 }, () => ({ name: 'L1' })));
	const previous = lanes.map(() => Array.from({ length: rows }, () => 'T'));
	const play = stamp(
		ctx,
		{ index: 0, type: 'reveal', board, paddingPositions: [0, 0], anticipation: [0, 0], gameType: 'freegame' },
		previous,
		{ reel: 0, row: 2 },
	);
	clock.advance(120);
	expect(lanes[0].views[2].alpha).toBe(0);
	expect(lanes[0].views[rows + 3].alpha).toBe(0);
	expect(lanes[0].views[2].y).toBe(100);
	expect(lanes[0].views[1].alpha).toBeGreaterThan(0);
	expect(lanes[0].views[rows + 2].alpha).toBeGreaterThan(0);
	stop.abort();
	await play;
	expect(lanes[0].views[2].art.visible).toBe(false);
	expect(lanes[0].views[1].art.visible).toBe(true);
	expect(clock.pending).toBe(0);
});
