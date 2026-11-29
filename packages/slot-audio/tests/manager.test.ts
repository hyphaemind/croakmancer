import { describe, expect, it } from 'vitest';
import { SoundManager, createSilentBackend } from '../src';

const memory = () => {
	const data: Record<string, string> = {};
	return { getItem: (k: string) => data[k] ?? null, setItem: (k: string, v: string) => void (data[k] = v), data };
};

describe('SoundManager', () => {
	const sounds = {
		click: { src: ['a.mp3'], channel: 'sfx' as const },
		theme: { src: ['m.mp3'], channel: 'music' as const, loop: true },
	};
	it('plays loaded sounds with channel volumes and persists mute', async () => {
		const log: string[] = [];
		const storage = memory();
		const m = new SoundManager(createSilentBackend(log), sounds, storage);
		await m.loadAll();
		m.play('click');
		expect(log).toContain('play:click:0.90');
		m.toggleMuted();
		expect(JSON.parse(storage.data['studio.sound']).muted).toBe(true);
		const again = new SoundManager(createSilentBackend(log), sounds, storage);
		expect(again.settings.muted).toBe(true);
	});
	it('does not restart the current music and ignores unloaded sounds', async () => {
		const log: string[] = [];
		const m = new SoundManager(createSilentBackend(log), sounds, memory());
		expect(m.play('click')).toBeNull();
		await m.loadAll();
		m.playMusic('theme');
		m.playMusic('theme');
		expect(log.filter((l) => l.startsWith('play:theme'))).toHaveLength(1);
		expect(m.currentMusic).toBe('theme');
	});
	it('shares a pending preload and retries an audio failure', async () => {
		const log: string[] = [];
		const silent = createSilentBackend(log);
		let attempts = 0;
		const backend = { ...silent, async load(name: keyof typeof sounds) {
			await silent.load(name, sounds[name]);
			if (++attempts === 1) throw new Error('offline');
		} };
		const m = new SoundManager(backend, sounds, memory());
		await expect(Promise.allSettled([m.load('click'), m.load('click')])).resolves.toMatchObject([{ status: 'rejected' }, { status: 'rejected' }]);
		await m.load('click');
		m.play('click');
		expect(log).toEqual(['muted:false', 'load:click', 'load:click', 'play:click:0.90']);
	});
	it('does not start a late loop after an explicit stop', async () => {
		const pending = new Map<string, () => void>();
		const backend = { ...createSilentBackend(), load: (name: string) => new Promise<void>((resolve) => pending.set(name, resolve)) };
		const m = new SoundManager(backend, sounds, memory(), { lazy: true });
		m.playMusic('theme');
		const loading = m.load('theme');
		await Promise.resolve();
		m.stopMusic();
		pending.get('theme')!();
		await loading;
		await Promise.resolve();
		expect(m.currentMusic).toBeNull();
		m.playMusic('theme');
		expect(m.currentMusic).toBe('theme');
	});
	it('ducks the main music under a layer bed and restores it', async () => {
		const log: string[] = [];
		const m = new SoundManager(createSilentBackend(log), { ...sounds, bed: { src: ['b.mp3'], channel: 'music' as const, loop: true } }, memory());
		await m.loadAll();
		m.playMusic('theme');
		m.duckMusic(0.5, 100);
		expect(log).toContain('fade:theme:0.60>0.30');
		m.playLayer('bed');
		m.playLayer('bed');
		expect(log.filter((l) => l.startsWith('play:bed'))).toHaveLength(1);
		expect(m.currentLayer).toBe('bed');
		expect(m.currentMusic).toBe('theme');
		m.stopLayer(10);
		m.unduckMusic(10);
		expect(log).toContain('fade:theme:0.30>0.60');
		expect(m.musicDuck).toBe(1);
		expect(m.currentLayer).toBeNull();
	});
	it('starts a synced loop at the previous loop position', async () => {
		const log: string[] = [];
		const silent = createSilentBackend(log);
		const backend = {
			...silent,
			play: (n: string, v: number, l: boolean, r: number, o?: number) => ({ ...silent.play(n, v, l, r, o)!, position: () => 50 }),
			duration: () => 30,
		};
		const m = new SoundManager(backend, { ...sounds, stage: { src: ['s.mp3'], channel: 'music' as const, loop: true } }, memory());
		await m.loadAll();
		m.playMusic('theme');
		m.playMusic('stage', 400, { sync: true });
		expect(log).toContain('play:stage:0.60@20.00');
	});
});
