/**
 * Sound manager with two channels (music, sfx), mute persistence and a backend abstraction so the
 * logic is testable without audio hardware. The browser backend uses howler (also used by the web-sdk's
 * utils-sound). Sounds are local static files listed in the game's asset manifest (no external URLs).
 */
export type Channel = 'music' | 'sfx';

export interface SoundDefinition {
	src: string[]; // e.g. ['assets/audio/win_big.webm', 'assets/audio/win_big.mp3']
	channel: Channel;
	volume?: number;
	loop?: boolean;
}

export interface SoundHandle {
	stop(): void;
	fade(from: number, to: number, ms: number): void;
	setVolume(v: number): void;
	/** Playback position in seconds (optional: backends without it never position-sync crossfades). */
	position?(): number;
}

export interface AudioBackend {
	load(name: string, def: SoundDefinition): Promise<void>;
	/** `offset` (seconds) starts the sound part-way in; backends may ignore it. */
	play(name: string, volume: number, loop: boolean, rate: number, offset?: number): SoundHandle | null;
	setMuted(muted: boolean): void;
	/** Length of a loaded sound in seconds (optional). */
	duration?(name: string): number;
}

/** Options for music changes. `sync` starts the new loop at the old loop's position (same-tempo stage layers). */
export interface MusicOptions {
	sync?: boolean;
}

export interface SoundSettings {
	muted: boolean;
	musicVolume: number;
	sfxVolume: number;
}

const STORAGE_KEY = 'studio.sound';

export class SoundManager<TName extends string = string> {
	settings: SoundSettings;
	private music: { name: TName; handle: SoundHandle } | null = null;
	/** A second music loop played over the (usually ducked) main music, e.g. a big-win roll-up bed. */
	private layer: { name: TName; handle: SoundHandle } | null = null;
	/** Gain applied to the main music by duckMusic (1 = not ducked). */
	private duck = 1;
	private listeners = new Set<(s: SoundSettings) => void>();
	private loaded = new Set<string>();
	private loading = new Map<TName, Promise<void>>();
	private musicRequest = 0;
	private layerRequest = 0;
	rate = 1;

	constructor(
		private readonly backend: AudioBackend,
		private readonly sounds: Record<TName, SoundDefinition>,
		private readonly storage: Pick<Storage, 'getItem' | 'setItem'> | null = typeof localStorage === 'undefined' ? null : localStorage,
		private readonly options: { lazy?: boolean } = {},
	) {
		let stored: Partial<SoundSettings> = {};
		try {
			stored = JSON.parse(this.storage?.getItem(STORAGE_KEY) ?? '{}');
		} catch {
			stored = {};
		}
		this.settings = { muted: false, musicVolume: 0.6, sfxVolume: 0.9, ...stored };
		this.backend.setMuted(this.settings.muted);
	}

	load(name: TName): Promise<void> {
		if (!Object.hasOwn(this.sounds, name) || this.loaded.has(name)) return Promise.resolve();
		const pending = this.loading.get(name);
		if (pending) return pending;
		const load = Promise.resolve().then(() => this.backend.load(name, this.sounds[name])).then(() => {
			this.loaded.add(name);
		}).finally(() => this.loading.delete(name));
		this.loading.set(name, load);
		return load;
	}

	/** Best-effort ordered preload. A failed cue must not stop the rest of the bank. */
	async warm(names: readonly TName[]) {
		let next = 0;
		const worker = async () => {
			while (next < names.length) await this.load(names[next++]).catch(() => undefined);
		};
		await Promise.all([worker(), worker(), worker()]);
	}

	async loadAll(onProgress?: (done: number, total: number) => void) {
		const names = Object.keys(this.sounds) as TName[];
		let done = 0;
		await Promise.all(
			names.map(async (n) => {
				try {
					await this.load(n);
				} finally {
					onProgress?.(++done, names.length);
				}
			}),
		);
	}

	subscribe(fn: (s: SoundSettings) => void) {
		this.listeners.add(fn);
		fn(this.settings);
		return () => this.listeners.delete(fn);
	}

	private save() {
		this.storage?.setItem(STORAGE_KEY, JSON.stringify(this.settings));
		for (const l of this.listeners) l(this.settings);
	}

	setMuted(muted: boolean) {
		this.settings = { ...this.settings, muted };
		this.backend.setMuted(muted);
		this.save();
	}
	toggleMuted() {
		this.setMuted(!this.settings.muted);
	}
	setVolume(channel: Channel, value: number) {
		const v = Math.max(0, Math.min(1, value));
		this.settings = { ...this.settings, [channel === 'music' ? 'musicVolume' : 'sfxVolume']: v };
		if (channel === 'music') {
			this.music?.handle.setVolume(v * this.duck * (this.sounds[this.music.name].volume ?? 1));
			this.layer?.handle.setVolume(v * (this.sounds[this.layer.name].volume ?? 1));
		}
		this.save();
	}

	play(name: TName, offset?: number): SoundHandle | null {
		const def = this.sounds[name];
		if (!def || !this.loaded.has(name)) {
			// A one-shot arriving late would be out of sync with its animation. Warm it for next time.
			if (def && this.options.lazy) void this.load(name).catch(() => undefined);
			return null;
		}
		const vol = (def.volume ?? 1) * (def.channel === 'music' ? this.settings.musicVolume : this.settings.sfxVolume);
		return this.backend.play(name, vol, def.loop ?? false, def.channel === 'sfx' ? this.rate : 1, offset);
	}

	private level(name: TName, gain = 1) {
		return (this.sounds[name].volume ?? 1) * this.settings.musicVolume * gain;
	}

	/** Where a new loop should start so it continues the bar position of `from` (null: from the top). */
	private syncOffset(from: { handle: SoundHandle } | null, to: TName): number | undefined {
		const at = from?.handle.position?.();
		const length = this.backend.duration?.(to);
		return at !== undefined && length ? at % length : undefined;
	}

	private fadeOut(slot: { handle: SoundHandle } | null, from: number, fadeMs: number) {
		if (!slot) return;
		slot.handle.fade(from, 0, fadeMs);
		setTimeout(() => slot.handle.stop(), fadeMs + 50);
	}

	/** Crossfade to a music loop (no-op when it is already playing). */
	playMusic(name: TName, fadeMs = 800, options: MusicOptions = {}) {
		const request = ++this.musicRequest;
		if (this.music?.name === name) return;
		if (this.options.lazy && Object.hasOwn(this.sounds, name) && !this.loaded.has(name)) {
			void this.load(name).then(() => {
				if (this.musicRequest === request) this.playMusic(name, fadeMs, options);
			}).catch(() => undefined);
			return;
		}
		const previous = this.music;
		const previousLevel = previous ? this.level(previous.name, this.duck) : 0;
		const handle = this.play(name, options.sync ? this.syncOffset(previous, name) : undefined);
		if (handle) {
			handle.fade(0, this.level(name, this.duck), fadeMs);
			this.music = { name, handle };
		} else this.music = null;
		this.fadeOut(previous, previousLevel, fadeMs);
	}

	stopMusic(fadeMs = 400) {
		this.musicRequest++;
		const current = this.music;
		this.music = null;
		if (current) this.fadeOut(current, this.level(current.name, this.duck), fadeMs);
	}

	/** Lower the main music to `gain` (0..1; 0.32 is about -10 dB, 0 is silence) over `fadeMs`. */
	duckMusic(gain: number, fadeMs = 300) {
		const g = Math.max(0, Math.min(1, gain));
		if (this.music) this.music.handle.fade(this.level(this.music.name, this.duck), this.level(this.music.name, g), fadeMs);
		this.duck = g;
	}

	/** Bring the main music back to full level. */
	unduckMusic(fadeMs = 450) {
		this.duckMusic(1, fadeMs);
	}

	/** Start or crossfade the layer loop over the main music; layer changes keep the bar position. */
	playLayer(name: TName, fadeMs = 250) {
		const request = ++this.layerRequest;
		if (this.layer?.name === name) return;
		if (this.options.lazy && Object.hasOwn(this.sounds, name) && !this.loaded.has(name)) {
			void this.load(name).then(() => {
				if (this.layerRequest === request) this.playLayer(name, fadeMs);
			}).catch(() => undefined);
			return;
		}
		const previous = this.layer;
		const handle = this.play(name, this.syncOffset(previous, name));
		if (handle) {
			handle.fade(0, this.level(name), fadeMs);
			this.layer = { name, handle };
		} else this.layer = null;
		this.fadeOut(previous, previous ? this.level(previous.name) : 0, fadeMs);
	}

	stopLayer(fadeMs = 400) {
		this.layerRequest++;
		const current = this.layer;
		this.layer = null;
		if (current) this.fadeOut(current, this.level(current.name), fadeMs);
	}

	get currentMusic(): TName | null {
		return this.music?.name ?? null;
	}

	get currentLayer(): TName | null {
		return this.layer?.name ?? null;
	}

	get musicDuck(): number {
		return this.duck;
	}
}

/** howler-based backend (browser only). */
export async function createHowlerBackend(): Promise<AudioBackend> {
	const { Howl, Howler } = await import('howler');
	const howls = new Map<string, InstanceType<typeof Howl>>();
	return {
		load(name, def) {
			return new Promise((resolve, reject) => {
				const howl = new Howl({ src: def.src, preload: false, html5: false, loop: def.loop ?? false });
				const fail = (err: unknown) => {
					clearTimeout(timer);
					howls.delete(name);
					howl.unload();
					reject(new Error(`audio ${name}: ${String(err)}`));
				};
				const timer = setTimeout(() => fail('load timed out'), 15_000);
				howl.once('load', () => { clearTimeout(timer); resolve(); });
				howl.once('loaderror', (_id, err) => fail(err));
				howls.set(name, howl);
				howl.load();
			});
		},
		play(name, volume, loop, rate, offset) {
			const howl = howls.get(name);
			if (!howl) return null;
			const id = howl.play();
			howl.volume(volume, id);
			howl.loop(loop, id);
			howl.rate(rate, id);
			if (offset !== undefined && offset > 0) howl.seek(offset, id);
			return {
				stop: () => howl.stop(id),
				fade: (from, to, ms) => howl.fade(from, to, ms, id),
				setVolume: (v) => howl.volume(v, id),
				position: () => {
					const at = howl.seek(id);
					return typeof at === 'number' ? at : 0;
				},
			};
		},
		duration(name) {
			return howls.get(name)?.duration() ?? 0;
		},
		setMuted(muted) {
			Howler.mute(muted);
		},
	};
}

/** Silent backend: Storybook (when sound is off), tests and environments without audio. */
export function createSilentBackend(log: string[] = []): AudioBackend {
	return {
		async load(name) {
			log.push(`load:${name}`);
		},
		play(name, volume, _loop, _rate, offset) {
			log.push(`play:${name}:${volume.toFixed(2)}${offset ? `@${offset.toFixed(2)}` : ''}`);
			return {
				stop: () => log.push(`stop:${name}`),
				fade: (from, to) => log.push(`fade:${name}:${from.toFixed(2)}>${to.toFixed(2)}`),
				setVolume: () => {},
			};
		},
		setMuted(m) {
			log.push(`muted:${m}`);
		},
	};
}
