<script lang="ts">
	import { onMount } from 'svelte';
	import { asset } from './presentation';
	import { minWinCount, triggerTable } from './rules';

	type Props = { t: (key: string, v?: Record<string, string | number>) => string; title: string; logo: string; library: { src: string; srcset: string; sizes: string }; onclose: () => void };
	const { t, title, logo, library, onclose }: Props = $props();
	const books = triggerTable()[0]?.books ?? '4';
	let panel: HTMLDialogElement;
	onMount(() => {
		panel.showModal();
		return () => { if (panel.open) panel.close(); };
	});
</script>

<dialog class="intro" bind:this={panel} aria-labelledby="croak-intro-title" {onclose}>
	<img class="library" {...library} alt="" draggable="false" />
	<div class="composition">
		<p class="eyebrow">{t('introKicker')}</p>
		<h1 id="croak-intro-title"><img src={logo} alt={title} draggable="false" /></h1>
		<div class="folio">
			<section>
				<img src={asset('symbols/L4.png')} alt="" draggable="false" />
				<div><h2>{t('introCascade')}</h2><p>{t('introCastShort', { count: minWinCount })}</p></div>
			</section>
			<section>
				<img src={asset('symbols/S.png')} alt="" draggable="false" />
				<div><h2>{t('introHex')}</h2><p>{t('introHexShort', { books })}</p></div>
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
	.intro::before { content: ''; z-index: -1; background: radial-gradient(ellipse at 50% 38%, #0b100c22 10%, #0c100be3 99%), linear-gradient(0deg, #0d1513 1%, #1015106b 45%, transparent 80%); }
	.composition { min-height: 100%; box-sizing: border-box; width: min(100%, 1000px); margin: auto; display: flex; flex-direction: column; align-items: center; justify-content: center; padding: max(20px, env(safe-area-inset-top)) max(16px, env(safe-area-inset-right), env(safe-area-inset-left)) max(22px, env(safe-area-inset-bottom)); gap: clamp(14px, 3dvh, 36px); }
	.eyebrow { display: flex; align-items: center; gap: 12px; margin: 0; font: 700 clamp(.65rem, 1.2vw, .86rem)/1.3 var(--ui-font); letter-spacing: .24em; text-align: center; text-transform: uppercase; color: #f1d28e; text-shadow: 0 2px 8px #000; }
	.eyebrow::before, .eyebrow::after { content: ''; width: 9px; aspect-ratio: 1; border: 1px solid currentColor; transform: rotate(45deg); }
	h1 { width: min(100%, 780px, 113dvh); margin: 0; line-height: 0; }
	h1 img { display: block; width: 100%; height: auto; object-fit: contain; filter: drop-shadow(0 4px 3px #120f06) drop-shadow(0 10px 26px #070603de); }
	.folio { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); width: min(100%, 630px); padding-block: 12px; background: linear-gradient(90deg, transparent, #161c16ed 20%, #22182aed 80%, transparent); border-block: 1px solid; border-image: linear-gradient(90deg, transparent, #ad885b, transparent) 1; }
	section { display: flex; align-items: center; gap: clamp(8px, 2vw, 19px); padding: 5px clamp(4px, 2vw, 21px); }
	section + section { border-inline-start: 1px solid #c3a57472; }
	section img { width: clamp(42px, 8vw, 82px); aspect-ratio: 1; object-fit: contain; flex-shrink: 0; filter: drop-shadow(0 3px 5px #000c); }
	h2 { margin: 0 0 4px; color: #f4d497; font: 700 clamp(.8rem, 1.8vw, 1.25rem)/1.2 var(--ui-font-display); }
	section + section h2 { color: #ebccff; }
	section p { margin: 0; color: #f4e9d4; font: 500 clamp(.78rem, 1.6vw, 1.02rem)/1.3 Georgia, serif; text-wrap: pretty; }
	button { min-height: 48px; padding: 11px clamp(30px, 6vw, 72px); border: 1px solid #f2d69b; border-radius: 4px; background: linear-gradient(#f0ce8a, #bf8b49); box-shadow: inset 0 0 0 3px #49301f, inset 0 0 0 4px #efcd8270, 0 8px 24px #030201ad; color: #281910; font: 850 clamp(.9rem, 2vw, 1.25rem)/1.2 var(--ui-font); letter-spacing: .1em; cursor: pointer; }
	button:hover { background: #ffe1a3; }
	button:active { background: #d5a56b; }
	button:focus-visible { outline: 3px solid #fff4da; outline-offset: 4px; }
	@media (max-width: 460px) {
		.folio { width: min(100%, 330px); }
		section { display: grid; align-content: start; justify-items: center; text-align: center; }
	}
	@media (max-height: 440px) and (orientation: landscape) {
		.composition { gap: 11px; }
		.folio { padding-block: 4px; }
		section img { width: 52px; }
	}
</style>
