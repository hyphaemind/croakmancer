<script lang="ts">
	type BoardRect = { x: number; y: number; width: number; height: number; rail: number; rim: number; cell: number };
	const { board, columns, rows, opening, bonus, reflection, source, reflectionKey, turbo }: {
		board: BoardRect;
		columns: number;
		rows: number;
		opening: number;
		bonus: boolean;
		reflection: string | undefined;
		source: number;
		reflectionKey: unknown;
		turbo: boolean;
	} = $props();
</script>

<div class="architecture" aria-hidden="true" style:left={`${board.x}px`} style:top={`${board.y}px`} style:width={`${board.width}px`} style:height={`${board.height}px`}
	style:--rail={`${board.rail}px`} style:--rim={`${board.rim}px`} style:--cols={columns} style:--rows={rows} style:--opening={`${opening * board.cell}px`} class:enchanted={bonus}>
	<div class="slate">
		{#each Array(rows * columns) as _, index (index)}
			<span class:alternate={(Math.floor(index / columns) + index % columns) % 2 === 1}></span>
		{/each}
	</div>
	<div class="frame">
		{#if reflection && !turbo}
			{#key reflectionKey}
				<i class="bounce-light" style:--hue={reflection} style:--source={`${source}%`}></i>
			{/key}
		{/if}
		{#each [0, 1, 2, 3] as corner (corner)}
			<svg class="filigree" viewBox="0 0 48 48" style:--corner={corner}>
				<path fill="#311b18" stroke="#d99d53" d="M2 42V2H42L31 9H17L9 17V31Z" />
				<path fill="#ffd37b" d="M6 36V6H36L22 8H11L8 11V22Z" />
				<path fill="#8b552e" stroke="#ffe193" d="M1 10L10 1L19 10L10 19Z" />
				<path fill="currentColor" d="M4 10L10 4L16 10L10 16Z" />
				<path fill="white" opacity=".7" d="M4 10L10 4V10Z" />
			</svg>
		{/each}
	</div>
</div>

<style>
	.architecture { position: absolute; z-index: 1; pointer-events: none; }
	/* Recessed compartments use the same square aperture as the reel mask. */
	.slate { position: absolute; inset: 0; display: grid; grid-template-columns: repeat(var(--cols), minmax(0, 1fr)); grid-template-rows: repeat(var(--rows), minmax(0, 1fr)); background: var(--court-cavity); clip-path: inset(var(--opening) 0 0); }
	.slate span { min-width: 0; border: 1px solid #5e55484f; border-right-color: #080709; border-bottom-color: #080709; background: radial-gradient(ellipse at 50% 28%, #211d26 0%, #17151d 50%, var(--court-cavity) 100%); box-shadow: inset 0 1px 2px #050406cc, inset 0 -1px #6f604625; }
	.slate span.alternate { background: radial-gradient(ellipse at 50% 28%, #1e1a23 0%, #16141c 50%, var(--court-cavity) 100%); }
	.enchanted .slate span { border-top-color: #84659658; border-left-color: #84659658; background: radial-gradient(ellipse at 50% 30%, #2a2034, #1d1728 52%, var(--court-cavity) 100%); }
	.enchanted .slate span.alternate { background: radial-gradient(ellipse at 50% 30%, #261e31, #1b1524 52%, var(--court-cavity) 100%); }
	.frame { position: absolute; inset: calc(var(--opening) - var(--rail)) calc(-1 * var(--rail)) calc(-1 * var(--rail)); border: var(--rail) solid transparent; border-image: var(--f1) 32 round; box-shadow: 0 0 0 1px #342112, 0 0 0 calc(var(--rim) - 1px) #100d0a, 0 0 0 var(--rim) #ba934f80, 0 16px 35px #070604c7; }
	.frame::after { content: ''; position: absolute; inset: 0; box-shadow: inset 0 0 0 1px #ddbe8059, inset 0 1px 13px #040302aa; }
	.frame .bounce-light {
		position: absolute; inset: calc(-1 * var(--rail)); border-radius: 3px; opacity: .65;
		box-shadow: inset 0 0 6px var(--hue), 0 0 22px var(--hue);
		mask-image: radial-gradient(ellipse 58% 85% at var(--source) 50%, #000 8%, transparent 97%);
	}
	.filigree { position: absolute; width: clamp(20px, calc(var(--rail) * 5.2), 48px); height: auto; color: #32ebb8; filter: drop-shadow(0 2px 2px #150c0d); }
	.filigree:nth-child(1), .filigree:nth-child(4) { left: calc(-1 * var(--rail) - 3px); }
	.filigree:nth-child(1), .filigree:nth-child(2) { top: calc(-1 * var(--rail) - 3px); }
	.filigree:nth-child(2), .filigree:nth-child(3) { right: calc(-1 * var(--rail) - 3px); }
	.filigree:nth-child(3), .filigree:nth-child(4) { bottom: calc(-1 * var(--rail) - 3px); }
	.filigree { rotate: calc(var(--corner) * 90deg); }
	.enchanted .filigree { color: #cf91ff; }
	@media (prefers-reduced-motion: no-preference) {
		.bounce-light { animation: reflected .65s ease-out both; }
	}
	@keyframes reflected { from { opacity: 0; } 28% { opacity: .68; } to { opacity: 0; } }
</style>
