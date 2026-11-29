import { describe, expect, it } from 'vitest';
import { createI18n } from 'studio-slot-core';
import { GAME } from '../src/generated/game';
import { buyCards, isBonusOffered } from '../src/game/presentation';
import { messages, social } from '../src/i18n';

const i18n = createI18n({ messages, social }, 'en', false);

describe('bonus menu', () => {
	it('has a distinct identity for every configured non-base mode', () => {
		const ids = Object.keys(buyCards);
		expect(ids.slice().sort()).toEqual(Object.keys(GAME.betModes).filter((id) => id !== 'base').sort());
		expect(new Set(Object.values(buyCards).map((card) => card.art)).size).toBe(ids.length);
	});

	it('discloses starting state and the distinguishing guarantee for the new buys', () => {
		expect(i18n.t(buyCards.decree.description)).toMatch(/10 spins.*[Ss]tage 2.*6×6.*6 candles.*Hoard: 15/s);
		expect(i18n.t(buyCards.toadpocalypse.description)).toMatch(/7 spins.*[Ss]tage 3.*6×7.*9 candles.*Hoard: 0/s);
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
