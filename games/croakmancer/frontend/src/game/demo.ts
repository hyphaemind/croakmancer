/**
 * Play-money demo transport (`studio demo` builds only; `__STUDIO_DEMO__` is false in release builds, so
 * this module is dropped from them). The opening base books are available immediately; other books
 * are fetched only when their mode is played or replayed.
 */
import { FixtureTransport, parseLaunchParams, type Book } from 'studio-slot-core';
import { GAME } from '../generated/game';

type Start = { modeCosts: Record<string, number>; counts: Record<string, number>; base: Book[] };
type PageIndex = Record<string, { prefix: number; size: number; ids: number[] }>;

async function fetchBookData(name: string, priority: 'high' | 'low', signal?: AbortSignal, folder = 'demo'): Promise<unknown> {
	const abort = new AbortController();
	const cancel = () => abort.abort();
	if (signal?.aborted) cancel();
	else signal?.addEventListener('abort', cancel, { once: true });
	const timer = setTimeout(() => abort.abort(), 20_000);
	try {
		const options = { signal: abort.signal, priority, cache: 'no-cache' as const };
		const res = await fetch(`./${folder}/${encodeURIComponent(name)}.json`, options);
		if (res.status === 404 && folder === 'demo-rounds' && name === 'index') return null;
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
	let indexLoad: Promise<PageIndex | null> | undefined;
	const lastPages = new Map<string, { page: number; load: Promise<Book[]> }>();
	const pages = () => indexLoad ??= fetchBookData('index', 'high', undefined, 'demo-rounds').then((value) => {
		if (value === null) return null; // Existing demo builds only have the full mode fallback.
		const entries = value as PageIndex;
		for (const [mode, count] of Object.entries(data.counts)) {
			const entry = entries[mode];
			if (!entry || entry.prefix !== (mode === 'base' ? data.base.length : 0) || !Number.isSafeInteger(entry.size) ||
				entry.size < 1 || !Array.isArray(entry.ids) || entry.ids.length !== count || !entry.ids.every(Number.isSafeInteger)) {
				throw new Error('invalid demo page index');
			}
		}
		return entries;
	}).catch((error) => { indexLoad = undefined; throw error; });
	async function loadModePage(mode: string, position: number, entry: PageIndex[string] | undefined) {
		const prefix = entry?.prefix ?? (mode === 'base' ? data!.base.length : 0);
		const size = entry?.size ?? data!.counts[mode] - prefix;
		const page = Math.floor((position - prefix) / size);
		let cached = lastPages.get(mode);
		if (!cached || cached.page !== page) {
			const sizeExpected = Math.min(size, data!.counts[mode] - prefix - page * size);
			const load = (entry ? fetchBookData(`${mode}-${page}`, 'high', undefined, 'demo-rounds') : fetchBookData(mode, 'high')).then((value) => {
				if (!isBookList(value) || value.length !== sizeExpected || entry && value.some((book, i) => book.id !== entry.ids[prefix + page * size + i])) {
					throw new Error('invalid demo mode page');
				}
				return value;
			}).catch((error) => {
				if (lastPages.get(mode)?.load === load) lastPages.delete(mode);
				throw error;
			});
			cached = { page, load };
			lastPages.set(mode, cached);
		}
		return { books: await cached.load, offset: (position - prefix) % size };
	}
	const transport = new FixtureTransport({
		books: { base: data.base }, modeCosts: data.modeCosts, currency, balance: 1_000_000_000,
		indexedBooks: {
			counts: data.counts,
			async load(mode, position) {
				const { books, offset } = await loadModePage(mode, position, (await pages())?.[mode]);
				return books[offset];
			},
			async find(mode, id) {
				const entry = (await pages())?.[mode];
				const position = entry?.ids.findIndex((bookId) => String(bookId) === id) ?? (mode === 'base' ? data.base.length : 0);
				if (position < 0 || position >= data.counts[mode]) return undefined;
				const { books } = await loadModePage(mode, position, entry);
				return books.find((book) => String(book.id) === id);
			},
		},
	});
	return { launch, transport };
}
