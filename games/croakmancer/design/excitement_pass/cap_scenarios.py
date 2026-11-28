"""Price and volatility of a probed buy under different win caps (math 0.4.0 owner question).

Reads out/raw/<mode>_<tag>.json (uncapped natural payouts from ladder_probe.py run with "cap": 1000000) and
truncates each payout at the cap. A round stops when it reaches the cap, so min(payout, cap) is exactly the
capped payout. Price = capped natural mean / freegame RTP share, rounded to 5x.

Usage: python cap_scenarios.py <mode_tag> [<mode_tag> ...] [--caps 10000,25000,50000] [--fg 0.9615]
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

RAW = Path(__file__).resolve().parent / "out" / "raw"


def summary(name: str, cap: int, fg: float) -> dict:
    xs = json.loads((RAW / f"{name}.json").read_text())
    n = len(xs)
    ys = sorted(min(x, cap) for x in xs)
    mean = sum(ys) / n
    price = round(mean / fg / 5) * 5

    def q(p):
        return ys[min(n - 1, int(p * n))]

    at_cap = sum(x >= cap for x in xs)
    return {"name": name, "cap": cap, "books": n, "mean": round(mean, 1), "price": price,
            "std_per_cost": round(statistics.pstdev(ys) / price, 2), "median_per_price": round(q(0.5) / price, 2),
            "gt_2x": sum(y > 2 * price for y in ys) / n, "gt_5x": sum(y > 5 * price for y in ys) / n,
            "gt_10x": sum(y > 10 * price for y in ys) / n, "q99": round(q(0.99)), "q999": round(q(0.999)),
            "at_cap": at_cap, "natural_cap_1_in": round(n / at_cap) if at_cap else None,
            "cap_over_price": round(cap / price, 1)}


def main():
    args = sys.argv[1:]
    caps, fg = (10000, 25000, 50000), 0.9615
    if "--caps" in args:
        i = args.index("--caps")
        caps = tuple(int(c) for c in args[i + 1].split(","))
        del args[i:i + 2]
    if "--fg" in args:
        i = args.index("--fg")
        fg = float(args[i + 1])
        del args[i:i + 2]
    print("| Probe | Cap | Books | Natural mean | Price | Std/cost | Median/price | >2x price | >5x price | "
          ">10x price | 99% | 99.9% | Books at cap | Cap/price |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for name in args:
        for cap in caps:
            r = summary(name, cap, fg)
            print(f"| {name} | {cap:,}x | {r['books']:,} | {r['mean']:,.1f}x | {r['price']:,}x | {r['std_per_cost']:.2f} | "
                  f"{r['median_per_price']:.2f} | {r['gt_2x']:.2%} | {r['gt_5x']:.2%} | {r['gt_10x']:.3%} | "
                  f"{r['q99']:,}x | {r['q999']:,}x | {r['at_cap']} | {r['cap_over_price']} |")


if __name__ == "__main__":
    main()
