"""Mechanic statistics for Croakmancer from the published math (weighted by the lookup tables).

    .venv/Scripts/python games/croakmancer/math/mechanics_report.py --profile development|production

Reads library/publish_files (index.json, lookUpTable_*.csv, books_*.jsonl.zst), i.e. exactly what the RGS
serves, and reports per mode: RTP, hit rate, Hex Hour frequency and value, Backfire stage reach rates
(design targets: stage 1 in ~2 bonuses, stage 2 in ~6, stage 3 in ~25), spins played, retriggers, spell
mix, Hex Toads, Royal Hoard, Royal Sneeze and max-win probability.
Writes mechanics.json and mechanics.md into artifacts/croakmancer/math/<profile>/.

Development publish files are NOT optimised: every book has weight 1, so the distribution quotas (10%
bonus books in base, 0.1% wincap books) dominate RTP. Stage rates among non-wincap bonus books are still
the natural rates of the feature.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from studio_math.publish_validator import iter_jsonl_zst

GAME = Path(__file__).resolve().parents[1]
PUBLISH = GAME / "math" / "croakmancer" / "library" / "publish_files"
TARGETS = {1: 2, 2: 6, 3: 25}


def analyse(mode: dict) -> dict:
    rows = {}
    for line in (PUBLISH / mode["weights"]).read_text(encoding="utf-8").splitlines():
        if line.strip():
            sim, weight, payout = (int(v) for v in line.split(","))
            rows[sim] = (weight, payout)
    total_w = sum(w for w, _ in rows.values())
    cost = float(mode["cost"])
    acc = defaultdict(float)
    stage_hits, spells, spins_dist = Counter(), Counter(), Counter()
    natural = Counter()  # unweighted, bonus books outside the wincap distribution
    for raw in iter_jsonl_zst(PUBLISH / mode["events"]):
        book = json.loads(raw)
        w, pay = rows[book["id"]]
        p = w / total_w
        x = pay / 100
        acc["rtp"] += p * x / cost
        acc["hit"] += p * (pay > 0)
        acc["m2"] += p * (x / cost) ** 2
        ev = book["events"]
        types = Counter(e["type"] for e in ev)
        acc["wincap"] += p * (types["wincap"] > 0)
        acc["sneeze"] += p * sum(1 for e in ev if e["type"] == "spellCast" and e["source"] == "royalSneeze")
        acc["base_reveals"] += p * sum(1 for e in ev if e["type"] == "reveal" and e["gameType"] == "basegame")
        if not types["hexHourStart"]:
            continue
        start = next(e for e in ev if e["type"] == "hexHourStart")
        acc["start_stage"] = max(acc["start_stage"], start["stage"])
        stage = max([start["stage"]] + [e["stage"] for e in ev if e["type"] == "stageUp"])
        spins = max(e["total"] for e in ev if e["type"] == "updateFreeSpin")
        hoards = [e["hoard"] for e in ev if e["type"] in ("hexHourStart", "toadToPond", "stageUp")]
        acc["feature"] += p
        acc["feature_pay"] += p * x
        acc["retrigger"] += p * (types["freeSpinRetrigger"] > 0)
        acc["spins"] += p * spins
        acc["toads"] += p * sum(len(e["toads"]) for e in ev if e["type"] == "toadDrop")
        acc["multiply"] += p * types["toadMultiply"]
        acc["pond"] += p * types["toadToPond"]
        acc["end_hoard"] += p * hoards[-1]
        acc["charges"] += p * (types["meterCharge"])
        for s in range(1, 4):
            stage_hits[s] += p * (stage >= s)
        for e in ev:
            if e["type"] == "spellCast" and e["source"] == "hexWheel":
                spells[e["spell"]] += p
        spins_dist[spins] += p
        if book.get("criteria") != "wincap" and not types["wincap"]:
            natural["bonuses"] += 1
            natural["pay"] += x
            for s in range(1, 4):
                natural[f"stage{s}"] += stage >= s
    feat = acc["feature"]
    nb = natural["bonuses"]
    return {
        "mode": mode["name"], "cost": cost, "books": len(rows),
        "rtp": acc["rtp"], "hit_rate": acc["hit"], "std": (acc["m2"] - acc["rtp"] ** 2) ** 0.5,
        "max_win_probability": acc["wincap"],
        "start_stage": int(acc["start_stage"]),
        "royal_sneeze_per_base_reveal": acc["sneeze"] / acc["base_reveals"] if acc["base_reveals"] else 0,
        "feature_probability": feat,
        "feature_avg_x": acc["feature_pay"] / feat if feat else 0,
        "retrigger_share": acc["retrigger"] / feat if feat else 0,
        "spins_avg": acc["spins"] / feat if feat else 0,
        "stage_reach_weighted": {s: stage_hits[s] / feat for s in range(1, 4)} if feat else {},
        "natural_bonus_books": nb,
        "natural_bonus_avg_x": natural["pay"] / nb if nb else 0,
        "stage_reach_natural": {s: natural[f"stage{s}"] / nb for s in range(1, 4)} if nb else {},
        "stage_books_natural": {s: natural[f"stage{s}"] for s in range(1, 4)},
        "hex_wheel_mix": {k: v / sum(spells.values()) for k, v in sorted(spells.items())} if spells else {},
        "toads_dropped_per_bonus": acc["toads"] / feat if feat else 0,
        "toad_multiplies_per_bonus": acc["multiply"] / feat if feat else 0,
        "pond_events_per_bonus": acc["pond"] / feat if feat else 0,
        "candles_lit_per_bonus": acc["charges"] / feat if feat else 0,
        "end_hoard_avg": acc["end_hoard"] / feat if feat else 0,
        "spins_distribution": {k: v / feat for k, v in sorted(spins_dist.items())} if feat else {},
    }


def one_in(p: float) -> str:
    return f"1 in {1 / p:,.1f}" if p else "never"


def to_md(results: list[dict], profile: str) -> str:
    out = [f"# Croakmancer - mechanic statistics ({profile} publish files)", "",
           "Weighted by the lookup tables (the distribution the RGS serves). Generated by "
           "`games/croakmancer/math/mechanics_report.py`.", ""]
    if profile == "development":
        out += ["Development weights are not optimised (every book weight 1), so RTP here follows the "
                "distribution quotas, not the 96.2% target. The *natural* lines (bonus books outside the "
                "wincap distribution, unweighted) are the feature's own rates.", ""]
    for r in results:
        out += [f"## Mode `{r['mode']}` (cost {r['cost']:g}x, {r['books']:,} books)", "",
                f"- RTP {r['rtp']:.4%}, hit rate {one_in(r['hit_rate'])}, std {r['std']:.2f} (x cost); "
                f"max win {one_in(r['max_win_probability'])}"]
        if r["royal_sneeze_per_base_reveal"]:
            out.append(f"- Royal Sneeze: {one_in(r['royal_sneeze_per_base_reveal'])} base reveals")
        if r["feature_probability"]:
            out += [f"- Hex Hour: {one_in(r['feature_probability'])} rounds, average {r['feature_avg_x']:.2f}x the base bet, "
                    f"{r['spins_avg']:.2f} spins, retrigger in {r['retrigger_share']:.2%} of bonuses",
                    f"- Natural bonus books (non-wincap): {r['natural_bonus_books']:,}, average {r['natural_bonus_avg_x']:.2f}x",
                    f"- Per bonus: {r['toads_dropped_per_bonus']:.2f} Hex Toads dropped, {r['toad_multiplies_per_bonus']:.2f} "
                    f"toad multiplies, {r['pond_events_per_bonus']:.2f} pond events, {r['candles_lit_per_bonus']:.2f} candles lit, "
                    f"Royal Hoard at the end {r['end_hoard_avg']:.2f}", "",
                    "| Backfire stage reached | weighted | natural (non-wincap books) | natural books | design target |",
                    "|---|---|---|---|---|"]
            for s in range(1, 4):
                out.append(f"| {s} | {one_in(r['stage_reach_weighted'][s])} | {one_in(r['stage_reach_natural'].get(s, 0))} "
                           f"| {r['stage_books_natural'][s]:,} | "
                           + (f"1 in {TARGETS[s]} |" if r["start_stage"] == 0 else f"n/a (starts at stage {r['start_stage']}) |"))
            out += ["", "| Hex Wheel spell | share |", "|---|---|"]
            out += [f"| {k} | {v:.2%} |" for k, v in r["hex_wheel_mix"].items()]
        out.append("")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", default="development", choices=["development", "production"])
    a = ap.parse_args()
    index = json.loads((PUBLISH / "index.json").read_text(encoding="utf-8"))
    results = [analyse(m) for m in index["modes"]]
    out = GAME.parents[1] / "artifacts" / "croakmancer" / "math" / a.profile
    out.mkdir(parents=True, exist_ok=True)
    (out / "mechanics.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    (out / "mechanics.md").write_text(to_md(results, a.profile), encoding="utf-8")
    print(to_md(results, a.profile))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
