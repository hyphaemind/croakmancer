<script lang="ts">
	import Dialog from './Dialog.svelte';
	type Props = { open: boolean; title: string; closeLabel: string; levels: number[]; selected: number; format: (v: number) => string; onselect: (index: number) => void; onclose: () => void };
	const { open, title, closeLabel, levels, selected, format, onselect, onclose }: Props = $props();
</script>

<Dialog {title} {open} {onclose} {closeLabel}>
	<div class="grid">
		{#each levels as level, i (level)}
			<button class:selected={i === selected} onclick={() => { onselect(i); onclose(); }}>{format(level)}</button>
		{/each}
	</div>
</Dialog>

<style>
	.grid {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(92px, 1fr));
		gap: 8px;
	}
	button {
		padding: 10px 6px;
		border-radius: 10px;
		border: 1px solid var(--ui-border);
		background: var(--ui-surface);
		font-weight: 600;
		font-variant-numeric: tabular-nums;
	}
	button.selected {
		border-color: var(--ui-accent);
		color: var(--ui-accent);
		box-shadow: var(--ui-glow);
	}
</style>
