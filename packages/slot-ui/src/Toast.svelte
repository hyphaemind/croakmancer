<script lang="ts">
	const { message }: { message: string | null } = $props();
</script>

{#if message}
	<div class="toast" role="status">{message}</div>
{/if}

<style>
	.toast {
		position: absolute;
		left: 50%;
		top: 14px;
		transform: translateX(-50%);
		padding: 10px 18px;
		border-radius: 999px;
		background: rgba(20, 14, 10, 0.92);
		border: 1px solid var(--ui-accent);
		color: var(--ui-text);
		font-weight: 600;
		z-index: 40;
		box-shadow: var(--ui-shadow);
		max-width: 90%;
		text-align: center;
	}
</style>
