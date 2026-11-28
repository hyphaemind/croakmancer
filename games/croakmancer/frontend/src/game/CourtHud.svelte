<script lang="ts">
	import type { SlotController } from 'studio-slot-game';
	import { courtOf, SEGMENT } from './court.svelte';
	import { aperture, asset, courtColumns } from './presentation';
	import { candlesFor, retrigger, spellEffect, stageRewards, stages, triggerTable, M } from './rules';
	import Croakus from './Croakus.svelte';

	const { controller: c }: { controller: SlotController } = $props();
	const court = courtOf(c.view);
	const t = (key: string, v?: Record<string, string | number>) => c.i18n?.t(key, v) ?? key;
	const columns = c.config.game.board.reels;
	const rows = $derived(court.rows || c.config.game.board.rows[0]);
	const layout = $derived(c.ui.layout);
	const board = $derived(layout ? aperture(layout, columns, rows) : null);
	const portrait = $derived(layout?.orientation === 'portrait');
	const spread = $derived(layout && courtColumns(layout));
	const bonus = $derived(c.view.scene === 'free');

	const spinsLeft = $derived(c.view.freeSpins ? Math.max(0, c.view.freeSpins.total - c.view.freeSpins.current) : null);
	const table = triggerTable();
	const re = retrigger();
	const symbolArt = (id: string) => asset(`symbols/${id}.png`);
	const symbolName = (id: string) => c.config.game.symbols.find((s) => s.id === id)?.name ?? id;

	/** Register a HUD element as a flight anchor. */
	function anchor(node: HTMLElement, name: string) {
		court.anchors[name] = node;
		return { update(next: string) { court.anchors[next] = node; }, destroy() { if (court.anchors[name] === node) delete court.anchors[name]; } };
	}

	// Wheel boxes: small "SPELL" slot above the board, or big and centred over the dimmed board.
	const wheelBox = $derived.by(() => {
		if (!board || !layout) return null;
		if (court.wheel.mode === 'big') {
			const size = Math.min(board.width, board.height) * 0.66;
			return { x: board.x + board.width / 2 - size / 2, y: board.y + board.height * 0.4 - size / 2, size };
		}
		const size = Math.max(28, Math.min(layout.height * .073, layout.width * (portrait ? .16 : .06)));
		return {
			x: board.x + board.width / 2 - (portrait ? size / 2 : size + 5),
			y: board.y - size - (portrait ? 29 : 13),
			size,
		};
	});
	const POINTER_ORIGIN = '49.55% 5.58%';
	// Croakus stands below the logo, or below the Hex Hour counters (measured, they sit in the same column).
	let countersEl = $state<HTMLElement>();
	let croakusTop = $state(0);
	$effect(() => {
		if (!layout) return;
		void bonus;
		const raf = requestAnimationFrame(() => {
			const logo = layout.height * (spread ? .185 : .155);
			const counters = countersEl?.getBoundingClientRect();
			croakusTop = Math.max(logo, counters && counters.height ? counters.bottom + 6 : 0);
		});
		return () => cancelAnimationFrame(raf);
	});
	const card = $derived(court.card);
</script>

{#if board && layout}
	<div class="architecture" aria-hidden="true" style:left={`${board.x}px`} style:top={`${board.y}px`} style:width={`${board.width}px`} style:height={`${board.height}px`}
		style:--rail={`${Math.max(4, board.cell * .071)}px`} style:--cols={columns} style:--rows={rows} class:enchanted={bonus}>
		<div class="slate">
			{#each Array(rows * columns) as _, index (index)}
				<span class:alternate={(Math.floor(index / columns) + index % columns) % 2 === 1}></span>
			{/each}
		</div>
		<div class="frame"></div>
	</div>

	<Croakus {court} {portrait} supporting={spread?.support} width={layout.width} height={layout.height} bar={layout.uiBarHeight} {board} top={portrait ? layout.height * 0.085 : croakusTop} />

	<div class="court-hud" class:portrait class:bonus class:spread={Boolean(spread)} class:compact={layout.compact}
		style:--board-x={`${board.x}px`} style:--board-y={`${board.y}px`} style:--board-w={`${board.width}px`} style:--board-h={`${board.height}px`}
		style:--board-bottom={`${board.y + board.height}px`} style:--vw={`${layout.width}px`} style:--vh={`${layout.height}px`}>
		<img class="logo" src={asset('branding/royal-wordmark.webp')} alt={c.config.game.title} />
		{#if court.cascadeBeat}
			<div class="cascade-beat" data-beat={court.cascadeBeat} aria-hidden="true">
				<span>{court.cascadeBeat === 'match' ? '◆' : court.cascadeBeat === 'clear' ? '◇' : '↓'}</span>
				{t(court.cascadeBeat === 'match' ? 'cascadeMatched' : court.cascadeBeat === 'clear' ? 'clearCue' : 'cascadeRefill')}
				{#if court.cascade > 1}<b>· {court.cascade}</b>{/if}
			</div>
			<div class="match-cells" class:clearing={court.cascadeBeat === 'clear'} aria-hidden="true"
				style:left={`${board.x}px`} style:top={`${board.y}px`} style:--tile={`${board.cell}px`}>
				{#each court.matchCells as pos}
					<i style:--col={pos.reel} style:--slot={pos.row - 1}></i>
				{/each}
			</div>
		{/if}

		<!-- Board dim while the wheel is cast over it -->
		<div class="dim" class:on={court.wheel.mode === 'big'} style:left={`${board.x}px`} style:top={`${board.y}px`} style:width={`${board.width}px`} style:height={`${board.height}px`} use:anchor={'board'}></div>

		<!-- Spell Wheel: hidden in the base game; still and dim until a spellCast; spins once per cast. -->
		{#if wheelBox && bonus}
			<div class="wheel" class:shown={bonus && court.wheel.mode !== 'hidden'} class:big={court.wheel.mode === 'big'} class:lit={court.wheel.lit}
				role="img" aria-label={t('hexWheel')} use:anchor={'wheel'}
				style:left={`${wheelBox.x}px`} style:top={`${wheelBox.y}px`} style:width={`${wheelBox.size}px`} style:height={`${wheelBox.size}px`}>
				<img class="disc" src={asset('ui/W1/segment_disc_2x.png')} alt="" style:transform={`rotate(${court.wheel.angle}deg)`} />
				{#if court.wheel.segment}
					<img class="flare" src={asset(`ui/W1/flare_${court.wheel.segment}_glow_2x.png`)} alt="" style:transform={`rotate(${court.wheel.angle}deg)`}
						style:opacity={court.wheel.lit ? (court.wheel.mode === 'big' ? 1 : 0.55) : court.wheel.flare * 0.8} />
				{/if}
				<img class="rim" src={asset('ui/W1/rim_spokes_hub_2x.png')} alt="" />
				<img class="pointer" src={asset('ui/W1/pointer_2x.png')} alt="" style:transform-origin={POINTER_ORIGIN} style:transform={`rotate(${court.wheel.pointer}deg)`} />
			</div>
			{#if bonus && court.wheel.mode === 'slot' && court.lastSpell}
				<div class="spell-tag" class:under={portrait} style:left={portrait ? `${wheelBox.x + wheelBox.size / 2}px` : `${wheelBox.x + wheelBox.size + 8}px`}
					style:top={portrait ? `${wheelBox.y + wheelBox.size + 2}px` : `${wheelBox.y + wheelBox.size / 2}px`}>
					<small>{t('spellSlot')}</small><strong>{t(`spell_${court.lastSpell}`)}</strong>
				</div>
			{/if}
		{/if}

		<!-- Spell result: plainly good (gold) or a dud (grey) -->
		{#if card && board}
			{#key card.key}
				<div class="spell-card" class:good={card.good} class:dud={!card.good} style:left={`${board.x + board.width / 2}px`} style:top={`${board.y + board.height * 0.875}px`}>
					<span class="tag">{card.good ? t('spellGood') : t('spellNone')}</span>
					<div class="card-row">
						<img src={asset(`ui/W1/icon_${SEGMENT[card.spell]}_2x.png`)} alt="" />
						<div>
							<h3>{t(`spell_${card.spell}`)}</h3>
							{#if card.spell === 'transmute' && card.from && card.to}
								<p class="morph"><img src={symbolArt(card.from)} alt={symbolName(card.from)} /> <span>{t('transmuteLine', { from: symbolName(card.from), to: symbolName(card.to) })}</span> <img src={symbolArt(card.to)} alt={symbolName(card.to)} /></p>
							{:else}
								<p>{spellEffect(card.spell, t)}</p>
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

		<!-- Toad multiplication: WIN $4.20 x (2 + 3) = $21.00 -->
		{#if court.equation}
			<div class="equation" use:anchor={'equation'} style:left={`${board.x + board.width / 2}px`} style:top={`${board.y + board.height * 0.2}px`}>
				<span class="base">{court.equation.parts[0]}</span>
				<span class="op" class:hidden={court.equation.shown < 2}>× (</span>
				{#each court.equation.parts.slice(1) as part, i (i)}
					{#if i > 0}<span class="op" class:hidden={court.equation.shown < i + 2}>+</span>{/if}
					<span class="term" class:hidden={court.equation.shown < i + 2} use:anchor={`term-${i + 1}`}>{part}</span>
				{/each}
				<span class="op" class:hidden={court.equation.shown < 2}>)</span>
				<span class="result" class:hidden={court.equation.shown <= court.equation.parts.length} use:anchor={'equation-result'}>= {court.equation.result}</span>
			</div>
		{/if}

		{#if bonus}
			<!-- Hex Hour counters: spins left, this spin's win, the bonus total -->
			<section class="counters panel" aria-live="polite" bind:this={countersEl}>
				<div class="spins"><small>{t('spinsLeft')}</small><strong>{spinsLeft ?? '-'}</strong>
					{#if court.spinsPop}{#key court.spinsPop.key}<em class="pop">{court.spinsPop.text}</em>{/key}{/if}</div>
				<div class="win-row" use:anchor={'spinWin'}><small>{t('spinWin')}</small>{#key court.spinWinPulse}<strong class="bump">{c.money(court.spinWin)}</strong>{/key}</div>
				<div class="win-row total" use:anchor={'bonusTotal'}><small>{t('bonusTotal')}</small>{#key court.totalPulse}<strong class="bump">{c.money(court.bonusTotal)}</strong>{/key}</div>
			</section>

			<div class="meters">
				<section class="hoard panel" class:inactive={!court.hoardActive} use:anchor={'hoard'} aria-live="polite">
					<h2>{t('royalHoard')}</h2>
					<div class="hoard-value">{#key court.hoardPulse}<strong class="bump">+{court.hoard}</strong>{/key}
						{#if court.hoardPop}{#key court.hoardPop.key}<em class="pop">{court.hoardPop.text}</em>{/key}{/if}</div>
					<small class="state">{court.hoardActive ? t('hoardActive') : t('hoardInactive', { stage: M.backfire.hoardActiveFrom })}</small>
					<p class="caption">{t('hoardCaption', { stage: M.backfire.hoardActiveFrom })}</p>
				</section>
				<section class="candles panel" aria-live="polite">
					<h2>{t('backfireCandles')}</h2>
					<div class="groups">
						{#each stages as stage, g (stage)}
							{@const from = g === 0 ? 0 : candlesFor(stage - 1)}
							{@const to = candlesFor(stage)}
							<div class="group" class:reached={court.stage >= stage} class:next={court.stage === stage - 1}>
								<div class="pips">
									{#each Array.from({ length: to - from }) as _, k (k)}
										{@const i = from + k}
										<div class="pip" use:anchor={`pip-${i}`}>
											<img src={asset(`ui/M1_pip_${i < court.charge ? 'charged' : 'empty'}_large.png`)} alt="" />
											{#if i < court.charge}{#key court.litPip === i ? court.charge : -1}<img class="pip-glow" class:fresh={court.litPip === i} src={asset('ui/M1_pip_charged_glow_large.png')} alt="" />{/key}{/if}
										</div>
									{/each}
								</div>
								<b aria-current={court.stage === stage ? 'step' : undefined}>{t('stageShort', { stage })}{#if court.stage >= stage} <span aria-hidden="true">✓</span>{/if}</b>
								<ul>{#each stageRewards(stage, t) as line (line)}<li>{line}</li>{/each}</ul>
							</div>
						{/each}
					</div>
					{#if portrait}
						{@const next = Math.min(3, court.stage + 1)}
						<p class="next-reward"><b>{t('stageShort', { stage: next })}:</b> {stageRewards(next, t).join(' · ')}</p>
					{/if}
					<p class="caption">{t('candlesCaption')}</p>
				</section>
			</div>
		{:else}
			<!-- Base game: how to reach Hex Hour -->
			<section class="hint panel">
				<div class="hint-title"><img class="book" src={symbolArt('S')} alt="" /><h2>{t('hexHourHint')}</h2></div>
				<small>{t('hexHourHintLine')}</small>
				<ul>
					{#each table as row (row.books)}
						<li><b>{row.books}</b><strong>{t('hintSpins', { spins: row.spins })}</strong></li>
					{/each}
				</ul>
				{#if re && !portrait}<p class="caption">{t('ruleRetrigger', re)}</p>{/if}
			</section>
			{#if re && portrait && !court.cascadeBeat}<p class="retrigger-note">{t('ruleRetrigger', re)}</p>{/if}
		{/if}

		<!-- Deliberate flights: plates to the equation, flames to candles, spin win into the total -->
		{#each court.flights as f (f.id)}
			{#each f.trail as p, i (i)}
				<div class="flight trail {f.kind}" style:left={`${p.x}px`} style:top={`${p.y}px`} style:opacity={(i + 1) / (f.trail.length + 2) * 0.5}
					style:transform={`translate(-50%, -50%) scale(${f.scale * (0.6 + i * 0.05)})`}>{f.kind === 'flame' ? '' : f.text}</div>
			{/each}
			<div class="flight {f.kind}" style:left={`${f.x}px`} style:top={`${f.y}px`} style:transform={`translate(-50%, -50%) scale(${f.scale})`}>{f.kind === 'flame' ? '' : f.text}</div>
		{/each}

		<!-- Stage up: full-width banner with the reward -->
		{#if court.banner}
			{#key court.banner.key}
				<div class="stage-banner">
					<small>{t('backfireCandles')} · {candlesFor(court.banner.stage)}</small>
					<h2>{t('stageBanner', { stage: court.banner.stage, name: t(`stageName${court.banner.stage}`) })}</h2>
					<div class="chips">{#each stageRewards(court.banner.stage, t) as line (line)}<span>{line}</span>{/each}</div>
				</div>
			{/key}
		{/if}


	</div>
{/if}

<style>
	.cascade-beat { position: absolute; left: calc(var(--board-x) + var(--board-w) / 2); top: var(--board-y); transform: translate(-50%, -82%); z-index: 8; background: var(--forest); color: var(--paper); border: 1px solid #c6a768; border-radius: 4px; padding: 4px 9px; font: 750 12px/1.15 system-ui, sans-serif; white-space: nowrap; }
	.cascade-beat span { color: #f1d9a2; margin-inline-end: 3px; }
	.cascade-beat[data-beat='refill'] { border-color: var(--jade); }
	.cascade-beat[data-beat='refill'] span { color: var(--jade); }
	.match-cells { position: absolute; z-index: 7; pointer-events: none; }
	.match-cells i { position: absolute; box-sizing: border-box; width: calc(var(--tile) - 4px); height: calc(var(--tile) - 4px); left: calc(var(--col) * var(--tile) + 2px); top: calc(var(--slot) * var(--tile) + 2px); border: 2px solid #f3d391; border-radius: 5px; box-shadow: inset 0 0 9px #edb85852, 0 0 5px #141b21; animation: court-mark .22s cubic-bezier(.2,.8,.2,1) both; }
	.match-cells.clearing i { border-style: dashed; animation: court-clear .22s ease-in both; }
	@keyframes court-mark { from { opacity: .6; scale: .91; } to { opacity: 1; scale: 1; } }
	@keyframes court-clear { from { opacity: 1; scale: 1; } to { opacity: .22; scale: .71; } }
	@media (prefers-reduced-motion: reduce) { .match-cells i, .match-cells.clearing i { animation: none; } }
	.portrait .cascade-beat, .compact .cascade-beat { top: calc(var(--board-bottom) + 5px); transform: translateX(-50%); }

	.spread .logo { left: var(--court-edge); width: var(--support-width); top: 7%; }
	.spread .hint, .spread .meters { left: calc(var(--court-edge) + var(--support-width) * .52); right: auto; width: calc(var(--support-width) * .48); box-sizing: border-box; top: 23%; }
	.spread .counters { left: var(--court-edge); top: 23%; width: calc(var(--support-width) * .46); box-sizing: border-box; }
	.hint, .meters, .counters { color: var(--paper); }
	.hint h2, .bonus .panel h2 { color: var(--amethyst); }
	.hint :is(small, li, .caption) { font-family: system-ui, sans-serif; text-shadow: none; }
	.hint::before { background: #241b32; border-radius: 5px; }
	.hint :is(li, small, .caption) { color: var(--paper); }
	.spread .hint small, .spread .hint .caption { font-size: 13px; }
	.architecture { position: absolute; z-index: 1; pointer-events: none; }
	/* Recessed compartments use the same square aperture as the reel mask. */
	.slate { position: absolute; inset: 0; display: grid; grid-template-columns: repeat(var(--cols), minmax(0, 1fr)); grid-template-rows: repeat(var(--rows), minmax(0, 1fr)); background: #080e0d; }
	.slate span { min-width: 0; border: 1px solid #88704662; border-right-color: #080906; border-bottom-color: #070907; background: radial-gradient(ellipse at 50% 28%, #344239 0%, #1e2b26 48%, #101816 100%); box-shadow: inset 0 1px 2px #060807c9, inset 0 -1px #8d73412c; }
	.slate span.alternate { background: radial-gradient(ellipse at 50% 28%, #2b382f 0%, #1b2721 48%, #101816 100%); }
	.enchanted .slate span { border-top-color: #9978b27a; border-left-color: #9978b27a; background: radial-gradient(ellipse at 50% 30%, #443651, #2b1e3b 52%, #171220 100%); }
	.enchanted .slate span.alternate { background: radial-gradient(ellipse at 50% 30%, #3c2e48, #281c34 52%, #171220 100%); }
	.frame { position: absolute; inset: calc(-1 * var(--rail)); border: var(--rail) solid transparent; border-image: var(--f1) 32 round; box-shadow: 0 0 0 1px #342112, 0 0 0 3px #100d0a, 0 0 0 4px #ba934f80, 0 16px 35px #070604c7; }
	.frame::after { content: ''; position: absolute; inset: 0; box-shadow: inset 0 0 0 1px #ddbe8059, inset 0 1px 13px #040302aa; }
	.spread .hint { display: none; }

	.court-hud { position: absolute; z-index: 3; inset: 0; pointer-events: none; color: #ffe6ae; --gold: #ffe4a3; --gold-2: #d9a948; --emerald: #153a31; --ink: #100907;
		--rail-width: min(17vw, max(0px, calc(var(--vw) - var(--board-x) - var(--board-w) - 4vw))); --ease-pop: cubic-bezier(.3, 1.6, .5, 1); font-family: 'Cinzel', Georgia, serif; }
	.court-hud :is(strong, h2, h3, small, b, p, li, span) { text-shadow: 0 2px 2px var(--ink); }
	.logo { position: absolute; left: 2%; top: 2.7%; width: min(28vw, calc(var(--board-x) - 4vw)); height: auto; max-height: 12%; object-fit: contain; object-position: center; }
	h2, h3 { margin: 0; font-family: 'Cinzel Decorative', Georgia, serif; font-weight: 700; color: var(--gold); letter-spacing: .03em; }
	.panel { position: absolute; isolation: isolate; display: flex; flex-direction: column; align-items: center; text-align: center; padding: clamp(7px, .7vw, 14px) clamp(8px, .75vw, 16px); }
	.panel::before { content: ''; position: absolute; z-index: -1; inset: 0; border: clamp(8px, 1.1vw, 22px) solid transparent; border-image: var(--u1) 32 fill round; }
	.caption { margin: .4em 0 0; font-size: clamp(9px, .72vw, 14px); line-height: 1.25; color: #e8d6ad; opacity: .9; }

	/* Wheel */
	.dim { position: absolute; background: radial-gradient(closest-side, #07040cd8, #07040cb0); opacity: 0; transition: opacity .35s ease; }
	.dim.on { opacity: 1; }
	.wheel { position: absolute; opacity: 0; visibility: hidden; transition: left .42s cubic-bezier(.3, 1.25, .5, 1), top .42s cubic-bezier(.3, 1.25, .5, 1), width .42s cubic-bezier(.3, 1.25, .5, 1), height .42s cubic-bezier(.3, 1.25, .5, 1), opacity .3s, filter .3s;
		filter: brightness(.62) saturate(.55) drop-shadow(0 6px 8px #000a); }
	.wheel.shown { opacity: 1; visibility: visible; }
	.wheel.lit, .wheel.big { filter: brightness(1) saturate(1) drop-shadow(0 10px 22px #000c); }
	.wheel.big { z-index: 6; }
	.wheel.big.lit { animation: land-pop .42s cubic-bezier(.3, 1.8, .5, 1); }
	.wheel img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; }
	.flare { mix-blend-mode: screen; }
	.spell-tag { position: absolute; transform: translateY(-50%); display: flex; align-items: baseline; gap: .6em; white-space: nowrap; padding: 4px 9px; border-radius: 4px; background: linear-gradient(#1d2a26f0, #0f1714f0); border: 1px solid #a7854a; box-shadow: 0 3px 8px #0009; }
	.spell-tag.under { transform: translateX(-50%); flex-direction: row; align-items: baseline; gap: 6px; padding: 1px 8px 2px; }
	.spell-tag small { font-size: clamp(9px, .66vw, 13px); letter-spacing: .18em; text-transform: uppercase; color: #cdb98a; }
	.spell-tag strong { font-family: 'Cinzel Decorative', Georgia, serif; font-size: clamp(11px, .95vw, 19px); color: var(--gold); }

	.spell-card { position: absolute; z-index: 7; transform: translate(-50%, -50%); min-width: min(88vw, 470px); max-width: 92vw; padding: 16px 22px 14px; border-radius: 10px; text-align: left;
		animation: card-in .34s var(--ease-pop) both; }
	.spell-card.good { background: linear-gradient(180deg, #3a2a0ff2, #1c140af2); border: 2px solid #f1c86a; box-shadow: 0 0 0 1px #5d4416, 0 0 34px #ffcf6a77, 0 12px 28px #000c; }
	.spell-card.dud { background: linear-gradient(180deg, #2b2b30f2, #1a1a1ef2); border: 2px solid #77777e; box-shadow: 0 12px 28px #000c; filter: saturate(.25); }
	.spell-card .tag { position: absolute; top: -12px; left: 18px; padding: 2px 10px; border-radius: 3px; font-size: 12px; font-weight: 800; letter-spacing: .16em; text-transform: uppercase; }
	.good .tag { background: linear-gradient(#ffe7a4, #d6a344); color: #2a1a06; text-shadow: none; }
	.dud .tag { background: #55555c; color: #e6e6ea; text-shadow: none; }
	.card-row { display: flex; gap: 14px; align-items: center; }
	.card-row > img { width: clamp(44px, 4.2vw, 72px); flex: none; filter: drop-shadow(0 0 8px #ffcf6a88); }
	.dud .card-row > img { filter: grayscale(1) brightness(.85); }
	.spell-card h3 { font-size: clamp(18px, 1.9vw, 34px); line-height: 1.1; }
	.dud h3 { color: #d9d9de; }
	.spell-card p { margin: 4px 0 0; font-size: clamp(12px, 1vw, 19px); line-height: 1.3; color: #f3e6c8; }
	.dud p { color: #c9c9cf; }
	.morph { display: flex; align-items: center; gap: 8px; }
	.morph img { width: clamp(28px, 2.4vw, 46px); }

	.callout { position: absolute; z-index: 7; transform: translate(-50%, -50%); padding: 10px 22px; border-radius: 999px; white-space: nowrap; font-family: 'Cinzel Decorative', Georgia, serif; font-weight: 700;
		font-size: clamp(15px, 1.55vw, 30px); animation: callout-in 1.3s var(--ease-pop) both; box-shadow: 0 8px 20px #000b; }
	.callout.gold { background: linear-gradient(#3a2a0ff0, #20160af0); border: 2px solid #f1c86a; color: var(--gold); }
	.callout.grey { background: linear-gradient(#2c2a30f0, #19181cf0); border: 2px solid #8b8790; color: #ece6dc; }
	.callout.green { background: linear-gradient(#173f33f0, #0c231cf0); border: 2px solid #79d69a; color: #d9ffe3; }

	.equation { position: absolute; z-index: 7; transform: translate(-50%, -50%); display: flex; align-items: baseline; gap: .35em; padding: 12px 24px; border-radius: 10px; white-space: nowrap;
		background: linear-gradient(#2e220ef2, #160f07f2); border: 2px solid #f1c86a; box-shadow: 0 0 30px #ffcf6a55, 0 10px 26px #000c; font-family: 'Cinzel Decorative', Georgia, serif; font-weight: 700;
		font-size: clamp(16px, 1.7vw, 34px); color: var(--gold); animation: card-in .3s var(--ease-pop) both; }
	.equation .term { color: #fff3cf; min-width: 1ch; display: inline-block; }
	.equation .term:not(.hidden) { animation: bump .32s var(--ease-pop); }
	.equation .result { color: #9dffb4; }
	.equation .result:not(.hidden) { animation: bump .4s var(--ease-pop); }
	.hidden { visibility: hidden; }

	/* Counters (left column), meters (right column) */
	.counters { left: 2%; top: 15%; width: min(21vw, calc(var(--board-x) - 4vw)); gap: .24em; }
	.counters :is(.spins, .win-row) { position: relative; display: flex; align-items: baseline; justify-content: space-between; width: 100%; gap: .4em; font-variant-numeric: tabular-nums; }
	.counters small { font-size: clamp(10px, .8vw, 15px); letter-spacing: .12em; text-transform: uppercase; color: #d8c391; }
	.counters .spins strong { font-family: 'Cinzel Decorative', Georgia, serif; font-size: clamp(16px, 1.5vw, 30px); }
	.win-row strong { white-space: nowrap; }
	.win-row strong { font-family: 'Cinzel Decorative', Georgia, serif; font-size: clamp(13px, 1.24vw, 25px); color: #fff1c9; display: inline-block; }
	.win-row.total strong { color: #9dffb4; }
	.meters { position: absolute; top: calc(var(--board-y) + 1vh); right: 2%; width: var(--rail-width); display: grid; gap: .75vh; }
	.meters .panel { position: relative; }
	.hoard h2, .candles h2, .hint h2 { font-size: clamp(12px, 1.15vw, 24px); }
	.hoard-value { position: relative; }
	.hoard-value strong { display: inline-block; font-family: 'Cinzel Decorative', Georgia, serif; font-size: clamp(20px, 2.3vw, 46px); color: #9dffb4; line-height: 1.1; }
	.hoard .state { font-size: clamp(9px, .74vw, 14px); color: #c8f3d1; letter-spacing: .06em; }
	.hoard.inactive .hoard-value strong { color: #a9a49a; }
	.hoard.inactive .state { color: #cfc6b4; padding: 1px 8px; border: 1px solid #8a8274; border-radius: 3px; }
	.groups { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; width: 100%; margin-top: .4em; }
	.group { display: flex; flex-direction: column; align-items: center; padding: 5px 3px 6px; border-radius: 5px; border: 1px solid #a7854a44; background: #0c0a0a55; }
	.group.next { border-color: #f1c86aaa; box-shadow: inset 0 0 10px #f1c86a33; }
	.group.reached { border-color: #9dffb4aa; background: #12301f66; }
	.group b { font-size: clamp(9px, .72vw, 14px); color: var(--gold); letter-spacing: .05em; margin-top: 2px; }
	.group ul { margin: 2px 0 0; padding: 0; list-style: none; font-size: clamp(8px, .6vw, 12px); line-height: 1.18; color: #ecdcb6; }
	.pips { display: flex; width: 100%; height: clamp(22px, 2.6vw, 50px); }
	.pip { position: relative; flex: 1; min-width: 0; }
	.pip img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; }
	.pip-glow { mix-blend-mode: screen; }
	.pip-glow.fresh { animation: pip-light .7s ease-out; }

	.hint { right: 2%; top: calc(var(--board-y) + var(--board-h) * .18); width: min(14vw, var(--rail-width)); gap: .2em; }
	.hint-title { display: flex; align-items: center; gap: .4em; }
	.hint .book { width: clamp(24px, 2.6vw, 50px); filter: drop-shadow(0 0 8px #c58cff88); }
	.hint small { font-size: clamp(9px, .8vw, 15px); color: #e0cc9c; }
	.hint ul { list-style: none; margin: .5em 0 0; padding: 0; width: 100%; display: grid; gap: .3em; }
	.hint li { display: flex; align-items: center; justify-content: space-between; gap: 6px; padding: 3px 6px; border-radius: 4px; background: #0b0a0a66; border: 1px solid #a7854a33; }
	.hint li b { font-size: clamp(11px, .95vw, 18px); color: var(--gold); }
	.hint li strong { font-size: clamp(11px, .95vw, 18px); color: #fff1c9; }

	.pop { position: absolute; right: -6px; top: -12px; font-style: normal; font-family: 'Cinzel Decorative', Georgia, serif; font-weight: 700; color: #9dffb4; font-size: clamp(14px, 1.3vw, 26px);
		animation: pop-up 1.8s ease-out both; }
	.bump { animation: bump .32s var(--ease-pop); }

	.flight { position: absolute; z-index: 8; pointer-events: none; font-family: 'Cinzel Decorative', Georgia, serif; font-weight: 700; white-space: nowrap; }
	.flight.plate { padding: 2px 10px; border-radius: 5px; background: linear-gradient(#9a6a35, #5e3b19); border: 2px solid #f1c86a; color: #fff1c4; font-size: clamp(16px, 1.5vw, 30px); box-shadow: 0 0 16px #ffcf6a99; }
	.flight.hoard { padding: 2px 10px; border-radius: 5px; background: #173f33; border: 2px solid #9dffb4; color: #d9ffe3; font-size: clamp(16px, 1.5vw, 30px); box-shadow: 0 0 16px #79d69a99; }
	.flight.win { color: #fff1c9; font-size: clamp(18px, 1.7vw, 34px); text-shadow: 0 0 12px #ffcf6a, 0 2px 2px #000; }
	.flight.flame { width: 22px; height: 30px; border-radius: 50% 50% 45% 45% / 62% 62% 38% 38%; background: radial-gradient(circle at 50% 70%, #fff6c8, #ffc24a 40%, #ff7a1a 70%, transparent 72%); box-shadow: 0 0 18px #ffb347; }
	.flight.trail { z-index: 7; box-shadow: none; }

	.stage-banner { position: absolute; z-index: 9; left: 0; right: 0; top: 38%; transform: translateY(-50%); padding: 2.2vh 4vw 2.6vh; text-align: center;
		background: linear-gradient(90deg, transparent, #1b1208f2 12%, #2c1f0bf7 50%, #1b1208f2 88%, transparent); border-block: 2px solid #f1c86a; box-shadow: 0 0 40px #ffcf6a44;
		animation: banner-in 2.8s cubic-bezier(.2, .9, .3, 1) both; }
	.stage-banner small { letter-spacing: .3em; text-transform: uppercase; color: #d8c391; font-size: clamp(11px, 1vw, 18px); }
	.stage-banner h2 { font-size: clamp(26px, 3.6vw, 68px); }
	.stage-banner .chips { display: flex; justify-content: center; flex-wrap: wrap; gap: 10px; margin-top: 8px; }
	.stage-banner .chips span { padding: 4px 14px; border-radius: 999px; border: 1px solid #9dffb4; background: #12301fcc; color: #d9ffe3; font-size: clamp(12px, 1.2vw, 22px); }

	.scrim { position: absolute; inset: 0; z-index: 9; background: #07050bb0; animation: fade-in .3s ease both; }

	/* Portrait: Croakus, spell slot and counters share the band above the board; meters sit below it. */
	.portrait .logo { left: 50%; transform: translateX(-50%); width: 85%; height: auto; top: 3%; }
	.portrait .counters { left: auto; right: 2.5%; top: 12.4%; width: 39%; padding: 6px 8px; gap: 1px; }
	.portrait .counters small { font-size: 9px; letter-spacing: .06em; }
	.portrait .counters .spins strong, .portrait .win-row strong { font-size: clamp(10px, 3vw, 13px); }
	.portrait .meters { top: calc(var(--board-bottom) + 6px); left: var(--board-x); right: auto; width: var(--board-w); grid-template-columns: .72fr 1.6fr; gap: 5px; }
	.portrait .meters .panel { padding: 5px 5px 4px; }
	.portrait .meters .panel::before { border-width: 7px; }
	.portrait .hoard h2, .portrait .candles h2 { font-size: 11px; }
	.portrait .groups { gap: 3px; margin-top: 2px; }
	.portrait .group { padding: 2px 2px 3px; }
	.portrait .group ul { display: none; }
	.next-reward { margin: 3px 0 0; font-size: 9px; line-height: 1.2; color: #ecdcb6; }
	.next-reward b { color: var(--gold); }
	.portrait .caption { display: none; }
	.portrait .hoard-value strong { font-size: 22px; }
	.portrait .hoard .state { font-size: 9px; }
	.portrait .group b { font-size: 8.5px; margin-top: 0; }
	.portrait .pips { height: 22px; }
	.portrait .hint { right: 3%; top: 12.4%; width: 50%; padding: 8px 10px; }
	.portrait .hint .book { width: 21px; }
	.portrait .hint ul { margin-top: 3px; gap: 2px; }
	.portrait .hint li { padding: 1px 5px; }
	.retrigger-note { position: absolute; top: calc(var(--board-bottom) + 12px); left: 6%; right: 6%; margin: 0; padding: 4px 8px; text-align: center; color: #ffe4a3; background: #151018de; border-radius: 3px; font-size: clamp(10px, 2.8vw, 13px); }
	.portrait .spell-card { min-width: 0; width: 92vw; }
	.portrait .equation { font-size: 15px; padding: 8px 12px; width: max-content; max-width: calc(100vw - 18px); flex-wrap: wrap; justify-content: center; }
	.portrait .callout { font-size: 14px; }
	.portrait.compact .hint { top: 10.2%; padding: 4px 7px; }
	.portrait.compact .hint small { display: none; }
	.portrait.compact .hint li { padding-block: 0; }
	.portrait.compact .hint li :is(b, strong) { font-size: 10px; }
	.portrait.compact .counters { top: 9.8%; width: 43%; padding: 4px 6px; }
	.portrait.compact .counters small { font-size: 8px; letter-spacing: 0; }
	.portrait.compact .meters { width: calc(100% - 16px); left: 8px; grid-template-columns: 29% minmax(0, 1fr); }
	.portrait.compact .meters .panel { padding: 4px 3px 3px; line-height: 1.15; }
	.portrait.compact .meters h2 { font-size: 10px; }
	.portrait.compact .hoard .state { padding-inline: 2px; }
	.portrait.compact .next-reward { display: none; }
	.portrait.compact .pips { height: 16px; }

	.compact:not(.portrait) .caption { display: none; }
	@media (max-height: 560px) and (orientation: landscape) {
		.caption, .hint .book, .hoard .state { display: none; }
		.meters { gap: 4px; top: calc(var(--board-y) - 2px); }
		.meters .panel, .hint, .counters { padding: 5px 6px; }
		.meters .panel::before, .hint::before, .counters::before { border-width: 7px; }
		.pips { height: 18px; }
		.group ul { font-size: 7.5px; }
		.hint ul { margin-top: 2px; gap: 2px; }
		.counters { top: 15%; }
		.hint { width: min(17vw, var(--rail-width)); }
		.counters small { letter-spacing: 0; }
	}

	@keyframes fade-in { from { opacity: 0; } to { opacity: 1; } }
	@keyframes land-pop { 0% { scale: 1; } 35% { scale: 1.07; } 100% { scale: 1; } }
	@keyframes card-in { from { opacity: 0; transform: translate(-50%, -50%) scale(.82); } to { opacity: 1; transform: translate(-50%, -50%) scale(1); } }
	@keyframes callout-in { 0% { opacity: 0; transform: translate(-50%, -30%) scale(.85); } 14% { opacity: 1; transform: translate(-50%, -50%) scale(1); } 100% { opacity: 1; transform: translate(-50%, -50%) scale(1); } }
	@keyframes bump { 0% { transform: scale(1); } 40% { transform: scale(1.18); } 100% { transform: scale(1); } }
	@keyframes pop-up { 0% { opacity: 0; transform: translateY(8px) scale(.6); } 15% { opacity: 1; transform: translateY(0) scale(1.15); } 70% { opacity: 1; transform: translateY(-6px) scale(1); } 100% { opacity: 0; transform: translateY(-16px); } }
	@keyframes pip-light { 0% { opacity: 0; transform: scale(2.2); } 45% { opacity: 1; transform: scale(1.2); } 100% { transform: scale(1); } }
	@keyframes banner-in { 0% { opacity: 0; transform: translateY(-50%) scaleY(.2); } 12% { opacity: 1; transform: translateY(-50%) scaleY(1.06); } 18% { transform: translateY(-50%) scaleY(1); } 88% { opacity: 1; } 100% { opacity: 0; transform: translateY(-50%); } }
	@media (prefers-reduced-motion: reduce) {
		.wheel { transition: opacity .2s; }
		.wheel.big.lit { animation: none; }
		.spell-card, .callout, .equation, .stage-banner, .bump, .pop, .pip-glow.fresh, .equation .term, .equation .result { animation: none !important; }
		.spell-card, .equation, .callout { transform: translate(-50%, -50%); }
		.stage-banner { transform: translateY(-50%); }
	}
</style>
