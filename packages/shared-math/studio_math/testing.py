"""In-process harness for game math tests and fixture generation.

Loads one title's SDK modules (purging the bare module names of any previously loaded title) and
plays single deterministic rounds exactly like the SDK runner does (same seed rule: sim + 1).
"""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

from studio_math import sdk_bridge
from studio_schemas.game_schema import load_game

GAME_MODULES = ("game_config", "gamestate", "game_override", "game_executables", "game_calculations",
                "game_events", "game_optimization")
_INSERTED: list[str] = []


class GameHarness:
    def __init__(self, game_dir: str | Path):
        self.spec = load_game(game_dir)
        if self.spec.errors:
            raise ValueError("\n".join(map(str, self.spec.errors)))
        for name in GAME_MODULES:
            sys.modules.pop(name, None)
        for previous in _INSERTED:
            while previous in sys.path:
                sys.path.remove(previous)
        _INSERTED.clear()
        _INSERTED.append(str(self.spec.sdk_game_dir.resolve()))
        sdk_bridge.prepare_game_imports(self.spec.sdk_game_dir)
        game_config = importlib.import_module("game_config")
        gamestate = importlib.import_module("gamestate")
        sdk_bridge.rebind_loaded_modules()
        self.config = game_config.GameConfig()
        self.gamestate = gamestate.GameState(self.config)

    def criteria(self, mode: str) -> list[str]:
        bm = self.gamestate.get_betmode(mode)
        return [d.get_criteria() for d in bm.get_distributions()]

    def play(self, mode: str, sim: int, criteria: str | None = None) -> dict:
        """Play simulation ``sim`` of ``mode`` under ``criteria`` and return its book (JSON dict).

        Default criteria cycles through the mode's distributions except ``wincap`` (forced max-win
        rounds can need many redraws).
        """
        from src.wins.win_manager import WinManager  # noqa: PLC0415

        gs = self.gamestate
        bm = gs.get_betmode(mode)
        if criteria is None:
            options = [c for c in self.criteria(mode) if c != "wincap"] or self.criteria(mode)
            criteria = options[sim % len(options)]
        gs.config.wincap = bm.get_wincap()
        gs.win_manager = WinManager(gs.config.basegame_type, gs.config.freegame_type, bm.get_wincap())
        gs.library, gs._library_lines, gs._event_examples = {}, [], {}
        gs.recorded_events, gs._payout_ints = {}, []
        gs.betmode = mode
        gs.criteria = criteria
        gs.run_spin(sim)
        return json.loads(gs._library_lines[-1])
