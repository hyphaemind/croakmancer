"""Scratch: Royal Sneeze outcome probe on natural BR0 boards (independent audit model, paired boards).

For each drawn board: no spell, Fireball, Transmute (random low present, current rule), Transmute (most common
low on the board, candidate rule), Fireball then Transmute (candidate double spell). Reports per-spell spin
value, share of spins paying more than the bet, trigger share. Usage: python sneeze_probe.py [spins]
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

AUDIT = Path("C:/Users/Garza/stake-slot-studio/games/croakmancer/math/audit")
sys.path.insert(0, str(AUDIT))
import natural_base_probe as nb  # noqa: E402
import replay_books as rb  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"
PREM = nb.PREMIUM_W


def transmute_most_common(board, rng):
    c = Counter(s for col in board for s in col if s in rb.LOWS)
    if not c:
        return board
    top = max(c.values())
    low = rng.choice(sorted(s for s, v in c.items() if v == top))
    prem = rng.choices(list(PREM), weights=list(PREM.values()))[0]
    return [[prem if s == low else s for s in col] for col in board]


def work(args):
    seed, n = args
    nb.init()
    strip = nb.STRIPS
    rng = random.Random(seed)
    c = Counter()
    for _ in range(n):
        pos = [rng.randrange(len(strip[r])) for r in range(6)]
        board = [[strip[r][(pos[r] + k) % len(strip[r])] for k in range(5)] for r in range(6)]
        top = [strip[r][(pos[r] - 1) % len(strip[r])] for r in range(6)]
        res = {}
        w0, f0 = nb.evaluate(board, top, pos, strip)
        res["none"] = (w0, f0)
        b1, t1, p1 = nb.fireball(board, top, pos, strip)
        res["fireball"] = nb.evaluate(b1, t1, p1, strip)
        res["transmute"] = nb.evaluate(nb.transmute(board, rng), top, pos, strip)
        res["transmute_top"] = nb.evaluate(transmute_most_common(board, rng), top, pos, strip)
        res["fire_then_trans"] = nb.evaluate(transmute_most_common(b1, rng), t1, p1, strip)
        c["n"] += 1
        for k, (w, fb) in res.items():
            c[f"{k}_win"] += w
            c[f"{k}_gt1"] += w > 100
            c[f"{k}_gt5"] += w > 500
            c[f"{k}_any"] += w > 0
            c[f"{k}_trig"] += nb.scount(fb) >= 4
    return c


if __name__ == "__main__":
    spins = int(sys.argv[1]) if len(sys.argv) > 1 else 400_000
    per = 20_000
    tot = Counter()
    with Pool(10) as p:
        for c in p.imap_unordered(work, [(77 + i, per) for i in range(spins // per)]):
            tot.update(c)
    n = tot["n"]
    out = {"spins": n}
    for k in ("none", "fireball", "transmute", "transmute_top", "fire_then_trans"):
        out[k] = {
            "spin_value_x": tot[f"{k}_win"] / 100 / n,
            "increment_x": (tot[f"{k}_win"] - tot["none_win"]) / 100 / n,
            "p_any_win": tot[f"{k}_any"] / n,
            "p_win_gt_1x": tot[f"{k}_gt1"] / n,
            "p_win_gt_5x": tot[f"{k}_gt5"] / n,
            "p_trigger": tot[f"{k}_trig"] / n,
        }
    cur = 0.5 * out["fireball"]["increment_x"] + 0.5 * out["transmute"]["increment_x"]
    out["current_mix_increment_per_sneeze_x"] = cur
    out["current_sneeze_rtp_points_at_5pct"] = 100 * 0.05 * cur
    for k in ("transmute_top", "fire_then_trans"):
        out[f"chance_for_same_rtp_{k}"] = 0.05 * cur / out[k]["increment_x"]
    mix = 0.5 * out["fireball"]["increment_x"] + 0.5 * out["transmute_top"]["increment_x"]
    out["chance_for_same_rtp_fireball_plus_transmute_top_mix"] = 0.05 * cur / mix
    out["fireball_transmute_top_mix_p_gt1x"] = 0.5 * out["fireball"]["p_win_gt_1x"] + 0.5 * out["transmute_top"]["p_win_gt_1x"]
    out["current_mix_p_gt1x"] = 0.5 * out["fireball"]["p_win_gt_1x"] + 0.5 * out["transmute"]["p_win_gt_1x"]
    (OUT / "sneeze_probe.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
