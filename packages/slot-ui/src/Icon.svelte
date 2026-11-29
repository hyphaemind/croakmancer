<script lang="ts">
	type Name = 'menu' | 'info' | 'sound' | 'mute' | 'turbo' | 'auto' | 'plus' | 'minus' | 'close' | 'fullscreen' | 'play' | 'stop';
	const { name }: { name: Name } = $props();
</script>

<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
	{#if name === 'menu'}<path d="M4 7h16M4 12h16M4 17h16" />
	{:else if name === 'info'}<circle cx="12" cy="12" r="9" /><path d="M12 11v6M12 7.5v.01" />
	{:else if name === 'sound'}<path d="M5 9h4l5-4v14l-5-4H5z" /><path d="M17 9a4 4 0 0 1 0 6M19.5 6.5a8 8 0 0 1 0 11" />
	{:else if name === 'mute'}<path d="M5 9h4l5-4v14l-5-4H5z" /><path d="M17 9l5 6M22 9l-5 6" />
	{:else if name === 'turbo'}<path d="M13 2 4 14h7l-1 8 9-12h-7z" />
	{:else if name === 'auto'}<path d="M20 12a8 8 0 1 1-2.3-5.6M20 4v5h-5" />
	{:else if name === 'plus'}<path d="M12 5v14M5 12h14" />
	{:else if name === 'minus'}<path d="M5 12h14" />
	{:else if name === 'close'}<path d="M6 6l12 12M18 6 6 18" />
	{:else if name === 'fullscreen'}<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" />
	{:else if name === 'play'}<path d="M8 5v14l11-7z" fill="currentColor" />
	{:else if name === 'stop'}<rect x="7" y="7" width="10" height="10" rx="1.5" fill="currentColor" />
	{/if}
</svg>
