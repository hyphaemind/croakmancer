type Point = { x: number; y: number };

export function arcFlight(from: Point, to: Point, p: number, lift: number): Point {
	return {
		x: from.x + (to.x - from.x) * p,
		y: from.y + (to.y - from.y) * p - 4 * lift * p * (1 - p),
	};
}

export const ignition = (index: number, count: number) => 240 + index * Math.min(86, 730 / Math.max(1, count - 1));
export const transmuteContact = (reel: number, columns: number) => 180 + 740 * (reel + .5) / columns;
