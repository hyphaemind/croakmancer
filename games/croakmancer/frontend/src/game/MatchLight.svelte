<script lang="ts">
	import type { CourtState } from './court.svelte';
	import { engraving, illuminator } from './match-light';

	const { court, board }: {
		court: CourtState; board: { x: number; y: number; width: number; height: number; cell: number };
	} = $props();

	let canvas: HTMLCanvasElement;
	const cells = $derived(engraving(court.matchCells, court.chainDepth));
	const resolution = $derived(Math.min(2, window.devicePixelRatio || 1, Math.sqrt(1100000 / (board.width * board.height))));
	let paint: ReturnType<typeof illuminator> | undefined;
	$effect(() => {
		if (!paint) {
			const ctx = canvas.getContext('2d');
			if (!ctx) return;
			paint = illuminator(ctx);
		}
		if (!cells.length) return;
		paint(cells, canvas.width, canvas.height, board.cell * canvas.width / board.width,
			court.matchRead, court.matchRelease, court.matchStill);
	});
</script>

<canvas class:match-cells={cells.length > 0} aria-hidden="true" hidden={!cells.length} bind:this={canvas}
	width={Math.round(board.width * resolution)} height={Math.round(board.height * resolution)}
	style:width={`${board.width}px`} style:height={`${board.height}px`}
	style:left={`${board.x}px`} style:top={`${board.y}px`}></canvas>

<style>
	.match-cells { position: absolute; z-index: 7; pointer-events: none; }
	canvas[hidden] { display: none; }
</style>