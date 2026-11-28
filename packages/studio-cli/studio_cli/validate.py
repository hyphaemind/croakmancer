"""`studio validate <game>`: fast static checks that need no simulation or build.

Checks: game.yaml schema, legal/release status, reel lock hashes, generated frontend config in sync,
custom event schemas vs frontend handlers, social-mode wording of the title's own strings, asset manifest
(asset pipeline verify), and the last math validation report for the profile (if any).
"""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path, PureWindowsPath

from studio_cli import frontend
from studio_cli.registry import STUDIO_ROOT, last_report
from studio_schemas.social import find_restricted

ASSET_CLI = STUDIO_ROOT / "packages" / "asset-pipeline" / "bin" / "studio-assets.mjs"


@dataclass
class Check:
    name: str
    status: str  # ok | warn | fail | skip
    detail: str = ""


@dataclass
class ValidationResult:
    game: str
    checks: list[Check] = field(default_factory=list)

    def add(self, name: str, status: str, detail: str = "") -> None:
        self.checks.append(Check(name, status, detail))

    @property
    def ok(self) -> bool:
        return not any(c.status == "fail" for c in self.checks)

    def to_dict(self) -> dict:
        return {"game": self.game, "ok": self.ok, "checks": [c.__dict__ for c in self.checks]}

    def print(self) -> None:
        width = max(len(c.name) for c in self.checks)
        for c in self.checks:
            print(f"  [{c.status.upper():4s}] {c.name.ljust(width)}  {c.detail}")
        print(f"{self.game}: {'VALID' if self.ok else 'INVALID'}")


def _ts_strings(path: Path) -> dict[str, str]:
    """key -> string literal for simple `key: '...'` entries of an i18n module."""
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    return {m.group(1): m.group(3) for m in re.finditer(r"(\w+)\s*:\s*(['\"])((?:\\.|(?!\2).)*)\2", text)}


def check_reels(spec, result: ValidationResult) -> None:
    lock = spec.sdk_game_dir / "reels" / "reels.lock.json"
    if not lock.exists():
        result.add("reels", "fail", f"{lock.relative_to(STUDIO_ROOT)} missing (run `studio math {spec.id} --generate-reels`)")
        return
    from studio_math.reels import matches_reel_hash  # noqa: PLC0415

    data = json.loads(lock.read_text(encoding="utf-8"))
    bad = []
    for name, info in data.get("sets", {}).items():
        # Earlier locks may use Windows separators even in a Linux checkout.
        path = lock.parent / PureWindowsPath(info["file"]).name
        if not path.exists() or not matches_reel_hash(path, info["sha256"]):
            bad.append(name)
    if bad:
        result.add("reels", "fail", f"reel files changed since generation: {', '.join(bad)} (regenerate explicitly or restore)")
    else:
        result.add("reels", "ok", f"{len(data.get('sets', {}))} reel sets match reels.lock.json")


def check_events(spec, result: ValidationResult) -> None:
    schemas = sorted((spec.root / "events").glob("*.schema.json"))
    handlers = spec.frontend_dir / "src" / "game" / "handlers.ts"
    events_ts = spec.frontend_dir / "src" / "game" / "events.ts"
    text = (handlers.read_text(encoding="utf-8") if handlers.exists() else "") + (events_ts.read_text(encoding="utf-8") if events_ts.exists() else "")
    missing = []
    for schema in schemas:
        name = schema.name.removesuffix(".schema.json")
        try:
            json.loads(schema.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            result.add(f"event {name}", "fail", f"invalid JSON schema: {exc}")
            continue
        if not re.search(rf"\b{re.escape(name)}\b", text):
            missing.append(name)
    if missing:
        result.add("custom events", "fail", f"no frontend handler/guard for: {', '.join(missing)}")
    else:
        result.add("custom events", "ok", f"{len(schemas)} custom event schema(s), all handled")


def check_social(spec, result: ValidationResult) -> None:
    i18n = spec.frontend_dir / "src" / "i18n"
    en, social = _ts_strings(i18n / "en.ts"), _ts_strings(i18n / "sweeps_en.ts")
    problems = []
    for key, text in en.items():
        resolved = social.get(key, text)
        hits = find_restricted(resolved)
        if hits:
            problems.append(f"{key} ({', '.join(hits)})")
    if problems:
        result.add("social wording", "fail", "add sweeps_en overrides for: " + "; ".join(problems[:8]))
    else:
        result.add("social wording", "ok", f"{len(en)} title strings clean in social mode (shared strings: frontend tests)")


def check_assets(spec, result: ValidationResult, release: bool = False) -> None:
    manifest = spec.root / "assets" / "manifest.yaml"
    if not manifest.exists():
        result.add("assets", "fail", "assets/manifest.yaml missing")
        return
    cmd = ["node", str(ASSET_CLI), "verify", str(spec.root)] + (["--release"] if release else [])
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=STUDIO_ROOT)
    lines = [ln for ln in proc.stdout.splitlines() if ln.startswith("ERROR")]
    summary = next((ln for ln in reversed(proc.stdout.splitlines()) if "verify" in ln), proc.stderr.strip()[-200:])
    if proc.returncode == 0:
        result.add("assets", "ok", summary)
    else:
        result.add("assets", "fail", f"{summary}; " + " | ".join(lines[:5]))


def check_math_report(spec, profile: str, result: ValidationResult) -> None:
    rep = last_report(spec.id, profile)
    if rep is None:
        result.add(f"math ({profile})", "skip", f"no report yet (run `studio math {spec.id} --profile {profile}`)")
        return
    if rep.get("ok"):
        modes = ", ".join(f"{m['name']} {m['books']:,} books" for m in rep.get("modes", []))
        result.add(f"math ({profile})", "ok", f"publish files valid: {modes}")
    else:
        result.add(f"math ({profile})", "fail", "; ".join(rep.get("errors", [])[:5]))


def validate_game(spec, profile: str = "development", release: bool = False) -> ValidationResult:
    result = ValidationResult(spec.id)
    if spec.errors:
        result.add("game.yaml", "fail", "; ".join(str(e) for e in spec.errors[:8]))
        return result
    result.add("game.yaml", "warn" if spec.warnings else "ok", "; ".join(str(w) for w in spec.warnings[:5]))
    status = spec.data.get("status", {})
    legal = status.get("legal", "missing")
    result.add("legal status", "warn" if legal != "CLEARED" else "ok",
               f"{legal}; real_money_approved={status.get('real_money_approved', False)} (submission stays manual)")
    check_reels(spec, result)
    if spec.frontend_dir.exists():
        in_sync = frontend.generated_in_sync(spec)
        result.add("frontend config", "ok" if in_sync else "fail",
                   "src/generated/game.ts matches game.yaml" if in_sync else f"stale: run `studio frontend {spec.id} check` to regenerate")
        check_events(spec, result)
        check_social(spec, result)
    else:
        result.add("frontend", "fail", "frontend/ missing")
    check_assets(spec, result, release)
    check_math_report(spec, profile, result)
    return result
