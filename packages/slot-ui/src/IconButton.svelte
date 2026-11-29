<script lang="ts">
	import type { Snippet } from 'svelte';
	type Props = { label: string; onclick?: () => void; disabled?: boolean; active?: boolean; children: Snippet; size?: number };
	const { label, onclick, disabled = false, active = false, children, size = 48 }: Props = $props();
</script>

<button class="icon" class:active aria-label={label} title={label} {disabled} {onclick} style="--s:{size}px">
	{@render children()}
</button>

<style>
	.icon {
		width: var(--s);
		height: var(--s);
		border-radius: 50%;
		border: 1px solid var(--ui-border);
		background: var(--ui-surface);
		display: grid;
		place-items: center;
		transition: background var(--ui-transition), transform var(--ui-transition);
	}
	.icon:hover:not(:disabled) {
		background: var(--ui-surface-strong);
	}
	.icon:active:not(:disabled) {
		transform: scale(0.94);
	}
	.icon.active {
		border-color: var(--ui-accent);
		box-shadow: var(--ui-glow);
		color: var(--ui-accent);
	}
	.icon :global(svg) {
		width: 55%;
		height: 55%;
	}
</style>
