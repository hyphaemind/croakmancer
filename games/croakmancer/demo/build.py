"""Build the recorded Croakmancer demo with its on-demand fixture layout."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from studio_cli.demo import build_demo
from studio_cli.registry import ARTIFACTS, StudioError, load

DEMO_DIR = Path(__file__).resolve().parent
OPENING_BASE_BOOKS = 16
BONUS_PAGE_BOOKS = 4
BASE_PAGE_BOOKS = 16


def write_croakmancer_books(site: Path, books: dict) -> None:
    modes, costs = books["modes"], books["modeCosts"]
    if not modes.get("base") or modes.keys() != costs.keys() or any(not rounds for rounds in modes.values()):
        raise StudioError("invalid Croakmancer demo sample: every cost must have a nonempty mode")

    folder = site / "demo"
    folder.mkdir(exist_ok=True)

    def write(name: str, data: object) -> None:
        (folder / f"{name}.json").write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")

    base = modes["base"]
    opening = base[:OPENING_BASE_BOOKS]
    write("start", {"modeCosts": costs, "counts": {name: len(rounds) for name, rounds in modes.items()}, "base": opening})
    for name, rounds in modes.items():
        remaining = rounds[len(opening):] if name == "base" else rounds
        if remaining:
            write(name, remaining)
    # Prefer a natural trigger, then a bought trigger for smaller custom samples.
    guided = next(
        (book for rounds in (base, *(items for name, items in modes.items() if name != "base"))
         for book in rounds if any(event["type"] == "hexHourStart" for event in book["events"])),
        base[0],
    )
    write("guided", guided)

    pages = site / "demo-rounds"
    pages.mkdir(exist_ok=True)
    index = {}
    for name, rounds in modes.items():
        prefix = len(opening) if name == "base" else 0
        size = BASE_PAGE_BOOKS if name in {"base", "ante"} else BONUS_PAGE_BOOKS
        index[name] = {"prefix": prefix, "size": size, "ids": [book["id"] for book in rounds]}
        for offset in range(prefix, len(rounds), size):
            page = (offset - prefix) // size
            (pages / f"{name}-{page}.json").write_text(
                json.dumps(rounds[offset:offset + size], separators=(",", ":")), encoding="utf-8",
            )
    (pages / "index.json").write_text(json.dumps(index, separators=(",", ":")), encoding="utf-8")


def open_bonus_sample(reference: dict) -> dict:
    """Record a full-board preview with the SDK while retaining the canonical sample on disk."""
    from studio_math.testing import GameHarness

    harness = GameHarness(DEMO_DIR.parent)
    rows = max(harness.gamestate.backfire_cfg["rows"].values())
    # Override this harness instance only. Base play still uses the five-row reel strips.
    harness.gamestate.stage_rows = lambda: rows
    first_id = 1 + max(book["id"] for books in reference["modes"].values() for book in books)

    def bonus_start(book: dict) -> dict | None:
        return next((event for event in book["events"] if event["type"] == "hexHourStart"), None)

    def record(mode: str, sim: int) -> dict:
        book = harness.play(mode, sim=sim, criteria="freegame")
        return {key: book[key] for key in ("id", "payoutMultiplier", "events")}

    modes = {}
    for mode, books in reference["modes"].items():
        starts = [bonus_start(book) for book in books]
        modes[mode] = [
            record(mode, first_id + i) if start and start["rows"] != rows else book
            for i, (book, start) in enumerate(zip(books, starts, strict=True))
        ]
        if mode in {"base", "ante"} and not any(starts):
            modes[mode].append(record(mode, first_id + len(books)))
    return {**reference, "modes": modes, "note": "Play-money preview. Every Hex Hour spin uses the full board."}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--open-bonus", action="store_true", help="record a play-money preview with the full Hex Hour board")
    options = parser.parse_args()
    spec = load(str(DEMO_DIR.parent))
    reference = DEMO_DIR / "reference-books.json"
    with TemporaryDirectory(prefix="croak-demo-") as temp:
        books_path = reference
        if options.open_bonus:
            books_path = Path(temp) / "open-bonus.json"
            books_path.write_text(json.dumps(open_bonus_sample(json.loads(reference.read_bytes())), separators=(",", ":")), encoding="utf-8")
            os.environ["CROAKMANCER_OPEN_BONUS"] = "1"
        else:
            os.environ.pop("CROAKMANCER_OPEN_BONUS", None)
        try:
            build_demo(
                spec,
                storybook=False,
                out=ARTIFACTS / spec.id / "demo" / spec.id,
                books_path=books_path,
                books_writer=write_croakmancer_books,
            )
        finally:
            os.environ.pop("CROAKMANCER_OPEN_BONUS", None)


if __name__ == "__main__":
    main()
