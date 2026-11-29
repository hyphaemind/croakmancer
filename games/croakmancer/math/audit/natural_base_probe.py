"""Independent natural simulation of the Croakmancer base spin (audit; no game code, no SDK).

Draws BR0 boards with uniform stops, applies Royal Sneeze (5%, Fireball/Transmute 1:1) and scatter pays with
SDK-order padded tumbles, using the same independent board model as replay_books.py. Measures what the
published books cannot show because the SDK's criteria sampling shapes them:
  * natural Hex Hour trigger rate and the 4/5/6+ split, including triggers completed by tumble/Fireball
    Hexbooks (initial reveal < 4, final board >= 4);
  * natural base-spin RTP and hit rate (spin wins only, no bonus value);
  * the exact Royal Sneeze increment: every board is evaluated without a spell, with Fireball and with
    Transmute, so the increment is paired (no sampling noise from different boards).

Usage: .venv/Scripts/python.exe games/croakmancer/math/audit/natural_base_probe.py [--spins 4000000]
Writes out/natural_base_probe.json.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay_books as rb  # noqa: E402  (independent model: paytable + strips only)

PREMIUM_W = {"H1": 1, "H2": 2, "H3": 3, "H4": 4, "H5": 5}   # brief/GDD transmute weights
SNEEZE = 0.05


def evaluate(board, top, pos, strip, rows=5):
    """Scatter pays with SDK padded tumbles; returns (win cents, final board)."""
    board = [list(c) for c in board]
    top, pos = list(top), list(pos)
    win = 0
    while True:
        counts = {}
        for r in range(6):
            for k in range(rows):
                counts.setdefault(board[r][k], []).append((r, k))
        hits = {s: c for s, c in counts.items() if s in rb.PAYING and len(c) >= 8}
        if not hits:
            return win, board
        for s, c in hits.items():
            win += PAY[s][len(c)]
        gone = {cell for c in hits.values() for cell in c}
        board, top, pos = tumble(board, top, pos, strip, gone, rows)


def tumble(board, top, pos, strip, gone, rows=5):
    nb, nt, np_ = [], [], []
    for r in range(6):
        n = sum(1 for (rr, _) in gone if rr == r)
        if n == 0:
            nb.append(board[r]); nt.append(top[r]); np_.append(pos[r])
            continue
        L, p = len(strip[r]), pos[r]
        new = [strip[r][(p - n - 1 + j) % L] for j in range(n)]
        keep = [board[r][k] for k in range(rows) if (r, k) not in gone]
        nb.append(new[1:] + [top[r]] + keep)
        nt.append(new[0]); np_.append(p - n)
    return nb, nt, np_


def fireball(board, top, pos, strip):
    gone = {(r, k) for r in range(6) for k in range(5) if board[r][k] in rb.LOWS}
    if not gone:
        return board, top, pos
    return tumble(board, top, pos, strip, gone)


def transmute(board, rng):
    present = sorted({s for c in board for s in c} & rb.LOWS)
    low = rng.choice(present or sorted(rb.LOWS))
    prem = rng.choices(list(PREMIUM_W), weights=list(PREMIUM_W.values()))[0]
    return [[prem if s == low else s for s in c] for c in board]


def scount(board):
    return sum(1 for c in board for s in c if s == "S")


def work(args):
    seed, n = args
    rng = random.Random(seed)
    strip = STRIPS
    c = Counter()
    for _ in range(n):
        pos = [rng.randrange(len(strip[r])) for r in range(6)]
        board = [[strip[r][(pos[r] + k) % len(strip[r])] for k in range(5)] for r in range(6)]
        top = [strip[r][(pos[r] - 1) % len(strip[r])] for r in range(6)]
        s0 = scount(board)
        w0, f0 = evaluate(board, top, pos, strip)
        b1, t1, p1 = fireball(board, top, pos, strip)
        wf, ff = evaluate(b1, t1, p1, strip)
        wt, ft = evaluate(transmute(board, rng), top, pos, strip)
        s_ns, s_fb, s_tm = scount(f0), scount(ff), scount(ft)
        c["spins"] += 1
        c[f"reveal_S_{min(s0, 7)}"] += 1
        # natural spin (sneeze drawn with its probability)
        r = rng.random()
        if r < SNEEZE / 2:
            w, s1 = wf, s_fb
        elif r < SNEEZE:
            w, s1 = wt, s_tm
        else:
            w, s1 = w0, s_ns
        c["win_natural"] += w
        c["hit_natural"] += w > 0
        if s1 >= 4:
            c["trigger"] += 1
            c[f"trigger_S_{min(s1, 6)}"] += 1
            c["trigger_after_tumble"] += s0 < 4
            c["trigger_win"] += w
        else:
            c["no_trigger_win"] += w
            c["no_trigger_spins"] += 1
            c["no_trigger_hits"] += w > 0
        # paired sneeze increments (exact expectation over the drawn boards)
        c["win_nospell"] += w0
        c["win_fireball"] += wf
        c["win_transmute"] += wt
        c["trig_nospell"] += s_ns >= 4
        c["trig_fireball"] += s_fb >= 4
        c["trig_transmute"] += s_tm >= 4
        c["trig_nospell_after_tumble"] += (s_ns >= 4 and s0 < 4)
    return c


def init():
    global PAY, STRIPS
    PAY = rb.load_paytable()
    STRIPS = rb.load_reels()["BR0"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spins", type=int, default=4_000_000)
    ap.add_argument("--workers", type=int, default=11)
    a = ap.parse_args()
    t0 = time.time()
    per = 50_000
    jobs = [(1000 + i, per) for i in range(a.spins // per)]
    tot = Counter()
    with Pool(a.workers, init) as pool:
        for c in pool.imap_unordered(work, jobs):
            tot.update(c)
    n = tot["spins"]
    res = {
        "spins": n,
        "seconds": round(time.time() - t0, 1),
        "base_spin_rtp_natural": tot["win_natural"] / 100 / n,
        "base_spin_hit_rate_1_in": n / tot["hit_natural"],
        "base_spin_rtp_without_trigger_rounds": tot["no_trigger_win"] / 100 / n,
        "trigger_1_in": n / tot["trigger"],
        "trigger_split": {k: tot[f"trigger_S_{k}"] / tot["trigger"] for k in (4, 5, 6)},
        "trigger_completed_by_tumble_or_fireball_share": tot["trigger_after_tumble"] / tot["trigger"],
        "trigger_completed_by_tumble_only_share_no_spell": tot["trig_nospell_after_tumble"] / tot["trig_nospell"],
        "reveal_S_distribution": {k: tot[f"reveal_S_{k}"] / n for k in range(8) if tot[f"reveal_S_{k}"]},
        "sneeze_increment_rtp": SNEEZE * (0.5 * (tot["win_fireball"] - tot["win_nospell"])
                                          + 0.5 * (tot["win_transmute"] - tot["win_nospell"])) / 100 / n,
        "fireball_spin_value_x": tot["win_fireball"] / 100 / n,
        "transmute_spin_value_x": tot["win_transmute"] / 100 / n,
        "nospell_spin_value_x": tot["win_nospell"] / 100 / n,
        "trigger_rate_nospell_1_in": n / tot["trig_nospell"],
        "trigger_rate_fireball_1_in": n / max(1, tot["trig_fireball"]),
        "trigger_rate_transmute_1_in": n / max(1, tot["trig_transmute"]),
        "raw": dict(tot),
    }
    rb.OUT.mkdir(exist_ok=True)
    (rb.OUT / "natural_base_probe.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    for k, v in res.items():
        if k != "raw":
            print(f"{k}: {v}")


if __name__ == "__main__":
    main()
