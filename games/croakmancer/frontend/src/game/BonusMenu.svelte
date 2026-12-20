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
	const triggers = triggerTable();
	const firstTrigger = triggers[0];
	const lastTrigger = triggers.at(-1) ?? firstTrigger;
	const unchanged = $derived(c.session !== null && selected !== null && c.betAmount === selected.base && c.modeCost(selected.mode) === selected.multiplier && c.totalCost(selected.mode) === selected.cost);
	const affordable = $derived(selected === null || hasBalance(selected.cost));
	let panel: HTMLDialogElement;
	let scroller = $state<HTMLDivElement>();
	let scrollUp = $state(false);
	let scrollDown = $state(false);
	let safe = $state<HTMLButtonElement>();
	let lastReview: BuyMode | null = null;
	let acting = false;

	function syncScroll() {
		if (!scroller) { scrollUp = scrollDown = false; return; }
		const { scrollTop, scrollHeight, clientHeight } = scroller;
		scrollUp = scrollTop > 2;
		scrollDown = scrollTop + clientHeight < scrollHeight - 2;
	}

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
			scrollUp = scrollDown = false;
			return;
		}
		if (!panel.open) panel.showModal();
		const quote = selected;
		const el = scroller;
		const ro = el ? new ResizeObserver(syncScroll) : null;
		if (el && ro) {
			ro.observe(el);
			for (const child of el.children) ro.observe(child);
		}
		void tick().then(() => {
			if (!open || selected !== quote) return;
			if (quote && el) el.scrollTop = 0;
			syncScroll();
			if (!quote && lastReview) (panel.querySelector<HTMLButtonElement>(`[data-mode="${lastReview}"] button:not(:disabled)`) ?? safe)?.focus();
			else safe?.focus();
		});
		return () => ro?.disconnect();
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
		<div class="body-frame" class:can-up={scrollUp} class:can-down={scrollDown}>
			<div class="body" bind:this={scroller} onscroll={syncScroll}>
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
								<img class="sanctuary" src={asset('backgrounds/royal-court/sanctuary-wide.webp')} alt="" />
								<div class="orbit"><Astrolabe active /></div>
								<img class="aura" src={asset('symbols/S_glow.png')} alt="" />
								<div class="motes"><span></span><span></span><span></span><span></span></div>
								<img class="book" src={asset('symbols/S.png')} alt="" />
							</div>
							<div class="card-copy">
								<h3>{t('ruleHexHourHeading')}</h3>
								<dl class="chips natural-chips">
									<div><dt>{t('bonusChipSpins')}</dt><dd>{firstTrigger && lastTrigger && firstTrigger.spins !== lastTrigger.spins ? `${firstTrigger.spins}–${lastTrigger.spins}` : firstTrigger?.spins ?? 10}</dd></div>
									<div><dt>{t('bonusChipStage')}</dt><dd>0</dd></div>
									<div><dt>{t('bonusChipBoard')}</dt><dd>{c.config.game.board.reels}×{M.backfire.rows[0] ?? c.config.game.board.rows[0]}</dd></div>
									<div><dt>{t('bonusChipHoard')}</dt><dd>0</dd></div>
								</dl>
								{#if firstTrigger}<p class="details">{t('bonusNaturalDetail', firstTrigger)}</p>{/if}
								<details class="hex-rules-disclosure" ontoggle={syncScroll}>
									<summary>
										<span class="disclosure-label">{t('bonusNaturalAction')}</span>
										<span class="award-pills" aria-hidden="true">
											{#each triggers as row (row.books)}<span class="award-pill">{row.books}→{row.spins}</span>{/each}
										</span>
									</summary>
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
		box-sizing: border-box; width: min(1060px, calc(100% - 24px)); max-width: none;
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
	h2 { font-size: clamp(1.125rem, .95rem + 1.25vw, 2.125rem); color: #ffe3a1; letter-spacing: -.015em; text-shadow: 0 2px #583121, 0 3px 4px #110b17; }
	h3 { font-size: clamp(1.1875rem, .88rem + 1.03vw, 1.96rem); letter-spacing: -.025em; color: var(--ink); text-shadow: 0 2px 2px #090711; }
	.body-frame { position: relative; display: flex; flex-direction: column; min-height: 0; }
	.body-frame::before, .body-frame::after {
		content: ''; position: absolute; inset-inline: 0; height: 22px; z-index: 4;
		pointer-events: none; opacity: 0;
	}
	.body-frame::before {
		top: 0;
		background: linear-gradient(to bottom, #07050be8, #100c1899 48%, transparent);
		box-shadow: inset 0 1px 0 #e2b6753d;
	}
	.body-frame::after {
		bottom: 0;
		background: linear-gradient(to top, #07050bef, #100c18a6 50%, transparent);
		box-shadow: inset 0 -1px 0 #e2b67547;
	}
	.body-frame.can-up::before, .body-frame.can-down::after { opacity: 1; }
	.body { min-height: 0; overflow-y: auto; padding: 12px; scroll-padding-block: 12px; }
	.hex-rules-disclosure { margin-top: auto; padding-top: 5px; }
	.hex-rules-disclosure summary {
		display: flex;
		align-items: center;
		gap: 8px;
		box-sizing: border-box;
		min-height: 44px;
		padding: 6px 12px;
		border: 1px solid color-mix(in srgb, var(--ink) 30%, #87633a);
		border-radius: 4px;
		background: linear-gradient(180deg, #15101e, #231930);
		box-shadow: inset 0 1px 3px #07050bd1, inset 0 0 0 1px #0b081180, 0 1px 0 #f4ce8022;
		color: #f4dcad;
		font: 700 .8125rem/1.3 var(--ui-font-body);
		cursor: pointer;
		list-style: none;
	}
	.disclosure-label { white-space: nowrap; }
	.award-pills { display: flex; align-items: center; gap: 4px; margin-inline-start: auto; }
	.award-pill {
		padding: 2px 6px;
		border-radius: 3px;
		border: 1px solid color-mix(in srgb, var(--ink) 28%, #5e446f);
		background: #130e1c;
		color: #e9d2ff;
		font: 700 .72rem/1.15 var(--ui-font-body);
		font-variant-numeric: tabular-nums;
		white-space: nowrap;
	}
	.hex-rules-disclosure summary::-webkit-details-marker { display: none; }
	.hex-rules-disclosure summary::after {
		content: '';
		flex: none;
		width: 7px;
		height: 7px;
		border: solid var(--gilt);
		border-width: 0 2px 2px 0;
		transform: rotate(45deg);
	}
	.hex-rules-disclosure[open] summary { margin-block-end: 6px; }
	.hex-rules-disclosure[open] summary::after { transform: rotate(225deg); }
	.hex-rules-disclosure summary:hover { border-color: var(--gilt); color: #fff2cf; }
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
	.bonus-card:is(:hover, :focus-within) { border-color: var(--ink); }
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
	.card-copy, .confirmation p { padding: 8px 12px; }
	.card-copy { display: flex; flex-direction: column; flex: 1; min-width: 0; }
	p { margin: 0; font: 500 .875rem/1.45 var(--ui-font-body); }
	[role='status'] { color: #ffb4a3; }
	.card-copy p { margin: 4px 0; }
	.card-action { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 6px 12px; margin-top: auto; padding-top: 5px; }
	.price { color: #ffdfa1; font-size: 1rem; font-weight: 750; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
	.card-action .price, .confirmation .price {
		border: 1px solid color-mix(in srgb, var(--ink) 26%, #7d5b35); border-radius: 4px;
		background: linear-gradient(180deg, #120e18, #1d1626);
		box-shadow: inset 0 1px 3px #07050bd1, inset 0 0 0 1px #0b081180, 0 1px 0 #f4ce8022;
	}
	.confirmation .price { margin: 4px 12px 10px; padding: 7px 12px; text-shadow: 0 1px 0 #09060f; }
	.card-action .price { flex: 1 1 9rem; min-width: 0; margin: 0; padding: 2px 9px; line-height: 1.15; }
	.card-action .price strong { font: 800 clamp(1rem, .86rem + .55vw, 1.38rem)/1.12 var(--ui-font-body); letter-spacing: -.02em; color: #ffe8ab; text-shadow: 0 1px 0 #09060f; }
	.card-action .price span { display: block; font-family: var(--ui-font-body); margin-top: 1px; color: #dfd0bc; font-size: .8125rem; font-weight: 600; line-height: 1.15; text-shadow: 0 1px 0 #09060f; }
	.chips { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); margin: 7px 0 1px; padding: 4px 0; border-block: 1px solid var(--etch); background: #120f1980; font: 600 .6875rem/1.2 var(--ui-font-body); }
	.chips div { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: center; gap: 2px 5px; padding: 1px 3px; overflow-wrap: anywhere; }
	.chips div + div { border-inline-start: 1px solid var(--etch); }
	.chips dt { color: #e7dcca; font-family: inherit; font-weight: 600; }
	.chips dd { font-family: var(--ui-font-body); margin: 0; color: var(--ink); font-size: .9375rem; font-weight: 800; font-variant-numeric: tabular-nums; }
	.confirmation .chips { margin-inline: 12px; }
	.details { color: #eee2d7; }
	button {
		box-sizing: border-box; min-height: 44px; max-width: 100%; padding: 6px 14px;
		color: #f6dcb0; background: linear-gradient(180deg, #2d2134 0%, #191320 100%);
		border: 1px solid #9e7748; border-radius: 4px;
		box-shadow: inset 0 0 0 1px #0d0912cc, inset 0 1px 0 1px #f3ce8a2e, inset 0 -2px 0 #08060cb0, 0 1px 2px #09060e99;
		font: 700 .8125rem/1.25 var(--ui-font-body); text-shadow: 0 1px 1px #0a070f; overflow-wrap: anywhere;
	}
	button:not(:disabled):hover { border-color: #f3ce8a; color: #fff2cf; background: linear-gradient(180deg, #372840 0%, #201829 100%); }
	button:not(.primary):enabled:active { background: #17111e; box-shadow: inset 0 2px 4px #08060cd4, 0 1px 0 #f3ce8a22; }
	button:focus-visible { outline: 2px solid #fff0aa; outline-offset: 2px; }
	button:disabled { opacity: .6; }
	.primary { color: #23160f; background: linear-gradient(#f6daa2, #d4a564); border-color: #e8bc79; font-weight: 800; text-shadow: none; box-shadow: inset 0 0 0 2px #69492040, inset 0 -3px #6c451a66; }
	.card-action .primary {
		min-width: clamp(76px, 8vw, 110px); margin-inline-start: auto;
		font: 900 clamp(1.125rem, 1.48vw, 1.5rem)/1 var(--ui-font-marquee);
		text-transform: uppercase; letter-spacing: .05em;
		background: linear-gradient(#fff1b8, #f3c879 56%, #dca050);
		box-shadow: inset 0 0 0 2px #5e3718aa, inset 0 -4px #90511e88, 0 2px 4px #110c15;
	}
	.primary:enabled:active { background: #ca9c60; box-shadow: inset 0 2px 5px #53331880; }
	@keyframes glint {
		0% { opacity: 0; transform: translateX(-65%); }
		42% { opacity: .35; }
		100% { opacity: 0; transform: translateX(65%); }
	}
	@media (max-width: 640px) {
		dialog, dialog.review { width: 100%; margin: auto 0 0; max-height: calc(100dvh - 6px); border-radius: 12px 12px 0 0; }
		header { padding: 5px 10px; }
		header .badge { width: 28px; height: 28px; }
		.body { padding: 6px 8px max(8px, env(safe-area-inset-bottom)); scroll-padding-block: 8px; }
		dialog.review footer { padding: 6px 10px max(8px, env(safe-area-inset-bottom)); }
		.entry { font-size: .8125rem; line-height: 1.28; margin-bottom: 2px; }
		.bonus-cards { grid-template-columns: minmax(0, 1fr); gap: 6px; margin-top: 4px; }
		.bonus-card { display: grid; grid-template-columns: clamp(58px, 19vw, 108px) minmax(0, 1fr); }
		.chips div { flex-direction: column; align-items: center; }
		.bonus-card .art { height: auto; min-height: 100%; border-inline-end: 1px solid var(--etch); border-bottom: 0; }
		.bonus-card .art::before { inset: 4px; }
		.natural .book { height: 46px; max-width: 100%; }
		.natural .aura, .natural .motes, .orbit, .natural-chips, .award-pills { display: none; }
		.hex-rules-disclosure summary::after { margin-inline-start: auto; }
		.card-copy { padding: 5px 8px; }
		.card-copy h3 { font-size: clamp(1.0625rem, .95rem + .6vw, 1.35rem); }
		.card-copy p:not(.price) { margin: 2px 0; font-size: .8125rem; line-height: 1.28; }
		.chips { margin: 3px 0 1px; padding: 2px 0; font-size: .75rem; }
		.chips dd { font-size: .875rem; line-height: 1.15; }
		.hex-rules-disclosure { padding-top: 2px; }
		.card-action { gap: 6px 8px; padding-top: 2px; }
		.card-action .price { flex: 1 1 6.25rem; padding: 2px 7px; }
		.card-action .primary { min-width: 72px; padding: 6px 10px; }
		.confirmation p:not(.price) { padding: 6px 10px; font-size: .8125rem; line-height: 1.3; }
		.confirmation .chips { margin-inline: 10px; font-size: .75rem; }
		.confirmation .price { margin: 4px 10px 8px; }
	}
	.orbit { grid-area: 1 / 1; position: relative; width: 72px; height: 72px; z-index: 2; opacity: .94; --metal: #ffe29e; --jewel: #e7bcff; }
	.natural { background: #110b1b; }
	.natural::after {
		z-index: 1; inset: 0; width: 100%; height: 100%; border: 0; border-radius: 0; box-shadow: none; opacity: 1; pointer-events: none;
		background:
			radial-gradient(circle at 50% 42%, #be6eff38 0%, #6d2ec222 30%, transparent 58%),
			radial-gradient(ellipse at 50% 44%, transparent 36%, #0c0815cc 96%);
	}
	.natural .sanctuary {
		position: absolute; inset: 0; width: 100%; height: 100%;
		object-fit: cover; object-position: 52% 34%;
		opacity: .9; filter: saturate(1.18) contrast(1.08) brightness(.94); z-index: 0;
	}
	.natural .aura {
		grid-area: 1 / 1; position: relative; z-index: 2;
		height: 58px; width: auto; mix-blend-mode: screen; opacity: .68; filter: none; pointer-events: none;
	}
	.natural .motes {
		grid-area: 1 / 1; position: relative; z-index: 3;
		width: min(86%, 210px); height: 78%; pointer-events: none;
	}
	.natural .motes span {
		position: absolute; width: 5px; height: 5px; border-radius: 1px;
		transform: rotate(45deg); background: #fff0bd;
		box-shadow: 0 0 7px 1px #df9eff, 0 0 14px 2px #a855f7;
	}
	.natural .motes span:nth-child(1) { left: 12%; top: 24%; }
	.natural .motes span:nth-child(2) { right: 12%; top: 20%; }
	.natural .motes span:nth-child(3) { left: 20%; bottom: 20%; width: 4px; height: 4px; }
	.natural .motes span:nth-child(4) { right: 19%; bottom: 22%; width: 4px; height: 4px; }
	.natural .book {
		grid-area: 1 / 1; position: relative; z-index: 4;
		filter: drop-shadow(0 7px 11px #06030ce6) drop-shadow(0 0 13px #b660ff5c);
	}
	[data-mode='bribe'] .art.backdrop img { object-position: 50% 60%; }
	@media (min-width: 641px) {
		/* Bind the title to its illustration. Reserve the lower band for
		   the engraved name, leaving the facts and prices on solid ink. */
		.bonus-card .art { height: clamp(100px, calc(42dvh - 200px), 205px); border: 0; }
		.bonus-card .art::before {
			inset: 5px 5px 0; border-bottom: 0;
			background: linear-gradient(transparent 42%, #100a16a8 72%, #100b17 99%);
		}
		.art.backdrop img, .natural .sanctuary { height: calc(100% - 20px); }
		.orbit { width: auto; height: calc(100% - 34px); max-height: 140px; aspect-ratio: 1; margin-bottom: 22px; }
		.natural .aura { height: 64%; max-height: 114px; margin-bottom: 22px; }
		.natural .motes { margin-bottom: 22px; }
		.natural .book { height: 50%; min-height: 44px; max-height: 90px; margin-bottom: 22px; }
		.card-copy { padding: 0 15px 11px; }
		h3 {
			--rise: clamp(34px, 4.7dvh, 47px);
			position: relative; z-index: 3; text-align: center;
			margin: calc(-1 * var(--rise)) 0 6px; min-height: var(--rise);
			display: grid; align-items: center; padding-bottom: 6px;
			color: #fff5da; text-shadow: 0 2px #130e13, 0 0 6px #000, 0 0 14px var(--plate);
		}
		h3::after {
			content: ''; position: absolute; bottom: 0; width: 100%; height: 1px;
			background: linear-gradient(90deg, transparent, var(--gilt), var(--ink), var(--gilt), transparent);
		}
		h3::before {
			content: ''; position: absolute; left: 50%; bottom: -4px;
			width: 7px; height: 7px; transform: translateX(-50%) rotate(45deg); z-index: 1;
			background: var(--ink); box-shadow: 0 0 0 1px #735231, 0 0 8px var(--glow);
		}
		.chips { font-size: .77rem; padding: 5px 0; margin-top: 4px; }
		.card-copy .details { font-size: clamp(.875rem, 1.05vw, .975rem); line-height: 1.38; }
	}
	@media (min-width: 960px) and (max-height: 799px) {
		.card-copy { padding-bottom: 7px; }
		.card-copy p { margin-block: 2px; }
		.card-copy .chips { padding: 3px 0; }
		.card-action { padding-top: 2px; }
		.card-copy .details { font-size: .875rem; }
		header { padding-block: 5px; }
	}
	@media (min-width: 641px) and (max-width: 959px) and (min-height: 700px) {
		/* Preserve the two-column art, without letting compact panels overflow. */
		.bonus-card .art { height: clamp(88px, calc(35.5dvh - 160px), 160px); }
	}
	@media (min-width: 641px) and (max-height: 699px) {
		.body { padding-block: 8px; }
		.bonus-cards { gap: 6px; margin-top: 5px; }
		.bonus-card .art { height: 62px; }
		.orbit { height: 44px; margin-bottom: 14px; }
		.natural .aura { height: 38px; margin-bottom: 14px; }
		.natural .motes { margin-bottom: 14px; }
		.natural .book { height: 36px; min-height: 0; margin-bottom: 14px; }
		.card-copy { padding-bottom: 3px; }
		h3 { --rise: 30px; margin-bottom: 3px; }
		.card-copy .details { font-size: .8125rem; line-height: 1.22; }
		.card-copy .chips { margin-top: 1px; }
	}
	@media (min-width: 641px) and (max-width: 959px) and (max-height: 500px) {
		dialog, dialog.review { width: calc(100% - 12px); max-height: calc(100dvh - 8px); }
		header { padding: 5px 12px; }
		header .badge { width: 28px; height: 28px; }
		footer { padding: 5px 12px; }
		.body { padding: 6px 10px; scroll-padding-block: 8px; }
		.entry { font-size: .8125rem; line-height: 1.25; margin-bottom: 2px; }
		.bonus-cards { gap: 6px; margin-top: 4px; }
		.bonus-card { display: grid; grid-template-columns: 76px minmax(0, 1fr); }
		.bonus-card .art { height: auto; min-height: 100%; border-inline-end: 1px solid var(--etch); border-bottom: 0; }
		.bonus-card .art::before {
			inset: 4px; border-bottom: 1px solid #f4ce8055;
			background:
				linear-gradient(var(--gilt), var(--gilt)) left top / 11px 1px no-repeat,
				linear-gradient(var(--gilt), var(--gilt)) left top / 1px 11px no-repeat,
				linear-gradient(var(--gilt), var(--gilt)) right bottom / 11px 1px no-repeat,
				linear-gradient(var(--gilt), var(--gilt)) right bottom / 1px 11px no-repeat;
		}
		.bonus-card .art.backdrop img, .bonus-card .natural .sanctuary { height: 100%; }
		.bonus-card .natural .book { height: 48px; max-width: 100%; margin-bottom: 0; }
		.bonus-card .natural .aura, .bonus-card .natural .motes, .bonus-card .orbit, .bonus-card .natural-chips, .bonus-card .award-pills { display: none; }
		.bonus-card .hex-rules-disclosure summary::after { margin-inline-start: auto; }
		.bonus-card .card-copy { padding: 5px 10px; }
		.bonus-card h3 { margin: 0 0 2px; min-height: 0; display: block; text-align: start; padding-bottom: 0; font-size: 1.0625rem; color: var(--ink); text-shadow: 0 2px 2px #090711; }
		.bonus-card h3::before, .bonus-card h3::after { display: none; }
		.card-copy p:not(.price) { margin: 2px 0; font-size: .8125rem; line-height: 1.25; }
		.card-copy .details { font-size: .8125rem; line-height: 1.25; }
		.chips { font-size: .75rem; padding: 2px 0; margin: 3px 0 1px; }
		.chips dd { font-size: .875rem; line-height: 1.15; }
		.hex-rules-disclosure { padding-top: 2px; }
		.card-action { gap: 6px 8px; padding-top: 2px; }
		.card-action .price { flex: 1 1 6.5rem; padding: 2px 8px; }
		.card-action .primary { min-width: 72px; padding: 6px 10px; }
		.confirmation .art { height: 54px; }
		.confirmation p:not(.price) { padding: 5px 12px; font-size: .8125rem; line-height: 1.3; }
		.confirmation .chips { margin: 4px 12px 1px; padding: 3px 0; font-size: .75rem; }
		.confirmation .price { margin: 4px 12px 6px; padding: 5px 10px; }
	}

	@media (prefers-reduced-motion: no-preference) {
		.body-frame::before, .body-frame::after { transition: opacity .18s ease-out; }
		.bonus-card { animation: unfold .25s ease-out both; }
		.bonus-card:nth-child(2) { animation-delay: 45ms; }
		.bonus-card:nth-child(3) { animation-delay: 90ms; }
		.bonus-card:nth-child(4) { animation-delay: 135ms; }
		.bonus-card { transition: border-color .2s ease-out, box-shadow .2s ease-out, translate .2s ease-out; }
		.bonus-card:is(:hover,:focus-within) { translate: 0 -2px; box-shadow: inset 0 0 0 2px #100c1680, 0 0 17px color-mix(in srgb, var(--glow) 46%, transparent); }
		.bonus-card:is(:hover, :focus-within) .backdrop::after { animation: glint .65s ease-out; }
		.backdrop img, .natural .sanctuary { transition: transform .45s cubic-bezier(.22,1,.36,1); }
		.natural .book { animation: hex-float 4.2s ease-in-out infinite; }
		.natural .aura { animation: hex-pulse 3.8s ease-in-out infinite; }
		.natural .motes span { animation: mote-twinkle 3.2s ease-in-out infinite; }
		.natural .motes span:nth-child(2) { animation-delay: .8s; }
		.natural .motes span:nth-child(3) { animation-delay: 1.6s; }
		.natural .motes span:nth-child(4) { animation-delay: 2.4s; }
		.bonus-card:is(:hover,:focus-within) .natural .book { filter: brightness(1.07) drop-shadow(0 9px 13px #06030cf0) drop-shadow(0 0 18px #ca7dff80); }
		.bonus-card:is(:hover,:focus-within) .backdrop img,
		.bonus-card:is(:hover,:focus-within) .natural .sanctuary { transform: scale(1.045); }
	}
	@keyframes unfold { from { opacity: .35; transform: translateY(6px); } to { opacity: 1; transform: none; } }
	@keyframes hex-float {
		0%, 100% { transform: translateY(0) rotate(0deg); }
		50% { transform: translateY(-5px) rotate(-1.5deg); }
	}
	@keyframes hex-pulse {
		0%, 100% { opacity: .48; transform: scale(.95); }
		50% { opacity: .85; transform: scale(1.08); }
	}
	@keyframes mote-twinkle {
		0%, 100% { opacity: .32; transform: rotate(45deg) scale(.78); }
		50% { opacity: .95; transform: rotate(45deg) scale(1.18); }
	}
</style>
