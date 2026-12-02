import { afterEach, expect, it, vi } from 'vitest';
import { createDemo } from '../src/game/demo';

const book = (id: number) => ({ id, payoutMultiplier: 0, events: [{ index: 0, type: `round${id}` }] });
const json = (value: unknown) => new Response(JSON.stringify(value));

afterEach(() => {
	vi.unstubAllGlobals();
	vi.resetModules();
});

it('recovers a failed startup and loads only the requested books without advancing a failed round', async () => {
	const fetch = vi.fn()
		.mockResolvedValueOnce(new Response('', { status: 503 }))
		.mockResolvedValueOnce(json({ modeCosts: { base: 1, ante: 1.25 }, base: [book(1)], counts: { base: 2, ante: 1 } }))
		.mockResolvedValueOnce(json({
			base: { prefix: 1, size: 16, ids: [1, 2] },
			ante: { prefix: 0, size: 16, ids: [3] },
		}))
		.mockRejectedValueOnce(new TypeError('offline'))
		.mockResolvedValueOnce(json([book(2)]))
		.mockResolvedValueOnce(json([book(3)]));
	vi.stubGlobal('fetch', fetch);
	await expect(createDemo('?sessionID=ignored&rgs_url=ignored')).rejects.toThrow(/503/);
	const { transport } = await createDemo('');
	expect((await transport.authenticate()).config.gameModes).toEqual([{ mode: 'base', costMultiplier: 1 }, { mode: 'ante', costMultiplier: 1.25 }]);
	const play = (mode: string) => transport.play(100_000, mode);
	expect((await play('base')).round.state).toEqual(book(1).events);
	expect(fetch).toHaveBeenCalledTimes(2);
	await expect(play('base')).rejects.toMatchObject({ code: 'NETWORK' });
	expect((await transport.balance()).balance.amount).toBe(999_900_000);
	expect((await play('base')).round).toMatchObject({ betID: 2, state: book(2).events });
	expect((await play('base')).round.state).toEqual(book(1).events);
	expect((await play('ante'))).toMatchObject({ balance: { amount: 999_575_000 }, round: { state: book(3).events } });
	expect(fetch.mock.calls.map(([url]) => url)).toEqual([
		'./demo/start.json', './demo/start.json', './demo-rounds/index.json',
		'./demo-rounds/base-0.json', './demo-rounds/base-0.json', './demo-rounds/ante-0.json',
	]);
});

it('loads and caches the guided book on demand with low priority', async () => {
	const fetch = vi.fn().mockImplementation(() => Promise.resolve(json(book(9))));
	vi.stubGlobal('fetch', fetch);
	const demo = await import('../src/game/demo');
	expect(fetch).not.toHaveBeenCalled();
	await expect(Promise.all([demo.loadGuidedBook(), demo.loadGuidedBook()])).resolves.toEqual([book(9), book(9)]);
	expect(fetch).toHaveBeenCalledExactlyOnceWith('./demo/guided.json', expect.objectContaining({ priority: 'low' }));
});
