"""Reusable game-state flows built only from Math SDK primitives.

``StudioMechanics`` is a mixin placed in a game's class chain *before* the SDK ``Executables``:

    class GameCalculations(StudioMechanics, Executables): ...

It provides the evaluation step and the standard base/free-spin flows for the four SDK win types,
following the structure of the official samples (0_0_lines, 0_0_ways, 0_0_scatter, 0_0_cluster):

    lines / ways      : draw -> evaluate -> free spins on scatter trigger
    scatter / cluster : draw -> evaluate -> tumble while winning -> end-tumble -> free spins

Game-specific mechanics belong in the game's own game_executables.py / game_override.py; override
``evaluate_board`` or the hooks ``before_evaluation`` / ``after_evaluation`` instead of copying flows.
Every flow emits only standard SDK events (reveal, winInfo, setWin, setTotalWin, finalWin,
freeSpinTrigger, freeSpinRetrigger, updateFreeSpin, freeSpinEnd, tumbleBoard, updateTumbleWin,
setTumbleWin, wincap), so the frontend contract stays the documented one.
"""

from __future__ import annotations

from src.calculations.cluster import Cluster
from src.calculations.lines import Lines
from src.calculations.scatter import Scatter
from src.calculations.statistics import get_random_outcome
from src.calculations.ways import Ways
from src.events.events import set_total_event, set_win_event

TUMBLING = {"scatter", "cluster"}


class StudioMechanics:
    """Standard evaluation and spin flows. Requires SDK Executables/GeneralGameState in the MRO."""

    # ----- configuration helpers ------------------------------------------------------------
    @property
    def win_type(self) -> str:
        return self.config.win_type

    @property
    def mechanics(self) -> dict:
        return getattr(self.config, "studio_spec", {}).get("mechanics", {})

    # ----- special symbols ------------------------------------------------------------------
    def assign_special_sym_function(self):
        functions = {}
        if self.mechanics.get("wild_multipliers"):
            for wild in self.config.special_symbols.get("wild", []):
                functions[wild] = [self.assign_mult_property]
        for sym in self.config.special_symbols.get("multiplier", []):
            functions.setdefault(sym, [])
            if self.assign_mult_property not in functions[sym]:
                functions[sym].append(self.assign_mult_property)
        self.special_symbol_functions = functions

    def assign_mult_property(self, symbol) -> None:
        """Attach a multiplier drawn from the distribution's ``mult_values`` for the current gametype."""
        values = self.get_current_distribution_conditions().get("mult_values", {}).get(self.gametype)
        multiplier = get_random_outcome(values) if values else 1
        symbol.assign_attribute({"multiplier": multiplier})

    # ----- evaluation -----------------------------------------------------------------------
    def before_evaluation(self) -> None:
        """Hook: runs after the board is drawn and before wins are evaluated."""

    def after_evaluation(self) -> None:
        """Hook: runs after wins of a reveal (or each tumble step) are evaluated."""

    def evaluate_board(self) -> None:
        """Evaluate the current board for the configured win type and update the win manager."""
        wild_key = "wild"
        # game.yaml mechanics.multiplier_strategy maps to the SDK argument of the same meaning:
        # "symbol" (multipliers carried by symbols), "global" (self.global_multiplier), "board" (ways only).
        strategy = self.mechanics.get("multiplier_strategy", "symbol")
        if self.win_type == "lines":
            self.win_data = Lines.get_lines(
                self.board, self.config, wild_key=wild_key, wild_sym=self.config.studio_wild_symbol,
                multiplier_method=strategy if strategy in ("symbol", "global", "combined") else "symbol",
                global_multiplier=self.global_multiplier,
            )
            Lines.record_lines_wins(self)
            self.win_manager.update_spinwin(self.win_data["totalWin"])
            Lines.emit_linewin_events(self)
        elif self.win_type == "ways":
            self.win_data = Ways.get_ways_data(
                self.config, self.board, global_multiplier=self.global_multiplier,
                multiplier_strategy=strategy if strategy in ("symbol", "global", "board") else "symbol",
            )
            if self.win_data["totalWin"] > 0:
                Ways.record_ways_wins(self)
                self.win_manager.update_spinwin(self.win_data["totalWin"])
            Ways.emit_wayswin_events(self)
        elif self.win_type == "scatter":
            self.win_data = Scatter.get_scatterpay_wins(self.config, self.board, global_multiplier=self.global_multiplier)
            Scatter.record_scatter_wins(self)
            self.win_manager.tumble_win = self.win_data["totalWin"]
            self.win_manager.update_spinwin(self.win_data["totalWin"])
        elif self.win_type == "cluster":
            clusters = Cluster.get_clusters(self.board, wild_key)
            # The pinned SDK returns (board, return_data, total_win) and leaves return_data["totalWin"] at 0.
            self.board, self.win_data, total_win = Cluster.evaluate_clusters(
                config=self.config, board=self.board, clusters=clusters,
                global_multiplier=self.global_multiplier, return_data={"totalWin": 0, "wins": []},
            )
            self.win_data["totalWin"] = total_win
            Cluster.record_cluster_wins(self)
            self.win_manager.tumble_win = self.win_data["totalWin"]
            self.win_manager.update_spinwin(self.win_data["totalWin"])
        else:  # pragma: no cover - validated by game.yaml schema
            raise ValueError(f"unsupported win type {self.win_type}")

    def play_reveal(self) -> None:
        """Draw, evaluate and (for tumbling games) cascade until no further win."""
        self.draw_board(emit_event=True)
        self.before_evaluation()
        self.evaluate_board()
        self.after_evaluation()
        if self.win_type in TUMBLING:
            self.emit_tumble_win_events()
            while self.win_data["totalWin"] > 0 and not self.wincap_triggered:
                self.tumble_game_board()
                self.on_tumble()
                self.evaluate_board()
                self.after_evaluation()
                self.emit_tumble_win_events()
            self.end_tumble_sequence()
        else:
            self.evaluate_wincap()

    def on_tumble(self) -> None:
        """Hook: runs after each tumble, before re-evaluation (e.g. increment a global multiplier)."""

    def end_tumble_sequence(self) -> None:
        if self.win_manager.spin_win > 0:
            set_win_event(self)
        set_total_event(self)

    # ----- spin flows -----------------------------------------------------------------------
    def studio_run_spin(self, sim: int) -> None:
        self.reset_seed(sim)
        self.repeat = True
        while self.repeat:
            self.reset_book()
            self.play_reveal()
            self.win_manager.update_gametype_wins(self.gametype)
            if self.config.freespin_triggers.get(self.gametype) and self.check_fs_condition() \
                    and self.check_freespin_entry():
                self.run_freespin_from_base()
            self.evaluate_finalwin()
            self.check_repeat()
        self.imprint_wins()

    def studio_run_freespin(self) -> None:
        self.reset_fs_spin()
        while self.fs < self.tot_fs and not self.wincap_triggered:
            self.update_freespin()
            self.play_reveal()
            if self.config.freespin_triggers.get(self.gametype) and self.check_fs_condition():
                self.require_trigger_entry()
                self.update_fs_retrigger_amt()
            self.win_manager.update_gametype_wins(self.gametype)
        self.end_freespin()

    def require_trigger_entry(self, scatter_key: str = "scatter") -> None:
        """The SDK indexes freespin_triggers by the exact scatter count; fail with a clear message instead of
        a KeyError when game.yaml does not cover a reachable count (common on large cluster/scatter boards)."""
        count = self.count_special_symbols(scatter_key)
        table = self.config.freespin_triggers[self.gametype]
        if count not in table:
            raise ValueError(f"{self.gametype}: {count} scatters landed but mechanics.free_spins.triggers.{self.gametype} "
                             f"only defines {sorted(table)}; add an entry for every reachable count")

    def check_repeat(self) -> None:
        """SDK repeat rules plus the sample games' criteria checks (exact win criteria, non-zero basegame)."""
        super().check_repeat()
        if self.repeat is False:
            win_criteria = self.get_current_betmode_distributions().get_win_criteria()
            if win_criteria is not None and self.final_win != win_criteria:
                self.repeat = True
                return
            if win_criteria is None and self.final_win == 0:
                self.repeat = True
