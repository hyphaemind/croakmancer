"""Add Backfire stage 2 / stage 3 rounds to the frontend fixtures (run right after `studio fixtures`).

    scripts/studio fixtures croakmancer
    .venv/Scripts/python games/croakmancer/math/stage_fixtures.py

The shared exporter (packages/studio-cli/studio_cli/fixtures.py) picks one book per payout category, so a
board-growth round is included only by chance. This script scans the same publish files and appends, per
mode, the first non-wincap book that reaches stage 2 (6x6 board) and stage 3 (6x7 board), labelled
`stage2` / `stage3`, then regenerates the Storybook stories with the shared writer. Real SDK books only;
nothing is edited. Candidate for packages/: a per-title "required labels" hook in the shared exporter.

Math 0.4.0: per mode it also appends `rules040`, the first non-wincap round that shows every new Hex Hour rule
that mode can produce: a Double Hex (two spellCast with combo), a guaranteed Toad Storm after a stage-up
(or the opening one), a Royal Hoard cash-out (hoardPayout) and, in Toadpocalypse Now, the Crown Toad crowned
and held. When no single round in the sample has all of them, one round per missing feature is added
(`doubleHex`, `guaranteedToadStorm`, `hoardPayout`, `crownToad`).
"""

from __future__ import annotations

import json
from pathlib import Path

from studio_cli.fixtures import _strip, write_stories
from studio_math.publish_validator import iter_jsonl_zst
from studio_schemas.game_schema import load_game

GAME = Path(__file__).resolve().parents[1]
PUBLISH = GAME / "math" / "croakmancer" / "library" / "publish_files"
TARGET = GAME / "frontend" / "src" / "fixtures" / "books.json"


def max_stage(book: dict) -> int:
    stages = [e["stage"] for e in book["events"] if e["type"] in ("hexHourStart", "stageUp")]
    return max(stages, default=0)


LABELS = ("stage2", "stage3", "rules040", "doubleHex", "guaranteedToadStorm", "hoardPayout", "crownToad")


def features(book: dict) -> set[str]:
    ev = book["events"]
    out = set()
    if any(e["type"] == "spellCast" and e.get("combo") for e in ev):
        out.add("doubleHex")
    if any(e["type"] == "spellCast" and e.get("guaranteed") for e in ev):
        out.add("guaranteedToadStorm")
    if any(e["type"] == "hoardPayout" for e in ev):
        out.add("hoardPayout")
    phases = {e["phase"] for e in ev if e["type"] == "crownToad"}
    if {"crowned", "held"} <= phases:
        out.add("crownToad")
    return out


def wanted_features(mode: str) -> set[str]:
    want = {"doubleHex", "guaranteedToadStorm", "hoardPayout"}
    if mode == "toadpocalypse":
        want.add("crownToad")
    return want


def main() -> int:
    fixtures = json.loads(TARGET.read_text(encoding="utf-8"))
    index = json.loads((PUBLISH / "index.json").read_text(encoding="utf-8"))
    spec = load_game(GAME)
    for mode in index["modes"]:
        name = mode["name"]
        entries = [e for e in fixtures["modes"].get(name, []) if e["label"] not in LABELS]
        freegame = spec.data["math"]["bet_modes"][name]["distributions"]["freegame"]
        start_stage = (freegame.get("extra") or {}).get("hex_hour", {}).get("stage", 0)
        # Stages only advance. A buy that starts at stage 3 cannot end at stage 2.
        wanted = dict.fromkeys(stage for stage in (2, 3) if stage >= start_stage)
        need = wanted_features(name)
        combined, single = None, {f: None for f in need}
        taken = {e["book"]["id"] for e in entries}  # prefer rounds not already used by another label
        for raw in iter_jsonl_zst(PUBLISH / mode["events"]):
            book = json.loads(raw)
            if book["id"] in taken or book.get("criteria") == "wincap" or any(e["type"] == "wincap" for e in book["events"]):
                continue
            stage = max_stage(book)
            # stage2 = a round whose highest stage is exactly 2 (6x6), stage3 = reaches 6x7
            if stage in wanted and wanted[stage] is None:
                wanted[stage] = book
            have = features(book)
            if combined is None and need <= have and len(raw) < 400_000:
                combined = book
            for f in have & need:
                if single[f] is None and len(raw) < 400_000:
                    single[f] = book
            if all(wanted.values()) and combined is not None:
                break
        for stage, book in wanted.items():
            if book is None:
                print(f"[{mode['name']}] no non-wincap book reaches stage {stage} in this sample")
                continue
            entries.append({"label": f"stage{stage}", "book": _strip(book)})
            print(f"[{mode['name']}] stage{stage}: book {book['id']} payout {book['payoutMultiplier'] / 100:,.2f}x")
        if combined is not None:
            entries.append({"label": "rules040", "book": _strip(combined)})
            print(f"[{mode['name']}] rules040: book {combined['id']} payout {combined['payoutMultiplier'] / 100:,.2f}x "
                  f"features {sorted(features(combined))}")
        else:
            for f, book in single.items():
                if book is None:
                    print(f"[{mode['name']}] no non-wincap book with {f} in this sample")
                    continue
                entries.append({"label": f, "book": _strip(book)})
                print(f"[{mode['name']}] {f}: book {book['id']} payout {book['payoutMultiplier'] / 100:,.2f}x")
        fixtures["modes"][mode["name"]] = entries
    for entry_list in fixtures["modes"].values():
        for entry in entry_list:
            for e in entry["book"]["events"]:
                fixtures["eventExamples"].setdefault(e["type"], e)
    TARGET.write_text(json.dumps(fixtures, separators=(",", ":")), encoding="utf-8")
    write_stories(spec, fixtures)
    print(f"wrote {TARGET}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
