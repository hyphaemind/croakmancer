import { describe, expect, it } from 'vitest';
import authoredSpin from '../../assets/runtime/assets/ui/W1/spin.json';
import type { Segment } from '../src/game/court.svelte';
import { sampleWheelPose, wheelIcons, wheelLanding } from '../src/game/spell-wheel';

describe('spell wheel', () => {
	it('lands under the pointer for every spell when the motion asset is unavailable', () => {
		for (const [name, center] of Object.entries(authoredSpin.iconCentersPxAt1x)) {
			const segment = name as Segment;
			const degrees = Math.atan2(center[0] - 112, 112 - center[1]) * 180 / Math.PI;
			const landing = wheelLanding(segment, null);
			expect((degrees + landing + 360) % 360).toBeCloseTo(45);
			expect(landing).toBe(wheelLanding(segment, authoredSpin));
		}
	});

	it('keeps the four upright emblems on the authored 2x centers', () => {
		expect(wheelIcons.map(item => item.segment)).toEqual(authoredSpin.segments);
		for (const { segment, x, y } of wheelIcons) {
			expect([x, y]).toEqual(authoredSpin.iconCentersPxAt1x[segment].map(c => c * 2));
		}
	});

	it('interpolates rotation, pointer, and glow without changing the last pose', () => {
		const poses = [
			{ clockwiseDeg: 360, pointerClockwiseDeg: -4, flare: 0 },
			{ clockwiseDeg: 386, pointerClockwiseDeg: 8, flare: 1 },
		];
		expect(sampleWheelPose(poses, .5)).toEqual({ clockwiseDeg: 373, pointerClockwiseDeg: 2, flare: .5 });
		expect(sampleWheelPose(poses, 1)).toEqual(poses[1]);
	});
});
