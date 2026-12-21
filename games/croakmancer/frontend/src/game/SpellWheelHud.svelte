<script lang="ts">
	import type { Layout } from 'studio-slot-pixi';
	import { anchorAction, SEGMENT, type CourtState } from './court.svelte';
	import { asset } from './presentation';
	import { spellEffect } from './rules';
	import { wheelIcons } from './spell-wheel';

	const { court, board, layout, bonus, portrait, split, compact, fast, reading, caption, wheelBox, money, t, symbolArt, symbolName }: {
		court: CourtState;
		board: { x: number; y: number; width: number; height: number };
		layout: Layout;
		bonus: boolean;
		portrait: boolean;
		split: boolean;
		compact: boolean;
		fast: boolean;
		reading: boolean;
		caption: string;
		wheelBox: { x: number; y: number; size: number } | null;
		money: (amount: number) => string;
		t: (key: string, v?: Record<string, string | number>) => string;
		symbolArt: (id: string) => string;
		symbolName: (id: string) => string;
	} = $props();

	const anchor = anchorAction(court);
	const WHEEL_ART_SIZE = 448;
	const rimArt = asset('ui/W1/rim_spokes_hub_2x.png');
	const card = $derived(court.card);

	// A resize moves the whole stage, not just the wheel. Finish any CSS flight
	// to the new anchor before the browser paints a frame in the old position.
	function pinWheel(node: HTMLElement, _layout: Layout) {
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
</script>

<div class="spell-layer" class:portrait class:split class:compact class:fast>
	<!-- Board dim while the wheel is cast over it -->
	<div class="dim" class:on={court.wheel.mode === 'big'} style:left={`${board.x}px`} style:top={`${board.y}px`} style:width={`${board.width}px`} style:height={`${board.height}px`} use:anchor={'board'}></div>

	<!-- Spell Wheel: hidden in the base game; still and dim until a spellCast; spins once per cast. -->
	{#if wheelBox && bonus}
		<div class="wheel" class:shown={bonus && court.wheel.mode !== 'hidden'} class:big={court.wheel.mode === 'big'} class:lit={court.wheel.lit}
			data-spell={court.wheel.lit ? court.wheel.segment : undefined}
			role="img" aria-label={court.wheel.lit && court.lastSpell ? `${t('hexWheel')}: ${court.comboSpells.length === 2 ? `${t(`spell_${court.comboSpells[0]}`)} + ${t(`spell_${court.comboSpells[1]}`)}` : t(`spell_${court.lastSpell}`)}` : t('hexWheel')} use:anchor={'wheel'} use:pinWheel={layout}
			style:--art-size={`${WHEEL_ART_SIZE}px`} style:--wheel-travel={fast ? '180ms' : '380ms'}
			style:transform={`translate(${wheelBox.x}px, ${wheelBox.y}px) scale(${wheelBox.size / WHEEL_ART_SIZE})`}>
			<svg class="rosette" viewBox="-224 -224 448 448" fill="none" aria-hidden="true">
				<circle r="228" fill="#201226" stroke="#9a632b" stroke-width="4" />
				<circle r="225" stroke="#ffe1a3" stroke-width="2" />
				<circle r="219" stroke="var(--glass)" stroke-dasharray="1 9.918" stroke-width="6" />
				{#each Array(16) as _, i (i)}
					<g transform={`rotate(${i * 22.5})`} stroke="#d3a355" stroke-width="1.5">
						<path d="M-43 -222 Q-14 -229 0 -251 Q14 -229 43 -222 Q0 -233 -43 -222Z" fill="#321d32" />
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
						<stop stop-color="#7a3819" /><stop offset=".29" stop-color="#ffd970" /><stop offset=".47" stop-color="#fff3b1" /><stop offset=".54" stop-color="#db8833" /><stop offset=".85" stop-color="#ffe895" /><stop offset="1" stop-color="#9b5026" />
					</linearGradient>
					<radialGradient id="w1-jade" cx=".32" cy=".24" r=".76">
						<stop stop-color="#effff5" /><stop offset=".23" stop-color="#69ffda" /><stop offset=".6" stop-color="#058960" /><stop offset="1" stop-color="#073c30" />
					</radialGradient>
				</defs>
				<g transform="rotate(45 224 224)">
					<path d="M175 39 Q201 18 207 5 L224 13 241 5 Q247 18 273 39 Q244 37 224 48 Q204 37 175 39Z" fill="url(#w1-brass)" stroke="#42191a" stroke-width="3" />
					<path d="M189 34 208 17 224 29 240 17 259 34 224 39Z" fill="#491830" stroke="#965a20" stroke-width="2" />
					<g transform={`rotate(${court.wheel.pointer} 224 25)`}>
						<path d="M224 70 Q214 47 201 36 L224 14 247 36 Q234 47 224 70Z" fill="url(#w1-brass)" stroke="#301015" stroke-width="4" stroke-linejoin="round" />
						<path d="M224 62 211 37 224 32Z" fill="#fff4ae" /><path d="M224 62 237 37 224 32Z" fill="#9a5119" />
					</g>
					<circle cx="224" cy="25" r="19" fill="url(#w1-brass)" stroke="#38141b" stroke-width="3" />
					<circle cx="224" cy="25" r="12" fill="url(#w1-jade)" stroke="#482410" stroke-width="3" />
					<path d="M216 25 224 16 232 25 224 34Z" fill="none" stroke="#e2ffcb" stroke-opacity=".66" stroke-width="1.5" />
				</g>
			</svg>
		</div>
		{#if reading && !portrait && court.wheel.mode !== 'big'}
			<div class="cast-read" style:width={`${Math.max(0, wheelBox.x - board.x - 9)}px`}
				style:left={`${board.x}px`} style:top={`${wheelBox.y + wheelBox.size / 2}px`}>
				<span>{caption}</span><b>{money(court.matchAmount)}</b>
			</div>
		{/if}
		{#if reading && court.matches.length > 1 && court.wheel.mode !== 'big'}
			<div class="spell-tag shares" class:under={portrait} class:paired={!portrait && court.matches.length > 2}
				style:left={portrait ? undefined : `${wheelBox.x + wheelBox.size + 8}px`}
				style:top={portrait ? undefined : `${wheelBox.y + wheelBox.size / 2}px`}>
				{#each court.matches as group (group.symbol)}
					<span><img src={symbolArt(group.symbol)} alt={symbolName(group.symbol)} />{money(group.amount)}</span>
				{/each}
			</div>
		{:else if court.wheel.mode === 'slot' && court.wheel.lit && court.lastSpell}
			<div class="spell-tag" class:combo={court.comboSpells.length === 2} data-school={court.lastSpell} class:under={portrait}
				style:left={portrait ? undefined : `${wheelBox.x + wheelBox.size + 8}px`}
				style:top={portrait ? undefined : `${wheelBox.y + wheelBox.size / 2}px`}>
				{#if court.comboSpells.length === 2}
					<span class="pill">{t('doubleHexShort')}</span>
					<img data-emblem={court.comboSpells[0]} src={asset(`ui/W1/icon_${SEGMENT[court.comboSpells[0]]}_2x.png`)} alt="" />
					<img data-emblem={court.comboSpells[1]} src={asset(`ui/W1/icon_${SEGMENT[court.comboSpells[1]]}_2x.png`)} alt={t('spellSlot')} />
					<strong>{t(`spell_${court.comboSpells[0]}`)} + {t(`spell_${court.comboSpells[1]}`)}</strong>
				{:else if court.comboSpells.length === 1}
					<span class="pill">{t('doubleHexBadge', { step: 1 })}</span>
					<img data-emblem={court.lastSpell} src={asset(`ui/W1/icon_${SEGMENT[court.lastSpell]}_2x.png`)} alt={t('spellSlot')} />
					<strong>{t(`spell_${court.lastSpell}`)}</strong>
				{:else if court.lastGuaranteed}
					<span class="pill">{t('spellGuaranteed')}</span>
					<img data-emblem={court.lastSpell} src={asset(`ui/W1/icon_${SEGMENT[court.lastSpell]}_2x.png`)} alt={t('spellSlot')} />
					<strong>{t(`spell_${court.lastSpell}`)}</strong>
				{:else}
					<img data-emblem={court.lastSpell} src={asset(`ui/W1/icon_${SEGMENT[court.lastSpell]}_2x.png`)} alt={t('spellSlot')} /><strong>{t(`spell_${court.lastSpell}`)}</strong>
				{/if}
			</div>
		{/if}
	{/if}

	<!-- Spell result: plainly good (gold) or a dud (grey) -->
	{#if card}
		{#key card.key}
			<div class="spell-card" data-school={card.spell} class:good={card.good} class:dud={!card.good} style:left={`${board.x + board.width / 2}px`}>
				<span class="tag">{card.combo ? t('doubleHexBadge', { step: card.combo }) : card.guaranteed ? t('spellGuaranteed') : card.good ? t('spellGood') : t('spellNone')}</span>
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
</div>

<style>
	.spell-layer { display: contents; }
	.spell-layer :is(strong, h3, b, p, span) { text-shadow: 0 2px 2px var(--ink); }
	h3 { margin: 0; font-family: var(--ui-font); font-weight: 700; color: var(--gold); letter-spacing: .03em; }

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

	@media (max-height: 740px) {
		.portrait .spell-tag.under { padding-block: 0; }
	}
	.portrait .spell-card { width: 92vw; }
	.portrait.split .spell-tag.under { right: var(--meter-inset); }
	.portrait.compact .spell-tag.under { padding-inline: 4px; }
	@media (max-height: 560px) and (orientation: landscape) {
		.spell-card { padding: 8px; text-align: center; }
		.card-row { gap: 6px; }
		.card-row > img, .morph img { display: none; }
		.spell-card .tag { left: 50%; transform: translateX(-50%); white-space: nowrap; }
		.card-row > div { width: 100%; }
		.spell-card h3 { font-size: 18px; }
		.spell-card p { font: 550 13px/1.21 var(--ui-font-body); }
	}
	@keyframes spell-card-in { from { opacity: 0; transform: translate(-50%, 6px) scale(.94); } to { opacity: 1; transform: translateX(-50%); } }
	@media (prefers-reduced-motion: reduce) {
		.wheel { transition: opacity .2s; }
		.spell-card { animation: none !important; }
	}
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
	.cast-read b {
		color: #fff3c8; font: 800 clamp(10px,8.8cqw,24px)/1 var(--ui-font-body); font-variant-numeric: tabular-nums;
		letter-spacing: -.035em; padding-inline-start: .52em; margin: .28em .38em;
		border-inline-start: 1px solid #cda65eaa; text-shadow: 0 2px 2px #050f11;
	}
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
	.spell-tag .pill {
		padding: 2px 5px; border-radius: 3px;
		background: linear-gradient(#ffe7a4, #d6a344); color: #2a1a06;
		font: 800 10px/1.15 var(--ui-font-body); letter-spacing: .07em; text-transform: uppercase;
		text-shadow: none;
	}
	.spell-tag[data-school] strong { color: var(--school); font: 800 clamp(16px, 2.35dvh, 23px)/1.1 var(--ui-font-body); }
	.spell-tag.combo strong { font-size: clamp(13px, 1.95dvh, 19px); }
	.spell-tag img { width: clamp(24px, 4.2dvh, 42px); }
	.spell-tag.combo img { width: clamp(20px, 3.4dvh, 32px); }
	.portrait .spell-tag[data-school] { padding: 0 7px; gap: 4px; }
	.portrait .spell-tag .pill { padding: 1px 4px; font-size: 9px; }
	.portrait .spell-tag[data-school] strong { font-size: clamp(14px, 4.2vw, 16px); }
	.portrait .spell-tag.combo strong { font-size: clamp(11px, 3.2vw, 14px); }
	.portrait .spell-tag img { width: 17px; }
	.portrait .spell-tag.combo img { width: 14px; }
	@media (orientation: landscape) and (max-height: 560px) {
		.spell-tag[data-school] { gap: 2px; padding: 1px 4px; }
		.spell-tag .pill { padding: 1px 4px; font-size: 9px; }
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
</style>
