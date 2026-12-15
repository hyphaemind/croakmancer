<script lang="ts">
	import { fade } from 'svelte/transition';
	import { asset } from './presentation';
	import { courtImage, type CourtScene } from './court-art';
	type Atlas = { texture: string; frameSize: [number, number]; columns: number; fps: number; frameCount: number };
	type Props = { portrait: boolean; scene: CourtScene; stage?: number; coveredEntry?: boolean };
	const { portrait, scene, stage = 0, coveredEntry = false }: Props = $props();
	// The eleven lights have fixed paths. Their positions are independent of the book.
	const lights = [[6,47],[13,38],[21,55],[29,28],[10,76],[84,61],[93,50],[77,30],[88,23],[70,35],[94,73]];
	const group = $derived(scene === 'base' ? 'base' : 'free');
	const activeStage = $derived(scene === 'base' ? 0 : stage);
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

<div class="court" class:covered-entry={coveredEntry} aria-hidden="true" data-scene={scene} data-stage={activeStage}>
	{#key `${group}-${portrait}`}
		<div class="group" transition:fade={{ duration: coveredEntry || motion?.matches ? 0 : 450 }}>
			<img class="plate" {...courtImage(group, portrait, asset)} alt="" draggable="false" />
			{#if group === 'free'}
				<img class="plate omen" class:on={scene === 'storm'} {...courtImage('storm', portrait, asset)} alt="" draggable="false" />
			{/if}
		</div>
	{/key}
	{#if group === 'free'}
		<div class="nyx">
			<div class="nyx-windows"></div>
			<div class="nyx-edges"></div>
			<span class="nyx-lamp left"></span>
			<span class="nyx-lamp right"></span>
			<span class="nyx-arc"></span>
		</div>
		<canvas class="ambient" use:fog></canvas>
	{/if}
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
	.ambient { z-index: 2; inset: 68% auto auto -4%; width: 108%; height: 25%; opacity: .42; transition: opacity .85s ease-in-out; }
	[data-stage='1'] .ambient { opacity: .46; }
	[data-stage='2'] .ambient { opacity: .5; }
	[data-stage='3'] .ambient { opacity: .54; }
	.nyx { position: absolute; inset: 0; z-index: 1; pointer-events: none; }
	.nyx-windows, .nyx-edges, .nyx-lamp, .nyx-arc { position: absolute; opacity: 0; transition: opacity .85s ease-in-out; }
	.nyx-windows, .nyx-edges { inset: 0; }
	.nyx-lamp { top: 15%; left: -2%; width: 26%; height: 36%; border-radius: 50%; mix-blend-mode: screen; }
	.nyx-lamp.right { top: 29%; left: auto; right: -2%; width: 24%; }
	.nyx-arc { top: 6%; left: 14%; width: 24%; height: 28%; mix-blend-mode: screen; }
	[data-stage='1'] .nyx-windows {
		opacity: 1;
		mix-blend-mode: screen;
		background:
			linear-gradient(118deg, transparent 8%, #79b8ff28 19%, #e6f4ff38 22.5%, #5ea0f21f 27%, transparent 43%),
			linear-gradient(242deg, transparent 10%, #75b3ff24 21%, #dceeff33 24.5%, #5395e81c 29%, transparent 44%),
			radial-gradient(ellipse 56% 42% at 50% 10%, #cce6ff42, #5b99eb24 52%, transparent 82%);
	}
	[data-stage='1'] .nyx-edges {
		opacity: 1;
		background:
			linear-gradient(90deg, #cce4ff33, #7cb4f514 8%, transparent 22%, transparent 78%, #7cb4f514 92%, #cce4ff33),
			linear-gradient(180deg, #b8dcff24, transparent 22%, transparent 72%, #0a142866);
	}
	[data-stage='1'] .nyx-lamp { opacity: .72; background: radial-gradient(circle, #d6ecff52, #6eb0ff24 48%, transparent 74%); }
	[data-stage='2'] .nyx-windows {
		opacity: 1;
		mix-blend-mode: screen;
		background:
			linear-gradient(121deg, transparent 7%, #9d5ef52e 19%, #d2abff29 23%, #6e31c421 30%, transparent 46%),
			linear-gradient(239deg, transparent 9%, #9152eb29 20%, #c69eff24 24%, #6126b51e 31%, transparent 46%),
			radial-gradient(ellipse 60% 45% at 50% 14%, #a864ff3d, #5e24ab26 56%, transparent 85%);
	}
	[data-stage='2'] .nyx-edges {
		opacity: 1;
		background:
			linear-gradient(0deg, #e89f3c40, #c87a2422 24%, transparent 56%),
			radial-gradient(ellipse 34% 58% at 4% 72%, #ffbe5845, #b8661d1c 52%, transparent 82%),
			radial-gradient(ellipse 34% 58% at 96% 72%, #f5b34e40, #ae5f1c1a 52%, transparent 82%),
			radial-gradient(ellipse 68% 58% at 50% 40%, #57259429, #24103e4d 72%, #130b2478);
	}
	[data-stage='2'] .nyx-lamp { opacity: .82; background: radial-gradient(circle, #ffd58466, #d982292e 50%, transparent 74%); }
	[data-stage='3'] .nyx-windows {
		opacity: 1;
		mix-blend-mode: screen;
		background:
			linear-gradient(114deg, transparent 16%, #c825381f 20%, #ff635940 21.3%, #ff9b8730 22.1%, #a11a2d1a 23.5%, transparent 29%),
			linear-gradient(246deg, transparent 18%, #b821351c 22%, #ff575038 23.2%, #8e152814 25%, transparent 31%),
			radial-gradient(ellipse 38% 30% at 24% 24%, #ef414c2b, transparent 70%),
			radial-gradient(ellipse 34% 28% at 77% 26%, #d9304624, transparent 72%);
	}
	[data-stage='3'] .nyx-edges {
		opacity: 1;
		background:
			radial-gradient(ellipse 32% 48% at 8% 36%, #e63b472b, transparent 74%),
			radial-gradient(ellipse 30% 44% at 92% 40%, #d42e4424, transparent 74%),
			linear-gradient(180deg, #4b122424, transparent 28%, transparent 74%, #1a091252);
	}
	[data-stage='3'] .nyx-lamp { opacity: .76; background: radial-gradient(circle, #ff645c4d, #b8223824 48%, transparent 74%); }
	[data-stage='3'] .nyx-arc {
		opacity: .72;
		background:
			linear-gradient(126deg, transparent 24%, #ff5e5652 28.5%, #ffd2c442 29.4%, #c21d3321 31%, transparent 40%),
			radial-gradient(ellipse 52% 44% at 32% 38%, #ff47542b, transparent 74%);
	}
	.motes { position: absolute; inset: 0; z-index: 2; color: #ffcc69; }
	.motes i {
		position: absolute; width: clamp(2px, .3vmin, 4px); aspect-ratio: 1;
		background: #fffbd9; border-radius: 55% 0; box-shadow: 0 0 3px 1px currentColor, 0 0 10px 3px currentColor;
		opacity: 0;
	}
	.motes i:nth-child(3n) { width: 2px; box-shadow: 0 0 6px 2px currentColor; }
	[data-scene='free'] .motes { color: #a6ffeb; }
	[data-scene='free'][data-stage='1'] .motes { color: #bde0ff; }
	[data-scene='free'][data-stage='2'] .motes { color: #f4c06e; }
	[data-scene='storm'] .motes { color: #ff763c; }
	@media (prefers-reduced-motion: no-preference) {
		.ambient { animation: drift 14s ease-in-out infinite alternate; }
		.motes i { animation: float 8s ease-in-out infinite; }
		[data-stage='1'] .nyx-lamp { animation: nyx-pulse 9s ease-in-out infinite alternate; }
		[data-stage='2'] .nyx-lamp { animation: nyx-pulse 5.2s ease-in-out infinite alternate; }
		[data-stage='3'] .nyx-lamp { animation: nyx-pulse 6.4s ease-in-out infinite alternate; }
		[data-stage='3'] .nyx-arc { animation: nyx-pulse 7s ease-in-out infinite alternate; }
		.nyx-lamp.right { animation-delay: -2.6s; }
	}
	@keyframes nyx-pulse { from { opacity: .55; transform: scale(.97); } to { opacity: .94; transform: scale(1.03); } }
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
	.covered-entry .omen, .covered-entry .ambient, .covered-entry .nyx * { transition: none; }
	@media (prefers-reduced-motion: reduce) {
		.omen, .ambient, .nyx * { transition: none; }
		.court[data-scene='base']::before, .nyx * { animation: none; }
	}
</style>
