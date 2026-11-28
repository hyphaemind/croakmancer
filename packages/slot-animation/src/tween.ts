import type { Clock } from './clock';
import { cubicOut, type Easing } from './easing';

export interface TweenOptions {
	duration: number; // ms at speed 1
	delay?: number;
	ease?: Easing;
	onUpdate?: (progress: number) => void;
	signal?: AbortSignal; // abort = jump to the end state
}

/**
 * Tween numeric properties of `target` to `to`. Resolves when finished. Aborting (signal) or instant
 * clocks jump straight to the final values, so game state never depends on whether an animation ran.
 */
export function tween(
	clock: Clock,
	target: object,
	to: Record<string, number>,
	options: TweenOptions,
): Promise<void> {
	const t = target as Record<string, number>;
	const keys = Object.keys(to);
	const from = keys.map((k) => t[k]);
	const dest = keys.map((k) => to[k]);
	const ease = options.ease ?? cubicOut;
	const apply = (p: number) => {
		const e = ease(p);
		keys.forEach((k, i) => {
			t[k] = from[i] + (dest[i] - from[i]) * (p >= 1 ? 1 : e);
		});
		options.onUpdate?.(p);
	};
	if (clock.instant || options.duration <= 0 || options.signal?.aborted) {
		apply(1);
		return Promise.resolve();
	}
	return new Promise((resolve) => {
		let elapsed = -(options.delay ?? 0);
		const finish = () => {
			remove();
			apply(1);
			resolve();
		};
		options.signal?.addEventListener('abort', finish, { once: true });
		const remove = clock.add((dt) => {
			if (clock.instant) return finish();
			elapsed += dt;
			if (elapsed < 0) return;
			const p = Math.min(1, elapsed / options.duration);
			apply(p);
			if (p >= 1) {
				remove();
				options.signal?.removeEventListener('abort', finish);
				resolve();
			}
		});
	});
}

/** Wait `ms` (scaled by clock speed). Instant clocks and aborted signals resolve immediately. */
export function wait(clock: Clock, ms: number, signal?: AbortSignal): Promise<void> {
	if (clock.instant || ms <= 0 || signal?.aborted) return Promise.resolve();
	return new Promise((resolve) => {
		let elapsed = 0;
		const done = () => {
			remove();
			resolve();
		};
		signal?.addEventListener('abort', done, { once: true });
		const remove = clock.add((dt) => {
			elapsed += dt;
			if (elapsed >= ms || clock.instant) done();
		});
	});
}

/** Count a number from `from` to `to`, calling `onValue` every frame (win counters). */
export function countUp(clock: Clock, from: number, to: number, duration: number, onValue: (v: number) => void, signal?: AbortSignal) {
	const box = { v: from };
	return tween(clock, box, { v: to }, { duration, ease: (t) => 1 - (1 - t) ** 2, onUpdate: () => onValue(box.v), signal });
}

export const sequence = async (steps: (() => Promise<unknown>)[]) => {
	for (const step of steps) await step();
};
export const parallel = (steps: (() => Promise<unknown>)[]) => Promise.all(steps.map((s) => s()));
export const stagger = (count: number, gap: number, clock: Clock, fn: (i: number) => Promise<unknown>) =>
	Promise.all(Array.from({ length: count }, (_, i) => wait(clock, i * gap).then(() => fn(i))));
