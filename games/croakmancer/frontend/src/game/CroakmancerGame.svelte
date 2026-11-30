<script lang="ts">
	import { onDestroy, onMount, tick } from 'svelte';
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
	} from 'studio-slot-ui';
	import 'studio-slot-ui/tokens.css';
	import { buildInfo, type SlotController } from 'studio-slot-game';
	import CourtScene from './CourtScene.svelte';
	import { courtImage } from './court-art';
	import CourtHud from './CourtHud.svelte';
	import CourtDock from './CourtDock.svelte';
	import BonusMenu from './BonusMenu.svelte';
	import IntroOverlay from './IntroOverlay.svelte';
	import HexbookTakeover from './HexbookTakeover.svelte';
	import { courtOf } from './court.svelte';
	import { aperture, asset, buyModes, courtColumns, isBonusOffered, type BuyMode } from './presentation';
	import { createRoundResults, resultKind, type RoundResult } from './round-results';


	type Props = { controller: SlotController; production: boolean; base?: string };
	const { controller, production, base = './' }: Props = $props();

	let host: HTMLDivElement;
	let controls = $state<HTMLDivElement>();
	let helpReturn: string | undefined;
	let selected = $state<{ mode: BuyMode; cost: number; multiplier: number; base: number } | null>(null);
	let ante = $state(false);
	let dialog = $state<null | 'bet' | 'autoplay' | 'feature' | 'info' | 'settings'>(null);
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
	const board = $derived(layout && aperture(layout, c.config.game.board.reels, court.rows || c.config.game.board.rows[0]));
	const portrait = $derived(layout ? layout.orientation === 'portrait' : typeof window !== 'undefined' && window.innerHeight > window.innerWidth * 1.05);
	const scene = $derived(c.view.scene === 'base' ? 'base' : court.stage === 3 ? 'storm' : 'free');
	const offeredModes = $derived(buyModes.filter((mode) => (mode === 'ante' && ante) || offered(mode)));
	const castCost = $derived(session ? c.totalCost(ante ? 'ante' : 'base') : 0);
	const castAmount = $derived(c.money(castCost));
	const art = (name: string) => `url('${asset(name)}')`;
	const info = $derived.by(() => {
		if (!session && !c.replay) return null;
		const copy: Record<string, string> = {
			disclaimer: 'demoDisclaimer', guideSpin: 'demoCastGuide', guideBet: 'demoAmountGuide',
			guideAutoplay: 'demoAutoGuide', guideFeature: 'demoFeatureGuide',
		};
		const content = buildInfo(c.config, (key, vars) => t((__STUDIO_DEMO__ && copy[key]) || key, vars), c.money, c.betAmount || 1_000_000, (m) => c.modeCost(m), base);
		if (__STUDIO_DEMO__) {
			content.rules.unshift({ heading: t('demoTheoryTitle'), text: t('demoTheory') });
			const modes = Object.keys(c.config.game.betModes);
			content.modes = content.modes.flatMap((row, index) => {
				const mode = modes[index];
				if (mode !== 'base' && !offeredModes.some((id) => id === mode)) return [];
				return [{ ...row, description: t(mode === 'base' ? 'demoBaseMode' : mode === 'ante' ? 'demoAnteMode' : 'demoBuyMode') }];
			});
		}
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
	async function closeHelp() {
		help = false;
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
		void c.spin(ante ? 'ante' : 'base');
	}
	function offered(mode: BuyMode) {
		return Boolean(session?.config && c.config.game.betModes[mode] && isBonusOffered(mode, session.config.gameModes, Boolean(jur?.disabledBuyFeature)));
	}
	function canSelect(mode: BuyMode) {
		return offered(mode) && c.canBet && c.ui.autoplayRemaining === 0 && c.betAmount > 0 && c.isModeAvailable(mode);
	}
	function selectFeature(mode: BuyMode) {
		if (dialog !== 'feature' || selected) return;
		if (mode === 'ante' && ante && c.canBet) { ante = false; dialog = null; return; }
		if (!canSelect(mode)) return;
		const cost = c.totalCost(mode);
		if (__STUDIO_DEMO__) {
			if (mode !== 'ante' && (session?.balance?.amount ?? 0) < cost) return;
			// Consume the dialog action synchronously; a second tap cannot place another order.
			dialog = null;
			if (mode === 'ante') ante = true;
			else void c.spin(mode);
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
		if (mode !== 'ante' && (session?.balance?.amount ?? 0) < cost) return;
		selected = null;
		dialog = null;
		if (mode === 'ante') ante = true;
		else void c.spin(mode);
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

<div class="studio-ui shell croak" class:spread={Boolean(spread)} class:bonus={c.view.scene === 'free'} class:result-visible={Boolean(result)} class:quiet={__STUDIO_DEMO__} style:--ui-bar-height={`${layout?.uiBarHeight ?? 96}px`} style:--ui-gutter={'12vw'}
	style:--court-edge={`${spread?.edge ?? 0}px`} style:--support-width={`${spread?.support ?? 0}px`} style:--board-bottom={`${board ? board.y + board.height : 0}px`}
	style:--receipt-frame-bottom={`${board ? board.y + board.height + board.rail + board.rim : 0}px`}
	style:--dock-bottom={`${layout && board ? layout.height - board.dock.top : 122}px`} style:--dock-left={`${board?.dock.x ?? 0}px`} style:--dock-width={`${board?.dock.width ?? 0}px`}
	style:--cast-bezel={art('ui/C1_bezel_ring_2x.png')} style:--f1={art('ui/F1_reel_frame_9slice.png')} style:--u1={art('ui/U1_panel_9slice.png')}
	style:--p1={art('ui/P1_royal_hoard_9slice.png')} style:--m1={art('ui/M1_candle_frame_9slice.png')}>
	<CourtScene {portrait} {scene} coveredEntry={court.takeover !== null} />
	<div class="canvas" bind:this={host}></div>
	<div class="court-layer"><CourtHud {controller} /></div>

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
			<CourtDock {controller} {castAmount} {ante} running={busy}
				payout={c.money(busy && session.status !== 'betting' ? c.view.win : result?.payout ?? 0)}
				profit={!busy && (result?.net ?? 0) > 0} feature={offeredModes.length > 0 && scene === 'base'}
				blocked={session.status === 'error'} onspin={onSpin}
				onamount={() => (dialog = 'bet')} oninfo={() => (dialog = 'info')} onbonus={() => (dialog = 'feature')}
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
			win={c.money(busy && session.status !== 'betting' ? c.view.win : result?.payout ?? 0)}
			winHighlight={!busy && (result?.net ?? 0) > 0}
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
			featureLabel={t(ante ? 'anteActive' : 'featureTitle')}

			freeSpins={c.view.freeSpins ? { remaining: Math.max(0, c.view.freeSpins.total - c.view.freeSpins.current), label: t('spinsLeft') } : undefined}
			orientation={layout?.orientation ?? 'landscape'}
			compact={layout?.compact ?? false}
			onspin={onSpin}
			onstop={jur?.disabledSlamstop ? undefined : onSpin}
			onbetup={() => c.stepBet(1)}
			onbetdown={() => c.stepBet(-1)}
			onbetopen={() => (dialog = 'bet')}
			oninfo={() => (dialog = 'info')}
			onmenu={() => (dialog = 'settings')}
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
		<div class="round-result" role="status" aria-atomic="true">
			{#if result}
				{#key result}
					{@const outcome = resultKind(result)}
					<span class="result-heading">{t('roundResult')}.</span>
					<div class="receipt" data-outcome={outcome}>
					{#if outcome !== 'even'}
						<p class="result-verdict">{t(`result_${outcome}`)}</p>
					{/if}
					<dl>
						<div><dt>{t('roundStake')}</dt><dd>{c.money(result.stake)}</dd></div>
						<div><dt>{t('roundPayout')}</dt><dd>{c.money(result.payout)}</dd></div>
						<div><dt>{t('roundNet')}</dt><dd>{result.net > 0 ? '+' : result.net < 0 ? '-' : ''}{c.money(Math.abs(result.net))}</dd></div>
						<div><dt>{t('roundBalance')}</dt><dd>{c.money(result.balance)}</dd></div>
					</dl>
					<!-- svelte-ignore a11y_no_noninteractive_tabindex (Long result details scroll inside the mobile receipt.) -->
					<div class="result-board" role="region" aria-label={t('roundDetails')} tabindex={(result.winningSymbols?.length ?? 0) > 1 ? 0 : undefined}>
						{result.winningSymbols?.length ? t('roundWinningSymbols', { symbols: winningNames(result.winningSymbols) }) : !result.bonusSpins ? t('roundNoMatch') : ''}
						{#if result.bonusSpins}{t('roundBonusSpins', { count: result.bonusSpins })}{/if}
					</div>
					</div>
				{/key}
			{/if}
		</div>
		<BetSelector open={dialog === 'bet'} title={t('selectBet')} closeLabel={t('close')} levels={c.betLevels} selected={session.betLevelIndex} format={c.money} onselect={(i) => c.setBetLevel(i)} onclose={() => (dialog = null)} />
		<AutoplayDialog open={dialog === 'autoplay'} title={t('autoplayTitle')} message={t(__STUDIO_DEMO__ ? 'demoAutoGuide' : 'autoplayMessage')} quote={__STUDIO_DEMO__ ? (n) => t('demoAutoQuote', { count: n, each: castAmount, total: c.money(n * castCost) }) : undefined} confirmLabel={t('autoplayStart')} cancelLabel={t('cancel')} oncancel={() => (dialog = null)} onconfirm={(n) => { dialog = null; void c.autoplay(n); }} />
		<BonusMenu {controller} open={dialog === 'feature'} modes={offeredModes} {selected} {ante} {canSelect} onclose={closeFeature} onselect={selectFeature} onconfirm={confirmFeature} />
		{#if !__STUDIO_DEMO__}
		<Dialog title={t('settingsTitle')} open={dialog === 'settings'} onclose={() => (dialog = null)} closeLabel={t('close')}>
			<button class="row link" onclick={openHelp}>{t('howToPlay')}</button>
			<label class="row"><span>{c.ui.muted ? t('soundOff') : t('soundOn')}</span><input type="checkbox" checked={!c.ui.muted} onchange={() => c.toggleSound()} /></label>
			{#if !jur?.disabledTurbo}<label class="row"><span>{t('turbo')}</span><input type="checkbox" checked={c.ui.turbo} onchange={() => c.toggleTurbo()} /></label>{/if}
			{#if !jur?.disabledFullscreen}<button class="row link" onclick={fullscreen}>{t('fullscreen')}</button>{/if}
			<label class="row"><span>{t('musicVolume')}</span><input type="range" min="0" max="1" step="0.05" value={c.sound?.settings.musicVolume ?? 0.6} oninput={(e) => c.sound.setVolume('music', Number((e.target as HTMLInputElement).value))} /></label>
			<label class="row"><span>{t('effectsVolume')}</span><input type="range" min="0" max="1" step="0.05" value={c.sound?.settings.sfxVolume ?? 0.9} oninput={(e) => c.sound.setVolume('sfx', Number((e.target as HTMLInputElement).value))} /></label>
		</Dialog>
		{/if}
		<MessageDialog open={session.status === 'error' && session.error?.kind === 'settle_failed'} title={t('error_settle_failed')} message={t(__STUDIO_DEMO__ ? 'demoSettleError' : 'settleErrorMessage')} actionLabel={t('retry')} onaction={() => c.retrySettle()} />
	{/if}

	{#if info}<InfoPanel open={dialog === 'info'} content={info} onclose={() => (dialog = null)} />{/if}
	{#if help && c.ui.phase === 'ready'}
		<IntroOverlay {t} onclose={closeHelp} title={c.config.game.title}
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
		--paper: #f4f1ea;
		--gold: #c6a768;
		--jade: #91dfc6;
		--amethyst: #c9aaff;
		background: var(--ink);
		--ui-font: 'Cinzel', Georgia, serif;
		--ui-font-display: 'Cinzel Decorative', Georgia, serif;
		--ui-text: var(--paper);
		--ui-text-dim: #ded6c3;
		--ui-accent: var(--gold);
		--ui-accent-2: #ac874d;
		--ui-island-face: var(--forest);
		--ui-island-active: #2a4139;
		--ui-island-rim: var(--gold);
		--ui-border: var(--gold);
		--ui-bg-solid: var(--forest);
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









	.round-result { position: absolute; z-index: 5; inset: auto 0 var(--ui-bar-height); display: grid; justify-items: center; pointer-events: none; }
	.result-heading { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
	.result-board { max-width: min(94%, 50ch); margin: 0; padding: 4px 8px; color: var(--paper); background: var(--forest); border-radius: 0 0 6px 6px; text-align: center; font: 600 11px/1.25 system-ui, sans-serif; }
	.result-board:empty { display: none; }
	.result-board:focus-visible { outline: 2px solid var(--paper); outline-offset: -2px; }
	.round-result dl { box-sizing: border-box; display: grid; grid-template-columns: repeat(4, minmax(0, auto)); gap: clamp(6px, 2vw, 21px); max-width: calc(100% - 12px); margin: 0; padding: 6px clamp(8px, 2vw, 21px); border: 1px solid var(--gold); border-radius: 6px 6px 0 0; color: var(--paper); background: var(--forest); font: 650 clamp(11px, 1vw, 14px)/1.2 system-ui, sans-serif; }
	.receipt { box-sizing: border-box; max-width: calc(100% - 12px); display: grid; justify-items: stretch; width: fit-content; border: 1px solid var(--gold); border-radius: 7px; background: var(--forest); box-shadow: 0 3px 12px #080d0c80; }
	.result-verdict { margin: 0; padding: 4px 8px; border-bottom: 1px solid #c6a7685c; color: var(--paper); font: 750 .68rem/1.2 system-ui, sans-serif; text-align: center; text-transform: uppercase; letter-spacing: .11em; }
	.receipt[data-outcome='profit'] .result-verdict { color: var(--jade); }
	.receipt[data-outcome='profit'] dl > div:nth-child(3) dd { color: var(--jade); animation: result-rise .28s cubic-bezier(.2,.7,.25,1) both; }
	@keyframes result-rise { from { transform: translateY(3px); opacity: .7; } to { transform: none; opacity: 1; } }
	.round-result .receipt dl { border: 0; background: transparent; max-width: 100%; border-radius: 0; }
	.round-result .receipt .result-board { max-width: 100%; border-top: 1px solid #c6a76841; background: transparent; }
	.round-result dl > div:nth-child(2) dd, .round-result dl > div:nth-child(3) dd { font-weight: 800; font-size: 1.12em; }
	.feature-art { border-radius: 50%; background: radial-gradient(#422b62, #171120 72%); outline: 1px solid #b39463; outline-offset: 3px; }
	.controls :global(.spin.spinning .core) { animation: cast-impact .24s cubic-bezier(.2,.72,.24,1) both; }
	@keyframes cast-impact { from { scale: .77; opacity: .72; } 62% { scale: 1.08; } to { scale: 1; opacity: 1; } }
	@media (prefers-reduced-motion: reduce) { .controls :global(.spin.spinning .core), .receipt[data-outcome='profit'] dl > div:nth-child(3) dd { animation: none; } }
	.round-result dl > div { display: grid; justify-items: center; gap: 2px; min-width: 0; }
	.round-result dt { color: #ebd7a8; }
	.round-result dd { margin: 0; font-family: system-ui, sans-serif; overflow-wrap: anywhere; font-variant-numeric: tabular-nums; }
	.controls :global(.spin) { --ui-cast-label-size: clamp(11px, 1.2vw, 17px); --ui-cast-amount-size: clamp(11px, .9vw, 14px); }
	.controls :global(.right .spin) { border-radius: 50%; color: #fff1c7; filter: drop-shadow(0 4px 9px #080704c7); }
	.controls :global(.right .spin::before) { z-index: 0; clip-path: none; background: var(--cast-bezel) center / contain no-repeat; pointer-events: none; }
	.controls :global(.right .spin::after) { inset: 6%; border-radius: 50%; clip-path: none; }
	.controls :global(.right .spin:not(.bonus-spin)::after) { background: radial-gradient(ellipse at 38% 24%, #4a7055, #233b2d 55%, #111c18 84%); transition: filter .16s ease-out; }
	.controls :global(.right .spin:not(.bonus-spin):enabled:hover::after) { filter: brightness(1.23); }
	.controls :global(.right .spin:not(.bonus-spin):enabled:active::after) { filter: brightness(.82); }
	.controls :global(.right .spin:disabled) { opacity: 1; }
	.controls :global(.right .spin:not(.bonus-spin):disabled::after) { background: #28352d; }
	.controls :global(.right .spin:not(.bonus-spin) .ring) { border-color: #f1ce86; opacity: .55; }
	.controls :global(.right .spin.bonus-spin::after) { background: #372848; }
	.controls :global(.right .spin.bonus-spin) { color: var(--amethyst); }
	.controls :global(.bar button:focus-visible) { outline: 3px solid var(--paper); outline-offset: 3px; box-shadow: 0 0 0 3px var(--ink); }
	.controls :global(.values .label) { font-size: clamp(11px, 1.1vw, 15px); }
	.controls :global(.values .amount) { font: 750 clamp(14px, 1.38vw, 24px)/1.15 var(--ui-font); font-variant-numeric: tabular-nums; }
	.controls :global(.values) { bottom: max(8px, env(safe-area-inset-bottom)); padding: 5px 8px; border-radius: 5px; background: linear-gradient(#26271de9, #111812f8); border: 1px solid #c6a7688c; box-shadow: inset 0 0 0 2px #14130f; }
	.quiet .controls :global(.bar .tool:not(.turbo)::before), .quiet .controls :global(.bar .tool:not(.turbo)::after) { display: none; }
	.quiet .controls :global(.bar .feature .monogram) { width: 61%; height: 61%; }
	.spread .controls :global(.right) { right: auto; left: calc(var(--court-edge) + var(--support-width) - var(--hero) - 3px); }
	.spread .result-verdict { padding-block: 2px; }
	.spread .receipt dl { padding-block: 4px; }
	@media (orientation: landscape) {
		.round-result {
			--receipt-edge: max(8px, 2vw, env(safe-area-inset-left));
			inset: auto auto calc(var(--ui-bar-height) + 6px) var(--receipt-edge);
			width: clamp(0px, calc(var(--dock-left) - var(--receipt-edge) - 8px), 400px);
			justify-items: start;
			container-type: inline-size;
		}
		.quiet .round-result { bottom: max(10px, env(safe-area-inset-bottom)); }
		.round-result .receipt dl { border-radius: 6px; }
	}
	@container (max-width: 240px) {
		.round-result .receipt dl { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px; }
	}
	@media (orientation: portrait) {
		.round-result { top: calc(var(--board-bottom) + 6px); bottom: auto; }
		.quiet .round-result { inset: calc(var(--receipt-frame-bottom) + 6px) auto calc(var(--dock-bottom) + 6px) var(--dock-left); width: var(--dock-width); grid-template-rows: minmax(0, 1fr); }
		.quiet .round-result .receipt { display: flex; flex-direction: column; align-self: end; width: 100%; max-width: 100%; min-height: 0; max-height: 100%; }
		.quiet .receipt :is(.result-verdict, dl) { flex: none; }
		.quiet .receipt .result-board { min-height: 0; overflow: auto; overscroll-behavior: contain; pointer-events: auto; }
		.controls :global(.bar.portrait) { --utility: clamp(38px, 10vw, 44px); --hero: clamp(62px, 19.5vw, 89px); }
		.controls :global(.portrait .utility) { top: 50%; bottom: auto; transform: translateY(-50%); }
		.controls :global(.portrait .left-tools) { left: calc(100% + 4px); }
		.controls :global(.portrait .right-tools) { right: calc(100% + 4px); }
		.controls :global(.portrait .values .label) { white-space: normal; }
		.controls :global(.portrait .bet-value) { padding-inline: 5px; }
		.round-result .receipt { width: min(95%, 355px); }
		.round-result .receipt .result-board { padding-block: 2px; font-size: .67rem; }
		.round-result .receipt dl { padding-block: 4px; }
		.result-verdict { padding-block: 2px; }
		.controls :global(.values) { padding-inline: 5px; }

		.round-result dl { border-radius: 6px; }
		.result-visible :global(.retrigger-note) { visibility: hidden; }
		.quiet :global(.court-hud.portrait > .logo) { top: max(10px, 3%); }
	}

	@media (orientation: landscape) and (max-height: 460px) {
		.round-result dl { gap: 6px; padding-inline: 6px; }
		.result-board { text-align: start; }
	}
	.shell :global(.croak-help) { margin-left: auto; margin-right: 10px; padding: 6px 12px; font: inherit; font-size: 13px; font-weight: 700; color: #ffe8b2; background: #153a31; border: 1px solid #e2c072; border-radius: 6px; cursor: pointer; }
	.loading-art { position: absolute; inset: 0; z-index: 100; }
	.loading-art :global(.loading) { background: linear-gradient(#0b091352, #0c0915a0), var(--emission) center/cover, var(--plate) center/cover; background-blend-mode: normal, screen, normal; }
	.loading-art :global(.loading img) { width: min(720px, 86vw); }
	.row {
		display: flex;
		justify-content: space-between;
		align-items: center;
		gap: 16px;
		padding: 8px 0;
	}
	.link {
		width: 100%;
		background: none;
		border: 0;
		color: inherit;
		font: inherit;
		text-align: left;
		cursor: pointer;
	}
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
