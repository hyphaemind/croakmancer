"""Game registry: games are discovered from games/<id>/game.yaml (the filesystem is the registry)."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from studio_schemas.game_schema import GAME_ID_RE, GameSpec, load_game

STUDIO_ROOT = Path(__file__).resolve().parents[3]
GAMES_DIR = STUDIO_ROOT / "games"
TEMPLATE = GAMES_DIR / "_template"
ARTIFACTS = STUDIO_ROOT / "artifacts"
TEXT_SUFFIXES = {".py", ".md", ".yaml", ".yml", ".json", ".ts", ".js", ".svelte", ".html", ".txt", ".cjs", ".css"}
SKIP_DIRS = {"node_modules", ".svelte-kit", "build", "dist", "library", "__pycache__", "storybook-static", "generated"}


class StudioError(Exception):
    pass


def game_dirs() -> list[Path]:
    return sorted(p.parent for p in GAMES_DIR.glob("*/game.yaml") if not p.parent.name.startswith("_"))


def resolve_game(game: str) -> Path:
    path = Path(game)
    if path.is_dir() and (path / "game.yaml").exists():
        return path.resolve()
    candidate = GAMES_DIR / game
    if (candidate / "game.yaml").exists():
        return candidate
    known = ", ".join(p.name for p in game_dirs()) or "none"
    raise StudioError(f"unknown game '{game}' (known: {known})")


def load(game: str, validate: bool = True) -> GameSpec:
    return load_game(resolve_game(game), validate=validate)


def last_report(game_id: str, profile: str) -> dict | None:
    path = ARTIFACTS / game_id / "math" / profile / "math-validation.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def title_from_id(game_id: str) -> str:
    return " ".join(w.capitalize() for w in game_id.split("-"))


def create_game(game_id: str, title: str | None = None, source: Path = TEMPLATE) -> Path:
    """Copy the template (or another game used as a structural starting point) into games/<id>."""
    if not GAME_ID_RE.match(game_id):
        raise StudioError("game id must be a lowercase slug: ^[a-z][a-z0-9-]{2,40}$")
    target = GAMES_DIR / game_id
    if target.exists():
        raise StudioError(f"{target} already exists")
    title = title or title_from_id(game_id)
    if re.search(r"stake", title, re.I):
        raise StudioError("titles must not contain Stake branding")
    source_id = "__GAME_ID__" if source == TEMPLATE else source.name

    def ignore(_dir: str, names: list[str]) -> set[str]:
        return {n for n in names if n in SKIP_DIRS or n.endswith(".egg-info")}

    shutil.copytree(source, target, ignore=ignore)
    # rename SDK-shaped math folder and any path containing the source id
    for path in sorted(target.rglob(f"*{source_id}*"), key=lambda p: -len(p.parts)):
        path.rename(path.with_name(path.name.replace(source_id, game_id)))
    replacements = {"__GAME_ID__": game_id, "__TITLE__": title}
    if source != TEMPLATE:
        replacements[source_id] = game_id
    for file in target.rglob("*"):
        if file.is_file() and file.suffix in TEXT_SUFFIXES:
            text = file.read_text(encoding="utf-8")
            new = text
            for old, value in replacements.items():
                new = new.replace(old, value)
            if new != text:
                file.write_text(new, encoding="utf-8")
    return target
