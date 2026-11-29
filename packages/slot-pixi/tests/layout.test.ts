import { describe, expect, it } from 'vitest';
import { computeLayout, coverScale, fitScale } from '../src/layout';
import { pickTier } from '../src/celebrations';

describe('layout', () => {
	it('detects orientation and popout frames', () => {
		expect(computeLayout({ width: 1920, height: 1080 }).orientation).toBe('landscape');
		expect(computeLayout({ width: 390, height: 844 }).orientation).toBe('portrait');
		const popout = computeLayout({ width: 400, height: 225 });
		expect(popout.compact).toBe(true);
		expect(popout.board.height).toBeGreaterThan(0);
		expect(popout.board.y + popout.board.height).toBeLessThanOrEqual(225 - popout.uiBarHeight);
		expect(computeLayout({ width: 844, height: 390 }).compact).toBe(true);
		for (const w of [360, 390, 430]) expect(computeLayout({ width: w, height: 844 }).compact).toBe(false);
		expect(computeLayout({ width: 320, height: 568 }).compact).toBe(true);
	});
	it('keeps the board inside the frame for common devices', () => {
		for (const [w, h] of [[1200, 675], [800, 450], [400, 225], [375, 667], [768, 1024], [1024, 768], [2560, 1440]]) {
			const l = computeLayout({ width: w, height: h });
			expect(l.board.x).toBeGreaterThanOrEqual(0);
			expect(l.board.x + l.board.width).toBeLessThanOrEqual(w);
			expect(l.board.y + l.board.height + l.uiBarHeight).toBeLessThanOrEqual(h);
		}
	});
	it('fits and covers', () => {
		expect(fitScale(100, 50, { width: 200, height: 200 })).toBe(2);
		expect(coverScale(100, 50, { width: 200, height: 200 })).toBe(4);
	});
	it('picks the highest reached tier', () => {
		const tiers = [
			{ id: 'big', minMultiplier: 15, label: 'BIG', durationMs: 1, color: 0 },
			{ id: 'mega', minMultiplier: 50, label: 'MEGA', durationMs: 1, color: 0 },
		];
		expect(pickTier(tiers, 10)).toBeNull();
		expect(pickTier(tiers, 20)?.id).toBe('big');
		expect(pickTier(tiers, 500)?.id).toBe('mega');
	});
});
