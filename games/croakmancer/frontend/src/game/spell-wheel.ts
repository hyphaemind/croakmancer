import type { Segment } from './court.svelte';

type WheelPose = { clockwiseDeg: number; pointerClockwiseDeg: number; flare: number };

export type SpinTiming = {
	durationSeconds: number;
	poses: WheelPose[];
	allTargetsRotationModulo360: Record<Segment, number>;
	tickFrames: number[];
	beats: { overshoot?: number };
};

// The needle points into the upper-right quadrant of the painted wheel.
const landingAngles: Record<Segment, number> = { fireball: 0, swirl: 270, toad: 180, smoke: 90 };

export function wheelLanding(segment: Segment, timing: SpinTiming | null) {
	return timing?.allTargetsRotationModulo360[segment] ?? landingAngles[segment];
}

/** Sample between authored frames so the artwork can move on every rendered frame. */
export function sampleWheelPose(poses: WheelPose[], time: number): WheelPose {
	const index = Math.floor(time);
	const from = poses[index];
	const to = poses[Math.min(index + 1, poses.length - 1)];
	const mix = time - index;
	return {
		clockwiseDeg: from.clockwiseDeg + (to.clockwiseDeg - from.clockwiseDeg) * mix,
		pointerClockwiseDeg: from.pointerClockwiseDeg + (to.pointerClockwiseDeg - from.pointerClockwiseDeg) * mix,
		flare: from.flare + (to.flare - from.flare) * mix,
	};
}
