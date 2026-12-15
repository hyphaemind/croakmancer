<script lang="ts">
	import { onMount, tick } from 'svelte';
	import { page } from '$app/state';
	import type { BaseBookEvent } from 'studio-slot-core';
	import type { SlotController, ControllerOptions } from 'studio-slot-game';
	import { startupCopy } from '../i18n/startup-copy';

	let controller = $state<SlotController | null>(null);
	let Game = $state<typeof import('../game/CroakmancerGame.svelte').default>();
	let failure = $state(false);
	let loading = $state(false);
	let status = $state<'game' | 'demo' | 'court'>('game');
	let retryButton = $state<HTMLButtonElement>();
	let active = true;
	const { lang, copy } = $derived(startupCopy(page.url.searchParams));
	const starting = $derived(!controller || controller.ui.phase === 'loading');
	const finishCues = ['win_big', 'bigwin_tick', 'tier_big', 'tier_mega', 'tier_epic', 'tier_croakmancer', 'tier_max', 'royal_max_impact', 'bigwin_landing'];
	const audio: ControllerOptions['audio'] = {
		startup: ['music_base', 'page_turn', 'cast_rune', 'seal_wood', 'seal_ivory', 'match_glass', 'button', 'spin_start', 'reel_stop', 'reel_stop_scatter', 'hexbook_drop', 'counter_tick', 'round_result', 'win_small', 'win_medium', 'win_nice', 'cell_sparkle', 'anticipation', 'tease_miss', 'hexbook_tease'],
		round(events: readonly BaseBookEvent[]) {
			const entry = events.find((event) => event.type === 'hexHourStart');
			if (!entry) return events.some(e => e.type === 'spellCast') ? ['croak_royal', 'spell_transmute', 'spell_fire', 'prism_turn', 'cinder_draw', 'cinder_crack', ...finishCues] : finishCues;
			const theme = 'stage' in entry && typeof entry.stage === 'number' && entry.stage > 0 ? `music_stage${entry.stage}` : 'music_free';
			return ['hexhour_intro', 'seal_drive', 'seal_contact', 'seal_release', theme, 'freespins_intro', 'seal_pin', 'wheel_tick', 'wheel_stop', 'spell_good', 'spell_dud',
				'toad_land', 'toad_hop', 'plate_fly', 'plate_land', 'multiply_hit', 'hoard_add', 'vault_key', 'vault_contact', 'candle_light', 'stage_up', 'spell_fire', 'spell_transmute', 'prism_turn', 'cinder_draw', 'cinder_crack', ...finishCues];
		},
	};

	async function loadGame(search: string) {
		const game = import('../game/CroakmancerGame.svelte');
		if (__STUDIO_DEMO__) {
			const [{ default: component }, { createDemo }, { SlotController }, { config }] = await Promise.all([
				game, import('../game/demo'), import('studio-slot-game'), import('../game/config'),
			]);
			if (!active) return;
			status = 'demo';
			const { launch, transport } = await createDemo(search);
			return { component, makeController: () => new SlotController({ config, launch, transport, production: false, audio }) };
		}
		if (__STUDIO_DEV__ && new URLSearchParams(search).get('fixture') === '1') {
			const [{ default: component }, { createHarness }] = await Promise.all([game, import('../stories/harness')]);
			return { component, makeController: () => createHarness({ silent: false }).controller };
		}
		const [{ default: component }, { createLaunch }, { SlotController }, { config }] = await Promise.all([
			game, import('../game/launch'), import('studio-slot-game'), import('../game/config'),
		]);
		const { launch, transport } = createLaunch(search);
		return { component, makeController: () => new SlotController({ config, launch, transport, production: !__STUDIO_DEV__, audio }) };
	}
	async function start() {
		if (loading || controller) return;
		loading = true;
		failure = false;
		status = 'game';
		try {
			const loaded = await loadGame(window.location.search);
			if (!active || !loaded) return;
			const c = loaded.makeController();
			Game = loaded.component;
			status = 'court';
			controller = c;
			// Development and demo builds expose the controller for debugging and browser smoke tests.
			if (__STUDIO_DEV__ || __STUDIO_DEMO__) (window as unknown as { __studio: SlotController }).__studio = c;
		} catch {
			if (!active) return;
			failure = true;
		} finally {
			loading = false;
		}
		if (failure) {
			await tick();
			if (active) retryButton?.focus();
		}
	}
	onMount(() => {
		document.getElementById('croak-preflight')?.setAttribute('hidden', '');
		void start();
		return () => { active = false; };
	});
</script>

{#if controller && Game}
	<div class="game-shell" inert={starting}>
		<Game {controller} production={!__STUDIO_DEV__ && !__STUDIO_DEMO__} />
	</div>
{/if}
{#if starting}
	<main class="startup" {lang} aria-labelledby="startup-title">
		<div class="startup-copy">
			<h1 id="startup-title">{copy.title}</h1>
			<p role="status" hidden={failure}>
				<span class="activity" aria-hidden="true"></span>
				{copy[status]}
			</p>
			{#if failure}
				<p role="alert">{copy.failure}</p>
				<button type="button" bind:this={retryButton} onclick={start}>{copy.retry}</button>
			{/if}
		</div>
	</main>
{/if}
<style>
	.game-shell { display: contents; }
	/* The route owns startup on this page; other hosts of the game keep its built-in loader. */
	.game-shell :global(.loading-art) { display: none; }
	.startup {
		position: fixed;
		inset: 0;
		z-index: 300;
		display: grid;
		padding: max(1rem, env(safe-area-inset-top)) max(1rem, env(safe-area-inset-right))
			max(1rem, env(safe-area-inset-bottom)) max(1rem, env(safe-area-inset-left));
		overflow: auto;
		background: radial-gradient(ellipse at center, #1e2724, #141b21 72%);
		color: #efe4d3;
		font: 1rem/1.5 system-ui, sans-serif;
		text-align: center;
	}
	.startup-copy { max-width: 34rem; min-width: 0; margin: auto; }
	h1 {
		margin: 0;
		color: #ffe6ae;
		font: 700 clamp(1.75rem, 1rem + 4vw, 4rem)/1.1 Georgia, serif;
		overflow-wrap: anywhere;
	}
	p { margin: 0.8rem 0 0; }
	.activity {
		display: inline-block;
		width: 0.65em;
		height: 0.65em;
		margin-inline-end: 0.3em;
		border: 2px solid #846e60;
		border-top-color: #ffe6ae;
		border-radius: 50%;
		animation: spin 1s linear infinite;
	}
	@keyframes spin { to { transform: rotate(360deg); } }
	@media (prefers-reduced-motion: reduce) { .activity { animation: none; } }
	button {
		min-height: 44px;
		margin-top: 1rem;
		padding: 0.5rem 1.25rem;
		border: 1px solid #bc9d73;
		border-radius: 5px;
		background: #352640;
		color: #ffe6ae;
		font: inherit;
		cursor: pointer;
	}
	p[role="alert"] { color: #ffb4a3; }
	button { background: #91dfc6; color: #141b21; border-color: #91dfc6; }
	button:hover { background: #b5ebda; }
	button:active { background: #75c8af; }
	button:focus-visible { outline: 3px solid #f4f1ea; outline-offset: 4px; }
</style>
