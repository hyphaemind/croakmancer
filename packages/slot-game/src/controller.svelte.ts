/**
 * SlotController wires one game together: launch params -> transport -> GameSession/ReplaySession,
 * SlotStage + ReelSet + effects, sound, i18n (social layer), and the book player with the standard and
 * game-specific handlers. The HTML shell (SlotGame.svelte) renders `ui` and `view` and calls the actions.
 */
import { Assets, Container, Sprite, Texture } from 'pixi.js';
import { createRafClock } from 'studio-slot-animation';
import { SoundManager, createHowlerBackend, createSilentBackend, type SoundDefinition } from 'studio-slot-audio';
import {
	GameSession,
	ReplaySession,
	STANDARD_EVENT_GUARDS,
	createBookPlayer,
	createI18n,
	formatMoney,
	playWithResume,
	type BaseBookEvent,
	type BookEventHandlerMap,
	type I18n,
	type LaunchParams,
	type PlaybackRequest,
	type RgsTransport,
	type SessionState,
	type ReplayState,
} from 'studio-slot-core';
import { AmbientEmbers, Banner, ParticleLayer, ReelSet, SlotStage, SymbolTextureSet, WinCelebration, placeholderTexture, type Layout } from 'studio-slot-pixi';
import type { SlotGameConfig } from './config';
import type { PresentationState, PresenterContext } from './context';
import { STANDARD_HANDLERS } from './handlers';

export type Phase = 'loading' | 'ready' | 'fatal';

export interface ControllerOptions {
	config: SlotGameConfig;
	launch: LaunchParams;
	transport: RgsTransport | null;
	/** Production builds skip unknown events instead of throwing, and hide development badges. */
	production: boolean;
	/** Use a silent audio backend (Storybook, tests). */
	silent?: boolean;
	/** Opt into progressive audio: warm a small startup bank, then use round-specific cues. */
	audio?: { startup: readonly string[]; round?: (events: readonly BaseBookEvent[]) => readonly string[] };
	/** Asset URL prefix (relative, e.g. './'). */
	base?: string;
}

const PLACEHOLDER_COLORS = [0x8a5cf6, 0x3b82f6, 0x10b981, 0xf59e0b, 0xef4444, 0x14b8a6, 0xec4899, 0x84cc16];

export class SlotController {
	readonly config: SlotGameConfig;
	readonly launch: LaunchParams;
	readonly clock = createRafClock();
	readonly stage: SlotStage;
	ui = $state({
		phase: 'loading' as Phase,
		progress: 0,
		fatal: null as null | { title: string; message: string },
		layout: null as Layout | null,
		turbo: false,
		autoplayRemaining: 0,
		reelsMoving: false,
		usesPlaceholders: false,
		muted: false,
	});
	view = $state<PresentationState>({ win: 0, freeSpins: null, multiplier: 1, scene: 'base', message: null });
	session = $state<SessionState<BaseBookEvent> | null>(null);
	replay = $state<ReplayState<BaseBookEvent> | null>(null);
	i18n!: I18n;
	sound!: SoundManager<string>;
	private gameSession: GameSession | null = null;
	private replaySession: ReplaySession | null = null;
	private ctx!: PresenterContext;
	private player!: ReturnType<typeof createBookPlayer<BaseBookEvent, PresenterContext>>;
	private autoplayRun = 0;
	private messageTimer: ReturnType<typeof setTimeout> | null = null;

	constructor(private readonly options: ControllerOptions) {
		this.config = options.config;
		this.stage = new SlotStage(this.clock, this.config.layout);
		this.launch = options.launch;
	}

	private url(path: string) {
		return `${this.options.base ?? './'}${path.replace(/^\.?\//, '')}`;
	}

	money = (amount: number) => formatMoney(amount, this.session?.balance?.currency ?? this.launch.currency ?? 'USD');

	get jurisdiction() {
		return this.session?.jurisdiction;
	}

	// ------------------------------------------------------------------ loading
	async mount(host: HTMLElement) {
		try {
			this.i18n = createI18n(this.config.i18n, this.launch.lang, this.launch.social);
		} catch (err) {
			this.fail('Configuration error', String((err as Error).message));
			return;
		}
		const assets = this.config.assets;
		const step = (n: number) => (this.ui.progress = Math.min(1, n));
		await Promise.all(
			assets.fonts.map(async (f) => {
				try {
					const face = new FontFace(f.family, `url(${this.url(f.src)})`, { weight: f.weight ?? '400' });
					document.fonts.add(await face.load());
				} catch {
					/* a missing font falls back to the system stack */
				}
			}),
		);
		step(0.1);
		await this.stage.init(host);
		const renderer = this.stage.app.renderer;
		const load = async (src: string | undefined): Promise<Texture | null> => {
			if (!src) return null;
			try {
				return await Assets.load<Texture>(this.url(src));
			} catch {
				return null;
			}
		};
		const ids = this.config.game.symbols.map((s) => s.id);
		// Backgrounds are the largest textures (a 2560x1440 image decodes to ~14 MiB): load only the
		// current orientation up front and fetch the other one if the device rotates.
		const sceneAssets = Object.entries(assets.scenes).filter(([, a]) => !!a) as [string, { landscape: string; portrait?: string }][];
		const srcFor = (a: { landscape: string; portrait?: string }, o: 'landscape' | 'portrait') => (o === 'portrait' ? (a.portrait ?? a.landscape) : a.landscape);
		const orientation = this.stage.layout.orientation;
		const [sceneTextures, glow, symbolTextures, spark, ember, shard, frame] = await Promise.all([
			Promise.all(sceneAssets.map(([, a]) => load(srcFor(a, orientation)))),
			load(assets.particles.glow), Promise.all(ids.map((id) => load(assets.symbols[id]))),
			load(assets.particles.spark), load(assets.particles.ember), load(assets.particles.shard), load(assets.frame?.image),
		]);
		const textures = new SymbolTextureSet(this.config.symbolStyles, glow ?? Texture.WHITE, orientation === 'portrait');
		ids.forEach((id, i) => {
			const tex = symbolTextures[i];
			if (!tex) this.ui.usesPlaceholders = true;
			textures.add(id, tex ?? placeholderTexture(renderer, id, PLACEHOLDER_COLORS[i % PLACEHOLDER_COLORS.length]), renderer);
		});
		if (!sceneTextures[0]) this.ui.usesPlaceholders = true;
		step(0.7);

		const loaded = new Set<string>();
		sceneAssets.forEach(([name, a], i) => {
			const tex = sceneTextures[i];
			if (!tex && name !== 'base') return;
			const key = orientation === 'portrait' && a.portrait ? 'portrait' : 'landscape';
			this.stage.addScene(name, { [key]: tex ?? Texture.EMPTY });
			loaded.add(`${name}:${srcFor(a, orientation)}`);
		});
		this.stage.onLayout((layout) => {
			for (const [name, a] of sceneAssets) {
				const src = srcFor(a, layout.orientation);
				if (loaded.has(`${name}:${src}`)) continue;
				loaded.add(`${name}:${src}`);
				const key = layout.orientation === 'portrait' && a.portrait ? 'portrait' : 'landscape';
				void load(src).then((tex) => tex && this.stage.updateScene(name, { [key]: tex }));
			}
		});
		const particleTextures = [spark, ember, shard].filter(Boolean) as Texture[];
		const embers = new AmbientEmbers(particleTextures.length ? particleTextures : [Texture.WHITE], this.config.ember.tints, this.stage.app.ticker);
		this.stage.ambientLayer.addChild(embers);

		const { cell } = this.config;
		const { reels: reelCount, rows } = this.config.game.board;
		const reels = new ReelSet(textures, { reels: reelCount, rows: rows[0], cellWidth: cell.width, cellHeight: cell.height, gap: cell.gap, padding: true, filler: this.config.filler }, this.clock, this.stage.app.ticker);
		const boardOverlay = new Container();
		if (frame && assets.frame) {
			const f = new Sprite(frame);
			const sx = assets.frame.inner.width / reels.boardWidth;
			const sy = assets.frame.inner.height / reels.boardHeight;
			reels.scale.set(Math.min(sx, sy));
			reels.position.set(assets.frame.inner.x + (assets.frame.inner.width - reels.boardWidth * reels.scale.x) / 2, assets.frame.inner.y + (assets.frame.inner.height - reels.boardHeight * reels.scale.y) / 2);
			this.stage.boardRoot.addChild(reels, f, boardOverlay);
			this.stage.setBoardSize(assets.frame.width, assets.frame.height);
		} else {
			this.stage.boardRoot.addChild(reels, boardOverlay);
			this.stage.setBoardSize(reels.boardWidth, reels.boardHeight);
		}
		const particles = new ParticleLayer({ textures: particleTextures.length ? particleTextures : [Texture.WHITE], tints: this.config.ember.tints, max: 420 }, this.stage.app.ticker);
		this.stage.effectsLayer.addChild(particles);
		const celebration = new WinCelebration(this.clock, particles, this.config.text.title, this.config.text.amount);
		const banner = new Banner(this.clock, this.config.text.heading, this.config.text.detail, this.config.text.hint);
		this.stage.overlayLayer.addChild(celebration, banner);
		this.stage.onLayout((layout) => {
			this.ui.layout = layout;
			celebration.resize(layout.width, layout.height);
			banner.resize(layout.width, layout.height);
			embers.area = { width: layout.width, height: layout.height };
		});
		step(0.8);

		const backend = this.options.silent ? createSilentBackend() : await createHowlerBackend().catch(() => createSilentBackend());
		const sounds = Object.fromEntries(
			Object.entries(this.config.sounds).map(([k, v]) => [k, { ...(v as SoundDefinition), src: (v as SoundDefinition).src.map((s) => s.startsWith('data:audio/') ? s : this.url(s)) }]),
		) as Record<string, SoundDefinition>;
		const audio = this.options.audio;
		this.sound = new SoundManager(backend, sounds, undefined, { lazy: Boolean(audio) });
		this.sound.subscribe((s) => (this.ui.muted = s.muted));
		if (audio) void this.sound.warm(audio.startup);
		else await this.sound.loadAll().catch(() => undefined);
		step(0.95);

		this.ctx = {
			config: this.config, stage: this.stage, reels, board: boardOverlay, particles, celebration, banner, clock: this.clock,
			sound: this.sound, i18n: this.i18n, money: this.money, view: this.view, bet: 0, cost: 1, turbo: false, instant: false,
		};
		this.config.decorate?.(this.ctx);
		this.player = createBookPlayer<BaseBookEvent, PresenterContext>(
			{ ...STANDARD_HANDLERS, ...(this.config.handlers ?? {}) } as unknown as BookEventHandlerMap<BaseBookEvent, PresenterContext>,
			{ guards: { ...STANDARD_EVENT_GUARDS, ...(this.config.guards ?? {}) }, unknownEvents: this.options.production ? 'skip' : 'throw' },
		);
		reels.setBoard(Array.from({ length: reelCount }, (_, r) => Array.from({ length: rows[0] + 2 }, (_, i) => ({ name: this.config.filler[(r * 3 + i) % this.config.filler.length] }))));
		step(1);
		await this.start();
	}

	private fail(title: string, message: string) {
		this.ui.fatal = { title, message };
		this.ui.phase = 'fatal';
	}

	private async start() {
		const transport = this.options.transport;
		if (!transport) {
			this.fail(this.i18n.t('connectionErrorTitle'), this.i18n.t('connectionErrorMessage'));
			return;
		}
		if (this.launch.mode === 'replay' && this.launch.replay) {
			this.replaySession = new ReplaySession(transport, this.launch.replay, (events) => this.playReplay(events), (s) => (this.replay = { ...s }));
			this.replay = { ...this.replaySession.state };
			this.ui.phase = 'ready';
			await this.replaySession.load();
			return;
		}
		this.gameSession = new GameSession(transport, {
			game: this.config.game,
			language: this.launch.lang,
			playBook: (req) => this.playRound(req),
			onChange: (s) => (this.session = { ...s }),
		});
		this.session = { ...this.gameSession.state };
		this.ui.phase = 'ready';
		this.sound.playMusic('music_base');
		await this.gameSession.start();
		if (this.gameSession.state.status === 'error' && this.gameSession.state.error?.kind === 'auth_failed') {
			this.fail(this.i18n.t('connectionErrorTitle'), this.i18n.t('authErrorMessage'));
		}
	}

	// ------------------------------------------------------------------ playback
	private async runEvents(events: BaseBookEvent[], resumeFrom: number, onProgress?: (i: number, e: BaseBookEvent) => Promise<void>) {
		const audio = this.options.audio?.round?.(events);
		if (audio?.length) void this.sound.warm(audio);
		this.ctx.winCueShown = false;
		this.view.roundBet = this.ctx.bet * this.ctx.cost;
		let next = 0;
		this.ctx.upcoming = function* () {
			for (let i = next; i < events.length; i++) yield events[i];
		};
		try {
			await playWithResume(
				events,
				resumeFrom,
				async (event) => {
					next++;
					if (this.ctx.presentationSignal?.aborted) return;
					if (event.type !== 'reveal' || this.ctx.instant) return this.player.playEvent(event, this.ctx);
					this.ui.reelsMoving = true;
					try { await this.player.playEvent(event, this.ctx); }
					finally { this.ui.reelsMoving = false; }
				},
				(instant) => {
					this.ctx.instant = instant;
					this.clock.instant = instant;
				},
				onProgress,
			);
		} finally {
			this.ctx.upcoming = undefined;
		}
	}

	private async playRound(req: PlaybackRequest<BaseBookEvent>) {
		this.ctx.bet = req.round.amount ?? this.gameSession?.betAmount ?? 0;
		this.ctx.cost = this.gameSession?.modeCost(req.round.mode) ?? 1;
		this.ctx.turbo = this.ui.turbo;
		this.clock.speed = this.ui.turbo ? 2.2 : 1;
		this.sound.rate = 1;
		this.view.win = 0;
		await this.runEvents(req.events, req.resumeFrom, req.onProgress);
	}

	private async playReplay(events: BaseBookEvent[]) {
		this.ctx.bet = this.launch.replay?.amount ?? 1_000_000;
		this.ctx.cost = this.replay?.costMultiplier ?? 1;
		this.view.win = 0;
		this.view.freeSpins = null;
		await this.runEvents(events, 0);
	}

	// ------------------------------------------------------------------ actions
	get canBet() {
		return Boolean(this.session && this.session.status === 'ready' && !this.gameSession?.isBusy);
	}

	toast(message: string, ms = 2600) {
		this.view.message = message;
		if (this.messageTimer) clearTimeout(this.messageTimer);
		this.messageTimer = setTimeout(() => (this.view.message = null), ms);
	}

	/** Spin button: start a round, or slam-stop the reels of the current one. */
	async spin(mode = 'base') {
		const s = this.gameSession;
		if (!s) return;
		if (s.isBusy) {
			if (this.ui.reelsMoving && !s.state.jurisdiction.disabledSlamstop) this.ctx.reels.slamStop();
			return;
		}
		if (!s.canAfford(mode)) {
			this.toast(this.i18n.t('insufficientBalance'));
			this.ui.autoplayRemaining = 0;
			return false;
		}
		this.sound.play('button');
		this.ctx.reels.clearHighlight();
		this.ui.reelsMoving = true;
		if (!this.config.deferSpinUntilReveal && !this.config.reduceMotion?.()) {
			this.ctx.reels.spinAll();
			this.sound.play('spin_start');
		}
		let ok: boolean;
		try { ok = await s.bet(mode); }
		finally { this.ui.reelsMoving = false; }
		if (!ok) {
			if (this.ctx.reels.spinning) await this.ctx.reels.stopAll(this.lastBoard());
			const err = s.state.error;
			if (err) this.toast(this.i18n.t(`error_${err.kind}`));
			this.ui.autoplayRemaining = 0;
		}
		return ok;
	}

	private lastBoard() {
		return this.ctx.reels.visibleSymbols().map((col) => [{ name: col[0] }, ...col.map((name) => ({ name })), { name: col[col.length - 1] }]);
	}

	async autoplay(count: number) {
		if (!this.canBet || this.ui.autoplayRemaining > 0 || !Number.isSafeInteger(count) || count < 1) return;
		const run = ++this.autoplayRun;
		let remaining = count;
		this.ui.autoplayRemaining = remaining;
		try {
			while (run === this.autoplayRun && remaining > 0) {
				remaining -= 1;
				this.ui.autoplayRemaining = remaining;
				const ok = await this.spin('base');
				if (run !== this.autoplayRun || !ok || this.session?.status !== 'ready') break;
				if (remaining > 0) await new Promise((r) => setTimeout(r, this.ui.turbo ? 150 : 400));
			}
		} finally {
			if (run === this.autoplayRun) this.ui.autoplayRemaining = 0;
		}
	}
	stopAutoplay() {
		++this.autoplayRun;
		this.ui.autoplayRemaining = 0;
	}

	stepBet(direction: 1 | -1) {
		this.gameSession?.stepBet(direction);
		this.sound.play('button');
	}
	setBetLevel(index: number) {
		this.gameSession?.setBetLevel(index);
	}
	toggleTurbo() {
		this.ui.turbo = !this.ui.turbo;
	}
	toggleSound() {
		this.sound.toggleMuted();
	}
	async retrySettle() {
		await this.gameSession?.settle();
	}
	modeCost(mode: string) {
		return this.gameSession?.modeCost(mode) ?? this.config.game.betModes[mode]?.cost ?? 1;
	}
	totalCost(mode: string) {
		return this.gameSession?.totalCost(mode) ?? 0;
	}
	get betLevels() {
		return this.gameSession?.betLevels ?? [];
	}
	get betAmount() {
		return this.gameSession?.betAmount ?? 0;
	}
	isModeAvailable(mode: string) {
		return this.gameSession?.isModeAvailable(mode) ?? false;
	}
	async playReplayRound() {
		await this.replaySession?.play();
	}
	get replayCosts() {
		// Derived from the reactive `replay` snapshot (the ReplaySession object itself is not reactive).
		const r = this.replay;
		if (!r || r.baseAmount === null) return { realCost: null, payout: null };
		return { realCost: Math.round(r.baseAmount * r.costMultiplier), payout: Math.round(r.baseAmount * r.payoutMultiplier) };
	}

	/** Storybook/tests: present a book directly (no RGS), e.g. single events or full fixture rounds. */
	async present(events: BaseBookEvent[], bet = 1_000_000, cost = 1, signal?: AbortSignal) {
		this.ctx.bet = bet;
		this.ctx.cost = cost;
		this.view.win = 0;
		this.ctx.presentationSignal = signal;
		try { await this.runEvents(events, 0); }
		finally { this.ctx.presentationSignal = undefined; }
	}

	/** Storybook: apply events before `index` instantly, then animate only event `index`. */
	async presentEvent(events: BaseBookEvent[], index: number, bet = 1_000_000, cost = 1) {
		if (index < 0) throw new Error('event not found in this book');
		this.ctx.bet = bet;
		this.ctx.cost = cost;
		this.view.win = 0;
		await this.runEvents(events.slice(0, index + 1), index);
	}

	destroy() {
		this.stopAutoplay();
		this.sound?.stopMusic(0);
		this.stage.destroy();
	}
}
