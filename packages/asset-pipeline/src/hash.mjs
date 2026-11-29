// sha256 helpers.
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';

export function sha256Buffer(buf) {
  return createHash('sha256').update(buf).digest('hex');
}

export async function sha256File(path) {
  return sha256Buffer(await readFile(path));
}
