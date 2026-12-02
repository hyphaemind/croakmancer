/**
 * Symbol textures and views.
 *
 * `SymbolTextureSet` holds the sharp texture and a pre-rendered motion-blurred variant per symbol id
 * (rendered once at load with a BlurFilter, so spinning reels cost no filter passes per frame). When a
 * title has no art yet, `placeholderTexture` draws a labelled tile; the release pipeline refuses
 * placeholder assets, so they can never reach a release package.
 */
import { BlurFilter, ColorMatrixFilter, Container, Graphics, Sprite, Text, Texture, type Renderer } from 'pixi.js';
import { backOut, sineInOut, tween, wait, type Clock } from 'studio-slot-animation';

export interface SymbolStyle {
	/** Tint for the glow sprite behind a winning symbol. */
	glow: number;
	/** Special symbols get a landing animation and stay above neighbours. */
	special?: boolean;
	/** Scale of the art inside its cell (art usually has transparent padding). */
	scale?: number;
	/** Contrast adjustment baked into the portrait-board texture at load. */
	portraitContrast?: number;
}

export class SymbolTextureSet {
	readonly sharp = new Map<string, Texture>();
	readonly blurred = new Map<string, Texture>();
	constructor(
		readonly styles: Record<string, SymbolStyle>,
		readonly glowTexture: Texture,
		private readonly portrait = false,
	) {}

	add(id: string, texture: Texture, renderer: Renderer, blurStrength = 14) {
		const sprite = new Sprite(texture);
		const contrast = this.styles[id]?.portraitContrast;
		if (this.portrait && contrast) {
			const grade = new ColorMatrixFilter();
			grade.contrast(contrast, false);
			sprite.filters = [grade];
			sprite.texture = renderer.generateTexture({ target: sprite, resolution: 1 });
			grade.destroy();
		}
		this.sharp.set(id, sprite.texture);
		sprite.filters = [new BlurFilter({ strengthX: 0, strengthY: blurStrength, quality: 3 })];
		const pad = blurStrength * 2;
		const container = new Container();
		sprite.position.set(0, pad);
		container.addChild(sprite);
		const blurred = renderer.generateTexture({
			target: container,
			frame: undefined,
			resolution: 1,
		});
		this.blurred.set(id, blurred);
		sprite.destroy();
		container.destroy();
	}

	get(id: string, blurred = false): Texture {
		return (blurred ? this.blurred.get(id) : this.sharp.get(id)) ?? this.sharp.get(id) ?? Texture.EMPTY;
	}
}

/** Labelled placeholder tile for titles without art (development only). */
export function placeholderTexture(renderer: Renderer, id: string, color: number, size = 256): Texture {
	const c = new Container();
	const g = new Graphics()
		.roundRect(8, 8, size - 16, size - 16, 28)
		.fill({ color, alpha: 0.9 })
		.stroke({ width: 6, color: 0xffffff, alpha: 0.6 });
	const label = new Text({ text: id, style: { fontFamily: 'sans-serif', fontSize: size * 0.32, fontWeight: '700', fill: 0xffffff } });
	label.anchor.set(0.5);
	label.position.set(size / 2, size / 2);
	c.addChild(g, label);
	const t = renderer.generateTexture({ target: c });
	c.destroy({ children: true });
	return t;
}

export class SymbolView extends Container {
	id = '';
	readonly art = new Sprite();
	readonly glow = new Sprite();
	private pulse: AbortController | null = null;

	constructor(
		private readonly textures: SymbolTextureSet,
		readonly cellWidth: number,
		readonly cellHeight: number,
	) {
		super();
		this.art.anchor.set(0.5);
		this.glow.anchor.set(0.5);
		this.glow.texture = textures.glowTexture;
		this.glow.blendMode = 'add';
		this.glow.alpha = 0;
		this.addChild(this.glow, this.art);
		this.art.position.set(cellWidth / 2, cellHeight / 2);
		this.glow.position.set(cellWidth / 2, cellHeight / 2);
	}

	setSymbol(id: string, blurred = false) {
		this.id = id;
		this.art.texture = this.textures.get(id, blurred);
		const style = this.textures.styles[id];
		const tex = this.textures.get(id);
		const fit = Math.min(this.cellWidth / Math.max(1, tex.width), this.cellHeight / Math.max(1, tex.height));
		this.art.scale.set(fit * (style?.scale ?? 1));
		this.glow.tint = style?.glow ?? 0xffffff;
		const glowFit = (Math.max(this.cellWidth, this.cellHeight) * 1.5) / Math.max(1, this.glow.texture.width);
		this.glow.scale.set(glowFit);
		this.zIndex = style?.special ? 2 : 1;
	}

	get isSpecial() {
		return Boolean(this.textures.styles[this.id]?.special);
	}

	reset() {
		this.pulse?.abort();
		this.pulse = null;
		this.alpha = 1;
		this.glow.alpha = 0;
		const style = this.textures.styles[this.id];
		const tex = this.textures.get(this.id);
		const fit = Math.min(this.cellWidth / Math.max(1, tex.width), this.cellHeight / Math.max(1, tex.height));
		this.art.scale.set(fit * (style?.scale ?? 1));
	}

	dim(clock: Clock, on: boolean) {
		return tween(clock, this, { alpha: on ? 0.32 : 1 }, { duration: 180 });
	}

	/** Landing bounce for special symbols (scatter/wild). */
	async land(clock: Clock) {
		const base = this.art.scale.x;
		await tween(clock, this.art.scale, { x: base * 1.18, y: base * 1.18 }, { duration: 110 });
		this.glow.alpha = 0.7;
		await tween(clock, this.art.scale, { x: base, y: base }, { duration: 260, ease: backOut(2) });
		await tween(clock, this.glow, { alpha: 0 }, { duration: 420 });
	}

	/** Looping win highlight until reset(); resolves after the first pulse. */
	async win(clock: Clock) {
		this.pulse?.abort();
		const ctrl = new AbortController();
		this.pulse = ctrl;
		const base = this.art.scale.x;
		const once = async () => {
			await Promise.all([
				tween(clock, this.art.scale, { x: base * 1.12, y: base * 1.12 }, { duration: 260, ease: sineInOut, signal: ctrl.signal }),
				tween(clock, this.glow, { alpha: 0.95 }, { duration: 260, signal: ctrl.signal }),
			]);
			await Promise.all([
				tween(clock, this.art.scale, { x: base, y: base }, { duration: 320, ease: sineInOut, signal: ctrl.signal }),
				tween(clock, this.glow, { alpha: 0.45 }, { duration: 320, signal: ctrl.signal }),
			]);
		};
		await once();
		void (async () => {
			while (!ctrl.signal.aborted && !clock.instant) {
				await wait(clock, 120, ctrl.signal);
				if (ctrl.signal.aborted) break;
				await once();
			}
		})();
	}
}
