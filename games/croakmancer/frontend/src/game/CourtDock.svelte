<script lang="ts">
	import { ValueDisplay } from 'studio-slot-ui';
	import Icon from './CourtIcon.svelte';
	import type { SlotController } from 'studio-slot-game';
	import { courtOf } from './court.svelte';
	import { aperture, asset } from './presentation';

	type Props = {
		settled?: { stake: string; net: string };
		controller: SlotController; castAmount: string; payout: string; running: boolean; payoutHighlighted: boolean;
		ante: boolean; feature: boolean; petition: boolean; blocked: boolean;
		onspin: () => void; onamount: () => void; onmenu: () => void; onbonus: () => void; onauto: () => void; onpetition: () => void;
	};
	const { controller: c, settled, castAmount, payout, running, payoutHighlighted, ante, feature, petition, blocked, onspin, onamount, onmenu, onbonus, onauto, onpetition }: Props = $props();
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
		const minimum = frame.stacked ? (layout.orientation === 'portrait' ? 424 : 536) : c.view.scene === 'free' ? 492 : 664;
		if (frame.width >= minimum) return frame;
		const width = Math.min(minimum, layout.width - 12);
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
	<div class="bar dock" class:stacked={dock.stacked} class:roomy={dock.stacked && dock.height >= 158} class:landscape={dock.stacked && c.ui.layout?.orientation === 'landscape'} class:narrow={dock.width < 275}
		class:tight={dock.width < (dock.stacked ? 335 : 720)} class:compact={!dock.stacked && dock.width < 790} class:in-bonus={c.view.scene === 'free'} class:counting={!!court.tribute && !court.tribute.landed} role="group" aria-label={t('castControls')}
		style:left={`${dock.x}px`} style:top={`${dock.top}px`} style:width={`${dock.width}px`} style:height={`${dock.height}px`}>
		<div class="ledger">
			<button type="button" class="tool info" aria-label={t('menu')} title={t('menu')} aria-haspopup="dialog" onclick={onmenu}><Icon name="menu" /></button>
			<div class="credits">
				<ValueDisplay label={t('fictionalBalance')} value={c.session?.balance ? c.money(c.session.balance.amount) : '-'} align="left" />
				{#if settled}<span class="summary"><span>{t('roundStake')}</span> {settled.stake}</span>{/if}
			</div>
			<div class="payout" class:adding={running && c.view.scene === 'base' && court.matches.length > 0 && court.matchRead >= 1 && !court.matchStill && !c.ui.turbo} use:payoutAnchor class:highlighted={payoutHighlighted}>
				<ValueDisplay label={t(running ? 'payoutRunning' : 'payoutLast')} value={payout} align="left" />
				{#if settled}<span class="summary"><span>{t('roundNet')}</span> {settled.net}</span>{/if}
			</div>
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
				<span class="cast-plate" aria-hidden="true">
					<span class="cast-face"></span>
					{#each ['tl', 'tr', 'br', 'bl'] as corner (corner)}
						<svg class="cast-corner {corner}" viewBox="0 0 13 13" fill="none">
							<path d="M0 8 8 0h5v2.4H8.8L2.4 8.8V13H0Z" fill="var(--bezel)" />
							<path d="M2 7.4 7.4 2" stroke="var(--bezel-hi)" stroke-width=".9" stroke-linecap="round" />
							<path d="M2.4 13V8.8L8.8 2.4H13" stroke="var(--bezel-ink)" stroke-width="1" />
							<path d="M4.5 13V8.5L8.5 4.5H13" stroke="var(--filigree)" stroke-width="1" />
						</svg>
					{/each}
					{#each ['top', 'bottom'] as clasp (clasp)}
						<svg class="cast-clasp {clasp}" viewBox="0 0 14 6">
							<path d="M.5 0h13L10 4.5 7 6 4 4.5Z" fill="var(--bezel)" stroke="var(--bezel-ink)" stroke-width=".9" stroke-linejoin="round" />
							<path d="M7 .8 10.7 2.8 7 4.8 3.3 2.8Z" fill="var(--gem-base)" />
							<path d="M7 .8v2H3.3Z" fill="var(--gem-hi)" />
							<path d="M7 .8 10.7 2.8H7Z" fill="var(--gem-mid)" />
							<path d="M3.3 2.8h7.4L7 4.8Z" fill="var(--gem-deep)" />
						</svg>
					{/each}
				</span>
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
		--tool: 34px;
		--trim: #cc9f56;
		--rule: #7758389e;
		--command: min(59px, 100%);
		container-type: inline-size;
		position: absolute;
		box-sizing: border-box;
		display: grid;
		grid-template-columns: minmax(0, 1fr) minmax(0, 1.47fr);
		gap: 8px;
		padding: 3px 7px;
		border: 1px solid var(--trim);
		border-radius: 5px;
		background: linear-gradient(175deg, #302739, #171521 58%, #211c2b);
		box-shadow: inset 0 0 0 2px #100d13, inset 0 0 0 3px #87583563, 0 5px 12px #070504b3;
		color: var(--paper);
		font: 600 14px/1.15 var(--ui-font-body);
	}
	.dock button { pointer-events: auto; cursor: pointer; }
	.dock button:disabled, .dock .cast[aria-disabled='true'] { cursor: default; }
	.dock button:focus-visible { outline: 2px solid #fff2d2; outline-offset: 2px; z-index: 1; }
	.in-bonus:not(.stacked) { grid-template-columns: minmax(0, 1fr) minmax(0, 1.05fr); }
	.in-bonus .steps { display: none; }
	.ledger, .station { display: flex; min-width: 0; gap: 7px; align-items: center; }
	.ledger { border-inline-end: 1px solid var(--rule); padding-inline-end: 5px; gap: 5px; }
	.credits, .payout { min-width: 0; flex: 1 1 0; }
	.payout { border-inline-start: 1px solid #9d774680; padding-inline-start: 9px; padding-block: 2px; border-radius: 0 4px 4px 0; background: linear-gradient(180deg, #0d09125e, #15101d3b); }
	.payout.highlighted { border-inline-start-color: #62f0b26b; background: linear-gradient(180deg, #0d211b73, #111d1a40); }
	.dock :global(.label) { font: 600 clamp(11px, .92vw, 13px)/1.2 var(--ui-font-body); letter-spacing: .08em; color: var(--court-label); }
	.dock :global(.amount) { font: 700 clamp(15px, 2.25cqi, 22px)/1.12 var(--ui-font-body); font-variant-numeric: tabular-nums; color: var(--paper); }
	.credits :global(.label) { color: #ddc59f; }
	.summary { display: block; margin-top: 3px; font-family: var(--ui-font-body); font-size: clamp(11px, 1.55cqi, 14px); line-height: 1.25; white-space: nowrap; font-variant-numeric: tabular-nums; color: #fff1d4; }
	.summary span { color: #dec398; font-family: inherit; font-size: max(10px, .88em); font-weight: 650; letter-spacing: .03em; text-transform: uppercase; }
	.credits :global(.amount) { color: #dfd0b6; font-weight: 650; }
	.payout :global(.label) { color: #dfc08c; font-weight: 700; }
	.payout :global(.amount) { color: #fff8e8; font-weight: 800; }
	.payout.highlighted :global(.amount) { color: var(--jade); animation: pay-flash 400ms ease-out; }
	@keyframes pay-flash { from { text-shadow: 0 0 12px #62f0b2b3; } to { text-shadow: none; } }
	.dock:not(.stacked) .payout { padding-inline-start: 4px; flex-grow: 1.15; }
	.dock:not(.stacked) .ledger :global(.label) { letter-spacing: .035em; font-size: clamp(11px, 1.56cqi, 13px); }
	.dock:not(.stacked) .ledger .credits :global(.amount) { font-size: clamp(15px, 2cqi, 20px); }
	.dock:not(.stacked) .ledger .payout :global(.amount) { font-size: clamp(16px, 2.48cqi, 23px); }
	.wager { display: flex; align-items: center; flex: 1 1 0; min-width: 0; align-self: stretch; }
	.bet-value { display: grid; align-items: center; min-width: 0; min-height: 44px; flex: 1 1 0; padding: 3px 5px; border: 0; border-radius: 4px; background: transparent; color: inherit; text-align: left; transition: background 90ms ease-out, box-shadow 90ms ease-out; }
	.dock .bet-value :global(.label) { color: #c4aa82; white-space: normal; line-height: 1.05; letter-spacing: .035em; }
	.dock .bet-value :global(.amount) { color: #f2e4ca; }
	.dock .bet-value:disabled { opacity: 1; }
	.steps, .shortcuts { display: grid; align-content: center; gap: 2px; }
	.steps { border-inline-start: 1px solid var(--rule); padding-inline-start: 2px; }
	.shortcuts { border-inline: 1px solid var(--rule); padding-inline: 4px; }
	.tool {
		position: relative;
		display: grid;
		place-items: center;
		width: var(--tool);
		height: var(--tool);
		padding: 0;
		color: #f0d7ae;
		border: 1px solid #b5894f;
		border-radius: 4px;
		background: linear-gradient(170deg, #432b47, #27192d 58%, #1c1121);
		box-shadow: inset 0 1px #f3d29b45, inset 0 -2px #110813ad, inset 0 0 0 1px #7c582e4d;
		transition: filter 90ms ease-out, border-color 90ms ease-out, transform 90ms ease-out;
	}
	.tool :global(svg) { width: 66%; height: 66%; }
	.tool.info { width: 40px; height: 42px; flex: none; border-color: #bc9056; box-shadow: inset 0 1px #f3d29b4d, inset 0 -2px #110813b3, inset 0 0 0 2px #7c582e52; }
	.tool.info :global(svg) { width: 58%; height: 58%; }
	.dock .audio { width: 36px; height: 38px; flex: none; color: #e2caa3; box-shadow: inset 0 1px #f3d29b45, inset 0 -2px #110813b3, inset 0 0 0 2px #7c582e52; }
	.tool[aria-pressed='true'] { background: linear-gradient(170deg, #684927, #442d16 58%, #2e1d0d); color: #fff2c4; border-color: #dfb56c; box-shadow: inset 0 1px #ffe7ad5c, inset 0 -2px #1a0f05a8, inset 0 0 0 1px #9c703666; }
	.dock .audio[aria-pressed='true'] { background: linear-gradient(170deg, #214a3e, #153129 58%, #0f221d); border-color: #5ea380; color: #a9f7ce; box-shadow: inset 0 1px #a6ffd43d, inset 0 -2px #091713b3, inset 0 0 0 2px #3b725a59; }
	.feature, .cast, .petition-toggle { position: relative; display: grid; place-items: center; box-sizing: border-box; height: var(--command); border-radius: 5px; font-weight: 800; }
	.feature, .petition-toggle { overflow: hidden; transition: filter 90ms ease-out, transform 90ms ease-out; }
	.feature {
		grid-auto-flow: column;
		gap: 5px;
		flex: none;
		padding: 0 clamp(6px, .65vw, 13px);
		border: 1px solid #c39658;
		background: linear-gradient(170deg, #4b2d52, #2b1932 58%, #1e1024);
		box-shadow: inset 0 1px #f3d29b54, inset 0 -3px #120814a8, inset 0 0 0 2px #7c582e66;
		color: #f7e1bc;
		font: 900 clamp(.75rem, .58rem + .42vw, 1.05rem)/1 var(--ui-font-marquee);
		letter-spacing: .025em;
		text-transform: uppercase;
		text-shadow: 0 1px 2px #0f0711cc;
	}
	.feature img { width: clamp(18px, 2.1vw, 36px); aspect-ratio: 1; object-fit: contain; filter: drop-shadow(0 1px 3px #c686f566); }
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
	}
	.petition-toggle span { font: inherit; white-space: nowrap; }
	.petition-toggle img { width: clamp(28px, 3.1cqi, 31px); height: auto; aspect-ratio: 1; object-fit: contain; filter: drop-shadow(0 1px 2px #0c060ec7); }
	.petition-toggle[aria-pressed='true'] {
		color: #dcffd0;
		border-color: #8ed07d;
		background: linear-gradient(170deg, #2d5945, #1f3c2f 58%, #162b22);
		box-shadow: inset 0 1px #b8ffbe52, inset 0 -3px #0c1c15a6, inset 0 0 0 2px #4c8c645e;
	}
	.tool:disabled, .feature:disabled, .petition-toggle:disabled { opacity: .5; }
	.cast {
		--bezel: #cf963b;
		--bezel-hi: #fff2be;
		--bezel-ink: #381d08;
		--filigree: #7d4e159e;
		--gem-hi: #c8ffec;
		--gem-mid: #32df9e;
		--gem-base: #139467;
		--gem-deep: #074f3d;
		min-width: 54px;
		flex: 0 1 clamp(73px, 7vw, 130px);
		padding: 0 6px;
		border: 0;
		background: transparent;
		color: #211206;
		font: 900 clamp(1.3rem, .65rem + 1.35vw, 2.15rem)/.95 var(--ui-font-marquee);
		letter-spacing: .02em;
		text-transform: uppercase;
		text-shadow: 0 1px 0 #fff7d4c4, 0 -1px 0 #4d2b0b38;
		transition: transform 90ms ease-out, color 90ms ease-out;
	}
	.cast-plate {
		position: absolute;
		inset: 0;
		pointer-events: none;
		background: linear-gradient(172deg, #ffefb5 0%, #cf9539 30%, #734412 76%, #3f2208 100%);
		clip-path: polygon(8px 0, calc(100% - 8px) 0, 100% 8px, 100% calc(100% - 8px), calc(100% - 8px) 100%, 8px 100%, 0 calc(100% - 8px), 0 8px);
		transition: background 110ms ease-out, opacity 110ms ease-out;
	}
	.cast-plate::before, .cast-plate::after { content: ''; position: absolute; pointer-events: none; z-index: 1; }
	.cast-plate::before { inset: 4px 13px; border-block: 1px solid var(--filigree); box-shadow: inset 0 1px #fffbe36e; }
	.cast-plate::after { inset: 13px 4px; border-inline: 1px solid var(--filigree); }
	.cast-face {
		position: absolute;
		inset: 2px;
		overflow: hidden;
		background: radial-gradient(115% 90% at 50% 14%, #fffdf2 0%, #faecc2 38%, #e4bc5e 76%, #be8628 100%);
		box-shadow: inset 0 1px #ffffff, inset 0 -3px 2px #7a480d99, inset 0 0 0 1px #4c2a0a80;
		clip-path: polygon(7px 0, calc(100% - 7px) 0, 100% 7px, 100% calc(100% - 7px), calc(100% - 7px) 100%, 7px 100%, 0 calc(100% - 7px), 0 7px);
		transition: background 110ms ease-out, box-shadow 110ms ease-out, filter 110ms ease-out;
	}
	.cast-corner { position: absolute; z-index: 2; width: 13px; height: 13px; }
	.cast-corner.tl { top: 0; left: 0; }
	.cast-corner.tr { top: 0; right: 0; transform: scaleX(-1); }
	.cast-corner.br { bottom: 0; right: 0; transform: scale(-1); }
	.cast-corner.bl { bottom: 0; left: 0; transform: scaleY(-1); }
	.cast-clasp { position: absolute; z-index: 2; left: 50%; width: 14px; height: 6px; transition: filter 110ms ease-out, opacity 110ms ease-out; }
	.cast-clasp.top { top: 0; transform: translateX(-50%); }
	.cast-clasp.bottom { bottom: 0; transform: translateX(-50%) scaleY(-1); }
	.core { position: relative; z-index: 1; display: flex; justify-content: center; align-items: center; gap: 4px; font: inherit; font-variant-numeric: tabular-nums; }
	.core :global(svg) { width: 1em; height: 1em; }
	.casting-mark { line-height: .75; letter-spacing: .04em; }
	.cast.bonus-spin {
		--bezel: #b686d3;
		--bezel-hi: #f6e4ff;
		--bezel-ink: #271138;
		--filigree: #dfbbff6e;
		--gem-hi: #fff2ff;
		--gem-mid: #d78fff;
		--gem-base: #8b3dc7;
		--gem-deep: #3d1461;
		color: #ffedff;
		text-shadow: 0 1px 2px #160922d9;
	}
	.cast.bonus-spin .cast-plate { background: linear-gradient(172deg, #f3d5ff 0%, #b484cf 32%, #68427f 78%, #341d44 100%); }
	.cast.bonus-spin .cast-plate::before { box-shadow: inset 0 1px #f3d5ff4a; }
	.cast.bonus-spin .cast-face { background: radial-gradient(115% 90% at 50% 16%, #6b4e8d 0%, #462e61 52%, #29183b 100%); box-shadow: inset 0 1px #e7c2ff73, inset 0 -3px 3px #160922b8, inset 0 0 0 1px #271138a6; }
	.cast.spinning, .cast[aria-disabled='true'] { --bezel: #9b7a42; --bezel-hi: #e9d6a3; --bezel-ink: #2c1a09; --filigree: #6141186b; color: #241508; text-shadow: 0 1px 0 #f6e7c273; }
	.cast.spinning .cast-plate, .cast[aria-disabled='true'] .cast-plate { background: linear-gradient(172deg, #c9ab71 0%, #8f6b33 45%, #4a3113 100%); }
	.cast.spinning .cast-plate::before, .cast[aria-disabled='true'] .cast-plate::before { box-shadow: none; }
	.cast.spinning .cast-face, .cast[aria-disabled='true'] .cast-face { background: radial-gradient(115% 90% at 50% 28%, #ddd0b2 0%, #c4aa74 52%, #9a7841 100%); box-shadow: inset 0 2px 4px #3c220885, inset 0 -1px 0 #fff1c940, inset 0 0 0 1px #47280a99; }
	.cast.spinning .cast-clasp, .cast[aria-disabled='true'] .cast-clasp { opacity: .68; filter: saturate(.6); }
	.cast.bonus-spin.spinning, .cast.bonus-spin[aria-disabled='true'] { --bezel: #84609c; --bezel-hi: #dec2f0; --bezel-ink: #1e0d2b; --filigree: #c8a2e64a; color: #ead4f6; text-shadow: 0 1px 2px #12071cc4; }
	.cast.bonus-spin.spinning .cast-plate, .cast.bonus-spin[aria-disabled='true'] .cast-plate { background: linear-gradient(172deg, #b895cf 0%, #7a5793 45%, #372048 100%); }
	.cast.bonus-spin.spinning .cast-face, .cast.bonus-spin[aria-disabled='true'] .cast-face { background: radial-gradient(115% 90% at 50% 28%, #523b6c 0%, #37244c 54%, #221431 100%); box-shadow: inset 0 2px 4px #11071cb3, inset 0 -1px 0 #e7c2ff2e, inset 0 0 0 1px #200e2ea6; }
	.cast:disabled { --bezel: #7d6238; --bezel-hi: #cbb68a; --bezel-ink: #241608; --filigree: #52381759; color: #2b1b0bb8; text-shadow: 0 1px 0 #efe0bb52; }
	.cast:disabled .cast-plate { opacity: .78; background: linear-gradient(172deg, #a78d5f 0%, #73572d 48%, #3a2710 100%); }
	.cast:disabled .cast-face { background: linear-gradient(180deg, #b7a580, #967f54); box-shadow: inset 0 1px #efe0bb40, inset 0 -2px #36220a80; }
	.cast:disabled .cast-clasp { opacity: .45; filter: saturate(.45); }
	.cast.bonus-spin:disabled { color: #dec9eba6; text-shadow: 0 1px 2px #12071c99; }
	.cast.bonus-spin:disabled .cast-plate { background: linear-gradient(172deg, #987aad 0%, #624678 48%, #2e1b3c 100%); }
	.cast.bonus-spin:disabled .cast-face { background: linear-gradient(180deg, #4b3861, #2e1f3e); box-shadow: inset 0 1px #d7b2f533, inset 0 -2px #14082199; }
	.stacked {
		--command: 100%;
		grid-template-columns: minmax(0, 1fr);
		grid-template-rows: minmax(0, 1fr) 68px;
		gap: 3px;
		padding: 1px 5px;
	}
	.stacked.landscape, .stacked.in-bonus { grid-template-rows: minmax(0, 1fr) 41px; }
	.stacked.landscape .steps, .stacked.landscape .shortcuts, .stacked.in-bonus .shortcuts { grid-auto-flow: column; gap: 4px; }
	.stacked .ledger { border-inline-end: 0; border-bottom: 1px solid var(--rule); padding-inline-end: 0; }
	.stacked .payout { flex: 1 1 0; }
	.stacked .ledger, .stacked .station { gap: 4px; }
	.stacked .tool.info { width: 36px; height: 34px; }
	.stacked .audio { height: 34px; }
	.stacked .shortcuts { padding-inline: 2px; }
	.stacked .feature { gap: 3px; padding-inline: 4px; }
	.stacked .cast { flex-basis: clamp(59px, 19cqi, 84px); }
	.stacked .bet-value { padding-inline: 2px; }
	.stacked .petition-toggle img { width: 25px; }
	.stacked :global(.label) { font-size: 12px; letter-spacing: .012em; }
	.stacked :global(.amount) { font-size: clamp(16px, 4.2cqi, 18px); }
	.stacked .summary { margin-top: 2px; font-size: clamp(12px, 3.5cqi, 14px); line-height: 1.16; }
	.stacked .ledger :global(.label) { line-height: 1.12; }
	.stacked .ledger :global(.amount) { line-height: 1.1; }
	.stacked .ledger :global(.value) { gap: 2px; }
	.stacked .payout { padding-block: 0; }
	.tight .audio { display: none; }
	.compact:not(.tight) .ledger { gap: 3px; padding-inline-end: 2px; }
	.compact:not(.tight) :is(.info, .audio) { width: var(--tool); }
	.in-bonus.narrow .payout { flex: 1 1 0; }
	.in-bonus.narrow .tool.info { width: 32px; }
	.in-bonus.narrow :global(.amount) { font-size: .875rem; }
	.narrow .feature img { display: none; }
	.narrow .bet-value { padding-inline: 2px; }
	.narrow .cast { min-width: 46px; }
	@container (width < 720px) {
		.petition-toggle { flex-basis: 52px; padding: 2px 2px 3px; font-size: 12px; }
		.petition-toggle img { width: 26px; }
	}
	@container (width < 820px) {
		.dock:not(.stacked) .cast { flex-basis: 12cqi; font-size: 3.5cqi; }
		.dock:not(.stacked) .feature { font-size: clamp(13px, 1.95cqi, 16px); padding-inline: 6px; }
		.dock:not(.stacked) .feature img { display: none; }
		.dock:not(.stacked) .station { gap: 4px; }
		.dock:not(.stacked) .bet-value { padding-inline: 2px; }
	}
	@container (width < 580px) {
		.dock:not(.stacked) .cast { flex-basis: 56px; font-size: 20px; }
		.dock:not(.stacked) .feature { padding-inline: 4px; font-size: 12px; }
		.dock:not(.stacked) .ledger { gap: 3px; padding-inline-end: 2px; }
		.dock:not(.stacked) .tool.info { width: 32px; }
		.dock:not(.stacked) .ledger :global(.amount) { font-size: 14px; }
	}
	@container (width < 400px) {
		.stacked .station { gap: 3px; }
		.stacked .feature { grid-auto-flow: row; align-content: center; width: 55px; }
		.stacked .feature span { white-space: normal; }
		.stacked .cast { flex-basis: 58px; font-size: 20px; }
	}
	@container (width < 360px) {
		.stacked .feature img { display: none; }
		.stacked .petition-toggle { flex-basis: 49px; padding: 2px; font-size: 11px; }
		.stacked .feature { padding-inline: 2px; width: 49px; }
		.stacked .cast { flex-basis: 54px; }
		.stacked .shortcuts { padding-inline: 0; border: 0; }
		.stacked .station { gap: 2px; }
		.stacked .bet-value { padding-inline: 0; }
		.stacked .bet-value :global(.amount) { font-size: 15px; }
	}
	@media (hover: hover) {
		.tool:enabled:hover:not(:active) { filter: brightness(1.13); }
		.tool:enabled:not([aria-pressed='true']):hover:not(:active) { border-color: #d8ac6c; }
		.bet-value:enabled:hover:not(:active) { background: #432b476b; box-shadow: inset 0 0 0 1px #9c744259; }
		.feature:enabled:hover:not(:active), .petition-toggle:enabled:hover:not(:active) { filter: brightness(1.13); }
		.cast:enabled:not(.spinning):not(.bonus-spin):hover:not(:active) { --bezel: #e0a749; --bezel-hi: #fff8d4; }
		.cast:enabled:not(.spinning):not(.bonus-spin):hover:not(:active) .cast-plate { background: linear-gradient(172deg, #fff5c8 0%, #dfaa4a 32%, #824d16 78%, #47270a 100%); }
		.cast:enabled:not(.spinning):not(.bonus-spin):hover:not(:active) .cast-face { background: radial-gradient(115% 90% at 50% 14%, #fffff8 0%, #fff2cc 42%, #edd078 78%, #cc9634 100%); box-shadow: inset 0 1px #ffffff, inset 0 -3px 3px #854e0fa6, inset 0 0 0 1px #57310c8c; }
		.cast:enabled:not(.spinning):hover:not(:active) .cast-clasp { filter: drop-shadow(0 0 3px #5ef5be99); }
		.cast.bonus-spin:enabled:not(.spinning):hover:not(:active) .cast-face { background: radial-gradient(115% 90% at 50% 16%, #795b9d 0%, #523770 52%, #311d46 100%); }
		.cast.bonus-spin:enabled:not(.spinning):hover:not(:active) .cast-clasp { filter: drop-shadow(0 0 3px #e39effa6); }
		.cast.spinning:enabled:where(:not([aria-disabled='true'])):hover:not(:active) .cast-face { filter: brightness(1.08); }
	}
	@media (hover: hover) and (prefers-reduced-motion: no-preference) {
		.cast:enabled:where(:not([aria-disabled='true'])):hover:not(:active) { transform: translateY(-1px); }
	}
	.tool:enabled:active { transform: translateY(1px); filter: brightness(.92); box-shadow: inset 0 2px 5px #0f0711c4; }
	.bet-value:enabled:active { transform: translateY(1px); background: #311f3685; }
	.feature:enabled:active, .petition-toggle:enabled:active { transform: translateY(1px); filter: brightness(.9); box-shadow: inset 0 3px 6px #0f0711b8; }
	.cast:enabled:where(:not([aria-disabled='true'])):active { transform: translateY(2px); --bezel: #b07a2a; --bezel-hi: #f2da92; }
	.cast:enabled:where(:not([aria-disabled='true'])):active .cast-plate { background: linear-gradient(172deg, #c79545 0%, #8f5c1e 48%, #3c2108 100%); }
	.cast:enabled:where(:not([aria-disabled='true'])):active .cast-face { background: radial-gradient(115% 90% at 50% 35%, #eedaa0 0%, #d8ae4e 52%, #b07921 100%); box-shadow: inset 0 3px 5px #4e2a06b8, inset 0 -1px 0 #fff1c947, inset 0 0 0 1px #4c2a0aa6; }
	.cast.bonus-spin:enabled:where(:not([aria-disabled='true'])):active .cast-face { background: radial-gradient(115% 90% at 50% 35%, #4a3366 0%, #311f47 54%, #1d102c 100%); box-shadow: inset 0 3px 5px #11061cc7, inset 0 -1px 0 #e7c2ff2e, inset 0 0 0 1px #271138a6; }
	@media (prefers-reduced-motion: no-preference) {
		.casting-mark { animation: breathing .65s ease-in-out infinite alternate; }
		.cast.spinning:not(.bonus-spin) { animation: stamp-press .19s ease-out both; }
		.cast.spinning .cast-face::after { content: ''; position: absolute; inset: 0; background: linear-gradient(110deg, transparent 25%, #fff9c687, transparent 75%); animation: cast-light .32s ease-out both; pointer-events: none; }
	}
	@media (prefers-reduced-motion: reduce) {
		.cast, .cast-plate, .cast-face, .cast-clasp, .tool, .bet-value, .feature, .petition-toggle { transition: none; }
		.cast:enabled:where(:not([aria-disabled='true'])):active, .tool:enabled:active, .bet-value:enabled:active, .feature:enabled:active, .petition-toggle:enabled:active { transform: none; }
		.payout.highlighted :global(.amount) { animation: none; }
	}
	@keyframes breathing { to { opacity: .45; } }
	@keyframes stamp-press { 0%, 30% { transform: translateY(2px); } }
	@keyframes cast-light { from { transform: translateX(-100%); } to { transform: translateX(100%); } }
	.counting .payout :global(.amount) { color: #ccbda2; animation: none; }
	.counting .station { filter: brightness(.78); }
	.stacked.landscape { gap: 2px; }
	.stacked.landscape .summary { margin-top: 2px; font-size: 13px; }
	.stacked.landscape .ledger :global(.amount) { line-height: 1.22; }
	.stacked.landscape .tool { width: 38px; height: 38px; }
	.stacked:not(.landscape) .ledger .tool { width: 38px; height: 39px; }
	@container (width >= 366px) {
		.stacked:not(.landscape) .station .tool { width: 39px; }
	}
	@media (prefers-reduced-motion: no-preference) {
		.payout.adding { animation: receive .36s ease-out both; }
	}
	.stacked.roomy { grid-template-rows: minmax(0, 1fr) 90px; }
	.stacked.roomy .station .tool, .stacked.roomy .ledger .tool { width: 44px; height: 44px; }
	.stacked.roomy .station { gap: 3px; }
	.stacked.roomy .bet-value { padding-inline: 0; }
	.stacked.roomy .cast { flex-basis: 60px; }
	.stacked.roomy .shortcuts { padding-inline: 1px; }
	.stacked.roomy .feature, .stacked.roomy .petition-toggle { font-size: 12px; }
	.stacked.roomy .feature img { display: block; }
	@keyframes receive {
		0%, 100% { box-shadow: none; }
		54% { box-shadow: inset 3px 0 #f7d891, inset 13px 0 16px #cb983731; }
	}
</style>