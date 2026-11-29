"""`studio release-check <game>`: run every critical check and write a readable report.

Writes artifacts/<id>/release-check/<version>.md and .json. Technical checks decide the exit code;
submission blockers that only a person can clear (legal review, Studio uploads, approval) are listed
separately and always keep "ready for submission" at NO until the owner clears them.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

from studio_cli import frontend
from studio_cli.registry import ARTIFACTS, STUDIO_ROOT
from studio_cli.validate import validate_game

RTP_BAND = (0.96, 0.967)
MIN_OUTCOMES = 100_000


def _run(cmd: list[str], cwd: Path | None = None) -> tuple[int, str]:
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd or STUDIO_ROOT)
    return proc.returncode, (proc.stdout + proc.stderr)[-4000:]


def math_checks(spec, profile: str) -> list[dict]:
    out: list[dict] = []
    path = ARTIFACTS / spec.id / "math" / profile / "math-statistics.json"
    if not path.exists():
        return [{"name": "math statistics", "status": "fail", "detail": f"missing; run `studio math {spec.id} --profile {profile}`"}]
    stats = json.loads(path.read_text(encoding="utf-8"))
    gc = stats.get("game_checks", {})
    out.append({"name": "critical math tests", "status": "fail" if gc.get("critical_failures") else "ok",
                "detail": "; ".join(gc.get("critical_failures", [])) or "base mode 1.0x, std >= 0.6, RTP band, max payout/cost"})
    for name, m in stats.get("modes", {}).items():
        if not m:
            out.append({"name": f"mode {name}", "status": "fail", "detail": "no statistics"})
            continue
        problems = []
        if not RTP_BAND[0] <= m["rtp"] <= RTP_BAND[1]:
            problems.append(f"RTP {m['rtp'] * 100:.3f}% outside 96.0-96.7%")
        if m["outcomes"] < MIN_OUTCOMES:
            problems.append(f"{m['outcomes']:,} outcomes < {MIN_OUTCOMES:,}")
        target_max = spec.math["wincap"]
        if m["max_win_x"] > target_max + 1e-9:
            problems.append(f"max win {m['max_win_x']}x exceeds wincap {target_max}x")
        advis = []
        if m["max_win_x"] < target_max:
            advis.append(f"wincap {target_max}x not reached in the published books (max {m['max_win_x']:,.2f}x)")
        if m["cost"] == 1 and m["hit_frequency_1_in"] > 50:
            advis.append(f"hit rate 1 in {m['hit_frequency_1_in']:.1f} rarer than 1 in 50")
        detail = (f"RTP {m['rtp'] * 100:.3f}%, hit 1 in {m['hit_frequency_1_in']:.2f}, std {m['std']:.2f}, "
                  f"max {m['max_win_x']:,.2f}x (1 in {m['max_win_1_in']:,.0f}), {m['outcomes']:,} outcomes")
        status = "fail" if problems else ("warn" if advis else "ok")
        out.append({"name": f"mode {name}", "status": status, "detail": "; ".join(problems + advis) + (" | " if problems or advis else "") + detail})
    out.append({"name": "bet-level template", "status": "ok" if gc.get("viable_bet_template") else "fail",
                "detail": f"failed risk classes {gc.get('risk_failed_classes', [])}, max exposure ${gc.get('max_exposure_usd', 0):,}, "
                          f"max bet cost ${gc.get('max_bet_cost_usd', 0):,}"})
    return out


def release_check(spec, profile: str = "production", run_tests: bool = True, draft: bool = False) -> dict:
    """draft=True checks a `studio package --draft` build (placeholder assets allowed, never submittable)."""
    version = str(spec.data["versions"]["game"]) + ("-draft" if draft else "")
    checks: list[dict] = []
    started = time.time()

    v = validate_game(spec, profile, release=not draft)
    for c in v.checks:
        checks.append({"name": f"validate: {c.name}", "status": "warn" if c.name == "legal status" else c.status, "detail": c.detail})
    checks += math_checks(spec, profile)

    if run_tests:
        code, log = _run([sys.executable, "-m", "pytest", str(spec.root / "tests"), "-q", "-p", "no:cacheprovider"])
        checks.append({"name": "math unit tests (pytest)", "status": "ok" if code == 0 else "fail", "detail": log.strip().splitlines()[-1] if log.strip() else ""})
        for script in ("check", "test", "build-storybook"):
            code = frontend.run_script(spec, script, [])
            checks.append({"name": f"frontend {script}", "status": "ok" if code == 0 else "fail", "detail": f"exit {code}"})

    pkg = ARTIFACTS / spec.id / "release" / version / "release-manifest.json"
    if pkg.exists():
        man = json.loads(pkg.read_text(encoding="utf-8"))
        fe = json.loads((pkg.parent / "reports" / "frontend-validation.json").read_text(encoding="utf-8"))
        checks.append({"name": "release package", "status": "ok",
                       "detail": f"{len(man['files'])} files hashed, frontend {fe['bytes'] / 1024 / 1024:.2f} MiB in {fe['files']} files"})
    else:
        checks.append({"name": "release package", "status": "fail",
                       "detail": f"missing; run `studio package {spec.id}{' --draft' if draft else ''}`"})

    status = spec.data.get("status", {})
    blockers = []
    if status.get("legal") != "CLEARED":
        blockers.append(f"Legal review: status.legal is {status.get('legal')} (docs/LICENSING_AND_IP_REVIEW.md)")
    if not status.get("real_money_approved"):
        blockers.append("Owner has not approved this title for real-money publication (status.real_money_approved=false)")
    if draft:
        blockers.append("Draft package: assets with status placeholder must be replaced or approved (studio validate --release)")
    blockers += [
        "Studio uploads (front + math versions), tile editor, distribution choice and approval request are manual owner actions",
        "Manual QA on a Stake staging launch (real sessionID/rgs_url), social mode and replay URL",
    ]
    technical_ok = not any(c["status"] == "fail" for c in checks)
    report = {
        "game": spec.id, "version": version, "profile": profile, "created": time.strftime("%Y-%m-%d %H:%M:%S"),
        "seconds": round(time.time() - started, 1), "ok": technical_ok, "ready_for_submission": False,
        "checks": checks, "submission_blockers": blockers,
    }
    out_dir = ARTIFACTS / spec.id / "release-check"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{version}.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    md = [f"# Release check - {spec.title} {version}", "",
          f"Profile `{profile}`, {report['created']}, {report['seconds']} s.", "",
          f"**Technical checks: {'PASS' if technical_ok else 'FAIL'}**  |  **Ready for submission: NO** (manual blockers below)", "",
          "| Status | Check | Detail |", "|---|---|---|"]
    md += [f"| {c['status'].upper()} | {c['name']} | {str(c['detail']).replace('|', '/')} |" for c in checks]
    md += ["", "## Submission blockers (owner)", ""] + [f"- {b}" for b in blockers] + [""]
    (out_dir / f"{version}.md").write_text("\n".join(md), encoding="utf-8")
    for c in checks:
        print(f"  [{c['status'].upper():4s}] {c['name']}: {c['detail']}")
    print(f"\nTechnical checks: {'PASS' if technical_ok else 'FAIL'}; ready for submission: NO "
          f"({len(blockers)} manual blockers). Report: {(out_dir / f'{version}.md').relative_to(STUDIO_ROOT)}")
    return report
