export type Beat = 'cast' | 'match' | 'sneeze' | 'fireball' | 'transmute' | 'toadStorm' | 'dud' | 'point' | 'cheer' | 'hex' | 'stage' | 'candle' | 'hoard' | 'rest';
export const still = { breath: 0, left: 0, right: 0, lookX: 0, lookY: 0, x: 0, y: 0, tilt: 0, crown: 0, jaw: 0, grip: 0, magic: 0 };

type Pose = typeof still;
type Key = [number, Partial<Pose>];
const KEYS = Object.keys(still) as (keyof Pose)[];
const LIMITS: Record<keyof Pose, [number, number]> = {
	breath: [-1, 1], left: [0, 1], right: [0, 1], lookX: [-1, 1], lookY: [-1, 1],
	x: [-9, 9], y: [-12, 9], tilt: [-6, 6], crown: [-5, 5], jaw: [0, 1], grip: [0, 1], magic: [0, 1],
};
const BLINK_GAPS = [2.85, 3.9, 2.25, 4.4, 3.25, 2.6];
const SACCADES: [number, number, number][] = [
	[0.28, -0.08, 1.35], [-0.22, 0.05, 2.1], [0.04, -0.02, 1.05],
	[0.36, 0.12, 1.75], [-0.3, -0.14, 2.55], [0, 0, 1.45],
];

const BEATS: Record<Exclude<Beat, 'rest' | 'match'>, Key[]> = {
	cast: [
		[0, {}],
		[0.095, { x: 3, lookX: 1, lookY: -0.37, y: -2, tilt: 1.6, grip: 0.28, breath: 0.3 }],
		[0.22, { x: 8, lookX: 0.96, lookY: -0.22, y: -1, tilt: 4.6, left: 0.25, right: 0.18, jaw: 0.08, grip: 0.42, breath: 0.25 }],
		[0.41, { x: 7.2, lookX: 0.94, lookY: 0.56, y: 5, tilt: 4, left: 0.31, right: 0.23, jaw: 0.02, grip: 0.65, breath: -0.2, crown: 2.5 }],
		[0.53, { x: 5, lookX: 0.85, lookY: 0.35, y: 2, tilt: 2, grip: 0.3, crown: -1 }],
		[0.75, {}],
	],
	sneeze: [
		[0, {}],
		[0.34, { breath: 1, y: -11.5, x: -4.5, tilt: -5.5, lookX: -0.15, lookY: -0.7, left: 0.55, right: 0.55, jaw: 0.45, grip: 0.55 }],
		[0.5, { breath: 0.9, y: -8.5, x: -5.5, tilt: -6, lookX: 0, lookY: -0.25, left: 1, right: 1, jaw: 0.2, grip: 0.9 }],
		[0.63, { breath: -1, y: 9, x: 9, tilt: 6, lookX: 0.6, lookY: 0.85, left: 0.95, right: 0.95, jaw: 1, grip: 1 }],
		[0.78, { breath: -0.45, y: 3.5, x: 3.5, tilt: 2.2, left: 0.3, right: 0.3, jaw: 0.25, grip: 0.4 }],
		[0.96, {}],
	],
	fireball: [
		[0, {}],
		[.19, { x: 8, y: 3, tilt: 4, grip: 1, left: .36, right: .2, lookX: 1, magic: 1 }],
		[.32, { x: -8, y: -9, tilt: -5, jaw: .85, crown: 4, lookX: 1, magic: .8 }],
		[.5, { x: -4, y: -4, jaw: .4, crown: -4, lookX: 1, lookY: -.3 }],
		[.83, { x: 6, y: 3, grip: .4, lookX: 1, lookY: .55, left: .3 }],
		[1.18, {}],
	],
	transmute: [
		[0, {}],
		[.22, { x: 6, tilt: 4, right: .5, lookX: .35, grip: .5, magic: .7 }],
		[.55, { x: 8, y: -4, tilt: 5, right: .25, lookX: .7, grip: .7, magic: 1 }],
		[.9, { x: 8, y: -7, tilt: -3, crown: 2, jaw: .26, lookX: 1, magic: .32 }],
		[1.14, {}],
	],
	toadStorm: [
		[0, {}],
		[.18, { y: 3, grip: .75, left: .4, lookX: 1, lookY: -.85, magic: .8 }],
		[.39, { x: -6, y: -11, tilt: -5, jaw: 1, lookX: .8, lookY: -.6, crown: 4 }],
		[.65, { x: 8, y: 8, tilt: 5, jaw: .4, lookX: 1, lookY: .87, crown: -4 }],
		[.8, { x: 6, y: 2, tilt: 2, lookX: 1, lookY: .5, crown: 2 }],
		[1.07, {}],
	],
	dud: [
		[0, {}],
		[.22, { x: 8, tilt: 5, y: -6, lookX: 1, grip: 1, magic: 1, jaw: .38 }],
		[.35, { x: 4, y: 6, tilt: 3, lookX: 1, lookY: .45, crown: -4, jaw: .55 }],
		[.69, { x: 4, y: 6, tilt: 3, lookX: 1, lookY: .45, jaw: .52 }],
		[.79, { x: 4, y: 6, tilt: 3, left: 1, right: .63, jaw: .24 }],
		[.86, { x: 3, y: 5, tilt: 3, left: 1, right: 1 }],
		[1.02, { lookX: -.7, y: -7, tilt: -4, right: .32, grip: .68 }],
		[1.32, {}],
	],
	point: [
		[0, {}],
		[0.18, { x: -2.5, y: 3, tilt: -2.5, lookX: 0.65, lookY: -0.2, left: 0.25, right: 0.25, grip: 0.65, magic: 0.55, breath: 0.4 }],
		[0.44, { x: 9, y: -6.5, tilt: 5.2, lookX: 1, lookY: -0.25, left: 0.2, right: 0.35, jaw: 0.42, grip: 1, magic: 1, breath: -0.6 }],
		[0.86, { x: 7, y: -4, tilt: 3, lookX: .9, left: .12, right: .26, grip: .65, magic: .84 }],
		[1.25, {}],
	],
	cheer: [
		[0, {}],
		[0.22, { x: 3, y: -12, tilt: -5.5, lookX: 0.2, lookY: -0.65, left: 0.55, right: 0.55, jaw: 1, grip: 1, breath: 0.95 }],
		[0.48, { x: -3, y: -9, tilt: 3.5, lookX: -0.2, lookY: -0.5, left: 0.45, right: 0.45, jaw: 0.88, grip: 0.95, breath: 0.75 }],
		[0.72, { x: 1.5, y: -11.5, tilt: -4, lookX: 0, lookY: -0.4, left: 0.25, right: 0.25, jaw: 0.72, grip: 0.9, breath: 0.85 }],
		[1.05, {}],
	],
	hex: [
		[0, {}],
		[0.26, { x: -2, y: 6.5, tilt: 4.5, lookX: 0, lookY: 0.25, left: 0.72, right: 0.72, jaw: 0.2, grip: 0.75, breath: -0.65, magic: 0.85 }],
		[0.64, { x: -3.5, y: -10, tilt: -4.5, lookX: 0, lookY: -0.25, left: 0.35, right: 0.35, jaw: 0.65, grip: 1, breath: 0.8, magic: 1 }],
		[1.08, {}],
	],
	stage: [
		[0, {}],
		[0.28, { x: 0, y: -12, tilt: -3.8, lookX: -0.35, lookY: -0.55, left: 0.08, right: 0.08, jaw: 0.22, grip: 0.88, breath: 0.9 }],
		[0.62, { x: 3.5, y: -11, tilt: -2.5, lookX: 0.45, lookY: -0.4, left: 0.1, right: 0.1, jaw: 0.15, grip: 0.78, breath: 0.7 }],
		[0.95, {}],
	],
	candle: [
		[0, {}],
		[0.24, { x: 4.5, y: 2.8, tilt: 4.8, lookX: 0.68, lookY: 0.28, left: 0.72, right: 0.42, jaw: 0.14, grip: 0.35, breath: -0.28 }],
		[0.6, { x: 4.8, y: 3.2, tilt: 5.2, lookX: 0.72, lookY: 0.22, left: 0.76, right: 0.44, jaw: 0.16, grip: 0.38, breath: -0.2 }],
		[0.9, {}],
	],
	hoard: [
		[0, {}],
		[0.24, { x: -3.2, y: 9, tilt: 5.8, lookX: -0.25, lookY: 0.95, left: 0.48, right: 0.48, jaw: 0.32, grip: 0.96, breath: -0.75 }],
		[0.56, { x: -2.8, y: 9, tilt: 5.5, lookX: 0.15, lookY: 0.92, left: 0.52, right: 0.45, jaw: 0.25, grip: 1, breath: -0.65 }],
		[0.86, {}],
	],
};

const matchKeys = (t: number): Key[] => [
	[0, {}],
	[0.14, { x: 5.2, lookX: 0.85, lookY: t * 0.9, y: t * 5.8, tilt: t * 3.2, left: 0.14, right: 0.14, jaw: 0.05, grip: 0.18, breath: 0.15 }],
	[0.42, { x: 5.4, lookX: 0.88, lookY: t * 0.92, y: t * 6, tilt: t * 3, left: 0.12, right: 0.12, jaw: 0.04, grip: 0.16, breath: 0.12 }],
	[0.68, {}],
];

const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const ease = (t: number) => t * t * (3 - 2 * t);

function breathWave(t: number) {
	const c = (t * 0.27 + 0.04 * Math.sin(t * 0.41)) % 1;
	const p = c < 0 ? c + 1 : c;
	const w = p < 0.36 ? ease(p / 0.36) : p < 0.44 ? 1 - 0.05 * ((p - 0.36) / 0.08) : p < 0.9 ? 0.95 * (1 - Math.pow((p - 0.44) / 0.46, 0.85)) : 0;
	return clamp((w * 1.1 - 0.52) * (0.92 + 0.08 * Math.cos(t * 0.37)), -1, 1);
}

function blinkCurve(t: number) {
	if (t <= 0 || t >= 0.18) return 0;
	return t < 0.055 ? ease(t / 0.055) : t <= 0.095 ? 1 : 1 - ease((t - 0.095) / 0.085);
}

function sample(keys: Key[], t: number, base: Pose): Pose {
	let i = 0;
	while (i + 1 < keys.length - 1 && t > keys[i + 1][0]) i++;
	const [t0, a] = keys[i];
	const [t1, b] = keys[i + 1];
	const u = t1 > t0 ? ease(clamp((t - t0) / (t1 - t0), 0, 1)) : 1;
	const out = { ...base };
	for (const k of KEYS) out[k] = lerp(a[k] ?? base[k], b[k] ?? base[k], u);
	return out;
}

export function performanceOf() {
	let idleT = 0, beat: Key[] | null = null, beatT = 0;
	let blinkIn = 1.2, blinkIdx = 0, lBlink = 1, rBlink = 1;
	let sacIn = 0.8, sacIdx = 0, sacX = 0, sacY = 0;
	let crownLag = 0, crownVel = 0, yLag = 0;
	const cur = { ...still };

	function step(h: number, turbo: boolean, hex: boolean) {
		idleT += h;
		blinkIn -= h * (hex ? 0.5 : 1);
		if (blinkIn <= 0) {
			const stagger = blinkIdx % 2 === 0 ? 0.026 : -0.026;
			lBlink = Math.min(0, stagger);
			rBlink = Math.min(0, -stagger);
			blinkIn = BLINK_GAPS[blinkIdx++ % BLINK_GAPS.length];
		}
		lBlink += h;
		rBlink += h;
		sacIn -= h;
		if (sacIn <= 0) {
			const [lx, ly, dwell] = SACCADES[sacIdx++ % SACCADES.length];
			sacX = lx;
			sacY = ly;
			sacIn = dwell;
		}
		const breath = breathWave(idleT) * (hex ? 0.75 : 1);
		const lid = hex ? 0.12 : 0;
		const base: Pose = {
			...still,
			breath,
			left: clamp(Math.max(lid, blinkCurve(lBlink)), 0, 1),
			right: clamp(Math.max(lid, blinkCurve(rBlink)), 0, 1),
			lookX: hex ? 0 : sacX,
			lookY: hex ? -0.06 : sacY,
			x: hex ? 0 : sacX * 1.4,
			y: hex ? 0 : sacY * 1.2,
			tilt: hex ? 0 : sacX * 1.1,
			magic: hex ? clamp(0.65 + 0.05 * breath, 0, 1) : 0,
		};
		let goal = base;
		const active = beat !== null;
		if (beat) {
			beatT += h * (turbo ? 1.85 : 1);
			if (beatT >= beat[beat.length - 1][0]) beat = null;
			else {
				goal = sample(beat, beatT, base);
				goal.left = Math.max(goal.left, base.left);
				goal.right = Math.max(goal.right, base.right);
			}
		}
		goal.y -= 3.4 * goal.breath;
		const scale = active ? (turbo ? 1.85 : 1) : 1;
		const lidA = 1 - Math.exp(-85 * scale * h);
		const eyeA = 1 - Math.exp(-(active ? 36 : 30) * scale * h);
		const bodyA = 1 - Math.exp(-(active ? 26 : 10) * scale * h);
		for (const k of KEYS) {
			if (k === 'crown') continue;
			const a = k === 'left' || k === 'right' ? lidA : k === 'lookX' || k === 'lookY' || k === 'jaw' || k === 'magic' ? eyeA : bodyA;
			cur[k] = clamp(lerp(cur[k], clamp(goal[k], LIMITS[k][0], LIMITS[k][1]), a), LIMITS[k][0], LIMITS[k][1]);
		}
		if (goal.magic === 0 && cur.magic < 1e-4) cur.magic = 0;
		crownVel += ((cur.tilt - crownLag) * 95 - crownVel * 11) * h;
		crownLag += crownVel * h;
		yLag = lerp(yLag, cur.y, 1 - Math.exp(-9 * h));
		cur.crown = clamp(crownLag - cur.tilt - 0.16 * (cur.y - yLag), -5, 5);
	}

	return {
		get acting() { return beat !== null; },
		cue(b: Beat, target = 0) {
			beatT = 0;
			beat = b === 'rest' ? null : b === 'match' ? matchKeys(clamp(target, -1, 1)) : BEATS[b];
		},
		advance(ms: number, turbo: boolean, hex: boolean) {
			let rem = Math.min(Math.max(0, ms) / 1000, 30);
			while (rem > 0) {
				const h = Math.min(rem, 1 / 59);
				step(h, turbo, hex);
				rem -= h;
			}
			return { ...cur };
		},
	};
}
