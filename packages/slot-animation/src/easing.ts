export type Easing = (t: number) => number;

export const linear: Easing = (t) => t;
export const quadOut: Easing = (t) => 1 - (1 - t) * (1 - t);
export const quadIn: Easing = (t) => t * t;
export const cubicOut: Easing = (t) => 1 - (1 - t) ** 3;
export const cubicInOut: Easing = (t) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);
export const sineInOut: Easing = (t) => -(Math.cos(Math.PI * t) - 1) / 2;
export const expoOut: Easing = (t) => (t === 1 ? 1 : 1 - 2 ** (-10 * t));
export const backOut =
	(s = 1.70158): Easing =>
	(t) =>
		1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2;
export const backIn =
	(s = 1.70158): Easing =>
	(t) =>
		(s + 1) * t ** 3 - s * t ** 2;
export const elasticOut: Easing = (t) =>
	t === 0 || t === 1 ? t : 2 ** (-10 * t) * Math.sin((t * 10 - 0.75) * ((2 * Math.PI) / 3)) + 1;
