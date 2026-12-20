<script lang="ts">
	import type { Snippet } from 'svelte';
	import Dialog from './Dialog.svelte';

	export interface PaytableEntry {
		id: string;
		name: string;
		image?: string;
		pays: { count: string; amount: string }[];
		note?: string;
	}
	export interface ModeInfo {
		name: string;
		cost: string;
		rtp: string;
		maxWin: string;
		description: string;
	}
	export interface InfoContent {
		title: string;
		closeLabel: string;
		tabs: { paytable: string; rules: string; modes: string; guide: string; disclaimer: string };
		paytable: PaytableEntry[];
		rules: { heading: string; text: string }[];
		modes: ModeInfo[];
		modesHeadings: { name: string; cost: string; rtp: string; maxWin: string };
		guide: { label: string; text: string }[];
		disclaimer: string;
		footer: string;
	}

	type Props = {
		open: boolean; content: InfoContent; onclose: () => void;
		headerActions?: Snippet;
		renderRule?: Snippet<[InfoContent['rules'][number], Snippet]>;
	};
	const { open, content, onclose, headerActions, renderRule }: Props = $props();
	type Tab = keyof InfoContent['tabs'];
	let tab = $state<Tab>('paytable');
	const tabs: Tab[] = ['paytable', 'rules', 'modes', 'guide', 'disclaimer'];
</script>

<Dialog title={content.title} {open} {onclose} closeLabel={content.closeLabel} {headerActions} wide>
	<div class="tabs" role="tablist">
		{#each tabs as t (t)}
			<button role="tab" aria-selected={tab === t} class:active={tab === t} onclick={() => (tab = t)}>{content.tabs[t]}</button>
		{/each}
	</div>
	{#if tab === 'paytable'}
		<div class="paytable">
			{#each content.paytable as s (s.id)}
				<div class="sym">
					{#if s.image}<img src={s.image} alt={s.name} loading="lazy" />{/if}
					<div>
						<h3>{s.name}</h3>
						{#each s.pays as pay (pay.count)}<div class="pay"><span>{pay.count}</span><strong>{pay.amount}</strong></div>{/each}
						{#if s.note}<p class="note">{s.note}</p>{/if}
					</div>
				</div>
			{/each}
		</div>
	{:else if tab === 'rules'}
		{#each content.rules as r (r.heading)}
			{#snippet defaultRule()}
				<h3>{r.heading}</h3>
				<p>{r.text}</p>
			{/snippet}
			{#if renderRule}{@render renderRule(r, defaultRule)}{:else}{@render defaultRule()}{/if}
		{/each}
	{:else if tab === 'modes'}
		<table>
			<thead><tr><th>{content.modesHeadings.name}</th><th>{content.modesHeadings.cost}</th><th>{content.modesHeadings.rtp}</th><th>{content.modesHeadings.maxWin}</th></tr></thead>
			<tbody>
				{#each content.modes as m (m.name)}
					<tr><td>{m.name}</td><td>{m.cost}</td><td>{m.rtp}</td><td>{m.maxWin}</td></tr>
					<tr class="desc"><td colspan="4">{m.description}</td></tr>
				{/each}
			</tbody>
		</table>
	{:else if tab === 'guide'}
		<dl>
			{#each content.guide as g (g.label)}<dt>{g.label}</dt><dd>{g.text}</dd>{/each}
		</dl>
	{:else}
		<p>{content.disclaimer}</p>
	{/if}
	<p class="footer">{content.footer}</p>
</Dialog>

<style>
	.tabs {
		display: flex;
		gap: 6px;
		flex-wrap: wrap;
		margin-bottom: 14px;
	}
	.tabs button {
		padding: 8px 12px;
		border-radius: 999px;
		border: 1px solid var(--ui-border);
		background: var(--ui-surface);
		font-size: 13px;
		font-weight: 600;
	}
	.tabs button.active {
		border-color: var(--ui-accent);
		color: var(--ui-accent);
	}
	.paytable {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
		gap: 12px;
	}
	.sym {
		display: flex;
		gap: 12px;
		align-items: center;
		padding: 10px;
		border-radius: var(--ui-radius);
		background: var(--ui-surface);
	}
	img {
		width: 72px;
		height: 72px;
		object-fit: contain;
	}
	h3 {
		margin: 0 0 4px;
		font-size: 14px;
		color: var(--ui-accent);
	}
	.pay {
		display: flex;
		justify-content: space-between;
		gap: 12px;
		font-size: 13px;
		font-variant-numeric: tabular-nums;
	}
	.note {
		font-size: 12px;
		color: var(--ui-text-dim);
		margin: 4px 0 0;
	}
	table {
		width: 100%;
		border-collapse: collapse;
		font-size: 14px;
	}
	th,
	td {
		text-align: left;
		padding: 8px 6px;
		border-bottom: 1px solid var(--ui-border);
	}
	tr.desc td {
		color: var(--ui-text-dim);
		font-size: 13px;
	}
	dt {
		font-weight: 700;
		color: var(--ui-accent);
		margin-top: 10px;
	}
	dd {
		margin: 2px 0 0;
	}
	.footer {
		margin-top: 18px;
		font-size: 11px;
		color: var(--ui-text-dim);
	}
</style>
