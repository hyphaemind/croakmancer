import { describe, expect, it } from 'vitest';
import type { RevealEvent, TumbleBoardEvent } from 'studio-slot-core';
import { hexbookTease } from '../src/game/anticipation';

const board = [0, 1, 2, 3, 4, 5].map((reel) =>
	['S', 'L1', 'L2', 'L3', reel < 3 ? 'S' : 'L4', 'L5', 'S'].map((name) => ({ name })),
);
const reveal: RevealEvent = { index: 0, type: 'reveal', board, paddingPositions: [0, 0, 0, 0, 0, 0], anticipation: [0, 0, 0, 1, 1, 1], gameType: 'basegame' };
const tumble: TumbleBoardEvent = {
	index: 3, type: 'tumbleBoard', explodingSymbols: [{ reel: 5, row: 1 }],
	newSymbols: [[], [], [], [], [], [{ name: 'L1' }]],
};
const win = { index: 1, type: 'winInfo', totalWin: 50, wins: [] };
const update = { index: 2, type: 'updateTumbleWin', amount: 50 };
const trigger = { index: 4, type: 'freeSpinTrigger', totalFs: 10, positions: [{ reel: 0, row: 4 }, { reel: 1, row: 4 }, { reel: 2, row: 4 }, { reel: 5, row: 1 }] };
const settle = { index: 3, type: 'finalWin', amount: 0 };

describe('post-reveal Hexbook tease', () => {
	it('teases on a real follow-up tumble that drops in the fourth Hexbook', () => {
		const book = [reveal, win, update, tumble, trigger];
		expect(hexbookTease(board, book.slice(1))).toEqual([{ reel: 0, row: 4 }, { reel: 1, row: 4 }, { reel: 2, row: 4 }]);
	});

	it('does not tease if the next board beat is the round result', () => {
		const book = [reveal, settle];
		expect(hexbookTease(board, book.slice(1))).toEqual([]);
	});

	it('accepts Royal Sneeze Fireball, not Transmute or a bonus wheel event', () => {
		const spell = { index: 1, type: 'spellCast', source: 'royalSneeze', spell: 'fireball' };
		expect(hexbookTease(board, [spell])).toHaveLength(3);
		expect(hexbookTease(board, [{ ...spell, spell: 'transmute' }, tumble])).toEqual([]);
		expect(hexbookTease(board, [{ ...spell, source: 'hexWheel' }])).toEqual([]);
	});

	it('does not look across another reveal or accept four visible Hexbooks', () => {
		expect(hexbookTease(board, [reveal, tumble])).toEqual([]);
		const four = board.map((col, i) => i === 3 ? col.map((s, row) => row === 4 ? { name: 'S' } : s) : col);
		expect(hexbookTease(four, [tumble])).toEqual([]);
	});
});
