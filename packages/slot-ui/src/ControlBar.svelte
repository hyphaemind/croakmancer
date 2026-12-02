<script lang="ts">
	import type { Snippet } from 'svelte';
	import Icon from './Icon.svelte';
	import SpinButton from './SpinButton.svelte';
	import ValueDisplay from './ValueDisplay.svelte';

	export interface ControlBarLabels {
		balance: string;
		bet: string;
		win: string;
		spin: string;
		stop: string;
		stopAutoplay?: string;
		finishing?: string;
		menu: string;
		info: string;
		sound: string;
		turbo: string;
		autoplay: string;
		increase: string;
		decrease: string;
		feature: string;
		fullscreen: string;
	}

	type Props = {
		labels: ControlBarLabels;
		balance: string;
		bet: string;
		win: string;
		winHighlight: boolean;
		/** Disable animated win announcements when the host announces settled receipts instead. */
		announceWin?: boolean;
		spinState: 'idle' | 'spinning' | 'disabled';
		spinAmount?: string;
		spinAmountLabel?: string;
		canStopReels?: boolean;
		autoplayRemaining: number;
		canChangeBet: boolean;
		minimal?: boolean;
		muted: boolean;
		turbo: boolean;
		showTurbo: boolean;
		showAutoplay: boolean;
		showFeature: boolean;
		showFullscreen: boolean;
		featureLabel: string;
		featureMark?: string;
		featureIcon?: Snippet;
		freeSpins?: { remaining: number; label: string; showCount?: boolean };
		orientation: 'landscape' | 'portrait';
		compact: boolean;
		onspin: () => void;
		onstop?: () => void;
		onbetup: () => void;
		onbetdown: () => void;
		onbetopen: () => void;
		oninfo: () => void;
		onmenu: () => void;
		onsound: () => void;
		onturbo: () => void;
		onautoplay: () => void;
		onfeature: () => void;
		onfullscreen: () => void;
	};
	const p: Props = $props();
</script>

<div class="bar islands {p.orientation}" class:compact={p.compact}>
	<div class="left">
		<div class="utility left-tools">
			{#if !p.minimal}<button class="tool menu" type="button" aria-label={p.labels.menu} title={p.labels.menu} onclick={p.onmenu}><Icon name="menu" /></button>{/if}
			<button class="tool info" type="button" aria-label={p.labels.info} title={p.labels.info} onclick={p.oninfo}><Icon name="info" /></button>
			{#if !p.minimal}<button class="tool wide-only" type="button" aria-label={p.labels.sound} title={p.labels.sound} aria-pressed={!p.muted} onclick={p.onsound}><Icon name={p.muted ? 'mute' : 'sound'} /></button>{/if}
			{#if !p.minimal && p.showFullscreen}<button class="tool wide-only" type="button" aria-label={p.labels.fullscreen} title={p.labels.fullscreen} onclick={p.onfullscreen}><Icon name="fullscreen" /></button>{/if}
		</div>
		{#if p.showFeature}
			<button class="feature" type="button" onclick={p.onfeature} disabled={!p.canChangeBet} aria-label={p.featureLabel} aria-haspopup="dialog">
				<span class="monogram" aria-hidden="true">
					{#if p.featureIcon}
						{@render p.featureIcon()}
					{:else}
						{p.featureMark ?? 'A'}
					{/if}
				</span>
			</button>
		{/if}
	</div>
	<div class="values">
		<div class="balance"><ValueDisplay label={p.labels.balance} value={p.balance} align="left" /></div>
		<div class="bet">
			{#if !p.minimal}<button class="tool stake-step" type="button" aria-label={p.labels.decrease} title={p.labels.decrease} disabled={!p.canChangeBet} onclick={p.onbetdown}><Icon name="minus" /></button>{/if}
			<button class="bet-value" type="button" onclick={p.onbetopen} disabled={!p.canChangeBet} aria-haspopup="dialog" aria-label={`${p.labels.bet}: ${p.bet}`}>
				<ValueDisplay label={p.labels.bet} value={p.bet} />
			</button>
			{#if !p.minimal}<button class="tool stake-step" type="button" aria-label={p.labels.increase} title={p.labels.increase} disabled={!p.canChangeBet} onclick={p.onbetup}><Icon name="plus" /></button>{/if}
		</div>
		<div class="win" class:highlight={p.announceWin === false && p.winHighlight}><ValueDisplay label={p.labels.win} value={p.win} highlight={p.announceWin !== false && p.winHighlight} align="right" /></div>
	</div>
	<div class="right">
		<div class="utility right-tools">
			{#if p.showAutoplay}<button class="tool auto" type="button" aria-label={(p.autoplayRemaining > 0 && p.labels.stopAutoplay) || p.labels.autoplay} title={(p.autoplayRemaining > 0 && p.labels.stopAutoplay) || p.labels.autoplay} aria-pressed={p.autoplayRemaining > 0} onclick={p.onautoplay}><Icon name="auto" /></button>{/if}
			{#if p.showTurbo}<button class="tool turbo" type="button" aria-label={p.labels.turbo} title={p.labels.turbo} aria-pressed={p.turbo} onclick={p.onturbo}><Icon name="turbo" /></button>{/if}
		</div>
		<SpinButton label={p.labels.spin} stopLabel={(p.autoplayRemaining > 0 && p.labels.stopAutoplay) || p.labels.stop} finishingLabel={p.labels.finishing} canStopReels={p.canStopReels} idleAmount={p.spinAmount} idleLabel={p.spinAmountLabel} state={p.spinState} autoplayRemaining={p.autoplayRemaining} freeSpins={p.freeSpins} onspin={p.onspin} onstop={p.onstop} />
	</div>
</div>

<style>
	.islands {
		--edge: clamp(12px, 2.6vw, 52px);
		--sole: max(clamp(8px, 2.3vh, 24px), env(safe-area-inset-bottom));
		--utility: clamp(44px, 3.1vw, 60px);
		--hero: clamp(74px, min(8vw, 14vh), 148px);
		--shape: polygon(50% 0, 74% 5%, 93% 22%, 100% 49%, 92% 76%, 70% 94%, 47% 100%, 20% 91%, 5% 73%, 0 48%, 8% 23%, 25% 7%);
		--tool-shape: polygon(38% 1%, 68% 2%, 75% 13%, 92% 20%, 99% 47%, 91% 77%, 71% 91%, 45% 99%, 20% 89%, 3% 72%, 1% 44%, 13% 18%);
		position: absolute; inset: 0; z-index: 4; pointer-events: none;
		color: var(--ui-text);
	}
	.islands button { pointer-events: auto; color: inherit; cursor: pointer; font: inherit; }
	.islands button:focus-visible { outline: 2px solid var(--ui-accent, #ffe199); outline-offset: 2px; }
	.islands button:disabled { opacity: .55; cursor: default; }
	.left, .right { position: absolute; bottom: calc(var(--sole) + clamp(52px, 8vh, 102px)); width: var(--hero); height: var(--hero); }
	.left { left: max(var(--edge), env(safe-area-inset-left)); }
	.right { right: max(var(--edge), env(safe-area-inset-right)); }
	.utility { position: absolute; bottom: calc(100% + 7px); display: grid; grid-auto-flow: column; grid-auto-columns: var(--utility); gap: 4px; }
	.left-tools { left: 0; }
	.right-tools { right: 0; grid-template-columns: repeat(2, var(--utility)); }
	.auto { grid-column: 1; }
	.turbo { grid-column: 2; }
	.tool, .feature { position: relative; isolation: isolate; background: none; border: 0; padding: 0; display: grid; place-items: center; }
	.tool { width: var(--utility); height: var(--utility); }
	.tool::before, .tool::after {
		content: ''; position: absolute; z-index: -1; inset: 3px; clip-path: var(--tool-shape);
		background: linear-gradient(156deg, var(--ui-island-rim, #e3d4b6), #7c756d 52%, #3d3938 82%, #b5a488);
	}
	.tool::after { inset: 5px; background: radial-gradient(ellipse at 28% 25%, var(--ui-island-face, #34363e), #14131a 76%); }
	.tool[aria-pressed='true'] { color: var(--ui-accent); }
	.tool[aria-pressed='true']::after { background: radial-gradient(ellipse at 32% 24%, var(--ui-island-active, #334549), #111a1d 80%); }
	.tool :global(svg) { width: 48%; height: 48%; filter: drop-shadow(0 1px 2px #000); }
	.feature, .right :global(.spin) { width: 100%; height: 100%; border: 0; border-radius: 0; background: none; box-shadow: none; }
	.feature { color: var(--ui-accent); }
	.monogram { display: grid; place-items: center; width: 72%; height: 72%; pointer-events: none; font: 900 clamp(29px, min(5.5vw, 9vh), 88px)/.9 var(--ui-font-display, Georgia, serif); filter: drop-shadow(0 2px 2px #000) drop-shadow(0 3px 5px #000b); }
	.monogram :global(svg), .monogram :global(img) { display: block; width: 100%; height: 100%; object-fit: contain; }
	.feature .monogram { transition: transform var(--ui-transition); }
	.feature:active:not(:disabled) .monogram { transform: translateY(2px) scale(.96); }
	.right :global(.spin) { color: #fff4ca; isolation: isolate; pointer-events: auto; }
	.right :global(.spin)::before, .right :global(.spin)::after {
		content: ''; position: absolute; inset: 0; z-index: -1; clip-path: var(--shape);
		background: linear-gradient(154deg, #ffdfa1 4%, var(--ui-accent-2) 40%, #3b2b20 76%, #d1ac61);
	}
	.right :global(.spin)::after { inset: 3px; background: radial-gradient(ellipse at 34% 22%, var(--ui-island-spin, #386158), #111d28 76%); }
	.right :global(.spin .ring) { inset: 8%; border-color: var(--ui-accent); opacity: .25; }
	.right :global(.spin.spinning .ring) { opacity: .75; border-right-color: transparent; border-left-color: transparent; }
	.right :global(.spin.bonus-spin)::after { background: radial-gradient(ellipse at 34% 22%, var(--ui-island-feature, #614a7c), #221829 76%); }
	.right :global(.spin .free-count) { font-size: calc(var(--hero) * .38); }
	.values { position: absolute; left: max(var(--edge), env(safe-area-inset-left)); right: max(var(--edge), env(safe-area-inset-right)); bottom: var(--sole); display: grid; grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr); gap: 4px; align-items: end; }
	.values :global(.label) { color: var(--ui-accent); font-size: clamp(10px, .78vw, 15px); }
	.values :global(.amount) { font-size: clamp(16px, 1.38vw, 26px); }
	.values :global(.amount), .values :global(.label) { text-shadow: 0 2px 2px #000, 0 0 8px #000; max-width: 100%; }
	.balance :global(.value) { align-items: flex-start; text-align: left; }
	.win :global(.value) { align-items: flex-end; text-align: right; }
	.win.highlight :global(.amount) { color: var(--ui-accent); text-shadow: 0 0 14px rgba(255, 170, 60, .55); }
	.bet { display: flex; gap: 4px; align-items: center; }
	.bet-value { min-width: 88px; min-height: 44px; padding: 3px 12px; border: 1px solid var(--ui-border); border-radius: 4px; background: #14131ae8; }
	@media (hover: hover) {
		.tool:hover:not(:disabled), .feature:hover:not(:disabled), .bet-value:hover:not(:disabled) { filter: brightness(1.2); }
	}
	.tool:active:not(:disabled), .feature:active:not(:disabled) { filter: brightness(.82); }
	.portrait { --hero: clamp(64px, 19vw, 110px); }
	.portrait .left, .portrait .right { bottom: calc(var(--sole) + 48px); }
	.portrait .monogram { font-size: clamp(31px, 10vw, 62px); }
	.portrait .wide-only, .compact .wide-only { display: none; }
	.compact { --hero: clamp(62px, 12vh, 80px); }
	.compact .left, .compact .right { bottom: calc(var(--sole) + 42px); }
	@media (max-height: 195px) and (orientation: landscape) {
		.compact .left, .compact .right { bottom: calc(var(--sole) + 43px); }
	}
	@media (max-width: 640px) {
		.stake-step, .wide-only { display: none; }
		.bet-value { min-width: 66px; padding-inline: 5px; }
		.values :global(.amount) { font-size: clamp(12px, 3.8vw, 18px); }
		.values :global(.label) { font-size: clamp(8px, 2.3vw, 11px); }
	}
	@media (prefers-reduced-motion: reduce) {
		.right :global(.spin.spinning .ring) { animation: none; }
	}
</style>
