import { expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { createManualClock } from 'studio-slot-animation';
import type { PresenterContext } from 'studio-slot-game';
import type { WinInfoEvent, TumbleBoardEvent } from 'studio-slot-core';
import { courtOf } from '../src/game/court.svelte';
import { engraving, focusStrength, lift, matchPhase } from '../src/game/match-light';
import { handlers } from '../src/game/handlers';

it('gives the four recorded base matches distinct readable holds and clears', async () => {
	const data = JSON.parse(readFileSync(new URL('../../demo/reference-books.json', import.meta.url), 'utf8'));
	const events: (WinInfoEvent | TumbleBoardEvent)[] = data.modes.base.find((book: { id: number }) => book.id === 98707).events;
	const clock = createManualClock();
	let next: TumbleBoardEvent | undefined;
	const sounds: string[] = [];
	const context = {
		clock, view: {}, bet: 1_000_000,
		config: { game: { board: { rows: [5] } } },
		sound: { rate: 1, play: (name: string) => sounds.push(name) },
		reels: {
			visibleSymbols: () => Array.from({ length: 6 }, () => Array<string>(5).fill('L4')),
			view: () => undefined, toGlobal: () => null, cellCenter: () => null,
			reels: [], tumble: () => Promise.resolve(), clearHighlight: () => {},
		},
		upcoming: () => next ? [next] : [],
	} as unknown as PresenterContext;
	const court = courtOf(context.view);
	const holds: number[] = [], clears: number[] = [], cues: number[] = [], strokes: unknown[] = [];
	for (const event of events) {
		if (event.type !== 'winInfo') continue;
		next = events[event.index + 2] as TumbleBoardEvent;
		const play = handlers.winInfo!(event, context);
		const cue = court.croakus;
		cues.push(cue.key);
		strokes.push(engraving(court.matchCells, court.chainDepth)[0]);
		expect(cue.pose).toBe('match');
		expect(court.matches).toEqual(event.wins.map(win => ({ symbol: win.symbol, count: win.positions.length, amount: win.win * 10_000 })));
		let ms = 0;
		while (clock.pending && ms < 700) { clock.advance(10); ms += 10; }
		holds.push(ms);
		await play;
		expect(court.matchRead).toBe(1);
		expect(court.matches).toHaveLength(1);
		const clear = handlers.tumbleBoard!(next, context);
		ms = 0;
		while (clock.pending && ms < 300) { clock.advance(10); ms += 10; }
		clears.push(ms);
		await clear;
		expect(court.matches).toEqual([]);
		expect(court.croakus).toBe(cue);
	}
	expect(cues).toEqual([1, 2, 3, 4]);
	expect(sounds).toEqual(Array(4).fill('match_glass'));
	expect(Math.min(...holds)).toBeGreaterThanOrEqual(370);
	expect(Math.max(...holds)).toBeLessThanOrEqual(450);
	expect(new Set(holds).size).toBe(4);
	expect(holds[0]).toBeGreaterThan(holds[1]);
	expect(holds[2]).toBeGreaterThan(holds[0]);
	expect(holds[3]).toBeLessThan(holds[2]);
	expect(new Set(clears).size).toBe(4);
	expect(strokes).toMatchObject([{ ink: 'jade' }, { ink: 'jade' }, { ink: 'amber' }, { ink: 'amber' }]);
});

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

it('seats the diagonal, counter-sweep, rising and tight strokes by the count', () => {
	const delays = [1, 2, 3, 4].map(depth => {
		const cells = engraving(Array.from({ length: 42 }, (_, i) => ({ reel: i % 6, row: 1 + Math.floor(i / 6) })), depth);
		for (const { delay } of cells) {
			expect(matchPhase(delay, delay)).toBe(0);
			expect(lift(matchPhase(delay + .25 / 1.42, delay))).toBeCloseTo(1);
			expect(matchPhase(1, delay)).toBe(1);
		}
		return cells.map(cell => cell.delay);
	});
	expect(delays[0][0]).toBeLessThan(delays[0][41]);
	expect(delays[1][0]).toBeGreaterThan(delays[1][5]);
	expect(delays[2][0]).toBeGreaterThan(delays[2][36]);
	expect(Math.max(...delays[3])).toBeLessThan(.08);
});
