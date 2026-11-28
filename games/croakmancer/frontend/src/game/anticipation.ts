import type { BaseBookEvent, BoardSymbol, Position } from 'studio-slot-core';

type UpcomingEvent = BaseBookEvent & { source?: string; spell?: string };

/** Padded SDK reveal boards: only visible cells are eligible. */
export function hexbookTease(board: BoardSymbol[][], upcoming: Iterable<UpcomingEvent> = []): Position[] {
	const books = board.flatMap((column, reel) => column.slice(1, -1).flatMap((symbol, row) =>
		symbol.name === 'S' ? [{ reel, row: row + 1 }] : [],
	));
	if (books.length !== 3) return [];
	for (const next of upcoming) {
		// A paying tumble starts with its highlight and win update; those do not change the board.
		if (next.type === 'winInfo' || next.type === 'updateTumbleWin' || next.type === 'setTumbleWin') continue;
		return next.type === 'tumbleBoard' || (next.type === 'spellCast' && next.source === 'royalSneeze' && next.spell === 'fireball') ? books : [];
	}
	return [];
}
