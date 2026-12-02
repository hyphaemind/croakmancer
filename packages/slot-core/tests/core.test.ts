import { describe, expect, it, vi } from 'vitest';
import {
	FixtureTransport,
	GameSession,
	HttpRgsTransport,
	RgsError,
	createBookPlayer,
	createI18n,
	auditSocialCatalog,
	findRestricted,
	formatMoney,
	parseLaunchParams,
	parseProgress,
	selectTransport,
	type BaseBookEvent,
	type Book,
	type GameDefinition,
	type PlaybackRequest,
} from '../src';

const GAME: GameDefinition = {
	id: 'test-game', title: 'Test', versions: { game: '0.1.0', math: '0.1.0', frontend: '0.1.0' },
	board: { reels: 5, rows: [3, 3, 3, 3, 3] }, winType: 'lines', paylines: [], freeSpins: { basegame: {}, freegame: {} },
	symbols: [], betModes: { base: { cost: 1, maxWin: 5000, isBuyBonus: false, label: 'base' }, bonus: { cost: 100, maxWin: 5000, isBuyBonus: true, label: 'bonus' } },
	rtp: 0.965, wincap: 5000, languages: ['en'], socialSupported: true, realMoneyApproved: false,
};

const ev = (index: number, type: string, extra: Record<string, unknown> = {}) => ({ index, type, ...extra });
const WIN: Book = { id: 1, payoutMultiplier: 250, events: [ev(0, 'reveal', { board: [[]] }), ev(1, 'updateFreeSpin', { amount: 1, total: 8 }), ev(2, 'finalWin', { amount: 250 })] };
const LOSS: Book = { id: 2, payoutMultiplier: 0, events: [ev(0, 'reveal', { board: [[]] }), ev(1, 'finalWin', { amount: 0 })] };

function setup(books: Book[], opts: Partial<ConstructorParameters<typeof FixtureTransport>[0]> = {}) {
	const transport = new FixtureTransport({ books: { base: books, bonus: books }, modeCosts: { base: 1, bonus: 100 }, ...opts });
	const played: PlaybackRequest<BaseBookEvent>[] = [];
	const session = new GameSession(transport, {
		game: GAME, language: 'en', sleep: async () => {},
		playBook: async (req) => {
			played.push(req);
			for (let i = req.resumeFrom; i < req.events.length; i++) await req.onProgress(i, req.events[i]);
		},
	});
	return { transport, session, played };
}

describe('GameSession', () => {
	it('keeps the recorded order, wraparound and payouts when loading individual books', async () => {
		const load = vi.fn(async () => LOSS);
		const { transport } = setup([WIN], {
			indexedBooks: { counts: { base: 2 }, load, find: async () => LOSS },
		});
		expect((await transport.play(1_000_000, 'base')).round.payout).toBe(2_500_000);
		await transport.endRound();
		expect(load).not.toHaveBeenCalled();
		expect((await transport.play(1_000_000, 'base')).round.payout).toBe(0);
		expect(load).toHaveBeenCalledTimes(1);
		expect(load).toHaveBeenCalledWith('base', 1);
		expect((await transport.play(1_000_000, 'base')).round.payout).toBe(2_500_000);
	});
	it('authenticates and uses RGS bet levels (never hardcoded)', async () => {
		const { session } = setup([WIN], { betLevels: [10_000_000, 20_000_000] });
		await session.start();
		expect(session.state.status).toBe('ready');
		expect(session.betLevels).toEqual([10_000_000, 20_000_000]);
	});

	it('plays a winning round and settles exactly once', async () => {
		const { session, transport } = setup([WIN]);
		await session.start();
		const before = session.state.balance!.amount;
		expect(await session.bet('base')).toBe(true);
		expect(transport.calls.filter((c) => c === 'endRound')).toHaveLength(1);
		expect(session.state.lastWin).toBe(Math.round((session.betAmount * 250) / 100));
		expect(session.state.balance!.amount).toBe(before - session.betAmount + session.state.lastWin);
		await session.settle();
		expect(transport.calls.filter((c) => c === 'endRound')).toHaveLength(1);
	});

	it('does not call end-round for a zero-win round (closed by /play)', async () => {
		const { session, transport } = setup([LOSS]);
		await session.start();
		await session.bet('base');
		expect(transport.calls).not.toContain('endRound');
		expect(session.state.status).toBe('ready');
	});

	it('rejects a second bet while one is in flight', async () => {
		const { session, transport } = setup([WIN]);
		await session.start();
		const [a, b] = await Promise.all([session.bet('base'), session.bet('base')]);
		expect([a, b].filter(Boolean)).toHaveLength(1);
		expect(transport.calls.filter((c) => c.startsWith('play:'))).toHaveLength(1);
	});

	it('blocks /play when the balance is too low (no network call)', async () => {
		const { session, transport } = setup([WIN], { balance: 50_000_000 });
		await session.start();
		expect(await session.bet('bonus')).toBe(false);
		expect(session.state.error?.kind).toBe('insufficient_balance');
		expect(transport.calls.some((c) => c.startsWith('play:'))).toBe(false);
	});

	it('maps RGS insufficient balance errors', async () => {
		const { session, transport } = setup([WIN]);
		await session.start();
		transport.failNext = new RgsError('ERR_IPB', 400, 'insufficient');
		expect(await session.bet('base')).toBe(false);
		expect(session.state.error?.kind).toBe('insufficient_balance');
		expect(session.state.status).toBe('ready');
	});

	it('records progress at checkpoint events only while the round is active', async () => {
		const { session, transport } = setup([WIN, LOSS]);
		await session.start();
		await session.bet('base');
		expect(transport.calls).toContain('event:1');
		const count = transport.calls.filter((c) => c.startsWith('event:')).length;
		await session.bet('base'); // zero-win round: inactive, nothing recorded
		expect(transport.calls.filter((c) => c.startsWith('event:')).length).toBe(count);
	});

	it('resumes an unfinished round after round.event and restores its bet amount', async () => {
		const { session, transport, played } = setup([WIN], {
			activeRound: { betID: 9, amount: 2_000_000, payout: 5_000_000, active: true, mode: 'base', event: '0', state: WIN.events },
		});
		await session.start();
		expect(played[0].resumeFrom).toBe(1);
		expect(session.betAmount).toBe(2_000_000);
		expect(transport.calls).toContain('endRound');
		expect(session.state.status).toBe('ready');
	});

	it('keeps the round open and allows a retry when end-round fails', async () => {
		const { session, transport } = setup([WIN]);
		await session.start();
		const original = transport.endRound.bind(transport);
		let fail = true;
		transport.endRound = async () => {
			if (fail) {
				fail = false;
				throw new RgsError('NETWORK', 0, 'offline');
			}
			return original();
		};
		await session.bet('base');
		expect(session.state.status).toBe('error');
		expect(session.state.error?.kind).toBe('settle_failed');
		await session.settle();
		expect(session.state.status).toBe('ready');
	});
});

describe('selectTransport', () => {
	const factories = { http: () => ({ kind: 'http' }) as never, fixture: () => ({ kind: 'fixture' }) as never };
	it('never uses fixtures when real launch parameters are present', () => {
		const launch = parseLaunchParams('?sessionID=abc&rgs_url=rgs.example.com');
		expect((selectTransport(launch, factories) as { kind: string }).kind).toBe('http');
	});
	it('uses fixtures only without any launch parameters', () => {
		expect((selectTransport(parseLaunchParams(''), factories) as { kind: string }).kind).toBe('fixture');
		expect(selectTransport(parseLaunchParams('?rgs_url=evil.example.com'), factories)).toBeNull();
	});
});

describe('launch parameters', () => {
	it('builds https URLs from bare hosts and rejects schemes', () => {
		expect(parseLaunchParams('?sessionID=s&rgs_url=rgs2.engine.io').rgsBaseUrl).toBe('https://rgs2.engine.io');
		expect(parseLaunchParams('?sessionID=s&rgs_url=https://x.io').mode).toBe('invalid');
		expect(parseLaunchParams('?sessionID=s&rgs_url=localhost:8787').rgsBaseUrl).toBe('https://localhost:8787');
		expect(parseLaunchParams('?sessionID=s&rgs_url=localhost:8787', { allowInsecureLoopback: true }).rgsBaseUrl).toBe('http://localhost:8787');
	});
	it('falls back to English and forces English in social mode', () => {
		expect(parseLaunchParams('?sessionID=s&rgs_url=a.io&lang=xx').lang).toBe('en');
		expect(parseLaunchParams('?sessionID=s&rgs_url=a.io&lang=es', { supportedLanguages: ['en', 'es'] }).lang).toBe('es');
		expect(parseLaunchParams('?sessionID=s&rgs_url=a.io&lang=es&social=true', { supportedLanguages: ['en', 'es'] }).lang).toBe('en');
	});
	it('parses replay parameters without a session', () => {
		const p = parseLaunchParams('?replay=true&game=g&version=1&mode=BASE&event=55&rgs_url=rgsd.engine.io&amount=1000000');
		expect(p.mode).toBe('replay');
		expect(p.replay).toEqual({ game: 'g', version: '1', mode: 'BASE', event: '55', amount: 1_000_000 });
	});
	it('parses progress values', () => {
		expect(parseProgress(undefined)).toBe(0);
		expect(parseProgress('4')).toBe(5);
		expect(parseProgress('junk')).toBe(0);
	});
});

describe('money', () => {
	it('formats with currency rules and exact sub-unit precision', () => {
		expect(formatMoney(1_000_000, 'USD')).toBe('$1.00');
		expect(formatMoney(10_000_000, 'JPY')).toBe('¥10');
		expect(formatMoney(1_000_000, 'XSC')).toBe('1.00 SC');
		expect(formatMoney(10_000_000, 'XGC')).toBe('10.00 GC');
		expect(formatMoney(10_000_000, 'WRW')).toBe('10.00 SC');
		expect(formatMoney(12_345, 'USD')).toBe('$0.012345');
		expect(formatMoney(1_500_000, 'BTC')).toBe('1.50 BTC');
		expect(formatMoney(1_000_000, 'KWD')).toBe('KD1.000');
	});
});

describe('book player', () => {
	it('awaits handlers in order and rejects unknown events', async () => {
		const order: string[] = [];
		const player = createBookPlayer<{ index: number; type: 'a' | 'b' }, null>({
			a: async () => {
				await new Promise((r) => setTimeout(r, 5));
				order.push('a');
			},
			b: () => {
				order.push('b');
			},
		});
		await player.play([{ index: 0, type: 'a' }, { index: 1, type: 'b' }], null);
		expect(order).toEqual(['a', 'b']);
		await expect(player.play([{ index: 0, type: 'c' as 'a' }], null)).rejects.toThrow(/No handler/);
	});
});

describe('social wording', () => {
	it('detects restricted phrases as whole words', () => {
		expect(findRestricted('Total Bet')).toContain('total bet');
		expect(findRestricted('BUY BONUS')).toContain('buy bonus');
		expect(findRestricted('Payload spinning')).toEqual([]);
	});
	it('refuses a social catalog with restricted wording', () => {
		const cfg = { messages: { en: { bet: 'BET', spin: 'SPIN' } }, social: {} };
		expect(auditSocialCatalog(cfg)).toHaveLength(1);
		expect(() => createI18n(cfg, 'en', true)).toThrow(/restricted/);
		expect(createI18n({ ...cfg, social: { bet: 'PLAY' } }, 'en', true).t('bet')).toBe('PLAY');
	});
});

describe('HttpRgsTransport', () => {
	it('preserves ERR_* codes and maps plain HTTP statuses', async () => {
		const fake = (status: number, body: string) => async () => new Response(body, { status });
		const t1 = new HttpRgsTransport('https://x', 's', fake(400, '{"error":"ERR_IPB","message":"low"}'));
		await expect(t1.play(1, 'base')).rejects.toMatchObject({ code: 'ERR_IPB', status: 400 });
		const t2 = new HttpRgsTransport('https://x', 's', fake(423, ''));
		await expect(t2.play(1, 'base')).rejects.toMatchObject({ code: 'BETS_PAUSED' });
		const t3 = new HttpRgsTransport('https://x', 's', async () => {
			throw new TypeError('offline');
		});
		await expect(t3.authenticate('en')).rejects.toMatchObject({ code: 'NETWORK' });
	});
});
