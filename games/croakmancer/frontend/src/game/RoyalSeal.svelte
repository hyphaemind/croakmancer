<script lang="ts">
	import { clamp, sealClosure, sealEase, ROYAL_SEAL_ART, type HexbookView } from './hexbook';
	import { asset } from './presentation';

	const { frame, w, h, ink }: { frame: HexbookView; w: number; h: number; ink: string } = $props();
	const leaves = [-1, 1];
	const motes = Array.from({ length: 26 }, (_, i) => ({ i, y: (i * 59 % 37) / 36, v: .24 + (i * 23 % 29) / 29, side: i % 2 ? 1 : -1 }));

	const royal = $derived(frame.variant === 'toadpocalypse' || frame.variant === 'strong');
	const natural = $derived(frame.variant === 'natural' || frame.variant === 'strong');
	const close = $derived(sealClosure(frame.phase, frame.p, frame.closeFrom));
	const opening = $derived(frame.phase === 'reveal' ? sealEase(frame.p) : 0);
	const impact = $derived(frame.phase === 'swallow' && !frame.reduced && frame.closeFrom === undefined ? Math.sin(frame.p * Math.PI) * (royal ? 1 : .56) : 0);
	const beam = $derived(frame.phase === 'reveal' && !frame.reduced ? (1 - opening) * Math.sin(clamp(opening * 5) * Math.PI / 2) : 0);
	const shade = $derived(frame.phase === 'bind' ? .28 * frame.p : frame.phase === 'open' ? .28 + .22 * frame.p : 0);
	const light = $derived(Math.min(.76, impact * .72 + beam * .66 + close * .12));

	function pose(side: number) {
		if (frame.reduced) {
			const travel = frame.phase === 'swallow' ? 1 - sealEase(frame.p) : frame.phase === 'reveal' ? opening : 0;
			return `translateX(${side * travel * 105}%)`;
		}
		const shut = clamp(close + (1 - close) * (side < 0 ? .045 : 0));
		const travel = frame.phase === 'reveal' ? opening * 1.09 : 1 - shut;
		const turn = frame.phase === 'reveal' ? opening * 58 : (1 - shut) * -27;
		const drop = frame.exit && frame.phase !== 'reveal' ? (1 - shut) * (side < 0 ? -.36 : -.22) : 0;
		return `translate3d(${side * travel * 106}%, ${drop * 100}%, 0) rotateY(${-side * turn}deg)`;
	}
</script>

<div class="cinematic" style:--ink={ink} aria-hidden="true">
	<div class="dim" style:opacity={shade}></div>
	{#if frame.phase === 'bind' && natural && !frame.reduced && frame.sources.length}
		<svg class="glyphs" viewBox={`0 0 ${w} ${h}`} focusable="false">
			{#each frame.sources as source, i (i)}
				{@const p = sealEase((frame.p - i * .045) / .88)}
				{@const x = source.x * w * (1 - p) + w * .5 * p}
				{@const y = source.y * h * (1 - p) + h * .49 * p - Math.sin(p * Math.PI) * h * .1}
				{@const size = Math.min(w, h) * (.075 - p * .035)}
				<path d={`M${source.x * w} ${source.y * h} Q${(x + source.x * w) / 2} ${y + h * .08} ${x} ${y}`} opacity={Math.sin(p * Math.PI) * .76} />
				<image href={asset('symbols/S.png')} x={x - size / 2} y={y - size / 2} width={size} height={size} opacity={(1 - p ** 4) * clamp(frame.p * 6)} />
			{/each}
		</svg>
	{/if}
	<div class="gate">
		{#each leaves as side (side)}
			<div class="leaf" class:left={side < 0} style:transform={pose(side)}>
				<img src={asset(ROYAL_SEAL_ART)} alt="" draggable="false" />
				{#if !frame.reduced}<i style:opacity={light}></i>{/if}
			</div>
		{/each}
	</div>
	{#if !frame.reduced && (impact > 0 || beam > 0)}
		<div class="seal-light" style:opacity={impact * .36 + beam * .46}></div>
		<svg class="debris" viewBox={`0 0 ${w} ${h}`} focusable="false">
			{#each motes.slice(0, royal ? 26 : 16) as {i, y, v, side} (i)}
				{@const p = frame.p}
				{@const px = w * (.5 + side * p * v * .50)}
				{@const py = h * (.48 + (y - .5) * (.25 + p * 1.06) + p * p * .17)}
				<path d={`M${px} ${py}l${side * (4 + v * 23) * (1 - p)} ${-v * 5}`} opacity={Math.sin(p * Math.PI) * (1 - p) * (royal ? .94 : .70)} stroke-width={i % 4 === 0 ? 3 : 1.2} />
			{/each}
		</svg>
	{/if}
</div>

<style>
	.cinematic, .dim, .glyphs, .gate, .debris, .seal-light { position: absolute; inset: 0; width: 100%; height: 100%; }
	.cinematic { pointer-events: none; }
	.dim { background: radial-gradient(ellipse, #38211c 12%, #05030a 82%); }
	.glyphs { filter: drop-shadow(0 0 7px var(--ink)); }
	.glyphs path { fill: none; stroke: var(--ink); stroke-width: 2.5; }
	.gate { perspective: max(500px, 88dvw); }
	.leaf { position: absolute; inset: 0 0 0 calc(50% - .5px); background: #1d1b16; overflow: hidden; transform-origin: 100% 50%; }
	.left { inset: 0 calc(50% - .5px) 0 0; transform-origin: 0 50%; }
	img { position: absolute; top: 50%; left: 0; width: max(200%, 179.19dvh); height: auto; max-width: none; transform: translate(-50%, -50%); }
	.left img { left: 100%; }
	i { position: absolute; inset: 0; background: radial-gradient(ellipse at 0 50%, var(--ink), transparent 58%); mix-blend-mode: screen; }
	.left i { background: radial-gradient(ellipse at 100% 50%, var(--ink), transparent 58%); }
	i::after { content: ''; position: absolute; inset: 0 auto 0 0; width: 3px; background: linear-gradient(transparent, var(--ink), transparent); box-shadow: 0 0 32px 4px var(--ink); }
	.left i::after { inset: 0 0 0 auto; }
	.seal-light { background: radial-gradient(ellipse 22% 47% at 50% 50%, var(--ink), transparent 85%); mix-blend-mode: screen; }
	.debris path { stroke: var(--ink); stroke-linecap: round; }
</style>
