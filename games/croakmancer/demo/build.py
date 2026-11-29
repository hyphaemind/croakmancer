"""Build the recorded Croakmancer demo with its on-demand fixture layout."""

from __future__ import annotations

import json
from pathlib import Path

from studio_cli.demo import build_demo
from studio_cli.registry import ARTIFACTS, StudioError, load

DEMO_DIR = Path(__file__).resolve().parent
OPENING_BASE_BOOKS = 16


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


def main() -> None:
    spec = load(str(DEMO_DIR.parent))
    build_demo(
        spec,
        storybook=False,
        out=ARTIFACTS / spec.id / "demo" / spec.id,
        books_path=DEMO_DIR / "reference-books.json",
        books_writer=write_croakmancer_books,
    )


if __name__ == "__main__":
    main()
