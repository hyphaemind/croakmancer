import { expect, it } from 'vitest';
import { seatDial } from '../src/game/throne';

it.each([
	[1440, 900, 50, 167.63, 486.55, 619.86, 571.56, 138.66],
	[3440, 1440, 330.31, 355.81, 768.59, 979.19, 1110.31, 180.52],
	[1440, 900, 50, 286.89, 395.06, 503.3, 467.07, 103.5],
	[1280, 720, 73.48, 133.22, 373.5, 475.84, 531.09, 117.52],
])('seats the instrument on the king at %d × %d without touching the outside rail', (width, height, left, y, w, h, frame, title) => {
	const seat = seatDial({ left, bottom: height - y - h, w, h }, height, frame, title, height - 88, false);
	expect(seat.left + seat.size / 2).toBeCloseTo(w / 2, 3);
	expect(seat.top + seat.size / 2).toBeGreaterThan(h * .36);
	expect(seat.top + seat.size / 2).toBeLessThan(h * .5);
	expect(seat.size).toBeGreaterThan(w * .86);
	expect(left + seat.left).toBeGreaterThan(0);
	expect(frame - (left + seat.left + seat.size)).toBeGreaterThanOrEqual(24);
	expect(y + seat.top).toBeGreaterThan(title + 6);
	expect(y + seat.top + seat.size).toBeLessThan(height - 88);
});

it('uses the shallow strip under the tablet title rather than dropping the whole instrument', () => {
	const dial = seatDial({ left: 14.64, bottom: 864.36, w: 56.98, h: 72.59 }, 1024, 768, 127, 175, true);
	expect(dial.size).toBeGreaterThanOrEqual(36);
	expect(87.05 + dial.top).toBeGreaterThan(127);
	expect(87.05 + dial.top + dial.size).toBeLessThan(175);
});

it('fits above a portrait aperture and beside the reserved spell slot', () => {
	const seat = seatDial({ left: 10, bottom: 682, w: 62, h: 79 }, 844, 90, 73, 170, true);
	expect(seat.size).toBeGreaterThan(48);
	expect(10 + seat.left).toBeGreaterThan(0);
	expect(10 + seat.left + seat.size).toBeLessThan(90);
	expect(83 + seat.top).toBeGreaterThan(73);
	expect(83 + seat.top + seat.size).toBeLessThan(170);
});
