import { describe, expect, it } from 'vitest';
import type { Round, SessionState, BaseBookEvent } from 'studio-slot-core';
import { createRoundResults, resultKind } from '../src/game/round-results';

const round: Round = { betID: 7, amount: 200_000, payout: 125_000, payoutMultiplier: 99, active: true, mode: 'ante', state: [] };
const snapshot = (status: SessionState<BaseBookEvent>['status'], pending: Round | null, amount: number) => ({
	status, round: pending, balance: { amount, currency: 'USD' }, resumed: false,
});

describe('round results', () => {
	it.each([
		[{ payout: 200, net: 100 }, 'profit'],
		[{ payout: 100, net: 0 }, 'even'],
		[{ payout: 60, net: -40 }, 'partial'],
		[{ payout: 0, net: -100 }, 'empty'],
	] as const)('maps settled payout and net %j to %s without rounding', (amounts, expected) => {
		expect(resultKind(amounts)).toBe(expected);
	});
	it('reports the confirmed balance and paid cost once, after a failed settlement is retried', () => {
		const record = createRoundResults();
		const observe = (s: ReturnType<typeof snapshot>) => record(s, () => 2, 900_000);
		expect(observe(snapshot('playing', round, 9_600_000))).toBeUndefined();
		expect(observe(snapshot('error', round, 9_600_000))).toBeUndefined();
		expect(observe(snapshot('settling', round, 9_725_000))).toBeUndefined();
		expect(observe(snapshot('ready', null, 9_725_000))).toEqual({ stake: 400_000, payout: 125_000, net: -275_000, balance: 9_725_000 });
		expect(observe(snapshot('ready', null, 10_000_000))).toBeUndefined();
	});

	it('handles a zero payout and an identical later outcome without deduplicating by amount', () => {
		const record = createRoundResults();
		const observe = (s: ReturnType<typeof snapshot>) => record(s, () => 1, 900_000);
		for (const betID of [1, 2]) {
			observe(snapshot('betting', null, 10_000_000));
			observe(snapshot('playing', { ...round, betID, active: false, payout: 0 }, 9_800_000));
			expect(observe(snapshot('ready', null, 9_800_000))).toEqual({ stake: 200_000, payout: 0, net: -200_000, balance: 9_800_000 });
		}
	});

	it('keeps unique reported winners and the original bonus trigger in the settled receipt', () => {
		const observe = createRoundResults();
		const state = [
			{ index: 0, type: 'winInfo', wins: [{ symbol: 'L4' }, { symbol: 'H1' }] },
			{ index: 1, type: 'winInfo', wins: [{ symbol: 'L4' }, {}] },
			{ index: 2, type: 'freeSpinTrigger', totalFs: 10 },
			{ index: 3, type: 'freeSpinRetrigger', totalFs: 15 },
		];
		observe(snapshot('playing', { ...round, state }, 9_800_000), () => 1, 200_000);
		expect(observe(snapshot('ready', null, 9_925_000), () => 1, 200_000)).toMatchObject({
			winningSymbols: ['L4', 'H1'], bonusSpins: 10,
		});
	});

	it('does not report a failed request that never returned a round', () => {
		const observe = createRoundResults();
		observe(snapshot('betting', null, 10_000_000), () => 1, 900_000);
		expect(observe(snapshot('ready', null, 10_000_000), () => 1, 900_000)).toBeUndefined();
	});
});
