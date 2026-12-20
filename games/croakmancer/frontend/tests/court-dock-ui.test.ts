import { describe, expect, it } from 'vitest';
import { createRawSnippet } from 'svelte';
import { render } from 'svelte/server';
import { createI18n, formatMoney } from 'studio-slot-core';
import { buildInfo, type SlotController } from 'studio-slot-game';
import { InfoPanel } from 'studio-slot-ui';
import { config } from '../src/game/config';
import CourtDock from '../src/game/CourtDock.svelte';
import { courtLayout } from '../src/game/presentation';
import { messages, social } from '../src/i18n';

const i18n = createI18n({ messages, social }, 'en', false);
const money = (amount: number) => formatMoney(amount, 'USD');

function dockHtml(demo: boolean, hasWin = true) {
	const controller = {
		config,
		i18n,
		betLevels: [100_000, 1_000_000, 5_000_000],
		money,
		view: { scene: 'base', freeSpins: null },
		ui: { layout: courtLayout({ width: 1440, height: 900 }), autoplayRemaining: 0, reelsMoving: false, muted: false, turbo: false },
		session: { balance: { amount: 1_000_000_000, currency: 'USD' }, betLevelIndex: 1, jurisdiction: {} },
		sound: { play: () => {} },
		stepBet: () => {},
		toggleSound: () => {},
		toggleTurbo: () => {},
	} as unknown as SlotController;
	return render(CourtDock, {
		props: {
			controller,
			demo,
			castAmount: '$1.00',
			payout: hasWin ? '$3.40' : '$0.00',
			hasWin,
			running: false,
			payoutHighlighted: hasWin,
			ante: false,
			feature: true,
			petition: true,
			blocked: false,
			onspin: () => {},
			onamount: () => {},
			onmenu: () => {},
			onbonus: () => {},
			onauto: () => {},
			onpetition: () => {},
		},
	}).body;
}

describe('CourtDock and InfoPanel headerActions', () => {
	it('renders Credits in demo mode and Balance in RGS mode with conditional Win and Petition', () => {
		const idleDemo = dockHtml(true, false);
		expect(idleDemo).toContain('>Credits<');
		expect(idleDemo).toContain('>Cast amount<');
		expect(idleDemo).not.toContain('>Win<');
		expect(idleDemo).not.toContain('Last payout');
		expect(idleDemo).not.toContain('Stake');
		expect(idleDemo).not.toContain('Net');
		expect(idleDemo).toContain('Petition');

		const winDemo = dockHtml(true, true);
		expect(winDemo).toContain('>Credits<');
		expect(winDemo).toContain('>Win<');
		expect(winDemo).toContain('$3.40');
		expect(winDemo).toContain('>Cast amount<');

		const rgs = dockHtml(false, true);
		expect(rgs).toContain('>Balance<');
		expect(rgs).not.toContain('>Credits<');
		expect(rgs).toContain('>Win<');
		expect(rgs).toContain('$3.40');
		expect(rgs).toContain('>Cast amount<');
		expect(rgs).toContain('Petition');
	});

	it('renders headerActions declaratively inside InfoPanel dialog header', () => {
		const content = buildInfo(config, i18n.t, money, 1_000_000, (mode) => config.game.betModes[mode]?.cost ?? 1);
		const headerActions = createRawSnippet(() => ({
			render: () => '<button type="button" class="croak-help">How to play</button>',
		}));
		const html = render(InfoPanel, {
			props: { open: true, content, onclose: () => {}, headerActions },
		}).body;
		expect(html).toContain('class="croak-help"');
		expect(html).toMatch(/<header[^>]*>.*class="croak-help".*class="close\b.*<\/header>/s);
	});
});
