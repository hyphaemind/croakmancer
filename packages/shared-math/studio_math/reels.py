"""Deterministic reel-strip generation and SDK reel CSV I/O.

Reel strips are part of a title's math. They are generated once from the weights in game.yaml
(``studio math <id> --generate-reels``), written to ``games/<id>/math/<id>/reels/<SET>.csv`` and
committed. Regenerating them is an explicit, logged action: simulations never touch the files.

CSV format (what the SDK's Config.read_reels_csv expects): one line per strip position, one
column per reel, symbol ids only.
"""

from __future__ import annotations

import hashlib
import json
import random
from collections import Counter
from pathlib import Path
from typing import Any


def apportion(weights: dict[str, float], length: int) -> dict[str, int]:
    """Largest-remainder rounding of weights to integer counts summing to ``length``."""
    active = {s: float(w) for s, w in weights.items() if w and w > 0}
    if not active:
        raise ValueError("reel weights are all zero")
    total = sum(active.values())
    raw = {s: w * length / total for s, w in active.items()}
    counts = {s: int(v) for s, v in raw.items()}
    remainder = length - sum(counts.values())
    for s in sorted(raw, key=lambda k: (raw[k] - counts[k], k), reverse=True)[:remainder]:
        counts[s] += 1
    return {s: c for s, c in counts.items() if c > 0}


def _cyclic_ok(strip: list[str | None], pos: int, sym: str, spacing: dict[str, int]) -> bool:
    gap = spacing.get(sym, 0)
    if gap <= 1:
        return True
    n = len(strip)
    for d in range(1, gap):
        if strip[(pos + d) % n] == sym or strip[(pos - d) % n] == sym:
            return False
    return True


def _runs(counts: dict[str, int], symbols: list[str], runs: dict[int, float], rng: random.Random) -> list[str]:
    """Split each symbol's count into runs (stacks) whose lengths are drawn from ``runs`` and shuffle them."""
    lengths, weights = zip(*sorted((int(k), float(v)) for k, v in runs.items()))
    blocks = []
    for sym in symbols:
        left = counts[sym]
        while left > 0:
            size = min(rng.choices(lengths, weights)[0], left)
            blocks.append([sym] * size)
            left -= size
    rng.shuffle(blocks)
    return [s for block in blocks for s in block]


def build_strip(counts: dict[str, int], spacing: dict[str, int], rng: random.Random, attempts: int = 400,
                runs: dict[int, float] | None = None) -> list[str]:
    """Place symbols so that symbols listed in ``spacing`` never repeat within that distance (cyclic).

    Constrained symbols are placed first on random free positions that satisfy the spacing; the
    remaining symbols fill the gaps in shuffled order, or as shuffled stacks when ``runs`` (run length ->
    weight, e.g. {1: 50, 2: 30, 3: 20}) is given. Raises if the constraints are infeasible.
    """
    length = sum(counts.values())
    constrained = sorted((s for s in counts if spacing.get(s, 0) > 1), key=lambda s: -spacing[s] * counts[s])
    for _ in range(attempts):
        strip: list[str | None] = [None] * length
        ok = True
        for sym in constrained:
            for _ in range(counts[sym]):
                free = [i for i in range(length) if strip[i] is None and _cyclic_ok(strip, i, sym, spacing)]
                if not free:
                    ok = False
                    break
                strip[rng.choice(free)] = sym
            if not ok:
                break
        if not ok:
            continue
        if runs:
            rest = _runs(counts, [s for s in counts if s not in constrained], runs, rng)
        else:
            rest = [s for s in counts if s not in constrained for _ in range(counts[s])]
            rng.shuffle(rest)
        it = iter(rest)
        filled = [s if s is not None else next(it) for s in strip]
        return filled
    raise ValueError(f"could not satisfy spacing {spacing} for counts {counts}")


def generate_reelset(name: str, recipe: dict[str, Any], num_reels: int, seed: int) -> list[list[str]]:
    """Return one strip per reel for reel set ``name`` from its game.yaml recipe."""
    length = int(recipe["length"])
    base = dict(recipe["weights"])
    spacing = {k: int(v) for k, v in (recipe.get("spacing") or {}).items()}
    per_reel = {int(k): v for k, v in (recipe.get("per_reel") or {}).items()}
    runs = {int(k): float(v) for k, v in (recipe.get("runs") or {}).items()} or None
    digest = int(hashlib.sha256(f"{seed}:{name}".encode()).hexdigest()[:12], 16)
    strips = []
    for reel in range(num_reels):
        weights = {**base, **(per_reel.get(reel) or {})}
        rng = random.Random(digest + reel)
        strips.append(build_strip(apportion(weights, length), spacing, rng, runs=runs))
    return strips


def write_reels_csv(path: Path, strips: list[list[str]]) -> None:
    length = len(strips[0])
    if any(len(s) != length for s in strips):
        raise ValueError("all reels in a set must have the same length")
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [",".join(strip[i] for strip in strips) for i in range(length)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def read_reels_csv(path: Path) -> list[list[str]]:
    rows = [line.strip().split(",") for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [[row[r].strip() for row in rows] for r in range(len(rows[0]))]


def reelset_summary(strips: list[list[str]]) -> dict[str, Any]:
    return {
        "length": len(strips[0]),
        "reels": [dict(sorted(Counter(s).items())) for s in strips],
    }


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def matches_reel_hash(path: Path, expected: str) -> bool:
    """Verify the CSV contents across Git's LF and CRLF checkout formats."""
    raw = path.read_bytes()
    lf = raw.replace(b"\r\n", b"\n")
    return any(hashlib.sha256(data).hexdigest() == expected for data in (raw, lf, lf.replace(b"\n", b"\r\n")))


def generate_all(spec, force: bool = False) -> dict[str, Any]:
    """Generate every reel set declared in game.yaml. Refuses to overwrite unless ``force``."""
    math = spec.math
    seed = int(math.get("reel_seed", 1))
    reel_dir = spec.sdk_game_dir / "reels"
    report: dict[str, Any] = {"seed": seed, "sets": {}}
    for name, recipe in math["reelsets"].items():
        target = reel_dir / f"{name}.csv"
        if target.exists() and not force:
            raise FileExistsError(f"{target} exists; pass --force to regenerate (this changes the math)")
        strips = generate_reelset(name, recipe, len(spec.rows()), seed)
        write_reels_csv(target, strips)
        report["sets"][name] = {"file": target.relative_to(spec.root).as_posix(), "sha256": file_sha256(target),
                                **reelset_summary(strips)}
    (reel_dir / "reels.lock.json").write_text(json.dumps(report, indent=2), encoding="utf-8", newline="\n")
    return report
