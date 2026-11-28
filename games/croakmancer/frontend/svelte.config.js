import { readFile, rm } from 'node:fs/promises';
import { join } from 'node:path';
import adapter from '@sveltejs/adapter-static';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';

// `studio perf` builds a development-mode copy elsewhere; release builds always use ./build.
const buildDir = process.env.STUDIO_BUILD_DIR || 'build';
const staticAdapter = adapter({ pages: buildDir, assets: buildDir, fallback: undefined, precompress: false, strict: true });
const croakmancerAdapter = {
	...staticAdapter,
	async adapt(builder) {
		await staticAdapter.adapt(builder);
		if (process.env.CROAKMANCER_INCLUDE_DEV_AUDIO === '1') return;
		// The production-flavor output must not redistribute development-only vendor cues.
		const devAudio = JSON.parse(await readFile(new URL('../assets/src/dev_audio.json', import.meta.url), 'utf8'));
		await Promise.all(devAudio.flatMap((name) => ['ogg', 'm4a'].map((ext) =>
			rm(join(buildDir, 'assets', 'audio', ext, `${name}.${ext}`), { force: true }))));
	},
};


/**
 * Static build for Stake Engine: index.html at the root, relative asset paths, JS/CSS inlined
 * (same output strategy as the web-sdk's config-svelte), no server code.
 */
export default {
	preprocess: vitePreprocess(),
	kit: {
		adapter: croakmancerAdapter,
		files: { assets: '../assets/runtime' },
		paths: { relative: true },
		output: { bundleStrategy: 'inline' },
		appDir: 'app',
		version: { pollInterval: 0 },
	},
};
