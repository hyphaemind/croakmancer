<script lang="ts">
	import Dialog from './Dialog.svelte';
	type Props = { open: boolean; title: string; message: string; quote?: (count: number) => string; options?: number[]; confirmLabel: string; cancelLabel: string; onconfirm: (count: number) => void; oncancel: () => void };
	const { open, title, message, quote, options = [10, 25, 50, 100], confirmLabel, cancelLabel, onconfirm, oncancel }: Props = $props();
	let choice = $state(10);
</script>

<Dialog {title} {open} onclose={oncancel} closeLabel={cancelLabel}>
	<p>{message}</p>
	<div class="options" role="radiogroup" aria-label={title}>
		{#each options as n (n)}
			<button role="radio" aria-checked={choice === n} class:selected={choice === n} onclick={() => (choice = n)}>{n}</button>
		{/each}
	</div>
	{#if quote}<p role="status" class="quote">{quote(choice)}</p>{/if}
	{#snippet footer()}
		<button onclick={oncancel}>{cancelLabel}</button>
		<button class="primary" onclick={() => onconfirm(choice)}>{confirmLabel}</button>
	{/snippet}
</Dialog>

<style>
	.quote { font: 650 .9rem/1.4 system-ui, sans-serif; font-variant-numeric: tabular-nums; }
	.options {
		display: flex;
		gap: 8px;
		flex-wrap: wrap;
	}
	.options button {
		flex: 1;
		min-width: 64px;
		padding: 12px;
		border-radius: 10px;
		border: 1px solid var(--ui-border);
		background: var(--ui-surface);
		font-weight: 700;
	}
	.options button.selected {
		border-color: var(--ui-accent);
		color: var(--ui-accent);
	}
</style>
