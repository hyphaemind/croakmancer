import { expect, it } from 'vitest';
import { aperture, courtLayout } from '../src/game/presentation';
import { seatDial, splitHeader, throne } from '../src/game/throne';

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

it.each([
	[320, 568, 80, 100],
	[360, 640, 115, 115],
	[768, 1024, 160, 190],
])('keeps a full portrait beside the title at %d × %d', (width, height, baseMin, bonusMin) => {
	const layout = courtLayout({ width, height });
	for (const bonus of [false, true]) {
		const board = aperture(layout, 6, bonus ? 7 : 5, bonus);
		const counters = Math.min(board.dock.width, 232, width / 2);
		const header = splitHeader(board, width, counters, height * .073)!;
		const seat = throne(board, { width, height, portrait: true, top: 0, header }, bonus);
		const dial = seatDial(seat, height, bonus ? header.slot.x : width, 0, board.envelopeTop, true, header.lane / 2);
		const crown = height - seat.bottom - seat.h;
		expect(seat.h).toBeGreaterThanOrEqual(bonus ? bonusMin : baseMin);
		expect(seat.h / seat.w).toBeCloseTo(637 / 500);
		expect(crown).toBeGreaterThanOrEqual(5);
		expect(seat.left + seat.w).toBeLessThan(header.titleX);
		expect(dial.size).toBeGreaterThanOrEqual(seat.w);
		expect(seat.left + dial.left).toBeGreaterThanOrEqual(4);
		expect(seat.left + dial.left + dial.size).toBeLessThan(header.titleX);
		expect(crown + dial.top).toBeGreaterThanOrEqual(3.99);
		expect(crown + dial.top + dial.size).toBeLessThanOrEqual(board.envelopeTop - 4.99);
		if (bonus) {
			expect(header.slot.x).toBeGreaterThanOrEqual(header.titleX);
			expect(header.slot.x + header.slot.size).toBeLessThan(width - header.meterInset - counters);
		}
	}
});

it.each([[375, 812], [390, 844], [430, 932], [456, 921]])('centers the king and dial over the base reels at %d × %d', (width, height) => {
	const board = aperture(courtLayout({ width, height }), 6, 5);
	const header = splitHeader(board, width, width / 2, height * .073);
	expect(header).toBeNull();
	const seat = throne(board, { width, height, portrait: true, top: 80, header }, false);
	const dial = seatDial(seat, height, width, 76, board.envelopeTop, true);
	const middle = board.x + board.width / 2;
	expect(seat.left + seat.w / 2).toBeCloseTo(middle, 3);
	expect(seat.left + dial.left + dial.size / 2).toBeCloseTo(middle, 3);
	expect(dial.size).toBeGreaterThan(36);
});

it.each([[375, 812], [390, 844], [430, 932]])('gives the king his own lane beside the seven-row bonus at %d × %d', (width, height) => {
	const board = aperture(courtLayout({ width, height }), 6, 7, true);
	const counters = width / 2;
	const header = splitHeader(board, width, counters, height * .073, true);
	expect(header).not.toBeNull();
	if (!header) return;
	const seat = throne(board, { width, height, portrait: true, top: 0, header }, true);
	expect(seat.h).toBeGreaterThan(width * .34);
	expect(seat.left + seat.w).toBeLessThan(header.titleX);
	expect(seat.left + seat.w).toBeLessThan(header.slot.x);
	expect(header.slot.size).toBeGreaterThanOrEqual(36);
	expect(header.slot.x + header.slot.size).toBeLessThan(width - header.meterInset - counters);
	expect(height - seat.bottom).toBeLessThan(board.envelopeTop);
});
