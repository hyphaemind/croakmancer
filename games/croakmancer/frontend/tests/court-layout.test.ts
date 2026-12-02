import { describe, expect, it } from 'vitest';
import { aperture, courtLayout, courtColumns } from '../src/game/presentation';

const sizes = [[1280,720],[1366,768],[1920,1080],[2560,1440],[2560,1080],[3440,1440],[3840,2160],[390,844],[844,390],[320,568]] as const;

describe('court aperture', () => {
	it('reserves the visible frame and portrait HUD space above the phone dock', () => {
		const layout = courtLayout({ width: 320, height: 568 });
		const board = aperture(layout, 6, 5);
		expect(board.width / layout.width).toBeGreaterThan(.9);
		expect(board.dock.x).toBeCloseTo(board.x - board.rail - board.rim);
		expect(board.dock.x + board.dock.width).toBeCloseTo(board.x + board.width + board.rail + board.rim);
		expect(board.dock.top - board.y - board.height - board.rail - board.rim).toBeGreaterThanOrEqual(74);
	});
	it('keeps the last row clear of the 78px landscape dock at 1280x720', () => {
		const layout = courtLayout({ width: 1280, height: 720 });
		const board = aperture(layout, 6, 5);
		expect(layout.height - board.y - board.height).toBeGreaterThanOrEqual(78 + 7 + 12);
	});

	it('gives the main court 61.8% of the usable width and contains the five-row board there', () => {
		const layout = courtLayout({ width: 1440, height: 900 });
		const columns = courtColumns(layout);
		const board = aperture(layout, 6, 5);
		expect(columns!.board / (columns!.board + columns!.support)).toBeCloseTo(.618, 3);
		expect(board.x).toBeGreaterThanOrEqual(columns!.x);
		expect(board.x + board.width).toBeLessThanOrEqual(1440 - columns!.edge + .001);
	});
	it.each([[1920, 1080, .53], [1280, 720, .515]])('gives the five-row board more room at %sx%s', (width, height, minShare) => {
		const board = aperture(courtLayout({ width, height }), 6, 5);
		expect(board.width / width).toBeGreaterThanOrEqual(minShare);
		expect(board.height / height).toBeLessThan(.85);
	});
	it.each(sizes)('fits unchanged square cells at %sx%s for all active depths', (width, height) => {
		const layout = courtLayout({ width, height });
		for (const rows of [5, 6, 7]) {
			const board = aperture(layout, 6, rows);
			expect(board.width / 6).toBeCloseTo(board.height / rows);
			expect(board.x).toBeGreaterThan(0);
			expect(board.y).toBeGreaterThan(0);
			expect(board.x + board.width).toBeLessThan(width);
			const frameInset = board.rail + board.rim;
			expect(board.y - frameInset).toBeGreaterThan(0);
			expect(board.dock.x).toBeCloseTo(board.x - frameInset);
			expect(board.dock.width).toBeCloseTo(board.width + 2 * frameInset);
			expect(board.dock.x).toBeGreaterThan(0);
			expect(board.dock.x + board.dock.width).toBeLessThan(width);
			expect(board.dock.top).toBeGreaterThan(board.y + board.height + frameInset);
			expect(board.dock.top + board.dock.height).toBeLessThan(height);
		}
	});
	it.each(sizes)('grows Hex Hour upward while holding the reel scale, dock and envelope at %sx%s', (width, height) => {
		const layout = courtLayout({ width, height });
		const first = aperture(layout, 6, 5, true);
		for (const rows of [6, 7]) {
			const deeper = aperture(layout, 6, rows, true);
			expect(deeper.cell).toBe(first.cell);
			expect(deeper.x).toBe(first.x);
			expect(deeper.envelopeTop).toBe(first.envelopeTop);
			expect(deeper.dock).toEqual(first.dock);
			expect(deeper.y + deeper.height).toBeCloseTo(first.y + first.height);
			expect(first.y - deeper.y).toBeCloseTo((rows - 5) * first.cell);
			expect(deeper.envelopeTop).toBeGreaterThan(0);
		}
	});
});
