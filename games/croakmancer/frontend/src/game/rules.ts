/**
 * Player-facing rule copy assembled from game.yaml numbers (GAME from the shared codegen plus
 * __CROAK_MECHANICS__, read from game.yaml by vite.config.ts). Nothing here is hand-typed math.
 */
import { GAME } from '../generated/game';

export const M = __CROAK_MECHANICS__;
type T = (key: string, vars?: Record<string, string | number>) => string;

const symbolName = (id: string) => GAME.symbols.find((s) => s.id === id)?.name ?? id;
const list = (items: (string | number)[], t: T) => (items.length <= 1 ? `${items[0] ?? ''}` : `${items.slice(0, -1).join(', ')} ${t('listAnd')} ${items.at(-1)}`);

/** Smallest symbol count that wins (8 on this title), from the paytable ranges. */
export const minWinCount = Math.min(...GAME.symbols.flatMap((s) => Object.keys(s.pays).map((k) => Number(k.split('-')[0]))));

/** Hexbook trigger table: 4 -> 10, 5 -> 12, 6+ -> 15 (the last distinct award is shown as "n+"). */
export function triggerTable() {
	const entries = Object.entries(GAME.freeSpins.basegame).map(([k, v]) => [Number(k), v] as const).sort((a, b) => a[0] - b[0]);
	const rows: { books: string; spins: number }[] = [];
	for (const [i, [books, spins]] of entries.entries()) {
		if (rows.length && rows.at(-1)!.spins === spins) continue;
		const plus = entries.slice(i + 1).every(([, s]) => s === spins) && i < entries.length - 1;
		rows.push({ books: `${books}${plus ? '+' : ''}`, spins });
	}
	return rows;
}
export function retrigger() {
	const entries = Object.entries(GAME.freeSpins.freegame).map(([k, v]) => [Number(k), v] as const).sort((a, b) => a[0] - b[0]);
	return entries.length ? { books: entries[0][0], spins: entries[0][1] } : null;
}

export function hexHourEntry(t: T) {
	return t('ruleHexHour', { table: list(triggerTable().map((row) => t('triggerEntry', row)), t) });
}

export function hexHourPurchase(mode: string, t: T) {
	const start = M.buyStarts[mode];
	const config = GAME.betModes[mode as keyof typeof GAME.betModes];
	return start && config ? t('ruleModeStart', { mode: config.label, spins: start.spins }) : '';
}

/** A separate normal-play, purchase, and retrigger explanation; pass the live menu's offered modes. */
export function hexHourRule(t: T, modes: readonly string[] = Object.keys(M.buyStarts)) {
	const re = retrigger();
	return {
		heading: t('ruleHexHourHeading'),
		text: [hexHourEntry(t), ...modes.map((mode) => hexHourPurchase(mode, t)), re && t('ruleRetrigger', re)].filter(Boolean).join(' '),
	};
}

export const stages = [1, 2, 3] as const;
/** "3, 6 and 9" from game.yaml backfire thresholds. */
export const thresholdList = (t: T) => list(stages.map((s) => candlesFor(s)), t);
export const candlesFor = (stage: number) => M.backfire.thresholds[String(stage)] ?? stage * 3;
const baseRows = GAME.board.rows[0];

/** Reward lines of a Backfire stage (HUD under the candle groups, stage banner, help and rules). */
export function stageRewards(stage: number, t: T) {
	const b = M.backfire;
	const lines = [t('rewardSpins', { spins: b.extraSpins })];
	const rows = b.rows[String(stage)] ?? baseRows;
	const prevRows = b.rows[String(stage - 1)] ?? baseRows;
	if (stage === b.hoardActiveFrom) lines.push(t('rewardHoardActive'));
	if (rows !== prevRows) lines.push(t('rewardBoard', { reels: GAME.board.reels, rows }));
	if (stage === b.hoardDoublesAt) lines.push(t('rewardHoardDouble'));
	const toads = b.minToads[String(stage)] ?? 1;
	if (toads > (b.minToads[String(stage - 1)] ?? 1)) lines.push(t('rewardMinToads', { count: toads }));
	return lines;
}

export const spellIds = M.hexWheel.spells as ('fireball' | 'transmute' | 'toadStorm' | 'dud')[];

/** One-line effect of a spell (result card, help, rules). */
export function spellEffect(spell: string, t: T, stage = 0) {
	const w = M.hexWheel;
	const min = Math.max(w.toadCount[0], M.backfire.minToads[String(stage)] ?? 1);
	return t(`spellEffect_${spell}`, { min, max: w.toadCount.at(-1) ?? 1, low: w.plates[0], high: w.plates.at(-1) ?? 1 });
}

/** Rules tab sections (info panel). */
export function rules(t: T) {
	const b = M.backfire;
	const sneeze = M.royalSneeze;
	return [
		{ heading: t('ruleWinsHeading'), text: t('ruleWins', { count: minWinCount, reels: GAME.board.reels, rows: baseRows }) },
		{ heading: t('ruleSneezeHeading'), text: t('ruleSneeze', { odds: Math.round(1 / sneeze.chance), lows: list(M.lows.map(symbolName), t) }) },
		hexHourRule(t),
		{ heading: t('ruleWheelHeading'), text: `${t('ruleWheel')} ${spellIds.map((s) => `${t(`spell_${s}`)}: ${spellEffect(s, t)}`).join(' ')}` },
		{ heading: t('ruleToadsHeading'), text: t('ruleToads', { stage: b.hoardActiveFrom }) },
		{ heading: t('ruleCandlesHeading'), text: `${t('ruleCandles', { max: b.maxCharges })} ${stages.map((s) => t('ruleStage', { stage: s, name: t(`stageName${s}`), candles: candlesFor(s), rewards: stageRewards(s, t).join(', ') })).join(' ')}` },
	];
}
