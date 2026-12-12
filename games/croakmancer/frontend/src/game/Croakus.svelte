<script lang="ts">
	import { sneezeTrail } from './arcana';
	import { wheelStage } from './spell-wheel';
	import { performanceOf } from './croakus-motion';
	import { paint } from './croakus-paint';
	import Astrolabe from './Astrolabe.svelte';
	import { asset } from './presentation';
	import type { CourtState } from './court.svelte';
	type Box = { x: number; y: number; width: number; height: number };
	type Props = { court: CourtState; turbo: boolean; portrait: boolean; width: number; height: number; bar: number; board: Box; top: number; supporting?: number; envelopeTop?: number };
	const { court, turbo, portrait, width, height, bar, board, top, supporting, envelopeTop }: Props = $props();
	const ASPECT = 637 / 500;
	const place = $derived.by(() => {
		if (portrait) {
			const floor = envelopeTop === undefined ? board.y - (board.width / 6) * 0.22 : envelopeTop - 8;
			const h = Math.max(20, Math.min(floor - top, height * 0.23));
			const w = h / ASPECT;
			const left = envelopeTop === undefined ? board.x - 4 : Math.min(board.x - 4, width * .03);
			return { left: Math.max(4, left), bottom: height - floor, w, h };
		}
		if (supporting) {
			const floor = board.y + board.height - 2;
			const available = envelopeTop === undefined ? board.height : floor - envelopeTop;
			const h = Math.max(20, Math.min(available * .96, (supporting - 28) * ASPECT, floor - top));
			const w = h / ASPECT;
			return { left: width * .025 + (supporting - w) / 2, bottom: height - floor, w, h };
		}
		const left = Math.max(6, height * .014);
		const right = board.x - board.width / 6 * .14;
		const floor = height - bar - 3;
		const h = Math.max(20, Math.min(height * .68, (right - left) * ASPECT, floor - top));
		const w = h / ASPECT;
		return { left: right - w, bottom: height - floor, w, h };
	});

	const pose = $derived(court.croakus.pose);
	const flecks = $derived(court.breath ? sneezeTrail(
		{ x: place.left + place.w * .536, y: height - place.bottom - place.h * .535 },
		court.breath.fire
			? { x: board.x + board.width / 2, y: board.y + board.width * .058 }
			: { x: board.x, y: board.y + board.height / 2 },
		court.breath.phase,
	) : []);
	const wheel = $derived(wheelStage(board.width, board.height));
	const beam = $derived(pose === 'point' ? {
		x1: place.left + place.w * .513, y1: height - place.bottom - place.h * .405,
		x2: board.x + board.width / 2, y2: board.y + wheel.y + wheel.size / 2,
	} : null);

	function animate(canvas: HTMLCanvasElement) {
		const c = canvas.getContext('2d');
		if (!c) return;
		const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
		const atlas = new Image();
		const actor = performanceOf();
		let last = 0, id = 0, key = -1;
		const draw = (now: number) => {
			const cue = court.croakus;
			// Keep all expression keys at display rate. Sample the much slower idle
			// breathing at 30 Hz, accumulating actual elapsed time between paints.
			if (key === cue.key && !actor.acting && now - last < 32) {
				id = requestAnimationFrame(draw);
				return;
			}
			if (key !== cue.key) {
				actor.cue(cue.pose === 'idle' ? 'rest' : cue.pose, cue.target);
				key = cue.key;
			}
			const dt = last ? Math.min(100, now - last) : 0;
			last = now;
			paint(c, atlas, actor.advance(dt, turbo, envelopeTop !== undefined));
			if (canvas.hidden) canvas.hidden = false;
			id = requestAnimationFrame(draw);
		};
		const sync = () => {
			cancelAnimationFrame(id);
			last = 0;
			if (motion.matches || document.hidden) {
				canvas.hidden = true;
				key = court.croakus.key;
				actor.cue('rest');
				return;
			}
			if (!atlas.src) atlas.src = asset('ui/croakus_rig.webp');
			if (atlas.complete && atlas.naturalWidth) id = requestAnimationFrame(draw);
		};
		atlas.onload = sync;
		motion.addEventListener('change', sync);
		document.addEventListener('visibilitychange', sync);
		sync();
		return { destroy() {
			cancelAnimationFrame(id);
			atlas.onload = null;
			motion.removeEventListener('change', sync);
			document.removeEventListener('visibilitychange', sync);
		} };
	}
</script>

<div class="croakus" class:portrait class:turbo data-pose={pose}
	style:left={`${place.left}px`} style:bottom={`${place.bottom}px`} style:width={`${place.w}px`} style:height={`${place.h}px`}
	style:--art={`url('${asset('ui/croakus_stand.webp')}')`}>
	<div class="nimbus" class:casting={pose === 'point'} class:lit={Boolean(court.matchCells.length)} class:bonus={envelopeTop !== undefined}>
		<Astrolabe active={pose === 'point'} />
	</div>
	<div class="shadow"></div>
	<div class="figure">
		<img src={asset('ui/croakus_stand.webp')} alt="" draggable="false" />
		<canvas width="384" height="432" aria-hidden="true" hidden use:animate></canvas>
		<div class="light"></div>
		<div class="crown-star"></div>
		{#if pose === 'sneeze'}<div class="puff"></div>{/if}
		{#if pose === 'cheer'}<div class="cheer-glow"></div>{/if}
	</div>
</div>
{#if court.breath}
	<svg class="exhale" class:fire={court.breath.fire} aria-hidden="true" width={width} height={height}>
		{#each flecks as fleck, i}
			<g transform={`translate(${fleck.x} ${fleck.y}) scale(${Math.max(.52, Math.min(1, board.width / 610)) * (1 - i * .14)})`} opacity={fleck.alpha}>
				<circle r="11" fill="currentColor" opacity=".26" />
				<path d="M0 -16 Q1 -2 11 0 Q1 2 0 16 Q-1 2 -11 0 Q-1 -2 0 -16" fill="#fff6cf" />
				<circle cx="5" cy="-8" r="2" fill="white" />
			</g>
		{/each}
	</svg>
{/if}
{#if beam}
	<svg class="beam" class:turbo aria-hidden="true" width={width} height={height}>
		<defs><linearGradient id="beam-g" x1={beam.x1} y1={beam.y1} x2={beam.x2} y2={beam.y2} gradientUnits="userSpaceOnUse">
			<stop offset="0" stop-color="#ffe7a6" stop-opacity="0.95" /><stop offset="1" stop-color="#c58cff" stop-opacity="0.85" /></linearGradient></defs>
		<path d={`M${beam.x1},${beam.y1} Q${(beam.x1 + beam.x2) / 2},${Math.min(beam.y1, beam.y2) - 90} ${beam.x2},${beam.y2}`} />
	</svg>
{/if}

<style>
	.croakus { position: absolute; z-index: 1; pointer-events: none; }
	.shadow { position: absolute; left: -12%; right: -12%; bottom: -5%; height: 11%; border-radius: 50%;
		background: radial-gradient(closest-side, #050304d0, #05030470 55%, transparent); }
	.figure { position: absolute; inset: 0; }
	img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; object-position: bottom;
		filter: brightness(1.08) saturate(1.09) drop-shadow(0 6px 10px #0009); }
	canvas { position: absolute; left: calc(100% * 184 / 753); top: calc(100% * 230 / 959);
		width: calc(100% * 384 / 753); height: calc(100% * 432 / 959); filter: brightness(1.08) saturate(1.09); }
	.light { position: absolute; inset: 0; mix-blend-mode: soft-light; -webkit-mask: var(--art) bottom / contain no-repeat; mask: var(--art) bottom / contain no-repeat;
		background: linear-gradient(100deg, #ffb45ccc 0%, #ffb45c55 32%, transparent 58%), linear-gradient(0deg, #1a0d0590 0%, transparent 30%); }
	.cheer-glow { position: absolute; inset: -6%; mix-blend-mode: screen; -webkit-mask: var(--art) bottom / contain no-repeat; mask: var(--art) bottom / contain no-repeat;
		background: radial-gradient(closest-side, #ffe9ad, #ffb45c66 55%, transparent); animation: cheer-glow .66s ease-out both; }
	.puff { position: absolute; left: 39%; top: 38%; width: 28%; aspect-ratio: 1; border-radius: 50%;
		background: radial-gradient(closest-side, #fff6dc80, #e9dcff40 60%, transparent); animation: puff .45s ease-out .615s both; }
	.exhale { position: fixed; inset: 0; z-index: 3; pointer-events: none; color: #cb94ff; }
	.exhale.fire { color: #ff9333; }
	.exhale g { filter: drop-shadow(0 0 6px currentColor); }
	.beam { position: fixed; inset: 0; z-index: 3; pointer-events: none; overflow: visible; }
	.beam path { fill: none; stroke: url(#beam-g); stroke-width: 4; stroke-linecap: round; filter: drop-shadow(0 0 6px #ffd98a);
		stroke-dasharray: 2000; stroke-dashoffset: 2000; animation: draw .45s ease-out forwards, fadeout .5s ease-in 1.1s forwards; }
	.turbo .puff { animation-duration: .2s; animation-delay: .318s; }
	.turbo .cheer-glow { animation-duration: .33s; }
	.beam.turbo path { animation-duration: .23s, .25s; animation-delay: 0s, .55s; }
	.portrait .shadow { bottom: -4%; }
	@keyframes puff { from { transform: scale(.24); opacity: 0; } 23% { opacity: .72; } to { transform: translate(48%, -12%) scale(1.16); opacity: 0; } }
	@keyframes cheer-glow { 0% { opacity: 0; } 30% { opacity: .63; } 100% { opacity: 0; } }
	@keyframes draw { to { stroke-dashoffset: 0; } }
	@keyframes fadeout { to { opacity: 0; } }
	@media (prefers-reduced-motion: reduce) {
		.puff, .exhale, .cheer-glow { display: none; }
		.beam path { animation: none; stroke-dashoffset: 0; }
		.croakus .nimbus { transition: none; }
	}
	.nimbus {
		position: absolute; width: 112%; left: -6%; top: -5%; aspect-ratio: 1; opacity: .58;
		background: radial-gradient(closest-side, #4ff5bc33 36%, #2adaac3d 75%, transparent);
		transition: opacity .22s ease-out;
	}
	.nimbus.bonus { --jewel: #e998ff; background: radial-gradient(closest-side, #9957ef44 40%, #d877fe40 75%, transparent); }
	.nimbus.lit, .nimbus.casting { opacity: 1; }
	.crown-star { position: absolute; top: 30%; left: 46%; width: 8%; aspect-ratio: 1; background: #fffbdc; opacity: 0;
		clip-path: polygon(50% 0, 56% 39%, 86% 18%, 61% 45%, 100% 50%, 61% 56%, 82% 80%, 56% 61%, 50% 100%, 44% 61%, 20% 80%, 39% 55%, 0 50%, 40% 45%, 18% 15%, 45% 39%); }
	@media (prefers-reduced-motion: no-preference) {
		.crown-star { animation: glint 8.5s ease-out infinite; }
		[data-pose='point'] .crown-star { animation: glint 2.5s ease-out both; }
		.nimbus.casting { animation: summon 1.2s ease-out both; }
	}
	@keyframes glint { 0%, 16%, 100% { opacity: 0; transform: scale(.2) rotate(-25deg); } 6% { opacity: 1; transform: scale(1) rotate(15deg); } 15% { opacity: 0; transform: scale(.2) rotate(60deg); } }
	@keyframes summon { from { transform: scale(.96); } 40% { transform: scale(1.045); } to { transform: none; } }
</style>
