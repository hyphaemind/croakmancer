import type { aperture } from './presentation';

const ASPECT = 637 / 500;

type Board = ReturnType<typeof aperture>;
type Scene = { width: number; height: number; portrait: boolean; top: number; support?: number };

export function throne(board: Board, { width, height, portrait, top, support }: Scene, bonus: boolean) {
	const supporting = bonus ? Math.max(0, board.dock.x - Math.max(8, width * .025) - 8) : support;
	if (portrait) {
		const floor = !bonus ? board.y - (board.width / 6) * 0.22 : board.envelopeTop - 8;
		const h = Math.max(20, Math.min(floor - top, height * 0.23));
		const w = h / ASPECT;
		const left = !bonus ? board.x - 4 : Math.min(board.x - 4, width * .03);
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