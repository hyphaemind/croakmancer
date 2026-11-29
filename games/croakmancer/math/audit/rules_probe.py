"""Edge-case probes of the live Croakmancer GameState (rules the books exercise rarely or never).

Runs the title's own math code through studio_math.testing.GameHarness on hand-built boards and prints
what the implementation does; AUDIT.md section 1 quotes the output. Probes:
  1. Fireball with no low symbol on the board.
  2. Transmute with no low symbol on the board.
  3. Toad Storm when fewer eligible cells than toads exist (Hexbooks everywhere else).
  4. Meter beyond 9 charges, Royal Hoard doubling exactly once (stage 2), stage rows/min toads.
  5. Dead spin that reaches stage 2: Hoard gets the plates first, then doubles.

Usage: .venv/Scripts/python.exe games/croakmancer/math/audit/rules_probe.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "packages" / "shared-math"))
from studio_math.testing import GameHarness  # noqa: E402

GAME = ROOT / "games" / "croakmancer"


def free_state(h, mode="bribe", stage=0, hoard=0):
    gs = h.gamestate
    h.play(mode, sim=1, criteria="freegame")
    gs.reset_book()
    gs.reset_fs_spin()
    gs.tot_fs, gs.fs = 10, 0
    gs.stage, gs.hoard = stage, hoard
    gs.charges = gs.thresholds[stage] if stage else 0
    gs.set_rows(gs.stage_rows())
    gs.draw_stage_board()
    gs.book.events.clear()
    return gs


def fill(gs, pattern):
    rows = len(gs.board[0])
    for r in range(6):
        for k in range(rows):
            gs.board[r][k] = gs.create_symbol(pattern(r, k))
    gs.get_special_symbols_on_board()


def main():
    h = GameHarness(GAME)
    # 1
    gs = free_state(h)
    fill(gs, lambda r, k: ["H1", "H2", "H3", "H4", "H5"][(r + k) % 5])
    gs.cast_fireball("hexWheel")
    print("1 fireball, no lows:", [(e["type"], e.get("positions")) for e in gs.book.events])
    # 2
    gs = free_state(h)
    fill(gs, lambda r, k: ["H1", "H2", "H3", "H4", "H5"][(r + k) % 5])
    gs.cast_transmute("hexWheel", gs.mech_cfg("hex_wheel"))
    e = gs.book.events[-1]
    print("2 transmute, no lows:", e["spell"], "positions", e["positions"], "transmute", e["transmute"])
    # 3
    gs = free_state(h, stage=3)
    fill(gs, lambda r, k: "L1" if (r, k) == (0, 0) else "S")
    cfg = dict(gs.mech_cfg("hex_wheel"))
    cfg["toad_count"] = {4: 1}
    gs.cast_toad_storm("hexWheel", cfg)
    d = gs.book.events[-1]
    print("3 toad storm, 1 eligible cell, stage 3 (minimum 2):", len(d["toads"]), "toad(s), minimum field", d["minimum"])
    # 4
    gs = free_state(h, stage=0, hoard=7)
    trail = []
    for _ in range(12):
        gs.spin_dead = True
        gs.charge_meter()
        trail.append((gs.charges, gs.stage, gs.stage_rows(), gs.tot_fs, gs.hoard, gs.min_toads()))
    print("4 meter (charges, stage, rows, spins, hoard, min toads) per dead spin:", trail)
    print("  stageUp events:", [(x["stage"], x["hoardDoubled"], x["hoard"]) for x in gs.book.events if x["type"] == "stageUp"],
          "meterCharge events:", sum(1 for x in gs.book.events if x["type"] == "meterCharge"))
    # 5
    gs = free_state(h, stage=1, hoard=4)
    gs.charges = 5
    gs.spin_dead = True
    gs.hoard += 10          # what resolve_toads does on a dead spin with plates 10, before charge_meter
    gs.charge_meter()
    up = [x for x in gs.book.events if x["type"] == "stageUp"][0]
    print("5 dead spin with plates 10 reaching stage 2 from Hoard 4:", "hoard after", up["hoard"],
          "(= (4 + 10) x 2)" if up["hoard"] == 28 else "")


if __name__ == "__main__":
    main()
