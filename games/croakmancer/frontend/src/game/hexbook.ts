import { tween, wait } from 'studio-slot-animation';
import type { PresenterContext } from 'studio-slot-game';

export type HexbookVariant = 'natural' | 'strong' | 'bribe' | 'backfire' | 'decree' | 'toadpocalypse';
export type HexbookPhase = 'bind' | 'open' | 'swallow' | 'covered' | 'reveal' | 'intro';
export type HexbookPoint = { x: number; y: number };
export type HexbookView = {
	variant: HexbookVariant;
	phase: HexbookPhase;
	p: number;
	closeFrom?: number;
	reduced: boolean;
	canSkip: boolean;
	sources: HexbookPoint[];
	label: string;
	title: string;
	spins: string;
	rule: string;
	skipLabel: string;
	continueLabel: string;
	exit?: { stats: ReadonlyArray<readonly [label: string, value: string]>; earned: boolean };
};

export const ROYAL_SEAL_ART = 'vfx/royal_seal_gate.webp';

export const HEXBOOK_SCORE = {
	natural: { bind: 370, open: 790, swallow: 290, reveal: 1000, ink: '#c799ff' },
	strong: { bind: 480, open: 980, swallow: 320, reveal: 1050, ink: '#ffd177' },
	bribe: { bind: 170, open: 565, swallow: 255, reveal: 690, ink: '#94efaf' },
	backfire: { bind: 180, open: 600, swallow: 260, reveal: 730, ink: '#ffa354' },
	decree: { bind: 190, open: 630, swallow: 265, reveal: 750, ink: '#c4dcff' },
	toadpocalypse: { bind: 200, open: 670, swallow: 275, reveal: 790, ink: '#ff798b' },
} as const satisfies Record<HexbookVariant, { bind: number; open: number; swallow: number; reveal: number; ink: string }>;
const REDUCED = { swallow: 140, reveal: 230 };
const SKIP_AFTER = 400;
const COVER_HOLD = 80;

const INTRO_HOLD = 5200;
export const clamp = (p: number) => Math.max(0, Math.min(1, p));
export const sealEase = (p: number) => 1 - (1 - clamp(p)) ** 3;
const smooth = (value: number) => { const p = clamp(value); return p * p * (3 - 2 * p); };

/** First crack the latch, then accelerate the heavy leaves clear of the scene. */
export function sealOpening(p: number) {
	return .055 * smooth(p / .24) + .945 * smooth((p - .13) / .87);
}

/** The leaves carry different inertia, then meet on the same contact frame. */
export function sealLeafClosure(p: number, side: number) {
	const close = clamp(p);
	return clamp(close - side * .085 * Math.sin(Math.PI * close));
}

export function sealClosure(phase: HexbookPhase, p: number, closeFrom = 1) {
	if (phase === 'bind') return .06 * sealEase(p);
	if (phase === 'open') return .06 + .94 * p ** 2.3;
	return phase === 'swallow' ? closeFrom + (1 - closeFrom) * sealEase(p) : 1;
}

export function hexbookEntry(modes: PresenterContext['config']['game']['betModes'], cost: number, visibleBooks: number) {
	const bought = (['bribe', 'backfire', 'decree', 'toadpocalypse'] as const)
		.find((mode) => modes[mode]?.isBuyBonus && modes[mode].cost === cost);
	return bought ?? (visibleBooks > 4 ? 'strong' : 'natural');
}

/** Visual phases and audio cues share one clock. Only the cover callback changes the scene. */
export async function playHexbook(
	ctx: PresenterContext,
	entry: Omit<HexbookView, 'phase' | 'p' | 'canSkip'>,
	show: (frame: HexbookView | null, action?: () => void) => void,
	cover: () => Promise<void>,
	arrival: () => void,
) {
	const exiting = Boolean(entry.exit);
	const score = exiting ? { bind: 125, open: 515, swallow: 155, reveal: 560 } : HEXBOOK_SCORE[entry.variant];
	const skip = new AbortController();
	const proceed = new AbortController();
	const cancellation = ctx.presentationSignal;
	const cancel = () => { skip.abort(); proceed.abort(); };
	if (cancellation?.aborted) return;
	cancellation?.addEventListener('abort', cancel, { once: true });
	let realMs = 0;
	let swallowed = 0;
	let closure = 0;
	let closeFrom: number | undefined;
	const stopTiming = ctx.clock.add((dt) => { realMs += dt / ctx.clock.speed; });
	const cue = (name: string, pitch = 1) => {
		const rate = ctx.sound.rate;
		try {
			ctx.sound.rate = rate * pitch;
			return ctx.sound.play(name);
		} finally { ctx.sound.rate = rate; }
	};
	const fade = (ms: number) => ms / ctx.clock.speed;
	function draw(phase: HexbookPhase, p: number, skippable = false) {
		const canSkip = skippable && realMs >= SKIP_AFTER;
		if (phase === 'bind' || phase === 'open') closure = sealClosure(phase, p);
		show({ ...entry, phase, p, canSkip, closeFrom }, phase === 'intro' ? () => proceed.abort() : canSkip ? () => skip.abort() : undefined);
	}
	async function run(phase: HexbookPhase, ms: number, skippable = false, from = 0, at?: (p: number) => void) {
		if (skippable && skip.signal.aborted) return;
		draw(phase, from, skippable);
		at?.(from);
		await tween(ctx.clock, {}, {}, { duration: ms, signal: skippable ? skip.signal : undefined, onUpdate: (progress) => {
			if (skippable && skip.signal.aborted) return;
			const p = from + (1 - from) * progress;
			draw(phase, p, skippable);
			at?.(p);
		} });
	}
	async function showCard() {
		if (cancellation?.aborted) return;
		draw('intro', 1);
		try { await wait(ctx.clock, cancellation ? Infinity : INTRO_HOLD, proceed.signal); }
		finally { proceed.abort(); }
	}
	try {
		if (exiting) {
			await showCard();
			if (cancellation?.aborted) return;
		}
		realMs = 0;
		ctx.sound.duckMusic(0.4, fade(140));
		if (!entry.reduced) {
			const natural = entry.variant === 'natural' || entry.variant === 'strong';
			if (!ctx.turbo && !exiting && natural) ctx.sound.play('hexbook_tease');
			await run('bind', score.bind, true);
			let moving = !skip.signal.aborted && !ctx.turbo ? cue('seal_drive', Math.min(1.28, 640 / score.open)) : null;
			const stopMoving = () => { moving?.stop(); moving = null; };
			skip.signal.addEventListener('abort', stopMoving, { once: true });
			let hitStop = false;
			try {
				await run('open', score.open, true, 0, (p) => {
					if (!hitStop && p >= .89) {
						hitStop = true;
						ctx.sound.duckMusic(.12, fade(40));
					}
				});
			} finally { skip.signal.removeEventListener('abort', stopMoving); stopMoving(); }
		}
		if (cancellation?.aborted) return;
		let contacted = false;
		await run('swallow', entry.reduced ? REDUCED.swallow : score.swallow, !entry.reduced, 0, (p) => {
			swallowed = p;
			// Phase start is the first closed pose. Emit on that update, not on the drive or the scene switch.
			if (!contacted && !entry.reduced) {
				contacted = true;
				cue('seal_contact', exiting ? .88 : 1);
			}
		});
		if (skip.signal.aborted && swallowed < 1) {
			closeFrom = closure;
			await run('swallow', 110, false, swallowed);
		}
		draw('covered', 1);
		ctx.sound.stopMusic(0);
		await cover();
		await wait(ctx.clock, entry.reduced || skip.signal.aborted ? 45 : COVER_HOLD);
		if (cancellation?.aborted) return;
		draw('reveal', 0);
		ctx.sound.unduckMusic(0);
		if (!entry.reduced && !ctx.turbo && !skip.signal.aborted) cue('seal_release', exiting ? .85 : 1);
		arrival();
		const shorten = skip.signal.aborted;
		let revealed = 0;
		await run('reveal', entry.reduced ? REDUCED.reveal : shorten ? 160 : score.reveal,
			!entry.reduced && !shorten, 0, (p) => { revealed = p; });
		if (!shorten && skip.signal.aborted && revealed < 1) await run('reveal', 160, false, revealed);
		if (!exiting) await showCard();
	} finally {
		cancellation?.removeEventListener('abort', cancel);
		stopTiming();
		ctx.sound.unduckMusic(0);
		show(null);
	}
}
