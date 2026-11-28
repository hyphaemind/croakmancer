"""Scratch: excitement metrics from Croakmancer production books (read-only, weights from lookup tables).

Per mode: bonus payout distribution, dead streaks inside Hex Hour, toad landings on winning vs dead spins,
Royal Sneeze rate and outcome, per-spin multiplier use. Writes out/<mode>.json.
"""
from __future__ import annotations

import io
import json
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

import zstandard

PUB = Path("C:/Users/Garza/stake-slot-studio/games/croakmancer/math/croakmancer/library/publish_files")
OUT = Path(__file__).resolve().parent / "out"
OUT.mkdir(exist_ok=True)


def lut(mode):
    w = {}
    for line in (PUB / f"lookUpTable_{mode}_0.csv").read_text().splitlines():
        a, b, c = line.split(",")
        w[int(a)] = (int(b), int(c))
    return w


def analyse(line):
    b = json.loads(line)
    ev = b["events"]
    r = {"id": b["id"], "payout": b["payoutMultiplier"], "bonus": 0, "sneeze": None, "base_win": 0,
         "spins": [], "stage_spins": []}
    in_free = False
    cur = None
    stage = 0
    for e in ev:
        t = e["type"]
        if t == "spellCast" and e.get("source") != "hexWheel" and not in_free:
            r["sneeze"] = e["spell"]
        if t == "hexHourStart":
            in_free = True
            r["bonus"] = 1
            stage = e["stage"]
            r["start_stage"] = stage
        if not in_free:
            if t == "setWin":
                r["base_win"] = e["amount"]
            continue
        if t == "updateFreeSpin":
            if cur is not None:
                r["spins"].append(cur)
            cur = {"win": 0, "spell": None, "toads": 0, "plates": 0, "mult": 0, "stage": stage, "pond": 0,
                   "stageup": 0, "retrig": 0}
        elif t == "spellCast" and cur is not None:
            cur["spell"] = e["spell"]
        elif t == "toadDrop":
            cur["toads"] = len(e["toads"])
            cur["plates"] = sum(x["plate"] for x in e["toads"])
        elif t == "toadMultiply":
            cur["mult"] = e.get("multiplier", e.get("total", 0))
            cur["tm"] = {k: v for k, v in e.items() if k not in ("toads", "index", "type")}
        elif t == "toadToPond":
            cur["pond"] = e.get("added", 0)
        elif t == "setWin":
            cur["win"] = e["amount"]
        elif t == "stageUp":
            stage = e.get("stage", stage + 1)
            cur["stageup"] = stage
        elif t == "freeSpinRetrigger":
            cur["retrig"] = 1
        elif t == "freeSpinEnd":
            if cur is not None:
                r["spins"].append(cur)
                cur = None
            r["free_win"] = e["amount"]
    return r


def worker(args):
    mode, lines = args
    return [analyse(l) for l in lines]


def stream(mode, size=200):
    with open(PUB / f"books_{mode}.jsonl.zst", "rb") as fh:
        rd = io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(fh), encoding="utf-8")
        batch = []
        for line in rd:
            batch.append(line)
            if len(batch) == size:
                yield (mode, batch)
                batch = []
        if batch:
            yield (mode, batch)


def wq(pairs, qs):
    """weighted quantiles of (value, weight)."""
    pairs = sorted(pairs)
    tot = sum(w for _, w in pairs)
    out, acc, i = {}, 0, 0
    targets = sorted(qs)
    for v, w in pairs:
        acc += w
        while i < len(targets) and acc >= targets[i] * tot:
            out[targets[i]] = v
            i += 1
    return out


def main(mode):
    W = lut(mode)
    rows = []
    with Pool(10) as p:
        for res in p.imap(worker, stream(mode), chunksize=1):
            for r in res:
                w, pay = W[r["id"]]
                assert pay == r["payout"], (r["id"], pay, r["payout"])
                r["w"] = w
                # keep compact
                rows.append(r)
    totw = sum(r["w"] for r in rows)
    S = {"mode": mode, "books": len(rows), "total_weight": totw}
    # ---- base-game metrics
    if mode == "base":
        bon = [r for r in rows if r["bonus"]]
        S["p_bonus"] = sum(r["w"] for r in bon) / totw
        sn = [r for r in rows if r["sneeze"]]
        S["p_sneeze"] = sum(r["w"] for r in sn) / totw
        S["p_sneeze_win"] = sum(r["w"] for r in sn if r["base_win"] > 0) / max(1, sum(r["w"] for r in sn))
        S["sneeze_avg_basewin_x"] = sum(r["w"] * r["base_win"] for r in sn) / max(1, sum(r["w"] for r in sn)) / 100
        S["p_sneeze_and_bonus"] = sum(r["w"] for r in sn if r["bonus"]) / totw
        nb = [r for r in rows if not r["bonus"]]
        nbw = sum(r["w"] for r in nb)
        for thr in (0, 100, 200, 500, 1000, 2000, 5000):
            S[f"p_spin_win_gt_{thr/100:g}x"] = sum(r["w"] for r in rows if r["payout"] > thr) / totw
        S["p_win_le_bet_given_win"] = (sum(r["w"] for r in nb if 0 < r["payout"] <= 100)
                                        / max(1, sum(r["w"] for r in nb if r["payout"] > 0)))
        S["nonbonus_win_quantiles_x"] = {str(k): v / 100 for k, v in wq(
            [(r["payout"], r["w"]) for r in nb if r["payout"] > 0], [0.25, 0.5, 0.75, 0.9, 0.99, 0.999]).items()}
        p = S["p_bonus"]
        ps = S["p_sneeze"]
        S["session200_p_bonus"] = 1 - (1 - p) ** 200
        S["session200_p_sneeze"] = 1 - (1 - ps) ** 200
        S["session200_p_no_win_over_10x"] = (1 - S["p_spin_win_gt_10x"]) ** 200
        S["session200_p_no_win_over_20x"] = (1 - S["p_spin_win_gt_20x"]) ** 200
        S["median_spins_to_bonus"] = __import__("math").log(0.5) / __import__("math").log(1 - p)
        bonus_rows = bon
    else:
        bonus_rows = rows
    # ---- bonus metrics (weighted within bonus rows)
    bw = sum(r["w"] for r in bonus_rows)
    cost = {"base": 1, "bribe": 120, "backfire": 315}[mode]
    fw = [(r.get("free_win", 0) / 100, r["w"]) for r in bonus_rows]
    S["bonus_mean_x"] = sum(v * w for v, w in fw) / bw
    S["bonus_quantiles_x"] = {str(k): v for k, v in wq(fw, [0.1, 0.25, 0.5, 0.75, 0.9, 0.99, 0.999]).items()}
    edges = [0, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10001]
    hist = Counter()
    for v, w in fw:
        for a, c in zip(edges, edges[1:]):
            if a <= v < c:
                hist[f"{a}-{c}"] += w
                break
    S["bonus_hist_share"] = {k: hist[k] / bw for k in [f"{a}-{c}" for a, c in zip(edges, edges[1:])]}
    S["share_bonus_lt_20x"] = sum(w for v, w in fw if v < 20) / bw
    S["share_bonus_lt_10x"] = sum(w for v, w in fw if v < 10) / bw
    S["share_bonus_lt_cost"] = sum(w for v, w in fw if v < cost) / bw if mode != "base" else None
    S["share_bonus_ge_100x"] = sum(w for v, w in fw if v >= 100) / bw
    # floor cost: extra RTP (in x of bonus) to lift every bonus to F
    S["floor_cost_x"] = {str(F): sum(max(0, F - v) * w for v, w in fw) / bw for F in (10, 15, 20, 25, 30, 40)}
    # dead streaks (spin win 0) and low-streaks
    longest = []
    dead_rate_num = dead_rate_den = 0
    toad_spins_w = toad_spins_win_w = 0
    toad_storm_w = 0
    toads_total_w = toads_on_win_w = 0
    plates_on_win = plates_on_dead = 0
    spins_hist = Counter()
    first_win_spin = []
    stage_spin_dead = defaultdict(lambda: [0, 0])
    top_spin_share = []
    stageup_spin_toad = [0, 0]
    pct_big = 0
    for r in bonus_rows:
        sp = r["spins"]
        w = r["w"]
        run = best = 0
        for s in sp:
            dead = s["win"] == 0
            dead_rate_num += w * dead
            dead_rate_den += w
            stage_spin_dead[s["stage"]][0] += w * dead
            stage_spin_dead[s["stage"]][1] += w
            if dead:
                run += 1
                best = max(best, run)
            else:
                run = 0
            if s["toads"]:
                toad_spins_w += w
                toad_spins_win_w += w * (not dead)
                toads_total_w += w * s["toads"]
                toads_on_win_w += w * s["toads"] * (not dead)
                if dead:
                    plates_on_dead += w * s["plates"]
                else:
                    plates_on_win += w * s["plates"]
            if s["spell"] == "toadStorm":
                toad_storm_w += w
            if s["stageup"]:
                stageup_spin_toad[1] += w
                stageup_spin_toad[0] += w * (s["toads"] > 0)
        longest.append((best, w))
        spins_hist[len(sp)] += w
        tot = sum(s["win"] for s in sp)
        if tot > 0:
            top_spin_share.append((max(s["win"] for s in sp) / tot, w))
        fws = next((i + 1 for i, s in enumerate(sp) if s["win"] > 0), 0)
        first_win_spin.append((fws, w))
    S["spins_per_bonus_mean"] = sum(k * v for k, v in spins_hist.items()) / bw
    S["dead_spin_rate"] = dead_rate_num / dead_rate_den
    S["dead_spin_rate_by_stage"] = {str(k): v[0] / v[1] for k, v in sorted(stage_spin_dead.items())}
    S["longest_dead_streak_mean"] = sum(v * w for v, w in longest) / bw
    S["longest_dead_streak_quantiles"] = {str(k): v for k, v in wq(longest, [0.5, 0.75, 0.9, 0.99]).items()}
    S["share_bonus_dead_streak_ge"] = {str(n): sum(w for v, w in longest if v >= n) / bw for n in (3, 4, 5, 6, 8)}
    S["toad_spin_win_share"] = toad_spins_win_w / max(1, toad_spins_w)
    S["toads_on_winning_spin_share"] = toads_on_win_w / max(1, toads_total_w)
    S["toad_spins_per_bonus"] = toad_spins_w / bw
    S["toad_storm_spell_share_of_spins"] = toad_storm_w / dead_rate_den
    S["plate_value_on_win_share"] = plates_on_win / max(1, plates_on_win + plates_on_dead)
    S["stageup_spins_with_toads"] = stageup_spin_toad[0] / max(1, stageup_spin_toad[1])
    S["largest_spin_share_of_bonus_median"] = wq(top_spin_share, [0.5])[0.5]
    S["first_winning_spin_quantiles"] = {str(k): v for k, v in wq(first_win_spin, [0.5, 0.9, 0.99]).items()}
    reach = {}
    for st in (1, 2, 3):
        rr = sum(r["w"] for r in bonus_rows if max([r.get("start_stage", 0)] + [s["stageup"] for s in r["spins"]]) >= st)
        reach[str(st)] = (bw / rr) if rr else None
    S["stage_reach_1_in"] = reach
    # mean bonus by end stage
    by_stage = defaultdict(lambda: [0, 0])
    for r in bonus_rows:
        es = max([r.get("start_stage", 0)] + [s["stageup"] for s in r["spins"]])
        by_stage[es][0] += r["w"] * r.get("free_win", 0) / 100
        by_stage[es][1] += r["w"]
    S["mean_bonus_by_end_stage_x"] = {str(k): v[0] / v[1] for k, v in sorted(by_stage.items())}
    S["share_by_end_stage"] = {str(k): v[1] / bw for k, v in sorted(by_stage.items())}
    sample = next((s.get("tm") for r in bonus_rows for s in r["spins"] if s.get("tm")), None)
    S["toadMultiply_sample_fields"] = sample
    (OUT / f"{mode}.json").write_text(json.dumps(S, indent=1))
    print(json.dumps(S, indent=1))


if __name__ == "__main__":
    for m in sys.argv[1:]:
        main(m)
