<script lang="ts">
	// A shared 24-unit engraving grid keeps the small tools legible on the stacked dock.
	const outlines = {
		menu: 'M3 5h12m4 0h2M3 12h2m4 0h12M3 19h12m4 0h2 M17 3l2 2-2 2-2-2z M7 10l2 2-2 2-2-2z M17 17l2 2-2 2-2-2z',
		book: 'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14M5 9l4 1m-4 3 4 1m6-4 4-1m-4 5 4-1',
		crown: 'M2 6l5 4 5-7 5 7 5-4-3 11H5z M6 21h12 M12 10l1.5 2-1.5 2-1.5-2z',
		sound: 'M3 9h4l5-5v16l-5-5H3z M16 9q3 3 0 6 M19 5q6 7 0 14',
		mute: 'M3 9h4l5-5v16l-5-5H3z M16 9l6 6m0-6-6 6',
		music: 'M9 17V6l11-3v11 M9 10l11-3 M9 17a3 2.5 0 1 1-6 0 3 2.5 0 1 1 6 0 M20 14a3 2.5 0 1 1-6 0 3 2.5 0 1 1 6 0',
		magic: 'M10 3Q9 12 2 13q7 1 8 9 1-8 8-9-7-1-8-10z M19 2v6m-3-3h6 M19 18v4m-2-2h4',
		auto: 'M3 11a9 9 0 0 1 16-5l2 2m0-5v5h-5 M21 13a9 9 0 0 1-16 5l-2-2m0 5v-5h5 M10 9l5 3-5 3z',
		turbo: 'M14 2 4 14h7l-1 8 10-13h-7z',
		stop: 'M6 6h12v12H6z',
		screen: 'M3 9V4h6m6 0h6v5m0 6v5h-6m-6 0H3v-5',
	};
	const { name }: { name: keyof typeof outlines } = $props();
</script>

<svg viewBox="0 0 24 24" fill={name === 'stop' ? 'currentColor' : 'none'} stroke="currentColor" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.8" aria-hidden="true" focusable="false">
	<path d={outlines[name]} />
</svg>
