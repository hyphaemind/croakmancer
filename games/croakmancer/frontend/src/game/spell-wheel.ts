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

export const threadContactMs = 340;
export const threadReleaseMs = 220;
type Point = { x: number; y: number };

/** The thread strikes the left jewel at spin_start, then its tail catches up.
 * Keep the first tangent low at the sceptre, below Croakus' face even on a tall board. */
export function spellThread(start: Point, jewel: Point, ms: number) {
	const unit = (value: number) => Math.max(0, Math.min(1, value));
	const control = { x: start.x + (jewel.x - start.x) * .59, y: start.y + Math.min(34, Math.abs(jewel.x - start.x) * .08) };
	const mix = (a: Point, b: Point, t: number) => ({ x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t });
	const at = (t: number) => mix(mix(start, control, t), mix(control, jewel, t), t);
	const head = unit((ms - 45) / (threadContactMs - 45));
	const tail = unit((ms - 193) / 327);
	const from = at(tail), to = at(head);
	const bend = mix(mix(start, control, head), mix(control, jewel, head), tail);
	const flare = unit((ms - 285) / 55) * unit((threadContactMs + threadReleaseMs - ms) / threadReleaseMs);
	return {
		path: `M${from.x},${from.y} Q${bend.x},${bend.y} ${to.x},${to.y}`,
		to, flare, opacity: unit(ms / 65) * unit((520 - ms) / 156),
		dust: [.24, .54, .82].map(n => at(head - n * (head - tail))),
	};
}
