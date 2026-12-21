import { afterEach, describe, expect, it, vi } from 'vitest';
import { render } from 'svelte/server';
import { createManualClock } from 'studio-slot-animation';
import { createI18n, formatMoney, parseLaunchParams, type BaseBookEvent, type FinalWinEvent } from 'studio-slot-core';
import { buildInfo, SlotController, type PresenterContext } from 'studio-slot-game';
import authoredSpin from '../../assets/runtime/assets/ui/W1/spin.json';
import { config } from '../src/game/config';
import { courtOf } from '../src/game/court.svelte';
import CourtDock from '../src/game/CourtDock.svelte';
import { handlers } from '../src/game/handlers';
import { courtLayout } from '../src/game/presentation';
import { BIGWIN_BEDS, roundAudio, STARTUP_AUDIO } from '../src/game/round-audio';
import SpellWheelHud from '../src/game/SpellWheelHud.svelte';
import { messages, social } from '../src/i18n';

const i18n = createI18n({ messages, social }, 'en', false);
const money = (amount: number) => formatMoney(amount, 'USD');

afterEach(() => {
	vi.unstubAllGlobals();
	vi.restoreAllMocks();
});

function wheelContext() {
	const sounds: string[] = [];
	const clock = createManualClock();
	const abort = new AbortController();
	const ctx = {
		config,
		i18n,
		money,
		clock,
		bet: 1_000_000,
		cost: 835,
		turbo: false,
		instant: false,
		presentationSignal: abort.signal,
		view: { scene: 'free', win: 0, freeSpins: { current: 1, total: 10 }, multiplier: 1, message: null },
		sound: {
			play: (name: string) => sounds.push(name),
			warm: async () => {},
		},
	} as unknown as PresenterContext;
	const state = courtOf(ctx.view);
	state.stage = 3;
	return { ctx, state, clock, sounds };
}

function renderWheelHud(court: ReturnType<typeof courtOf>) {
	const layout = courtLayout({ width: 1440, height: 900 });
	return render(SpellWheelHud, {
		props: {
			court,
			board: { x: 240, y: 120, width: 840, height: 620 },
			layout,
			bonus: true,
			portrait: false,
			split: false,
			compact: false,
			fast: false,
			reading: false,
			caption: '',
			wheelBox: { x: 240, y: 40, size: 72 },
			money,
			t: i18n.t,
			symbolArt: (id) => `assets/symbols/${id}.png`,
			symbolName: (id) => id,
		},
	}).body;
}

describe('Double Hex and guaranteed Toad Storm presentation', () => {
	it('labels guaranteed Toad Storm and preserves both Double Hex spells until the next free spin', async () => {
		vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL) => {
			if (String(input).includes('spin.json')) {
				return new Response(JSON.stringify(authoredSpin), { status: 200 });
			}
			return new Response('', { status: 404 });
		}));

		const { ctx, state, clock } = wheelContext();

		// 1. Opening guaranteed Toad Storm on stage 3 stages the large wheel card with "Guaranteed".
		const opening = handlers.spellCast!({
			index: 5,
			type: 'spellCast',
			spell: 'toadStorm',
			source: 'hexWheel',
			gameType: 'freegame',
			positions: [],
			transmute: null,
			guaranteed: true,
			combo: false,
			comboIndex: null,
		}, ctx);
		for (let i = 0; i < 50 && !state.card; i++) {
			await Promise.resolve();
			await Promise.resolve();
			clock.advance(60);
		}
		expect(state.card).toMatchObject({ spell: 'toadStorm', good: true, guaranteed: true, combo: undefined });
		const bigCardHtml = renderWheelHud(state);
		expect(bigCardHtml).toContain('>Guaranteed<');
		expect(bigCardHtml).not.toContain('>Good spell<');

		for (let i = 0; i < 25; i++) {
			clock.advance(60);
			await Promise.resolve();
			await Promise.resolve();
		}
		await opening;
		expect(state.wheel.mode).toBe('slot');
		expect(state.lastGuaranteed).toBe(true);
		expect(state.comboSpells).toEqual([]);
		const slotGuaranteedHtml = renderWheelHud(state);
		expect(slotGuaranteedHtml).toContain('>Guaranteed<');
		expect(slotGuaranteedHtml).toContain('Toad Storm');

		// 2. Double Hex spin on the same stage announces 1/2 then 2/2 and keeps both spells visible on the tag.
		const combo1 = handlers.spellCast!({
			index: 15,
			type: 'spellCast',
			spell: 'fireball',
			source: 'hexWheel',
			gameType: 'freegame',
			positions: [],
			transmute: null,
			guaranteed: false,
			combo: true,
			comboIndex: 0,
		}, ctx);
		for (let i = 0; i < 20; i++) {
			await Promise.resolve();
			await Promise.resolve();
			clock.advance(60);
		}
		await combo1;
		expect(state.lastGuaranteed).toBe(false);
		expect(state.comboSpells).toEqual(['fireball']);
		expect(state.callout).toMatchObject({ text: 'Double Hex · 1/2 Fireball', tone: 'gold' });

		const combo2 = handlers.spellCast!({
			index: 19,
			type: 'spellCast',
			spell: 'toadStorm',
			source: 'hexWheel',
			gameType: 'freegame',
			positions: [],
			transmute: null,
			guaranteed: false,
			combo: true,
			comboIndex: 1,
		}, ctx);
		for (let i = 0; i < 20; i++) {
			await Promise.resolve();
			await Promise.resolve();
			clock.advance(60);
		}
		await combo2;
		expect(state.comboSpells).toEqual(['fireball', 'toadStorm']);
		expect(state.callout).toMatchObject({ text: 'Double Hex · 2/2 Toad Storm', tone: 'gold' });

		const comboHtml = renderWheelHud(state);
		expect(comboHtml).toContain('>2× Hex<');
		expect(comboHtml).toContain('Fireball + Toad Storm');
		expect(comboHtml).toContain('data-emblem="fireball"');
		expect(comboHtml).toContain('data-emblem="toadStorm"');

		// 3. Starting the next free spin clears combo and guaranteed flags.
		handlers.updateFreeSpin!({ index: 30, type: 'updateFreeSpin', amount: 2, total: 10 }, ctx);
		expect(state.comboSpells).toEqual([]);
		expect(state.lastGuaranteed).toBe(false);
		clock.advance(1500);
		await Promise.resolve();
		expect(state.callout).toBeNull();
	});
});

describe('lazy audio pre-warming bank', () => {
	it('keeps core startup cue ordering and warms hexbook_drop_1..3 with procedural fallbacks', () => {
		expect(STARTUP_AUDIO.slice(0, 6)).toEqual(['music_base', 'page_turn', 'cast_rune', 'seal_wood', 'seal_ivory', 'match_glass']);
		for (const cue of ['hexbook_drop_1', 'hexbook_drop_2', 'hexbook_drop_3'] as const) {
			expect(STARTUP_AUDIO).toContain(cue);
			expect(config.sounds[cue]?.src).toEqual([expect.stringMatching(/\.ogg$/), expect.stringMatching(/\.m4a$/)]);
		}
	});

	it('warms Big Win beds on >=10x rounds and every stageUp music layer in Hex Hour', () => {
		const lowBase: FinalWinEvent[] = [{ index: 0, type: 'finalWin', amount: 200 }];
		const lowCues = roundAudio(lowBase);
		for (const bed of BIGWIN_BEDS) expect(lowCues).not.toContain(bed);

		const bigBase: FinalWinEvent[] = [{ index: 0, type: 'finalWin', amount: 1500 }];
		const bigCues = roundAudio(bigBase);
		for (const bed of BIGWIN_BEDS) expect(bigCues).toContain(bed);

		const bonusProgression = [
			{ index: 1, type: 'hexHourStart', stage: 0 },
			{ index: 20, type: 'stageUp', stage: 1 },
			{ index: 40, type: 'stageUp', stage: 2 },
			{ index: 60, type: 'stageUp', stage: 3 },
			{ index: 80, type: 'finalWin', amount: 12000 },
		] as unknown as BaseBookEvent[];
		const bonusCues = roundAudio(bonusProgression);
		expect(bonusCues).toEqual(expect.arrayContaining(['music_free', 'music_stage1', 'music_stage2', 'music_stage3', ...BIGWIN_BEDS]));
		expect(bonusCues.filter((c) => c === 'music_stage2')).toHaveLength(1);
	});
});

describe('Game Info paytable and bet modes', () => {
	it('sorts scatter paytable descending with 12+ formatting, symbol notes, and accurate RGS mode descriptions', () => {
		const info = buildInfo(config, i18n.t, money, 1_000_000, (mode) => config.game.betModes[mode]?.cost ?? 1);
		const king = info.paytable.find((entry) => entry.id === 'H1');
		expect(king?.pays).toEqual([
			{ count: '12+ anywhere', amount: '$50.00' },
			{ count: '10–11 anywhere', amount: '$25.00' },
			{ count: '8–9 anywhere', amount: '$10.00' },
		]);

		const hexbook = info.paytable.find((entry) => entry.id === 'S');
		const hexToad = info.paytable.find((entry) => entry.id === 'T');
		expect(hexbook?.note).toContain('Hex Hour');
		expect(hexToad?.note).toContain('Toad Storm');

		const baseMode = info.modes.find((mode) => mode.cost.startsWith('1x'));
		const anteMode = info.modes.find((mode) => mode.cost.startsWith('1.25x'));
		const bribeMode = info.modes.find((mode) => mode.cost.startsWith('120x'));
		expect(baseMode?.name).toBe('Regular Cast');
		expect(anteMode?.name).toBe('Royal Petition');
		expect(anteMode?.description).not.toContain('Starts the feature directly');
		expect(anteMode?.description).toContain('1.25×');
		expect(bribeMode?.description).toContain('Starts the feature directly at 120x');
	});
});

describe('Autoplay remaining counter and final-spin slam-stop', () => {
	it('decrements autoplayRemaining before each spin so the final spin allows reel slam-stop', async () => {
		const controller = new SlotController({
			config,
			launch: parseLaunchParams(''),
			transport: null,
			production: false,
			silent: true,
		});
		controller.session = { status: 'ready' } as SlotController['session'];
		(controller as unknown as { gameSession: { isBusy: boolean } }).gameSession = { isBusy: false };
		controller.ui.turbo = true;

		const remainingDuringSpin: number[] = [];
		vi.spyOn(controller, 'spin').mockImplementation(async () => {
			remainingDuringSpin.push(controller.ui.autoplayRemaining);
			return true;
		});

		await controller.autoplay(3);
		expect(remainingDuringSpin).toEqual([2, 1, 0]);
		expect(controller.ui.autoplayRemaining).toBe(0);

		const makeDock = (autoplayRemaining: number) => render(CourtDock, {
			props: {
				controller: {
					config,
					i18n,
					betLevels: [1_000_000],
					money,
					view: { scene: 'base', freeSpins: null },
					ui: { layout: courtLayout({ width: 1440, height: 900 }), autoplayRemaining, reelsMoving: true, muted: false, turbo: false },
					session: { balance: { amount: 1_000_000_000, currency: 'USD' }, betLevelIndex: 0, jurisdiction: {} },
					sound: { play: () => {} },
					stepBet: () => {},
					toggleSound: () => {},
					toggleTurbo: () => {},
				} as unknown as SlotController,
				demo: true,
				castAmount: '$1.00',
				payout: '$0.00',
				hasWin: false,
				running: true,
				payoutHighlighted: false,
				ante: false,
				feature: true,
				petition: true,
				blocked: false,
				onspin: () => {},
				onamount: () => {},
				onmenu: () => {},
				onbonus: () => {},
				onauto: () => {},
				onpetition: () => {},
			},
		}).body;

		expect(makeDock(2)).toContain('aria-label="Stop autoplay after this cast"');
		expect(makeDock(2)).toContain('>2<');
		expect(makeDock(0)).toContain('aria-label="Stop reels"');
		expect(makeDock(0)).not.toContain('Stop autoplay after this cast');
	});
});
