<script lang="ts">
	import { Icon, SpinButton, ValueDisplay } from 'studio-slot-ui';
	import type { SlotController } from 'studio-slot-game';
	import { asset } from './presentation';

	type Props = {
		controller: SlotController; castAmount: string; payout: string; running: boolean; profit: boolean;
		ante: boolean; feature: boolean; blocked: boolean;
		onspin: () => void; onamount: () => void; oninfo: () => void; onbonus: () => void; onauto: () => void;
	};
	const { controller: c, castAmount, payout, running, profit, ante, feature, blocked, onspin, onamount, oninfo, onbonus, onauto }: Props = $props();
	const t = (key: string, vars?: Record<string, string | number>) => c.i18n.t(key, vars);
	const jur = $derived(c.session?.jurisdiction);
	const auto = $derived(c.ui.autoplayRemaining > 0);
	const canSet = $derived(!blocked && !running && !auto);
	const current = $derived(c.session?.betLevelIndex ?? 0);
	const free = $derived(c.view.freeSpins ? { remaining: Math.max(0, c.view.freeSpins.total - c.view.freeSpins.current), label: t('spinsLeft') } : undefined);
	const autoLabel = $derived(t(auto ? 'stopScheduling' : 'autoplay'));
</script>

<div class="bar dock" role="group" aria-label={t('castControls')}>
	{#if feature}
		<button class="feature" type="button" aria-label={t(ante ? 'anteActive' : 'featureTitle')} aria-haspopup="dialog" disabled={!canSet} onclick={onbonus}>
			<img src={asset('symbols/S.png')} alt="" draggable="false" />
			<span>{t(ante ? 'dockPetition' : 'dockBonus')}</span>
		</button>
	{/if}
	<div class="ledger">
		<button type="button" class="tool info" aria-label={t('info')} title={t('info')} aria-haspopup="dialog" onclick={oninfo}><Icon name="menu" /></button>
		<div class="credits"><ValueDisplay label={t('fictionalBalance')} value={c.session?.balance ? c.money(c.session.balance.amount) : '-'} align="left" /></div>
		<div class="payout" class:profit><ValueDisplay label={t(running ? 'payoutRunning' : 'payoutLast')} value={payout} align="right" /></div>
	</div>
	<div class="station">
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
		<div class="cast">
			<SpinButton label={t('spin')} stopLabel={t(auto ? 'stopScheduling' : 'stopReels')} finishingLabel={t('casting')} canStopReels={c.ui.reelsMoving}
				idleLabel={t('castWithAmount', { amount: castAmount })} state={blocked ? 'disabled' : running || auto ? 'spinning' : 'idle'}
				autoplayRemaining={c.ui.autoplayRemaining} freeSpins={free} {onspin} onstop={auto || !jur?.disabledSlamstop ? onspin : undefined} />
		</div>
		{#if (!jur?.disabledAutoplay && !ante) || !jur?.disabledTurbo}
			<div class="shortcuts">
				{#if !jur?.disabledAutoplay && !ante}
					<button class="tool auto" type="button" aria-label={autoLabel} title={autoLabel} aria-pressed={auto} disabled={blocked || (running && !auto)} onclick={onauto}><Icon name="auto" /><span class="auto-pip" aria-hidden="true"></span></button>
				{/if}
				{#if !jur?.disabledTurbo}<button class="tool turbo" type="button" aria-label={t('turbo')} title={t('turbo')} aria-pressed={c.ui.turbo} disabled={blocked} onclick={() => c.toggleTurbo()}><Icon name="turbo" /></button>{/if}
			</div>
		{/if}
	</div>
</div>

<style>
	.dock { --medal: clamp(66px, 7.1dvh, 91px); --command: clamp(38px, 4.2dvh, 46px); position: absolute; bottom: max(7px, env(safe-area-inset-bottom)); left: 50%; translate: -50%; display: grid; width: min(970px, calc(100% - 24px)); grid-template-columns: minmax(220px, 1.3fr) minmax(270px, 1fr); align-items: end; gap: 7px; color: #f7e6bf; }
	.dock:has(.feature) { grid-template-columns: var(--medal) minmax(220px, 1.3fr) minmax(270px, 1fr); }
	.dock button { color: inherit; pointer-events: auto; cursor: pointer; font-family: inherit; }
	.dock button:disabled { opacity: .48; cursor: default; }
	.ledger, .station { box-sizing: border-box; height: calc(var(--command) * 2 + 2px); min-width: 0; display: flex; align-items: center; background: linear-gradient(140deg, #332c24, #191c18 59%, #111513); border: 1px solid #a98751; border-radius: 9px; box-shadow: inset 0 0 0 3px #0b0e0c, 0 5px 16px #050503a8; }
	.ledger { gap: clamp(4px, 1vw, 15px); padding: 2px 14px 2px 6px; }
	.credits, .payout { min-width: 0; flex: 1 1 0; }
	.payout { border-inline-start: 1px solid #80663b7d; padding-inline-start: 8px; }
	.profit { color: #ccf3bd; }
	.dock :global(.label) { font: 700 clamp(.57rem, .24rem + .6vw, .75rem)/1.2 var(--ui-font); letter-spacing: .08em; color: #d7b980; }
	.dock :global(.amount) { font: 750 clamp(.78rem, .6rem + .82vw, 1.32rem)/1.15 var(--ui-font); font-variant-numeric: tabular-nums; }
	.station { position: relative; padding: 0 5px 0 9px; }
	.bet-value { display: grid; place-items: center start; flex: 1 1 auto; min-width: 0; min-height: 44px; padding: 3px 6px; border: 0; background: none; text-align: left; }
	.bet-value :global(.value) { max-width: 100%; }
	.steps, .shortcuts { display: grid; align-content: center; }
	.steps { border-inline-start: 1px solid #80663b65; }
	.shortcuts { border-inline-start: 1px solid #80663b65; margin-left: 3px; }
	.tool { position: relative; display: grid; place-items: center; width: var(--command); height: var(--command); padding: 0; background: transparent; border: 0; border-radius: 5px; }
	.tool :global(svg) { width: 50%; height: 50%; }
	.tool.info { background: #121713; border: 1px solid #86704a; border-radius: 50%; }
	.tool[aria-pressed='true'] { background: #65502d; color: #fff0bb; box-shadow: inset 0 0 0 1px #c8a25f; }
	.auto-pip { position: absolute; width: 0; height: 0; margin: 0 1px 0 0; border-left: 5px solid currentColor; border-block: 3px solid transparent; }
	.cast { position: relative; display: grid; place-items: center; width: var(--medal); height: var(--medal); flex: 0 0 var(--medal); z-index: 1; }
	.cast :global(.spin) { --s: var(--medal) !important; pointer-events: auto; color: #fff0c2; border: 1px solid #ddba76; border-radius: 50%; background: var(--cast-bezel) center/100% no-repeat, radial-gradient(ellipse at 36% 22%, #5d8465, #2c4634 58%, #08110c 89%); box-shadow: 0 0 0 3px #0d100e, 0 4px 13px #020302d9; }
	.cast :global(.spin.bonus-spin) { color: #f4deff; background: var(--cast-bezel) center/100% no-repeat, radial-gradient(#795b8a, #261831 70%); }
	.cast :global(.core) { inset: 16%; }
	.cast :global(.free-count) { font-size: clamp(18px, 4dvh, 32px); }
	.cast :global(.free small) { font-size: 8px; }
	.cast :global(.ring) { inset: 9%; }
	.feature { display: grid; align-content: center; justify-items: center; width: var(--medal); height: var(--medal); align-self: center; padding: 2px; border: 1px solid #d0a96d; border-radius: 50%; background: radial-gradient(ellipse at 40% 25%, #603681, #261a36 72%); box-shadow: inset 0 0 0 3px #18111c, 0 0 0 2px #161015, 0 3px 11px #000a; }
	.feature img { width: 54%; aspect-ratio: 1; object-fit: contain; }
	.feature span { padding: 0 2px 2px; font: 750 clamp(.49rem, 1.2dvh, .72rem)/1.05 var(--ui-font); }
	@media (hover: hover) { .tool:not(:disabled):hover, .bet-value:not(:disabled):hover { background-color: #80683c52; } .feature:not(:disabled):hover { filter: brightness(1.22); } }
	@media (max-width: 620px) and (orientation: portrait) {
		.dock { --medal: 60px; --command: 39px; width: min(480px, calc(100% - 16px)); gap: 5px; }
		.dock, .dock:has(.feature) { grid-template-columns: auto minmax(0, 1fr); }
		.feature { width: 48px; height: 48px; }
		.ledger { height: 47px; grid-column: 1/-1; padding-right: 8px; }
		.dock:has(.feature) .ledger { grid-column: 2; }
		.station { grid-column: 1/-1; height: 80px; }
		.dock :global(.amount) { font-size: clamp(.79rem, 3.75vw, 1.04rem); }
		.tool.info { width: 38px; height: 38px; }
		.payout { flex: 0 1 auto; }
	}
	@media (orientation: landscape) and (max-height: 600px) {
		.dock { --medal: 56px; --command: 27px; width: min(740px, calc(100% - 18px)); }
		.dock { grid-template-columns: 1fr 1fr; }
		.dock:has(.feature) { grid-template-columns: var(--medal) 1fr 1fr; }
		.tool :global(svg) { width: 61%; height: 61%; }
	}
	@media (prefers-reduced-motion: reduce) { .cast :global(.spin), .cast :global(.spin .ring) { animation: none; transition: none; } }
</style>
