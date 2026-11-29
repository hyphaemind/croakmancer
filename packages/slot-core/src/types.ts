/** Shared types for every studio game. Payout multipliers are integers in hundredths of the bet (100 = 1x). */

export type WinType = 'lines' | 'ways' | 'scatter' | 'cluster';
export type SymbolKind = 'high' | 'low' | 'wild' | 'scatter' | 'multiplier' | 'special' | 'blank';

export interface GameDefinition {
	readonly id: string;
	readonly title: string;
	readonly versions: { readonly game: string; readonly math: string; readonly frontend: string };
	readonly board: { readonly reels: number; readonly rows: readonly number[] };
	readonly winType: WinType;
	readonly paylines: readonly (readonly number[])[];
	readonly freeSpins: { readonly basegame: Readonly<Record<string, number>>; readonly freegame: Readonly<Record<string, number>> };
	readonly symbols: readonly { readonly id: string; readonly name: string; readonly kind: SymbolKind; readonly pays: Readonly<Record<string, number>> }[];
	readonly betModes: Readonly<Record<string, { readonly cost: number; readonly maxWin: number; readonly isBuyBonus: boolean; readonly label: string }>>;
	readonly rtp: number;
	readonly wincap: number;
	readonly languages: readonly string[];
	readonly socialSupported: boolean;
	readonly realMoneyApproved: boolean;
}

/** Minimal event contract shared by every book event (SDK: src/events/events.py). */
export interface BaseBookEvent {
	index: number;
	type: string;
}

export interface Book<TEvent extends BaseBookEvent = BaseBookEvent> {
	id: number;
	payoutMultiplier: number;
	events: TEvent[];
	criteria?: string;
}

export interface Balance {
	amount: number; // API units (1_000_000 = 1.00)
	currency: string;
}

export interface JurisdictionFlags {
	socialCasino: boolean;
	disabledFullscreen: boolean;
	disabledTurbo: boolean;
	disabledSuperTurbo: boolean;
	disabledAutoplay: boolean;
	disabledSlamstop: boolean;
	disabledSpacebar: boolean;
	disabledBuyFeature: boolean;
	displayNetPosition: boolean;
	displayRTP: boolean;
	displaySessionTimer: boolean;
	minimumRoundDuration: number;
}

export interface BetConfig {
	minBet: number;
	maxBet: number;
	stepBet: number;
	defaultBetLevel: number;
	betLevels: number[];
	gameModes: { mode: string; costMultiplier: number; maxBet?: number }[];
}

export interface Round<TEvent extends BaseBookEvent = BaseBookEvent> {
	betID: number;
	amount?: number;
	payout?: number;
	payoutMultiplier?: number;
	active: boolean;
	mode: string;
	event?: string;
	state: TEvent[];
}

export interface AuthenticateResult<TEvent extends BaseBookEvent = BaseBookEvent> {
	balance: Balance;
	config: BetConfig;
	jurisdiction: JurisdictionFlags;
	round: Round<TEvent> | null;
}

export interface PlayResult<TEvent extends BaseBookEvent = BaseBookEvent> {
	balance: Balance;
	round: Round<TEvent>;
}

export interface ReplayResult<TEvent extends BaseBookEvent = BaseBookEvent> {
	payoutMultiplier: number; // float multiplier (e.g. 25.0), NOT hundredths
	costMultiplier: number;
	state: TEvent[];
}

export const DEFAULT_JURISDICTION: JurisdictionFlags = {
	socialCasino: false,
	disabledFullscreen: false,
	disabledTurbo: false,
	disabledSuperTurbo: false,
	disabledAutoplay: false,
	disabledSlamstop: false,
	disabledSpacebar: false,
	disabledBuyFeature: false,
	displayNetPosition: false,
	displayRTP: false,
	displaySessionTimer: false,
	minimumRoundDuration: 0,
};
