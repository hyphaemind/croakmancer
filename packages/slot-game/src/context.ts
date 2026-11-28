import type { Clock } from 'studio-slot-animation';
import type { SoundManager } from 'studio-slot-audio';
import type { BaseBookEvent, I18n } from 'studio-slot-core';
import type { Banner, ParticleLayer, ReelSet, SlotStage, WinCelebration } from 'studio-slot-pixi';
import type { Container } from 'pixi.js';
import type { SlotGameConfig } from './config';

/** Reactive presentation state rendered by the HTML UI (kept separate from the RGS session state). */
export interface PresentationState {
	/** Win shown in the UI, API units. Counts up through the round; equals the RGS payout at the end. */
	win: number;
	/** Total stake of the current/last book, including feature-buy cost. */
	roundBet?: number;
	freeSpins: { current: number; total: number } | null;
	multiplier: number;
	scene: 'base' | 'free';
	message: string | null;
}

export interface PresenterContext {
	config: SlotGameConfig;
	stage: SlotStage;
	reels: ReelSet;
	board: Container; // board-space container above the reels (game overlays)
	particles: ParticleLayer;
	celebration: WinCelebration;
	banner: Banner;
	clock: Clock;
	sound: SoundManager<string>;
	i18n: I18n;
	money: (amount: number) => string;
	view: PresentationState;
	/** Base bet of the round being shown, API units (wins in books are hundredths of this). */
	bet: number;
	/** Cost multiplier of the mode being shown (celebration tiers use the total bet). */
	cost: number;
	turbo: boolean;
	/** True while fast-forwarding already-seen events after a reconnect. */
	instant: boolean;
	/** Presentation-only state reset at the start of each book. */
	winCueShown?: boolean;
	/** Remaining events from the same delivered book, in playback order. */
	upcoming?: () => Iterable<BaseBookEvent>;
	/** Only set for explicitly cancellable, wallet-free presentation. */
	presentationSignal?: AbortSignal;
}

export const toAmount = (ctx: PresenterContext, hundredths: number) => Math.round((ctx.bet * hundredths) / 100);
