/**
 * Bet replay (https://stake-engine.com/docs/approval-guidelines/game-replay-requirements).
 * No session calls are made: only GET /bet/replay/{game}/{version}/{mode}/{event}. The UI shows a Play
 * button once loaded, hides betting controls, shows the bet cost (base x cost multiplier) and offers
 * Play Again. There is no path from replay to normal play.
 */
import type { RgsTransport } from './rgs';
import { errorFrom, type SessionError } from './session';
import type { BaseBookEvent } from './types';

export type ReplayStatus = 'loading' | 'ready' | 'playing' | 'done' | 'error';

export interface ReplayState<TEvent extends BaseBookEvent> {
	status: ReplayStatus;
	events: TEvent[];
	mode: string;
	costMultiplier: number;
	payoutMultiplier: number; // float multiplier as returned by the replay endpoint
	baseAmount: number | null; // API units from the `amount` launch parameter
	error: SessionError | null;
}

export class ReplaySession<TEvent extends BaseBookEvent = BaseBookEvent> {
	readonly state: ReplayState<TEvent>;
	constructor(
		private readonly transport: RgsTransport<TEvent>,
		private readonly params: { game: string; version: string; mode: string; event: string; amount: number | null },
		private readonly playBook: (events: TEvent[]) => Promise<void>,
		private readonly onChange?: (s: ReplayState<TEvent>) => void,
	) {
		this.state = { status: 'loading', events: [], mode: params.mode, costMultiplier: 1, payoutMultiplier: 0, baseAmount: params.amount, error: null };
	}
	private set(patch: Partial<ReplayState<TEvent>>) {
		Object.assign(this.state, patch);
		this.onChange?.(this.state);
	}
	async load() {
		this.set({ status: 'loading', error: null });
		try {
			const r = await this.transport.replay(this.params.game, this.params.version, this.params.mode, this.params.event);
			this.set({ status: 'ready', events: r.state, costMultiplier: r.costMultiplier, payoutMultiplier: r.payoutMultiplier });
		} catch (err) {
			this.set({ status: 'error', error: errorFrom(err, 'connection') });
		}
	}
	async play() {
		if (this.state.status !== 'ready' && this.state.status !== 'done') return;
		this.set({ status: 'playing' });
		try {
			await this.playBook(this.state.events);
		} finally {
			this.set({ status: 'done' });
		}
	}
	/** Real cost of the replayed bet in API units, when the amount parameter was provided. */
	get realCost(): number | null {
		return this.state.baseAmount === null ? null : Math.round(this.state.baseAmount * this.state.costMultiplier);
	}
	get payout(): number | null {
		return this.state.baseAmount === null ? null : Math.round(this.state.baseAmount * this.state.payoutMultiplier);
	}
}
