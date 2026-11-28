<script lang="ts">
	import { onDestroy, onMount } from 'svelte';
	import {
		AutoplayDialog,
		BetSelector,
		ConfirmDialog,
		ControlBar,
		Dialog,
		InfoPanel,
		LoadingScreen,
		MessageDialog,
		ReplayBar,
		Toast,
	} from 'studio-slot-ui';
	import 'studio-slot-ui/tokens.css';
	import type { SlotController } from './controller.svelte';
	import { buildInfo } from './info';

	type Props = { controller: SlotController; production: boolean; featureMode?: string; base?: string };
	const { controller, production, featureMode = 'bonus', base = './' }: Props = $props();

	let host: HTMLDivElement;
	let dialog = $state<null | 'bet' | 'autoplay' | 'feature' | 'info' | 'settings'>(null);
	const c = controller;
	const t = (k: string, v?: Record<string, string | number>) => (c.i18n ? c.i18n.t(k, v) : k);

	const session = $derived(c.session);
	const busy = $derived(!session || session.status !== 'ready');
	const jur = $derived(session?.jurisdiction);
	const layout = $derived(c.ui.layout);
	const hasFeature = $derived(Boolean(c.config.game.betModes[featureMode]) && !jur?.disabledBuyFeature);
	const featureCost = $derived(session ? c.totalCost(featureMode) : 0);
	const info = $derived(session || c.replay ? buildInfo(c.config, t, c.money, c.betAmount || 1_000_000, (m) => c.modeCost(m), base) : null);

	function onSpin() {
		if (c.ui.autoplayRemaining > 0) {
			c.stopAutoplay();
			return;
		}
		void c.spin('base');
	}
	function onFeature() {
		// Any mode costing more than 2x the base bet must be confirmed (front-end communication guidelines).
		if (c.modeCost(featureMode) > 2) dialog = 'feature';
		else void c.spin(featureMode);
	}
	function onKey(e: KeyboardEvent) {
		if (e.code !== 'Space' || dialog || c.ui.phase !== 'ready' || c.replay) return;
		if (jur?.disabledSpacebar || e.defaultPrevented || (e.target instanceof Element && e.target.closest('button, input, select, textarea, a[href], [contenteditable]'))) return;
		e.preventDefault();
		if (!e.repeat) onSpin();
	}
	async function fullscreen() {
		if (document.fullscreenElement) await document.exitFullscreen();
		else await document.documentElement.requestFullscreen?.();
	}

	onMount(() => {
		void c.mount(host);
		window.addEventListener('keydown', onKey);
	});
	onDestroy(() => {
		window.removeEventListener('keydown', onKey);
		c.destroy();
	});
</script>

<div class="studio-ui shell" style="--ui-bar-height:{layout?.uiBarHeight ?? 96}px;--ui-gutter:{layout ? layout.board.x : 96}px">
	<div class="canvas" bind:this={host}></div>

	{#if c.view.freeSpins && (c.replay || c.view.multiplier > 1)}
		<div class="hud" aria-live="polite">
			{#if c.replay}<span>{t('freeSpinsHud', { current: c.view.freeSpins.current, total: c.view.freeSpins.total })}</span>{/if}
			{#if c.view.multiplier > 1}<strong>x{c.view.multiplier}</strong>{/if}
		</div>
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
		<ControlBar
			labels={{
				balance: t('balance'), bet: t('bet'), win: t('win'), spin: t('spin'), stop: t('stop'), menu: t('menu'), info: t('info'),
				sound: t('sound'), turbo: t('turbo'), autoplay: t('autoplay'), increase: t('increase'), decrease: t('decrease'),
				feature: t('featureTitle'), fullscreen: t('fullscreen'),
			}}
			balance={session.balance ? c.money(session.balance.amount) : '-'}
			bet={c.money(c.betAmount)}
			win={c.money(c.view.win)}
			winHighlight={c.view.win > (c.view.roundBet ?? Infinity)}
			spinState={session.status === 'ready' ? 'idle' : session.status === 'error' ? 'disabled' : 'spinning'}
			autoplayRemaining={c.ui.autoplayRemaining}
			canChangeBet={!busy && c.ui.autoplayRemaining === 0}
			muted={c.ui.muted}
			turbo={c.ui.turbo}
			showTurbo={!jur?.disabledTurbo}
			showAutoplay={!jur?.disabledAutoplay}
			showFeature={hasFeature && !c.view.freeSpins}
			freeSpins={c.view.freeSpins ? { remaining: Math.max(0, c.view.freeSpins.total - c.view.freeSpins.current), label: t('spinsLeft') } : undefined}
			showFullscreen={!jur?.disabledFullscreen}
			featureLabel={t('featureTitle')}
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
			onfeature={onFeature}
			onfullscreen={fullscreen}
		/>
		<BetSelector open={dialog === 'bet'} title={t('selectBet')} closeLabel={t('close')} levels={c.betLevels} selected={session.betLevelIndex} format={c.money} onselect={(i) => c.setBetLevel(i)} onclose={() => (dialog = null)} />
		<AutoplayDialog open={dialog === 'autoplay'} title={t('autoplayTitle')} message={t('autoplayMessage')} confirmLabel={t('autoplayStart')} cancelLabel={t('cancel')} oncancel={() => (dialog = null)} onconfirm={(n) => { dialog = null; void c.autoplay(n); }} />
		<ConfirmDialog
			open={dialog === 'feature'}
			title={t('featureTitle')}
			message={t('featureMessage', { mode: c.config.game.betModes[featureMode]?.label ?? featureMode, cost: c.money(featureCost), multiplier: c.modeCost(featureMode) })}
			confirmLabel={t('featureConfirm', { cost: c.money(featureCost) })}
			cancelLabel={t('cancel')}
			oncancel={() => (dialog = null)}
			onconfirm={() => { dialog = null; void c.spin(featureMode); }}
		/>
		<Dialog title={t('settingsTitle')} open={dialog === 'settings'} onclose={() => (dialog = null)} closeLabel={t('close')}>
			<label class="row"><span>{c.ui.muted ? t('soundOff') : t('soundOn')}</span><input type="checkbox" checked={!c.ui.muted} onchange={() => c.toggleSound()} /></label>
			{#if !jur?.disabledTurbo}<label class="row"><span>{t('turbo')}</span><input type="checkbox" checked={c.ui.turbo} onchange={() => c.toggleTurbo()} /></label>{/if}
			{#if !jur?.disabledFullscreen}<button class="row link" onclick={fullscreen}>{t('fullscreen')}</button>{/if}
			<label class="row"><span>{t('musicVolume')}</span><input type="range" min="0" max="1" step="0.05" value={c.sound?.settings.musicVolume ?? 0.6} oninput={(e) => c.sound.setVolume('music', Number((e.target as HTMLInputElement).value))} /></label>
			<label class="row"><span>{t('effectsVolume')}</span><input type="range" min="0" max="1" step="0.05" value={c.sound?.settings.sfxVolume ?? 0.9} oninput={(e) => c.sound.setVolume('sfx', Number((e.target as HTMLInputElement).value))} /></label>
		</Dialog>
		<MessageDialog open={session.status === 'error' && session.error?.kind === 'settle_failed'} title={t('error_settle_failed')} message={t('settleErrorMessage')} actionLabel={t('retry')} onaction={() => c.retrySettle()} />
	{/if}

	{#if info}<InfoPanel open={dialog === 'info'} content={info} onclose={() => (dialog = null)} />{/if}
	<Toast message={c.view.message} />

	{#if c.ui.phase === 'loading'}
		<LoadingScreen progress={c.ui.progress} title={c.config.game.title} label={t('loading')} logo={c.config.assets.logo ? `${base}${c.config.assets.logo.replace(/^\.?\//, '')}` : undefined} />
	{/if}
	{#if c.ui.fatal}
		<MessageDialog open title={c.ui.fatal.title} message={c.ui.fatal.message} />
	{/if}
	{#if !production && c.ui.usesPlaceholders}
		<div class="dev">{t('devBuild')}</div>
	{/if}
</div>

<style>
	.shell {
		position: fixed;
		inset: 0;
		overflow: hidden;
		background: #000;
		color: var(--ui-text);
		touch-action: manipulation;
		user-select: none;
	}
	.canvas {
		position: absolute;
		inset: 0;
	}
	.hud {
		position: absolute;
		top: 10px;
		left: 50%;
		transform: translateX(-50%);
		display: flex;
		gap: 12px;
		align-items: center;
		padding: 8px 18px;
		border-radius: 999px;
		background: var(--ui-bg);
		border: 1px solid var(--ui-accent);
		font-weight: 700;
		letter-spacing: 0.06em;
		text-transform: uppercase;
		box-shadow: var(--ui-glow);
	}
	.hud strong {
		color: var(--ui-accent);
		font-size: 20px;
	}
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
		padding: 4px 8px;
		font-size: 11px;
		background: #b91c1c;
		color: #fff;
		border-radius: 6px;
		z-index: 200;
	}
</style>
