import { describe, expect, it } from 'vitest';
import { render } from 'svelte/server';
import { createI18n } from 'studio-slot-core';
import type { SlotController } from 'studio-slot-game';
import { GAME } from '../src/generated/game';
import BonusMenu from '../src/game/BonusMenu.svelte';
import { buyCards, buyModes, isBonusOffered, type BuyMode } from '../src/game/presentation';
import { messages, social } from '../src/i18n';

const i18n = createI18n({ messages, social }, 'en', false);

function menu(modes: BuyMode[], balance: number) {
	const controller = {
		config: { game: GAME }, i18n, canBet: true,
		betAmount: 1_000_000, session: { balance: { amount: balance } },
		modeCost: (mode: BuyMode) => GAME.betModes[mode].cost,
		totalCost: (mode: BuyMode) => GAME.betModes[mode].cost * 1_000_000,
		money: (amount: number) => `${amount / 1_000_000} test-credit`,
	} as unknown as SlotController;
	return render(BonusMenu, { props: {
		controller, open: true, modes, selected: null,
		canSelect: () => true, onclose: () => {}, onselect: () => {}, onconfirm: () => {},
	} }).body;
}

describe('bonus menu', () => {
	it('renders four choices when all three purchases are offered', () => {
		expect(buyModes).toEqual(['bribe', 'decree', 'toadpocalypse']);
		expect(new Set(Object.values(buyCards).map((card) => card.art)).size).toBe(buyModes.length);
		const html = menu(buyModes, 1_000_000_000);
		expect(html.match(/<article\b/g)).toHaveLength(4);
		expect(html).toContain('See free spin awards');
		expect(html).not.toContain(GAME.betModes.backfire.label);
		expect(html).not.toContain(GAME.betModes.ante.label);
	});

	it('renders only offered cards, with a priced, explicit buy or review action', () => {
		const html = menu(['bribe'], 200_000_000);
		expect(html).toContain(GAME.betModes.bribe.label);
		expect(html).not.toContain(GAME.betModes.backfire.label);
		expect(html).toContain(`${GAME.betModes.bribe.cost} test-credit`);
		expect(html).toContain('Hexbooks anywhere on the board trigger Hex Hour');
		expect(html).toMatch(/no Hexbooks are needed/i);
		expect(html).toContain(__STUDIO_DEMO__ ? '>Buy</button>' : '>Review</button>');
	});

	it('shows insufficient balance without blocking the natural rules', () => {
		const html = menu(['bribe'], 0);
		expect(html).toContain('Not enough balance for this bonus.');
		expect(html.match(/<button[^>]*disabled[^>]*>/g)).toHaveLength(1);
		expect(html).toContain('See free spin awards');
	});

	it('discloses starting state and the distinguishing guarantee for the new buys', () => {
		expect(menu(['decree'], 1_000_000_000)).toMatch(/<dd[^>]*>10<\/dd>.*<dd[^>]*>2<\/dd>.*<dd[^>]*>6×6<\/dd>.*<dd[^>]*>15<\/dd>/s);
		expect(menu(['toadpocalypse'], 1_000_000_000)).toMatch(/<dd[^>]*>7<\/dd>.*<dd[^>]*>3<\/dd>.*<dd[^>]*>6×7<\/dd>.*<dd[^>]*>0<\/dd>/s);
		expect(i18n.t(buyCards.toadpocalypse.detail)).toMatch(/guaranteed Toad Storm.*Crown Toad.*every winning spin/s);
	});

	it('honors a nonempty session mode list and disables premium modes under the jurisdiction restriction', () => {
		const offers = [{ mode: 'BASE' }, { mode: 'DECREE' }];
		expect(isBonusOffered('decree', offers, false)).toBe(true);
		expect(isBonusOffered('toadpocalypse', offers, false)).toBe(false);
		expect(isBonusOffered('decree', offers, true)).toBe(false);
		expect(isBonusOffered('ante', [{ mode: 'ante' }], true)).toBe(false);
		expect(isBonusOffered('bribe', [], false)).toBe(true);
	});
});
