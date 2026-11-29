// Media probing: image dimensions via sharp, audio duration/codec via ffprobe.
import { spawnSync } from 'node:child_process';
import { extname } from 'node:path';
import { readFile } from 'node:fs/promises';
import sharp from 'sharp';

export const IMAGE_EXT = new Set(['.png', '.webp', '.jpg', '.jpeg', '.avif', '.gif']);
export const AUDIO_EXT = new Set(['.webm', '.mp3', '.ogg', '.m4a', '.wav', '.opus']);

/** Run ffprobe and return { duration, codec, sampleRate, channels, bitRate } or null. */
export function probeAudio(path) {
  const r = spawnSync(
    'ffprobe',
    ['-v', 'error', '-show_entries', 'format=duration,bit_rate:stream=codec_name,sample_rate,channels', '-of', 'json', path],
    { encoding: 'utf8' },
  );
  if (r.error || r.status !== 0) return null;
  try {
    const j = JSON.parse(r.stdout);
    const s = (j.streams ?? [])[0] ?? {};
    return {
      duration: Number(j.format?.duration),
      bitRate: Number(j.format?.bit_rate),
      codec: s.codec_name,
      sampleRate: Number(s.sample_rate),
      channels: Number(s.channels),
    };
  } catch {
    return null;
  }
}

/**
 * Resolution string for the manifest: 'WxH' for images, '<seconds>s' for audio,
 * 'n/a' for everything else (fonts, JSON, licence texts).
 */
export async function resolutionOf(path) {
  const ext = extname(path).toLowerCase();
  if (IMAGE_EXT.has(ext)) {
    // Read into memory first: sharp/libvips would otherwise keep the file open (EBUSY on Windows).
    const m = await sharp(await readFile(path)).metadata();
    return `${m.width}x${m.height}`;
  }
  if (AUDIO_EXT.has(ext)) {
    const p = probeAudio(path);
    if (p && Number.isFinite(p.duration)) return `${p.duration.toFixed(3)}s`;
    return null;
  }
  return 'n/a';
}
