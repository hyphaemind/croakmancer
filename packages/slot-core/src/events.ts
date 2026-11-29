/**
 * Typed versions of the standard book events emitted by the pinned Math SDK
 * (upstream/math-sdk/src/events/events.py @ 141b4e89). Games extend `StandardBookEvent` with their own
 * custom event types (see docs/GAME_CREATION_GUIDE.md, "Adding a book event").
 *
 * Board positions: when the math uses padding (include_padding = true), row 0 and the last row of each
 * reel in `reveal.board` are the padding symbols and every position in winInfo/tumble events is
 * already offset by +1 (SDK win_info_event(include_padding_index=True)).
 */
import type { BaseBookEvent } from './types';

export interface BoardSymbol {
	name: string;
	wild?: boolean;
	scatter?: boolean;
	multiplier?: number;
	[attribute: string]: unknown;
}

export interface Position {
	reel: number;
	row: number;
}

export interface RevealEvent extends BaseBookEvent {
	type: 'reveal';
	board: BoardSymbol[][];
	paddingPositions: number[];
	gameType: string;
	anticipation: number[];
}
export interface WinInfoEvent extends BaseBookEvent {
	type: 'winInfo';
	totalWin: number;
	wins: { symbol: string; kind: number; win: number; positions: Position[]; meta?: Record<string, unknown> }[];
}
export interface SetWinEvent extends BaseBookEvent {
	type: 'setWin';
	amount: number;
	winLevel: number;
}
export interface SetTotalWinEvent extends BaseBookEvent {
	type: 'setTotalWin';
	amount: number;
}
export interface FinalWinEvent extends BaseBookEvent {
	type: 'finalWin';
	amount: number;
}
export interface WincapEvent extends BaseBookEvent {
	type: 'wincap';
	amount: number;
}
export interface FreeSpinTriggerEvent extends BaseBookEvent {
	type: 'freeSpinTrigger' | 'freeSpinRetrigger';
	totalFs: number;
	positions: Position[];
}
export interface UpdateFreeSpinEvent extends BaseBookEvent {
	type: 'updateFreeSpin';
	amount: number;
	total: number;
}
export interface FreeSpinEndEvent extends BaseBookEvent {
	type: 'freeSpinEnd';
	amount: number;
	winLevel: number;
}
export interface EnterBonusEvent extends BaseBookEvent {
	type: 'enterBonus';
	reason: string;
}
export interface TumbleBoardEvent extends BaseBookEvent {
	type: 'tumbleBoard';
	newSymbols: BoardSymbol[][];
	explodingSymbols: Position[];
}
export interface TumbleWinEvent extends BaseBookEvent {
	type: 'setTumbleWin' | 'updateTumbleWin';
	amount: number;
}
export interface UpdateGlobalMultEvent extends BaseBookEvent {
	type: 'updateGlobalMult';
	globalMult: number;
}

export type StandardBookEvent =
	| RevealEvent
	| WinInfoEvent
	| SetWinEvent
	| SetTotalWinEvent
	| FinalWinEvent
	| WincapEvent
	| FreeSpinTriggerEvent
	| UpdateFreeSpinEvent
	| FreeSpinEndEvent
	| EnterBonusEvent
	| TumbleBoardEvent
	| TumbleWinEvent
	| UpdateGlobalMultEvent;

export const STANDARD_EVENT_TYPES = [
	'reveal', 'winInfo', 'setWin', 'setTotalWin', 'finalWin', 'wincap', 'freeSpinTrigger', 'freeSpinRetrigger',
	'updateFreeSpin', 'freeSpinEnd', 'enterBonus', 'tumbleBoard', 'setTumbleWin', 'updateTumbleWin', 'updateGlobalMult',
] as const;

/** Runtime shape checks used by the book player before a handler runs. Keep them cheap. */
type Guard = (e: Record<string, unknown>) => string | null;
const isInt = (v: unknown) => Number.isInteger(v);
const amount: Guard = (e) => (isInt(e.amount) && (e.amount as number) >= 0 ? null : 'amount must be a non-negative integer');

export const STANDARD_EVENT_GUARDS: Record<string, Guard> = {
	reveal: (e) => (Array.isArray(e.board) && (e.board as unknown[]).every(Array.isArray) ? null : 'board must be a 2D array'),
	winInfo: (e) => (isInt(e.totalWin) && Array.isArray(e.wins) ? null : 'totalWin/wins missing'),
	setWin: amount,
	setTotalWin: amount,
	finalWin: amount,
	wincap: amount,
	freeSpinTrigger: (e) => (isInt(e.totalFs) ? null : 'totalFs missing'),
	freeSpinRetrigger: (e) => (isInt(e.totalFs) ? null : 'totalFs missing'),
	updateFreeSpin: (e) => (isInt(e.amount) && isInt(e.total) ? null : 'amount/total missing'),
	freeSpinEnd: amount,
	tumbleBoard: (e) => (Array.isArray(e.newSymbols) && Array.isArray(e.explodingSymbols) ? null : 'tumble data missing'),
	setTumbleWin: amount,
	updateTumbleWin: amount,
	updateGlobalMult: (e) => (isInt(e.globalMult) ? null : 'globalMult missing'),
};
