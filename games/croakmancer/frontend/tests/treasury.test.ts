import { expect, it } from 'vitest';
import { createManualClock } from 'studio-slot-animation';
import type { PresenterContext } from 'studio-slot-game';
import { courtOf } from '../src/game/court.svelte';
import { chooseUncoveredSymbol, handlers, hoardPayout } from '../src/game/handlers';

it('shows the accepted purchase cost without marking a partial return as earned', async () => {
	const { ctx, state, abort, clock } = setup();
	Object.assign(ctx, {
		config: { game: { betModes: { toadpocalypse: { cost: 835, isBuyBonus: true } } } },
		i18n: { t: (key: string) => key },
		money: (amount: number) => (amount / 1_000_000).toFixed(2),
		sound: { duckMusic() { throw new Error('Music duck after cancellation'); }, unduckMusic() {} },
	});
	const closing = handlers.freeSpinEnd!({ type: 'freeSpinEnd', index: 124, amount: 40940, winLevel: 0 }, ctx);
	const card = state.takeover;
	abort.abort();
	await closing;
	expect(card?.exit?.stats).toContainEqual(['roundStake', '835.00']);
	expect(card?.spins).toBe('409.40');
	expect(card?.exit?.earned).toBe(false);
	expect(state.takeover).toBeNull();
	expect(clock.pending).toBe(0);
});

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

it('keeps each plate, Hoard term, recorded factor and result distinct in 15098', async () => {
	const { ctx, state, clock, abort, sounds } = setup();
	ctx.money = amount => (amount / 1_000_000).toFixed(2);
	const crown = { reel: 5, row: 7, plate: 5 } as const;
	const played = handlers.toadMultiply!({
		type: 'toadMultiply', index: 69, crown, baseWin: 50, multiplier: 42,
		toads: [{ reel: 2, row: 6, plate: 2 }, { reel: 4, row: 5, plate: 25 }, crown],
		plates: 32, hoard: 10, win: 2100,
	}, { ...ctx, i18n: { t: () => '10 Hoard' } } as unknown as PresenterContext);
	expect(state.equation).toMatchObject({
		terms: ['2', '25', '5', '10 Hoard'], base: '0.50', multiplier: 42, result: '21.00', shown: 0,
	});
	clock.advance(270);
	await Promise.resolve();
	abort.abort();
	await played;
	expect(state.equation).toBeNull();
	expect(state.flights).toEqual([]);
	expect(sounds).not.toContain('plate_land');
	expect(sounds).not.toContain('plate_ring');
	expect(clock.pending).toBe(0);
});

it('echoes each plate pitch at contact without retuning the next cue', async () => {
	const { ctx, state, clock } = setup();
	const hits: number[] = [];
	const tones: number[] = [];
	ctx.money = String;
	Object.assign(ctx.sound, { rate: .9, play(name: string) {
		if (name === 'plate_land') hits.push(ctx.sound.rate);
		if (name === 'plate_ring') tones.push(ctx.sound.rate);
	} });
	const crown = { reel: 5, row: 7, plate: 5 } as const;
	const playing = handlers.toadMultiply!({
		type: 'toadMultiply', index: 69, crown, baseWin: 50, multiplier: 42,
		toads: [{ reel: 2, row: 6, plate: 2 }, { reel: 4, row: 5, plate: 25 }, crown],
		plates: 32, hoard: 10, win: 2100,
	}, { ...ctx, i18n: { t: () => '10 Hoard' } } as unknown as PresenterContext);
	expect(hits).toHaveLength(0);
	for (let i = 0; i < 100 && state.equation; i++) {
		clock.advance(100);
		await Promise.resolve();
	}
	await playing;
	expect(hits).toHaveLength(3);
	expect(tones).toEqual(hits);
	expect(hits[0]).toBeCloseTo(.95352, 4);
	expect(hits[1]).toBeCloseTo(1.07029, 4);
	expect(hits[2]).toBeGreaterThan(hits[0]);
	expect(hits[2]).toBeLessThan(hits[1]);
	expect(ctx.sound.rate).toBe(.9);
});

it('flushes a transfer on clock skip without a late sound or a pending credit', async () => {
	const { ctx, state, clock, sounds } = setup();
	const playing = hoardPayout(payout, ctx);
	clock.advance(350);
	clock.instant = true;
	clock.advance(20);
	await playing;
	expect(state.transfer).toBeNull();
	expect(state.creditAt).toBeNull();
	expect(clock.pending).toBe(0);
	expect(sounds).toEqual(['vault_key']);
});

it('banks the Crown Toad on Spin 1 and leaves the grid free of sticky toads on held spins', async () => {
	const { ctx, state, clock, sounds } = setup();
	const replaced: { reel: number; row: number; name: string }[] = [];
	Object.assign(ctx, {
		i18n: { t: (key: string, v?: Record<string, string | number>) => (v?.plate ? `${key}:${v.plate}` : key) },
		reels: {
			visibleSymbols: () => Array.from({ length: 6 }, () => Array.from({ length: 7 }, () => 'L1')),
			replace: (pos: { reel: number; row: number }, name: string) => { replaced.push({ ...pos, name }); },
		},
	});
	await handlers.crownToad!({
		type: 'crownToad', index: 8, phase: 'crowned', position: { reel: 2, row: 4 }, plate: 25, covered: null,
	}, ctx);
	expect(state.crownPlate).toBe(25);
	expect(sounds).toEqual(['spell_good']);
	expect(state.callout?.text).toBe('crownToadCallout:25');
	expect(state.callout?.tone).toBe('gold');
	expect(replaced).toEqual([{ reel: 2, row: 4, name: 'T' }]);
	clock.advance(1600);
	await Promise.resolve();
	expect(state.callout).toBeNull();

	await handlers.crownToad!({
		type: 'crownToad', index: 20, phase: 'held', position: { reel: 2, row: 7 }, plate: 25, covered: 'L4',
	}, ctx);
	expect(state.crownPlate).toBe(25);
	expect(sounds).toEqual(['spell_good']);
	expect(state.callout).toBeNull();
	expect(replaced).toHaveLength(1);

	state.resetBonus();
	expect(state.crownPlate).toBeNull();
	expect(clock.pending).toBe(0);
});

it('chooses a conflict-free symbol for the held Crown Toad cell without breaking Fireball, Transmute, or scatter counts', () => {
	const board = Array.from({ length: 6 }, () => [
		{ name: 'L1' },
		{ name: 'L2' }, { name: 'L2' }, { name: 'L3' }, { name: 'L4' }, { name: 'H2' }, { name: 'H4' }, { name: 'L2' },
		{ name: 'L1' },
	]);
	// Transmute L2 -> H2 conflicts with covered L2: must pick a non-winning premium that isn't H2.
	const pickedTransmute = chooseUncoveredSymbol(
		board,
		{ index: 62, type: 'crownToad', phase: 'held', position: { reel: 5, row: 7 }, plate: 5, covered: 'L2' },
		[
			{ index: 62, type: 'crownToad' },
			{ index: 63, type: 'spellCast', spell: 'transmute', source: 'hexWheel', gameType: 'freegame', positions: [], transmute: { from: 'L2', to: 'H2' }, guaranteed: false, combo: false, comboIndex: null } as never,
			{ index: 66, type: 'winInfo', totalWin: 50, wins: [{ symbol: 'H4', win: 50, positions: [] }] } as never,
		],
	);
	expect(['H1', 'H3', 'H5']).toContain(pickedTransmute);

	// Fireball conflicts with any covered low symbol: must pick a premium.
	const pickedFireball = chooseUncoveredSymbol(
		board,
		{ index: 74, type: 'crownToad', phase: 'held', position: { reel: 5, row: 7 }, plate: 5, covered: 'L4' },
		[
			{ index: 75, type: 'spellCast', spell: 'fireball', source: 'hexWheel', gameType: 'freegame', positions: [], transmute: null, guaranteed: false, combo: false, comboIndex: null } as never,
		],
	);
	expect(['H1', 'H2', 'H3', 'H4', 'H5']).toContain(pickedFireball);

	// Safe covered premium with no conflict is kept verbatim.
	const kept = chooseUncoveredSymbol(
		board,
		{ index: 55, type: 'crownToad', phase: 'held', position: { reel: 5, row: 7 }, plate: 5, covered: 'H1' },
		[],
	);
	expect(kept).toBe('H1');
});
