<script lang="ts">
	import { onMount } from 'svelte';
	import { asset } from './presentation';
	import { HEXBOOK_SCORE, type HexbookView } from './hexbook';
	import RoyalSeal from './RoyalSeal.svelte';
	import { M } from './rules';

	let { frame, mark, t, onaction, onexit }: { frame: HexbookView; mark?: string; t: (key: string, params?: Record<string, string | number>) => string; onaction: () => void; onexit?: () => void } = $props();
	let dialog: HTMLDialogElement;
	let w = $state(1), h = $state(1);
	const bookArt = asset('symbols/S.png');
	const ink = $derived(frame.exit ? '#e3b977' : HEXBOOK_SCORE[frame.variant].ink);
	const royal = $derived(frame.variant === 'toadpocalypse' || frame.variant === 'strong');
	const canAct = $derived(frame.canSkip || frame.phase === 'intro');
	let action = $state<HTMLButtonElement>();
	$effect(() => {
		if (frame.phase === 'intro') action?.focus({ preventScroll: true });
	});

	onMount(() => {
		const cancel = (event: Event) => {
			event.preventDefault();
			if (onexit) onexit();
		else if (canAct) onaction();
		};
		const keydown = (event: KeyboardEvent) => {
			if (event.key === 'Escape') { event.stopPropagation(); cancel(event); }
			else if (event.code === 'Space') event.stopPropagation();
		};
		dialog.addEventListener('cancel', cancel);
		dialog.addEventListener('keydown', keydown);
		dialog.showModal();
		return () => {
			dialog.removeEventListener('cancel', cancel);
			dialog.removeEventListener('keydown', keydown);
			dialog.close();
		};
	});
</script>

<svelte:window bind:innerWidth={w} bind:innerHeight={h} />
<dialog bind:this={dialog} class="takeover" class:guided={Boolean(onexit)} style:--seal-ink={ink} aria-label={frame.title}
	data-hexbook={frame.variant} data-direction={frame.exit ? 'out' : 'in'} data-phase={frame.phase} data-reduced={frame.reduced} data-skip={frame.canSkip}>
	{#if mark}<p class="demo-mark">{mark}</p>{/if}
	{#if frame.phase !== 'intro'}
		<RoyalSeal {frame} {w} {h} {ink} />
		<button type="button" class="skip action" aria-label={frame.skipLabel} aria-disabled={!canAct}
			onclick={() => { if (canAct) onaction(); }}>
			{#if canAct}<span>{frame.skipLabel}</span>{/if}
		</button>
	{:else}
		<div class="landing" class:receipt={Boolean(frame.exit)}>
			<section class="plate" class:closing={Boolean(frame.exit)} class:earned={frame.exit?.earned} aria-label={frame.spins}>
				{#if frame.exit}
					<div class="binding" aria-hidden="true">
						{#each [false, true] as verso}
							<div class="leaves" class:verso>
								<svg viewBox="0 0 124 118" fill="none" stroke="#d5a258">
									<path d="M4 110V5H120Q72 9 58 32T28 59Q9 62 4 110Z" fill="#190e1b"/>
									<path d="M9 81V10H86L64 15Q42 20 42 36C42 53 66 43 54 34Q49 31 48 37M9 64Q24 53 28 42T19 27Q10 29 15 37T22 34" stroke-width="2"/>
									<path d="M13 14L45 17Q30 22 34 37Q25 21 13 23ZM13 48Q26 51 31 40L14 61Z" fill="#ac7136"/>
									<path d="M10 10L22 15 16 22 10 18Z" fill="#6ec49f" stroke="#ffdb88"/>
									<path d="M14 105Q8 82 34 67T81 31Q86 21 111 15M41 62Q80 61 77 43Q76 35 70 40T74 47" opacity=".67"/>
									<path d="M81 37Q98 26 112 30Q97 40 81 37M20 86Q25 74 37 76Q31 84 20 86" fill="#cb9657"/>
								</svg>
							</div>
						{/each}
					</div>
					<div class="illuminated" aria-hidden="true">
						<img src={asset('ui/C1_cast_crest_2x.png')} alt="" width="1024" height="371" />
						<span class="cameo" style:background-image={`url('${asset('ui/croakus_stand.webp')}')`}></span>
					</div>
				{:else}
					<img src={royal ? asset('ui/C1_cast_crest_2x.png') : bookArt} alt="" width="86" height="86" />
				{/if}
				{#if frame.label}<p class="eyebrow">{frame.label}</p>{/if}
				<h2>{frame.title}</h2>
				<p class="spins">{frame.spins}</p>
				{#if frame.exit}
					<dl>{#each frame.exit.stats as [label, value] (label)}<div><dt>{label}</dt><dd>{value}</dd></div>{/each}</dl>
				{:else}
					{#if onexit}<p class="rule">{t('guidedPreview')}</p>{/if}
				{#if frame.rule}<p class="rule">{frame.rule}</p>{/if}
					<ul class="tips">
						<li>{t('hexTipSpells')}</li>
						{#if frame.variant === 'toadpocalypse'}
							<li>{t('hexTipCrown')}</li>
							<li>{t('hexTipMaxStage')}</li>
						{:else}
							<li>{t('hexTipCandles')}</li>
							<li>{t('hexTipHoard', { stage: M.backfire.hoardActiveFrom })}</li>
						{/if}
					</ul>
				{/if}
				<button type="button" class="action proceed" bind:this={action} onclick={onaction}>{frame.continueLabel}</button>
			</section>
		</div>
	{/if}

	{#if onexit}<button type="button" class="guide-exit" onclick={onexit}>{t('guidedExit')}</button>{/if}
</dialog>

<style>
	.guided .landing { padding-bottom: max(61px, calc(env(safe-area-inset-bottom) + 52px)); }
	.guide-exit { position: absolute; z-index: 3; bottom: max(8px, env(safe-area-inset-bottom)); left: max(8px, env(safe-area-inset-left)); min-height: 44px; padding: 6px 12px; border-radius: 4px; background: #231932; color: var(--amethyst); border: 1px solid var(--amethyst); font: 750 13px/1.2 system-ui, sans-serif; cursor: pointer; }
	.guide-exit:focus-visible { outline: 3px solid var(--paper); outline-offset: 3px; }
	.takeover { position: fixed; inset: 0; width: 100%; height: 100%; max-width: none; max-height: none; margin: 0; padding: 0; border: 0; overflow: hidden; background: transparent; color: #fcf3df; }
	.takeover::backdrop { background: transparent; }
.demo-mark { position: absolute; z-index: 2; top: max(5px, env(safe-area-inset-top)); right: max(6px, env(safe-area-inset-right)); margin: 0; padding: 4px 8px; border: 1px solid #967654; border-radius: 5px; color: #ffedc4; background: #171222; font: 700 12px/1.3 system-ui, sans-serif; pointer-events: none; }
	.landing, .skip { position: absolute; inset: 0; width: 100%; height: 100%; }
	.landing { display: grid; place-items: safe center; overflow-y: auto; box-sizing: border-box; padding: 51px 16px 18px; background: radial-gradient(ellipse at center, #0a091233 12%, #0b0718a8 100%); text-align: center; }
	.plate { position: relative; width: min(500px, 100%); box-sizing: border-box; border: 1px solid var(--seal-ink); padding: 0 25px 23px; background: linear-gradient(160deg, #241b32, #141b21 66%); box-shadow: 0 0 0 5px #130f1b, 0 0 0 6px #eac18366, 0 22px 60px #070409bd; }
	.plate::before, .plate::after { content: ''; position: absolute; width: 10px; height: 10px; background: var(--seal-ink); transform: rotate(45deg); top: calc(50% - 5px); }
	.plate::before { left: -6px; } .plate::after { right: -6px; }
	.plate img { display: block; margin: -42px auto 7px; object-fit: contain; filter: drop-shadow(0 5px 10px #0009); }
	.eyebrow { color: var(--seal-ink); text-transform: uppercase; letter-spacing: .14em; font: 750 clamp(.69rem, 2.7vw, .89rem) var(--ui-font, Georgia); margin: 0 0 7px; }
	h2 {
		color: #ffe596; font: 900 clamp(2.4rem, 10vw, 5rem)/.91 var(--ui-font-marquee);
		margin: 0; letter-spacing: .015em; text-transform: uppercase; text-wrap: balance;
		text-shadow: 0 2px #b56b2c, 0 4px #542b20, 0 6px 12px #000b;
	}
	.spins { color: #fdf5d9; font: 900 clamp(1.55rem, 6vw, 2.75rem)/1 var(--ui-font-marquee); margin: .44rem 0; text-transform: uppercase; }
	.rule { color: var(--paper); font: 500 clamp(.82rem, 3.8vw, 1rem)/1.35 system-ui; margin: 0; }
	.tips { margin: 8px auto 0; padding-inline-start: 18px; max-width: 42ch; color: #ede1e8; text-align: start; font: 500 13px/1.35 system-ui, sans-serif; }
	.tips li { font: 550 13px/1.45 var(--ui-font-body); letter-spacing: 0; text-transform: none; padding-block: 2px; }
	.tips li::marker { color: var(--seal-ink); }
	.plate:not(.closing) { background: radial-gradient(ellipse at top, color-mix(in srgb, var(--seal-ink) 20%, #1b1425), #15131f 70%); }
	.plate:not(.closing) .proceed { background: var(--court-cta); color: #281904; border-color: #ffde91; }
	.plate.closing {
		width: min(700px, 100%);
		padding: 0 24px 24px;
		isolation: isolate;
		--leather: #17413e;
		--rim: #c8a266;
		--binding: #154940;
		background: #170e1b;
		border: 2px solid #956236;
		border-radius: 12px 12px 8px 8px;
		box-shadow: 0 3px #77421e, 0 5px #28141b, 0 18px 45px #050309dd;
	}
	.plate.closing.earned { --leather: #512336; --binding: #922839; --rim: #efbe6d; }
	.closing::before, .closing::after { display: none; }
	.binding { position: absolute; inset: 0; z-index: -1; pointer-events: none; }
	.leaves {
		position: absolute; inset: -9px 50% 6px 3px; transform-origin: right center;
		border-radius: 9px 45% 48% 4px / 5px 15px 12px 4px;
		border: 1px solid var(--rim);
		border-right-color: #0a0710;
		background:
			linear-gradient(90deg, #0004, transparent 7% 76%, #ffcf8810 87%, #0a041188 99%, #100913),
			radial-gradient(ellipse at 100% 10%, var(--leather), #1c1523 73%, #110d19);
		box-shadow: inset 0 0 0 4px #140c17, inset 0 0 0 5px #c894546b, 0 2px #815331, 0 3px #e0bb79, 0 5px #60371e, 0 6px #c99351;
	}
	.leaves::before {
		content: ''; position: absolute; right: -1px; top: 14px; bottom: 12px; width: 12px;
		background: linear-gradient(90deg, transparent, #160e1be6 60%, #110b16);
	}
	.leaves.verso { left: 50%; right: 3px; scale: -1 1; transform-origin: center; }
	.leaves svg { position: absolute; left: 4px; top: 4px; width: min(44%, 136px); }
	.leaves::after {
		content: ''; position: absolute; bottom: 0; left: 12%; width: clamp(14px, 3vw, 28px); height: 21%;
		translate: 0 35%; clip-path: polygon(0 0, 100% 0, 100% 100%, 50% 78%, 0 100%);
		background: linear-gradient(#0c0715 0%, transparent 34%, #06020e77 67%, transparent 75%),
			linear-gradient(90deg, #180919, var(--rim) 8%, var(--binding) 10%, var(--binding) 90%, var(--rim) 92%, #180919);
	}
	.verso::after { display: none; }
	.illuminated { position: relative; width: min(68%, 248px); aspect-ratio: 1024/371; margin: -40px auto 7px; }
	.plate.closing .illuminated img { width: 100%; height: 100%; margin: 0; filter: drop-shadow(0 4px 4px #080513bb); }
	.cameo {
		position: absolute; left: 39.05%; top: 5.9%; width: 21.9%; aspect-ratio: 1; border-radius: 50%;
		background: #281728 50% 32% / 286% auto; box-shadow: inset 0 0 5px 2px #230d12, 0 0 0 1px #ffc478;
	}
	.closing:not(.earned) .cameo { filter: sepia(.6) saturate(.55); }
	@media (max-height: 450px) {
		.illuminated { width: 118px; margin: -21px auto 1px; }
		.leaves svg { width: 72px; }
		.leaves::after { translate: 0 15%; }
	}
	@media (prefers-reduced-motion: no-preference) {
		[data-reduced='false'] .leaves { animation: open-leaf .38s cubic-bezier(.17,.84,.25,1) backwards; }
		[data-reduced='false'] .leaves.verso { animation-name: open-verso; }
	}
	@keyframes open-leaf { from { transform: perspective(700px) rotateY(-52deg); } }
	@keyframes open-verso { from { transform: translateX(24%) scaleX(.52); } }
	.closing .eyebrow { display: flex; align-items: center; justify-content: center; gap: 10px; color: #eccb8a; text-shadow: 0 1px 0 #09050c; }
	.closing .eyebrow::before, .closing .eyebrow::after { content: ''; flex: 0 1 32px; height: 1px; background: linear-gradient(90deg, transparent, #d4a65a); }
	.closing .eyebrow::after { background: linear-gradient(270deg, transparent, #d4a65a); }
	.closing h2 { font-size: clamp(1.6rem, 6.8vw, 3.2rem); color: #ffe8a6; text-shadow: 0 1px 0 #6e3d17, 0 3px 8px #07030ae6; }
	.closing .spins { font-variant-numeric: tabular-nums; font-size: clamp(2.1rem, 12vw, 4.9rem); color: #fff8e6; text-shadow: 0 2px 0 #2b180e, 0 4px 12px #000c; overflow-wrap: anywhere; }
	.closing.earned .spins { color: #ffe59e; text-shadow: 0 2px 0 #6c3b14, 0 0 18px #e3b9774d; }
	.closing dl {
		display: grid;
		grid-template-columns: repeat(2, minmax(0, 1fr));
		gap: 8px;
		margin: 14px 0 0;
		padding-top: 12px;
		border-top: 1px solid #c89b544d;
		font-family: var(--ui-font-body, system-ui, sans-serif);
		font-variant-numeric: tabular-nums;
	}
	.closing dl > div {
		display: flex;
		flex-direction: column;
		justify-content: center;
		min-width: 0;
		padding: 8px 4px;
		border: 1px solid #c89b5459;
		border-radius: 3px;
		background: linear-gradient(180deg, #110b15eb, #1b1221d1);
		box-shadow: inset 0 1px 0 #050209cc, inset 0 -1px 0 #e6bd7724;
	}
	.closing dt {
		font: 600 13px/1.25 var(--ui-font-body, system-ui, sans-serif);
		font-variant-numeric: tabular-nums;
		color: #e4d2b6;
		letter-spacing: .015em;
		overflow-wrap: break-word;
	}
	.closing dd {
		margin: 4px 0 0;
		font: 700 16px/1.2 var(--ui-font-body, system-ui, sans-serif);
		font-variant-numeric: tabular-nums;
		color: #fff6df;
		overflow-wrap: break-word;
	}
	.closing .proceed {
		margin-top: 16px;
		min-height: 44px;
		padding: 10px 26px;
		border: 1px solid #f0c97e;
		border-radius: 5px;
		background: linear-gradient(180deg, #3c2638 0%, #241625 55%, #190f1b 100%);
		color: #fff2cf;
		box-shadow: inset 0 1px 0 #ffe6a866, inset 0 -1px 0 #0009, 0 4px 14px #050208b3;
		text-shadow: 0 1px 2px #000c;
	}
	.closing.earned .proceed { border-color: #ffe29a; }
	.closing .proceed:hover {
		border-color: #ffe3a3;
		background: linear-gradient(180deg, #4b2f45 0%, #2d1b2d 55%, #201322 100%);
	}
	@media (prefers-reduced-motion: no-preference) {
		[data-reduced='false'] .plate { animation: land .32s cubic-bezier(.18,.82,.27,1) both; }
		[data-reduced='false'] .closing.earned .illuminated { animation: seal-press .46s cubic-bezier(.22,.85,.32,1) .12s 1 both; }
	}
	@keyframes land { from { opacity: 0; transform: translateY(15px) scale(.97); } to { opacity: 1; transform: none; } }
	@keyframes seal-press { from { opacity: .65; transform: translateY(-6px) scale(1.07); } to { opacity: 1; transform: none; } }
	.action { border: 0; font: 750 .84rem system-ui; color: inherit; background: transparent; }
	.action[aria-disabled='false'] { cursor: pointer; }
	.action span { position: absolute; right: max(16px, env(safe-area-inset-right)); bottom: max(16px, env(safe-area-inset-bottom)); border: 1px solid var(--seal-ink); background: #130e20eb; padding: .68rem 1.05rem; border-radius: 100px; white-space: nowrap; }
	.proceed { margin-top: 16px; min-height: 44px; padding: 9px 22px; border: 1px solid var(--seal-ink); border-radius: 6px; background: #261b39; color: #f0d9ff; cursor: pointer; font: 900 clamp(1.05rem, 4vw, 1.35rem)/1 var(--ui-font-marquee); letter-spacing: .035em; text-transform: uppercase; }
	.action:focus-visible span, .proceed:focus-visible { outline: 2px solid #fff5d5; outline-offset: 3px; }
	@media (max-width: 600px) {
		.landing.receipt { padding-inline: 8px; }
		.plate.closing { padding-inline: 12px; }
	}
	@media (max-width: 380px) {
		.landing.receipt { padding-inline: 7px; }
		.plate.closing { padding-inline: 10px; }
		.closing dl { gap: 6px; }
		.closing dl > div { padding: 8px 2px; }
	}
	@media (min-width: 684px) {
		.closing dl { grid-template-columns: 1fr 1fr 1.2fr 1fr; gap: 10px; }
		.closing dl > div { padding: 9px 6px; }
	}
	@media (max-height: 450px) {
		.landing { padding-block: 32px 12px; }
		.landing.receipt { padding-block: 24px 8px; }
		.plate { padding-bottom: 12px; }
		.plate.closing { padding-bottom: 8px; }
		.plate img { width: 44px; height: 44px; margin-top: -24px; margin-bottom: 3px; }
		h2 { font-size: min(7vw, 2rem); }
		.closing h2 { font-size: clamp(1.15rem, 5.5vh, 1.7rem); line-height: .95; }
		.spins { margin-block: .28rem; font-size: 1.6rem; }
		.closing .spins { font-size: clamp(1.3rem, 7.5vh, 2.2rem); margin: 2px 0; }
		.closing .eyebrow { margin-bottom: 2px; font-size: 12px; }
		.closing dl { margin-top: 5px; padding-top: 5px; gap: 6px; }
		.closing dl > div { padding: 5px 4px; }
		.closing dd { margin-top: 2px; }
		.tips { margin-top: 5px; }
		.proceed { margin-top: 9px; }
		.closing .proceed { margin-top: 6px; padding: 6px 22px; font-size: clamp(1rem, 4.5vh, 1.25rem); }
	}
</style>