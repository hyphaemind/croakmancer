/**
 * Lightweight particle effects built on plain sprites (a few hundred at most, well within a 60 FPS budget
 * on mobile): ambient rising embers and one-shot bursts/fountains for wins.
 */
import { Container, Sprite, type Texture, type Ticker } from 'pixi.js';

interface Particle {
	sprite: Sprite;
	vx: number;
	vy: number;
	life: number;
	maxLife: number;
	spin: number;
	gravity: number;
	fade: number;
	scale0: number;
}

export interface EmitterOptions {
	textures: Texture[];
	tints?: number[];
	blend?: 'add' | 'normal';
	max?: number;
}

export class ParticleLayer extends Container {
	private particles: Particle[] = [];
	private pool: Sprite[] = [];
	private readonly max: number;
	speed = 1;

	constructor(
		private readonly opts: EmitterOptions,
		ticker: Ticker,
	) {
		super();
		this.max = opts.max ?? 400;
		ticker.add((t) => this.step(t.deltaMS * this.speed));
	}

	private take(): Sprite | null {
		if (this.particles.length >= this.max) return null;
		const s = this.pool.pop() ?? new Sprite();
		s.anchor.set(0.5);
		s.blendMode = this.opts.blend ?? 'add';
		s.visible = true;
		this.addChild(s);
		return s;
	}

	spawn(x: number, y: number, cfg: { count: number; speed: [number, number]; angle?: [number, number]; life: [number, number]; scale: [number, number]; gravity?: number; spin?: number }) {
		const rnd = (a: [number, number]) => a[0] + Math.random() * (a[1] - a[0]);
		for (let i = 0; i < cfg.count; i++) {
			const s = this.take();
			if (!s) return;
			s.texture = this.opts.textures[Math.floor(Math.random() * this.opts.textures.length)];
			s.tint = this.opts.tints ? this.opts.tints[Math.floor(Math.random() * this.opts.tints.length)] : 0xffffff;
			const angle = rnd(cfg.angle ?? [0, Math.PI * 2]);
			const speed = rnd(cfg.speed);
			const life = rnd(cfg.life);
			const scale = rnd(cfg.scale);
			s.position.set(x, y);
			s.scale.set(scale);
			s.alpha = 1;
			this.particles.push({
				sprite: s, vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed, life, maxLife: life,
				spin: (Math.random() - 0.5) * (cfg.spin ?? 0), gravity: cfg.gravity ?? 0, fade: 1, scale0: scale,
			});
		}
	}

	/** Radial burst (win highlight, scatter landing). */
	burst(x: number, y: number, count = 40, power = 0.6) {
		this.spawn(x, y, { count, speed: [power * 0.3, power], life: [450, 900], scale: [0.25, 0.7], gravity: 0.0006, spin: 0.01 });
	}

	/** Upward fountain (big wins). */
	fountain(x: number, y: number, count = 24) {
		this.spawn(x, y, { count, speed: [0.6, 1.3], angle: [-Math.PI * 0.75, -Math.PI * 0.25], life: [900, 1600], scale: [0.3, 0.9], gravity: 0.0016, spin: 0.02 });
	}

	private step(dt: number) {
		for (let i = this.particles.length - 1; i >= 0; i--) {
			const p = this.particles[i];
			p.life -= dt;
			if (p.life <= 0) {
				p.sprite.visible = false;
				this.removeChild(p.sprite);
				this.pool.push(p.sprite);
				this.particles.splice(i, 1);
				continue;
			}
			p.vy += p.gravity * dt;
			p.sprite.x += p.vx * dt;
			p.sprite.y += p.vy * dt;
			p.sprite.rotation += p.spin * dt;
			const k = p.life / p.maxLife;
			p.sprite.alpha = Math.min(1, k * 1.6);
			p.sprite.scale.set(p.scale0 * (0.6 + 0.4 * k));
		}
	}

	get count() {
		return this.particles.length;
	}
}

/** Continuous ambient embers rising across an area (background life). */
export class AmbientEmbers extends Container {
	private readonly layer: ParticleLayer;
	private acc = 0;
	rate = 0.018; // particles per ms
	area = { width: 1920, height: 1080 };

	constructor(textures: Texture[], tints: number[], ticker: Ticker) {
		super();
		this.layer = new ParticleLayer({ textures, tints, blend: 'add', max: 160 }, ticker);
		this.addChild(this.layer);
		ticker.add((t) => {
			this.acc += t.deltaMS * this.rate;
			while (this.acc >= 1) {
				this.acc -= 1;
				this.layer.spawn(Math.random() * this.area.width, this.area.height + 10, {
					count: 1, speed: [0.03, 0.09], angle: [-Math.PI * 0.62, -Math.PI * 0.38], life: [4000, 9000], scale: [0.08, 0.32], spin: 0.002,
				});
			}
		});
	}
}
