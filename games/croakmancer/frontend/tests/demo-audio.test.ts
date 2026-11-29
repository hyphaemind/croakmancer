import { describe, expect, it } from 'vitest';
import { config } from '../src/game/config';

const cues = {
	button: 'ui', spin_start: 'reels', reel_stop: 'reels', reel_stop_scatter: 'reels',
	tease_miss: 'near miss', wheel_tick: 'wheel', wheel_stop: 'wheel',
	spell_good: 'spell', spell_dud: 'spell', spell_fire: 'spell', spell_transmute: 'spell',
	toad_land: 'toad', toad_hop: 'toad', croak_royal: 'toad',
	plate_fly: 'multiplier', plate_land: 'multiplier', multiply_hit: 'multiplier',
	hoard_add: 'hoard', candle_light: 'candles', cell_sparkle: 'paying cells', win_big: 'win',
	seal_drive: 'takeover', seal_contact: 'takeover', seal_release: 'takeover', hexhour_intro: 'takeover',
	bigwin_tick: 'roll-up', royal_max_impact: 'max win',
};

describe('public demo audio', () => {
	it.each(Object.entries(cues))('keeps the %s cue audible without private audio (%s)', (name) => {
		const cue = config.sounds[name];
		expect(cue?.src).toEqual([expect.stringMatching(/\.ogg$/), expect.stringMatching(/\.m4a$/)]);
		expect(cue?.volume).toBeGreaterThan(0);
	});
});
