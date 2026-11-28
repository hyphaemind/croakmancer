// Pipeline version, read once from package.json so manifests record what produced a file.
import { readFileSync } from 'node:fs';

const pkg = JSON.parse(readFileSync(new URL('../package.json', import.meta.url), 'utf8'));
export const PIPELINE_VERSION = pkg.version;
