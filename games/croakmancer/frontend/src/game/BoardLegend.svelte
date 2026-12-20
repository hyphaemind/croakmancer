<script lang="ts">
	import { minWinCount } from './rules';

	type MatchGroup = { symbol: string; count: number; amount: number };
	const { board, portrait, reading, caption, matches, matchAmount, chainDepth, money, t, symbolArt, symbolName, trigger }: {
		board: { dock: { x: number; width: number; top: number }; envelopeTop: number };
		portrait: boolean;
		reading: boolean;
		caption: string;
		matches: readonly MatchGroup[];
		matchAmount: number;
		chainDepth: number;
		money: (amount: number) => string;
		t: (key: string, v?: Record<string, string | number>) => string;
		symbolArt: (id: string) => string;
		symbolName: (id: string) => string;
		trigger: { books: string; spins: number } | undefined;
	} = $props();
</script>

<div class="legend" class:reading style:left={`${board.dock.x}px`} style:width={`${board.dock.width}px`}
	style:top={`${portrait ? board.dock.top - 37 : board.envelopeTop / 2}px`}
	style:height={`${portrait ? 52 : Math.min(62, board.envelopeTop - 10)}px`}>
	{#each [1, -1] as side (side)}
		<svg class="flourish" viewBox="0 0 136 32" aria-hidden="true" fill="none" class:mirror={side < 0}>
			<path d="M0 16 76 14 94 16 76 18Z M42 12Q74 9 83 13Z M42 20Q74 23 83 19Z" fill="#d7a250" />
			<path d="M62 16Q84 16 93 8C105 -2 113 11 102 9M62 16Q84 16 93 24C105 34 113 21 102 23" stroke="#ffc973" stroke-width="1.5" />
			<path d="M89 16Q108 13 114 4L126 16 114 28Q108 19 89 16Z" fill="#643916" stroke="#ffd88b" />
			<path d="M101 16L114 9 121 16 114 23Z" fill="currentColor" />
			<path d="M101 16L114 9V16Z M128 16L132 12 136 16 132 20Z" fill="#fff7bc" />
		</svg>
	{/each}
	{#if reading}
		{#key matches}
			<div class="inscription sequence" class:several={matches.length > 1} class:royal={chainDepth >= 3}>
				<strong>{caption}</strong>
				{#if matches.length > 1}
					<em>+{money(matchAmount)}</em>
					<div class="parts">
						{#each matches as group (group.symbol)}
							<span><img src={symbolArt(group.symbol)} alt={symbolName(group.symbol)} />{group.count}<b>{money(group.amount)}</b></span>
						{/each}
					</div>
				{:else}
					{@const group = matches[0]}
					<span><img src={symbolArt(group.symbol)} alt={symbolName(group.symbol)} />{group.count}<b>+{money(group.amount)}</b></span>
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

<style>
	.legend { pointer-events: none; position: absolute; display: flex; align-items: center; justify-content: center; translate: 0 -50%; container-type: size; }
	.legend :is(strong, span, b) { text-shadow: 0 2px 2px var(--ink); }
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
	.sequence { color: #ffe9b2; background: linear-gradient(90deg,transparent,#103a31ec 23%,#102823fa 50%,#103a31ec 77%,transparent); overflow: clip; }
	@container (width < 265px) {
		.sequence { font-size: clamp(11px, 5.8cqw, 14px); }
	}
	.sequence strong { color: #a4f6d9; font-size: .92em; letter-spacing: .065em; }
	.sequence span { white-space: nowrap; gap: .2em; }
	.sequence b {
		color: #fff3c8; font: 800 1.16em/1 var(--ui-font-body); font-variant-numeric: tabular-nums;
		letter-spacing: -.035em; padding-inline-start: .52em; margin-inline-start: .3em;
		border-inline-start: 1px solid #cda65eaa; text-shadow: 0 2px 2px #050f11;
	}
	.sequence.several { width: 100%; font-size: clamp(10px, min(4.15cqw, 38cqh), 24px); gap: 1.4cqw; }
	.sequence.several b { font-size: 1.04em; padding-inline-start: .3em; }
	.sequence.several img { height: min(7cqw, 80%); }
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
	.sequence b, .sequence em {
		font-variant-numeric: tabular-nums; color: #ffedab;
		text-shadow: 0 1px #875421, 0 2px #301608, 0 3px 5px #070d0c;
	}
	.sequence em { font: 800 min(4.9cqw, 61cqh, 33px)/1 var(--ui-font-body); font-variant-numeric: tabular-nums; letter-spacing: -.03em; }
	.sequence .parts { display: flex; align-items: center; justify-content: center; height: 100%; gap: 1.6cqw; }
	.sequence.several b { font-size: min(3.3cqw, 50cqh, 24px); }
	.sequence.several strong { font-size: min(2.5cqw, 45cqh); }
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
</style>
