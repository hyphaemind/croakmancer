import { expect, it } from 'vitest';
import { Texture, type Ticker } from 'pixi.js';
import { createManualClock } from 'studio-slot-animation';
import { ReelSet, type RefillDrop } from '../src/reels';
import type { SymbolTextureSet } from '../src/symbols';

it.each([false, true])('respects top padding, survivor order and drop distance with custom refill=%s', async continuous => {
	const clock = createManualClock();
	const textures = { glowTexture: Texture.WHITE, get: () => Texture.WHITE, styles: {} } as unknown as SymbolTextureSet;
	const set = new ReelSet(textures, { reels: 1, rows: 4, cellWidth: 80, cellHeight: 100, padding: true, filler: ['L'] },
		clock, { add() {} } as unknown as Ticker);
	const board = ['pad', 'A', 'B', 'C', 'D', 'bottom'].map(name => ({ name }));
	set.setBoard([board]);
	const first = set.view({ reel: 0, row: 1 });
	const drops: RefillDrop[] = [];
	await set.tumble([{ reel: 0, row: 2 }, { reel: 0, row: 4 }], [[{ name: 'next' }, { name: 'new' }]],
		undefined, undefined, { clear: 0, fall: 0, refill: continuous ? async moves => { drops.push(...moves); } : undefined });
	expect(set.visibleSymbols()).toEqual([['new', 'pad', 'A', 'C']]);
	expect(set.view({ reel: 0, row: 0 })?.id).toBe('next');
	expect(set.view({ reel: 0, row: 3 })?.y).toBe(200);
	if (continuous) {
		expect(set.view({ reel: 0, row: 3 })).toBe(first);
		expect(drops.map(d => d.from)).toEqual([-1, 0, 1, 3]);
	}
	expect(clock.pending).toBe(0);
});
