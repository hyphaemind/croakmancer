/**
 * Sequential book playback (same contract as the web-sdk `playBookEvents`: every handler is awaited
 * before the next event starts, so visual order always matches book order).
 *
 * - Each event type maps to exactly one async handler.
 * - Optional guards validate an event's shape before its handler runs.
 * - `startIndex` resumes an unfinished round from the last recorded progress.
 * - `onProgress` fires after each completed event (used to record /bet/event checkpoints).
 * - Unknown types: policy 'throw' (tests, Storybook, development) or 'skip' (logged once, playback continues;
 *   the payout is still settled by the RGS, never by the client).
 */
import type { BaseBookEvent } from './types';

export type BookEventHandler<TEvent extends BaseBookEvent, TContext> = (event: TEvent, context: TContext) => Promise<void> | void;

export type BookEventHandlerMap<TEvent extends BaseBookEvent, TContext> = {
	[K in TEvent['type']]: BookEventHandler<Extract<TEvent, { type: K }>, TContext>;
};

export class BookPlaybackError extends Error {
	constructor(
		message: string,
		readonly eventIndex: number,
		readonly eventType: string,
		readonly cause?: unknown,
	) {
		super(message);
		this.name = 'BookPlaybackError';
	}
}

export interface PlayOptions {
	startIndex?: number;
	signal?: AbortSignal;
	onProgress?: (completedIndex: number, event: BaseBookEvent) => void | Promise<void>;
}

export interface BookPlayerOptions<TEvent extends BaseBookEvent> {
	unknownEvents?: 'throw' | 'skip';
	guards?: Partial<Record<string, (event: Record<string, unknown>) => string | null>>;
	onWarning?: (message: string) => void;
	/** Restrict handlers to a subset of types (e.g. for Storybook single-event stories). */
	only?: ReadonlyArray<TEvent['type']>;
}

export function createBookPlayer<TEvent extends BaseBookEvent, TContext>(
	handlers: BookEventHandlerMap<TEvent, TContext>,
	options: BookPlayerOptions<TEvent> = {},
) {
	const policy = options.unknownEvents ?? 'throw';
	const warned = new Set<string>();
	let playing = false;

	async function playEvent(event: TEvent, context: TContext): Promise<void> {
		const type = event.type as TEvent['type'];
		const handler = (handlers as unknown as Record<string, BookEventHandler<TEvent, TContext> | undefined>)[type];
		if (!handler) {
			if (policy === 'throw') throw new BookPlaybackError(`No handler for book event type "${type}"`, event.index, type);
			if (!warned.has(type)) {
				warned.add(type);
				options.onWarning?.(`Skipping unknown book event type "${type}"`);
			}
			return;
		}
		const guard = options.guards?.[type];
		const problem = guard?.(event as unknown as Record<string, unknown>);
		if (problem) throw new BookPlaybackError(`Invalid "${type}" event: ${problem}`, event.index, type);
		try {
			await handler(event, context);
		} catch (cause) {
			if (cause instanceof BookPlaybackError) throw cause;
			throw new BookPlaybackError(`Handler for "${type}" failed: ${String(cause)}`, event.index, type, cause);
		}
	}

	async function play(events: readonly TEvent[], context: TContext, opts: PlayOptions = {}): Promise<void> {
		if (playing) throw new Error('A book is already playing');
		playing = true;
		try {
			for (let i = opts.startIndex ?? 0; i < events.length; i++) {
				if (opts.signal?.aborted) return;
				const event = events[i];
				if (options.only && !options.only.includes(event.type)) continue;
				await playEvent(event, context);
				await opts.onProgress?.(i, event);
			}
		} finally {
			playing = false;
		}
	}

	return {
		play,
		playEvent,
		get isPlaying() {
			return playing;
		},
		handledTypes: Object.keys(handlers) as TEvent['type'][],
	};
}

export type BookPlayer<TEvent extends BaseBookEvent, TContext> = ReturnType<typeof createBookPlayer<TEvent, TContext>>;
