import hashlib
import json
from pathlib import Path

from games.croakmancer.demo.build import write_croakmancer_books


def test_recorded_sample_matches_published_checksums(tmp_path: Path):
    source = Path(__file__).resolve().parents[1] / "demo"
    books = json.loads((source / "reference-books.json").read_bytes())
    expected = json.loads((source / "fixture-checksums.json").read_bytes())
    write_croakmancer_books(tmp_path, books)
    actual = {file.name: hashlib.sha256(file.read_bytes()).hexdigest()
              for file in (tmp_path / "demo").iterdir()}
    assert actual == expected

    pages = tmp_path / "demo-rounds"
    index = json.loads((pages / "index.json").read_bytes())
    for mode, rounds in books["modes"].items():
        entry = index[mode]
        restored = rounds[:entry["prefix"]]
        for page, _ in enumerate(range(entry["prefix"], len(rounds), entry["size"])):
            restored += json.loads((pages / f"{mode}-{page}.json").read_bytes())
        assert restored == rounds
        assert entry["ids"] == [book["id"] for book in rounds]


def test_demo_chunks_reassemble_without_changing_books(tmp_path: Path):
    def book(number, events=None):
        return {"id": number, "payoutMultiplier": 123, "events": events or [{"type": "reveal", "index": 0}]}

    base = [book(i) for i in range(20)]
    base.append(book(20, [{"type": "hexHourStart", "index": 0}]))
    books = {"modeCosts": {"base": 1, "ante": 1.25}, "modes": {"base": base, "ante": [book(100), book(100)]}}
    write_croakmancer_books(tmp_path, books)

    def read(name):
        return json.loads((tmp_path / "demo" / f"{name}.json").read_bytes())

    start = read("start")
    assert list(start["modeCosts"].items()) == list(books["modeCosts"].items())
    assert start["counts"] == {"base": 21, "ante": 2}
    assert 0 < len(start["base"]) < len(base)
    assert start["base"] + read("base") == base
    assert read("ante") == books["modes"]["ante"]
    assert read("guided") == base[-1]
    assert not (tmp_path / "demo" / "books.json").exists()
