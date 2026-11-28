"""Independent validator for Stake Engine math publish files.

Implements the rules on https://stake-engine.com/docs/math/math-file-format and the file-size/limit
rules on https://stake-engine.com/docs/approval-guidelines/math-verification (captured 2026-11-21).
It does not import the Math SDK: it reads index.json, every lookup table and every zstd books file
exactly as an uploader would, so it can validate math produced by any tool.

Checks per upload:
  index.json present, valid, 1..20 modes, unique case-insensitive names (<=32 chars, [A-Za-z0-9_-]),
  cost >= 1, events/weights name existing files, events is .jsonl.zst/.zst/.zstd or .jsonl,
  optional endRound in {no_change, never, always}.
Checks per mode:
  CSV rows are exactly three base-10 uint64 values (no header, spaces or decimals); sum of weights is
  > 0 and fits in uint64; not every non-zero-weight row pays 0; the books file is a valid zstd stream;
  every non-empty line is a JSON object with int ``id``, list ``events`` and non-negative int
  ``payoutMultiplier``; a round is <= 1 MiB; the file is < 4 GiB; <= 10,000,000 rounds; CSV row n and
  book line n carry the identical payout; events have sequential indices and a known ``type``;
  a finalWin event (when present) equals payoutMultiplier.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator

import zstandard

from studio_math.stats import UINT64_MAX, ModeStats, compute_stats, game_level_checks

MAX_MODES = 20
MAX_ROUNDS = 10_000_000
MAX_ROUND_BYTES = 1024 * 1024
MAX_BOOKS_BYTES = 2**32 - 1
MODE_NAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
INT_RE = re.compile(r"^[0-9]+$")
END_ROUND = {"no_change", "never", "always"}

# Event types emitted by the pinned SDK (src/events/event_constants.py). Games add their own types
# through game.yaml (events.custom) so unknown types are surfaced instead of silently ignored.
SDK_EVENT_TYPES = {
    "reveal", "winInfo", "finalWin", "setWin", "setTotalWin", "wincap", "updateFreeSpin",
    "freeSpinTrigger", "freeSpinRetrigger", "freeSpinEnd", "enterBonus", "tumbleBoard",
    "setTumbleWin", "updateTumbleWin", "updateGlobalMult",
}


@dataclass
class ModeReport:
    name: str
    cost: float
    events_file: str
    weights_file: str
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    rows: int = 0
    books: int = 0
    books_bytes: int = 0
    books_uncompressed_bytes: int = 0
    max_round_bytes: int = 0
    unique_event_sequences: int = 0
    event_type_counts: dict[str, int] = field(default_factory=dict)
    payout_sha256: str = ""
    stats: ModeStats | None = None

    def to_dict(self) -> dict[str, Any]:
        d = {k: v for k, v in self.__dict__.items() if k != "stats"}
        d["stats"] = self.stats.to_dict() if self.stats else None
        return d


@dataclass
class PublishReport:
    publish_dir: str
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    modes: list[ModeReport] = field(default_factory=list)
    game_checks: dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors and all(not m.errors for m in self.modes)

    def to_dict(self) -> dict[str, Any]:
        return {
            "publish_dir": self.publish_dir,
            "ok": self.ok,
            "errors": self.errors,
            "warnings": self.warnings,
            "modes": [m.to_dict() for m in self.modes],
            "game_checks": self.game_checks,
        }


def iter_jsonl_zst(path: Path) -> Iterator[bytes]:
    """Yield raw lines of a zstd-compressed JSON-lines file (handles multi-frame streams)."""
    dctx = zstandard.ZstdDecompressor()
    with path.open("rb") as fh, dctx.stream_reader(fh, read_across_frames=True) as reader:
        text = io.BufferedReader(reader, buffer_size=1 << 20)
        for line in text:
            yield line


def iter_jsonl(path: Path) -> Iterator[bytes]:
    with path.open("rb") as fh:
        yield from fh


def read_lut(path: Path, report: ModeReport) -> list[tuple[int, int]]:
    rows: list[tuple[int, int]] = []
    total = 0
    with path.open("r", encoding="utf-8", newline="") as fh:
        for n, raw in enumerate(fh, start=1):
            line = raw.rstrip("\r\n")
            if not line:
                continue
            parts = line.split(",")
            if len(parts) != 3 or not all(INT_RE.match(p) for p in parts):
                report.errors.append(f"{path.name}:{n}: expected three base-10 integers, got {line[:80]!r}")
                if len(report.errors) > 20:
                    return rows
                continue
            sim, weight, payout = (int(p) for p in parts)
            if max(sim, weight, payout) > UINT64_MAX:
                report.errors.append(f"{path.name}:{n}: value exceeds uint64")
            total += weight
            rows.append((weight, payout))
    if total == 0:
        report.errors.append(f"{path.name}: sum of weights must be > 0")
    if total > UINT64_MAX:
        report.errors.append(f"{path.name}: sum of weights {total} does not fit in uint64")
    if rows and all(p == 0 for w, p in rows if w > 0):
        report.errors.append(f"{path.name}: every round with non-zero weight pays 0 (rejected by Studio)")
    zero_weight = sum(1 for w, _ in rows if w == 0)
    if zero_weight and zero_weight > len(rows) / 2:
        report.warnings.append(f"{path.name}: {zero_weight} of {len(rows)} rows have zero weight")
    return rows


def validate_publish_dir(publish_dir: str | Path, known_event_types: set[str] | None = None,
                         expected: dict[str, dict] | None = None) -> PublishReport:
    """Validate a folder containing index.json and the files it lists.

    ``expected`` optionally maps mode name -> {"cost": float, "max_win": float} from game.yaml so the
    report also flags drift between the design and the published math.
    """
    root = Path(publish_dir)
    report = PublishReport(publish_dir=str(root))
    known = SDK_EVENT_TYPES | (known_event_types or set())
    index_path = root / "index.json"
    if not index_path.exists():
        report.errors.append("index.json not found")
        return report
    try:
        index = json.loads(index_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        report.errors.append(f"index.json is not valid JSON: {exc}")
        return report
    modes = index.get("modes") if isinstance(index, dict) else None
    if not isinstance(modes, list) or not modes:
        report.errors.append("index.json must contain a non-empty 'modes' list")
        return report
    if len(modes) > MAX_MODES:
        report.errors.append(f"{len(modes)} modes listed; at most {MAX_MODES} are accepted")

    seen: set[str] = set()
    stats: list[ModeStats] = []
    for i, mode in enumerate(modes):
        if not isinstance(mode, dict):
            report.errors.append(f"modes[{i}] is not an object")
            continue
        name, cost = mode.get("name"), mode.get("cost")
        events, weights = mode.get("events"), mode.get("weights")
        unknown = set(mode) - {"name", "cost", "events", "weights", "endRound"}
        if unknown:
            report.warnings.append(f"modes[{i}] has unknown keys {sorted(unknown)}")
        if not isinstance(name, str) or not MODE_NAME_RE.match(name):
            report.errors.append(f"modes[{i}].name {name!r}: required, <= 32 chars of letters, digits, - and _")
            name = f"mode{i}"
        if name.lower() in seen:
            report.errors.append(f"mode name {name!r} duplicates another mode (case-insensitive)")
        seen.add(name.lower())
        if not isinstance(cost, (int, float)) or isinstance(cost, bool) or cost < 1:
            report.errors.append(f"[{name}] cost must be a number >= 1")
            cost = 1.0
        if "endRound" in mode and mode["endRound"] not in END_ROUND:
            report.errors.append(f"[{name}] endRound must be one of {sorted(END_ROUND)}")
        mr = ModeReport(name=name, cost=float(cost), events_file=str(events), weights_file=str(weights))
        report.modes.append(mr)
        if not isinstance(events, str) or not (root / events).is_file():
            mr.errors.append(f"events file {events!r} not found next to index.json")
            continue
        if not isinstance(weights, str) or not (root / weights).is_file():
            mr.errors.append(f"weights file {weights!r} not found next to index.json")
            continue
        compressed = events.endswith((".jsonl.zst", ".zst", ".zstd"))
        if not compressed and not events.endswith(".jsonl"):
            mr.errors.append(f"events file {events} must be .jsonl.zst (or .zst/.zstd) or .jsonl")
            continue
        if not compressed:
            mr.warnings.append("books are uncompressed .jsonl; upload size will be much larger")

        rows = read_lut(root / weights, mr)
        mr.rows = len(rows)
        _validate_books(root / events, compressed, rows, mr, known)
        if mr.books and mr.rows and not mr.errors:
            mr.stats = compute_stats(name, float(cost), rows)
            stats.append(mr.stats)
            exp = (expected or {}).get(name)
            if exp:
                if abs(exp.get("cost", cost) - cost) > 1e-9:
                    mr.errors.append(f"index cost {cost} differs from game.yaml cost {exp['cost']}")
                if exp.get("max_win") and mr.stats.max_win_x > exp["max_win"] + 1e-9:
                    mr.errors.append(f"max win {mr.stats.max_win_x}x exceeds game.yaml max_win {exp['max_win']}x")
    if expected:
        missing = set(expected) - {m.name for m in report.modes}
        if missing:
            report.errors.append(f"modes in game.yaml but not in index.json: {sorted(missing)}")
    if stats:
        report.game_checks = game_level_checks(stats)
    return report


def _validate_books(path: Path, compressed: bool, rows: list[tuple[int, int]], mr: ModeReport, known: set[str]) -> None:
    mr.books_bytes = path.stat().st_size
    if mr.books_bytes >= MAX_BOOKS_BYTES:
        mr.errors.append(f"{path.name} is {mr.books_bytes:,} bytes; must be smaller than 4 GiB")
    payout_hash = hashlib.sha256()
    sequences: set[bytes] = set()
    ids: set[int] = set()
    mismatches = 0
    counts: dict[str, int] = {}
    reader = iter_jsonl_zst(path) if compressed else iter_jsonl(path)
    n = 0
    try:
        for raw in reader:
            if not raw.strip():
                continue
            mr.books_uncompressed_bytes += len(raw)
            mr.max_round_bytes = max(mr.max_round_bytes, len(raw.rstrip(b"\r\n")))
            if len(raw.rstrip(b"\r\n")) > MAX_ROUND_BYTES:
                mr.errors.append(f"round {n + 1} is larger than 1 MiB")
            try:
                book = json.loads(raw)
            except json.JSONDecodeError as exc:
                mr.errors.append(f"line {n + 1}: invalid JSON ({exc.msg})")
                break
            n += 1
            if not isinstance(book, dict):
                mr.errors.append(f"line {n}: round must be a JSON object")
                break
            bid, events, payout = book.get("id"), book.get("events"), book.get("payoutMultiplier")
            if not isinstance(bid, int) or isinstance(bid, bool):
                mr.errors.append(f"line {n}: 'id' must be an integer")
            elif bid in ids and len(mr.warnings) < 5:
                mr.warnings.append(f"line {n}: duplicate id {bid}")
            else:
                ids.add(bid)
            if not isinstance(events, list) or not all(isinstance(e, dict) for e in events):
                mr.errors.append(f"line {n}: 'events' must be a list of objects")
                events = []
            if not isinstance(payout, int) or isinstance(payout, bool) or payout < 0:
                mr.errors.append(f"line {n}: 'payoutMultiplier' must be a non-negative integer")
                payout = -1
            payout_hash.update(str(payout).encode() + b",")
            if n <= len(rows) and rows[n - 1][1] != payout:
                mismatches += 1
                if mismatches <= 5:
                    mr.errors.append(f"line {n}: book payout {payout} != CSV row {n} payout {rows[n - 1][1]}")
            for j, ev in enumerate(events):
                etype = ev.get("type")
                counts[str(etype)] = counts.get(str(etype), 0) + 1
                if ev.get("index") != j and len(mr.warnings) < 10:
                    mr.warnings.append(f"line {n}: event {j} has index {ev.get('index')!r} (expected {j})")
                if etype not in known and f"unknown event type {etype!r}" not in mr.warnings:
                    mr.warnings.append(f"unknown event type {etype!r} (declare it in game.yaml events.custom)")
                if etype == "finalWin" and ev.get("amount") != payout:
                    mr.errors.append(f"line {n}: finalWin amount {ev.get('amount')} != payoutMultiplier {payout}")
            sequences.add(hashlib.blake2b(json.dumps(events, sort_keys=True).encode(), digest_size=16).digest())
            if len(mr.errors) > 25:
                mr.errors.append("too many errors; stopping")
                break
    except zstandard.ZstdError as exc:
        mr.errors.append(f"{path.name}: invalid Zstandard data ({exc})")
    mr.books = n
    mr.unique_event_sequences = len(sequences)
    mr.event_type_counts = dict(sorted(counts.items()))
    mr.payout_sha256 = payout_hash.hexdigest()
    if n > MAX_ROUNDS:
        mr.errors.append(f"{n:,} rounds; a mode can contain at most {MAX_ROUNDS:,}")
    if n != len(rows):
        mr.errors.append(f"books has {n} rounds but the lookup table has {len(rows)} rows")
    if mismatches > 5:
        mr.errors.append(f"{mismatches} payout mismatches in total")
