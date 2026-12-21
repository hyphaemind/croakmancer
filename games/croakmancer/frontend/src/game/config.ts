/**
 * Presentation config for Croakmancer. Everything title-specific lives in this folder; shared behaviour
 * comes from the studio packages. Symbol art paths point to static/assets (listed in assets/manifest.yaml);
 * missing art renders as development placeholders that `studio package` refuses to ship.
 */
import type { SlotGameConfig } from 'studio-slot-game';
import { courtScore } from './court-score';
import { GAME } from '../generated/game';
import { messages, social } from '../i18n';
import { guards } from './events';
import { handlers } from './handlers';
import { courtArt } from './court-art';
import { asset, courtLayout, decorate, symbolIds } from './presentation';
import { rules } from './rules';
import { reducedMotion } from './court.svelte';

const src = (name: string) => ['ogg', 'm4a'].map((ext) => `assets/audio/${ext}/${name}.${ext}`);
const sfx = (name: string, volume: number) => ({ src: src(name), channel: 'sfx' as const, volume });
const music = (name: string, volume: number) => ({ src: src(name), channel: 'music' as const, loop: true, volume });
const symbols = Object.fromEntries(symbolIds.map((id) => [id, asset(`symbols/${id}.png`)]));
// Vendor cues are for local development and explicitly private demos only.
declare const __CROAK_DEV_AUDIO__: boolean;
declare const __CROAK_SEAL_MIX__: Record<'seal_drive' | 'seal_contact' | 'seal_release', string[]> | null;
const devAudio = __CROAK_DEV_AUDIO__;
const seal = (part: 'drive' | 'contact' | 'release', volume: number) => ({
	...sfx(`sfx_seal_${part}`, volume),
	...(__CROAK_SEAL_MIX__ ? { src: __CROAK_SEAL_MIX__[`seal_${part}`] } : {}),
});
const sting = (name: string, volume: number) => ({ src: src(name), channel: 'music' as const, volume });
/** ElevenLabs foley (Sound Effects) and music (Eleven Music): development and demo builds only. */
const vendorSounds = devAudio ? {
	button: sfx('ui_cast_press_v1', .5), spin_start: sfx('sfx_spin_windup_v1', .42),
	reel_stop: sfx('sfx_reel_stop_v1', .55), reel_stop_scatter: sfx('sfx_hexbook_land_1', .65),
	win_big: sfx('sfx_win_impact', .72),
	seal_drive: sfx('sfx_seal_drive_el', .64), seal_contact: sfx('sfx_seal_contact_el', .78), seal_release: sfx('sfx_seal_release_el', .5),
	hexbook_drop_1: sfx('sfx_hexbook_land_1', .48), hexbook_drop_2: sfx('sfx_hexbook_land_2', .50), hexbook_drop_3: sfx('sfx_hexbook_land_3', .53),
	// Hex Wheel, spells, toads, candles (art/audio/cues.json families).
	wheel_tick: sfx('sfx_count_tick_v2', .32), wheel_stop: sfx('sfx_reel_stop_v1', .5),
	spell_good: sfx('sfx_flash_shimmer', .5), spell_dud: sfx('sfx_tease_miss_deflate', .48),
	spell_fire: sfx('sfx_books_fly_whoosh', .5), spell_transmute: sfx('sfx_magic_shockwave', .45),
	toad_land: sfx('sfx_symbol_pop_v1', .5), toad_hop: sfx('croak_comic_v1', .42), croak_royal: sfx('croak_royal', .55),
	plate_fly: sfx('sfx_books_fly_whoosh', .35), plate_land: sfx('sfx_count_tick_v1', .4), multiply_hit: sfx('sfx_coin_shower_v1', .45),
	hoard_add: sfx('sfx_symbol_pop_v1', .45), candle_light: sfx('sfx_sparkle_burst_v1', .42),
	stage_up: sfx('sfx_magic_shockwave', .6),
	// Near miss: the three Hexbooks deflate in the silence beat.
	tease_miss: sfx('sfx_tease_miss_deflate', .58),
	// Nice win: sparkle on the winning cells.
	cell_sparkle: sfx('sfx_sparkle_burst_v2', .4),

	// Eleven Music beds replace the procedural loops; the Hex Hour layers share key and tempo and
	// crossfade by stage at the same bar position (handlers.ts playStageMusic).
	music_base: music('mus_base_loop_el', .5), music_free: music('mus_bonus_l0_el', .5),
	music_stage1: music('mus_bonus_l1_el', .5), music_stage2: music('mus_bonus_l2_el', .5), music_stage3: music('mus_bonus_l3_el', .5),
	hexhour_intro: sting('sting_hexhour_intro_el', .62), hexhour_outro: sting('sting_hexhour_outro_el', .62),

} : {};
const gold = 0xffe4a3, moss = 0x91dfc6, purple = 0xc9aaff;
// Leave breathing room around badges and keep long props large without stretching their art.
const symbolScale: Record<string, number> = { L1: .91, L2: .99, L3: .91, L4: 1.015, L5: .92, S: .96, T: .94 };
const display = { fontFamily: 'Cinzel Decorative', fontWeight: '700' as const, fill: gold, stroke: { color: 0x21180c, width: 6 } };
const marquee = {
	fontFamily: ['Barlow Condensed', 'Arial Narrow', 'sans-serif'], fontWeight: '900' as const, fill: gold,
	stroke: { color: 0x24120d, width: 9 },
	dropShadow: { color: 0x61360f, alpha: .95, blur: 1, distance: 8, angle: Math.PI / 2 },
};

export const config: SlotGameConfig = {
	game: GAME,
	layout: courtLayout,
	reduceMotion: reducedMotion,
	deferSpinUntilReveal: true,
	assets: {
		symbols,
		// Shared stage fallback uses the same plate as the title shell and intro.
		scenes: { base: { landscape: `assets/${courtArt('base', false)}`, portrait: `assets/${courtArt('base', true)}` } },
		particles: { spark: 'assets/vfx/particles/sparks.png', ember: 'assets/branding/G2_bigwin_particle_coin.png', glow: 'assets/vfx/particles/stars_glow_add.png', shard: 'assets/branding/G2_bigwin_particle_toad.png' },
		logo: 'assets/branding/royal-wordmark.webp',
		fonts: [
			{ family: 'Barlow Condensed', src: 'assets/fonts/BarlowCondensed-Black.woff2', weight: '900' },
			{ family: 'Cinzel Decorative', src: 'assets/fonts/CinzelDecorative-Bold.ttf', weight: '700' },
			{ family: 'Cinzel', src: 'assets/fonts/Cinzel.ttf', weight: '400 900' },
			{ family: 'Plus Jakarta Sans', src: 'assets/fonts/PlusJakartaSans.woff2', weight: '400 800' },
		],
	},
	symbolStyles: Object.fromEntries(symbolIds.map((id) => [id, {
		glow: id === 'S' ? purple : id === 'T' ? moss : 0xfff3df,
		special: ['S', 'T'].includes(id), scale: symbolScale[id] ?? .88,
		portraitContrast: /^H[1-4]$/.test(id) ? .14 : undefined,
	}])),
	cell: { width: 128, height: 128, gap: 0 },
	filler: ['L3', 'H4', 'L1', 'H2', 'L5', 'H5', 'H3', 'L4', 'L2', 'H1', 'S'],
	sounds: {
		// Procedural library: always shipped, and the fallback for every vendor cue below.
		button: sfx('sfx_court_clack', .26), spin_start: sfx('sfx_court_sweep', .39),
		reel_stop: sfx('sfx_court_clack', .35), reel_stop_scatter: sfx('sfx_hexbook_drop', .64),
		wheel_tick: sfx('sfx_tumble_tick', .24), wheel_stop: sfx('sfx_court_clack', .58),
		spell_good: sfx('sfx_court_chime', .42), spell_dud: sfx('sfx_court_fizzle', .54),
		spell_fire: sfx('sfx_court_impact', .60), spell_transmute: sfx('sfx_court_chime', .56),
		toad_land: sfx('sfx_court_clack', .32), toad_hop: sfx('sfx_court_croak', .46), croak_royal: sfx('sfx_court_croak', .62),
		plate_fly: sfx('sfx_court_sweep', .35), plate_land: sfx('sfx_tumble_tick', .42), multiply_hit: sfx('sfx_court_impact', .46),
		hoard_add: sfx('sfx_hexbook_drop', .30), candle_light: sfx('sfx_court_chime', .38), stage_up: sfx('sfx_court_impact', .57),
		tease_miss: sfx('sfx_court_fizzle', .54), cell_sparkle: sfx('sfx_court_chime', .34), win_big: sfx('sfx_court_impact', .65),
		seal_drive: seal('drive', .64), seal_contact: seal('contact', .78), seal_release: seal('release', .5),
		anticipation: sfx('sfx_tease_riser', .44), hexbook_tease: sfx('sfx_tease_riser', .42),
		counter_tick: sfx('sfx_tumble_tick', .5), round_result: sfx('sfx_win_neutral_soft', .56),
		hexbook_drop: sfx('sfx_hexbook_drop', .52), win_small: sfx('sting_win_resolve', .46),
		win_medium: sfx('sting_win_resolve', .65), win_nice: sfx('sting_win_resolve', .72), summary: sfx('sting_win_resolve', .6),
		freespins_intro: sfx('sting_hexhour_arrival', .73),
		hexhour_intro: sting('sting_seal_arrival', .82), hexhour_outro: sting('sting_win_resolve', .62),
		hexbook_drop_1: sfx('sfx_hexbook_drop', .48), hexbook_drop_2: sfx('sfx_hexbook_drop', .50), hexbook_drop_3: sfx('sfx_hexbook_drop', .53),
		music_base: music('mus_base_loop', .42), music_free: music('mus_bonus_l0', .44),
		music_stage1: music('mus_bonus_stage1', .44), music_stage2: music('mus_bonus_stage2', .44), music_stage3: music('mus_bonus_stage3', .44),
		// Win tier stingers stack on the build-up bed; each one tops the last.
		tier_big: sfx('sting_tier_bighex', .68), tier_mega: sfx('sting_tier_megahex', .73),
		tier_epic: sfx('sting_tier_epichex', .78), tier_croakmancer: sfx('sting_tier_croakmancer', .82),
		tier_max: sfx('sting_tier_croakmancer', .83), bigwin_tick: sfx('sfx_rollup_metal', .33), royal_max_impact: sfx('sfx_seal_contact', .67),
		// Big-win build-up bed: cumulative stems (mus_bigwin_l0..l3 summed per tier), escalating from a
		// string/timpani pulse (big) to the full tutti + choir + croak percussion (croakmancer).
		music_bigwin_big: music('mus_bigwin_stage0', .5), music_bigwin_mega: music('mus_bigwin_stage1', .5),
		music_bigwin_epic: music('mus_bigwin_stage2', .52), music_bigwin_croakmancer: music('mus_bigwin_stage3', .56),
		music_bigwin_max: music('mus_bigwin_stage3', .6),
		bigwin_landing: sfx('sting_bigwin_resolve', .7),
		...courtScore,
		...vendorSounds,
	},
	// Geometric tiers against the total bet (cosmetic only: they never affect awards). durationMs is each
	// tier's slice of one continuous roll-up; Max Win is reached only when the round pays the 10,000x cap.
	tiers: [
		{ id: 'big', minMultiplier: 10, labelKey: 'tierBig', durationMs: 2500, color: gold, raysTint: 0xffd9a0 },
		{ id: 'mega', minMultiplier: 25, labelKey: 'tierMega', durationMs: 1600, color: 0xf3f0ff, raysTint: 0xdfe8ff },
		{ id: 'epic', minMultiplier: 50, labelKey: 'tierEpic', durationMs: 1800, color: gold, raysTint: 0xfff0b0 },
		{ id: 'croakmancer', minMultiplier: 100, labelKey: 'tierCroakmancer', durationMs: 2000, color: 0xfff4bd, raysTint: 0xc8ffd8 },
		{ id: 'max', minMultiplier: GAME.wincap, labelKey: 'tierMax', durationMs: 2600, color: 0xffc27a, raysTint: 0xff8a5c, maxWin: true, silenceMs: 900 },
	],
	i18n: { messages, social },
	text: {
		title: { ...marquee, fontSize: 116, letterSpacing: 3 }, amount: { ...marquee, fontSize: 144 },
		heading: { ...display, fontSize: 96 }, detail: { ...display, fontSize: 65 },
		hint: { ...display, fontSize: 36 }, floating: { ...display, fontSize: 58 },
	},
	// Warm gold only: tinted green/purple additive coins read as random debris over the board.
	ember: { tints: [gold, 0xffc46a, 0xfff3d0] },
	guards, decorate, handlers,
	// Rules generated from game.yaml numbers (rules.ts); the shared info adds paytable, RTP and max win.
	rules: ({ t }) => rules(t),
};
