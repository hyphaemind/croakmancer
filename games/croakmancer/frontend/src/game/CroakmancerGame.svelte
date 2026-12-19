<script lang="ts">
	import { onDestroy, onMount, tick } from 'svelte';
	import type { Snippet } from 'svelte';
	import {
		AutoplayDialog,
		BetSelector,
		ControlBar,
		Dialog,
		InfoPanel,
		LoadingScreen,
		MessageDialog,
		ReplayBar,
		Toast,
		type InfoContent,
	} from 'studio-slot-ui';
	import 'studio-slot-ui/tokens.css';
	import { buildInfo, type SlotController } from 'studio-slot-game';
	import CourtScene from './CourtScene.svelte';
	import { courtImage } from './court-art';
	import RoyalTribute from './RoyalTribute.svelte';
	import CourtHud from './CourtHud.svelte';
	import CourtDock from './CourtDock.svelte';
	import CourtMenu from './CourtMenu.svelte';
	import BonusMenu from './BonusMenu.svelte';
	import IntroOverlay from './IntroOverlay.svelte';
	import HexbookTakeover from './HexbookTakeover.svelte';
	import HexHourRules from './HexHourRules.svelte';
	import { courtOf } from './court.svelte';
	import { asset, buyModes, courtColumns, isBonusOffered, type BuyMode } from './presentation';
	import { createRoundResults, resultKind, type RoundResult } from './round-results';
	import { hexHourPurchase } from './rules';


	type Props = { controller: SlotController; production: boolean; base?: string };
	const { controller, production, base = './' }: Props = $props();

	let host: HTMLDivElement;
	let controls = $state<HTMLDivElement>();
	let helpReturn: string | undefined;
	let selected = $state<{ mode: BuyMode; cost: number; multiplier: number; base: number } | null>(null);
	let ante = $state(false);
	let dialog = $state<null | 'bet' | 'autoplay' | 'feature' | 'petition' | 'info' | 'settings'>(null);
	const HELP_KEY = 'croakmancer.help.hidden.v1';
	const helpHidden = () => { try { return localStorage.getItem(HELP_KEY) === '1'; } catch { return false; } };
	let help = $state(false);
	let helpOffered = false;
	let mountFailed = $state(false);
	let focusAfterBonus = $state(false);
	let result = $state<RoundResult>();
	const observeResult = createRoundResults();
	const c = controller;
	const t = (k: string, v?: Record<string, string | number>) => (c.i18n ? c.i18n.t(k, v) : k);
	function winningNames(ids: string[]) {
		return ids.map((id) => c.config.game.symbols.find((symbol) => symbol.id === id)?.name ?? id).join(', ');
	}

	const session = $derived(c.session);
	const busy = $derived(!session || session.status !== 'ready');
	const jur = $derived(session?.jurisdiction);
	const layout = $derived(c.ui.layout);
	const court = courtOf(c.view);
	const spread = $derived(layout && courtColumns(layout));
	const portrait = $derived(layout ? layout.orientation === 'portrait' : typeof window !== 'undefined' && window.innerHeight > window.innerWidth * 1.05);
	const scene = $derived(c.view.scene === 'base' ? 'base' : court.stage === 3 ? 'storm' : 'free');
	const runningPayout = $derived(scene === 'base' ? c.view.win : court.bonusTotal);
	const payoutAmount = $derived(busy && session?.status !== 'betting' ? runningPayout : result?.payout ?? 0);
	const payoutHighlighted = $derived(busy
		? scene === 'base' && session?.status === 'playing' && payoutAmount > (c.view.roundBet ?? Infinity)
		: (result?.net ?? 0) > 0);
	const offeredModes = $derived(buyModes.filter(offered));
	const petitionAvailable = $derived(ante || offered('ante'));
	const castCost = $derived(session ? c.totalCost(ante ? 'ante' : 'base') : 0);
	const castAmount = $derived(c.money(castCost));
	const receipt = $derived(result ? {
		stake: c.money(result.stake),
		net: (result.net > 0 ? '+' : result.net < 0 ? '-' : '') + c.money(Math.abs(result.net)),
	} : undefined);
	const art = (name: string) => `url('${asset(name)}')`;
	const info = $derived.by(() => {
		if (!session && !c.replay) return null;
		const copy: Record<string, string> = {
			disclaimer: 'demoDisclaimer', guideSpin: 'demoCastGuide', guideBet: 'demoAmountGuide',
			guideAutoplay: 'demoAutoGuide', guideFeature: 'demoFeatureGuide',
		};
		const content = buildInfo(c.config, (key, vars) => t((__STUDIO_DEMO__ && copy[key]) || key, vars), c.money, c.betAmount || 1_000_000, (m) => c.modeCost(m), base);
		if (__STUDIO_DEMO__) content.rules.unshift({ heading: t('demoTheoryTitle'), text: t('demoTheory') });
		const modes = Object.keys(c.config.game.betModes);
		content.modes = content.modes.flatMap((row, index) => {
			const mode = modes[index];
			const visible = mode === 'base' || (mode === 'ante' ? petitionAvailable : offeredModes.some((id) => id === mode));
			if (!c.replay && !visible) return [];
			return [__STUDIO_DEMO__ ? { ...row, description: t(mode === 'base' ? 'demoBaseMode' : mode === 'ante' ? 'demoAnteMode' : 'demoBuyMode') } : row];
		});
		return content;
	});

	// Once the game is ready. Honor opt-outs stored by the previous intro, and never cover a replay.
	$effect(() => {
		if (helpOffered || c.ui.phase !== 'ready' || busy || c.replay) return;
		helpOffered = true;
		if (!helpHidden()) help = true;
	});
	$effect.pre(() => {
		if (!session) return;
		const settled = observeResult(session, (mode) => c.modeCost(mode), c.betAmount);
		if (settled) result = settled;
		else if (session.status === 'betting' || session.round) result = undefined;
	});
	$effect(() => {
		if (!focusAfterBonus || busy || court.takeover) return;
		focusAfterBonus = false;
		controls?.querySelector<HTMLElement>('.spin')?.focus({ preventScroll: true });
	});
	function advanceTakeover() {
		if (!c.replay && court.takeover?.exit && court.takeover.phase === 'intro') focusAfterBonus = true;
		court.takeoverAction?.();
	}
	function openMenu() {
		if (c.ui.autoplayRemaining > 0) c.stopAutoplay();
		dialog = 'settings';
	}
	// Moving between sheets is a short tactile cue. Closing a sheet to cast has its own sound.
	let lastSheet = '';
	$effect(() => {
		const active = dialog ?? (help ? 'library' : '');
		if (active && active !== lastSheet && lastSheet !== '' && c.sound) c.sound.play('page_turn');
		lastSheet = active || 'court';
	});
	async function closeHelp() {
		help = false;
		c.sound.play('page_turn');
		await tick();
		controls?.querySelector<HTMLElement>(helpReturn ?? '.spin')?.focus({ preventScroll: true });
		helpReturn = undefined;
	}
	function openHelp() {
		helpReturn = '.info';
		dialog = null;
		help = true;
	}
	// The shared InfoPanel has no slot for title actions: add a "How to play" button to its header (title-local workaround).
	$effect(() => {
		if (dialog !== 'info') return;
		const label = t('howToPlay');
		const raf = requestAnimationFrame(() => {
			const header = document.querySelector<HTMLElement>(`.dialog[aria-label="${CSS.escape(t('infoTitle'))}"] header`);
			if (!header || header.querySelector('.croak-help')) return;
			const button = document.createElement('button');
			button.type = 'button';
			button.className = 'croak-help';
			button.textContent = label;
			button.addEventListener('click', openHelp);
			header.insertBefore(button, header.lastElementChild);
		});
		return () => cancelAnimationFrame(raf);
	});

	function onSpin() {
		if (dialog || help) return;
		if (c.ui.autoplayRemaining > 0) {
			c.stopAutoplay();
			return;
		}
		if (ante && c.canBet && !canSelect('ante')) {
			c.toast(t('bonusUnavailable'));
			return;
		}
		const mode = ante ? 'ante' : 'base';
		void c.spin(mode);
	}
	function offered(mode: BuyMode | 'ante') {
		return Boolean(session?.config && c.config.game.betModes[mode] && isBonusOffered(mode, session.config.gameModes, Boolean(jur?.disabledBuyFeature)));
	}
	function canSelect(mode: BuyMode | 'ante') {
		return offered(mode) && c.canBet && c.ui.autoplayRemaining === 0 && c.betAmount > 0 && c.isModeAvailable(mode);
	}
	function selectFeature(mode: BuyMode) {
		if (dialog !== 'feature' || selected || !canSelect(mode)) return;
		const cost = c.totalCost(mode);
		if (__STUDIO_DEMO__) {
			if ((session?.balance?.amount ?? 0) < cost) return;
			// Consume the dialog action synchronously; a second tap cannot place another order.
			dialog = null;
			void c.spin(mode);
			return;
		}
		selected = { mode, cost, multiplier: c.modeCost(mode), base: c.betAmount };
	}
	function closeFeature() {
		if (selected) selected = null;
		else dialog = null;
	}
	function confirmFeature() {
		if (dialog !== 'feature' || !selected) return;
		const { mode, cost, multiplier, base: quotedBase } = selected;
		if (!canSelect(mode) || c.betAmount !== quotedBase || c.modeCost(mode) !== multiplier || c.totalCost(mode) !== cost) return;
		if ((session?.balance?.amount ?? 0) < cost) return;
		selected = null;
		dialog = null;
		void c.spin(mode);
	}
	function togglePetition() {
		if (dialog !== 'petition' || !(ante ? c.canBet : canSelect('ante'))) return;
		ante = !ante;
		dialog = null;
	}
	function onKey(e: KeyboardEvent) {
		if (help) return;
		if (e.repeat && e.key === 'Enter' && e.target === controls?.querySelector('.spin')) {
			e.preventDefault();
			return;
		}
		if (e.code !== 'Space' || dialog || c.ui.phase !== 'ready' || c.replay) return;
		if (jur?.disabledSpacebar) return;
		// Native controls own Space when focused; the shortcut must not cast as well.
		if (e.defaultPrevented || (e.target instanceof Element && e.target.closest('button, input, select, textarea, a[href], [contenteditable]'))) return;
		e.preventDefault();
		if (!e.repeat) onSpin();
	}
	async function fullscreen() {
		if (document.fullscreenElement) await document.exitFullscreen();
		else await document.documentElement.requestFullscreen?.();
	}

	onMount(() => {
		const initStage = c.stage.init.bind(c.stage);
		let startingRenderer = false;
		c.stage.init = async (target, options) => {
			startingRenderer = true;
			await initStage(target, { ...options, backgroundAlpha: 0 });
			startingRenderer = false;
		};
		void c.mount(host).catch((error) => {
			mountFailed = true;
			c.ui.fatal = startingRenderer
				? { title: t('graphicsErrorTitle'), message: t('graphicsErrorMessage') }
				: { title: t('presentationErrorTitle'), message: t('presentationErrorMessage') };
			c.ui.phase = 'fatal';
			console.error('Croakmancer presentation failed to initialize', error);
		});
		window.addEventListener('keydown', onKey);
	});
	onDestroy(() => {
		window.removeEventListener('keydown', onKey);
		c.destroy();
	});
</script>

{#snippet renderRule(rule: InfoContent['rules'][number], fallback: Snippet)}
	{#if rule.heading === t('ruleHexHourHeading')}
		<HexHourRules {t} />
		{#if offeredModes.length}
			<ul class="hex-purchases">
				{#each offeredModes as mode (mode)}
					<li>{hexHourPurchase(mode, t)}</li>
				{/each}
			</ul>
		{/if}
	{:else}
		{@render fallback()}
	{/if}
{/snippet}

<div class="studio-ui shell croak" class:spread={Boolean(spread)} class:bonus={c.view.scene === 'free'} class:quiet={__STUDIO_DEMO__} style:--ui-bar-height={`${layout?.uiBarHeight ?? 96}px`} style:--ui-gutter={'12vw'}
	style:--court-edge={`${spread?.edge ?? 0}px`} style:--support-width={`${spread?.support ?? 0}px`}
	style:--cast-bezel={art('ui/C1_bezel_ring_2x.png')} style:--f1={art('ui/F1_reel_frame_9slice.png')} style:--u1={art('ui/U1_panel_9slice.png')}
	style:--p1={art('ui/P1_royal_hoard_9slice.png')} style:--m1={art('ui/M1_candle_frame_9slice.png')}>
	<CourtScene {portrait} {scene} stage={court.stage} coveredEntry={court.takeover !== null} />
	<div class="canvas" bind:this={host}></div>
	<div class="court-layer"><CourtHud {controller} /></div>
	{#if court.tribute}
		<RoyalTribute prize={court.tribute} turbo={c.ui.turbo} />
	{/if}

	{#if c.ui.phase === 'ready' && c.replay}
		<ReplayBar
			status={c.replay.status}
			playLabel={t('replayPlay')}
			playAgainLabel={t('replayAgain')}
			costLabel={t('modeCost')}
			realCostLabel={t('replayRealCost')}
			winLabel={t('win')}
			mode={c.replay.mode}
			cost={c.launch.replay?.amount ? c.money(c.launch.replay.amount) : null}
			realCost={c.replayCosts.realCost !== null ? c.money(c.replayCosts.realCost) : null}
			win={c.replayCosts.payout !== null ? c.money(c.replayCosts.payout) : `${c.replay.payoutMultiplier}x`}
			onplay={() => c.playReplayRound()}
		/>
		<MessageDialog open={c.replay.status === 'error'} title={t('connectionErrorTitle')} message={t('replayError')} />
	{:else if c.ui.phase === 'ready' && session}
		<div class="controls" bind:this={controls}>
		{#if __STUDIO_DEMO__}
			<CourtDock {controller} {castAmount} settled={busy ? undefined : receipt} {ante} running={busy}
				payout={c.money(payoutAmount)} {payoutHighlighted} feature={offeredModes.length > 0 && scene === 'base'}
				petition={petitionAvailable && scene === 'base'} onpetition={() => (dialog = 'petition')}
				blocked={session.status === 'error'} onspin={onSpin}
				onamount={() => (dialog = 'bet')} onmenu={openMenu} onbonus={() => (dialog = 'feature')}
				onauto={() => (c.ui.autoplayRemaining > 0 ? c.stopAutoplay() : (dialog = 'autoplay'))} />
		{:else}
		<ControlBar
			labels={{
				balance: t(__STUDIO_DEMO__ ? 'fictionalBalance' : 'balance'), bet: t(ante ? 'anteCastCost' : 'castAmount'), win: t(busy ? 'payoutRunning' : 'payoutLast'), spin: t('spin'), stop: t('stopReels'), stopAutoplay: t('stopScheduling'), finishing: t('casting'), menu: t('menu'), info: t('info'),
				sound: t('sound'), turbo: t('turbo'), autoplay: t('autoplay'), increase: t('increase'), decrease: t('decrease'),
				feature: t('featureTitle'), fullscreen: t('fullscreen'),
			}}
			balance={session.balance ? c.money(session.balance.amount) : '-'}
			bet={castAmount}
			win={c.money(payoutAmount)}
			winHighlight={payoutHighlighted}
			announceWin={false}
			spinAmount={castAmount}
			spinAmountLabel={t('castWithAmount', { amount: castAmount })}
			canStopReels={c.ui.reelsMoving}
			spinState={session.status === 'error' ? 'disabled' : session.status === 'ready' ? 'idle' : 'spinning'}
			autoplayRemaining={c.ui.autoplayRemaining}
			canChangeBet={!busy && c.ui.autoplayRemaining === 0}
			muted={c.ui.muted}
			turbo={c.ui.turbo}
			showTurbo={!jur?.disabledTurbo}
			showAutoplay={!jur?.disabledAutoplay && !ante}
			showFeature={offeredModes.length > 0 && scene === 'base'}
			showFullscreen={!jur?.disabledFullscreen}
			featureLabel={t('featureTitle')}

			freeSpins={c.view.freeSpins ? { remaining: Math.max(0, c.view.freeSpins.total - c.view.freeSpins.current), label: t('spinsLeft'), showCount: false } : undefined}
			orientation={layout?.orientation ?? 'landscape'}
			compact={layout?.compact ?? false}
			onspin={onSpin}
			onstop={jur?.disabledSlamstop ? undefined : onSpin}
			onbetup={() => c.stepBet(1)}
			onbetdown={() => c.stepBet(-1)}
			onbetopen={() => (dialog = 'bet')}
			oninfo={() => (dialog = 'info')}
			onmenu={openMenu}
			onsound={() => c.toggleSound()}
			onturbo={() => c.toggleTurbo()}
			onautoplay={() => (c.ui.autoplayRemaining > 0 ? c.stopAutoplay() : (dialog = 'autoplay'))}
			onfeature={() => (dialog = 'feature')}
			onfullscreen={fullscreen}
		>
			{#snippet featureIcon()}
				<img class="feature-art" src={asset('symbols/S.png')} alt="" draggable="false" />
			{/snippet}
		</ControlBar>
		{/if}
		</div>
		<div class="round-announcement" role="status" aria-atomic="true">
			{#if result}
				{@const outcome = resultKind(result)}
				{t('roundResult')}.
				{#if outcome !== 'even'}{t(`result_${outcome}`)}.{/if}
				{t('roundStake')}: {c.money(result.stake)}.
				{t('roundPayout')}: {c.money(result.payout)}.
				{t('roundNet')}: {receipt?.net}.
				{t('roundBalance')}: {c.money(result.balance)}.
				{result.winningSymbols?.length ? t('roundWinningSymbols', { symbols: winningNames(result.winningSymbols) }) : !result.bonusSpins ? t('roundNoMatch') : ''}
				{#if result.bonusSpins}{t('roundBonusSpins', { count: result.bonusSpins })}{/if}
			{/if}
		</div>
		<BetSelector open={dialog === 'bet'} title={t('selectBet')} closeLabel={t('close')} levels={c.betLevels} selected={session.betLevelIndex} format={c.money} onselect={(i) => c.setBetLevel(i)} onclose={() => (dialog = null)} />
		<AutoplayDialog open={dialog === 'autoplay'} title={t('autoplayTitle')} message={t(__STUDIO_DEMO__ ? 'demoAutoGuide' : 'autoplayMessage')} quote={__STUDIO_DEMO__ ? (n) => t('demoAutoQuote', { count: n, each: castAmount, total: c.money(n * castCost) }) : undefined} confirmLabel={t('autoplayStart')} cancelLabel={t('cancel')} oncancel={() => (dialog = null)} onconfirm={(n) => { dialog = null; void c.autoplay(n); }} />
		<BonusMenu {controller} open={dialog === 'feature'} modes={offeredModes} {selected} {canSelect} onclose={closeFeature} onselect={selectFeature} onconfirm={confirmFeature} />
		<Dialog title={t('anteCard')} open={dialog === 'petition'} onclose={() => (dialog = null)} closeLabel={t('close')}>
			<div class="petition-details">
				<p>{t('anteDescription')}</p>
				<p class="petition-price">{t('anteCost', { cost: c.money(c.totalCost('ante')), multiplier: c.modeCost('ante') })}</p>
				<p>{t('anteDetail')}</p>
				{#if __STUDIO_DEMO__}<p>{t('anteDemoDetail')}</p>{/if}
			</div>
			{#snippet footer()}
				<button type="button" class="petition-action" disabled={!(ante ? c.canBet : canSelect('ante'))} onclick={togglePetition}>
					{t(ante ? 'anteDisable' : 'anteEnable')}
				</button>
			{/snippet}
		</Dialog>
		<Dialog title={t('settingsTitle')} open={dialog === 'settings'} onclose={() => (dialog = null)} closeLabel={t('close')}>
			<CourtMenu {controller} onhelp={openHelp} oninfo={() => (dialog = 'info')} onfullscreen={fullscreen}
				onpetition={petitionAvailable && scene === 'base' ? () => (dialog = 'petition') : undefined}
				{ante} locked={busy || c.ui.autoplayRemaining > 0} />
		</Dialog>
		<MessageDialog open={session.status === 'error' && session.error?.kind === 'settle_failed'} title={t('error_settle_failed')} message={t(__STUDIO_DEMO__ ? 'demoSettleError' : 'settleErrorMessage')} actionLabel={t('retry')} onaction={() => c.retrySettle()} />
	{/if}

	{#if info}<InfoPanel open={dialog === 'info'} content={info} onclose={() => (dialog = null)} {renderRule} />{/if}
	{#if help && c.ui.phase === 'ready'}
		<IntroOverlay {t} onclose={closeHelp} title={c.config.game.title} muted={c.ui.muted}
			onsound={() => { c.toggleSound(); if (!c.ui.muted) c.sound.play('page_turn'); }} onturn={() => c.sound.play('page_turn')}
			logo={`${base}${(c.config.assets.logo ?? 'assets/branding/logo.png').replace(/^\.?\//, '')}`}
			library={courtImage('base', portrait, asset)} />
	{/if}
	<Toast message={c.view.message} />

	{#if c.ui.phase === 'loading'}
		<div class="loading-art" style:--plate={art(`branding/G3_loading${portrait ? '_portrait' : ''}.webp`)} style:--emission={art(`branding/G3_loading${portrait ? '_portrait' : ''}_glow.webp`)}>
		<LoadingScreen progress={c.ui.progress} title={c.config.game.title} label={t('loading')} logo={c.config.assets.logo ? `${base}${c.config.assets.logo.replace(/^\.?\//, '')}` : undefined} />
		</div>
	{/if}
	{#if c.ui.fatal}
		<MessageDialog open title={c.ui.fatal.title} message={c.ui.fatal.message}
			actionLabel={mountFailed ? t('reloadGame') : undefined}
			onaction={mountFailed ? () => window.location.reload() : undefined} />
	{/if}
	{#if !production && !__STUDIO_DEMO__ && c.ui.phase === 'ready'}
		<div class="dev">{t(c.ui.usesPlaceholders ? 'devBuild' : 'introDev')}</div>
	{/if}
	{#if court.takeover}<HexbookTakeover frame={court.takeover} {t} onaction={advanceTakeover} />{/if}
</div>

<style>
	.shell {
		position: fixed;
		inset: 0;
		overflow: hidden;
		--ink: #141b21;
		--forest: #1e2724;
		--paper: #f4ebdc;
		--gold: #c6a768;
		--jade: #62f0b2;
		--amethyst: #c4a1ff;
		--court-cavity: #100f17;
		--court-panel: #191724;
		--court-panel-border: #5c492699;
		--court-label: #c4bba9;
		--court-cta: linear-gradient(#fff1a9, #ffcc55 46%, #e19b2f 52%, #fac653);
		--court-win: #27c481;
		--court-hoard: #ffca7a;
		--court-spell: #7c4ce0;
		background: var(--ink);
		--ui-font: 'Cinzel', Georgia, serif;
		--ui-font-display: var(--ui-font);
		--ui-font-marquee: 'Barlow Condensed', 'Arial Narrow', Impact, sans-serif;
		--ui-font-body: 'Plus Jakarta Sans', system-ui, sans-serif;
		--ui-text: var(--paper);
		--ui-text-dim: #ded6c3;
		--ui-accent: var(--gold);
		--ui-accent-2: #ac874d;
		--ui-island-face: var(--forest);
		--ui-island-active: #2a4139;
		--ui-island-rim: var(--gold);
		--ui-border: var(--gold);
		--ui-bg-solid: var(--court-panel);
		--ui-glow: 0 0 16px #caa24c40;
		--ui-radius: 5px;
		--ui-radius-lg: 9px;
		color: var(--ui-text);
		touch-action: manipulation;
		user-select: none;
	}
	.canvas {
		position: absolute;
		inset: 0;
		z-index: 2;
	}
	.controls { position: absolute; inset: 0; z-index: 4; pointer-events: none; }
	.court-layer { display: contents; }
	.round-announcement { position: absolute; width: 1px; height: 1px; margin: -1px; overflow: hidden; clip-path: inset(50%); }
	.hex-purchases { padding-inline-start: 20px; font: 500 13px/1.5 var(--ui-font-body); }
	.shell :global(.dialog p) { font: 500 clamp(12px, 1vw, 14px)/1.45 var(--ui-font-body); text-transform: none; }
	.petition-details p { margin: 0 0 9px; }
	.shell .petition-details .petition-price { color: #ffe29b; font-weight: 800; font-variant-numeric: tabular-nums; }
	.petition-action { min-height: 44px; color: #211305; background: var(--court-cta); cursor: pointer; }
	.petition-action:disabled { opacity: .6; cursor: default; }

	.feature-art { border-radius: 50%; background: radial-gradient(#422b62, #171120 72%); outline: 1px solid #b39463; outline-offset: 3px; }
	.controls :global(.spin.spinning .core) { animation: cast-impact 90ms ease-out both; }
	@keyframes cast-impact { from { scale: .77; opacity: .72; } 62% { scale: 1.08; } to { scale: 1; opacity: 1; } }
	@media (prefers-reduced-motion: reduce) { .controls :global(.spin.spinning .core) { animation: none; } }
	.controls :global(.spin) { --ui-cast-label-size: clamp(15px, 1.7vw, 24px); --ui-cast-amount-size: clamp(11px, .9vw, 14px); }
	.controls :global(.right .spin .core) { font-family: var(--ui-font-marquee); font-weight: 900; }
	.controls :global(.right .spin .idle-amount strong) { font-family: var(--ui-font-marquee); font-weight: 900; text-transform: uppercase; }
	.controls :global(.right .spin) { border-radius: 50%; color: #fff1c7; filter: drop-shadow(0 4px 9px #080704c7); }
	.controls :global(.right .spin::before) { z-index: 0; clip-path: none; background: var(--cast-bezel) center / contain no-repeat; pointer-events: none; }
	.controls :global(.right .spin::after) { inset: 6%; border-radius: 50%; clip-path: none; }
	.controls :global(.right .spin:not(.bonus-spin)::after) { background: var(--court-cta); transition: filter 90ms ease-out; }
	.controls :global(.right .spin:not(.bonus-spin):enabled .core) { color: #181209; }
	.controls :global(.right .spin:not(.bonus-spin):enabled:hover::after) { filter: brightness(1.23); }
	.controls :global(.right .spin:not(.bonus-spin):enabled:active::after) { filter: brightness(.82); }
	.controls :global(.right .spin:disabled) { opacity: 1; }
	.controls :global(.right .spin:not(.bonus-spin):disabled::after) { background: #28352d; }
	.controls :global(.right .spin:not(.bonus-spin) .ring) { border-color: #f1ce86; opacity: .55; }
	.controls :global(.right .spin.bonus-spin::after) { background: #372848; }
	.controls :global(.right .spin.bonus-spin) { color: var(--amethyst); }
	.controls :global(.bar button:focus-visible) { outline: 2px solid #e6b94e; outline-offset: 2px; }
	.controls :global(.bar button.cast:focus-visible) { outline-color: #362412; outline-offset: -5px; }
	.controls :global(.values .label) { font: 600 clamp(10px, .8vw, 12px)/1.2 var(--ui-font-body); letter-spacing: .08em; color: var(--court-label); }
	.controls :global(.values .bet-value:disabled) { opacity: 1; }
	.controls :global(.values .amount) { font: 750 clamp(14px, 1.38vw, 24px)/1.15 var(--ui-font-body); font-variant-numeric: tabular-nums; }
	.controls :global(.values) { bottom: max(8px, env(safe-area-inset-bottom)); padding: 5px 8px; border-radius: 5px; background: var(--court-panel); border: 1px solid var(--court-panel-border); box-shadow: inset 0 0 0 2px #14130f; }
	.quiet .controls :global(.bar .tool:not(.turbo)::before), .quiet .controls :global(.bar .tool:not(.turbo)::after) { display: none; }
	.quiet .controls :global(.bar .feature .monogram) { width: 61%; height: 61%; }
	.spread .controls :global(.right) { right: auto; left: calc(var(--court-edge) + var(--support-width) - var(--hero) - 3px); }
	@media (orientation: portrait) {
		.controls :global(.bar.portrait) { --utility: clamp(38px, 10vw, 44px); --hero: clamp(62px, 19.5vw, 89px); }
		.controls :global(.portrait .utility) { top: 50%; bottom: auto; transform: translateY(-50%); }
		.controls :global(.portrait .left-tools) { left: calc(100% + 4px); }
		.controls :global(.portrait .right-tools) { right: calc(100% + 4px); }
		.controls :global(.portrait .values .label) { white-space: normal; }
		.controls :global(.portrait .bet-value) { padding-inline: 5px; }
		.controls :global(.values) { padding-inline: 5px; }
	}

	.shell :global(.croak-help) { margin-left: auto; margin-right: 10px; padding: 6px 12px; font: inherit; font-size: 13px; font-weight: 700; color: #ffe8b2; background: #153a31; border: 1px solid #e2c072; border-radius: 6px; cursor: pointer; }
	.loading-art { position: absolute; inset: 0; z-index: 100; }
	.loading-art :global(.loading) { background: linear-gradient(#0b091352, #0c0915a0), var(--emission) center/cover, var(--plate) center/cover; background-blend-mode: normal, screen, normal; }
	.loading-art :global(.loading img) { width: min(720px, 86vw); }
	.shell :global(.dialog) { background: radial-gradient(ellipse at 50% 0%, #302239, #15131e 75%); border-color: #b7935d; box-shadow: inset 0 0 0 3px #0e0b14, inset 0 0 0 4px #68472880, 0 16px 54px #000a; }
	.shell :global(.dialog header) { border-bottom: 1px solid #e8bc6840; }
	.shell :global(.dialog header h2) { color: #ffe19b; font: 900 clamp(21px, 4vw, 30px)/1 var(--ui-font-marquee); letter-spacing: .03em; }
	.shell :global(.dialog .close) { width: 40px; height: 40px; color: #ffe4a4; flex-shrink: 0; }
	@media (prefers-reduced-motion: no-preference) {
		.shell :global(.dialog[open]) { animation: open-sheet 180ms ease-out; }
	}
	@keyframes open-sheet { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
	.dev {
		position: absolute;
		top: 8px;
		right: 8px;
		max-width: calc(100% - 16px);
		padding: 4px 8px;
		font: 600 11px/1.25 system-ui, sans-serif;
		background: #8e211e;
		color: #fff;
		border-radius: 6px;
		z-index: 200;
		pointer-events: none;
	}

</style>
