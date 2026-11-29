import { describe, expect, it } from 'vitest';
import { aperture, courtLayout, courtColumns } from '../src/game/presentation';

const sizes = [[1280,720],[1366,768],[1920,1080],[2560,1440],[2560,1080],[3440,1440],[3840,2160],[390,844],[844,390],[320,568]] as const;

describe('court aperture', () => {
	it('keeps the last row clear of the 78px landscape dock at 1280x720', () => {
		const layout = courtLayout({ width: 1280, height: 720 });
		const board = aperture(layout, 6, 5);
		expect(layout.height - board.y - board.height).toBeGreaterThanOrEqual(78 + 7 + 12);
	});
	it('reserves space for the stacked control dock and receipt on a narrow phone', () => {
		const layout = courtLayout({ width: 320, height: 568 });
		const board = aperture(layout, 6, 5);
		expect(layout.height - board.y - board.height).toBeGreaterThanOrEqual(layout.uiBarHeight + 100);
	});
	it('gives the main court 61.8% of the usable width and contains the five-row board there', () => {
		const layout = courtLayout({ width: 1440, height: 900 });
		const columns = courtColumns(layout);
		const board = aperture(layout, 6, 5);
		expect(columns!.board / (columns!.board + columns!.support)).toBeCloseTo(.618, 3);
		expect(board.x).toBeGreaterThanOrEqual(columns!.x);
		expect(board.x + board.width).toBeLessThanOrEqual(1440 - columns!.edge + .001);
	});
	it('makes the standard desktop board at least 70% as tall as the viewport', () => {
		const board = aperture(courtLayout({ width: 1920, height: 1080 }), 6, 5);
		expect(board.height / 1080).toBeGreaterThanOrEqual(.70);
		expect(board.height / 1080).toBeLessThanOrEqual(.78);
		expect(board.width / 1920).toBeGreaterThanOrEqual(.47);
	});
	it.each(sizes)('fits unchanged square cells at %sx%s for all active depths', (width, height) => {
		const layout = courtLayout({ width, height });
		for (const rows of [5, 6, 7]) {
			const board = aperture(layout, 6, rows);
			expect(board.width / 6).toBeCloseTo(board.height / rows);
			expect(board.x).toBeGreaterThan(0);
			expect(board.y).toBeGreaterThan(0);
			expect(board.x + board.width).toBeLessThan(width);
			expect(board.y + board.height).toBeLessThan(height - layout.uiBarHeight);
		}
	});
});
