<script lang="ts">
	type Props = { label: string; value: string; highlight?: boolean; align?: 'left' | 'center' | 'right' };
	const { label, value, highlight = false, align = 'center' }: Props = $props();
</script>

<div class="value" class:highlight style="text-align:{align}" aria-live={highlight ? 'polite' : 'off'}>
	<span class="label">{label}</span>
	<span class="amount">{value}</span>
</div>

<style>
	.value {
		display: flex;
		flex-direction: column;
		gap: 2px;
		min-width: 0;
	}
	.label {
		font-size: 11px;
		letter-spacing: 0.12em;
		text-transform: uppercase;
		color: var(--ui-text-dim);
		white-space: nowrap;
	}
	.amount {
		font-size: 18px;
		font-weight: 700;
		font-variant-numeric: tabular-nums;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}
	.highlight .amount {
		color: var(--ui-accent);
		text-shadow: 0 0 14px rgba(255, 170, 60, 0.55);
	}
</style>
