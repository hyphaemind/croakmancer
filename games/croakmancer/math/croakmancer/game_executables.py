"""Croakmancer mechanics: Royal Sneeze, Hex Hour, Hex Wheel spells, Hex Toads, Royal Hoard, Backfire Candles.

Everything below is decided by the math (seeded SDK RNG) and written to the book; the frontend only
replays the events. Rules (also in design/GDD.md):

Board and pays
    6x5 scatter pays (SDK Scatter module): 8+ of one paying symbol anywhere wins and tumbles away.
    Hexbooks (S) and Hex Toads (T) never pay and never tumble away.

Royal Sneeze (base game, mechanics.royal_sneeze.modes)
    With probability `chance` per base reveal, after the reveal and before the first evaluation, Croakus
    casts Fireball (every low symbol burns, gaps tumble in from the reel strip) or Transmute (one low type
    present on the board becomes one premium everywhere, in place). Emits spellCast (+ tumbleBoard).

Hex Hour (free spins)
    4/5/6+ Hexbooks: 10/12/15 spins; 3+ Hexbooks at the end of a Hex Hour spin: +5 spins (retrigger).
    Bought bonuses use the distribution's `hex_hour` block (spins, starting stage, starting Royal Hoard).
    Every spin: updateFreeSpin -> reveal (rows of the current stage, reel set of the stage) -> Hex Wheel
    spell (spellCast) -> evaluation/tumbles -> Hex Toads -> Backfire Candles -> retrigger check.

Hex Wheel spells: fireball, transmute (as above), toadStorm, dud.
    toadStorm: N = draw(toad_count), N = max(N, min_toads[stage]); N distinct cells that are neither a
    Hexbook nor a toad get a Hex Toad with a plate drawn from `plates` (or `plates_by_stage[stage]` when the
    distribution defines it) (toadDrop).

Hex Toads (end of the spin's tumble sequence)
    Winning spin: spin win x (sum of plates + Royal Hoard if stage >= hoard_active_from) (toadMultiply).
    Dead spin (spin win 0): the plates are added to the Royal Hoard (toadToPond).

Backfire Candles
    Every dead Hex Hour spin lights one candle (meterCharge, max 9). Reaching thresholds 3/6/9 enters
    stage 1/2/3 (stageUp): +3 spins each; stage 2 grows the board to 6x6 and doubles the Royal Hoard;
    stage 3 grows it to 6x7 and every Toad Storm drops at least 2 toads. Board size and the matching reel
    set apply from the next spin. Royal Hoard and candles live within one Hex Hour (one round).

Hex Hour rules added in math 0.4.0 (mechanics.hex_hour_rules, overridable per distribution `extra`)
    toad_storm_after_stage_up: the spin right after a stage-up always casts Toad Storm (spellCast with
        guaranteed true). A bought bonus with `hex_hour.opening_toad_storm` also opens with one.
    hoard_cash_out: when Hex Hour ends (last spin played, no win cap), the Royal Hoard pays its value x the
        base bet (hoardPayout, then setTotalWin), truncated at the round's win cap.
    crown_toad (enabled per distribution): from stage `crown_from_stage`, the first Toad Storm crowns its
        biggest toad (highest plate; ties: lowest reel, then lowest row) (crownToad phase crowned). The Crown
        Toad never leaves the board: it keeps its cell between spins (on every later reveal it covers the
        symbol drawn there: crownToad phase held), like every Hex Toad it never pays, burns or tumbles away
        and only slides down when symbols below it tumble away. Its plate joins every winning spin's toads
        (so the Royal Hoard applies to every winning spin); on a dead spin it stays and does not feed the Hoard.
    Double Hex (hex_wheel.double_hex): an extra Hex Wheel segment whose weight rises with the stage. It casts
        two different spells drawn from `pairs` (Dud never pairs), always resolved in the order Fireball,
        Transmute, Toad Storm, so toads land on the burned/transmuted board (two spellCast events with combo
        true and comboIndex 0 and 1). With hex_hour_rules.double_hex_every_spin every spin is a Double Hex, and
        a guaranteed Toad Storm spin draws its pair among the pairs that include Toad Storm.
"""

import random

from game_calculations import GameCalculations
from game_events import (
    crown_toad_event,
    hex_hour_start_event,
    hoard_payout_event,
    meter_charge_event,
    spell_cast_event,
    stage_up_event,
    toad_drop_event,
    toad_multiply_event,
    toad_to_pond_event,
    tumble_event,
)
from src.calculations.statistics import get_random_outcome
from src.events.events import fs_trigger_event, reveal_event, set_total_event


class GameExecutables(GameCalculations):
    # ----- configuration -------------------------------------------------------------------
    def mech_cfg(self, key: str) -> dict:
        """mechanics.<key> from game.yaml, overridden per key by the current distribution's `extra.<key>`."""
        base = dict(self.mechanics.get(key) or {})
        override = self.get_current_distribution_conditions().get(key) or {}
        return {**base, **override}

    @property
    def backfire_cfg(self) -> dict:
        return self.mechanics["backfire"]

    @property
    def thresholds(self) -> dict:
        return {int(k): int(v) for k, v in self.backfire_cfg["thresholds"].items()}

    @property
    def lows(self) -> list:
        return list(self.mechanics["lows"])

    @property
    def toad_symbol(self) -> str:
        return self.mechanics.get("toad_symbol", "T")

    def in_free_game(self) -> bool:
        return self.gametype == self.config.freegame_type

    def base_rows(self) -> int:
        return int(self.backfire_cfg["rows"][0])

    def stage_rows(self) -> int:
        return int(self.backfire_cfg["rows"][self.stage])

    def hoard_active(self) -> bool:
        return self.stage >= int(self.backfire_cfg["hoard_active_from"])

    def min_toads(self) -> int:
        return int(self.backfire_cfg["min_toads"][self.stage])

    @property
    def rules(self) -> dict:
        return self.mech_cfg("hex_hour_rules")

    def crown_enabled(self) -> bool:
        return bool(self.rules.get("crown_toad")) and self.stage >= int(self.rules.get("crown_from_stage", 3))

    def reset_hex_state(self) -> None:
        self.combo_index = None
        self.stage, self.charges, self.hoard = 0, 0, 0
        self.spin_dead = False
        self.pending_toad_storm = False
        self.crown_sym, self.crown_pos = None, None
        self.set_rows(self.base_rows())

    def set_rows(self, rows: int) -> None:
        self.config.num_rows = [int(rows)] * self.config.num_reels

    # ----- board ---------------------------------------------------------------------------
    def draw_board(self, emit_event: bool = True, trigger_symbol: str = "scatter") -> None:
        """Base reveals of a distribution with `natural_trigger` draw unforced boards.

        The SDK forces 4/5/6 Hexbooks onto the entry reveal of every `force_freegame` distribution, so a
        Hex Hour completed by Hexbooks that drop in with tumbles or a Royal Sneeze Fireball (counted by the
        rules, about 47% of natural triggers) could never appear in the books. With `natural_trigger` the
        reveal is drawn from the strips like any base spin and the round repeats (SDK check_repeat on
        force_freegame) until Hex Hour triggers, so every trigger path is represented at its natural rate.
        """
        if self.gametype == self.config.basegame_type and self.get_current_distribution_conditions().get("natural_trigger"):
            self.create_board_reelstrips()
            if emit_event:
                reveal_event(self)
            return
        super().draw_board(emit_event, trigger_symbol)

    def cells(self) -> list[tuple[int, int]]:
        return [(r, c) for r in range(len(self.board)) for c in range(len(self.board[r]))]

    def toads_on_board(self) -> list:
        return [((r, c), int(self.board[r][c].multiplier)) for r, c in self.cells()
                if self.board[r][c].name == self.toad_symbol]

    def crown_cell(self) -> tuple[int, int] | None:
        """Current cell of the Crown Toad (tracked by identity: tumbles move it with gravity)."""
        if self.crown_sym is None:
            return None
        return next(((r, c) for r, c in self.cells() if self.board[r][c] is self.crown_sym), None)

    def hold_crown(self) -> None:
        """New reveal: the Crown Toad stays on its cell and covers the symbol drawn there."""
        if self.crown_sym is None:
            return
        r, c = self.crown_pos
        covered = self.board[r][c].name
        self.board[r][c] = self.crown_sym
        self.get_special_symbols_on_board()
        crown_toad_event(self, "held", (r, c), int(self.crown_sym.multiplier), covered)

    def draw_stage_board(self) -> None:
        """Reveal on the current stage's board size, with that size's reel set (distribution `stage_reels`)."""
        rows = self.stage_rows() if self.in_free_game() else self.base_rows()
        self.set_rows(rows)
        cond = self.get_current_distribution_conditions()
        stage_reels = cond.get("stage_reels")
        if not (self.in_free_game() and stage_reels):
            self.draw_board(emit_event=True)
            return
        saved = cond["reel_weights"]
        cond["reel_weights"] = {**saved, self.config.freegame_type: dict(stage_reels[rows])}
        try:
            self.draw_board(emit_event=True)
        finally:
            cond["reel_weights"] = saved

    # ----- spells --------------------------------------------------------------------------
    def cast_fireball(self, source: str) -> None:
        burned = [(c, self.board[c[0]][c[1]].name) for c in self.cells() if self.board[c[0]][c[1]].name in self.lows]
        spell_cast_event(self, "fireball", source, burned, None)
        if not burned:
            return
        for (r, c), _ in burned:
            self.board[r][c].explode = True
        self.tumble_board()
        tumble_event(self, [c for c, _ in burned])

    def cast_transmute(self, source: str, cfg: dict) -> None:
        present = sorted({self.board[r][c].name for r, c in self.cells()} & set(self.lows))
        low = str(get_random_outcome({s: 1 for s in (present or self.lows)}))
        premium = str(get_random_outcome(dict(cfg["transmute_to"])))
        changed = [((r, c), low) for r, c in self.cells() if self.board[r][c].name == low]
        for (r, c), _ in changed:
            self.board[r][c] = self.create_symbol(premium)
        spell_cast_event(self, "transmute", source, changed, {"from": low, "to": premium})
        self.get_special_symbols_on_board()

    def cast_toad_storm(self, source: str, cfg: dict, guaranteed: bool = False) -> None:
        count = max(int(get_random_outcome({int(k): v for k, v in cfg["toad_count"].items()})), self.min_toads())
        eligible = [c for c in self.cells()
                    if not self.board[c[0]][c[1]].check_attribute("scatter") and self.board[c[0]][c[1]].name != self.toad_symbol]
        chosen = sorted(random.sample(eligible, min(count, len(eligible))))
        stage_plates = (cfg.get("plates_by_stage") or {}).get(self.stage)  # optional per-stage plate weights
        plates = {int(k): v for k, v in (stage_plates or cfg["plates"]).items()}
        toads = []
        for r, c in chosen:
            plate = int(get_random_outcome(plates))
            toads.append(((r, c), plate, self.board[r][c].name))
            toad = self.create_symbol(self.toad_symbol)
            toad.assign_attribute({"multiplier": plate})
            self.board[r][c] = toad
        spell_cast_event(self, "toadStorm", source, [], None, guaranteed)
        toad_drop_event(self, toads, self.min_toads())
        self.get_special_symbols_on_board()
        if toads and self.crown_sym is None and self.in_free_game() and self.crown_enabled():
            best = max(p for _, p, _ in toads)
            (r, c), plate, _ = next(t for t in toads if t[1] == best)  # toads are in (reel, row) order
            self.crown_sym, self.crown_pos = self.board[r][c], (r, c)
            crown_toad_event(self, "crowned", (r, c), plate, None)

    def cast_spell(self, spell: str, source: str, cfg: dict, guaranteed: bool = False) -> None:
        if spell == "fireball":
            self.cast_fireball(source)
        elif spell == "transmute":
            self.cast_transmute(source, cfg)
        elif spell == "toadStorm":
            self.cast_toad_storm(source, cfg, guaranteed)
        elif spell == "dud":
            spell_cast_event(self, "dud", source, [], None)
        else:  # pragma: no cover - game.yaml typo
            raise ValueError(f"unknown spell {spell}")

    def royal_sneeze(self) -> None:
        cfg = self.mech_cfg("royal_sneeze")
        if self.betmode not in cfg.get("modes", []) or random.random() >= float(cfg["chance"]):
            return
        self.cast_spell(str(get_random_outcome(dict(cfg["spells"]))), "royalSneeze", cfg)

    SPELL_ORDER = ("fireball", "transmute", "toadStorm")  # fixed Double Hex resolution order

    def wheel_weights(self, cfg: dict) -> dict:
        """Hex Wheel segments at the current stage: the spells plus the Double Hex segment for this stage."""
        weights = dict(cfg["spells"])
        dh = cfg.get("double_hex") or {}
        weight = (dh.get("weight") or {}).get(self.stage, 0)
        if weight:
            weights["doubleHex"] = weight
        return weights

    def cast_double_hex(self, cfg: dict, guaranteed: bool = False) -> None:
        pairs = {k: v for k, v in cfg["double_hex"]["pairs"].items() if not guaranteed or "toadStorm" in k.split("+")}
        pair = sorted(str(get_random_outcome(pairs)).split("+"), key=self.SPELL_ORDER.index)
        assert len(set(pair)) == 2 and "dud" not in pair, pair
        try:
            for index, spell in enumerate(pair):
                self.combo_index = index
                self.cast_spell(spell, "hexWheel", cfg, guaranteed=guaranteed and spell == "toadStorm")
        finally:
            self.combo_index = None

    def hex_wheel(self) -> None:
        cfg = self.mech_cfg("hex_wheel")
        every = bool(self.rules.get("double_hex_every_spin"))
        if self.pending_toad_storm:  # spin after a stage-up (or a bought opening): no wheel draw
            self.pending_toad_storm = False
            if every:
                self.cast_double_hex(cfg, guaranteed=True)
            else:
                self.cast_spell("toadStorm", "hexWheel", cfg, guaranteed=True)
            return
        spell = "doubleHex" if every else str(get_random_outcome(self.wheel_weights(cfg)))
        if spell == "doubleHex":
            self.cast_double_hex(cfg)
        else:
            self.cast_spell(spell, "hexWheel", cfg)

    # ----- evaluation sequence -------------------------------------------------------------
    def play_reveal(self) -> None:
        self.draw_stage_board()
        if self.in_free_game():
            self.hold_crown()
            self.hex_wheel()
        else:
            self.royal_sneeze()
        self.evaluate_board()
        self.emit_tumble_win_events()
        while self.win_data["totalWin"] > 0 and not self.wincap_triggered:
            self.tumble_game_board()
            self.evaluate_board()
            self.emit_tumble_win_events()
        if self.in_free_game():
            self.resolve_toads()
            if self.crown_sym is not None:
                self.crown_pos = self.crown_cell()
        self.end_tumble_sequence()

    def resolve_toads(self) -> None:
        toads = self.toads_on_board()
        spin_win = int(round(self.win_manager.spin_win * 100))
        self.spin_dead = spin_win == 0
        if not toads:
            return
        crown = self.crown_cell()
        if self.spin_dead:
            pond = [t for t in toads if t[0] != crown]  # the Crown Toad stays on the board
            if pond:
                added = sum(p for _, p in pond)
                self.hoard += added
                toad_to_pond_event(self, pond, added)
        elif not self.wincap_triggered:
            plates = sum(p for _, p in toads)
            hoard = self.hoard if self.hoard_active() else 0
            multiplier = plates + hoard
            win = spin_win * multiplier
            self.win_manager.set_spin_win(win / 100)
            crown_info = (crown, int(self.crown_sym.multiplier)) if crown is not None else None
            toad_multiply_event(self, toads, plates, hoard, multiplier, spin_win, win, crown_info)
            self.evaluate_wincap()

    # ----- Hex Hour ------------------------------------------------------------------------
    def update_freespin_amount(self, scatter_key: str = "scatter") -> None:
        """Bought bonuses play a fixed number of spins (distribution `hex_hour.spins`), whatever the reveal shows."""
        spins = (self.get_current_distribution_conditions().get("hex_hour") or {}).get("spins")
        if spins and self.gametype == self.config.basegame_type:
            self.tot_fs = int(spins)
            fs_trigger_event(self, basegame_trigger=True, freegame_trigger=False)
        else:
            super().update_freespin_amount(scatter_key)

    def start_hex_hour(self) -> None:
        hh = self.get_current_distribution_conditions().get("hex_hour") or {}
        self.stage = int(hh.get("stage", 0))
        self.charges = self.thresholds[self.stage] if self.stage else 0
        self.hoard = int(hh.get("hoard", 0))
        self.pending_toad_storm = bool(hh.get("opening_toad_storm"))
        self.crown_sym, self.crown_pos = None, None
        hex_hour_start_event(self)

    def charge_meter(self) -> None:
        if not self.spin_dead or self.charges >= int(self.backfire_cfg["max_charges"]):
            return
        self.charges += 1
        meter_charge_event(self)
        for stage, threshold in sorted(self.thresholds.items()):
            if self.charges == threshold and stage > self.stage:
                self.stage_up(stage)

    def stage_up(self, stage: int) -> None:
        self.stage = stage
        extra = int(self.backfire_cfg["extra_spins"])
        self.tot_fs += extra
        doubled = stage == int(self.backfire_cfg["hoard_doubles_at"])
        if doubled:
            self.hoard *= 2
        if self.rules.get("toad_storm_after_stage_up"):
            self.pending_toad_storm = True
        stage_up_event(self, extra, doubled)

    def pay_hoard(self) -> None:
        """Royal Hoard cash-out at the end of Hex Hour: hoard x base bet, truncated at the win cap."""
        if not self.rules.get("hoard_cash_out") or self.hoard <= 0 or self.wincap_triggered:
            return
        before = int(round(min(self.win_manager.running_bet_win, self.config.wincap) * 100))
        full = int(self.hoard) * 100
        paid = min(full, int(round(self.config.wincap * 100)) - before)
        self.win_manager.reset_spin_win()
        self.win_manager.update_spinwin(self.hoard)
        hoard_payout_event(self, int(self.hoard), paid, paid < full)
        self.win_manager.update_gametype_wins(self.gametype)
        self.win_manager.reset_spin_win()
        self.evaluate_wincap()
        set_total_event(self)

    def run_hex_hour(self) -> None:
        self.reset_fs_spin()
        self.start_hex_hour()
        while self.fs < self.tot_fs and not self.wincap_triggered:
            self.update_freespin()
            self.play_reveal()
            if not self.wincap_triggered:
                self.charge_meter()
                if self.check_fs_condition():
                    self.require_trigger_entry()
                    self.update_fs_retrigger_amt()
            self.win_manager.update_gametype_wins(self.gametype)
        self.pay_hoard()
        self.end_freespin()
        self.set_rows(self.base_rows())
