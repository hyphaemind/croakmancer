<script lang="ts">
	import { onMount } from 'svelte';
	import Crown from './Crown.svelte';
	import Astrolabe from './Astrolabe.svelte';
	import Icon from './CourtIcon.svelte';
	import { asset } from './presentation';
	import { GAME } from '../generated/game';
	import { M, triggerTable } from './rules';

	type Props = { t: (key: string, v?: Record<string, string | number>) => string; title: string; logo: string; muted: boolean; onsound: () => void; onturn: () => void; library: { src: string; srcset: string; sizes: string }; onclose: () => void };
	const { t, title, logo, library, onclose, muted, onsound, onturn }: Props = $props();
	const triggers = triggerTable();
	const example = Array.from({ length: 12 }, (_, i) => [1, 4, 7, 10].includes(i) ? 'S' : ['L4','H2','L3','L2'][i % 4]);
	const signs = M.hexWheel.plates.slice(0, 3);
	const sum = signs.reduce((total, value) => total + value, 0);
	const maxWin = `${new Intl.NumberFormat('en-US').format(GAME.betModes.base.maxWin)}×`;
	const exhibits = ['introHex', 'royalHoard', 'introCapTitle'] as const;
	let exhibit = $state<(typeof exhibits)[number]>('introHex');
	function select(next: typeof exhibit) {
		if (next === exhibit) return;
		exhibit = next;
		onturn();
	}
	function swipe(node: HTMLElement) {
		let start: Touch | undefined;
		function begin(event: TouchEvent) {
			start = event.touches.length === 1 ? event.touches[0] : undefined;
		}
		function end(event: TouchEvent) {
			const last = event.changedTouches[0];
			const first = start;
			start = undefined;
			if (!first || !last || last.identifier !== first.identifier || event.touches.length) return;
			const x = last.clientX - first.clientX;
			const y = last.clientY - first.clientY;
			if (Math.abs(x) < Math.max(40, 1.5 * Math.abs(y))) return;
			const next = (exhibits.indexOf(exhibit) + (x < 0 ? 1 : -1) + exhibits.length) % exhibits.length;
			select(exhibits[next]);
		}
		node.addEventListener('touchstart', begin, { passive: true });
		node.addEventListener('touchend', end, { passive: true });
		return { destroy() {
			node.removeEventListener('touchstart', begin);
			node.removeEventListener('touchend', end);
		} };
	}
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
				<button type="button" aria-pressed={exhibit === id} aria-controls={`exhibit-${id}`} onclick={() => select(id)}>{t(id)}</button>
			{/each}
		</div>
		<div class="cabinets" use:swipe style:--carving={`url('${asset('ui/F1_reel_frame_9slice.png')}')`}>
			<section id="exhibit-introHex" class="hex-card" class:current={exhibit === 'introHex'}>
				<Crown />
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
				<Crown />
				<div class="illustration" aria-hidden="true">
					<div class="aureole"><Astrolabe /></div>
					<div class="toads">{#each signs as value (value)}<span><img src={asset('symbols/T.png')} alt="" draggable="false" /><b>×{value}</b></span>{/each}</div>
					<span class="hoard-sum">+{sum}</span>
				</div>
				<div class="copy">{@render heading(t('royalHoard'))}<p>{t('introHoardShort')}</p></div>
			</section>
			<section id="exhibit-introCapTitle" class="cap-card" class:current={exhibit === 'introCapTitle'}>
				<Crown />
				<div class="illustration">
					<div class="aureole"><Astrolabe /></div>
					<img class="throne" src={asset('ui/croakus_stand.webp')} alt="" draggable="false" />
					<strong class="max-win">{maxWin}</strong>
				</div>
				<div class="copy">{@render heading(t('introCapTitle'))}<p>{t('introCapShort')}</p></div>
			</section>
		</div>
		<footer>
			<form method="dialog">
				<button class="enter" type="submit">{t('introContinue')}</button>
				<button class="volume" type="button" aria-label={t('sound')} title={t(muted ? 'soundOff' : 'soundOn')} aria-pressed={!muted} onclick={onsound}>
					<Icon name={muted ? 'mute' : 'sound'} />
				</button>
			</form>
		</footer>
	</div>
</dialog>

<style>
	.intro { position: fixed; inset: 0; box-sizing: border-box; width: 100%; height: 100%; max-width: none; max-height: none; margin: 0; padding: 0; border: 0; overflow: auto; overscroll-behavior: contain; isolation: isolate; color: #fff4dc; background: #142924; }
	.intro::backdrop { background: #142924; }
	.library, .intro::before { position: fixed; inset: 0; width: 100%; height: 100%; pointer-events: none; }
	.library { object-fit: cover; object-position: center; z-index: -2; filter: brightness(1.39) saturate(1.28); }
	.intro::before {
		content: ''; z-index: -1;
		background: radial-gradient(ellipse at 50% 9%, #fccc7354, transparent 52%),
			radial-gradient(ellipse at 3% 33%, #ffc05a3d, transparent 38%),
			radial-gradient(ellipse at 96% 48%, #23786566, transparent 53%),
			linear-gradient(0deg, #102821d9 0%, transparent 41%, #18312426 100%);
	}
	.composition { display: flex; flex-direction: column; justify-content: center; align-items: center; gap: clamp(12px, 1.55dvh, 20px); min-height: 100%; box-sizing: border-box; margin-inline: auto; padding: max(12px, env(safe-area-inset-top)) max(14px, env(safe-area-inset-right), env(safe-area-inset-left)) max(14px, env(safe-area-inset-bottom)); }
	.eyebrow { color: #ffe7a5; font: 900 clamp(.9rem, 1.35vw, 1.25rem)/1.1 var(--ui-font-marquee); letter-spacing: .27em; margin: 0 0 -3px; text-align: center; text-transform: uppercase; text-shadow: 0 2px 5px #0b0c09, 0 0 12px #3d1e08; }
	h1 { width: min(94vw, 890px, 98dvh); margin: 0; line-height: 0; }
	h1 img { display: block; width: 100%; height: auto; object-fit: contain; filter: brightness(1.17) saturate(1.17) drop-shadow(0 4px 4px #1e1007) drop-shadow(0 3px 22px #fbc66a4a); }
	.portrait-hero, .exhibits { display: none; }
	.cabinets { width: min(100%, 1280px, 147dvh); display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: clamp(12px, 2.15vw, 35px); padding-block: 4px clamp(6px, 1.7dvh, 20px); }
	section {
		--ink: #ffcb54;
		--ink-light: #fff5be;
		--ink-dark: #b96820;
		--light: #ac6731;
		position: relative; isolation: isolate; display: grid; grid-template-rows: auto 1fr; box-sizing: border-box; min-width: 0;
		min-block-size: min(59dvh, 680px); container-type: inline-size; border: 1px solid #e2b26a; border-radius: 7px;
		padding: clamp(8px, .9vw, 14px); text-align: center;
		background: radial-gradient(ellipse at 50% 54%, color-mix(in srgb, var(--light) 32%, #201528), #1a181a 72%);
		box-shadow: inset 0 0 0 3px #160d12, inset 0 0 0 5px #d3914966, 0 11px 26px #131016b3, 0 0 0 2px #51351f;
	}
	section::before { content: ''; position: absolute; inset: 0; border: clamp(8px, .85vw, 15px) solid transparent; border-image: var(--carving) 32 round; pointer-events: none; z-index: 2; }
	.hex-card { --ink: #eca7ff; --ink-light: #fff0ff; --ink-dark: #9436c7; --light: #933cc3; }
	.hoard-card { --ink: #b4ff90; --ink-light: #efffc1; --ink-dark: #418538; --light: #38936a; translate: 0 clamp(4px, 1.35dvh, 16px); }
	.illustration {
		display: grid; place-items: center; height: clamp(108px, 30dvh, 354px); position: relative; isolation: isolate; overflow: hidden;
		background: radial-gradient(ellipse at 50% 54%, var(--light), #1a1726 82%);
		border: 1px solid #c79d645c; border-bottom-color: #dca867c9; border-radius: 3px 3px 0 0;
		box-shadow: inset 0 0 23px 3px #0b091059;
	}
	.illustration::before {
		content: ''; position: absolute; z-index: -1; inset: 0; pointer-events: none;
		background: repeating-conic-gradient(from -7deg at 50% 56%, #fff2bc1c 0deg 6deg, transparent 7deg 18deg);
		mask-image: radial-gradient(ellipse at 50% 55%, #000, transparent 83%);
	}
	.mini-board { width: min(85%, 350px, 35dvh); display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 2px; transform: rotate(-4deg); box-shadow: 0 10px 21px #0f061bc9; }
	.mini-board > div { background: #16191c; border: 1px solid #91724b65; aspect-ratio: 1; }
	.mini-board > div.scatter { position: relative; background: radial-gradient(#8e53ba, #472956); border-color: #dfa9ff; box-shadow: inset 0 0 9px #e8a2fb80, 0 0 13px #c478f293; }
	.mini-board img { display: block; width: 100%; aspect-ratio: 1; object-fit: contain; }
	.toads { display: flex; align-items: end; justify-content: center; width: 97%; transform: translateY(-8%); }
	.toads span { position: relative; display: grid; place-items: center; width: min(37%, 154px); flex: 0 0 auto; }
	.toads span + span { margin-inline-start: -5%; }
	.toads span:first-child { transform: rotate(-11deg) translateY(8%); }
	.toads span:last-child { transform: rotate(11deg) translateY(8%); }
	.toads img { width: 100%; height: auto; object-fit: contain; scale: 1.15; filter: brightness(1.12) drop-shadow(0 4px 6px #070e0b) drop-shadow(0 0 8px #a2f1666b); }
	.toads b { position: absolute; inset: 21.5% auto auto 50%; translate: -50% -50%; font: 800 clamp(.85rem, 2.2vw, 1.6rem)/1 var(--ui-font-body); color: #ffe9b4; text-shadow: 0 1px 2px #211106, 0 0 4px #211106; }
	.hoard-sum, .max-win {
		position: absolute; bottom: 4%; font: 900 clamp(1.4rem, 15cqi, 4rem)/.88 var(--ui-font-marquee); font-variant-numeric: tabular-nums; color: #fff9d8;
		text-shadow: 0 2px #241508; border: 1px solid #f6c87a; border-radius: 4px; background: linear-gradient(#407856, #173025);
		padding: .11em .34em; box-shadow: inset 0 0 0 2px #fff3a841, 0 4px 12px #15110d, 0 0 14px #f0b65460;
	}
	.max-win { font-size: clamp(1.65rem, 18cqi, 4.65rem); background: linear-gradient(#99632b, #452516); }
	.throne { display: block; width: 96%; height: 96%; object-fit: contain; object-position: center; position: absolute; inset: 0 2% 4%; filter: brightness(1.14) drop-shadow(0 5px 12px #1f1008) drop-shadow(0 0 13px #fbc16777); }
	.copy { display: flex; flex-direction: column; align-items: center; justify-content: center; padding: clamp(8px, 1.4dvh, 21px) 5px clamp(8px, 1.7dvh, 23px); }
	h2 { margin: 0 0 clamp(10px, 1.6dvh, 18px); max-inline-size: 100%; color: var(--ink); font: 900 clamp(2.3rem, 27cqi, 7rem)/.82 var(--ui-font-marquee); letter-spacing: -.018em; text-transform: uppercase; text-wrap: balance; }
	h2 span {
		display: block; padding: .015em .055em .035em; font: inherit;
		filter: drop-shadow(0 .027em 0 var(--ink-dark)) drop-shadow(0 .029em 0 #2e1726) drop-shadow(0 .035em .06em #0b0710);
	}
	@supports (background-clip: text) {
		h2 span { color: transparent; background: linear-gradient(var(--ink-light) 18%, var(--ink) 49%, color-mix(in srgb, var(--ink) 65%, var(--ink-dark)) 53%, var(--ink-light) 106%); background-clip: text; }
	}
	.copy p { max-width: 30ch; color: #fff1d8; }
	p, ul { margin: 0; font: 650 clamp(.8rem, 1.15vw, 1.05rem)/1.35 var(--ui-font-body); text-wrap: pretty; }
	ul { display: flex; justify-content: center; gap: 4px; flex-wrap: wrap; list-style: none; padding: 0; font-variant-numeric: tabular-nums; }
	.hex-rule { margin-bottom: 8px; }
	li { display: flex; align-items: center; gap: 4px; padding: 4px 6px; color: #f6e5ff; white-space: nowrap; border: 1px solid #d4a2e973; border-radius: 3px; background: #3d204b; font-size: clamp(.69rem, 3.5cqi, .86rem); }
	li strong { color: #fff4ff; }
	li [aria-hidden] { color: #dbaeef; }
	button { cursor: pointer; }
	.enter { min-height: 54px; padding: 8px clamp(20px, 4vw, 54px); border: 1px solid #e2af55; border-radius: 5px; background: linear-gradient(#ffed9c, #ffc853 52%, #eaaa3c 54%, #edb64f); box-shadow: inset 0 0 0 2px #93592b6b, inset 0 0 0 3px #fff2b282, 0 4px 15px #22170a78, 0 0 22px #ffcd6755; color: #201307; font: 900 clamp(1.15rem, 2.5vw, 1.7rem)/1.08 var(--ui-font-marquee); letter-spacing: .06em; text-transform: uppercase; }
	@media (hover: hover) { .enter:hover { filter: brightness(1.08); } }
	button:focus-visible { outline: 2px solid #e6b94e; outline-offset: 3px; }
	.enter:focus-visible { outline-offset: -5px; outline-color: #362412; }
	@media (max-height: 545px) and (orientation: landscape) {
		.composition { gap: 5px; padding-block: max(7px, env(safe-area-inset-top)) max(8px, env(safe-area-inset-bottom)); }
		.eyebrow { font-size: .7rem; }
		h1 { width: min(75vw, 66dvh); }
		.cabinets { width: min(100%, 850px, 179dvh); gap: 10px; padding-bottom: 5px; }
		section { min-block-size: 0; padding: 6px; }
		.hoard-card { translate: none; }
		.illustration { height: clamp(65px, 22dvh, 130px); }
		.mini-board { width: min(88%, 31dvh); }
		.toads span { width: min(36%, 18dvh); }
		.hoard-sum, .max-win { font-size: 1rem; }
		h2 { font-size: clamp(1.36rem, min(20cqi, 8.8dvh), 2.8rem); margin-bottom: 5px; }
		.copy { padding-block: 6px 4px; }
		.copy p { font-size: .75rem; }
		.hex-rule { margin-bottom: 4px; }
		li { font-size: .69rem; padding: 2px 4px; }
		.enter { min-height: 44px; font-size: 1.15rem; }
	}
	@media (orientation: portrait) and (max-width: 645px) {
		.composition { justify-content: center; gap: clamp(7px, 1.4dvh, 13px); }
		.portrait-hero { display: block; width: 100%; height: clamp(76px, 21.5dvh, 210px); object-fit: contain; filter: brightness(1.1) drop-shadow(0 8px 13px #150e0baa) drop-shadow(0 0 20px #ffe0916b); }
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
		.copy { padding: 11px 5px 12px; }
		.illustration { height: clamp(115px, 22dvh, 196px); }
		.mini-board { width: min(82%, 25dvh); }
		.toads span { width: min(35%, 13.7dvh, 117px); }
		.hoard-sum, .max-win { padding-inline: 7px; }
		h2 { margin-bottom: 10px; font-size: clamp(2rem, 15cqi, 3.5rem); line-height: .92; }
		h2 span { display: inline; }
	}
	@media (forced-colors: active) { h2 span { color: CanvasText; background: none; } }
	form { display: flex; align-items: stretch; justify-content: center; gap: 9px; }
	.volume { flex: none; width: 48px; border: 1px solid #cf9f56; border-radius: 6px; background: linear-gradient(#3b3140, #191521); color: #ffe6aa; display: grid; place-items: center; }
	.volume[aria-pressed='true'] { background: linear-gradient(#265346, #102724); color: #a5ffda; }
	.volume :global(svg) { width: 24px; height: 24px; }
	.enter, .volume { transition: transform .1s ease-out, filter .1s; }
	.enter:active, .volume:active { transform: translateY(2px); filter: brightness(.86); }
	.aureole { position: absolute; width: 78%; aspect-ratio: 1; z-index: -1; opacity: .54; --metal: var(--ink-light); --jewel: var(--ink); }
	.cap-card .aureole { width: 67%; }
	.illustration { background: radial-gradient(ellipse at 50% 54%, var(--light) 0%, color-mix(in srgb, var(--light) 55%, #1b1326) 55%, #13111e 95%); }
	.cabinets { touch-action: pan-y pinch-zoom; }
	.copy { background: radial-gradient(ellipse at 50% 0%, color-mix(in srgb, var(--light) 19%, transparent), transparent 72%); }
	@media (min-height: 546px) and (orientation: landscape) {
		.composition { gap: clamp(12px, 1.7dvh, 22px); }
		.cabinets { padding-top: 10px; }
		section { min-block-size: min(58dvh, 680px); }
		.illustration { height: min(29dvh, 350px); }
		h2 { font-size: clamp(2.3rem, min(27cqi, 11.3dvh), 7rem); }
		.toads span { width: min(36%, 16dvh, 148px); }
		.toads b { font-size: clamp(13px, 3dvh, 26px); }
		.copy { padding-block: clamp(8px, 1.25dvh, 18px); }
	}
	@media (max-height: 700px) and (orientation: portrait) { .portrait-hero { height: 16dvh; } .enter { min-height: 46px; padding-inline: 6px; } }
	@media (max-width: 360px) { .enter { font-size: 1rem; padding-inline: 6px; } }
	@media (prefers-reduced-motion: no-preference) {
		h1 img { animation: gild .5s ease-out both; }
		section { animation: reveal-card .42s cubic-bezier(.2,.8,.24,1) both; }
		.scatter { animation: awaken .48s .55s ease-out both; }
		.toads span { animation: salute .42s ease-out .64s both; }
		.toads span:nth-child(2) { animation-delay: .73s; }
		.toads span:last-child { animation-delay: .82s; }
		.hoard-sum { animation: stamp .33s 1s both; }
		.max-win { animation: stamp .33s .84s both; }
	}
	@media (prefers-reduced-motion: no-preference) and (orientation: landscape) {
		.hoard-card { animation-delay: 85ms; }
		.cap-card { animation-delay: 170ms; }
	}
	@media (hover: hover) and (prefers-reduced-motion: no-preference) {
		.illustration { transition: filter .22s; }
		section:hover .illustration { filter: saturate(1.15) brightness(1.1); }
	}
	@keyframes gild { from { opacity: .4; transform: translateY(-6px); } }
	@keyframes reveal-card { from { opacity: 0; transform: translateY(16px) scale(.98); } to { opacity: 1; transform: none; } }
	@keyframes awaken { 40% { scale: 1.08; filter: brightness(1.45); } }
	@keyframes salute { 38% { translate: 0 -8%; } 75% { translate: 0 1%; } }
	@keyframes stamp { from { opacity: .3; scale: .78; } 58% { scale: 1.06; } to { opacity: 1; scale: 1; } }
	@media (prefers-reduced-motion: reduce) { .enter, .volume { transition: none; } .enter:active, .volume:active { transform: none; } }
</style>
