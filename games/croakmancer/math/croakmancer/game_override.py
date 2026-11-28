"""Overrides of SDK state functions for Croakmancer."""

from game_executables import GameExecutables


class GameStateOverride(GameExecutables):
    def assign_special_sym_function(self):
        # Hex Toads get their plate from the Hex Wheel (cast_toad_storm), not from distribution mult_values.
        self.special_symbol_functions = {}

    def reset_book(self):
        super().reset_book()
        self.reset_hex_state()
        # The board is rebuilt with the base size (reset_book runs before the rows are restored above).
        self.board = [[[] for _ in range(self.config.num_rows[x])] for x in range(self.config.num_reels)]
