/**
 * Play-money demo transport (`studio demo` builds only; `__STUDIO_DEMO__` is false in release builds, so
 * this module is dropped from them). The opening base books are available immediately; other books
 * are fetched only when their mode is played or replayed.
 */
import { FixtureTransport, parseLaunchParams, type Book } from 'studio-slot-core';
import { GAME } from '../generated/game';

type Start = { modeCosts: Record<string, number>; counts: Record<string, number>; base: Book[] };

async function fetchBookData(name: string, priority: 'high' | 'low', signal?: AbortSignal): Promise<unknown> {
	const abort = new AbortController();
	const cancel = () => abort.abort();
	if (signal?.aborted) cancel();
	else signal?.addEventListener('abort', cancel, { once: true });
	const timer = setTimeout(() => abort.abort(), 20_000);
	try {
		const options = { signal: abort.signal, priority, cache: 'no-cache' as const };
		const res = await fetch(`./demo/${encodeURIComponent(name)}.json`, options);
		if (!res.ok) throw new Error(`demo books missing (${res.status})`);
		return await res.json();
	} finally {
		clearTimeout(timer);
		signal?.removeEventListener('abort', cancel);
	}
}

function isBook(value: unknown): value is Book {
	const book = value as Partial<Book> | null;
	return Boolean(book && Number.isInteger(book.id) && Number.isFinite(book.payoutMultiplier) && Array.isArray(book.events) && book.events.length);
}

function isBookList(value: unknown): value is Book[] {
	return Array.isArray(value) && value.every(isBook);
}

let guided: Book | undefined;
let unownedLoad: Promise<Book> | undefined;

async function fetchGuide(signal?: AbortSignal) {
	const book = await fetchBookData('guided', 'low', signal);
	if (!isBook(book)) throw new Error('invalid guided book');
	return guided = book;
}

export async function loadGuidedBook(signal?: AbortSignal): Promise<Book> {
	if (guided) return guided;
	// A cancellable request belongs to its caller. Signal-free consumers can share a request.
	return signal ? fetchGuide(signal) : (unownedLoad ??= fetchGuide().finally(() => { unownedLoad = undefined; }));
}

export async function createDemo(search: string) {
	const data = await fetchBookData('start', 'high') as Start | null;
	if (!data?.modeCosts || !data.counts || !isBookList(data.base) || !data.base.length ||
		!Object.hasOwn(data.modeCosts, 'base') || data.counts.base < data.base.length ||
		Object.entries(data.modeCosts).some(([mode, cost]) => !Number.isFinite(cost) || cost <= 0 ||
			!Number.isSafeInteger(data.counts[mode]) || data.counts[mode] <= 0)) {
		throw new Error('invalid demo startup books');
	}
	// Ignore any session/RGS parameters: the demo never talks to an RGS.
	const params = new URLSearchParams(search);
	for (const key of ['sessionID', 'rgs_url']) params.delete(key);
	const launch = parseLaunchParams(`?${params}`, { supportedLanguages: GAME.languages });
	const currency = params.get('currency') ?? (launch.social ? 'XSC' : 'USD');
	const transport = new FixtureTransport({
		books: { base: data.base }, modeCosts: data.modeCosts, currency, balance: 1_000_000_000,
		async loadBooks(mode) {
			const prefix = mode === 'base' ? data.base : [];
			const remaining = data.counts[mode] - prefix.length;
			if (!remaining) return prefix;
			const chunk = await fetchBookData(mode, 'high');
			if (!isBookList(chunk) || chunk.length !== remaining) throw new Error('invalid demo mode books');
			return [...prefix, ...chunk];
		},
	});
	return { launch, transport };
}
