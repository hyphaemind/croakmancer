import type { Segment } from './court.svelte';

type WheelPose = { clockwiseDeg: number; pointerClockwiseDeg: number; flare: number };

export type SpinTiming = {
	durationSeconds: number;
	poses: WheelPose[];
	allTargetsRotationModulo360: Record<Segment, number>;
	tickFrames: number[];
	beats: { overshoot?: number; settle?: number };
};

export function wheelStage(width: number, height: number) {
	const reserve = height < 250 ? 114 : height < 480 ? 136 : 144;
	const space = Math.max(52, height - reserve);
	const size = Math.min(width * .62, height * .62, space - 6);
	const y = Math.min((height - size) / 2, space - size);
	return { size, y };
}

export const wheelStep = (angle: number) => Math.floor((angle + 45) / 90);

const landingAngles: Record<Segment, number> = { fireball: 0, swirl: 270, toad: 180, smoke: 90 };

export function wheelLanding(segment: Segment, timing: SpinTiming | null) {
	return timing?.allTargetsRotationModulo360[segment] ?? landingAngles[segment];
}

/** Native 2x artboard. Keep the independently painted seals upright inside their rotating fields. */
export const wheelIcons = [
	{ segment: 'fireball', x: 305, y: 143 },
	{ segment: 'swirl', x: 305, y: 305 },
	{ segment: 'toad', x: 143, y: 305 },
	{ segment: 'smoke', x: 143, y: 143 },
] as const;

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

/** Spend the spin on movement. The authored clip includes a long still tail for its baked flare.
 * The live HUD already has a separate hold with the spell card and stop cue. */
export function wheelTurn(timing: SpinTiming, delta: number, large: boolean, turbo: boolean) {
	const last = timing.poses.length - 1;
	const stop = Math.min(last, timing.beats.settle ?? last);
	const degrees = timing.poses[stop].clockwiseDeg;
	const travel = (large && !turbo ? 720 : 360) + delta;
	if (large && degrees > 0) {
		return (p: number) => sampleWheelPose(timing.poses, p * stop).clockwiseDeg / degrees * travel;
	}
	// A short sweep for the ribbon. Ease off both endpoints to avoid a first-frame jump.
	const sweep = delta === 270 ? delta : 360 + delta;
	return (p: number) => sweep * p * p * (3 - 2 * p);
}
