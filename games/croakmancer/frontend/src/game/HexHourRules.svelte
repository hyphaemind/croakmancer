<script lang="ts">
	import { asset } from './presentation';
	import { retrigger, triggerTable } from './rules';

	type Props = { t: (key: string, vars?: Record<string, string | number>) => string; heading?: boolean };
	const { t, heading = true }: Props = $props();
	const awards = triggerTable();
	const extra = retrigger();
</script>

<section class="hex-rules" aria-label={t('hexHourRules')}>
	{#if heading}
		<h3><img src={asset('symbols/S.png')} alt="" width="36" height="36" />{t('ruleHexHourHeading')}</h3>
	{/if}
	<p class="instruction">{t('hexHourHintLine')}</p>
	<table aria-label={t('ruleHexHourHeading')}>
		<thead>
			<tr><th scope="col">{t('hexbooksLabel')}</th><th scope="col">{t('freeSpinsLabel')}</th></tr>
		</thead>
		<tbody>
			{#each awards as award (award.books)}
				<tr><td>{award.books}</td><td>{award.spins}</td></tr>
			{/each}
		</tbody>
	</table>
	{#if extra}<p class="extra">{t('ruleRetrigger', extra)}</p>{/if}
</section>

<style>
	.hex-rules {
		box-sizing: border-box;
		max-inline-size: 30rem;
		padding: clamp(12px, 2vw, 18px);
		border: 1px solid #ba96d368;
		border-radius: 8px;
		background: linear-gradient(145deg, #2d2238, #1c1824 68%);
		color: #f6ead7;
		font: 500 14px/1.4 system-ui, sans-serif;
	}
	h3 {
		display: flex;
		align-items: center;
		gap: 8px;
		margin: 0 0 6px;
		color: #e3bafd;
		font: 700 clamp(17px, 3vw, 22px)/1.2 var(--ui-font-display, Georgia, serif);
	}
	h3 img { flex: none; object-fit: contain; }
	p { margin: 0; }
	.instruction { color: #e9ddee; }
	table { width: 100%; margin-block: 10px; border-collapse: collapse; table-layout: fixed; font-variant-numeric: tabular-nums; }
	th, td { padding: 6px 8px; text-align: start; border-bottom: 1px solid #b796ca38; }
	th { color: #dbbde9; font-size: 12px; font-weight: 700; }
	td { font-size: 16px; font-weight: 700; }
	tr > :last-child { text-align: end; }
	td:last-child { color: #ffe0a5; }
	.extra { color: #e9ddee; font-size: 13px; }
</style>
