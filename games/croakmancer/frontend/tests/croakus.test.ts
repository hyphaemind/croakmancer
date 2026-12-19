import { describe, expect, it } from 'vitest';
import { performanceOf, still, type Beat } from '../src/game/croakus-motion';

function frames(beat?: Beat, turbo = false, count = 120) {
	const actor = performanceOf();
	if (beat) actor.cue(beat);
	return Array.from({ length: count }, () => ({ ...actor.advance(1000 / 60, turbo, false) }));
}

describe('Croakus on the throne', () => {
	it('breaks eye contact with the fourth match to check who saw it', () => {
		for (const turbo of [false, true]) {
			const glance = (depth: number) => {
				const actor = performanceOf();
				actor.cue('match', .6, depth);
				return actor.advance(turbo ? 276 : 510, turbo, false);
			};
			expect(glance(3).lookX).toBeGreaterThan(.55);
			const last = glance(4);
			expect(Math.abs(last.lookX)).toBeLessThan(.12);
			expect(Math.abs(last.lookY)).toBeLessThan(.12);
			expect(last.tilt).toBeLessThan(-2);
			expect(last.grip).toBeGreaterThan(.4);
			expect(last.magic).toBe(0);
		}
	});

	it('looks down and across at confirmed matches when seated above the board', () => {
		for (const turbo of [false, true]) {
			const pose = (column: number) => {
				const actor = performanceOf();
				actor.cue('match', -.8, 2, column);
				return actor.advance(turbo ? 145 : 275, turbo, false);
			};
			const left = pose(-.85), right = pose(.85);
			expect(left.lookX).toBeLessThan(-.45);
			expect(right.lookX).toBeGreaterThan(.45);
			expect(left.x).toBeLessThan(-2);
			expect(right.x).toBeGreaterThan(2);
			expect(Math.min(left.lookY, right.lookY, pose(0).lookY)).toBeGreaterThan(.4);
			expect(Math.abs(pose(0).lookX)).toBeLessThan(.1);
		}
	});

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
		const beats: Beat[] = ['cast', 'match', 'sneeze', 'fireball', 'transmute', 'toadStorm', 'dud', 'point', 'cheer', 'hex', 'stage', 'candle', 'hoard', 'rest'];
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

	it('steps through four distinct attitudes as confirmed match depth climbs', () => {
		const run = (depth: number) => {
			const actor = performanceOf();
			actor.cue('match', 0, depth);
			return Array.from({ length: 45 }, () => actor.advance(1000 / 60, false, false));
		};
		const d1 = run(1), d2 = run(2), d3 = run(3), d4 = run(4);
		expect(d1.every(p => Math.abs(p.left - p.right) < .05)).toBe(true);
		expect(Math.max(...d1.map(p => p.grip))).toBeLessThan(.22);
		expect(Math.max(...d1.map(p => p.x))).toBeLessThan(5.5);

		expect(Math.max(...d2.map(p => p.right - p.left))).toBeGreaterThan(.22);
		expect(Math.max(...d2.map(p => p.grip))).toBeGreaterThan(.36);
		expect(Math.max(...d2.map(p => p.x))).toBeLessThan(6.4);

		expect(Math.max(...d3.map(p => p.x))).toBeGreaterThan(7.2);
		expect(Math.max(...d3.map(p => p.tilt))).toBeGreaterThan(1.5);
		expect(Math.max(...d3.map(p => p.y))).toBeGreaterThan(1.2);
		expect(Math.max(...d3.map(p => p.grip))).toBeGreaterThan(.5);

		expect(Math.min(...d4.map(p => p.tilt))).toBeLessThan(-3);
		expect(Math.min(...d4.map(p => p.y))).toBeLessThan(-3.5);
		expect(Math.max(...d4.map(p => p.right - p.left))).toBeGreaterThan(.25);
		expect(Math.max(...d4.map(p => p.grip))).toBeGreaterThan(.6);
		expect([d1, d2, d3, d4].every(seq => seq.every(p => p.magic === 0))).toBe(true);
	});

	it('performs a deadpan double-take toward the staff on a dud', () => {
		const p = frames('dud', false, 95);
		const firstLook = p.slice(12, 26);
		const deadpan = p.slice(30, 42);
		const secondTake = p.slice(43, 56);
		const blink = p.slice(58, 72);
		expect(firstLook.some(f => f.lookY > .65 && Math.abs(f.lookX) < .35)).toBe(true);
		expect(deadpan.some(f => Math.abs(f.lookX) < .12 && Math.abs(f.lookY) < .12 && f.left > .25 && f.jaw < .1)).toBe(true);
		expect(secondTake.some(f => f.lookY > .65 && Math.abs(f.lookX) < .35)).toBe(true);
		expect(Math.max(...secondTake.map(f => f.grip))).toBeGreaterThan(Math.min(...deadpan.map(f => f.grip)) + .08);
		expect(blink.some(f => f.left > .9 && f.right > .9)).toBe(true);
	});

	it('recoils sharply on fireball with crown follow-through before watching impacts', () => {
		const p = frames('fireball', false, 80);
		const thrustAt = p.findIndex(f => f.x > 5 && f.magic > .75);
		const recoilAt = p.findIndex((f, i) => i > thrustAt && f.x < -6 && f.y < -6 && f.tilt < -4 && f.jaw > .75 && f.breath < -.5 && f.left > .5 && f.right > .5);
		const watchAt = p.findIndex((f, i) => i > recoilAt && f.lookY > .35);
		expect(thrustAt).toBeGreaterThan(-1);
		expect(recoilAt).toBeGreaterThan(thrustAt);
		expect(watchAt).toBeGreaterThan(recoilAt);
		expect(Math.max(...p.map(f => f.crown)) - Math.min(...p.map(f => f.crown))).toBeGreaterThan(2);
	});

	it('ends transmute and toadStorm with distinct satisfied expressions', () => {
		const transmute = frames('transmute', false, 85);
		const castAt = transmute.findIndex(f => f.lookX > .75 && f.magic > .8);
		const smug = transmute.slice(46, 65);
		expect(castAt).toBeGreaterThan(-1);
		expect(smug.some(f => f.tilt < -1.8 && f.y < -5 && f.left > .36 && f.right > .36 && f.breath > .4 && f.jaw < .05)).toBe(true);

		const storm = frames('toadStorm', false, 85);
		const upAt = storm.findIndex(f => f.lookY < -.5 && f.y < -5);
		const slamAt = storm.findIndex((f, i) => i > upAt && f.lookY > .5 && f.y > 4);
		const beamed = storm.slice(41, 58);
		expect(upAt).toBeGreaterThan(-1);
		expect(slamAt).toBeGreaterThan(upAt);
		expect(beamed.some(f => f.y < -3 && f.tilt < -1.2 && f.left > .36 && f.right > .36 && f.breath > .38 && f.jaw > .05 && f.jaw < .22)).toBe(true);
	});

	it('tracks localized spell light per action, decays cleanly to neutral rest, and prevents leaks on interruption', () => {
		const restActor = performanceOf();
		expect(restActor.advance(0, false, false)).toEqual(still);
		expect(restActor.light).toEqual({ warm: 0, violet: 0, jade: 0 });

		function peakLight(beat: Beat) {
			const actor = performanceOf();
			actor.cue(beat);
			const peak = { warm: 0, violet: 0, jade: 0 };
			for (let i = 0; i < 60; i++) {
				actor.advance(1000 / 60, false, false);
				peak.warm = Math.max(peak.warm, actor.light.warm);
				peak.violet = Math.max(peak.violet, actor.light.violet);
				peak.jade = Math.max(peak.jade, actor.light.jade);
			}
			for (let i = 0; i < 90; i++) actor.advance(1000 / 60, false, false);
			return { peak, settled: { ...actor.light } };
		}

		const fire = peakLight('fireball');
		expect(fire.peak.warm).toBeGreaterThan(.6);
		expect(fire.peak.violet).toBe(0);
		expect(fire.peak.jade).toBe(0);
		expect(fire.settled).toEqual({ warm: 0, violet: 0, jade: 0 });

		const storm = peakLight('toadStorm');
		expect(storm.peak.jade).toBeGreaterThan(.6);
		expect(storm.peak.warm).toBe(0);
		expect(storm.peak.violet).toBe(0);
		expect(storm.settled).toEqual({ warm: 0, violet: 0, jade: 0 });

		const wave = peakLight('transmute');
		expect(wave.peak.violet).toBeGreaterThan(.6);
		expect(wave.peak.warm).toBe(0);
		expect(wave.peak.jade).toBe(0);
		expect(wave.settled).toEqual({ warm: 0, violet: 0, jade: 0 });

		expect(peakLight('match').peak).toEqual({ warm: 0, violet: 0, jade: 0 });

		const interrupted = performanceOf();
		interrupted.cue('fireball');
		for (let i = 0; i < 10; i++) interrupted.advance(1000 / 60, false, false);
		expect(interrupted.light.warm).toBeGreaterThan(.5);
		interrupted.cue('match', 0, 1);
		const after = Array.from({ length: 45 }, () => {
			const pose = interrupted.advance(1000 / 60, false, false);
			return { pose, warm: interrupted.light.warm };
		});
		expect(after.every(f => f.pose.x > -2 && f.pose.jaw < .35)).toBe(true);
		expect(after.at(-1)!.warm).toBe(0);
	});
});
