<script lang="ts">
	import Dialog from './Dialog.svelte';
	type Props = { open: boolean; title: string; message: string; confirmLabel: string; cancelLabel: string; onconfirm: () => void; oncancel: () => void };
	const { open, title, message, confirmLabel, cancelLabel, onconfirm, oncancel }: Props = $props();
</script>

<Dialog {title} {open} onclose={oncancel} closeLabel={cancelLabel}>
	<p>{message}</p>
	{#snippet footer()}
		<button onclick={oncancel}>{cancelLabel}</button>
		<button class="primary" onclick={onconfirm}>{confirmLabel}</button>
	{/snippet}
</Dialog>
