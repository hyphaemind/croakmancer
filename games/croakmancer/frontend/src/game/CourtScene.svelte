<script lang="ts">
	import { fade } from 'svelte/transition';
	import { asset } from './presentation';
	import { courtImage, type CourtScene } from './court-art';
	type Atlas = { texture: string; frameSize: [number, number]; columns: number; fps: number; frameCount: number };
	type Props = { portrait: boolean; scene: CourtScene; coveredEntry?: boolean };
	const { portrait, scene, coveredEntry = false }: Props = $props();
	// The eleven lights have fixed paths. Their positions are independent of the book.
	const lights = [[6,47],[13,38],[21,55],[29,28],[10,76],[84,61],[93,50],[77,30],[88,23],[70,35],[94,73]];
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
	// Fog is authored at 384 × 96. Only upload changed atlas frames, at native
	// resolution, and let the compositor move the strip behind the board.
	function fog(node: HTMLCanvasElement) {
		const c = node.getContext('2d');
		if (!c) return;
		let frameId = 0, disposed = false;
		const sheet = new Image();
		async function load() {
			const response = await fetch(asset('ambient/ambient.json'));
			const { AMB5: def } = await response.json() as { AMB5: Atlas };
			if (disposed) return;
			sheet.src = asset(`ambient/${def.texture}`);
			await sheet.decode();
			if (disposed) return;
			const [w, h] = def.frameSize;
			node.width = w;
			node.height = h;
			let last = -1;
			function draw(now: number) {
				if (disposed || !c) return;
				const frame = Math.floor(now * def.fps / 1000) % def.frameCount;
				if (frame !== last) {
					last = frame;
					c.clearRect(0, 0, w, h);
					c.drawImage(sheet, frame % def.columns * w, Math.floor(frame / def.columns) * h, w, h, 0, 0, w, h);
				}
				frameId = requestAnimationFrame(draw);
			}
			tick = draw;
			sync();
		}
		let tick: FrameRequestCallback | undefined;
		function sync() {
			cancelAnimationFrame(frameId);
			if (!document.hidden && !motion?.matches && tick) frameId = requestAnimationFrame(tick);
		}
		document.addEventListener('visibilitychange', sync);
		motion?.addEventListener('change', sync);
		void load().catch(error => { if (!disposed) console.warn('Court mist unavailable', error); });
		return { destroy() {
			disposed = true;
			cancelAnimationFrame(frameId);
			document.removeEventListener('visibilitychange', sync);
			motion?.removeEventListener('change', sync);
		} };
	}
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
	{#if group === 'free'}<canvas class="ambient" use:fog></canvas>{/if}
	<div class="motes">
		{#each lights as point, i}
			<i style:left={`${point[0]}%`} style:top={`${point[1]}%`} style:--drift={`${i % 2 ? -1 : 1}`}
				style:animation-delay={`-${i * 1.71}s`} style:animation-duration={`${6.3 + (i % 4) * 1.6}s`}></i>
		{/each}
	</div>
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
	.ambient { z-index: 2; inset: 68% auto auto -4%; width: 108%; height: 25%; opacity: .42; }
	.motes { position: absolute; inset: 0; z-index: 2; color: #ffcc69; }
	.motes i {
		position: absolute; width: clamp(2px, .3vmin, 4px); aspect-ratio: 1;
		background: #fffbd9; border-radius: 55% 0; box-shadow: 0 0 3px 1px currentColor, 0 0 10px 3px currentColor;
		opacity: 0;
	}
	.motes i:nth-child(3n) { width: 2px; box-shadow: 0 0 6px 2px currentColor; }
	[data-scene='free'] .motes { color: #a6ffeb; }
	[data-scene='storm'] .motes { color: #ff763c; }
	@media (prefers-reduced-motion: no-preference) {
		.ambient { animation: drift 14s ease-in-out infinite alternate; }
		.motes i { animation: float 8s ease-in-out infinite; }
	}
	@keyframes drift { from { transform: translateX(-3%); } to { transform: translateX(3%); } }
	@keyframes float {
		0% { transform: translate(0, 4vh) rotate(-20deg); opacity: 0; }
		28% { opacity: .5; }
		48% { transform: translate(calc(var(--drift) * 2.6vw), -3vh) rotate(50deg); opacity: .24; }
		67% { opacity: .57; }
		91%, 100% { transform: translate(calc(var(--drift) * -1vw), -13vh) rotate(145deg); opacity: 0; }
	}
	.court[data-scene='storm']::after { background: radial-gradient(ellipse at 21% 34%, #ea64561a, transparent 51%), linear-gradient(90deg, transparent 54%, #130e1c80); }
	.court[data-scene='free'] .plate { filter: saturate(1.15); }
</style>
