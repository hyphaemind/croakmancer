"""Stake Engine math-file compliance checks for Croakmancer, written from the Stake docs (math file format,
math verification: critical and non-critical tests), independent of studio_math.publish_validator/stats.

Usage: .venv/Scripts/python.exe games/croakmancer/math/audit/compliance_check.py
Prints one line per check (PASS/FAIL/INFO) and writes out/compliance.json. Exit 1 on a critical failure.
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
from fractions import Fraction
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay_books as rb  # noqa: E402

UINT = re.compile(r"^(0|[1-9][0-9]*)$")
RESTRICTED_MODE_WORDS = ("buy", "bet", "pay")


def tail_stats(lut, cost):
    W = sum(w for _, w, _ in lut)
    pays = sorted(((p, w) for _, w, p in lut), reverse=True)
    # CVaR 99.9%: mean payout (x) of the worst 0.1% of outcomes by probability
    need, acc, tot = W * 0.001, 0.0, 0.0
    for p, w in pays:
        take = min(w, need - acc)
        if take <= 0:
            break
        tot += take * p / 100
        acc += take
    cvar = tot / acc
    etl40 = sum(w * p / 100 for _, w, p in lut if p / 100 > 40 * cost) / W
    etl10k = sum(w * p / 100 for _, w, p in lut if p / 100 > 10000) / W
    tails = {t: sum(w for _, w, p in lut if p / 100 >= t) / W for t in (5000, 10000, 25000, 50000, 100000)}
    mean = sum(w * p for _, w, p in lut) / W / 100
    std = math.sqrt(sum(w * (p / 100) ** 2 for _, w, p in lut) / W - mean ** 2) / cost
    return {"cvar_abs": cvar, "cvar_per_stake": cvar / cost, "etl40": etl40 / cost, "etl10k": etl10k / cost,
            "etl_sum": (etl40 + etl10k) / cost, "etl_abs_sum": etl40 + etl10k, "tails": tails, "std": std,
            "hit": sum(w for _, w, p in lut if p > 0) / W,
            "dominant": max(w for _, w, _ in lut) / W}


def main():
    spec = yaml.safe_load((rb.GAME / "game.yaml").read_text(encoding="utf-8"))
    res, crit_fail = [], False

    def check(kind, name, ok, detail=""):
        nonlocal crit_fail
        status = "PASS" if ok else ("FAIL" if kind != "INFO" else "WARN")
        if kind == "CRIT" and not ok:
            crit_fail = True
        res.append({"kind": kind, "check": name, "status": status, "detail": detail})
        print(f"{status:4s} [{kind}] {name}: {detail}")

    index = json.loads((rb.PUBLISH / "index.json").read_text(encoding="utf-8"))
    modes = index["modes"]
    check("CRIT", "index.json modes list", isinstance(modes, list) and 1 <= len(modes) <= 20, f"{len(modes)} modes")
    for m in modes:
        keys = set(m)
        check("CRIT", f"index.json {m.get('name')} keys", {"name", "cost", "events", "weights"} <= keys, str(sorted(keys)))
        name = m["name"]
        check("CRIT", f"mode name {name}", bool(re.fullmatch(r"[A-Za-z0-9_-]{1,32}", name)) and
              not any(w in name.lower() for w in RESTRICTED_MODE_WORDS), "no restricted words (buy/bet/pay)")
        check("CRIT", f"{name} cost matches game.yaml", float(m["cost"]) == float(spec["math"]["bet_modes"][name]["cost"]),
              f"{m['cost']}")
        check("CRIT", f"{name} files exist", (rb.PUBLISH / m["events"]).exists() and (rb.PUBLISH / m["weights"]).exists(),
              f"{m['events']}, {m['weights']}")
    costs = [float(m["cost"]) for m in modes]
    check("CRIT", "cheapest mode costs 1.0x", min(costs) == 1.0, str(costs))
    check("CRIT", "max cost <= 50,000x", max(costs) <= 50000, f"{max(costs):g}x")
    check("INFO", "max cost <= 5,000x (non-critical)", max(costs) <= 5000, f"{max(costs):g}x")

    rtps = {}
    for m in modes:
        name, cost = m["name"], float(m["cost"])
        lines = (rb.PUBLISH / m["weights"]).read_text(encoding="ascii").split("\n")
        if lines and lines[-1] == "":
            lines = lines[:-1]
        bad = [i for i, ln in enumerate(lines) if len(ln.split(",")) != 3 or not all(UINT.match(x) for x in ln.split(","))]
        check("CRIT", f"{name} CSV id,weight,payout base-10 uint64, no header/spaces", not bad,
              f"{len(lines):,} rows, {len(bad)} malformed")
        lut = [tuple(int(x) for x in ln.split(",")) for ln in lines]
        check("CRIT", f"{name} ids sequential 0..n-1", [r[0] for r in lut] == list(range(len(lut))), "")
        W = sum(w for _, w, _ in lut)
        check("CRIT", f"{name} weight sum > 0 and < 2^64", 0 < W < 2 ** 64, f"{W:,}")
        check("CRIT", f"{name} values fit uint64", all(w < 2 ** 64 and p < 2 ** 64 for _, w, p in lut), "")
        zero_w = sum(1 for _, w, _ in lut if w == 0)
        check("INFO", f"{name} zero-weight rows", zero_w == 0, f"{zero_w}")
        rep = json.loads((rb.OUT / f"replay_{name}.json").read_text(encoding="utf-8"))
        check("CRIT", f"{name} rows == books (by position, replayed)", rep["books_checked"] == len(lut) and rep["failures"] == 0,
              f"books {rep['books_checked']:,}, replay failures {rep['failures']}")
        check("CRIT", f"{name} <= 10,000,000 rounds", len(lut) <= 10_000_000, f"{len(lut):,}")
        check("INFO", f"{name} >= 100,000 rounds (slot guidance)", len(lut) >= 100_000, f"{len(lut):,}")
        size = (rb.PUBLISH / m["events"]).stat().st_size
        check("CRIT", f"{name} books file < 4 GiB", size < 2 ** 32, f"{size:,} bytes")
        feats = list(csv.DictReader(open(rb.OUT / f"books_{name}.csv", encoding="utf-8")))
        max_round = max(int(r["bytes"]) for r in feats)
        check("CRIT", f"{name} every round <= 1 MiB", max_round <= 1024 * 1024, f"largest {max_round:,} bytes")
        rtp = Fraction(sum(w * p for _, w, p in lut), W * 100) / Fraction(cost).limit_denominator()
        rtps[name] = rtp
        check("CRIT", f"{name} RTP in [96.0%, 96.7%]", Fraction(960, 1000) <= rtp <= Fraction(967, 1000), f"{float(rtp):.6%}")
        maxp = max(p for _, _, p in lut)
        check("CRIT", f"{name} max payout <= 1,000,000x", maxp <= 100_000_000, f"{maxp / 100:,.2f}x")
        check("CRIT", f"{name} max payout == game.yaml wincap", maxp == spec["math"]["wincap"] * 100, f"{maxp / 100:,.2f}x")
        p_cap = sum(w for _, w, p in lut if p == maxp) / W
        check("INFO", f"{name} max win more frequent than 1 in 10,000,000", p_cap > 1e-7, f"1 in {1 / p_cap:,.0f}")
        t = tail_stats(lut, cost)
        if cost == 1.0:
            check("CRIT", f"{name} std >= 0.6 (1.0x mode)", t["std"] >= 0.6, f"{t['std']:.2f}")
        check("INFO", f"{name} std <= 60", t["std"] <= 60, f"{t['std']:.2f}")
        check("INFO", f"{name} max payout <= 100,000x", maxp <= 10_000_000, f"{maxp / 100:,.0f}x")
        check("INFO", f"{name} CVaR99.9 per stake <= 700", t["cvar_per_stake"] <= 700, f"{t['cvar_per_stake']:.2f}")
        check("INFO", f"{name} CVaR99.9 absolute <= 50,000", t["cvar_abs"] <= 50000, f"{t['cvar_abs']:,.2f}x")
        lim = {5000: 0.05, 10000: 0.01, 25000: 0.005, 50000: 0.001, 100000: 0.0005}
        check("INFO", f"{name} tail probabilities", all(t["tails"][k] <= v for k, v in lim.items()),
              ", ".join(f"P(>={k:,}x)={t['tails'][k]:.6%}" for k in lim))
        check("INFO", f"{name} ETL>40x <= 0.9, ETL>10kx <= 0.8, sum <= 1.5, abs sum <= 10,000",
              t["etl40"] <= 0.9 and t["etl10k"] <= 0.8 and t["etl_sum"] <= 1.5 and t["etl_abs_sum"] <= 10000,
              f"{t['etl40']:.4f}, {t['etl10k']:.4f}, {t['etl_sum']:.4f}, {t['etl_abs_sum']:.4f}")
        check("INFO", f"{name} hit rate at least 1 in 50", t["hit"] >= 1 / 50, f"1 in {1 / t['hit']:.2f}")
        check("INFO", f"{name} no dominant single outcome", t["dominant"] < 0.05, f"largest row {t['dominant']:.4%}")
    spread = max(rtps.values()) - min(rtps.values())
    check("INFO", "RTP spread between modes (Stake: modes need not match inside the band)", True,
          f"{float(spread) * 100:.6f} percentage points")
    # bet-level template: worst-case payout and cost against $50M exposure / $500k cost caps
    maxwin = spec["math"]["wincap"]
    max_bet = min(50_000_000 / maxwin, 500_000 / max(costs))
    check("CRIT", "viable bet-level template (0 failed classes assumed from the checks above)", max_bet >= 1,
          f"largest base bet ${max_bet:,.0f} -> $1,000 template fits: {max_bet >= 1000}")
    (rb.OUT / "compliance.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("CRITICAL:", "FAIL" if crit_fail else "PASS")
    sys.exit(1 if crit_fail else 0)


if __name__ == "__main__":
    main()
