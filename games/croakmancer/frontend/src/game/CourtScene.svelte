<script lang="ts">
	import { fade } from 'svelte/transition';
	import { asset } from './presentation';
	import { courtImage, type CourtScene } from './court-art';
	type Atlas = { texture: string; glowTexture?: string; frameSize: [number, number]; columns: number; fps: number; frameCount: number; blendMode: string };
	type Props = { portrait: boolean; scene: CourtScene; coveredEntry?: boolean };
	const { portrait, scene, coveredEntry = false }: Props = $props();
	let canvas: HTMLCanvasElement;
	const group = $derived(scene === 'base' ? 'base' : 'free');
	const motion = typeof window !== 'undefined' ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
	// Start warming the current orientation when the seal starts, not on base-game startup.
	$effect(() => {
		if (!coveredEntry || group !== 'base') return;
		for (const target of ['free', 'storm'] as const) {
			const img = new Image();
			img.fetchPriority = 'low';
			const source = courtImage(target, portrait, asset);
			img.sizes = source.sizes;
			img.srcset = source.srcset;
			img.src = source.src;
			void img.decode().catch(() => {});
		}
	});
	type Sheet = { def: Atlas; texture: HTMLImageElement; glow?: HTMLImageElement };
	let manifest: Promise<Record<string, Atlas>> | undefined;
	const sheets = new Map<string, Promise<Sheet>>();
	function image(name: string) {
		const img = new Image();
		img.src = asset(`ambient/${name}`);
		return img.decode().then(() => img);
	}
	function atlas(id: string) {
		const cached = sheets.get(id);
		if (cached) return cached;
		manifest ??= fetch(asset('ambient/ambient.json')).then((r) => r.json() as Promise<Record<string, Atlas>>).catch((error) => {
			manifest = undefined;
			throw error;
		});
		const pending = manifest.then(async (data) => {
			const def = data[id];
			const [texture, glow] = await Promise.all([image(def.texture), def.glowTexture ? image(def.glowTexture) : undefined]);
			return { def, texture, glow };
		}).catch((error) => {
			sheets.delete(id);
			throw error;
		});
		sheets.set(id, pending);
		return pending;
	}
	// The library uses a CSS light. Only Hex Hour and Toadpocalypse have particle sheets.
	$effect(() => {
		const current = scene;
		if (current === 'base') return;
		let resume: (() => void) | undefined;
		let raf = 0, cancelled = false, last = -1;
		const ctx = canvas.getContext('2d');
		if (!ctx) return;
		const ids = current === 'free' ? ['AMB5', 'AMB2'] : ['AMB5'];
		void Promise.all(ids.map(async (id) => [id, await atlas(id)] as const)).then((entries) => {
			const sheets = Object.fromEntries(entries);
			function paint(now: number) {
				if (!ctx || cancelled) return;
				const reduced = motion?.matches;
				const frame = reduced ? 0 : Math.floor(now / (1000 / 24));
				// Preserve detail on phones while capping the two ambient layers to a 1080p budget.
				const width = canvas.clientWidth, height = canvas.clientHeight;
				const scale = Math.min(window.devicePixelRatio || 1, 2, Math.sqrt(2073600 / Math.max(1, width * height)));
				const w = Math.max(1, Math.round(width * scale)), h = Math.max(1, Math.round(height * scale));
				const resized = canvas.width !== w || canvas.height !== h;
				if (resized) { canvas.width = w; canvas.height = h; }
				if (resized || last !== frame) {
					last = frame;
					ctx.clearRect(0, 0, w, h);
					ctx.imageSmoothingQuality = 'high';
					const draw = (id: string, x: number, y: number, width: number, height: number, shift = 0, alpha = 1) => {
						const { def, texture, glow } = sheets[id];
						const index = (Math.floor(frame * def.fps / 24) + shift) % def.frameCount;
						const [fw, fh] = def.frameSize, sx = index % def.columns * fw, sy = Math.floor(index / def.columns) * fh;
						ctx.globalAlpha = alpha;
						ctx.globalCompositeOperation = def.blendMode === 'add' ? 'lighter' : 'source-over';
						ctx.drawImage(texture, sx, sy, fw, fh, x, y, width, height);
						if (glow) {
							ctx.globalCompositeOperation = 'lighter';
							ctx.globalAlpha = alpha * .55;
							ctx.drawImage(glow, sx, sy, fw, fh, x, y, width, height);
						}
					};
					const drift = reduced ? 0 : Math.sin(frame * .013);
					draw('AMB5', w * (-.035 + .03 * drift), h * .68, w * 1.07, h * .25, 0, .42);
					if (current === 'free') draw('AMB2', 0, 0, w, h, 0, .50);
				}
				if (!reduced) raf = requestAnimationFrame(paint);
			}
			if (!cancelled) {
				resume = () => {
					cancelAnimationFrame(raf);
					last = -1;
					raf = requestAnimationFrame(paint);
				};
				resume();
				motion?.addEventListener('change', resume);
				window.addEventListener('resize', resume);
			}
		}).catch((error) => { if (!cancelled) console.warn('Croakmancer ambient could not load', error); });
		return () => {
			cancelled = true;
			cancelAnimationFrame(raf);
			if (resume) {
				motion?.removeEventListener('change', resume);
				window.removeEventListener('resize', resume);
			}
			ctx.clearRect(0, 0, canvas.width, canvas.height);
		};
	});
</script>

<div class="court" class:covered-entry={coveredEntry} aria-hidden="true" data-scene={scene}>
	{#key `${group}-${portrait}`}
		<div class="group" transition:fade={{ duration: coveredEntry || motion?.matches ? 0 : 450 }}>
			<img class="plate" {...courtImage(group, portrait, asset)} alt="" draggable="false" />
			{#if group === 'free'}
				<img class="plate omen" class:on={scene === 'storm'} {...courtImage('storm', portrait, asset)} alt="" draggable="false" />
			{/if}
		</div>
	{/key}
	<canvas class="ambient" bind:this={canvas}></canvas>
</div>

<style>
	.court, .group, canvas, .plate { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }
	.court { isolation: isolate; overflow: hidden; background: #101b1c; }
	.plate { object-fit: cover; object-position: center top; }
	.court[data-scene='base'] .plate { filter: brightness(1.26) saturate(1.22); }
	.court[data-scene='base']::before {
		content: ''; position: absolute; inset: 0; z-index: 1;
		background: radial-gradient(ellipse at 10% 32%, #ffc06a43, #ffb15c14 25%, transparent 54%),
			radial-gradient(ellipse at 92% 47%, #58c9a729, transparent 44%);
		opacity: .62; animation: lamplight 9s ease-in-out infinite alternate;
	}
	@keyframes lamplight { from { opacity: .38; } to { opacity: .87; } }
	.court::after { content: ''; position: absolute; inset: 0; background: radial-gradient(ellipse at 62% 45%, transparent 47%, #141b2166 100%); }
	.court[data-scene='free']::after { background: radial-gradient(ellipse at 48% 19%, #9c62d83b, #37265139 56%, #15162376 96%); }
	/* The omen regrades the same pixels, so the sky and reflections change without moving landmarks. */
	.omen { opacity: 0; transition: opacity 1.05s ease-in-out; }
	.omen.on { opacity: 1; }
	.covered-entry .omen { transition: none; }
	@media (prefers-reduced-motion: reduce) {
		.omen { transition: none; }
		.court[data-scene='base']::before { animation: none; }
	}
	.ambient { z-index: 2; }
	.court[data-scene='base'] .ambient { display: none; }
	.court[data-scene='storm']::after { background: radial-gradient(ellipse at 21% 34%, #ea64561a, transparent 51%), linear-gradient(90deg, transparent 54%, #130e1c80); }
	.court[data-scene='free'] .plate { filter: saturate(1.15); }
</style>
