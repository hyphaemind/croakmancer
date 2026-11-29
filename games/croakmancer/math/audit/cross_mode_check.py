"""Same rules, same strips: a natural 10-spin Hex Hour in the base game and a Bribe the King buy (10 spins,
stage 0, Royal Hoard 0, FR5-FR7) must have the same natural Hex Hour value distribution. This compares the
unweighted (natural, non-wincap) books of both with a two-sample Kolmogorov-Smirnov test and quantiles, then
shows what the optimiser's weights make of each (the distributions players are actually served).

Usage: .venv/Scripts/python.exe games/croakmancer/math/audit/cross_mode_check.py
"""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay_books as rb  # noqa: E402


def rows(mode):
    return [{k: (v if k in ("criteria", "sneeze") else int(v)) for k, v in r.items()}
            for r in csv.DictReader(open(rb.OUT / f"books_{mode}.csv", encoding="utf-8"))]


def ks(a, b):
    a, b = sorted(a), sorted(b)
    i = j = 0
    d = 0.0
    while i < len(a) and j < len(b):
        x = min(a[i], b[j])
        while i < len(a) and a[i] == x:
            i += 1
        while j < len(b) and b[j] == x:
            j += 1
        d = max(d, abs(i / len(a) - j / len(b)))
    n = len(a) * len(b) / (len(a) + len(b))
    lam = (math.sqrt(n) + 0.12 + 0.11 / math.sqrt(n)) * d
    p = 2 * sum((-1) ** (k - 1) * math.exp(-2 * k * k * lam * lam) for k in range(1, 101))
    return d, max(0.0, min(1.0, p))


def quantiles(vals, weights=None, qs=(0.1, 0.25, 0.5, 0.75, 0.9, 0.99)):
    pairs = sorted(zip(vals, weights or [1] * len(vals)))
    W = sum(w for _, w in pairs)
    out, acc, k = [], 0, 0
    for v, w in pairs:
        acc += w
        while k < len(qs) and acc >= qs[k] * W:
            out.append(v / 100)
            k += 1
    return out


def main():
    base = [r for r in rows("base") if r["bonus"] and r["start_fs"] == 10 and r["criteria"] != "wincap"]
    bribe = [r for r in rows("bribe") if r["criteria"] != "wincap"]
    a = [r["free_win"] for r in base]
    b = [r["free_win"] for r in bribe]
    d, p = ks(a, b)
    res = {
        "base_natural_10spin_books": len(a), "bribe_natural_books": len(b),
        "mean_hexhour_x": [sum(a) / len(a) / 100, sum(b) / len(b) / 100],
        "ks_D": d, "ks_p": p,
        "quantiles_unweighted_base10": quantiles(a), "quantiles_unweighted_bribe": quantiles(b),
        "stage_reach_unweighted_base10": [sum(r["end_stage"] >= s for r in base) / len(base) for s in (1, 2, 3)],
        "stage_reach_unweighted_bribe": [sum(r["end_stage"] >= s for r in bribe) / len(bribe) for s in (1, 2, 3)],
        "served_mean_hexhour_x_base10": sum(r["weight"] * r["free_win"] for r in base) / sum(r["weight"] for r in base) / 100,
        "served_mean_payout_x_bribe": sum(r["weight"] * r["payout"] for r in rows("bribe")) / sum(r["weight"] for r in rows("bribe")) / 100,
        "quantiles_served_base10": quantiles(a, [r["weight"] for r in base]),
        "quantiles_served_bribe": quantiles(b, [r["weight"] for r in bribe]),
    }
    for k, v in res.items():
        print(f"{k}: {v}")
    (rb.OUT / "cross_mode.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
