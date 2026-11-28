/**
 * RGS transports.
 *
 * `HttpRgsTransport` speaks the documented wallet API (https://stake-engine.com/docs/rgs/wallet) with the
 * same request bodies as the official ts-client (stake-engine 0.1.32). It is implemented here rather than
 * by wrapping `RGSClient` because the studio needs things the client does not expose: the ERR_* code of a
 * failed request (the client throws `new Error(data)`, losing it), the replay endpoint, http for the local
 * mock RGS, and no console output. Response types are aligned with the client's exported types.
 *
 * `FixtureTransport` (fixtures.ts) is the only non-network transport and is refused for real launches by
 * `selectTransport` in session.ts.
 */
import type { AuthenticateResult, BaseBookEvent, Balance, BetConfig, PlayResult, ReplayResult, Round } from './types';
import { DEFAULT_JURISDICTION } from './types';

export type RgsErrorCode =
	| 'ERR_VAL' | 'ERR_IPB' | 'ERR_GLE' | 'ERR_ACT' | 'ERR_GEN'
	| 'BETS_PAUSED' | 'RATE_LIMITED' | 'BAD_REQUEST' | 'NOT_FOUND' | 'NETWORK' | 'UNKNOWN';

export class RgsError extends Error {
	constructor(
		readonly code: RgsErrorCode,
		readonly status: number,
		message: string,
	) {
		super(message);
		this.name = 'RgsError';
	}
	/** Safe to retry automatically (the RGS did not take the bet). */
	get retryable() {
		return this.code === 'ERR_ACT' || this.code === 'RATE_LIMITED';
	}
}

export interface RgsTransport<TEvent extends BaseBookEvent = BaseBookEvent> {
	readonly kind: 'http' | 'fixture';
	authenticate(language: string): Promise<AuthenticateResult<TEvent>>;
	balance(): Promise<{ balance: Balance; round?: Round<TEvent> | null }>;
	play(amount: number, mode: string): Promise<PlayResult<TEvent>>;
	endRound(): Promise<{ balance: Balance }>;
	event(value: string): Promise<{ event: string }>;
	replay(game: string, version: string, mode: string, event: string): Promise<ReplayResult<TEvent>>;
}

type FetchLike = typeof fetch;

export class HttpRgsTransport<TEvent extends BaseBookEvent = BaseBookEvent> implements RgsTransport<TEvent> {
	readonly kind = 'http' as const;
	constructor(
		private readonly baseUrl: string,
		private readonly sessionID: string,
		private readonly fetchImpl: FetchLike = (...args) => fetch(...args),
		private readonly timeoutMs = 20_000,
	) {}

	private async request<T>(method: 'GET' | 'POST', path: string, body?: Record<string, unknown>): Promise<T> {
		const controller = new AbortController();
		const timer = setTimeout(() => controller.abort(), this.timeoutMs);
		let response: Response;
		try {
			response = await this.fetchImpl(`${this.baseUrl}${path}`, {
				method,
				headers: body ? { 'Content-Type': 'application/json' } : undefined,
				body: body ? JSON.stringify(body) : undefined,
				signal: controller.signal,
			});
		} catch {
			throw new RgsError('NETWORK', 0, 'Unable to reach the game server');
		} finally {
			clearTimeout(timer);
		}
		const text = await response.text();
		let data: unknown = null;
		try {
			data = text ? JSON.parse(text) : null;
		} catch {
			data = null;
		}
		if (response.ok) return data as T;
		const err = (data ?? {}) as { error?: string; message?: string };
		const known = ['ERR_VAL', 'ERR_IPB', 'ERR_GLE', 'ERR_ACT', 'ERR_GEN'];
		let code: RgsErrorCode = err.error && known.includes(err.error) ? (err.error as RgsErrorCode) : 'UNKNOWN';
		if (code === 'UNKNOWN') {
			if (response.status === 423) code = 'BETS_PAUSED';
			else if (response.status === 429) code = 'RATE_LIMITED';
			else if (response.status === 404) code = 'NOT_FOUND';
			else if (response.status === 400) code = 'BAD_REQUEST';
			else if (response.status >= 500) code = 'ERR_GEN';
		}
		throw new RgsError(code, response.status, err.message ?? `HTTP ${response.status}`);
	}

	async authenticate(language: string): Promise<AuthenticateResult<TEvent>> {
		const data = await this.request<{
			balance: Balance;
			config: Partial<BetConfig> & { jurisdiction?: Partial<typeof DEFAULT_JURISDICTION> };
			round?: Round<TEvent> | null;
		}>('POST', '/wallet/authenticate', { sessionID: this.sessionID, language });
		const cfg = data.config ?? {};
		return {
			balance: data.balance,
			config: {
				minBet: cfg.minBet ?? 0,
				maxBet: cfg.maxBet ?? 0,
				stepBet: cfg.stepBet ?? 0,
				defaultBetLevel: cfg.defaultBetLevel ?? 0,
				betLevels: cfg.betLevels ?? [],
				gameModes: cfg.gameModes ?? [],
			},
			jurisdiction: { ...DEFAULT_JURISDICTION, ...(cfg.jurisdiction ?? {}) },
			round: data.round ?? null,
		};
	}
	balance() {
		return this.request<{ balance: Balance; round?: Round<TEvent> | null }>('POST', '/wallet/balance', { sessionID: this.sessionID });
	}
	play(amount: number, mode: string) {
		return this.request<PlayResult<TEvent>>('POST', '/wallet/play', { sessionID: this.sessionID, amount, mode });
	}
	endRound() {
		return this.request<{ balance: Balance }>('POST', '/wallet/end-round', { sessionID: this.sessionID });
	}
	event(value: string) {
		return this.request<{ event: string }>('POST', '/bet/event', { sessionID: this.sessionID, event: value });
	}
	async replay(game: string, version: string, mode: string, event: string): Promise<ReplayResult<TEvent>> {
		const enc = encodeURIComponent;
		const data = await this.request<{ payoutMultiplier: number; costMultiplier: number; state?: TEvent[] | { events?: TEvent[] } }>(
			'GET',
			`/bet/replay/${enc(game)}/${enc(version)}/${enc(mode)}/${enc(event)}`,
		);
		const state = Array.isArray(data.state) ? data.state : (data.state?.events ?? []);
		return { payoutMultiplier: data.payoutMultiplier, costMultiplier: data.costMultiplier, state };
	}
}
