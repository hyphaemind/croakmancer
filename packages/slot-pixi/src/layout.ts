/**
 * Responsive layout. The stage keeps two design spaces (landscape 1920x1080, portrait 1080x1920) and fits
 * the board into the space left by the HTML UI bar. Popout S/L (Stake mini player: 400x225 and 800x450)
 * use the landscape space with a thinner UI bar, so the board is never distorted.
 */
export type Orientation = 'landscape' | 'portrait';

export interface LayoutInput {
	width: number; // CSS pixels of the game frame
	height: number;
}

export interface Layout {
	orientation: Orientation;
	compact: boolean; // popout / very small frames
	width: number;
	height: number;
	/** Rectangle (CSS px) reserved for the board, centred above the UI bar. */
	board: { x: number; y: number; width: number; height: number };
	uiBarHeight: number;
}

export function computeLayout({ width, height }: LayoutInput): Layout {
	const orientation: Orientation = height > width * 1.05 ? 'portrait' : 'landscape';
	// Compact = short landscape frames (Popout S, phones held sideways) or very narrow portrait screens.
	// Ordinary portrait phones (360-430 px wide) keep the full control set, including the feature button.
	const compact = orientation === 'landscape' ? height < 420 : width < 340;
	const uiBarHeight = orientation === 'portrait' ? Math.round(Math.min(260, height * 0.22)) : compact ? Math.round(Math.max(44, height * 0.17)) : Math.round(Math.min(132, Math.max(84, height * 0.12)));
	const top = orientation === 'portrait' ? Math.round(height * 0.12) : Math.round(height * (compact ? 0.03 : 0.07));
	// Landscape keeps a 12% gutter on each side for the feature button and side decorations.
	const sidePad = Math.round(width * (orientation === 'portrait' ? 0.02 : compact ? 0.04 : 0.12));
	return {
		orientation,
		compact,
		width,
		height,
		uiBarHeight,
		board: { x: sidePad, y: top, width: width - sidePad * 2, height: height - uiBarHeight - top - Math.round(height * 0.015) },
	};
}

/** Scale that fits a (w,h) box into the target rectangle (contain). */
export const fitScale = (w: number, h: number, target: { width: number; height: number }) => Math.min(target.width / w, target.height / h);
/** Scale that covers the target (backgrounds). */
export const coverScale = (w: number, h: number, target: { width: number; height: number }) => Math.max(target.width / w, target.height / h);
