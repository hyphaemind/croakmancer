"""Human-readable and machine-readable math reports."""

from __future__ import annotations

import json
import math
from pathlib import Path

from studio_math.sdk_bridge import STUDIO_ROOT


def _fmt_prob(p: float) -> str:
    if p <= 0:
        return "0"
    return f"{p:.6%} (1 in {1 / p:,.0f})"


def artifacts_dir(game_id: str, profile: str) -> Path:
    return STUDIO_ROOT / "artifacts" / game_id / "math" / profile


def _clean(obj):
    if isinstance(obj, float) and (math.isinf(obj) or math.isnan(obj)):
        return None
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_clean(v) for v in obj]
    return obj


def render_markdown(spec, profile: str, report, manifest: dict) -> str:
    lines = [
        f"# Math report: {spec.title} ({spec.id})",
        "",
        f"- Profile: `{profile}`  |  Math version: `{spec.data['versions']['math']}`  |  "
        f"Optimised: `{manifest['optimized']}`",
        f"- Math SDK commit: `{manifest['math_sdk_commit']}`",
        f"- Target RTP (game.yaml): {spec.math['rtp']:.2%}  |  Wincap: {spec.math['wincap']:,}x  |  "
        f"Volatility target: {spec.math['volatility']}",
        f"- Publish files: {'VALID' if report.ok else 'INVALID'}",
        "",
        "Payouts in the lookup tables are integers in hundredths of the base bet (100 = 1x).",
        "RTP and probabilities are weighted by the lookup-table weights (the distribution Stake serves).",
        "",
        "## Modes",
        "",
        "| Mode | Cost | Books | RTP | Hit rate | Win rate (> cost) | Avg win | Std | Max win | Max-win odds | Volatility |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for m in report.modes:
        s = m.stats
        if not s:
            lines.append(f"| {m.name} | {m.cost:g}x | {m.books} | - | - | - | - | - | - | - | - |")
            continue
        lines.append(
            f"| {m.name} | {s.cost:g}x | {m.books:,} | {s.rtp:.4%} | 1 in {s.hit_frequency_1_in:.2f} | "
            f"{s.win_rate:.2%} | {s.average_win_x:.2f}x | {s.std:.2f} | {s.max_win_x:,.2f}x | "
            f"{'1 in ' + format(s.max_win_1_in, ',.0f') if s.max_win_1_in else '-'} | {s.volatility_label} |"
        )
    gc = report.game_checks
    lines += ["", "## Stake Engine checks", ""]
    if gc:
        lines.append("Critical tests: " + ("PASS" if not gc["critical_failures"] else "FAIL"))
        lines += [f"- {c}" for c in gc["critical_failures"]]
        lines.append("")
        lines.append(f"Failed non-critical risk classes: {len(gc['risk_failed_classes'])} "
                     f"({', '.join(gc['risk_failed_classes']) or 'none'})")
        lines.append(f"Max exposure ${gc['max_exposure_usd']:,} / max bet cost ${gc['max_bet_cost_usd']:,} "
                     f"-> max base bet ${gc['max_base_bet_usd']:,} "
                     f"({'viable' if gc['viable_bet_template'] else 'NOT viable: below $1'})")
        if gc["advisories"]:
            lines += ["", "Advisories (not automatic failures):"] + [f"- {a}" for a in gc["advisories"]]
    else:
        lines.append("Not evaluated (publish files invalid).")
    for m in report.modes:
        s = m.stats
        lines += ["", f"## Mode `{m.name}`", ""]
        if m.errors:
            lines += ["Errors:"] + [f"- {e}" for e in m.errors] + [""]
        if m.warnings:
            lines += ["Warnings:"] + [f"- {w}" for w in m.warnings] + [""]
        if not s:
            continue
        lines += [
            f"- Lookup rows: {m.rows:,} ({s.nonzero_weight_outcomes:,} with non-zero weight); total weight {s.total_weight:,}",
            f"- Unique payouts: {s.unique_payouts:,}; unique event sequences: {m.unique_event_sequences:,}",
            f"- Median payout {s.median_payout_x:.2f}x; mean/median {s.mean_to_median if s.mean_to_median else '-'}",
            f"- Smallest win {s.min_nonzero_win_x}x; largest single-outcome weight share {s.dominant_outcome_probability:.4%}",
            f"- CVaR(99.9%) {s.cvar_absolute:,.2f}x absolute, {s.cvar_per_stake:,.2f} per stake",
            f"- ETL40 {s.etl_40:.4f}, ETL10k {s.etl_10k:.4f}; P(>=5,000x) {_fmt_prob(s.p_ge['5,000x'])}",
            f"- Books: {m.books_bytes:,} bytes compressed, {m.books_uncompressed_bytes:,} uncompressed; "
            f"largest round {m.max_round_bytes:,} bytes",
            f"- Risk-limit failures: {', '.join(s.risk_failures) or 'none'}",
            "",
            "| Payout range | Probability | RTP contribution |",
            "|---|---|---|",
        ]
        lines += [f"| {b['range']} | {b['probability']:.6%} | {b['rtp_contribution']:.4%} |" for b in s.buckets]
        lines += ["", "Event types: " + ", ".join(f"{k} ({v:,})" for k, v in m.event_type_counts.items())]
    lines += ["", "## Reproducibility", "", "```json", json.dumps(manifest["inputs"], indent=2), "```", ""]
    return "\n".join(lines)


def write_reports(spec, profile: str, report, manifest: dict) -> Path:
    out = artifacts_dir(spec.id, profile)
    out.mkdir(parents=True, exist_ok=True)
    stats = {m.name: (m.stats.to_dict() if m.stats else None) for m in report.modes}
    (out / "math-statistics.json").write_text(json.dumps(_clean({"game": spec.id, "profile": profile,
                                                                   "modes": stats,
                                                                   "game_checks": report.game_checks}),
                                                            indent=2), encoding="utf-8")
    (out / "math-validation.json").write_text(json.dumps(_clean(report.to_dict()), indent=2), encoding="utf-8")
    (out / "run-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (out / "math-report.md").write_text(render_markdown(spec, profile, report, manifest), encoding="utf-8")
    return out
