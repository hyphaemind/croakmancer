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
		<div class="cabinets" style:--carving={`url('${asset('ui/F1_reel_frame_9slice.png')}')`}>
			<section class="hex-card">
				<div class="illustration" aria-hidden="true">
					<div class="mini-board">
						{#each example as id, index (index)}<div class:scatter={id === 'S'}><img src={asset(`symbols/${id}.png`)} alt="" draggable="false" /></div>{/each}
					</div>
				</div>
				<div class="copy">{@render heading(t('introHex'))}
					{#if triggers[0]}<p class="hex-rule">{t('introHexText', { books: triggers[0].books })}</p>{/if}
					<ul aria-label={t('introHexTable')}>
						{#each triggers as row (row.books)}<li>{t('introHexEntry', row)}</li>{/each}
					</ul>
				</div>
			</section>
			<section class="hoard-card">
				<div class="illustration" aria-hidden="true">
					<div class="toads">{#each signs as value (value)}<span><img src={asset('symbols/T.png')} alt="" draggable="false" /><b>×{value}</b></span>{/each}</div>
					<span class="hoard-sum">+{sum}</span>
				</div>
				<div class="copy">{@render heading(t('royalHoard'))}<p>{t('introHoardShort')}</p></div>
			</section>
			<section class="cap-card">
				<div class="illustration">
					<img class="throne" src={asset('ui/croakus_stand.webp')} alt="" draggable="false" />
					<strong class="max-win">{maxWin}</strong>
				</div>
				<div class="copy">{@render heading(t('introCapTitle'))}<p>{t('introCapShort')}</p></div>
			</section>
		</div>
		<form method="dialog"><button type="submit">{t('introContinue')}</button></form>
	</div>
</dialog>

<style>
	.intro { position: fixed; inset: 0; box-sizing: border-box; width: 100%; height: 100%; max-width: none; max-height: none; margin: 0; padding: 0; border: 0; overflow: auto; overscroll-behavior: contain; isolation: isolate; color: #f5e6c8; background: #100d0d; }
	.intro::backdrop { background: #100d0d; }
	.library, .intro::before { position: fixed; inset: 0; width: 100%; height: 100%; pointer-events: none; }
	.library { object-fit: cover; object-position: center; z-index: -2; }
	.intro::before { content: ''; z-index: -1; background: radial-gradient(ellipse at 50% 40%, #2d18182e 5%, #0a0e0ab3 95%), linear-gradient(0deg, #0a1010 0%, transparent 74%); }
	.composition { display: flex; flex-direction: column; justify-content: center; align-items: center; gap: clamp(10px, 1.65dvh, 20px); min-height: 100%; box-sizing: border-box; margin-inline: auto; padding: max(12px, env(safe-area-inset-top)) max(14px, env(safe-area-inset-right), env(safe-area-inset-left)) max(14px, env(safe-area-inset-bottom)); }
	.eyebrow { color: #f6d58c; font: 750 clamp(.61rem, 1vw, .85rem)/1.3 var(--ui-font); letter-spacing: .25em; margin: 0 0 -5px; text-align: center; text-transform: uppercase; text-shadow: 0 2px 8px #000; }
	h1 { width: min(94vw, 740px, 85dvh); margin: 0; line-height: 0; }
	h1 img { display: block; width: 100%; height: auto; object-fit: contain; filter: drop-shadow(0 4px 3px #120f06) drop-shadow(0 10px 26px #070603de); }
	.cabinets { width: min(100%, 1300px, 150dvh); display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: clamp(10px, 2.3vw, 36px); padding-bottom: clamp(4px, 2dvh, 25px); }
	section { position: relative; isolation: isolate; display: grid; grid-template-rows: auto 1fr; box-sizing: border-box; min-width: 0; min-block-size: min(63dvh, 750px); container-type: inline-size; border: 1px solid #b68e53; border-radius: 7px; padding: clamp(10px, 1vw, 15px); text-align: center; background: linear-gradient(160deg, #2e2821, #121715 64%, #101211); box-shadow: inset 0 0 0 3px #120d0a, 0 12px 24px #030302b8; }
	section::before { content: ''; position: absolute; inset: 0; z-index: -1; border: clamp(8px, .85vw, 15px) solid transparent; border-image: var(--carving) 32 round; pointer-events: none; }
	section::after { content: ''; position: absolute; width: clamp(10px, 1vw, 19px); aspect-ratio: 1; top: -8px; left: 50%; translate: -50%; rotate: 45deg; background: #bc8846; box-shadow: inset 0 0 0 2px #f3ca80; }
	.hoard-card { translate: 0 clamp(3px, 2dvh, 19px); }
	.illustration { display: grid; place-items: center; height: clamp(108px, 32.4dvh, 414px); position: relative; overflow: hidden; background: radial-gradient(ellipse at 50% 62%, #67417d, #241830 65%, #111014); border-bottom: 1px solid #a0804c8c; }
	.hoard-card .illustration { background: radial-gradient(ellipse at 48% 63%, #3c654f, #1f362c 55%, #111914); }
	.cap-card .illustration { background: radial-gradient(ellipse at 50% 68%, #79582d, #392b22 59%, #151515); }
	.mini-board { width: min(89%, 350px, 42dvh); display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 2px; transform: rotate(-3deg); }
	.mini-board > div { background: #16191c; border: 1px solid #91724b65; aspect-ratio: 1; }
	.mini-board > div.scatter { background: #603a73; border-color: #d5a6f2; box-shadow: 0 0 9px #e8a2fb80; }
	.mini-board img { display: block; width: 100%; aspect-ratio: 1; object-fit: contain; }
	.toads { display: flex; align-items: end; justify-content: center; width: 97%; transform: translateY(-8%); }
	.toads span { display: grid; place-items: center; width: min(37%, 154px); flex: 0 0 auto; }
	.toads span + span { margin-inline-start: -5%; }
	.toads span:first-child { transform: rotate(-11deg) translateY(8%); }
	.toads span:last-child { transform: rotate(11deg) translateY(8%); }
	.toads img { width: 100%; height: auto; object-fit: contain; scale: 1.15; filter: drop-shadow(0 3px 6px #070e0b); }
	.toads b { align-self: end; margin-top: -33%; z-index: 1; font: 850 clamp(.9rem, 2.2vw, 1.6rem)/1 var(--ui-font); color: #fbc766; text-shadow: 0 0 3px #050501, 0 2px #171305; }
	.hoard-sum, .max-win { position: absolute; bottom: 6%; font: 850 clamp(1rem, 3vw, 2.5rem)/1 var(--ui-font); color: #fff2b0; text-shadow: 0 2px #4b2808, 0 0 9px #110b05; border: 1px solid #ad8e57; border-radius: 6px; background: linear-gradient(#344c35, #192719); padding: 3px 10px; }
	.max-win { font-size: clamp(1.15rem, 10cqi, 3rem); background: linear-gradient(#62502b, #2d2115); }
	.throne { display: block; width: 96%; height: 94%; object-fit: contain; object-position: center; position: absolute; inset: 2% 2% 4%; filter: drop-shadow(0 5px 10px #141008); }
	.copy { display: flex; flex-direction: column; align-items: center; justify-content: center; padding: clamp(8px, 1.4dvh, 20px) 5px clamp(8px, 1.7dvh, 23px); }
	h2 { margin: 0 0 clamp(7px, 1.4dvh, 16px); max-inline-size: 100%; color: #ffd480; font: 900 clamp(2rem, 21cqi, 5.6rem)/.85 var(--ui-font, Georgia, serif); letter-spacing: -.07em; text-shadow: 0 1px #ffefc0, 0 3px #a25c26, 0 5px #5b2a15, 0 7px 12px #030201; paint-order: stroke fill; -webkit-text-stroke: .027em #2b170e; text-wrap: balance; }
	h2 span { display: block; }
	.hex-card h2 { color: #f2cbff; text-shadow: 0 1px #fff1ff, 0 3px #885b98, 0 5px #4a2359, 0 7px 12px #100612; }
	.hoard-card h2 { color: #f1d478; }
	p, ul { margin: 0; font: 500 clamp(.7rem, 1.5vw, 1.12rem)/1.24 Georgia, serif; text-wrap: pretty; }
	ul { display: flex; justify-content: center; gap: 3px 9px; flex-wrap: wrap; list-style: none; padding: 0; font-variant-numeric: tabular-nums; }
	.hex-rule { margin-bottom: 4px; }
	li { color: #ead2ff; white-space: nowrap; }
	button { min-height: 46px; padding: 8px clamp(20px, 5vw, 54px); border: 1px solid #bd9458; border-radius: 5px; background: linear-gradient(#262720, #151914); box-shadow: 0 4px 13px #030201a0; color: #fff1c2; font: 800 clamp(.79rem, 2.5vw, 1.2rem)/1.2 var(--ui-font); letter-spacing: .1em; cursor: pointer; }
	@media (hover: hover) { button:hover { background: #4b3b24; } }
	button:focus-visible { outline: 3px solid #fff4da; outline-offset: 4px; }
	@media (max-height: 545px) and (orientation: landscape) {
		.composition { gap: 7px; padding-block: max(7px, env(safe-area-inset-top)) max(8px, env(safe-area-inset-bottom)); }
		h1 { width: min(75vw, 70dvh); }
		.cabinets { width: min(100%, 850px, 179dvh); gap: 10px; }
		section { min-block-size: 0; padding: 6px; }
		.illustration { height: clamp(65px, 26dvh, 140px); }
		.mini-board { width: min(88%, 31dvh); }
		.toads span { width: min(36%, 18dvh); }
		.hoard-sum, .max-win { font-size: 1rem; }
		h2 { font-size: clamp(1.18rem, min(19cqi, 10dvh), 2.65rem); margin-bottom: 5px; }
		.copy { padding-block: 6px 4px; }
	}
	@media (orientation: portrait) and (max-width: 645px) {
		.composition { justify-content: start; gap: 14px; padding-bottom: max(76px, calc(63px + env(safe-area-inset-bottom))); }
		.cabinets { width: min(100%, 392px); grid-template-columns: 1fr; padding: 0; gap: 13px; }
		section { padding: 8px; min-block-size: 0; }
		form { position: fixed; bottom: max(8px, env(safe-area-inset-bottom)); z-index: 2; }
		button { background: linear-gradient(#30291e, #121610); }
		.hoard-card { translate: none; }
		section::before { border-width: 6px; }
		section::after { display: none; }
		.copy { padding: 11px 5px 12px; }
		.illustration { height: clamp(133px, 27dvh, 247px); }
		.mini-board { width: min(82%, 30dvh); }
		.toads span { width: min(37%, 120px); }
		.hoard-sum, .max-win { padding-inline: 7px; }
		ul { column-gap: 6px; }
		h2 { margin-bottom: 9px; font-size: clamp(2rem, 19cqi, 4.65rem); }
	}
</style>
