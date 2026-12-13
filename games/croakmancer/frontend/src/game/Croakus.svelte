<script lang="ts">
	import { sneezeTrail } from './arcana';
	import { spellThread, wheelStage } from './spell-wheel';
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
	const beam = $derived(pose === 'point' && court.threadMs > 0 ? spellThread(
		{ x: place.left + place.w * .513, y: height - place.bottom - place.h * .406 },
		{ x: board.x + board.width / 2 - wheel.size * .5, y: board.y + wheel.y + wheel.size / 2 },
		court.threadMs,
	) : null);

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
	<svg class="thread" aria-hidden="true" width={width} height={height} fill="none">
		<defs>
			<radialGradient id="thread-bloom">
				<stop stop-color="#fffcd7"/><stop offset=".22" stop-color="#ffdb93" stop-opacity=".83"/>
				<stop offset=".58" stop-color="#db83ff" stop-opacity=".41"/><stop offset="1" stop-color="#9644fa" stop-opacity="0"/>
			</radialGradient>
		</defs>
		<g opacity={beam.opacity} stroke-linecap="round">
			<path d={beam.path} stroke="#915ae9" opacity=".25" stroke-width="10" />
			<path d={beam.path} stroke="#fac5ff" opacity=".62" stroke-width="4" />
			<path d={beam.path} stroke="#fffad9" stroke-width="1.8" />
			{#each beam.dust as mote, i}
				<path transform={`translate(${mote.x} ${mote.y + (i % 2 ? 7 : -6)}) scale(${1 - i * .21})`}
					d="M0 -8Q1 -1 5 0Q1 1 0 8Q-1 1 -5 0Q-1 -1 0 -8" fill="#ffe6a7"/>
			{/each}
		</g>
		<g transform={`translate(${beam.to.x} ${beam.to.y}) scale(${(portrait ? .65 : 1) * (1 + beam.flare * .85)})`}
			opacity={Math.max(beam.flare, beam.opacity)}>
			<circle r="27" fill="url(#thread-bloom)"/>
			<path d="M-24 0Q-1 -1 0 -17Q1 -1 24 0Q1 1 0 17Q-1 1 -24 0" fill="#fffce8"/>
		</g>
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
	.thread { position: absolute; inset: 0; z-index: 3; pointer-events: none; }
	.turbo .puff { animation-duration: .2s; animation-delay: .318s; }
	.turbo .cheer-glow { animation-duration: .33s; }
	.portrait .shadow { bottom: -4%; }
	@keyframes puff { from { transform: scale(.24); opacity: 0; } 23% { opacity: .72; } to { transform: translate(48%, -12%) scale(1.16); opacity: 0; } }
	@keyframes cheer-glow { 0% { opacity: 0; } 30% { opacity: .63; } 100% { opacity: 0; } }
	@media (prefers-reduced-motion: reduce) {
		.thread, .puff, .exhale, .cheer-glow { display: none; }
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
		.turbo[data-pose='point'] .crown-star { animation-duration: 1.3s; }
		.nimbus.casting { animation: summon 1.2s ease-out both; }
		.turbo .nimbus.casting { animation-duration: .62s; }
	}
	@keyframes glint { 0%, 16%, 100% { opacity: 0; transform: scale(.2) rotate(-25deg); } 6% { opacity: 1; transform: scale(1) rotate(15deg); } 15% { opacity: 0; transform: scale(.2) rotate(60deg); } }
	@keyframes summon { from { transform: scale(.96); } 40% { transform: scale(1.045); } to { transform: none; } }
</style>
