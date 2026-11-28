/**
 * Croakmancer custom book events (emitted by math/croakmancer/game_events.py).
 * JSON schemas: games/croakmancer/events/*.schema.json (the contract; keep these types in step).
 * Rows include the SDK padding offset (1 = first visible row), like winInfo and tumbleBoard. The board is
 * 6x5, 6x6 from Backfire stage 2 and 6x7 from stage 3, so rows go up to 7. Amounts (baseWin, win) are
 * hundredths of the base bet; plates, multipliers and the Royal Hoard are plain integers.
 */
import type { Position, StandardBookEvent } from 'studio-slot-core';

export const PAYING = ['H1', 'H2', 'H3', 'H4', 'H5', 'L1', 'L2', 'L3', 'L4', 'L5'] as const;
export const LOWS = ['L1', 'L2', 'L3', 'L4', 'L5'] as const;
export const PREMIUMS = ['H1', 'H2', 'H3', 'H4', 'H5'] as const;
export const PLATES = [2, 3, 5, 10, 25, 50, 100] as const;
export const SPELLS = ['fireball', 'transmute', 'toadStorm', 'dud'] as const;
export const STAGE_NAMES = ['backfire', 'toadquake', 'toadpocalypse'] as const;

export type Spell = (typeof SPELLS)[number];
export type Plate = (typeof PLATES)[number];
export interface Toad extends Position {
	plate: Plate;
}

/** Hex Hour state when the bonus starts (after freeSpinTrigger). */
export interface HexHourStartEvent {
	index: number;
	type: 'hexHourStart';
	stage: 0 | 1 | 2 | 3;
	charges: number;
	hoard: number;
	hoardActive: boolean;
	rows: 5 | 6 | 7;
	minToads: 1 | 2;
	totalFs: number;
	/** The Royal Hoard pays hoard x base bet when Hex Hour ends (hoardPayout). */
	hoardCashOut: boolean;
	/** Crown Toad rule active in this bonus (premium buy). */
	crownToad: boolean;
	/** The first spin casts a guaranteed Toad Storm. */
	openingToadStorm: boolean;
}

/** A spell right after the reveal: Royal Sneeze (base game) or the Hex Wheel (every Hex Hour spin). */
export interface SpellCastEvent {
	index: number;
	type: 'spellCast';
	spell: Spell;
	source: 'royalSneeze' | 'hexWheel';
	gameType: 'basegame' | 'freegame';
	/** fireball: burned cells (a tumbleBoard with these cells follows); transmute: changed cells; else []. */
	positions: (Position & { from: string })[];
	transmute: { from: (typeof LOWS)[number]; to: (typeof PREMIUMS)[number] } | null;
	/** Toad Storm cast by rule (spin after a stageUp, or a bought opening), not drawn: stage the ceremony. */
	guaranteed: boolean;
	/** Double Hex: two spells on one spin, comboIndex 0 then 1, order fireball -> transmute -> toadStorm. */
	combo: boolean;
	comboIndex: 0 | 1 | null;
}

/** Toad Storm: Hex Toads (symbol T) replace the symbols in `from`. */
export interface ToadDropEvent {
	index: number;
	type: 'toadDrop';
	toads: (Toad & { from: string })[];
	minimum: 1 | 2;
}

/** Winning spin with toads: win = baseWin x multiplier, multiplier = plates + hoard. Followed by setWin. */
export interface ToadMultiplyEvent {
	index: number;
	type: 'toadMultiply';
	toads: Toad[];
	plates: number;
	hoard: number;
	multiplier: number;
	baseWin: number;
	win: number;
	/** The Crown Toad (also listed in `toads`), or null. */
	crown: Toad | null;
}

/** Crown Toad: crowned after the first stage-3 toadDrop, then held on its cell after every later reveal. */
export interface CrownToadEvent {
	index: number;
	type: 'crownToad';
	phase: 'crowned' | 'held';
	position: Position;
	plate: Plate;
	/** held: the symbol the reveal drew on the cell, now covered by the Crown Toad; crowned: null. */
	covered: string | null;
}

/** End of Hex Hour: the Royal Hoard pays hoard x base bet (amount in hundredths, truncated at the cap if capped). */
export interface HoardPayoutEvent {
	index: number;
	type: 'hoardPayout';
	hoard: number;
	amount: number;
	capped: boolean;
}

/** Dead spin with toads: their plates go into the Royal Hoard (new value `hoard`). */
export interface ToadToPondEvent {
	index: number;
	type: 'toadToPond';
	toads: Toad[];
	added: number;
	hoard: number;
}

/** Dead Hex Hour spin: one more Backfire Candle (1-9). */
export interface MeterChargeEvent {
	index: number;
	type: 'meterCharge';
	charges: number;
	nextStageAt: 3 | 6 | 9 | null;
}

/** Backfire stage reached; rows/hoard/minToads apply from the next spin. */
export interface StageUpEvent {
	index: number;
	type: 'stageUp';
	stage: 1 | 2 | 3;
	name: (typeof STAGE_NAMES)[number];
	extraSpins: number;
	totalFs: number;
	rows: 5 | 6 | 7;
	hoard: number;
	hoardDoubled: boolean;
	hoardActive: boolean;
	minToads: 1 | 2;
}

export type CroakmancerEvent =
	| HexHourStartEvent
	| SpellCastEvent
	| ToadDropEvent
	| ToadMultiplyEvent
	| ToadToPondEvent
	| MeterChargeEvent
	| StageUpEvent
	| CrownToadEvent
	| HoardPayoutEvent;

export type GameBookEvent = StandardBookEvent | CroakmancerEvent;

type Raw = Record<string, unknown>;
const int = (v: unknown, lo: number, hi: number) => Number.isInteger(v) && (v as number) >= lo && (v as number) <= hi;
const oneOf = (v: unknown, list: readonly unknown[]) => list.includes(v);
const isPos = (p: unknown): p is Position => !!p && typeof p === 'object' && int((p as Raw).reel, 0, 5) && int((p as Raw).row, 1, 7);
const isToad = (t: unknown): t is Toad => isPos(t) && oneOf((t as unknown as Raw).plate, PLATES);
const toadList = (v: unknown, withFrom = false, max = 4) =>
	Array.isArray(v) && v.length >= 1 && v.length <= max && v.every((t) => isToad(t) && (!withFrom || oneOf((t as unknown as Raw).from, PAYING)));
const sumPlates = (v: unknown) => (v as Toad[]).reduce((s, t) => s + t.plate, 0);

export function checkHexHourStart(e: Raw): string | null {
	if (!int(e.index, 0, Infinity)) return 'index';
	if (!int(e.stage, 0, 3) || !int(e.charges, 0, 9) || !int(e.hoard, 0, Infinity)) return 'stage/charges/hoard';
	if (typeof e.hoardActive !== 'boolean' || !oneOf(e.rows, [5, 6, 7]) || !oneOf(e.minToads, [1, 2])) return 'hoardActive/rows/minToads';
	if (!int(e.totalFs, 1, Infinity)) return 'totalFs';
	if (typeof e.hoardCashOut !== 'boolean' || typeof e.crownToad !== 'boolean' || typeof e.openingToadStorm !== 'boolean') return 'rule flags';
	return null;
}

export function checkSpellCast(e: Raw): string | null {
	if (!int(e.index, 0, Infinity)) return 'index';
	if (!oneOf(e.spell, SPELLS) || !oneOf(e.source, ['royalSneeze', 'hexWheel']) || !oneOf(e.gameType, ['basegame', 'freegame'])) return 'spell/source/gameType';
	if (!Array.isArray(e.positions) || e.positions.length > 42 || !e.positions.every((p) => isPos(p) && oneOf((p as unknown as Raw).from, PAYING))) return 'positions';
	const tm = e.transmute as Raw | null;
	if (tm !== null && (typeof tm !== 'object' || !oneOf(tm.from, LOWS) || !oneOf(tm.to, PREMIUMS))) return 'transmute';
	if ((e.spell === 'transmute') !== (tm !== null)) return 'transmute only on the transmute spell';
	if ((e.spell === 'toadStorm' || e.spell === 'dud') && e.positions.length) return 'positions on toadStorm/dud';
	if (typeof e.guaranteed !== 'boolean' || (e.guaranteed && e.spell !== 'toadStorm')) return 'guaranteed';
	if (typeof e.combo !== 'boolean' || (e.combo ? !oneOf(e.comboIndex, [0, 1]) || e.spell === 'dud' : e.comboIndex !== null)) return 'combo';
	return null;
}

export function checkToadDrop(e: Raw): string | null {
	if (!int(e.index, 0, Infinity)) return 'index';
	if (!toadList(e.toads, true)) return 'toads';
	if (!oneOf(e.minimum, [1, 2]) || (e.toads as unknown[]).length < (e.minimum as number)) return 'minimum';
	return null;
}

export function checkToadMultiply(e: Raw): string | null {
	if (!int(e.index, 0, Infinity)) return 'index';
	if (!toadList(e.toads, false, 5)) return 'toads';
	if (e.plates !== sumPlates(e.toads) || !int(e.hoard, 0, Infinity)) return 'plates/hoard';
	if (e.crown !== null && !isToad(e.crown)) return 'crown';
	if (e.multiplier !== (e.plates as number) + (e.hoard as number)) return 'multiplier';
	if (!int(e.baseWin, 1, 1_000_000) || e.win !== (e.baseWin as number) * (e.multiplier as number)) return 'win';
	return null;
}

export function checkToadToPond(e: Raw): string | null {
	if (!int(e.index, 0, Infinity)) return 'index';
	if (!toadList(e.toads)) return 'toads';
	if (e.added !== sumPlates(e.toads) || !int(e.hoard, e.added as number, Infinity)) return 'added/hoard';
	return null;
}

export function checkMeterCharge(e: Raw): string | null {
	if (!int(e.index, 0, Infinity) || !int(e.charges, 1, 9)) return 'index/charges';
	if (!oneOf(e.nextStageAt, [3, 6, 9, null])) return 'nextStageAt';
	return null;
}

export function checkStageUp(e: Raw): string | null {
	if (!int(e.index, 0, Infinity)) return 'index';
	if (!int(e.stage, 1, 3) || e.name !== STAGE_NAMES[(e.stage as number) - 1]) return 'stage/name';
	if (!int(e.extraSpins, 0, Infinity) || !int(e.totalFs, 1, Infinity)) return 'extraSpins/totalFs';
	if (!oneOf(e.rows, [5, 6, 7]) || !int(e.hoard, 0, Infinity) || !oneOf(e.minToads, [1, 2])) return 'rows/hoard/minToads';
	if (typeof e.hoardDoubled !== 'boolean' || typeof e.hoardActive !== 'boolean') return 'flags';
	return null;
}

export function checkCrownToad(e: Raw): string | null {
	if (!int(e.index, 0, Infinity)) return 'index';
	if (!oneOf(e.phase, ['crowned', 'held']) || !isPos(e.position) || !oneOf(e.plate, PLATES)) return 'phase/position/plate';
	if (e.phase === 'crowned' ? e.covered !== null : !oneOf(e.covered, [...PAYING, 'S'])) return 'covered';
	return null;
}

export function checkHoardPayout(e: Raw): string | null {
	if (!int(e.index, 0, Infinity) || !int(e.hoard, 1, Infinity) || typeof e.capped !== 'boolean') return 'index/hoard/capped';
	const full = (e.hoard as number) * 100;
	if (!int(e.amount, 1, 1_000_000) || (e.capped ? (e.amount as number) >= full : e.amount !== full)) return 'amount';
	return null;
}

const guard = (name: string, check: (e: Raw) => string | null) => (e: Raw) => {
	const problem = check(e);
	return problem ? `${name} does not match events/${name}.schema.json (${problem})` : null;
};

/** Schema guards for custom events: return an error message, or null when the event is valid. */
export const guards: Record<string, (e: Record<string, unknown>) => string | null> = {
	hexHourStart: guard('hexHourStart', checkHexHourStart),
	spellCast: guard('spellCast', checkSpellCast),
	toadDrop: guard('toadDrop', checkToadDrop),
	toadMultiply: guard('toadMultiply', checkToadMultiply),
	toadToPond: guard('toadToPond', checkToadToPond),
	meterCharge: guard('meterCharge', checkMeterCharge),
	stageUp: guard('stageUp', checkStageUp),
	crownToad: guard('crownToad', checkCrownToad),
	hoardPayout: guard('hoardPayout', checkHoardPayout),
};
