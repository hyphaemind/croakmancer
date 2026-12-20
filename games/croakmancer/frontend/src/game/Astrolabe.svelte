<script lang="ts">
	// Twelve lily petals, a dial and four compass jewels. The stage supplies the pigment.
	const { active = false, fixed = false }: { active?: boolean; fixed?: boolean } = $props();
</script>

<svg class:active viewBox="-124 -124 248 248" fill="none" stroke="currentColor" aria-hidden="true" focusable="false">
	<circle r="112" opacity=".46" stroke-width=".8" />
	<circle r="106" stroke-width="1.4" />
	<circle r="96" opacity=".8" />
	<circle r="91" stroke-width=".7" />
	<g class:dial={!fixed}>
		<circle r="110" stroke="none" fill="none" />
		<circle r="100" stroke-width="4" stroke-dasharray="1 7.72665" />
		{#each Array(12) as _, i}
			<g transform={`rotate(${i * 30})`}>
				<path d="M0 -91Q-23 -68 0 -27Q23 -68 0 -91ZM0 -78V-50" stroke-width=".7" opacity=".83" />
				<path d="M0 -110L3 -106 0 -101 -3 -106Z" fill="#ffe8a0" stroke-width=".6" />
				<path d="M-13 -71L0 -48 13 -71" stroke-width=".6" />
			</g>
		{/each}
	</g>
	<g class:counter={!fixed}>
		<circle r="78" stroke="none" fill="none" />
		<circle r="75" stroke-width="1.5" stroke-dasharray="1.6 8.217" opacity=".7" />
		{#each Array(4) as _, i}
			<g transform={`rotate(${i * 90 + 45})`}>
				<path d="M0 -78L2.6 -75 0 -72 -2.6 -75Z" fill="var(--jewel, #61ffd6)" stroke="none" opacity=".88" />
			</g>
		{/each}
	</g>
	{#each Array(4) as _, i}
		<g transform={`rotate(${i * 90})`}>
			<path d="M-27 -102Q-11 -108 -8 -114L0 -121 8 -114Q11 -108 27 -102L7 -103 0 -96 -7 -103Z" fill="#492c22" />
			<path d="M0 -118L6 -108 0 -99 -6 -108Z" fill="var(--jewel, #61ffd6)" stroke="#ffe39e" />
			<path d="M-6 -108L0 -118V-108Z" fill="#fffde9" stroke="none" />
		</g>
	{/each}
</svg>

<style>
	svg { display: block; width: 100%; height: 100%; color: var(--metal, #ffda8e); pointer-events: none; }
	.active { filter: drop-shadow(0 0 4px var(--jewel, #61ffd6)) drop-shadow(0 0 11px #b668ff4d); }
	@media (prefers-reduced-motion: no-preference) {
		.dial, .counter { transform-box: fill-box; transform-origin: 50% 50%; }
		.dial { animation: orbit 36s linear infinite; }
		.counter { animation: orbit-reverse 24s linear infinite; }
	}
	@keyframes orbit { to { transform: rotate(1turn); } }
	@keyframes orbit-reverse { to { transform: rotate(-1turn); } }
</style>
