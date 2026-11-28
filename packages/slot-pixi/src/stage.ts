/**
 * SlotStage: the PixiJS application shell shared by every game.
 *
 * Layers (back to front): background (cover-fit, crossfade between scenes) -> ambient effects -> board
 * root (frame + reels + game-specific overlays, fitted into the layout's board rectangle) -> win effects
 * -> full-screen overlays. The HTML UI (studio-slot-ui) sits above the canvas.
 */
import { Application, Container, Sprite, Texture, type ApplicationOptions } from 'pixi.js';
import { tween, type Clock } from 'studio-slot-animation';
import { computeLayout, coverScale, fitScale, type Layout } from './layout';

/** Background textures of a scene. Either may be missing while it loads; the other is cover-fitted. */
export interface StageScene {
	landscape?: Texture;
	portrait?: Texture;
}

export class SlotStage {
	readonly app = new Application();
	readonly backgroundLayer = new Container();
	readonly ambientLayer = new Container();
	readonly boardRoot = new Container();
	readonly effectsLayer = new Container();
	readonly overlayLayer = new Container();
	layout: Layout;
	private scenes = new Map<string, StageScene>();
	private backgrounds = new Map<string, Sprite>();
	private currentScene = '';
	private boardSize = { width: 1, height: 1 };
	private resizeObserver: ResizeObserver | null = null;
	private listeners = new Set<(l: Layout) => void>();

	constructor(private readonly clock: Clock, private readonly resolveLayout = computeLayout) {
		this.layout = resolveLayout({ width: 1280, height: 720 });
	}

	async init(host: HTMLElement, options: Partial<ApplicationOptions> = {}) {
		await this.app.init({
			background: 0x000000,
			antialias: true,
			autoDensity: true,
			resolution: Math.min(window.devicePixelRatio || 1, 2),
			resizeTo: host,
			powerPreference: 'high-performance',
			...options,
		});
		host.appendChild(this.app.canvas);
		this.app.canvas.style.display = 'block';
		this.app.canvas.style.touchAction = 'none';
		this.app.stage.addChild(this.backgroundLayer, this.ambientLayer, this.boardRoot, this.effectsLayer, this.overlayLayer);
		this.resizeObserver = new ResizeObserver(() => this.relayout(host.clientWidth, host.clientHeight));
		this.resizeObserver.observe(host);
		this.relayout(host.clientWidth, host.clientHeight);
	}

	onLayout(fn: (l: Layout) => void) {
		this.listeners.add(fn);
		fn(this.layout);
		return () => this.listeners.delete(fn);
	}

	addScene(name: string, scene: StageScene) {
		this.scenes.set(name, { ...scene });
		const sprite = new Sprite(scene.landscape ?? scene.portrait ?? Texture.EMPTY);
		sprite.anchor.set(0.5);
		sprite.alpha = this.backgrounds.size === 0 ? 1 : 0;
		this.backgrounds.set(name, sprite);
		this.backgroundLayer.addChild(sprite);
		if (!this.currentScene) this.currentScene = name;
		this.fitBackgrounds();
	}

	/** Add a texture that finished loading later (e.g. the other orientation after a rotation). */
	updateScene(name: string, patch: StageScene) {
		const scene = this.scenes.get(name);
		if (!scene) return;
		Object.assign(scene, patch);
		this.fitBackgrounds();
	}

	async showScene(name: string, ms = 700) {
		if (name === this.currentScene || !this.backgrounds.has(name)) return;
		const from = this.backgrounds.get(this.currentScene);
		const to = this.backgrounds.get(name)!;
		this.currentScene = name;
		this.backgroundLayer.setChildIndex(to, this.backgroundLayer.children.length - 1);
		await Promise.all([tween(this.clock, to, { alpha: 1 }, { duration: ms }), from ? tween(this.clock, from, { alpha: 0 }, { duration: ms }) : null]);
	}

	/** Declare the board's natural size (frame included) so it can be fitted into the layout. */
	setBoardSize(width: number, height: number) {
		this.boardSize = { width, height };
		this.fitBoard();
	}

	private fitBackgrounds() {
		const { width, height, orientation } = this.layout;
		for (const [name, sprite] of this.backgrounds) {
			const scene = this.scenes.get(name)!;
			const wanted = orientation === 'portrait' ? scene.portrait : scene.landscape;
			sprite.texture = wanted ?? scene.landscape ?? scene.portrait ?? Texture.EMPTY;
			sprite.scale.set(coverScale(sprite.texture.width, sprite.texture.height, { width, height }));
			sprite.position.set(width / 2, height / 2);
		}
	}

	private fitBoard() {
		const { board } = this.layout;
		const s = fitScale(this.boardSize.width, this.boardSize.height, board);
		this.boardRoot.scale.set(s);
		this.boardRoot.position.set(board.x + (board.width - this.boardSize.width * s) / 2, board.y + (board.height - this.boardSize.height * s) / 2);
	}

	relayout(width: number, height: number) {
		if (!width || !height) return;
		this.layout = this.resolveLayout({ width, height });
		this.fitBackgrounds();
		this.fitBoard();
		for (const l of this.listeners) l(this.layout);
	}

	/** Convert a point in board coordinates to stage coordinates (for effects above the board). */
	boardToStage(x: number, y: number) {
		return { x: this.boardRoot.x + x * this.boardRoot.scale.x, y: this.boardRoot.y + y * this.boardRoot.scale.y };
	}

	destroy() {
		this.resizeObserver?.disconnect();
		this.app.destroy(true, { children: true });
	}
}
