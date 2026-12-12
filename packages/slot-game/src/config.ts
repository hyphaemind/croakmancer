import type { TextStyleOptions } from 'pixi.js';
import type { SoundDefinition } from 'studio-slot-audio';
import type { BaseBookEvent, GameDefinition, I18nConfig } from 'studio-slot-core';
import type { Layout, LayoutInput, SymbolStyle } from 'studio-slot-pixi';
import type { PresenterContext } from './context';

export type StandardSound =
	| 'spin_start' | 'reel_stop' | 'reel_stop_scatter' | 'win_small' | 'win_medium' | 'win_big' | 'counter_tick'
	| 'freespins_intro' | 'round_result' | 'button' | 'music_base' | 'music_free';

export interface SceneAssets {
	landscape: string;
	portrait?: string;
}

export interface SlotAssets {
	/** Symbol id -> image path (relative to the app base). Missing ids render as development placeholders. */
	symbols: Record<string, string>;
	scenes: { base: SceneAssets; free?: SceneAssets };
	frame?: { image: string; inner: { x: number; y: number; width: number; height: number }; width: number; height: number };
	particles: { spark: string; ember: string; glow: string; shard?: string };
	logo?: string;
	fonts: { family: string; src: string; weight?: string }[];
}

export interface WinTierConfig {
	id: string;
	/** Threshold against the total bet (payout / (bet x mode cost)). Ignored for `maxWin` tiers. */
	minMultiplier: number;
	labelKey: string;
	/** Length of this tier's slice of the roll-up. */
	durationMs: number;
	color: number;
	/** Reached only when the round pays the game's win cap (game.wincap x base bet), whatever the mode cost. */
	maxWin?: boolean;
	/** Deliberate silence before this tier lands (counter holds, music cut). */
	silenceMs?: number;
	raysTint?: number;
}

export interface SlotGameConfig<TEvent extends BaseBookEvent = BaseBookEvent> {
	/** Optionally reserve title-specific HUD space in CSS pixels. */
	layout?: (input: LayoutInput) => Layout;
	/** Optionally suppress the speculative spin while the round loads for reduced motion. */
	reduceMotion?: () => boolean;
	/** The title stages the outgoing board only after accepting a reveal. */
	deferSpinUntilReveal?: boolean;
	game: GameDefinition;
	assets: SlotAssets;
	symbolStyles: Record<string, SymbolStyle>;
	cell: { width: number; height: number; gap: number };
	/** Symbols cycled on spinning reels (cosmetic). */
	filler: string[];
	sounds: Partial<Record<StandardSound | string, SoundDefinition>>;
	tiers: WinTierConfig[];
	i18n: I18nConfig;
	text: { title: TextStyleOptions; amount: TextStyleOptions; heading: TextStyleOptions; detail: TextStyleOptions; hint: TextStyleOptions; floating: TextStyleOptions };
	ember: { tints: number[] };
	/** Game-specific book events (and overrides of standard ones). */
	handlers?: Partial<Record<string, (event: never, ctx: PresenterContext) => Promise<void> | void>>;
	/** Schema guards for custom events (error message or null), checked before the handler runs. */
	guards?: Record<string, (event: Record<string, unknown>) => string | null>;
	/** Add game-specific display objects (meters, decorations) once the stage exists. */
	decorate?: (ctx: PresenterContext) => void;
	/** Extra rule sections (already translated) shown in the info panel. */
	rules: (ctx: { t: (k: string, v?: Record<string, string | number>) => string }) => { heading: string; text: string }[];
}
