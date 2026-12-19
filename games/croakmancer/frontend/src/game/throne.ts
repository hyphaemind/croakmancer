import type { aperture } from './presentation';

const ASPECT = 637 / 500;

type Board = ReturnType<typeof aperture>;

// Short portrait headers put the wordmark beside the throne. Reserve the full
// circle even when the wheel leaves its slot for a spell.
export function splitHeader(board: Board, width: number, counterWidth: number, wheelSize: number, bonus = false) {
	const room = board.envelopeTop;
	if (room >= width * (bonus ? .56 : .41)) return null;
	const edge = Math.max(6, width * .02);
	const lane = Math.min(width * .30, room - 10);
	const titleX = edge + lane + 6;
	const space = width - edge - titleX - counterWidth;
	const size = Math.min(wheelSize, Math.max(22, space - 10));
	const meterInset = Math.max(edge, Math.min(board.dock.x, edge + (space - size - 8) / 2));
	return {
		edge, lane, titleX, meterInset,
		slot: { size, x: width - meterInset - counterWidth - size - 8, y: room - 26 - size },
	};
}

type Scene = { width: number; height: number; portrait: boolean; top: number; support?: number; header?: ReturnType<typeof splitHeader> };

export function throne(board: Board, { width, height, portrait, top, support, header }: Scene, bonus: boolean) {
	const supporting = bonus ? Math.max(0, board.dock.x - Math.max(8, width * .025) - 8) : support;
	if (header) {
		const h = Math.max(20, Math.min(board.envelopeTop - 12, header.lane * 1.17));
		const w = h / ASPECT;
		return { left: header.edge + (header.lane - w) / 2, bottom: height - board.envelopeTop + 6, w, h };
	}
	if (portrait) {
		const floor = !bonus ? board.y - (board.width / 6) * 0.22 : board.envelopeTop - 8;
		const h = Math.max(20, Math.min(floor - top, height * 0.23));
		const w = h / ASPECT;
		const left = bonus ? Math.min(board.x - 4, width * .03) : board.x + (board.width - w) / 2;
		return { left: Math.max(4, left), bottom: height - floor, w, h };
	}
	if (supporting) {
		const floor = board.y + board.height - 2;
		const available = !bonus ? board.height : floor - board.envelopeTop;
		const h = Math.max(20, Math.min(available * .96, (supporting - 28) * ASPECT, floor - top));
		const w = h / ASPECT;
		return { left: width * .025 + (supporting - w) / 2, bottom: height - floor, w, h };
	}
	const left = Math.max(6, height * .014);
	const right = board.x - board.width / 6 * .14;
	const floor = board.dock.top - 3;
	const h = Math.max(20, Math.min(height * .68, (right - left) * ASPECT, floor - top));
	const w = h / ASPECT;
	return { left: right - w, bottom: height - floor, w, h };
}

type Seat = { left: number; bottom: number; w: number; h: number };

export function clearance(seat: Seat, right: number, portrait: boolean) {
	const middle = seat.left + seat.w / 2;
	const margin = portrait ? 5 : Math.min(36, Math.max(24, seat.w * .06));
	return Math.min(seat.w * .63, middle - (portrait ? 4 : 10), right - middle - margin);
}

export function seatDial(seat: Seat, height: number, right: number, title: number, floor: number, portrait: boolean, other = Infinity) {
	const y = height - seat.bottom - seat.h;
	const ceiling = title + (portrait ? 4 : 10);
	const limit = Math.min(floor - (portrait ? 5 : 10), height);
	const radius = Math.max(0, Math.floor(Math.min(
		clearance(seat, right, portrait), other, (limit - ceiling) / 2,
		portrait ? Infinity : y + seat.h * .49 - ceiling,
	)));
	const center = Math.min(limit - radius, Math.max(y + seat.h * .42, ceiling + radius));
	return { left: seat.w / 2 - radius, top: center - radius - y, size: radius * 2 };
}
