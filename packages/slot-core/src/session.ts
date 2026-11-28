/**
 * Round lifecycle against the RGS (https://stake-engine.com/docs/rgs).
 *
 *   start(): /wallet/authenticate -> bet levels from the response (never hardcoded) -> resume an unfinished
 *            round if one is returned (bet amount restored from it, playback resumed after round.event)
 *   bet():   balance pre-check (no /play when the balance is too low) -> /wallet/play -> animate the
 *            returned events -> /wallet/end-round only when round.active is true, exactly once per betID
 *   progress: /bet/event with the last completed event index at checkpoint events (resume support)
 *
 * Guarantees enforced here (covered by tests/core.test.ts, "GameSession"):
 *   - one bet in flight at a time; bet() while busy is rejected without a network call
 *   - one settlement per betID, also under concurrent calls; a failed end-round can be retried
 *   - outcomes are never generated client-side: the only source of events is the transport response
 *   - fixture transports are refused when real launch parameters are present (selectTransport)
 */
import type { LaunchParams } from './launch';
import type { RgsTransport } from './rgs';
import { RgsError } from './rgs';
import type { AuthenticateResult, BaseBookEvent, Balance, BetConfig, GameDefinition, JurisdictionFlags, Round } from './types';
import { DEFAULT_JURISDICTION } from './types';

export type SessionStatus = 'idle' | 'authenticating' | 'ready' | 'betting' | 'playing' | 'settling' | 'error';

export type SessionErrorKind =
	| 'insufficient_balance'
	| 'auth_failed'
	| 'connection'
	| 'bets_paused'
	| 'limits_exceeded'
	| 'invalid_request'
	| 'settle_failed'
	| 'playback_failed'
	| 'server';

export interface SessionError {
	kind: SessionErrorKind;
	code: string;
	recoverable: boolean;
}

export interface SessionState<TEvent extends BaseBookEvent> {
	status: SessionStatus;
	balance: Balance | null;
	config: BetConfig | null;
	jurisdiction: JurisdictionFlags;
	betLevelIndex: number;
	mode: string;
	round: Round<TEvent> | null;
	lastWin: number; // API units, as returned by the RGS (round.payout)
	resumed: boolean;
	error: SessionError | null;
}

export interface PlaybackRequest<TEvent extends BaseBookEvent> {
	round: Round<TEvent>;
	events: TEvent[];
	/** Events before this index were already shown before a disconnect: apply them without animation. */
	resumeFrom: number;
	onProgress: (completedIndex: number, event: BaseBookEvent) => Promise<void>;
}

export interface SessionOptions<TEvent extends BaseBookEvent> {
	game: GameDefinition;
	language: string;
	playBook: (request: PlaybackRequest<TEvent>) => Promise<void>;
	/** Which completed events are worth recording with /bet/event. Default: feature progress events. */
	isCheckpoint?: (event: BaseBookEvent) => boolean;
	onChange?: (state: SessionState<TEvent>) => void;
	sleep?: (ms: number) => Promise<void>;
	now?: () => number;
}

const DEFAULT_CHECKPOINTS = new Set(['freeSpinTrigger', 'freeSpinRetrigger', 'updateFreeSpin', 'freeSpinEnd', 'tumbleBoard', 'enterBonus']);

export function errorFrom(err: unknown, fallback: SessionErrorKind = 'server'): SessionError {
	if (err instanceof RgsError) {
		const map: Partial<Record<string, SessionErrorKind>> = {
			ERR_IPB: 'insufficient_balance', ERR_GLE: 'limits_exceeded', ERR_VAL: 'invalid_request', BAD_REQUEST: 'invalid_request',
			BETS_PAUSED: 'bets_paused', NETWORK: 'connection', RATE_LIMITED: 'connection', ERR_ACT: 'connection', ERR_GEN: 'server',
			NOT_FOUND: 'invalid_request',
		};
		const kind = map[err.code] ?? fallback;
		return { kind, code: err.code, recoverable: kind !== 'auth_failed' };
	}
	return { kind: fallback, code: 'CLIENT', recoverable: fallback !== 'auth_failed' };
}

export class GameSession<TEvent extends BaseBookEvent = BaseBookEvent> {
	readonly state: SessionState<TEvent>;
	private busy = false;
	private settledBetIds = new Set<number>();
	private settling: Promise<void> | null = null;
	private readonly sleep: (ms: number) => Promise<void>;
	private readonly now: () => number;

	constructor(
		private readonly transport: RgsTransport<TEvent>,
		private readonly options: SessionOptions<TEvent>,
	) {
		this.sleep = options.sleep ?? ((ms) => new Promise((r) => setTimeout(r, ms)));
		this.now = options.now ?? (() => Date.now());
		this.state = {
			status: 'idle', balance: null, config: null, jurisdiction: DEFAULT_JURISDICTION, betLevelIndex: 0,
			mode: Object.keys(options.game.betModes)[0] ?? 'base', round: null, lastWin: 0, resumed: false, error: null,
		};
	}

	private emit() {
		this.options.onChange?.(this.state);
	}
	private set(patch: Partial<SessionState<TEvent>>) {
		Object.assign(this.state, patch);
		this.emit();
	}

	// ---------------------------------------------------------------- bet configuration
	get betLevels(): number[] {
		return this.state.config?.betLevels ?? [];
	}
	get betAmount(): number {
		return this.betLevels[this.state.betLevelIndex] ?? 0;
	}
	modeCost(mode: string): number {
		const fromRgs = this.state.config?.gameModes.find((m) => m.mode.toLowerCase() === mode.toLowerCase());
		return fromRgs?.costMultiplier ?? this.options.game.betModes[mode]?.cost ?? 1;
	}
	modeMaxBet(mode: string): number | undefined {
		return this.state.config?.gameModes.find((m) => m.mode.toLowerCase() === mode.toLowerCase())?.maxBet;
	}
	totalCost(mode = this.state.mode): number {
		return Math.round(this.betAmount * this.modeCost(mode));
	}
	isModeAvailable(mode: string): boolean {
		const def = this.options.game.betModes[mode];
		if (!def) return false;
		if (def.isBuyBonus && this.state.jurisdiction.disabledBuyFeature) return false;
		const max = this.modeMaxBet(mode);
		return max === undefined || this.betAmount <= max;
	}
	setBetLevel(index: number) {
		if (this.busy) return;
		const clamped = Math.max(0, Math.min(this.betLevels.length - 1, index));
		this.set({ betLevelIndex: clamped });
	}
	stepBet(direction: 1 | -1) {
		this.setBetLevel(this.state.betLevelIndex + direction);
	}
	setMode(mode: string) {
		if (!this.busy && this.options.game.betModes[mode]) this.set({ mode });
	}
	canAfford(mode = this.state.mode): boolean {
		return (this.state.balance?.amount ?? 0) >= this.totalCost(mode);
	}
	get isBusy() {
		return this.busy;
	}

	private applyAuth(auth: AuthenticateResult<TEvent>) {
		const levels = auth.config.betLevels.length
			? [...auth.config.betLevels].sort((a, b) => a - b)
			: deriveLevels(auth.config);
		const config = { ...auth.config, betLevels: levels };
		const restoreAmount = auth.round?.active && auth.round.amount ? auth.round.amount : auth.config.defaultBetLevel;
		let idx = levels.indexOf(restoreAmount);
		if (idx < 0) idx = Math.max(0, levels.findIndex((l) => l >= restoreAmount));
		this.set({ balance: auth.balance, config, jurisdiction: auth.jurisdiction, betLevelIndex: idx });
	}

	// ---------------------------------------------------------------- lifecycle
	async start(): Promise<void> {
		this.set({ status: 'authenticating', error: null });
		let auth: AuthenticateResult<TEvent>;
		try {
			auth = await this.transport.authenticate(this.options.language);
		} catch (err) {
			this.set({ status: 'error', error: { ...errorFrom(err, 'auth_failed'), kind: 'auth_failed', recoverable: false } });
			return;
		}
		this.applyAuth(auth);
		if (auth.round?.active) {
			const resumeFrom = parseProgress(auth.round.event);
			this.busy = true;
			this.set({ round: auth.round, mode: auth.round.mode in this.options.game.betModes ? auth.round.mode : this.state.mode, resumed: true });
			try {
				await this.playRound(auth.round, resumeFrom);
			} finally {
				this.busy = false;
			}
			return;
		}
		this.set({ status: 'ready' });
	}

	/** Place one bet and play it. Resolves when the round is fully played and settled. */
	async bet(mode: string = this.state.mode): Promise<boolean> {
		if (this.busy || this.state.status !== 'ready') return false;
		if (!this.isModeAvailable(mode)) return false;
		const amount = this.betAmount;
		if (!amount) return false;
		if (!this.canAfford(mode)) {
			this.set({ error: { kind: 'insufficient_balance', code: 'CLIENT_IPB', recoverable: true } });
			return false;
		}
		this.busy = true;
		const startedAt = this.now();
		this.set({ status: 'betting', error: null, lastWin: 0, resumed: false, mode });
		try {
			let response;
			for (let attempt = 0; ; attempt++) {
				try {
					response = await this.transport.play(amount, mode);
					break;
				} catch (err) {
					if (err instanceof RgsError && err.retryable && attempt < 2) {
						await this.sleep(400 * (attempt + 1));
						continue;
					}
					throw err;
				}
			}
			this.set({ balance: response.balance, round: response.round });
			await this.playRound(response.round, 0);
			const minimum = this.state.jurisdiction.minimumRoundDuration;
			const elapsed = this.now() - startedAt;
			if (minimum > 0 && elapsed < minimum) await this.sleep(minimum - elapsed);
			return this.state.status === 'ready';
		} catch (err) {
			if ((this.state.status as SessionStatus) === 'betting') this.set({ status: 'ready', error: errorFrom(err) });
			return false;
		} finally {
			this.busy = false;
		}
	}

	private async playRound(round: Round<TEvent>, resumeFrom: number): Promise<void> {
		this.set({ status: 'playing' });
		const checkpoint = this.options.isCheckpoint ?? ((e: BaseBookEvent) => DEFAULT_CHECKPOINTS.has(e.type));
		try {
			await this.options.playBook({
				round,
				events: round.state,
				resumeFrom,
				onProgress: async (index, event) => {
					if (!round.active || !checkpoint(event)) return;
					try {
						await this.transport.event(String(index));
					} catch {
						/* progress is best effort; settlement does not depend on it */
					}
				},
			});
		} catch {
			// Animation failure never changes the outcome: settle anyway so the player is paid.
			this.set({ error: { kind: 'playback_failed', code: 'PLAYBACK', recoverable: true } });
		}
		await this.settle(round);
	}

	/** Settle `round` once. Safe to call repeatedly (retry button) and concurrently. */
	async settle(round: Round<TEvent> | null = this.state.round): Promise<void> {
		if (!round) return;
		const finish = () => this.set({ status: 'ready', lastWin: round.payout ?? 0, round: null });
		if (!round.active || this.settledBetIds.has(round.betID)) {
			finish();
			return;
		}
		if (this.settling) return this.settling;
		this.set({ status: 'settling' });
		this.settling = (async () => {
			try {
				const res = await this.transport.endRound();
				this.settledBetIds.add(round.betID);
				this.set({ balance: res.balance });
				finish();
			} catch (err) {
				this.set({ status: 'error', error: { ...errorFrom(err), kind: 'settle_failed', recoverable: true } });
			} finally {
				this.settling = null;
			}
		})();
		return this.settling;
	}

	/** Refresh the balance while idle (e.g. after inactivity). Never runs during a round. */
	async refreshBalance(): Promise<void> {
		if (this.busy || this.state.status !== 'ready') return;
		try {
			const res = await this.transport.balance();
			this.set({ balance: res.balance });
		} catch {
			/* keep the last known balance */
		}
	}

	dismissError() {
		if (this.state.error?.recoverable && this.state.status !== 'error') this.set({ error: null });
	}
}

export function parseProgress(value: string | undefined): number {
	const n = Number.parseInt(value ?? '', 10);
	return Number.isFinite(n) && n >= 0 ? n + 1 : 0;
}

/** Fallback when an operator sends no explicit levels: min..max in stepBet increments (capped list). */
export function deriveLevels(config: BetConfig): number[] {
	if (!config.stepBet || config.maxBet < config.minBet) return config.defaultBetLevel ? [config.defaultBetLevel] : [];
	const levels: number[] = [];
	for (let v = config.minBet; v <= config.maxBet && levels.length < 200; v += config.stepBet) levels.push(v);
	if (!levels.includes(config.maxBet)) levels.push(config.maxBet);
	return levels;
}

/**
 * Pick the transport for a launch. Real launch parameters always win: a fixture or local transport can
 * never be used when a sessionID + rgs_url are present.
 */
export function selectTransport<TEvent extends BaseBookEvent>(
	launch: LaunchParams,
	factories: { http: (baseUrl: string, sessionID: string) => RgsTransport<TEvent>; fixture?: () => RgsTransport<TEvent> },
): RgsTransport<TEvent> | null {
	if (launch.mode === 'play' && launch.sessionID && launch.rgsBaseUrl) return factories.http(launch.rgsBaseUrl, launch.sessionID);
	if (launch.mode === 'replay' && launch.rgsBaseUrl) return factories.http(launch.rgsBaseUrl, '');
	if (!launch.sessionID && !launch.rgsHost && factories.fixture) return factories.fixture();
	return null;
}
