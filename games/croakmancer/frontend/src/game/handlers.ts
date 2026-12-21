/**
 * Croakmancer book-event choreography. Every value shown comes from the event being played (spells,
 * positions, plates, Royal Hoard, candle charges, stages, amounts); win amounts were computed by the math
 * SDK and are only converted to API units here. Handlers honour ctx.instant (state only, no animation) and
 * turbo (the presenter clock runs faster). HUD visuals render CourtState (court.svelte.ts); Pixi board
 * effects live in presentation.ts.
 */
import { cubicOut, tween, wait } from 'studio-slot-animation';
import type { BaseBookEvent, FreeSpinEndEvent, FreeSpinTriggerEvent, Position, RevealEvent, SetTotalWinEvent, SetWinEvent, TumbleBoardEvent, TumbleWinEvent, UpdateFreeSpinEvent, WinInfoEvent } from 'studio-slot-core';
import { STANDARD_HANDLERS, tumbleBoard as playTumble, celebrateRoundWin, showRoundGain, toAmount, type PresenterContext } from 'studio-slot-game';
import { arcFlight } from './arcana';
import { lift, matchCadence, matchDelay, matchPhase } from './match-light';
import { stamp, refill } from './seal';
import { matchRate, plateRate, prelude } from './court-score';
import { hexbookTease } from './anticipation';
import { courtOf, reducedMotion, SEGMENT, type CourtState, type Flight } from './court.svelte';
import { hexbookEntry, playHexbook } from './hexbook';
import { checkHexHourStart, LOWS, PREMIUMS } from './events';
import type {
	CrownToadEvent,
	GameBookEvent,
	HexHourStartEvent,
	HoardPayoutEvent,
	MeterChargeEvent,
	SpellCastEvent,
	StageUpEvent,
	ToadDropEvent,
	ToadMultiplyEvent,
	ToadToPondEvent,
} from './events';
import { asset, deflateBooks, dudPuff, fireballs, flipbook, growPresentationBoard, resetTints, resizePresentationBoard, signGlobal, toadsOf, transmuteWave, warmRoyalSeal } from './presentation';
import { M } from './rules';
import { threadContactMs, threadReleaseMs, wheelTurn, wheelLanding, wheelStep, type SpinTiming } from './spell-wheel';

const std = STANDARD_HANDLERS as unknown as Record<string, (e: unknown, ctx: PresenterContext) => Promise<void> | void>;
const court = (ctx: PresenterContext) => courtOf(ctx.view);
const pause = (ctx: PresenterContext, ms: number) => (ctx.instant ? undefined : wait(ctx.clock, ms));
const inBonus = (ctx: PresenterContext) => ctx.view.scene === 'free' || ctx.view.freeSpins !== null;
const t = (ctx: PresenterContext, key: string, v?: Record<string, string | number>) => ctx.i18n.t(key, v);

function replaceCell(ctx: PresenterContext, pos: Position, name: string) {
	const rows = ctx.reels.visibleSymbols()[pos.reel]?.length ?? 0;
	if (pos.row >= 1 && pos.row <= rows) ctx.reels.replace(pos, name);
}

const interrupted = (ctx: PresenterContext) => ctx.instant || ctx.clock.instant || ctx.presentationSignal?.aborted;
const hold = (ctx: PresenterContext, duration: number) => tween(ctx.clock, {}, {}, { duration, signal: ctx.presentationSignal });

/** Show a short explanation over the board; resolves after it has been readable for `ms`. */
async function say(ctx: PresenterContext, text: string, tone: 'gold' | 'grey' | 'green', ms: number) {
	const s = court(ctx);
	if (ctx.instant) return;
	const key = s.key();
	s.callout = { text, tone, key };
	await hold(ctx, ms);
	if (s.callout?.key === key) s.callout = null;
}

type Point = { x: number; y: number };

/** Re-measure after layout changes, never as a side effect of animating the token itself. */
function destination(ctx: PresenterContext, name: string) {
	const s = court(ctx);
	let layout = ctx.stage.layout;
	let end = s.anchor(name);
	return () => {
		if (!end || layout !== ctx.stage.layout) {
			layout = ctx.stage.layout;
			end = s.anchor(name);
		}
		return end;
	};
}

/** A single painted shape follows a shallow arc. Its position is independent of frame rate. */
async function fly(ctx: PresenterContext, kind: Flight['kind'], text: string, from: Point | null, target: string, ms = 620) {
	if (interrupted(ctx) || !from || reducedMotion()) return;
	const s = court(ctx);
	const endpoint = destination(ctx, target);
	const to = endpoint();
	if (!to) return;
	const id = s.key();
	const flight = { id, kind, text, ...from, scale: .82, opacity: 0 };
	const remove = () => { s.flights = s.flights.filter(f => f.id !== id); };
	s.flights = [...s.flights, flight];
	try {
		await tween(ctx.clock, {}, {}, { duration: ms, signal: ctx.presentationSignal, onUpdate: progress => {
			if (interrupted(ctx) || reducedMotion()) return remove();
			const end = endpoint() ?? to;
			const arc = Math.min(115, Math.min(from.y, end.y) * .56, Math.hypot(end.x - from.x, end.y - from.y) * .26);
			const p = progress * progress * (3 - 2 * progress);
			const point = arcFlight(from, end, p, arc);
			const scale = .82 + Math.sin(p * Math.PI) * .28 - p * .11;
			const opacity = Math.min(1, progress * 8, (1 - progress) * 7);
			s.flights = s.flights.map(f => f.id === id ? { ...f, ...point, scale, opacity } : f);
		} });
	} finally {
		remove();
	}
}

/** Roll a HUD counter (API units) on the presenter clock. */
async function roll(ctx: PresenterContext, s: CourtState, key: 'spinWin' | 'bonusTotal', target: number, ms = 420) {
	if (interrupted(ctx) || reducedMotion() || target === s[key]) { s[key] = target; return; }
	const box = { v: s[key] };
	await tween(ctx.clock, box, { v: target }, { duration: ms, ease: cubicOut, signal: ctx.presentationSignal, onUpdate: (p) => { s[key] = p >= 1 ? target : Math.round(box.v / 10_000) * 10_000; } });
	s[key] = target;
}

// ------------------------------------------------------------------------------------------- Hex Wheel
let timing: Promise<SpinTiming | null> | undefined;
const spinTiming = () => (timing ??= fetch(asset('ui/W1/spin.json'))
	.then((response) => response.ok ? response.json() as Promise<SpinTiming> : null).catch(() => null));

/** The wheel is still until a spellCast: grow over the board, spin once to the book's spell, light it, explain it, shrink. */
async function castWheel(ctx: PresenterContext, e: SpellCastEvent) {
	const s = court(ctx);
	const segment = SEGMENT[e.spell];
	const comboStep: 1 | 2 | undefined = e.combo ? (e.comboIndex === 1 ? 2 : 1) : undefined;
	const recordSpell = () => {
		s.lastSpell = e.spell;
		s.lastGuaranteed = e.guaranteed;
		s.comboSpells = e.combo
			? (e.comboIndex === 1 && s.comboSpells.length ? [s.comboSpells[0], e.spell] : [e.spell])
			: [];
	};
	const signal = ctx.presentationSignal;
	const skip = () => ctx.instant || ctx.clock.instant || signal?.aborted;
	const data = skip() ? null : await spinTiming();
	const target = wheelLanding(segment, data);
	const large = s.wheelStage !== s.stage;
	s.wheelStage = s.stage;
	const start = s.wheel.angle;
	const delta = ((target - start) % 360 + 360) % 360;
	const result = { angle: target, pointer: 0, segment, lit: true };
	if (skip() || !data?.poses.length) {
		recordSpell();
		s.wheel = { ...result, mode: 'slot' };
		return;
	}
	const good = e.spell !== 'dud';
	const mode = large ? 'big' : 'slot';
	if (large) s.act('point');
	s.wheel = { mode, angle: start, lit: false, segment, pointer: 0 };
	try {
		if (large && !reducedMotion()) {
			// The beam meets the rim on the existing spin cue. Its release overlaps the turn.
			await tween(ctx.clock, {}, {}, { duration: threadContactMs, signal, onUpdate: p => {
				s.threadMs = skip() || reducedMotion() ? 0 : p * threadContactMs;
			} });
		}
		if (!skip() && !reducedMotion()) {
			if (large) ctx.sound.play('spin_start');
			const duration = large ? 1500 : 545;
			const turn = wheelTurn(data, delta, large, ctx.turbo);
			let step = wheelStep(start), strike = -1000, heard = -1000;
			let stopped = false;
			await tween(ctx.clock, {}, {}, { duration, signal, onUpdate: p => {
				if (skip() || stopped) return;
				if (reducedMotion()) {
					stopped = true;
					s.threadMs = 0;
					s.wheel.angle = target;
					s.wheel.pointer = 0;
					return;
				}
				const angle = start + turn(p);
				const next = wheelStep(angle);
				const now = duration * p;
				if (s.threadMs) s.threadMs = now < threadReleaseMs ? threadContactMs + now : 0;
				if (next > step) {
					step = next;
					strike = now;
					if (now - heard >= (ctx.turbo ? 125 : 62)) {
						ctx.sound.play(large ? 'wheel_tick' : 'seal_pin');
						heard = now;
					}
				}
				const age = now - strike;
				s.wheel.angle = angle;
				s.wheel.pointer = -14 * Math.exp(-age / 48) * Math.cos(age / 22);
			} });
		}
		recordSpell();
		s.wheel = { ...result, mode };
		if (skip()) return;
		if (large) ctx.sound.play('wheel_stop');
		const { spell_good, spell_transmute } = ctx.config.sounds;
		if (large && e.spell === 'toadStorm') ctx.sound.play('storm_reed');
		else if (prelude(e.spell, spell_good?.src[0], spell_transmute?.src[0])) ctx.sound.play('spell_good');
		if (large) s.card = { spell: e.spell, good, guaranteed: e.guaranteed, combo: comboStep, from: e.transmute?.from, to: e.transmute?.to, key: s.key() };
		else if (comboStep) void say(ctx, t(ctx, 'doubleHexCallout', { step: comboStep, spell: t(ctx, `spell_${e.spell}`) }), 'gold', 1100);
		await wait(ctx.clock, large ? 620 : 160, signal);
	} finally {
		s.threadMs = 0;
		s.card = null;
		s.wheel = { ...result, mode: 'slot' };
		if (large) s.act('rest');
	}
	if (large && !skip() && !reducedMotion()) await wait(ctx.clock, 310, signal);
}

async function spellEffect(ctx: PresenterContext, e: SpellCastEvent) {
	if (e.spell === 'fireball') await fireballs(ctx, e.positions);
	else if (e.spell === 'transmute' && e.transmute) {
		const to = e.transmute.to;
		await transmuteWave(ctx, e.positions, (p) => replaceCell(ctx, p, to));
	} else if (e.spell === 'dud' && !ctx.instant) await dudPuff(ctx);
}

async function royalSneeze(ctx: PresenterContext, e: SpellCastEvent) {
	const s = court(ctx);
	const signal = ctx.presentationSignal;
	if (ctx.instant || ctx.clock.instant || signal?.aborted) return;
	s.act('sneeze');
	const key = s.key();
	s.callout = { text: t(ctx, 'royalSneeze', { spell: t(ctx, `spell_${e.spell}`) }), tone: 'gold', key };
	try {
		if (!reducedMotion()) await wait(ctx.clock, ctx.turbo ? 700 : 615, signal);
		if (ctx.clock.instant || signal?.aborted) return;
		ctx.sound.play('croak_royal');
		if (reducedMotion()) await wait(ctx.clock, 680, signal);
		else {
			s.breath = { fire: e.spell === 'fireball', phase: 0 };
			await tween(ctx.clock, {}, {}, { duration: 475, signal, onUpdate: phase => {
				if (s.breath && s.callout?.key === key) s.breath.phase = phase;
			} });
		}
	} finally {
		if (s.callout?.key === key) {
			s.callout = null;
			s.breath = null;
		}
	}
}

export async function spellCast(e: SpellCastEvent, ctx: PresenterContext) {
	const s = court(ctx);
	const signal = ctx.presentationSignal;
	const skip = () => ctx.instant || ctx.clock.instant || signal?.aborted;
	if (!skip() && !reducedMotion()) {
		const atlas = { fireball: 'X1_fireball', transmute: 'X2_transmute_wave', dud: 'X3_smoke_ring', toadStorm: 'X5_splash' };
		void flipbook(atlas[e.spell]);
	}
	try {
		if (e.source === 'royalSneeze') await royalSneeze(ctx, e);
		else await castWheel(ctx, e);
		await spellEffect(ctx, e);
	} finally {
		if (!ctx.instant) s.act('rest');
	}
}

export async function toadDrop(e: ToadDropEvent, ctx: PresenterContext) {
	const toads = toadsOf(ctx);
	const animated = !ctx.instant && !ctx.clock.instant && !ctx.presentationSignal?.aborted && !reducedMotion();
	if (animated) court(ctx).act('toadStorm');
	else if (!ctx.instant && !ctx.clock.instant && !ctx.presentationSignal?.aborted && e.toads.length) ctx.sound.play('toad_land');
	try {
		await Promise.all(e.toads.map(async (toad, i) => {
			if (animated && i) await wait(ctx.clock, i * 155, ctx.presentationSignal);
			replaceCell(ctx, toad, 'T');
			await toads?.drop(toad);
		}));
	} finally {
		if (animated) court(ctx).act('rest');
	}
}

export async function toadMultiply(e: ToadMultiplyEvent, ctx: PresenterContext) {
	const s = court(ctx);
	const toads = toadsOf(ctx);
	const finish = toAmount(ctx, e.win);
	if (interrupted(ctx)) { s.spinWin = finish; return; }
	s.spinWin = toAmount(ctx, e.baseWin);
	const terms = e.toads.map(toad => String(toad.plate));
	if (e.hoard) terms.push(t(ctx, 'hoardTerm', { hoard: e.hoard }));
	const equation = {
		base: ctx.money(s.spinWin), terms, multiplier: e.multiplier, hoard: e.hoard > 0,
		result: ctx.money(finish), shown: 0,
	};
	s.equation = equation;
	const current = () => s.equation?.terms === terms && !interrupted(ctx);
	try {
		await hold(ctx, 260);
		if (!current()) return;
		if (!reducedMotion()) ctx.sound.play('plate_fly');
		await Promise.all(e.toads.map(async (toad, i) => {
			await hold(ctx, i * 185);
			if (!current()) return;
			const entry = toads?.at(toad);
			const sign = entry?.sign;
			const alpha = sign?.alpha;
			const origin = entry ? signGlobal(entry) : (s.anchor('crown') ?? s.anchor('vault'));
			try {
				if (sign && !reducedMotion()) sign.alpha = .44;
				await fly(ctx, 'plate', `×${toad.plate}`, origin, `term-${i}`, 460);
			} finally {
				if (sign && !sign.destroyed && alpha !== undefined) sign.alpha = alpha;
			}
			if (!current()) return;
			s.equation = { ...equation, shown: Math.max(s.equation?.shown ?? 0, i + 1) };
			const rate = ctx.sound.rate;
			try {
				ctx.sound.rate = rate * plateRate(toad.plate);
				ctx.sound.play('plate_land');
				ctx.sound.play('plate_ring');
			} finally { ctx.sound.rate = rate; }
		}));
		if (!current()) return;
		if (e.hoard) {
			s.act('hoard');
			await fly(ctx, 'hoard', `+${e.hoard}`, s.anchor('vault'), `term-${terms.length - 1}`, 480);
			if (!current()) return;
			s.hoardPulse++;
		}
		s.equation = { ...equation, shown: terms.length };
		ctx.sound.play(s.bonusTotal > ctx.bet * ctx.cost ? 'multiply_hit' : 'counter_tick');
		s.spinWinPulse++;
		await roll(ctx, s, 'spinWin', finish, 450);
		if (current()) await hold(ctx, (ctx.turbo ? 570 : 750) * ctx.clock.speed);
	} finally {
		if (s.equation?.terms === terms) s.equation = null;
	}
}

export async function toadToPond(e: ToadToPondEvent, ctx: PresenterContext) {
	const s = court(ctx);
	const toads = toadsOf(ctx);
	if (interrupted(ctx)) { s.hoard = e.hoard; return; }
	const callout = say(ctx, t(ctx, 'toadsToHoard', { added: e.added }), 'grey', 1480);
	await hold(ctx, 290);
	const hop = async (entry: NonNullable<ReturnType<NonNullable<typeof toads>['at']>>, delayMs: number, targetAnchor: 'vault' | 'crown', pulseHoard: boolean) => {
		if (!toads) return;
		await hold(ctx, delayMs);
		if (interrupted(ctx)) return;
		const body = toads.detach(entry);
		if (!body) return;
		entry.body = null;
		const signal = ctx.presentationSignal;
		const quiet = () => interrupted(ctx) || reducedMotion() || body.destroyed;
		try {
			if (quiet()) return;
			ctx.sound.play('toad_hop');
			const primary = destination(ctx, targetAnchor);
			const fallback = targetAnchor === 'crown' ? destination(ctx, 'vault') : primary;
			const start = { x: body.x, y: body.y };
			const scale = body.scale.x;
			await tween(ctx.clock, body.scale, { x: scale * 1.1, y: scale * .86 }, { duration: 110, signal });
			if (quiet()) return;
			await tween(ctx.clock, {}, {}, { duration: 650, signal, onUpdate: p => {
				if (quiet()) { if (!body.destroyed) body.visible = false; return; }
				const end = primary() ?? fallback();
				if (!end) return;
				const arc = Math.sin(Math.PI * p);
				const lift = Math.min(start.y * .75, 85 + Math.abs(end.x - start.x) * .18);
				body.x = start.x + (end.x - start.x) * p;
				body.y = start.y + (end.y - start.y) * p - arc * lift;
				body.scale.set(scale * (1 - p ** 2 * .78));
				body.rotation = Math.sign(end.x - start.x) * arc * .32;
			} });
		} finally {
			if (!body.destroyed) body.destroy({ children: true });
			if (pulseHoard && !interrupted(ctx)) s.hoardPulse++;
		}
	};
	const hops: Promise<void>[] = e.toads.map(async (toad, i) => {
		const entry = toads?.at(toad);
		if (entry) await hop(entry, i * 165, 'vault', true);
	});
	const crowned = toads?.crowned();
	if (crowned && !e.toads.some((toad) => toad.reel === crowned.reel && toad.row === crowned.order)) {
		hops.push(hop(crowned, e.toads.length * 165, 'crown', false));
	}
	await Promise.all(hops);
	if (!interrupted(ctx)) {
		s.hoard = e.hoard;
		s.act('hoard');
		ctx.sound.play('hoard_add');
	}
	await callout;
}

// ------------------------------------------------------------------------------------------- Candles and stages
export async function meterCharge(e: MeterChargeEvent, ctx: PresenterContext) {
	const s = court(ctx);
	if (interrupted(ctx)) { s.charge = e.charges; s.litPip = -1; return; }
	const callout = say(ctx, t(ctx, 'noWinCandle'), 'grey', 1270);
	await hold(ctx, 240);
	await fly(ctx, 'flame', '', s.anchor('callout') ?? s.anchor('board'), `pip-${e.charges - 1}`, 620);
	if (!interrupted(ctx)) {
		s.charge = e.charges;
		s.litPip = e.charges - 1;
		s.act('candle');
		ctx.sound.play('candle_light');
	}
	await callout;
}

export async function stageUp(e: StageUpEvent, ctx: PresenterContext) {
	const s = court(ctx);
	const previous = s.hoard;
	const activated = !s.hoardActive && e.hoardActive;
	Object.assign(s, { stage: e.stage, maxStage: Math.max(s.maxStage, e.stage), hoard: e.hoard, hoardActive: e.hoardActive });
	// Replace the spin limit once; only describe changes recorded for this transition.
	if (ctx.view.freeSpins) ctx.view.freeSpins = { ...ctx.view.freeSpins, total: e.totalFs };
	if (interrupted(ctx)) return;
	const rewards: string[] = [];
	if (e.extraSpins) rewards.push(t(ctx, 'rewardSpins', { spins: e.extraSpins }));
	if (activated) rewards.push(t(ctx, 'rewardHoardActive'));
	if (e.hoardDoubled) rewards.push(t(ctx, 'hoardChange', { before: previous, after: e.hoard }));
	if (s.rows && e.rows > s.rows) rewards.push(t(ctx, 'rewardBoard', { reels: ctx.config.game.board.reels, rows: e.rows }));
	if (e.minToads > 1) rewards.push(t(ctx, 'rewardMinToads', { count: e.minToads }));
	const key = s.key();
	let still = reducedMotion();
	s.banner = { stage: e.stage, key, rewards, p: 0, still };
	s.act('stage');
	if (activated || e.hoardDoubled) s.hoardPulse++;
	ctx.sound.play('stage_up');
	playStageMusic(ctx, e.stage);
	try {
		await tween(ctx.clock, {}, {}, { duration: (ctx.turbo ? 1540 : 2450) * ctx.clock.speed,
			signal: ctx.presentationSignal, onUpdate: p => {
				if (interrupted(ctx) || s.banner?.key !== key) return;
				still ||= reducedMotion();
				s.banner = { ...s.banner, p, still };
			} });
	} finally {
		if (s.banner?.key === key) s.banner = null;
	}
}

/** Hex Hour layers share key and tempo: crossfade by stage at the same bar position. */
function playStageMusic(ctx: PresenterContext, stage: number, fadeMs = 480) {
	ctx.sound.playMusic(stage ? `music_stage${stage}` : 'music_free', fadeMs, { sync: true });
}

function setHexHourState(e: HexHourStartEvent, ctx: PresenterContext) {
	const s = court(ctx);
	Object.assign(s, { stage: e.stage, maxStage: e.stage, charge: e.charges, hoard: e.hoard, hoardActive: e.hoardActive, crownPlate: null, spinWin: 0, bonusTotal: ctx.view.win, includesBase: ctx.view.win > 0, creditAt: null });
	s.wheel = { ...s.wheel, mode: 'slot', lit: false, segment: null };
	return s;
}

export async function hexHourStart(e: HexHourStartEvent, ctx: PresenterContext) {
	const s = setHexHourState(e, ctx);
	const alreadyScored = s.scoredHexHourStart === e.index;
	s.scoredHexHourStart = undefined;
	if (!ctx.instant) s.act('hex');
	if (alreadyScored) return;
	if (!ctx.instant) {
		// The intro fanfare stacks over the first layer, which swells in under it.
		const intro = Boolean(ctx.config.sounds.hexhour_intro);
		if (intro) {
			ctx.sound.stopMusic(300);
			ctx.sound.play('hexhour_intro');
		}
		playStageMusic(ctx, e.stage, intro ? 2400 : 480);
	}
	await pause(ctx, 300);
}

// ------------------------------------------------------------------------------------------- Standard overrides

const LOW_SET = new Set<string>(LOWS);

/**
 * Pick a non-conflicting symbol for the Crown Toad's math cell on Spins 2..N so all 42 cells spin freely
 * without any frog stuck on the grid, while never contradicting Fireball, Transmute, or 8+ scatter wins.
 */
export function chooseUncoveredSymbol(
	board: { name: string }[][],
	held: CrownToadEvent,
	upcoming?: Iterable<BaseBookEvent>,
): string {
	const rows = Math.max(0, (board[0]?.length ?? 2) - 2);
	const spinEvents: BaseBookEvent[] = [];
	for (const ev of upcoming ?? []) {
		if (ev.type === 'reveal' || ev.type === 'freeSpinEnd' || ev.type === 'finalWin') break;
		spinEvents.push(ev);
	}
	let hasFireball = false;
	let transmuteFrom: string | null = null;
	let transmuteTo: string | null = null;
	const winSymbols = new Set<string>();
	const peak: Record<string, number> = {};
	const cols = board.map((col) => col.slice(1, rows + 1).map((cell) => cell.name));
	if (cols[held.position.reel] && held.position.row >= 1 && held.position.row <= rows) {
		cols[held.position.reel][held.position.row - 1] = '__CROWN__';
	}
	const sample = () => {
		const counts: Record<string, number> = {};
		for (const col of cols) {
			for (const name of col) {
				if (name === '__CROWN__') continue;
				counts[name] = (counts[name] ?? 0) + 1;
			}
		}
		for (const [name, count] of Object.entries(counts)) {
			if (count > (peak[name] ?? 0)) peak[name] = count;
		}
	};
	sample();
	for (const ev of spinEvents) {
		if (ev.type === 'spellCast') {
			const cast = ev as SpellCastEvent;
			if (cast.spell === 'fireball') hasFireball = true;
			if (cast.spell === 'transmute' && cast.transmute) {
				transmuteFrom = cast.transmute.from;
				transmuteTo = cast.transmute.to;
				for (const pos of cast.positions) {
					if (cols[pos.reel] && pos.row >= 1 && pos.row <= rows) cols[pos.reel][pos.row - 1] = cast.transmute.to;
				}
				sample();
			}
		} else if (ev.type === 'toadDrop') {
			for (const td of (ev as ToadDropEvent).toads) {
				if (cols[td.reel] && td.row >= 1 && td.row <= rows) cols[td.reel][td.row - 1] = 'T';
			}
			sample();
		} else if (ev.type === 'winInfo') {
			for (const w of (ev as WinInfoEvent).wins) winSymbols.add(w.symbol);
		} else if (ev.type === 'tumbleBoard') {
			const tb = ev as TumbleBoardEvent;
			for (let r = 0; r < cols.length; r++) {
				const dead = new Set(tb.explodingSymbols.filter((p) => p.reel === r).map((p) => p.row - 1));
				if (!dead.size) continue;
				const kept = cols[r].filter((_, idx) => !dead.has(idx));
				const incoming = (tb.newSymbols[r] ?? []).map((cell) => cell.name);
				cols[r] = [...incoming, ...kept].slice(0, rows);
			}
			sample();
		}
	}
	const covered = held.covered;
	if (
		covered &&
		covered !== 'S' &&
		covered !== 'T' &&
		!winSymbols.has(covered) &&
		!(hasFireball && LOW_SET.has(covered)) &&
		covered !== transmuteFrom &&
		covered !== transmuteTo &&
		(peak[covered] ?? 0) < 7
	) {
		return covered;
	}
	const candidates = PREMIUMS.filter((sym) => !winSymbols.has(sym) && sym !== transmuteTo);
	const pool = candidates.length ? candidates : [...PREMIUMS];
	return [...pool].sort((a, b) => (peak[a] ?? 0) - (peak[b] ?? 0))[0];
}

async function reveal(e: RevealEvent, ctx: PresenterContext) {
	const s = court(ctx);
	s.clearMatch();
	const previous = ctx.reels.visibleSymbols();
	s.chainDepth = 0;
	if (!ctx.instant && !inBonus(ctx)) {
		s.act('cast');
		ctx.sound.play('cast_rune');
		for (const event of ctx.upcoming?.() ?? []) {
			if (event.type === 'freeSpinTrigger') { warmRoyalSeal(); break; }
		}
	}
	const next = ctx.upcoming?.()[Symbol.iterator]().next().value;
	const heldCrown = next?.type === 'crownToad' && (next as CrownToadEvent).phase === 'held'
		? (next as CrownToadEvent)
		: undefined;
	toadsOf(ctx)?.clear();
	resetTints(ctx);
	const column = e.board[0];
	if (column) await growPresentationBoard(ctx, column.length - 2);
	if (ctx.presentationSignal?.aborted) return;
	if (heldCrown) s.crownPlate = heldCrown.plate;
	const replacement = heldCrown ? chooseUncoveredSymbol(e.board, heldCrown, ctx.upcoming?.()) : undefined;
	const board = heldCrown && replacement
		? e.board.map((col, r) => (r === heldCrown.position.reel
			? col.map((sym, row) => (row === heldCrown.position.row ? { name: replacement } : sym))
			: col))
		: e.board;
	const reduced = reducedMotion();
	teased.set(ctx, !reduced && !ctx.turbo && (e.anticipation ?? []).some(n => n > 0));
	if (ctx.instant) {
		ctx.reels.clearHighlight();
		ctx.reels.setBoard(board);
		return;
	}
	await stamp(ctx, { ...e, board }, previous);
	if (ctx.presentationSignal?.aborted) return;
	if (inBonus(ctx)) playStageMusic(ctx, court(ctx).stage);
	if (reduced || reducedMotion()) return;
	const books = hexbookTease(board, ctx.upcoming?.());
	if (!books.length) return nearMiss(ctx);
	teased.set(ctx, true);

	ctx.sound.play('hexbook_tease');
	const motion = !reducedMotion();
	const duration = motion && !ctx.turbo ? 680 : 280;
	const views = books.flatMap((position) => {
		const view = ctx.reels.view(position);
		return view ? [{ art: view.art, original: view.art.rotation }] : [];
	});
	try {
		await Promise.all([
			ctx.reels.highlight(books, false),
			tween(ctx.clock, { p: 0 }, { p: 1 }, { duration, ease: (p) => p, onUpdate: (p) => {
				if (motion) views.forEach(({ art, original }, i) => {
					art.rotation = original + Math.sin(p * Math.PI) * Math.sin(p * Math.PI * 8 + i * 1.7) * 0.085;
				});
			} }),
		]);
	} finally {
		for (const { art, original } of views) art.rotation = original;
		ctx.reels.clearHighlight();
	}
}

// ------------------------------------------------------------------------------------------- Near miss
const teased = new WeakMap<PresenterContext, boolean>();
const NEAR_MISS_MS = 500;
const NEAR_MISS_SILENCE_MS = 250;

/**
 * Base game only: when a held or teased spin ends on exactly 3 Hexbooks and the delivered book has no
 * trigger, hold a 500 ms beat: books deflate, the music drops out for 250 ms, then play resumes.
 * Waits while later events in the same spin can still change the board (tumbles, a Royal Sneeze).
 */
async function nearMiss(ctx: PresenterContext) {
	if (ctx.instant || inBonus(ctx) || !teased.get(ctx)) return;
	const books = ctx.reels.visibleSymbols().flatMap((col, reel) => col.flatMap((id, row) => (id === 'S' ? [{ reel, row: row + 1 }] : [])));
	if (books.length !== 3) return;
	const upcoming = [...(ctx.upcoming?.() ?? [])];
	const next = upcoming.find((n) => n.type !== 'winInfo' && n.type !== 'updateTumbleWin' && n.type !== 'setTumbleWin');
	if (next && (next.type === 'tumbleBoard' || next.type === 'spellCast')) return;
	const end = upcoming.findIndex((n) => n.type === 'reveal' || n.type === 'finalWin');
	if (upcoming.slice(0, end < 0 ? undefined : end).some((n) => n.type === 'freeSpinTrigger')) return;
	teased.set(ctx, false);
	ctx.sound.play('tease_miss');
	ctx.sound.duckMusic(0, 40);
	void wait(ctx.clock, NEAR_MISS_SILENCE_MS).then(() => ctx.sound.unduckMusic(220));
	await deflateBooks(ctx, books, ctx.turbo ? NEAR_MISS_MS / 2 : NEAR_MISS_MS);
}

async function tumbleBoard(e: TumbleBoardEvent, ctx: PresenterContext) {
	// Tumble replacements occupy the top N visible cells of each column after landing.
	// Observe those cells, not newSymbols[0] (SDK padding) or books that only moved down.
	const before = ctx.reels.visibleSymbols().flat().filter((id) => id === 'S').length;
	const removed = e.explodingSymbols.filter((p) => ctx.reels.view(p)?.id === 'S').length;
	const reduced = reducedMotion();
	const speed = ctx.clock.speed;
	const s = court(ctx);
	const showClear = !ctx.instant && s.matchCells.length > 0;
	const clear = (reduced ? 75 : ctx.turbo ? 58 : showClear ? matchCadence(s.chainDepth).clear : 114) * speed;
	const release = showClear ? tween(ctx.clock, {}, {}, {
		duration: clear, signal: ctx.presentationSignal, onUpdate: p => {
			s.matchStill ||= reducedMotion();
			s.matchRelease = p * .5;
		},
	}) : undefined;
	try {
		await Promise.all([release, playTumble(e, ctx, undefined, {
			clear,
			fall: 75 * speed,
			dissolve: reduced,
			signal: ctx.presentationSignal,
			refill: async (drops) => {
				resetTints(ctx);
				if (!ctx.instant) await refill(ctx, drops, showClear ? s.chainDepth : 0);
			},
		})]);
	} finally {
		s.clearMatch();
	}
	resetTints(ctx);
	if (ctx.instant || ctx.presentationSignal?.aborted) return;
	let count = before - removed;
	const landed = ctx.reels.visibleSymbols().flatMap((col, reel) => {
		const incoming = col.slice(0, e.newSymbols[reel]?.length ?? 0);
		return incoming.filter((id) => id === 'S');
	});
	for (const _book of landed) {
		const level = Math.min(++count, 4);
		const rate = ctx.sound.rate;
		try {
			ctx.sound.rate = rate * (1 + (level - 1) * 0.07);
			const cue = `hexbook_drop_${Math.min(level, 3)}`;
			ctx.sound.play(ctx.config.sounds[cue] ? cue : 'hexbook_drop');
		} finally {
			ctx.sound.rate = rate;
		}
		if (landed.length > 1) await pause(ctx, 95);
	}
	await nearMiss(ctx);
}

function updateFreeSpin(e: UpdateFreeSpinEvent, ctx: PresenterContext) {
	std.updateFreeSpin(e, ctx);
	if (!ctx.instant && e.amount >= e.total - 1) void ctx.sound.warm(['hexhour_outro']);
	const s = court(ctx);
	s.spinWin = 0;
	s.equation = null;
	s.comboSpells = [];
	s.lastGuaranteed = false;
}

// ------------------------------------------------------------------------------------------- Base win tiers
/** Nice win: from 2x the total bet up to the first big-win tier. Cells sparkle; no banner. */
const NICE_WIN = 2;
const totalBet = (ctx: PresenterContext) => ctx.bet * ctx.cost;
const firstTier = (ctx: PresenterContext) => Math.min(...ctx.config.tiers.filter((t) => !t.maxWin).map((t) => t.minMultiplier));
const cents = (v: number) => Math.round(v / 10_000) * 10_000;

/** The base round's win from the delivered book (the next setWin), as a multiple of the total bet. */
function roundMultiple(ctx: PresenterContext) {
	const bet = totalBet(ctx);
	for (const next of ctx.upcoming?.() ?? []) {
		if (next.type === 'setWin') return bet > 0 ? toAmount(ctx, (next as SetWinEvent).amount) / bet : 0;
		if (next.type === 'freeSpinTrigger' || next.type === 'finalWin') break;
	}
	return 0;
}

/** Snap most of the way, then settle on the book amount with an ease-out (never linear). */
async function snapSettle(ctx: PresenterContext, target: number, ms: number) {
	const from = ctx.view.win;
	if (ctx.instant || reducedMotion() || target <= from) { ctx.view.win = target; return; }
	const box = { v: from + (target - from) * 0.8 };
	ctx.view.win = cents(box.v);
	await tween(ctx.clock, box, { v: target }, { duration: ms, ease: cubicOut, onUpdate: (p) => { ctx.view.win = p >= 1 ? target : cents(box.v); } });
	ctx.view.win = target;
}

async function winInfo(e: WinInfoEvent, ctx: PresenterContext) {
	if (ctx.instant || !e.wins.length) return;
	const board = ctx.reels.visibleSymbols();
	const groups = e.wins.map(({ symbol, positions, win }) => ({
		symbol, amount: toAmount(ctx, win), positions: positions.filter(({ reel, row }) =>
			Number.isInteger(row) && row > 0 && row <= (board[reel]?.length ?? 0)),
	})).filter(group => group.positions.length);
	const positions = groups.flatMap(group => group.positions);
	if (!positions.length) return;
	const reduced = reducedMotion();
	const s = court(ctx);
	s.matchStill = reduced;
	s.matchRead = s.matchRelease = 0;
	s.matchCells = positions;
	const rows = s.rows || ctx.config.game.board.rows[0];
	const center = positions.reduce((sum, cell) => sum + cell.row, 0) / positions.length;
	s.act('match', (center - .5) * 2 / rows - 1);
	s.chainDepth++;
	s.matchAmount = toAmount(ctx, e.totalWin);
	s.matches = groups.map(({ symbol, positions, amount }) => ({ symbol, count: positions.length, amount }));
	try {
		const rate = ctx.sound.rate;
		try {
			// Neutral feedback for the match. The book's settled total alone owns win music.
			ctx.sound.rate = matchRate(s.chainDepth);
			ctx.sound.play('match_glass');
		} finally {
			ctx.sound.rate = rate;
		}
		await holdMatch(ctx, positions, reduced);
		if (ctx.presentationSignal?.aborted) return;
		// A single fleck of light passes the focus from the board to the running total.
		// No amount is inferred here. Only the subsequent book events change the ledger.
		const target = inBonus(ctx) ? 'spin-win' : 'payout';
		if (!reduced && !reducedMotion() && !ctx.turbo) {
			const origin = ctx.reels.toGlobal(ctx.reels.cellCenter(positions[Math.floor(positions.length / 2)]));
			void fly(ctx, 'spark', '', origin, target, 245 * ctx.clock.speed);
		}
	} finally {
		const next = [...(ctx.upcoming?.() ?? [])].find(n => n.type !== 'updateTumbleWin' && n.type !== 'setTumbleWin');
		if (interrupted(ctx) || next?.type !== 'tumbleBoard') s.clearMatch();
	}
}

async function holdMatch(ctx: PresenterContext, positions: Position[], reduced: boolean) {
	const s = court(ctx);
	const winners = positions.flatMap(pos => {
		const view = ctx.reels.view(pos);
		return view ? [{ art: view.art, x: view.art.scale.x, y: view.art.scale.y, delay: matchDelay(pos, s.chainDepth) }] : [];
	});
	const reading = (reduced ? 350 : ctx.turbo ? 230 : matchCadence(s.chainDepth).read) + (s.matches.length > 1 && !ctx.turbo ? 100 : 0);
	try {
		await tween(ctx.clock, {}, {}, {
			duration: reading * ctx.clock.speed, signal: ctx.presentationSignal, onUpdate: p => {
				s.matchStill ||= reducedMotion();
				s.matchRead = p;
				for (const { art, x, y, delay } of winners) {
					const scale = s.matchStill ? 1 : 1 + .066 * lift(matchPhase(p, delay));
					art.scale.set(x * scale, y * scale);
				}
			},
		});
	} finally {
		for (const { art, x, y } of winners) art.scale.set(x, y);
	}
}

async function updateTumbleWin(e: TumbleWinEvent, ctx: PresenterContext) {
	if (!inBonus(ctx)) {
		if (roundMultiple(ctx) < NICE_WIN) return std.updateTumbleWin(e, ctx);
		// Nice or bigger round: the round result owns the win cue, so the running total only counts.
		ctx.winCueShown = true;
		return snapSettle(ctx, toAmount(ctx, e.amount), 245);
	}
	const s = court(ctx);
	s.spinWinPulse++;
	await roll(ctx, s, 'spinWin', toAmount(ctx, e.amount), 360);
}

async function setWin(e: SetWinEvent, ctx: PresenterContext) {
	if (!inBonus(ctx)) {
		const amount = toAmount(ctx, e.amount);
		const multiple = totalBet(ctx) > 0 ? amount / totalBet(ctx) : 0;
		if (multiple < NICE_WIN || multiple >= firstTier(ctx)) return std.setWin(e, ctx);
		ctx.winCueShown = true;
		if (ctx.instant) { ctx.view.win = amount; return; }
		ctx.sound.play('win_nice');
		await snapSettle(ctx, amount, 700);
		await wait(ctx.clock, 500);
		return;
	}
	court(ctx).spinWin = toAmount(ctx, e.amount);
}

/** Hex Hour: update the fixed bonus counter to the running total reported by the book. */
async function setTotalWin(e: SetTotalWinEvent, ctx: PresenterContext) {
	if (!inBonus(ctx)) return std.setTotalWin(e, ctx);
	const s = court(ctx);
	const target = toAmount(ctx, e.amount);
	showRoundGain(ctx, target);
	const fromVault = e.index === s.creditAt;
	s.creditAt = null;
	if (!ctx.instant && !ctx.presentationSignal?.aborted && target !== s.bonusTotal && (s.spinWin > 0 || fromVault)) {
		if (!fromVault) ctx.sound.play('counter_tick');
		s.totalPulse++;
	}
	await roll(ctx, s, 'bonusTotal', target, fromVault ? 260 : 450);
	ctx.view.win = target;
}

async function freeSpinTrigger(e: FreeSpinTriggerEvent, ctx: PresenterContext) {
	const s = court(ctx);
	const before = ctx.view.freeSpins?.total ?? 0;
	if (e.type === 'freeSpinRetrigger' || ctx.instant) {
		if (e.type === 'freeSpinRetrigger' && !ctx.instant && e.totalFs > before) s.spinsPop = { text: `+${e.totalFs - before}`, key: s.key() };
		await std.freeSpinTrigger(e, ctx);
		if (e.type === 'freeSpinTrigger') {
			s.wheel = { ...s.wheel, mode: 'slot' };
			resizePresentationBoard(ctx, s.rows || ctx.config.game.board.rows[0]);
		}
		return;
	}

	// The paired start immediately follows the award in a full book. Project its existing state
	// under the full cover, then let the normal handler consume it without a second intro sting.
	warmRoyalSeal();
	const next = ctx.upcoming?.()[Symbol.iterator]().next().value;
	const start = next?.type === 'hexHourStart' && !checkHexHourStart(next as unknown as Record<string, unknown>) ? next as HexHourStartEvent : undefined;
	const opening = M.openBonusBoard && start
		? [...(ctx.upcoming?.() ?? [])].find((event): event is RevealEvent => event.type === 'reveal' && (event as RevealEvent).gameType === 'freegame')
		: undefined;
	const seen = new Set<string>();
	const { width, height } = ctx.stage.layout;
	const sources = e.positions.flatMap((pos) => {
		const key = `${pos.reel}:${pos.row}`;
		if (seen.has(key) || pos.reel < 0 || pos.reel >= ctx.config.game.board.reels || pos.row < 1 || pos.row * ctx.config.cell.height > ctx.reels.boardHeight) return [];
		seen.add(key);
		const p = ctx.reels.toGlobal(ctx.reels.cellCenter(pos));
		return [{ x: p.x / width, y: p.y / height }];
	});
	const variant = hexbookEntry(ctx.config.game.betModes, ctx.cost, sources.length);
	const natural = variant === 'natural' || variant === 'strong';
	const stage = start?.stage ?? 0;
	await playHexbook(ctx, {
		variant, reduced: reducedMotion(), sources,
		label: natural ? (sources.length ? t(ctx, 'hexbookLanded', { count: sources.length }) : '') : ctx.config.game.betModes[variant]?.label ?? '',
		title: t(ctx, 'freeSpinsWon'), spins: t(ctx, 'freeSpinsCount', { count: e.totalFs }),
		rule: start?.openingToadStorm ? t(ctx, 'hexbookOpeningStorm') : stage ? t(ctx, 'stageBanner', { stage, name: t(ctx, `stageName${stage}`) }) : '',
		skipLabel: t(ctx, 'hexbookSkip'), continueLabel: t(ctx, 'hexbookContinue'),
	}, (frame, action) => {
		s.takeover = frame;
		s.takeoverAction = action;
	}, async () => {
		if (start) {
			setHexHourState(start, ctx);
			s.scoredHexHourStart = start.index;
		} else s.wheel = { ...s.wheel, mode: 'slot' };
		await std.freeSpinTrigger(e, { ...ctx, instant: true });
		resizePresentationBoard(ctx, opening ? opening.board[0].length - 2 : s.rows || ctx.config.game.board.rows[0]);
		if (opening) ctx.reels.setBoard(opening.board);
	}, () => {
		ctx.sound.play(ctx.config.sounds.hexhour_intro && !ctx.turbo ? 'hexhour_intro' : 'freespins_intro');
		playStageMusic(ctx, stage, ctx.turbo ? 300 : 660);
	});
}

/** Show the settled book total, then close the court before resetting under the seal. */
async function freeSpinEnd(e: FreeSpinEndEvent, ctx: PresenterContext) {
	const s = court(ctx);
	// freeSpinEnd excludes the triggering spin. Never add the transfer to either book value.
	const bonus = toAmount(ctx, e.amount);
	const amount = s.includesBase ? s.bonusTotal : bonus;
	async function restoreHall() {
		toadsOf(ctx)?.clear();
		ctx.view.freeSpins = null;
		ctx.view.multiplier = 1;
		ctx.view.scene = 'base';
		ctx.view.win = amount;
		s.resetBonus();
		resizePresentationBoard(ctx, ctx.config.game.board.rows[0]);
		await ctx.stage.showScene('base', 0);
	}
	if (ctx.instant) {
		await restoreHall();
		ctx.sound.playMusic('music_base');
		return;
	}
	const earned = amount > ctx.bet * ctx.cost;
	const variant = hexbookEntry(ctx.config.game.betModes, ctx.cost, s.maxStage > 1 ? 5 : 4);
	if (earned) await celebrateRoundWin(ctx, amount);
	await playHexbook(ctx, {
		variant, sources: [], reduced: reducedMotion(), title: t(ctx, 'summaryTitle'),
		label: t(ctx, s.includesBase ? 'roundTotal' : 'bonusTotal'), spins: ctx.money(amount), rule: '',
		skipLabel: t(ctx, 'hexbookSkip'), continueLabel: t(ctx, 'hexbookReturn'),
		exit: { earned, stats: [
			s.includesBase ? [t(ctx, 'bonusTotal'), ctx.money(bonus)] : [t(ctx, 'roundStake'), ctx.money(totalBet(ctx))],
			[t(ctx, 'summarySpins'), String(ctx.view.freeSpins?.current ?? 0)],
			[t(ctx, 'summaryStage'), s.maxStage ? t(ctx, `stageName${s.maxStage}`) : t(ctx, 'summaryNoStage')],
			[t(ctx, 'summaryHoard'), `+${s.hoard}`],
		] },
	}, (frame, action) => {
		s.takeover = frame;
		s.takeoverAction = action;
	}, restoreHall, () => {
		if (earned && ctx.config.sounds.hexhour_outro && !ctx.turbo) ctx.sound.play('hexhour_outro');
		ctx.sound.playMusic('music_base', ctx.turbo ? 220 : 520);
	});
}

// ---------------------------------------------------------------------------------------- Royal Treasury
/**
 * On Spin 1 (`crowned`), crown the highest toad from the opening Toad Storm and bank its multiplier on the
 * Royal Hoard panel. On subsequent spins (`held`), the board clears freely with no toad stuck on the grid
 * while the banked Crown Toad multiplier keeps applying from the HUD rail on every winning spin.
 */
export async function crownToad(e: CrownToadEvent, ctx: PresenterContext) {
	const s = court(ctx);
	s.crownPlate = e.plate;
	if (e.phase === 'held') return;
	const label = t(ctx, 'crownBadge');
	replaceCell(ctx, e.position, 'T');
	if (!interrupted(ctx)) {
		ctx.sound.play('spell_good');
		void say(ctx, t(ctx, 'crownToadCallout', { plate: e.plate }), 'gold', 1550);
	}
	await toadsOf(ctx)?.crown(e.position, true, label);
}

/** One seal, one book amount. The next setTotalWin alone can move the running total. */
export async function hoardPayout(e: HoardPayoutEvent, ctx: PresenterContext) {
	const s = court(ctx);
	const signal = ctx.presentationSignal;
	const skip = () => ctx.instant || ctx.clock.instant || signal?.aborted;
	s.creditAt = null;
	if (!inBonus(ctx) || e.amount <= 0 || skip()) return;
	const amount = toAmount(ctx, e.amount);
	let still = reducedMotion();
	let delivered = false;
	s.act('hoard');
	ctx.sound.play('vault_key');
	s.transfer = { amount, p: 0, still };
	try {
		// Preserve a readable hold in Turbo. Clock skip and cancellation both flush the tween.
		const duration = (still ? 680 : ctx.turbo ? 930 : 1320) * ctx.clock.speed;
		await tween(ctx.clock, {}, {}, { duration, signal, onUpdate: (p) => {
			if (skip()) return;
			still ||= reducedMotion();
			s.transfer = { amount, p, still };
			if (p >= .93 && !delivered) {
				delivered = true;
				ctx.sound.play('vault_contact');
			}
		} });
		if (!skip() && delivered) s.creditAt = e.index + 1;
	} finally {
		s.transfer = null;
	}
}

type Handler = (event: GameBookEvent, ctx: PresenterContext) => Promise<void> | void;

/** Custom events plus the standard events this title presents differently in Hex Hour. */
export const handlers: Partial<Record<string, Handler>> = {
	hexHourStart: hexHourStart as Handler,
	spellCast: spellCast as Handler,
	toadDrop: toadDrop as Handler,
	toadMultiply: toadMultiply as Handler,
	toadToPond: toadToPond as Handler,
	meterCharge: meterCharge as Handler,
	stageUp: stageUp as Handler,
	crownToad: crownToad as Handler,
	hoardPayout: hoardPayout as Handler,
	reveal: reveal as Handler,
	tumbleBoard: tumbleBoard as Handler,
	updateFreeSpin: updateFreeSpin as Handler,
	updateTumbleWin: updateTumbleWin as Handler,
	winInfo: winInfo as Handler,
	setWin: setWin as Handler,
	setTotalWin: setTotalWin as Handler,
	freeSpinTrigger: freeSpinTrigger as Handler,
	freeSpinRetrigger: freeSpinTrigger as Handler,
	freeSpinEnd: freeSpinEnd as Handler,
};
