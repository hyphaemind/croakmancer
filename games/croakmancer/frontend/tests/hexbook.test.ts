import { createManualClock } from 'studio-slot-animation';
import type { PresenterContext } from 'studio-slot-game';
import { describe, expect, it } from 'vitest';
import { GAME } from '../src/generated/game';
import { hexbookEntry, playHexbook, type HexbookView } from '../src/game/hexbook';

async function run({ reduced = false, turbo = false, skip = false, skipReveal = false, exit = false, variant = 'natural' as HexbookView['variant'] } = {}) {
	const clock = createManualClock();
	clock.speed = turbo ? 2.2 : 1;
	const phases: string[] = [];
	const order: string[] = [];
	const frame: { value: HexbookView | null } = { value: null };
	let action: (() => void) | undefined;
	let now = 0, finished = false, unlock = -1, intro = -1, swaps = 0, revealProgress = -1;
	const ctx = { clock, turbo, sound: {
		rate: 1,
		play: (name: string) => { order.push(name); return { stop: () => order.push(`stop:${name}`) }; },
		duckMusic: () => order.push('duck'),
		unduckMusic: () => order.push('unduck'),
		stopMusic: () => order.push('cut'),
	} } as unknown as PresenterContext;
	const task = playHexbook(ctx, { reduced, variant, sources: [], label: '', title: 'Hex Hour', spins: '12', rule: '', skipLabel: 'Skip', continueLabel: 'Enter', exit: exit ? { stats: [], earned: false } : undefined }, (next, nextAction) => {
		const phase = next?.phase ?? 'closed';
		if (phase !== phases.at(-1)) { phases.push(phase); order.push(phase); }
		if (next?.canSkip && unlock < 0) unlock = now;
		if (next?.phase === 'reveal') revealProgress = next.p;
		frame.value = next;
		action = nextAction;
	}, async () => {
		expect(frame.value?.phase).toBe('covered');
		swaps++;
		order.push('swap');
	}, () => { order.push('arrival'); }).then(() => { finished = true; });
	let skipped = false, revealAtSkip = -1;
	for (; !finished && now < 9000; now += 10) {
		clock.advance(10);
		for (let i = 0; i < 6; i++) await Promise.resolve();
		if (skip && !skipped && frame.value?.canSkip) { skipped = true; action?.(); }
		if (skipReveal && !skipped && frame.value?.phase === 'reveal' && frame.value.canSkip && revealProgress > .1) {
			skipped = true;
			revealAtSkip = now;
			action?.();
		}
		if (frame.value?.phase === 'intro' && intro < 0) { intro = now; action?.(); }
	}
	expect(finished).toBe(true);
	await task;
	expect(clock.pending).toBe(0);
	return { phases, order, unlock, intro, swaps, revealAtSkip, revealProgress };
}

describe('Hexbook takeover', () => {
	it('distinguishes natural strength, ante and every bought opening', () => {
		const { betModes } = GAME;
		expect(hexbookEntry(betModes, betModes.base.cost, 4)).toBe('natural');
		expect(hexbookEntry(betModes, betModes.ante.cost, 5)).toBe('strong');
		for (const buy of ['bribe', 'backfire', 'decree', 'toadpocalypse'] as const) expect(hexbookEntry(betModes, betModes[buy].cost, 6)).toBe(buy);
	});
	it('changes scene once under full cover before the reveal and arrival cue', async () => {
		const { phases, order, swaps } = await run({ variant: 'strong' });
		expect(phases).toEqual(['bind', 'open', 'swallow', 'covered', 'reveal', 'intro', 'closed']);
		expect(swaps).toBe(1);
		expect(order).toEqual(['duck', 'hexbook_tease', 'bind', 'seal_drive', 'open', 'duck', 'stop:seal_drive', 'swallow', 'seal_contact', 'covered', 'cut', 'swap', 'reveal', 'unduck', 'seal_release', 'arrival', 'intro', 'unduck', 'closed']);
	});
	it('keeps the skip delay in real time and drops unplayed beats', async () => {
		const normal = await run();
		const turbo = await run({ turbo: true });
		const skipped = await run({ skip: true });
		expect(turbo.intro).toBeLessThan(normal.intro * .51);
		expect(turbo.unlock).toBeGreaterThanOrEqual(390);
		expect(skipped.unlock).toBeGreaterThanOrEqual(390);
		expect(skipped.intro).toBeLessThan(800);
		expect(skipped.swaps).toBe(1);
		expect(skipped.order.filter(cue => cue === 'stop:seal_drive')).toHaveLength(1);
		expect(skipped.order).not.toContain('seal_contact');
		expect(skipped.order).not.toContain('seal_release');
		expect(turbo.order).not.toContain('seal_drive');
		expect(turbo.order).toContain('seal_contact');
	});
	it('resolves the exit card before one covered switch back to the hall', async () => {
		const { phases, order, swaps } = await run({ exit: true, variant: 'toadpocalypse' });
		expect(phases).toEqual(['intro', 'bind', 'open', 'swallow', 'covered', 'reveal', 'closed']);
		expect(order.indexOf('arrival')).toBeGreaterThan(order.indexOf('swap'));
		expect(order).not.toContain('hexbook_tease');
		expect(swaps).toBe(1);
	});
	it('uses the short shaped wipe with no book or impact cues for reduced motion', async () => {
		const { phases, order, intro, unlock } = await run({ reduced: true });
		expect(phases).toEqual(['swallow', 'covered', 'reveal', 'intro', 'closed']);
		expect(order).not.toContain('seal_drive');
		expect(order).not.toContain('seal_contact');
		expect(order).not.toContain('seal_release');
		expect(order).toContain('arrival');
		expect(intro).toBeLessThan(500);
		expect(unlock).toBe(-1);
	});
	it('scores a bought start as a gate, not a natural scatter find', async () => {
		const { order } = await run({ variant: 'toadpocalypse' });
		expect(order).toContain('seal_contact');
		expect(order).not.toContain('hexbook_tease');
	});
	it('finishes opening the gate when skipping mid-reveal instead of cutting it off', async () => {
		const { revealAtSkip, revealProgress, intro, swaps, order } = await run({ skipReveal: true });
		expect(revealAtSkip).toBeGreaterThan(0);
		expect(revealProgress).toBe(1);
		expect(intro - revealAtSkip).toBeGreaterThan(20);
		expect(intro - revealAtSkip).toBeLessThan(230);
		expect(swaps).toBe(1);
		expect(order.filter((cue) => cue === 'arrival')).toHaveLength(1);
	});
});
