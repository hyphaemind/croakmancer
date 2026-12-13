<script lang="ts">
	import type { CourtState } from './court.svelte';

	const { court, bonus, turbo }: { court: CourtState; bonus: boolean; turbo: boolean } = $props();
	const id = $props.id();
	const brass = `url(#${id}-brass)`;
	const chased = `url(#${id}-chased)`;
	const pulse = $derived(court.croakus);
	const casting = $derived(pulse.pose === 'cast' || pulse.pose === 'point' && court.threadMs > 0);
	const struck = $derived(pulse.pose === 'match' && court.matchCells.length > 0);
	const emphasis = $derived(Math.min(.75, .28 + court.chainDepth * .105));
</script>

<svg viewBox="-200 -200 400 400" aria-hidden="true" focusable="false" fill="none"
	class:bonus class:turbo class:eclipse={bonus && court.stage === 3} class:ascending={Boolean(court.banner)}>
	<defs>
		<clipPath id="{id}-well"><circle r="195" /></clipPath>
		<linearGradient id="{id}-brass" x1=".15" y1="0" x2=".85" y2="1">
			<stop stop-color="#57331e"/><stop offset=".13" stop-color="#f3d28a"/>
			<stop offset=".29" stop-color="#94612f"/><stop offset=".48" stop-color="#d5a451"/>
			<stop offset=".62" stop-color="#704324"/><stop offset=".84" stop-color="#ebba69"/>
			<stop offset="1" stop-color="#482a1c"/>
		</linearGradient>
		<linearGradient id="{id}-chased" x1="0" y1="0" x2=".18" y2="1">
			<stop stop-color="#f2c67b"/><stop offset=".38" stop-color="#9b6c39"/>
			<stop offset=".72" stop-color="#f4ce8d"/><stop offset="1" stop-color="#84552a"/>
		</linearGradient>
		<radialGradient id="{id}-glass">
			<stop offset=".28" stop-color="#0a0d12" stop-opacity=".96"/>
			<stop offset=".68" stop-color="var(--lake)" stop-opacity=".63"/>
			<stop offset=".81" stop-color="var(--stone)" stop-opacity=".24"/>
			<stop offset=".9" stop-color="#0c1115" stop-opacity=".9"/>
		</radialGradient>
		<radialGradient id="{id}-cut" cx=".32" cy=".2" r=".85">
			<stop stop-color="var(--flash)"/><stop offset=".32" stop-color="var(--stone)"/>
			<stop offset=".74" stop-color="var(--lake)"/><stop offset="1" stop-color="var(--stone)"/>
		</radialGradient>
		<g id="{id}-lancet" stroke-linejoin="round">
			<path d="M-32 -161Q-9 -159 0 -134Q9 -159 32 -161C22 -156 14 -146 15 -134Q4 -131 0 -117Q-4 -131 -15 -134C-14 -146 -22 -156 -32 -161Z" fill="var(--lake)" fill-opacity=".78" stroke={chased} stroke-width="1.45"/>
			<path d="M0 -134C-6 -140 -10 -151 0 -162C10 -151 6 -140 0 -134ZM-10 -147C-27 -164 -35 -145 -22 -141Q-30 -152 -10 -147ZM10 -147C27 -164 35 -145 22 -141Q30 -152 10 -147Z" fill={chased}/>
			<path d="M0 -156V-142M-6 -135Q0 -133 6 -135" stroke="#492e22" stroke-width="1.5"/>
			<path d="M-30 -157C-59 -131 -43 -100 0 -101C43 -100 59 -131 30 -157" stroke={brass} stroke-width="1.25" opacity=".74"/>
			<path d="M0 -128L3 -123 0 -117 -3 -123Z" fill="var(--stone)" stroke={chased}/>
		</g>
		<g id="{id}-mount" stroke-linejoin="round">
			<path d="M-29 -183Q-16 -180 -11 -186Q0 -196 11 -186Q16 -180 29 -183Q18 -178 13 -171Q5 -158 0 -154Q-5 -158 -13 -171Q-18 -178 -29 -183Z" stroke="#211610" stroke-width="2.5" fill={brass}/>
			<path d="M-24 -182Q-12 -178 0 -189Q12 -178 24 -182M-14 -175L0 -156 14 -175" stroke="#f3d28a" stroke-width="1.1"/>
			<path d="M0 -189Q22 -178 0 -158Q-22 -178 0 -189Z" fill="#281916" stroke={chased} stroke-width="2"/>
			<path d="M0 -186Q16 -177 0 -162Q-16 -177 0 -186Z" fill="url(#{id}-cut)"/>
			<path d="M0 -185L-6 -177 -1 -180 6 -176Z M-6 -176L0 -164 -2 -173Z" fill="var(--flash)" opacity=".68"/>
			<ellipse cx="-2.5" cy="-180" rx="1.6" ry="1.1" fill="#fff0b9"/>
		</g>
	</defs>
	<circle r="196" stroke="#26180f" stroke-width="8" fill="url(#{id}-glass)"/>
	<circle r="196.25" stroke={brass} stroke-width="5.5"/>
	<circle r="198.3" stroke="#f4d08a" stroke-width=".8" opacity=".7"/>
	<g clip-path="url(#{id}-well)">
		<circle r="192.5" stroke="#321f18" stroke-width="2"/>
		<circle r="190" stroke={brass} stroke-width="2.4"/>
		<circle r="180" stroke="var(--lake)" stroke-width="16" opacity=".64"/>
		<g class="dial" stroke={brass}>
			<circle r="185" stroke-width="4" pathLength="144" stroke-dasharray=".135 .865"/>
			<circle r="182" stroke-width="10" pathLength="24" stroke-dasharray=".035 .965"/>
			{#each Array(12) as _, i}
				<path transform={`rotate(${15 + i * 30})`} d="M0 -184Q1 -179 5 -178Q1 -177 0 -172Q-1 -177 -5 -178Q-1 -179 0 -184Z" fill="#d7ae6e" stroke="none"/>
			{/each}
		</g>
		<circle r="170" stroke="#331f16" stroke-width="6"/>
		<circle r="170.6" stroke={brass} stroke-width="3.4"/>
		<circle r="166" stroke={brass} stroke-width="1"/>
		<g opacity=".85">
			{#each Array(16) as _, i}
				<use href="#{id}-lancet" transform={`rotate(${i * 22.5})`}/>
			{/each}
		</g>
		<g class="nocturne" stroke={chased}>
			<circle r="111" stroke-width="4" pathLength="144" stroke-dasharray=".21 .79"/>
			<circle r="106" stroke-width="1.2"/>
			{#each Array(8) as _, i}
				<path transform={`rotate(${i * 45})`} d="M-13 -105Q0 -105 0 -89Q0 -105 13 -105Z" fill={brass}/>
			{/each}
		</g>
		{#each Array(4) as _, i}
			<g transform={`rotate(${i * 90})`}>
				<use href="#{id}-mount"/>
				<ellipse class="spark" cy="-176" rx="6" ry="8" fill="var(--flash)"/>
			</g>
		{/each}
		<path class="glint" d="M-173 -86A193 193 0 0 1 -109 -159" stroke="#fff0b9" stroke-width="1.6" stroke-linecap="round"/>
		{#key pulse.key}
			{#if casting || pulse.pose === 'stage' && court.banner}
				<g class="charge" stroke="var(--flash)">
					<circle class="current" r="166" pathLength="100" stroke-dasharray="21 79" stroke-width="2.6" transform="rotate(-90)"/>
					{#each Array(4) as _, i}
						<ellipse class="kindle" transform={`rotate(${i * 90})`} cy="-176" rx="6" ry="8" fill="var(--flash)" style:animation-delay={`${i * (turbo ? 36 : 72)}ms`}/>
					{/each}
				</g>
			{:else if struck}
				<g transform={`rotate(${(pulse.target ?? 0) * 38})`} opacity={emphasis}>
					<path class="echo" d="M155 -59A166 166 0 0 1 155 59" stroke="var(--flash)" stroke-width="3" stroke-linecap="round"/>
				</g>
			{/if}
		{/key}
	</g>
</svg>

<style>
	svg { display: block; width: 100%; height: 100%; --lake: #10332b; --stone: #27a879; --flash: #72e1b1; --beat: 420ms; }
	.bonus { --lake: #352140; --stone: #9764cb; --flash: #dfb7ff; }
	.eclipse { --lake: #411c28; --stone: #ae4761; --flash: #ebae61; }
	.ascending { --stone: #db8f3e; --flash: #ffe09a; }
	.turbo { --beat: 210ms; }
	.spark, .nocturne, .glint, .charge, .echo { opacity: 0; }
	.bonus .nocturne { opacity: .53; }
	@media (prefers-reduced-motion: no-preference) {
		.dial, .nocturne { transform-box: fill-box; transform-origin: 50% 50%; }
		.dial { animation: turn 144s linear infinite; }
		.bonus .nocturne { animation: turn 108s linear reverse infinite; }
		.spark { animation: breathe 6.8s ease-in-out infinite; }
		.glint { animation: glimmer 13s ease-in-out infinite; }
		.charge, .echo { animation: kindle var(--beat) ease-out; }
		.current { animation: travel var(--beat) linear; }
		.kindle { opacity: 0; animation: kindle calc(var(--beat) * .45) ease-out; }
		stop { transition: stop-color .35s ease; }
		.dial { will-change: transform; }
		.nocturne { transition: opacity .35s ease; }
	}
	@keyframes turn { to { transform: rotate(1turn); } }
	@keyframes travel { from { stroke-dashoffset: 21; } to { stroke-dashoffset: -79; } }
	@keyframes kindle { 0%, 100% { opacity: 0; } 28% { opacity: .85; } }
	@keyframes breathe { 0%, 100% { opacity: 0; } 50% { opacity: .2; } }
	@keyframes glimmer {
		0%, 87% { opacity: 0; stroke-dasharray: 1 106; stroke-dashoffset: 0; }
		93% { opacity: .64; stroke-dasharray: 37 106; }
		100% { opacity: 0; stroke-dasharray: 1 106; stroke-dashoffset: -88; }
	}
</style>
