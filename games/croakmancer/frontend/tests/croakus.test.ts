import { describe, expect, it } from 'vitest';
import { performanceOf, type Beat } from '../src/game/croakus-motion';

function frames(beat?: Beat, turbo = false, count = 120) {
	const actor = performanceOf();
	if (beat) actor.cue(beat);
	return Array.from({ length: count }, () => ({ ...actor.advance(1000 / 60, turbo, false) }));
}

describe('Croakus on the throne', () => {
	it('keeps composure in moonlight and braces for the storm only inside Hex Hour', () => {
		function away(stage: number, bonus: boolean) {
			const actor = performanceOf();
			return Array.from({ length: 35 }, () => actor.advance(16, false, bonus, stage)).at(-1)!;
		}
		expect(away(1, true).grip).toBeLessThan(away(2, true).grip);
		expect(away(3, true).grip).toBeGreaterThan(away(2, true).grip);
		expect(away(3, true).jaw).toBeGreaterThan(.08);
		expect(away(3, false)).toEqual(away(0, false));
	});

	it('follows a longer chain with a firmer grip, without cheering or changing the target', () => {
		function peak(depth: number) {
			const actor = performanceOf();
			actor.cue('match', .6, depth);
			const poses = Array.from({ length: 24 }, () => actor.advance(16, false, false));
			expect(poses.every(p => !p.magic)).toBe(true);
			expect(poses.some(p => p.lookY > .3)).toBe(true);
			return Math.max(...poses.map(p => p.grip));
		}
		expect(peak(4)).toBeGreaterThan(peak(1) + .16);
		expect(peak(100)).toBeCloseTo(peak(4));
	});

	it('checks the scepter then looks straight at the player before a dud ends', () => {
		const p = frames('dud');
		expect(p.slice(12, 26).some(f => f.lookY > .65 && Math.abs(f.lookX) < .35)).toBe(true);
		expect(p.slice(30, 43).some(f => Math.abs(f.lookX) < .12 && Math.abs(f.lookY) < .12 && f.jaw < .1)).toBe(true);
	});
	it('breathes without a round and closes both lids on slightly different beats', () => {
		const idle = frames(undefined, false, 900);
		expect(Math.max(...idle.map(p => p.breath)) - Math.min(...idle.map(p => p.breath))).toBeGreaterThan(.8);
		expect(idle.some(p => p.left > .94 && p.right > .94)).toBe(true);
		expect(idle.some(p => Math.abs(p.left - p.right) > .1)).toBe(true);
		expect(idle.filter(p => p.left > .5).length).toBeLessThan(80);
		expect(idle.every(p => p.magic === 0)).toBe(true);
		expect(Math.max(...idle.map(p => p.lookX)) - Math.min(...idle.map(p => p.lookX))).toBeGreaterThan(.4);
	});

	it('respects output bounds and keeps magic off on cast and match', () => {
		const beats: Beat[] = ['cast', 'match', 'sneeze', 'point', 'cheer', 'hex', 'stage', 'candle', 'hoard', 'rest'];
		for (const beat of beats) {
			const poses = frames(beat);
			expect(poses.every(p => [p.left, p.right, p.jaw, p.grip, p.magic].every(v => v >= 0 && v <= 1))).toBe(true);
			expect(poses.every(p => Math.abs(p.x) <= 9 && p.y >= -12 && p.y <= 9)).toBe(true);
			expect(poses.every(p => Math.abs(p.tilt) <= 6 && Math.abs(p.crown) <= 5)).toBe(true);
		}
		const cast = frames('cast');
		expect(Math.max(...cast.map(p => p.x))).toBeGreaterThan(5);
		expect(Math.max(...cast.map(p => p.lookX))).toBeGreaterThan(.7);
		expect(cast.every(p => p.magic === 0)).toBe(true);
		const casting = frames('point').filter(p => p.magic > .8);
		expect(casting.length).toBeGreaterThan(0);
		expect(casting.every(p => p.lookX > .5 && p.x > 0)).toBe(true);
		expect(Math.max(...frames('hex').map(p => p.magic))).toBeGreaterThan(.8);
	});

	it.each([false, true])('leads the turn with the eyes on a confirmed match (turbo: %s)', turbo => {
		const actor = performanceOf();
		actor.cue('match', -.8, 4);
		const early = actor.advance(turbo ? 49 : 90, turbo, false);
		expect(early.lookX).toBeGreaterThan(.65);
		expect(early.lookY).toBeLessThan(-.5);
		expect(early.x).toBeLessThan(2);
		const hold = actor.advance(turbo ? 130 : 240, turbo, false);
		expect(hold.x).toBeGreaterThan(5);
		expect(hold.right - hold.left).toBeGreaterThan(.12);
		expect(hold.magic).toBe(0);
	});

	it('holds a skeptical tilt late in a chain without turning the gesture into a cheer', () => {
		const attention = (depth: number) => {
			const actor = performanceOf();
			actor.cue('match', 0, depth);
			return actor.advance(370, false, false);
		};
		const last = attention(4);
		expect(last.tilt).toBeLessThan(attention(1).tilt - 3);
		expect(last.y).toBeLessThan(attention(1).y - 3);
		expect(last.right - last.left).toBeGreaterThan(.25);
		expect(last.lookX).toBeGreaterThan(.7);
		expect(last.jaw).toBeLessThan(.2);
		expect(last.magic).toBe(0);
	});

	it('tracks match target neutrally and acts out distinct beats', () => {
		const upActor = performanceOf();
		upActor.cue('match', -1);
		const up = Array.from({ length: 60 }, () => upActor.advance(1000 / 60, false, false));
		const downActor = performanceOf();
		downActor.cue('match', 1);
		const down = Array.from({ length: 60 }, () => downActor.advance(1000 / 60, false, false));
		expect(Math.min(...up.map(p => p.lookY))).toBeLessThan(-.6);
		expect(Math.max(...down.map(p => p.lookY))).toBeGreaterThan(.6);
		expect(Math.min(...up.map(p => p.y))).toBeLessThan(-3);
		expect(Math.max(...down.map(p => p.y))).toBeGreaterThan(3);
		expect(up.every(p => p.jaw < .2 && p.grip < .35 && p.magic === 0)).toBe(true);

		const sneeze = frames('sneeze');
		const inhaleAt = sneeze.findIndex(p => p.breath > .5 && p.y < -5);
		const scrunchAt = sneeze.findIndex((p, i) => i > inhaleAt && p.left > .8 && p.right > .8);
		const snapAt = sneeze.findIndex((p, i) => i > scrunchAt && p.breath < -.5 && p.y > 5 && p.jaw > .7);
		expect(inhaleAt).toBeGreaterThan(-1);
		expect(scrunchAt).toBeGreaterThan(inhaleAt);
		expect(snapAt).toBeGreaterThan(scrunchAt);
		expect(Math.max(...sneeze.map(p => p.crown))).toBeGreaterThan(1.5);
		expect(Math.min(...sneeze.map(p => p.crown))).toBeLessThan(-1.5);

		expect(Math.min(...frames('stage').map(p => p.y))).toBeLessThan(-9);
		expect(Math.max(...frames('cheer').map(p => p.jaw))).toBeGreaterThan(.85);
		expect(Math.max(...frames('hoard').map(p => p.y))).toBeGreaterThan(6);
		expect(frames('candle').some(p => Math.abs(p.left - p.right) > .15)).toBe(true);
	});

	it('compresses only beats in turbo, steadies focus in hex, and recovers smoothly', () => {
		const idleNorm = frames(undefined, false, 180);
		const idleTurbo = frames(undefined, true, 180);
		expect(idleTurbo.every((p, i) => Math.abs(p.breath - idleNorm[i].breath) < 1e-6)).toBe(true);

		const normPoint = frames('point', false, 60);
		const turboPoint = frames('point', true, 60);
		const normPeak = normPoint.findIndex(p => p.magic > .85);
		const turboPeak = turboPoint.findIndex(p => p.magic > .85);
		expect(turboPeak).toBeGreaterThan(0);
		expect(turboPeak).toBeLessThan(normPeak);

		const hexActor = performanceOf();
		const hexIdle = Array.from({ length: 180 }, () => hexActor.advance(1000 / 60, false, true));
		expect(hexIdle.slice(30).every(p => p.magic > .4 && Math.abs(p.lookX) < .05)).toBe(true);

		const actor = performanceOf();
		actor.cue('cheer');
		for (let i = 0; i < 16; i++) actor.advance(1000 / 60, false, false);
		const beforeRest = actor.advance(1000 / 60, false, false);
		actor.cue('rest');
		const firstRest = actor.advance(1000 / 60, false, false);
		expect(Math.abs(firstRest.y - beforeRest.y)).toBeLessThan(3);
		for (let i = 0; i < 45; i++) actor.advance(1000 / 60, false, false);
		const settled = actor.advance(1000 / 60, false, false);
		expect(Math.abs(settled.y)).toBeLessThan(2);
		expect(settled.jaw).toBeLessThan(.05);
	});
});
