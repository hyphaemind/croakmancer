import { describe, expect, it, vi } from 'vitest';
import type { Book } from 'studio-slot-core';
import { playGuidedBook } from '../src/game/guided';

const book = { events: ['reveal', 'freeSpinTrigger', 'hexHourStart', 'updateFreeSpin', 'spellCast', 'tumbleBoard', 'setTotalWin', 'updateFreeSpin', 'finalWin'].map((type, index) => ({ type, index })) } as Book;

describe('guided playback', () => {
	it('plays the exact recorded opening and first whole bonus spin, then restores', async () => {
		const order: string[] = [];
		const load = vi.fn(async () => { order.push('load'); return book; });
		const present = vi.fn(async () => { order.push('present'); });
		const restore = vi.fn(async () => { order.push('restore'); });
		expect(load).not.toHaveBeenCalled();
		const signal = new AbortController().signal;
		await expect(playGuidedBook(load, present, () => restore, signal)).resolves.toBe('complete');
		expect(present).toHaveBeenCalledWith(book.events.slice(0, 7), signal);
		expect(book.events).toHaveLength(9);
		expect(order).toEqual(['load', 'present', 'restore']);
	});

	it('restores if playback fails, but leaves the board alone if loading fails', async () => {
		const broken = async () => { throw new Error('unavailable'); };
		const restore = vi.fn(async () => {});
		const snapshot = vi.fn(() => restore);
		await expect(playGuidedBook(broken, vi.fn(), snapshot)).rejects.toThrow('unavailable');
		expect(snapshot).not.toHaveBeenCalled();
		await expect(playGuidedBook(async () => book, broken, snapshot)).rejects.toThrow('unavailable');
		expect(restore).toHaveBeenCalledOnce();
	});
	it('cancels unstarted playback without taking a board snapshot', async () => {
		const abort = new AbortController();
		const snapshot = vi.fn();
		await expect(playGuidedBook(async () => { abort.abort(); return book; }, vi.fn(), snapshot, abort.signal)).resolves.toBe('exited');
		expect(snapshot).not.toHaveBeenCalled();
	});
	it('restores once after an exit during playback', async () => {
		const abort = new AbortController();
		const restore = vi.fn(async () => {});
		await expect(playGuidedBook(async () => book, async () => { abort.abort(); }, () => restore, abort.signal)).resolves.toBe('exited');
		expect(restore).toHaveBeenCalledOnce();
	});
});
