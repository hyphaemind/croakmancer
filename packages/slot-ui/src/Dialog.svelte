<script lang="ts">
	import type { Snippet } from 'svelte';
	import Icon from './Icon.svelte';
	type Props = { title: string; open: boolean; onclose?: () => void; closeLabel?: string; children: Snippet; headerActions?: Snippet; footer?: Snippet; wide?: boolean };
	const { title, open, onclose, closeLabel = 'Close', children, headerActions, footer, wide = false }: Props = $props();
	function modal(node: HTMLDialogElement) {
		const opener = document.activeElement;
		// Pointer dismissal is only for the backdrop; Escape and Close work from the keyboard.
		const backdropClick = (event: MouseEvent) => {
			if (event.target !== node) return;
			const { left, top, right, bottom } = node.getBoundingClientRect();
			if (event.clientX < left || event.clientX > right || event.clientY < top || event.clientY > bottom) onclose?.();
		};
		node.addEventListener('click', backdropClick);
		node.showModal();
		return { destroy() {
			node.removeEventListener('click', backdropClick);
			node.close();
			if (opener instanceof HTMLElement && opener.isConnected) opener.focus({ preventScroll: true });
		} };
	}
	function dismiss(event: Event) {
		event.preventDefault();
		onclose?.();
	}
</script>

{#if open}
	<dialog class="dialog" class:wide aria-label={title} use:modal oncancel={dismiss}>
			<header>
				<h2>{title}</h2>
				{#if headerActions}{@render headerActions()}{/if}
				{#if onclose}
					<button class="close" aria-label={closeLabel} onclick={onclose}><Icon name="close" /></button>
				{/if}
			</header>
			<div class="body">{@render children()}</div>
			{#if footer}<footer>{@render footer()}</footer>{/if}
	</dialog>
{/if}

<style>
	.dialog::backdrop {
		background: rgba(0, 0, 0, 0.6);
		backdrop-filter: blur(4px);
	}
	.dialog {
		box-sizing: border-box;
		width: min(440px, calc(100% - 24px));
		max-height: calc(100% - 24px);
		padding: 0;
		flex-direction: column;
		background: linear-gradient(180deg, #1a1612, var(--ui-bg-solid));
		border: 1px solid var(--ui-border);
		border-radius: var(--ui-radius-lg);
		box-shadow: var(--ui-shadow);
		color: var(--ui-text);
		overflow: hidden;
	}
	.dialog[open] { display: flex; }
	.dialog.wide {
		width: min(860px, calc(100% - 24px));
	}
	header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 14px 18px;
		border-bottom: 1px solid var(--ui-border);
	}
	h2 {
		margin: 0;
		font-family: var(--ui-font-display);
		font-size: 18px;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		color: var(--ui-accent);
	}
	.close {
		width: 36px;
		height: 36px;
		border-radius: 50%;
		border: 1px solid var(--ui-border);
		background: var(--ui-surface);
		display: grid;
		place-items: center;
	}
	.close :global(svg) {
		width: 18px;
	}
	.body {
		padding: 16px 18px;
		overflow: auto;
		line-height: 1.5;
	}
	footer {
		display: flex;
		gap: 10px;
		justify-content: flex-end;
		padding: 12px 18px;
		border-top: 1px solid var(--ui-border);
	}
	footer :global(button) {
		min-width: 120px;
		padding: 10px 16px;
		border-radius: var(--ui-radius);
		border: 1px solid var(--ui-border);
		background: var(--ui-surface);
		font-weight: 700;
		letter-spacing: 0.04em;
	}
	footer :global(button.primary) {
		background: linear-gradient(180deg, var(--ui-accent), var(--ui-accent-2));
		color: var(--ui-accent-text);
		border: none;
	}
</style>
