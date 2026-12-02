<script lang="ts">
	import { tick } from 'svelte';
	import type { SlotController } from 'studio-slot-game';
	import { asset, buyCards, type BuyMode } from './presentation';
	import { hexHourPurchase } from './rules';
	import HexHourRules from './HexHourRules.svelte';
	type Quote = { mode: BuyMode; cost: number; multiplier: number; base: number };
	const { controller: c, open, modes, selected, ante, canSelect, onclose, onselect, onconfirm }: {
		controller: SlotController; open: boolean; modes: readonly BuyMode[]; selected: Quote | null; ante: boolean;
		canSelect: (mode: BuyMode) => boolean; onclose: () => void; onselect: (mode: BuyMode) => void; onconfirm: () => void;
	} = $props();
	const t = (key: string, vars?: Record<string, string | number>) => c.i18n.t(key, vars);
	const name = (mode: BuyMode) => c.config.game.betModes[mode]?.label ?? t(buyCards[mode].label);
	const price = (mode: BuyMode, cost: number, multiplier: number) => t(mode === 'ante' ? 'anteCost' : __STUDIO_DEMO__ ? 'demoBonusCost' : 'bonusCost', { cost: c.money(cost), multiplier });
	const hasBalance = (mode: BuyMode, cost: number) => mode === 'ante' || (c.session?.balance?.amount ?? 0) >= cost;
	const isSelectable = (mode: BuyMode) => mode === 'ante' && ante ? c.canBet : canSelect(mode);
	const actionLabel = (mode: BuyMode) => mode === 'ante' ? (ante ? 'bonusDisableAction' : 'bonusEnableAction') : __STUDIO_DEMO__ ? 'bonusBuyAction' : 'bonusReviewAction';
	const unchanged = $derived(c.session !== null && selected !== null && c.betAmount === selected.base && c.modeCost(selected.mode) === selected.multiplier && c.totalCost(selected.mode) === selected.cost);
	const affordable = $derived(selected === null || hasBalance(selected.mode, selected.cost));
	let panel: HTMLDialogElement;
	let safe = $state<HTMLButtonElement>();
	let lastReview: BuyMode | null = null;
	let acting = false;

	function activate(mode: BuyMode) {
		if (acting || !open || selected || !modes.includes(mode) || !isSelectable(mode) || !hasBalance(mode, c.totalCost(mode))) return;
		acting = true;
		lastReview = mode;
		try { onselect(mode); }
		finally { void tick().then(() => { acting = false; }); }
	}

	$effect(() => {
		if (!open) {
			if (panel.open) panel.close();
			lastReview = null;
			return;
		}
		if (!panel.open) panel.showModal();
		const quote = selected;
		void tick().then(() => {
			if (!open || selected !== quote) return;
			if (!quote && lastReview) (panel.querySelector<HTMLButtonElement>(`[data-mode="${lastReview}"] button:not(:disabled)`) ?? safe)?.focus();
			else safe?.focus();
		});
	});
</script>

{#snippet artwork(mode: BuyMode)}
	{@const card = buyCards[mode]}
	<div class="art" class:backdrop={card.backdrop} aria-hidden="true">
		<img src={asset(card.art)} alt="" />
		{#if mode === 'toadpocalypse'}<svg viewBox="0 0 40 28" class="crown"><path d="m3 4 9 8 8-10 8 10 9-8-5 20H8Z" /></svg>{/if}
	</div>
{/snippet}

{#snippet benefit(mode: BuyMode)}
	{#if mode !== 'ante'}<p class="start">{hexHourPurchase(mode, t)}</p>{/if}
	<p class="{mode === 'ante' ? 'start' : 'details'}">{t(buyCards[mode].description)}</p>
	<p class="details">{t(buyCards[mode].detail)}</p>
	{#if mode === 'ante' && __STUDIO_DEMO__}<p class="details">{t('anteDemoDetail')}</p>{/if}
{/snippet}

<dialog bind:this={panel} class:review={selected !== null} aria-labelledby="croak-bonus-heading"
	oncancel={(event) => { if (selected) { event.preventDefault(); onclose(); } }}
	onclose={() => { if (open && !panel.open) onclose(); }}>
	{#if open}
		<header>
			<h2 id="croak-bonus-heading">{selected ? name(selected.mode) : t('featureTitle')}</h2>
			{#if !selected}<button type="button" bind:this={safe} onclick={onclose}>{t('close')}</button>{/if}
		</header>
		<div class="body">
			{#if selected}
				{@const mode = selected.mode}
				<div class="confirmation" data-mode={mode}>
					{@render artwork(mode)}
					{@render benefit(mode)}
					<p class="price">{price(mode, selected.cost, selected.multiplier)}</p>
					{#if !unchanged || !canSelect(mode) || !affordable}
						<p role="status">{t(!unchanged ? 'bonusQuoteChanged' : !affordable ? 'bonusLowBalance' : 'bonusUnavailable')}</p>
					{/if}
				</div>
			{:else}
				{#if modes.some((mode) => mode !== 'ante')}
					<details class="hex-rules-disclosure">
						<summary><img src={asset('symbols/S.png')} alt="" width="28" height="28" />{t('hexHourRules')}</summary>
						<HexHourRules {t} heading={false} />
					</details>
				{/if}
				{#if __STUDIO_DEMO__ && modes.some((mode) => mode !== 'ante')}
					<p class="entry recording">{t('demoBonusRecording')}</p>
				{/if}
				<div class="bonus-cards">
					{#each modes as mode (mode)}
						{@const cost = c.totalCost(mode)}
						{@const enough = hasBalance(mode, cost)}
						{@const available = isSelectable(mode)}
						{@const action = t(actionLabel(mode))}
						{@const reason = !enough ? 'bonusLowBalance' : !available ? 'bonusUnavailable' : ''}
						<article class="bonus-card" data-mode={mode}>
							{@render artwork(mode)}
							<div class="card-copy">
								<h3>{name(mode)}</h3>
								{@render benefit(mode)}
								<div class="card-action">
									<p class="price" id={`croak-bonus-price-${mode}`}>{price(mode, cost, c.modeCost(mode))}</p>
									<button type="button" class="primary" disabled={!available || !enough} aria-label={`${action} ${name(mode)}`} aria-describedby={`croak-bonus-price-${mode}`} onclick={() => activate(mode)}>{action}</button>
								</div>
								{#if reason}<p class="mode-status" role="status">{t(reason)}</p>{/if}
							</div>
						</article>
					{/each}
				</div>
			{/if}
		</div>
		{#if selected}
			<footer data-mode={selected.mode}>
				<button type="button" bind:this={safe} onclick={onclose}>{t('bonusCancel')}</button>
				<button type="button" class="primary" disabled={!unchanged || !affordable || !canSelect(selected.mode)} onclick={onconfirm}>
					{selected.mode === 'ante' ? t('anteEnable') : t('featureConfirm', { cost: c.money(selected.cost) })}
				</button>
			</footer>
		{/if}
	{/if}
</dialog>

<style>
	dialog { box-sizing: border-box; width: min(900px, calc(100% - 24px)); max-width: none; max-height: calc(100dvh - 24px); padding: 0; overflow: hidden; color: var(--ui-text); background: #241b32; border: 1px solid var(--amethyst); border-radius: 10px; box-shadow: 0 20px 60px #0009; font-family: var(--ui-font); }
	dialog[open] { display: flex; flex-direction: column; }
	dialog.review { width: min(490px, calc(100% - 24px)); }
	dialog:modal, .body { overscroll-behavior: contain; }
	dialog::backdrop { overflow: hidden; overscroll-behavior: contain; background: #050408b8; backdrop-filter: blur(4px); }
	header, footer { display: flex; gap: 8px; align-items: center; padding: 10px 14px; }
	header { justify-content: space-between; border-bottom: 1px solid #ab8b5455; }
	footer { justify-content: end; border-top: 1px solid #ab8b5455; }
	h2, h3 { font-family: var(--ui-font-display); color: var(--amethyst); margin: 0; line-height: 1.2; }
	h2 { font-size: clamp(17px, 3vw, 26px); }
	h3 { font-size: clamp(16px, 2.3vw, 21px); }
	.body { min-height: 0; overflow-y: auto; padding: 12px; }
	.hex-rules-disclosure { margin-block-end: 10px; }
	.hex-rules-disclosure summary {
		display: flex;
		align-items: center;
		gap: 8px;
		box-sizing: border-box;
		min-height: 44px;
		padding: 6px 12px;
		border: 1px solid #ba96d368;
		border-radius: 6px;
		background: #2d2238;
		color: #ebd2fa;
		font: 700 14px/1.3 system-ui, sans-serif;
		cursor: pointer;
		list-style: none;
	}
	.hex-rules-disclosure summary::-webkit-details-marker { display: none; }
	.hex-rules-disclosure summary img { flex: none; object-fit: contain; }
	.hex-rules-disclosure summary::after {
		content: '';
		width: 7px;
		height: 7px;
		margin-inline-start: auto;
		border: solid currentColor;
		border-width: 0 2px 2px 0;
		transform: rotate(45deg);
	}
	.hex-rules-disclosure[open] summary { margin-block-end: 6px; }
	.hex-rules-disclosure[open] summary::after { transform: rotate(225deg); }
	.hex-rules-disclosure summary:focus-visible { outline: 2px solid #fff0aa; outline-offset: 2px; }
	.entry { margin: 0 0 8px; }
	.recording { color: #d8c6e6; }
	.bonus-cards { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
	[data-mode] { --ink: #a8dfa1; --plate: #162d24; --glow: #9cdd62; }
	[data-mode='backfire'] { --ink: #e2beff; --plate: #331f47; --glow: #bf84f7; }
	[data-mode='decree'] { --ink: #ffd784; --plate: #3a2416; --glow: #ffb854; }
	[data-mode='toadpocalypse'] { --ink: #ffbda7; --plate: #4a1c25; --glow: #ee7159; }
	[data-mode='ante'] { --ink: #b1ebea; --plate: #15323b; --glow: #74d8d5; }
	.bonus-card, .confirmation { overflow: hidden; background: var(--plate); border: 1px solid var(--ink); border-radius: 8px; }
	.art { position: relative; isolation: isolate; height: 85px; display: grid; place-items: center; overflow: hidden; border-bottom: 1px solid var(--ink); background: radial-gradient(ellipse at center, var(--glow), var(--plate) 66%); }
	.art::after { content: ''; position: absolute; z-index: -1; width: 70px; height: 70px; border-radius: 50%; border: 2px solid var(--ink); box-shadow: inset 0 0 18px var(--ink), 0 0 28px var(--glow); opacity: .55; }
	.art img { height: 66px; width: auto; object-fit: contain; filter: drop-shadow(0 4px 5px #000b); }
	.art.backdrop img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: center 45%; filter: none; }
	.art.backdrop::after { z-index: 1; border: none; border-radius: 0; inset: 0; width: 100%; height: 100%; box-shadow: none; background: linear-gradient(110deg, transparent 35%, var(--glow) 50%, transparent 65%); opacity: 0; }
	[data-mode='bribe'] .art::after { animation: glint 6s ease-in-out infinite; }
	[data-mode='backfire'] .art::after { animation: flicker 7s ease-out infinite; }
	[data-mode='decree'] .art::after { animation: seal 4s ease-in-out infinite; }
	[data-mode='toadpocalypse'] .art::after { animation: storm 5s ease-in-out infinite; }
	.crown { position: absolute; width: 28px; top: 4px; left: calc(50% + 5px); fill: #ffdd81; stroke: #704017; stroke-width: 2; transform: rotate(14deg); }
	.card-copy, .confirmation p { padding: 8px 12px; }
	p { margin: 0; font: 500 14px/1.4 system-ui, sans-serif; }
	[role='status'] { color: #ffb4a3; }
	.card-copy p { margin: 5px 0; }
	.card-action { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 6px 12px; margin-top: 8px; }
	.price { color: #ffe8b2; font-weight: 700; font-variant-numeric: tabular-nums; }
	.start { font-weight: 650; }
	.details { color: #e6dce8; }
	button { box-sizing: border-box; min-height: 44px; max-width: 100%; padding: 6px 11px; color: #ffe8b2; background: #231b29; border: 1px solid #ab8b54; border-radius: 5px; font: 700 13px/1.25 system-ui, sans-serif; }
	button:not(:disabled):hover { border-color: #ffe8b2; }
	button:focus-visible { outline: 2px solid #fff0aa; outline-offset: 2px; }
	button:disabled { opacity: .6; }
	.primary { color: #170e16; background: #f4d594; border-color: #f4d594; }
	@keyframes glint { 0%, 65%, 100% { opacity: 0; transform: translateX(-65%); } 79% { opacity: .42; } 93% { opacity: 0; transform: translateX(65%); } }
	@keyframes flicker { 0%, 62%, 79%, 100% { opacity: 0; } 66% { opacity: .36; } 74% { opacity: .18; } }
	@keyframes seal { 50% { transform: scale(.9); opacity: .8; } }
	@keyframes storm { 50% { transform: translateX(18px); opacity: .28; } }
	@media (prefers-reduced-motion: reduce) { .art::after { animation: none !important; } }
	@media (max-width: 640px) {
		dialog, dialog.review { width: 100%; margin: auto 0 0; max-height: calc(100dvh - 12px); border-radius: 12px 12px 0 0; }
		.body { padding-bottom: max(12px, env(safe-area-inset-bottom)); }
		dialog.review footer { padding-bottom: max(10px, env(safe-area-inset-bottom)); }
		.bonus-cards { grid-template-columns: minmax(0, 1fr); }
		.bonus-card { display: grid; grid-template-columns: 68px minmax(0, 1fr); }
		.bonus-card .art { height: auto; min-height: 76px; align-items: start; padding-top: 12px; border-right: 1px solid var(--ink); border-bottom: 0; background: radial-gradient(ellipse at center 44px, var(--glow), var(--plate) 64px); }
		.bonus-card .art img { max-width: 100%; height: 56px; }
		.bonus-card .art.backdrop img { height: 100%; }
		.bonus-card .art::after { width: 55px; height: 55px; }
		.bonus-card .art.backdrop::after { width: 100%; height: 100%; }
	}
</style>
