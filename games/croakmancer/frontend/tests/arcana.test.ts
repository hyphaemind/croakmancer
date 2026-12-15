import { performanceOf } from '../src/game/croakus-motion';
import { arcFlight, cinderImpact, ignition, sneezeTrail, transmuteContact, pageWidth } from '../src/game/arcana';
import { expect, it } from 'vitest';
import { wheelStep, wheelLanding, wheelIcons, wheelStage } from '../src/game/spell-wheel';
import authoredSpin from '../../assets/runtime/assets/ui/W1/spin.json';

it.each([
	[180, 210, 114], [232, 271, 136], [361, 421, 136], [576, 672, 144],
])('keeps the full wheel above the result on a %d by %d aperture', (width, height, clearance) => {
	const wheel = wheelStage(width, height);
	expect(wheel.y).toBeGreaterThanOrEqual(0);
	expect(wheel.y + wheel.size).toBeLessThanOrEqual(height - clearance);
	expect(wheel.size).toBeGreaterThanOrEqual(86);
	expect(wheel.size).toBeLessThan(width);
});

it('ticks at the spoke, not the segment centre, even after a dropped frame', () => {
	expect(wheelStep(44.99)).toBe(0);
	expect(wheelStep(45)).toBe(1);
	expect(wheelStep(90)).toBe(1);
	expect(wheelStep(135)).toBe(2);
	for (const { segment, x, y } of wheelIcons) {
		const degrees = wheelLanding(segment, authoredSpin);
		const bearing = Math.atan2(x - 224, 224 - y) * 180 / Math.PI;
		expect((degrees + bearing + 360) % 360).toBeCloseTo(45);
		expect(wheelStep(degrees + 1440 + 12)).toBe(wheelStep(degrees + 1440));
	}
});

it('lets a dud sputter, then blinks late and returns to a steady gaze', () => {
	const king = performanceOf();
	king.cue('dud');
	const poses = Array.from({ length: 110 }, () => ({ ...king.advance(1000 / 60, false, false) }));
	expect(Math.max(...poses.slice(0, 20).map(p => p.magic))).toBeGreaterThan(.65);
	expect(poses.slice(42, 63).some(p => p.left > .88 && p.right > .75)).toBe(true);
	expect(poses[100].magic).toBeLessThan(.01);
	expect(poses[100].jaw).toBeLessThan(.1);
});

it('turns each page edge-on once at the swap, and always finishes at full size', () => {
	expect(pageWidth(-130)).toBe(1);
	expect(pageWidth(0)).toBeCloseTo(.09);
	expect(pageWidth(220)).toBe(1);
	for (let ms = -120; ms < 201; ms++) {
		expect(pageWidth(ms)).toBeGreaterThan(0);
		expect(pageWidth(ms)).toBeLessThanOrEqual(1);
	}
});

it('launches from the seal, arches off the straight path and lands at the recorded centre', () => {
	const start = { x: 300, y: 28 }, end = { x: 550, y: 650 };
	expect(arcFlight(start, end, 0, 90)).toEqual(start);
	expect(arcFlight(start, end, .5, 90)).toEqual({ x: 425, y: 249 });
	expect(arcFlight(start, end, 1, 90)).toEqual(end);
});

it('bounds a 42-cell volley and a six-column wave without delaying distant cells indefinitely', () => {
	const times = Array.from({ length: 42 }, (_, i) => ignition(i, 42));
	expect(times[0]).toBeGreaterThanOrEqual(180);
	expect(Math.max(...times) + 420 + 320).toBeLessThanOrEqual(1800);
	expect(ignition(0, 1)).toBe(times[0]);
	expect(transmuteContact(0, 6)).toBeLessThan(transmuteContact(5, 6));
	expect(transmuteContact(5, 6)).toBeLessThan(950);
});

it('sends the last fleck of royal breath to the seal without leaving a trail on the board', () => {
	const mouth = { x: 44, y: 104 }, seal = { x: 190, y: 184 };
	expect(sneezeTrail(mouth, seal, 0)[0]).toMatchObject({ ...mouth, alpha: 0 });
	const [lead, tail] = sneezeTrail(mouth, seal, .48);
	expect(lead.x).toBeGreaterThan(tail.x);
	expect(lead.alpha).toBeGreaterThan(.8);
	for (const fleck of sneezeTrail(mouth, seal, 1)) expect(fleck).toMatchObject({ ...seal, alpha: 0 });
});

it('snuffs the projectile into a spreading ember at contact instead of parking the flame on the symbol', () => {
	expect(cinderImpact(-1)).toEqual({ length: 1, radius: 0, light: 0 });
	expect(cinderImpact(45).length).toBeLessThan(.6);
	expect(cinderImpact(45).light).toBeGreaterThan(.65);
	expect(cinderImpact(155).radius).toBeGreaterThan(cinderImpact(45).radius);
	expect(cinderImpact(285).length).toBe(0);
	expect(cinderImpact(320).light).toBe(0);
});
