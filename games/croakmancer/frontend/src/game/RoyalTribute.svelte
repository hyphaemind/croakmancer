<script lang="ts">
	import { asset, winMetal } from './presentation';
	import type { Tribute } from './court.svelte';

	const { prize, turbo }: { prize: Tribute; turbo: boolean } = $props();
	const metal = $derived(winMetal[prize.id] ?? 'gold');
	const plate = $derived(asset(`branding/G2_bigwin_${metal}_9slice.png`));
	const figures = $derived(Math.min(13, 84 / Math.max(1, Array.from(prize.amount).length)));
</script>

<div class="tribute" class:turbo class:still={prize.still} class:landed={prize.landed} data-tier={prize.id}
	aria-hidden="true" style:opacity={prize.alpha}>
	<div class="observatory">
		<svg class="rose" viewBox="-400 -400 800 800" fill="none" aria-hidden="true">
			<defs>
				<linearGradient id="window-pane" x2="0" y2="1">
					<stop stop-color="var(--jewel)" stop-opacity=".62" />
					<stop offset=".25" stop-color="var(--shade)" stop-opacity=".56" />
					<stop offset=".93" stop-color="var(--jewel)" stop-opacity=".09" />
				</linearGradient>
				<g id="lancet" stroke="var(--metal)">
					<path d="M0 -362Q96 -288 0 -146Q-96 -288 0 -362Z" fill="url(#window-pane)" stroke-width="2" />
					<path d="M0 -353Q79 -280 0 -161Q-79 -280 0 -353ZM0 -314V-150M-36 -286Q0 -243 36 -286" />
					<path d="M0 -345L13 -312 0 -290 -13 -312Z" fill="var(--shade)" />
					<path d="M0 -332L5 -310 0 -300 -5 -310Z" fill="var(--jewel)" />
					<circle cy="-371" r="3.5" fill="#fff3b8" />
				</g>
			</defs>
			<circle r="380" stroke="var(--metal)" stroke-width="3" />
			<circle r="372" stroke="var(--metal)" stroke-dasharray="1 5.493" stroke-width="5" />
			<circle r="364" stroke="var(--metal)" />
			<circle r="280" stroke="var(--jewel)" stroke-dasharray="11 5" />
			{#each Array(24) as _, i}
				<use href="#lancet" transform={`rotate(${i * 15})`} />
			{/each}
		</svg>
		{#each [-1, 1] as side}
			<svg class="standard" style:--side={side} viewBox="0 0 120 420" fill="none" aria-hidden="true">
				<path d="M4 0H116V336L60 406 4 336Z" fill="var(--shade)" stroke="var(--bevel)" stroke-width="5" />
				<path d="M7 0H113V335L60 401 7 335ZM14 0V333L60 391 106 333V0" stroke="var(--metal)" stroke-width="2" />
				<path d="M22 0H52L32 344ZM93 0H105L82 344Z" fill="#090215" opacity=".4" />
				<path d="M60 0H77L62 357Z" fill="#fffbed" opacity=".12" />
				<g stroke="var(--metal)" stroke-width="2">
					<path d="M60 88Q67 142 101 170Q68 194 60 262Q52 194 19 170Q53 142 60 88Z" fill="#160e21" />
					<path d="M35 158L50 170 60 145 70 170 85 158 77 187H43Z" fill="var(--metal)" />
					<path d="M43 194H77M60 0V88M60 262V326" />
					<path d="M60 325L70 344 60 368 50 344Z" fill="var(--jewel)" />
				</g>
			</svg>
		{/each}
		{#key prize.id}
			<div class="constellation">
				{#each [12, 38, 72, 111, 144, 171, 206, 230, 282, 317, 344] as angle, i}
					<i style:--angle={`${angle}deg`} style:--delay={i % 4}></i>
				{/each}
			</div>
		{/key}
	</div>
	<div class="stage">
		{#key prize.id}
			<svg class="insignia" viewBox="-500 0 1000 580" fill="none" aria-hidden="true">
				<defs>
					<linearGradient id="chasing" x2=".2" y2="1">
						<stop stop-color="#fff7bd"/><stop offset=".26" stop-color="var(--metal)"/>
						<stop offset=".49" stop-color="var(--bevel)"/><stop offset=".66" stop-color="#fff0a3"/>
						<stop offset="1" stop-color="#914625"/>
					</linearGradient>
				</defs>
				{#each [-1, 1] as side}
					<g transform={`scale(${side} 1)`} stroke="url(#chasing)" stroke-width="3" stroke-linejoin="round">
						{#if prize.id === 'big'}
							<g class="ribbon-tail">
								<path d="M249 298L412 292Q377 354 455 465L388 442 350 498Q287 403 249 298Z" fill="#66182a"/>
								<path d="M262 303Q298 410 350 482L385 432 437 451Q389 369 395 316"/>
								<path d="M301 342Q314 413 349 447L369 413 414 425Q380 376 379 349" fill="#ab3541" stroke="none"/>
								<path d="M350 372L374 388 370 411 346 393Z" fill="url(#chasing)"/>
							</g>
						{:else if prize.id === 'mega'}
							<g class="quill">
								<path d="M287 201Q290 84 468 2L450 69 414 96 445 85Q399 192 287 201Z" fill="#10203f"/>
								<path d="M303 178Q329 94 455 18L408 75 381 83 395 85 334 161Z" fill="#b9e9ff" stroke="none"/>
								<path d="M328 170L402 96 433 95 383 124 410 118Q372 158 328 170Z" fill="#5485b7"/>
								<path d="M276 218Q351 125 454 24M304 165L330 127M361 116L386 70"/>
							</g>
						{:else if prize.id === 'epic'}
							{#each [0, 1, 2] as i}
								<g transform={`translate(${348 + i * 46} ${i === 1 ? 3 : 44})`}>
									<g class="spire" style:--n={i}>
										<path d="M-27 183L-23 74 0 4 23 74 27 183Z" fill="#36194d"/>
										<path d="M-14 143V81L0 34 14 81V143Z" fill="#973dc5"/>
										<path d="M0 35L14 81 0 122 -14 81Z" fill="#f4caff"/>
										<path d="M0 36L14 81H0L-14 81 0 120Z" fill="#bd73ef" stroke="none"/>
										<circle r="4" cy="5" fill="#fffbe3"/>
									</g>
								</g>
							{/each}
						{:else}
							<g class="plumage">
								{#each [0, 1, 2, 3] as i}
									<g transform={`rotate(${i * 17 - 25} 253 208)`}>
										<path d="M220 213Q251 108 334 94Q396 86 423 59Q430 174 220 213Z" fill="var(--shade)" stroke-width="5"/>
										<path d="M254 190Q310 114 392 100Q377 138 254 190Z" fill="var(--jewel)" opacity=".44"/>
										<path d="M246 204Q365 152 420 66Q406 148 246 204Z" fill="url(#chasing)"/>
									</g>
								{/each}
								<path d="M361 321C437 374 462 435 381 487C406 451 331 407 361 321Z" fill="var(--shade)"/>
								<path d="M374 357Q437 422 390 460Q403 420 374 357Z" fill="url(#chasing)"/>
								<path d="M380 459L401 492 380 542 359 492Z" fill="var(--jewel)"/>
								<path d="M380 460L400 492H380V540L360 492Z" fill="#160f31" opacity=".54" stroke="none"/>
							</g>
						{/if}
					</g>
				{/each}
			</svg>
			<div class="medal">
				{#if prize.id === 'big'}
					<svg class="tier-seal" viewBox="0 0 200 200" fill="none" aria-hidden="true">
						<defs>
							<radialGradient id="tribute-wax" cx="44%" cy="38%" r="60%">
								<stop offset="0" stop-color="#cc4236"/><stop offset=".55" stop-color="#871c1e"/><stop offset="1" stop-color="#3e0a0e"/>
							</radialGradient>
							<linearGradient id="tribute-wax-rim" x2="0" y2="1">
								<stop stop-color="#f7ca86"/><stop offset=".55" stop-color="#b97236"/><stop offset="1" stop-color="#ffdfa0"/>
							</linearGradient>
						</defs>
						<path d="M100 10Q111 10 118 17Q129 14 137 22Q149 23 154 33Q166 37 168 48Q179 55 177 67Q186 77 181 88Q187 99 179 109Q182 121 171 129Q171 141 159 146Q155 157 142 158Q136 168 123 166Q114 174 100 170Q86 174 77 166Q64 168 58 158Q45 157 41 146Q29 141 29 129Q18 121 21 109Q13 99 19 88Q14 77 23 67Q21 55 32 48Q34 37 46 33Q51 23 63 22Q71 14 82 17Q89 10 100 10Z"
							fill="url(#tribute-wax)" stroke="#2b0608" stroke-width="3"/>
						<circle cx="100" cy="91" r="66" stroke="#36090c" stroke-width="5"/>
						<circle cx="100" cy="91" r="62" stroke="url(#tribute-wax-rim)" stroke-width="1.6" opacity=".82"/>
						<circle cx="100" cy="91" r="54" stroke="#f6c58044" stroke-width="1" stroke-dasharray="3 4"/>
						<g stroke="url(#tribute-wax-rim)" stroke-width="2" stroke-linejoin="round">
							<path d="M71 91L76 62L89 75L100 50L111 75L124 62L129 91Z" fill="#5e1114"/>
							<path d="M73 95H127" stroke-width="3.2" stroke-linecap="round"/>
							<circle cx="100" cy="45" r="3.5" fill="#ffd995"/>
							<circle cx="75" cy="57" r="2.8" fill="#ffd995"/>
							<circle cx="125" cy="57" r="2.8" fill="#ffd995"/>
							<path d="M84 103Q100 111 116 103" stroke-width="1.5" opacity=".75"/>
						</g>
					</svg>
				{:else if prize.id === 'mega'}
					<svg class="tier-book" viewBox="0 0 620 210" fill="none" aria-hidden="true">
						<defs>
							<linearGradient id="tribute-page" x2="0" y2="1">
								<stop stop-color="#fff8ea"/><stop offset=".58" stop-color="#dec9a4"/><stop offset="1" stop-color="#9e8566"/>
							</linearGradient>
							<linearGradient id="tribute-cover" x2="0" y2="1">
								<stop stop-color="#35557c"/><stop offset=".5" stop-color="#192944"/><stop offset="1" stop-color="#0b1221"/>
							</linearGradient>
							<linearGradient id="tribute-silver" x2="0" y2="1">
								<stop stop-color="#ffffff"/><stop offset=".5" stop-color="#b9e2ff"/><stop offset="1" stop-color="#6084aa"/>
							</linearGradient>
						</defs>
						{#each [1, -1] as side}
							<g transform={`translate(310 0) scale(${side} 1)`}>
								<path d="M0 154Q96 142 182 112Q252 86 298 34Q282 104 226 142Q144 176 0 176Z"
									fill="url(#tribute-cover)" stroke="url(#tribute-silver)" stroke-width="2.5"/>
								<path d="M0 148Q92 132 174 92Q232 62 276 18Q254 88 196 122Q120 156 0 162Z"
									fill="#b79f81" stroke="#6f5a44" stroke-width="1.4"/>
								<path d="M0 142Q86 122 158 76Q208 44 246 8Q224 74 170 108Q102 144 0 152Z"
									fill="url(#tribute-page)" stroke="#b39362" stroke-width="1.6"/>
								<path d="M22 134Q96 112 160 66Q198 38 224 18" stroke="#5b84b4" stroke-width="1.2" opacity=".7"/>
								<path d="M36 118Q98 96 148 56M54 100Q104 82 136 52" stroke="#c3954c" stroke-width="1.2" opacity=".8"/>
								<path d="M188 42L196 36L192 46Z" fill="#9eeaff"/>
							</g>
						{/each}
						<path d="M310 48L326 84L310 132L294 84Z" fill="#182a45" stroke="url(#tribute-silver)" stroke-width="2.5"/>
						<path d="M310 60L320 84L310 118L300 84Z" fill="var(--jewel)" stroke="#fff"/>
						<path d="M300 84L310 60V84Z" fill="#ffffffcc"/>
					</svg>
				{:else if prize.id === 'epic'}
					<svg class="tier-crown" viewBox="0 0 480 200" fill="none" aria-hidden="true">
						<defs>
							<linearGradient id="tribute-crown-gold" x2="0" y2="1">
								<stop stop-color="#fff8d6"/><stop offset=".45" stop-color="#f7c86b"/><stop offset=".75" stop-color="#b57128"/><stop offset="1" stop-color="#ffea9c"/>
							</linearGradient>
							<linearGradient id="tribute-amethyst" x2="0" y2="1">
								<stop stop-color="#fbe4ff"/><stop offset=".45" stop-color="#c364ff"/><stop offset="1" stop-color="#4e1678"/>
							</linearGradient>
						</defs>
						<path d="M132 150Q144 46 240 16Q336 46 348 150" stroke="#efafff44" stroke-width="2"/>
						<path d="M98 150L70 58Q114 82 138 112L152 38Q184 78 206 106L240 16L274 106Q296 78 328 38L342 112Q366 82 410 58L382 150Z"
							fill="url(#tribute-crown-gold)" stroke="#5b2c12" stroke-width="3" stroke-linejoin="round"/>
						<path d="M116 146L94 82Q126 102 146 124L158 64Q184 96 206 120L240 42L274 120Q296 96 322 64L334 124Q354 102 386 82L364 146Z"
							fill="#411b52" opacity=".48"/>
						<path d="M92 140Q240 124 388 140L396 160Q240 144 84 160Z" fill="url(#tribute-crown-gold)" stroke="#5b2c12" stroke-width="2.6"/>
						<circle cx="240" cy="14" r="7" fill="#fff3c2" stroke="#6c3416" stroke-width="2"/>
						<circle cx="152" cy="36" r="5.5" fill="#fff3c2" stroke="#6c3416" stroke-width="1.8"/>
						<circle cx="328" cy="36" r="5.5" fill="#fff3c2" stroke="#6c3416" stroke-width="1.8"/>
						<circle cx="69" cy="56" r="5" fill="#fff3c2" stroke="#6c3416" stroke-width="1.8"/>
						<circle cx="411" cy="56" r="5" fill="#fff3c2" stroke="#6c3416" stroke-width="1.8"/>
						<path d="M240 62L257 90L240 122L223 90Z" fill="url(#tribute-amethyst)" stroke="#ffe8a8" stroke-width="2.2"/>
						<path d="M223 90L240 62V90Z" fill="#ffffff99"/>
						{#each [-1, 1] as side}
							<path d={`M${240 + side * 88} 82L${240 + side * 98} 101L${240 + side * 88} 120L${240 + side * 78} 101Z`}
								fill="url(#tribute-amethyst)" stroke="#ffe8a8" stroke-width="1.8"/>
							<circle cx={240 + side * 56} cy="138" r="5.5" fill="url(#tribute-amethyst)" stroke="#ffe8a8" stroke-width="1.5"/>
						{/each}
						<circle cx="240" cy="136" r="6.5" fill="url(#tribute-amethyst)" stroke="#ffe8a8" stroke-width="1.8"/>
					</svg>
				{:else}
					<svg class="tier-rays" viewBox="0 0 1000 350" fill="none" aria-hidden="true">
						<defs>
							<radialGradient id="tribute-ray-fade" cx="50%" cy="48%" r="50%">
								<stop offset=".18" stop-color="#fff" stop-opacity=".95"/>
								<stop offset=".68" stop-color="#fff" stop-opacity=".42"/>
								<stop offset="1" stop-color="#fff" stop-opacity="0"/>
							</radialGradient>
							<mask id="tribute-ray-mask">
								<rect width="1000" height="350" fill="url(#tribute-ray-fade)"/>
							</mask>
							<linearGradient id="tribute-max-gold" x2="0" y2="1">
								<stop stop-color="#fffbe0"/><stop offset=".5" stop-color="#ffd56f"/><stop offset="1" stop-color="#b96d24"/>
							</linearGradient>
						</defs>
						<g mask="url(#tribute-ray-mask)">
							{#each [-68, -50, -34, -18, 18, 34, 50, 68] as deg, i}
								<g transform={`translate(500 172) rotate(${deg})`}>
									<path d="M-9 0L0 -470L9 0Z" fill={i % 2 ? 'var(--metal)' : 'var(--jewel)'} opacity={prize.id === 'max' ? .78 : .58}/>
								</g>
							{/each}
							{#each [-82, -59, -42, 42, 59, 82] as deg}
								<g transform={`translate(500 172) rotate(${deg})`}>
									<path d="M-3 0L0 -470L3 0Z" fill="#fffdf0" opacity=".65"/>
								</g>
							{/each}
						</g>
						{#if prize.id === 'max'}
							<path d="M214 148Q274 26 500 10Q726 26 786 148" stroke="url(#tribute-max-gold)" stroke-width="2.6" opacity=".9"/>
							<path d="M174 156Q248 12 500 2Q752 12 826 156" stroke="#ffe59966" stroke-width="1.4"/>
							{#each [1, -1] as side}
								<g transform={`translate(500 0) scale(${side} 1)`} stroke="url(#tribute-max-gold)">
									<path d="M242 152Q354 128 446 66Q394 114 334 138Q404 120 476 102Q390 144 256 168Z" fill="url(#tribute-max-gold)" stroke-width="1.5" opacity=".9"/>
									<path d="M206 104Q296 62 372 28Q312 70 242 108" stroke-width="2" opacity=".78"/>
									<circle cx="448" cy="64" r="4" fill="#fff8d4" stroke="none"/>
								</g>
							{/each}
						{/if}
					</svg>
					<div class="crest">
						<img src={asset('ui/C1_cast_crest_2x.png')} alt="" />
						<div class="king" style:background-image={`url('${asset('ui/croakus_stand.webp')}')`}></div>
					</div>
					{#if prize.id === 'max'}
						<svg class="tier-finial" viewBox="0 0 160 56" fill="none" aria-hidden="true">
							<path d="M34 48L22 18L50 32L80 4L110 32L138 18L126 48Z" fill="url(#tribute-max-gold)" stroke="#5b2810" stroke-width="2.4" stroke-linejoin="round"/>
							<circle cx="80" cy="5" r="4.5" fill="#fff7cc" stroke="#5b2810" stroke-width="1.5"/>
							<circle cx="22" cy="17" r="3.5" fill="#fff7cc" stroke="#5b2810" stroke-width="1.4"/>
							<circle cx="138" cy="17" r="3.5" fill="#fff7cc" stroke="#5b2810" stroke-width="1.4"/>
							<path d="M80 20L88 32L80 44L72 32Z" fill="var(--jewel)" stroke="#fff4c4" stroke-width="1.4"/>
						</svg>
					{/if}
				{/if}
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
		--jewel: #76ffce; --shade: #134438; --metal: #ffcf77; --bevel: #9e6122; --beat: 460ms;
		background: #09061038;
	}
	.turbo { --beat: 245ms; }
	[data-tier=mega] { --jewel: #9eeaff; --shade: #14345a; --metal: #e2f6ff; --bevel: #5e7fa4; }
	[data-tier=epic] { --jewel: #efafff; --shade: #462455; --metal: #ffe494; }
	[data-tier=croakmancer] { --jewel: #73ffe3; --shade: #184843; --metal: #fff296; }
	[data-tier=max] { --jewel: #ffb458; --shade: #722520; --metal: #ffe286; }
	.stage {
		position: absolute; left: 50%; top: 50%; translate: -50% -50%;
		width: min(94vw, 116dvh, 1050px); aspect-ratio: 100 / 58; container-type: inline-size;
	}
	.medal { position: absolute; inset: 0; z-index: 1; }
	.insignia { position: absolute; width: 100%; inset: 0; }
	.insignia :is(.ribbon-tail, .quill, .spire, .plumage) { transform-box: fill-box; }
	@media (prefers-reduced-motion: no-preference) {
		.tribute:not(.still) .ribbon-tail { transform-origin: top; animation: ribbon-drop var(--beat) ease-out backwards; }
		.tribute:not(.still) .quill { transform-origin: left bottom; animation: write-arc var(--beat) ease-out backwards; }
		.tribute:not(.still) .spire { animation: cut-glass calc(var(--beat) * .74) calc(var(--n) * var(--beat) * .09) ease-out backwards; }
		.tribute:not(.still) .plumage { transform-origin: left 40%; animation: mantle var(--beat) cubic-bezier(.22,.76,.26,1) backwards; }
	}
	@keyframes ribbon-drop { from { transform: scaleY(.12); } 75% { transform: scaleY(1.04); } }
	@keyframes write-arc { from { transform: rotate(40deg) scale(.6); opacity: 0; } 78% { transform: rotate(-3deg); } }
	@keyframes cut-glass { from { transform: translateY(100%); opacity: 0; } 73% { transform: translateY(-3%); } }
	@keyframes mantle { from { transform: scale(.52) rotate(15deg); opacity: 0; } 73% { transform: scale(1.035) rotate(-2deg); } }
	.tier-seal { position: absolute; left: 37%; top: .4cqi; width: 26%; aspect-ratio: 1; filter: drop-shadow(0 .4cqi .7cqi #07030cb0); }
	.tier-book { position: absolute; left: 19%; top: .4cqi; width: 62%; aspect-ratio: 620 / 210; filter: drop-shadow(0 .4cqi .7cqi #07040eb0); }
	.tier-crown { position: absolute; left: 26%; top: 0; width: 48%; aspect-ratio: 480 / 200; filter: drop-shadow(0 .4cqi .8cqi #12061eb8); }
	.tier-rays { position: absolute; left: 0; top: 0; width: 100%; aspect-ratio: 1000 / 350; }
	.tier-finial { position: absolute; left: 42%; top: 0; width: 16%; aspect-ratio: 160 / 56; z-index: 1; filter: drop-shadow(0 .25cqi .4cqi #120709b0); }
	.crest { position: absolute; left: 21%; top: 0; width: 58%; aspect-ratio: 1024/371; }
	[data-tier=max] .crest { top: 2cqi; }
	.crest img { width: 100%; height: 100%; }
	.king {
		position: absolute; width: 21.9%; left: 39.05%; top: 5.9%; aspect-ratio: 1; border-radius: 50%;
		background-color: #271324; background-size: 286% auto; background-position: 50% 32%;
		box-shadow: inset 0 0 .9cqi .24cqi #240d0d, 0 0 .35cqi #ffcf78;
	}
	[data-tier=max] .king { box-shadow: inset 0 0 .9cqi .24cqi #240d0d, 0 0 .55cqi #ffe286; }
	.plaque {
		position: absolute; z-index: 1; top: 15cqi; left: 5%; width: 90%; height: 21.5cqi; box-sizing: border-box;
		display: grid; place-items: center; border: solid transparent; border-width: 4.7cqi 9.4cqi 4.2cqi;
		border-image-slice: 56 112 50 112 fill;
	}
	.plaque::before { content: ""; position: absolute; inset: 0; background: linear-gradient(90deg, transparent, #09111655, transparent); }
	.plaque b, strong {
		white-space: nowrap; font: 900 11.7cqi/.95 var(--ui-font-marquee); color: #fff6d0;
		letter-spacing: .021em; -webkit-text-stroke: .09cqi #fff4c6;
		background: linear-gradient(#fff8e0 22%, var(--metal) 53%, #c98536 54%, #ffe486 80%);
		background-clip: text; -webkit-text-fill-color: transparent;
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
		font-variant-numeric: tabular-nums lining-nums; font-feature-settings: "tnum" 1, "lnum" 1;
		letter-spacing: 0; -webkit-text-stroke: 0;
		background-image: linear-gradient(#fffef8 15%, #fff3c6 38%, var(--metal) 52%, var(--bevel) 56%, #f6d47a 82%, #fff8d6 96%);
		filter: drop-shadow(0 -.04cqi 0 #fffce688) drop-shadow(0 .14cqi 0 #2b1309) drop-shadow(0 .32cqi .42cqi #05020be6);
	}
	.landed strong {
		background-image: linear-gradient(#ffffff 16%, #fffbe0 44%, var(--jewel) 56%, var(--bevel) 62%, #ffe99c 86%, #fffdf0 98%);
	}
	.glint {
		opacity: 0; position: absolute; z-index: 2; left: calc(50% + var(--side) * 37cqi);
		top: 25.6cqi; width: 8cqi; aspect-ratio: 1; translate: -50% -50%;
		background: radial-gradient(closest-side, var(--jewel), transparent);
	}
	.glint::before { content: ''; display: block; height: 100%; background: #fff; clip-path: polygon(50% 0,55% 44%,90% 50%,55% 55%,50% 100%,45% 55%,10% 50%,45% 44%); }
	@media (prefers-reduced-motion: no-preference) {
		.tribute:not(.still) .medal { animation: strike var(--beat) cubic-bezier(.2,.8,.24,1) backwards; }
		.tribute:not(.still) :is(.tier-book, .tier-crown, .tier-finial) { animation: crest-rise var(--beat) ease-out backwards; }
		.tribute:not(.still) .tier-rays { animation: rays-fan var(--beat) ease-out backwards; }
		.tribute:not(.still) .polish::before { animation: sweep calc(var(--beat) * 1.5) var(--beat) ease-out backwards; }
		.tribute:not(.still) .purse { animation: reveal var(--beat) ease-out backwards; }
		.tribute.landed:not(.still) .glint { animation: gleam var(--beat) ease-out backwards; }
		.tribute.landed:not(.still) strong { animation: resolve var(--beat) ease-out backwards; }
	}
	@keyframes strike { from { transform: scale(.9) translateY(-5%); opacity: .82; } 48% { transform: scale(1.045); opacity: 1; } to { transform: none; } }
	@keyframes crest-rise { from { transform: translateY(14%) scale(.92); opacity: 0; } to { transform: none; opacity: 1; } }
	@keyframes rays-fan { from { transform: scale(.88); opacity: 0; } to { transform: none; opacity: 1; } }
	@keyframes sweep { from { transform: translateX(-110%); } 32%, 72% { opacity: 1; } to { transform: translateX(320%); } }
	@keyframes reveal { from { opacity: 0; transform: translateY(-20%); } 70% { transform: translateY(2%); opacity: 1; } }
	@keyframes gleam { from { transform: scale(.5) rotate(-20deg); } 24% { opacity: 1; transform: scale(1.36); } to { opacity: 0; transform: scale(.6) rotate(22deg); } }
	@keyframes resolve { 35% { transform: scale(1.055); } }
	.observatory {
		position: absolute; inset: 0; overflow: hidden;
		background: radial-gradient(ellipse at 50% 46%, var(--shade), #120e228c 56%, #06030cd9);
	}
	.rose, .constellation {
		position: absolute; left: 50%; top: 50%; translate: -50% -50%;
		width: min(134vw, 108dvh, 1470px); aspect-ratio: 1;
	}
	.rose { opacity: .46; }
	.standard {
		position: absolute; top: -2px; width: min(10vw, 17dvh); left: calc(50% + var(--side) * 41vw);
		translate: -50% 0; transform-origin: 50% 0; opacity: .93;
	}
	@media (orientation: portrait) {
		.standard { width: min(15vw, 8dvh); left: calc(50% + var(--side) * 36vw); }
	}
	.constellation i {
		position: absolute; left: 49%; top: 0; width: 2%; height: 100%; rotate: var(--angle); opacity: 0;
	}
	.constellation i::before {
		content: ''; display: block; width: 100%; aspect-ratio: .52;
		background: linear-gradient(var(--jewel), #fffde4, var(--metal));
		clip-path: polygon(50% 0, 62% 40%, 100% 50%, 62% 60%, 50% 100%, 38% 60%, 0 50%, 38% 40%);
	}
	@media (prefers-reduced-motion: no-preference) {
		.tribute:not(.still) .standard { animation: unfurl calc(var(--beat) * 1.35) cubic-bezier(.17,.79,.29,1) backwards; }
		.tribute:not(.still) .rose { animation: focus-glass calc(var(--beat) * 2) ease-out backwards; }
		.tribute:not(.still) .constellation i { animation: stardust calc(var(--beat) * 1.6) calc(var(--beat) * var(--delay) * .11) ease-out backwards; }
		.tribute:not(.still) .tier-seal { animation: impress var(--beat) ease-out backwards; }
		.tribute:not(.still) .tier-book { animation-name: unfold-pages; }
		.tribute:not(.still) .crest { animation: enthrone var(--beat) cubic-bezier(.22,.73,.25,1) backwards; }
	}
	@keyframes unfurl { from { transform: translateY(-100%); } 76% { transform: scaleY(1.04); } }
	@keyframes focus-glass { from { transform: scale(.84) rotate(-8deg); opacity: 0; } }
	@keyframes stardust { from { transform: scale(.48); } 30% { opacity: 1; } to { transform: scale(1.05); opacity: 0; } }
	@keyframes impress { from { transform: rotate(-22deg) scale(1.28); } 44% { transform: scale(.91); } }
	@keyframes unfold-pages { from { transform: scaleX(.14) translateY(26%); } 73% { transform: scaleX(1.06); } }
	@keyframes enthrone { from { transform: translateY(33%); opacity: 0; } 68% { transform: translateY(-4%); } }
</style>