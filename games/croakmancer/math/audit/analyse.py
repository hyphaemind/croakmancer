"""RTP, distribution, optimiser-sanity and balance figures for Croakmancer from the published files.

Inputs: library/publish_files/lookUpTable_<mode>_0.csv (weights, payouts; exact integer arithmetic) and the
per-book features written by replay_books.py (out/books_<mode>.csv). "Weighted" = the distribution Stake
serves (lookup weights). "Natural" = unweighted books of one criteria (the simulator's raw output, before the
optimiser; for buy modes the freegame criteria is the natural bonus, for base the criteria are quota samples).

Usage: .venv/Scripts/python.exe games/croakmancer/math/audit/analyse.py
Writes out/analysis.json and prints the tables quoted in AUDIT.md.
"""

from __future__ import annotations

import csv
import json
import math
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay_books as rb  # noqa: E402

CAP = rb.CAP
BUCKETS = [0, 1, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000, 250000, 500000, 1000000]


def load(mode):
    rows = list(csv.DictReader(open(rb.OUT / f"books_{mode}.csv", encoding="utf-8")))
    lut = rb.read_lut(mode)
    assert len(rows) == len(lut), (mode, len(rows), len(lut))
    for r, (i, w, p) in zip(rows, lut):
        assert int(r["id"]) == i and int(r["payout"]) == p and int(r["weight"]) == w
        for k, v in r.items():
            if k not in ("criteria", "sneeze"):
                r[k] = int(v)
    return rows


def wmean(rows, f, wkey="weight"):
    W = sum(r[wkey] for r in rows)
    return sum(r[wkey] * f(r) for r in rows) / W if W else float("nan")


def one_in(p):
    return f"1 in {1 / p:,.1f}" if p > 0 else "never"


def bucket_label(lo, hi):
    return f"[{lo / 100:g}x, {hi / 100:g}x)" if lo else "0x"


def dist_table(rows, cost, wkey="weight"):
    W = sum(r[wkey] for r in rows)
    out = []
    edges = [b * cost for b in BUCKETS]
    for lo, hi in zip(edges, edges[1:]):
        sel = [r for r in rows if (r["payout"] == 0 if lo == 0 else lo <= r["payout"] < hi)] if lo == 0 else \
            [r for r in rows if lo <= r["payout"] < hi]
        if lo == 0:
            sel = [r for r in rows if r["payout"] == 0]
            label = "0"
        else:
            label = f"[{lo / 100 / cost:g}, {hi / 100 / cost:g}) x cost"
        p = sum(r[wkey] for r in sel) / W
        rtp = sum(r[wkey] * r["payout"] for r in sel) / W / 100 / cost
        out.append((label, len(sel), p, rtp))
    # top bucket inclusive of the cap
    sel = [r for r in rows if r["payout"] >= edges[-1]]
    out.append((f">= {edges[-1] / 100 / cost:g} x cost", len(sel), sum(r[wkey] for r in sel) / W,
                sum(r[wkey] * r["payout"] for r in sel) / W / 100 / cost))
    return out


def analyse_mode(mode, rows, natural_probe):
    cost = rb.MODE_COST[mode]
    lut = rb.read_lut(mode)
    W = sum(w for _, w, _ in lut)
    rtp_exact = Fraction(sum(w * p for _, w, p in lut)) / (W * 100 * Fraction(str(cost)))  # cost 1.25 is not an int
    res = {"mode": mode, "cost": cost, "books": len(rows), "total_weight": W,
           "rtp_exact": f"{float(rtp_exact) * 100:.6f}%",
           "rtp_from_books": sum(r["weight"] * r["payout"] for r in rows) / W / 100 / cost}
    P = lambda pred: sum(r["weight"] for r in rows if pred(r)) / W  # noqa: E731
    res["hit_rate"] = one_in(P(lambda r: r["payout"] > 0))
    res["win_gt_cost"] = P(lambda r: r["payout"] > 100 * cost)
    res["max_win_odds"] = one_in(P(lambda r: r["payout"] == CAP))
    res["distinct_max_win_books"] = sum(1 for r in rows if r["payout"] == CAP)
    res["natural_max_win_books"] = sum(1 for r in rows if r["payout"] == CAP and r["criteria"] != "wincap")
    mean = sum(r["weight"] * r["payout"] for r in rows) / W / 100
    var = sum(r["weight"] * (r["payout"] / 100) ** 2 for r in rows) / W - mean ** 2
    res["mean_x"] = mean
    res["std_per_cost"] = math.sqrt(var) / cost
    # weighted median
    acc, med = 0, None
    for r in sorted(rows, key=lambda r: r["payout"]):
        acc += r["weight"]
        if acc * 2 >= W:
            med = r["payout"] / 100
            break
    res["median_x"] = med
    # RTP split (capped books scaled pro rata)
    def scale(r):
        tot = r["base_win"] + r["free_win"]
        return r["payout"] / tot if tot else 0
    split = defaultdict(float)
    for r in rows:
        s = scale(r) * r["weight"]
        split["base_game_spin"] += s * r["base_win"]
        split["hex_hour_total"] += s * r["free_win"]
        split["hex_hour_toad_extra"] += s * r["toad_extra"]
        split["hex_hour_hoard_extra"] += s * r["hoard_extra"]
        split["hex_hour_hoard_cash_out"] += s * r["hoard_payout"]
        split["hex_hour_crown_toad_extra"] += s * r["crown_extra"]
        split["hex_hour_scatter_pays"] += s * (r["free_win"] - r["toad_extra"] - r["hoard_payout"])
        if r["sneeze"]:
            split[f"base_spins_with_sneeze_{r['sneeze']}"] += s * r["base_win"]
    res["rtp_split"] = {k: v / W / 100 / cost for k, v in split.items()}
    res["sneeze_rate_weighted"] = P(lambda r: r["sneeze"] != "")
    bon = [r for r in rows if r["bonus"]]
    if bon:
        Wb = sum(r["weight"] for r in bon)
        res["double_hex_per_bonus_weighted"] = sum(r["weight"] * r["double_hex"] for r in bon) / Wb
        res["double_hex_per_bonus_natural"] = sum(r["double_hex"] for r in bon if r["criteria"] == "freegame") / max(
            1, sum(1 for r in bon if r["criteria"] == "freegame"))
        res["bonus_with_double_hex_weighted"] = sum(r["weight"] for r in bon if r["double_hex"]) / Wb
        res["hoard_payout_mean_x_weighted"] = sum(r["weight"] * r["hoard_payout"] for r in bon) / Wb / 100
    bonus = [r for r in rows if r["bonus"]]
    res["bonus_frequency"] = one_in(P(lambda r: r["bonus"] == 1))
    if bonus:
        Wb = sum(r["weight"] for r in bonus)
        res["bonus_avg_payout_x_weighted"] = sum(r["weight"] * r["payout"] for r in bonus) / Wb / 100
        res["bonus_avg_hexhour_x_weighted"] = sum(r["weight"] * min(r["free_win"], CAP) for r in bonus) / Wb / 100
        nat = [r for r in bonus if r["criteria"] != "wincap"]
        res["bonus_avg_payout_x_natural"] = sum(r["payout"] for r in nat) / len(nat) / 100
        res["bonus_avg_hexhour_x_natural"] = sum(min(r["free_win"], CAP) for r in nat) / len(nat) / 100
        res["bonus_books_natural"] = len(nat)
        for lbl, rs, wk in (("weighted", bonus, "weight"), ("natural", nat, None)):
            ww = (lambda r: r["weight"]) if wk else (lambda r: 1)
            T = sum(ww(r) for r in rs)
            res[f"stage_reach_{lbl}"] = {f"stage{s}": one_in(sum(ww(r) for r in rs if r["end_stage"] >= s) / T)
                                         for s in (1, 2, 3)}
            res[f"start_spins_{lbl}"] = {str(k): sum(ww(r) for r in rs if r["start_fs"] == k) / T for k in (10, 12, 15)}
            res[f"reveal_S_lt4_{lbl}"] = sum(ww(r) for r in rs if r["reveal_S"] < 4) / T
            res[f"retrigger_rate_{lbl}"] = sum(ww(r) * r["retriggers"] for r in rs) / T
            res[f"spins_played_mean_{lbl}"] = sum(ww(r) * r["spins"] for r in rs) / T
            res[f"bonus_below_cost_{lbl}"] = sum(ww(r) for r in rs if r["payout"] < 100 * cost) / T
            res[f"bonus_below_half_cost_{lbl}"] = sum(ww(r) for r in rs if r["payout"] < 50 * cost) / T
        res["max_spins_played"] = max(r["spins"] for r in bonus)
        res["max_final_fs"] = max(r["final_fs"] for r in bonus)
        res["max_events"] = max(r["events"] for r in rows)
        res["max_round_bytes"] = max(r["bytes"] for r in rows)
        res["max_multiplier_seen"] = max(r["max_mult"] for r in rows)
        res["max_hoard_seen"] = max(r["max_hoard"] for r in rows)
        res["toad_win_over_cap_books"] = sum(r["toad_win_over_cap"] for r in rows)
        res["toads_unused_at_cap_books"] = sum(1 for r in rows if r["toads_unused_at_cap"])
        res["spins_by_rows"] = {k: sum(r[f"spins_rows{k}"] for r in rows) for k in (5, 6, 7)}
        res["fireball_no_lows"] = sum(r["fireball_no_lows"] for r in rows)
        if mode in ("base", "ante"):
            for n in (10, 12, 15):
                sub = [r for r in nat if r["start_fs"] == n]
                res[f"natural_{n}spin_bonus_books"] = len(sub)
                res[f"natural_{n}spin_hexhour_mean_x"] = sum(r["free_win"] for r in sub) / len(sub) / 100 if sub else None
                res[f"natural_{n}spin_hexhour_std_x"] = (math.sqrt(sum((r["free_win"] / 100) ** 2 for r in sub) / len(sub)
                                                         - (sum(r["free_win"] for r in sub) / len(sub) / 100) ** 2)
                                                         if sub else None)
    # weight concentration
    ws = sorted((r["weight"] for r in rows), reverse=True)
    k = max(1, len(ws) // 100)
    res["top1pct_books_weight_share"] = sum(ws[:k]) / W
    res["largest_single_weight_share"] = ws[0] / W
    res["zero_weight_books"] = sum(1 for r in rows if r["weight"] == 0)
    contrib = sorted((r["weight"] * r["payout"] for r in rows), reverse=True)
    T = sum(contrib)
    res["top1pct_books_rtp_share"] = sum(contrib[:k]) / T
    # distribution tables
    res["buckets_weighted"] = dist_table(rows, cost)
    res["buckets_unweighted"] = dist_table(rows, cost, wkey="one")
    # optimiser reweighting per criteria: mean payout natural vs weighted, share of mode weight
    crit = defaultdict(list)
    for r in rows:
        crit[r["criteria"]].append(r)
    res["criteria"] = {}
    for c, rs in crit.items():
        Wc = sum(r["weight"] for r in rs)
        res["criteria"][c] = {"books": len(rs), "weight_share": Wc / W,
                              "mean_x_unweighted": sum(r["payout"] for r in rs) / len(rs) / 100,
                              "mean_x_weighted": sum(r["weight"] * r["payout"] for r in rs) / Wc / 100,
                              "rtp_share": sum(r["weight"] * r["payout"] for r in rs) / W / 100 / cost}
    # reweighting factor by payout range inside the natural criteria (weighted share / unweighted share)
    main = "freegame" if mode not in ("base", "ante") else "basegame"
    rs = [r for r in rows if r["criteria"] == main]
    if mode in ("base", "ante"):
        rs_b = [r for r in rows if r["criteria"] == "freegame"]
        res["reweight_base_freegame"] = reweight(rs_b, 1)
    res[f"reweight_{main}"] = reweight(rs, cost)
    # max-win book concentration
    caps = [r for r in rows if r["payout"] == CAP]
    if caps:
        Wc = sum(r["weight"] for r in caps)
        res["max_win_largest_book_share_of_maxwin_prob"] = max(r["weight"] for r in caps) / Wc
        res["max_win_books_with_zero_weight"] = sum(1 for r in caps if r["weight"] == 0)
    # big-win tail in multiples of the base bet: is the max win more likely than the wins just below it?
    res["tail_x_bet"] = {}
    for lo, hi in ((1000, 2500), (2500, 5000), (5000, 10000)):
        sel = [r for r in rows if lo * 100 <= r["payout"] < hi * 100]
        p = sum(r["weight"] for r in sel) / W
        res["tail_x_bet"][f"[{lo:,}x, {hi:,}x)"] = {"books": len(sel), "weighted": one_in(p),
                                                    "unweighted_natural": one_in(sum(1 for r in sel if r["criteria"] != "wincap") / len(rows))}
    res["tail_x_bet"]["10,000x"] = {"books": len(caps), "weighted": one_in(P(lambda r: r["payout"] == CAP))}
    return res


def reweight(rs, cost):
    """Weighted vs unweighted shares per payout range inside one criteria (optimiser reshaping)."""
    W = sum(r["weight"] for r in rs)
    n = len(rs)
    out = []
    edges = [b * cost for b in BUCKETS]
    for lo, hi in zip(edges, edges[1:]):
        sel = [r for r in rs if (r["payout"] == 0 if lo == 0 else lo <= r["payout"] < hi)]
        if not sel:
            continue
        pw = sum(r["weight"] for r in sel) / W
        pu = len(sel) / n
        out.append({"range_x_cost": "0" if lo == 0 else f"[{lo / 100 / cost:g}, {hi / 100 / cost:g})", "books": len(sel),
                    "unweighted": pu, "weighted": pw, "factor": pw / pu})
    sel = [r for r in rs if r["payout"] >= edges[-1]]
    if sel:
        pw, pu = sum(r["weight"] for r in sel) / W, len(sel) / n
        out.append({"range_x_cost": f">= {edges[-1] / 100 / cost:g}", "books": len(sel), "unweighted": pu,
                    "weighted": pw, "factor": pw / pu})
    return out


def main():
    probe_path = rb.OUT / "natural_base_probe.json"
    probe = json.loads(probe_path.read_text()) if probe_path.exists() else None
    out = {}
    for mode in [m for m in ("base", "ante", "bribe", "backfire", "decree", "toadpocalypse") if (rb.OUT / f"books_{m}.csv").exists()]:
        rows = load(mode)
        for r in rows:
            r["one"] = 1
        out[mode] = analyse_mode(mode, rows, probe)
    # cross-mode fairness: same rules + same reels (FR, stage 0, 10 spins) in base 10-spin bonuses and bribe
    b = out["base"]
    out["cross"] = {
        "bribe_vs_natural10_hexhour_mean_x": (out["bribe"]["bonus_avg_hexhour_x_natural"], b["natural_10spin_hexhour_mean_x"]),
        "bribe_weighted_avg_payout_x": out["bribe"]["bonus_avg_payout_x_weighted"],
        "base_bonus_weighted_avg_payout_x": b["bonus_avg_payout_x_weighted"],
        "backfire_weighted_avg_payout_x": out["backfire"]["bonus_avg_payout_x_weighted"],
    }
    (rb.OUT / "analysis.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    for mode in [m for m in ("base", "ante", "bribe", "backfire", "decree", "toadpocalypse") if (rb.OUT / f"books_{m}.csv").exists()]:
        m = out[mode]
        print(f"\n===== {mode} (cost {m['cost']}x) =====")
        for k, v in m.items():
            if k in ("buckets_weighted", "buckets_unweighted") or k.startswith("reweight") or k == "criteria":
                continue
            print(f"{k}: {v}")
        print("criteria:")
        for c, d in m["criteria"].items():
            print(f"  {c}: {d}")
        print("buckets (label, books, weighted prob, rtp contribution):")
        for row in m["buckets_weighted"]:
            print(f"  {row[0]:24s} {row[1]:7d} {row[2] * 100:10.6f}% {row[3] * 100:8.4f}%")
        for k in [k for k in m if k.startswith("reweight")]:
            print(f"{k} (range, books, unweighted, weighted, factor):")
            for d in m[k]:
                print(f"  {d['range_x_cost']:16s} {d['books']:7d} {d['unweighted'] * 100:9.4f}% {d['weighted'] * 100:9.4f}% "
                      f"x{d['factor']:.3f}")
    print("\ncross:", json.dumps(out["cross"], indent=1))


if __name__ == "__main__":
    main()
