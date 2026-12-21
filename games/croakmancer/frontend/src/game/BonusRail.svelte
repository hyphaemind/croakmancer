<script lang="ts">
	import Reliquary from './Reliquary.svelte';
	import { anchorAction, type CourtState } from './court.svelte';
	import { asset } from './presentation';
	import { candlesFor, M, stageRewards, stages } from './rules';

	let {
		court, spinsLeft, reading, caption, portrait, split, compact, shownStage, money, t,
		counterHeight = $bindable(0),
	}: {
		court: CourtState;
		spinsLeft: number | null;
		reading: boolean;
		caption: string;
		portrait: boolean;
		split: boolean;
		compact: boolean;
		shownStage: number;
		money: (amount: number) => string;
		t: (key: string, v?: Record<string, string | number>) => string;
		counterHeight?: number;
	} = $props();

	const anchor = anchorAction(court);
</script>

<div class="bonus-scope bonus" class:portrait class:split class:compact>
	<div class="bonus-rail">
		<!-- Hex Hour counters: spins left, this spin's win, the bonus total -->
		<section class="counters panel" bind:offsetHeight={counterHeight} aria-live="polite">
			<div class="spins"><small>{t('spinsLeft')}</small><strong>{spinsLeft ?? '-'}</strong>
				{#if court.spinsPop}{#key court.spinsPop.key}<em class="pop">{court.spinsPop.text}</em>{/key}{/if}</div>
			<div class="win-row" use:anchor={'spin-win'}>
				{#if reading && portrait && court.matchRead < 1}
					<small>{caption}</small><strong class="portion">{money(court.matchAmount)}</strong>
				{:else}
					<small>{t('spinWin')}</small>{#key court.spinWinPulse}<strong class="bump">{money(court.spinWin)}</strong>{/key}
				{/if}
			</div>
			<div class="win-row total" class:contact={(court.transfer?.p ?? 0) >= .91}><small>{t(court.includesBase ? 'roundTotal' : 'bonusTotal')}</small><span use:anchor={'total'}>{#key court.totalPulse}<strong class="bump">{money(court.bonusTotal)}</strong>{/key}</span></div>
		</section>

		<div class="meters">
			<section class="hoard panel" class:inactive={!court.hoardActive} use:anchor={'hoard'} aria-live="polite">
				<span class="vault" use:anchor={'vault'} class:lit={!!court.transfer || !!court.equation && court.hoardActive}>
					{#key court.hoardPulse}<span class="bump"><Reliquary /></span>{/key}
				</span>
				<h2>{t('royalHoard')}</h2>
				<div class="hoard-value">{#key court.hoardPulse}<strong class="bump">+{court.hoard}</strong>{/key}</div>
				<small class="state" class:crowned={court.crownPlate !== null} use:anchor={'crown'}>{court.crownPlate !== null ? t('crownStickyState', { plate: court.crownPlate }) : court.hoardActive ? t('hoardActive') : t('hoardInactive', { stage: M.backfire.hoardActiveFrom })}</small>
			</section>
			<section class="candles panel" aria-live="polite">
				<h2>{t('backfireCandles')}</h2>
				<div class="groups">
					{#each stages as stage, g (stage)}
						{@const from = g === 0 ? 0 : candlesFor(stage - 1)}
						{@const to = candlesFor(stage)}
						<div class="group" class:reached={court.stage > stage} class:active={court.stage === stage}>
							<div class="pips">
								{#each Array.from({ length: to - from }) as _, k (k)}
									{@const i = from + k}
									<div class="pip" class:lit={i < court.charge} use:anchor={`pip-${i}`}>
										<img src={asset(`ui/M1_pip_${i < court.charge ? 'charged' : 'empty'}_large.png`)} alt="" />
										{#if i < court.charge}{#key court.litPip === i ? court.charge : -1}<img class="pip-glow" class:fresh={court.litPip === i} src={asset('ui/M1_pip_charged_glow_large.png')} alt="" />{/key}{/if}
									</div>
								{/each}
							</div>
							<b aria-current={court.stage === stage ? 'step' : undefined}>{t('stageShort', { stage })}{#if court.stage >= stage} <span aria-hidden="true">✓</span>{/if}</b>
						</div>
					{/each}
				</div>
				<p class="next-reward"><b>{t('stageShort', { stage: shownStage })}</b> {stageRewards(shownStage, t).join(' · ')}</p>
			</section>
		</div>
	</div>
</div>

<style>
	.bonus-scope { display: contents; }
	.bonus-scope :is(strong, h2, small, b, p, span) { text-shadow: 0 2px 2px var(--ink); }
	.bonus .panel h2 { margin: 0; font-family: var(--ui-font); font-weight: 700; color: var(--amethyst); letter-spacing: .03em; }
	.panel { position: relative; isolation: isolate; min-width: 0; box-sizing: border-box; display: flex; flex-direction: column; align-items: center; text-align: center; padding: clamp(7px, .7vw, 14px) clamp(8px, .75vw, 16px); border: 1px solid var(--court-panel-border); border-radius: 6px; background: var(--court-panel); }
	.bonus-rail {
		position: absolute;
		left: var(--hud-start);
		top: var(--envelope-top);
		width: min(25rem, calc(100% - var(--hud-start) - var(--hud-inset)));
		height: calc(var(--frame-bottom) - var(--envelope-top));
		display: grid;
		align-content: safe center;
		gap: var(--hud-gap);
	}
	.bonus:not(.portrait) .bonus-rail { container-type: inline-size; }

	.counters, .meters { color: var(--paper); }
	.counters { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); align-items: stretch; text-align: left; }
	.counters :is(.spins, .win-row) { position: relative; display: grid; align-content: end; gap: 2px; min-width: 0; padding-inline: clamp(5px, 1vw, 14px); font-variant-numeric: tabular-nums; }
	.counters :is(.spins, .win-row):first-child { padding-inline-start: 0; }
	.counters :is(.spins, .win-row):last-child { padding-inline-end: 0; }
	.counters :is(.spins, .win-row) + .win-row { border-inline-start: 1px solid #bda37059; }
	.counters small { color: var(--court-label); font: 600 clamp(10px, .83vw, 12px)/1.2 var(--ui-font-body); letter-spacing: .08em; text-transform: uppercase; }
	.counters strong { min-width: 0; color: var(--paper); font: 700 clamp(15px, 1.55vw, 24px)/1.15 var(--ui-font-body); overflow-wrap: anywhere; }
	.counters strong.portion { color: #a4f6d9; }
	.counters .spins strong { color: #f0d2ff; font-size: clamp(16px, 2vw, 36px); }
	.win-row.total > span { display: grid; min-width: 0; }
	.win-row.total strong { color: #a4efb8; }
	.meters { display: grid; gap: var(--hud-gap); }
	.hoard, .candles { text-align: left; align-items: stretch; }
	.hoard h2, .candles h2 { font-size: clamp(12px, 1.25vw, 24px); line-height: 1.22; }
	.hoard { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 3px 7px; align-items: center; }
	.vault { grid-row: 1 / 3; width: clamp(22px, 3.2vw, 62px); aspect-ratio: 1; }
	.vault span { display: block; width: 100%; height: 100%; }
	.hoard.inactive .vault { filter: sepia(.85) brightness(.72); }
	.hoard .vault.lit { filter: drop-shadow(0 0 7px #ffb036cd); }
	.total.contact strong { text-shadow: 0 0 10px #ffb241; color: #ffe9ad; }
	.hoard-value { position: relative; grid-column: 3; grid-row: 1 / 3; }
	.hoard-value strong { display: inline-block; font: 750 clamp(21px, 2.65vw, 48px)/1 var(--ui-font-body); color: var(--court-hoard); font-variant-numeric: tabular-nums; }
	.hoard .state { justify-self: start; font: 600 clamp(10px, .85vw, 13px)/1.2 var(--ui-font-body); color: var(--court-label); }
	.hoard .state.crowned {
		padding: 2px 7px;
		border-radius: 4px;
		border: 1px solid #e6be6a8c;
		background: linear-gradient(135deg, #3b2814cc, #22161dcc);
		color: #ffe69b;
	}
	.hoard.inactive .hoard-value strong { color: #d0c6bc; }
	.hoard.inactive .state { color: #e4d5ba; }
	.groups { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: clamp(4px, .6vw, 10px); margin-top: 7px; }
	.group { display: flex; flex-direction: column; align-items: center; padding: 5px 4px 6px; border-radius: 5px; border: 1px solid #baa27d57; background: #15111eaa; text-align: center; }
	.group:not(.active) .pips { opacity: .55; }
	.group.active { border-color: #f09a36; background: #312419; animation: stage-highlight 220ms ease-out; }
	@keyframes stage-highlight { from { box-shadow: inset 0 0 15px #f09a3677; } to { box-shadow: none; } }
	.group b { color: var(--court-label); font: 650 clamp(10px, .85vw, 13px)/1.2 var(--ui-font-body); margin-top: 2px; }
	.group.active b { color: var(--court-hoard); }
	.pips { display: flex; width: 100%; height: clamp(20px, 2.4vw, 34px); }
	.pip { position: relative; flex: 1; min-width: 0; }
	.pip img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; }
	.pip-glow { mix-blend-mode: screen; }
	.pip-glow.fresh { animation: pip-light .7s ease-out; }
	.pip.lit { background: radial-gradient(ellipse at 50% 42%, #51ec9d38, transparent 66%); }
	.pip.lit img:first-child { filter: drop-shadow(0 2px 1px #090610) brightness(1.12); }

	.pop { position: absolute; right: -6px; top: -12px; font-style: normal; font-family: 'Cinzel Decorative', Georgia, serif; font-weight: 700; color: #9dffb4; font-size: clamp(14px, 1.3vw, 26px);
		animation: pop-up 1.8s ease-out both; }
	.bump { animation: bump .32s var(--ease-pop); }

	/* Portrait aligns the meters and counters to the stable board frame. */
	.portrait .bonus-rail { display: contents; }
	.portrait .counters {
		position: absolute;
		right: calc(100% - var(--frame-x) - var(--frame-w));
		top: max(48px, calc(var(--envelope-top) - 98px));
		width: var(--portrait-counters);
		grid-template-columns: minmax(0, 1fr);
		padding: 6px 8px;
		gap: 2px;
	}
	.portrait .counters :is(.spins, .win-row) { padding: 0; border: 0; grid-template-columns: minmax(0, 1fr) auto; align-items: baseline; gap: 8px; }
	.portrait .counters small { font-size: 11px; letter-spacing: .02em; }
	.portrait .counters strong { font-size: clamp(13px, 3.7vw, 16px); font-variant-numeric: tabular-nums; }
	.portrait .counters .total strong { font-size: clamp(14px, 4.2vw, 19px); }
	.portrait .counters .spins strong { font-size: clamp(14px, 4vw, 19px); }
	.portrait .meters { position: absolute; top: calc(var(--frame-bottom) + 6px); left: 50%; transform: translateX(-50%); width: max(var(--frame-w), min(348px, 100vw - 12px)); grid-template-columns: minmax(0, .85fr) minmax(0, 1.55fr); gap: 5px; }
	.portrait .meters .panel { padding: 4px 5px 3px; }
	.portrait .hoard { grid-template-columns: auto minmax(0, 1fr); gap: 2px 6px; }
	.portrait .hoard :is(h2, .state) { grid-column: 1 / -1; }
	.portrait .vault { grid-row: 2; width: 23px; }
	.portrait .hoard-value { grid-column: auto; grid-row: auto; }
	.portrait .hoard h2, .portrait .candles h2 { font-size: 11px; }
	.portrait .groups { gap: 3px; margin-top: 3px; }
	.portrait .group { padding: 2px 2px 3px; }
	.next-reward { margin: 5px 0 0; font: 500 clamp(10px, .86vw, 13px)/1.25 var(--ui-font-body); color: var(--paper); }
	.next-reward b { color: var(--gold); }
	.portrait .hoard-value strong { font-size: 22px; }
	.portrait .hoard .state, .portrait .group b { font-size: clamp(10px, 2.8vw, 12px); margin-top: 0; }
	.portrait .pips { height: 20px; }
	.portrait .next-reward { margin-top: 3px; text-wrap: balance; }
	.portrait .meters .group { border-radius: 50% 50% 4px 4px / 7px 7px 4px 4px; }
	.portrait .group.active {
		background: radial-gradient(ellipse at 50% 15%, #276546, #162128 78%);
		border-color: #efc076;
	}
	.portrait .group.reached .pips { opacity: .76; }
	.portrait .group:not(.reached):has(.lit) .pips { opacity: 1; }
	.portrait .group b { white-space: nowrap; }
	@media (min-width: 360px) and (min-height: 740px) {
		.portrait:not(.compact) .meters :is(.state, .next-reward, .group b) { font-size: 12px; line-height: 1.08; }
		.portrait:not(.compact) .meters h2 { font-size: 12px; line-height: 1.1; color: #ffdda2; }
		.portrait:not(.compact) .group { padding: 1px 0 2px; }
		.portrait:not(.compact) .groups, .portrait:not(.compact) .next-reward { margin-top: 2px; }
		.portrait:not(.compact) .meters .panel { padding-block: 3px; }
	}
	@media (max-height: 740px) {
		.portrait.bonus .counters { gap: 1px; padding: 3px 6px; }
	}
	.portrait.split.bonus .counters { right: var(--meter-inset); top: auto; bottom: calc(100% - var(--envelope-top) + var(--tag-space)); }
	.portrait.compact .counters { padding: 4px 6px; }
	.portrait.compact .meters .panel { padding: 4px; }
	.portrait.compact .meters :is(h2, .state, .group b) { font-size: 11px; line-height: 1.1; }
	.portrait.compact .group { padding-inline: 0; }
	.portrait.compact .next-reward { display: none; }
	.portrait.compact .pips { height: 16px; }
	@container (max-width: 420px) {
		.bonus:not(.portrait) .counters { grid-template-columns: minmax(0, 1fr); gap: clamp(2px, .65dvh, 8px); }
		.bonus:not(.portrait) .counters :is(.spins, .win-row) { padding: 0; border: 0; grid-template-columns: minmax(0, 1fr) auto; align-items: baseline; gap: 4px; }
		.bonus:not(.portrait) .counters strong { font-size: clamp(13px, min(7.5cqw, 3dvh), 24px); white-space: nowrap; }
		.bonus:not(.portrait) .counters .spins strong { font-size: clamp(16px, min(9cqw, 3.6dvh), 30px); }
		.bonus:not(.portrait) .counters .total { border-top: 1px solid #f0cca438; padding-top: .5dvh; }
		.bonus:not(.portrait) .panel { background: linear-gradient(120deg, #302338, #17141ff5 75%); border-color: #ad86569c; box-shadow: inset 0 0 0 2px #1a101c, 0 6px 20px #0b061341; }
	}
	@container (max-width: 248px) {
		.bonus:not(.portrait) .hoard { gap: 3px 5px; }
	}
	@media (max-height: 560px) and (orientation: landscape) {
		.meters .panel, .counters { padding: 5px 6px; }
		.pips { height: 18px; }
		.counters small { letter-spacing: 0; }
	}
	@media (max-height: 380px) and (orientation: landscape) {
		.bonus:not(.portrait) .bonus-rail { top: 5px; height: auto; --hud-gap: 3px; }
		.bonus-rail .panel { padding-block: 3px; }
		.bonus:not(.portrait) .counters { gap: 1px; margin-left: max(0px, 176px - var(--frame-w)); }
		.bonus:not(.portrait) .hoard { row-gap: 0; }
		.groups { gap: 3px; margin-top: 2px; }
		.group { padding: 1px; }
		.group b { margin-top: 0; font-size: 10px; }
		.pips { height: 15px; }
		.next-reward { margin-top: 2px; }
	}
	/* Desktop candle arcade. Keep room for the longest reward as the stage changes. */
	@media (min-width: 1180px) and (min-height: 680px) and (orientation: landscape) {
		.bonus:not(.portrait) .bonus-rail {
			--brass: #ab8146;
			--leaf: #ffe1a0;
			--space: clamp(12px, 4.4cqi, 19px);
			--fine: clamp(12px, 4.45cqi, 16px);
			--line: linear-gradient(90deg, transparent, #bc995f88 25%, #f2d69ca8 50%, #bc995f88 75%, transparent);
		}
		.bonus:not(.portrait) .bonus-rail .panel {
			padding: var(--space);
			background:
				linear-gradient(116deg,#f0bf683d,transparent 9% 86%,#eebb5a19) border-box,
				linear-gradient(150deg,#352437fa,#1c1424fa 60%,#150d19fb);
			border: 1px solid var(--brass);
			box-shadow: inset 0 0 0 3px #150e1a, inset 0 0 0 4px #ad804230, 0 8px 18px #08041266;
			border-radius: 8px 2px;
		}
		.bonus:not(.portrait) .bonus-rail .counters small {
			font-size: clamp(12px,4.1cqi,15px);
			color: #ddc9af;
		}
		.bonus:not(.portrait) .bonus-rail .panel h2 {
			font-size: clamp(17px, 6.5cqi, 25px);
			color: #f5dbff;
			letter-spacing: .015em;
		}
		.bonus:not(.portrait) .bonus-rail .hoard .state {
			font-size: clamp(12px,4.3cqi,16px);
			color: #e2d6cb;
		}
		.bonus:not(.portrait) .bonus-rail .hoard .state.crowned { color: #ffe69b; }
		.bonus:not(.portrait) .bonus-rail .hoard .vault { width: 15cqi; }
		.bonus:not(.portrait) .bonus-rail .hoard:not(.inactive) {
			border-color: #cba269;
			background: radial-gradient(ellipse at 6% 54%,#4c634253,transparent 65%),linear-gradient(115deg,#172b27,#231929 74%,#362333);
		}
		.bonus:not(.portrait) .bonus-rail .hoard:not(.inactive) .hoard-value {
			background: linear-gradient(105deg,#2a1e19,#170e1d 70%);
			border-block: 1px solid #cfaa66;
			padding: .65cqi 1.4cqi; border-radius: 5px 1px;
		}
		.bonus:not(.portrait) .bonus-rail .candles .group:has(.pip.lit):not(.reached) {
			background: radial-gradient(ellipse at 50% 32%,#224236,#14131e 75%);
			border-color: #a39268;
		}
		.bonus:not(.portrait) .bonus-rail .hoard .hoard-value strong { font-size: clamp(28px,10cqi,42px); }
		.bonus:not(.portrait) .bonus-rail .candles {
			background:
				radial-gradient(ellipse 98% 62% at 50% -12%,#69476792,transparent),
				linear-gradient(#25162bfd,#150f1bfa);
		}
		.bonus:not(.portrait) .candles.panel h2 {
			display: flex;
			align-items: center;
			justify-content: center;
			gap: .55em;
			color: var(--leaf);
			font-size: clamp(17px,6.45cqi,25px);
		}
		.bonus:not(.portrait) .candles.panel h2::before,
		.bonus:not(.portrait) .candles.panel h2::after {
			content: ''; flex: 1; height: 9px;
			background: linear-gradient(90deg,transparent,#b08a50) left center/86% 1px no-repeat,
				radial-gradient(circle,#fae5b2 18%,#ad7934 25% 50%,transparent 55%) right center/8px 8px no-repeat;
		}
		.bonus:not(.portrait) .candles.panel h2::after { transform: scaleX(-1); }
		.bonus:not(.portrait) .candles .groups {
			gap: 2.2cqi;
			margin-block: 3.8cqi;
		}
		.bonus:not(.portrait) .candles .groups .group {
			position: relative;
			isolation: isolate;
			border: 1px solid #94754d99;
			border-radius: 50% 50% 4px 4px / 38% 38% 4px 4px;
			padding: 4.6cqi 1.2cqi 2.5cqi;
			background: linear-gradient(180deg,#2b2035,#130f19 80%);
			box-shadow: inset 0 0 0 3px #140d18, inset 0 0 0 4px #83694647;
			animation: none;
		}
		.bonus:not(.portrait) .candles .groups .group::before {
			content: ''; position: absolute; z-index: -1; inset: 3px;
			border-radius: inherit;
			background: radial-gradient(ellipse at center, #58edbf44 0%, #1bb99725 48%, transparent 82%);
			opacity: 0;
		}
		.bonus:not(.portrait) .candles .groups .group::after {
			content: ''; position: absolute; top: -4px; width: 6px; height: 6px;
			background: #765739; border: 1px solid #c19759;
			transform: rotate(45deg); box-shadow: 1px 1px 0 1px #160e1e;
		}
		.bonus:not(.portrait) .candles .groups .group.active {
			border-color: #edbc68;
			background: linear-gradient(#2d392e,#102821 66%,#16171b);
			box-shadow: inset 0 0 0 3px #14100e, inset 0 0 0 4px #ffca6080;
		}
		.bonus:not(.portrait) .candles .group.active::before { opacity: .85; }
		.bonus:not(.portrait) .candles .group.active::after {
			background: #d5fff2; border-color: #ffdd90; box-shadow: 0 0 8px #ffe69799;
		}
		.bonus:not(.portrait) .candles .group .pips {
			height: clamp(32px,12.5cqi,51px);
			align-items: center;
			opacity: .78;
		}
		.bonus:not(.portrait) .candles .group .pips .pip { height: 95%; }
		.bonus:not(.portrait) .candles .group .pips .pip:nth-child(2) { transform: translateY(-1.45cqi); }
		.bonus:not(.portrait) .candles .group .pips .pip::after {
			content: ''; position: absolute; left: 50%; top: 35%;
			width: 100%; aspect-ratio: 1; transform: translate(-50%,-50%);
			background: radial-gradient(closest-side,#fdfed7,#b5ffcf75 24%,#64eeae26 64%, transparent);
			pointer-events: none; opacity: 0;
		}
		.bonus:not(.portrait) .candles .group.reached .pips { opacity: .52; }
		.bonus:not(.portrait) .candles .group.active .pips,
		.bonus:not(.portrait) .candles .group:not(.reached):has(.lit) .pips { opacity: 1; }
		.bonus:not(.portrait) .candles .group b {
			color: #e0d1bc; font-size: clamp(12px,4.5cqi,17px); line-height: 1.3; margin-top: 0;
		}
		.bonus:not(.portrait) .candles .group.active b { color: #ffdf9c; }
		.bonus:not(.portrait) .candles .next-reward {
			margin: 0; padding-top: 2.5cqi; text-align: center;
			font: 550 var(--fine)/1.36 var(--ui-font-body); color: #ffefda;
			text-wrap: balance; box-sizing: content-box;
			background: var(--line) top center / 100% 1px no-repeat;
			min-height: 2.72em;
		}
		.bonus:not(.portrait) .candles .next-reward b { display: block; color: var(--leaf); line-height: 1.36; }
		.bonus:not(.portrait) .candles .group b span { margin-left: .18em; }
		@container (max-width: 285px) {
			.bonus:not(.portrait) .bonus-rail .panel { --space: 9px; }
			.bonus:not(.portrait) .bonus-rail .panel h2 { font-size: clamp(13px, 6.35cqi, 16px); }
			.bonus:not(.portrait) .candles.panel h2::before,
			.bonus:not(.portrait) .candles.panel h2::after { display: none; }
			.bonus:not(.portrait) .candles .group b { font-size: clamp(10px, 4.6cqi,12px); }
			.bonus:not(.portrait) .candles .next-reward { min-height: 4.08em; }
			.bonus:not(.portrait) .bonus-rail .hoard .state { grid-column: 1/-1; grid-row: 2; }
			.bonus:not(.portrait) .bonus-rail .hoard :is(.vault,.hoard-value) { grid-row: 1; }
			.bonus:not(.portrait) .bonus-rail .hoard .hoard-value strong { font-size: 22px; }
			.bonus:not(.portrait) .bonus-rail .hoard .vault { width: 12cqi; }
		}
		@media (max-height: 790px) {
			.bonus:not(.portrait) .bonus-rail .panel { padding-block: 10px; }
			.bonus:not(.portrait) .candles .groups { margin-block: 10px; }
		}
		@media (prefers-reduced-motion: no-preference) {
			.bonus:not(.portrait) .candles .pip-glow.fresh { animation: none; }
			.bonus:not(.portrait) .candles .pip:has(.fresh)::after { animation: candle-wick 530ms ease-out both; }
			.bonus:not(.portrait) .candles .groups .group.active:has(.fresh)::before { animation: candle-arch 600ms ease-out both; }
		}
	}
	@keyframes candle-wick {
		from { opacity: 0; transform: translate(-50%,-50%) scale(.12); }
		27% { opacity: .96; }
		to { opacity: 0; transform: translate(-50%,-50%) scale(1); }
	}
	@keyframes candle-arch {
		from { opacity: .18; }
		40% { opacity: 1; }
		to { opacity: .85; }
	}
	@keyframes bump { 0% { transform: scale(1); } 40% { transform: scale(1.18); } 100% { transform: scale(1); } }
	@keyframes pop-up { 0% { opacity: 0; transform: translateY(8px) scale(.6); } 15% { opacity: 1; transform: translateY(0) scale(1.15); } 70% { opacity: 1; transform: translateY(-6px) scale(1); } 100% { opacity: 0; transform: translateY(-16px); } }
	@keyframes pip-light { 0% { opacity: 0; transform: scale(2.2); } 45% { opacity: 1; transform: scale(1.2); } 100% { transform: scale(1); } }
	@media (prefers-reduced-motion: reduce) {
		.group.active { animation: none; }
		.bump, .pop, .pip-glow.fresh { animation: none !important; }
	}
</style>
