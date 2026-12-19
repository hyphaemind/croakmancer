<script lang="ts">
	import { onMount } from 'svelte';
	import type { SlotController } from 'studio-slot-game';
	import Icon from './CourtIcon.svelte';
	import { asset } from './presentation';

	type Props = {
		controller: SlotController;
		oninfo: () => void;
		onhelp: () => void;
		onfullscreen: () => void;
		onpetition: (() => void) | undefined;
		ante: boolean;
		locked: boolean;
	};
	const { controller: c, oninfo, onhelp, onfullscreen, onpetition, ante, locked }: Props = $props();
	const t = (key: string) => c.i18n.t(key);
	const jur = $derived(c.session?.jurisdiction);
	const channels = [
		{ id: 'music', key: 'musicVolume', icon: 'music' },
		{ id: 'sfx', key: 'effectsVolume', icon: 'magic' },
	] as const;
	let levels = $state({ music: 0, sfx: 0 });
	onMount(() => {
		const unsubscribe = c.sound.subscribe(({ musicVolume, sfxVolume }) => {
			levels = { music: musicVolume, sfx: sfxVolume };
		});
		return () => { unsubscribe(); };
	});
	function sound() {
		c.toggleSound();
		if (!c.ui.muted) c.sound.play('page_turn');
	}
</script>

<div class="settings">
	<nav aria-label={t('menu')}>
		<button type="button" onclick={onhelp}><Icon name="crown" />{t('howToPlay')}</button>
		<button type="button" onclick={oninfo}><Icon name="book" />{t('info')}</button>
	</nav>
	<button type="button" class="switch" aria-label={t('sound')} aria-pressed={!c.ui.muted} onclick={sound}>
		<Icon name={c.ui.muted ? 'mute' : 'sound'} />{t(c.ui.muted ? 'soundOff' : 'soundOn')}<i></i>
	</button>
	{#each channels as channel (channel.id)}
		<label>
			<Icon name={channel.icon} /><span>{t(channel.key)}</span>
			<input type="range" min="0" max="1" step="0.05" value={levels[channel.id]} aria-label={t(channel.key)}
				oninput={(e) => c.sound.setVolume(channel.id, e.currentTarget.valueAsNumber)}
				onchange={() => { if (channel.id === 'sfx') c.sound.play('page_turn'); }} />
			<b>{Math.round(levels[channel.id] * 100)}%</b>
		</label>
	{/each}
	{#if !jur?.disabledTurbo}
		<button type="button" class="switch" aria-pressed={c.ui.turbo} onclick={() => c.toggleTurbo()}><Icon name="turbo" />{t('turbo')}<i></i></button>
	{/if}
	{#if onpetition}
		<button type="button" disabled={locked} onclick={onpetition}>
			<img width="22" height="22" alt="" src={asset('symbols/L4.png')} />{t('anteCard')}
			{#if ante}<b>{t('anteActive')}</b>{/if}
		</button>
	{/if}
	{#if !jur?.disabledFullscreen && typeof document !== 'undefined' && document.fullscreenEnabled}
		<button type="button" onclick={onfullscreen}><Icon name="screen" />{t('fullscreen')}</button>
	{/if}
</div>

<style>
	.settings { --etch: #b187574f; display: grid; gap: 7px; font: 650 .875rem/1.3 var(--ui-font-body); }
	nav { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; margin-bottom: 5px; }
	button, label { display: flex; align-items: center; gap: 10px; min-height: 46px; padding: 4px 12px; font: inherit; color: var(--paper); overflow-wrap: anywhere; }
	button { background: linear-gradient(145deg, #2c2436, #1f1a28); border: 1px solid #8f6b45; border-radius: 5px; cursor: pointer; box-shadow: inset 0 0 0 1px #0e0b1680; }
	nav button { padding-block: 12px; justify-content: center; background: radial-gradient(ellipse at bottom, #4b2b5c, #2b2036); border-color: #c09670; }
	button:enabled:hover { border-color: #f6d99e; background-color: #39304a; }
	button:active { box-shadow: inset 0 3px 8px #08060b99; }
	button:disabled { opacity: .55; cursor: default; }
	.settings :global(svg) { flex: 0 0 22px; width: 22px; height: 22px; color: #ffdb8a; }
	nav, label span { font: inherit; }
	label { display: grid; grid-template-columns: 22px 1fr minmax(68px, 40%) 4ch; min-height: 44px; align-items: center; column-gap: 10px; }
	input { cursor: pointer; width: 100%; height: 32px; min-width: 0; margin: 0; accent-color: #ffca62; }
	b { margin-left: auto; font: 700 12px var(--ui-font-body); font-variant-numeric: tabular-nums; color: #ffdc98; }
	i { flex: 0 0 36px; border-radius: 16px; padding: 3px; margin-left: auto; background: #50465b; }
	i::after { content: ''; display: block; width: 16px; height: 16px; border-radius: 50%; background: #ece4d6; }
	.switch[aria-pressed='true'] i { background: #226449; }
	.switch[aria-pressed='true'] i::after { transform: translateX(20px); background: var(--jade); }
	:focus-visible { outline: 2px solid #ffdb89; outline-offset: 2px; }
	@media (prefers-reduced-motion: no-preference) { i::after { transition: transform .14s ease-out; } }
	@media (max-width: 400px) {
		label, button { padding-inline: 6px; gap: 8px; }
		label { grid-template-columns: 20px 1fr minmax(60px, 33%) 4ch; }
	}
</style>
