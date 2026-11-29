import { describe, expect, it, vi } from 'vitest';
import { createManualClock } from 'studio-slot-animation';
import { finalWin, setWin, tumbleWin, wincap, winInfo } from '../src/handlers';
import type { PresenterContext } from '../src/context';

function presenter(cost = 1) {
	const sound = vi.fn();
	const highlight = vi.fn();
	const burst = vi.fn();
	const play = vi.fn();
	const duckMusic = vi.fn();
	const playLayer = vi.fn();
	const banner = vi.fn();
	const clock = createManualClock();
	clock.instant = true;
	const ctx = {
		bet: 1_000_000, cost, instant: false, turbo: false, clock,
		view: { win: 0, freeSpins: null }, sound: { play: sound, duckMusic, playLayer, stopLayer: vi.fn(), unduckMusic: vi.fn() }, particles: { burst },
		config: { game: { wincap: 10_000 }, sounds: { round_result: {}, music_bigwin_10: {} }, tiers: [
			...[10, 50, 250, 1000].map((minMultiplier, i) => ({
				id: String(minMultiplier), minMultiplier, labelKey: String(minMultiplier), durationMs: (i + 1) * 1000, color: 0,
			})),
			{ id: 'max', minMultiplier: 10_000, labelKey: 'max', durationMs: 2000, color: 0, maxWin: true, silenceMs: 900 },
		] },
		i18n: { t: (key: string) => key }, celebration: { play }, banner: { show: banner }, money: String,
		reels: { highlight, clearHighlight: vi.fn(), cellCenter: () => ({ x: 1, y: 1 }), x: 0, y: 0 },
		stage: { layout: { width: 1, height: 1 } },
	} as unknown as PresenterContext;
	return { ctx, sound, highlight, burst, play, duckMusic, playLayer, banner };
}

const positions = [{ reel: 0, row: 1 }];
// Deliberately oversized local winInfo: only amount-bearing running/final events can authorize a cue.
const info = { index: 0, type: 'winInfo', totalWin: 10_000, wins: [{ symbol: 'L1', kind: 1, win: 10_000, positions }] } as const;
const pressWinInfo = (ctx: PresenterContext) => winInfo({ ...info, wins: [{ ...info.wins[0] }] }, ctx);

describe('round win presentation', () => {
	it.each([40, 200])('shows %i hundredths without a celebration when total bet is 2x', async (amount) => {
		const { ctx, sound, highlight, burst, play } = presenter(2);
		await pressWinInfo(ctx);
		await tumbleWin({ index: 1, type: 'updateTumbleWin', amount }, ctx);
		await setWin({ index: 2, type: 'setWin', amount, winLevel: 0 }, ctx);
		await finalWin({ index: 3, type: 'finalWin', amount }, ctx);
		expect(highlight).toHaveBeenCalledWith(positions, false);
		expect(sound.mock.calls.flat()).toEqual(['counter_tick', 'round_result']);
		expect(burst).not.toHaveBeenCalled();
		expect(play).not.toHaveBeenCalled();
	});

	it('fires a single small win cue when the running book amount crosses total bet', async () => {
		const { ctx, sound, burst } = presenter(2);
		await pressWinInfo(ctx);
		await tumbleWin({ index: 1, type: 'updateTumbleWin', amount: 200 }, ctx);
		expect(sound.mock.calls.flat()).toEqual(['counter_tick']);
		await tumbleWin({ index: 2, type: 'updateTumbleWin', amount: 201 }, ctx);
		await setWin({ index: 3, type: 'setWin', amount: 300, winLevel: 0 }, ctx);
		await finalWin({ index: 4, type: 'finalWin', amount: 300 }, ctx);
		expect(sound.mock.calls.flat()).toEqual(['counter_tick', 'win_small']);
		expect(burst).toHaveBeenCalledTimes(1);
		expect(ctx.view.win).toBe(3_000_000);
	});

	it.each([[20, '10', 1000], [100, '50', 2000], [500, '250', 3000], [2000, '1000', 4000]])(
		'selects the %sx-total-book amount tier against a 2x total bet', async (multiple, id, durationMs) => {
			const { ctx, sound, play } = presenter(2);
			await setWin({ index: 0, type: 'setWin', amount: multiple * 100, winLevel: 0 }, ctx);
			expect(sound).toHaveBeenCalledWith('win_big');
			expect(play).toHaveBeenCalledOnce();
			const segments = play.mock.calls[0][0];
			expect(segments.at(-1).tier).toMatchObject({ id });
			expect(segments.at(-1).tier.durationMs).toBeGreaterThanOrEqual(durationMs);
			expect(segments[0].from).toBe(0);
		},
	);

	it('rolls one continuous ladder: every slice starts where the previous one ended', async () => {
		const { ctx, play } = presenter(2);
		await setWin({ index: 0, type: 'setWin', amount: 600 * 100, winLevel: 0 }, ctx);
		const segments: { tier: { id: string }; from: number; to: number }[] = play.mock.calls[0][0];
		expect(segments.map((s) => s.tier.id)).toEqual(['10', '50', '250']);
		expect(segments.map((s) => [s.from, s.to])).toEqual([[0, 100_000_000], [100_000_000, 500_000_000], [500_000_000, 600_000_000]]);
	});

	it('appends the max-win reveal only when the round pays the cap, even below the total-bet tiers', async () => {
		const bought = presenter(120);
		await setWin({ index: 0, type: 'setWin', amount: 1_000_000, winLevel: 0 }, bought.ctx);
		const ids = bought.play.mock.calls[0][0].map((s: { tier: { id: string } }) => s.tier.id);
		expect(ids).toEqual(['10', '50', 'max']);
		const last = bought.play.mock.calls[0][0].at(-1);
		expect(last.from).toBe(last.to);
		expect(last.tier.silenceMs).toBe(900);
		const under = presenter(1);
		await setWin({ index: 0, type: 'setWin', amount: 999_900, winLevel: 0 }, under.ctx);
		expect(under.play.mock.calls[0][0].map((s: { tier: { id: string } }) => s.tier.id)).toEqual(['10', '50', '250', '1000']);
	});

	it('ducks the music for a tier bed and leaves the cap banner to the max-win tier', async () => {
		const { ctx, duckMusic, banner } = presenter(1);
		await setWin({ index: 0, type: 'setWin', amount: 2000, winLevel: 0 }, ctx);
		expect(duckMusic).toHaveBeenCalledWith(0.32, 300);
		await wincap({ index: 1, type: 'wincap', amount: 1_000_000 }, ctx);
		expect(banner).not.toHaveBeenCalled();
	});
});
