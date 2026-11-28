/**
 * A clock drives every tween. Production uses requestAnimationFrame (or the Pixi ticker); tests and
 * instant mode use a manual clock. `speed` implements turbo; `instant` completes animations immediately
 * (resume fast-forward, slam-stop) while keeping the final state identical.
 */
export type FrameCallback = (deltaMs: number) => void;

export interface Clock {
	add(cb: FrameCallback): () => void;
	speed: number;
	instant: boolean;
}

export function createRafClock(): Clock {
	const callbacks = new Set<FrameCallback>();
	let last = 0;
	let running = false;
	const clock: Clock = {
		speed: 1,
		instant: false,
		add(cb) {
			callbacks.add(cb);
			if (!running) {
				running = true;
				last = performance.now();
				requestAnimationFrame(loop);
			}
			return () => callbacks.delete(cb);
		},
	};
	function loop(now: number) {
		const dt = Math.min(100, now - last) * clock.speed;
		last = now;
		// A throwing callback is removed and reported; it must never stop the clock for every other tween.
		for (const cb of [...callbacks]) {
			try {
				cb(dt);
			} catch (err) {
				callbacks.delete(cb);
				console.error('[clock] frame callback failed and was removed', err);
			}
		}
		if (callbacks.size) requestAnimationFrame(loop);
		else running = false;
	}
	return clock;
}

/** Deterministic clock for tests and Storybook interaction tests: advance time manually. */
export function createManualClock() {
	const callbacks = new Set<FrameCallback>();
	const clock = {
		speed: 1,
		instant: false,
		add(cb: FrameCallback) {
			callbacks.add(cb);
			return () => callbacks.delete(cb);
		},
		advance(ms: number, step = 16) {
			for (let t = 0; t < ms; t += step) for (const cb of [...callbacks]) cb(Math.min(step, ms - t) * clock.speed);
		},
		get pending() {
			return callbacks.size;
		},
	};
	return clock;
}
