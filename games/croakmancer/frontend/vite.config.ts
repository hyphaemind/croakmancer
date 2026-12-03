import { readFileSync } from 'node:fs';
import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';
import { parse } from 'yaml';

declare const process: { env: Record<string, string | undefined> };

type Raw = Record<string, unknown>;
const keys = (v: unknown) => Object.keys((v ?? {}) as Raw).map(Number).sort((a, b) => a - b);

/**
 * Rule numbers for the player-facing help and info panel, read from game.yaml at build time so the copy
 * can never drift from the math (the shared codegen in src/generated/game.ts does not carry mechanics).
 */
function mechanics(openBonusBoard: boolean) {
	const game = parse(readFileSync(new URL('../game.yaml', import.meta.url), 'utf8')) as Raw;
	const mech = game.mechanics as Raw;
	const wheel = mech.hex_wheel as Raw;
	const backfire = mech.backfire as Raw;
	const stageRows = backfire.rows as Record<string, number>;
	const fullRows = Math.max(...Object.values(stageRows));
	const sneeze = mech.royal_sneeze as Raw;
	const modes = ((game.math as Raw).bet_modes ?? {}) as Record<string, Raw>;
	const buyStarts = Object.fromEntries(Object.entries(modes).flatMap(([name, mode]) => {
		const dist = (mode.distributions as Record<string, Raw>)?.freegame;
		const start = (dist?.extra as Raw | undefined)?.hex_hour as Raw | undefined;
		return start ? [[name, { spins: start.spins as number, stage: start.stage as number, hoard: start.hoard as number }]] : [];
	}));
	return {
		openBonusBoard,
		lows: mech.lows as string[],
		premiums: mech.premiums as string[],
		royalSneeze: { chance: sneeze.chance as number, spells: Object.keys(sneeze.spells as Raw), modes: sneeze.modes as string[] },
		hexWheel: { spells: Object.keys(wheel.spells as Raw), toadCount: keys(wheel.toad_count), plates: keys(wheel.plates) },
		backfire: {
			thresholds: backfire.thresholds as Record<string, number>,
			extraSpins: backfire.extra_spins as number,
			rows: openBonusBoard ? Object.fromEntries(Object.keys(stageRows).map((stage) => [stage, fullRows])) : stageRows,
			hoardActiveFrom: backfire.hoard_active_from as number,
			hoardDoublesAt: backfire.hoard_doubles_at as number,
			minToads: backfire.min_toads as Record<string, number>,
			maxCharges: backfire.max_charges as number,
		},
		buyStarts,
	};
}

export default defineConfig(({ mode }) => {
	const devAudio = mode === 'development' || (mode === 'demo' && process.env.CROAKMANCER_PRIVATE_DEMO === '1');
	const sealMixPath = mode === 'demo' && !devAudio ? process.env.CROAKMANCER_SEAL_MIX : undefined;
	process.env.CROAKMANCER_INCLUDE_DEV_AUDIO = devAudio ? '1' : '0';
	return {
		plugins: [sveltekit()],
		build: {
			sourcemap: mode === 'development',
			assetsInlineLimit: 0,
			chunkSizeWarningLimit: 2048,
		},
		define: {
			// Local/fixture transports are only reachable in development builds.
			__STUDIO_DEV__: JSON.stringify(mode === 'development'),
			// `studio demo`: play-money build backed by sampled books (never a release build).
			__STUDIO_DEMO__: JSON.stringify(mode === 'demo'),
			__CROAK_DEV_AUDIO__: JSON.stringify(devAudio),
			__CROAK_SEAL_MIX__: sealMixPath ? readFileSync(sealMixPath, 'utf8') : 'null',
			// Rule numbers from game.yaml (help overlay, info panel, HUD captions).
			__CROAK_MECHANICS__: JSON.stringify(mechanics(mode === 'demo' && process.env.CROAKMANCER_OPEN_BONUS === '1')),
		},
		test: {
			include: ['tests/**/*.test.ts'],
			environment: 'node',
		},
	};
});
