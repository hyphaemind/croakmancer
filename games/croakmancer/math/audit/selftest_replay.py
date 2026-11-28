"""Mutation self-test for replay_books.py: corrupt real books in targeted ways and require that the
independent checker rejects every corrupted copy (and accepts every original).

Usage: .venv/Scripts/python.exe games/croakmancer/math/audit/selftest_replay.py
"""

from __future__ import annotations

import copy
import io
import json
import sys
from collections import Counter
from pathlib import Path

import zstandard

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay_books as rb  # noqa: E402


def first_books(mode, n):
    out = []
    lut = rb.read_lut(mode)
    with open(rb.PUBLISH / f"books_{mode}.jsonl.zst", "rb") as fh:
        reader = io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(fh), encoding="utf-8")
        for i, line in enumerate(reader):
            if i >= n:
                break
            out.append((i, json.loads(line), lut[i]))
    return out


def find(ev, typ, pred=lambda e: True):
    for e in ev:
        if e["type"] == typ and pred(e):
            return e
    return None


def mutations(book):
    """Yield (name, mutated book) for every mutation that applies to this book."""
    def mut(name, fn):
        b = copy.deepcopy(book)
        if fn(b) is not False:
            return name, b
        return None

    def win_amount(b):
        e = find(b["events"], "winInfo")
        if not e:
            return False
        e["wins"][0]["win"] += 10
        e["totalWin"] += 10

    def new_symbol(b):
        e = find(b["events"], "tumbleBoard", lambda e: any(len(c) > 1 for c in e["newSymbols"]))
        if not e:
            return False
        col = next(c for c in e["newSymbols"] if len(c) > 1)
        col[1]["name"] = "H1" if col[1]["name"] != "H1" else "L5"

    def reveal_cell(b):
        e = find(b["events"], "reveal", lambda e: e["gameType"] == "freegame")
        if not e:
            return False
        c = e["board"][2][3]
        c["name"] = "H1" if c["name"] != "H1" else "L4"

    def plate(b):
        e = find(b["events"], "toadMultiply")
        if not e:
            return False
        e["toads"][0]["plate"] = 100 if e["toads"][0]["plate"] != 100 else 50

    def hoard(b):
        e = find(b["events"], "toadToPond")
        if not e:
            return False
        e["hoard"] += 1

    def mult_win(b):
        e = find(b["events"], "toadMultiply")
        if not e:
            return False
        e["win"] += 100

    def stage(b):
        e = find(b["events"], "stageUp")
        if not e:
            return False
        e["totalFs"] += 1

    def meter(b):
        e = find(b["events"], "meterCharge")
        if not e:
            return False
        e["charges"] += 1

    def payout(b):
        b["payoutMultiplier"] += 10

    def drop_retrigger(b):
        ev = b["events"]
        idx = next((i for i, e in enumerate(ev) if e["type"] == "freeSpinRetrigger"), None)
        if idx is None:
            return False
        del ev[idx]
        for i, e in enumerate(ev):
            e["index"] = i

    def spins(b):
        e = find(b["events"], "freeSpinTrigger")
        if not e:
            return False
        e["totalFs"] += 1

    def toad_pos(b):
        e = find(b["events"], "toadDrop")
        if not e:
            return False
        t = e["toads"][0]
        t["reel"] = (t["reel"] + 1) % 6

    def schema_extra(b):
        e = find(b["events"], "spellCast")
        if not e:
            return False
        e["extra"] = 1

    def explode(b):
        e = find(b["events"], "tumbleBoard", lambda e: len(e["explodingSymbols"]) > 1)
        if not e:
            return False
        e["explodingSymbols"].pop()

    for name, fn in [("win_amount", win_amount), ("new_symbol", new_symbol), ("reveal_cell", reveal_cell),
                     ("plate", plate), ("hoard", hoard), ("mult_win", mult_win), ("stage_spins", stage),
                     ("meter", meter), ("payout", payout), ("drop_retrigger", drop_retrigger), ("spins", spins),
                     ("toad_pos", toad_pos), ("schema_extra", schema_extra), ("explode", explode)]:
        m = mut(name, fn)
        if m:
            yield m


def main():
    rb.init_worker()
    caught, missed, applied, originals_ok = Counter(), [], Counter(), 0
    for mode in ("base", "bribe", "backfire"):
        for lineno, book, (lid, w, p) in first_books(mode, 300):
            line = json.dumps(book)
            rows, fails, _ = rb.check_chunk((mode, [(lineno, line, (lid, w, p))]))
            if fails:
                print("ORIGINAL FAILED", mode, lineno, fails)
                sys.exit(1)
            originals_ok += 1
            for name, mb in mutations(book):
                applied[name] += 1
                # the payout mutation keeps the csv value so the cross-check must catch it
                rows, fails, _ = rb.check_chunk((mode, [(lineno, json.dumps(mb), (lid, w, p))]))
                if fails:
                    caught[name] += 1
                else:
                    missed.append((mode, lineno, name))
    print(f"originals accepted: {originals_ok}")
    for name in applied:
        print(f"  mutation {name:15s} applied {applied[name]:5d}  caught {caught[name]:5d}")
    print(f"missed: {len(missed)} {missed[:10]}")
    sys.exit(1 if missed else 0)


if __name__ == "__main__":
    main()
