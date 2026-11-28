<script lang="ts">
	import Dialog from './Dialog.svelte';
	type Props = { open: boolean; title: string; message: string; actionLabel?: string; onaction?: () => void };
	const { open, title, message, actionLabel, onaction }: Props = $props();
</script>

<Dialog {title} {open}>
	<p>{message}</p>
	{#snippet footer()}
		{#if actionLabel && onaction}<button class="primary" onclick={onaction}>{actionLabel}</button>{/if}
	{/snippet}
</Dialog>
