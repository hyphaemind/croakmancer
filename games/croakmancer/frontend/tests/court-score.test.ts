import { expect, it } from 'vitest';
import { courtScore, matchRate, plateRate, prelude } from '../src/game/court-score';
import { config } from '../src/game/config';

it.each(Object.entries(courtScore))('ships %s as a short, bounded, click-free mono sample on the effects bus', (name, cue) => {
	expect(config.sounds[name]).toEqual(cue);
	expect(cue.channel).toBe('sfx');
	const data = Uint8Array.from(atob(cue.src[0].split(',')[1]), c => c.charCodeAt(0));
	const view = new DataView(data.buffer);
	expect(new TextDecoder().decode(data.slice(0, 4))).toBe('RIFF');
	expect(view.getUint32(4, true)).toBe(data.length - 8);
	expect(view.getUint16(22, true)).toBe(1);
	expect(view.getUint32(24, true)).toBe(24000);
	expect(view.getUint32(40, true)).toBe(data.length - 44);
	const samples = new Int16Array(data.buffer, 44);
	expect(samples[0]).toBe(0);
	expect(samples.at(-1)).toBe(0);
	const peak = Math.max(...samples.map(Math.abs));
	expect(peak).toBeGreaterThan(4000);
	expect(peak * cue.volume).toBeLessThan(12000);
	expect(samples.length).toBeLessThan(24000 * .4);
});

it('answers the wheel with a second, softer reed pulse for Toad Storm', () => {
	const bytes = Uint8Array.from(atob(courtScore.storm_reed.src[0].split(',')[1]), c => c.charCodeAt(0));
	const samples = new Int16Array(bytes.buffer, 44);
	const peak = (start: number, end: number) => Math.max(...Array.from(samples.slice(start * 24, end * 24), Math.abs));
	const answer = peak(120, 160);
	expect(answer).toBeGreaterThan(peak(85, 105) * 2);
	expect(answer).toBeLessThan(peak(0, 40));
});

it('does not double-strike a shared public chime on Transmute', () => {
	expect(prelude('transmute', 'bell.webm', 'bell.webm')).toBe(false);
	expect(prelude('transmute', 'bell.webm', 'wave.webm')).toBe(true);
	expect(prelude('fireball', 'bell.webm', 'bell.webm')).toBe(true);
	expect(prelude('dud', 'bell.webm', 'wave.webm')).toBe(false);
});

it('voices the landing by the recorded plate, with bounded pitch', () => {
	expect(plateRate(1)).toBe(1);
	expect(plateRate(2)).toBeLessThan(plateRate(5));
	expect(plateRate(999)).toBeLessThan(1.2);
});

it('starts each reveal on D and caps long chains at the octave', () => {
	expect(matchRate(1)).toBe(1);
	expect(matchRate(2)).toBeCloseTo(1.1892);
	expect(matchRate(6)).toBe(2);
	expect(matchRate(64)).toBe(2);
});
