<script lang="ts">
	import type { SlotController } from 'studio-slot-game';
	import { courtOf, SEGMENT } from './court.svelte';
	import { wheelIcons, wheelStage } from './spell-wheel';
	import { aperture, asset, courtColumns } from './presentation';
	import { clearance, seatDial, splitHeader, throne } from './throne';
	import { minWinCount, triggerTable, candlesFor, spellEffect, stageRewards, stages, M } from './rules';
	import MatchLight from './MatchLight.svelte';
	import Reliquary from './Reliquary.svelte';
	import TreasuryFlight from './TreasuryFlight.svelte';
	import Croakus from './Croakus.svelte';

	const { controller: c }: { controller: SlotController } = $props();
	const court = courtOf(c.view);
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
	const reflection = $derived.by(() => {
		if (card) return hues[card.spell];
		if (reading) return hues[court.matches[0].symbol] ?? '#8cfada';
	});
	const source = $derived(court.matchCells.length ? (court.matchCells.reduce((sum, cell) => sum + cell.reel + .5, 0) / court.matchCells.length / columns) * 100 : 50);
	const shownStage = $derived(Math.max(1, court.stage));

	const symbolArt = (id: string) => asset(`symbols/${id}.png`);
	const symbolName = (id: string) => c.config.game.symbols.find((s) => s.id === id)?.name ?? id;

	/** Register a HUD element as a flight anchor. */
	function anchor(node: HTMLElement, name: string) {
		court.anchors[name] = node;
		function release() {
			if (court.anchors[name] === node) delete court.anchors[name];
		}
		return {
			update(next: string) {
				if (next === name) return;
				release();
				name = next;
				court.anchors[name] = node;
			},
			destroy: release,
		};
	}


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

	// A resize moves the whole stage, not just the wheel. Finish any CSS flight
	// to the new anchor before the browser paints a frame in the old position.
	function pinWheel(node: HTMLElement, _layout: typeof layout) {
		return {
			update() {
				queueMicrotask(() => {
					for (const animation of node.getAnimations()) {
						if (animation instanceof CSSTransition && animation.transitionProperty === 'transform') animation.finish();
					}
				});
			},
		};
	}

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
	const WHEEL_ART_SIZE = 448;
	const rimArt = asset('ui/W1/rim_spokes_hub_2x.png');
	const card = $derived(court.card);
</script>

{#if board && layout}
	<div class="architecture" aria-hidden="true" style:left={`${board.x}px`} style:top={`${board.y}px`} style:width={`${board.width}px`} style:height={`${board.height}px`}
		style:--rail={`${board.rail}px`} style:--rim={`${board.rim}px`} style:--cols={columns} style:--rows={rows} style:--opening={`${court.opening * board.cell}px`} class:enchanted={bonus}>
		<div class="slate">
			{#each Array(rows * columns) as _, index (index)}
				<span class:alternate={(Math.floor(index / columns) + index % columns) % 2 === 1}></span>
			{/each}
		</div>
		<div class="frame">
			{#if reflection && !c.ui.turbo}
				{#key card ?? court.matches}
					<i class="bounce-light" style:--hue={reflection} style:--source={`${source}%`}></i>
				{/key}
			{/if}
			{#each [0,1,2,3] as corner}
				<svg class="filigree" viewBox="0 0 48 48" style:--corner={corner}>
					<path fill="#311b18" stroke="#d99d53" d="M2 42V2H42L31 9H17L9 17V31Z" />
					<path fill="#ffd37b" d="M6 36V6H36L22 8H11L8 11V22Z" />
					<path fill="#8b552e" stroke="#ffe193" d="M1 10L10 1L19 10L10 19Z"/>
					<path fill="currentColor" d="M4 10L10 4L16 10L10 16Z"/>
					<path fill="white" opacity=".7" d="M4 10L10 4V10Z"/>
				</svg>
			{/each}
		</div>
	</div>

	{#if mounting}
		<Croakus {court} {portrait} {bonus} width={layout.width} height={layout.height} {board}
			seat={mounting.seat} dial={mounting.dial} turbo={c.ui.turbo} />
	{/if}

	<div class="court-hud" class:fast={c.ui.turbo} class:split={!!header} class:portrait class:bonus class:spread={Boolean(spread)} class:compact={layout.compact}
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
				{#each [1, -1] as side}
					<g transform={`translate(130 10) scale(${side} 1)`}>
						<path fill="#c09051" d="M12 0 49-1.4 126 0 49 1.4Z"/>
						<path stroke="#f3d28a" d="M6 0Q15 -8 23 -4T37 -2 M8 0Q19 8 23 3Q24 1 20 2"/>
						<path fill="#ffecad" d="M42 0 47 -2.6 52 0 47 2.6Z"/>
					</g>
				{/each}
				<path fill="#225d44" stroke="#eabe75" stroke-width="1.6" d="M130 2 137 10 130 18 123 10Z"/>
				<path fill="#99ffcd" d="M130 4 130 10 125 10Z"/>
			</svg>
		{/if}
		{#if !bonus && !court.takeover && !court.tribute && (portrait || board.envelopeTop >= (reading ? 30 : 46))}
			<div class="legend" class:reading style:left={`${board.dock.x}px`} style:width={`${board.dock.width}px`}
				style:top={`${portrait ? board.dock.top - 37 : board.envelopeTop / 2}px`}
				style:height={`${portrait ? 52 : Math.min(62, board.envelopeTop - 10)}px`}>
				{#each [1, -1] as side}
					<svg class="flourish" viewBox="0 0 136 32" aria-hidden="true" fill="none" class:mirror={side < 0}>
						<path d="M0 16 76 14 94 16 76 18Z M42 12Q74 9 83 13Z M42 20Q74 23 83 19Z" fill="#d7a250"/>
						<path d="M62 16Q84 16 93 8C105 -2 113 11 102 9M62 16Q84 16 93 24C105 34 113 21 102 23" stroke="#ffc973" stroke-width="1.5"/>
						<path d="M89 16Q108 13 114 4L126 16 114 28Q108 19 89 16Z" fill="#643916" stroke="#ffd88b"/>
						<path d="M101 16L114 9 121 16 114 23Z" fill="currentColor"/>
						<path d="M101 16L114 9V16Z M128 16L132 12 136 16 132 20Z" fill="#fff7bc"/>
					</svg>
				{/each}
				{#if reading}
					{#key court.matches}
						<div class="inscription sequence" class:several={court.matches.length > 1} class:royal={court.chainDepth >= 3}>
							<strong>{caption}</strong>
							{#if court.matches.length > 1}
								<em>+{c.money(court.matchAmount)}</em>
								<div class="parts">
									{#each court.matches as group}
										<span><img src={symbolArt(group.symbol)} alt={symbolName(group.symbol)} />{group.count}<b>{c.money(group.amount)}</b></span>
									{/each}
								</div>
							{:else}
								{@const group = court.matches[0]}
								<span><img src={symbolArt(group.symbol)} alt={symbolName(group.symbol)} />{group.count}<b>+{c.money(group.amount)}</b></span>
							{/if}
						</div>
					{/key}
				{:else}
					<div class="inscription">
						<strong>{t('matchHint', { count: minWinCount })}</strong>
						{#if trigger}<span><img src={symbolArt('S')} alt={symbolName('S')} />{t('triggerHint', { count: trigger.books })}</span>{/if}
					</div>
				{/if}
			</div>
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

		<!-- Board dim while the wheel is cast over it -->
		<div class="dim" class:on={court.wheel.mode === 'big'} style:left={`${board.x}px`} style:top={`${board.y}px`} style:width={`${board.width}px`} style:height={`${board.height}px`} use:anchor={'board'}></div>

		<!-- Spell Wheel: hidden in the base game; still and dim until a spellCast; spins once per cast. -->
		{#if wheelBox && bonus}
			<div class="wheel" class:shown={bonus && court.wheel.mode !== 'hidden'} class:big={court.wheel.mode === 'big'} class:lit={court.wheel.lit}
				data-spell={court.wheel.lit ? court.wheel.segment : undefined}
				role="img" aria-label={court.wheel.lit && court.lastSpell ? `${t('hexWheel')}: ${t(`spell_${court.lastSpell}`)}` : t('hexWheel')} use:anchor={'wheel'} use:pinWheel={layout}
				style:--art-size={`${WHEEL_ART_SIZE}px`} style:--wheel-travel={c.ui.turbo ? '180ms' : '380ms'}
				style:transform={`translate(${wheelBox.x}px, ${wheelBox.y}px) scale(${wheelBox.size / WHEEL_ART_SIZE})`}>
				<svg class="rosette" viewBox="-224 -224 448 448" fill="none" aria-hidden="true">
					<circle r="228" fill="#201226" stroke="#9a632b" stroke-width="4" />
					<circle r="225" stroke="#ffe1a3" stroke-width="2" />
					<circle r="219" stroke="var(--glass)" stroke-dasharray="1 9.918" stroke-width="6" />
					{#each Array(16) as _, i}
						<g transform={`rotate(${i * 22.5})`} stroke="#d3a355" stroke-width="1.5">
							<path d="M-43 -222 Q-14 -229 0 -251 Q14 -229 43 -222 Q0 -233 -43 -222Z" fill="#321d32"/>
							<path d="M-22 -229 Q-8 -235 0 -246 Q8 -235 22 -229" stroke="#fff0b3" />
							<path d="M0 -245 L7 -235 0 -226 -7 -235Z" fill="var(--glass)" />
							<path d="M0 -244V-235H-6Z" fill="#fff7df" stroke="none" />
						</g>
					{/each}
				</svg>
				<div class="rotor" style:transform={`rotate(${court.wheel.angle}deg)`}>
					<div class="enamel"></div>
					{#if court.wheel.segment}
						<img class="flare" src={asset(`ui/W1/flare_${court.wheel.segment}_glow_2x.png`)} alt=""
							style:opacity={court.wheel.lit ? .75 : 0} />
					{/if}
					{#each wheelIcons as icon (icon.segment)}
						<img class="wheel-icon" class:chosen={court.wheel.segment === icon.segment} src={asset(`ui/W1/icon_${icon.segment}_2x.png`)} alt=""
							style:left={`${icon.x - 56}px`} style:top={`${icon.y - 56}px`}
							style:transform={`rotate(${-court.wheel.angle}deg) ${icon.segment === 'fireball' ? 'translate(4px, -5px) scale(.84)' : icon.segment === 'smoke' ? 'translateX(-1.5px) scale(.94)' : ''}`} />
					{/each}
					<img class="spokes" src={rimArt} alt="" />
				</div>
				<div class="seat"></div>
				<img class="rim" src={rimArt} alt="" />
				<img class="hub" src={rimArt} alt="" />
				<svg class="pointer" viewBox="0 0 448 448" aria-hidden="true">
					<defs>
						<linearGradient id="w1-brass">
							<stop stop-color="#7a3819"/><stop offset=".29" stop-color="#ffd970"/><stop offset=".47" stop-color="#fff3b1"/><stop offset=".54" stop-color="#db8833"/><stop offset=".85" stop-color="#ffe895"/><stop offset="1" stop-color="#9b5026"/>
						</linearGradient>
						<radialGradient id="w1-jade" cx=".32" cy=".24" r=".76">
							<stop stop-color="#effff5"/><stop offset=".23" stop-color="#69ffda"/><stop offset=".6" stop-color="#058960"/><stop offset="1" stop-color="#073c30"/>
						</radialGradient>
					</defs>
					<g transform="rotate(45 224 224)">
						<path d="M175 39 Q201 18 207 5 L224 13 241 5 Q247 18 273 39 Q244 37 224 48 Q204 37 175 39Z" fill="url(#w1-brass)" stroke="#42191a" stroke-width="3"/>
						<path d="M189 34 208 17 224 29 240 17 259 34 224 39Z" fill="#491830" stroke="#965a20" stroke-width="2"/>
						<g transform={`rotate(${court.wheel.pointer} 224 25)`}>
							<path d="M224 70 Q214 47 201 36 L224 14 247 36 Q234 47 224 70Z" fill="url(#w1-brass)" stroke="#301015" stroke-width="4" stroke-linejoin="round"/>
							<path d="M224 62 211 37 224 32Z" fill="#fff4ae"/><path d="M224 62 237 37 224 32Z" fill="#9a5119"/>
						</g>
						<circle cx="224" cy="25" r="19" fill="url(#w1-brass)" stroke="#38141b" stroke-width="3"/>
						<circle cx="224" cy="25" r="12" fill="url(#w1-jade)" stroke="#482410" stroke-width="3"/>
						<path d="M216 25 224 16 232 25 224 34Z" fill="none" stroke="#e2ffcb" stroke-opacity=".66" stroke-width="1.5"/>
					</g>
				</svg>
			</div>
			{#if reading && !portrait && court.wheel.mode !== 'big'}
				<div class="cast-read" style:width={`${Math.max(0, wheelBox.x - board.x - 9)}px`}
					style:left={`${board.x}px`} style:top={`${wheelBox.y + wheelBox.size / 2}px`}>
					<span>{caption}</span><b>{c.money(court.matchAmount)}</b>
				</div>
			{/if}
			{#if reading && court.matches.length > 1 && court.wheel.mode !== 'big'}
				<div class="spell-tag shares" class:under={portrait} class:paired={!portrait && court.matches.length > 2}
					style:left={portrait ? undefined : `${wheelBox.x + wheelBox.size + 8}px`}
					style:top={portrait ? undefined : `${wheelBox.y + wheelBox.size / 2}px`}>
					{#each court.matches as group}
						<span><img src={symbolArt(group.symbol)} alt={symbolName(group.symbol)} />{c.money(group.amount)}</span>
					{/each}
				</div>
			{:else if court.wheel.mode === 'slot' && court.wheel.lit && court.lastSpell}
				<div class="spell-tag" data-school={court.lastSpell} class:under={portrait} style:left={portrait ? undefined : `${wheelBox.x + wheelBox.size + 8}px`}
					style:top={portrait ? undefined : `${wheelBox.y + wheelBox.size / 2}px`}>
					<img data-emblem={court.lastSpell} src={asset(`ui/W1/icon_${SEGMENT[court.lastSpell]}_2x.png`)} alt={t('spellSlot')} /><strong>{t(`spell_${court.lastSpell}`)}</strong>
				</div>
			{/if}
		{/if}

		<!-- Spell result: plainly good (gold) or a dud (grey) -->
		{#if card && board}
			{#key card.key}
				<div class="spell-card" data-school={card.spell} class:good={card.good} class:dud={!card.good} style:left={`${board.x + board.width / 2}px`}>
					<span class="tag">{card.good ? t('spellGood') : t('spellNone')}</span>
					<div class="card-row">
						<img data-emblem={card.spell} src={asset(`ui/W1/icon_${SEGMENT[card.spell]}_2x.png`)} alt="" />
						<div>
							<h3>{t(`spell_${card.spell}`)}</h3>
							{#if card.spell === 'transmute' && card.from && card.to}
								<p class="morph"><img src={symbolArt(card.from)} alt={symbolName(card.from)} /> <span>{t('transmuteLine', { from: symbolName(card.from), to: symbolName(card.to) })}</span> <img src={symbolArt(card.to)} alt={symbolName(card.to)} /></p>
							{:else}
								<p>{spellEffect(card.spell, t, court.stage)}</p>
							{/if}
						</div>
					</div>
				</div>
			{/key}
		{/if}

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
			<div class="bonus-rail">
				<!-- Hex Hour counters: spins left, this spin's win, the bonus total -->
				<section class="counters panel" bind:offsetHeight={counterHeight} aria-live="polite">
					<div class="spins"><small>{t('spinsLeft')}</small><strong>{spinsLeft ?? '-'}</strong>
						{#if court.spinsPop}{#key court.spinsPop.key}<em class="pop">{court.spinsPop.text}</em>{/key}{/if}</div>
					<div class="win-row" use:anchor={'spin-win'}>
						{#if reading && portrait && court.matchRead < 1}
							<small>{caption}</small><strong class="portion">{c.money(court.matchAmount)}</strong>
						{:else}
							<small>{t('spinWin')}</small>{#key court.spinWinPulse}<strong class="bump">{c.money(court.spinWin)}</strong>{/key}
						{/if}
					</div>
					<div class="win-row total" class:contact={(court.transfer?.p ?? 0) >= .91}><small>{t(court.includesBase ? 'roundTotal' : 'bonusTotal')}</small><span use:anchor={'total'}>{#key court.totalPulse}<strong class="bump">{c.money(court.bonusTotal)}</strong>{/key}</span></div>
				</section>

				<div class="meters">
					<section class="hoard panel" class:inactive={!court.hoardActive} use:anchor={'hoard'} aria-live="polite">
						<span class="vault" use:anchor={'vault'} class:lit={!!court.transfer || !!court.equation && court.hoardActive}>
							{#key court.hoardPulse}<span class="bump"><Reliquary /></span>{/key}
						</span>
						<h2>{t('royalHoard')}</h2>
						<div class="hoard-value">{#key court.hoardPulse}<strong class="bump">+{court.hoard}</strong>{/key}</div>
						<small class="state">{court.hoardActive ? t('hoardActive') : t('hoardInactive', { stage: M.backfire.hoardActiveFrom })}</small>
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
	.bonus .panel h2 { color: var(--amethyst); }
	.architecture { position: absolute; z-index: 1; pointer-events: none; }
	/* Recessed compartments use the same square aperture as the reel mask. */
	.slate { position: absolute; inset: 0; display: grid; grid-template-columns: repeat(var(--cols), minmax(0, 1fr)); grid-template-rows: repeat(var(--rows), minmax(0, 1fr)); background: var(--court-cavity); clip-path: inset(var(--opening) 0 0); }
	.slate span { min-width: 0; border: 1px solid #5e55484f; border-right-color: #080709; border-bottom-color: #080709; background: radial-gradient(ellipse at 50% 28%, #211d26 0%, #17151d 50%, var(--court-cavity) 100%); box-shadow: inset 0 1px 2px #050406cc, inset 0 -1px #6f604625; }
	.slate span.alternate { background: radial-gradient(ellipse at 50% 28%, #1e1a23 0%, #16141c 50%, var(--court-cavity) 100%); }
	.enchanted .slate span { border-top-color: #84659658; border-left-color: #84659658; background: radial-gradient(ellipse at 50% 30%, #2a2034, #1d1728 52%, var(--court-cavity) 100%); }
	.enchanted .slate span.alternate { background: radial-gradient(ellipse at 50% 30%, #261e31, #1b1524 52%, var(--court-cavity) 100%); }
	.frame { position: absolute; inset: calc(var(--opening) - var(--rail)) calc(-1 * var(--rail)) calc(-1 * var(--rail)); border: var(--rail) solid transparent; border-image: var(--f1) 32 round; box-shadow: 0 0 0 1px #342112, 0 0 0 calc(var(--rim) - 1px) #100d0a, 0 0 0 var(--rim) #ba934f80, 0 16px 35px #070604c7; }
	.frame::after { content: ''; position: absolute; inset: 0; box-shadow: inset 0 0 0 1px #ddbe8059, inset 0 1px 13px #040302aa; }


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
	.bonus:not(.portrait)::before { content: ''; position: absolute; inset: 0 0 0 var(--hud-start); background: radial-gradient(ellipse at 45% 48%, #100f1799, transparent 76%); }
	.court-hud :is(strong, h2, h3, small, b, p, span) { text-shadow: 0 2px 2px var(--ink); }
	.logo { position: absolute; left: 2%; top: 2.7%; width: min(28vw, calc(var(--board-x) - 4vw)); height: auto; max-height: 12%; object-fit: contain; object-position: center; }
	h2, h3 { margin: 0; font-family: var(--ui-font); font-weight: 700; color: var(--gold); letter-spacing: .03em; }
	.panel { position: relative; isolation: isolate; min-width: 0; box-sizing: border-box; display: flex; flex-direction: column; align-items: center; text-align: center; padding: clamp(7px, .7vw, 14px) clamp(8px, .75vw, 16px); border: 1px solid var(--court-panel-border); border-radius: 6px; background: var(--court-panel); }

	/* Wheel */
	.dim { position: absolute; background: radial-gradient(closest-side, #07040cd8, #07040cb0); opacity: 0; transition: opacity .35s ease; }
	.dim.on { opacity: 1; }
	.wheel { position: absolute; top: 0; left: 0; width: var(--art-size); height: var(--art-size); transform-origin: 0 0;
		opacity: 0; visibility: hidden; --glass: #c6a0ff;
		border-radius: 50%; box-shadow: 0 11px 25px #0b0816bd;
		transition: transform var(--wheel-travel) cubic-bezier(.22, .75, .23, 1), opacity .2s; }
	.wheel.shown { opacity: .75; visibility: visible; }
	.wheel.lit, .wheel.big, .wheel:has(.chosen) { opacity: 1; }
	.wheel[data-spell=toad] { --glass: #7dffbf; }
	.wheel[data-spell=fireball] { --glass: #ffae49; }
	.wheel[data-spell=swirl] { --glass: #e6baff; }
	.wheel[data-spell=smoke] { --glass: #a4a6b5; }
	.wheel.big { z-index: 6; }
	.wheel.big::before { content: ''; position: absolute; inset: -15%; border-radius: 50%;
		background: radial-gradient(closest-side, var(--glass) 62%, transparent);
		opacity: .52;
	}
	.rosette { position: absolute; inset: 0; width: 100%; overflow: visible; opacity: 0; }
	/* The painted face lands at one fixed, upper-right brass socket for all four spells. */
	.seat {
		position: absolute; inset: 0; border-radius: 50%; opacity: 0;
		background: conic-gradient(transparent 1deg, var(--glass) 44deg, transparent 89deg);
		mask-image: radial-gradient(circle closest-side, transparent 31%, #000 32% 33%, transparent 34% 69%, #000 72% 76%, transparent 77%);
	}
	.lit .seat { opacity: .95; }
	@media (min-width: 1180px) and (min-height: 680px) and (orientation: landscape) {
		.big .rosette { opacity: 1; }
	}
	@media (prefers-reduced-motion: no-preference) {
		.rosette { transition: opacity .13s, transform var(--wheel-travel) ease-out; transform: scale(.8); }
		.big .rosette { transform: scale(1); }
		.lit:not([data-spell=smoke]) .seat { animation: seat-light .22s ease-out both; }
	}
	@keyframes seat-light { from { opacity: .35; rotate: -6deg; } to { opacity: 1; rotate: 0deg; } }
	.wheel img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; }
	.enamel {
		position: absolute; inset: 0;
		background: radial-gradient(closest-side, #170c1a 18%, #ffffff16 52%, #10081090 75%),
			conic-gradient(#952e19 0deg 90deg, #5421a2 90deg 180deg, #006750 180deg 270deg, #3d395d 270deg);
	}
	.wheel .wheel-icon { width: 112px; height: 112px; inset: auto; filter: drop-shadow(0 4px 4px #0c0716a6); }
	.rotor { position: absolute; inset: 0; isolation: isolate; clip-path: circle(39%); }
	/* The spokes belong to the rotating disc. Feather the cuts underneath the fixed bezel and hub. */
	.spokes { mask-image: radial-gradient(circle closest-side, transparent 28%, #000 32%); }
	.rim { mask-image: radial-gradient(circle closest-side, transparent 73%, #000 78%); }
	.hub { mask-image: radial-gradient(circle closest-side, #000 29%, transparent 34%); }
	.pointer { position: absolute; inset: 0; width: 100%; filter: drop-shadow(-2px 4px 2px #18091be6); }
	.lit .pointer { filter: drop-shadow(-2px 4px 2px #18091be6) drop-shadow(0 0 5px #fff2a688); }
	.enamel::after { content: ''; position: absolute; inset: 0; background: repeating-conic-gradient(from 1deg, #ffdc9324 0 1deg, transparent 1.2deg 4deg);
		mask-image: radial-gradient(circle closest-side, transparent 30%, black 33%, transparent 44% 64%, black 70%, transparent 76%); }
	.rotor::after { content: ''; position: absolute; inset: 13%; border-radius: 50%; border: 2px solid #ffdb8891; box-shadow: inset 0 0 14px #230719bf; }
	.wheel.lit .rotor .wheel-icon:not(.chosen) { opacity: .54; }
	.wheel.lit .wheel-icon.chosen { filter: drop-shadow(0 3px 3px #130b1c) drop-shadow(0 0 7px var(--glass)); }
	.flare { mix-blend-mode: screen; }
	.spell-tag { position: absolute; transform: translateY(-50%); display: flex; align-items: baseline; gap: .6em; white-space: nowrap; padding: 4px 9px; border-radius: 4px; background: linear-gradient(#1d2a26f0, #0f1714f0); border: 1px solid #a7854a; box-shadow: 0 3px 8px #0009; }
	.spell-tag.under { right: calc(100% - var(--frame-x) - var(--frame-w)); top: calc(var(--envelope-top) - 3px); transform: translateY(-100%); flex-direction: row; align-items: baseline; gap: 6px; padding: 1px 8px 2px; }
	.spell-card { position: absolute; z-index: 7; bottom: calc(100% - var(--frame-bottom) + 16px); transform: translateX(-50%); box-sizing: border-box; width: min(calc(var(--frame-w) - 12px), 35rem); padding: 16px 22px 14px; border-radius: 10px; text-align: left;
		animation: spell-card-in .21s var(--ease-pop) both; }
	.spell-card.good { border: 2px solid #eac17a; }
	.spell-card.dud { background: linear-gradient(180deg, #2b2b30f2, #1a1a1ef2); border: 2px solid #77777e; box-shadow: 0 12px 28px #000c; filter: saturate(.25); }
	.spell-card .tag { position: absolute; top: -12px; left: 18px; padding: 2px 10px; border-radius: 3px; font: 800 12px/1.25 var(--ui-font-body); letter-spacing: .11em; text-transform: uppercase; }
	.good .tag { background: linear-gradient(#ffe7a4, #d6a344); color: #2a1a06; text-shadow: none; }
	.dud .tag { background: #55555c; color: #e6e6ea; text-shadow: none; }
	.card-row { display: flex; gap: 14px; align-items: center; }
	.card-row > img { width: clamp(44px, 4.2vw, 72px); flex: none; filter: drop-shadow(0 0 8px #ffcf6a88); }
	.dud .card-row > img { filter: grayscale(1) brightness(.85); }
	.spell-card h3 { font: 900 clamp(22px, 2.6vw, 42px)/1 var(--ui-font-marquee); text-transform: uppercase; letter-spacing: .025em; }
	.dud h3 { color: #d9d9de; }
	.spell-card p { margin: 4px 0 0; font: 550 clamp(14px, 1.09vw, 17px)/1.28 var(--ui-font-body); color: var(--paper); }
	.dud p { color: #c9c9cf; }
	.morph { display: flex; align-items: center; gap: 8px; }
	.morph img { width: clamp(28px, 2.4vw, 46px); }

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

	.counters, .meters { color: var(--paper); }
	.counters { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); align-items: stretch; text-align: left; }
	.counters :is(.spins, .win-row) { position: relative; display: grid; align-content: end; gap: 2px; min-width: 0; padding-inline: clamp(5px, 1vw, 14px); font-variant-numeric: tabular-nums; }
	.counters :is(.spins, .win-row):first-child { padding-inline-start: 0; }
	.counters :is(.spins, .win-row):last-child { padding-inline-end: 0; }
	.counters :is(.spins, .win-row) + .win-row { border-inline-start: 1px solid #bda37059; }
	.counters small { color: var(--court-label); font: 600 clamp(10px, .83vw, 12px)/1.2 var(--ui-font-body); letter-spacing: .08em; text-transform: uppercase; }
	.counters strong { min-width: 0; color: var(--paper); font: 700 clamp(15px, 1.55vw, 24px)/1.15 var(--ui-font-body); overflow-wrap: anywhere; }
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


	.pop { position: absolute; right: -6px; top: -12px; font-style: normal; font-family: 'Cinzel Decorative', Georgia, serif; font-weight: 700; color: #9dffb4; font-size: clamp(14px, 1.3vw, 26px);
		animation: pop-up 1.8s ease-out both; }
	.bump { animation: bump .32s var(--ease-pop); }

	.flight { position: absolute; left: 0; top: 0; z-index: 8; pointer-events: none; font-family: 'Cinzel Decorative', Georgia, serif; font-weight: 700; white-space: nowrap; }
	.flight.plate { padding: 2px 10px; border-radius: 5px; background: linear-gradient(#9a6a35, #5e3b19); border: 2px solid #f1c86a; color: #fff1c4; font-size: clamp(16px, 1.5vw, 30px); box-shadow: 0 0 16px #ffcf6a99; }
	.flight.hoard { padding: 2px 10px; border-radius: 5px; background: #173f33; border: 2px solid #9dffb4; color: #d9ffe3; font-size: clamp(16px, 1.5vw, 30px); box-shadow: 0 0 16px #79d69a99; }
	.flight.flame { width: 22px; height: 30px; border-radius: 50% 50% 45% 45% / 62% 62% 38% 38%; background: radial-gradient(circle at 50% 70%, #fff6c8, #ffc24a 40%, #ff7a1a 70%, transparent 72%); box-shadow: 0 0 18px #ffb347; }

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
	.pip.lit { background: radial-gradient(ellipse at 50% 42%, #51ec9d38, transparent 66%); }
	.pip.lit img:first-child { filter: drop-shadow(0 2px 1px #090610) brightness(1.12); }

	/* Portrait aligns the meters and counters to the stable board frame. */
	.portrait .logo { left: 50%; transform: translateX(-50%); width: 85%; height: auto; top: clamp(1%, calc(var(--envelope-top) - 23% - 12.5vw - 15px), 3%); }
	.portrait.bonus .logo { top: 2%; max-height: 7%; }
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
		.portrait.bonus .logo { max-height: 5.2%; top: 1%; }
		.portrait.bonus .counters { gap: 1px; padding: 3px 6px; }
		.portrait .spell-tag.under { padding-block: 0; }
	}
	.portrait .spell-card { width: 92vw; }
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
	.portrait.split.bonus .counters { right: var(--meter-inset); top: auto; bottom: calc(100% - var(--envelope-top) + var(--tag-space)); }
	.portrait.split .spell-tag.under { right: var(--meter-inset); }
	@media (max-height: 740px) {
		.portrait.split.bonus { --tag-space: 24px; }
	}
	.portrait.compact .counters { padding: 4px 6px; }
	.portrait.compact .meters .panel { padding: 4px; }
	.portrait.compact .meters :is(h2, .state, .group b) { font-size: 11px; line-height: 1.1; }
	.portrait.compact .group { padding-inline: 0; }
	.portrait.compact .next-reward { display: none; }
	.portrait.compact .pips { height: 16px; }
	.portrait.compact .spell-tag.under { padding-inline: 4px; }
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
		.spell-card { padding: 8px; }
		.card-row { gap: 6px; }
		.card-row > img, .morph img { display: none; }
		.spell-card .tag { left: 50%; transform: translateX(-50%); white-space: nowrap; }
		.spell-card { text-align: center; }
		.card-row > div { width: 100%; }
		.spell-card h3 { font-size: 18px; }
		.spell-card p { font: 550 13px/1.21 var(--ui-font-body); }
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

	@keyframes fade-in { from { opacity: 0; } to { opacity: 1; } }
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
		.bonus:not(.portrait) .bonus-rail .hoard .vault {width: 15cqi}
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
		.bonus:not(.portrait) .bonus-rail .hoard .hoard-value strong {font-size: clamp(28px,10cqi,42px)}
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
		.bonus:not(.portrait) .candles.panel h2::after {transform: scaleX(-1)}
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
		.bonus:not(.portrait) .candles .group.active::before {opacity: .85}
		.bonus:not(.portrait) .candles .group.active::after {
			background: #d5fff2; border-color: #ffdd90; box-shadow: 0 0 8px #ffe69799;
		}
		.bonus:not(.portrait) .candles .group .pips {
			height: clamp(32px,12.5cqi,51px);
			align-items: center;
			opacity: .78;
		}
		.bonus:not(.portrait) .candles .group .pips .pip {height: 95%}
		.bonus:not(.portrait) .candles .group .pips .pip:nth-child(2) {transform: translateY(-1.45cqi)}
		.bonus:not(.portrait) .candles .group .pips .pip::after {
			content: ''; position: absolute; left: 50%; top: 35%;
			width: 100%; aspect-ratio: 1; transform: translate(-50%,-50%);
			background: radial-gradient(closest-side,#fdfed7,#b5ffcf75 24%,#64eeae26 64%, transparent);
			pointer-events: none; opacity: 0;
		}
		.bonus:not(.portrait) .candles .group.reached .pips {opacity: .52}
		.bonus:not(.portrait) .candles .group.active .pips,
		.bonus:not(.portrait) .candles .group:not(.reached):has(.lit) .pips {opacity: 1}
		.bonus:not(.portrait) .candles .group b {
			color: #e0d1bc; font-size: clamp(12px,4.5cqi,17px); line-height: 1.3; margin-top: 0;
		}
		.bonus:not(.portrait) .candles .group.active b {color: #ffdf9c}
		.bonus:not(.portrait) .candles .next-reward {
			margin: 0; padding-top: 2.5cqi; text-align: center;
			font: 550 var(--fine)/1.36 var(--ui-font-body); color: #ffefda;
			text-wrap: balance; box-sizing: content-box;
			background: var(--line) top center / 100% 1px no-repeat;
			min-height: 2.72em;
		}
		.bonus:not(.portrait) .candles .next-reward b { display: block; color: var(--leaf); line-height: 1.36; }

		.bonus:not(.portrait) .candles .group b span {margin-left: .18em}
		@container (max-width: 285px) {
			.bonus:not(.portrait) .bonus-rail .panel {--space: 9px}
			.bonus:not(.portrait) .bonus-rail .panel h2 {font-size: clamp(13px, 6.35cqi, 16px)}
			.bonus:not(.portrait) .candles.panel h2::before,
			.bonus:not(.portrait) .candles.panel h2::after {display: none}
			.bonus:not(.portrait) .candles .group b {font-size: clamp(10px, 4.6cqi,12px)}
			.bonus:not(.portrait) .candles .next-reward {min-height:4.08em}
			.bonus:not(.portrait) .bonus-rail .hoard .state {grid-column:1/-1; grid-row:2}
			.bonus:not(.portrait) .bonus-rail .hoard :is(.vault,.hoard-value) {grid-row:1}
			.bonus:not(.portrait) .bonus-rail .hoard .hoard-value strong {font-size:22px}
			.bonus:not(.portrait) .bonus-rail .hoard .vault {width:12cqi}
		}
		@media (max-height: 790px) {
			.bonus:not(.portrait) .bonus-rail .panel {padding-block: 10px}
			.bonus:not(.portrait) .candles .groups {margin-block:10px}
		}
		@media (prefers-reduced-motion: no-preference) {
			.bonus:not(.portrait) .candles .pip-glow.fresh { animation: none; }
			.bonus:not(.portrait) .candles .pip:has(.fresh)::after {animation: candle-wick 530ms ease-out both}
			.bonus:not(.portrait) .candles .groups .group.active:has(.fresh)::before {animation: candle-arch 600ms ease-out both}
		}
	}
	@keyframes candle-wick {
		from {opacity:0; transform: translate(-50%,-50%) scale(.12)}
		27% {opacity:.96}
		to {opacity:0; transform: translate(-50%,-50%) scale(1)}
	}
	@keyframes candle-arch {
		from {opacity:.18}
		40% {opacity:1}
		to {opacity:.85}
	}

	@keyframes card-in { from { opacity: 0; transform: translate(-50%, -50%) scale(.82); } to { opacity: 1; transform: translate(-50%, -50%) scale(1); } }
	@keyframes spell-card-in { from { opacity: 0; transform: translate(-50%, 6px) scale(.94); } to { opacity: 1; transform: translateX(-50%); } }
	@keyframes callout-in { 0% { opacity: 0; transform: translate(-50%, -30%) scale(.85); } 14% { opacity: 1; transform: translate(-50%, -50%) scale(1); } 100% { opacity: 1; transform: translate(-50%, -50%) scale(1); } }
	@keyframes bump { 0% { transform: scale(1); } 40% { transform: scale(1.18); } 100% { transform: scale(1); } }
	@keyframes pop-up { 0% { opacity: 0; transform: translateY(8px) scale(.6); } 15% { opacity: 1; transform: translateY(0) scale(1.15); } 70% { opacity: 1; transform: translateY(-6px) scale(1); } 100% { opacity: 0; transform: translateY(-16px); } }
	@keyframes pip-light { 0% { opacity: 0; transform: scale(2.2); } 45% { opacity: 1; transform: scale(1.2); } 100% { transform: scale(1); } }
	@media (prefers-reduced-motion: reduce) {
		.group.active { animation: none; }
		.wheel { transition: opacity .2s; }
		.spell-card, .callout, .equation, .stage-banner, .bump, .pop, .pip-glow.fresh, .equation .term, .equation .result { animation: none !important; }
		.equation, .callout { transform: translate(-50%, -50%); }
	}
	.legend { pointer-events: none; position: absolute; display: flex; align-items: center; justify-content: center; translate: 0 -50%; container-type: size; }
	.inscription {
		position: relative; display: flex; justify-content: center; align-items: center; gap: 2cqw; height: 84%;
		width: min(100%, 30em); box-sizing: border-box; color: #f1ccff;
		background: linear-gradient(90deg, transparent, #221329ea 18%, #14101ef0 50%, #221329ea 82%, transparent);
		border-block: 1px solid; border-image: linear-gradient(90deg, transparent, #bb8041, #ffea99, #bb8041, transparent) 1;
		font: 900 min(4.6cqw, 40cqh, 26px)/1 var(--ui-font-marquee); text-transform: uppercase; letter-spacing: .02em;
	}
	.inscription strong { color: #ffdf8e; font: inherit; }
	.inscription span { font: inherit; display: flex; align-items: center; gap: .32em; height: 100%; }
	.inscription img { height: 82%; aspect-ratio: 1; object-fit: contain; filter: drop-shadow(0 0 4px #e8c5ff5c); }
	.sequence { color: #ffe9b2; background: linear-gradient(90deg,transparent,#103a31ec 23%,#102823fa 50%,#103a31ec 77%,transparent); }
	@container (width < 265px) {
		.sequence { font-size: clamp(11px, 5.8cqw, 14px); }
	}
	.sequence strong { color: #a4f6d9; font-size: .92em; letter-spacing: .065em; }
	.sequence span { white-space: nowrap; gap: .2em; }
	.sequence b, .cast-read b {
		color: #fff3c8; font: 800 1.16em/1 var(--ui-font-body); font-variant-numeric: tabular-nums;
		letter-spacing: -.035em; padding-inline-start: .52em; margin-inline-start: .3em;
		border-inline-start: 1px solid #cda65eaa; text-shadow: 0 2px 2px #050f11;
	}
	.sequence.several { font-size: clamp(10px, min(4.15cqw, 38cqh), 24px); gap: 1.4cqw; }
	.sequence.several b { font-size: 1.04em; padding-inline-start: .3em; }
	.sequence.several img { height: min(7cqw, 80%); }
	.cast-read {
		position: absolute; transform: translateY(-50%); container-type: inline-size;
		display: flex; align-items: center; justify-content: end; box-sizing: border-box;
		background: linear-gradient(90deg,transparent,#112b27e8 35%,#112b27f7);
		border-block: 1px solid; border-image: linear-gradient(90deg,transparent,#be9556) 1;
		color: #a4f6d9; white-space: nowrap; text-transform: uppercase;
	}
	.cast-read span { font: 800 clamp(9px,8cqw,21px)/1 var(--ui-font-marquee); letter-spacing: .04em; }
	@container (width < 125px) {
		.cast-read span { display: none; }
	}
	.cast-read b { font-size: clamp(10px,8.8cqw,24px); margin: .28em .38em; }
	.counters strong.portion { color: #a4f6d9; }
	.spell-tag.shares {
		gap: .15em .65em; padding: .2em .4em; color: #fff3c8; font: 750 clamp(10px, 1.7dvh, 19px)/1 var(--ui-font-body);
		font-variant-numeric: tabular-nums; letter-spacing: -.035em; border-color: #a78b53;
	}
	.shares.paired { display: grid; grid-template-columns: repeat(2, auto); }
	.shares span { display: flex; align-items: center; gap: .14em; }
	.shares img { width: 1.36em; height: 1.36em; object-fit: contain; }
	.portrait .spell-tag.shares { font-size: clamp(10px, 3vw, 13px); padding: 0 3px; gap: .4em; }

	[data-school="fireball"] { --school: #ffb177; --wash: #803119; }
	[data-school="toadStorm"] { --school: #84eed0; --wash: #115748; }
	[data-school="transmute"] { --school: #e1b5ff; --wash: #503178; }
	[data-school="dud"] { --school: #d7d3cf; --wash: #34313b; }
	.spell-tag[data-school] {
		align-items: center; gap: 5px; padding: 2px 8px;
		background: linear-gradient(110deg, var(--wash), #110e1b 78%);
		box-shadow: inset 0 0 0 2px #100919ab, 0 3px 8px #0009;
	}
	.spell-tag[data-school] strong { color: var(--school); font: 800 clamp(16px, 2.35dvh, 23px)/1.1 var(--ui-font-body); }
	.spell-tag img { width: clamp(24px, 4.2dvh, 42px); }
	.portrait .spell-tag[data-school] { padding: 0 7px; gap: 4px; }
	.portrait .spell-tag[data-school] strong { font-size: clamp(14px, 4.2vw, 16px); }
	.portrait .spell-tag img { width: 17px; }
	@media (orientation: landscape) and (max-height: 560px) {
		.spell-tag[data-school] { gap: 2px; padding: 1px 4px; }
		.spell-tag[data-school] strong { font-size: clamp(12px, 3.4dvh, 16px); }
		.spell-tag img { display: none; }
	}
	.spell-card.good {
		background: radial-gradient(ellipse at 0% 15%, var(--wash), transparent 72%), linear-gradient(165deg, #2d2137, #130f20);
		box-shadow: inset 0 0 0 3px #1b0e1d, inset 0 0 0 4px #dbbd7459, 0 8px 23px #070313c9;
	}
	.spell-card h3 { color: var(--school); text-shadow: 0 2px #1a1019, 0 3px 4px #090412; }
	.card-row > img {
		border-radius: 50%; background: radial-gradient(circle, var(--wash), #100d1b 69%);
		box-shadow: 0 0 0 1px var(--school), 0 0 0 3px #1c111f, 0 0 0 4px #c49c66, 0 3px 10px #09030d;
	}
	@media (prefers-reduced-motion: no-preference) {
		[data-emblem="toadStorm"] { animation: spring-toad .42s ease-out backwards; }
		[data-emblem="transmute"] { animation: turn-glass .42s ease-out backwards; }
		[data-emblem="fireball"] { animation: strike-flint .42s ease-out backwards; }
		[data-emblem="dud"] { animation: lose-steam .42s ease-out backwards; }
		.fast .card-row > img, .fast .spell-tag[data-school] img { animation-duration: .21s; }
	}
	@keyframes spring-toad {
		0% { transform: translateY(10%) scale(1.08,.83); }
		37% { transform: translateY(-22%) rotate(7deg); }
		72% { transform: translateY(5%) scale(1.12,.91); }
	}
	@keyframes turn-glass { from { transform: rotateY(-155deg) rotate(-33deg); } 73% { transform: rotateY(17deg) rotate(8deg); } }
	@keyframes strike-flint { from { transform: translate(-28%,-18%) scale(.75); } 43% { transform: translate(6%,4%) scale(1.14); } }
	@keyframes lose-steam { 0%, 26% { transform: translateY(-7%); } 67% { transform: translateY(13%) rotate(-22deg) scale(.83); } }
	.filigree { position: absolute; width: clamp(20px, calc(var(--rail) * 5.2), 48px); height: auto; color: #32ebb8; filter: drop-shadow(0 2px 2px #150c0d); }
	.filigree:nth-child(1), .filigree:nth-child(4) { left: calc(-1 * var(--rail) - 3px); }
	.filigree:nth-child(1), .filigree:nth-child(2) { top: calc(-1 * var(--rail) - 3px); }
	.filigree:nth-child(2), .filigree:nth-child(3) { right: calc(-1 * var(--rail) - 3px); }
	.filigree:nth-child(3), .filigree:nth-child(4) { bottom: calc(-1 * var(--rail) - 3px); }
	.filigree { rotate: calc(var(--corner) * 90deg); }
	.enchanted .filigree { color: #cf91ff; }
	.flight.spark { width: 16px; height: 22px; background: #ffe7a2;
		clip-path: polygon(50% 0, 61% 39%, 100% 50%, 61% 61%, 50% 100%, 39% 61%, 0 50%, 39% 39%); }
	.flourish { display: none; }
	/* Keep the rules and the current cascade on the same baseline. The
	   flourishes sit in the ends of the ribbon, outside the text measure. */
	@container (width >= 490px) and (height >= 34px) {
		.flourish {
			display: block; position: absolute; z-index: 1; width: 15%; height: 70%;
			left: 2%; color: #cca1ff; filter: drop-shadow(0 1px 1px #140407);
		}
		.flourish.mirror { left: auto; right: 2%; transform: scaleX(-1); }
		.reading .flourish { color: #6ff7bf; }
		.legend:has(.several) .flourish { display: none; }
		.inscription {
			width: 100%; height: 94%; gap: 1.25cqw;
			font: 700 min(2.95cqw,42cqh,31px)/1 var(--ui-font-display);
			text-transform: none; letter-spacing: -.015em; text-shadow: 0 2px 1px #230d04, 0 0 12px #000;
		}
		.inscription:not(.sequence) strong { color: #ffdf97; }
		.inscription:not(.sequence) span { color: #f0d9ff; }
		.inscription img { height: min(6.25cqw, 94%); }
		.sequence {
			background: linear-gradient(90deg,transparent,#064637ec 24%,#0b201bfa 55%,#163429ec 75%,transparent);
		}
		.sequence.royal {
			background: linear-gradient(90deg,transparent,#31452bec 25%,#14221cfa 54%,#583219e0 78%,transparent);
		}
		.sequence::after {
			content: ''; position: absolute; z-index: 0; inset: 1px; pointer-events: none;
			background: linear-gradient(112deg,transparent 33%,#fff1bd70 47%,#fff9dfb5 50%,#fff1bd70 53%,transparent 67%);
			background-size: 260% 100%; background-position: 105% 0; opacity: 0;
		}
		.sequence > * { position: relative; z-index: 1; }
		.sequence strong { font: 700 1em/1 var(--ui-font-display); letter-spacing: .015em; }
		.sequence span { font: 800 .94em/1 var(--ui-font-body); }
		.sequence b { font-size: 1.55em; color: #fff2bc; letter-spacing: -.04em; padding-inline-start: .44em; }
		.sequence.several { font-size: min(2.55cqw,39cqh,25px); }
		.sequence.several b { font-size: 1.2em; }
		.sequence.royal b { color: #ffdc85; }
	}
	@media (prefers-reduced-motion: no-preference) {
		.sequence strong { animation: inscribe .16s ease-out both; }
		.sequence img { animation: impression .24s ease-out both; }
		.sequence b { animation: illuminate .32s ease-out both; }
		.sequence::after { animation: ribbon-glint .58s .04s ease-out both; }
	}
	@keyframes ribbon-glint {
		12% { opacity: .85; }
		100% { background-position: -5% 0; opacity: 0; }
	}
	@keyframes inscribe { from { opacity: .76; transform: translateX(-5px); } }
	@keyframes impression {
		from { transform: rotate(-8deg) scale(.8); }
		55% { transform: rotate(2deg) scale(1.05); }
	}
	@keyframes illuminate {
		from { transform: translateY(3px); }
		36% { transform: translateY(-1px); text-shadow: 0 0 13px #ffbf4fb0, 0 2px 2px #050f11; }
	}
	.frame .bounce-light {
		position: absolute; inset: calc(-1 * var(--rail)); border-radius: 3px; opacity: .65;
		box-shadow: inset 0 0 6px var(--hue), 0 0 22px var(--hue);
		mask-image: radial-gradient(ellipse 58% 85% at var(--source) 50%, #000 8%, transparent 97%);
	}
	.sequence { overflow: clip; }
	.sequence b, .sequence em {
		font-variant-numeric: tabular-nums; color: #ffedab;
		text-shadow: 0 1px #875421, 0 2px #301608, 0 3px 5px #070d0c;
	}
	.sequence em { font: 800 min(4.9cqw, 61cqh, 33px)/1 var(--ui-font-body); font-variant-numeric: tabular-nums; letter-spacing: -.03em; }
	.sequence .parts { display: flex; align-items: center; justify-content: center; height: 100%; gap: 1.6cqw; }
	.sequence.several b { font-size: min(3.3cqw, 50cqh, 24px); }
	.sequence.several strong { font-size: min(2.5cqw, 45cqh); }
	.sequence.several { width: 100%; }
	@container (width < 490px) and (height >= 44px) {
		.sequence.several { height: 100%; display: grid; grid-template-columns: auto auto; grid-template-rows: 1fr 1fr; gap: 0 3cqw; }
		.sequence.several strong { font: 700 clamp(13px, 4.3cqw, 17px)/1 var(--ui-font-display); text-transform: none; text-align: right; }
		.sequence.several em { font-size: clamp(16px, 5.8cqw, 21px); }
		.sequence .parts { grid-column: 1 / -1; height: 22px; gap: 5cqw; font: 700 13px/1 var(--ui-font-body); }
		.sequence.several b { font-size: clamp(14px, 4.8cqw, 18px); }
		.sequence.several img { height: 21px; }
	}
	@container (width < 490px) and (height < 44px) {
		.sequence.several strong { display: none; }
		.sequence.several b { font-size: 4.1cqw; }
	}
	@media (prefers-reduced-motion: no-preference) {
		.bounce-light { animation: reflected .65s ease-out both; }
	}
	@keyframes reflected { from { opacity: 0; } 28% { opacity: .68; } to { opacity: 0; } }
</style>