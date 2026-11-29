import type { BaseBookEvent, Book } from 'studio-slot-core';

/** Playback only: the guide has no access to the session or wallet. */
export async function playGuidedBook(
	load: (signal: AbortSignal) => Promise<Book>,
	present: (events: BaseBookEvent[], signal: AbortSignal) => Promise<void>,
	snapshot: () => () => Promise<void>,
	signal = new AbortController().signal,
) {
	if (signal.aborted) return 'exited';
	let book: Book;
	try { book = await load(signal); }
	catch (error) { if (signal.aborted) return 'exited'; throw error; }
	if (signal.aborted) return 'exited';
	const first = book.events.findIndex((event) => event.type === 'updateFreeSpin');
	const next = book.events.findIndex((event, index) => index > first && event.type === 'updateFreeSpin');
	if (first < 0 || next <= first || !book.events.slice(0, first).some((event) => event.type === 'hexHourStart')) {
		throw new Error('Missing recorded Hex Hour highlight');
	}
	const restore = snapshot();
	try {
		await present(book.events.slice(0, next), signal);
	} finally {
		await restore();
	}
	return signal.aborted ? 'exited' : 'complete';
}
