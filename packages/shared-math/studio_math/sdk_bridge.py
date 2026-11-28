"""Bind the official Math SDK to a studio game folder without modifying or copying the SDK.

The SDK resolves every game path as ``os.path.join(PATH_TO_GAMES, game_id, ...)`` where
``PATH_TO_GAMES`` defaults to ``upstream/math-sdk/games``. Each studio title keeps an SDK-shaped
folder at ``games/<id>/math/<id>/``; rebinding ``PATH_TO_GAMES`` to ``games/<id>/math`` makes the
SDK read reels and write its library/ outputs there, with no subclassing and no symlinks.

``PATH_TO_GAMES`` is imported *by name* in several SDK modules, so every module that already
imported it is patched too. tests/test_sdk_bridge.py fails if upstream adds a new importer that is
not listed in ``PATH_IMPORTERS`` (the check runs against the pinned submodule).
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ENV_GAMES_PATH = "STUDIO_MATH_GAMES_PATH"
STUDIO_ROOT = Path(__file__).resolve().parents[3]
UPSTREAM_MATH = STUDIO_ROOT / "upstream" / "math-sdk"

# Every upstream module that does `from src.config.paths import PATH_TO_GAMES`.
PATH_IMPORTERS = (
    "src.config.config",
    "src.config.output_filenames",
    "optimization_program.run_script",
    "utils.game_analytics.get_pay_splits",
    "utils.game_analytics.get_symbol_hits",
    "utils.game_analytics.print_all_results",
)


def bind_games_path(math_dir: str | Path) -> str:
    """Point the SDK's PATH_TO_GAMES at ``math_dir`` (the folder that contains ``<game_id>/``)."""
    path = str(Path(math_dir).resolve())
    os.environ[ENV_GAMES_PATH] = path
    import src.config.paths as sdk_paths  # noqa: PLC0415 - must import after sys.path is ready

    sdk_paths.PATH_TO_GAMES = path
    for name in PATH_IMPORTERS:
        module = sys.modules.get(name)
        if module is not None and hasattr(module, "PATH_TO_GAMES"):
            module.PATH_TO_GAMES = path
    return path


def rebind_loaded_modules() -> None:
    """Re-apply the binding to modules imported after bind_games_path (cheap and idempotent)."""
    path = os.environ.get(ENV_GAMES_PATH)
    if path:
        bind_games_path(path)


def prepare_game_imports(sdk_game_dir: Path) -> None:
    """Make the SDK game's bare-module imports (``from gamestate import GameState``) resolvable."""
    game_dir = str(sdk_game_dir.resolve())
    if game_dir not in sys.path:
        sys.path.insert(0, game_dir)
    bind_games_path(sdk_game_dir.parent)


def sdk_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(UPSTREAM_MATH), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        )
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def find_path_importers() -> list[str]:
    """Scan the pinned SDK for modules importing PATH_TO_GAMES (used by the drift test)."""
    found = []
    for py in UPSTREAM_MATH.rglob("*.py"):
        rel = py.relative_to(UPSTREAM_MATH)
        if rel.parts[0] in {"games", "docs", "tests"}:
            continue
        text = py.read_text(encoding="utf-8", errors="ignore")
        if "import" in text and "PATH_TO_GAMES" in text and "src.config.paths" in text:
            module = ".".join(rel.with_suffix("").parts)
            if module != "src.config.paths":
                found.append(module)
    return sorted(found)
