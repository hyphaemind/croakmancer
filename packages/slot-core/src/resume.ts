import type { BaseBookEvent } from './types';

/**
 * Play a book with resume support: events before `resumeFrom` are applied instantly (state only, no
 * animation or sound) so the screen matches what the player had already seen, then playback continues
 * normally. `setInstant` toggles the game's instant mode.
 */
export async function playWithResume<TEvent extends BaseBookEvent>(
	events: readonly TEvent[],
	resumeFrom: number,
	playEvent: (event: TEvent) => Promise<void>,
	setInstant: (instant: boolean) => void,
	onProgress?: (index: number, event: TEvent) => Promise<void> | void,
): Promise<void> {
	const from = Math.min(Math.max(resumeFrom, 0), events.length);
	if (from > 0) {
		setInstant(true);
		try {
			for (let i = 0; i < from; i++) await playEvent(events[i]);
		} finally {
			setInstant(false);
		}
	}
	for (let i = from; i < events.length; i++) {
		await playEvent(events[i]);
		await onProgress?.(i, events[i]);
	}
}
