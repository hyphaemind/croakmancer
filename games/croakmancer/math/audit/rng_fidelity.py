"""RNG fidelity of the Hex Wheel / Toad Storm / Transmute draws in the published natural books.

Reads the tallies written by replay_books.py (out/replay_<mode>.json, natural = non-wincap books) and runs a
Pearson chi-square test against the design weights (game.yaml mechanics, brief 12.3). Bonus books of the buy
modes are not filtered by outcome (only zero-pay bonuses are rejected, which practically never happen), so
their spell draws should match the weights. Base-mode Royal Sneeze tallies are biased by criteria acceptance
(the "0" criteria keeps only dead spins, "basegame" rejects triggers) and are reported, not tested; the
natural sneeze effect is measured by natural_base_probe.py instead.

Usage: .venv/Scripts/python.exe games/croakmancer/math/audit/rng_fidelity.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay_books as rb  # noqa: E402

import yaml  # noqa: E402

# Design weights, read from game.yaml (the published rules): mechanics.hex_wheel plus each mode's natural
# `freegame` distribution `extra.hex_wheel` overrides (plates_by_stage, double_hex). Max-win books use their own
# search wheel and are excluded (natural = non-wincap books).
SPEC = yaml.safe_load((rb.GAME / "game.yaml").read_text(encoding="utf-8"))
WHEEL = SPEC["mechanics"]["hex_wheel"]
TRANSMUTE = dict(WHEEL["transmute_to"])
TOADS = {int(k): v for k, v in WHEEL["toad_count"].items()}


def mode_wheel(mode: str) -> dict:
    extra = (SPEC["math"]["bet_modes"][mode]["distributions"]["freegame"].get("extra") or {}).get("hex_wheel") or {}
    return {**WHEEL, **extra}


def wheel_weights(mode: str, stage: int) -> dict:
    w = mode_wheel(mode)
    out = dict(w["spells"])
    dh = ((w.get("double_hex") or {}).get("weight") or {}).get(stage, 0)
    if dh:
        out["doubleHex"] = dh
    return out


def plate_weights(mode: str, stage: int) -> dict:
    w = mode_wheel(mode)
    return {int(k): v for k, v in ((w.get("plates_by_stage") or {}).get(stage) or w["plates"]).items()}


def min_two(toads: dict) -> dict:
    """Toad count with the stage-3 minimum of 2 applied: draws of 1 become 2."""
    out = {}
    for n, w in toads.items():
        out[max(n, 2)] = out.get(max(n, 2), 0) + w
    return out


def gammq(a, x):
    """Regularized upper incomplete gamma Q(a, x) (Numerical Recipes series / continued fraction)."""
    if x <= 0:
        return 1.0
    gln = math.lgamma(a)
    if x < a + 1:
        ap, s, d = a, 1.0 / a, 1.0 / a
        for _ in range(1000):
            ap += 1
            d *= x / ap
            s += d
            if abs(d) < abs(s) * 1e-15:
                break
        return 1 - s * math.exp(-x + a * math.log(x) - gln)
    b, c, d = x + 1 - a, 1e300, 1 / (x + 1 - a)
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c
        c = 1e-300 if abs(c) < 1e-300 else c
        d = 1 / d
        h *= d * c
        if abs(d * c - 1) < 1e-15:
            break
    return math.exp(-x + a * math.log(x) - gln) * h


def chi2(observed: dict, weights: dict):
    n = sum(observed.get(k, 0) for k in weights)
    W = sum(weights.values())
    stat = sum((observed.get(k, 0) - n * w / W) ** 2 / (n * w / W) for k, w in weights.items())
    extra = sum(v for k, v in observed.items() if k not in weights)
    return n, stat, len(weights) - 1, gammq((len(weights) - 1) / 2, stat / 2), extra


def main():
    rows = []
    for mode in ("base", "ante", "bribe", "backfire", "decree", "toadpocalypse"):
        path = rb.OUT / f"replay_{mode}.json"
        if not path.exists():
            continue
        agg = json.loads(path.read_text())["aggregates"]
        get = lambda prefix: {k.split("|")[-1]: v for k, v in agg.items() if k.startswith(prefix)}  # noqa: E731
        tests = []
        for stage in range(4):
            single = get(f"wheel|{mode}|nat|stage{stage}|single|")
            dh = sum(get(f"double_hex|{mode}|nat|stage{stage}|").values())
            obs = {**single, **({"doubleHex": dh} if dh else {})}
            if sum(obs.values()) >= 200:
                tests.append((f"Hex Wheel segment stage {stage}", obs, wheel_weights(mode, stage)))
            pl = {int(k): v for k, v in get(f"plate_by|{mode}|nat|stage{stage}|").items()}
            if sum(pl.values()) >= 200:
                tests.append((f"plate stage {stage}", pl, plate_weights(mode, stage)))
        tests += [
            ("Toad Storm count (stage 0-2)", {int(k): v for k, v in get("toads|nat|min1|").items()}, TOADS),
            ("Toad Storm count (stage 3, min 2)", {int(k): v for k, v in get("toads|nat|min2|").items()}, min_two(TOADS)),
            ("Transmute target (Hex Wheel)", get("transmute_to|hexWheel|nat|"), TRANSMUTE),
        ]
        if mode in ("base", "ante"):
            tests.append(("Transmute target (Royal Sneeze)", get("transmute_to|royalSneeze|nat|"), TRANSMUTE))
        for name, obs, w in tests:
            if sum(obs.values()) == 0:
                continue
            n, stat, df, p, extra = chi2(obs, w)
            rows.append((mode, name, n, stat, df, p, extra))
            print(f"{mode:13s} {name:36s} n={n:>9,} chi2={stat:8.2f} df={df} p={p:.3f} outside-design={extra}")
        sn = get("spell|royalSneeze|nat|")
        if sn:
            print(f"{mode:13s} Royal Sneeze spells (criteria-biased, not tested): {sn}")
    low = [r for r in rows if r[5] < 0.001 or r[6]]
    print(f"tests {len(rows)}, p < 0.001 or outside design: {len(low)}")
    (rb.OUT / "rng_fidelity.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
