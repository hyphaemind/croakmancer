"""Scratch GameHarness probe for math 0.4.0: natural (unweighted) value of a mode under candidate settings.

Runs the title's own math (studio_math.testing.GameHarness) on one mode's `freegame` criteria with optional
in-memory overrides; nothing in the repo is modified. Parallel over processes.

Usage: python ladder_probe.py <mode> <n_books> <workers> [overrides-json] [tag]
overrides: {"plates": {...}, "spells": {...}, "hoard": int, "spins": int, "stage": int, "crown": bool,
            "cash_out": bool, "stageup_toad": bool, "opening": bool, "seed0": int}
"""
from __future__ import annotations

import json
import math
import sys
import time
from multiprocessing import Pool
from pathlib import Path

REPO = Path("C:/Users/Garza/stake-slot-studio")
OUT = Path(__file__).resolve().parent / "out"


def _setup(mode: str, ov: dict):
    sys.path.insert(0, str(REPO / "packages/shared-math"))
    from studio_math.testing import GameHarness  # noqa: PLC0415

    h = GameHarness(REPO / "games/croakmancer")
    gs = h.gamestate
    mech = gs.mechanics
    if "plates" in ov:
        mech["hex_wheel"]["plates"] = {int(k): v for k, v in ov["plates"].items()}
    if "spells" in ov:
        mech["hex_wheel"]["spells"] = dict(ov["spells"])
    if "toad_count" in ov:
        mech["hex_wheel"]["toad_count"] = {int(k): v for k, v in ov["toad_count"].items()}
    if "cash_out_pct" in ov:
        rules_ = mech["hex_hour_rules"]
        rules_["hoard_cash_out_percent"] = int(ov["cash_out_pct"])
    if "dh_weight" in ov:
        mech["hex_wheel"].setdefault("double_hex", {})["weight"] = {int(k): v for k, v in ov["dh_weight"].items()}
    if "dh_pairs" in ov:
        mech["hex_wheel"].setdefault("double_hex", {})["pairs"] = dict(ov["dh_pairs"])
    if "cap" in ov:
        gs.get_betmode(mode)._wincap = float(ov["cap"])
    rules = mech["hex_hour_rules"]
    for key, name in (("cash_out", "hoard_cash_out"), ("stageup_toad", "toad_storm_after_stage_up")):
        if key in ov:
            rules[name] = bool(ov[key])
    for dist in gs.get_betmode(mode).get_distributions():
        if dist.get_criteria() != "freegame":
            continue
        cond = dist._conditions
        hh = cond.get("hex_hour")
        if hh is not None:
            hh = dict(hh)
            for key in ("hoard", "spins", "stage"):
                if key in ov:
                    hh[key] = int(ov[key])
            if "opening" in ov:
                hh["opening_toad_storm"] = bool(ov["opening"])
            cond["hex_hour"] = hh
        if "crown" in ov:
            cond["hex_hour_rules"] = {**(cond.get("hex_hour_rules") or {}), "crown_toad": bool(ov["crown"])}
        if "dh_every" in ov:
            cond["hex_hour_rules"] = {**(cond.get("hex_hour_rules") or {}), "double_hex_every_spin": bool(ov["dh_every"])}
        if "plates_by_stage" in ov:
            hw = dict(cond.get("hex_wheel") or {})
            hw["plates_by_stage"] = {int(st): {int(k): v for k, v in t.items()} for st, t in ov["plates_by_stage"].items()}
            cond["hex_wheel"] = hw
    return h


def work(args):
    mode, sims, ov = args
    h = _setup(mode, ov)
    rows = []
    for sim in sims:
        b = h.play(mode, sim, "freegame")
        ev = b["events"]
        start = next((i for i, e in enumerate(ev) if e["type"] == "hexHourStart"), 0)
        pre = 0
        for e in ev[:start]:
            if e["type"] == "setTotalWin":
                pre = e["amount"]
        stage = max([e["stage"] for e in ev if e["type"] in ("stageUp", "hexHourStart")] or [0])
        hp = next((e for e in ev if e["type"] == "hoardPayout"), None)
        rows.append((b["payoutMultiplier"] / 100, (b["payoutMultiplier"] - pre) / 100, stage,
                     (hp["amount"] / 100) if hp else 0.0, sum(1 for e in ev if e["type"] == "toadMultiply"),
                     any(e["type"] == "wincap" for e in ev),
                     sum(1 for e in ev if e["type"] == "spellCast" and e.get("comboIndex") == 0),
                     sum(len(e["toads"]) for e in ev if e["type"] == "toadDrop"),
                     sum(t["plate"] for e in ev if e["type"] == "toadDrop" for t in e["toads"]),
                     sum(1 for e in ev if e["type"] == "spellCast" and e["spell"] == "toadStorm"),
                     sum(1 for e in ev if e["type"] == "spellCast" and e["spell"] == "dud"),
                     sum(1 for e in ev if e["type"] == "updateFreeSpin")))
    return rows


def main():
    mode, n, workers = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    ov = json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}
    tag = sys.argv[5] if len(sys.argv) > 5 else "probe"
    seed0 = int(ov.pop("seed0", 1))
    t0 = time.time()
    chunks = [(mode, list(range(seed0 + k, seed0 + n, workers)), ov) for k in range(workers)]
    with Pool(workers) as pool:
        rows = [r for part in pool.map(work, chunks) for r in part]
    xs = sorted(r[0] for r in rows)
    hh = sorted(r[1] for r in rows)
    m = len(xs)
    mean = sum(xs) / m
    sd = math.sqrt(sum((x - mean) ** 2 for x in xs) / m)

    def q(arr, p):
        return arr[min(len(arr) - 1, int(p * len(arr)))]

    res = {
        "mode": mode, "tag": tag, "overrides": ov, "books": m, "seconds": round(time.time() - t0, 1),
        "mean_x": round(mean, 3), "se_mean": round(sd / math.sqrt(m), 3), "std_x": round(sd, 2),
        "hex_hour_mean_x": round(sum(hh) / m, 3),
        "q10_25_50_75_90_99": [round(q(xs, p), 1) for p in (0.1, 0.25, 0.5, 0.75, 0.9, 0.99)],
        "share_lt_20x": round(sum(x < 20 for x in xs) / m, 5),
        "reach_1_2_3": [round(sum(r[2] >= s for r in rows) / m, 4) for s in (1, 2, 3)],
        "mean_hoard_payout_x": round(sum(r[3] for r in rows) / m, 3),
        "hoard_payout_share": round(sum(r[3] for r in rows) / max(1e-9, sum(xs)), 4),
        "share_no_toad_win": round(sum(r[4] == 0 for r in rows) / m, 4),
        "capped": sum(r[5] for r in rows), "max_x": max(xs),
        "share_ge_5000x": round(sum(x >= 5000 for x in xs) / m, 6),
        "double_hex_per_bonus": round(sum(r[6] for r in rows) / m, 4),
        "share_with_double_hex": round(sum(r[6] > 0 for r in rows) / m, 4),
        "toads_per_bonus": round(sum(r[7] for r in rows) / m, 3),
        "mean_plate": round(sum(r[8] for r in rows) / max(1, sum(r[7] for r in rows)), 3),
        "toad_storms_per_bonus": round(sum(r[9] for r in rows) / m, 3),
        "duds_per_bonus": round(sum(r[10] for r in rows) / m, 3),
        "spins_per_bonus": round(sum(r[11] for r in rows) / m, 3),
    }
    (OUT / "raw").mkdir(parents=True, exist_ok=True)
    (OUT / "raw" / f"{mode}_{tag}.json").write_text(json.dumps([r[0] for r in rows]))
    OUT.mkdir(exist_ok=True)
    with (OUT / "ladder_probe.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(res) + "\n")
    print(json.dumps(res))


if __name__ == "__main__":
    main()
