<script lang="ts">
	import type { CourtState, Transfer } from './court.svelte';
	import Reliquary from './Reliquary.svelte';

	const { court, transfer, label, value }: {
		court: CourtState; transfer: Transfer; label: string; value: string;
	} = $props();
	const ramp = (p: number, from: number, to: number) => {
		const t = Math.max(0, Math.min(1, (p - from) / (to - from)));
		return t * t * (3 - 2 * t);
	};
	// Measure after layout, not on every frame. The seal can change course on rotation.
	let anchors = $state.raw<{ x: number; y: number }[]>([]);
	$effect(() => {
		function measure() {
			const board = court.anchor('board');
			if (!board) return;
			anchors = [court.anchor('vault') ?? board, board, court.anchor('total') ?? board];
		}
		measure();
		const observer = new ResizeObserver(measure);
		for (const name of ['vault', 'board', 'total']) {
			const el = court.anchors[name];
			if (el) observer.observe(el);
		}
		window.addEventListener('resize', measure);
		return () => { observer.disconnect(); window.removeEventListener('resize', measure); };
	});
	const p = $derived(transfer.p);
	const lift = $derived(transfer.still ? 1 : ramp(p, .085, .304));
	const settle = $derived(transfer.still ? 0 : ramp(p, .705, .94));
	const open = $derived(transfer.still ? 1 : ramp(p, .205, .33) - ramp(p, .678, .79));
	const seal = $derived.by(() => {
		const [start, center, end] = anchors;
		if (!center) return;
		const [a, b, t] = lift < 1 ? [start, center, lift] : [center, end, settle];
		const arc = Math.sin(Math.PI * t);
		const opacity = transfer.still ? ramp(p, 0, .12) - ramp(p, .88, 1) : ramp(p, .045, .13) - ramp(p, .94, 1);
		return {
			x: a.x + (b.x - a.x) * t + Math.sign(b.y - a.y) * arc * 25,
			y: a.y + (b.y - a.y) * t - Math.min(70, Math.abs(b.x - a.x) * .21) * arc,
			scale: .44 + .56 * lift - .76 * settle,
			tilt: arc * (lift < 1 ? -24 : 18), opacity,
		};
	});
</script>

{#if seal}
	<div class="transfer" role="status" style:opacity={seal.opacity} style:--open={open}
		style:transform={`translate3d(${seal.x}px,${seal.y}px,0)`}>
		<div class="warrant">
			<span>{label}</span>
			<strong style:font-size={`${Math.min(1, 8 / value.length)}em`}>{value}</strong>
		</div>
		<div class="seal" style:transform={`translate(-50%, ${-50 - open * 80}%) rotate(${seal.tilt}deg) scale(${seal.scale})`}>
			<Reliquary />
		</div>
	</div>
{/if}

<style>
	.transfer {
		position: absolute; inset: 0 auto auto 0; width: 0; height: 0; z-index: 9; pointer-events: none;
		font: 800 clamp(26px, 7vmin, 48px)/1 var(--ui-font-body); text-align: center;
	}
	.seal { position: absolute; width: 1.82em; height: 1.82em; filter: drop-shadow(0 .1em .08em #140e07) drop-shadow(0 0 .28em #ffb536aa); }
	.warrant {
		position: absolute; display: grid; align-content: center; justify-items: center; gap: .12em;
		width: 7.8em; height: 3.2em; opacity: var(--open); white-space: nowrap; box-sizing: border-box;
		padding-top: .38em; transform: translate(-50%, -50%) scaleX(calc(.55 + .45 * var(--open)));
		background: radial-gradient(ellipse at top, #216353, #0a2726 55%, #071117 95%) padding-box,
			linear-gradient(115deg, #98632c, #ffe58d 12%, #8d5422 38%, #ffeca1 62%, #9e5f22 85%, #ffdd77) border-box;
		border: .1em solid transparent; border-radius: .85em .18em;
		box-shadow: inset 0 0 0 .08em #321b10, inset 0 0 0 .11em #c39950, 0 .26em .6em #020508e0;
	}
	.warrant::before, .warrant::after {
		content: ''; position: absolute; top: 46%; width: .24em; height: .24em; transform: rotate(45deg);
		background: linear-gradient(120deg, #fff9bb, #e59f37 59%, #79411b); box-shadow: 0 0 .22em #fba836aa;
	}
	.warrant::before { left: .34em; }
	.warrant::after { right: .34em; }
	span { font: 800 .49em/1.15 var(--ui-font-marquee); letter-spacing: .065em; text-transform: uppercase; color: #ffd47f; text-shadow: 0 2px 2px #100908; }
	strong { color: #fff3ce; font-variant-numeric: tabular-nums; text-shadow: 0 .05em #81451f, 0 .09em .12em #100908; }
</style>
