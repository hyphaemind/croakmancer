"""Math tests for Croakmancer. Run with `studio test croakmancer` (each game runs in its own process).

Two layers:
* Feature-rule unit tests drive the real GameState (trigger counts, retrigger, Backfire thresholds, board
  growth rows, Royal Hoard doubling and activation, stage 3 minimum toads, Toad Storm cells, win cap).
* Every sampled book is replayed against an independent model written here (scatter-pays counter, paytable
  lookup, SDK padded tumble, spells, toads, Royal Hoard, candles, stages, spin totals). Any disagreement
  between an SDK book and the model fails, so the frontend always receives a self-consistent outcome.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pytest

from studio_math.testing import GameHarness

GAME = Path(__file__).resolve().parents[1]
SCHEMAS = {p.name.split(".")[0]: json.loads(p.read_text(encoding="utf-8")) for p in (GAME / "events").glob("*.schema.json")}
REELS = 6
LOWS = {"L1", "L2", "L3", "L4", "L5"}
PREMIUMS = {"H1", "H2", "H3", "H4", "H5"}
PAYING = LOWS | PREMIUMS
WINCAP = 10_000
# (spins, stage, hoard, charges, rows, minimum toads) at the start of each bought premium bonus (game.yaml)
DECREE_START = (10, 2, 15, 6, 6, 1)
TOADPOCALYPSE_START = (7, 3, 0, 9, 7, 2)


class SchemaError(AssertionError):
    pass


def _check(value, schema: dict, path: str = "$") -> None:
    """Minimal JSON Schema (draft 2020-12 subset used by events/*.schema.json) validator.

    Used when the `jsonschema` package cannot be imported (its native rpds dependency is broken in some
    environments), so the schema contract is still enforced on every book.
    """
    types = {"object": dict, "array": list, "integer": int, "boolean": bool, "string": str, "null": type(None)}
    if "oneOf" in schema:
        ok = 0
        for sub in schema["oneOf"]:
            try:
                _check(value, sub, path)
                ok += 1
            except SchemaError:
                pass
        if ok != 1:
            raise SchemaError(f"{path}: matches {ok} oneOf branches")
    if "const" in schema and value != schema["const"]:
        raise SchemaError(f"{path}: {value!r} != const {schema['const']!r}")
    if "enum" in schema and not any(value == v and type(value) is type(v) for v in schema["enum"]):
        raise SchemaError(f"{path}: {value!r} not in enum")
    if "type" in schema:
        want = types[schema["type"]]
        if not isinstance(value, want) or (want is int and isinstance(value, bool)):
            raise SchemaError(f"{path}: expected {schema['type']}")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"] or "maximum" in schema and value > schema["maximum"]:
            raise SchemaError(f"{path}: {value} out of range")
    if isinstance(value, dict):
        missing = set(schema.get("required", [])) - set(value)
        if missing:
            raise SchemaError(f"{path}: missing {sorted(missing)}")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False and set(value) - set(props):
            raise SchemaError(f"{path}: extra keys {sorted(set(value) - set(props))}")
        for key, sub in props.items():
            if key in value:
                _check(value[key], sub, f"{path}.{key}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0) or len(value) > schema.get("maxItems", 10**9):
            raise SchemaError(f"{path}: {len(value)} items")
        for n, item in enumerate(value):
            if "items" in schema:
                _check(item, schema["items"], f"{path}[{n}]")


def validate_event(event: dict) -> None:
    """jsonschema when available, else the subset validator above (raises on any violation)."""
    try:
        import jsonschema  # noqa: PLC0415
    except ImportError:
        _check(event, SCHEMAS[event["type"]])
        return
    jsonschema.validate(event, SCHEMAS[event["type"]])


@pytest.fixture(scope="module")
def harness():
    return GameHarness(GAME)


@pytest.fixture(scope="module")
def mech(harness):
    return harness.spec.data["mechanics"]


@pytest.fixture(scope="module")
def books(harness):
    """Real books for every mode and distribution (wincap included, a few sims)."""
    out = []
    for mode in harness.spec.bet_modes:
        for crit in harness.criteria(mode):
            n = 3 if crit == "wincap" else 160
            out += [(mode, crit, sim, harness.play(mode, sim=sim, criteria=crit)) for sim in range(1, n + 1)]
    return out


def free_state(harness, mode="bribe", stage=0, hoard=0):
    """GameState positioned inside Hex Hour (no spin played yet) for rule-level tests."""
    gs = harness.gamestate
    harness.play(mode, sim=1, criteria="freegame")  # binds betmode/criteria/win manager like a real round
    gs.reset_book()
    gs.reset_fs_spin()
    gs.tot_fs, gs.fs = 10, 0
    gs.stage, gs.hoard = stage, hoard
    gs.charges = gs.thresholds[stage] if stage else 0
    return gs


# ----- configuration ----------------------------------------------------------------------------
def test_game_yaml_valid_and_development_only(harness):
    assert not harness.spec.errors, harness.spec.errors
    status = harness.spec.data["status"]
    assert status["legal"] == "LEGAL_REVIEW_PENDING" and status["real_money_approved"] is False


def test_scatter_paytable_bands(harness):
    for sym in harness.spec.symbols:
        if sym["id"] not in PAYING:
            assert not sym.get("pays"), sym["id"]
            continue
        assert set(sym["pays"]) == {"8-9", "10-11", "12-42"}, sym["id"]
        for rng, pay in sym["pays"].items():
            lo, _, hi = rng.partition("-")
            for size in range(int(lo), int(hi) + 1):
                assert harness.config.paytable[(size, sym["id"])] == pytest.approx(float(pay))
    assert {k[0] for k in harness.config.paytable} == set(range(8, 43)), "every count 8..42 (6x7 board) pays"
    assert {k[1] for k in harness.config.paytable} == PAYING


def test_reels_declared_symbols_and_no_toads(harness):
    ids = {s["id"] for s in harness.spec.symbols}
    for name, strips in harness.config.reels.items():
        assert len(strips) == REELS, name
        for strip in strips:
            assert set(strip) <= ids - {"T"}, (name, set(strip) - ids)


HEX_HOUR_SETS = {"base": ["FR5", "FR6", "FR7"], "ante": ["FR5", "FR6", "FR7"], "bribe": ["FR5", "FR6", "FR7"],
                 "backfire": ["FB5", "FB6", "FB7"], "decree": ["FR5", "FR6", "FR7"], "toadpocalypse": ["FR5", "FR6", "FR7"]}
START_ROWS = {"base": 5, "ante": 5, "bribe": 5, "backfire": 5, "decree": 6, "toadpocalypse": 7}


def test_separate_reel_sets_per_board_size(harness):
    for mode, m in harness.spec.bet_modes.items():
        for crit, dist in m["distributions"].items():
            if dist.get("force_freegame"):
                stage_reels = dist["extra"]["stage_reels"]
                assert set(stage_reels) == {5, 6, 7}, (mode, crit)
                if crit != "wincap":
                    assert [next(iter(stage_reels[r])) for r in (5, 6, 7)] == HEX_HOUR_SETS[mode], (mode, crit)
                    assert next(iter(dist["reels"]["freegame"])) == next(iter(stage_reels[START_ROWS[mode]])), (mode, crit)


@pytest.mark.parametrize("stage, rows", [(1, 5), (2, 6), (3, 7)])
def test_backfire_draws_its_own_strips(harness, stage, rows):
    """Royal Backfire reveals use FB5/FB6/FB7 (its own strips, not the Hex Hour FR sets bribe and base use)."""
    fb, fr = harness.config.reels[f"FB{rows}"], harness.config.reels[f"FR{rows}"]
    assert fb != fr and len(fb) == len(fr) == REELS
    weights = {name: harness.spec.math["reelsets"][name]["weights"] for name in (f"FB{rows}", f"FR{rows}")}
    assert set(weights[f"FB{rows}"]) == set(weights[f"FR{rows}"]), "same symbols as Hex Hour"
    for mode, expected in (("backfire", f"FB{rows}"), ("bribe", f"FR{rows}")):
        gs = free_state(harness, mode=mode, stage=stage)
        gs.draw_stage_board()
        assert gs.reelstrip_id == expected, (mode, gs.reelstrip_id)
        assert len(gs.board[0]) == rows
        strips = harness.config.reels[expected]
        for reel, column in enumerate(gs.board):  # the revealed column is a window of that strip
            start = gs.reel_positions[reel]
            assert [s.name for s in column] == [strips[reel][(start + i) % len(strips[reel])] for i in range(rows)]


def test_trigger_tables_cover_every_reachable_count(harness, mech):
    base = {int(k): v for k, v in mech["free_spins"]["triggers"]["basegame"].items()}
    free = {int(k): v for k, v in mech["free_spins"]["triggers"]["freegame"].items()}
    assert (base[4], base[5], base[6]) == (10, 12, 15)
    assert set(base) == set(range(4, 31)) and all(base[k] == 15 for k in range(7, 31)), "6x5 base board: up to 30"
    assert set(free) == set(range(3, 43)) and set(free.values()) == {5}, "6x7 Hex Hour board: up to 42"


def test_backfire_rules_in_yaml(mech):
    bf = mech["backfire"]
    assert bf["thresholds"] == {1: 3, 2: 6, 3: 9} and bf["extra_spins"] == 3
    assert bf["rows"] == {0: 5, 1: 5, 2: 6, 3: 7}
    assert bf["hoard_active_from"] == 1 and bf["hoard_doubles_at"] == 2 and bf["min_toads"][3] == 2
    assert set(mech["hex_wheel"]["spells"]) == {"fireball", "transmute", "toadStorm", "dud"}
    assert set(mech["royal_sneeze"]["spells"]) == {"fireball", "transmute"}
    assert set(mech["hex_wheel"]["plates"]) <= {2, 3, 5, 10, 25, 50, 100} and min(mech["hex_wheel"]["plates"]) == 2


def test_hex_wheel_is_not_dud_heavy(mech):
    """Math 0.4.0 feel rule: Dud on at most 25% and Toad Storm on at least 25% of the normal wheel segments."""
    spells = mech["hex_wheel"]["spells"]
    total = sum(spells.values())
    assert spells["dud"] / total <= 0.25 and spells["toadStorm"] / total >= 0.25, spells


def test_buy_ladder_prices_and_max_win_odds(harness):
    """Buys are priced in 5x steps, the ladder rises with the start state, and every buy's max-win odds
    (wincap rtp x cost / wincap) sit between 1 in 30,000 and 1 in 500,000 buys."""
    modes = harness.spec.bet_modes
    wincap = harness.spec.data["math"]["wincap"]
    buys = [(name, m) for name, m in modes.items() if m.get("is_buybonus", float(m["cost"]) > 1.0)]
    prices = [float(m["cost"]) for _, m in buys]
    assert [n for n, _ in buys] == ["bribe", "backfire", "decree", "toadpocalypse"]
    assert prices == sorted(prices) and len(set(prices)) == len(prices), prices
    for name, m in buys:
        cost, cond = float(m["cost"]), m["optimization"]["conditions"]
        assert cost % 5 == 0, name
        assert sum(c["rtp"] for c in cond.values()) == pytest.approx(0.962), name
        one_in = wincap / (cond["wincap"]["rtp"] * cost)
        assert 30_000 <= one_in <= 500_000, (name, one_in)


# ----- feature rules on the live GameState -------------------------------------------------------
def test_meter_thresholds_stage_rows_spins_and_hoard_doubling(harness):
    gs = free_state(harness, stage=0, hoard=7)
    seen = []
    for charge in range(1, 12):
        gs.spin_dead = True
        gs.charge_meter()
        seen.append((min(charge, 9), gs.stage, gs.stage_rows(), gs.tot_fs, gs.hoard, gs.hoard_active(), gs.min_toads()))
    assert seen[1] == (2, 0, 5, 10, 7, False, 1)
    assert seen[2] == (3, 1, 5, 13, 7, True, 1), "3 charges: stage 1, +3 spins, Hoard active"
    assert seen[5] == (6, 2, 6, 16, 14, True, 1), "6 charges: stage 2, 6x6, Hoard doubles"
    assert seen[8] == (9, 3, 7, 19, 14, True, 2), "9 charges: stage 3, 6x7, min 2 toads, no second doubling"
    assert gs.charges == 9 and seen[-1][1:] == seen[8][1:], "the meter stops at 9"
    types = [e["type"] for e in gs.book.events]
    assert types.count("meterCharge") == 9 and types.count("stageUp") == 3
    ups = [e for e in gs.book.events if e["type"] == "stageUp"]
    assert [(u["stage"], u["rows"], u["totalFs"], u["hoardDoubled"]) for u in ups] == [(1, 5, 13, False), (2, 6, 16, True), (3, 7, 19, False)]


def test_winning_spin_does_not_charge(harness):
    gs = free_state(harness)
    gs.spin_dead = False
    gs.charge_meter()
    assert gs.charges == 0 and not gs.book.events


@pytest.mark.parametrize("stage,rows", [(0, 5), (1, 5), (2, 6), (3, 7)])
def test_board_grows_with_stage(harness, stage, rows):
    gs = free_state(harness, stage=stage)
    gs.update_freespin()
    gs.play_reveal()
    reveal = next(e for e in gs.book.events if e["type"] == "reveal")
    assert [len(col) for col in reveal["board"]] == [rows + 2] * REELS
    assert gs.config.num_rows == [rows] * REELS


def test_stage3_toad_storm_drops_at_least_two(harness):
    gs = free_state(harness, stage=3)
    cond = gs.get_current_distribution_conditions()
    cond["hex_wheel"] = {"toad_count": {1: 1}}  # only one-toad draws: the stage minimum must lift it to 2
    try:
        for _ in range(25):
            gs.book.events.clear()
            gs.draw_stage_board()
            gs.cast_toad_storm("hexWheel", gs.mech_cfg("hex_wheel"))
            drop = next(e for e in gs.book.events if e["type"] == "toadDrop")
            assert len(drop["toads"]) == 2 and drop["minimum"] == 2
            assert all(gs.board[t["reel"]][t["row"] - 1].name == "T" for t in drop["toads"])
            assert all(t["from"] != "S" for t in drop["toads"]), "toads never land on Hexbooks"
    finally:
        del cond["hex_wheel"]


@pytest.mark.parametrize("stage,hoard,expected", [(0, 40, 5), (1, 40, 45), (2, 40, 45)])
def test_toads_multiply_with_hoard_from_stage_1(harness, stage, hoard, expected):
    gs = free_state(harness, stage=stage, hoard=hoard)
    gs.update_freespin()
    gs.draw_stage_board()
    toad = gs.create_symbol("T")
    toad.assign_attribute({"multiplier": 5})
    gs.board[0][0] = toad
    gs.win_manager.reset_spin_win()
    gs.win_manager.update_spinwin(1.5)
    gs.resolve_toads()
    e = gs.book.events[-1]
    assert e["type"] == "toadMultiply" and e["multiplier"] == expected and e["hoard"] == (hoard if stage else 0)
    assert e["baseWin"] == 150 and e["win"] == 150 * expected
    assert gs.win_manager.spin_win == pytest.approx(1.5 * expected)
    assert gs.hoard == hoard, "a winning spin never empties the Royal Hoard"


def test_dead_spin_toads_go_to_the_pond(harness):
    gs = free_state(harness, hoard=4)
    gs.update_freespin()
    gs.draw_stage_board()
    for reel, plate in ((1, 10), (2, 3)):
        toad = gs.create_symbol("T")
        toad.assign_attribute({"multiplier": plate})
        gs.board[reel][2] = toad
    gs.win_manager.reset_spin_win()
    gs.resolve_toads()
    e = gs.book.events[-1]
    assert gs.spin_dead and e["type"] == "toadToPond" and e["added"] == 13 and e["hoard"] == 17 == gs.hoard


def test_toad_multiplier_respects_wincap(harness):
    gs = free_state(harness, stage=1, hoard=10_000)
    gs.update_freespin()
    gs.draw_stage_board()
    toad = gs.create_symbol("T")
    toad.assign_attribute({"multiplier": 100})
    gs.board[3][1] = toad
    gs.win_manager.reset_spin_win()
    gs.win_manager.update_spinwin(10)
    gs.resolve_toads()
    assert gs.wincap_triggered
    cap = next(e for e in gs.book.events if e["type"] == "wincap")
    assert cap["amount"] == WINCAP * 100


# ----- independent book model --------------------------------------------------------------------
def scatter_wins(visible: list[list[tuple]], paytable: dict) -> dict:
    cells: dict[str, list] = {}
    for r, col in enumerate(visible):
        for c, (name, _plate) in enumerate(col):
            cells.setdefault(name, []).append((r, c))
    return {s: (frozenset(p), paytable[(len(p), s)]) for s, p in cells.items() if s in PAYING and len(p) >= 8}


def tumble(column: list, gone: set[int], incoming: list, rows: int) -> list:
    """SDK tumble of a padded column (rows 1..rows visible); mirrors slot-pixi tumbleColumn."""
    assert len(incoming) == len(gone)
    kept = [column[r] for r in range(1, rows + 1) if r not in gone]
    return [incoming[0], *incoming[1:], column[0], *kept, column[-1]]


SPELL_ORDER = ("fireball", "transmute", "toadStorm")


def mode_rules(harness, mode: str) -> dict:
    """mechanics.hex_hour_rules merged with the mode's freegame `extra.hex_hour_rules` (same in wincap)."""
    extra = harness.spec.bet_modes[mode]["distributions"].get("freegame", {}).get("extra") or {}
    return {**harness.spec.data["mechanics"]["hex_hour_rules"], **(extra.get("hex_hour_rules") or {})}


def replay(harness, mode: str, book: dict) -> Counter:
    mech = harness.spec.data["mechanics"]
    bf = mech["backfire"]
    rules = mode_rules(harness, mode)
    triggers = {g: {int(k): v for k, v in t.items()} for g, t in mech["free_spins"]["triggers"].items()}
    hh = (harness.spec.bet_modes[mode]["distributions"].get("freegame", {}).get("extra") or {}).get("hex_hour") or {}
    bought = bool(hh)
    paytable = harness.config.paytable
    events = book["events"]
    capped = any(e["type"] == "wincap" for e in events)
    stats = Counter()
    board: list[list[tuple]] = []
    rows, free, total_fs, fs_seen = 5, False, 0, 0
    stage = charges = hoard = 0
    spin_win = 0
    last_total = 0
    pending_fireball: set | None = None
    last_wins: set | None = None
    spells_this_spin: list[dict] = []
    crown: tuple | None = None          # (reel, padded row, plate) at the end of the last spin
    pending_guaranteed = False
    hoard_paid = False

    # board cells are (name, plate) or ("T", plate, "crown") for the Crown Toad (moves with gravity like any toad)
    def vis():
        return [col[1:rows + 1] for col in board]

    def toads(include_crown=True):
        return {(r, c + 1): cell[1] for r, col in enumerate(vis()) for c, cell in enumerate(col)
                if cell[0] == "T" and (include_crown or len(cell) < 3)}

    def crown_now():
        found = [(r, c + 1, cell[1]) for r, col in enumerate(vis()) for c, cell in enumerate(col) if len(cell) == 3]
        assert len(found) <= 1
        return found[0] if found else None

    def names():
        return [[cell[:2] for cell in col] for col in vis()]

    def sym(s):
        return (s["name"], s.get("multiplier"))

    for i, e in enumerate(events):
        t = e["type"]
        where = f"event {i} ({t})"
        prev = events[i - 1]["type"] if i else None
        if t == "reveal":
            if crown is not None:
                assert events[i + 1]["type"] == "crownToad" and events[i + 1]["phase"] == "held", f"{where}: Crown Toad held"
            board = [[sym(s) for s in col] for col in e["board"]]
            assert all(len(col) == rows + 2 for col in board), f"{where}: board size for stage {stage}"
            assert not any(c[0] == "T" for col in board for c in col), "toads never come from reel strips"
            assert e["gameType"] == ("freegame" if free else "basegame")
            spin_win, last_wins, spells_this_spin = 0, None, []
            stats[f"reveal_rows{rows}"] += 1
        elif t == "crownToad":
            assert free and stage >= int(rules["crown_from_stage"]) and rules["crown_toad"], f"{where}: crown rule"
            if e["phase"] == "held":
                assert prev == "reveal" and crown is not None
                assert (e["position"]["reel"], e["position"]["row"], e["plate"]) == crown, f"{where}: crown keeps its cell"
                assert board[crown[0]][crown[1]][0] == e["covered"]
                board[crown[0]][crown[1]] = ("T", crown[2], "crown")
                stats["crown_held"] += 1
            else:
                assert prev == "toadDrop" and crown is None and crown_now() is None, f"{where}: crowned once"
                drop = events[i - 1]["toads"]
                best = max(x["plate"] for x in drop)
                first = min((x["reel"], x["row"]) for x in drop if x["plate"] == best)
                assert (e["position"]["reel"], e["position"]["row"]) == first and e["plate"] == best and e["covered"] is None
                board[first[0]][first[1]] = ("T", best, "crown")
                crown = (first[0], first[1], best)
                stats["crowned"] += 1
        elif t == "spellCast":
            spells_this_spin.append(e)
            stats[f"spell_{e['spell']}"] += 1
            if len(spells_this_spin) == 1:
                assert prev == "reveal" or (prev == "crownToad" and events[i - 1]["phase"] == "held"), \
                    f"{where}: the spell comes right after the reveal"
            else:
                assert len(spells_this_spin) == 2 and spells_this_spin[0]["combo"], f"{where}: one spell, or a Double Hex pair"
            if free:
                assert e["source"] == "hexWheel" and e["gameType"] == "freegame"
            else:
                assert mode in ("base", "ante") and e["source"] == "royalSneeze" and e["spell"] in ("fireball", "transmute")
                assert not e["guaranteed"] and not e["combo"]
            if e["combo"]:
                assert free and e["comboIndex"] == len(spells_this_spin) - 1 and e["spell"] != "dud", f"{where}: Double Hex"
                if e["comboIndex"] == 1:
                    first = spells_this_spin[0]
                    assert SPELL_ORDER.index(first["spell"]) < SPELL_ORDER.index(e["spell"]), f"{where}: fixed order"
                    stats["double_hex"] += 1
                    stats[f"double_hex_{first['spell']}+{e['spell']}"] += 1
            else:
                assert e["comboIndex"] is None and len(spells_this_spin) == 1
            if free and rules.get("double_hex_every_spin"):
                assert e["combo"], f"{where}: every spin is a Double Hex"
            if e["guaranteed"]:
                assert e["spell"] == "toadStorm" and pending_guaranteed, f"{where}: guaranteed Toad Storm only by rule"
                pending_guaranteed = False
                stats["guaranteed_toad_storm"] += 1
            cells = {(p["reel"], p["row"]) for p in e["positions"]}
            assert all(board[p["reel"]][p["row"]][0] == p["from"] for p in e["positions"])
            if e["spell"] == "fireball":
                lows = {(r, c + 1) for r, col in enumerate(vis()) for c, cell in enumerate(col) if cell[0] in LOWS}
                assert cells == lows, f"{where}: fireball burns every low and nothing else"
                pending_fireball = cells or None
            elif e["spell"] == "transmute":
                low, premium = e["transmute"]["from"], e["transmute"]["to"]
                assert low in LOWS and premium in PREMIUMS
                same = {(r, c + 1) for r, col in enumerate(vis()) for c, cell in enumerate(col) if cell[0] == low}
                assert cells == same, f"{where}: transmute changes every {low}"
                for r, row in cells:
                    board[r][row] = (premium, None)
            else:
                assert not cells and e["transmute"] is None
        elif t == "toadDrop":
            assert free and prev == "spellCast" and events[i - 1]["spell"] == "toadStorm"
            assert pending_fireball is None, f"{where}: toads land after the Fireball tumble"
            assert e["minimum"] == int(bf["min_toads"][stage]) and len(e["toads"]) >= e["minimum"]
            assert len({(x["reel"], x["row"]) for x in e["toads"]}) == len(e["toads"])
            for x in e["toads"]:
                assert board[x["reel"]][x["row"]][0] == x["from"] not in ("S", "T")
                board[x["reel"]][x["row"]] = ("T", x["plate"])
            stats["toads"] += len(e["toads"])
            stats[f"toadstorm_stage{stage}_min"] = min(stats.get(f"toadstorm_stage{stage}_min", 9), len(e["toads"]))
            if (rules["crown_toad"] and stage >= int(rules["crown_from_stage"]) and crown is None):
                assert events[i + 1]["type"] == "crownToad", f"{where}: the first stage-3 Toad Storm crowns a toad"
        elif t == "winInfo":
            expected = scatter_wins(names(), paytable)
            got = {w["symbol"]: frozenset((p["reel"], p["row"] - 1) for p in w["positions"]) for w in e["wins"]}
            assert got == {s: v[0] for s, v in expected.items()}, f"{where}: scatter wins"
            if not capped:
                for w in e["wins"]:
                    assert w["win"] == round(expected[w["symbol"]][1] * 100), f"{where}: {w['symbol']} pay"
                assert e["totalWin"] == sum(w["win"] for w in e["wins"])
            spin_win += e["totalWin"]
            last_wins = {(r, c + 1) for cells in got.values() for r, c in cells}
            stats["wins"] += len(e["wins"])
        elif t == "tumbleBoard":
            gone = {(p["reel"], p["row"]) for p in e["explodingSymbols"]}
            if pending_fireball is not None:
                assert gone == pending_fireball, f"{where}: fireball tumble removes the burned cells"
                pending_fireball = None
                stats["fireball_tumbles"] += 1
            else:
                assert last_wins is not None and gone == last_wins, f"{where}: tumble removes the winning cells"
                last_wins = None
                stats["tumbles"] += 1
            assert not any(board[r][row][0] == "T" for r, row in gone), f"{where}: toads never tumble away"
            for r in range(REELS):
                gone_rows = {row for (rr, row) in gone if rr == r}
                if gone_rows:
                    board[r] = tumble(board[r], gone_rows, [sym(s) for s in e["newSymbols"][r]], rows)
            if crown is not None:
                assert crown_now() is not None, f"{where}: the Crown Toad survives the tumble"
        elif t == "toadMultiply":
            assert free and spin_win > 0
            assert {(x["reel"], x["row"]): x["plate"] for x in e["toads"]} == toads(), f"{where}: toads on the final board"
            assert e["plates"] == sum(x["plate"] for x in e["toads"])
            c = crown_now()
            assert e["crown"] == (None if c is None else {"reel": c[0], "row": c[1], "plate": c[2]}), f"{where}: crown"
            stats["crown_multiply"] += c is not None
            assert e["hoard"] == (hoard if stage >= int(bf["hoard_active_from"]) else 0), f"{where}: Royal Hoard applied"
            assert e["multiplier"] == e["plates"] + e["hoard"] and e["baseWin"] == spin_win
            assert e["win"] == spin_win * e["multiplier"]
            spin_win = e["win"]
            stats["toad_multiply"] += 1
            stats["hoard_applied"] += e["hoard"] > 0
        elif t == "toadToPond":
            assert free and spin_win == 0, f"{where}: only dead spins feed the pond"
            assert {(x["reel"], x["row"]): x["plate"] for x in e["toads"]} == toads(include_crown=False), \
                f"{where}: pond toads (never the Crown Toad)"
            hoard += e["added"]
            assert e["added"] == sum(x["plate"] for x in e["toads"]) and e["hoard"] == hoard
            stats["pond"] += 1
        elif t == "setWin":
            assert spin_win > 0 and e["amount"] == min(spin_win, WINCAP * 100)
        elif t == "setTotalWin":
            if prev == "hoardPayout" or (prev == "wincap" and events[i - 2]["type"] == "hoardPayout"):
                assert e["amount"] == min(last_total + hoard * 100, WINCAP * 100), f"{where}: total after the cash-out"
                last_total = e["amount"]
                continue
            if not capped:
                assert e["amount"] == min(last_total + spin_win, WINCAP * 100), f"{where}: round total"
            last_total = e["amount"]
            if free:
                assert not pending_guaranteed, f"{where}: the spin after a stage-up (or a bought opening) casts Toad Storm"
            if free and crown is not None:
                c = crown_now()
                crown = c if c is not None else crown
                assert c is not None, f"{where}: Crown Toad still on the board"
                if spin_win > 0:
                    assert any(x["type"] == "toadMultiply" for x in events[i - 3:i]) or capped, \
                        f"{where}: the Crown Toad multiplies every winning spin"
            if not capped:
                assert not scatter_wins(names(), paytable), f"{where}: sequence ended with a win on the board"
                if free and spin_win > 0:
                    assert not any(x["type"] == "toadToPond" for x in events[i - 3:i])
                if free and spin_win == 0 and toads(include_crown=False):
                    assert prev == "toadToPond", f"{where}: dead spin toads must go to the pond"
        elif t == "meterCharge":
            assert free and spin_win == 0, f"{where}: only dead spins charge the candles"
            charges += 1
            assert e["charges"] == charges <= int(bf["max_charges"])
            stats["charges"] += 1
        elif t == "stageUp":
            assert prev == "meterCharge"
            stage += 1
            assert e["stage"] == stage and charges == bf["thresholds"][stage], f"{where}: thresholds 3/6/9"
            assert e["name"] == bf["names"][stage] and e["extraSpins"] == bf["extra_spins"]
            total_fs += bf["extra_spins"]
            assert e["totalFs"] == total_fs
            if stage == bf["hoard_doubles_at"]:
                hoard *= 2
            assert e["hoard"] == hoard and e["hoardDoubled"] == (stage == bf["hoard_doubles_at"])
            assert e["rows"] == bf["rows"][stage] and e["minToads"] == bf["min_toads"][stage]
            rows = e["rows"]
            pending_guaranteed = bool(rules["toad_storm_after_stage_up"])
            stats[f"stage{stage}"] += 1
        elif t == "freeSpinTrigger":
            positions = e["positions"]
            assert all(board[p["reel"]][p["row"]][0] == "S" for p in positions)
            count = sum(1 for col in vis() for c in col if c[0] == "S")
            assert len(positions) == count >= 4
            expected = int(hh["spins"]) if bought else triggers["basegame"][count]
            assert e["totalFs"] == expected, f"{where}: {count} Hexbooks -> {expected} spins"
            total_fs, free = e["totalFs"], True
            stats[f"trigger_{count}"] += 1
        elif t == "hexHourStart":
            assert prev == "freeSpinTrigger"
            stage, hoard = int(hh.get("stage", 0)), int(hh.get("hoard", 0))
            charges = bf["thresholds"][stage] if stage else 0
            rows = bf["rows"][stage]
            assert (e["stage"], e["charges"], e["hoard"], e["totalFs"]) == (stage, charges, hoard, total_fs)
            assert e["rows"] == rows and e["hoardActive"] == (stage >= 1)
            assert e["hoardCashOut"] == bool(rules["hoard_cash_out"]) and e["crownToad"] == bool(rules["crown_toad"])
            assert e["openingToadStorm"] == bool(hh.get("opening_toad_storm", False))
            pending_guaranteed = e["openingToadStorm"]
        elif t == "updateFreeSpin":
            fs_seen += 1
            assert e["amount"] == fs_seen - 1 and e["total"] == total_fs
        elif t == "freeSpinRetrigger":
            count = sum(1 for col in vis() for c in col if c[0] == "S")
            assert len(e["positions"]) == count >= 3
            total_fs += triggers["freegame"][count]
            assert e["totalFs"] == total_fs, f"{where}: retrigger +5"
            stats["retriggers"] += 1
        elif t == "hoardPayout":
            assert free and rules["hoard_cash_out"] and not hoard_paid and fs_seen == total_fs
            assert e["hoard"] == hoard > 0, f"{where}: pays the final Royal Hoard"
            assert e["amount"] == min(hoard * 100, WINCAP * 100 - last_total), f"{where}: hoard x bet (truncated at cap)"
            assert e["capped"] == (e["amount"] < hoard * 100)
            hoard_paid = True
            stats["hoard_payout"] += 1
            stats["hoard_payout_capped"] += e["capped"]
        elif t == "freeSpinEnd":
            assert fs_seen == total_fs or capped
            if rules["hoard_cash_out"] and hoard > 0 and not (capped and not hoard_paid):
                assert hoard_paid, f"{where}: Royal Hoard cash-out missing"
            free = False
        elif t == "finalWin":
            assert e["amount"] == book["payoutMultiplier"] == min(last_total, WINCAP * 100), f"{where}: payout"
    if free or fs_seen:
        stats["bonus"] += 1
        stats[f"max_stage{stage}"] += 1
    return stats


# ----- book tests -------------------------------------------------------------------------------
def test_rounds_are_deterministic_and_capped(harness):
    for mode in harness.spec.bet_modes:
        first = harness.play(mode, sim=7)
        assert first == harness.play(mode, sim=7)
        assert first["payoutMultiplier"] <= WINCAP * 100


def test_books_follow_event_contract(books):
    for mode, crit, sim, book in books:
        types = [e["type"] for e in book["events"]]
        assert types[0] == "reveal" and types[-1] == "finalWin", (mode, crit, sim)
        assert book["events"][-1]["amount"] == book["payoutMultiplier"]
        assert [e["index"] for e in book["events"]] == list(range(len(book["events"])))
        if "freeSpinTrigger" in types:
            assert types[types.index("freeSpinTrigger") + 1] == "hexHourStart"
            assert types.count("updateFreeSpin") == sum(
                1 for e in book["events"] if e["type"] == "spellCast" and e["source"] == "hexWheel" and e["comboIndex"] != 1)


def test_custom_events_match_json_schemas(books):
    seen = set()
    for _mode, _crit, _sim, book in books:
        for e in book["events"]:
            if e["type"] in SCHEMAS:
                validate_event(e)
                seen.add(e["type"])
    assert seen == set(SCHEMAS), f"sample never emitted {set(SCHEMAS) - seen}"


def test_books_replay_against_independent_model(harness, books):
    totals = Counter()
    for mode, crit, sim, book in books:
        try:
            totals += replay(harness, mode, book)
        except AssertionError as exc:  # pragma: no cover - message carries the book id
            raise AssertionError(f"{mode}/{crit}/sim {sim}: {exc}") from exc
    for key in ("wins", "tumbles", "fireball_tumbles", "toads", "toad_multiply", "hoard_applied", "pond", "charges",
                "stage1", "stage2", "stage3", "retriggers", "reveal_rows6", "reveal_rows7",
                "spell_fireball", "spell_transmute", "spell_toadStorm", "spell_dud",
                "guaranteed_toad_storm", "hoard_payout", "crowned", "crown_held", "crown_multiply", "double_hex",
                "double_hex_fireball+toadStorm", "double_hex_transmute+toadStorm", "double_hex_fireball+transmute"):
        assert totals[key] > 0, f"sample never exercised {key}"
    assert totals["toadstorm_stage3_min"] >= 2


def test_bonus_entry_per_mode(books, mech):
    for mode, crit, _sim, book in books:
        types = [e["type"] for e in book["events"]]
        if crit in ("0", "basegame"):
            assert "freeSpinTrigger" not in types and "hexHourStart" not in types
            continue
        start = next(e for e in book["events"] if e["type"] == "hexHourStart")
        trig = next(e for e in book["events"] if e["type"] == "freeSpinTrigger")
        flags = (start["hoardCashOut"], start["crownToad"], start["openingToadStorm"])
        if mode == "bribe":
            assert (trig["totalFs"], start["stage"], start["hoard"], start["charges"]) == (10, 0, 0, 0)
            assert flags == (True, False, False)
        elif mode == "backfire":
            assert (trig["totalFs"], start["stage"], start["hoard"], start["charges"], start["rows"]) == (10, 1, 5, 3, 5)
            assert start["hoardActive"] and flags == (True, False, False)
        elif mode == "decree":
            assert (trig["totalFs"], start["stage"], start["hoard"], start["charges"], start["rows"], start["minToads"]) == \
                tuple(DECREE_START)
            assert start["hoardActive"] and flags == (True, False, False)
        elif mode == "toadpocalypse":
            assert (trig["totalFs"], start["stage"], start["hoard"], start["charges"], start["rows"], start["minToads"]) == \
                tuple(TOADPOCALYPSE_START)
            assert start["hoardActive"] and flags == (True, True, True)
            first = next(e for e in book["events"] if e["type"] == "spellCast")
            assert first["guaranteed"] and first["spell"] == "toadStorm", "Toadpocalypse opens with a Toad Storm"
            assert any(e["type"] == "crownToad" and e["phase"] == "crowned" for e in book["events"])
        else:
            assert flags == (True, False, False)
            n = len(trig["positions"])
            assert trig["totalFs"] == {4: 10, 5: 12}.get(n, 15) and start["stage"] == 0


def test_zero_and_win_criteria(books):
    for _mode, crit, _sim, book in books:
        if crit == "0":
            assert book["payoutMultiplier"] == 0
        if crit == "basegame":
            assert book["payoutMultiplier"] > 0


def test_max_win_is_reachable_and_exact(books):
    capped = [(m, b) for m, crit, _s, b in books if crit == "wincap"]
    assert {m for m, _ in capped} == {"base", "ante", "bribe", "backfire", "decree", "toadpocalypse"}
    for _m, book in capped:
        assert book["payoutMultiplier"] == WINCAP * 100
        assert any(e["type"] == "wincap" for e in book["events"])
    for _m, _c, _s, book in books:
        assert book["payoutMultiplier"] <= WINCAP * 100


def test_guards_reject_invalid_outcomes():
    bad = [
        {"index": 1, "type": "toadDrop", "toads": [{"reel": 0, "row": 1, "plate": 7, "from": "L1"}], "minimum": 1},
        {"index": 1, "type": "toadDrop", "toads": [{"reel": 6, "row": 1, "plate": 2, "from": "L1"}], "minimum": 1},
        {"index": 1, "type": "spellCast", "spell": "meteor", "source": "hexWheel", "gameType": "freegame",
         "positions": [], "transmute": None},
        {"index": 1, "type": "stageUp", "stage": 4, "name": "toadpocalypse", "extraSpins": 3, "totalFs": 13,
         "rows": 8, "hoard": 0, "hoardDoubled": False, "hoardActive": True, "minToads": 2},
        {"index": 1, "type": "meterCharge", "charges": 10, "nextStageAt": None},
        {"index": 1, "type": "spellCast", "spell": "dud", "source": "hexWheel", "gameType": "freegame",
         "positions": [], "transmute": None, "guaranteed": False, "combo": True, "comboIndex": 2},
        {"index": 1, "type": "crownToad", "phase": "crowned", "position": {"reel": 0, "row": 8}, "plate": 5, "covered": None},
        {"index": 1, "type": "crownToad", "phase": "held", "position": {"reel": 0, "row": 1}, "plate": 7, "covered": "L1"},
        {"index": 1, "type": "hoardPayout", "hoard": 0, "amount": 0, "capped": False},
    ]
    for e in bad:
        with pytest.raises(Exception) as info:
            validate_event(e)
        assert info.type.__name__ in ("ValidationError", "SchemaError"), info.value


def test_published_rtp_per_mode(harness):
    """Analytical RTP from the published lookup tables, once optimised (production) files exist."""
    publish = harness.spec.sdk_game_dir / "library" / "publish_files"
    manifest = GAME.parents[1] / "artifacts" / "croakmancer" / "math" / "production" / "run-manifest.json"
    if not (publish / "index.json").exists() or not manifest.exists():
        pytest.skip("no optimised production publish files yet (development weights are not RTP-tuned)")
    import hashlib  # noqa: PLC0415

    outputs = json.loads(manifest.read_text(encoding="utf-8"))["outputs"]
    if any(hashlib.sha256((publish / name).read_bytes()).hexdigest() != digest
           for name, digest in outputs.items() if name.startswith("lookUpTable") and (publish / name).exists()):
        pytest.skip("publish files are not the production run's (a development run overwrote them)")
    for mode in json.loads((publish / "index.json").read_text(encoding="utf-8"))["modes"]:
        rows = [tuple(map(int, ln.split(","))) for ln in (publish / mode["weights"]).read_text().splitlines() if ln.strip()]
        weight = sum(r[1] for r in rows)
        rtp = sum(r[1] * r[2] for r in rows) / weight / 100 / float(mode["cost"])
        assert 0.960 <= rtp <= 0.967, (mode["name"], rtp)
        assert max(r[2] for r in rows) <= WINCAP * 100


def test_base_hex_hour_books_include_triggers_completed_by_tumbles(harness):
    """Hexbooks that drop in with tumbles (or a Royal Sneeze Fireball) count toward the 4+ trigger (GDD).

    Audit finding (math/audit/AUDIT.md): the base `freegame` criteria used to force 4/5/6 Hexbooks onto the
    entry reveal, so no published base round ever triggered Hex Hour through a tumble, although about 47% of
    natural triggers do. The criteria now draws natural boards and repeats until Hex Hour triggers.
    """
    reveal_counts, trig_counts = [], []
    for sim in range(1, 41):
        book = harness.play("base", sim=sim, criteria="freegame")
        ev = book["events"]
        trig = next(e for e in ev if e["type"] == "freeSpinTrigger")
        first = ev[0]
        assert first["type"] == "reveal" and first["gameType"] == "basegame"
        on_reveal = sum(1 for col in first["board"] for c in col[1:-1] if c["name"] == "S")
        reveal_counts.append(on_reveal)
        trig_counts.append(len(trig["positions"]))
        assert len(trig["positions"]) >= 4 and trig["totalFs"] == {4: 10, 5: 12}.get(len(trig["positions"]), 15)
        assert len(trig["positions"]) >= on_reveal
    assert any(n < 4 for n in reveal_counts), f"no tumble-completed trigger in 40 books: {reveal_counts}"
    assert any(n >= 4 for n in reveal_counts), "reveal triggers must still occur"



# ----- math 0.4.0 rules: guaranteed Toad Storm, Royal Hoard cash-out, Crown Toad, Double Hex, ante ---------
def _spells(gs):
    return [e for e in gs.book.events if e["type"] == "spellCast"]


def test_spin_after_stage_up_always_casts_toad_storm(harness):
    gs = free_state(harness, stage=0)
    cond = gs.get_current_distribution_conditions()
    cond["hex_wheel"] = {"spells": {"dud": 1}, "double_hex": {"weight": {}, "pairs": {}}}  # wheel can only show Dud
    try:
        gs.charges, gs.spin_dead = 2, True
        gs.charge_meter()
        assert gs.stage == 1 and gs.pending_toad_storm
        gs.book.events.clear()
        gs.update_freespin()
        gs.play_reveal()
        first = _spells(gs)[0]
        assert first["spell"] == "toadStorm" and first["guaranteed"] and not first["combo"]
        assert any(e["type"] == "toadDrop" for e in gs.book.events)
        gs.book.events.clear()
        gs.update_freespin()
        gs.play_reveal()
        assert [(e["spell"], e["guaranteed"]) for e in _spells(gs)] == [("dud", False)], "only the next spin"
    finally:
        del cond["hex_wheel"]


def test_hoard_payout_pays_final_hoard_times_bet(harness):
    gs = free_state(harness, stage=1, hoard=37)
    gs.win_manager.reset_end_round_wins()
    gs.win_manager.update_spinwin(12.5)
    gs.win_manager.update_gametype_wins(gs.gametype)
    gs.pay_hoard()
    hp = next(e for e in gs.book.events if e["type"] == "hoardPayout")
    assert (hp["hoard"], hp["amount"], hp["capped"]) == (37, 3700, False)
    assert gs.book.events[-1]["type"] == "setTotalWin" and gs.book.events[-1]["amount"] == 1250 + 3700
    assert gs.win_manager.freegame_wins == pytest.approx(12.5 + 37)
    gs.book.events.clear()
    gs.hoard = 0
    gs.pay_hoard()
    assert not gs.book.events, "an empty Royal Hoard pays nothing"


def test_hoard_payout_is_in_the_round_payout(harness):
    for mode in ("bribe", "backfire", "decree", "toadpocalypse"):
        for sim in range(1, 31):
            book = harness.play(mode, sim=sim, criteria="freegame")
            ev = book["events"]
            hp = [e for e in ev if e["type"] == "hoardPayout"]
            if not hp:
                continue
            final_hoard = [e["hoard"] for e in ev if e["type"] in ("hexHourStart", "toadToPond", "stageUp")][-1]
            assert len(hp) == 1 and hp[0]["hoard"] == final_hoard
            before = [e["amount"] for e in ev[:ev.index(hp[0])] if e["type"] == "setTotalWin"][-1]
            assert book["payoutMultiplier"] == min(before + hp[0]["amount"], WINCAP * 100)
            assert hp[0]["amount"] == min(final_hoard * 100, WINCAP * 100 - before)


def test_wincap_truncates_the_hoard_payout(harness):
    gs = free_state(harness, stage=2, hoard=50)
    gs.win_manager.reset_end_round_wins()
    gs.win_manager.update_spinwin(9_990)
    gs.win_manager.update_gametype_wins(gs.gametype)
    gs.pay_hoard()
    hp = next(e for e in gs.book.events if e["type"] == "hoardPayout")
    assert (hp["hoard"], hp["amount"], hp["capped"]) == (50, 1_000, True)
    assert gs.wincap_triggered
    assert [e["type"] for e in gs.book.events][-3:] == ["hoardPayout", "wincap", "setTotalWin"]
    assert gs.book.events[-1]["amount"] == WINCAP * 100
    gs.update_final_win()
    assert gs.final_win == WINCAP
    gs.book.events.clear()
    gs.pay_hoard()
    assert not gs.book.events, "no cash-out once the cap is reached"


def _crown_state(harness):
    gs = free_state(harness, mode="toadpocalypse", stage=3)
    gs.update_freespin()
    gs.draw_stage_board()
    gs.pending_toad_storm = False
    gs.cast_toad_storm("hexWheel", gs.mech_cfg("hex_wheel"))
    return gs


def test_crown_toad_crowns_the_biggest_toad_once(harness):
    gs = _crown_state(harness)
    drop = next(e for e in gs.book.events if e["type"] == "toadDrop")
    crown = next(e for e in gs.book.events if e["type"] == "crownToad")
    best = max(t["plate"] for t in drop["toads"])
    assert crown["phase"] == "crowned" and crown["plate"] == best and crown["covered"] is None
    assert (crown["position"]["reel"], crown["position"]["row"]) == min((t["reel"], t["row"]) for t in drop["toads"] if t["plate"] == best)
    gs.book.events.clear()
    gs.cast_toad_storm("hexWheel", gs.mech_cfg("hex_wheel"))
    assert not any(e["type"] == "crownToad" for e in gs.book.events), "crowned only once per bonus"


def test_crown_toad_survives_tumbles_and_fireball_and_holds_its_cell(harness):
    gs = _crown_state(harness)
    (r, c), plate = gs.crown_pos, int(gs.crown_sym.multiplier)
    # tumble: every non-toad cell below the crown explodes, so the crown slides down to the bottom row
    rows = len(gs.board[r])
    for row in range(c + 1, rows):
        if gs.board[r][row].name != "T":
            gs.board[r][row].explode = True
    for reel in range(len(gs.board)):
        for row in range(len(gs.board[reel])):
            if reel != r and gs.board[reel][row].name in PAYING:
                gs.board[reel][row].explode = True  # a big tumble elsewhere too
    gs.tumble_board()
    cell = gs.crown_cell()
    assert cell is not None and cell[0] == r and cell[1] >= c and gs.board[cell[0]][cell[1]] is gs.crown_sym
    gs.cast_fireball("hexWheel")
    assert gs.crown_cell() is not None, "Fireball never burns the Crown Toad"
    gs.crown_pos = gs.crown_cell()
    held_at = gs.crown_pos
    # next spin: the reveal draws new symbols, the Crown Toad holds its cell (crownToad held), then the spell
    gs.book.events.clear()
    gs.win_manager.reset_spin_win()
    gs.update_freespin()
    gs.play_reveal()
    types = [e["type"] for e in gs.book.events]
    assert types[1:4] == ["reveal", "crownToad", "spellCast"]
    held = gs.book.events[2]
    assert held["phase"] == "held" and (held["position"]["reel"], held["position"]["row"] - 1) == held_at
    assert held["plate"] == plate and held["covered"] == gs.book.events[1]["board"][held_at[0]][held_at[1] + 1]["name"]
    tm = [e for e in gs.book.events if e["type"] == "toadMultiply"]
    if gs.win_manager.spin_win > 0:
        assert tm and tm[0]["crown"]["plate"] == plate and plate <= tm[0]["plates"]
    assert gs.crown_cell() is not None


def test_crown_plate_joins_every_winning_spin_and_never_feeds_the_pond(harness):
    gs = _crown_state(harness)
    plate = int(gs.crown_sym.multiplier)
    for cell in gs.cells():  # keep only the Crown Toad on the board
        if gs.board[cell[0]][cell[1]].name == "T" and gs.board[cell[0]][cell[1]] is not gs.crown_sym:
            gs.board[cell[0]][cell[1]] = gs.create_symbol("L1")
    gs.hoard = 6
    gs.win_manager.reset_spin_win()
    gs.win_manager.update_spinwin(2.0)
    gs.book.events.clear()
    gs.resolve_toads()
    e = gs.book.events[-1]
    assert e["type"] == "toadMultiply" and e["plates"] == plate and e["hoard"] == 6 and e["multiplier"] == plate + 6
    assert e["win"] == 200 * (plate + 6) and e["crown"]["plate"] == plate
    gs.book.events.clear()
    gs.win_manager.reset_spin_win()
    gs.resolve_toads()
    assert gs.spin_dead and not gs.book.events and gs.hoard == 6, "a dead spin keeps the Crown Toad and the Hoard"


def test_crown_toad_in_every_toadpocalypse_book(harness):
    for sim in range(1, 41):
        book = harness.play("toadpocalypse", sim=sim, criteria="freegame")
        ev = book["events"]
        crowned = [i for i, e in enumerate(ev) if e["type"] == "crownToad" and e["phase"] == "crowned"]
        assert len(crowned) == 1
        reveals = [i for i, e in enumerate(ev) if e["type"] == "reveal" and e["gameType"] == "freegame"]
        later = [i for i in reveals if i > crowned[0]]
        assert all(ev[i + 1]["type"] == "crownToad" and ev[i + 1]["phase"] == "held" for i in later)
        replay(harness, "toadpocalypse", book)
    for mode in ("base", "ante", "bribe", "backfire", "decree"):
        for sim in range(1, 11):
            assert not any(e["type"] == "crownToad" for e in harness.play(mode, sim=sim, criteria="freegame")["events"])


def test_double_hex_pairs_order_and_effects(harness):
    gs = free_state(harness, stage=1)
    cfg = gs.mech_cfg("hex_wheel")
    seen = Counter()
    for _ in range(150):
        gs.book.events.clear()
        gs.update_freespin()
        gs.draw_stage_board()
        gs.cast_double_hex(cfg)
        spells = _spells(gs)
        pair = [e["spell"] for e in spells]
        assert len(spells) == 2 and [e["comboIndex"] for e in spells] == [0, 1] and all(e["combo"] for e in spells)
        assert "dud" not in pair and len(set(pair)) == 2
        assert SPELL_ORDER.index(pair[0]) < SPELL_ORDER.index(pair[1]), "Fireball -> Transmute -> Toad Storm"
        seen["+".join(pair)] += 1
        types = [e["type"] for e in gs.book.events]
        second = types.index("spellCast", types.index("spellCast") + 1)
        if pair[0] == "fireball" and spells[0]["positions"]:
            assert "tumbleBoard" in types[:second], "the Fireball tumble resolves before the second spell"
        if pair == ["transmute", "toadStorm"]:
            drop = next(e for e in gs.book.events if e["type"] == "toadDrop")
            assert all(t["from"] != spells[0]["transmute"]["from"] for t in drop["toads"]), "toads land on the transmuted board"
        if pair[1] == "toadStorm":
            assert types.index("toadDrop") > second
            assert all(gs.board[t["reel"]][t["row"] - 1].name == "T" for t in next(
                e for e in gs.book.events if e["type"] == "toadDrop")["toads"])
        if pair == ["fireball", "transmute"]:
            assert spells[1]["transmute"] is not None
    assert set(seen) == {"fireball+toadStorm", "transmute+toadStorm", "fireball+transmute"}, seen
    gs.combo_index = None


def test_double_hex_segment_rises_with_stage(harness, mech):
    gs = free_state(harness, stage=0)
    weights = {st: (gs.__setattr__("stage", st), gs.wheel_weights(gs.mech_cfg("hex_wheel")))[1] for st in range(4)}
    dh = [weights[st]["doubleHex"] / sum(weights[st].values()) for st in range(4)]
    assert all(a < b for a, b in zip(dh, dh[1:])), dh
    assert "dud" not in "+".join(mech["hex_wheel"]["double_hex"]["pairs"])


def test_ante_mode_serves_base_with_more_hex_hours(harness):
    modes = harness.spec.bet_modes
    base, ante = modes["base"], modes["ante"]
    assert ante["cost"] == 1.25 and ante.get("is_buybonus") is False
    assert {k: v["reels"] for k, v in ante["distributions"].items()} == {k: v["reels"] for k, v in base["distributions"].items()}
    b, a = base["optimization"]["conditions"], ante["optimization"]["conditions"]
    value = lambda conds, cost, key: conds[key]["rtp"] * cost  # noqa: E731 - base bets per round
    assert value(a, 1.25, "basegame") == pytest.approx(value(b, 1.0, "basegame")), "same base-spin value"
    assert value(a, 1.25, "wincap") == pytest.approx(value(b, 1.0, "wincap")), "same max-win odds per spin"
    assert a["basegame"]["hr"] == b["basegame"]["hr"]
    assert sum(c["rtp"] for c in a.values()) == pytest.approx(0.962)
    mean_base = value(b, 1.0, "freegame") * b["freegame"]["hr"]
    mean_ante = value(a, 1.25, "freegame") * a["freegame"]["hr"]
    assert mean_ante == pytest.approx(mean_base, rel=0.002), "Hex Hour served at the same average value"
    assert 180 <= a["freegame"]["hr"] <= 186 and b["freegame"]["hr"] == 300
    assert "ante" in harness.spec.data["mechanics"]["royal_sneeze"]["modes"]


def test_published_ante_trigger_rate(harness):
    """Served Hex Hour frequency in the published ante table (production only): about 1 in 184 spins."""
    lib = harness.spec.sdk_game_dir / "library"
    seg = lib / "lookup_tables" / "lookUpTableSegmented_ante.csv"
    table = lib / "publish_files" / "lookUpTable_ante_0.csv"
    if not seg.exists() or not table.exists():
        pytest.skip("no ante lookup tables yet")
    weights = {int(r.split(",")[0]): int(r.split(",")[1]) for r in table.read_text().splitlines() if r.strip()}
    crit = {int(r.split(",")[0]): r.split(",")[1] for r in seg.read_text().splitlines() if r.strip()}
    total = sum(weights.values())
    hex_hour = sum(w for i, w in weights.items() if crit.get(i) in ("freegame", "wincap"))
    assert 180 <= total / hex_hour <= 186, total / hex_hour


def test_open_bonus_preview_uses_full_boards_and_settles_from_the_generated_books(harness, monkeypatch):
    from games.croakmancer.demo.build import open_bonus_sample

    reference = json.loads((GAME / "demo" / "reference-books.json").read_bytes())
    sample = open_bonus_sample(reference)
    stages = harness.spec.data["mechanics"]["backfire"]["rows"]
    rows = max(stages.values())
    for stage in stages:
        monkeypatch.setitem(stages, stage, rows)

    assert sample["modeCosts"] == reference["modeCosts"]
    assert sample["modes"]["base"][:16] == reference["modes"]["base"][:16]
    assert sample["modes"]["toadpocalypse"] == reference["modes"]["toadpocalypse"]
    for mode, books in sample["modes"].items():
        bonus = [book for book in books if any(e["type"] == "hexHourStart" for e in book["events"])]
        assert bonus, mode
        for book in bonus:
            for e in book["events"]:
                if e["type"] in {"hexHourStart", "stageUp"}:
                    assert e["rows"] == rows, (mode, book["id"])
                if e["type"] == "reveal" and e["gameType"] == "freegame":
                    assert len(e["board"]) == REELS and all(len(column) == rows + 2 for column in e["board"])
        replay(harness, mode, bonus[0])
