declare global {
	/** true in `vite dev` builds only (vite.config.ts define). */
	const __STUDIO_DEV__: boolean;
	/** true in `studio demo` builds only (vite build --mode demo). */
	const __STUDIO_DEMO__: boolean;
	/** Rule numbers read from game.yaml at build time (vite.config.ts `mechanics()`). */
	const __CROAK_MECHANICS__: {
		openBonusBoard: boolean;
		lows: string[];
		premiums: string[];
		royalSneeze: { chance: number; spells: string[]; modes: string[] };
		hexWheel: { spells: string[]; toadCount: number[]; plates: number[] };
		backfire: {
			thresholds: Record<string, number>;
			extraSpins: number;
			rows: Record<string, number>;
			hoardActiveFrom: number;
			hoardDoublesAt: number;
			minToads: Record<string, number>;
			maxCharges: number;
		};
		buyStarts: Record<string, { spins: number; stage: number; hoard: number }>;
	};
}

export {};
