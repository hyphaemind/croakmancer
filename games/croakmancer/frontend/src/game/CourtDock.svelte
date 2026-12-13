<script lang="ts">
	import { ValueDisplay } from 'studio-slot-ui';
	import Icon from './CourtIcon.svelte';
	import type { SlotController } from 'studio-slot-game';
	import { courtOf } from './court.svelte';
	import { aperture, asset } from './presentation';

	type Props = {
		controller: SlotController; castAmount: string; payout: string; running: boolean; payoutHighlighted: boolean;
		ante: boolean; feature: boolean; petition: boolean; blocked: boolean;
		onspin: () => void; onamount: () => void; onmenu: () => void; onbonus: () => void; onauto: () => void; onpetition: () => void;
	};
	const { controller: c, castAmount, payout, running, payoutHighlighted, ante, feature, petition, blocked, onspin, onamount, onmenu, onbonus, onauto, onpetition }: Props = $props();
	const t = (key: string, vars?: Record<string, string | number>) => c.i18n.t(key, vars);
	const court = courtOf(c.view);
	function payoutAnchor(node: HTMLElement) {
		court.anchors.payout = node;
		return { destroy() { if (court.anchors.payout === node) delete court.anchors.payout; } };
	}
	const boardConfig = c.config.game.board;
	const dock = $derived.by(() => {
		const layout = c.ui.layout;
		if (!layout) return null;
		const frame = aperture(layout, boardConfig.reels, court.rows || boardConfig.rows[0], c.view.scene === 'free').dock;
		if (!frame.stacked) return frame;
		const width = Math.max(frame.width, Math.min(424, layout.width - 12));
		const x = Math.max(6, Math.min(layout.width - width - 6, frame.x + (frame.width - width) / 2));
		return { ...frame, x, width };
	});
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
	<div class="bar dock" class:stacked={dock.stacked} class:narrow={dock.width < 275} class:tight={dock.width < (dock.stacked ? 335 : 720)} class:in-bonus={c.view.scene === 'free'} role="group" aria-label={t('castControls')}
		style:left={`${dock.x}px`} style:top={`${dock.top}px`} style:width={`${dock.width}px`} style:height={`${dock.height}px`}>
		<div class="ledger">
			<button type="button" class="tool info" aria-label={t('menu')} title={t('menu')} aria-haspopup="dialog" onclick={onmenu}><Icon name="menu" /></button>
			<div class="credits"><ValueDisplay label={t('fictionalBalance')} value={c.session?.balance ? c.money(c.session.balance.amount) : '-'} align="left" /></div>
			<div class="payout" use:payoutAnchor class:highlighted={payoutHighlighted}><ValueDisplay label={t(running ? 'payoutRunning' : 'payoutLast')} value={payout} align="left" /></div>
			<button class="tool audio" type="button" aria-label={t('sound')} title={t(c.ui.muted ? 'soundOff' : 'soundOn')} aria-pressed={!c.ui.muted}
				onclick={() => { c.toggleSound(); if (!c.ui.muted) c.sound.play('page_turn'); }}>
				<Icon name={c.ui.muted ? 'mute' : 'sound'} />
			</button>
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
			{#if petition}
				<button class="petition-toggle" type="button" aria-label={t('anteCard')} title={t('anteCard')} aria-pressed={ante} aria-haspopup="dialog" disabled={!canSet} onclick={onpetition}>
					<img src={asset('symbols/L4.png')} alt="" width="30" height="30" draggable="false" />
					<span>{t('dockPetition')}</span>
				</button>
			{/if}
			{#if (!jur?.disabledAutoplay && !ante) || !jur?.disabledTurbo}
				<div class="shortcuts">
					{#if !jur?.disabledAutoplay && !ante}
						<button class="tool auto" type="button" aria-label={autoLabel} title={autoLabel} aria-pressed={auto} disabled={blocked || (running && !auto)} onclick={onauto}><Icon name="auto" /></button>
					{/if}
					{#if !jur?.disabledTurbo}<button class="tool turbo" type="button" aria-label={t('turbo')} title={t('turbo')} aria-pressed={c.ui.turbo} disabled={blocked} onclick={() => c.toggleTurbo()}><Icon name="turbo" /></button>{/if}
				</div>
			{/if}
			{#if feature}
				<button class="feature" type="button" aria-haspopup="dialog" disabled={!canSet} onclick={onbonus}>
					<img src={asset('symbols/S.png')} alt="" draggable="false" />
					<span>{t('featureTitle')}</span>
				</button>
			{/if}
			<button class="spin cast" class:bonus-spin={free !== null} class:spinning={running || auto} type="button"
				aria-label={castLabel} aria-disabled={finishing || undefined}
				disabled={castDisabled} onclick={() => { if (!finishing) onspin(); }}>
				<span class="core" aria-hidden="true">
					{#if auto}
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
		container-type: inline-size;
		position: absolute;
		box-sizing: border-box;
		display: grid;
		grid-template-columns: minmax(0, .9fr) minmax(0, 1.5fr);
		gap: 8px;
		padding: 7px;
		border: 1px solid var(--trim);
		border-radius: 5px;
		background: var(--court-panel);
		box-shadow: inset 0 1px #e1ae7238, inset 0 -3px #0706088c, 0 5px 12px #070504b3;
		color: var(--paper);
		font: 600 14px/1.15 var(--ui-font-body);
	}
	.dock button { pointer-events: auto; cursor: pointer; }
	.dock button:disabled { cursor: default; }
	.tool:disabled, .feature:disabled, .petition-toggle:disabled { opacity: .5; }
	.dock button:focus-visible { outline: 2px solid #fff2d2; outline-offset: 2px; z-index: 1; }
	.in-bonus:not(.stacked) { grid-template-columns: minmax(0, 1fr) minmax(0, 1.05fr); }
	.in-bonus .steps { display: none; }
	.ledger, .station { display: flex; min-width: 0; gap: 7px; align-items: center; }
	.ledger { border-inline-end: 1px solid var(--rule); padding-inline-end: 5px; gap: 5px; }
	.credits, .payout { min-width: 0; flex: 1 1 0; }
	.payout { border-inline-start: 1px solid var(--rule); padding-inline-start: 9px; }
	.dock :global(.label) { font: 600 clamp(10px, .8vw, 12px)/1.2 var(--ui-font-body); letter-spacing: .08em; color: var(--court-label); }
	.dock :global(.amount) { font: 700 clamp(15px, 1.35vw, 22px)/1.12 var(--ui-font-body); font-variant-numeric: tabular-nums; color: var(--paper); }
	.dock:not(.stacked) .ledger :global(.amount) { font-size: clamp(15px, 2.1cqi, 22px); }
	.dock:not(.stacked) .credits { flex-grow: 1.1; }
	.dock:not(.stacked) .ledger :global(.label) { letter-spacing: .035em; font-size: clamp(10px, 1.35cqi, 12px); }
	.dock .bet-value :global(.label) { white-space: normal; line-height: 1.05; letter-spacing: .035em; }
	.payout.highlighted { border-inline-start-color: #62f0b26b; }
	.payout.highlighted :global(.amount) { color: var(--jade); animation: pay-flash 400ms ease-out; }
	@keyframes pay-flash { from { text-shadow: 0 0 12px #62f0b2b3; } to { text-shadow: none; } }
	.wager { display: flex; align-items: center; flex: 1 1 0; min-width: 0; align-self: stretch; }
	.bet-value { display: grid; align-items: center; min-width: 0; min-height: 44px; flex: 1 1 0; padding: 3px 5px; border: 0; border-radius: 4px; background: transparent; color: inherit; text-align: left; }
	.dock .bet-value:disabled { opacity: 1; }
	.steps, .shortcuts { display: grid; align-content: center; gap: 2px; }
	.steps { border-inline-start: 1px solid var(--rule); padding-inline-start: 2px; }
	.shortcuts { border-inline: 1px solid var(--rule); padding-inline: 4px; }
	.tool { position: relative; display: grid; place-items: center; width: var(--tool); height: var(--tool); padding: 0; color: #ddc199; background: #100e10a3; border: 1px solid #8a6a454f; border-radius: 4px; }
	.tool :global(svg) { width: 66%; height: 66%; }
	.tool.info { width: 40px; height: 42px; }
	.tool.info :global(svg) { width: 48%; height: 48%; }
	.tool[aria-pressed='true'] { background: #5a4028; color: #fff0bb; border-color: #c8a25f; }
	.feature, .cast, .petition-toggle { position: relative; display: grid; place-items: center; box-sizing: border-box; height: var(--command); border-radius: 5px; font-weight: 800; }
	.feature {
		grid-auto-flow: column;
		gap: 5px;
		flex: none;
		padding: 0 clamp(6px, .65vw, 13px);
		border: 1px solid #bd935b;
		background: linear-gradient(160deg, #54366d, #30203f 65%, #281a36);
		box-shadow: inset 0 1px #e1afff40, inset 0 -3px #180d21a6;
		color: #fae5ff;
		font: 900 clamp(.75rem, .58rem + .42vw, 1.05rem)/1 var(--ui-font-marquee);
		letter-spacing: .025em;
		text-transform: uppercase;
	}
	.feature img { width: clamp(18px, 2.1vw, 36px); aspect-ratio: 1; object-fit: contain; filter: drop-shadow(0 0 4px #ce8df985); }
	.feature span { font: inherit; }
	.petition-toggle {
		align-content: center;
		gap: 1px;
		flex: 0 0 clamp(60px, 7.2cqi, 68px);
		padding: 2px 3px 3px;
		color: #f6dfba;
		border: 1px solid #bf9359;
		background: linear-gradient(170deg, #422b44, #28192c 58%, #1d1221);
		box-shadow: inset 0 1px #f3d29b52, inset 0 -3px #12081499, inset 0 0 0 2px #7c582e59;
		font: 800 clamp(12px, 1.4cqi, 14px)/.95 var(--ui-font-marquee);
		letter-spacing: .02em;
		text-transform: uppercase;
		text-shadow: 0 1px 2px #0f0711cc;
		transition: filter 90ms ease-out, transform 90ms ease-out;
	}
	.petition-toggle span { font: inherit; white-space: nowrap; }
	.petition-toggle img { width: clamp(28px, 3.1cqi, 31px); height: auto; aspect-ratio: 1; object-fit: contain; filter: drop-shadow(0 1px 2px #0c060ec7); }
	.petition-toggle[aria-pressed='true'] {
		color: #dcffd0;
		border-color: #8ed07d;
		background: linear-gradient(170deg, #2d5945, #1f3c2f 58%, #162b22);
		box-shadow: inset 0 1px #b8ffbe52, inset 0 -3px #0c1c15a6, inset 0 0 0 2px #4c8c645e;
	}
	.petition-toggle:enabled:active { transform: translateY(1px); filter: brightness(.9); box-shadow: inset 0 3px 6px #0f0711b8; }
	.cast {
		min-width: 54px;
		flex: 0 1 clamp(73px, 7vw, 130px);
		padding: 0 5px;
		border: 1px solid #9b6e24;
		background: var(--court-cta);
		box-shadow: inset 0 1px #fff2ce, inset 0 -3px #a56c2b7d, 0 2px 8px #08050585;
		color: #181209;
		font: 900 clamp(1.3rem, .65rem + 1.35vw, 2.15rem)/.95 var(--ui-font-marquee);
		letter-spacing: .02em;
		text-transform: uppercase;
		transition: filter 90ms ease-out, transform 90ms ease-out;
	}
	.cast.spinning { filter: saturate(.72); }
	.cast:disabled { filter: saturate(.5) brightness(.82); }
	.cast:enabled:active { transform: translateY(2px); filter: brightness(.86); box-shadow: inset 0 4px 8px #6b340dba; }
	.cast.bonus-spin { background: linear-gradient(#53416d, #332041); color: #ffedff; border-color: #d0a1fa; box-shadow: inset 0 1px #d0a1fa6b; }
	.core { display: flex; justify-content: center; align-items: center; gap: 4px; font: inherit; font-variant-numeric: tabular-nums; }
	.core :global(svg) { width: 1em; height: 1em; }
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
	.stacked .cast { flex-basis: clamp(59px, 19cqi, 84px); }
	.stacked .bet-value { padding-inline: 2px; }
	.stacked .petition-toggle img { width: 25px; }
	@container (width < 720px) {
		.petition-toggle { flex-basis: 52px; padding: 2px 2px 3px; font-size: 12px; }
		.petition-toggle img { width: 26px; }
	}
	@container (width < 660px) {
		.dock:not(.stacked) .feature img { display: none; }
		.dock:not(.stacked) .station { gap: 4px; }
		.dock:not(.stacked) .bet-value { padding-inline: 2px; }
	}
	@container (width < 580px) {
		.dock:not(.stacked) .petition-toggle span { display: none; }
		.dock:not(.stacked) .petition-toggle { flex-basis: 44px; padding: 2px; }
		.dock:not(.stacked) .cast { flex-basis: 56px; font-size: 20px; }
		.dock:not(.stacked) .feature { padding-inline: 4px; font-size: 12px; }
		.dock:not(.stacked) .ledger { gap: 3px; padding-inline-end: 2px; }
		.dock:not(.stacked) .payout { padding-inline-start: 4px; }
		.dock:not(.stacked) .tool.info { width: 32px; }
		.dock:not(.stacked) .ledger :global(.amount) { font-size: 14px; }
	}
	@container (width < 360px) {
		.stacked .feature img { display: none; }
		.stacked .petition-toggle { flex-basis: 49px; padding: 2px; font-size: 11px; }
		.stacked .feature { padding-inline: 4px; }
	}
	.stacked :global(.label) { font-size: 10px; }
	.stacked :global(.amount) { font-size: clamp(.88rem, 3.8vw, 1.08rem); }
	.in-bonus.narrow .payout { flex: 1 1 0; }
	.in-bonus.narrow .tool.info { width: 32px; }
	.in-bonus.narrow :global(.amount) { font-size: .875rem; }
	.narrow .feature img { display: none; }
	.narrow .bet-value { padding-inline: 2px; }
	.narrow .cast { min-width: 46px; }
	@media (hover: hover) { .tool:enabled:hover, .bet-value:enabled:hover { background: #73563765; } .feature:enabled:hover, .cast:enabled:hover, .petition-toggle:enabled:hover { filter: brightness(1.13); } }
	@media (prefers-reduced-motion: reduce) { .cast, .petition-toggle { transition: none; } .cast:enabled:active, .petition-toggle:enabled:active { transform: none; } .payout.highlighted :global(.amount) { animation: none; } }
	.dock { border-color: #cc9f56; background: linear-gradient(175deg, #302739, #171521 58%, #211c2b); box-shadow: inset 0 0 0 2px #100d13, inset 0 0 0 3px #87583563, 0 5px 12px #070504b3; }
	.dock .audio { width: 36px; height: 38px; flex: none; color: #ccbca6; }
	.dock .audio[aria-pressed='true'] { background: #18352e; border-color: #428168; color: #94f1c2; }
	.stacked .audio { height: 34px; }
	.tight .audio { display: none; }
	.tool.info { flex: none; background: linear-gradient(#46344a,#221e29); border-color: #95704b; }
	.tool.info :global(svg) { width: 58%; height: 58%; }
	.feature { background: linear-gradient(#904ab2, #532d70 60%, #391c4b); border-color: #e5aeff; box-shadow: inset 0 1px #ffc4ff7d, inset 0 -3px #24093677; }
	.cast, .feature, .petition-toggle { overflow: hidden; }
	.cast:not(.bonus-spin) { border-color: #ffdf8c; box-shadow: inset 0 -3px #9f570b88, inset 0 0 0 2px #9a651575, 0 0 14px #ffb52e33; }
	.casting-mark { letter-spacing: .04em; }
	@media (prefers-reduced-motion: no-preference) {
		.casting-mark { animation: breathing .65s ease-in-out infinite alternate; }
		.cast.spinning:not(.bonus-spin) { animation: stamp-press .19s ease-out both; }
		.cast.spinning::after { content: ''; position: absolute; inset: 0; background: linear-gradient(110deg, transparent 25%, #fff9c687, transparent 75%); animation: cast-light .32s ease-out both; pointer-events: none; }
	}
	@keyframes breathing { to { opacity: .45; } }
	@keyframes stamp-press { 0%, 30% { transform: translateY(2px); box-shadow: inset 0 3px 8px #6b340dba; } }
	@keyframes cast-light { from { transform: translateX(-100%); } to { transform: translateX(100%); } }
</style>
