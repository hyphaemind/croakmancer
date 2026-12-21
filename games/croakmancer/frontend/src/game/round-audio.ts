import type { BaseBookEvent } from 'studio-slot-core';

/** Core UI, base-loop and cascade cues warmed at startup (preserve leading cue order for smoke checks). */
export const STARTUP_AUDIO = [
	'music_base', 'page_turn', 'cast_rune', 'seal_wood', 'seal_ivory', 'match_glass',
	'button', 'spin_start', 'reel_stop', 'reel_stop_scatter', 'hexbook_drop',
	'counter_tick', 'round_result', 'win_small', 'win_medium', 'win_nice',
	'cell_sparkle', 'anticipation', 'tease_miss', 'hexbook_tease',
	'hexbook_drop_1', 'hexbook_drop_2', 'hexbook_drop_3',
] as const;

export const FINISH_CUES = [
	'win_big', 'bigwin_tick', 'tier_big', 'tier_mega', 'tier_epic',
	'tier_croakmancer', 'tier_max', 'royal_max_impact', 'bigwin_landing',
] as const;

export const BIGWIN_BEDS = [
	'music_bigwin_big', 'music_bigwin_mega', 'music_bigwin_epic',
	'music_bigwin_croakmancer', 'music_bigwin_max',
] as const;

const BIGWIN_FLOOR_HUNDREDTHS = 1000;

function hasBigWinAmount(events: readonly BaseBookEvent[]) {
	return events.some((event) => {
		if (event.type !== 'setWin' && event.type !== 'setTotalWin' && event.type !== 'finalWin') return false;
		const amount = (event as { amount?: unknown }).amount;
		return typeof amount === 'number' && amount >= BIGWIN_FLOOR_HUNDREDTHS;
	});
}

function stageTheme(event: BaseBookEvent) {
	return 'stage' in event && typeof event.stage === 'number' && event.stage > 0
		? `music_stage${event.stage}`
		: 'music_free';
}

/** Round-specific lazy audio bank: warms Royal Sneeze, all reachable Hex Hour stage layers, and Big Win beds. */
export function roundAudio(events: readonly BaseBookEvent[]): readonly string[] {
	const tail = hasBigWinAmount(events) ? [...FINISH_CUES, ...BIGWIN_BEDS] : FINISH_CUES;
	const entry = events.find((event) => event.type === 'hexHourStart');
	if (!entry) {
		return events.some((e) => e.type === 'spellCast')
			? ['croak_royal', 'spell_transmute', 'spell_fire', 'prism_turn', 'cinder_draw', 'cinder_crack', ...tail]
			: tail;
	}
	const themes = [...new Set([entry, ...events.filter((e) => e.type === 'stageUp')].map(stageTheme))];
	return [
		'hexhour_intro', 'seal_drive', 'seal_contact', 'seal_release',
		...themes,
		'freespins_intro', 'seal_pin', 'wheel_tick', 'wheel_stop', 'spell_good', 'spell_dud', 'storm_reed',
		'toad_land', 'toad_hop', 'plate_fly', 'plate_land', 'plate_ring', 'multiply_hit', 'hoard_add',
		'vault_key', 'vault_contact', 'candle_light', 'stage_up', 'spell_fire', 'spell_transmute',
		'prism_turn', 'cinder_draw', 'cinder_crack',
		...tail,
	];
}
