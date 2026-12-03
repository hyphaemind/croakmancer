<script lang="ts">
	import { onMount } from 'svelte';
	import { asset } from './presentation';
	import { GAME } from '../generated/game';
	import { M, triggerTable } from './rules';

	type Props = { t: (key: string, v?: Record<string, string | number>) => string; title: string; logo: string; library: { src: string; srcset: string; sizes: string }; onclose: () => void };
	const { t, title, logo, library, onclose }: Props = $props();
	const triggers = triggerTable();
	const example = Array.from({ length: 12 }, (_, i) => [1, 4, 7, 10].includes(i) ? 'S' : ['L4','H2','L3','L2'][i % 4]);
	const signs = M.hexWheel.plates.slice(0, 3);
	const sum = signs.reduce((total, value) => total + value, 0);
	const maxWin = `${new Intl.NumberFormat('en-US').format(GAME.betModes.base.maxWin)}×`;
	const exhibits = ['introHex', 'royalHoard', 'introCapTitle'] as const;
	let exhibit = $state<(typeof exhibits)[number]>('introHex');
	let panel: HTMLDialogElement;
	onMount(() => {
		panel.showModal();
		return () => { if (panel.open) panel.close(); };
	});
</script>

{#snippet heading(title: string)}
	{@const division = title.lastIndexOf(' ')}
	<h2>{#if division > 0}<span>{title.slice(0, division)}</span> <span>{title.slice(division + 1)}</span>{:else}{title}{/if}</h2>
{/snippet}

<dialog class="intro" bind:this={panel} aria-labelledby="croak-intro-title" {onclose}>
	<img class="library" {...library} alt="" draggable="false" />
	<div class="composition">
		<p class="eyebrow">{t('introKicker')}</p>
		<h1 id="croak-intro-title"><img src={logo} alt={title} draggable="false" /></h1>
		<img class="portrait-hero" src={asset('ui/croakus_stand.webp')} alt="" draggable="false" />
		<div class="exhibits" role="group" aria-label={t('introExhibits')}>
			{#each exhibits as id (id)}
				<button type="button" aria-pressed={exhibit === id} aria-controls={`exhibit-${id}`} onclick={() => (exhibit = id)}>{t(id)}</button>
			{/each}
		</div>
		<div class="cabinets" style:--carving={`url('${asset('ui/F1_reel_frame_9slice.png')}')`}>
			<section id="exhibit-introHex" class="hex-card" class:current={exhibit === 'introHex'}>
				<div class="illustration" aria-hidden="true">
					<div class="mini-board">
						{#each example as id, index (index)}<div class:scatter={id === 'S'}><img src={asset(`symbols/${id}.png`)} alt="" draggable="false" /></div>{/each}
					</div>
				</div>
				<div class="copy">{@render heading(t('introHex'))}
					{#if triggers[0]}<p class="hex-rule">{t('introHexText', { books: triggers[0].books })}</p>{/if}
					<ul aria-label={t('introHexTable')}>
						{#each triggers as row (row.books)}
							<li><strong>{row.books}</strong><span aria-hidden="true">→</span><span>{t('introHexSpins', row)}</span></li>
						{/each}
					</ul>
				</div>
			</section>
			<section id="exhibit-royalHoard" class="hoard-card" class:current={exhibit === 'royalHoard'}>
				<div class="illustration" aria-hidden="true">
					<div class="toads">{#each signs as value (value)}<span><img src={asset('symbols/T.png')} alt="" draggable="false" /><b>×{value}</b></span>{/each}</div>
					<span class="hoard-sum">+{sum}</span>
				</div>
				<div class="copy">{@render heading(t('royalHoard'))}<p>{t('introHoardShort')}</p></div>
			</section>
			<section id="exhibit-introCapTitle" class="cap-card" class:current={exhibit === 'introCapTitle'}>
				<div class="illustration">
					<img class="throne" src={asset('ui/croakus_stand.webp')} alt="" draggable="false" />
					<strong class="max-win">{maxWin}</strong>
				</div>
				<div class="copy">{@render heading(t('introCapTitle'))}<p>{t('introCapShort')}</p></div>
			</section>
		</div>
		<footer><form method="dialog"><button class="enter" type="submit">{t('introContinue')}</button></form></footer>
	</div>
</dialog>

<style>
	.intro { position: fixed; inset: 0; box-sizing: border-box; width: 100%; height: 100%; max-width: none; max-height: none; margin: 0; padding: 0; border: 0; overflow: auto; overscroll-behavior: contain; isolation: isolate; color: #f5e6c8; background: #100d0d; }
	.intro::backdrop { background: #100d0d; }
	.library, .intro::before { position: fixed; inset: 0; width: 100%; height: 100%; pointer-events: none; }
	.library { object-fit: cover; object-position: center; z-index: -2; }
	.intro::before { content: ''; z-index: -1; background: radial-gradient(ellipse at 50% 26%, #e3a34b14, #080e0cbf 82%), linear-gradient(0deg, #090e0e 0%, #10131220 62%, #10100c38); }
	.composition { display: flex; flex-direction: column; justify-content: center; align-items: center; gap: clamp(10px, 1.65dvh, 20px); min-height: 100%; box-sizing: border-box; margin-inline: auto; padding: max(12px, env(safe-area-inset-top)) max(14px, env(safe-area-inset-right), env(safe-area-inset-left)) max(14px, env(safe-area-inset-bottom)); }
	.eyebrow { color: #f6d58c; font: 750 clamp(.61rem, 1vw, .85rem)/1.3 var(--ui-font-body); letter-spacing: .24em; margin: 0 0 -2px; text-align: center; text-transform: uppercase; text-shadow: 0 2px 8px #000; }
	h1 { width: min(94vw, 740px, 85dvh); margin: 0; line-height: 0; }
	h1 img { display: block; width: 100%; height: auto; object-fit: contain; filter: drop-shadow(0 4px 3px #120f06) drop-shadow(0 10px 26px #070603de); }
	.portrait-hero, .exhibits { display: none; }
	.cabinets { width: min(100%, 1190px, 143dvh); display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: clamp(12px, 2.3vw, 36px); padding-block: 4px clamp(8px, 2.4dvh, 26px); }
	section {
		--ink: #ffd677;
		--ink-light: #fff5cc;
		--ink-dark: #a16a31;
		--light: #98663b;
		position: relative; isolation: isolate; display: grid; grid-template-rows: auto 1fr; box-sizing: border-box; min-width: 0;
		min-block-size: min(61dvh, 720px); container-type: inline-size; border: 1px solid #b98a4d; border-radius: 7px;
		padding: clamp(8px, .9vw, 14px); text-align: center;
		background: linear-gradient(155deg, #302820, #171415 58%, #101211);
		box-shadow: inset 0 0 0 2px #0b0907, inset 0 0 0 4px #7a55374f, 0 14px 28px #000b, 0 0 0 2px #080706;
	}
	section::before { content: ''; position: absolute; inset: 0; border: clamp(8px, .85vw, 15px) solid transparent; border-image: var(--carving) 32 round; pointer-events: none; z-index: 2; }
	section::after {
		content: ''; position: absolute; width: clamp(12px, 1.15vw, 20px); aspect-ratio: 1;
		top: 0; left: 50%; translate: -50% -50%; rotate: 45deg; pointer-events: none; z-index: 3;
		background: linear-gradient(135deg, var(--ink-light), var(--ink-dark));
		border: 1px solid #ffde8c; box-shadow: inset 0 0 0 2px #81552185, 0 0 12px var(--light), 0 2px 8px #000c;
	}
	.hex-card { --ink: #ecc4ff; --ink-light: #fff0ff; --ink-dark: #86529d; --light: #8852ae; }
	.hoard-card { --light: #34735b; translate: 0 clamp(4px, 2.2dvh, 20px); }
	.illustration {
		display: grid; place-items: center; height: clamp(108px, 32dvh, 400px); position: relative; isolation: isolate; overflow: hidden;
		background: radial-gradient(ellipse at 50% 63%, var(--light), #121018 74%);
		border: 1px solid #98744266; border-bottom-color: #bd935985; border-radius: 3px 3px 0 0;
		box-shadow: inset 0 0 28px 6px #0907098c;
	}
	.illustration::before {
		content: ''; position: absolute; z-index: -1; inset: 0; pointer-events: none;
		background: repeating-radial-gradient(ellipse at 50% 64%, transparent 0 25px, #f1ce8d13 25px 26px, transparent 26px 44px);
		mask-image: radial-gradient(ellipse at 50% 55%, #000, transparent 76%);
	}
	.mini-board { width: min(87%, 350px, 39dvh); display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 2px; transform: rotate(-4deg); box-shadow: 0 10px 21px #0f061bc9; }
	.mini-board > div { background: #16191c; border: 1px solid #91724b65; aspect-ratio: 1; }
	.mini-board > div.scatter { position: relative; background: radial-gradient(#8e53ba, #472956); border-color: #dfa9ff; box-shadow: inset 0 0 9px #e8a2fb80, 0 0 13px #c478f293; }
	.mini-board img { display: block; width: 100%; aspect-ratio: 1; object-fit: contain; }
	.toads { display: flex; align-items: end; justify-content: center; width: 97%; transform: translateY(-8%); }
	.toads span { position: relative; display: grid; place-items: center; width: min(37%, 154px); flex: 0 0 auto; }
	.toads span + span { margin-inline-start: -5%; }
	.toads span:first-child { transform: rotate(-11deg) translateY(8%); }
	.toads span:last-child { transform: rotate(11deg) translateY(8%); }
	.toads img { width: 100%; height: auto; object-fit: contain; scale: 1.15; filter: drop-shadow(0 3px 6px #070e0b); }
	.toads b { position: absolute; inset: 21.5% auto auto 50%; translate: -50% -50%; font: 800 clamp(.85rem, 2.2vw, 1.6rem)/1 var(--ui-font-body); color: #ffe9b4; text-shadow: 0 1px 2px #211106, 0 0 4px #211106; }
	.hoard-sum, .max-win {
		position: absolute; bottom: 5%; font: 850 clamp(1rem, 3vw, 2.5rem)/1 var(--ui-font); font-variant-numeric: tabular-nums; color: #fff3cc;
		text-shadow: 0 2px #241508; border: 1px solid #cda760; border-radius: 4px; background: linear-gradient(#315a45, #18271f);
		padding: .14em .38em; box-shadow: inset 0 0 0 2px #f8d58d25, 0 3px 11px #0b0b0c;
	}
	.max-win { font-size: clamp(1.15rem, 11cqi, 3rem); background: linear-gradient(#694f2c, #29180e); }
	.throne { display: block; width: 96%; height: 96%; object-fit: contain; object-position: center; position: absolute; inset: 0 2% 4%; filter: drop-shadow(0 5px 12px #141008); }
	.copy { display: flex; flex-direction: column; align-items: center; justify-content: center; padding: clamp(8px, 1.4dvh, 21px) 5px clamp(8px, 1.7dvh, 23px); }
	h2 { margin: 0 0 clamp(7px, 1.5dvh, 16px); max-inline-size: 100%; color: var(--ink); font: 900 clamp(2rem, 18cqi, 4.85rem)/.92 var(--ui-font); letter-spacing: -.055em; text-wrap: balance; }
	h2 span { display: block; padding-inline: .055em; filter: drop-shadow(0 2px 0 var(--ink-dark)) drop-shadow(0 4px 2px #070609); }
	@supports (background-clip: text) {
		h2 span { color: transparent; background: linear-gradient(var(--ink-light) 24%, var(--ink) 60%, var(--ink-dark) 108%); background-clip: text; }
	}
	.copy p { max-width: 29ch; color: #eee2cf; }
	p, ul { margin: 0; font: 550 clamp(.75rem, 1.1vw, .875rem)/1.4 var(--ui-font-body); text-wrap: pretty; }
	ul { display: flex; justify-content: center; gap: 4px; flex-wrap: wrap; list-style: none; padding: 0; font-variant-numeric: tabular-nums; }
	.hex-rule { margin-bottom: 8px; }
	li { display: flex; align-items: center; gap: 4px; padding: 3px 5px; color: #f6e5ff; white-space: nowrap; border: 1px solid #d4a2e943; border-radius: 3px; background: #2d1d36; font-size: .74rem; }
	li strong { color: #fff4ff; }
	li [aria-hidden] { color: #dbaeef; }
	button { cursor: pointer; }
	.enter { min-height: 46px; padding: 8px clamp(20px, 5vw, 54px); border: 1px solid #b48133; border-radius: 5px; background: var(--court-cta); box-shadow: inset 0 0 0 2px #6d4b262e, 0 4px 13px #030201a0; color: #181209; font: 900 clamp(.79rem, 2.5vw, 1rem)/1.2 var(--ui-font); letter-spacing: .09em; }
	@media (hover: hover) { .enter:hover { filter: brightness(1.08); } }
	button:focus-visible { outline: 2px solid #e6b94e; outline-offset: 3px; }
	.enter:focus-visible { outline-offset: -5px; outline-color: #362412; }
	@media (max-height: 545px) and (orientation: landscape) {
		.composition { gap: 5px; padding-block: max(7px, env(safe-area-inset-top)) max(8px, env(safe-area-inset-bottom)); }
		h1 { width: min(75vw, 70dvh); }
		.cabinets { width: min(100%, 850px, 179dvh); gap: 10px; padding-bottom: 5px; }
		section { min-block-size: 0; padding: 6px; }
		.hoard-card { translate: none; }
		.illustration { height: clamp(65px, 25dvh, 140px); }
		.mini-board { width: min(88%, 31dvh); }
		.toads span { width: min(36%, 18dvh); }
		.hoard-sum, .max-win { font-size: 1rem; }
		h2 { font-size: clamp(1.18rem, min(19cqi, 8dvh), 2.65rem); margin-bottom: 5px; }
		.copy { padding-block: 6px 4px; }
		.hex-rule { margin-bottom: 4px; }
		li { font-size: .69rem; padding: 2px 4px; }
	}
	@media (orientation: portrait) and (max-width: 645px) {
		.composition { justify-content: center; gap: clamp(7px, 1.6dvh, 14px); }
		.portrait-hero { display: block; width: 100%; height: clamp(76px, 23dvh, 220px); object-fit: contain; filter: drop-shadow(0 8px 13px #000b) drop-shadow(0 0 18px #e8bd722c); }
		.exhibits { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); width: min(100%, 392px); gap: 5px; }
		.exhibits button { min-height: 44px; padding: 4px; border: 1px solid #5c4926; border-radius: 5px; background: #191724; color: #f4ebdc; font: 650 .75rem/1.2 var(--ui-font-body); }
		.exhibits button[aria-pressed='true'] { border-color: #c59652; color: #ffe8aa; background: linear-gradient(#33261c, #1d1718); box-shadow: inset 0 -2px #bb854a; }
		.cabinets { width: min(100%, 392px); grid-template-columns: 1fr; padding-block: 0; }
		section { display: none; padding: 8px; min-block-size: 0; }
		section.current { display: grid; }
		footer { width: min(100%, 392px); padding-top: 4px; }
		.enter { width: 100%; }
		.hoard-card { translate: none; }
		section::before { border-width: 6px; }
		section::after { display: none; }
		.copy { padding: 11px 5px 12px; }
		.illustration { height: clamp(115px, 22dvh, 196px); }
		.mini-board { width: min(82%, 25dvh); }
		.toads span { width: min(37%, 120px); }
		.hoard-sum, .max-win { padding-inline: 7px; }
		h2 { margin-bottom: 10px; font-size: clamp(1.35rem, 8.7cqi, 2.15rem); line-height: 1.02; letter-spacing: -.035em; }
		h2 span { display: inline; }
	}
</style>
