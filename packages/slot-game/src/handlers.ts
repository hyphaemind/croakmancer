/**
 * Standard book-event handlers for every SDK event type (studio-slot-core/events.ts). Each handler:
 *   - only presents data from the event (never computes outcomes),
 *   - is awaited by the book player (visual order == book order),
 *   - honours ctx.instant (resume fast-forward: state only, no animation/sound) and ctx.turbo,
 *   - throws on malformed data (guards run first; BookPlaybackError carries index and type).
 * Games add or override handlers through SlotGameConfig.handlers.
 */
import { countUp, wait } from 'studio-slot-animation';
import type {
	FinalWinEvent,
	FreeSpinEndEvent,
	FreeSpinTriggerEvent,
	RevealEvent,
	SetTotalWinEvent,
	SetWinEvent,
	StandardBookEvent,
	TumbleBoardEvent,
	TumbleWinEvent,
	UpdateFreeSpinEvent,
	UpdateGlobalMultEvent,
	WinInfoEvent,
	WincapEvent,
} from 'studio-slot-core';
import { tierLadder, type TierSegment, type WinTier, type ReelLanding, type TumbleMotion } from 'studio-slot-pixi';
import { toAmount, type PresenterContext } from './context';

type Handler<E> = (event: E, ctx: PresenterContext) => Promise<void> | void;

const pause = (ctx: PresenterContext, ms: number) => (ctx.instant ? Promise.resolve() : wait(ctx.clock, ctx.turbo ? ms * 0.35 : ms));

function scatterColumnLanded(ctx: PresenterContext, reel: number) {
	const views = [1, 2, 3, 4, 5, 6, 7, 8].map((row) => ctx.reels.view({ reel, row })).filter(Boolean);
	let landed = false;
	for (const v of views) {
		if (v && v.isSpecial && v.id === (ctx.config.game.symbols.find((s) => s.kind === 'scatter')?.id ?? 'S')) {
			landed = true;
			void v.land(ctx.clock);
		}
	}
	return landed;
}

const reducedMotion = () => globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;

/** Comparison is against the paid mode cost, not the base denomination. */
function profit(ctx: PresenterContext, amount: number) {
	const bet = ctx.bet * ctx.cost;
	return bet > 0 && amount > bet ? amount / bet : 0;
}

/** A single small win beat when an authoritative running round total first exceeds the stake. */
export function showRoundGain(ctx: PresenterContext, amount: number) {
	const multiple = profit(ctx, amount);
	if (!multiple || ctx.winCueShown) return false;
	ctx.winCueShown = true;
	if (ctx.instant) return false;
	ctx.sound.play(multiple >= 5 ? 'win_medium' : 'win_small');
	if (!reducedMotion()) {
		const { width, height } = ctx.stage.layout;
		ctx.particles.burst(width / 2, height / 2, 24, 0.55);
	}
	return true;
}

async function rollWin(ctx: PresenterContext, target: number) {
	if (showRoundGain(ctx, target) && !reducedMotion() && target > ctx.view.win) {
		await countUp(ctx.clock, ctx.view.win, target, ctx.turbo ? 180 : 480, (v) => {
			ctx.view.win = Math.min(target, Math.round(v / 10_000) * 10_000);
		});
	}
	ctx.view.win = target;
}

/** Total-bet tiers the amount reached, plus the max-win tier when the round pays the game's cap. */
export function winLadder(ctx: PresenterContext, amount: number): WinTier[] {
	const multiple = profit(ctx, amount);
	if (!multiple) return [];
	const tiers = ctx.config.tiers.map((t) => ({ ...t, label: ctx.i18n.t(t.labelKey) }));
	const ladder: WinTier[] = tierLadder(tiers.filter((t) => !t.maxWin), multiple);
	const cap = ctx.config.game?.wincap;
	if (ladder.length && cap && amount >= Math.round(cap * ctx.bet)) ladder.push(...tiers.filter((t) => t.maxWin));
	return ladder;
}

/** Big-win music: duck the main bed about -10 dB, run the tier's build-up bed as a layer, restore after. */
const BED_DUCK = 0.32;

export async function celebrateRoundWin(ctx: PresenterContext, amount: number) {
	const multiple = profit(ctx, amount);
	if (!multiple) return;
	const ladder = winLadder(ctx, amount);
	if (!ladder.length) return rollWin(ctx, amount);
	ctx.winCueShown = true;
	if (!ctx.instant) {
		const bet = ctx.bet * ctx.cost;
		const reduced = reducedMotion();
		const turbo = ctx.turbo;
		const cap = Math.round((ctx.config.game?.wincap ?? 0) * ctx.bet);
		const maxTier = new Set(ctx.config.tiers.filter((t) => t.maxWin).map((t) => t.id));
		const threshold = (tier: WinTier) => (maxTier.has(tier.id) ? cap : Math.round(tier.minMultiplier * bet));
		// Ascending segments: each tier's slice runs from its own threshold up to the next tier's threshold
		// (or the final amount for the last tier), so the counter never runs backwards or stops for long.
		const segments: TierSegment[] = ladder.map((tier, i) => {
			const from = i === 0 ? 0 : Math.min(amount, threshold(tier));
			const to = i < ladder.length - 1 ? Math.min(amount, threshold(ladder[i + 1])) : amount;
			// A long climb inside the last tier (e.g. 100x to 3,000x) gets up to twice its slice.
			const tail = i === ladder.length - 1 && from > 0 ? Math.min(2, 1 + 0.35 * Math.log10(Math.max(1, to / from))) : 1;
			const durationMs = tier.durationMs * tail * (turbo ? 0.4 : 1);
			const silenceMs = tier.silenceMs && turbo ? tier.silenceMs * 0.6 : tier.silenceMs;
			return { tier: { ...tier, durationMs, silenceMs, reducedMotion: reduced }, from, to };
		});
		const sound = ctx.sound;
		const bed = (tier: WinTier) => `music_bigwin_${tier.id}`;
		const beds = ladder.some((t) => ctx.config.sounds[bed(t)]);
		sound.play('win_big');
		if (beds) sound.duckMusic?.(BED_DUCK, 300);
		try {
			await ctx.celebration.play(segments, amount, (v) => ctx.money(v >= amount ? amount : Math.round(v / 10_000) * 10_000), {
				onTierEnter: (tier: WinTier) => {
					sound.play(`tier_${tier.id}`);
					if (!ctx.config.sounds[bed(tier)]) return;
					// After a silence beat the new bed swells in instead of cutting in.
					if (tier.silenceMs) sound.duckMusic?.(BED_DUCK, 200);
					sound.playLayer?.(bed(tier), tier.silenceMs ? 1400 : 250);
				},
				onSilence: () => {
					sound.stopLayer?.(90);
					sound.duckMusic?.(0, 90);
				},
				onSkip: (tier: WinTier) => sound.play(`tier_${tier.id}`),
				onLand: () => {
					if (ctx.config.sounds.bigwin_landing) sound.play('bigwin_landing');
				},
			});
		} finally {
			if (beds) {
				sound.stopLayer?.(500);
				sound.unduckMusic?.(700);
			}
		}
	}
	ctx.view.win = amount;
}

export async function reveal(e: RevealEvent, ctx: PresenterContext, motion?: ReelLanding) {
	ctx.reels.clearHighlight();
	if (ctx.instant) {
		ctx.reels.setBoard(e.board);
		return;
	}
	if (!ctx.reels.spinning && !motion?.dissolve) {
		ctx.reels.spinAll();
		ctx.sound.play('spin_start');
		if (!motion) await wait(ctx.clock, ctx.turbo ? 120 : 380);
	}
	await ctx.reels.stopAll(
		e.board,
		ctx.turbo || motion?.dissolve ? [] : e.anticipation,
		(reel) => {
			const scatter = !motion?.dissolve && scatterColumnLanded(ctx, reel);
			ctx.sound.play(scatter ? 'reel_stop_scatter' : 'reel_stop');
		},
		() => ctx.sound.play('anticipation'), motion,
	);
}

export const winInfo: Handler<WinInfoEvent> = async (e, ctx) => {
	if (ctx.instant || !e.wins.length) return;
	const positions = e.wins.flatMap((w) => w.positions);
	ctx.sound.play('counter_tick');
	await ctx.reels.highlight(positions, false);
	await pause(ctx, 600);
};

export const setWin: Handler<SetWinEvent> = async (e, ctx) => {
	if (ctx.view.freeSpins) return; // Inside a feature this is the spin amount, not the round total.
	await celebrateRoundWin(ctx, toAmount(ctx, e.amount));
};

export const setTotalWin: Handler<SetTotalWinEvent> = async (e, ctx) => {
	await rollWin(ctx, toAmount(ctx, e.amount));
};

export const finalWin: Handler<FinalWinEvent> = (e, ctx) => {
	ctx.reels.clearHighlight();
	const amount = toAmount(ctx, e.amount);
	ctx.view.win = amount;
	if (!ctx.instant && amount > 0 && amount <= ctx.bet * ctx.cost) {
		// A title can supply a dedicated neutral result; older titles already have a short UI click.
		ctx.sound.play(ctx.config.sounds.round_result ? 'round_result' : 'button');
	}
};

export const wincap: Handler<WincapEvent> = async (e, ctx) => {
	ctx.view.win = toAmount(ctx, e.amount);
	// Titles with a max-win tier reveal the cap inside the round-end celebration instead of this banner.
	if (ctx.instant || !profit(ctx, ctx.view.win) || ctx.config.tiers.some((t) => t.maxWin)) return;
	await ctx.banner.show(ctx.i18n.t('maxWinReached'), ctx.money(ctx.view.win), ctx.i18n.t('tapToContinue'), 2200);
};

export const freeSpinTrigger: Handler<FreeSpinTriggerEvent> = async (e, ctx) => {
	const retrigger = e.type === 'freeSpinRetrigger';
	const added = retrigger ? e.totalFs - (ctx.view.freeSpins?.total ?? 0) : e.totalFs;
	ctx.view.freeSpins = { current: ctx.view.freeSpins?.current ?? 0, total: e.totalFs };
	if (ctx.instant) {
		ctx.view.scene = 'free';
		await ctx.stage.showScene('free', 0);
		return;
	}
	await ctx.reels.highlight(e.positions);
	await pause(ctx, 700);
	ctx.reels.clearHighlight();
	ctx.sound.play('freespins_intro');
	if (retrigger) {
		await ctx.banner.show(ctx.i18n.t('extraFreeSpins', { count: added }), '', ctx.i18n.t('tapToContinue'), 1600);
		return;
	}
	await ctx.banner.show(ctx.i18n.t('freeSpinsWon'), ctx.i18n.t('freeSpinsCount', { count: e.totalFs }), ctx.i18n.t('tapToContinue'));
	ctx.view.scene = 'free';
	ctx.sound.playMusic('music_free');
	await ctx.stage.showScene('free');
};

export const updateFreeSpin: Handler<UpdateFreeSpinEvent> = (e, ctx) => {
	// The SDK emits this before each free spin with `amount` = spins already played, so the spin about to
	// be shown is amount + 1 ("Free spins 1 / 10" during the first one).
	ctx.view.freeSpins = { current: Math.min(e.amount + 1, e.total), total: e.total };
};

export const freeSpinEnd: Handler<FreeSpinEndEvent> = async (e, ctx) => {
	const amount = toAmount(ctx, e.amount);
	if (!ctx.instant) {
		await ctx.banner.show(ctx.i18n.t('freeSpinsComplete'), ctx.money(amount), ctx.i18n.t('tapToContinue'));
		await celebrateRoundWin(ctx, amount);
	}
	ctx.view.freeSpins = null;
	ctx.view.multiplier = 1;
	ctx.view.scene = 'base';
	ctx.sound.playMusic('music_base');
	await ctx.stage.showScene('base', ctx.instant ? 0 : 700);
};

export const updateGlobalMult: Handler<UpdateGlobalMultEvent> = (e, ctx) => {
	ctx.view.multiplier = e.globalMult;
};

export async function tumbleBoard(e: TumbleBoardEvent, ctx: PresenterContext, onRefill?: () => void, motion?: TumbleMotion) {
	// Preserve the book's board in resume fast-forward; the clock completes these tweens immediately.
	try { await ctx.reels.tumble(e.explodingSymbols, e.newSymbols, undefined, onRefill, motion); }
	finally { ctx.reels.clearHighlight(); }
}

export const tumbleWin: Handler<TumbleWinEvent> = async (e, ctx) => {
	if (e.type === 'updateTumbleWin' && !ctx.view.freeSpins) await rollWin(ctx, toAmount(ctx, e.amount));
};

export const enterBonus: Handler<{ reason: string }> = () => {};

export const STANDARD_HANDLERS: Record<StandardBookEvent['type'], Handler<never>> = {
	reveal,
	winInfo,
	setWin,
	setTotalWin,
	finalWin,
	wincap,
	freeSpinTrigger,
	freeSpinRetrigger: freeSpinTrigger,
	updateFreeSpin,
	freeSpinEnd,
	enterBonus,
	tumbleBoard,
	setTumbleWin: tumbleWin,
	updateTumbleWin: tumbleWin,
	updateGlobalMult,
} as Record<StandardBookEvent['type'], Handler<never>>;
