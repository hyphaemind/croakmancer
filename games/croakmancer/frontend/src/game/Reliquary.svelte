<script lang="ts">
	const id = $props.id();
	const gold = `url(#${id}-rim)`;
</script>

<!-- Cast brass around a crown with the two raised eyes of the king. -->
<svg viewBox="0 0 80 80" aria-hidden="true" width="100%" height="100%">
	<defs>
		<linearGradient id="{id}-rim" x2=".28" y2="1">
			<stop stop-color="#fff3ad" /><stop offset=".28" stop-color="#e3a13b" />
			<stop offset=".44" stop-color="#fff2a7" /><stop offset=".68" stop-color="#a65e1c" />
			<stop offset=".85" stop-color="#ffc756" /><stop offset="1" stop-color="#663512" />
		</linearGradient>
		<radialGradient id="{id}-enamel" cx=".4" cy=".38" r=".59">
			<stop stop-color="#1dab7a" /><stop offset=".62" stop-color="#095244" /><stop offset="1" stop-color="#090e18" />
		</radialGradient>
	</defs>
	<circle cx="40" cy="41" r="38" fill="#271305" stroke="#96571c" />
	<circle cx="40" cy="39" r="36" fill={gold} stroke="#e2b059" />
	<circle cx="40" cy="39" r="32" fill="#391c0e" />
	<circle cx="40" cy="39" r="30" fill="url(#{id}-enamel)" stroke={gold} stroke-width="2" />
	<circle cx="40" cy="39" r="26" fill="none" stroke="#f8ce69" stroke-dasharray="1 4.1" stroke-width="2.6" />
	<g stroke="#552a0c" stroke-linejoin="round" stroke-width="2" fill={gold}>
		<path d="M16 29 32 36 40 15 48 36 64 29 54 51 Q40 45 26 51Z" />
		<path d="M24 51Q40 44 56 51L55 57Q40 51 25 57Z" />
		<circle cx="27" cy="28" r="6"/><circle cx="53" cy="28" r="6"/>
		<path d="M40 35 48 48 40 61 32 48Z" />
	</g>
	<path d="M40 40 45 48 40 56 35 48Z" fill="#072e29" />
	<path d="M40 40 45 48 35 48Z" fill="#91ffe1" />
	<path d="M35 48H40V56Z" fill="#22b78a" />
	<path d="M27 24 Q32 28 27 32 Q22 28 27 24 M53 24 Q58 28 53 32 Q48 28 53 24" fill="#241709" />
	<path d="M12 10 14 16 20 18 14 20 12 26 10 20 4 18 10 16Z" fill="#fff7c5"/>
</svg>
