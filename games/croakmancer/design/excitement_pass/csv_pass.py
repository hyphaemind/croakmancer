"""Scratch: second pass on out/books_*.csv (replay_books.py output): anticipation, retriggers, hoard, natural vs served."""
import csv
import json
from collections import defaultdict
from pathlib import Path

A = Path("C:/Users/Garza/stake-slot-studio/games/croakmancer/math/audit/out")
OUT = Path(__file__).resolve().parent / "out"


def load(mode):
    with open(A / f"books_{mode}.csv", newline="") as fh:
        return list(csv.DictReader(fh))


def wq(pairs, qs):
    pairs = sorted(pairs)
    tot = sum(w for _, w in pairs)
    out, acc, i = [], 0, 0
    for v, w in pairs:
        acc += w
        while i < len(qs) and acc >= qs[i] * tot:
            out.append(v)
            i += 1
    return out


res = {}
base = load("base")
W = sum(int(r["weight"]) for r in base)
# anticipation: reveal with exactly 3 Hexbooks (non-wincap rows), conversion to Hex Hour
by_reveal = defaultdict(lambda: [0, 0])
for r in base:
    if r["criteria"] == "wincap":
        continue
    s = int(r["reveal_S"] or 0)
    w = int(r["weight"])
    by_reveal[min(s, 6)][0] += w
    by_reveal[min(s, 6)][1] += w * int(r["bonus"])
res["base_weighted_reveal_S_share"] = {k: v[0] / W for k, v in sorted(by_reveal.items())}
res["base_weighted_trigger_given_reveal_S"] = {k: (v[1] / v[0] if v[0] else None) for k, v in sorted(by_reveal.items())}
sn = [r for r in base if r["sneeze"]]
sw = sum(int(r["weight"]) for r in sn)
res["sneeze_share_win_gt_1x"] = sum(int(r["weight"]) for r in sn if int(r["base_win"]) > 100) / sw
res["sneeze_share_any_win"] = sum(int(r["weight"]) for r in sn if int(r["base_win"]) > 0) / sw
res["sneeze_spell_split"] = {s: sum(int(r["weight"]) for r in sn if r["sneeze"] == s) / sw for s in {r["sneeze"] for r in sn}}
# natural (unweighted) vs served base freegame books
fg = [r for r in base if r["criteria"] == "freegame"]
qs = [0.1, 0.25, 0.5, 0.75, 0.9, 0.99]
res["base_bonus_unweighted_q"] = wq([(int(r["free_win"]) / 100, 1) for r in fg], qs)
res["base_bonus_served_q"] = wq([(int(r["free_win"]) / 100, int(r["weight"])) for r in fg], qs)
res["base_bonus_unweighted_mean"] = sum(int(r["free_win"]) for r in fg) / 100 / len(fg)
for lab, wf in (("unweighted", lambda r: 1), ("served", lambda r: int(r["weight"]))):
    d = defaultdict(lambda: [0, 0])
    for r in fg:
        d[int(r["end_stage"])][0] += wf(r) * int(r["free_win"]) / 100
        d[int(r["end_stage"])][1] += wf(r)
    tot = sum(v[1] for v in d.values())
    res[f"base_bonus_{lab}_mean_by_end_stage"] = {k: v[0] / v[1] for k, v in sorted(d.items())}
    res[f"base_bonus_{lab}_share_by_end_stage"] = {k: v[1] / tot for k, v in sorted(d.items())}
    res[f"base_bonus_{lab}_share_ge_500x"] = sum(wf(r) for r in fg if int(r["free_win"]) >= 50000) / tot
    res[f"base_bonus_{lab}_share_ge_250x"] = sum(wf(r) for r in fg if int(r["free_win"]) >= 25000) / tot
for mode in ("base", "bribe", "backfire"):
    rows = [r for r in (base if mode == "base" else load(mode)) if int(r["bonus"]) and r["criteria"] != "wincap"]
    tw = sum(int(r["weight"]) for r in rows)
    res[f"{mode}_retrigger_share_served"] = sum(int(r["weight"]) for r in rows if int(r["retriggers"]) > 0) / tw
    res[f"{mode}_retrigger_share_unweighted"] = sum(1 for r in rows if int(r["retriggers"]) > 0) / len(rows)
    res[f"{mode}_end_hoard_mean_served"] = sum(int(r["weight"]) * int(r["hoard"]) for r in rows) / tw
    res[f"{mode}_end_hoard_share_ge10_served"] = sum(int(r["weight"]) for r in rows if int(r["hoard"]) >= 10) / tw
    res[f"{mode}_hoard_extra_share_of_free_win"] = (sum(int(r["weight"]) * int(r["hoard_extra"]) for r in rows)
                                                    / max(1, sum(int(r["weight"]) * int(r["free_win"]) for r in rows)))
    res[f"{mode}_toad_extra_share_of_free_win"] = (sum(int(r["weight"]) * int(r["toad_extra"]) for r in rows)
                                                   / max(1, sum(int(r["weight"]) * int(r["free_win"]) for r in rows)))
(OUT / "csv_pass.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
