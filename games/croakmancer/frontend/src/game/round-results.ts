import type { BaseBookEvent, FreeSpinTriggerEvent, SessionState, WinInfoEvent } from 'studio-slot-core';

type BoardSummary = { winningSymbols?: string[]; bonusSpins?: number };
export type RoundResult = { stake: number; payout: number; net: number; balance: number } & BoardSummary;
export function resultKind({ payout, net }: Pick<RoundResult, 'payout' | 'net'>) {
	return payout === 0 ? 'empty' : net > 0 ? 'profit' : net === 0 ? 'even' : 'partial';
}

type Snapshot = Pick<SessionState<BaseBookEvent>, 'status' | 'round' | 'balance' | 'resumed'>;

function summarizeBoard(events: readonly BaseBookEvent[]): BoardSummary {
	const winners = new Set<string>();
	let bonusSpins: number | undefined;
	for (const event of events) {
		if (event.type === 'winInfo') {
			for (const win of (event as WinInfoEvent).wins ?? []) {
				if (typeof win?.symbol === 'string') winners.add(win.symbol);
			}
		} else if (event.type === 'freeSpinTrigger') {
			bonusSpins ??= (event as FreeSpinTriggerEvent).totalFs;
		}
	}
	return { ...(winners.size ? { winningSymbols: [...winners] } : {}), ...(bonusSpins ? { bonusSpins } : {}) };
}

/** Retain the accepted quote until the session confirms settlement and clears the round. */
export function createRoundResults() {
	let pending: { id: number; stake: number; payout: number | undefined; events: BaseBookEvent[] } | null = null;
	return (session: Snapshot, modeCost: (mode: string) => number, baseAmount: number): RoundResult | undefined => {
		const { round, status, balance, resumed } = session;
		if (round) {
			if (pending?.id !== round.betID) {
				const base = round.amount ?? (resumed ? 0 : baseAmount);
				const stake = Math.round(base * modeCost(round.mode));
				const payout = round.payout ?? (round.payoutMultiplier !== undefined
					? Math.round(base * round.payoutMultiplier) : round.active ? undefined : 0);
				pending = { id: round.betID, stake, payout, events: round.state };
			}
			return;
		}
		if (status !== 'ready' || !pending) return;
		const { stake, payout, events } = pending;
		pending = null;
		if (!balance || stake <= 0 || payout === undefined) return;
		return { stake, payout, net: payout - stake, balance: balance.amount, ...summarizeBoard(events) };
	};
}
