"""Custom book events for Croakmancer. JSON schemas: games/croakmancer/events/*.schema.json.

Positions follow the SDK convention for padded boards (include_padding: true): ``row`` is the board row
+ 1, exactly like ``winInfo`` and ``tumbleBoard`` emitted by the SDK. Amounts are hundredths of the base
bet, multipliers and the Royal Hoard are plain integers. Keep "index" and "type" as the first two keys.
"""

from src.events.events import json_ready_sym


def _pos(reel: int, row: int) -> dict:
    return {"reel": int(reel), "row": int(row) + 1}


def _add(gamestate, event_type: str, **fields) -> None:
    gamestate.book.add_event({"index": len(gamestate.book.events), "type": event_type, **fields})


def hex_hour_start_event(gs) -> None:
    rules = gs.rules
    _add(gs, "hexHourStart", stage=gs.stage, charges=gs.charges, hoard=gs.hoard,
         hoardActive=gs.hoard_active(), rows=gs.stage_rows(), minToads=gs.min_toads(), totalFs=int(gs.tot_fs),
         hoardCashOut=bool(rules.get("hoard_cash_out")), crownToad=bool(rules.get("crown_toad")),
         openingToadStorm=bool(gs.pending_toad_storm))


def spell_cast_event(gs, spell: str, source: str, cells: list, transmute: dict | None, guaranteed: bool = False) -> None:
    """cells: [((reel, row), symbol_before)]; guaranteed: Toad Storm cast by rule (after a stage-up or a bought
    opening), not drawn from the Hex Wheel. combo/comboIndex: one of the two spells of a Double Hex (0 first, 1 second)."""
    _add(gs, "spellCast", spell=spell, source=source, gameType=gs.gametype,
         positions=[{**_pos(*c), "from": name} for c, name in cells], transmute=transmute, guaranteed=bool(guaranteed),
         combo=gs.combo_index is not None, comboIndex=gs.combo_index)


def toad_drop_event(gs, toads: list, minimum: int) -> None:
    """toads: [((reel, row), plate, symbol_before)]"""
    _add(gs, "toadDrop", toads=[{**_pos(*c), "plate": int(p), "from": name} for c, p, name in toads],
         minimum=int(minimum))


def toad_multiply_event(gs, toads: list, plates: int, hoard: int, multiplier: int, base_win: int, win: int,
                        crown: tuple | None = None) -> None:
    """toads: [((reel, row), plate)] (the Crown Toad included); crown: ((reel, row), plate) or None;
    base_win / win in hundredths of the base bet."""
    _add(gs, "toadMultiply", toads=[{**_pos(*c), "plate": int(p)} for c, p in toads], plates=int(plates),
         hoard=int(hoard), multiplier=int(multiplier), baseWin=int(base_win), win=int(win),
         crown=None if crown is None else {**_pos(*crown[0]), "plate": int(crown[1])})


def crown_toad_event(gs, phase: str, cell: tuple, plate: int, covered: str | None) -> None:
    """phase crowned: a toad of this spin's toadDrop is crowned (covered None). phase held: new reveal, the Crown
    Toad stays on its cell and covers the symbol `covered` drawn there."""
    _add(gs, "crownToad", phase=phase, position=_pos(*cell), plate=int(plate), covered=covered)


def hoard_payout_event(gs, hoard: int, amount: int, capped: bool) -> None:
    """End of Hex Hour: the Royal Hoard pays hoard x base bet; amount in hundredths of the base bet as paid
    (truncated at the round's win cap when capped)."""
    _add(gs, "hoardPayout", hoard=int(hoard), amount=int(amount), capped=bool(capped))


def toad_to_pond_event(gs, toads: list, added: int) -> None:
    _add(gs, "toadToPond", toads=[{**_pos(*c), "plate": int(p)} for c, p in toads], added=int(added),
         hoard=int(gs.hoard))


def meter_charge_event(gs) -> None:
    upcoming = [t for t in sorted(gs.thresholds.values()) if t > gs.charges]
    _add(gs, "meterCharge", charges=int(gs.charges), nextStageAt=upcoming[0] if upcoming else None)


def stage_up_event(gs, extra_spins: int, doubled: bool) -> None:
    _add(gs, "stageUp", stage=gs.stage, name=gs.backfire_cfg["names"][gs.stage], extraSpins=int(extra_spins),
         totalFs=int(gs.tot_fs), rows=gs.stage_rows(), hoard=int(gs.hoard), hoardDoubled=bool(doubled),
         hoardActive=gs.hoard_active(), minToads=gs.min_toads())


def tumble_event(gs, exploding: list) -> None:
    """SDK ``tumbleBoard`` format for a tumble that is not caused by wins (Fireball burns the lows).

    The SDK helper lists win positions only; here the removed cells are the burned ones.
    """
    special = list(gs.config.special_symbols.keys())
    new_symbols = [[json_ready_sym(s, special) for s in col] for col in gs.new_symbols_from_tumble]
    _add(gs, "tumbleBoard", newSymbols=new_symbols, explodingSymbols=[_pos(r, c) for r, c in sorted(exploding)])
