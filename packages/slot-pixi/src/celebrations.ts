/**
 * Full-screen presentations: win tier celebrations with counter roll-up and banners (feature intro/outro).
 * Text comes from the game's i18n layer, so social-mode wording is handled by the caller.
 */
import { Container, Graphics, Text, type TextStyleOptions } from 'pixi.js';
import { backOut, cubicOut, tween, wait, type Clock } from 'studio-slot-animation';
import type { ParticleLayer } from './effects';

export interface WinTier {
	id: string; // e.g. 'big' | 'mega' | 'epic'
	minMultiplier: number; // payout / total bet
	label: string; // already translated
	/** Length of this tier's slice of the roll-up (the counter climbs from this tier's threshold to the next). */
	durationMs: number;
	color: number;
	/** Show the exact result without a moving counter, zoom or particles. */
	reducedMotion?: boolean;
	/** Deliberate silence before this tier lands (max win): the counter holds, then the tier slams in. */
	silenceMs?: number;
	/** Tint of the light rays while this tier is shown (defaults to a warm white). */
	raysTint?: number;
}

export function pickTier(tiers: WinTier[], multiplier: number): WinTier | null {
	return [...tiers].sort((a, b) => b.minMultiplier - a.minMultiplier).find((t) => multiplier >= t.minMultiplier) ?? null;
}

/** Every tier the win qualifies for, ascending (lowest first, final/highest tier last). */
export function tierLadder(tiers: WinTier[], multiplier: number): WinTier[] {
	return tiers.filter((t) => multiplier >= t.minMultiplier).sort((a, b) => a.minMultiplier - b.minMultiplier);
}

/** One beat of the escalating roll-up: the counter moves from `from` to `to` while this tier is shown. */
export interface TierSegment {
	tier: WinTier;
	from: number;
	to: number;
}

export interface TierHooks {
	/** The roll-up just crossed into this tier (or, for reduced motion, the final tier is shown once). */
	onTierEnter?: (tier: WinTier, index: number, total: number) => void;
	/** Counter value changed (throttled to a bounded number of calls per segment): sync a tick sound here. */
	onTick?: (value: number) => void;
	/** A tier with `silenceMs` is about to land: cut the music and hold for the silence beat. */
	onSilence?: (tier: WinTier) => void;
	/** Tap-to-skip jumped straight to the final amount; `onTierEnter` was not (fully) played for the final tier. */
	onSkip?: (tier: WinTier) => void;
	/** The final amount is on screen (natural end or skip), before the hold and fade-out. */
	onLand?: (tier: WinTier) => void;
}

/** Exponential ease-out that ends exactly on 1: the counter races, then slows into each tier threshold. */
export const rollEase = (t: number) => (t >= 1 ? 1 : (1 - 2 ** (-6 * t)) / (1 - 2 ** -6));

export class Overlay extends Container {
	protected readonly shade = new Graphics();
	protected size = { width: 1920, height: 1080 };

	constructor() {
		super();
		this.visible = false;
		// The shade is drawn opaque and dimmed through its alpha, so a flash can deepen it (0.62 -> 0.84).
		this.shade.alpha = 0.62;
		this.addChild(this.shade);
		this.eventMode = 'static';
	}

	resize(width: number, height: number) {
		this.size = { width, height };
		this.shade.clear().rect(0, 0, width, height).fill({ color: 0x000000, alpha: 1 });
		this.layoutContent();
	}

	protected layoutContent() {}
}

export class WinCelebration extends Overlay {
	private readonly rays = new Graphics();
	private readonly flash = new Graphics();
	readonly title: Text;
	readonly amount: Text;
	private skip: AbortController | null = null;

	constructor(
		private readonly clock: Clock,
		private readonly particles: ParticleLayer | null,
		titleStyle: TextStyleOptions,
		amountStyle: TextStyleOptions,
	) {
		super();
		this.rays.blendMode = 'add';
		this.title = new Text({ text: '', style: titleStyle });
		this.amount = new Text({ text: '', style: amountStyle });
		this.title.anchor.set(0.5);
		this.amount.anchor.set(0.5);
		this.addChild(this.rays, this.flash, this.title, this.amount);
		this.on('pointertap', () => this.skip?.abort());
	}

	protected layoutContent() {
		const { width, height } = this.size;
		const s = Math.min(width / 1920, height / 1080) * (height > width ? 1.6 : 1);
		this.title.position.set(width / 2, height * 0.4);
		this.amount.position.set(width / 2, height * 0.56);
		this.title.scale.set(s);
		this.amount.scale.set(s);
		this.drawRays();
	}

	private drawRays() {
		const { width, height } = this.size;
		const n = 18, radius = Math.max(width, height) * 1.1;
		this.rays.clear();
		// Rays are drawn around (0, 0) and positioned at the banner centre so they can rotate in place.
		for (let i = 0; i < n; i++) {
			const a0 = (i / n) * Math.PI * 2, a1 = a0 + (Math.PI / n) * (i % 2 ? 0.28 : 0.5);
			this.rays.moveTo(0, 0).lineTo(Math.cos(a0) * radius, Math.sin(a0) * radius)
				.lineTo(Math.cos(a1) * radius, Math.sin(a1) * radius).closePath();
		}
		this.rays.fill({ color: 0xffffff, alpha: 1 });
		this.rays.position.set(width / 2, height * 0.46);
		this.rays.alpha = 0;
	}

	/** A single bounded flash (<=1 per tier beat, spaced seconds apart: well under the 3/s flash limit). */
	private flashOnce(strength = 0.32) {
		this.flash.clear().rect(0, 0, this.size.width, this.size.height).fill({ color: 0xffffff, alpha: 1 });
		this.flash.alpha = 0;
		void tween(this.clock, this.flash, { alpha: strength }, { duration: 55 }).then(() =>
			tween(this.clock, this.flash, { alpha: 0 }, { duration: 170 }));
		// A brief extra board dim on top of the overlay's resting shade.
		void tween(this.clock, this.shade, { alpha: 0.84 }, { duration: 70 }).then(() =>
			tween(this.clock, this.shade, { alpha: 0.62 }, { duration: 240 }));
	}

	private showTier(tier: WinTier, index: number) {
		this.title.text = tier.label;
		this.title.style.fill = tier.color;
		this.rays.tint = tier.raysTint ?? 0xfff6d6;
		this.rays.alpha = Math.min(0.26, 0.08 + index * 0.035);
	}

	/**
	 * Roll the counter up through every tier the win reached, in one continuous sequence. `segments` is
	 * the ascending ladder (lowest tier first, final/highest tier last); each segment's own `tier.durationMs`
	 * is how long its slice of the roll-up takes (callers pre-scale this for turbo). Each slice uses an
	 * exponential ease-out, so the counter slows into every tier threshold before the next tier slams in.
	 * A tier with `silenceMs` holds the counter in silence first. On skip (tap) the remaining segments
	 * resolve instantly and the sequence jumps to `target` with a short landing beat.
	 */
	async play(segments: TierSegment[], target: number, format: (v: number) => string, hooks?: TierHooks) {
		if (!segments.length) return;
		this.skip = new AbortController();
		const signal = this.skip.signal;
		const finalTier = segments[segments.length - 1].tier;
		this.visible = true;
		this.alpha = 0;
		const base = this.title.scale.x;
		try {
			if (finalTier.reducedMotion) {
				this.showTier(finalTier, 0);
				this.rays.alpha = 0;
				this.amount.text = format(target);
				this.alpha = 1;
				if (finalTier.silenceMs) {
					hooks?.onSilence?.(finalTier);
					await wait(this.clock, finalTier.silenceMs, signal);
				}
				hooks?.onTierEnter?.(finalTier, segments.length - 1, segments.length);
				hooks?.onLand?.(finalTier);
				await wait(this.clock, Math.min(finalTier.durationMs, 1100), signal);
				return;
			}
			this.showTier(segments[0].tier, 0);
			this.rays.alpha = 0;
			this.amount.text = format(segments[0].from);
			this.title.scale.set(base * 0.4);
			await tween(this.clock, this, { alpha: 1 }, { duration: 220, signal });
			let level = 0;
			const fountain = setInterval(() => {
				if (!signal.aborted) this.particles?.fountain(this.size.width / 2, this.size.height * 0.62, 5 + level * 2);
			}, 180);
			try {
				for (let i = 0; i < segments.length; i++) {
					if (signal.aborted) break;
					const seg = segments[i];
					if (seg.tier.silenceMs) {
						// One deliberate beat of silence: everything holds, then the tier lands.
						hooks?.onSilence?.(seg.tier);
						level = -2;
						// The room holds its breath: rays out, the shade deepens; the tier flash lifts it again.
						void tween(this.clock, this.rays, { alpha: 0 }, { duration: 220, signal });
						void tween(this.clock, this.shade, { alpha: 0.86 }, { duration: 260, signal });
						await wait(this.clock, seg.tier.silenceMs, signal);
						if (signal.aborted) break;
					}
					level = i;
					this.showTier(seg.tier, i);
					this.flashOnce(seg.tier.silenceMs ? 0.42 : 0.32);
					void tween(this.clock, this.rays, { rotation: this.rays.rotation + 0.35 + i * 0.1 }, { duration: seg.tier.durationMs, ease: cubicOut });
					this.particles?.burst(this.size.width / 2, this.size.height * 0.55, 18 + i * 10, 0.65 + i * 0.15);
					hooks?.onTierEnter?.(seg.tier, i, segments.length);
					this.title.scale.set(base * (1.16 + Math.min(i, 4) * 0.03));
					void tween(this.clock, this.title.scale, { x: base, y: base }, { duration: 480, ease: backOut(2.2), signal });
					if (seg.to <= seg.from) {
						this.amount.text = format(seg.to);
						await wait(this.clock, seg.tier.durationMs, signal);
						continue;
					}
					let lastTick = seg.from;
					const step = Math.max(1, (seg.to - seg.from) / 14);
					const box = { v: seg.from };
					await tween(this.clock, box, { v: seg.to }, { duration: seg.tier.durationMs, ease: rollEase, signal, onUpdate: () => {
						this.amount.text = format(box.v);
						if (box.v - lastTick >= step || box.v >= seg.to) {
							lastTick = box.v;
							hooks?.onTick?.(box.v);
						}
					} });
					// Hold on the threshold for a beat before the next tier slams in.
					if (i < segments.length - 1) await wait(this.clock, 140, signal);
				}
			} finally {
				clearInterval(fountain);
			}
			this.showTier(finalTier, segments.length - 1);
			this.amount.text = format(target);
			if (signal.aborted) {
				hooks?.onSkip?.(finalTier);
				await wait(this.clock, 220);
			} else {
				this.particles?.burst(this.size.width / 2, this.size.height * 0.5, 70, 1.1);
			}
			hooks?.onLand?.(finalTier);
			await wait(this.clock, signal.aborted ? 500 : 1100);
			await tween(this.clock, this, { alpha: 0 }, { duration: 260, ease: cubicOut });
		} finally {
			this.title.scale.set(base);
			this.rays.alpha = 0;
			this.visible = false;
			this.skip = null;
		}
	}
}

export class Banner extends Overlay {
	private readonly heading: Text;
	private readonly detail: Text;
	private readonly hint: Text;
	private continue: (() => void) | null = null;

	constructor(
		private readonly clock: Clock,
		headingStyle: TextStyleOptions,
		detailStyle: TextStyleOptions,
		hintStyle: TextStyleOptions,
	) {
		super();
		this.heading = new Text({ text: '', style: headingStyle });
		this.detail = new Text({ text: '', style: detailStyle });
		this.hint = new Text({ text: '', style: hintStyle });
		for (const t of [this.heading, this.detail, this.hint]) {
			t.anchor.set(0.5);
			this.addChild(t);
		}
		this.on('pointertap', () => this.continue?.());
	}

	protected layoutContent() {
		const { width, height } = this.size;
		const s = Math.min(width / 1920, height / 1080) * (height > width ? 1.6 : 1);
		this.heading.position.set(width / 2, height * 0.38);
		this.detail.position.set(width / 2, height * 0.52);
		this.hint.position.set(width / 2, height * 0.66);
		for (const t of [this.heading, this.detail, this.hint]) t.scale.set(s);
	}

	/** Show a banner; resolves after `autoMs` or a tap (whichever first). */
	async show(heading: string, detail: string, hint: string, autoMs = 2600) {
		this.heading.text = heading;
		this.detail.text = detail;
		this.hint.text = hint;
		this.visible = true;
		this.alpha = 0;
		await tween(this.clock, this, { alpha: 1 }, { duration: 260 });
		const ctrl = new AbortController();
		this.continue = () => ctrl.abort();
		await wait(this.clock, autoMs, ctrl.signal);
		this.continue = null;
		await tween(this.clock, this, { alpha: 0 }, { duration: 240 });
		this.visible = false;
	}
}
