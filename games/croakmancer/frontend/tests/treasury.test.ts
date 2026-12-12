import { expect, it } from 'vitest';
import { createManualClock } from 'studio-slot-animation';
import type { PresenterContext } from 'studio-slot-game';
import { courtOf } from '../src/game/court.svelte';
import { handlers, hoardPayout } from '../src/game/handlers';

const payout = { type: 'hoardPayout', index: 122, hoard: 10, amount: 1000, capped: false } as const;

function setup(turbo = false) {
	const sounds: string[] = [];
	const abort = new AbortController();
	const clock = createManualClock();
	clock.speed = turbo ? 2.2 : 1;
	const ctx = {
		view: { scene: 'free', win: 399_400_000 }, turbo, clock, bet: 1_000_000, cost: 835,
		sound: { play: (name: string) => sounds.push(name) },
		presentationSignal: abort.signal,
	} as unknown as PresenterContext;
	const state = courtOf(ctx.view);
	state.bonusTotal = ctx.view.win;
	return { ctx, clock, state, abort, sounds };
}

it.each([false, true])('hands off one payment to the next total without crediting it, turbo=%s', async turbo => {
	const { ctx, clock, state, sounds } = setup(turbo);
	const played = hoardPayout(payout, ctx);
	clock.advance(460);
	expect(state.transfer?.amount).toBe(10_000_000);
	expect(sounds).not.toContain('vault_contact');
	clock.advance(1000);
	await played;
	expect(sounds.filter(v => v === 'vault_contact')).toHaveLength(1);
	expect(state.transfer).toBeNull();
	expect(state.bonusTotal).toBe(399_400_000);
	expect(ctx.view.win).toBe(399_400_000);
	expect(state.creditAt).toBe(123);
	const total = handlers.setTotalWin!({ type: 'setTotalWin', index: 123, amount: 40940 }, ctx);
	clock.advance(500);
	await total;
	expect(state.bonusTotal).toBe(409_400_000);
	expect(ctx.view.win).toBe(409_400_000);
	expect(state.creditAt).toBeNull();
	expect(sounds).toEqual(['vault_key', 'vault_contact']);
	expect(clock.pending).toBe(0);
});

it('uses a capped amount at the current denomination, and clears it silently on abort', async () => {
	const { ctx, clock, state, sounds, abort } = setup();
	ctx.bet = 500_000;
	const played = hoardPayout({ ...payout, amount: 250, capped: true }, ctx);
	clock.advance(420);
	expect(state.transfer?.amount).toBe(1_250_000);
	abort.abort();
	await played;
	expect(sounds).not.toContain('vault_contact');
	expect(state.transfer).toBeNull();
	expect(clock.pending).toBe(0);
});

it('keeps empty and instant payouts silent', async () => {
	const { ctx, state, sounds, clock } = setup();
	await hoardPayout({ ...payout, amount: 0 }, ctx);
	ctx.instant = true;
	await hoardPayout(payout, ctx);
	expect(state.transfer).toBeNull();
	expect(sounds).toEqual([]);
	expect(clock.pending).toBe(0);
});
