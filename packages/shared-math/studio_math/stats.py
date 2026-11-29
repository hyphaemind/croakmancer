"""Exact statistics for a lookup table (independent of the SDK implementation).

All inputs are the integer CSV values Studio reads: weight (uint64) and payout multiplier in
hundredths of the base bet (100 == 1x). RTP and probabilities are computed with integer arithmetic
and converted to float only for reporting. Definitions follow
https://stake-engine.com/docs/approval-guidelines/math-verification (captured 2026-11-21); where the
docs leave a detail open (tail cut-off for CVaR, >= vs >) the convention of the pinned SDK
(utils/analysis/distribution_functions.py) is used so the two implementations can be cross-checked.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from fractions import Fraction
from typing import Iterable

UINT64_MAX = 2**64 - 1

# Non-critical risk limits and penalty schedule (math-verification page).
RISK_LIMITS = {
    "max_payout_multiplier": 100_000,
    "max_cost_multiplier": 5_000,
    "max_std": 60.0,
    "cvar_per_stake": 700.0,
    "cvar_absolute": 50_000.0,
    "p_5k": 0.05,
    "p_10k": 0.01,
    "p_25k": 0.005,
    "p_50k": 0.001,
    "p_100k": 0.0005,
    "etl_40": 0.9,
    "etl_10k": 0.8,
    "etl_sum": 1.5,
    "etl_abs_sum": 10_000.0,
}
RISK_CLASSES = {
    "Maximum Payout Multiplier": ["max_payout_multiplier"],
    "Cost Multiplier": ["max_cost_multiplier"],
    "Volatility (Std Dev)": ["max_std"],
    "Risk Limit (CVaR)": ["cvar_per_stake", "cvar_absolute"],
    "Expected Tail Liability": ["etl_40", "etl_10k", "etl_sum", "etl_abs_sum"],
    "Tail Probability": ["p_5k", "p_10k", "p_25k", "p_50k", "p_100k"],
}
PENALTY_SCHEDULE = {  # failed classes -> (max exposure USD, max bet cost USD)
    0: (50_000_000, 500_000), 1: (25_000_000, 500_000), 2: (15_000_000, 250_000), 3: (10_000_000, 100_000),
    4: (5_000_000, 50_000), 5: (1_000_000, 10_000), 6: (500_000, 10_000),
}
MAX_TEMPLATE_BASE_BET_USD = 1_000  # "Bet-level templates ... range from a maximum of $1 USD to $1000 USD."

BUCKETS = [0, 1, 2, 5, 10, 20, 50, 100, 250, 500, 1_000, 2_500, 5_000, 10_000, 25_000, 50_000, 100_000]

# Studio-side heuristic only (not a Stake rule): standard deviation bands per volatility label.
VOLATILITY_BANDS = {
    "low": (0.0, 3.0), "medium": (3.0, 7.0), "medium-high": (7.0, 12.0), "high": (12.0, 20.0),
    "very-high": (20.0, math.inf),
}


@dataclass
class ModeStats:
    name: str
    cost: float
    outcomes: int
    nonzero_weight_outcomes: int
    total_weight: int
    rtp: float
    rtp_studio_rounded: float
    hit_rate: float
    hit_frequency_1_in: float
    win_rate: float
    mean_payout_x: float
    average_win_x: float
    std: float
    variance_x: float
    median_payout_x: float
    mean_to_median: float | None
    min_nonzero_win_x: float | None
    max_win_x: float
    max_win_probability: float
    max_win_1_in: float | None
    unique_payouts: int
    dominant_outcome_probability: float
    p_ge: dict[str, float]
    cvar_absolute: float
    cvar_per_stake: float
    etl_40: float
    etl_10k: float
    etl_sum: float
    etl_abs_sum: float
    buckets: list[dict]
    volatility_label: str
    risk_failures: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def studio_round(rtp: float) -> float:
    """RTP rounded to 4 decimals, half away from zero (convention documented in the pinned SDK)."""
    return math.floor(rtp * 1e4 + 0.5) / 1e4


def volatility_label(std: float) -> str:
    for label, (lo, hi) in VOLATILITY_BANDS.items():
        if lo <= std < hi:
            return label
    return "very-high"


def compute_stats(name: str, cost: float, rows: Iterable[tuple[int, int]]) -> ModeStats:
    """``rows`` yields (weight, payout_hundredths) in CSV order."""
    dist: dict[int, int] = {}
    outcomes = nonzero = 0
    max_single = 0
    for weight, payout in rows:
        outcomes += 1
        if weight:
            nonzero += 1
            dist[payout] = dist.get(payout, 0) + weight
            max_single = max(max_single, weight)
    total = sum(dist.values())
    if total == 0:
        raise ValueError(f"mode {name}: total weight is zero")

    payouts = sorted(dist)
    sum_wp = sum(p * w for p, w in dist.items())
    mean_h = Fraction(sum_wp, total)                     # mean payout in hundredths
    rtp = float(mean_h / 100 / Fraction(cost).limit_denominator(10**9))
    var_h = Fraction(sum(w * (p * p) for p, w in dist.items()), total) - mean_h * mean_h
    variance_x = float(var_h) / 10_000
    std = math.sqrt(max(variance_x, 0.0)) / cost
    hits = sum(w for p, w in dist.items() if p > 0)
    wins = sum(w for p, w in dist.items() if p > cost * 100)

    cumulative = 0
    median = 0
    for p in payouts:
        cumulative += dist[p]
        if cumulative * 2 >= total:
            median = p
            break

    max_payout = payouts[-1]
    min_nonzero = next((p for p in payouts if p > 0), None)

    def prob_ge(x_mult: float) -> float:
        threshold = x_mult * 100
        return sum(w for p, w in dist.items() if p >= threshold) / total

    # CVaR at 99.9% (upper tail), SDK convention: tail starts at the first payout whose cumulative
    # probability reaches 0.999 and includes every outcome at or above it.
    cumulative = 0
    tail_start = payouts[0]
    for p in payouts:
        cumulative += dist[p]
        if cumulative / total >= 0.999:
            tail_start = p
            break
    tail_w = sum(w for p, w in dist.items() if p >= tail_start)
    tail_v = sum(w * p for p, w in dist.items() if p >= tail_start)
    cvar_abs = (tail_v / tail_w) / 100 if tail_w else 0.0

    etl40 = sum(w * p for p, w in dist.items() if p >= 40 * cost * 100) / total / 100
    etl10k = sum(w * p for p, w in dist.items() if p >= 10_000 * 100) / total / 100

    buckets = []
    edges = BUCKETS + [math.inf]
    zero_w = dist.get(0, 0)
    buckets.append({"range": "0x", "probability": zero_w / total, "rtp_contribution": 0.0,
                    "outcomes_weighted_share": zero_w / total})
    for lo, hi in zip(edges[:-1], edges[1:]):
        sel = {p: w for p, w in dist.items() if p > 0 and lo * 100 <= p < hi * 100} if lo > 0 else \
              {p: w for p, w in dist.items() if 0 < p < hi * 100}
        if not sel:
            continue
        w_sum = sum(sel.values())
        buckets.append({
            "range": f"[{lo}x, {'inf' if hi == math.inf else str(hi) + 'x'})",
            "probability": w_sum / total,
            "rtp_contribution": sum(p * w for p, w in sel.items()) / total / 100 / cost,
            "outcomes_weighted_share": w_sum / total,
        })

    max_p = dist[max_payout] / total
    stats = ModeStats(
        name=name, cost=cost, outcomes=outcomes, nonzero_weight_outcomes=nonzero, total_weight=total,
        rtp=rtp, rtp_studio_rounded=studio_round(rtp),
        hit_rate=hits / total, hit_frequency_1_in=(total / hits) if hits else math.inf,
        win_rate=wins / total,
        mean_payout_x=float(mean_h) / 100,
        average_win_x=(sum(p * w for p, w in dist.items() if p > 0) / hits / 100) if hits else 0.0,
        std=std, variance_x=variance_x,
        median_payout_x=median / 100,
        mean_to_median=(float(mean_h) / median) if median else None,
        min_nonzero_win_x=(min_nonzero / 100) if min_nonzero is not None else None,
        max_win_x=max_payout / 100, max_win_probability=max_p,
        max_win_1_in=(1 / max_p) if max_payout > 0 else None,
        unique_payouts=len(payouts),
        dominant_outcome_probability=max_single / total,
        p_ge={f"{k:,}x": prob_ge(k) for k in (5_000, 10_000, 25_000, 50_000, 100_000)},
        cvar_absolute=cvar_abs, cvar_per_stake=cvar_abs / cost,
        etl_40=etl40 / cost, etl_10k=etl10k / cost, etl_sum=(etl40 + etl10k) / cost, etl_abs_sum=etl40 + etl10k,
        buckets=buckets, volatility_label=volatility_label(std),
    )
    stats.risk_failures = risk_failures(stats)
    return stats


def risk_failures(s: ModeStats) -> list[str]:
    values = {
        "max_payout_multiplier": s.max_win_x,
        "max_cost_multiplier": s.cost,
        "max_std": s.std,
        "cvar_per_stake": s.cvar_per_stake,
        "cvar_absolute": s.cvar_absolute,
        "p_5k": s.p_ge["5,000x"], "p_10k": s.p_ge["10,000x"], "p_25k": s.p_ge["25,000x"],
        "p_50k": s.p_ge["50,000x"], "p_100k": s.p_ge["100,000x"],
        "etl_40": s.etl_40, "etl_10k": s.etl_10k, "etl_sum": s.etl_sum, "etl_abs_sum": s.etl_abs_sum,
    }
    return [k for k, v in values.items() if v > RISK_LIMITS[k]]


def game_level_checks(modes: list[ModeStats]) -> dict:
    """Critical tests, risk classes and the resulting bet-template viability (game-wide)."""
    critical = []
    for s in modes:
        if not 0.960 <= s.rtp_studio_rounded <= 0.967:
            critical.append(f"[{s.name}] RTP {s.rtp:.4%} outside 96.0%-96.7%")
        if s.max_win_x > 1_000_000:
            critical.append(f"[{s.name}] max win {s.max_win_x:,.2f}x exceeds 1,000,000x")
        if s.cost > 50_000:
            critical.append(f"[{s.name}] cost {s.cost:,}x exceeds 50,000x")
    if modes and min(s.cost for s in modes) != 1.0:
        critical.append("cheapest mode must cost 1.0x")
    for s in modes:
        if s.cost == 1.0 and s.std < 0.6:
            critical.append(f"[{s.name}] base volatility (std {s.std:.3f}) below 0.6")

    failed_classes = sorted(
        cls for cls, checks in RISK_CLASSES.items() if any(c in s.risk_failures for s in modes for c in checks)
    )
    exposure, bet_cost_cap = PENALTY_SCHEDULE[len(failed_classes)]
    top_win = max((s.max_win_x for s in modes), default=0.0)
    top_cost = max((s.cost for s in modes), default=1.0)
    max_base_bet = float(MAX_TEMPLATE_BASE_BET_USD)
    if top_win > 0:
        max_base_bet = min(max_base_bet, exposure / top_win)
    max_base_bet = min(max_base_bet, bet_cost_cap / top_cost)

    advisories = []
    for s in modes:
        if s.hit_rate < 1 / 50:
            advisories.append(f"[{s.name}] non-zero hit rate 1 in {s.hit_frequency_1_in:.1f} is rarer than 1 in 50")
        if s.cost == 1.0 and 1 - s.hit_rate >= 0.9:
            advisories.append(f"[{s.name}] {1 - s.hit_rate:.1%} of rounds pay nothing")
        if s.max_win_1_in and s.max_win_1_in > 10_000_000:
            advisories.append(f"[{s.name}] max win rarer than 1 in 10,000,000 (1 in {s.max_win_1_in:,.0f})")
        if s.dominant_outcome_probability > 0.5 and s.cost == 1.0:
            advisories.append(f"[{s.name}] a single simulation holds {s.dominant_outcome_probability:.1%} of weight")
    rtps = [s.rtp for s in modes]
    if rtps and max(rtps) - min(rtps) > 0.05:
        advisories.append("mode RTPs differ by more than 5%")

    return {
        "critical_failures": critical,
        "risk_failed_classes": failed_classes,
        "max_exposure_usd": exposure,
        "max_bet_cost_usd": bet_cost_cap,
        "max_base_bet_usd": round(max_base_bet, 2),
        "viable_bet_template": max_base_bet >= 1.0,
        "advisories": advisories,
    }
