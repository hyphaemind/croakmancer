<script lang="ts">
	import { Icon, ValueDisplay } from 'studio-slot-ui';
	import type { SlotController } from 'studio-slot-game';
	import { courtOf } from './court.svelte';
	import { aperture, asset } from './presentation';

	type Props = {
		controller: SlotController; castAmount: string; payout: string; running: boolean; profit: boolean;
		ante: boolean; feature: boolean; blocked: boolean;
		onspin: () => void; onamount: () => void; oninfo: () => void; onbonus: () => void; onauto: () => void;
	};
	const { controller: c, castAmount, payout, running, profit, ante, feature, blocked, onspin, onamount, oninfo, onbonus, onauto }: Props = $props();
	const t = (key: string, vars?: Record<string, string | number>) => c.i18n.t(key, vars);
	const court = courtOf(c.view);
	const boardConfig = c.config.game.board;
	const dock = $derived(c.ui.layout ? aperture(c.ui.layout, boardConfig.reels, court.rows || boardConfig.rows[0], c.view.scene === 'free').dock : null);
	const jur = $derived(c.session?.jurisdiction);
	const auto = $derived(c.ui.autoplayRemaining > 0);
	const canSet = $derived(!blocked && !running && !auto);
	const current = $derived(c.session?.betLevelIndex ?? 0);
	const free = $derived(c.view.freeSpins ? Math.max(0, c.view.freeSpins.total - c.view.freeSpins.current) : null);
	const autoLabel = $derived(t(auto ? 'stopScheduling' : 'autoplay'));
	const finishing = $derived(running && !auto && !c.ui.reelsMoving);
	const castLabel = $derived(auto ? autoLabel : running ? t(finishing ? 'casting' : 'stopReels') : t('castWithAmount', { amount: castAmount }));
	const castDisabled = $derived(blocked || (running && !auto && Boolean(jur?.disabledSlamstop)));
</script>

{#if dock}
	<div class="bar dock" class:stacked={dock.stacked} class:narrow={dock.width < 275} class:in-bonus={c.view.scene === 'free'} role="group" aria-label={t('castControls')}
		style:left={`${dock.x}px`} style:top={`${dock.top}px`} style:width={`${dock.width}px`} style:height={`${dock.height}px`}>
		<div class="ledger">
			<button type="button" class="tool info" aria-label={t('info')} title={t('info')} aria-haspopup="dialog" onclick={oninfo}><Icon name="menu" /></button>
			<div class="credits"><ValueDisplay label={t('fictionalBalance')} value={c.session?.balance ? c.money(c.session.balance.amount) : '-'} align="left" /></div>
			<div class="payout" class:profit><ValueDisplay label={t(running ? 'payoutRunning' : 'payoutLast')} value={payout} align="left" /></div>
		</div>
		<div class="station">
			<div class="wager">
				<button class="bet-value" type="button" aria-label={`${t(ante ? 'anteCastCost' : 'castAmount')}: ${castAmount}`} aria-haspopup="dialog" disabled={!canSet} onclick={onamount}>
					<ValueDisplay label={t(ante ? 'anteCastCost' : 'castAmount')} value={castAmount} align="left" />
				</button>
				<div class="steps">
					{#each [1, -1] as direction (direction)}
						{@const label = t(direction === 1 ? 'increase' : 'decrease')}
						<button class="tool" data-step={direction} type="button" title={label} aria-label={label} disabled={!canSet || (direction === 1 ? current >= c.betLevels.length - 1 : current <= 0)} onclick={() => c.stepBet(direction === 1 ? 1 : -1)}>
							<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d={direction === 1 ? 'm5 15 7-7 7 7' : 'm5 9 7 7 7-7'} /></svg>
						</button>
					{/each}
				</div>
			</div>
			{#if (!jur?.disabledAutoplay && !ante) || !jur?.disabledTurbo}
				<div class="shortcuts">
					{#if !jur?.disabledAutoplay && !ante}
						<button class="tool auto" type="button" aria-label={autoLabel} title={autoLabel} aria-pressed={auto} disabled={blocked || (running && !auto)} onclick={onauto}><Icon name="auto" /><span class="auto-pip" aria-hidden="true"></span></button>
					{/if}
					{#if !jur?.disabledTurbo}<button class="tool turbo" type="button" aria-label={t('turbo')} title={t('turbo')} aria-pressed={c.ui.turbo} disabled={blocked} onclick={() => c.toggleTurbo()}><Icon name="turbo" /></button>{/if}
				</div>
			{/if}
			{#if feature}
				<button class="feature" class:petition={ante} type="button" title={ante ? t('anteActive') : undefined} aria-haspopup="dialog" disabled={!canSet} onclick={onbonus}>
					<img src={asset('symbols/S.png')} alt="" draggable="false" />
					<span>{t('featureTitle')}</span>
				</button>
			{/if}
			<button class="spin cast" class:bonus-spin={free !== null} class:spinning={running || auto} type="button"
				aria-label={free === null ? castLabel : `${castLabel}: ${free} ${t('spinsLeft')}`} aria-disabled={finishing || undefined}
				disabled={castDisabled} onclick={() => { if (!finishing) onspin(); }}>
				<span class="core" aria-hidden="true">
					{#if free !== null}
						<strong>{free}</strong><small>{t('spinsLeft')}</small>
					{:else if auto}
						<Icon name="stop" /><span>{c.ui.autoplayRemaining}</span>
					{:else if finishing}
						<span class="casting-mark">···</span>
					{:else if running}
						<Icon name="stop" />
					{:else}
						{t('spin')}
					{/if}
				</span>
			</button>
		</div>
	</div>
{/if}

<style>
	.dock {
		--tool: 29px;
		--trim: #9f7949;
		--rule: #7758389e;
		--command: min(59px, 100%);
		position: absolute;
		box-sizing: border-box;
		display: grid;
		grid-template-columns: minmax(0, .9fr) minmax(0, 1.5fr);
		gap: 8px;
		padding: 7px;
		border: 1px solid var(--trim);
		border-radius: 5px;
		background: linear-gradient(180deg, #352b24, #221e20 44%, #1c191b);
		box-shadow: inset 0 1px #e1ae7238, inset 0 -3px #0706088c, 0 5px 12px #070504b3;
		color: #f9e7c9;
		font: 600 14px/1.15 system-ui, sans-serif;
	}
	.dock button { pointer-events: auto; cursor: pointer; font-family: inherit; }
	.dock button:disabled { cursor: default; }
	.tool:disabled, .feature:disabled { opacity: .5; }
	.dock button:focus-visible { outline: 2px solid #fff2d2; outline-offset: 2px; z-index: 1; }
	.in-bonus:not(.stacked) { grid-template-columns: minmax(0, 1fr) minmax(0, 1.05fr); }
	.in-bonus .steps { display: none; }
	.ledger, .station { display: flex; min-width: 0; gap: 7px; align-items: center; }
	.ledger { border-inline-end: 1px solid var(--rule); padding-inline-end: 8px; }
	.credits, .payout { min-width: 0; flex: 1 1 0; }
	.payout { border-inline-start: 1px solid var(--rule); padding-inline-start: 9px; }
	.dock :global(.label) { font: 700 clamp(.56rem, .35rem + .26vw, .7rem)/1.2 system-ui, sans-serif; letter-spacing: .055em; color: #d7b993; }
	.dock :global(.amount) { font: 750 clamp(.86rem, .54rem + .62vw, 1.3rem)/1.12 system-ui, sans-serif; font-variant-numeric: tabular-nums; color: #ffe6b3; }
	.payout.profit :global(.amount) { color: #ffe8a1; text-shadow: 0 0 12px #f1b75c77; }
	.wager { display: flex; align-items: center; flex: 1 1 0; min-width: 0; align-self: stretch; }
	.bet-value { display: grid; align-items: center; min-width: 0; min-height: 44px; flex: 1 1 0; padding: 3px 5px; border: 0; border-radius: 4px; background: transparent; color: inherit; text-align: left; }
	.steps, .shortcuts { display: grid; align-content: center; gap: 2px; }
	.steps { border-inline-start: 1px solid var(--rule); padding-inline-start: 2px; }
	.shortcuts { border-inline: 1px solid var(--rule); padding-inline: 4px; }
	.tool { position: relative; display: grid; place-items: center; width: var(--tool); height: var(--tool); padding: 0; color: #ddc199; background: #100e10a3; border: 1px solid #8a6a454f; border-radius: 4px; }
	.tool :global(svg) { width: 66%; height: 66%; }
	.tool.info { width: 40px; height: 42px; }
	.tool.info :global(svg) { width: 48%; height: 48%; }
	.tool[aria-pressed='true'] { background: #5a4028; color: #fff0bb; border-color: #c8a25f; }
	.auto-pip { position: absolute; width: 0; height: 0; margin-inline-end: 1px; border-left: 4px solid currentColor; border-block: 2px solid transparent; }
	.feature, .cast { position: relative; display: grid; place-items: center; box-sizing: border-box; height: var(--command); border-radius: 5px; font-weight: 800; }
	.feature {
		grid-auto-flow: column;
		gap: 5px;
		flex: none;
		padding: 0 clamp(6px, .65vw, 13px);
		border: 1px solid #bd935b;
		background: linear-gradient(160deg, #54366d, #30203f 65%, #281a36);
		box-shadow: inset 0 1px #e1afff40, inset 0 -3px #180d21a6;
		color: #fae5ff;
		font-size: clamp(.68rem, .48rem + .35vw, .89rem);
	}
	.feature img { width: clamp(18px, 2.1vw, 36px); aspect-ratio: 1; object-fit: contain; filter: drop-shadow(0 0 4px #ce8df985); }
	.feature.petition::before { content: ''; position: absolute; top: 4px; right: 4px; width: 5px; height: 5px; border-radius: 50%; background: #e9ceff; box-shadow: 0 0 7px #dab5ff; }
	.cast {
		min-width: 54px;
		flex: 0 1 clamp(73px, 7vw, 130px);
		padding: 0 5px;
		border: 1px solid #ffe3a6;
		background: linear-gradient(160deg, #ffe3a0, #e8ba68 65%, #be8841);
		box-shadow: inset 0 1px #fff2ce, inset 0 -3px #a56c2b7d, 0 2px 8px #08050585;
		color: #2a150b;
		font-size: clamp(.88rem, .54rem + .7vw, 1.35rem);
		transition: filter .15s, transform .15s;
	}
	.cast.spinning { filter: saturate(.72); }
	.cast:disabled { filter: saturate(.5) brightness(.82); }
	.cast:enabled:active { transform: translateY(1px); filter: brightness(.88); }
	.cast.bonus-spin { background: linear-gradient(#53416d, #332041); color: #ffedff; border-color: #d0a1fa; box-shadow: inset 0 1px #d0a1fa6b; }
	.core { display: flex; justify-content: center; align-items: center; gap: 4px; font-variant-numeric: tabular-nums; }
	.core :global(svg) { width: 1em; height: 1em; }
	.bonus-spin .core { flex-direction: column; gap: 1px; }
	.core strong { font-size: 1.15em; line-height: 1; }
	.core small { font-size: .59rem; line-height: 1; }
	.casting-mark { line-height: .75; letter-spacing: .12em; }
	.stacked {
		--tool: 24px;
		--command: 100%;
		grid-template-columns: minmax(0, 1fr);
		grid-template-rows: minmax(0, 1fr) minmax(0, 1.22fr);
		gap: 5px;
		padding: 4px 5px 5px;
	}
	.stacked .ledger { border-inline-end: 0; border-bottom: 1px solid var(--rule); padding-inline-end: 0; }
	.stacked .payout { flex: 0 1 46%; }
	.stacked .ledger, .stacked .station { gap: 4px; }
	.stacked .tool.info { width: 36px; height: 33px; }
	.stacked .shortcuts { padding-inline: 2px; }
	.stacked .feature { gap: 3px; padding-inline: 6px; }
	.stacked .cast { flex-basis: clamp(59px, 19vw, 84px); }
	.stacked :global(.label) { font-size: .56rem; }
	.stacked :global(.amount) { font-size: clamp(.88rem, 3.8vw, 1.08rem); }
	.in-bonus.narrow .payout { flex: 1 1 0; }
	.in-bonus.narrow .tool.info { width: 32px; }
	.in-bonus.narrow :global(.amount) { font-size: .875rem; }
	.narrow .feature img { display: none; }
	.narrow .bet-value { padding-inline: 2px; }
	.narrow .cast { min-width: 46px; }
	@media (hover: hover) { .tool:enabled:hover, .bet-value:enabled:hover { background: #73563765; } .feature:enabled:hover, .cast:enabled:hover { filter: brightness(1.13); } }
	@media (prefers-reduced-motion: reduce) { .cast { transition: none; } .cast:enabled:active { transform: none; } }
</style>
