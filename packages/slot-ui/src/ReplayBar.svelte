<script lang="ts">
	type Props = {
		status: 'loading' | 'ready' | 'playing' | 'done' | 'error';
		playLabel: string;
		playAgainLabel: string;
		costLabel: string;
		realCostLabel: string;
		winLabel: string;
		mode: string;
		cost: string | null;
		realCost: string | null;
		win: string | null;
		onplay: () => void;
	};
	const p: Props = $props();
</script>

<div class="replay">
	<div class="info">
		<span>{p.mode.toUpperCase()}{p.cost ? `: ${p.cost}` : ''}</span>
		{#if p.realCost}<span>{p.realCostLabel}: {p.realCost}</span>{/if}
		{#if p.win && p.status === 'done'}<span class="win">{p.winLabel}: {p.win}</span>{/if}
	</div>
	<button class="play" disabled={p.status === 'loading' || p.status === 'playing' || p.status === 'error'} onclick={p.onplay}>
		{p.status === 'done' ? p.playAgainLabel : p.playLabel}
	</button>
</div>

<style>
	.replay {
		position: absolute;
		left: 0;
		right: 0;
		bottom: 0;
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 12px;
		padding: 10px 16px;
		background: var(--ui-bg);
		border-top: 1px solid var(--ui-border);
		color: var(--ui-text);
		flex-wrap: wrap;
	}
	.info {
		display: flex;
		gap: 16px;
		flex-wrap: wrap;
		font-weight: 600;
		font-size: 14px;
	}
	.win {
		color: var(--ui-accent);
	}
	.play {
		padding: 12px 28px;
		border-radius: 999px;
		border: none;
		background: linear-gradient(180deg, var(--ui-accent), var(--ui-accent-2));
		color: var(--ui-accent-text);
		font-weight: 800;
		letter-spacing: 0.06em;
		text-transform: uppercase;
	}
</style>
