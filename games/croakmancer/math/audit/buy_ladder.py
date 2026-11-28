"""Buy ladder as served (math 0.4.0): price, start state and the served payout shape of every bought bonus.

Reads only the published lookup tables (publish_files/lookUpTable_<mode>_0.csv: id, weight, payout in hundredths)
and game.yaml (cost, label, start state). Served = books at their lookup weights. Writes out/buy_ladder.json.

Usage: .venv/Scripts/python.exe games/croakmancer/math/audit/buy_ladder.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay_books as rb  # noqa: E402

CAP_X = 10_000


def start_text(mode: dict) -> str:
    hh = mode["distributions"]["freegame"]["extra"]["hex_hour"]
    rules = mode["distributions"]["freegame"]["extra"].get("hex_hour_rules") or {}
    parts = [f"{hh['spins']} spins at stage {hh['stage']}", f"Hoard {hh['hoard']}"]
    if hh.get("opening_toad_storm"):
        parts.append("opening Toad Storm")
    if rules.get("crown_toad"):
        parts.append("Crown Toad")
    return ", ".join(parts)


def main() -> int:
    spec = yaml.safe_load((rb.GAME / "game.yaml").read_text(encoding="utf-8"))
    rows = []
    print("| Buy | Mode | Price | Start | Served mean | Median/price | > 2x price | > 5x price | > 10x price | "
          "99.9% quantile | Max-win odds |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for name, mode in spec["math"]["bet_modes"].items():
        if not mode.get("is_buybonus", float(mode["cost"]) > 1.0) or "hex_hour" not in (
                mode["distributions"]["freegame"].get("extra") or {}):
            continue
        cost = float(mode["cost"])
        lut = rb.read_lut(name)
        tot = sum(w for _, w, _ in lut)
        pairs = sorted((p / 100, w) for _, w, p in lut)
        mean = sum(x * w for x, w in pairs) / tot

        def q(level):
            acc = 0
            for x, w in pairs:
                acc += w
                if acc >= level * tot:
                    return x
            return pairs[-1][0]

        share = lambda k: sum(w for x, w in pairs if x > k * cost) / tot  # noqa: E731
        cap_w = sum(w for x, w in pairs if x >= CAP_X)
        r = {"mode": name, "label": mode.get("label", name), "price": cost, "start": start_text(mode),
             "served_mean": mean, "rtp": mean / cost, "median_per_price": q(0.5) / cost, "gt2": share(2),
             "gt5": share(5), "gt10": share(10), "q999": q(0.999), "max_win_1_in": tot / cap_w if cap_w else None}
        rows.append(r)
        print(f"| {r['label']} | {name} | {cost:,.0f}x | {r['start']} | {mean:,.2f}x | {r['median_per_price']:.3f} | "
              f"{r['gt2']:.2%} | {r['gt5']:.2%} | {r['gt10']:.3%} | {r['q999']:,.1f}x | "
              f"1 in {r['max_win_1_in']:,.0f} |")
    prices = [r["price"] for r in rows]
    print(f"ladder monotonic: {prices == sorted(prices) and len(set(prices)) == len(prices)}")
    (rb.OUT / "buy_ladder.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
