<script lang="ts">
	import { asset, winMetal } from './presentation';
	import type { Tribute } from './court.svelte';
	import Astrolabe from './Astrolabe.svelte';

	const { prize, turbo }: { prize: Tribute; turbo: boolean } = $props();
	const metal = $derived(winMetal[prize.id] ?? 'gold');
	const plate = $derived(asset(`branding/G2_bigwin_${metal}_9slice.png`));
	// Allow for grouped amounts and currency suffixes without trimming the formatter's output.
	const figures = $derived(Math.min(13, 84 / Math.max(1, Array.from(prize.amount).length)));
</script>

<div class="tribute" class:turbo class:still={prize.still} class:landed={prize.landed} data-tier={prize.id}
	aria-hidden="true" style:opacity={prize.alpha}>
	<div class="stage">
		<div class="stars"><Astrolabe /></div>
		{#key prize.id}
			<div class="medal">
				<div class="crest">
					<img src={asset('ui/C1_cast_crest_2x.png')} alt="" />
					<div class="king" style:background-image={`url('${asset('ui/croakus_stand.webp')}')`}></div>
				</div>
				<div class="plaque" style:border-image-source={`url('${plate}')`}>
					<b class:long={prize.title.length > 9}>{prize.title}</b>
					<div class="polish"></div>
				</div>
			</div>
		{/key}
		<div class="purse">
			<svg class="engraving" viewBox="0 0 760 228" preserveAspectRatio="none" fill="none" aria-hidden="true">
				<defs>
					<linearGradient id="tribute-gilt" x2="0" y2="1">
						<stop stop-color="#72411d"/><stop offset=".48" stop-color="#ffe396"/>
						<stop offset=".76" stop-color="#b27336"/><stop offset="1" stop-color="#fff6b9"/>
					</linearGradient>
					<linearGradient id="tribute-ink" x2="0" y2="1">
						<stop stop-color="#0c0710"/><stop offset=".63" stop-color="#100e1a"/>
						<stop offset="1" stop-color="var(--shade)"/>
					</linearGradient>
				</defs>
				<path d="M5 10H755L704 122Q690 159 609 166Q465 172 380 215Q295 172 151 166Q70 159 56 122Z"
					fill="url(#tribute-ink)" stroke="url(#tribute-gilt)" stroke-width="4"/>
				{#each [1,-1] as side}
					<g transform={`translate(380 0) scale(${side} 1)`} stroke="url(#tribute-gilt)">
						<path d="M0 206Q73 168 228 159Q295 154 316 122L361 18" stroke-width="2"/>
						<path d="M0 192Q97 158 219 153Q284 150 304 120L350 18" stroke-width="1" opacity=".7"/>
						<path d="M0 203Q51 173 115 168Q61 170 23 180L0 179" fill="url(#tribute-gilt)"/>
						<path d="M263 157Q337 144 350 86Q328 90 321 108L325 79Q314 127 263 157Z" fill="url(#tribute-gilt)"/>
						<path d="M285 149Q311 143 337 106Q310 128 285 149" fill="#532c14" stroke="none"/>
					</g>
				{/each}
				<path d="M380 163L404 190 380 218 356 190Z" fill="#522819" stroke="url(#tribute-gilt)" stroke-width="4"/>
				<path d="M380 172L395 190 380 208 365 190Z" fill="var(--jewel)" stroke="#ffe4a7"/>
				<path d="M365 190L380 172V190Z" fill="#fffee8"/><path d="M380 190H395L380 208Z" fill="#0f1325" opacity=".55"/>
			</svg>
			<strong style:font-size={`${figures}cqi`}>{prize.amount}</strong>
		</div>
		{#each [1,-1] as side}
			<div class="glint" style:--side={side}></div>
		{/each}
	</div>
</div>

<style>
	.tribute {
		position: absolute; inset: 0; z-index: 5; overflow: hidden; pointer-events: none;
		--jewel: #76ffce; --shade: #134438; --metal: #ffcf77; --beat: 460ms;
		background: radial-gradient(ellipse closest-side, #08160f22 40%, #09071122 80%, #09061085 144%);
	}
	.turbo { --beat: 245ms; }
	[data-tier=mega] { --jewel: #9eeaff; --shade: #14345a; --metal: #e2f6ff; }
	[data-tier=epic] { --jewel: #efafff; --shade: #462455; --metal: #ffe494; }
	[data-tier=croakmancer] { --jewel: #73ffe3; --shade: #184843; --metal: #fff296; }
	[data-tier=max] { --jewel: #ffb458; --shade: #722520; --metal: #ffe286; }
	.stage {
		position: absolute; left: 50%; top: 50%; translate: -50% -50%;
		width: min(94vw, 116dvh, 1050px); aspect-ratio: 100 / 58; container-type: inline-size;
	}
	.stars { position: absolute; width: 73%; left: 13.5%; top: -8cqi; opacity: .42; }
	.medal { position: absolute; inset: 0; z-index: 1; }
	.crest { position: absolute; left: 21%; top: 0; width: 58%; aspect-ratio: 1024/371; }
	.crest img { width: 100%; height: 100%; }
	.king {
		position: absolute; width: 21.9%; left: 39.05%; top: 5.9%; aspect-ratio: 1; border-radius: 50%;
		background-color: #271324; background-size: 286% auto; background-position: 50% 32%;
		box-shadow: inset 0 0 .9cqi .24cqi #240d0d, 0 0 .35cqi #ffcf78;
	}
	.plaque {
		position: absolute; top: 15cqi; left: 5%; width: 90%; height: 21.5cqi; box-sizing: border-box;
		display: grid; place-items: center; border: solid transparent; border-width: 4.7cqi 9.4cqi 4.2cqi;
		border-image-slice: 56 112 50 112 fill;
		filter: drop-shadow(0 .6cqi .46cqi #110811b0);
	}
	.plaque::before { content: ""; position: absolute; inset: 0; background: linear-gradient(90deg, transparent, #09111655, transparent); }
	.plaque b, strong {
		white-space: nowrap; font: 900 11.7cqi/.95 var(--ui-font-marquee); color: #fff6d0;
		letter-spacing: .021em; -webkit-text-stroke: .09cqi #fff4c6;
		background: linear-gradient(#fff8e0 22%, var(--metal) 53%, #c98536 54%, #ffe486 80%);
		background-clip: text; -webkit-text-fill-color: transparent;
		filter: drop-shadow(0 .32cqi #85451f) drop-shadow(0 .38cqi .15cqi #140916);
	}
	.plaque b { z-index: 1; translate: 0 -.58cqi; }
	.plaque b.long { font-size: 9.5cqi; }
	.polish { position: absolute; inset: 0; overflow: hidden; }
	.polish::before {
		content: ''; display: block; width: 33%; height: 100%; opacity: 0;
		background: linear-gradient(107deg, transparent 15%, #ffebad50 50%, #fff7dc12 55%, transparent 80%);
	}
	.purse { position: absolute; width: 76%; top: 32.5cqi; left: 12%; aspect-ratio: 760 / 243; }
	.engraving { width: 100%; height: 100%; display: block; }
	strong {
		position: absolute; top: 40%; left: 50%; translate: -50% -50%; width: max-content; line-height: 1.18;
		font-variant-numeric: tabular-nums; letter-spacing: 0; -webkit-text-stroke: .1cqi #fff8dc;
		background-image: linear-gradient(#fffef6 35%, #fff6c3 68%, var(--metal) 90%);
	}
	.landed strong { background-image: linear-gradient(#fff 25%, #fffde0 50%, var(--jewel) 90%); }
	.glint {
		opacity: 0; position: absolute; z-index: 2; left: calc(50% + var(--side) * 37cqi);
		top: 25.6cqi; width: 8cqi; aspect-ratio: 1; translate: -50% -50%;
		background: radial-gradient(closest-side, var(--jewel), transparent); mix-blend-mode: screen;
	}
	.glint::before { content: ''; display: block; height: 100%; background: #fff; clip-path: polygon(50% 0,55% 44%,90% 50%,55% 55%,50% 100%,45% 55%,10% 50%,45% 44%); }
	@media (prefers-reduced-motion: no-preference) {
		.tribute:not(.still) .medal { animation: strike var(--beat) cubic-bezier(.2,.8,.24,1) both; }
		.tribute:not(.still) .stars { animation: unfurl calc(var(--beat) * 1.5) ease-out both; }
		.tribute:not(.still) .polish::before { animation: sweep calc(var(--beat) * 1.5) var(--beat) ease-out both; }
		.tribute:not(.still) .purse { animation: reveal var(--beat) ease-out both; }
		.tribute.landed:not(.still) .glint { animation: gleam var(--beat) ease-out both; }
		.tribute.landed:not(.still) strong { animation: resolve var(--beat) ease-out both; }
	}
	@keyframes strike { from { transform: scale(.84) translateY(-8%); opacity: 0; } 48% { transform: scale(1.045); opacity: 1; } to { transform: none; } }
	@keyframes unfurl { from { transform: scale(.66) rotate(-16deg); opacity: 0; } }
	@keyframes sweep { from { transform: translateX(-110%); } 32%, 72% { opacity: 1; } to { transform: translateX(320%); } }
	@keyframes reveal { from { opacity: 0; transform: translateY(-20%); } 70% { transform: translateY(2%); opacity: 1; } }
	@keyframes gleam { from { transform: scale(.5) rotate(-20deg); } 24% { opacity: 1; transform: scale(1.36); } to { opacity: 0; transform: scale(.6) rotate(22deg); } }
	@keyframes resolve { 35% { transform: scale(1.055); } }
</style>
