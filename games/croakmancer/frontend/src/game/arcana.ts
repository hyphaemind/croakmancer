type Point = { x: number; y: number };

export function arcFlight(from: Point, to: Point, p: number, lift: number): Point {
	return {
		x: from.x + (to.x - from.x) * p,
		y: from.y + (to.y - from.y) * p - 4 * lift * p * (1 - p),
	};
}

export const ignition = (index: number, count: number) => 240 + index * Math.min(86, 730 / Math.max(1, count - 1));
export const transmuteContact = (reel: number, columns: number) => 180 + 740 * (reel + .5) / columns;

export function pageWidth(ms: number) {
	const progress = Math.min(1, Math.abs(ms) / (ms < 0 ? 126 : 196));
	return .09 + .91 * Math.sin(progress * Math.PI / 2);
}

export function sneezeTrail(mouth: Point, seal: Point, phase: number) {
	const lift = Math.min(mouth.y * .34, 58);
	return [0, .07, .13, .18, .22].map((delay, i) => {
		const p = Math.min(1, Math.max(0, (phase - delay) / .76));
		const at = arcFlight(mouth, seal, p, lift * (1 + (i % 2 ? .24 : -.12) * i));
		return { ...at, alpha: Math.min(1, p * 6, (1 - p) * 5) };
	});
}

export function cinderImpact(ms: number) {
	const life = Math.min(1, Math.max(0, ms / 285));
	return {
		length: Math.max(0, 1 - 4 * life),
		radius: 1 - (1 - life) ** 3,
		light: ms < 0 ? 0 : (1 - life) ** 2,
	};
}
