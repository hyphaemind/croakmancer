<script lang="ts">
	import Astrolabe from './Astrolabe.svelte';
	import { asset } from './presentation';
	import type { CourtState } from './court.svelte';
	type Box = { x: number; y: number; width: number; height: number };
	type Props = { court: CourtState; portrait: boolean; width: number; height: number; bar: number; board: Box; top: number; supporting?: number; envelopeTop?: number };
	const { court, portrait, width, height, bar, board, top, supporting, envelopeTop }: Props = $props();
	const ASPECT = 637 / 500; // croakus_stand.webp height / width
	let el = $state<HTMLDivElement>();

	/**
	 * Landscape: the throne stands on the hall floor left of the board, feet just above the control bar.
	 * Portrait: a smaller Croakus left of the spell slot, above the board. No card, no frame.
	 */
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
		// Leave a narrow margin for the frame and the existing sneeze/cheer poses.
		const left = Math.max(6, height * .014);
		const right = board.x - board.width / 6 * .14;
		const floor = height - bar - 3;
		const h = Math.max(20, Math.min(height * .68, (right - left) * ASPECT, floor - top));
		const w = h / ASPECT;
		return { left: right - w, bottom: height - floor, w, h };
	});
	const pose = $derived(court.croakus.pose);
	// Pointing beam: from the scepter head to the spell wheel, only while a spell is being cast.
	const beam = $derived.by(() => {
		if (pose !== 'point' || !el) return null;
		void court.croakus.key;
		// The wheel grows to the board centre while it is cast.
		const r = el.getBoundingClientRect();
		if (!r.width) return null;
		return { x1: r.left + r.width * 0.5, y1: r.top + r.height * 0.5, x2: board.x + board.width / 2, y2: board.y + board.height / 2 };
	});
</script>

<div class="croakus" class:portrait bind:this={el} data-pose={pose}
	style:left={`${place.left}px`} style:bottom={`${place.bottom}px`} style:width={`${place.w}px`} style:height={`${place.h}px`}
	style:--art={`url('${asset('ui/croakus_stand.webp')}')`}>
	<div class="nimbus" class:casting={pose === 'point'} class:lit={Boolean(court.matchCells.length)} class:bonus={envelopeTop !== undefined}>
		<Astrolabe active={pose === 'point'} />
	</div>
	<div class="shadow"></div>
	<div class="figure">
		<img src={asset('ui/croakus_stand.webp')} alt="" draggable="false" />
		<div class="light"></div>
		<div class="crown-star"></div>
		{#if pose === 'sneeze'}<div class="puff"></div>{/if}
		{#if pose === 'cheer'}<div class="cheer-glow"></div>{/if}
	</div>
</div>
{#if beam}
	<svg class="beam" aria-hidden="true" width={width} height={height}>
		<defs><linearGradient id="beam-g" x1={beam.x1} y1={beam.y1} x2={beam.x2} y2={beam.y2} gradientUnits="userSpaceOnUse">
			<stop offset="0" stop-color="#ffe7a6" stop-opacity="0.95" /><stop offset="1" stop-color="#c58cff" stop-opacity="0.85" /></linearGradient></defs>
		<path d={`M${beam.x1},${beam.y1} Q${(beam.x1 + beam.x2) / 2},${Math.min(beam.y1, beam.y2) - 90} ${beam.x2},${beam.y2}`} />
	</svg>
{/if}

<style>
	.croakus { position: absolute; z-index: 1; pointer-events: none; }
	.shadow { position: absolute; left: -12%; right: -12%; bottom: -5%; height: 11%; border-radius: 50%;
		background: radial-gradient(closest-side, #050304d0, #05030470 55%, transparent); }
	.figure { position: absolute; inset: 0; transform-origin: 50% 100%; transition: transform .28s ease-out; }
	img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; object-position: bottom;
		filter: brightness(1.08) saturate(1.09) drop-shadow(0 6px 10px #0009); }
	/* Warm candle light from the hall's left candelabra, clipped to the figure's own alpha. */
	.light { position: absolute; inset: 0; mix-blend-mode: soft-light; -webkit-mask: var(--art) bottom / contain no-repeat; mask: var(--art) bottom / contain no-repeat;
		background: linear-gradient(100deg, #ffb45ccc 0%, #ffb45c55 32%, transparent 58%), linear-gradient(0deg, #1a0d0590 0%, transparent 30%); }
	[data-pose='point'] .figure { transform: rotate(1.4deg); }
	[data-pose='sneeze'] .figure { animation: sneeze .58s ease-in-out both; }
	[data-pose='cheer'] .figure { animation: cheer .58s ease-out both; }
	.cheer-glow { position: absolute; inset: -6%; mix-blend-mode: screen; -webkit-mask: var(--art) bottom / contain no-repeat; mask: var(--art) bottom / contain no-repeat;
		background: radial-gradient(closest-side, #ffe9ad, #ffb45c66 55%, transparent); animation: cheer-glow .66s ease-out both; }
	.puff { position: absolute; left: 30%; top: 22%; width: 40%; aspect-ratio: 1; border-radius: 50%;
		background: radial-gradient(closest-side, #fff6dc80, #e9dcff40 60%, transparent); animation: puff .62s ease-out both; }
	.beam { position: fixed; inset: 0; z-index: 3; pointer-events: none; overflow: visible; }
	.beam path { fill: none; stroke: url(#beam-g); stroke-width: 4; stroke-linecap: round; filter: drop-shadow(0 0 6px #ffd98a);
		stroke-dasharray: 2000; stroke-dashoffset: 2000; animation: draw .45s ease-out forwards, fadeout .5s ease-in 1.1s forwards; }
	.portrait .shadow { bottom: -4%; }
	@keyframes sneeze { 38% { transform: rotate(1deg); } 60% { transform: rotate(-1.6deg); } 100% { transform: none; } }
	@keyframes puff { from { transform: scale(.55); opacity: .75; } to { transform: scale(1.07) translateY(-8%); opacity: 0; } }
	@keyframes cheer { 40% { transform: translateY(-1%); } 100% { transform: none; } }
	@keyframes cheer-glow { 0% { opacity: 0; } 30% { opacity: .63; } 100% { opacity: 0; } }
	@keyframes draw { to { stroke-dashoffset: 0; } }
	@keyframes fadeout { to { opacity: 0; } }
	@media (prefers-reduced-motion: reduce) {
		.figure { transition: none; transform: none !important; animation: none !important; }
		.puff, .cheer-glow { display: none; }
		.beam path { animation: none; }
		.beam path { stroke-dashoffset: 0; }
	}
	.nimbus {
		position: absolute; width: 112%; left: -6%; top: -5%; aspect-ratio: 1; opacity: .58;
		background: radial-gradient(closest-side, #4ff5bc33 36%, #2adaac3d 75%, transparent);
		transition: opacity .22s ease-out;
	}
	.nimbus.bonus { --jewel: #e998ff; background: radial-gradient(closest-side, #9957ef44 40%, #d877fe40 75%, transparent); }
	.nimbus.lit, .nimbus.casting { opacity: 1; }
	.crown-star { position: absolute; top: 28%; left: 46%; width: 9%; aspect-ratio: 1; background: #fffbdc; opacity: 0;
		clip-path: polygon(50% 0, 56% 39%, 86% 18%, 61% 45%, 100% 50%, 61% 56%, 82% 80%, 56% 61%, 50% 100%, 44% 61%, 20% 80%, 39% 55%, 0 50%, 40% 45%, 18% 15%, 45% 39%); }
	@media (prefers-reduced-motion: no-preference) {
		.crown-star { animation: glint 8.5s ease-out infinite; }
		[data-pose='point'] .crown-star { animation: glint 2.5s ease-out both; }
		.nimbus.casting { animation: summon 1.2s ease-out both; }
	}
	@keyframes glint { 0%, 16%, 100% { opacity: 0; transform: scale(.2) rotate(-25deg); } 6% { opacity: 1; transform: scale(1) rotate(15deg); } 15% { opacity: 0; transform: scale(.2) rotate(60deg); } }
	@keyframes summon { from { transform: scale(.96); } 40% { transform: scale(1.045); } to { transform: none; } }
</style>
