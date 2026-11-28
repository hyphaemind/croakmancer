"""`studio package <game>`: assemble a release folder for one game version.

    artifacts/<id>/release/<game version>/
      frontend/            static build (index.html at the root, relative paths)
      math/                index.json + lookUpTable_<mode>_0.csv + books_<mode>.jsonl.zst (exact SDK publish files)
      reports/             math-statistics.json, math-validation.json, math-report.md, frontend-validation.json,
                           asset-licenses.json, validation.json
      submission/          tile/cover source art, description.md, rules.md, checklist.md
      release-manifest.json  sha256 + size of every file above

Nothing is uploaded or submitted: Studio uploads, agreements and approval requests stay manual.
An existing release folder is never overwritten unless --force; approved versions must get a new version.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path

from studio_cli import frontend
from studio_cli.registry import ARTIFACTS, STUDIO_ROOT
from studio_cli.validate import validate_game

FRONTEND_MAX_FILES_WARN = 2000
ALLOWED_EXTERNAL = (
    # Namespace and library documentation strings embedded in svelte/pixi bundles (never fetched).
    "http://www.w3.org/", "https://www.w3.org/", "https://svelte.dev/e/", "http://www.pixijs.com/", "https://pixijs.com/",
    "https://github.com/pixijs", "https://example.com",
)


@dataclass
class PackageResult:
    game: str
    version: str
    out: Path | None = None
    steps: list[tuple[str, str, str]] = field(default_factory=list)  # (name, ok|warn|fail, detail)

    def step(self, name: str, status: str, detail: str = "") -> None:
        self.steps.append((name, status, detail))
        print(f"  [{status.upper():4s}] {name}: {detail}", flush=True)

    @property
    def ok(self) -> bool:
        return not any(s == "fail" for _, s, _ in self.steps)

    def summary(self) -> str:
        head = f"{self.game} {self.version}: {'PACKAGED' if self.ok else 'PACKAGING FAILED'}"
        return head + (f" -> {self.out.relative_to(STUDIO_ROOT)}" if self.out and self.ok else "")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_static_build(build: Path) -> dict:
    """Stake serves the front end as static files: index.html at the root, relative URLs, no server code."""
    report: dict = {"errors": [], "warnings": [], "files": 0, "bytes": 0, "largest": []}
    index = build / "index.html"
    if not index.exists():
        report["errors"].append("index.html is not at the root of the build")
        return report
    files = [p for p in build.rglob("*") if p.is_file()]
    report["files"] = len(files)
    report["bytes"] = sum(p.stat().st_size for p in files)
    report["largest"] = [{"file": p.relative_to(build).as_posix(), "bytes": p.stat().st_size}
                         for p in sorted(files, key=lambda p: -p.stat().st_size)[:8]]
    for p in files:
        if p.suffix in {".php", ".py", ".cjs"} or p.name in {"package.json", ".env"} or "server" in p.relative_to(build).parts:
            report["errors"].append(f"non-static file in build: {p.relative_to(build).as_posix()}")
        if p.suffix == ".map":
            report["warnings"].append(f"source map shipped: {p.relative_to(build).as_posix()}")
    html = index.read_text(encoding="utf-8", errors="replace")
    for attr, url in re.findall(r'(src|href)="([^"]+)"', html):
        if url.startswith("/") and not url.startswith("//"):
            report["errors"].append(f"absolute path in index.html {attr}: {url} (must be relative)")
    for p in files:
        if p.suffix not in {".html", ".js", ".css"}:
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        for url in set(re.findall(r"https?://[\w.-]+[^\s\"'`)]*", text)):
            if not url.startswith(ALLOWED_EXTERNAL):
                report["warnings"].append(f"external URL in {p.relative_to(build).as_posix()}: {url[:80]}")
    for p in files:
        if p.suffix in {".html", ".js"} and b"STUDIO_FIXTURE_TRANSPORT" in p.read_bytes():
            report["errors"].append(f"fixture/demo transport found in {p.relative_to(build).as_posix()} (demo build?)")
    report["warnings"] = sorted(set(report["warnings"]))[:40]
    if report["files"] > FRONTEND_MAX_FILES_WARN:
        report["warnings"].append(f"{report['files']} files in the build")
    return report


def _md_list(items: list[str]) -> str:
    return "\n".join(f"- {i}" for i in items)


def write_submission(spec, out: Path, stats: dict | None, validation: dict, draft: bool = False) -> None:
    sub = out / "submission"
    sub.mkdir(parents=True, exist_ok=True)
    src = spec.root / "assets" / "submission"
    for f in sorted(src.glob("*")) if src.exists() else []:
        if f.is_file():
            shutil.copy2(f, sub / f.name)
    data = spec.data
    modes = spec.bet_modes
    lines = [f"# {spec.title}", "", data.get("description", "").strip(), "",
             f"- Board: {data['board']['reels']} reels, rows {spec.rows()}",
             f"- Win mechanic: {data['mechanics']['win_type']}",
             f"- Target RTP: {spec.math['rtp'] * 100:.2f}%  |  Max win: {spec.math['wincap']:,}x  |  Volatility: {spec.math.get('volatility', 'n/a')}",
             "- Modes: " + ", ".join(f"{name} ({m['cost']}x)" for name, m in modes.items())]
    (sub / "description.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    rules = [f"# {spec.title} - rules summary (source for the in-game rules)", ""]
    for name, m in modes.items():
        s = (stats or {}).get("modes", {}).get(name) or {}
        rtp = f"{s['rtp'] * 100:.2f}%" if s.get("rtp") is not None else "n/a"
        mx = f"{s['max_win_x']:,.2f}x" if s.get("max_win_x") is not None else "n/a"
        rules.append(f"- Mode `{name}`: cost {m['cost']}x the base bet, RTP {rtp}, maximum win {mx}.")
    rules += ["", "The in-game rules must state each mode's cost, RTP and maximum win, and include the general disclaimer",
              "(packages/slot-game/src/messages.ts `disclaimer`)."]
    (sub / "rules.md").write_text("\n".join(rules) + "\n", encoding="utf-8")
    checklist = render_checklist(spec, stats, validation, sub, draft)
    (sub / "checklist.md").write_text(checklist, encoding="utf-8")


def render_checklist(spec, stats: dict | None, validation: dict, sub: Path, draft: bool = False) -> str:
    gc = (stats or {}).get("game_checks", {})
    modes = (stats or {}).get("modes", {})
    status = spec.data.get("status", {})

    def box(ok: bool) -> str:
        return "[x]" if ok else "[ ]"

    rtp_ok = bool(modes) and all(m and 0.96 <= m["rtp"] <= 0.967 for m in modes.values())
    sims_ok = bool(modes) and all(m and m["outcomes"] >= 100_000 for m in modes.values())
    files = {p.name for p in sub.glob("*")}
    auto = [
        (box(validation.get("ok", False)), "`studio validate` passes (schema, reels, events, social wording, assets, math report)"),
        (box(bool(modes) and not gc.get("critical_failures")), f"Math critical tests pass {gc.get('critical_failures') or ''}"),
        (box(rtp_ok), "Every mode RTP within 96.0%-96.7%"),
        (box(sims_ok), "At least 100,000 outcomes per mode"),
        (box(gc.get("viable_bet_template", False)), f"A bet-level template fits (non-critical failed classes: {gc.get('risk_failed_classes', [])})"),
        (box("tile_background.webp" in files and "tile_foreground.png" in files), "Tile source art present (background + transparent foreground PNG)"),
        (box("cover_background.webp" in files), "16:9 cover art source present"),
        (box(not draft), "Release asset rules (no `status: placeholder` assets) - draft packages skip this rule"),
    ]
    manual = [
        "Legal review of the developer agreement / Game Licence Terms completed (status in game.yaml is "
        f"`{status.get('legal')}`) - see docs/LICENSING_AND_IP_REVIEW.md",
        "Studio account, team and identity verification completed by the owner (never automated)",
        "Front version uploaded in Studio (frontend/ folder) and math version uploaded (math/ folder)",
        "3:4 tile and 16:9 cover built in the Studio tile editor (no wording, multipliers or 'BONUS' text in the art)",
        "Game rules show each mode's cost, RTP and max win, plus the general disclaimer",
        "Social mode reviewed on stake.us-style launch (`social=true`) for every screen, incl. replay",
        "Replay URL tested in Studio (`replay=true&game=&version=&mode=&event=`)",
        "Distribution choice made in the submission form",
        "Approval request submitted manually by the owner after explicit authorization",
    ]
    out = [f"# Submission checklist - {spec.title} {spec.data['versions']['game']}{' (DRAFT)' if draft else ''}", "",
           "Generated by `studio package`. Automated items are re-checked on every package; manual items",
           "must be confirmed by a person. Real-money approval: "
           f"`{status.get('real_money_approved', False)}`.", "", "## Automated", ""]
    out += [f"- {b} {t}" for b, t in auto]
    out += ["", "## Manual (owner)", ""] + [f"- [ ] {t}" for t in manual] + [""]
    return "\n".join(out)


def package_game(spec, profile: str = "production", skip_build: bool = False, force: bool = False,
                 draft: bool = False) -> PackageResult:
    """draft=True allows assets with status placeholder and writes to <version>-draft (never submittable)."""
    version = str(spec.data["versions"]["game"]) + ("-draft" if draft else "")
    result = PackageResult(spec.id, version)
    out = ARTIFACTS / spec.id / "release" / version
    if (out / "release-manifest.json").exists() and not force:
        result.step("version", "fail", f"{out.relative_to(STUDIO_ROOT)} already exists; bump versions.game in game.yaml "
                                       "(approved versions are frozen) or pass --force for an unreleased draft")
        return result
    if spec.data.get("status", {}).get("release") == "approved" and not force:
        result.step("version", "fail", "status.release is 'approved': this version is frozen")
        return result

    validation = validate_game(spec, profile, release=not draft)
    result.step("validate", "ok" if validation.ok else "fail",
                ", ".join(f"{c.name}={c.status}" for c in validation.checks if c.status != "ok") or "all checks ok")
    if not validation.ok:
        return result

    if not skip_build:
        code = frontend.run_script(spec, "build", [])
        result.step("frontend build", "ok" if code == 0 else "fail", f"exit {code}")
        if code:
            return result
    build = spec.frontend_dir / "build"
    fe = check_static_build(build)
    result.step("static frontend", "fail" if fe["errors"] else ("warn" if fe["warnings"] else "ok"),
                "; ".join(fe["errors"][:5]) or f"{fe['files']} files, {fe['bytes'] / 1024 / 1024:.2f} MiB")
    if fe["errors"]:
        return result

    from studio_math.publish_validator import validate_publish_dir  # noqa: PLC0415

    publish = spec.sdk_game_dir / "library" / "publish_files"
    expected = {name: {"cost": m["cost"], "max_win": spec.math["wincap"]} for name, m in spec.bet_modes.items()}
    custom = {p.name.removesuffix(".schema.json") for p in (spec.root / "events").glob("*.schema.json")}
    t0 = time.time()
    pub = validate_publish_dir(publish, known_event_types=custom, expected=expected)
    result.step("math publish files", "ok" if pub.ok else "fail",
                f"{len(pub.modes)} modes validated in {time.time() - t0:.0f}s" if pub.ok else "; ".join(pub.errors[:5]))
    if not pub.ok:
        return result
    manifest_path = ARTIFACTS / spec.id / "math" / profile / "run-manifest.json"
    if not manifest_path.exists():
        result.step("math profile", "fail", f"no {profile} math run recorded; run `studio math {spec.id} --profile {profile}`")
        return result
    run_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if run_manifest.get("profile") != "production":
        result.step("math profile", "warn", f"math built with profile '{run_manifest.get('profile')}' (not production)")

    if out.exists():
        shutil.rmtree(out)
    (out / "reports").mkdir(parents=True)
    shutil.copytree(build, out / "frontend")
    (out / "math").mkdir()
    index = json.loads((publish / "index.json").read_text(encoding="utf-8"))
    names = {"index.json"} | {m["events"] for m in index["modes"]} | {m["weights"] for m in index["modes"]}
    for name in sorted(names):
        shutil.copy2(publish / name, out / "math" / name)
    extra = sorted(p.name for p in publish.iterdir() if p.name not in names)
    result.step("math files", "ok", f"{len(names)} files copied" + (f"; not shipped (not in index.json): {extra}" if extra else ""))

    reports = out / "reports"
    stats_src = ARTIFACTS / spec.id / "math" / profile
    for name in ("math-statistics.json", "math-report.md", "run-manifest.json"):
        if (stats_src / name).exists():
            shutil.copy2(stats_src / name, reports / name)
    (reports / "math-validation.json").write_text(json.dumps(pub.to_dict(), indent=2, default=str), encoding="utf-8")
    (reports / "frontend-validation.json").write_text(json.dumps(fe, indent=2), encoding="utf-8")
    (reports / "validation.json").write_text(json.dumps(validation.to_dict(), indent=2), encoding="utf-8")
    import yaml  # noqa: PLC0415

    assets = yaml.safe_load((spec.root / "assets" / "manifest.yaml").read_text(encoding="utf-8"))
    (reports / "asset-licenses.json").write_text(json.dumps(assets, indent=2, default=str), encoding="utf-8")
    stats = json.loads((reports / "math-statistics.json").read_text(encoding="utf-8")) if (reports / "math-statistics.json").exists() else None
    write_submission(spec, out, stats, validation.to_dict(), draft)
    result.step("reports + submission", "ok", "reports/, submission/ written")

    files = sorted(p for p in out.rglob("*") if p.is_file())
    rel = {p.relative_to(out).as_posix(): {"bytes": p.stat().st_size, "sha256": sha256(p)} for p in files}
    release_manifest = {
        "game": spec.id, "title": spec.title, "versions": spec.data["versions"], "profile": profile,
        "status": spec.data.get("status", {}), "draft": draft, "created": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "math_payout_sha256": {m.name: m.payout_sha256 for m in pub.modes},
        "files": rel,
    }
    (out / "release-manifest.json").write_text(json.dumps(release_manifest, indent=2), encoding="utf-8")
    total = sum(v["bytes"] for v in rel.values())
    result.step("release manifest", "ok", f"{len(rel)} files, {total / 1024 / 1024:.1f} MiB hashed")
    result.out = out
    return result
