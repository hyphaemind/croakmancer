"""Encode WAV masters to web formats with ffmpeg and verify them with ffprobe.

Preferred outputs: .webm (Opus, ~96 kbps) and .mp3 (LAME, ~128 kbps). The available encoders
are detected with `ffmpeg -encoders`; when libopus or libmp3lame is missing the fallback is
.ogg (Vorbis, q5) for the Opus slot and .m4a (AAC 128 kbps) for the MP3 slot.

CLI:  python encode.py <in.wav> <out_dir> [--name base]
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path


class EncodeError(RuntimeError):
    pass


def _tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise EncodeError(f"{name} not found on PATH")
    return path


@lru_cache(maxsize=1)
def available_encoders() -> frozenset[str]:
    out = subprocess.run([_tool("ffmpeg"), "-hide_banner", "-encoders"], capture_output=True, text=True, check=True).stdout
    names = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 2 and len(parts[0]) == 6 and parts[0][0] in "VAS":
            names.add(parts[1])
    return frozenset(names)


def plan_formats() -> list[dict]:
    """The two delivery formats, with fallbacks when an encoder is missing."""
    enc = available_encoders()
    plan = []
    if "libopus" in enc:
        plan.append({"ext": "webm", "codec": "libopus", "args": ["-c:a", "libopus", "-b:a", "96k", "-vbr", "on", "-application", "audio", "-ar", "48000"]})
    elif "libvorbis" in enc:
        plan.append({"ext": "ogg", "codec": "libvorbis", "args": ["-c:a", "libvorbis", "-q:a", "5", "-ar", "48000"]})
    else:
        raise EncodeError("neither libopus nor libvorbis is available in ffmpeg")
    if "libmp3lame" in enc:
        plan.append({"ext": "mp3", "codec": "libmp3lame", "args": ["-c:a", "libmp3lame", "-b:a", "128k", "-ar", "48000"]})
    elif "aac" in enc:
        plan.append({"ext": "m4a", "codec": "aac", "args": ["-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-movflags", "+faststart"]})
    else:
        raise EncodeError("neither libmp3lame nor aac is available in ffmpeg")
    return plan


def probe(path: str | Path) -> dict:
    """ffprobe summary: duration (s), codec, sample rate, channels, bit rate."""
    out = subprocess.run(
        [_tool("ffprobe"), "-v", "error", "-show_entries",
         "format=duration,bit_rate,format_name:stream=codec_name,sample_rate,channels",
         "-of", "json", str(path)],
        capture_output=True, text=True,
    )
    if out.returncode != 0:
        raise EncodeError(f"ffprobe failed for {path}: {out.stderr.strip()}")
    j = json.loads(out.stdout)
    s = (j.get("streams") or [{}])[0]
    f = j.get("format", {})
    return {
        "file": str(path),
        "duration": float(f.get("duration", "nan")),
        "codec": s.get("codec_name"),
        "sample_rate": int(s.get("sample_rate", 0)),
        "channels": int(s.get("channels", 0)),
        "bit_rate": int(f.get("bit_rate", 0) or 0),
        "container": f.get("format_name"),
    }


def encode(wav: str | Path, out_dir: str | Path, name: str | None = None) -> list[dict]:
    """Encode one WAV into every planned format; returns the ffprobe result of each output."""
    wav = Path(wav)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    base = name or wav.stem
    results = []
    for fmt in plan_formats():
        out = out_dir / f"{base}.{fmt['ext']}"
        cmd = [_tool("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-i", str(wav),
               "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", *fmt["args"], str(out)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            raise EncodeError(f"ffmpeg failed for {out.name}: {r.stderr.strip()}")
        info = probe(out)
        if info["codec"] not in {"opus", "vorbis", "mp3", "aac"} or not info["duration"] > 0:
            raise EncodeError(f"unexpected probe result for {out}: {info}")
        results.append(info)
    return results


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    name = sys.argv[sys.argv.index("--name") + 1] if "--name" in sys.argv else None
    for info in encode(sys.argv[1], sys.argv[2], name):
        print(json.dumps(info))
