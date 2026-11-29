/**
 * Book contract tests against real SDK books exported by `studio fixtures` (src/fixtures/books.json):
 * every event type has a handler and passes its guard; event order and payouts are consistent.
 */
import { describe, expect, it } from 'vitest';
import { STANDARD_EVENT_GUARDS, STANDARD_EVENT_TYPES, createBookPlayer, type BaseBookEvent } from 'studio-slot-core';
import { guards } from '../src/game/events';
import { handlers } from '../src/game/handlers';
import { GAME } from '../src/generated/game';

import data from '../src/fixtures/books.json';

interface FixtureBook {
	label: string;
	book: { payoutMultiplier: number; events: BaseBookEvent[] };
}
const modes: Record<string, FixtureBook[]> = data.modes;

describe('fixture books', () => {
	const known = new Set<string>([...STANDARD_EVENT_TYPES, ...Object.keys(handlers)]);
	const books = Object.values(modes).flat();

	it('contains books for every configured mode', () => {
		expect(Object.keys(modes).sort()).toEqual(Object.keys(GAME.betModes).sort());
		for (const [mode, list] of Object.entries(modes)) expect(list.length, mode).toBeGreaterThan(0);
	});

	it.each(books.map((b) => [b.label, b.book] as const))('%s book is well formed and fully handled', async (_label, book) => {
		expect(book.events[0].type).toBe('reveal');
		expect(book.events.at(-1)?.type).toBe('finalWin');
		expect((book.events.at(-1) as unknown as { amount: number }).amount).toBe(book.payoutMultiplier);
		book.events.forEach((e, i) => expect(e.index).toBe(i));
		const seen: string[] = [];
		const noop = Object.fromEntries([...known].map((t) => [t, () => void seen.push(t)]));
		const player = createBookPlayer(noop as never, { guards: { ...STANDARD_EVENT_GUARDS, ...guards }, unknownEvents: 'throw' });
		await player.play(book.events, null);
		expect(seen).toHaveLength(book.events.length);
	});
});
