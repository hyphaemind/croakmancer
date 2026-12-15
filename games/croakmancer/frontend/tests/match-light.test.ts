import { expect, it } from 'vitest';
import { createManualClock } from 'studio-slot-animation';
import type { PresenterContext } from 'studio-slot-game';
import { courtOf } from '../src/game/court.svelte';
import { engraving, focusStrength, lift, matchPhase } from '../src/game/match-light';
import { handlers } from '../src/game/handlers';

it('holds the veil through the count, seating the symbol before the refill', () => {
	expect(lift(0)).toBe(0);
	expect(lift(.25)).toBeCloseTo(1);
	expect(lift(1)).toBe(0);
	expect(focusStrength(1, 0)).toBe(1);
	expect(focusStrength(.75, 0)).toBe(1);
	expect(focusStrength(1, .5)).toBeLessThan(.1);
	expect(focusStrength(1, 1)).toBe(0);
});

it('assigns a stable glint to each address, independent of the book traversal order', () => {
	const first = [{ reel: 5, row: 7 }, { reel: 0, row: 1 }];
	const marks = engraving(first);
	expect(marks).toEqual(engraving([...first].reverse()).reverse());
	expect(marks[0].delay + 1 / 1.42).toBeLessThan(1);
	expect(first[0]).toEqual({ reel: 5, row: 7 });
});

it.each([false, true])('leaves no stretched art or light after abort, turbo=%s', async turbo => {
	const clock = createManualClock();
	clock.speed = turbo ? 2.2 : 1;
	const abort = new AbortController();
	const scale = { x: 2, y: 3, set(x: number, y: number) { this.x = x; this.y = y; } };
	const context = {
		clock, view: {}, bet: 2_500_000, turbo, presentationSignal: abort.signal,
		config: { game: { board: { rows: [5] } } },
		sound: { rate: 1, play: () => {} },
		reels: { visibleSymbols: () => [['L4']], view: () => ({ art: { scale } }) },
		upcoming: () => [{ type: 'tumbleBoard' }],
	} as unknown as PresenterContext;
	const court = courtOf(context.view);
	const play = handlers.winInfo!({
		index: 1, type: 'winInfo', totalWin: 40,
		wins: [{ symbol: 'L4', positions: [{ reel: 0, row: 1 }], win: 40, kind: 1 }],
	}, context);
	clock.advance(88);
	expect(scale.x).toBeGreaterThan(2);
	expect(court.matchCells).toHaveLength(1);
	expect(court.matches).toEqual([{ symbol: 'L4', count: 1, amount: 1_000_000 }]);
	abort.abort();
	await play;
	expect([scale.x, scale.y]).toEqual([2, 3]);
	expect(court.matchCells).toEqual([]);
	expect(court.matches).toEqual([]);
	expect(clock.pending).toBe(0);
});

it('seats all painted symbols with their glints before the count, including the seventh row', () => {
	const cells = engraving(Array.from({ length: 42 }, (_, i) => ({ reel: i % 6, row: 1 + Math.floor(i / 6) })));
	for (const { delay } of cells) {
		expect(matchPhase(delay, delay)).toBe(0);
		expect(lift(matchPhase(delay + .25 / 1.42, delay))).toBeCloseTo(1);
		expect(matchPhase(1, delay)).toBe(1);
	}
	expect(matchPhase(.2, cells[0].delay)).toBeGreaterThan(matchPhase(.2, cells[41].delay));
});
