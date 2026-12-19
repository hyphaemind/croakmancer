/** Rule copy is generated from game.yaml numbers (vite.config.ts mechanics() + generated GAME), never hand-typed. */
import { describe, expect, it } from 'vitest';
import { createI18n } from 'studio-slot-core';
import { GAME } from '../src/generated/game';
import { messages, social } from '../src/i18n';
import { candlesFor, M, rules, spellEffect, stageRewards, triggerTable } from '../src/game/rules';

const i18n = createI18n({ messages, social }, 'en', false);
const t = (k: string, v?: Record<string, string | number>) => i18n.t(k, v);

describe('rules from game.yaml', () => {
	it('trigger table follows the free spin triggers', () => {
		const table = triggerTable();
		for (const row of table) {
			const books = parseInt(row.books, 10);
			expect(GAME.freeSpins.basegame[String(books) as keyof typeof GAME.freeSpins.basegame]).toBe(row.spins);
		}
		expect(table.at(-1)?.books.endsWith('+')).toBe(true);
	});

	it('distinguishes normal Hex Hour entry, bought entry and retriggers', () => {
		const section = rules(t).find((rule) => rule.heading === 'Hex Hour');
		expect(section?.text).toContain('In normal play, Hexbooks anywhere on the board trigger Hex Hour: 4 Hexbooks award 10 spins, 5 Hexbooks award 12 spins and 6+ Hexbooks award 15 spins.');
		expect(section?.text).toContain(`Buying ${GAME.betModes.bribe.label} starts Hex Hour immediately with ${M.buyStarts.bribe.spins} spins; no Hexbooks are needed.`);
		expect(section?.text).toContain('During Hex Hour, 3 or more Hexbooks at the end of a spin add 5 spins.');
	});

	it('keeps the general Toad Storm range but raises the minimum on the last stage', () => {
		expect(spellEffect('toadStorm', t)).toMatch(/^1 to 3 Hex Toads/);
		expect(spellEffect('toadStorm', t, 2)).toMatch(/^1 to 3 Hex Toads/);
		expect(spellEffect('toadStorm', t, 3)).toMatch(/^2 to 3 Hex Toads/);
	});

	it('stage rewards use the backfire numbers', () => {
		for (const stage of [1, 2, 3]) {
			const text = stageRewards(stage, t).join(' ');
			expect(text).toContain(`+${M.backfire.extraSpins}`);
			const rows = M.backfire.rows[String(stage)];
			if (rows !== M.backfire.rows[String(stage - 1)]) expect(text).toContain(`${GAME.board.reels}x${rows}`);
		}
		expect([1, 2, 3].map(candlesFor)).toEqual([1, 2, 3].map((s) => M.backfire.thresholds[String(s)]));
	});

	it('rules mention the plate range, candle maximum and every spell', () => {
		const text = rules(t).map((r) => `${r.heading} ${r.text}`).join(' ');
		expect(text).toContain(`x${M.hexWheel.plates[0]}`);
		expect(text).toContain(`x${M.hexWheel.plates.at(-1)}`);
		expect(text).toContain(`up to ${M.backfire.maxCharges}`);
		for (const spell of M.hexWheel.spells) expect(text).toContain(t(`spell_${spell}`));
		expect(text).not.toMatch(/\{\w+\}/);
	});
});
