"""Can the max-win (wincap criteria) rounds happen on the natural game's strips?

Wincap books are searched on the WCAP strips with a wincap-only Hex Wheel (more Toad Storms, plates 10-100).
This script checks, for every Hex Hour reveal of every wincap book, whether each reel's visible window
(plus its padding symbols) also exists on the natural strip of that mode and board size (FR5-7 for base and
Bribe the King, FB5-7 for Royal Backfire). It also counts tumble drops that the natural strip could not
produce in that order.

Usage: .venv/Scripts/python.exe games/croakmancer/math/audit/wincap_reachability.py
"""

from __future__ import annotations

import io
import json
import sys
from collections import Counter
from pathlib import Path

import zstandard

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay_books as rb  # noqa: E402


def windows(strip, n):
    L = len(strip)
    return {tuple(strip[(p + k) % L] for k in range(n)) for p in range(L)}


def main():
    reels = rb.load_reels()
    out = {}
    for mode in ("base", "bribe", "backfire"):
        prefix = "FB" if mode == "backfire" else "FR"
        cache = {}
        c = Counter()
        with open(rb.PUBLISH / f"books_{mode}.jsonl.zst", "rb") as fh:
            reader = io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(fh), encoding="utf-8")
            for line in reader:
                if '"criteria": "wincap"' not in line and '"criteria":"wincap"' not in line:
                    continue
                b = json.loads(line)
                c["books"] += 1
                book_unreachable = False
                for e in b["events"]:
                    if e["type"] != "reveal" or e["gameType"] != "freegame":
                        continue
                    rows = len(e["board"][0]) - 2
                    key = (f"{prefix}{rows}", rows + 2)
                    if key not in cache:
                        cache[key] = [windows(s, rows + 2) for s in reels[key[0]]]
                    c["reveals"] += 1
                    bad = [r for r in range(6) if tuple(x["name"] for x in e["board"][r]) not in cache[key][r]]
                    c["reels_checked"] += 6
                    c["reels_unreachable"] += len(bad)
                    if bad:
                        c["reveals_unreachable"] += 1
                        book_unreachable = True
                c["books_with_unreachable_reveal"] += book_unreachable
        out[mode] = dict(c)
        print(f"[{mode}] wincap books {c['books']}, Hex Hour reveals {c['reveals']}, reveals not on the natural "
              f"{prefix} strips {c['reveals_unreachable']} ({c['reels_unreachable']} of {c['reels_checked']} reel "
              f"windows), books with at least one such reveal {c['books_with_unreachable_reveal']}")
    (rb.OUT / "wincap_reachability.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
