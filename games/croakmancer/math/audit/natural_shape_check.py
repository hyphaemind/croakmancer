"""Natural bonus shape check (math 0.3.0, EXCITEMENT_PASS.md proposal 1).

For the base-triggered Hex Hour and for each bought bonus, compare the distribution players are served (books
at their lookup weights) with the natural one (the same books unweighted, i.e. the simulator's raw output
before the optimiser) and apply the owner's acceptance targets:

  quantiles 10/25/50/75/90% within +-15% of natural, 99% within +-25%, mean by end stage within +-15%,
  share of bonuses under 20x within 1 percentage point.

Bonus books: base = books that enter Hex Hour (value = Hex Hour win as paid); buys = every book (value =
total payout). Served includes the max-win books at their weight; natural uses the `freegame` criteria only
(the wincap criteria is forced onto dedicated reels and has no natural rate). Mode-level figures (RTP, Hex
Hour frequency, base hit rate, base spin RTP, max-win odds) are printed alongside.

Inputs: out/books_<mode>.csv from replay_books.py (ids, payouts and weights asserted against the lookup
tables). `--lut-dir DIR` reads the weights from DIR/lookUpTable_<mode>_0.csv instead (same books, e.g. the
previous production run's tables) to show the before/after.

Usage: .venv/Scripts/python.exe games/croakmancer/math/audit/natural_shape_check.py [--lut-dir DIR] [--tag T]
Writes out/natural_shape[_T].json and prints the acceptance table. Exit 1 if a target is missed.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay_books as rb  # noqa: E402

QS = (0.1, 0.25, 0.5, 0.75, 0.9, 0.99)
TOL_Q = (0.15, 0.15, 0.15, 0.15, 0.15, 0.25)
TOL_STAGE = 0.15
TOL_LT20 = 0.01
LABEL = {"base": "Base Hex Hour", "ante": "Royal Petition (ante) Hex Hour", "bribe": "Bribe the King",
         "backfire": "Royal Backfire", "decree": "Royal Decree", "toadpocalypse": "Toadpocalypse Now"}
MODES = ("base", "ante", "bribe", "backfire", "decree", "toadpocalypse")
BASE_LIKE = {"base", "ante"}


def load(mode, lut_dir):
    rows = list(csv.DictReader(open(rb.OUT / f"books_{mode}.csv", encoding="utf-8")))
    if lut_dir:
        lut = []
        for line in (Path(lut_dir) / f"lookUpTable_{mode}_0.csv").read_text(encoding="ascii").splitlines():
            a, w, p = line.split(",")
            lut.append((int(a), int(w), int(p)))
    else:
        lut = rb.read_lut(mode)
    assert len(rows) == len(lut), (mode, len(rows), len(lut))
    out = []
    for r, (i, w, p) in zip(rows, lut):
        assert int(r["id"]) == i and int(r["payout"]) == p
        if not lut_dir:
            assert int(r["weight"]) == w
        out.append({"id": i, "w": w, "payout": p, "criteria": r["criteria"], "bonus": int(r["bonus"]),
                    "free_win": int(r["free_win"]), "base_win": int(r["base_win"]),
                    "end_stage": int(r["end_stage"])})
    return out


def wq(pairs, qs=QS):
    pairs = sorted(pairs)
    tot = sum(w for _, w in pairs)
    out, acc, k = [], 0, 0
    for v, w in pairs:
        acc += w
        while k < len(qs) and acc >= qs[k] * tot:
            out.append(v)
            k += 1
    return out


def shape(rs, value, weight, cost):
    pairs = [(value(r), weight(r)) for r in rs]
    tot = sum(w for _, w in pairs)
    st = defaultdict(lambda: [0.0, 0])
    for r, (v, w) in zip(rs, pairs):
        st[r["end_stage"]][0] += v * w
        st[r["end_stage"]][1] += w
    return {
        "bonuses": len(rs),
        "mean": sum(v * w for v, w in pairs) / tot,
        "quantiles": wq(pairs),
        "under_20x": sum(w for v, w in pairs if v < 20) / tot,
        "ge_500x": sum(w for v, w in pairs if v >= 500) / tot,
        "below_cost": sum(w for v, w in pairs if v < cost) / tot if cost > 1 else None,
        # volatility per price (buys): std / cost, share returning more than 2x / 5x / 10x the price,
        # median / price, 99% and 99.9% quantiles
        "std_per_cost": (sum(w * v * v for v, w in pairs) / tot - (sum(v * w for v, w in pairs) / tot) ** 2) ** 0.5 / cost,
        "gt_price": {k: sum(w for v, w in pairs if v > k * cost) / tot for k in (2, 5, 10)},
        "median_per_price": wq(pairs)[2] / cost,
        "q999": wq(pairs, (0.999,))[0],
        "stage_mean": {k: st[k][0] / st[k][1] for k in sorted(st)},
        "stage_share": {k: st[k][1] / tot for k in sorted(st)},
        "stage_reach_1_in": {s: tot / sum(st[k][1] for k in st if k >= s) for s in (1, 2, 3)
                             if sum(st[k][1] for k in st if k >= s)},
    }


def mode_figures(mode, rs, cost):
    W = sum(r["w"] for r in rs)
    f = {"rtp": sum(r["w"] * r["payout"] for r in rs) / W / 100 / cost}
    wc = sum(r["w"] for r in rs if r["payout"] >= rb.CAP)
    f["max_win_1_in"] = W / wc if wc else None
    if mode in BASE_LIKE:
        f["hit_1_in"] = W / sum(r["w"] for r in rs if r["payout"] > 0)
        f["hex_hour_1_in"] = W / sum(r["w"] for r in rs if r["bonus"])
        f["rtp_base_spins"] = sum(r["w"] * r["payout"] for r in rs if not r["bonus"]) / W / 100
        f["rtp_hex_hour_books"] = sum(r["w"] * r["payout"] for r in rs if r["bonus"]) / W / 100
        # base game spins without Hex Hour (the basegame fence is re-optimised in every run)
        nb = [r for r in rs if not r["bonus"]]
        Wb = sum(r["w"] for r in nb)
        f["spins_no_bonus_share"] = Wb / W
        for lo in (100, 500, 1000, 2000):
            f[f"no_bonus_win_gt_{lo // 100}x"] = sum(r["w"] for r in nb if r["payout"] > lo) / Wb
        f["no_bonus_win_median_of_wins_x"] = wq([(r["payout"] / 100, r["w"]) for r in nb if r["payout"] > 0])[2]
    return f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lut-dir")
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    res, all_ok = {}, True
    modes = [m for m in MODES if (rb.OUT / f"books_{m}.csv").exists()]
    for mode in modes:
        cost = rb.MODE_COST[mode]
        rs = load(mode, a.lut_dir)
        if mode in BASE_LIKE:
            bonus = [r for r in rs if r["bonus"]]
            # Hex Hour win as paid: the round payout minus the triggering spin's win (capped at 10,000x;
            # `free_win` in the replay CSV is the uncapped sum, larger than the cap in max-win books)
            value = lambda r: (r["payout"] - r["base_win"]) / 100  # noqa: E731
        else:
            bonus = rs
            value = lambda r: r["payout"] / 100  # noqa: E731
        nat = shape([r for r in bonus if r["criteria"] == "freegame"], value, lambda r: 1, cost)
        srv = shape(bonus, value, lambda r: r["w"], cost)
        qdev = [s / n - 1 for s, n in zip(srv["quantiles"], nat["quantiles"])]
        sdev = {k: srv["stage_mean"][k] / nat["stage_mean"][k] - 1 for k in nat["stage_mean"]}
        checks = {
            "quantiles": all(abs(d) <= t for d, t in zip(qdev, TOL_Q)),
            "stage_means": all(abs(d) <= TOL_STAGE for d in sdev.values()),
            "under_20x": abs(srv["under_20x"] - nat["under_20x"]) <= TOL_LT20,
        }
        ok = all(checks.values())
        all_ok &= ok
        res[mode] = {"natural": nat, "served": srv, "quantile_dev": qdev, "stage_mean_dev": sdev,
                     "checks": checks, "pass": ok, "mode": mode_figures(mode, rs, cost)}

    print(f"Served vs natural bonus shape{' (' + a.tag + ')' if a.tag else ''}; lookup tables: "
          f"{a.lut_dir or rb.PUBLISH}")
    for mode, r in res.items():
        n, s, m = r["natural"], r["served"], r["mode"]
        print(f"\n{LABEL[mode]} ({n['bonuses']:,} natural books)")
        print("| Metric | Natural | Served | Deviation | Target | Result |")
        print("| --- | --- | --- | --- | --- | --- |")
        for q, nv, sv, d, t in zip(QS, n["quantiles"], s["quantiles"], r["quantile_dev"], TOL_Q):
            print(f"| {q:.0%} quantile | {nv:,.1f}x | {sv:,.1f}x | {d:+.1%} | +-{t:.0%} | "
                  f"{'PASS' if abs(d) <= t else 'FAIL'} |")
        for k in n["stage_mean"]:
            d = r["stage_mean_dev"][k]
            print(f"| Mean, ends at stage {k} | {n['stage_mean'][k]:,.1f}x | {s['stage_mean'].get(k, 0):,.1f}x | "
                  f"{d:+.1%} | +-15% | {'PASS' if abs(d) <= TOL_STAGE else 'FAIL'} |")
        d20 = s["under_20x"] - n["under_20x"]
        print(f"| Under 20x | {n['under_20x']:.2%} | {s['under_20x']:.2%} | {d20 * 100:+.2f} points | +-1 point | "
              f"{'PASS' if abs(d20) <= TOL_LT20 else 'FAIL'} |")
        print(f"| Mean | {n['mean']:,.2f}x | {s['mean']:,.2f}x | {s['mean'] / n['mean'] - 1:+.1%} | info | |")
        print(f"| 500x or more | 1 in {1 / n['ge_500x']:,.0f} | "
              f"{'1 in {:,.0f}'.format(1 / s['ge_500x']) if s['ge_500x'] else 'never'} | | info | |")
        if n["below_cost"] is not None:
            print(f"| Under cost | {n['below_cost']:.1%} | {s['below_cost']:.1%} | | info | |")
            print(f"| Std per cost | {n['std_per_cost']:.2f} | {s['std_per_cost']:.2f} | | info | |")
            print(f"| Median / price | {n['median_per_price']:.2f} | {s['median_per_price']:.2f} | | info | |")
            for k in (2, 5, 10):
                print(f"| More than {k}x the price | {n['gt_price'][k]:.3%} | {s['gt_price'][k]:.3%} | | info | |")
            print(f"| 99.9% quantile | {n['q999']:,.1f}x | {s['q999']:,.1f}x | | info | |")
        print("| Stage reach 1 / 2 / 3 | " + " / ".join(f"1 in {v:.2f}" for v in n["stage_reach_1_in"].values())
              + " | " + " / ".join(f"1 in {v:.2f}" for v in s["stage_reach_1_in"].values()) + " | | info | |")
        extra = "  ".join(f"{k} {v:,.6f}" if isinstance(v, float) and v < 2 else f"{k} {v:,.2f}"
                          for k, v in m.items() if v is not None)
        print(f"mode: {extra}")
        print(f"result: {'PASS' if r['pass'] else 'FAIL'} {r['checks']}")
    name = f"natural_shape{'_' + a.tag if a.tag else ''}.json"
    (rb.OUT / name).write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(f"\nall modes: {'PASS' if all_ok else 'FAIL'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
