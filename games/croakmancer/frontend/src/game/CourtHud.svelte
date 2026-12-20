<script lang="ts">
	import type { SlotController } from 'studio-slot-game';
	import { anchorAction, courtOf, SEGMENT } from './court.svelte';
	import { wheelStage } from './spell-wheel';
	import { aperture, asset, courtColumns } from './presentation';
	import { clearance, seatDial, splitHeader, throne } from './throne';
	import { triggerTable, candlesFor } from './rules';
	import BoardArchitecture from './BoardArchitecture.svelte';
	import BoardLegend from './BoardLegend.svelte';
	import BonusRail from './BonusRail.svelte';
	import MatchLight from './MatchLight.svelte';
	import SpellWheelHud from './SpellWheelHud.svelte';
	import TreasuryFlight from './TreasuryFlight.svelte';
	import Croakus from './Croakus.svelte';

	const { controller: c }: { controller: SlotController } = $props();
	const court = courtOf(c.view);
	const anchor = anchorAction(court);
	const t = (key: string, v?: Record<string, string | number>) => c.i18n?.t(key, v) ?? key;
	const trigger = triggerTable()[0];
	const columns = c.config.game.board.reels;
	const rows = $derived(court.rows || c.config.game.board.rows[0]);
	const layout = $derived(c.ui.layout);
	const bonus = $derived(c.view.scene === 'free');
	const board = $derived(layout ? aperture(layout, columns, rows, bonus) : null);
	const portrait = $derived(layout?.orientation === 'portrait');
	const spread = $derived(layout && courtColumns(layout));
	const portraitCounterWidth = $derived(layout && board ? Math.min(board.dock.width, Math.max(150, Math.min(232, layout.width * .5))) : 0);

	const croakusTop = $derived(layout ? layout.height * (portrait
		? bonus ? layout.compact ? .096 : .083 : layout.compact ? .068 : .085
		: spread ? .185 : .155) : 0);

	const spinsLeft = $derived(c.view.freeSpins ? Math.max(0, c.view.freeSpins.total - c.view.freeSpins.current) : null);
	const reading = $derived(court.matches.length > 0 && !c.ui.reelsMoving);
	const caption = $derived(t('cascadeCount', { count: court.chainDepth }));
	const hues: Record<string, string> = {
		fireball: '#ff892c', transmute: '#cc8cff', toadStorm: '#5de6ad',
		L1: '#ff6852', L2: '#6ebcff', L3: '#7afab3', L4: '#ffce75', L5: '#88daff',
	};
	const card = $derived(court.card);
	const reflection = $derived.by(() => {
		if (card) return hues[card.spell];
		if (reading) return hues[court.matches[0].symbol] ?? '#8cfada';
	});
	const source = $derived(court.matchCells.length ? (court.matchCells.reduce((sum, cell) => sum + cell.reel + .5, 0) / court.matchCells.length / columns) * 100 : 50);
	const shownStage = $derived(Math.max(1, court.stage));

	const symbolArt = (id: string) => asset(`symbols/${id}.png`);
	const symbolName = (id: string) => c.config.game.symbols.find((s) => s.id === id)?.name ?? id;

	let wordmark = $state<HTMLImageElement>();
	let titleBottom = $state(0);
	let counterHeight = $state(0);
	$effect(() => {
		if (!wordmark || !layout) return;
		const logo = wordmark;
		const scene = bonus;
		const measure = () => {
			if (scene === bonus && logo.isConnected) titleBottom = logo.offsetTop + logo.offsetHeight;
		};
		const observer = new ResizeObserver(measure);
		observer.observe(logo);
		measure();
		return () => observer.disconnect();
	});
	const wheelSize = $derived(layout ? Math.max(28, Math.min(layout.height * .073, layout.width * (portrait ? .16 : .06))) : 0);
	const header = $derived(portrait && board && layout ? splitHeader(board, layout.width, portraitCounterWidth, wheelSize, bonus) : null);

	const wheelSlot = $derived.by(() => {
		if (!board || !layout) return null;
		if (header) return header.slot;
		const size = wheelSize;
		if (portrait) {
			const space = board.dock.width - portraitCounterWidth;
			const slot = Math.min(size, Math.max(22, space - 8));
			return { x: board.dock.x + Math.max(4, space - slot - 6), y: Math.max(8, board.envelopeTop - slot - 24), size: slot };
		}
		return {
			x: board.x + (board.width - size) / 2,
			y: Math.max(8, board.envelopeTop - size - 10),
			size,
		};
	});
	const wheelBox = $derived.by(() => {
		if (!board || court.wheel.mode !== 'big') return wheelSlot;
		const { size, y } = wheelStage(board.width, board.height);
		return { x: board.x + (board.width - size) / 2, y: board.y + y, size };
	});
	const mounting = $derived.by(() => {
		if (!layout || !board) return null;
		const { width, height } = layout;
		const top = portrait && !header ? Math.max(croakusTop, titleBottom + 4) : croakusTop;
		const scene = { width, height, portrait, top, support: spread?.support, header };
		const seat = throne(board, scene, bonus);
		const right = portrait ? bonus && wheelSlot ? wheelSlot.x : width : board.dock.x;
		const floor = portrait ? board.envelopeTop : board.dock.top;
		const other = portrait ? null : aperture(layout, columns, c.config.game.board.rows[0], !bonus);
		const limit = other ? clearance(throne(other, scene, !bonus), other.dock.x, false) : header ? header.lane / 2 : Infinity;
		const title = header ? 0 : titleBottom || height;
		return { seat, dial: seatDial(seat, height, right, title, floor, portrait, limit) };
	});
</script>

{#if board && layout}
	<BoardArchitecture {board} {columns} {rows} opening={court.opening} {bonus} {reflection} {source}
		reflectionKey={card ?? court.matches} turbo={c.ui.turbo} />

	{#if mounting}
		<Croakus {court} {portrait} {bonus} width={layout.width} height={layout.height} {board}
			seat={mounting.seat} dial={mounting.dial} turbo={c.ui.turbo} />
	{/if}

	<div class="court-hud" class:fast={c.ui.turbo} class:split={!!header} class:portrait class:bonus class:spread={Boolean(spread)}
		style:--title-x={header ? `${header.titleX}px` : undefined} style:--edge={header ? `${header.edge}px` : undefined}
		style:--counter-height={header && counterHeight ? `${counterHeight}px` : undefined}
		style:--meter-inset={header ? `${header.meterInset}px` : undefined}
		style:--board-x={`${board.x}px`}
		style:--frame-bottom={`${board.y + board.height + board.rail + board.rim}px`} style:--frame-x={`${board.dock.x}px`}
		style:--frame-w={`${board.dock.width}px`} style:--envelope-top={`${board.envelopeTop}px`}
		style:--portrait-counters={`${portraitCounterWidth}px`}>
		<img bind:this={wordmark} class="logo" src={asset('branding/royal-wordmark.webp')} alt={c.config.game.title} />
		{#if header && !bonus}
			<svg class="finial" viewBox="0 0 260 20" aria-hidden="true" fill="none">
				{#each [1, -1] as side (side)}
					<g transform={`translate(130 10) scale(${side} 1)`}>
						<path fill="#c09051" d="M12 0 49-1.4 126 0 49 1.4Z" />
						<path stroke="#f3d28a" d="M6 0Q15 -8 23 -4T37 -2 M8 0Q19 8 23 3Q24 1 20 2" />
						<path fill="#ffecad" d="M42 0 47 -2.6 52 0 47 2.6Z" />
					</g>
				{/each}
				<path fill="#225d44" stroke="#eabe75" stroke-width="1.6" d="M130 2 137 10 130 18 123 10Z" />
				<path fill="#99ffcd" d="M130 4 130 10 125 10Z" />
			</svg>
		{/if}
		{#if !bonus && !court.takeover && !court.tribute && (portrait || board.envelopeTop >= (reading ? 30 : 46))}
			<BoardLegend {board} {portrait} {reading} {caption} matches={court.matches} matchAmount={court.matchAmount}
				chainDepth={court.chainDepth} money={c.money} {t} {symbolArt} {symbolName} {trigger} />
		{/if}
		{#if court.seal}
			<div class="seal" class:refill={court.matchCells.length > 0} aria-hidden="true" style:left={`${board.x}px`} style:top={`${board.y}px`}
				style:width={`${board.width}px`} style:--unit={`${board.cell}px`}>
				{#if court.seal.sweep < 1}
					<b style:left={`${court.seal.sweep * 100}%`} style:opacity={Math.sin(Math.PI * court.seal.sweep)}></b>
				{/if}
				{#each court.seal.marks as mark}
					<i style:left={`${mark.reel * board.cell}px`} style:top={`${mark.row * board.cell}px`}
						style:opacity={1 - mark.age} style:transform={`scaleX(${.48 + mark.age * .52})`}></i>
				{/each}
			</div>
		{/if}
		<MatchLight {court} {board} />

		<SpellWheelHud {court} {board} {layout} {bonus} {portrait} split={!!header} compact={layout.compact}
			fast={c.ui.turbo} {reading} {caption} {wheelBox} money={c.money} {t} {symbolArt} {symbolName} />

		<!-- Short explanations of why something happened -->
		{#if court.callout}
			{#key court.callout.key}
				<div class="callout {court.callout.tone}" use:anchor={'callout'} style:left={`${board.x + board.width / 2}px`} style:top={`${board.y + board.height * 0.16}px`}>{court.callout.text}</div>
			{/key}
		{/if}

		{#if court.equation}
			{@const eq = court.equation}
			{@const complete = eq.shown === eq.terms.length}
			<div class="equation" class:complete use:anchor={'equation'} style:left={`${board.x + board.width / 2}px`} style:top={`${board.y + board.height * .29}px`}>
				<div class="tally-heading" data-tally>
					<img src={asset(`ui/W1/icon_${SEGMENT.toadStorm}_2x.png`)} alt="" />{t('toadTally')}
				</div>
				<div class="terms">
					{#each eq.terms as part, i (i)}
						{#if i > 0}<span class="plus" aria-hidden={eq.shown <= i}>+</span>{/if}
						<span class="term" class:reserve={eq.hoard && i === eq.terms.length - 1} class:waiting={eq.shown <= i} use:anchor={`term-${i}`}>
							<span class:hidden={eq.shown <= i}>{part}</span>
						</span>
					{/each}
				</div>
				<div class="formula">
					<span class="base-value">{eq.base}</span>
					<span class:hidden={!complete}>× {eq.multiplier}</span>
					<span class="result" class:hidden={!complete}>= {eq.result}</span>
				</div>
			</div>
		{/if}

		{#if bonus}
			<BonusRail {court} {spinsLeft} {reading} {caption} {portrait} split={!!header} compact={layout.compact}
				{shownStage} money={c.money} {t} bind:counterHeight />
		{/if}

		{#if court.transfer}
			<TreasuryFlight {court} transfer={court.transfer} label={t('royalHoard')} value={`+${c.money(court.transfer.amount)}`} />
		{/if}

		<!-- Deliberate flights: plates to the equation, flames to candles, spin win into the total -->
		{#each court.flights as f (f.id)}
			<div class="flight {f.kind}" style:opacity={f.opacity}
				style:transform={`translate3d(${f.x}px, ${f.y}px, 0) translate(-50%, -50%) scale(${f.scale})`}>{f.text}</div>
		{/each}

		{#if court.banner}
			{@const change = court.banner}
			{@const visible = Math.min(1, change.p * 9, (1 - change.p) * 9)}
			<div class="stage-banner" data-stage={change.stage}
				style:width={portrait ? '100%' : `${board.dock.x + board.dock.width}px`} style:opacity={visible}
				style:top={`${board.y + board.height / 2}px`} style:--lift={change.still ? 0 : 1 - visible}>
				<small>{t('backfireCandles')} · {candlesFor(change.stage)}</small>
				<h2>{t('stageBanner', { stage: change.stage, name: t(`stageName${change.stage}`) })}</h2>
				<div class="chips">{#each change.rewards as line (line)}<span>{line}</span>{/each}</div>
			</div>
		{/if}
	</div>
{/if}

<style>
	.seal { position: absolute; z-index: 7; pointer-events: none; }
	.seal b, .seal i { position: absolute; width: var(--unit); height: 3px; background: linear-gradient(90deg, transparent, #ffbf56 30%, #fff6cc, #ffbf56 70%, transparent); }
	.seal b { top: -5px; margin-left: calc(var(--unit) * -.5); filter: drop-shadow(0 0 4px #ffc462); }
	.seal b::after { content: ''; position: absolute; left: 50%; width: 11px; height: 11px; top: -5px; transform: rotate(45deg); background: #fff6d1; border: 1px solid #c9863d; box-shadow: 0 0 10px #ffcd61; }
	.seal i { margin-top: -4px; will-change: transform, opacity; }
	.seal i::before { content: ''; position: absolute; inset: calc(var(--unit) * -.27) 0 0; background: radial-gradient(ellipse at bottom, #ffb54483, transparent 70%); }
	.seal.refill i {
		height: 2px;
		background: linear-gradient(90deg, transparent, #84f8c7 35%, #fffce5, #84f8c7 65%, transparent);
	}
	.seal.refill i::before {
		background: radial-gradient(ellipse at bottom, #39eaa174, transparent 68%);
	}
	.seal.refill i::after {
		content: ''; position: absolute; left: 50%; top: 50%; width: 6px; height: 6px;
		transform: translate(-50%, -50%) rotate(45deg); background: #fff2ac;
	}
	@media (prefers-reduced-motion: reduce) { .seal { display: none; } }

	.spread .logo { left: var(--court-edge); width: var(--support-width); top: 7%; }
	.court-hud { position: absolute; z-index: 3; inset: 0; pointer-events: none; color: #ffe6ae; --gold: #ffe4a3; --gold-2: #d9a948; --emerald: #153a31; --ink: #100907;
		--ease-pop: cubic-bezier(.3, 1.6, .5, 1); font-family: 'Cinzel', Georgia, serif; }
	.court-hud.bonus {
		--hud-inset: clamp(8px, 2.5vw, 48px);
		--hud-gap: clamp(6px, 1.15dvh, 14px);
		--hud-gutter: clamp(10px, 1.15vw, 22px);
		--hud-start: calc(var(--frame-x) + var(--frame-w) + var(--hud-gutter));
		--wordmark-width: calc(var(--frame-x) - var(--hud-inset) - var(--hud-gutter));
		--wordmark-top: max(8px, 3dvh);
		--wordmark-height: clamp(24px, 8.5dvh, 100px);
	}
	.bonus:not(.portrait) .logo { left: var(--hud-inset); top: var(--wordmark-top); width: var(--wordmark-width); height: var(--wordmark-height); max-height: none; object-position: left center; }
	.bonus:not(.portrait)::before { content: ''; position: absolute; inset: 0 0 0 var(--hud-start); background: radial-gradient(ellipse at 45% 48%, #100f1799, transparent 76%); }
	.court-hud :is(h2, small, span) { text-shadow: 0 2px 2px var(--ink); }
	.logo { position: absolute; left: 2%; top: 2.7%; width: min(28vw, calc(var(--board-x) - 4vw)); height: auto; max-height: 12%; object-fit: contain; object-position: center; }
	h2 { margin: 0; font-family: var(--ui-font); font-weight: 700; color: var(--gold); letter-spacing: .03em; }

	.callout { position: absolute; z-index: 7; transform: translate(-50%, -50%); padding: 10px 22px; border-radius: 999px; white-space: nowrap; font-family: 'Cinzel Decorative', Georgia, serif; font-weight: 700;
		font-size: clamp(15px, 1.55vw, 30px); animation: callout-in 1.3s var(--ease-pop) both; box-shadow: 0 8px 20px #000b; }
	.callout.gold { background: linear-gradient(#3a2a0ff0, #20160af0); border: 2px solid #f1c86a; color: var(--gold); }
	.callout.grey { background: linear-gradient(#2c2a30f0, #19181cf0); border: 2px solid #8b8790; color: #ece6dc; }
	.callout.green { background: linear-gradient(#173f33f0, #0c231cf0); border: 2px solid #79d69a; color: #d9ffe3; }

	.equation {
		position: absolute; z-index: 7; transform: translate(-50%, -50%); box-sizing: border-box;
		width: min(16em, 94vw, max(260px, var(--frame-w))); padding: .4em .64em .48em;
		border: 2px solid #d59c56; border-radius: .85em .23em;
		background: radial-gradient(ellipse at top, #245751, transparent 72%), linear-gradient(#122a30, #140f1e 89%);
		box-shadow: inset 0 0 0 2px #1d101a, inset 0 0 0 3px #c594547f, 0 2px #63351b, 0 8px 16px #08030ccb;
		font: 750 clamp(16px, 2.85vmin, 30px)/1.2 var(--ui-font-body); font-variant-numeric: tabular-nums;
		color: var(--gold); animation: card-in .24s var(--ease-pop) both;
	}
	.bonus:not(.portrait) .equation {
		--tally-width: min(16em, 94vw, max(204px, var(--frame-w)));
		width: var(--tally-width);
		margin-left: min(0px, (var(--frame-w) - var(--tally-width)) / 2);
		animation-timing-function: ease-out;
	}
	.equation > div { display: flex; justify-content: center; align-items: center; flex-wrap: wrap; gap: .15em .32em; }
	.equation span { white-space: nowrap; }
	.tally-heading { font: 800 1em/1 var(--ui-font-marquee); letter-spacing: .06em; text-transform: uppercase; text-shadow: 0 2px #301b21; }
	.tally-heading::before, .tally-heading::after { content: ''; flex: 1; height: 3px; border-block: 1px solid #c8a16499; }
	.tally-heading img { width: 1.42em; aspect-ratio: 1; border-radius: 50%; box-shadow: 0 0 0 1px #d7af6c; background: #092120; }
	.terms { margin: .32em 0; font-size: max(14px, .9em); }
	.term {
		position: relative; padding: .09em .38em; border-radius: .34em; min-width: 1em; text-align: center;
		color: #fff6d8; background: linear-gradient(#85471f, #4d2514); border: 1px solid #f9c268;
		box-shadow: inset 0 1px #ffde8877, 0 2px 2px #0d0919; text-shadow: 0 1px 2px #120711;
	}
	.term.reserve { background: #104437; color: #aef5cc; border-color: #80d7b5; }
	.term.waiting { background: #100e1c; border-color: #b78f5c; box-shadow: inset 0 2px 5px #050410; }
	.term.waiting::before { content: ''; position: absolute; inset: 0; margin: auto; width: .38em; height: .38em; border: 1px solid #d1af75; transform: rotate(45deg); }
	.plus[aria-hidden='true'] { color: #ae9368; }
	.equation .formula { position: relative; padding-top: .28em; border-top: 1px solid #dfb86c66; }
	.equation:not(.complete) .base-value { position: absolute; left: 50%; transform: translateX(-50%); }
	.equation .result { font-size: max(24px, 1.25em); color: #fff5d5; text-shadow: 0 2px #854e2d; }
	@media (prefers-reduced-motion: no-preference) {
		.term:not(.waiting) { animation: seat-plate .26s ease-out; }
		.complete .result { animation: seat-plate .34s ease-out; }
		.complete .tally-heading img { animation: bump .32s var(--ease-pop); }
		.fast .term:not(.waiting), .fast .complete .result, .fast .complete .tally-heading img { animation-duration: .16s; }
	}
	@keyframes seat-plate {
		from { transform: perspective(180px) rotateX(-60deg) translateY(-12%); }
		64% { transform: perspective(180px) rotateX(9deg) translateY(4%); }
	}
	@media (max-height: 440px) and (orientation: landscape) {
		.equation { padding: .24em .45em; margin-top: 10px; }
		.terms { margin: .12em 0; }
		.equation .formula { padding-top: .08em; }
	}
	.hidden { visibility: hidden; }

	.flight { position: absolute; left: 0; top: 0; z-index: 8; pointer-events: none; font-family: 'Cinzel Decorative', Georgia, serif; font-weight: 700; white-space: nowrap; }
	.flight.plate { padding: 2px 10px; border-radius: 5px; background: linear-gradient(#9a6a35, #5e3b19); border: 2px solid #f1c86a; color: #fff1c4; font-size: clamp(16px, 1.5vw, 30px); box-shadow: 0 0 16px #ffcf6a99; }
	.flight.hoard { padding: 2px 10px; border-radius: 5px; background: #173f33; border: 2px solid #9dffb4; color: #d9ffe3; font-size: clamp(16px, 1.5vw, 30px); box-shadow: 0 0 16px #79d69a99; }
	.flight.flame { width: 22px; height: 30px; border-radius: 50% 50% 45% 45% / 62% 62% 38% 38%; background: radial-gradient(circle at 50% 70%, #fff6c8, #ffc24a 40%, #ff7a1a 70%, transparent 72%); box-shadow: 0 0 18px #ffb347; }
	.flight.spark { width: 16px; height: 22px; background: #ffe7a2;
		clip-path: polygon(50% 0, 61% 39%, 100% 50%, 61% 61%, 50% 100%, 39% 61%, 0 50%, 39% 39%); }

	.stage-banner {
		--aura: #0b6149; --foil: #99ffcf; --depth: #10352b;
		position: absolute; z-index: 9; left: 0; box-sizing: border-box; text-align: center;
		transform: translateY(calc(-50% + var(--lift) * 12px));
		padding: clamp(12px, 2.4vh, 36px) 2vw;
		background: radial-gradient(ellipse at 50% 0, var(--aura), transparent 65%),
			linear-gradient(90deg, #100f17a6, var(--depth) 29%, #100f17 70%, #100f1799);
		border-block: 3px double #d8b970; box-shadow: inset 0 1px 0 #291518, 0 10px 30px #08050ea8;
	}
	.stage-banner[data-stage="2"] { --aura: #6a3d8b; --foil: #ffce79; --depth: #311b3c; }
	.stage-banner[data-stage="3"] { --aura: #9d263c; --foil: #ffda84; --depth: #43111e; }
	.stage-banner small { font: 700 clamp(10px, 1.35vmin, 18px)/1.2 var(--ui-font-body); letter-spacing: .19em; text-transform: uppercase; color: var(--foil); }
	.stage-banner h2 { margin: .12em 0 .2em; font: 900 clamp(24px, min(7.5vw, 8vh), 88px)/1 var(--ui-font-marquee); color: #fff1c9; text-transform: uppercase; text-shadow: 0 3px #744022, 0 6px 12px #050306; }
	.stage-banner .chips { display: flex; justify-content: center; flex-wrap: wrap; gap: .5em; font: 650 clamp(12px, 2vmin, 22px)/1.25 var(--ui-font-body); }
	.stage-banner .chips span { padding: .28em .55em; border-radius: .44em .1em; border: 1px solid var(--foil); background: #150e19c9; color: var(--foil); }

	.portrait .logo { left: 50%; transform: translateX(-50%); width: 85%; height: auto; top: clamp(1%, calc(var(--envelope-top) - 23% - 12.5vw - 15px), 3%); }
	.portrait.bonus .logo { top: 2%; max-height: 7%; }
	@media (max-height: 740px) {
		.portrait.bonus .logo { max-height: 5.2%; top: 1%; }
	}
	.portrait .equation { font-size: clamp(16px, 4.6vw, 23px); }
	.portrait .equation .result { font-size: 1.28em; }
	.portrait .callout { font-size: 14px; }
	.portrait.split .logo, .finial {
		position: absolute; left: var(--title-x); width: calc(100% - var(--title-x) - var(--edge));
		top: calc(var(--envelope-top) * .42); transform: translateY(-50%); max-height: calc(var(--envelope-top) * .65);
	}
	.finial { top: calc(var(--envelope-top) * .78); max-height: calc(var(--envelope-top) * .17); filter: drop-shadow(0 2px 2px #130a08); }
	.portrait.split.bonus { --tag-space: 26px; }
	.portrait.split.bonus .logo {
		top: 4px; transform: none; max-height: none;
		height: max(16px, calc(var(--envelope-top) - var(--counter-height, 74px) - var(--tag-space) - 9px));
	}
	@media (max-height: 740px) {
		.portrait.split.bonus { --tag-space: 24px; }
	}

	@keyframes card-in { from { opacity: 0; transform: translate(-50%, -50%) scale(.82); } to { opacity: 1; transform: translate(-50%, -50%) scale(1); } }
	@keyframes callout-in { 0% { opacity: 0; transform: translate(-50%, -30%) scale(.85); } 14% { opacity: 1; transform: translate(-50%, -50%) scale(1); } 100% { opacity: 1; transform: translate(-50%, -50%) scale(1); } }
	@keyframes bump { 0% { transform: scale(1); } 40% { transform: scale(1.18); } 100% { transform: scale(1); } }
	@media (prefers-reduced-motion: reduce) {
		.callout, .equation, .stage-banner, .equation .term, .equation .result { animation: none !important; }
		.equation, .callout { transform: translate(-50%, -50%); }
	}
</style>
