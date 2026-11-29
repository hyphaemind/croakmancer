// vite.config.ts reads game.yaml at build time; the project has no @types/node (tsconfig `types: []`).
declare module 'node:fs' {
	export function readFileSync(path: URL | string, encoding: 'utf8'): string;
}
