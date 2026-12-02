<script lang="ts">
	import Icon from './Icon.svelte';
	type Props = { label: string; stopLabel: string; finishingLabel?: string; canStopReels?: boolean; idleLabel?: string; idleAmount?: string; state: 'idle' | 'spinning' | 'disabled'; autoplayRemaining?: number; freeSpins?: { remaining: number; label: string; showCount?: boolean }; onspin: () => void; onstop?: () => void; size?: number };
	const { label, stopLabel, finishingLabel, canStopReels = true, idleLabel, idleAmount, state, autoplayRemaining = 0, freeSpins, onspin, onstop, size = 104 }: Props = $props();
	const spinning = $derived(state === 'spinning');
const finishing = $derived(spinning && autoplayRemaining === 0 && !canStopReels);
const actionLabel = $derived(autoplayRemaining > 0 ? stopLabel : finishing ? finishingLabel ?? stopLabel : spinning ? stopLabel : idleLabel ?? label);
const visibleSpins = $derived(freeSpins?.showCount === false ? undefined : freeSpins);
</script>

<button
	class="spin"
	class:spinning
	class:bonus-spin={Boolean(freeSpins)}
	style="--s:{size}px"
	aria-label={visibleSpins ? `${actionLabel}: ${visibleSpins.remaining} ${visibleSpins.label}` : actionLabel}
	aria-disabled={finishing || undefined}
	disabled={state === 'disabled' || (spinning && !onstop)}
	onclick={() => { if (!finishing) spinning ? onstop?.() : onspin(); }}
>
	<span class="ring"></span>
	<span class="core">
		{#if visibleSpins}
			<span class="free"><strong class="free-count">{visibleSpins.remaining}</strong><small>{visibleSpins.label}</small></span>
		{:else if autoplayRemaining > 0}
			<span class="count">{autoplayRemaining}</span>
		{:else if finishing}
			<span class="finishing" aria-hidden="true">{finishingLabel}</span>
		{:else if spinning}
			<Icon name="stop" />
		{:else if idleAmount}
			<span class="idle-amount" aria-hidden="true"><strong>{label}</strong><small>{idleAmount}</small></span>
		{:else}
			<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 12a8 8 0 1 1-2.34-5.66M20 4v4.5h-4.5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" /></svg>
		{/if}
	</span>
</button>

<style>
	.finishing { font: 750 clamp(10px, 2.8vw, 13px)/1.15 system-ui, sans-serif; }
	.idle-amount { display: grid; gap: 2px; justify-items: center; align-content: center; height: 100%; min-width: 0; line-height: 1.05; }
	.idle-amount strong { font-size: var(--ui-cast-label-size, 14px); }
	.idle-amount small { font: 700 var(--ui-cast-amount-size, 12px)/1.1 system-ui, sans-serif; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
	.free { display: grid; justify-items: center; gap: 3px; line-height: 1; text-shadow: 0 2px 4px #000; }
	.free-count { font-variant-numeric: tabular-nums; }
	.free small { font-size: clamp(8px, .67vw, 12px); font-weight: 800; text-transform: uppercase; }
	.spin {
		position: relative;
		width: var(--s);
		height: var(--s);
		flex-shrink: 0;
		border-radius: 50%;
		border: none;
		padding: 0;
		background: radial-gradient(circle at 35% 30%, #fff3c4 0%, var(--ui-accent) 38%, var(--ui-accent-2) 100%);
		box-shadow: var(--ui-shadow), var(--ui-glow), inset 0 -6px 12px rgba(0, 0, 0, 0.35), inset 0 4px 10px rgba(255, 255, 255, 0.5);
		color: var(--ui-accent-text);
		transition: transform var(--ui-transition), filter var(--ui-transition);
	}
	.spin:hover:not(:disabled) {
		filter: brightness(1.08);
	}
	.spin:active:not(:disabled) {
		transform: scale(0.95);
	}
	.ring {
		position: absolute;
		inset: -6px;
		border-radius: 50%;
		border: 2px solid rgba(255, 210, 120, 0.55);
	}
	.spinning .ring {
		border-color: rgba(255, 210, 120, 0.9) transparent rgba(255, 210, 120, 0.9) transparent;
		animation: rotate 0.9s linear infinite;
	}
	.core {
		position: absolute;
		inset: 18%;
		display: grid;
		place-items: center;
	}
	.core :global(svg) {
		width: 70%;
		height: 70%;
	}
	.count {
		font-size: calc(var(--s) * 0.3);
		font-weight: 800;
	}
	@keyframes rotate {
		to {
			transform: rotate(360deg);
		}
	}
</style>
