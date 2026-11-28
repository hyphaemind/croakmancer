<script lang="ts">
	type Props = { progress: number; title: string; label: string; logo?: string };
	const { progress, title, label, logo }: Props = $props();
</script>

<div class="loading" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow={Math.round(progress * 100)} aria-label={label}>
	{#if logo}<img src={logo} alt={title} />{:else}<h1>{title}</h1>{/if}
	<div class="bar"><div class="fill" style="width:{Math.round(progress * 100)}%"></div></div>
	<p>{label}</p>
</div>

<style>
	.loading {
		position: absolute;
		inset: 0;
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 22px;
		background: radial-gradient(ellipse at 50% 40%, #2a1608 0%, #07070a 70%);
		color: var(--ui-text);
		z-index: 100;
	}
	img {
		width: min(560px, 76vw);
		height: auto;
	}
	h1 {
		font-family: var(--ui-font-display);
		letter-spacing: 0.1em;
	}
	.bar {
		width: min(420px, 70vw);
		height: 6px;
		border-radius: 3px;
		background: rgba(255, 255, 255, 0.12);
		overflow: hidden;
	}
	.fill {
		height: 100%;
		background: linear-gradient(90deg, var(--ui-accent-2), var(--ui-accent));
		box-shadow: var(--ui-glow);
		transition: width 200ms ease;
	}
	p {
		margin: 0;
		font-size: 12px;
		letter-spacing: 0.2em;
		text-transform: uppercase;
		color: var(--ui-text-dim);
	}
</style>
