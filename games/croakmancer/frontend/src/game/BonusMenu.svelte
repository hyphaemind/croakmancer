<script lang="ts">
	import Astrolabe from './Astrolabe.svelte';
	import { tick } from 'svelte';
	import type { SlotController } from 'studio-slot-game';
	import { asset, buyCards, type BuyMode } from './presentation';
	import { M, triggerTable } from './rules';
	import HexHourRules from './HexHourRules.svelte';
	type Quote = { mode: BuyMode; cost: number; multiplier: number; base: number };
	const { controller: c, open, modes, selected, canSelect, onclose, onselect, onconfirm }: {
		controller: SlotController; open: boolean; modes: readonly BuyMode[]; selected: Quote | null;
		canSelect: (mode: BuyMode) => boolean; onclose: () => void; onselect: (mode: BuyMode) => void; onconfirm: () => void;
	} = $props();
	const t = (key: string, vars?: Record<string, string | number>) => c.i18n.t(key, vars);
	const name = (mode: BuyMode) => c.config.game.betModes[mode]?.label ?? t(buyCards[mode].label);
	const price = (cost: number, multiplier: number) => t(__STUDIO_DEMO__ ? 'demoBonusCost' : 'bonusCost', { cost: c.money(cost), multiplier });
	const hasBalance = (cost: number) => (c.session?.balance?.amount ?? 0) >= cost;
	const action = $derived(t(__STUDIO_DEMO__ ? 'bonusBuyAction' : 'bonusReviewAction'));
	const firstTrigger = triggerTable()[0];
	const unchanged = $derived(c.session !== null && selected !== null && c.betAmount === selected.base && c.modeCost(selected.mode) === selected.multiplier && c.totalCost(selected.mode) === selected.cost);
	const affordable = $derived(selected === null || hasBalance(selected.cost));
	let panel: HTMLDialogElement;
	let safe = $state<HTMLButtonElement>();
	let lastReview: BuyMode | null = null;
	let acting = false;

	function activate(mode: BuyMode) {
		if (acting || !open || selected || !modes.includes(mode) || !canSelect(mode) || !hasBalance(c.totalCost(mode))) return;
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
	<div class="art backdrop" aria-hidden="true">
		<img src={asset(card.art)} alt="" />
	</div>
{/snippet}

{#snippet benefit(mode: BuyMode, compare = false)}
	{@const start = M.buyStarts[mode]}
	{@const detail = M.openBonusBoard && mode === 'decree' ? 'decreeOpenBoardDetail' : buyCards[mode].detail}
	{#if start}
		<dl class="chips">
			<div><dt>{t('bonusChipSpins')}</dt><dd>{start.spins}</dd></div>
			<div><dt>{t('bonusChipStage')}</dt><dd>{start.stage}</dd></div>
			<div><dt>{t('bonusChipBoard')}</dt><dd>{c.config.game.board.reels}×{M.backfire.rows[start.stage] ?? c.config.game.board.rows[0]}</dd></div>
			<div><dt>{t('bonusChipHoard')}</dt><dd>{start.hoard}</dd></div>
		</dl>
	{/if}
	<p class="details">{t(compare && mode === 'toadpocalypse' ? 'toadpocalypseCompare' : detail)}</p>
{/snippet}

<dialog bind:this={panel} class:review={selected !== null} aria-labelledby="croak-bonus-heading"
	oncancel={(event) => { if (selected) { event.preventDefault(); onclose(); } }}
	onclose={() => { if (open && !panel.open) onclose(); }}>
	{#if open}
		<header>
			<img class="badge" alt="" src={asset('branding/royal-monogram.webp')} />
			<h2 id="croak-bonus-heading">{selected ? name(selected.mode) : t('bonusMenuTitle')}</h2>
			{#if !selected}<button type="button" bind:this={safe} onclick={onclose}>{t('close')}</button>{/if}
		</header>
		<div class="body">
			{#if selected}
				{@const mode = selected.mode}
				<div class="confirmation" data-mode={mode}>
					{@render artwork(mode)}
					<p class="entry">{t('bonusStartShared')}</p>
					{@render benefit(mode)}
					<p class="price">{price(selected.cost, selected.multiplier)}</p>
					{#if !unchanged || !canSelect(mode) || !affordable}
						<p role="status">{t(!unchanged ? 'bonusQuoteChanged' : !affordable ? 'bonusLowBalance' : 'bonusUnavailable')}</p>
					{/if}
				</div>
			{:else}
				{#if modes.length}
					<p class="entry">{t('bonusStartShared')}</p>
					{#if __STUDIO_DEMO__}<p class="entry recording">{t('demoBonusRecording')}</p>{/if}
				{/if}
				<div class="bonus-cards">
					<article class="bonus-card" data-mode="natural">
						<div class="art natural" aria-hidden="true">
							<div class="orbit"><Astrolabe /></div>
							{#each [-1, 0, 1] as offset}
								<img class:side={offset !== 0} style:--step={offset} src={asset('symbols/S.png')} alt="" />
							{/each}
						</div>
						<div class="card-copy">
							<h3>{t('ruleHexHourHeading')}</h3>
							{#if firstTrigger}<p class="details">{t('bonusNaturalDetail', firstTrigger)}</p>{/if}
							<details class="hex-rules-disclosure">
								<summary>{t('bonusNaturalAction')}</summary>
								<HexHourRules {t} heading={false} />
							</details>
						</div>
					</article>
					{#each modes as mode (mode)}
						{@const cost = c.totalCost(mode)}
						{@const enough = hasBalance(cost)}
						{@const available = canSelect(mode)}
						{@const reason = !enough ? 'bonusLowBalance' : !available ? 'bonusUnavailable' : ''}
						<article class="bonus-card" data-mode={mode}>
							{@render artwork(mode)}
							<div class="card-copy">
								<h3>{name(mode)}</h3>
								{@render benefit(mode, true)}
								<div class="card-action">
									<p class="price" id={`croak-bonus-price-${mode}`}>
										<strong>{__STUDIO_DEMO__ ? t('bonusPriceCredits', { cost: c.money(cost) }) : c.money(cost)}</strong>
										<span>{t('bonusPriceMultiplier', { multiplier: c.modeCost(mode) })}</span>
									</p>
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
					{t('featureConfirm', { cost: c.money(selected.cost) })}
				</button>
			</footer>
		{/if}
	{/if}
</dialog>

<style>
	dialog {
		--gilt: #e2b675;
		--etch: #b187574f;
		--folio: #17131e;
		box-sizing: border-box; width: min(980px, calc(100% - 24px)); max-width: none;
		max-height: calc(100dvh - 24px); padding: 0; overflow: hidden; color: var(--ui-text);
		background: radial-gradient(ellipse at 50% 0%, #2d2033, var(--folio) 72%);
		border: 1px solid #a47a4a; border-radius: 10px;
		box-shadow: 0 0 0 3px #211723, 0 0 0 4px #a47a4a55, 0 18px 60px #000b;
		font-family: var(--ui-font-body);
	}
	dialog[open] { display: flex; flex-direction: column; }
	dialog.review { width: min(490px, calc(100% - 24px)); }
	dialog:modal, .body { overscroll-behavior: contain; }
	dialog::backdrop { overflow: hidden; overscroll-behavior: contain; background: #050408b8; backdrop-filter: blur(4px); }
	header, footer { display: flex; gap: 10px; align-items: center; padding: 10px 14px; background: linear-gradient(110deg, #211927, #39283d, #201724); }
	header { border-bottom: 1px solid var(--etch); box-shadow: inset 0 -3px #110d1680; }
	header .badge { flex: none; width: 38px; height: 38px; object-fit: contain; }
	header button { flex: none; margin-inline-start: auto; }
	footer { justify-content: end; flex-wrap: wrap; border-top: 1px solid var(--etch); }
	h2, h3 { margin: 0; font-family: var(--ui-font-display, Georgia, serif); font-weight: 700; line-height: 1.13; overflow-wrap: anywhere; }
	h2 { font-size: clamp(1.125rem, .95rem + 1vw, 1.9rem); color: #f6d99e; }
	h3 { font-size: clamp(1.125rem, .98rem + .64vw, 1.55rem); color: #f6e2be; }
	.body { min-height: 0; overflow-y: auto; padding: 12px; scroll-padding-block: 12px; }
	.hex-rules-disclosure { margin-top: auto; padding-top: 5px; }
	.hex-rules-disclosure summary {
		display: flex;
		align-items: center;
		gap: 8px;
		box-sizing: border-box;
		min-height: 44px;
		padding: 6px 12px;
		border: 1px solid var(--etch);
		border-radius: 4px;
		background: #241b2c;
		color: #f4dcad;
		font: 700 .8125rem/1.3 var(--ui-font-body);
		cursor: pointer;
		list-style: none;
	}
	.hex-rules-disclosure summary::-webkit-details-marker { display: none; }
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
	.hex-rules-disclosure summary:hover { border-color: var(--gilt); }
	.hex-rules-disclosure summary:focus-visible { outline: 2px solid #fff0aa; outline-offset: 2px; }
	.entry { margin: 0 0 4px; color: #f4e8d5; }
	.recording { color: #cfc1b7; }
	.bonus-cards { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; margin-top: 8px; }
	[data-mode] { --ink: #a8dfa1; --plate: #162d24; --glow: #9cdd62; }
	[data-mode='natural'] { --ink: #eac5ff; --plate: #36204d; --glow: #a554e8; }
	[data-mode='decree'] { --ink: #ffd784; --plate: #3a2416; --glow: #ffb854; }
	[data-mode='toadpocalypse'] { --ink: #ffbda7; --plate: #4a1c25; --glow: #ee7159; }
	.bonus-card, .confirmation { overflow: hidden; background: linear-gradient(145deg, var(--plate), #1b1722 74%); border: 1px solid var(--etch); border-radius: 6px; box-shadow: inset 0 0 0 2px #100c1680; }
	.bonus-card { display: flex; flex-direction: column; }
	.bonus-card:focus-within { border-color: var(--gilt); }
	.art { position: relative; isolation: isolate; height: 85px; display: grid; place-items: center; overflow: hidden; border-bottom: 1px solid var(--etch); background: radial-gradient(ellipse at center, var(--glow), var(--plate) 66%); }
	.art::before {
		content: ''; position: absolute; inset: 5px; z-index: 3; pointer-events: none;
		border: 1px solid #f4ce8055;
		background:
			linear-gradient(var(--gilt), var(--gilt)) left top / 11px 1px no-repeat,
			linear-gradient(var(--gilt), var(--gilt)) left top / 1px 11px no-repeat,
			linear-gradient(var(--gilt), var(--gilt)) right bottom / 11px 1px no-repeat,
			linear-gradient(var(--gilt), var(--gilt)) right bottom / 1px 11px no-repeat;
		box-shadow: 0 0 0 1px #0e0b1699, inset 0 0 12px #100c1680;
	}
	.art::after { content: ''; position: absolute; z-index: -1; width: 70px; height: 70px; border-radius: 50%; border: 2px solid var(--ink); box-shadow: inset 0 0 18px var(--ink), 0 0 28px var(--glow); opacity: .55; }
	.art img { height: 66px; width: auto; object-fit: contain; filter: drop-shadow(0 4px 5px #000b); }
	.art.backdrop img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: center 45%; filter: none; }
	[data-mode='toadpocalypse'] .art.backdrop img { object-position: center 20%; }
	.art.backdrop::after { z-index: 1; border: none; border-radius: 0; inset: 0; width: 100%; height: 100%; box-shadow: none; background: linear-gradient(110deg, transparent 35%, var(--glow) 50%, transparent 65%); opacity: 0; }
	[data-mode='bribe'] .art::after { animation: glint 6s ease-in-out infinite; }
	[data-mode='decree'] .art::after { animation: seal 4s ease-in-out infinite; }
	[data-mode='toadpocalypse'] .art::after { animation: storm 5s ease-in-out infinite; }
	.card-copy, .confirmation p { padding: 8px 12px; }
	.card-copy { display: flex; flex-direction: column; flex: 1; min-width: 0; }
	p { margin: 0; font: 500 .875rem/1.45 var(--ui-font-body); }
	[role='status'] { color: #ffb4a3; }
	.card-copy p { margin: 4px 0; }
	.card-action { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 6px 12px; margin-top: auto; padding-top: 5px; }
	.price { color: #ffdfa1; font-size: 1rem; font-weight: 750; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
	.card-action .price { flex: 1 1 9rem; min-width: 0; margin: 0; line-height: 1.25; }
	.card-action .price strong { font-size: clamp(1rem, .89rem + .4vw, 1.2rem); font-weight: 800; }
	.card-action .price span { display: block; margin-top: 2px; color: #e4d4bd; font-size: .8125rem; font-weight: 600; }
	.chips { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); margin: 7px 0 1px; padding: 4px 0; border-block: 1px solid var(--etch); background: #120f1980; font: 600 .6875rem/1.2 var(--ui-font-body); }
	.chips div { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: center; gap: 2px 5px; padding: 1px 3px; overflow-wrap: anywhere; }
	.chips div + div { border-inline-start: 1px solid var(--etch); }
	.chips dt { color: #ded2c8; }
	.chips dd { margin: 0; color: var(--ink); font-size: .875rem; font-weight: 800; font-variant-numeric: tabular-nums; }
	.confirmation .chips { margin-inline: 12px; }
	.details { color: #eee2d7; }
	button { box-sizing: border-box; min-height: 44px; max-width: 100%; padding: 6px 13px; color: #ffe8b2; background: #25202e; border: 1px solid #8f6b45; border-radius: 4px; font: 700 .8125rem/1.25 var(--ui-font-body); overflow-wrap: anywhere; }
	button:not(:disabled):hover { border-color: #ffe8b2; }
	button:focus-visible { outline: 2px solid #fff0aa; outline-offset: 2px; }
	button:disabled { opacity: .6; }
	.primary { color: #23160f; background: linear-gradient(#f6daa2, #d4a564); border-color: #e8bc79; font-weight: 800; box-shadow: inset 0 0 0 2px #69492040, inset 0 -3px #6c451a66; }
	.card-action .primary { min-width: 72px; margin-inline-start: auto; }
	.primary:enabled:active { background: #ca9c60; box-shadow: inset 0 2px 5px #53331880; }
	@keyframes glint { 0%, 65%, 100% { opacity: 0; transform: translateX(-65%); } 79% { opacity: .42; } 93% { opacity: 0; transform: translateX(65%); } }
	@keyframes seal { 50% { transform: scale(.9); opacity: .8; } }
	@keyframes storm { 50% { transform: translateX(18px); opacity: .28; } }
	@media (prefers-reduced-motion: reduce) { .art::after { animation: none !important; } }
	@media (max-width: 640px) {
		dialog, dialog.review { width: 100%; margin: auto 0 0; max-height: calc(100dvh - 12px); border-radius: 12px 12px 0 0; }
		.body { padding-bottom: max(12px, env(safe-area-inset-bottom)); }
		dialog.review footer { padding-bottom: max(10px, env(safe-area-inset-bottom)); }
		.bonus-cards { grid-template-columns: minmax(0, 1fr); }
		.bonus-card .backdrop { height: clamp(58px, 20vw, 95px); }
		.bonus-card[data-mode='natural'] { display: grid; grid-template-columns: 62px minmax(0, 1fr); }
		.bonus-card .natural { height: auto; border-inline-end: 1px solid var(--etch); border-bottom: 0; }
		.natural img { height: 46px; max-width: 100%; }
		.natural::after { width: 48px; height: 48px; }
		.natural img.side, .orbit { display: none; }
		header { padding-inline: 10px; }
		header .badge { width: 28px; height: 28px; }
	}
	.orbit { position: absolute; width: 165px; aspect-ratio: 1; opacity: .72; --jewel: #d1a8ff; }
	.natural img { grid-area: 1 / 1; position: relative; z-index: 2; }
	.natural img.side { z-index: 1; opacity: .78; transform: translateX(calc(var(--step) * 105%)) rotate(calc(var(--step) * 18deg)) scale(.74); }
	.natural { background: radial-gradient(ellipse at center, #b875ef, #481f6d 47%, #140f21 84%); }
	[data-mode='bribe'] .art.backdrop img { object-position: 50% 60%; }
	@media (min-width: 641px) and (min-height: 710px) {
		.art { height: clamp(88px, 14dvh, 136px); }
		.natural img { height: 82px; }
		.card-copy { padding: 10px 14px; }
	}

	@media (prefers-reduced-motion: no-preference) {
		.bonus-card { animation: unfold .25s ease-out both; }
		.bonus-card:nth-child(2) { animation-delay: 45ms; }
		.bonus-card:nth-child(3) { animation-delay: 90ms; }
		.bonus-card:nth-child(4) { animation-delay: 135ms; }
		.backdrop img { transition: transform .4s cubic-bezier(.22,1,.36,1); }
		.bonus-card:is(:hover,:focus-within) .backdrop img { transform: scale(1.045); }
	}
	@keyframes unfold { from { opacity: .35; transform: translateY(6px); } to { opacity: 1; transform: none; } }
</style>
