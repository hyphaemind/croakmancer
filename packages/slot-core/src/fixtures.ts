/**
 * In-memory transport for Storybook stories and unit tests ONLY.
 *
 * It plays pre-recorded SDK books (exported by `studio fixtures <id>` from the real publish files), keeps
 * a fake balance and implements the RGS rules (single active round, zero-win rounds closed by /play,
 * end-round only for active rounds, ERR_IPB). `selectTransport` refuses it whenever launch parameters
 * for a real session are present, and production builds never import it (see games/<id>/frontend).
 */
import type { AuthenticateResult, BaseBookEvent, Balance, Book, PlayResult, ReplayResult, Round } from './types';
import { DEFAULT_JURISDICTION } from './types';
import { RgsError, type RgsTransport } from './rgs';

export const FIXTURE_MARKER = 'STUDIO_FIXTURE_TRANSPORT';

export interface FixtureOptions<TEvent extends BaseBookEvent> {
	books: Record<string, Book<TEvent>[]>; // complete mode, or its opening prefix when using loadBooks
	/** Return the complete ordered mode, including any opening prefix. */
	loadBooks?: (mode: string) => Promise<Book<TEvent>[]>;
	/** Load one position without fetching every book in the mode. Opening books still take precedence. */
	indexedBooks?: {
		counts: Readonly<Record<string, number>>;
		load: (mode: string, index: number) => Promise<Book<TEvent>>;
		find: (mode: string, id: string) => Promise<Book<TEvent> | undefined>;
	};
	modeCosts: Record<string, number>;
	balance?: number;
	currency?: string;
	betLevels?: number[];
	activeRound?: Round<TEvent> | null;
	failNext?: RgsError | null;
}

export class FixtureTransport<TEvent extends BaseBookEvent = BaseBookEvent> implements RgsTransport<TEvent> {
	readonly kind = 'fixture' as const;
	readonly marker = FIXTURE_MARKER;
	private balanceValue: number;
	private active: Round<TEvent> | null;
	private cursor: Record<string, number> = {};
	private nextBetId = 1;
	private fullBooks = new Map<string, Promise<Book<TEvent>[]>>();
	readonly calls: string[] = [];
	failNext: RgsError | null;

	constructor(private readonly options: FixtureOptions<TEvent>) {
		this.balanceValue = options.balance ?? 1_000_000_000;
		this.active = options.activeRound ?? null;
		this.failNext = options.failNext ?? null;
	}

	private get currency() {
		return this.options.currency ?? 'USD';
	}
	private bal(): Balance {
		return { amount: this.balanceValue, currency: this.currency };
	}
	private maybeFail() {
		if (this.failNext) {
			const e = this.failNext;
			this.failNext = null;
			throw e;
		}
	}
	/** Force the next book of `mode` (stories pick specific outcomes). */
	queue(mode: string, index: number) {
		this.cursor[mode] = index;
	}

	async authenticate(): Promise<AuthenticateResult<TEvent>> {
		this.calls.push('authenticate');
		this.maybeFail();
		const levels = this.options.betLevels ?? [100_000, 200_000, 500_000, 1_000_000, 2_000_000, 5_000_000, 10_000_000, 50_000_000, 100_000_000];
		return {
			balance: this.bal(),
			config: {
				minBet: levels[0], maxBet: levels[levels.length - 1], stepBet: levels[0], defaultBetLevel: levels[3] ?? levels[0], betLevels: levels,
				gameModes: Object.entries(this.options.modeCosts).map(([mode, costMultiplier]) => ({ mode, costMultiplier })),
			},
			jurisdiction: { ...DEFAULT_JURISDICTION, socialCasino: this.currency === 'XSC' || this.currency === 'XGC' },
			round: this.active,
		};
	}
	async balance() {
		this.calls.push('balance');
		return { balance: this.bal(), round: this.active };
	}
	private loadMode(mode: string) {
		let pending = this.fullBooks.get(mode);
		if (!pending) {
			pending = Promise.resolve().then(() => this.options.loadBooks!(mode)).catch(() => {
				this.fullBooks.delete(mode);
				throw new RgsError('NETWORK', 0, 'could not load demo rounds');
			});
			this.fullBooks.set(mode, pending);
		}
		return pending;
	}

	async play(amount: number, mode: string): Promise<PlayResult<TEvent>> {
		this.calls.push(`play:${mode}:${amount}`);
		this.maybeFail();
		if (this.active) throw new RgsError('ERR_VAL', 400, 'round already active');
		if (!Object.hasOwn(this.options.modeCosts, mode)) throw new RgsError('ERR_VAL', 400, 'unknown mode');
		const cost = this.options.modeCosts[mode];
		const debit = Math.round(amount * cost);
		if (debit > this.balanceValue) throw new RgsError('ERR_IPB', 400, 'insufficient balance');
		let books = this.options.books[mode];
		const indexed = this.options.indexedBooks;
		if (!indexed && this.options.loadBooks && (this.cursor[mode] ?? 0) >= (books?.length ?? 0)) {
			books = await this.loadMode(mode);
			// Another caller can have opened or paid for a round while the chunk was loading.
			if (this.active) throw new RgsError('ERR_VAL', 400, 'round already active');
			if (debit > this.balanceValue) throw new RgsError('ERR_IPB', 400, 'insufficient balance');
		}
		const count = indexed?.counts[mode] ?? books?.length ?? 0;
		if (!count) throw new RgsError('ERR_VAL', 400, 'unknown mode');
		const i = (this.cursor[mode] ?? 0) % count;
		let book = books?.[i];
		if (!book && indexed) {
			const betId = this.nextBetId;
			book = await indexed.load(mode, i).catch(() => { throw new RgsError('NETWORK', 0, 'could not load demo round'); });
			if (this.active || betId !== this.nextBetId) throw new RgsError('ERR_VAL', 400, 'another round was played');
			if (debit > this.balanceValue) throw new RgsError('ERR_IPB', 400, 'insufficient balance');
		}
		if (!book) throw new RgsError('ERR_VAL', 400, 'unknown mode');
		this.cursor[mode] = i + 1;
		this.balanceValue -= debit;
		const payout = Math.round((amount * book.payoutMultiplier) / 100);
		const round: Round<TEvent> = {
			betID: this.nextBetId++, amount, payout, payoutMultiplier: book.payoutMultiplier / 100,
			active: payout > 0, mode, state: book.events,
		};
		this.active = round.active ? round : null;
		this.pendingPayout = payout;
		return { balance: this.bal(), round };
	}
	private pendingPayout = 0;
	async endRound() {
		this.calls.push('endRound');
		this.maybeFail();
		if (!this.active) throw new RgsError('ERR_VAL', 400, 'no active round');
		this.balanceValue += this.pendingPayout;
		this.pendingPayout = 0;
		this.active = null;
		return { balance: this.bal() };
	}
	async event(value: string) {
		this.calls.push(`event:${value}`);
		if (this.active) this.active = { ...this.active, event: value };
		return { event: value };
	}
	async replay(_game: string, _version: string, mode: string, event: string): Promise<ReplayResult<TEvent>> {
		this.calls.push(`replay:${mode}:${event}`);
		this.maybeFail();
		const matches = (b: Book<TEvent>) => String(b.id) === event;
		let book = Object.hasOwn(this.options.books, mode) ? this.options.books[mode].find(matches) : undefined;
		if (!book && this.options.indexedBooks && Object.hasOwn(this.options.modeCosts, mode)) {
			book = await this.options.indexedBooks.find(mode, event).catch(() => { throw new RgsError('NETWORK', 0, 'could not load demo replay'); });
		}
		if (!book && this.options.loadBooks && Object.hasOwn(this.options.modeCosts, mode)) {
			book = (await this.loadMode(mode)).find(matches);
		}
		if (!book) throw new RgsError('NOT_FOUND', 404, 'unknown event');
		return { payoutMultiplier: book.payoutMultiplier / 100, costMultiplier: this.options.modeCosts[mode] ?? 1, state: book.events };
	}
}
