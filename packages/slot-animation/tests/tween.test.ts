import { describe, expect, it } from 'vitest';
import { createManualClock, countUp, linear, sequence, tween, wait } from '../src';

describe('tween', () => {
	it('interpolates and resolves at the end value', async () => {
		const clock = createManualClock();
		const obj = { x: 0, y: 10 };
		let done = false;
		const p = tween(clock, obj, { x: 100 }, { duration: 100, ease: linear }).then(() => (done = true));
		clock.advance(48);
		expect(obj.x).toBeGreaterThan(40);
		expect(obj.x).toBeLessThan(60);
		clock.advance(60);
		await p;
		expect(done).toBe(true);
		expect(obj.x).toBe(100);
		expect(obj.y).toBe(10);
	});
	it('honours speed (turbo)', async () => {
		const clock = createManualClock();
		clock.speed = 4;
		const obj = { x: 0 };
		const p = tween(clock, obj, { x: 1 }, { duration: 400 });
		clock.advance(104);
		await p;
		expect(obj.x).toBe(1);
	});
	it('instant clocks and aborts jump to the final state', async () => {
		const clock = createManualClock();
		clock.instant = true;
		const a = { x: 0 };
		await tween(clock, a, { x: 5 }, { duration: 1000 });
		expect(a.x).toBe(5);
		clock.instant = false;
		const ctrl = new AbortController();
		const b = { x: 0 };
		const p = tween(clock, b, { x: 7 }, { duration: 1000, signal: ctrl.signal });
		ctrl.abort();
		await p;
		expect(b.x).toBe(7);
		expect(clock.pending).toBe(0);
	});
	it('runs sequences in order and counts up', async () => {
		const clock = createManualClock();
		const log: string[] = [];
		const values: number[] = [];
		const p = sequence([
			() => wait(clock, 50).then(() => log.push('a')),
			() => countUp(clock, 0, 10, 50, (v) => values.push(v)).then(() => log.push('b')),
		]);
		for (let i = 0; i < 10; i++) {
			clock.advance(20);
			await Promise.resolve();
			await Promise.resolve();
		}
		await p;
		expect(log).toEqual(['a', 'b']);
		expect(values.at(-1)).toBe(10);
	});
});
